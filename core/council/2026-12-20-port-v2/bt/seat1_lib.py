# 연구석 1 — ETF 중심 추세·상대강도 회전 엔진 (2026-12-20)
# 원칙: 신호는 그날 종가까지, 체결은 다음 거래일 종가(→ 그다음 날 수익부터 붙음). 비용 = 바꾼 양 × COST.
# 자료: stock/data/px(허브, 원천 호출 0). 총수익 = (종가 + 그날 배당락 배당) / 전날 종가 − 1 (dv를 직접 더함).
# 생존 편향: ETF만 씀(상장 폐지된 ETF는 없지만, 지금 살아 있는 ETF만 고른 '유니버스 선택 편향'은 남음 — 2007년에 있던 것만 씀).
import json, os, datetime as dt
import numpy as np
ROOT = '/home/user/hangseokemail-spec.github.io'
def _load(t):
    d = json.load(open(f'{ROOT}/stock/data/px/{t}.json')); s = str(d['d0']); x = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); ds = [x]
    for k in d['dd']: ds.append(ds[-1] + dt.timedelta(days=k))
    dv = {}
    for a, v in d.get('dv', []) or []:
        a = str(a); dv[dt.date(int(a[:4]), int(a[4:6]), int(a[6:]))] = v
    return dict(zip(ds, d['c'])), dv
START = dt.date(2005, 1, 3)
_spy, _ = _load('SPY'); DATES = [d for d in sorted(_spy) if d >= START]; IDX = {d: i for i, d in enumerate(DATES)}; N = len(DATES)
def D(s):
    x = dt.date.fromisoformat(s); return next(i for i, d in enumerate(DATES) if d >= x)
PX, TR = {}, {}
def get(t):
    if t in PX: return PX[t], TR[t]
    m, dv = _load(t); a = np.full(N, np.nan); div = np.zeros(N)
    for d, v in m.items():
        i = IDX.get(d)
        if i is not None and v: a[i] = v
    for d, v in dv.items():
        j = next((i for i in range(IDX.get(d, 0), N) if DATES[i] >= d), None) if d >= DATES[0] else None
        if j is not None: div[j] += v
    for i in range(1, N):
        if np.isnan(a[i]) and not np.isnan(a[i-1]): a[i] = a[i-1]
    r = np.zeros(N); ok = ~np.isnan(a[1:]) & ~np.isnan(a[:-1]); r[1:][ok] = (a[1:][ok] + div[1:][ok]) / a[:-1][ok] - 1
    PX[t], TR[t] = a, r; return a, r
def tri(t):  # 총수익 지수(배당 재투자) — 추세 신호도 총수익으로 봄(채권 ETF가 가격만으로는 늘 하락처럼 보이는 것을 막음)
    a, r = get(t); c = np.cumprod(1 + r); c[np.isnan(a)] = np.nan; return c
def sma(a, n):
    o = np.full(N, np.nan); v = np.nan_to_num(a); c = np.cumsum(np.r_[0, v]); o[n-1:] = (c[n:] - c[:-n]) / n
    first = int(np.argmax(~np.isnan(a))); o[:first + n - 1] = np.nan; return o
def mom(a, n): o = np.full(N, np.nan); o[n:] = a[n:] / a[:-n] - 1; return o
def rmax(a, n):
    o = np.full(N, np.nan)
    from numpy.lib.stride_tricks import sliding_window_view as sw
    v = np.where(np.isnan(a), -np.inf, a); w = sw(np.r_[np.full(n-1, -np.inf), v], n).max(1); o[:] = w; o[np.isinf(o)] = np.nan; return o
def vol(r, n=63):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    o = np.full(N, np.nan); o[n-1:] = sw(r, n).std(1) * np.sqrt(252); return o
def stats(r, i0, i1):
    c = np.cumprod(1 + r[i0:i1]); pk = np.maximum.accumulate(np.r_[1, c])[1:]; dd = c / pk - 1; y = (i1 - i0) / 252
    return round((c[-1] ** (1 / y) - 1) * 100, 1), round(dd.min() * 100, 1)
BEARS = [('2007-10-09', '2009-03-09'), ('2020-02-19', '2020-03-23'), ('2022-01-03', '2022-10-14')]
def bear_dd(r):
    o = []
    for a, z in BEARS:
        i0, i1 = D(a), D(z) + 1; c = np.cumprod(1 + r[i0:i1]); dd = c / np.maximum.accumulate(np.r_[1, c])[1:] - 1; o.append(round(dd.min() * 100, 1))
    return o
# 상승 포착률: QQQ 상승 국면 = QQQ(총수익) 종가가 직전 20일 최고 종가를 넘은 날부터, 그 뒤 고점 대비 −5% 안에 있는 동안.
#   포착률 = 그 날들 전략 복리 수익 / 같은 날 QQQ 복리 수익(로그 합 비율).
_q = tri('QQQ'); _qh = rmax(_q, 20)
UP = np.zeros(N, bool); _on = False; _pk = 0
for i in range(21, N):
    if not _on and _q[i] > _qh[i-1]: _on = True; _pk = _q[i]
    if _on:
        _pk = max(_pk, _q[i])
        if _q[i] < _pk * .95: _on = False
    UP[i] = _on
UPR = np.r_[False, UP[:-1]]   # 국면 판정은 전날 종가까지, 수익은 오늘
def capture(r, i0, i1):
    m = UPR[i0:i1]; qr = get('QQQ')[1][i0:i1]
    return round(np.log1p(r[i0:i1][m]).sum() / np.log1p(qr[m]).sum() * 100, 0)
PERIODS = [('5년', '2021-12-17', None), ('2년', '2024-12-17', None), ('1년', '2025-12-17', None), ('2007~26', '2007-01-03', None),
           ('고르기21~24', '2021-01-04', '2024-12-31'), ('검증25~26', '2025-01-02', None), ('밖07~20', '2007-01-03', '2020-12-31')]
def report(r, cnt):
    o = {}
    for nm, a, z in PERIODS:
        i0 = D(a); i1 = (D(z) + 1) if z else N
        cg, md = stats(r, i0, i1); o[nm] = dict(CAGR=cg, MDD=md, 포착=capture(r, i0, i1), 바꿈연=round(cnt[i0:i1].sum() / ((i1 - i0) / 252), 1))
    o['대세하락'] = bear_dd(r); return o
