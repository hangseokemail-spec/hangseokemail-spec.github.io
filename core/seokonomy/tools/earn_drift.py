#!/usr/bin/env python3
"""석코노미 어닝콜 숫자 변경 검사(earn_drift) — 집필 뒤에 실적 레이더 숫자가 바뀐 회사를 찾아 알린다(토큰 0, 표준 라이브러리만).

12/20 석스님 결정(C): 묶음은 집필 전(토 07:15 radar-rebuild → 07:50 seokonomy-pack-sat)에 최신으로 만들고,
이미 쓴 기사와 달라진 숫자는 고치지 않고 알리기만 한다. 서버 seokonomy-earn-drift가 일 04:50(계정 A ⑥ 2차 차례 05:00 전)에 돈다.
근거: 12/19 묶음(금 14:59 제작)의 MU·ORCL 매출·성장률·문장이 레이더가 고쳐진 뒤 값과 달랐음.

  python3 core/seokonomy/tools/earn_drift.py [--sat 2026-12-19] [--hub .] [--no-letter]
  → core/seokonomy/check/earn-<토>.json  {sat, at, pack_made, handoff_built, state ok|drift|missing, items[{t, ko, call_date, diffs[{k, pack, now}], in_article}]}
  달라진 곳이 있으면 hq 받은함에 편지 한 장. 기사(hold/<토>/seokonomy.json)는 읽기만 한다.

비교하는 것: 묶음의 그 주 새 카드(earnings.new)와 지난 20일 카드(recent_20d)의 숫자(매출·성장률·EPS·이익률)와 한 줄 문장 ↔ 지금 radar/handoff.json.
in_article: 기사 본문에 그 회사 티커나 이름이 나오는지(나오면 ⑥이 숫자를 확인할 곳).
"""
import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
NUM_KEYS = ('revenue', 'rev_yoy', 'eps', 'gm', 'op_margin')


def jl(p, d=None):
    try:
        with open(p, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return d


def last_saturday(today):
    """오늘 기준 가장 최근 토요일(토요일이면 오늘) — 일요일 새벽에 돌면 어제 토."""
    return today - dt.timedelta(days=(today.weekday() - 5) % 7)


def drift(pack, handoff, article_text=''):
    by = {(x.get('t'), str(x.get('call_date'))[:10]): x for x in (handoff or {}).get('items') or []}
    E = (pack or {}).get('earnings') or {}
    out = []
    for c in (E.get('new') or []) + (E.get('recent_20d') or []):
        if not isinstance(c, dict):
            continue
        x = by.get((c.get('t'), str(c.get('call_date'))[:10]))
        if not x:
            continue
        pn, hn = c.get('numbers') or {}, x.get('numbers') or {}
        diffs = [{'k': k, 'pack': pn.get(k), 'now': hn.get(k)} for k in NUM_KEYS if k in pn and pn.get(k) != hn.get(k)]
        line_now = (x.get('verdict') or {}).get('line')
        if c.get('verdict') and line_now and c.get('verdict') != line_now:
            diffs.append({'k': 'line', 'pack': c.get('verdict'), 'now': line_now})
        if diffs:
            names = [n for n in (c.get('t'), c.get('ko')) if n]
            out.append({'t': c.get('t'), 'ko': c.get('ko'), 'call_date': c.get('call_date'), 'diffs': diffs,
                        'in_article': any(re.search(r'(?<![A-Za-z])' + re.escape(n) + r'(?![A-Za-z])', article_text) for n in names)})
    return out


def main(A=None):
    A = list(sys.argv[1:] if A is None else A)
    arg = lambda k, d=None: A[A.index(k) + 1] if k in A and A.index(k) + 1 < len(A) else d
    hub = os.path.abspath(arg('--hub', ROOT))
    now = dt.datetime.now(KST)
    sat = arg('--sat') or last_saturday(now.date()).isoformat()
    pack = jl(os.path.join(hub, 'core', 'seokonomy', 'week', f'{sat}-pack.json'))
    ho = jl(os.path.join(hub, 'radar', 'handoff.json'))
    art = jl(os.path.join(hub, 'core', 'seokonomy', 'hold', sat, 'seokonomy.json'))
    res = {'sat': sat, 'at': now.isoformat(timespec='minutes'), 'pack_made': (pack or {}).get('made'), 'handoff_built': (ho or {}).get('built'),
           'about': 'core/seokonomy/tools/earn_drift.py — 집필 뒤 실적 레이더 숫자가 바뀐 회사(12/20 결정 C: 고치지 않고 알리기만)'}
    if not pack or not ho:
        res.update(state='missing', items=[], why='묶음 없음' if not pack else 'radar/handoff.json 없음')
    else:
        items = drift(pack, ho, json.dumps(art, ensure_ascii=False) if art else '')
        res.update(state='drift' if items else 'ok', items=items)
    path = arg('--out', os.path.join(hub, 'core', 'seokonomy', 'check', f'earn-{sat}.json'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    if res['state'] == 'drift' and '--no-letter' not in A:
        lp = os.path.join(hub, 'core', 'signal', 'hq', 'inbox', f'{now:%Y%m%d-%H%M}-seokonomy-어닝콜숫자변경.md')
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        rows = '\n'.join(f"- {x['t']} {x.get('ko') or ''}(콜 {x['call_date']}){' · 기사에 나옴' if x['in_article'] else ''}: "
                         + ', '.join(f"{d['k']} {d['pack']} → {d['now']}" for d in x['diffs'] if d['k'] != 'line')
                         + (' · 문장 바뀜' if any(d['k'] == 'line' for d in x['diffs']) else '') for x in res['items'])
        with open(lp, 'w', encoding='utf-8') as fh:
            fh.write(f"# 석코노미 {sat} 호 — 집필 뒤 어닝콜 숫자가 바뀐 회사 {len(res['items'])}곳\n- 보낸 곳: 서버 seokonomy-earn-drift\n- 받는 곳: hq(계정 A ⑥ 2차 차례도 읽음)\n"
                     f"- 급함: 오늘 06:30 전\n- 종류: 알림\n\n묶음({res['pack_made']}) 뒤 실적 레이더가 숫자를 고쳤다. 기사에 나온 회사는 ⑥이 지금 값으로 맞춘다(전체: {os.path.relpath(path, hub)}).\n\n{rows}\n")
        print('hq 편지:', lp)
    print(f"석코노미 {sat} 어닝콜 숫자 변경 검사: {res['state']} · {len(res.get('items') or [])}곳")
    return 0


if __name__ == '__main__':
    sys.exit(main())
