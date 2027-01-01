#!/usr/bin/env python3
"""risk_share.py 시험. python3 core/wealth/test_risk_share.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk_share as K  # noqa: E402


def px(rs):
    out, v = {}, 100.0
    for i, r in enumerate([0, *rs]):
        v *= 1 + r
        out[f'd{i:04d}'] = {'a': v}
    return out


n = 300
a = [.01 if i % 2 else -.01 for i in range(n)]
b = [.01 if i // 2 % 2 else -.01 for i in range(n)]      # a와 따로 움직임
B = {'A': px(a), 'B': px(b), 'A3': px([3 * x for x in a]), 'NOT': px([-x for x in a]), 'NEW': px(a[:30]), 'FLAT': px([0] * n)}
B['NEW'] = {k: v for k, v in zip(sorted(B['A'])[-31:], B['NEW'].values())}
B['OLD'] = {k: v for k, v in B['A'].items() if k < 'd0290'}
R = lambda w: {x['t']: x['risk'] for x in K.share(B, w)['rows']}      # noqa: E731

assert R({'A': 50, 'B': 50}) == {'A': 50.0, 'B': 50.0}, '똑같이 흔들리고 따로 움직이면 몫도 반반'
assert R({'A': 1, 'B': 1}) == R({'A': 50, 'B': 50}), '비중의 합은 상관없음'
r = R({'A3': 50, 'B': 50})
assert abs(r['A3'] - 90) < .5 and abs(sum(r.values()) - 100) < .2, '세 배 흔들리면 아홉 배의 몫'
assert R({'A': 80, 'NOT': 20})['NOT'] < 0, '거꾸로 움직이는 종목은 흔들림을 줄임'
s = K.share(B, {'A': 40, 'A3': 40, 'NEW': 10, 'OLD': 10})
assert s['short'] == ['NEW', 'OLD'] and s['days'] == 252 and s['closest'] == {'pair': ['A', 'A3'], 'corr': 1.0}, '새 종목과 시세가 끊긴 종목은 빼고 알림'
assert 'rows' not in K.share(B, {'A': 30, 'B': 30, 'NEW': 40}), '잰 비중이 모자라면 셈하지 않음'
assert 'rows' not in K.share(B, {'FLAT': 1, 'A': 0}) and 'rows' not in K.share({}, {'A': 1}) and 'rows' not in K.share(B, {})
assert R({'FLAT': 50, 'A': 50}) == {'A': 100.0, 'FLAT': 0.0}
o = K.of(B, [{'t': 'A', 'part': 60, 'rec': 50}, {'t': 'B', 'part': 40, 'rec': 30}, {'t': '현금', 'part': None, 'rec': 20, 'now': 5}])
assert {x['t']: x['weight'] for x in o['now']['rows']} == {'A': 60.0, 'B': 40.0} and {x['t']: x['weight'] for x in o['rec']['rows']} == {'A': 62.5, 'B': 37.5}, '현금은 뺌'
print('risk_share 시험 통과')
