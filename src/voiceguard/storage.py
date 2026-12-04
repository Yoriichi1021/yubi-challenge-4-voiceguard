"""Local SQLite ledger. Each connection belongs to its calling thread."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

from .domain import digest
from .stream import Assessment

APPLICATION_ID = 0x56474144
SCHEMA_VERSION = 1
SCHEMA = (
    """CREATE TABLE runs(
        run_id INTEGER PRIMARY KEY, started_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        finished_at TEXT, state TEXT NOT NULL, config TEXT NOT NULL, summary TEXT)""",
    """CREATE TABLE revision_claims(
        call_id TEXT NOT NULL, label_ref TEXT NOT NULL, revision TEXT NOT NULL,
        PRIMARY KEY(call_id,label_ref)) WITHOUT ROWID""",
    """CREATE TABLE audits(
        audit_id TEXT PRIMARY KEY NOT NULL, call_id TEXT NOT NULL,
        revision TEXT NOT NULL,
        header TEXT NOT NULL, canonical_hash TEXT NOT NULL,
        recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""",
    "CREATE INDEX audits_revision ON audits(call_id,revision)",
    """CREATE TABLE findings(
        audit_id TEXT NOT NULL REFERENCES audits, finding_id TEXT NOT NULL,
        position INTEGER NOT NULL, policy_id TEXT NOT NULL, body TEXT NOT NULL,
        PRIMARY KEY(audit_id,finding_id), UNIQUE(audit_id,position))""",
    "CREATE INDEX findings_policy ON findings(policy_id,audit_id)",
    """CREATE TABLE attempts(
        run_id INTEGER NOT NULL REFERENCES runs, source_line INTEGER NOT NULL,
        recorded_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, outcome TEXT NOT NULL,
        audit_id TEXT REFERENCES audits, call_id TEXT, processing_status TEXT NOT NULL,
        decision TEXT, severity TEXT, failure_result TEXT,
        PRIMARY KEY(run_id,source_line),
        CHECK ((audit_id IS NOT NULL AND failure_result IS NULL AND
                outcome IN ('stored','duplicate')) OR
               (audit_id IS NULL AND failure_result IS NOT NULL AND
                outcome IN ('invalid','worker_error','semantic_error',
                            'revision_conflict','integrity_conflict'))))""",
    "CREATE INDEX attempts_call ON attempts(call_id)",
    "CREATE INDEX attempts_audit ON attempts(audit_id)",
)


def encode(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


class SchemaError(ValueError):
    pass


@contextmanager
def database(path: Path, *, readonly=False, timeout=5.0):
    """Require an existing parent. Query connections cannot create files."""
    mode = "ro" if readonly else "rwc"
    with closing(
        sqlite3.connect(
            path.resolve().as_uri() + "?mode=" + mode, uri=True, timeout=timeout
        )
    ) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        if db.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise SchemaError("foreign keys unavailable")
        with db:
            db.execute("BEGIN" if readonly else "BEGIN IMMEDIATE")
            app = db.execute("PRAGMA application_id").fetchone()[0]
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if (
                not readonly
                and (app, version) == (0, 0)
                and not db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
            ):
                for ddl in SCHEMA:
                    db.execute(ddl)
                db.execute(f"PRAGMA application_id={APPLICATION_ID}")
                db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            elif (app, version) != (APPLICATION_ID, SCHEMA_VERSION):
                raise SchemaError("incompatible database schema")
        if not readonly:
            if db.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
                raise SchemaError("WAL unavailable")
            db.execute("PRAGMA synchronous=FULL")
        yield db


def start_run(db, config) -> int:
    with db:
        row = db.execute(
            "INSERT INTO runs(state,config) VALUES('running',?)", (encode(config),)
        )
    return row.lastrowid


def finish_run(db, run_id, state, summary):
    with db:
        db.execute(
            """UPDATE runs SET finished_at=CURRENT_TIMESTAMP,state=?,summary=?
                      WHERE run_id=?""",
            (state, encode(summary), run_id),
        )


def record(db, run_id: int, line: int, item: Assessment) -> dict:
    """Return an output envelope only after the attempt transaction commits."""
    result = asdict(item.result)
    key = result["audit_id"]
    outcome = item.outcome
    link = None
    with db:
        db.execute("BEGIN IMMEDIATE")
        if item.label_ref:
            claim = (result["call_id"], item.label_ref)
            db.execute(
                """INSERT INTO revision_claims VALUES(?,?,?)
                       ON CONFLICT(call_id,label_ref) DO NOTHING""",
                (*claim, result["revision"]),
            )
            existing = db.execute(
                """SELECT revision FROM revision_claims
                                   WHERE call_id=? AND label_ref=?""",
                claim,
            ).fetchone()
            if existing[0] != result["revision"]:
                outcome = "revision_conflict"
        if outcome == "audited":
            header = result.copy()
            findings = header.pop("findings")
            checksum = digest(result)
            inserted = db.execute(
                """INSERT INTO audits(audit_id,call_id,revision,header,canonical_hash)
                   VALUES(?,?,?,?,?) ON CONFLICT(audit_id) DO NOTHING""",
                (key, result["call_id"], result["revision"], encode(header), checksum),
            ).rowcount
            if inserted:
                db.executemany(
                    "INSERT INTO findings VALUES(?,?,?,?,?)",
                    (
                        (key, f["finding_id"], i, f["policy_id"], encode(f))
                        for i, f in enumerate(findings)
                    ),
                )
                outcome = "stored"
            elif (
                db.execute(
                    "SELECT canonical_hash FROM audits WHERE audit_id=?", (key,)
                ).fetchone()[0]
                == checksum
            ):
                outcome = "duplicate"
            else:
                outcome = "integrity_conflict"
            if outcome in ("stored", "duplicate"):
                link = key
        if outcome in ("integrity_conflict", "revision_conflict"):
            result.update(processing_status="ERROR", diagnostic=outcome)
            if result["decision"] != "VIOLATION":
                result["decision"] = None
        db.execute(
            """INSERT INTO attempts(run_id,source_line,outcome,audit_id,call_id,
                processing_status,decision,severity,failure_result)
                VALUES(?,?,?,?,?,?,?,?,?)""",
            (
                run_id,
                line,
                outcome,
                link,
                result["call_id"],
                result["processing_status"],
                result["decision"],
                result["severity"],
                None if link else encode(result),
            ),
        )
    return dict(run_id=run_id, source_line=line, outcome=outcome, **result)


def query(
    db,
    *,
    run_id=None,
    call_id=None,
    decision=None,
    processing_status=None,
    severity=None,
    policy_id=None,
) -> Iterator[dict]:
    """Stream attempt history with the full recorded result in original order."""
    filters = {
        "run_id": run_id,
        "call_id": call_id,
        "decision": decision,
        "processing_status": processing_status,
        "severity": severity,
    }
    clauses = [f"t.{name}=?" for name, value in filters.items() if value is not None]
    values = [value for value in filters.values() if value is not None]
    if policy_id is not None:
        clauses.append("""(EXISTS(SELECT 1 FROM findings f WHERE f.audit_id=t.audit_id
                           AND f.policy_id=?) OR EXISTS(SELECT 1
                           FROM json_each(t.failure_result,'$.findings') j
                           WHERE json_extract(j.value,'$.policy_id')=?))""")
        values.extend([policy_id, policy_id])
    sql = """SELECT t.*,a.header FROM attempts t LEFT JOIN audits a
             ON t.audit_id=a.audit_id"""
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    for row in db.execute(sql + " ORDER BY t.run_id,t.source_line", values):
        if row["failure_result"]:
            result = json.loads(row["failure_result"])
        else:
            result = json.loads(row["header"])
            result["findings"] = [
                json.loads(f[0])
                for f in db.execute(
                    "SELECT body FROM findings WHERE audit_id=? ORDER BY position",
                    (row["audit_id"],),
                )
            ]
        yield dict(
            run_id=row["run_id"],
            source_line=row["source_line"],
            outcome=row["outcome"],
            **result,
        )
