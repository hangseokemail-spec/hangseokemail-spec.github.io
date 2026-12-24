#!/usr/bin/env python3
"""네 방법의 성적 셈을 손으로 푼 값과 맞춘다. python3 tests/test_track.py"""
import datetime as dt, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine')); import track
P, C = ['pass'] * 3, ['pass', 'check', 'pass']; near = lambda a, b: abs(a - b) < 1e-4
row = lambda p, e, a=None, me=C, as_=C: dict(p=p, entry=e, rd=dict(a=a, me=me, as_=as_) if a in ('split', 'solid', 'check', 'old') else dict(a='none'))
bar = lambda d, o, c, adj=None: dict(date=d, open=o, close=c, adjclose=adj if adj is not None else c)
day1 = dict(A=row('buy', 'wait', 'split', P, C), B=row('buy', 'wait'), C=row('avoid', 'avoid', 'solid', P, P), O=row('buy', 'wait', 'old', P, P))
day2 = day1 | dict(B=row('buy', 'buy', 'solid', P, P))
assert track.picks(day1) == dict(old=['A', 'B', 'O'], me=['A'], as_=[], both=[])   # 비싼 C와 옛 콜로 읽은 O는 AI 몫에 들지 않는다
assert track.counts(day1) == dict(old=3, me=1, as_=0, both=0, read=1)
Bx = dict(A=[bar('2026-12-24', 100, 110, 55), bar('2027-01-04', 110, 120, 60), bar('2027-01-05', 120, 132, 66), bar('2027-02-01', 132, 132, 66)],   # 조정 비율 0.5(뒤에 배당이나 분할)
          B=[bar('2026-12-24', 50, 50), bar('2027-01-04', 50, 40), bar('2027-01-05', 40, 30), bar('2027-02-01', 20, 30)],
          O=[bar('2026-12-24', 10, 10), bar('2027-01-04', 10, 10), bar('2027-01-05', 10, 10), bar('2027-02-01', 10, 10)])
with tempfile.TemporaryDirectory() as d:
    for n, v in (('2026-12-23', day2), ('2026-12-24', day1), ('2026-12-28', day2)): json.dump(dict(v=v), open(f'{d}/{n}.json', 'w'))
    o = d + '/../track_test.json'; J = track.update(d, o, Bx); os.remove(o)
assert '2026-12-23' not in J['days'] and J['first']['both'] == dict(B='2026-12-28')
h = J['held']; assert near(h['old']['A']['r'], .32) and near(h['old']['B']['r'], -.4) and h['both']['B'] == dict(d='2027-01-04', r=-.4)   # 12/28에 고르면 다음에 열린 1/4 시가에 산다
assert near(J['missed'], (.32 - .4 + 0) / 3 + .4) and J['sum']['both']['big'] == 1
# 계좌: 한 회사에 5%, 사고판 금액의 0.1%를 비용으로 뺀다. 이자가 없을 때
L = J['line']; X = J['acct']; f = 1 / 1.00005   # 5%를 사면 비용은 남은 돈의 0.005%
assert near(L['gross']['2027-01-04'][3], .95 + .05 * .8) and near(L['gross']['2027-01-05'][3], .95 + .05 * .6)
assert abs(L['net']['2027-01-04'][3] - f * (.95 + .05 * .8)) < 2e-5 and L['net'] == L['zero']
v = f * (.95 + .05 * .4); net = v - abs(.05 * v - f * .02) * .001; assert abs(L['net']['2027-02-01'][3] - net * (.95 + .05 * 1.5)) < 3e-5   # 2월 1일 시가 20에 5%로 다시 맞추고 종가 30
assert near(L['gross']['2027-01-04'][0], .85 + .05 * (120 / 110 + .8 + 1)) and X['trades']['both'] == 2
m = X['month'][0]; assert m['end'] == '2027-02-01' and m['w']['as_'] == dict(n=1, stock=.05, pick=-.03, same=round(.05 * (.2 - .6 + 0) / 3, 5)) and m['of'] == 3 and m['read'] == 2
assert X['month'][1]['end'] is None and near(X['month'][1]['w']['both']['pick'], .05 * .5)
b = track.brief(J)['acct']; assert b['at'] == '2027-02-01' and near(b['vs']['both']['pick'], (1 - .03 if X['month'][0]['w']['both'].get('pick') == -.03 else 1) * 1.025 - 1) and b['vs']['both']['one'] and b['zero'] == b['net']
# 이자: 추천이 없으면 현금은 지수만큼만 는다. 그날까지 발표된 지수만 쓴다
W0 = [('2027-01-01', dict(A=row('buy', 'wait')))]; q, x = track.line(W0, track.Px(Bx, {}), {'2026-12-31': 1.0, '2027-01-04': 1.01, '2027-01-29': 1.0201, '2027-02-02': 2.0})
assert q['net']['2027-01-05'][3] == 1 and near(q['net']['2027-02-01'][3], 1.01) and q['zero']['2027-02-01'][3] == 1 and x['month'][0]['w']['both'] == dict(n=0) and x['sofr'] == '2027-01-29'
# 20곳이 넘으면 전액을 나눠 넣고, 돈이 모자라 빚을 내지 않는다
n = 25; Bn = {f'T{i}': [bar('2027-01-04', 100, 100 + i), bar('2027-02-01', 100 + i, 100 + i)] for i in range(n)}; best = {f'T{i}' for i in range(20, 25)}
Rn = [('2027-01-04', {t: row('buy', 'buy' if t in best else 'wait', 'solid', P, P) for t in Bn})]; q, x = track.line(Rn, track.Px(Bn, {}))
assert near(q['gross']['2027-01-04'][0], 1.12) and abs(q['net']['2027-01-04'][0] - 1.12 / 1.001) < 2e-5
assert x['month'][0]['w']['both']['rank'] == 1 and x == track.line(Rn, track.Px(Bn, {}))[1] and 'rank' not in x['month'][0]['w']['me']   # 가장 많이 오른 5곳이면 맨 위. 같은 씨앗이면 늘 같은 답
assert track.lucky(['T12'] * 1, list(Bn), {t: int(t[1:]) for t in Bn}, 'x') - .5 < .02
# 목록은 미국 동부 오전 9시에 잠근다. 그 뒤의 답은 다음 날 것
U = lambda *a: track.day(dt.datetime(*a, tzinfo=dt.timezone.utc)); assert U(2027, 1, 4, 13, 59) == '2027-01-04' and U(2027, 1, 4, 14, 0) == '2027-01-05' and U(2027, 1, 4, 15, 30) == '2027-01-05' and U(2027, 7, 1, 13, 0) == '2027-07-02'
C = J['cand']; assert C['A'] == dict(since='2026-12-24', read='2026-12-24', call=None, a='split') and C['B']['read'] == '2026-12-28' and C['O'] == dict(since='2026-12-24')
assert track.wait([('1', day1), ('2', {'O': row('wait', 'wait')})])['O'] == dict(since='1', left='2')
s = track.Px(Bx, dict(O=dict(d='2027-01-05', cash=4, last=10))); assert near(s.close('O', '2027-02-01'), 4)
print('네 방법의 셈: 모두 맞음')
