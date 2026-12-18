"""BofA 글로벌 폭 규칙 재현 — prereg.md. 깃허브 Actions(core/heavy breadth_rule)."""
import json, os, sys, datetime as dt
import numpy as np, pandas as pd
OUT = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))
import prices
C = ['EWJ','EWG','EWU','EWQ','EWL','EWP','EWI','EWD','EWN','EWK','EWO','EWA','EWC','EWH','EWS','EWM','EWT','EWY','EWZ','EWW','EZA','FXI','INDA','TUR','EIS','EPOL','THD','EIDO','EPHE','ECH','EPU','ENZL','EDEN','NORW','EIRL','GREK','KSA','SPY']
px = {}
for t in C:
    try:
        rows, _ = prices.yahoo_daily(t, dt.date(1999, 1, 1))
        s = pd.Series({pd.Timestamp(r['date']): (r.get('adjclose') or r['close']) for r in rows}, dtype=float)
        if len(s) > 300: px[t] = s
    except Exception as e:
        print('못 받음', t)
P = pd.DataFrame(px).sort_index().ffill(limit=5)
m50, m200 = P.rolling(50).mean(), P.rolling(200).mean()
ok = P.notna() & m200.notna()
n = ok.sum(axis=1)
B = ((P < m50) & (P < m200) & ok).sum(axis=1) / n
A = ((P > m50) & (P > m200) & ok).sum(axis=1) / n
D = pd.DataFrame({'n': n, 'B': B, 'A': A, 'net': B - A})
D = D[(D.n >= 15) & (D.index >= '2001-01-01')]
spy = P['SPY'].reindex(D.index)
ew = (P.pct_change(fill_method=None).where(ok).mean(axis=1).fillna(0) + 1).cumprod().reindex(D.index)
def fwd(s, h): return s.shift(-h) / s - 1
F = {'spy20': fwd(spy, 20), 'spy60': fwd(spy, 60), 'ew20': fwd(ew, 20), 'ew60': fwd(ew, 60),
     'spy_mdd20': spy.rolling(20).min().shift(-20) / spy - 1}
res = {'나라수_최근': int(D.n.iloc[-1]), '끝': str(D.index[-1].date()), '오늘': {k: round(float(D[k].iloc[-1]), 3) for k in ('B', 'A', 'net')},
       '기준선': {k: round(float(v.mean() * 100), 2) for k, v in F.items()}, '기준선_적중20': round(float((F['spy20'] > 0).mean() * 100), 1)}
for nm, sig in (('S1_B88', D.B >= 0.88), ('S2_net88', D.net >= 0.88)):
    on = sig.values; ev = []
    for i in range(len(on)):
        if on[i] and not on[max(0, i - 20):i].any():
            ev.append(D.index[i])
    rows = []
    for d in ev:
        r = {'date': str(d.date()), 'B': round(float(D.B[d]), 3), 'net': round(float(D.net[d]), 3)}
        for k, v in F.items():
            r[k] = None if pd.isna(v[d]) else round(float(v[d]) * 100, 2)
        rows.append(r)
    E = pd.DataFrame(rows); done = E.dropna(subset=['spy20'])
    x = done.spy20; base = F['spy20'].dropna() * 100
    t = (x.mean() - base.mean()) / np.sqrt(x.var(ddof=1) / len(x) + base.var(ddof=1) / len(base)) if len(x) > 2 else None
    res[nm] = {'사건': len(E), '채점가능': len(done), 'spy20_적중%': round(float((x > 0).mean() * 100), 1), 'spy20_평균': round(float(x.mean()), 2),
               'ew20_적중%': round(float((done.ew20 > 0).mean() * 100), 1), 'ew20_평균': round(float(done.ew20.mean()), 2),
               'spy60_평균': round(float(done.spy60.dropna().mean()), 2), 'spy_mdd20_평균': round(float(done.spy_mdd20.mean()), 2),
               't_vs기준': None if t is None else round(float(t), 2), '사건목록': rows}
pick = 'S2_net88' if abs(res['S2_net88']['사건'] - 24) < abs(res['S1_B88']['사건'] - 24) and res['S2_net88']['채점가능'] >= 8 else 'S1_B88'
R = res[pick]
res['판정'] = {'고른판': pick, '①적중70': R['spy20_적중%'] >= 70, '②평균+2': (R['spy20_평균'] - res['기준선']['spy20']) >= 2,
              '③t2': (R['t_vs기준'] or 0) >= 2}
res['판정']['결론'] = '올림' if all(res['판정'][k] for k in ('①적중70', '②평균+2', '③t2')) else '사실 숫자만'
D.round(3).to_csv(os.path.join(OUT, 'series.csv'), index_label='date')
json.dump(res, open(os.path.join(OUT, 'result.json'), 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('끝')
