#!/usr/bin/env python3
"""눌러 보는 한 화면을 만든다.
  build.py              index.html (허브용, 실물은 ../../elements/<id>/demo.html)
  build.py <폴더>       한 폴더에 실물과 그림까지 담는다(다른 곳에 올릴 때)
그림은 t/<id>.jpg(390×660). 갈래와 차례는 아래 G."""
import html, json, os, re, shutil, sys
H = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(H, '../../elements')
G = [('앨범', 'tear-day tear-mend light-carries tilt-years slide-lantern vowel-hold fold-focus chapter-walk meets-younger'),
     ('금융 화면', 'headline-carry deposit-lands same-day-zoom column-add line-grows gap-opens notch-dial press-leans line-folds-candle button-becomes-sheet board-flips tide-mark'),
     ('아이 게임', 'seal-to-space crane-ship button-monsters pot-answers tongue-tape pegs-hang-stars drum-hush egg-candle tower-sinks crack-then-break line-swims beat-ahead funny-miss kwang-scale gourd-combo chalk-drift'),
     ('매일 여는 앱', 'digits-pass chore-lights-tree hold-to-promise line-was-neck'),
     ('내려 보는 누리집', 'scroll-cooling night-door letters-become-data circle-unrolls dust-gathers cloud-parts lantern-wave'),
     ('발표', 'bar-opens-next wheel-stops batchim-push ppt-wheel-list ppt-camera-walk ppt-one-bar-stays ppt-row-becomes-page')]
out = sys.argv[1] if len(sys.argv) > 1 else None
items, groups = [], []
for g, ids in G:
    row = []
    for k in ids.split():
        k = 'q-' + k; src = os.path.join(E, k, 'demo.html')
        ppt = os.path.join(E, k, 'demo.pptx')
        if os.path.exists(ppt):
            pics = sorted((f for f in os.listdir(os.path.join(E, k)) if re.fullmatch(r'demo-\d+\.jpg', f)), key=lambda f: int(f[5:-4]))
            name = json.load(open(os.path.join(E, k, 'card.json'), encoding='utf-8'))['name']
            base = f'd/{k}/' if out else f'../../elements/{k}/'
            row.append(len(items)); items.append({'id': k, 'name': name, 'g': g, 'ppt': base + 'demo.pptx', 'pics': [base + f for f in pics]})
            if out:
                os.makedirs(f'{out}/d/{k}', exist_ok=True); os.makedirs(out + '/t', exist_ok=True)
                for f in pics + ['demo.pptx']:
                    shutil.copy(os.path.join(E, k, f), f'{out}/d/{k}/{f}')
                shutil.copy(f'{H}/t/{k}.jpg', f'{out}/t/{k}.jpg')
            continue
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
