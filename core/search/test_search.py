"""python3 core/search/test_search.py. 가짜 글과 127.0.0.1의 가짜 통로만 쓴다."""
import io
import json
import os
import stat
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

import measure
import search
import sources


class Gate(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers['content-length'])))
        if (self.path != '/openai/v1/embeddings' or self.headers.get('x-seoks-app') != 'search'
                or self.headers.get('Authorization') or req['model'] != 'text-embedding-3-small'):
            return self.send_error(403)
        self.server.seen.append(req['input'])
        if len(self.server.seen) == self.server.fail_at:
            return self.send_error(402)
        rows = [{'index': i, 'embedding': [1, 0] if '우주' in s or '별빛' in s else [0, 10]}
                for i, s in enumerate(req['input'])]
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({'data': rows[::-1]}).encode())


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = HTTPServer(('127.0.0.1', 0), Gate)
        cls.worker = threading.Thread(target=cls.gate.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.gate.shutdown()
        cls.worker.join()
        cls.gate.server_close()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.state = self.root / 'private'
        self.ed = self.root / 'editions'
        self.cards = self.root / 'ledger/radar/cards_api'
        self.ed.mkdir()
        self.cards.mkdir(parents=True)
        self.gate.seen = []
        self.gate.fail_at = None
        for p in (patch.object(sources, 'EDITIONS', self.ed), patch.object(search, 'PORT', self.gate.server_port),
                  patch.dict(os.environ, SEARCH_STATE=str(self.state))):
            p.start()
            self.addCleanup(p.stop)
        self.ix = ['index', '--ledger', str(self.root / 'ledger')]

    def run_cmd(self, *args):
        out = io.StringIO()
        with patch.object(sys, 'argv', ['search.py', *args]), redirect_stdout(out):
            search.main()
        return out.getvalue()

    def write(self, path, obj):
        path.write_text(json.dumps(obj), encoding='utf-8')

    def add_card(self, n, text):
        p = self.cards / f'2026-10-{n:02}-ABC.json'
        self.write(p, {'ticker': 'ABC', 'call_date': p.stem[:10], 'fiscal_q': 'FY2026Q3',
                       'facts': [{'ko': text, 'quote': '금지 인용', 'transcript': '금지 녹취'}],
                       'inputs': {'transcript': '금지 원문'}, 'left': [{'text': {'quote': '금지'}}],
                       'portfolio': '금지 계좌', 'family': '금지 가족', 'student': '금지 학생'})
        return p

    def test_sources_and_dry_run(self):
        self.add_card(1, '우주선')
        (self.cards / 'test').mkdir()
        self.write(self.cards / 'test/bad.json', {'facts': [{'ko': '금지'}]})
        d = {'state': 'revised', 'nums': {'n1': {'d': '7%'}}, 'checks': {'note': '금지'},
             'front': {'hot': [{'rank': 1, 'title': '옛 판', 'fact': ['증가 {{n1}}'], 'meaning': '설명'},
                               {'rank': 2, 'title': '새 판', 'text': ['새 소식'], 'checked': {'text': '금지'}},
                               {'rank': 3, 'title': '내 보유 종목', 'text': ['금지']}],
                       'holdings': '금지', 'student': '금지', 'family': '금지'},
             'brief': {'review': '금지', 'signals': [{'name': 'personal', 'why': '금지'}]}}
        self.write(self.ed / '2026-12-12.json', d)
        self.write(self.ed / '2026-12-13.json', dict(d, state='draft'))
        self.write(self.ed / '2026-12-14.json', dict(d, state='published', sample=True))
        self.write(self.ed / 'index.json', {})
        self.assertIn('글 3개, 조각 3개', self.run_cmd(*self.ix, '--dry-run'))
        self.assertFalse(self.state.exists())
        self.assertFalse(self.gate.seen)
        self.run_cmd(*self.ix)
        sent = str(self.gate.seen)
        for text in ('증가 7%', '새 소식', '우주선'):
            self.assertIn(text, sent)
        self.assertNotIn('금지', sent)
        self.assertNotIn('금지', self.run_cmd('ask', '별빛'))
        if os.name == 'posix':
            self.assertEqual(stat.S_IMODE(self.state.stat().st_mode), 0o700)
            for p in self.state.iterdir():
                self.assertEqual(stat.S_IMODE(p.stat().st_mode), 0o600)

    def test_resume_change_delete(self):
        first = self.add_card(1, '옛날')
        self.add_card(2, '우주')
        self.add_card(3, '바다')
        self.gate.fail_at = 2
        with patch.object(search, 'BATCH', 2), self.assertRaisesRegex(ValueError, '402'):
            self.run_cmd(*self.ix)
        self.assertIn('바꿈 1', self.run_cmd(*self.ix))
        self.assertEqual(self.gate.seen[1], self.gate.seen[2])
        self.assertIn('바꿈 0', self.run_cmd(*self.ix))
        self.assertEqual(len(self.gate.seen), 3)
        first.unlink()
        self.add_card(3, '바뀐 글')
        before = (self.state / 'search.sqlite').read_bytes()
        self.assertIn('바꿈 1, 삭제 1', self.run_cmd(*self.ix, '--dry-run'))
        self.assertEqual(before, (self.state / 'search.sqlite').read_bytes())
        self.assertEqual(len(self.gate.seen), 3)
        self.run_cmd(*self.ix)
        self.assertEqual(len(self.gate.seen[-1]), 1)
        self.assertIn('바뀐 글', self.gate.seen[-1][0])
        out = self.run_cmd('ask', '별빛')
        self.assertNotIn('옛날', out)
        self.assertIn('1. 2026-10-02 · ABC', out)
        self.assertIn('radar/cards_api/2026-10-02-ABC.json', out)
        with self.assertRaises(ValueError):
            self.run_cmd('index', '--ledger', str(self.root / 'missing'))

    def test_five_and_eval(self):
        for n in range(1, 8):
            self.add_card(n, '우주' if n == 1 else '겨울 바다')
        self.run_cmd(*self.ix)
        out = self.run_cmd('ask', '별빛')
        self.assertEqual(out.count('radar/cards_api/'), 5)
        self.assertIn('우주', out.split('2. ')[0])
        qa = self.root / 'test.json'
        self.write(qa, {'별빛': ['card:2026-10-01-ABC', 'card:2026-10-02-ABC']})
        with patch.object(measure, 'QUESTIONS', qa):
            self.assertIn('뜻 1/1, BM25 0/1', self.run_cmd('eval'))
        self.assertEqual(len(sources.read(measure.QUESTIONS)), 30)

    def test_shorter_article(self):
        self.add_card(1, '가' * 1800)
        self.assertIn('조각 3개', self.run_cmd(*self.ix))
        self.add_card(1, '가' * 760)
        self.assertIn('바꿈 0, 삭제 2', self.run_cmd(*self.ix))

    def test_private_state_and_word_score(self):
        with patch.dict(os.environ, SEARCH_STATE=str(sources.CORE / 'search')):
            with self.assertRaisesRegex(ValueError, '저장소 밖'):
                self.run_cmd(*self.ix)
        rows = [('a', 0, '기차 여행'), ('b', 0, '가을 하늘'), ('c', 0, '가을 여행')]
        result, = measure.bm25(rows, ['기차로 여행할까'])
        self.assertEqual(measure.rank(result, ['b', 'a']), 1)
        self.assertEqual(measure.rank(result, ['c']), 2)
        self.assertIsNone(measure.rank(result, ['b']))


if __name__ == '__main__':
    unittest.main()
