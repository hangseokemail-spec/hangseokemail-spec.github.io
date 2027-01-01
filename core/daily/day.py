#!/usr/bin/env python3
"""Seoks Daily의 그날 짜임: 미국 장이 쉰 다음 날인지와 엮을 만한 리포트 카드를 보여 준다(1/1 09:04 석스님 "일요일 아침, 월요일 아침 이럴때.. 장이 쉬는 날도 그 다음날 동일하게").
  python3 core/daily/day.py <나오는 날>                     장이 쉰 다음 날이면 Seoks Weekly, 아니면 Seoks Daily
  python3 core/daily/day.py <나오는 날> --ledger <장부>      최근 열흘의 읽은 카드까지(Daily에서 이미 쓴 것은 뒤로)
  python3 core/daily/day.py <나오는 날> --fix <판.json>      쉰 다음 날이면 Seoks Weekly로(week 표시를 하고 다른 탭을 뺀다, 1/2 06:46 석스님)
  python3 core/daily/day.py selftest
나오는 날 아침에 전할 미국 장은 그 전날 것이다. 쉬는 날은 core/calendar.json 하나만 본다."""
import datetime as dt
import json
import os
import sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(HUB, 'core/data'))
import prices  # noqa: E402


def fill(d):
    """그 전날 미국 장이 쉬었으면 참"""
    y = d - dt.timedelta(days=1)
    with open(os.path.join(HUB, 'core/calendar.json'), encoding='utf-8') as f:
        if not any(k.startswith(str(y.year)) for k in json.load(f)['us']['closed']):
            raise SystemExit(f'core/calendar.json에 {y.year}년 미국 휴장일이 없다. 먼저 채운다')
    return not prices.us_open(y)


def cards(led, d, days=10):
    with open(os.path.join(led, 'reports/cards/index.json'), encoding='utf-8') as f:
        ix = json.load(f)['cards']
    out = []
    for cid in ix:
        day = f'{cid[:4]}-{cid[4:6]}-{cid[6:8]}'
        if not str(d - dt.timedelta(days=days)) <= day <= str(d):
            continue
        p = os.path.join(led, 'reports/cards', day[:7], cid + '.json')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                c = json.load(f)
            if c.get('thesis') and c.get('nums'):
                used = any('daily' in json.dumps(u, ensure_ascii=False).lower() for u in ix[cid].get('used_by') or [])
                out.append((used, cid, c))
    return sorted(out, key=lambda x: (x[0], -int(x[1][:8]), x[1]))


def selftest():
    D = dt.date
    want = {D(2027, 1, 1): 0, D(2027, 1, 2): 1, D(2027, 1, 3): 1, D(2027, 1, 4): 1, D(2027, 1, 5): 0, D(2027, 1, 9): 0,
            D(2027, 1, 10): 1, D(2027, 1, 11): 1, D(2027, 1, 12): 0, D(2027, 1, 19): 1, D(2027, 1, 20): 0}
    for d, w in want.items():
        assert fill(d) == bool(w), d
    print('selftest 통과')


def main(a):
    if a == ['selftest']:
        return selftest()
    if not a:
        raise SystemExit(__doc__)
    d = dt.date.fromisoformat(a[0])
    print(f"{d} {'월화수목금토일'[d.weekday()]}요일: " + ('Seoks Weekly. 전날 미국 장이 쉬었다. 다른 탭 없이 핵심 글 두세 편만 깊게' if fill(d) else '평소. 전날 미국 장이 열렸다'))
    if '--fix' in a:
        p = a[a.index('--fix') + 1]
        with open(p, encoding='utf-8') as f:
            e = json.load(f)
        if e['date'] != str(d):
            raise SystemExit(f"판의 날짜 {e['date']}가 {d}와 다르다")
        e.pop('week', None)
        if fill(d):
            e = {k: v for k, v in e.items() if k not in ('ind', 'flow', 'res')} | {'week': 1}
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(e, f, ensure_ascii=False, indent=1)
        print('Seoks Weekly' if e.get('week') else 'Seoks Daily')
    if '--ledger' in a:
        for used, cid, c in cards(a[a.index('--ledger') + 1], d):
            t = c['thesis']
            print(f"{'(씀) ' if used else ''}{cid} {c.get('broker') or c.get('by') or ''} 「{c.get('title') or ''}」 {(t if isinstance(t, str) else json.dumps(t, ensure_ascii=False))[:220]}")


if __name__ == '__main__':
    main(sys.argv[1:])
