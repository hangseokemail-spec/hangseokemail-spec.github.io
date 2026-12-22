"""규칙 넷이 안 지나가는 갈래도 맞는지: 규칙을 무작위로 뽑아 sim.py와 거래를 하나하나 맞춘다.
  BT_DATA=<폴더> python3 fuzz.py 80      (key 2 제비뽑기와 poff 4는 SPEC의 글로 짤 수 없어 뺐다)"""
from multiprocessing import Pool
from common import *
from compare import same
from sim import GENE
import sim_plain as sp


def job(k):
    global L, Q
    if 'L' not in globals(): L = Land(DATA + '/land_B'); Q = plain(L)
    r = np.random.default_rng(1000 + k); g = {n: v[r.integers(len(v))] for n, v in GENE.items()}
    g['key'] = [0, 1, 3][k % 3]; g['exit'] = k % 11; g['sw'] = k % 8; g['part'] = k % 6; g['add'] = k % 5
    if g['poff'] == 4: g['poff'] = 3
    eq, _, T = L.go(g); e, t = sp.simulate(Q, g); s = same(T, t)
    return k, g, len(T), s, float(np.abs(eq / e - 1).max())


if __name__ == '__main__':
    n = int(sys.argv[1]); bad = 0; tot = 0
    with Pool(4) as p:
        for k, g, m, s, gap in p.imap_unordered(job, range(n)):
            tot += m
            if s[1] or s[2] or gap > 1e-5: bad += 1; print('다름', k, m, s, gap, g, flush=True)
    print('규칙', n, '거래', tot, '다른 규칙', bad)
