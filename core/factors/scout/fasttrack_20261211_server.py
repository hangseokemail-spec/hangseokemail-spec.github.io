"""새 지표 탐사 20261211 서버 원천 시험 — 사전등록 `20261211-서버-사전등록.md`(+correction) 그대로. fasttrack_20261211.py를 본뜸.
사용: python3 fasttrack_20261211_server.py <자료 폴더>   (ramp.csv=FRED RAMPAIALL, sec_105.json=8-K 1.05 접수 목록, epss.csv=주간 고위험 수) — 가격은 저장소 stock/data/px/<티커>.json
결과: 표준 출력 JSON. 규칙 원본 core/factors/README.md 5절.
"""
import json, sys, os, datetime as dt
import numpy as np, pandas as pd
from scipy.stats import spearmanr

D = sys.argv[1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
START = pd.Timestamp('2024-12-01')
RNG = np.random.default_rng(20261211)
NBOOT = 1000


def px(t):
    """Stock 일봉(종가 + 배당) → 배당 재투자 지수."""
    d = json.load(open(os.path.join(ROOT, 'stock', 'data', 'px', f'{t}.json')))
    d0 = dt.datetime.strptime(str(d['d0']), '%Y%m%d')
    days = np.concatenate([[0], np.cumsum(d['dd'])])
    idx = pd.to_datetime([d0 + dt.timedelta(days=int(x)) for x in days])
    c = pd.Series(d['c'], index=idx, dtype=float)
    div = pd.Series(0.0, index=idx)
    for ymd, v in d.get('dv', []):
        k = pd.Timestamp(str(ymd))
        if k in div.index:
            div[k] += v
    r = (c + div) / c.shift(1)
    tr = r.fillna(1).cumprod()
    return tr[~tr.index.duplicated(keep='last')]


def fwd(s, h):
    return np.log(s.shift(-h) / s)


def block_sigma(x, y, block):
    n = len(x)
    if n < 8:
        return float('nan')
    block = max(1, min(block, n // 4))
    rs = []
    for _ in range(NBOOT):
        ii = []
        while len(ii) < n:
            st = RNG.integers(0, n - block + 1)
            ii.extend(range(st, st + block))
        ii = np.array(ii[:n])
        r = spearmanr(x[ii], y[ii]).statistic
        if np.isfinite(r):
            rs.append(r)
    return float(np.std(rs))


def test(sig, price, lags, blocks):
    """sig: 신호일 인덱스 시리즈(그날 아침 알 수 있던 값). 결과: 시차별 ρ·σ·앞뒤 절반."""
    out = []
    for h, b in zip(lags, blocks):
        f = fwd(price, h)
        df = pd.concat([sig.rename('x'), f.rename('y')], axis=1, join='inner').dropna()
        df = df[df.index >= START]
        if len(df) < 8:
            out.append({'lag': h, 'n': len(df)}); continue
        rho = spearmanr(df.x, df.y).statistic
        sg = block_sigma(df.x.values, df.y.values, b)
        m = len(df) // 2
        h1 = spearmanr(df.x[:m], df.y[:m]).statistic
        h2 = spearmanr(df.x[m:], df.y[m:]).statistic
        out.append({'lag': h, 'n': len(df), 'rho': round(float(rho), 3), 'sigma': round(sg, 3),
                    'h1': round(float(h1), 3), 'h2': round(float(h2), 3)})
    return out


def verdict(rows):
    ok = [r for r in rows if 'rho' in r]
    if len(ok) < 2:
        return {'pass': False, 'why': '표본 부족'}
    pos = sum(r['rho'] > 0 for r in ok); neg = sum(r['rho'] < 0 for r in ok)
    sgn = 1 if pos >= neg else -1
    c1a = max(pos, neg) >= 2
    strong = [r for r in ok if np.sign(r['rho']) == sgn and abs(r['rho']) >= 0.2 and abs(r['rho']) > r['sigma']]
    c1 = c1a and bool(strong)
    best = max(ok, key=lambda r: abs(r['rho']) if np.sign(r['rho']) == sgn else -1)
    c2 = np.sign(best['h1']) == sgn and np.sign(best['h2']) == sgn
    return {'pass': bool(c1 and c2), 'c1': bool(c1), 'c2': bool(c2), 'sign': sgn, 'best_lag': best['lag']}


def next_td(dates, td_index):
    pos = td_index.searchsorted(dates)
    pos = np.minimum(pos, len(td_index) - 1)
    return td_index[pos]



res = {}
TD = px('SPY').index
# ---- RAMP (월, m월 값은 m+2월 1일 이후 첫 거래일) ----
rp = pd.read_csv(os.path.join(D, 'ramp.csv'), parse_dates=['observation_date']).set_index('observation_date')['RAMPAIALL']
A = rp.copy(); B = rp.diff(3)
avail = pd.DatetimeIndex([d + pd.DateOffset(months=2) for d in rp.index])
mask = avail <= TD[-1]
avail_td = next_td(avail, TD)
for nm, s in (('A', A), ('B', B)):
    sig = pd.Series(s.values[mask], index=avail_td[mask]).dropna()
    sig = sig[~sig.index.duplicated(keep='last')]
    for t in ('IGV', 'QQQ', 'NVDA'):
        rows = test(sig, px(t), (21, 42, 63), (1, 2, 3))
        res[f'RAMP|{t}|{nm}'] = {'rows': rows, **verdict(rows)}
# ---- SEC105 (일 → 다음 거래일, 20거래일 합) ----
sec = json.load(open(os.path.join(D, 'sec_105.json')))
fd = pd.Series(1, index=pd.to_datetime([v['file_date'] for v in sec.values()]))
cnt = fd.groupby(level=0).sum()
s_td = next_td(pd.DatetimeIndex(cnt.index) + pd.Timedelta(days=1), TD)
daily = pd.Series(cnt.values, index=s_td).groupby(level=0).sum().reindex(TD, fill_value=0)
daily = daily[daily.index >= pd.Timestamp('2023-12-19')]
A = daily.rolling(20).sum(); B = A - daily.rolling(65).sum() * 20 / 65
for nm, s in (('A', A), ('B', B)):
    for t in ('CIBR', 'CRWD', 'PANW'):
        rows = test(s.dropna(), px(t), (5, 20, 40), (5, 20, 40))
        res[f'SEC105|{t}|{nm}'] = {'rows': rows, **verdict(rows)}
# ---- EPSS (주, 같은 모델 버전 안 창만, 다음 거래일) ----
ep = pd.read_csv(os.path.join(D, 'epss.csv'), parse_dates=['date'])
outs = {'A': [], 'B': []}
for ver, g in ep.groupby('model', sort=False):
    v = g.set_index('date')['n_hi'].astype(float)
    outs['A'].append(v - v.shift(1).rolling(4).mean())
    outs['B'].append(v - v.shift(1).rolling(13).mean())
for nm in ('A', 'B'):
    s = pd.concat(outs[nm]).sort_index().dropna()
    sig = pd.Series(s.values, index=next_td(pd.DatetimeIndex(s.index) + pd.Timedelta(days=1), TD))
    sig = sig[~sig.index.duplicated(keep='last')]
    sig = sig[sig.index <= TD[-1]]
    for t in ('CIBR', 'CRWD', 'PANW'):
        rows = test(sig, px(t), (5, 20, 40), (1, 4, 8))
        res[f'EPSS|{t}|{nm}'] = {'rows': rows, **verdict(rows)}
res['_meta'] = {'ramp_last': str(rp.index[-1].date()), 'sec_n': len(sec), 'sec_last': str(fd.index.max().date()),
                'epss_last': str(ep.date.max().date()), 'px_last': str(TD[-1].date()), 'n_combos': 54}
print(json.dumps(res, ensure_ascii=False, indent=1))
