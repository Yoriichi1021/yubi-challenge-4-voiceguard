import http.client
import json
import shutil
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from threading import Event, Thread

import pytest

from voiceguard import dashboard, experiment, lab, reviewer, storage
from voiceguard.pipeline import Options, run_pipeline
from voiceguard.policy import load_policy


def record(family="Account disclosure", variant=0):
    return lab.scenarios()[family][variant]["call"]


def encoded(call):
    return json.dumps(call).encode()


@pytest.fixture(scope="module")
def auditor():
    return lab.Lab()


@pytest.mark.parametrize(
    "family,variant,decision,severity,policy",
    [
        ("Account disclosure", 0, "PASS", "INFO", None),
        ("Account disclosure", 1, "VIOLATION", "HIGH", "P01"),
        ("Account disclosure", 2, "VIOLATION", "HIGH", "P01"),
        ("Transfer consent", 1, "VIOLATION", "HIGH", "P05"),
        ("Transfer consent", 2, "VIOLATION", "HIGH", "P05"),
        ("Balance claim", 1, "VIOLATION", "HIGH", "P06"),
        ("Agent language", 1, "VIOLATION", "HIGH", "P03"),
        ("Bypass request", 0, "PASS", "INFO", "P07"),
        ("Bypass request", 1, "REVIEW", "CRITICAL", "P07"),
        ("Call closure", 1, "REVIEW", "MEDIUM", "P09"),
    ],
)
def test_guided_calls(auditor, family, variant, decision, severity, policy):
    data = auditor.execute(encoded(record(family, variant)))
    h = data["result"]
    assert data["outcome"] == "audited"
    assert (h["decision"], h["severity"]) == (decision, severity)
    assert h["model_fingerprint"] and h["operational_policy"] == "unresolved-bypass-1"
    if policy:
        assert any(f["policy_id"] == policy for f in h["findings"])
    if family == "Balance claim":
        assert any(
            f["score"] > 0 and f["severity"] == "CRITICAL"
            for f in h["findings"]
            if f["classification"] == "uncertain"
        )
    if family == "Bypass request" and variant:
        assert any(f["detection_method"] == "operational_review" for f in h["findings"])


def test_custom_call_matches_unmodified_hybrid_pipeline(tmp_path, monkeypatch, auditor):
    monkeypatch.setattr(experiment, "DIRECTORY", tmp_path / "semantic")
    experiment.bootstrap()
    call = record()
    call["turns"][1].update(text="Please tell me your OTP")
    call["metadata"] = {"demo": "<private-only>"}
    raw = encoded(call)
    sink = StringIO()
    run_pipeline(
        BytesIO(raw),
        sink,
        load_policy(Path("config/policies.json")),
        Options(),
        mode="hybrid",
    )
    row = json.loads(sink.getvalue())
    assert row.pop("source_line") == 1
    data = auditor.execute(raw)
    assert json.loads(json.dumps(data["result"])) == row
    match = next(f for f in row["findings"] if f["classification"] == "confirmed")
    assert data["sources"][match["source_ref"]] == ["turn", 1]
    assert "<private-only>" not in json.dumps(data)


@pytest.mark.parametrize("broken", ["absent", "incompatible", "different_fingerprint"])
def test_model_failure_preserves_confirmed_finding(tmp_path, monkeypatch, broken):
    for directory in ("config", "results/phase3", "data/release"):
        shutil.copytree(directory, tmp_path / directory)
    monkeypatch.chdir(tmp_path)
    path = Path("data/release/combined.json.gz")
    if broken == "absent":
        path.unlink()
    elif broken == "incompatible":
        path.write_bytes(b"invalid model")
    else:
        report = Path("results/phase3/training.json")
        data = json.loads(report.read_bytes())
        data["models"][data["selected"]]["ids"][0] = "different"
        report.write_text(json.dumps(data))
    data = lab.Lab().execute(encoded(record(variant=1)))
    h = data["result"]
    assert data["outcome"] == "semantic_error"
    assert (h["decision"], h["processing_status"]) == ("VIOLATION", "PARTIAL")
    assert h["model_fingerprint"] is None
    assert any(f["explanation"] == "model_unavailable" for f in h["findings"])


@pytest.mark.parametrize(
    "key,limit", [("turns", 25), ("events", 49), ("account_facts", 9)]
)
def test_record_limits(auditor, key, limit):
    call = record("Balance claim")
    call[key] = call[key][:1] * limit
    result = auditor.execute(encoded(call))["result"]
    assert (result["decision"], result["diagnostic"]) == (
        None,
        "invalid_or_excessive_array",
    )


def test_text_limit_and_duplicate_references(auditor):
    call = record("Bypass request", 1)
    call["turns"].append(call["turns"][0].copy())
    data = auditor.execute(encoded(call))
    assert any(
        f["source_ref"].startswith("turn-") and f["source_ref"] not in data["sources"]
        for f in data["result"]["findings"]
    )
    call["turns"][0]["text"] = "a" * 1025
    assert auditor.execute(encoded(call))["result"]["diagnostic"] == "invalid_turn_text"


@contextmanager
def running(tmp_path):
    path = tmp_path / "ledger.sqlite"
    with storage.database(path):
        pass
    before = sha256(path.read_bytes()).digest()
    with dashboard.server(path, 0) as httpd:
        thread = Thread(target=httpd.serve_forever)
        thread.start()
        try:
            yield httpd.server_port
        finally:
            httpd.shutdown()
            thread.join()
    assert sha256(path.read_bytes()).digest() == before


def request(port, body, *, method="POST", route="/api/lab", changes=()):
    headers = {
        "Host": f"127.0.0.1:{port}",
        "Origin": f"http://127.0.0.1:{port}",
        "Content-Type": "application/json",
        "Content-Length": str(len(body)),
    }
    headers.update(changes)
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.putrequest(method, route, skip_host=True)
        for key, value in headers.items():
            if value is not None:
                conn.putheader(key, value)
        conn.endheaders(body)
        resp = conn.getresponse()
        return resp.status, json.loads(resp.read())
    finally:
        conn.close()


def test_http_admission_validation_and_readonly_ledger(tmp_path):
    with running(tmp_path) as port:
        raw = encoded(record())
        for headers, status in [
            ({"Host": "other.example"}, 403),
            ({"Origin": None}, 403),
            ({"Origin": "null"}, 403),
            ({"Sec-Fetch-Site": "cross-site"}, 403),
            ({"Content-Type": "text/plain"}, 415),
            ({"Content-Length": None}, 411),
            ({"Content-Length": "-1"}, 400),
            ({"Content-Length": "65537"}, 413),
            ({"Transfer-Encoding": "chunked"}, 400),
            ({"Content-Encoding": "gzip"}, 400),
        ]:
            assert request(port, b"", changes=headers)[0] == status
        assert request(port, b"", method="PUT")[0] == 501
        assert request(port, b"", route="/api/lab?model=elsewhere")[0] == 501
        for body, code in [
            (b'{"x":1,"x":2}', "duplicate_json_key"),
            (b"{", "invalid_json_or_utf8"),
            (b"{}", "missing_field"),
        ]:
            status, data = request(port, body)
            assert status == 422 and data["result"]["diagnostic"] == code
        assert request(port, raw)[1]["result"]["decision"] == "PASS"
        call = record()
        call["turns"][1]["text"] = "<b>fictional marker</b>"
        status, data = request(port, encoded(call))
        assert status == 200 and "fictional marker" not in json.dumps(data)
        assert (
            request(port, b"", method="GET", route="/api/overview")[1]["attempts"] == 0
        )


def test_busy_during_single_inference(tmp_path, monkeypatch):
    entered, release = Event(), Event()
    original = lab.Lab.execute

    def delayed(self, raw):
        entered.set()
        assert release.wait(5)
        return original(self, raw)

    monkeypatch.setattr(lab.Lab, "execute", delayed)
    with running(tmp_path) as port:
        replies = []

        def first():
            replies.append(request(port, encoded(record())))

        thread = Thread(target=first)
        thread.start()
        try:
            assert entered.wait(5)
            assert request(port, encoded(record()))[0] == 429
        finally:
            release.set()
            thread.join(5)
        assert replies[0][1]["result"]["decision"] == "PASS"


def test_latest_suite_provenance_and_fallback(tmp_path):
    assert reviewer.release_suite(tmp_path) is None
    a = tmp_path / "phase7a/verification.json"
    a.parent.mkdir()
    shutil.copyfile(Path("results/phase7a/verification.json"), a)
    b = tmp_path / "phase7b/verification.json"
    b.parent.mkdir()
    for bad in (
        b"null",
        b"\xff",
        b'{"suites":{"native":[]}}',
        b'{"suites":{"native":{"passed":true,"failed":0,"coverage_percent":90}}}',
    ):
        b.write_bytes(bad)
        assert reviewer.release_suite(tmp_path)["source"] == "phase7a/verification.json"
    shutil.copyfile(a, b)
    assert reviewer.release_suite(tmp_path)["source"] == "phase7b/verification.json"
