#!/usr/bin/env python3
"""python3 core/pb/test_pb.py  (망과 모델 없이 돈다)"""
import copy
import datetime as dt
import itertools
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board  # noqa: E402
import contract  # noqa: E402
import council  # noqa: E402
import pb as core  # noqa: E402
import note  # noqa: E402
import policy  # noqa: E402
import render  # noqa: E402
import resolve  # noqa: E402
import score  # noqa: E402
import telegram  # noqa: E402
import watch  # noqa: E402
import words  # noqa: E402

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


def setUpModule():
    policy.CHART_BLOCKS = True      # 막는 쪽의 규칙을 시험한다. 지금 쓰는 쪽은 ChartOnlyWarns에서 본다


class ChartOnlyWarns(unittest.TestCase):
    def setUp(self):
        policy.CHART_BLOCKS = False

    def tearDown(self):
        policy.CHART_BLOCKS = True

    def test_entry(self):
        for combo in itertools.product(contract.ENTRY, repeat=3):
            f, m, t = combo
            d = entry(trio(*combo))
            want = 'avoid' if f == 'avoid' else 'wait' if f == 'wait' or m == 'avoid' else 'buy'
            self.assertEqual((d['answer'], d['shut']), (want, ['macro'] if want == 'wait' and f == 'buy' else d['shut']), combo)
            if want == 'buy' and t != 'buy':
                self.assertIn('더 떨어질 수 있지만', d['why'])

    def test_etf_is_still_blocked(self):
        self.assertEqual(entry({**trio(t='avoid'), 'fundamental': None}, subject_type='etf')['answer'], 'wait')

    def test_holder(self):
        for f, m, t, want in (('hold', 'hold', 'sell', 'hold'), ('hold', 'trim', 'hold', 'trim'), ('hold', 'trim', 'sell', 'trim'), ('sell', 'hold', 'hold', 'sell')):
            self.assertEqual(holder(trio(f, m, t, 'holder'))['answer'], want, (f, m, t))

    def test_unpriced_risk_is_always_shown(self):
        s = trio()
        s['fundamental']['counter'].insert(0, {'text': '계산에 넣지 않은 위험: 대표가 물러납니다.', 'value': None, 'unit': None, 'source': '어닝콜', 'as_of': '2030-01-02'})
        d = entry(s)
        c = {**council.fallback(STOCK, s, d), 'doubt': '다른 까닭'}
        self.assertIn('⚠️ 계산에 넣지 않은 위험: 대표가', render.answer(STOCK, s, d, c))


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
        self.assertEqual((d['answer'], d['level'], d['split']), ('buy', '보통', []))

    def test_not_an_average(self):
        """둘이 사라고 해도 회사가 아니면 사지 않는다."""
        self.assertEqual(entry(trio(f='avoid'))['answer'], 'avoid')

    def test_gates(self):
        for f, m, t, want, lead in (('buy', 'avoid', 'buy', 'wait', 'macro'), ('buy', 'avoid', 'wait', 'wait', 'macro'),
                                    ('buy', 'buy', 'wait', 'wait', 'technical'), ('buy', 'buy', 'avoid', 'wait', 'technical'),
                                    ('wait', 'buy', 'buy', 'wait', 'fundamental')):
            d = entry(trio(f, m, t))
            self.assertEqual((d['answer'], d['lead']), (want, lead), (f, m, t))
            self.assertTrue(d['split'])

    def test_buy_only_when_every_gate_open(self):
        for combo in itertools.product(contract.ENTRY, repeat=3):
            f, m, t = combo
            self.assertEqual(entry(trio(*combo))['answer'] == 'buy', f == t == 'buy' and m != 'avoid')

    def test_light_market_warning_does_not_block(self):
        d = entry(trio(m='wait'))
        self.assertEqual((d['answer'], d['split']), ('buy', ['macro']))
        self.assertIn('더 싸게 사지는 못했습니다', d['why'])

    def test_wait_has_date(self):
        for combo in itertools.product(contract.ENTRY, repeat=3):
            d = entry(trio(*combo))
            if d['answer'] == 'wait':
                self.assertGreater(d['recheck'], NOW.date().isoformat())

    def test_two_closed_gates_need_both(self):
        s = {n: example(n) for n in contract.ENGINES}
        s['macro']['verdict']['entry'] = 'avoid'                         # 매크로는 사지 말라, 기술적은 기다리라고 함
        d = entry(s)
        self.assertEqual(set(d['shut']), {'macro', 'technical'})
        self.assertEqual({c['engine'] for c in d['conditions']}, {'macro', 'technical'})
        self.assertEqual(d['recheck'], '2030-01-15')                     # 둘 가운데 이른 날
        self.assertIn('모두 확인돼야', render.answer(STOCK, s, d, council.fallback(STOCK, s, d)))

    def test_recheck_never_says_sell(self):
        """펀더멘털이 근거를 다시 확인하는 회사(hc)는 팔라고 하지 않되, 새로 사는 답은 그대로다."""
        s = trio('sell', 'hold', 'hold', 'holder')
        plain = holder(s)
        self.assertIn(plain['answer'], ('sell', 'trim'))
        s['fundamental'] = {**s['fundamental'], 'hc': '이익률 비교를 다시 확인합니다.'}
        d = holder(s)
        self.assertEqual((d['answer'], d['withheld']), ('unknown', plain['answer']))
        self.assertIn('다시 확인', d['why'])
        self.assertEqual(policy.decide(s, 'entry', NOW)['answer'], policy.decide({**s, 'fundamental': {k: v for k, v in s['fundamental'].items() if k != 'hc'}}, 'entry', NOW)['answer'])

    def test_holder_sees_every_exit(self):
        d = holder({n: example(n) for n in contract.ENGINES})
        self.assertEqual({c['id'] for c in d['conditions']}, {'t2', 'f1'})

    def test_weak_signal_is_said_out_loud(self):
        s = trio()
        s['technical'] = sig('technical', p=.55, base=.54)
        d = entry(s)
        # 문턱 숫자를 아직 시험하지 않아 막지는 않고, 약하다는 사실을 함께 말한다
        self.assertEqual((d['answer'], d['level'], d['weak']), ('buy', '낮음', ['technical']))
        self.assertIn('뚜렷이 낫지 않았습니다', render.answer(STOCK, s, d, council.fallback(STOCK, s, d)))

    def test_company_answer_says_what_it_means(self):
        # 봉인 시험에서 고르는 힘이 탈락했으므로 '사세요'가 오를 종목이라는 말로 읽히면 안 된다
        for v, word, than in (('buy', '더 오른다는 뜻이 아닙니다', '나았던 비율은 50.5%'), ('avoid', '곧 떨어진다는 뜻이 아닙니다', '못했던 비율은 50.5%')):
            s = trio(v)
            s['fundamental'] = sig('fundamental', v, p=.505, n=1165, kind='estimate')
            t = render.answer(STOCK, s, (d := entry(s)), council.fallback(STOCK, s, d))
            self.assertIn(word, t)
            self.assertIn(than, t)
            self.assertNotIn('펀더멘털 신호는', t)       # 같은 말을 두 번 하지 않는다
        s = trio('hold', 'hold', 'hold', 'holder')
        d = holder(s)
        self.assertNotIn('더 오른다는 뜻', render.answer(STOCK, s, d, council.fallback(STOCK, s, d)))
        s = trio('buy', 'avoid')                         # 시장이 막아 기다리라는 답에는 붙이지 않는다
        d = entry(s)
        self.assertNotIn('더 오른다는 뜻', render.answer(STOCK, s, d, council.fallback(STOCK, s, d)))

    def test_fundamental_alone_shows_sealed_result(self):
        s = sig('fundamental', p=.505, n=1165, kind='estimate')
        t = render.single(STOCK, 'fundamental', s, policy.read(s, NOW), ['entry'])
        self.assertIn('과거 비율 50.5%', t)
        self.assertNotIn('아직 없습니다', t)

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
        self.assertFalse(d['engines']['macro']['weak'])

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
                self.assertEqual((d['answer'], d['withheld']), ('unknown', 'buy'))

    def test_missing(self):
        for n in contract.ENGINES:
            self.assertEqual(entry({**trio(), n: None})['answer'], 'unknown')
        self.assertEqual(entry({**trio(f='avoid'), 'macro': None})['answer'], 'avoid')

    def test_etf_without_fundamental(self):
        d = entry({**trio(), 'fundamental': None}, subject_type='etf')
        self.assertEqual((d['answer'], d['level']), ('buy', '보통'))

    def test_partial_blocks_unless_harmless(self):
        s = trio()
        s['fundamental'] = sig('fundamental', status='partial', reason='현금흐름표가 빠졌습니다')
        self.assertEqual((entry(s)['answer'], entry(s)['withheld']), ('unknown', 'buy'))
        s['fundamental']['critical_missing'] = False
        self.assertEqual((entry(s)['answer'], entry(s)['level']), ('buy', '낮음'))

    def test_waits_for_earnings(self):
        s = trio()
        s['fundamental']['next_checks'] = [{'date': '2030-01-10', 'what': '분기 실적 발표'}]
        d = entry(s)
        self.assertEqual((d['answer'], d['recheck']), ('wait', '2030-01-10'))
        s['fundamental']['next_checks'][0]['date'] = '2030-01-20'
        self.assertEqual(entry(s)['answer'], 'buy')

    def test_bond_is_not_blocked_by_stock_market(self):
        for m in (trio(m='avoid')['macro'], None):
            d = entry({'technical': trio()['technical'], 'macro': m, 'fundamental': None}, subject_type='etf', stock_market=False)
            self.assertEqual((d['answer'], d['used']), ('buy', ['technical']))

    def test_fallback_line_never_contradicts(self):
        """기다리라면서 첫 줄에 사도 된다는 앱의 문장이 붙지 않는다."""
        for kind, picks in (('entry', contract.ENTRY), ('holder', contract.HOLDER)):
            for combo in itertools.product(picks, repeat=3):
                s = trio(*combo, kind)
                d = policy.decide(s, kind, NOW)
                line = council.fallback(STOCK, s, d)['line']
                for n in contract.ENGINES:
                    if s[n]['verdict'][kind] != d['answer']:
                        self.assertNotEqual(line, s[n]['verdict']['line'], (kind, combo))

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

    def test_two_weak_sells_do_not_sell(self):
        s = trio('hold', 'sell', 'sell', 'holder')
        for n in ('macro', 'technical'):
            s[n] = sig(n, 'wait', 'sell', p=.49, base=.52, n=100)
        self.assertEqual(holder(s)['answer'], 'hold')
        s['technical'] = sig('technical', 'wait', 'sell')
        self.assertEqual(holder(s)['answer'], 'trim')

    def test_sell_needs_both_fresh(self):
        for n in ('macro', 'technical'):
            s = trio('hold', 'sell', 'sell', 'holder')
            s[n] = sig(n, 'wait', 'sell', valid_until='2030-01-08T08:00:00+09:00')
            self.assertEqual((holder(s)['answer'], holder(s)['withheld']), ('unknown', 'sell'), n)

    def test_hold_needs_fresh_data(self):
        s = trio('hold', 'hold', 'hold', 'holder')
        s['technical'] = sig('technical', 'wait', 'hold', valid_until='2030-01-08T08:00:00+09:00')
        self.assertEqual(holder(s)['answer'], 'unknown')

    def test_short_swing_does_not_sell_all(self):
        s = trio('hold', 'sell', 'sell', 'holder')
        s['fundamental']['horizon_days'], s['technical']['horizon_days'] = [180, 365], [3, 5]
        self.assertEqual(holder(s)['answer'], 'trim')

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
                           ('코카콜라 살까', ['KO']), ('카카오 팔까?', ['035720.KS']), ('SOXL 사 말아', ['SOXL']), ('석스 콜, 엔비디아 살까?', ['NVDA']), ('석스콜 애플 사 말아', ['AAPL']), ('KODEX 200 살까', ['069500.KS'])):
            self.assertEqual(self.tickers(text), want, text)

    def test_etf(self):
        self.assertEqual(self.uni.subject('SCHD'), {**self.uni.subject('SCHD'), 'type': 'etf'})
        self.assertNotIn('stock_market', self.uni.subject('SCHD'))
        for t in ('TLT', 'GLD', '114800.KS'):
            self.assertIs(self.uni.subject(t).get('stock_market'), False, t)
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
        self.assertEqual(resolve.parse('석스 콜', self.uni)['subjects'], [])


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

    def test_no_model_when_the_apps_agree(self):
        d = {**self.d, 'split': []}
        r = council.hold(STOCK, self.s, d, lambda *a: self.fail('모델을 불렀음'), CFG)
        self.assertEqual((r['by'], r['skipped'], r['seats']), ('rule', '세 앱의 답이 같음', {}))
        render.answer(STOCK, self.s, d, r)

    def test_other_opinion_is_shown_but_does_not_decide(self):
        r = self.hold(fake('buy'))
        self.assertEqual((r['pick'], r['opinion'], r['by']), ('wait', 'buy', 'chair_top'))
        self.assertIn('다르게 봅니다: 사세요', render.answer(STOCK, self.s, self.d, r))
        self.assertEqual(self.hold(fake('hold'))['by'], 'rule')      # 팔까의 답을 살까에 고르면 버린다

    def test_split_opinions_are_said_as_split(self):
        c = {'pick': 'wait', 'opinion': 'wait', 'seats': {'astra': {'pick': 'buy'}, 'neon': {'pick': 'wait'}}}
        self.assertEqual(render.others('entry', c), ['검토한 AI의 의견은 갈렸습니다: 기다리세요 2, 사세요 1'])
        c['seats']['astra']['pick'] = 'wait'
        self.assertEqual(render.others('entry', c), [])

    def test_number_tricks(self):
        data = {'a': [{'text': '주가 150달러, 이익률 20%, 1년 새 -15%', 'value': -15, 'unit': '%'}], 'n': 60, 'confidence': {'p': .62}, 'd': '2030-01-08'}
        for text, bad in (('이익률이 20%입니다', []), ('150달러까지', []), ('150% 오릅니다', [150.0]), ('60%입니다', [60.0]), ('62%입니다', []),
                          ('15% 빠졌습니다', []), ('-20%입니다', [-20.0]), ('1월 8일', [])):
            self.assertEqual(council.foreign_numbers([text], data), bad, text)

    def test_seat_numbers_do_not_leak(self):
        seat = {'pick': 'wait', 'why': '777달러가 목표입니다.', 'objection': '', 'bad_evidence': []}
        self.assertEqual(self.hold(fake('wait', line='777달러까지 기다리세요.', astra=seat))['by'], 'rule')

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


class Spend(unittest.TestCase):
    def test_own_rows_are_added_to_the_shared_ledger_once(self):
        with tempfile.TemporaryDirectory() as d:
            hub, state = os.path.join(d, 'hub'), os.path.join(d, 'state')
            row = lambda i: json.dumps({'at': f'2026-12-2{i}', 'usd': 1}) + '\n'

            class CA:
                LEDGER, INBOX = hub, None

                def rows(month=None):
                    p = os.path.join(CA.LEDGER, 'm.jsonl')
                    return [json.loads(x) for x in open(p, encoding='utf-8')] if os.path.exists(p) else []
            for p, text in ((hub, row(1) + row(2)), (os.path.join(state, 'spend'), row(2) + row(3))):
                os.makedirs(p)
                with open(os.path.join(p, 'm.jsonl'), 'w', encoding='utf-8') as f:
                    f.write(text)
            council.own_ledger(CA, state)
            self.assertEqual(sum(r['usd'] for r in CA.rows()), 3)
            self.assertEqual(CA.LEDGER, os.path.join(state, 'spend'))      # 새 줄은 상태 폴더에만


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
        return {'id': at, 'at': at, 'subject': STOCK, 'kind': kw.pop('kind', 'entry'), 'decision': {'answer': pick, 'policy': 'p'}, 'council': {'opinion': rule}, 'signals': {}, **kw}

    def grade(self, *rows, stock=1, market=0):
        px = {'TEST': self.bars(stock), 'SPY': self.bars(market)}
        return score.grade(rows, px.get)[0]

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
        r = self.row('hold', kind='holder', subject={'type': 'etf', 'ticker': 'SPY', 'name': 'SPY'})
        self.assertTrue(self.grade(r, market=1)[0]['hit'])

    def test_putting_off_counts_as_cash(self):
        g = self.grade(self.row('unknown'))[0]
        self.assertEqual((g['hit'], g['did']), (None, 0.0))
        self.assertLess(g['saved'], 0)      # 오른 장에서 미룬 값은 손해로 남는다

    def test_wait_then_buy(self):
        a, b = self.row('wait'), self.row('buy', at='2030-01-15T09:00:00+09:00')
        g = next(g for g in self.grade(a, b) if g['pick'] == 'wait' and g['days'] == 20)
        self.assertAlmostEqual(g['did'], 125 / 110 - 1, places=4)      # 1/15 시가 110에 사서 같은 끝 값 125까지
        self.assertAlmostEqual(g['gain'], 125 / 105 - 1, places=4)
        self.assertEqual(self.grade(a)[0]['did'], 0.0)

    def test_dead_stock_is_reported(self):
        px = {'TEST': self.bars(-1, n=12), 'SPY': self.bars(0)}
        g, cut = score.grade([self.row()], px.get)
        self.assertEqual((g, {c['ticker'] for c in cut}), ([], {'TEST'}))
        self.assertIn('TEST', score.report(g, cut))

    def test_council_opinion_is_paired(self):
        t = score.report(self.grade(self.row('wait', rule='buy')))
        self.assertIn('AI 의견이 달랐던 1번', t)

    def test_unfinished_is_not_graded(self):
        self.assertEqual(self.grade(self.row(at='2031-01-08T09:00:00+09:00')), [])

    def test_repeats_count_once(self):
        a, b = self.row(), self.row(at='2030-01-10T09:00:00+09:00')
        self.assertEqual(len([g for g in self.grade(a, b) if g['who'] == 'rule' and g['days'] == 20]), 1)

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
        self.assertNotIn('과거 비율', t)


class NoVerdict(unittest.TestCase):
    def test_company_that_cannot_be_valued_is_not_wait(self):
        f = sig('fundamental')
        f['verdict'].update(entry='wait', holder='hold')
        f.update(status='partial', reason='한 가지 식으로 값을 재지 않습니다.')
        d = policy.decide({'fundamental': f, 'macro': sig('macro'), 'technical': sig('technical')}, 'entry', NOW)
        self.assertEqual((d['answer'], d['lead']), ('unknown', 'fundamental'))
        self.assertIn('재지 않습니다.', d['why'])
        self.assertNotIn('..', d['why'])


class KoreanChart(unittest.TestCase):
    def setUp(self):
        self.s = sig('technical')
        self.s['subject'] = {'type': 'stock', 'ticker': '005930.KS', 'name': '삼성전자'}
        self.s.update(status='partial', critical_missing=False, reason='국내에서는 가려내지 못했습니다.')
        self.sub = {'type': 'etf', 'ticker': '005930.KS', 'name': '삼성전자'}

    def test_never_moves_the_answer(self):
        for kind in ('entry', 'holder'):
            d = policy.decide({'technical': self.s, 'macro': sig('macro')}, kind, NOW, 'etf')
            self.assertEqual(d['answer'], 'unknown')

    def test_alone_shows_shape_without_advice(self):
        t = render.single(self.sub, 'technical', self.s, policy.read(self.s, NOW), ['entry', 'holder'])
        self.assertIn(render.esc(self.s['reason']), t)
        self.assertIn(render.esc(self.s['evidence'][0]['text']), t)
        for x in ('새로 산다면:', '갖고 있다면:', '과거 비율'):
            self.assertNotIn(x, t)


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

    def test_same_facts_ask_the_models_once(self):
        calls, ok = [], fake('wait')
        self.pb.ask = lambda who, *a: calls.append(who) or ok(who, *a)
        a, n = self.pb.handle('예시전자 사 말아?'), len(calls)
        self.assertGreater(n, 0)
        self.assertEqual((self.pb.handle('예시전자 사 말아?'), len(calls)), (a, n))
        s = example('technical')
        s['verdict']['line'] = '바뀐 문장입니다.'
        self.put(technical=s)
        self.pb.handle('예시전자 사 말아?')
        self.assertGreater(len(calls), n)   # 자료가 바뀌면 다시 묻는다

    def test_failed_council_is_asked_again(self):
        calls = []
        def bad(who, *a):
            calls.append(who)
            raise RuntimeError('막힘')
        self.pb.ask = bad
        self.pb.handle('예시전자 사 말아?'); n = len(calls); self.pb.handle('예시전자 사 말아?')
        self.assertEqual(len(calls), 2 * n)

    def test_answer(self):
        seen = []
        out = self.pb.handle('예시전자 사 말아?', seen.append)
        self.assertEqual(len(out), 1)
        self.assertIn('기다리세요', out[0])
        self.assertIn('1월 31일', out[0])
        self.assertEqual(len(seen), 3)
        self.assertEqual(self.rows()[0]['pick'], 'wait')

    def test_wait_says_what_it_waits_for(self):
        """펀더멘털 때문에 기다리는 회사는 가격, 어닝콜, 실적 가운데 무엇을 기다리는지 말한다. 답(wait)은 그대로다"""
        s = trio(f='wait')
        for w, word in council.WAITS.items():
            s['fundamental'] = {**s['fundamental'], 'waits': {'why': w, **({'px': 80.56, 'far': -.427} if w == 'price' else {})}}
            d = entry(s)
            self.assertEqual((d['answer'], d['lead']), ('wait', 'fundamental'))
            t = render.answer(STOCK, s, d, council.fallback(STOCK, s, d))
            if w == 'moat':                                # 어닝콜은 정책이 확인을 통과 못 했다고 본 회사에만 말한다
                self.assertNotIn(word, t)
                continue
            self.assertIn(f'<b>{word}</b>', t)
            self.assertIn('오늘은 사지 마세요.', t)
            self.assertEqual('80.56달러이고, 거기까지 42.7% 더' in t, w == 'price')
        s = trio(m='wait')                                 # 시장 때문에 기다릴 때는 이유를 붙이지 않는다
        s['fundamental'] = {**s['fundamental'], 'waits': {'why': 'price'}}
        self.assertNotIn('가격을 기다리세요', render.answer(STOCK, s, (d := entry(s)), council.fallback(STOCK, s, d)))

    def test_known_bad_data_is_held_back(self):
        self.put(**trio())
        self.assertIn('사세요', self.pb.handle('예시전자 살까?')[0])
        self.cfg['hold'] = {'fundamental': {'TEST': '매출 자료를 고치는 중입니다'}}
        out = self.pb.handle('예시전자 살까?')[0]
        self.assertIn('답을 미룹니다', out)
        self.assertIn('매출 자료를 고치는 중입니다', out)
        self.assertNotIn('사도 됨 · ' + example('fundamental')['verdict']['label'], out)
        only = self.pb.handle('예시전자 펀더멘털 어때?')[0]
        self.assertIn('답을 미룹니다', only)
        self.assertNotIn(example('fundamental')['verdict']['line'], only)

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
        who = {g['who'] for g in score.grade(self.rows(), px.get)[0]}
        self.assertLessEqual({'rule', 'macro', 'technical', 'fundamental'}, who)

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

    def test_question_survives_restart(self):
        self.msg(1, 'secret-code')
        path = self.bot.path
        for tries, want in ((1, '답: 엔비디아 살까'), (2, '질문 하나를 두 번 답하다가 멈췄습니다')):
            with open(path, encoding='utf-8') as f:
                st = json.load(f)
            st['pending'] = [{'id': 7, 'text': '엔비디아 살까', 'tries': tries}]     # 답하던 중에 꺼진 상태
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(st, f)
            again = telegram.Bot(self.bot.api, self.bot.pb, self.dir.name, '')
            again.pool.shutdown()
            self.assertIn(want, self.sent()[-1])
            with open(path, encoding='utf-8') as f:
                self.assertEqual(json.load(f)['pending'], [])

    def test_pair_locks(self):
        for i in range(telegram.PAIR_TRIES):
            self.msg(5, f'guess{i}')
        self.msg(5, 'secret-code')
        self.assertIsNone(self.bot.st['owner'])



class Note(unittest.TestCase):
    def setUp(self):
        self.uni = resolve.Universe([('GANA', ['가나전자']), ('DARA', ['다라바이오'])])
        self.d = tempfile.mkdtemp()

    def say(self, text):
        return note.take(text, self.uni, self.d)

    def kept(self):
        return note.diary().view(self.d)['notes']

    def test_questions_pass_through(self):
        for q in ('가나전자 사 말아?', '가나전자 샀는데 팔까?', '지금 뭐 사?', '가나전자 차트만', '가나전자 들고 있는데 어때'):
            self.assertIsNone(self.say(q), q)
        self.assertEqual(self.kept(), [])

    def test_write_add_undo(self):
        out = self.say('가나전자 샀어, 다라바이오보다 실적이 좋아서')
        self.assertIn('가나전자 (GANA) · 샀어요', out[0])
        self.assertIn('조건', out[0])
        self.assertNotIn('틀렸다고 볼 조건도', self.say('조건 매출이 꺾이면 판다')[0])
        n, = self.kept()
        self.assertEqual((n['ticker'], n['tags'], n['stop'], n['via']), ('GANA', ['earn'], '매출이 꺾이면 판다', 'telegram'))
        self.assertIn('지웠습니다', self.say('지워')[0])
        self.assertEqual(self.kept(), [])
        self.assertIn('없습니다', self.say('지워')[0])

    def test_unsure_is_not_written(self):
        self.assertIn('한 종목씩', self.say('가나전자 다라바이오 팔았어')[0])
        self.assertIn('찾지 못해', self.say('없는회사 샀어')[0])
        self.assertEqual(self.kept(), [])
        self.assertEqual(note.take('가나전자 샀어', self.uni, self.d + '/none'), [note.NO_ROOM])

    def test_last_night(self):
        self.say('어젯밤에 가나전자 팔았어 비싸서')
        self.assertIn('on', self.kept()[0])


class Blend(unittest.TestCase):
    W = {'f': .2, 't': .4, 'm': .4}

    def test_place_is_the_plain_weighted_sum(self):
        import blend
        x = blend.place(self.W, {'f': 80, 't': 90, 'm': 55})
        self.assertEqual(x['value'], 74)
        self.assertEqual([p['points'] for p in x['parts']], [16, 36, 22])

    def test_lead_gene_uses_growth_and_margin_only(self):
        import blend
        w = blend.weights({'lead': {'f': .5, 'n': .5}}, {'stress': 1})
        n = blend.change({'growth': 90, 'margin': 40})
        self.assertEqual((w, n, blend.change({'growth': 90, 'margin': 40}, 'sell')), ({'f': .5, 'n': .5}, 70, 30))
        self.assertEqual(blend.place(w, {'f': 60, 'n': n, 't': 0, 'm': 0})['value'], 65)

    def test_weights_sum_to_one_and_follow_stress(self):
        import blend
        g = {'split': 'stress', 'share': {'calm': .7, 'tense': .3}}
        day = {'above': True, 'rough': False, 'bear': False}
        calm, tense = blend.weights(g, {**day, 'stress': 0}), blend.weights(g, {**day, 'stress': 1})
        self.assertAlmostEqual(sum(calm.values()), 1)
        self.assertAlmostEqual(calm['m'], .25)
        self.assertAlmostEqual(tense['m'], .40)
        self.assertGreater(calm['f'], tense['f'])

    def test_learn_shrinks_when_unsure(self):
        import blend
        day = {'above': True, 'rough': False, 'bear': False, 'stress': .5}
        sure = blend.learn('one', 'low60', [{'day': day, 'edge': .3 + .01 * (i % 2)} for i in range(60)])['all']
        noisy = blend.learn('one', 'low60', [{'day': day, 'edge': .02 + (1 if i % 2 else -1)} for i in range(60)])['all']
        self.assertGreater(sure, .79)
        self.assertLess(abs(noisy - .5), .02)

    def test_days_use_only_the_past(self):
        import blend
        px = [(f'd{i:05d}', 100 + i * .01 + (i * 7919 % 13)) for i in range(1100)]
        credit = {d: 1 + (i * 31 % 17) / 100 for i, (d, _) in enumerate(px)}
        self.assertEqual(blend.days(px, credit)['d01000'], blend.days(px[:1001], credit)['d01000'])


class Words(unittest.TestCase):
    """화면에 나가는 말: 숫자는 그대로, 만든 쪽만 아는 말은 없이"""
    SAID = ('지금 값 147달러에 사면 해마다 약 7%를 기대할 수 있는 값으로 추정합니다. 기준선에 바짝 붙어 있어 작은 변화에도 답이 바뀔 수 있습니다. 연 9%를 기대하려면 80.3달러 아래여야 합니다.',
            '80.3달러 아래로 내려오면 연 9%를 기대할 수 있는 값입니다.', '오름세가 깨졌습니다. 종가가 $255.78 위로 돌아오기 전에는 사지 마세요.',
            '오름세가 살아 있습니다. 다음 장이 열릴 때 사고, 종가가 $1,433.90 아래로 내려가면 파세요.',
            '반등이 진짜인지 아직 가릴 수 없습니다(바닥 49%, 데드캣 51%). 새로 사는 것은 기다릴 장이고, 가진 주식은 그대로 둘 때입니다.')

    def test_numbers_stay(self):
        for x in self.SAID:
            y = words.plain(x)
            self.assertNotEqual(x, y)
            self.assertEqual(sorted(re.findall(r'[\d.,]*\d', x)), sorted(re.findall(r'[\d.,]*\d', y)))
            self.assertEqual(words.plain(y), y)            # 두 번 거쳐도 같다

    def test_no_inside_words_on_screen(self):
        with open(os.path.join(HERE, '..', '..', 'pb', 'app.js'), encoding='utf-8') as f:
            shown = re.sub(r'/\*.*?\*/|//[^\n]*', '', f.read(), flags=re.S)
        for w in ('까닭', '세 앱', '곧 바뀜', '긴장도', '견줌', '방아쇠'):
            self.assertNotIn(w, shown)

    def test_direction_word(self):
        up, down = {'metric': 'price:T', 'op': '>='}, {'metric': 'price:T', 'op': '<'}
        self.assertEqual(watch.pricey('fundamental', up, 'wait', 'avoid'), '비싸져서 ')
        self.assertEqual(watch.pricey('fundamental', down, 'wait', 'buy'), '싸져서 ')
        self.assertEqual(watch.pricey('technical', up, 'wait', 'buy'), '')


class Ready(unittest.TestCase):
    """점수판은 타점이 이미 계산한 답을 읽는다. 묵었거나 덜 된 것은 읽지 않는다"""

    def test_only_fresh_and_whole(self):
        with tempfile.TemporaryDirectory() as d:
            for t, over in (('AAA', {}), ('OLD', {'valid_until': NOW - dt.timedelta(hours=1)}), ('BAD', {'schema': 'x'})):
                x = {**sig('technical'), 'chart': {'c': [1]}, 'subject': {'type': 'stock', 'ticker': t, 'name': t}}
                x.update({k: v.isoformat() if hasattr(v, 'isoformat') else v for k, v in over.items()})
                with open(f'{d}/{t}.json', 'w', encoding='utf-8') as f:
                    json.dump(x, f)
            got = board.ready([{'ticker': t} for t in ('AAA', 'OLD', 'BAD', 'NONE')], NOW, d)
        self.assertEqual(list(got), ['AAA'])
        self.assertNotIn('chart', got['AAA'])


class Ahead(unittest.TestCase):
    """무엇이 일어나면 답이 바뀌나"""
    CALM = [100 + (i % 2) for i in range(61)]

    def setUp(self):
        policy.CHART_BLOCKS = False

    def tearDown(self):
        policy.CHART_BLOCKS = True

    def world(self, *t, **kw):
        s = trio(**kw)
        for k in s:
            s[k]['triggers'], s[k]['next_checks'] = [], []
        s['technical']['detail'] = {'numbers': {'close': 100}}
        for k, effect, op, value in t:
            s[k]['triggers'].append({'id': f'x{value}', 'effect': effect, 'metric': 'price:TEST', 'op': op, 'value': value, 'basis': 'close', 'days': 1, 'expires': None, 'text': '앱이 쓴 문장'})
            assert not contract.check(s[k]), contract.check(s[k])
        return s

    def see(self, s, d):
        return watch.ahead(s, d, NOW, prices=lambda t: self.CALM)

    def test_says_the_combined_answer_not_the_app(self):
        s = self.world(('technical', 'entry_avoid', '<', 98), ('fundamental', 'entry_avoid', '>', 110))
        near, far = self.see(s, entry(s))
        self.assertEqual((near['k'], far['k']), ('risk', 'answer'))      # 차트만 꺾여서는 답이 바뀌지 않는다
        self.assertIn('사지 마세요', far['then'])
        self.assertAlmostEqual(near['gap'], -.02)
        self.assertGreater(near['p'], far['p'])

    def test_nearer_value_wins_and_far_is_dropped(self):
        s = self.world(('fundamental', 'entry_avoid', '>', 130), ('fundamental', 'entry_avoid', '>', 120), ('fundamental', 'holder_sell', '>', 400))
        got = self.see(s, entry(s))
        self.assertEqual([x['what'] for x in got], ['$120.00 위에서 마감하면'])
        s = self.world(('fundamental', 'entry_avoid', '>', 250), ('fundamental', 'entry_avoid', '>', 260))
        self.assertEqual(self.see(s, entry(s)), [])         # 너무 멀어 뺀 값이 둘이어도 멈추지 않는다

    def test_expired_and_unanswered(self):
        s = self.world(('technical', 'entry_avoid', '<', 98))
        s['technical']['triggers'][0]['expires'] = '2030-01-07'
        self.assertEqual(self.see(s, entry(s)), [])
        s['fundamental'] = None
        self.assertEqual(self.see(s, entry(s)), [])

    def test_line_whose_answer_is_unknown_is_left_out(self):
        """2026-12-23 03:54: 차트 자료가 빈 회사 하나에서 멈춰 점수판 전체가 만들어지지 않았다"""
        s = self.world(('fundamental', 'entry_buy', '<', 90), f='wait')
        s['fundamental']['detail'] = {'when': [{'to': 'buy', 'ans': '사세요', 'id': 'price', 'what': '값', 'now': '1', 'line': '2', 'gap': '', 'near': .4, 'when': 'price', 'x': 90}]}
        s['technical'] = None
        d = entry(s)
        self.assertEqual(d['answer'], 'wait')
        self.assertEqual(self.see(s, d), [])

    def test_earnings_date_is_last(self):
        s = self.world(('technical', 'entry_avoid', '<', 98))
        s['fundamental']['next_checks'] = [{'date': '2030-02-20', 'what': '실적 발표(어림)'}]
        self.assertEqual([x['by'] for x in self.see(s, entry(s))], [None, '2030-02-20'])

    def test_when_lines_from_the_company_app(self):
        s = self.world(('fundamental', 'entry_avoid', '>', 150))
        row = lambda ans, near, when='report', **kw: {'to': 'careful', 'ans': ans, 'id': 'g', 'what': f'{ans} {near}', 'now': '1', 'line': '2', 'gap': '', 'near': near, 'when': when, **kw}  # noqa: E731
        s['fundamental']['detail'] = {'when': [row('기다리세요', .9, 'price', x=130), row('비쌉니다', 1.5, 'price', x=150), row('일부 줄이세요', 2, 'price', x=180),
                                               row('기다리세요', 1.2), row('비쌉니다', .4), row('파세요', .1)]}
        d = entry(s)
        self.assertEqual([(o['what'], o['then']) for o in self.see(s, d)], [('$130.00 위에서 마감하면', '비싸져서 "기다리세요"로 바뀝니다'), ('$150.00 위에서 마감하면', '비싸져서 "사지 마세요"로 바뀝니다')])
        self.assertEqual([(o['what'], o['to']) for o in watch.report(s, d, NOW)], [('비쌉니다 0.4', 'avoid'), ('기다리세요 1.2', 'wait')])   # 가진 사람의 줄은 섞이지 않는다
        self.assertEqual([o['to'] for o in watch.report(s, holder(s), NOW)], ['sell'])

    def test_shown_right_after_the_answer(self):
        s = self.world(('technical', 'entry_avoid', '<', 98))
        d = entry(s)
        text = render.answer(STOCK, s, d, council.fallback(STOCK, s, d), None, self.see(s, d))
        self.assertLess(text.index('사세요'), text.index('답이 바뀌는 때'))
        self.assertLess(text.index('답이 바뀌는 때'), text.index('회사 가치  '))
        self.assertIn('지금보다 2.0% 낮은 가격, 비슷하게 출렁이던 회사가 과거 한 달 안에 이만큼 움직인 일은 100번 중', text)

    def test_chance(self):
        v = watch.shake(self.CALM)
        self.assertLess(watch.reach(-.001, v), .9)         # 바로 앞의 값도 종가로는 안 닿을 수 있다
        odds = [watch.reach(-g / 100, v) for g in range(1, 40)]
        self.assertEqual(odds, sorted(odds, reverse=True))
        self.assertLess(odds[-1], .01)

    def test_monthly_closes_are_refused(self):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, 'ta', 'data', 't'))
            hub, watch.HUB = watch.HUB, root
            try:
                for step, ok in ((1, True), (30, False)):
                    days = [(dt.date(2020, 1, 1) + dt.timedelta(step * i)).isoformat() for i in range(61)]
                    with open(os.path.join(root, 'ta', 'data', 't', 'TEST.json'), 'w') as f:
                        json.dump({'chart': {'t': days, 'c': self.CALM}}, f)
                    self.assertEqual(watch.closes('TEST') is not None, ok)
            finally:
                watch.HUB = hub


class Ranking(unittest.TestCase):
    def table(self):
        def row(t, v, a='buy', c='buy'):
            s = {'f': v, 't': 100 - v, 'm': 55}
            return {'t': t, 'n': t, 'f': a, 'c': c, 'buy': {'a': a, 'v': v, 's': s}, 'sell': {'a': 'hold', 'v': 5, 's': s}}
        import board
        rows = board.rank([row('BBB', 80, c='avoid'), row('AAA', 90), row('CCC', 95, 'wait')])
        return {'asof': '2026-12-21', 'rows': rows, 'sets': {'ndx100': ['CCC'], 'top50': []}, 'weights': Blend.W, 'season': {'name': '긴장', 'stress': .9}}

    def test_order_and_warning(self):
        text = render.ranking(self.table(), 'buy')
        self.assertLess(text.index('AAA'), text.index('BBB'))
        self.assertNotIn('CCC', text)
        self.assertIn('차트가 꺾임', text)
        self.assertNotIn('급락 위험', text)                              # 비율이 없으면 급락 위험을 말하지 않는다
        self.assertIn('확인되지 않았습니다', text)

    def test_strength_never_touches_the_answer(self):
        import council
        h = council.how
        self.assertEqual([h('entry', 'buy', c, r, .11) for c, r in (('buy', .05), ('avoid', .05), ('buy', .29), ('avoid', .29))], ['once', 'once', 'once', 'split'])
        self.assertEqual([h('holder', a, c, fund=f) for a, c, f in (('sell', 'avoid', 'sell'), ('trim', 'avoid', 'sell'), ('sell', 'buy', 'sell'), ('trim', 'avoid', 'trim'))], ['now', 'cut', None, None])
        self.assertIsNone(h('entry', 'wait', 'avoid', .29, .11))
        b = {**self.table(), 'crash': .11}
        for r in b['rows']:
            r['cr'] = .29
        lines = render.ranking(b, 'buy').split('\n')
        after = lambda t: lines[next(i for i, x in enumerate(lines) if t in x) + 1]  # noqa: E731
        self.assertIn('두 번에 나눠 사세요', after('BBB'))
        self.assertIn('한 번에 사도 됩니다', after('AAA'))

    def test_strength_reaches_the_telegram_answer(self):
        def said(kind, f, chart, rate, p=.62):
            s = trio()
            s['fundamental'] = sig('fundamental', **({'entry': 'avoid', 'holder': f} if kind == 'holder' else {'entry': f}), p=p)
            s['technical']['verdict'].update(entry=chart, holder='sell' if chart == 'avoid' else 'hold')
            s['technical']['detail'] = {'risk': {'rate': rate, 'base': .11, 'text': '비율'}}
            d = policy.decide(s, kind, NOW)
            return render.answer(STOCK, s, d, council.fallback(STOCK, s, d))
        import council
        policy.CHART_BLOCKS = False
        try:
            self.assertIn('지금 5%, 두 달 뒤 나머지 5%', said('entry', 'buy', 'avoid', .29))
            wild = said('entry', 'buy', 'buy', .29)
            self.assertLess(wild.index('먼저 확인하세요'), wild.index('한 번에 사도 됩니다'))          # 급락 위험을 사는 방법보다 먼저
            self.assertNotIn('먼저 확인하세요', said('entry', 'buy', 'avoid', .05))
            self.assertIn('미루지 말고 파세요', said('holder', 'sell', 'avoid', .05))
            weak = said('holder', 'sell', 'avoid', .05, p=.51)                                      # 신호가 약해 답이 '일부만 파세요'로 낮춰진 때
            self.assertIn('미루지 말고 줄이세요', weak), self.assertIn('비중 원칙에 따라', weak)
            self.assertNotIn('미루지 말고', said('holder', 'trim', 'avoid', .05))
        finally:
            policy.CHART_BLOCKS = True

    def test_strength_words_match_the_screen(self):
        import council
        with open(os.path.join(HERE, '..', '..', 'pb', 'app.js'), encoding='utf-8') as f:
            shown = f.read()
        for w in (*council.HOW.values(), council.FULL, council.REST, council.TRIM):
            self.assertIn(w, shown)

    def test_ranking_names_only_what_counts(self):
        b = self.table()
        b['weights'] = {'f': .5, 'n': .5}
        for r in b['rows']:
            r['buy']['s']['n'] = 70
        text = render.ranking(b, 'buy')
        self.assertIn('회사 가치 50%, 성장과 이익률 50%', text)
        self.assertNotIn('시장 상황', text), self.assertNotIn('주가 흐름 ', text)

    def test_old_table_gives_no_standing(self):
        import board
        d = {'used': ['fundamental'], 'kind': 'entry', 'answer': 'buy'}
        self.assertIsNone(board.standing(self.table(), {}, d))

    def test_group_without_buys_says_so(self):
        self.assertIn('인 회사가 없습니다', render.ranking(self.table(), 'buy', 'ndx100'))
        self.assertIn('인 회사가 없습니다', render.ranking(self.table(), 'sell'))

    def test_one_app_order(self):
        text = render.ranking(self.table(), 'buy', only='technical')
        self.assertLess(text.index('BBB'), text.index('AAA'))

    def test_crash_label_follows_the_rate_not_the_chart(self):
        b = {**self.table(), 'crash': .11}
        for r in b['rows']:
            r['cr'] = .29 if r['t'] == 'AAA' else .02
        lines = render.ranking(b, 'buy').split('\n')
        after = lambda t: lines[next(i for i, x in enumerate(lines) if t in x) + 1]  # noqa: E731
        self.assertIn('급락 위험 높은 편', after('AAA'))
        self.assertIn('차트가 꺾임', after('BBB'))

    def test_sp500_is_the_whole_board(self):
        text = render.ranking(self.table(), 'buy', 'sp500')
        self.assertIn('S&P 500 3곳', text), self.assertIn('AAA', text)

    def test_members_follow_later_changes(self):
        import sp500
        with tempfile.TemporaryDirectory() as d:
            base, more = os.path.join(d, 'a.json'), os.path.join(d, 'b.json')
            names = [f'T{i}' for i in range(500)]
            with open(more, 'w') as f:
                json.dump({'checked': '2026-12-22', 'changes': [{'date': '2026-12-21', 'in': ['NEW'], 'out': ['T0']}]}, f)
            for asof, new in (('2026-12-02', True), ('2026-12-23', False)):
                with open(base, 'w') as f:
                    json.dump({'sp500': names, 'sp500_asof': asof}, f)
                got = sp500.members(base, more)[0]
                self.assertEqual(('NEW' in got, 'T0' in got), (new, not new))
            with open(base, 'w') as f:
                json.dump({'sp500': names[:9], 'sp500_asof': '2026-12-02'}, f)
            self.assertRaises(ValueError, sp500.members, base, more)

    def test_biggest_counts_two_share_classes_once(self):
        import sp500
        inside = sp500.members()[0]
        a, b = sp500.biggest(inside), sp500.biggest(inside, 50)
        self.assertTrue(b < a <= inside)
        self.assertTrue(140 < len(a - set(sp500.PAIR)) < 200)            # 외국 회사도 순위에는 세고 명단에서는 뺀다
        self.assertTrue({'GOOG', 'GOOGL', 'NVDA', 'NEE'} <= a)
        self.assertIn('ITW', sp500.biggest(inside, 300))                  # 회사 정보 표에 없는 회사도 센다
        self.assertRaises(ValueError, sp500.biggest, {'NVDA'})

    def test_no_board(self):
        import board
        self.assertIsNone(board.load(NOW, '/없는/파일'))
        self.assertIn('보여 드릴 수 없습니다', render.ranking(None, 'buy'))

    def test_questions(self):
        uni = resolve.Universe([('NVDA', ['엔비디아']), ('QQQ', ['나스닥', '나스닥100'])], {'QQQ'})
        self.assertEqual(resolve.parse('지금 뭐 사?', uni)['list'], 'buy')
        self.assertEqual(resolve.parse('뭐 팔까', uni)['list'], 'sell')
        self.assertEqual(resolve.parse('나스닥100에서 살 만한 것 순서대로', uni)['set'], 'ndx100')
        self.assertNotIn('list', resolve.parse('나스닥 지금 사도 돼?', uni))
        self.assertNotIn('list', resolve.parse('엔비디아 점수 몇 점?', uni))


class ScreenFiles(unittest.TestCase):
    """화면이 점수판 곁에서 읽는 자료(extra.py)와 미래 탭의 셈(future.py)"""

    def test_extra_covers_the_board(self):
        import extra
        b, d = extra.read(extra.HUB, 'pb/board.json'), extra.build()
        self.assertEqual(d['asof'], b['asof'])
        for t, x in d['rows'].items():
            self.assertEqual((len(x['gd']), len(x['tx'])), (5, 5), t)
        self.assertGreaterEqual(len(d['market']['chart']), 100)
        self.assertTrue({'entry', 'low', 'forecast', 'cos'} <= set(d['rec']))
        self.assertNotRegex(extra.basis('PER 15배(지난 4분기, 2026년 9월)'), '2026')
        self.assertFalse({r['t'] for r in d['fresh']} & {r['t'] for r in b['rows']}, '점수 없는 새 회사는 순위에 없다')

    def test_worse_future_never_earns_more(self):
        import future
        good, bad = ([10.] * 10, 100.), ([5.] * 10, 50.)
        self.assertGreater(future.rate(*good, 120), future.rate(*bad, 120))
        self.assertEqual(future.limit(good, bad, 1000), 0.)       # 애초에 9%를 못 벌면 확률을 따질 것이 없다
        self.assertIsNone(future.limit(good, good, 100))
        p = future.limit(good, bad, 120)
        self.assertTrue(p is None or 0 <= p <= 1)


class NewQuarterMissing(unittest.TestCase):
    def test_said_in_answer(self):
        """새 분기 실적이 나왔는데 앞 분기로 낸 답이면 종합한 답과 펀더멘털만 물은 답에 모두 적는다"""
        s = trio()
        for nq, there in ((None, False), (['2026-12-17', '2026-08-31'], True)):
            s['fundamental'].pop('nq', None)
            if nq:
                s['fundamental']['nq'] = nq
            d = entry(s)
            t = render.answer(STOCK, s, d, council.fallback(STOCK, s, d))
            self.assertEqual('12월 17일에 새 분기 실적이 나왔지만' in t and '8월까지의 실적으로 계산한' in t, there)

    def test_same_words_on_screen(self):
        with open(os.path.join(HERE, '..', '..', 'pb', 'app.js'), encoding='utf-8') as f:
            js = f.read()
        for w in ('에 새 분기 실적이 나왔지만 이 답에는 아직 들어 있지 않습니다. ', '월까지의 실적으로 계산한 답입니다.'):
            self.assertIn(w, js)
            self.assertIn(w[:-1], render.late(['2026-12-17', '2026-08-31']) + ' ')


if __name__ == '__main__':
    unittest.main()
