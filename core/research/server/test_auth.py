#!/usr/bin/env python3
"""auth.py 시험 — python3 core/research/server/test_auth.py (가짜 해시·가짜 비밀번호 확인 서버로)."""
import http.client, http.server, os, sys, tempfile, threading, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
SITE, PEP = os.path.join(TMP, "site"), os.path.join(TMP, "pep")
open(SITE, "w").write("x {\n basic_auth {\n  seoks $2a$14$FAKEHASHfakehashFAKEHASHfakehashFAKEHASHfakehashFAKEH\n }\n}\n")
open(PEP, "w").write("p" * 44)
os.environ.update(RS_SITE=SITE, RS_PEPPER=PEP, RS_PWCHECK="http://127.0.0.1:18941/")
sys.path.insert(0, HERE)
import auth  # noqa: E402

GOOD = "Basic " + __import__("base64").b64encode(b"seoks:right-pw").decode()


class PW(http.server.BaseHTTPRequestHandler):  # Caddy 내부 블록 흉내
    def do_GET(self):
        self.send_response(204 if self.headers.get("Authorization") == GOOD else 401)
        self.end_headers()

    def log_message(self, *a):
        pass


def serve(h, port):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), h)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


serve(PW, 18941)
serve(auth.H, 18940)


def req(method, path, body=None, headers=None):
    c = http.client.HTTPConnection("127.0.0.1", 18940, timeout=5)
    h = dict(headers or {})
    if body is not None:
        h["Content-Type"] = "application/x-www-form-urlencoded"
    c.request(method, path, body, h)
    r = c.getresponse()
    r.read()
    return r


class T(unittest.TestCase):
    def setUp(self):
        auth._fails.clear()

    def test_sign_and_expiry(self):
        k = auth.signing_key()
        t = auth.make_token(k)
        self.assertTrue(auth.check_token(k, t))
        self.assertFalse(auth.check_token(k, t[:-2] + "xx"))
        old = auth.make_token(k, now=time.time() - auth.MAX_AGE - 10)
        self.assertFalse(auth.check_token(k, old))
        self.assertGreater(int(t.split(".")[1]), time.time() + 364 * 86400)

    def test_password_change_invalidates(self):
        k = auth.signing_key()
        t = auth.make_token(k)
        s = open(SITE).read()
        open(SITE, "w").write(s.replace("FAKEHASH", "NEWHASH1"))
        os.utime(SITE, ns=(time.time_ns(), time.time_ns() + 10**9))
        try:
            k2 = auth.signing_key()
            self.assertNotEqual(k, k2)
            self.assertFalse(auth.check_token(k2, t))
        finally:
            open(SITE, "w").write(s)
            os.utime(SITE, ns=(time.time_ns(), time.time_ns() + 2 * 10**9))

    def test_no_cookie_redirects_to_login(self):
        r = req("GET", "/check", headers={"X-Forwarded-Uri": "/sheets/20261214.html"})
        self.assertEqual(r.status, 302)
        self.assertEqual(r.getheader("Location"), "/login?next=%2Fsheets%2F20261214.html")
        self.assertEqual(req("GET", "/login").status, 200)

    def test_login_flow(self):
        r = req("POST", "/login", "pw=wrong&next=/")
        self.assertEqual(r.status, 401)
        self.assertIsNone(r.getheader("Set-Cookie"))
        r = req("POST", "/login", "pw=right-pw&next=/%23d20261214")
        self.assertEqual(r.status, 303)
        ck = r.getheader("Set-Cookie")
        for part in ("HttpOnly", "Secure", "SameSite=Lax", "Max-Age=31536000"):
            self.assertIn(part, ck)
        self.assertNotIn("right-pw", ck)
        tok = ck.split(";")[0]
        self.assertEqual(req("GET", "/check", headers={"Cookie": tok}).status, 204)
        self.assertEqual(req("GET", "/logout").getheader("Set-Cookie").split(";")[0], "rs_auth=")

    def test_rate_limit(self):
        for _ in range(auth.PER_IP):
            req("POST", "/login", "pw=wrong", {"X-Forwarded-For": "9.9.9.9"})
        r = req("POST", "/login", "pw=right-pw", {"X-Forwarded-For": "9.9.9.9"})
        self.assertEqual(r.status, 429)
        self.assertEqual(req("POST", "/login", "pw=right-pw", {"X-Forwarded-For": "8.8.8.8"}).status, 303)

    def test_open_redirect_blocked(self):
        for bad in ("//evil.example", "https://evil.example", "/\\evil", "x", "/\t/evil.example", "/\r\nX: y"):
            self.assertEqual(auth.safe_next(bad), "/")
        self.assertEqual(auth.safe_next("/sheets/a.html"), "/sheets/a.html")
        self.assertTrue(auth.safe_next("/한글").isascii())

    def test_bad_input(self):
        self.assertFalse(auth.check_token(auth.signing_key(), "v1.9999999999.a.가나"))
        c = http.client.HTTPConnection("127.0.0.1", 18940, timeout=5)
        c.putrequest("POST", "/login"); c.putheader("Content-Length", "-5"); c.endheaders()
        self.assertEqual(c.getresponse().status, 400)

    def test_checker_down_is_503_not_fail(self):
        old = auth.PWCHECK
        auth.PWCHECK = "http://127.0.0.1:1/"
        try:
            self.assertEqual(req("POST", "/login", "pw=right-pw", {"X-Forwarded-For": "7.7.7.7"}).status, 503)
            self.assertNotIn("7.7.7.7", auth._fails)
        finally:
            auth.PWCHECK = old

    def test_parallel_attempts_capped(self):
        out = []
        th = [threading.Thread(target=lambda: out.append(req("POST", "/login", "pw=wrong", {"X-Forwarded-For": "6.6.6.6"}).status)) for _ in range(12)]
        [t.start() for t in th]; [t.join() for t in th]
        self.assertLessEqual(out.count(401), auth.PER_IP)
        self.assertEqual(out.count(401) + out.count(429), 12)


if __name__ == "__main__":
    unittest.main(verbosity=1)
