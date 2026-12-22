#!/usr/bin/env python3
"""app.css, app.js, diary.js를 고친 뒤 돌린다. 주소에 내용 지문을 붙여 옛 파일과 새 화면이 섞이지 않게 한다. --check는 맞는지만 본다(틀리면 1)."""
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
new = re.sub(r'((?:src|href)=")(app\.css|app\.js|diary\.js)(?:\?v=\w+)?"', mark, old)
if '--check' in sys.argv:
    sys.exit(old != new)
with open(p, 'w', encoding='utf-8') as f:
    f.write(new)
