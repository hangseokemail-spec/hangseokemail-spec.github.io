#!/usr/bin/env python3
"""석코노미 교정 기록 — 같은 실수를 두 번 하지 않게(12/13 17:40 석스님 "주중에도 로직은 안 고치지만 표현, 어색한 것 등
작은 수정은 가능.. 그런 것들 2번 다시 동일한 실수 없도록 하는 교정 시스템").

작은 수정(표현·어색한 문장·낱말·숫자 표기)을 할 때마다 이 도구로 한 줄을 남긴다. 그러면
  ① core/seokonomy/fixes.jsonl 에 교정 기록(언제·어느 호·어느 탭·전→후·까닭·누가)
  ② 문장으로 잡을 수 있는 실수면 문장 사전 core/seokonomy/style_v3.json 에 규칙을 더한다
     — 'ban'(막음: 관문이 발행을 막음) 또는 'suggest'(권함: 경고만). 다음 호부터 style_v3·gate_v3가 저절로 잡는다.
  ③ 같은 꼴 교정이 두 번째면 자동으로 'ban'으로 올린다(두 번 틀린 것은 막는다).
  ④ 문장으로 못 잡는 실수(화면·배치·구성)는 --kind layout 으로 남긴다 — 주말 점검 제안(review_v3)이 SPEC 13절 목록에 넣자고 먼저 안내한다.
작은 수정은 주중에도 된다(SPEC 12절). 로직(탭 구성·분량·제작 흐름·채점 기준)은 주말 점검에서만.

쓰기:
  python3 core/seokonomy/tools/fix_log.py add --issue 2026-12-12 --tab cross --before "어떻게 이어지나" --after "(지움)" \
      --why "AI 티 나는 이음말" [--rx "어떻게 이어지나"] [--say "결론을 바로 쓴다"] [--kind phrase|number|layout] [--ban] [--by 석스님]
  python3 core/seokonomy/tools/fix_log.py list            # 최근 교정과 사전에 들어간 규칙
"""
import argparse
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.abspath(os.path.join(HERE, '..'))
LOG = os.path.join(SK, 'fixes.jsonl')
STYLE = os.path.join(SK, 'style_v3.json')
KST = dt.timezone(dt.timedelta(hours=9))


def rows():
    if not os.path.exists(LOG):
        return []
    return [json.loads(x) for x in open(LOG, encoding='utf-8') if x.strip()]


def add(a):
    now = dt.datetime.now(KST).strftime('%Y-%m-%dT%H:%M')
    rx = a.rx if a.rx is not None else (re.escape(a.before.strip()) if a.kind != 'layout' and a.before.strip() else '')
    if rx:
        re.compile(rx)
    seen = [r for r in rows() if rx and r.get('rx') == rx]
    level = 'ban' if (a.ban or seen) else 'suggest'
    rec = {'at': now, 'issue': a.issue, 'tab': a.tab, 'kind': a.kind, 'before': a.before, 'after': a.after,
           'why': a.why, 'by': a.by, 'rx': rx, 'level': level if rx else 'layout', 'repeat': len(seen) + 1}
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    if rx:
        st = json.load(open(STYLE, encoding='utf-8'))
        for k in ('ban', 'suggest'):
            st[k] = [r for r in st.get(k, []) if r.get('rx') != rx]
        st.setdefault(level, []).append({'scope': 'seokonomy', 'rx': rx, 'say': a.say or (a.after if a.after and a.after != '(지움)' else '고쳐 쓴다'),
                                         'why': f"{a.why} — 교정 기록 {now[:10]}" + (f" ({rec['repeat']}번째)" if rec['repeat'] > 1 else '')})
        st['updated'] = now[:10]
        json.dump(st, open(STYLE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    msg = {'ban': '문장 사전 막음에 넣음 — 다음 호부터 관문이 발행을 막는다',
           'suggest': '문장 사전 권함에 넣음 — 다음 호부터 경고, 한 번 더 같은 실수면 막음으로 올라간다',
           'layout': '화면·구성 교정 — 주말 점검 제안이 SPEC 13절에 넣자고 안내한다'}[rec['level']]
    print(f"교정 기록 {rec['repeat']}번째 · {msg}")


def show(_):
    rs = rows()[-20:]
    for r in rs:
        print(f"- {r['at']} {r.get('issue')} {r.get('tab')} [{r['level']}] {r['before']} → {r['after']} ({r['why']})")
    if not rs:
        print('교정 기록 없음')


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('add')
    p.add_argument('--issue', default='')
    p.add_argument('--tab', default='')
    p.add_argument('--before', required=True)
    p.add_argument('--after', default='')
    p.add_argument('--why', required=True)
    p.add_argument('--rx')
    p.add_argument('--say')
    p.add_argument('--kind', default='phrase', choices=['phrase', 'number', 'layout'])
    p.add_argument('--ban', action='store_true')
    p.add_argument('--by', default='편집')
    p.set_defaults(fn=add)
    sp.add_parser('list').set_defaults(fn=show)
    a = ap.parse_args()
    a.fn(a)
    return 0


if __name__ == '__main__':
    sys.exit(main())
