"""숫자 예보자 자연선택. 규칙은 PROTOCOL.md. 쓰기: python3 breed.py <fore_data.zip> <결과 폴더> [--grad]"""
import json, multiprocessing as mp, os, sys
import numpy as np
from load import load, odds
N = {'1m': 21, '3m': 63, '6m': 126}
SPAN = {'breed': ('1995-01', '2012-12'), 'pre': ('2013-01', '2018-12'), 'grad': ('2019-01', '2026-06')}
FE = {'end': [], 'touch': []}
W = None


def bank_test():
    qs = json.load(open(os.path.join(os.path.dirname(os.path.abspath(odds.__file__)), 'bank.json')))['questions']
    sub = {'y10_up': {'unit': 'abs'}, 'oil_up': {'unit': 'pct'}, 'oil_dn': {'unit': 'pct'}}
    return [{**q, **sub.get(q['id'], {})} for q in qs]


def months(w, a, b):
    m = w.d.astype('datetime64[M]'); f = np.r_[True, m[1:] != m[:-1]]
    return np.where(f & (m >= np.datetime64(a)) & (m <= np.datetime64(b)))[0]


def fam(q): return q['kind'].split('_')[0]


def table(g, f, span):
    """질문·기간마다 (날, 후보 확률, 평범한 빈도, 결과)."""
    out = {}
    ts = months(W, *SPAN[span])
    for q in bank_test():
        if fam(q) != f:
            continue
        for h, n in N.items():
            o = odds.outcome(W, q, n, ts)
            key = (q['id'], h, span)
            c = W.memo(('climo', key), lambda: odds.prob(W, q, n, ts, odds.CLIMO)[0])
            p = odds.prob(W, q, n, ts, g)[0]
            ok = ~(np.isnan(o) | np.isnan(c) | np.isnan(p))
            if ok.sum() >= 24:
                out[key[:2]] = (ts[ok], p[ok], c[ok], o[ok])
    return out


def skill(tab):
    r = [((p - o) ** 2).mean() / ((c - o) ** 2).mean() for _, p, c, o in tab.values()]
    return 1 - float(np.mean(r))


def job(a):
    return skill(table(a[0], a[1], a[2]))


def clean(g):
    """쓰이지 않는 칸을 하나로 맞춘다. 닮은 때를 안 쓰면 bw는 뜻이 없다(같은 것을 둘로 세지 않게)."""
    return {**g, **({} if g['feats'] else {'bw': 1.0}), **({} if g['gamma'] else {'vol': 'e20'})}


def niche(g): return (g['gamma'] >= 0.5, bool(g['feats']), bool(g['half']))


def rand(r):
    k = r.choice([0, 0, 1, 1, 2, 3])
    return {'gamma': float(r.choice([0, .25, .5, .75, 1])), 'vol': str(r.choice(['e10', 'e20', 'e60', 'mix'])), 'feats': sorted(map(str, r.choice(odds.FEATS, k, replace=False))),
            'bw': float(r.choice([.4, .7, 1, 1.5])), 'half': [None, None, 7., 15., 30.][r.integers(5)], 'lam': float(r.choice([0, .15, .3, .5]))}


def child(g, r):
    n = {**g, 'feats': list(g['feats'])}; x = rand(r); k = str(r.choice(['gamma', 'vol', 'bw', 'half', 'lam', 'feats', 'feats']))
    if k == 'feats':
        f = str(r.choice(odds.FEATS)); n['feats'] = sorted(set(n['feats']) ^ {f})[:4]
    else:
        n[k] = x[k]
    return n


def init(path):
    global W
    W = load(path)


def boot(tab, seed=1, B=4000):
    """달 단위 12묶음 다시 뽑기로 실력의 90% 구간."""
    ts = np.unique(np.concatenate([t for t, *_ in tab.values()])); ix = {t: i for i, t in enumerate(ts)}
    A = np.full((len(tab), len(ts), 2), np.nan)
    for j, (t, p, c, o) in enumerate(tab.values()):
        i = [ix[x] for x in t]; A[j, i, 0] = (p - o) ** 2; A[j, i, 1] = (c - o) ** 2
    r = np.random.default_rng(seed); n = len(ts); s = []
    for _ in range(B):
        i = np.concatenate([np.arange(a, a + 12) % n for a in r.integers(0, n, n // 12 + 1)])[:n]
        m = np.nanmean(A[:, i], axis=1); s.append(1 - np.nanmean(m[:, 0] / m[:, 1]))
    return [round(float(x), 4) for x in np.percentile(s, [5, 50, 95])]


def main():
    path, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); init(path); res = {}
    fin = os.path.join(out, 'chosen.json')
    if '--grad' not in sys.argv:
        with mp.Pool(4, init, (path,)) as pool:
            for f in ('end', 'touch'):
                r = np.random.default_rng(7 if f == 'end' else 8); seen = {}
                pop = [odds.CLIMO, odds.SCALED] + [rand(r) for _ in range(58)]; hist = []
                for gen in range(12):
                    new = {json.dumps(g, sort_keys=True): g for g in map(clean, pop)}; new = {k: g for k, g in new.items() if k not in seen}
                    for (k, g), s in zip(new.items(), pool.map(job, [(g, f, 'breed') for g in new.values()], chunksize=2)):
                        seen[k] = (s, g)
                    cells = {}
                    for s, g in sorted(seen.values(), key=lambda x: -x[0]):
                        cells.setdefault(niche(g), []).append((s, g))
                    par = [g for c in cells.values() for _, g in c[:3]]
                    hist.append(round(max(s for s, _ in seen.values()), 4)); print(f, gen, hist[-1], len(seen), flush=True)
                    pop = [child(par[r.integers(len(par))], r) for _ in range(40)] + [rand(r) for _ in range(10)]
                live = [(s, g) for c in cells.values() for s, g in c[:3]]
                pre = sorted(zip(pool.map(job, [(g, f, 'pre') for _, g in live]), live), key=lambda x: -x[0])
                pick, used = [], {}
                for ps, (bs, g) in pre:
                    if used.get(niche(g), 0) < 2 and len(pick) < 5:
                        used[niche(g)] = used.get(niche(g), 0) + 1; pick.append({'gene': g, 'breed': round(bs, 4), 'pre': round(ps, 4)})
                res[f] = {'pick': pick, 'tried': len(seen), 'gen_best': hist, 'scaled': [round(job((odds.SCALED, f, s)), 4) for s in ('breed', 'pre')]}
        json.dump(res, open(fin, 'w'), ensure_ascii=False, indent=1); print(json.dumps(res, ensure_ascii=False, indent=1)); return
    ch = json.load(open(fin)); rep = {}
    for f in ('end', 'touch'):
        tabs = [table(x['gene'], f, 'grad') for x in ch[f]['pick']]; sc = table(odds.SCALED, f, 'grad'); mix = {}
        for k in sc:
            if all(k in t for t in tabs) and all(len(t[k][0]) == len(sc[k][0]) for t in tabs):
                mix[k] = (sc[k][0], np.mean([t[k][1] for t in tabs], axis=0), sc[k][2], sc[k][3])
        rep[f] = {'mix': round(skill(mix), 4), 'mix_90': boot(mix), 'scaled': round(skill(sc), 4), 'scaled_90': boot(sc), 'each': [round(skill(t), 4) for t in tabs],
                  'by_q': {'.'.join(k): [round(1 - ((p - o) ** 2).mean() / ((c - o) ** 2).mean(), 3), len(o), round(o.mean(), 3), round(p.mean(), 3)] for k, (t, p, c, o) in mix.items()}}
    json.dump(rep, open(os.path.join(out, 'graduation.json'), 'w'), ensure_ascii=False, indent=1); print(json.dumps(rep, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
