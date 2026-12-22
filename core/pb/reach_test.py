#!/usr/bin/env python3
"""방아쇠에 '한 달 안에 닿을 가능성'을 붙여도 되는가: 셈한 확률과 실제로 닿은 비율을 과거로 견준다.

    python3 core/pb/reach_test.py [--out core/pb/reach_test.json]

물음: 달마다 한 번, 회사마다 지금 값에서 위아래로 0.2·0.5·1·2·4·7·12·20·35% 떨어진 값에 20거래일 안의 종가가 한 번이라도 닿았나. 하루 출렁임은 최근 60거래일 로그 수익의 표준편차.
z = |ln(값 ÷ 지금 값)| ÷ (하루 출렁임 × √20).

1판(탈락): 확률 공식 2 × (1 - Φ(z ÷ k))에 k 하나를 맞췄다. 열 칸 가운데 셋에서 실제와 7%p 넘게 어긋났다(92%라고 한 것이 79%). 출렁임이 큰 때 뒤에는 잦아들고, 종가로만 보면 스친 것이 빠지기 때문이다.
2판: 공식 대신 2012~2018년에 z가 그만할 때 실제로 닿은 비율을 위와 아래로 나눠 표로 쓴다(watch.TABLE). 확인은 2019년부터 2026년 9월까지.
3판: 2판의 표에는 2%보다 가까운 값이 없어, 0.2% 떨어진 값에 99%라고 했다. 0.2·0.5·1%를 더하고 표의 맨 앞도 100%가 아니라 잰 값으로 바꿨다.
- 붙여도 되는 조건(1판과 같음): 확인 기간에서 확률을 열 칸으로 나눴을 때, 물음이 500개 넘는 칸마다 실제 비율과의 차이가 7%p 안이고, 브라이어 점수가 '거리마다의 과거 비율'보다 나쁘지 않다.
- 확인 기간은 1판에서 한 번 본 것이라 처음 보는 자료는 아니다. 2판은 확인 기간을 보고 고른 숫자가 하나도 없다.
"""
import argparse
import glob
import json
import math
import os
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
import sys  # noqa: E402
sys.path.insert(0, HERE)
import watch  # noqa: E402

GAPS = [s * g for g in (.002, .005, .01, .02, .04, .07, .12, .20, .35) for s in (1, -1)]
SPLIT, UNTIL = '2019', '2026-09'


def asks(names):
    """→ [(달, 떨어진 정도, 하루 출렁임, 닿았나)]"""
    import importlib.util
    s = importlib.util.spec_from_file_location('fund_pool', os.path.join(HUB, 'fund', 'engine', 'pool.py'))
    pool = importlib.util.module_from_spec(s)
    s.loader.exec_module(pool)
    out = []
    for t in names or sorted(pool.fund()['t']):
        p = pool.px(t)
        if not p:
            continue
        d, c, last = p['d'], p['c'], ''
        for i in range(60, len(c) - watch.SPAN):
            if d[i][:7] == last or not '2012' <= d[i][:7] <= UNTIL:
                continue
            last, v, path = d[i][:7], watch.shake(c[i - 60:i + 1]), c[i + 1:i + 1 + watch.SPAN]
            hi, lo = max(path) / c[i] - 1, min(path) / c[i] - 1
            out += [(last, g, v, hi >= g if g > 0 else lo <= g) for g in GAPS]
    return out


EDGES = [0, .03, .06, .1, .2, .3, .45, .6, .8, 1, 1.25, 1.5, 1.8, 2.2, 2.7, 3.5, 5, 99]


def learn(rows):
    """→ {'up'|'down': [(z의 가운데, 닿은 비율)]}. z가 커질수록 비율이 줄도록만 다듬는다"""
    out = {}
    for name, sign in (('up', 1), ('down', -1)):
        cells = {}
        for _, g, v, hit in rows:
            if g * sign > 0 and v > 0:
                z = abs(math.log1p(g)) / v / watch.SPAN ** .5
                cells.setdefault(next(i for i, e in enumerate(EDGES[1:]) if z < e), []).append((z, hit))
        pts = []
        for _, c in sorted(cells.items()):
            if len(c) >= 300:
                pts.append([round(statistics.median(z for z, _ in c), 3), round(min(pts[-1][1] if pts else 1, statistics.fmean(h for _, h in c)), 3)])
        out[name] = pts
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out')
    ap.add_argument('names', nargs='*')
    o = ap.parse_args()
    rows = asks(o.names)
    a, b = [r for r in rows if r[0] < SPLIT], [r for r in rows if r[0] >= SPLIT]
    t = learn(a)
    brier = lambda q: statistics.fmean((watch.reach(g, v, t) - hit) ** 2 for _, g, v, hit in q)  # noqa: E731
    base = {g: statistics.fmean(r[3] for r in a if r[1] == g) for g in GAPS}
    cells = {}
    for _, g, v, hit in b:
        p = watch.reach(g, v, t)
        cells.setdefault(min(9, int(p * 10)), []).append((p, hit))
    table = [{'n': len(v), 'said': round(statistics.fmean(p for p, _ in v), 3), 'was': round(statistics.fmean(h for _, h in v), 3)} for _, v in sorted(cells.items())]
    side = {s: [round(statistics.fmean(watch.reach(g, v, t) for _, g, v, _ in q), 3), round(statistics.fmean(h for *_, h in q), 3)] for s, q in (('위', [r for r in b if r[1] > 0]), ('아래', [r for r in b if r[1] < 0]))}
    res = {'table_learned': t, 'same_as_code': t == watch.TABLE, 'learn': len(a), 'check': len(b), 'brier': round(brier(b), 4), 'brier_by_gap': round(statistics.fmean((base[g] - h) ** 2 for _, g, _, h in b), 4), 'table': table, 'side': side}
    res['ok'] = all(abs(x['said'] - x['was']) <= .07 for x in table if x['n'] > 500) and res['brier'] <= res['brier_by_gap']
    text = json.dumps(res, ensure_ascii=False, indent=1)
    print(text)
    if o.out:
        with open(o.out, 'w', encoding='utf-8') as f:
            f.write(text + '\n')


if __name__ == '__main__':
    main()
