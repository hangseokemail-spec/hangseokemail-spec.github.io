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


lend = [a for a in h.UNITS if 'ta/chart.js' in h.UNITS[a]['uses']]   # 타점의 차트를 빌려 쓰는 앱(석스 콜, 브리프)
base(); assert h.apply(site, led) == set(), '바뀐 것이 없으면 붙잡지 않는다'
base(); put('fund/app.js', '깨짐'); put('fund/data.json', '새 자료'); put('pb/app.js', '새 판'); ok('pb')
assert h.apply(site, led) == {'fund'} and get('fund/app.js') == 'fund1' and get('fund/data.json') == '새 자료' and get('pb/app.js') == '새 판', '깨진 앱의 코드만 되돌리고 자료와 다른 앱은 나간다'
base(); put('ta/chart.js', 'c2'); put('ta/app.js', 'ta2'); ok('ta')
assert h.apply(site, led) == {'ta', *lend} and get('ta/chart.js') == 'c1' and get('ta/app.js') == 'ta1', '빌려 쓰는 앱이 깨지면 부품과 그 주인도 함께 되돌린다'
base(); put('ta/chart.js', 'c2'); [ok(a) for a in ('ta', *lend)]; assert h.apply(site, led) == set() and get('ta/chart.js') == 'c2', '모두 통과하면 나간다'
base(); put('fund/new.js', '새 파일'); put('fund/index.html', '새'); assert h.apply(site, led) == {'fund'} and get('fund/index.html') == 'fund1'
base(); put('fund/app.js', 'https://hangseokemail-spec.github.io/x'); ok('fund'); put('fund/app.js', 'https://seoks.app/x'); assert h.apply(site, led) == set(), '배포기가 바꾼 주소는 같은 코드로 본다'
base(); shutil.rmtree(led); assert h.apply(site, led) == set(), '장부가 없으면 배포를 멈추지 않는다'
base(); open(os.path.join(T, 'OFF'), 'w').close(); put('fund/app.js', '깨짐'); here, h.HERE = h.HERE, T; assert h.apply(site, led) == set() and get('fund/app.js') == '깨짐', 'OFF 파일이 있으면 막지 않는다'; h.HERE = here
g = lambda t: dict(lv='막음', k='글자끼리 겹침', a=t, b='', n=1, known=True, sizes={}, ex=[{}])
base(); f = os.path.join(led, 'last', 'pb.json'); h.save(f, dict(list=[g('a')])); assert h.news(led, ['pb']) == {}, '처음 살핀 날은 바탕만 적는다'
h.save(f, dict(list=[g('a'), g('b'), dict(g('c'), k='숫자 가운데서 줄이 갈라짐')])); assert [x['a'] for x in h.news(led, ['pb'])['pb']] == ['b'] and h.news(led, ['pb']) == {}, '새로 겹친 곳만 한 번 알린다'
base(); put('home.js', 'h2'); [ok(a) for a in h.UNITS]; hub, h.HUB = h.HUB, site; h.settle(led, 'y'); h.HUB = hub; put('brief/app.js', '새 판')
assert h.apply(site, led) == {'brief'} and get('home.js') == 'h2', '통과한 판을 제때 적으면 한 앱의 새 코드가 다른 앱을 옛 화면으로 끌고 가지 않는다'
base(); hub, h.HUB = h.HUB, site; put('brief/app.js', '먼저'); assert h.early(led, 'brief', 'z') and h.apply(site, led) == set() and get('brief/app.js') == '먼저' and not h.passed(led, site, 'brief'), '바뀐 탭만 통과한 판은 통과 표 없이 먼저 나간다'
h.settle(led, 'z'); assert h.load(os.path.join(led, 'good.json'), {})['brief']['by'] == '먼저', '다른 앱을 적을 때 먼저 나간 판을 다 통과한 판으로 바꾸지 않는다'
put('brief/app.js', '더 새 판'); h.early(led, 'brief', 'z'); assert open(os.path.join(led, 'prev/brief/brief/app.js')).read() == 'brief1', '먼저 나간 판이 이어져도 앞의 다 통과한 판을 지킨다'
h.close_early(led, 'brief', False); assert h.apply(site, led) == {'brief'} and get('brief/app.js') == 'brief1' and not os.path.exists(os.path.join(led, 'prev/brief.json')), '나머지에서 막히면 앞 화면으로 되돌린다'
h.HUB = hub
shutil.rmtree(T); print('자물쇠 시험 14가지 통과')
