#!/usr/bin/env python3
"""풍향계 지표 점수와 뜻 맞추기 시험 — 사전등록 core/factors/scout/20261211-풍향계-판정맞추기.md 1절 그대로 (B 실행기 12/11).

    python3 core/factors/scout/wind_match_20261211.py <seoks 저장소 경로> [--json 결과.json]
seoks scripts/weights.py(composite·wind_parts)를 그대로 불러 점수표만 바꿔 다시 계산한다. 코드·토큰 0.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

SEOKS = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else '.'
sys.path.insert(0, os.path.join(SEOKS, 'scripts'))
import weights as WM  # noqa: E402

H = 20
RNG = np.random.default_rng(20261211)


def s_lo(v, cuts):   # seoks collect.py와 같은 꼴: 작을수록 높은 점수
    if pd.isna(v):
        return np.nan
    for sc, c in zip((5, 4, 3, 2), cuts):
        if v < c:
            return sc
    return 1


def load():
    d = json.load(open(os.path.join(SEOKS, 'data', 'series.json')))
    df = pd.DataFrame(d['cols'], index=pd.to_datetime(d['dates']))
    return df.apply(pd.to_numeric, errors='coerce')


def scores(df):
    return df[[c for c in df.columns if c.startswith(('s_tc_', 's_lq_'))]].copy()


def cand_A(df, S):
    chg = (df['tc_hy'] - df['tc_hy'].shift(63)) * 100   # bp
    cut = np.where(chg >= 100, 2, np.where(chg >= 50, 1, 0))
    cut = pd.Series(cut, index=df.index).where(chg.notna(), 0)
    for k in ('s_tc_hy', 's_lq_hy'):
        S[k] = (S[k] - cut).clip(lower=1).where(S[k].notna())
    return S


def cand_B(df, S):
    r1 = df['spx'].pct_change() * 100
    flip = r1 < -0.5
    S['s_lq_vol'] = S['s_lq_vol'].where(~flip, 6 - S['s_lq_vol'])
    return S


def cand_C(df, S):
    S['s_tc_vix'] = df['tc_vix'].map(lambda v: s_lo(v, (15, 18, 23, 30)))
    return S


def cand_D(df, S):
    chg = df['tc_margin'] - df['tc_margin'].shift(63)
    cut = (chg < -10).astype(int)
    for k in ('s_tc_margin', 's_lq_margin'):
        S[k] = (S[k] - cut).clip(lower=1).where(S[k].notna())
    return S


def wind(df, S, old=False):
    comp = WM.composite(S)
    lq = comp['lq'] if old else df['lq2']
    w, _, _, _ = WM.wind_parts(comp['tc'], lq)
    return w


def targets(df):
    c = df['spx']
    fwd = c.shift(-H) / c - 1
    mn = pd.concat([c.shift(-k) for k in range(1, H + 1)], axis=1).min(axis=1)
    dd5 = ((mn / c - 1) <= -0.05).astype(float).where(c.shift(-H).notna())
    return fwd, dd5


def stats(w, fwd, dd5):
    m = w.notna() & fwd.notna()
    w, fwd, dd5 = w[m], fwd[m], dd5[m]
    n = len(w)
    half = n // 2
    rho = lambda a, b: float(a.corr(b, method='spearman'))  # noqa: E731
    q = pd.qcut(w.rank(method='first'), 5, labels=False)
    means = fwd.groupby(q).mean()
    dds = dd5.groupby(q).mean()
    return {'n': n, 'from': str(w.index[0].date()), 'to': str(w.index[-1].date()),
            'rho': rho(w, fwd), 'rho_h1': rho(w.iloc[:half], fwd.iloc[:half]), 'rho_h2': rho(w.iloc[half:], fwd.iloc[half:]),
            'dd_sep': float(dds.iloc[0] - dds.iloc[-1]), 'mono': float(pd.Series(range(5)).corr(means.reset_index(drop=True), method='spearman')),
            'q_mean': [round(float(x) * 100, 2) for x in means], 'q_dd5': [round(float(x) * 100, 1) for x in dds]}, m


def boot(wb, wc, fwd, m, nb=1000):
    idx = np.where(m.to_numpy())[0]
    a, b, f = wb.to_numpy()[idx], wc.to_numpy()[idx], fwd.to_numpy()[idx]
    n = len(idx)
    nblk = int(np.ceil(n / H))
    good = 0
    for _ in range(nb):
        st = RNG.integers(0, n - H, nblk)
        ii = np.concatenate([np.arange(s, s + H) for s in st])[:n]
        ra = pd.Series(a[ii]).corr(pd.Series(f[ii]), method='spearman')
        rb = pd.Series(b[ii]).corr(pd.Series(f[ii]), method='spearman')
        good += rb - ra > 0
    return good / nb


def judge(base, c, share):
    d = c['rho'] - base['rho']
    g1 = d >= 0.02 and (c['rho_h1'] - base['rho_h1']) > 0 and (c['rho_h2'] - base['rho_h2']) > 0
    g2 = c['dd_sep'] >= base['dd_sep'] - 0.01
    g3 = c['mono'] >= base['mono'] or c['mono'] >= 0.6
    g4 = share >= 0.7
    return {'d_rho': round(d, 4), 'd_h1': round(c['rho_h1'] - base['rho_h1'], 4), 'd_h2': round(c['rho_h2'] - base['rho_h2'], 4),
            'boot_share': round(share, 3), 'gates': [bool(g1), bool(g2), bool(g3), bool(g4)], 'pass': bool(g1 and g2 and g3 and g4)}


def main():
    df = load()
    fwd, dd5 = targets(df)
    out = {'seoks': os.popen(f'git -C "{SEOKS}" log -1 --format=%h').read().strip(), 'h': H, 'official': {}, 'shadow_old': {}}
    S0 = scores(df)
    for tag, old, cands in (('official', False, {'A': cand_A, 'C': cand_C, 'D': cand_D, 'ACD': None}),
                            ('shadow_old', True, {'A': cand_A, 'B': cand_B, 'C': cand_C, 'D': cand_D, 'ABCD': None})):
        wb = wind(df, S0.copy(), old)
        base, m = stats(wb, fwd, dd5)
        out[tag]['base'] = base
        for k, f in cands.items():
            S = S0.copy()
            for fn in ([f] if f else [cands[x] for x in k]):
                S = fn(df, S)
            wc = wind(df, S, old)
            st, _ = stats(wc, fwd, dd5)
            st['last'] = [round(float(x), 1) for x in wc.dropna().iloc[-3:]]
            st['judge'] = judge(base, st, boot(wb, wc, fwd, m & wc.notna()))
            out[tag][k] = st
        out[tag]['base']['last'] = [round(float(x), 1) for x in wb.dropna().iloc[-3:]]
    js = json.dumps(out, ensure_ascii=False, indent=1)
    if '--json' in sys.argv:
        open(sys.argv[sys.argv.index('--json') + 1], 'w').write(js + '\n')
    print(js)


if __name__ == '__main__':
    main()
