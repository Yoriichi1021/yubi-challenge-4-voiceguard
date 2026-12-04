"""Run from the repository root in a fresh process for each configuration."""

import argparse
import cProfile
import hashlib
import json
import math
import os
import platform
import pstats
import sqlite3
import sys
from array import array
from collections import Counter
from importlib.metadata import distributions
from pathlib import Path
from time import perf_counter

from workload import generate

from voiceguard import storage
from voiceguard.cli import check_paths
from voiceguard.pipeline import Options, run_pipeline
from voiceguard.policy import load_policy


def peak_resident_bytes():
    if sys.platform != "win32":
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return peak if sys.platform == "darwin" else peak * 1024
    import ctypes as ct
    from ctypes import wintypes

    class Counters(ct.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ct.c_size_t),
            ("remaining", ct.c_size_t * 7),
        ]

    counters = Counters()
    counters.cb = ct.sizeof(counters)
    current = ct.windll.kernel32.GetCurrentProcess
    current.restype = wintypes.HANDLE
    if not ct.windll.psapi.GetProcessMemoryInfo(
        wintypes.HANDLE(current()), ct.byref(counters), counters.cb
    ):
        raise ct.WinError()
    return counters.PeakWorkingSetSize


def profile_rows(profile, sort_index):
    stats = pstats.Stats(profile).stats
    return [
        dict(
            function=f"{Path(file).name}:{line}:{func}",
            calls=nc,
            self_seconds=tt,
            cumulative_seconds=ct,
        )
        for (file, line, func), (_, nc, tt, ct, _) in sorted(
            stats.items(), key=lambda x: x[1][sort_index], reverse=True
        )[:40]
    ]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def frozen_ids():
    training = json.loads(Path("results/phase3/training.json").read_bytes())
    return training["models"][training["selected"]]["ids"]


def reconcile(directory, database, output, workload, summary):
    decisions = Counter()
    outcomes = Counter()
    checksum = hashlib.sha256()
    with (
        storage.database(database, readonly=True) as db,
        (directory / "expected.jsonl").open(encoding="utf-8") as expected,
        output.open("rb") as emitted,
    ):
        for line, (oracle, raw, saved) in enumerate(
            zip(expected, emitted, storage.query(db), strict=True), 1
        ):
            checksum.update(raw)
            outcome, key, policies = json.loads(oracle)
            require(json.loads(raw) == saved, f"export mismatch at {line}")
            confirmed = {
                f["policy_id"]
                for f in saved["findings"]
                if f["classification"] == "confirmed"
            }
            require(
                (saved["source_line"], saved["outcome"], saved["call_id"], confirmed)
                == (line, outcome, key, set(policies)),
                f"oracle mismatch at {line}",
            )
            require(
                (saved["decision"] == "VIOLATION") == bool(confirmed),
                f"violation precedence at {line}",
            )
            outcomes[outcome] += 1
            if saved["decision"]:
                decisions[saved["decision"]] += 1
        counts = {
            t: db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            for t in ("attempts", "audits", "findings", "runs")
        }
        distinct = db.execute("SELECT count(DISTINCT call_id) FROM audits").fetchone()[
            0
        ]
        integrity = [r[0] for r in db.execute("PRAGMA integrity_check")]
        fk = sum(1 for _ in db.execute("PRAGMA foreign_key_check"))
        require(integrity == ["ok"] and fk == 0, "database integrity")
        saved_summary = json.loads(db.execute("SELECT summary FROM runs").fetchone()[0])
        require(
            saved_summary == summary and summary["state"] == "completed",
            "run summary mismatch",
        )
    require(counts["audits"] == distinct == workload["unique"], "unique audit count")
    require(
        counts["attempts"] == workload["records"] and counts["runs"] == 1,
        "fresh ledger attempt/run count",
    )
    valid = workload["records"] - workload["invalid"]
    expected_counts = dict(
        received=workload["records"],
        emitted=workload["records"],
        outcomes=workload["records"],
        stored=workload["unique"],
        duplicate=workload["duplicates"],
        valid=valid,
        audited=valid,
        invalid=workload["invalid"],
        processing_errors=workload["invalid"],
        persistence_failures=0,
    )
    for field, expected_count in expected_counts.items():
        require(summary[field] == expected_count, f"workload mismatch: {field}")
    config = summary["config"]
    require(
        1 <= summary["peak_in_flight"] <= config["max_in_flight"],
        "observed work outside the configured window",
    )
    if config["mode"] == "hybrid":
        require(
            [config["model_fingerprint"], config["settings_fingerprint"]]
            == frozen_ids(),
            "deployed model differs from the frozen evaluation",
        )
    for name in ("PASS", "REVIEW", "VIOLATION", "stored", "duplicate", "invalid"):
        require(summary[name] == decisions[name] + outcomes[name], name)
    return dict(
        tables=counts,
        distinct_call_ids=distinct,
        integrity_check=integrity,
        foreign_key_errors=fk,
        output_sha256=checksum.hexdigest(),
        structured_oracle_matches=counts["attempts"],
        outcomes=dict(outcomes),
        decisions=dict(decisions),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--size", type=int, default=1000, help="distinct valid calls")
    p.add_argument("--seed", type=int, default=509)
    p.add_argument("--mode", choices=("hybrid", "deterministic"), default="hybrid")
    p.add_argument("--mixed", action="store_true")
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--max-in-flight", type=int)
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument(
        "--directory",
        type=Path,
        required=True,
        help="new directory for input, SQLite, JSONL and measurement",
    )
    p.add_argument("--profile", action="store_true")
    p.add_argument("--database", type=Path, help="new local database path")
    p.add_argument("--output", type=Path, help="new JSONL output path")
    args = p.parse_args()
    if args.size < 1 or (args.profile and args.workers != 1):
        p.error("use a positive size and profile only the inline worker")
    window = (
        (1 if args.workers == 1 else 2 * args.workers)
        if args.max_in_flight is None
        else args.max_in_flight
    )
    options = Options(args.workers, window, args.batch_size)
    if args.mode == "hybrid":
        model_dir = Path("output/semantic")
        try:
            manifest = json.loads((model_dir / "selection.json").read_bytes())
        except (OSError, ValueError) as exc:
            p.error(f"cannot read the frozen model selection: {exc}")
        if (
            not isinstance(manifest, dict)
            or manifest.get("mode") != "combined"
            or manifest.get("ids") != frozen_ids()
            or not (model_dir / "combined.json.gz").is_file()
        ):
            p.error(
                "restore the frozen combined model and selection before benchmarking"
            )
    root = args.directory
    database = args.database or root / "audit.sqlite"
    output = args.output or root / "output.jsonl"
    check_paths(
        database,
        output,
        root / "input.jsonl",
        root / "expected.jsonl",
        root / "measurement.json",
        Path("config/policies.json"),
    )
    wal = Path(str(database) + "-wal")
    if any(
        Path(str(database) + suffix).exists()
        for suffix in ("", "-wal", "-shm", "-journal")
    ):
        p.error("use a fresh SQLite path without existing ledger or sidecars")
    if output.exists():
        p.error("choose a new output file")
    root.mkdir(parents=True, exist_ok=False)
    workload = generate(root, args.size, args.seed, args.mixed)
    samples = array("d")
    native = []

    def observe(line, seconds):
        samples.append(seconds)
        if line == 1 and args.mode == "hybrid":
            from threadpoolctl import threadpool_info

            native.extend(
                {k: pool[k] for k in ("internal_api", "num_threads", "version")}
                for pool in threadpool_info()
            )

    profiler = cProfile.Profile() if args.profile else None
    if profiler:
        profiler.enable()
    start = perf_counter()
    # Reserve a new SQLite file even when two callers specify the same external path.
    database.touch(exist_ok=False)
    policy = load_policy(Path("config/policies.json"))
    with (
        storage.database(database) as db,
        (root / "input.jsonl").open("rb") as source,
        output.open("x", encoding="utf-8", newline="\n") as sink,
    ):
        summary = run_pipeline(
            source, sink, policy, options, db=db, mode=args.mode, observe=observe
        )
        journal = dict(
            mode=db.execute("PRAGMA journal_mode").fetchone()[0],
            synchronous=db.execute("PRAGMA synchronous").fetchone()[0],
            auto_checkpoint_pages=db.execute("PRAGMA wal_autocheckpoint").fetchone()[0],
            wal_bytes_before_close=wal.stat().st_size,
        )
    wall = perf_counter() - start
    if profiler:
        profiler.disable()
    peak = peak_resident_bytes()
    journal.update(
        database_bytes=database.stat().st_size,
        wal_bytes_after_close=wal.stat().st_size if wal.exists() else 0,
    )
    ordered = sorted(samples)
    result = dict(
        workload=workload,
        environment=dict(
            python=platform.python_version(),
            os=platform.platform(),
            processor=platform.processor(),
            logical_cpus=os.cpu_count(),
            sqlite=sqlite3.sqlite_version,
            native_pools=native,
            packages={d.metadata["Name"]: d.version for d in distributions()},
        ),
        wall_seconds=wall,
        records_per_second=workload["records"] / wall,
        latency_ms={
            f"p{q}": 1000 * ordered[math.ceil(q * len(ordered) / 100) - 1]
            for q in (50, 95, 99)
        },
        peak_process_resident_bytes=peak,
        sqlite=journal,
        summary=summary,
        reconciliation=reconcile(root, database, output, workload, summary),
    )
    if profiler:
        result["profile"] = dict(
            by_self=profile_rows(profiler, 2), by_cumulative=profile_rows(profiler, 3)
        )
    (root / "measurement.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(f"{workload['records']} attempts in {wall:.3f}s; reconciled {database}")


if __name__ == "__main__":
    main()
