"""python3 -m unittest core/filings/test_edgar.py  (그물과 edgartools 없이 셈만 본다)"""
import os, sys, tempfile, types, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edgar_ask as A, edgar_read as R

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


if __name__ == '__main__':
    unittest.main()
