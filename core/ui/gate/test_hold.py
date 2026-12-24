#!/usr/bin/env python3
"""자물쇠의 시험. python3 core/ui/gate/test_hold.py"""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hold as h

T = tempfile.mkdtemp()
site, led = os.path.join(T, 'site'), os.path.join(T, 'led')
get = lambda f: open(os.path.join(site, f), encoding='utf-8').read()


def put(f, s):
    os.makedirs(os.path.dirname(os.path.join(site, f)), exist_ok=True)
    open(os.path.join(site, f), 'w', encoding='utf-8').write(s)


def ok(app):
    h.save(os.path.join(led, 'pass', f'{app}-{h.code_hash(site, app)}.json'), {})


def base():
    shutil.rmtree(T, ignore_errors=True)
    for a in ('pb', 'ta', 'fund', 'regime', 'brief'):
        put(f'{a}/index.html', a + '1'); put(f'{a}/app.js', a + '1'); put(f'{a}/data.json', '1')
    put('ta/chart.js', 'c1'); put('home.js', 'h1'); put('core/ui/textfit.js', 't1')
    for a in h.UNITS:
        ok(a); h.keep_good(led, site, a, '시험', 'x')


base(); assert h.apply(site, led) == set(), '바뀐 것이 없으면 붙잡지 않는다'
base(); put('fund/app.js', '깨짐'); put('fund/data.json', '새 자료'); put('pb/app.js', '새 판'); ok('pb')
assert h.apply(site, led) == {'fund'} and get('fund/app.js') == 'fund1' and get('fund/data.json') == '새 자료' and get('pb/app.js') == '새 판', '깨진 앱의 코드만 되돌리고 자료와 다른 앱은 나간다'
base(); put('ta/chart.js', 'c2'); put('ta/app.js', 'ta2'); ok('ta')
assert h.apply(site, led) == {'ta', 'brief'} and get('ta/chart.js') == 'c1' and get('ta/app.js') == 'ta1', '빌려 쓰는 앱이 깨지면 부품과 그 주인도 함께 되돌린다'
base(); put('ta/chart.js', 'c2'); ok('ta'); ok('brief'); assert h.apply(site, led) == set() and get('ta/chart.js') == 'c2', '모두 통과하면 나간다'
base(); put('fund/new.js', '새 파일'); put('fund/index.html', '새'); assert h.apply(site, led) == {'fund'} and get('fund/index.html') == 'fund1'
base(); put('fund/app.js', 'https://hangseokemail-spec.github.io/x'); ok('fund'); put('fund/app.js', 'https://seoks.app/x'); assert h.apply(site, led) == set(), '배포기가 바꾼 주소는 같은 코드로 본다'
base(); shutil.rmtree(led); assert h.apply(site, led) == set(), '장부가 없으면 배포를 멈추지 않는다'
shutil.rmtree(T); print('자물쇠 시험 7가지 통과')
