"""회귀 추세: 로그 가격의 기울기와 얼마나 곧게 갔나(클레노 방식 = 기울기 × 설명력)"""
from kit import *


def calc(b):
    o = {}
    for n in (20, 63, 126):
        s, r = line(np.log(b.c), n)
        o.update({f'reg_slope{n}': s, f'reg_fit{n}': r, f'reg_clenow{n}': s * r})
    return o
