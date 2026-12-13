# 변곡점 회차 그림자 panic_rebound_loser — 매일 기록 함수가 백테스트 원식과 같은 종목을 켜는지 검사.
# 원식 = turnpts.build_ctx + turnpts_buy.panic_rebound_loser + turnpts.first_day.
# 자료: stock/data/px(조정 종가, 있는 종목만 — 시장 폭 값은 실제 517종목과 다르지만 두 계산에 같은 자료를 넣어 식이 같은지만 본다).
# 돌리기: python3 chart/tools/tests/turnpts_shadow_consistency.py   (약 2~3분)
#
# A. 식 일치 + 미래 봉 섞임: 전체 기간 원식(모든 종목) vs xsig.panic_rebound_loser_day(종가에 기준일 뒤 10봉을 일부러 붙여 넣고 asof=D).
#    공포 국면 2008·2009·2011·2020·2022 + 최근 250거래일 + 사건 난 날.
# B. 운영 경로 일치(2026-12-13 아스트라 must_fix): 운영과 같은 기준일·종목 선택(xsig.panic_pick — 비자동 종목, 기준일 이하로 자른 뒤
#    300봉 이상, 묵은 종목 STALE_BD 제외)·xsig.panic_shadow_day(VIX 기준일 검사·결과 날짜 = 기준일 검사)를 쓴 값 vs
#    그날 같은 종목 집합만 넣고 기준일까지 자른 원식(최근 700거래일 — 매일 함수의 320봉보다 길게). 사건 난 날 + 공포 국면 5일 간격.
#    (시장 폭 분모 최소 종목 수 PANIC_MIN_N 300은 이 150종목 자료에서 못 채워 여기서만 100으로 낮춘다 — 결손 판정은 turnpts_shadow_ops.py.)
import json, sys, os, datetime as dt
import pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'chart', 'tools'))
import turnpts as TP, turnpts_buy as TB, xsig as XS

STALE_BD = 3   # chart/tools/engine.py STALE_BD와 같게(아래에서 확인)
assert f'STALE_BD = {STALE_BD}' in open(os.path.join(ROOT, 'chart', 'tools', 'engine.py'), encoding='utf-8').read(), 'engine STALE_BD 바뀜 — 검사도 맞출 것'


def px(name):
    p = os.path.join(ROOT, 'stock', 'data', 'px', f'{name}.json')
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    s = str(d['d0']); cur = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); dates = [cur]
    for g in d['dd'][:len(d['c']) - 1]:
        cur += dt.timedelta(days=g); dates.append(cur)
    return pd.Series(d['c'], index=pd.to_datetime(dates), dtype='float64')


def frame(c):
    return pd.DataFrame({'o': c, 'h': c, 'l': c, 'c': c, 'v': 1.0})


U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
raw = {}
for t in [x['t'] for x in U['list'] if not x.get('auto')]:   # 운영과 같게 자동 차트 종목 제외
    c = px(t)
    if c is not None:
        raw[t] = c[c.index >= '2003-01-01']
data = {t: frame(c) for t, c in raw.items() if len(c) >= 300}
spy = px('SPY')
if spy is None:   # SPY 파일이 없으면 기준 날짜는 종목 합집합으로
    idx = sorted(set().union(*[d.index for d in data.values()]))
    spy = pd.Series(1.0, index=pd.DatetimeIndex(idx))
spy = frame(spy[spy.index >= '2003-01-01'])
vix = px('IDX_VIX')
ctx = TP.build_ctx(data, spy, vix, {})
ref = {t: TP.first_day(TB.panic_rebound_loser(d, ctx).reindex(d.index)) for t, d in data.items()}
print('종목', len(data), '· 전체 기간 사건', sum(int(s.sum()) for s in ref.values()))

alld = ctx['C'].index
evdays = set()
for t, s in ref.items():
    evdays |= set(s.index[s])
CRISIS = (('2008-09-01', '2009-06-30'), ('2011-08-01', '2011-12-31'), ('2020-02-15', '2020-06-30'), ('2022-05-01', '2022-11-30'))

# ── A. 식 일치 + 미래 봉 섞임 ──
days = set(evdays) | set(alld[-250:])
for y0, y1 in CRISIS:
    days |= set(alld[(alld >= y0) & (alld <= y1)])
days = sorted(d for d in days if d >= alld[300])
badA = hitA = 0
for D in days:
    closes = {}
    for t, d in data.items():
        c = d['c']
        k = c.index.searchsorted(D, side='right')
        if k:   # 기준일까지 320봉 + 기준일 뒤 10봉(미래 봉)을 일부러 섞는다 — asof=D가 잘라 내야 함
            closes[t] = c.iloc[max(0, k - XS.PANIC_BARS):k + 10]
    on, mk = XS.panic_rebound_loser_day(closes, vix.iloc[:vix.index.searchsorted(D, side='right') + 10], D)
    want = sorted(t for t, s in ref.items() if D in s.index and bool(s.loc[D]))
    if on != want or mk.get('date') != str(D.date()):
        badA += 1
        print('A 불일치', D.date(), mk.get('date'), '매일', on[:8], '전체', want[:8])
    hitA += len(on)
print('A 식 일치(미래 10봉 섞음) · 검사한 날', len(days), '· 켜진 종목-날', hitA, '· 불일치 날', badA)

# ── B. 운영 경로 일치 ──
REG = {'signals': [{'id': XS.PANIC_ID, 'status': 'shadow', 'shadow_start': '2000-01-01'}]}
daysB = set(evdays)
for y0, y1 in CRISIS:
    daysB |= set(alld[(alld >= y0) & (alld <= y1)][::5])
daysB = sorted(d for d in daysB if d >= alld[300])
badB = hitB = miss = 0
for D in daysB:
    picked = {t: XS.panic_pick(c, D, STALE_BD) for t, c in raw.items()}
    picked = {t: s for t, s in picked.items() if s is not None}
    r = XS.panic_shadow_day(picked, vix, D, REG, min_n=100)
    on, mk = r
    if on is None:
        miss += 1
        print('B 결손', D.date(), mk)
        continue
    sub = {t: frame(raw[t][raw[t].index <= D]) for t in picked}
    lo = alld[max(0, alld.searchsorted(D) - 700)]
    sub = {t: d[d.index >= lo] for t, d in sub.items()}
    sp = spy[(spy.index >= lo) & (spy.index <= D)]
    cx = TP.build_ctx(sub, sp, vix[vix.index <= D], {})
    want = sorted(t for t, d in sub.items() if bool(TP.first_day(TB.panic_rebound_loser(d, cx).reindex(d.index)).iloc[-1]) and d.index[-1] == D)
    if on != want or mk['date'] != str(D.date()):
        badB += 1
        print('B 불일치', D.date(), '운영', on[:8], '원식', want[:8])
    hitB += len(on)
print('B 운영 경로 일치 · 검사한 날', len(daysB), '· 켜진 종목-날', hitB, '· 결손', miss, '· 불일치 날', badB)
sys.exit(1 if (badA or badB or miss) else 0)
