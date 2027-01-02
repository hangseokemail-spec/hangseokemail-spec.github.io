#!/usr/bin/env python3
"""회사의 분기 숫자를 그때 처음 발표된 값으로 되살린다(과거 사례 세기의 밑자료).

SEC companyfacts의 사실마다 어느 보고서(accn)에 실렸는지가 적혀 있다. 분기마다 그 분기를 처음 실은 보고서 하나만 골라,
올해 값과 지난해 값을 모두 그 보고서 안에서 읽는다. 뒤에 고친 숫자가 섞이지 않고, 주식 분할이나 사업을 떼어 낸 뒤의 어긋남도 생기지 않는다.
4분기는 한 해 값에서 아홉 달 값을 뺀다(두 값 모두 그해의 첫 보고서).
"""
import datetime as D

DUR = {
    'rev': ['RevenueFromContractWithCustomerExcludingAssessedTax', 'Revenues', 'SalesRevenueNet', 'RevenueFromContractWithCustomerIncludingAssessedTax',
            'SalesRevenueGoodsNet', 'RevenuesNetOfInterestExpense'],
    'gross': ['GrossProfit'],
    'cost': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'],
    'op': ['OperatingIncomeLoss'],
    'net': ['NetIncomeLoss', 'ProfitLoss'],
    'cfo': ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
    'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
}
TAXED = DUR['rev'].index('RevenueFromContractWithCustomerIncludingAssessedTax')
INV = ['InventoryNet', 'InventoryFinishedGoodsNetOfReserves']
FORMS = ('10-Q', '10-K', '10-KT', '10-QT')


def day(s):
    return D.date.fromisoformat(s)


def facts(cfs, tag):
    """달러 사실만. 옛 회사 번호의 것도 잇는다"""
    for cf in cfs:
        for x in ((cf.get('facts') or {}).get('us-gaap') or {}).get(tag, {}).get('units', {}).get('USD', []):
            if x.get('form') in FORMS:
                yield x


def reports(cfs):
    """→ {분기 끝: (accn, form, filed)}. 그 분기를 처음 실은 보고서. 매출이나 순이익의 가장 늦은 끝 날이 그 보고서의 분기다"""
    end = {}
    for tag in DUR['net'] + DUR['rev']:
        for x in facts(cfs, tag):
            if 'start' not in x:
                continue
            a = end.setdefault(x['accn'], [x['end'], x['form'], x['filed']])
            a[0] = max(a[0], x['end'])
    out = {}
    for accn, (e, form, filed) in end.items():
        if not 0 <= (day(filed) - day(e)).days <= 400:      # 뒤늦게 옛 분기만 다시 낸 것은 뺀다
            continue
        if e not in out or filed < out[e][2]:
            out[e] = (accn, form, filed)
    return out


def series(cfs):
    """→ 분기 목록(옛것부터). 항목마다 cur(그 분기)와 pri(한 해 전 같은 분기, 같은 보고서의 값)"""
    rep = reports(cfs)
    ends = sorted(rep)
    by = {}                                                  # (accn, 항목) → {(start, end): (값, 태그 순서)}
    for k, tags in DUR.items():
        for i, tag in enumerate(tags):
            for x in facts(cfs, tag):
                if 'start' in x:
                    by.setdefault((x['accn'], k), {}).setdefault((x['start'], x['end']), []).append((i, x['val']))
    inv = {}
    for tag in INV[:1]:
        for x in facts(cfs, tag):
            o = inv.get(x['end'])
            if o is None or x['filed'] < o[1]:
                inv[x['end']] = (x['val'], x['filed'])

    def span(accn, k, end, lo, hi, tag=None):
        """그 보고서에서 end에 끝나고 길이가 lo~hi날인 값. 매출은 태그가 여럿이면 큰 쪽(전체 매출), 나머지는 앞의 태그"""
        best = None
        for (s, e), v in by.get((accn, k), {}).items():
            n = (day(e) - day(s)).days + 1
            if abs((day(e) - day(end)).days) <= 8 and lo <= n <= hi:
                c = [(i, a) for i, a in v if tag is None or i == tag]
                if k == 'rev':      # 담배와 술 회사는 걷어서 낼 세금까지 넣은 매출도 싣는다. 다른 매출이 있으면 그것은 쓰지 않는다
                    c = [x for x in c if x[0] != TAXED] or c
                if c:
                    p = max(c, key=lambda c: c[1]) if k == 'rev' else min(c)
                    if best is None or (p[1] > best[1] if k == 'rev' else p[0] < best[0]):
                        best = p
        return best

    def val(e, k):
        """그 분기 하나의 (cur, pri)"""
        accn, form, _ = rep[e]
        ago = (day(e) - D.timedelta(days=364)).isoformat()
        a = span(accn, k, e, 80, 125)      # 코스트코의 4분기는 16주나 17주다
        if a:
            b = span(accn, k, ago, 80, 125, a[0]) or span(accn, k, ago, 80, 125)
            return a[1], b and b[1]
        # 세 달 값이 없으면(4분기, 현금흐름표) 처음부터의 누적에서 앞 분기까지의 누적을 뺀다
        for lo, hi, plo, phi in ((350, 380, 245, 290), (245, 290, 160, 195), (160, 195, 80, 100)):
            a = span(accn, k, e, lo, hi)
            if not a:
                continue
            prev = [x for x in ends if 80 <= (day(e) - day(x)).days <= 125]
            if not prev:
                return None, None
            q = prev[-1]
            p = span(rep[q][0], k, q, plo, phi, a[0]) or span(rep[q][0], k, q, plo, phi)
            b = span(accn, k, ago, lo, hi, a[0])
            r = span(rep[q][0], k, (day(q) - D.timedelta(days=364)).isoformat(), plo, phi, a[0])
            return (a[1] - p[1] if p else None), (b[1] - r[1] if b and r else None)
        return None, None

    out = []
    for e in ends:
        o = {'end': e, 'form': rep[e][1], 'filed': rep[e][2], 'accn': rep[e][0]}
        for k in DUR:
            o[k], o[k + '0'] = val(e, k)
        for z in ('', '0'):
            if o['gross' + z] is None and o['rev' + z] is not None and o['cost' + z] is not None:
                o['gross' + z] = o['rev' + z] - o['cost' + z]
        near = [x for x in inv if abs((day(x) - day(e)).days) <= 8]
        ago = [x for x in inv if abs((day(x) - day(e)).days + 364) <= 10]
        o['inv'] = inv[near[0]][0] if near else None
        o['inv0'] = inv[ago[0]][0] if ago else None
        if o['rev'] is not None:
            out.append(o)
    return out


def yoy(o, k):
    a, b = o.get(k), o.get(k + '0')
    return (a / b - 1) * 100 if a is not None and b and b > 0 else None


def margin(o, k, z=''):
    a, r = o.get(k + z), o.get('rev' + z)
    return a / r * 100 if a is not None and r and r > 0 else None
