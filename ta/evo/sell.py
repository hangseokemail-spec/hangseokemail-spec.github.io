#!/usr/bin/env python3
"""파는 규칙 경기. 같은 날 산 같은 종목에서 파는 규칙만 바꿔, 지금의 선(200일 평균의 97%)과 견준다. 규칙은 PROTOCOL.md.
  python3 sell.py breed --evals 20000 --seed 1 [--fake 3] [--random]
파는 규칙 = 조건 1~4개 중 하나라도 맞으면 다음 날 시가에 판다. 조건 = [종류, 유전자, 문턱]
종류: 0 지표가 문턱 아래로 1 지표가 문턱 위로 2 산 뒤 최고 종가에서 문턱만큼 내려옴 3 산 값에서 문턱만큼 내려옴 4 산 값에서 문턱만큼 오름 5 문턱 날수가 지남 6 200일 평균의 문턱 배 아래로"""
import argparse
import json
import os
import time

import numpy as np
from numba import njit

import world as W

HOLD, COST = 120, W.COST
CHAMP = [[6, 0, .97]]
KINDS = 7


class Field:
    """산 거래들: 초록불인 날, 같은 종목은 적어도 20거래일을 띄워 산다."""
    def __init__(self, folder, half, folds):
        z = np.load(os.path.join(folder, 'genes.npz'))
        self.names, D = list(z['names'].astype(str)), z['dates'].astype(str)
        s = np.where(z['half'] == half)[0]
        a, b = np.searchsorted(D, folds[0][0]), np.searchsorted(D, folds[-1][1], 'right')
        a0 = max(0, a - 205)
        self.D, self.tick = D[a0:b], z['tick'][s].astype(str)
        X, A = z['X'], z['A']
        self.G = np.empty((2 * len(self.names), len(s), b - a0), np.uint8)
        for i in range(len(self.names)):
            self.G[2 * i], self.G[2 * i + 1] = X[i][s, a0:b], A[i][s, a0:b]
        C, O = z['C'][s, :b].astype(float), z['O'][s, :b].astype(float)
        self.O, self.C = O[:, a0:], C[:, a0:]
        k = np.nancumsum(np.concatenate([np.zeros((len(s), 1)), C], 1), 1)
        m = np.full(C.shape, np.nan)
        m[:, 199:] = (k[:, 200:] - k[:, :-200]) / 200
        cnt = np.cumsum(np.concatenate([np.zeros((len(s), 1)), np.isfinite(C)], 1), 1)
        m[:, 199:][(cnt[:, 200:] - cnt[:, :-200]) < 200] = np.nan
        self.ratio = (C / m)[:, a0:]                                                # 종가 ÷ 200일 평균
        use = z['use'][s, a0:b]
        r = np.zeros(self.O.shape)
        r[:, :-1] = self.O[:, 1:] / self.O[:, :-1] - 1                              # t 시가에서 t+1 시가까지
        r = np.where(use & np.isfinite(r), np.clip(r, -.6, 1.5), np.nan)
        self.day = np.concatenate([[1.], np.cumprod(1 + np.nan_to_num(np.nanmean(r, 0)))])      # 시장에 고르게 넣어 둔 돈
        col = np.array(self.names).tolist().index('ta_checks')
        green = (self.G[2 * col + 1] >= 180) & use
        E = []
        for i in range(len(s)):
            last = -99
            for t in np.where(green[i])[0]:
                if t >= a - a0 and t - last >= 20 and t + HOLD + 2 < b - a0 and np.isfinite(self.O[i, t + 1:t + HOLD + 3]).all() and np.isfinite(self.ratio[i, t]):
                    E.append((i, t))
                    last = t
        self.E = np.array(E, np.int64)
        d = self.D[self.E[:, 1]]
        self.fold = np.array([next((i for i, (p, q) in enumerate(folds) if p <= x <= q), -1) for x in d])
        self.month = np.unique([x[:7] for x in d], return_inverse=True)[1]
        self.set_fake(None)

    def set_fake(self, seed):
        """가짜 세계: 지표만 다른 거래의 것(같은 종목의 다른 때가 아니라 다른 종목의 같은 날)으로 바꾼다. 값에서 나온 조건은 진짜 그대로다."""
        self.src = np.arange(len(self.tick), dtype=np.int64)
        if seed is not None:
            self.src = np.random.default_rng(20_000 + seed).permutation(self.src)


@njit(cache=True, fastmath=True)
def trade(E, G, src, O, C, ratio, day, kind, gene, at, cost, out):
    """거래마다 [수익, 가장 깊은 손실(판 뒤의 돈은 시장에 넣어 둠), 들고 있던 날, 수익, 가장 깊은 손실(판 뒤의 돈은 현금)]
    일찍 파는 것만으로 손실이 얕아 보이지 않게, 모든 규칙을 같은 120일 동안 잰다."""
    for e in range(len(E)):
        s, t0 = E[e]
        buy, top, low, sold = O[s, t0 + 1], O[s, t0 + 1], 0., t0 + 1 + HOLD
        for t in range(t0 + 1, t0 + 1 + HOLD):
            c = C[s, t]
            if not np.isfinite(c):
                continue
            top, low, hit = max(top, c), min(low, c / buy - 1), False
            for j in range(len(kind)):
                k = kind[j]
                if k < 2:
                    b = G[gene[j], src[s], t]
                    hit |= b > 0 and (b < at[j] if k == 0 else b > at[j])
                elif k == 2:
                    hit |= c < top * (1 - at[j])
                elif k == 3:
                    hit |= c < buy * (1 - at[j])
                elif k == 4:
                    hit |= c > buy * (1 + at[j])
                elif k == 5:
                    hit |= t - t0 >= at[j]
                else:
                    hit |= ratio[s, t] < at[j]
            if hit:
                sold = t + 1
                break
        end = t0 + 1 + HOLD
        got, cash = O[s, sold] / buy, min(low, O[s, sold] / buy - 1)
        v, low = got / day[sold], cash
        for t in range(sold + 1, end + 1):
            low = min(low, v * day[t] - 1)
        fee = cost if sold < end else 0
        out[e, 0], out[e, 1], out[e, 2], out[e, 3], out[e, 4] = v * day[end] - fee - 1, low, sold - t0 - 1, got - fee - 1, cash


def run(f, g, cost=COST):
    out = np.zeros((len(f.E), 5))
    trade(f.E, f.G, f.src, f.O, f.C, f.ratio, f.day, np.array([x[0] for x in g], np.int64), np.array([x[1] for x in g], np.int64), np.array([x[2] for x in g], float), cost, out)
    return out


def judge(f, out, ref, size):
    """겹마다 지금 선과의 차이: 수익과 가장 깊은 손실을, 판 돈을 시장에 넣은 갈래와 현금으로 둔 갈래로. 산 달로 묶은 표준오차로 나눈다."""
    rows = []
    for k in range(f.fold.max() + 1):
        m = f.fold == k
        n = np.bincount(f.month[m])
        r = []
        for c in (0, 1, 3, 4):
            d = (np.bincount(f.month[m], (out - ref)[m, c]) / np.maximum(n, 1))[n > 0]
            r += [d.mean(), d.mean() / (d.std() / len(d) ** .5 + .002)]
        rows.append(r + [out[m, 2].mean(), int(m.sum())])
    s = np.array(rows)
    way = [np.median(s[:, g]) + .5 * s[:, g].min() + .5 * np.clip(s[:, g + 2], -4, 4).mean() for g in (1, 5)]
    return float(min(way) - .1 * size), s


class Life:
    def __init__(self, seed, ng):
        self.r, self.ng = np.random.default_rng(seed), ng

    def cond(self):
        r = self.r
        k = int(r.choice(KINDS, p=[.3, .3, .1, .08, .07, .05, .1]))
        at = [lambda: int(r.integers(2, 128)), lambda: int(r.integers(128, 255)), lambda: r.uniform(.04, .4), lambda: r.uniform(.03, .3), lambda: r.uniform(.1, 1), lambda: int(r.integers(10, 120)), lambda: r.uniform(.85, 1.05)][k]()
        return [k, int(r.integers(self.ng)) if k < 2 else 0, round(float(at), 3)]

    def new(self):
        return [self.cond() for _ in range(int(self.r.integers(1, 4)))]

    def child(self, a, b):
        r, g = self.r, [list(x) for x in a]
        if r.random() < .3:
            p = g + [list(x) for x in b]
            g = [p[i] for i in r.choice(len(p), min(4, int(r.integers(1, len(p) + 1))), False)]
        u, i = r.random(), int(r.integers(len(g)))
        if u < .25 and len(g) < 4:
            g.append(self.cond())
        elif u < .4 and len(g) > 1:
            g.pop(i)
        elif u < .5:
            g[i] = self.cond()
        elif u < .6 and g[i][0] < 2:
            g[i][1] = int(np.clip(g[i][1] + r.choice([-2, -1, 1, 2]), 0, self.ng - 1))
        else:
            g[i][2] = round(float(g[i][2] * np.exp(r.normal(0, .15)) if g[i][0] > 1 else np.clip(g[i][2] + r.normal(0, 12), 2, 254)), 3)
        return g


def seeds(names):
    i = lambda n: 2 * names.index(n) + 1
    has = lambda n: n in names
    s = {'지금 선(200일 평균 97%)': CHAMP, '200일 평균': [[6, 0, 1.]], '200일 평균 95%': [[6, 0, .95]], '200일 평균 90%': [[6, 0, .9]], '끝까지 들기': [[5, 0, 999.]], '최고가에서 −8%': [[2, 0, .08]], '최고가에서 −15%': [[2, 0, .15]], '최고가에서 −20%': [[2, 0, .2]], '최고가에서 −25%': [[2, 0, .25]],
         '산 값에서 −7%(오닐)': [[3, 0, .07]], '−8% 손절 + 20% 이익(오닐)': [[3, 0, .08], [4, 0, .2]], '−10% 손절 + 200일 선': [[3, 0, .1], [6, 0, .97]], '60일 뒤': [[5, 0, 60.]]}
    for n, t in {'rsi14': [1, 235], 'st_days': [0, 100], 'macd_hist': [0, 60], 'ich_pos': [0, 80], 'mom21': [0, 25], 'adx': [0, 40]}.items():
        if has(n):
            s[n] = [[t[0], i(n), float(t[1])]]
    return s


def cell(out, ref):
    return int(np.digitize(out[:, 2].mean(), [20, 45, 70, 90, 105])), int(np.digitize(np.corrcoef(out[:, 2], ref[:, 2] + 1e-9)[0, 1] if out[:, 2].std() > 0 else 0, [.2, .5, .8]))


def show(g, names):
    k = ['{n} 낮음 {a:.0f}', '{n} 높음 {a:.0f}', '최고가에서 −{a:.0%}', '산 값에서 −{a:.0%}', '산 값에서 +{a:.0%}', '{a:.0f}일 뒤', '200일 평균의 {a:.1%} 아래']
    return ' 또는 '.join(k[x[0]].format(n=names[x[1] // 2] + ('*' if x[1] % 2 else ''), a=x[2]) for x in g)


def breed(a):
    out, t0 = os.environ.get('BT_OUT', 'out'), time.time()
    f, v = Field(a.genes, 0, W.BREED), Field(a.genes, 1, W.BREED + W.AHEAD)
    f.set_fake(a.fake), v.set_fake(a.fake)
    ref, life, keep, n, log = run(f, CHAMP), Life(a.seed, len(f.G)), {}, 0, []
    batch, size = [(g, k) for k, g in seeds(f.names).items()] + [(life.new(), '무작위') for _ in range(1000)], 500
    if a.fake is None and not a.random:
        for k, g in seeds(f.names).items():
            o = run(f, g)
            q, s = judge(f, o, ref, len(g))
            print(f'  {k:16s} {q:6.2f} 수익차% {(s[:, 0] * 100).round(1).tolist()} t {s[:, 1].round(1).tolist()} 낙폭차 {(s[:, 2] * 100).round(1).tolist()} 현금 갈래 {(s[:, 4] * 100).round(1).tolist()} / {(s[:, 6] * 100).round(1).tolist()} 든 날 {s[:, 8].mean():.0f}')
    while n < a.evals:
        for g, how in batch:
            o = run(f, g)
            q, s = judge(f, o, ref, len(g))
            n += 1
            c = cell(o, ref)
            if c not in keep or q > keep[c]['fit']:
                keep[c] = dict(fit=round(q, 3), how=how, g=g, folds=s.round(4).tolist(), id=n)
        L = sorted(keep.values(), key=lambda x: -x['fit'])
        batch = [(life.new(), '무작위') for _ in range(size if a.random else size // 10)]
        while len(batch) < size:
            batch.append((life.child(L[int(life.r.integers(len(L)))]['g'], L[int(life.r.integers(len(L)))]['g']), '변이'))
    rv, res = run(v, CHAMP), []
    for x in L:
        q, s = judge(v, run(v, x['g']), rv, len(x['g']))
        res.append(dict(x, pre=round(q, 3), low=min(q, x['fit']), pre_folds=s.round(4).tolist()))
    res.sort(key=lambda x: -x['low'])
    tag = f'sell_{"real" if a.fake is None else "F" + str(a.fake)}_{"rand" if a.random else "map"}_{a.seed}'
    os.makedirs(out, exist_ok=True)
    json.dump(dict(tag=tag, evals=n, names=f.names, cells=res, champ=[ref.mean(0).tolist(), rv.mean(0).tolist()]), open(os.path.join(out, tag + '.json'), 'w'), ensure_ascii=False, default=float)
    print(f'{tag} {n}규칙 {time.time() - t0:.0f}초 거래 {len(f.E)}/{len(v.E)} 번식 {L[0]["fit"]} 예심 1등 {res[0]["fit"]} → {res[0]["pre"]}', flush=True)
    if a.fake is None:
        for x in res[:4]:
            s = np.array(x['pre_folds'])
            print('   ', x['fit'], x['pre'], show(x['g'], f.names), '| 예심 수익차%', (s[:, 0] * 100).round(1).tolist(), 't', s[:, 1].round(1).tolist(), '낙폭차', (s[:, 2] * 100).round(1).tolist(), '현금 갈래', (s[:, 4] * 100).round(1).tolist(), (s[:, 6] * 100).round(1).tolist(), '든 날', s[:, 8].round().tolist())


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('cmd', choices=['breed'])
    p.add_argument('--genes', default=os.environ.get('BT_GENES', 'out'))
    p.add_argument('--evals', type=int, default=20000)
    p.add_argument('--seed', type=int, default=1)
    p.add_argument('--fake', type=int)
    p.add_argument('--random', action='store_true')
    breed(p.parse_args())
