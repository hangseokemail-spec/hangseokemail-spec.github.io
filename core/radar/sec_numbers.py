#!/usr/bin/env python3
"""실적 레이더 — 기업 카드 숫자 칸(코드가 채움, AI 0).

SEC companyfacts(XBRL)에서 분기 숫자를 뽑는다. 설계 07 3-1 '숫자 칸은 AI가 쓰지 않는다'.
- 분기 값: 90일 안팎 기간 값. 없으면(4분기·누적 보고) 긴 기간 값 − 앞 누적 값으로 만든다.
- 시점 값(재고·매출채권·RPO): 그 분기 말 값.
- 공동 풀(series:sec)이 이 항목을 다 갖추면 그쪽을 먼저 읽는다(O-hq-실적풀). 시험판(12/8)은 풀이
  서버에만 있고 마진·EPS가 없어 SEC에서 직접 한 번 받는다(회사당 1회, 초당 10회 아래).
  12/9 주목 숫자(WATCH_NUMBERS.md 1·2절, 태그는 제미나이 지도 20261208-gem-xbrl-watch-tags 그대로): 주식보상(SBC)·잉여현금흐름·
  설비투자÷영업현금·재고일수·매출채권일수·이연매출(유동·비유동)·고객 선수금·공급처 선급금·미개시 리스·구매 약정.
  풀에 있는 6개(매출·원가·영업현금·설비투자·재고·RPO)는 풀 값이 있으면 풀 값(src how='pool') — 서버에서만 있음, 없으면 SEC.

  python3 core/radar/sec_numbers.py --out <폴더> NVDA:1045810 CRM:1108524 ...
결과: <폴더>/numbers.json — {티커: {quarters:[{end, fy, fp, form, filed, revenue, ...}], ...}}
"""
import argparse, datetime as D, json, os, sys, time, urllib.request

UA = os.environ.get('SEC_UA') or 'SeoksRadarPreview research contact@example.com'
DUR = {  # 항목: 후보 태그(앞이 우선)
    'revenue': ['RevenueFromContractWithCustomerExcludingAssessedTax', 'Revenues', 'SalesRevenueNet', 'RevenuesNetOfInterestExpense',
                'RevenueFromContractWithCustomerIncludingAssessedTax'],  # 뒤 둘: 은행·증권(JPM·MS)·일부 소비재
    'cost_of_revenue': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'],  # 옛 이름 CostOfGoodsSold(12/12 점검)
    'gross_profit': ['GrossProfit'],
    'op_income': ['OperatingIncomeLoss'],
    'net_income': ['NetIncomeLoss'],
    'eps_diluted': ['EarningsPerShareDiluted', 'EarningsPerShareBasicAndDiluted'],
    'rnd': ['ResearchAndDevelopmentExpense'],
    'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets'],
    'op_cash': ['NetCashProvidedByUsedInOperatingActivities'],
    'sbc': ['ShareBasedCompensation', 'AllocatedShareBasedCompensationExpense'],
    # '100달러를 팔면' 그림(12/29 석스님): 법인세와 순이익. net_income은 주당순이익 계산이 함께 쓰니 그대로 두고 따로 받는다
    'income_tax': ['IncomeTaxExpenseBenefit', 'IncomeTaxExpenseBenefitContinuingOperations'],
    'net_any': ['NetIncomeLoss', 'NetIncomeLossAvailableToCommonStockholdersBasic', 'ProfitLoss'],
    'pretax': ['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest',
               'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments'],
}
INST = {
    'inventory': ['InventoryNet'],
    'receivables': ['AccountsReceivableNetCurrent'],
    'rpo': ['RevenueRemainingPerformanceObligation'],
    'deferred_revenue': ['ContractWithCustomerLiabilityCurrent', 'DeferredRevenueCurrent'],
    'deferred_revenue_nc': ['ContractWithCustomerLiabilityNoncurrent', 'DeferredRevenueNoncurrent'],
    'customer_deposits': ['CustomerAdvancesCurrent', 'CustomerDepositsCurrent'],
    'supplier_prepaid': ['AdvancesOnInventoryPurchases', 'PrepaidExpenseCurrent', 'PrepaidExpenseAndOtherAssetsCurrent'],
    'lease_not_commenced': ['LesseeOperatingLeaseLiabilityNotYetCommenced', 'OperatingLeasesFutureMinimumPaymentsNotYetCommenced'],
    'purchase_obligation': ['PurchaseObligation', 'UnconditionalPurchaseObligation'],
}
# 12/12 크로스 체크 ①(B, 10-Q 원문 대조 — core/b/results/20261212/기본지표-미국차이.md): 회사별 태그 우선순위.
# 여기 태그가 그 분기에 없으면 기본 DUR 순서로 돌아간다.
PER_CO = {
    'AXP': {'revenue': ['RevenuesNetOfInterestExpense']},      # 손익 'Total revenues net of interest expense'(20,062) — 계약 매출 태그는 일부(11,232)
    'BRK-A': {'revenue': ['Revenues']},                          # 'Total revenues'(105,647) — 계약 매출 태그는 보험료·임대·투자수익 빠짐(74,322)
    'BRK-B': {'revenue': ['Revenues']},
    'XOM': {'revenue': ['RevenueFromContractWithCustomerIncludingAssessedTax', 'RevenueFromContractWithCustomerExcludingAssessedTax',
                        'SalesRevenueNet']},                     # 'Sales and other operating revenue'(110,503) — 'Revenues'는 지분법·기타수익 포함 합계(113,164)
}
# 설비투자 = 유형자산 취득 + 따로 적는 자본화 소프트웨어·임대용 장비(MA 'Capitalized software', IBM 'Investment in software',
# CAT 'Expenditures for equipment leased to others' — 원문 대조로 Yahoo 값과 일치). 기본 태그가 유형자산(PP&E)일 때만 더한다(합계 태그면 이중 계산).
# 같은 지출의 대체 태그는 한 묶음에서 앞의 하나만(검토 12/12 GPT·제미나이 — 소프트웨어 태그 이중 합산 막기).
CAPEX_ADD = [['PaymentsToDevelopSoftware', 'PaymentsForSoftware', 'PaymentsToAcquireSoftware'], ['PaymentsToAcquireEquipmentOnLease']]
POOL = {'revenue': 'revenue', 'cost_of_revenue': 'cogs', 'op_cash': 'opcf', 'capex': 'capex', 'inventory': 'inventory', 'rpo': 'rpo'}
QDAYS = 91.25  # 분기 날수(재고·매출채권 일수)


def pool_series(tk):
    """공동 풀(series:sec) — 서버 장부에만 있다. 없거나 못 읽으면 {}."""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'))
        import ledger
        got = ledger.get_series([f'sec:{tk}.{v}' for v in POOL.values()])
    except Exception:
        return {}
    out = {}
    for k, v in POOL.items():
        rows = got.get(f'sec:{tk}.{v}') or []
        out[k] = {r['date']: r['value'] for r in rows if isinstance(r.get('value'), (int, float))}
    return out


def fetch(cik):
    url = f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json'
    req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r), url


def d(s):
    return D.date.fromisoformat(s)


def units(facts, tag):
    f = facts.get('us-gaap', {}).get(tag)
    if not f:
        return []
    u = f['units']
    for k in ('USD', 'USD/shares'):
        if k in u:
            return u[k]
    return next(iter(u.values()))


def quarter_ends(facts):
    """10-Q·10-K 분기 말 날짜(회사 회계 분기) — 매출 태그의 기간 끝."""
    ends = set()
    for tag in DUR['revenue']:
        for x in units(facts, tag):
            if x.get('form') in ('10-Q', '10-K') and 'start' in x:
                days = (d(x['end']) - d(x['start'])).days
                if 80 <= days <= 100 or 350 <= days <= 380 or 170 <= days <= 190 or 260 <= days <= 280:
                    ends.add(x['end'])
    return sorted(ends)


def dur_value(facts, tags, end, prev_end):
    """end로 끝나는 분기(약 90일) 값. 없으면 누적 차이로."""
    for tag in tags:
        xs = [x for x in units(facts, tag) if 'start' in x and x['end'] == end]
        if not xs:
            continue
        xs.sort(key=lambda x: x.get('filed', ''), reverse=True)
        for x in xs:
            if 80 <= (d(x['end']) - d(x['start'])).days <= 100:
                return x['val'], tag, x.get('accn'), 'q'
        # 누적 값 − 같은 시작의 앞 분기 누적
        if prev_end:
            for x in xs:
                s = x['start']
                for y in units(facts, tag):
                    if y.get('start') == s and y['end'] == prev_end:
                        return x['val'] - y['val'], tag, x.get('accn'), 'ytd-diff'
    return None, None, None, None


SHARES = {'diluted': ['WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted'],
          'basic': ['WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted']}


def q4_shares(facts, tags, end, prev_end):
    """연간과 앞 세 분기의 가중평균 주식 수로 마지막 분기 주식 수를 되짚음(날수로 가중)."""
    for tag in tags:
        xs = sorted((x for x in units(facts, tag) if 'start' in x and x['end'] == end), key=lambda x: x.get('filed', ''), reverse=True)
        for x in xs:
            for y in units(facts, tag):
                if y.get('start') == x['start'] and y['end'] == prev_end:
                    a, b = (d(end) - d(x['start'])).days + 1, (d(prev_end) - d(x['start'])).days + 1
                    if a > b:
                        return (x['val'] * a - y['val'] * b) / (a - b)
    return None


# 회사 보도자료에 적힌 마지막 분기 희석 EPS(되짚은 값보다 앞섬). 분기 말 → 값
EPS_PRESS = {'LITE': {'2026-06-27': -84.65}}   # 2026-11-02 8-K 별첨 99.1 "GAAP net loss of $7.2 billion, or $84.65 per diluted share"


def q4_eps(facts, net, end, prev_end):
    """마지막 분기 EPS = 그 분기 순이익 ÷ 그 분기 주식 수. 연간 EPS에서 앞 세 분기 EPS를 빼면 주식 수가 달라 틀린다
    (루멘텀 FY26 4분기: 뺀 값 -95.55, 회사 보도자료 -84.65). 손실 분기는 희석 주식을 더하지 않으므로 기본 주식 수를 쓴다."""
    if net is None or not prev_end:
        return None
    n = q4_shares(facts, SHARES['basic' if net < 0 else 'diluted'], end, prev_end)
    return round(net / n, 2) if n and n > 0 else None


def inst_value(facts, tags, end):
    for tag in tags:
        xs = [x for x in units(facts, tag) if 'start' not in x and x['end'] == end]
        if xs:
            xs.sort(key=lambda x: x.get('filed', ''), reverse=True)
            return xs[0]['val'], tag
    return None, None


def build(tk, cik, nq=9, pool=True):
    data, url = fetch(cik)
    facts = data['facts']
    pl = pool_series(tk) if pool else {}
    ends = quarter_ends(facts)
    # 분기 말만(서로 80일 넘게 떨어진 것)
    qe = []
    for e in ends:
        if not qe or (d(e) - d(qe[-1])).days > 75:
            qe.append(e)
    qe = qe[-(nq + 4):]
    rows = []
    for i, e in enumerate(qe):
        prev = qe[i - 1] if i else None
        row = {'end': e}
        meta = {}
        pc = PER_CO.get(tk, {})
        for k, tags in DUR.items():
            v, tag, accn, how = (None, None, None, None)
            if pc.get(k):
                v, tag, accn, how = dur_value(facts, pc[k], e, prev)
            if tag is None:
                v, tag, accn, how = dur_value(facts, tags, e, prev)
            elif how:
                how = how + '/per_co'
            row[k] = v
            if tag:
                meta[k] = {'tag': tag, 'accn': accn, 'how': how}
        if 'ytd-diff' in str((meta.get('eps_diluted') or {}).get('how') or ''):
            v = (EPS_PRESS.get(tk) or {}).get(e)
            how = 'press' if v is not None else 'net/shares'
            v = v if v is not None else q4_eps(facts, row.get('net_income'), e, prev)
            meta['eps_diluted']['how'] = how if v is not None else 'none'
            row['eps_diluted'] = v   # 구할 수 없으면 비워 두고 보도자료·Yahoo 회차가 채움
        capex_add = {}
        if (meta.get('capex') or {}).get('tag') == 'PaymentsToAcquirePropertyPlantAndEquipment':
            for grp in CAPEX_ADD:
                v, tag, _a, _h = dur_value(facts, grp, e, prev)
                if v:
                    capex_add[tag] = v
        for k, tags in INST.items():
            v, tag = inst_value(facts, tags, e)
            row[k] = v
            if tag:
                meta[k] = {'tag': tag}
        for k in POOL:  # 풀 값이 있으면 풀 값(같은 분기 말 날짜)
            pv = (pl.get(k) or {}).get(e)
            if pv is not None:
                differs = row.get(k) is not None and abs(pv - row[k]) > 0.02 * abs(row[k] or 1)
                if differs:
                    meta.setdefault(k, {})['pool_diff'] = pv
                if 'per_co' in str((meta.get(k) or {}).get('how') or '') and row.get(k) is not None:
                    continue   # 회사별 태그로 고른 값은 풀(옛 정의)이 덮지 않음 — 차이만 기록
                if k == 'capex' and capex_add and differs:
                    capex_add = {}   # 풀 값이 유형자산 단독 값과 다르면(이미 합계일 수 있음) 더하지 않음
                row[k] = pv
                meta.setdefault(k, {})['how'] = 'pool'
        if capex_add and row.get('capex') is not None:   # 유형자산(SEC 또는 같은 값의 풀)에 따로 적는 줄을 더함
            row['capex'] = row['capex'] + sum(capex_add.values())
            meta['capex']['add'] = capex_add
        if row.get('cost_of_revenue') is None and row.get('revenue') is not None and row.get('gross_profit') is not None:
            row['cost_of_revenue'] = row['revenue'] - row['gross_profit']
            meta['cost_of_revenue'] = {'how': 'revenue-gross'}
        if row['gross_profit'] is None and row['revenue'] is not None and row['cost_of_revenue'] is not None:
            row['gross_profit'] = row['revenue'] - row['cost_of_revenue']
            meta['gross_profit'] = {'how': 'revenue-cost'}
        # 회계 분기 이름(fy·fp)은 그 끝 날짜를 가진 10-Q/10-K 항목에서
        for x in [y for t in DUR['revenue'] for y in units(facts, t)]:
            if x['end'] == e and x.get('fy'):
                row.setdefault('form', x.get('form'))
                row.setdefault('filed', x.get('filed'))
                row.setdefault('accn', x.get('accn'))
        row['src'] = meta
        rows.append(row)
    # 파생: 마진·성장률
    by_end = {r['end']: r for r in rows}
    for i, r in enumerate(rows):
        rev = r.get('revenue')
        if rev:
            r['gross_margin_pct'] = round(100 * r['gross_profit'] / rev, 1) if r.get('gross_profit') is not None else None
            r['op_margin_pct'] = round(100 * r['op_income'] / rev, 1) if r.get('op_income') is not None else None
        prev = rows[i - 1] if i else None
        yago = next((x for x in rows if 350 <= (d(r['end']) - d(x['end'])).days <= 380), None)
        for k in ('revenue', 'capex', 'op_income'):
            if r.get(k) and yago and yago.get(k):
                r[f'{k}_yoy_pct'] = round(100 * (r[k] / yago[k] - 1), 1)
            if r.get(k) and prev and prev.get(k):
                r[f'{k}_qoq_pct'] = round(100 * (r[k] / prev[k] - 1), 1)
        for k in ('inventory', 'receivables', 'rpo'):
            if r.get(k) and prev and prev.get(k):
                r[f'{k}_qoq_pct'] = round(100 * (r[k] / prev[k] - 1), 1)
            if r.get(k) and yago and yago.get(k):
                r[f'{k}_yoy_pct'] = round(100 * (r[k] / yago[k] - 1), 1)
        if r.get('gross_margin_pct') is not None and prev and prev.get('gross_margin_pct') is not None:
            r['gross_margin_qoq_bp'] = round(100 * (r['gross_margin_pct'] - prev['gross_margin_pct']))
        derive_watch(r, prev, yago)
    rows = rows[-nq:]
    return {'ticker': tk, 'cik': int(cik), 'name': data.get('entityName'), 'source': url,
            'fetched_at': D.datetime.now(D.timezone.utc).isoformat(timespec='seconds'), 'quarters': rows}


def derive_watch(r, prev, yago):
    """WATCH_NUMBERS 1·2절 파생 칸(코드 계산). 값이 없으면 칸을 만들지 않는다."""
    rev, cogs = r.get('revenue'), r.get('cost_of_revenue')
    if r.get('op_cash') is not None and r.get('capex') is not None:
        r['fcf'] = r['op_cash'] - r['capex']
        if rev:
            r['fcf_margin_pct'] = round(100 * r['fcf'] / rev, 1)
        if r['op_cash'] > 0:
            r['capex_to_opcash_pct'] = round(100 * r['capex'] / r['op_cash'], 1)
    if r.get('sbc') is not None and rev:
        r['sbc_pct'] = round(100 * r['sbc'] / rev, 1)
    if r.get('inventory') is not None and cogs:
        r['dio'] = round(r['inventory'] / cogs * QDAYS, 1)
    if r.get('receivables') is not None and rev:
        r['dso'] = round(r['receivables'] / rev * QDAYS, 1)
    if r.get('op_margin_pct') is not None and prev and prev.get('op_margin_pct') is not None:
        r['op_margin_qoq_bp'] = round(100 * (r['op_margin_pct'] - prev['op_margin_pct']))
    for k in ('gross_margin_pct', 'op_margin_pct'):
        if r.get(k) is not None and yago and yago.get(k) is not None:
            r[k.replace('_pct', '_yoy_bp')] = round(100 * (r[k] - yago[k]))
    for k in ('dio', 'dso'):
        if r.get(k) is not None and prev and prev.get(k) is not None:
            r[f'{k}_qoq_days'] = round(r[k] - prev[k], 1)
    if prev and prev.get('revenue_yoy_pct') is not None:
        r['revenue_yoy_prev_pct'] = prev['revenue_yoy_pct']
    for k in ('deferred_revenue', 'customer_deposits', 'supplier_prepaid', 'purchase_obligation', 'lease_not_commenced'):
        if r.get(k) and yago and yago.get(k):
            r[f'{k}_yoy_pct'] = round(100 * (r[k] / yago[k] - 1), 1)
        if r.get(k) and prev and prev.get(k):
            r[f'{k}_qoq_pct'] = round(100 * (r[k] / prev[k] - 1), 1)
    if r.get('rpo_yoy_pct') is not None and r.get('revenue_yoy_pct') is not None:
        r['rpo_gap_pp'] = round(r['rpo_yoy_pct'] - r['revenue_yoy_pct'], 1)  # RPO 성장 − 매출 성장(%p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('pairs', nargs='+', help='티커:CIK')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, 'numbers.json')
    res = json.load(open(path)) if os.path.exists(path) else {}
    for p in a.pairs:
        tk, cik = p.split(':')
        try:
            res[tk] = build(tk, cik)
            q = res[tk]['quarters'][-1]
            print(tk, q['end'], q.get('revenue'), q.get('gross_margin_pct'), q.get('op_margin_pct'), q.get('eps_diluted'))
        except Exception as e:
            print(tk, '실패', e, file=sys.stderr)
        time.sleep(0.3)
    json.dump(res, open(path, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
