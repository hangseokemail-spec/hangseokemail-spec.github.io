#!/usr/bin/env python3
"""고른 조각만 꺼내 읽는 도구. 창고가 커져도 한 번에 나오는 양은 같다.
  pick.py --work                         만들 것의 이름과 화면 목록. 처음이면 여기서 시작한다
  pick.py --work 발표                    그 일의 화면마다 센 것 셋
  pick.py --work 발표/표지               센 것 넷의 값 전부와 파일, 색의 짝 둘, 한 벌의 틀 둘(값과 파일을 그대로 가져다 쓴다)
  pick.py glance trend --field app       상황×내용에 맞는 요소 여섯, 볼 곳 넷, 재료 넷 (4천 자 안)
  pick.py --get <id> [<id> …]            고른 요소나 틀의 카드 전체와 파일 자리
  pick.py --frames [--field ppt]         작품 한 벌의 틀(색의 짝, 도형, 유지되는 모양, 뼈대) 여섯. 최근 것부터
  pick.py --how [단계] [--field ppt]     전문가가 일하는 방법 여덟(단계: 처음 정하기, 뼈대, 글자, 색, 도형, 그림, 움직임, 고치기, 보여 주기)
  pick.py --color [--env …] [--image …] [--context …] [--field app]   환경·이미지·맥락에 맞는 색 한 벌 넷
  pick.py --art 사진 [찾을 말] [--field app]   캐릭터·사진·일러스트·글자·움직임·영상·정보그림·아름다움 카드 여덟
원본이 나온 때(made.at)가 최근일수록 앞선다: 여섯 달 안 +2, 한 해 안 +1, 그보다 오래됐거나 모르면 0(README 3-1절).
"""
import argparse, collections, datetime as dt, glob, json, os, re

H = os.path.dirname(os.path.abspath(__file__))


def rows(p):
    p = os.path.join(H, p)
    return [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()] if os.path.exists(p) else []


def cards(kind='elements'):
    out = []
    for p in sorted(glob.glob(os.path.join(H, kind, '*', 'card.json'))):
        try:
            c = json.load(open(p, encoding='utf-8'))
        except (OSError, ValueError):  # 다른 자리가 쓰는 중인 카드는 건너뛴다
            continue
        c['dir'] = os.path.relpath(os.path.dirname(p), H)
        out.append(c)
    return out


def redo(c):
    """카드 글만으로 다시 만들어 본 시험(E팀): True 통과, False 떨어짐, None 안 해 봄. 8점을 넘고 0점 난 항목이 없어야 통과."""
    r = c.get('rebuild')
    return r.get('score', 0) >= 8 and not r.get('zero') if isinstance(r, dict) else r


def rank(c, key, want):
    """맨 앞에 적힌 상황·내용이 그 요소의 본업이다: 첫째 3, 둘째 2, 그 뒤 1, 없으면 0."""
    v = c.get(key) or []
    return max(3 - v.index(want), 1) if want in v else 0


def age(c):
    """원본이 나온 뒤 지난 달 수. 모르면 None. at은 "2026-11"이나 "2026"(해만 알면 그해 1월로 쳐서 후하게 주지 않는다)."""
    m = re.match(r'(\d{4})(?:-(\d{2}))?', str((c.get('made') or {}).get('at') or ''))
    if not m:
        return None
    t = dt.date.today()
    return max((t.year - int(m[1])) * 12 + t.month - int(m[2] or 1), 0)


def fresh(c):
    n = age(c)
    return 0 if n is None or n > 12 else 2 if n <= 6 else 1


def newest(c):
    """같은 점수일 때 최근 것부터, 때를 모르는 것은 맨 뒤."""
    n = age(c)
    return -(9999 if n is None else n)


def when(c):
    at = (c.get('made') or {}).get('at')
    return f' ({at})' if at else ''


def score(c, a, won, grid):
    """(점수, 맞은 꼴) 또는 None(갈래가 다르거나 둘 다 안 맞음). 맞은 꼴은 '' 둘 다, '내용만', '상황만'."""
    if a.field and c.get('field') not in (a.field, 'all', None):
        return None
    s, k = rank(c, 'sit', a.sit), rank(c, 'con', a.con)
    if s + k == 0 or c.get('rebuild') is False:
        return None
    t = s + k + 3 * (c.get('id') == grid.get('first')) + (c.get('id') in grid.get('also', []))
    t += min(won[c.get('id')], 3) + (redo(c) is True) + fresh(c)
    return t, ('' if s and k else '내용만' if k else '상황만')


def choose(got, n=6, loose=2):
    """둘 다 맞는 것부터. 같은 자리(id 앞머리)가 이어 나오면 1점씩 깎아 여러 자리가 섞이게 한다.
    한쪽만 맞는 것은 둘 다 맞는 것이 n보다 적을 때 loose개까지만, 꼬리표를 달아 채운다."""
    pool = sorted((x for x in got if x[0]), key=lambda x: x[1]['id'])
    both = [x for x in pool if not x[0][1]]
    out, seen = [], collections.Counter()
    while both and len(out) < n:
        best = max(both, key=lambda x: (x[0][0] - seen[x[1]['id'].split('-')[0]], newest(x[1])))
        both.remove(best)
        seen[best[1]['id'].split('-')[0]] += 1
        out.append(best)
    rest = []  # 내용만 맞는 것 하나, 상황만 맞는 것 하나 순으로 번갈아(그림의 꼴은 내용이 먼저 정한다)
    half = [sorted((x for x in pool if x[0][1] == h), key=lambda x: (-x[0][0], -newest(x[1]))) for h in ('내용만', '상황만')]
    for pair in zip(*[h + [None] * len(pool) for h in half]):
        rest += [x for x in pair if x]
    return out + rest[:min(loose, n - len(out))]


ARTS = '캐릭터 사진 일러스트 글자 움직임 영상 정보그림 아름다움 공간 물건 한국미 자연 세계무늬 만화 인기 잡지 발표 앱화면 게임화면 색 티'.split()


def arts(a):
    """갈래(art) 카드. 찾을 말이 있으면 이름·쓰임·값에 그 말이 든 것만."""
    got = [c for c in cards() if c.get('art') == a.art and (not a.field or c.get('field') in (a.field, 'all'))
           and c.get('rebuild') is not False and (not a.sit or a.sit in json.dumps(c, ensure_ascii=False))]
    for c in sorted(got, key=lambda c: (-fresh(c), -newest(c), c['id']))[:8]:
        vals = ', '.join(f'{k} {v}' for k, v in (c.get('values') or {}).items())
        print(f"[{c['id']}]{when(c)} {c.get('name', '')[:50]} | {vals[:220]} | {str(c.get('use', ''))[:100]} | 피할 때: {str(c.get('avoid', ''))[:80]}")
    print(f'{len(got)}장 가운데 {min(len(got), 8)}장. 자세히는 --get <id>' if got else '맞는 카드가 아직 없음')


# 일마다 색과 틀을 찾을 말: (갈래, 환경, 맥락)
LOOK = {'금융 앱': ('app', '밝은 방', '차분한 보고'), '신문과 잡지': ('mag', '종이', '설명'), '발표 PPT': ('ppt', '큰 무대', '설득'),
        '수업과 과학': ('ppt', '밝은 방', '설명'), '글과 문서': ('mag', '종이', '차분한 보고'), '어린이 게임': ('game', '밝은 방', '놀이'),
        '가족 앨범': ('app', '밝은 방', '추모와 기억'), 'AI 작업실': ('app', '어두운 화면', '차분한 보고'), '그 밖의 앱': ('app', '밝은 방', '설명')}


def work_ids(all_cards):
    """일 > 화면 > 카드. 그 일에 맞춰 만든 카드(card.json의 work)가 먼저, 그다음 견주기에서 버틴 것, 최근 것."""
    by = {c['id']: c for c in all_cards}
    works = json.load(open(os.path.join(H, 'works.json'), encoding='utf-8'))
    made = collections.defaultdict(list)
    for c in all_cards:
        for at in c.get('work') or []:
            work, _, screen = at.partition('/')
            if screen not in works.get(work, {}):
                raise SystemExit(f"{c['id']}: works.json에 없는 일이다: {at}")
            made[at].append(c['id'])
    grade = {}
    for f in glob.glob(os.path.join(H, 'teams', '*', '등급.json')):
        g = json.load(open(f, encoding='utf-8'))
        grade.update({i: k for k, name in enumerate(('앞', '가운데', '안 견줌', '요소만')) for i in g.get(name, [])})
    for work, screens in works.items():
        for screen, ids in screens.items():
            mine = made[f'{work}/{screen}']
            ids = [i for i in dict.fromkeys(mine + ids) if i in by]
            screens[screen] = sorted(ids, key=lambda i: (i not in mine, grade.get(i, 2), -fresh(by[i])))
    return works


TELLS = {'발표 PPT': '', '수업과 과학': '', '금융 앱': '앱', '가족 앨범': '앱', 'AI 작업실': '앱', '그 밖의 앱': '앱', '어린이 게임': '게임'}


SNS = {'글과 문서': ('글', '한국 카드뉴스·표지'), '신문과 잡지': ('글', '사진')}   # 글, 카드뉴스, 사진에서 센 것(ai-tells/sns/정의.md)


def tells(work, screen):
    """그 일에서 AI처럼 보이게 만드는 것 가운데 세어서 빼기로 정한 것(ai-tells/). 아직 세지 않은 일이면 아무것도 내지 않는다."""
    if work in SNS:
        print('\n■ 이러면 AI가 만든 것처럼 보인다 (글을 다 쓰면 python3 core/design/study/ai-tells/sns/글점검.py 글.md)')
        for t in json.load(open(os.path.join(H, 'ai-tells', 'sns', '자료.json'), encoding='utf-8'))['특징']:
            if t['갈래'] in SNS[work] and t['판정'] in ('빼기', '줄이기'):
                print(f"- {t['이름']} → {t['대신']}")
        return
    pre = '' if '캐릭터' in screen else {'앱': 'ai-app-', '게임': 'ai-game-'}.get(TELLS.get(work), '')
    if pre:   # 견본 카드에 티, 바꾸는 법, 판정이 함께 있다. 다 세지 못한 것은 그렇다고 적는다
        rows = [c for c in cards() if c['id'].startswith(pre)]
        rank = lambda c: ('빼기', '줄이기').index(v) if (v := c['values'].get('판정', '').split('.')[0].strip()) in ('빼기', '줄이기') else 2
        if rows:
            print('\n■ 이러면 AI가 만든 것처럼 보인다')
        for c in sorted(rows, key=rank):
            print(f"- [{c['id']}] {c['name']} → {c['values'].get('바꾸기', '')}" + (' (아직 확실하지 않음)' if rank(c) == 2 else ''))
        return
    p = os.path.join(H, 'ai-tells', '캐릭터' if '캐릭터' in screen else TELLS.get(work, '없음'), 'tells.json')
    if not os.path.exists(p):
        return
    print('\n■ 이러면 AI가 만든 것처럼 보인다')
    for t in json.load(open(p, encoding='utf-8')):
        if t.get('판정') in ('빼기', '줄이기') or t.get('이름표') == '클로드 티':
            print(f"- {t['이름']} → {t['대신']}")


def works(a):
    all_cards = cards()
    by, table = {c['id']: c for c in all_cards}, work_ids(all_cards)
    want, _, part = a.work.partition('/')
    hit = [w for w in table if want.replace(' ', '') in w.replace(' ', '')]
    if not want or not hit:
        if want:
            print(f'"{want}"이라는 일은 없음. 이 가운데 고를 것')
        for w, screens in table.items():
            print(f"{w}: {', '.join(f'{s} {len(v)}장' for s, v in screens.items())}")
        return
    got = [(w, s) for w in hit for s in table[w] if part.replace(' ', '') in s.replace(' ', '')]
    if not part or not got:
        for w in hit:
            for s, ids in table[w].items():
                print(f"■ {w}/{s}" + ('' if ids else ' 아직 없음'))
                for i in ids[:3]:
                    print(f"  [{i}] {by[i]['name'][:44]} | {str(by[i].get('use', ''))[:70]}")
        return
    for w, s in got[:2]:
        print(f'■ {w}/{s}')
        for i in table[w][s][:4 if len(got) == 1 else 2]:
            c = by[i]
            print(f"\n[{i}]{when(c)} {c['name']}\n왜 좋은가: {c['why']}\n쓸 때: {c['use']}\n피할 때: {c['avoid']}")
            for k, v in (c.get('values') or {}).items():
                print(f'  {k}: {str(v)[:500]}')
            print('파일:', ', '.join(f"{c['dir']}/{f}" for f in sorted(os.listdir(os.path.join(H, c['dir']))) if f != 'card.json'))
        rest = table[w][s][4:]
        if rest:
            print('\n더 볼 것(--get):', ', '.join(rest))
    if got[0][0] not in LOOK:  # 'AI 티 빼기'는 만들 일이 아니라서 색과 틀이 없다
        return
    tells(*got[0])
    field, a.env, a.context = LOOK[got[0][0]]
    a.field = a.field or field
    print('\n■ 색의 짝')
    colors(a, 2)
    print('\n■ 작품 한 벌의 틀(--get으로 자세히)')
    frames(a, 2)
    print('\n만든 뒤에는 skills/점검.md로 클로드 티와 회색 보기를 확인한다.')


WORDS = {'env': ('환경', '밝은 방|어두운 화면|큰 무대|햇빛 아래|종이'), 'image': ('이미지', '사진|삽화|차트|글자만|캐릭터|물건'),
         'context': ('맥락', '경고|축하|차분한 보고|설득|설명|놀이|추모와 기억|고급|계절')}


def colors(a, n=4):
    """물은 조건에 많이 맞는 순서. 묻지 않은 조건은 따지지 않고, 하나도 안 맞으면 내지 않는다."""
    ask = {k: getattr(a, k) for k in ('env', 'image', 'context') if getattr(a, k)}
    wrong = [k for k in WORDS if k in ask and ask[k] not in WORDS[k][1].split('|')]
    if wrong:  # 없는 말로 부르면 늘 같은 카드가 나온다(E·F팀 3회차: 24번 가운데 24번). 고를 말을 보여 주고 멈춘다
        for k in wrong:
            print(f"--{k} \"{ask[k]}\"는 없는 말. {WORDS[k][0]}은 이 가운데 하나로: {WORDS[k][1].replace('|', ' / ')}")
        raise SystemExit(2)
    p = os.path.join(H, 'color-grid.json')
    grid = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    cell = grid.get(f'{a.env}×{a.image}×{a.context}') or {}
    if cell.get('never'):
        print('쓰지 말 것:', cell['never'][:200])
    got = []
    for f in sorted(glob.glob(os.path.join(H, 'colors', '*.json'))):
        try:
            c = json.load(open(f, encoding='utf-8'))
        except (OSError, ValueError):  # 다른 자리가 쓰는 중
            continue
        hit = [k for k, v in ask.items() if v in (c.get(k) or [])]
        if (a.field and c.get('field') not in (a.field, 'all')) or (ask and not hit):
            continue
        s = 3 * len(hit) + fresh(c) + 3 * (c.get('id') == cell.get('first')) + (c.get('id') in cell.get('also', []))
        got.append((s, newest(c), c, [k for k in ask if k not in hit]))
    names = {'env': '환경', 'image': '이미지', 'context': '맥락'}
    for s, _, c, miss in sorted(got, key=lambda x: (-x[0], -x[1], x[2]['id']))[:n]:
        roles = ', '.join(f"{r.get('role')} {r.get('hex')} {r.get('area')}%" for r in c.get('roles', []))
        print(f"[{c['id']}]{when(c)}{' ※안 맞음: ' + ', '.join(names[m] for m in miss) if miss else ''} {c.get('name', '')[:50]} | {roles[:260]} | 전하는 것: {str(c.get('says', ''))[:110]} | 섞기: {str(c.get('mix', ''))[:120]} | 부딪힘: {str(c.get('clash', ''))[:80]} | 견본 {c.get('sample', '')}")
    if not got:
        print('맞는 색 카드가 아직 없음')


def frames(a, n=6):
    got = [c for c in cards('frames') if not a.field or c.get('field') in (a.field, 'all')]
    for c in sorted(got, key=lambda c: (-fresh(c), -newest(c), c['id']))[:n]:
        keep = ', '.join(k.get('what', '') for k in c.get('keep', []))
        print(f"[{c['id']}]{when(c)} {c.get('name', '')[:60]} | 유지되는 모양: {keep[:120]} | {str(c.get('use', ''))[:110]}")
    if not got:
        print('저장된 틀이 아직 없음')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('sit', nargs='?')
    ap.add_argument('con', nargs='?')
    ap.add_argument('--field', choices=['app', 'ppt', 'game', 'mag'])
    ap.add_argument('--work', nargs='?', const='')
    ap.add_argument('--get', nargs='+')
    ap.add_argument('--frames', action='store_true')
    ap.add_argument('--how', nargs='?', const='')
    ap.add_argument('--color', action='store_true')
    ap.add_argument('--art', choices=ARTS)
    for k in ('env', 'image', 'context'):
        ap.add_argument('--' + k)
    a = ap.parse_args()
    if a.work is not None:
        works(a)
        return
    if a.get:
        for c in cards() + cards('frames'):
            if c['id'] in a.get:
                print(json.dumps(c, ensure_ascii=False, indent=1))
                print('파일:', ', '.join(sorted(os.listdir(os.path.join(H, c['dir'])))))
        return
    if a.frames:
        frames(a)
        return
    if a.how is not None:
        got = [m for m in rows('methods.jsonl') if (not a.how or m.get('step') == a.how) and (not a.field or m.get('field') in (a.field, 'all'))]
        for m in sorted(got, key=lambda m: (-fresh(m), -newest(m), m['id']))[:8]:
            print(f"[{m['id']}]{when(m)} {m.get('who', '')[:30]} · {m.get('step', '')} | {str(m.get('does', ''))[:200]} | 하지 않는 것: {str(m.get('instead', ''))[:80]} | 해 볼 것: {str(m.get('try', ''))[:90]}")
        if not got:
            print('저장된 방법이 아직 없음')
        return
    if a.color:
        colors(a)
        return
    if a.art:
        arts(a)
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
        out.append(f"[{c['id']}]{f' ※{how} 맞음' if how else ''} {c.get('name', '')[:60]}{when(c)} | {str(c.get('use', ''))[:110]} | 피할 때: {str(c.get('avoid', ''))[:90]}" + (f" | 석스님 선택 {won[c['id']]}" if won[c['id']] else '')
                   + (' | 카드 글만으로는 똑같이 안 나옴: demo.html 코드까지 볼 것' if redo(c) is False else ''))
    far = [by[i] for i in [grid.get('first')] + grid.get('also', []) if i in by and a.field and by[i].get('field') not in (a.field, 'all', None)]
    if far:
        out.append('다른 갈래에서 짜임만 빌릴 것(실물 꼴은 다름): ' + ', '.join(f"[{c['id']}]({c.get('field')}) {c.get('name', '')[:24]}" for c in far[:3]))
    srcs = [r for p in sorted(glob.glob(os.path.join(H, 'sources', '*.jsonl'))) for r in rows(os.path.relpath(p, H))]
    for kind, name in (('see', '볼 곳'), ('use', '재료')):
        for (s, how), r in choose([(score(r, a, won, {}), r) for r in srcs if r.get('kind') == kind], 4, 1):
            out.append(f"{name}{f'(※{how} 맞음)' if how else ''}: {r['name'][:40]}{when(r)} {r['url'][:120]} | {r['why'][:80]}")
    text = ''
    for line in out:  # 4천 자 약속: 줄 가운데서 자르지 않고 넘치는 줄부터 버린다
        if len(text) + len(line) + 1 > 4000:
            break
        text += line + '\n'
    print(text.rstrip() or '맞는 조각이 아직 없음')


if __name__ == '__main__':
    main()
