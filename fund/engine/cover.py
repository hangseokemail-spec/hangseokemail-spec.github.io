#!/usr/bin/env python3
"""공시 표지의 실제 발행 주식 수와 그 분기의 평균 주식 수(기본, 희석)를 회사마다 하나씩 둔다 → fund/extra/_cover.json
  cover.py seed <facts 폴더>   받아 둔 SEC 묶음 자료로 처음 채우기
  update()                     서버에서 날마다(extra.py가 부름). 새 10-Q·10-K가 나온 회사만 보고서 원본(XBRL)에서 읽는다

왜 원본에서 읽나: SEC 묶음 자료(companyfacts)에는 '보통주', 'B주'처럼 종류를 달아 적은 값이 통째로 빠진다. LYB, HSY, BKR의 주식 수가 몇 해 전 값에 멈춘 까닭이다.
규칙(2026-12-24 아스트라와 협의, SCORING.md): 시가총액 = 표지의 발행 주식 수. 한 주의 가치 = 발행 주식 수 × (희석 평균 ÷ 기본 평균). 못 믿는 값이면 판정을 미룬다."""
import datetime as dt, glob, gzip, json, os, sys, time, xml.etree.ElementTree as ET
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import collect, pool
D = dt.date.fromisoformat
OUT = pool.EXTRA + '/_cover.json'
X = '{http://www.xbrl.org/2003/instance}'
DIL = ('WeightedAverageNumberOfDilutedSharesOutstanding', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted', 'WeightedAverageNumberOfCommonAndCommonEquivalentSharesOutstanding')
BAS = ('WeightedAverageNumberOfSharesOutstandingBasic', 'WeightedAverageNumberOfShareOutstandingBasicAndDiluted', 'WeightedAverageNumberOfSharesIssuedBasic')   # 뒤의 이름은 아서 J. 갤러거와 시그나가 쓴다
BAL, TRE = ('CommonStockSharesOutstanding',), ('TreasuryStockCommonShares', 'TreasuryStockShares')   # 재무상태표의 유통 주식 수, 회사가 되사서 들고 있는 주식 수
LEGAL = ('StatementClassOfStockAxis', 'ClassOfStockAxis')
_M = {}

FIX = {t: x for t, x in json.load(open(H + '/cover_fix.json')).items() if t != '_'}

def mend(T):
    """원문으로 확인한 값(cover_fix.json)을 덮어쓴다. 바로 그 보고서에서 읽은 값에만 쓰고, 새 보고서를 읽은 뒤에는 쓰지 않는다."""
    for t, x in FIX.items():
        if T.get(t, {}).get('filed') == x['filed']: T[t] = T[t] | {k: x[k] for k in ('out', 'basic', 'dil', 'bal') if k in x}
    return T

def raw():
    """보고서에서 읽은 그대로의 표. 바로잡은 값을 여기에 섞으면 다음 보고서가 그 비율을 물려받으므로 따로 둔다."""
    if 'raw' not in _M:
        try: _M['raw'] = json.load(open(OUT))['t']
        except FileNotFoundError: _M['raw'] = {}
    return _M['raw']

def data():
    if 't' not in _M: _M['t'] = mend(dict(raw()))
    return _M['t']

def days(a, b): return (D(b) - D(a)).days

def _sum(part):
    """종류별 주식 수를 더한다. 끝자리까지 같은 수는 한 종류를 두 이름으로 적은 것이라 한 번만 센다.
    가장 큰 수가 나머지의 합과 같으면 합계 줄이 섞인 것인데(블랙록: 보통주, 바꿀 권리가 있는 자회사 지분, 합계), 무엇을 써야 하는지는 회사마다 달라 읽지 않고 None을 돌려준다. 사람이 cover_fix.json에 적는다."""
    v = set(part.values()); top = max(v, default=0)
    if len(v) > 2 and top > 1e6 and abs(top - (sum(v) - top)) <= 1e-4 * top and top % 1000: return None
    return sum(v)

def pick(F, d_from=None):
    """F = {항목: [(시작, 끝, 값, 종류)]} → {end, d, out, basic, dil, yr(한 해 평균이면 1)}. 종류가 나뉜 값은 표지는 더하고, 희석은 전환을 이미 넣은 가장 큰 종류를 쓴다."""
    o = {}; S = F.get('shares', [])
    if S:
        d = max(x[1] for x in S); L = [x for x in S if x[1] == d]; whole = [x[2] for x in L if not x[3]]; part = {x[3]: x[2] for x in L if x[3] and 'Preferred' not in x[3]}   # 우선주는 보통주가 아니다(에이리스)
        s = _sum(part)
        if s is not None: o.update(d=d, out=max(whole + [s]))
    one = lambda L, e, f: (lambda w, p: max(w) if w else f(p.values()) if p else None)([x[2] for x in L if x[1] == e and not x[3]], {x[3]: x[2] for x in L if x[1] == e and x[3]})
    for lo, hi, y in ((75, 118, 0), (350, 380, 1)):   # 분기 평균이 먼저, 연간 보고서처럼 분기 평균이 없으면 그 보고서의 한 해 평균. 크로거의 1분기는 16주다. 주당순이익의 비율은 이익 쪽 숫자가 달라 틀리므로 쓰지 않는다(씨티: 비율로는 1.018, 실제 1.021)
        b, l = (next((v for t in k if (v := [x for x in F.get(t, []) if x[0] and lo <= days(x[0], x[1]) <= hi and x[2]])), []) for k in (BAS, DIL))   # 앞의 이름이 있으면 그것만 쓴다
        if l and b:
            e = max(x[1] for x in l); B, L = one(b, e, sum), one(l, e, max)
            if B and L: o.update(end=e, basic=B, dil=L, **(dict(yr=1) if y else {})); break
    for k, T in (('bal', BAL), ('tre', TRE)):
        x = next((F[t] for t in T if F.get(t)), None)
        if x: o[k] = one(x, max(y[1] for y in x), sum)
    return o

def instance(xml, cik):
    """보고서 원본 → pick()이 받는 모양. 주식 종류 말고 다른 갈래(자회사, 부문)가 붙은 값은 버린다."""
    root = ET.fromstring(xml); C = {}; F = {}
    for c in root.iter(X + 'context'):
        w = c.find(f'{X}entity/{X}identifier'); s = c.find(f'{X}entity/{X}segment'); kind = ''
        if w is None or not (w.text or '').strip().isdigit() or int(w.text) != int(cik) or c.find(X + 'scenario') is not None: continue
        if s is not None:
            m = list(s)
            if len(m) != 1 or (m[0].get('dimension') or '').split(':')[-1] not in LEGAL: continue
            kind = (m[0].text or '').strip().split(':')[-1]
        g = lambda k: (c.findtext(f'{X}period/{X}{k}') or '').strip()[:10]
        C[c.get('id')] = (g('startDate') or None, g('endDate') or g('instant'), kind)
    want = {'EntityCommonStockSharesOutstanding': 'shares', **{t: t for t in DIL + BAS + BAL + TRE}}
    for e in root:
        t = isinstance(e.tag, str) and want.get(e.tag.split('}')[-1])
        if not t or e.get('contextRef') not in C: continue
        try: v = float((e.text or '').strip())
        except ValueError: continue
        a, b, k = C[e.get('contextRef')]; F.setdefault(t, []).append((a, b, v, k))
    return F

def bulk(j):
    """SEC 묶음 자료 → 가장 최근 보고서의 값. 여러 종류의 주식을 가진 회사는 여기에 없거나 한 종류만 있다."""
    F = j['facts']; S = F.get('dei:shares') or []
    if not S: return None
    f = max(x[3] for x in S); n = {'dei:shares': 'shares'}; o = pick({n.get(k, k): [(x[0], x[1], x[2], '') for x in F.get(k, []) if x[3] == f] for k in ('dei:shares',) + DIL + BAS})
    return dict(o, filed=f, src='bulk') if o.get('out') else None

def save(T): json.dump(dict(updated=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'), t=dict(sorted(T.items()))), open(OUT, 'w'), separators=(',', ':')); _M['raw'] = T; _M['t'] = mend(dict(T))

def seed(d):
    T = dict(raw())
    for p in glob.glob(d + '/*.json.gz'):
        t = os.path.basename(p)[:-8]; x = bulk(json.load(gzip.open(p)))
        if T.get(t, {}).get('src') in ('hand', 'filing') and x and x['filed'] <= T[t]['filed']: continue   # 원본에서 읽은 값이 묶음 자료보다 낫다
        if x and x['filed'] >= (dt.date.today() - dt.timedelta(days=200)).isoformat() and x['filed'] >= T.get(t, {}).get('filed', ''): T[t] = x
    save(T); print(len(T), '곳')

def update(limit=120, seconds=420, fetch=None):
    """새 보고서가 나왔을 법한 회사부터. 받지 못한 회사는 옛 값을 그대로 두고, 묵은 값은 engine.shares_now가 쓰지 않는다."""
    sys.path.insert(0, pool.HUB + '/stock/tools'); import fetch_fund as ff
    fetch = fetch or ff.get_archive; T = dict(raw()); today = dt.date.today(); t0 = time.time(); ok, err = 0, []
    names = sorted(set((pool.sets() or {}).get('sp500', [])) & (set(pool.fund()['t']) | set(pool.extra())))
    age = lambda t: (T.get(t, {}).get('src') == 'filing', T.get(t, {}).get('tried', ''), T.get(t, {}).get('filed', ''))
    due = [t for t in names if T.get(t, {}).get('src') != 'filing' or not T[t].get('v') or (today - D(T[t]['filed'])).days >= 70]
    due = sorted((t for t in due if (T.get(t, {}).get('src') == 'filing' and not T[t].get('v')) or T.get(t, {}).get('tried', '') < (today - dt.timedelta(days=2)).isoformat()), key=age)[:limit]
    ids = None
    for t in due:
        if ff.NO_ARCHIVE: err.append('SEC 원본 받기가 막혀 여기서 멈춤'); break
        if time.time() - t0 > seconds: break
        try:
            if ids is None: ids = {v['ticker'].upper().replace('.', '-'): v['cik_str'] for v in collect.get('https://www.sec.gov/files/company_tickers.json').values()}
            cik = ids[t]; r = (collect.get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json') or {}).get('filings', {}).get('recent', {})
            i = next((i for i, f in enumerate(r.get('form', [])) if f in ('10-Q', '10-K')), None); T.setdefault(t, {})['tried'] = today.isoformat()
            if i is None or (T[t].get('src') == 'filing' and T[t].get('v') and T[t].get('filed') == r['filingDate'][i]): continue
            xml = fetch(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{r['accessionNumber'][i].replace('-', '')}/{r['primaryDocument'][i].rsplit('.', 1)[0]}_htm.xml")
            o = pick(instance(xml, cik)) if xml else {}
            if not o.get('out'): err.append(f'{t}: 표지 주식 수 없음'); continue
            if not o.get('basic') and T[t].get('basic'): o.update(basic=T[t]['basic'], dil=T[t]['dil'], yr=1)   # 평균을 못 읽으면 앞 보고서의 희석 비율. 지금 주식 수와 견주는 데는 쓰지 않는다
            T[t] = dict(o, end=r['reportDate'][i], filed=r['filingDate'][i], src='filing', v=2, tried=today.isoformat()); ok += 1
        except Exception as e: err.append(f'{t}: {e}'[:100])
    save(T); print('표지 주식 수', ok, '곳 새로 읽음, 전체', len(T), '오류', len(err), err[:5])

# 표지와 평균이 서로 다른 것을 세는 회사. 공시로 확인한 것만 적고, 적은 만큼 표지에서 빼거나 더한다
ADJ = {'LLY': (-50e6, '직원 복지 신탁이 가진 5천만 주는 주당순이익 계산에서 빠진다(2025년 10-K)')}

def ratio(c):
    """희석 평균 ÷ 기본 평균. 적자 분기는 1. 공시된 두 평균이 없으면 None이고 1로 치지 않는다."""
    if not c.get('dil') or not c.get('basic'): return None
    k = c['dil'] / c['basic']; return max(k, 1) if .97 < k < 1.2 else None

def moved(prev, a, basic, spent, price):
    """줄어든 주식 수가 자사주 매입으로 설명되나: 평균이 앞 표지와 새 표지 사이에 있고, 쓴 돈으로 살 수 있던 주식이 줄어든 주식의 80~120%인가. 80과 120은 시험하지 않은 임시 값이다(SCORING.md). 늘어난 것은 여기서 풀지 않는다."""
    return bool(prev and a < prev and basic and a <= basic <= prev * 1.01 and spent and price and .8 <= spent / price / (prev - a) <= 1.2)

def mixed(c):
    """첫 장의 수에 회사가 들고 있는 자기 주식이 섞였나: 첫 장 - 재무상태표의 유통 주식 수가 자기 주식 수와 거의 같으면(15% 안) 섞인 것. 액센추어가 그렇다. 찾아서 보류하는 데만 쓰고 값을 고쳐 판정을 내지는 않는다."""
    a, b, t = c.get('out'), c.get('bal'), c.get('tre'); return bool(a and b and t and t > a * .01 and abs(a - b - t) <= .15 * t)

def choose(t, c, hist, k=1, spent=None, price=None):
    """→ (발행 주식 수, 희석 배율, 못 믿는 이유 또는 ''). hist = 다른 길로 모은 표지 기록 [(날짜, 주식 수)], k = 보고서 뒤의 주식 분할 배수, spent = 그 분기에 자사주를 산 돈.
    2026-12-24 아스트라와 두 번 협의: 날짜가 더 최근인 값을 쓴다. 평균에 가까운 쪽을 고르면 자사주를 빨리 사는 회사에서 낡은 값이 뽑힌다. 3%는 경보일 뿐이고, 경보가 자사주 매입으로 설명되지 않으면 어떤 판정도 내지 않는다."""
    if not c or not c.get('out'): return None
    a, d = c['out'], c['d']; h = hist[-1] if hist else None; b = c.get('basic') if not c.get('yr') and (c.get('basic') or 0) > a * .01 else None; r = ratio(c); why = ''; alarm = False
    if h and abs(days(d, h[0])) <= 45 and abs(h[1] / a - 1) > .03 and t not in ADJ:
        if h[0] == d: why = '같은 날의 주식 수가 자료마다 다릅니다'
        else: alarm = True; a, d = (h[1], h[0]) if h[0] > d else (a, d)
    a += ADJ.get(t, (0,))[0]
    if b and abs(a / b - 1) > .03: alarm = True
    if alarm and not why:
        prev = next((x[1] for x in reversed(hist or []) if 60 <= days(x[0], d) <= 130), None)
        if not moved(prev, a, b, spent, price and price * k): why = '주식 수가 분기 평균과 크게 다른데 자사주 매입만으로 설명되지 않습니다'
    if mixed(c): why = '공시 첫 장의 주식 수에 회사가 되사서 들고 있는 주식이 섞여 있습니다'
    if r is None: why = why or '희석 주식 수가 공시 자료에 없습니다'
    return a * k, r or 1, why

if __name__ == '__main__':
    if sys.argv[1] == 'seed': seed(sys.argv[2])
    else: update()
