# 연구석 2 격자 시험: 고르기 2021-01~2024-12, 검증 2025-01~2026-12-18, 장기 2007~26. 결과 seat2_grid.json
import json, itertools, sys
from seat2_engine import *
G = dict(score=['blend', 'blend_s', 'blend_v', 'blend_sv', 'm12_1'], K=[8, 9], bufm=[1, 2, 3], near=[0.10, 0.25, 1.0],
         ex=[('none', 0), ('trail', .15), ('trail', .25), ('m10', .10), ('s50', 0)], gate=['none', 'spy', 'spyb'], cap=[None, 3])
out = []
keys = list(G)
for combo in itertools.product(*[G[k] for k in keys]):
    p = dict(zip(keys, combo))
    d, tr, tu, h = run(score=p['score'], K=p['K'], buf=p['K']*p['bufm'], near=p['near'], exitk=p['ex'][0], ex=p['ex'][1], gate=p['gate'], cap=p['cap'])
    rep = report(d, tr); p['ex'] = f"{p['ex'][0]}{p['ex'][1]}"
    out.append({'p': p, 'r': rep})
json.dump(out, open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/seat2_grid.json', 'w'), ensure_ascii=False, default=float)
print(len(out))
