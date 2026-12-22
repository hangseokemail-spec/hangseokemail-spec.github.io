"""지난 수익: 1·3·6·12개월, 마지막 한 달을 뺀 12개월, 빨라지는 정도"""
from kit import *


def calc(b):
    m = lag(b.c, 21) / lag(b.c, 252) - 1
    return dict(**{f'mom{n}': ret(b.c, n) for n in (5, 21, 63, 126, 252)}, mom12_1=m, mom_acc=ret(b.c, 63) - lag(ret(b.c, 63), 63))
