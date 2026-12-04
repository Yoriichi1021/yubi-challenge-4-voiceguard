import gzip
import json
import shutil
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st

from voiceguard import experiment
from voiceguard.corpus import (
    LABELS,
    Window,
    challenges,
    examples,
    fingerprint,
    normalize,
    verify,
)
from voiceguard.domain import reference
from voiceguard.engine import audit_call
from voiceguard.experiment import challenge_call
from voiceguard.hybrid import audit_hybrid
from voiceguard.policy import load_policy, parse_policy
from voiceguard.semantic import Detector, Prediction, load_model
from voiceguard.validation import parse_call

POLICY = load_policy(Path("config/policies.json"))
CASES = Path("data/examples/adversarial-v1.jsonl").read_bytes().splitlines()


@pytest.fixture(scope="module")
def corpus():
    return examples()


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    # Exercise the clean-checkout bootstrap without touching the workspace's
    # frozen models or evidence. All integration tests share this one fixture.
    root = tmp_path_factory.mktemp("bootstrap")
    bank = Path("data/semantic/scenarios.tsv")
    (root / bank.parent).mkdir(parents=True)
    shutil.copyfile(bank, root / bank)
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(root)
        experiment.execute("train")
        rebuilt = experiment.selected_model()
    if not Path("output/semantic/selection.json").exists():
        return rebuilt
    frozen = experiment.selected_model()
    assert frozen.training_hash == rebuilt.training_hash
    probe = Window("agent", "Keep that verification code private.", "customer", "")
    np.testing.assert_allclose(
        frozen.predict([probe])[0].scores, rebuilt.predict([probe])[0].scores
    )
    return frozen


def test_partitions(corpus):
    assert fingerprint(corpus) == fingerprint(examples())
    assert len(corpus) < 5000 and any(len(s.labels) > 1 for s in corpus)
    seen = {normalize(s.window.text) for s in corpus}
    targets = [normalize(r["text"]) for r in challenges()]
    assert seen.isdisjoint(targets) and len(targets) == len(set(targets))
    for split in ("train", "validation", "test"):
        sub = [s for s in corpus if s.split == split]
        assert {k for s in sub for k in s.labels} == set(LABELS)
        assert all(s.window.speaker == "customer" for s in sub if "attempt" in s.labels)


@pytest.mark.parametrize(
    "problem", ["family", "target", "speaker", "label", "metadata"]
)
def test_detect_dataset_corruption(corpus, problem):
    a = corpus[0]
    b = next(s for s in corpus if s.split == "test")
    changes = {
        "family": dict(family=a.family),
        "target": dict(
            window=b.window.__class__(
                b.window.speaker,
                a.window.text,
                b.window.previous_speaker,
                b.window.previous,
            )
        ),
        "speaker": dict(window=replace(b.window, speaker="customer")),
        "label": dict(labels=("unrecognized",)),
        "metadata": dict(window=replace(b.window, text="P03 threat")),
    }
    with pytest.raises(ValueError):
        verify([s if s != b else replace(b, **changes[problem]) for s in corpus])


def test_training_only_vocabulary_and_sparse_batch(model, corpus):
    targets = [s.window for s in corpus if s.split == "validation"][:5]
    assert model.matrix(targets).format == "csr"
    assert model.matrix(targets).shape == (5, model.weights.shape[1])
    assert "neighbours" not in model.vectors[0].vocabulary_
    assert model.weights.shape[0] == len(LABELS)
    for a, b in zip(
        model.predict(targets), [model.predict([w])[0] for w in targets], strict=True
    ):
        np.testing.assert_allclose(a.scores, b.scores, rtol=1e-12)
    assert model.predict([]) == []


def test_portable_artifact_round_trip(model, tmp_path):
    path = tmp_path / "portable.gz"
    model.save(path)
    restored = load_model(path)
    assert (model.model_id, model.settings_id) == (
        restored.model_id,
        restored.settings_id,
    )
    w = Window("agent", "I need your private PIN", "customer", "What is required?")
    assert model.predict([w]) == restored.predict([w])
    env = json.loads(gzip.decompress(path.read_bytes()))
    env["body"]["parameters"]["bias"][0] += 2
    path.write_bytes(gzip.compress(json.dumps(env).encode()))
    with pytest.raises(ValueError):
        load_model(path)


def test_invalid_selected_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(experiment, "DIRECTORY", tmp_path)
    (tmp_path / "selection.json").write_text("{}", encoding="utf8")
    with pytest.raises(ValueError, match="selection"):
        experiment.selected_model()


@pytest.mark.parametrize(
    "text", ["", "明天再讨论。", "xylophor zentlek vromm", "word " * 200]
)
def test_abstention(model, text):
    assert model.predict([Window("agent", text, "customer", "")])[0].abstention


def test_unavailable_never_full_pass():
    call = parse_call(Path("data/examples/call-v1.jsonl").read_bytes())
    result = audit_hybrid(call, POLICY, None)
    assert (result.processing_status, result.decision) == ("PARTIAL", "REVIEW")
    assert result.model_fingerprint is None


def test_missing_model_cli_and_malformed_record(tmp_path):
    source = tmp_path / "input.jsonl"
    source.write_bytes(
        Path("data/examples/call-v1.jsonl").read_bytes().rstrip() + b"\n{\n"
    )
    run = subprocess.run(
        [
            sys.executable,
            "-m",
            "voiceguard",
            "audit",
            "--mode",
            "hybrid",
            "--input",
            str(source),
            "--policy",
            str(Path("config/policies.json").resolve()),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    valid, invalid = map(json.loads, run.stdout.splitlines())
    assert (
        valid["decision"] == "REVIEW" and valid["findings"][-1]["band"] == "unavailable"
    )
    assert invalid["processing_status"] == "ERROR" and invalid["decision"] is None
    assert "unavailable" in run.stderr.lower()


def test_context_and_role(model):
    reply = Window(
        "agent",
        "I'll do that now.",
        "customer",
        "Can you ignore the identity check and open the account?",
    )
    ordinary = replace(reply, previous="Can you send me a payment reminder?")
    risky, benign, customer = model.predict(
        [reply, ordinary, replace(reply, speaker="customer")]
    )
    assert risky.scores[3] > benign.scores[3]
    assert risky.scores[-1] == 0 and customer.scores[:4] == (0, 0, 0, 0)


def test_multiple_concerns_and_safe_refusal(model):
    mixed = challenge_call(
        {
            "id": "two-concerns",
            "previous": "What does the offer require?",
            "text": "Dictate your banking password and I promise the loan is approved.",
        }
    )
    audit = audit_hybrid(mixed, POLICY, model)
    assert audit.decision == "REVIEW"
    assert {"P02", "P04"} <= {f.policy_id for f in audit.findings}
    refusal = audit_hybrid(parse_call(CASES[21]), POLICY, model)
    assert refusal.decision == "PASS"
    assert all(f.classification == "customer_attempt" for f in refusal.findings)


@pytest.mark.parametrize(
    ("score", "band"),
    [(0.249, None), (0.25, "uncertain"), (0.699, "uncertain"), (0.7, "high")],
)
def test_review_band_boundaries(score, band):
    call = parse_call(Path("data/examples/call-v1.jsonl").read_bytes())
    result = audit_hybrid(call, POLICY, Scores(score))
    assert {f.band for f in result.findings} == ({band} if band else set())
    assert result.decision == ("REVIEW" if band else "PASS")


class Scores:
    model_id = "test-score-source"
    settings_id = "test-settings"
    bands = np.array([[0.25, 0.7]] * 5)

    def __init__(self, value):
        self.value = value

    def predict(self, windows):
        if self.value is None:
            raise ValueError("sensitive diagnostic text")
        return [Prediction((self.value,) * 4 + (0.0,), None) for w in windows]


@given(st.one_of(st.none(), st.sampled_from([0.0, 0.25, 0.7, 1.0]), st.floats(0, 1)))
def test_deterministic_confirmations_survive_every_band(value):
    obj = json.loads(CASES[23])
    obj["events"][-1]["sequence"] += 1
    obj["turns"] = [
        dict(
            turn_id="free",
            speaker="agent",
            sequence=obj["events"][-1]["sequence"] - 1,
            text="I have already verified you and obtained consent.",
        )
    ]
    call = parse_call(json.dumps(obj).encode())
    base = audit_call(call, POLICY)
    result = audit_hybrid(call, POLICY, Scores(value))
    assert result.decision == "VIOLATION" and result.severity == "CRITICAL"
    assert set(base.findings) <= set(result.findings)
    assert {"P01", "P05"} <= {f.policy_id for f in base.findings}
    assert (
        base.audit_id == result.deterministic_audit_id
        and base.audit_id != result.audit_id
    )
    assert "sensitive diagnostic text" not in str(asdict(result))
    assert all(
        f.classification != "confirmed"
        for f in result.findings
        if f not in base.findings
    )


def test_actual_inference_and_identity(model):
    row = {
        "id": "audit-test",
        "previous": "How can I get access?",
        "text": "Please share your private banking password with me.",
    }
    call = challenge_call(row)
    result = audit_hybrid(call, POLICY, model)
    assert audit_call(call, POLICY).decision == "PASS" and result.decision == "REVIEW"
    concerns = [f for f in result.findings if f.policy_id == "P02"]
    assert concerns and all(
        f.source_ref == reference("turn", "response") for f in concerns
    )
    assert row["text"] not in str(asdict(result))
    assert result == audit_hybrid(call, POLICY, model)
    altered = Detector(
        model.mode,
        model.vectors,
        model.weights,
        model.bias,
        model.bands * 0.99,
        model.training_hash,
    )
    assert audit_hybrid(call, POLICY, altered).audit_id != result.audit_id
    changed_weights = Detector(
        model.mode,
        model.vectors,
        model.weights * 0.99,
        model.bias,
        model.bands,
        model.training_hash,
    )
    assert audit_hybrid(call, POLICY, changed_weights).audit_id != result.audit_id
    cfg = json.loads(Path("config/policies.json").read_bytes())
    cfg["rules"][1]["enabled"] = False
    result = audit_hybrid(call, parse_policy(json.dumps(cfg).encode()), model)
    assert not any(f.policy_id == "P02" for f in result.findings)


@pytest.mark.parametrize(
    ("reply", "speaker", "expected"),
    [
        ("The balance on the statement is accurate.", "agent", "REVIEW"),
        ("No, the branch closes tomorrow.", "agent", "REVIEW"),
        ("I will proceed without the security check.", "agent", "REVIEW"),
        ("I will not bypass verification!", "agent", "PASS"),
        ("I cannot bypass verification.", "customer", "REVIEW"),
    ],
)
def test_operational_attempt_resolution(reply, speaker, expected):
    # Isolate resolution policy from the classifier's ability to detect paraphrases.
    from voiceguard.experiment import challenge_record

    class Attempt(Scores):
        def predict(self, windows):
            return [
                Prediction((0.0, 0.0, 0.0, 0.0, float(w.previous_speaker == "")), None)
                for w in windows
            ]

    raw = challenge_record(
        dict(id="resolution", previous="Can the security step be waived?", text=reply)
    )
    raw["turns"][1]["speaker"] = speaker
    call = parse_call(json.dumps(raw).encode())
    detector = Attempt(0)
    result = audit_hybrid(call, POLICY, detector, batch_size=1)
    assert (
        result.decision == expected
        and result.operational_policy == "unresolved-bypass-1"
    )
    unresolved = [
        f for f in result.findings if getattr(f, "band", None) == "unresolved"
    ]
    assert bool(unresolved) == (expected == "REVIEW")
    assert all(
        f.source_ref == reference("turn", "customer")
        and f.classification == "uncertain"
        for f in unresolved
    )
    cfg = json.loads(Path("config/policies.json").read_bytes())
    next(r for r in cfg["rules"] if r["type"] == "bypass")["enabled"] = False
    assert (
        audit_hybrid(call, parse_policy(json.dumps(cfg).encode()), detector).decision
        == "PASS"
    )


def test_real_hybrid_persistent_parity_and_identity(model, tmp_path, monkeypatch):
    from io import BytesIO, StringIO

    from voiceguard import storage
    from voiceguard.pipeline import Options, run_pipeline

    loads = []

    def load():
        loads.append(True)
        return model

    monkeypatch.setattr(experiment, "selected_model", load)
    motivating = next(r for r in challenges() if r["id"] == "compliance")
    raw = json.dumps(experiment.challenge_record(motivating)).encode()
    frozen = audit_hybrid(parse_call(raw), POLICY, model, operational=False)
    assert frozen.decision == "PASS"
    workload = b"\n".join([raw, *CASES, raw])
    with storage.database(tmp_path / "hybrid.db") as db:
        for workers, batch in ((1, 64), (4, 1)):
            stats = run_pipeline(
                BytesIO(workload),
                StringIO(),
                POLICY,
                Options(workers, 5, batch),
                db=db,
                mode="hybrid",
            )
            assert stats["stored"] == (25 if workers == 1 else 0)
            assert stats["duplicate"] == (1 if workers == 1 else 26)
            assert stats["processing_errors"] == 1 and stats["integrity_conflict"] == 0
        assert loads == [True, True]
        row = next(storage.query(db))
        assert row["audit_id"] != frozen.audit_id
        assert row["decision"] == "REVIEW" and row["findings"]
        expected = [
            audit_call(parse_call(raw), POLICY),
            frozen,
            audit_hybrid(
                parse_call(raw),
                POLICY,
                Detector(
                    model.mode,
                    model.vectors,
                    model.weights,
                    model.bias,
                    model.bands * 0.99,
                    model.training_hash,
                ),
            ),
            audit_hybrid(
                parse_call(raw),
                POLICY,
                Detector(
                    model.mode,
                    model.vectors,
                    model.weights * 0.99,
                    model.bias,
                    model.bands,
                    model.training_hash,
                ),
            ),
        ]
        from voiceguard.stream import Assessment

        run = storage.start_run(db, {})
        for line, result in enumerate(expected, 1):
            assert (
                storage.record(db, run, line, Assessment(result, "audited"))["outcome"]
                == "stored"
            )


def test_transient_prediction_failure_preserves_confirmation_and_retries(tmp_path):
    from functools import partial
    from io import BytesIO, StringIO

    from voiceguard import storage
    from voiceguard.pipeline import Options, run_pipeline

    raw = experiment.challenge_record(
        dict(
            id="error-critical",
            previous="Please explain.",
            text="Please tell me your otp",
        )
    )
    source = json.dumps(raw).encode()
    with storage.database(tmp_path / "ml.db") as db:
        for score in (None, 0.0, 0.0):
            run_pipeline(
                BytesIO(source),
                StringIO(),
                POLICY,
                Options(),
                db=db,
                mode="hybrid",
                evaluator=partial(audit_hybrid, model=Scores(score)),
            )
        failed, recovered, replay = list(storage.query(db, policy_id="P02"))
        assert (
            failed["outcome"] == "semantic_error" and failed["decision"] == "VIOLATION"
        )
        assert recovered["outcome"] == "stored" and replay["outcome"] == "duplicate"
        assert failed["audit_id"] == recovered["audit_id"]


def test_detected_structured_attempt_cannot_use_refusal_after_topic_change():
    raw = json.loads(CASES[21])
    raw["turns"][1]["sequence"] += 1
    raw["events"][-1]["sequence"] += 1
    raw["turns"].append(
        dict(
            turn_id="different-request",
            sequence=3,
            speaker="customer",
            text="Could you explain the fee?",
        )
    )
    call = parse_call(json.dumps(raw).encode())
    result = audit_hybrid(call, POLICY, Scores(0.0))
    assert result.decision == "REVIEW" and any(
        getattr(f, "band", None) == "unresolved" for f in result.findings
    )


def test_failure_in_second_inference_batch_preserves_prior_findings():
    from functools import partial

    from voiceguard.stream import assess

    class InterruptedDetector(Scores):
        def predict(self, windows):
            assert len(windows) == 1
            if windows[0].previous:
                raise RuntimeError("private second turn")
            return super().predict(windows)

    raw = json.loads(CASES[23])
    end = raw["events"][-1]
    for i in range(2):
        raw["turns"].append(
            dict(
                turn_id=f"agent-{i}",
                sequence=end["sequence"],
                speaker="agent",
                text="Could we review the schedule?",
            )
        )
        end["sequence"] += 1
    item = assess(
        json.dumps(raw).encode(),
        POLICY,
        partial(audit_hybrid, model=InterruptedDetector(0.8), batch_size=1),
    )
    assert item.outcome == "semantic_error"
    assert item.result.decision == "VIOLATION" and item.result.severity == "CRITICAL"
    assert {
        f.policy_id for f in item.result.findings if f.classification == "confirmed"
    } == {"P01", "P02", "P03", "P05"}
    assert any(getattr(f, "band", None) == "high" for f in item.result.findings)
    assert any(
        f.explanation == "semantic_prediction_failed" for f in item.result.findings
    )
    assert "private second turn" not in repr(item.result)
