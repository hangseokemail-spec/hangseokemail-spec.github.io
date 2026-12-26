"""흔적 모으기 시험 — python3 core/future/test_trace.py"""
import datetime as dt
import json
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trace_future as T  # noqa: E402

D = dt.date(2026, 12, 23)


def put(L, p, obj):
    p = os.path.join(L, p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)


class Trace(unittest.TestCase):
    def ledger(self):
        L = tempfile.mkdtemp()
        card = lambda i, t: {'event_id': i, 'type': 'event', 'claim': t, 'nums': [{'what': '설비', 'v': 57, 'u': 'GW', 'date': '2026-12'}], 'src': [{'name': '시험'}]}
        put(L, 'digest/day/2026-12-23/am.json', {'cards': [
            card('a', '미국 전력망 배터리 설비가 57GW로 늘었다'), card('b', '이란 무인기가 유조선을 공격했다'),
            card('c', '육군이 드론 계약을 두 배로 늘렸다'), card('d', '전자 가격표의 미국 매장 보급률은 9%다'), card('e', '분기 매출이 9% 늘었다')]})
        put(L, 'digest/day/2026-12-01/am.json', {'cards': [card('old', '전력망 배터리가 늘었다')]})
        put(L, 'radar/cards_api/2026-12-20-X.json', {'key': '2026-12-20-X', 'ticker': 'X', 'call_date': '2026-12-20', 'made_at': '2026-12-21T09:00',
                                                     'facts': [{'id': 'f1', 'ko': '대형 배터리 주문이 늘었다'}, {'id': 'f2', 'ko': 'PROCESSES를 고쳤다'}]})
        return L

    def test_collect_once(self):
        L = self.ledger()
        self.assertEqual(T.collect(L, '2026-12-20', D), (7, 3, 1))     # 오래된 카드는 안 읽고, 공격 소식의 무인기는 빠짐
        self.assertEqual(T.collect(L, '2026-12-20', D), (7, 0, 0))     # 두 번 돌아도 겹쳐 쌓지 않음
        got = {(r['key'], r['piece']) for r in T.rows(os.path.join(L, 'future/traces.jsonl'))}
        self.assertEqual(got, {('a', 'grid-battery'), ('call:2026-12-20-X:f1', 'grid-battery'), ('c', 'drone')})
        self.assertEqual([r['share'] for r in T.rows(os.path.join(L, 'future/found.jsonl'))], [[9.0]])

    def test_week_counts_by_source(self):
        L = self.ledger()
        T.collect(L, '2026-12-20', D)
        w = T.week(L, D)
        self.assertEqual((w['from'], w['week']), ('2026-12-20', '2026-12-26'))
        p = {x['id']: x for x in w['pieces']}
        self.assertEqual((p['grid-battery']['n'], p['grid-battery']['roots']), (2, ['소식', '어닝콜']))
        self.assertEqual(p['mrd']['n'], 0)
        self.assertFalse(p['mrd']['due'])

    def test_share_needs_its_own_word(self):
        self.assertEqual(T.share_in('도입률은 5.4%이고 매출은 12% 늘었다'), [5.4])
        self.assertEqual(T.share_in('고객의 12%가 쓰고 있다'), [12.0])
        self.assertEqual(T.share_in('기업의 매출이 12% 늘었다'), [])
        self.assertEqual(T.share_in('고객 가구 가운데 유료 구독이 1월 2.7%에서 11월 6.1%로 늘었다'), [2.7, 6.1])
        self.assertEqual(T.share_in('AI를 쓰는 기업 비율은 9%다'), [9.0])
        self.assertEqual(T.share_in('기업 가운데 구독 매출이 큰 곳은 이익이 줄었고 주가가 크게 내려 연초보다 12% 낮다'), [])

    def test_map(self):
        ps = T.pieces()
        self.assertEqual(len({p['id'] for p in ps}), 18)
        for p in ps:
            dt.date.fromisoformat(p['check'])
            self.assertTrue(p['of'] and p['wrong'] and p['keys'])
            self.assertEqual(p['kind'] == '조각', p['p20'] is not None)

    def test_day_share(self):
        r = lambda k, root, day='2026-12-20', nums=(): {'key': k, 'piece': 'mrd', 'day': day, 'root': root, 'nums': list(nums)}
        rs = [r('a', '소식'), r('b', '소식'), r('c', '소식', nums=['9%']), r('d', '소식'), r('e', '어닝콜'), r('f', '소식', '2026-12-21')]
        got, cut = T.share(rs)
        self.assertEqual(([x['key'] for x in got], cut), (['a', 'c', 'e', 'f'], 2))     # 종류가 다른 e와 숫자가 적힌 c가 먼저, 다른 날은 따로
        self.assertEqual(T.share(rs[::-1])[0], got)                                      # 적힌 차례가 바뀌어도 같다
        self.assertEqual(T.share([]), ([], 0))

    def test_week_stays(self):
        # 하루 몫은 글의 날짜마다 한 번. 나중에 받은 글이 지난주 수를 바꾸지 않는다
        L = self.ledger()
        r = lambda i, day, added, piece='mrd': {'key': f'k{i}', 'piece': piece, 'day': day, 'root': '공개 원천', 'added': added, 'text': 'x', 'src': 's', 'nums': [], 'url': 'u'}
        p = os.path.join(L, 'future/public.jsonl')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        T.append(p, [r(i, '2026-12-19', '2026-12-19') for i in range(3)] + [r(i, '2026-12-19', '2026-12-20') for i in range(3, 6)])
        at = lambda d: next((x['n'], x['cut']) for x in T.week(L, d)['pieces'] if x['id'] == 'mrd')
        a = at(dt.date(2026, 12, 19)), at(dt.date(2026, 12, 26))
        self.assertEqual(a, ((3, 0), (0, 3)))
        T.append(p, [r(9, '2026-12-19', '2026-12-27')])
        self.assertEqual((at(dt.date(2026, 12, 19)), at(dt.date(2026, 12, 26))), a)

    def test_public_kept_apart(self):
        L = self.ledger()
        T.collect(L, '2026-12-20', D)
        old = T.rows(os.path.join(L, 'future/traces.jsonl'))
        one = {'key': 'pub:1', 'day': '2026-12-22', 'root': '공개 원천', 'src': '시험', 'text': 't', 'nums': [], 'piece': 'mrd'}
        rd = lambda since: ([one], {'x': {'ok': True}, 'y': {'ok': False, 'why': '막힘'}})
        self.assertEqual(len(T.public(L, '2026-12-20', D, rd)[0]), 1)
        self.assertEqual(len(T.public(L, '2026-12-20', D, rd)[0]), 0)
        self.assertEqual(T.rows(os.path.join(L, 'future/traces.jsonl')), old)     # 추천 쪽이 읽는 파일은 그대로
        p = {x['id']: x for x in T.week(L, D)['pieces']}
        self.assertEqual((p['mrd']['n'], p['mrd']['roots'], p['mrd']['cut']), (1, ['공개 원천'], 0))

    def test_task_once(self):
        hub = tempfile.mkdtemp()
        os.makedirs(os.path.join(hub, 'core'))
        os.symlink(os.path.join(T.HUB, 'core', 'wealth'), os.path.join(hub, 'core', 'wealth'))
        self.assertTrue(T.task(hub, {'week': '2026-12-26'}))
        self.assertIsNone(T.task(hub, {'week': '2026-12-26'}))


if __name__ == '__main__':
    unittest.main(verbosity=1)
