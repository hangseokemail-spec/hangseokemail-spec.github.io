#!/usr/bin/env python3
"""장중 시세를 하나도 못 받은 회차가 앞 값에 새 시각을 찍지 않는지. 네트워크 없음.  python3 core/data/test_pool_live.py"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pool as L  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    os.makedirs(f'{d}/intraday')
    json.dump({'at': '2026-12-24T23:40:00+09:00', 'q': {'SPY': [700.0]}}, open(f'{d}/quote.json', 'w'))
    json.dump({'live': {'at': '2026-12-24T23:40:00+09:00', 'got': 1}}, open(f'{d}/manifest.json', 'w'))
    L.pool_root = lambda create=True: d
    L.universe = lambda pool=None, save=True: ({'SPY': {'live': True}}, None)
    L.P.yahoo_spark = lambda syms: {}
    r = L.live(force=True)
    q, m = json.load(open(f'{d}/quote.json')), json.load(open(f'{d}/manifest.json'))
    assert q == {'at': '2026-12-24T23:40:00+09:00', 'q': {'SPY': [700.0]}} and r['got'] == 0 and m['live']['at'] == '2026-12-24T23:40:00+09:00' and m['live']['tried'], (q, m)
    L.P.yahoo_spark = lambda syms: {'SPY': [701.0]}
    L.live(force=True)
    q = json.load(open(f'{d}/quote.json'))
    assert q['q']['SPY'] == [701.0] and q['at'] > '2026-12-24T23:40' and json.load(open(f'{d}/manifest.json'))['live']['got'] == 1
print('통과')
