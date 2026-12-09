"""새 지표 탐사 20261209 빠른 트랙 시험 — 사전등록 `20261209-사전등록.md` 그대로.
사용: python3 fasttrack_20261209.py <자료 폴더>   (DIX.csv, rev_6223.json, rev_3711.json, ransom.json, px_<티커>.json)
결과: 표준 출력 JSON. 규칙 원본 core/factors/README.md 5절.
"""
import json, sys, os, datetime as dt
import numpy as np, pandas as pd
from scipy.stats import spearmanr

D = sys.argv[1]
START = pd.Timestamp('2024-12-01')
RNG = np.random.default_rng(20261209)
NBOOT = 1000


def px(t):
    d = json.load(open(os.path.join(D, f'px_{t}.json')))['chart']['result'][0]
    ts = pd.to_datetime(d['timestamp'], unit='s').normalize()
    adj = d['indicators'].get('adjclose', [{}])[0].get('adjclose') or d['indicators']['quote'][0]['close']
    s = pd.Series(adj, index=ts).dropna()
    return s[~s.index.duplicated(keep='last')]


def fwd(s, h, log=True):
    return (np.log(s.shift(-h) / s)) if log else (s.shift(-h) / s - 1)


def block_sigma(x, y, block):
    n = len(x)
    if n < 8:
        return float('nan')
    b = max(1, min(block, n // 3))
    nb = int(np.ceil(n / b))
    vals = []
    for _ in range(NBOOT):
        starts = RNG.integers(0, n - b + 1, nb)
        idx = np.concatenate([np.arange(s, s + b) for s in starts])[:n]
        r = spearmanr(x[idx], y[idx]).correlation
        if np.isfinite(r):
            vals.append(r)
    return float(np.std(vals)) if vals else float('nan')


def test(sig, price, lags, block_of, label):
    """sig: 신호 Series(신호를 쓸 수 있는 날짜 index). price: 대상 가격. lags: 영업일 수 목록."""
    out = []
    p = price[price.index >= START - pd.Timedelta(days=10)]
    for h in lags:
        f = fwd(p, h).dropna()
        # 신호일 → 그날 또는 그 뒤 첫 영업일 가격 기준
        s = sig[sig.index >= START].dropna()
        pos = f.index.searchsorted(s.index)
        ok = pos < len(f.index)
        s = s[ok]; pos = pos[ok]
        # 앞날 수익이 실제로 있는 날만(마지막 h일 제외는 dropna로 처리됨)
        x = s.values; y = f.values[pos]
        # 같은 날짜로 묶인 중복 제거
        n = len(x)
        if n < 8:
            out.append(dict(lag=h, n=n, rho=None)); continue
        r = spearmanr(x, y).correlation
        if not np.isfinite(r):   # 상수 입력 등 — 표본 없음으로(12/9 두 번째 시각)
            out.append(dict(lag=h, n=int(n), rho=None)); continue
        sd = block_sigma(x, y, block_of(h))
        half = n // 2
        r1 = spearmanr(x[:half], y[:half]).correlation
        r2 = spearmanr(x[half:], y[half:]).correlation
        out.append(dict(lag=h, n=int(n), rho=round(float(r), 3), sigma=round(sd, 3),
                        rho_first=round(float(r1), 3), rho_second=round(float(r2), 3)))
    return judge(out, label)


def judge(rows, label):
    good = [r for r in rows if r.get('rho') is not None]
    res = dict(label=label, rows=rows, c1=False, c2=False, passed=False)
    if len(good) < 2:
        res['why'] = '표본 부족'; return res
    pos = sum(1 for r in good if r['rho'] > 0); neg = sum(1 for r in good if r['rho'] < 0)
    sign = 1 if pos >= neg else -1
    same = [r for r in good if np.sign(r['rho']) == sign]
    strong = [r for r in same if abs(r['rho']) >= 0.2 and abs(r['rho']) > r['sigma']]
    res['c1'] = len(same) >= 2 and len(strong) >= 1
    if res['c1']:
        best = max(strong, key=lambda r: abs(r['rho']))
        res['best_lag'] = best['lag']
        res['c2'] = np.sign(best['rho_first']) == sign and np.sign(best['rho_second']) == sign
    res['sign'] = '+' if sign > 0 else '−'
    res['passed'] = bool(res['c1'] and res['c2'])
    return res


def monthly_sig(rev, lag_day):
    """rev: (연,월)→값 Series(월말 index). 변환 A=3개월 평균 전년비, B=A의 3개월 변화. 공개일 = 다음 달 lag_day일."""
    yoy = rev.rolling(3).sum() / rev.shift(12).rolling(3).sum() - 1
    A = yoy; B = yoy - yoy.shift(3)
    pub = [ (i + pd.offsets.MonthBegin(1)) + pd.Timedelta(days=lag_day - 1) for i in rev.index ]
    return pd.Series(A.values, index=pub), pd.Series(B.values, index=pub)


results = {}
combos = 0
# G1 GEX
dix = pd.read_csv(os.path.join(D, 'DIX.csv'), parse_dates=['date']).set_index('date')
gex = dix['gex'].astype(float)
bd = gex.index
gA = pd.Series(gex.values, index=bd).shift(1).dropna()   # 다음 영업일에 쓸 수 있음
gB = (gex - gex.shift(20)).shift(1).dropna()
G = {}
for tname, tser in [('^GSPC', px('^GSPC')), ('^VIX', px('^VIX')), ('^NDX', px('^NDX'))]:
    for vname, v in [('A 수준', gA), ('B 20일 변화', gB)]:
        G[f'{tname} | {vname}'] = test(v, tser, [5, 20, 40], lambda h: h, f'G1 {tname} {vname}')
        combos += 3
results['G1 GEX'] = G


def rev_series(fn):
    d = json.load(open(os.path.join(D, fn)))['data']
    s = pd.Series({pd.Timestamp(year=r['revenue_year'], month=r['revenue_month'], day=1) + pd.offsets.MonthEnd(0): r['revenue'] for r in d})
    return s.sort_index()

for key, fn, targets in [('T1 MPI 6223', 'rev_6223.json', ['NVDA', 'SMH', 'MU']),
                         ('T2 ASE 3711', 'rev_3711.json', ['ASX', 'SMH', 'MU'])]:
    rev = rev_series(fn)
    A, B = monthly_sig(rev, 10)
    R = {}
    for t in targets:
        for vname, v in [('A 3개월 전년비', A), ('B 전년비 3개월 변화', B)]:
            R[f'{t} | {vname}'] = test(v.dropna(), px(t), [21, 42, 63], lambda h: max(1, h // 21), f'{key} {t} {vname}')
            combos += 3
    results[key] = R

rw = json.load(open(os.path.join(D, 'ransom.json')))
rs = pd.Series({pd.Timestamp(k + '-01') + pd.offsets.MonthEnd(0): v for k, v in rw.items()}).sort_index().astype(float)
A, B = monthly_sig(rs, 15)
R = {}
for t in ['CIBR', 'CRWD', 'PANW']:
    for vname, v in [('A 3개월 전년비', A), ('B 전년비 3개월 변화', B)]:
        R[f'{t} | {vname}'] = test(v.dropna(), px(t), [21, 42, 63], lambda h: max(1, h // 21), f'R1 {t} {vname}')
        combos += 3
results['R1 랜섬웨어 공시 건수'] = R
print(json.dumps(dict(combos=combos, results=results), ensure_ascii=False, indent=1, default=lambda v: float(v) if np.isfinite(v) else None))
