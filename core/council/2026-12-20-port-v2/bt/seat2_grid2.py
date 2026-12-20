# 연구석 2 격자 2차: 칸 값 맞추기(eq: 몇 주마다 같은 몫으로) 추가, 출구 촘촘히. 결과 seat2_grid2_<조각>.json
import json, itertools, sys
from seat2_engine import *
part, nparts = int(sys.argv[1]), int(sys.argv[2])
G = dict(score=['blend', 'blend_v', 'blend_sv'], K=[8, 9], bufm=[1, 2, 3], near=[0.15, 0.25],
         ex=[('none', 0), ('trail', .15), ('trail', .20), ('trail', .25), ('m10', .10), ('m10', .15), ('s50', 0)], gate=['none', 'spy'], cap=[None, 3], eq=[0, 4, 13])
keys = list(G); out = []
for j, combo in enumerate(itertools.product(*[G[k] for k in keys])):
    if j % nparts != part: continue
    p = dict(zip(keys, combo))
    d, tr, tu, h = run(score=p['score'], K=p['K'], buf=p['K']*p['bufm'], near=p['near'], exitk=p['ex'][0], ex=p['ex'][1], gate=p['gate'], cap=p['cap'], eq=p['eq'])
    rep = report(d, tr); p['ex'] = f"{p['ex'][0]}{p['ex'][1]}"; rep['turn'] = round(float(tu[WINS['2007~26'][0]:].sum()/20), 1)
    out.append({'p': p, 'r': rep})
json.dump(out, open(f'/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/seat2_grid2_{part}.json', 'w'), ensure_ascii=False, default=float)
print(len(out))
