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

from gen import fix_split_eps, gauge
q = [{'fq': 'FY2025Q3', 'ni': 5.02, 'eps': .48}, {'fq': 'FY2025Q4', 'ni': 4.01, 'eps': -4.76}, {'fq': 'FY2026Q1', 'ni': 4.69, 'eps': .45}]   # 주식을 쪼갠 서비스나우
fix_split_eps(q)
assert q[1]['eps'] == .38, q[1]
q = [{'fq': 'FY2025Q4', 'ni': -4.01, 'eps': -1.2}]
fix_split_eps(q)
assert q[0]['eps'] == -1.2
assert gauge('122GW', '2026년 말 130GW에 못 미침') == {'line': 130, 'unit': 'GW', 'now': 122}
assert gauge('3억 1,300만 달러, 4분기 회사 전망 2억 7,000만~2억 9,000만 달러', '2억 7,000만 달러에 못 미침') == {'line': 27000, 'unit': '만 달러', 'now': 31300, 'lo': 27000, 'hi': 29000}
assert gauge('780억 달러', '두 분기 이어 줄어듦') is None and gauge('30% 넘음', '30% 아래') is None and 'lo' not in gauge('+28%, 4분기 회사 전망 20%대 후반', '25% 아래')
print('눈금과 주당순이익 통과')

from gen import said_range, said_words, promise_marks, load_firm
import json, tempfile
assert [said_range(x) for x in ('30%대 초반 늘 것', '10%대 후반 감소', '한 자릿수 후반 성장', '10%대 후반~20%대 초반', '늘 것')] == [(30, 33), (-19, -17), (7, 9), (17, 23), None]
assert said_range('', 'mid to high teens growth') == (14, 19)
assert [said_words(*x) for x in (('30%대 초반 늘 것',), ('', 'grow in the low 30s'), ('', 'mid to high teens growth'), ('', 'high teens to low 20s'), ('', 'down mid-single digits'), ('', 'better'))] == ['30%대 초반', '30%대 초반', '10%대 중후반', '10%대 후반~20%대 초반', '한 자릿수 중반 감소', None]   # 회사가 말로만 준 전망은 숫자로 바꿔 적지 않는다
P = lambda **k: {'unit': '%', 'lo': 5, 'hi': 7, 'what': '', 'quote': '', 'later': [], **k}
assert promise_marks(P(later=[{'on': '2026-04-01', 'change': '올림', 'lo': 8, 'hi': 9, 'quote': ''}]))['now'] == (8, 9)
assert promise_marks(P(later=[{'on': '2026-04-01', 'change': '올림', 'lo': None, 'hi': None, 'quote': 'better'}])) is None   # 얼마로 바꿨는지 모르면 그리지 않는다
assert promise_marks(P(later=[{'on': '2026-04-01', 'change': '결과', 'lo': None, 'hi': None, 'actual': 4, 'quote': ''}]))['at'] == 4
with tempfile.TemporaryDirectory() as d:                          # 서명이 비면 화면에 싣지 않는다
    for k in ('record', 'promises', 'strength'):
        os.makedirs(os.path.join(d, 'future/firm', k))
        json.dump({'checked_by': None, 'promises': [], 'ttm': {}}, open(os.path.join(d, 'future/firm', k, 'X.json'), 'w'))
    assert load_firm(d, 'X') is None
    json.dump({'checked_by': 'codex', 'promises': []}, open(os.path.join(d, 'future/firm/promises/X.json'), 'w'))
    assert list(load_firm(d, 'X')) == ['pr']
print('약속 그림과 서명 문 통과')
