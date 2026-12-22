#!/usr/bin/env python3
"""고른 조각만 꺼내 읽는 도구. 창고가 커져도 한 번에 나오는 양은 같다.
  pick.py glance trend --field app       상황×내용에 맞는 요소 여섯, 볼 곳 넷, 재료 넷 (4천 자 안)
  pick.py --get <id> [<id> …]            고른 요소의 카드 전체와 파일 자리
"""
import argparse, collections, glob, json, os

H = os.path.dirname(os.path.abspath(__file__))


def rows(p):
    p = os.path.join(H, p)
    return [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()] if os.path.exists(p) else []


def cards():
    out = []
    for p in sorted(glob.glob(os.path.join(H, 'elements', '*', 'card.json'))):
        c = json.load(open(p, encoding='utf-8'))
        c['dir'] = os.path.relpath(os.path.dirname(p), H)
        out.append(c)
    return out


def score(c, a, won, grid):
    if a.field and c.get('field') not in (a.field, 'all', None):
        return -1
    s = 2 * (a.sit in (c.get('sit') or [])) + 2 * (a.con in (c.get('con') or []))
    if s == 0 or c.get('rebuild') is False:
        return -1
    s += 3 * (c.get('id') == grid.get('first')) + (c.get('id') in grid.get('also', []))
    return s + min(won[c.get('id')], 3) + (c.get('rebuild') is True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sit', nargs='?')
    ap.add_argument('con', nargs='?')
    ap.add_argument('--field', choices=['app', 'ppt', 'game', 'mag'])
    ap.add_argument('--get', nargs='+')
    a = ap.parse_args()
    if a.get:
        for c in cards():
            if c['id'] in a.get:
                print(json.dumps(c, ensure_ascii=False, indent=1))
                print('파일:', ', '.join(sorted(os.listdir(os.path.join(H, c['dir'])))))
        return
    if not (a.sit and a.con):
        ap.error('상황과 내용을 적으세요(README 4절)')
    won = collections.Counter(e for r in rows('picks.jsonl') for e in r.get('els', []))
    grid = json.load(open(os.path.join(H, 'grid.json'), encoding='utf-8')).get(f'{a.sit}×{a.con}') or {}
    out = [f"쓰지 말 것: {grid['never'][:200]}"] if grid.get('never') else []
    got = [(score(c, a, won, grid), c) for c in cards()]
    for s, c in sorted((x for x in got if x[0] > 0), key=lambda x: -x[0])[:6]:
        out.append(f"[{c['id']}] {c.get('name', '')} | {str(c.get('use', ''))[:110]} | 피할 때: {str(c.get('avoid', ''))[:90]} | 석스님 선택 {won[c['id']]}")
    for kind, name in (('see', '볼 곳'), ('use', '재료')):
        src = [(score(r, a, won, {}), r) for r in rows('sources/sources.jsonl') if r.get('kind') == kind]
        for s, r in sorted((x for x in src if x[0] > 0), key=lambda x: -x[0])[:4]:
            out.append(f"{name}: {r['name'][:40]} {r['url'][:120]} | {r['why'][:80]}")
    print('\n'.join(out)[:4000] or '맞는 조각이 아직 없음')


if __name__ == '__main__':
    main()
