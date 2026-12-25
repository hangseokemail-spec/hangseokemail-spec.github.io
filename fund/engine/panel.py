#!/usr/bin/env python3
"""공시 원자료 → '그날 알 수 있던' 분기 표. 표준 라이브러리만.

원칙
- asof를 주면 filed <= asof 인 값만 쓴다(회계 기간이 아니라 공시일 기준).
- 같은 기간이 여러 번 공시됐으면 그날까지 나온 것 중 가장 나중 값을 쓴다(재작성 반영, 미래 재작성은 안 봄).
- 주식 수는 공시일 뒤에 일어난 액면분할을 곱해 오늘 기준으로 맞춘다(주가도 오늘 기준 분할 반영).
- 4분기는 연간에서 앞 세 분기를 뺀다. 만들 수 없으면 None — 0으로 채우지 않는다.
"""
import gzip, json, datetime as dt, bisect, statistics as st, functools

D = dt.date.fromisoformat
REV = ['RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'Revenues', 'SalesRevenueNet', 'SalesRevenueGoodsNet']
REV_FIX = {'MA': ['Revenues'], 'V': ['Revenues']}
PRETAX = ['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest', 'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments']
FLOW = {'oi': ['OperatingIncomeLoss'], 'ni': ['NetIncomeLoss', 'NetIncomeLossAvailableToCommonStockholdersBasic', 'ProfitLoss'], 'gp': ['GrossProfit'],
        'cogs': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'], 'pretax': PRETAX, 'tax': ['IncomeTaxExpenseBenefit'],
        'int': ['InterestExpense', 'InterestExpenseNonoperating'], 'rnd': ['ResearchAndDevelopmentExpense'],
        'cfo': ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
        'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'], 'sbc': ['ShareBasedCompensation'],
        'da': ['DepreciationDepletionAndAmortization', 'DepreciationAmortizationAndAccretionNet', 'DepreciationAndAmortization', 'Depreciation'],
        'bb': ['PaymentsForRepurchaseOfCommonStock'], 'div': ['PaymentsOfDividendsCommonStock', 'PaymentsOfDividends']}
BANK_REV = ['RevenuesNetOfInterestExpense', 'Revenues']


def load(p):
    with gzip.open(p, 'rt', encoding='utf-8') as f: return json.load(f)


@functools.lru_cache(65536)   # 같은 분기 끝날끼리 수십만 번 되풀이해 묻는다
def _days(a, b): return (D(b) - D(a)).days


def _periods(rows, asof):
    """{(start,end): (val, filed_last, filed_first)}"""
    o = {}
    for s, e, v, f, _ in rows:
        if f > asof or s is None: continue
        k = (s, e); c = o.get(k)
        o[k] = (v, f, f) if c is None else ((v, f, min(c[2], f)) if f >= c[1] else (c[0], c[1], min(c[2], f)))
    return o


def quarters(rows, asof):
    """기간 값 → 3개월 값 {end: (val, 처음 알려진 날)}. 누적끼리 빼고, 연간에서 앞 세 분기를 뺀다."""
    P = _periods(rows, asof); q = {}; by = {}
    for (s, e), (v, _, f) in P.items():
        by.setdefault(s, []).append((e, v, f))
        if 75 <= _days(s, e) <= 105: q[e] = (v, f)
    for s, L in by.items():
        L.sort()
        for (e1, v1, f1), (e2, v2, f2) in zip(L, L[1:]):
            if e2 not in q and 75 <= _days(e1, e2) <= 105: q[e2] = (v2 - v1, max(f1, f2))
    for (s, e), (v, _, f) in P.items():
        if 330 <= _days(s, e) <= 380 and e not in q:
            pr = [k for k in q if s < k < e]
            if len(pr) == 3: q[e] = (v - sum(q[k][0] for k in pr), max([f] + [q[k][1] for k in pr]))
    return q


def annual(rows, asof):
    return {e: (v, f) for (s, e), (v, _, f) in _periods(rows, asof).items() if 330 <= _days(s, e) <= 380}


def _pick(F, tags, asof, how):
    """태그 여럿을 끝날마다 하나로. how='max'는 매출용(부분 매출 태그가 섞이는 회사 때문), 'first'는 앞 태그 우선."""
    out = {}
    for t in tags:
        for e, (v, f) in quarters(F.get(t, []), asof).items():
            if e not in out: out[e] = (v, f)
            elif how == 'max' and v > out[e][0]: out[e] = (v, max(f, out[e][1]))
    return out


def inst(F, tags, asof):
    """시점 값: 앞 태그 우선, 끝날마다 가장 나중 공시."""
    out = {}
    for t in tags:
        o = {}
        for _, e, v, f, _ in F.get(t, []):
            if f <= asof and (e not in o or f >= o[e][1]): o[e] = (v, f)
        for e, x in o.items(): out.setdefault(e, x)
    return {e: v for e, (v, _) in out.items()}


def sf(splits, d):
    r = 1.0
    for s, k in splits or []:
        if s > d: r *= k
    return r


def _renew(F, rev, ni, asof, bank=False):
    """매출 항목 이름을 바꿔 매출이 옛날에 멈춘 회사: 순이익은 새로 나오는데 매출이 200일 넘게 뒤졌을 때만 다른 항목에서 잇는다.
    은행은 순이자이익 + 비이자이익으로 통째로 바꾼다(총매출과 섞지 않는다)."""
    if not ni: return rev
    new = max(ni); late = lambda R: not R or _days(max(R), new) > 200
    if not late(rev) and not (bank and rev[max(rev)][0] < 1.4 * (ni.get(max(rev)) or (0,))[0]): return rev   # 은행 매출이 순이익만 하면 수수료 항목뿐인 것이다
    a, b = quarters(F.get('InterestIncomeExpenseNet', []), asof), quarters(F.get('NoninterestIncome', []), asof)
    net = {e: (a[e][0] + b[e][0], max(a[e][1], b[e][1])) for e in a if e in b}
    if not late(net) and len(net) >= 8: return net
    alt = _pick(F, REV + ['RegulatedAndUnregulatedOperatingRevenue', 'RevenuesExcludingInterestAndDividends', 'OperatingLeasesIncomeStatementLeaseRevenue'], asof, 'max')
    return rev if late(alt) or not late(rev) else {**rev, **alt}


def build(j, asof=None):
    """회사 파일 → {rows:[분기...], ...}. 돈은 달러, 주식 수는 오늘 기준."""
    asof = asof or '9999-12-31'; F = j['facts']; T = j['t']; sp = (j.get('px') or {}).get('splits') or []
    sic = int(j.get('sic') or 0); fin = 6000 <= sic < 6500 and sic not in (6199, 6282)
    rev = _pick(F, REV_FIX.get(T) or (BANK_REV if fin else REV), asof, 'max' if not fin else 'first')
    if fin and not rev: rev = _pick(F, REV, asof, 'max')
    S = {k: _pick(F, t, asof, 'first') for k, t in FLOW.items()}
    rev = _renew(F, rev, S['ni'], asof, sic in (6021, 6022))
    I = {'eq': inst(F, ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'], asof), 'ta': inst(F, ['Assets'], asof),
         'pref': inst(F, ['PreferredStockValue'], asof), 'nci': inst(F, ['MinorityInterest'], asof), 'gw': inst(F, ['Goodwill'], asof), 'intan': inst(F, ['IntangibleAssetsNetExcludingGoodwill'], asof),
         'cash': inst(F, ['CashAndCashEquivalentsAtCarryingValue'], asof), 'cashsti': inst(F, ['CashCashEquivalentsAndShortTermInvestments'], asof),
         'sti': inst(F, ['MarketableSecuritiesCurrent', 'ShortTermInvestments', 'AvailableForSaleSecuritiesDebtSecuritiesCurrent'], asof),
         'lti': inst(F, ['MarketableSecuritiesNoncurrent', 'AvailableForSaleSecuritiesDebtSecuritiesNoncurrent'], asof),
         'ltdnc': inst(F, ['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations'], asof), 'ltdc': inst(F, ['LongTermDebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent', 'DebtCurrent'], asof),
         'ltd': inst(F, ['LongTermDebt', 'DebtLongtermAndShorttermCombinedAmount'], asof), 'stb': inst(F, ['ShortTermBorrowings', 'CommercialPaper'], asof),
         'inv': inst(F, ['InventoryNet'], asof), 'ar': inst(F, ['AccountsReceivableNetCurrent'], asof), 'rpo': inst(F, ['RevenueRemainingPerformanceObligation'], asof),
         'defrev': inst(F, ['ContractWithCustomerLiabilityCurrent'], asof)}
    sh = {}
    for s, e, v, f, _ in F.get('WeightedAverageNumberOfDilutedSharesOutstanding', []) + F.get('WeightedAverageNumberOfSharesOutstandingBasic', []):
        if f <= asof and s and v and 75 <= _days(s, e) <= 380:
            x = (75 <= _days(s, e) <= 105, f, v * sf(sp, f))
            if e not in sh or x[0] > sh[e][0]: sh[e] = x
    out = sorted((e, v * sf(sp, f), f) for _, e, v, f, _ in F.get('dei:shares', []) if f <= asof and v)
    rows = []
    for e in sorted(rev):
        g = lambda k: S[k].get(e, (None,))[0]
        i = lambda k: I[k].get(e)
        r = {'end': e, 'filed': max([rev[e][1]] + ([S['ni'][e][1]] if e in S['ni'] else [])), 'rev': rev[e][0]}
        for k in FLOW: r[k] = g(k)
        for k in ('eq', 'ta', 'pref', 'nci', 'gw', 'intan', 'inv', 'ar', 'rpo', 'defrev'): r[k] = i(k)
        if r['gp'] is None and r['cogs'] is not None: r['gp'] = r['rev'] - r['cogs']
        r['oiProxy'] = False
        if r['oi'] is None and not fin and r['pretax'] is not None:
            r['oi'] = r['pretax'] + (r['int'] or 0); r['oiProxy'] = True
        c = i('cashsti') if i('cashsti') is not None else (None if i('cash') is None else i('cash') + (i('sti') or 0))
        r['cash'] = None if c is None else c + (i('lti') or 0)
        nc, cu, tot, stb = i('ltdnc'), i('ltdc'), i('ltd'), i('stb')
        r['debt'] = None if all(x is None for x in (nc, cu, tot, stb)) else (max(tot or 0, (nc or 0) + (cu or 0)) + (stb or 0))
        r['sh'] = sh.get(e, (0, 0, None))[2]
        rows.append(r)
    # 첫머리의 띄엄띄엄한 분기 제거는 쓰는 쪽(ttm)에서 연속성으로 판단
    return {'t': T, 'name': j.get('name'), 'sic': sic, 'sicDesc': j.get('sicDesc'), 'fin': fin, 'reit': sic == 6798, 'fye': j.get('fye'), 'rows': rows,
            'sharesOut': out[-1] if out else None, 'splits': sp, 'earn8k': [d for d in j.get('earn8k', []) if d <= asof], 'at': j.get('at')}


def consec(rows, i, n):
    if i < n - 1: return False
    return all(75 <= _days(rows[k - 1]['end'], rows[k]['end']) <= 126 for k in range(i - n + 2, i + 1))


def ttm(rows, i, k):
    if not consec(rows, i, 4): return None
    v = [r[k] for r in rows[i - 3:i + 1]]
    return None if any(x is None for x in v) else sum(v)


def yago(rows, i, k):
    """작년 같은 분기 값"""
    for r in reversed(rows[max(0, i - 6):i]):
        if 350 <= _days(r['end'], rows[i]['end']) <= 380: return r[k]
    return None


def weekly(j): return ((j.get('px') or {}).get('w')) or []


def price_at(w, d):
    i = bisect.bisect_right([x[0] for x in w], d) - 1
    return w[i] if i >= 0 else None
