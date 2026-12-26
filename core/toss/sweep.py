"""토스 현재가 훑기 — 웹소켓 100종목 밖까지 몇 초로 맞춘다(2026-12-23 석스님 "최대한 땡겨.. 모든 금융앱 동일").

stream.py 데몬 안의 스레드 하나로 돈다(서비스를 새로 설치하지 않게). 현재가 조회는 한 번에 200종목이라
미국 약 1,000종목이 다섯 번, 국내 약 650종목이 네 번이면 끝난다. 토큰 0, 무료, 조회만.

- 정규장에만: 미국 09:30~16:00(현지), 국내 09:00~15:30. 정규장 밖 체결(프리·애프터·야간 거래소)은 넣지 않는다.
- 화면이 보고 있으면(창구 picker_api가 want.json에 적음) 4초마다, 아무도 안 보면 30초마다.
- 쓰는 곳: $RUNNER_ROOT/share/toss/live/sweep.json = {"at": 초, "q": {야후 기호: [가격, 마지막 체결 시각(초)]}}
- 이 값은 화면 표시용이다. 매수·매도 판단, 트리거, 점수는 확정 종가로 하고 이 파일을 읽지 않는다.
- 국내 예비: 토스가 두 번 잇따라 실패하거나 값이 2분 넘게 멈추면 그동안 한투(core/kis, 한 번에 30종목)로 받는다(12/23 석스님 "지금 한투 api도 돌텐데").
  토스는 쉬는 간격을 늘려 가며 계속 두드리고, 돌아오면 바로 토스로 간다. 미국은 야후가 예비(picker_api).
- 호출 한도(초당 15회)는 다른 수집기와 함께 쓰므로 초당 4회를 넘기지 않고, 429면 쉬었다 간다.
"""
import datetime as dt, http.client, json, os, ssl, threading, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

KST, NY = ZoneInfo('Asia/Seoul'), ZoneInfo('America/New_York')
BATCH, FAST, IDLE, GAP = 200, 4, 30, 0.25
KIS_BATCH, KIS_GAP, KIS_WAIT = 30, 0.2, 10     # 한투 예비: 묶음·호출 사이·한 바퀴 사이(초)
WANT_SEC = 90                     # 이 안에 화면이 물은 종목이 있으면 '보고 있음'


def jload(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def market(sym):
    """야후 기호 → us·kr·None(지수·환율·선물·코인·다른 나라는 토스에 없음)."""
    if sym.endswith(('.KS', '.KQ')):
        return 'kr'
    if not sym or sym[0] == '^' or '=' in sym or '.' in sym or sym.endswith('-USD'):
        return None
    return 'us'


def to_toss(sym):
    return sym[:-3] if market(sym) == 'kr' else sym.replace('-', '.')


def session(cal, mk, now):
    """그 시장 오늘 정규장 (여는 초, 닫는 초). 쉬는 날이면 None."""
    c, tz = (cal or {}).get(mk) or {}, NY if mk == 'us' else KST
    n = dt.datetime.fromtimestamp(now, tz)
    d = n.date().isoformat()
    if n.weekday() >= 5 or d in (c.get('closed') or {}):
        return None
    at = lambda s: dt.datetime.combine(n.date(), dt.time(*map(int, s.split(':'))), tz).timestamp()  # noqa: E731
    half = d in (c.get('half_days') or [])
    if mk == 'us':
        return at(c.get('open', '09:30')), at(c.get('half_close', '13:00') if half else c.get('close', '16:00'))
    return at(c.get('open', '09:00')), at(c.get('close', '15:30'))


def universe(hub, root):
    """화면에 나올 수 있는 종목 전부(야후 기호). 자산관리사 목록은 서버 안의 비공개 장부에서만 읽고 어디에도 찍지 않는다."""
    out = {}
    add = lambda s: out.setdefault(str(s or '').strip().upper().replace('/', '-'), 1)  # noqa: E731
    for x in (jload(os.path.join(root, 'repos', 'all', 'seoks-ledger@main', 'wealth', 'live_syms.json'), {}) or {}).get('syms') or []:
        add(x)
    for x in (jload(os.path.join(hub, 'chart/db/universe.json'), {}) or {}).get('list') or []:
        add(x.get('t'))
    for x in (jload(os.path.join(hub, 'stock/data/universe.json'), {}) or {}).get('items') or []:
        add(x.get('y'))
    return [s for s in out if market(s)]


def pick(rows, back, ses, now):
    """응답 → {야후 기호: [가격, 체결 초]}. 오늘 정규장 안의 체결만(마감 동시호가 1분 여유)."""
    out = {}
    for r in rows or []:
        try:
            p, t = float(r['lastPrice']), dt.datetime.fromisoformat(str(r['timestamp']).replace('Z', '+00:00')).timestamp()
        except (KeyError, TypeError, ValueError):
            continue
        s = back.get(r.get('symbol'))
        if s and p > 0 and ses[0] <= t <= min(ses[1] + 60, now + 5):
            out[s] = [p, int(t)]
    return out


def kis_rows(rows, back, now):
    """한투 여러 종목 현재가 → {야후 기호: [가격, 초]}. 체결 시각이 없어 물어본 시각을 쓴다. 오늘 거래가 없는 종목은 뺀다."""
    out = {}
    for r in rows or []:
        try:
            p, v = float(r['inter2_prpr']), float(r['acml_vol'])
        except (KeyError, TypeError, ValueError):
            continue
        s = back.get(str(r.get('inter_shrn_iscd') or '').strip())
        if s and p > 0 and v > 0:
            out[s] = [p, int(now)]
    return out


class Lag(threading.Thread):
    """화면이 받는 값이 몇 초 전 체결인지 장중 5분마다 스스로 잰다(live/lag.jsonl, 최근 200줄).
    서버 실행기 줄이 밀려도 빠지지 않게 데몬 안에서 잰다(12/25 미국 장 재기가 줄에서 밀려 빠짐). 큰 종목만 묻는다."""
    BIG = {'us': ['NVDA', 'AAPL', 'MSFT', 'AMZN', 'TSLA', 'SPY', 'QQQ', 'BRK-B', 'LLY', 'KO'],
           'kr': ['005930.KS', '000660.KS', '069500.KS', '005380.KS', '035420.KS']}
    EVERY, KEEP = 300, 200

    def __init__(self, hub, live_dir):
        super().__init__(daemon=True, name='lag')
        self.hub, self.out = hub, os.path.join(live_dir, 'lag.jsonl')

    @staticmethod
    def ask(syms):
        with urllib.request.urlopen('http://127.0.0.1:8795/quote?t=' + ','.join(syms), timeout=10) as r:
            return json.load(r)['q']

    def once(self, mk):
        """첫 답(아무도 안 보다 연 때)과 10초 뒤 답(보고 있을 때)의 가운데·가장 늦은 초."""
        row = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'mk': mk}
        for k in ('first', 'watching'):
            if k == 'watching':
                time.sleep(10)
            q = self.ask(self.BIG[mk])
            a = sorted(round(time.time() - v[2], 1) for v in q.values() if v and v[2])
            row[k] = {'n': len(a), 'mid': a[len(a) // 2], 'max': a[-1]} if a else {'n': 0}
        return row

    def run(self):
        while True:
            try:
                now, cal = time.time(), jload(os.path.join(self.hub, 'core', 'calendar.json'), {})
                for mk in ('us', 'kr'):
                    ses = session(cal, mk, now)
                    if ses and ses[0] + 120 <= now <= ses[1] - 30:
                        try:
                            row = self.once(mk)
                        except Exception as e:  # noqa
                            row = {'at': dt.datetime.now(KST).isoformat(timespec='seconds'), 'mk': mk, 'err': f'{type(e).__name__} {e}'[:120]}
                        try:
                            with open(self.out, encoding='utf-8') as f:
                                old = f.read().splitlines()[1 - self.KEEP:]
                        except OSError:
                            old = []
                        with open(self.out + '.tmp', 'w', encoding='utf-8') as f:
                            f.write('\n'.join(old + [json.dumps(row, ensure_ascii=False)]) + '\n')
                        os.replace(self.out + '.tmp', self.out)
            except Exception:  # noqa — 재기가 안 돼도 시세는 그대로
                pass
            time.sleep(self.EVERY)


class Limited(Exception):
    pass


class Sweep(threading.Thread):
    def __init__(self, hub, root, live_dir, state_dir, toss=None):
        super().__init__(daemon=True, name='sweep')
        self.hub, self.root, self.out = hub, root, os.path.join(live_dir, 'sweep.json')
        self.want = os.path.join(root, 'state', 'picker', 'want.json')
        self.state_dir, self.toss, self.conn, self.tok = state_dir, toss, None, None
        self.q, self.day, self.uni, self.bad = {}, {}, ([], 0), {}
        self.kis, self.fails = None, 0       # 한투 손잡이(필요할 때 만듦, 키가 없으면 False)·토스 잇단 실패
        self.st = {'rounds': 0, 'calls': 0, 'limited': 0, 'last_err': None, 'kis': 0, 'kis_err': None, 'src': 'toss'}

    # ── 부르기(연결 하나를 이어 쓴다) ──
    def call(self, codes):
        for n in range(2):
            if self.tok is None:
                self.tok = self.toss._read_tok() or self.toss._issue()
            if self.conn is None:
                self.conn = http.client.HTTPSConnection('openapi.tossinvest.com', timeout=10, context=ssl.create_default_context())
            try:
                self.conn.request('GET', '/api/v1/prices?symbols=' + urllib.parse.quote(','.join(codes), safe=',.-'),
                                  headers={'Authorization': 'Bearer ' + self.tok, 'User-Agent': 'seoks-toss/1.0', 'Accept': 'application/json'})
                r = self.conn.getresponse()
                body = r.read()
            except (OSError, http.client.HTTPException):
                self.close()
                if n:
                    raise
                continue
            self.st['calls'] += 1
            if r.status == 200:
                return json.loads(body).get('result') or []
            if r.status == 401 and not n:
                self.tok = self.toss._issue(bad=self.tok)
                continue
            if r.status == 429:
                raise Limited(r.getheader('Retry-After') or '2')
            raise RuntimeError(f'HTTP {r.status}')
        raise RuntimeError('다시 해도 안 됨')

    def close(self):
        try:
            self.conn and self.conn.close()
        finally:
            self.conn = None

    # ── 한 바퀴 ──
    def symbols(self, mk, now):
        if now - self.uni[1] > 600:
            self.uni = (universe(self.hub, self.root), now)
        w = jload(self.want, {}) or {}
        seen = [s for s, t in w.items() if isinstance(t, (int, float)) and now - t < WANT_SEC and market(s) == mk]
        rest = [s for s in self.uni[0] if market(s) == mk]
        all_ = [s for s in dict.fromkeys(seen + rest) if now - self.bad.get(s, 0) > 3600]
        return all_, bool(seen)

    def ask(self, syms, ses, now):
        """묶음 하나. 모르는 종목이 섞여 통째로 거절되면 반으로 나눠 그 종목만 한 시간 뺀다."""
        back = {to_toss(s): s for s in syms}
        try:
            return pick(self.call(list(back)), back, ses, now)
        except RuntimeError as e:
            if 'HTTP 4' not in str(e) or 'HTTP 401' in str(e) or 'HTTP 403' in str(e):
                raise
            if len(syms) == 1:
                self.bad[syms[0]] = now
                return {}
            h = len(syms) // 2
            time.sleep(GAP)
            a = self.ask(syms[:h], ses, now)
            time.sleep(GAP)
            return {**a, **self.ask(syms[h:], ses, now)}

    def kis_ask(self, syms):
        """한투로 국내 한 묶음. 모르는 종목이 섞여 거절되면 나눠서 그 종목만 뺀다."""
        from kis import KisError
        back = {to_toss(s): s for s in syms}
        prm = {}
        for i, c in enumerate(back, 1):
            prm[f'FID_COND_MRKT_DIV_CODE_{i}'], prm[f'FID_INPUT_ISCD_{i}'] = 'J', c
        time.sleep(KIS_GAP)
        try:
            rows = self.kis.get('FHKST11300006', prm, tries=2).get('output')
            return kis_rows(rows if isinstance(rows, list) else [rows], back, time.time())
        except KisError as e:
            if e.status != 200 or e.code in ('EGW00201', 'EGW00123', 'EGW00121'):    # 연결·한도·토큰 문제는 나눠도 같다
                raise
            if len(syms) == 1:
                return {}
            h = len(syms) // 2
            return {**self.kis_ask(syms[:h]), **self.kis_ask(syms[h:])}

    def spare(self, now=None):
        """토스가 쉬는 동안 국내만 한투로 한 바퀴. → 받았으면 True."""
        now = now or time.time()
        ses = session(jload(os.path.join(self.hub, 'core', 'calendar.json'), {}), 'kr', now)
        if self.fails < 2 or self.kis is False or not ses or not ses[0] <= now <= ses[1] + 90:
            return False
        try:
            if self.kis is None:
                from kis import Kis
                self.kis = Kis(os.path.join(self.root, 'state', 'kis'))
            if self.day.get('kr') != ses[0]:
                self.day['kr'] = ses[0]
                self.q = {s: v for s, v in self.q.items() if market(s) != 'kr'}
            syms, _ = self.symbols('kr', now)                  # 화면이 보는 종목이 맨 앞
            for i in range(0, len(syms), KIS_BATCH):
                self.q.update(self.kis_ask(syms[i:i + KIS_BATCH]))
                self.write()
            self.st['kis'] += 1
            self.st['src'], self.st['kis_err'] = 'kis', None
            return True
        except SystemExit:                                     # 키가 없음
            self.kis = False
            self.st['kis_err'] = '한투 키 없음'
        except Exception as e:  # noqa — 예비가 안 되면 야후가 남는다
            self.st['kis_err'] = f'{type(e).__name__} {e}'[:160]
        return False

    @staticmethod
    def frozen(last, ses, now):
        """국내 장이 한창인데 토스가 방금 준 것 가운데 가장 새 체결(last)도 2분 넘게 묵었나."""
        return ses[0] + 300 <= now <= ses[1] - 660 and now - last > 120

    def round(self, now=None):
        """→ 다음까지 쉴 초."""
        now = now or time.time()
        cal, wait = jload(os.path.join(self.hub, 'core', 'calendar.json'), {}), 60
        for mk in ('us', 'kr'):
            ses = session(cal, mk, now)
            if not ses or not ses[0] <= now <= ses[1] + 90:
                continue
            if self.day.get(mk) != ses[0]:               # 새 거래일 — 어제 값은 버린다
                self.day[mk] = ses[0]
                self.q = {s: v for s, v in self.q.items() if market(s) != mk}
            syms, seen = self.symbols(mk, now)
            last = 0
            for i in range(0, len(syms), BATCH):
                got = self.ask(syms[i:i + BATCH], ses, time.time())
                last = max([last] + [v[1] for v in got.values()])
                self.q.update((s, v) for s, v in got.items() if s not in self.q or v[1] >= self.q[s][1])   # 한투로 받은 더 새 값은 둔다
                self.write()
                time.sleep(GAP)
            if mk == 'kr' and self.frozen(last, ses, time.time()):
                raise RuntimeError('토스 국내 값이 멈춤')
            wait = min(wait, FAST if seen else IDLE)
        self.st['rounds'] += 1
        self.st['src'], self.fails = 'toss', 0
        return wait

    def write(self):
        tmp = f'{self.out}.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump({'at': round(time.time(), 1), 'n': len(self.q), 'st': self.st, 'q': self.q}, f, separators=(',', ':'), ensure_ascii=False)
        os.chmod(tmp, 0o644)
        os.replace(tmp, self.out)

    def seen(self):
        """기다리는 동안 누가 화면을 열었나 — 열면 바로 돈다."""
        try:
            return time.time() - os.path.getmtime(self.want) < 5
        except OSError:
            return False

    def run(self):
        slow = 5
        while True:
            try:
                if self.toss is None:
                    from toss import Toss
                    self.toss = Toss(self.state_dir)
                b = time.time()
                wait = max(0.5, self.round() - (time.time() - b))
                slow = 5
            except Limited as e:
                self.st['limited'] += 1
                self.fails += 1
                try:
                    wait = max(2.0, min(30.0, float(str(e))))
                except ValueError:
                    wait = 5
            except BaseException as e:  # noqa — 훑기가 멈춰도 웹소켓은 그대로
                self.st['last_err'] = f'{type(e).__name__} {e}'[:160]
                self.close()
                self.tok = None
                self.fails += 1
                wait, slow = slow, min(300, slow * 2)
            end = time.time() + wait
            while self.fails >= 2 and end - time.time() > 1 and self.spare():
                time.sleep(max(0, min(KIS_WAIT, end - time.time())))
            while time.time() < end:
                time.sleep(min(1, max(0.05, end - time.time())))
                if wait == IDLE and self.seen():
                    break
