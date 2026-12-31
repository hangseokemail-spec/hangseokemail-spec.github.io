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

from gen import said_range, said_words, promise_marks, load_firm, gauge
import json, tempfile
assert [said_range(x) for x in ('30%대 초반 늘 것', '10%대 후반 감소', '한 자릿수 후반 성장', '10%대 후반~20%대 초반', '늘 것')] == [(30, 33), (-19, -17), (7, 9), (17, 23), None]
assert said_range('', 'mid to high teens growth') == (14, 19)
assert [said_words(*x) for x in (('30%대 초반 늘 것',), ('', 'grow in the low 30s'), ('', 'mid to high teens growth'), ('', 'high teens to low 20s'), ('', 'down mid-single digits'), ('', 'better'))] == ['30%대 초반', '30%대 초반', '10%대 중후반', '10%대 후반~20%대 초반', '한 자릿수 중반 감소', None]   # 회사가 말로만 준 전망은 숫자로 바꿔 적지 않는다
P = lambda **k: {'unit': '%', 'lo': 5, 'hi': 7, 'what': '', 'quote': '', 'later': [], **k}
assert promise_marks(P(later=[{'on': '2026-04-01', 'change': '올림', 'lo': 8, 'hi': 9, 'quote': ''}]))['now'] == (8, 9)
assert promise_marks(P(later=[{'on': '2026-04-01', 'change': '올림', 'lo': None, 'hi': None, 'quote': 'better'}])) is None   # 얼마로 바꿨는지 모르면 그리지 않는다
assert promise_marks(P(later=[{'on': '2026-04-01', 'change': '결과', 'lo': None, 'hi': None, 'actual': 4, 'quote': ''}]))['at'] == 4
# 아스트라가 찾은 틀린 읽기(장부 future/firm/협의/8-코드-검토.json a5~a27)
W=[(said_range('한 자릿수 후반 감소에서 한 자릿수 초반 증가로'),(1,3)),(said_range('한 자릿수 초반 성장에서 한 자릿수 후반 감소로'),(-9,-7)),
(said_range('', 'We expect revenue growth in the mid-single digits, down from high single digits.'),(4,6)),
(said_range('영업이익률은 20%대 초반으로 하락할 전망'),(20,23)),(said_range('매출은 한 자릿수 후반 성장, 영업비용은 한 자릿수 중반 감소할 전망'),None),
(said_words('', 'We expect low double-digit revenue growth and high single-digit EPS growth.'),None),
(said_range('매출이 한 자릿수 중반 역성장할 전망'),(-6,-4)),(said_range('', 'We expect revenue to fall by mid-single digits.'),(-6,-4)),(said_range('', 'We expect high single-digit growth despite the downturn.'),(7,9)),
(said_words('올해 순매출 유지율은 110%대 초반'),'110%대 초반'),(said_range('', 'We expect mid- to high-single-digit growth.'),(4,9)),(said_range('', 'We expect year-over-year growth in the low- to mid-teens.'),(10,16)),
(said_range('','we expect it in mid-2027'),None)]
W+=[(gauge('3억 1,300만 달러, 회사 전망 2억 7,000~9,000만 달러','2억 7,000만 달러 아래'),{'line':27000,'unit':'만 달러','now':31300,'lo':27000,'hi':29000}),
(gauge('3억1300만 달러','2억7000만 달러에 못 미침'),{'line':27000,'unit':'만 달러','now':31300}),(gauge('2조 5,000억 달러','2조 4,000억 달러 아래'),{'line':2.4e8,'unit':'만 달러','now':2.5e8}),
(gauge('영업이익률 12.5%, 1년 전보다 1.5%p 하락','2%p 이상 하락'),{'line':2,'unit':'%p','now':1.5}),
(gauge('회사 전망 -5~+3%','-5% 아래'),{'line':-5,'unit':'%','lo':-5,'hi':3}),(gauge('회사 전망 10%~12%','10% 아래'),{'line':10,'unit':'%','lo':10,'hi':12}),(gauge('회사 전망 -10~-5%','-10% 아래'),{'line':-10,'unit':'%','lo':-10,'hi':-5}),
(gauge('회사 전망 2억 7,000만~3억 달러','2억 7,000만 달러 아래'),{'line':27000,'unit':'만 달러','lo':27000,'hi':30000}),(gauge('3억 1,300만 달러, 4분기 회사 전망 2억 7,000만 ~ 2억 9,000만 달러','2억 7,000만 달러에 못 미침'),{'line':27000,'unit':'만 달러','now':31300,'lo':27000,'hi':29000}),
(gauge('지금 28%, 4분기 회사 전망 25%쯤으로 어림','20% 아래'),{'line':20,'unit':'%','now':28,'lo':25,'hi':25}),(gauge('회사 전망 2.7~2.9억 달러','2.7억 달러 아래'),{'line':27000,'unit':'만 달러','lo':27000,'hi':29000}),
(gauge('11만 3,000건','10만 건 아래'),{'line':100000,'unit':'건','now':113000})]
M=lambda **k:promise_marks(dict(unit='%',**k))
W+=[(M(what='한 자릿수 중반 감소',later=[dict(on='2026-04-22',change='올림',quote='We now expect organic revenue to grow in the low single digits.')])['now'],(1,3)),
(M(lo=10,what='x')['now'],(10,None)),(M(lo=5,hi=7,later=[dict(on='1',change='올림',lo=8)])['now'],(8,None)),
(M(lo=7,hi=7,later=[dict(on='1',change='올림',quote='raised'),dict(on='2',change='올림',lo=10,hi=12,quote='')])['moved'],['2','올림']),
(M(lo=9,hi=14,later=[dict(on='1',change='내림',quote='guide at the low end of'),dict(on='2',change='언급 없음',quote=None)])['end'],('1','낮은 끝')),
(M(what='30%대 초반',later=[dict(on='1',change='결과',quote='grew in the mid-30s')])['now'],(30,33)),
(M(what='늘 것',later=[dict(on='1',change='올림',lo=60,quote='')])['was'],None)]
W += [(said_words('', 'to grow in the mid-to-high teens.'), '10%대 중후반'), (M(lo=17.2, what='17.2%를 넘되 목표 범위 하단에 가까울 것'), None)]
for i, (a, b) in enumerate(W):
    assert a == b, (i, a, b)
with tempfile.TemporaryDirectory() as d:                          # 서명이 비면 화면에 싣지 않는다
    for k in ('record', 'promises', 'strength'):
        os.makedirs(os.path.join(d, 'future/firm', k))
        json.dump({'checked_by': None, 'promises': [], 'ttm': {}}, open(os.path.join(d, 'future/firm', k, 'X.json'), 'w'))
    assert load_firm(d, 'X') is None
    json.dump({'checked_by': [{'call': '2026-08-01'}], 'calls': ['2026-08-01'], 'promises': []}, open(os.path.join(d, 'future/firm/promises/X.json'), 'w'))
    assert list(load_firm(d, 'X')) == ['pr']
    json.dump({'checked_by': [{'call': '2026-08-01'}], 'calls': ['2026-08-01', '2026-11-01'], 'promises': []}, open(os.path.join(d, 'future/firm/promises/X.json'), 'w'))
    assert load_firm(d, 'X', old={'pr': ['앞판']}) == {'pr': ['앞판']}   # 새 콜의 약속이 확인 전이면 공개된 앞판을 둔다
print('약속 그림과 서명 문 통과')

# 현금 칸: 켜진 회사만 화면 자료에 세 문장이 들어가고, 화면은 그 자료가 있을 때만 그린다
import cash_gap
yq = lambda y, ni, cf: [{'end': f'{y}-{m}', 'net_income': ni, 'op_cash': cf} for m in ('03-31', '06-30', '09-30', '12-31')]
assert cash_gap.say(cash_gap.gap(yq(2024, 10e8, 10e8) + yq(2025, 12e8, 10e8), 'X')) and not cash_gap.say(cash_gap.gap(yq(2024, 10e8, 10e8) + yq(2025, 12e8, 12e8), 'X'))
tp = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'company.html'), encoding='utf-8').read()
assert tp.count('D.cash_gap?') == 1 and tp.index('<h3>현금흐름') < tp.index('D.cash_gap?')
print('현금 칸 통과')
