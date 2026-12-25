#!/usr/bin/env python3
"""리포트 근거를 세고 채점하는 규칙의 시험. python3 core/regime/test_reports.py"""
import copy
import datetime as dt
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reports as R  # noqa: E402

NOW = R.when('2027-01-05T19:50:00+09:00')
S = R.load(R.HERE, 'series.json')['count']


def rs(*x):
    return [dict(date=d, value=float(v), known_at=k) for d, v, k in x]


BOOK = {
    'fred:RSAFS': rs(('2025-10-01', 100, '2025-11-15'), ('2025-11-01', 100, '2025-12-15'), ('2026-10-01', 103, '2026-11-15'), ('2026-11-01', 104, '2026-12-17')),
    'fred:UNRATE': rs(('2026-09-01', 4.4, '2026-10-02'), ('2026-10-01', 4.4, '2026-11-06'), ('2026-11-01', 4.6, '2026-12-11')),
    'fred:PAYEMS': rs(('2026-09-01', 100, '2026-10-02'), ('2026-10-01', 180, '2026-11-06'), ('2026-11-01', 230, '2026-12-11')),
    'fred:DRTSCILM': rs(('2026-04-01', 8, '2026-05-10'), ('2026-07-01', 9, '2026-08-10'), ('2026-10-01', 12, '2026-12-25')),
    'fred:BUSLOANS': rs(('2025-10-01', 100, '2025-12-15'), ('2025-11-01', 100, '2025-12-15'), ('2026-10-01', 103, '2026-12-08'), ('2026-11-01', 104, '2026-12-18')),
    'fred:CPIAUCSL': rs(('2025-10-01', 100, '2025-12-15'), ('2025-11-01', 100, '2025-12-15'), ('2026-10-01', 103, '2026-12-08'), ('2026-11-01', 104, '2026-12-18')),
    'fred:CPILFESL': rs(('2025-10-01', 100, '2025-12-15'), ('2025-11-01', 100, '2025-12-15'), ('2026-10-01', 103, '2026-12-08'), ('2026-11-01', 102, '2026-12-18')),
}


def series(i, t):
    return [r for r in BOOK.get(i, []) if R.when(r['known_at']) <= t]


def item(i, house='가', sid='fred:RSAFS', period='2026-11', day='2026-12-28', at='2026-12-29T07:00:00+09:00', **k):
    return {**dict(id=i, rev=1, at=at, house=house, topic=S[sid]['topic'] if sid in S else '신용', day=day, about='시장', kind='리포트', dir='좋음', line='x' * 12, why='y', sure='의견', seen='리포트 원문', part='시장',
                   roots=1, on=[], src=[dict(name=house, ref='r')], nums=[dict(what='통계', v=4.0, u='%', period=period, series=sid)]), 'from': 'reports', **k}


def why(x, now=NOW):
    g, w = R.read(x, S, now, series)
    return None if g else w


def fam(*xs, now=NOW):
    return R.pick([g for x in xs if (g := R.read(x, S, now, series)[0])])


class T(unittest.TestCase):
    def test_direction_from_official_numbers(self):
        g = fam(item('aaa', dir='나쁨'))[0]
        self.assertEqual((g['side'], round(g['v'], 2), round(g['prev'], 2)), (1, 4.0, 3.0))       # 증권사의 말이 아니라 공식 값끼리 견줌
        self.assertEqual(fam(item('bbb', sid='fred:UNRATE'))[0]['side'], -1)                        # 오르면 불리한 통계
        g = fam(item('ccc', sid='fred:PAYEMS'))[0]; self.assertEqual((g['v'], g['prev'], g['side']), (50, 80, -1))      # 늘어난 폭이 줄었다
        self.assertEqual(fam(item('ddd', sid='fred:DRTSCILM', period='2026-12'), now=R.when('2026-12-30T19:00:00+09:00')), [])         # 옛 통계가 장부에 늦게 실려도 수명은 늘지 않는다
        BOOK['fred:CP'] = rs(('2025-04-01', 100, '2025-12-02'), ('2025-07-01', 100, '2025-12-02'), ('2026-04-01', 104, '2026-09-25'), ('2026-07-01', 103, '2026-12-22'))
        self.assertEqual(fam(item('eee', sid='fred:CP', period='2026-09'))[0]['side'], -1)          # 분기의 마지막 달로 적혀 와도 맞춘다

    def test_missing_month(self):
        old = BOOK['fred:PAYEMS']
        try:
            BOOK['fred:PAYEMS'] = rs(('2026-07-01', 40, '2026-08-07'), ('2026-08-01', 100, '2026-09-04'), ('2026-09-01', 180, '2026-10-02'), ('2026-11-01', 280, '2026-12-11'))
            self.assertTrue(why(item('aaa', sid='fred:PAYEMS')))                                    # 10월이 빠졌다. 두 달 치를 한 달 치와 비교하지 않는다
            BOOK['fred:PAYEMS'] = old[-2:] + rs(('2026-12-01', 250, '2027-01-04'))
            self.assertIsNone(R.change(BOOK['fred:PAYEMS'][:2], S['fred:PAYEMS'], '2026-11'))
        finally:
            BOOK['fred:PAYEMS'] = old

    def test_same_fact_counts_once(self):
        one, many = fam(item('aaa')), fam(*[item(f'aaa{i}') for i in range(10)], *[item(f'b{i}xx', house=f'집{i}') for i in range(5)])
        self.assertEqual((len(one), len(many)), (1, 1)); self.assertEqual(R.total(one), R.total(many)); self.assertEqual(R.total(one), .1)

    def test_houses_on_the_same_side_only(self):
        f = fam(item('aaa', sid='fred:CPIAUCSL'), item('bbb', house='나', sid='fred:CPILFESL'))      # 뿌리가 같은 두 통계가 서로 반대쪽
        self.assertEqual((len(f), f[0]['series'], f[0]['side'], f[0]['houses']), (1, 'fred:CPILFESL', 1, ['나']))
        f = fam(item('aaa', sid='fred:CPIAUCSL'), item('bbb', house='나', sid='fred:CPILFESL'), item('ccc', house='다', sid='fred:RSAFS'))
        self.assertEqual(R.watch('down', f), (None, 0))                                              # 둘을 셋으로 세지 않는다

    def test_newest_by_arrival(self):
        a = item('zzz', sid='fred:UNRATE', at='2026-12-29T07:00:00+09:00'); b = item('aaa', sid='fred:PAYEMS', at='2026-12-29T09:00:00+09:00')
        self.assertEqual([g['id'] for g in fam(a, b)], ['aaa'])

    def test_nothing_from_the_future(self):
        x = item('aaa', day='2026-12-01', at='2026-12-01T07:00:00+09:00')
        self.assertTrue(why(x, R.when('2026-12-10T19:00:00+09:00')))                                 # 11월 값은 12/17에 나옴
        self.assertTrue(why(item('aaa', day='2026-12-01'), R.when('2026-12-28T19:00:00+09:00')))     # 아직 받지 않은 리포트
        late = lambda i, t: [{**r, 'known_at': '2027-01-05T22:30:00+09:00'} if r['date'] == '2026-11-01' else r for r in BOOK[i]]  # noqa: E731
        self.assertEqual(R.read(item('aaa'), S, NOW, late)[1], '아직 공개되지 않은 통계')              # 같은 날이라도 그 시각 전이면 세지 않는다

    def test_old_number_does_not_revive(self):
        self.assertTrue(why(item('aaa', period='2026-10')))                                         # 더 새 발표가 있음. 누가 다시 인용해도 살아나지 않는다
        self.assertEqual(fam(item('aaa', period='2026-10'), item('bbb', house='나', day='2026-12-20'), item('ccc', house='나', sid='fred:UNRATE')), fam(item('ccc', house='나', sid='fred:UNRATE')))
        g = R.read(item('ccc'), S, NOW, series)[0]; self.assertEqual(g['end'], '2027-01-16')
        self.assertIsNone(why(item('ccc'), R.when('2027-01-15T19:00:00+09:00'))); self.assertTrue(why(item('ccc'), R.when('2027-01-16T19:00:00+09:00')))

    def test_not_counted(self):
        for x in (item('aaa', due='2027-02-01'), item('bbb', topic=None), item('ccc', house=None), item('ccd', house='모름'), item('ddd', sid='fred:BAMLH0A0HYM2'), item('eee', nums=[]), item('fff', period='2026-11 첫째 주')):
            self.assertTrue(why(x))
        self.assertFalse(set(S) & {'fred:ICSA', 'fred:T10Y3M', 'fred:VIXCLS', 'fred:NFCI', 'fred:BAMLH0A0HYM2', 'fred:BAMLC0A0CM', 'fred:T10Y2Y'})
        self.assertTrue(all(s['topic'] in R.TOPICS and s['up'] in (1, -1) and s['how'] in ('level', 'diff', 'yoy') and s['every'] in ('month', 'quarter') for s in S.values()))

    def test_tilt(self):
        p = dict(hold=32., bottom=27., down=17., deadcat=12., up=11., top=1.)
        self.assertEqual(R.tilt(p, 0), p)
        for z in (-1, -.3, .2, 1):
            self.assertAlmostEqual(sum(R.tilt(p, z).values()), 100)
        self.assertAlmostEqual(R.tilt(p, .2)['bottom'], 30.5, 1); self.assertAlmostEqual(R.tilt(p, 1)['bottom'], 43.9, 1)

    def test_watch(self):
        a = [dict(side=-1, houses=['가', '나', '다'], topic='신용')]
        self.assertEqual(R.watch('up', a), (None, 0))                                              # 셋이 같은 통계 하나를 인용한 것
        a.append(dict(side=-1, houses=['가'], topic='신용'))
        self.assertEqual((R.watch('up', a), R.watch('down', a), R.watch('hold', a)), (('against', -1), (None, 0), ('lean', -1)))
        self.assertEqual(R.watch('hold', a + [{**x, 'side': 1} for x in a]), (None, 0))

    def test_record_window(self):
        ok = lambda t: R.in_time('2027-06-09', R.when(t))  # noqa: E731
        self.assertEqual([ok(t) for t in ('2027-06-10T19:50+09:00', '2027-06-10T10:50+00:00', '2027-06-10T22:29+09:00', '2027-06-10T22:30+09:00', '2027-06-10T09:40+09:00', '2027-06-11T19:50+09:00')], [True, True, True, False, False, False])
        self.assertTrue(R.in_time('2027-01-04', R.when('2027-01-05T23:20+09:00')))                  # 겨울에는 23:30 개장

    def world(self, n=130, **k):
        d0 = dt.date(2027, 1, 1); chart = [[(d0 + dt.timedelta(days=i)).isoformat(), 1, 1, 'up' if i % 42 else 'down', 0] for i in range(n)]
        base = dict(hold=0., bottom=0., down=50., deadcat=0., up=50., top=0.)
        row = lambda i, z=.2: dict(asof=chart[i][0], feed=True, z=z, engine='2.3', rules=R.RULES, verdict=chart[i][3], items=[1], base=base, flip=R.tilt(base, -z), lean=R.tilt(base, .2), **{'with': R.tilt(base, z)})  # noqa: E731
        return chart, row

    def test_grade(self):
        chart, row = self.world()
        log = [{**row(1), 'items': []}, {**row(2), 'feed': False}] + [row(i) for i in range(3, 110) if i != 24]
        g = R.grade(log, chart)
        self.assertEqual((g['start'], g['done'], g['wrong']), (chart[3][0], 6, [])); self.assertEqual([b['day'] for b in g['blocks']], [chart[3 + 21 * i][0] for i in range(6)])
        self.assertEqual((g['blocks'][1]['used'], g['blocks'][1]['stale'], g['blocks'][1]['due']), (chart[23][0], 1, chart[45][0]))      # 빠진 날은 앞선 예측을 들고 있던 것으로
        self.assertEqual(g['mean']['base'], .5); self.assertTrue(g['ready'])
        self.assertFalse(R.grade(log, chart[:100])['ready'])
        self.assertEqual(R.grade([{**r, 'feed': False} for r in log], chart)['done'], 0)
        self.assertIn('시작한 날', R.grade(log, chart[30:])['wrong'][0])                              # 가격 기록이 짧아져도 시작일을 밀지 않는다

    def test_trial_is_void_when_rules_change(self):
        chart, row = self.world(140); log = [row(i) for i in range(3, 110)]
        self.assertTrue(R.grade(log, chart)['ready'])
        self.assertFalse(R.grade([{**r, 'engine': '3.0'} if r['asof'] == chart[50][0] else r for r in log], chart)['ready'])     # 묶음에 안 쓰인 날에 바뀌어도
        self.assertFalse(R.grade([{**r, 'verdict': 'top'} if r['asof'] == chart[50][0] else r for r in log], chart)['ready'])
        self.assertFalse(R.grade(log, chart, '3.0')['wrong'])     # 끝난 시험은 뒤에 판이 바뀌어도 그대로
        end = chart[:3 + 126 + 1]; self.assertTrue(R.grade(log, end, '2.3')['ready']); self.assertFalse(R.grade(log, end, '3.0')['ready'])      # 마지막 날 기록이 남기 전에 바뀐 것
        after = R.grade(log + [row(131), row(131)], chart, '2.3'); self.assertTrue(after['ready'])                              # 끝난 뒤의 겹친 기록은 상관없다
        two = R.grade(log + [row(3, z=-.9)], chart); self.assertFalse(two['ready']); self.assertEqual(two['blocks'][0]['z'], .2)

    def test_no_rounding_before_the_decision(self):
        chart, _ = self.world()
        def row(i, up, real):
            chart[i + 21][3] = real; base = dict(hold=0., bottom=0., down=100 - up, deadcat=0., up=up, top=0.)
            return dict(asof=chart[i][0], feed=True, z=.1, engine='2.3', rules=R.RULES, items=[1], base=base, flip=base, lean=base, **{'with': R.tilt(base, .1)})
        log = [row(3 + 21 * i, *x) for i, x in enumerate([(24.48, 'up')] * 2 + [(30.90, 'down')] * 4)]
        for r in log:
            r['verdict'] = next(c[3] for c in chart if c[0] == r['asof'])
        g = R.grade(log, chart); self.assertEqual((g['done'], g['wrong']), (6, [])); self.assertLess(g['gain'], 0); self.assertGreater(g['gain'], -1e-4); self.assertFalse(g['ready'])

    def test_run(self):
        hub, L = tempfile.mkdtemp(), tempfile.mkdtemp()
        os.makedirs(f'{hub}/regime'); os.makedirs(f'{L}/wealth')
        v = dict(asof='2027-01-04', usable=True, verdict='hold', version='2.3', chart=[['2027-01-04', 1, 1, 'hold', 0]],
                 scores=[dict(id=k, score=s, raw=float(s)) for k, s in dict(hold=32, bottom=27, down=17, deadcat=12, up=11, top=1).items()])
        text = json.dumps(v)
        with open(f'{hub}/regime/verdict.json', 'w') as f:
            f.write(text)
        drop = lambda x: {k: y for k, y in x.items() if k not in ('rev', 'at', 'from')}  # noqa: E731
        odd = item('odd', house='비밀셋'); odd['nums'][0]['series'] = ['fred:RSAFS']
        worse = item('worse', house='비밀넷'); worse['nums'][0]['period'] = {'a': 1}
        list_house = item('lis', house='비밀다섯'); badday = item('unt', house='비밀여섯', topic=None)
        new = [drop(x) for x in (list_house, badday, {**item('aaa'), 'line': '비밀스러운 리포트 문장입니다', 'house': '비밀증권'}, item('bbb', house='비밀투자', sid='fred:BUSLOANS'), item('ccc', due='2027-02-01', measure='실업률'), odd, worse)]
        R.lane.put(L, 'reports', copy.deepcopy(new), '2026-12-29T07:00:00+09:00', dict(ok=True, none_against=False))
        p = R.lane.home(L, 'out', 'reports.json'); d = R.load(p)                                      # 보내는 길의 검사를 지나온 이상한 칸도 그 항목만 건너뛴다
        next(x for x in d['items'] if x['id'] == 'lis')['house'] = ['비밀다섯']; next(x for x in d['items'] if x['id'] == 'unt')['until'] = 999999
        R.write(p, d)
        self.assertEqual((R.run(hub, L, NOW, False, series)['up'], len(R.rows(f'{L}/share/regime/log.jsonl'))), (2, 0))
        next(x for x in d['items'] if x['id'] == 'unt').pop('until'); R.write(p, d)
        out = R.run(hub, L, NOW, True, series)
        self.assertEqual((out['up'], out['down'], out['seen'], out['ok']), (2, 0, 7, False))        # 모양이 틀린 둘은 건너뛰고, 일주일째 멈춘 것은 정상이 아니다
        R.run(hub, L, NOW, True, series)
        self.assertEqual(len(R.rows(f'{L}/share/regime/log.jsonl')), 1); self.assertEqual(len(R.rows(f'{L}/share/regime/forecasts.jsonl')), 1)
        with open(f'{hub}/regime/verdict.json') as f:
            self.assertEqual(f.read(), text)
        with open(f'{hub}/regime/reports.json') as f:
            self.assertNotIn('비밀', f.read())
        self.assertEqual({r['id']: r['did'] for r in R.rows(f'{L}/share/lane/used/regime.jsonl')}, {'aaa': '반영', 'bbb': '반영', 'ccc': '참고', 'odd': '참고', 'worse': '참고', 'lis': '참고', 'unt': '참고'})

    def test_feed_from_the_future(self):
        L = tempfile.mkdtemp(); os.makedirs(f'{L}/wealth')
        R.lane.put(L, 'reports', [], '2027-01-05T21:00:00+09:00', dict(ok=True))
        self.assertEqual([R.board(L, R.when(t))['ok'] for t in ('2027-01-05T19:50+09:00', '2027-01-06T19:50+09:00', '2027-01-07T19:50+09:00')], [False, True, False])


if __name__ == '__main__':
    unittest.main()
