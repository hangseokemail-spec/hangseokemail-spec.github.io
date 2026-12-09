#!/usr/bin/env python3
"""지정 방이 텔레그램 수집에 실제로 들어오는지 센다(B 일감 20261210-0625 이형수 방, 코드만·토큰 0).

  python3 core/brief/tools/room_probe.py --nd <news-data 체크아웃> [--days 7] [--out core/ops/room_probe.json]

pick_rooms.json의 match·alias에 걸리는 방만 이름·글 수를 적는다 — 걸리지 않은 방은 개수만(공개 저장소라 이름을 쓰지 않음).
수집기(collect_telegram.py)의 BOOST 기본값에 그 방이 들어 있는지도 낱말별 참·거짓으로만 적는다. 글 내용은 쓰지 않는다.
"""
import argparse
import datetime as dt
import glob
import json
import os
import re

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
KST = dt.timezone(dt.timedelta(hours=9))
NAME_KEYS = ('chat', 'room', 'title', 'name', 'channel', 'dialog', 'chat_title')


def flat(s):
    return ''.join(str(s).split()).lower()


def names(o, out):
    """자료 모양을 짐작하지 않고 방 이름일 수 있는 칸(값·열쇠)을 훑는다 → {이름: 글 수}."""
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, list) and v and isinstance(v[0], dict) and k not in ('messages', 'items', 'msgs', 'chats', 'rooms', 'dialogs'):
                out[k] = out.get(k, 0) + len(v)
            names(v, out)
        nm = next((o[k] for k in NAME_KEYS if isinstance(o.get(k), str) and o[k].strip()), None)
        if nm:
            n = next((len(o[k]) for k in ('messages', 'msgs', 'items', 'posts') if isinstance(o.get(k), list)), 1)
            out[nm] = out.get(nm, 0) + n
    elif isinstance(o, list):
        for x in o:
            names(x, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nd', required=True)
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--out', default=os.path.join(HUB, 'core', 'ops', 'room_probe.json'))
    a = ap.parse_args()
    rooms = json.load(open(os.path.join(HUB, 'core', 'brief', 'pick_rooms.json'), encoding='utf-8'))['rooms']
    today = dt.datetime.now(KST).date()
    days, seen, other = {}, {}, 0
    for i in range(a.days + 1):
        d = (today - dt.timedelta(days=i)).isoformat()
        for kind in ('telegram', 'dialogs'):
            for p in glob.glob(os.path.join(a.nd, 'data', 'raw', d, f'{kind}.json')):
                try:
                    o = json.load(open(p, encoding='utf-8'))
                except (OSError, ValueError) as e:
                    days.setdefault(d, {})[kind] = type(e).__name__
                    continue
                c = {}
                names(o, c)
                days.setdefault(d, {})[kind] = {'names': len(c), 'top_keys': sorted(o)[:8] if isinstance(o, dict) else type(o).__name__}
                for nm, n in c.items():
                    hit = next((r['match'] for r in rooms if any(k and flat(k) in flat(nm) for k in (r.get('match'), r.get('alias')))), None)
                    if hit and len(nm) <= 60:
                        seen.setdefault(hit, {}).setdefault(nm, {}).setdefault(kind, {})[d] = n
                    else:
                        other += 1
    boost = None
    try:
        src = open(os.path.join(a.nd, 'tools', 'collect_telegram.py'), encoding='utf-8').read()
        lines = [x for x in src.splitlines() if 'BOOST' in x]
        boost = {'lines': len(lines), 'env': any(re.search(r"environ|getenv", x) for x in lines),
                 'has': {r['match']: any(r['match'] in x or (r.get('alias') or '\0') in x for x in lines) for r in rooms}}
    except OSError as e:
        boost = {'error': type(e).__name__}
    out = {'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'days': days, 'rooms': seen,
           'missing': [r['match'] for r in rooms if r['match'] not in seen and not r['match'].startswith('blog:')],
           'other_names': other, 'boost': boost, 'about': '지정 방 이름·날짜별 글 수만. 글 내용·다른 방 이름은 쓰지 않음'}
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'missing': out['missing'], 'rooms': {k: len(v) for k, v in seen.items()}, 'boost': boost}, ensure_ascii=False))


if __name__ == '__main__':
    main()
