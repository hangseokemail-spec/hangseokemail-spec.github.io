"""FTD 시험 — prereg.md 7절. 깃허브 Actions(core/heavy fab_ftd)에서 야후 일봉으로."""
import json, os, sys
import numpy as np, pandas as pd
OUT = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'chart', 'tools')); sys.path.insert(0, os.path.join(ROOT, 'core', 'data'))
from minervini import ftd_frame
import prices

def get(t):
    rows, _ = prices.yahoo_daily(t, __import__('datetime').date(2003, 1, 1))
    df = pd.DataFrame(rows); df['date'] = pd.to_datetime(df['date']); df = df.set_index('date').sort_index()
    for k in ('open', 'high', 'low', 'close', 'volume'):
        df[k] = pd.to_numeric(df[k], errors='coerce')
    return df.dropna(subset=['close', 'low'])

D = {t: get(t) for t in ('SPY', 'QQQ', '^GSPC', '^IXIC')}
idx = D['SPY'].index
def pair(a, b):
    fa = ftd_frame(D[a].reindex(idx).ffill()); fb = ftd_frame(D[b].reindex(idx).ffill())
    use = fb.ftd_ago.fillna(99) < fa.ftd_ago.fillna(99)
    return fa.where(~use, fb)
spy = D['SPY']['close']; ma200 = spy.rolling(200).mean()
f60 = spy.shift(-60) / spy - 1
S = pd.read_csv(os.path.join(OUT, 'market_series.csv'), parse_dates=['date']).set_index('date')['C0'].reindex(idx).ffill(limit=3)
res = {'검정수': 8, '끝': str(idx[-1].date())}
for nm, (a, b) in (('V1_ETF', ('SPY', 'QQQ')), ('V2_지수', ('^GSPC', '^IXIC'))):
    F = pair(a, b)
    ev = F.index[(F.ftd_ago == 0) & (F.index >= '2005-01-01')]
    rows = []
    for d in ev:
        i = idx.get_loc(d)
        if i + 60 >= len(idx):
            continue
        failed = bool(F.ftd_failed.iloc[min(i + 25, len(idx) - 1)] == 1) if not np.isnan(F.ftd_failed.iloc[min(i + 25, len(idx) - 1)]) else None
        if failed is None:   # 25일 안에 다음 사건으로 갈렸으면 그날까지
            failed = bool((F.ftd_failed.iloc[i:i + 26] == 1).any())
        r60 = float(f60.iloc[i])
        c0a, c0b = S.iloc[i], S.iloc[i + 10] if i + 10 < len(idx) else np.nan
        rows.append({'date': str(d.date()), 'day_no': int(F.ftd_no.iloc[i]), 'below200': bool(spy.iloc[i] < ma200.iloc[i]),
                     'failed25': failed, 'r60': round(r60 * 100, 2), 'success': (not failed) and r60 > 0,
                     'c0_up10': (None if (np.isnan(c0a) or np.isnan(c0b)) else bool(c0b > c0a)),
                     'r60_from10': (round(float(spy.iloc[i + 70] / spy.iloc[i + 10] - 1) * 100, 2) if i + 70 < len(idx) else None)})
    E = pd.DataFrame(rows)
    b200 = E[E.below200 & E.success]
    late = E[E.day_no >= 11]
    res[nm] = {'사건': len(E), '성공률': round(E.success.mean() * 100, 1), '60일평균': round(E.r60.mean(), 2),
               '200일선아래_성공_n일차_중앙값': (float(b200.day_no.median()) if len(b200) else None), '200일선아래_성공수': len(b200),
               '늦은FTD(11일차+)_사건': len(late), '늦은FTD_성공률': (round(late.success.mean() * 100, 1) if len(late) else None),
               '사건목록': rows}
    up = E[E.c0_up10 == True].dropna(subset=['r60_from10']); dn = E[E.c0_up10 == False].dropna(subset=['r60_from10'])
    if len(up) >= 3 and len(dn) >= 3:
        diff = up.r60_from10.mean() - dn.r60_from10.mean()
        t = diff / np.sqrt(up.r60_from10.var(ddof=1) / len(up) + dn.r60_from10.var(ddof=1) / len(dn))
        res[nm]['T3'] = {'오름_n': len(up), '안오름_n': len(dn), '차이%p': round(diff, 2), 't': round(float(t), 2),
                         '실패율_오름': round(up.failed25.mean() * 100, 1), '실패율_안오름': round(dn.failed25.mean() * 100, 1),
                         '통과': bool(diff >= 2 and t >= 2 and up.failed25.mean() < dn.failed25.mean())}
    last = F.iloc[-1]
    res[nm]['오늘'] = {k: (None if pd.isna(last[k]) else float(last[k])) for k in F.columns}
v1, v2 = res['V1_ETF']['성공률'], res['V2_지수']['성공률']
res['T2_기본판'] = 'V1_ETF' if v1 - v2 >= 5 else 'V2_지수'
json.dump(res, open(os.path.join(OUT, 'ftd_result.json'), 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('끝')
