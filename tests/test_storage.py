import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from threading import Barrier

import pytest

from voiceguard import storage
from voiceguard.policy import load_policy, parse_policy
from voiceguard.stream import assess

POLICY = load_policy(Path("config/policies.json"))
RAW = Path("data/examples/adversarial-v1.jsonl").read_bytes().splitlines()[23]


def counts(db):
    return tuple(
        db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        for table in ("audits", "findings", "attempts", "revision_claims")
    )


def test_schema_reopen_foreign_keys_and_safe_open(tmp_path):
    path = tmp_path / "ledger.db"
    with pytest.raises(sqlite3.OperationalError), storage.database(path, readonly=True):
        pass
    assert not path.exists()
    with storage.database(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == storage.SCHEMA_VERSION
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert db.execute("PRAGMA synchronous").fetchone()[0] == 2
        with pytest.raises(sqlite3.IntegrityError), db:
            db.execute("INSERT INTO findings VALUES('absent','f',1,'P01','{}')")
    with pytest.raises(sqlite3.ProgrammingError):
        db.execute("SELECT 1")
    with storage.database(path) as db:
        db.execute("PRAGMA user_version=999")
    with pytest.raises(storage.SchemaError), storage.database(path):
        pass
    foreign = tmp_path / "foreign.db"
    with closing(sqlite3.connect(foreign)) as db:
        db.execute("CREATE TABLE important(value)")
    with pytest.raises(storage.SchemaError), storage.database(foreign):
        pass
    with (
        pytest.raises(sqlite3.OperationalError),
        storage.database(tmp_path / "absent" / "a.db"),
    ):
        pass


def test_revision_claims_replay_configuration_and_conflicts(tmp_path):
    def item(label="v1", note="first", policy=POLICY):
        row = json.loads(RAW) | {"metadata": {"description": note}}
        if label:
            row["revision"] = label
        return assess(json.dumps(row).encode(), policy)

    cfg = json.loads(Path("config/policies.json").read_bytes())
    cfg["version"] = "another"
    changed = parse_policy(json.dumps(cfg).encode())
    with storage.database(tmp_path / "a.db") as db:
        run = storage.start_run(db, {})
        attempts = [
            item(),
            item(),
            item("v2"),
            item(note="changed"),
            item(policy=changed),
            item(None),
            item(None, "changed"),
        ]
        rows = [storage.record(db, run, i, a) for i, a in enumerate(attempts, 1)]
        assert [r["outcome"] for r in rows] == [
            "stored",
            "duplicate",
            "stored",
            "revision_conflict",
            "stored",
            "stored",
            "stored",
        ]
        assert (
            rows[3]["decision"] == "VIOLATION"
            and rows[3]["processing_status"] == "ERROR"
        )
        assert counts(db) == (5, 5 * len(attempts[0].result.findings), 7, 2)
        bad = replace(
            attempts[0], result=replace(attempts[0].result, coverage="changed")
        )
        conflict = storage.record(db, run, 8, bad)
        assert conflict["outcome"] == "integrity_conflict"
        assert list(storage.query(db))[0]["coverage"] == attempts[0].result.coverage
        assert (
            len(list(storage.query(db, policy_id="P01", processing_status="ERROR")))
            == 2
        )
        assert not list(storage.query(db, call_id="' OR 1=1 --"))
        snapshot = "\n".join(db.iterdump())
        raw = json.loads(RAW)
        assert raw["call_id"] not in snapshot and raw["session_id"] not in snapshot
        assert '"description":"first"' not in snapshot


def test_i12_race_independent_writers(tmp_path):
    path = tmp_path / "race.db"
    item = assess(RAW, POLICY)
    with storage.database(path) as db:
        runs = [storage.start_run(db, {}) for _ in range(4)]
    barrier = Barrier(4)

    def submit(run):
        with storage.database(path) as conn:
            barrier.wait(timeout=10)
            return storage.record(conn, run, 1, item)["outcome"]

    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(submit, runs)) == ["duplicate"] * 3 + ["stored"]
    with storage.database(path, readonly=True) as db:
        assert counts(db) == (1, len(item.result.findings), 4, 0)
        assert not db.execute("PRAGMA foreign_key_check").fetchall()


def test_i12_rollback_mid_findings_and_recover(tmp_path):
    item = assess(json.dumps(json.loads(RAW) | {"revision": "first"}).encode(), POLICY)
    with storage.database(tmp_path / "rollback.db") as db:
        run = storage.start_run(db, {})
        db.execute("""CREATE TRIGGER reject_second BEFORE INSERT ON findings
                      WHEN NEW.position=1 BEGIN SELECT RAISE(ABORT,'injected'); END""")
        with pytest.raises(sqlite3.IntegrityError):
            storage.record(db, run, 1, item)
        assert counts(db) == (0, 0, 0, 0)
        db.execute("DROP TRIGGER reject_second")
        assert storage.record(db, run, 1, item)["outcome"] == "stored"
        assert counts(db) == (1, len(item.result.findings), 1, 1)


def test_sensitive_transcript_and_authoritative_amount_withheld(tmp_path):
    raw = json.loads(
        Path("data/examples/adversarial-v1.jsonl").read_bytes().splitlines()[19]
    )
    raw["account_facts"][0]["amount"] = "491378.92"
    end = raw["events"][-1]
    raw["turns"].append(
        dict(
            turn_id="private-turn",
            speaker="agent",
            sequence=end["sequence"],
            text="Your otp is 739185.",
        )
    )
    end["sequence"] += 1
    raw["revision"] = "private-label"
    item = assess(json.dumps(raw).encode(), POLICY)
    assert item.result.decision == "VIOLATION"
    with storage.database(tmp_path / "redacted.db") as db:
        run = storage.start_run(db, {})
        row = storage.record(db, run, 1, item)
        assert len(row["findings"]) >= 2
        text = "\n".join(db.iterdump())
        assert all(
            value not in text
            for value in (
                "739185",
                "491378.92",
                "private-turn",
                "private-label",
                raw["call_id"],
            )
        )


def test_concurrent_conflicting_revision_has_one_winner_across_retries(tmp_path):
    raw = json.loads(Path("data/examples/call-v1.jsonl").read_bytes())
    raw["revision"] = "explicit-v1"
    versions = []
    for text in ("Review the statement.", "Please check the payment date."):
        raw["turns"][0]["text"] = text
        versions.append(assess(json.dumps(raw).encode(), POLICY))
    path = tmp_path / "revision.db"
    with storage.database(path) as db:
        runs = [storage.start_run(db, {}) for _ in versions]
    ready = Barrier(2)

    def race(pair):
        run, item = pair
        with storage.database(path) as db:
            ready.wait(timeout=10)
            return storage.record(db, run, 1, item)

    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(race, zip(runs, versions, strict=True)))
    assert sorted(r["outcome"] for r in rows) == ["revision_conflict", "stored"]
    winner = next(r for r in rows if r["outcome"] == "stored")
    loser = next(r for r in rows if r["outcome"] == "revision_conflict")
    assert winner["decision"] == "PASS" and loser["decision"] is None
    with storage.database(path) as db:
        run = storage.start_run(db, {})
        for i, item in enumerate(versions, 1):
            replay = storage.record(db, run, i, item)
            expected = (
                "duplicate"
                if item.result.revision == winner["revision"]
                else "revision_conflict"
            )
            assert replay["outcome"] == expected
        assert counts(db) == (1, 0, 4, 1)
        assert (
            db.execute("SELECT revision FROM revision_claims").fetchone()[0]
            == winner["revision"]
        )
