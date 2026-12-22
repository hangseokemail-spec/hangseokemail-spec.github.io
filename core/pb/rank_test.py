#!/usr/bin/env python3
"""살 만한 회사들을 어떤 순서로 세우는 것이 나은지 과거로 견준다. 종합 점수의 순서를 정하는 근거다.

    python3 core/pb/rank_test.py [--out 파일]

견줄 방법과 잣대는 결과를 보기 전에 여기 적었다(2026-12-22 11시 30분).
- 날짜와 회사는 replay.py와 같다. 2012-02부터 달마다 한 번, 펀더멘털 앱이 답하는 미국 회사, 판정 다음 거래일 종가부터, 배당 포함.
- 순서를 세울 무리: ① 그날 펀더멘털이 '사세요'인 회사(본 시험) ② 판정이 나온 모든 회사(표본을 늘려 보는 참고)
- 방법 여덟: 값(기대수익률) / 흐름(타점 판정, 같으면 52주 고점에 가까운 쪽) / 상승세(12개월 상승률, 최근 한 달 뺌) / 덜 출렁임(60일 변동성)
  / 값+흐름 / 값+상승세 / 값+덜 출렁임(순위의 평균) / 값 먼저, 흐름이 꺾인 회사는 뒤로
- 잣대: 앞 3분의 1의 252거래일 수익에서 같은 날 그 무리의 평균을 뺀 값. 함께 보는 것: 60거래일 수익, 60거래일 안 20% 넘게 빠진 비율.
- 합격: 본 시험에서 252일 값의 구간 아래 끝이 0을 넘을 것. 여덟 번 시도하므로 구간은 90%가 아니라 98.75%(0.1 ÷ 8)로 잡는다. 열두 달 묶음으로 다시 뽑는다.
- 합격한 것이 여럿이면 252일 값이 가장 큰 것, 하나도 없으면 '값 먼저, 흐름이 꺾인 회사는 뒤로'를 쓰고 고르는 힘이 확인되지 않았다고 적는다.
  이것이 종합 규칙(살 까닭은 값이 대고, 차트는 위험만 알린다)과 어긋나지 않는 순서이기 때문이다.
- 한계: 살아남은 큰 회사뿐이고, 두 앱의 규칙은 이 기간의 일부를 보고 만들어졌다. 합격해도 표본 밖 확인은 아니다.
"""
import argparse
import bisect
import json
import os
import random
import statistics
import sys
from multiprocessing import get_context

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path[:0] = [os.path.join(HUB, 'fund', 'engine'), os.path.join(HUB, 'ta')]
import engine  # noqa: E402
import pool  # noqa: E402
import rules as ta  # noqa: E402

START, LONG, SHORT = '2012-02', 252, 60
STATE = {'buy': 2, 'wait': 1, 'edge': 1, 'avoid': 0}
# 클수록 앞. 튜플이면 앞의 것부터 본다
ONE = {
    '값': lambda q: q['er'],
    '흐름': lambda q: (q['c'], q['high']),
    '상승세': lambda q: q['mom'],
    '덜 출렁임': lambda q: -q['vol'],
    '값 먼저, 꺾인 흐름은 뒤로': lambda q: (q['c'] > 0, q['er']),
}
MIX = {'값+흐름': ('값', '흐름'), '값+상승세': ('값', '상승세'), '값+덜 출렁임': ('값', '덜 출렁임')}


def one(args):
    t, dates = args
    p = pool.px(t)
    d, c, dv, x = p['d'], p['c'], dict(p['dv']), [1.0]
    for i in range(1, len(c)):
        x.append(x[-1] * (c[i] + dv.get(d[i], 0)) / c[i - 1])
    st, out = ta.states(c), []
    for s in dates:
        i = bisect.bisect_left(d, s)
        if i >= len(d) or d[i] != s or st[i] is None or i + 1 + LONG >= len(x):
            continue
        a = engine.analyze(t, s, lib=LIB)
        if a.get('er') is None or 'entry' not in a:
            continue
        b = x[i + 1]
        out.append({'s': s, 't': t, 'f': a['entry'], 'er': a['er'], 'c': STATE[st[i]], 'high': c[i] / max(c[i - 251:i + 1]),
                    'mom': x[i - 21] / x[i - 252] - 1, 'vol': ta.vol60(c[:i + 1]), 'r252': x[i + 1 + LONG] / b - 1,
                    'r60': x[i + 1 + SHORT] / b - 1, 'crash': float(min(x[i + 1:i + 2 + SHORT]) / b - 1 < -.2)})
    return out


def order(rows, name):
    if name in ONE:
        return sorted(rows, key=ONE[name], reverse=True)
    at = [{id(q): i for i, q in enumerate(order(rows, k))} for k in MIX[name]]
    return sorted(rows, key=lambda q: (sum(a[id(q)] for a in at), q['t']))


def boot(v, tail, n=8000, block=12):
    rnd, out = random.Random(1), []
    for _ in range(n):
        z = []
        while len(z) < len(v):
            k = rnd.randrange(len(v))
            z += [v[(k + j) % len(v)] for j in range(block)]
        out.append(statistics.fmean(z[:len(v)]))
    out.sort()
    return [round(statistics.fmean(v), 4), round(out[int(n * tail)], 4), round(out[-1 - int(n * tail)], 4)]


def main():
    global LIB
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out')
    o = ap.parse_args()
    LIB = engine.library()
    days = pool.px('KO')['d']
    dates = [next((x for x in days if x[:7] == m and x[8:] >= '20'), None) for m in sorted({x[:7] for x in days if x[:7] >= START})]
    dates = [x for x in dates if x]
    names = [t for t in sorted(pool.fund()['t']) if pool.px(t)]
    with get_context('fork').Pool() as mp:
        obs = [q for z in mp.map(one, [(t, dates) for t in names], chunksize=2) for q in z]
    res = {}
    for pool_name, keep in (('사세요', lambda q: q['f'] == 'buy'), ('모든 회사', lambda q: True)):
        by = {}
        for q in filter(keep, obs):
            by.setdefault(q['s'], []).append(q)
        by = {s: v for s, v in by.items() if len(v) >= 6}
        res[pool_name] = {'months': len(by), 'n': sum(map(len, by.values())), 'since': min(by), 'until': max(by), 'orders': {}}
        for name in [*ONE, *MIX]:
            diff = {k: [] for k in ('r252', 'r60', 'crash')}
            for s in sorted(by):
                top = order(by[s], name)[:max(2, len(by[s]) // 3)]
                for k in diff:
                    diff[k].append(statistics.fmean(q[k] for q in top) - statistics.fmean(q[k] for q in by[s]))
            res[pool_name]['orders'][name] = {k: boot(v, .1 / 8 / 2) for k, v in diff.items()}
    text = json.dumps(res, ensure_ascii=False, indent=1)
    print(text)
    if o.out:
        with open(o.out, 'w', encoding='utf-8') as f:
            f.write(text + '\n')


if __name__ == '__main__':
    main()
