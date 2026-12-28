#!/usr/bin/env python3
"""숫자로만 답하는 여섯 앱(차트, 타점, ETF, 구루, 풍향계, 판단 기준)이 새 기준을 찾을 때, 다른 앱이 확인해 보낸 내용(core/share/lane.py)을 한 번에 받고 답한다.

여섯 앱이 받는 것은 거의 같다. 앱마다 따로 읽지 않고 한 번 읽어 떠올린 기준에만 쓴다. 답이나 규칙을 저절로 바꾸지 않는다.
  heard.py read --ledger L                        아직 답하지 않은 것을 한 번씩만 찍는다(apps는 받을 앱)
  heard.py done --ledger L [--file 쓴것.json]      쓴 것은 그대로, 나머지는 '안씀'으로 답한다
쓴것.json = [{"name": "reports/…", "app": "wind", "did": "반영|참고", "where": "후보 이름", "why": "무엇을 떠올렸나 한 줄"}]"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'share'))
import lane  # noqa: E402

APPS = [a for a, v in lane.TO.items() if v['use'] == '규칙 찾을 때']
SHOW = ('about', 'on', 'line', 'dir', 'sure', 'day', 'part', 'due', 'measure', 'off')
NO = '이번 새 기준 후보에 쓰지 않음'


def read(L, now):
    out = {}
    for a in APPS:
        for x in lane.take(L, a, now):
            k = f"{x['from']}/{x['id']}"
            out.setdefault(k, {'name': k, 'rev': x['rev'], 'apps': [], **{f: x[f] for f in SHOW if x.get(f) not in (None, '', [])}})['apps'].append(a)
    return list(out.values())


def done(L, said, now):
    """받은 것에만 답한다. 쓴 것을 하나라도 잘못 적었으면 아무것도 남기지 않는다"""
    got = {a: {k: v for k, v in lane.log(L, a, 'took').items() if lane.log(L, a, 'used').get(k, 0) < v} for a in APPS}
    mine = {}
    for s in said:
        if s.get('app') not in APPS or s.get('name') not in got[s['app']] or s.get('did') not in lane.DID or not str(s.get('why') or '').strip() or s['did'] == '반영' and not str(s.get('where') or '').strip():
            raise ValueError(f"받은 적이 없거나 빈칸이 있음: {s.get('app')} {s.get('name')}")
        mine[s['app'], s['name']] = s
    live, n = {f"{x['from']}/{x['id']}" for x in lane.items(L)}, 0
    for a in APPS:
        for k, rev in got[a].items():
            if k in live:
                s = mine.get((a, k)) or {'did': '안씀', 'where': '', 'why': NO}
                lane.use(L, a, k, rev, s['did'], s.get('where') or '', s['why'], now)
                n += 1
    return n


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('do', choices=['read', 'done'])
    p.add_argument('--ledger', required=True)
    p.add_argument('--file')
    x = p.parse_args()
    t = dt.datetime.now(lane.KST).isoformat(timespec='seconds')
    if x.do == 'read':
        print(json.dumps(read(x.ledger, t), ensure_ascii=False, indent=1))
    else:
        print(f"{done(x.ledger, json.load(open(x.file, encoding='utf-8')) if x.file else [], t)}건에 답함")
