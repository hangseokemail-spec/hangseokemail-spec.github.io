#!/usr/bin/env python3
"""한국 휴장일이면 1로 끝난다 — 액티브 ETF 보유 수집(etf-us-changes)이 휴장일을 '그날'로 받지 않게.

왜(12/26): 12/25(성탄절 휴장)에도 TIGER·HANARO 9개는 12/25 날짜 표를 올려, 새벽 회차가 나머지 47개를 '하루 늦음·비교 못 함'으로 바꿔
화면이 56/56에서 9/56이 됐다. 휴장일에는 새로 받지 않고 앞 거래일 보유를 그대로 둔다.
주말은 여기서 막지 않는다(금요일 몫을 늦게 채우는 회차가 있다). 다만 바로 앞 평일이 휴장이면 그 주말도 막는다.
달력을 못 읽으면 막지 않는다(0).
  python3 krday.py 20261225 [--hub <허브>]   # 0 = 받는다, 1 = 휴장일이라 받지 않는다
"""
import datetime as dt
import json
import os
import sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def closed_days(hub):
    try:
        with open(os.path.join(hub, 'core', 'calendar.json'), encoding='utf-8') as f:
            cl = (json.load(f).get('kr') or {}).get('closed') or {}
    except (OSError, ValueError):
        return set()
    return {x if isinstance(x, str) else x.get('date', '') for x in cl}


def skip(day, closed):
    while day.weekday() >= 5:
        day -= dt.timedelta(days=1)
    return day.isoformat() in closed


def main(argv):
    hub = argv[argv.index('--hub') + 1] if '--hub' in argv else HUB
    try:
        day = dt.datetime.strptime(argv[0].replace('-', ''), '%Y%m%d').date()
    except (IndexError, ValueError):
        return 0
    if skip(day, closed_days(hub)):
        print(f'한국 휴장일이라 받지 않음({day}) — 앞 거래일 보유를 그대로 둠')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
