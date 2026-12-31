"""python3 -m unittest core/filings/test_edgar.py  (그물과 edgartools 없이 셈만 본다)"""
import os, sys, tempfile, types, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edgar_ask as A, edgar_read as R, tie as X

NS = types.SimpleNamespace


def form(code, flag=False, note='', kind='non-derivative'):
    t = NS(code=code, security_type=kind, shares_numeric=10, value_numeric=100)
    s = NS(transactions=[t], reporting_date='2026-01-01', insider_name='가', position='나', aff10b5_one=flag, all_footnotes_text=note)
    return NS(filing_date='2026-01-03', obj=lambda: NS(get_ownership_summary=lambda: s))


class T(unittest.TestCase):
    def test_임원은_시장에서_사고판_것만(self):
        fs = [form('S'), form('S', True), form('S', note='Rule 10b5-1 plan'), form('P'), form('F'), form('M', kind='derivative')]
        got = NS(head=lambda n: fs[:n])
        with mock.patch.dict(sys.modules, {'edgar': NS(Company=lambda t: NS(get_filings=lambda **k: got))}):
            rows, other = R.insiders('X', 9)
        self.assertEqual([(r[4], r[7]) for r in rows], [('S', '계획 표시 없음'), ('S', '계획'), ('S', '계획'), ('P', '계획 표시 없음')])
        self.assertEqual(other, {'F': 1, 'M': 1})

    def test_새_위험_문단만(self):
        a = 'We depend on a small number of suppliers for indium phosphide wafers and any delay could reduce our revenue.'
        b = 'New export rules may prevent us from shipping certain optical products to customers located in some countries.'
        self.assertEqual(R.fresh([a.replace('small', 'limited'), b], [a]), [b])

    def test_답이_있으면_다시_안_함(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(d + '/filings/ask'); open(d + '/filings/ask/가.txt', 'w').write('임원 X')
            self.assertEqual(A.main(d, True), 1)
            with mock.patch.object(A, 'python', lambda: 'py'), mock.patch.object(A, 'answer', lambda x, p: '답'):
                A.main(d)
            self.assertEqual(A.main(d, True), 0)

    def test_세_표_맞대기는_코히런트_원문대로(self):
        """2026-09-30 10-Q 원문 숫자(천 달러). 둘째 분기는 누적에서 빼서 구한다."""
        v = dict(세전=358754, 세금=-22847, 순이익=384673, 영업현금=-92681, 설비=775547, 감가=77665, 줄돈변화=429824, 선수금변화=269276, 미지급설비=None,
                 줄돈=2506431, 줄돈앞=1905357, 설비잔액=3869814, 설비잔액앞=2999343, 현금=1552929, 현금앞=1162018, 단기투자=200000, 단기투자앞=825000,
                 장기빚=3980711, 장기빚앞=3214308, 곧갚을빚=19887, 곧갚을빚앞=7916)
        c = X.checks({k: x and x * 1000 for k, x in v.items()})
        self.assertEqual([x[2] for x in c], [True] * 4)
        for i, w in enumerate(['98백만 달러(26%)', '-792백만 달러', '173백만 달러', '-1,012백만 달러']):
            self.assertIn(w, c[i][1])
        self.assertIn('171백만 달러', c[2][1])

    def test_누적에서_석_달_빼기와_모름(self):
        def f(*r):
            return {'units': {'USD': [dict(start=s, end=e, val=v, filed=e) for s, e, v in r]}}
        g = {'NetIncomeLoss': f(('2026-01-01', '2026-03-31', 3), ('2026-01-01', '2026-06-30', 10))}
        self.assertEqual(X.quarter(g, ['NetIncomeLoss'], '2026-06-30'), 7)
        empty = dict.fromkeys(list(X.FLOW) + list(X.STOCK) + [k + '앞' for k in X.STOCK])
        self.assertEqual({x[2] for x in X.checks(empty)}, {None})


if __name__ == '__main__':
    unittest.main()
