#!/usr/bin/env python3
"""겹침 검사(dup_check.py)와 함께 쓰는 자리(core/data/once.py) 시험: python3 core/tools/test_dup_check.py"""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'data'), os.path.join(HERE, '..', 'earnings')]
import collect  # noqa: E402
import dup_check  # noqa: E402
import feed_sec  # noqa: E402
import filings_pull  # noqa: E402
import ledger  # noqa: E402
import macro_us  # noqa: E402
import once  # noqa: E402


class Once(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.was = {k: os.environ.pop(k, None) for k in ('SEOKS_DATA_DIR', 'RUNNER_ROOT')}
        os.environ['SEOKS_DATA_DIR'] = self.tmp.name
        self.calls = 0

    def tearDown(self):
        os.environ.pop('SEOKS_DATA_DIR', None)
        os.environ.update({k: v for k, v in self.was.items() if v is not None})
        self.tmp.cleanup()

    def body(self):
        self.calls += 1
        return f'{self.calls}'.encode()

    def test_second_reader_does_not_call(self):
        self.assertEqual([once.fetch('https://a.b/x', self.body, 60) for _ in range(2)], [b'1', b'1'])

    def test_old_body_is_fetched_again(self):
        once.fetch('https://a.b/x', self.body, 60)
        p = once._path('https://a.b/x')
        os.utime(p, (time.time() - 90,) * 2)
        self.assertEqual(once.fetch('https://a.b/x', self.body, 60), b'2')

    def test_broken_file_is_fetched_again(self):
        once.fetch('https://a.b/x', self.body, 60)
        with open(once._path('https://a.b/x'), 'wb') as f:
            f.write(b'broken')
        self.assertEqual(once.fetch('https://a.b/x', self.body, 60), b'2')

    def test_address_with_key_is_never_stored(self):
        once.fetch('https://a.b/x?api_key=1', self.body, 60)
        self.assertFalse(os.path.exists(once.root()))

    def test_works_without_server_folder(self):
        os.environ.pop('SEOKS_DATA_DIR')
        self.assertEqual([once.fetch('https://a.b/x', self.body, 60) for _ in range(2)], [b'1', b'2'])

    def test_three_sec_jobs_share_one_filing_list(self):
        body = lambda *a, **k: (self.body(), b'{"name": "A"}')[1]  # noqa: E731
        url = 'https://data.sec.gov/submissions/CIK0000000001.json'
        with mock.patch.object(filings_pull, 'get', body), mock.patch.object(feed_sec.feed, 'get', body), \
                mock.patch.object(collect, 'http_json', lambda *a: (json.loads(body()), None)):
            got = [filings_pull.shared(url, 600), feed_sec.sec(url, 600), collect.sec_json(url, 3600)[0]]
        self.assertEqual((got, self.calls), ([{'name': 'A'}] * 3, 1))

    def test_fred_value_comes_from_ledger_only_when_long_and_fresh(self):
        today = macro_us.now_kst().date()
        day = lambda n: (today - macro_us.dt.timedelta(days=n)).isoformat()  # noqa: E731
        real, macro_us.fred = macro_us.fred, lambda sid, since: 'direct'
        try:
            self.assertEqual(macro_us.fred_pool('X', day(30)), 'direct')
            ledger.put_series('fred:X', [{'date': day(n), 'value': str(n), 'known_at': day(n)} for n in (30, 9)])
            self.assertEqual(macro_us.fred_pool('X', day(30)), 'direct')
            ledger.put_series('fred:X', [{'date': day(1), 'value': '1', 'known_at': day(1)}])
            self.assertEqual(macro_us.fred_pool('X', day(30)), [(day(30), 30.0), (day(9), 9.0), (day(1), 1.0)])
        finally:
            macro_us.fred = real


class DupCheck(unittest.TestCase):
    jobs = [{'name': 'a', 'cmd': ['python3 core/data/macro_us.py all']}, {'name': 'b', 'enabled': False, 'cmd': ['python3 core/data/macro_free.py odds']}]

    def test_undeclared_overlap_is_found_before_turning_on(self):
        empty = {'addresses': {}, 'pairs': [{'jobs': ['a', 'b'], 'what': '', 'do': ''}]}
        self.assertEqual(dup_check.check(self.jobs, empty), ([], []))
        found, pairs = dup_check.check(self.jobs, empty, {'b'})
        self.assertIn('api.elections.kalshi.com/trade-api/v2', [f[0] for f in found])
        self.assertEqual(len(pairs), 1)

    def test_running_jobs_are_clean(self):
        jobs = json.loads(dup_check.read('core/runner/jobs.json'))['jobs']
        found, _ = dup_check.check(jobs, json.loads(dup_check.read('core/data/owners.json')))
        self.assertEqual([f[0] for f in found], [])


if __name__ == '__main__':
    unittest.main()
