#!/usr/bin/env python3
"""추천 포트와 계좌별 추천이 회의를 열 때, 다른 앱이 공용 길(core/share/lane.py)로 보낸 확인된 소식과 리포트 내용을 받는다.

받는 앱이 원문을 다시 읽지 않게 하는 길이다. 답을 저절로 바꾸지 않는다. 회의가 보는 회사의 것과 시장·업종 것만 회의에 올리고,
나머지는 '안씀'으로 답해 둔다. 나중에 그 회사를 담거나 후보로 보게 되면 다시 꺼내 온다. 끄려면 WEALTH_LANE=0."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'share'))
import lane  # noqa: E402

FAR = '이번 회의가 보는 회사의 일이 아님'                    # 이 이유로 답한 것은 그 회사를 보게 되는 날 다시 꺼낸다
SHOW = ('id', 'from', 'rev', 'about', 'on', 'kind', 'line', 'why', 'dir', 'sure', 'day', 'part', 'house', 'due', 'measure', 'off')
TELL = ("마다 어떻게 했는지 남긴다: `python3 core/share/lane.py used {app} <from>/<id> --rev <rev> --did 반영|참고|안씀 --where <반영이면 어느 칸> --why \"한 줄 이유\" --ledger <장부>`"
        '(off가 true면 그 내용을 근거에서 빼고 답만 한다). 장부 `share/lane`을 함께 커밋한다. 원문은 다시 읽지 않아도 되고, 결정의 근거로 쓰는 숫자만 원문에서 확인한다. ')


def key(x):
    return f"{x['from']}/{x['id']}"


def take(L, app, tick, now):
    """회의에 올릴 것. now는 ISO 글. 받을 것이 없거나 꺼 두었으면 빈 목록"""
    if os.environ.get('WEALTH_LANE') == '0' or not os.path.isdir(lane.home(L, 'out')):
        return []
    tick = set(tick)
    new = lane.take(L, app, now)
    last = {}
    for r in lane.rows(lane.home(L, 'used', f'{app}.jsonl')):
        last[f"{r['from']}/{r['id']}"] = r
    far = {k for k, r in last.items() if r['did'] == '안씀' and r['why'] == FAR}
    back = [x for x in lane.take(L, app, now, on=tick, every=True) if key(x) in far and not (x.get('until') and x['until'] < now[:10])] if tick & {t for x in lane.items(L) if key(x) in far for t in x['on']} else []
    mine = [x for x in new if not (x.get('off') and key(x) in far) and (x.get('off') or not x['on'] or tick & set(x['on']))]
    have = {key(x) for x in mine}
    for x in new:
        if key(x) not in have:
            lane.use(L, app, key(x), x['rev'], '안씀', '', FAR, now)
    return [{k: x[k] for k in SHOW if x.get(k) not in (None, '', [])} for x in mine + [x for x in back if key(x) not in have]]
