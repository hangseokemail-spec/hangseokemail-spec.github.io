"""엇갈림 고르기, 이번 주 한 곳, 채점을 작은 자료로 확인한다."""
import datetime as dt
import gap as G

e = lambda a, b, n=10: {'eps_trend': {'+1y': {'90daysAgo': a, 'current': b}}, 'earnings_estimate': {'+1y': {'numberOfAnalysts': n}}}
assert round(G.read(e(10, 12))[2]) == 20 and G.read(e(.1, .4)) is None and G.read(e(-1, 2)) is None and G.read(e(10, 12, 3)) is None
row = lambda t, s=20, **k: {'t': t, 'n': t, 'side': 'up', 'eps0': 1, 'eps1': 1.2, 'eps': s, 'rel': -20, 'next': None, 'left': None, 'radar': True, **k}
G.top100 = lambda: {'A', 'B'}
log, mon = {}, dt.date(2027, 1, 4)
assert G.weekly([row('A'), row('B', 40), row('C', 90)], log, mon, {})['t'] == 'B'                       # TOP100에 없는 C는 뒤로
assert G.weekly([row('A')], log, mon + dt.timedelta(days=3), {})['t'] == 'B'                            # 주 안에서는 그대로
assert G.weekly([row('A'), row('B', 40)], log, mon + dt.timedelta(days=7), {})['t'] == 'A'              # 두 달 안에 다시 뽑지 않음
assert G.ask(row('마벨')).startswith('마벨은') and G.ask({'n': '엔비디아'}).startswith('엔비디아는')
assert G.about(['2025-12-02', '2026-03-05', '2026-05-28', '2026-08-27', '2026-12-01'], dt.date(2026, 12, 31)) == 3
log = {}
for i in range(61):
    s = G.score([row('A')] if i == 0 else [], log, f'd{i:03}', {'A': 100 + i, 'SPY': 100})
    assert s['up']['n'] == (i == 60)
assert s['up']['beat'] == 1 and s['up']['avg'] == 60 and not s['up']['show']
print('통과')
