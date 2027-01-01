#!/usr/bin/env python3
"""inst.py 시험: 누리집과 AI 없이. python3 core/reports/test_inst.py"""
import contextlib, io, json, os, sys, tempfile, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import inst as I  # noqa: E402

CARD = {'one': '새 수요가 생겼다', 'plain': '전력 수요가 1,200TWh로 는다', 'claims': [{'t': '수요가 는다', 'p': 2}],
        'nums': [{'key': '전력 수요', 'period': '2030', 'value': 1200, 'unit': 'TWh', 'raw': '1,200TWh', 'kind': '전망', 'p': 2},
                 {'key': '지어낸 숫자', 'period': '2030', 'value': 77, 'unit': '%', 'raw': '77%', 'kind': '전망', 'p': 3}], 'korea_only': False}
SRC = {'sources': [{'id': 'a', 'org': '가 연구소', 'mode': 'full', 'kind': 'html', 'list': 'https://a.kr/list', 'item': r'<a href="(?P<url>[^"]+)">(?P<title>[^<]+)</a> (?P<date>[\d.]+)', 'text': True, 'min_text': 20},
                   {'id': 'b', 'org': '나 학회', 'mode': 'link', 'kind': 'html', 'club': True, 'list': 'https://b.kr/list', 'item': r'<a href="(?P<url>[^"]+)">(?P<title>[^<]+)</a> (?P<date>[\d.]+)'}],
       'bots': {'folder': 'x'}}


class T(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.keep = I.fetch, I.sources, I.STORE, I.GAP
        self.led, I.STORE, I.GAP = os.path.join(t.name, 'led'), os.path.join(t.name, 'store'), 0
        I.ROBOTS.clear()
        d = I.today(-1).replace('-', '.')
        self.web = {'https://a.kr/list': f'<a href="/1">하나</a> {d} <a href="/old">옛글</a> 2020.01.01', 'https://a.kr/1': '<main>' + '전력 수요는 2030년 1,200TWh로 늘어난다. ' * 5 + '</main>',
                    'https://b.kr/list': f'<a href="/k">삼성전자 (005930 KS)</a> {d} <a href="/u">엔비디아 분석</a> {d}'}
        I.sources = lambda: SRC

        def fetch(u, top=0):
            if u not in self.web:
                raise I.Shut('HTTP 404')
            return self.web[u].encode(), 'utf-8', None
        I.fetch = fetch
        def neon(files, prompt, timeout=0, model=None):
            if model is None:
                return {'data': json.loads(json.dumps(CARD)), 'model': 'n'}
            with open(files[0], encoding='utf-8') as f:
                x = json.load(f)
            return {'model': 'o', 'data': {'v': [{'id': c['id'], 'v': '싣기', 'why': '새 흔적이다', 'ask': '누가 버나'} for c in x]} if isinstance(x, list) else {}}
        self.neon = types.SimpleNamespace(read=neon, OPUS=lambda: 'opus')
        I.BLOCK.clear()
        I.END[0] = None
        sys.modules['neon_read'] = self.neon

    def tearDown(self):
        I.fetch, I.sources, I.STORE, I.GAP = self.keep
        sys.modules.pop('neon_read', None)

    def go(self, f, *a):
        with contextlib.redirect_stdout(io.StringIO()) as o:
            r = f(self.led, *a)
        self.out = o.getvalue()
        return r

    def md(self):
        with open(I.box(self.led, '오늘.md'), encoding='utf-8') as f:
            return f.read()

    def items(self): return list(I.load(I.box(self.led, 'index.json'), {})['items'].values())

    def test_whole_way(self):
        self.go(I.collect)
        self.assertEqual({v['title']: v['state'] for v in self.items()}, {'하나': '읽을 것', '삼성전자 (005930 KS)': '국내', '엔비디아 분석': '링크'})
        self.go(I.read, 5, 5)
        c = I.cards(self.led)[0]
        self.assertEqual([n['ok'] for n in c['card']['nums']], [True, False])
        self.go(I.judge)
        self.go(I.show)
        md = self.md()
        self.assertIn('## 싣기 1편', md)
        self.assertIn('원문 확인 전 숫자: 77%', md)
        self.assertIn('엔비디아 분석', md)
        self.go(I.collect)
        self.assertEqual(len(self.items()), 3)          # 같은 글을 또 받지 않는다

    def test_moved(self):
        for i, (day, x) in enumerate((('2026-12-01', 1000), ('2027-01-01', 1200), ('2027-01-02', 1200))):
            I.put(I.box(self.led, 'cards', f'{i}.json'), {'id': str(i), 'src': 'a', 'org': '가', 'title': 't', 'date': day, 'at': day, 'url': 'https://a.kr', 'state': '읽음', 'card': {'nums': [{'key': '수요', 'period': '2030', 'unit': 'TWh', 'value': str(x), 'ok': True}]}})
        self.assertEqual([(m['was'], m['now']) for m in I.moved(self.led)], [(1000, 1200)])

    def test_numbers(self):
        hay = I.plain_nums('2025    1,200    3.5%   12.5%  (7.1)  2026-2030 +5%')
        f = lambda raw, v: I.found({'raw': raw, 'value': v}, hay)
        self.assertEqual([f('1,200', 1200), f('3.5%', '3.5'), f('-7.1', -7.1), f('+5%', 5)], [True] * 4)
        self.assertEqual([f('20251200', 20251200), f('12%', 12), f('-5%', -5), f('2025년 9,999', 9999), f('1,200', 9999), f('없음', None), I.found({'raw': '3%', 'value': 3}, '이익 -3%'), I.found({'raw': '77%', 'value': 77}, '77페이지'), I.found({'raw': '-2030', 'value': -2030}, '2026-2030'), I.found({'raw': '-5%', 'value': 5}, '5%')], [False] * 10)
        self.assertEqual(I.split_num('1억 2천만원'), ('', ''))
        two = [{'key': 'a', 'period': '1', 'value': x} for x in (100, 200)]
        for i in '12':
            I.put(I.box(self.led, 'cards', i + '.json'), {'id': i, 'org': '가', 'date': i, 'at': i, 'url': '', 'state': '읽음', 'card': {'nums': two}})
        I.put(I.box(self.led, 'cards', '3.json'), '{깨짐')
        self.assertEqual(self.go(I.moved), [])

    def test_undated_and_same_file(self):
        self.web['https://a.kr/list'] = ''.join(f'<a href="/{i}">글{i}</a> - ' for i in range(1, 6))
        keep, SRC['sources'][0]['item'] = SRC['sources'][0]['item'], r'<a href="(?P<url>[^"]+)">(?P<title>[^<]+)</a>'
        try:
            for i in range(1, 7):
                self.web[f'https://a.kr/{i}'] = self.web['https://a.kr/1']
            self.go(I.collect, 'a')
            self.assertEqual(sorted(v['state'] for v in self.items()), ['같은 글'] * 4 + ['읽을 것'])
            self.web['https://a.kr/list'] = '<a href="/6">글6</a>' + self.web['https://a.kr/list']
            self.go(I.collect, 'a')
            self.assertEqual(len(self.items()), 6)
        finally:
            SRC['sources'][0]['item'] = keep

    def test_all_down(self):
        self.web.clear()
        self.assertRaises(I.Shut, self.go, I.collect)

    def test_robots(self):
        self.web['https://a.kr/robots.txt'] = 'User-agent: *\nDisallow: /'
        self.assertRaises(I.Shut, self.go, I.collect, 'a')
        self.assertFalse(self.items())
        self.assertIn('robots.txt가 막음', I.load(I.box(self.led, 'probe.json'), {})['a']['why'])

    def test_neon_full(self):
        self.go(I.collect)
        self.neon.read = lambda *a, **k: {'error': '한도', 'why': 'quota'}
        self.go(I.read, 5, 5)
        v = [v for v in self.items() if v['src'] == 'a'][0]
        self.assertEqual((v['state'], v['tries']), ('읽을 것', 0))      # 한도에 걸린 것은 실패로 세지 않는다
        I.BLOCK.clear()
        self.neon.read = lambda *a, **k: {'data': {}, 'model': 'n'}
        for _ in range(3):
            self.go(I.read, 5, 5)
        self.assertEqual([v for v in self.items() if v['src'] == 'a'][0]['state'], '못 읽음')

    def test_run_keeps_going(self):
        def no(led): raise SystemExit('드라이브를 못 읽음')
        keep, I.bots = I.bots, no
        try:
            self.assertEqual(self.go(I.run, 5, 5), 1)
        finally:
            I.bots = keep
        self.assertIn('## 싣기 1편', self.md())
        self.assertEqual(I.due(self.led), (False, True))

    def test_split_num(self):
        for raw, want in {'85달러/배럴': ('85', '달러/배럴'), '1억690만 배럴/일(전월보다 130만 하향)': ('106900000', '배럴/일'), '약 9,700GW': ('9700', 'GW'), '-3,800만 배럴': ('-38000000', '배럴'), '567조 7,000억 원': ('567700000000000', '원'), '23.2% → 18.7%': ('', ''), '2%대': ('2', '%대'), '미정': ('', '')}.items():
            self.assertEqual(I.split_num(raw), want, raw)

    def test_originals_and_deep(self):
        pdf = b'%PDF-1.4 ' + b'x' * 900
        names = ['핵심.pdf', '가짜.pdf', '표.xlsx']

        def rc(cmd, **k):
            if cmd[1] == 'lsjson':
                return types.SimpleNamespace(returncode=0, stderr='', stdout=json.dumps([{'Path': n, 'ID': n, 'Size': 900, 'ModTime': '2027-01-02T00:00:00Z'} for n in names]))
            if cmd[1] == 'copyto':
                with open(cmd[-1], 'wb') as f:
                    f.write(pdf if '핵심' in cmd[-2] else b'<html>' + b'y' * 900)
            return types.SimpleNamespace(returncode=0, stderr='', stdout='Pages: 2')
        keep, I.subprocess.run = I.subprocess.run, rc
        try:
            self.go(I.bots)
        finally:
            I.subprocess.run = keep
        self.assertEqual([(v['title'], v['state']) for v in self.items()], [('핵심', '읽을 것')])
        c = {'id': 'z1', 'src': 'drive', 'org': '가', 'title': '핵심', 'date': '2027-01-01', 'at': '2027-01-02', 'url': 'https://d', 'state': '읽음', 'kind': 'web', 'file': 'z.txt', 'card': {'nums': []}}
        os.makedirs(I.STORE, exist_ok=True)
        with open(os.path.join(I.STORE, 'z.txt'), 'w', encoding='utf-8') as f:
            f.write('전력 수요는 1,200TWh다. ' * 4000)
        I.put(I.box(self.led, 'cards', 'z1.json'), c)
        calls = []

        def neon(files, prompt, **k):
            calls.append(k.get('model'))
            if k.get('model') == 'opus':
                return {'model': 'o', 'data': {'bottom': '달라져야 한다', 'demand': [{'t': '수요가 1,200TWh로 는다', 'p': 1}, {'t': '수요가 55% 는다', 'p': 1}]}}
            return {'model': 'n', 'data': {'notes': [{'t': '수요가 는다', 'p': 1}], 'nums': [{'key': '수요', 'period': '2030', 'value': 1200, 'unit': 'TWh', 'raw': '1,200TWh', 'p': 1}]}}
        self.neon.read, self.neon.OPUS = neon, lambda: 'opus'
        self.go(I.deep, 3, 5)
        self.assertEqual(calls, [None, None, 'opus'])
        with open(I.box(self.led, 'deep', 'z1.md'), encoding='utf-8') as f:
            md = f.read()
        self.assertIn('확인 전 숫자: 55', md)
        self.assertEqual(md.count('확인 전 숫자'), 1)
        self.assertEqual(I.deep_due(self.led), [])

    def test_weave_and_pool(self):
        for i, ok in (('c1', True), ('c2', None)):
            I.put(I.box(self.led, 'cards', i + '.json'), {'id': i, 'src': 'a' if ok else 'pickle', 'org': '가' + i, 'title': '글', 'date': I.today(), 'at': I.today() + ' 00:10', 'url': 'https://a.kr/' + i, 'state': '읽음', 'v': '싣기', 'judged': I.today() + ' 01:00', 'card': {'plain': '쉬운 말', 'nums': [{'key': '수요', 'period': '2030', 'value': '1200', 'unit': 'TWh', 'raw': '1,200TWh', 'kind': '전망', 'ok': ok}]}})
        idea = {'h': '둘이 같은 말을 한다', 'say': '수요가 는다.', 'chain': '추정: 누가 번다', 'firms': ['NVDA', 'ZZZZZ'], 'side': {'NVDA': 'up', 'ZZZZZ': 'down', 'A': '좋음'}, 'fields': ['전력'], 'cards': ['c1', 'c2', '없음'], 'wrong': [{'d': '2월 초', 't': '1,000 아래면'}],
                'facts': [{'card': 'c1', 'n': 0, 'firms': ['NVDA']}, {'card': 'c2', 'n': '0'}, {'card': 'c1', 'n': 9}, {'card': 'c1'}, {'card': '없음', 'n': 0}]}
        self.neon.read, self.neon.OPUS = (lambda files, p, **k: {'model': 'o', 'data': {'ideas': [idea, dict(idea, cards=['c1'])], 'open': []}}), lambda: 'opus'
        self.go(I.weave)
        self.assertEqual(len(I.woven(self.led)[0]['ideas']), 1)
        self.assertFalse(I.weave_due(self.led))
        hub = os.path.join(self.led, 'hub')
        I.put(os.path.join(hub, 'tech/data/index.json'), {'rows': [['NVDA', '엔비디아']]})
        self.go(I.pool, hub)
        get = lambda: {x['by']: x for x in I.load(os.path.join(self.led, 'pool/inst.json'), {})['items']}
        x = get()
        self.assertEqual(sorted(x), ['가c1', '가c2', '기관 리서치 엮기'])
        w = x['기관 리서치 엮기']
        self.assertEqual((w['firms'], w['side'], w['from'], [[(f['num']['kind'], f['check']) for f in w[k]] for k in ('facts', 'unchecked')]), (['NVDA'], {'NVDA': 'up'}, ['inst-c1', 'inst-c2'], [[('전망', '원문 대조')], [('확인 전', '봇이 읽음')]]))
        self.assertRegex(w['facts'][0]['t'], r'가c1의 20\d\d년 \d+월 글: 2030 수요는 1,200TWh로 내다봤다\.')
        ids = [f['id'] for y in x.values() for f in y['facts'] + y['unchecked']]
        self.assertEqual(len(ids), len(set(ids)))
        p = I.box(self.led, 'cards', 'c1.json')
        c = I.load(p, {})
        c['card']['nums'][0]['raw'] = '900TWh'         # 나중에 고쳐진 숫자는 거둔다
        I.put(p, c)
        self.go(I.pool, hub)
        self.assertIn(w['facts'][0]['id'], I.load(os.path.join(self.led, 'pool/inst.json'), {})['off'])
        self.assertEqual(get()['기관 리서치 엮기']['facts'], [])
        self.go(I.pool, hub)
        self.assertIn('새로 낼 것 없음', self.out)
        self.go(I.show)

    def test_page_and_restart(self):
        c = I.fit(dict(json.loads(json.dumps(CARD)), nums=[{'key': 'a', 'value': 5, 'raw': '5%', 'p': 1}, {'key': 'b', 'value': 5, 'raw': '5%', 'p': 4}]), '가 5%\f나\f다\f라')
        self.assertEqual([n['ok'] for n in c['nums']], [True, False])
        self.go(I.collect)
        self.go(I.read, 5, 5)
        ip = I.box(self.led, 'index.json')
        x = I.load(ip, {})
        for v in x['items'].values():
            if v['src'] == 'a':
                v['state'] = '읽을 것'
        I.put(ip, x)
        self.neon.read = None                     # 다시 부르면 틀린 것
        self.go(I.read, 5, 5)
        self.assertEqual([v['state'] for v in self.items() if v['src'] == 'a'], ['읽음'])

    def test_bots(self):
        body = json.dumps({'items': [{'org': '골드만', 'title': '전력', 'published': '2027-01-01', 'link': 'https://g.com/x', 'summary': '수요가 는다. 많이.', 'numbers': [{'what': '수요', 'value': '5%', 'period': '2027'}]}, {'org': '빈 것'}]}, ensure_ascii=False)

        def copy(cmd, **k):
            if cmd[1] == 'lsjson':
                return types.SimpleNamespace(returncode=0, stderr='', stdout='[]')
            with open(os.path.join(cmd[3], '2027-01-02_pickle.json'), 'w', encoding='utf-8') as f:
                f.write('```json\n' + body + '\n```')
            return types.SimpleNamespace(returncode=0, stderr='')
        keep, I.subprocess.run = I.subprocess.run, copy
        try:
            self.go(I.bots)
            self.go(I.bots)
        finally:
            I.subprocess.run = keep
        self.assertEqual([(c['org'], c['card']['by']) for c in I.cards(self.led)], [('골드만', 'pickle')])


if __name__ == '__main__':
    unittest.main()
