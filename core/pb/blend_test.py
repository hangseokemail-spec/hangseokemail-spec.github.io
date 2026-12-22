#!/usr/bin/env python3
"""시기마다 다른 가중치가 고정 가중치보다 나은지 과거로 견준다. 방법과 합격 기준은 BLEND.md에 결과를 보기 전에 적었다.

    python3 core/pb/blend_test.py obs --csv 폴더 --out 관측.json      # 판정을 다시 만들기(6분쯤)
    python3 core/pb/blend_test.py run --obs 관측.json [--out 결과.json]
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
MACRO = {'buy': 85, 'wait': 55, 'avoid': 20}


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


def guards(q, day):
    return [g for g, on in (('macro', day['m'] == 'avoid'), ('loss', q['er'] < .05)) if on]


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('obs')
    a.add_argument('--csv', required=True)
    a.add_argument('--out', required=True)
    args = ap.parse_args()
    observe(args)
