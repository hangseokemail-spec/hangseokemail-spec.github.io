#!/usr/bin/env python3
"""리츠 계산(engine/reit.py). 네트워크를 쓰지 않는다: python3 fund/tests/test_reit.py [자료 폴더]
자료 폴더를 주면 실제 회사로도 앞날이 새지 않는지 본다."""
import copy, datetime as dt, json, os, re, sys
E = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'engine'); sys.path.insert(0, E)
import reit

def fake(late=None):
    """2010~2020년 해마다 FFO가 3%씩 느는 가짜 회사. 10-K는 이듬해 2월 20일에 공시된다."""
    F = {}; add = lambda k, a, b, v, f, form='10-K': F.setdefault(k, []).append([a, b, v, f, form])
    for y in range(2010, 2021):
        a, b, f, z = f'{y}-01-01', f'{y}-12-31', f'{y + 1}-02-20', 1.03 ** (y - 2010)
        for k, v in dict(NetIncomeLoss=130e6 * z, DepreciationAndAmortization=100e6 * z, GainsLossesOnSalesOfInvestmentRealEstate=30e6 * z, InterestExpense=40e6, NetCashProvidedByUsedInOperatingActivities=210e6 * z, WeightedAverageNumberOfDilutedSharesOutstanding=100e6).items(): add(k, a, b, v, f)
        add('LongTermDebt', None, b, 1000e6, f)
    d0 = dt.date(2009, 1, 1); d = [(d0 + dt.timedelta(days=i)).isoformat() for i in range(0, 5500)]
    j = dict(t='XX', facts=F, px=dict(d=d, c=[40.0] * len(d), a=[40.0] * len(d), splits=[], div=[[f'{y}-{m}-10', .4] for y in range(2009, 2024) for m in ('03', '06', '09', '12')]))
    return j

def main(src=None):
    n = 0
    def ok(c, m):
        nonlocal n
        assert c, m
        n += 1
    j = fake(); X = dict(d=['2009-01-01'], c=[2.8]); a = reit.look(j, '2017-04-01', X)
    ok(abs(a['ffo'] - 2 * 1.03 ** 6) < 1e-9 and a['end'] == '2016-12-31', 'FFO = 순이익 + 감가상각 - 매각 이익, 주식 수로 나눔'); ok(abs(a['g']['per'] - .03) < 1e-9 and a['g']['years'] == 5 and abs(a['g']['use'] - .0265) < 1e-9, '지난 성장 30%와 2.5% 70%')
    ok(abs(a['part']['int']) < 1e-9 and abs(sum(a['part'].values()) - a['er']) < 1e-9 and a['lo'] < a['er'] < a['hi'], '이자가 그대로면 이자 몫은 0, 세 몫의 합 = 기대 수익'); ok(reit.look(j, '2017-04-01', dict(X, c=[5.8]))['part']['int'] < -.002, '갈아탈 금리가 높으면 기대 수익이 준다')
    ok(a['filed'] == '2017-02-20' and all(v <= '2017-04-01' for v in a['used'].values()), '쓴 숫자마다 공시일이 판정일 이하')
    # 공시일로 자르나: 분기는 끝났지만 아직 공시되지 않은 날에는 앞 해 것을 쓴다. 분기 끝난 날로 자르는 코드는 여기서 걸린다
    ok(reit.Co(j, '2017-02-19').ttm()['end'] == '2015-12-31' and '오래' in reit.look(j, '2017-02-19', X)['no'] and reit.look(j, '2017-02-20', X)['end'] == '2016-12-31', '12월에 끝난 해도 2월 20일 공시 전에는 모른다')
    k = copy.deepcopy(j)   # 같은 기간을 나중에 고쳐 공시한 값
    k['facts']['NetIncomeLoss'].append(['2016-01-01', '2016-12-31', 900e6, '2018-02-20', '10-K']); ok(reit.look(k, '2017-04-01', X) == a, '나중에 고친 값은 그날 답을 바꾸지 않는다')
    ok(reit.Co(k, '2018-02-19').ttm('2016-12-31')['ni'] < 2e8 and reit.Co(k, '2018-02-20').ttm('2016-12-31')['ni'] == 900e6, '고친 값이 보이기 시작하는 날')
    for s in ('2014-04-01', '2016-02-19', '2017-04-01', '2019-12-31'): ok(reit.look(reit.cut(k, s), s, X) == reit.look(k, s, X), '판정일 뒤 자료를 지워도 답이 같다')
    # 분기 자료로 최근 네 분기 만들기
    q = copy.deepcopy(j)
    for y, v in ((2017, 60e6), (2018, 90e6)):
        for t, z in dict(NetIncomeLoss=v, DepreciationAndAmortization=50e6, GainsLossesOnSalesOfInvestmentRealEstate=0, InterestExpense=20e6, WeightedAverageNumberOfDilutedSharesOutstanding=100e6 + (y == 2018) * 4e6, NetCashProvidedByUsedInOperatingActivities=1e8).items(): q['facts'][t].append([f'{y}-01-01', f'{y}-06-30', z, f'{y}-08-05', '10-Q'])
    c = reit.Co(q, '2018-08-05').ttm(); ok(c['end'] == '2018-06-30' and abs(c['ni'] - (130e6 * 1.03 ** 7 + 30e6)) < 1 and 101.9e6 < c['sh'] < 102.1e6, '한 해 + 올해 누적 - 지난해 누적'); ok(reit.Co(q, '2018-08-04').ttm()['end'] == '2017-12-31', '분기 보고서도 공시일부터')
    # 답을 내지 않는 때
    z = copy.deepcopy(j); [z['facts']['WeightedAverageNumberOfDilutedSharesOutstanding'][i].__setitem__(2, 130e6) for i in (6, 7, 8, 9, 10)]; ok('합병' in reit.look(z, '2017-04-01', X)['no'], '주식 수가 25% 넘게 늘면')
    z = copy.deepcopy(j); z['facts'].pop('GainsLossesOnSalesOfInvestmentRealEstate'); ok('부동산 매각 이익' in reit.look(z, '2017-04-01', X).get('blank', []), '빈칸은 이름을 적는다'); z['facts']['NetIncomeLoss'][6][2] = 400e6; ok('빠진 이익' in reit.look(z, '2017-04-01', X)['no'], '매각 이익이 비고 FFO가 영업현금보다 크게 많으면')
    ok('오래' in reit.look(j, '2021-12-01', X)['no'], '묵은 실적'); z = copy.deepcopy(j); z['facts'].pop('LongTermDebt'); ok('빚' in reit.look(z, '2017-04-01', X)['no'], '빚이 비면')
    ok(abs(reit.dividend(dict(px=dict(div=j['px']['div'] + [['2016-08-01', 9.0]])), '2017-04-01') - 2.2) < 1e-9, '특별 배당은 평소의 1.5배까지만')
    # 규칙 글과 코드의 값이 같은가, 결과가 앞뒤가 맞는가
    r = open(E + '/reit_rule.md', encoding='utf-8').read()
    for w in ('30%, 2.5%를 70%', '-5~10%', '7년에 걸쳐 80%로', "'10년물 금리 + 1.2%포인트'", '5% 넘게 다르면', '25% 넘게', '1.15배', '200일', '9% 이상', '6.5% 미만', '성장 -2%포인트와 갈아타는 금리 +1%포인트'): ok(w in r, '규칙 글에 없음: ' + w)
    ok(reit.P == dict(gT=.025, w=.30, gLo=-.05, gHi=.10, pay=.80, payY=7, spread=.012, refiY=7, band=.02, rate=.01, gate=.05, merge=1.25, stale=200, cfo=1.15, buy=.09, avoid=.065), '정한 값이 규칙과 다르다')
    if os.path.exists(E + '/reit_try.json'):
        o = json.load(open(E + '/reit_try.json')); ok(set(o['t']) == set(reit.T), '27곳이 다 있다')
        for t, x in o['t'].items():
            ok((x['er'] is None) == bool(x.get('why')), t + ': 답이 없으면 이유가 있다')
            if x['er'] is not None: ok(x['lo'] < x['er'] < x['hi'] and x['filed'] <= o['asof'] and all(abs(g) <= .05 for g in x['check']['gap']), t)
    s = ''.join(open(f'{E}/{f}', encoding='utf-8').read() for f in ('engine.py', 'build.py', 'score.py')); ok('reit_try' not in s and 'import reit' not in s, '지금 나가는 답은 이 계산을 읽지 않는다')
    if src:
        X = reit.treasury(src)
        for t in reit.T:
            j = reit.load(src, t)
            for s in ('2013-04-01', '2016-02-10', '2019-08-01', '2023-04-01', '2026-11-01'): ok(reit.look(j, s, X) == reit.look(reit.cut(j, s), s, X), t + ' ' + s)
    print(n, '가지 모두 맞음')

if __name__ == '__main__': main(*sys.argv[1:2])
