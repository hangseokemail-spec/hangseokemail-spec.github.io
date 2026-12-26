#!/usr/bin/env python3
"""한국물음.md의 셈. 묶음마다 한국과 외국을 따로 합치고, 같은 갈래(유튜브, 앱, 게임)에서 차이를 본다.
  python3 한국견주기.py 표.jsonl --out 한국결과.json     표에는 where(한국|외국)와 same(견줄 갈래 이름 또는 null), new(새로 받은 것)가 더 있다"""
import argparse, collections, json
import numpy as np
import 요소분석 as Y
from 묶음견주기 import B, comp


def main(a):
    G = collections.defaultdict(list); O = {'묶음': {}, '요소': {}, '짝 수': {}}
    for r in map(json.loads, open(a.table, encoding='utf-8')): G[r['dom']].append(r)
    Ds = {d: Y.Dom('인기', d, v) for d, v in G.items()}; W = {d: v[0] for d, v in G.items()}; O['짝 수'] = {d: len(v) // 2 for d, v in G.items()}
    def both(z):
        q = {d: z(D) for d, D in Ds.items()}; e = {'dom': {}}
        S = {d: D.diff(q[d]) for d, D in Ds.items()}; H = [{d: D.diff(q[d], D.half == i)[:2] for d, D in Ds.items()} for i in (0, 1)]
        for d, D in Ds.items():
            P = collections.defaultdict(dict)
            for i in np.where(np.isfinite(q[d]))[0]: P[D.pair[i]][D.y[i]] = q[d][i]
            s = np.array([p[1] - p[0] for p in P.values() if len(p) == 2]); e['dom'][d] = [*S[d][:3], float(((s > 0) + .5 * (s == 0)).mean()) if len(s) else None, len(s)]
        pick = lambda T, f: Y.meta(*np.array([T[d][:2] for d in Ds if f(W[d])]).T)
        e['한국'], e['외국'] = [pick(S, lambda w: w['where'] == c) for c in ('한국', '외국')]; e['새 한국'] = pick(S, lambda w: w['new']); e['반'] = [{c: pick(T, lambda w: w['where'] == c) for c in ('한국', '외국')} for T in H]
        x = []
        for c in ('유튜브', '앱', '게임'):  # 같은 갈래 안에서 먼저 합치고 뺀다
            m = []
            for w in ('한국', '외국'):
                v = np.array([S[d][:2] for d in Ds if W[d]['where'] == w and W[d]['same'] == c]); k = v[:, 1] ** -2.; m.append(((k * v[:, 0]).sum() / k.sum(), k.sum() ** -.5))
            x.append((m[0][0] - m[1][0], np.hypot(m[0][1], m[1][1])))
        e['차이'], e['차이 갈래'] = Y.meta(*np.array(x).T), x; return e
    for nm, L in B.items(): O['묶음'][nm] = both(lambda D: comp(D, L))
    for j, f in enumerate(Y.E): O['요소'][f] = both(lambda D: D.Z[:, j])
    for T in ('묶음', '요소'):
        for c in ('한국', '외국', '차이'):
            for e, p in zip(O[T].values(), Y.holm([e[c]['p'] if e[c] else 1 for e in O[T].values()])): e[c + ' holm'] = float(p)
    json.dump(O, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, default=float); print(O['짝 수'])
    f = lambda m: f"{m['d']:+.2f} {round(m['same'] * m['k'])}/{m['k']}" if m else '-'
    for T in ('묶음', '요소'):
        for nm, e in O[T].items(): print(nm, *(f"| {c} {f(e[c])} holm{e[c + ' holm']:.3f}" for c in ('한국', '외국', '차이')), '| 새', f(e['새 한국']), 'p%.4f' % (e['새 한국']['p'] if e['새 한국'] else 1), '| 반', *(f(h[c]) for h in e['반'] for c in ('한국', '외국')))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('table'); p.add_argument('--out', required=True); main(p.parse_args())
