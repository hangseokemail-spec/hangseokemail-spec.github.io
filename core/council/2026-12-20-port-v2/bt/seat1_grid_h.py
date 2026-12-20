# 연구석 1 — 혼합판(AI 축 + 회전) 격자
import json, itertools, numpy as np
from multiprocessing import Pool
from seat1_hybrid import *
P0, P1 = D('2021-01-04'), D('2024-12-31') + 1
CORE = {'fix2': dict(fixed=['SMH', 'QQQ']), 'dyn1': dict(cn=1), 'dyn2': dict(cn=2), 'dyn3': dict(cn=3)}
def one(a):
    c, cw, cr, K, b, sk, cf, F = a
    kw = dict(CORE[c]); kw.update(cw=cw, crule=cr, K=K, buf=b, score_k=sk, core_free=cf, fb='BIL' if cf == 'rot' else 'DEFX', F=F)
    r, n, W, T = run2(**kw); o = report(r, n); x = r[P0:P1]
    o['샤프_고르기'] = float(x.mean() / x.std() * np.sqrt(252)); o['왜도'] = float(((x - x.mean()) ** 3).mean() / x.std() ** 3); o['첨도'] = float(((x - x.mean()) ** 4).mean() / x.std() ** 4)
    o['kw'] = dict(core=c, cw=cw, crule=cr, K=K, buf=b, score_k=sk, core_free=cf, F=F)
    return o
if __name__ == '__main__':
    G = list(itertools.product(CORE, [.3, .4, .5, .6], ['sma', 'fast', 'fastsma'], [4, 5, 6], [2, 4], ['k13612', 'a3612'], ['rot', 'fb'], [5, 10]))
    with Pool(4) as p: res = p.map(one, G, chunksize=16)
    json.dump(res, open('seat1_grid_h.json', 'w'), ensure_ascii=False, default=float); print(len(res))
