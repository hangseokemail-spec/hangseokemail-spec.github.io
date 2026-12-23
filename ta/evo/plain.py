"""numba가 없는 서버에서 쓰는 kit.py의 느린 반복 계산. 값은 kit.py와 끝자리까지 같다.
배열을 목록으로 바꿔 돌고(파이썬에서는 이쪽이 훨씬 빠르다), 여러 지표가 되풀이해 묻는 같은 계산은 한 번만 한다."""
import numpy as np

import kit

NAN = float('nan')


def keep(f, size=64):
    old = {}

    def g(*a):
        k = tuple((v.dtype.str, v.tobytes()) if isinstance(v, np.ndarray) else v for v in a)
        if k not in old:
            if len(old) >= size:
                old.pop(next(iter(old)))
            old[k] = f(*a)
        r = old[k]
        return tuple(x.copy() for x in r) if isinstance(r, tuple) else r.copy()
    return g


def sma(x, n):
    x, o, s, bad = x.tolist(), [], 0., 0
    for i, v in enumerate(x):
        if v != v:
            bad += 1
        else:
            s += v
        if i >= n:
            w = x[i - n]
            if w != w:
                bad -= 1
            else:
                s -= w
        o.append(s / n if i >= n - 1 and bad == 0 else NAN)
    return np.array(o, float)


def smooth(x, n, k):
    o, s, c, y = [], 0., 0, NAN
    for v in x.tolist():
        if v != v:
            o.append(NAN)
        elif c < n:
            s += v
            c += 1
            y = s / n if c == n else y
            o.append(y)
        else:
            y += (v - y) * k
            o.append(y)
    return np.array(o, float)


def ext(x, n, s):
    x, o, a, q, h = x.tolist(), [], [], [], 0
    y = [v * s for v in x]
    for i, v in enumerate(y):
        while len(q) > h and y[q[-1]] <= v:
            q.pop()
        q.append(i)
        if q[h] <= i - n:
            h += 1
        o.append(x[q[h]] if i >= n - 1 else NAN)
        a.append(i - q[h] if i >= n - 1 else NAN)
    return np.array(o, float), np.array(a, float)


def since(ev, cap=250):
    o, k = [], cap
    for e in ev.tolist():
        k = 0 if e else min(k + 1, cap)
        o.append(k)
    return np.array(o, float)


kit.sma, kit.smooth, kit._ext, kit.since, kit.swings, kit.line = keep(sma), keep(smooth), keep(ext), since, keep(kit.swings, 4), keep(kit.line)
