"""python3 tech/tests/test_engine.py  시세를 받지 않고 지어낸 값으로 자리와 바뀌는 값을 확인한다."""
import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import engine as E

# 세 물음의 여덟 답이 여섯 자리로 빠짐없이 간다
assert [E.state_of(r, a, b) for r in (1, 0) for a in (1, 0) for b in (1, 0)] == [0, 1, 2, 2, 5, 5, 4, 3]
# 선에 걸친 1% 안에서는 앞의 답을 지키고, 넘으면 바뀐다
assert E.side(True, 99.5, 100) is True and E.side(True, 98.9, 100) is False and E.side(False, 100.5, 100) is False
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

random.seed(7)
seen = set()
for _ in range(60):
    c, p, drift = [], 100.0, random.uniform(-.004, .004)
    for i in range(420):
        if i % 140 == 0:
            drift = random.uniform(-.004, .004)
        p *= 1 + drift + random.gauss(0, .018)
        c.append(p)
    m50, m200 = E.sma(c, 50), E.sma(c, 200)
    st, rise, a, b = E.walk(c, m50, m200)
    seen |= set(st[219:])
    # 앞날을 보지 않는다: 뒤를 잘라도 그날의 자리는 같다
    assert E.walk(c[:300], m50[:300], m200[:300])[0] == st[:300]
    # 적어 둔 값을 조금 넘기면 정말 그 자리가 되고, 못 미치면 그대로다
    for k, x in E.turns(c[-1], m50[-1], m200[-1], rise, a, b).items():
        f = 1 if k == 'up' else -1
        at = lambda q: E.state_of(rise, E.side(a, q, m200[-1]), E.side(b, q, m50[-1]))
        assert at(x['p'] + f * .02) == x['to'] and at(x['p'] - f * .02) == st[-1], (k, x)
        assert (x['pct'] >= 0) == (k == 'up')
    # 문장이 값과 어긋나지 않는다
    s = E.say(c[-1], m50[-1], m200[-1], m200[-1] / m200[-21] - 1)
    if '200일선과 50일선 위' in s:
        assert c[-1] > m200[-1] and c[-1] > m50[-1]
assert seen == {0, 1, 2, 3, 4, 5}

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
os.environ.pop('ALPACA_API_KEY_ID', None)
assert E.second(['AA'], D[-1]) == '알파카 키가 없음'
print('통과')
