#!/usr/bin/env python3
"""시그널에서 한 회사까지 잇는 깊은 글(석스님, 2026-12-23). 셈은 여기서, 글은 core/fore/case/deep-<기준일>.json에서.

  FORE_ZIP=시세.zip FORE_HUB=<허브 main> python3 core/fore/case/deep.py 2026-12-22     → outlook/case/deep-<기준일>.json
  ... deep.py 2026-12-22 -v     센 숫자만 보기

FORE_HUB에는 stock/data/px, stock/data/fund/US_STOCK.json, fund/extra, fund/list.json, ta/data, pb/board.json이 있어야 한다(없으면 이 저장소).
"""
import bisect, collections, datetime as dt, json, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from case import HUB, josa, px  # noqa: E402
DATA = os.environ.get('FORE_HUB', HUB); load = lambda p: json.load(open(os.path.join(DATA, p), encoding='utf-8')); iso = lambda n: f'{n // 10000}-{n // 100 % 100:02d}-{n % 100:02d}'  # noqa: E731
FALL, GROW, DAYS = .35, .20, 252


def splice(old, new, asof):
    """옛 펀드의 수익률 뒤에 ETF를 잇는다."""
    a, b = (dict(zip(d.astype(str), v)) for d, v in (px(old, asof, 'adjclose'), px(new, asof, 'adjclose'))); s = min(b); k = b[s] / a[s]
    return {**{d: v * k for d, v in a.items() if d < s}, **b}


def lag(asof, line=-.12, n=60, near=-.10, gap=63):
    """반도체의 60거래일 수익이 지수보다 line 넘게 뒤지고, 지수는 1년 최고에서 near 안. gap 거래일 안에 다시 난 것은 같은 사건."""
    m, s = splice('VFINX', 'SPY', asof), splice('FSELX', 'SMH', asof); ds = sorted(set(m) & set(s)); m, s = (np.array([v[d] for d in ds]) for v in (m, s)); ev, last = [], -gap - 1
    rel = np.full(len(m), np.nan); rel[n:] = s[n:] / s[:-n] - m[n:] / m[:-n]
    for i in range(n + 1, len(m)):
        if rel[i] <= line and m[i] / m[max(0, i - 251):i + 1].max() - 1 > near and i - last > gap:
            ev.append(i); last = i
    a, b = ({d: v for d, v in zip(*series(t))} for t in ('SMH', 'SPY'))
    for t, v in (('SMH', a), ('SPY', b)):  # 허브의 종가와 시세 묶음 가운데 늦은 날까지 있는 쪽으로 잇는다
        z, end = px(t, asof), max(v); v.update({d: c for d, c in zip(z[0].astype(str), z[1]) if d > end})
        for d in [d for d in v if d > asof]:
            del v[d]
    k = sorted(d for d in a if d in b); now = a[k[-1]] / a[k[-1 - n]] - b[k[-1]] / b[k[-1 - n]]
    out = {'now': now, 'day': k[-1], 'n': len(ev), 'rows': []}
    for h in (63, 126):
        d = s[h:] / s[:-h] - m[h:] / m[:-h]; r = [s[i + h] / s[i] - m[i + h] / m[i] for i in ev if i + h < len(m)]; out[h] = {'win': sum(v > 0 for v in r), 'n': len(r), 'med': float(np.median(r)), 'base': float((d > 0).mean())}
    out['rows'] = [{'t': ds[i], 'v': round(float(s[i + 126] / s[i] - m[i + 126] / m[i]) * 100, 1)} for i in ev if i + 126 < len(m)]
    return out


def series(t):
    j = load(f'stock/data/px/{t}.json'); d = dt.date.fromisoformat(iso(j['d0'])); ds = [d.isoformat()]
    for k in j['dd']:
        d += dt.timedelta(days=k); ds.append(d.isoformat())
    return ds[:len(j['c'])], np.array(j['c'], float)


def day(n):
    return dt.date.fromisoformat(iso(n) if isinstance(n, int) else n)


def quarters(x):
    """[(분기 끝, 세상이 안 날, 매출, 순이익)]. 자료의 공시일은 뒤에 다시 실린 보고서의 날짜일 때가 있다(2017년 분기가 2019년으로 적힘).
    그래서 끝난 지 100일이 넘은 공시일은 믿지 않고, 끝난 날에서 75일 뒤에 알았다고 본다(실제보다 늦게 안 쪽이라 앞날을 훔쳐보지 않는다)."""
    out = []
    for r in x['q']:
        if r[1] and r[2] is not None and r[4] is not None:
            e, f = day(r[0]), day(r[1]); out.append((e, f if 0 < (f - e).days <= 100 else e + dt.timedelta(75), r[2], r[4]))
    return sorted({q[0]: q for q in out}.values())


def growing(w):
    """이어진 여덟 분기 → 분기와 네 분기 매출이 모두 20% 넘게 늘고, 흑자이며 순이익도 늘었나. 분기가 비면 None."""
    if len(w) < 8 or not all(75 <= (b[0] - a[0]).days <= 110 for a, b in zip(w, w[1:])):
        return None
    a, b, na, nb = sum(v[2] for v in w[4:]), sum(v[2] for v in w[:4]), sum(v[3] for v in w[4:]), sum(v[3] for v in w[:4])
    return b > 0 and w[3][2] > 0 and a / b - 1 >= GROW and w[7][2] / w[3][2] - 1 >= GROW and na > 0 and na >= nb


def cheap(asof, pe=12, grow=.05, wait=100, skip=('BRK-B', 'TMUS', 'WDC', 'SMCI', 'NFLX', 'BKNG')):
    """매출이 늘고 이익의 12배 이하로 싼데 1년 최고에서 35% 넘게 빠진 날(2000년부터, 회사마다 1년에 한 번). 다음 거래일 종가에 사서 252거래일 둔다. 배당은 뺀 값.
    자료의 공시일을 믿을 수 없어서, 분기가 끝나고 100일이 지난 실적만 안 것으로 친다. skip은 합병, 분사, 주식 분할 때문에 이어진 매출이나 PER을 잴 수 없는 회사다."""
    sd, sv = px('SPY', asof); S = dict(zip(sd.astype(str), sv)); R = []
    for t, x in sorted(load('stock/data/fund/US_STOCK.json')['t'].items()):
        q = sorted({r[0]: r for r in x.get('q') or [] if r[2] and r[4] is not None and r[5]}.values())
        if t in skip or len(q) < 9:
            continue
        f, last, sh = 1.0, None, [0] * len(q)
        for i in range(len(q) - 1, -1, -1):  # 주식 수를 지금의 분할 기준으로
            v = abs(q[i][4] / q[i][5]) if abs(q[i][5]) > .02 else None
            f *= next((m for m in (1.5, 2, 3, 4, 5, 7, 10, 15, 20, 50) if v and last and abs(last / v / m - 1) < .12), 1); last = v or last; sh[i] = (last or 0) * f
        ds, c = series(t); known = [(day(r[0]) + dt.timedelta(wait)).isoformat() for r in q]; prev = -DAYS
        for i in range(DAYS, len(c) - DAYS - 1):
            k = bisect.bisect_left(known, ds[i])
            if i - prev < DAYS or ds[i] < '2000' or k < 8 or c[i] / c[max(0, i - DAYS + 1):i + 1].max() - 1 > -FALL or (day(q[k - 1][0]) - day(q[k - 8][0])).days > 720:
                continue
            w = q[k - 8:k]; ni, now, old = sum(r[4] for r in w[4:]), sum(r[2] for r in w[4:]), sum(r[2] for r in w[:4])
            if ni <= 0 or c[i] * sh[k - 1] / ni > pe or now / old - 1 < grow or w[7][2] < w[3][2]:
                continue
            prev, b, e = i, i + 1, i + 1 + DAYS
            if ds[b] in S and ds[e] in S:
                up = c[e] / c[b] - 1; R.append({'t': t, 'd': ds[i], 'pe': c[i] * sh[k - 1] / ni, 'up': up, 'rel': up - S[ds[e]] / S[ds[b]] + 1})
    return R


def funnel():
    """지금 S&P 500에서 같은 조건에 드는 회사. 값의 판정은 펀더멘털 앱(fund/list.json)의 답을 그대로 쓴다."""
    b = load('pb/board.json'); F = {r['ticker']: r for r in load('fund/list.json')['rows']}; U = load('stock/data/fund/US_STOCK.json')['t']; out = {'all': len(b['rows']) + len(b['later']), 'fell': 0, 'blind': [], 'rows': []}
    for r in b['rows'] + b['later']:
        t = r['t']
        try:
            n = load(f'ta/data/t/{t}.json')['detail']['numbers']
        except (FileNotFoundError, KeyError):
            out['blind'].append(t); continue
        dd = n['close'] / n['high252'] - 1
        if dd > -FALL:
            continue
        out['fell'] += 1
        if t in U:
            w = quarters(U[t])
        else:
            try:
                e = load(f'fund/extra/{t}.json'); c = e['cols']; w = sorted((day(x[c.index('end')]), None, x[c.index('rev')], x[c.index('ni')]) for x in e['rows'] if x[c.index('filed')] and x[c.index('rev')] is not None and x[c.index('ni')] is not None)
            except FileNotFoundError:
                out['blind'].append(t); continue
        g = growing(w[-8:])
        if g is None:
            out['blind'].append(t)
        elif g:
            out['rows'].append({'t': t, 'name': r['n'], 'dd': dd, 'g': w[-1][2] / w[-5][2] - 1, 'entry': (F.get(t) or {}).get('entry')})
    out['rows'].sort(key=lambda r: -r['g']); return out


def against(t, since='2025-09-12', line=-.04):
    """고른 회사가 하루 line 넘게 빠진 날에 버틴 회사: 시가총액 200위 안에서 펀더멘털이 "사세요"이거나 "가격은 맞지만 더 확인"인 곳만(12/24부터 "사세요"는 두 AI의 어닝콜 읽기까지 통과한 곳뿐이라 가격이 맞는 곳을 함께 본다), 그날들의 평균 수익 순(배당은 뺌). 쏠림을 막는 반대쪽 눈이다."""
    b = load('pb/board.json'); big = set(b['sets']['top200']); C = lambda x: dict(zip(*series(x))); me = C(t); D = sorted(d for d in me if d >= since); bad = [(a, z) for a, z in zip(D, D[1:]) if me[z] / me[a] - 1 <= line]; R = []  # noqa: E731
    fit = {r['ticker'] for r in load('fund/list.json')['rows'] if r.get('entry') == 'buy' or str(r.get('label')).startswith('가격은 맞지만')}
    for r in b['rows']:
        if r['t'] == t or r['t'] not in big or r['t'] not in fit:
            continue
        try:
            c = C(r['t'])
        except FileNotFoundError:
            continue
        v = [c[z] / c[a] - 1 for a, z in bad if a in c and z in c]
        if len(v) == len(bad):
            R.append({'t': r['t'], 'name': r['n'], 'avg': float(np.mean(v)), 'up': sum(x > 0 for x in v)})
    return {'n': len(bad), 'me': float(np.mean([me[z] / me[a] - 1 for a, z in bad])), 'rows': sorted(R, key=lambda r: -r['avg'])}


def same(rows, need):
    """같은 자: 최근 1년에 남긴 현금(주식 보상과 주파수 구입도 비용으로 뺌, 빚보다 많은 현금은 더함)이 그대로 이어질 때의 적정 주가가 지금 주가의 몇 %인가. 단위 10억 달러."""
    out = []
    for r in rows:
        w = ((r['ocf'] - r['capex'] - r.get('sbc', 0)) / need + r.get('net', 0)) / r['shares']; out.append({'t': r['t'], 'name': r['name'], 'worth': w, 'pct': w / r['price'] * 100})
    return out


def value(v):
    """회사가 밝힌 숫자로 내년 이익을 내고, 그 가운데 현금으로 남는 몫(cash)만으로 한 주의 값을 셈한다. 단위 10억 달러."""
    rev, k, r, sh = v['rev_next'], v['cash'], v['need'], v['shares']; ni = lambda g, gm, o=None: (rev * (1 + g) * gm - (o or v['opex'])) * (1 - v['tax']); w = lambda n, then=1.0: k * (n + n * then / r) / (1 + r) / sh; cap = v['price'] * sh; full = ni(v['guide'], v['gm'])  # noqa: E731
    out = {'cap': cap, 'ni': full, 'eps': full / sh, 'pe': cap / full, 'cases': [{'name': c[0], 'worth': w(ni(c[1], c[2], c[4]), c[3])} for c in v['cases']], 'paper': w(full) / k}
    out['by_cash'] = [(c, out['paper'] * c) for c in (.59, .68, .76, .84, .92)]; return out


def numbers(asof, v):
    f = lambda x, k=0: f'{x:,.{k}f}'; N, G = {}, {}; a = lag(asof); N['lag_now'], N['lag_n'] = f(-a['now'] * 100, 1), f(a['n'])  # noqa: E731
    for h, k in ((63, '3m'), (126, '6m')):
        x = a[h]; N.update({f'lag_{k}_win': f(x['win']), f'lag_{k}_n': f(x['n']), f'lag_{k}_base': f(x['base'] * 100), f'lag_{k}_pct': f(x['win'] / x['n'] * 100), f'lag_{k}_med': f(abs(x['med']) * 100, 1)})
    G['lag'] = {'kind': 'pair', 'unit': '%', 'al': '이런 때', 'bl': '평소', 'items': [{'name': n, 'a': round(a[h]['win'] / a[h]['n'] * 100), 'b': round(a[h]['base'] * 100), 'hot': h == 126} for h, n in ((63, '석 달 뒤'), (126, '여섯 달 뒤'))]}
    R = cheap(asof); N['c_n'], N['c_co'], N['c_win'], N['c_pct'] = f(len(R)), f(len({r['t'] for r in R})), f(sum(r['rel'] > 0 for r in R)), f(100 * np.mean([r['rel'] > 0 for r in R]))
    G['cheap'] = {'kind': 'bars', 'unit': '%', 'items': [{'name': f"{n}({r['d'][:4]}년)", 'v': round(r['rel'] * 100), 'hot': bool(r['rel'] < 0)} for t, n in v['show'] for r in R if r['t'] == t[0] and r['d'][:4] == t[1]]}
    u = funnel(); fit = [r for r in u['rows'] if r['entry'] == 'buy']; N['f_all'], N['f_fell'], N['f_grow'], N['f_fit'], N['f_blind'] = f(u['all']), f(u['fell']), f(len(u['rows'])), f(len(fit)), f(len(u['blind']))
    G['funnel'] = {'kind': 'bars', 'unit': '곳', 'items': [{'name': n, 'v': k, 'hot': i == 3} for i, (n, k) in enumerate((('S&P 500', u['all']), ('최고보다 35% 넘게 빠짐', u['fell']), ('그래도 매출과 이익이 늚', len(u['rows'])), ('값까지 맞음', len(fit))))]}
    m = same(v['same'], v['need']); N.update({f'same_{r["t"]}': f(r['pct']) for r in m}); N.update({f'same_{r["t"]}_px': f(r['worth']) for r in m}); G['same'] = {'kind': 'bars', 'unit': '%', 'items': [{'name': r['name'], 'v': round(r['pct']), 'hot': bool(r['pct'] < 100)} for r in m]}
    o = against(v['ticker']); w = next(r for r in o['rows'] if r['t'] == v['other']); N.update({'ag_n': f(o['n']), 'ag_me': f(-o['me'] * 100, 1), 'ag_name': w['name'], 'ag_up': f(w['up']), 'ag_avg': f(w['avg'] * 100, 1), 'ag_of': f(len(o['rows']))})
    G['against'] = {'kind': 'bars', 'unit': '%', 'items': [{'name': r['name'], 'v': round(r['avg'] * 100, 1), 'hot': r['t'] == v['other']} for r in o['rows'][:5]] + [{'name': v['name'], 'v': round(o['me'] * 100, 1), 'hot': False}]}
    x = value(v); N.update({'cap': f(x['cap']), 'ni': f(x['ni']), 'pe_next': f(x['pe']), 'paper': f(x['paper']), 'cash': f(v['cash'] * 100), **{f'worth{i}': f(c['worth']) for i, c in enumerate(x['cases'])}, **{f'by{round(c * 100)}': f(w) for c, w in x['by_cash']}})
    G['worth'] = {'kind': 'bars', 'unit': '달러', 'items': [{'name': c['name'], 'v': round(c['worth'])} for c in x['cases']] + [{'name': '지금 주가', 'v': round(v['price']), 'hot': True}]}
    G['cash'] = {'kind': 'bars', 'unit': '달러', 'items': [{'name': f'이익의 {round(c * 100)}%가 현금으로 남음', 'v': round(w), 'hot': c == v['cash']} for c, w in x['by_cash']] + [{'name': '지금 주가', 'v': round(v['price'])}]}
    return N, G, u, R


def build(asof):
    src = json.load(open(os.path.join(HERE, f'deep-{asof}.json'), encoding='utf-8')); N, G, u, R = numbers(src.get('px_asof', asof), src['value'])
    for k, v in src['facts'].items():
        N[k] = v.get('s') or (f'{v["v"]:,}' if isinstance(v['v'], (int, float)) else v['v'])
    ids = {k: i + 1 for i, k in enumerate(src['sources'])}

    def fill(o):
        if isinstance(o, str):
            def one(m):
                if m[1] not in N:
                    raise SystemExit(f'모르는 숫자 이름: {m[1]} (글: {o[:40]})')
                return N[m[1]]
            return josa(re.sub(r'\{(\w+)\}', one, o))
        return [fill(v) for v in o] if isinstance(o, list) else {k: fill(v) for k, v in o.items()} if isinstance(o, dict) else o
    r = fill(src['report'])
    for s in [*r['steps'], *([r['against']] if r.get('against') else [])]:
        s['src'] = [ids[k] for k in s['src']]; g = s.get('fig')
        if g:
            s['fig'] = {**json.loads(json.dumps(G.get(g.get('use'), {}), default=int)), **{k: v for k, v in g.items() if k != 'use'}, 'asof': g.get('asof', asof)}
            for it in s['fig'].get('items', []):
                it.update({k: float(it[k]) for k in ('v', 'a', 'b') if isinstance(it.get(k), str)})
    r['sources'] = list(src['sources'].values()); dst = os.path.join(HUB, 'outlook', 'case', f'deep-{asof}.json'); json.dump({'schema': 'fore.case/1', 'asof': asof, 'cases': [r]}, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(dst); return N


if __name__ == '__main__':
    D0 = sys.argv[1]
    if '-v' in sys.argv:
        s = json.load(open(os.path.join(HERE, f'deep-{D0}.json'), encoding='utf-8')); N, G, u, R = numbers(s.get('px_asof', D0), s['value']); print(json.dumps(N, ensure_ascii=False, indent=0)); print([(r['t'], round(r['dd'], 2), round(r['g'], 2), r['entry']) for r in u['rows']], u['blind']); print(json.dumps(G['worth'], ensure_ascii=False))
    else:
        build(D0)
