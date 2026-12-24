"""화면 값과 사람 점수의 관계. 쓰기: python t10-screen-scores.py <자료 폴더> <특징 csv 폴더> <낼 json>
같은 사람이 두 번 매긴 점수는 평균 하나로, 같은 화면은 한 점으로 센다. 집단 차이의 구간은 사람과 화면을 함께 다시 뽑는다."""
import importlib.util, json, os, sys
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestRegressor as RF
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
s = importlib.util.spec_from_file_location('c', os.path.join(os.path.dirname(os.path.abspath(__file__)), 't10-common.py'))
c = importlib.util.module_from_spec(s); s.loader.exec_module(c)
R, F, OUT = sys.argv[1:4]; rng = np.random.default_rng(20261223); G = R + '/gh/website-aesthetics-datasets/'
BASE = ['edge', 'jpeg_kb', 'colors_n', 'hues_n', 'C_mean', 'vivid', 'L_mean', 'L_sd', 'main_color', 'main3', 'blank', 'align_v', 'align_h', 'sym_lr', 'dark', 'white', 'warm']
z = lambda v: (v - np.nanmean(v)) / np.nanstd(v); O = {}; f3 = lambda v: round(float(v), 3)
def save(): json.dump(O, open(OUT, 'w'), ensure_ascii=False, indent=1)


def additive(p, w, y, it=30):
    """점수 = 사람마다의 후함 + 화면의 값. 사람과 화면 번호, 점수를 받아 화면 값을 준다."""
    a = np.zeros(p.max() + 1); b = np.zeros(w.max() + 1); np_, nw = np.bincount(p, minlength=len(a)), np.bincount(w, minlength=len(b))
    for _ in range(it):
        a = np.bincount(p, y - b[w], len(a)) / np.maximum(np_, 1); b = np.bincount(w, y - a[p], len(b)) / np.maximum(nw, 1); b -= b[nw > 0].mean()
    return a, np.where(nw > 0, b, np.nan)


def table(X, y, cols, groups=None):
    out = {f: c.assoc(X[f].values.astype(float), y, rng) for f in cols}; A = X[cols].fillna(X[cols].median()).values.astype(float); g = np.arange(len(y)) if groups is None else groups; r2 = {}
    for n, m in (('ridge', make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 4, 12)))), ('forest', RF(300, min_samples_leaf=5, max_features=.4, random_state=0, n_jobs=1))):
        v = []
        for k in range(3):
            pm = np.random.default_rng(k).permutation(np.unique(g)); mp = dict(zip(np.unique(g), pm)); p = cross_val_predict(m, A, y, groups=np.array([mp[i] for i in g]), cv=GroupKFold(5)); v.append(1 - ((y - p) ** 2).mean() / y.var())
        r2[n] = f3(np.mean(v))
    # 뒤집힌 U: 가운데가 가장 높은지. 제곱항이 더하는 설명력
    for f in ('edge', 'jpeg_kb', 'C_mean', 'blank'):
        x = z(X[f].values.astype(float)); B = np.c_[np.ones(len(x)), x, x ** 2]; q = lambda B_: 1 - ((y - B_ @ np.linalg.lstsq(B_, y, rcond=None)[0]) ** 2).mean() / y.var()
        cf = np.linalg.lstsq(B, y, rcond=None)[0]; bs = [np.linalg.lstsq(B[i], y[i], rcond=None)[0][2] for i in (rng.integers(0, len(y), len(y)) for _ in range(500))]
        out[f]['square'] = dict(coef=f3(cf[2]), ci=[f3(v) for v in np.percentile(bs, [2.5, 97.5])], r2_line=f3(q(B[:, :2])), r2_curve=f3(q(B)))
    return dict(n=len(y), assoc=out, cv_r2=r2)


# ---------------------------------------------------------------- 웹 화면
d = pd.read_csv(R + '/liw/ae_only_unambiguous_1000.csv', index_col=0, low_memory=False).drop_duplicates(['participant_id', 'website'])
d = d[(d['response.x'] > 0) & (d['response.y'] > 0)].copy(); d['y'] = (d['response.x'] + d['response.y']) / 2
P, pid = pd.factorize(d.participant_id); W, wid = pd.factorize(d.website); y = d.y.values; a, b = additive(P, W, y); e = y - a[P] - b[W]
# 흩어짐 나누기: 두 번 매긴 것에 함께 남는 몫이 그 사람만의 취향
ex = d['response.x'].values - d['response.x'].groupby(P).transform('mean').values; r1 = d['response.x'].values - a[P] - b[W]; r2_ = d['response.y'].values - a[P] - b[W]; tot = np.var(np.r_[d['response.x'].values, d['response.y'].values])
n_i = np.bincount(W); va = np.var(a) - np.mean(np.var(e) / np.bincount(P)); vb = np.nanvar(b) - np.mean(np.var(e) / n_i)
O['web_분산'] = dict(사람=len(pid), 화면=len(wid), 짝=len(y), 후하고_박함=f3(va / tot), 화면_자체=f3(vb / tot), 그_사람만의_취향=f3(np.mean(r1 * r2_) / tot), 나머지=f3(1 - (va + vb + np.mean(r1 * r2_)) / tot), 주의='두 답이 2점 넘게 다른 줄은 원자료에서 이미 빠져 취향 몫이 크게 잡힌다')
h = rng.random(len(pid)) < .5; b1, b2 = (additive(P[m], W[m], y[m])[1] for m in (h[P], ~h[P])); O['web_분산']['사람을 반으로 나눈 화면 점수의 상관'] = f3(c.r_(b1, b2))
S = pd.DataFrame(dict(key=wid, score=b)); S['set'] = S.key.str.split('_').str[0]; O['web_무리별 평균 점수'] = S.groupby('set').score.agg(['mean', 'size']).round(3).to_dict('index')
X = S.merge(pd.read_csv(F + '/web.csv'), on='key'); O['web'] = table(X, X.score.values, BASE); O['web']['score_sd_points'] = f3(X.score.std())
O['web_영어만'] = {f: c.assoc(X[X.set == 'english'][f].values.astype(float), X[X.set == 'english'].score.values, rng, 500, 100) for f in BASE}
o = X.sort_values('score'); k = len(o) // 5; O['web_위아래'] = {f: [round(float(t[f].median()), 4) for t in (o[-k:], o, o[:k])] for f in BASE + ['score']}; save(); print('web', O['web']['cv_r2'], O['web_분산'], flush=True)
# 집단마다의 기울기: 값이 1 표준편차 커질 때 점수(1~9)가 몇 점 움직이나. 사람마다의 평균을 뺀 뒤
xi = np.full((len(wid), len(BASE)), np.nan); pos = {k_: i for i, k_ in enumerate(wid)}; xi[[pos[k_] for k_ in X.key]] = np.column_stack([z(X[f].values.astype(float)) for f in BASE])
use = np.isfinite(xi[W, 0]); Pu, Wu, yu = P[use], W[use], y[use]; nP, nW = len(pid), len(wid); info = d.drop_duplicates('participant_id').set_index('participant_id').loc[pid]
age = info['age.x'].values; ed = info['education.x'].values; ct = info['country0.x'].values; gd = info['gender.x'].values
GR = {'나이 12~14': age <= 14, '나이 15~17': (age >= 15) & (age <= 17), '나이 18~24': (age >= 18) & (age <= 24), '나이 25~39': (age >= 25) & (age <= 39), '나이 40~59': (age >= 40) & (age <= 59), '나이 60~': age >= 60}
grown = age >= 25; GR |= {'배움 고등학교까지(25살부터)': grown & np.isin(ed, ['high school', 'pre-high school']), '배움 대학(25살부터)': grown & (ed == 'college'), '배움 대학원과 박사(25살부터)': grown & np.isin(ed, ['graduate school', 'PhD', 'postdoctoral'])}
GR |= {'성별 1': gd == 1, '성별 0': gd == 0}; GR |= {'나라 ' + k_: ct == k_ for k_ in pd.Series(ct).value_counts().loc[lambda v: v >= 85].index}
KEY = ['edge', 'jpeg_kb', 'colors_n', 'C_mean', 'blank', 'main_color', 'white', 'align_v']; ki = [BASE.index(f) for f in KEY]


def slopes(wp, ww):
    """한 번 뽑은 무게로 모든 집단의 기울기. 사람 안에서 뺀 뒤 모은다."""
    w = wp[Pu] * ww[Wu]; sw = np.bincount(Pu, w, nP); sw1 = np.maximum(sw, 1e-9); my = np.bincount(Pu, w * yu, nP) / sw1; out = np.zeros((len(GR), len(ki)))
    for q, i in enumerate(ki):
        x = xi[Wu, i]; mx = np.bincount(Pu, w * x, nP) / sw1; dx = x - mx[Pu]; num, den = np.bincount(Pu, w * dx * (yu - my[Pu]), nP), np.bincount(Pu, w * dx * dx, nP)
        for g_, m in enumerate(GR.values()): out[g_, q] = num[m].sum() / den[m].sum()
    return out


pt = slopes(np.ones(nP), np.ones(nW)); bt = np.array([slopes(np.bincount(rng.integers(0, nP, nP), minlength=nP).astype(float), np.bincount(rng.integers(0, nW, nW), minlength=nW).astype(float)) for _ in range(300)])
names = list(GR); tb = {}
def ref(g_): return '나이 25~39' if g_.startswith('나이') else '배움 대학(25살부터)' if g_.startswith('배움') else '성별 0' if g_.startswith('성별') else '나라 United States'
for i, g_ in enumerate(names):
    j = names.index(ref(g_)); tb[g_] = dict(사람=int(GR[g_].sum()), **{f: dict(점=f3(pt[i, q]), ci=[f3(v) for v in np.percentile(bt[:, i, q], [2.5, 97.5])], 견줌차=f3(pt[i, q] - pt[j, q]), 차_ci=[f3(v) for v in np.percentile(bt[:, i, q] - bt[:, j, q], [2.5, 97.5])]) for q, f in enumerate(KEY)})
O['web_집단 기울기(값 1표준편차에 몇 점)'] = tb; O['web_나이와 나라 견줌'] = '나이는 25~39, 배움은 대학, 나라는 미국과 견줌'
# 집단끼리 같은 화면을 좋아하나: 반으로 나눈 믿음성으로 고친 상관
def gs(m): k_ = m[P]; return additive(P[k_], W[k_], y[k_])[1] if k_.sum() else None
def rel(m):
    v = []
    for t in range(6):
        h_ = np.random.default_rng(t).random(nP) < .5; r = c.r_(np.r_[gs(m & h_), np.full(nW, np.nan)][:nW], np.r_[gs(m & ~h_), np.full(nW, np.nan)][:nW]); v.append(2 * r / (1 + r))
    return float(np.mean(v))
fit = lambda v: np.r_[v, np.full(nW, np.nan)][:nW]; ag = {}
for i, g_ in enumerate(names):
    m, m0 = GR[g_], GR[ref(g_)]
    if g_ == ref(g_): continue
    u, v = fit(gs(m)), fit(gs(m0)); r = c.r_(u, v); ra, rb = rel(m), rel(m0); ag[g_] = dict(견줌=ref(g_), 상관=f3(r), 믿음성=[f3(ra), f3(rb)], 고친_상관=f3(r / (ra * rb) ** .5), 평균점수차=f3(a[m].mean() - a[m0].mean()))
O['web_집단끼리 화면 점수의 상관'] = ag; O['web_한국 응답자'] = int((ct == 'South Korea').sum() + pd.Series(ct).astype(str).str.contains('Korea').sum()); save(); print('집단', flush=True)

# ---------------------------------------------------------------- 둘 중 고르기
cs = pd.read_csv(G + 'comparison-based-dataset/website_scores.csv'); cs['key'] = cs.website.str.replace('image', '').astype(int); C_ = cs.merge(pd.read_csv(F + '/calista.csv'), on='key'); O['calista'] = table(C_, C_.score.values, BASE)
vs = [v for v in json.load(open(G + 'comparison-based-dataset/data/votesessions.json')) if v['acc']]; xm = C_.set_index('key')[BASE].apply(lambda v: v.rank(pct=True)); rows = [(i, v['imL'], v['imR'], v['imC']) for i, q in enumerate(vs) for v in q['vot'] if v['imC'] in (v['imL'], v['imR'])]
V = pd.DataFrame(rows, columns=['s', 'l', 'r', 'c']); V['o'] = np.where(V.c == V.l, V.r, V.l); O['calista']['사람'] = len(vs); O['calista']['고른 횟수(비김 뺌)'] = len(V)
# 두 화면의 순위가 전체의 절반 넘게 벌어진 짝에서 높은 쪽을 고른 비율, 사람 단위 구간
wn = {}
for f in BASE:
    dv = xm.loc[V.c, f].values - xm.loc[V.o, f].values; m = np.abs(dv) >= .4; s_, w_ = V.s.values[m], (dv[m] > 0).astype(float); n1, w1 = np.bincount(s_, minlength=len(vs)), np.bincount(s_, w_, len(vs)); bb = [w1[i].sum() / n1[i].sum() for i in (rng.integers(0, len(vs), len(vs)) for _ in range(1000))]
    wn[f] = dict(n=int(m.sum()), 높은쪽_고름=f3(w_.mean()), 사람단위_ci=[f3(v) for v in np.percentile(bb, [2.5, 97.5])])
O['calista']['크게 벌어진 짝'] = wn; save(); print('calista', O['calista']['cv_r2'], flush=True)

# ---------------------------------------------------------------- 앱 화면
u = pd.read_csv(R + '/gh/uicrit/uicrit_public.csv'); g = u.groupby('rico_id'); ug = g[['aesthetics_rating', 'usability_rating', 'learnability', 'efficency']].mean().reset_index().rename(columns=dict(rico_id='key')); cnt = g.size(); ms = g.aesthetics_rating
within = ms.var(ddof=1).mean(); between = ms.mean().var() - within / 3; U = ug.merge(pd.read_csv(F + '/rico.csv'), on='key')
XT = ['el_n', 'lefts_n', 'lefts', 'el_cover', 'margin']; O['app'] = table(U, U.aesthetics_rating.values, BASE + XT); O['app'].update(믿음성_한_사람=f3(between / (between + within)), 믿음성_셋_평균=f3(between / (between + within / 3)), 화면마다_사람=cnt.value_counts().to_dict(), 아름다움과_쓰기쉬움_상관=f3(c.r_(U.aesthetics_rating.values, U.usability_rating.values)))
o = U.sort_values('aesthetics_rating'); k = len(o) // 5; O['app_위아래'] = {f: [round(float(t[f].median()), 4) for t in (o[-k:], o, o[:k])] for f in BASE + XT + ['aesthetics_rating']}; save(); print('app', O['app']['cv_r2'], O['app']['믿음성_셋_평균'], flush=True)

# ---------------------------------------------------------------- 발표 자료
S = pd.DataFrame(json.load(open(R + '/slides/s.json'))['results']); M = json.load(open(R + '/slides/man.json')); q = pd.read_csv(F + '/slides.csv').set_index('key'); fr = []
for i in range(len(S)):
    ks = [k_[:-4] for k_ in M.get(str(i), []) if k_[:-4] in q.index]
    if ks: r = q.loc[ks, BASE].mean(); r['i'] = i; r['got'] = len(ks); fr.append(r)
D = S.merge(pd.DataFrame(fr).astype(dict(i=int)).set_index('i'), left_index=True, right_index=True); D['t'] = D.difficulty + '/' + D.topic; O['slides_겹침'] = int(D.duplicated(['product', 't']).sum()); D = D.drop_duplicates(['product', 't']); D['y'] = -D.groupby('t')['rank'].transform(lambda v: (v - v.mean()) / (v.std() or 1)); D = D[D.groupby('t').t.transform('size') >= 4].dropna(subset=['y']).reset_index(drop=True); T = pd.factorize(D.t)[0]; nT = T.max() + 1
def resid(v, w=None):
    """주제와 도구를 함께 뺀다."""
    v = v.astype(float).copy(); pr = pd.factorize(D['product'])[0]
    for _ in range(20):
        for k_ in (T, pr): v -= (np.bincount(k_, v) / np.bincount(k_))[k_]
    return v
top = lambda v: v - (np.bincount(T, v) / np.bincount(T))[T]; sl = {}; ix = [np.where(T == t)[0] for t in range(nT)]
for f in BASE:
    for nm, fn in (('도구를 고정하지 않음', top), ('도구를 고정', resid)):
        x_, y_ = fn(D[f].values.astype(float)), fn(D.y.values); r = c.r_(x_, y_); bs, ok = [], 0; sxy, sxx, syy = (np.bincount(T, v, nT) for v in (x_ * y_, x_ * x_, y_ * y_)); cr = lambda i: sxy[i].sum() / (sxx[i].sum() * syy[i].sum()) ** .5
        bs = [cr(rng.integers(0, nT, nT)) for _ in range(1000)]
        for _ in range(200): p = rng.permutation(nT); ok += np.sign(cr(p[:nT // 2])) == np.sign(cr(p[nT // 2:])) == np.sign(r)
        qq = np.argsort(x_); kk = len(qq) // 5; sl.setdefault(nm, {})[f] = dict(r=f3(r), ci=[f3(v) for v in np.percentile(bs, [2.5, 97.5])], half=ok / 200, top20_minus_bottom20_sd=f3((y_[qq[-kk:]].mean() - y_[qq[:kk]].mean()) / D.y.std()))
RX = pd.DataFrame({f: resid(D[f].values) for f in BASE}); pr = cross_val_predict(make_pipeline(StandardScaler(), RidgeCV(np.logspace(-1, 5, 14))), RX.values, resid(D.y.values), groups=T, cv=GroupKFold(5)); ry = resid(D.y.values)
O['slides'] = dict(n=len(D), 주제=int(nT), 도구별_평균순위=D.groupby('product')['rank'].mean().round(2).sort_values().to_dict(), 도구만의_R2=f3(1 - ((D.y - D.groupby('product').y.transform('mean')) ** 2).mean() / D.y.var()), 도구_고정_뒤_cv_r2=f3(1 - ((ry - pr) ** 2).mean() / ry.var()), assoc=sl); save(); print('slides', O['slides']['n'], O['slides']['도구_고정_뒤_cv_r2'])
