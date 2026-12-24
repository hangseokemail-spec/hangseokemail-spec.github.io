#!/usr/bin/env python3
"""막대 표지를 석코노미 새 화면에 붙인다.  python3 attach.py <app.js와 app.css가 있는 폴더> [--check]

붙일 자리를 모두 찾았을 때만 쓴다. 하나라도 못 찾으면 어느 자리인지 알리고 아무것도 바꾸지 않는다. 이미 붙어 있으면 그대로 둔다."""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
read = lambda p: open(p, encoding='utf-8').read()

# (이름, 찾을 글, 바꿀 글). 찾을 글은 app.js에 한 번만 나와야 한다
EDITS = [
    ('표지 함수', 'const estep = e =>', None),
    ('화면 목록 PG', 'const PG = { must,', 'const PG = { cover, must,'),
    ('탭 이름 T3 앞', "T3 = () => ['must',", "T3 = () => (N3().cover ? [['cover', '표지']] : []).concat(['must',"),
    ('탭 이름 T3 뒤', '.map(k => [k, N3()[k].tab]).concat(', '.map(k => [k, N3()[k].tab])).concat('),
    ('route 주소', "R.t = a === 'fore' || PG[a] ||", "R.t = a === 'fore' || (PG[a] && (a !== 'cover' || N3().cover)) ||"),
    ('route 첫 화면', "? a : 'must'; R.s", "? a : N3().cover ? 'cover' : 'must'; R.s"),
    ('지난 호에서 돌아올 때', "v === now.date ? go('must')", "v === now.date ? go(N3().cover ? 'cover' : 'must')"),
]


def main():
    args = [a for a in sys.argv[1:] if a != '--check']
    if len(args) != 1:
        sys.exit(__doc__)
    js_path, css_path = (os.path.join(args[0], n) for n in ('app.js', 'app.css'))
    js, css, add = read(js_path), read(css_path), read(os.path.join(HERE, 'cover.css'))
    if 'function cover()' in js and '.cvr{' in css:
        return print('이미 붙어 있음')
    miss = [f'{n}: {a!r} {js.count(a)}번' for n, a, _ in EDITS if js.count(a) != 1]
    if miss:
        sys.exit('붙일 자리가 맞지 않아 바꾸지 않음\n' + '\n'.join(miss))
    for _, a, b in EDITS:
        js = js.replace(a, b if b is not None else read(os.path.join(HERE, 'cover.js')) + a)
    if '--check' in sys.argv:
        return print('붙일 자리 모두 찾음')
    open(js_path, 'w', encoding='utf-8').write(js)
    open(css_path, 'w', encoding='utf-8').write(css.rstrip('\n') + '\n' + add)
    print('붙임. index.html의 app.css?v=, app.js?v= 값도 바꿀 것')


main()
