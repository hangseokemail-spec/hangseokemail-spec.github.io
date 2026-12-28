#!/usr/bin/env python3
"""python3 core/ops/normal/test_heal.py"""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check as K  # noqa: E402
import heal as H  # noqa: E402

T0 = dt.datetime(2026, 12, 29, 10, 0, tzinfo=K.KST)
h = lambda n: T0 + dt.timedelta(hours=n)  # noqa: E731


class T(unittest.TestCase):
    def test_wakeable(self):
        self.assertTrue(H.wakeable({'name': 'yf-est', 'lane': 'signal'}))
        for j in (None, {'name': 'a', 'enabled': False}, {'name': 'brief-release'}, {'name': 'a', 'lane': 'codex'}, {'name': 'a', 'env_opt': ['ANTHROPIC_API_KEY']}):
            self.assertFalse(H.wakeable(j))

    def test_kick_limit(self):
        J, bad, st = {'a': {'name': 'a'}, 'off': {'name': 'off', 'enabled': False}}, {'a': 1, 'off': 1}, {}
        self.assertEqual([H.kick(J, bad, st, h(n)) for n in (0, 1, 2, 6, 24)], [['a'], [], ['a'], [], ['a']])

    def test_letter(self):
        st, bad = {}, [{'id': 'x', 'state': K.BAD, 'why': ''}, {'id': 'y', 'state': K.OK, 'why': ''}]
        self.assertEqual(H.lasting(bad, st, h(0)), [])
        self.assertEqual([r['id'] for r in H.lasting(bad, st, h(25))], ['x'])
        self.assertEqual([H.letter_due(i, st, h(n)) for i, n in (([], 0), (['x'], 1), (['x'], 30), (['x', 'z'], 31), (['x'], 60), (['x'], 110))],
                         [False, True, False, True, False, True])
        self.assertEqual((H.lasting([], st, h(30)), st['since']), ([], {}))      # 나으면 잊는다


if __name__ == '__main__':
    unittest.main()
