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
# 처음부터 다시 받을 때도 메우고, 분할(1/2)·배당(조정가만)으로 새로 매겨진 값에 맞춘다
P = pool.P
half = [dict(R('2026-12-18', 50.0)), dict(R('2026-12-21', 50.5)), dict(R('2026-12-23', 49.0))]
assert pool._refill(old, half, 'us')[2] == {'date': '2026-12-22', 'close': 49.5, 'adjclose': 49.5}
div = [{'date': '2026-12-21', 'close': 101.0, 'adjclose': 99.99}, {'date': '2026-12-22', 'close': None, 'adjclose': None}, R('2026-12-23', 98.0)]
x = P.lost_rows(old, [div[0], div[2]], 'us')[0]
assert x['close'] == 99.0 and abs(x['adjclose'] - 99.0 * 0.99) < 1e-9, x
# 풀이 묵어 바로 받을 때도 메운다(12/24 07:03 타점 362종목)
import tempfile
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, 'bars'))
    os.environ.update(PRICE_POOL_DIR=tmp, PRICES_NOW='2026-12-24 07:03')
    P.write_bars(os.path.join(tmp, 'bars', P.fname('NVDA') + '.csv'), [{c: r.get(c) for c in P.COLS} for r in old])
    keep, P.yahoo_daily = P.yahoo_daily, lambda s, since=None: ([{c: r.get(c) for c in P.COLS} for r in new], {})
    b = P.get_daily(['NVDA'], app='test')['NVDA']
    P.yahoo_daily = keep
    assert b.src == 'direct' and days(b) == days(m) and not b.stale, (b.src, days(b))
# 빠진 거래일 찾기: 휴장일은 세지 않음
assert P.lost_days(days(new), 'us') == ['2026-12-22'] and P.lost_days(days(m), 'us') == []
assert P.lost_days(['2026-12-24', '2026-12-28'], 'us') == []
print('시세 풀 합치기 시험 통과')
