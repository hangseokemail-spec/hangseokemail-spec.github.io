#!/usr/bin/env python3
"""SEC 원자료(collect.py facts) → 엔진이 읽는 모양. 봉인 시험용 연결부이며 추정 식과 기준값은 건드리지 않는다.
use(폴더)를 부르면 pool의 읽기 함수가 이 자료로 바뀐다. 공시일이 asof 이하인 값만 쓴다."""
import functools, glob, gzip, json, os, datetime as dt
import engine, panel, pool
D = dt.date.fromisoformat
MARK = 4   # 주간 시세의 날짜는 그 주 월요일이고 값은 금요일 종가다. 금요일로 옮겨 앞날을 보지 않게 한다
STALE = 120

DIR = None
@functools.lru_cache(64)
def raw(t):
    p = f'{DIR}/{t}.json.gz'
    if not os.path.exists(p): return None
    return clean(panel.load(p))

def clean(j):
    for k, L in j['facts'].items():  # 1년 치 값은 연차보고서 것을 쓴다(분기보고서에 1년 기간으로 잘못 적힌 값이 있다)
        Y = {(x[0], x[1]) for x in L if x[0] and x[4].startswith('10-K') and 330 <= panel._days(x[0], x[1]) <= 380}
        if Y: j['facts'][k] = [x for x in L if (x[0], x[1]) not in Y or x[4].startswith('10-K')]
    return j

def implied(j, asof, e):
    """그 분기 순이익 ÷ 희석 EPS로 되돌린 주식 수(오늘 기준 분할 반영)."""
    asof = asof or '9999'; sp = (j.get('px') or {}).get('splits') or []; F = j['facts']
    g = lambda k: {(a, f): v for a, b, v, f, _ in F.get(k, []) if a and b == e and f <= asof and 75 <= panel._days(a, b) <= 380}
    ni, ep = g('NetIncomeLoss'), g('EarningsPerShareDiluted'); c = sorted(((e, -panel._days(a, e), f), ni[a, f] / ep[a, f] * panel.sf(sp, f)) for a, f in ep if (a, f) in ni and abs(ep[a, f]) >= .2)
    return abs(c[-1][1]) if c else None

def names(): return sorted(os.path.basename(p)[:-8] for p in glob.glob(DIR + '/*.json.gz'))

@functools.lru_cache(64)
def px(t):
    j = raw(t); w = [x for x in panel.weekly(j) if x[1] and x[2]] if j else []
    if not w: return None
    sp = j['px'].get('splits') or []; sh = {}
    for _, e, v, f, _ in j['facts'].get('dei:shares', []):
        if v: sh[e] = max(sh.get(e, 0), v * panel.sf(sp, f))
    dl = sorted((e, v * panel.sf(sp, f)) for s, e, v, f, _ in j['facts'].get('WeightedAverageNumberOfDilutedSharesOutstanding', []) if s and v)
    for e in list(sh):  # 여러 종류 주식 가운데 한 종류만 적힌 표지 값(예: 알파벳 A주)은 버린다
        n = [b for a, b in dl if a <= e and (D(e) - D(a)).days < 200]
        n = n[-1] if n else next((k for k in (implied(j, None, b) for b in sorted({x[1] for x in j['facts'].get('EarningsPerShareDiluted', [])}, reverse=True) if b <= e and (D(e) - D(b)).days < 200) if k), None)
        if n and sh[e] < .85 * n: del sh[e]
    return dict(d=[(D(x[0]) + dt.timedelta(days=MARK)).isoformat() for x in w], c=[x[1] for x in w], adj=[x[2] for x in w], sh=sorted(sh.items()), dv=[])

def base(t, asof=None):
    """고침(연간 값, 일회성 등)을 하기 전의 분기 줄."""
    j = raw(t)
    if not j: return []
    R = []
    for r in panel.build(j, asof)['rows']:
        if r['oiProxy']: r['oi'] = None
        if (D(r['filed']) - D(r['end'])).days > STALE: r['filed_src'] = r['filed']; r['filed'] = (D(r['end']) + dt.timedelta(days=60)).isoformat()
        while R and pool._gap(R[-1]['end'], r['end']) > 126:
            R.append({k: None for k in r} | dict(end=(D(R[-1]['end']) + dt.timedelta(days=91)).isoformat(), filed=r['filed'], gap=True))
        if r['rev'] is not None and r['rev'] <= 0: r['rev'] = None
        R.append(r)
    for r in R[-60:]:  # 주식 수 표시가 없거나 한 종류만 적힌 회사는 순이익 ÷ EPS로 되돌린다
        if r.get('gap'): continue
        k = implied(j, asof, r['end'])
        if k and (not r['sh'] or not .85 < r['sh'] / k < 1.18): r['sh'] = k
    for i, r in enumerate(R):
        if r['sh'] is None:
            nb = [x['sh'] for x in R[max(0, i - 2):i + 1] if x['sh']]; r['sh'] = nb[-1] if nb else None
    return R

@functools.lru_cache(4096)
def rows(t, asof=None):
    R = base(t, asof); pool._annual_fix(R); pool._capex_fill(R); pool._oneoff(R)
    return R

def use(d, bank=(), reit=()):
    global DIR
    DIR = d; pool.rows, pool.px = rows, px; pool.cards = lambda t, asof=None: []; pool.next_earn = lambda t, today: None; pool._late_split = lambda t, p: 1
    engine.BANK = engine.BANK | set(bank); engine.REIT = engine.REIT | set(reit)
