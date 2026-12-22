"""번식(실제) → 졸업 시험 → S&P 확인. python3 real.py <csv 폴더> <결과 폴더> breed|exam"""
import json, os, sys
from multiprocessing import Pool
from evo import *

def breed(a):
    M, seed, gens = a
    tr, _ = split(build(M)); e = Env(tr); return evolve(e, seed, gens)

def ridge(e, lam):
    import numpy as np
    Z = np.c_[np.ones(len(e.lb)), e.lb, e.Z]; b = np.zeros(Z.shape[1]); b[1] = 1; y, w = e.S['y'], e.w; b0 = b.copy()
    for _ in range(30):
        p = sg(Z @ b); G = Z.T @ (w * (p - y)); H = (Z * (w * p * (1 - p))[:, None]).T @ Z; L = np.diag([1e-6, 1e-6] + [lam] * e.Z.shape[1])
        b = b - np.linalg.solve(H + L, G + L @ (b - b0))
    return b

if __name__ == '__main__':
    M = load(sys.argv[1]); out = sys.argv[2]; S = build(M); tr, te = split(S); us = cut(S, (S['mk'] == 'GSPC') & (S['yr'] >= 1967))
    for n, q in (('번식장', tr), ('졸업 시험', te), ('S&P', us)): print(n, '나라', len(set(q['mk'])), '국면', len(set(q['g'])), '반등', len(set(q['rb'])), '날', len(q['y']))
    e = Env(tr)
    if sys.argv[3] == 'breed':
        with Pool(4) as P: R = P.map(breed, [(M, s, 150) for s in range(4)], chunksize=1)
        A = {}
        for a, h, n in R:
            for c, v in a.items():
                if c not in A or v[0] > A[c][0]: A[c] = v
        L = sorted(A.values(), key=lambda v: -v[0])
        json.dump(dict(tried=sum(r[2] for r in R), hist=[r[1][::10] for r in R], rules=[dict(fit=v[0], rule=v[1], gen=v[2]) for v in L], mu=e.mu.tolist(), sd=e.sd.tolist()), open(out + '/breed.json', 'w'))
        rr = np.random.default_rng(99); Q = max((rand(rr) for _ in range(sum(r[2] for r in R) // 4)), key=e.fit); json.dump(Q, open(out + '/random.json', 'w'))
        base = e.fit(SEED[0]); print('시도', sum(r[2] for r in R), '지금 규칙', round(base, 4), '무작위 1등', round(e.fit(Q), 4))
        for v in L[:12]: print(round(v[0], 4), v[2], round(v[1]['k'], 2), v[1]['c'], [(FE[t[0]], '=><'[t[1]], *t[2:]) for t in v[1]['t']])
    else:
        B = json.load(open(out + '/breed.json')); base = SEED[0]
        fitkc = max((dict(k=k, c=c, t=[]) for k in np.arange(0, 2.01, .05) for c in np.arange(-1, 1.51, .05)), key=e.fit)
        lam = 30.0; rb = ridge(e, lam)
        res = {}
        for nm, q in (('졸업', te), ('S&P', us)):
            t = Env(q, e); p0 = t.p(base); w = t.w; C = {'진화 1등': t.p(B['rules'][0]['rule']), '무작위 1등': t.p(json.load(open(out + '/random.json'))), '기울기·상수만': t.p(fitkc),
                '릿지': sg(np.c_[np.ones(len(t.lb)), t.lb, t.Z] @ rb), '200일선': np.where(q['over'], .8, .4), '폭 절반': np.where(q['frac'] > .5, .7, .3), '평균 비율': np.full(len(p0), np.average(tr['y'], weights=e.w)),
                '생존 규칙 평균': np.mean([t.p(r['rule']) for r in B['rules']], 0)}
            res[nm] = {'지금': [t.brier(p0), first_calls(q, p0)]}
            for k, p in C.items(): res[nm][k] = [t.brier(p), t.brier(p0) - t.brier(p), boot(q, (p0 - q['y']) ** 2 - (p - q['y']) ** 2, w), first_calls(q, p)]
            print(nm); [print('  ', k, v) for k, v in res[nm].items()]
        F = sorted(f['test'] for f in json.load(open(out + '/fake.json'))); print('가짜 세계', [round(x, 4) for x in F]); print('기울기·상수', fitkc)
        json.dump(res, open(out + '/exam.json', 'w'), ensure_ascii=False, indent=1)
