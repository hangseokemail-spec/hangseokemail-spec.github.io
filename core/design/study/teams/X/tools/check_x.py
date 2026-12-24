#!/usr/bin/env python3
"""만화 카드 거르기: check_x.py [자리]   문제 0이어야 올린다."""
import glob, json, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SIT = set('glance decide explore read report teach persuade stage play'.split())
CON = set('one compare trend rank part process relation place range list text image'.split())
NEED = 'id name date art made site url saw why use avoid seen field first again sit con liked values to kids measured by'.split()
VAL = '칸 시선 박자 글자 색 옮겨쓰기'.split()
GAME = '첫눈 짜임 색 글자 누를곳 층'.split()
seat = sys.argv[1] if len(sys.argv) > 1 else ''
n = bad = 0
for d in sorted(glob.glob(os.path.join(H, 'elements', f'x-{seat}{"-" if seat else ""}*'))):
    n += 1; k = os.path.basename(d); e = []
    try:
        c = json.load(open(os.path.join(d, 'card.json'), encoding='utf-8'))
    except (OSError, ValueError) as x:
        print(k, '카드를 못 읽음', x); bad += 1; continue
    e += ['빈칸 ' + x for x in NEED if x not in c]
    if c.get('id') != k: e.append('id가 폴더와 다름')
    game = k.startswith('x-game-'); art = '게임화면' if game else '만화'
    if c.get('art') != art: e.append('art는 ' + art)
    if c.get('field') not in ('app', 'ppt', 'game', 'mag', 'all'): e.append('field')
    e += ['sit ' + str(x) for x in c.get('sit') or [] if x not in SIT] + ['con ' + str(x) for x in c.get('con') or [] if x not in CON]
    e += ['values에 없음 ' + x for x in (GAME if game else VAL) if not str((c.get('values') or {}).get(x, '')).strip()]
    if not isinstance(c.get('made'), dict) or not {'at', 'how'} <= set(c['made']): e.append('made')
    if not isinstance(c.get('liked'), dict) or [x for x in ('how', 'url', 'says') if not c['liked'].get(x)]: e.append('liked에 how, url, says')
    if not str(c.get('url', '')).startswith('http'): e.append('url')
    fs = [f for f in glob.glob(d + '/**', recursive=True) if os.path.isfile(f)]
    for f in ('demo.html', 'demo.jpg'):
        if not os.path.exists(os.path.join(d, f)): e.append(f + ' 없음')
    if sum(map(os.path.getsize, fs)) > 2e6: e.append('2MB 넘음')
    for f in fs:
        if f.endswith('.html') and re.search(r'(src|href)=["\']https?://|url\(["\']?https?://|@import', open(f, encoding='utf-8').read()): e.append('바깥 파일')
    if e: bad += 1; print(k + ': ' + '; '.join(e))
print(f'카드 {n}장, 문제 {bad}'); sys.exit(bool(bad))
