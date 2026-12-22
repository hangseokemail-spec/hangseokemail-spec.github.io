#!/usr/bin/env python3
"""실적 판 2 시험(12/22 다5·다6) — python3 stock/tests/fund_scheme2_check.py. 가짜 SEC 자료만 쓴다."""
import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import fetch_fund as F  # noqa: E402

n = 0


def ok(c, what):
    global n
    assert c, what
    n += 1


def fact(s, e, v, filed, form='10-Q'):
    return {'start': s, 'end': e, 'val': v, 'filed': filed, 'form': form}


Q = [('2024-01-01', '2024-03-31', '2024-05-01'), ('2024-04-01', '2024-06-30', '2024-08-01'), ('2024-07-01', '2024-09-30', '2024-11-01')]
SP = [('2024-06-10', 10.0)]


def facts(rev='Revenues', eps=(5.0, .6, .7), year_eps=2.6):
    q = lambda vs, y: [fact(*Q[i], v) if False else fact(Q[i][0], Q[i][1], v, Q[i][2]) for i, v in enumerate(vs)] + [fact('2024-01-01', '2024-12-31', y, '2025-02-20', '10-K')]   # noqa: E731
    return {'facts': {'us-gaap': {rev: {'units': {'USD': q((100, 110, 120), 460)}}, 'NetIncomeLoss': {'units': {'USD': q((50, 60, 70), 260)}},
                                  'EarningsPerShareDiluted': {'units': {'USD/shares': q(eps, year_eps)}}}}}


r = F.parse(facts(), SP)
ok([x[5] for x in r] == [5.0, .6, .7, -3.7], '원 EPS 칸은 옛 규칙 그대로(4분기 −3.7)')
ok([x[13] for x in r] == [.5, .6, .7, .8], '분할 맞춘 EPS: 분할 앞 공시만 10으로 나누고 4분기는 0.8')
ok([len(x) for x in F.parse(facts())] == [13] * 4, '공식(판 1)은 칸 수 그대로')
# 늦게 붙은 태그: 이듬해 보고서가 우선 태그로 비교치를 처음 냄
f = facts()
late = copy.deepcopy(f)
late['facts']['us-gaap']['RevenueFromContractWithCustomerExcludingAssessedTax'] = {'units': {'USD': [fact(Q[0][0], Q[0][1], 999, '2025-05-01')]}}
late['facts']['us-gaap']['OperatingIncomeLoss'] = {'units': {'USD': [fact(Q[0][0], Q[0][1], 40, '2025-05-01')]}}
ok(F.parse(late)[0][1] == 20250501, '옛 규칙은 한 항목 때문에 1년 늦은 공시로 봄')
a, b = F.parse(f, SP), F.parse(late, SP)
ok(a == b, '판 2는 나중 태그가 붙어도 지난 분기의 값·공시일이 그대로')
near = copy.deepcopy(f)
near['facts']['us-gaap']['OperatingIncomeLoss'] = {'units': {'USD': [fact(Q[0][0], Q[0][1], 40, '2024-05-20')]}}
x = F.parse(near, SP)[0]
ok((x[1], x[3]) == (20240520, 40), '45일 안에 나온 항목은 쓰되 공시일은 가장 늦은 날(미리 보지 않음)')
ok(F.true_splits([('a', 1.324), ('b', 1.5), ('c', .1), ('d', 1.021), ('e', 2.0), ('f', 1.237)]) == [('b', 1.5), ('c', .1), ('e', 2.0)], '분사 보정 배수는 뺌')
ok(F.split_adj([('2024-06-10', 10.0), ('2025-01-02', 2.0)])(6, '2024-05-01') == .3 and F.split_adj(SP)(6, '2024-06-10') == 6, '두 번 분할 · 효력일 당일 공시는 이미 반영')
# 분할이 이미 반영된 채 공시됐는데 또 나눈 값은 주식 수로 걸러짐
rows = [[0, 0, 0, 0, 100, 1.0] + [None] * 7 + [v] for v in (1, 1, 1, 1, 1, .1, 1)]
ok([y[13] for y in F.eps_check(rows)] == [1, 1, 1, 1, 1, None, 1], '주식 수가 어긋나면 비움')
mk = lambda ns: [[0, 0, 0, 0, k, 1.0] + [None] * 7 + [1.0] for k in ns]   # noqa: E731  순이익 = 주식 수(EPS 1)
ok([y[13] for y in F.eps_check(mk([100] * 3 + [900] * 8))][:3] == [y[13] for y in F.eps_check(mk([100] * 3))], '뒤 분기가 붙어도 앞 분기 채택은 그대로(미래 값 안 봄)')
ok([x[14] for x in F.parse(facts(), SP)] == [None, None, None, 1], '연간에서 뺀 4분기는 추정 표시')
lo, hi = [20240331, 20240501, 1] + [None] * 10, [20240331, 20250220, 1, 40] + [None] * 9
ok(F.merge_first([lo], [hi], late=True)[0][1:4] == [20250220, 1, 40] and F.merge_first([lo], [hi])[0][1] == 20240501, '판 2는 채운 값의 늦은 공시일, 공식은 그대로')
ok(len(F.merge_first([lo], [hi + [None, None]], late=True)[0]) == 15, '칸 수가 섞여도 됨')
ok(all(len(y) == 15 for y in F.merge_first(F.parse(f, SP), F.parse(f, SP))), '옛 회사 기록을 이어도 칸 유지')
# 12/22 다4 재검증 — 다5: 견주는 앞 분기는 그 줄 공시일까지 공시된 것만, 두 해보다 멀리 안 감
row = lambda end, filed, ni: [end, filed, 0, 0, ni, 1.0] + [None] * 7 + [1.0]   # noqa: E731
late5 = [row(20230331 + i * 300, 20250601, 100) for i in range(5)] + [row(20240630, 20240801, 10)]
ok(F.eps_check(late5)[-1][13] == 1.0, '앞 분기가 더 늦게 공시됐으면 그 값으로 거르지 않음')
ok(F.eps_check([row(20230331 + i * 300, 20230501 + i * 300, 100) for i in range(5)] + [row(20240630, 20240801, 10)])[-1][13] is None, '제때 공시된 앞 분기와는 견줌')
ok(F.eps_check([row(20180331 + i * 100, 20180501 + i * 100, 100) for i in range(5)] + [row(20240630, 20240801, 200)])[-1][13] == 1.0, '분기가 빠져도 두 해 넘게 앞선 줄과는 안 견줌')
ok(F.eps_check([row(20220630 + i * 100, 20220801 + i * 100, 100) for i in range(5)] + [row(20240630, 20240801, 200)])[-1][13] is None, '두 해 전 같은 분기까지는 견줌')
ok(F.eps_check([row(20230101 + i, 20230201 + i, k) for i, k in enumerate([100, 100, 100, 200, 200, 200])] + [row(20240630, 20240801, 310)])[-1][13] == 1.0, '짝수 개 중앙값은 위쪽 값(200) — 평균(150)으로 바꾸면 늘어난 주식 수를 지움')
# 12/22 다5 재검증 — 25달은 달력으로(정수 빼기는 1월에서 0월, 2월 말일을 놓침)
ok([F.months_back(x, 25) for x in (20150123, 20250331, 20260331, 20240131, 20241231)] == [20121223, 20230228, 20240229, 20211231, 20221130], '25달 앞 날짜')
base = lambda e0: [row(e0, e0 + 100, 100)] + [row(20230401 + i, 20230501 + i, 100) for i in range(4)]   # noqa: E731  앞 분기 다섯 — 첫 줄이 빠지면 네 개라 못 거름
ok(F.eps_check(base(20230228) + [row(20250331, 20250501, 200)])[-1][13] is None, '2025-03-31에서 2023-02-28까지 견줌(전엔 빠짐)')
ok(F.eps_check(base(20230227) + [row(20250331, 20250501, 200)])[-1][13] == 1.0, '2023-02-27은 25달 밖')
jan = lambda e0: [row(e0, 20130201, 100)] + [row(20130401 + i, 20130501 + i, 100) for i in range(4)] + [row(20150123, 20150301, 200)]   # noqa: E731
ok(F.eps_check(jan(20121223))[-1][13] is None and F.eps_check(jan(20121222))[-1][13] == 1.0, '2015-01-23에서 2012-12-23까지 견줌(전엔 12-23~31이 빠짐)')
# 다6: eps·eps_adj·eps_est는 같은 회사 것끼리
new = [20240331, 20240501, 1, None, 1, 2.0] + [None] * 7 + [2.0, None]
old = [20240331, 20250220, 1, None, 1, 9.9] + [None] * 7 + [9.9, 1]
ok(F.merge_first([new], [old], late=True)[0] == new, '직접 공시(eps_est None)에 다른 회사의 추정 표시·공시일이 안 붙음')
cut = new[:13] + [None, None]
ok(F.merge_first([cut], [old], late=True)[0][13:] == [None, None], '걸러서 비운 eps_adj를 다른 회사 값으로 안 채움')
ok(F.merge_first([new[:5] + [None] * 10], [old], late=True)[0][1::4] == [20250220, 9.9, None, 9.9] and F.merge_first([new[:5] + [None] * 10], [old], late=True)[0][14] == 1, 'eps가 비었을 때만 셋이 함께 오고 공시일은 늦은 날')
fq = facts(eps=(.5, .75, .25), year_eps=2.5)   # 4분기 직접 공시(희석) + 같은 값·공시일의 다른 태그(기본)는 연간 − 세 분기
fq['facts']['us-gaap']['EarningsPerShareBasic'] = copy.deepcopy(fq['facts']['us-gaap']['EarningsPerShareDiluted'])
fq['facts']['us-gaap']['EarningsPerShareDiluted']['units']['USD/shares'].append(fact('2024-10-01', '2024-12-31', 1.0, '2025-02-20', '10-K'))
x = F.parse(fq, SP)[-1]
ok((x[0], x[5], x[14]) == (20241231, 1.0, None), '고른 태그가 직접 공시면 뒤 순위 태그가 추정이어도 추정 표시 없음')
only_basic = facts(eps=(.5, .75, .25), year_eps=2.5)
only_basic['facts']['us-gaap']['EarningsPerShareBasic'] = only_basic['facts']['us-gaap'].pop('EarningsPerShareDiluted')
ok(F.parse(only_basic, SP)[-1][14] == 1, '고른 태그가 연간 − 세 분기면 추정 표시')
# 다6: run_next가 못 만들어 남긴 옛 14칸 줄도 fields(15칸)에 맞춤
import json
import tempfile
keep = F.FUND, F.NEXT, F.yahoo_splits, F.get, F.time.sleep
with tempfile.TemporaryDirectory() as d:
    try:
        F.FUND, F.NEXT = d, os.path.join(d, 'US_STOCK.next.json')
        json.dump({'OLD': 1, 'NEW': 2}, open(os.path.join(d, 'sec_cik.json'), 'w'))
        json.dump({'t': {'OLD': {}, 'NEW': {}}, 'src': 'x'}, open(os.path.join(d, 'US_STOCK.json'), 'w'))
        json.dump({'t': {'OLD': {'cik': 1, 'at': '2026-12-01', 'q': [[20240331, 20240501, 1, 1, 1, 1.0] + [None] * 7 + [1.0]]}}}, open(F.NEXT, 'w'))
        F.yahoo_splits, F.get, F.time.sleep = (lambda t: [] if t == 'NEW' else None), (lambda url, tries=4: facts()), (lambda s: None)
        keep_out, sys.stdout = sys.stdout, open(os.devnull, 'w')
        try:
            F.run_next()
        finally:
            sys.stdout.close()
            sys.stdout = keep_out
        db = json.load(open(F.NEXT))
    finally:
        F.FUND, F.NEXT, F.yahoo_splits, F.get, F.time.sleep = keep
ok({len(r) for v in db['t'].values() for r in v['q']} == {len(db['fields'])} == {15} and db['t']['OLD']['q'][0][13:] == [1.0, None] and db['stale'] == ['OLD'], '남은 옛 줄도 15칸(끝 칸 None), stale에 표시')
print(f'실적 판 2 시험 {n}개 통과')
