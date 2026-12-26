#!/usr/bin/env python3
"""Local transparent redirect proxy to a dynamically allocated loopback backend port.

The launcher supplies TARGET_PROXY_PORT and TARGET_BACKEND. Pass 0 for an OS-assigned
free port; the selected port is written to RUNTIME_PORTS_FILE so concurrent or leftover
runs can never share a hardcoded port. Strips external-style identity headers and only
forwards to 127.0.0.1.
"""
from __future__ import annotations
import json, os, pathlib, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LISTEN = int(os.environ.get("TARGET_PROXY_PORT", "0"))
BACKEND = os.environ.get("TARGET_BACKEND", "")
STRIP = {"host", "referer", "x-forwarded-host", "connection", "content-length"}


def _write_runtime_port(port: int) -> None:
    target = os.environ.get("RUNTIME_PORTS_FILE", "").strip()
    if not target:
        return
    path = pathlib.Path(target)
    data = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    data["proxy_port"] = int(port)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)

class Proxy(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass
    def _forward(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in STRIP}
        headers["Host"] = BACKEND.split("://", 1)[-1]
        headers["X-Client-Proto"] = self.request_version
        req = urllib.request.Request(BACKEND + self.path, data=body, headers=headers, method=self.command)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        response_headers = {}
        try:
            with opener.open(req, timeout=15) as r:
                data = r.read(); code = r.status; ct = r.headers.get("Content-Type", "application/json"); response_headers = dict(r.headers)
        except urllib.error.HTTPError as exc:
            data = exc.read(); code = exc.code; ct = exc.headers.get("Content-Type", "application/json"); response_headers = dict(exc.headers)
        except Exception as exc:
            data = str(exc).encode(); code = 502; ct = "text/plain"
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data)))
        for hk in ("X-Reset-Token", "Access-Control-Allow-Origin", "Location"):
            if hk in response_headers:
                self.send_header(hk, response_headers[hk])
        self.end_headers(); self.wfile.write(data)
    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = _forward

if __name__ == "__main__":
    if not BACKEND:
        raise SystemExit("FAIL-CLOSED: TARGET_BACKEND is required")
    server = ThreadingHTTPServer(("127.0.0.1", LISTEN), Proxy)
    _write_runtime_port(int(server.server_address[1]))
    print(json.dumps({"proxy_port": int(server.server_address[1])}), flush=True)
    server.serve_forever()
