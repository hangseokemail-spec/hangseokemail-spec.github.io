# 연구석 2 — 개별주+ETF 혼합 주도주 상대강도 집중. 허브 stock/data/px만 읽음(원천 호출 0).
# 원칙: 신호는 그날 종가까지, 체결은 다음 거래일 종가(그 다음 날 수익부터 반영). 비용 = 바꾼 양(|Δw| 합) × COST.
# 수익은 배당 재투자(총수익). 종가는 분할 반영, 배당은 배당락일 전날 종가 대비로 더함.
import json, os, datetime as dt, numpy as np, warnings
warnings.filterwarnings('ignore')
PX = '/home/user/hangseokemail-spec.github.io/stock/data/px'
START = dt.date(2005, 1, 3)
def load(t):
    j = json.load(open(f'{PX}/{t}.json')); b = dt.date(j['d0']//10000, j['d0']//100 % 100, j['d0'] % 100)
    d = np.cumsum([0]+j['dd']); ds = [b+dt.timedelta(int(x)) for x in d]; return ds, np.array(j['c'], float), j.get('dv') or []
sd, sc, _ = load('SPY')
DATES = [d for d in sd if d >= START]; N = len(DATES); IDX = {d: i for i, d in enumerate(DATES)}
def align(t, total=True):
    ds, c, dv = load(t); p = np.full(N, np.nan); r = np.full(N, np.nan)
    pos = {d: i for i, d in enumerate(ds)}
    cc = {d: c[i] for i, d in enumerate(ds)}
    divs = {}
    for dd_, a in dv:
        dd_ = dt.date(dd_//10000, dd_//100 % 100, dd_ % 100); divs[dd_] = divs.get(dd_, 0)+a
    last = np.nan; lastd = None
    for i, d in enumerate(DATES):
        if d in cc:
            v = cc[d]
            if not np.isnan(last):
                dv_ = sum(a for k, a in divs.items() if lastd < k <= d) if total else 0
                r[i] = (v+dv_)/last-1
            p[i] = v; last = v; lastd = d
        elif not np.isnan(last):
            p[i] = last; r[i] = 0.0
    return p, r
EXCL = set('VFINX VBMFX VUSTX VTSMX VGTSX VGSIX SOXL TQQQ UPRO SQQQ GOOG IVV VOO QQQM IAU ANT SPCX DRAM'.split())
BONDS = set('AGG BND BNDX BIL SGOV SHY IEF TLT TIP LQD HYG'.split())
ETFS = set('''ARKK BOTZ CIBR COPX DBC DGRO DIA EEM EFA GDX GLD ICLN IGV ITA IWM IXN JEPI JEPQ MTUM QQQ QUAL RSP SCHD SLV SMH SOXX SPY URA USMV USO VEA VGT VIG VNQ VT VTI VTV VUG VWO VXUS VYM XLB XLC XLE XLF XLI XLK XLP XLRE XLU XLV XLY'''.split())
ALL = sorted(f[:-5] for f in os.listdir(PX) if f.endswith('.json') and not f[0].isdigit() and not f.startswith(('IDX_', 'FX_', 'RATE_')))
TRADE = [t for t in ALL if t not in EXCL and t not in BONDS]
_cache = '/tmp/seat2_cache.npz'
if os.path.exists(_cache):
    z = np.load(_cache, allow_pickle=True); NAMES = list(z['names']); PM = z['p']; RM = z['r']
else:
    NAMES = TRADE+sorted(BONDS)+['IDX_VIX']; PM = np.full((N, len(NAMES)), np.nan); RM = np.full((N, len(NAMES)), np.nan)
    for k, t in enumerate(NAMES):
        PM[:, k], RM[:, k] = align(t)
    np.savez(_cache, names=np.array(NAMES), p=PM, r=RM)
COL = {t: k for k, t in enumerate(NAMES)}
def col(t): return PM[:, COL[t]]
def rcol(t): return np.nan_to_num(RM[:, COL[t]])
# 테마(앞 협의체 flow_lib THEMES + ETF 묶음). 반도체 여섯 갈래는 '반도체' 하나로 묶어 쏠림을 본다.
THEMES = {'반도체': 'MU SNDK WDC STX AMAT LRCX KLAC ASML NVDA AMD ARM QCOM AVGO MRVL CRDO ALAB RMBS TXN ADI NXPI ON TSM INTC SMH SOXX',
 '광·네트워크장비': 'ANET LITE COHR CIEN GLW APH CSCO', 'AI 서버·냉각': 'DELL HPE SMCI VRT FIX', '전력·원전': 'ETN PWR CEG VST NRG BE GEV OKLO SMR CCJ URA ICLN',
 '소프트웨어': 'ORCL IBM CRM ADBE NOW INTU PLTR DDOG SNOW MDB SHOP APP SNPS CDNS IGV', '사이버보안': 'CRWD PANW FTNT ZS NET OKTA CIBR',
 '대형 플랫폼·기술 지수': 'AAPL MSFT GOOGL AMZN META NFLX QQQ XLK VGT IXN XLC VUG', '헬스케어': 'LLY UNH JNJ ABBV MRK PFE TMO ABT DHR ISRG AMGN GILD NVO VRTX REGN BMY MDT XLV',
 '방어주': 'WMT COST KO PEP PG PM MO MCD NEE SO DUK T VZ XLP XLU USMV', '금리 민감': 'O AMT PLD EQIX DLR HD VNQ XLRE', '금융': 'JPM BAC WFC C GS MS SCHW AXP BX BLK XLF V MA SPGI',
 '방산·항공': 'BA LMT RTX NOC GD GE ITA', '에너지': 'XOM CVX COP SLB OXY EOG LNG WMB KMI OKE XLE USO', '고변동 성장': 'COIN HOOD SOFI MSTR RKLB ASTS IONQ TSLA ARKK',
 '금속·원자재': 'GLD SLV GDX NEM FCX COPX DBC XLB'}
THEME_OF = {}
for k, v in THEMES.items():
    for t in v.split(): THEME_OF[t] = k
def sma(a, n):
    o = np.full(a.shape, np.nan); c = np.nancumsum(a, axis=0); ok = np.cumsum(np.isnan(a), axis=0)
    o[n-1:] = (c[n-1:]-np.r_[np.zeros((1,)+a.shape[1:]), c[:-n]])/n
    bad = ok[n-1:]-np.r_[np.zeros((1,)+a.shape[1:]), ok[:-n]]; o[n-1:][bad > 0] = np.nan; return o
def rmax(a, n):
    from numpy.lib.stride_tricks import sliding_window_view as sw
    o = np.full(a.shape, np.nan); o[n-1:] = np.nanmax(sw(a, n, axis=0), axis=-1); return o
def lagret(a, n, skip=0):
    o = np.full(a.shape, np.nan); o[n:] = a[n-skip:len(a)-skip] / a[:len(a)-n] - 1 if skip else a[n:]/a[:-n]-1; return o
