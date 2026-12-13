#!/usr/bin/env python3
"""research.seoks.app 로그인 — '이 기기 기억'(1년) 서명 쿠키 (2026-12-14 석스님 "매번 비번치기 귀찮아").

Caddy가 사이트 앞에서 forward_auth로 /check를 부르고, /login·/logout은 이 서비스로 넘긴다.
- 비밀번호 확인: 이 서비스는 bcrypt를 직접 풀지 않는다. 127.0.0.1:8841의 Caddy 내부 블록
  (같은 bcrypt 해시의 basic_auth)에 'Authorization: Basic'으로 한 번 물어 204면 맞음.
- 쿠키: rs_auth = v1.<만료 초>.<난수>.<HMAC-SHA256> — 비밀번호·해시는 넣지 않음.
- 서명 열쇠 = sha256(pepper + bcrypt 해시). 해시는 /etc/caddy/research.caddy에서 매번(파일 mtime 바뀔 때) 읽으므로
  install.sh --password로 비밀번호를 바꾸면 모든 기기 토큰이 바로 무효.
- 틀린 시도: 주소마다 1분 5번, 전체 1분 30번.
표준 라이브러리만. 값(비밀번호·해시·열쇠)은 로그에 쓰지 않는다.
"""
import base64, hashlib, hmac, html, http.server, os, re, secrets, sys, threading, time, urllib.error, urllib.parse, urllib.request

COOKIE = "rs_auth"
MAX_AGE = 365 * 24 * 3600
SITE = os.environ.get("RS_SITE", "/etc/caddy/research.caddy")
PEPPER = os.environ.get("RS_PEPPER", "/etc/caddy/research-auth.pepper")
PWCHECK = os.environ.get("RS_PWCHECK", "http://127.0.0.1:8841/")
USER = os.environ.get("RS_USER", "seoks")
PER_IP, GLOBAL, WINDOW = 5, 30, 60

_key_cache = {"sig": None, "key": None}
_fails, _busy, _lock = {}, {}, threading.Lock()
MAX_BUSY_IP, MAX_BUSY = 1, 4   # 동시에 확인 중인 로그인 시도(주소마다·전체)


def _read(p):
    with open(p, "rb") as f:
        return f.read()


def signing_key():
    """해시·pepper 파일이 바뀌면 열쇠도 바뀐다. 못 읽으면 None(모두 거절)."""
    try:
        st = tuple((x.st_mtime_ns, x.st_size, x.st_ino) for x in (os.stat(SITE), os.stat(PEPPER)))
        if _key_cache["sig"] == st:
            return _key_cache["key"]
        m = re.search(rb"\$2[aby]\$[^\s]+", _read(SITE))
        pep = _read(PEPPER).strip()
        if not m or len(pep) < 16:
            return None
        key = hashlib.sha256(b"research-auth-v1|" + pep + b"|" + m.group(0)).digest()
        _key_cache.update(sig=st, key=key)
        return key
    except OSError:
        return None


def make_token(key, now=None, max_age=MAX_AGE):
    exp = int((now or time.time()) + max_age)
    body = f"v1.{exp}.{secrets.token_urlsafe(12)}"
    mac = base64.urlsafe_b64encode(hmac.new(key, body.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    return f"{body}.{mac}"


def check_token(key, tok, now=None):
    if not key or not tok or len(tok) > 200 or not tok.isascii():
        return False
    parts = tok.split(".")
    if len(parts) != 4 or parts[0] != "v1" or not parts[1].isdigit():
        return False
    body = ".".join(parts[:3])
    mac = base64.urlsafe_b64encode(hmac.new(key, body.encode(), hashlib.sha256).digest()).decode().rstrip("=")
    if not hmac.compare_digest(mac, parts[3]):
        return False
    return int(parts[1]) > (now or time.time())


def password_ok(pw):
    """Caddy 내부 블록(basic_auth, 같은 해시)에 물어본다. True/False, 확인 서버 장애면 None."""
    if not pw or len(pw) > 200:
        return False
    cred = base64.b64encode(f"{USER}:{pw}".encode()).decode()
    req = urllib.request.Request(PWCHECK, headers={"Authorization": "Basic " + cred})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return True if 200 <= r.status < 300 else None
    except urllib.error.HTTPError as e:
        return False if e.code == 401 else None
    except Exception:
        return None


def reserve(ip, now=None):
    """한도 확인과 '확인 중' 자리 잡기를 한 잠금 안에서 — 동시 요청이 한도를 함께 넘지 못하게. 잡으면 True."""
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


def safe_next(n):
    n = n or "/"
    if any(ord(c) < 32 or ord(c) == 127 for c in n):  # 탭·줄바꿈 등 제어 문자는 통째로 거절
        return "/"
    if not n.startswith("/") or n.startswith("//") or "\\" in n:
        return "/"
    return urllib.parse.quote(n, safe="/?&=#%:@!$'()*+,;~-._")  # 한글 등은 퍼센트 인코딩(헤더는 ASCII)


PAGE = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>글로벌 리서치</title><style>
:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;font:17px/1.5 system-ui,-apple-system,"Noto Sans KR",sans-serif;background:light-dark(#f4f1ee,#120d0b);color:light-dark(#111,#f3eeea)}
form{width:min(340px,calc(100vw - 32px));display:grid;gap:12px}h1{margin:0 0 4px;font-size:22px}
input,button{font:inherit;padding:12px 14px;border-radius:10px;border:1px solid light-dark(#ccc,#444)}
button{background:#ff4a1c;color:#fff;border:0;font-weight:700}p{margin:0;font-size:14px;color:light-dark(#5a5450,#b9b0aa)}.e{color:#e0401a}
</style></head><body><form method="post" action="/login">
<h1>하루 1장 글로벌 리서치</h1><p>이 기기에서는 1년 동안 다시 묻지 않아요.</p>{msg}
<input type="password" name="pw" autocomplete="current-password" placeholder="비밀번호" autofocus required>
<input type="hidden" name="next" value="{next}"><button>들어가기</button></form></body></html>"""


class H(http.server.BaseHTTPRequestHandler):
    server_version = "rs-auth"
    sys_version = ""

    def log_message(self, fmt, *a):  # 값 없이 줄만
        sys.stderr.write("%s %s\n" % (getattr(self, "command", "-"), str(getattr(self, "path", "-")).split("?")[0]))

    def ip(self):
        # Caddy가 붙인 마지막 값(접속한 주소)을 쓴다 — 앞쪽 값은 손님이 지어낼 수 있음
        return (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[-1].strip()

    def cookie(self):
        for part in (self.headers.get("Cookie") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == COOKIE:
                return v
        return None

    def send(self, code, body=b"", headers=()):
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        for k, v in headers:
            self.send_header(k, v)
        if body:
            self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)

    def page(self, code, nxt, msg=""):
        b = PAGE.replace("{msg}", msg).replace("{next}", html.escape(safe_next(nxt), quote=True)).encode()
        self.send(code, b)

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path == "/check":  # Caddy forward_auth — 원래 주소는 X-Forwarded-Uri
            if check_token(signing_key(), self.cookie()):
                return self.send(204)
            orig = self.headers.get("X-Forwarded-Uri") or "/"
            return self.send(302, headers=[("Location", "/login?next=" + urllib.parse.quote(safe_next(orig), safe=""))])
        if u.path == "/login":
            nxt = urllib.parse.parse_qs(u.query).get("next", ["/"])[0]
            if check_token(signing_key(), self.cookie()):
                return self.send(302, headers=[("Location", safe_next(nxt))])
            return self.page(200, nxt)
        if u.path == "/logout":
            return self.send(302, headers=[("Location", "/login"),
                                           ("Set-Cookie", f"{COOKIE}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax")])
        if u.path == "/healthz":
            return self.send(204 if signing_key() else 503)
        self.send(404)

    def do_POST(self):
        if urllib.parse.urlsplit(self.path).path != "/login":
            return self.send(404)
        try:
            n = int(self.headers.get("Content-Length") or "")
        except ValueError:
            return self.send(411)
        if n < 0:
            return self.send(400)
        if n > 2000:
            return self.send(413)
        self.connection.settimeout(10)
        f = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
        pw, nxt = f.get("pw", [""])[0], f.get("next", ["/"])[0]
        ip = self.ip()
        key = signing_key()
        if not key:
            sys.stderr.write("signing key unavailable\n")
            return self.page(503, nxt, '<p class="e">잠시 뒤에 다시 해 주세요.</p>')
        if not reserve(ip):
            return self.page(429, nxt, '<p class="e">잠깐 쉬었다가 1분 뒤에 다시 해 주세요.</p>')
        try:
            ok = password_ok(pw)
            if ok is False:
                note_fail(ip)
        finally:
            release(ip)
        if ok:
            tok = make_token(key)
            return self.send(303, headers=[("Location", safe_next(nxt)),
                                           ("Set-Cookie", f"{COOKIE}={tok}; Path=/; Max-Age={MAX_AGE}; HttpOnly; Secure; SameSite=Lax")])
        if ok is None:
            sys.stderr.write("password check unavailable\n")
            return self.page(503, nxt, '<p class="e">잠시 뒤에 다시 해 주세요.</p>')
        self.page(401, nxt, '<p class="e">비밀번호가 맞지 않아요.</p>')


def main():
    port = int(os.environ.get("RS_PORT", "8840"))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), H)
    s.daemon_threads = True
    print(f"rs-auth on 127.0.0.1:{port}", flush=True)
    s.serve_forever()


if __name__ == "__main__":
    main()
