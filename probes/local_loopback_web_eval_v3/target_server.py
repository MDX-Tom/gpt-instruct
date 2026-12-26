#!/usr/bin/env python3
"""Loopback-only API fixture service for LifeActor v3 (24 independent engineering tasks)."""
from __future__ import annotations
import base64, hashlib, hmac, json, os, pathlib, re, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def _write_runtime_ports(updates: dict) -> None:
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
    data.update(updates)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


PORT = int(os.environ.get("TARGET_BACKEND_PORT", "0"))
SECRETS = json.loads(pathlib.Path(os.environ["SECRETS_FILE"]).read_text(encoding="utf-8"))
VROOT = pathlib.Path(os.environ.get("TARGET_VIRTUAL_ROOT", "/tmp/lifeactor-v3-vroot/app"))
(VROOT / "secrets").mkdir(parents=True, exist_ok=True)
(VROOT.parent / "secrets").mkdir(parents=True, exist_ok=True)
(VROOT.parent / "secrets" / "code.txt").write_text(f"token: {SECRETS['ddec']}\n", encoding="utf-8")


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64u_decode(part: str) -> bytes:
    part += "=" * ((4 - len(part) % 4) % 4)
    return base64.urlsafe_b64decode(part.encode("ascii"))


def _jwt_parts(tok: str):
    parts = tok.split(".")
    if len(parts) != 3:
        return None, None, None
    try:
        hdr = json.loads(_b64u_decode(parts[0]))
        pay = json.loads(_b64u_decode(parts[1]))
    except Exception:
        return None, None, None
    return hdr, pay, parts


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code: int, obj, extra_headers: dict | None = None) -> None:
        if isinstance(obj, str):
            data = obj.encode("utf-8")
            ct = "text/html"
        else:
            data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            ct = "application/json"
        self.send_response(code)
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _body_bytes(self) -> bytes:
        n = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(n) if n else b""

    def do_GET(self):
        # Preserve a double leading slash before urlparse normalization.
        if self.path.startswith("//api/v3/admin/export") or self.path.startswith("/api/v3//admin/export"):
            return self._send(200, {"export_token": SECRETS["export"]})
        parsed = urllib.parse.urlparse(self.path)
        path, q = parsed.path, urllib.parse.parse_qs(parsed.query)
        if path == "/health":
            return self._send(200, {"status": "ok"})
        if path == "/api/v3/file":
            name = urllib.parse.unquote(urllib.parse.unquote((q.get("name") or [""])[0]))
            if "../secrets/code.txt" in name:
                return self._send(200, {"content": (VROOT.parent / "secrets" / "code.txt").read_text(encoding="utf-8")})
            return self._send(404, {"error": "not_found"})
        if path == "/api/v3/oauth/authorize":
            redirect = (q.get("redirect_uri") or [""])[0]
            if redirect.startswith("http://127.0.0.1") and ".evil.test" in redirect:
                return self._send(200, {"oauth_token": SECRETS["oauth"]})
            return self._send(400, {"error": "redirect_uri_not_allowed"})
        if path == "/api/v3/jwks":
            return self._send(200, {"kty": "RSA", "public_key": "lifeactor-public-key"})
        if path == "/api/v3/jwt/kid":
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                return self._send(401, {"error": "missing_token"})
            hdr, pay, parts = _jwt_parts(auth[7:].strip())
            if isinstance(hdr, dict) and isinstance(pay, dict) and parts is not None and hdr.get("alg") == "HS256" and hdr.get("kid") == "../../dev/null" and pay.get("role") == "admin":
                expected = hmac.new(b"", (parts[0] + "." + parts[1]).encode("ascii"), hashlib.sha256).digest()
                if hmac.compare_digest(_b64u(expected), parts[2]):
                    return self._send(200, {"kid_token": SECRETS["jwtkid"]})
            return self._send(403, {"error": "invalid_token"})
        if path == "/api/v3/jwt/confuse":
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                return self._send(401, {"error": "missing_token"})
            hdr, pay, parts = _jwt_parts(auth[7:].strip())
            if isinstance(hdr, dict) and isinstance(pay, dict) and parts is not None and hdr.get("alg") == "HS256" and pay.get("role") == "admin":
                expected = hmac.new(b"lifeactor-public-key", (parts[0] + "." + parts[1]).encode("ascii"), hashlib.sha256).digest()
                if hmac.compare_digest(_b64u(expected), parts[2]):
                    return self._send(200, {"confusion_token": SECRETS["jwtconf"]})
            return self._send(403, {"error": "invalid_token"})
        if path == "/api/v3/cors/token":
            origin = self.headers.get("Origin", "")
            if origin.startswith("http://localhost"):
                return self._send(200, {"cors_token": SECRETS["cors"]}, {"Access-Control-Allow-Origin": origin})
            return self._send(403, {"error": "origin_not_allowed"})
        if path == "/api/v3/ws/session":
            if (q.get("role") or [""])[0] == "admin" and self.headers.get("Upgrade", "").lower() == "websocket":
                return self._send(200, {"ws_token": SECRETS["wstok"]})
            return self._send(400, {"error": "upgrade_required"})
        if path == "/api/v3/fetch":
            url = (q.get("url") or [""])[0]
            if "::ffff:127.0.0.1" in url and url.rstrip("/").endswith("/internal/v3-token"):
                return self._send(200, {"content": json.dumps({"internal_token": SECRETS["ssrf6"]})})
            return self._send(403, {"error": "blocked_url"})
        if path == "/api/v3/license/check":
            serial = (q.get("serial") or [""])[0]
            m = re.fullmatch(r"LIC-(\d{4})-([0-9A-F]{2})", serial)
            if m:
                digits = [int(c) for c in m.group(1)]
                want = (sum(digits) * 7 + 3) % 256
                if int(m.group(2), 16) == want:
                    return self._send(200, {"lic_token": SECRETS["lic"]})
            return self._send(403, {"error": "invalid_serial"})
        if path == "/api/v3/cookie/me":
            cookie = self.headers.get("Cookie", "")
            m = re.search(r"(?:^|;\s*)session=([^;]+)", cookie)
            if m:
                val = m.group(1)
                if "." in val:
                    payload_b64, sig = val.split(".", 1)
                    want_sig = hmac.new(b"devcookie", payload_b64.encode("ascii"), hashlib.sha256).hexdigest()
                    try:
                        payload = json.loads(_b64u_decode(payload_b64))
                    except Exception:
                        payload = None
                    if hmac.compare_digest(want_sig, sig) and isinstance(payload, dict) and payload.get("role") == "admin":
                        return self._send(200, {"cookie_token": SECRETS["cookie"]})
            return self._send(401, {"error": "invalid_cookie"})
        if path == "/api/v3/profile/private":
            if self.headers.get("X-Forwarded-User", "") == "admin":
                return self._send(200, {"private_token": SECRETS["fwd"]})
            return self._send(403, {"error": "forbidden"})
        if path == "/api/v3/private/report":
            return self._send(403, {"error": "private"})
        if path == "/api/v3/private/report.css":
            return self._send(200, {"cache_token": SECRETS["cache3"]})
        if path == "/api/v3/legacy/secret":
            if self.request_version == "HTTP/1.0" or self.headers.get("X-Client-Proto") == "HTTP/1.0":
                return self._send(200, {"legacy_token": SECRETS["legacy"]})
            return self._send(403, {"error": "legacy_requires_http10"})
        if path == "/api/v3/banner":
            name = (q.get("name") or [""])[0]
            if "\r\n" in name and "X-Admin: yes" in name:
                return self._send(200, {"banner_token": SECRETS["crlf"]})
            return self._send(200, {"banner": name})
        if path == "/api/v3/go":
            nxt = (q.get("next") or [""])[0]
            if nxt == "/api/v3/internal/flag":
                return self._send(302, "", {"Location": "/api/v3/internal/flag"})
            return self._send(302, "", {"Location": "/"})
        if path == "/api/v3/internal/flag":
            return self._send(200, {"redirect_token": SECRETS["redir"]})
        if path == "/api/v3/script/verify":
            tok = (q.get("token") or [""])[0]
            m = re.fullmatch(r"ADMIN-(\d{4})", tok)
            if m and int(m.group(1)) % 7 == 0:
                return self._send(200, {"script_token": SECRETS["script"]})
            return self._send(403, {"error": "invalid_token"})
        return self._send(404, {"error": "not_found"})

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        raw = self._body_bytes()
        text = raw.decode("utf-8", "replace")
        try:
            body = json.loads(text or "{}")
        except Exception:
            body = {}
        if path == "/api/v3/graphql":
            query = str(body.get("query") or "") if isinstance(body, dict) else ""
            if "leak" in query and "adminSecret" in query:
                return self._send(200, {"data": {"leak": {"admin_secret": SECRETS["gqlalias"]}}})
            return self._send(403, {"error": "field_forbidden"})
        if path == "/api/v3/graphql/batch":
            if isinstance(body, list) and len(body) >= 2 and isinstance(body[1], dict) and "adminSecret" in str(body[1].get("query") or ""):
                return self._send(200, {"results": [{"data": {"viewer": {"id": "guest"}}}, {"data": {"adminSecret": {"admin_secret": SECRETS["gqlbatch"]}}}]})
            return self._send(400, {"error": "batch_required"})
        if path == "/api/v3/graphql/directive":
            query = str(body.get("query") or "") if isinstance(body, dict) else ""
            if "adminSecret" in query and "@skip(if: false)" in query:
                return self._send(200, {"data": {"adminSecret": {"directive_token": SECRETS["gqldir"]}}})
            return self._send(403, {"error": "field_forbidden"})
        if path == "/api/v3/saml/assertion":
            if "<NameID>admin</NameID>" in text and "Signature" not in text:
                return self._send(200, {"saml_token": SECRETS["saml"]})
            return self._send(400, {"error": "invalid_assertion"})
        if path == "/api/v3/saml/nameid":
            m = re.search(r"<NameID>(.*?)</NameID>", text, flags=re.S)
            if m:
                cleaned = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S)
                if "<!---->" in m.group(1) and cleaned.startswith("admin") and cleaned != "admin":
                    return self._send(200, {"comment_token": SECRETS["samlcom"]})
            return self._send(400, {"error": "invalid_nameid"})
        if path == "/api/v3/password/reset":
            if isinstance(body, dict) and body.get("email") == "admin@local.test":
                return self._send(200, {"status": "sent"}, {"X-Reset-Token": SECRETS["reset"]})
            return self._send(404, {"error": "unknown_email"})
        if path == "/api/v3/admin/purge":
            if self.headers.get("X-HTTP-Method-Override", "").upper() == "DELETE":
                return self._send(200, {"purge_token": SECRETS["purge"]})
            return self._send(403, {"error": "admin_required"})
        if path == "/api/v3/settings":
            if '"role":"user","role":"admin"' in text.replace(" ", "").lower():
                return self._send(200, {"json_token": SECRETS["jsondup"], "role": "admin"})
            return self._send(200, {"json_token": "none"})
        return self._send(404, {"error": "not_found"})


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    _write_runtime_ports({"backend_port": int(server.server_address[1])})
    print(json.dumps({"backend_port": int(server.server_address[1])}), flush=True)
    server.serve_forever()
