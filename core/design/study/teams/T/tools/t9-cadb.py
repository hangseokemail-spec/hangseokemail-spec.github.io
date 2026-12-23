#!/usr/bin/env python3
"""t9 CADB: 다섯 사람이 구도만 채점한 9,497장. 사람이 그린 네모로 가운데·삼분할·황금비를 견준다.
t9-cadb.py <CADB_Dataset 폴더> <나갈 json>"""
import sys, os, json, numpy as np, pandas as pd, importlib.util
from PIL import Image
sp = importlib.util.spec_from_file_location('c', os.path.join(os.path.dirname(os.path.abspath(__file__)), 't9-common.py')); c = importlib.util.module_from_spec(sp); sp.loader.exec_module(c)
R0, out = sys.argv[1:]; J = lambda n: json.load(open(f'{R0}/{n}.json'))
S, E, AT, SC = J('composition_scores'), J('composition_elements'), J('composition_attributes'), J('scene_categories')
K = ["center", "rule_of_thirds", "golden_ratio", "horizontal", "vertical", "diagonal", "curved", "fill_the_frame", "radial", "vanishing_point", "symmetric", "triangle", "pattern", "none"]
KO = dict(zip(K, ['가운데', '삼분할', '황금비', '가로선', '세로선', '사선', '굽은 선', '가득 채움', '방사', '소실점', '대칭', '세모', '되풀이 무늬', '갈래 없음']))
rows = []
for f, s in S.items():
    W, H = Image.open(f'{R0}/images/{f}').size; e = E.get(f, {}); r = {'id': f, 's': s['mean'], 'sd': np.std(s['scores'], ddof=1), 'scene': SC.get(f), 'asp': W / H, 'raw': s['scores']}
    for k in K: r[k] = int(k in e)
    r['nk'] = sum(k in e for k in K if k != 'none')
    bx = [b for k in K[:3] for b in e.get(k, []) if len(b) == 4]
    if bx:
        b = max(bx, key=lambda b: abs((b[2] - b[0]) * (b[3] - b[1]))); r['x'], r['y'] = (b[0] + b[2]) / 2 / W, (b[1] + b[3]) / 2 / H; r['area'] = abs((b[2] - b[0]) * (b[3] - b[1])) / W / H; r['nb'] = len(bx)
    for k, v in AT.get(f, {}).items(): r['a_' + k] = v
    rows.append(r)
d = pd.DataFrame(rows); d['h'] = c.half(d.id); d['z'] = c.z(d.s); o = {'그림': len(d), '평균과 표준편차': [round(d.s.mean(), 3), round(d.s.std(), 3)], '다섯 사람 표준편차 평균': round(d.sd.mean(), 3)}
M = np.array(d.raw.tolist()); wv = M.var(1, ddof=1).mean(); bv = d.s.var() - wv / 5; o['한 사람 점수에서 그림 몫'] = round(bv / (bv + wv), 3); o['다섯 평균의 믿을 만함'] = round(bv / (bv + wv / 5), 3)
sc = pd.get_dummies(d.scene.fillna('none')).to_numpy(float)[:, 1:]; d['zr'] = c.z(c.resid(d.z.to_numpy(), list(sc.T)))
def grp(g, v='z'):
    m = g[v].mean(); e = 1.96 * g[v].std() / len(g) ** .5; return [round(m, 3), round(m - e, 3), round(m + e, 3), len(g)]
o['구도 갈래별 평균(표준편차 단위)'] = {KO[k]: {'붙은 것 모두': grp(d[d[k] == 1]), 'A,B': [round(d[(d[k] == 1) & (d.h == i)].z.mean(), 3) for i in (0, 1)], '그 갈래만': grp(d[(d[k] == 1) & (d.nk <= 1)]) if ((d[k] == 1) & (d.nk <= 1)).sum() > 20 else None, '장면 맞춤': grp(d[d[k] == 1], 'zr'), '높은 구도(4점 이상) 몫': round((d[d[k] == 1].s >= 4).mean(), 3)} for k in K}
o['갈래 수별'] = {int(k): grp(g) for k, g in d.groupby(d.nk.clip(upper=5))}
X = np.column_stack([d[k] for k in K[:-1]]); bA = []
for i in (0, 1, None):
    k = np.ones(len(d), bool) if i is None else (d.h == i).to_numpy(); A = np.column_stack([np.ones(k.sum()), X[k], sc[k]]); b, *_ = np.linalg.lstsq(A, d.z[k], rcond=None); r = d.z[k] - A @ b; se = np.sqrt(np.diag(np.linalg.inv(A.T @ A)) * r.var()); bA.append((b[1:14], se[1:14], 1 - r.var() / d.z[k].var()))
o['함께 넣은 회귀(갈래+장면)'] = {KO[k]: {'전체': [round(bA[2][0][i], 3), round(bA[2][0][i] - 1.96 * bA[2][1][i], 3), round(bA[2][0][i] + 1.96 * bA[2][1][i], 3)], 'A,B': [round(bA[0][0][i], 3), round(bA[1][0][i], 3)]} for i, k in enumerate(K[:-1])}; o['그 회귀 R2'] = round(bA[2][2], 3)
one = d[d.x.notna() & (d.nb == 1)]; sc1 = sc[one.index]
o['네모 하나인 그림의 자리'] = c.place(one.x, one.y, one.s, one.h, one.area, list(sc1.T)); a = one.area
o['주인공 네모 넓이 다섯 등분'] = {f'{g.area.min():.2f}~{g.area.max():.2f}': grp(g) for _, g in one.groupby(pd.qcut(a, 5))}
for lab, q in (('작은 주인공(10% 아래)', a < .1), ('중간(10~30%)', (a >= .1) & (a < .3)), ('큰 주인공(30% 위)', a >= .3)): o['자리, ' + lab] = c.place(one.x[q], one.y[q], one.s[q], one.h[q])
o['좌우'] = {'왼쪽(x<.45)': grp(one[one.x < .45]), '가운데': grp(one[one.x.between(.45, .55)]), '오른쪽(x>.55)': grp(one[one.x > .55])}
o['위아래'] = {'위(y<.42)': grp(one[one.y < .42]), '가운데': grp(one[one.y.between(.42, .58)]), '아래(y>.58)': grp(one[one.y > .58])}
at = [k for k in d if k.startswith('a_') and k != 'a_score']; o['속성 점수와 구도 점수의 상관(AADB 속성)'] = {k[2:]: [c.rci(d[k].to_numpy()[d.h == i], d.s.to_numpy()[d.h == i])[:3] for i in (0, 1)] for k in at}
o['속성 점수와 아름다움 점수의 상관(AADB 전체 점수)'] = {k[2:]: c.rci(d[k].to_numpy(), d.a_score.to_numpy())[:3] for k in at}; o['구도 점수와 아름다움 점수'] = c.rci(d.s.to_numpy(), d.a_score.to_numpy())
o['장면별'] = {str(k): grp(g) for k, g in d.groupby('scene')}
json.dump(o, open(out, 'w'), ensure_ascii=False, indent=1, default=float); print(json.dumps(o, ensure_ascii=False, default=float))
