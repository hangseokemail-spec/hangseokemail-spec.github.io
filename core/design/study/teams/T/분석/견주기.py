#!/usr/bin/env python3
"""짝마다 선택받은 것과 평범한 것의 측정 결과를 견준다. 셈은 물음.md에 적은 대로.
  python3 견주기.py 이름=목록.jsonl,값.jsonl[+목록,값…] … --out 결과.json"""
import argparse, hashlib, json
import numpy as np

MAIN = ['empty', 'text_max', 'color_n', 'subj_dE', 'edge']
MORE = 'subj_area subj_x subj_y subj_n subj_dL subj_clear weight_x weight_y sym_lr aspect empty_big text_area text_n text_ratio text_sizes text_y text_contrast title_clutter title_small color_1 hue_gap accent accent_dC accent_cluster L_mean L_sd C_mean C_p95 gray dark light warm cool line_h line_v line_diag flat'.split()


def load(spec):
    P = {}
    for part in spec.split('+'):
        lp, vp = part.split(','); V = {}
        for v in map(json.loads, open(vp, encoding='utf-8')):
            if 'error' not in v: V.setdefault(v['id'], v)  # 작품마다 첫 그림
        for q in map(json.loads, open(lp, encoding='utf-8')):
            if q['id'] in V: P.setdefault(q['pair'], {})[q['side']] = (q, V[q['id']])
    return {k: v for k, v in P.items() if len(v) == 2}


def flip(d, n=20000, seed=7):
    d = d[np.isfinite(d)]
    if len(d) < 30: return None
    r = np.random.default_rng(seed); t = abs(d.mean()); c = 0
    for _ in range(n // 1000): c += (np.abs((r.integers(0, 2, (1000, len(d)), dtype=np.int8) * 2 - 1) @ d / len(d)) >= t - 1e-12).sum()
    return (c + 1) / (n + 1)


def holm(p):
    p = np.array([1 if x is None else x for x in p], float); o = p.argsort(); q = np.empty(len(p)); m = 0
    for i, j in enumerate(o): m = max(m, (len(p) - i) * p[j]); q[j] = min(1, m)
    return q


def bh(p):
    p = np.array([1 if x is None else x for x in p], float); o = p.argsort()[::-1]; q = np.empty(len(p)); m = 1
    for i, j in enumerate(o): m = min(m, p[j] * len(p) / (len(p) - i)); q[j] = m
    return q


def run(P):
    ks = sorted(P); half = np.array([int(hashlib.md5(('half' + k).encode()).hexdigest(), 16) % 2 for k in ks]); T = {}
    for f in MAIN + MORE:
        g = lambda s: np.array([(lambda v: 0 if v is None and f in ('text_max', 'text_area') else np.nan if v is None else v)(P[k][s][1].get(f)) for k in ks], float)
        a, b = g('인기'), g('평범'); al = np.concatenate([a, b]); sd = np.nanstd(al); mid = np.nanmedian(al)
        for nm, x in ((f, (a - b) / sd if sd else a * np.nan), (f + '|', (np.abs(a - mid) - np.abs(b - mid)) / sd if sd else a * np.nan)):
            e = {'main': f in MAIN and nm == f, 'n': int(np.isfinite(x).sum()), 'hot': round(float(np.nanmedian(a)), 3), 'plain': round(float(np.nanmedian(b)), 3)}
            for h, w in ((0, 'A'), (1, 'B')):
                d = x[half == h]; e['p' + w] = flip(d); e['d' + w] = round(float(np.nanmean(d)), 3) if np.isfinite(d).any() else None
            y = x[np.isfinite(x)]; se = y.std(ddof=1) / len(y) ** .5 if len(y) > 2 else np.nan; e['d'] = round(float(y.mean()), 3); e['ci'] = [round(float(y.mean() - 1.96 * se), 3), round(float(y.mean() + 1.96 * se), 3)]; T[nm] = e
    m = [k for k in T if T[k]['main']]; o = [k for k in T if not T[k]['main']]
    for ks2, fa, la in ((m, holm, .05), (o, bh, .1)):
        qa = fa([T[k]['pA'] for k in ks2]); cand = [k for k, q in zip(ks2, qa) if q < la]; qb = dict(zip(cand, holm([T[k]['pB'] for k in cand])))
        for k, q in zip(ks2, qa): T[k]['qA'] = round(float(q), 4); T[k]['qB'] = round(float(qb[k]), 4) if k in qb else None; T[k]['ok'] = bool(k in qb and qb[k] < .05 and T[k]['dA'] * T[k]['dB'] > 0)
    return {'pairs': len(ks), 'A': int((half == 0).sum()), 'B': int((half == 1).sum()), 'values': T}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('sets', nargs='+'); p.add_argument('--out', required=True); a = p.parse_args(); R = {}
    for s in a.sets:
        n, spec = s.split('=', 1); R[n] = run(load(spec)); print(n, R[n]['pairs'], [k for k, v in R[n]['values'].items() if v['ok']], flush=True)
    with open(a.out, 'w', encoding='utf-8') as f: json.dump(R, f, ensure_ascii=False, indent=1)
