#!/usr/bin/env python3
"""화면 파일을 고친 뒤 돌린다: index.html의 app.css·*.js 주소에 내용 지문을 붙인다.
지문이 없으면 브라우저가 기억한 예전 파일과 새 화면이 섞여 열리지 않는다(2026-12-22에 겪음).
  python3 whatif/stamp.py          고치기
  python3 whatif/stamp.py --check  맞는지만 보기(틀리면 1)"""
import hashlib
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def mark(m):
    with open(os.path.join(HERE, m[2]), 'rb') as f:
        return f'{m[1]}{m[2]}?v={hashlib.sha256(f.read()).hexdigest()[:8]}"'


p = os.path.join(HERE, 'index.html')
with open(p, encoding='utf-8') as f:
    old = f.read()
new = re.sub(r'((?:src|href)=")(app\.css|calc\.js|app\.js)(?:\?v=\w+)?"', mark, old)
if '--check' in sys.argv:
    sys.exit(old != new)
with open(p, 'w', encoding='utf-8') as f:
    f.write(new)
