#!/usr/bin/env python3
"""유전자 재료 만들기: 지표 파일(ind/*.py)을 모두 돌려 종목 × 날 × 지표 표를 0~255 두 가지로 저장한다.
  x = 그날 대상 종목 가운데 몇 번째인가(견주기)    a = 번식장 값들 가운데 몇 번째인가(문턱)   0 = 자료 없음
사용: BT_DATA=<B.npz가 있는 폴더> BT_OUT=<결과 폴더> BT_WORKERS=4 python3 build.py"""
import glob
import importlib
import json
import os
import sys
import warnings
import zlib
from multiprocessing import Pool
from types import SimpleNamespace as NS

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, 'ind')]
from kit import low, sma      # noqa: E402

DATA, OUT, W = os.environ.get('BT_DATA', '.'), os.environ.get('BT_OUT', 'out'), int(os.environ.get('BT_WORKERS', '4'))
START, FROM, TOP, BREED_END = '2016-06-01', '2018-01-02', 500, '2023-12-31'


def modules():
    return [(n, importlib.import_module(n)) for n in sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(HERE, 'ind', '*.py')))]


def load():
    z = np.load(os.path.join(DATA, 'B.npz'))
    D, T = z['dates'].astype(str), z['tick'].astype(str)
    a = np.searchsorted(D, START)
    return D[a:], T, {k: z[k][:, a:] for k in 'OHLCV'}


def one(j):
    s, x, spy, grp, take = j
    warnings.filterwarnings('ignore')
    O, H, L, C, V = (x[k].astype(float) for k in range(5))
    ix = np.where(np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C) & np.isfinite(spy) & (C > 0))[0]
    if len(ix) < 300:
        return s, None, None
    b = NS(o=O[ix], h=np.maximum(H[ix], np.maximum(O[ix], C[ix])), l=np.minimum(L[ix], np.minimum(O[ix], C[ix])), c=C[ix], v=np.nan_to_num(V[ix]) + 1., m=spy[ix], g=grp[ix])
    cols = {}
    for _, m in modules():
        cols.update(m.calc(b))
    out = np.full((len(cols), take.stop - take.start), np.nan, np.float32)
    k = ix >= take.start
    for i, v in enumerate(cols.values()):
        out[i, ix[k] - take.start] = v[k]
    return s, list(cols), out


def market(C, dv, rk):
    """시장 지수 대신: 전날 거래대금 상위 500곳의 하루 수익을 거래대금으로 가중해 이은 값."""
    m = np.ones(C.shape[1]) * 100
    for t in range(1, len(m)):
        r = C[:, t] / C[:, t - 1] - 1
        k = (rk[:, t - 1] < TOP) & np.isfinite(r) & (dv[:, t - 1] > 0)
        m[t] = m[t - 1] * (1 + (np.sum(r[k] * dv[k, t - 1]) / np.sum(dv[k, t - 1]) if k.any() else 0))
    return m


def groups(C, T, m, rk):
    """업종 11묶음. 업종을 모르는 종목은 하루 수익이 가장 닮은 업종에 넣는다. 업종 지수는 대상 종목을 고르게 담은 값."""
    with open(os.path.join(HERE, 'sector.json'), encoding='utf-8') as f:
        S = json.load(f)
    K = sorted(set(S.values()))
    g = np.array([K.index(S[t]) if t in S else -1 for t in T])
    r = np.full(C.shape, np.nan)
    r[:, 1:] = np.clip(C[:, 1:] / C[:, :-1] - 1, -.5, .5)
    big = np.concatenate([np.zeros((len(T), 1), bool), rk[:, :-1] < TOP], 1)
    def idx(g):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            return np.nan_to_num(np.stack([np.nanmean(np.where(big & (g == k)[:, None], r, np.nan), 0) for k in range(len(K))]))
    x = idx(g)
    mk = np.r_[0, m[1:] / m[:-1] - 1]
    for s in np.where(g < 0)[0]:
        ok = np.isfinite(r[s])
        ok &= np.cumsum(ok) <= 500                                                  # 처음 두 해만 보고 정해 뒤의 일을 미리 쓰지 않는다
        g[s] = np.argmax([np.corrcoef(r[s][ok] - mk[ok], y[ok] - mk[ok])[0, 1] for y in x]) if ok.sum() > 60 else 0
    return g, np.cumprod(1 + idx(g), 1) * 100


def main():
    os.makedirs(OUT, exist_ok=True)
    D, T, P = load()
    n0 = np.searchsorted(D, FROM)
    C, V = P['C'].astype(float), P['V'].astype(float)
    dv = np.stack([sma(np.nan_to_num(c * v), 60) for c, v in zip(C, V)])
    r60 = np.stack([np.nan_to_num(np.diff(np.log(np.where(c > 0, c, np.nan)), prepend=np.nan)) for c in C])
    vol = np.sqrt(np.maximum(np.stack([sma(r * r, 60) for r in r60]), 0))
    rk = (-np.nan_to_num(dv, nan=-1)).argsort(0).argsort(0)
    spy = market(C, dv, rk)
    grp, line = groups(C, T, spy, rk)
    seen = np.cumsum(np.isfinite(C), 1)
    use = (rk < TOP) & (dv > 0) & np.isfinite(C) & (seen > 253) & (vol > .003)
    use = use[:, n0:]
    keep = np.where(use.any(1))[0]
    take = slice(n0, len(D))
    jobs = [(i, np.stack([P[k][s] for k in 'OHLCV']), spy, line[grp[s]], take) for i, s in enumerate(keep)]
    names, F = None, None
    with Pool(W) as p:
        for i, c, x in p.imap_unordered(one, jobs, chunksize=8):
            if x is None:
                continue
            if F is None:
                names, F = c, np.full((len(c), len(keep), len(D) - n0), np.nan, np.float32)
            F[:, i] = x
    use, half = use[keep], np.array([zlib.crc32(T[s].encode()) % 2 for s in keep])
    breed = use & (half == 0)[:, None] & (D[n0:] <= BREED_END)[None]
    X = np.zeros(F.shape, np.uint8)
    A = np.zeros(F.shape, np.uint8)
    edges, hold = {}, json.load(open(os.environ['BT_EDGES'])) if os.environ.get('BT_EDGES') else None      # 못 박은 규칙을 다시 잴 때는 옛 눈금을 쓴다
    for f in range(len(names)):
        v = np.where(use, F[f], np.nan)
        o = np.argsort(np.where(np.isfinite(v), v, np.inf), 0, kind='stable')
        r = np.empty_like(o)
        np.put_along_axis(r, o, np.arange(len(v))[:, None].repeat(v.shape[1], 1), 0)
        # 같은 값은 같은 자리(가운데)로
        sv = np.take_along_axis(np.where(np.isfinite(v), v, np.inf), o, 0)
        lo = np.zeros_like(o)
        for t in range(v.shape[1]):
            u, inv, cnt = np.unique(sv[:, t], return_inverse=True, return_counts=True)
            e = np.cumsum(cnt)
            lo[:, t] = (e - (cnt + 1) / 2)[inv]
        mid = np.take_along_axis(lo, r, 0)
        n = np.maximum(np.isfinite(v).sum(0), 1)
        X[f] = np.where(np.isfinite(v), 1 + np.minimum(mid / n * 254, 253).astype(int), 0)
        q = np.array(hold[names[f]]) if hold else np.unique(np.nanquantile(v[breed], np.linspace(0, 1, 255)[1:-1]))
        edges[names[f]] = [float(f'{x:.6g}') for x in q]
        g = (np.searchsorted(q, v, 'left') + np.searchsorted(q, v, 'right')) / 2 / max(len(q), 1)
        A[f] = np.where(np.isfinite(v), 1 + np.minimum(g * 254, 253).astype(int), 0)
    G = {k: P[k][keep][:, n0:].astype(np.float32) for k in 'OHLC'}
    s2 = sma(spy, 200)
    bull = (spy > s2)[n0:]
    above = np.stack([c > sma(c, 200) for c in C[keep]])[:, n0:]
    np.savez(os.path.join(OUT, 'genes.npz'), X=X, A=A, use=use, half=half, group=grp[keep], names=names, dates=D[n0:], tick=T[keep], bull=bull, spy=spy[n0:],
             breadth=(above & use).sum(0) / np.maximum(use.sum(0), 1), vol=vol[keep][:, n0:].astype(np.float32), dv=dv[keep][:, n0:].astype(np.float32), **G)
    with open(os.path.join(OUT, 'edges.json'), 'w') as f:                              # 매일 판정(live.py)이 쓰는 문턱 눈금
        json.dump(edges, f, separators=(',', ':'))
    if os.environ.get('BT_RAW'):
        np.save(os.path.join(OUT, 'raw.npy'), F)
    print(len(names), '지표', X.shape, '대상', int(use.sum()), '종목날', D[n0], D[-1], '빈칸 비율이 큰 지표', [(n, round(float(1 - np.isfinite(F[i][use]).mean()), 2)) for i, n in enumerate(names) if np.isfinite(F[i][use]).mean() < .97])


if __name__ == '__main__':
    main()
