#!/usr/bin/env python3
"""카드를 두 화면으로 묶는다: 갈래별 art.html, 석스님이 하시는 일별 work.html, 작은 그림 art/*.webp
  python3 core/design/study/build_art.py
art.html에는 card.json에 art가 있고 견본 그림(demo.jpg)이 있는 카드만 넣는다.
work.html에는 works.json(일 > 화면 > 카드)에 적힌 카드와, card.json의 work에 "금융 앱/종목 하나"처럼 적은 카드를 넣는다.
카드를 더하거나 뺀 뒤 다시 돌린다."""
import glob, hashlib, io, json, os, shutil
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
ORDER = '발표 앱화면 게임화면 색 글자 한국미 자연 세계무늬 일러스트 사진 만화 캐릭터 잡지 정보그림 공간 물건 움직임 영상 인기 아름다움'.split()
NAME = {'한국미': '한국의 미', '세계무늬': '세계 무늬', '정보그림': '정보 그림'}


COLS, PER = 5, 40  # 작은 그림은 갈래마다 40장씩 한 장으로 붙인다(배포 파일 수를 아끼려고)


def thumb(pic):
    im = Image.open(pic).convert('RGB')
    w = min(im.width, im.height * 4 / 3)
    return im.crop((0, 0, int(w), int(w * 3 / 4))).resize((400, 300), Image.LANCZOS)


def picture(d):
    return next((p for p in ('demo.jpg', 'demo-1.jpg') if os.path.exists(os.path.join(d, p))), None)


def row(c, d, a):
    r = {'id': c['id'], 'a': a, 'n': c['name'], 'w': c['why'], 'u': c['use'], 'x': c['avoid'], 's': c['site'], 'l': c['url'],
         'm': str((c.get('made') or {}).get('at') or ''), 'h': int(os.path.exists(os.path.join(d, 'demo.html')))}
    if os.path.exists(os.path.join(d, 'demo.pptx')):
        r['t'] = 1
    if picture(d) != 'demo.jpg':
        r['g'] = picture(d)
    return r


def sheets(rows, out, tag=''):
    """작은 그림을 묶음마다 붙여 out에 쓰고, 줄마다 제자리(p)를 적는다"""
    for a in sorted({r['a'] for r in rows}):
        mine = [r for r in rows if r['a'] == a]
        for k in range(0, len(mine), PER):
            part = mine[k:k + PER]
            high = -(-len(part) // COLS)
            sheet = Image.new('RGB', (400 * COLS, 300 * high), '#cfd5d8')
            for i, r in enumerate(part):
                sheet.paste(thumb(os.path.join(H, 'elements', r['id'], r.get('g', 'demo.jpg'))), (i % COLS * 400, i // COLS * 300))
            buf = io.BytesIO()
            sheet.save(buf, 'WEBP', quality=72)
            name = f'{tag}{a}-{k // PER}-{hashlib.md5(buf.getvalue()).hexdigest()[:6]}.webp'
            open(os.path.join(out, name), 'wb').write(buf.getvalue())
            for i, r in enumerate(part):
                r['p'] = [name, i % COLS, i // COLS, high]


def write(name, data):
    text = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    page = open(os.path.join(H, 'art.tpl.html'), encoding='utf-8').read().replace('/*DATA*/null', text)
    with open(os.path.join(H, name), 'w', encoding='utf-8') as f:
        f.write(page)
    print(f"{name}: 카드 {len({r['id'] for r in data['rows']})}장, {len(page.encode()) // 1024}KB")


def main():
    out, cards = os.path.join(H, 'art'), {}
    for f in sorted(glob.glob(os.path.join(H, 'elements', '*', 'card.json'))):
        c = json.load(open(f, encoding='utf-8'))
        cards[c['id']] = c, os.path.dirname(f)
    # 팀이 이름을 가리고 붙여 본 등급(teams/<글자>/등급.json)이 있으면 버틴 것부터 보인다
    rank = {}
    for f in glob.glob(os.path.join(H, 'teams', '*', '등급.json')):
        g = json.load(open(f, encoding='utf-8'))
        rank.update({i: k for k, name in enumerate(('앞', '가운데', '안 견줌', '요소만')) for i in g.get(name, [])})
    rows = [row(c, d, ORDER.index(c['art'])) for c, d in cards.values() if c.get('art') in ORDER and picture(d) == 'demo.jpg']
    rows.sort(key=lambda r: (r['a'], rank.get(r['id'], 2), r['id']))

    works = json.load(open(os.path.join(H, 'works.json'), encoding='utf-8'))
    for i, (c, _) in cards.items():
        for at in c.get('work') or []:
            work, _, screen = at.partition('/')
            if screen not in works.get(work, {}):
                raise SystemExit(f'{i}: works.json에 없는 일이다: {at}')
            if i not in works[work][screen]:
                works[work][screen].insert(0, i)  # 일에 맞춰 새로 채운 카드를 앞에 보인다
    jobs = []
    for a, screens in enumerate(works.values()):
        for k, ids in enumerate(screens.values()):
            jobs += [{**row(*cards[i], a), 'k': k} for i in ids if i in cards and picture(cards[i][1])]

    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    sheets(rows, out)
    sheets(jobs, out, 'w')
    write('art.html', {'arts': [NAME.get(a, a) for a in ORDER], 'rows': rows})
    write('work.html', {'arts': list(works), 'screens': [list(s) for s in works.values()], 'rows': jobs})
    print(f'작은 그림 {len(os.listdir(out))}장')


if __name__ == '__main__':
    main()
