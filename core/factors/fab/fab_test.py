"""석스 Fab·주도주 준비도 시험 — 사전 등록 core/factors/fab/prereg.md 그대로.
실행: python3 core/factors/fab/fab_test.py  → core/factors/fab/result.json, today.json
"""
import json, os, itertools, glob
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(20261219)


def load_px(t):
    d = json.load(open(os.path.join(ROOT, 'stock', 'data', 'px', t + '.json')))
    d0 = pd.Timestamp(str(d['d0']))
    days = np.concatenate([[0], np.cumsum(d['dd'])])
    idx = d0 + pd.to_timedelta(days, unit='D')
    return pd.Series(d['c'], index=idx, dtype=float)


U = json.load(open(os.path.join(ROOT, 'stock', 'data', 'universe.json')))['items']
tick = [x['k'] for x in U if x.get('m') == 'US' and x.get('t') == 'stock'
        and os.path.exists(os.path.join(ROOT, 'stock', 'data', 'px', x['k'] + '.json'))]
spy, qqq = load_px('SPY'), load_px('QQQ')
cal = spy.index[spy.index >= '2003-01-01']
C = pd.DataFrame({t: load_px(t) for t in tick}).reindex(cal).ffill(limit=5)
C = C.loc[:, C.notna().sum() > 300]
print('종목', C.shape[1], '날', len(cal))

# ---------- 실적(공개일 기준) ----------
F = json.load(open(os.path.join(ROOT, 'stock', 'data', 'fund', 'US_STOCK.json')))
fl = F['fields']; iE, iF, iR, iEPS = fl.index('end'), fl.index('filed'), fl.index('rev'), fl.index('eps')
gr = pd.DataFrame(np.nan, index=cal, columns=C.columns); ge = gr.copy(); acc = gr.copy()
for t, v in F['t'].items():
    if t not in C.columns:
        continue
    q = sorted([r for r in v['q'] if r[iE] and r[iF]], key=lambda r: r[iE])
    by_end = {r[iE]: r for r in q}
    ends = [pd.Timestamp(str(r[iE])) for r in q]
    rows = []
    for k, r in enumerate(q):
        e = ends[k]
        prev = [q[j] for j in range(k) if 340 <= (e - ends[j]).days <= 390]
        if not prev:
            continue
        p = prev[-1]
        g_r = (r[iR] / p[iR] - 1) if (r[iR] and p[iR] and p[iR] > 0) else np.nan
        g_e = ((r[iEPS] - p[iEPS]) / abs(p[iEPS])) if (r[iEPS] is not None and p[iEPS] not in (None, 0)) else np.nan
        rows.append((pd.Timestamp(str(r[iF])), e, g_r, g_e))
    if not rows:
        continue
    df = pd.DataFrame(rows, columns=['filed', 'end', 'gr', 'ge']).sort_values('end')
    df['acc'] = df['gr'].diff()
    df = df.sort_values('filed').drop_duplicates('filed', keep='last').set_index('filed')
    for col, M in (('gr', gr), ('ge', ge), ('acc', acc)):
        s = df[col].reindex(cal.union(df.index)).ffill(limit=None).reindex(cal)
        # 공시 뒤 200일 넘게 새 분기가 없으면 버림
        last = pd.Series(df.index, index=df.index).reindex(cal.union(df.index)).ffill().reindex(cal)
        s[(pd.Series(cal, index=cal) - last).dt.days > 200] = np.nan
        M[t] = s.values

# ---------- 종목 칸 ----------
ma50, ma150, ma200 = C.rolling(50).mean(), C.rolling(150).mean(), C.rolling(200).mean()
hi, lo = C.rolling(252).max(), C.rolling(252).min()
valid = C.notna() & C.shift(252).notna()
r = lambda n: C / C.shift(n) - 1
rpr_raw = 0.4 * r(63) + 0.2 * r(126) + 0.2 * r(189) + 0.2 * r(252)
pct = lambda X: X.where(valid).rank(axis=1, pct=True) * 98 + 1
RPR = pct(rpr_raw)
conds = [(C > ma150) & (C > ma200), ma150 > ma200, ma200 > ma200.shift(21), (ma50 > ma150) & (ma50 > ma200),
         C > ma50, C >= 1.3 * lo, C >= 0.75 * hi, RPR >= 70]
TPRn = sum(c.astype(int) for c in conds).where(valid)
TT = (TPRn == 8)
tight = (C.rolling(10).max() - C.rolling(10).min()) / (C.rolling(60).max() - C.rolling(60).min())
ext = C / ma50 - 1
ESR = ((pct(gr).fillna(50) + pct(ge).fillna(50) + pct(acc).fillna(50)) / 3).where(valid)
VCP = pct(1 - tight)
BR = pct(-(ext - 0.03).abs())
TPR = TPRn / 8 * 98 + 1
parts = {'TPR': TPR, 'RPR': RPR, 'ESR': ESR, 'VCP': VCP, 'BR': BR}

# 앞날 초과수익(종목 60일, SPY 대비)
spyc = spy.reindex(cal)
fwd60 = C.shift(-60) / C - 1
fwd60x = fwd60.sub(spyc.shift(-60) / spyc - 1, axis=0)

mdays = cal[(cal >= '2005-01-01')][::21]
def ic_series(S, days):
    out = []
    for d in days:
        a, b = S.loc[d], fwd60x.loc[d]
        m = a.notna() & b.notna()
        if m.sum() >= 30:
            out.append(pd.Series(a[m]).rank().corr(pd.Series(b[m]).rank()))
    return np.array(out)
tr_days = mdays[mdays < '2017-01-01']; te_days = mdays[(mdays >= '2017-01-01')]
te_days = te_days[te_days <= cal[-61]]

def sf(w):
    tot = sum(w.values())
    return sum(parts[k] * v for k, v in w.items() if v) / tot

W0 = {'TPR': .25, 'RPR': .25, 'ESR': .20, 'VCP': .15, 'BR': .15}
best = None
names = list(parts)
# 학습 IC를 칸별로 미리 계산하면 조합은 점수 순위가 달라 다시 계산해야 함 — 242개 그대로 계산
for ws in itertools.product([0, 1, 2], repeat=5):
    if not any(ws):
        continue
    w = dict(zip(names, ws))
    ic = ic_series(sf(w), tr_days).mean()
    key = (ic, -sum(1 for x in ws if x))
    if best is None or key > best[0]:
        best = (key, w)
W1 = best[1]
stock_res = {}
for nm, w in (('SF0', W0), ('SF1', W1)):
    S = sf(w)
    a, b = ic_series(S, tr_days), ic_series(S, te_days)
    stock_res[nm] = {'w': w, 'train_ic60': round(a.mean(), 4), 'train_t': round(a.mean() / a.std(ddof=1) * np.sqrt(len(a)), 2),
                     'test_ic60': round(b.mean(), 4), 'test_t': round(b.mean() / b.std(ddof=1) * np.sqrt(len(b)), 2), 'test_n': len(b)}
for k in names:
    b = ic_series(parts[k], te_days); a = ic_series(parts[k], tr_days)
    stock_res['칸_' + k] = {'train_ic60': round(a.mean(), 4), 'test_ic60': round(b.mean(), 4), 'test_t': round(b.mean() / b.std(ddof=1) * np.sqrt(len(b)), 2)}
print(json.dumps(stock_res, ensure_ascii=False))

# ---------- 시장 집계 ----------
n = valid.sum(axis=1)
share = lambda X: (X & valid).sum(axis=1) / n
M = pd.DataFrame(index=cal)
M['M1'] = share(TT)
M['M2'] = share((C > ma50) & (C > ma200))
setup = TT & (tight <= 0.40) & (C >= 0.90 * hi) & (ext <= 0.10)
M['M3'] = share(setup)
M['M3n'] = (setup & valid).sum(axis=1)
newhi = (C >= hi) & valid
recent = newhi.shift(5).rolling(16).max().fillna(0).astype(bool)   # t−20~t−5
hi_at = hi.shift(5)
hold = recent & (C >= 0.95 * hi_at) & (C > ma50)
cnt = (recent & valid).sum(axis=1)
M['M4'] = ((hold & valid).sum(axis=1) / cnt).where(cnt >= 5)
hasf = ge.notna() & gr.notna() & valid
M['M5'] = (TT & hasf & (ge >= 0.20) & (gr >= 0.10)).sum(axis=1) / hasf.sum(axis=1)
top = RPR >= RPR.quantile(0.8, axis=1).values[:, None]
M['M6'] = ((top & (C > ma50) & valid).sum(axis=1) / (top & valid).sum(axis=1))
M = M[n >= 60]
comp = ['M1', 'M2', 'M3', 'M4', 'M5', 'M6']
pc3 = lambda s: s.rolling(756, min_periods=252).apply(lambda x: (x[-1] > x[:-1]).mean() * 100 + 0 if not np.isnan(x[-1]) else np.nan, raw=True)
P = pd.DataFrame({k: pc3(M[k]) for k in comp})

def compose(w):
    tot = sum(w.values())
    s = sum(P[k].fillna(50) * v for k, v in w.items() if v) / tot
    return pc3(s)

# 앞날
idx = P.index
def fwd(px, h):
    p = px.reindex(cal)
    return (p.shift(-h) / p - 1).reindex(idx)
Y = {'spy20': fwd(spy, 20), 'spy60': fwd(spy, 60), 'qqq20': fwd(qqq, 20), 'qqq60': fwd(qqq, 60)}
sp = spy.reindex(cal)
dd = (sp.rolling(20).min().shift(-20) / sp - 1 <= -0.05).astype(float)
dd[sp.shift(-20).isna()] = np.nan
Y['dd5'] = dd.reindex(idx)

TR = (idx >= '2005-01-01') & (idx < '2017-01-01'); TE = idx >= '2017-01-01'; CU = idx >= '2023-09-21'
def sp_corr(x, y, m):
    d = pd.DataFrame({'x': x[m], 'y': y[m]}).dropna()
    return round(d['x'].rank().corr(d['y'].rank()), 4) if len(d) > 30 else None

# C2 학습 가중
best = None
for ws in itertools.product([0, 1, 2], repeat=6):
    if not any(ws):
        continue
    w = dict(zip(comp, ws))
    s = sum(P[k].fillna(50) * v for k, v in w.items() if v) / sum(ws)   # 학습 선택은 다시 백분위 안 해도 순위 같음(단조) — 속도
    c = sp_corr(s, Y['spy60'], TR)
    key = (c if c is not None else -9, -sum(1 for x in ws if x))
    if best is None or key > best[0]:
        best = (key, w)
W2 = best[1]
CAND = {'C0': compose({k: 1 for k in comp}), 'C1': compose({'M1': 2, 'M2': 1, 'M3': 2, 'M4': 2, 'M5': 1, 'M6': 1}), 'C2': compose(W2)}
CAND['C3'] = CAND['C0'].diff(20)

def boot(x, y, m, B=2000, blk=20):
    d = pd.DataFrame({'x': x[m], 'y': y[m]}).dropna().reset_index(drop=True)
    N = len(d); k = int(np.ceil(N / blk)); vals = []
    xr, yr = d['x'].values, d['y'].values
    for _ in range(B):
        st = rng.integers(0, N - blk, k)
        ii = (st[:, None] + np.arange(blk)).ravel()[:N]
        vals.append(pd.Series(xr[ii]).rank().corr(pd.Series(yr[ii]).rank()))
    return [round(float(np.percentile(vals, 5)), 4), round(float(np.percentile(vals, 95)), 4)]

res = {'검정수': 6, '자료': {'종목': int(C.shape[1]), '시작': str(idx[0].date()), '끝': str(idx[-1].date())},
       'C2_가중': W2, 'SF1_가중': W1, '시장': {}, '칸': {}, '종목': stock_res}
weekly = np.zeros(len(idx), bool); weekly[::5] = True
for nm, s in CAND.items():
    r_ = {}
    for per, m in (('학습', TR), ('시험', TE), ('현행', CU)):
        r_[per] = {y: sp_corr(s, Y[y], m) for y in Y}
        r_[per + '_주1회'] = {y: sp_corr(s, Y[y], m & weekly) for y in ('spy20', 'spy60')}
    last = idx[-130 - 60:-60]
    r_['확인26주'] = {y: sp_corr(s, Y[y], idx.isin(last)) for y in ('spy60', 'qqq60')}
    r_['시험_spy60_부트90'] = boot(s, Y['spy60'], TE)
    q = pd.cut(s[TE], [-1, 20, 40, 60, 80, 101], labels=['0-20', '20-40', '40-60', '60-80', '80-100'])
    tb = {}
    for lab in q.cat.categories:
        mm = (q == lab)
        tb[lab] = {'n': int(mm.sum()), 'avg20': round(Y['spy20'][TE][mm].mean() * 100, 2),
                   'up20': round((Y['spy20'][TE][mm] > 0).mean() * 100, 1), 'dd5': round(Y['dd5'][TE][mm].mean() * 100, 1)}
    r_['시험_구간표'] = tb
    r_['평소_dd5_시험'] = round(Y['dd5'][TE].mean() * 100, 1)
    res['시장'][nm] = r_
for k in comp:
    res['칸'][k] = {per: {y: sp_corr(P[k], Y[y], m) for y in ('spy20', 'spy60', 'dd5')} for per, m in (('학습', TR), ('시험', TE))}

# 고른 판: 학습 구간 SPY 60일이 가장 큰 것(시험 결과로 고르지 않음)
pick = max(CAND, key=lambda k: res['시장'][k]['학습']['spy60'] or -9)
R = res['시장'][pick]
a = all((R['시험'][y] or 0) > 0 for y in ('spy20', 'spy60', 'qqq20', 'qqq60'))
b = all(np.sign(R['학습'][y] or 0) == np.sign(R['시험'][y] or 0) for y in ('spy20', 'spy60', 'qqq20', 'qqq60'))
c = R['시험_spy60_부트90'][0] > 0
base = R['평소_dd5_시험']; tb = R['시험_구간표']
d = (tb['0-20']['dd5'] >= base * 1.2) or (tb['80-100']['dd5'] <= base * 0.8)
res['판정'] = {'고른판': pick, 'a_부호4': a, 'b_학습시험같음': b, 'c_부트': c, 'd_급락': d,
              '결론': '신호' if (a and b and c and d) else ('그림자' if (a and b) else '기각')}
json.dump(res, open(os.path.join(OUT, 'result.json'), 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))

# 오늘 값
t = idx[-1]
S0 = sf(W1).loc[t]   # 명단은 사전 등록 2절 판정대로 SF1(시험 통과)
names_ko = {x['k']: x.get('n') for x in U}
lst = []
for k in setup.columns[setup.loc[t].fillna(False)]:
    lst.append({'t': k, 'n': names_ko.get(k), 'sf': round(float(S0[k]), 1), 'rpr': round(float(RPR.loc[t, k]), 0),
                'ext': round(float(ext.loc[t, k]) * 100, 1), 'tight': round(float(tight.loc[t, k]), 2)})
lst.sort(key=lambda x: -x['sf'])
today = {'asof': str(t.date()), 'M': {k: (None if pd.isna(M.loc[t, k]) else round(float(M.loc[t, k]), 4)) for k in M.columns},
         'P': {k: (None if pd.isna(P.loc[t, k]) else round(float(P.loc[t, k]), 1)) for k in comp},
         'C': {k: (None if pd.isna(v.loc[t]) else round(float(v.loc[t]), 1)) for k, v in CAND.items()},
         'C_20일전': {k: (None if pd.isna(v.iloc[-21]) else round(float(v.iloc[-21]), 1)) for k, v in CAND.items()},
         'universe_n': int(n.loc[t]), 'setup': lst,
         'sf_top': sorted([{'t': k, 'n': names_ko.get(k), 'sf': round(float(S0[k]), 1), 'tt': bool(TT.loc[t, k])} for k in S0.dropna().index], key=lambda x: -x['sf'])[:15]}
json.dump(today, open(os.path.join(OUT, 'today.json'), 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print(json.dumps(res['판정'], ensure_ascii=False, default=lambda o: o.item()))
ser = M.copy()
for k, v in CAND.items():
    ser[k] = v
ser.round(4).to_csv(os.path.join(OUT, 'market_series.csv'), index_label='date')
