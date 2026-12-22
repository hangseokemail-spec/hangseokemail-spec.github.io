"""시장 대비 강도: S&P 500 대비 석 달·반년·1년, 강도선의 신고가까지 거리, 맨스필드"""
from kit import *


def calc(b):
    r = b.c / b.m
    return dict(**{f'rs{n}': ret(r, n) for n in (21, 63, 126, 252)}, rs_high=r / top(r, 252) - 1, rs_lead=r / top(r, 126) - b.c / top(b.c, 126), mansfield=r / sma(r, 252) - 1)
