#!/usr/bin/env python3
"""요소의 묶음, 뽑힘을 가르는 요소, 함께일 때의 힘, 떼어 둔 자료 맞히기. 셈은 요소.md에 적은 대로.
  python3 요소분석.py 표.jsonl --out 요소결과.json
표.jsonl 한 줄: {id, axis: 심사|인기, dom, sub, kr, y: 0|1, pair, cl, v: {요소: 값}}   cl은 시리즈나 만든 곳(같은 cl은 같은 절반)"""
import argparse, collections, hashlib, json, warnings
import numpy as np
from scipy import stats

warnings.filterwarnings('ignore')
E = '''color_n color_1 hue_n hue_far top2_dL C_mean C_p95 vivid vivid_on bg_L bg_C warm L_mean L_sd squint empty empty_big edge focus flat
text_max text_ratio text_sizes text_n text_area text_contrast title_clutter title_small title_weight weight_range line_gap title_w
subj_area subj_off subj_dE subj_clear subj_n title_on_subj title_gap align sym_lr weight_off line_hv face_n face_a'''.split()
PAIRS = [('복잡함 × 줄여도 남는 명암', 'edge', 'squint'), ('진한 색이 적음 × 주인공과 글자에 몰림', '-vivid', 'vivid_on'), ('글자 덩이 많음 × 크기 비', 'text_n', 'text_ratio'), ('빈 곳 × 큰 글자', 'empty', 'text_max'),
         ('넓은 한 색 × 주인공의 색 차', 'color_1', 'subj_dE'), ('작은 제목 × 제목 뒤가 깨끗함', '-text_max', '-title_clutter'), ('글자 덩이 많음 × 줄 맞춤', 'text_n', 'align'), ('제목과 주인공이 겹침 × 글자 대비', 'title_on_subj', 'text_contrast')]
half = lambda s: int(hashlib.md5(('el' + s).encode()).hexdigest(), 16) % 2


def zrank(x):
    """갈래 안 순위를 정규 점수로. 빈칸은 빈칸으로 둔다"""
    o = np.full(len(x), np.nan); k = np.isfinite(x)
    if k.sum() > 9: o[k] = stats.norm.ppf((stats.rankdata(x[k]) - .5) / k.sum())
    return o


def holm(p):
    p = np.array(p, float); p[~np.isfinite(p)] = 1; o = p.argsort(); q = np.empty(len(p)); m = 0
    for i, j in enumerate(o): m = max(m, (len(p) - i) * p[j]); q[j] = min(1, m)
    return q


def bh(p):
    p = np.array(p, float); p[~np.isfinite(p)] = 1; o = p.argsort()[::-1]; q = np.empty(len(p)); m = 1
    for i, j in enumerate(o): m = min(m, p[j] * len(p) / (len(p) - i)); q[j] = m
    return q


class Dom:
    """갈래 하나. 심사는 양쪽을 통째로, 인기는 짝 안의 차이로 견준다"""
    def __init__(s, axis, name, rows):
        s.axis, s.name, s.rows = axis, name, rows; s.y = np.array([r['y'] for r in rows]); s.cl = np.array([r['cl'] for r in rows]); s.kr = np.array([bool(r['kr']) for r in rows])
        s.X = np.array([[np.nan if r['v'].get(f) is None else float(r['v'][f]) for f in E] for r in rows]); s.Z = np.column_stack([zrank(s.X[:, j]) for j in range(len(E))]); s.pair = np.array([r['pair'] or r['id'] for r in rows])
        s.S = np.column_stack([zrank(np.array([np.log(r['v']['short']) for r in rows])), zrank(np.array([np.log(r['v']['aspect']) for r in rows]))])
        key = s.pair if axis == '인기' else s.cl; s.half = np.array([half(k) for k in key])

    def diff(s, z, m=None):
        """(효과, 표준오차, p). 심사는 묶음(cl)째로, 인기는 짝째로 셈한 오차"""
        m = np.ones(len(z), bool) if m is None else m; k = np.isfinite(z) & m
        if s.axis == '인기':
            P = collections.defaultdict(dict)
            for i in np.where(k)[0]: P[s.pair[i]][s.y[i]] = z[i]
            d = np.array([v[1] - v[0] for v in P.values() if len(v) == 2])
            if len(d) < 20: return np.nan, np.nan, np.nan, len(d)
            b, se = d.mean(), d.std(ddof=1) / len(d) ** .5
            return b, se, 2 * stats.t.sf(abs(b / se), len(d) - 1) if se > 0 else np.nan, len(d)
        if min((s.y[k] == 1).sum(), (s.y[k] == 0).sum()) < 12 or len(set(s.cl[k])) < 20: return np.nan, np.nan, np.nan, int(k.sum())
        b, V = ols(np.column_stack([np.ones(k.sum()), s.y[k]]), z[k], s.cl[k]); se = V[1, 1] ** .5
        return b[1], se, 2 * stats.norm.sf(abs(b[1] / se)), int(k.sum())

    def sup(s, j):
        """뽑힌 쪽이 더 큰 몫. 0.5면 차이 없음(인기는 짝 안에서)"""
        x = s.X[:, j]
        if s.axis == '인기':
            P = collections.defaultdict(dict)
            for i in np.where(np.isfinite(x))[0]: P[s.pair[i]][s.y[i]] = x[i]
            d = np.array([v[1] - v[0] for v in P.values() if len(v) == 2]); return float(((d > 0) + .5 * (d == 0)).mean()) if len(d) else np.nan
        a, b = x[(s.y == 1) & np.isfinite(x)], x[(s.y == 0) & np.isfinite(x)]
        return float(stats.mannwhitneyu(a, b).statistic / len(a) / len(b)) if min(len(a), len(b)) else np.nan


def ols(X, y, cl):
    B = np.linalg.pinv(X.T @ X); b = B @ X.T @ y; e = y - X @ b; M = np.zeros((X.shape[1],) * 2)
    _, ix = np.unique(cl, return_inverse=True); G = np.zeros((ix.max() + 1, X.shape[1])); np.add.at(G, ix, X * e[:, None]); g = len(G)
    return b, B @ (G.T @ G) @ B * g / max(1, g - 1)


def meta(b=(), se=()):
    """갈래마다 다른 효과를 묶는다(DerSimonian–Laird). 평균, 95% 구간, p"""
    b, se = np.asarray(b, float), np.asarray(se, float); k = np.isfinite(b) & np.isfinite(se) & (se > 0); b, se = b[k], se[k]
    if len(b) < 3: return None
    w = se ** -2; m = (w * b).sum() / w.sum(); Q = (w * (b - m) ** 2).sum(); t = max(0, (Q - len(b) + 1) / (w.sum() - (w ** 2).sum() / w.sum())); w = 1 / (se ** 2 + t); m = (w * b).sum() / w.sum(); s = w.sum() ** -.5
    return {'d': m, 'lo': m - 1.96 * s, 'hi': m + 1.96 * s, 'p': 2 * stats.norm.sf(abs(m / s)), 'k': len(b), 'same': float((np.sign(b) == np.sign(m)).mean()), 'tau': t ** .5}


def adj(D, z, extra=None):
    """크기와 가로세로 비를 함께 넣은 효과"""
    k = np.isfinite(z)
    if D.axis == '인기' or k.sum() < 30: return None
    X = np.column_stack([np.ones(k.sum()), D.y[k], D.S[k]]); b, V = ols(X, z[k], D.cl[k]); return b[1], V[1, 1] ** .5


def inter(D, a, b):
    """따로와 곱을 함께 넣어 뽑힘을 맞힌다. 굽은 효과(제곱)도 먼저 넣는다. 인기는 짝 안에서 뺀 값으로"""
    k = np.isfinite(a) & np.isfinite(b)
    if D.axis == '인기':
        n = collections.Counter(D.pair[k]); k &= np.array([n[p] == 2 for p in D.pair])
    if k.sum() < 40: return None
    X = np.column_stack([a, b, a * a, b * b, a * b])[k]; y = D.y[k].astype(float)
    if D.axis == '인기':
        _, ix = np.unique(D.pair[k], return_inverse=True); n = np.bincount(ix); X = X - np.column_stack([np.bincount(ix, X[:, j]) / n for j in range(5)])[ix]; y = y - .5; c = D.pair[k]
    else: X = np.column_stack([X, np.ones(len(X))]); c = D.cl[k]
    q, V = ols(X, y, c); return q[4], V[4, 4] ** .5


def cells(Ds, fa, fb):
    """낮음과 높음(갈래 안 가운데값으로 나눔) 네 칸에서 뽑힌 몫. 갈래마다 뽑힌 쪽의 비율을 절반으로 맞춘다"""
    T = np.zeros((2, 2, 2))
    for D in Ds:
        a, b = sgn(D, fa), sgn(D, fb); k = np.isfinite(a) & np.isfinite(b); w = np.where(D.y == 1, .5 / max(1, (D.y[k] == 1).sum()), .5 / max(1, (D.y[k] == 0).sum())) * k.sum()
        for i in np.where(k)[0]: T[int(a[i] > 0), int(b[i] > 0), D.y[i]] += w[i]
    return (T[..., 1] / T.sum(-1)).round(3).tolist()


sgn = lambda D, f: -D.Z[:, E.index(f[1:])] if f[0] == '-' else D.Z[:, E.index(f)]


def auc(y, p): return float(stats.mannwhitneyu(p[y == 1], p[y == 0]).statistic / (y == 1).sum() / (y == 0).sum()) if 0 < y.sum() < len(y) else np.nan


def ridge(X, y, l=30.):
    X = np.column_stack([np.ones(len(X)), X]); b = np.zeros(X.shape[1]); R = np.eye(len(b)) * l; R[0, 0] = 1e-6
    for _ in range(25):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p) + 1e-6; b += np.linalg.solve(X.T * W @ X + R, X.T @ (y - p) - R @ b)
    return b


def feat(D):
    return np.nan_to_num(D.Z)  # 빈칸은 갈래의 가운데로


def score(D, b, m=None):
    p = feat(D) @ b[1:]; m = np.ones(len(p), bool) if m is None else m
    if D.axis == '심사': return auc(D.y[m], p[m])
    P = collections.defaultdict(dict)
    for i in np.where(m)[0]: P[D.pair[i]][D.y[i]] = p[i]
    d = np.array([v[1] - v[0] for v in P.values() if len(v) == 2]); return float((d > 0).mean())


def pcorr(Z):
    """빈칸을 뺀 짝마다의 상관. 스무 장이 안 되면 빈칸"""
    M = np.isfinite(Z).astype(float); X = np.nan_to_num(Z); n = M.T @ M; sx = X.T @ M; xx = (X * X).T @ M
    with np.errstate(all='ignore'): c = (X.T @ X / n - sx * sx.T / n ** 2) / np.sqrt((xx / n - (sx / n) ** 2) * (xx.T / n - (sx.T / n) ** 2))
    c[n < 20] = np.nan; return c


def corr(Ds, side=None):
    """갈래마다의 순위 상관을 쌓는다"""
    return np.array([pcorr(D.Z[D.half == side] if side is not None else D.Z) for D in Ds])


def main(a):
    R = [json.loads(x) for x in open(a.table, encoding='utf-8')]; G = collections.defaultdict(list)
    for r in R: G[r['axis'], r['dom']].append(r)
    Ds = [Dom(k[0], k[1], v) for k, v in G.items() if min(sum(r['y'] for r in v), sum(1 - r['y'] for r in v)) >= 25]; O = {'갈래': [[D.axis, D.name, int(D.y.sum()), int((1 - D.y).sum()), int(D.kr.sum())] for D in Ds]}
    # 1. 하나씩
    one = {}
    for ax in ('심사', '인기'):
        A = [D for D in Ds if D.axis == ax]; full = {f: [D.diff(D.Z[:, j]) for D in A] for j, f in enumerate(E)}; hf = {h: {f: meta(*np.array([D.diff(D.Z[:, j], D.half == h)[:2] for D in A]).T) for j, f in enumerate(E)} for h in (0, 1)}
        mt = {f: meta(*np.array([x[:2] for x in full[f]]).T) for f in E}; q0 = dict(zip(E, bh([hf[0][f]['p'] if hf[0][f] else 1 for f in E]))); cand = [f for f in E if q0[f] < .1]; q1 = dict(zip(cand, holm([hf[1][f]['p'] if hf[1][f] else 1 for f in cand])))
        for j, f in enumerate(E):
            dd = {D.name: {'d': x[0], 'se': x[1], 'p': x[2], 'n': x[3], 'sup': D.sup(j), 'hot': float(np.nanmedian(D.X[D.y == 1, j])), 'plain': float(np.nanmedian(D.X[D.y == 0, j])), 'miss': [float(np.isnan(D.X[D.y == 1, j]).mean()), float(np.isnan(D.X[D.y == 0, j]).mean())]} for D, x in zip(A, full[f])}
            for D in A:
                w = adj(D, D.Z[:, j])
                if w: dd[D.name]['adj'] = w[0]
                for h in (0, 1): u = D.diff(D.Z[:, j], D.half == h); dd[D.name]['h%d' % h] = [u[0], u[2]]
            loo = [meta(*np.array([x[:2] for i, x in enumerate(full[f]) if i != k]).T) for k in range(len(A))]; keep = all(l and l['p'] < .05 and np.sign(l['d']) == np.sign(mt[f]['d']) for l in loo) if mt[f] else False
            one.setdefault(f, {})[ax] = {'all': mt[f], 'h0': hf[0][f], 'h1': hf[1][f], 'ok': bool(f in q1 and q1[f] < .05 and hf[0][f]['d'] * hf[1][f]['d'] > 0), 'keep': keep, 'dom': dd}
            if ax == '심사': w = [adj(D, D.Z[:, j]) or (np.nan, np.nan) for D in A]; one[f][ax]['adj'] = meta(*np.array(w, float).T); one[f][ax]['ok_adj'] = bool(one[f][ax]['adj'] and one[f][ax]['adj']['p'] < .05 and one[f][ax]['adj']['d'] * mt[f]['d'] > 0)
        # 갈래마다: 앞 절반 BH, 뒤 절반 Holm
        for D in A:
            p0 = [one[f][ax]['dom'][D.name]['h0'][1] for f in E]; q = bh(p0); c = [f for f, z in zip(E, q) if z < .1]; h = holm([one[f][ax]['dom'][D.name]['h1'][1] for f in c]) if c else []
            for f, z in zip(c, h): one[f][ax]['dom'][D.name]['ok'] = bool(z < .05 and one[f][ax]['dom'][D.name]['h0'][0] * one[f][ax]['dom'][D.name]['h1'][0] > 0)
    for f in E:  # 두 축의 차이를 바로 검정
        x, y = one[f]['심사']['all'], one[f]['인기']['all']
        if x and y: s = lambda m: (m['hi'] - m['lo']) / 3.92; one[f]['gap'] = {'d': x['d'] - y['d'], 'p': 2 * stats.norm.sf(abs(x['d'] - y['d']) / np.hypot(s(x), s(y)))}
    O['하나씩'] = one
    # 갖춘 가짓수: 앞 절반에서 방향이 잡힌 요소를 몇 가지 갖췄는지와 뒤 절반의 뽑힌 몫
    O['가짓수'] = {}
    for ax in ('심사', '인기'):
        A = [D for D in Ds if D.axis == ax]; use = []
        for f in sorted(E, key=lambda f: one[f][ax]['h0']['p'] if one[f][ax]['h0'] else 1):
            if one[f][ax]['h0'] and one[f][ax]['h0']['p'] < .05 and len(use) < 6 and all(abs(np.nanmedian([pcorr(D.Z)[E.index(f), E.index(g)] for D in A])) < .4 for g, _ in use): use.append((f, np.sign(one[f][ax]['h0']['d'])))
        if len(use) < 2: continue
        T = np.zeros((len(use) + 1, 2)); 
        for D in A:
            k = D.half == 1; c = sum((np.nan_to_num(D.Z[:, E.index(f)]) * s > 0).astype(int) for f, s in use)
            for i in np.where(k)[0]: T[c[i], D.y[i]] += .5 / max(1, (D.y[k] == D.y[i]).sum()) * k.sum()
        O['가짓수'][ax] = {'요소': use, '몫': [[int(i), round(float(t[1] / t.sum()), 3) if t.sum() else None, round(float(t.sum()), 1)] for i, t in enumerate(T)]}
    # 2. 묶음
    C = corr(Ds); med = np.nanmedian(C, 0); same = np.nanmean(np.sign(C) == np.sign(med), 0); c0, c1 = (np.nanmedian(corr(Ds, h), 0) for h in (0, 1)); O['상관'] = {'요소': E, 'med': med.round(3).tolist(), 'same': same.round(2).tolist(), 'h0': c0.round(3).tolist(), 'h1': c1.round(3).tolist()}
    r = np.random.default_rng(3); n = len(E); hit = np.zeros((n, n))
    for _ in range(200):
        B = []
        for D in Ds: ks = np.unique(D.cl); cnt = collections.Counter(r.choice(ks, len(ks))); ix = np.repeat(np.arange(len(D.cl)), [cnt[c] for c in D.cl]); B.append(pcorr(D.Z[ix]))
        B = np.array(B); m = np.nanmedian(B, 0); hit += (np.abs(m) >= .4) & (np.sign(m) == np.sign(med)) & (np.nanmean(np.sign(B) == np.sign(m), 0) >= .8)
    O['짝'] = [[E[i], E[j], round(float(med[i, j]), 2), round(float(same[i, j]), 2), round(float(hit[i, j] / 200), 2), round(float(c1[i, j]), 2)] for i in range(n) for j in range(i + 1, n) if abs(med[i, j]) >= .4 and same[i, j] >= .8 and hit[i, j] >= 160]
    # 3. 함께일 때
    T = []
    for ax in ('심사', '인기'):
        A = [D for D in Ds if D.axis == ax]
        for nm, fa, fb in PAIRS:
            x = [inter(D, sgn(D, fa), sgn(D, fb)) for D in A]; m = meta(*np.array([(np.nan, np.nan) if w is None else w for w in x], float).T); T.append({'axis': ax, 'name': nm, 'a': fa, 'b': fb, 'meta': m, 'cells': cells(A, fa, fb), 'dom': {D.name: w for D, w in zip(A, x)}})
        for t, q in zip([t for t in T if t['axis'] == ax], holm([t['meta']['p'] if t['meta'] else 1 for t in T if t['axis'] == ax])): t['holm'] = q
        L = []  # 나머지 짝은 살펴보기: 앞 절반에서 찾고 뒤 절반에서 확인
        for i in range(n):
            for j in range(i + 1, n):
                w = []
                for h in (0, 1):
                    x = []
                    for D in A:
                        k = D.half == h; z = lambda q: np.where(k, D.Z[:, q], np.nan); u = inter(D, z(i), z(j)); x.append((np.nan, np.nan) if u is None else u)
                    w.append(meta(*np.array(x, float).T))
                if w[0] and w[1]: L.append((E[i], E[j], w[0], w[1]))
        q = bh([l[2]['p'] for l in L]); c = [l for l, z in zip(L, q) if z < .1]; h = holm([l[3]['p'] for l in c]) if c else []
        O['살펴본 조합 ' + ax] = {'본 것': len(L), '앞 절반': len(c), '확인': [[l[0], l[1], l[2]['d'], l[3]['d'], float(z)] for l, z in zip(c, h) if z < .05 and l[2]['d'] * l[3]['d'] > 0]}
    O['조합'] = T
    # 4. 맞히기
    P = {}
    for ax in ('심사', '인기'):
        A = [D for D in Ds if D.axis == ax]; bal = lambda D: np.where(D.y == 1, 1, 1)
        fit = lambda L, h=None: ridge(np.vstack([feat(D)[D.half == h] if h is not None else feat(D) for D in L]), np.concatenate([D.y[D.half == h] if h is not None else D.y for D in L]).astype(float))
        b0 = fit(A, 0); P[ax] = {'함께 배워 뒤 절반': {D.name: score(D, b0, D.half == 1) for D in A}, '제 갈래로 배워 뒤 절반': {D.name: score(D, fit([D], 0), D.half == 1) for D in A}, '그 갈래를 빼고 배움': {D.name: score(D, fit([Q for Q in A if Q is not D])) for D in A if len(A) > 1}, '크기만으로': {D.name: (auc(D.y, np.nan_to_num(D.S) @ ridge(np.nan_to_num(D.S), D.y.astype(float))[1:]) if ax == '심사' else None) for D in A}}
        o = [D for D in Ds if D.axis != ax]; P[ax]['다른 축에 써 봄'] = {D.name: score(D, fit(A)) for D in o}; b = fit(A); P[ax]['계수'] = dict(zip(E, b[1:].round(3).tolist()))
    O['맞히기'] = P
    json.dump(O, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
    print('갈래', len(Ds), '확인', {ax: [f for f in E if one[f][ax]['ok']] for ax in ('심사', '인기')})


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('table'); p.add_argument('--out', required=True); main(p.parse_args())
