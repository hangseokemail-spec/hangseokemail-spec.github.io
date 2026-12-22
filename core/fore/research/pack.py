"""시험 자료(fore_data.zip)에서 엔진이 쓰는 옛 시세만 past.npz로 묶는다. 쓰기: python3 pack.py <fore_data.zip> <마지막 날>"""
import os, sys
import numpy as np
from load import load, odds
sys.path.insert(0, os.path.dirname(os.path.abspath(odds.__file__)))
import engine  # noqa: E402
w = load(sys.argv[1]); k = w.d <= np.datetime64(sys.argv[2]); names = [t for t in engine.tickers() if t in w.px]
np.savez_compressed(os.path.join(engine.HERE, 'past.npz'), dates=w.d[k], names=np.array(names), px=np.stack([w.px[t][k] for t in names], axis=1).astype(np.float32))
print('묶음', len(names), '빠짐', sorted(set(engine.tickers()) - set(names)), w.d[0], w.d[k][-1])
