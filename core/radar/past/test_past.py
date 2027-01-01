"""과거 사례 시험(그물망과 AI 없이). python3 core/radar/past/test_past.py"""
import datetime as D
import json
import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B      # noqa: E402
import cases as K      # noqa: E402

E = [f'{y}-{m}' for y in range(2012, 2022) for m in ('03-31', '06-30', '09-30', '12-31')]


def q(g):
    return [{'end': e, 'filed': e, 'accn': f'a{i}', 'rev': 1e9, 'g': x, 'om': 10 + i % 3, 'ig': 5, 'og': 1, 'cg': None, 'cr': None} for i, (e, x) in enumerate(zip(E, g))]


# 세 분기 이어 빨라진 때가 세 번: 두 번은 1년 뒤에도 두 자릿수, 한 번은 아님
G = [1, 2, 3, 12, 11, 11, 11, 15, 2, 3, 4, 14, 9, 8, 7, 3, 2, 3, 4, 13, 9, 9, 9, 20, 1, 1, 1, 1, 1, 1, 1, 1, 1, 2, 3, 12]
Q = q(G)
C = K.count(Q, 'faster')
assert [(Q[i]['end'], z['g'], ok) for i, z, ok in C] == [('2012-12-31', 15, True), ('2014-12-31', 3, False), ('2016-12-31', 20, True)], C
assert 'faster' in K.now(Q), '지금 시작된 것을 잡아야 함'
assert all(Q.index(z) - i == 4 for i, z, _ in C), '1년 뒤는 네 분기 뒤'

# 1년 뒤 보고서가 옛 매출을 크게 고쳐 실었으면 이익률을 견주지 않는다
a = {'end': '2018-12-31', 'rev': 100, 'om': 30}
pair = lambda r: [a] + [{'end': e, 'rev': 100, 'rev0': r, 'om': 20} for e in ('2019-03-31', '2019-06-30', '2019-09-30', '2019-12-31')]      # noqa: E731
assert K.outcome(pair(97), 0, 'peak') and K.outcome(pair(270), 0, 'peak') is None

# 세금까지 넣은 매출은 다른 매출이 있으면 쓰지 않는다(필립 모리스)
import quarters as QS      # noqa: E402
U = lambda v, s, e, a: {'start': s, 'end': e, 'val': v, 'accn': a, 'form': '10-Q', 'filed': '2021-04-28'}      # noqa: E731
two = lambda x, y: {'units': {'USD': [U(x, '2021-01-01', '2021-03-31', 'z'), U(y, '2020-01-01', '2020-03-31', 'z')]}}      # noqa: E731
pm = QS.series([{'facts': {'us-gaap': {'RevenueFromContractWithCustomerExcludingAssessedTax': two(76, 72), 'RevenueFromContractWithCustomerIncludingAssessedTax': two(197, 186)}}}])
assert (pm[0]['rev'], pm[0]['rev0']) == (76, 72), pm

# 글: 지어낸 숫자, 원문에 없는 글귀, 주가 이야기를 막는다
L = tempfile.mkdtemp()
os.makedirs(B.home(L) + '/words')
cs = [{**B.quarter(Q[i]), 'say': Q[i]['end'], 'then': B.quarter(z), 'same': ok, 'path': B.path_of(Q, i, 'g'), 'px': [5, -3]} for i, z, ok in C]
d = {'t': 'TT', 'n': '시험', 'v': B.V, 'last': Q[-1]['accn'], 'cik': [1], 'etf': 'XLK', 'now': B.quarter(Q[-1]), 'said': [],
     'flows': [{'rule': 'faster', 'for': 1, 'from': Q[-1]['end'], 'key': 'g', 'cases': cs, 'same': 2, 'base': [3, 20], 'px_base': [4, 9], 'path': B.path_of(Q, len(Q) - 1, 'g')}]}
B.save(B.home(L) + '/TT.json', d)
SAY = 'Revenue increased primarily due to higher demand for servers'
for o in Q:
    B.save(f"{B.home(L)}/words/{o['accn']}.json", {'url': 'https://example.com/' + o['accn'], 'lines': [SAY]})
good = {'head': '시험의 매출은 더 늘 가능성이 크다고 본다', 'so': '주문을 확인한 뒤 판단하는 것이 좋다고 생각한다.', 'watch': '매출 증가율이 두 자릿수를 못 지키면 생각을 바꾸겠다.', 'lean': 'same',
        'cases': [{'end': c['end'], 'why': '서버 수요가 늘었다.', 'src': '보고서 ' + c['then']['end'], 'find': SAY} for c in cs],
        'diff': [{'kind': '닮음', 't': '매출', 'x': '매출이 12% 늘었다.', 'src': '표', 'find': ''}, {'kind': '다름', 't': '수요', 'x': '서버 수요가 늘었다.', 'src': '보고서 ' + Q[-1]['end'], 'find': SAY}, {'kind': '닮음', 't': '재고', 'x': '재고가 5% 늘었다.', 'src': '표', 'find': ''}]}
src, tab = B.materials(d, d['flows'][0], L), B.table(d, d['flows'][0])
assert B.faults(good, d, d['flows'][0], src, tab) == []
for k, x in (('head', '과거 세 번과 닮았다'), ('watch', '매출 증가율이 12%보다 낮아지면 생각을 바꾸겠다.'), ('so', '인수 효과는 따로 보는 것이 좋다고 생각한다.')):
    assert B.faults({**good, k: x}, d, d['flows'][0], src, tab), k
for k, v, word in (('so', '매출이 777% 늘 것으로 본다.', '777'), ('so', '주가가 오를 것으로 본다.', '주가'), ('lean', 'up', 'lean')):
    assert any(word in b for b in B.faults({**good, k: v}, d, d['flows'][0], src, tab)), k
bad = json.loads(json.dumps(good)); bad['cases'][0]['find'] = 'Revenue fell because of weak demand'
assert any('그대로 없음' in b for b in B.faults(bad, d, d['flows'][0], src, tab))

# 다른 AI의 귀띔은 물음에만 붙고 숫자 검사의 자료에는 들지 않는다
assert B.hint(d, d['flows'][0], L) == ''
B.save(B.home(L) + '/조사.json', {'글': {'TT': {Q[C[0][0]]['end'][:7]: '소송 비용 777억 달러'}}})
assert '777' in B.hint(d, d['flows'][0], L) and not any('777' in v for v in B.materials(d, d['flows'][0], L).values())

assert B.bare('그 1년 뒤인 2021년 7월엔 서버가 늘었다.') == '서버가 늘었다.' and B.bare('1년 뒤인 2026년 1월까지 늘었다.').startswith('1년')

# 첫 글이 막히면 고쳐 쓰고, 확인한 AI가 막으면 싣지 않는다
asked = []


def fake(okay):
    def ask(who, rid, text):
        asked.append(rid)
        return ({'ok': okay, 'problem': None if okay else '틀림'}, 'neon') if who == 'gemini' else (json.loads(json.dumps(bad if rid.endswith('-a') else good)), 'astra')
    return lambda hub: ask


class A:
    ledger, only, max, minutes = L, None, 3, 5


def down(text, ask, rid):
    raise RuntimeError('네온 답 없음: 시험')


# 아스트라2에 남겨 둘 몫
K9 = D.timezone(D.timedelta(hours=9))
sys.path[:0] = [B.HUB + '/core/runner', B.HUB + '/core/tools']
import ai_usage      # noqa: E402
for week, five, hour, stop in ((80, 10, 11, False), (80, 10, 22, True), (80, 10, 3, True), (20, 90, 11, True), (80, 90, 22, False)):
    ai_usage.codex = lambda home=None: {'windows': [{'name': '5시간', 'left_pct': five}, {'name': '주간', 'left_pct': week}]}
    assert bool(B.room(D.datetime(2027, 1, 1, hour, tzinfo=K9))) is stop, (week, five, hour)
B.room = lambda: ''
sys.modules['promises'] = P = types.SimpleNamespace(caller=fake(True))
B.confirm = down
assert B.write(A) == 1 and [d['t'] for d in B.pending(L)] == ['TT'], 'AI가 안 불린 것은 다음 회차에 다시 한다'
B.confirm = lambda text, ask, rid: ({'ok': False, 'problem': '틀림'}, 'neon')
assert B.write(A) == 1 and not B.jl(B.home(L) + '/TT.json')['said'] and B.pending(L) == [], '막힌 것은 싣지 않고 같은 분기에 되풀이하지 않는다'
A.only = 'TT'
B.confirm = lambda text, ask, rid: ({'ok': True, 'problem': None}, 'neon')
assert B.write(A) == 0
B.HUB = tempfile.mkdtemp()
B.pub(A)
o = json.load(open(B.HUB + '/radar/past.json'))['co']['TT']
assert o['same'] == 2 and o['of'] == 3 and o['cases'][0]['why'] and SAY not in json.dumps(o), '원문 글귀는 공개하지 않는다'

# 1년 뒤 저절로 채점
q2 = q(G + [12, 12, 12, 30])
B.settle(B.home(L), {'TT': q2})
assert B.jl(B.home(L) + '/TT.json')['said'][-1]['real'] == 'same'
print('모두 통과')
