"""새 지표 탐사 20261218 서버 원천 시험 — 사전등록 `20261218-사전등록.md` 그대로. fasttrack_20261215_server.py를 본뜸.
사용: python3 fasttrack_20261218_server.py <자료 폴더>
  tw_ict.csv·tw_elec.csv = 대만 경제부 수출수주(資訊通訊·電子, 백만 달러, 민국 연월) · seaj.xls = SEAJ 반도체 장비 백넘버
  vix1d.csv = Cboe VIX1D · fred_VIXCLS.csv = 풀 VIX · sofr.json·effr.json = 뉴욕연준 · srf_daily.json = 날짜→Repo 낙찰 합(달러)
  fm_<코드>.json = FinMind 대만 월매출 · rh_vals.json = 로빈후드 보도자료 Margin Book(월→{table:[당월,전월,전년],text,pub})
  가격은 저장소 stock/data/px/<티커>.json
결과: 표준 출력 JSON. 규칙 원본 core/factors/README.md 5절.
"""
import json, sys, os, datetime as dt
import numpy as np, pandas as pd
from scipy.stats import spearmanr

D = sys.argv[1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
START = pd.Timestamp('2024-12-01')
RNG = np.random.default_rng(20261218)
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





def monthly_sig(s, avail_fn):
    """월 값 시리즈(월초 인덱스) → 공개일 이후 첫 거래일 인덱스."""
    s = s.dropna()
    avail = pd.DatetimeIndex([avail_fn(d) for d in s.index])
    mask = avail <= TD[-1]
    sig = pd.Series(s.values[mask], index=next_td(avail[mask], TD))
    return sig[~sig.index.duplicated(keep='last')]


def daily_sig(s, plus=2):
    """일 값(관측일) → 관측 다음다음 거래일부터(+2)."""
    s = s.dropna()
    pos = np.minimum(TD.searchsorted(s.index, side='right') + plus - 1, len(TD) - 1)
    sig = pd.Series(s.values, index=TD[pos])
    sig = sig[~sig.index.duplicated(keep='last')]
    return sig


def run_monthly(key, A, B, avail_fn, targets):
    for nm, s in (('A', A), ('B', B)):
        sig = monthly_sig(s, avail_fn)
        for t in targets:
            rows = test(sig, px(t), (21, 42, 63), (1, 2, 3))   # 월 관측 — 블록 1·2·3달
            res[f'{key}|{t}|{nm}'] = {'rows': rows, **verdict(rows)}


def run_daily(key, A, B, targets, plus=2):
    for nm, s in (('A', A), ('B', B)):
        sig = daily_sig(s, plus)
        for t in targets:
            rows = test(sig, px(t), (5, 20, 40), (5, 20, 40))
            res[f'{key}|{t}|{nm}'] = {'rows': rows, **verdict(rows)}




def mstart(y, m):
    return pd.Timestamp(year=y, month=m, day=1)


def yoy3(s):
    """월 시리즈 → 3개월 합 전년비(%)."""
    s3 = s.rolling(3).sum()
    return (s3 / s3.shift(12) - 1) * 100


def m_avail(day, plus=1):
    return lambda d: (d + pd.DateOffset(months=plus)).replace(day=day)


res = {}
TD = px('SPY').index
meta = {}

# ---- TWO 대만 수출수주(ICT+전자) — m월 → m+1월 20일 ----
def tw(path):
    df = pd.read_csv(os.path.join(D, path), encoding='utf-8-sig', dtype=str)
    v = {}
    for p, x in zip(df.iloc[:, 2], df.iloc[:, 3]):
        y = int(p[:3]) + 1911; m = int(p[3:])
        v[mstart(y, m)] = float(x)
    return pd.Series(v).sort_index()
two = (tw('tw_ict.csv') + tw('tw_elec.csv')).dropna()
A = yoy3(two); B = A - A.shift(3)
meta['TWO'] = {'end': str(two.index[-1].date()), 'last_A': round(float(A.iloc[-1]), 1), 'last_B': round(float(B.iloc[-1]), 1)}
run_monthly('TWO', A, B, m_avail(20), ['SMH', 'NVDA', 'TSM'])

# ---- SEAJ 3MMA 판매액 전년비 — m월 → m+1월 26일 ----
import xlrd
sh = xlrd.open_workbook(os.path.join(D, 'seaj.xls')).sheet_by_index(0)
v = {}; y = None
for r in range(6, sh.nrows):
    yy, mm, bill, g = sh.cell_value(r, 0), sh.cell_value(r, 1), sh.cell_value(r, 4), sh.cell_value(r, 5)
    if yy not in ('', None): y = int(yy)
    if mm in ('', None) or g in ('', None) or y is None: continue
    mm = int(float(''.join(ch for ch in str(mm) if ch.isdigit() or ch == '.')))   # '8R' = 수정 표시
    v[mstart(y, mm)] = float(g) * 100
A = pd.Series(v).sort_index(); B = A - A.shift(3)
meta['SEAJ'] = {'end': str(A.index[-1].date()), 'last_A': round(float(A.iloc[-1]), 1), 'last_B': round(float(B.iloc[-1]), 1)}
run_monthly('SEAJ', A, B, m_avail(26), ['SMH', 'MU', 'AMAT'])

# ---- VIX1D — d일 → 다음 거래일 ----
vd = pd.read_csv(os.path.join(D, 'vix1d.csv'))
vd = pd.Series(vd.CLOSE.values, index=pd.to_datetime(vd.DATE, format='%m/%d/%Y')).astype(float)
vd = vd[~vd.index.duplicated(keep='last')].sort_index()
vx = pd.read_csv(os.path.join(D, 'fred_VIXCLS.csv'))
vx = pd.Series(vx['value'].values, index=pd.to_datetime(vx['date'])).astype(float)
vx = vx[~vx.index.duplicated(keep='last')].sort_index()
j = pd.concat([vd.rename('d'), vx.rename('v')], axis=1, join='inner').dropna()
A = np.log(j.d / j.v).rolling(5).mean()
lv = np.log(vd).rolling(5).mean(); B = lv - lv.shift(20)
meta['VIX1D'] = {'end': str(vd.index[-1].date()), 'last_A': round(float(A.dropna().iloc[-1]), 3), 'last_B': round(float(B.dropna().iloc[-1]), 3), 'last_vix1d': float(vd.iloc[-1])}
run_daily('VIX1D', A, B, ['SPY', 'QQQ', 'SMH'], plus=1)

# ---- SOFR − IORB · SRF — d일 → 다음 거래일 ----
so = pd.Series({pd.Timestamp(r['effectiveDate']): r['percentRate'] for r in json.load(open(os.path.join(D, 'sofr.json')))['refRates']}).sort_index()
ef = json.load(open(os.path.join(D, 'effr.json')))['refRates']
iorb = pd.Series({pd.Timestamp(r['effectiveDate']): r['targetRateTo'] - 0.10 for r in ef}).sort_index()
sp = (so - iorb.reindex(so.index).ffill()).dropna()
A = sp.rolling(20).mean(); B = A - A.shift(20)
meta['SOFR'] = {'end': str(sp.index[-1].date()), 'last_spread': round(float(sp.iloc[-1]), 3), 'last_A': round(float(A.iloc[-1]), 3), 'last_B': round(float(B.iloc[-1]), 3)}
run_daily('SOFR', A, B, ['QQQ', 'SMH', 'NVDA'], plus=1)
sr = pd.Series({pd.Timestamp(k): v for k, v in json.load(open(os.path.join(D, 'srf_daily.json'))).items()}).sort_index() / 1e8
A = np.log1p(sr.rolling(20).sum()); B = A - A.shift(20)
meta['SRF'] = {'end': str(sr.index[-1].date()), 'last_20d_sum_eok': round(float(sr.iloc[-20:].sum()), 1), 'last_A': round(float(A.iloc[-1]), 3), 'last_B': round(float(B.iloc[-1]), 3)}
run_daily('SRF', A, B, ['QQQ', 'SMH', 'NVDA'], plus=1)

# ---- 대만 월매출 EMC·CSUN·CHPT — m월 → m+1월 10일 ----
def fm(code):
    v = {mstart(r['revenue_year'], r['revenue_month']): float(r['revenue']) for r in json.load(open(os.path.join(D, f'fm_{code}.json')))['data']}
    return pd.Series(v).sort_index()
yoys = {}
for key, code, tg in (('EMC', '2383', ['SMH', 'NVDA', 'QQQ']), ('CSUN', '2467', ['SMH', 'TSM', 'AMAT']), ('CHPT', '6510', ['SMH', 'NVDA', 'TSM'])):
    s = fm(code); A = yoy3(s); B = A - A.shift(3); yoys[key] = (A, B)
    meta[key] = {'end': str(s.index[-1].date()), 'last_A': round(float(A.iloc[-1]), 1), 'last_B': round(float(B.iloc[-1]), 1)}
    run_monthly(key, A, B, m_avail(10), tg)
m = fm('6223'); mA = yoy3(m); mB = mA - mA.shift(3)
k = mA.index >= START
meta['CHPT']['corr_mpi'] = {'A': round(float(spearmanr(yoys['CHPT'][0][k], mA[k], nan_policy='omit').statistic), 2),
                            'B': round(float(spearmanr(yoys['CHPT'][1][k], mB[k], nan_policy='omit').statistic), 2)}

# ---- HOODM 로빈후드 신용잔액 — m월 → 실제 보도일(모르면 m+1월 15일) ----
def _pubday(t):
    """'Sept. 09, 2024'·'March 13, 2023' → 날짜(달 이름 앞 세 글자로 읽음)."""
    mo, dd, yy = t.replace(',', '').replace('.', '').split()
    return pd.Timestamp(year=int(yy), month=['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'].index(mo[:3].lower()) + 1, day=int(dd))


rv = json.load(open(os.path.join(D, 'rh_vals.json')))
val, pub = {}, {}
for ym, x in rv.items():
    d = pd.Timestamp(ym + '-01')
    cur = (x['table'] or [x['text']])[0] if (x['table'] or x['text']) else None
    if cur: val[d] = float(cur)
    if x.get('pub'): pub[d] = _pubday(x['pub'])
    if x['table']:
        p = d - pd.DateOffset(months=1); val.setdefault(p, float(x['table'][1]))
        pub.setdefault(p, pub.get(d))   # 분기말 달은 다음 달 보도에서 처음 알 수 있다고 봄(보수적)
        q = d - pd.DateOffset(months=12); val.setdefault(q, float(x['table'][2]))
hs = pd.Series(val).sort_index()
full = pd.date_range(hs.index[0], hs.index[-1], freq='MS')
hs = hs.reindex(full)
gaps = [str(i.date()) for i in hs.index[hs.isna()]]
hs = hs.interpolate(limit=1, limit_area='inside')
A = np.log(hs).diff(); B = np.log(hs).diff(3)
pubs = {d: (pub.get(d) or (d + pd.DateOffset(months=1)).replace(day=15)) for d in hs.index}
for g in gaps:   # 보간한 달은 다음 달 값이 나온 날 알 수 있음
    gd = pd.Timestamp(g); nd = gd + pd.DateOffset(months=1)
    pubs[gd] = max(pubs[gd], pubs.get(nd, pubs[gd]))
meta['HOODM'] = {'end': str(hs.index[-1].date()), 'gaps_filled': gaps, 'last_bn': float(hs.iloc[-1]), 'last_A': round(float(A.iloc[-1]), 3), 'last_B': round(float(B.iloc[-1]), 3)}
run_monthly('HOODM', A, B, lambda d: pubs[d], ['ARKK', 'SMH', 'QQQ'])

print(json.dumps({'meta': meta, 'res': res}, ensure_ascii=False, default=str))
