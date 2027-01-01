"""일봉 지표, 종가 대조, 화면 자료를 오프라인에서 확인한다."""
import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import engine as E

assert E.sma([1, 2, 3, 4], 2) == [None, 1.5, 2.5, 3.5]

# 보조지표. RSI는 스톡차트 해설서가 싣는 QQQQ 예제의 값과 맞는지 본다
Q = [44.3389, 44.0902, 44.1497, 43.6124, 44.3278, 44.8264, 45.0955, 45.4245, 45.8433, 46.0826, 45.8931, 46.0328, 45.6140, 46.2820, 46.2820, 46.0028,
     46.0328, 46.4116, 46.2222, 45.6439, 46.2122, 46.2521, 45.7137, 46.4515, 45.7835, 45.3548, 44.0288, 44.1783, 44.2181, 44.5672, 43.4205, 42.6628, 43.1314]
W = [70.53, 66.32, 66.55, 69.41, 66.36, 57.97, 62.93, 63.26, 56.06, 62.38, 54.71, 50.42, 39.99, 41.46, 41.87, 45.46, 37.30, 33.08, 37.77]
R = E.rsi(Q)
assert R[13] is None and all(abs(a - b) < .06 for a, b in zip(R[14:], W)), R[14:]
# 하루 1씩 오르는 주가: 평균은 (n-1)/2만큼 늦으므로 MACD는 정확히 (26-12)/2=7, 하루 폭은 늘 2
L = [100.0 + i for i in range(80)]
m, g = E.macd(L)
assert m[24] is None and abs(m[25] - 7) < 1e-9 and abs(m[-1] - 7) < 1e-9 and g[32] is None and abs(g[33] - 7) < 1e-9
assert abs(E.atr([x + 1 for x in L], [x - 1 for x in L], L)[-1] - 2) < 1e-9
# 1부터 20까지의 평균은 10.5, 표준편차는 5.7663
assert abs(E.bands([float(i) for i in range(1, 21)])[-1] - (10.5 + 2 * 5.766281)) < 1e-5

# Tulip Indicators, 2005년 11월 1일부터 21일. 공개 표의 5일 예제.
# https://tulipindicators.org/mfi 에 있는 고가, 저가, 종가와 거래량.
h = [82.15,81.89,83.03,83.30,83.85,83.90,83.33,84.30,84.84,85,85.90,86.58,86.98,88,87.87]
l = [81.29,80.64,81.31,82.65,83.07,83.11,82.49,82.30,84.15,84.11,84.03,85.39,85.76,87.17,87.01]
c = [81.59,81.06,82.87,83,83.61,83.15,82.84,83.99,84.55,84.36,85.53,86.54,86.89,87.77,87.29]
v = [5653100,6447400,7690900,3831400,4455100,3798000,3936200,4732000,4841300,3915300,6830800,6694100,5293600,7985800,4807900]
k, d, raw = E.stochastic(h, l, c, 5)
a, plus, minus = E.directional(h, l, c, 5)
f = E.flows(h, l, c, v, 5, 5)
r = E.rsi(c, 5)
sr = E.stochastic(r, r, r, 5, 1, 1)[0]
# stochrsi 표의 11월 14일 값은 0~1 눈금이다. 11월 21일 표의 음수는 범위 밖이다.
for actual, expected in [(k[-1], 91.09), (d[-1], 94.36), (raw[-1]-100, -17.88),
                         (sr[9]/100, .66), (a[-1], 67.36), (plus[-1], 42.98), (minus[-1], 5.97),
                         (f['obv'][-1], 29450200), (f['mfi'][-1], 84.65), (f['cci'][-1], 71.93),
                         (E.parabolic(h, l, .2, 2)[-1], 85.76)]:
    assert abs(actual - expected) <= .0051, (actual, expected)
assert all(0 <= x <= 100 for x in sr if x is not None)

# 매일 1달러 오르고 고저 차는 2달러. 79일째까지의 구름은 26일 전 값이다.
b = dict(c=L, l=[p-1 for p in L], h=[p+1 for p in L], v=[100]*80)
i = E.indicators(b)
for key, expected in dict(ichi=175, base=166.5, cloudA=144.75, cloudB=127.5,
                          kc=173.5, kcLow=165.5, dc=180, dcLow=159,
                          trend=173, vwap=169.5, cmf=0).items():
    assert abs(i[key][-1] - expected) < 1e-8, (key, i[key][-1])
assert i['cloudB'][76] is None and i['cloudB'][77] == 125.5
flow = E.flows([12,14], [8,10], [11,12], [100,300], 2, 1)
assert flow['cmf'][-1] == .125 and abs(flow['vwap'][-1] - (31/3 + 36)/4) < 1e-9
flat = E.indicators(dict(c=[10]*100, h=[10]*100, l=[10]*100, v=[0]*100))
assert all(flat[k][-1] is None for k in ('cci','wr','stoch','srsi','vwap','cmf','mfi'))
assert flat['adx'][-1] == 0 and flat['obv'][-1] == 0
assert '걸쳐' in E.say(100,100,99.5,0) and '200일치' in E.say(100,90,None,None)

random.seed(7)
c = [100 + random.random()*20 for _ in range(330)]
b = dict(t=[(E.dt.date(2024,1,1)+E.dt.timedelta(days=j)).isoformat() for j in range(len(c))],
         c=c, o=c, h=[p+1 for p in c], l=[p-1 for p in c], v=[random.randrange(10000) for _ in c])
i = E.indicators(b)
assert E.indicators({k: x[:280] for k, x in b.items()}) == {k: x[:280] for k, x in i.items()}
o = E.one('TEST', '시험', b, b, None)
assert o['action'] == '홀딩' and 'turn' not in o
for part in (o['d'], o['w']):
    for key, packed in part['delta'].items():
        scale, *diff = packed
        assert len(diff) == len(part['t'])
        value = 0
        for day, dx in zip(part['t'], diff):
            actual = i[key][b['t'].index(day)]
            if actual is None:
                assert dx is None
            else:
                value += dx
                assert abs(actual - value/scale) <= .500001/scale
import sp500
assert sp500.members()[0] <= E.roster().keys()

# 종가 대조. 같으면 통과, 하루만 다르면 멈춤, 분할처럼 앞날까지 같은 배율이면 통과, 값이 없으면 모름
D = ['2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28']
P = dict(zip(D, [100.0, 102.0, 101.0, 104.0]))
of = lambda k, last=1: {d: v * k * (last if d == D[-1] else 1) for d, v in P.items()}
assert E.apart(P, of(1.002), D[-1]) == '' and E.apart(P, of(4), D[-1]) == '' and E.apart(P, of(1.01), D[-1]) == ''
assert '104.0달러' in E.apart(P, of(1, 1.004), D[-1]) and E.apart(P, of(1, 2), D[-1])
# 분할 당일: 받은 값은 앞날까지 나눈 값, 알파카는 앞날이 옛 값. 마지막 종가가 같으니 통과
assert E.apart(P, of(4) | {D[-1]: 104.0}, D[-1]) == ''
assert E.apart(P, {D[0]: 100.0}, D[-1]) is None and E.apart(P, {D[-1]: 100.0}, D[-1])

F = {t: {'t': D, 'c': list(P.values())} for t in ('AA', 'BB', 'CC')}
real = E.second
E.second = lambda ts, day: {'AA': of(1), 'BB': of(1, 1.02)}
one = E.compare(F, D[-1], {})
assert one['ok'] == 1 and list(one['hold']) == ['BB'] and one['none'] == ['CC'] and 'fail' not in one
# 예비 회차에서 알파카가 안 되면 멈춰 둔 회사는 그대로, 날이 바뀌면 풀린다
E.second = lambda ts, day: '알파카 응답 403'
two = E.compare(F, D[-1], one)
assert list(two['hold']) == ['BB'] and two['fail'].startswith('대조 못 함') and E.compare(F, D[-1], one | {'asof': D[0]})['hold'] == {}
E.second = lambda ts, day: {'AA': of(1), 'BB': of(1)}
assert E.compare(F, D[-1], two)['hold'] == {}
E.second = real
from unittest.mock import Mock, patch
client = Mock()
client.Client.return_value.has_keys.return_value = False
with patch.dict(sys.modules, {'alpaca': client}):
    assert E.second(['AA'], D[-1]) == '알파카 키가 없음'
    client.Client.return_value.has_keys.return_value = True
    client.to_alp.side_effect = lambda t: t
    client.bars.return_value = (200, {'P': [{'t': D[-1], 'c': 104.0}]})
    assert E.second(['P', 'PSTG'], D[-1]) == {t: {D[-1]: 104.0} for t in ('P', 'PSTG')}
# 실적: 장 마감 뒤 발표는 다음 거래일, 장 전 발표는 그날 움직인다. 지난 발표가 달력에 남아 있어도 다음 발표로 세지 않는다
eb = dict(t=['2026-12-21', '2026-12-22', '2026-12-23', '2026-12-24', '2026-12-28'], o=[10, 10, 9, 12, 12], c=[10, 10, 8, 12, 12])
er = E.earn('X', eb, ({'X': [['2026-12-22', 'a'], ['2026-12-24', 'b']]}, {'X': ['2026-12-29', '2027-02-10']}))
assert er['p'] == [['2026-12-22', '2026-12-23', -10.0, -20.0], ['2026-12-24', '2026-12-24', 50.0, 50.0]] and er['next'] == '2027-02-10', er
er = E.earn('X', eb, ({}, {'X': ['2027-01-04']}))
assert er == {'p': [], 'next': '2027-01-04', 'left': 4}, er      # 1월 1일은 쉰다
assert E.earn('X', eb, ({}, {})) is None

# 지지선과 저항선: 닿은 것만 세고, 앞날을 미리 쓰지 않고, 뚫리면 지운다
import lines as LN
import math, random
import datetime as _d
ld = [(_d.date(2026, 1, 1) + _d.timedelta(days=i)).isoformat() for i in range(200)]
lc = [100 + i * .1 + 6 * math.sin(i / 20 * 2 * math.pi) for i in range(200)]      # 기운 통로를 오르내림
got = LN.lines(ld, [x + .5 for x in lc], [x - .5 for x in lc], lc)
sl = {q[0]: q for q in got if q[1] == 'slope'}
assert set(sl) == {'r', 's'} and all(len(q[5]) >= 3 for q in got), got
assert abs(sl['r'][4] - (106.5 + 19.9)) < 1 and abs(sl['s'][4] - (93.5 + 19.9)) < 1, sl
low = lc + [lc[-1] - 30] * 6                                                     # 아래로 크게 뚫림
assert not [q for q in LN.lines(ld + ['2026-08-%02d' % i for i in range(1, 7)], [x + .5 for x in low], [x - .5 for x in low], low) if q[0] == 's' and q[4] > low[-1] + 5]
random.seed(1); rw = [100.]
for _ in range(199): rw.append(rw[-1] * (1 + random.gauss(0, .02)))
hh, ll = [x * 1.01 for x in rw], [x * .99 for x in rw]
assert all(d <= ld[149 - LN.W] for q in LN.lines(ld[:150], hh[:150], ll[:150], rw[:150]) for d in q[5])   # 닷새가 지나 확인된 점만
# 한 번 뚫린 값은 그 뒤에 세 번 다시 닿아야 선이 된다. 그은 선은 첫 점부터 오늘까지 종가가 뚫은 적이 없다
for seed in range(60):
    random.seed(seed); z = [100.]
    for _ in range(199): z.append(z[-1] * (1 + random.gauss(0, .015)))
    zh, zl = [x * 1.008 for x in z], [x * .992 for x in z]; tl = LN.width(zh, zl, z)
    for k, _s, a0, p0, q0, on in LN.lines(ld, zh, zl, z):
        i0, sg = ld.index(a0), 1 if k == 'r' else -1
        assert all(sg * (z[j] - p0 - (q0 - p0) * (j - i0) / (199 - i0)) <= 2 * tl[j] + .02 for j in range(i0, 200)), (seed, k, _s)
assert LN.lines(ld[:30], hh[:30], ll[:30], rw[:30]) == []

print('통과')
