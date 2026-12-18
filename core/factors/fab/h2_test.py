"""H2 — 준비도(C0)가 꼭지 점수에 없는 급락 정보를 더하나 (prereg.md 6절)."""
import json, os
import numpy as np, pandas as pd
OUT = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(OUT, '..', '..', '..'))
import sys; sys.path.insert(0, OUT)
E = json.load(open(os.path.join(ROOT, 'chart', 'db', 'turnpts', 'exposure_hist.json')))
eh = pd.DataFrame(E['rows'], columns=E['cols']); eh['date'] = pd.to_datetime(eh['주 마지막 거래일'])
S = pd.read_csv(os.path.join(OUT, 'market_series.csv'), parse_dates=['date']).set_index('date')
d = json.load(open(os.path.join(ROOT, 'stock', 'data', 'px', 'SPY.json')))
idx = pd.Timestamp(str(d['d0'])) + pd.to_timedelta(np.concatenate([[0], np.cumsum(d['dd'])]), unit='D')
spy = pd.Series(d['c'], index=idx)
dd = (spy.rolling(20).min().shift(-20) / spy - 1 <= -0.05).astype(float); dd[spy.shift(-20).isna()] = np.nan
df = eh.set_index('date')[['꼭지 점수']].join(S[['C0']], how='left').join(dd.rename('dd5'), how='left').dropna()
df = df.iloc[::4]   # 4주 간격 — 겹침 없앰
def ols(X, y):
    X = np.column_stack([np.ones(len(X)), X]); b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); V = XtXi @ (X.T * e**2) @ X @ XtXi
    return b, b / np.sqrt(np.diag(V))
def auc(s, y):
    s, y = np.asarray(s), np.asarray(y); r = pd.Series(s).rank().values; n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
TR = df.index < '2017-01-01'; TE = ~TR
out = {'n_학습': int(TR.sum()), 'n_시험': int(TE.sum())}
for nm, m in (('학습', TR), ('시험', TE)):
    b, t = ols(df.loc[m, ['꼭지 점수', 'C0']].values, df.loc[m, 'dd5'].values)
    out[nm] = {'b_꼭지': round(b[1], 5), 't_꼭지': round(t[1], 2), 'b_C0': round(b[2], 5), 't_C0': round(t[2], 2)}
b, _ = ols(df.loc[TR, ['꼭지 점수', 'C0']].values, df.loc[TR, 'dd5'].values)
p_both = b[0] + df['꼭지 점수'] * b[1] + df['C0'] * b[2]
y = df.loc[TE, 'dd5'].values
out['AUC_시험_꼭지만'] = round(auc(df.loc[TE, '꼭지 점수'], y), 4)
out['AUC_시험_둘'] = round(auc(p_both[TE], y), 4)
q_top = lambda s: y[(s >= np.quantile(s, 0.8))].mean()
out['맨위20_급락_꼭지만'] = round(q_top(df.loc[TE, '꼭지 점수'].values) * 100, 1)
out['맨위20_급락_둘'] = round(q_top(p_both[TE].values) * 100, 1)
out['평소_급락_시험'] = round(y.mean() * 100, 1)
out['계수_학습'] = [round(x, 5) for x in b]
ok1 = out['학습']['t_C0'] <= -2 and out['시험']['t_C0'] <= -2
ok2 = out['AUC_시험_둘'] - out['AUC_시험_꼭지만'] >= 0.02
ok3 = out['맨위20_급락_둘'] >= out['맨위20_급락_꼭지만']
out['판정'] = {'1_C0음수유의': ok1, '2_AUC+0.02': ok2, '3_맨위20': ok3, '결론': '통과' if ok1 and ok2 and ok3 else '실패'}
json.dump(out, open(os.path.join(OUT, 'h2_result.json'), 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print(json.dumps(out, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))
