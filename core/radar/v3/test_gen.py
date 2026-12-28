"""python3 core/radar/v3/test_gen.py — 금액 읽기와 작은 회사 금액의 반올림."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import parse_eok, rk, fm

for text, want in [('25억 5,000만 달러에서 27억 5,000만 달러 사이', 26.5), ('2조 5,000억 달러', 25000), ('638억~640억 달러', 639),
                   ('3억1300만달러', 3.13), ('2억7000만~2억9000만달러', 2.8), ('9,000만 달러', .9), ('12.1~12.3 billion', 122),
                   ('1,300억 달러 ±3%', 1300), ('', None)]:
    assert parse_eok(text) == want, (text, parse_eok(text), want)
assert (rk(.72926), rk(2370.31)) == (.729, 2370.3)
assert (fm(.729), fm(3.134), fm(126), fm(0)) == ('0.73', '3.1', '126', '0')
print('통과')
