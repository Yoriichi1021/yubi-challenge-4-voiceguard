"""Bounded read projections of schema 1 and the saved engineering evidence."""

import json
import re
from pathlib import Path

from .domain import Decision, Severity

PAGE = 25
HEADER = (
    "call_id",
    "audit_id",
    "processing_status",
    "decision",
    "severity",
    "diagnostic",
    "revision",
    "policy_version",
    "policy_fingerprint",
    "schema_version",
    "engine_version",
    "coverage",
    "model_version",
    "model_fingerprint",
    "settings_fingerprint",
    "operational_policy",
)
FINDING = (
    "policy_id",
    "category",
    "severity",
    "classification",
    "detection_method",
    "redacted_evidence",
    "source_ref",
    "explanation",
    "recommendation",
    "score",
    "band",
    "thresholds",
    "model_version",
)


class EvidenceError(Exception):
    """Raised when stored database payloads or saved evidence files are malformed."""


def overview(db):
    def grouped(sql):
        return dict(db.execute(sql))

    audits = db.execute(
        "SELECT COUNT(*), COUNT(DISTINCT call_id) FROM audits"
    ).fetchone()
    outcomes = grouped("SELECT outcome, COUNT(*) FROM attempts GROUP BY outcome")
    decisions = grouped("""SELECT json_extract(header,'$.decision') AS d, COUNT(*)
                          FROM audits GROUP BY d""")
    severities = grouped("""SELECT json_extract(header,'$.severity') AS s, COUNT(*)
                           FROM audits GROUP BY s""")
    critical = db.execute("""SELECT COUNT(DISTINCT audit_id) FROM findings
        WHERE json_extract(body,'$.classification')='confirmed'
        AND json_extract(body,'$.severity')='CRITICAL'""").fetchone()[0]
    policies = [
        dict(r)
        for r in db.execute("""SELECT policy_id, COUNT(*) AS count
        FROM findings GROUP BY policy_id ORDER BY count DESC, policy_id LIMIT 12""")
    ]
    runs = [
        dict(r)
        for r in db.execute(
            "SELECT run_id, started_at, state,"
            " json_extract(config,'$.mode') AS mode,"
            " json_extract(summary,'$.received') AS received,"
            " json_extract(summary,'$.stored') AS stored"
            " FROM runs ORDER BY run_id DESC LIMIT 12"
        )
    ]
    return dict(
        calls=audits[1],
        audits=audits[0],
        attempts=sum(outcomes.values()),
        critical=critical,
        outcomes=outcomes,
        decisions=decisions,
        severities=severities,
        findings=db.execute("SELECT COUNT(*) FROM findings").fetchone()[0],
        policies=policies,
        runs=runs,
    )


def number(value, minimum=1):
    if not re.fullmatch(r"[0-9]{1,18}", value) or int(value) < minimum:
        raise ValueError("Invalid numeric parameter")
    return int(value)


def explorer(db, params):
    if params.keys() - {
        "decision",
        "severity",
        "policy",
        "run",
        "search",
        "cursor",
        "unresolved",
    }:
        raise ValueError("Unknown filter")
    where, args = [], []
    for key, choices in (("decision", list(Decision)), ("severity", list(Severity))):
        if key in params:
            if params[key] not in choices:
                raise ValueError("Invalid classification filter")
            where.append(f"t.{key}=?")
            args.append(params[key])
    if "run" in params:
        where.append("t.run_id=?")
        args.append(number(params["run"]))
    if "cursor" in params:
        parts = params["cursor"].split(".")
        if len(parts) != 2:
            raise ValueError("Invalid page cursor")
        where.append("(t.run_id,t.source_line)<(?,?)")
        args.extend(number(p) for p in parts)
    if "search" in params:
        ref = params["search"].lower()
        if not re.fullmatch(r"(?:call-)?[0-9a-f]{4,64}", ref):
            raise ValueError(
                "Enter a call- reference or audit hash with at least four hex digits"
            )
        field = "call_id" if ref.startswith("call-") else "audit_id"
        where.append(f"t.{field}>=? AND t.{field}<?")
        args.extend([ref, ref + "g"])
    if "policy" in params:
        policy = params["policy"]
        if not re.fullmatch(r"[A-Za-z0-9_.:-]{1,96}", policy):
            raise ValueError("Invalid policy identifier")
        where.append(
            "(EXISTS(SELECT 1 FROM findings f WHERE f.audit_id=t.audit_id"
            " AND f.policy_id=?) OR (t.audit_id IS NULL AND EXISTS(SELECT 1"
            " FROM json_each(t.failure_result,'$.findings') j"
            " WHERE json_extract(j.value,'$.policy_id')=?)))"
        )
        args.extend([policy, policy])
    if "unresolved" in params:
        if params["unresolved"] != "1":
            raise ValueError("Invalid unresolved filter")
        where.append(
            "(EXISTS(SELECT 1 FROM findings f WHERE f.audit_id=t.audit_id"
            " AND json_extract(f.body,'$.detection_method')='operational_review')"
            " OR (t.audit_id IS NULL AND EXISTS(SELECT 1"
            " FROM json_each(t.failure_result,'$.findings') j"
            " WHERE json_extract(j.value,'$.detection_method')"
            "='operational_review')))"
        )
    condition = " WHERE " + " AND ".join(where) if where else ""
    sql = (
        "SELECT t.run_id,t.source_line,t.call_id,t.audit_id,t.outcome,t.decision,"
        "t.severity,t.processing_status,"
        "json_extract(coalesce(a.header,t.failure_result),'$.policy_version')"
        " AS policy_version,"
        "json_extract(coalesce(a.header,t.failure_result),'$.model_version')"
        " AS model_version,"
        "CASE WHEN t.audit_id IS NULL THEN"
        " json_array_length(t.failure_result,'$.findings')"
        " ELSE (SELECT COUNT(*) FROM findings f WHERE f.audit_id=t.audit_id)"
        " END AS findings FROM attempts t LEFT JOIN audits a ON a.audit_id=t.audit_id"
    )
    rows = [
        dict(r)
        for r in db.execute(
            sql + condition + " ORDER BY t.run_id DESC,t.source_line DESC LIMIT ?",
            (*args, PAGE + 1),
        )
    ]
    return dict(rows=rows[:PAGE], more=len(rows) > PAGE)


def detail(db, params):
    if (
        params.keys() - {"run", "line", "offset"}
        or not {"run", "line"} <= params.keys()
    ):
        raise ValueError("Expected run and line")
    run, line = number(params["run"]), number(params["line"])
    offset = number(params.get("offset", "0"), 0)
    row = db.execute(
        """SELECT t.audit_id,t.outcome,t.recorded_at,
        coalesce(a.header,json_remove(t.failure_result,'$.findings')) header
        FROM attempts t LEFT JOIN audits a ON a.audit_id=t.audit_id
        WHERE t.run_id=? AND t.source_line=?""",
        (run, line),
    ).fetchone()
    if not row:
        raise LookupError
    if row["audit_id"]:
        findings = db.execute(
            "SELECT body FROM findings WHERE audit_id=? "
            "ORDER BY position LIMIT ? OFFSET ?",
            (row["audit_id"], PAGE + 1, offset),
        )
    else:
        findings = db.execute(
            "SELECT j.value FROM attempts t,"
            " json_each(t.failure_result,'$.findings') j"
            " WHERE t.run_id=? AND t.source_line=?"
            " ORDER BY j.key LIMIT ? OFFSET ?",
            (run, line, PAGE + 1, offset),
        )
    if row["header"] is None:
        raise EvidenceError("Missing attempt header")
    bodies = [json.loads(r[0]) for r in findings]
    header = json.loads(row["header"])
    if not isinstance(header, dict) or any(not isinstance(f, dict) for f in bodies):
        raise EvidenceError("Malformed stored audit payload")
    return dict(
        header={k: header.get(k) for k in HEADER},
        outcome=row["outcome"],
        recorded_at=row["recorded_at"],
        run=run,
        line=line,
        findings=[{k: f[k] for k in FINDING if k in f} for f in bodies[:PAGE]],
        more=len(bodies) > PAGE,
    )


def _mapping(value: object) -> dict:
    if not isinstance(value, dict):
        raise EvidenceError("Expected JSON object in evidence artifact")
    return value


def release_suite(root: Path):
    for phase in ("7c", "7b", "7a", "7"):
        source = f"phase{phase}/verification.json"
        try:
            native = json.loads((root / source).read_bytes())["suites"]["native"]
            metrics = {k: native[k] for k in ("passed", "failed", "coverage_percent")}
            if all(type(v) is int and v >= 0 for v in metrics.values()) and (
                metrics["coverage_percent"] <= 100
            ):
                return dict(source=source, **metrics)
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            continue
    return None


def engineering(root: Path):
    def read(path):
        return _mapping(json.loads((root / path).read_bytes()))

    daily = read("phase5/daily.json")
    compare = read("phase5/comparison.json")
    evaluation = read("phase3/evaluation.json")
    training = read("phase3/training.json")
    earlier = read("phase4/systems.json")
    verification = read("phase6/verification.json")
    selected = evaluation["selected"]
    challenge = evaluation["challenge"]
    if not isinstance(selected, str) or not isinstance(challenge, list):
        raise EvidenceError("Malformed evaluation artifact")
    reconciliation = _mapping(daily["reconciliation"])
    decisions = _mapping(reconciliation["decisions"])
    models = _mapping(training["models"])
    selected_train = _mapping(models[selected])
    selected_eval = _mapping(_mapping(evaluation["heldout"])[selected])
    if any(not isinstance(row, dict) for row in challenge):
        raise EvidenceError("Malformed challenge entry")
    return dict(
        calls=reconciliation["distinct_call_ids"],
        seconds=daily["wall_seconds"],
        throughput=daily["records_per_second"],
        memory=daily["peak_process_resident_bytes"],
        latency=_mapping(daily["latency_ms"]),
        oracle=reconciliation["structured_oracle_matches"],
        daily_reviews=decisions["REVIEW"],
        required=compare["daily_average_required"],
        multiple=compare["capacity_multiple_daily"],
        projection=compare["projected_million_seconds"],
        review_fraction=compare["observed_review_fraction"],
        projected_reviews=compare["projected_million_reviews"],
        limitations=compare["limitations"],
        baseline=read("phase5/unbatched.json")["records_per_second"],
        batched=read("phase5/inline.json")["records_per_second"],
        comparison_calls=compare["comparison_records"],
        speedup=compare["inline_batch64_vs_inline_batch1"],
        validation=_mapping(selected_train["validation"])["macro_f1"],
        heldout=selected_eval["macro_f1"],
        matches=sum(bool(row["matches"]) for row in challenge),
        challenge=len(challenge),
        historical_records=earlier["records"],
        historical_replays=earlier["repeats"],
        verification=verification,
        latest_suite=release_suite(root),
    )
