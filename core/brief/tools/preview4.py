#!/usr/bin/env python3
"""순위판과 공부거리의 미리보기. 원고 폴더의 front.json으로 한 파일짜리 미리보기.html을 만든다(디자인팀이 07:35에 받아 고쳐 보는 용).

    python3 core/brief/tools/preview4.py <폴더> [판 날짜]     # 폴더 안 front.json → 미리보기.html
    python3 core/brief/tools/preview4.py same <앞.json> <뒤.json>   # 문장을 다듬은 앞뒤로 숫자가 그대로인지. 다르면 1로 끝난다
    python3 core/brief/tools/preview4.py selftest
화면은 brief/index.html의 스타일과 front4.js를 그대로 넣어 실제 주소와 같은 코드로 그린다.
"""
import collections
import json
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
rd = lambda *p: open(os.path.join(ROOT, *p), encoding='utf-8').read()  # noqa: E731


def page(front, ed):
    x = rd('brief', 'index.html')
    ext = ''.join(re.findall(r'<link rel="stylesheet" href="https://[^>]+>', x))
    css = '\n'.join(rd(*(u.lstrip('/').split('/') if u.startswith('/') else ['brief', *u.split('/')])) for u in re.findall(r'<link rel="stylesheet" href="((?!https)[^"?]+)', x))
    doc = json.dumps({'layout': 4, 'edition': ed, 'front': front}, ensure_ascii=False).replace('</', '<\\/')
    js = lambda *p: rd(*p).replace('</script', '<\\/script')  # noqa: E731  주석 속 </script>에서 끊기지 않게
    fit, even = js('core', 'ui', 'textfit.js'), js('core', 'ui', 'evenfit.js')
    return f'''<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>석스 브리프 미리보기 {ed}</title>{ext}<style>{css}
:root{{--hd:52px}}</style></head>
<body class="l3"><header class="top"><div class="bar"><span class="brand bf-mast">Seoks <i>Brief</i></span></div></header><main><section class="view on" id="v-front"></section></main>
<script>const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c])),dayOf=s=>String(s??'').slice(0,10),edDate=e=>e.edition;</script>
<script>{even}</script><script>{js('brief', 'front4.js')}</script><script data-engine="even" data-phone="left" data-words data-all data-nowrap="all">{fit}</script>
<script>const E={doc},go=()=>{{const p=location.hash.slice(1).split('/');BRIEF_SHEET4.show(document.getElementById('v-front'),E,{{art:p[2]}})}};addEventListener('hashchange',go);go()</script></body></html>'''


def texts(front):
    """사람이 읽는 글 칸마다의 글. 열쇠는 자리"""
    out = {}
    for i, h in enumerate(front.get('hot') or []):
        out[f'hot[{h.get("rank", i + 1)}]'] = ' '.join([h.get('title') or '', h.get('what') or '', h.get('why') or '', h.get('watch') or '', *(h.get('text') or []), json.dumps([h.get(k) for k in ('big', 'fig', 'us', 'keys', 'guess')], ensure_ascii=False)])
    for k in ('editorial', 'study'):
        if front.get(k):
            out[k] = json.dumps(front[k], ensure_ascii=False)
    return out


num = lambda t: collections.Counter(x.replace(',', '') for x in re.findall(r'\d[\d,]*(?:\.\d+)?', t))  # noqa: E731


def same(a, b):
    """글 칸마다 숫자의 종류가 같은가. 같은 숫자를 되풀이한 횟수는 보지 않는다"""
    A, B, out = texts(a), texts(b), []
    for k in sorted(set(A) | set(B)):
        x, y = set(num(A.get(k, ''))), set(num(B.get(k, '')))
        if y - x:
            out.append(f'{k} 새로 생긴 숫자: {", ".join(sorted(y - x))}')
        if x - y:
            out.append(f'{k} 없어진 숫자: {", ".join(sorted(x - y))}')
    return out


def main():
    c = sys.argv[1:]
    J = lambda f: (lambda d: d.get('front', d))(json.load(open(f, encoding='utf-8')))  # noqa: E731
    if c[:1] == ['same'] and len(c) == 3:
        r = same(J(c[1]), J(c[2]))
        print('\n'.join(r) or '숫자 그대로')
        return 1 if r else 0
    if c[:1] == ['selftest']:
        f = {'hot': [{'rank': 1, 'title': '1,000대', 'text': ['2.5배']}]}
        assert same(f, {'hot': [{'rank': 1, 'title': '1000대', 'text': ['모두 2.5배, 2.5배다']}]}) == []
        assert len(same(f, {'hot': [{'rank': 1, 'title': '1,000대', 'text': ['2.6배']}]})) == 2
        h = page(f, '2026-12-29')
        assert 'BRIEF_SHEET4' in h and h.count('</script>') == 5
        print('preview4 시험 통과')
        return 0
    if c and os.path.isdir(c[0]):
        ed = c[1] if len(c) > 1 else os.path.basename(os.path.normpath(c[0]))[:10]
        o = os.path.join(c[0], '미리보기.html')
        open(o, 'w', encoding='utf-8').write(page(J(os.path.join(c[0], 'front.json')), ed))
        print(o)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main())
