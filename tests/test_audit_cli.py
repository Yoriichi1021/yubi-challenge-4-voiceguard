import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config/policies.json"
CASES = ROOT / "data/examples/adversarial-v1.jsonl"


def cli(source, policy=CONFIG, *extra):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "voiceguard",
            "audit",
            "--input",
            str(source),
            "--policy",
            str(policy),
            *extra,
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )


def test_cli_stream_and_file(tmp_path):
    sample = (ROOT / "data/examples/call-v1.jsonl").read_bytes()
    source = tmp_path / "mixed.jsonl"
    source.write_bytes(
        sample + b'{"private-value"\n' + CASES.read_bytes().splitlines()[1] + b"\n"
    )
    first = cli(source)
    assert first.returncode == 0 and "Processed 3" in first.stderr
    results = [json.loads(line) for line in first.stdout.splitlines()]
    assert [r["decision"] for r in results] == ["PASS", None, "VIOLATION"]
    assert [r["source_line"] for r in results] == [1, 2, 3]
    assert "private-value" not in first.stdout + first.stderr
    assert results[2]["findings"][0]["policy_id"] == "P01"
    out = tmp_path / "results.jsonl"
    second = cli(source, CONFIG, "--output", str(out))
    assert second.returncode == 0 and not second.stdout
    assert out.read_text(encoding="utf-8") == first.stdout
    assert cli(source, CONFIG, "--output", str(source)).returncode == 1
    assert source.read_bytes().startswith(sample)


def test_cli_fatal_errors(tmp_path):
    bad = tmp_path / "policy.json"
    bad.write_text("{}", encoding="utf-8")
    result = cli(CASES, bad)
    assert (
        result.returncode == 2
        and not result.stdout
        and "Invalid policy" in result.stderr
    )
    assert cli(tmp_path / "missing").returncode == 1
