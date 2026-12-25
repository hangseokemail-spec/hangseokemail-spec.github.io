#!/usr/bin/env python3
"""리츠의 주당 FFO와 기대 수익. 식과 정한 값, 합격 기준은 reit_rule.md에 먼저 적었다. 지금 나가는 답(engine.py)과는 이어져 있지 않다.
  reit.py collect <자료 폴더>            SEC와 야후에서 받아 <자료 폴더>/<티커>.json.gz로 둔다(이미 받은 것은 건너뜀)
  reit.py gate    <자료 폴더>            계산한 주당 FFO와 회사가 발표한 값 견주기
  reit.py try     <자료 폴더> [날짜]     지금 답 → reit_try.json
  reit.py back    <자료 폴더> <결과.json> 과거로 돌린 성적. 결과 파일이 있으면 돌지 않는다
자료 한 줄은 [시작, 끝, 값, 공시일, 서식]이고 시작이 빈 것은 그날의 잔액이다. 판정일(asof)보다 늦게 공시된 줄은 읽지 않는다."""
import bisect, datetime as dt, gzip, json, math, os, random, re, statistics as st, subprocess, sys, time
H = os.path.dirname(os.path.abspath(__file__)); D = dt.date.fromisoformat
T = 'AMT BXP CCI CPT DLR DOC EQIX ESS EXR HST INVH IRM KIM MAA O PLD PSA SBAC SPG UDR VICI VTR WELL WY FRT REG VMRK'.split()
KIND = dict(AMT='통신탑', CCI='통신탑', SBAC='통신탑', DLR='데이터센터', EQIX='데이터센터', WY='목재', VICI='카지노', IRM='문서 보관')
# 정한 값(reit_rule.md 3절과 같아야 한다. tests/test_reit.py가 견준다)
P = dict(gT=.025, w=.30, gLo=-.05, gHi=.10, pay=.80, payY=7, spread=.012, refiY=7, band=.02, rate=.01, gate=.05, merge=1.25, stale=200, cfo=1.15, buy=.09, avoid=.065)

NI = ('NetIncomeLossAvailableToCommonStockholdersBasic',)
PREF = ('PreferredStockDividendsIncomeStatementImpact', 'PreferredStockDividendsAndOtherAdjustments', 'DividendsPreferredStock')
DISC = ('IncomeLossFromDiscontinuedOperationsNetOfTaxAttributableToReportingEntity', 'IncomeLossFromDiscontinuedOperationsNetOfTax')
DA = ('DepreciationDepletionAndAmortization', 'DepreciationAndAmortization', 'DepreciationAmortizationAndAccretionNet', 'Depreciation')
IMP = ('ImpairmentOfRealEstate', 'ImpairmentOfLongLivedAssetsHeldForUse', 'AssetImpairmentCharges', 'co:AssetImpairmentAndDecommissionCosts', 'co:AssetImpairmentChargesIncludingDiscontinuedOperations')
SALE = ('GainLossOnSaleOfProperties', 'GainsLossesOnSalesOfInvestmentRealEstate', 'GainLossOnSaleOfPropertyPlantEquipment', 'GainLossOnDispositionOfAssets1', 'GainLossOnDispositionOfAssets', 'GainLossOnSaleOfPropertiesBeforeApplicableIncomeTaxes',
        'GainLossOnSaleOfPropertiesNetOfApplicableIncomeTaxes', 'GainLossOnSaleOfProperty', 'GainsLossesOnSalesOfAssets', 'GainLossOnSaleOfOtherAssets', 'GainLossOnSaleOfTimberProperty', 'GainLossOnSalesOfAssetsAndAssetImpairmentCharges',
        # 회사가 따로 만든 이름. 10-K와 10-Q 원본에만 있다
        'co:GainsLossesOnRealEstateTransactionsNetOfImpairmentOfRealEstate', 'co:GainsLossesOnRealEstateTransactionsAndEarnOutFromPriorAcquisitionAndSaleOfOtherAssets', 'co:GainsLossesOnRealEstateTransactionsandEarnOutFromPriorAcquisitionandSaleofOtherAssets',
        'co:GainsLossesOnRealEstateTransactionsandEarnOutFromPriorAcquisition', 'co:GainsLossesOnRealEstateTransactionsAndEarnOutFromPriorAcquisition', 'co:GainsLossesOnSalesOfRealEstateAndEarnoutFromPriorAcquisitions',
        'co:GainOnSaleTransferOfOperatingProperties', 'co:TotalNetGainLossOnSaleOfOperatingProperties', 'co:GainOnSaletransferOfOperatingProperties',
        'co:AcquisitionOfControllingInterestSaleOrDisposalOfAssetsAndInterestsInUnconsolidatedEntitiesGainOrLoss', 'co:AcquisitionOfControllingInterestSaleOrDisposalOfAssetsAndInterestsInUnconsolidatedEntitiesGainOrLossAndImpairmentNet',
        'co:AcquisitionOfControllingInterestSaleOrDisposalOfOrRecoveryOnAssetsAndInterestsInUnconsolidatedEntitiesGainOrLossAndImpairmentNet',
        'co:GainsOnOtherDispositionsOfInvestmentsInRealEstateNet', 'co:GainLossOnDispositionOfRealEstate', 'co:GainLossonDispositionofRealEstate', 'co:GainLossOnRealEstateDispositionsNotIncludedInDiscontinuedOperations',
        'co:GainLossOnDispositionOfRealEstateAndAssetAcquisitionsNet', 'co:GainOnSaleOfRealEstate', 'co:GainOnSaleOfRealEstateAndChangeInControlOfInterest', 'co:Gainlossonchangeincontrolofinterestsandsaleofrealestate',
        'co:GainOnDispositionOfRealEstateInvestmentsIncludingAmountsInDiscontinuesOperations', 'co:GainOnSaleOfPropertiesContinuingOperations')
CONTROL = ('EquityMethodInvestmentRealizedGainLossOnDisposal', 'BusinessCombinationStepAcquisitionEquityInterestInAcquireeRemeasurementGain', 'co:GainOnRemeasurementOfCoInvestment', 'co:GainOnAcquisitionOfUnconsolidatedJointVentureInterests',
           'co:GainOnConsolidationOfThirdPartyDevelopment', 'co:GainLossFromChangeOfControl', 'co:GainLossUponConsolidationOfJointVenture', 'co:GainLossOnConsolidation', 'co:GainonConsolidationofJointVentures',
           'co:GainLossFromChangeInControlOfInvestmentProperties', 'co:GainLossOnRemeasurementOfEquityMethodInvestment', 'co:GainLossOnPurchaseOfJointVenturePartnersInterest', 'co:GainLossFromRealEstateOperationsForeclosure')
INT = ('InterestExpense', 'InterestExpenseNonoperating', 'InterestExpenseOperating', 'InterestExpenseDebt', 'InterestExpenseBorrowings', 'InterestAndDebtExpense')
INTP = ('InterestPaidNet', 'InterestPaid')
CFO = ('NetCashProvidedByUsedInOperatingActivities', 'NetCashProvidedByUsedInOperatingActivitiesContinuingOperations')
SH = ('WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted', 'WeightedAverageNumberOfSharesOutstandingBasic')
DEBT1 = ('DebtInstrumentCarryingAmount', 'LongTermDebt', 'LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities', 'DebtAndCapitalLeaseObligations', 'DebtLongtermAndShorttermCombinedAmount')
CASH = ('CashAndCashEquivalentsAtCarryingValue', 'CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents')

days = lambda a, b: (D(b) - D(a)).days
clip = lambda x, a, b: max(a, min(b, x))
def sf(splits, d):
    r = 1.0
    for s, k in splits:
        if s > d: r *= k
    return r

class Co:
    """한 회사를 판정일에 본 모습. 모든 읽기가 get을 지나고, get은 공시일이 판정일 이하인 줄만 돌려준다."""
    def __init__(s, j, asof):
        s.j, s.asof, s.sp, s.used = j, asof, j['px']['splits'], {}
    def get(s, tag, a, b):
        v = [x for x in s.j['facts'].get(tag, []) if x[0] == a and x[1] == b and x[3] <= s.asof]
        if tag in SH: v = [x for x in v if x[2] >= 1e6]   # 단위를 빠뜨려 몇백 주로 적은 공시가 있다(HST, DLR)
        return max(v, key=lambda x: x[3]) if v else None
    def ends(s):
        """[(끝날, 회계연도 시작)] 순이익이 공시된 누적 기간들"""
        o = {}
        for t in NI + ('NetIncomeLoss', 'ProfitLoss'):
            for a, b, v, f, _ in s.j['facts'].get(t, []):
                if a and f <= s.asof and a[5:] in ('01-01', '01-02') and 80 <= days(a, b) <= 372: o.setdefault(b, a)
        return sorted(o.items())
    def one(s, tags, a, b, how='first'):
        L = [(t, x) for t in tags if (x := s.get(t, a, b)) and x[2] is not None]
        if not L: return None
        t, x = L[0] if how == 'first' else max(L, key=lambda z: (abs(z[1][2]), z[1][2]));   # 같은 값을 부호만 바꿔 두 이름으로 적은 곳(CPT)은 양수 쪽
        s.used[t] = max(s.used.get(t, ''), x[3]); return x[2]
    def gone(s, a, b):
        """중단 사업 손익. 처분 손익을 따로 적은 회사(CCI)가 있어 '순이익 - 계속 사업 이익'이 있으면 그것을 쓴다."""
        d = s.one(DISC, a, b); n, c = s.one(('ProfitLoss', 'NetIncomeLoss'), a, b), s.one(('IncomeLossFromContinuingOperations',), a, b)
        return n - c if d and None not in (n, c) else d
    def flow(s, a, b):
        """한 기간의 조각들. 없는 값은 None."""
        n = s.one(NI, a, b)
        if n is None:
            n = s.one(('NetIncomeLoss',), a, b); m = 0
            if n is None:
                n = s.one(('ProfitLoss',), a, b); m = s.one(('NetIncomeLossAttributableToNoncontrollingInterest', 'MinorityInterestInNetIncomeLossOfConsolidatedEntities'), a, b) or 0
            if n is not None: n -= m + (s.one(PREF, a, b) or 0)
        g = s.one(SALE, a, b, 'max'); c = [x for t in CONTROL if (x := s.one((t,), a, b)) is not None]; i = s.one(INT, a, b, 'max')
        q = s.one(SH, a, b); x = s.get(next((t for t in SH if s.get(t, a, b)), SH[0]), a, b)
        o = dict(ni=n, all=s.one(('ProfitLoss', 'NetIncomeLoss'), a, b), disc=s.gone(a, b), da=s.one(DA, a, b, 'max'), imp=s.one(IMP, a, b, 'max'), gain=g, ctrl=sum(c) if c else None, int=abs(i) if i is not None else s.one(INTP, a, b),
                 tax=s.one(('IncomeTaxExpenseBenefit',), a, b), cfo=s.one(CFO, a, b), sh=q * sf(s.sp, x[3]) if q else None)
        o['ffo'] = None if n is None or o['da'] is None else n - (o['disc'] or 0) + o['da'] + abs(o['imp'] or 0) - (g or 0) - (o['ctrl'] or 0)
        return o
    def ttm(s, end=None):
        """최근 네 분기 = 지난 회계연도 + 올해 누적 - 지난해 같은 누적. 회계연도 끝이면 그 해 값."""
        E = s.ends(); E = [x for x in E if end is None or x[0] <= end]
        if not E: return None
        b, a = E[-1]
        if days(a, b) >= 350: return dict(s.flow(a, b), end=b)
        y = int(b[:4]) - 1; pa = f'{y}{a[4:]}'; pb = f'{y}{b[4:]}'
        F, Y, Q = s.flow(pa, f'{y}-12-31'), s.flow(a, b), s.flow(pa, pb); o = {}
        for k in F:
            if k == 'sh': o[k] = F[k] + (Y[k] - Q[k]) * days(a, b) / 365 if None not in (F[k], Y[k], Q[k]) else None
            elif k in ('disc', 'imp', 'gain', 'ctrl', 'tax'): o[k] = None if all(z[k] is None for z in (F, Y, Q)) else (F[k] or 0) + (Y[k] or 0) - (Q[k] or 0)
            else: o[k] = F[k] + Y[k] - Q[k] if None not in (F[k], Y[k], Q[k]) else None
        return dict(o, end=b)
    def debt(s, e):
        g = lambda t: s.one((t,), None, e); z = lambda t: g(t) or 0
        S, U, N, line = z('SecuredDebt'), z('UnsecuredDebt'), z('SeniorNotes'), z('LineOfCredit') + z('CommercialPaper')
        v = [z(t) for t in DEBT1] + [S + (U + N if N >= 1.05 * U else U) + line, z('NotesPayable') + line + z('LoansPayable') + (S if s.j['t'] in ('O', 'VMRK') else 0)]
        return max(v) or None
    def fps(s, x): return x['ffo'] / x['sh'] if x and x['ffo'] is not None and x['sh'] else None

def price(j, d):
    i = bisect.bisect_right(j['px']['d'], d) - 1
    return i if i >= 0 else None

def dividend(j, asof):
    """지난 1년에 배당락이 지난 주당 배당. 한 번뿐인 특별 배당은 지난 여덟 번 중앙값의 1.5배까지만 센다."""
    v = [x for x in j['px']['div'] if x[0] <= asof]
    if not v: return 0.0
    m = st.median(x[1] for x in v[-8:]); return sum(min(x[1], 1.5 * m) for x in v if days(x[0], asof) < 365)

def path(f0, g1, pay0, hit, y=10, p=P):
    """주당 현금 10년과 끝 값의 재료. hit = 만기가 다 돌아온 뒤 주당 이자 증가분."""
    o, f = [], f0
    for t in range(1, y + 1):
        g = g1 if t <= 5 else g1 + (p['gT'] - g1) * (t - 5) / 5; f *= 1 + g
        k = min(1, t / p['payY']); x = max(0, f - hit * min(1, t / p['refiY'])); o.append((x, x * (pay0 + (p['pay'] - pay0) * k)))
    return o

def irr(px, f0, g1, pay0, hit=0.0, p=P):
    c = path(f0, g1, pay0, hit, p=p); end = c[-1][1] * (1 + p['gT']); lo, hi = p['gT'] + .001, .8
    for _ in range(60):
        r = (lo + hi) / 2; v = sum(x / (1 + r) ** (t + .5) for t, (_, x) in enumerate(c)) + end / (r - p['gT']) / (1 + r) ** 9.5
        lo, hi = (r, hi) if v > px else (lo, r)
    return (lo + hi) / 2

def look(j, asof, tnx, p=P):
    """그날의 답. 못 내면 {'no': 이유}."""
    c = Co(j, asof); x = c.ttm(); i = price(j, asof)
    if not x: return dict(no='공시된 연간 실적이 없습니다')
    if days(x['end'], asof) > p['stale']: return dict(no=f"가장 최근 실적이 {x['end']} 것이라 오래됐습니다")
    if i is None or days(j['px']['d'][i], asof) > 7 or days(j['px']['d'][0], asof) < 365: return dict(no='주가 이력이 1년이 안 됩니다')
    f0 = c.fps(x)
    if f0 is None: return dict(no='순이익이나 감가상각, 주식 수 가운데 빈 것이 있습니다')
    if f0 <= 0: return dict(no='주당 FFO가 0 이하입니다', ffo=f0)
    if x['gain'] is None and x['ctrl'] is None and (not x['cfo'] or x['ffo'] > p['cfo'] * x['cfo']): return dict(no='부동산 매각 이익 칸이 비었고, FFO가 영업현금보다 15% 넘게 많아 빠진 이익이 있을 수 있습니다', ffo=f0)
    y = int(x['end'][:4]); h = []
    for k in (5, 4, 3):
        z = c.ttm(f"{y - k}{x['end'][4:]}")
        if z and abs(days(z['end'], x['end']) - 365.25 * k) < 20 and (v := c.fps(z)) and v > 0: h = [k, v, z['ffo']]; break
    if not h: return dict(no='3년 전 주당 FFO가 없어 성장을 잴 수 없습니다', ffo=f0)
    yy = c.ttm(f"{y - 1}{x['end'][4:]}")
    if yy and yy['sh'] and x['sh'] / yy['sh'] > p['merge']: return dict(no='주식 수가 1년 사이 25% 넘게 늘어(큰 합병) 앞뒤 주당 값을 이을 수 없습니다', ffo=f0)
    B = c.debt(x['end'])
    if not B or not x['int']: return dict(no='빚이나 이자 비용이 비었습니다', ffo=f0)
    B0 = c.debt(yy['end']) if yy else None; i0 = x['int'] / ((B + B0) / 2 if B0 else B); k = bisect.bisect_right(tnx['d'], asof) - 1; i1 = tnx['c'][k] / 100 + p['spread']
    if not .01 < i0 < .12: return dict(no='이자 비용 ÷ 빚이 1~12%를 벗어나 빚 자료가 온전하지 않습니다', ffo=f0)
    px = j['px']['c'][i]; dps = dividend(j, asof); pay0 = clip(dps / f0, 0, 1); gh = (f0 / h[1]) ** (1 / h[0]) - 1; gt = (x['ffo'] / h[2]) ** (1 / h[0]) - 1 if h[2] > 0 else None
    g1 = p['w'] * clip(gh, p['gLo'], p['gHi']) + (1 - p['w']) * p['gT']; hit = lambda r: B / x['sh'] * (r - i0)
    er = irr(px, f0, g1, pay0, hit(i1), p); flat = irr(px, f0, g1, pay0, 0, p); cash = c.one(CASH, None, x['end'])
    eb = (x['all'] if x['all'] is not None else x['ni']) - (x['disc'] or 0) + x['int'] + (x['tax'] or 0) + x['da'] + abs(x['imp'] or 0) - (x['gain'] or 0) - (x['ctrl'] or 0)
    return dict(er=er, lo=irr(px, f0, g1 - p['band'], pay0, hit(i1 + p['rate']), p), hi=irr(px, f0, g1 + p['band'], pay0, hit(i1 - p['rate']), p), px=px, px_d=j['px']['d'][i], end=x['end'], ffo=f0, ffo_total=x['ffo'], sh=x['sh'], dps=dps,
                part=dict(div=dps / px, grow=flat - dps / px, int=er - flat), g=dict(years=h[0], per=gh, total=gt, dilute=None if gt is None else gh - gt, use=g1), debt=B, nd_ebitda=(B - (cash or 0)) / eb if eb > 0 else None, i0=i0, i1=i1,
                raw={k: x[k] for k in ('ni', 'disc', 'da', 'imp', 'gain', 'ctrl', 'cfo', 'int')}, blank=[n for n, k in (('부동산 매각 이익', 'gain'), ('손상차손', 'imp'), ('중단 사업 손익', 'disc')) if x[k] is None], filed=max(c.used.values()), used=dict(sorted(c.used.items())))

# ---------- 자료 ----------
def load(d, t):
    with gzip.open(f'{d}/{t}.json.gz', 'rt') as f: j = json.load(f)
    p = j['px']; p['d'], p['c'], p['a'] = [x[0] for x in p['w']], [x[1] for x in p['w']], [x[2] for x in p['w']]; return j
def treasury(d): w = json.load(open(d + '/tnx.json')); return dict(d=[x[0] for x in w], c=[x[1] for x in w])

UA = 'seoks-fund research bot'; X = '{http://www.xbrl.org/2003/instance}'; WANT = re.compile('(?i)gain|impair|deprec|amortiz'); _t = [0.0]
def curl(u, tries=3, ua=UA):
    for _ in range(tries):
        time.sleep(max(0, .4 - (time.time() - _t[0]))); _t[0] = time.time()
        r = subprocess.run(['curl', '-sf', '--compressed', '--max-time', '120', '-A', ua, u], capture_output=True)
        if not r.returncode: return r.stdout
        time.sleep(1)
def keep(p, u):
    if not os.path.exists(p):
        b = curl(u)
        if not b: return None
        open(f'{p}.{os.getpid()}', 'wb').write(b); os.replace(f'{p}.{os.getpid()}', p)
    return json.load(open(p))
def instance(b, every):
    """보고서 원본에서 갈래(부문, 자회사)가 붙지 않은 숫자만. [항목, 시작, 끝, 값]"""
    import xml.etree.ElementTree as ET
    R = ET.fromstring(b); C = {}; o = []
    for c in R.iter(X + 'context'):
        if c.find(f'{X}entity/{X}segment') is not None or c.find(X + 'scenario') is not None: continue
        g = lambda k: (c.findtext(f'{X}period/{X}{k}') or '').strip()[:10]; C[c.get('id')] = (g('startDate') or None, g('endDate') or g('instant'))
    for e in R:
        if not isinstance(e.tag, str) or e.get('contextRef') not in C: continue
        ns, _, n = e.tag[1:].partition('}')
        if not (every or WANT.search(n)): continue
        try: o.append([('' if 'us-gaap' in ns else 'co:') + n, *C[e.get('contextRef')], float((e.text or '').strip())])
        except ValueError: pass
    return o
def filings(raw, cik):
    j = keep(f'{raw}/sub-{cik}.json', f'https://data.sec.gov/submissions/CIK{cik:010d}.json'); L = [j['filings']['recent']] + [keep(f"{raw}/{f['name']}", 'https://data.sec.gov/submissions/' + f['name']) for f in j['filings']['files'] if f['filingTo'] >= '2010']
    return sorted((r['filingDate'][i], r['form'][i], r['reportDate'][i], r['accessionNumber'][i], r['primaryDocument'][i]) for r in L if r for i in range(len(r['form'])) if r['form'][i] in ('10-K', '10-Q') and r['reportDate'][i] >= '2010')
def original(cik, acc, doc, every=False):
    u = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/"; b = curl(u + doc.rsplit('.', 1)[0] + '_htm.xml', 1)
    if not b:
        n = [x['name'] for x in json.loads(curl(u + 'index.json') or b'{"directory":{"item":[]}}')['directory']['item']]; n = [x for x in n if x.endswith('.xml') and not re.search(r'_(cal|def|lab|pre|ref)\.xml$|FilingSummary|^R\d|defnref', x)]; b = n and curl(u + n[0])
    return instance(b, every) if b else []
def yahoo(sym):
    j = json.loads(curl(f'https://query1.finance.yahoo.com/v8/finance/chart/{sym.replace("^", "%5E")}?period1=1167609600&period2={int(time.time())}&interval=1d&events=split,div', ua='Mozilla/5.0'))['chart']['result'][0]
    q = j['indicators']['quote'][0]['close']; a = (j['indicators'].get('adjclose') or [{}])[0].get('adjclose') or q; day = lambda s: dt.datetime.fromtimestamp(s, dt.timezone.utc).date().isoformat(); ev = j.get('events', {})
    return dict(w=[[day(s), round(c, 4), round(b, 4)] for s, c, b in zip(j['timestamp'], q, a) if c and b], splits=sorted([day(s['date']), s['numerator'] / s['denominator']] for s in (ev.get('splits') or {}).values()), div=sorted([day(s['date']), s['amount']] for s in (ev.get('dividends') or {}).values()))
def collect(d):
    raw = d + '/raw'; os.makedirs(raw, exist_ok=True); bulk = os.environ.get('SEC_CACHE') or raw; ids = {v['ticker']: v['cik_str'] for v in keep(raw + '/tickers.json', 'https://www.sec.gov/files/company_tickers.json').values()}
    if not os.path.exists(d + '/tnx.json'): json.dump([x[:2] for x in yahoo('^TNX')['w']], open(d + '/tnx.json', 'w'))
    for t in T:
        if os.path.exists(f'{d}/{t}.json.gz'): continue
        c = ids[t]; g = keep(f'{bulk}/CIK{c:010d}.json', f'https://data.sec.gov/api/xbrl/companyfacts/CIK{c:010d}.json')['facts']['us-gaap']; F = {}
        for k, v in g.items():
            r = [[x.get('start'), x['end'], x['val'], x['filed'], x['form']] for u, L in v['units'].items() if u in ('USD', 'shares', 'USD/shares') for x in L if x['form'] in ('10-K', '10-Q', '10-K/A', '10-Q/A')]
            if r: F[k] = r
        L = filings(raw, c); p = f'{raw}/orig-{t}.json'; O = json.load(open(p)) if os.path.exists(p) else {}
        for f, form, end, acc, doc in L:   # 회사가 따로 만든 항목은 해마다의 10-K 원본에서, 묶음 자료가 늦는 가장 최근 분기는 10-Q 원본에서 읽는다
            last = (f, form, end, acc, doc) == L[-1]
            if acc in O or not (form == '10-K' or last): continue
            O[acc] = dict(filed=f, form=form, end=end, f=original(c, acc, doc, last)); json.dump(O, open(p, 'w'))
        for a, x in O.items():
            have = {(k, s, e) for k in F for s, e, v, fd, _ in F[k] if fd == x['filed']} if x['form'] == '10-Q' else ()
            for k, s, e, v in x['f']:
                if k.startswith('co:') or (x['form'] == '10-Q' and (k, s, e) not in have): F.setdefault(k, []).append([s, e, v, x['filed'], x['form']])
        with gzip.open(f'{d}/{t}.json.gz', 'wt') as f: json.dump(dict(t=t, cik=c, at=dt.date.today().isoformat(), facts=F, px=yahoo(t)), f, separators=(',', ':'))
        print(t, len(F), '항목', flush=True)

# ---------- 발표한 값과 견주기 ----------
def gate(d, asof='2026-12-24'):
    """{티커: {ok, ours, pub, gap}}. 2025년과 2024년 가운데 하나라도 5% 넘게 다르면 그 회사는 답을 내지 않는다."""
    B = json.load(open(H + '/reit_pub.json'))['t']; o = {}
    for t in T:
        c = Co(load(d, t), asof); b = B.get(t)
        if not b: o[t] = dict(ok=False, why='회사가 FFO를 발표하지 않아 비교할 수 없습니다'); continue
        r = dict(ours=[], pub=[b['ffo25'], b['ffo24']], gap=[])
        for y, v in ((2025, b['ffo25']), (2024, b['ffo24'])):
            F = c.flow(f'{y}-01-01', f'{y}-12-31'); f = c.fps(F)
            if b.get('q4'):
                N = c.flow(f'{y}-01-01', f'{y}-09-30'); f = (F['ffo'] - N['ffo']) / (4 * F['sh'] - 3 * N['sh']) if None not in (F['ffo'], N['ffo'], F['sh'], N['sh']) else None
            r['ours'].append(f and round(f, 3)); r['gap'].append(f / v - 1 if f else None)
        g = r['gap']; r['ok'] = None not in g and max(map(abs, g)) <= P['gate']
        if not r['ok']: r['why'] = '주당 FFO를 만들 자료가 비어 발표한 값과 비교할 수 없습니다' if None in g else '계산한 주당 FFO가 회사가 발표한 값과 ' + ', '.join(f'{y}년 {abs(x):.1%}' for y, x in zip((2025, 2024), g) if abs(x) > P['gate']) + ' 다릅니다'
        o[t] = r
    return o

def grown(c):
    """가장 최근 3개월의 희석 주식 수 ÷ 1년 전 같은 3개월."""
    q = {b: a for a, b, v, f, _ in c.j['facts'].get(SH[0], []) if a and f <= c.asof and 80 <= days(a, b) <= 100}
    if not q: return None
    e = max(q); b = f'{int(e[:4]) - 1}{e[4:]}'; x, y = c.get(SH[0], q[e], e), b in q and c.get(SH[0], q[b], b); return x[2] / y[2] if x and y else None

R4 = lambda x: round(x, 4) if isinstance(x, float) and abs(x) < 1000 else round(x) if isinstance(x, float) else [R4(y) for y in x] if isinstance(x, list) else {k: R4(y) for k, y in x.items()} if isinstance(x, dict) else x
def now(d, asof):
    G = gate(d, asof); X = treasury(d); B = json.load(open(H + '/reit_pub.json'))['t']; o = {}
    for t in T:
        a = look(load(d, t), asof, X); g = G[t]; r = dict(kind=KIND.get(t, '건물 임대'), check={k: v for k, v in g.items() if k != 'why'}); no = g.get('why') or a.get('no')
        keep = B.get(t, {}).get('keep')
        if keep and a.get('sh'): a['affo'] = a['ffo'] - keep * 1e6 / a['sh']; a['keep'] = dict(musd=keep, acc=B[t]['keep_acc'], note='회사가 발표한 2025년 유지 투자')
        m = grown(Co(load(d, t), asof))   # 성적을 본 뒤에 더한 보류(2026-12-25). 답을 막기만 하고 성적 계산에는 쓰지 않는다. reit_rule.md 끝
        if not no and m and m > P['merge']: no = f'최근 분기 주식 수가 1년 전보다 {m - 1:.0%} 많습니다. 늘기 전 실적이 최근 네 분기에 섞여 주당 FFO와 빚이 맞지 않습니다'
        if no: r |= dict(er=None, lo=None, hi=None, why=no, ref={k: v for k, v in a.items() if k not in ('er', 'lo', 'hi', 'part')})
        else: r |= a
        o[t] = r
    return R4(o)

# ---------- 과거로 돌리기 ----------
DATES = [f'{y}-04-01' for y in range(2012, 2026)]
def after(p, s, y):
    """판정 다음 거래일에 사서 y년 뒤에 본 배당 포함 수익."""
    k = bisect.bisect_right(p['d'], s); e = f'{int(s[:4]) + y}{s[4:]}'
    if k >= len(p['d']) or e > p['d'][-1]: return None
    return p['a'][bisect.bisect_right(p['d'], e) - 1] / p['a'][k] - 1
def cut(j, asof):
    """판정일 뒤에 공시된 줄과 판정일 뒤의 주가를 아예 지운 자료. 이것으로 돌린 답이 그대로여야 앞날을 보지 않은 것이다."""
    n = bisect.bisect_right(j['px']['d'], asof); p = j['px']
    return dict(j, facts={k: [x for x in v if x[3] <= asof] for k, v in j['facts'].items()}, px=dict(p, d=p['d'][:n], c=p['c'][:n], a=p['a'][:n], div=[x for x in p['div'] if x[0] <= asof]))
def judge(d):
    X = treasury(d); V, N, same = [], {}, 0
    for t in T:
        j = load(d, t); last = Co(j, '9999')
        for s in DATES:
            a = look(j, s, X); z = look(cut(j, s), s, dict(d=X['d'][:(n := bisect.bisect_right(X['d'], s))], c=X['c'][:n]))
            assert a == z, (t, s, '앞날이 샜다'); same += 1
            if 'er' not in a: N.setdefault(a['no'].split('(')[0][:40], []).append(f'{t} {s[:4]}'); continue
            v = dict(t=t, s=s, er=a['er'], lo=a['lo'], hi=a['hi'], end=a['end'], filed=a['filed'], r1=after(j['px'], s, 1), r3=after(j['px'], s, 3))
            y = int(a['end'][:4]) + 3; b = last.fps(last.ttm(f'{y}-12-31')) if y <= 2025 and (E := last.ttm(f'{y}-12-31')) and E['end'] == f'{y}-12-31' else None
            if b and b > 0:
                hit = a['debt'] / a['sh'] * (a['i1'] - a['i0']) * 3 / P['refiY']; f = max(.01, a['ffo'] * (1 + a['g']['use']) ** 3 - hit); g = lambda q: (q / a['ffo']) ** (1 / 3) - 1
                v |= dict(act=g(b), mine=g(f), naive=a['g']['per'], flat=P['gT'])
            V.append(v)
    return V, N, same
def rho(x, y):
    k = lambda v: [sum(b < a for b in v) + (sum(b == a for b in v) - 1) / 2 for a in v]; x, y = k(x), k(y); a, b = st.mean(x), st.mean(y); q = math.sqrt(sum((i - a) ** 2 for i in x) * sum((i - b) ** 2 for i in y)); return sum((i - a) * (j - b) for i, j in zip(x, y)) / q if q else 0
def score(V):
    Z = [v for v in V if v['r3'] is not None]; S = sorted({v['s'] for v in Z}); S = [s for s in S if sum(v['s'] == s for v in Z) >= 5]; Z = [v for v in Z if v['s'] in S]
    med = {s: st.median(v['r3'] for v in Z if v['s'] == s) for s in S}; ts = sorted({v['t'] for v in Z}); by = {t: [v for v in Z if v['t'] == t] for t in ts}; rnd = random.Random(20261225); W = [[rnd.choice(ts) for _ in ts] for _ in range(2000)]
    m = lambda L, f: sum(map(f, L)) / len(L) if L else None; iv = lambda b: (lambda q: [q[int(len(q) * .05)], q[int(len(q) * .95)]] if len(q) >= 1000 else None)(sorted(x for x in b if x is not None))
    def boot(f): return iv(f([v for t in w for v in by[t]]) for w in W)
    lose = lambda v: v['r3'] < 0; big = lambda v: v['r3'] < -.3; win = lambda v: v['r3'] > med[v['s']]
    def rate(sel, f): return lambda L: m([v for v in L if sel(v)], f)
    def diff(sel, f): return lambda L: (lambda a, b: None if a is None or b is None else a - b)(m([v for v in L if sel(v)], f), m([v for v in L if not sel(v)], f))
    def order(L):
        q = [rho([v['er'] for v in x], [v['r3'] for v in x]) for s in S if len(x := [v for v in L if v['s'] == s]) >= 5]; return st.mean(q) if q else None
    B = dict(cheap=lambda v: v['er'] >= P['buy'], mid=lambda v: P['avoid'] <= v['er'] < P['buy'], dear=lambda v: v['er'] < P['avoid']); o = dict(n=len(Z), cos=len(ts), dates=[S[0], S[-1], len(S)] if S else None, bands={})
    for k, sel in B.items():
        L = [v for v in Z if sel(v)]; o['bands'][k] = dict(n=len(L), cos=len({v['t'] for v in L}), dates=len({v['s'] for v in L}), r3=st.median(v['r3'] for v in L) if L else None, win=m(L, win), win_iv=boot(rate(sel, win)), lose=m(L, lose), big=m(L, big))
    enough = lambda k: o['bands'][k]['n'] >= 30 and o['bands'][k]['cos'] >= 8
    a = o['bands']['cheap']; o['A'] = dict(enough=enough('cheap'), rate=a['win'], iv=a['win_iv']); o['A']['ok'] = bool(o['A']['enough'] and a['win_iv'] and a['win_iv'][0] > .5)
    dr = B['dear']; rest = sum(not dr(v) for v in Z); o['B'] = dict(enough=enough('dear') and rest >= 30 and len({v['t'] for v in Z if not dr(v)}) >= 8, dear=m([v for v in Z if dr(v)], lose), rest=m([v for v in Z if not dr(v)], lose), diff=diff(dr, lose)(Z), iv=boot(diff(dr, lose)), big=diff(dr, big)(Z)); o['B']['ok'] = bool(o['B']['enough'] and o['B']['iv'] and o['B']['iv'][0] > 0)
    F = [v for v in V if v.get('act') is not None]; e = lambda k: st.median(abs(v[k] - v['act']) for v in F); bf = {t: [v for v in F if v['t'] == t] for t in {v['t'] for v in F}}; ks = sorted(bf); gap = []
    for _ in range(2000):
        L = [v for _ in ks for v in bf[rnd.choice(ks)]]; gap.append(st.median(abs(v['naive'] - v['act']) for v in L) - st.median(abs(v['mine'] - v['act']) for v in L))
    o['C'] = dict(n=len(F), cos=len(ks), mine=e('mine'), naive=e('naive'), flat=e('flat'), bias=st.median(v['mine'] - v['act'] for v in F), better_iv=iv(gap)); o['C']['ok'] = o['C']['mine'] < min(o['C']['naive'], o['C']['flat'])
    o['D'] = dict(rho=order(Z), iv=boot(order)); o['D']['ok'] = bool(o['D']['iv'] and o['D']['iv'][0] > 0); return o
def gone(d):
    """2012년 말 부동산 순장부가 30억 달러 이상이던 신고 회사 가운데 2026년에는 재무제표를 내지 않는 곳. 사라진 회사가 얼마나 빠졌는지 세는 데만 쓴다."""
    f = lambda t, p: (keep(f'{d}/raw/frame-{t}-{p}.json', f'https://data.sec.gov/api/xbrl/frames/us-gaap/{t}/USD/{p}.json') or {}).get('data', []); a = {x['cik']: x for x in f('RealEstateInvestmentPropertyNet', 'CY2012Q4I') if x['val'] >= 3e9}
    live = {x['cik'] for p in ('CY2025Q4I', 'CY2026Q1I', 'CY2026Q2I') for x in f('Assets', p)}; us = {load(d, t)['cik'] for t in T}
    return dict(all=len(a), us=len(set(a) & us), gone=sorted(x['entityName'] for c, x in a.items() if c not in live), alive_not_ours=sorted(x['entityName'] for c, x in a.items() if c in live and c not in us))

def main():
    k, d, *r = sys.argv[1:] or ['', '']
    if k == 'collect': collect(d)
    elif k == 'gate':
        for t, g in gate(d).items(): print(t, '맞음' if g['ok'] else '안 냄', g.get('ours'), g.get('pub'), [x and f'{x:+.1%}' for x in g.get('gap', [])], g.get('why', ''))
    elif k == 'try':
        s = r[0] if r else dt.date.today().isoformat(); o = now(d, s); json.dump(dict(_='시험 중인 계산이다. 화면이나 다른 앱이 읽지 않는다. 식은 reit_rule.md, 성적은 reit_back.json', asof=s, rule=P, t=o), open(H + '/reit_try.json', 'w'), ensure_ascii=False, indent=1)
        for t, x in o.items(): print(t, x.get('er'), x.get('lo'), x.get('hi'), x.get('why', ''))
    elif k == 'back':
        if os.path.exists(r[0]): raise SystemExit('결과 파일이 이미 있습니다. 성적은 한 번만 봅니다')
        G = [t for t, g in gate(d).items() if g['ok']]; V, N, same = judge(d); g3 = ('2012-04-01', '2015-04-01', '2018-04-01', '2021-04-01'); m = [v for v in V if v['t'] in G]
        o = dict(asof=dt.date.today().isoformat(), rule=P, main_cos=G, leak_checked=same, main=score(m), all=score(V), apart=score([v for v in m if v['s'] in g3]), no=N, gone=gone(d), rows=V); json.dump(R4(o), open(r[0], 'w'), ensure_ascii=False, indent=1); print(json.dumps(R4({k: v for k, v in o.items() if k not in ('rows', 'no')}), ensure_ascii=False, indent=1))
    else: print(__doc__)
if __name__ == '__main__': main()
