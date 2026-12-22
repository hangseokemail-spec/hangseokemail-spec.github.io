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
        try:
            c = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):  # 다른 자리가 쓰는 중인 카드는 건너뛴다
            continue
        c['dir'] = os.path.relpath(os.path.dirname(p), H)
        out.append(c)
    return out


def rank(c, key, want):
    """맨 앞에 적힌 상황·내용이 그 요소의 본업이다: 첫째 3, 둘째 2, 그 뒤 1, 없으면 0."""
    v = c.get(key) or []
    return max(3 - v.index(want), 1) if want in v else 0


def score(c, a, won, grid):
    """(점수, 맞은 꼴) 또는 None(갈래가 다르거나 둘 다 안 맞음). 맞은 꼴은 '' 둘 다, '내용만', '상황만'."""
    if a.field and c.get('field') not in (a.field, 'all', None):
        return None
    s, k = rank(c, 'sit', a.sit), rank(c, 'con', a.con)
    if s + k == 0 or c.get('rebuild') is False:
        return None
    t = s + k + 3 * (c.get('id') == grid.get('first')) + (c.get('id') in grid.get('also', []))
    t += min(won[c.get('id')], 3) + (c.get('rebuild') is True)
    return t, ('' if s and k else '내용만' if k else '상황만')


def choose(got, n=6, loose=2):
    """둘 다 맞는 것부터. 같은 자리(id 앞머리)가 이어 나오면 1점씩 깎아 여러 자리가 섞이게 한다.
    한쪽만 맞는 것은 둘 다 맞는 것이 n보다 적을 때 loose개까지만, 꼬리표를 달아 채운다."""
    pool = sorted((x for x in got if x[0]), key=lambda x: x[1]['id'])
    both = [x for x in pool if not x[0][1]]
    out, seen = [], collections.Counter()
    while both and len(out) < n:
        best = max(both, key=lambda x: x[0][0] - seen[x[1]['id'].split('-')[0]])
        both.remove(best)
        seen[best[1]['id'].split('-')[0]] += 1
        out.append(best)
    rest = []  # 내용만 맞는 것 하나, 상황만 맞는 것 하나 순으로 번갈아(그림의 꼴은 내용이 먼저 정한다)
    half = [sorted((x for x in pool if x[0][1] == h), key=lambda x: -x[0][0]) for h in ('내용만', '상황만')]
    for pair in zip(*[h + [None] * len(pool) for h in half]):
        rest += [x for x in pair if x]
    return out + rest[:min(loose, n - len(out))]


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
    all_cards = cards()
    by = {c['id']: c for c in all_cards}
    out = []
    if grid.get('never'):
        f = (by.get(grid.get('first')) or {}).get('field')
        out.append(f"쓰지 말 것{f'({f} 요소 기준)' if a.field and f not in (a.field, 'all', None) else ''}: {grid['never'][:200]}")
    for (s, how), c in choose([(score(c, a, won, grid), c) for c in all_cards]):
        out.append(f"[{c['id']}]{f' ※{how} 맞음' if how else ''} {c.get('name', '')[:60]} | {str(c.get('use', ''))[:110]} | 피할 때: {str(c.get('avoid', ''))[:90]}" + (f" | 석스님 선택 {won[c['id']]}" if won[c['id']] else ''))
    far = [by[i] for i in [grid.get('first')] + grid.get('also', []) if i in by and a.field and by[i].get('field') not in (a.field, 'all', None)]
    if far:
        out.append('다른 갈래에서 짜임만 빌릴 것(실물 꼴은 다름): ' + ', '.join(f"[{c['id']}]({c.get('field')}) {c.get('name', '')[:24]}" for c in far[:3]))
    srcs = [r for p in sorted(glob.glob(os.path.join(H, 'sources', '*.jsonl'))) for r in rows(os.path.relpath(p, H))]
    for kind, name in (('see', '볼 곳'), ('use', '재료')):
        for (s, how), r in choose([(score(r, a, won, {}), r) for r in srcs if r.get('kind') == kind], 4, 1):
            out.append(f"{name}{f'(※{how} 맞음)' if how else ''}: {r['name'][:40]} {r['url'][:120]} | {r['why'][:80]}")
    text = ''
    for line in out:  # 4천 자 약속: 줄 가운데서 자르지 않고 넘치는 줄부터 버린다
        if len(text) + len(line) + 1 > 4000:
            break
        text += line + '\n'
    print(text.rstrip() or '맞는 조각이 아직 없음')


if __name__ == '__main__':
    main()
