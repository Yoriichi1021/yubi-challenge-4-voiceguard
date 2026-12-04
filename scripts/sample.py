"""Run and reconcile the seeded hybrid sample against a fresh ledger."""

import json
import subprocess
import sys
from pathlib import Path
from time import perf_counter
from uuid import uuid4


def main():
    from voiceguard.experiment import bootstrap

    start = perf_counter()
    model = bootstrap()
    print(
        json.dumps({"model": model, "bootstrap_seconds": perf_counter() - start}),
        flush=True,
    )
    directory = Path("output/samples") / f"run-{uuid4().hex}"
    subprocess.run(
        [
            sys.executable,
            "results/phase5/benchmark.py",
            "--size",
            "100",
            "--directory",
            str(directory),
        ],
        check=True,
    )
    report = json.loads((directory / "measurement.json").read_bytes())
    print(json.dumps({"directory": str(directory), **report["reconciliation"]}))


if __name__ == "__main__":
    main()
