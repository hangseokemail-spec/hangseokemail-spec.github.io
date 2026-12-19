# 목표(5년 CAGR ≥12%·낙폭 −20% 상한)까지 무엇을 얼마나 양보해야 하나: 출구 판(현금·BIL·a4) 과 그냥 들기를 k:1−k로 섞은 선.
import json
exec(open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-19-speed/bt/dial50_extra.py').read().split("O = {")[0])
O = {}
for x in (.3, .4, .5):
    bh = x * R['SMH'] + (1 - x) * R['QQQ']
    for s in ('d2 초단기 BIL', 'a4 방어주+자기출구, SPY 아래면 SHY'):
        r, to, _ = book(x, s)
        for k in np.arange(0, 1.01, .1):
            rr = k * bh + (1 - k) * r; q = rep(rr, to * (1 - k))
            O[f'다이얼{int(x*100)}|{s}|그냥들기 {int(round(k*100))}%'] = {p: (v['CAGR'], v['MDD']) for p, v in q.items()}
json.dump(O, open('core/council/2026-12-19-speed/bt/dial50_frontier.json', 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
for k, v in O.items(): print(k, v['5년'], v['고르기21~24'], v['검증25~26'], v['2007~26'])
