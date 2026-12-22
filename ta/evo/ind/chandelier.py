"""샹들리에 거리: 최근 최고가에서 하루 흔들림의 몇 배만큼 내려왔나(네온 제안)"""
from kit import *


def calc(b):
    a = atr(b, 20)
    return dict(chand22=div(top(b.h, 22) - b.c, a), chand60=div(top(b.h, 60) - b.c, a))
