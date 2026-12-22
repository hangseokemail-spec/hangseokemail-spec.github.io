#!/usr/bin/env python3
"""지표가 앞날을 훔쳐보지 않는지: 뒤를 잘라 낸 자료와 엉터리 값으로 바꾼 자료에서 같은 답이 나와야 한다."""
import os
import sys
import warnings
from types import SimpleNamespace as NS

import numpy as np

import build as B

warnings.filterwarnings('ignore')
D, T, P = B.load()
rng, bad, n = np.random.default_rng(3), {}, 0
m = np.nan_to_num(np.nanmean(P['C'][:300], 0), nan=1.).astype(float)
m2 = np.nan_to_num(np.nanmean(P['C'][300:360], 0), nan=1.).astype(float)
for s in rng.choice(np.where(np.isfinite(P['C']).sum(1) > 1500)[0], int(sys.argv[1]) if len(sys.argv) > 1 else 12, False):
    ok = np.isfinite(P['C'][s])
    x = [P[k][s][ok].astype(float) for k in 'OHLCV'] + [m[ok], m2[ok]]
    cut = len(x[0]) - int(rng.integers(150, 600))
    noise = [np.r_[v[:cut], v[cut:] * rng.uniform(.2, 5, len(v) - cut)] for v in x]
    noise[1], noise[2] = np.maximum.reduce(noise[:4]), np.minimum.reduce(noise[:4])
    noise[1][:cut], noise[2][:cut] = x[1][:cut], x[2][:cut]
    mk = lambda v: NS(o=v[0], h=v[1], l=v[2], c=v[3], v=v[4] + 1, m=v[5], g=v[6])
    for name, mod in B.modules():
        a, b, c = mod.calc(mk(x)), mod.calc(mk([v[:cut] for v in x])), mod.calc(mk(noise))
        for k in a:
            n += 1
            p, q, r = np.asarray(a[k])[cut - 60:cut], np.asarray(b[k])[-60:], np.asarray(c[k])[cut - 60:cut]
            if not (np.allclose(p, q, rtol=1e-6, atol=1e-9, equal_nan=True) and np.allclose(p, r, rtol=1e-6, atol=1e-9, equal_nan=True)):
                bad[k] = bad.get(k, 0) + 1
print('검사', n, '훔쳐본 지표', bad or '없음')
sys.exit(bool(bad))
