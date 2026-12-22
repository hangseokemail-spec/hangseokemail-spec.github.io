"""컵과 손잡이(오닐): 7~65주 컵의 모양 점수와 손잡이를 뚫은 뒤 지난 날"""
from numba import njit

from kit import *


@njit(cache=True)
def _cup(h, l, c):
    """왼쪽 테두리 뒤 12~50% 내려갔다가 테두리의 90% 위로 돌아온 모양. 바닥이 가운데 있고 손잡이가 얕을수록 1에 가깝다."""
    n = len(c)
    s, r = np.zeros(n), np.full(n, np.nan)
    for i in range(80, n):
        a = max(0, i - 325)
        left = a
        for k in range(a, i - 35):
            if h[k] >= h[left]:
                left = k
        bot = left
        for k in range(left, i + 1):
            if l[k] < l[bot]:
                bot = k
        deep = 1 - l[bot] / h[left]
        if deep < .12 or deep > .5 or bot >= i - 5:
            continue
        right = bot
        for k in range(bot, i + 1):
            if h[k] > h[right]:
                right = k
        if h[right] < .9 * h[left] or right == i:
            continue
        lo = l[right]
        for k in range(right, i + 1):
            lo = min(lo, l[k])
        hand = 1 - lo / h[right]
        if hand > .15 or i - right > 40:
            continue
        mid = (bot - left) / max(1, right - left)
        s[i], r[i] = max(0., 1 - 1.5 * abs(mid - .5)) * (1 - hand / .3), h[right]
    return s, r


def calc(b):
    s, r = _cup(b.h, b.l, b.c)
    return dict(cup=s, cup_brk=since((b.c > lag(r)) & (lag(b.c, 1) <= lag(r)) & (lag(s) > .5), 120))
