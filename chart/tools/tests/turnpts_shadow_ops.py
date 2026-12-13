# 변곡점 그림자 panic_rebound_loser 매일 기록 — 운영 안전 시험(2026-12-13 아스트라 검증 must_fix, 합성 자료라 몇 초).
#  1 미래 봉 섞임: 기준일 뒤 봉이 붙어 있어도 asof로 잘라 결과가 같고 결과 날짜 = 기준일
#  2 종목 선택: panic_pick — 기준일 이하로 자른 뒤 300봉 미만·묵은 종목(평일 3일 넘게 늦음) 제외
#  3 자료 결손: VIX 없음·VIX 기준일 값 없음·시장 폭 분모 부족·종가 마지막 날 ≠ 기준일 → 목록 None, state null + reason('안 켜짐' false와 구분)
#  4 shadow_start 전 날짜·그림자 아님 → None(기록 안 함)
#  5 log_day: 같은 기준일 재실행이 결손·실패·날짜 불일치면 기존 정상 기록(on·mkt) 보존, 처음이면 null + reason 기록,
#    안 넘어온 시장 문맥 기록도 보존, 정상 재실행은 덮어씀
#  6 원자적 쓰기: 저장 도중 실패해도 기존 파일 그대로, 임시 파일 안 남음
# 돌리기: python3 chart/tools/tests/turnpts_shadow_ops.py
import json, os, sys, tempfile, glob
import numpy as np, pandas as pd
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'chart', 'tools'))
import xsig as XS

bad = 0


def ok(cond, what):
    global bad
    print(('통과 ' if cond else '실패 ') + what)
    bad += 0 if cond else 1


# 합성 자료: 400 거래일, 320종목. 마지막 60일에 폭락 → 반등(공포 국면), VIX 40.
idx = pd.bdate_range('2024-01-01', periods=400)
rng = np.random.default_rng(7)
closes = {}
for i in range(320):
    base = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 400)))
    shock = np.ones(400)
    shock[330:380] = np.linspace(1, 0.55 if i % 3 == 0 else 0.8, 50)   # 1/3은 −45%, 나머지 −20%
    shock[380:] = np.linspace(0.6 if i % 3 == 0 else 0.85, 0.7 if i % 3 == 0 else 1.0, 20)
    closes[f'T{i:03d}'] = pd.Series(base * shock, index=idx)
vix = pd.Series(np.r_[np.full(370, 18.0), np.full(30, 40.0)], index=idx)
REG = {'signals': [{'id': XS.PANIC_ID, 'status': 'shadow', 'shadow_start': str(idx[300].date())}]}

# 1 미래 봉 섞임 — 기준일 D 뒤 15봉이 붙은 종가·VIX
found = None
for D in idx[380:385]:
    cut = {t: s[s.index <= D].iloc[-XS.PANIC_BARS:] for t, s in closes.items()}
    fut = {t: s[s.index <= idx[idx.get_loc(D) + 15]].iloc[-XS.PANIC_BARS - 15:] for t, s in closes.items()}
    a = XS.panic_shadow_day(cut, vix[vix.index <= D], D, REG)
    b = XS.panic_shadow_day(fut, vix, D, REG)
    ok(a == b and a[1]['date'] == str(D.date()) and a[1]['state'] is not None, f'1 미래 봉 섞여도 같은 결과·날짜 {D.date()} (켜짐 {len(a[0] or [])})')
    if a[0]:
        found = D
ok(found is not None, '1 합성 공포 국면에서 실제로 켜진 날이 있음(시험이 빈 결과만 비교하지 않음)')

# 2 종목 선택
D = idx[390]
s = closes['T000']
ok(XS.panic_pick(s, D) is not None and XS.panic_pick(s, D).index[-1] == D and len(XS.panic_pick(s, D)) == XS.PANIC_BARS, '2 기준일 이하로 잘라 최근 320봉')
ok(XS.panic_pick(s.iloc[-120:], D) is None, '2 기준일까지 300봉 미만이면 제외')
ok(XS.panic_pick(s[s.index <= idx[385]], D) is None, '2 마지막 봉이 평일 3일 넘게 늦으면(묵은 종목) 제외')
ok(XS.panic_pick(s[s.index <= idx[388]], D) is not None, '2 평일 2일 늦은 것은 포함(engine STALE_BD 3과 같게)')

# 3 자료 결손
cut = {t: x[x.index <= D] for t, x in closes.items()}
r = XS.panic_shadow_day(cut, None, D, REG)
ok(r[0] is None and r[1]['state'] is None and r[1]['reason'] == 'vix_missing', '3 VIX 없음 → null + vix_missing')
r = XS.panic_shadow_day(cut, vix[vix.index < D], D, REG)
ok(r[0] is None and r[1]['state'] is None and r[1]['reason'] == 'vix_stale', '3 VIX에 기준일 값 없음 → null + vix_stale (예전엔 state false로 섞임)')
r = XS.panic_shadow_day(dict(list(cut.items())[:120]), vix, D, REG)
ok(r[0] is None and r[1]['reason'] == 'breadth_thin' and r[1]['n'] == 120, '3 시장 폭 분모 120종목(<300) → null + breadth_thin')
r = XS.panic_shadow_day({t: x[x.index < D] for t, x in cut.items()}, vix, D, REG)
ok(r[0] is None and r[1]['reason'] == 'date_mismatch', '3 종가 마지막 날 ≠ 기준일 → null + date_mismatch')
r = XS.panic_shadow_day({}, vix, D, REG)
ok(r[0] is None and r[1]['reason'] == 'no_closes', '3 종가 없음 → null + no_closes')
r = XS.panic_shadow_day(cut, vix, D, REG)
ok(isinstance(r[0], list) and r[1]['state'] in (True, False), '3 자료가 다 있으면 목록·state true/false')

# 4 shadow_start·상태
ok(XS.panic_shadow_day(cut, vix, idx[299], REG) is None, '4 shadow_start 전날 → None(기록 안 함)')
ok(XS.panic_shadow_day(cut, vix, idx[300], REG) is not None, '4 shadow_start 당일 → 기록')
ok(XS.panic_shadow_day(cut, vix, D, {'signals': [{'id': XS.PANIC_ID, 'status': 'retired', 'shadow_start': '2000-01-01'}]}) is None, '4 그림자 아님 → None')
ok(not XS.panic_active('2026-12-11') and XS.panic_active('2026-12-14'), '4 실제 등록부: 2026-12-11 기록 안 함, 2026-12-14부터 기록')

# 5·6 log_day
with tempfile.TemporaryDirectory() as tmp:
    A = '2026-12-15'
    p = os.path.join(tmp, 'data', 'xsig', 'log', f'{A}.json')
    rows = {'AAA': {'tsv_bull': {'on': True}}, 'BBB': {'tsv_bull': {'on': False}}}
    good = {'date': A, 'state': True, 'vix10max': 41.0, 'br50': 0.4, 'br50_min10': 0.1, 'n': 510}
    XS.log_day(A, rows, root=tmp, extra={XS.PANIC_ID: ['ZZZ', 'YYY']}, mkt={XS.PANIC_ID: good})
    L = json.load(open(p))
    ok(L['on'][XS.PANIC_ID] == ['ZZZ', 'YYY'] and L['mkt'][XS.PANIC_ID]['state'] is True and L['on']['tsv_bull'] == ['AAA'], '5 정상 기록')
    XS.log_day(A, rows, root=tmp, extra={XS.PANIC_ID: None}, mkt={XS.PANIC_ID: XS.panic_missing(A, 'vix_stale')})
    L = json.load(open(p))
    ok(L['on'].get(XS.PANIC_ID) == ['ZZZ', 'YYY'] and L['mkt'][XS.PANIC_ID] == good, '5 같은 날 재실행이 결손 → 기존 정상 기록 보존')
    XS.log_day(A, rows, root=tmp, extra={}, mkt={XS.PANIC_ID: XS.panic_missing(A, 'error', err='RuntimeError()')})
    L = json.load(open(p))
    ok(L['on'].get(XS.PANIC_ID) == ['ZZZ', 'YYY'] and L['mkt'][XS.PANIC_ID] == good, '5 같은 날 재실행이 계산 실패(error) → 보존')
    XS.log_day(A, rows, root=tmp, extra={XS.PANIC_ID: ['QQQ']}, mkt={XS.PANIC_ID: {**good, 'date': '2026-12-16'}})
    L = json.load(open(p))
    ok(L['on'].get(XS.PANIC_ID) == ['ZZZ', 'YYY'] and L['mkt'][XS.PANIC_ID] == good, '5 결과 날짜 ≠ 기준일 → 실패로 보고 보존')
    XS.log_day(A, rows, root=tmp)
    L = json.load(open(p))
    ok(L['on'].get(XS.PANIC_ID) == ['ZZZ', 'YYY'] and L['mkt'][XS.PANIC_ID] == good, '5 시장 문맥 값을 안 넘긴 재실행 → 보존')
    XS.log_day(A, rows, root=tmp, extra={XS.PANIC_ID: []}, mkt={XS.PANIC_ID: {**good, 'state': False}})
    L = json.load(open(p))
    ok(XS.PANIC_ID not in L['on'] and L['mkt'][XS.PANIC_ID]['state'] is False, '5 정상 재실행은 덮어씀(켜진 종목 0, state false)')
    B = '2026-12-16'
    XS.log_day(B, rows, root=tmp, extra={XS.PANIC_ID: None}, mkt={XS.PANIC_ID: XS.panic_missing(B, 'vix_missing')})
    L = json.load(open(os.path.join(tmp, 'data', 'xsig', 'log', f'{B}.json')))
    ok(L['mkt'][XS.PANIC_ID]['state'] is None and L['mkt'][XS.PANIC_ID]['reason'] == 'vix_missing' and XS.PANIC_ID not in L['on'], '5 처음 기록이 결손 → state null + reason')
    before = open(p).read()
    try:
        XS.log_day(A, {'AAA': {'tsv_bull': {'on': True}}}, root=tmp, extra={'x': [object()]}, mkt={'x': {**good, 'tag': object()}})
        ok(False, '6 직렬화 실패가 예외를 내야 함')
    except TypeError:
        pass
    ok(open(p).read() == before, '6 저장 도중 실패 → 기존 파일 그대로')
    ok(not glob.glob(os.path.join(tmp, 'data', 'xsig', 'log', '*.tmp*')), '6 임시 파일 안 남음')

print('합계 실패', bad)
sys.exit(1 if bad else 0)
