#!/usr/bin/env python3
"""Picker 화면 단추 받는 곳 — 깃허브 없이 서버가 '사요? 마요?' 재판정 요청을 받는다(주문 O-picker-받는곳, 2026-11-29 선생님 승인).

표준 라이브러리만 쓴다. 두 쪽이 한 파일에 있다.
  python3 picker_api.py serve [--host 127.0.0.1 --port 8795 --dir /srv/seoks/state/picker --key-file /run/seoks-picker/key]
      HTTP 받는 곳(systemd seoks-picker-api, 전용 사용자 seoks-picker). Caddy https://picker-api.3-34-169-45.sslip.io → 여기.
  python3 picker_api.py idle  --dir …      할 요청이 없으면 0(실행기 skip_if용 — 지금은 wake_dir로 깨우므로 예비)
  python3 picker_api.py work  --dir … [--max 6] [--simulate]
      실행기 작업 chart-api-sayo-request 가 부른다(허브 저장소 폴더에서). 줄 선 요청을 차례로 판정·올림·상태 기록.

HTTP
  POST /sayo     {"ticker":"NVDA","mode":"다시|꼼꼼히|긴급|바로","reason":"…"}  → 202 {"req","queued_at","state":"queued","position"}
                 ※ 2026-12-02 사요? 마요? 폐지(O-picker-사요폐지) — 지금은 인증 뒤 410 {"error":"closed"}(SAYO_CLOSED)
  GET  /status?req=<req>                                                 → {"req","state":queued|running|done|error,"ticker","mode","queued_at","started_at","finished_at","result"}
  GET  /health                                                           → {"ok":true,"key_set":bool,"queued":n,"today":n,"limit_day":20}
  POST /usage    {"app","feature","model","in","out","cache_read","cache_write","usd"} → 204  (키 없음, seoks.app 출처만, 한 주소 분당 30줄)
       앱별 질문하기 사용량 기록(주문 O-hq-질문사용량 12/1) — 질문·답 내용은 받지 않는다. <dir>/usage/<KST날짜>.jsonl 에 한 줄.
  GET  /quote?t=AAPL,005930.KS,^GSPC,…(야후 기호 그대로 120개까지, 키 없음 — Picker·Stock)                          → {"at","q":{티커:[가격, 전일 대비 %, 시각(초), 전일 종가, 시가, 고가, 저가]}}  (2026-12-01 선생님 "토큰 안 드는 실시간에 가까운 시세")
       정규장이면 서버의 토스 값이 먼저(몇 초), 없는 종목은 야후 spark(20개씩 한 번에, 종목마다 20초 묶음). 화면은 5초마다 불러도 됨. 같은 주소 10분 1,500번까지.
       이 값은 화면 표시용 — 매수·매도 판단과 알림은 확정 종가로 한다(12/23 석스님).
  POST /calc    {"ticker":"BE"}  (키 없음, seoks.app 출처만 — 2026-12-02 O-picker-전종목실시간 3 '찾아본 종목은 즉시')   → 202 {"req","state","position"}
       티커 화면이 연 종목 파일이 묵었을 때(기준일 < 보드 기준일) 그 한 종목 기술적 분석만 다시 계산(토큰 0, AI 판정 없음).
       분석 범위(S&P 500 + 시총 상위 100 — <dir>/calc_universe.json, 실행기가 씀) 안 종목만, 한 주소 분당 3번, 하루 300건, 같은 티커 10분 안이면 그 요청을 돌려줌.
  GET  /calc?req=<req>   (키 없음, 계산 요청만)                          → {"req","state",…,"data":<새 chart/data/t/<티커>.json>(done일 때)}
  인증(/sayo·/status): 헤더 X-Picker-Key 를 서버 비밀값 PICKER_REQ_KEY(키 파일)와 상수시간 비교. 비밀값이 없으면 /sayo·/status는 모두 거절(503 no-server-key).
  CORS: Origin 이 https://seoks.app 일 때만 허용(OPTIONS 204). 하루(KST) 받아들인 요청 20건까지(429 day-limit), 같은 티커 10분에 1번(429 ticker-wait).
  틀린 키는 같은 주소에서 10분에 10번까지(넘으면 429 too-many-fails).

큐(파일): <dir>/req/<req>.json(요청·상태), <dir>/wake/<req>(깨우기 표시 — 실행기가 보면 작업을 줄 세움, 작업이 집으면 지움).
  폴더는 seoks-picker:seoks-pq 2770 — 받는 곳(seoks-picker)과 실행기(seoks, seoks-pq 그룹)가 함께 쓴다.
키·이유 원문은 로그에 쓰지 않는다(이유는 요청 파일에만 — 서버 안, 커밋 안 함).
"""
import argparse, datetime as dt, hmac, json, os, re, secrets as _sec, subprocess, sys, threading, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from zoneinfo import ZoneInfo

KST = dt.timezone(dt.timedelta(hours=9))
NY = ZoneInfo('America/New_York')
ORIGIN = 'https://seoks.app'
DAY_LIMIT = 20
TICKER_GAP_S = 600
FAIL_LIMIT, FAIL_WINDOW_S = 10, 600
MAX_BODY = 4096
SAYO_CLOSED = True   # 사요? 마요? 폐지(2026-12-02, O-picker-사요폐지): POST /sayo → 410, 줄 선 사요 요청은 판정 없이 닫음
STALE_RUNNING_S = 3 * 3600      # 작업이 죽어 'running'으로 남은 요청은 3시간 뒤 error
MODES = {'다시': 'auto', '바로': 'auto', '꼼꼼히': 'panel4', '긴급': 'urgent',
         'auto': 'auto', 'panel4': 'panel4', 'full': 'full', 'urgent': 'urgent', '처음부터': 'full'}
TICKER_RE = re.compile(r'^[A-Z0-9][A-Z0-9.\-]{0,9}$')
REQ_RE = re.compile(r'^[a-z0-9]{6,24}$')
CALC_DAY_LIMIT, CALC_IP_LIMIT, CALC_IP_WINDOW = 300, 3, 60
QUOTE_RE = re.compile(r'^[A-Z0-9^][A-Z0-9.\-=^]{0,11}$')   # 야후 기호 그대로(BRK-B·005930.KS·^GSPC·KRW=X)


def now():
    return dt.datetime.now(KST)


# ───────────────────────── 사용량(/usage) ─────────────────────────
class Usage:
    """브라우저 앱이 Claude API를 쓴 뒤 보내는 사용량 한 줄(내용 없음, 숫자·짧은 이름만)을 하루 파일에 덧붙인다."""
    IP_LIMIT, IP_WINDOW = 30, 60
    NAME_RE = re.compile(r'^[a-z0-9][a-z0-9\-]{0,23}$')
    MODEL_RE = re.compile(r'^[a-z0-9][a-z0-9.\-]{0,39}$')

    def __init__(self, root):
        self.root, self.lock, self.hits = root, threading.Lock(), {}

    def allow(self, ip):
        t = time.time()
        with self.lock:
            h = [x for x in self.hits.get(ip, []) if t - x < self.IP_WINDOW]
            if len(h) >= self.IP_LIMIT:
                self.hits[ip] = h
                return False
            self.hits[ip] = h + [t]
            if len(self.hits) > 5000:
                self.hits = {k: v for k, v in self.hits.items() if v and t - v[-1] < self.IP_WINDOW}
            return True

    def add(self, b):
        def num(k, hi):
            v = b.get(k, 0)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 or v > hi:
                raise ValueError(k)
            return v
        app_ = str(b.get('app', ''))
        feat = str(b.get('feature', 'ask'))
        model = str(b.get('model', ''))
        if not (self.NAME_RE.match(app_) and self.NAME_RE.match(feat) and self.MODEL_RE.match(model)):
            raise ValueError('name')
        row = {'at': iso(), 'app': app_, 'feature': feat, 'model': model,
               'in': int(num('in', 5_000_000)), 'out': int(num('out', 1_000_000)),
               'cache_read': int(num('cache_read', 5_000_000)), 'cache_write': int(num('cache_write', 5_000_000)),
               'usd': round(float(num('usd', 50)), 6), 'src': 'browser'}
        d = os.path.join(self.root, 'usage')
        os.makedirs(d, exist_ok=True)
        with self.lock, open(os.path.join(d, now().strftime('%Y-%m-%d') + '.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')

# ───────────────────────── 시세(/quote) ─────────────────────────
class Quotes:
    """지금 가격. 정규장이면 서버의 토스 값(웹소켓 100종목은 1~2초, 나머지는 몇 초마다 훑은 값 — core/toss/stream.py·sweep.py)이 먼저고,
    없는 종목(지수·환율·선물)과 장 밖은 야후 spark. 전일 종가·시가·고가·저가는 늘 야후 것. 표준 라이브러리만, 메모리는 종목 수백 개 분.
    토스 값을 쓰는 조건: 야후보다 새 체결 · 3분 안에 쓴 파일 · 야후와 크게 어긋나지 않음. 하나라도 아니면 야후 값 그대로."""
    TTL, TTL_TOSS, MAX_T, IP_LIMIT, IP_WINDOW = 20, 180, 120, 1500, 600
    UA = {'User-Agent': 'Mozilla/5.0 (seoks-picker quote)'}
    LIVE = os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'toss', 'live')

    def __init__(self):
        self.c, self.lock, self.hits = {}, threading.Lock(), {}
        self.files, self.want, self.want_at, self.hold = {}, {}, 0, 0

    def allow(self, ip):
        t = time.time()
        with self.lock:
            h = [x for x in self.hits.get(ip, []) if t - x < self.IP_WINDOW]
            if len(h) >= self.IP_LIMIT:
                self.hits[ip] = h; return False
            h.append(t); self.hits[ip] = h
            if len(self.hits) > 2000: self.hits = {k: v for k, v in self.hits.items() if v and t - v[-1] < self.IP_WINDOW}
            return True

    def _spark(self, syms):
        url = 'https://query1.finance.yahoo.com/v8/finance/spark?range=1d&interval=5m&symbols=' + ','.join(syms)
        d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=self.UA), timeout=8))
        out = {}
        for k, v in (d or {}).items():
            cl = [x for x in (v.get('close') or []) if x is not None]; ts = v.get('timestamp') or []
            pc = v.get('chartPreviousClose') or v.get('previousClose')
            if not cl: continue
            p = float(cl[-1])
            out[k] = [round(p, 4), round((p / pc - 1) * 100, 2) if pc else None, int(ts[-1]) if ts else int(time.time()), pc,
                      *(round(float(x), 4) for x in (cl[0], max(cl), min(cl)))]       # 오늘의 시가·고가·저가(5분 값에서 잰 것)
        return out

    # ── 토스 값(서버 안 파일) ──
    def _file(self, name):
        """바뀐 때만 다시 읽는다. 3분 넘게 안 바뀌었으면 없는 것으로."""
        p = os.path.join(self.LIVE, name)
        try:
            m = os.stat(p).st_mtime
            if time.time() - m > 180:
                return {}
            if self.files.get(name, (0,))[0] != m:
                with open(p, encoding='utf-8') as f:
                    self.files[name] = (m, json.load(f).get('q') or {})
            return self.files[name][1]
        except (OSError, ValueError, AttributeError):
            return {}

    def toss(self, sym):
        """[가격, 체결 초] — 웹소켓과 훑은 값 중 새 체결. 없으면 None."""
        best = None
        v = self._file('sweep.json').get(sym)
        if v:
            best = [float(v[0]), int(v[1])]
        if '.' not in sym:
            w = self._file('quotes.json')
            w = w.get(sym) or w.get(sym.replace('-', '.'))
            try:
                if w and (best is None or dt.datetime.fromisoformat(w['t']).timestamp() > best[1]):
                    best = [float(w['p']), int(dt.datetime.fromisoformat(w['t']).timestamp())]
            except (KeyError, TypeError, ValueError):
                pass
        return best

    @staticmethod
    def day(sym, ts):
        return dt.datetime.fromtimestamp(ts, KST if sym.endswith(('.KS', '.KQ')) else NY).date()

    def merge(self, sym, y, x, asked):
        """야후 값 y 위에 토스 값 x. asked: 야후를 받은 시각."""
        if not x or x[1] <= y[2]:
            return y
        p, ts = x
        if self.day(sym, ts) == self.day(sym, y[2]):
            if not y[0] or abs(p / y[0] - 1) > (0.02 if ts - y[2] < 120 else 0.12):     # 같은 때 값이 어긋나면 야후
                return y
            pc, o, h, l = y[3], y[4], max(y[5], p), min(y[6], p)
        elif ts - y[2] < 5 * 86400 and asked >= ts - 120 and abs(p / y[0] - 1) <= 0.31:   # 오늘 첫 체결 — 야후에 아직 오늘 값이 없음(국내는 20분 늦음)
            pc, o, h, l = y[0], p, p, p
        else:
            return y
        return [round(p, 4), round((p / pc - 1) * 100, 2) if pc else None, ts, pc, o, h, l]

    def ask(self, tickers, t):
        """지금 화면이 보는 종목을 적어 둔다 → sweep.py가 보고 더 자주 훑는다(서버 안 파일, 밖으로 안 나감)."""
        with self.lock:
            self.want.update((x, int(t)) for x in tickers)
            if t - self.want_at < 3 or not USAGE_DIR[0]:
                return
            self.want_at = t
            self.want = {k: v for k, v in self.want.items() if t - v < 120}
            body = json.dumps(self.want)
        try:
            p = os.path.join(USAGE_DIR[0], 'want.json')
            with open(p + '.tmp', 'w', encoding='utf-8') as f:
                f.write(body)
            os.chmod(p + '.tmp', 0o640)
            os.replace(p + '.tmp', p)
        except OSError:
            pass

    def get(self, tickers):
        t = time.time()
        self.ask(tickers, t)
        T = {x: self.toss(x) for x in tickers}
        with self.lock:
            def old(x):
                if x not in self.c: return True
                a, v = self.c[x]; f = T[x]
                if t < self.hold: return False                                    # 야후가 막으면 1분 쉼(있던 값과 토스 값으로)
                if f and f[1] > v[2]: return t - a > (self.TTL_TOSS if self.day(x, f[1]) == self.day(x, v[2]) else 60)
                return t - a > (self.TTL if t - v[2] < 1800 else 60)      # 장이 닫힌 종목은 1분에 한 번이면 충분
            need = [x for x in tickers if old(x)]
        def pull(part):
            try:
                got = self._spark(part)
            except Exception as e:
                sys.stderr.write('%s quote 실패 %s\n' % (iso(), str(e)[:80])); got = {}
                if getattr(e, 'code', 0) == 429: self.hold = t + 60
            with self.lock:
                for k, v in got.items(): self.c[k] = (t, v)
        parts = [need[i:i + 20] for i in range(0, len(need), 20)]
        if len(parts) > 1:                                                        # 종목이 많은 화면도 한 번 받는 시간에(12/25 — 묶음을 차례로 받아 종목 수만큼 늦었음). 부르는 수는 그대로
            with ThreadPoolExecutor(3) as ex: list(ex.map(pull, parts))
        elif parts: pull(parts[0])
        with self.lock:
            if len(self.c) > 3000: self.c = {k: v for k, v in self.c.items() if t - v[0] < 3600}
            return {x: self.merge(x, self.c[x][1], T[x], self.c[x][0]) for x in tickers if x in self.c}


USAGE_DIR = ['']            # serve()가 --dir 로 바꿈(서버에서 이 사용자가 쓸 수 있는 유일한 자리)
QUOTES = Quotes()
USAGE = Usage('/tmp/seoks-usage')   # serve()가 --dir 로 바꿈


def iso(t=None):
    return (t or now()).isoformat(timespec='seconds')


# ───────────────────────── 큐 파일 ─────────────────────────
class Q:
    def __init__(self, d):
        self.d = d
        self.req = os.path.join(d, 'req')
        self.wake = os.path.join(d, 'wake')
        self.lock = threading.Lock()

    def ensure(self):
        for p in (self.req, self.wake):
            os.makedirs(p, exist_ok=True)

    def path(self, rid):
        return os.path.join(self.req, rid + '.json')

    def read(self, rid):
        try:
            with open(self.path(rid), encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return None

    def write(self, o):
        p = self.path(o['req'])
        tmp = p + '.tmp%d' % os.getpid()
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(o, f, ensure_ascii=False, indent=1)
        try:
            os.chmod(tmp, 0o664)
        except OSError:
            pass
        os.replace(tmp, p)

    def all(self):
        out = []
        try:
            names = os.listdir(self.req)
        except OSError:
            return out
        for n in names:
            if n.endswith('.json'):
                o = self.read(n[:-5])
                if o:
                    out.append(o)
        out.sort(key=lambda o: o.get('queued_at', ''))
        return out

    def wake_list(self):
        try:
            return sorted(n for n in os.listdir(self.wake) if not n.startswith('.'))
        except OSError:
            return []

    def unwake(self, rid):
        try:
            os.remove(os.path.join(self.wake, rid))
        except OSError:
            pass

    def poke(self, rid):
        p = os.path.join(self.wake, rid)
        with open(p, 'w') as f:
            f.write(iso())
        try:
            os.chmod(p, 0o664)
        except OSError:
            pass


def public(o):
    keys = ('req', 'state', 'ticker', 'mode', 'mode_in', 'queued_at', 'started_at', 'finished_at', 'result', 'error')
    return {k: o.get(k) for k in keys if o.get(k) is not None}


# ───────────────────────── 받는 곳 ─────────────────────────
class App:
    def __init__(self, qdir, key_file):
        self.q = Q(qdir)
        self.key_file = key_file
        self._key, self._key_sig = None, None
        self.fails = {}          # 주소 → [시각…]
        self.calc_hits = {}      # /calc 주소 → [시각…]
        self.flock = threading.Lock()

    def key(self):
        try:
            st = os.stat(self.key_file)
            sig = (st.st_mtime_ns, st.st_size, st.st_ino)
            if sig != self._key_sig:
                with open(self.key_file, encoding='utf-8') as f:
                    self._key = f.read().strip() or None
                self._key_sig = sig
        except OSError:
            self._key, self._key_sig = None, None
        return self._key

    def fail_count(self, ip, add=False):
        t = time.time()
        with self.flock:
            L = [x for x in self.fails.get(ip, []) if t - x < FAIL_WINDOW_S]
            if add:
                L.append(t)
            if L:
                self.fails[ip] = L
            else:
                self.fails.pop(ip, None)
            if len(self.fails) > 5000:   # 넘치면 비움(메모리 보호)
                self.fails.clear()
            return len(L)

    def auth(self, given, ip):
        """(ok, http_status, error)"""
        k = self.key()
        if not k:
            return False, 503, 'no-server-key'
        if self.fail_count(ip) >= FAIL_LIMIT:
            return False, 429, 'too-many-fails'
        if not given or not hmac.compare_digest(given.encode('utf-8'), k.encode('utf-8')):
            self.fail_count(ip, add=True)
            return False, 401, 'bad-key'
        return True, 200, None

    def health(self):
        L = self.q.all()
        today = now().date().isoformat()
        return {'ok': True, 'key_set': bool(self.key()), 'queued': sum(1 for o in L if o.get('state') == 'queued'),
                'running': sum(1 for o in L if o.get('state') == 'running'),
                'today': sum(1 for o in L if str(o.get('queued_at', '')).startswith(today)), 'limit_day': DAY_LIMIT,
                'at': iso()}

    def sayo(self, body):
        tk = str(body.get('ticker', '')).strip().upper().replace('.', '-')
        if not TICKER_RE.match(tk):
            return 400, {'error': 'bad-ticker'}
        m_in = str(body.get('mode', '다시')).strip() or '다시'
        mode = MODES.get(m_in)
        if not mode:
            return 400, {'error': 'bad-mode', 'modes': ['다시', '꼼꼼히', '긴급', '바로']}
        reason = ' '.join(str(body.get('reason', '') or '').split())[:120]
        if mode == 'urgent' and not reason:
            return 400, {'error': 'reason-required'}
        with self.q.lock:
            self.q.ensure()
            L = self.q.all()
            t = now()
            today = t.date().isoformat()
            L = [o for o in L if o.get('mode') != 'calc']   # 계산 요청(/calc)은 따로 센다
            n_today = sum(1 for o in L if str(o.get('queued_at', '')).startswith(today))
            if n_today >= DAY_LIMIT:
                return 429, {'error': 'day-limit', 'limit_day': DAY_LIMIT}
            for o in reversed(L):
                if o.get('ticker') == tk:
                    try:
                        age = (t - dt.datetime.fromisoformat(o['queued_at'])).total_seconds()
                    except (KeyError, ValueError):
                        continue
                    if age < TICKER_GAP_S:
                        return 429, {'error': 'ticker-wait', 'retry_after_s': int(TICKER_GAP_S - age), 'req': o.get('req')}
            rid = t.strftime('%m%d%H%M') + _sec.token_hex(4)
            o = {'req': rid, 'state': 'queued', 'ticker': tk, 'mode': mode, 'mode_in': m_in, 'reason': reason, 'queued_at': iso(t)}
            self.q.write(o)
            self.q.poke(rid)
            pos = sum(1 for x in L if x.get('state') in ('queued', 'running')) + 1
        return 202, {'req': rid, 'queued_at': o['queued_at'], 'state': 'queued', 'position': pos}

    def calc_allow(self, ip):
        t = time.time()
        with self.flock:
            h = [x for x in self.calc_hits.get(ip, []) if t - x < CALC_IP_WINDOW]
            if len(h) >= CALC_IP_LIMIT:
                self.calc_hits[ip] = h
                return False
            self.calc_hits[ip] = h + [t]
            if len(self.calc_hits) > 3000:
                self.calc_hits = {k: v for k, v in self.calc_hits.items() if v and t - v[-1] < CALC_IP_WINDOW}
            return True

    def calc(self, body):
        tk = str(body.get('ticker', '')).strip().upper().replace('.', '-')
        if not TICKER_RE.match(tk):
            return 400, {'error': 'bad-ticker'}
        try:   # 분석 범위 — 실행기(work)가 chart/db/universe.json에서 씀. 없으면 모양 검사만
            uni = set(json.load(open(os.path.join(self.q.d, 'calc_universe.json'), encoding='utf-8')).get('t') or [])
        except (OSError, ValueError, AttributeError, TypeError):
            uni = set()
        if uni and tk not in uni:
            return 400, {'error': 'not-in-universe'}
        try:   # 12/4 A 실행기: 큐 쓰기 실패가 처리기를 죽여 Caddy 502만 보이던 것 → 어느 단계·어떤 오류인지 돌려준다(경로·내용 없음)
            return self._calc_queue(tk)
        except Exception as e:  # noqa: BLE001 — 처리기가 죽으면 받는 쪽엔 502만 남는다
            print('calc 큐 쓰기 실패:', repr(e), flush=True)
            return 503, {'error': 'queue', 'why': type(e).__name__, 'errno': getattr(e, 'errno', None)}

    def _calc_queue(self, tk):
        with self.q.lock:
            self.q.ensure()
            L = [o for o in self.q.all() if o.get('mode') == 'calc']
            t = now()
            for o in reversed(L):   # 같은 티커 10분 안 요청은 그것을 돌려줌(새로 줄 세우지 않음)
                if o.get('ticker') == tk:
                    try:
                        age = (t - dt.datetime.fromisoformat(o['queued_at'])).total_seconds()
                    except (KeyError, ValueError):
                        continue
                    if age < TICKER_GAP_S and o.get('state') != 'error':
                        return 200, {'req': o['req'], 'state': o.get('state'), 'queued_at': o.get('queued_at'), 'same': True}
            today = t.date().isoformat()
            if sum(1 for o in L if str(o.get('queued_at', '')).startswith(today)) >= CALC_DAY_LIMIT:
                return 429, {'error': 'day-limit', 'limit_day': CALC_DAY_LIMIT}
            rid = t.strftime('%m%d%H%M') + _sec.token_hex(4)
            o = {'req': rid, 'state': 'queued', 'ticker': tk, 'mode': 'calc', 'mode_in': 'calc', 'queued_at': iso(t)}
            self.q.write(o)
            self.q.poke(rid)
            pos = sum(1 for x in self.q.all() if x.get('state') in ('queued', 'running'))
        return 202, {'req': rid, 'queued_at': o['queued_at'], 'state': 'queued', 'position': pos}

    def calc_status(self, rid):
        if not rid or not REQ_RE.match(rid):
            return 400, {'error': 'bad-req'}
        o = self.q.read(rid)
        if not o or o.get('mode') != 'calc':
            return 404, {'error': 'no-such-req'}
        r = public(o)
        if o.get('state') == 'done':
            try:
                with open(os.path.join(self.q.req, rid + '.tdata'), encoding='utf-8') as f:
                    r['data'] = json.load(f)
            except (OSError, ValueError):
                pass
        return 200, r

    def status(self, rid):
        if not rid or not REQ_RE.match(rid):
            return 400, {'error': 'bad-req'}
        o = self.q.read(rid)
        if not o:
            return 404, {'error': 'no-such-req'}
        if o.get('state') == 'queued':
            L = [x for x in self.q.all() if x.get('state') in ('queued', 'running')]
            o['position'] = next((i + 1 for i, x in enumerate(L) if x.get('req') == rid), None)
            r = public(o)
            r['position'] = o['position']
            return 200, r
        return 200, public(o)


def make_handler(app):
    class H(BaseHTTPRequestHandler):
        server_version = 'seoks-picker/1'
        sys_version = ''

        def log_message(self, fmt, *a):   # 주소·경로·상태만(키·본문 없음)
            sys.stderr.write('%s %s %s\n' % (iso(), self.client_ip(), fmt % a))

        def client_ip(self):
            ip = self.client_address[0]
            if ip in ('127.0.0.1', '::1'):   # Caddy 뒤 — 앞 주소를 믿는다(127.0.0.1에서만 들음)
                xf = self.headers.get('X-Forwarded-For', '')
                if xf:
                    ip = xf.split(',')[0].strip()[:64]
            return ip

        def cors(self):
            if self.headers.get('Origin') == ORIGIN:
                self.send_header('Access-Control-Allow-Origin', ORIGIN)
                self.send_header('Vary', 'Origin')
                self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
                self.send_header('Access-Control-Allow-Headers', 'Content-Type, X-Picker-Key')
                self.send_header('Access-Control-Max-Age', '600')

        def send(self, code, obj, extra=None):
            b = json.dumps(obj, ensure_ascii=False).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(b)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.cors()
            self.end_headers()
            self.wfile.write(b)

        def do_OPTIONS(self):
            if self.headers.get('Origin') != ORIGIN:
                return self.send(403, {'error': 'origin'})
            self.send_response(204)
            self.cors()
            self.send_header('Content-Length', '0')
            self.end_headers()

        def bad_origin(self):
            o = self.headers.get('Origin')
            return o is not None and o != ORIGIN

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ('/health', '/'):
                return self.send(200, app.health())
            if u.path == '/quote':
                if self.bad_origin():
                    return self.send(403, {'error': 'origin'})
                if not QUOTES.allow(self.client_ip()):
                    return self.send(429, {'error': 'too-many'}, {'Retry-After': '60'})
                raw = (parse_qs(u.query).get('t') or [''])[0].upper()
                tk = [x for x in dict.fromkeys(raw.split(',')) if QUOTE_RE.match(x)][:Quotes.MAX_T]
                if not tk:
                    return self.send(400, {'error': 'no-ticker'})
                return self.send(200, {'at': int(time.time()), 'q': QUOTES.get(tk)})
            if u.path == '/calc':
                if self.bad_origin():
                    return self.send(403, {'error': 'origin'})
                code, obj = app.calc_status((parse_qs(u.query).get('req') or [''])[0])
                return self.send(code, obj)
            if u.path != '/status':
                return self.send(404, {'error': 'not-found'})
            if self.bad_origin():
                return self.send(403, {'error': 'origin'})
            ok, code, err = app.auth(self.headers.get('X-Picker-Key'), self.client_ip())
            if not ok:
                return self.send(code, {'error': err})
            rid = (parse_qs(u.query).get('req') or [''])[0]
            code, obj = app.status(rid)
            self.send(code, obj)

        def do_POST(self):
            u = urlparse(self.path)
            if u.path == '/usage':
                if self.headers.get('Origin') != ORIGIN:
                    return self.send(403, {'error': 'origin'})
                if not USAGE.allow(self.client_ip()):
                    return self.send(429, {'error': 'too-many'}, {'Retry-After': '60'})
                try:
                    n = int(self.headers.get('Content-Length') or 0)
                except ValueError:
                    n = -1
                if n <= 0 or n > 1024:
                    return self.send(400, {'error': 'bad-body'})
                try:
                    body = json.loads(self.rfile.read(n).decode('utf-8'))
                    if not isinstance(body, dict):
                        raise ValueError
                    USAGE.add(body)
                except (ValueError, UnicodeDecodeError, OSError):
                    return self.send(400, {'error': 'bad-usage'})
                self.send_response(204)
                self.cors()
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            if u.path == '/calc':
                if self.headers.get('Origin') != ORIGIN:
                    return self.send(403, {'error': 'origin'})
                if not app.calc_allow(self.client_ip()):
                    return self.send(429, {'error': 'too-many'}, {'Retry-After': '60'})
                try:
                    n = int(self.headers.get('Content-Length') or 0)
                except ValueError:
                    n = -1
                if n <= 0 or n > 256:
                    return self.send(400, {'error': 'bad-body'})
                try:
                    body = json.loads(self.rfile.read(n).decode('utf-8'))
                    if not isinstance(body, dict):
                        raise ValueError
                except (ValueError, UnicodeDecodeError):
                    return self.send(400, {'error': 'bad-json'})
                code, obj = app.calc(body)
                return self.send(code, obj)
            if u.path != '/sayo':
                return self.send(404, {'error': 'not-found'})
            if self.bad_origin():
                return self.send(403, {'error': 'origin'})
            ok, code, err = app.auth(self.headers.get('X-Picker-Key'), self.client_ip())
            if not ok:
                return self.send(code, {'error': err})
            try:
                n = int(self.headers.get('Content-Length') or 0)
            except ValueError:
                n = -1
            if n <= 0 or n > MAX_BODY:
                return self.send(413 if n > MAX_BODY else 400, {'error': 'bad-body'})
            try:
                body = json.loads(self.rfile.read(n).decode('utf-8'))
                if not isinstance(body, dict):
                    raise ValueError
            except (ValueError, UnicodeDecodeError):
                return self.send(400, {'error': 'bad-json'})
            # 사요? 마요? 폐지(2026-12-02 13:03 선생님, 주문 O-picker-사요폐지) — 판정 요청은 받지 않는다. /calc·/quote는 그대로
            if SAYO_CLOSED:
                return self.send(410, {'error': 'closed', 'note': '사요? 마요? 판정은 2026-12-02 폐지됐어요 — 기술적 분석은 그대로예요'})
            code, obj = app.sayo(body)
            extra = {'Retry-After': str(obj['retry_after_s'])} if obj.get('retry_after_s') else None
            self.send(code, obj, extra)

    return H


def reload_when_changed():
    """서버 허브가 이 파일의 새 판을 당기면(5분마다) 스스로 끝나고 systemd(Restart=always, 3초)가 새 판으로 켠다. 문법이 깨진 판이면 그대로 돈다."""
    me = os.path.abspath(__file__)
    try:
        with open(me, encoding='utf-8') as f:
            was = f.read()
    except OSError:
        return
    while True:
        time.sleep(30)
        try:
            with open(me, encoding='utf-8') as f:
                new = f.read()
            if new and new != was:
                compile(new, me, 'exec')
                sys.stderr.write(f'{iso()} 새 판 — 다시 켬\n')
                os._exit(0)
        except (OSError, SyntaxError, ValueError):
            pass


def serve(A):
    global USAGE
    USAGE = Usage(A.dir)
    USAGE_DIR[0] = A.dir
    threading.Thread(target=reload_when_changed, daemon=True).start()
    app = App(A.dir, A.key_file)
    try:
        app.q.ensure()
    except OSError as e:
        sys.stderr.write(f'큐 폴더를 만들 수 없음: {e}\n')
    srv = ThreadingHTTPServer((A.host, A.port), make_handler(app))
    srv.daemon_threads = True
    sys.stderr.write(f'{iso()} picker 받는 곳 {A.host}:{A.port} 큐 {A.dir} 키 {"있음" if app.key() else "없음 — 모두 거절"}\n')
    srv.serve_forever()


# ───────────────────────── 실행기 쪽(작업 chart-api-sayo-request) ─────────────────────────
def mask(s):
    s = re.sub(r'sk-ant-[A-Za-z0-9_\-]+', 'sk-ant-***', s or '')
    return re.sub(r'(github_pat_|ghp_)[A-Za-z0-9_]+', r'\1***', s)


def run(cmd, cwd, timeout=3600):
    """(rc, 마지막 줄들) — 출력은 실행기 로그로 그대로 흘림."""
    print('$', ' '.join(cmd) if isinstance(cmd, list) else cmd, flush=True)
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    tail = []
    t0 = time.time()
    for line in p.stdout:
        sys.stdout.write(mask(line))
        tail = (tail + [line.rstrip()])[-8:]
        if time.time() - t0 > timeout:
            p.kill()
            tail.append('시간 넘김')
            break
    rc = p.wait()
    return rc, [mask(x) for x in tail if x.strip()]


def last_session(hub):
    """마지막으로 끝난 미국 거래일(마감 + 15분, 반일장·휴장 반영) — Picker chart/tools/us_session.py(공동 시세 풀 core/data/prices.py 규칙)."""
    p = os.path.join(hub, 'chart', 'tools')
    if p not in sys.path:
        sys.path.append(p)   # 뒤에 붙여 표준 모듈을 가리지 않게
    import us_session
    return us_session.last_session()


def need_calc(hub, tk):
    """분석 자료가 없거나, 기준일이 마지막으로 끝난 미국 거래일과 다르면 그 종목만 다시 계산(12/1 O-hq-시세판정점검 — 예전 '4일 넘음' 대신)."""
    p = os.path.join(hub, 'chart', 'data', 't', f'{tk}.json')
    try:
        asof = json.load(open(p, encoding='utf-8')).get('asof', '')
        if not asof:
            return True
        try:
            return asof[:10] != last_session(hub).isoformat()   # 앞서면 묵음, 뒤면 장중 값이 종가로 들어간 판
        except Exception:
            return (dt.date.today() - dt.date.fromisoformat(asof[:10])).days > 4
    except (OSError, ValueError):
        return True


def result_of(hub, tk):
    def jl(p):
        try:
            return json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):
            return None
    sy = jl(os.path.join(hub, 'chart', 'data', 'sayo', f'{tk}.json')) or {}
    pd = jl(os.path.join(hub, 'chart', 'data', 'sayo', 'pending', f'{tk}.json')) or {}
    H0 = (sy.get('history') or [{}])[0] or {}
    P = pd.get('rec') if isinstance(pd.get('rec'), dict) and (pd['rec'].get('made') or '') > (H0.get('made') or '') else None
    H = P or H0
    return {'ticker': tk, 'date': H.get('date'), 'verdict': H.get('verdict'), 'team': H.get('team'),
            'headline': H.get('headline'), 'made': H.get('made'), 'urgent': bool(H.get('urgent')),
            'pending': bool(P), 'shown': '다음 정시(06:35)에 화면 반영' if P else ('긴급 — 바로 반영' if H.get('urgent') else '바로 반영'),
            'file': f'chart/data/sayo/{tk}.json'}


def sweep(q):
    """죽은 작업이 남긴 running·오래된 깨우기 표시 정리."""
    t = now()
    for o in q.all():
        if o.get('state') == 'running':
            try:
                age = (t - dt.datetime.fromisoformat(o.get('started_at') or o['queued_at'])).total_seconds()
            except (KeyError, ValueError):
                age = STALE_RUNNING_S + 1
            if age > STALE_RUNNING_S:
                o.update(state='error', error='stale', finished_at=iso(), result={'note': '작업이 끝을 알리지 못했어요(서버 재시작 등) — 다시 요청해 주세요'})
                q.write(o)
    for rid in q.wake_list():   # 요청 파일이 없거나 이미 끝난 표시는 지움
        o = q.read(rid)
        if not o or o.get('state') != 'queued':
            q.unwake(rid)


def write_universe(q, hub):
    """받는 곳이 /calc 요청을 분석 범위(S&P 500 + 시총 상위 100) 안 종목만 받게 목록을 큐 폴더에 둔다."""
    try:
        uni = json.load(open(os.path.join(hub, 'chart', 'db', 'universe.json'), encoding='utf-8'))['list']
        p = os.path.join(q.d, 'calc_universe.json')
        tmp = p + '.tmp%d' % os.getpid()
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'at': iso(), 't': sorted({x['t'] for x in uni if x.get('t')})}, f)
        os.chmod(tmp, 0o664)
        os.replace(tmp, p)
    except (OSError, ValueError, KeyError) as e:
        print('분석 범위 목록 못 씀:', e, flush=True)


def do_calc(q, o, hub, tools, simulate=False):
    """/calc 요청 — 그 한 종목 기술적 분석만 다시(토큰 0). 결과 파일을 req/<req>.tdata로 두면 받는 곳이 바로 돌려준다."""
    tk = o['ticker']
    tp = os.path.join(hub, 'chart', 'data', 't', f'{tk}.json')
    steps, pushed = [], None
    if simulate:
        time.sleep(0.2)
        steps.append('simulate')
    elif need_calc(hub, tk):
        cache = os.path.join(os.environ.get('RUNNER_CACHE', '/tmp'), 'chart_px')   # 06:35 chart-daily와 같은 시세 묶음(전 종목) — 그 종목만 새로 받음
        os.makedirs(cache, exist_ok=True)
        for c in (['python', 'fetch.py', cache, '--only', tk], ['python', 'engine.py', cache, tk]):
            rc, tail = run(c, tools, 600)
            if rc:
                raise RuntimeError(f'{c[1]} 실패: ' + (tail[-1] if tail else f'rc={rc}'))
        steps.append('calc')
        crc, _ = run(['python', 'api_commit.py', f'Picker: {tk} 기술적 분석 바로 다시 계산(서버 받는 곳 /calc)', f'chart/data/t/{tk}.json', f'chart/data/h/{tk}.json'], tools, 300)   # 한 종목이면 engine이 index.json은 안 씀(20개 넘을 때만)
        pushed = crc == 0
    else:
        steps.append('fresh')   # 그사이 06:35 판 등으로 이미 새로워짐
    try:
        d = json.load(open(tp, encoding='utf-8'))
    except (OSError, ValueError) as e:
        raise RuntimeError(f'결과 파일 없음: {e}')
    dp = os.path.join(q.req, o['req'] + '.tdata')
    with open(dp + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False)
    os.chmod(dp + '.tmp', 0o664)
    os.replace(dp + '.tmp', dp)
    r = {'ticker': tk, 'asof': d.get('asof'), 'steps': steps, 'verdict': (d.get('view') or {}).get('verdict')}
    if pushed is not None:
        r['pushed'] = pushed
        if not pushed:
            r['note'] = '계산은 했지만 올리기에 실패 — 이 화면에는 새 값, 다음 자동 커밋 때 올라가요'
    o.update(state='done', finished_at=iso(), result=r)


def work(A):
    q = Q(A.dir)
    hub = os.path.abspath(A.hub)
    tools = os.path.join(hub, 'chart', 'tools')
    if not os.path.isdir(tools):
        sys.exit(f'chart/tools 없음: {tools}')
    sweep(q)
    write_universe(q, hub)
    for n in os.listdir(q.req):   # 하루 지난 계산 결과 파일 정리
        if n.endswith('.tdata'):
            try:
                if time.time() - os.path.getmtime(os.path.join(q.req, n)) > 86400:
                    os.remove(os.path.join(q.req, n))
            except OSError:
                pass
    done = 0
    ncalc = 0
    fails = 0
    while done < A.max:
        L = [o for o in q.all() if o.get('state') == 'queued']
        if not L:
            break
        L.sort(key=lambda o: (o.get('mode') != 'calc', o.get('queued_at', '')))   # 계산 요청(몇 초)을 판정(몇 분)보다 먼저
        o = L[0]
        rid, tk, mode = o['req'], o['ticker'], o['mode']
        q.unwake(rid)
        o.update(state='running', started_at=iso())
        q.write(o)
        print(f'── 요청 {rid}: {tk} {mode}', flush=True)
        try:
            if mode == 'calc':
                do_calc(q, o, hub, tools, A.simulate)
            elif SAYO_CLOSED:   # 폐지 전에 줄 선 사요 요청 — 판정하지 않고 닫는다(O-picker-사요폐지)
                o.update(state='error', error='closed', finished_at=iso(),
                         result={'note': '사요? 마요? 판정은 2026-12-02 폐지됐어요 — 지난 판정 기록은 그대로예요'})
            elif A.simulate:
                time.sleep(0.2)
                o.update(state='done', finished_at=iso(), result={'ticker': tk, 'verdict': '시험', 'headline': '시험 실행(--simulate)', 'pending': False})
            elif not os.environ.get('ANTHROPIC_API_KEY'):
                o.update(state='error', error='no-api-key', finished_at=iso(),
                         result={'note': '서버에 Claude API 키(ANTHROPIC_API_KEY)가 아직 없어요 — 지휘 본부가 서버 비밀값을 넣으면 돌아요'})
            else:
                steps = []
                if need_calc(hub, tk):   # 분석 자료가 없거나 4일 넘게 묵었으면 그 종목만 계산(chart-api.yml '그 종목 계산'과 같음)
                    wp = os.path.join(hub, 'chart', 'db', 'watch.json')
                    w = json.load(open(wp, encoding='utf-8'))
                    if tk not in w.get('tickers', []):
                        w.setdefault('tickers', []).append(tk)
                        json.dump(w, open(wp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    cache = os.path.join(os.environ.get('RUNNER_CACHE', '/tmp'), 'chart_px')
                    os.makedirs(cache, exist_ok=True)
                    for c in (['python', 'universe.py', '--offline'], ['python', 'fetch.py', cache], ['python', 'engine.py', cache, tk]):
                        rc, tail = run(c, tools, 1800)
                        if rc:
                            raise RuntimeError(f'{c[1]} 실패: ' + (tail[-1] if tail else f'rc={rc}'))
                    steps.append('calc')
                rc, tail = run(['python', 'sayo_api.py', 'one', tk, mode, o.get('reason') or ''], tools, 3000)
                crc, ctail = run(['python', 'api_commit.py', f'Picker: {tk} 사요? 마요? 바로 다시 판정(API · 서버 받는 곳)',
                                  'chart/data', 'chart/db/sayo', 'chart/db/watch.json', 'chart/db/universe.json', 'chart/db/api'], tools, 300)
                if rc:
                    note = tail[-1] if tail else f'rc={rc}'
                    o.update(state='error', error='sayo-failed', finished_at=iso(),
                             result={'note': '판정이 끝나지 못했어요: ' + note[:200] + ' — 지난 판정은 그대로예요'})
                else:
                    r = result_of(hub, tk)
                    r['steps'] = steps
                    r['pushed'] = crc == 0
                    if crc:
                        r['note'] = '판정은 했지만 올리기에 실패 — 다음 자동 커밋 때 올라가요'
                    o.update(state='done', finished_at=iso(), result=r)
        except Exception as e:
            o.update(state='error', error='exception', finished_at=iso(), result={'note': mask(str(e))[:200]})
        q.write(o)
        print(f'── 요청 {rid}: {o["state"]}', flush=True)
        if mode == 'calc':   # 계산 요청은 판정 한도(--max)에 넣지 않되 한 번에 30건까지
            ncalc += 1
            if ncalc >= 30:
                done = A.max
        else:
            done += 1
        fails += o['state'] == 'error'
    print(f'처리 판정 {done if done < A.max or not ncalc else done}건 · 계산 {ncalc}건(실패 {fails})', flush=True)
    # 실패해도 작업은 성공으로 끝낸다 — 요청마다 상태 파일에 남겼고, 실행기의 '2번 연달아 실패' 회신은 작업 자체가 깨졌을 때만


def idle(A):
    q = Q(A.dir)
    return 0 if not any(o.get('state') == 'queued' for o in q.all()) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['serve', 'work', 'idle'])
    ap.add_argument('--dir', default='/srv/seoks/state/picker')
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--port', type=int, default=8795)  # 8790은 블록팡 API 몫 — 포트 장부 core/runner/ports.md
    ap.add_argument('--key-file', default='/run/seoks-picker/key')
    ap.add_argument('--hub', default=os.environ.get('GITHUB_WORKSPACE', '.'))
    ap.add_argument('--max', type=int, default=6)
    ap.add_argument('--simulate', action='store_true', help='시험: 판정 대신 가짜 결과')
    A = ap.parse_args()
    if A.what == 'serve':
        serve(A)
    elif A.what == 'work':
        work(A)
    else:
        sys.exit(idle(A))


if __name__ == '__main__':
    main()
