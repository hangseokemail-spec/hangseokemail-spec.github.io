#!/usr/bin/env python3
"""석스님 요청 특집 탭(ask)을 원고에 붙인다 — 토큰 0.

12/18 석스님: "내가 해달라고 지정한건 추가로 탭을 하나 더 만들어서 그건 따로 해줘".
전략실이 미리 쓴 `core/seokonomy/week/<토>-ask.json`(tab·nums·gloss·keep·week_watch)을
원고의 길목·말과 숫자 뒤, 공부 앞에 넣는다. 정규 탭은 건드리지 않는다.

  python3 core/seokonomy/tools/ask_merge.py <원고.json> --sat <토>   [--draft <경로>]

끝 코드: 0 붙임 · 1 특집 없음(그대로 감) · 2 모양·숫자 키 충돌(고칠 것).
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))


def main(a):
    if not a:
        print(__doc__)
        return 2
    path = a[0]
    sat = a[a.index('--sat') + 1] if '--sat' in a else None
    draft = a[a.index('--draft') + 1] if '--draft' in a else os.path.join(ROOT, 'core', 'seokonomy', 'week', f'{sat}-ask.json')
    try:
        dr = json.load(open(draft, encoding='utf-8'))
    except Exception as e:  # noqa: BLE001
        print(f'특집 없음({type(e).__name__}) — 그대로 간다: {draft}')
        return 1
    tab = dr.get('tab') or {}
    if tab.get('id') != 'ask' or not tab.get('blocks') or not tab.get('title'):
        print('특집 탭 모양이 틀림(id=ask·title·blocks)')
        return 2
    tab.setdefault('name', '특집')
    doc = json.load(open(path, encoding='utf-8'))
    nums = doc.setdefault('nums', {})
    for k, v in (dr.get('nums') or {}).items():
        if not k.startswith('sp_'):
            print(f'숫자 키 {k} — 특집 키는 sp_ 로 시작')
            return 2
        if k in nums and nums[k] != v:
            print(f'숫자 키 {k}가 원고에 다른 값으로 있음 — 특집 키를 바꿀 것')
            return 2
        nums[k] = v
    gl = doc.setdefault('gloss', {})
    for k, v in (dr.get('gloss') or {}).items():
        gl.setdefault(k, v)
    if dr.get('keep'):
        doc.setdefault('keep', {})['ask'] = dr['keep']
    rows = dr.get('week_watch') or []
    added = 0
    if rows:
        for t in doc.get('tabs') or []:
            if isinstance(t, dict) and t.get('id') == 'week':
                w = [b for b in t.get('blocks') or [] if b.get('t') == 'watch']
                if w:
                    have = {r.get('what') for r in w[-1].get('rows') or []}
                    for r in rows:
                        if r.get('what') not in have:
                            w[-1].setdefault('rows', []).append(r)
                            added += 1
    tabs = [t for t in (doc.get('tabs') or []) if not (isinstance(t, dict) and t.get('id') == 'ask')]
    at = next((i for i, t in enumerate(tabs) if isinstance(t, dict) and t.get('id') == 'study'), len(tabs))
    tabs.insert(at, tab)
    doc['tabs'] = tabs
    json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"특집 탭 붙임 — {tab.get('title')} · 숫자 {len(dr.get('nums') or {})}개 · 블록 {len(tab['blocks'])}개 · 한 주 watch +{added}")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
