#!/usr/bin/env python3
"""v4 대조: t9, t10, t6의 값진 숫자를 앞사람 코드를 부르지 않고 원자료에서 다시 센다. 결과는 notes/대조-v4.md.
쓰기: python -I v4-다시세기.py <ava|crop|place|palette|web|lapis|contrast> [자료 뿌리, 기본 /tmp/t]
주인공 자리(sx, sy, x0…)만 앞사람이 모형으로 잰 값을 그대로 쓴다. 나머지 값은 여기서 새로 잰다."""
import sys, json, glob, os, io
import numpy as np, pandas as pd
WHAT = sys.argv[1]; ROOT = sys.argv[2] if len(sys.argv) > 2 else '/tmp/t'
T9, T10 = ROOT + '/t9', ROOT + '/t10'; HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(44); std = lambda v: (v - np.mean(v)) / np.std(v)
def show(k, v): print(k, '|', np.round(v, 3).tolist() if not isinstance(v, (str, dict)) else v, flush=True)
def ols(X, y): return np.linalg.lstsq(X, y, rcond=None)[0]
def oklch(rgb):
    c = np.asarray(rgb, float); c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    l = np.cbrt(c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376], [.0514459929, .1073969566, .6299787005]]))
    a = l @ np.array([[.2104542553, 1.9779984951, .0259040371], [.793617785, -2.428592205, .7827717662], [-.0040720468, .4505937099, -.808675766]])
    return a, a[..., 0], np.hypot(a[..., 1], a[..., 2]), np.degrees(np.arctan2(a[..., 2], a[..., 1])) % 360
def subj(ds):
    d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{T9}/feat/{ds}-*.parquet'))], ignore_index=True)
    return d[(d.frame < .001) & (d.smax > .5) & (d.nobj >= 1) & d.sarea.between(.01, .6)]
def groupboot(ids, X, y, B=300):
    """그림을 통째로 다시 뽑는 회귀. 값과 95% 구간."""
    _, g = np.unique(ids, return_inverse=True); n = g.max() + 1; p = X.shape[1]
    XX = np.zeros((n, p, p)); XY = np.zeros((n, p)); np.add.at(XX, g, X[:, :, None] * X[:, None]); np.add.at(XY, g, X * y[:, None])
    f = lambda w: np.linalg.pinv(np.tensordot(w, XX, 1)) @ (w @ XY)
    b = np.array([f(np.bincount(rng.integers(0, n, n), minlength=n).astype(float)) for _ in range(B)]); return np.c_[f(np.ones(n)), np.percentile(b, [2.5, 97.5], 0).T]
def lapis_people():
    d = pd.read_csv(f'{T9}/raw/lapis_piaa.csv', usecols=['image_id', 'rating', 'participant_id', '2_styles'], low_memory=False); d['rating'] = pd.to_numeric(d.rating, errors='coerce'); return d.dropna(subset=['rating'])

if WHAT == 'ava':
    A = np.loadtxt(f'{T9}/meta/AVA.txt', usecols=range(2, 12)); n = A.sum(1); s = np.arange(1, 11); m = A @ s / n; vin = (A @ s**2 / n - m**2) * n / (n - 1)
    show('그림, 표(백만)', [len(A), n.sum() / 1e6]); between = m.var(ddof=1) - (vin / n).mean(); show('그림 몫', between / (between + vin.mean())); show('사람 사이 표준편차 중앙값', np.median(np.sqrt(vin)))
    P = A / n[:, None]; C = np.cumsum(P, 1) - P / 2
    def pwin(i, j): k = m[i] != m[j]; i, j = i[k], j[k]; hi, lo = np.where(m[i] > m[j], i, j), np.where(m[i] > m[j], j, i); return (P[hi] * C[lo]).sum(1).mean()
    show('서로 남남인 두 표가 평균의 차례와 맞을 확률', pwin(*rng.integers(0, len(A), (2, 1000000)))); o = np.argsort(m); k = len(o) // 10
    show('위아래 10%', pwin(rng.choice(o[-k:], 300000), rng.choice(o[:k], 300000)))
    # 같은 사람이 둘 다 매긴 때: LAPIS에서만 알 수 있다
    d = lapis_people(); g = d.groupby('image_id').rating; d['m'] = (g.transform('sum') - d.rating) / (g.transform('size') - 1); w = {'같은 사람': [], '남남': []}
    R, M, I = d.rating.to_numpy(), d.m.to_numpy(), d.image_id.to_numpy(); q = d.reset_index(drop=True).groupby('participant_id').indices
    a = rng.integers(0, len(d), 400000); pid = d.participant_id.to_numpy(); b = np.array([rng.choice(q[p]) for p in pid[a]]); b2 = rng.permutation(a)
    for nm, j in (('같은 사람', b), ('남남', b2)): k = I[a] != I[j]; u = np.sign(R[a] - R[j]) * np.sign(M[a] - M[j]); show('LAPIS ' + nm + ' 둘 견주기(자기 표는 뺀 평균)', ((u + 1) / 2)[k].mean())
    x = d[['image_id', 'participant_id', 'rating']].copy(); r = x.rating.to_numpy(); gi, gp = [pd.factorize(x[c])[0] for c in ('image_id', 'participant_id')]; ai, ap = np.zeros(gi.max() + 1), np.zeros(gp.max() + 1); mu = r.mean()
    for _ in range(40): ap = np.bincount(gp, r - mu - ai[gi]) / np.bincount(gp); ai = np.bincount(gi, r - mu - ap[gp]) / np.bincount(gi)
    e = r - mu - ai[gi] - ap[gp]; ve = (e**2).sum() / (len(r) - len(ai) - len(ap) + 1); vi = ai.var() - ve / np.bincount(gi).mean(); vp = ap.var() - ve / np.bincount(gp).mean(); show('LAPIS 흩어짐 몫: 그림, 후함, 나머지', np.array([vi, vp, ve]) / (vi + vp + ve))

if WHAT == 'crop':
    def boxes(ds, i):
        if ds == 'gaic': a = np.loadtxt(f'{T9}/meta/gaic/GAIC/annotations/{os.path.splitext(os.path.basename(i))[0]}.txt'); a = a[a[:, 4] > -1.5]; return a[:, [1, 0, 3, 2]], a[:, 4]
        if ds == 'xp': a = np.loadtxt(f'{T9}/raw/xp/XPDataset/annotations_strict/{i}.txt', delimiter=',', ndmin=2); return a[:, :4], a[:, 4]
        s = json.load(open(f'{T9}/raw/cpc/CPCDataset/CollectedAnnotationsRaw/{i}.txt')); s = json.loads(s) if isinstance(s, str) else s; return np.array(s['bboxes'], float), np.array(s['scores'], float).mean(0)
    for ds in ('gaic', 'cpc', 'xp'):
        L = []
        for r in subj(ds).itertuples():
            try: B, S = boxes(ds, r.id)
            except FileNotFoundError: continue
            x0, y0, x1, y1 = (B / [r.w, r.h, r.w, r.h]).T; w, h = x1 - x0, y1 - y0
            L.append(pd.DataFrame(dict(id=r.id, s=S, x=(r.sx - x0) / w, y=(r.sy - y0) / h, side=np.min([(r.x0 - x0) / w, (x1 - r.x1) / w, (r.y0 - y0) / h, (y1 - r.y1) / h], 0), keep=np.log(w * h), asp=np.log(w * r.w / h / r.h))))
        f = pd.concat(L); f = f[(f.side > -.01)]; f = f[f.groupby('id').s.transform('size') >= 4]; f['k2'], f['a2'] = f.keep**2, f.asp**2
        dm = lambda v: v - v.groupby(f.id).transform('mean'); y = dm(f.s); y = (y / y.std()).to_numpy(); ctl = ['keep', 'k2', 'asp', 'a2']; E = [-.02, .01, .03, .06, .10, .15, .30, .5]
        D = pd.DataFrame({f'{a}~{b}': ((f.side >= a) & (f.side < b)).astype(float) for a, b in zip(E, E[1:])}, index=f.index); n = D.sum().to_numpy(); X = np.column_stack([dm(D[c]) for c in D] + [dm(f[c]) for c in ctl])
        show(f'== {ds} 그림, 틀', [f.id.nunique(), len(f)]); base = X[:, [i for i in range(X.shape[1]) if i != 3]]; t = groupboot(f.id.to_numpy(), base, y); nm = [c for i, c in enumerate(D) if i != 3]
        for a, v in zip(nm, t): show(f'  같은 그림 안, 여백 {a} (6~10%가 0)', v)
        side = np.column_stack([dm(f.side.clip(upper=v)) for v in (.03, .08, .15, .3)])
        for lab, P in (('가운데', [.5]), ('삼분할점', [1/3, 2/3]), ('황금비점', [.382, .618]), ('0.42', [.42, .58])):
            hit = (np.min([np.hypot(f.x - a, f.y - b) for a in P for b in P], 0) < .05).astype(float); h = pd.Series(hit, index=f.index)
            show(f'  {lab} 안(틀 {int(hit.sum())})', groupboot(f.id.to_numpy(), np.column_stack([dm(h), side] + [dm(f[c]) for c in ctl]), y)[0])

if WHAT == 'place':
    a = np.loadtxt(f'{T9}/meta/AVA.txt', usecols=range(1, 15)); av = pd.DataFrame(dict(id=a[:, 0].astype(int).astype(str), y=a[:, 1:11] @ np.arange(1, 11) / a[:, 1:11].sum(1), g=a[:, 11].astype(int)))
    lp = pd.concat([pd.read_csv(f'{T9}/meta/lapis_{k}.csv') for k in ('train', 'validation', 'test')]).drop_duplicates('path'); lp = pd.DataFrame(dict(id=lp.path, y=lp.mean_response, g=lp['style'].astype(str) + lp.genre.astype(str)))
    ap = pd.read_csv(f'{T9}/raw/apdd.csv', encoding='utf-8', encoding_errors='replace'); ap = pd.DataFrame(dict(id=ap.filename, y=ap['Total aesthetic score'], g=ap['Artistic Categories'])); pool = []
    for ds, s in (('ava', av), ('lapis', lp), ('apdd', ap)):
        d = pd.concat([subj(k) for k in ('ava00', 'ava07')]) if ds == 'ava' else subj(ds); d['id'] = d.id.astype(str).str.replace('.jpg', '', regex=False) if ds == 'ava' else d.id; d = d.merge(s.drop_duplicates('id'), on='id').dropna(subset=['y'])
        G = pd.get_dummies(d.g.where(d.g.map(d.g.value_counts()) > 15, 'x')).to_numpy(float); A = np.column_stack([np.ones(len(d)), np.log(d.sarea), np.log(d.sarea)**2, G]); res = lambda v: v - A @ ols(A, v); y = std(res(std(d.y.to_numpy()))); show(f'== {ds}', [len(d)])
        for nm, P in (('가운데', [.5]), ('삼분할점', [1/3, 2/3]), ('황금비점', [.382, .618]), ('0.42', [.42, .58])):
            q = np.min([np.hypot(d.sx - i, d.sy - j) for i in P for j in P], 0); r = np.corrcoef(-res(q), y)[0, 1]; k = q < .05; pool.append((nm, r, len(d), y[k])); small = k & (d.sarea < .15).to_numpy(); show(f'  {nm}: 가까움 상관, 0.05 안 평균, 오차, 장수, 작은 주인공(15% 아래) 평균, 장수', [r, y[k].mean(), 1.96 * y[k].std() / k.sum()**.5, k.sum(), y[small].mean(), small.sum()])
    for nm in ('가운데', '삼분할점', '황금비점', '0.42'):
        p = [v for v in pool if v[0] == nm]; w = np.array([v[2] for v in p]); r = np.array([v[1] for v in p]); y = np.concatenate([v[3] for v in p]); show(f'합침 {nm}: 상관, 오차, 0.05 안 평균, 오차, 장수', [(r * w).sum() / w.sum(), 1.96 / w.sum()**.5, y.mean(), 1.96 * y.std() / len(y)**.5, len(y)])

if WHAT == 'palette':
    import scipy.io as sio
    def prep(rgb, y):
        rgb = np.asarray(rgb, float); rgb = rgb / 255 if rgb.max() > 1.01 else rgb; k = (rgb >= 0).all((1, 2)) & np.isfinite(y); rgb, y = rgb[k], y[k]; _, u = np.unique((rgb * 255).round().astype(int).reshape(len(rgb), -1), axis=0, return_index=True); u.sort(); return rgb[u], y[u]
    def feat(rgb):
        a, L, C, H = oklch(rgb); iu = np.triu_indices(5, 1); pd_ = np.linalg.norm(a[:, iu[0]] - a[:, iu[1]], axis=-1).mean(1); adj = np.linalg.norm(np.diff(a, axis=1), axis=-1).mean(1) / (pd_ + 1e-6); on = C >= .04; arc = np.zeros(len(L)); two = np.full(len(L), np.nan)
        for i in np.where(on.sum(1) > 1)[0]:
            h = np.sort(H[i][on[i]]); g = np.diff(np.r_[h, h[0] + 360]); arc[i] = 360 - g.max(); q = np.sort(np.argsort(g)[-2:])
            if g.sum() - g[q].sum() > 30: continue
            z = np.exp(1j * np.radians(h)); p, r = z[q[0] + 1:q[1] + 1].mean(), np.r_[z[q[1] + 1:], z[:q[0] + 1]].mean(); two[i] = abs(np.degrees(np.angle(p / r)))
        mono = np.abs(np.sign(np.diff(L, axis=1)).sum(1)) == 4
        return dict(Cmax=C.max(1), arc=arc, step=np.diff(np.sort(L, 1), axis=1).min(1), adj=adj, two=two, mono=mono, ctl=np.c_[L.mean(1), np.ptp(L, 1), C.mean(1), C.max(1), pd_])
    m, k, q = [sio.loadmat(f'{T10}/odon/data/{n}.mat') for n in ('mturkData', 'kulerData', 'colorLoversData')]; v = q['views'].ravel(); w = v >= 100
    S = {'보통 사람': prep(m['data'], m['userNormalizedTargets'].ravel()), 'Kuler': prep(k['data'], k['targets'].ravel())}; cr, cy = prep(q['data'][w], np.log((q['hearts'].ravel()[w] + .5) / v[w]))
    used = np.zeros(len(cy), bool); used[np.random.default_rng(7).permutation(len(cy))[:60000]] = True; S['하트(앞사람이 본 6만)'] = cr[used], cy[used]; S['하트(아무도 안 본 나머지)'] = cr[~used], cy[~used]
    key = lambda r: set(map(tuple, (r * 255).round().astype(int).reshape(len(r), -1))); mk = key(S['보통 사람'][0]); show('보통 사람 팔레트가 Kuler, 하트 전체에 겹친 벌', [len(mk & key(S['Kuler'][0])), len(mk & key(cr)), len(mk)])
    for nm, (rgb, y) in S.items():
        F = feat(rgb); y = std(y); show(f'== {nm}', [len(y)]); show('  가장 센 채도와 상관', np.corrcoef(F['Cmax'], y)[0, 1]); t = F['two']; ok = np.isfinite(t)
        for a, b in ((120, 165), (60, 120)):
            i = ok & (((t >= a) & (t < b)) | (t >= 165)); c = std(F['ctl'][i, 0])[:, None]; Z = np.apply_along_axis(std, 0, F['ctl'][i]); X = np.c_[(t[i] >= 165).astype(float), np.ones(i.sum()), Z, Z**2]; e = y[i]; b0 = ols(X, e)[0]
            bt = [ols(X[j], e[j])[0] for j in (rng.integers(0, len(e), len(e)) for _ in range(300))]; show(f'  보색(벌 {int((t[i] >= 165).sum())}) 빼기 {a}~{b}도: 그냥, 맞춘 값, 구간', [e[t[i] >= 165].mean() - e[t[i] < 165].mean(), b0, *np.percentile(bt, [2.5, 97.5])])
        rule = (F['Cmax'] <= .13).astype(int) + (F['arc'] <= 105) + (F['step'] >= .04); P = rng.permutation(len(y)); A, B = np.array_split(P, 2); th = [np.percentile(F[f][A], p) for f, p in (('Cmax', 40), ('arc', 60), ('step', 50), ('adj', 40))]
        four = (F['Cmax'] <= th[0]).astype(int) + (F['arc'] <= th[1]) + (F['step'] >= th[2]) + (F['adj'] <= th[3]); top = y > np.percentile(y, 80)
        for lab, s, n in (('네 구조(앞 반에서 자른 값)', four, 5), ('rule에 적은 네 값(C .13, 호 105, L .04, 밝은 순서)', rule + F['mono'], 5)): show(f'  {lab}, 뒤 반만: 평균과 위 20% 몫과 벌 수', [[y[B][s[B] == j].mean(), top[B][s[B] == j].mean(), (s[B] == j).sum()] for j in range(n)])
        Z = np.column_stack([std(-(F['Cmax'])), std(-F['arc']), std(F['step']), std(-F['adj'])]); show('  네 값을 함께 넣은 기울기(뒤 반): 채도, 색상 모임, 밝기 간격, 이웃 부드러움', ols(np.c_[Z[B], np.ones(len(B))], y[B])[:4])

if WHAT == 'web':
    from PIL import Image
    d = pd.read_csv(glob.glob(f'{T10}/liw/*.csv')[0], low_memory=False); c = {x.lower(): x for x in d.columns}; print(list(d.columns)[:30]); G = f'{T10}/gh/website-aesthetics-datasets/rating-based-dataset'
    s = pd.concat([pd.read_csv(f'{G}/preprocess/{n}.csv') for n in ('test_list', 'train_means_list')]).drop_duplicates('image'); R = []
    for p, y in s.itertuples(index=False):
        f = f'{G}/images' + p.replace('_resized', '')
        if not os.path.exists(f): continue
        im = Image.open(f).convert('RGB'); r = (4e5 / (im.width * im.height))**.5; im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS); b = io.BytesIO(); im.save(b, 'JPEG', quality=85); lab, L, C, H = oklch(np.asarray(im) / 255.)
        bn = np.unique((lab / .1).round().astype(int).reshape(-1, 3), axis=0, return_counts=True)[1] / L.size; R.append((y, len(b.getvalue()) / 1024, (bn > .01).sum(), bn.max(), L.mean(), C.mean(), p.split('_')[0]))
    q = pd.DataFrame(R, columns=['y', 'kb', '색 수', '가장 넓은 색', '밝기', '채도', 'grp']); y = std(q.y.to_numpy()); n = len(q); show('화면 수', n)
    for f in ('kb', '색 수', '가장 넓은 색', '밝기', '채도'): x = q[f].to_numpy(); b = [np.corrcoef(x[i], y[i])[0, 1] for i in rng.integers(0, n, (1000, n))]; show(f'상관 {f}', [np.corrcoef(x, y)[0, 1], *np.percentile(b, [2.5, 97.5])])
    x = q.kb.to_numpy(); e = np.quantile(x, np.arange(0, 1.01, .2)); show('다섯 토막 경계 KB', e); g = np.clip(np.searchsorted(e, x, 'right') - 1, 0, 4); show('다섯 토막 평균', [y[g == i].mean() for i in range(5)]); bt = [(lambda G_, Y: [Y[G_ == 3].mean() - Y[G_ == 4].mean(), Y[G_ == 0].mean() - Y[G_ == 3].mean()])(g[i], y[i]) for i in rng.integers(0, n, (1000, n))]; show('넷째 빼기 다섯째 구간, 첫째 빼기 넷째 구간', np.percentile(bt, [2.5, 97.5], 0).T); g10 = pd.qcut(q.kb, 10, labels=False); show('열 토막 평균', pd.Series(y).groupby(g10).mean().to_numpy())
    show('영어, 외국 화면 따로 다섯째 빼기 나머지', [y[(g == 4) & (q.grp == k)].mean() - y[(g < 4) & (q.grp == k)].mean() for k in sorted(q.grp.unique())])
    def cv(mk): return np.mean([1 - sum(((y[t] - mk(x[~t], y[~t], x[t]))**2).sum() for i in range(10) for t in [fo == i]) / (y**2).sum() for fo in [rng.permutation(n) % 10 for _ in range(20)]])
    poly = lambda k: lambda a, b, c: np.polyval(np.polyfit(a / 100, b, k), c / 100)
    def hinge(a, b, c):
        best = min((((b - np.c_[np.ones(len(a)), a, np.maximum(a - k, 0)] @ (w := ols(np.c_[np.ones(len(a)), a, np.maximum(a - k, 0)], b)))**2).sum(), k, tuple(w)) for k in np.quantile(a, np.linspace(.2, .9, 15))); hinge.k = best[1]; return np.c_[np.ones(len(c)), c, np.maximum(c - best[1], 0)] @ np.array(best[2])
    show('새 화면 맞히기 R2: 곧은 선, 이차, 꺾인 선', [cv(poly(1)), cv(poly(2)), cv(hinge)]); ks = []
    for _ in range(300): i = rng.integers(0, n, n); hinge(x[i], y[i], x[:1]); ks.append(hinge.k)
    hinge(x, y, x[:1]); show('꺾이는 자리 KB와 구간', [hinge.k, *np.percentile(ks, [2.5, 97.5])])

if WHAT == 'lapis':
    from sklearn.ensemble import HistGradientBoostingRegressor as HG
    from sklearn.linear_model import RidgeCV
    from sklearn.model_selection import GroupKFold
    a = pd.concat([pd.read_csv(f'{T9}/meta/lapis_{k}.csv') for k in ('train', 'validation', 'test')]).drop_duplicates('path'); at = pd.read_csv(f'{T9}/meta/lapis_attr.csv').drop(columns=['image_filename']).drop_duplicates('path'); d = a.merge(at, on='path').reset_index(drop=True); num = [c for c in at.columns if c != 'path' and pd.api.types.is_numeric_dtype(d[c])]
    y = d.mean_response.to_numpy(float); show('그림, 화면 값 수', [len(d), len(num)]); ab = (d['2_styles'].astype(str).str.upper() == 'ABSTRACT').to_numpy(); sp = (y[~ab].std(ddof=1)**2 * (sum(~ab) - 1) + y[ab].std(ddof=1)**2 * (sum(ab) - 1)) / (len(y) - 2)
    show('구상, 추상, 차이의 d, 위 10%와 아래 10% 속 추상 몫', [y[~ab].mean(), y[ab].mean(), (y[~ab].mean() - y[ab].mean()) / sp**.5, ab[y >= np.quantile(y, .9)].mean(), ab[y <= np.quantile(y, .1)].mean()]); print(d[~ab].groupby('genre').mean_response.agg(['mean', 'size']).query('size>150').round(1).sort_values('mean').to_dict('index'))
    for c in num:
        if c in ('Color entropy', 'Complexity', 'mean L channel', 'Luminance entropy', 'Edge density'): show(f'순위상관 {c}: 추상, 구상', [d[c][ab].corr(d.mean_response[ab], method='spearman'), d[c][~ab].corr(d.mean_response[~ab], method='spearman')])
    F = d[num].to_numpy(float); Tm = lambda c: pd.get_dummies(d[c]).to_numpy(float); sty = Tm(['style']); gen = Tm(['genre']); both = np.c_[sty, gen]; r2 = lambda y, p: 1 - ((y - p)**2).sum() / ((y - y.mean())**2).sum()
    for lab, grp in (('그림을 아무렇게나 나눔', np.arange(len(y))), ('화가를 나눔(같은 화가가 양쪽에 없음)', pd.factorize(d.artist)[0])):
        P = {k: np.zeros(len(y)) for k in ('화면 값', '소재', '화풍', '화풍과 소재', '모두', '나머지')}
        for tr, te in GroupKFold(5, shuffle=True, random_state=4).split(F, y, grp):
            for k, X in (('소재', gen), ('화풍', sty), ('화풍과 소재', both)): P[k][te] = RidgeCV([.1, 1, 10]).fit(X[tr], y[tr]).predict(X[te])
            rd = RidgeCV([.1, 1, 10]).fit(both[tr], y[tr]); hg = lambda X, v: HG(max_iter=250, learning_rate=.05, min_samples_leaf=30, random_state=0).fit(X[tr], v[tr]).predict(X[te])
            P['화면 값'][te] = hg(F, y); P['나머지'][te] = hg(F, y - rd.predict(both)); P['모두'][te] = P['화풍과 소재'][te] + P['나머지'][te]
        show(lab, {k: round(float(r2(y - P['화풍과 소재'] if k == '나머지' else y, p)), 3) for k, p in P.items()})
    p = lapis_people(); p['ab'] = p['2_styles'].astype(str).str.upper() == 'ABSTRACT'; t = p.pivot_table(index='participant_id', columns='ab', values='rating', aggfunc=['mean', 'size']); t = t[(t['size'] >= 10).all(axis=1)]; show('구상을 더 높게 준 사람 몫, 사람 수', [(t['mean'][False] > t['mean'][True]).mean(), len(t)])
    g = p.groupby('image_id').rating; p['m'] = (g.transform('sum') - p.rating) / (g.transform('size') - 1); c = [v.rating.corr(v.m) for _, v in p.groupby('participant_id') if len(v) > 50]; show('나와 남들 평균의 상관: 가운데값, 사분위, 0 아래 몫, 사람', [np.nanmedian(c), *np.nanpercentile(c, [25, 75]), np.nanmean(np.array(c) < 0), len(c)])

if WHAT == 'contrast':
    lum = lambda h: np.dot([v / 12.92 if v <= .04045 else ((v + .055) / 1.055)**2.4 for v in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))], [.2126, .7152, .0722]); cr = lambda a, b: (max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05)
    for p in json.load(open(HERE + '/data/t10-새팔레트.json'))['팔레트']:
        h = {c['역할']: c['hex'] for c in p['색']}; rgb = np.array([[int(c['hex'][i:i + 2], 16) / 255 for i in (1, 3, 5)] for c in p['색']]); _, L, C, H = oklch(rgb); bad = []
        for k, v in p['글자 대비'].items():
            a, b = k.split('/'); a = '바탕' if '바탕색' in a else '포인트' if a.startswith('포인트를') else a; a = a if a in h else k
            if a not in h or b not in h: bad.append(f'못 읽음 {k}'); continue
            x = cr(h[a], h[b]); bad += [f'{k} 적힌 {v} 다시 {x:.2f}'] * int(abs(x - v) > .011 or x < 4.5)
        off = max(max(abs(L[i] - c['oklch'][0]), abs(C[i] - c['oklch'][1])) for i, c in enumerate(p['색'])); print(p['이름'], '글/바탕 %.2f 글/면 %.2f 바탕/포인트 %.2f 포인트/면 %.2f 글/보조 %.2f' % tuple(cr(h[a], h[b]) for a, b in (('글', '바탕'), ('글', '면'), ('바탕', '포인트'), ('포인트', '면'), ('글', '보조'))), '최대채도 %.3f 최소간격 %.3f' % (C.max(), np.diff(np.sort(L)).min()), 'oklch 어긋남 %.4f' % off, '넓이 합', sum(c['넓이'] for c in p['색']), p['구조 네 가지(값, 갖췄나)']['가장 좁은 밝기 간격'], '걸림:', bad)
