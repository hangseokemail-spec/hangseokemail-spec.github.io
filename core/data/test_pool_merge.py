#!/usr/bin/env python3
"""시세 풀 합치기 시험 — 원천이 지난 거래일을 비워도 받아 둔 줄이 남는가(12/23 코스피 12/22 빠짐)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pool  # noqa: E402


def R(d, c):
    return {'date': d, 'close': c, 'adjclose': c}


def days(rows):
    return [r['date'] for r in rows]


old = [R('2026-12-18', 100.0), R('2026-12-21', 101.0), R('2026-12-22', 99.0)]
new = [R('2026-12-18', 100.0), R('2026-12-21', 101.0), R('2026-12-23', 98.0)]
m = pool._merge(old, new, 'kr')
assert days(m) == ['2026-12-18', '2026-12-21', '2026-12-22', '2026-12-23'] and m[2]['close'] == 99.0, m
assert days(pool._merge(old, new, 'us'))[2] == '2026-12-22'
assert '2026-12-22' not in days(pool._merge(old, new, '24h')), '환율·선물은 예전대로'
# 원천이 다시 주면 새 값이 기준
assert pool._merge(old, new[:2] + [R('2026-12-22', 99.1), new[2]], 'kr')[2]['close'] == 99.1
# 휴장일·주말에 잘못 남은 줄, 종가 빈 줄, 새 구간 뒤의 줄은 살리지 않음
n2 = [R('2026-12-23', 1.0), R('2026-12-28', 1.0)]
assert '2026-12-25' not in days(pool._merge([R('2026-12-23', 1.0), R('2026-12-25', 1.0)], n2, 'us'))
assert '2026-12-26' not in days(pool._merge([R('2026-12-23', 1.0), R('2026-12-26', 1.0)], n2, 'kr'))
assert '2026-12-24' not in days(pool._merge([R('2026-12-23', 1.0), R('2026-12-24', None)], n2, 'kr'))
assert days(pool._merge(old + [R('2026-12-24', 5.0)], new, 'kr'))[-1] == '2026-12-23'
# 재조정(0.2% 넘게)은 그대로 처음부터
assert pool._merge(old, [R('2026-12-18', 50.0), R('2026-12-23', 49.0)], 'kr') is None
print('시세 풀 합치기 시험 통과')
