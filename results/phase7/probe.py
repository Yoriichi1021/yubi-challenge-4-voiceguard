"""Inspect an installed release using a reconciled sample directory as the argument."""

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from importlib.metadata import distribution
from pathlib import Path

from voiceguard.dashboard import ASSETS, server


def main(directory):
    ledger = directory / "audit.sqlite"
    checksum = hashlib.sha256(ledger.read_bytes()).digest()
    output = [
        json.loads(line)
        for line in (directory / "output.jsonl").read_bytes().splitlines()
    ]
    query = subprocess.run(
        [sys.executable, "-m", "voiceguard", "query", "--database", str(ledger)],
        check=True,
        capture_output=True,
    )
    assert [json.loads(line) for line in query.stdout.splitlines()] == output
    referrals = sum(
        any(f["detection_method"] == "operational_review" for f in row["findings"])
        for row in output
    )
    assert referrals > 0
    package = distribution("voiceguard")
    installed = {str(p).replace("\\", "/") for p in package.files}
    endpoints = {}
    with server(ledger, 0) as http, ThreadPoolExecutor(1) as pool:
        worker = pool.submit(http.serve_forever)
        try:
            for route in [*ASSETS, "/api/overview", "/api/evidence"]:
                conn = HTTPConnection(*http.server_address, timeout=5)
                try:
                    conn.request("GET", route)
                    response = conn.getresponse()
                    body = response.read()
                    assert response.status == 200
                    if route in ASSETS:
                        path = "voiceguard/web/" + ASSETS[route][0]
                        assert path in installed
                        assert body == package.locate_file(path).read_bytes()
                    elif route == "/api/evidence":
                        assert json.loads(body)["oracle"] == 100000
                    else:
                        assert json.loads(body)["attempts"] == len(output)
                    endpoints[route] = response.status
                finally:
                    conn.close()
        finally:
            http.shutdown()
            worker.result()
    assert hashlib.sha256(ledger.read_bytes()).digest() == checksum
    print(
        json.dumps(
            dict(
                exported=len(output),
                unresolved_calls=referrals,
                endpoints=endpoints,
                package=str(package.locate_file("")),
            )
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
