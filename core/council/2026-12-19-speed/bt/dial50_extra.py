# dial50_bt.py 덧붙임: ① 그냥 들기 ② 방어주에도 자기 출구(걸리면 SHY) ③ 시장 건강할 때만 방어주(SPY<200선이면 SHY) ④ 다이얼 60·70·100 ⑤ 위기 식 켜진 때(2008·2020·2022) ⑥ 목표 12%/−20%까지 모자란 몫
import os, json
exec(open('/home/user/hangseokemail-spec.github.io/core/council/2026-12-19-speed/bt/dial50_bt.py').read().split("OUT = {")[0])
WD = trig(DEFI)
SUB['a2 방어주+자기 출구(걸리면 SHY)'] = np.where(np.r_[0, 0, WD[:-2]] == 1, DEF, R['SHY'])
hl = np.r_[False, False, below[:-2]]
SUB['a3 SPY 200선 위면 방어주, 아래면 SHY'] = np.where(hl, R['SHY'], DEF)
SUB['a4 방어주+자기출구, SPY 아래면 SHY'] = np.where(hl | (np.r_[0, 0, WD[:-2]] == 0), R['SHY'], DEF)
O = {'그냥 들기': {}, '덧붙임': {}, '위기 식 켜진 날수': {}}
for x in (.3, .4, .5, .6, .7, 1.0):
    O['그냥 들기'][f'다이얼{int(x*100)}'] = rep(x * R['SMH'] + (1 - x) * R['QQQ'], None)
    for s in ('현금(0)', 'd2 초단기 BIL', 'a 방어주(XLP·XLU·XLV)', 'a2 방어주+자기 출구(걸리면 SHY)', 'a3 SPY 200선 위면 방어주, 아래면 SHY', 'a4 방어주+자기출구, SPY 아래면 SHY'):
        r, to, W = book(x, s); O['덧붙임'][f'다이얼{int(x*100)}|{s}'] = rep(r, to)
for bn, bm in BEAR.items():
    for cn, cm in crisis(bm).items():
        O['위기 식 켜진 날수'][f'{bn}|{cn}'] = {nm: int(cm[a:z].sum()) for nm, a, z in (('2008', D('2007-06-01'), D('2009-12-31')), ('2020', D('2020-01-02'), D('2020-12-31')), ('2022', D('2022-01-03'), D('2022-12-30')), ('2025~26', D('2025-01-01'), N))}
json.dump(O, open('core/council/2026-12-19-speed/bt/dial50_extra.json', 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
for k, v in O['그냥 들기'].items(): print('그냥', k, {p: (q['CAGR'], q['MDD']) for p, q in v.items()})
for k, v in O['덧붙임'].items(): print(k, {p: (q['CAGR'], q['MDD'], q['바꿈']) for p, q in v.items()})
for k, v in O['위기 식 켜진 날수'].items(): print(k, v)
