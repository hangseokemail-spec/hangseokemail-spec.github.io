#!/usr/bin/env python3
"""펀더멘털 앱 수집기 — SEC 공식 재무(XBRL)와 시세를 기업마다 한 파일로 모은다. 표준 라이브러리만 씀.

왜 따로 모으나: 기존 풀(stock/data/fund/US_STOCK.json)에는 부채·현금·주식보상·감가상각·주식 수가 없다.
여기서는 '언제 공시됐는지(filed)'를 값마다 남겨, 과거 어느 날에 알 수 있던 값만으로 다시 계산할 수 있게 한다.

  python3 collect.py facts  --out DIR [--tickers NVDA,MSFT | --list tickers.csv] [--max-age-h 20]
  python3 collect.py frames --out DIR            # 상장사 전체 연간 단면(사라진 회사 포함) — 성장·마진 기저율 측정용
다시 돌리면 이미 받은 파일은 건너뛴다(이어 돌리기). 결과: DIR/facts/<T>.json.gz, DIR/frames/<tag>-<CY>.json.gz, DIR/_status.json
환경: SEC_UA(SEC가 요구하는 이름·연락처). 없으면 일반 이름을 쓴다.
"""
import argparse, csv, datetime as dt, gzip, json, os, sys, time, urllib.request, urllib.error
UA = (os.environ.get('SEC_UA') or '').strip() or 'fundamental-research/1.0'
TAGS = """RevenueFromContractWithCustomerExcludingAssessedTax RevenueFromContractWithCustomerIncludingAssessedTax Revenues SalesRevenueNet SalesRevenueGoodsNet RevenuesNetOfInterestExpense InterestIncomeExpenseNet NoninterestIncome RegulatedAndUnregulatedOperatingRevenue RevenuesExcludingInterestAndDividends OperatingLeasesIncomeStatementLeaseRevenue
GrossProfit CostOfRevenue CostOfGoodsAndServicesSold CostOfGoodsSold OperatingIncomeLoss NetIncomeLoss NetIncomeLossAvailableToCommonStockholdersBasic ProfitLoss
IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments
IncomeTaxExpenseBenefit InterestExpense InterestExpenseNonoperating ResearchAndDevelopmentExpense
EarningsPerShareDiluted WeightedAverageNumberOfDilutedSharesOutstanding WeightedAverageNumberOfSharesOutstandingBasic
StockholdersEquity StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest PreferredStockValue MinorityInterest Assets Goodwill IntangibleAssetsNetExcludingGoodwill
CashAndCashEquivalentsAtCarryingValue CashCashEquivalentsAndShortTermInvestments ShortTermInvestments MarketableSecuritiesCurrent MarketableSecuritiesNoncurrent AvailableForSaleSecuritiesDebtSecuritiesCurrent AvailableForSaleSecuritiesDebtSecuritiesNoncurrent LongTermInvestments
LongTermDebt LongTermDebtNoncurrent LongTermDebtCurrent LongTermDebtAndCapitalLeaseObligations LongTermDebtAndCapitalLeaseObligationsCurrent DebtCurrent ShortTermBorrowings CommercialPaper DebtLongtermAndShorttermCombinedAmount
NetCashProvidedByUsedInOperatingActivities NetCashProvidedByUsedInOperatingActivitiesContinuingOperations PaymentsToAcquirePropertyPlantAndEquipment PaymentsToAcquireProductiveAssets
ShareBasedCompensation DepreciationDepletionAndAmortization DepreciationAmortizationAndAccretionNet DepreciationAndAmortization Depreciation AmortizationOfIntangibleAssets
PaymentsForRepurchaseOfCommonStock PaymentsOfDividendsCommonStock PaymentsOfDividends
InventoryNet AccountsReceivableNetCurrent RevenueRemainingPerformanceObligation ContractWithCustomerLiabilityCurrent""".split()
FRAMES_DUR = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax', 'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet',
              'OperatingIncomeLoss', 'NetIncomeLoss', 'GrossProfit', 'NetCashProvidedByUsedInOperatingActivities', 'PaymentsToAcquirePropertyPlantAndEquipment', 'ShareBasedCompensation']
FRAMES_INST = ['Assets', 'StockholdersEquity']
PRED = {'SYY': [96021], 'APA': [6769], 'XOM': [34088], 'GOOGL': [1288776], 'DIS': [1001039], 'BLK': [1364742], 'ETN': [31277], 'LIN': [884905], 'MDT': [64670], 'MRVL': [1058057], 'AVGO': [1649338, 1441634]}
_last = [0.0]
FORMS = ('10-K', '10-Q', '10-KT', '10-QT')
CORE = ('Assets', 'NetIncomeLoss', 'ProfitLoss')   # 이 가운데 하나도 없으면 재무제표가 빠진 보고서다
BACK = 400   # 며칠 앞의 보고서까지 빠졌는지 보나


def get(url, gap=0.13, tries=4):
    """JSON 받기. 404는 None, 그 밖의 실패는 예외 — 못 받은 것을 '없음'으로 적지 않게."""
    err = None
    for i in range(tries):
        w = gap - (time.time() - _last[0])
        if w > 0: time.sleep(w)
        _last[0] = time.time()
        try:
            r = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept-Encoding': 'gzip'})
            with urllib.request.urlopen(r, timeout=60) as f:
                b = f.read()
                return json.loads(gzip.decompress(b) if f.headers.get('Content-Encoding') == 'gzip' else b)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            err = e
        except Exception as e: err = e
        time.sleep(2 * (i + 1))
    raise RuntimeError(f'{url.split("?")[0]}: {err}')


def save(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with gzip.open(p + '.tmp', 'wt', encoding='utf-8') as f: json.dump(o, f, separators=(',', ':'))
    os.replace(p + '.tmp', p)


def absent(j, s, today=None):
    """제출 목록(s)에는 있는데 묶음 자료(j)에 값이 하나도 없는 정기 보고서, 오래된 것부터. 접수번호로 맞춰 보므로 가운데 분기만 빠진 것도 찾는다."""
    today = today or dt.date.today(); r = ((s or {}).get('filings') or {}).get('recent') or {}
    G = (j.get('facts') or {}).get('us-gaap') or {}; have = {x.get('accn') for k in CORE for L in (G.get(k) or {}).get('units', {}).values() for x in L}   # 표지 숫자만 있고 재무제표가 빠진 보고서도 빠진 것으로 본다
    o = [dict(form=f, end=r['reportDate'][i], filed=r['filingDate'][i], accn=r['accessionNumber'][i], doc=r['primaryDocument'][i]) for i, f in enumerate(r.get('form') or [])
         if f.split('/')[0] in FORMS and r['isInlineXBRL'][i] and r['accessionNumber'][i] not in have and 0 <= (today - dt.date.fromisoformat(r['filingDate'][i])).days <= BACK]
    return sorted(o, key=lambda x: (x['filed'], x['accn']))


def fill(j, cik, s, log=None, today=None, fetch=None):
    """묶음 자료에 통째로 없는 보고서를 원본(XBRL)에서 읽어 j에 더한다. 있던 값은 건드리지 않는다. → 채운 분기 끝날.
    왜 빠지나(2026-12-25 확인): 모회사와 자회사가 함께 낸 보고서를 SEC가 2026년 2분기 것부터 신고인 가운데 한 곳의 번호에만 붙이고, 그 한 곳이 자회사일 때가 많다. AEP 2분기는 자회사 번호 81027에 있다."""
    L = absent(j, s, today)
    if not L: return []
    import pool; p = pool.HUB + '/stock/tools'
    if p not in sys.path: sys.path.append(p)
    import fetch_fund as ff
    fetch = fetch or ff.get_archive; log = [] if log is None else log; done = []
    for r in L:
        x = fetch(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{r['accn'].replace('-', '')}/{r['doc'].rsplit('.', 1)[0]}_htm.xml"); time.sleep(.15)
        try: g = ff.instance_facts(x, cik, r['form'], r['filed'], r['accn'], ('USD', 'shares', 'USD/shares'), ('us-gaap', 'dei')) if x else {}
        except ff.ET.ParseError: x, g = None, {}
        if not x: log.append(f"{r['form']} {r['end']} 원본을 못 읽음")
        elif not any(t in g for t in CORE) and not r['form'].endswith('/A'): log.append(f"{r['form']} {r['end']} 원본에 이 회사의 재무제표가 없음")
        for t, U in g.items():
            n = 'dei' if t.startswith('Entity') else 'us-gaap'
            for u, rows in U.items(): A = j.setdefault('facts', {}).setdefault(n, {}).setdefault(t, {}).setdefault('units', {}).setdefault(u, []); A.extend(z for z in rows if not any(y.get('accn') == z['accn'] and y.get('start') == z.get('start') and y['end'] == z['end'] for y in A))
        if any(t in g for t in CORE): done.append(r['end'])   # 표지만 고친 정정 보고서는 세지 않는다
    return done


def facts(cik, s=None, log=None):
    """s(제출 목록)를 주면 묶음 자료에 빠진 보고서를 원본에서 채운다."""
    j = get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json')
    if not j: return {}, None
    if s: fill(j, cik, s, log)
    g = j.get('facts', {}); out = {}
    for t in TAGS:
        for u, rows in (g.get('us-gaap', {}).get(t) or {}).get('units', {}).items():
            if u not in ('USD', 'shares', 'USD/shares'): continue
            keep = [[r.get('start'), r['end'], r['val'], r['filed'], r['form']] for r in rows if r.get('form', '').split('/')[0] in ('10-K', '10-Q', '10-KT', '10-QT', '8-K')]
            if keep: out[t] = keep
    d = (g.get('dei', {}).get('EntityCommonStockSharesOutstanding') or {}).get('units', {}).get('shares', [])
    out['dei:shares'] = [[None, r['end'], r['val'], r['filed'], r['form']] for r in d]
    return out, j.get('entityName')


def tags(cik, since):
    """매출로 쓸 항목을 찾지 못한 회사가 요즘 어떤 이름으로 적는지. {항목: [시작, 끝, 값]}"""
    g = ((get(f'https://data.sec.gov/api/xbrl/companyfacts/CIK{int(cik):010d}.json') or {}).get('facts') or {}); o = {}
    for n, G in g.items():
        for t, v in G.items():
            if not any(w in t for w in ('Revenue', 'Sales', 'InterestIncome', 'InterestAndDividend', 'NoninterestIncome', 'NetIncomeLoss', 'ProfitLoss')): continue
            r = [x for u, L in v.get('units', {}).items() if u != 'shares' for x in L if x.get('start') and x['end'] >= since]
            if r: x = max(r, key=lambda x: (x['end'], x['start'])); o[f'{n}:{t}'] = [x['start'], x['end'], x['val'], x.get('form')]
    return o


def yahoo(sym):
    y = sym.replace('.', '-')
    j = get(f'https://query1.finance.yahoo.com/v8/finance/chart/{y}?period1=1167609600&period2={int(time.time())}&interval=1wk&events=split,div', gap=0.35)
    if not j: return None
    r = j['chart']['result'][0]; q = r['indicators']['quote'][0]['close']; a = (r['indicators'].get('adjclose') or [{}])[0].get('adjclose') or q
    ds = [dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat() for t in r['timestamp']]
    sp = [[dt.datetime.fromtimestamp(s['date'], dt.timezone.utc).date().isoformat(), s['numerator'] / s['denominator']] for s in (r.get('events', {}).get('splits') or {}).values()]
    return {'w': [[d, round(c, 4), round(b, 4)] for d, c, b in zip(ds, q, a) if c and b], 'splits': sorted(sp)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['facts', 'frames']); ap.add_argument('--out', required=True)
    ap.add_argument('--tickers'); ap.add_argument('--list'); ap.add_argument('--max-age-h', type=float, default=1e9)
    a = ap.parse_args(); errs, n = [], 0
    if a.cmd == 'frames':
        for y in range(2008, dt.date.today().year):
            for t in FRAMES_DUR + FRAMES_INST:
                per = f'CY{y}' + ('Q4I' if t in FRAMES_INST else ''); p = f'{a.out}/frames/{t}-{per}.json.gz'
                if os.path.exists(p): continue
                try:
                    j = get(f'https://data.sec.gov/api/xbrl/frames/us-gaap/{t}/USD/{per}.json')
                    save(p, [[r['cik'], r.get('start'), r['end'], r['val'], r['entityName']] for r in (j or {}).get('data', [])]); n += 1
                except Exception as e: errs.append(f'{t} {per}: {e}'[:160])
            print(y, n, len(errs), file=sys.stderr)
    else:
        m = {v['ticker'].upper(): v['cik_str'] for v in get('https://www.sec.gov/files/company_tickers.json').values()}
        ts = [x.strip().upper() for x in (a.tickers or '').split(',') if x.strip()]
        if a.list: ts += [r[0].strip().upper() for r in csv.reader(open(a.list, encoding='utf-8')) if r and r[0].strip().upper() not in ('', 'SYMBOL')]
        for i, t in enumerate(dict.fromkeys(ts)):
            p = f'{a.out}/facts/{t}.json.gz'
            if os.path.exists(p) and time.time() - os.path.getmtime(p) < a.max_age_h * 3600: continue
            cik = m.get(t.replace('.', '-'))
            if not cik: errs.append(f'{t}: CIK 없음'); continue
            try:
                s = get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json') or {}; log = []
                f, name = facts(cik, s, log); errs += [f'{t}: {x}' for x in log]
                for c in PRED.get(t, []):
                    for k, v in facts(c)[0].items(): f[k] = v + f.get(k, [])
                r = s.get('filings', {}).get('recent', {})
                e8 = [r['filingDate'][k] for k, fm in enumerate(r.get('form', [])) if fm == '8-K' and '2.02' in (r['items'][k] or '')]
                save(p, {'t': t, 'cik': cik, 'name': name, 'sic': s.get('sic'), 'sicDesc': s.get('sicDescription'), 'fye': s.get('fiscalYearEnd'),
                         'at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'facts': f, 'earn8k': sorted(e8), 'px': yahoo(t)}); n += 1
            except Exception as e: errs.append(f'{t}: {e}'[:160])
            if i % 25 == 0: print(i, t, n, len(errs), file=sys.stderr)
    os.makedirs(a.out, exist_ok=True)
    json.dump({'cmd': a.cmd, 'at': dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), 'saved': n, 'errors': errs}, open(f'{a.out}/_status_{a.cmd}.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({'saved': n, 'errors': len(errs), 'sample': errs[:8]}, ensure_ascii=False))


if __name__ == '__main__': main()
