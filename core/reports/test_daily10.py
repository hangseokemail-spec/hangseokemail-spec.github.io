#!/usr/bin/env python3
"""daily10.py 10판 시험 — 네트워크와 AI 없이. python3 core/reports/test_daily10.py"""
import asyncio, os, sys, tempfile, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import daily10 as P, naver_pdf as N  # noqa: E402


def cand(i, trace=2, gap=1, by='astra', **k):
    return {'key': f'industry/{i}', 'same': f's{i}', 'title': f'글로벌 산업 {i}', 'broker': f'{chr(0xac00 + i * 30)}{i}증권', 'pages': 40, 'us': 30,
            'axis': 'other', 'date': P.TODAY, 'screen': {'by': by, 'ok': True, 'depth': 3, 'trace': trace, 'gap': gap}, **k}


class T(unittest.TestCase):
    def setUp(self):
        P.DROPS.clear()

    def test_pdf_link_on_page(self):
        pg = types.SimpleNamespace(evaluate=lambda js: asyncio.sleep(0, ['https://x/a.pdf?v=1']))
        self.assertEqual(asyncio.run(N.pdf_of(pg, ['https://x/list'])), 'https://x/a.pdf?v=1')   # 12/20 뒤의 화면
        self.assertEqual(asyncio.run(N.pdf_of(None, ['https://x/b.pdf'])), 'https://x/b.pdf')      # 그 전의 화면
        self.assertIsNone(asyncio.run(N.pdf_of(None, [])))

    def test_five_then_only_clear_ones(self):
        self.assertEqual(len(P.choose([cand(i) for i in range(12)], 7)), 5)             # 합 3점이면 다섯 편까지
        self.assertEqual(len(P.choose([cand(i, 3, 2) for i in range(12)], 7)), 7)       # 뚜렷하면 일곱 편
        self.assertEqual(len(P.choose([cand(0)], 7)), 1)                                # 모자라면 덜 고름

    def test_day_total_across_runs(self):
        self.assertEqual(len(P.choose([cand(i) for i in range(12)], 4, had=3)), 2)       # 앞 회차 3편 + 2편 = 다섯 편
        self.assertEqual(len(P.choose([cand(i, None, None, by='code') for i in range(9)], 5, had=2)), P.CODE_ONLY_MAX - 2)

    def test_goal_beats_length(self):
        a, b = cand(1, 0, 2, pages=150, us=80), cand(2, 3, 3, pages=25, us=20)
        self.assertEqual(P.choose([a, b], 7)[0]['key'], b['key'])

    def test_code_only_is_capped(self):
        self.assertEqual(len(P.choose([cand(i, None, None, by='code') for i in range(9)], 7)), P.CODE_ONLY_MAX)

    def test_verdict(self):
        j = {'focus': 'global', 'us_share': 60, 'kr_share': 10, 'depth': 4, 'trace': 0, 'gap': 1, 'why': '전망뿐'}
        v = P.verdict(j, {}, 'astra')
        self.assertFalse(v['ok'])
        self.assertIn('전망뿐', v['why'])
        self.assertTrue(P.verdict({**j, 'trace': 2}, {}, 'astra')['ok'])
        self.assertFalse(P.verdict({**j, 'trace': 3, 'kr_share': 70}, {}, 'astra')['ok'])

    def test_real_answers(self):
        """12/29 아스트라가 지난 한 주의 리포트 열 편에 준 답(초점, 한국 비중, 흔적, 새 시각) → 셋만 남는다."""
        ans = [('kr', 60, 2, 2), ('global', 35, 0, 1), ('kr', 60, 3, 2), ('global', 20, 1, 2), ('kr', 100, 0, 0), ('kr', 95, 3, 3), ('kr', 90, 1, 2),
               ('global', 10, 3, 2), ('global', 0, 2, 2), ('kr', 70, 1, 0)]
        ok = [i for i, (f, k, t, g) in enumerate(ans) if P.verdict({'focus': f, 'us_share': 5, 'kr_share': k, 'trace': t, 'gap': g}, {}, 'astra')['ok']]
        self.assertEqual(ok, [3, 7, 8])

    def test_batches_and_missing_answer(self):
        cs = [{'key': str(i), 'title': 't', 'global': True, '_head': 'x' * 4000} for i in range(10)]
        sizes = []

        def ask(p):
            sizes.append(len(p.encode()))
            return {'items': [{'n': 1, 'focus': 'us', 'trace': 2, 'gap': 1}, {'n': 99, 'focus': 'us'}]}
        self.assertEqual(sorted(P.screen_batch(cs, ask)), ['0', '8'])
        self.assertLess(max(sizes), 120_000)
        self.assertEqual(P.screen_batch(cs, lambda p: 1 / 0), {})

    def test_old_verdict_is_judged_again(self):
        self.assertFalse(P.judged({'screen': {'by': 'work', 'ok': True}}))
        self.assertFalse(P.judged({'screen': {'by': 'code', 'ok': True}}))
        self.assertTrue(P.judged(cand(1)))

    def naver(self, rows, urls, seen):
        k = types.ModuleType('keep')

        async def scan(cat, *a):
            return rows if cat == 'industry' else []

        async def pdf_urls(rs):
            return urls
        k.scan, k.pdf_urls = scan, pdf_urls
        sys.modules['keep'], old = k, sys.modules.get('keep')
        self.addCleanup(lambda: sys.modules.pop('keep') if old is None else sys.modules.update(keep=old))
        P.fetch, f = (lambda u: b'%PDF'), P.fetch
        self.addCleanup(lambda: setattr(P, 'fetch', f))
        st = {'seen': seen, 'picked': {}, 'pool': {}}
        with tempfile.TemporaryDirectory() as tmp:
            return P.from_naver(st, 2, tmp), st

    def test_naver_retry_drop_and_alarm(self):
        row = lambda i, t: {'nid': i, 'title': t, 'brokerName': '가', 'writeDate': P.TODAY}
        rows = [row(1, 'AI 데이터센터 전력'), row(2, '모닝 브리프 Daily'), row(3, '글로벌 로봇')]
        out, st = self.naver(rows, {'1': 'https://x/1.pdf'}, {'industry/1': {'at': 'x', 'why': 'PDF 없음'}})
        self.assertEqual([r['nid'] for r in out], ['1'])                    # 원문이 없다고 묻혔던 것을 다시 받음
        self.assertEqual({k: v['why'] for k, v in P.DROPS.items()}, {'industry/2': '정기물', 'industry/3': 'PDF 없음'})
        self.assertNotIn('naver_dead', st)
        _, st = self.naver([row(i, '글로벌') for i in range(12)], {}, {})
        self.assertEqual(st['naver_dead']['tried'], 12)                     # 하나도 못 받으면 알림


if __name__ == '__main__':
    unittest.main()
