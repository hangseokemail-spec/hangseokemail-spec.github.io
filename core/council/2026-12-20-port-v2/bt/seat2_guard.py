# 계좌 안전선 덧씌우기: 전략(그림자) 곡선이 고점 대비 −g 이하로 닫히면 다음 장 종가에 전체의 f를 SHY로, 그림자 곡선이 20일 최고를 다시 넘으면 다음 장에 되돌림.
# 대상: 2차 격자 고르기 순위 상위 30. 덧씌울 값(g,f)도 고르기 구간 목표 함수로만 고름.
import json, numpy as np
from seat2_engine import *
from seat2_pick2 import G, obj, okw, nm
SHYr = R[:, COL['SHY']]
def guard(d, g, f, cost=.0005):
    c = np.cumprod(1+d); pk = np.maximum.accumulate(c); h20 = rmax(c[:, None], 20)[:, 0]
    w = np.zeros(N); on = False
    for i in range(1, N):
        if not on and c[i]/pk[i]-1 <= -g: on = True
        elif on and c[i] >= h20[i-1]: on = False
        w[i] = f if on else 0
    ww = np.r_[[0, 0], w[:-2]]; t = np.abs(np.diff(ww, prepend=0))
    return (1-ww)*d+ww*SHYr-t*2*cost, (t > 1e-9).astype(float)
def kw(p):
    ex = p['ex']; exk = ''.join(ch for ch in ex if ch.isalpha()); exv = float(ex[len(exk):] or 0)
    return dict(score=p['score'], K=p['K'], buf=p['K']*p['bufm'], near=p['near'], exitk=exk, ex=exv, gate=p['gate'], cap=p['cap'], eq=p.get('eq', 0))
res = []
for g0 in G[:30]:
    d, tr, tu, h = run(**kw(g0['p']))
    for g in (None, .10, .15, .20):
        for f in ((1.0,) if g is None else (.5, 1.0)):
            if g is None: dd, tt = d, tr
            else:
                dd, gt = guard(d, g, f); tt = tr+gt
            rep = report(dd, tt); res.append({'p': dict(g0['p'], guard=g, gf=f), 'r': rep, 'o': obj(rep['고르기'])})
res.sort(key=lambda x: x['o'], reverse=True)
print('덧씌운 조합', len(res))
def ln(x):
    r = x['r']; return f"{nm(x['p'])}·안전선{x['p']['guard']}×{x['p']['gf']} | 고르기 {r['고르기']['cagr']}/{r['고르기']['mdd']}/{r['고르기']['cap']} | 검증 {r['검증']['cagr']}/{r['검증']['mdd']}/{r['검증']['cap']} | 5년 {r['5년']['cagr']}/{r['5년']['mdd']} 2년 {r['2년']['cagr']}/{r['2년']['mdd']} 1년 {r['1년']['cagr']}/{r['1년']['mdd']} | 07~26 {r['2007~26']['cagr']}/{r['2007~26']['mdd']} {r['대세하락']} 바꿈 {r['2007~26']['tpy']}"
for x in res[:12]: print(">>", ln(x))
p_all = [x for x in res if okw(x['r'], '고르기') and okw(x['r'], '검증')]
print('고르기·검증 둘 다 통과', len(p_all), '/', len(res))
for x in p_all[:12]: print(">>", res.index(x), ln(x))
json.dump([dict(p=x['p'], r=x['r']) for x in res[:40]], open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/seat2_guard.json', 'w'), ensure_ascii=False, default=float)
