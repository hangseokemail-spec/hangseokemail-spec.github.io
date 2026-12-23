#!/usr/bin/env python3
"""도전자의 오늘. frozen.json에 못 박은 규칙들로 오늘 점수를 매겨 ../log/challenger-<연도>.jsonl에 한 줄씩 남긴다(서버에서 매일).
  python3 ta/evo/live.py [--asof 날짜] [--print]
점수 = 규칙마다 그 규칙을 통과한 종목 안에서의 자리(0~100)를 평균한 값. 문에 걸리면 그 규칙에서는 0."""
import argparse
import json
import os
import pickle
import sys
import types
import warnings
from types import SimpleNamespace as NS

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'ind'), os.path.join(HERE, '..')]
import importlib      # noqa: E402

try:
    import numba      # noqa: F401
except ImportError:   # 서버에는 numba가 없다. 같은 코드를 느리게 돌린다
    m = types.ModuleType('numba')
    m.njit = lambda *a, **k: a[0] if a and callable(a[0]) else (lambda f: f)
    m.prange = range
    sys.modules['numba'] = m
    import plain  # noqa: F401

DAYS = 900                                                                         # 지표 계산에 쓰는 지난 거래일


def load(tickers, asof):
    import data as D
    D.POOL_ONLY = True
    B, kept = {}, {}
    if os.environ.get('TA_BARS') and not asof:                                       # engine.py build가 방금 읽은 일봉
        with open(os.environ['TA_BARS'], 'rb') as f:
            kept = pickle.load(f)
    for t in tickers:
        try:
            b = kept.get(t) or D.bars(t, asof)
        except Exception as e:
            print(t, repr(e), file=sys.stderr)
            continue
        if b and len(b['close']) >= 300:
            B[t] = {k: np.array(b[k][-DAYS:], float) if k != 'date' else b[k][-DAYS:] for k in ('date', 'open', 'high', 'low', 'close', 'volume')}
            B[t]['top'] = b.get('top') or max(b['close'])                            # 가진 자료 전체의 최고 종가
    day = max(b['date'][-1] for b in B.values())
    return {t: b for t, b in B.items() if b['date'][-1] == day}, day


def index(B):
    """시장(거래대금 가중)과 업종(고르게) 지수. build.py와 같은 방법."""
    with open(os.path.join(HERE, 'sector.json'), encoding='utf-8') as f:
        S = json.load(f)
    T, D = list(B), sorted({d for b in B.values() for d in b['date']})[-DAYS:]
    at = {d: i for i, d in enumerate(D)}
    C, V = np.full((len(T), len(D)), np.nan), np.zeros((len(T), len(D)))
    for i, t in enumerate(T):
        k = [(at[d], j) for j, d in enumerate(B[t]['date']) if d in at]
        a, j = map(list, zip(*k))
        C[i, a], V[i, a] = B[t]['close'][j], (B[t]['close'] * B[t]['volume'])[j]
    r = np.clip(C[:, 1:] / C[:, :-1] - 1, -.5, .5)
    s = np.cumsum(np.concatenate([np.zeros((len(T), 1)), V], 1), 1)
    dv = np.stack([(s[:, i + 1] - s[:, max(0, i - 59)]) / min(60, i + 1) for i in range(len(D))], 1)
    w = np.where(np.isfinite(r), dv[:, :-1], 0)
    m = np.r_[0, np.nansum(w * np.nan_to_num(r), 0) / np.maximum(w.sum(0), 1e-9)]
    K = sorted(set(S.values()))
    g = np.array([K.index(S[t]) if t in S else -1 for t in T])
    G = np.stack([np.r_[0, np.nan_to_num(np.nanmean(np.where((g == k)[:, None], r, np.nan), 0))] for k in range(len(K))])
    for i in np.where(g < 0)[0]:
        ok = np.isfinite(r[i])
        ok &= np.cumsum(ok) <= 500
        g[i] = np.argmax([np.corrcoef(r[i][ok] - m[1:][ok], x[1:][ok] - m[1:][ok])[0, 1] for x in G])
    return D, np.cumprod(1 + m) * 100, np.cumprod(1 + G, 1) * 100, dict(zip(T, g))


def genes(B, need):
    """필요한 지표의 오늘 값만 셈한다. need: 지표 이름들"""
    warnings.filterwarnings('ignore')
    D, m, G, g = index(B)
    at, out, mods = {d: i for i, d in enumerate(D)}, {n: [] for n in need}, None
    files = sorted(p[:-3] for p in os.listdir(os.path.join(HERE, 'ind')) if p.endswith('.py'))
    for t, b in B.items():
        k = [j for j, d in enumerate(b['date']) if d in at]
        ix = [at[b['date'][j]] for j in k]
        x = NS(o=b['open'][k], h=b['high'][k], l=b['low'][k], c=b['close'][k], v=b['volume'][k] + 1., m=m[ix], g=G[g[t]][ix])
        if mods is None:                                                             # 필요한 지표가 든 파일만 고른다
            mods = [M for M in (importlib.import_module(f) for f in files) if set(M.calc(x)) & set(need)]
        v = {}
        for M in mods:
            v.update(M.calc(x))
        for n in need:
            out[n].append(float(v[n][-1]))
    return {n: np.array(v) for n, v in out.items()}, m


def spot(v):
    """그날 종목들 가운데 자리(1~254, 자료 없음 0). build.py의 X와 같다."""
    ok = np.isfinite(v)
    u, inv, cnt = np.unique(v[ok], return_inverse=True, return_counts=True)
    mid, out = np.cumsum(cnt) - (cnt + 1) / 2, np.zeros(len(v), int)
    out[ok] = 1 + np.minimum(mid[inv] / max(ok.sum(), 1) * 254, 253).astype(int)
    return out


def level(v, q):
    """지난 값들 가운데 자리. build.py의 A와 같다."""
    g = (np.searchsorted(q, v, 'left') + np.searchsorted(q, v, 'right')) / 2 / max(len(q), 1)
    return np.where(np.isfinite(v), 1 + np.minimum(np.where(np.isfinite(v), g, 0) * 254, 253).astype(int), 0)


def points(rules, names, V, edges, bull):
    """종목마다 규칙별 자리(0~100)"""
    from lut import lut
    n = len(next(iter(V.values())))
    code, rows = {}, []
    def gene(i):
        if i not in code:
            x = names[i // 2]
            code[i] = level(V[x], np.array(edges[x])) if i % 2 else spot(V[x])
        return code[i]
    for g in rules:
        L, ok = lut(g['terms'])[1 if bull else 0], np.ones(n, bool)
        s = sum(L[j][gene(t[0])] for j, t in enumerate(g['terms']))
        for i, a, b in g['gate']:
            ok &= (gene(i) >= max(1, a)) & (gene(i) <= b)
        o = np.zeros(n)
        if ok.any():
            o[ok] = [100 * ((s[ok] < x).sum() + .5 * (s[ok] == x).sum()) / ok.sum() for x in s[ok]]
        rows.append(o)
    return np.array(rows)


def today(asof=None):
    with open(os.path.join(HERE, 'frozen.json'), encoding='utf-8') as f:
        fz = json.load(f)
    import engine
    with open(os.path.join(HERE, 'edges.json'), encoding='utf-8') as f:
        edges = json.load(f)
    B, day = load(sorted(engine.companies()), asof)
    rules, names = [c['g'] for c in fz['team']], fz['names']
    need = sorted({names[x[0] // 2] for g in rules for x in g['terms'] + g['gate']})
    V, m = genes(B, need)
    P = points(rules, names, V, edges, bool(m[-1] > m[-200:].mean()))
    return day, fz, list(B), P


def main(a):
    day, fz, T, P = today(a.asof)
    s = P.mean(0)
    o = np.argsort(-s)
    row = dict(d=day, frozen=fz['at'], buy={T[i]: round(float(s[i])) for i in o}, solo={T[i]: round(float(P[fz['solo']][i])) for i in np.argsort(-P[fz['solo']])[:40]})
    if a.print:
        print(day, len(T), [(T[i], round(float(s[i]), 1)) for i in o[:15]])
        return
    p = os.path.join(HERE, '..', 'log', f'challenger-{day[:4]}.jsonl')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    old = [x for x in open(p, encoding='utf-8') if json.loads(x)['d'] != day] if os.path.exists(p) else []
    with open(p, 'w', encoding='utf-8') as f:
        f.writelines(sorted(old + [json.dumps(row, separators=(',', ':')) + '\n'], key=lambda x: json.loads(x)['d']))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--asof')
    p.add_argument('--print', action='store_true')
    main(p.parse_args())
