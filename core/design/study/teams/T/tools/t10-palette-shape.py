"""팔레트의 보태기 계산: 두 색상 각도를 10도씩, 구조를 겹쳐 갖췄을 때의 점수, 색 놓는 순서. 쓰기: python t10-palette-shape.py <특징 npz> <낼 json>"""
import importlib.util, json, os, sys
import numpy as np
s = importlib.util.spec_from_file_location('c', os.path.join(os.path.dirname(os.path.abspath(__file__)), 't10-common.py'))
c = importlib.util.module_from_spec(s); s.loader.exec_module(c)
Z = np.load(sys.argv[1]); fn = [str(v) for v in Z['names']]; O = {}; rng = np.random.default_rng(20261223)
ci = lambda v: [round(float(x), 3) for x in np.percentile([v[rng.integers(0, len(v), len(v))].mean() for _ in range(1000)], [2.5, 97.5])]
def two(H, on):
    n = on.sum(1); out = np.full(len(H), np.nan)
    for i in np.where(n >= 2)[0]:
        a = np.sort(H[i][on[i]]); g = np.diff(np.r_[a, a[0] + 360]); q = np.argsort(g)[-2:]
        if g.sum() - g[q].sum() > 30: continue
        # 두 무리의 가운데 사이 각도. 무리마다 퍼짐이 작을 때만
        r = np.roll(a, -(q[0] + 1)); r = np.where(r < r[0], r + 360, r); k = (q[1] - q[0]) % len(a); d = r[k:].mean() - r[:k].mean(); d = min(d % 360, 360 - d % 360)
        out[i] = d
    return out
for n in ('mturk', 'kuler', 'cl_heart'):
    rgb, y, X = Z[n + '_rgb'], Z[n + '_y'], Z[n + '_X']; F = {f: X[:, i] for i, f in enumerate(fn)}; L, C, H = c.lch(c.oklab(rgb)); t = two(H, C >= .04); r = {}
    r['두 색상 각도(oklch)'] = [dict(at=[a, a + 10], n=int(m.sum()), z=round(float(y[m].mean()), 3), ci=ci(y[m])) for a in range(0, 180, 10) for m in [(t >= a) & (t < a + 10 + (a == 170))] if m.sum() >= 60]
    # 계산이 찾은 네 가지를 앞 절반에서 자르는 값을 정하고 뒤 절반에서 센다
    p = rng.permutation(len(y)); A, B = p[:len(p) // 2], p[len(p) // 2:]
    cut = {'가장 센 채도 낮음': ('C_max', 40, -1), '색상이 한쪽에 모임': ('hue_arc', 60, -1), '이웃 밝기 간격 고름': ('L_step_min', 50, 1), '이웃한 색이 부드럽게 이어짐': ('adj_ratio', 40, -1)}
    k = np.zeros(len(y)); cv = {}
    for nm, (f, q, sg) in cut.items(): th = np.percentile(F[f][A], q); k += sg * F[f] >= sg * th; cv[nm] = round(float(th), 3)
    r['자른 값'] = cv; r['갖춘 수마다 점수(뒤 절반)'] = [dict(갖춘_수=int(j), n=int(m.sum()), z=round(float(y[m].mean()), 3), ci=ci(y[m]), 위_20퍼센트에_드는_몫=round(float((y[m] > np.percentile(y, 80)).mean()), 3)) for j in range(5) for m in [B[k[B] == j]] if len(m) > 40 for m in [np.isin(np.arange(len(y)), m)]]
    # 같은 색을 놓는 순서만 다른 짝: 다섯 색이 같은 벌
    key = [tuple(sorted(map(tuple, v))) for v in (rgb * 255).round().astype(int)]; g = {}
    for i, v in enumerate(key): g.setdefault(v, []).append(i)
    g = [v for v in g.values() if len(v) > 1]; dd = np.array([[F['adj_ratio'][v[0]] - F['adj_ratio'][v[1]], y[v[0]] - y[v[1]]] for v in g]); r['색은 같고 순서만 다른 짝'] = len(dd)
    if len(dd) > 40: m = np.abs(dd[:, 0]) > .1; w = (np.sign(dd[m, 0]) != np.sign(dd[m, 1])).astype(float); r['부드러운 순서가 이긴 몫'] = [int(m.sum()), round(float(w.mean()), 3), ci(w)]
    # 밝기 바탕: 가장 밝은 색과 가장 어두운 색의 자리마다 점수
    e1, e2 = [.5, .75, .85, .93, 1.001], [0, .2, .3, .4, .55, .8]; r['가장 밝은 색 줄 x 가장 어두운 색 칸'] = dict(줄=e1, 칸=e2, z=[[round(float(y[m].mean()), 2) if m.sum() >= 50 else None for c0, c1 in zip(e2, e2[1:]) for m in [(F['L_max'] >= a0) & (F['L_max'] < a1) & (F['L_min'] >= c0) & (F['L_min'] < c1)]] for a0, a1 in zip(e1, e1[1:])])
    # 가장 센 색(포인트) 하나의 색상: 점수
    i = C.argmax(1); h = H[np.arange(len(H)), i]; on = C.max(1) > .08; r['가장 센 색의 색상(30도씩)'] = [dict(at=int(a), n=int(m.sum()), z=round(float(y[m].mean()), 3)) for a in range(0, 360, 30) for m in [on & (h >= a) & (h < a + 30)] if m.sum() >= 40]
    # 가장 센 채도와 둘째 채도의 차이(포인트 하나 구조)
    sc = np.sort(C, 1); one = (sc[:, 4] - sc[:, 3] > .05) & (sc[:, 3] < .09); r['포인트 하나 구조'] = {}
    for a, b in ((.05, .1), (.1, .15), (.15, .2), (.2, .33)):
        m = (sc[:, 4] >= a) & (sc[:, 4] < b); u, v = m & one, m & ~one
        if min(u.sum(), v.sum()) > 50: r['포인트 하나 구조'][f'{a}~{b}'] = [int(u.sum()), round(float(y[u].mean()), 3), int(v.sum()), round(float(y[v].mean()), 3)]
    O[n] = r; print(n); [print('  ', q, v) for q, v in r.items()]
json.dump(O, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
