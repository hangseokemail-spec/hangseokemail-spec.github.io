#!/usr/bin/env python3
"""눌러 보는 한 화면을 만든다.
  build.py              index.html (허브용, 실물은 ../../elements/<id>/demo.html)
  build.py <폴더>       한 폴더에 실물과 그림까지 담는다(다른 곳에 올릴 때)
그림은 t/<id>.jpg(390×660). 갈래와 차례는 아래 G."""
import html, json, os, re, shutil, sys
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '../../elements')
G = [('앨범', 'fold-focus tear-mend tear-day'),
     ('금융 화면', 'column-add line-grows same-day-zoom notch-dial headline-carry'),
     ('아이 게임', 'squish-merge sand-pour egg-candle funny-miss chalk-drift roll-the-tray look-before-land thick-water-thin-air'),
     ('치는 맛', 'gourd-combo last-stone parry-lid plaster-fall'),
     ('소리', 'lantern-wave shape-echo drum-hush glass-pour'),
     ('움직이는 한글', 'batchim-push kwang-scale vowel-hold'),
     ('발표', 'bar-opens-next chosung-door row-by-row-pullback wheel-stops')]
out = sys.argv[1] if len(sys.argv) > 1 else None
items, groups = [], []
for g, ids in G:
    row = []
    for k in ids.split():
        k = 'q-' + k; src = os.path.join(E, k, 'demo.html')
        if not os.path.exists(src):
            continue
        name = html.unescape(re.search(r'<title>([^<]*)', open(src, encoding='utf-8').read())[1])
        row.append(len(items)); items.append({'id': k, 'name': name, 'g': g, 'src': f'd/{k}.html' if out else f'../../elements/{k}/demo.html'})
        if out:
            os.makedirs(out + '/d', exist_ok=True); os.makedirs(out + '/t', exist_ok=True)
            shutil.copy(src, f'{out}/d/{k}.html'); shutil.copy(f'{H}/t/{k}.jpg', f'{out}/t/{k}.jpg')
    groups.append([g, row])
page = open(os.path.join(H, 'index.src.html'), encoding='utf-8').read().replace('/*DATA*/', f'const S={json.dumps(items, ensure_ascii=False)},G={json.dumps(groups, ensure_ascii=False)};')
open(os.path.join(out or H, 'index.html'), 'w', encoding='utf-8').write(page)
print(len(items), '개')
