"""t10 공용: 색 바꾸기, 반씩 나누기, 부트스트랩. 원본 자료는 저장소에 없다(받는 곳은 notes/t10.md)."""
import numpy as np

M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]])
M2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]])


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def oklab(rgb):
    return np.cbrt(np.clip(lin(rgb) @ M1.T, 0, None)) @ M2.T


def lch(lab):
    return lab[..., 0], np.hypot(lab[..., 1], lab[..., 2]), np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360


def oklab_to_rgb(lab):
    l = (lab @ np.linalg.inv(M2).T) ** 3 @ np.linalg.inv(M1).T
    return np.where(l <= .0031308, 12.92 * l, 1.055 * np.clip(l, 1e-9, None) ** (1 / 2.4) - .055)


def r_(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    return float(np.corrcoef(x[m], y[m])[0, 1])


def assoc(x, y, rng, boots=1000, halves=200):
    """상관, 부트스트랩 95% 구간, 반씩 나눴을 때 부호가 양쪽 같은 비율, 위아래 20% 차이(표준편차)."""
    m = np.isfinite(x) & np.isfinite(y); x, y = x[m], y[m]; n = len(x)
    b = [np.corrcoef(x[i], y[i])[0, 1] for i in (rng.integers(0, n, n) for _ in range(boots))]
    r = np.corrcoef(x, y)[0, 1]; ok = 0
    for _ in range(halves):
        p = rng.permutation(n); a, c = p[:n // 2], p[n // 2:]
        ok += np.sign(np.corrcoef(x[a], y[a])[0, 1]) == np.sign(np.corrcoef(x[c], y[c])[0, 1]) == np.sign(r)
    o = np.argsort(x + rng.random(n) * 1e-9); k = n // 5; z = (y - y.mean()) / y.std()
    q = [float(z[s].mean()) for s in np.array_split(o, 5)]
    return dict(n=n, r=round(float(r), 3), ci=[round(float(v), 3) for v in np.percentile(b, [2.5, 97.5])],
                half=round(ok / halves, 3), top20_minus_bottom20_sd=round(q[4] - q[0], 3), quint_sd=[round(v, 3) for v in q])
