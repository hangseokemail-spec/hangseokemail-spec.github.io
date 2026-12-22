"""아룬(25일): 최고가와 최저가 가운데 어느 쪽이 더 최근인가"""
from kit import *


def calc(b):
    return dict(aroon=(age(b.l, 26, -1) - age(b.h, 26)) / 25)
