#!/usr/bin/env python3
"""python3 core/pb/test_pb.py  (망과 모델 없이 돈다)"""
import copy
import datetime as dt
import itertools
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import contract  # noqa: E402
import council  # noqa: E402
import pb as core  # noqa: E402
import policy  # noqa: E402
import render  # noqa: E402
import resolve  # noqa: E402
import score  # noqa: E402
import telegram  # noqa: E402

NOW = dt.datetime(2030, 1, 8, 9, 0, tzinfo=core.KST)
STOCK = {'type': 'stock', 'ticker': 'TEST', 'name': '예시전자'}
CFG = {'cwd': '.', 'engines': {}, 'engine_timeout': 20, 'seat_timeout': 2, 'chair_timeout': 2, 'daily_limit': 40}


def example(name):
    with open(os.path.join(HERE, 'examples', name + '.json'), encoding='utf-8') as f:
        return json.load(f)


def sig(name, entry='buy', holder='hold', p=.62, base=.5, n=300, kind='backtest', **kw):
    s = example(name)
    s['verdict'].update(entry=entry, holder=holder)
    s['confidence'] = {'p': p, 'kind': kind, 'basis': '시험', 'n': n, 'base_rate': base}
    s.update(kw)
    assert not contract.check(s), contract.check(s)
    return s


def trio(f='buy', m='buy', t='buy', kind='entry'):
    k = 'entry' if kind == 'entry' else 'holder'
    rest = {'entry': {'holder': 'hold'}, 'holder': {'entry': 'wait'}}[k]
    return {n: sig(n, **{k: v}, **rest) for n, v in (('fundamental', f), ('macro', m), ('technical', t))}


def entry(s, **kw):
    return policy.decide(s, 'entry', NOW, **kw)


def holder(s, **kw):
    return policy.decide(s, 'holder', NOW, **kw)


class Contract(unittest.TestCase):
    def test_examples(self):
        for n in contract.ENGINES:
            self.assertEqual(contract.check(example(n)), [])

    def test_rejects(self):
        def bad(fn):
            s = example('technical')
            fn(s)
            return contract.check(s)
        self.assertTrue(bad(lambda s: s.update(data_as_of='2030-01-08T06:00:00')))            # 시간대 없음
        self.assertTrue(bad(lambda s: s['confidence'].update(base_rate=None)))
        self.assertTrue(bad(lambda s: s.update(counter=[])))
        self.assertTrue(bad(lambda s: s.update(triggers=[], next_checks=[])))                  # 끝이 없는 기다림
        self.assertTrue(bad(lambda s: s['triggers'][0].update(value='높음')))
        self.assertTrue(bad(lambda s: s['confidence'].update(p=float('nan'))))
        for junk in (None, [], 'x', {}, {'verdict': 3, 'subject': 1, 'confidence': [], 'triggers': 5}):
            self.assertTrue(contract.check(junk))


class Entry(unittest.TestCase):
    def test_all_open(self):
        d = entry(trio())
        self.assertEqual((d['answer'], d['level'], d['split']), ('buy', '높음', []))

    def test_not_an_average(self):
        """둘이 사라고 해도 회사가 아니면 사지 않는다."""
        self.assertEqual(entry(trio(f='avoid'))['answer'], 'avoid')

    def test_gates(self):
        for f, m, t, want, lead in (('buy', 'avoid', 'buy', 'wait', 'macro'), ('buy', 'wait', 'buy', 'wait', 'macro'),
                                    ('buy', 'buy', 'wait', 'wait', 'technical'), ('buy', 'buy', 'avoid', 'wait', 'technical'),
                                    ('wait', 'buy', 'buy', 'wait', 'fundamental')):
            d = entry(trio(f, m, t))
            self.assertEqual((d['answer'], d['lead']), (want, lead), (f, m, t))
            self.assertTrue(d['split'])
            self.assertNotEqual(d['level'], '높음')

    def test_buy_only_when_every_gate_open(self):
        for combo in itertools.product(contract.ENTRY, repeat=3):
            self.assertEqual(entry(trio(*combo))['answer'] == 'buy', combo == ('buy',) * 3)

    def test_wait_has_date(self):
        for combo in itertools.product(contract.ENTRY, repeat=3):
            d = entry(trio(*combo))
            if d['answer'] == 'wait':
                self.assertGreaterEqual(d['recheck'], NOW.date().isoformat())

    def test_two_closed_gates_need_both(self):
        s = {n: example(n) for n in contract.ENGINES}                    # 매크로와 기술적이 함께 기다리라고 함
        d = entry(s)
        self.assertEqual(set(d['shut']), {'macro', 'technical'})
        self.assertEqual({c['engine'] for c in d['conditions']}, {'macro', 'technical'})
        self.assertEqual(d['recheck'], '2030-01-15')                     # 둘 가운데 이른 날
        self.assertIn('모두 확인돼야', render.answer(STOCK, s, d, council.fallback(STOCK, s, d)))

    def test_holder_sees_every_exit(self):
        d = holder({n: example(n) for n in contract.ENGINES})
        self.assertEqual({c['id'] for c in d['conditions']}, {'t2', 'f1'})

    def test_weak_signal_is_not_a_buy(self):
        s = trio()
        s['technical'] = sig('technical', p=.55, base=.54)
        d = entry(s)
        self.assertEqual((d['answer'], d['level']), ('wait', '낮음'))
        self.assertIn('buy', d['allowed'])

    def test_market_only_has_to_permit(self):
        # 오르는 장의 확률이 평소와 비슷해도(실제 매크로 앱: 68% 대 66%) 회사와 차트가 맞으면 산다
        s = trio()
        s['macro'] = sig('macro', p=.68, base=.66, n=30, kind='estimate')
        d = entry(s)
        self.assertEqual((d['answer'], d['engines']['macro']['weak']), ('buy', True))

    def test_estimate_uses_its_base_rate(self):
        # 더 싸질 확률 49%는 절반이 안 되지만 평소 33%보다 높으므로 약한 신호가 아니다
        s = trio()
        s['macro'] = sig('macro', 'wait', p=.49, base=.33, n=30, kind='estimate')
        d = entry(s)
        self.assertEqual((d['answer'], d['allowed']), ('wait', ['wait']))

    def test_trim_is_followed(self):
        s = trio('hold', 'trim', 'hold', 'holder')
        self.assertEqual((holder(s)['answer'], holder(s)['lead']), ('trim', 'macro'))
        self.assertEqual(holder(trio('hold', 'hold', 'trim', 'holder'))['answer'], 'trim')
        self.assertEqual(holder(trio('hold', 'trim', 'sell', 'holder'))['answer'], 'sell')

    def test_small_sample_shrinks(self):
        self.assertLess(policy.strength(sig('technical', n=5)), policy.strength(sig('technical', n=500)))

    def test_old_data_never_acts(self):
        for n in contract.ENGINES:
            for how in ({'valid_until': '2030-01-08T08:00:00+09:00'}, {'inputs': [{'name': 'x', 'as_of': '2030-01-02', 'stale': True}]}):
                s = trio()
                s[n] = sig(n, **how)
                d = entry(s)
                self.assertEqual((d['answer'], d['withheld'], d['allowed']), ('unknown', 'buy', ['unknown']))

    def test_missing(self):
        for n in contract.ENGINES:
            self.assertEqual(entry({**trio(), n: None})['answer'], 'unknown')
        self.assertEqual(entry({**trio(f='avoid'), 'macro': None})['answer'], 'avoid')

    def test_etf_without_fundamental(self):
        d = entry({**trio(), 'fundamental': None}, subject_type='etf')
        self.assertEqual((d['answer'], d['level']), ('buy', '보통'))

    def test_broken_signal_is_missing(self):
        s = trio()
        s['macro'] = {'schema': 'x'}
        self.assertEqual(entry(s)['answer'], 'unknown')


class Holder(unittest.TestCase):
    def test_rules(self):
        for f, m, t, want in (('hold', 'hold', 'hold', 'hold'), ('sell', 'hold', 'hold', 'sell'), ('trim', 'hold', 'hold', 'trim'),
                              ('hold', 'hold', 'sell', 'trim'), ('hold', 'sell', 'sell', 'sell'), ('hold', 'sell', 'hold', 'trim')):
            self.assertEqual(holder(trio(f, m, t, 'holder'))['answer'], want, (f, m, t))

    def test_old_sell_is_withheld(self):
        s = trio('sell', 'hold', 'hold', 'holder')
        s['fundamental'] = sig('fundamental', 'wait', 'sell', valid_until='2030-01-08T08:00:00+09:00')
        self.assertEqual(holder(s)['answer'], 'unknown')

    def test_missing_fundamental_is_not_hold(self):
        self.assertEqual(holder({**trio('hold', 'hold', 'hold', 'holder'), 'fundamental': None})['answer'], 'unknown')


class Resolve(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.uni = resolve.Universe.load()

    def tickers(self, text):
        return self.uni.find(text)

    def test_find(self):
        for text, want in (('엔비디아 지금 사 말아?', ['NVDA']), ('TSLA 들고 있는데 팔까', ['TSLA']), ('nvda 살까?', ['NVDA']),
                           ('애플이랑 메타 중에 뭐 사?', ['AAPL', 'META']), ('AI 관련주 사도 돼?', []), ('$AI 살까', ['AI']),
                           ('삼성전자는 지금 사도 돼?', ['005930.KS']), ('PER 높은데 사도 돼?', []), ('005930 살까', ['005930.KS']),
                           ('하이닉스 팔까', ['000660.KS']), ('구글 어때', ['GOOGL']), ('슈드 더 살까', ['SCHD']), ('시장 지금 어때', []),
                           ('코카콜라 살까', ['KO']), ('카카오 팔까?', ['035720.KS']), ('SOXL 사 말아', ['SOXL']), ('KODEX 200 살까', ['069500.KS'])):
            self.assertEqual(self.tickers(text), want, text)

    def test_etf(self):
        self.assertEqual(self.uni.subject('SCHD')['type'], 'etf')
        self.assertEqual(self.uni.subject('NVDA'), {'type': 'stock', 'ticker': 'NVDA', 'name': '엔비디아'})

    def test_kinds(self):
        self.assertEqual(resolve.kinds('엔비디아 사 말아?'), ['entry'])
        self.assertEqual(resolve.kinds('테슬라 들고 있는데 팔까'), ['holder'])
        self.assertEqual(resolve.kinds('엔비디아 어때?'), ['entry', 'holder'])

    def test_only(self):
        for text, one, kind in (('엔비디아 차트만 봐줘', 'technical', 'stock'), ('애플 펀더멘털 어때?', 'fundamental', 'stock'),
                                ('매크로만 알려줘', 'macro', 'market'), ('지금 데드캣이야?', 'macro', 'market'), ('엔비디아 사 말아?', None, 'stock'),
                                ('엔비디아 차트랑 실적 다 보고 사 말아?', None, 'stock')):
            q = resolve.parse(text, self.uni)
            self.assertEqual((q['only'], q['subjects'][0]['type']), (one, kind), text)
        self.assertEqual(resolve.parse('차트 좀 봐줘', self.uni)['subjects'], [])

    def test_market(self):
        self.assertEqual(resolve.parse('지금 시장 들어가도 돼?', self.uni)['subjects'][0]['type'], 'market')
        self.assertEqual(resolve.parse('안녕', self.uni)['subjects'], [])


def fake(pick=None, line='지금은 기다리는 편이 낫습니다.', **over):
    def ask(who, system, user, timeout):
        if who in over:
            if isinstance(over[who], Exception):
                raise over[who]
            return over[who]
        if who in council.SEATS:
            return {'pick': pick, 'why': '까닭', 'objection': '반론', 'bad_evidence': []}
        return {'pick': pick, 'line': line, 'why': ['시장 확인이 먼저입니다.'], 'doubt': '반등이 더 이어질 수 있습니다.'}
    return ask


class Council(unittest.TestCase):
    def setUp(self):
        self.s = {n: example(n) for n in contract.ENGINES}
        self.d = entry(self.s)

    def hold(self, ask):
        return council.hold(STOCK, self.s, self.d, ask, CFG)

    def test_ok(self):
        r = self.hold(fake('wait'))
        self.assertEqual((r['pick'], len(r['seats'])), ('wait', 2))
        self.assertEqual(r['by'], 'chair_top')   # 세 앱이 갈렸으므로

    def test_cannot_leave_allowed(self):
        self.assertEqual(self.d['allowed'], ['wait'])
        r = self.hold(fake('buy'))
        self.assertEqual((r['pick'], r['by'], r['seats']), ('wait', 'rule', {}))

    def test_invented_number_is_refused(self):
        r = self.hold(fake('wait', line='목표가 777달러까지 기다리세요.'))
        self.assertEqual(r['by'], 'rule')
        self.assertIn('777', r['errors']['chair'])

    def test_known_numbers_pass(self):
        self.assertEqual(self.hold(fake('wait', line='종가가 105달러를 넘으면 사세요.'))['by'], 'chair_top')

    def test_all_models_down(self):
        e = RuntimeError('한도')
        r = self.hold(fake('wait', astra=e, neon=e, chair=e, chair_top=e))
        self.assertEqual((r['pick'], r['by']), ('wait', 'rule'))
        self.assertTrue(r['line'])

    def test_question_text_not_sent(self):
        seen = []
        ok = fake('wait')
        self.hold(lambda who, s, u, t: seen.append(s + u) or ok(who, s, u, t))
        self.assertNotIn('들고', ''.join(seen))


class Score(unittest.TestCase):
    """값을 손으로 셈할 수 있는 시세: 시작 시가 100, 종가는 날마다 정해진 비율로 간다."""

    @staticmethod
    def bars(step, n=90, start='2030-01-01'):
        d, out, px = dt.date.fromisoformat(start), [], 100.0
        while len(out) < n:
            if d.weekday() < 5:
                out.append({'date': d.isoformat(), 'open': px, 'close': px + step, 'adjclose': px + step})
                px += step
            d += dt.timedelta(days=1)
        return out

    def row(self, pick='buy', at='2030-01-08T09:00:00+09:00', rule=None, **kw):
        return {'id': at, 'at': at, 'subject': STOCK, 'kind': 'entry', 'pick': pick, 'decision': {'answer': rule or pick}, 'signals': {}, **kw}

    def grade(self, *rows, stock=1, market=0):
        px = {'TEST': self.bars(stock), 'SPY': self.bars(market)}
        return score.grade(rows, px.get)

    def test_starts_at_next_open(self):
        # 한국 1/8 09:00은 뉴욕 1/7 저녁 → 1/8 정규장 시가부터
        g = self.grade(self.row())[0]
        self.assertEqual((g['start'], g['days']), ('2030-01-08', 20))
        # 뉴욕 장중(한국 1/9 00:00)에 낸 답은 이미 지난 1/8 시가가 아니라 1/9 시가부터
        self.assertEqual(self.grade(self.row(at='2030-01-09T00:00:00+09:00'))[0]['start'], '2030-01-09')

    def test_gain_by_hand(self):
        g = self.grade(self.row())[0]
        # 1/1부터 하루 1씩: 1/8은 여섯째 날이라 시가 105, 20일째 종가 125
        self.assertAlmostEqual(g['gain'], 125 / 105 - 1, places=4)
        self.assertTrue(g['hit'])

    def test_hit_sides(self):
        self.assertFalse(self.grade(self.row('avoid'))[0]['hit'])
        self.assertTrue(self.grade(self.row('avoid'), stock=-.5)[0]['hit'])
        self.assertIsNone(self.grade(self.row('wait'))[0]['hit'])
        self.assertFalse(self.grade(self.row(), stock=.1, market=1)[0]['hit'])   # 올랐어도 시장보다 못했으면 틀림

    def test_index_fund_is_compared_with_zero(self):
        r = self.row('hold', subject={'type': 'etf', 'ticker': 'SPY', 'name': 'SPY'})
        self.assertTrue(self.grade(r, market=1)[0]['hit'])

    def test_unknown_and_unfinished_are_not_graded(self):
        self.assertEqual(self.grade(self.row('unknown')), [])
        self.assertEqual(self.grade(self.row(at='2031-01-08T09:00:00+09:00')), [])

    def test_repeats_count_once(self):
        a, b = self.row(), self.row(at='2030-01-10T09:00:00+09:00')
        self.assertEqual(len([g for g in self.grade(a, b) if g['who'] == 'sent' and g['days'] == 20]), 1)

    def test_macro_is_judged_on_the_market(self):
        r = self.row('buy', signals={'macro': sig('macro', 'avoid'), 'technical': sig('technical', 'buy')})
        by = {g['who']: g for g in self.grade(r, stock=1, market=-.5) if g['days'] == 20}
        self.assertTrue(by['macro']['hit'])
        self.assertEqual(by['macro']['ticker'], 'SPY')
        self.assertTrue(by['technical']['hit'])

    def test_report(self):
        self.assertIn('아직 채점할 때가', score.report([]))
        t = score.report(self.grade(self.row()))
        self.assertIn('이릅니다', t)
        self.assertNotIn('맞은 비율', t)


class Estimate(unittest.TestCase):
    def test_repeated_lines_show_once(self):
        s = sig('technical')
        s['detail'] = {'sections': [{'title': '또', 'lines': [s['evidence'][0]['text'], '새 줄']}, {'title': '다시', 'lines': [s['evidence'][0]['text']]}]}
        t = render.single(STOCK, 'technical', s, policy.read(s, NOW), ['entry'])
        self.assertEqual(t.count(render.esc(s['evidence'][0]['text'])), 1)
        self.assertIn('새 줄', t)
        self.assertNotIn('<b>다시</b>', t)

    def test_unmeasured_chance_has_no_percent(self):
        s = sig('technical', kind='estimate', n=None, base=None)
        t = render.single(STOCK, 'technical', s, policy.read(s, NOW), ['entry'])
        self.assertIn('적중률은 아직 없습니다', t)
        self.assertNotIn('맞을 확률', t)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = self.dir.name
        self.app = os.path.join(self.root, 'app.py')
        with open(self.app, 'w', encoding='utf-8') as f:
            f.write("import sys,json,os\nn=sys.argv[1]\n"
                    "p=os.path.join(os.path.dirname(os.path.abspath(__file__)),n+'.json')\nprint(open(p,encoding='utf-8').read())\n")
        self.put(**{n: example(n) for n in contract.ENGINES})
        self.cfg = {**CFG, 'cwd': self.root, 'engines': {n: ['{python}', self.app, n] for n in contract.ENGINES}}
        uni = resolve.Universe([('TEST', ['예시전자']), ('OTHR', ['다른회사'])])
        self.pb = core.PB(self.cfg, uni, core.Journal(os.path.join(self.root, 'state')), clock=lambda: NOW)

    def tearDown(self):
        self.dir.cleanup()

    def put(self, **sigs):
        for n, s in sigs.items():
            with open(os.path.join(self.root, n + '.json'), 'w', encoding='utf-8') as f:
                json.dump(s, f, ensure_ascii=False)

    def rows(self):
        with open(os.path.join(self.root, 'state', 'answers.jsonl'), encoding='utf-8') as f:
            return [json.loads(x) for x in f]

    def test_answer(self):
        seen = []
        out = self.pb.handle('예시전자 사 말아?', seen.append)
        self.assertEqual(len(out), 1)
        self.assertIn('기다리세요', out[0])
        self.assertIn('1월 15일', out[0])
        self.assertEqual(len(seen), 3)
        self.assertEqual(self.rows()[0]['pick'], 'wait')

    def test_single_engine_is_complete(self):
        s = example('technical')
        s['detail'] = {'sections': [{'title': '지지와 저항', 'lines': ['92달러 <지지>']}], 'url': 'https://example.com/?a=1&b=2'}
        self.put(technical=s)
        os.remove(os.path.join(self.root, 'macro.json'))                 # 다른 앱이 죽어도 상관없다
        out = self.pb.handle('예시전자 차트만 봐줘')
        self.assertEqual(len(out), 1)
        for x in s['evidence'] + s['counter'] + s['triggers']:
            self.assertIn(x['text'], out[0])
        self.assertIn('92달러 &lt;지지&gt;', out[0])
        self.assertIn('a=1&amp;b=2', out[0])
        self.assertEqual(self.pb.journal.waits(), {})

    def test_journal_can_be_scored(self):
        self.pb.handle('예시전자 사 말아?')
        self.pb.handle('예시전자 차트만 봐줘')
        px = {'TEST': Score.bars(1), 'SPY': Score.bars(0)}
        who = {g['who'] for g in score.grade(self.rows(), px.get)}
        self.assertLessEqual({'sent', 'rule', 'macro', 'technical', 'fundamental'}, who)

    def test_market_question_uses_macro_only(self):
        out = self.pb.handle('지금 시장 들어가도 돼?')
        self.assertIn('데드캣 반등 의심', out[0])

    def test_wrong_company_result_is_dropped(self):
        out = self.pb.handle('다른회사 살까?')
        self.assertIn('답을 미룹니다', out[0])
        self.assertIn('다른 종목', self.rows()[0]['engine_errors']['technical'])

    def test_follow(self):
        self.pb.handle('예시전자 살까?')
        self.assertEqual(self.pb.follow(), [])           # 아직 그대로면 조용히
        self.put(**{n: sig(n) for n in contract.ENGINES})
        got = self.pb.follow()
        self.assertEqual(len(got), 1)
        self.assertIn('사세요', got[0])
        self.assertEqual(self.pb.journal.waits(), {})
        self.assertEqual(self.pb.follow(), [])           # 두 번 울리지 않는다

    def test_limit_and_unknown(self):
        self.assertEqual(self.pb.handle('없는회사 살까?'), [render.UNKNOWN])
        self.assertEqual(self.pb.handle('안녕'), [render.HELP])
        self.pb.cfg['daily_limit'] = 0
        self.assertIn('모두 썼습니다', self.pb.handle('예시전자 살까?')[0])

    def test_engine_crash(self):
        with open(self.app, 'w', encoding='utf-8') as f:
            f.write('raise SystemExit(1)')
        self.assertIn('답을 미룹니다', self.pb.handle('예시전자 살까?')[0])


class Telegram(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.calls, self.inbox = [], []

        class P:
            def handle(self, text, show):
                show('보는 중')
                return ['답: ' + text]

            def follow(self):
                return []

        def api(method, **a):
            self.calls.append((method, a))
            if method == 'getUpdates':
                return self.inbox.pop(0) if self.inbox else []
            return {'message_id': 9}
        self.bot = telegram.Bot(api, P(), self.dir.name, 'secret-code')

    def tearDown(self):
        self.bot.pool.shutdown()
        self.dir.cleanup()

    def msg(self, who, text, kind='private'):
        n = self.bot.st['offset']
        self.inbox.append([{'update_id': n, 'message': {'from': {'id': who}, 'chat': {'id': who, 'type': kind}, 'text': text}}])
        self.bot.step(0)
        self.bot.pool.submit(lambda: None).result()

    def sent(self):
        return [a['text'] for m, a in self.calls if m == 'sendMessage']

    def test_pair_then_answer(self):
        self.msg(1, '엔비디아 살까')
        self.assertEqual(self.sent(), [])
        self.msg(1, 'secret-code')
        self.msg(2, '엔비디아 살까')                       # 다른 사람
        self.msg(1, '엔비디아 살까', 'group')              # 방에서 온 글
        self.assertEqual(len(self.sent()), 1)
        self.msg(1, '엔비디아 살까')
        self.assertEqual(self.sent()[-1], '답: 엔비디아 살까')
        self.assertIn('deleteMessage', [m for m, _ in self.calls])

    def test_pair_locks(self):
        for i in range(telegram.PAIR_TRIES):
            self.msg(5, f'guess{i}')
        self.msg(5, 'secret-code')
        self.assertIsNone(self.bot.st['owner'])


if __name__ == '__main__':
    unittest.main()
