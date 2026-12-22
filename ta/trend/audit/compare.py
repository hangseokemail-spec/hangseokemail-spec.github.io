"""1번 과제: 따로 짠 계좌와 sim.py의 거래·계좌 맞추기, 그리고 갈린 곳 하나씩 SPEC대로 돌렸을 때의 값.
  BT_DATA=<폴더> python3 compare.py            (규칙 넷을 네 갈래로 동시에)"""
import json
from multiprocessing import Pool
from common import *
import sim_plain as sp, sim_blind as sb


def same(A, B):
    """거래 목록 대조: 산 날·판 날·종목이 같은 것 / 한쪽에만 / 손익 최대 차이"""
    a = {(int(x[0]), int(x[1]), int(x[2])): float(x[3]) for x in A}; b = {(int(x[0]), int(x[1]), int(x[2])): float(x[3]) for x in B}
    k = a.keys() & b.keys()
    return len(k), len(a) - len(k), len(b) - len(k), max((abs(a[i] - b[i]) for i in k), default=0.)


def first_gap(eq0, eq1, d):
    i = np.where(np.abs(eq0 / eq1 - 1) > 1e-6)[0]
    return str(d[i[0]]) if len(i) else None


def job(n):
    L = Land(DATA + '/land_B'); Q = plain(L); g = RULES[n]; eq0, _, T0 = L.go(g); out = {}
    st = lambda eq: dict(end=round(float(eq[-1]), 3), cagr=round(float(eq[-1] ** (252 / (len(eq) - 261)) - 1), 4), dd=round(float((eq / np.maximum.accumulate(eq) - 1).min()), 4))
    out['sim.py'] = dict(st(eq0), n=len(T0))
    def add(k, eq, tr):
        s = same(T0, tr); out[k] = dict(st(eq), n=len(tr), same=s[0], only_sim=s[1], only_mine=s[2], pnl_gap=s[3], first=first_gap(eq0, eq, L.d), maxgap=float(np.abs(eq0 / eq - 1).max()))
    add('같은 약속', *sp.simulate(Q, g))
    for k, v in sp.DEV.items():
        if v[0] != v[1]: add('SPEC대로: ' + k, *sp.simulate(Q, g, {k: v[0]}))
    add('SPEC대로 모두', *sp.simulate(Q, g, sp.SPEC))
    eq, tr = sb.simulate(Q, g, 260, len(L.d)); eq = np.r_[np.ones(260), eq[260:]]
    add('열기 전 판', eq, [(a, b, s, p / m, m) for a, b, s, p, m in tr])
    return n, out


if __name__ == '__main__':
    with Pool(4) as p: R = dict(p.imap_unordered(job, RULES))
    json.dump(R, open(os.path.join(HERE, 'compare.json'), 'w'), ensure_ascii=False, indent=1)
    for n in RULES:
        print(n)
        for k, v in R[n].items(): print('  ', k, v)
