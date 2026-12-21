"""타점 규칙 ta-2 — 일봉 종가만으로 매수·기다림·회피·매도를 가른다.

research/verify2.py에서 검증한 규칙과 같은 계산이다(tests/test_rules.py가 대조). 문턱을 바꾸면 VERSION을 올리고
research/PROTOCOL.md 순서대로 다시 검증한다. 표준 라이브러리만 쓴다.
"""
import math
from collections import deque

VERSION = 'ta-2'
NEAR_HIGH, SELL_LINE, MIN_BARS = .85, .97, 254
BUY, WAIT, AVOID, EDGE = 'buy', 'wait', 'avoid', 'edge'


def sma(x, n):
    out, s = [None] * len(x), 0.
    for i, v in enumerate(x):
        s += v
        if i >= n:
            s -= x[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def rolling_max(x, n):
    out, q = [None] * len(x), deque()
    for i, v in enumerate(x):
        while q and x[q[-1]] <= v:
            q.pop()
        q.append(i)
        if q[0] <= i - n:
            q.popleft()
        if i >= n - 1:
            out[i] = x[q[0]]
    return out


def trend_checks(c, s200, hi, i):
    return [c[i] > s200[i], s200[i] > s200[i - 20], c[i - 21] > c[i - 252], c[i] >= NEAR_HIGH * hi[i]]


def states(c):
    s200, hi = sma(c, 200), rolling_max(c, 252)
    st = [None] * len(c)
    for i in range(MIN_BARS - 1, len(c)):
        if all(trend_checks(c, s200, hi, i)):
            st[i] = BUY
        else:
            st[i] = WAIT if c[i] > s200[i] else AVOID if c[i] < SELL_LINE * s200[i] else EDGE
    return st


def next_day_levels(c):
    """다음 거래일 '종가'가 얼마면 판정이 바뀌는지 역산한다. 평균선도 그날 종가로 함께 움직이는 것까지 푼다."""
    s199 = sum(c[-199:])
    floor = max(s199 / 199, NEAR_HIGH * max(c[-251:]))          # 추세로 남는 가장 낮은 종가
    return dict(trend_floor=floor,
                sell=SELL_LINE * s199 / (200 - SELL_LINE))       # 종가 < 0.97 × 200일선


def days_to_trend(c, price, limit=130):
    """price에서 옆걸음하면 며칠 뒤 네 조건이 모두 갖춰지나. 예측이 아니라 '가장 이른 날' 계산."""
    x = list(c[-300:])
    for k in range(1, limit + 1):
        x.append(price)
        s = sma(x, 200)
        if all(trend_checks(x, s, rolling_max(x, 252), len(x) - 1)):
            return k
    return None


def vol60(c):
    r = [math.log(b / a) for a, b in zip(c[-61:-1], c[-60:])]
    m = sum(r) / 60
    return math.sqrt(max(sum(v * v for v in r) / 60 - m * m, 1e-10))


def trades(dates, o, c, cost=.001):
    """이 종목에서 규칙대로 했다면: 추세가 갖춰진 다음 날 시가에 사고, 매도선 이탈 다음 날 시가에 판다."""
    st, out, cur = states(c), [], None
    for i in range(len(c) - 1):
        if cur is None and st[i] == BUY:
            cur = dict(buy=dates[i + 1], px=o[i + 1], i=i + 1)
        elif cur and st[i] == AVOID:
            out.append(dict(buy=cur['buy'], sell=dates[i + 1], days=i + 1 - cur['i'],
                            ret=o[i + 1] * (1 - cost) / (cur['px'] * (1 + cost)) - 1))
            cur = None
    if cur:
        out.append(dict(buy=cur['buy'], sell=None, days=len(c) - 1 - cur['i'], ret=c[-1] / (cur['px'] * (1 + cost)) - 1))
    return out
