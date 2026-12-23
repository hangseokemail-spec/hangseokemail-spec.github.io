#!/usr/bin/env python3
"""LAPIS(그림 11,723점, 평점 281,174개)와 WikiArt Emotions(4,105점)를 직접 계산한다.
쓰는 법: python3 -I t6-작품평점.py <LAPIS 폴더> <WikiArt-Emotions-Ag4.tsv> <낼 json>
받는 곳: https://huggingface.co/datasets/asmaerten/LAPIS (giaa/*.csv, piaa/piaa.csv, image_attributes/image_attributes.csv, CC BY-NC 4.0)
         https://saifmohammad.com/WebPages/wikiartemotions.html
원본 자료는 저장소에 넣지 않는다. 낸 값은 모두 요약값이다."""
import json, sys
import numpy as np, pandas as pd

L, W, OUT = sys.argv[1:4]
Y = 'mean_response'
g = pd.concat([pd.read_csv(f'{L}/{f}.csv') for f in ('train', 'validation', 'test')])
a = pd.read_csv(f'{L}/image_attributes.csv').drop(columns=['path'])
d = g.merge(a, on='image_filename')
d['fig'] = d['2_styles'].eq('FIGURATIVE')
d['chroma_mean'] = np.hypot(d['mean a channel'], d['mean b channel (Lab)'])
d['warm'] = d['mean b channel (Lab)']
R = {'n_img': len(d), 'mean': d[Y].mean(), 'sd': d[Y].std()}
r2 = lambda x: round(float(x), 3)


def table(col, df=d):
    return {k: {'n': int(len(v)), '평균': round(v[Y].mean(), 1), 'sd': round(v[Y].std(), 1)} for k, v in df.groupby(col)}


R['그림종류'], R['소재'], R['양식'] = table('2_styles'), table('genre', d[d.fig]), table('style')
f, b = d[d.fig][Y], d[~d.fig][Y]
R['구상_추상_d'] = r2((f.mean() - b.mean()) / np.sqrt((f.var() + b.var()) / 2))
lo, hi = d[Y].quantile([.1, .9])
R['추상_몫'] = {'아래10%': r2((~d[d[Y] <= lo].fig).mean()), '위10%': r2((~d[d[Y] >= hi].fig).mean())}

# 화면 값: 소재와 양식을 뺀 뒤의 상관, 다섯 토막 평균
cols = {'밝기 L 평균': 'mean L channel', '채도 S 평균': 'mean S channel', '색의 세기(Lab)': 'chroma_mean', '노랑 쪽 b': 'warm', '빨강 쪽 a': 'mean a channel',
        '밝기 대비': 'RMS contrast', '색의 가짓수(엔트로피)': 'Color entropy', '색 퍼짐 std a': 'std a channel', '색 퍼짐 std b': 'std b channel (Lab)',
        '복잡도': 'Complexity', '선의 촘촘함': 'Edge density', '좌우 대칭': 'Mirror symmetry', '신경망 좌우 대칭': 'CNN symmetry left-right', '균형 벗어남(DCM)': 'DCM distance',
        '프랙털 2D': '2D Fractal dimension', '스펙트럼 기울기': 'Slope Redies', '자기 닮음': 'Self-similarity (PHOG)', '가로세로비': 'Aspect ratio'}
R['화면값'] = {}
for grp, df in {'구상': d[d.fig], '추상': d[~d.fig]}.items():
    y0 = df[Y] - df.groupby(['genre', 'style'])[Y].transform('mean')
    o = {}
    for k, c in cols.items():
        x = df[c]; x0 = x - x.groupby([df['genre'], df['style']]).transform('mean')
        q = pd.qcut(x, 5, labels=False, duplicates='drop')
        qr = pd.qcut(x0, 5, labels=False, duplicates='drop')
        o[k] = {'순위상관': r2(x.rank().corr(df[Y].rank())), '소재양식뺀_순위상관': r2(x0.rank().corr(y0.rank())),
                '다섯토막_평균': [round(v, 1) for v in df[Y].groupby(q).mean()], '다섯토막_가운데값': [round(v, 3) for v in x.groupby(q).median()],
                '뺀_다섯토막': [round(v, 1) for v in y0.groupby(qr).mean()]}
    R['화면값'][grp] = o

# 화면 값 전부와 소재, 양식이 각각 설명하는 몫(다섯 겹 교차, 최소제곱)
rng = np.random.default_rng(6); fold = rng.integers(0, 5, len(d))
num = d[list(cols.values())]; X1 = ((num - num.mean()) / num.std()).fillna(0).values; X1 = np.hstack([X1, X1 ** 2])
X2 = pd.get_dummies(d['genre']).values.astype(float); X3 = pd.get_dummies(d['style']).values.astype(float)


def cv(X):
    p = np.zeros(len(d)); X = np.c_[np.ones(len(d)), X]
    for i in range(5):
        tr = fold != i; w = np.linalg.lstsq(X[tr], d[Y].values[tr], rcond=None)[0]; p[~tr] = X[~tr] @ w
    return r2(1 - ((d[Y] - p) ** 2).sum() / ((d[Y] - d[Y].mean()) ** 2).sum())


R['설명몫_R2'] = {'화면값 18개': cv(X1), '소재': cv(X2), '양식': cv(X3), '소재+양식': cv(np.hstack([X2, X3])), '모두': cv(np.hstack([X1, X2, X3]))}

# 사람마다 얼마나 갈리나
p = pd.read_csv(f'{L}/piaa.csv', keep_default_na=False, na_values=[''])
R['n_rating'], R['n_people'] = len(p), int(p.participant_id.nunique())
im = p.groupby('image_id').rating; loo = (im.transform('sum') - p.rating) / (im.transform('count') - 1)
p['loo'] = loo; p['fig'] = p['2_styles'].eq('FIGURATIVE')
cr = p.groupby('participant_id').apply(lambda t: pd.Series({'r': t.rating.corr(t.loo), 'n': len(t), 'rf': t[t.fig].rating.corr(t[t.fig].loo), 'ra': t[~t.fig].rating.corr(t[~t.fig].loo),
                                                        'gap': t[t.fig].rating.mean() - t[~t.fig].rating.mean(), 'age': t.age.iloc[0], 'art': t['Art Interest VAIAK'].iloc[0], 'edu': t.demo_edu.iloc[0], 'sex': t.demo_gender.iloc[0]}))
cr = cr[cr.n >= 50]
for c in ('r', 'rf', 'ra', 'gap', 'age', 'art'): cr[c] = pd.to_numeric(cr[c])
R['한사람과_나머지평균_상관'] = {'사람': len(cr), '가운데값': r2(cr.r.median()), '사분위': [r2(v) for v in cr.r.quantile([.25, .75])], '구상 안': r2(cr.rf.median()), '추상 안': r2(cr.ra.median()), '0보다 작은 사람': r2((cr.r < 0).mean())}
ok = cr.gap.notna(); R['구상빼기추상_사람마다'] = {'가운데값': r2(cr.gap.median()), '추상을 더 준 사람': r2((cr.gap[ok] < 0).mean()), '미술관심과의 상관': r2(cr.gap.corr(cr.art)), '나이와의 상관': r2(cr.gap.corr(cr.age))}
cut = cr.art.median(); R['구상빼기추상_사람마다']['관심 낮은 반'] = r2(cr[cr.art <= cut].gap.mean()); R['구상빼기추상_사람마다']['관심 높은 반'] = r2(cr[cr.art > cut].gap.mean())
R['나이'] = {'가운데값': r2(cr.age.median()), '범위': [r2(cr.age.min()), r2(cr.age.max())]}
top = p.groupby('participant_id').filter(lambda t: len(t) >= 50).groupby(['participant_id', 'genre']).rating.mean().unstack()
R['가장 높게 준 소재(사람 몫)'] = {k: r2(v) for k, v in top.idxmax(axis=1).value_counts(normalize=True).items()}
R['가장 낮게 준 소재(사람 몫)'] = {k: r2(v) for k, v in top.idxmin(axis=1).value_counts(normalize=True).items()}
R['나라'] = p.drop_duplicates('participant_id').nationality.value_counts().head(8).to_dict()

w = pd.read_csv(W, sep='\t'); r = 'Ave. art rating'; w[r] = pd.to_numeric(w[r], errors='coerce')
z = {'n': len(w), '평균': r2(w[r].mean())}
z['얼굴'] = {k: {'n': len(v), '평균': r2(v[r].mean())} for k, v in w.groupby('Face/body')}
z['양식묶음'] = {k: {'n': len(v), '평균': r2(v[r].mean())} for k, v in w.groupby('Style')}
adj = w[r] - w.groupby('Category')[r].transform('mean'); z['얼굴_양식뺀'] = {k: r2(v.mean()) for k, v in adj.groupby(w['Face/body'])}
z['얼굴_묶음안'] = {f'{k[0]}|{k[1]}': [len(v), r2(v[r].mean())] for k, v in w.groupby(['Style', 'Face/body'])}
E = [c for c in w if c.startswith('Art (image+title)')]
z['감정별_평점'] = {c.split(': ')[1]: {'n': int((w[c] == 1).sum()), '평균': r2(w[w[c] == 1][r].mean()), '양식뺀': r2(adj[w[c] == 1].mean())} for c in E}
R['WikiArtEmotions'] = z
json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1, default=float)
