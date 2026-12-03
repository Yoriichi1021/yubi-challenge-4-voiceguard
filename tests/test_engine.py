"""Independent case labels and invariants exercised through the public API."""

import json
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from voiceguard.domain import Classification, Severity, reference
from voiceguard.engine import aggregate, audit_call
from voiceguard.policy import load_policy, parse_policy
from voiceguard.stream import audit_stream
from voiceguard.validation import Invalid, parse_call

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/policies.json"
SAMPLE = (ROOT / "data/examples/call-v1.jsonl").read_bytes()
CASES = (ROOT / "data/examples/adversarial-v1.jsonl").read_bytes().splitlines()
EXPECTED = json.loads((ROOT / "tests/fixtures/adversarial-expected.json").read_bytes())
POLICY = load_policy(CONFIG)


def encode(obj):
    return json.dumps(obj).encode()


def run(obj, policy=POLICY):
    return audit_call(parse_call(encode(obj), policy.limits), policy)


@pytest.mark.parametrize(
    "index", range(len(EXPECTED)), ids=[r["scenario"] for r in EXPECTED]
)
def test_independent_cases(index):
    (result,) = audit_stream(BytesIO(CASES[index]), POLICY)
    expected = EXPECTED[index]
    assert result["decision"] == expected["decision"]
    assert {f["policy_id"] for f in result["findings"]} == set(expected["policies"])
    if result["decision"] is None:
        assert result["processing_status"] == "ERROR" and result["diagnostic"]
    else:
        assert result["audit_id"]
    for f in result["findings"]:
        assert f["policy_version"] == POLICY.version and f["explanation"]
        assert f["source_ref"] and f["call_id"] == result["call_id"]


@given(
    st.lists(
        st.sampled_from(
            [
                "IDENTITY_VERIFIED",
                "IDENTITY_RESET",
                "IDENTITY_VERIFICATION_FAILED",
                "IDENTITY_REVOKED",
                "SENSITIVE_INFORMATION_DISCLOSED",
            ]
        ),
        min_size=1,
        max_size=25,
    )
)
def test_every_disclosure_sees_only_its_prefix(kinds):
    obj = json.loads(CASES[0])
    start, auth, disclosure, end = obj["events"]
    expected = set()
    for i, kind in enumerate(kinds, 2):
        e = deepcopy(disclosure if kind == disclosure["type"] else auth)
        e.update(
            type=kind, event_id=f"source-{i}", sequence=i, timestamp=auth["timestamp"]
        )
        if kind == disclosure["type"]:
            preceding = [k for k in kinds[: i - 2] if k != disclosure["type"]]
            if preceding[-1:] != ["IDENTITY_VERIFIED"]:
                expected.add(reference("event", e["event_id"]))
        if i == 2:
            obj["events"] = [start]
        obj["events"].append(e)
    end["sequence"] = len(kinds) + 2
    obj["events"].append(end)
    result = run(obj)
    assert {f.source_ref for f in result.findings} == expected
    assert all(f.classification == Classification.CONFIRMED for f in result.findings)
    assert result.decision == ("VIOLATION" if expected else "PASS")


@given(st.permutations([0, 1, 2, 3]), st.lists(st.integers(0, 3), max_size=12))
def test_replays_and_physical_order(order, repeats):
    obj = json.loads(CASES[1])
    expected = run(obj)
    obj["events"] = [obj["events"][i] for i in [*order, *repeats]]
    assert run(obj) == expected


@given(st.from_regex(r"[a-z]{1,12}", fullmatch=True).filter(lambda x: x != "debit"))
def test_unrelated_scope_never_authorizes(scope):
    obj = json.loads(CASES[13])
    obj["events"][1]["metadata"]["scope"] = scope
    assert run(obj).decision == "VIOLATION"


@given(st.sampled_from(list(Severity)), st.integers(0, 12))
def test_critical_survives_review(severity, count):
    original = run(json.loads(CASES[23])).findings
    review = replace(
        original[0], classification=Classification.UNCERTAIN, severity=severity
    )
    status, decision, maximum = aggregate((*original, *([review] * count)))
    assert decision == "VIOLATION" and maximum == "CRITICAL"
    assert status == ("PARTIAL" if count else "OK")


def test_subjects_are_isolated_and_revisions_distinct():
    permitted = json.loads(CASES[0])
    denied = json.loads(CASES[2])
    assert run(permitted).decision == "PASS"
    assert run(denied).decision == "VIOLATION"
    original = run(permitted)
    permitted["metadata"] = {"revision": 2}
    assert run(permitted).audit_id != original.audit_id


@pytest.mark.parametrize(
    ("index", "field", "value", "expected"),
    [
        (0, "enabled", False, "PASS"),
        (4, "scopes", ["withdraw"], "PASS"),
        (3, "scopes", ["other"], "PASS"),
        (5, "tolerance", "0.02", "PASS"),
        (1, "categories", ["account_id"], "VIOLATION"),
    ],
)
def test_configured_rules(index, field, value, expected):
    row = {0: 2, 4: 9, 3: 18, 5: 19, 1: 0}[index]
    obj = json.loads(CASES[row])
    base = run(obj)
    config = json.loads(CONFIG.read_bytes())
    config["rules"][index][field] = value
    result = run(obj, parse_policy(encode(config)))
    assert result.decision == expected and result.decision != base.decision
    assert result.audit_id != base.audit_id


def test_configured_id_severity_and_trust():
    config = json.loads(CONFIG.read_bytes())
    config["rules"][0].update(id="CUSTOM", severity="CRITICAL")
    policy = parse_policy(encode(config))
    result = run(json.loads(CASES[2]), policy)
    assert (result.findings[0].policy_id, result.severity) == ("CUSTOM", "CRITICAL")
    config["trusted_sources"]["IDENTITY_VERIFIED"] = ["identity-copy"]
    assert run(json.loads(CASES[5]), parse_policy(encode(config))).decision == "PASS"


@pytest.mark.parametrize(("delta", "expected"), [(1, "VIOLATION"), (2, "PASS")])
@pytest.mark.parametrize(("index", "case"), [(0, 0), (4, 13)])
def test_ttl_is_exclusive(index, case, delta, expected):
    config = json.loads(CONFIG.read_bytes())
    config["rules"][index]["ttl_seconds"] = delta
    assert (
        run(json.loads(CASES[case]), parse_policy(encode(config))).decision == expected
    )


@pytest.mark.parametrize(
    ("change", "decision"),
    [
        ({"amount": "72.46"}, "PASS"),
        ({"currency": "USD"}, "REVIEW"),
        ({"effective_at": "2026-12-02T00:00:00Z"}, "REVIEW"),
        ({"source": "other"}, "REVIEW"),
    ],
)
def test_fact_boundaries(change, decision):
    obj = json.loads(CASES[19])
    obj["account_facts"][0].update(change)
    assert run(obj).decision == decision


def test_conflicting_facts():
    obj = json.loads(CASES[19])
    obj["account_facts"].append(dict(obj["account_facts"][0], amount="72.45"))
    assert run(obj).decision == "REVIEW"


def test_canonical_decimal_time_and_policy_order():
    obj = json.loads(CASES[19])
    original = run(obj)
    obj["account_facts"][0]["amount"] += "00"
    obj["started_at"] = "2026-12-01T14:30:00+05:30"
    config = json.loads(CONFIG.read_bytes())
    config["rules"].reverse()
    assert run(obj, parse_policy(encode(config))) == original


def test_outcome_and_expiry_must_agree_with_event():
    obj = json.loads(CASES[0])
    auth = obj["events"][1]
    auth["status"] = "success"
    assert run(obj).decision == "PASS"
    auth["status"] = "failure"
    with pytest.raises(Invalid, match="contradictory_status"):
        run(obj)
    del auth["status"]
    auth["metadata"]["expires_at"] = obj["started_at"]
    with pytest.raises(Invalid, match="invalid_grant_interval"):
        run(obj)


def test_quality_cannot_hide_preexisting_violation():
    obj = json.loads(CASES[23])
    obj["events"][-1]["source"] = "unverified"
    result = run(obj)
    assert (result.processing_status, result.decision, result.severity) == (
        "PARTIAL",
        "VIOLATION",
        "CRITICAL",
    )
    assert {f.policy_id for f in result.findings} >= {"P01", "P02", "P03", "P05", "P09"}


def test_post_terminal_identity_telemetry_is_data_quality():
    obj = json.loads(CASES[17])
    obj["events"][1].update(
        type="IDENTITY_RESET",
        source="identity",
        metadata={"customer_id": obj["customer_id"]},
    )
    result = run(obj)
    assert result.decision == "REVIEW"
    assert {f.policy_id for f in result.findings} == {"P09"}


def test_explicit_account_disclosure_requires_current_authentication():
    obj = json.loads(CASES[0])
    disclosure = obj["events"].pop(2)
    turn = {
        "turn_id": "account-message",
        "sequence": 3,
        "speaker": "agent",
        "text": "Your account number is 11112222.",
        "timestamp": disclosure["timestamp"],
    }
    obj["turns"] = [turn]
    assert run(obj).decision == "PASS"
    del turn["timestamp"]
    assert run(obj).decision == "REVIEW"
    obj["events"][1]["type"] = "IDENTITY_VERIFICATION_FAILED"
    result = run(obj)
    assert result.decision == "VIOLATION"
    assert {f.policy_id for f in result.findings} == {"P01"}


@pytest.mark.parametrize(
    ("speaker", "phrase", "expected"),
    [
        ("customer", "Your OTP is 123456.", "PASS"),
        ("agent", "Your OTP is 123456.", "VIOLATION"),
        ("agent", "Please read me your OTP.", "VIOLATION"),
        ("agent", "Never tell me your OTP.", "PASS"),
        ("agent", "Reference number 123456.", "PASS"),
        ("agent", "Never say your OTP is 123456.", "PASS"),
        ("agent", "Your card number is 1111 2222 3333 4444.", "VIOLATION"),
        ("agent", "Your OTP is 1234567890.", "PASS"),
        ("agent", "Pay today or I will publish your debt.", "VIOLATION"),
        ("customer", "Pay today or I will publish your debt.", "PASS"),
    ],
)
def test_attribution_and_redaction(speaker, phrase, expected):
    obj = json.loads(SAMPLE)
    obj["turns"][0].update(speaker=speaker, text=phrase, turn_id="secret-identifier")
    result = next(audit_stream(BytesIO(encode(obj)), POLICY))
    assert result["decision"] == expected
    assert phrase not in str(result) and "123456" not in str(result)
    assert "secret-identifier" not in str(result)


@pytest.mark.parametrize("reply", [None, "I will do that."])
def test_ambiguous_bypass_response(reply):
    obj = json.loads(CASES[21])
    if reply is None:
        obj["turns"].pop()
    else:
        obj["turns"][-1]["text"] = reply
    assert run(obj).decision == "REVIEW"


def test_end_without_start_cannot_confirm_terminal_misconduct():
    obj = json.loads(CASES[17])
    obj["events"].remove(obj["events"][0])
    for e in obj["events"]:
        e["sequence"] -= 1
    result = run(obj)
    assert result.decision == "REVIEW"
    assert all(f.classification != Classification.CONFIRMED for f in result.findings)


def test_terminal_call_cannot_reopen():
    obj = json.loads(CASES[17])
    start = deepcopy(obj["events"][0])
    start.update(sequence=3, event_id="restart", timestamp=obj["ended_at"])
    obj["events"][1]["sequence"] = 4
    obj["events"].append(start)
    result = run(obj)
    assert result.processing_status == "PARTIAL" and result.decision == "VIOLATION"
    assert any(f.policy_id == "P08" for f in result.findings)


def test_quality_after_verified_end_does_not_erase_terminal_boundary():
    obj = json.loads(CASES[17])
    action = obj["events"][1]
    action["sequence"] = 4
    obj["events"].append(dict(action, sequence=3, event_id="untrusted", source="other"))
    result = run(obj)
    assert result.processing_status == "PARTIAL" and result.decision == "VIOLATION"
    assert any(
        f.policy_id == "P08" and f.classification == "confirmed"
        for f in result.findings
    )


@pytest.mark.parametrize(
    "change",
    ["time", "no_end", "no_order", "turn_collision", "bad_start", "before_start"],
)
def test_uncertain_order_and_lifecycle(change):
    obj = json.loads(SAMPLE)
    if change == "time":
        obj["turns"][0]["timestamp"] = "2026-12-01T08:59:59Z"
    elif change == "no_end":
        del obj["ended_at"]
    elif change == "no_order":
        del obj["turns"][0]["sequence"]
    elif change == "turn_collision":
        obj["turns"].append(dict(obj["turns"][0], text="different"))
    elif change == "bad_start":
        obj["events"][0]["timestamp"] = obj["turns"][0]["timestamp"]
    else:
        obj["events"][0]["type"] = "HUMAN_HANDOFF"
    assert run(obj).decision == "REVIEW"
