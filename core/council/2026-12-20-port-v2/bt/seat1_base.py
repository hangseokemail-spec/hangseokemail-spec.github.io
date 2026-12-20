# 연구석 1 — 기준선(12/19 예비안: 다이얼50·코어20%·출구 몫 a4) 총수익 재현 + 그냥 들기 비교
import json, numpy as np
from seat1_engine import *
def base(core=.2, x=.5, cost=.0005, fast=-.03):
    wS = tw('SMH', fast); wQ = tw('QQQ', fast)
    g = TRI['SMH'] < SMA200['SMH']
    wS = np.where(g, wS * .5, wS)
    S = x * (core + (1 - core) * wS); Q = (1 - x) * (core + (1 - core) * wQ); free = 1 - S - Q
    get('XLP'); get('XLU'); get('XLV')
    below = TRI['SPY'] < SMA200['SPY']
    ws = [S, Q]; rs = [R['SMH'], R['QQQ']]; shy = np.zeros(N)
    for e in ('XLP', 'XLU', 'XLV'):
        te = tw(e, fast); on = (te == 1) & ~below; ws.append(free / 3 * on); rs.append(R[e]); shy += free / 3 * ~on
    ws.append(shy); rs.append(R['SHY'])
    Wm = np.vstack(ws); Wm[:, :D('2006-06-01')] = 0; Rm = np.vstack(rs)
    Wl = np.c_[np.zeros((len(ws), 2)), Wm[:, :-2]]; d = np.diff(np.c_[np.zeros((len(ws), 1)), Wl], axis=1)
    r = (Wl * Rm).sum(0) - np.abs(d).sum(0) * cost
    cnt = np.maximum((d < -1e-9).sum(0), (d > 1e-9).sum(0)).astype(float); cnt[:D('2006-06-01') + 3] = 0
    return r, cnt
if __name__ == '__main__':
    out = {}
    r, c = base(); out['기준선 a4(총수익 재현)'] = report(r, c)
    r, c = base(cost=.0015); out['기준선 a4 비용0.15%'] = report(r, c)
    z = np.zeros(N)
    for t in ('SPY', 'QQQ', 'SMH'):
        rr = R[t].copy(); rr[:D('2006-06-03')] = 0; out[f'{t} 그냥 들기'] = report(rr, z)
    json.dump(out, open(f'{ROOT}/core/council/2026-12-20-port-v2/bt/seat1_base.json', 'w'), ensure_ascii=False, indent=1, default=float)
    for k, v in out.items(): print(k, json.dumps(v, ensure_ascii=False, default=float))
