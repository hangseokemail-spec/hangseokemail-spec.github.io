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
print('통과', len(R), '곳')
