"""t9 함께 쓰는 셈: 반으로 나누기, 상관과 구간, 상하위 10% 차이, 점까지 거리, 자리 곡선."""
import numpy as np, pandas as pd, hashlib
PTS = {'가운데': [(.5, .5)], '삼분할점': 1/3, '황금비점': .381966, '이름 없는 점 0.25': .25, '이름 없는 점 0.42': .42}
def pts(v): return v if isinstance(v, list) else [(a, b) for a in (v, 1 - v) for b in (v, 1 - v)]
def half(ids): return np.array([int(hashlib.md5(('t9' + str(i)).encode()).hexdigest()[:8], 16) % 2 for i in ids])
def z(v): v = np.asarray(v, float); return (v - np.nanmean(v)) / np.nanstd(v)
def rci(x, y):
    k = np.isfinite(x) & np.isfinite(y); n = int(k.sum())
    if n < 30 or np.std(x[k]) == 0: return [None] * 4
    r = np.corrcoef(x[k], y[k])[0, 1]; f = np.arctanh(r); s = 1.96 / np.sqrt(n - 3)
    return [round(float(r), 3), round(float(np.tanh(f - s)), 3), round(float(np.tanh(f + s)), 3), n]
def dist(x, y, name): return np.min([np.hypot(x - a, y - b) for a, b in pts(PTS[name])], 0)
def disc(x, y, s, name, rad=.05):
    k = dist(x, y, name) < rad; n = int(k.sum())
    if n < 20: return [None, None, None, n]
    m = s[k].mean(); e = 1.96 * s[k].std() / n ** .5; return [round(float(m), 3), round(float(m - e), 3), round(float(m + e), 3), n]
def diag(x, y, s, bw=.05, step=.02):
    """가운데에서 네 귀 쪽 대각선으로 t만큼 옮긴 자리의 평균 점수. 네 귀를 접어서 본다."""
    u, v = np.abs(x - .5), np.abs(y - .5); o = []
    for t in np.arange(0, .3601, step):
        k = np.hypot(u - t, v - t) < bw; n = int(k.sum()); o.append([round(float(.5 - t), 3), round(float(s[k].mean()), 3) if n > 19 else None, round(float(1.96 * s[k].std() / n ** .5), 3) if n > 19 else None, n])
    return o
def resid(y, X):
    X = np.column_stack([np.ones(len(y))] + X); k = np.isfinite(X).all(1) & np.isfinite(y); b = np.linalg.lstsq(X[k], y[k], rcond=None)[0]
    r = np.full(len(y), np.nan); r[k] = y[k] - X[k] @ b; return r
def place(x, y, s, h, area=None, ctrl=()):
    """같은 자로 견준 자리: 거리 상관(A, B), 원 안 평균, 대각선 곡선. s는 표준편차 단위."""
    x, y, s = [np.asarray(v, float) for v in (x, y, s)]; k = np.isfinite(x) & np.isfinite(y) & np.isfinite(s)
    x, y, s, h = x[k], y[k], z(s[k]), np.asarray(h)[k]; o = {'n': int(k.sum())}
    X = [np.asarray(c, float)[k] for c in ctrl] + ([] if area is None else [np.log(np.asarray(area, float)[k] + .01), np.log(np.asarray(area, float)[k] + .01) ** 2])
    sr = z(resid(s, X)) if X else None
    for nm in PTS:
        d = dist(x, y, nm); o[nm] = {'가까움 상관 A': rci(-d[h == 0], s[h == 0]), '가까움 상관 B': rci(-d[h == 1], s[h == 1]), '원 안 평균': disc(x, y, s, nm), '원 안 A,B': [disc(x[h == i], y[h == i], s[h == i], nm)[0] for i in (0, 1)]}
        if sr is not None: o[nm]['넓이와 주제 맞춘 상관'] = rci(-d, sr); o[nm]['넓이와 주제 맞춘 원 안 평균'] = disc(x, y, sr, nm)
    o['대각선 곡선(자리, 평균, 오차, n)'] = diag(x, y, s)
    if sr is not None: o['대각선 곡선, 맞춘 것'] = diag(x, y, sr)
    return o
