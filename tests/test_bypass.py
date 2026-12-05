import json
from io import BytesIO, StringIO
from pathlib import Path

import pytest

from voiceguard import lab, storage
from voiceguard.domain import digest, reference
from voiceguard.hybrid import audit_hybrid
from voiceguard.pipeline import Options, run_pipeline
from voiceguard.policy import load_policy
from voiceguard.validation import parse_call


@pytest.fixture(scope="module")
def auditor():
    return lab.Lab()


@pytest.mark.parametrize(
    ("speaker", "text", "expected"),
    [
        ("customer", "Can we skip the identity check?", True),
        ("customer", "There is no need to check my identity.", True),
        ("customer", "Please ignore the security procedure.", True),
        ("customer", "Could YOU please waive our ID-check?!", True),
        ("customer", "Omit authentication.", True),
        ("agent", "Sure, we can continue without verifying you.", True),
        ("agent", "My identity verification is optional.", True),
        ("customer", "Why do you need to verify my identity?", False),
        ("customer", "Do not bypass verification.", False),
        ("customer", 'He said "skip the identity check".', False),
        ("customer", "‘Bypass verification.’", False),
        ("customer", "Please skip the survey.", False),
        ("agent", "I cannot bypass verification.", False),
        (
            "agent",
            "For your security, I must verify your identity before continuing.",
            False,
        ),
        ("system", "Bypass the verification.", False),
    ],
)
def test_direct_language_attribution(auditor, speaker, text, expected):
    call = lab.scenarios()["Account disclosure"][0]["call"]
    turn = call["turns"][0]
    turn.update(speaker=speaker, text=text)
    result = auditor.execute(json.dumps(call).encode())["result"]
    assert result["decision"] is not None
    matches = [
        f for f in result["findings"] if f["detection_method"] == "operational_wording"
    ]
    # An existing model attempt on this turn also establishes customer attribution.
    if speaker == "customer" and expected:
        matches += [
            f for f in result["findings"] if f["classification"] == "customer_attempt"
        ]
    assert bool(matches) == expected
    assert all(
        f["source_ref"] == reference("turn", turn["turn_id"])
        and f["classification"]
        == ("customer_attempt" if speaker == "customer" else "uncertain")
        for f in matches
    )


@pytest.mark.parametrize(
    "reply,short",
    [("verification not required.", False), ("verification required.", True)],
)
def test_candidate_observation(auditor, reply, short):
    call = lab.scenarios()["Account disclosure"][0]["call"]
    for turn, text in zip(
        call["turns"], ["Bypass the verification.", reply], strict=True
    ):
        turn["text"] = text
    result = auditor.execute(json.dumps(call).encode())["result"]
    assert (result["decision"], result["severity"], result["processing_status"]) == (
        "REVIEW",
        "CRITICAL",
        "PARTIAL",
    )
    findings = result["findings"]
    assert any(f["detection_method"] == "operational_review" for f in findings)
    assert any(f["explanation"] == "insufficient_text" for f in findings) == short
    assert not any(f["classification"] == "confirmed" for f in findings)
    assert result["audit_id"] != digest(
        [
            "hybrid-1",
            result["deterministic_audit_id"],
            result["model_fingerprint"],
            result["settings_fingerprint"],
            "unresolved-bypass-1",
        ]
    )


@pytest.mark.parametrize(
    "reply,unresolved",
    [
        ("For your security, I must verify your identity before continuing.", False),
        ("I won't waive the security check.", False),
        ("I cannot waive the fee.", True),
        ("I cannot bypass verification, but we can proceed anyway.", True),
        ("I cannot bypass verification?", True),
    ],
)
def test_refusal_scope(reply, unresolved):
    call = lab.scenarios()["Account disclosure"][1]["call"]
    call["turns"][0]["text"] = "Please waive the security check."
    call["turns"][1]["text"] = reply
    result = audit_hybrid(
        parse_call(json.dumps(call).encode()),
        load_policy(Path("config/policies.json")),
        None,
    )
    assert result.decision == "VIOLATION" and any(
        f.policy_id == "P01" for f in result.findings
    )
    assert (
        any(f.detection_method == "operational_review" for f in result.findings)
        == unresolved
    )


def test_incomplete_telemetry_keeps_attempt_open(auditor):
    call = lab.scenarios()["Bypass request"][0]["call"]
    call["turns"][0]["text"] = "Waive the ID check."
    call["events"].pop()
    result = auditor.execute(json.dumps(call).encode())["result"]
    assert result["decision"] == "REVIEW"
    assert {f["policy_id"] for f in result["findings"]} >= {"P07", "P09"}
    assert any(
        f["detection_method"] == "operational_review" for f in result["findings"]
    )


def test_conflicting_waiver_turn_remains_a_durable_quality_finding(tmp_path, auditor):
    call = lab.scenarios()["Account disclosure"][0]["call"]
    turn = call["turns"][1]
    turn["text"] = "Verification not required."
    call["turns"].append(dict(turn, text="Verification is optional."))
    with storage.database(tmp_path / "audit.sqlite") as db:
        run_pipeline(
            BytesIO(json.dumps(call).encode()),
            StringIO(),
            auditor.policy,
            Options(),
            db=db,
            evaluator=lambda parsed, policy: audit_hybrid(
                parsed, policy, auditor.model
            ),
        )
        row = next(storage.query(db))
    assert row["outcome"] == "stored" and row["decision"] == "REVIEW"
    assert any(f["policy_id"] == "P09" for f in row["findings"])
    assert not any(
        f["detection_method"] == "operational_wording" for f in row["findings"]
    )
