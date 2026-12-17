#!/usr/bin/env python3
"""석코노미 공부 탭 초고를 그 주 원고에 붙인다 — 토큰 0. 규칙 원본 core/seokonomy/SPEC.md 3-7절.

  python3 core/seokonomy/tools/study_merge.py <원고.json> --sat <토> [--draft 경로]
    초고 기본 core/seokonomy/week/<토>-study.json  {"v":3,"sat","sub","sub_ko","sector","tab":{...},"nums":{},"gloss":{}}
    - 원고에 study 탭이 이미 있으면 바꾼다(다시 돌려도 같은 결과)
    - 탭은 맨 끝(길목·말과 숫자 뒤)
    - nums 키는 st_ 로 시작해야 하고, 원고에 같은 키가 다른 값으로 있으면 멈춘다(끝 코드 2)
    - gloss는 원고에 없는 말만 더한다
    - 초고가 없거나 탭 모양이 틀리면 원고를 건드리지 않고 끝 코드 1(공부 탭 없이 나간다 — SPEC 9절 버리는 순서)
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))


def main(a):
    if not a or a[0].startswith('--'):
        print(__doc__)
        return 1
    path = a[0]
    sat = a[a.index('--sat') + 1] if '--sat' in a else None
    draft = a[a.index('--draft') + 1] if '--draft' in a else os.path.join(ROOT, 'core', 'seokonomy', 'week', f'{sat}-study.json')
    try:
        dr = json.load(open(draft, encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        print(f'공부 초고 없음({type(e).__name__}) — 공부 탭 없이 간다: {draft}')
        return 1
    tab = dr.get('tab') or {}
    if tab.get('id') != 'study' or not tab.get('blocks') or not tab.get('title'):
        print('공부 초고 탭 모양이 틀림(id=study·title·blocks) — 공부 탭 없이 간다')
        return 1
    tab.setdefault('name', '공부')
    for k in ('sub', 'sub_ko', 'sector'):
        if dr.get(k) and not tab.get(k):
            tab[k] = dr[k]
    doc = json.load(open(path, encoding='utf-8'))
    nums = doc.setdefault('nums', {})
    for k, v in (dr.get('nums') or {}).items():
        if not k.startswith('st_'):
            print(f'숫자 키 {k} — 공부 탭 키는 st_ 로 시작')
            return 2
        if k in nums and nums[k] != v:
            print(f'숫자 키 {k}가 원고에 다른 값으로 있음 — 초고 키를 바꿀 것')
            return 2
        nums[k] = v
    gl = doc.setdefault('gloss', {})
    for k, v in (dr.get('gloss') or {}).items():
        gl.setdefault(k, v)
    tabs = [t for t in (doc.get('tabs') or []) if not (isinstance(t, dict) and t.get('id') == 'study')]
    tabs.append(tab)
    doc['tabs'] = tabs
    json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"공부 탭 붙임 — {tab.get('sub_ko') or ''} · 숫자 {len(dr.get('nums') or {})}개 · 블록 {len(tab['blocks'])}개")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
