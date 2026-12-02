"""핵심 매크로 후보 시험(2026-12-03) — 사전등록: 허브 core/factors/macro_trial_2026-12-03_사전등록.md"""
# 자료: FRED fredgraph·ALFRED(GDPNOW 매주 판별 2016-05~)·야후(^GSPC ^NDX ^MOVE)·CBOE VIX9D·CFTC TFF(13874A)·FiscalData debt_to_penny·Polymarket prices-history를 R 폴더에 받아 둔 뒤 실행(받는 코드는 core/data/macro_us.py와 같은 주소).
import json, sys, glob, os
import numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/seoks/scripts')
import liq2 as L2
R = '/tmp/claude-0/mt/raw'
def fred(s):
    d = pd.read_csv(f'{R}/fred_{s}.csv'); d.columns = ['d', 'v']
    d['v'] = pd.to_numeric(d['v'], errors='coerce'); d['d'] = pd.to_datetime(d['d'])
    return d.dropna().set_index('d')['v']
def yahoo(s):
    j = json.load(open(f'{R}/y_{s}.json'))['chart']['result'][0]
    t = pd.to_datetime(j['timestamp'], unit='s').normalize()
    c = j['indicators']['quote'][0]['close']
    x = pd.Series(c, index=t, dtype=float).dropna(); return x[~x.index.duplicated(keep='last')]
spx, ndx = yahoo('GSPC'), yahoo('NDX')
tdays = spx.index[spx.index >= '2005-01-01']
WIN, MINP = 756, 252
def rpct(x): return x.rolling(WIN, min_periods=MINP).rank(pct=True) * 100
END = tdays[-1] + pd.Timedelta(days=3)
BIDX = pd.bdate_range('2005-01-03', END)
def at(s, lag):  # 공개 지연(일) 반영 후 영업일로 채움
    s = s.dropna().copy(); s.index = s.index + pd.Timedelta(days=lag)
    s = s[~s.index.duplicated(keep='last')]
    return s.reindex(s.index.union(BIDX)).ffill().reindex(BIDX)
# ---------------- 후보 원값(부호 맞춤: 위험이 줄고 돈이 풀리는 쪽 +)
C = {}
move = at(yahoo('MOVE'), 1); C['M1'] = -(move - move.shift(60))
v9 = pd.read_csv(f'{R}/cboe_VIX9D.csv'); v9.index = pd.to_datetime(v9['DATE'], format='%m/%d/%Y'); v9 = v9['CLOSE'].astype(float)
v3m = fred('VXVCLS')
C['M2'] = -(at(v9, 1) / at(v3m, 1))
# M3 GDPNow 판별
rows = []
for f in sorted(glob.glob(f'{R}/gdpnow/*.csv')):
    if os.path.getsize(f) < 30: continue
    d = pd.read_csv(f); d.columns = ['q', 'v']
    d = d.dropna()
    if not len(d): continue
    rows.append((pd.Timestamp(os.path.basename(f)[:10]), d['q'].iloc[-1], float(d['v'].iloc[-1])))
g = pd.DataFrame(rows, columns=['vd', 'q', 'v']).set_index('vd')
gv = at(g['v'], 1); gq = g['q'].copy(); gq.index = gq.index + pd.Timedelta(days=1)
gq = gq.reindex(gq.index.union(BIDX)).ffill().reindex(BIDX)
C['M3'] = (gv - gv.shift(20)).where(gq == gq.shift(20))
# M4 COT
cf = pd.DataFrame(json.load(open(f'{R}/cftc_es.json')))
cf.index = pd.to_datetime(cf['report_date_as_yyyy_mm_dd'].str[:10])
for k in ['open_interest_all', 'lev_money_positions_long', 'lev_money_positions_short', 'asset_mgr_positions_long', 'asset_mgr_positions_short']:
    cf[k] = cf[k].astype(float)
lev_net = (cf['lev_money_positions_long'] - cf['lev_money_positions_short']) / cf['open_interest_all'] * 100
am_net = (cf['asset_mgr_positions_long'] - cf['asset_mgr_positions_short']) / cf['open_interest_all'] * 100
C['M4'] = -at(lev_net, 3)   # 순포지션 수준(백분위는 공통 단계에서) — 역발상
# M5 지준
res = at(fred('WRESBAL'), 1); C['M5'] = (res / res.shift(65) - 1) * 100
# M6 ECB+BOJ 달러
ecb = at(fred('ECBASSETSW'), 4) * at(fred('DEXUSEU'), 1)        # 백만 달러
boj = at(fred('JPNASSETS'), 45) * 100 / at(fred('DEXJPUS'), 1)  # 억 엔 → 백만 달러(1억 엔=100백만 엔)
cb = ecb + boj; C['M6'] = (cb / cb.shift(65) - 1) * 100
# M7 대중 보유 국가부채 20영업일 변화율
dp = pd.DataFrame(json.load(open(f'{R}/debt_penny.json'))['data'])
dp.index = pd.to_datetime(dp['record_date']); dpub = at(pd.to_numeric(dp['debt_held_public_amt'], errors='coerce'), 1)
C['M7'] = -((dpub / dpub.shift(20) - 1) * 100)
# M8 SOFR − 역레포 금리
spr = at(fred('SOFR'), 1) - at(fred('RRPONTSYAWARD'), 1)
C['M8'] = -((spr - spr.shift(60)) * 100)
# M9 5y5y 60일 변화(부호 +로 둠: 기대인플레 상승 = +; '−' 판은 반대 부호)
f5 = at(fred('T5YIFR'), 1); C['M9+'] = (f5 - f5.shift(60)) * 100; C['M9-'] = -C['M9+']
P = {k: rpct(v) for k, v in C.items()}
# ---------------- 유동성 2판 6지표(같은 코드)
F2 = {s: fred(s) for s in L2.SERIES}
L2.START = '2005-01-03'
c6 = L2.raw_changes(F2, end=END)
p6 = c6.apply(rpct).reindex(BIDX)
def axis(pdf, minn):
    m = pdf.mean(axis=1).where(pdf.notna().sum(axis=1) >= minn)
    return 1 + 4 * rpct(m) / 100
ax6 = axis(p6, 4)
# ---------------- 앞날 수익
def fwd(px, h):
    return (px.shift(-h) / px - 1).reindex(tdays)
FW = {f'spx{h}': fwd(spx, h) for h in (20, 60)} | {f'ndx{h}': fwd(ndx, h) for h in (20, 60)}
past5 = (spx / spx.shift(5) - 1).reindex(tdays)
def on_t(x): return x.reindex(x.index.union(tdays)).ffill(limit=5).reindex(tdays)
def sp(a, b, start=None, end=None):
    d = pd.DataFrame({'a': a, 'b': b}).dropna()
    if start: d = d[d.index >= start]
    if end: d = d[d.index <= end]
    if len(d) < 60: return None, len(d)
    return round(float(d['a'].rank().corr(d['b'].rank())), 3), len(d)
LAST_FWD60 = FW['spx60'].dropna().index[-1]
REC26 = tdays[tdays <= LAST_FWD60][-130]
def stats(score):
    s = on_t(score)
    first = s.dropna().index.min()
    long_start = max(pd.Timestamp('2009-01-01'), first) if first is not None else None
    o = {'자료_시작(백분위)': None if first is None else str(first.date()), '장기_시작': None if long_start is None else str(long_start.date())}
    for k, f in FW.items():
        o[f'{k}_장기'] = sp(s, f, long_start)[0]
        o[f'{k}_현행'] = sp(s, f, '2023-09-21')[0]
        o[f'{k}_최근26주'] = sp(s, f, REC26)[0]
    o['같은주_동행'] = sp(s, past5, long_start)[0]
    return o
# 풍향계(심리 0.6)
S = json.load(open('/home/claude/seoks/data/series.json'))
sd = pd.to_datetime(S['dates']); tc = pd.Series(S['cols']['tc'], index=sd, dtype=float)
sspx = pd.Series(S['cols']['spx'], index=sd, dtype=float); sndx = pd.Series(S['cols']['ndx'], index=sd, dtype=float)
sent = (5 - tc) / 4 * 100
def wind_corr(lqax, rnd=True):
    l = lqax.reindex(lqax.index.union(sd)).ffill(limit=3).reindex(sd)
    if rnd: l = l.round(1)
    w = (0.6 * sent + 0.4 * (l - 1) / 4 * 100).clip(0, 100)
    o = {}
    for nm, px in (('spx', sspx), ('ndx', sndx)):
        for h in (20, 60):
            f = px.shift(-h) / px - 1
            o[f'{nm}{h}'] = sp(w, f, '2023-09-21')[0]
    return o
def axis_long(lqax):
    s = on_t(lqax); o = {}
    for k in ('spx60', 'ndx60', 'spx20', 'ndx20'):
        o[k] = sp(s, FW[k], '2009-01-01')[0]
    o['평균60'] = round((o['spx60'] + o['ndx60']) / 2, 3)
    return o
base_w = wind_corr(ax6); base_w_raw = wind_corr(ax6, rnd=False)
base_ax = axis_long(ax6)
out = {'기준_6지표': {'풍향계_2023-09~(lq 0.1 반올림)': base_w, '풍향계_2023-09~(반올림 안 함)': base_w_raw, '축_2009~': base_ax,
                   '축_개별': stats(ax6)}, '최근26주_시작': str(REC26.date()), '앞날수익_마지막표본': str(LAST_FWD60.date()), '후보': {}}
def judge(st):
    keys8 = [f'{k}_{p}' for k in FW for p in ('장기', '현행')]
    v8 = [st[k] for k in keys8]
    c1 = all(v is not None and v >= 0 for v in v8)
    lfwd = [st[f'{k}_장기'] for k in FW if st[f'{k}_장기'] is not None]
    c3 = not (st['같은주_동행'] is not None and abs(st['같은주_동행']) >= 0.25 and (np.mean(lfwd) if lfwd else 0) < 0.05)
    r = [st['spx60_최근26주'], st['ndx60_최근26주']]
    c4 = not all(x is not None and x < -0.30 for x in r)
    return c1, c3, c4
for k in ['M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'M7', 'M8', 'M9+', 'M9-']:
    st = stats(P[k]); c1, c3, c4 = judge(st)
    p7 = p6.copy(); p7[k] = P[k]
    ax7 = axis(p7, 5)
    w7 = wind_corr(ax7); a7 = axis_long(ax7)
    c2a = w7['spx60'] is not None and w7['spx60'] >= base_w['spx60']
    c2b = a7['평균60'] is not None and a7['평균60'] > base_ax['평균60']
    passed = c1 and c3 and c4
    cur = P[k].dropna()
    out['후보'][k] = {'개별': st, '잣대1_방향': c1, '잣대3_잡음통과': c3, '잣대4_확인통과': c4,
                      '2판에_더함': {'풍향계_2023-09~': w7, '축_2009~': a7, '잣대2a': c2a, '잣대2b': c2b},
                      '판정': ('통과·개선' if passed and c2a and c2b else '통과(개선 없음 — 표시 전용)' if passed else '탈락(표시 전용)'),
                      '지금_백분위': None if cur.empty else round(float(cur.iloc[-1]), 1), '지금_날짜': None if cur.empty else str(cur.index[-1].date()),
                      '지금_원값': None if C[k].dropna().empty else round(float(C[k].dropna().iloc[-1]), 3)}
json.dump(out, open('/tmp/claude-0/mt/result.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out['기준_6지표'], ensure_ascii=False))
for k, v in out['후보'].items():
    st = v['개별']
    print(k, v['판정'], '| 장기 s20/s60/n20/n60', st['spx20_장기'], st['spx60_장기'], st['ndx20_장기'], st['ndx60_장기'], '| 현행', st['spx20_현행'], st['spx60_현행'], st['ndx20_현행'], st['ndx60_현행'], '| 26주60', st['spx60_최근26주'], st['ndx60_최근26주'], '| 동행', st['같은주_동행'], '| +풍향계s60', v['2판에_더함']['풍향계_2023-09~']['spx60'], '축60', v['2판에_더함']['축_2009~']['평균60'], '| 시작', st['장기_시작'])
# ---------------- 참고: 통과 셋(M3·M5·M6)을 모두 더한 판(채택 판단 아님, 사전등록 마지막 줄)
p9 = p6.copy()
for k in ['M3', 'M5', 'M6']: p9[k] = P[k]
ax9 = axis(p9, 6)
out['참고_M3M5M6_모두'] = {'풍향계_2023-09~': wind_corr(ax9), '축_2009~': axis_long(ax9)}
# ---------------- E1·E2 사건 확률(결과만)
import re
H = json.load(open(f'{R}/pm/hist.json'))
def ser(h):
    if not h: return pd.Series(dtype=float)
    s = pd.Series({pd.Timestamp(x['t'], unit='s').normalize(): float(x['p']) for x in h}); return s.sort_index()
def chain_rec():
    parts = [('us-recession-in-2024-1', None, '2024-12-31'), ('us-recession-in-2025', '2025-01-08', '2025-12-31'), ('us-recession-by-end-of-2026', '2026-01-01', None)]
    segs = []
    for slug, a, b in parts:
        s = ser(H[slug][0]['hist'])
        if a: s = s[s.index >= a]
        if b: s = s[s.index <= b]
        segs.append(s)
    return segs
def cuts(slug):
    df = {}
    for m in H[slug]:
        n = int(re.match(r'\d+', m['label']).group())
        df[n] = ser(m['hist'])
    d = pd.DataFrame(df).ffill()
    w = d.div(d.sum(axis=1), axis=0)
    return (w * pd.Series({c: c for c in d.columns})).sum(axis=1)
def chg5(segs, sign):
    out_s = []
    for s in segs:
        s2 = s.reindex(s.index.union(tdays)).ffill(limit=3).reindex(tdays).dropna()
        s2 = s2[(s2.index >= s.index.min()) & (s2.index <= s.index.max())]
        out_s.append(sign * (s2 - s2.shift(5)))
    return pd.concat(out_s).sort_index()
segs_c = [cuts('how-many-fed-rate-cuts-this-year')[:'2024-12-31'], cuts('how-many-fed-rate-cuts-in-2025')['2025-01-01':'2025-12-31'], cuts('how-many-fed-rate-cuts-in-2026')['2026-01-01':]]
E = {'E1': chg5(chain_rec(), -1), 'E2': chg5(segs_c, +1)}
out['사건확률_결과만'] = {}
for k, s in E.items():
    o = {'표본_시작': str(s.dropna().index.min().date()), '표본수': int(s.dropna().shape[0])}
    for kk, f in FW.items(): o[kk] = sp(s, f)[0]
    o['같은주_동행'] = sp(s, past5)[0]
    out['사건확률_결과만'][k] = o
json.dump(out, open('/tmp/claude-0/mt/result.json', 'w'), ensure_ascii=False, indent=1)
print('M3M5M6', out['참고_M3M5M6_모두']); print('E', out['사건확률_결과만'])
