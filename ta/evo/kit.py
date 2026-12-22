"""지표 파일이 함께 쓰는 계산. 모두 그날까지의 값만 쓰고, 앞부분의 모자란 날은 nan."""
import numpy as np
from numba import njit


@njit(cache=True)
def sma(x, n):
    o = np.full(len(x), np.nan)
    s, bad = 0., 0
    for i in range(len(x)):
        if np.isnan(x[i]):
            bad += 1
        else:
            s += x[i]
        if i >= n:
            if np.isnan(x[i - n]):
                bad -= 1
            else:
                s -= x[i - n]
        if i >= n - 1 and bad == 0:
            o[i] = s / n
    return o


@njit(cache=True)
def smooth(x, n, k):
    """첫 n일은 평균, 그 뒤는 k만큼 새 값을 섞는다."""
    o, s, c, y = np.full(len(x), np.nan), 0., 0, np.nan
    for i in range(len(x)):
        if np.isnan(x[i]):
            continue
        if c < n:
            s += x[i]
            c += 1
            if c == n:
                y = s / n
                o[i] = y
        else:
            y += (x[i] - y) * k
            o[i] = y
    return o


def ema(x, n):
    return smooth(x, n, 2 / (n + 1))


def wilder(x, n):
    return smooth(x, n, 1 / n)


@njit(cache=True)
def _ext(x, n, s):
    """최근 n일의 최고(s=1)·최저(s=-1)와 그날로부터 지난 날 수"""
    o, a, q, h, t = np.full(len(x), np.nan), np.full(len(x), np.nan), np.empty(len(x), np.int64), 0, 0
    for i in range(len(x)):
        while t > h and x[q[t - 1]] * s <= x[i] * s:
            t -= 1
        q[t] = i
        t += 1
        if q[h] <= i - n:
            h += 1
        if i >= n - 1:
            o[i], a[i] = x[q[h]], i - q[h]
    return o, a


def top(x, n):
    return _ext(x, n, 1)[0]


def low(x, n):
    return _ext(x, n, -1)[0]


def age(x, n, s=1):
    return _ext(x, n, s)[1]


def lag(x, n=1):
    o = np.full(len(x), np.nan)
    if n < len(x):
        o[n:] = x[:len(x) - n]
    return o


def std(x, n):
    m = sma(x, n)
    return np.sqrt(np.maximum(sma(x * x, n) - m * m, 0))


def div(a, b):
    with np.errstate(all='ignore'):
        r = a / b
    return np.where(np.isfinite(r), r, np.nan)


def ret(c, n=1):
    return c / lag(c, n) - 1


def tr(b):
    p = lag(b.c)
    p[0] = b.c[0]
    return np.maximum(b.h, p) - np.minimum(b.l, p)


def atr(b, n=14):
    return wilder(tr(b), n)


def rsi(c, n):
    d = np.diff(c, prepend=c[0])
    u, w = wilder(np.maximum(d, 0), n), wilder(np.maximum(-d, 0), n)
    return 100 * div(u, u + w)


@njit(cache=True)
def line(y, n):
    """최근 n일 회귀선의 기울기와 설명력"""
    sl, r2 = np.full(len(y), np.nan), np.full(len(y), np.nan)
    mx = (n - 1) / 2
    sx = n * (n * n - 1) / 12
    for i in range(n - 1, len(y)):
        m = 0.
        for k in range(n):
            m += y[i - n + 1 + k]
        m /= n
        xy = yy = 0.
        for k in range(n):
            d = y[i - n + 1 + k] - m
            xy += (k - mx) * d
            yy += d * d
        sl[i] = xy / sx
        r2[i] = xy * xy / (sx * yy) if yy > 1e-18 else 0.
    return sl, r2


@njit(cache=True)
def since(ev, cap=250):
    """일이 일어난 뒤 지난 날 수. 아직 없으면 cap"""
    o, k = np.empty(len(ev)), cap
    for i in range(len(ev)):
        k = 0 if ev[i] else min(k + 1, cap)
        o[i] = k
    return o


@njit(cache=True)
def swings(h, l, c, w):
    """좌우 w일보다 높은(낮은) 꼭지와 골. w일이 지나야 알 수 있으므로 그때부터 쓴다.
    돌려주는 값: 날마다 지금까지 확인된 최근 네 꼭지·네 골의 가격과 자리(가장 최근이 0번)"""
    n = len(c)
    P, PI, Q, QI = np.full((n, 4), np.nan), np.full((n, 4), np.nan), np.full((n, 4), np.nan), np.full((n, 4), np.nan)
    p, pi, q, qi = np.full(4, np.nan), np.full(4, np.nan), np.full(4, np.nan), np.full(4, np.nan)
    for i in range(n):
        j = i - w
        if j >= w:
            a = b = True
            for k in range(j - w, i + 1):
                if h[k] > h[j]:
                    a = False
                if l[k] < l[j]:
                    b = False
            if a and not (pi[0] >= j - w):
                p[1:], pi[1:] = p[:-1].copy(), pi[:-1].copy()
                p[0], pi[0] = h[j], j
            if b and not (qi[0] >= j - w):
                q[1:], qi[1:] = q[:-1].copy(), qi[:-1].copy()
                q[0], qi[0] = l[j], j
        P[i], PI[i], Q[i], QI[i] = p, pi, q, qi
    return P, PI, Q, QI


def weekly(b, k=5):
    """k거래일씩 묶은 봉을 날마다 굴려서 본다(오늘이 마지막 날인 봉). 봉마다 하나씩 뽑은 k개의 줄로 계산해 되돌린다."""
    return [np.arange(s, len(b.c), k) for s in range(k)]


def by_week(b, fn, k=5):
    out = np.full(len(b.c), np.nan)
    for ix in weekly(b, k):
        out[ix] = fn(b.c[ix])
    return out
