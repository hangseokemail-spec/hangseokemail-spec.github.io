"""토스증권 웹소켓 실시간 시세 데몬 — 주문 O-hq-토스실시간(2026-12-02 선생님 "코드로 자동 기능 가능하다면 이걸로 바꿔").

서버에서 상주(systemd seoks-toss-stream, stream_install.sh). LLM 토큰 0 — 표준 라이브러리만.
- 연결은 **하나만**(계정 한도의 나머지 하나는 예비로 비워 둔다). 토큰은 toss.py 토큰 파일을 잠금째 재사용(새로 받지 않음 —
  토스는 클라이언트당 토큰 하나라 새로 받으면 다른 작업이 끊긴다. 401·끊김 뒤에만 Toss._issue(bad=옛 토큰)).
- 미국 정규장(개장 5분 전 ~ 마감 20분 뒤, core/runner/checks.py us-closed 와 같은 창)에만 연결, 그 밖에는 끊고 잔다.
- 끊기면 지수 백오프(5초 → 최대 5분)로 다시. 받은 체결가는 메모리에 두고 2초마다
  $RUNNER_ROOT/share/toss/live/quotes.json = {"at","source":"toss-ws","q":{종목:{"p","t"}}} 원자적 쓰기
  (읽는 쪽 core/data/prices.py toss_live()·read.live_map()이 이 모양을 읽음), 상태 share/toss/live/status.json.
- 그림자(이틀): 1분마다 서버 공유 폴더의 REST 장중 값(share/toss/latest/us_live.json)과 같은 종목 차이를 재 요약 한 줄을
  $RUNNER_ROOT/state/toss/shadow_ws.jsonl 에(서버). 요약만 허브로 옮기는 것은 확인 작업 몫.
- 주문 쪽은 없다(구독·시세 메시지만). 토큰·비밀값은 어디에도 찍지 않는다.

  python3 stream.py               # 데몬(systemd가 부름)
  python3 stream.py --once 60     # 시험: 장 창과 상관없이 60초만 붙어 보고 상태를 찍고 끝(구독 응답 확인)
프로토콜은 공식 문서(서버가 12/2 받은 원장 snap/toss/docs/2026-12-02/ asyncapi.json·overview.md)대로:
  주소 wss://openapi-ws.tossinvest.com/ws/v1 · 머리 Authorization: Bearer <REST와 같은 토큰>(401 무효·403 IP) · 계정당 연결 2개(3번째면
  가장 오래된 것이 끊김) · 연결당 구독 100건 · 선언 5회/초 · 구독 = JSON 배열 하나 [{"type":"trade:us","codes":[…]}](full-replace) ·
  ack {"type":"subscriptions","subscribed","rejected"} · 체결 {"type":"message","topic":"trade:us:AAPL","data":{"price","volume","timestamp","currency"}} ·
  오류 {"type":"error","error":{"code"}}(server-shutdown·auth-revoked·too-many-topics·rate-limit-exceeded) · 텍스트 PING 60초 → {"type":"pong"}.
  체결은 프리·애프터에도 오므로 정규장 체결만 장중 값에 넣는다.
"""
import argparse, base64, datetime as dt, json, os, random, socket, ssl, struct, sys, time, urllib.parse
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'kis'))       # 국내 예비(sweep.py)
HUB = os.environ.get('RUNNER_HUB', os.path.normpath(os.path.join(HERE, '..', '..')))
ROOT = os.environ.get('RUNNER_ROOT', '/srv/seoks')
KST, NY = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
UA = 'seoks-toss/1.0'

PROTO = {
    'url': os.environ.get('TOSS_WS_URL', 'wss://openapi-ws.tossinvest.com/ws/v1'),
    'max_symbols': int(os.environ.get('TOSS_WS_MAX', '100')),   # 연결당 구독 100건(codes 합산) — 문서 2026-12-02
    'ping_sec': 60,              # 텍스트 PING 60초 권장(클라이언트 수신 180초 없으면 서버가 끊음) — 응답 {"type":"pong"}
}


def now_kst():
    return dt.datetime.now(KST)


def jload(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return d


def atomic(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f'{path}.{os.getpid()}.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, path)


def load_secrets():
    """systemd로 돌 때: 비밀값 파일에서 TOSS_ 두 줄과 KIS_ 두 줄(국내 예비)만 환경에 올린다(다른 비밀값은 읽지 않음, 값은 찍지 않음)."""
    if os.environ.get('TOSS_CLIENT_ID'):
        return
    for line in open(os.environ.get('SEOKS_SECRETS', '/etc/seoks/secrets.env'), encoding='utf-8'):
        k, _, v = line.strip().partition('=')
        if k in ('TOSS_CLIENT_ID', 'TOSS_CLIENT_SECRET', 'KIS_APP_KEY', 'KIS_APP_SECRET') and v:
            os.environ[k] = v.strip().strip('"\'')


def sd_notify(msg):
    """systemd Type=notify·WatchdogSec — 멈추면 systemd가 다시 켠다(실행기는 seoks라 서비스를 직접 못 켬)."""
    addr = os.environ.get('NOTIFY_SOCKET')
    if not addr:
        return
    try:
        s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        s.connect('\0' + addr[1:] if addr.startswith('@') else addr)
        s.sendall(msg.encode())
        s.close()
    except OSError:
        pass


WRITE_SEC = 2                    # 받은 값을 파일로 옮기는 간격(12/23 10초 → 2초)
CODE = [os.path.join(HERE, x) for x in ('stream.py', 'sweep.py', 'toss.py', '../kis/kis.py')]


def code_text():
    out = []
    for p in CODE:
        with open(p, encoding='utf-8') as f:
            out.append(f.read())
    return out


CODE_WAS = code_text()


def code_changed():
    """서버 허브는 5분마다 당겨진다 — 이 파일이나 sweep.py가 바뀌면 끝내고 systemd가 새 코드로 다시 켠다(20초쯤 빔). 문법이 깨진 판이면 그대로 돈다."""
    try:
        now = code_text()
        if now == CODE_WAS:
            return False
        for p, x in zip(CODE, now):
            compile(x, p, 'exec')
        return True
    except (OSError, SyntaxError, ValueError):
        return False


# ── 장 창 ──
def market_open(now=None):
    cal = (jload(os.path.join(HUB, 'core', 'calendar.json'), {}) or {}).get('us', {})
    n = (now or dt.datetime.now(NY)).astimezone(NY)
    d = n.date().isoformat()
    if n.weekday() >= 5 or d in (cal.get('closed') or {}):
        return False
    hm = lambda t: dt.datetime.combine(n.date(), dt.time(*map(int, t.split(':'))), NY)
    op = hm(cal.get('open', '09:30')) - dt.timedelta(minutes=5)
    cl = hm(cal.get('half_close', '13:00') if d in (cal.get('half_days') or []) else cal.get('close', '16:00')) + dt.timedelta(minutes=20)
    return op <= n <= cl


# ── 구독 종목(우선순위: 시장 ETF·ETF 묶음(core/model/universe.json) → 시총 상위 100(TOP100·Picker) → 나머지 Picker) ──
def symbols():
    from collect import MARKET_ETF, us_universe
    first = list(MARKET_ETF)
    # 12/15 석스님 "자산관리사 시세 빠르게" — 자산관리사 트리거 대상·보유·추천 포트(비공개 장부 wealth/live_syms.json, 미국 것만) 맨 앞
    for lp in (os.path.join(ROOT, 'repos', 'all', 'seoks-ledger@main', 'wealth', 'live_syms.json'),):
        first += [x for x in ((jload(lp, {}) or {}).get('syms') or []) if '.' not in x or x.endswith(('.A', '.B'))]
    first += (jload(os.path.join(HUB, 'core/model/universe.json'), {}) or {}).get('etf', [])
    # 규칙 모델 셋 보유(core/model/target/live·today.json)는 12/8 모델 셋 폐지로 뺌 — ETF 묶음(universe.json)과 TOP100만
    first += [x['t'] for x in (jload(os.path.join(HUB, 'chart/data/index.json'), {}) or {}).get('list', []) if x.get('top')]
    allu = us_universe(HUB)
    out, seen = [], set()
    for s in first + allu:
        s = (s or '').strip().upper().replace('/', '.')
        if s and not s.startswith('^') and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def tsym(s):
    return s.replace('-', '.')


# ── 아주 작은 웹소켓 손잡이(RFC 6455, 클라이언트 쪽 마스킹) ──
class WS:
    def __init__(self, url, headers, timeout=15):
        p = urllib.parse.urlparse(url)
        host, port = p.hostname, p.port or (443 if p.scheme == 'wss' else 80)
        path = (p.path or '/') + ('?' + p.query if p.query else '')
        raw = socket.create_connection((host, port), timeout=timeout)
        self.s = ssl.create_default_context().wrap_socket(raw, server_hostname=host) if p.scheme == 'wss' else raw
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f'GET {path} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
               f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\nUser-Agent: {UA}\r\n'
               + ''.join(f'{k}: {v}\r\n' for k, v in headers.items()) + '\r\n')
        self.s.sendall(req.encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            c = self.s.recv(4096)
            if not c:
                raise ConnectionError('손잡기 중 끊김')
            buf += c
            if len(buf) > 65536:
                raise ConnectionError('손잡기 응답이 너무 김')
        head, _, self.rest = buf.partition(b'\r\n\r\n')
        self.status = head.split(b'\r\n', 1)[0].decode('latin-1')
        if ' 101 ' not in self.status:
            body = self.rest[:300].decode('utf-8', 'replace')
            self.s.close()
            raise PermissionError(f'{self.status} {body}'.strip())
        self.s.settimeout(1.0)

    def _recv(self, n):
        while len(self.rest) < n:
            c = self.s.recv(65536)
            if not c:
                raise ConnectionError('서버가 연결을 닫음')
            self.rest += c
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def send(self, data, op=1):
        b = data.encode() if isinstance(data, str) else data
        mask = os.urandom(4)
        n = len(b)
        hdr = bytes([0x80 | op]) + (bytes([0x80 | n]) if n < 126 else
                                    bytes([0x80 | 126]) + struct.pack('>H', n) if n < 65536 else
                                    bytes([0x80 | 127]) + struct.pack('>Q', n))
        self.s.sendall(hdr + mask + bytes(x ^ mask[i % 4] for i, x in enumerate(b)))

    def recv(self):
        """프레임 하나(조각은 이어 붙임). 1초 안에 없으면 None. (op, 내용)."""
        try:
            if not self.rest:
                self.rest += self.s.recv(65536)
                if not self.rest:
                    raise ConnectionError('서버가 연결을 닫음')
        except socket.timeout:
            return None
        self.s.settimeout(15)
        try:
            msg, op0 = b'', None
            while True:
                h = self._recv(2)
                fin, op, ln = h[0] & 0x80, h[0] & 0x0F, h[1] & 0x7F
                if ln == 126:
                    ln = struct.unpack('>H', self._recv(2))[0]
                elif ln == 127:
                    ln = struct.unpack('>Q', self._recv(8))[0]
                mk = self._recv(4) if h[1] & 0x80 else None
                pl = self._recv(ln)
                if mk:
                    pl = bytes(x ^ mk[i % 4] for i, x in enumerate(pl))
                if op >= 8:          # 제어 프레임은 조각 사이에도 올 수 있음
                    if op == 9:
                        self.send(pl, 10)
                        continue
                    return op, pl
                op0 = op0 if op0 is not None else op
                msg += pl
                if fin:
                    return op0, msg
        finally:
            self.s.settimeout(1.0)

    def close(self):
        try:
            self.send(b'', 8)
        except OSError:
            pass
        try:
            self.s.close()
        except OSError:
            pass


# ── 프로토콜(공식 문서대로 — snap/toss/docs/) ──
def sub_message(syms):
    """구독 선언 — JSON 배열 하나가 곧 구독 전체(full-replace). 문서: asyncapi realtime-trade."""
    return json.dumps([{'type': 'trade:us', 'codes': [tsym(x) for x in syms]}], separators=(',', ':'))


def parse(text):
    """받은 글 → (종류, 값). 종류: message(토스 기호, 가격, 시각) · subscriptions(ack) · error(코드, 글) · pong · other."""
    try:
        j = json.loads(text)
    except ValueError:
        return 'other', text[:200]
    if not isinstance(j, dict):
        return 'other', text[:200]
    ty = j.get('type')
    if ty == 'message':
        topic, d = str(j.get('topic') or ''), j.get('data') or {}
        parts = topic.split(':', 2)            # trade:us:AAPL
        if len(parts) == 3 and parts[0] == 'trade':
            try:
                px = float(d.get('price'))
            except (TypeError, ValueError):
                return 'other', text[:200]
            if px > 0:
                return 'message', (parts[2], px, d.get('timestamp'))
        return 'other', text[:200]
    if ty == 'subscriptions':
        return 'subscriptions', {'subscribed': j.get('subscribed') or [], 'rejected': j.get('rejected') or []}
    if ty == 'error':
        e = j.get('error') or {}
        return 'error', ((e.get('code') if isinstance(e, dict) else str(e)) or '', (e.get('message') if isinstance(e, dict) else '') or '')
    if ty == 'pong':
        return 'pong', None
    return 'other', text[:200]


def regular_session(ts_iso):
    """체결 시각이 그날 미국 정규장(개장~마감 1분 뒤) 안인가 — 프리·애프터 체결은 장중 값에 넣지 않는다."""
    try:
        t = dt.datetime.fromisoformat(ts_iso).astimezone(NY)
    except (TypeError, ValueError):
        return True
    cal = (jload(os.path.join(HUB, 'core', 'calendar.json'), {}) or {}).get('us', {})
    d = t.date().isoformat()
    hm = lambda x: dt.datetime.combine(t.date(), dt.time(*map(int, x.split(':'))), NY)
    op = hm(cal.get('open', '09:30'))
    cl = hm(cal.get('half_close', '13:00') if d in (cal.get('half_days') or []) else cal.get('close', '16:00')) + dt.timedelta(minutes=1)
    return op <= t <= cl


def to_kst_iso(ts):
    if ts is None:
        return now_kst().isoformat(timespec='seconds')
    try:
        if isinstance(ts, (int, float)) or str(ts).isdigit():
            v = float(ts)
            return dt.datetime.fromtimestamp(v / 1000 if v > 1e11 else v, KST).isoformat(timespec='seconds')
        d = dt.datetime.fromisoformat(str(ts).replace('Z', '+00:00'))
        return (d if d.tzinfo else d.replace(tzinfo=KST)).astimezone(KST).isoformat(timespec='seconds')
    except (ValueError, OSError):
        return now_kst().isoformat(timespec='seconds')


# ── 데몬 ──
class Stream:
    def __init__(self, live_dir, state_dir):
        self.live_dir, self.state_dir = live_dir, state_dir
        self.q, self.st = {}, {'source': 'toss-ws', 'connected': False, 'subs': 0, 'last_msg': None, 'msgs': 0,
                               'reconnects': 0, 'last_err': None, 'started': now_kst().isoformat(timespec='seconds')}
        self.back = {}

    def write(self):
        n = now_kst().isoformat(timespec='seconds')
        if self.q:
            atomic(os.path.join(self.live_dir, 'quotes.json'), {'at': n, 'source': 'toss-ws', 'q': self.q})
        self.st['at'] = n
        self.st['n_quotes'] = len(self.q)
        atomic(os.path.join(self.live_dir, 'status.json'), self.st)

    def shadow(self):
        """REST 장중 값(30분 판)과 같은 종목 차이 — 요약 한 줄."""
        rest = jload(os.path.join(ROOT, 'share', 'toss', 'latest', 'us_live.json'), {}) or {}
        px = ((rest.get('data') or {}).get('prices') or {})
        diffs = []
        for s, v in px.items():
            w = self.q.get(s)
            try:
                a, b = float(w['p']), float(v['p'])
            except (TypeError, ValueError, KeyError):
                continue
            if b > 0:
                diffs.append(abs(a / b - 1) * 100)
        if not diffs:
            return
        diffs.sort()
        row = {'at': now_kst().isoformat(timespec='seconds'), 'rest_at': rest.get('asof_kst'), 'n': len(diffs),
               'within_0_3': round(sum(d <= 0.3 for d in diffs) / len(diffs), 4), 'p50': round(diffs[len(diffs) // 2], 4),
               'p95': round(diffs[int(len(diffs) * 0.95) - 1 if len(diffs) > 1 else 0], 4), 'ws_quotes': len(self.q)}
        os.makedirs(self.state_dir, exist_ok=True)
        with open(os.path.join(self.state_dir, 'shadow_ws.jsonl'), 'a', encoding='utf-8') as f:
            f.write(json.dumps(row, ensure_ascii=False) + '\n')

    def session(self, until=None):
        from toss import Toss
        t = Toss(self.state_dir)
        tok = t._read_tok() or t._issue()
        pool = symbols()
        syms = pool[:PROTO['max_symbols']]
        self.back = {tsym(x): x for x in pool}
        try:
            ws = WS(PROTO['url'], {'Authorization': 'Bearer ' + tok})
        except PermissionError as e:
            if ' 401 ' in str(e):          # 토큰이 바뀌었거나 만료 — 그 토큰만 버리고 한 번 새로
                tok = t._issue(bad=tok)
                ws = WS(PROTO['url'], {'Authorization': 'Bearer ' + tok})
            else:
                raise
        self.st.update({'connected': True, 'connected_at': now_kst().isoformat(timespec='seconds'), 'subs': len(syms), 'last_err': None,
                        'last_rx_ts': time.time()})
        try:
            ws.send(sub_message(syms))
            self.st['declared'] = len(syms)
            last_w = last_ping = last_sh = last_tok = time.time()
            while True:
                if until and time.time() > until:
                    return
                if not until and not market_open():
                    return
                sd_notify('WATCHDOG=1')
                n = time.time()
                if n - self.st.get('last_rx_ts', n) > 180:
                    raise ConnectionError('3분 동안 받은 프레임 없음 — 다시 연결')
                if n - last_tok >= 60:          # 토큰이 곧 끝나거나(5분 전) 다른 작업이 새로 받았으면 미리 다시 연결
                    last_tok = n
                    if code_changed():
                        return
                    cur = t._read_tok()
                    if cur != tok:
                        raise ConnectionError('토큰 바뀜·만료 임박 — 새 토큰으로 다시 연결')
                fr = ws.recv()
                if fr:
                    self.st['last_rx_ts'] = time.time()
                    op, pl = fr
                    if op == 8:
                        raise ConnectionError('서버 닫기 ' + (str(struct.unpack('>H', pl[:2])[0]) if len(pl) >= 2 else ''))
                    if op == 1:
                        kind, v = parse(pl.decode('utf-8', 'replace'))
                        if kind == 'message':
                            sym, px, ts = v
                            iso = to_kst_iso(ts)
                            if regular_session(iso):
                                self.q[self.back.get(sym, sym)] = {'p': px, 't': iso}
                            self.st['msgs'] += 1
                            self.st['last_msg'] = now_kst().isoformat(timespec='seconds')
                        elif kind == 'subscriptions':
                            self.st['subs'] = len(v['subscribed'])
                            rej = [r.get('target') for r in v['rejected'] if isinstance(r, dict)]
                            self.st['rejected'] = rej[:20]
                            if rej and not self.st.get('_refilled'):   # 거부된 종목을 빼고 다음 순위로 한 번 채워 다시 선언
                                bad = {str(x).split(':')[-1] for x in rej}
                                keep = [x for x in syms if tsym(x) not in bad]
                                syms = keep + [x for x in pool if x not in syms and tsym(x) not in bad][:PROTO['max_symbols'] - len(keep)]
                                self.st['_refilled'] = True
                                time.sleep(1)
                                ws.send(sub_message(syms))
                                self.st['declared'] = len(syms)
                        elif kind == 'error':
                            code, msg = v
                            self.st['last_err'] = f'오류 프레임 {code} {msg}'[:200]
                            if code == 'auth-revoked':
                                tok = t._issue(bad=tok)
                                raise ConnectionError('auth-revoked — 새 토큰으로 다시 연결')
                            if code == 'too-many-topics':
                                PROTO['max_symbols'] = max(10, PROTO['max_symbols'] - 10)
                                raise ConnectionError(f"too-many-topics — {PROTO['max_symbols']}개로 줄여 다시")
                            if code == 'rate-limit-exceeded':
                                time.sleep(1.2)
                                ws.send(sub_message(syms))
                            else:                  # server-shutdown 등 — 다시 연결
                                raise ConnectionError(f'오류 프레임 {code}')
                        elif kind == 'other' and len(self.st.setdefault('odd_frames', [])) < 5:
                            self.st['odd_frames'].append(str(v)[:200])
                if n - last_ping >= PROTO['ping_sec']:
                    ws.send('PING')
                    last_ping = n
                if n - last_w >= WRITE_SEC:
                    self.write()
                    last_w = n
                if n - last_sh >= 60:
                    try:
                        self.shadow()
                    except Exception:  # noqa — 그림자는 기록만
                        pass
                    last_sh = n
        finally:
            ws.close()          # 다시 연결하기 전에 쓰던 연결을 먼저 닫는다(문서 — 안 닫으면 새 연결이 밀어냄)
            self.st['connected'] = False
            self.st.pop('_refilled', None)
            self.write()

    def run(self):
        from sweep import Lag, Sweep
        Lag(HUB, self.live_dir).start()                              # 화면이 받는 값의 지연을 스스로 잼
        Sweep(HUB, ROOT, self.live_dir, self.state_dir).start()     # 100종목 밖과 국내까지(core/toss/sweep.py)
        wait = 5
        sd_notify('READY=1')
        while True:
            sd_notify('WATCHDOG=1')
            if code_changed():
                self.st['sleeping'] = '코드 바뀜 — 다시 켜짐'
                self.write()
                return
            if not market_open():
                if self.st.get('connected') is not False or self.st.get('sleeping') is None:
                    self.st.update({'connected': False, 'sleeping': '장 밖'})
                    self.write()
                for _ in range(6):          # 60초 쉬되 워치독은 10초마다
                    time.sleep(10)
                    sd_notify('WATCHDOG=1')
                wait = 5
                continue
            self.st['sleeping'] = None
            try:
                self.session()
                wait = 5
            except BaseException as e:  # noqa — 무엇이든 기록하고 다시(KeyboardInterrupt·SystemExit는 끝)
                if isinstance(e, (KeyboardInterrupt, SystemExit)):
                    raise
                self.st['reconnects'] += 1
                self.st['last_err'] = (type(e).__name__ + ' ' + str(e))[:200]
                self.write()
                end = time.time() + wait + random.random() * 2
                while time.time() < end:
                    time.sleep(min(10, max(0.1, end - time.time())))
                    sd_notify('WATCHDOG=1')
                wait = min(300, wait * 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--once', type=int, default=0, help='시험: 장 창과 상관없이 N초만')
    ap.add_argument('--live', default=os.path.join(ROOT, 'share', 'toss', 'live'))
    ap.add_argument('--state', default=os.path.join(ROOT, 'state', 'toss'))
    a = ap.parse_args()
    load_secrets()
    s = Stream(a.live, a.state)
    if a.once:
        try:
            s.session(until=time.time() + a.once)
        except BaseException as e:  # noqa
            s.st['last_err'] = (type(e).__name__ + ' ' + str(e))[:200]
            s.write()
        print(json.dumps({k: v for k, v in s.st.items()}, ensure_ascii=False)[:1500])
        return
    s.run()


if __name__ == '__main__':
    main()
