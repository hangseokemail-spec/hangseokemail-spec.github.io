#!/usr/bin/env python3
"""보험사 계산(engine/insure.py) 확인. 앞날의 숫자가 새지 않는지가 가장 중요하다.
  python3 tests/test_insure.py            만든 자료로 하는 시험(언제나)
  SEC_FACTS=폴더 INSURE_PX=폴더 python3 tests/test_insure.py   실제 SEC 자료로도(회사 21곳, 여섯 날짜)"""
import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine'))
import engine, insure as I, model
REAL = os.path.isdir(os.environ.get('SEC_FACTS', '')) and os.path.isdir(os.environ.get('INSURE_PX', ''))
QE = ('03-31', '06-30', '09-30', '12-31')

def fake(y0=2008, y1=2019, ni=100, eq=1000, aoci=50):
    """해마다 자기자본 10%를 버는 가짜 회사. 연차보고서는 이듬해 2월 25일, 분기 보고서는 분기 끝 달 뒤 5일."""
    F = {k: [] for k in I.TAGS | {'cover'}}
    for y in range(y0, y1 + 1):
        for q, e in enumerate(QE):
            f, a = (f'{y + 1}-02-25', f'{y}K') if q == 3 else (f"{y}-{('05', '08', '11')[q]}-05", f'{y}Q{q}'); form = '10-K' if q == 3 else '10-Q'; d = f'{y}-{e}'
            F['StockholdersEquity'].append([None, d, eq + aoci, f, form, a]); F[I.AOCI].append([None, d, aoci, f, form, a]); F['cover'].append([None, f, 10, f, form, a])
            s = f'{y}-01-01' if q == 3 else f'{y}-{q * 3 + 1:02d}-01'; k = 1 if q == 3 else .25
            for t, v in (('NetIncomeLoss', ni), ('Revenues', 800), ('PremiumsEarnedNet', 700), ('PolicyholderBenefitsAndClaimsIncurredNet', 420), ('GainLossOnInvestments', 0)): F[t].append([s, d, v * k, f, form, a])
    return F
def ans(F, asof, price=100): return I.answer('PGR', asof, F, price=(asof, price), sh=dict(out=10, k=1.0, d=asof, filed=asof))
core = lambda a: {k: v for k, v in a.items() if k != 'asof'}

class Filed(unittest.TestCase):
    def test_late_filing_is_invisible(self):
        """기간은 끝났지만 아직 공시되지 않은 연간 숫자는 보이지 않는다. 분기 끝난 날로 자르면 여기서 걸린다."""
        F = fake(); a = ans(F, '2020-02-24'); self.assertIsNotNone(a['er']); G = copy.deepcopy(F)
        for r in G['NetIncomeLoss']:
            if r[1] == '2019-12-31': r[2] = 900
        self.assertEqual(core(a), core(ans(G, '2020-02-24')))          # 공시 전날: 2019년 값이 무엇이든 같다
        self.assertNotEqual(ans(F, '2020-02-25')['roe'], ans(G, '2020-02-25')['roe'])   # 공시한 날부터는 반영된다
        old = I.cut
        try:   # 끝난 날로 자르는 잘못된 코드로 바꾸면 답이 달라진다. 이 시험이 정말 새는 것을 잡는지 확인
            I.cut = lambda F, asof, since='': {t: [r for r in L if r[1] <= asof and r[3] >= since] for t, L in F.items()}
            self.assertNotEqual(core(ans(F, '2020-02-24')), core(ans(G, '2020-02-24')))
        finally: I.cut = old

    def test_restatement_waits_for_its_date(self):
        F = fake(); G = copy.deepcopy(F); G['NetIncomeLoss'].append(['2016-01-01', '2016-12-31', 20, '2019-08-01', '10-K', 'x'])
        self.assertEqual(core(ans(F, '2019-07-31')), core(ans(G, '2019-07-31'))); self.assertLess(ans(G, '2019-08-01')['roe'], ans(F, '2019-08-01')['roe'])

    def test_used_dates(self):
        a = ans(fake(), '2019-08-20'); self.assertTrue(all(d <= '2019-08-20' for d in a['used'].values())); self.assertEqual(a['years'][-1]['e'], '2018-12-31')

class Rule(unittest.TestCase):
    def test_flat_company(self):
        a = ans(fake(), '2020-05-10'); self.assertAlmostEqual(a['roe'], .10); self.assertEqual(a['eq'], 1000)
        self.assertAlmostEqual(a['er'], model.bank_irr(1000, a['roe'], .035, 1000, .11)); self.assertTrue(a['er_lo'] < a['er'] < a['er_hi'])
        self.assertAlmostEqual(ans(fake(), '2020-05-10', a['buy_px'])['er'], .09, 4)

    def test_good_year_capped_bad_year_kept(self):
        F = fake()
        for r in F['NetIncomeLoss']:
            if r[1] == '2017-12-31': r[2] = 1000
        self.assertAlmostEqual(ans(F, '2020-03-01')['roe'], .5 * (.4 + .15) / 5 + .5 * (.9 + .15) / 10)
        for r in F['NetIncomeLoss']:
            if r[1] == '2017-12-31': r[2] = -500
        self.assertAlmostEqual(ans(F, '2020-03-01')['roe'], .5 * (.4 - .5) / 5 + .5 * (.9 - .5) / 10)

    def test_half_of_gain(self):
        F = fake()
        for r in F['GainLossOnInvestments']: r[2] = 100 if r[4] == '10-K' else 25
        a = ans(F, '2020-03-01'); y = {x['e'][:4]: x for x in a['years']}; self.assertAlmostEqual(y['2019']['half'], .1 - .05 * .79); self.assertAlmostEqual(y['2015']['ex'], .1 - .1 * .65)

    def test_equity_pair_same_filing(self):
        F = fake(); F[I.AOCI].append([None, '2019-12-31', 9000, '2020-04-01', '10-Q', 'other']); self.assertEqual(I.equity(I.cut(F, '2020-04-02'))['2019-12-31'][0], 1000)

    def test_short_history(self):
        a = ans(fake(2016), '2020-03-01'); self.assertIsNone(a['er']); self.assertIn('4년', a['r'])

    def test_ldti(self):
        F = fake(2010, 2025); G = copy.deepcopy(F)   # 2024년 2월에 2021~2022년 이익을 두 배로 고쳐 적은 회사
        for y in (2021, 2022): G['NetIncomeLoss'].append([f'{y}-01-01', f'{y}-12-31', 200, '2024-02-25', '10-K', '2023K'])
        A = lambda F, d: I.answer('MET', d, dict(F, **{I.DERIV: [r[:2] + [0] + r[3:] for r in F['GainLossOnInvestments']]}), price=(d, 100), sh=dict(out=10, k=1.0, d=d, filed=d))
        self.assertIsNotNone(A(G, '2023-03-01')['er']); self.assertIsNone(A(G, '2023-06-01')['er']); a = A(G, '2024-05-10'); self.assertIsNone(a['er']); self.assertIn('이어지지 않고', a['r'])

class Real(unittest.TestCase):
    @unittest.skipUnless(REAL, 'SEC 자료가 없음')
    def test_truncated_equals_full(self):
        """실제 자료: 그날 뒤의 공시를 모두 지운 자료와 지우지 않은 자료의 답이 끝자리까지 같다."""
        n = 0
        for t in I.PC + I.LIFE + I.MORE:
            for s in ('2012-05-20', '2015-02-20', '2017-11-20', '2020-08-20', '2023-02-20', '2023-11-20'):
                if I.px(t)['d'][0] > s: continue
                F = I.facts(t); a = I.answer(t, s); b = I.answer(t, s, {k: [r for r in L if r[3] <= s] for k, L in F.items()}); self.assertEqual(a, b)
                bad = {k: L + [[r[0], r[1], r[2] * 7, '2026-12-24', r[4], 'zz'] for r in L if r[1] <= s] for k, L in F.items()}; self.assertEqual(a, I.answer(t, s, bad))
                if a['er'] is not None: n += 1; self.assertTrue(all(d <= s for d in a['used'].values()), (t, s, a['used'])); self.assertTrue(all(y['filed'] <= s for y in a['years']))
        self.assertGreater(n, 60)

    @unittest.skipUnless(REAL, 'SEC 자료가 없음')
    def test_bought_after_answer(self):
        P = I.px('PGR'); i = __import__('bisect').bisect_right(P['d'], '2020-02-20'); self.assertGreater(P['d'][i], '2020-02-20')

class Untouched(unittest.TestCase):
    def test_erie_restores_engine(self):
        k = engine.shares, engine.shares_now; e = engine.analyze('ERIE').get('er'); I.erie('2026-12-25'); self.assertEqual(k, (engine.shares, engine.shares_now)); self.assertEqual(e, engine.analyze('ERIE').get('er'))   # 이리 인뎀니티는 12/25부터 저울이 답을 낸다. 시험 계산 앞뒤로 그 답이 같아야 한다
    def test_engine_still_holds_insurers(self):
        for t in ('PGR', 'MET'): self.assertIsNone(engine.analyze(t).get('er'))

if __name__ == '__main__': unittest.main(warnings='ignore')
