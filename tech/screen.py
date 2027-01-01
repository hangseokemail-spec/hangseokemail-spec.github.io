#!/usr/bin/env python3
"""조건으로 고르기(tech/screen.html)의 표. 회사마다 한 줄. 이미 있는 자료만 읽고 바깥에 묻지 않는다. AI를 부르지 않는다.
  python3 tech/screen.py [--book 폴더] [--put 폴더]
석스님만 보시는 표라(1/1 17:01) 공개 저장소에 두지 않는다. 표(table.json), 묶음(sets.json), 묶음의 지난 성적(past.json)은 비공개 장부 future/signal/screen에 있다(--book, 안 적으면 옆에 받아 둔 seoks-ledger).
--put은 서버가 잠금 API의 자료 폴더에 한 벌 더 놓는 자리. 서버 작업 tech-screen이 주가(tech-build)나 재무(earn-days)가 바뀐 뒤 돈다.

- 주가, 이평선, RSI, 거래량: tech/data/t/<티커>.json
- 재무: core/data/fin.json(SEC 10-Q, 10-K). 발표한 날의 빠른 숫자: core/data/fin_quick.json. 회사가 준 다음 분기 전망: core/data/fin_next.json
- 이익 예상: core/data/yf_est*.json. 시가총액: 공동 회사 표의 값을 그날부터 오늘까지의 주가로 옮긴 것
- 없는 값은 null. 조건을 걸면 빠지고, 화면이 몇 곳이 비었는지 말한다
"""
import datetime as dt, json, math, os, statistics as st, sys
import sector
HERE = sector.HERE
HUB = os.path.dirname(HERE)      # 서버에서도 지금 돌고 있는 이 사본을 읽는다. RUNNER_HUB는 다른 사본이라 방금 셈한 재무와 주가가 아직 없다(1/1에 새 재무가 표에 안 실린 까닭)
sys.path.insert(0, os.path.join(HUB, 'core', 'data'))
import fin_quick  # noqa: E402

SKIP = {'SPY', 'QQQ', 'ANT', 'PSTG', 'BRK-A', 'GOOG', 'FOX', 'NWS'}                # 주식이 두 가지인 회사는 하나만

NOGROSS = {'의료 보험', '건강보험', '약국', '의약품 유통', '병원·의료시설'}      # 원가 줄이 비용의 일부뿐인 업종


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


BOOK = os.path.abspath(arg('--book', os.path.join(HUB, '..', 'seoks-ledger', 'future', 'signal', 'screen')))


def jl(*p, d=None):      # 절대 경로(BOOK)를 주면 그대로 읽는다
    try:
        with open(os.path.join(HUB, *p), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def r(v, n=1):
    return None if v is None or not math.isfinite(v) else round(v, n) if n else int(round(v))


def pct(a, b):
    """b에서 a로 몇 % 바뀌었나. 밑이 0 이하면 %가 뜻이 없어 비운다"""
    return (a / b - 1) * 100 if a is not None and b is not None and b > 0 else None


def div(a, b):
    return a / b if a is not None and b else None


def price(o, spy):
    """주가와 차트 칸"""
    d, w = o['d'], o['w']
    c, h, l, v, n = d['c'], d['h'], d['l'], d['v'], len(d['c'])
    px, ago = c[-1], lambda k: pct(px, c[-1 - k]) if n > k else None
    y0 = next((i for i, t in enumerate(d['t']) if t[:4] == d['t'][-1][:4]), 0)
    day = [c[i] / c[i - 1] - 1 for i in range(max(1, n - 20), n)]
    a20 = sum(c[-20:]) / 20 if n >= 20 else None
    tr = [max(h[i], c[i - 1]) - min(l[i], c[i - 1]) for i in range(max(1, n - 14), n)]
    m50, m200 = d['a'], d['b']
    def crossed(f, k=20):
        """며칠 전에 위로 올라섰나(음수면 아래로). k일 안의 것만"""
        for i in range(n - 1, max(0, n - 1 - k), -1):
            a, b = f(i), f(i - 1)
            if a is None or b is None:
                return None
            if (a > 0) != (b > 0):
                return (n - i) * (1 if a > 0 else -1)
        return 0                                          # 넘은 적 없음. 자료가 모자란 것(None)과 나눈다
    sw = dict(zip(spy['w']['t'], spy['w']['c']))
    wk = [(w['c'][i] / w['c'][i - 1] - 1, sw[w['t'][i]] / sw[w['t'][i - 1]] - 1) for i in range(1, len(w['t'])) if w['t'][i] in sw and w['t'][i - 1] in sw]
    beta = None
    if len(wk) >= 100:
        mx, my = st.fmean(x[1] for x in wk), st.fmean(x[0] for x in wk)
        beta = sum((a - my) * (b - mx) for a, b in wk) / sum((b - mx) ** 2 for _, b in wk)
    hw = max(x for x in w['h'] if x)
    av = st.fmean(v[-64:-1]) if n > 64 else None
    return {'px': px, 'chg': o['chg'], 'w1': r(ago(5)), 'm1': r(ago(21)), 'm3': r(ago(63)), 'm6': r(ago(126)), 'y1': r(ago(n - 1)) if n >= 250 else None,
            'ytd': r(pct(px, c[y0 - 1])) if y0 else None, 'rs3': r(o['rel']['r3']) if o.get('rel') else None,
            'hip': r(o['hip']), 'lop': r(o['lop']), 'h5': r(pct(px, hw)) if len(w['t']) >= 250 else None,
            'd20': r(pct(px, a20)), 'd50': r(pct(px, m50[-1])), 'd200': r(pct(px, m200[-1])),
            'x200': crossed(lambda i: None if not m200[i] else c[i] - m200[i]), 'gx': crossed(lambda i: None if not m50[i] or not m200[i] else m50[i] - m200[i], 60),
            'rsi': r(d['i']['r'][-1], 0), 'rv': r(div(v[-1], av), 2), 'usd': r(st.fmean(x * y for x, y in zip(c[-20:], v[-20:])) / 1e6, 0) if n >= 20 else None,
            'vol': r(st.pstdev(day) * 100, 1) if len(day) > 5 else None, 'atr': r(st.fmean(tr) / px * 100, 1), 'beta': r(beta, 2), 'gapo': r(pct(d['o'][-1], c[-2])),
            'nh': max((k for k in (20, 50, n if n >= 250 else 0) if k and h[-1] >= max(h[-k:])), default=0), 'nl': max((k for k in (20, 50, n if n >= 250 else 0) if k and l[-1] <= min(l[-k:])), default=0),
            'tt': sum(bool(x[1]) for x in o['tt']) if o.get('tt') else None,
            'er1': o['er']['p'][-1][3] if (o.get('er') or {}).get('p') else None}


def year(c, n=52):
    """표의 작은 선. 1년 종가를 52점으로 줄여 한 점을 글자 하나(0에서 40)로 적는다"""
    c = c[-252:]
    if len(c) < 60:
        return None
    s = [c[round(i * (len(c) - 1) / (n - 1))] for i in range(n)]
    lo, hi = min(s), max(s)
    return ''.join(chr(48 + round((x - lo) / ((hi - lo) or 1) * 40)) for x in s)


def split(f, d, was, p):
    """보고서 접수일의 종가를 적어 두고, 나중에 그날 종가가 통째로 바뀌어 있으면 그 사이에 주식을 쪼갠 것이다(차트는 쪼갠 뒤 값으로 고쳐 온다)"""
    at = lambda day: next((d['c'][k] for k in range(len(d['t']) - 1, -1, -1) if d['t'][k] <= day), None)
    now = at(f['filed'])
    if was and was[0] == f['filed']:
        was = was[1]
    elif p.get('pe') and p.get('eps') and p['eps'] > 0 and (p.get('asof') or '') >= f['filed'] and at(p['asof']) and now:
        k = p['pe'] * p['eps'] / at(p['asof'])            # 처음 볼 때는 공동 회사 표를 적은 날의 주가와 견준다
        was = now * k if k > 1.4 or k < .6 else now
    else:
        was = now
    k = was / now if was and now else 1
    k = round(k) if k > 1.4 and abs(k / round(k) - 1) < .06 else k
    if .7 < k < 1.4:
        return f, [f['filed'], now]
    f = {**f, **{x: f[x] / k for x in ('eps', 'eps_1', 'eps_q', 'eps_q1', 'dps') if f.get(x) is not None}, **{x: f[x] * k for x in ('sh', 'sh_1') if f.get(x)}}
    return f, [f['filed'], round(was, 2)]


def payout(f, p, px, at, n):
    """한 해 배당(주당, 달러). 배당이 없으면 0, 모르면 None. 보고서의 주당 값과 나간 돈을 주식 수로 나눈 값 가운데 회사 표의 배당률과 맞는 것을 쓰고,
    둘 다 어긋나면(한 번뿐인 배당, 다른 주주 몫, 잘못 적은 칸) 회사 표의 값을 쓴다"""
    c = [x for x in (f.get('dps'), div(f.get('divp'), n)) if x]
    if p:                                                 # 회사 표에 있는 곳
        if not p.get('div_yield') or not at:
            return 0 if not p.get('div_yield') and not f.get('dps') else c[0] if c else None
        w = p['div_yield'] / 100 * at
        return min((x for x in c if .74 < x / w < 1.35), key=lambda x: abs(x / w - 1), default=w if w <= .12 * px else c[0] if c else None)      # 12%가 넘으면 회사 표가 틀렸을 때가 많다
    return c[0] if c else 0 if f.get('nodiv') else None


def money(f, px, cap, e, dps):
    """재무 칸. f는 fin.json 한 줄, cap은 백만 달러"""
    g = f.get
    mix = g('mix')                                        # 사업을 떼어 낸 회사는 네 분기 합에 옛 기준이 섞여 한 분기 값만 쓴다
    eps, eq, debt = g('eps'), g('eq'), g('debt')
    cash = g('cash') + (g('sti') or 0) if g('cash') is not None else None
    fcf = g('cfo') - g('capex') if None not in (g('cfo'), g('capex')) else None
    ebitda = g('op') + g('da') if None not in (g('op'), g('da')) else None
    ev = cap + debt - cash if cap and None not in (debt, cash) else None
    m = lambda k, z='': r(div(g(k + z), g('rev' + z)) * 100) if g(k + z) is not None and (g('rev' + z) or 0) > 0 else None
    ttm = (lambda k: m(k, '_q')) if mix else m
    pe = px / eps if eps and eps > 0 else cap / g('net') if cap and eps is None and (g('net') or 0) > 0 else None
    inv = debt + eq - cash if None not in (debt, eq, cash) else 0
    o = {'pe': r(pe), 'loss': None if eps is None and g('net') is None else 1 if (eps if eps is not None else g('net')) < 0 else 0, 'ps': r(div(cap, g('rev')), 2) if (g('rev') or 0) > 0 else None,
         'pb': r(div(cap, eq), 2) if (eq or 0) > 0 else None, 'pfcf': r(cap / fcf) if cap and fcf and fcf > 0 else None, 'fcfy': r(div(fcf, cap) * 100) if fcf is not None and cap else None,
         'eve': r(ev / ebitda) if ev and ebitda and ebitda > 0 else None, 'evs': r(ev / g('rev'), 2) if ev and (g('rev') or 0) > 0 else None,
         'sq': r(pct(g('rev_q'), g('rev_q1'))), 'sy': None if mix else r(pct(g('rev'), g('rev_1'))), 's3': None if mix else g('rev3'),
         'eq1': r(pct(g('eps_q'), g('eps_q1'))), 'ey': None if mix else r(pct(eps, g('eps_1'))), 'turn': None if None in (g('net_q'), g('net_q1')) else 1 if g('net_q') > 0 > g('net_q1') else 0,
         'gm': ttm('gross'), 'om': ttm('op'), 'nm': ttm('net'), 'gmd': None, 'omd': None, 'omq': m('op', '_q'), 'nmq': m('net', '_q'),
         'roe': r(div(g('net'), eq) * 100) if (eq or 0) > 0 and g('net') is not None else None, 'roa': r(div(g('net'), g('assets')) * 100) if g('net') is not None and g('assets') else None,
         'roic': r(min(g('op') * .79 / inv * 100, 300) if inv > 0 else 300 if g('op') > 0 else None) if None not in (g('op'), debt, eq, cash) else None,      # 현금이 거의 전부인 곳은 수백 %로 튀어 300에서 끊는다
         'cr': r(div(g('ca'), g('cl')), 2) if g('ca') is not None else None, 'qr': r(div(g('ca') - (g('inv') or 0), g('cl')), 2) if g('ca') is not None and not g('noinv') else None,
         'de': r(div(debt, eq), 2) if debt is not None and (eq or 0) > 0 else None, 'netc': None if None in (debt, cash) else 1 if cash > debt else 0,
         'ic': r(min(g('op') / g('int'), 999)) if g('op') is not None and (g('int') or 0) > 0 else None,
         'dy': r(dps / px * 100, 2) if dps is not None else None, 'po': r(dps / eps * 100, 0) if dps and eps and eps > 0 else None,
         'shd': r(pct(g('sh'), g('sh_1'))), 'end': f['end'], 'quick': f.get('quick')}
    for k, a in (('gmd', 'gross'), ('omd', 'op')):
        x, y = m(a, '_q'), m(a, '_q1')
        o[k] = r(x - y) if None not in (x, y) else None
    return o


def expect(x, px, usd):
    """이익 예상. 다음 회계연도 주당순이익"""
    q = (x.get('eps_trend') or {}).get('+1y') or {}
    a, b = q.get('90daysAgo'), q.get('current')
    v = (x.get('eps_revisions') or {}).get('+1y') or {}
    d = x.get('derived') or {}
    up, dn = v.get('upLast30days') or 0, v.get('downLast30days') or 0
    eg = r(d.get('egt')) if d.get('egt') is not None else None
    fpe = r(px / b) if b and b > 0 and usd else None
    return {'fpe': fpe, 'eg': eg, 'peg': r(fpe / eg, 2) if fpe and eg and eg > 0 else None, 'e90': r(pct(b, a)) if a and a >= .5 else None,
            'rev': r((up - dn) / (up + dn) * 100, 0) if up + dn >= 3 else None, 'tgt': r(pct(d.get('tgt'), px)) if d.get('tgt') and usd else None, 'an': d.get('n')}


def coming(x, f, e):
    """다음 분기 이익률. 회사가 준 값(ng), 그 매출과 주당 이익으로 우리가 셈한 순이익률(nx), 시장 예상(nmk)을 따로 둔다. x는 fin_next.json 한 줄.
    견주는 쪽은 같은 발표에 적힌 지난 분기 값이다. 회사가 말하는 이익률은 한 번뿐인 비용을 뺀 것이 많아 회계 기준과 바로 견주면 틀린다"""
    o, a = {}, (x or {}).get('act') or {}
    mid = lambda v: sum(v) / 2
    if x:
        for k in ('om', 'gm'):
            was, soft = a.get(k), False
            if was is None and k == 'gm' and f.get('gross_q') is not None and f.get('rev_q'):
                was, soft = f['gross_q'] / f['rev_q'] * 100, True      # 매출총이익률은 회계 값으로도 견주되, 기준 차이로 볼 만한 1%p 안쪽은 비운다
            if x.get(k) and 'ng' not in o:
                o['ng'], o['ngk'], o['ngd'] = r(mid(x[k])), k, r(mid(x[k]) - was) if was is not None and not (soft and abs(mid(x[k]) - was) < 1) else None
        if x.get('rev') and x.get('eps') and f.get('sh'):
            o['nx'] = r(mid(x['eps']) * f['sh'] / mid(x['rev']) * 100)
            if a.get('rev') and a.get('eps'):
                o['nxd'] = r(o['nx'] - a['eps'] * f['sh'] / a['rev'] * 100)
        if x.get('rev') and a.get('rev'):
            o['ngr'] = r(pct(mid(x['rev']), a['rev']))
    est, rv = (((e or {}).get(k) or {}) for k in ('earnings_estimate', 'revenue_estimate'))
    if (est.get('0q') or {}).get('avg') and (rv.get('0q') or {}).get('avg') and f.get('sh'):
        o['nmk'] = r(est['0q']['avg'] * f['sh'] * 1e6 / rv['0q']['avg'] * 100)
    return o


def sets(rows):
    """묶음마다 오늘 걸린 곳(in)과, 값이 비어 걸리는지 알 수 없는 곳(un)"""
    o = {'in': {}, 'un': {}, 'f': {}}
    for b in jl(BOOK, 'sets.json')['sets']:
        o['f'][b['id']] = b['f']
        o['in'][b['id']] = []
        for x in rows:
            v = [(x.get(k), lo, hi) for k, lo, hi in b['f']]
            k = 'un' if any(a is None for a, _, _ in v) else 'in' if all((lo is None or a >= lo) and (hi is None or a <= hi) for a, lo, hi in v) else None
            if k:
                o[k].setdefault(b['id'], []).append(x['t'])
    return o


def fresh(rows, asof, old):
    """바로 앞 거래일에는 안 걸렸다가 오늘 걸린 곳. 앞날에 표에 없었거나 값이 비었던 회사는 새로 든 것이 아니라 자료가 찬 것이라 뺀다.
    같은 날 다시 돌려도 견주는 앞날은 그대로다"""
    day = {'asof': asof, 'all': [x['t'] for x in rows], **sets(rows)}
    was = old.get('day') or {}
    was = (was if was.get('asof', '9') < asof else was.get('was')) or None
    if was:
        was = {k: v for k, v in was.items() if k != 'was'}
        known = set(was['all'])
        new = {b: [t for t in ts if t in known and t not in was['in'].get(b, []) and t not in was['un'].get(b, [])] for b, ts in day['in'].items() if b in was['in'] and was.get('f', day['f']).get(b) == day['f'][b]}     # 묶음의 조건을 고친 날은 그 묶음을 쉰다
        day['was'] = was
        return day, {'from': was['asof'], 'by': {b: ts for b, ts in new.items() if ts}}
    return day, None


TWO = {'GOOGL', 'FOXA', 'NWSA', 'BRK-B', 'BF-B', 'LEN', 'HEI', 'UHAL'}     # 주식 종류가 둘 이상 상장된 곳은 전체 주식과 견줄 수 없어 공매도 비율을 비운다


def put(p, s):
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        f.write(s)
    os.replace(p + '.tmp', p)


def build():
    ix = jl('tech', 'data', 'index.json')
    sec, cap = sector.book()
    P = jl('core', 'data', 'companies', 'us_profile.json')
    i = {c: k for k, c in enumerate(P['cols'])}
    prof = {x[0]: {c: x[k] for c, k in i.items()} for x in P['rows']}
    F = fin_quick.merge(HUB)
    N = (jl('core', 'data', 'fin_next.json') or {}).get('by', {})
    E = {**(jl('core', 'data', 'yf_est_sp500.json') or {}).get('data', {}), **(jl('core', 'data', 'yf_est.json') or {}).get('data', {})}
    ccy = {t: x.get('ccy') for t, x in (jl('core', 'radar', 'yf_fin.json') or {}).get('by', {}).items()}
    ins = (jl('core', 'data', 'insider_board.json') or {}).get('syms', {})
    av = (jl('core', 'data', 'analyst_view.json') or {}).get('data', {})
    with open(os.path.join(HUB, 'chart', 'db', 'sp500.csv'), encoding='utf-8') as f:
        sp = {x['Symbol'].replace('.', '-'): x for x in sector.csv.DictReader(f)}
    spy = jl('tech', 'data', 't', 'SPY.json')
    si = jl('core', 'data', 'short_int.json') or {}
    old = jl(BOOK, 'table.json') or {}
    was, anc = old.get('anc') or {}, {}
    ndx = set((jl('core', 'data', 'index_members.json') or {}).get('ndx100', []))
    rows, late = [], []
    for t in [x[0] for x in ix['rows'] if x[0] not in SKIP]:
        o = jl('tech', 'data', 't', t + '.json')
        if not o:
            continue
        p, f, e = prof.get(t, {}), F.get(t, {}), E.get(t, {})
        if f and (dt.date.fromisoformat(ix['asof']) - dt.date.fromisoformat(f['end'])).days > 155:      # 새 분기 보고서가 났을 때인데 못 받은 곳. 묵은 숫자로 PER을 내지 않고 비운다
            f, late = {}, late + [t]
        usd = ccy.get(t, 'USD') in (None, 'USD')
        px = o['px']
        q = price(o, spy)
        c = at = None
        if p.get('mcap') and p.get('asof'):
            at = next((o['d']['c'][k] for k in range(len(o['d']['t']) - 1, -1, -1) if o['d']['t'][k] <= p['asof']), None)
            c = p['mcap'] * px / at if at else None
        if f:                                             # 보고서를 낸 뒤 주식을 쪼갰으면 주당 값과 주식 수를 오늘 주가에 맞춘다
            f, anc[t] = split(f, o['d'], was.get(t), p)
        if f.get('gcalc') and (sec.get(t) in ('에너지', '유틸리티', '부동산') or p.get('industry_ko') in NOGROSS):
            f = {k: v for k, v in f.items() if not k.startswith('gross')}
        mine = f['sh'] * px if f.get('sh') else None
        if c is None:
            c = mine
        row = {'t': t, 'n': o['n'], 'sec': sec.get(t), 'ind': p.get('industry_ko'), 'us': None if not p and not f else 1 if p.get('country', 'USA') == 'USA' else 0,
               'sp': 1 if t in sp else 0, 'nd': 1 if t in ndx else 0, 'dj': 1 if 'DJIA' in (p.get('index') or '') else 0,
               'cap': r(c / 1000, 1) if c else None, 'left': (o.get('er') or {}).get('left'), 'next': (o.get('er') or {}).get('next'), **q}
        row['dy'] = (lambda y: r(y / px * 100, 2) if y is not None else None)(payout(f, p, px, at, None))      # 분기 보고서를 안 내는 해외 회사도 배당은 회사 표로
        if f:
            row.update(money(f, px, c, e, payout(f, p, px, at, c / px if c else None)))
        row['yr'] = year(o['d']['c'])
        if e:
            row.update(expect(e, px, usd))
        row.update(coming(N.get(t), f, e if usd else None))
        b = ins.get(t)
        row['ib'] = b['buy_n'] if b else 0
        a = (av.get(t) or {}).get('all')
        row['buy'] = r(100 * a['buy'] / a['n'], 0) if a and a.get('n', 0) >= 5 else None
        s, n = (si.get('by') or {}).get(t), c / px if c and px else None
        row['si'] = r(s[0] / n / 1e4, 1) if s and n and t not in TWO and (f or row['us']) else None      # 시가총액은 백만 달러. 미국에 예탁증서만 올린 곳은 비운다
        row['dtc'] = s[2] if s else None
        rows.append(row)
    keys = list(dict.fromkeys(k for x in rows for k in x))
    rows.sort(key=lambda x: -(x.get('cap') or 0))
    day, new = fresh(rows, ix['asof'], old)
    out = json.dumps({'asof': ix['asof'], 'new': new, 'day': day, 'si': si.get('asof'), 'cols': keys, 'rows': [[x.get(k) for k in keys] for x in rows], 'past': (jl(BOOK, 'past.json') or {}), 'anc': anc}, ensure_ascii=False, separators=(',', ':'))
    put(os.path.join(BOOK, 'table.json'), out)
    if arg('--put'):
        os.makedirs(arg('--put'), exist_ok=True)
        put(os.path.join(arg('--put'), 'screen.json'), out)
        put(os.path.join(arg('--put'), 'screen_sets.json'), json.dumps({'sets': jl(BOOK, 'sets.json')['sets']}, ensure_ascii=False))
    blank = {k: sum(x.get(k) is None for x in rows) for k in keys}
    print('묵어서 비운 곳', len(late), ' '.join(late))
    print('새로 든 곳', {b: len(t) for b, t in new['by'].items()} if new else '앞날 표가 없음')
    print('고르기 표', len(rows), '곳, 칸', len(keys), '빈 곳', {k: v for k, v in blank.items() if v})
    return rows


if __name__ == '__main__':
    build()
