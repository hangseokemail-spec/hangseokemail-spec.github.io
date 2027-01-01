"""리포트 카드: 아스트라가 먼저 읽고, 안 되면 다음으로 넘어가는지. 네트워크와 CLI 없이 돈다: python3 core/reports/test_card.py"""
import json
import os
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.update(CARD_ASTRA='1', CARD_OPUS='0')
import card as C

META = {'id': 'x1', 'broker': '가', 'title': '나', 'date': '2026-12-29', 'pages': 40}
LONG = '전력 1,250 억달러 ' * 12000
GOOD = {'flow': [{'step': '가', 'nums': ['n1']}], 'thesis': '전력이 모자란다', 'nums': [{'id': 'n1', 'value': '1,250'}, {'id': 'n2', 'value': '999'}], 'hints': [{'who': 'AAA', 'quote': '전력 1,250  억달러 전력', 'nums': ['n1', 'n2']}, {'who': 'BBB', 'quote': '원문에 없는 말을 지어냄'}, {'who': 'CCC'}]}


class T(unittest.TestCase):
    def setUp(self):
        self.said, self.ans = [], (0, GOOD)

        def run(args, cwd=None, input=None, **k):
            self.said.append((args, input))
            rc, d = self.ans
            if d is not None:
                with open(args[args.index('--output-last-message') + 1], 'w', encoding='utf-8') as f:
                    json.dump(d, f, ensure_ascii=False)
            return types.SimpleNamespace(returncode=rc, stdout='', stderr='한도' if rc else '')
        self.old = C.subprocess.run
        C.subprocess.run = run
        sys.modules['run'] = types.SimpleNamespace(jfrom=lambda t: json.loads(t) if t else None,
                                                   SC=types.SimpleNamespace(MODELS={'deep': 'gpt-6.3-astra'}, argv=lambda model=None: ['codex', '-m', model]))
        C.gemini_read = lambda m, t: ({'thesis': '네온'}, 'gemini-cli')

    def tearDown(self):
        C.subprocess.run = self.old

    def test_first(self):
        c, who = C.make_card(META, LONG, 'gemini')
        args, body = self.said[0]
        self.assertEqual(who, 'gpt-astra')
        self.assertLess(max(len(x.encode()) for x in args), 4096)      # 원문은 명령줄이 아니라 표준 입력으로
        self.assertGreater(len(body), 100000)
        self.assertEqual(args[-1], '-')
        v = C.verify(c, LONG)
        self.assertEqual(([h['who'] for h in v['hints']], v['check']['hints_dropped']), (['AAA'], 2))      # 인용이 원문에 없으면 버린다
        self.assertEqual(v['hints'][0]['nums'], ['n1'])      # 원문에 없는 숫자는 힌트에서도 빠진다

    def test_next(self):
        for bad in ((1, None), (0, {'thesis': '원문을 읽지 못했다', 'nums': [], 'flow': []}), (0, ['x'])):      # 둘째는 1/1에 찾은 빈 카드
            self.ans = bad
            self.assertEqual(C.make_card(META, LONG, 'gemini')[1], 'gemini-cli')

    def test_redo_empty(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'reports/daily10'))
            C.jsave(os.path.join(d, 'reports/daily10/2026-12-31.json'), {'picks': [{'id': '20261231-a'}, {'id': '20261231-b'}, {'id': '20261231-c'}]})
            C.jsave(C.card_path(d, '20261231-a'), GOOD)
            C.jsave(C.card_path(d, '20261231-b'), {'thesis': '읽지 못했다', 'nums': [], 'flow': []})
            self.assertEqual([(r['id'][-1], r['redo']) for r in C.todo_daily(d)], [('b', True), ('c', False)])


if __name__ == '__main__':
    unittest.main()
