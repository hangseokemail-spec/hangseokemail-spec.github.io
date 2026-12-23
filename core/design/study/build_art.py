#!/usr/bin/env python3
"""새 갈래(M~Z) 카드를 한 화면으로 묶는다: art.html과 작은 그림 art/<카드>.webp
  python3 core/design/study/build_art.py
card.json에 art가 있고 견본 그림(demo.jpg)이 있는 카드만 넣는다. 카드를 더하거나 뺀 뒤 다시 돌린다."""
import glob, json, os
from PIL import Image

H = os.path.dirname(os.path.abspath(__file__))
ORDER = '아름다움 글자 한국미 자연 세계무늬 일러스트 사진 만화 캐릭터 잡지 정보그림 공간 물건 움직임 영상 인기'.split()
NAME = {'한국미': '한국의 미', '세계무늬': '세계 무늬', '정보그림': '정보 그림'}


def main():
    out, rows = os.path.join(H, 'art'), []
    os.makedirs(out, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(H, 'elements', '*', 'card.json'))):
        c, d = json.load(open(f, encoding='utf-8')), os.path.dirname(f)
        pic = os.path.join(d, 'demo.jpg')
        if c.get('art') not in ORDER or not os.path.exists(pic):
            continue
        small = os.path.join(out, c['id'] + '.webp')
        if not os.path.exists(small) or os.path.getmtime(small) < os.path.getmtime(pic):
            im = Image.open(pic).convert('RGB')
            w = min(im.width, im.height * 4 / 3)
            im.crop((0, 0, int(w), int(w * 3 / 4))).resize((400, 300), Image.LANCZOS).save(small, quality=72)
        rows.append({'id': c['id'], 'a': ORDER.index(c['art']), 'n': c['name'], 'w': c['why'], 'u': c['use'], 'x': c['avoid'],
                     's': c['site'], 'l': c['url'], 'm': str((c.get('made') or {}).get('at') or ''), 'h': int(os.path.exists(os.path.join(d, 'demo.html')))})
    live = {r['id'] + '.webp' for r in rows}
    for f in os.listdir(out):
        if f not in live:
            os.remove(os.path.join(out, f))
    rows.sort(key=lambda r: (r['a'], r['id']))
    data = json.dumps({'arts': [NAME.get(a, a) for a in ORDER], 'rows': rows}, ensure_ascii=False).replace('</', '<\\/')
    page = open(os.path.join(H, 'art.tpl.html'), encoding='utf-8').read().replace('/*DATA*/null', data)
    with open(os.path.join(H, 'art.html'), 'w', encoding='utf-8') as f:
        f.write(page)
    print(f'카드 {len(rows)}장, {len(page.encode()) // 1024}KB')


if __name__ == '__main__':
    main()
