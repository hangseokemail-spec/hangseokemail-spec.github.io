#!/usr/bin/env python3
"""새 갈래(M~Z) 카드를 한 화면으로 묶는다: art.html과 작은 그림 art/*.webp
  python3 core/design/study/build_art.py
card.json에 art가 있고 견본 그림(demo.jpg)이 있는 카드만 넣는다. 카드를 더하거나 뺀 뒤 다시 돌린다."""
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


def main():
    out, rows = os.path.join(H, 'art'), []
    for f in sorted(glob.glob(os.path.join(H, 'elements', '*', 'card.json'))):
        c, d = json.load(open(f, encoding='utf-8')), os.path.dirname(f)
        if c.get('art') not in ORDER or not os.path.exists(os.path.join(d, 'demo.jpg')):
            continue
        rows.append({'id': c['id'], 'a': ORDER.index(c['art']), 'n': c['name'], 'w': c['why'], 'u': c['use'], 'x': c['avoid'],
                     's': c['site'], 'l': c['url'], 'm': str((c.get('made') or {}).get('at') or ''), 'h': int(os.path.exists(os.path.join(d, 'demo.html'))), **({'t': 1} if os.path.exists(os.path.join(d, 'demo.pptx')) else {})})
    # 팀이 이름을 가리고 붙여 본 등급(teams/<글자>/등급.json)이 있으면 버틴 것부터 보인다
    rank = {}
    for f in glob.glob(os.path.join(H, 'teams', '*', '등급.json')):
        g = json.load(open(f, encoding='utf-8'))
        rank.update({i: k for k, name in enumerate(('앞', '가운데', '안 견줌', '요소만')) for i in g.get(name, [])})
    rows.sort(key=lambda r: (r['a'], rank.get(r['id'], 2), r['id']))
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    for a in range(len(ORDER)):
        mine = [r for r in rows if r['a'] == a]
        for k in range(0, len(mine), PER):
            part = mine[k:k + PER]
            sheet = Image.new('RGB', (400 * COLS, 300 * -(-len(part) // COLS)), '#cfd5d8')
            for i, r in enumerate(part):
                sheet.paste(thumb(os.path.join(H, 'elements', r['id'], 'demo.jpg')), (i % COLS * 400, i // COLS * 300))
            buf = io.BytesIO()
            sheet.save(buf, 'WEBP', quality=72)
            name = f'{a}-{k // PER}-{hashlib.md5(buf.getvalue()).hexdigest()[:6]}.webp'
            open(os.path.join(out, name), 'wb').write(buf.getvalue())
            for i, r in enumerate(part):
                r['p'] = [name, i % COLS, i // COLS, -(-len(part) // COLS)]
    data = json.dumps({'arts': [NAME.get(a, a) for a in ORDER], 'rows': rows}, ensure_ascii=False).replace('</', '<\\/')
    page = open(os.path.join(H, 'art.tpl.html'), encoding='utf-8').read().replace('/*DATA*/null', data)
    with open(os.path.join(H, 'art.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    print(f'카드 {len(rows)}장, {len(page.encode()) // 1024}KB, 작은 그림 {len(os.listdir(out))}장')


if __name__ == '__main__':
    main()
