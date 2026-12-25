#!/usr/bin/env python3
"""get_quote 묵음 판정 — 미국 장이 닫힌 때(평일 낮·주말·월요일 아침). 네트워크 없음.  python3 core/data/test_quote_stale.py"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prices as P  # noqa: E402

at = lambda s: dt.datetime.fromisoformat(s + '+09:00')
N = 0


def ok(sym, got, now, want, why):
    global N
    r = P.pool_stale(sym, at(got), at(now), P.us_market_open(at(now)))
    assert r is want, f'{why}: {sym} 받은 {got} · 지금 {now} → {r}'
    N += 1


KR, FX, FU, BTC, US = '005930.KS', 'KRW=X', 'CL=F', 'BTC-USD', 'NVDA'
# 평일(화 12/22) — 국내 마감 15:30(+20분)
ok(KR, '2026-12-22T15:55', '2026-12-22T18:00', False, '마감 뒤 받음')
ok(KR, '2026-12-22T15:00', '2026-12-22T18:00', True, '마감 앞에 받음')
ok(KR, '2026-12-21T16:00', '2026-12-22T10:00', False, '장중에는 어제 마감 뒤 값까지')
ok(FX, '2026-12-22T09:00', '2026-12-22T18:00', False, '9시간')
ok(FX, '2026-12-21T09:00', '2026-12-22T18:00', True, '33시간')
ok(BTC, '2026-12-21T17:00', '2026-12-22T18:00', True, '코인 25시간')
# 토요일·일요일(12/19·20)
ok(KR, '2026-12-18T16:00', '2026-12-20T12:00', False, '금요일 마감 뒤 값')
ok(KR, '2026-12-18T14:00', '2026-12-20T12:00', True, '금요일 장중 값')
ok(FX, '2026-12-19T06:50', '2026-12-20T23:00', False, '주말은 세지 않음')
ok(FU, '2026-12-18T06:00', '2026-12-20T12:00', True, '금요일 새벽 값은 25시간 열려 있었음')
ok(BTC, '2026-12-19T06:50', '2026-12-20T12:00', True, '코인은 주말에도')
ok(US, '2026-12-19T07:00', '2026-12-20T12:00', False, '미국 금요일 마감 뒤')
# 월요일 아침(12/21)
ok(KR, '2026-12-19T07:00', '2026-12-21T08:00', False, '국내 개장 앞')
ok(FX, '2026-12-19T06:00', '2026-12-21T08:30', False, '주말 빼면 1시간 반')
ok(FX, '2026-12-18T07:00', '2026-12-21T09:00', True, '금요일 아침 값')
ok(BTC, '2026-12-20T10:00', '2026-12-21T09:00', False, '코인 23시간')
# 국내만 쉬는 날(성탄절 금 12/25) 뒤 월요일 아침
ok(KR, '2026-12-24T16:00', '2026-12-28T08:00', False, '휴장일을 건너뜀')
assert P.pool_stale(KR, None, at('2026-12-22T18:00'), False) is True, '받은 적 없음'
print('통과', N + 1)
