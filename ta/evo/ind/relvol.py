"""상대 거래량: 평소의 몇 배인가, 거래량이 마르는 정도"""
from kit import *


def calc(b):
    a = sma(b.v, 50)
    return dict(relvol=div(b.v, a), relvol5=div(sma(b.v, 5), a), vol_trend=div(a, sma(b.v, 200)), dry=div(low(b.v, 10), a))
