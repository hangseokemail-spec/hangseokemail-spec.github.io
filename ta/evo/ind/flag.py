"""깃발: 3주 안에 15% 넘게 오른 뒤 2주쯤 얕고 좁게 쉬는 정도, 높은 깃발(8주에 두 배)"""
from kit import *


def calc(b):
    pole = top(b.h, 10) / lag(low(b.l, 25), 5) - 1
    rest = 1 - low(b.l, 8) / top(b.h, 15)
    return dict(flag=np.where((pole > .15) & (rest < pole * .5), pole - rest, 0.), flag_brk=since((b.c > lag(top(b.h, 8))) & (lag(pole) > .15) & (lag(rest) < lag(pole) * .5), 60), htf=np.where((lag(b.c, 15) / lag(low(b.l, 40), 15) > 1.9) & (rest < .25), 1., 0.))
