"""캔들: 장악형, 망치, 별, 도지, 잉태가 나온 뒤 지난 날과 종가가 하루 폭의 어디서 끝났나"""
from kit import *


def calc(b):
    o, h, l, c = b.o, b.h, b.l, b.c
    p, q = lag(o), lag(c)
    body, rng = np.abs(c - o), h - l + 1e-9
    dn, up = ret(c, 5) < -.02, ret(c, 5) > .02
    lw, uw = np.minimum(o, c) - l, h - np.maximum(o, c)
    big = body > sma(body, 20)
    return dict(engulf=since((q < p) & (c > p) & (o < q) & dn, 20), engulf_dn=since((q > p) & (c < p) & (o > q) & up, 20), hammer=since((lw > 2 * body) & (uw < .3 * rng) & dn, 20), shooting=since((uw > 2 * body) & (lw < .3 * rng) & up, 20),
                morning=since((lag(c, 2) < lag(o, 2)) & (np.abs(q - p) < .3 * np.abs(lag(c, 2) - lag(o, 2))) & (c > (lag(c, 2) + lag(o, 2)) / 2) & (c > o), 20), doji=since(body < .1 * rng, 20), harami=since((q < p) & (o > q) & (c < p) & (c > o) & dn, 20), big_up=since(big & (c > o) & (body > .7 * rng), 20), close_pos=sma((c - l) / rng, 10))
