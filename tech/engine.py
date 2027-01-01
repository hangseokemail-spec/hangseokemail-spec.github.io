#!/usr/bin/env python3
"""일봉 지표와 화면 자료를 만든다. build --offline은 공동 시세만 읽는다."""
import datetime as dt
import json
import os
import sys
from array import array

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.environ.get('RUNNER_HUB') or os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lines
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
sys.path.insert(0, os.path.join(HUB, 'core', 'pb'))
OUT = os.path.join(HERE, 'data')
KST = dt.timezone(dt.timedelta(hours=9))

SINCE_DAYS = 365 * 6 + 60   # 5년 그림에 200일선까지
BAND = 0.01                 # 1% 안쪽은 선에 걸쳤다고 쓴다
SLOPE = 0.002               # 200일선이 20거래일 동안 0.2% 넘게 움직여야 방향이 바뀐 것으로 본다
YEAR = 252
RENAMED = {'PSTG': 'P'}     # 명단은 옛 티커, 시세는 새 티커(core/data/yf_est.py와 같음)
INDEX = ['SPY', 'QQQ']
NAMES = {'SPY': 'S&P 500', 'QQQ': '나스닥 100', 'BRK-A': '버크셔 해서웨이', 'GOOGL': '알파벳', 'FOX': '폭스', 'NWS': '뉴스코프', 'ANT': '앤트로픽'}

HOLD = '홀딩'


def sma(a, n):
    out, s = [None] * len(a), 0.0
    for i, v in enumerate(a):
        s += v
        if i >= n:
            s -= a[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def ema(a, n):
    """지수이동평균. 첫 값은 앞 n개의 평균. 앞쪽의 None은 건너뛴다."""
    k = next((i for i, v in enumerate(a) if v is not None), len(a))
    out, e = [None] * len(a), None
    for i in range(k + n - 1, len(a)):
        e = sum(a[k:i + 1]) / n if e is None else e + (a[i] - e) * 2 / (n + 1)
        out[i] = e
    return out


def wilder(a, n):
    """와일더 평균(RSI와 ATR이 쓰는 것). a[0]은 비어 있다."""
    out, e = [None] * len(a), None
    for i in range(n, len(a)):
        e = sum(a[1:n + 1]) / n if e is None else (e * (n - 1) + a[i]) / n
        out[i] = e
    return out


def rsi(c, n=14):
    d = [None] + [c[i] - c[i - 1] for i in range(1, len(c))]
    up, dn = wilder([x and max(x, 0) for x in d], n), wilder([x and max(-x, 0) for x in d], n)
    return [None if u is None else 50.0 if u + v == 0 else 100 * u / (u + v) for u, v in zip(up, dn)]


def macd(c):
    m = [None if b is None else a - b for a, b in zip(ema(c, 12), ema(c, 26))]
    return m, ema(m, 9)


def atr(h, l, c, n=14):
    return wilder([None] + [max(h[i], c[i - 1]) - min(l[i], c[i - 1]) for i in range(1, len(c))], n)


def bands(c, n=20, k=2):
    """볼린저밴드의 위쪽 선. 아래쪽은 20일선에서 같은 만큼 내려간 값이라 따로 싣지 않는다."""
    m = sma(c, n)
    return [None if x is None else x + k * (sum((v - x) ** 2 for v in c[i - n + 1:i + 1]) / n) ** .5 for i, x in enumerate(m)]


def extra(b, spy):
    """차트에 켜서 보는 보조지표. 화면은 그리기만 한다. 한 자리 이름은 app.js의 IND와 같다."""
    c, m = b['c'], macd(b['c'])
    sm, last, x = dict(zip(spy['t'], spy['c'])), None, []
    for d, v in zip(b['t'], c):
        last = sm.get(d, last)
        x.append(v / last * 100 if last else None)
    r = lambda a, k: [None if v is None else round(v, k) for v in a]
    return {'m': r(sma(c, 20), 2), 'e': r(sma(c, 150), 2), 'u': r(bands(c), 2), 'r': r(rsi(c), 1), 'q': r(m[0], 3), 'g': r(m[1], 3),
            'x': r(x, 3 if c[-1] > 20 else 4), 'n': [None if v is None else round(v / p * 100, 2) for v, p in zip(atr(b['h'], b['l'], c), c)], 'w': [v and round(v) for v in sma(b['v'], 50)]}


def rolling(a, n, fn):
    out = [None] * len(a)
    for i in range(n - 1, len(a)):
        window = a[i + 1 - n:i + 1]
        if None not in window:
            out[i] = fn(window)
    return out


def stochastic(h, l, c, n=14, smooth=3, signal=3):
    top, bottom = rolling(h, n, max), rolling(l, n, min)
    raw = [None if a is None or a == b else 100 * (p - b) / (a - b)
           for p, a, b in zip(c, top, bottom)]
    k = rolling(raw, smooth, lambda x: sum(x) / smooth)
    return k, rolling(k, signal, lambda x: sum(x) / signal), raw


def directional(h, l, c, n=14):
    # 첫날에는 전날 고저가가 없다. 처음 n일의 n-1개 변동을 더한 뒤 와일더 방식으로 잇는다.
    plus, minus, strength = ([None] * len(c) for _ in range(3))
    up = down = tr = total = 0.
    for i in range(1, len(c)):
        a, b = h[i] - h[i - 1], l[i - 1] - l[i]
        decay = (n - 1) / n if i >= n else 1
        up = up * decay + (a if a > b and a > 0 else 0)
        down = down * decay + (b if b > a and b > 0 else 0)
        tr = tr * decay + max(h[i], c[i - 1]) - min(l[i], c[i - 1])
        if i < n - 1:
            continue
        plus[i], minus[i] = (100 * up / tr, 100 * down / tr) if tr else (0, 0)
        dx = 100 * abs(up - down) / (up + down) if up + down else 0
        total = total + dx if i <= 2 * n - 2 else total * decay + dx
        if i >= 2 * n - 2:
            strength[i] = total / n
    return strength, plus, minus


def parabolic(h, l, step=.02, limit=.2):
    out = [None] * len(h)
    if len(h) < 2:
        return out
    rising = h[1] + l[1] >= h[0] + l[0]
    sar, extreme = (l[0], h[0]) if rising else (h[0], l[0])
    rate = step
    for i in range(1, len(h)):
        sar += rate * (extreme - sar)
        start = max(0, i - 2)
        sar = min(sar, min(l[start:i])) if rising else max(sar, max(h[start:i]))
        if (l[i] < sar if rising else h[i] > sar):
            sar, rising, rate = extreme, not rising, step
            extreme = h[i] if rising else l[i]
        elif (h[i] > extreme if rising else l[i] < extreme):
            extreme = h[i] if rising else l[i]
            rate = min(limit, rate + step)
        out[i] = sar
    return out


def supertrend(h, l, c, n=10, factor=3):
    out = [None] * len(c)
    upper = lower = None
    rising = False
    for i, width in enumerate(atr(h, l, c, n)):
        if width is None:
            continue
        mid = (h[i] + l[i]) / 2
        if upper is None:
            rising = c[i] >= mid
        u, d = mid + factor * width, mid - factor * width
        upper = u if upper is None or c[i - 1] > upper else min(u, upper)
        lower = d if lower is None or c[i - 1] < lower else max(d, lower)
        rising = c[i] >= lower if rising else c[i] > upper
        out[i] = lower if rising else upper
    return out


def channels(h, l, c):
    mid = lambda n: [None if a is None else (a + b) / 2
                     for a, b in zip(rolling(h, n, max), rolling(l, n, min))]
    fast, base = mid(9), mid(26)
    # 그날 보이는 구름은 26거래일 전에 계산한 값이다.
    shift = lambda x: ([None] * 26 + x)[:len(c)]
    cloud = shift([None if b is None else (a + b) / 2 for a, b in zip(fast, base)])
    center, width = ema(c, 20), atr(h, l, c, 10)
    edge = lambda sign: [None if a is None else a + sign * 2 * b for a, b in zip(center, width)]
    return dict(ichi=fast, base=base, cloudA=cloud, cloudB=shift(mid(52)),
                kc=edge(1), kcLow=edge(-1), dc=rolling(h, 20, max), dcLow=rolling(l, 20, min))


def flows(h, l, c, v, n=20, period=14):
    tp = [(a + b + p) / 3 for a, b, p in zip(h, l, c)]
    money = [x * y for x, y in zip(tp, v)]
    pressure = [0 if a == b else (2 * p - a - b) * q / (a - b) for a, b, p, q in zip(h, l, c, v)]
    obv, up, down = [0], [0], [0]
    for i in range(1, len(c)):
        obv.append(obv[-1] + (v[i] if c[i] > c[i - 1] else -v[i] if c[i] < c[i - 1] else 0))
        up.append(money[i] if tp[i] > tp[i - 1] else 0)
        down.append(money[i] if tp[i] < tp[i - 1] else 0)
    mfi, cci, cmf, vwap = ([None] * len(c) for _ in range(4))
    for i in range(period, len(c)):
        a, b = sum(up[i + 1 - period:i + 1]), sum(down[i + 1 - period:i + 1])
        if a + b:
            mfi[i] = 100 * a / (a + b)
    for i in range(n - 1, len(c)):
        w = slice(i + 1 - n, i + 1)
        mean, vol = sum(tp[w]) / n, sum(v[w])
        dev = sum(abs(x - mean) for x in tp[w]) / n
        if dev > 1e-12:
            cci[i] = (tp[i] - mean) / (.015 * dev)
        if vol:
            cmf[i], vwap[i] = sum(pressure[w]) / vol, sum(money[w]) / vol
    return dict(obv=obv, mfi=mfi, cci=cci, cmf=cmf, vwap=vwap)


def indicators(b):
    h, l, c, v = (b[k] for k in 'hlcv')
    k, d, raw = stochastic(h, l, c)
    r = rsi(c)
    rk, rd, _ = stochastic(r, r, r)
    adx, plus, minus = directional(h, l, c)
    return dict(stoch=k, slow=d, srsi=rk, signal=rd, adx=adx, plus=plus, minus=minus,
                wr=[None if x is None else x - 100 for x in raw],
                trend=supertrend(h, l, c), sar=parabolic(h, l)) | channels(h, l, c) | flows(h, l, c, v)


def compact(series, indices):
    """첫 값과 이후 차이를 정수로 싣는다. 빈 날은 앞 값을 바꾸지 않는다."""
    result = {}
    for k, values in series.items():
        scale = 1 if k == 'obv' else 1000 if k == 'cmf' else 100 if k in (
            'ichi', 'base', 'cloudA', 'cloudB', 'trend', 'sar', 'kc', 'kcLow', 'dc', 'dcLow', 'vwap') else 10
        prev, out = 0, [scale]
        for i in indices:
            x = values[i] if i is not None else None
            if x is None:
                out.append(None)
            else:
                q = round(x * scale)
                out.append(q - prev)
                prev = q
        result[k] = out
    return result


def say(c, m50, m200, g):
    def position(m):
        if abs(c / m - 1) <= BAND:
            return '에 걸쳐'
        return ' 위에' if c > m else ' 아래에'
    if m50 is None:
        return '아직 50일치 종가가 없습니다.'
    if m200 is None:
        return f'주가는 50일선{position(m50)} 있습니다. 아직 200일치 종가가 없습니다.'
    a, b = position(m50), position(m200)
    where = f'50일선과 200일선{a}' if a == b else f'50일선{a} 있고 200일선{b}'
    slope = '' if g is None else ' 200일선은 20거래일 전' + (
        '과 비슷합니다.' if abs(g) <= SLOPE else '보다 높습니다.' if g > 0 else '보다 낮습니다.')
    return f'주가는 {where} 있습니다.' + slope


def rnd(v):
    return None if v is None else round(v, 2)


def pct(r):
    return round((r - 1) * 100, 1)


def template(c, m50, m150, m200, rank):
    """미너비니의 여덟 조건. 몇 가지가 맞는지만 센다."""
    p, y = c[-1], c[-YEAR:]
    t = [('주가가 150일선과 200일선 위', p > m150[-1] and p > m200[-1]),
         ('150일선이 200일선 위', m150[-1] > m200[-1]),
         ('200일선이 한 달 전보다 높음', m200[-1] > m200[-22]),
         ('50일선이 150일선과 200일선 위', m50[-1] > m150[-1] and m50[-1] > m200[-1]),
         ('주가가 50일선 위', p > m50[-1]),
         ('1년 최저가보다 30% 넘게 위', p >= min(y) * 1.3),
         ('1년 최고가에서 25% 안쪽', p >= max(y) * 0.75),
         ('1년 상승률이 명단의 위쪽 30%', None if rank is None else rank >= 70)]
    return [[n, None if v is None else bool(v)] for n, v in t]


def weekly(b, m50, m200, st):
    """주봉. 선과 색은 그 주 마지막 날의 값."""
    out, keep, num, key = [], [], [], None
    for i, d in enumerate(b['t']):
        k = dt.date.fromisoformat(d).isocalendar()[:2]
        if k != key:
            out.append([d, b['o'][i], b['h'][i], b['l'][i], b['c'][i], b['v'][i], m50[i], m200[i], st[i]])
            key = k
            keep.append(i)
            num.append(1)
        else:
            w, keep[-1] = out[-1], i
            num[-1] += 1
            out[-1] = [d, w[1], max(w[2], b['h'][i]), min(w[3], b['l'][i]), b['c'][i], w[5] + b['v'][i], m50[i], m200[i], st[i]]
    return out, keep, num


def pack(rows, ind):
    g = lambda k: [rnd(r[k]) for r in rows]
    return {'t': [r[0] for r in rows], 'o': g(1), 'h': g(2), 'l': g(3), 'c': g(4), 'v': [int(r[5]) for r in rows],
            'a': g(6), 'b': g(7), 's': ''.join('-' if r[8] is None else str(r[8]) for r in rows), 'i': ind}


def ret(c, n):
    return c[-1] / c[-1 - n] if len(c) > n else None


def one(t, name, b, spy, rank, book=({}, {})):
    c, n = b['c'], len(b['c'])
    m50, m150, m200 = sma(c, 50), sma(c, 150), sma(c, 200)
    st = [None if m is None else 0 if p > m else 3 if p < m else 2 for p, m in zip(c, m200)]
    y = c[-YEAR:]
    hi, lo = max(y), min(y)
    sm = dict(zip(spy['t'], spy['c']))
    ratio, last = [], None
    for d, x in list(zip(b['t'], c))[-64:]:
        last = sm.get(d, last)
        if last:
            ratio.append(x / last)
    r3 = ratio[-1] / ratio[0] if len(ratio) == 64 else None
    rows = list(zip(b['t'], b['o'], b['h'], b['l'], c, b['v'], m50, m200, st))
    ind = extra(b, spy)
    more = indicators(b)
    wk, keep, num = weekly(b, m50, m200, st)
    o = {'t': t, 'n': name, 'asof': b['t'][-1], 'px': rnd(c[-1]), 'chg': pct(c[-1] / c[-2]), 'action': HOLD,
         'say': say(c[-1], m50[-1], m200[-1], m200[-1] / m200[-21] - 1 if n >= 220 else None),
         'ma50': rnd(m50[-1]), 'ma200': rnd(m200[-1]), 'hi': rnd(hi), 'lo': rnd(lo), 'hip': pct(c[-1] / hi), 'lop': pct(c[-1] / lo),
         'ydays': len(y),
         'rel': None if t == 'SPY' else {'r3': None if r3 is None else pct(r3), 'line': [round(x / ratio[0] * 100, 1) for x in ratio], 'rank': rank and rank[1:]},
         'tt': template(c, m50, m150, m200, rank and rank[0]) if n >= 221 and t not in INDEX else None,
         'er': earn(t, b, book) if t not in INDEX else None,
         'd': pack(rows[-YEAR:], {k: v[-YEAR:] for k, v in ind.items() if t != 'SPY' or k != 'x'}),
         'w': pack(wk[-260:], {k: [v[i] for i in keep[-260:]] for k, v in ind.items() if t != 'SPY' or k != 'x'} | {'k': num[-260:]})}
    o['tl'] = lines.lines(*[b[k][-YEAR:] for k in 'thlc'])
    o['d']['delta'] = compact(more, range(max(0, n - YEAR), n))
    o['w']['delta'] = compact(more, keep[-260:])
    return o


def earn_book():
    """→ (회사마다 지난 발표일, 회사마다 다음 발표 예정일). 자료가 없으면 빈 표라 화면은 앞 모양 그대로다."""
    def read(p):
        try:
            with open(os.path.join(HUB, 'core', 'data', p), encoding='utf-8') as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}
    past, nxt = read('earn_days.json').get('d', {}), {}
    for f in ('earnings_cal.json', 'earnings_cal_ahead.json'):
        j = read(f)
        for r in [x[:2] for x in j.get('rows', [])] + j.get('more', []):
            if r[0] and r[1]:
                nxt.setdefault(r[1].replace('.', '-'), []).append(r[0])
    return past, {t: sorted(v) for t, v in nxt.items()}


def earn(t, b, book):
    """지난 여덟 번 발표 뒤 첫 거래일의 주가와 다음 발표까지 남은 거래일.
    p의 줄: [발표일, 주가가 처음 반응한 날, 시가까지 %, 종가까지 %]. 앞날 종가와 견준다."""
    import bisect
    import prices
    past, nxt = book
    D, c, out = b['t'], b['c'], []
    for day, when in past.get(t, []):
        i = bisect.bisect_right(D, day) if when == 'a' else bisect.bisect_left(D, day)
        if 0 < i < len(D) and (dt.date.fromisoformat(D[i]) - dt.date.fromisoformat(day)).days <= 5:
            out.append([day, D[i], pct(b['o'][i] / c[i - 1]), pct(c[i] / c[i - 1])])
    out = out[-8:]
    last = past[t][-1][0] if past.get(t) else ''
    # 막 발표한 회사는 달력에 그 발표가 아직 남아 있을 수 있어 45일 안의 날짜는 다음 발표로 보지 않는다
    after = max(D[-1], (dt.date.fromisoformat(last) + dt.timedelta(days=45)).isoformat() if last else '')
    day = next((x for x in nxt.get(t, []) if x > after), None)
    left = None
    if day:
        x, end, left = dt.date.fromisoformat(D[-1]), dt.date.fromisoformat(day), 0
        while x < end:
            x += dt.timedelta(days=1)
            left += prices.us_open(x)
    return {'p': out, 'next': day, 'left': left} if len(out) >= 4 or day else None


def roster():
    import sp500
    def read(p):
        with open(os.path.join(HUB, p), encoding='utf-8') as f:
            return json.load(f)
    ko = {x['t']: x['ko'] for x in read('radar/latest.json')['items'] if x.get('ko')}
    names = read('fund/engine/names.json')['name']
    profile = {r[0]: r[2] or r[1] for r in read('core/data/companies/us_profile.json')['rows']}
    firms = set(read('radar/coverage.json')['companies']) | set(ko) | sp500.members()[0] | {'ANT'}   # 빅테크 칸에 든 새 상장 회사
    return {t: NAMES.get(t) or ko.get(t) or names.get(t) or profile.get(t) or t for t in INDEX + sorted(firms)}


def fetch(ts, offline=False):
    import prices
    since = (dt.date.today() - dt.timedelta(days=SINCE_DAYS)).isoformat()
    pool = prices.pool_dir()
    out, missing = {}, []

    def save(t, rows):
        rows = [r for r in rows if r['date'] >= since and all(r.get(k) for k in ('open', 'high', 'low', 'close'))]
        if len(rows) < 2:
            return
        # 날짜는 회사끼리 공유하고 숫자는 8바이트씩 둔다.
        b = {'t': [sys.intern(r['date']) for r in rows]}
        for k, f in [('o', 'open'), ('c', 'close'), ('v', 'volume')]:
            b[k] = array('d', (r.get(f) or 0 for r in rows))
        b['h'] = array('d', (max(r['high'], r['open'], r['close']) for r in rows))
        b['l'] = array('d', (min(r['low'], r['open'], r['close']) for r in rows))
        out[t] = b

    expected = prices.expected_date('SPY').isoformat()
    for t in ts:
        symbol = RENAMED.get(t, t)
        if pool:
            save(t, prices.read_bars(os.path.join(pool, 'bars', prices.fname(symbol) + '.csv')))
        if t not in out or out[t]['t'][-1] < expected:
            missing.append(t)
    if not offline:
        for i in range(0, len(missing), 12):
            batch = missing[i:i + 12]
            data = prices.get_daily([RENAMED.get(t, t) for t in batch], since=since, app='tech', workers=3)
            for t in batch:
                save(t, data.get(RENAMED.get(t, t), []))
    return out


def upgrade(o):
    """풀이 비면 기존 일봉만 이용한다. 주봉에서 일봉을 지어내지 않는다."""
    if 'delta' in o['d'] and not o.get('partial'):
        return o
    b = o['d']
    series = indicators(b)
    dates = {d: i for i, d in enumerate(b['t'])}
    for key in ('d', 'w'):
        part = o[key]
        part['delta'] = compact(series, [dates.get(d) for d in part['t']])
        part['s'] = ''.join('-' if m is None else '0' if p > m else '3' if p < m else '2'
                            for p, m in zip(part['c'], part['b']))
    for key in ('st', 'days', 'since', 'prev', 'turn'):
        o.pop(key, None)
    o['action'] = HOLD
    o['say'] = say(o['px'], o['ma50'], o['ma200'], b['b'][-1] / b['b'][-21] - 1 if len(b['b']) >= 21 and b['b'][-21] else None)
    o['partial'] = True
    return o


def apart(ours, theirs, day, lim=0.003):
    """같은 날 종가 둘을 견준다. 맞으면 '', 다르면 까닭, 견줄 값이 없으면 None.

    분할이나 배당을 과거 값에 반영하는 방식이 다르면 앞의 날들도 똑같은 배율로 벌어진다. 그것은 틀린 값이 아니다."""
    a, b = ours.get(day), theirs.get(day)
    if not a or not b:
        return None
    k = a / b
    if abs(k - 1) <= lim:
        return ''
    before = [ours[d] / theirs[d] for d in sorted(set(ours) & set(theirs)) if d < day and theirs[d]][-3:]
    if len(before) == 3 and all(abs(x / k - 1) <= lim for x in before):
        return ''
    return f'{day} 종가가 두 시세에서 다름({rnd(a)}달러와 {rnd(b)}달러)'


def second(ts, asof):
    """알파카 시세의 최근 종가 {회사: {날짜: 종가}}. 미국 모든 거래소를 합친 값(sip)만 쓴다. 못 받으면 까닭을 글로 돌려준다."""
    try:
        import alpaca
        c = alpaca.Client()
        if not c.has_keys():
            return '알파카 키가 없음'
        symbols = {t: alpaca.to_alp(RENAMED.get(t, t)) for t in ts}
        code, got = alpaca.bars(c, sorted(set(symbols.values())), (dt.date.fromisoformat(asof) - dt.timedelta(days=10)).isoformat(), None, 'sip')
    except Exception as e:      # 대조가 고장 나도 화면은 나가야 한다
        return f'알파카 {type(e).__name__}'
    if code != 200 or not got:
        return f'알파카 응답 {code}'
    return {t: {x['t'][:10]: x['c'] for x in got[s] if x.get('c')} for t, s in symbols.items() if s in got}


def compare(fresh, asof, was):
    """새 종가를 알파카와 견준 기록. hold에 든 회사는 새 값을 내보내지 않는다. was는 앞 회차의 기록."""
    got = second(list(fresh), asof)
    # 앞 회차가 같은 날 종가를 멈춰 두었으면, 다시 견줘 맞을 때까지 풀지 않는다
    keep = {t: v for t, v in was.get('hold', {}).items() if t in fresh} if was.get('asof') == asof else {}
    res = {'asof': asof, 'ok': 0, 'hold': {}, 'none': []}
    if isinstance(got, str):
        return res | {'hold': keep, 'fail': '대조 못 함: ' + got}
    for t, b in fresh.items():
        why = apart(dict(zip(b['t'][-15:], b['c'][-15:])), got.get(t, {}), asof)
        if why is None:
            res['none'].append(t)
            why = keep.get(t)
        if why:
            res['hold'][t] = why
        elif t not in res['none']:
            res['ok'] += 1
    return res


def dump(path, o):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(o, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, path)


def done(names):
    """마지막 거래일 종가로 대조까지 마쳤으면 참. 휴장 다음 날과 예비 회차에서 헛일을 하지 않는다."""
    import prices
    try:
        i = json.load(open(os.path.join(OUT, 'index.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return False
    try:
        s = json.load(open(os.path.join(OUT, 's', 'index.json'), encoding='utf-8'))
    except (OSError, ValueError):
        return False
    return s['asof'] == i['asof'] and 'er' in i and i.get('tl') == 2 and i['asof'] >= prices.expected_date('SPY').isoformat() and not i['late'] and 'fail' not in i.get('check', {'fail': 1}) and {r[0] for r in i['rows']} == set(names)


def build(only=None, force=False, offline=False):
    names = roster()
    if not only and not force and done(names):
        print('마지막 거래일까지 이미 셈함')
        return
    px = fetch(list(names), offline)
    spy = px.get('SPY')
    if not spy:
        sys.exit('SPY 시세가 없어 멈춤. 앞 자료를 그대로 둔다')
    asof = spy['t'][-1]
    old = os.path.join(OUT, 'index.json')
    was = json.load(open(old, encoding='utf-8')) if os.path.exists(old) else {}
    if was and was['asof'] > asof:
        sys.exit('받은 시세가 화면의 자료보다 옛날이라 멈춤')
    # 기준일 시세가 없으면 앞 자료의 날짜와 가격을 지킨다.
    fresh = {t: b for t, b in px.items() if b['t'][-1] == asof}
    if offline:
        check = {'asof': asof, 'fail': '오프라인이라 종가 대조를 생략함', 'ok': 0, 'none': [],
                 'hold': was.get('check', {}).get('hold', {}) if was.get('asof') == asof else {}}
    else:
        check = compare(fresh, asof, was.get('check', {}))
    print('종가 대조', json.dumps(check, ensure_ascii=False))
    if 'SPY' in check['hold']:   # 다른 회사의 강약을 모두 SPY에 견주므로 함께 멈춘다
        sys.exit('SPY 종가가 두 시세에서 달라 멈춤. 앞 자료를 그대로 둔다')
    fresh = {t: b for t, b in fresh.items() if t not in check['hold']}
    if len(fresh) < len(names) * 0.9:
        sys.exit(f'{asof} 종가를 받고 대조에 맞은 회사가 {len(fresh)}/{len(names)}곳뿐이라 멈춤. 앞 자료를 그대로 둔다')
    yr = {t: r for t, b in fresh.items() if t not in INDEX and t not in RENAMED and (r := ret(b['c'], YEAR - 1))}
    # 같은 날짜의 앞 자료도 순위에 포함한다. 다른 날짜는 섞지 않는다.
    for t in names.keys() - fresh.keys() - set(INDEX) - RENAMED.keys():
        p = os.path.join(OUT, 't', t + '.json')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                prev = json.load(f)
            if prev['asof'] == asof and (r := ret(prev['d']['c'], YEAR - 1)):
                yr[t] = r
    order = sorted(yr, key=lambda t: (yr[t], t))
    rank = {t: (round(100 * i / max(1, len(order) - 1)), len(order) - i, len(order)) for i, t in enumerate(order)}
    os.makedirs(os.path.join(OUT, 't'), exist_ok=True)
    rows, late, book = [], [], earn_book()
    for t, name in names.items():
        p = os.path.join(OUT, 't', t + '.json')
        if t in fresh:
            o = one(t, name, fresh[t], spy, rank.get(RENAMED.get(t, t)), book)
            if not only or t in only:
                dump(p, o)
        elif os.path.exists(p):
            o = upgrade(json.load(open(p, encoding='utf-8')))
            if t in rank and o['rel']:
                o['rel']['rank'] = rank[t][1:]
                if o.get('tt'):
                    o['tt'][-1][1] = rank[t][0] >= 70
            if not only or t in only:
                dump(p, o)
            late.append(t)
        else:
            late.append(t)
            continue
        s = o['d']['s']
        rows.append([t, o['n'], o['px'], o['chg'], HOLD, o['ma200'], s[::-6][::-1], o['asof']])
    if not only:
        with open(os.path.join(HUB, 'radar', 'coverage.json'), encoding='utf-8') as f:
            radar = sorted(set(json.load(f)['companies']) & names.keys())
        dump(old, {'asof': asof, 'radar': radar, 'made': dt.datetime.now(KST).isoformat(timespec='minutes'), 'late': late, 'check': check,
                   'aliases': RENAMED, 'er': 1, 'tl': 2,   # 2: 뚫린 뒤에 닿은 점만 센 선
                   'cols': ['t', 'n', 'px', 'chg', 'action', 'ma200', 'rib', 'asof'], 'rows': rows})
        for f in os.listdir(os.path.join(OUT, 't')):
            if f.endswith('.json') and f[:-5] not in names:
                os.remove(os.path.join(OUT, 't', f))
    print(asof, '회사', len(rows), '늦은 곳', late)
    if not only:
        import sector
        sector.build()
        import screen
        screen.build()


if __name__ == '__main__':
    if sys.argv[1:2] != ['build']:
        sys.exit(__doc__)
    build([a for a in sys.argv[2:] if not a.startswith('--')], '--force' in sys.argv, '--offline' in sys.argv)
