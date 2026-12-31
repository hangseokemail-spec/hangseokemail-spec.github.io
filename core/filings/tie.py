#!/usr/bin/env python3
"""세 표 맞대기: 손익계산서, 재무상태표, 현금흐름표를 서로 견줘 이익과 현금이 어디서 왔는지 본다. AI를 쓰지 않는다.
생각의 바탕은 Anthropic financial-services의 audit-xls, 3-statement-model(Apache 2.0). 코드는 새로 썼다.

  edgar_read.py 맞대기 COHR      서버에서. 최근 분기 공시의 SEC 숫자(companyfacts)로 셈한다
네 가지: 세금이 만든 이익 / 줄 돈과 미리 받은 돈이 받친 현금 / 아직 안 낸 설비 값 / 빌린 돈을 빼면 손에 쥔 돈이 늘었나
SEC 이름표가 없는 칸은 '모름'으로 두고 셈하지 않는다. 0으로 채우지 않는다.
"""
import datetime as dt

FLOW = {'세전': ['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest',
               'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments'],
        '세금': ['IncomeTaxExpenseBenefit'], '순이익': ['NetIncomeLoss'],
        '영업현금': ['NetCashProvidedByUsedInOperatingActivities'],
        '설비': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
        '감가': ['Depreciation'],
        '줄돈변화': ['IncreaseDecreaseInAccountsPayable', 'IncreaseDecreaseInAccountsPayableTrade'],
        '선수금변화': ['IncreaseDecreaseInContractWithCustomerLiability', 'IncreaseDecreaseInDeferredRevenue'],
        '미지급설비': ['CapitalExpendituresIncurredButNotYetPaid']}
STOCK = {'줄돈': ['AccountsPayableCurrent', 'AccountsPayableTradeCurrent'], '설비잔액': ['PropertyPlantAndEquipmentNet'],
         '현금': ['CashAndCashEquivalentsAtCarryingValue'], '단기투자': ['ShortTermInvestments', 'MarketableSecuritiesCurrent', 'AvailableForSaleSecuritiesDebtSecuritiesCurrent'],
         '장기빚': ['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations'], '곧갚을빚': ['LongTermDebtCurrent', 'DebtCurrent']}


def day(s):
    return dt.date.fromisoformat(s)


def rows(g, tags):
    """앞 이름표부터. 같은 기간은 가장 나중에 낸 값."""
    for t in tags:
        u = g.get(t, {}).get('units', {}).get('USD')
        if u:
            yield {(x.get('start'), x['end']): x['val'] for x in sorted(u, key=lambda x: x['filed'])}


def quarter(g, tags, end):
    """석 달 값. 없으면 누적에서 앞 누적을 뺀다."""
    for r in rows(g, tags):
        for (s, e), v in r.items():
            if e == end and s and 80 <= (day(e) - day(s)).days <= 100:
                return v
        for (s, e), v in r.items():
            if e == end and s and (day(e) - day(s)).days > 100:
                for (s2, e2), v2 in r.items():
                    if s2 == s and 80 <= (day(end) - day(e2)).days <= 100:
                        return v - v2
    return None


def at(g, tags, end):
    return next((r[(None, end)] for r in rows(g, tags) if (None, end) in r), None)


def read(g):
    ni = next(rows(g, FLOW['순이익']))
    end = max(e for s, e in ni)
    ends = sorted({e for r in rows(g, STOCK['현금']) for _, e in r if 80 <= (day(end) - day(e)).days <= 100})
    pre = ends[-1] if ends else None
    v = {k: quarter(g, t, end) for k, t in FLOW.items()}
    v.update({k: at(g, t, end) for k, t in STOCK.items()})
    v.update({k + '앞': at(g, t, pre) if pre else None for k, t in STOCK.items()})
    return end, pre, v


def checks(v, rate=.21):
    """(이름, 한 줄, 걸렸나) 목록. 값이 없으면 걸렸나가 None."""
    def ok(*k):
        return all(v.get(x) is not None for x in k)

    def m(x):
        return f'{x / 1e6:,.0f}백만 달러'
    out = []
    if ok('세전', '세금', '순이익') and v['세전'] > 0 and v['순이익'] > 0:
        gift = v['세전'] * rate - v['세금']
        out.append(('세금이 만든 이익', f'세금 {m(v["세금"])}, 세전 이익의 {v["세금"] / v["세전"]:.0%}. 세율 {rate:.0%}였다면 순이익이 {m(gift)}({gift / v["순이익"]:.0%}) {"적었다" if gift > 0 else "많았다"}', abs(gift) > .1 * v['순이익']))
    else:
        out.append(('세금이 만든 이익', '모름(적자이거나 칸이 없음)', None))
    if ok('영업현금', '줄돈변화'):
        help_ = v['줄돈변화'] + (v['선수금변화'] or 0)
        out.append(('남의 돈이 받친 현금', f'영업현금 {m(v["영업현금"])} 가운데 줄 돈을 미룬 것 {m(v["줄돈변화"])}, 미리 받은 돈 {m(v["선수금변화"]) if ok("선수금변화") else "모름"}. 이 둘이 그대로였다면 {m(v["영업현금"] - help_)}', help_ > .3 * abs(v['영업현금'])))
    else:
        out.append(('남의 돈이 받친 현금', '모름', None))
    if ok('설비', '감가', '설비잔액', '설비잔액앞'):
        gap = v['설비잔액'] - v['설비잔액앞'] - v['설비'] + v['감가']
        side = f'재무상태표의 줄 돈은 현금흐름표보다 {m(v["줄돈"] - v["줄돈앞"] - v["줄돈변화"])} 더 늘었다' if ok('줄돈', '줄돈앞', '줄돈변화') else '줄 돈과는 견주지 못함'
        out.append(('아직 안 낸 설비 값', f'설비 잔액이 낸 돈으로 설명되는 것보다 {m(gap)} 더 {"늘었다" if gap > 0 else "줄었다"}. {side}. 둘이 비슷하면 외상으로 산 설비다. 인수, 환율, 리스 탓인지도 본다' + (f'. 공시가 적은 미지급 설비 {m(v["미지급설비"])}' if ok('미지급설비') else ''), gap > .1 * v['설비']))
    else:
        out.append(('아직 안 낸 설비 값', '모름', None))
    if ok('현금', '현금앞', '장기빚', '장기빚앞'):
        cash = v['현금'] - v['현금앞'] + ((v['단기투자'] - v['단기투자앞']) if ok('단기투자', '단기투자앞') else 0)
        debt = v['장기빚'] - v['장기빚앞'] + ((v['곧갚을빚'] - v['곧갚을빚앞']) if ok('곧갚을빚', '곧갚을빚앞') else 0)
        out.append(('빌린 돈을 뺀 손에 쥔 돈', f'현금과 단기 투자 {m(cash)}, 빚 {m(debt)} 변함. 빚을 빼면 {m(cash - debt)}' + ('' if ok('단기투자', '단기투자앞') else ' (단기 투자는 모름)'), debt > 0 and cash - debt < 0))
    else:
        out.append(('빌린 돈을 뺀 손에 쥔 돈', '모름', None))
    return out


def show(name, facts):
    end, pre, v = read(facts['facts']['us-gaap'])
    print(f'{name} {end} 끝난 석 달(앞 분기 끝 {pre}). 걸렸다는 것은 원문에서 까닭을 찾으라는 뜻이지 나쁘다는 뜻이 아니다.')
    for n, line, hit in checks(v):
        print(f'- [{"모름" if hit is None else "걸림" if hit else "괜찮음"}] {n}: {line}')
