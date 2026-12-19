# 실수표에서 나온 '진입 전 20일 +20%↑' 조각 확인 — 구간·테마 대비·트리거 종류별 (12/19 B). 결과 trig_mom.json
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flow_lib import P, DATES  # noqa
from trig_lib import summarize  # noqa
B = os.path.dirname(os.path.abspath(__file__))
ev = json.load(open(os.path.join(B, 'trig_events.json')))
for r in ev:
    a = P[r['t']]; i = r['i']
    r['m20'] = float(a[i] / a[i - 20] - 1)
out = {'about': '트리거가 닿은 날 기준 지난 20일 오름폭으로 나눔. 10·20일 시장(SPY)·테마 대비 평균%p와 날짜 묶음 90% 구간'}
for nm, f in (('20일 +20%↑', lambda r: r['m20'] > .2), ('20일 +10~20%', lambda r: .1 < r['m20'] <= .2), ('20일 0~10%', lambda r: 0 <= r['m20'] <= .1), ('20일 마이너스', lambda r: r['m20'] < 0)):
    o = {}
    for pn, lo, hi in (('2021~24', '2021-01-01', '2025-01-01'), ('2025~26', '2025-01-01', '2100'), ('최근 1년', '2025-12-17', '2100'), ('최근 3개월', '2026-09-17', '2100')):
        c = [r for r in ev if lo <= r['d'] < hi and f(r)]
        o[pn] = {'시장 10일': summarize(c, 'xs', 10), '테마 10일': summarize(c, 'xt', 10), '시장 20일': summarize(c, 'xs', 20)}
    for side, ks in (('돌파형', ('돌파20', '돌파50')), ('받기형', ('스윙저점', 'ATR1', 'ATR1.5', 'ATR2', '50일선', '200일선'))):
        c = [r for r in ev if r['d'] >= '2025-01-01' and f(r) and r['k'] in ks]
        c0 = [r for r in ev if '2021-01-01' <= r['d'] < '2025-01-01' and f(r) and r['k'] in ks]
        o[side] = {'2021~24 시장 10일': summarize(c0, 'xs', 10), '2025~26 시장 10일': summarize(c, 'xs', 10)}
    out[nm] = o
json.dump(out, open(os.path.join(B, 'trig_mom.json'), 'w'), ensure_ascii=False, indent=1)
for nm, o in out.items():
    if nm == 'about': continue
    print(nm)
    for k, v in o.items():
        print('  ', k, {kk: (vv.get('n'), vv.get('mean%'), vv.get('lo%'), vv.get('hi%')) for kk, vv in v.items()})
