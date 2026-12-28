#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""엔진 시험 — 네트워크·풀 없이 지어낸 값으로. `python3 core/regime/test_engine.py`"""
import datetime as dt, os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E


def days(n, end='2026-12-21'):
    out, d = [], dt.date.fromisoformat(end)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= dt.timedelta(days=1)
    return out[::-1]


def path(*legs):
    """(목표 값, 며칠) 를 이어 붙인 직선 경로"""
    v = [100.0]
    for to, n in legs:
        a = v[-1]
        v += [a + (to - a) * (k + 1) / n for k in range(n)]
    return v


class T(unittest.TestCase):
    def mode(self, px):
        return E.machine(px, E.sma(px, 200))[-1]

    def test_ten_percent_line(self):
        self.assertEqual(self.mode(path((200, 300), (180.2, 10)))[0], 0)
        self.assertEqual(self.mode(path((200, 300), (180.0, 10)))[0], 1)

    def test_rebound_needs_five_percent(self):
        self.assertFalse(self.mode(path((200, 300), (160, 10), (167.9, 5)))[5])
        self.assertTrue(self.mode(path((200, 300), (160, 10), (168.1, 5)))[5])

    def test_old_high_ends_bear(self):
        self.assertEqual(self.mode(path((200, 300), (160, 10), (200, 20)))[0], 0)

    def test_position(self):
        self.assertAlmostEqual(E.position_prob(110, 1e9, 100, 110), .5, 6)   # 저점 100, 회복선 120의 한가운데
        self.assertGreater(E.position_prob(101, 200, 100, 150), .9)
        self.assertLess(E.position_prob(118, 200, 100, 110), .15)

    def test_new_high_is_never_top_risk(self):
        px = path((200, 300)) + [190, 200, 189, 215]
        d = days(len(px))
        self.assertEqual(E.judge(d, px, {})['raw'], 'up')

    def test_two_day_rule(self):
        m = [1] * 5
        self.assertEqual(E.names(['hold', 'bottom', 'hold', 'bottom', 'bottom'], m), ['hold', 'hold', 'hold', 'hold', 'bottom'])
        self.assertEqual(E.names(['hold', 'down', 'down'], m[:3]), ['hold', 'down', 'down'])      # 하락은 바로
        self.assertEqual(E.names(['bottom', 'hold', 'deadcat'], m[:3])[-1], 'deadcat')      # 이름이 오락가락해도 옛 이름에 갇히지 않는다

    def test_alarms(self):
        d = days(1)[0]
        wk = [(E.ago(d, 6 + 7 * k), 200000.0) for k in range(60)][::-1]
        A = {a['id']: a for a in E.alarms(d, 99, 100, dict(ICSA=wk, T10Y3M=[(E.ago(d, 1), -.1), (d, 9)]))}
        self.assertTrue(A['trend']['on']); self.assertTrue(A['curve']['on']); self.assertFalse(A['jobs']['on']); self.assertIsNone(A['credit']['on'])
        self.assertEqual(E.count(list(A.values())), 2)
        late = {a['id']: a for a in E.alarms(d, 99, 100, dict(ICSA=wk[:-1] + [(E.ago(d, 5), 9e9)]))}
        self.assertFalse(late['jobs']['on'])      # 아직 발표 전인 주의 값은 보지 않는다

    def test_no_lookahead(self):
        random.seed(3); px = [100.0]
        for _ in range(1800):
            px.append(px[-1] * (1 + random.gauss(0, .013)))
        d = days(len(px)); ma = E.sma(px, 200); st = E.machine(px, ma)
        for i in random.sample(range(300, len(px)), 40):
            self.assertEqual(E.judge(d, px, {}, i, st, ma), E.judge(d[:i + 1], px[:i + 1], {}))

    def test_bad_bars(self):
        d = days(400); ok = [(k, 100.0) for k in d]
        self.assertIsNone(E.check_bars(ok))
        bad = list(ok); bad[-5] = (d[-5], 10.0)
        self.assertIn('튐', E.check_bars(bad))
        self.assertIn('비어', E.check_bars(ok[:-20] + ok[-10:]))

    def test_short_says_why(self):
        o = dict(verdict='hold', pending=None, n_alarm=3, stance=dict(entry='avoid', holder='trim'), prob=dict(low_breaks_first=.5))
        self.assertIn('4개 중 3개', E.short(o))
        o['n_alarm'] = 1
        self.assertNotIn('경보', E.short(o))
        o['pending'] = 'deadcat'
        self.assertIn("'데드캣 반등'으로 바뀝니다", E.short(o))

    def test_storm_only_sells(self):
        for k in E.LABEL:
            for n in (0, 2, 3, None):
                self.assertEqual(E.stance(k, n)[1] == 'trim', n == 3 and k in ('down', 'deadcat', 'hold'))

    def test_flips_hold_when_fed_back(self):
        random.seed(5); hit = 0
        for t in range(12):
            px = [100.0]
            for _ in range(700):
                px.append(px[-1] * (1 + random.gauss(0, .014)))
            d = days(len(px)); o = E.build(d, px, {}, now=dt.datetime(2026, 12, 22, 7, tzinfo=E.KST))
            nd = d + ['2026-12-22']
            for f in o['flips']:
                hit += 1
                self.assertEqual(E.judge(nd, px + [f['price']], {})['raw'], f['id'])
                tail = [f['price']] * f['days']
                st = E.machine(px + tail, E.sma(px + tail, 200))
                H = [E.judge(d, px, {}, i)['raw'] for i in range(len(px) - 3, len(px))]
                self.assertEqual(E.names(H + [f['id']] * f['days'], [s[0] for s in st[-3 - f['days']:]])[-1], f['id'])
        self.assertGreater(hit, 20)

    def test_what_if_does_not_peek(self):
        d = days(900); random.seed(9); px = [100.0]
        for _ in range(899):
            px.append(px[-1] * (1 + random.gauss(0, .012)))
        nx = '2026-12-22'; base = dict(T10Y3M=[(k, 1.0) for k in d[:-1]])
        peek = dict(T10Y3M=base['T10Y3M'] + [(d[-1], -1.0), (nx, -1.0)])
        now = dt.datetime(2026, 12, 22, 7, tzinfo=E.KST)
        self.assertEqual(E.build(d, px, base, now=now)['what_if'], E.build(d, px, peek, now=now)['what_if'])

    def test_missing_alarm(self):
        A = lambda *v: [dict(on=x) for x in v]
        self.assertFalse(E.missing_matters('hold', A(True, False, False, None)))
        self.assertTrue(E.missing_matters('hold', A(True, True, False, None)))

    def test_scores_sum_and_order(self):
        random.seed(7); t = {k: dict.fromkeys(E.LABEL, 1 / len(E.LABEL)) for k in E.LABEL}
        for _ in range(25):
            px = [100.0]
            for _ in range(700):
                px.append(px[-1] * (1 + random.gauss(0, .014)))
            s = E.scores(E.build(days(len(px)), px, {}, now=dt.datetime(2026, 12, 22, 7, tzinfo=E.KST)), t)
            v = [x['score'] for x in s]
            self.assertEqual(sum(v), 100)
            self.assertEqual(v, sorted(v, reverse=True))
            self.assertEqual({x['id'] for x in s}, set(E.LABEL))
            self.assertGreaterEqual(min(v), 0)

    def test_danger_scale(self):
        g = list(range(0, 21))
        D = lambda x, g=g, bad='위': E.danger(dict(value=x, bad=bad), g)
        self.assertEqual([D(x) for x in (-5, 0, 3, 10, 20, 99)], [0, 0, 15, 50, 100, 100])
        self.assertEqual(D(3, bad='아래'), 85)      # 낮을수록 나쁜 경보는 뒤집는다
        self.assertIsNone(D(None)); self.assertIsNone(D(3, None))

    def test_arena(self):
        import arena as A
        random.seed(11); px = [100.0]
        for _ in range(3000):
            px.append(px[-1] * (1 + random.gauss(0, .013)))
        d = days(len(px)); ma = E.sma(px, 200); st = E.machine(px, ma); G = A.rules()
        on = [i for i in range(300, len(px)) if st[i][0] and st[i][5]]
        for i in random.sample(on, 30):                 # 앞날을 봐도 답이 같다
            p = A.votes(px, ma, st, i, G); q = px[:i + 1]; m2 = E.sma(q, 200)
            self.assertEqual(p, A.votes(q, m2, E.machine(q, m2), i, G))
            self.assertAlmostEqual(p['now'], 1 - E.position_prob(px[i], st[i][1], st[i][2], ma[i]))
            self.assertTrue(all(0 <= v <= 1 for v in p.values()))
        _, n, _ = A.score(d, px, G, d[300]); _, late, _ = A.score(d, px, G, '2999-01-01')
        self.assertGreater(n, 3); self.assertEqual(late, 0)      # 태어나기 전 날짜는 채점하지 않는다

    def test_edge(self):
        import json, os, tempfile
        d = tempfile.mkdtemp(); os.makedirs(f'{d}/core/stance/log')
        put = lambda day, **k: json.dump(k, open(f'{d}/core/stance/log/{day}.json', 'w'))
        out = dict(asof='2026-12-24', verdict='hold', stance=dict(entry='wait'), alternatives=[dict(id='hold', entry='wait'), dict(id='up', entry='buy')])
        self.assertEqual(E.edge(out, d), dict(on=True, other=['up'], council=None))
        put('2026-12-10', regime_edge=dict(pick='up'))                       # 오래된 회의
        put('2026-12-20', regime_edge=dict(pick='deadcat'))                  # 지금 갈리는 답이 아님
        put('2026-12-25', regime_edge=dict(pick='up'))                       # 자료 날짜 뒤의 회의
        self.assertIsNone(E.edge(out, d)['council'])
        put('2026-12-19', regime_edge=dict(pick='up', conf=60, why='x'), provisional=True)
        self.assertEqual(E.edge(out, d)['council'], dict(day='2026-12-19', pick='up', label='추세 상승', conf=60, why='x', provisional=True))
        self.assertFalse(E.edge({**out, 'alternatives': out['alternatives'][:1]}, d)['on'])
        px = [100 * 1.0004 ** i for i in range(700)]                         # 답을 정하는 규칙은 그대로다
        r = E.build(days(len(px)), px, {}, now=dt.datetime(2026, 12, 22, 7, tzinfo=E.KST))
        self.assertTrue(all(a['entry'] == E.stance(a['id'], r['n_alarm'])[0] for a in r['alternatives']))

    def test_drops(self):
        px = [100 * 1.0004 ** i for i in range(700)]
        top = px[-1]; px += [top * (1 - .0118 * i) for i in range(1, 11)] + [top * .882 * (1 + .008 * i) for i in range(1, 9)]      # 11.8% 빠졌다가 되오름
        r = E.build(days(len(px)), px, {}, now=dt.datetime.fromisoformat(days(len(px))[-1] + 'T20:00:00+09:00'))
        d = r['drops']; self.assertEqual([x['pct'] for x in d['rows']], [10, 12, 15])
        self.assertEqual(d['rows'][0]['id'], r['pending'] or r['verdict']); self.assertIn(r['verdict'], ('hold', 'bottom', 'deadcat'))
        self.assertEqual({x['id'] for x in d['rows'][1:]} & {'hold', 'bottom', 'deadcat', 'down'}, set())     # 12%와 15%로는 하락한 적이 없다
        self.assertTrue(d['split'])
        px = [100 * 1.0004 ** i for i in range(700)]
        d = E.build(days(len(px)), px, {}, now=dt.datetime.fromisoformat(days(len(px))[-1] + 'T20:00:00+09:00'))['drops']
        self.assertEqual((d['split'], d['split_entry'], {x['id'] for x in d['rows']}), (False, False, {'up'}))


if __name__ == '__main__':
    unittest.main()
