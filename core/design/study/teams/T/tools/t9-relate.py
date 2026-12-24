#!/usr/bin/env python3
"""t9 (b)(d) 그림에서 잰 값과 점수의 관계. t9-feat.py가 남긴 것과 점수표를 잇는다.
t9-relate.py <자료: ava|lapis|apdd|icaa|cadb|unsplash> <잰 값 폴더> <meta 폴더> <raw 폴더> <나갈 json>"""
import sys, os, json, glob, numpy as np, pandas as pd, importlib.util
sp = importlib.util.spec_from_file_location('c', os.path.join(os.path.dirname(os.path.abspath(__file__)), 't9-common.py')); c = importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
ds, FD, META, RAW, OUT = sys.argv[1:]
d = pd.concat([pd.read_parquet(f).assign(part=os.path.basename(f)[:-8]) for f in sorted(glob.glob(f'{FD}/{ds}*.parquet'))], ignore_index=True)
FE = None  # 묶음 안에서만 견줄 때 쓰는 묶음
dum = lambda s, least=20: pd.get_dummies(s.where(s.map(s.value_counts()) >= least, '그 밖').astype(str)).to_numpy(float)[:, 1:]
note = ''
if ds == 'ava':
    a = pd.read_csv(f'{META}/AVA.txt', sep=' ', header=None, names=['i', 'id'] + [f's{k}' for k in range(1, 11)] + ['t1', 't2', 'ch'])
    V = a[[f's{k}' for k in range(1, 11)]].to_numpy(float); n = V.sum(1); a['y'] = V @ np.arange(1, 11) / n; a['id'] = a.id.astype(str); a = a[n >= 50]
    d['id'] = d.id.str.replace(r'\.jpg$', '', regex=True); d = d.merge(a[['id', 'y', 't1', 't2', 'ch']], on='id')
    T = np.column_stack([((d.t1 == t) | (d.t2 == t)).to_numpy(float) for t in range(1, 67)]); T = T[:, T.sum(0) >= 20]; FE = d.ch; sub = {}
    sub = {'풍경': d.t1.isin([14]) | d.t2.isin([14])}; note = '주제 꼬리표 66갈래를 맞추고, 같은 공모 안에서도 견줌'
elif ds == 'lapis':
    a = pd.concat([pd.read_csv(f'{META}/lapis_{k}.csv') for k in ('train', 'validation', 'test')]).drop_duplicates('path'); a['id'] = a.path; a['y'] = a.mean_response
    d = d.merge(a[['id', 'y', 'genre', 'style', '2_styles', 'artist']], on='id'); T = np.hstack([dum(d.genre), dum(d['style'])]); sub = {'추상': d.id.str.startswith('abstract'), '구상': d.id.str.startswith('figurative')}; FE = d.artist; note = '갈래와 화풍을 맞추고, 같은 화가 안에서도 견줌'
elif ds == 'apdd':
    a = pd.read_csv(f'{RAW}/apdd.csv', encoding='utf-8', encoding_errors='replace').rename(columns={'filename': 'id', 'Total aesthetic score': 'y', 'Layout and composition': 'y_구도', 'Color': 'y_색', 'Artistic Categories': 'cat'})
    d = d.merge(a[['id', 'y', 'y_구도', 'y_색', 'cat']].drop_duplicates('id'), on='id'); T = dum(d.cat); sub = {'유화': d.cat.str.startswith('oil'), '소묘': d.cat.str.startswith('sketch'), '중국화': d.cat.str.startswith('trad')}; FE = d.cat; note = '그림 갈래(매체, 양식, 소재) 스물넉 갈래를 맞춤'
elif ds == 'icaa':
    r = []
    for f in glob.glob(f'{RAW}/icaa/*/*.csv'):
        x = pd.read_csv(f); x['id'] = x.ID.str.split('/').str[-1]; x['cat'] = f.split('/')[-2][:4] + '_' + os.path.basename(f)[:-4]; r.append(x)
    r = pd.concat(r); g = r.groupby('id'); a = pd.DataFrame({'y': g.score.mean(), '점수 폭': g.score.agg(np.ptp)}).reset_index(); note = f'한 그림이 여러 색 갈래에 겹쳐 들어 있음. 겹친 그림의 점수 폭 최대 {a["점수 폭"].max():.3f}. 색 갈래 30개를 맞춤'
    d = d.merge(a, on='id'); M = pd.crosstab(r.id, r.cat).clip(upper=1).reindex(d.id); T = M.to_numpy(float); sub = {}
    allr = r.assign(z=(r.score - a.y.mean()) / a.y.std()); CATS = {k: [round(g.z.mean(), 3), round(1.96 * g.z.std() / len(g) ** .5, 3), len(g)] for k, g in allr.groupby('cat')}
elif ds == 'cadb':
    J = lambda n: json.load(open(f'{RAW}/cadb/CADB_Dataset/{n}.json')); S, SC, AT = J('composition_scores'), J('scene_categories'), J('composition_attributes')
    d['y'] = d.id.map(lambda i: S[i]['mean']); d['y_아름다움(AADB)'] = d.id.map(lambda i: AT[i]['score']); T = dum(d.id.map(SC).fillna('none')); sub = {}; note = '구도 점수. 장면 아홉 갈래를 맞춤'
elif ds == 'unsplash':
    a = pd.read_csv(f'{META}/unsplash/photos.tsv000', sep='\t', low_memory=False); a = a[(a.stats_views > 0) & (a.stats_downloads > 0)]; a['id'] = a.photo_id + '.jpg'; a['y'] = np.log(a.stats_downloads / a.stats_views)
    a['yr'] = pd.to_datetime(a.photo_submitted_at, format='mixed').dt.year.astype(str); a['lv'] = np.log(a.stats_views); d = d.merge(a[['id', 'y', 'yr', 'lv', 'stats_downloads', 'photographer_username']], on='id'); d['y_내려받기 수(로그)'] = np.log(d.stats_downloads)
    k = pd.read_csv(f'{META}/unsplash/keywords.tsv000', sep='\t', low_memory=False, usecols=['photo_id', 'keyword', 'ai_service_1_confidence', 'ai_service_2_confidence']); k = k[(k.ai_service_1_confidence > 50) | (k.ai_service_2_confidence > 50)]; k['id'] = k.photo_id + '.jpg'; k = k[k.id.isin(d.id)]
    top = k.drop_duplicates(['id', 'keyword']).keyword.value_counts().head(120).index; K = pd.crosstab(k.id, k.keyword)[top].clip(upper=1).reindex(d.id).fillna(0).to_numpy(float)
    T = np.hstack([dum(d.yr), d[['lv']].to_numpy(), K]); FE = d.photographer_username; sub = {}; note = '맞춤: 올린 해, 보기 수(로그), 낱말표 상위 120개. 묶음은 찍은 사람'
d = d.reset_index(drop=True); d['h'] = c.half(d.id); h = d.h.to_numpy(); y = c.z(d.y); d['bright_sub'] = d.get('dL')
d['off'] = np.hypot(d.sx - .5, d.sy - .5); d['goff'] = np.hypot(d.gx - .5, d.gy - .5); d['land'] = (d.aspect > 1.05).astype(float); d['wide'] = np.abs(np.log(d.aspect)); d['logA'] = np.log(d.sarea + .01); d['lt'] = d.Ltop - d.Lbot
N = {'L': '밝기', 'Lsd': '밝기 대비', 'C': '채도', 'vivid': '선명한 색의 몫', 'ncol': '색 수', 'hueR': '색상 모임', 's1': '으뜸 색상의 몫', 'warm': '따뜻한 색의 몫', 'blue': '파랑의 몫', 'green': '초록의 몫', 'pink': '분홍과 자주의 몫', 'bw': '흑백', 'dark': '아주 어두운 곳', 'light': '아주 밝은 곳', 'edge': '가장자리 밀도', 'bytes': '압축 크기', 'Lent': '밝기 엔트로피', 'empty': '빈 곳의 몫', 'symLR': '좌우 대칭', 'symUD': '위아래 대칭', 'aspect': '가로세로비', 'sarea': '주인공 넓이', 'off': '주인공이 가운데에서 떨어진 거리', 'goff': '시선이 가운데에서 떨어진 거리', 'dL': '주인공이 바탕보다 밝은 정도', 'dE': '주인공과 바탕의 색 차이', 'focus': '주인공이 바탕보다 또렷한 정도', 'bgtex': '바탕의 결', 'lt': '위가 아래보다 밝은 정도', 'frame': '액자 테두리', 'sharp': '또렷함', 'gent': '시선이 퍼진 정도'}
if ds == 'cadb' or ds == 'ava' or ds == 'icaa' or ds == 'unsplash': N['nface'] = '얼굴 수'
o = {'자료': ds, '그림': len(d), 'A,B': [int((h == 0).sum()), int((h == 1).sum())], '맞춘 것': note}
def fe(v, g, most=None):
    v = pd.Series(np.asarray(v, float)); k = g.map(g.value_counts()) >= 3; r = v - v.groupby(g).transform('mean'); r[~k] = np.nan; return r.to_numpy()
yt = c.resid(y, list(T.T)); yf = fe(y, FE) if FE is not None else None; rows = {}
for f, nm in N.items():
    if f not in d: continue
    x = d[f].to_numpy(float)
    if np.nanstd(x) == 0: continue
    if f in ('sarea', 'dL', 'dE', 'focus', 'bgtex', 'off'): x = np.where(d.smax > .5, x, np.nan)
    A, B = c.rci(x[h == 0], y[h == 0]), c.rci(x[h == 1], y[h == 1]); xt = c.resid(x, list(T.T)); At, Bt = c.rci(xt[h == 0], yt[h == 0]), c.rci(xt[h == 1], yt[h == 1])
    lo, hi = np.quantile(y, .1), np.quantile(y, .9); u, v = x[(y >= hi) & np.isfinite(x)], x[(y <= lo) & np.isfinite(x)]; s = np.nanstd(x); D = (u.mean() - v.mean()) / s; se = np.sqrt(u.var() / len(u) + v.var() / len(v)) / s
    rep = lambda p, q: bool(p[0] is not None and q[0] is not None and p[0] * q[0] > 0 and q[1] * q[2] > 0)
    r = {'A': A, 'B': B, '되풀이됨': rep(A, B), '맞춘 A': At, '맞춘 B': Bt, '맞춰도 되풀이됨': rep(At, Bt), '없는 것과 같음': bool(max(abs(At[0] or 0), abs(Bt[0] or 0)) < .05), '모두, 맞춤': c.rci(xt, yt), '위 10%와 아래 10% 평균': [round(float(u.mean()), 3), round(float(v.mean()), 3)], 'd': [round(float(D), 3), round(float(D - 1.96 * se), 3), round(float(D + 1.96 * se), 3)]}
    if yf is not None: r['같은 묶음 안'] = c.rci(fe(x, FE), yf)
    for k, m in sub.items(): m = m.to_numpy(); r[k] = c.rci(xt[m], yt[m])
    for k in [k for k in d if k.startswith('y_')]: r[k[2:]] = c.rci(xt, c.resid(c.z(d[k]), list(T.T)))
    ok = np.isfinite(x); q = pd.qcut(pd.Series(x[ok]), 10, duplicates='drop')
    if q.cat.categories.size >= 5: t = pd.DataFrame({'q': q.to_numpy(), 'x': x[ok], 'y': c.z(yt)[ok]}).groupby('q', observed=True); r['열 등분(가운데 값, 맞춘 평균 점수)'] = [[round(float(g.x.median()), 3), round(float(g.y.mean()), 3)] for _, g in t]
    rows[nm] = r
o['값마다'] = rows
# 자리
use = (d.smax > .5) & d.sx.notna()
for nm, xx, yy, m, ar in (('주인공(물체 모형)', d.sx, d.sy, use, d.sarea), ('시선 모형', d.gx, d.gy, use | True, None), ('작은 주인공(15% 아래)', d.sx, d.sy, use & (d.sarea < .15), d.sarea)):
    m = m.to_numpy(); p = c.place(xx[m], yy[m], d.y[m], h[m], None if ar is None else ar[m], list(T[m][:, T[m].std(0) > 0].T))
    # 덤: 가운데에서 떨어진 거리까지 맞춘 뒤에도 그 점이 특별한가
    X, Y = xx[m].to_numpy(float), yy[m].to_numpy(float); R = np.hypot(X - .5, Y - .5); la = [] if ar is None else [np.log(ar[m].to_numpy() + .01)]
    s = c.z(c.resid(c.z(d.y[m]), list(T[m][:, T[m].std(0) > 0].T) + la + [R, R ** 2, R ** 3])); p['덤: 떨어진 거리까지 맞춘 원 안 평균'] = {k: c.disc(X, Y, s, k) for k in c.PTS}
    o['자리, ' + nm] = p
hx = np.histogram2d(d.sy[use], d.sx[use], bins=5, range=[[0, 1], [0, 1]]); yz = pd.Series(c.z(yt)); ix = lambda v: np.clip((v * 5), 0, 4).fillna(0).astype(int)
g = yz[use].groupby([ix(d.sy)[use], ix(d.sx)[use]]); o['주인공 자리 5x5(위에서 아래로): 장수'] = hx[0].astype(int).tolist(); o['같은 5x5: 맞춘 평균 점수(30장 넘는 칸)'] = [[round(float(g.get_group((i, j)).mean()), 3) if (i, j) in g.groups and len(g.get_group((i, j))) > 30 else None for j in range(5)] for i in range(5)]
# 함께 넣어 맞히기: A에서 배워 B에서 맞힘
from sklearn.ensemble import HistGradientBoostingRegressor as G
from sklearn.linear_model import RidgeCV
from sklearn.metrics import r2_score
GR = {'색': ['C', 'Csd', 'Cp95', 'vivid', 'bw', 'colorful', 'ncol', 'colent', 'hueR', 'h1', 's1', 's2', 'dh', 'warm', 'green', 'blue', 'pink'] + [f'hue{i}' for i in range(0, 360, 30)], '밝기와 대비': ['L', 'Lsd', 'dark', 'light', 'Lp5', 'Lp95', 'Lent', 'Ltop', 'Lbot', 'Lleft', 'Lright'], '복잡도와 결': ['edge', 'grad', 'bytes', 'empty', 'sharp'], '대칭과 균형': ['symLR', 'symUD', 'balx', 'baly'], '가로세로비와 테두리': ['aspect', 'frame'], '주인공 자리와 크기': ['sx', 'sy', 'sarea', 'x0', 'x1', 'y0', 'y1', 'gx', 'gy', 'gent', 'nobj', 'off', 'goff'], '주인공과 바탕의 차': ['dL', 'dC', 'dE', 'focus', 'bgtex']}
if 'nface' in d: GR['얼굴'] = [k for k in ('nface', 'fx', 'fy', 'fh', 'ex', 'ey', 'turn') if k in d]
GR = {k: [f for f in v if f in d] for k, v in GR.items()}; allf = [f for v in GR.values() for f in v]; tr, te = h == 0, h == 1; rng = np.random.default_rng(1)
def fit(X, yy):
    # 나무 수는 A 안에서만 세 겹으로 나눠 고른다. B는 마지막에 한 번만 본다
    m = lambda n: G(max_iter=n, learning_rate=.05, max_leaf_nodes=8, min_samples_leaf=40, l2_regularization=5, random_state=0); XA, yA = X[tr], yy[tr]; ff = np.arange(len(yA)) % 3
    best = max((15, 40, 100, 250), key=lambda n: np.mean([r2_score(yA[ff == j], m(n).fit(XA[ff != j], yA[ff != j]).predict(XA[ff == j])) for j in range(3)])); p = m(best).fit(XA, yA).predict(X[te]); t = yy[te]; b = [r2_score(t[i], p[i]) for i in rng.integers(0, len(t), (300, len(t)))]; return [round(float(v), 3) for v in (r2_score(t, p), *np.quantile(b, [.025, .975]))]
F = d[allf].to_numpy(float); tm = RidgeCV(np.logspace(-1, 4, 12)).fit(T[tr], y[tr]); base = np.asarray(tm.predict(T)); o['R2(A에서 배워 B에서)'] = {'잰 값 모두': fit(F, y), '주제만': round(float(r2_score(y[te], base[te])), 3), '잰 값과 주제': fit(np.hstack([F, T]), y), '주제를 뺀 나머지를 잰 값으로': fit(F, y - base), '모둠별(그 모둠만)': {k: fit(d[v].to_numpy(float), y) for k, v in GR.items()}, '모둠을 뺐을 때 모두의 R2': {k: fit(d[[f for f in allf if f not in v]].to_numpy(float), y)[0] for k, v in GR.items()}}
if ds == 'icaa': o['색 갈래별 평균(표준편차 단위, 오차, n)'] = dict(sorted(CATS.items(), key=lambda t: -t[1][0]))
json.dump(o, open(OUT, 'w'), ensure_ascii=False, indent=1, default=float)
print(ds, len(d), '점수에 따른 순서'); 
for k, r in sorted(rows.items(), key=lambda t: -abs(t[1]['모두, 맞춤'][0] or 0)): print(f"{k:16s} A {r['A'][0]} B {r['B'][0]} | 맞춤 {r['맞춘 A'][0]} {r['맞춘 B'][0]} {'O' if r['맞춰도 되풀이됨'] else 'x'} | 묶음 {(r.get('같은 묶음 안') or [None])[0]} | 위아래10% {r['위 10%와 아래 10% 평균']} d {r['d'][0]}", {k: r[k][0] for k in list(sub) + [k[2:] for k in d if k.startswith('y_')]})
print(json.dumps(o['R2(A에서 배워 B에서)'], ensure_ascii=False))
for k in o:
    if k.startswith('자리'): print('#', k, o[k]['n']); [print('  ', n, 'A', o[k][n]['가까움 상관 A'][0], 'B', o[k][n]['가까움 상관 B'][:3], '맞춤', o[k][n]['넓이와 주제 맞춘 상관'][:3], '원', o[k][n]['넓이와 주제 맞춘 원 안 평균'], '거리맞춤', o[k]['덤: 떨어진 거리까지 맞춘 원 안 평균'][n]) for n in c.PTS]; print('   곡선', [(a, b, e) for a, b, e, n in o[k]['대각선 곡선, 맞춘 것'] if b is not None])
