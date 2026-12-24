#!/usr/bin/env python3
"""네 방법의 성적 셈을 손으로 푼 값과 맞춘다. python3 tests/test_track.py"""
import json, os, sys, tempfile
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
L = J['line']; assert near(L['2027-01-04'][1], (120 / 110 + .8) / 2) and near(L['2027-01-05'][2], .6) and near(L['2027-01-05'][3], .6)
assert near(L['2027-02-01'][3], .4 * 1.5)   # 1월 몫을 2월 1일 시가(20)에 팔아 같은 목록을 다시 사고 종가 30
day0 = track.line([('2027-01-01', dict(A=row('buy', 'wait')))], track.Px(Bx, {}))[0]; assert day0['2027-02-01'][3] == 1   # 추천이 없으면 현금
s = track.Px(Bx, dict(O=dict(d='2027-01-05', cash=4, last=10))); assert near(s.close('O', '2027-02-01'), 4)
print('네 방법의 셈: 모두 맞음')
