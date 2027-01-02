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
if '--past' in sys.argv:   # 이미 공개한 호의 파일이나 폴더. 지난 호 단추를 시안에서도 눌러 보게
    import glob
    w = sys.argv[sys.argv.index('--past') + 1]
    L = []
    for q in sorted(glob.glob(os.path.join(w, '*.json')) if os.path.isdir(w) else [w], reverse=True):
        with open(q, encoding='utf-8') as f:
            L.append(json.load(f))
    d += ';window.DAILY_PAST=' + json.dumps([x for x in L if x['date'] < ed['date']], ensure_ascii=False).replace('</', '<\\/')
with open(os.path.join(HUB, 'daily/index.html'), encoding='utf-8') as f:
    h = f.read()
with open(os.path.join(out, 'index.html'), 'w', encoding='utf-8') as f:
    f.write(h.replace('<script src="/core/ui/door.js', f'<script>window.DAILY={d}</script>\n<script src="/core/ui/door.js', 1))
print(out)
if '--one' in sys.argv:   # 석스님께만 보내는 한 장짜리(아티팩트). 서버가 새 호를 먼저 보이지 못하는 날의 대비. 누르는 답 칸은 없다
    import re
    from urllib.parse import urlsplit
    p = os.path.join(out, 'index.html')
    with open(p, encoding='utf-8') as f:
        h = f.read()

    def own(m, tag):
        u = m[1]
        if u.startswith('http'):
            return m[0]
        if 'home.js' in u:   # 가판대로 가는 단추는 앱 밖에서 쓸모가 없다
            return ''
        with open(os.path.join(out, urlsplit(u).path.lstrip('/')), encoding='utf-8') as f:
            t = f.read()
        return f'<style>{t}</style>' if tag == 'css' else '<script' + re.sub(r'\s(src="[^"]*"|defer)', '', m[2]) + '>' + t.replace('</script', '<\\/script') + '</script>'
    h = re.sub(r'<link rel="stylesheet" href="([^"]+)">', lambda m: own(m, 'css'), h)
    h = re.sub(r'<script(?= [^>]*src="([^"]+)")([^>]*)></script>', lambda m: own(m, 'js'), h)
    h = h.replace('<script>window.DAILY=', '<script>window.DAILY_READ=1;window.DAILY=', 1)
    h = h.replace('class="in" href="${path}"', 'class="in" target="_blank" rel="noopener" href="https://seoks.app${path}"')   # 우리 앱으로 가는 길은 온전한 주소로
    h = re.sub(r'<title>[^<]*</title>', f'<title>Seoks Daily &amp; Weekly {ed["date"]}</title>\n<meta name="claude:search" content="{"장이 쉰 날의 미국 주식 읽을거리. 깊은 글 두세 편." if ed.get("week") else "하루치 미국 주식 읽을거리. 심층 기사, 경제 지표, 유동성과 심리, 리서치 분석 네 탭이 있는 일간지 화면."}">', h, count=1)
    one = os.path.join(out, 'one', 'index.html')
    os.makedirs(os.path.dirname(one), exist_ok=True)
    with open(one, 'w', encoding='utf-8') as f:
        f.write(h)
    print(one)
