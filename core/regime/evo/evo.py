"""국면 규칙 자연선택. python3 -I 로 돌리지 말고 이 폴더에서: python3 evo.py <지수 csv 폴더> <결과 폴더> [가짜 세계 수] [세대]"""
import csv, json, math, os, sys, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, '/home/claude/hangseokemail-spec.github.io/core/regime')
import engine as E, validate as V

SKIP = {'GSPC', 'IXIC', 'RUT', 'DJI'}            # 미국은 번식·졸업에 쓰지 않는다
FE = ['tr_days', 'pk_days', 'depth', 'speed', 'r5', 'r10', 'r20', 'd50', 'd100', 'd200', 's50', 's200', 'volr', 'volchg',
      'updays', 'bigup', 'ftd', 'retest', 'pull', 'rsi', 'fails', 'world', 'us', 'pos']
FAM = dict(tr_days=0, pk_days=0, depth=1, speed=2, r5=2, r10=2, r20=2, d50=3, d100=3, d200=3, s50=3, s200=3, volr=4, volchg=4,
           updays=5, bigup=5, ftd=5, retest=6, pull=6, rsi=2, fails=6, world=7, us=7, pos=1)
lg = lambda p: np.log(p / (1 - p))
sg = lambda z: 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def roll(v, n):
    c = np.cumsum(np.insert(v, 0, 0.0)); o = np.full(len(v), np.nan); o[n - 1:] = (c[n:] - c[:-n]) / n
    return o


def market(name, D, px, ext=None):
    """반등 중인 날마다 지표·지금 규칙의 확률(회복이 먼저)·결과"""
    n = len(px); L = px.tolist(); ma = E.sma(L, 200); st = E.machine(L, ma); oc = V.outcomes(st, n)
    lr = np.insert(np.diff(np.log(px)), 0, 0.0)
    m50, m100, m200 = roll(px, 50), roll(px, 100), roll(px, 200)
    sd = lambda k: np.sqrt(np.maximum(roll(lr * lr, k) - roll(lr, k) ** 2, 1e-12))
    v20, v250 = sd(20), sd(250)
    up = np.maximum(lr, 0); dn = np.maximum(-lr, 0); rsi = roll(up, 14) / (roll(up, 14) + roll(dn, 14) + 1e-12)
    rows, ev, prev_a, start, fails, hi = [], -1, False, 0, 0, 0.0
    for i in range(n):
        m, P, T, Pi, Ti, a = st[i]
        if m == 1 and (i == 0 or st[i - 1][0] == 0):
            ev += 1; start = i; fails = 0
        if m == 1 and Ti == i and prev_a:
            fails += 1
        if m == 1 and a and i >= 260 and oc[i][0] is not None:
            x = px[i]; k = i - Ti; hi = px[Ti:i + 1].max(); s = lr[Ti + 1:i + 1]; v = v250[i]
            big = s > 1.25 * v
            ftd = float(np.any(big[3:])) if k > 3 else 0.0
            rec = 1 - E.position_prob(x, P, T, ma[i])
            low5 = px[max(Ti + 1, i - 20):i + 1].min() / T - 1 if k > 5 else x / T - 1
            z = lambda j: (math.log(x / px[i - j]) / (v * math.sqrt(j)))
            f = [math.log1p(k), math.log1p(i - Pi), 1 - T / P, math.log(x / T) / (v * math.sqrt(max(k, 1))), z(5), z(10), z(20),
                 x / m50[i] - 1, x / m100[i] - 1, x / m200[i] - 1, m50[i] / m50[i - 20] - 1, m200[i] / m200[i - 40] - 1,
                 math.log(v20[i] / v), math.log(v20[i] / v20[i - 20]), float((s > 0).mean()), float(big.sum()), ftd, low5, x / hi - 1,
                 rsi[i], float(fails), np.nan, np.nan, rec]
            rows.append((f, rec, 1 - oc[i][0], ev, D[start][:4], D[i], x > (ma[i] or 1e18), (x - T) / (P - T), Ti))
        prev_a = a
    return rows


def world(M):
    """그날 200일선 위인 나라 비율과 미국의 200일선 이격. 하루 앞 값만 쓴다."""
    days = sorted({d for D, _ in M.values() for d in D}); ix = {d: i for i, d in enumerate(days)}
    A = np.full((len(days), len(M)), np.nan)
    for j, (D, px) in enumerate(M.values()):
        r = px / roll(px, 200) - 1; k = [ix[d] for d in D]; A[k, j] = r
        last = np.nan; col = A[:, j]; age = 99
        for i in range(len(col)):
            if not np.isnan(col[i]): last, age = col[i], 0
            else:
                age += 1
                if age < 10: col[i] = last
    ok = ~np.isnan(A); br = np.where(ok.sum(1) > 4, np.nansum(np.where(ok, A > 0, 0), 1) / np.maximum(ok.sum(1), 1), .5)
    us = A[:, list(M).index('GSPC')] if 'GSPC' in M else np.zeros(len(days))
    return {d: (br[max(i - 1, 0)], us[max(i - 1, 0)]) for d, i in ix.items()}


def build(M):
    W = world(M); X, b, y, g, yr, mk, dd, a2, a5, rb = ([] for _ in range(10))
    for name, (D, px) in M.items():
        for f, rec, o, ev, Y, d, over, frac, ti in market(name, D, px):
            f[-3], f[-2] = W[d][0], np.nan_to_num(W[d][1])
            X.append(f); b.append(rec); y.append(o); g.append(f'{name}|{ev}'); yr.append(int(Y)); mk.append(name); dd.append(d); a2.append(over); a5.append(frac); rb.append(f'{name}|{ti}')
    return dict(X=np.array(X, float), b=np.array(b), y=np.array(y, float), g=np.array(g), yr=np.array(yr), mk=np.array(mk), d=np.array(dd), over=np.array(a2), frac=np.array(a5), rb=np.array(rb))


def cut(S, q):
    return {k: v[q] for k, v in S.items()}


def weights(S):
    """반등이 켜진 뒤 n번째 날 = 1/n. 결과를 알아야 정해지는 무게(국면 길이로 나누기)는 답을 미리 새게 한다."""
    n, o = {}, np.empty(len(S['rb']))
    for i, r in enumerate(S['rb']):
        n[r] = n.get(r, 0) + 1; o[i] = 1 / n[r]
    return o


class Env:
    def __init__(s, S, ref=None):
        s.S = S; s.w = weights(S)
        s.mu, s.sd = (ref.mu, ref.sd) if ref else (S['X'].mean(0), S['X'].std(0) + 1e-9)
        s.Z = np.clip((S['X'] - s.mu) / s.sd, -3, 3); s.lb = lg(np.clip(S['b'], .02, .98)); y = S['yr']
        s.folds = [(y < 1990), (y >= 1990) & (y < 2000), y >= 2000]
        s.folds = [np.where(f)[0] for f in s.folds if f.sum() > 50]

    def p(s, r):
        z = r['k'] * s.lb + r['c']
        for f, sh, t, w in r['t']:
            v = s.Z[:, f]; z = z + w * (v if sh == 0 else (v > t) - .5 if sh == 1 else (v < t) - .5)
        return sg(z)

    def brier(s, p, q=slice(None)):
        e = (p[q] - s.S['y'][q]) ** 2; w = s.w[q]
        return float((e * w).sum() / w.sum())

    def fit(s, r):
        p = s.p(r); b = [s.brier(p, f) for f in s.folds]
        return -(np.mean(b) + .5 * np.std(b) + .001 * len(r['t']))


def term(R):
    return [int(R.integers(len(FE))), int(R.integers(3)), round(float(R.normal(0, 1)), 2), round(float(R.normal(0, .6)), 2)]


def rand(R):
    return dict(k=round(float(R.uniform(0, 1.6)), 2), c=round(float(R.normal(0, .5)), 2), t=[term(R) for _ in range(R.integers(0, 6))])


SEED = [dict(k=1, c=0, t=[]), dict(k=0, c=-.4, t=[]), dict(k=0, c=0, t=[[9, 1, .5, 2.]]), dict(k=1, c=0, t=[[16, 0, 0, .3]]), dict(k=.5, c=0, t=[[23, 0, 0, .5]]), dict(k=1, c=0, t=[[21, 0, 0, .3]])]


def child(R, a, b):
    t = [list(x) for x in a['t']]; k, c = a['k'], a['c']; m = R.random()
    if m < .22 and len(t) < 5: t.append(term(R))
    elif m < .36 and t: t.pop(R.integers(len(t)))
    elif m < .46 and t: t[R.integers(len(t))] = term(R)
    elif m < .66: t = [list(x) for x in a['t'] + b['t'] if R.random() < .5][:5]; k = (k + b['k']) / 2
    else:
        for x in t:
            x[2] += R.normal(0, .25); x[3] += R.normal(0, .15)
        k += R.normal(0, .12); c += R.normal(0, .12)
    return dict(k=round(float(np.clip(k, 0, 2.5)), 3), c=round(float(np.clip(c, -2, 2)), 3), t=[[x[0], x[1], round(float(x[2]), 2), round(float(np.clip(x[3], -2.5, 2.5)), 3)] for x in t])


def niche(r):
    f = max(r['t'], key=lambda x: abs(x[3]) * (1 if x[1] == 0 else .5))[0] if r['t'] else None
    return (-1 if f is None else FAM[FE[f]], len(r['t']))


def evolve(env, seed, gens=150, pop=200):
    R = np.random.default_rng(seed); A = {}; hist = []; n = 0
    def put(r, gen, par):
        nonlocal n
        n += 1; f = env.fit(r); c = niche(r)
        if c not in A or f > A[c][0]:
            A[c] = (f, r, gen, par)
    for r in SEED: put(r, 0, None)
    for _ in range(1000): put(rand(R), 0, None)
    for g in range(1, gens + 1):
        K = list(A)
        for _ in range(pop):
            a, b = A[K[R.integers(len(K))]], A[K[R.integers(len(K))]]
            put(child(R, a[1], b[1]), g, [a[0], b[0]])
        hist.append(max(v[0] for v in A.values()))
    return A, hist, n


def first_calls(S, p):
    """반등마다 처음 65/35를 넘은 날의 이름이 맞았나"""
    hit = tot = 0
    for r in dict.fromkeys(S['rb']):
        q = np.where(S['rb'] == r)[0]; c = [i for i in q if p[i] >= .65 or p[i] <= .35]
        if c:
            tot += 1; hit += (p[c[0]] > .5) == S['y'][c[0]]
    return int(hit), tot


def boot(S, d, w, B=4000, seed=1):
    """d=지금 규칙 오차 − 후보 오차. 같은 해에 시작한 국면을 한 덩어리로."""
    Y, inv = np.unique(S['yr'], return_inverse=True); a = np.bincount(inv, d * w); c = np.bincount(inv, w); R = np.random.default_rng(seed)
    k = R.integers(len(Y), size=(B, len(Y))); v = a[k].sum(1) / c[k].sum(1)
    return [float(x) for x in np.percentile(v, [2.5, 50, 97.5])]


def split(S):
    f = ~np.isin(S['mk'], list(SKIP)); end = {}
    for g, d in zip(S['g'], S['d']): end[g] = max(end.get(g, ''), d)
    e = np.array([end[g] for g in S['g']])
    return cut(S, f & (S['yr'] <= 2007) & (e < '2008')), cut(S, f & (S['yr'] >= 2008))


def fake(M, seed):
    """모든 나라의 하루 수익률을 같은 날짜끼리 묶어 다시 뽑는다. 앞날 방향은 알 수 없고, 나라 사이 함께 움직임은 남는다."""
    R = np.random.default_rng(seed); days = sorted({d for D, _ in M.values() for d in D}); ix = {d: i for i, d in enumerate(days)}
    out = {}; n = len(days);
    # 5년 묶음 안에서만 바꿔 출렁임의 시대 차이와 나라 수를 지킨다
    era = np.array([int(d[:4]) // 5 for d in days]); perm = np.arange(n)
    for e in np.unique(era):
        q = np.where(era == e)[0]; perm[q] = R.permutation(q)
    for k, (D, px) in M.items():
        r = np.full(n, np.nan); r[[ix[d] for d in D[1:]]] = np.diff(np.log(px)); have = np.array([ix[d] for d in D]); s = r[perm]
        v = np.nan_to_num(s[have]); v[0] = 0; out[k] = (D, px[0] * np.exp(np.cumsum(v)))
    return out


def one(a):
    M, seed, gens, fk = a
    if fk: M = fake(M, 1000 + seed)
    S = build(M); tr, te = split(S); e = Env(tr); A, h, n = evolve(e, seed, gens); t = Env(te, e)
    best = max(A.values(), key=lambda v: v[0]); base = dict(k=1, c=0, t=[])
    return dict(seed=seed, train=e.brier(e.p(base)) - e.brier(e.p(best[1])), test=t.brier(t.p(base)) - t.brier(t.p(best[1])), best=best[1], gen=best[2], hist=h[::10], n=n)


def load(folder):
    M = {}
    for f in sorted(os.listdir(folder)):
        if f.endswith('.csv'):
            R = [r for r in csv.DictReader(open(os.path.join(folder, f)))]
            D, p = [], []
            for r in R:
                c = float(r['close'])
                if c > 0 and (not D or r['date'] > D[-1]): D.append(r['date']); p.append(c)
            if len(p) > 1500: M[f[:-4]] = (D, np.array(p))
    return M


if __name__ == '__main__':
    M = load(sys.argv[1]); out = sys.argv[2]; nf = int(sys.argv[3]) if len(sys.argv) > 3 else 20; gens = int(sys.argv[4]) if len(sys.argv) > 4 else 150
    t = time.time()
    with Pool(4) as P:
        F = P.map(one, [(M, s, gens, True) for s in range(nf)], chunksize=1)
    json.dump(F, open(os.path.join(out, 'fake.json'), 'w')); print('가짜', round(time.time() - t), '초', sorted(round(f['test'], 4) for f in F))
