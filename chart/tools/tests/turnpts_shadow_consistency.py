# 변곡점 회차 그림자 panic_rebound_loser — 매일 기록 함수(xsig.panic_rebound_loser_day, 최근 320봉만)가
# 백테스트 원식(turnpts.build_ctx + turnpts_buy.panic_rebound_loser + turnpts.first_day, 전체 기간)과 같은 종목을 켜는지 검사.
# 자료: stock/data/px(조정 종가, 있는 종목만 — 시장 폭 값은 실제 517종목과 다르지만 두 계산에 같은 자료를 넣어 식이 같은지만 본다).
# 돌리기: python3 chart/tools/tests/turnpts_shadow_consistency.py   (공포 국면 2008·2009·2011·2020·2022 날짜 + 최근 250거래일)
import json, sys, os, datetime as dt
import pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'chart', 'tools'))
import turnpts as TP, turnpts_buy as TB, xsig as XS


def px(name):
    p = os.path.join(ROOT, 'stock', 'data', 'px', f'{name}.json')
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    s = str(d['d0']); cur = dt.date(int(s[:4]), int(s[4:6]), int(s[6:])); dates = [cur]
    for g in d['dd'][:len(d['c']) - 1]:
        cur += dt.timedelta(days=g); dates.append(cur)
    return pd.Series(d['c'], index=pd.to_datetime(dates), dtype='float64')


U = json.load(open(os.path.join(ROOT, 'chart', 'db', 'universe.json')))
data = {}
for t in [x['t'] for x in U['list'] if not x.get('auto')]:
    c = px(t)
    if c is not None and len(c) >= 300:
        c = c[c.index >= '2003-01-01']
        data[t] = pd.DataFrame({'o': c, 'h': c, 'l': c, 'c': c, 'v': 1.0})
spy = px('SPY')
if spy is None:   # SPY 파일이 없으면 기준 날짜는 종목 합집합으로
    idx = sorted(set().union(*[d.index for d in data.values()]))
    spy = pd.Series(1.0, index=pd.DatetimeIndex(idx))
spy = spy[spy.index >= '2003-01-01']
spy = pd.DataFrame({'o': spy, 'h': spy, 'l': spy, 'c': spy, 'v': 1.0})
vix = px('IDX_VIX')
ctx = TP.build_ctx(data, spy, vix, {})
ref = {t: TP.first_day(TB.panic_rebound_loser(d, ctx).reindex(d.index)) for t, d in data.items()}
print('종목', len(data), '· 전체 기간 사건', sum(int(s.sum()) for s in ref.values()))

days = set()
for t, s in ref.items():
    days |= set(s.index[s])
alld = ctx['C'].index
days |= set(alld[-250:])
for y0, y1 in (('2008-09-01', '2009-06-30'), ('2011-08-01', '2011-12-31'), ('2020-02-15', '2020-06-30'), ('2022-05-01', '2022-11-30')):
    days |= set(alld[(alld >= y0) & (alld <= y1)])
days = sorted(d for d in days if d >= alld[300])

bad = hit = 0
for D in days:
    closes = {t: d['c'][d.index <= D].iloc[-XS.PANIC_BARS:] for t, d in data.items() if (d.index <= D).any()}
    on, mk = XS.panic_rebound_loser_day(closes, vix[vix.index <= D])
    want = sorted(t for t, s in ref.items() if D in s.index and bool(s.loc[D]))
    if on != want:
        bad += 1
        print('불일치', D.date(), '매일', on[:8], '전체', want[:8])
    hit += len(on)
print('검사한 날', len(days), '· 켜진 종목-날', hit, '· 불일치 날', bad)
sys.exit(1 if bad else 0)
