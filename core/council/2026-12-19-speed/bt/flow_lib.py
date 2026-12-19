# 흐름 감지·대기 후보·발동 콜 시험 공통 (12/19 B 실행기). 허브 맨 위에서 돈다. 자료: stock/data/px(종가, 분할 반영)·chart/data/t(OHLCV 1년)
# 원칙: 신호는 그날 종가까지, 체결은 다음 거래일 종가(lag1). 고르기 2021~2024, 밖 표본 2025~2026. 지금 구성 종목이라 생존 편향 있음.
import json, os, glob, datetime as dt
import numpy as np
PX = 'stock/data/px'
LIVE = {}
if os.environ.get('FLOW_LIVE'):   # 종가 파일이 하루 묵었을 때만: chart/data/live.json 장 막판 값을 그날 잠정 종가로(지금 판 표 전용, 시험에는 안 씀)
    _l = json.load(open('chart/data/live.json')); LIVE = {'d': dt.date.fromisoformat(_l['at'][:10]), 'at': _l['at'], 'q': {k: v[0] for k, v in _l['q'].items()}}
END = os.environ.get('FLOW_END')   # 미래값 새는지 보는 시험용: 이 날짜 뒤 자료를 아예 지우고 같은 신호가 나오는지(flow_leak.py)
def load(t):
    m = _load(t)
    if m and END: m = {d: v for d, v in m.items() if d <= dt.date.fromisoformat(END)}; m = m or None
    if m and LIVE and LIVE['d'] > max(m):
        if t in LIVE['q']: m[LIVE['d']] = LIVE['q'][t]
        elif t == 'IDX_VIX': m[LIVE['d']] = json.load(open('core/series/vix.json'))['last']['close']
    return m
def _load(t):
    f = f'{PX}/{t}.json'
    if not os.path.exists(f): return None
    d = json.load(open(f)); s = str(d['d0']); x = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); ds = [x]
    for k in d['dd']: ds.append(ds[-1] + dt.timedelta(days=k))
    return dict(zip(ds, d['c']))
START = dt.date(2019, 1, 2)
_spy = load('SPY'); DATES = sorted(d for d in _spy if d >= START); IDX = {d: i for i, d in enumerate(DATES)}; N = len(DATES)
def arr(t):
    m = load(t)
    if not m: return None
    a = np.full(N, np.nan)
    for d, v in m.items():
        i = IDX.get(d)
        if i is not None and v: a[i] = v
    ok = np.where(~np.isnan(a))[0]
    if len(ok) == 0: return None
    for i in range(ok[0] + 1, N):
        if np.isnan(a[i]) and not (LIVE and i == N - 1): a[i] = a[i-1]
    return a
THEMES = {
 '메모리·저장': 'MU SNDK WDC STX', '반도체 장비': 'AMAT LRCX KLAC ASML', 'AI 연산칩': 'NVDA AMD ARM QCOM', '네트워크칩': 'AVGO MRVL CRDO ALAB RMBS',
 '아날로그칩': 'TXN ADI NXPI ON', '파운드리': 'TSM INTC', '광·네트워크장비': 'ANET LITE COHR CIEN GLW APH CSCO', 'AI 서버·냉각': 'DELL HPE SMCI VRT FIX',
 '전력·원전': 'ETN PWR CEG VST NRG BE GEV OKLO SMR CCJ', '소프트웨어': 'ORCL IBM CRM ADBE NOW INTU PLTR DDOG SNOW MDB SHOP APP SNPS CDNS',
 '사이버보안': 'CRWD PANW FTNT ZS NET OKTA', '대형 플랫폼': 'AAPL MSFT GOOGL AMZN META NFLX', '헬스케어': 'LLY UNH JNJ ABBV MRK PFE TMO ABT DHR ISRG AMGN GILD NVO VRTX REGN BMY MDT',
 '방어주': 'WMT COST KO PEP PG PM MO MCD NEE SO DUK T VZ', '금리 민감': 'O AMT PLD EQIX DLR HD', '금융': 'JPM BAC WFC C GS MS SCHW AXP BX BLK',
 '방산·항공': 'BA LMT RTX NOC GD GE', '에너지': 'XOM CVX COP SLB OXY EOG LNG WMB KMI OKE', '고변동 성장': 'COIN HOOD SOFI MSTR RKLB ASTS IONQ TSLA'}
THEMES = {k: v.split() for k, v in THEMES.items()}
SEMI = ['메모리·저장', '반도체 장비', 'AI 연산칩', '네트워크칩', '아날로그칩', '파운드리']
TECH = SEMI + ['광·네트워크장비', 'AI 서버·냉각', '전력·원전', '소프트웨어', '사이버보안', '대형 플랫폼', '고변동 성장']
P = {t: arr(t) for t in sorted({x for v in THEMES.values() for x in v})}
P = {t: a for t, a in P.items() if a is not None}
M = {t: arr(t) for t in ['SPY', 'QQQ', 'SMH', 'HYG', 'IEF', 'TLT', 'IWM', 'RSP', 'IDX_VIX', 'XLP', 'XLU', 'XLK', 'IGV', 'CIBR', 'XLY', 'XLV', 'XLF', 'XLE', 'MTUM', 'USMV']}
def rets(a):
    r = np.full(N, np.nan); r[1:] = a[1:] / a[:-1] - 1; return r
R = {t: rets(a) for t, a in P.items()}; RM = {t: rets(a) for t, a in M.items()}
def sma(a, n):
    out = np.full(N, np.nan); c = np.cumsum(np.nan_to_num(a)); b = np.cumsum(np.isnan(a))
    out[n-1:] = (c[n-1:] - np.concatenate([[0], c[:-n]])) / n
    bad = b[n-1:] - np.concatenate([[0], b[:-n]]); out[n-1:][bad > 0] = np.nan; return out
def rmax(a, n): return np.array([np.nanmax(a[max(0, i-n+1):i+1]) if not np.all(np.isnan(a[max(0, i-n+1):i+1])) else np.nan for i in range(N)])
def rmin(a, n): return -rmax(-a, n)
def rstd(a, n): return np.array([np.nanstd(a[i-n+1:i+1]) if i >= n and not np.all(np.isnan(a[i-n+1:i+1])) else np.nan for i in range(N)])
def mom(a, n):
    o = np.full(N, np.nan); o[n:] = a[n:] / a[:-n] - 1; return o
import warnings; warnings.filterwarnings('ignore')
TR, TI, MEM = {}, {}, {}
for k, v in THEMES.items():
    v = [t for t in v if t in P]; MEM[k] = v
    r = np.nanmean(np.array([R[t] for t in v]), axis=0); TR[k] = r; TI[k] = np.cumprod(1 + np.nan_to_num(r))
WIN = [('5년', '2021-12-17'), ('2년', '2024-12-17'), ('1년', '2025-12-17'), ('6개월', '2026-06-17'), ('3개월', '2026-09-17')]
WIN = [(n, dt.date.fromisoformat(d)) for n, d in WIN]
SPLIT = dt.date(2025, 1, 1); F0 = IDX[min(d for d in DATES if d >= dt.date(2021, 1, 4))]; F5 = IDX[min(d for d in DATES if d >= WIN[0][1])]
ISPL = IDX[min(d for d in DATES if d >= SPLIT)]
rng = np.random.default_rng(1219)
def boot(days, vals, n=2000, q=(5, 95), block=5):
    """날짜 묶음 부트스트랩: 가까운 날(block 거래일)을 한 묶음으로 다시 뽑아 평균의 90% 구간"""
    days = np.asarray(days); vals = np.asarray(vals, float); ok = ~np.isnan(vals); days, vals = days[ok], vals[ok]
    if len(vals) < 8: return (np.nan, np.nan)
    g = days // block; u, inv = np.unique(g, return_inverse=True); s = np.bincount(inv, vals); c = np.bincount(inv)
    if len(u) < 5: return (np.nan, np.nan)
    k = rng.integers(0, len(u), (n, len(u))); m = s[k].sum(1) / c[k].sum(1); return tuple(np.percentile(m, q))
def fwd(a, i, h, lag=1): return a[i+h+lag] / a[i+lag] - 1 if i + h + lag < N else np.nan
def fmt(x, n=2): return '–' if x is None or (isinstance(x, float) and np.isnan(x)) else f'{x:+.{n}f}'
def curve_stats(r, i0=None, i1=None):
    r = np.nan_to_num(np.asarray(r)[i0:i1]); c = np.cumprod(1 + r); y = len(r) / 252
    return {'연수익%': round((c[-1] ** (1 / y) - 1) * 100, 1), '누적%': round((c[-1] - 1) * 100, 1), '최대낙폭%': round((c / np.maximum.accumulate(np.r_[1, c])[1:] - 1).min() * 100, 1), '샤프': round(r.mean() / (r.std() + 1e-12) * 252 ** .5, 2)}
