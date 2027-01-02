"""뼈대가 코드를 따라가는지 일부러 바꿔 본다. python3 core/map/test_auto.py (지어낸 글로만 본다)"""
import datetime as dt, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import auto as A
import build as B
import daily as D

ans = lambda **k: dict(dict(edits=[], adds=[], flag=[], unsure=[]), **k)   # noqa: E731
Q = lambda f, q: dict(file=f, quote=q)   # noqa: E731
T0 = dt.datetime(2026, 12, 31, 10, 0, tzinfo=B.KST)
D.style = lambda s: False
B.Src.last = lambda *a: None   # 바뀐 때를 깃허브에 묻지 않는다


class World:
    """앱 가(재료 px를 받음), 나. 가는 작업 a-day가 run/a.py를, 그 코드가 옆의 calc.py를 부른다"""
    def __init__(self):
        d = tempfile.mkdtemp()
        self.hub, self.L = d + '/hub', d + '/led'
        self.put('core/a/run.py', 'import calc\nrows = prices.get_daily(tickers, allow_fetch=False)\n')
        self.put('core/a/calc.py', 'LIMIT = 5  # 기준선은 연 5%로 둔다\n')
        self.put('core/a/show.js', "fetch('data/a.json')\n")
        self.put('core/data/px.py', 'def get_daily(tickers): pass\n')
        self.jobs = [dict(name='a-day', repo='hangseokemail-spec.github.io', cmd=['python3 core/a/run.py']), dict(name='px', repo='hangseokemail-spec.github.io', cmd='python3 core/data/px.py')]
        self.cards = [dict(id='a', name='가', tab='market', url='/a/', shelf='read'), dict(id='b', name='나', tab='market', url='/b/', shelf='tool')]
        N = lambda i, name, kind, code, run, **k: dict(id=i, name=name, kind=kind, q='물음', one='설명 한 줄', calc=[['셈', ['코드가 매일 계산']]], code=code, run=[[run, '일']] if run else [], **k)   # noqa: E731
        self.map = dict(nodes=[N('s_px', '주가', 'mat', ['core/data/px.py'], 'px'), N('a', '가', 'app', ['core/a/show.js'], 'a-day', out='core/a/out', no=1), N('b', '나', 'app', [], None, out='core/b/result', no=2)],
                        edges=[dict(f='s_px', t='a', r='답', w='종가', ck=[dict(p='core/a/run.py', has=r'get_daily\(tickers, allow_fetch=False\)')])], nojob={},
                        frame=dict(on=True, apps=[dict(id='a', name='가', q='', step=1), dict(id='b', name='나', q='', step=4)], mats=['s_px'], next=[['a', 'b']]))
        self.save(); self.asked, self.now = [], T0

    def put(self, p, t, root=None):
        p = os.path.join(root or self.hub, p); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(t)

    def save(self):
        B.save(self.hub + '/core/runner/jobs.json', dict(jobs=self.jobs)); B.save(self.hub + '/projects.json', dict(projects=self.cards)); B.save(self.L + '/finance-map/map.json', self.map)

    def build(self):
        """만들기의 연결, 코드 지문, 새 앱 셈만 돌린다(다른 자료는 이 세상에 없다)"""
        F = {k: getattr(B, k) for k in ('answers', 'live', 'plan', 'feed')}
        B.answers, B.live, B.plan, B.feed = lambda *a: {}, lambda *a: dict(evo=[], mem={}), lambda *a: dict(apps={}), lambda *a: []
        try:
            m, st, todo = B.build(self.hub, self.L, {}, self.now)
        finally:
            for k, f in F.items():
                setattr(B, k, f)
        B.save(self.L + '/finance-map/state.json', st); B.save(self.L + '/finance-map/due.json', m['due'])
        return m, todo

    def run(self, *answers, **k):
        left = list(answers)

        def ask(rid, text, minutes):
            self.asked.append(text)
            return left.pop(0)
        rows = D.run(self.hub, self.L, {}, ask=ask, now=self.now, **k)
        assert not left, '묻지 않은 답이 남음'
        self.map = B.load(self.L + '/finance-map/map.json')
        return rows

    def settle(self):
        """첫 지문을 뜬다"""
        m, todo = self.build(); assert todo == [], todo
        self.now += dt.timedelta(hours=1)


def test_grown():
    """손으로 적지 않은 코드도 작업과 불러 쓰기를 따라 찾는다"""
    w = World(); src = B.Src(dict(hub=w.hub, ledger=w.L))
    assert A.grown(w.map, w.jobs, src) == dict(s_px=[], a=['core/a/run.py', 'core/a/calc.py'], b=[])
    j = dict(name='x', repo='seoks-ledger', cmd=['python3 "$RUNNER_HUB/core/a/run.py"', 'python3 future/f.py --to "$RUNNER_TMP/t/x.json"', 'python3 core/none.py'])
    w.put('future/f.py', 'x = 1', w.L)
    assert A.scripts(j, src) == ['core/a/run.py', 'ledger:future/f.py']


def test_changed_code_off_the_list():
    w = World(); w.settle()
    w.put('core/a/calc.py', 'LIMIT = 9  # 기준선은 연 9%로 올림\n')
    m, todo = w.build()
    assert [t['id'] for t in todo] == ['a'] and todo[0]['files'] == ['core/a/calc.py'] and not D.idle(w.L, w.now)
    w.run(ans(edits=[dict(path='calc.0.1.0', old='코드가 매일 계산', new='기준선은 연 9%', file='core/a/calc.py', quote='기준선은 연 9%로 올림')]))
    assert w.build()[1] == [] and w.map['nodes'][1]['calc'][0][1] == ['기준선은 연 9%'] and D.idle(w.L, w.now)


def test_reworded_link():
    """12/31 아침의 일. 여전히 종가를 받는데 부르는 글만 달라졌다"""
    w = World(); w.settle()
    w.put('core/a/run.py', 'import calc\nb = prices.get_daily([t],\n    allow_fetch=False).get(t)\n')
    m, todo = w.build()
    assert any(t['why'] == '연결이 원본과 다름' for t in todo)
    row = w.run(ans(links=[dict({'from': 's_px'}, do='fix', r='답', w='종가를 한 종목씩', quotes=[Q('core/a/run.py', 'b = prices.get_daily([t], allow_fetch=False)')])]))[0]
    assert '코드에서 사라짐' in w.asked[-1] and row['bad'] == [] and w.map['edges'][0]['w'] == '종가를 한 종목씩'
    assert w.build()[1] == []   # 줄이 나뉘어 있어도 같은 글로 맞는다


def test_gone_link():
    w = World(); w.settle()
    w.put('core/a/run.py', 'import calc\nrows = read_own_file("a.csv")\n'); w.build()
    w.run(ans(links=[dict({'from': 's_px'}, do='gone', quotes=[Q('core/a/run.py', 'rows = read_own_file("a.csv")')])]))
    assert w.map['edges'] == [] and w.map['past'][0]['f'] == 's_px' and w.build()[1] == []


def test_unanswered_link_stays():
    """답하지 않거나 근거를 지어내면 확인 중으로 남고, 같은 것을 되풀이해 묻지 않는다"""
    w = World(); w.settle()
    w.put('core/a/run.py', 'import calc\nrows = read_own_file("a.csv")\n'); w.build()
    fake = ans(links=[dict({'from': 's_px'}, do='gone', quotes=[Q('core/a/run.py', '코드에 없는 근거 한 줄입니다')])])
    row = w.run(fake, ans(), ans())[0]
    assert row['bad'] and row['tries'] == 1 and len(w.map['edges']) == 1 and w.build()[1]
    assert D.idle(w.L, w.now) and w.run() == []
    w.now += dt.timedelta(hours=21); assert not D.idle(w.L, w.now)   # 다음 날 다시 본다
    w.put('core/a/calc.py', 'LIMIT = 9  # 다시 바뀜\n'); w.now -= dt.timedelta(hours=20); w.build(); assert not D.idle(w.L, w.now)   # 코드가 또 바뀌면 바로


def test_new_link():
    w = World(); w.settle()
    w.put('core/a/run.py', "import calc\nrows = prices.get_daily(tickers, allow_fetch=False)\nx = load('core/b/result/latest.json')\n")
    assert any(t['why'] == '노선도에 없는 연결로 보임' for t in w.build()[1])
    L = dict({'from': 'b'}, do='add', r='참고', w='나의 결과', quotes=[Q('core/a/run.py', "x = load('core/b/result/latest.json')")])
    still = dict(L, do='gone')
    assert w.run(ans(links=[still]), ans(links=[L]))[0]['bad'] == []   # 읽고 있는 것을 끊겼다고 하면 막고 다시 묻는다
    assert w.map['edges'][-1]['f'] == 'b' and w.map['edges'][-1]['by'] == 'auto' and w.build()[1] == []


def test_not_a_link():
    w = World(); w.settle()
    w.put('core/a/run.py', "import calc\nrows = prices.get_daily(tickers, allow_fetch=False)\n# core/b/result 는 쓰지 않음\n"); w.build()
    w.run(ans(links=[dict({'from': 'b'}, do='not', quotes=[Q('core/a/run.py', '# core/b/result 는 쓰지 않음')])]))
    assert len(w.map['edges']) == 1 and w.build()[1] == []
    w.put('core/a/run.py', "import calc\nrows = prices.get_daily(tickers, allow_fetch=False)\nx = load('core/b/result/latest.json')\n")
    assert any(t['why'] == '노선도에 없는 연결로 보임' for t in w.build()[1])   # 정말 읽기 시작하면 다시 걸린다


L1 = lambda t, q: dict(t=t, **Q('c/app.js', q))   # noqa: E731
NEWAPP = dict(kind='app', q='무엇을 읽나', one=L1('아침에 읽는 앱', 'const morning = 1;'), judge=[L1('아침마다', 'const morning = 1;'), L1('프로그램이 정함', 'function pick() {}'), L1('새 글을 먼저', "sort('newest first')")],
              calc=[dict(h='고르기', lines=[L1('새 글을 먼저 고름', "sort('newest first')"), L1('아침에 만듦', 'const morning = 1;'), L1('셋을 고름', 'const three = 3;'), L1('지어낸 줄', '코드에 없는 근거 한 줄')])],
              split=['고르기', '없음'], out='data/c/latest.json', links=[dict({'from': 's_px'}, do='add', r='화면', w='매일의 종가', quotes=[Q('c/app.js', "fetch('px/latest.json')")])], run=[['c-day', '만들기'], ['없는작업', '일']], unsure=[])


def test_new_app():
    w = World(); w.settle()
    w.put('c/app.js', "const morning = 1; function pick() {} sort('newest first'); const three = 3; fetch('px/latest.json'); save('data/c/latest.json')\n")
    w.cards.append(dict(id='c', name='다', tab='market', url='/c/', shelf='read')); w.cards[0]['hidden'] = True
    w.jobs.append(dict(name='c-day', repo='hangseokemail-spec.github.io', cmd='node c/app.js')); w.save()
    assert any('노선도에 없는 앱' in t['why'] for t in w.build()[1]) and not D.idle(w.L, w.now)
    w.run(NEWAPP)
    n = w.map['nodes'][-1]
    assert n['id'] == 'c' and [len(g[1]) for g in n['calc']] == [3] and n['run'] == [['c-day', '만들기']] and n['out'] == 'data/c/latest.json' and w.map['edges'][-1]['t'] == 'c'
    m, todo = w.build()
    assert todo == [] and [a['id'] for a in m['frame']['apps']] == ['c', 'b'] and 'a' in m['frame']['fold'] and m['frame']['next'] == []   # 내린 앱의 자리를 새 앱이 잇는다
    assert [h['what'] for h in m['history'] if h['id'] == 'c' and h['kind'] == '새 앱'] == ['다: 노선도에 칸이 생김']
    w.cards[0]['hidden'] = False; w.save()
    assert [a['id'] for a in w.build()[0]['frame']['apps']] == ['c', 'a', 'b']   # 다시 올리면 펴진다


def test_new_app_unread():
    """코드를 읽을 수 없으면 칸을 지어내지 않고 남긴다. 넣는 도구는 노선도 밖으로"""
    w = World(); w.settle()
    w.cards.append(dict(id='far', name='먼 앱', tab='market', url='https://far.example/', shelf='tool')); w.save(); w.build()
    row = w.run()[0]
    assert '읽지 못함' in row['bad'][0] and len(w.map['nodes']) == 3 and w.build()[1] and D.idle(w.L, w.now)
    w.put('far/app.js', 'const form = 1; send(form);'); w.cards[-1]['url'] = '/far/'; w.save(); w.build()
    w.run(dict(kind='outside', why='넣는 도구'))
    assert 'far' in w.map['outside'] and w.build()[1] == []


def test_new_job():
    w = World(); w.settle()
    w.jobs += [dict(name='a-extra', repo='hangseokemail-spec.github.io', cmd='python3 core/a/extra.py'), dict(name='backup', cmd='tar'), dict(name='what', cmd='?')]; w.put('core/a/extra.py', 'STOP = 3  # 셋이 넘으면 멈춤\n'); w.save()
    assert w.build()[1][-1]['files'] == ['a-extra', 'backup', 'what']
    w.run(dict(jobs=[dict(name='a-extra', to=['a'], what='더 만드는 일'), dict(name='backup', to=[]), dict(name='what', to=[], unsure=True)]))
    m, todo = w.build()
    assert w.map['nodes'][1]['run'][-1] == ['a-extra', '더 만드는 일'] and list(w.map['nojob']) == ['backup'] and [t['files'] for t in todo if t['id'] == 'map'] == [['what']]
    assert [t['files'] for t in todo if t['id'] == 'a'] == [['core/a/extra.py']] and not D.idle(w.L, w.now)   # 새 작업의 코드는 다음 차례에 읽는다
    w.run(ans()); assert [t['id'] for t in w.build()[1]] == ['map'] and D.idle(w.L, w.now)


def test_down_without_heir():
    w = World(); w.cards[0]['hidden'] = True
    assert A.hidden(w.map, w.cards) == []   # 이을 앱이 없으면 그대로 둔다


if __name__ == '__main__':
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f(); print('통과', k)
