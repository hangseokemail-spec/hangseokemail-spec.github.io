#!/usr/bin/env python3
"""매일 판정(live.py)이 경쟁장(build.py)과 같은 값을 내는지: 한 날을 골라 같은 종목으로 두 길을 견준다."""
import json
import os
import sys

import numpy as np

import live

z, g = np.load(os.path.join(os.environ['BT_DATA'], 'B.npz')), np.load(os.path.join(os.environ['BT_GENES'], 'genes.npz'))
day = sys.argv[1] if len(sys.argv) > 1 else '2024-06-28'
t = list(g['dates'].astype(str)).index(day)
S = np.where(g['use'][:, t])[0]
GX, GA, GT = g['X'][:, S, t], g['A'][:, S, t].astype(int), g['tick'][S].astype(str)
Z = {k: z[k] for k in 'OHLCV'}
T, D = list(z['tick'].astype(str)), z['dates'].astype(str)
n = list(D).index(day) + 1
P = {k: Z[k][:, n - live.DAYS:n] for k in 'OHLCV'}
B = {}
for s in GT:
    i = T.index(s)
    k = np.isfinite(P['C'][i]) & np.isfinite(P['O'][i])
    B[T[i]] = dict(date=D[n - live.DAYS:n][k].tolist(), **{a: P[b][i][k].astype(float) for a, b in (('open', 'O'), ('high', 'H'), ('low', 'L'), ('close', 'C'), ('volume', 'V'))})
names = g['names'].astype(str)
V, m = live.genes(B, list(names))
edges = json.load(open(os.path.join(live.HERE, 'edges.json')))
fz = json.load(open(os.path.join(live.HERE, 'frozen.json')))
used = {fz['names'][x[0] // 2] for c in fz['team'] for x in c['g']['terms'] + c['g']['gate']}
rows = []
for i, x in enumerate(names):
    a, b = np.corrcoef(live.spot(V[x]), GX[i])[0, 1], np.abs(live.level(V[x], np.array(edges[x])) - GA[i]).mean()
    rows.append((round(float(a), 3), round(float(b), 1), x, x in used))
rows.sort()
print(day, len(S), '종목. 어긋난 지표:', [r for r in rows if r[0] < .97 or r[1] > 6])
print('도전자가 쓰는 지표', len(used), '가장 낮은 일치', rows[[r[3] for r in rows].index(True)])
bad = [r for r in rows if r[3] and (r[0] < .9 or r[1] > 12)]
sys.exit(1 if bad else 0)
