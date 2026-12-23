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
        left = i - 36 - np.argmax(h[a:i - 35][::-1])           # 같은 높이면 가장 나중
        bot = left + np.argmin(l[left:i + 1])
        deep = 1 - l[bot] / h[left]
        if deep < .12 or deep > .5 or bot >= i - 5:
            continue
        right = bot + np.argmax(h[bot:i + 1])
        if h[right] < .9 * h[left] or right == i:
            continue
        lo = l[right:i + 1].min()
        hand = 1 - lo / h[right]
        if hand > .15 or i - right > 40:
            continue
        mid = (bot - left) / max(1, right - left)
        s[i], r[i] = max(0., 1 - 1.5 * abs(mid - .5)) * (1 - hand / .3), h[right]
    return s, r


def calc(b):
    s, r = _cup(b.h, b.l, b.c)
    return dict(cup=s, cup_brk=since((b.c > lag(r)) & (lag(b.c, 1) <= lag(r)) & (lag(s) > .5), 120))
