#!/usr/bin/env python3
"""뽑혔는지와 상관없이 한국 것과 외국 것의 평소 모습이 어떻게 다른지 본다. 같은 갈래(유튜브, 앱, 게임)끼리만 견준다. 살펴보기용이다.
  python3 한국버릇.py 표.jsonl --out 한국버릇.json     표는 한국표.py가 만든 것. 몫은 한국 것과 외국 것을 하나씩 꺼냈을 때 한국 쪽이 클 비율. 같은 곳에서 만든 것은 가운데값 하나로 모아 센다"""
import argparse, collections, json
import numpy as np
from scipy import stats
import 요소분석 as Y


def main(a):
    G = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in map(json.loads, open(a.table, encoding='utf-8')):
        if r['same']: G[r['same'], r['where']][r['cl']].append(r['v'])
    O = {}
    for f in Y.E:
        e = {}
        for c in ('유튜브', '앱', '게임'):
            x, y = ([np.median(v) for v in ([t[f] for t in L if t.get(f) is not None] for L in G[c, w].values()) if v] for w in ('한국', '외국'))
            if min(len(x), len(y)) < 15: continue
            u = stats.mannwhitneyu(x, y); e[c] = [float(u.statistic / len(x) / len(y)), float(u.pvalue), float(np.median(x)), float(np.median(y)), len(x), len(y)]
        O[f] = e
    n = sum(len(e) for e in O.values()); json.dump(O, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False)
    for f, e in sorted(O.items(), key=lambda z: -min([abs(v[0] - .5) for v in z[1].values()] or [0])):
        s = {v[0] > .5 for v in e.values()}
        if any(v[1] * n < .05 for v in e.values()): print('한 방향' if len(s) == 1 and len(e) == 3 else '', f, ' | '.join(f"{c} {v[0]:.2f}{'*' if v[1] * n < .05 else ''} {v[2]:.3g} 대 {v[3]:.3g} ({v[4]}, {v[5]})" for c, v in e.items()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('table'); p.add_argument('--out', required=True); main(p.parse_args())
