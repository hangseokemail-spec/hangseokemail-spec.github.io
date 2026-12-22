"""흔들림의 흔들림: 변동성이 얼마나 들쭉날쭉한가, 짧은 충격(아스트라 제안)"""
from kit import *


def calc(b):
    r = np.diff(np.log(b.c), prepend=np.log(b.c[0]))
    s = std(r, 10)
    return dict(volvol60=div(std(s, 60), sma(s, 60)), volvol120=div(std(s, 120), sma(s, 120)), shock=div(std(r, 5), std(r, 60)))
