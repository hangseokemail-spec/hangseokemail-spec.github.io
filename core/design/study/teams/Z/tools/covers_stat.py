#!/usr/bin/env python3
"""표지 통계: 확인, 부수와 상, 갈래, 나라, 20년, 가판대. 결과는 화면과 stat.json, 표는 ../본것/stat-표지.csv"""
import json, numpy as np, pandas as pd
from covers import *
K = lambda f: f.replace('new/f', 'new/F')
d = table(); H = {K(k): v for k, v in J('p/lines_hand.json').items()}; d['손글줄'] = d.f.map(H); O = {}
n = d[d['set'] == 'new'].copy(); BAD = d.f.str.contains('old/bon-appetit|old/vogue'); d = d[~BAD]; n = d[d['set'] == 'new'].copy(); old = d[d['set'] == 'old']; asme = d[d['set'] == 'asme']; T = titles(n)
f = lambda v: '' if v is None or v != v else f'{v:.3g}'
def show(name, rows, cols):
    O[name] = [dict(zip(cols, [float(x) if isinstance(x, (np.floating, float)) else x for x in r])) for r in rows]; print('\n##', name); print(' | '.join(cols)); [print(' | '.join(f(x) if isinstance(x, float) else str(x) for x in r)) for r in rows]
print('새', len(n), '제호', n.tid.nunique(), '옛', len(old), old.tid.nunique(), '상표지', len(asme), '손글줄', n['손글줄'].notna().sum())
h = n[n['손글줄'].notna()]; print('손글줄 상관(순위):', {k: round(h['손글줄'].corr(h[k], method='spearman'), 2) for k in ('글덩이', '글넓이', '가장자리', '압축', '빈자리', '큰글높이')})
def cmp(A, lab, st=None, keys=KEY):
    r = []
    for k in keys:
        a = np.asarray(lab, bool); D, p, e = perm(A[k], a, st); r.append([k, float(np.nanmedian(A[k][a])), float(np.nanmedian(A[k][~a])), float(D), float(p), float(e)])
    q = holm([x[4] if x[4] == x[4] else 1 for x in r]); return [x + [float(y)] for x, y in zip(r, q)]
C = ['값', '첫째 가운데', '둘째 가운데', '평균차', 'p', '표준화차', '홀름p']
# 1 부수와 상: 미국 안에서만. 상만(부수 50위 밖)과 부수만, 상 후보 표지 20장과 부수만
us = T[T.c == 'US']; g = us[(us.mass != us.award)]; print('상만', (g.award).sum(), '부수만', g.mass.sum(), '둘다', (us.mass & us.award).sum(), '둘다아님', (~us.mass & ~us.award).sum())
show('상만-부수만(미국 제호)', cmp(g, g.award.values), C)
E1 = pd.concat([asme.assign(mass=False, award=True).groupby('tid', as_index=False)[KEY].mean().assign(w=True), us[us.mass & ~us.award].assign(w=False)]); show('상표지20-부수만(미국)', cmp(E1, E1.w.values), C)
al = us[us.mass | us.award]; show('상 있음-없음(부수50위 안, 미국)', cmp(us[us.mass], us[us.mass].award.values), C)
u2 = us[us.mass | us.award]; show('상 있음-없음(미국, 갈래 층)', cmp(u2, u2.award.values, u2.g), C)
show('부수 큼-아님(미국·영국·프랑스, 상 뺌, 나라×갈래 층)', (lambda q: cmp(q, q.mass.values, q.c + q.g))(T[T.c.isin(['US', 'GB', 'FR']) & ~T.award]), C)
# 1b 손으로 센 글줄
for nm, a, b in (('상있음/부수만', h[h.award.astype(bool)], h[h.mass.astype(bool) & ~h.award.astype(bool)]),):
    b = b[b.c == 'US']; z = pd.concat([a, b]).groupby('tid').agg({'손글줄': 'mean', 'award': 'max'}); D = perm(z['손글줄'], z.award); print('손글줄', nm, len(a), len(b), a['손글줄'].median(), b['손글줄'].median(), D)
# 2 갈래, 3 나라
def eta(x, lab, st=None, m=5000):
    x = np.asarray(x, float); ok = ~np.isnan(x); x = x[ok]; l = np.unique(np.asarray(lab)[ok], return_inverse=True)[1]; s = np.zeros(len(x), int) if st is None else np.unique(np.asarray(st)[ok], return_inverse=True)[1]
    for k in np.unique(s): x[s == k] -= x[s == k].mean()
    nn = np.bincount(l); S0 = ((np.bincount(l, x)) ** 2 / nn).sum(); r = np.random.default_rng(2); c = 0; G = [np.where(s == k)[0] for k in np.unique(s)]; y = x.copy()
    for _ in range(m):
        for i in G: y[i] = x[i][r.permutation(len(i))]
        c += (np.bincount(l, y) ** 2 / nn).sum() >= S0
    return S0 / (x ** 2).sum(), (c + 1) / (m + 1)
big = T[T.g.isin([g for g, c in T.g.value_counts().items() if c >= 15])]; ct = big.c.replace({'MX': 'ES·남미', 'ES': 'ES·남미', 'BR': 'ES·남미'}); big = big.assign(cc=ct); B2 = big[big.cc.isin([g for g, c in big.cc.value_counts().items() if c >= 15])]
show('설명하는 몫', [[k, *eta(big[k], big.g, big.c), *eta(B2[k], B2.cc, B2.g)] for k in KEY], ['값', '갈래 몫', '갈래 p', '나라 몫(갈래 뺌)', '나라 p'])
for by, D in (('g', big), ('cc', B2)): print('\n', by); print(pd.concat([D.groupby(by)[KEY].median().round(2), D.groupby(by).size().rename('n')], axis=1).to_string())
r = []
for by, D, st in (('g', big, 'c'), ('cc', B2, 'g')):
    for v in sorted(D[by].unique()):
        for k in KEY: 
            x = perm(D[k], D[by] == v, D[st], 3000); r.append([by + ':' + v, k, float(D[k][D[by] == v].median()), float(D[k][D[by] != v].median()), float(x[0]), float(x[1]), float(x[2])])
q = holm([x[5] if x[5] == x[5] else 1 for x in r]); r = [x + [float(y)] for x, y in zip(r, q)]; o = np.argsort([x[5] for x in r]); 
R = np.array([x[5] if x[5] == x[5] else 1 for x in r]); bh = np.minimum.accumulate((np.sort(R) * len(R) / np.arange(1, len(R) + 1))[::-1])[::-1]; Q = np.empty(len(R)); Q[np.argsort(R)] = bh
r = [x[:7] + [float(y)] for x, y in zip(r, Q)]; show('버릇(FDR 5%)', sorted([x for x in r if x[7] < .05 and abs(x[6]) > .5], key=lambda x: (x[0], x[5])), ['무리', '값', '그 무리', '나머지', '차', 'p', '표준화차', 'q'])
# 4 20년: 같은 제호끼리 짝
COL = '색수 두색_몫 두색_밝기차 평균밝기 평균채도 진한색 빨강몫'.split()   # 일본 옛 표지 60%는 폭 100~200이라 글과 빈자리는 견주지 않는다
def pair(sel=None, keys=COL):
    a = pd.concat([n[n.tid.isin(old.tid) & (n.c != 'JP')], d[d['set'] == 'new300']]).groupby('tid')[KEY].mean(); b = old.groupby('tid')[KEY].mean(); i = a.index.intersection(b.index)
    if sel: i = [t for t in i if t[0] in sel]
    a, b = a.loc[i], b.loc[i]; r = []; g = np.random.default_rng(4)
    for k in keys:
        x = (a[k] - b[k]).dropna().values; s = g.choice([-1, 1], (20000, len(x))); p = ((np.abs((s * x).mean(1)) >= abs(x.mean()) - 1e-12).sum() + 1) / 20001; r.append([k, float(b[k].median()), float(a[k].median()), float(x.mean()), float(p), float(x.mean() / x.std()), f'{(x > 0).sum()}/{len(x)}'])
    for x, y in zip(r, holm([x[4] for x in r])): x.append(float(y))
    return r
CC = ['값', '2006 무렵', '지금', '평균차', 'p', '표준화차', '오른 제호', '홀름p']
show('20년 모두', pair(), CC); show('20년 미국·독일', pair('zs', [k for k in KEY if k != '얼굴높이']), CC); show('20년 일본', pair('f'), CC)
# 5 가판대: 내가 처음 본 한 장과 나머지 열한 장
RK = J('p/racks.json'); P = J('p/standout.json'); D = d.set_index('f'); r = []; V = KEY + ['색다름', '밝기다름', '글다름']
from collections import defaultdict
rows = []
for q, (rk, s) in enumerate(zip(RK, P)):
    fs = [K(f) for _, f in rk]; X = D.loc[fs].copy(); lab = np.array([x == s for x, _ in rk])
    hx = np.stack([np.stack([X[f'색{i}_L'], X[f'색{i}_C'] * np.cos(np.radians(X[f'색{i}_h'])), X[f'색{i}_C'] * np.sin(np.radians(X[f'색{i}_h']))], 1) for i in (1, 2)], 1).astype(float); w = X[['색1_몫', '색2_몫']].values.astype(float)[..., None]; av = (hx * w).sum(1) / w.sum(1)
    X['색다름'] = [np.linalg.norm(av[i] - np.delete(av, i, 0), axis=1).mean() for i in range(12)]; X['밝기다름'] = [abs(X['평균밝기'].iloc[i] - np.delete(X['평균밝기'].values, i)).mean() for i in range(12)]; X['글다름'] = [abs(X['글덩이'].iloc[i] - np.delete(X['글덩이'].values, i)).mean() for i in range(12)]
    X['rack'] = q; X['hit'] = lab; rows.append(X)
Z = pd.concat(rows); assert Z.hit.sum() == 24
u = [[k, float(Z[k][Z.hit].median()), float(Z[k][~Z.hit].median()), *map(float, perm(Z[k], Z.hit, Z.rack))] for k in V]; u = [x + [float(y)] for x, y in zip(u, holm([x[4] for x in u]))]; show('가판대', u, C)
print('뽑힌 다른 표지 수', Z[Z.hit].index.nunique()); print('순위 평균(1이 가장 큼):', {k: round(float(Z.groupby('rack')[k].rank(ascending=False)[Z.hit.values].mean()), 1) for k in V})
Z['비고진함'] = (Z['빈자리'] >= 35) & (Z['진한색'] >= 15); Z['비움'] = Z['빈자리'] >= 35
for k in ('비고진함', '비움'): print(k, '뽑힌', Z[k][Z.hit].mean().round(2), '나머지', Z[k][~Z.hit].mean().round(2), '해당 표지가 뽑힐 몫', round(Z.hit[Z[k]].mean(), 2), int(Z[k].sum()), '아닌 표지', round(Z.hit[~Z[k]].mean(), 3))
U = Z[Z.hit].reset_index().drop_duplicates('f'); print('겹친 표지 뺀 스무 장 가운데값', U[['빈자리', '진한색', '두색_몫', '색수']].median().to_dict())
print('뽑힌 것', [(m, round(a), round(b)) for m, a, b in U[['mag', '빈자리', '진한색']].values])
nn = n; print('전체에서 비고진함', ((nn['빈자리'] >= 35) & (nn['진한색'] >= 15)).mean().round(3), '부수만', ((nn['빈자리'] >= 35) & (nn['진한색'] >= 15))[nn.mass & ~nn.award].mean().round(3), '상', ((nn['빈자리'] >= 35) & (nn['진한색'] >= 15))[nn.award].mean().round(3), '상표지', ((asme['빈자리'] >= 35) & (asme['진한색'] >= 15)).mean().round(3))
json.dump(O, open(S + 'stat.json', 'w'), ensure_ascii=False)
cs = ['set', 'mag', 'c', 'g', 'when', 'mass', 'award', 'des', 'win', 'sales', 'url', '세로비'] + [c for c in d.columns if c[:2] in ('색1', '색2')] + [k for k in KEY if k != '얼굴있음'] + ['따뜻한몫', '얼굴수', '얼굴x', '얼굴y', '손글줄']
d = d[d['set'] != 'new300']; d[cs].rename(columns=dict(set='무리', mag='제호', c='나라', g='갈래', when='호', mass='부수상위', award='상(ASME2026)', des='이름난(내 판단)', win='수상', sales='알라딘판매지수', url='주소')).round(3).to_csv('../본것/stat-표지.csv', index=False)
