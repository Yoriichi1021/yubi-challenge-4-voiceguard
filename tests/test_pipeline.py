import json
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO, StringIO
from pathlib import Path
from threading import Event, Lock

import pytest

from voiceguard import cli, storage
from voiceguard.engine import audit_call
from voiceguard.pipeline import Options, run_pipeline
from voiceguard.policy import load_policy

POLICY = load_policy(Path("config/policies.json"))
CASES = Path("data/examples/adversarial-v1.jsonl").read_bytes().splitlines()
SAMPLE = Path("data/examples/call-v1.jsonl").read_bytes()


def test_ordered_pipeline_parity_replay_and_queries(tmp_path):
    workload = b"\n".join([*CASES, CASES[23]])
    path = tmp_path / "calls.db"
    with storage.database(path) as db:
        outputs = []
        for workers in (1, 4):
            sink = StringIO()
            stats = run_pipeline(
                BytesIO(workload), sink, POLICY, Options(workers, 5), db=db
            )
            rows = [json.loads(s) for s in sink.getvalue().splitlines()]
            outputs.append(
                [
                    {k: v for k, v in row.items() if k not in ("run_id", "outcome")}
                    for row in rows
                ]
            )
            assert rows == list(storage.query(db, run_id=stats["run_id"]))
            assert (stats["received"], stats["outcomes"], stats["emitted"]) == (
                26,
                26,
                26,
            )
            assert stats["valid"] == stats["audited"] == 25
            assert stats["invalid"] == stats["processing_errors"] == 1
            assert (stats["PASS"], stats["REVIEW"], stats["VIOLATION"]) == (4, 6, 15)
            assert stats["duplicate"] == (1 if workers == 1 else 25)
            assert stats["stored"] + stats["duplicate"] == 25
            assert (
                json.loads(
                    db.execute(
                        "SELECT summary FROM runs WHERE run_id=?", (stats["run_id"],)
                    ).fetchone()[0]
                )
                == stats
            )
        assert outputs[0] == outputs[1]
        assert [r["source_line"] for r in outputs[1]] == list(range(1, 27))
        assert rows[24]["call_id"] is None
        multi = rows[23]
        matching = list(
            storage.query(
                db,
                run_id=2,
                decision="VIOLATION",
                severity="CRITICAL",
                processing_status="OK",
                policy_id="P02",
                call_id=multi["call_id"],
            )
        )
        assert [r["source_line"] for r in matching] == [24, 26]


def test_blocked_first_record_bounds_entire_window(tmp_path):
    later_finished = Event()
    release = Event()
    guard = Lock()
    completed = 0
    raw = BytesIO(b"\n".join(CASES[:12]))
    first_id = json.loads(CASES[0])["call_id"]

    def slow(call, policy):
        nonlocal completed
        if call.call_id == first_id:
            assert release.wait(10)
        result = audit_call(call, policy)
        with guard:
            completed += 1
            if completed == 2:
                later_finished.set()
        return result

    def process():
        with storage.database(tmp_path / "slow.db") as db:
            return run_pipeline(
                raw, StringIO(), POLICY, Options(3, 3), db=db, evaluator=slow
            )

    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(process)
        try:
            assert later_finished.wait(10)
            assert completed == 2
            assert raw.tell() == sum(len(s) + 1 for s in CASES[:3])
        finally:
            release.set()
        stats = future.result(timeout=10)
    assert stats["peak_in_flight"] == 3 and stats["emitted"] == 12


def test_worker_retry_after_restart(tmp_path):
    def broken(call, policy):
        if call.call_id == json.loads(SAMPLE)["call_id"]:
            raise RuntimeError("private input")
        return audit_call(call, policy)

    path = tmp_path / "retry.db"
    with storage.database(path) as db:
        sink = StringIO()
        stats = run_pipeline(
            BytesIO(SAMPLE.rstrip() + b"\n" + CASES[23]),
            sink,
            POLICY,
            Options(2, 2),
            db=db,
            evaluator=broken,
        )
        assert stats["worker_error"] == stats["VIOLATION"] == 1
        assert "private input" not in sink.getvalue()
        failed = next(storage.query(db))
        assert failed["decision"] is None and failed["audit_id"] is None
    with storage.database(path) as db:
        stats = run_pipeline(BytesIO(SAMPLE), StringIO(), POLICY, Options(), db=db)
        assert stats["stored"] == 1
        assert len(list(storage.query(db))) == 3


def test_output_failure_commit_then_restart(tmp_path):
    class Full(StringIO):
        def write(self, text):
            raise OSError("full")

    path = tmp_path / "recover.db"
    with storage.database(path) as db, pytest.raises(OSError):
        run_pipeline(BytesIO(b"\n".join(CASES)), Full(), POLICY, Options(2, 3), db=db)
    with storage.database(path) as db:
        summary = json.loads(db.execute("SELECT summary FROM runs").fetchone()[0])
        assert summary["received"] == 3 and summary["state"] == "failed"
        assert summary["emitted"] == 0 and summary["stored"] == summary["outcomes"] == 1
        stats = run_pipeline(
            BytesIO(b"\n".join(CASES)), StringIO(), POLICY, Options(), db=db
        )
        assert stats["duplicate"] == 1 and stats["stored"] == 23


def test_pipeline_failed_transaction_and_lock(tmp_path):
    path = tmp_path / "fail.db"
    reports = []
    with storage.database(path, timeout=0.05) as db:
        db.execute("""CREATE TRIGGER deny BEFORE INSERT ON attempts
                   BEGIN SELECT RAISE(ABORT,'unwritable'); END""")
        sink = StringIO()
        with pytest.raises(sqlite3.IntegrityError):
            run_pipeline(
                BytesIO(SAMPLE), sink, POLICY, Options(), db=db, report=reports.append
            )
        assert not sink.getvalue() and not list(storage.query(db))
        assert db.execute("SELECT count(*) FROM audits").fetchone()[0] == 0
        assert (
            reports[-1]["persistence_failures"] == 1
            and reports[-1]["state"] == "failed"
        )
        with storage.database(path) as other:
            other.execute("BEGIN IMMEDIATE")
            with pytest.raises(sqlite3.OperationalError, match="locked"):
                run_pipeline(
                    BytesIO(SAMPLE),
                    sink,
                    POLICY,
                    Options(),
                    db=db,
                    report=reports.append,
                )
        assert reports[-1]["run_id"] is None and reports[-1]["outcomes"] == 0


def test_cli_database_guards_and_export(tmp_path, monkeypatch, capsys):
    def invoke(*args):
        monkeypatch.setattr(sys, "argv", ["voiceguard", *map(str, args)])
        return cli.main()

    path = tmp_path / "ledger.sqlite"
    args = [
        "audit",
        "--policy",
        "config/policies.json",
        "--input",
        "data/examples/adversarial-v1.jsonl",
        "--database",
        path,
    ]
    for flag, invalid in (
        ("--workers", 0),
        ("--max-in-flight", 257),
        ("--batch-size", 65),
    ):
        assert invoke(*args, flag, invalid) == 2
    assert invoke(*args, "--output", str(path) + "-wal") == 1
    assert invoke(*args, "--output", path) == 1
    assert invoke("query", "--database", path) == 1 and not path.exists()
    assert invoke(*args, "--workers", 2) == 0
    capsys.readouterr()
    out = tmp_path / "review.jsonl"
    assert (
        invoke("query", "--database", path, "--decision", "REVIEW", "--output", out)
        == 0
    )
    assert len(out.read_text().splitlines()) == 6 and not capsys.readouterr().out
    assert invoke("query", "--database", path, "--output", out) == 1


def test_abrupt_process_exit_recovers_committed_prefix(tmp_path):
    import subprocess

    path = tmp_path / "crash.db"
    script = """
import os, sys
from pathlib import Path
from io import StringIO
from voiceguard.storage import database
from voiceguard.pipeline import Options, run_pipeline
from voiceguard.policy import load_policy
with database(Path(sys.argv[1])) as db, open(sys.argv[2], 'rb') as source:
    run_pipeline(source, StringIO(), load_policy(Path(sys.argv[3])), Options(2, 3),
                 db=db, observe=lambda line, seconds: os._exit(83))
"""
    source = Path("data/examples/adversarial-v1.jsonl").resolve()
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            str(path),
            str(source),
            str(Path("config/policies.json").resolve()),
        ],
        cwd=tmp_path,
        timeout=15,
    )
    assert result.returncode == 83
    with storage.database(path) as db:
        assert tuple(db.execute("SELECT state,summary FROM runs").fetchone()) == (
            "running",
            None,
        )
        assert len(list(storage.query(db, run_id=1))) == 1
        with source.open("rb") as handle:
            summary = run_pipeline(handle, StringIO(), POLICY, Options(), db=db)
        assert (summary["stored"], summary["duplicate"], summary["invalid"]) == (
            23,
            1,
            1,
        )


def test_controlled_interrupt_closes_workers_and_marks_run(tmp_path):
    def interrupt(call, policy):
        raise KeyboardInterrupt

    with storage.database(tmp_path / "interrupt.db") as db:
        with pytest.raises(KeyboardInterrupt):
            run_pipeline(
                BytesIO(b"\n".join(CASES)),
                StringIO(),
                POLICY,
                Options(2, 2),
                db=db,
                evaluator=interrupt,
            )
        state, stats = db.execute("SELECT state,summary FROM runs").fetchone()
        assert state == "interrupted" and json.loads(stats)["outcomes"] == 0
        assert not list(storage.query(db))


def test_oversize_and_malformed_between_replayed_untrusted_transcripts(tmp_path):
    raw = json.loads(SAMPLE)
    marker = "fictional_private_49218"
    raw["turns"][0]["text"] = f"Review '{marker}'); DROP TABLE runs; --"
    record = json.dumps(raw).encode()
    oversized = b"x" * (POLICY.limits.line_bytes + 20)
    workload = b"\n".join((record, oversized, b"{", record))
    with storage.database(tmp_path / "hostile.db") as db:
        sink = StringIO()
        stats = run_pipeline(BytesIO(workload), sink, POLICY, Options(3, 2), db=db)
        rows = list(storage.query(db))
        assert [r["outcome"] for r in rows] == [
            "stored",
            "invalid",
            "invalid",
            "duplicate",
        ]
        assert rows[1]["diagnostic"] == "line_too_large"
        assert stats["peak_in_flight"] == 2
        assert marker not in sink.getvalue() and marker not in "\n".join(db.iterdump())
        assert [json.loads(line) for line in sink.getvalue().splitlines()] == rows
