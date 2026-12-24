"""웹 화면 보태기: 다섯 토막의 경계값, 값을 함께 넣은 기울기, 미국 안에서만 본 나이 차이. 쓰기: python t10-screen-more.py <자료 폴더> <특징 csv 폴더> <낼 json>"""
import json, sys
import numpy as np, pandas as pd
R, F, OUT = sys.argv[1:4]; w = pd.read_csv(F + '/web.csv'); ca = pd.read_csv(F + '/calista.csv'); O = {}
d = pd.read_csv(R + '/liw/ae_only_unambiguous_1000.csv', index_col=0, low_memory=False).drop_duplicates(['participant_id', 'website']); d['y'] = (d['response.x'] + d['response.y']) / 2; d['y'] -= d.groupby('participant_id').y.transform('mean')
for n, t in (('웹 화면 398', w), ('둘 중 고르기 100', ca)): O['다섯 토막 경계(20, 40, 60, 80%) ' + n] = {f: t[f].quantile([.2, .4, .6, .8]).round(3).tolist() for f in ('edge', 'jpeg_kb', 'colors_n', 'main_color', 'main3', 'L_mean', 'dark', 'white', 'blank')}
S = d.groupby('website').y.mean().rename('s').reset_index().rename(columns={'website': 'key'}).merge(w, on='key'); X = S[['jpeg_kb', 'colors_n', 'L_mean', 'L_sd', 'C_mean', 'blank', 'align_v', 'align_h', 'sym_lr']]; A = np.c_[np.ones(len(X)), (X - X.mean()) / X.std()]; rg = np.random.default_rng(1)
b = np.linalg.lstsq(A, S.s, rcond=None)[0]; B = np.array([np.linalg.lstsq(A[i], S.s.values[i], rcond=None)[0] for i in (rg.integers(0, len(X), len(X)) for _ in range(1000))]); lo, hi = np.percentile(B, [2.5, 97.5], 0)
O['함께 넣은 기울기(1표준편차에 몇 점, 화면 단위 구간)'] = {f: [round(float(v), 3) for v in (b[i + 1], lo[i + 1], hi[i + 1])] for i, f in enumerate(X.columns)}; m = w.set_index('key'); u = d[d['country0.x'] == 'United States']
def sl(q, f):
    q = q[q.website.isin(m.index)]; x = q.website.map((m[f] - m[f].mean()) / m[f].std()); x = x - x.groupby(q.participant_id).transform('mean'); y = q.y - q.y.groupby(q.participant_id).transform('mean'); return round(float((x * y).sum() / (x * x).sum()), 3)
O['미국 사람만 나이별 기울기'] = {n: dict(사람=int(q.participant_id.nunique()), **{f: sl(q, f) for f in ('edge', 'jpeg_kb', 'colors_n', 'C_mean', 'main_color', 'blank')}) for n, a, z in (('12~14', 0, 14), ('15~17', 15, 17), ('18~24', 18, 24), ('25~39', 25, 39), ('40~59', 40, 59), ('60~', 60, 99)) for q in [u[(u['age.x'] >= a) & (u['age.x'] <= z)]]}
O['응답자 나이(12~15)'] = {int(k): int(v) for k, v in d.drop_duplicates('participant_id')['age.x'].value_counts().sort_index().head(4).items()}
json.dump(O, open(OUT, 'w'), ensure_ascii=False, indent=1); print(json.dumps(O, ensure_ascii=False))
