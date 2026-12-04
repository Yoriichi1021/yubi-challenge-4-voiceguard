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
