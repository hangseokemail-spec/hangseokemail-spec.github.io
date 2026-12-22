#!/usr/bin/env python3
"""화면 파일을 고친 뒤 돌린다: index.html의 app.css·*.js 주소에 내용 지문을 붙인다.
지문이 없으면 브라우저가 기억한 예전 파일과 새 화면이 섞여 열리지 않는다(2026-12-22에 겪음).
  python3 ta/stamp.py          고치기
  python3 ta/stamp.py --check  맞는지만 보기(틀리면 1)"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def mark(m):
    with open(os.path.join(HERE, m[2]), 'rb') as f:
        return f'{m[1]}{m[2]}?v={hashlib.sha256(f.read()).hexdigest()[:8]}"'


# 차트 앱도 chart.js를 가져다 쓴다(지표 화살표)
bad = False
for f, pat in (('index.html', r'((?:src|href)=")(app\.css|\w+\.js)(?:\?v=\w+)?"'), ('../chart/index.html', r'(src="\.\./ta/)(chart\.js)(?:\?v=\w+)?"'), ('../chart/view.html', r'(src="\.\./ta/)(chart\.js)(?:\?v=\w+)?"')):
    p = os.path.join(HERE, f)
    with open(p, encoding='utf-8') as x:
        old = x.read()
    new = re.sub(pat, mark, old)
    if '--check' in sys.argv:
        bad |= old != new
    elif old != new:
        with open(p, 'w', encoding='utf-8') as x:
            x.write(new)
sys.exit(bad)
