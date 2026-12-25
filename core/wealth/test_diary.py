#!/usr/bin/env python3
"""python3 core/wealth/test_diary.py  — 지어낸 종목과 시세로만 시험한다. --demo는 화면 표본 wealth/diary/demo.json을 다시 만든다."""
import datetime as dt
import json
import math
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import book  # noqa: E402
import diary as D  # noqa: E402

KST = D.KST
T = dt.datetime(2030, 3, 5, 9, 0, tzinfo=KST)


def days(n, first=dt.date(2028, 6, 1)):
    out, d = [], first
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def walk(ds, seed, sd=.02, drift=0.0):
    r, p, out = random.Random(seed), 100.0, []
    for d in ds:
        p *= math.exp(r.gauss(drift, sd))
        out.append((d, p))
    return out


def note(**kw):
    n = {'id': 'x' * 8, 'at': '2030-03-05T09:00:00+09:00', 'side': 'buy', 'ticker': 'GANA', 'name': '가나전자', 'line': '실적이 좋아서', 'tags': ['earn'], 'stop': '', 'snap': {}}
    return {**n, **kw}


class Line(unittest.TestCase):
    def test_side(self):
        for text, want in {'엔비디아 샀어, 실적이 좋아서': 'buy', '테슬라 팔았다': 'sell', '애플 안 샀어 비싸서': 'skip', '애플 안 팔았어': 'keep', '사려다 참았어 AMD': 'skip',
                           '엔비디아 사 말아?': None, '엔비디아 샀는데 팔까?': None, 'TSLA 들고 있는데 팔까': None, '엔비디아 살까': None, '지금 뭐 사?': None,
                           '애플 팔까 하다 그냥 뒀어': 'keep', '브로드컴 매수': 'buy', '엔비디아 매수해도 돼?': None, '애플 펀더멘털 어때?': None, '메타 손절했어': 'sell',
                           '엔비디아 차트만 봐줘': None, '사지 않기로 했어 인텔': 'skip'}.items():
            self.assertEqual(D.read_side(text), want, text)

    def test_tags_and_stop(self):
        self.assertEqual(D.read_tags('실적이 좋고 값이 싸서'), ['earn', 'value'])
        self.assertEqual(D.read_tags('그냥 느낌이 좋아서'), ['gut'])
        self.assertEqual(D.read_stop('엔비디아 샀어, 실적이 좋아서. 매출이 꺾이면 판다'), '매출이 꺾이면 판다')
        self.assertEqual(D.read_stop('엔비디아 샀어 실적이 좋아서'), '')


class Take(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.L = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.L, 'wealth', 'db'))
        for f, x in (('accounts.json', {'accounts': [{'id': 'a1', 'name': '시험'}]}), ('holdings.json', {'accounts': {}})):
            with open(os.path.join(self.L, 'wealth', 'db', f), 'w') as o:
                json.dump(x, o)

    def add(self, **kw):
        return D.record(self.d, {'side': 'buy', 'ticker': 'GANA', 'name': '가나전자', 'line': '실적이 좋아서', **kw})

    def test_bad(self):
        for kw in ({'side': 'x'}, {'ticker': ''}, {'ticker': '../a'}, {'on': '2020-01-01'}, {'on': 'abc'}, {'id': '../../etc'}, {'act': 'boom'}):
            with self.assertRaises(D.Reject, msg=kw):
                self.add(**kw)

    def test_same_note_twice(self):
        self.add(id='abcdef0123')
        self.add(id='abcdef0123')
        self.assertEqual(len(D.view(self.d)['notes']), 1)
        D.record(self.d, {'act': 'del', 'id': 'abcdef0123'})
        self.assertEqual((D.view(self.d)['notes'], D.view(self.d)['deleted']), ([], 1))

    def test_edit_only_for_a_day(self):
        n = self.add()
        D.record(self.d, {'act': 'edit', 'id': n['id'], 'line': '값이 싸서', 'stop': '매출이 꺾이면'})
        got = D.view(self.d)['notes'][0]
        self.assertEqual((got['line'], got['tags'], got['stop']), ('값이 싸서', ['value'], '매출이 꺾이면'))
        with self.assertRaises(D.Reject):
            D.record(self.d, {'act': 'edit', 'id': n['id'], 'line': 'x'}, t=D.now() + dt.timedelta(hours=25))

    def test_through_book_to_ledger(self):
        out = book.apply_post(self.d, book.check_post(json.dumps({'op': 'diary', 'side': 'sell', 'ticker': 'GANA', 'line': '비싸서'})))
        self.assertEqual(out['note']['side'], 'sell')
        with self.assertRaises(book.Reject):
            book.apply_post(self.d, {'op': 'diary', 'body': {'side': 'sell'}})
        with open(os.path.join(self.L, 'wealth', 'db', 'changes.jsonl'), 'w') as f:
            ts = D.now().isoformat(timespec='seconds')
            for tk, a, b, fp in (('GANA', 5, 0, 'f'), ('DARA', 0, 3, 'f'), ('MABA', 0, 3, '')):
                f.write(json.dumps({'ts': ts, 'account': 'a1', 'source': 'capture', 'fp_before': fp, 'diff': [{'ticker': tk, 'before': a, 'after': b}]}) + '\n')
        self.assertEqual(book.sync(self.L, self.d)[0], 1)
        with open(os.path.join(self.L, 'wealth', 'diary', 'log.jsonl')) as f:
            self.assertEqual(len(f.readlines()), 1)
        book.sync(self.L, self.d)
        v = D.view(self.d)
        self.assertEqual(len(v['notes']), 1)
        self.assertEqual([(x['ticker'], x['side']) for x in v['fills']], [('DARA', 'buy')])   # 까닭이 있는 것과 처음 옮긴 계좌는 묻지 않는다
        D.record(self.d, {'act': 'pass', 'ref': v['fills'][0]['ref']})
        self.assertEqual(D.view(self.d)['fills'], [])

    def test_snapshot(self):
        with open(os.path.join(D.HUB, 'pb', 'board.json'), encoding='utf-8') as f:
            b = json.load(f)
        s = D.snapshot(b['rows'][0]['t'], 'buy')
        self.assertEqual(s['total']['a'], b['rows'][0]['buy']['a'])
        self.assertTrue({'macro', 'fund', 'chart', 'total'} <= set(s))
        self.assertIn(D.snapshot(b['rows'][0]['t'], 'sell')['chart']['a'], ('hold', 'trim', 'sell'))
        self.assertEqual(D.snapshot('GANA', 'buy', '2020-01-02'), {})      # 지난 날의 답을 모르면 지금 답으로 채우지 않는다


class Quality(unittest.TestCase):
    def test_checks(self):
        ok = lambda n, r=None: ({c['k']: c['ok'] for c in D.quality(n, r)[0]}, D.quality(n, r)[1])  # noqa: E731
        self.assertEqual(ok(note()), ({'why': True, 'stop': False, 'rush': None}, False))
        self.assertEqual(ok(note(stop='a'), 0.2), ({'why': True, 'stop': True, 'rush': True}, True))
        self.assertFalse(ok(note(stop='a', tags=['gut']), 2)[1])
        self.assertFalse(ok(note(side='sell'), -2)[0]['rush'])
        self.assertFalse(ok(note(snap={'chart': {'a': 'avoid'}}))[0]['warn'])
        self.assertTrue(ok(note(snap={'fund': {'a': 'avoid'}, 'chart': {'a': 'buy'}}))[0]['warn'])
        self.assertNotIn('warn', ok(note(side='skip', snap={'chart': {'a': 'avoid'}}))[0])


class Grade(unittest.TestCase):
    def setUp(self):
        self.ds = days(700)
        self.b = walk(self.ds, 1, .01)
        self.i = self.ds.index('2030-03-05')

    def test_by_hand(self):
        x = walk(self.ds, 2)
        g = D.grade(note(), x, self.b)
        self.assertEqual(g['start'], '2030-03-05')          # 한국 아침에 적으면 그날 밤 미국장 종가
        want = x[self.i + 20][1] / x[self.i][1] - self.b[self.i + 20][1] / self.b[self.i][1]
        self.assertAlmostEqual(g['20']['ex'], want, 3)
        self.assertEqual(D.grade(note(side='sell'), x, self.b)['20']['ex'], -g['20']['ex'])
        self.assertAlmostEqual(g['20']['z'], g['20']['ex'] / g['20']['width'], 1)
        self.assertAlmostEqual(g['20']['width'], (.02 ** 2 + .01 ** 2) ** .5 * 20 ** .5, 1)

    def test_starts(self):
        x = walk(self.ds, 2)
        self.assertEqual(D.grade(note(on='2030-03-01'), x, self.b)['start'], '2030-03-01')
        self.assertEqual(D.grade(note(on='2030-03-02'), x, self.b)['start'], '2030-03-04')
        self.assertEqual(D.grade(note(ticker='000000.KS'), x, self.b)['start'], '2030-03-05')
        self.assertEqual(D.grade(note(ticker='000000.KS', at='2030-03-05T16:00:00+09:00'), x, self.b)['start'], '2030-03-06')

    def test_no_look_ahead(self):
        x = walk(self.ds, 2)
        y = x[:self.i] + [(d, p * 3) for d, p in x[self.i:]]     # 판단 뒤에 값이 튀어도 그때의 사실은 그대로
        a, b = D.grade(note(), x, self.b), D.grade(note(), y, self.b)
        self.assertEqual((a['rush'], a['20']['width']), (b['rush'], b['20']['width']))

    def test_unripe(self):
        x = walk(self.ds, 2)
        g = D.grade(note(), x[:self.i + 8], self.b)
        self.assertEqual((g['days'], '20' in g), (7, False))
        g = D.grade(note(), x[:self.i], self.b)
        self.assertEqual(set(g), {'rush'})
        self.assertIsNone(D.grade(note(), [], self.b))
        self.assertIn('why', D.grade(note(), x[self.i - 20:], self.b))

    def test_zero_base(self):
        x = walk(self.ds, 2)
        g = D.grade(note(), x, None)
        self.assertEqual((g['20']['ex'], g['20']['mkt']), (g['20']['own'], None))


def many(n, ex, step=5, **kw):
    ds = days(n * step)
    notes = [note(id=f'n{i:07d}', ticker=f'T{i}', at=ds[i * step] + 'T09:00:00+09:00', **kw) for i in range(n)]
    r = random.Random(3)
    return notes, {x['id']: {'start': x['at'][:10], 'rush': 0, '20': {'ex': r.gauss(ex, .05), 'end': x['at'][:10]}} for x in notes}


class Habit(unittest.TestCase):
    def one(self, key, *a, **kw):
        return next(h for h in D.habits(*many(*a, **kw)) if h['k'] == key)

    def test_silent_until_enough(self):
        self.assertNotIn('lo', self.one('early', 19, -.2, side='sell'))
        self.assertNotIn('lo', self.one('early', 40, -.2, step=1, side='sell'))     # 40건이어도 여덟 주뿐
        self.assertIn('더 올랐습니다', self.one('early', 30, -.1, side='sell')['say'])

    def test_noise_is_not_habit(self):
        self.assertIsNone(self.one('early', 30, 0, side='sell')['say'])

    def test_false_alarms(self):
        """실력이 없는 사람에게 습관이라고 잘못 말하는 비율"""
        bad = 0
        for s in range(60):
            r = random.Random(s)
            rows = [(d, r.gauss(0, .08)) for d in days(150)[::5]]
            lo, hi = D._spread(D._weeks(rows), reps=600)
            bad += lo > 0 or hi < 0
        self.assertLessEqual(bad, 5)

    def test_late_and_repeat(self):
        ns, sc = many(30, -.1, side='sell')
        for n in ns:
            n['ticker'] = 'GANA'
            sc[n['id']]['20']['end'] = '2099-01-01'
        self.assertEqual(next(h for h in D.habits(ns, sc) if h['k'] == 'early')['n'], 1)
        self.assertEqual(self.one('early', 30, -.1, side='sell', late=True)['n'], 0)


class Whole(unittest.TestCase):
    def test_score_file(self):
        L = tempfile.mkdtemp()
        for i in range(3):
            D.to_ledger(L, {'op': 'diary', 'act': 'add', **note(id=f'n{i:07d}')})
        ds = days(700)
        px = {'GANA': walk(ds, 2), 'SPY': walk(ds, 1, .01)}
        n, done = D.score(L, lambda ts: {t: px[t] for t in ts}, lambda t: t, lambda s: 'SPY')
        self.assertEqual((n, done), (3, 3))
        self.assertEqual(D.score(tempfile.mkdtemp(), None, None, None), (0, 0))


def demo():
    """화면 표본. 회사, 시세, 판단이 모두 지어낸 것이다."""
    r = random.Random(11)
    t = dt.datetime(2030, 6, 14, 9, 0, tzinfo=KST)
    ds = [d for d in days(900, dt.date(2027, 1, 4)) if d < '2030-06-14']
    names = ['가나전자', '다라바이오', '마바에너지', '사아로봇', '자차은행', '카타반도체', '파하소프트', '노도항공', '모보식품', '소오통신']
    tick = ['GANA', 'DARA', 'MABA', 'SAAR', 'JACH', 'KATA', 'PAHA', 'NODO', 'MOBO', 'SOOT']
    base = walk(ds, 100, .008, .0004)
    px = {k: [(d, p * b[1] / 100) for (d, p), b in zip(walk(ds, i + 1, .012 + .002 * (i % 5)), base)] for i, k in enumerate(tick)}
    lines = {'buy': ['분기 매출이 두 배로 늘었고 값도 과거보다 싸다. 매출 성장이 한 자리로 꺾이면 판다', '놓칠까 봐 그냥 따라 샀다', '200일선 위로 올라와 추세가 살아났다', '친구가 추천해서 조금 담았다',
                     '수주가 3년 치 쌓였다. 취소가 나오면 정리한다'],
             'sell': ['불안해서 먼저 팔았다', '비중이 너무 커져서 줄였다. 다시 10% 아래면 산다', '실적 가이던스가 내려가 처음 까닭이 깨졌다. 가이던스가 돌아오면 다시 산다'],
             'skip': ['값이 너무 비싸서 넘겼다. 20% 빠지면 다시 본다', '시장이 흔들려 참았다'], 'keep': ['빠졌지만 매출은 그대로다. 매출이 꺾이면 판다']}
    ops = []
    val = {k: [p / b[1] for (_, p), b in zip(x, base)] for k, x in px.items()}
    for i in range(96):
        side = r.choices(['buy', 'sell', 'skip', 'keep'], [40, 34, 16, 10])[0]
        j = len(ds) - 4 - i * 4
        k, at = r.randrange(10), dt.datetime.fromisoformat(ds[j] + 'T08:40:00+09:00')
        line = r.choice(lines[side])
        if side == 'sell' and j + 20 < len(ds):      # 일찍 파는 사람을 지어낸다
            k = max(r.sample(range(10), 3), key=lambda k: val[tick[k]][j + 20] / val[tick[k]][j])
        if '따라 샀다' in line:
            k = max(range(10), key=lambda k: val[tick[k]][j - 1] / val[tick[k]][j - 6])
        ans = {'buy': ['buy', 'wait', 'avoid'], 'skip': ['buy', 'wait', 'avoid'], 'sell': ['hold', 'trim'], 'keep': ['hold', 'trim']}[side]
        op = D.check({'side': side, 'ticker': tick[k], 'name': names[k], 'line': line, 'id': f'demo{i:06d}'}, at)
        m = 'wait' if side in ('buy', 'skip') else 'hold'
        op['snap'] = {'asof': op['at'][:10], 'total': {'a': r.choice(ans), 'v': 50}, 'fund': {'a': r.choice(ans), 'l': ''}, 'chart': {'a': r.choice(ans), 'l': ''}, 'macro': {'a': m, 'l': ''}}
        ops.append(op)
    ops.reverse()
    notes = D.fold(ops)['notes']
    got = {n['id']: g for n in notes if (g := D.grade(n, px[n['ticker']], base))}
    ts = '2030-06-13T18:10:00+09:00'
    ch = [{'ts': ts, 'account': 'a1', 'source': 'capture', 'fp_before': 'f', 'diff': [{'ticker': 'NODO', 'before': 0, 'after': 1}, {'ticker': 'SOOT', 'before': 1, 'after': 0}]}]
    v = D.show({'ops': ops, 'scores': {'made': t.isoformat(), 'notes': got, 'habits': D.habits(notes, got)}, 'changes': ch}, t)
    v.update(demo=True, now=t.isoformat(), names=dict(zip(tick, names)))
    p = os.path.join(D.HUB, 'wealth', 'diary', 'demo.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(v, f, ensure_ascii=False, separators=(',', ':'))
    print('표본', len(notes), '건,', sum('20' in g for g in got.values()), '건 채점;', [(h['k'], h['n'], h.get('say')) for h in v['habits']])


if __name__ == '__main__':
    demo() if '--demo' in sys.argv else unittest.main()
