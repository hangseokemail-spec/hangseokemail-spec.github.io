#!/usr/bin/env python3
"""아스트라가 어느 쪽인지 모른 채 매긴 인기 짝의 점수와 표시를 답과 맞춘다.
  python3 가린짝.py 답.json pop점수.txt pop표.txt"""
import collections, json, re, sys
import numpy as np
from scipy import stats

K = json.load(open(sys.argv[1], encoding='utf-8')); S = {int(a): (float(b), c == 'T') for a, b, c in re.findall(r'(\d{3}) ([\d.]+) ([TF])', open(sys.argv[2]).read())}
R = [x.split() for x in open(sys.argv[3]) if x.strip()]; M = {int(r[0]): dict(zip(R[0], map(int, r[1]))) for r in R[1:]}; P = collections.defaultdict(dict)
for k, v in K.items(): P[v['pair']][v['side']] = (int(k[:3]), v['갈래'])
A = list(P.values())


def sc(ps):
    d = np.array([S[p['인기'][0]][0] - S[p['평범'][0]][0] for p in ps]); w, l = int((d > 0).sum()), int((d < 0).sum()); c = stats.binomtest(w, w + l)
    return f'{len(d)}쌍, 많이 뽑힌 쪽 점수가 높음 {w} 낮음 {l} 같음 {len(d) - w - l}, {100 * (w + .5 * (len(d) - w - l)) / len(d):.0f}% p {c.pvalue:.3f} 평균 차 {d.mean():+.2f}'


print(len(S), len(M)); print('모두', sc(A)); print('아는 작품 뺌', sc([p for p in A if not any(S[p[s][0]][1] for s in p)]))
for g in dict.fromkeys(p['인기'][1] for p in A): print(g, sc([p for p in A if p['인기'][1] == g]))
T = []
for f in R[0]:
    a = [(M[p['인기'][0]][f], M[p['평범'][0]][f]) for p in A]; b, c = sum(x > y for x, y in a), sum(x < y for x, y in a)
    z = [(S[k][0], M[k][f]) for k in M]; hi = [s for s, v in z if v]; lo = [s for s, v in z if not v]
    T.append((stats.binomtest(b, b + c).pvalue if b + c else 1, f, b, c, round(100 * np.mean([x for x, _ in a])), round(100 * np.mean([y for _, y in a])), round(np.mean(hi) - np.mean(lo), 2) if hi and lo else None))
for x in sorted(T): print('p %.3f %s 많이 뽑힌 쪽에만 %d, 평범한 쪽에만 %d, 있음 %d%% 대 %d%%, 있을 때 점수 차 %s' % x)
