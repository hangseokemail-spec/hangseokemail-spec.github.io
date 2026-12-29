"""예산판의 묶음 상한, 키 수 조건, 오퍼스 유지(12/29 금융 계획). 돈도 네트워크도 쓰지 않는다: python3 core/tools/test_api_group.py"""
import copy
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

    def test_min_keys(self):
        b = copy.deepcopy(CA.budget())
        b['buckets_usd']['시험'] = {'cap': 9, 'tier': 'judge', 'group': 'fin', 'keep_tier': True, 'min_keys': 2}
        with mock.patch.object(CA, 'budget', lambda: b):
            with self.assertRaises(CA.BudgetStop):
                self.go('시험', [], 1)
            self.assertEqual(self.go('시험', [], 2), CA.tier('judge'))

    def test_live_keys_reads_until(self):
        with mock.patch.object(CA, 'now', lambda: JAN):
            CA.budget()
            self.assertIn(CA.live_keys(), (0, 1, 2))

    def test_ticket(self):
        import contextlib
        import io
        import json
        import tempfile
        msg = {'usage': {'input_tokens': 10, 'output_tokens': 5}, 'content': [{'type': 'text', 'text': '답'}]}
        state = {'s': 'in_progress'}

        def req(path, body=None, key_val='', timeout=0, method=None):
            return contextlib.nullcontext(io.BytesIO(json.dumps({'id': 'b1', 'processing_status': state['s'], 'results_url': 'http://x'}).encode()))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(CA, '_req', req), mock.patch.object(CA, '_env_keys', lambda: {'A': 'k'}), \
                mock.patch.object(CA, 'pick_key', lambda *a: ('A', 'k')), mock.patch.object(CA, 'plan_call', lambda m, b: (CA.tier('judge'), '')), \
                mock.patch.object(CA, '_write_row', lambda r: None):
            m = CA.Meter('시험', 't', ledger=False)
            m.alerts = False
            p = os.path.join(d, 't.json')
            self.assertTrue(CA.batch_submit(m, [('c1', 'l', 'judge', ['s'], ['b'], 100)], p, bucket='fin_daily'))
            self.assertIsNone(CA.batch_collect(m, p))
            state['s'] = 'ended'
            line = json.dumps({'custom_id': 'r0-c1', 'result': {'type': 'succeeded', 'message': msg}}).encode()
            with mock.patch.object(CA.urllib.request, 'urlopen', lambda *a, **k: contextlib.nullcontext(io.BytesIO(line))):
                self.assertEqual(CA.batch_collect(m, p), {'c1': '답'})


if __name__ == '__main__':
    unittest.main()
