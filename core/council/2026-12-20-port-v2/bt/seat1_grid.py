# 연구석 1 — 1단 격자: 점수식 × 보유 수 × 버팀 폭 × 절대 추세 문 × 자산별 빠른 출구 × 유니버스 (갈아탈 곳 BIL, 주 1회)
import json, itertools, sys, numpy as np
from multiprocessing import Pool
from seat1_engine import *
P0, P1 = D('2021-01-04'), D('2024-12-31') + 1
def one(kw):
    r, c, W, T = run(**kw); o = report(r, c)
    x = r[P0:P1]; o['샤프_고르기'] = float(x.mean() / x.std() * np.sqrt(252)); o['kw'] = kw
    o['일수익_고르기'] = None
    o['평균현금'] = round(float(W[T.index('BIL')][D('2007-01-03'):].mean() + W[T.index('SHY')][D('2007-01-03'):].mean()) * 100, 1)
    return o
if __name__ == '__main__':
    stage = sys.argv[1] if len(sys.argv) > 1 else '1'
    if stage == '1':
        G = [dict(score_k=s, K=k, buf=b, filt=f, fast=fa, uni=u) for s, k, b, f, fa, u in itertools.product(
            ['k13612', 'a3612', 'a136', 'r126', 'va'], [4, 5, 6, 7, 8, 9], [0, 2, 4], ['sma', 'sma12', 'half', 'none'], [None, -.03, -.05], ['long', 'dedup'])]
    else:
        base = json.load(open('seat1_grid1_top.json'))
        G = []
        for kw in base:
            for fb, F in itertools.product(['BIL', 'SHY', 'DEFX', 'DEFC'], [5, 10, 21]):
                k2 = dict(kw); k2.update(fb=fb, F=F); G.append(k2)
    with Pool(4) as p: res = p.map(one, G, chunksize=8)
    json.dump(res, open(f'seat1_grid{stage}.json', 'w'), ensure_ascii=False, default=float)
    print(len(res))
