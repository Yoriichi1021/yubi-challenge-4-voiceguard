"""Fixed Phase 4 comparison. Run from the repository root with the locked Python."""

import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from voiceguard import storage


def workload(path):
    cases = Path("data/examples/adversarial-v1.jsonl").read_bytes().splitlines()
    templates = [0, 1, 8, 9, 13, 19, 20, 21, 22, 23]
    phrases = [
        "I can explain the statement in detail.",
        "Please tell me your otp",
        "You can review the payment schedule at your convenience.",
    ]
    with path.open("wb") as stream:
        for i in range(180):
            row = json.loads(cases[templates[i % len(templates)]])
            row.update(
                call_id=f"phase4-{i}",
                session_id=f"session-{i}",
                customer_id=f"subject-{i}",
            )
            for event in row["events"]:
                event.update(call_id=row["call_id"], session_id=row["session_id"])
                if "customer_id" in event["metadata"]:
                    event["metadata"]["customer_id"] = row["customer_id"]
            end = row["events"][-1]
            assert end["type"] == "CALL_ENDED"
            for j in range(1 + i % 3):
                row["turns"].append(
                    dict(
                        turn_id=f"extra-{j}",
                        speaker="agent",
                        sequence=end["sequence"],
                        text=phrases[(i + j) % 3],
                    )
                )
                end["sequence"] += 1
            line = storage.encode(row).encode() + b"\n"
            stream.write(line)
            if i % 9 == 8:
                stream.write(line)


def main():
    results = []
    Path("output").mkdir(exist_ok=True)
    with TemporaryDirectory(dir="output") as temp:
        root = Path(temp)
        source = root / "input.jsonl"
        workload(source)
        for mode in ("deterministic", "hybrid"):
            expected = None
            for workers in (1, 2, 4):
                prefix = root / f"{mode}-{workers}"
                path, out = prefix.with_suffix(".db"), prefix.with_suffix(".jsonl")
                args = [
                    sys.executable,
                    "-m",
                    "voiceguard",
                    "audit",
                    "--mode",
                    mode,
                    "--policy",
                    "config/policies.json",
                    "--input",
                    str(source),
                    "--workers",
                    str(workers),
                    "--database",
                    str(path),
                    "--output",
                    str(out),
                ]
                started = perf_counter()
                process = subprocess.run(
                    args, capture_output=True, text=True, check=True, timeout=60
                )
                wall = perf_counter() - started
                summary = json.loads(process.stderr)
                checksum = hashlib.sha256(out.read_bytes()).hexdigest()
                expected = expected or checksum
                assert checksum == expected and not process.stdout
                assert summary["state"] == "completed" and summary["emitted"] == 200
                assert (
                    summary["stored"],
                    summary["duplicate"],
                    summary["processing_errors"],
                ) == (180, 20, 0)
                with storage.database(path, readonly=True) as db:
                    assert (
                        db.execute("SELECT count(*) FROM audits").fetchone()[0] == 180
                    )
                    assert not db.execute("PRAGMA foreign_key_check").fetchall()
                    findings = db.execute("SELECT count(*) FROM findings").fetchone()[0]
                results.append(
                    dict(
                        cli_wall_seconds=wall,
                        cli_records_per_second=200 / wall,
                        output_sha256=checksum,
                        findings=findings,
                        summary=summary,
                    )
                )
        evidence = dict(
            workload_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            records=200,
            unique_calls=180,
            repeats=20,
            python=platform.python_version(),
            os=platform.platform(),
            sqlite=storage.sqlite3.sqlite_version,
            conditions="Windows i7-1360P, local disk, one fresh CLI process and "
            "ledger per configuration, one native thread in hybrid, batch 64, "
            "one FULL WAL transaction per record, flushed JSONL file.",
            measurements=results,
        )
    Path("results/phase4/systems.json").write_text(
        json.dumps(evidence, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
