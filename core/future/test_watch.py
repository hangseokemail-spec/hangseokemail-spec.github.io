"""침투율 추적 시험 — python3 core/future/test_watch.py"""
import copy
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trace_future as T  # noqa: E402
import watch as W  # noqa: E402

F = {'id': 'truck', 'name': '무인 트럭', 'of': '미국 장거리 화물 거리', 'why_of': '운임이 거리를 따라간다', 'lo': 0.1, 'hi': 1.5, 'methods': [{}, {}], 'prev': 0.0,
     'stage': '넘어가는 중', 'signs': dict.fromkeys(W.SIGNS), 'next': [{'date': '2027-02-10', 'what': '분기 주주 편지'}], 'drop': '대수가 줄면', 'keys': ['무인 트럭'], 'axis': 'machine',
     'firms': [{'t': 'X', 'name': '가', 'sp500': False, 'mcap_b': 8, 'mcap_at': '2026-12-24', 'share': 100, 'against': '현금', 'core': True, 'x10': '매출 100억', 'cap': {'px': 12.5, 'why': '5년 뒤 매출 100억의 3배'},
                'buy': [{'what': '200대', 'by': '2027-02-28', 'src': '주주 편지'}]}]}


def ledger(*fs):
    L = tempfile.mkdtemp()
    os.makedirs(os.path.join(L, 'future/watch'))
    with open(os.path.join(L, 'future/watch/watch.json'), 'w', encoding='utf-8') as f:
        json.dump({'fields': list(fs)}, f, ensure_ascii=False)
    return L


class Watch(unittest.TestCase):
    def test_check(self):
        self.assertEqual(W.check({'fields': [F]}), [])
        for path, v in ((('lo',), 3), (('stage',), '?'), (('methods',), [{}]), (('next',), []), (('signs',), {}), (('firms', 0, 'buy', 0, 'by'), '봄'), (('firms', 0, 'x10'), ''),
                        (('axis',), '바다'), (('axis',), None), (('firms', 0, 'cap'), None), (('firms', 0, 'cap'), 12.5), (('firms', 0, 'cap', 'px'), 0), (('firms', 0, 'cap', 'px'), '12'), (('firms', 0, 'cap', 'why'), '')):
            g = copy.deepcopy(F)
            o = g
            for k in path[:-1]:
                o = o[k]
            o[path[-1]] = v
            self.assertTrue(W.check({'fields': [g]}), path)
        self.assertTrue(W.check({'fields': [F, F]}))
        self.assertTrue(W.check({'fields': [{k: v for k, v in F.items() if k != 'axis'}]}))
        self.assertEqual(W.check({'fields': [{**F, 'axis': '없음'}]}), [])
        far = {k: v for k, v in F['firms'][0].items() if k not in ('core', 'cap', 'buy', 'x10')}      # 가까이 볼 회사가 아니면 상한이 없어도 된다
        self.assertEqual(W.check({'fields': [{**F, 'firms': [far]}]}), [])

    def test_due(self):
        d, day = {'fields': [F]}, dt.date(2027, 2, 9)
        self.assertEqual([x['kind'] for x in W.due(d, now=day)], ['침투율'])
        self.assertEqual(W.due(d, [{'id': 'truck', 'date': '2027-02-11'}], now=day), [])          # 확인일 뒤에 쟀으면 빠짐
        self.assertEqual(len(W.due(d, [{'id': 'truck', 'date': '2027-01-11'}], now=day)), 1)      # 그 전에 잰 것은 치지 않음
        self.assertEqual([x['kind'] for x in W.due(d, now=dt.date(2027, 3, 1))], ['침투율', '살 신호'])

    def test_log(self):
        L = ledger(F)
        run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, 'watch.py'), 'log', '--ledger', L, *a], capture_output=True).returncode
        self.assertEqual(run('--id', 'truck', '--lo', '1', '--hi', '2', '--date', '2027-02-11', '--src', 'u'), 0)
        self.assertNotEqual(run('--id', 'truck', '--lo', '3', '--hi', '2', '--date', '2027-02-11', '--src', 'u'), 0)
        self.assertNotEqual(run('--id', 'no', '--lo', '1', '--hi', '2', '--date', '2027-02-11', '--src', 'u'), 0)
        self.assertEqual([r['hi'] for r in W.logs(L)], [2.0])

    def test_traces(self):
        L = ledger(F, {**F, 'id': 'mrd', 'map': True})
        os.makedirs(os.path.join(L, 'radar/cards_api'))
        with open(os.path.join(L, 'radar/cards_api/2026-12-20-X.json'), 'w', encoding='utf-8') as f:
            json.dump({'key': 'x', 'ticker': 'X', 'call_date': '2026-12-20', 'made_at': '2026-12-21', 'facts': [{'id': 'f1', 'ko': '무인 트럭이 늘었다'}]}, f)
        day = dt.date(2026, 12, 23)
        self.assertEqual(T.collect(L, '2026-12-20', day), (1, 1, 0))
        w = T.week(L, day)
        self.assertEqual((len(w['pieces']), w['pieces'][-1]['id'], w['pieces'][-1]['n']), (19, 'truck', 1))
        self.assertEqual(w['watch'], [])
        self.assertEqual(len(T.week(L, dt.date(2027, 2, 9))['watch']), 2)     # 토요일부터 이레 앞까지
        self.assertEqual(len(T.week(tempfile.mkdtemp(), day)['pieces']), 18)     # 목록이 없어도 원래 일은 그대로


if __name__ == '__main__':
    unittest.main(verbosity=1)
