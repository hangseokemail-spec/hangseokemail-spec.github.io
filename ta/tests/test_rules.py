"""검증기(research/verify2.py, numba)와 규칙(rules.py)이 같은 답을 내는지, 역산한 가격이 맞는지 본다.
   python tests/test_rules.py <verify2.py 폴더> <npz>"""
import os, random, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, sys.argv[1])
import rules as R
from verify2 import state

z = np.load(sys.argv[2]); C = z['C']
random.seed(7)
NAMES, seen, solved = ['buy', 'buy', 'wait', 'avoid', 'edge'], 0, {'sell': 0, 'floor': 0, 'early': 0}
for s in random.sample(range(len(C)), 60):
    c = C[s][np.isfinite(C[s])].astype(float)[-1500:]
    if len(c) < 400: continue
    a, b = state(c), R.states(list(c))
    assert all((x < 0 and y is None) or NAMES[x] == y for x, y in zip(a, b)), s
    seen += len(c)
    for _ in range(12):
        i = random.randrange(320, len(c)); h = list(c[:i]); L = R.next_day_levels(h)
        t = lambda p: R.states(h + [p])[-1]
        e = 1e-6
        assert t(L['sell'] * (1 - e)) == 'avoid' and t(L['sell'] * (1 + e)) != 'avoid'; solved['sell'] += 1
        now = R.states(h)[-1]
        if now == 'buy':
            assert t(L['trend_floor'] * (1 - 1e-5)) != 'buy'; solved['floor'] += 1
        else:
            p = max(L['trend_floor'], h[-1]) * 1.0005; k = R.days_to_trend(h, p)
            if k:
                y = R.states(h + [p] * k)[-k:]
                assert y[-1] == 'buy' and 'buy' not in y[:-1]; solved['early'] += 1
                if k == 1: assert t(p * 1.1) == 'buy'
print('통과', seen, '일', solved)
