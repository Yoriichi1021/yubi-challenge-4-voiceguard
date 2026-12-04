"""Loopback-only HTTP interface to the read-only reviewer."""

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from . import reviewer, storage

ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/dashboard.css": ("dashboard.css", "text/css"),
    "/dashboard.js": ("dashboard.js", "text/javascript"),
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

        def do_GET(self):
            if self.headers.get("Host") not in (
                f"127.0.0.1:{self.server.server_port}",
                f"localhost:{self.server.server_port}",
                *(("localhost", "127.0.0.1") if self.server.server_port == 80 else ()),
            ):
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
