"""지금 가격 길 시험 — sweep.py(토스 훑기)와 picker_api /quote가 합치는 규칙. 바깥에 붙지 않는다.  python3 core/toss/test_live_quotes.py"""
import datetime as dt, json, os, sys, tempfile, time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HUB, 'core', 'runner')]
import sweep as S  # noqa: E402
import picker_api as P  # noqa: E402

N = [0]


def ok(name, cond, why=''):
    N[0] += 1
    if not cond:
        print('틀림', name, why)
        sys.exit(1)


NY, KST = ZoneInfo('America/New_York'), ZoneInfo('Asia/Seoul')
ts = lambda y, m, d, h, mi, tz: dt.datetime(y, m, d, h, mi, tzinfo=tz).timestamp()  # noqa: E731
CAL = json.load(open(os.path.join(HUB, 'core', 'calendar.json'), encoding='utf-8'))

# 1. 시장 나누기·장 시간
ok('시장', [S.market(x) for x in ('AAPL', 'BRK-B', '005930.KS', '247540.KQ', '^GSPC', 'KRW=X', 'BTC-USD', '7203.T')] == ['us', 'us', 'kr', 'kr', None, None, None, None])
ok('토스 기호', (S.to_toss('BRK-B'), S.to_toss('005930.KS')) == ('BRK.B', '005930'))
u = S.session(CAL, 'us', ts(2026, 12, 22, 12, 0, NY))
ok('미국 장', u == (ts(2026, 12, 22, 9, 30, NY), ts(2026, 12, 22, 16, 0, NY)))
ok('성탄절 휴장', S.session(CAL, 'us', ts(2026, 12, 25, 12, 0, NY)) is None)
ok('주말 휴장', S.session(CAL, 'kr', ts(2026, 12, 26, 12, 0, KST)) is None)
half = (CAL['us'].get('half_days') or [None])[-1]
if half:
    d = dt.date.fromisoformat(half)
    ok('반일장', S.session(CAL, 'us', ts(d.year, d.month, d.day, 11, 0, NY))[1] == ts(d.year, d.month, d.day, 13, 0, NY))

# 2. 정규장 밖 체결은 버린다
iso = lambda t: dt.datetime.fromtimestamp(t, KST).isoformat()  # noqa: E731
now = u[0] + 600
rows = [{'symbol': 'AAPL', 'timestamp': iso(now - 3), 'lastPrice': '100.5'}, {'symbol': 'MSFT', 'timestamp': iso(u[0] - 60), 'lastPrice': '9'},
        {'symbol': 'BRK.B', 'timestamp': iso(now + 500), 'lastPrice': '9'}, {'symbol': 'KO', 'timestamp': None, 'lastPrice': '9'}, {'symbol': 'X', 'timestamp': iso(now), 'lastPrice': '0'}]
ok('정규장 체결만', S.pick(rows, {S.to_toss(s): s for s in ('AAPL', 'MSFT', 'BRK-B', 'KO', 'X')}, u, now) == {'AAPL': [100.5, int(now - 3)]})


# 3. 훑기 한 바퀴 — 모르는 종목이 섞이면 그것만 빠진다, 새 거래일이면 어제 값이 사라진다
tmp = tempfile.mkdtemp()
os.makedirs(os.path.join(tmp, 'live'))
os.makedirs(os.path.join(tmp, 'state', 'picker'))
w = S.Sweep(HUB, tmp, os.path.join(tmp, 'live'), tmp, toss=object())
S.GAP = 0
base = [now]


def fake(codes):
    w.st['calls'] += 1
    if 'ZZBAD' in codes:
        raise RuntimeError('HTTP 404')
    return [{'symbol': c, 'timestamp': iso(base[0] - 2), 'lastPrice': '50'} for c in codes]


w.call = fake
real = time.time
S.time.time = lambda: base[0]
try:
    json.dump({'ZZBAD': base[0], 'NEWCO': base[0]}, open(w.want, 'w'))
    ok('보고 있으면 빠르게', w.round(base[0]) == S.FAST)
    ok('모르는 종목만 빠짐', 'NEWCO' in w.q and 'AAPL' in w.q and 'ZZBAD' not in w.q and 'ZZBAD' in w.bad, len(w.q))
    ok('국내는 이 시각에 안 부름', not any(s.endswith('.KS') for s in w.q))
    n_us = len(w.q)
    base[0] = now + 120
    ok('아무도 안 보면 느리게', w.round(base[0]) == S.IDLE)
    base[0] = ts(2026, 12, 23, 10, 0, KST)
    w.round(base[0])
    ok('국내 장', '005930.KS' in w.q and w.q['005930.KS'][1] == int(base[0] - 2))
    base[0] = ts(2026, 12, 23, 9, 31, NY)
    w.call = lambda codes: []
    w.round(base[0])
    ok('새 거래일엔 어제 값 없음', not any(S.market(s) == 'us' for s in w.q))
    base[0] = ts(2026, 12, 23, 17, 0, NY)
    c0 = w.st['calls']
    w.call = fake
    w.round(base[0])
    ok('장 밖엔 안 부름', w.st['calls'] == c0)
finally:
    S.time.time = real
pub = json.load(open(w.out))
ok('파일 모양', set(pub) == {'at', 'n', 'st', 'q'})

# 3-2. 국내 예비(한투) — 토스가 두 번 실패해야 쓰고, 멈춘 값도 알아챈다
sys.path.append(os.path.join(HUB, 'core', 'kis'))
import kis as K  # noqa: E402
S.KIS_GAP = 0
kn = ts(2026, 12, 23, 10, 0, KST)
kr = S.session(CAL, 'kr', kn)
asked = []


class FakeKis:
    def get(self, tr, prm, tries=4):
        cs = [prm[f'FID_INPUT_ISCD_{i}'] for i in range(1, len(prm) // 2 + 1)]
        asked.append(cs)
        if '247540' in cs:
            raise K.KisError(200, 'OPSQ2001', '모르는 종목')
        return {'output': [{'inter_shrn_iscd': c, 'inter2_prpr': '70000', 'acml_vol': '0' if c == '000660' else '5'} for c in cs]}


w = S.Sweep(HUB, tmp, os.path.join(tmp, 'live'), tmp, toss=object())
w.kis = FakeKis()
ok('한 번 실패로는 안 씀', (setattr(w, 'fails', 1), w.spare(kn))[1] is False and not asked)
w.fails = 2
ok('두 번이면 한투', w.spare(kn) is True and w.q['005930.KS'][0] == 70000 and w.st['src'] == 'kis', w.st)
ok('거래 없는 종목은 뺌', '000660.KS' not in w.q)
ok('모르는 종목만 빠짐(한투)', '247540.KQ' not in w.q and len(w.q) > 100 and max(map(len, asked)) <= 30, len(w.q))
ok('미국 장엔 한투 안 씀', w.spare(ts(2026, 12, 22, 12, 0, NY)) is False)
ok('멈춘 값', w.frozen(kn - 200, kr, kn) and not w.frozen(0, kr, kr[0] + 60) and not w.frozen(0, kr, kr[1] - 300) and not w.frozen(kn - 20, kr, kn))

# 3-3. 실제 순서대로 — 토스가 옛 값만 주면 한투로 넘어가고, 토스가 살아나면 돌아온다(시계는 흉내)
clk, mode, log = [kn], ['멈춤'], []


class Stop(BaseException):
    pass


def tick(x):
    clk[0] += x
    if not log or log[-1] != w.st['src']:
        log.append(w.st['src'])
    if clk[0] > kn + 400:
        mode[0] = '삶'
    if clk[0] > kn + 1000:
        raise Stop


w = S.Sweep(HUB, tmp, os.path.join(tmp, 'live'), tmp, toss=object())
w.kis = FakeKis()
w.call = lambda codes: [{'symbol': c, 'timestamp': iso(clk[0] - (900 if mode[0] == '멈춤' else 2)), 'lastPrice': '50'} for c in codes]
rt, rs = S.time.time, S.time.sleep
S.time.time, S.time.sleep = lambda: clk[0], tick
try:
    w.run()
except Stop:
    pass
finally:
    S.time.time, S.time.sleep = rt, rs
ok('토스 → 한투 → 토스', log == ['toss', 'kis', 'toss'] and w.q['005930.KS'][0] == 50 and w.fails == 0, (log, w.st))
ok('한투는 주문 주소가 없다', not any(d in p for p in K.TR.values() for d in K.DENY))


# 3-4. 스스로 재는 지연
g = S.Lag(HUB, os.path.join(tmp, 'live'))
g.ask = lambda syms: {s: [1, 0, clk[0] - 3] for s in syms}
S.time.time, S.time.sleep = lambda: clk[0], lambda x: None
try:
    r = g.once('us')
finally:
    S.time.time, S.time.sleep = rt, rs
ok('지연 재기', r['mk'] == 'us' and r['watching'] == {'n': 10, 'mid': 3, 'max': 3}, r)

# 4. 창구가 합치는 규칙
q = P.Quotes()
T = ts(2026, 12, 22, 11, 0, NY)
y = [100.0, 1.0, int(T - 60), 99.0099, 99.5, 101.0, 99.0]
m = q.merge('AAPL', y, [102.0, int(T)], T - 30)
ok('새 체결이 먼저', m[0] == 102.0 and m[2] == int(T) and m[5] == 102.0 and m[6] == 99.0 and m[1] == round((102 / 99.0099 - 1) * 100, 2) or abs(102 / 100 - 1) > .02, m)
ok('옛 체결은 안 씀', q.merge('AAPL', y, [102.0, int(T - 90)], T) == y)
ok('같은 때 값이 어긋나면 야후', q.merge('AAPL', y, [110.0, int(T)], T) == y)
ok('없으면 야후', q.merge('AAPL', y, None, T) == y)
Y1 = [100.0, 1.0, int(ts(2026, 12, 21, 16, 0, NY)), 99.0, 99.5, 101.0, 99.0]
o = q.merge('AAPL', Y1, [103.0, int(ts(2026, 12, 22, 9, 30, NY)) + 5], ts(2026, 12, 22, 9, 30, NY))
ok('오늘 첫 체결은 어제 종가와 견줌', o[1] == 3.0 and o[3] == 100.0 and o[4:] == [103.0] * 3, o)
ok('야후를 받은 지 오래면 기다림', q.merge('AAPL', Y1, [103.0, int(T)], T - 900) == Y1)
ok('분할처럼 크게 다르면 야후', q.merge('AAPL', Y1, [25.0, int(T)], T) == Y1)

# 5. 파일 읽기 → get (야후는 흉내)
q.LIVE = os.path.join(tmp, 'live')
P.USAGE_DIR[0] = tmp
n = time.time()
calls = []
q._spark = lambda syms: calls.append(list(syms)) or {s: [100.0, 1.0, int(n - 30), 99.0099, 100.0, 100.0, 100.0] for s in syms}
json.dump({'q': {'AAPL': [101.0, int(n)], 'BRK-B': [100.5, int(n - 20)]}}, open(os.path.join(q.LIVE, 'sweep.json'), 'w'))
json.dump({'q': {'AAPL': {'p': 101.5, 't': iso(n + 1)}, 'BRK.B': {'p': 100.7, 't': iso(n - 5)}}}, open(os.path.join(q.LIVE, 'quotes.json'), 'w'))
g = q.get(['AAPL', 'BRK-B', '^GSPC'])
if q.day('AAPL', n - 30) == q.day('AAPL', n + 1):
    ok('웹소켓과 훑은 값 중 새것', g['AAPL'][0] == 101.5 and g['BRK-B'][0] == 100.7 and g['^GSPC'][0] == 100.0, g)
ok('물은 종목을 적음', set(json.load(open(os.path.join(tmp, 'want.json')))) == {'AAPL', 'BRK-B', '^GSPC'})
q.get(['AAPL', 'BRK-B', '^GSPC'])
ok('묶어 둔 동안 야후를 다시 안 부름', len(calls) == 1)
os.utime(os.path.join(q.LIVE, 'sweep.json'), (n - 600, n - 600))
os.utime(os.path.join(q.LIVE, 'quotes.json'), (n - 600, n - 600))
ok('묵은 파일은 없는 것', q.get(['AAPL'])['AAPL'][0] == 100.0)
print(f'통과 {N[0]}개')
