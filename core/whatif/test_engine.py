"""python3 core/whatif/test_engine.py — 셈의 뼈대를 지어낸 자료로 확인한다(원천·시세 없이)."""
import random

import engine as E

R = random.Random(3)
T = 1600
f = [100.0]
for _ in range(T - 1):
    f.append(f[-1] * (1 + R.gauss(0, .01)))
p = [50.0]
for i in range(1, T):
    p.append(p[-1] * (1 + 1.5 * (f[i] / f[i - 1] - 1) + R.gauss(0, .005)))

# 심어 둔 민감도 1.5를 되찾는다
b, se2, sd = E.slope(p, E.change(f, E.STEP, False))
assert abs(b - 1.5) < .1, b
assert .015 < sd < .035, sd

# 사례는 서로 겹치지 않고, 모두 최소 크기를 넘고, 방향이 맞다
d = E.change(f, E.H, False)
ep = E.episodes(d, 'dn', .03)
assert ep and all(y - x >= E.H for x, y in zip(ep, ep[1:])) and all(d[e] <= -.03 for e in ep)

# 미래를 보지 않는다: 뒤를 잘라도 앞의 민감도가 같다
assert E.slope(p[:1400], E.change(f, E.STEP, False)[:1400]) == E.slope(p[:1400], E.change(f[:1400], E.STEP, False))

# 미국은 그날, 국내는 다음 국내 장의 종가
cal, D, C = ['2026-01-02', '2026-01-05'], ['2026-01-02', '2026-01-05', '2026-01-06'], [1, 2, 3]
assert E.align(D, C, cal, True) == [1, 2] and E.align(D, C, cal, False) == [2, 3]

# 당기기: 오차가 큰 종목이 갈래 평균 쪽으로 더 간다
o = E.pull([(1.0, .001, 1), (1.2, .001, 1), (.8, .001, 1), (3.0, 5.0, 1), None], ['a'] * 5)
assert o[4] is None and abs(o[0] - 1) < abs(o[3] - 3) and o[3] < 3

# 넓힌 범위 확인: 시작이 늦고 끝난 지 21거래일이 지난 사례만 세고, 잘 맞는 셈은 80% 안팎이 들어온다
days = [f'{i:05d}' for i in range(200)]
assert E.coming(days, {('oil', 'up'): [90, 130, 190]}, {'oil': [.2] * 200}, days[80]) == [('oil', 130, .2)]
sd = .1 / E.WIDE
S = [[(1.0, 1e-9, sd)] * 4000]
r = E.score([('oil', 0, .1)], S, [[.1 + R.gauss(0, .1 / 1.2816) for _ in range(4000)]], [0] * 4000)
assert r['n'] == 1 and abs(r['cov'] - .8) < .03, r
print('통과')
