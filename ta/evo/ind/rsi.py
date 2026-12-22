"""RSI: 오르는 힘의 비율"""
from kit import *


def calc(b):
    return {f'rsi{n}': rsi(b.c, n) for n in (2, 7, 14, 21)}
