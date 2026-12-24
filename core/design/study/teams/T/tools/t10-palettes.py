"""팔레트 평점과 색의 구조. 쓰기: python t10-palettes.py <odon/data 폴더> <낼 json> <특징 저장 npz>"""
import importlib.util, json, os, sys
import numpy as np, scipy.io as sio
from sklearn.ensemble import HistGradientBoostingRegressor as GB
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.neighbors import NearestNeighbors
s = importlib.util.spec_from_file_location('c', os.path.join(os.path.dirname(os.path.abspath(__file__)), 't10-common.py'))
c = importlib.util.module_from_spec(s); s.loader.exec_module(c)
D, OUT, NPZ = sys.argv[1:4]
rng = np.random.default_rng(20261223)


def hsv(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1); d = mx - mn; dd = np.where(d == 0, 1, d); r, g, b = np.moveaxis(rgb, -1, 0)
    h = np.where(mx == r, (g - b) / dd % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60
    return h, np.where(mx == 0, 0, d / np.where(mx == 0, 1, mx)), mx


def hue_struct(h, on):
    """색 있는 것만. 가장 좁은 호의 너비, 두 무리와 세 무리의 각도."""
    n = len(h); arc = np.full(n, np.nan); two = np.full(n, np.nan); three = np.full((n, 3), np.nan)
    for i in range(n):
        a = np.sort(h[i][on[i]]); k = len(a)
        if k < 2: continue
        g = np.diff(np.r_[a, a[0] + 360]); arc[i] = 360 - g.max()
        for K in (2, 3):
            if k < K: continue
            cut = np.sort(np.argsort(g)[-K:]); cen = []
            for q in range(K):
                j = np.arange(cut[q - 1] + 1 - (k if q == 0 else 0), cut[q] + 1)
                v = a[j % k] + 360 * (j // k)
                if v[-1] - v[0] > 30: break
                cen.append(v.mean() % 360)
            if len(cen) < K: continue
            cen = np.sort(cen); gg = np.diff(np.r_[cen, cen[0] + 360])
            if K == 2 and gg.min() >= 15: two[i] = gg.min()
            if K == 3 and gg.min() >= 25: three[i] = np.sort(gg)
    return arc, two, three


REAL = {'i': [(0, 18)], 'V': [(0, 93.6)], 'L': [(0, 18), (90, 79.2)], 'I': [(0, 18), (180, 18)], 'T': [(0, 180)], 'Y': [(0, 93.6), (180, 18)], 'X': [(0, 93.6), (180, 93.6)]}


def template_dist(h, w, T):
    best = np.full(len(h), 1e9); rot = np.arange(0, 360, 5)
    for sec in T.values():
        for a in rot:
            d = np.min([np.clip(np.abs((h - a - o + 180) % 360 - 180) - wd / 2, 0, None) for o, wd in sec], 0)
            best = np.minimum(best, (d * w).sum(1))
    return best


def feats(rgb):
    lab = c.oklab(rgb); L, C, H = c.lch(lab); on = C >= .04
    pd = np.linalg.norm(lab[:, :, None] - lab[:, None], axis=-1)[:, *np.triu_indices(5, 1)]
    cool = (H >= 170) & (H <= 300); st = np.sort(L, 1)
    arc, two, three = hue_struct(H, on)
    adj = np.linalg.norm(np.diff(lab, axis=1), axis=-1).mean(1)
    dl = np.diff(L, axis=1)
    F = dict(L_mean=L.mean(1), L_max=L.max(1), L_min=L.min(1), L_range=np.ptp(L, 1), L_step_min=np.diff(st, axis=1).min(1), C_mean=C.mean(1), C_max=C.max(1), C_range=np.ptp(C, 1),
             neutral_n=(C < .03).sum(1).astype(float), vivid_n=(C > .15).sum(1).astype(float), cool_share=(C * cool).sum(1) / (C.sum(1) + 1e-6), dE_mean=pd.mean(1), dE_min=pd.min(1),
             hue_arc=np.nan_to_num(arc, nan=0), adj_dE=adj, adj_ratio=adj / (pd.mean(1) + 1e-6), light_order=np.abs(np.sign(dl).sum(1)) / 4.)
    return F, dict(lab=lab, L=L, C=C, H=H, on=on, two=two, three=three)


def match(rule, other, X, y, cal=.6):
    """짝지어 견주기. 표준화한 값의 거리가 cal 안인 가장 가까운 것 하나와."""
    a, b = np.where(rule)[0], np.where(other)[0]
    if len(a) < 40 or len(b) < 40: return None
    d, j = NearestNeighbors(n_neighbors=1).fit(X[b]).kneighbors(X[a]); k = d[:, 0] < cal
    diff = (y[a] - y[b][j[:, 0]])[k]
    if len(diff) < 40: return None
    # 같은 상대가 여러 번 쓰이므로 상대를 단위로 묶어 다시 뽑는다
    g = b[j[:, 0]][k]; u, inv = np.unique(g, return_inverse=True); s_ = np.bincount(inv, diff); n_ = np.bincount(inv)
    bt = [s_[i].sum() / n_[i].sum() for i in (rng.integers(0, len(u), len(u)) for _ in range(1000))]
    raw = y[a].mean() - y[b].mean()
    return dict(n=int(len(diff)), raw_sd=round(float(raw), 3), matched_sd=round(float(diff.mean()), 3), ci=[round(float(v), 3) for v in np.percentile(bt, [2.5, 97.5])],
                win=round(float((diff > 0).mean() + .5 * (diff == 0).mean()), 3))


def cv_r2(X, y, gb=True, n=5):
    m = GB(max_iter=250, learning_rate=.06, max_leaf_nodes=15, l2_regularization=1., random_state=0) if gb else LinearRegression()
    p = cross_val_predict(m, X, y, cv=KFold(n, shuffle=True, random_state=1)); return round(float(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()), 4), p


def bins(x, y, edges):
    out = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (x >= a) & (x < b)
        if m.sum() >= 30: out.append(dict(at=[a, b], n=int(m.sum()), z=round(float(y[m].mean()), 3), se=round(float(y[m].std() / np.sqrt(m.sum())), 3)))
    return out


def load(n):
    m = sio.loadmat(os.path.join(D, n + '.mat')); return m


sets = {}
m = load('mturkData'); sets['mturk'] = (m['data'], m['userNormalizedTargets'].ravel(), m['ids'].ravel())
k = load('kulerData'); sets['kuler'] = (k['data'], k['targets'].ravel(), k['ids'].ravel())
q = load('colorLoversData'); v = q['views'].ravel(); keep = v >= 100
hr = np.log((q['hearts'].ravel()[keep] + .5) / v[keep]); rgb = q['data'][keep].astype(float) / 255
sets['cl_heart'] = (rgb, hr, q['ids'].ravel()[keep]); sets['cl_star'] = (rgb, q['targets'].ravel()[keep], q['ids'].ravel()[keep])
R = {'정한 값': '색 있음: oklch C 0.04 이상, HSV는 S와 V 0.2 이상. 점수는 자료 안에서 표준화(평균 0, 표준편차 1)', 'cl_views_100+': int(keep.sum())}
saved = {}; cache = {}
for name, (rgb, y, ids) in sets.items():
    rgb = np.clip(np.asarray(rgb, float), -1, 1)
    if rgb.max() > 1.01: rgb /= 255
    ok = (rgb >= 0).all((1, 2)) & np.isfinite(y); rgb, y, ids = rgb[ok], y[ok], ids[ok]
    _, u = np.unique((rgb * 255).round().astype(int).reshape(len(rgb), -1), axis=0, return_index=True); u.sort(); rgb, y, ids = rgb[u], y[u], ids[u]
    if name.startswith('cl'):
        sel = np.sort(np.random.default_rng(7).permutation(len(y))[:60000]); rgb, y, ids = rgb[sel], y[sel], ids[sel]
    y = (y - y.mean()) / y.std(); F, S = feats(rgb); X = np.column_stack(list(F.values())); saved[name] = (rgb, y, ids, X, F, S)
    r = {'n': len(y), 'assoc': {f: c.assoc(x, y, rng, 1000 if len(y) < 20000 else 300, 200 if len(y) < 20000 else 100) for f, x in F.items()}}
    r['cv_r2_linear'] = cv_r2(X, y, False)[0]; r['cv_r2_gb'], pred = cv_r2(X, y)
    raw15 = np.concatenate([S['lab'].reshape(len(y), -1), np.sort(S['L'], 1)], 1); r['cv_r2_gb_plus_raw_colors'] = cv_r2(np.c_[X, raw15], y)[0]
    o = np.argsort(pred); kk = len(o) // 5; r['pred_top20_minus_bottom20_sd'] = round(float(y[o[-kk:]].mean() - y[o[:kk]].mean()), 3)
    # 색상환 규칙
    hh, ss, vv = hsv(rgb); wheel = {}
    for wn, H, on, W in (('oklch', S['H'], S['on'], S['C']), ('hsv', hh, (ss >= .2) & (vv >= .2), ss)):
        arc, two, three = (F['hue_arc'].copy(), S['two'], S['three']) if wn == 'oklch' else hue_struct(H, on)
        nc = on.sum(1); a = np.nan_to_num(arc, nan=0); w = {}
        base = np.column_stack([F[f] for f in ('L_mean', 'L_range', 'C_mean', 'C_max', 'neutral_n', 'dE_mean')]); Z = (base - base.mean(0)) / base.std(0); Za = np.c_[Z, (a - a.mean()) / a.std()]
        w['two_hue_angle'] = bins(two, y, [15, 45, 75, 105, 135, 165, 180.01])
        w['two_n'] = int(np.isfinite(two).sum())
        t = np.isfinite(two); w['보색(165~180) 대 바로 옆(120~165)'] = match(t & (two >= 165), t & (two >= 120) & (two < 165), Za[:, [0, 1, 2, 3, 4]], y)
        w['보색(165~180) 대 직각(60~120)'] = match(t & (two >= 165), t & (two >= 60) & (two < 120), Z[:, :5], y)
        t3 = np.isfinite(three[:, 0]); tri = t3 & (three[:, 0] >= 100); w['three_n'] = int(t3.sum())
        w['삼각 대 삼각 아닌 세 무리'] = match(tri, t3 & (three[:, 0] < 100), Z[:, :5], y)
        sp = t3 & (np.abs(three[:, 0] - 60) < 15) & (three[:, 1] > 130) & (three[:, 2] < 170); w['갈라진 보색 대 나머지 세 무리'] = match(sp, t3 & ~sp & ~tri, Z[:, :5], y)
        many = nc >= 3
        w['비슷한 색(호 15~60) 대 넓은 색(60 넘음)'] = match(many & (a >= 15) & (a <= 60), many & (a > 60), Z[:, :5], y)
        w['한 색(호 15 미만) 대 비슷한 색'] = match(many & (a < 15), many & (a >= 15) & (a <= 60), Z[:, :5], y)
        w['hue_arc_bins(색 셋 이상)'] = bins(np.where(many, a, np.nan), y, [0, 15, 30, 60, 90, 120, 180, 240, 300])
        # 틀까지의 거리
        sub = np.arange(len(y)) if len(y) < 12000 else np.sort(rng.permutation(len(y))[:12000])
        ww = np.where(on, W, 0)[sub]; td = template_dist(H[sub], ww, REAL); B = np.c_[X[sub], X[sub] ** 2, np.minimum(a[sub, None], [30, 60, 90, 120, 180, 240])]
        yy = y[sub]; res = lambda v_: v_ - np.c_[np.ones(len(B)), B] @ np.linalg.lstsq(np.c_[np.ones(len(B)), B], v_, rcond=None)[0]
        ry = res(yy); inc = lambda t_: float(np.corrcoef(res(t_), ry)[0, 1])
        rl = inc(td); fk = []
        for _ in range(200 if name == 'mturk' else 40):
            f_ = {a_: [(sec[0][0], sec[0][1])] + [(rng.uniform(40, 180), sec[1][1])] if len(sec) > 1 else sec for a_, sec in REAL.items()}
            fk.append(inc(template_dist(H[sub], ww, f_)))
        w['matsuda'] = dict(거리와_점수_상관=round(c.r_(td, yy), 3), 다른_값_뺀_뒤=round(rl, 4), 더한_설명력=round(rl ** 2, 5), 가짜_틀_상관_중앙=round(float(np.median(fk)), 4),
                            진짜가_가짜보다_나은_비율=round(float(np.mean(np.array(fk) > rl)), 3), 가짜_수=len(fk))
        wheel[wn] = w
    r['wheel'] = wheel
    # 색상각 하나하나: 두 색 사이 각도가 다른 팔레트와 섞었을 때보다 얼마나 자주 나오나
    H, on = hh, (ss >= .2) & (vv >= .2); i, j = np.triu_indices(5, 1)
    dd = np.abs((H[:, i] - H[:, j] + 180) % 360 - 180); mm = on[:, i] & on[:, j]; p = rng.permutation(len(H)); dd2 = np.abs((H[:, i] - H[p][:, j] + 180) % 360 - 180); mm2 = on[:, i] & on[p][:, j]
    e = np.arange(0, 181, 15); a1 = np.histogram(dd[mm], e)[0] / mm.sum(); a2 = np.histogram(dd2[mm2], e)[0] / mm2.sum(); r['두 색 각도의 잦기(섞은 것의 몇 배, 15도씩)'] = [round(float(v), 2) for v in a1 / a2]
    # 가장 높은 5%와 낮은 5%의 모습
    lo, hi = np.argsort(y)[:len(y) // 20], np.argsort(y)[-len(y) // 20:]
    r['top5_vs_bottom5'] = {f: [round(float(np.median(x[hi])), 3), round(float(np.median(x)), 3), round(float(np.median(x[lo])), 3)] for f, x in F.items()}
    for nm, ix in (('top5', hi), ('bottom5', lo)):
        o_ = np.argsort(-S['L'][ix], 1); g = lambda A: np.median(np.take_along_axis(A[ix], o_, 1), 0).round(3).tolist()
        r[nm + '_밝은색부터 L과 C'] = [g(S['L']), g(S['C'])]
    R[name] = r; print(name, r['n'], r['cv_r2_linear'], r['cv_r2_gb'], flush=True); json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1)
# 자료끼리: 같은 팔레트의 점수가 서로 맞나, 한 자료로 배운 것이 다른 자료를 맞히나
key = lambda g: [bytes(x) for x in (g * 255).round().astype(np.uint8).reshape(len(g), -1)]
full = {n: dict(zip(key(saved[n][0]), saved[n][1])) for n in saved}; X_ = {}
allcl = dict(zip(key(np.clip(sets['cl_heart'][0], 0, 1)), zip(sets['cl_heart'][1], sets['cl_star'][1])))
mk = full['mturk']; cm = [(mk[t], *allcl[t]) for t in mk if t in allcl]; km = [(mk[t], full['kuler'][t]) for t in mk if t in full['kuler']]
R['같은 팔레트'] = {'mturk와 cl': dict(n=len(cm), 하트율=round(c.r_(*np.array(cm)[:, [0, 1]].T), 3), 별점=round(c.r_(*np.array(cm)[:, [0, 2]].T), 3)) if len(cm) > 30 else len(cm), 'mturk와 kuler': dict(n=len(km), r=round(c.r_(*np.array(km).T), 3)) if len(km) > 30 else len(km)}
models = {n: GB(max_iter=250, learning_rate=.06, max_leaf_nodes=15, l2_regularization=1., random_state=0).fit(saved[n][3], saved[n][1]) for n in saved}
R['옮겨 맞히기(상관)'] = {a: {b: round(c.r_(models[a].predict(saved[b][3]), saved[b][1]), 3) for b in saved if b != a} for a in saved}
fn = list(saved['mturk'][4]); R['부호가 네 자료에서 같은 것'] = [f for f in fn if len({np.sign(R[n]['assoc'][f]['r']) for n in saved}) == 1 and all(R[n]['assoc'][f]['half'] >= .95 for n in saved)]
json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1)
np.savez_compressed(NPZ, **{n + '_' + z: v for n in saved for z, v in (('rgb', saved[n][0]), ('y', saved[n][1]), ('X', saved[n][3]))}, names=fn)
