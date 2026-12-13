"""Opt-in loopback API. Returns an immutable snapshot, never queries hardware."""

import hmac
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


class Loopback:
    def __init__(self):
        self.token = secrets.token_urlsafe(32)
        self.body = b'{"updated":null,"devices":[]}'
        owner = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 2

            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.headers.get("Host") != owner.host or self.headers.get("Origin") is not None:
                    self.send_error(403)
                    return
                given = self.headers.get("Authorization", "").encode("utf8")
                if not hmac.compare_digest(given, ("Bearer " + owner.token).encode()):
                    self.send_error(401)
                    return
                if self.path != "/v1/batteries":
                    self.send_error(404)
                    return
                body = owner.body
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.host = "127.0.0.1:" + str(self.server.server_port)
        self.url = f"http://{self.host}/v1/batteries"
        self.worker = threading.Thread(target=self.server.serve_forever, args=(0.1,), daemon=True)
        self.worker.start()

    def update(self, rows, stamp=None):
        clean = [
            dict(
                id=r.key,
                model=r.model,
                level=r.level,
                charging=r.charging,
                value=r.value,
                state=r.state,
            )
            for r in rows
            if r.state in ("live", "unavailable")
        ]
        self.body = json.dumps(
            {"updated": stamp if stamp is not None else int(time.time()), "devices": clean}
        ).encode()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join(timeout=3)
