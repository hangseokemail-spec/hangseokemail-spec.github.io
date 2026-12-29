"""예산판의 묶음 상한, 키 수 조건, 오퍼스 유지(12/29 금융 계획). 돈도 네트워크도 쓰지 않는다: python3 core/tools/test_api_group.py"""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claude_api as CA  # noqa: E402

JAN = dt.datetime(2027, 1, 1, 9, 30, tzinfo=CA.KST)


class T(unittest.TestCase):
    def go(self, bucket, spent, keys):
        rows = [{'bucket': b, 'usd': u, 'key': 'A'} for b, u in spent]
        with mock.patch.object(CA, 'rows', lambda month=None: rows), mock.patch.object(CA, 'live_keys', lambda: keys), \
                mock.patch.object(CA, 'now', lambda: JAN), mock.patch.object(CA, '_letter', lambda *a: None), \
                mock.patch.object(CA, 'spent', lambda month=None: {'A': 90.0, 'B': 0.0, 'total': 90.0}):
            return CA.plan_call('judge', bucket)[0]

    def test_opus_kept_on_first_day(self):
        self.assertEqual(self.go('firm_about', [('firm_about', 20)], 1), CA.tier('judge'))
        self.assertEqual(self.go('weekly_draft', [], 1), CA.tier('work'))   # 다른 칸은 앞처럼 낮아짐

    def test_group_cap(self):
        full = [('firm_about', 39), ('earnings', 50), ('fin_daily', 32)]
        with self.assertRaises(CA.BudgetStop):
            self.go('fin_daily', full, 1)
        self.assertEqual(self.go('fin_daily', full, 2), CA.tier('judge'))

    def test_past_calls_need_two_keys(self):
        with self.assertRaises(CA.BudgetStop):
            self.go('fin_calls_past', [], 1)
        self.assertEqual(self.go('fin_calls_past', [], 2), CA.tier('judge'))

    def test_live_keys_reads_until(self):
        with mock.patch.object(CA, 'now', lambda: JAN):
            CA.budget()
            self.assertIn(CA.live_keys(), (0, 1, 2))


if __name__ == '__main__':
    unittest.main()
