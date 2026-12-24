"""계산이 찾은 구조로 새로 만든 팔레트 여덟. 글자 대비, 구조 네 가지, 자료 속 팔레트와의 거리, 주가 색과의 부딪힘을 잰다.
쓰기: python t10-new-palettes.py <특징 npz> <낼 json>"""
import ast, importlib.util, json, os, sys
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor as GB
h = os.path.dirname(os.path.abspath(__file__)); s = importlib.util.spec_from_file_location('c', h + '/t10-common.py'); c = importlib.util.module_from_spec(s); s.loader.exec_module(c)
ns = dict(np=np, c=c); [exec(compile(ast.Module([n], []), 'p', 'exec'), ns) for n in ast.parse(open(h + '/t10-palettes.py').read()).body if isinstance(n, ast.FunctionDef) and n.name in ('hue_struct', 'feats')]
R5 = ['바탕', '면', '보조', '포인트', '글']
P = [('새벽 물가', '청록 한 갈래 사다리. 보통 사람이 준 점수에서 가장 자주 위에 온 꼴', [(.965, .018, 195), (.87, .055, 195), (.71, .085, 203), (.49, .082, 213), (.28, .05, 228)], [62, 22, 9, 3, 4], '바다, 여행, 과학, 쉼'),
     ('솔숲', '초록 한 갈래 사다리. 밝은 잎에서 그늘까지', [(.965, .022, 145), (.87, .06, 152), (.70, .085, 158), (.485, .078, 164), (.275, .042, 175)], [60, 23, 10, 3, 4], '자연, 건강, 책'),
     ('모래 언덕', '따뜻한 갈색 사다리. 색상은 85도에서 25도로 천천히 돌아간다', [(.96, .022, 88), (.865, .05, 78), (.71, .068, 62), (.50, .072, 42), (.275, .035, 25)], [64, 20, 8, 3, 5], '역사, 음식, 공예'),
     ('살구와 바다', '누그러진 색 셋에 살구 포인트 하나. 색을 즐겨 모으는 사람들의 자료에서 위에 온 꼴', [(.96, .025, 92), (.87, .05, 105), (.71, .065, 155), (.535, .122, 38), (.28, .036, 195)], [58, 22, 11, 4, 5], '이야기, 행사, 카드'),
     ('놀이터', '색이 많은 화면을 좋아한 결과를 옮긴 시험용. 어린 응답자에게서 더 컸지만 미국 안에서만 보면 차이가 작았다', [(.97, .028, 98), (.885, .09, 95), (.80, .10, 170), (.715, .135, 52), (.31, .055, 225)], [50, 22, 15, 8, 5], '초등학생 화면(먼저 물어볼 것)'),
     ('마른 장미', '붉은 흙빛 사다리. 채도를 0.08 아래로 묶었다', [(.96, .016, 60), (.865, .045, 45), (.71, .068, 28), (.49, .078, 12), (.275, .042, 350)], [63, 21, 8, 3, 5], '편지, 전시, 화장품'),
     ('밤바다', '어두운 바탕에서 밝은 글로 거슬러 오르는 사다리', [(.225, .032, 235), (.335, .048, 226), (.56, .072, 208), (.80, .088, 185), (.965, .016, 165)], [60, 24, 7, 4, 5], '첫 화면, 음악, 게임'),
     ('안개와 먹', '무채색에 가까운 바탕에 바랜 옥빛 하나', [(.97, .006, 95), (.885, .011, 95), (.70, .022, 130), (.49, .072, 172), (.26, .012, 160)], [66, 20, 6, 3, 5], '글이 긴 화면, 자료')]
lum = lambda v: float(c.lin(v) @ [.2126, .7152, .0722]); con = lambda a, b: round((max(lum(a), lum(b)) + .05) / (min(lum(a), lum(b)) + .05), 2)
Z = np.load(sys.argv[1]); fn = [str(v) for v in Z['names']]; M = {n: GB(max_iter=250, learning_rate=.06, max_leaf_nodes=15, l2_regularization=1., random_state=0).fit(Z[n + '_X'], Z[n + '_y']) for n in ('mturk', 'kuler', 'cl_heart')}
bank = {n: c.oklab(Z[n + '_rgb']) for n in M}; out = []; bad = []
for nm, why, lchs, area, use in P:
    a = np.array(lchs, float); lab = np.column_stack([a[:, 0], a[:, 1] * np.cos(np.radians(a[:, 2])), a[:, 1] * np.sin(np.radians(a[:, 2]))]); rgb = c.oklab_to_rgb(lab)
    if rgb.min() < -1e-3 or rgb.max() > 1.001: bad.append((nm, '화면 밖의 색', rgb.round(3).tolist()))
    q = np.clip(rgb, 0, 1); q = (q * 255).round() / 255; hx = ['#%02x%02x%02x' % tuple(int(round(v * 255)) for v in r) for r in q]; F, _ = ns['feats'](q[None]); x = np.array([[F[f][0] for f in fn]])
    bg, sf, sp, ac, tx = q; on = '바탕' if con(bg, ac) >= con(tx, ac) else '글'; w = {'글/바탕': con(tx, bg), '글/면': con(tx, sf), f'포인트 위 글자({on}색)/포인트': con(bg if on == '바탕' else tx, ac), '포인트를 글자로/바탕': con(ac, bg), '글/보조': con(tx, sp)}
    if min(list(w.values())[:3]) < 4.5: bad.append((nm, w))
    L, C, H = c.lch(c.oklab(q)); hit = [f'{r}({k})' for r, l_, ch, hu in zip(R5, L, C, H) for k, o in (('빨강', 25), ('파랑', 257)) if ch >= .045 and abs((hu - o + 180) % 360 - 180) <= 35]
    near = {n: round(float(min(np.linalg.norm(b - c.oklab(q)[None], axis=-1).mean(1))), 3) for n, b in bank.items()}
    pred = {n: float(m.predict(x)[0]) for n, m in M.items()}; rk = {n: round(float((m.predict(Z[n + '_X']) < pred[n]).mean() * 100)) for n, m in M.items()}
    st = {'가장 센 채도': [round(float(F['C_max'][0]), 3), bool(F['C_max'][0] <= .131)], '색상 호의 너비(도)': [round(float(F['hue_arc'][0])), bool(F['hue_arc'][0] <= 105)], '가장 좁은 밝기 간격': [round(float(F['L_step_min'][0]), 3), bool(F['L_step_min'][0] >= .038)], '이웃 색 거리/전체 거리': [round(float(F['adj_ratio'][0]), 3), bool(F['adj_ratio'][0] <= .761)]}
    out.append({'이름': nm, '이유': why, '어울리는 곳': use, '색': [{'역할': r, 'hex': hh, 'oklch': [round(float(v[0]), 3), round(float(v[1]), 3), round(float(v[2]))], '넓이': ar} for r, hh, v, ar in zip(R5, hx, zip(L, C, H), area)], '글자 대비': w, '구조 네 가지(값, 갖췄나)': st,
                '계산 모형의 짐작 순위(백분위, 사람이 매긴 것이 아님)': rk, '자료 속 가장 가까운 팔레트와의 거리(oklab)': near, '금융 화면': '쓰지 않는다' if hit else '배경과 글에만 조건부. 주가 상승, 하락 색은 따로 둔다', '주가 색과 부딪히는 칸': hit}); print(nm, hx, w, st, rk, near, hit, sum(area))
json.dump({'무엇': '우리가 새로 만든 팔레트 여덟. 내려받은 팔레트를 베끼지 않았고 가장 가까운 것과의 거리를 함께 적었다', '아직 모르는 것': '사람에게 물어본 점수가 아니다. 넓이는 우리가 정한 값으로, 60:30:10처럼 재 본 근거가 없다. 짐작 순위는 띠 그림 점수로 배운 모형의 값이라 화면에 칠한 뒤의 점수가 아니다',
  '공통 규칙': {'글자 대비': '글/바탕, 글/면, 포인트 위 글자 모두 4.5 이상', '금융 화면': '빨강은 상승, 파랑은 하락의 뜻이 있다. oklch 색상 25도와 257도에서 35도 안이고 채도 0.045 이상인 칸이 하나라도 있으면 쓰지 않는다', '보조색': '글자색으로 쓰지 않는다. 넓은 면, 그림, 선에만'}, '팔레트': out}, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1); print('걸린 것', bad)
