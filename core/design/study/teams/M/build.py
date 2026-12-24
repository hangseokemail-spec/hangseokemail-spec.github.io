#!/usr/bin/env python3
"""보는 화면(index.html)이 읽는 data.js를 만든다. 자료를 고치면 다시 돌린다."""
import glob, json, os
H = os.path.dirname(os.path.abspath(__file__))
J = lambda p: json.load(open(os.path.join(H, p), encoding='utf-8'))
motions = [J(os.path.relpath(p, H)) for p in sorted(glob.glob(os.path.join(H, 'motions', '*.json')))]
for m in motions:
    for k in ('src', 'seen', 'propNote'): m.pop(k, None)
faces = [{k: v for k, v in f.items() if k != 'src'} for f in J('faces/faces.json')]
chars = J('charm/proportions.json')
el = {}
for p in glob.glob(os.path.join(H, '../../elements/m-*/card.json')):  # 창고에 실물이 있으면 이어 준다
    c = json.load(open(p, encoding='utf-8')); el[str(c.get('from', '')).split()[-1].split('의')[-1] if c.get('from') else ''] = c['id']
best = []
for d in ('charm', 'sheets', 'faces', 'actions', 'sports', 'look', 'games', 'toons', 'world/eastasia', 'world/europe', 'world/latam-africa', 'world/south-asia-mideast'):
    p = os.path.join(H, d, 'cards.jsonl')
    for l in open(p, encoding='utf-8') if os.path.exists(p) else []:
        c = json.loads(l)
        if c.get('best') == 3: best.append({'d': d.split('/')[0], 'el': el.get(c['id']), **{k: c.get(k) for k in ('id', 'name', 'who', 'url', 'why', 'use', 'avoid', 'try', 'values', 'seen')}})
with open(os.path.join(H, 'data.js'), 'w', encoding='utf-8') as f:
    f.write('/* build.py가 만든 파일. 손으로 고치지 않는다 */\nwindow.DATA=' + json.dumps({'motions': motions, 'faces': faces, 'chars': chars, 'best': best}, ensure_ascii=False, separators=(',', ':')) + ';\n')
print(len(motions), len(faces), len(chars), len(best), os.path.getsize(os.path.join(H, 'data.js')))
