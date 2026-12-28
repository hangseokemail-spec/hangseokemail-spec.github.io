"""리포트 카드: 아스트라가 먼저 읽고, 안 되면 다음으로 넘어가는지. 네트워크와 CLI 없이 돈다: python3 core/reports/test_card.py"""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.update(CARD_ASTRA='1', CARD_OPUS='0')
import card as C

META = {'id': 'x1', 'broker': '가', 'title': '나', 'date': '2026-12-29', 'pages': 40}
LONG = '전력 1,250 억달러 ' * 12000
GOOD = {'thesis': '전력이 모자란다', 'nums': [{'id': 'n1', 'value': '1,250'}, {'id': 'n2', 'value': '999'}], 'hints': [{'who': 'AAA', 'quote': '전력 1,250  억달러 전력', 'nums': ['n1', 'n2']}, {'who': 'BBB', 'quote': '원문에 없는 말을 지어냄'}, {'who': 'CCC'}]}


class T(unittest.TestCase):
    def setUp(self):
        self.said, self.ans = [], {'data': GOOD, 'model': 'codex:gpt-6.3-astra'}

        def gpt(prompt, want, sec, model=None, task=None):
            f = next(w for w in prompt.split() if w.endswith('report.txt'))
            self.said.append((prompt, open(f, encoding='utf-8').read(), f))
            return self.ans
        sys.modules['run'] = types.SimpleNamespace(run_gpt=gpt, SC=types.SimpleNamespace(MODELS={'deep': 'gpt-6.3-astra'}))
        C.gemini_read = lambda m, t: ({'thesis': '네온'}, 'gemini-cli')

    def test_first(self):
        c, who = C.make_card(META, LONG, 'gemini')
        p, body, f = self.said[0]
        self.assertEqual(who, 'gpt-astra')
        self.assertLess(len(p.encode()), 128 * 1024)      # 한 인자의 한도
        self.assertGreater(len(body), 100000)
        self.assertFalse(os.path.exists(f))
        v = C.verify(c, LONG)
        self.assertEqual(([h['who'] for h in v['hints']], v['check']['hints_dropped']), (['AAA'], 2))      # 인용이 원문에 없으면 버린다
        self.assertEqual(v['hints'][0]['nums'], ['n1'])      # 원문에 없는 숫자는 힌트에서도 빠진다

    def test_next(self):
        for bad in ({'error': '한도'}, {'data': GOOD, 'model': 'codex'}, {'data': ['x'], 'model': 'codex:gpt-6.3-astra'}):
            self.ans = bad
            self.assertEqual(C.make_card(META, LONG, 'gemini')[1], 'gemini-cli')


if __name__ == '__main__':
    unittest.main()
