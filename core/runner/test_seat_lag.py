#!/usr/bin/env python3
"""python3 core/runner/test_seat_lag.py — 줄을 옮긴 작업의 옛 칸을 세지 않는지 지어낸 상태 파일로 확인한다"""
import datetime as dt
import json
import os
import tempfile

import seat_lag as S

T = dt.datetime(2026, 12, 26, 13, 0, tzinfo=S.KST)


def put(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, 'w'))


def box(at):
    return {'pending': {'at': at, 'why': 'cron'}}


with tempfile.TemporaryDirectory() as d:
    put(f'{d}/core/runner/jobs.json', {'jobs': [{'name': 'moved', 'lane': 'quick'}, {'name': 'waits', 'lane': 'quick'}, {'name': 'odd', 'lane': 'prices'}, {'name': 'home'}, {'name': 'off', 'enabled': False}]})
    put(f'{d}/state/state-main.json', {'jobs': {'moved': box('2026-12-21T08:00+09:00'), 'waits': box('2026-12-21T08:00+09:00'), 'odd': box('2026-12-26T12:20+09:00'), 'home': box('2026-12-26T12:50+09:00'), 'off': box('2026-12-20T12:50+09:00'), 'gone': box('2026-12-20T12:50+09:00')}})
    put(f'{d}/state/state-quick.json', {'jobs': {'moved': {'last_end': '2026-12-26T12:59+09:00'}, 'waits': box('2026-12-26T12:30+09:00')}})
    put(f'{d}/state/queue/off', {})   # 꺼진 작업의 줄 세움 파일은 세지 않음
    os.utime(f'{d}/state/queue/off', (T.timestamp() - 3600,) * 2)
    got = {r['job']: r['min'] for r in S.scan(f'{d}/state', T, d)}
    assert got == {'waits': 30, 'odd': 40, 'home': 10}, got
print('통과')
