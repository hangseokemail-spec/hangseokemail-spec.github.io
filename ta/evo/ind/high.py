"""최고가까지의 거리와 최고가를 쓴 지 며칠인가"""
from kit import *


def calc(b):
    return dict(**{f'off_high{n}': b.c / top(b.h, n) - 1 for n in (20, 63, 252)}, high_age=age(b.h, 252), low_age=age(b.l, 252, -1), above_low=b.c / low(b.l, 252) - 1)
