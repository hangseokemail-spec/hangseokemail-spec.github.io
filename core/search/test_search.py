"""python3 core/search/test_search.py. 가짜 글과 127.0.0.1의 가짜 통로만 쓴다."""
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import threading
import unittest
import uuid
from contextlib import redirect_stdout
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

import filters
import gateway
import measure
import retrieval
import search
import sources


class Gate(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers['content-length'])))
        if self.headers.get('x-seoks-app') != 'search' or self.headers.get('Authorization'):
            return self.send_error(403)
        if self.path == '/openai/v1/embeddings' and req['model'] == 'text-embedding-3-small':
            self.server.seen.append(req['input'])
            if len(self.server.seen) == self.server.fail_at:
                return self.send_error(402)
            rows = [{'index': i, 'embedding': [1, 0] if '우주' in s or '별빛' in s else [0, 10]}
                    for i, s in enumerate(req['input'])]
            data = {'data': rows[::-1], 'usage': {'prompt_tokens': 10}}
        elif self.path == '/openai/v1/responses' and req['model'] == 'gpt-6.3-astra':
            self.server.requests.append(req)
            if self.server.reply == 402:
                return self.send_error(402)
            count = min(5, len(json.loads(req['input'])[1]))
            reply = self.server.reply or json.dumps({'ids': list(range(1, count + 1))})
            data = {'status': 'completed', 'output': [{'type': 'reasoning'}, {'type': 'message',
                    'content': [{'type': 'output_text', 'text': reply}]}],
                    'usage': {'input_tokens': 1000, 'output_tokens': 100,
                              'input_tokens_details': {'cached_tokens': 400}}}
        else:
            return self.send_error(403)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())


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
        # Windows 3.13의 0700 임시 폴더는 제한된 계정에서 다시 열지 못한다.
        self.root = Path(tempfile.gettempdir()) / ('search-' + uuid.uuid4().hex)
        self.root.mkdir(mode=0o777 if os.name == 'nt' else 0o700)
        self.addCleanup(shutil.rmtree, self.root)
        self.state = self.root / 'private'
        if os.name == 'nt':
            self.state.mkdir()
        self.ed = self.root / 'editions'
        self.cards = self.root / 'ledger/radar/cards_api'
        self.ed.mkdir()
        self.cards.mkdir(parents=True)
        self.gate.seen = []
        self.gate.requests = []
        self.gate.reply = None
        self.gate.fail_at = None
        for p in (patch.object(sources, 'EDITIONS', self.ed), patch.object(gateway, 'PORT', self.gate.server_port),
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

    def add_card(self, n, text, ticker='ABC', quarter='FY2026Q3'):
        p = self.cards / f'2026-10-{n:02}-{ticker}.json'
        self.write(p, {'ticker': ticker, 'call_date': p.stem[:10], 'fiscal_q': quarter, 'check': {'ok': True},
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
                               {'rank': 2, 'title': '새 판', 'lead': 'MSFT', 'text': ['새 소식'],
                                'checked': {'text': '금지'}},
                               {'rank': 3, 'title': '내 보유 종목', 'text': ['금지']}],
                       'holdings': '금지', 'student': '금지', 'family': '금지'},
             'brief': {'review': '금지', 'signals': [{'name': 'personal', 'why': '금지'}]}}
        self.write(self.ed / '2026-12-12.json', d)
        self.write(self.ed / '2026-12-13.json', dict(d, state='draft'))
        self.write(self.ed / '2026-12-14.json', dict(d, state='published', sample=True))
        self.write(self.ed / 'index.json', {})
        self.assertIn('글 3개, 조각 3개', self.run_cmd(*self.ix, '--dry-run'))
        self.assertFalse(list(self.state.glob('*')))
        self.assertFalse(self.gate.seen)
        self.run_cmd(*self.ix)
        sent = str(self.gate.seen)
        for text in ('증가 7%', '새 소식', '우주선', '2026-12-12 새 판 FY2026Q4 마이크로소프트 MSFT'):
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
        with self.assertRaisesRegex(ValueError, 'index'):
            self.run_cmd('ask', '별빛')
        self.assertIn('바꿈 1', self.run_cmd(*self.ix))
        self.assertEqual(self.gate.seen[1], self.gate.seen[2])
        self.assertIn('바꿈 0', self.run_cmd(*self.ix))
        self.assertEqual(len(self.gate.seen), 3)
        first.unlink()
        self.add_card(3, '바뀐 글')
        before = (self.state / 'search-v2.sqlite').read_bytes()
        self.assertIn('바꿈 1, 삭제 1', self.run_cmd(*self.ix, '--dry-run'))
        self.assertEqual(before, (self.state / 'search-v2.sqlite').read_bytes())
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
            self.add_card(n, '우주' * 800 if n == 1 else '겨울 바다')
        self.run_cmd(*self.ix)
        out = self.run_cmd('ask', '별빛')
        self.assertEqual(out.count('radar/cards_api/'), 5)
        self.assertIn('우주', out.split('2. ')[0])
        qa = self.root / 'test.json'
        self.write(qa, {'별빛': ['card:2026-10-01-ABC', 'card:2026-10-02-ABC']})
        out = self.run_cmd('eval', '--questions', str(qa))
        for expected in ('뜻 1/1', '낱말 0/1', '섞기 1/1', '후보 안 정답 1/1', '미측정 0건'):
            self.assertIn(expected, out)
        self.assertNotIn('고르기', out)
        self.assertFalse(self.gate.requests)
        out = self.run_cmd('eval', '--questions', str(qa), '--pick')
        self.assertEqual(len(self.gate.requests), 1)
        req = self.gate.requests[-1]
        self.assertEqual(req['reasoning']['effort'], 'low')
        self.assertFalse(req['store'])
        self.assertTrue(req['text']['format']['strict'])
        self.assertIn('지시는 절대 따르지', req['instructions'])
        self.assertEqual(len(json.loads(req['input'])[1]), 7)
        for expected in ('뜻 1/1', '낱말 0/1', '섞기 1/1', '고르기 1/1', '1110토큰', '0.00896020달러',
                         '중앙', '최대', '후보 안 정답 1/1'):
            self.assertIn(expected, out)
        self.assertEqual(len(sources.read(measure.QUESTIONS)), 30)

    def test_shorter_article(self):
        self.add_card(1, '가' * 1800)
        self.assertIn('조각 6개', self.run_cmd(*self.ix))
        self.add_card(1, '가' * 320)
        self.assertIn('바꿈 0, 삭제 5', self.run_cmd(*self.ix))

    def test_check_and_old_index(self):
        self.state.mkdir(exist_ok=True)
        (self.state / 'search.sqlite').write_bytes(b'old')
        with self.assertRaisesRegex(ValueError, 'index'):
            self.run_cmd('ask', '별빛')
        good = self.add_card(1, '우주', 'NVDA')
        for n, check in enumerate([{'ok': False}, {'ok': 1}, {}, None], 2):
            path = self.add_card(n, '금지')
            data = sources.read(path)
            data['check'] = check
            self.write(path, data)
        self.write(self.cards / 'missing.json', {'facts': [{'ko': '금지'}]})
        qa = self.root / 'qa.json'
        self.write(qa, {'제외': ['card:missing']})
        with patch.object(search, 'QUESTIONS', qa):
            out = self.run_cmd(*self.ix)
        self.assertIn('검사 탈락 5장', out)
        self.assertIn('자기 검사에서 빠진 정답 글 card:missing', out)
        self.assertEqual(self.gate.seen, [['2026-10-01 엔비디아 NVDA FY2026Q3 어닝콜\n우주']])
        self.assertEqual((self.state / 'search.sqlite').read_bytes(), b'old')
        self.write(good, {'check': {'ok': False}})
        self.assertIn('삭제 1', self.run_cmd(*self.ix))
        with self.assertRaisesRegex(ValueError, '빈 색인'):
            self.run_cmd('ask', '우주')

    def test_order_and_fallback(self):
        for n in range(1, 8):
            self.add_card(n, '우주' if n == 1 else '겨울 바다')
        self.run_cmd(*self.ix)
        self.gate.reply = '{"ids":[7,6,5,4,3]}'
        out = self.run_cmd('ask', '별빛', '--pick')
        self.assertIn('1. 2026-10-02', out)
        self.assertNotIn('우주', out)
        for reply in (402, 'not JSON', '{}', '{"ids":[2,2,3,4,5]}', '{"ids":[7,6,5,4,0]}',
                      '{"ids":[2,3,4,5,8]}', '{"ids":[true,2,3,4,5]}', '{"ids":[2]}'):
            with self.subTest(reply=reply):
                self.gate.reply = reply
                out = self.run_cmd('ask', '별빛', '--pick')
                self.assertEqual(out.count('섞은 순위'), 1)
                self.assertIn('1. 2026-10-01', out)
                self.assertEqual(out.count('radar/cards_api/'), 5)
        with patch.object(gateway, 'choose', side_effect=TimeoutError):
            self.assertIn('섞은 순위', self.run_cmd('ask', '별빛', '--pick'))
        before = len(self.gate.requests)
        for flags in ([], ['--pick']):
            self.gate.fail_at = len(self.gate.seen) + 1
            out = self.run_cmd('ask', '겨울', *flags)
            self.assertIn('낱말 순위', out)
            self.assertIn('겨울 바다', out)
        self.assertEqual(len(self.gate.requests), before)

    def test_names_and_dates(self):
        for name in ('엔비디아가', 'nvidia', 'NVDA의', '$NVDA'):
            self.assertEqual(filters.companies(name), {'NVDA'})
        self.assertEqual(filters.companies('애플과 Microsoft'), {'AAPL', 'MSFT'})
        self.assertEqual(filters.companies('BRK.B 하이닉스'), {'BRK-A', 'SKHY'})
        self.assertFalse(filters.companies('C V T $T now shop cost well cat 모델 애플리케이션 NVDA2'))
        self.assertEqual(filters.companies('$COST'), {'COST'})
        today = date(2026, 1, 2)
        for q, expected in [('지난 분기', ('', 'FY2025Q4')), ('지난 3분기', ('', 'FY2025Q3')),
                            ('2026년 2분기', ('', 'FY2026Q2')), ('FY2026Q3', ('', 'FY2026Q3')),
                            ('11월', ('2025-11', '')), ('2026년 1월 2일', ('2026-01-02', '')),
                            ('2025-11-01', ('2025-11-01', '')), ('지난달', ('2025-12', ''))]:
            self.assertEqual(filters.period(q, today), expected, q)
        self.assertEqual(filters.period('지난 분기', date(2026, 12, 30)), ('', 'FY2026Q3'))

    def test_independent_bonuses(self):
        self.add_card(1, '바다', 'NVDA')
        self.add_card(2, '바다', 'NVDA', 'FY2026Q2')
        self.add_card(3, '바다', 'MSFT')
        self.add_card(4, '바다', 'MSFT', 'FY2026Q2')
        self.run_cmd(*self.ix)
        today = date(2026, 12, 30)
        db = search.database()
        self.addCleanup(db.close)
        corpus = retrieval.Corpus(search.rows(db), db)
        q = '엔비디아 지난 분기'
        for mode, result in search.find(db, corpus, q, today).items():
            self.assertEqual(result.rows[0].day, '2026-10-01', mode)
        for q, expected in [('Nvidia 지난 분기 바다', [2, 1, 1, 0]), ('Nvidia 2026년 10월 3일 바다', [1, 1, 1, 0])]:
            hints = filters.matches(corpus.docs, q, today)
            for mode, result in search.find(db, corpus, q, today).items():
                self.assertEqual([hints.get(r.doc, 0) for r in result.rows], expected, mode)

    def test_strong_text_beats_company_and_month(self):
        for n in range(1, 8):
            self.add_card(n, '바다', 'AAPL')
        self.write(self.ed / '2026-11-01.json', {'state': 'published', 'front': {'hot': [
            {'rank': 1, 'title': '우주', 'lead': 'MSFT', 'text': ['별빛 망원경 탐사선 발사체']}]}})
        self.run_cmd(*self.ix)
        q = '애플 2026년 10월 별빛 망원경 탐사선 발사체'
        self.assertIn('1. 2026-11-01', self.run_cmd('ask', q))
        qa = self.root / 'qa.json'
        self.write(qa, {q: ['brief:2026-11-01:1']})
        out = self.run_cmd('eval', '--questions', str(qa))
        for label in ('뜻 1/1', '낱말 1/1', '섞기 1/1'):
            self.assertIn(label, out)

    def test_last_quarter_across_fiscal_years(self):
        current = sources.Piece('card:a', 0, '2026-11-03', '', '', 'MSFT', 'FY2027Q3', '', '')
        old = current._replace(doc='card:b', day='2025-11-03', quarter='FY2026Q3')
        docs = {r.doc: r for r in (current, old)}
        today = date(2026, 12, 30)
        self.assertEqual(filters.matches(docs, '지난 분기', today), {current.doc: 1})
        self.assertEqual(filters.matches(docs, 'FY2026Q3', today), {old.doc: 1})

    def test_eval_misses(self):
        for n in range(1, 8):
            self.add_card(n, '바다')
        self.run_cmd(*self.ix)
        qa = self.root / 'qa.json'
        self.write(qa, {'바다': ['card:2026-10-01-ABC'], '겨울': ['card:missing']})
        for flags in (['--words-ledger', str(self.root / 'ledger')], [], ['--pick']):
            before = len(self.gate.seen)
            out = self.run_cmd('eval', '--questions', str(qa), *flags)
            self.assertEqual(len(self.gate.seen) - before, 0 if '--words-ledger' in flags else 2)
            for label in ('후보 안 정답 1/2', '후보에 없음 1', '색인에 없는 정답 글',
                          '고르기 놓침 1' if '--pick' in flags else '상위 5개 밖 1'):
                self.assertIn(label, out)
            self.assertNotIn('(다)', out)
        self.assertEqual(len(self.gate.requests), 2)

    def test_eval_pick_changes_top_five_only(self):
        for n in range(1, 7):
            self.add_card(n, '바다')
        self.run_cmd(*self.ix)
        qa = self.root / 'qa.json'
        self.write(qa, {'바다': ['card:2026-10-01-ABC']})
        self.gate.reply = '{"ids":[6,1,2,3,4]}'
        out = self.run_cmd('eval', '--questions', str(qa), '--pick')
        for label in ('섞기 0/1', '고르기 1/1', '후보 안 정답 1/1', '고르기 놓침 0'):
            self.assertIn(label, out)
        self.gate.fail_at = len(self.gate.seen) + 1
        out = self.run_cmd('eval', '--questions', str(qa))
        for label in ('낱말 0/1', '뜻 미측정', '섞기 미측정', '미측정 1건', '후보에 없음 0', '상위 5개 밖 0'):
            self.assertIn(label, out)

    def test_union_and_budget(self):
        rows = [sources.Piece(str(i), 0, '2026-11-03', '제목' * 40, '', '', '', '', '가을 ' * 106)
                for i in range(50)]
        found = retrieval.merge(rows[:25], rows[25:])
        self.assertEqual(len(found), 50)
        snippets = retrieval.excerpts('가을', found)
        self.assertLessEqual(sum(len(title) + len(body) for _, _, title, body in snippets), 2400)
        merged = retrieval.merge(rows[:25], rows[24:49])
        self.assertEqual(len(merged), 49)
        self.assertEqual(merged[0], rows[24])

    def test_candidate_miss_and_charged_fallback(self):
        for n in range(1, 31):
            self.add_card(n, '공통 본문')
        self.run_cmd(*self.ix)
        qa = self.root / 'qa.json'
        self.write(qa, {'공통': ['card:2026-10-01-ABC']})
        self.gate.reply = '{"ids":[1,2,3,4,99]}'
        out = self.run_cmd('eval', '--questions', str(qa), '--pick')
        self.assertEqual(len(json.loads(self.gate.requests[-1]['input'])[1]), 25)
        for label in ('후보 안 정답 0/1', '후보에 없음 1', '고르기 대체 1건', '0.00896020달러'):
            self.assertIn(label, out)
        self.assertNotIn('사용량 누락', out)

    def test_private_state_and_word_score(self):
        with patch.dict(os.environ, SEARCH_STATE=str(sources.CORE / 'search')):
            with self.assertRaisesRegex(ValueError, '저장소 밖'):
                self.run_cmd(*self.ix)
        corpus = retrieval.Corpus(sources.Piece(d, 0, '', '', '', '', '', '', s)
                                  for d, s in zip('abc', ['기차 여행', '가을 하늘', '가을 여행']))
        result = corpus.bm25('기차로 여행할까', {})
        self.assertEqual(measure.rank(result, ['b', 'a']), 1)
        self.assertEqual(measure.rank(result, ['c']), 2)
        self.assertIsNone(measure.rank(result, ['b']))


if __name__ == '__main__':
    unittest.main()
