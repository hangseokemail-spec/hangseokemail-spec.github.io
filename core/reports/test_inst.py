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
        self.neon = types.SimpleNamespace(read=lambda *a, **k: {'data': json.loads(json.dumps(CARD)), 'model': 'n'},
                                          opus=lambda p, **k: {'model': 'o', 'data': {'v': [{'id': c['id'], 'v': '싣기', 'why': '새 흔적이다', 'ask': '누가 버나'} for c in json.loads(p.split('카드:\n', 1)[1])]}})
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
        self.assertEqual([f('1,200', 1200), f('3.5%', '3.5'), f('-7.1%', -7.1), f('+5%', 5)], [True] * 4)
        self.assertEqual([f('20251200', 20251200), f('12%', 12), f('-5%', -5), f('2025년 9,999', 9999), f('1,200', 9999), f('없음', None)], [False] * 6)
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

    def test_bots(self):
        body = json.dumps({'items': [{'org': '골드만', 'title': '전력', 'published': '2027-01-01', 'link': 'https://g.com/x', 'summary': '수요가 는다. 많이.', 'numbers': [{'what': '수요', 'value': '5%', 'period': '2027'}]}, {'org': '빈 것'}]}, ensure_ascii=False)

        def copy(cmd, **k):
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
