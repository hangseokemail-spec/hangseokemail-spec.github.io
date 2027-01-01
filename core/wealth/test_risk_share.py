#!/usr/bin/env python3
"""risk_share.py 시험. python3 core/wealth/test_risk_share.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import risk_share as K  # noqa: E402

n, END = 300, 'd0300'


def px(rs):
    out, v = {}, 100.0
    for i, r in enumerate([0, *rs]):
        v *= 1 + r
        out[f'd{i:04d}'] = {'a': v}
    return out


def nxt(t, d):
    return f'd{int(d[1:]) + 1:04d}'


def go(w, bars=None, end=END):
    b = bars or B
    return K.share(*K.returns(K.prices(b, w, lambda t: end), nxt), w)


def risk(w, **k):
    return {x['t']: x['risk'] for x in go(w, **k)['rows']}


a = [.01 if i % 2 else -.01 for i in range(n)]
b = [.01 if i // 2 % 2 else -.01 for i in range(n)]      # a와 따로 움직임
B = {'A': px(a), 'B': px(b), 'A3': px([3 * x for x in a]), 'NOT': px([-x for x in a]), 'FLAT': px([0] * n)}
B['NEW'] = {k: v for k, v in B['A'].items() if k > 'd0270'}
B['OLD'] = {k: v for k, v in B['A'].items() if k < END}

assert risk({'A': 50, 'B': 50}) == {'A': 50.0, 'B': 50.0} == risk({'A': 1, 'B': 1}), '똑같이 흔들리고 따로 움직이면 몫도 반반, 비중의 합은 상관없음'
r = risk({'A3': 50, 'B': 50})
assert abs(r['A3'] - 90) < .5 and abs(sum(r.values()) - 100) < .2, '세 배 흔들리면 아홉 배의 몫'
assert risk({'A': 80, 'NOT': 20})['NOT'] < 0, '거꾸로 움직이는 종목은 흔들림을 줄임'
assert risk({'FLAT': 50, 'A': 50}) == {'A': 100.0, 'FLAT': 0.0}

s = go({'A': 40, 'A3': 40, 'NEW': 10, 'OLD': 10})
assert [x['t'] for x in s['short']] == ['NEW', 'OLD'] and s['short'][0]['real'] == 10 and s['measured'] == 80, '새 종목과 마지막 날이 빠진 종목은 빼고, 빠진 비중을 알림'
assert s['days'] == 252 and s['to'] == END and s['closest'] == {'pair': ['A', 'A3'], 'corr': 1.0} and {x['t']: (x['real'], x['weight']) for x in s['rows']} == {'A': (40, 50.0), 'A3': (40, 50.0)}
assert 'rows' not in go({'A': 30, 'B': 30, 'NEW': 40}), '잰 비중이 모자라면 셈하지 않음'

ahead = {**B, 'A': {**B['A'], 'd0301': {'a': 1.0}}}
assert risk({'A': 10, 'B': 90}, bars=ahead) == risk({'A': 10, 'B': 90}), '한 종목만 하루 먼저 들어와도 그대로'
assert 'rows' not in go({'A': 50, 'B': 50}, end='d0330'), '모두 한 달 묵었으면 셈하지 않음'
for bad in (float('nan'), -100.0, 0, None, True, 'x', float('inf')):
    assert [x['t'] for x in go({'A': 10, 'B': 50, 'A3': 40}, bars={**B, 'A': {**B['A'], 'd0200': {'a': bad}}})['short']] == ['A'], f'이상한 값({bad})이 섞인 종목은 뺌'
assert 'rows' not in go({'A': 60, 'B': 60, 'A3': -20}) and 'rows' not in go({}) and 'rows' not in go({'A': 1})
one = {'X': px([0] * 59 + [.1] + [0]), 'Y': px([0] * 59 + [-.1] + [0])}
assert 'rows' not in go({'X': 50, 'Y': 50}, bars=one, end='d0061') and 'rows' not in go({'FLAT': 1, 'NEW2': 0.1}), '서로 지워 0이 되면 셈하지 않음'
hole = {**B, 'B': {k: v for k, v in B['B'].items() if k != 'd0200'}}
assert K.returns(K.prices(hole, {'A', 'B'}, lambda t: END), nxt)[1].count(('d0199', 'd0201')) == 0 and go({'A': 1, 'B': 1}, bars=hole)['days'] == 252, '빠진 날을 건너뛴 수익률은 버림'
both = {t: {k: v for k, v in B[t].items() if k <= 'd0061' and k != 'd0030'} for t in ('A', 'B')}
assert 'rows' not in go({'A': 50, 'B': 50}, bars=both, end='d0061'), '모두 같은 날이 빠져도 이틀치를 하루로 세지 않음(59개뿐이라 셈하지 않음)'
assert go({'A': 50, 'NOT': 20})['closest'] is None, '거꾸로 움직이는 둘뿐이면 함께 움직인 둘은 없음'

o = K.of(B, [{'t': 'A', 'part': 60, 'rec': 50}, {'t': 'B', 'part': 20, 'rec': 30}, {'t': 'B', 'part': 20}, {'t': '현금', 'part': None, 'rec': 20, 'now': 5}], lambda t: END, nxt, '현금')
assert {x['t']: x['weight'] for x in o['now']['rows']} == {'A': 60.0, 'B': 40.0}, '같은 종목 두 줄은 더함'
assert {x['t']: (x['real'], x['weight']) for x in o['rec']['rows']} == {'A': (50, 62.5), 'B': (30, 37.5)} and o['rec']['from'] == o['now']['from'], '현금은 뺌, 두 쪽은 같은 날들'
print('risk_share 시험 통과')
