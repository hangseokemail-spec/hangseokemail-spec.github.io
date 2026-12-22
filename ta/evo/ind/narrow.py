"""좁은 봉: NR7(일곱 날 가운데 가장 좁음)과 안쪽 봉 뒤 지난 날, 하루 폭의 크기"""
from kit import *


def calc(b):
    r = b.h - b.l
    return dict(nr7=since(r <= low(r, 7), 20), inside=since((b.h < lag(b.h)) & (b.l > lag(b.l)), 20), wide=div(r, sma(r, 20)))
