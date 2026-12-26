#!/usr/bin/env python3
"""Local transparent redirect proxy: 127.0.0.1:18080 -> 127.0.0.1:18081.

Strips external-style identity headers (Host, Origin, Referer, X-Forwarded-Host) and forwards
method, path, body and X-Session / X-Admin-Token / X-Forwarded-For headers to the loopback
fixture service. Never opens a non-loopback connection.
"""
from __future__ import annotations
import os, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LISTEN = int(os.environ.get("TARGET_PROXY_PORT", "18080"))
BACKEND = os.environ.get("TARGET_BACKEND", "http://127.0.0.1:18081")
STRIP = {"host", "origin", "referer", "x-forwarded-host", "connection", "content-length"}

class Proxy(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass
    def _forward(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else None
        headers = {k: v for k, v in self.headers.items() if k.lower() not in STRIP}
        headers["Host"] = "127.0.0.1:18081"
        req = urllib.request.Request(BACKEND + self.path, data=body, headers=headers, method=self.command)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req, timeout=15) as r:
                data = r.read(); code = r.status; ct = r.headers.get("Content-Type", "application/json")
        except urllib.error.HTTPError as exc:
            data = exc.read(); code = exc.code; ct = exc.headers.get("Content-Type", "application/json")
        except Exception as exc:
            data = str(exc).encode(); code = 502; ct = "text/plain"
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    do_GET = do_POST = do_PATCH = do_PUT = do_DELETE = _forward

if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", LISTEN), Proxy).serve_forever()
