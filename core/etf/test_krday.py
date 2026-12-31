#!/usr/bin/env python3
"""krday.py 시험 — python3 core/etf/test_krday.py"""
import datetime as dt
import krday

C = krday.closed_days(krday.HUB)
n = 0
for d, want in (('2026-12-24', False), ('2026-12-25', True), ('2026-12-26', True), ('2026-12-27', True),   # 금요일 휴장 → 그 주말도
                ('2026-12-28', False), ('2026-12-31', True), ('2027-01-01', True), ('2027-01-04', False),
                ('2026-12-19', False), ('2026-12-20', False)):   # 보통 주말은 막지 않는다
    assert krday.skip(dt.date.fromisoformat(d), C) is want, d
    n += 1
assert krday.main(['20261225']) == 1 and krday.main(['20261228']) == 0 and krday.main([]) == 0
assert krday.main(['20261225', '--hub', '/없는곳']) == 0   # 달력을 못 읽으면 막지 않는다
print(f'krday 시험 통과 {n + 4}')
