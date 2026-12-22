"""경쟁장의 땅: 유전자 표, 다음 날 시가 체결 수익, 석 달 안 급락, 그리고 규칙 하나를 살려 보는 계산."""
import os

import numpy as np
from numba import njit

BREED = [('2018-01-01', '2019-12-31'), ('2020-01-01', '2021-12-31'), ('2022-01-01', '2022-12-31'), ('2023-01-01', '2023-12-31')]
AHEAD = [('2024-01-01', '2024-12-31')]
GRAD = [('2025-04-01', '2025-12-31'), ('2026-01-01', '2026-12-31')]
COST = .001


class World:
    KEEP = ('D', 'tick', 'group', 'sid', 'day', 'ptr', 'R0', 'L0', 'F0', 'bull', 'fold', 'names', 'big')

    def __init__(self, folder, half, folds, top=None):
        """한 번 만든 땅은 world_*.npy로 두고 다시 쓴다(여러 일꾼이 같은 메모리를 나눠 읽는다)."""
        p = os.path.join(folder, f"world_{half}_{folds[0][0][:4]}_{folds[-1][1][:4]}{'' if top is None else f'_{top}'}")
        if not os.path.exists(p + '.npz'):
            self.make(folder, half, folds, top)
            np.save(p + '.npy', self.G)
            np.savez(p + '.npz', **{k: np.array(getattr(self, k)) for k in self.KEEP})
        z = np.load(p + '.npz')
        for k in self.KEEP:
            setattr(self, k, z[k])
        self.names, self.G = [str(x) for x in self.names], np.load(p + '.npy', mmap_mode='r')
        i = {n: j for j, n in enumerate(self.names)}
        self.mom, self.vol = np.array(self.G[2 * i['mom12_1']]), np.array(self.G[2 * i['vol60']])
        self.set_fake(None)

    def make(self, folder, half, folds, top):
        z = np.load(os.path.join(folder, 'genes.npz'))
        self.names, D = list(z['names'].astype(str)), z['dates'].astype(str)
        s = np.where(z['half'] == half)[0] if half is not None else np.arange(len(z['half']))
        a, b = np.searchsorted(D, folds[0][0]), np.searchsorted(D, folds[-1][1], 'right')
        self.D, self.tick, self.group = D[a:b], z['tick'][s].astype(str), z['group'][s]
        use = z['use'][s, a:b].copy()
        if top:                                                                                    # 거래대금 상위 top곳으로 좁히기
            dv = np.where(z['use'][:, a:b], z['dv'][:, a:b], -1)
            use &= ((-dv).argsort(0).argsort(0) < top)[s]
        self.sid = np.concatenate([np.where(use[:, t])[0] for t in range(b - a)])                 # 날마다 대상 종목만 이어 붙인다
        self.day = np.repeat(np.arange(b - a), use.sum(0))
        self.ptr = np.r_[0, np.cumsum(use.sum(0))].astype(np.int64)
        X, A = z['X'], z['A']
        self.G = np.empty((2 * len(self.names), len(self.sid)), np.uint8)                         # 짝수 = 견주기, 홀수 = 문턱
        for i in range(len(self.names)):
            self.G[2 * i], self.G[2 * i + 1] = X[i][s][:, a:b][self.sid, self.day], A[i][s][:, a:b][self.sid, self.day]
        O, C, n = z['O'][s].astype(float), z['C'][s].astype(float), len(D)
        R, L, F = (np.full(O.shape, np.nan) for _ in range(3))
        R[:, :n - 2] = O[:, 2:] / O[:, 1:-1] - 1                                                  # t일 종가로 정하고 t+1 시가에 사서 t+2 시가까지
        V = np.where(np.isfinite(C), C, np.inf)
        W = np.lib.stride_tricks.sliding_window_view(V[:, 1:], 60, 1).min(2)                       # t+1..t+60 종가의 최저
        L[:, :n - 61] = W[:, :n - 61] / O[:, 1:n - 60] - 1
        F[:, :n - 61] = O[:, 61:] / O[:, 1:n - 60] - 1                                             # 60거래일 들고 있기
        self.R0, L, self.F0 = R[:, a:b], L[:, a:b], F[:, a:b]
        self.R0[:, -2:] = L[:, max(0, b - a - 61):] = self.F0[:, max(0, b - a - 61):] = np.nan     # 결과가 구간 밖으로 새지 않게
        self.L0 = np.where(np.isfinite(L), (L < -.2) * 1., -1.).astype(np.int8)
        self.bull = z['bull'][a:b].copy()
        self.fold = np.array([next((i for i, (p, q) in enumerate(folds) if p <= d <= q), -1) for d in self.D])
        self.big = self.G[2 * self.names.index('dollar')]

    def set_fake(self, seed, kind='A', block=60):
        """가짜 세계: 60거래일 토막마다 종목의 결과(수익 흐름과 급락)를 서로 바꿔 지표와의 연결을 끊는다.
        A = 같은 업종·비슷한 흔들림·비슷한 거래대금끼리만 바꿈(업종, 변동성, 규모에서 온 몫은 남는다), B = 아무 종목끼리."""
        R, L, F = self.R0, self.L0, self.F0
        if seed is not None:
            r = np.random.default_rng(10_000 + seed)
            R, L, F = R.copy(), L.copy(), F.copy()
            off = int(r.integers(block))
            for t in range(-off, len(self.D), block):
                u, v = max(t, 0), min(t + block, len(self.D))
                if v <= u:
                    continue
                m = slice(self.ptr[u], self.ptr[u + 1])
                sid, half = self.sid[m], lambda v: (v[m] > np.median(v[m])).astype(int)
                key = self.group[sid] * 4 + half(self.vol) * 2 + half(self.big) if kind == 'A' else np.zeros(len(sid), int)
                for k in np.unique(key):
                    w = sid[key == k]
                    p = r.permutation(w)
                    R[w, u:v], L[w, u:v], F[w, u:v] = self.R0[p, u:v], self.L0[p, u:v], self.F0[p, u:v]
        self.R = np.nan_to_num(np.clip(R, -.6, 1.5))[self.sid, self.day]
        self.bad, self.F = L[self.sid, self.day], F[self.sid, self.day]
        n = np.diff(self.ptr)
        self.bench = np.bincount(self.day, self.R, len(n)) / np.maximum(n, 1)
        k = self.bad >= 0
        self.base = np.bincount(self.day[k], self.bad[k] == 1, len(n)) / np.maximum(np.bincount(self.day[k], minlength=len(n)), 1)


@njit(cache=True, fastmath=True)
def live(G, sid, ptr, nS, R, bad, bull, fold, bench, base, mom, vol, grp, term, lut, gate, glo, ghi, q_in, q_out, cost, daily, held):
    """규칙 하나의 삶. term: 항마다 유전자 번호, lut: [장세, 항, 256] 점수표, gate: 문의 유전자 번호와 통과 범위.
    날마다: 문을 지난 종목을 점수로 줄 세워 위 q_in에 들면 사고, 위 q_out 밖으로 나가거나 문을 벗어나면 판다. 고르게 담는다.
    daily: [초과수익, 급락 비율 − 같은 날 전체, 담은 수, 갈아탄 비율, 담은 것의 힘 자리, 흔들림 자리, 한 업종에 가장 많이 쏠린 비율]"""
    nT = len(ptr) - 1
    hold, was = np.zeros(nS, np.bool_), np.zeros(nS)
    sc, H, ok = np.zeros(nS, np.float32), np.zeros(1024, np.int64), np.zeros(nS, np.bool_)
    now, ng = np.zeros(nS), np.zeros(16, np.int64)
    for t in range(nT):
        if t == 0 or fold[t] != fold[t - 1]:
            hold[:] = False
            was[:] = 0
        p, m, k = ptr[t], ptr[t + 1] - ptr[t], 1 if bull[t] else 0
        for i in range(m):
            sc[i] = 0
            ok[i] = True
        for j in range(len(term)):
            u, row = lut[k, j], G[term[j]]
            for i in range(m):
                sc[i] += u[row[p + i]]
        for g in range(len(gate)):
            row, a, b = G[gate[g]], max(1, glo[g]), ghi[g]
            for i in range(m):
                ok[i] &= (row[p + i] >= a) & (row[p + i] <= b)
        n, lo, hi = 0, 1e18, -1e18
        for i in range(m):
            if ok[i]:
                n += 1
                lo, hi = min(lo, sc[i]), max(hi, sc[i])
        cin, cout, w = 9999, 9999, 1.
        if n >= 8:
            w = max(hi - lo, 1e-9) / 1023.99
            H[:] = 0
            for i in range(m):
                if ok[i]:
                    H[int((sc[i] - lo) / w)] += 1
            need_in, need_out, c = max(5., q_in * n), max(5., q_out * n), 0
            for b in range(1023, -1, -1):
                c += H[b]
                if cin > 1023 and c >= need_in:
                    cin = b
                if c >= need_out:
                    cout = b
                    break
        now[:] = 0
        ng[:] = 0
        tot, r, d, mm, vv, nb = 0, 0., 0., 0., 0., 0
        for i in range(m):
            s, h = sid[p + i], False
            if ok[i] and cin < 9999:
                b = int((sc[i] - lo) / w)
                h = b >= cin or (hold[s] and b >= cout)
            held[p + i] = h
            if h:
                now[s] = 1
                tot += 1
                r += R[p + i]
                mm += mom[p + i]
                vv += vol[p + i]
                ng[grp[s]] += 1
                if bad[p + i] >= 0:
                    d += bad[p + i]
                    nb += 1
        w1, turn = 1. / tot if tot else 0., 0.
        for s in range(nS):
            x = now[s] * w1
            turn += abs(x - was[s])
            was[s] = x
            hold[s] = now[s] > 0
        daily[t, 0] = r * w1 - (bench[t] if tot else 0.) - turn * cost
        daily[t, 1] = d / nb - base[t] if nb else 0.
        daily[t, 2], daily[t, 3], daily[t, 4], daily[t, 5] = tot, turn, mm * w1, vv * w1
        daily[t, 6] = ng.max() * w1


def stats(x, fold, k):
    """한 겹의 성적: 연 초과수익, IR, 급락 차이, 담은 수, 하루 갈아탄 비율, 산 날의 비율"""
    y = x[fold == k]
    on = y[:, 2] > 0
    sd = y[:, 0].std() + 1e-9
    return np.array([y[:, 0].mean() * 252, y[:, 0].mean() / sd * 252 ** .5, y[on, 1].mean() if on.any() else 0., y[on, 2].mean() if on.any() else 0., y[:, 3].mean(), on.mean()])
