#!/usr/bin/env python3
"""새 홈 화면 아이콘을 게임 화면 폴더에 넣는다(2026-12-25). 두 번 돌려도 같다.
  python3 icons.py <게임> <화면 폴더>
게임: ururung plane hunter art beat kkook omok mongle blockpang paldo
그림 세 장을 새 이름으로 넣고 index.html과 매니페스트의 연결 줄만 바꾼다. 찾는 줄이 하나가 아니면 아무것도 쓰지 않고 멈춘다."""
import json, pathlib, sys
SRC = pathlib.Path(__file__).resolve().parent / '홈-화면'
V = '-1225'
# 그림 폴더, 새 이름 앞머리, 매니페스트, {파일: [(옛 글, 새 글)]}   {180} {192} {512} 는 새 그림의 주소
G = {
 'ururung': ('icons', 'icon-', 'manifest.json', [('href="icons/icon-180.png"', 'href="{180}"')]),
 'plane': ('art', 'icon', 'app.webmanifest', [('href="art/icon180.png"', 'href="{180}"'), ('href="art/icon192.png"', 'href="{192}"')]),
 'kkook': ('img', 'icon', 'manifest.json', [('href="img/icon180.png"', 'href="{180}"'), ('href="img/icon192.png"', 'href="{192}"')]),
 'omok': ('icons', 'icon-', 'manifest.webmanifest', [('rel="icon" href="icons/icon-192.png"', 'rel="icon" href="{192}"'), ('rel="apple-touch-icon" href="icons/icon-192.png"', 'rel="apple-touch-icon" href="{180}"')]),
 'mongle': ('assets/ui', 'app-', 'manifest.webmanifest', [('rel="apple-touch-icon" href="/assets/ui/app-192.png"', 'rel="apple-touch-icon" href="/{180}"')]),
 'paldo': ('assets', 'icon-', 'manifest.webmanifest', [('href="assets/icon-180.png"', 'href="{180}"')]),
 'art': ('.', 'icon-', 'manifest.webmanifest', [('<link rel="icon" href="icon.svg" type="image/svg+xml">', '<link rel="icon" href="{192}" type="image/png">\n<link rel="apple-touch-icon" href="{180}">')]),
 'beat': ('img/v2', 'icon', None, [('href="img/v2/icon64.png"', 'href="{192}"'), ('href="img/v2/icon192.png"', 'href="{180}"')]),
 'blockpang': ('assets', 'icon-', None, [('href="assets/icon-64.png"', 'href="{192}"'), ('href="assets/icon-180.png"', 'href="{180}"')]),
 'hunter': ('assets', 'icon-', 'manifest.json', [('<title>헌터 필드</title>', '<title>헌터 필드</title>\n<link rel="manifest" href="manifest.json">\n<link rel="icon" href="{192}">\n<link rel="apple-touch-icon" href="{180}">')]),
}

def main(game, root):
    root = pathlib.Path(root); d, pre, man, subs = G[game]
    url = {s: (f'{d}/' if d != '.' else '') + f'{pre}{s}{V}.png' for s in ('180', '192', '512')}
    out = {}
    if game == 'omok':  # 오프라인 목록도 함께. 판 번호는 저장소에서 따로 올린다
        s = (root / 'sw.js').read_text('utf-8')
        if url['192'] not in s:
            if s.count("'icons/icon-192.png'") != 1: sys.exit('멈춤: sw.js 줄이 다르다')
            out['sw.js'] = s.replace("'icons/icon-192.png'", f"'{url['192']}'")
    h = (root / 'index.html').read_text('utf-8')
    if url['180'] not in h:
        for a, b in subs:
            if h.count(a) != 1: sys.exit(f'멈춤: index.html에서 {a} 가 {h.count(a)}번 나온다')
            for s, u in url.items(): b = b.replace('{' + s + '}', u)
            h = h.replace(a, b)
        out['index.html'] = h
    if man:
        p = root / man; slash = '/' if game == 'mongle' else ''
        icons = [{'src': slash + url[s], 'sizes': f'{s}x{s}', 'type': 'image/png'} for s in ('192', '512')]
        if game == 'hunter' and not p.exists():
            j = {'name': '헌터 필드', 'short_name': '헌터 필드', 'lang': 'ko', 'start_url': './', 'scope': './', 'display': 'standalone', 'background_color': '#16122b', 'theme_color': '#16122b'}
        else: j = json.loads(p.read_text('utf-8'))
        if j.get('icons') != icons:
            if game == 'omok': icons = [dict(i, purpose='any') for i in icons]
            if j.get('icons') != icons:
                j['icons'] = icons; out[man] = json.dumps(j, ensure_ascii=False, indent=2) + '\n'
    for s, u in url.items():
        b = (SRC / f'{game}-{s}.png').read_bytes(); p = root / u
        if not p.exists() or p.read_bytes() != b: p.write_bytes(b); print('그림', u)
    for f, t in out.items(): (root / f).write_text(t, 'utf-8', newline=''); print('고침', f)
    print(game, '끝' if out else '이미 새 아이콘')

if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in G: sys.exit(__doc__)
    main(*sys.argv[1:])
