#!/usr/bin/env python3
"""보험사 기대 수익 계산 (ins-1). 규칙과 합격 기준은 insure_rule.md, 결과는 insure_try.json.
지금 나가는 답과 이어져 있지 않다. engine.py와 model.py는 부르기만 하고 바꾸지 않는다.

  insure.py now      지금 가격의 답 → insure_try.json
  insure.py replay   과거로 돌려 보는 시험(규칙을 잠근 뒤 한 번) → insure_replay.json
  insure.py show PGR [2020-02-20]   쓴 숫자까지 보기
원자료는 SEC companyfacts 원본과 야후 일별 시세. 둘 자리: 환경변수 SEC_FACTS, INSURE_PX(없으면 ~/.cache/fund). 없는 파일만 새로 받는다."""
import bisect, collections, datetime as dt, functools, json, math, os, random, statistics as st, sys, time
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import collect, model
from model import clip
from panel import quarters, sf, _days

VERSION = 'ins-1'
PC, LIFE, MORE = 'ACGL AIG ALL CB CINF EG HIG L PGR TRV WRB AIZ'.split(), 'AFL GL MET PFG PRU'.split(), 'UNM LNC GNW BHF'.split()   # MORE: S&P 500에서 빠졌지만 거래되는 생명보험사. 시험에만 쓴다
CIK = dict(ACGL=947484, AIG=5272, ALL=899051, CB=896159, CINF=20286, EG=1095073, HIG=874766, L=60086, PGR=80661, TRV=86312, WRB=11544, AIZ=1267238,
           AFL=4977, GL=320335, MET=1099219, PFG=1126328, PRU=1137774, UNM=5513, LNC=59558, GNW=1276520, BHF=1685040)
CACHE = os.path.expanduser('~/.cache/fund')
FACTS, PXD = os.environ.get('SEC_FACTS') or CACHE + '/sec', os.environ.get('INSURE_PX') or CACHE + '/px'
LDTI = '2023-04-01'   # 이 날부터 나온 공시는 새 기준(1분기 보고서가 처음)
BUY, AVOID, RF = .09, .065, .05
EQ = ('StockholdersEquity', 'StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest')
AOCI, OCI = 'AccumulatedOtherComprehensiveIncomeLossNetOfTax', ('OtherComprehensiveIncomeLossNetOfTaxPortionAttributableToParent', 'OtherComprehensiveIncomeLossNetOfTax')
PREF = ('PreferredStockLiquidationPreferenceValue', 'PreferredStockValueOutstanding', 'PreferredStockValue')
COM = 'NetIncomeLossAvailableToCommonStockholdersBasic'
GAIN = ('GainLossOnInvestments', 'RealizedInvestmentGainsLosses', 'MarketableSecuritiesGainLossExcludingOtherThanTemporaryImpairments', 'RealizedGainLossOnMarketableSecuritiesCostMethodInvestmentsAndOtherInvestments',
        'GainLossOnInvestmentsExcludingOtherThanTemporaryImpairments', 'GainLossOnSaleOfSecuritiesNet')
MRB, DERIV = 'MarketRiskBenefitChangeInFairValueGainLoss', 'GainLossOnDerivativeInstrumentsNetPretax'
LOSS = ('PolicyholderBenefitsAndClaimsIncurredNet', 'IncurredClaimsPropertyCasualtyAndLiability', 'LiabilityForUnpaidClaimsAndClaimsAdjustmentExpenseIncurredClaims1')
PREM = ('PremiumsEarnedNet', 'PremiumsEarnedNetPropertyAndCasualty')
DIL, BAS = ('WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted'), ('WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted')
TAGS = {*EQ, AOCI, *OCI, *PREF, COM, *GAIN, MRB, DERIV, *LOSS, *PREM, *DIL, *BAS, 'NetIncomeLoss', 'ProfitLoss', 'Revenues', 'BenefitsLossesAndExpenses'}
FORMS = ('10-K', '10-Q', '10-KT', '10-QT', '8-K')


def _file(p, url):
    if not os.path.exists(p):
        j = collect.get(url, gap=.4); os.makedirs(os.path.dirname(p), exist_ok=True); q = f'{p}.{os.getpid()}'
        with open(q, 'w') as f: json.dump(j, f)
        os.replace(q, p)
    return json.load(open(p))

def slim(j):
    """companyfacts 원본 → {항목: [[시작, 끝, 값, 공시일, 양식, 공시번호]]}"""
    o = {}
    for t, x in j['facts'].get('us-gaap', {}).items():
        if t in TAGS: o[t] = [[r.get('start'), r['end'], r['val'], r['filed'], r['form'], r['accn']] for u, L in x['units'].items() if u in ('USD', 'shares') for r in L if r['form'].split('/')[0] in FORMS]
    o['cover'] = [[None, r['end'], r['val'], r['filed'], r['form'], r['accn']] for r in j['facts'].get('dei', {}).get('EntityCommonStockSharesOutstanding', {}).get('units', {}).get('shares', [])]
    return o

@functools.lru_cache(None)
def facts(t): return slim(_file(f'{FACTS}/CIK{CIK[t]:010d}.json', f'https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK[t]:010d}.json'))

@functools.lru_cache(None)
def px(t):
    """일별 종가(분할 반영)와 배당을 다시 넣은 총수익 지수"""
    j = _file(f'{PXD}/{t}.json', f'https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1167609600&period2={int(time.time())}&interval=1d&events=split,div')['chart']['result'][0]
    day = lambda s: dt.datetime.fromtimestamp(s, dt.timezone.utc).date().isoformat(); ev = j.get('events') or {}; dv = collections.Counter()
    for x in (ev.get('dividends') or {}).values(): dv[day(x['date'])] += x['amount']
    P = [(day(s), c) for s, c in zip(j['timestamp'], j['indicators']['quote'][0]['close']) if c]; tr = [1.0]
    for a, b in zip(P, P[1:]): tr.append(tr[-1] * (b[1] + dv[b[0]]) / a[1])
    return dict(d=[p[0] for p in P], c=[p[1] for p in P], tr=tr, splits=sorted((day(x['date']), x['numerator'] / x['denominator']) for x in (ev.get('splits') or {}).values()))


def cut(F, asof, since=''):
    """공시일(filed)이 asof와 같거나 앞선 값만. 분기 끝난 날(end)로 자르면 아직 나오지 않은 숫자가 샌다. since를 주면 그날부터 나온 공시만."""
    return {t: [r for r in L if since <= r[3] <= asof] for t, L in F.items()}

def flows(F, tag, yr=True):
    """기간 값 {끝날: (값, 공시일)}. yr=True면 연차보고서의 1년 값, 아니면 3개월 값."""
    if not yr: return quarters([r[:5] for r in F.get(tag, [])], '9999')
    o = {}
    for r in F.get(tag, []):
        if r[0] and r[4].startswith('10-K') and 350 <= _days(r[0], r[1]) <= 380 and (r[1] not in o or r[3] >= o[r[1]][1]): o[r[1]] = (r[2], r[3])
    return o

def first(F, tags, yr=True):
    o = {}
    for t in tags:
        for e, v in flows(F, t, yr).items(): o.setdefault(e, v)
    return o

def income(F, yr=True):
    o = first(F, ('NetIncomeLoss', 'ProfitLoss', COM), yr)
    for e, c in flows(F, COM, yr).items():
        n = o[e]
        if 0 < n[0] - c[0] <= .1 * abs(n[0]): o[e] = (c[0], max(c[1], n[1]))
    return o

def gains(t, F, yr=True):
    g, m, d = first(F, GAIN, yr), flows(F, MRB, yr), flows(F, DERIV, yr) if t in ('MET', 'BHF') else {}
    return {e: (v[0] + sum(x[e][0] for x in (m, d) if e in x), max([v[1]] + [x[e][1] for x in (m, d) if e in x])) for e, v in g.items() if t not in ('MET', 'BHF') or e in d}

def equity(F):
    """보통주 자기자본에서 AOCI를 뺀 값 {끝날: (값, 공시일, 자기자본, AOCI, 우선주)}. 자기자본과 AOCI는 같은 공시의 것만 짝짓는다."""
    A = {(r[1], r[5]): r[2] for r in F.get(AOCI, [])}; o = {}; raw = {}
    def pref(e):   # 항목마다 그날의 값, 없으면 한 해 안의 가장 최근 값. MET는 청산 우선액을 연차보고서에만 적는다
        v = [max(((r[1], r[3], r[2]) for r in F.get(k, []) if 0 <= _days(r[1], e) <= 370), default=None) for k in PREF]; return max((x[2] for x in v if x), default=None)
    for tag in EQ:
        S = {}
        for r in F.get(tag, []):
            if (r[1], r[5]) in A and (r[1] not in S or r[3] >= S[r[1]][1]): S[r[1]] = (r[2], r[3], A[r[1], r[5]])
            if tag == EQ[0] or r[1] not in raw: raw[r[1]] = max(raw.get(r[1], ('',)), (r[3], r[2]))
        for e, (v, f, a) in S.items(): o.setdefault(e, (v - a - (pref(e) or 0), f, v, a, pref(e)))
    if o:   # AOCI 합계 표시를 그만둔 회사: 마지막 합계에 그 뒤 분기의 기타포괄손익을 더한다
        e = max(o); a, f = o[e][3], o[e][1]; Q = first(F, OCI, False)
        while True:
            n = next((k for k in sorted(Q) if 80 <= _days(e, k) <= 100), None)
            if n is None: break
            a += Q[n][0]; f = max(f, Q[n][1]); e = n
            if n in raw and n not in o: o[n] = (raw[n][1] - a - (pref(n) or 0), max(f, raw[n][0]), raw[n][1], a, pref(n), 1)
    return o

def years(t, F):
    """회계연도마다 이익, 투자손익, 자기자본, 세 가지 이익률. 모두 12월 결산이다."""
    N, G, E = income(F), gains(t, F), equity(F); o = []
    for e in sorted(N):
        if e[5:] != '12-31' or e not in E: continue
        b = E.get(f'{int(e[:4]) - 1}-12-31'); q = (E[e][0] + b[0]) / 2 if b and b[0] > 0 else E[e][0]
        if q <= 0: continue
        g = G.get(e); tax = .35 if e < '2018' else .21; x = (g[0] if g else 0) * (1 - tax)
        o.append(dict(e=e, ni=N[e][0], gain=g and g[0], eq=E[e][0], total=N[e][0] / q, ex=(N[e][0] - x) / q, half=(N[e][0] - .5 * x) / q, filed=max([N[e][1], E[e][1]] + ([b[1]] if b and b[0] > 0 else []) + ([g[1]] if g else []))))
    return o

def broken(t, F, asof):
    """2023년 회계 기준 변경으로 숫자가 이어지지 않으면 이유, 이어지면 None. '?'는 아직 알 수 없음."""
    if asof < LDTI: return None
    old, new = cut(F, '2023-03-31'), cut(F, asof, LDTI); a, b, n, m = equity(old), equity(new), income(old), income(new); Y = ('2021-12-31', '2022-12-31')
    x = lambda q: q[2] - q[3]   # 우선주는 회계 기준과 상관없고 옛 날짜의 값이 빠질 때가 있어 빼기 전 값으로 견준다
    d = [x(b[y]) / x(a[y]) - 1 for y in Y if y in a and y in b]; z = [y for y in Y if y in n and y in m]
    if t in LIFE + MORE and Y[1] not in m and Y[1] in n: return '?'
    q = next((x(a[y]) for y in reversed(Y) if y in a), None); k = st.mean(m[y][0] - n[y][0] for y in z) / q if z and q else 0
    w = []
    if any(abs(v) > .05 for v in d): w.append(f'자기자본 {max(d, key=abs) * 100:+.1f}%')
    if abs(k) > .01: w.append(f'2021~2022년 순이익이 해마다 자기자본의 {k * 100:+.1f}%')
    return ', '.join(w) or None

def avg(Y, k):
    v = [y[k] for y in Y][-10:]; m = st.median(v); v = [min(x, 1.5 * m) for x in v] if m > 0 else v
    return .5 * st.mean(v[-5:]) + .5 * st.mean(v), v

def profit(t, F, asof):
    """쓰는 자기자본이익률과 앞뒤 값. 만들 수 없으면 (None, 이유)."""
    b = broken(t, F, asof)
    if b == '?': return None, '2023년에 바뀐 보험 회계 기준으로 다시 쓴 연간 숫자가 아직 나오지 않아 앞뒤가 이어지는지 알 수 없습니다'
    Y = [y for y in years(t, cut(F, asof, LDTI))] if b else years(t, F)
    if b: Y = [y for y in Y if y['e'] >= '2021']
    if len(Y) >= 1 and any(_days(p['e'], q['e']) > 370 for p, q in zip(Y[-5:], Y[-4:])): return None, '연간 숫자가 중간에 비어 있습니다'
    if len(Y) < 5: return None, (f'2023년에 바뀐 보험 회계 기준 앞뒤로 숫자가 이어지지 않고({b}), 새 기준으로 쓸 수 있는 해가 {len(Y)}년뿐입니다' if b else f'쓸 수 있는 연간 숫자가 {len(Y)}년뿐입니다')
    Y = Y[-10:]; r, v = avg(Y, 'half'); ex, tot = avg(Y, 'ex')[0], avg(Y, 'total')[0]; s = clip(st.stdev(v) / math.sqrt(len(v)), .01, .03)
    return dict(roe=r, ex=ex, total=tot, lo=min(r, ex, tot) - s, hi=max(r, ex, tot) + s, s=s, years=Y, broken=b, nogain=sum(y['gain'] is None for y in Y), capped=sum(a > b + 1e-9 for a, b in zip((y['half'] for y in Y), v))), None

def growth3(t, F, since=''):
    R, G = flows(F, 'Revenues'), gains(t, F); E = [e for e in sorted(R) if e[5:] == '12-31']
    if not E: return None, None
    e = E[-1]; p = f'{int(e[:4]) - 3}-12-31'
    if p not in R: return None, R[e][1]
    both = e in G and p in G; x = lambda k: R[k][0] - (G[k][0] if both else 0)
    return ((x(e) / x(p)) ** (1 / 3) - 1 if x(p) > 0 and x(e) > 0 else None), max(R[e][1], R[p][1])

def cycle(t, F, Y):
    """손해율이 자기 평균보다 낮은가. 손해보험과 AIZ만. 답을 바꾸지 않는다."""
    def ratio(num, den, sub, yr):
        a, b = first(F, num, yr), first(F, den, yr); g = gains(t, F, yr) if sub else {}
        return {e: (a[e][0], b[e][0] - (g[e][0] if e in g else 0)) for e in a if e in b and (not sub or e in g)}
    for name, num, den, sub in (('손해율', LOSS, PREM, 0), ('전체 비용 ÷ 투자손익을 뺀 매출', ('BenefitsLossesAndExpenses',), ('Revenues',), 1)):
        q, y = ratio(num, den, sub, False), ratio(num, den, sub, True); E = sorted(q)[-4:]; W = [y[x['e']] for x in Y if x['e'] in y]
        if len(E) < 4 or _days(E[0], E[3]) > 290 or len(W) < 5 or E[3] < Y[-1]['e']: continue
        now = sum(q[e][0] for e in E) / sum(q[e][1] for e in E); av = st.mean(a / b for a, b in W)
        return dict(name=name, now=round(now, 4), avg=round(av, 4), n=len(W), end=E[3], say='좋은 때' if now < av - .02 else '나쁜 때' if now > av + .02 else '보통')
    return None

def shares(F, sp):
    """공시 첫 장의 발행 주식 수(오늘 기준 분할 반영)와 희석 배율"""
    C = F.get('cover') or []
    if not C: return None
    e, f = max((r[1], r[3]) for r in C); out = max(r[2] for r in C if (r[1], r[3]) == (e, f)) * sf(sp, f)
    def w(tags):
        L = [r for t in tags for r in F.get(t, []) if r[0] and r[2] and 75 <= _days(r[0], r[1]) <= 380]
        return max(((r[1], -_days(r[0], r[1]), r[3], r[2]) for r in L), default=None)
    d, b = w(DIL), w(BAS); k = d[3] / b[3] if d and b and d[:2] == b[:2] else None
    return dict(out=out, d=e, filed=f, k=k if k and 1 <= k <= 1.2 else 1.0, dil=d and d[3] * sf(sp, d[2]), dil_filed=d and d[2])

def value(p, eq, g, mc):
    def f(r, m):
        r = max(r, .001); return model.bank_irr(eq, r, min(g, r * .8), m, .11 + .5 * (r - .11) if r > .11 else min(.11, r + .01))
    return {k: f(p[k], mc) for k in ('roe', 'lo', 'hi')}, f

def answer(t, asof, F=None, price=None, sh=None):
    """그날 알 수 있던 숫자만으로 낸 답. er이 없으면 r에 이유. used = 쓴 숫자와 공시일."""
    F = cut(facts(t) if F is None else F, asof); o = dict(t=t, asof=asof); no = lambda r, **k: o | dict(er=None, r=r) | k
    E = equity(F)
    if not E: return no('자기자본과 기타포괄손익 누계를 같은 공시에서 찾지 못했습니다')
    e = max(E); q = E[e]
    if _days(e, asof) > 200: return no(f'짝지을 수 있는 가장 최근 자기자본이 {e} 것이라 오래됐습니다')
    p, why = profit(t, F, asof)
    if not p: return no(why)
    P = px(t) if price is None or sh is None else None
    if price is None:
        i = bisect.bisect_right(P['d'], asof) - 1
        if i < 0 or _days(P['d'][i], asof) > 10: return no('그날의 주가가 없습니다')
        price = (P['d'][i], P['c'][i])
    S = sh or shares(F, P['splits'])
    if not S: return no('공시 첫 장의 주식 수가 없습니다')
    if S.get('dil') and not .75 < S['out'] * S['k'] / S['dil'] < 1.25: return no('공시 첫 장의 주식 수와 희석 평균 주식 수가 25% 넘게 다릅니다')
    g3, gf = growth3(t, F); g = clip(.035 + .3 * g3, .02, .07) if g3 is not None else .035; n = S['out'] * S['k']; mc = n * price[1]
    o |= dict(price=price[1], price_d=price[0], mc=mc, sh=n, sh_d=S['d'], end=e, eq=q[0], eq_gaap=q[2], aoci=q[3], pref=q[4], rolled=len(q) > 5, g=g, g3=g3, pb=mc / q[0], roe=p['roe'], roe_ex=p['ex'], roe_total=p['total'], roe_last=p['years'][-1]['total'],
              n=len(p['years']), since=p['years'][0]['e'][:4], nogain=p['nogain'], capped=p['capped'], broken=p['broken'], years=p['years'], cycle=cycle(t, F, p['years']) if t in PC else None,
              used=dict(eq=q[1], years=max(y['filed'] for y in p['years']), rev=gf, shares=S['filed'], price=price[0]))
    if p['roe'] <= .02: return no('오래 평균한 자기자본이익률이 2% 이하라 이익으로 가치를 평가할 수 없습니다', roe=p['roe'])
    v, f = value(p, q[0], g, mc)
    return o | dict(er=v['roe'], er_lo=v['lo'], er_hi=v['hi'], buy_px=model.price_for(lambda m: f(p['roe'], m), BUY, mc) / n, avoid_px=model.price_for(lambda m: f(p['roe'], m), AVOID, mc) / n)


# ---------- 과거로 돌려 보는 시험 ----------
DATES = [f'{y}-{m}' for y in range(2012, 2024) for m in ('02-20', '05-20', '08-20', '11-20')]

def outcome(t, s, h=3):
    P = px(t); i = bisect.bisect_right(P['d'], s); z = f'{int(s[:4]) + h}{s[4:]}'; j = bisect.bisect_right(P['d'], z)
    return P['tr'][j] / P['tr'][i] - 1 if j < len(P['d']) else None

def verdicts(T):
    o = []
    for t in T:
        for s in DATES:
            if px(t)['d'][0] > s: o.append(dict(t=t, s=s, er=None, r='상장 전')); continue
            a = answer(t, s); r = outcome(t, s) if a['er'] is not None else None
            o.append(dict(t=t, s=s, er=a['er'], r=a.get('r'), r3=r))
    return o

def foresee(T):
    """회사와 회계연도마다 한 번: 연차보고서가 나온 날의 추정과 그 뒤 3년 실제"""
    o = []
    for t in T:
        F = facts(t); now = '2026-12-25'; b = broken(t, F, now); last = {y['e'][:4]: y['total'] for y in years(t, F)}; N = {}
        for r in F.get('NetIncomeLoss', []) + F.get(COM, []):
            if r[0] and r[4].startswith('10-K') and _days(r[0], r[1]) >= 350 and 0 < _days(r[1], r[3]) < 120: N[r[1]] = min(N.get(r[1], '9'), r[3])
        for e, f in sorted(N.items()):
            y = int(e[:4])
            if e[5:] != '12-31' or f < '2012': continue
            if any(str(y + h) not in last for h in (1, 2, 3)) or (b and y < 2021 <= y + 3): continue
            C = cut(F, f); p, _ = profit(t, C, f)
            if not p or p['years'][-1]['e'] != e: continue
            act = st.mean(last[str(y + h)] for h in (1, 2, 3)); o.append(dict(t=t, y=y, est=p['roe'], last=p['years'][-1]['total'], act=act))
    return o

def boot(rows, f, n=2000, seed=1):
    """회사를 통째로 다시 뽑은 90% 구간"""
    by = collections.defaultdict(list); rnd = random.Random(seed); o = []
    for r in rows: by[r['t']].append(r)
    T = sorted(by)
    for _ in range(n):
        v = f([r for t in (rnd.choice(T) for _ in T) for r in by[t]])
        if v is not None: o.append(v)
    o.sort(); return [round(o[int(len(o) * .05)], 4), round(o[int(len(o) * .95) - 1], 4)] if o else None

def score(V, X):
    Z = [dict(v) for v in V if v['er'] is not None and v.get('r3') is not None]; M = {s: st.median(z['r3'] for z in Z if z['s'] == s) for s in {z['s'] for z in Z}}; ann = lambda x: (1 + x) ** (1 / 3) - 1
    for z in Z: z['a'] = ann(z['r3']); z['x'] = z['a'] - ann(M[z['s']]); z['beat'] = z['r3'] > M[z['s']]; z['b'] = 'hi' if z['er'] >= BUY else 'mid' if z['er'] >= AVOID else 'lo'
    mean = lambda v: sum(v) / len(v) if v else None; n = lambda x, k=4: None if x is None else round(x, k)
    def gap(L, a=lambda z: z['b'] == 'hi', b=lambda z: z['b'] == 'lo', k='x'):
        p, q = mean([z[k] for z in L if a(z)]), mean([z[k] for z in L if b(z)]); return None if p is None or q is None else p - q
    B = {}
    for k in ('hi', 'mid', 'lo'):
        L = [z for z in Z if z['b'] == k]; B[k] = dict(n=len(L), cos=len({z['t'] for z in L}), ann=n(st.median(z['a'] for z in L)) if L else None, rel=n(mean([z['x'] for z in L])), beat=n(mean([z['beat'] for z in L]), 3), loss=n(mean([z['r3'] < 0 for z in L]), 3), big=n(mean([z['r3'] < -.3 for z in L]), 3), names=dict(collections.Counter(z['t'] for z in L).most_common()))
    for z in Z: z['big'] = z['r3'] < -.3; z['under'] = z['er'] < RF
    enough = all(B[k]['n'] >= 30 and B[k]['cos'] >= 5 for k in ('hi', 'lo')); d = gap(Z); dc = boot(Z, gap); wn = lambda L: mean([z['beat'] for z in L if z['b'] == 'hi']); wc = boot(Z, wn)
    err = lambda L, k: st.median(abs(x[k] - x['act']) for x in L); e1, e0 = err(X, 'est'), err(X, 'last'); ec = boot(X, lambda L: err(L, 'est') - err(L, 'last'))
    U = {k: [z for z in Z if z['under'] == k] for k in (True, False)}
    ok = dict(가=bool(e1 < e0 and ec[1] < 0), 나=bool(enough and d is not None and d > 0 and dc[0] > 0), 다=bool(enough and wn(Z) is not None and wc[0] > .5))
    eras = {f'{y}~{y + 3}': dict(n=len(L), hi=n(mean([z['x'] for z in L if z['b'] == 'hi'])), lo=n(mean([z['x'] for z in L if z['b'] == 'lo'])), gap=n(gap(L))) for y in (2012, 2015, 2018, 2021) for L in [[z for z in Z if z['s'] == f'{y}-02-20']]}
    return dict(cos=len({z['t'] for z in Z}), n=len(Z), bands=B, forecast=dict(n=len(X), cos=len({x['t'] for x in X}), rule=n(e1), last=n(e0), diff=n(e1 - e0), ci=ec, bias=n(st.median(x['est'] - x['act'] for x in X))),
                split=dict(gap=n(d), ci=dc, enough=enough), pick=dict(beat=n(wn(Z), 3), ci=wc), under5=dict(n=len(U[True]), cos=len({z['t'] for z in U[True]}), big=n(mean([z['big'] for z in U[True]]), 3), rest=n(mean([z['big'] for z in U[False]]), 3), diff_ci=boot(Z, lambda L: gap(L, lambda z: z['under'], lambda z: not z['under'], 'big'))),
                eras=eras, ok=ok, none=dict(collections.Counter(v['r'] for v in V if v['er'] is None).most_common()))

def replay():
    T = PC + LIFE; V, X = verdicts(T + MORE), foresee(T + MORE); o = dict(rule=VERSION, at='2026-12-25', dates=[DATES[0], DATES[-1], len(DATES)])
    for k, S in (('main', T), ('wide', T + MORE)): o[k] = score([v for v in V if v['t'] in S], [x for x in X if x['t'] in S])
    o['pass'] = {k: o['main']['ok'][k] and o['wide']['ok'][k] for k in '가나다'}; o['rows'] = [[v['t'], v['s'], v['er'] and round(v['er'], 4), v.get('r3') and round(v['r3'], 4)] for v in V if v['er'] is not None]
    json.dump(o, open(H + '/insure_replay.json', 'w'), ensure_ascii=False, indent=None, separators=(',', ':')); print(json.dumps({k: v for k, v in o.items() if k != 'rows'}, ensure_ascii=False, indent=1))


# ---------- 지금의 답 ----------
def erie(asof):
    """보통 회사의 계산을 그대로 부른다. 주식 수만 희석 평균으로 바꿔 넣고 끝나면 되돌린다."""
    import cover, engine, pool
    c = cover.data()['ERIE']; n = c['dil']; keep = engine.shares, engine.shares_now
    try:
        engine.shares = lambda t, R, i=-1: n; engine.shares_now = lambda t, R, asof=None: dict(sh=n, out=c['out'], why='', guess=False); a = engine.analyze('ERIE')
    finally: engine.shares, engine.shares_now = keep
    o = dict(t='ERIE', asof=asof, kind='normal', sh=n, sh_d=c['d'])
    if a.get('er') is None: return o | dict(er=None, r=a.get('reason'))
    return o | dict(er=a['er'], er_lo=a['er_lo'], er_hi=a['er_hi'], buy_px=a['buy_px'], avoid_px=a['avoid_px'], price=a['price'], price_d=a['price_d'], mc=a['mc'], end=a['end'], rev=a['rev'], m=a['m'], m5=a['mb'], g5=a['g5'], er_keep=a['er_keep'], bad=a['bad'], used=dict(rows=a['filed'], shares=c['filed'], price=a['price_d']))

def tidy(x):
    if isinstance(x, float): return round(x, 4) if abs(x) < 1e5 else round(x)
    return {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else [tidy(v) for v in x] if isinstance(x, (list, tuple)) else x

def now():
    import cover, pool
    asof = os.environ.get('ASOF') or dt.date.today().isoformat(); C = cover.data(); o = {}
    for t in PC + LIFE:
        c = C[t]; k = c['dil'] / c['basic']; a = answer(t, asof, price=pool.close(t, asof), sh=dict(out=c['out'], d=c['d'], filed=c['filed'], k=k if 1 <= k <= 1.2 else 1.0, dil=c['dil']))
        o[t] = a | dict(kind='life' if t in LIFE else 'pc', band=None if a['er'] is None else 'hi' if a['er'] >= BUY else 'mid' if a['er'] >= AVOID else 'lo')
    e = erie(asof); o['ERIE'] = e | dict(band=None if e['er'] is None else 'hi' if e['er'] >= BUY else 'mid' if e['er'] >= AVOID else 'lo')
    json.dump(dict(rule=VERSION, asof=asof, note='시험 결과. 화면과 지금 나가는 답에 쓰지 않는다. passed는 과거로 돌려 본 시험(insure_replay.json)의 합격 여부', passed=json.load(open(H + '/insure_replay.json'))['pass'] if os.path.exists(H + '/insure_replay.json') else None, t={t: tidy(a) for t, a in o.items()}), open(H + '/insure_try.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    for t, a in o.items(): print(line(a))

def line(a):
    p = lambda x: f'{x * 100:5.1f}%'
    if a['er'] is None: return f"{a['t']:5} 답 없음: {a['r']}"
    return f"{a['t']:5} {p(a['er'])} [{p(a['er_lo'])} ~{p(a['er_hi'])}] 가격 {a['price']:.2f} 9% 가격 {a['buy_px']:.0f} " + (f"PB {a['pb']:.2f} ROE {p(a['roe'])} (전부 뺌 {p(a['roe_ex'])}, 넣음 {p(a['roe_total'])}) 성장 {p(a['g'])} {a['since']}~ {a['n']}년 자른 해 {a['capped']} 투자손익 빈 해 {a['nogain']} {(a['cycle'] or {}).get('say', '')}" if 'pb' in a else f"이익률 {p(a['m'])}/{p(a['m5'])} 성장 {p(a['g5'])} 걸림 {a['bad']}")

if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'now'
    if c == 'replay': replay()
    elif c == 'show': print(json.dumps(tidy(answer(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else dt.date.today().isoformat())), ensure_ascii=False, indent=1))
    else: now()
