"""새 지표 탐사 20261215 서버 원천 시험 — 사전등록 `20261215-사전등록.md`(+correction 12/15 20:20) 그대로. fasttrack_20261211_server.py를 본뜸.
사용: python3 fasttrack_20261215_server.py <자료 폴더>
  privsatime.xlsx = Census C30 민간 SAAR 표 · hs_imports.json = Comtrade 미국 HS6 월 수입액 · bulk930.json = EIA-930 묶음 CSV 요약(DOM 심야·ERCO 배터리 방전·가스)
  erco_daily.csv = EIA-930 ERCO 일 수요 · e860.json = EIA-860M 월별 NG 계획 발전기 — 가격은 저장소 stock/data/px/<티커>.json
결과: 표준 출력 JSON. 규칙 원본 core/factors/README.md 5절.
"""
import json, sys, os, datetime as dt
import numpy as np, pandas as pd
from scipy.stats import spearmanr

D = sys.argv[1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
START = pd.Timestamp('2024-12-01')
RNG = np.random.default_rng(20261215)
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





def xlsx_rows(path, sheet_idx=0):
    """openpyxl 없이 xlsx 한 시트 → 줄 목록(칸 자리 지킴)."""
    import zipfile, re
    z = zipfile.ZipFile(path)
    ss = []
    if 'xl/sharedStrings.xml' in z.namelist():
        x = z.read('xl/sharedStrings.xml').decode('utf-8')
        for si in re.findall(r'<si>(.*?)</si>', x, re.S):
            ss.append(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S)))
    sh = sorted((n for n in z.namelist() if re.match(r'xl/worksheets/sheet\d+\.xml', n)), key=lambda n: int(re.search(r'(\d+)\.xml', n).group(1)))
    x = z.read(sh[sheet_idx]).decode('utf-8')
    out = []
    for row in re.findall(r'<row[^>]*>(.*?)</row>', x, re.S):
        cells = {}
        for attrs, body in re.findall(r'<c([^>]*?)(?:/>|>(.*?)</c>)', row, re.S):
            r = re.search(r'r="([A-Z]+)\d+"', attrs)
            v = re.search(r'<v>(.*?)</v>', body or '', re.S); v = v.group(1) if v else ''
            if 't="s"' in attrs and v: v = ss[int(v)]
            if r:
                n = 0
                for ch in r.group(1): n = n * 26 + ord(ch) - 64
                cells[n - 1] = v
        out.append([cells.get(i, '') for i in range(max(cells) + 1)] if cells else [])
    return out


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


def run_daily(key, A, B, targets):
    for nm, s in (('A', A), ('B', B)):
        sig = daily_sig(s)
        for t in targets:
            rows = test(sig, px(t), (5, 20, 40), (5, 20, 40))
            res[f'{key}|{t}|{nm}'] = {'rows': rows, **verdict(rows)}


res = {}
TD = px('SPY').index
meta = {}
# ---- C30DC 민간 데이터센터 건설 지출(월, SAAR) — m월 값은 m+2월 2일 이후 첫 거래일 ----
cr = xlsx_rows(os.path.join(D, 'privsatime.xlsx'))
hi = next(i for i, r in enumerate(cr[:10]) if r and r[0] == 'Date'); ci = cr[hi].index('Data center')
vals = {}
for r in cr[hi + 1:]:
    if len(r) > ci and r[0] and r[ci]:
        try:
            vals[pd.Timestamp(dt.datetime.strptime(r[0].rstrip('pr'), '%b-%y'))] = float(r[ci])
        except ValueError:
            pass
c30 = pd.Series(vals).sort_index()
A = c30 / c30.shift(12) - 1; B = A - A.shift(3)
run_monthly('C30DC', A, B, lambda d: d + pd.DateOffset(months=2, days=1), ('VRT', 'ETN', 'DLR'))
meta['c30_last'] = str(c30.index[-1].date()); meta['c30_now'] = float(c30.iloc[-1])
# ---- HSIMP AI 서버·처리장치 수입액(HS 847150+847180+847330, 월) — m+2월 10일 이후 첫 거래일 ----
hs = json.load(open(os.path.join(D, 'hs_imports.json')))
hs = pd.Series({pd.Timestamp(k[:4] + '-' + k[4:] + '-01'): sum(v.get(c, 0) for c in ('847150', '847180', '847330'))
                for k, v in hs.items() if all(c in v for c in ('847150', '847180', '847330'))}).sort_index()
s3 = hs.rolling(3).sum()
A = s3 / s3.shift(12) - 1; B = A - A.shift(3)
run_monthly('HSIMP', A, B, lambda d: d + pd.DateOffset(months=2, days=9), ('SMH', 'NVDA', 'QQQ'))
meta['hs_last'] = str(hs.index[-1].date())
# ---- EIA-930 묶음 요약 ----
bk = json.load(open(os.path.join(D, 'bulk930.json')))
# DOMN Dominion 심야(시 1~5) 평균 → 28일 평균
dom = pd.Series({pd.Timestamp(k): v[0] for k, v in bk['dom'].items() if v[1] >= 4}).sort_index()
dom = dom.reindex(pd.date_range(dom.index[0], dom.index[-1]))
d28 = dom.rolling(28, min_periods=20).mean()
A = d28 / d28.shift(364) - 1; B = A - A.shift(91)
run_daily('DOMN', A, B, ('CEG', 'XLU', 'DLR'))
domA = A
meta['dom_last'] = str(dom.dropna().index[-1].date())
# ERCO 일 수요 28일 평균
ed = pd.read_csv(os.path.join(D, 'erco_daily.csv'), parse_dates=['date']).set_index('date')['mwh'].astype(float).sort_index()
ed = ed.reindex(pd.date_range(ed.index[0], ed.index[-1]))
e28 = ed.rolling(28, min_periods=20).mean()
A = e28 / e28.shift(364) - 1; B = A - A.shift(91)
run_daily('ERCO', A, B, ('VST', 'XLU', 'GEV'))
both = pd.concat([domA.rename('d'), A.rename('e')], axis=1).dropna()
both = both[both.index >= START]
meta['dom_erco_corr_A'] = round(float(both.d.corr(both.e, method='spearman')), 3)
meta['erco_last'] = str(ed.dropna().index[-1].date())
# EBAT ERCO 배터리 방전 ÷ 가스(28일 합 비율)
bat = pd.Series({pd.Timestamp(k): v[0] for k, v in bk['bat'].items() if v[1] >= 20}).sort_index()
ng = pd.Series({pd.Timestamp(k): v for k, v in bk['ng'].items()}).sort_index()
df = pd.concat([bat.rename('b'), ng.rename('g')], axis=1)
df = df.reindex(pd.date_range(df.index[0], df.index[-1]))
df = df[df.index >= bat.index[0]]
ratio = df.b.rolling(28, min_periods=20).sum() / df.g.rolling(28, min_periods=20).sum()
A = ratio; B = ratio - ratio.shift(1).rolling(91, min_periods=80).mean()
run_daily('EBAT', A, B, ('VST', 'GEV', 'XLU'))
meta['ebat_last'] = str(df.dropna().index[-1].date()); meta['ebat_now'] = round(float(ratio.dropna().iloc[-1]), 4)
# ---- E860 EIA-860M 가스 계획(월) — m월 파일은 m+2월 1일 이후 첫 거래일 ----
e8 = json.load(open(os.path.join(D, 'e860.json')))
PLAN = {'P', 'L', 'T', 'U', 'V', 'TS'}; UC = {'U', 'V', 'TS'}
plan, slip = {}, {}
keys = sorted(e8)
for i, k in enumerate(keys):
    g = e8[k]
    plan[pd.Timestamp(k + '-01')] = sum(v[2] for v in g.values() if v[0] in PLAN)
    if i == 0:
        continue
    prev = e8[keys[i - 1]]
    uc = {gid: v for gid, v in g.items() if v[0] in UC}
    tot = sum(v[2] for v in uc.values())
    moved = sum(v[2] for gid, v in uc.items() if gid in prev and v[1] > prev[gid][1])
    slip[pd.Timestamp(k + '-01')] = moved / tot if tot else np.nan
plan = pd.Series(plan).sort_index(); slip = pd.Series(slip).sort_index()
A = plan / plan.shift(12) - 1; B = slip.rolling(3).mean()
run_monthly('E860', A, B, lambda d: d + pd.DateOffset(months=2), ('GEV', 'VST', 'CEG'))
meta['e860_last'] = keys[-1]; meta['e860_plan_mw_now'] = round(float(plan.iloc[-1])); meta['e860_slip3_now'] = round(float(B.iloc[-1]), 4)
meta['px_last'] = str(TD[-1].date()); meta['n_combos'] = sum(1 for k in res)
res['_meta'] = meta
print(json.dumps(res, ensure_ascii=False, indent=1))
