#!/usr/bin/env python3
"""기술적 분석: 회사마다 지금 주가가 어떤 자리인지 일봉으로만 셈한다. 표준 라이브러리만 쓰고 AI를 부르지 않는다.

  python3 tech/engine.py build            # 명단 전체를 셈해 tech/data에 쓴다(서버에서 하루 한 번)
  python3 tech/engine.py build --force    # 이미 셈한 날도 다시(코드를 고친 뒤)
  python3 tech/engine.py build NVDA MU    # 몇 곳만 다시(목록 파일은 그대로 둔다)

자리는 한 회사에 늘 하나다. 세 가지 물음의 답으로만 정한다: 200일선이 오르나, 주가가 200일선 위인가, 50일선 위인가.
앞날을 맞히는 값이 아니며 사고팔라는 말을 만들지 않는다."""
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.environ.get('RUNNER_HUB') or os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
OUT = os.path.join(HERE, 'data')
KST = dt.timezone(dt.timedelta(hours=9))

SINCE_DAYS = 365 * 6 + 60   # 5년 그림에 200일선까지
BAND = 0.01                 # 선을 1% 넘게 벗어나야 넘은 것으로 본다. 선에 걸쳐 오락가락할 때 자리가 날마다 바뀌지 않게
SLOPE = 0.002               # 200일선이 20거래일 동안 0.2% 넘게 움직여야 방향이 바뀐 것으로 본다
YEAR = 252
RENAMED = {'PSTG': 'P'}     # 명단은 옛 티커, 시세는 새 티커(core/data/yf_est.py와 같음)
INDEX = ['SPY', 'QQQ']
NAMES = {'SPY': 'S&P 500', 'QQQ': '나스닥 100', 'BRK-A': '버크셔 해서웨이', 'GOOGL': '알파벳'}

# 자리 이름. 순서는 state_of가 돌려주는 번호
STATES = ['오름세', '오름세 속 눌림', '오름세 흔들림', '내림세', '내림세 속 반등', '내림세 흔들림']


def state_of(rise, over200, over50):
    if rise:
        return (0 if over50 else 1) if over200 else 2
    return 5 if over200 else (4 if over50 else 3)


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


def side(prev, c, line):
    """선 위인지 아래인지. 1% 안쪽이면 앞의 답을 그대로 둔다."""
    if c > line * (1 + BAND):
        return True
    if c < line * (1 - BAND):
        return False
    return c >= line if prev is None else prev


def walk(c, m50, m200):
    """날마다의 자리와 마지막 날의 세 답."""
    st, rise, o2, o5 = [None] * len(c), None, None, None
    for i in range(len(c)):
        if i < 219:
            continue
        g = m200[i] / m200[i - 20] - 1
        rise = True if g > SLOPE else False if g < -SLOPE else (g >= 0 if rise is None else rise)
        o2, o5 = side(o2, c[i], m200[i]), side(o5, c[i], m50[i])
        st[i] = state_of(rise, o2, o5)
    return st, rise, o2, o5


def turns(c, m50, m200, rise, o2, o5):
    """주가가 얼마를 넘거나 내려가면 자리 이름이 바뀌나. 오늘의 선 값으로 셈한다. 위와 아래에서 가장 가까운 하나씩."""
    now, res = state_of(rise, o2, o5), {}
    up = sorted([(m50 * (1 + BAND), 5)] * (not o5) + [(m200 * (1 + BAND), 2)] * (not o2))
    dn = sorted([(m50 * (1 - BAND), 5)] * bool(o5) + [(m200 * (1 - BAND), 2)] * bool(o2), reverse=True)
    for key, lst in (('up', up), ('down', dn)):
        a2, a5 = o2, o5
        for p, w in lst:
            a2, a5 = (key == 'up', a5) if w == 2 else (a2, key == 'up')
            s = state_of(rise, a2, a5)
            if s != now:
                res[key] = {'p': rnd(p), 'pct': pct(p / c), 'to': s, 'line': 200 if w == 2 else 50}
                break
    return res


def say(c, m50, m200, g):
    """지금 자리를 사실 한 문장으로. 선에 걸쳐 있으면 위나 아래라고 하지 않는다."""
    a = '200일선은 거의 평평하고' if abs(g) < SLOPE else '200일선은 오르고 있고' if g > 0 else '200일선은 내리고 있고'
    near = lambda m: abs(c / m - 1) <= BAND
    w = lambda m: '위' if c > m else '아래'
    if near(m200):
        return f'{a}, 주가는 그 선에 걸쳐 있습니다.'
    if near(m50):
        return f'{a}, 주가는 그 {w(m200)}에서 50일선에 걸쳐 있습니다.'
    if w(m50) == w(m200):
        return f'{a}, 주가는 200일선과 50일선 {w(m200)}에 있습니다.'
    return f'{a}, 주가는 200일선 {w(m200)}, 50일선 {w(m50)}에 있습니다.'


def rnd(v):
    return None if v is None else round(v, 2)


def pct(r):
    return round((r - 1) * 100, 1)


def template(c, m50, m150, m200, rank):
    """미너비니의 여덟 조건. 자리 이름을 바꾸지 않고 몇 가지가 맞는지만 센다."""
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
    """주봉. 선과 자리는 그 주 마지막 날의 값."""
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


def one(t, name, b, spy, rank):
    c, n = b['c'], len(b['c'])
    m50, m150, m200 = sma(c, 50), sma(c, 150), sma(c, 200)
    st, rise, o2, o5 = walk(c, m50, m200)
    now = st[-1]
    days = 0
    if now is not None:
        while days < n and st[n - 1 - days] == now:
            days += 1
    prev = st[n - 1 - days] if now is not None and days < n else None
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
    wk, keep, num = weekly(b, m50, m200, st)
    o = {'t': t, 'n': name, 'asof': b['t'][-1], 'px': rnd(c[-1]), 'chg': pct(c[-1] / c[-2]), 'st': now, 'days': days, 'since': b['t'][n - days] if days else None,
         'prev': prev, 'say': say(c[-1], m50[-1], m200[-1], m200[-1] / m200[-21] - 1) if now is not None else f'상장한 지 {n}거래일이라 200일선으로 자리를 정하기에는 이릅니다.',
         'ma50': rnd(m50[-1]), 'ma200': rnd(m200[-1]), 'hi': rnd(hi), 'lo': rnd(lo), 'hip': pct(c[-1] / hi), 'lop': pct(c[-1] / lo),
         'ydays': len(y), 'turn': turns(c[-1], m50[-1], m200[-1], rise, o2, o5) if now is not None else {},
         'rel': None if t == 'SPY' else {'r3': None if r3 is None else pct(r3), 'line': [round(x / ratio[0] * 100, 1) for x in ratio], 'rank': rank and rank[1:]},
         'tt': template(c, m50, m150, m200, rank and rank[0]) if now is not None and t not in INDEX else None,
         'd': pack(rows[-YEAR:], {k: v[-YEAR:] for k, v in ind.items() if t != 'SPY' or k != 'x'}),
         'w': pack(wk[-260:], {k: [v[i] for i in keep[-260:]] for k, v in ind.items() if t != 'SPY' or k != 'x'} | {'k': num[-260:]})}
    return o


def roster():
    """실적 레이더와 기업 TOP100이 함께 쓰는 회사 명단."""
    J = lambda p: json.load(open(os.path.join(HUB, p), encoding='utf-8'))
    ko = {x['t']: x['ko'] for x in J('radar/latest.json')['items'] if x.get('ko')}
    try:
        extra = J('fund/engine/names.json')
    except (OSError, ValueError):
        extra = {}
    ts = sorted(set(J('radar/coverage.json')['companies']) | set(ko))
    return {t: NAMES.get(t) or ko.get(t) or (extra.get(t) if isinstance(extra.get(t), str) else None) or t for t in INDEX + ts}


def fetch(ts):
    import prices
    since = (dt.date.today() - dt.timedelta(days=SINCE_DAYS)).isoformat()
    res, out = {}, {}
    for i, t in enumerate(ts):
        if i % 20 == 0:          # 한꺼번에 받으면 서버 메모리를 많이 써서 스무 곳씩
            res = prices.get_daily([RENAMED.get(x, x) for x in ts[i:i + 20]], since=since, app='tech')
        rows = [r for r in (res.get(RENAMED.get(t, t)) or []) if all(r.get(k) for k in ('open', 'high', 'low', 'close'))]
        if len(rows) < 60:
            continue
        b = {k: [r[f] for r in rows] for k, f in (('t', 'date'), ('o', 'open'), ('c', 'close'))}
        # 원천이 시가나 종가를 고가와 저가 밖에 적은 날이 드물게 있다
        b['h'] = [max(r['high'], r['open'], r['close']) for r in rows]
        b['l'] = [min(r['low'], r['open'], r['close']) for r in rows]
        b['v'] = [r.get('volume') or 0 for r in rows]
        out[t] = b
    return out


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
        to = {alpaca.to_alp(RENAMED.get(t, t)): t for t in ts}
        code, got = alpaca.bars(c, list(to), (dt.date.fromisoformat(asof) - dt.timedelta(days=10)).isoformat(), None, 'sip')
    except Exception as e:      # 대조가 고장 나도 화면은 나가야 한다
        return f'알파카 {type(e).__name__}'
    if code != 200 or not got:
        return f'알파카 응답 {code}'
    return {to[s]: {x['t'][:10]: x['c'] for x in bs if x.get('c')} for s, bs in got.items() if s in to}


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
    return i['asof'] >= prices.expected_date('SPY').isoformat() and not i['late'] and 'fail' not in i.get('check', {'fail': 1}) and {r[0] for r in i['rows']} == set(names)


def build(only=None, force=False):
    names = roster()
    if not only and not force and done(names):
        print('마지막 거래일까지 이미 셈함')
        return
    px = fetch(list(names))
    spy = px.get('SPY')
    if not spy:
        sys.exit('SPY 시세가 없어 멈춤. 앞 자료를 그대로 둔다')
    asof = spy['t'][-1]
    old = os.path.join(OUT, 'index.json')
    was = json.load(open(old, encoding='utf-8')) if os.path.exists(old) else {}
    if was and was['asof'] > asof:
        sys.exit('받은 시세가 화면의 자료보다 옛날이라 멈춤')
    # 종가가 기준일에 못 미친 회사는 새로 쓰지 않고 앞 자료를 그대로 둔다(화면에 날짜가 적힌다)
    fresh = {t: b for t, b in px.items() if b['t'][-1] == asof}
    check = compare(fresh, asof, was.get('check', {}))
    print('종가 대조', json.dumps(check, ensure_ascii=False))
    if 'SPY' in check['hold']:   # 다른 회사의 강약을 모두 SPY에 견주므로 함께 멈춘다
        sys.exit('SPY 종가가 두 시세에서 달라 멈춤. 앞 자료를 그대로 둔다')
    fresh = {t: b for t, b in fresh.items() if t not in check['hold']}
    if len(fresh) < len(names) * 0.9:
        sys.exit(f'{asof} 종가를 받고 대조에 맞은 회사가 {len(fresh)}/{len(names)}곳뿐이라 멈춤. 앞 자료를 그대로 둔다')
    yr = {t: r for t, b in fresh.items() if t not in INDEX and (r := ret(b['c'], YEAR - 1))}
    order = sorted(yr, key=yr.get)
    rank = {t: (round(100 * i / max(1, len(order) - 1)), len(order) - i, len(order)) for i, t in enumerate(order)}
    os.makedirs(os.path.join(OUT, 't'), exist_ok=True)
    rows, late = [], []
    for t, name in names.items():
        p = os.path.join(OUT, 't', t + '.json')
        if t in fresh:
            o = one(t, name, fresh[t], spy, rank.get(t))
            if not only or t in only:
                dump(p, o)
        elif os.path.exists(p):
            o = json.load(open(p, encoding='utf-8'))
            late.append(t)
        else:
            late.append(t)
            continue
        s = o['d']['s']
        rows.append([t, o['n'], o['px'], o['chg'], o['st'], o['days'], o['prev'], ''.join(s[i] for i in range(len(s) - 1, -1, -6))[::-1], o['asof']])
    if not only:
        dump(old, {'asof': asof, 'made': dt.datetime.now(KST).isoformat(timespec='minutes'), 'states': STATES, 'late': late, 'check': check,
                   'cols': ['t', 'n', 'px', 'chg', 'st', 'days', 'prev', 'rib', 'asof'], 'rows': rows})
        for f in os.listdir(os.path.join(OUT, 't')):
            if f[:-5] not in names:
                os.remove(os.path.join(OUT, 't', f))
    print(asof, '회사', len(rows), '늦은 곳', late)


if __name__ == '__main__':
    if sys.argv[1:2] != ['build']:
        sys.exit(__doc__)
    build([a for a in sys.argv[2:] if a != '--force'], '--force' in sys.argv)
