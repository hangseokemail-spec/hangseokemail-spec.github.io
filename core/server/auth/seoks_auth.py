#!/usr/bin/env python3
"""seoks-auth — 비밀번호로 잠긴 모든 서버 사이트의 '같은 기기 1년 기억' 로그인 (2026-12-19 석스님
"동일 기기면 1년 동안 기억해" · "비번 치고 들어가는 모든 앱들 동일").

Caddy basic_auth는 아이패드 사파리가 앱을 닫으면 잊어서 매번 묻는다. 그래서 basic_auth 자리에
`forward_auth 127.0.0.1:8840 { uri /check }` 를 두고(core/server/auth/caddy_convert.py가 바꿈), 이 서비스가
사이트마다(Host 헤더) 자기 쿠키 sa_<id>를 본다.
- 쿠키 맞음 → 204(Caddy가 원래 화면을 줌). 없음 → 401 + 로그인 화면(forward_auth가 그대로 손님에게 돌려줌).
- 로그인: 화면의 스크립트가 같은 주소를 'Authorization: SeoksLogin <base64 비밀번호>'로 다시 부름
  (Caddy 접근 기록은 Authorization 값을 가림) → 맞으면 Set-Cookie(HttpOnly·Secure·SameSite=Lax·1년).
- 비밀번호 확인: bcrypt를 여기서 풀지 않고, 127.0.0.1:8841의 Caddy 내부 블록(사이트마다 /<id>, 원래 해시 그대로)에 묻는다.
- 쿠키 = v1.<만료>.<난수>.<HMAC>, 서명 열쇠 = sha256(pepper|id|해시들) → 비밀번호를 바꾸면 그 사이트의 모든 기기가 다시 로그인.
- 로그아웃: 그 사이트의 /__seoks_auth/logout. 틀린 시도: 주소마다 1분 5번, 전체 1분 30번.
설정 /etc/caddy/seoks-auth/sites.json(caddy_convert.py가 만듦). 표준 라이브러리만. 값은 로그에 쓰지 않는다.
"""
import base64, hashlib, hmac, html, http.server, json, os, secrets, sys, threading, time, urllib.error, urllib.parse, urllib.request

MAX_AGE = 365 * 24 * 3600
STATE = os.environ.get("SA_STATE", "/etc/caddy/seoks-auth")
SITES = os.path.join(STATE, "sites.json")
PEPPER = os.path.join(STATE, "pepper")
PWCHECK = os.environ.get("SA_PWCHECK", "http://127.0.0.1:8841")
LOGOUT = "/__seoks_auth/logout"
# 금융 사이트는 실적 레이더와 같은 비밀번호(12/24 석스님 "모든 금융 비번을 그걸로 통일") — 해시는 radar/gate.json 한 곳, 확인은 그 서비스에 묻는다
LINKED = {"research"}
RADAR = os.environ.get("SA_RADAR", "http://127.0.0.1:8830/radar/login")
PER_IP, GLOBAL, WINDOW = 5, 30, 60
MAX_BUSY_IP, MAX_BUSY = 1, 4

_cache = {"sig": None, "sites": {}}
_fails, _busy, _lock = {}, {}, threading.Lock()


def load_sites():
    """{host: {id,title,users:[[user,hash],..],key}} — 파일이 바뀔 때만 다시 읽음. 못 읽으면 {}(모두 거절)."""
    try:
        st = tuple((x.st_mtime_ns, x.st_size, x.st_ino) for x in (os.stat(SITES), os.stat(PEPPER)))
        if _cache["sig"] == st:
            return _cache["sites"]
        with open(PEPPER, "rb") as f:
            pep = f.read().strip()
        with open(SITES, encoding="utf-8") as f:
            raw = json.load(f).get("sites", {})
        if len(pep) < 16:
            return {}
        out = {}
        for host, s in raw.items():
            users = [u for u in s.get("users", []) if len(u) >= 2 and str(u[1]).startswith("$")]
            if not users or not s.get("id"):
                continue
            mat = "|".join(f"{u}:{h}" for u, h in users).encode()
            key = hashlib.sha256(b"seoks-auth-v1|" + pep + b"|" + s["id"].encode() + b"|" + mat).digest()
            out[host.lower()] = {"id": s["id"], "title": s.get("title") or host, "users": users, "key": key}
        _cache.update(sig=st, sites=out)
        return out
    except (OSError, ValueError, AttributeError):
        return {}


def make_token(key, now=None, max_age=MAX_AGE):
    exp = int((now or time.time()) + max_age)
    body = f"v1.{exp}.{secrets.token_urlsafe(12)}"
    mac = base64.urlsafe_b64encode(hmac.new(key, body.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return f"{body}.{mac}"


def check_token(key, tok, now=None):
    """로그인 표가 우리가 만든 것이고 아직 기한이 남았으면 참."""
    if not key or not tok or len(tok) > 200 or not tok.isascii():
        return False
    parts = tok.split(".")
    if len(parts) != 4 or parts[0] != "v1" or not parts[1].isdigit():
        return False
    mac = base64.urlsafe_b64encode(hmac.new(key, ".".join(parts[:3]).encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return hmac.compare_digest(mac, parts[3]) and int(parts[1]) > (now or time.time())


def radar_ok(pw, ip):
    """True/False, 서비스가 답하지 않거나 잠시 막혔으면 None."""
    req = urllib.request.Request(RADAR, data=json.dumps({"pw": pw}).encode(), headers={"Content-Type": "application/json", "X-Radar-Client-IP": ip})
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            return bool(json.loads(r.read() or b"{}").get("ok")) or None
    except urllib.error.HTTPError as e:
        return False if e.code == 401 else None
    except Exception:
        return None


def password_ok(site, pw, ip=""):
    """True/False, 확인 블록 장애면 None. 사용자 이름은 묻지 않고 그 사이트의 사용자마다 한 번씩."""
    if not pw or len(pw) > 200:
        return False
    if site["id"] in LINKED:
        return radar_ok(pw, ip)
    for user, _h in site["users"][:5]:
        cred = base64.b64encode(f"{user}:{pw}".encode()).decode()
        req = urllib.request.Request(f"{PWCHECK}/{site['id']}", headers={"Authorization": "Basic " + cred})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                if 200 <= r.status < 300:
                    return True
                return None
        except urllib.error.HTTPError as e:
            if e.code != 401:
                return None
        except Exception:
            return None
    return False


def reserve(ip, now=None):
    now = now or time.time()
    with _lock:
        for k in list(_fails):
            _fails[k] = [t for t in _fails[k] if now - t < WINDOW]
            if not _fails[k]:
                del _fails[k]
        total = sum(len(v) for v in _fails.values())
        if len(_fails.get(ip, [])) + _busy.get(ip, 0) >= PER_IP or total + sum(_busy.values()) >= GLOBAL:
            return False
        if _busy.get(ip, 0) >= MAX_BUSY_IP or sum(_busy.values()) >= MAX_BUSY:
            return False
        _busy[ip] = _busy.get(ip, 0) + 1
        return True


def release(ip):
    with _lock:
        _busy[ip] = _busy.get(ip, 1) - 1
        if _busy[ip] <= 0:
            del _busy[ip]


def note_fail(ip, now=None):
    with _lock:
        _fails.setdefault(ip, []).append(now or time.time())


PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>{title}</title><style>
:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;font:17px/1.5 system-ui,-apple-system,"Noto Sans KR",sans-serif;background:light-dark(#f4f1ee,#120d0b);color:light-dark(#111,#f3eeea)}
form{width:min(340px,calc(100vw - 32px));display:grid;gap:12px}h1{margin:0 0 4px;font-size:22px}
input,button{font:inherit;padding:12px 14px;border-radius:10px;border:1px solid light-dark(#ccc,#444)}
button{background:#ff4a1c;color:#fff;border:0;font-weight:700}button:disabled{opacity:.6}p{margin:0;font-size:14px;color:light-dark(#5a5450,#b9b0aa)}#e{color:#e0401a;min-height:1.5em}
</style></head><body><form id="f">
<h1>{title}</h1><p>{lead}</p><p id="e" role="alert"></p>
<input type="password" id="pw" autocomplete="current-password" placeholder="비밀번호" autofocus required>
<button id="b">들어가기</button></form><script>
document.getElementById('f').addEventListener('submit',async function(ev){ev.preventDefault();
var b=document.getElementById('b'),e=document.getElementById('e'),pw=document.getElementById('pw').value;
b.disabled=true;e.textContent='';var u=location.pathname==='{logout}'?'/':location.href;
try{var r=await fetch(u,{cache:'no-store',credentials:'same-origin',headers:{'Authorization':'SeoksLogin '+btoa(unescape(encodeURIComponent(pw)))}});
var j={};try{j=await r.json()}catch(x){}
if(j.ok){location.replace(u);return}
e.textContent=r.status===429?'잠깐 쉬었다가 1분 뒤에 다시 해 주세요.':(j.wrong?'비밀번호가 맞지 않아요.':'잠시 뒤에 다시 해 주세요.');
}catch(x){e.textContent='인터넷 연결을 확인해 주세요.'}b.disabled=false;});
</script></body></html>"""


class H(http.server.BaseHTTPRequestHandler):
    server_version = "seoks-auth"
    sys_version = ""

    def log_message(self, fmt, *a):  # 값 없이 줄만
        sys.stderr.write("%s %s\n" % (getattr(self, "command", "-"), str(getattr(self, "path", "-")).split("?")[0]))

    def ip(self):
        # Caddy가 붙인 마지막 값(접속한 주소) — 앞쪽 값은 손님이 지어낼 수 있음
        return (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[-1].strip()

    def host(self):
        return (self.headers.get("Host") or "").split(":")[0].strip().lower()

    def cookie(self, name):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v
        return None

    def send(self, code, body=b"", ctype="text/html; charset=utf-8", headers=()):
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        for k, v in headers:
            self.send_header(k, v)
        if body:
            self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)

    def j(self, code, obj, headers=()):
        self.send(code, json.dumps(obj).encode(), "application/json", [("X-Seoks-Auth", "login")] + list(headers))

    def page(self, site, headers=()):
        b = (PAGE.replace("{title}", html.escape(site["title"]))
             .replace("{lead}", "이 기기에서는 1년 동안 다시 묻지 않아요.").replace("{logout}", LOGOUT)).encode()
        self.send(401, b, headers=[("X-Seoks-Auth", "login")] + list(headers))

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        self.send(405)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path == "/healthz":
            return self.send(204 if load_sites() else 503)
        if u.path != "/check":
            return self.send(404)
        site = load_sites().get(self.host())
        if not site:
            return self.send(403, b"forbidden", "text/plain")
        name = "sa_" + site["id"]
        orig = urllib.parse.urlsplit(self.headers.get("X-Forwarded-Uri") or "/").path
        if orig == LOGOUT:
            return self.page(site, [("Set-Cookie", f"{name}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax")])
        auth = self.headers.get("Authorization") or ""
        if auth.startswith("SeoksLogin "):
            return self.login(site, name, auth[11:].strip())
        if check_token(site["key"], self.cookie(name)):
            return self.send(204)
        self.page(site)

    def login(self, site, name, b64):
        try:
            pw = base64.b64decode(b64, validate=True).decode("utf-8")
        except Exception:
            return self.j(400, {"ok": False})
        ip = self.ip()
        if not reserve(ip):
            return self.j(429, {"ok": False})
        try:
            ok = password_ok(site, pw, ip)
            if ok is False:
                note_fail(ip)
        finally:
            release(ip)
        if ok:
            tok = make_token(site["key"])
            return self.j(401, {"ok": True}, [("Set-Cookie", f"{name}={tok}; Path=/; Max-Age={MAX_AGE}; HttpOnly; Secure; SameSite=Lax")])
        if ok is None:
            sys.stderr.write("password check unavailable\n")
            return self.j(503, {"ok": False})
        self.j(401, {"ok": False, "wrong": True})


def main():
    port = int(os.environ.get("SA_PORT", "8840"))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
    s.daemon_threads = True
    print(f"seoks-auth on 127.0.0.1:{port}", flush=True)
    s.serve_forever()


if __name__ == "__main__":
    main()
