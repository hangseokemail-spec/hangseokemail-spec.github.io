#!/usr/bin/env python3
"""야후가 비거나 막힐 때 yf_est.run이 다음 길과 지난 값으로 채우는지. python3 core/data/test_est_backup.py"""
import datetime as dt
import json
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import est_backup as B  # noqa: E402
import yf_est as Y  # noqa: E402

FULL = {'eps_trend': {'+1y': {'current': 5.0, '30daysAgo': 4.0}}, 'eps_revisions': {}, 'earnings_estimate': {'+1y': {'avg': 5.0, 'growth': .1}}, 'revenue_estimate': {}, 'price_targets': {'mean': 90.0}}
NONE = {'eps_trend': {}, 'eps_revisions': {}, 'earnings_estimate': {}}


def day(n):
    return (Y.now_kst() - dt.timedelta(days=n)).strftime('%Y-%m-%d')


class T(unittest.TestCase):
    def go(self, one, syms, av=({}, None), fv=({}, None), old=None, which='main'):
        with tempfile.TemporaryDirectory() as hub:
            os.makedirs(os.path.join(hub, 'core', 'data'))
            p = os.path.join(hub, 'core', 'data', 'yf_est.json' if which == 'main' else 'yf_est_sp500.json')
            json.dump({'data': old or {}}, open(p, 'w'))
            self.logged = {}
            with mock.patch.dict(sys.modules, {'yfinance': types.ModuleType('yfinance'), 'surp2': mock.MagicMock()}), \
                    mock.patch.object(Y, 'one', one), mock.patch.object(Y, 'top100', lambda: []), \
                    mock.patch.object(Y, 'pool_px', lambda s: {t: (100.0, '2026-12-24') for t in s}), \
                    mock.patch.object(Y, 'hist', lambda h, d, at=None: self.logged.update({t: Y.hist_vals(r) for t, r in d.items()}) or {}), \
                    mock.patch.object(B, 'av', lambda s, **k: ({t: v for t, v in av[0].items() if t in s}, av[1])), \
                    mock.patch.object(B, 'finviz', lambda s, **k: ({t: v for t, v in fv[0].items() if t in s}, fv[1])):
                Y.run(hub, gap=0, tickers=syms, which=which)
            return json.load(open(p))

    def test_blank_goes_to_next(self):
        av = {'B': json.loads(json.dumps(dict(FULL, price_targets={}, src='av')))}
        d = self.go(lambda yf, t: json.loads(json.dumps(FULL if t == 'A' else NONE)), ['A', 'B', 'C'], (av, None), ({'B': {'tgt': 120.0}, 'C': {'fpe': 9.0, 'tgt': 50.0}}, None))
        self.assertEqual((d['count'], d['fail'], d['data']['B']['src'], d['data']['C']['src']), (3, [], 'av', 'finviz'))
        self.assertEqual((d['data']['B']['derived']['fpe'], d['data']['B']['derived']['tgt']), (20.0, 120.0))
        self.assertNotIn('tgt', self.logged['B'])      # 다른 회사가 모은 목표가는 이력에 잇지 않는다
        self.assertEqual(self.logged['C'], {})

    def test_yahoo_blocked_keeps_last(self):
        def one(yf, t):
            if t == 'A':
                return json.loads(json.dumps(FULL))
            raise RuntimeError('429 Too Many')
        old = {'B': dict(FULL, got=day(2)), 'C': dict(FULL, got=day(9)), 'D': dict(FULL, got=day(1))}
        d = self.go(one, ['A', 'B', 'C', 'D', 'E'], ({}, '하루 한도'), ({'B': {'fpe': 1.0}, 'C': {'fpe': 2.0}}, None), old)
        self.assertEqual(sorted(d['data']), ['A', 'B', 'C', 'D'])
        self.assertTrue(d['data']['B']['carried'] and d['data']['B']['got'] == day(2))      # 닷새 안의 온전한 값이 앞선다
        self.assertEqual((d['data']['C']['src'], d['count'], d['carried'], d['next']['av']), ('finviz', 2, 2, [0, '하루 한도']))
        self.assertEqual(sorted(self.logged), ['A', 'C'])      # 이어 둔 값은 장부에 다시 쓰지 않는다

    def test_next_broken(self):
        with mock.patch.object(Y, 'fill', side_effect=KeyError('x')):
            d = self.go(lambda yf, t: json.loads(json.dumps(FULL if t == 'A' else NONE)), ['A', 'B'])
        self.assertEqual((list(d['data']), d['next']), (['A'], {'err': 'KeyError'}))

    def test_twin_and_sp500(self):
        asked = []
        d = self.go(lambda yf, t: asked.append(t) or json.loads(json.dumps(FULL)), ['FOX', 'OPENAI'], which='sp500')
        self.assertEqual(asked[0], 'FOXA')
        self.assertNotIn('tgt', d['data']['FOX']['derived'])
        self.assertEqual(d['data']['FOX']['derived']['fpe'], 20.0)


if __name__ == '__main__':
    unittest.main()
