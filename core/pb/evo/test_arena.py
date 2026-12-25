"""python3 -m unittest core/pb/evo/test_arena.py — 가짜 시세로 채점 규칙을 확인한다."""
import datetime as dt
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arena  # noqa: E402

COLS = ['t', 'px', 'f', 'c', 'fv', 'cv', 'a', 'v']
NAMES = [f'S{i:02d}' for i in range(40)]


def calendar(n):
    d, out = dt.date(2027, 1, 4), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(1)
    return out


def world(n, drift, seed=1):
    """drift(회사의 펀더멘털 점수, 차트 점수) → 하루 수익. 점수는 스무 날마다 새로 뽑는다"""
    rnd, cal = random.Random(seed), calendar(n)
    px, log, s = {t: {} for t in NAMES}, [], {}
    now = dict.fromkeys(NAMES, 100.0)
    for i, d in enumerate(cal):
        if i % 20 == 0:
            s = {t: (rnd.uniform(0, 100), rnd.uniform(0, 100)) for t in NAMES}
        for t in NAMES:
            now[t] *= 1 + drift(*s[t]) + rnd.gauss(0, .01)
            px[t][d] = now[t]
        log.append({'date': d, 'above': True, 'rough': False, 'bear': False, 'stress': .1 if i // 60 % 2 else .9, 'cols': COLS,
                    'rows': [[t, now[t], *s[t], 'buy', 'buy', 'buy', 0] for t in NAMES]})
    return cal, px, log


def pool(cal, **share):
    g = [{'id': k, 'split': 'one', 'target': 'low60', 'share': {'all': v}, 'born': cal[0], 'parents': []} for k, v in share.items()]
    return {'generation': 1, 'champion': g[0]['id'], 'champion_since': cal[0], 'genes': g}


class Arena(unittest.TestCase):
    def test_order(self):
        day = {'above': True, 'rough': False, 'bear': False, 'stress': 0, 'cols': COLS, 'rows': [['A', 1, 90, 10, '', '', 'buy', 0], ['B', 1, 20, 95, '', '', 'buy', 0], ['C', 1, 99, 99, '', '', 'wait', 0]]}
        self.assertEqual(arena.order(arena.CONTROLS[1], day)[1], ['A', 'B'])
        self.assertEqual(arena.order(arena.CONTROLS[2], day)[1], ['B', 'A'])
        q, _ = arena.order({'split': 'one', 'share': {'all': .3}}, day)
        self.assertAlmostEqual(q, .3)                      # 매크로 몫을 빼고 난 펀더멘털의 몫

    def test_outcome(self):
        cal = ['d0', 'd1', 'd2', 'd3', 'd4']
        r, low = arena.outcome({'d0': 50, 'd1': 100, 'd2': 70, 'd3': 110, 'd4': 120}, cal, 0, 2)
        self.assertAlmostEqual(r, .1), self.assertAlmostEqual(low, -.3)     # 그날이 아니라 다음 날 값에 산다
        self.assertAlmostEqual(arena.outcome({'d1': 100, 'd2': 40}, cal, 0, 3)[0], -.6)     # 시세가 끊기면 마지막 종가
        self.assertIsNone(arena.outcome({'d0': 50}, cal, 0, 2))

    def test_bought_counts_the_real_answer_apart(self):
        cal = calendar(300)
        px = {'A': {d: 100 + i for i, d in enumerate(cal)}, 'B': dict.fromkeys(cal, 50)}
        day = {'date': cal[0], 'm': 'wait', 'cols': ['t', 'a', 'ok', 'way', 'sa', 'w'], 'rows': [['A', 'buy', 1, 'split', 'hold', None], ['B', 'wait', 1, None, 'hold', 'moat']]}
        then = lambda *r, m='wait': {**day, 'date': cal[42], 'm': m, 'rows': [['A', *r]]}  # noqa: E731
        x = arena.bought([day, then('wait', 0, None, 'hold', 'price')], px.get, cal[:310])
        for r, m in ((('avoid', 0, None, 'hold', None), 'wait'), (('wait', 0, None, 'hold', 'quality'), 'wait'), (('wait', 1, None, 'hold', 'moat'), 'wait'), (('buy', 1, 'once', 'trim', None), 'wait'), (('buy', 1, 'once', 'hold', None), 'avoid')):
            stop = arena.bought([day, then(*r, m=m)], px.get, cal)
            self.assertAlmostEqual(stop['split']['way'], round(252 / 101 / 2, 4))      # 멈추면 절반만 산 채로 끝난다
        self.assertEqual((x['days'], x['split']['n']), (1, 1))
        self.assertAlmostEqual(x['r60'], round(60 / 101, 4)), self.assertAlmostEqual(x['over'], round(30 / 101, 4))
        self.assertAlmostEqual(x['split']['once'], round(252 / 101, 4))
        self.assertAlmostEqual(x['split']['way'], round((252 / 101 + 210 / 143) / 2, 4))      # 나머지 절반은 42거래일 뒤 값에 산다
        self.assertEqual(arena.bought([day], px.get, cal[:30])['n'], 0)

    def test_missing_price_is_not_replaced(self):
        cal, px, log = world(70, lambda f, c: 0)
        g = {'id': 'x', 'split': 'one', 'target': 'low60', 'share': {'all': 1}, 'born': cal[0], 'parents': []}
        first = arena.order(g, log[0])[1]
        for t in first[1:arena.TOP + 1]:                    # 위에서 1등만 두 배가 되고 나머지는 제자리. 11등도 제자리
            px[t] = dict.fromkeys(cal, 1)
        px[first[0]] = {d: 1 if i < 2 else 2 for i, d in enumerate(cal)}
        rest = {t: dict.fromkeys(cal, 1) for t in px if t not in first[:arena.TOP + 1]}
        px.update(rest)
        whole, lost, miss = arena.daily([g], log[:1], px.get, cal)
        px[first[1]] = {}
        part, lost, miss = arena.daily([g], log[:1], px.get, cal)
        self.assertEqual((lost, miss), ({first[1]: 1}, {'x': 1}))
        d = cal[0]
        self.assertAlmostEqual(whole['x'][d]['r20'], 1 / 10 - 1 / 40)
        self.assertAlmostEqual(part['x'][d]['r20'], (1 - 9 / 39) / 10)      # 못 산 자리는 0. 11등을 넣었다면 1/10 - 1/39

    def test_eyes(self):
        cols = COLS + ['g5', 'mg', 'pp', 'mom', 'slope', 'gap50', 'high', 'vol', 'sector']
        row = lambda t, f, mom, gap50, sector: [t, 1, f, f, '', '', 'buy', 0, .1, .2, .5, mom, .1, gap50, -.1, .02, sector]  # noqa: E731
        day = {'above': True, 'rough': False, 'bear': False, 'stress': 0, 'cols': cols,
               'rows': [row('A', 90, .2, .05, '가'), row('B', 80, .9, -.05, '가'), row('C', 70, .5, .05, '나'), row('D', 60, None, .05, '나')]}
        self.assertEqual(arena.order({'eye': 'ride'}, day), (None, ['C', 'A', 'B', 'D']))      # 자격 없는 B는 뒤, 재료 없는 D는 맨 뒤
        self.assertEqual(arena.order({'eye': 'spread', 'split': 'one', 'share': {'all': .5}}, day)[1], ['A', 'C', 'B', 'D'])
        self.assertEqual(len(arena.order({'eye': 'calm'}, {**day, 'cols': COLS, 'rows': [r[:8] for r in day['rows']]})[1]), 4)     # 재료가 없던 옛 기록

    def test_heads(self):
        day = {'above': True, 'rough': False, 'bear': False, 'stress': 0, 'cols': COLS, 'rows': [[t, 1, i, i * 7 % 40, '', '', 'buy', 0] for i, t in enumerate(NAMES)]}
        same = [{'id': k, 'split': 'one', 'share': {'all': .5}} for k in 'ab']
        self.assertAlmostEqual(arena.heads(same, [day]), 1)
        self.assertGreater(arena.heads([same[0], {'id': 'v', 'q': 1.0}, {'id': 'c', 'q': 0.0}], [day]), 1.5)

    def test_nothing_yet(self):
        cal, px, log = world(5, lambda f, c: 0)
        out = arena.run(pool(cal, a=.3, b=.7), log, px.get, cal)
        self.assertEqual(out['graded'], {20: 0, 60: 0, 252: 0})
        self.assertEqual({r['days'] for r in out['rows']}, {0})
        self.assertEqual(next(r['same'] for r in out['rows'] if r['id'] == 'a'), 10)

    def test_born_later(self):
        cal, px, log = world(100, lambda f, c: 0)
        p = pool(cal, a=.3, b=.7)
        p['genes'][1]['born'] = cal[50]
        d = arena.daily(p['genes'], log, px.get, cal)[0]
        self.assertEqual(min(d['b']), cal[50])
        self.assertEqual(max(d['b']), cal[100 - 22])        # 20거래일이 다 찬 마지막 날
        self.assertNotIn('r60', d['b'][cal[60]])

    def test_early_is_not_judged(self):
        cal, px, log = world(300, lambda f, c: (f - 50) / 20000)
        out = arena.run(pool(cal, chart=.1, value=.9), log, px.get, cal)
        v = next(r for r in out['rows'] if r['id'] == 'value')
        self.assertGreater(v['versus']['r60'], 0)
        self.assertFalse(v['versus']['ready']), self.assertIsNone(v['versus']['better'])

    def test_true_edge_is_found(self):
        cal, px, log = world(900, lambda f, c: (f - 50) / 20000)
        out = arena.run(pool(cal, chart=.1, value=.9), log, px.get, cal)
        v = {r['id']: r for r in out['rows']}
        self.assertTrue(v['value']['versus']['ready']), self.assertTrue(v['value']['versus']['better'])
        self.assertEqual(out['rows'][0]['id'], 'value')

    def test_luck_is_not_an_edge(self):
        wins = 0
        for seed in range(6):
            cal, px, log = world(900, lambda f, c: 0, seed)
            out = arena.run(pool(cal, a=.3, b=.1, c=.5, d=.9), log[::3], px.get, cal)
            wins += any(r['versus']['better'] for r in out['rows'] if 'versus' in r)
        self.assertLessEqual(wins, 1)


if __name__ == '__main__':
    unittest.main()
