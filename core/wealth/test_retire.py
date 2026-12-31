#!/usr/bin/env python3
"""retire.py 시험 — python3 core/wealth/test_retire.py (숫자는 모두 시험용)"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retire as R  # noqa: E402

near = lambda a, b, e=1e-6: abs(a - b) <= e * max(1, abs(b))   # noqa: E731
P = {'base': '2030-01', 'retire': '2040-01', 'need': 100, 'infl': 0, 'pensions': [], 'div': 5, 'tax': 0, 'adds': [], 'target': 10, 'accounts': ['x', 'y']}
g = R.goal(P)
assert near(g['all'], 100 * 12 / .05) and g['bridge'] == 0, '연금이 없으면 다달의 돈 × 12 ÷ 배당률'
assert near(R.goal({**P, 'tax': 20, 'cut': 10})['all'], 24000 / .8 / .9), '세금만큼 더'
q = {**P, 'infl': 2, 'pensions': [{'from': '2045-01', 'then': 50}]}
assert near(R.real_pension(q, R.ym('2045-01')), 50 / 1.02 ** 15) and R.real_pension(q, R.ym('2044-12')) == 0 and near(R.real_pension(q, R.ym('2060-01')), 50 / 1.02 ** 15), '받는 그때의 금액을 지금 가치로 되돌리고, 뒤로는 물가를 따라감'
g, pen = R.goal(q), 50 / 1.02 ** 15
assert near(g['bridge'], pen * 60) and near(g['keep'], (100 - pen) * 12 / .05), '연금 전 다섯 해의 몫은 따로'
assert R.goal({**q, 'pensions': [{'from': '2045-01', 'then': 500}]})['keep'] == 0, '연금만으로 넉넉하면 원금은 0'
z = {**P, 'tax': 20, 'div': 4, 'retire': '2030-01', 'spend_real': 0, 'pensions': [{'from': '2031-01', 'then': 100}]}
assert R.goal(z, '2031-01')['bridge'] == 1200 == R.goal(z, '2031-01')['spend'] and near(R.goal({**z, 'out_tax': 20})['bridge'], 1500), '배당 세금은 원금에 붙지 않음'
assert 'reason' in R.view({**z, 'pensions': [{'from': '2030-01', 'then': 150}]}, 10, '2029-01') and near(R.rate_for(P, 100, 10, R.ym('2031-01'), R.ym('2030-01')), -90, 1e-4)
s, a = R.ym('2030-01'), R.ym('2040-01')
assert near(R.final(P, 100, 7, a, s), 100 * 1.07 ** 10), '해마다 7%면 10년 뒤 1.967배'
assert near(R.rate_for(P, 100, 200, a, s), (2 ** .1 - 1) * 100, 1e-5), '두 배가 되려면 7.18%'
assert near(R.final({**P, 'adds': [{'from': '2035-01', 'to': '2040-01', 'per_year': 12}]}, 0, 0, a, s), 60) and R.rate_for(P, 1, 1e9, a, s) is None and R.rate_for(P, 1, 1, s, s) is None
v = R.view({**P, 'medians': [10], 'sd': 20, 'by': ['2035-01']}, 12000, '2030-01')
assert v['done_pct'] == 50 and v['left_today'] == 12000 and v['need_rate'] == 7.2 and v['by']['2035-01'] == 14.9 and v['segments'] == [{'from': '2040-01', 'to': None, 'need': 100, 'pension': 0, 'own': 100}] and 50 < v['chance']['10'] < 100, v
assert R.kid({'at': '2040-01', 'goal': 200, 'gift': {'at': '2035-01', 'man': 50}}, 100, '2030-01') == {'pool': 100, 'goal': 200, 'at': '2040-01', 'done_pct': 50, 'left': 100, 'need_rate': 7.2, 'with_gift': 3.5}
assert near(R.monthly(q, R.goal(q)['all']), 100) and v['need_rate_no_add'] == 7.2 and R.view({**P, 'rates': [0]}, 12000, '2030-01')['rates'] == [{'rate': 0, 'then': 12000, 'today': 12000, 'monthly': 50, 'pct': 50}]
G = {'plan': P, 'kids_plan': {'k': {'at': '2040-01', 'goal': 200}}}
o = R.all_of(G, {'x': 6000, 'y': 6000, 'k': None}, '2030-01')
assert o['retire']['done_pct'] == 50 and 'reason' in o['kids']['k'] and R.all_of(G, {'x': 6000, 'y': None}, '2030-01')['retire']['gone'] == ['y'], '한 계좌라도 모르면 셈하지 않음'
print('은퇴 셈 시험 통과')
