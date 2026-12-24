#!/usr/bin/env python3
"""seoks-auth 시험 — python3 core/server/auth/test_seoks_auth.py (Caddy 없이, 가짜 비밀번호 확인 서버로)."""
import base64, http.server, json, os, subprocess, sys, tempfile, threading, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
D = tempfile.mkdtemp()
STATE = os.path.join(D, "seoks-auth")
os.environ.update(SA_STATE=STATE, SA_CADDYFILE=os.path.join(D, "Caddyfile"))
H1 = "$2a$14$AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAa"
H2 = "$2a$14$BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBb"
H3 = "$2a$14$CCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCCc"
os.makedirs(os.path.join(D, "sites"))
open(os.path.join(D, "Caddyfile"), "w").write(f"""(common) {{
	basic_auth {{
		x {H3}
	}}
}}
gugutop.seoks.app {{
	reverse_proxy 127.0.0.1:8000
}}
album.seoks.app, album.3-34-169-45.sslip.io {{
	encode gzip
	handle /api/* {{
		reverse_proxy 127.0.0.1:9000
	}}
	handle {{
		basicauth /photos/* bcrypt "Album" {{
			mom {H2}
			dad {H2}
		}}
		root * /srv/album
		file_server
	}}
}}
import sites/*.caddy
""")
open(os.path.join(D, "sites", "research.caddy"), "w").write(f"""research.seoks.app {{
	header {{
		-Server
	}}
	basic_auth {{
		seoks {H1}
	}}
	root * /srv/research
	file_server
}}
http://127.0.0.1:9999 {{
	basic_auth {{
		z {H3}
	}}
	respond 204
}}
""")
CC = [sys.executable, os.path.join(HERE, "caddy_convert.py")]
ok = 0


def run(*a):
    r = subprocess.run(CC + list(a), capture_output=True, text=True, env=os.environ)
    return r.returncode, r.stdout + r.stderr


def t(name, cond):
    global ok
    print(("ok   " if cond else "FAIL ") + name)
    ok += bool(cond)
    if not cond:
        sys.exit(1)


rc, out = run("scan")
t("scan: 두 사이트(research·album), 스니펫·내부 블록은 건너뜀", rc == 0 and "sa_research" in out and "sa_album" in out and "snippet" in out and "local block" in out and H1 not in out)
before = open(os.path.join(D, "Caddyfile")).read()
rc, out = run("apply", "--ba", "basic_auth")
cf = open(os.path.join(D, "Caddyfile")).read()
rs = open(os.path.join(D, "sites", "research.caddy")).read()
t("apply: basic_auth 자리에 forward_auth, matcher 유지, 다른 줄 그대로", "forward_auth /photos/* 127.0.0.1:8840" in cf and "basicauth /photos" not in cf
  and "forward_auth 127.0.0.1:8840" in rs and "reverse_proxy 127.0.0.1:9000" in cf and "-Server" in rs and f"z {H3}" in rs and f"x {H3}" in cf)
t("apply: Caddyfile에 check.caddy import 한 줄", cf.count(f"import {STATE}/check.caddy") == 1)
sj = json.load(open(os.path.join(STATE, "sites.json")))["sites"]
t("sites.json: 같은 블록 두 주소는 같은 id, 사용자 둘", sj["album.seoks.app"]["id"] == sj["album.3-34-169-45.sslip.io"]["id"] == "album" and len(sj["album.seoks.app"]["users"]) == 2 and sj["research.seoks.app"]["title"] == "하루 1장 글로벌 리서치")
ck = open(os.path.join(STATE, "check.caddy")).read()
t("check.caddy: 사이트마다 handle, 원래 해시·알고리즘", "handle /album" in ck and "handle /research" in ck and f"seoks {H1}" in ck and 'basic_auth bcrypt "Album"' in ck)
rc, _ = run("apply", "--ba", "basic_auth")
t("다시 돌려도 같음(멱등)", open(os.path.join(D, "Caddyfile")).read() == cf and open(os.path.join(D, "sites", "research.caddy")).read() == rs
  and json.load(open(os.path.join(STATE, "sites.json")))["sites"] == sj)
rc, out = run("set-hash", "research.seoks.app", H3)
t("set-hash: 비밀번호 바꾸면 check.caddy 해시도", rc == 0 and f"seoks {H3}" in open(os.path.join(STATE, "check.caddy")).read())
run("set-hash", "research.seoks.app", H1)

# 서비스
sys.path.insert(0, HERE)
open(os.path.join(STATE, "pepper"), "w").write("p" * 40)


class PW(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        good = {"/research": "seoks:old", "/album": "dad:fam"}
        a = self.headers.get("Authorization") or ""
        u = base64.b64decode(a[6:]).decode() if a.startswith("Basic ") else ""
        self.send_response(204 if good.get(self.path) == u else 401); self.end_headers()


pws = http.server.ThreadingHTTPServer(("127.0.0.1", 0), PW)
threading.Thread(target=pws.serve_forever, daemon=True).start()
os.environ["SA_PWCHECK"] = f"http://127.0.0.1:{pws.server_port}"


class RD(http.server.BaseHTTPRequestHandler):   # 실적 레이더 로그인(글로벌 리서치가 함께 쓰는 비밀번호)
    mode = "ok"
    def log_message(self, *a): pass
    def do_POST(self):
        pw = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["pw"]
        c = 429 if RD.mode == "busy" else 200 if pw == "right" else 401
        self.send_response(c); self.end_headers(); self.wfile.write(json.dumps({"ok": c == 200}).encode())


rds = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RD)
threading.Thread(target=rds.serve_forever, daemon=True).start()
os.environ["SA_RADAR"] = f"http://127.0.0.1:{rds.server_port}/radar/login"
import importlib
sa = importlib.import_module("seoks_auth")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), sa.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
B = f"http://127.0.0.1:{srv.server_port}"


def req(host, uri="/", cookie=None, pw=None, xff="1.1.1.1"):
    h = {"Host": host, "X-Forwarded-Uri": uri, "X-Forwarded-For": xff}
    if cookie: h["Cookie"] = cookie
    if pw is not None: h["Authorization"] = "SeoksLogin " + base64.b64encode(pw.encode()).decode()
    try:
        r = urllib.request.urlopen(urllib.request.Request(B + "/check", headers=h))
        return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


c, hd, body = req("research.seoks.app", "/sheets/1.html")
t("쿠키 없음 → 401 로그인 화면(제목·1년 안내)", c == 401 and "하루 1장 글로벌 리서치" in body.decode() and "1년" in body.decode() and hd.get("X-Seoks-Auth") == "login")
c, hd, body = req("research.seoks.app", pw="wrong")
t("틀린 비밀번호 → wrong, 쿠키 없음", c == 401 and json.loads(body).get("wrong") and "Set-Cookie" not in hd)
t("리서치: Caddy에 남은 옛 비밀번호로는 안 열림", json.loads(req("research.seoks.app", pw="old", xff="4.4.4.4")[2]).get("wrong"))
RD.mode = "busy"
t("리서치: 레이더 서비스가 답을 못 하면 503(틀렸다고 하지 않음)", req("research.seoks.app", pw="right", xff="5.5.5.5")[0] == 503)
RD.mode = "ok"
c, hd, body = req("research.seoks.app", pw="right", xff="2.2.2.2")
ck_ = hd.get("Set-Cookie", "")
t("맞는 비밀번호 → ok + 쿠키 1년 HttpOnly Secure", json.loads(body).get("ok") and "sa_research=" in ck_ and "Max-Age=31536000" in ck_ and "HttpOnly" in ck_ and "Secure" in ck_)
tok = ck_.split(";")[0]
t("쿠키 있으면 204", req("research.seoks.app", "/x", cookie=tok)[0] == 204)
t("다른 사이트(앨범)에는 그 쿠키가 안 통함", req("album.seoks.app", cookie=tok.replace("sa_research", "sa_album"))[0] == 401)
c, hd, body = req("album.3-34-169-45.sslip.io", pw="fam", xff="3.3.3.3")
t("앨범: 사용자 이름 없이 비밀번호만(두 번째 사용자)", json.loads(body).get("ok") and "sa_album=" in hd.get("Set-Cookie", ""))
t("모르는 주소 → 403", req("evil.example", cookie=tok)[0] == 403)
c, hd, _ = req("research.seoks.app", "/__seoks_auth/logout", cookie=tok)
t("로그아웃 → 쿠키 지움", c == 401 and "Max-Age=0" in hd.get("Set-Cookie", ""))
run("set-hash", "research.seoks.app", H3)
t("비밀번호 바꾸면 예전 쿠키 무효", req("research.seoks.app", "/x", cookie=tok)[0] == 401)
for _ in range(5):
    req("research.seoks.app", pw="no", xff="9.9.9.9")
t("주소마다 1분 5번 넘으면 429", req("research.seoks.app", pw="right", xff="9.9.9.9")[0] == 429)
rc, out = run("restore")
t("restore: 원래 basic_auth로", rc == 0 and "basicauth /photos/* bcrypt" in open(os.path.join(D, "Caddyfile")).read() and "\tbasic_auth {" in open(os.path.join(D, "sites", "research.caddy")).read())
print(f"{ok} passed")
