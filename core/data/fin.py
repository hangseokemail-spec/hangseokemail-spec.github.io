#!/usr/bin/env python3
"""회사마다 재무 숫자 한 줄. 스크리너, 지금 사?, 레이더, TOP100, 자산관리사가 함께 읽는 한 곳(1/1 석스님 "실적이 나오면 여기에도 이익 같은거 바로 반영되게 … current ratio나 이런거 10k 보고 다 채워놓고").

  SEC_UA="이름 메일" python3 core/data/fin.py --hub . [--only MU,ORCL] [--all]     # core/data/fin.json

- 확정 숫자: 10-Q나 10-K가 새로 접수된 회사만 SEC companyfacts를 다시 받는다. 접수 목록은 earn_days.py가 그날 받은 원문을 함께 쓴다(once.py)
- 최근 네 분기 합 = 지난 회계연도 + 올해 누적 - 지난해 같은 누적. 한 분기 = 석 달 값, 없으면 누적의 차이
- 주식 분할: 같은 기간의 희석 주식 수를 처음 낸 값과 나중에 고쳐 낸 값으로 견주어, 옛 주당 이익을 지금 주식 수에 맞춘다
- 은행, 보험, 증권은 유동비율과 매출총이익률을 비운다. 없는 값은 null이고 0으로 채우지 않는다. AI를 쓰지 않는다
"""
import argparse, csv, datetime as dt, json, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'radar')]
import once  # noqa: E402
from sec_numbers import PER_CO  # noqa: E402

KST = dt.timezone(dt.timedelta(hours=9))
UA = os.environ.get('SEC_UA', '').strip() or 'seoks research'
FORMS = ('10-Q', '10-K', '10-Q/A', '10-K/A', '10-KT', '10-QT')
VER = 1
DUR = {
    'rev': ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenuesNetOfInterestExpense', 'SalesRevenueNet', 'RegulatedAndUnregulatedOperatingRevenue', 'RealEstateRevenueNet', 'RevenueFromContractWithCustomerIncludingAssessedTax'],
    'gross': ['GrossProfit'],
    'cost': ['CostOfRevenue', 'CostOfGoodsAndServicesSold', 'CostOfGoodsSold'],
    'op': ['OperatingIncomeLoss'],
    'net': ['NetIncomeLossAvailableToCommonStockholdersBasic', 'NetIncomeLoss', 'ProfitLoss'],
    'cfo': ['NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'],
    'capex': ['PaymentsToAcquirePropertyPlantAndEquipment', 'PaymentsToAcquireProductiveAssets', 'PaymentsToAcquireOtherPropertyPlantAndEquipment', 'PaymentsForCapitalImprovements'],
    'int': ['InterestExpense', 'InterestExpenseNonoperating', 'InterestExpenseDebt', 'InterestPaidNet'],
    'da': ['DepreciationDepletionAndAmortization', 'DepreciationAmortizationAndAccretionNet', 'DepreciationAndAmortization', 'Depreciation'],
    'pretax': ['IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest', 'IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments'],
    'buy': ['PaymentsForRepurchaseOfCommonStock'],
    'eps': ['EarningsPerShareDiluted', 'EarningsPerShareBasicAndDiluted', 'IncomeLossFromContinuingOperationsPerDilutedShare'],
    'dps': ['CommonStockDividendsPerShareDeclared', 'CommonStockDividendsPerShareCashPaid'],
    'divp': ['PaymentsOfDividendsCommonStock', 'DividendsCommonStockCash', 'DividendsCommonStock', 'PaymentsOfOrdinaryDividends', 'PaymentsOfDividends'],
}
BANK = (['InterestIncomeExpenseNet', 'InterestIncomeExpenseNonoperatingNet'], ['NoninterestIncome'])
SH = ['WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted', 'WeightedAverageNumberOfSharesOutstandingBasic']
INST = {
    'ca': ['AssetsCurrent'], 'cl': ['LiabilitiesCurrent'], 'inv': ['InventoryNet', 'InventoryNetOfAllowancesCustomerAdvancesAndProgressBillings', 'RetailRelatedInventoryMerchandise', 'AirlineRelatedInventoryNet', 'AirlineRelatedInventory', 'PublicUtilitiesInventory'],
    'cash': ['CashAndCashEquivalentsAtCarryingValue', 'Cash', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsIncludingDisposalGroupAndDiscontinuedOperations'],
    'sti': ['ShortTermInvestments', 'MarketableSecuritiesCurrent', 'AvailableForSaleSecuritiesDebtSecuritiesCurrent'],
    'eq': ['StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest'], 'assets': ['Assets'],
    'ltd': ['LongTermDebtNoncurrent', 'LongTermDebtAndCapitalLeaseObligations', 'LongTermNotesPayable', 'SeniorLongTermNotes', 'LongTermNotesAndLoans', 'ConvertibleLongTermNotesPayable', 'UnsecuredLongTermDebt', 'ConvertibleDebtNoncurrent', 'ConvertibleNotesPayable', 'OtherLongTermDebtNoncurrent'], 'debt': ['LongTermDebt', 'DebtLongtermAndShorttermCombinedAmount', 'LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities', 'DebtAndCapitalLeaseObligations', 'UnsecuredDebt', 'NotesPayable', 'SeniorNotes'],
    'std': ['DebtCurrent', 'NotesAndLoansPayableCurrent'], 'ltc': ['LongTermDebtCurrent', 'LongTermDebtAndCapitalLeaseObligationsCurrent', 'NotesPayableCurrent', 'ConvertibleDebtCurrent', 'ConvertibleNotesPayableCurrent'], 'sb': ['ShortTermBorrowings', 'CommercialPaper'],
}
DEBTY, NOTDEBT = 'Interest(Expense|Paid)|Debt|Borrow|NotesPay', 'Securit|Unused|Capacity|Maximum|Percent|Rate|Investment|DeferredFinance|Receiv|IncomeTax|Lease|OtherThan'
D = dt.date.fromisoformat


def get(url, age):
    def direct():
        time.sleep(.12)
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60) as r:
            b = r.read()
        json.loads(b)
        return b
    return json.loads(once.fetch(url, direct, age))


def raw(url):
    time.sleep(.15)
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90) as r:
        return r.read()


def inst_facts(xml, accn, form, filed):
    """보고서에 딸린 XBRL 원문에서 회사 전체 값만 → companyfacts와 같은 모양. SEC 표에 늦게 실리거나 빠진 보고서를 메운다"""
    cx, un, out = {}, {}, {}
    loc = lambda e: e.tag.rsplit('}', 1)[-1]
    root = ET.fromstring(xml)
    for e in root:
        if loc(e) == 'context':
            d = {loc(x): (x.text or '').strip() for x in e.iter()}
            if 'segment' not in d and 'scenario' not in d:
                cx[e.get('id')] = (d.get('startDate'), d.get('endDate') or d.get('instant'))
        elif loc(e) == 'unit':
            un[e.get('id')] = '/'.join(x.text.strip().split(':')[-1] for x in e.iter() if loc(x) == 'measure')
    for e in root:
        if 'us-gaap' in e.tag and e.get('contextRef') in cx and (e.text or '').strip():
            try:
                v = float(e.text)
            except ValueError:
                continue
            a, b = cx[e.get('contextRef')]
            x = {'end': b, 'val': v, 'accn': accn, 'form': form, 'filed': filed}
            if a:
                x['start'] = a
            out.setdefault(loc(e), {}).setdefault(un.get(e.get('unitRef'), ''), []).append(x)
    return out


def missing(cf, cik, f, n=5):
    """SEC 표에 없는 최근 보고서(다섯 개까지)를 원문에서 읽어 더한다. → 더한 보고서 수"""
    g = cf.setdefault('facts', {}).setdefault('us-gaap', {})
    have = {x['accn'] for tag in DUR['net'] + DUR['cfo'] + INST['assets'] for u in g.get(tag, {}).get('units', {}).values() for x in u}
    k = 0
    for form, accn, filed in [x for x in zip(f['form'], f['accessionNumber'], f['filingDate']) if x[0] in ('10-Q', '10-K')][:n]:
        if accn in have:
            continue
        base = f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accn.replace("-", "")}'
        name = next((x['name'] for x in json.loads(raw(base + '/index.json'))['directory']['item'] if x['name'].endswith('_htm.xml')), None)
        if not name:
            continue
        for tag, us in inst_facts(raw(f'{base}/{name}'), accn, form, filed).items():
            for u, x in us.items():
                g.setdefault(tag, {}).setdefault('units', {}).setdefault(u, []).extend(x)
        k += 1
    return k


class Book:
    """한 회사의 companyfacts. 같은 기간은 가장 나중에 접수된 값을 쓴다"""
    def __init__(s, cf, t='', hint=None):
        s.hint = hint      # 매출 이름표가 여럿일 때만 쓰는 견줄 값(백만 달러)
        s.g, s.t, s.c, s.tag = (cf.get('facts') or {}).get('us-gaap') or {}, t, {}, {}

    def rows(s, tag):
        if tag not in s.c:
            last, first = {}, {}
            for u in (s.g.get(tag) or {}).get('units', {}).items():
                if u[0] not in ('USD', 'USD/shares', 'shares'):
                    continue
                for x in u[1]:
                    if x.get('form') not in FORMS:
                        continue
                    k = (x.get('start'), x['end'])
                    yr = k[0] and (D(k[1]) - D(k[0])).days > 348      # 한 해 값은 연차보고서의 것만. 분기 보고서가 기간을 잘못 단 곳이 있다(FIX)
                    if yr and not x['form'].startswith('10-K') and last.get(k, (0, 0, 0))[-1]:
                        continue
                    if k not in last or x['filed'] >= last[k][1] or (yr and x['form'].startswith('10-K') and not last[k][2]):
                        last[k] = (x['val'], x['filed'], x['form'].startswith('10-K'))
                    if k not in first or x['filed'] < first[k][1]:
                        first[k] = (x['val'], x['filed'])
            last = {k: v[:2] for k, v in last.items()}
            if tag in DUR['eps'] + DUR['dps'] + SH:      # 분할 전에 접수된 값은 지금 주식 수에 맞춘다. 견줄 때 쓰는 first는 처음 값 그대로
                if tag not in SH:
                    last = {k: (v / s.fit(at), at) for k, (v, at) in last.items()}
                elif hasattr(s, '_sp'):
                    last = {k: (v * s.fit(at), at) for k, (v, at) in last.items()}
                else:
                    return last, first
            s.c[tag] = last, first
        return s.c[tag]

    def end(s):
        """가장 최근 분기의 끝 날과 그 보고서"""
        best = None
        for tag in DUR['net'] + DUR['rev'][:3]:
            for u in (s.g.get(tag) or {}).get('units', {}).get('USD', []):
                if u.get('form') in FORMS and u.get('start') and (best is None or (u['end'], u['filed']) > best[:2]):
                    best = (u['end'], u['filed'], u['form'], u['accn'])
        return best

    def span(s, tag, end, lo, hi, which=0):
        best = None
        for (a, b), v in s.rows(tag)[which].items():
            if a and abs((D(b) - D(end)).days) <= 8 and lo <= (D(b) - D(a)).days + 1 <= hi and (best is None or v[1] > best[1]):
                best = (v[0], v[1], a, b)
        return best

    def ytd(s, tag, end, which=0):
        """end까지의 올해 누적. 가장 긴 것"""
        for lo, hi in ((350, 380), (245, 290), (160, 200), (75, 125)):
            r = s.span(tag, end, lo, hi, which)
            if r:
                return r
        return None

    def ttm(s, tag, end, kin=()):
        y = s.ytd(tag, end)
        if not y:
            return None
        n = (D(y[3]) - D(y[2])).days + 1
        if n >= 350:
            return y[0]
        p = s.span(tag, (D(y[3]) - dt.timedelta(days=364)).isoformat(), n - 9, n + 9)
        if not p:
            return None
        for g in (tag, *kin):       # 이름표를 바꾼 회사는 지난해 누적이 같은 다른 이름표에서 한 해 값을 읽는다
            fy = s.span(g, (D(y[2]) - dt.timedelta(days=1)).isoformat(), 350, 380)
            q = p if g == tag else s.span(g, p[3], n - 9, n + 9)
            if fy and q and abs(q[0] - p[0]) <= abs(p[0]) * .01:
                o = s.rows(g)[1].get((q[2], q[3]))      # 사업을 떼어 내 지난해를 고쳐 적었으면, 한 해 값과 같은 기준인 처음 누적을 뺀다
                back = o[0] if o and o[0] and g not in DUR['eps'] + DUR['dps'] and abs(q[0] / o[0] - 1) > .02 and fy[1] < q[1] else q[0]
                return fy[0] + y[0] - back
        return None

    def recast(s, tag, end):
        """지난해 매출을 2% 넘게 고쳐 적었나(사업을 떼어 냈을 때). 네 분기 합에 옛 기준이 섞인다"""
        y = s.ytd(tag, end)
        p = y and s.span(tag, (D(y[3]) - dt.timedelta(days=364)).isoformat(), *[(D(y[3]) - D(y[2])).days + k for k in (-8, 10)])
        o = p and s.rows(tag)[1].get((p[2], p[3]))
        return bool(o and o[0] and abs(p[0] / o[0] - 1) > .02)

    def qtr(s, tag, end):
        c = [(abs((D(b) - D(a)).days - 90), v[0]) for (a, b), v in s.rows(tag)[0].items() if a and abs((D(b) - D(end)).days) <= 8 and 75 <= (D(b) - D(a)).days + 1 <= 125]
        if c:
            return min(c)[1]
        for lo, hi, plo, phi in ((350, 380, 245, 290), (245, 290, 160, 200), (160, 200, 75, 125)):
            r = s.span(tag, end, lo, hi)
            if r:
                n = [x for x in s.rows(tag)[0] if x[0] and abs((D(x[0]) - D(r[2])).days) <= 4 and plo <= (D(x[1]) - D(x[0])).days + 1 <= phi]
                return r[0] - s.rows(tag)[0][max(n, key=lambda x: x[1])][0] if n else None
        return None

    def fit(s, filed):
        """그날 접수된 주당 값이 지금 주식 수와 몇 배 다른가. 분할은 같은 기간의 희석 주식 수가 나중 보고서에서 1.4배 넘게 달라진 것으로 안다"""
        if not hasattr(s, '_sp'):
            sp = {}
            for tag in SH:
                last, first = s.rows(tag)
                for k in last:
                    (a, at), (b, to) = first[k], last[k]
                    if a and b and to > at and .02 < b / a < 60 and not .72 < b / a < 1.4 and D(to) > dt.date.today() - dt.timedelta(days=1500):
                        x = next((x for x in sp.values() if abs(x[0] / (b / a) - 1) < .08), None)
                        if x:
                            x[1] = min(x[1], to)
                            x[2] += 1
                        else:
                            sp[k] = [b / a, to, 1]
            s._sp = [x for x in sp.values() if x[2] > 1]
        f = 1
        for r, to, _ in s._sp:
            if filed < to:
                f *= near(r)
        return f

    def pick(s, k, end, fn):
        tags = PER_CO.get(s.t, {}).get('revenue') if k == 'rev' else None
        tags = (tags or []) + DUR[k]
        got = [(fn(g, end, tags) if fn == s.ttm else fn(g, end), g) for g in tags if g in s.g]
        got = [x for x in got if x[0] is not None]
        if not got:
            return None, None
        if k == 'rev' and not (tags and tags[0] in (PER_CO.get(s.t, {}).get('revenue') or []) and got[0][1] == tags[0]):
            main = [x for x in got if x[1] != DUR['rev'][-1]] or got      # 담배, 술 회사는 걷어서 낼 세금을 넣은 매출도 싣는다
            if s.hint and fn == s.ttm:      # 안에서 주고받은 매출까지 더한 줄이나 일부만 적은 줄을 거른다
                x = min(main, key=lambda x: abs(x[0] / 1e6 / s.hint - 1))
                return x if x[0] / 1e6 / s.hint > .6 else (None, None)
            return max(main, key=lambda x: x[0])
        return got[0]

    def inst(s, k, end):
        if k == 'debt':       # 빚 모두. 이름표마다 일부만 적은 곳이 있어 가장 큰 것
            c = [v[0] for g in INST[k] for (a, b), v in s.rows(g)[0].items() if a is None and abs((D(b) - D(end)).days) <= 8]
            return max(c, default=None)
        for g in INST[k]:
            c = [(v[1], v[0]) for (a, b), v in s.rows(g)[0].items() if a is None and abs((D(b) - D(end)).days) <= 8]
            if c:
                return max(c)[1]
        return None


def line(cf, t, fin=False, hint=None):
    """companyfacts → 한 줄. 돈은 백만 달러"""
    b = Book(cf, t, None if fin else hint)
    e = b.end()
    if not e:
        return None
    end, filed, form, accn = e
    ago = lambda n, x=end: (D(x) - dt.timedelta(days=round(364.25 * n))).isoformat()
    m = lambda v: None if v is None else round(v / 1e6, 1)
    o = {'end': end, 'filed': filed, 'form': form, 'accn': accn}
    for k in DUR:
        per = k in ('eps', 'dps')
        v, tag = b.pick(k, end, b.ttm)
        r = (lambda x: None if x is None else round(x, 3)) if per else m
        o[k] = r(v)
        if k == 'rev':
            rt, b.hint = tag, None
            o['mix'] = 1 if tag and b.recast(tag, end) else None
        if k in ('rev', 'gross', 'cost', 'op', 'net', 'eps', 'cfo'):
            one = lambda x: (b.qtr(tag, x) if tag else None)
            p = b.ttm(tag, ago(1), DUR[k]) if tag else None
            if p is None:
                p = b.pick(k, ago(1), b.ttm)[0]
            o[k + '_1'] = r(p) if p is not None else None
            q = one(end)
            o[k + '_q'] = r(q if q is not None else b.pick(k, end, b.qtr)[0])
            q = one(ago(1))
            o[k + '_q1'] = r(q if q is not None else b.pick(k, ago(1), b.qtr)[0])
    if o['gross'] is None and None not in (o['rev'], o['cost']):
        o['gcalc'] = 1          # 매출에서 원가를 빼서 셈한 것. 원가 줄이 비용의 일부뿐인 업종에서는 쓰지 않는다
        for z in ('', '_1', '_q', '_q1'):
            a, c = o['rev' + z], o['cost' + z]
            o['gross' + z] = round(a - c, 1) if None not in (a, c) else None
    if fin:      # 은행: 순이자수익 + 이자 밖의 수익
        for z, f, x in (('', b.ttm, end), ('_1', b.ttm, ago(1)), ('_q', b.qtr, end), ('_q1', b.qtr, ago(1))):
            a, c = (next((v for g in gs if g in b.g for v in [f(g, x)] if v is not None), None) for gs in BANK)
            if None not in (a, c):
                o['rev' + z] = max(m(a + c), o['rev' + z] or 0)
    for k in INST:
        o[k] = m(b.inst(k, end))
    sh = next((x for g in SH for x in [b.span(g, end, 75, 125) or b.ytd(g, end)] if x), None)
    o['sh'] = m(sh[0]) if sh else None
    sh1 = next((x for g in SH for x in [b.span(g, ago(1), 75, 125) or b.ytd(g, ago(1))] if x), None)
    o['sh_1'] = m(sh1[0]) if sh1 else None
    for z, n in (('', 'sh'), ('_q', 'sh'), ('_1', 'sh_1'), ('_q1', 'sh_1')):      # 분할이나 합병으로 주당 이익이 어긋난 곳은 순이익을 주식 수로 나눈 값
        a, c, q = o['eps' + z], o['net' + z], o[n]
        if c is not None and q and (a is None or abs(a * q - c) > max(abs(c) * .1, q * .03)):
            o['eps' + z] = round(c / q, 3)
            o['calc'] = 1
    # 배당. 주당 값(dps)과 실제로 나간 돈(divp)을 따로 둔다. 분기 배당을 한 해 칸에 적거나 아예 안 적는 회사가 많아 읽는 쪽에서 맞춰 본다.
    # nodiv는 배당을 낸 자국이 한 해 안에 전혀 없을 때만 적는다. 둘 다 없으면 모르는 것이지 배당이 없는 것이 아니다
    if (o['divp'] or 0) <= 0:
        o['divp'] = None
    if not o['dps'] and not o['divp']:
        seen = any(x['val'] and x['end'] > ago(1.1) for g in DUR['dps'] + DUR['divp'] + ['DividendsPayableCurrent', 'Dividends', 'DividendsCash'] for u in cf['facts']['us-gaap'].get(g, {}).get('units', {}).values() for x in u)
        o['nodiv'] = None if seen else 1
    # 세 해 동안 해마다 얼마나 컸나
    a, c = o['rev'], rt and b.ttm(rt, ago(3), DUR['rev']) or b.pick('rev', ago(3), b.ttm)[0]
    o['rev3'] = round(((a / m(c)) ** (1 / 3) - 1) * 100, 1) if a and c and c > 0 and a > 0 else None
    debt = [o.pop(k) for k in ('ltd', 'debt', 'std', 'ltc', 'sb')]
    ltd, al, std, ltc, sb = debt
    cur = std if std is not None else (ltc or 0) + (sb or 0) if (ltc, sb) != (None, None) else None
    a = None if ltd is None else ltd + (cur or 0)
    o['debt'] = None if a is None and al is None else round(al + (sb or 0) if a is None else al if al and al > a * 1.15 else a, 1)      # 짧은 빚만 적힌 곳은 긴 빚을 못 찾은 것이라 비운다
    us = cf['facts']['us-gaap']
    last = lambda rx, no: [abs(x['val']) for g, v in us.items() if re.search(rx, g) and not re.search(no, g) for x in v['units'].get('USD', [])[-4:] if x['end'] > ago(1.1) and x['val']]
    if o['debt'] is None and not fin and not any(v > 1e7 for v in last(DEBTY, NOTDEBT)):
        o['debt'] = 0.0      # 빚, 이자, 빌리고 갚은 돈의 자국이 한 해 동안 1천만 달러도 없다
    if o['inv'] is None and o['ca'] and any(v > o['ca'] * 3e4 for v in last('Inventor', 'Reserve|Increase|Tax|Write|Step')):
        o['noinv'] = 1       # 재고가 있는데 낯선 이름으로 적은 곳. 재고를 0으로 보면 안 된다
    o.pop('cost'), [o.pop('cost' + z) for z in ('_1', '_q', '_q1')]
    if fin:
        for k in ('gross', 'gross_1', 'gross_q', 'gross_q1', 'ca', 'cl', 'inv', 'op', 'op_1', 'op_q', 'op_q1', 'debt', 'cfo', 'cfo_1', 'cfo_q', 'cfo_q1', 'capex', 'int', 'da'):
            o[k] = None
    return {k: v for k, v in o.items() if v is not None}


def near(r):
    """1.4배, 9.97배처럼 잰 값을 실제 분할 비율로"""
    return min([2, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 30, 50, 1.5, .5, .1, .2, .25, .05, 1 / 3], key=lambda x: abs(x / r - 1)) if r > 0 else 1


def universe(hub):
    """→ {티커: (회사 번호, 금융인가)}. 지금 사?의 명단에서 지수와 비상장을 뺀다"""
    import earn_days
    ts = [r[0] for r in json.load(open(os.path.join(hub, 'tech/data/index.json'), encoding='utf-8'))['rows'] if r[0] not in ('SPY', 'QQQ', 'ANT', 'PSTG')]
    c = earn_days.ciks(hub, ts)
    try:
        v = json.load(open(os.path.join(hub, 'core/data/fin_cik.json'), encoding='utf-8'))
    except OSError:
        v = {}
    c = {**v, **c}
    sub = {}
    with open(os.path.join(hub, 'chart/db/sp500.csv'), encoding='utf-8') as f:
        for r in csv.DictReader(f):
            sub[r['Symbol'].replace('.', '-')] = r['GICS Sub-Industry']
    bank = lambda t: any(w in sub.get(t, '') for w in ('Bank', 'Insurance', 'Brokerage', 'Consumer Finance', 'Multi-Sector Holdings')) or t in BANKS
    return {t: (c.get(t), bank(t)) for t in ts}


OLD = {'XOM': 34088}     # 회사 번호가 바뀐 곳은 옛 번호의 공시를 이어 읽는다
BANKS = {'HSBC', 'MUFG', 'RY', 'TD', 'SAN', 'BRK-A', 'BRK-B', 'RKT', 'GS', 'MS', 'SCHW'}


def save(path, out):
    """회사마다 한 줄. 바뀐 회사만 바뀐 줄로 남는다"""
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        f.write(json.dumps({k: v for k, v in out.items() if k != 'by'}, ensure_ascii=False)[:-1] + ', "by": {\n' + ',\n'.join(json.dumps(t) + ':' + json.dumps(r, separators=(',', ':')) for t, r in sorted(out['by'].items())) + '\n}}\n')
    os.replace(path + '.tmp', path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default='.')
    ap.add_argument('--only', default='')
    ap.add_argument('--all', action='store_true', help='새 보고서가 없어도 모두 다시')
    ap.add_argument('--min', type=float, default=5, help='이만큼(분) 지나면 남은 회사는 다음 회차로')
    a = ap.parse_args()
    path = os.path.join(a.hub, 'core/data/fin.json')
    old = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    by = old.get('by', {}) if old.get('ver') == VER else {}
    try:
        p = json.load(open(os.path.join(a.hub, 'core/data/companies/us_profile.json'), encoding='utf-8'))
        hints = {r[0]: r[p['cols'].index('sales')] for r in p['rows']}
    except OSError:
        hints = {}
    only, new, bad, none = set(filter(None, a.only.split(','))), [], [], []
    stop, late = time.time() + a.min * 60, 0
    for t, (cik, fin) in universe(a.hub).items():
        if only and t not in only:
            continue
        if not cik:
            none.append(t)
            continue
        if time.time() > stop:                              # 서버 줄을 오래 막지 않는다. 남은 곳은 다음 회차
            late += 1
            continue
        try:
            f = get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json', 12 * 3600)['filings']['recent']
            last = next((n for n, x in zip(f['accessionNumber'], f['form']) if x in ('10-Q', '10-K')), None)
            if not last:
                none.append(t)
                continue
            if by.get(t, {}).get('accn') == last and not a.all:
                continue
            cf = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json', 6 * 3600)
            if t in OLD:
                g = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{OLD[t]:010d}.json', 6 * 3600)['facts']['us-gaap']
                for tag, v in cf['facts']['us-gaap'].items():
                    for u, x in v['units'].items():
                        x += g.pop(tag, {}).get('units', {}).get(u, []) if tag in g and u in g[tag]['units'] else []
                cf['facts']['us-gaap'].update(g)
            try:
                k = missing(cf, cik, f)
                if k:
                    print(t, f'SEC 표에 없던 보고서 {k}개를 원문에서 읽음')
            except Exception as e:  # noqa: BLE001
                print(t, '원문 못 읽음', type(e).__name__, str(e)[:80])
            r = line(cf, t, fin, hints.get(t))
            if not r:
                none.append(t)
            elif t in by and r['accn'] == by[t]['accn'] and not a.all:
                print(t, '새 보고서가 SEC 표에 아직 없음', last)
            else:
                by[t] = r
                new.append(t)
        except Exception as e:  # noqa: BLE001  한 회사 때문에 멈추지 않는다. 앞 값을 둔다
            bad.append(t)
            print(t, type(e).__name__, str(e)[:120])
    out = {'ver': VER, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'src': 'SEC companyfacts(10-Q, 10-K)', 'note': '돈은 백만 달러. 맨 이름은 최근 네 분기 합, _1은 그 한 해 전, _q는 최근 한 분기, _q1은 지난해 같은 분기. 읽는 법 core/data/fin.py',
           'none': none if not only and not late else old.get('none', []), 'by': dict(sorted(by.items()))}
    if new or not old:
        save(path, out)
    print(f'새로 {len(new)}곳, 모두 {len(by)}곳, 분기 보고서가 없는 곳 {len(none)}: {" ".join(none)}. 못 받음 {len(bad)}: {" ".join(bad)}. 다음 회차로 {late}')
    return 1 if len(bad) > 30 else 0


if __name__ == '__main__':
    sys.exit(main())
