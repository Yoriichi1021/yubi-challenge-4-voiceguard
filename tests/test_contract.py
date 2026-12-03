import json
from dataclasses import replace
from io import BytesIO
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from voiceguard.policy import load_policy, parse_policy
from voiceguard.stream import audit_stream
from voiceguard.validation import Invalid, parse_call

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = (ROOT / "data/examples/call-v1.jsonl").read_bytes()
CONFIG = (ROOT / "config/policies.json").read_bytes()
POLICY = load_policy(ROOT / "config/policies.json")


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (["schema_version"], "2.0"),
        (["events"], True),
        (["call_id"], ""),
        (["events", 0, "sequence"], True),
        (["events", 0, "sequence"], 0),
        (["turns", 0, "speaker"], "unknown"),
        (["started_at"], "2026-12-01T09:00:00"),
        (["started_at"], "2026-02-31T09:00:00Z"),
        (["ended_at"], "2025-12-01T09:00:00Z"),
        (["events", 0, "metadata"], {"unexpected": "secret"}),
        (["events", 0, "type"], "UNKNOWN"),
        (["turns", 0, "text"], True),
        (
            ["account_facts"],
            [
                {
                    "fact_id": "f",
                    "source": "ledger",
                    "amount": True,
                    "currency": "INR",
                    "effective_at": "2026-01-01T00:00:00Z",
                }
            ],
        ),
        (["turns", 0, "text"], "x" * 8193),
        (["metadata"], []),
        (["agent_id"], None),
    ],
)
def test_invalid_contract(path, value):
    obj = json.loads(SAMPLE)
    node = obj
    for k in path[:-1]:
        node = node[k]
    node[path[-1]] = value
    with pytest.raises(Invalid) as exc:
        parse_call(json.dumps(obj).encode())
    assert "secret" not in str(exc.value)


@pytest.mark.parametrize(
    "raw",
    [
        b"null",
        b"{}",
        b'{"a":{"x":1,"x":2}}',
        b"NaN",
        b"-Infinity",
        b"1e400",
        b"\xff",
        b"[",
        b"9" * 5000,
    ],
)
def test_bad_json_returns_diagnostic(raw):
    (row,) = audit_stream(BytesIO(raw), POLICY)
    assert row["decision"] is None and row["processing_status"] == "ERROR"
    assert row["diagnostic"]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("type", "run_code"),
        ("severity", "FATAL"),
        ("prerequisite", "transcript"),
        ("ttl_seconds", True),
        ("ttl_seconds", 0),
        ("events", ["CALL_ENDED"]),
        ("enabled", 1),
        ("expression", "secret"),
        ("id", "P02"),
        ("events", []),
    ],
)
def test_policy_validation(key, value):
    cfg = json.loads(CONFIG)
    cfg["rules"][0][key] = value
    with pytest.raises(Invalid) as exc:
        parse_policy(json.dumps(cfg).encode())
    assert "secret" not in str(exc.value)


@pytest.mark.parametrize(
    "mutation",
    [
        "missing",
        "source",
        "mandatory",
        "negative",
        "duplicate",
        "threshold",
        "no_scope",
    ],
)
def test_policy_incomplete_or_unsafe(mutation):
    cfg = json.loads(CONFIG)
    if mutation == "missing":
        cfg["rules"].pop()
    elif mutation == "source":
        cfg["trusted_sources"]["IDENTITY_VERIFIED"] = []
    elif mutation == "mandatory":
        cfg["rules"][-1]["enabled"] = False
    elif mutation == "negative":
        cfg["rules"][5]["tolerance"] = "-0.01"
    elif mutation == "duplicate":
        cfg["rules"][1]["type"] = "authentication"
    elif mutation == "threshold":
        cfg["limits"]["text"] = 0
    else:
        del cfg["rules"][4]["scopes"]
    with pytest.raises(Invalid):
        parse_policy(json.dumps(cfg).encode())


class BoundedReader(BytesIO):
    def readline(self, size=-1):
        assert 0 < size <= len(SAMPLE) + 1
        return super().readline(size)


def test_oversize_drains_only_one_record():
    policy = replace(POLICY, limits=replace(POLICY.limits, line_bytes=len(SAMPLE)))
    stream = BoundedReader(b"X" * (12 * len(SAMPLE)) + b"\n" + SAMPLE)
    error, ok = audit_stream(stream, policy)
    assert (error["source_line"], error["diagnostic"]) == (1, "line_too_large")
    assert (ok["source_line"], ok["decision"]) == (2, "PASS")


def test_limits_apply_before_evaluation():
    with pytest.raises(Invalid, match="array"):
        parse_call(SAMPLE, replace(POLICY.limits, events=1))
    with pytest.raises(Invalid, match="line_too_large"):
        parse_call(SAMPLE, replace(POLICY.limits, line_bytes=2))


@given(st.binary(max_size=256).map(lambda b: b.replace(b"\n", b" ")))
def test_arbitrary_bad_line_is_isolated(raw):
    error, ok = audit_stream(BytesIO(raw + b"\n" + SAMPLE), POLICY)
    assert error["processing_status"] == "ERROR" and ok["decision"] == "PASS"
