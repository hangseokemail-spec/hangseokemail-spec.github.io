#!/usr/bin/env python3
"""Seoks Daily 시안 폴더를 만든다: 화면 코드와 판 하나를 묶어 잠금 없이 보게 한다(비공개, 허브에 올리지 않는다).
  python3 core/daily/preview.py <판.json> <폴더>   ->  node core/ui/gate/gate.js any --dir <폴더>"""
import json
import os
import shutil
import sys

HUB = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src, out = sys.argv[1:3]
if os.path.abspath(out).startswith(HUB + os.sep):
    sys.exit('판의 글은 공개 저장소 안에 둘 수 없다. 허브 바깥 폴더를 고른다')
for f in ('home.js', 'core/ui/tokens.css', 'core/ui/door.js', 'core/ui/evenfit.js', 'core/ui/textfit.js', 'daily/daily.css', 'daily/app.js', 'daily/flow.css', 'daily/flow.js'):
    to = os.path.join(out, os.path.basename(f) if f.startswith('daily/') else f)
    os.makedirs(os.path.dirname(to), exist_ok=True)
    shutil.copy(os.path.join(HUB, f), to)
with open(src, encoding='utf-8') as f:
    ed = json.load(f)
# 지표는 숫자만 내지 않는다(12/31 석스님 "그 의미가 잘 전달되게"). 뜻이 빈 카드나 맞물림이 빠진 정리는 여기서 막는다
ind = ed.get('ind')
if ind:
    bad = [c['n'] for c in ind['cards'] if not c.get('now') or not c.get('side') or len(c.get('why') or '') < 40]
    if not isinstance(ind.get('sum'), list) or [o.get('k') for o in ind['sum']] != ['지금', '이어 보면', '그래서']:
        bad.append('정리 글(지금, 이어 보면, 그래서)')
    if len(ind['cards']) != 5 or not all(c.get('pick') for c in ind['cards']):
        bad.append('오늘의 다섯(core/daily/indic.py가 고른 카드와 뽑힌 까닭)')
    if bad:
        sys.exit('지표의 뜻이 빠졌다: ' + ', '.join(bad))
    for c in ind['cards']:
        c.pop('stat', None)
d = json.dumps(ed, ensure_ascii=False).replace('</', '<\\/')
with open(os.path.join(HUB, 'daily/index.html'), encoding='utf-8') as f:
    h = f.read()
with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as f:
    f.write(h.replace('<script src="/core/ui/door.js', f'<script>window.DAILY={d}</script>\n<script src="/core/ui/door.js', 1))
print(out)
