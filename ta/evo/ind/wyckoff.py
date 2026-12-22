"""와이코프: 상자 바닥을 잠깐 깼다 되돌린 스프링, 상자 위로 거짓 돌파한 업스러스트"""
from kit import *


def calc(b):
    z, t = lag(low(b.l, 40)), lag(top(b.h, 40))
    return dict(spring=since((b.l < z) & (b.c > z) & (b.c > (b.h + b.l) / 2), 60), upthrust=since((b.h > t) & (b.c < t) & (b.c < (b.h + b.l) / 2), 60), effort=div(np.abs(ret(b.c, 10)), sma(b.v, 10) / sma(b.v, 100)))
