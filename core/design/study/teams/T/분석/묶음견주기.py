#!/usr/bin/env python3
"""함께 다니는 요소를 묶고, 묶음마다 심사와 인기에서 어느 쪽에 많은지 견준다. 한국 것만도 따로 셈한다.
  python3 묶음견주기.py 표.jsonl --out 묶음결과.json"""
import argparse, collections, json
import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform
import 요소분석 as Y

# 앞의 세 묶음은 상관으로 나온 것이고, 나머지는 홀로 다니거나 뜻이 분명한 요소다
B = {'조용함': 'empty flat color_1 subj_clear -edge -color_n -hue_n', '진함': 'C_mean C_p95 vivid', '명암': 'L_sd squint top2_dL', '글자 가짓수': 'text_n text_sizes', '큰 글자': 'text_max', '글자 대비': 'text_contrast', '얼굴 수': 'face_n', '줄 맞춤': 'align', '제목 뒤 어지러움': 'title_clutter', '주인공의 색 차': 'subj_dE'}


def comp(D, L): return Y.zrank(np.nanmean(np.column_stack([Y.sgn(D, f) for f in L.split()]), 1))


def groups(M):
    M = np.nan_to_num(M); D = 1 - np.abs(M); np.fill_diagonal(D, 0); return fcluster(linkage(squareform(np.clip((D + D.T) / 2, 0, 1), checks=False), 'average'), .6, 'distance')


def main(a):
    G = collections.defaultdict(list); O = {'묶음': [], '견줌': {}}
    for r in map(json.loads, open(a.table, encoding='utf-8')): G[r['axis'], r['dom']].append(r)
    Ds = [Y.Dom(*k, v) for k, v in G.items()]; C = np.nan_to_num(np.nanmedian(Y.corr(Ds), 0)); g = groups(C); h = [groups(np.nanmedian(Y.corr(Ds, i), 0)) for i in (0, 1)]
    same = lambda x: x[:, None] == x[None]; u = np.triu_indices(len(g), 1); O['두 절반에서 같은 묶음인 짝의 몫'] = float((same(h[0]) == same(h[1]))[u].mean())
    for k in np.unique(g): O['묶음'].append([Y.E[i] for i in np.where(g == k)[0]])
    w = np.clip(np.linalg.eigvalsh(C + np.diag(1 - np.diag(C)))[::-1], 0, None); O['따로 움직이는 갈래 수'] = float(w.sum() ** 2 / (w ** 2).sum())
    for only in ('모두', '한국'):
        T = []
        for nm, L in B.items():
            e = {}
            for ax in ('심사', '인기'):
                x = []; hs = [[], []]; dom = {}
                for (A, d), v in G.items():
                    if A != ax: continue
                    if only == '한국':
                        n = collections.Counter(r['pair'] for r in v if r['kr']); v = [r for r in v if r['kr'] and (ax == '심사' or n[r['pair']] == 2)]
                    if min(sum(r['y'] for r in v), sum(1 - r['y'] for r in v)) < 25: continue
                    D = Y.Dom(ax, d, v); z = comp(D, L); q = D.diff(z); x.append(q[:2]); dom[d] = [round(float(q[0]), 3), round(float(q[1]), 3), float(q[2]), q[3]]
                    if ax == '인기':
                        P = collections.defaultdict(dict)
                        for i in np.where(np.isfinite(z))[0]: P[D.pair[i]][D.y[i]] = z[i]
                        s = np.array([p[1] - p[0] for p in P.values() if len(p) == 2]); dom[d].append(round(float(((s > 0) + .5 * (s == 0)).mean()), 3))
                    else: s = np.isfinite(z); dom[d].append(round(Y.auc(D.y[s], z[s]), 3))
                    for i in (0, 1): hs[i].append(D.diff(z, D.half == i)[:2])
                e[ax] = {'all': Y.meta(*np.array(x).T), 'half': [Y.meta(*np.array(q).T) for q in hs], 'dom': dom}
            s, p = e['심사']['all'], e['인기']['all']; sd = lambda m: (m['hi'] - m['lo']) / 3.92
            if s and p: e['두 축의 차이 p'] = float(2 * Y.stats.norm.sf(abs(s['d'] - p['d']) / np.hypot(sd(s), sd(p))))
            T.append((nm, e))
        for ax in ('심사', '인기'):
            for (nm, e), q in zip(T, Y.holm([e[ax]['all']['p'] if e[ax]['all'] else 1 for _, e in T])): e[ax]['holm'] = float(q)
        O['견줌'][only] = dict(T)
    json.dump(O, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float); print(O['묶음'], O['두 절반에서 같은 묶음인 짝의 몫'], O['따로 움직이는 갈래 수'])
    f = lambda m: f"{m['d']:+.2f}[{m['lo']:+.2f},{m['hi']:+.2f}] 같은방향 {round(m['same'] * m['k'])}/{m['k']}" if m else '-'
    for only, T in O['견줌'].items():
        for nm, e in T.items(): print(only, nm, *(f"| {ax} {f(e[ax]['all'])} holm{e[ax]['holm']:.3f} 절반 {' '.join('%+.2f' % q['d'] if q else '-' for q in e[ax]['half'])}" for ax in ('심사', '인기')), '| 차이 p %.4f' % e.get('두 축의 차이 p', 1))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('table'); p.add_argument('--out', required=True); main(p.parse_args())
