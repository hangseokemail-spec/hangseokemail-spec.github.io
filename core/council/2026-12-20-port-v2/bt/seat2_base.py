# 기준선(앞 협의체 ETF판): SMH30+QQQ70, 자산마다 10일 −3% 종가 → 다음 장 전량 덜기(SHY로), 20일 최고 종가 돌파 → 다시 들기. SMH 200일선 아래면 다시 들 때 반 몫.
# 같은 엔진 규칙(다음 장 종가 체결, 비용 0.05%·총수익)으로 다시 계산해 이 자리 결과와 같은 잣대로 비교.
from seat2_engine import *
def trigw(t, s200half=False):
    a = TRI[:, COL[t]]; m = M10[:, COL[t]]; h = H20[:, COL[t]]; s2 = S200[:, COL[t]]; w = np.ones(N); on = True
    for i in range(1, N):
        if on and m[i] <= -.03: on = False
        elif not on and a[i] >= h[i-1]: on = True
        w[i] = (0.5 if (s200half and a[i] < s2[i]) else 1) if on else 0
    return w
def runw(t, w, cost=.0005):
    ww = np.r_[[1, 1], w[:-2]]; tt = np.abs(np.diff(ww, prepend=1)); r = R[:, COL[t]]; s = R[:, COL['SHY']]
    return ww*r+(1-ww)*s-tt*2*cost, (tt > 1e-9).astype(float)
def base(cost=.0005):
    rs, ts = runw('SMH', trigw('SMH', True), cost); rq, tq = runw('QQQ', trigw('QQQ'), cost)
    return .3*rs+.7*rq, ts+tq
if __name__ == '__main__':
    import json
    o = {}
    for c in (.0005, .0015):
        r, t = base(c); o[f'base_{c}'] = report(r, t)
    o['SPY'] = report(SPYr, np.zeros(N)); o['QQQ'] = report(QQQr, np.zeros(N))
    json.dump(o, open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-20-port-v2/bt/seat2_base.json', 'w'), ensure_ascii=False, default=float, indent=0)
    for k, v in o.items(): print(k, json.dumps(v, ensure_ascii=False, default=float))
