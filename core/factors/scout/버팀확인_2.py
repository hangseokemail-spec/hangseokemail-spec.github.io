"""결과를 본 뒤 덧붙여 본 것(판정은 바꾸지 않음). 사용: python3 버팀확인_2.py <허브 폴더> <값 파일> [계열 id]"""
import sys, os, json, math, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fasttrack_20261225_2 as F
import numpy as np
F.PX = {t: F.px(t) for t in ('GEV', 'ETN', 'PWR', 'VST', 'NRG', 'XLU')}
S = {s['id']: s for s in json.load(open(sys.argv[2]))['result']['series']}
sid = sys.argv[3] if len(sys.argv) > 3 else 'TLPWRCONS'
v, r = S[sid]['values'], [dt.date.fromisoformat(x) for x in S[sid]['release_dates']]
ms = [m for m, _ in v]
lg, av = [math.log(x) for _, x in v], [d + dt.timedelta(days=1) for d in r]
tg = F.TARGETS[sid]
out = {}
def go(**k): return F.run(lg, av, F.YOY3, tg, F.LAGS, True, **k)
out['씨앗 10개 p'] = {s: go(seed=s)['p'] for s in range(20261226, 20261236)}
F.G.LEVEL_PHI_MAX = 0.5  # 대리를 '변화를 쌓는 틀'로 강제
e = [go(seed=s) for s in range(20261225, 20261236)]
out['대리 틀을 변화 쌓기로 바꾸면 p(씨앗 11개)'] = [x['p'] for x in e]
out['그 틀'] = e[0]['model']
F.G.LEVEL_PHI_MAX = 0.9
KEY = [('A', 'ETN', 63), ('B', 'ETN', 63), ('A', 'GEV', 63), ('A', 'PWR', 63)]
def cells(x): return {f'{a} {b} {c}': next((q['rho'], q['n']) for q in x['rows'] if (q['tf'], q['to'], q['lag']) == (a, b, c)) for a, b, c in KEY}
allv = set(range(len(ms)))
out['그대로'] = cells(go())
def drop(nm, f):
    x = go(keep={i for i in allv if not f(ms[i])}); out[nm] = dict(cells(x), p=x['p'], top=[x['top'][k] for k in ('tf', 'to', 'lag', 'rho', 'h1', 'h2')], sign=sorted({q['rho'] > 0 for q in x['rows']}))
drop('2025-01~04 뺌(4월 급락, 반등을 앞둔 달)', lambda m: '2025-01' <= m <= '2025-04')
drop('2024-10~2025-03 뺌(표본 첫 여섯 달)', lambda m: m <= '2025-03')
drop('2026-05 뒤 뺌(지출 급증기)', lambda m: m >= '2026-05')
drop('2025-08~2026-03 뺌(셧다운으로 늦게 나온 달)', lambda m: '2025-08' <= m <= '2026-03')
loo = {}
for i in sorted(allv):
    x = go(keep=allv - {i}); q = cells(x)['A ETN 63'][0]; loo[ms[i]] = q
out['한 달씩 뺀 A ETN 63'] = [min(loo.values()), max(loo.values())]
# 표본을 겹치지 않게(3개월에 하나씩) 뽑으면
days, lv = F.PX['ETN']; arr = [d.toordinal() for d in days]
yo = F.diff_k(np.array(lg), 12); pts = []
for i in range(len(ms)):
    p = int(np.searchsorted(arr, av[i].toordinal()))
    if av[i] >= F.START and p + 63 < len(lv): pts.append((ms[i], round(yo[i] * 100, 1), round((math.exp(lv[p + 63] - lv[p]) - 1) * 100, 1), p))
out['A ETN 63 점(달, 전년비%, 63일 수익%)'] = [q[:3] for q in pts]
out['3달에 하나씩'] = []
for k in range(3):
    q = pts[k::3]; out['3달에 하나씩'].append((len(q), round(F.rho([a[1] for a in q], [a[2] for a in q]), 2)))
# 같은 축 지표와 겹침
g = json.load(open(os.path.join(F.ROOT, 'core/factors/scout/20261225-ergis.json')))['rows']
cm = [m for m in ms if m in g]; b = np.array([math.log(g[m]['ia']) for m in sorted(g)]); gi = sorted(g)
x3, x12, y3, y12 = F.diff_k(np.array(lg), 3), yo, F.diff_k(b, 3), F.diff_k(b, 12)
def cor(x, y):
    t = [(x[ms.index(m)], y[gi.index(m)]) for m in cm if m >= '2024-10' and np.isfinite(x[ms.index(m)]) and np.isfinite(y[gi.index(m)])]
    return len(t), round(F.rho([a for a, _ in t], [c for _, c in t]), 2)
out['ERGIS와 순위상관'] = {'전년비': cor(x12, y12), '석 달': cor(x3, y3), '전년비-ERGIS석달': cor(x12, y3)}
o = [t for t in S if t in F.TARGETS and t != sid]
for t in o:
    d = {m: math.log(z) for m, z in S[t]['values']}; k = [m for m in ms if m in d and m >= '2024-10']
    w = lambda D, m, n: D[m] - D[ms[ms.index(m) - n]]
    me = dict(zip(ms, lg))
    out[f'{t}와'] = {n: round(F.rho([w(me, m, n) for m in k], [w(d, m, n) for m in k]), 2) for n in (12, 3)}
print(json.dumps(out, ensure_ascii=False, indent=1))
