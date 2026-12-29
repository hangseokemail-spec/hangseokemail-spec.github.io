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
print('통과')
