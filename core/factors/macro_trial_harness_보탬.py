"""핵심 매크로 후보 시험 하네스(O-hq-핵심매크로-보탬, 2026-12-03) — 사전등록 잣대 그대로. 분석용(pandas) — 서버 작업 아님. MT 폴더에 야후·FRED 사본을 받아 두고 돌림."""
import json, sys, os, glob
import numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/seoks/scripts')
import liq2
liq2.START = '2007-01-01'
MT = '/tmp/claude-0/mt'
def px(sym, col='c'):
    d = json.load(open(f"{MT}/px/{sym.replace('^','_').replace('=','_')}.json"))
    idx = pd.to_datetime(d['t'], unit='s').normalize()
    s = pd.Series(d[col] if d.get(col) else d['c'], index=idx, dtype=float)
    return s[~s.index.duplicated(keep='last')].dropna()
def fred(sid):
    df = pd.read_csv(f"{MT}/fred/{sid}.csv", na_values=['.'])
    return pd.Series(df.iloc[:, 1].values, index=pd.to_datetime(df.iloc[:, 0]), dtype=float).dropna()
F = {k: fred(k) for k in liq2.SERIES}
SPX, NDX = px('^GSPC'), px('^NDX')
TD = SPX.index[SPX.index >= '2008-01-01']
END = TD[-1] + pd.Timedelta(days=8)
BIDX = pd.bdate_range(liq2.START, END)
BASE = liq2.raw_changes(F, end=END)            # bdate index, 부호 맞춘 6열
def rp(x): return x.rolling(liq2.WIN, min_periods=liq2.MINP).rank(pct=True) * 100
def on_b(s, lag=1): return liq2._at(s, BIDX, lag)
def chg(sb, h=60, pct=False):
    return (sb / sb.shift(h) - 1) * 100 if pct else (sb - sb.shift(h))
def pick(x, d): return x.reindex(x.index.union(d)).ffill(limit=3).reindex(d)
def lq_of(cols):
    p = cols.apply(rp)
    need = 4 if cols.shape[1] <= 6 else 5
    m = p.mean(axis=1).where(p.notna().sum(axis=1) >= need)
    return 1 + 4 * rp(m) / 100
FWD = {}
for nm, s in (('spx', SPX), ('ndx', NDX)):
    for h in (20, 60):
        FWD[f'{nm}{h}'] = (s.shift(-h) / s - 1)
PAST5 = {'spx': SPX / SPX.shift(5) - 1, 'ndx': NDX / NDX.shift(5) - 1}
def sp(a, b, start=None, end=None):
    df = pd.concat([a, b], axis=1).dropna()
    if start: df = df[df.index >= start]
    if end: df = df[df.index <= end]
    return (round(float(df.iloc[:, 0].corr(df.iloc[:, 1], method='spearman')), 4), len(df)) if len(df) > 30 else (None, len(df))
SER = json.load(open('/home/claude/seoks/data/series.json'))
SD = pd.to_datetime(SER['dates'])
TC = pd.Series(SER['cols']['tc'], index=SD, dtype=float)
def wind(lq):
    l = pick(lq, SD)
    return (0.6 * (5 - TC) / 4 * 100 + 0.4 * (l - 1) / 4 * 100).clip(0, 100)
CUR = '2023-09-21'
def lastfwd_dates(k):
    f = FWD[k].dropna(); return f.index
def axis_stats(lq):
    l = pick(lq, TD)
    out = {}
    for k in FWD:
        out[f'{k}_장기'] = sp(l, FWD[k])[0]
        out[f'{k}_현행'] = sp(l, FWD[k], CUR)[0]
    out['축60_2009~평균'] = round(np.mean([out['spx60_장기'], out['ndx60_장기']]), 4)
    w = wind(lq)
    out['풍향계_spx60_현행'] = sp(w, pick(FWD['spx60'], SD), CUR)[0]
    out['풍향계_spx20_현행'] = sp(w, pick(FWD['spx20'], SD), CUR)[0]
    d = l.diff().abs(); out['하루움직임'] = round(float(d[d.index >= CUR].mean()), 3)
    out['시작'] = str(l.dropna().index[0].date())
    return out
def cand_stats(cb):
    """cb: bdate 부호 맞춘 원값 → 3년 백분위 → 잣대 1·3·4."""
    p = pick(rp(cb), TD)
    r = {}
    for k in FWD:
        r[f'{k}_장기'] = sp(p, FWD[k])[0]; r[f'{k}_현행'] = sp(p, FWD[k], CUR)[0]
    eight = [r[f'{k}_{z}'] for k in FWD for z in ('장기', '현행')]
    r['잣대1_방향'] = all(x is not None and x >= 0 for x in eight)
    same = max(abs(sp(p, PAST5[n])[0] or 0) for n in ('spx', 'ndx'))
    longavg = np.mean([r[f'{k}_장기'] for k in FWD])
    r['같은주_최대'] = round(same, 4); r['장기앞날_평균'] = round(float(longavg), 4)
    r['잣대3_잡음'] = not (same >= 0.25 and longavg < 0.05)
    last = FWD['spx60'].dropna().index[-130:]
    r26 = [sp(p, FWD[k], last[0], last[-1])[0] for k in ('spx60', 'ndx60')]
    r['최근26주_spx60'], r['최근26주_ndx60'] = r26
    r['잣대4_확인'] = not all(x is not None and x < -0.30 for x in r26)
    r['통과_1·3·4'] = r['잣대1_방향'] and r['잣대3_잡음'] and r['잣대4_확인']
    r['시작'] = str(p.dropna().index[0].date()) if p.notna().any() else None
    return r
