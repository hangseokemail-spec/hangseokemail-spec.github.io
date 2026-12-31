#!/usr/bin/env python3
"""석스님 공동 풀(허브 저장소)에서 읽는 다리. 분기 재무·일별 종가·주식 수·어닝콜 카드·실적 일정.
값을 고치지 않는다. 빈 값은 None 그대로. 저장소 위치: 환경변수 HUB, LEDGER."""
import json, os, sys, glob, math, datetime as dt, statistics as st, functools
HOME = os.path.expanduser('~')
UP = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # 허브 안 fund/에 있을 때의 허브 뿌리
SRV = (os.environ.get('RUNNER_ROOT') or '/srv/seoks') + '/repos/all/'
def _first(has, *ps): return next((p for p in ps if p and os.path.exists(p + has)), ps[-1])
HUB = _first('/stock/data/fund/US_STOCK.json', os.environ.get('HUB'), UP, HOME + '/hangseokemail-spec/hangseokemail-spec.github.io', SRV + 'hangseokemail-spec.github.io@main')
LEDGER = _first('/radar/cards_api', os.environ.get('LEDGER'), HOME + '/seoks-ledger', SRV + 'seoks-ledger@main')
if not os.path.exists(LEDGER + '/radar/cards_api'): print('경고: 어닝콜 카드 폴더(LEDGER)를 찾지 못했습니다. 회사 전망 없이 계산하므로 공개 화면과 숫자가 다릅니다.', file=sys.stderr)
D = dt.date.fromisoformat
iso = lambda n: f'{n // 10000}-{n // 100 % 100:02d}-{n % 100:02d}'
COL = ['end', 'filed', 'rev', 'oi', 'ni', 'eps', 'gp', 'cfo', 'capex', 'ta', 'eq', 'bb', 'div']
SPLITS = (2, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 30, 50)

@functools.lru_cache(None)
def fund(): return json.load(open(HUB + '/stock/data/fund/US_STOCK.json'))
EXTRA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'extra')   # 공동 풀에 없는 지수 구성 회사(extra.py가 SEC에서 모음)
@functools.lru_cache(None)
def extra():
    """{티커: {sic, at, end}}. 공동 풀에 같은 회사가 들어오면 풀 것을 쓴다."""
    try: return {t: x for t, x in json.load(open(EXTRA + '/_index.json'))['t'].items() if t not in fund()['t']}
    except FileNotFoundError: return {}
@functools.lru_cache(8)
def _ex(t): return json.load(open(f'{EXTRA}/{t}.json')) if t in extra() else None
def names(): return sorted([*fund()['t'], *extra()])
@functools.lru_cache(None)
def profile():
    p = json.load(open(HUB + '/core/data/companies/us_profile.json')); c = p['cols']; r = p['rows']
    it = r.items() if isinstance(r, dict) else [(x[0], x) for x in r]
    return {k: (dict(zip(c, v)) if isinstance(v, list) else v) for k, v in it}
@functools.lru_cache(None)
def px(t):
    if t in extra(): x = _ex(t)['px']; return dict(d=x['d'], c=x['c'], sh=[tuple(k) for k in x['sh']], dv=[], ref=x.get('ref')) if x['d'] else None
    p = f'{HUB}/stock/data/px/{t}.json'
    if not os.path.exists(p): return None
    j = json.load(open(p)); d = D(iso(j['d0'])); ds = [d.isoformat()]
    for k in j['dd']: d += dt.timedelta(days=k); ds.append(d.isoformat())
    return {'d': ds[:len(j['c'])], 'c': j['c'], 'sh': [(iso(a), b) for a, b in j.get('sh') or []], 'dv': [(iso(a), b) for a, b in j.get('dv') or []]}

def close(t, d=None):
    import bisect
    p = px(t)
    if not p: return None
    i = (bisect.bisect_right(p['d'], d) if d else len(p['d'])) - 1
    return (p['d'][i], p['c'][i]) if i >= 0 else None

@functools.lru_cache(None)
def basis():
    """최근 분기를 같은 기준으로 다시 맞춘 값(basis.py). 풀에 새 것이 있으면 그것, 없으면 앱에 담아 둔 것."""
    o = {}
    for p in (os.path.dirname(os.path.abspath(__file__)) + '/basis.json', HUB + '/stock/data/fund/US_BASIS.json'):
        try: j = json.load(open(p))['t']
        except Exception: continue
        for t, x in j.items():
            if t not in o or x['at'] >= o[t]['at']: o[t] = x
    return o

def _same(t, R, asof):
    """처음 낸 값과 다시 낸 값이 섞이지 않게: 최근 분기의 매출·영업이익·매출총이익을 같은 기준 값으로 바꾼다.
    old = 옛 기준만 있는 분기, mix = 같은 기준 값을 만들 수 없는 분기, seen = 원자료와 맞춰 본 분기."""
    b = _ex(t)['b'] if t in extra() else basis().get(t)
    if not b or (asof and asof < b['at']): return
    E = sorted(b['q'])
    if R and _gap(E[-1], R[-1]['end']) > 400: return   # 오래전에 쓰기를 멈춘 매출 항목이 골라진 것(DTE는 2018년에 끝난 항목). 견줄 최근 분기가 없다
    for r in R:
        if r.get('gap') or r['filed'] > b['at']: continue
        if r['end'] < E[0]: r['old'] = bool(b['brk']); continue
        e = next((x for x in E if abs(_gap(x, r['end'])) <= 10), None); r['seen'] = True
        if e is None: r['mix'] = True; continue
        v = b['q'][e]; r['old'] = bool(v[3])
        for k, x in zip(('rev', 'oi', 'gp'), v):
            if r[k] is not None and x is not None and abs(x - r[k]) > .01 * abs(r[k]): r.setdefault('was', {})[k] = r[k]; r[k] = x
            elif k == 'oi' and x is None and r[k] is not None and 'rev' in r.get('was', {}): r[k] = None

def _gap(a, b): return (D(b) - D(a)).days

# 액면분할: (기준일, 배수). 2026년 이후는 자료에서 스스로 찾는다(_auto).
SPLIT = {'AAPL': [('2014-06-09', 7), ('2020-08-31', 4)], 'NVDA': [('2021-07-20', 4), ('2024-06-10', 10)], 'TSLA': [('2020-08-31', 5), ('2022-08-25', 3)], 'AMZN': [('2022-06-06', 20)],
         'ANET': [('2021-11-18', 4), ('2024-12-04', 4)], 'APH': [('2014-10-10', 2), ('2021-03-05', 2), ('2024-06-12', 2)], 'AVGO': [('2024-07-15', 10)], 'CMCSA': [('2017-02-21', 2)], 'CRM': [('2013-04-18', 4)],
         'EOG': [('2014-04-01', 2)], 'FTNT': [('2022-06-23', 5)], 'GE': [('2021-08-02', 1 / 8)], 'GILD': [('2013-01-28', 2)], 'GOOGL': [('2014-04-03', 2), ('2022-07-18', 20)], 'ISRG': [('2017-10-06', 3), ('2021-10-05', 3)],
         'KO': [('2012-08-13', 2)], 'LRCX': [('2024-10-03', 10)], 'MA': [('2014-01-22', 10)], 'MSTR': [('2024-08-08', 10)], 'NEE': [('2020-10-27', 4)], 'NFLX': [('2015-07-15', 7), ('2025-11-17', 10)],
         'NKE': [('2012-12-26', 2), ('2015-12-24', 2)], 'NOW': [('2025-12-18', 5)], 'OKE': [('2012-06-04', 2)], 'PANW': [('2022-09-14', 3), ('2024-12-16', 2)], 'SBUX': [('2015-04-09', 2)], 'SMCI': [('2024-10-01', 10)],
         'UNP': [('2014-06-09', 2)], 'WMT': [('2024-02-26', 3)], 'FCX': [('2011-02-02', 2)], 'DHR': [('2010-06-11', 2)], 'C': [('2011-05-09', 1 / 10)], 'COHR': [('2011-06-27', 2)], 'DUK': [('2012-07-03', 1 / 3)], 'ETN': [('2011-03-01', 2)]}

def rows(t, asof=None, fix=True):
    """그날까지 공시된 분기 줄. sh = 순이익÷희석 EPS로 되돌린 희석 주식 수(오늘 기준 분할 반영).
    빠진 분기는 빈 줄로 채워 '네 줄 앞 = 1년 전'이 언제나 맞게 한다."""
    if t in extra():
        j = _ex(t); R = _twins([dict(zip(j['cols'], x)) for x in j['rows']])
        if fix: _same(t, R, asof)
        _annual_fix(R); _fixed(t, R, asof); R = [r for r in R if asof is None or r['filed'] <= asof]
        while R and R[-1].get('gap'): R.pop()
        _cash(t, R, asof); _capex_real(t, R); _capex_fill(R); _impair(t, R, asof); _oneoff(R); return R
    f = fund()['t'].get(t)
    if not f: return []
    R = []
    for x in f['q']:
        r = dict(zip(COL, [iso(x[0]), iso(x[1])] + x[2:]))
        lag = _gap(r['end'], r['filed'])
        if lag > 120:  # 이듬해 비교 표에서 온 값: 실제로는 분기 끝 두 달 안에 발표됐다. 재생할 때는 60일 뒤로 본다
            r['filed_src'] = r['filed']; r['filed'] = (D(r['end']) + dt.timedelta(days=60)).isoformat()
        while R and _gap(R[-1]['end'], r['end']) > 126:
            e = (D(R[-1]['end']) + dt.timedelta(days=91)).isoformat(); R.append({c: None for c in COL} | dict(end=e, filed=r['filed'], gap=True))
        R.append(r)
    raw = [abs(r['ni'] / r['eps']) if r['ni'] and r['eps'] and abs(r['eps']) >= 0.05 else None for r in R]
    p = px(t); ref = p['sh'][-1][1] if p and p['sh'] else None; out = [None] * len(R); sp = list(SPLIT.get(t, [])); late = _late_split(t, p)
    auto = 1.0
    for i in range(len(R) - 1, -1, -1):
        if raw[i] is None: continue
        S = [k for d, k in sp if d > R[i]['end']]; cand = {1.0}
        for k in S: cand |= {c * k for c in cand}
        if ref and R[i]['end'] >= '2025-12-01':  # 표가 만들어진 뒤의 새 분할: 배수가 뚜렷하고 자기자본은 그대로일 때만
            k = ref / (raw[i] * auto); z = min(AUTO, key=lambda s: abs(k / s - 1)); q1 = R[i + 1]['eq'] if i + 1 < len(R) else None
            if (k > 1.8 or k < .6) and abs(k / z - 1) < .12 and _confirm(raw, i, auto * z, ref) and (not q1 or not R[i]['eq'] or .6 < q1 / R[i]['eq'] < 1.8): auto *= z
        x = min((raw[i] * c * auto for c in cand), key=lambda v: abs(math.log(v / ref))) if ref else raw[i] * auto
        ok = ref is None or .6 < x / ref < 1.67
        if not ok and .3 < x / ref < 3:  # 합병처럼 진짜로 늘어난 경우: 그 앞 분기들도 같은 수준이면 받아들인다
            v = [raw[k] * c * auto for k in range(max(0, i - 4), i) if raw[k] for c in cand]; ok = sum(.8 < a / x < 1.25 for a in v) >= 2
        if ok: out[i] = x; ref = x
    for i, r in enumerate(R):
        r['sh'] = out[i]
        if r['sh'] is None:
            nb = [out[k] for k in range(max(0, i - 2), min(len(R), i + 3)) if out[k]]
            r['sh'] = st.median(nb) if nb else None
        if r['sh'] is None and p and p['sh'] and r['end'] >= p['sh'][0][0]:
            r['sh'] = max((x for x in p['sh'] if x[0] <= r['end']), key=lambda x: x[0])[1]
        if r['sh'] and late > 1: r['sh'] *= late
    if fix: _same(t, R, asof)
    _annual_fix(R); _fixed(t, R, asof); R = [r for r in R if asof is None or r['filed'] <= asof]
    while R and R[-1].get('gap'): R.pop()
    _cash(t, R, asof); _capex_real(t, R); _capex_fill(R); _impair(t, R, asof); _oneoff(R)
    return R

AUTO = (1 / 10, 1 / 8, 1 / 5, 1 / 4, 1 / 3, 1 / 2, 2, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 30, 50)

_J = lambda n: {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), n))).items() if k[0] != '_'}
CASH, IMPAIR = _J('fix_cash.json'), _J('impair.json')

def _cash(t, R, asof=None):
    """SEC 묶음 자료에서 빈 현금흐름 칸을 공시 값으로 채운다(fix_cash.json). 이미 값이 있는 칸은 건드리지 않는다."""
    for r in R:
        for c, x in CASH.get(t, {}).get(r['end'], {}).items():
            if r[c] is None and (asof is None or asof >= x[1]): r[c] = float(x[0])

def _impair(t, R, asof=None):
    """공시로 확인한 영업권과 무형자산의 손상차손(impair.json). 어림(_oneoff)으로 평소 이익률을 짐작하지 않고 그 금액만 되돌린다.
    세 해 동안 매출의 1%가 넘는 손상이 여섯 분기 이상 되풀이된 회사(화이자)는 평소의 비용으로 보고 되돌리지 않는다. 작은 손상 하나로 셈이 뒤집히지 않게 금액도 함께 본다. 인수한 연구개발비도 되돌리지 않으며, 그것이 섞인 분기는 어림에 맡긴다."""
    X = {q: x for q, x in IMPAIR.get(t, {}).items() if any(x.get(k) for k in ('gw', 'ia', 'oi')) and (asof is None or asof >= x['filed'])}
    big = [r for r in R[-12:] if r['rev'] and (x := X.get(r['end'])) and x.get('gw', 0) + x.get('ia', 0) > .01 * r['rev']]
    if len(big) >= 6: return   # 되풀이를 셀 때는 인수한 연구개발비가 섞인 분기도 센다(먼저 빼면 화이자가 한 분기만 남아 이 규칙에 걸리지 않는다)
    X = {q: x for q, x in X.items() if not x.get('rd')}
    for r in R:
        x = X.get(r['end'])
        if x: r['imp'] = dict(oi=x['oi'], ni=x['ni']) if 'oi' in x else dict(oi=x.get('gw', 0) + x.get('ia', 0), ni=x.get('gw', 0) + .79 * x.get('ia', 0))   # 영업권은 세금을 줄여 주지 않고, 무형자산은 세율 21%로 본다

def _capex_real(t, R):
    import capex; capex.fill(t, R)

def _capex_fill(R):
    """설비투자 칸이 빈 회사: 마지막으로 알려진 1년의 '설비투자 ÷ 매출'로 어림하고 표시해 둔다."""
    rt = None
    for i, r in enumerate(R):
        r['capex_est'] = False
        if r['capex'] is not None and r['rev']: 
            v = [abs(x['capex']) / x['rev'] for x in R[max(0, i - 3):i + 1] if x['capex'] is not None and not x['capex_est'] and x['rev']]
            rt = st.mean(v) if v else rt
        elif rt is not None and r['rev']: r['capex'] = rt * r['rev']; r['capex_est'] = True

def _late_split(t, p):
    """최근 액면분할이 주가에는 반영됐는데 주식 수에는 아직인 경우: 다른 원천(핀비즈 시가총액)과 견줘 정수배로 어긋나면 고친다."""
    f = profile().get(t) or {}
    if not p or not p['sh'] or not f.get('mcap') or not f.get('asof') or t == 'BRK-B': return 1
    c = close(t, f['asof'])
    if not c or (D(f['asof']) - D(c[0])).days > 7: return 1
    k = f['mcap'] * 1e6 / (p['sh'][-1][1] * c[1]); b = min(SPLITS, key=lambda s: abs(k / s - 1))
    return b if k > 1.8 and abs(k / b - 1) < .1 else 1

FIX = {k: v for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fix.json'))).items()}; FIX.pop('_'); REV_OK = FIX.pop('_rev_ok')
for _t, _q in _J('fix_rev.json').items():   # 총매출로 바로잡은 11곳과 이리 인뎀니티의 주식 수. 같은 칸이 fix.json에 있으면 그것이 먼저
    for _e, _x in _q.items(): FIX.setdefault(_t, {})[_e] = _x | FIX.get(_t, {}).get(_e, {})

def _fixed(t, R, asof=None):
    """공시 원문과 견줘 틀린 것이 확인된 칸(fix.json)을 바로잡는다. 그 값이 공시되기 전 날짜를 재생할 때는 건드리지 않는다."""
    for r in R:
        X = {c: x for c, x in FIX.get(t, {}).get(r['end'], {}).items() if asof is None or asof >= x[1]}
        if not X: continue
        near = lambda a, b: a is not None and b is not None and abs(a - b) <= .01 * abs(b); hole = r.get('gap')
        # 고칠 때 들어 있던 값(raw)과 지금 값이 다르면 회사가 다시 공시한 것이다. 옛 값으로 덮지 않고, 매출이면 기준이 섞인 분기로 표시해 답을 멈춘다
        moved = {c for c, x in X.items() if c not in ('end', 'gap', 'mix', 'seen', 'filed') and t not in REV_OK and not hole and r[c] is not None and not near(r[c], x[0]) and not any(near(r[c], w) for w in (x[3] if len(x) > 3 else []))}
        w = X.get('mix'); known = w and (len(w) < 4 or any(near(r['rev'], k) for k in w[3]) or 'rev' in X and near(r['rev'], X['rev'][0])) and 'rev' not in moved
        for c, x in X.items():
            if c in moved or c == 'mix' and not (known or hole): continue
            if c in ('end', 'gap', 'seen', 'filed') and not hole and len(x) < 4: continue
            r[c] = x[0]
        if 'rev' in moved: r['mix'] = True

def _twins(R):
    """끝날이 열흘 안쪽인 두 줄은 같은 분기를 두 날짜로 적은 것(워터스, 앰코). 남겨 두면 '네 줄 앞 = 1년 전'이 어긋난다. 매출이 있는 줄, 둘 다 있으면 뒤의 줄을 남긴다."""
    o = []
    for r in R:
        if o and _gap(o[-1]['end'], r['end']) <= 10:
            if r['rev'] is not None or o[-1]['rev'] is None: o[-1] = r
        else: o.append(r)
    return o

def _annual_fix(R):
    """4분기 칸에 연간 합계가 들어온 경우 앞 세 분기를 뺀다(예: 오라클 FY2021·22)."""
    for i in range(4, len(R)):
        v = [R[k]['rev'] for k in (i - 4, i - 3, i - 2, i - 1)]
        if not R[i]['rev'] or not all(v) or min(v) <= 0: continue
        if i + 1 < len(R) and (R[i + 1]['rev'] or 9e99) > .5 * R[i]['rev']: continue
        if R[i]['rev'] > 2.6 * max(v) and abs(R[i]['rev'] / (sum(v[1:]) + v[-1]) - 1) < .15:
            for c in ('rev', 'oi', 'ni', 'gp', 'cfo', 'capex'):
                w = [R[k][c] for k in (i - 3, i - 2, i - 1)]
                if R[i][c] is not None and None not in w and (c == 'rev' or abs(R[i][c]) > 1.8 * max(abs(x) for x in w)): R[i][c] -= sum(w)
            R[i]['fixed'] = True

GUESS = True   # engine.py가 어림 없이도 같은 답인지 볼 때만 잠시 끈다
def _oneoff(R):
    """한 분기만 이익률이 크게 튄 경우(인수한 연구개발비 상각, 사업 매각 이익 등) 평소 이익률로 바꾼 값을 따로 둔다. 원래 값은 그대로 남긴다.
    해마다 같은 분기에 튀는 계절성(예: 인튜이트 세금 철)이나 몇 분기 이어지는 변화는 일회성으로 보지 않는다."""
    for c in ('oi', 'ni'):
        V = [None if r[c] is None else r[c] + (r.get('imp') or {}).get(c, 0) for r in R]; M = [v / r['rev'] if v is not None and r['rev'] and r['rev'] > 0 else None for v, r in zip(V, R)]
        for i, r in enumerate(R):
            r[c + '_a'] = V[i]
            if r.get('imp') and r[c] is not None:   # 금액을 아는 분기는 그만큼만 되돌리고 더 다듬지 않는다
                if r['imp'][c] > .1 * max(abs(V[i]), 1): r.setdefault('odd', {})[c] = -r['imp'][c]   # 매출이 아니라 그 분기의 평소 이익에 견준다
                continue
            h = [R[k][c + '_a'] / R[k]['rev'] for k in range(max(0, i - 12), i) if M[k] is not None]
            if M[i] is None or len(h) < 6: continue
            m = st.median(h); mad = st.median(abs(x - m) for x in h); d = M[i] - m
            near = [M[k] - m for k in (i - 1, i + 1, i - 4) if 0 <= k < len(R) and M[k] is not None]
            if abs(d) > max(.15, 6 * mad) and not any(x * d > 0 and abs(x) > .35 * abs(d) for x in near):
                r.setdefault('odd', {})[c] = r[c] - m * r['rev']; r.setdefault('guess', set()).add(c + '_a')
                if GUESS: r[c + '_a'] = m * r['rev']

def _confirm(raw, i, f, ref):
    v = [raw[k] * f for k in range(max(0, i - 3), i + 1) if raw[k]]
    return sum(1 for x in v if 0.7 < x / ref < 1.45) >= max(1, len(v) - 1)

def cards(t, asof=None):
    o = []
    for p in sorted(glob.glob(f'{LEDGER}/radar/cards_api/20*-{t}.json')):
        if os.path.basename(p)[11:-5] != t: continue
        j = json.load(open(p))
        if asof is None or j['call_date'] <= asof: o.append(j)
    return o

def next_earn(t, today):
    o = []
    for n in ('earnings_cal.json', 'earnings_cal_ahead.json'):
        try: j = json.load(open(f'{HUB}/core/data/{n}'))
        except Exception: continue
        c = j.get('cols'); 
        for r in j.get('rows', []):
            x = dict(zip(c, r)) if c else r
            if x.get('symbol') == t and x['date'] >= today: o.append(x['date'])
    return min(o) if o else None

SAME = {'GOOG': 'GOOGL', 'BRK-A': 'BRK-B', 'FOX': 'FOXA', 'NWS': 'NWSA'}   # 같은 회사의 다른 주식은 하나로 센다
def sets():
    """나스닥100, S&P500, 시총 50위 구성(타점이 날마다 만드는 공용 파일). 없으면 None이고 화면은 거르개를 숨긴다."""
    p = os.environ.get('MEMBERS') or HUB + '/ta/data/members.json'
    if not os.path.exists(p): return None
    j = json.load(open(p)); s = set(j.get('sp500') or []); at = (j.get('source') or {}).get('sp500') or j['asof']; q = HUB + '/core/pb/sp500.json'
    if s and os.path.exists(q):   # 공용 명부 뒤에 있은 편입과 제외. 석스 콜과 같은 파일을 쓴다
        m = json.load(open(q))
        for c in m['changes']:
            if at <= c['date']: s = s - set(c['out']) | set(c['in'])
        at = max(at, m['checked'])
    j['sp500'] = sorted(s)
    return dict(asof=j['asof'], sp_asof=at, **{k: list(dict.fromkeys(SAME.get(t, t) for t in j[k])) for k in ('ndx100', 'sp500', 'top50') if j.get(k)})

def screen():
    """화면과 순위에 올리는 회사: 지금의 S&P 500(석스님 결정 2026-12-22). 나스닥100과 시총 50위도 그 안에서만 고른다. (회사 목록, 거르개)"""
    s = sets(); S = set((s or {}).get('sp500') or [])
    if len(S) < 480: raise SystemExit(f'S&P 500 명부가 {len(S)}곳뿐이라 화면을 만들지 않습니다(지난 화면이 남습니다)')
    return [t for t in names() if t in S], dict(s, **{k: [t for t in s[k] if t in S] for k in ('ndx100', 'top50') if s.get(k)})
