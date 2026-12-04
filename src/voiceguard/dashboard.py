"""Loopback-only HTTP interface to the read-only reviewer."""

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qsl, urlsplit

from . import lab, reviewer, storage

ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/dashboard.css": ("dashboard.css", "text/css"),
    "/dashboard.js": ("dashboard.js", "text/javascript"),
    "/lab.js": ("lab.js", "text/javascript"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
}


def server(path: Path, port: int, *, results_dir: Path | None = None):
    if not 0 <= port <= 65535:
        raise ValueError("invalid dashboard port")
    with storage.database(path, readonly=True):
        pass
    source = f"{path.parent.name}/{path.name}" if path.parent.name else path.name
    assets = files("voiceguard").joinpath("web")
    results = (results_dir or Path("results")).resolve()
    admission = Lock()
    auditor = None

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, format, *args):
            pass  # Search references stay out of request logs.

        def reply(self, status, body, mime="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; object-src 'none'; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'none'",
            )
            self.end_headers()
            self.wfile.write(data)

        def local_host(self):
            hosts = self.headers.get_all("Host", [])
            return len(hosts) == 1 and hosts[0] in (
                f"127.0.0.1:{self.server.server_port}",
                f"localhost:{self.server.server_port}",
                *(("localhost", "127.0.0.1") if self.server.server_port == 80 else ()),
            )

        def send_error(self, code, message=None, explain=None):
            self.close_connection = True
            self.reply(code, {"error": "Unsupported or malformed HTTP request"})

        def do_POST(self):
            nonlocal auditor
            if not self.local_host():
                return self.reply(403, {"error": "Local access only"})
            if self.path != "/api/lab":
                return self.reply(501, {"error": "POST unsupported on this route"})
            if self.headers.get_all("Origin") != [
                "http://" + self.headers["Host"]
            ] or self.headers.get_all("Sec-Fetch-Site", ["same-origin"]) != [
                "same-origin"
            ]:
                return self.reply(403, {"error": "Same-origin requests only"})
            if (
                "Transfer-Encoding" in self.headers
                or "Content-Encoding" in self.headers
            ):
                return self.reply(400, {"error": "Encoded bodies are unsupported"})
            if self.headers.get_all("Content-Type") != ["application/json"]:
                return self.reply(415, {"error": "Expected application/json"})
            lengths = self.headers.get_all("Content-Length", [])
            if not lengths:
                return self.reply(411, {"error": "Content-Length required"})
            length = lengths[0]
            if len(lengths) != 1 or not length.isascii() or not length.isdecimal():
                return self.reply(400, {"error": "Invalid Content-Length"})
            if len(length) > 5 or int(length) > lab.LIMITS.line_bytes:
                return self.reply(413, {"error": "Limit is 65536 bytes per call"})
            if not admission.acquire(blocking=False):
                return self.reply(
                    429, {"error": "Another audit is running. Retry shortly."}
                )
            try:
                raw = self.rfile.read(int(length))
                if len(raw) != int(length):
                    return self.reply(400, {"error": "Incomplete request body"})
                if auditor is None:
                    auditor = lab.Lab()
                data = auditor.execute(raw)
                self.reply(422 if data["outcome"] == "invalid" else 200, data)
            except TimeoutError:
                self.reply(408, {"error": "Request timed out"})
            except Exception:
                self.reply(503, {"error": "Local auditor unavailable"})
            finally:
                admission.release()

        def do_GET(self):
            if not self.local_host():
                return self.reply(403, {"error": "Local access only"})
            try:
                if len(self.path) > 2048:
                    raise ValueError("Request too long")
                url = urlsplit(self.path)
                pairs = parse_qsl(
                    url.query,
                    strict_parsing=True,
                    keep_blank_values=True,
                    max_num_fields=8,
                )
                params = dict(pairs)
                if len(params) != len(pairs) or (
                    params and url.path not in ("/api/audits", "/api/detail")
                ):
                    raise ValueError("Unexpected parameters")
                if url.path in ASSETS:
                    name, mime = ASSETS[url.path]
                    return self.reply(200, assets.joinpath(name).read_bytes(), mime)
                if url.path == "/api/evidence":
                    return self.reply(200, reviewer.engineering(results))
                if url.path == "/api/lab/scenarios":
                    return self.reply(200, lab.scenarios())
                if url.path not in ("/api/overview", "/api/audits", "/api/detail"):
                    return self.reply(404, {"error": "Page not found"})
                with storage.database(path, readonly=True) as db:
                    db.execute("BEGIN")
                    if url.path == "/api/overview":
                        data = dict(source=source, **reviewer.overview(db))
                    elif url.path == "/api/audits":
                        data = reviewer.explorer(db, params)
                    else:
                        data = reviewer.detail(db, params)
                self.reply(200, data)
            except storage.SchemaError:
                self.reply(503, {"error": "Unsupported ledger schema"})
            except (KeyError, reviewer.EvidenceError):
                self.reply(503, {"error": "Evidence artifact is incomplete"})
            except LookupError:
                self.reply(404, {"error": "Attempt not found"})
            except (UnicodeDecodeError, json.JSONDecodeError, sqlite3.Error, OSError):
                self.reply(503, {"error": "Ledger, assets or evidence unavailable"})
            except ValueError as exc:
                self.reply(400, {"error": str(exc)})

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(path, port):
    with server(path, port) as http:
        print(
            f"VoiceGuard reviewer at http://127.0.0.1:{http.server_port}/", flush=True
        )
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
