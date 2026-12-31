"""반등 감지기: '켜진 테마 30% 이하일 때만 행동으로'(12/21 전략실이 이 회의로 넘긴 안) 시험. 허브 맨 위에서 돈다.
    python3 core/criteria/weekly/2026-W52/bt/rebound_share.py
사건 = 테마마다 신호가 처음 켜진 날(5거래일 쉼). 켜진 테마 비율 = 그날까지 5거래일 안에 신호가 있던 테마 수 ÷ 19.
성적 = 다음 거래일 종가부터 10거래일, 테마 − SPY. 거짓 경보 = 10거래일 안에 −5%가 먼저 닿음. 구간은 5거래일 묶음 다시 뽑기 90%.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); HUB = os.path.abspath(os.path.join(HERE, *['..'] * 5)); os.chdir(HUB)
sys.path.insert(0, 'core/council/2026-12-19-speed/bt')
from flow_lib import *
from flow_detect import CACHE, once
A = np.array([CACHE[k][0]['a_급락뒤반등'] for k in THEMES])
share = np.array([A[:, max(0, i-4):i+1].any(axis=1).mean() for i in range(N)])
rows = []
for k in THEMES:
    for i in np.where(once(CACHE[k][0]['a_급락뒤반등']))[0]:
        if i < F0 or i + 11 >= N: continue
        path = TI[k][i+1:i+12] / TI[k][i+1] - 1
        rows.append((i, share[i], (fwd(TI[k], i, 10) - fwd(M['SPY'], i, 10)) * 100, fwd(TI[k], i, 10) * 100, bool((path <= -.05).any())))
def stat(z):
    if not z: return None
    v = [x[2] for x in z]; lo, hi = boot([x[0] for x in z], v)
    return dict(사건=len(z), 날묶음=len({x[0] // 5 for x in z}), SPY대비=round(float(np.mean(v)), 2), 구간90=[round(float(lo), 2), round(float(hi), 2)], 이긴비율=round(float(np.mean(np.array(v) > 0)) * 100), 테마수익=round(float(np.mean([x[3] for x in z])), 2), 거짓경보=round(float(np.mean([x[4] for x in z])) * 100))
out = {'기준일': str(DATES[-1]), '이번 신호 날 켜진 비율': {str(DATES[i]): round(float(share[i]) * 100) for i in range(N - 7, N)}}
for pn, a, b in (('고르기 2021~24', F0, ISPL), ('밖 2025~26', ISPL, N)):
    z = [x for x in rows if a <= x[0] < b]
    out[pn] = {'전체': stat(z), **{f'{int(c*100)}% 이하': stat([x for x in z if x[1] <= c]) for c in (.2, .3, .4)}, **{f'{int(c*100)}% 넘음': stat([x for x in z if x[1] > c]) for c in (.2, .3, .4)}}
json.dump(out, open(os.path.join(HERE, 'rebound_share.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
for k, v in out.items(): print(k, json.dumps(v, ensure_ascii=False) if not isinstance(v, dict) or '전체' not in v else '\n  ' + '\n  '.join(f'{a}: {json.dumps(b, ensure_ascii=False)}' for a, b in v.items()))
