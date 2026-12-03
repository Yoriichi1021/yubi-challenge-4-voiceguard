import subprocess
import sys
from importlib.metadata import distribution

import pytest

import voiceguard


def test_installed_package():
    assert voiceguard.__file__
    assert distribution("voiceguard").version == "0.1.0"


@pytest.mark.parametrize(
    ("args", "code", "fragment"),
    [
        ([], 0, "Phase 1"),
        (["--help"], 0, "independent voice-agent safety"),
        (["--version"], 0, "voiceguard 0.1.0"),
        (["--invalid-option"], 2, "unrecognized arguments"),
    ],
)
def test_installed_cli(args, code, fragment, tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "voiceguard", *args],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == code
    assert fragment in (result.stdout if code == 0 else result.stderr)
