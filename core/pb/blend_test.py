#!/usr/bin/env python3
"""시기마다 다른 가중치가 고정 가중치보다 나은지 과거로 견준다. 방법과 합격 기준은 BLEND.md에 결과를 보기 전에 적었다.

    python3 core/pb/blend_test.py obs --csv 폴더 --out 관측.json      # 판정을 다시 만들기(6분쯤)
    python3 core/pb/blend_test.py run --csv 폴더 --obs 관측.json [--out 결과.json]
"""
import argparse
import bisect
import json
import os
import random
import statistics
import sys
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import blend  # noqa: E402

START, FIRST_TEST = '2012-02', 2016
LONG, SHORT = 252, 60


def f_score(entry, er):
    """펀더멘털 앱이 공식 점수를 내기 전의 대용. 판정 구간 안에서 기대수익률로 가른다."""
    if entry == 'buy':
        return 70 + 30 * max(0, min(1, (er - .09) / .06))
    if entry == 'wait':
        return 40 + 29.9 * max(0, min(1, (er - .065) / .025))
    return 39.9 * max(0, min(1, er / .065))


def t_score(state, high):
    """차트 앱의 대용. 판정 구간 안에서 52주 고점에 가까운 정도로 가른다."""
    if state == 'buy':
        return 70 + 30 * max(0, min(1, (high - .85) / .15))
    return 40 + 29.9 * min(1, high) if state in ('wait', 'edge') else 39.9 * min(1, high)


def market(csv):
    """날마다의 시기 자료와 매크로 판정"""
    sys.path.insert(0, os.path.join(HUB, 'core', 'regime'))
    import engine as E
    spx, data, _ = E.from_csv(csv)
    spx, data = E.clean(spx), {k: E.clean(v, k != 'T10Y3M') for k, v in data.items()}
    days, px = [r[0] for r in spx], [r[1] for r in spx]
    ma = E.sma(px, 200)
    st, a = E.machine(px, ma), bisect.bisect_left(days, '2008-01-01')
    raw = [E.judge(days, px, data, i, st, ma) for i in range(a, len(px))]
    ids = E.names([r['raw'] for r in raw], [st[i][0] for i in range(a, len(px))])
    vol = [E.vol20(px, i) if i >= 21 else None for i in range(len(px))]
    out = {}
    for r, k, i in zip(raw, ids, range(a, len(px))):
        past = sorted(vol[i - 755:i + 1])
        out[days[i]] = {'m': E.stance(k, r['n_alarm'])[0], 'above': px[i] > ma[i], 'bear': k not in ('up', 'top'), 'rough': vol[i] > past[len(past) // 2]}
    del sys.modules['engine']
    sys.path.pop(0)
    return out


def one(args):
    t, dates = args
    p = pool.px(t)
    d, c, dv, x = p['d'], p['c'], dict(p['dv']), [1.0]
    for i in range(1, len(c)):
        x.append(x[-1] * (c[i] + dv.get(d[i], 0)) / c[i - 1])
    st, out = ta.states(c), []
    for s in dates:
        i = bisect.bisect_left(d, s)
        if i >= len(d) or d[i] != s or st[i] is None or i + 1 + SHORT >= len(x):
            continue
        a = engine.analyze(t, s, lib=LIB)
        if a.get('er') is None or 'entry' not in a:
            continue
        b, e = x[i + 1], i + 1 + LONG
        out.append({'s': s, 't': t, 'fv': a['entry'], 'er': round(a['er'], 4), 'tv': st[i], 'f': round(f_score(a['entry'], a['er']), 1),
                    'c': round(t_score(st[i], c[i] / max(c[i - 251:i + 1])), 1), 'r252': round(x[e] / b - 1, 4) if e < len(x) else None,
                    'end252': d[e] if e < len(x) else None, 'end60': d[i + 1 + SHORT], 'r60': round(x[i + 1 + SHORT] / b - 1, 4),
                    'low60': round(min(x[i + 1:i + 2 + SHORT]) / b - 1, 4)})
    return out


def observe(o):
    global pool, engine, ta, LIB
    days = market(o.csv)
    sys.path[:0] = [os.path.join(HUB, 'fund', 'engine'), os.path.join(HUB, 'ta')]
    import engine
    import pool
    import rules as ta
    LIB = engine.library()
    own = pool.px('KO')['d']
    dates = [next((x for x in own if x[:7] == m and x[8:] >= '20' and x in days), None) for m in sorted({x[:7] for x in own if x[:7] >= START})]
    dates = [x for x in dates if x]
    names = [t for t in sorted(pool.fund()['t']) if pool.px(t)]
    with get_context('fork').Pool() as mp:
        rows = [q for z in mp.map(one, [(t, dates) for t in names], chunksize=2) for q in z]
    with open(o.out, 'w', encoding='utf-8') as f:
        json.dump({'days': {s: days[s] for s in dates}, 'rows': rows}, f)
    print(len(dates), '달', len(rows), '건')


def load(o):
    with open(o.obs, encoding='utf-8') as f:
        d = json.load(f)
    rows = {k: {} for k in ('SPX', 'HYG', 'IEF')}
    for k in rows:
        with open(os.path.join(o.csv, k + '.csv'), encoding='utf-8') as f:
            rows[k] = {a: float(b) for a, b in (x.strip().split(',')[:2] for x in list(f)[1:])}
    credit = {x: rows['HYG'][x] / rows['IEF'][x] for x in rows['HYG'] if x in rows['IEF']}
    new = blend.days(sorted((x, v) for x, v in rows['SPX'].items() if x >= '2000'), credit)
    by = {}
    for q in d['rows']:
        by.setdefault(q['s'], []).append(q)
    return {s: {**d['days'][s], **new[s]} for s in by}, by


def cohort(rows, day, gene, may_buy=True):
    """그달 '사세요' 회사들 → (252일 수익 평균, 60일 급락 비율, 개수). gene이 None이면 지금 규칙"""
    w, got = gene and blend.weights(gene, day), []
    for q in rows:
        stop = day['m'] == 'avoid' or q['er'] < .05
        if gene is None:
            ok = q['fv'] == 'buy' and day['m'] != 'avoid'
        else:
            ok = blend.judge(w, {'f': q['f'], 't': q['c'], 'm': blend.MACRO[day['m']]}, q['fv'] == 'buy', stop, may_buy)[1] == 'buy'
        if ok:
            got.append(q)
    if not got:
        return 0.0, 0.0, 0
    return statistics.fmean(q['r252'] for q in got), statistics.fmean(q['low60'] < -.2 for q in got), len(got)


def bounds(diffs, n=5000, block=12):
    """{후보: [달마다의 차이]} → {후보: [평균, 아래, 위]}. 모든 후보를 같은 날짜로 다시 뽑고 가장 크게 벗어난 것으로 보정한 95%"""
    rnd, size = random.Random(1), len(next(iter(diffs.values())))
    mean = {k: statistics.fmean(v) for k, v in diffs.items()}
    worst = []
    for _ in range(n):
        at = []
        while len(at) < size:
            k = rnd.randrange(size)
            at += [(k + j) % size for j in range(block)]
        at = at[:size]
        worst.append(max(abs(sum(v[i] for i in at) / size - mean[k]) for k, v in diffs.items()))
    q = sorted(worst)[int(n * .95)]
    return {k: [round(m, 4), round(m - q, 4), round(m + q, 4)] for k, m in mean.items()}


def run(o):
    days, by = load(o)
    by = {s: [q for q in v if q['r252'] is not None] for s, v in by.items()}
    dates = [s for s in sorted(by) if len(by[s]) >= 10]
    months = {}
    for target in blend.TARGETS:
        months[target] = [{'s': s, 'day': days[s], 'end': max(q['end60' if target == 'low60' else 'end252'] for q in by[s]),
                           'edge': blend.rank_corr([q['f'] for q in by[s]], [q[target] for q in by[s]])
                           - blend.rank_corr([q['c'] for q in by[s]], [q[target] for q in by[s]])} for s in dates]
    test = [s for s in dates if int(s[:4]) >= FIRST_TEST]
    genes = {f'{a}/{t}': (a, t) for a in blend.SPLITS for t in blend.TARGETS}
    got, last = {k: [] for k in [*genes, 'rule', 'equal']}, {}
    for s in test:
        for k, (a, t) in genes.items():
            past = [m for m in months[t] if m['end'] < s[:4]]
            last[k] = blend.learn(a, t, past)
            got[k].append(cohort(by[s], days[s], {'split': a, 'share': last[k]}))
        got['rule'].append(cohort(by[s], days[s], None))
        got['equal'].append(cohort(by[s], days[s], {'split': 'one', 'share': {}}))
        got.setdefault('all', []).append((statistics.fmean(q['r252'] for q in by[s]), statistics.fmean(q['low60'] < -.2 for q in by[s]), len(by[s])))
    res = {'since': test[0], 'until': test[-1], 'months': len(test), 'accounts': {}, 'versus': {}, 'share': {}}
    for k, v in got.items():
        res['accounts'][k] = {'r252': round(statistics.fmean(x[0] for x in v), 4), 'crash60': round(statistics.fmean(x[1] for x in v), 4),
                              'worst_month': round(min(x[0] for x in v), 4), 'picks': round(statistics.fmean(x[2] for x in v), 1), 'cash_months': sum(x[2] == 0 for x in v)}
    ok = {k: [] for k in genes}
    for ref in ('rule', 'equal'):
        r = bounds({k: [a[0] - b[0] for a, b in zip(got[k], got[ref])] for k in genes})
        c = bounds({k: [a[1] - b[1] for a, b in zip(got[k], got[ref])] for k in genes})
        res['versus'][ref] = {k: {'r252': r[k], 'crash60': c[k]} for k in genes}
        for k in genes:
            ok[k].append(r[k][1] > 0 or (c[k][2] < 0 and r[k][1] > -.02))
    res['passed'] = [k for k in genes if all(ok[k])]
    for k, (a, t) in genes.items():
        res['share'][k] = blend.learn(a, t, months[t])         # 모든 달로 배운 것. 앞으로 쓰는 후보의 첫 유전자
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if o.out:
        with open(o.out, 'w', encoding='utf-8') as f:
            f.write(text + '\n')
    print(text)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a, b = sub.add_parser('obs'), sub.add_parser('run')
    for p in (a, b):
        p.add_argument('--csv', required=True)
        p.add_argument('--out', required=p is a)
    b.add_argument('--obs', required=True)
    args = ap.parse_args()
    observe(args) if args.cmd == 'obs' else run(args)
