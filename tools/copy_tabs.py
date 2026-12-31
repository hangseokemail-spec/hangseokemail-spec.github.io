#!/usr/bin/env python3
"""맨 위 index.html을 탭 전용 주소 다섯 곳(/market/ /play/ /people/ /bio/ /library/)에 그대로 옮긴다.

    python3 tools/copy_tabs.py            # index.html이나 hub.js를 고친 뒤 한 번
    python3 tools/copy_tabs.py --check    # 다섯 곳이 맨 위와 같은지만 본다(다르면 1로 끝남)

다른 것은 두 줄뿐이다: <html data-scope="탭 id">와 <base href="/">. hub.js 내용이 바뀌었으면 꼬리표(?v=)도 새로 붙인다.
"""
import hashlib, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABS = ['market', 'play', 'people', 'bio', 'library']


def main(check):
    top = ROOT / 'index.html'
    tag = hashlib.sha1((ROOT / 'hub.js').read_bytes()).hexdigest()[:8]
    html = re.sub(r'hub\.js\?v=\w+', f'hub.js?v={tag}', top.read_text(encoding='utf-8'))
    pages = {top: html}
    for t in TABS:
        s = html.replace('<html lang="ko">', f'<html lang="ko" data-scope="{t}">', 1)
        pages[ROOT / t / 'index.html'] = s.replace('<meta charset="utf-8">\n', '<meta charset="utf-8">\n<base href="/">\n', 1)
    old = [p for p, s in pages.items() if p.read_text(encoding='utf-8') != s]
    if not check:
        for p in old:
            p.write_text(pages[p], encoding='utf-8')
    print(('다름: ' if check else '고침: ') + (', '.join(str(p.relative_to(ROOT)) for p in old) or '없음') + f' (hub.js?v={tag})')
    return 1 if check and old else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv))
