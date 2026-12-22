"""상자(다르바스): 최근 폭이 얼마나 좁은가, 상자 안의 자리, 좁은 상자를 뚫은 뒤 지난 날"""
from kit import *


def calc(b):
    t, z = top(b.h, 30), low(b.l, 30)
    w = t / z - 1
    return dict(box_width=w, box_width60=top(b.h, 60) / low(b.l, 60) - 1, box_brk=since((b.c > lag(t)) & (lag(w) < .15), 120))
