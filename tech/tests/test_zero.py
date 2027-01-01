"""못 찾은 값을 0이나 「없음」으로 적지 않는지. 1/1에 배당을 주는 121곳이 「배당 없음」으로 나온 일을 막는다"""
import datetime as dt, json, os, sys
HUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
sys.path.insert(0, os.path.join(HUB, 'tech'))
import screen
J = lambda *p: json.load(open(os.path.join(HUB, *p), encoding='utf-8'))
o = screen.money({'end': '2026-09-30', 'rev': 10.0}, 10.0, 100.0, {}, None)
assert not [k for k, v in o.items() if v == 0], ('빈 재무에서 0이 나옴', o)
assert screen.payout({}, {}, 10, None, None) is None and screen.payout({}, {'div_yield': 2}, 10, 10, None) == .2 and screen.payout({'nodiv': 1}, {}, 10, None, None) == 0
d, P = J('tech', 'data', 'screen.json'), J('core', 'data', 'companies', 'us_profile.json')
R, y = [dict(zip(d['cols'], x)) for x in d['rows']], P['cols'].index('div_yield')
p = {x[0]: x[y] for x in P['rows']}
bad = [r['t'] for r in R if r['dy'] is not None and r['t'] in p and (r['dy'] == 0) != (not p[r['t']])]
assert len(bad) <= 5, ('배당이 있고 없음이 회사 표와 다름', bad)
old = [r['t'] for r in R if r['end'] and (dt.date.fromisoformat(d['asof']) - dt.date.fromisoformat(r['end'])).days > 155]
assert not old, ('묵은 재무', old)
# 새로 든 곳: 어제 안 걸렸다가 오늘 걸린 곳만. 자료가 채워져 든 곳은 빼고, 같은 날 다시 돌려도 같다
A = lambda pe: [{'t': 'A', 'sq': 20, 'pe': pe}]
d1, n0 = screen.fresh(A(30), '2026-01-01', {})
d2, n1 = screen.fresh(A(10), '2026-01-02', {'day': d1})
d3, n2 = screen.fresh(A(10), '2026-01-02', {'day': d2})
d4, n3 = screen.fresh(A(10), '2026-01-03', {'day': d3})
_, n4 = screen.fresh(A(10), '2026-01-02', {'day': screen.fresh(A(None), '2026-01-01', {})[0]})
assert n0 is None and n1['by']['growcheap'] == n2['by']['growcheap'] == ['A'] and 'growcheap' not in n3['by'] and 'growcheap' not in n4['by'] and 'was' not in d4['was']
print('통과', len(R), '곳')
