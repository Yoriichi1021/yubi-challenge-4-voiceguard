import json
import shutil
from pathlib import Path

import pytest

from voiceguard import experiment


def test_new_experiments_preserve_historical_evidence(model_directory, monkeypatch):
    root = model_directory.parents[2]
    historical = Path("results/phase3")
    assert not (root / historical).exists()  # The shared training run was isolated.
    reports = {p.name: p.read_bytes() for p in historical.glob("*.json")}
    shutil.copytree(historical, root / historical)
    for path in (Path("config/policies.json"), Path("data/semantic/challenge.jsonl")):
        (root / path.parent).mkdir(exist_ok=True)
        shutil.copyfile(path, root / path)
    monkeypatch.chdir(root)
    result = experiment.execute("evaluate")
    assert Path(result["evidence"]) == Path("output/experiment/evaluation.json")
    assert {p.name: p.read_bytes() for p in historical.glob("*.json")} == reports
    local = json.loads(Path("output/experiment/training.json").read_bytes())
    frozen = json.loads(reports["training.json"])
    assert (local["dataset"], local["training_hash"], local["selected"]) == (
        frozen["dataset"],
        frozen["training_hash"],
        frozen["selected"],
    )
    model = experiment.selected_model(model_directory)
    assert model.settings_id == frozen["models"][frozen["selected"]]["ids"][1]


def test_bootstrap_checks_frozen_ids_and_preserves_existing_files(
    tmp_path, monkeypatch
):
    for directory in ("results/phase3", "data/release"):
        shutil.copytree(directory, tmp_path / directory)
    monkeypatch.chdir(tmp_path)
    source = Path("results/phase3/training.json")
    original = source.read_bytes()
    frozen = json.loads(original)
    expected = frozen["models"][frozen["selected"]]["ids"]
    assert experiment.bootstrap()["ids"] == expected
    deployed = experiment.DIRECTORY / "combined.json.gz"
    assert deployed.read_bytes() == Path("data/release/combined.json.gz").read_bytes()
    modified = deployed.stat().st_mtime_ns
    assert experiment.bootstrap()["ids"] == expected
    assert deployed.stat().st_mtime_ns == modified
    assert source.read_bytes() == original
    expected[0] = "0" * 64
    source.write_text(json.dumps(frozen), encoding="utf-8")
    with pytest.raises(ValueError, match="frozen Phase 3"):
        experiment.bootstrap()
    assert deployed.stat().st_mtime_ns == modified
    monkeypatch.setattr(experiment, "DIRECTORY", tmp_path / "fresh")
    with pytest.raises(ValueError, match="fingerprint"):
        experiment.bootstrap()
    assert not experiment.DIRECTORY.exists()
