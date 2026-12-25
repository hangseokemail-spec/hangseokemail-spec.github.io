"""2번 과제 뒷부분: 하루 −60% 아래·+150% 위로 튄 종목·날이 거래 손익에 얼마나 들어갔나.
  BT_DATA=<폴더> python3 jumps.py"""
import json
from common import *
import sim_plain as sp


def main():
    L = Land(DATA + '/land_B'); Q = plain(L); C = L.C; O = L.O; N, T = C.shape
    prev = np.full_like(C, np.nan); nxt = np.full_like(C, np.nan)          # 앞뒤로 값이 있는 날의 종가
    for s in range(N):
        i = np.where(np.isfinite(C[s]))[0]; prev[s, i[1:]] = C[s, i[:-1]]; nxt[s, i[:-1]] = C[s, i[1:]]
    with np.errstate(all='ignore'):
        r = C / prev - 1; bad = (r < -.6) | (r > 1.5); og = O / prev - 1; bo = (og < -.6) | (og > 1.5)
        back = bad & (np.abs(nxt / prev - 1) < .3)                          # 다음 날 제자리로 돌아온 것 = 자료 오류 의심
    out = dict(all_days=int(bad.sum()), stocks=int(bad.any(1).sum()), in_universe=int((bad & L.U).sum()), bounced=int(back.sum()), open_jump=int(bo.sum()))
    z = np.load(DATA + '/B.npz'); keep = np.load(DATA + '/land_B/m.npz')['keep']; tick = z['tick'][keep]
    for k, g in RULES.items():
        log = []; eq, tr = sp.simulate(Q, g, log=log); tot = sum(np.log1p(x[3]) for x in tr); ev = {}
        gain = sum(x[3] * x[4] for x in tr); hits = []; day = {}
        for t, s, ent, sh, px in log:
            p = px if t == ent else float(prev[s, t])                       # 산 날은 산 값부터
            if np.isfinite(C[s, t]) and bad[s, t]:
                v = float(sh * (C[s, t] - p)); hits.append(dict(day=str(L.d[t]), tick=str(tick[s]), ret=round(float(r[s, t]), 3), pct_of_equity=round(v / float(eq[t - 1]) * 100, 2), bounced=bool(back[s, t]))); ev[(ent, s)] = ev.get((ent, s), 0) + v
        # 튄 날 시가에 판 것까지 함께: 거래의 산 날·판 날 사이에 튄 날이 하나라도 있는 거래
        touched = [x for x in tr if bad[x[2], x[0]:x[1] + 1].any() or bo[x[2], x[0]:x[1] + 1].any()]
        out[k] = dict(trades=len(tr), touched=len(touched), touched_pnl=round(sum(x[3] * x[4] for x in touched), 4), total_pnl=round(gain, 4),
                      open_fill=sum(int(bo[x[2], x[0]]) + int(bo[x[2], x[1]]) for x in tr),
                      touched_list=[(str(L.d[x[0]]), str(L.d[x[1]]), str(tick[x[2]]), round(float(x[3]), 3)) for x in touched], hits=hits)
        # 튄 종목을 아예 빼고 다시
        m = ~(bad | bo).any(1); e2, t2 = sp.simulate(Q, g, mask=m); out[k].update(end=round(float(eq[-1]), 3), end_without=round(float(e2[-1]), 3), n_without=len(t2))
        top = sorted(tr, key=lambda x: -x[3] * x[4])[:10]; out[k]['top10_share'] = round(sum(x[3] * x[4] for x in top) / gain, 3)
    json.dump(out, open(os.path.join(HERE, 'jumps.json'), 'w'), ensure_ascii=False, indent=1)
    for k, v in out.items(): print(k, v)


main()
