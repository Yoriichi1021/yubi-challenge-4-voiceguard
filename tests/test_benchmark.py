import json
import subprocess
import sys
from pathlib import Path


def test_seeded_mixed_workload_repeats_with_equivalent_output(tmp_path):
    script = Path("results/phase5/benchmark.py")
    evidence = []
    for workers in (1, 3):
        root = tmp_path / f"w{workers}"
        database = tmp_path / f"ledger-{workers}.sqlite"
        output = tmp_path / f"export-{workers}.jsonl"
        args = [
            sys.executable,
            str(script),
            "--size",
            "7",
            "--mixed",
            "--seed",
            "99",
            "--mode",
            "deterministic",
            "--workers",
            str(workers),
            "--directory",
            str(root),
            "--database",
            str(database),
            "--output",
            str(output),
        ]
        subprocess.run(args, check=True, capture_output=True, timeout=30)
        evidence.append(json.loads((root / "measurement.json").read_bytes()))
        repeated = subprocess.run(args, capture_output=True, timeout=30)
        assert repeated.returncode and b"fresh SQLite path" in repeated.stderr
    first, second = evidence
    assert first["workload"] == second["workload"]
    assert first["reconciliation"] == second["reconciliation"]
    assert first["reconciliation"]["outcomes"] == {
        "stored": 7,
        "duplicate": 63,
        "invalid": 2,
    }
    assert first["summary"]["peak_in_flight"] == 1
    assert second["summary"]["peak_in_flight"] == 6
