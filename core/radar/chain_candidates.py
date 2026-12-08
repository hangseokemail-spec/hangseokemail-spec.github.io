#!/usr/bin/env python3
"""실적 레이더 — 체인 밖 회사 넣기·빼기 점수표(코드, 토큰 0). COUNCIL-2026-12-08 ④ · r1-B 3절.

관문 둘: 시총 100억 달러 초과 · 분기 숫자(10-Q·6-K)나 영문 녹취 길 하나.
점수 100 = 공시 35 · 상호 언급 20 · 반복 20 · 병목 발언 15 · 최근 10
  공시  35: TOP100 회사 10-K가 이 회사를 고객·공급처로 적음(공개 레이더 연결선 'confirmed' 10-K), 또는
            이 회사 10-K(20-F·40-F)의 고객·공급처 문단에 TOP100 회사 이름 — Item 1·7·8이면 35, 위험 요인(1A)에만 15 (verify_10k 규칙)
  상호  20: TOP100 회사가 이 회사를 말하고(콜·10-K), 이 회사도 그 회사를 말함(10-K 문단·콜)
  반복  20: TOP100 2곳 이상의 콜에서 언급 20, 1곳 10 (공개 레이더 연결선·주장 문장에서 이름 찾기 — 지금 판은 한 분기만 봄)
  병목  15: 이 회사 마디(home)에서 발표한 회사 중 공급 부족(short_supply) 발언이 있음 — 발표한 회사가 없으면 null
  최근  10: 근거(콜·10-K)가 최근 2분기(183일) 안
  null = 자료가 없어 못 봄(0이 아님). 합계는 null을 뺀 점수, max = 볼 수 있었던 점수.
판정: 60점 이상 후보(명부 밖) · 40~59 유지 · 40 아래 '빼기 경고' → 2달 연속이면 '빼기 후보'.
예외: 표본 보강(TOP100 회사가 2곳 이하인 마디, 마디당 2곳) · 비시즌 선행(5곳 이하) · SEC 없는 곳은 대리 지표 · 비상장은 계산 제외.
상한: 실 핵심 30곳 · 마디당 4 — 넘치면 점수 낮은 쪽에 over_cap. 확정은 월간 협의체(석스님께는 목록 보고, 거부만).

읽는 것(공개 허브): core/radar/universe.json · chains.json · radar/index.html 안 레이더 자료(또는 --radar radar.json)
                  · chart/data/t/<T>.json·stock/data/universe.json(주가) · stock/data/fund/US_STOCK.json(주식 수 추정)·sec_cik.json
SEC: 회사마다 submissions 1번 + 최근 10-K(20-F·40-F) 본문 1번. User-Agent는 SEC_UA, 0.3초 간격(verify_10k·sec_docs와 같음).
     10-K 원문은 --cache(비공개 작업 폴더)에만 두고 공개 허브엔 티커·마디·점수만 쓴다(인용·녹취 문장 금지).

  python3 core/radar/chain_candidates.py [--cache <폴더>] [--asof YYYY-MM-DD] [--no-sec] [--only VRT,ETN]
  python3 core/radar/chain_candidates.py --selftest
서버 작업 radar-candidates(jobs.json): 매달 1~8일 10:40 universe.py(첫 미국 거래일 지난 첫 실행에서만 순위 규칙)
  · 매주 일요일 21:30 universe.py → chain_candidates.py --first-sunday --after 21:00(그 달 첫 일요일에만 점수표).
"""
import argparse, datetime as D, html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from verify_10k import sections, where  # 같은 절 나누기 규칙

UA = os.environ.get('SEC_UA') or 'SeoksRadarPreview research contact@example.com'
W = {'disclosure': 35, 'mutual': 20, 'repeat': 20, 'bottleneck': 15, 'recent': 10}
CAND, LOW, LOW_MONTHS, CAP, NODE_CAP, MCAP_MIN = 60, 40, 2, 30, 4, 10e9
NO_CALL = {'BRK-A'}  # 실적 콜을 열지 않는 TOP100(발표사 셈에서 뺌)
OFFSEASON = ['ADBE']  # 비시즌 선행(시즌 밖 발표) — 5곳 이하. FDX·NKE는 명부에 들어오면 더함
KEY = re.compile(r'\b(customers?|suppliers?|vendors?|sole[- ]source|single[- ]source|contract manufactur\w*|supply agreements?|'
                 r'purchase (?:commitment|agreement|obligation)s?|accounted for|largest|significant customers?|strategic partner\w*|partnership|'
                 r'PPAs?|power purchase|offtake|(?:agreement|contract)s? with|will purchase)\b', re.I)
NOKEY = re.compile(r'compet|rival|underwrit|credit (?:agreement|facilit)|lender|indenture|trustee|arranger|bookrunner|administrative agent|'
                   r'counterpart|notes due|lawsuit|plaintiff|defendant|trademark|board of directors|served as|formerly', re.I)
CIK_FIX = {'PSTG': 1474432}  # 퓨어스토리지 — SEC 목록에서 사명 Everpure·티커 P로 바뀜(chains.json은 PSTG 그대로)
NAMES = {  # 10-K에 실제로 쓰이는 이름(대소문자 구분). 없으면 TOP100 표 영문 이름에서 법인 꼬리를 뗀 것
    'GOOGL': ['Google', 'Alphabet'], 'AMZN': ['Amazon', 'AWS'], 'META': ['Meta Platforms', 'Meta'], 'TSM': ['TSMC', 'Taiwan Semiconductor'],
    'AMD': ['AMD', 'Advanced Micro Devices'], 'IBM': ['IBM'], 'BRK-A': ['Berkshire'], 'XOM': ['ExxonMobil', 'Exxon Mobil'],
    'LLY': ['Eli Lilly', 'Lilly'], 'GE': ['GE Aerospace'], 'GEV': ['GE Vernova'], 'NVDA': ['NVIDIA', 'Nvidia'], 'MSFT': ['Microsoft'],
    'ORCL': ['Oracle'], 'AVGO': ['Broadcom'], 'DELL': ['Dell'], 'CSCO': ['Cisco'], 'INTC': ['Intel'], 'MU': ['Micron'],
    'SKHY': ['SK hynix', 'SK Hynix'], 'AAPL': ['Apple'], 'TSLA': ['Tesla'], 'ANT': ['Anthropic'], 'SPCX': ['SpaceX'],
    'AMAT': ['Applied Materials'], 'LRCX': ['Lam Research'], 'KLAC': ['KLA'], 'ANET': ['Arista'], 'APH': ['Amphenol'],
    'QCOM': ['Qualcomm'], 'ARM': ['Arm Holdings', 'Arm Limited'], 'CRM': ['Salesforce'], 'PLTR': ['Palantir'], 'WMT': ['Walmart'],
    'HD': ['Home Depot'], 'COST': ['Costco'], 'NFLX': ['Netflix'], 'DIS': ['Disney'], 'JPM': ['JPMorgan', 'J.P. Morgan'],
    'BAC': ['Bank of America'], 'UNH': ['UnitedHealth', 'Optum'], 'JNJ': ['Johnson & Johnson'], 'PG': ['Procter & Gamble'],
    'MA': ['Mastercard'], 'V': ['Visa'], 'TM': ['Toyota'], 'SONY': ['Sony'], 'GS': ['Goldman Sachs'], 'MS': ['Morgan Stanley'],
    'WFC': ['Wells Fargo'], 'C': ['Citigroup', 'Citibank'], 'SAP': ['SAP SE'], 'TXN': ['Texas Instruments'], 'T': ['AT&T'],
    'TMUS': ['T-Mobile'], 'VZ': ['Verizon'], 'GILD': ['Gilead'], 'ABBV': ['AbbVie'], 'MRK': ['Merck'], 'PFE': ['Pfizer'],
    'NVS': ['Novartis'], 'AZN': ['AstraZeneca'], 'AMGN': ['Amgen'], 'TMO': ['Thermo Fisher'], 'DHR': ['Danaher'], 'ABT': ['Abbott'],
    'ISRG': ['Intuitive Surgical'], 'NEE': ['NextEra'], 'CAT': ['Caterpillar'], 'DE': ['Deere'], 'LIN': ['Linde'], 'CVX': ['Chevron'],
    'SHEL': ['Shell plc'], 'TTE': ['TotalEnergies'], 'COP': ['ConocoPhillips'], 'BHP': ['BHP'], 'RTX': ['RTX', 'Raytheon', 'Pratt & Whitney'],
    'UNP': ['Union Pacific'], 'ADI': ['Analog Devices'], 'PANW': ['Palo Alto Networks'], 'CRWD': ['CrowdStrike'], 'SHOP': ['Shopify'],
    'BABA': ['Alibaba'], 'BLK': ['BlackRock'], 'BX': ['Blackstone'], 'SCHW': ['Schwab'], 'CB': ['Chubb'], 'AXP': ['American Express'],
    'MCD': ["McDonald's"], 'KO': ['Coca-Cola'], 'PEP': ['PepsiCo'], 'PM': ['Philip Morris'], 'TJX': ['TJX'], 'HSBC': ['HSBC'],
    'RY': ['Royal Bank of Canada'], 'TD': ['Toronto-Dominion'], 'MUFG': ['Mitsubishi UFJ'], 'SAN': ['Santander'], 'ASML': ['ASML'],
    'WELL': ['Welltower'],
}
SUFFIX = re.compile(r'[,.]?\s+(inc|corp|corporation|co|company|ltd|limited|plc|holdings?|group|nv|n\.v\.|sa|ag|se|adr|class [ab])\.?$', re.I)
SEG = re.compile(r'^(.+?) (콜에서|10-K가) (.+?)(을|를) ')


def jl(p, d=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception:
        return d


def pub_radar(hub, path=None):
    """공개 레이더 자료 — radar.json 파일, 없으면 radar/index.html 안 `const R = {...}`."""
    if path:
        return jl(path, {})
    try:
        s = open(os.path.join(hub, 'radar', 'index.html'), encoding='utf-8').read()
        i = s.find('const R = {')
        return json.JSONDecoder().raw_decode(s[i + 10:])[0] if i >= 0 else {}
    except Exception:
        return {}


class Sec:
    def __init__(self, cache, off=False):
        self.cache, self.off, self.calls, self.fail = cache, off, 0, []
        os.makedirs(cache, exist_ok=True)

    def get(self, url, raw=False):
        fn = os.path.join(self.cache, re.sub(r'[^A-Za-z0-9._-]', '_', url.split('//')[-1])[-180:])
        if os.path.exists(fn):
            b = open(fn, 'rb').read()
        else:
            if self.off:
                raise RuntimeError('SEC 끔')
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            self.calls += 1
            b = urllib.request.urlopen(req, timeout=120).read()
            time.sleep(0.3)
            open(fn, 'wb').write(b)
        return b if raw else json.loads(b)

    def annual(self, cik):
        """최근 연간 보고서(10-K·20-F·40-F) 주소·접수일, 최근 분기 숫자 양식(10-Q·6-K) 접수일."""
        sub = self.get(f'https://data.sec.gov/submissions/CIK{int(cik):010d}.json')['filings']['recent']
        ann = qn = None
        for form, dt, accn, prim in zip(sub['form'], sub['filingDate'], sub['accessionNumber'], sub['primaryDocument']):
            if ann is None and form in ('10-K', '20-F', '40-F'):
                ann = {'form': form, 'filed': dt, 'url': f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accn.replace("-", "")}/{prim}'}
            if qn is None and form in ('10-Q', '6-K'):
                qn = {'form': form, 'filed': dt}
            if ann and qn:
                break
        return ann, qn

    def text(self, url):
        b = self.get(url, raw=True).decode('utf-8', 'ignore')
        b = re.sub(r'(?is)<(script|style).*?</\1>', ' ', b)
        b = re.sub(r'(?is)<ix:header>.*?</ix:header>', ' ', b)
        t = html.unescape(re.sub(r'<[^>]+>', ' ', b))
        return re.sub(r'\s+', ' ', t)


def name_pats(t100rows, alias):
    pats = {}
    for r in t100rows:
        t = alias.get(r['t'], r['t'])
        ns = NAMES.get(t)
        if not ns:
            n = (r.get('n') or '').strip()
            for _ in range(3):
                n = SUFFIX.sub('', n).strip()
            ns = [n] if len(n) >= 3 else []
        pats[t] = [re.compile(r'(?<![A-Za-z])' + re.escape(x) + r'(?![A-Za-z])') for x in ns if x]
    return pats


def tenk_hits(text, pats, self_t):
    """고객·공급처 문단(키워드 있는 문장)에서만 TOP100 이름 찾기 → {티커: 절 집합}."""
    secs = sections(text)
    hits = {}
    pos = 0
    for sent in re.split(r'(?<=[.;])\s+', text):
        start = pos
        pos += len(sent) + 1
        if len(sent) > 1200 or not KEY.search(sent) or NOKEY.search(sent):
            continue
        for t, ps in pats.items():
            if t == self_t:
                continue
            for p in ps:
                if p.search(sent):
                    hits.setdefault(t, set()).add(where(start, secs))
                    break
    return hits


def cover_mcap(text, price):
    """10-K 표지: 주식 수 × 주가, 없으면 비계열 시가총액(작년 중간 — 아래 한도로만)."""
    head = text[:20000]
    sh = None
    for m in re.finditer(r'([\d,]{9,})\s+(?:shares|ordinary shares)', head):
        v = int(m.group(1).replace(',', ''))
        if v > 1e7:
            sh = (sh or 0) + v
            if 'Class' not in head[m.end():m.end() + 40]:
                break
    flt = None
    m = re.search(r'aggregate market value[^$]{0,400}\$\s?([\d][\d,.]*)\s*(billion|million)?', head, re.I)
    if m:
        v = float(m.group(1).replace(',', ''))
        flt = v * (1e9 if (m.group(2) or '').lower() == 'billion' else 1e6 if (m.group(2) or '').lower() == 'million' else 1)
        flt = flt if flt >= 1e8 else None  # 단위를 못 읽은 숫자는 버림
    if sh and price:
        return sh * price, 'cover_shares×price'
    if flt:
        return flt, 'cover_float'
    return None, None


_PX = {}


def price_of(hub, t):
    c = jl(os.path.join(hub, 'chart', 'data', 't', f'{t}.json'))
    if c and c.get('price'):
        return float(c['price'])
    if not _PX:
        for it in (jl(os.path.join(hub, 'stock', 'data', 'universe.json'), {}) or {}).get('items', []):
            if it.get('m') == 'US' and it.get('p'):
                _PX[it['k']] = float(it['p'])
        _PX.setdefault('_', 0)
    return _PX.get(t)


def fund_shares(fund, t):
    r = (fund.get('t') or {}).get(t)
    if not r or not r.get('q'):
        return None
    for q in reversed(r['q']):
        ni, eps = q[4], q[5]
        if ni and eps and eps > 0.05 and ni > 0:
            return ni / eps
    return None


def parse_links(radar, top, ko2t):
    """공개 레이더 연결선 → (말한 회사, 말해진 회사, 'call'|'10k', 콜 날짜)."""
    out = []
    comp = radar.get('companies') or {}
    for T, co in comp.items():
        for l in co.get('links') or []:
            for seg in (l.get('line') or '').split(' · '):
                m = SEG.match(seg.strip())
                if not m:
                    continue
                a, kind, b = ko2t.get(m.group(1), m.group(1)), m.group(2), ko2t.get(m.group(3), m.group(3))
                d = (comp.get(a) or {}).get('call_date') if kind == '콜에서' else None
                out.append((a, b, 'call' if kind == '콜에서' else '10k', d))
    return out


def score_one(t, ent, ctx):
    """한 회사 점수 — 공개 자료 + (있으면) SEC 10-K."""
    asof, top, links, radar, uni = ctx['asof'], ctx['top'], ctx['links'], ctx['radar'], ctx['uni']
    sc = {k: None for k in W}
    hit = {k: [] for k in W}
    gate = {'mcap_b': None, 'mcap_src': None, 'mcap_ok': None, 'data': None}
    note = []
    recent_cut = (D.date.fromisoformat(asof) - D.timedelta(days=183)).isoformat()
    ann = qn = None
    hits10k = None
    sec_ok = False
    alias = ctx['alias']
    cik = ctx['cik'].get(t)
    proxy = t in ctx['proxy']
    if cik and not proxy:
        try:
            ann, qn = ctx['sec'].annual(cik)
            if ann:
                txt = ctx['sec'].text(ann['url'])
                hits10k = tenk_hits(txt, ctx['pats'], t)
                mc, src = (None, None)
                sh = fund_shares(ctx['fund'], t)
                px = price_of(ctx['hub'], t)
                if sh and px:
                    mc, src = sh * px, 'fund_shares×price'
                if mc is None:
                    mc, src = cover_mcap(txt, px)
                if mc:
                    gate['mcap_b'], gate['mcap_src'] = round(mc / 1e9, 1), src
            sec_ok = True
        except Exception as e:
            ctx['sec'].fail.append(t)
            note.append('공시 미확인(SEC 못 받음)')
    elif proxy:
        note.append('SEC 없음 — 대리 지표(월매출·수출·IR 원고)')
    else:
        note.append('CIK 모름 — 공시 미확인')
    if gate['mcap_b'] is None:
        sh, px = fund_shares(ctx['fund'], t), price_of(ctx['hub'], t)
        if sh and px:
            gate['mcap_b'], gate['mcap_src'] = round(sh * px / 1e9, 1), 'fund_shares×price'
    if gate['mcap_b'] is not None:
        gate['mcap_ok'] = gate['mcap_b'] * 1e9 > MCAP_MIN
        if gate['mcap_src'] == 'cover_float' and gate['mcap_b'] * 1e9 <= MCAP_MIN:
            gate['mcap_ok'] = None  # 비계열 시총은 아래 한도라 못 넘었다고 단정하지 않음
    co = (radar.get('companies') or {}).get(t) or {}
    if co.get('status') == 'reported':
        gate['data'] = 'call'
    elif qn:
        gate['data'] = qn['form']
    elif proxy:
        gate['data'] = 'proxy'
    # 공시 35
    top_10k = sorted({a for a, b, k, _ in links if b == t and a in top and k == '10k'})
    own = {}
    if hits10k is not None:
        own = {T: s for T, s in hits10k.items() if T in top}
    if top_10k or own:
        main = top_10k or [T for T, s in own.items() if s & {'Item 1', 'Item 7', 'Item 8'} or (ann and ann['form'] != '10-K')]
        sc['disclosure'] = 35 if main else 15
        hit['disclosure'] = sorted(set(top_10k) | set(own))[:8]
    elif sec_ok and ann:
        sc['disclosure'] = 0
    elif sec_ok and not ann:
        sc['disclosure'] = None
        note.append('연간 보고서 없음')
    # 상호 20 / 반복 20
    said_by_top = {a for a, b, k, _ in links if b == t and a in top}
    call_by_top = {a for a, b, k, _ in links if b == t and a in top and k == 'call'}
    # 주장·지켜볼 문장에서 이름 찾기(공개 자료 — 문장은 쓰지 않고 셈만)
    nm = [x for x in {ctx['ko'].get(t), t} if x and len(x) >= 2]
    for T in top:
        c = (radar.get('companies') or {}).get(T) or {}
        if c.get('status') != 'reported':
            continue
        blob = ' '.join((x.get('text') or '') for x in (c.get('claims') or []) + (c.get('changed') or []))
        blob += ' ' + ' '.join(str(x) for x in (c.get('watch') or []))
        if any(re.search(r'(?<![A-Za-z가-힣])' + re.escape(x) + r'(?![A-Za-z])', blob) for x in nm):
            call_by_top.add(T)
            said_by_top.add(T)
    says_top = {b for a, b, k, _ in links if a == t and b in top} | set(own)
    if radar.get('companies'):
        n = len(call_by_top)
        sc['repeat'] = 20 if n >= 2 else (10 if n == 1 else 0)
        hit['repeat'] = sorted(call_by_top)
        both = sorted(said_by_top & says_top)
        if both:
            sc['mutual'] = 20
            hit['mutual'] = both
        elif not said_by_top:
            sc['mutual'] = 0
        elif hits10k is not None or co.get('status') == 'reported':
            sc['mutual'] = 0
        hit['mutual'] = hit['mutual'] or sorted(said_by_top)[:6]
    # 병목 15 — 마디(home)에서 발표한 회사의 공급 부족 발언
    node = ent.get('home')
    rep = [T for T, e in uni.items() if e.get('home') == node and ((radar.get('companies') or {}).get(T) or {}).get('status') == 'reported']
    if rep:
        tight = [T for T in rep if (((radar['companies'][T]).get('signal') or {}).get('short_supply'))]
        sc['bottleneck'] = 15 if tight else 0
        hit['bottleneck'] = tight
    # 최근 10
    dates = [d for a, b, k, d in links if b == t and a in top and d] + [((radar.get('companies') or {}).get(T) or {}).get('call_date') or '' for T in call_by_top]
    if own and ann:
        dates.append(ann['filed'])
    if dates:
        sc['recent'] = 10 if max(dates) >= recent_cut else 0
    elif top_10k:
        sc['recent'] = None  # TOP100 10-K 연결선 — 접수일을 공개 자료에서 모름
    elif any(v is not None for k, v in sc.items() if k != 'recent'):
        sc['recent'] = 0
    total = sum(v for v in sc.values() if v is not None)
    mx = sum(W[k] for k, v in sc.items() if v is not None)
    return {'ticker': t, 'name': ent.get('name'), 'node': node, 'group': ent.get('group'), 'gate': gate,
            'score': sc, 'total': total, 'max': mx, 'hits': {k: v for k, v in hit.items() if v},
            'annual': ({'form': ann['form'], 'filed': ann['filed']} if ann else None), 'note': note}


def judge(rows, prev, uni, asof):
    """유지·빼기·후보 판정 + 예외 + 상한 표시."""
    pm = {r['ticker']: r for r in (prev or {}).get('rows', [])}
    new_month = (prev or {}).get('asof', '')[:7] != asof[:7]
    top_per_node = {}
    for tk, e in uni.items():
        if e['group'] == 'top100' and e.get('home') and not e.get('private') and tk not in NO_CALL:
            top_per_node[e['home']] = top_per_node.get(e['home'], 0) + 1
    sample_used = {}
    for r in sorted(rows, key=lambda x: -x['total']):
        t, node = r['ticker'], r['node']
        low = pm.get(t, {}).get('low_months', 0)
        if r['total'] < LOW:
            low = low + 1 if new_month or t not in pm else low
        else:
            low = 0
        r['low_months'] = low
        g = r['gate']
        if r['group'] != 'core':
            v = '후보' if r['total'] >= CAND and g['mcap_ok'] is not False else '아님'
        elif g['mcap_ok'] is False:
            v = '빼기 후보(시총 100억$ 아래)'
        elif r['total'] >= LOW:
            v = '유지' + ('(60↑)' if r['total'] >= CAND else '')
        elif t in OFFSEASON:
            v = '유지(비시즌 선행)'
        elif 'SEC 없음' in ' '.join(r['note']):
            v = '유지(대리 지표)'
        elif top_per_node.get(node, 0) <= 2 and sample_used.get(node, 0) < 2:
            sample_used[node] = sample_used.get(node, 0) + 1
            v = '유지(표본 보강)'
        elif r['total'] + (100 - r['max']) >= LOW:
            v = '보류(자료 부족)'
        else:
            v = '빼기 후보' if low >= LOW_MONTHS else f'빼기 경고({low}달째)'
        r['verdict'] = v
    # 상한: 실 핵심 30 · 마디당 4 — 유지 판정 중 점수 낮은 쪽부터 over_cap
    keep = sorted([r for r in rows if r['group'] == 'core' and r['verdict'].startswith(('유지', '보류'))], key=lambda x: -x['total'])
    per, n = {}, 0
    for r in keep:
        per[r['node']] = per.get(r['node'], 0) + 1
        n += 1
        if per[r['node']] > NODE_CAP or n > CAP:
            r['over_cap'] = True
            per[r['node']] -= 1
            n -= 1
    return rows


def first_sunday(d):
    return d.weekday() == 6 and d.day <= 7


def selftest():
    pats = {'NVDA': [re.compile(r'(?<![A-Za-z])NVIDIA(?![A-Za-z])')], 'MSFT': [re.compile(r'(?<![A-Za-z])Microsoft(?![A-Za-z])')]}
    t = ('Item 1. Business Our largest customer is NVIDIA. We like Microsoft. Item 1A. Risk Factors A supplier risk: Microsoft may stop. '
         'Item 1. Business x Item 1A. Risk Factors y Item 7. Management z')
    h = tenk_hits(t, pats, 'X')
    assert 'NVDA' in h and 'MSFT' in h, h
    radar = {'companies': {'NVDA': {'status': 'reported', 'call_date': '2026-11-17', 'ko': '엔비디아', 'signal': {'short_supply': True},
                                    'links': [{'ticker': 'FN', 'line': '엔비디아 10-K가 파브리넷을 공급처로 적음'},
                                              {'ticker': 'VRT', 'line': '엔비디아 콜에서 버티브를 협력사로 언급'}]},
                           'MSFT': {'status': 'reported', 'call_date': '2026-10-28', 'claims': [{'text': '버티브 냉각 부족'}]}}}
    ko2t = {'엔비디아': 'NVDA', '파브리넷': 'FN', '버티브': 'VRT'}
    links = parse_links(radar, {'NVDA', 'MSFT'}, ko2t)
    assert ('NVDA', 'FN', '10k', None) in links and ('NVDA', 'VRT', 'call', '2026-11-17') in links, links
    uni = {'NVDA': {'group': 'top100', 'home': 'ai/chip'}, 'MSFT': {'group': 'top100', 'home': 'ai/cloud'},
           'VRT': {'group': 'core', 'home': 'ai/chip', 'name': '버티브'}, 'FN': {'group': 'core', 'home': 'ai/net', 'name': '파브리넷'}}

    class NoSec:
        fail, calls = [], 0
    ctx = {'asof': '2026-12-08', 'top': {'NVDA', 'MSFT'}, 'links': links, 'radar': radar, 'uni': uni, 'alias': {}, 'cik': {},
           'proxy': set(), 'sec': NoSec(), 'pats': pats, 'fund': {}, 'hub': '/nonexistent', 'ko': {'VRT': '버티브', 'FN': '파브리넷'}}
    v = score_one('VRT', uni['VRT'], ctx)
    assert v['score']['repeat'] == 20 and v['score']['bottleneck'] == 15 and v['score']['recent'] == 10 and v['score']['disclosure'] is None, v
    f = score_one('FN', uni['FN'], ctx)
    assert f['score']['disclosure'] == 35 and f['score']['bottleneck'] is None, f
    rows = judge([v, f], None, uni, '2026-12-08')
    assert rows[0]['verdict'].startswith(('유지', '보류')), rows
    assert first_sunday(D.date(2027, 1, 3)) and not first_sunday(D.date(2027, 1, 10))
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hub', default=HUB)
    ap.add_argument('--universe', default=os.path.join(HERE, 'universe.json'))
    ap.add_argument('--chains', default=os.path.join(HERE, 'chains.json'))
    ap.add_argument('--radar', default=None, help='레이더 radar.json(없으면 공개판 radar/index.html 안 자료)')
    ap.add_argument('--top100', default='https://seoks.app/top100/data/top100.json')
    ap.add_argument('--cache', default=os.path.join(os.environ.get('RUNNER_TMP', '/tmp'), 'radar_10k'))
    ap.add_argument('--out', default=os.path.join(HERE, 'candidates.json'))
    ap.add_argument('--asof', default=D.datetime.now(D.timezone(D.timedelta(hours=9))).date().isoformat())
    ap.add_argument('--only', default='')
    ap.add_argument('--no-sec', action='store_true')
    ap.add_argument('--first-sunday', action='store_true', help='그 달 첫 일요일이 아니면 아무것도 안 하고 끝(서버 작업용)')
    ap.add_argument('--after', default='', help='KST 이 시각(HH:MM) 전이면 끝 — 같은 작업의 아침 명부 갱신 때는 점수표를 돌리지 않게')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.first_sunday and not first_sunday(D.date.fromisoformat(a.asof)):
        print('첫 일요일 아님 — 건너뜀')
        return
    if a.after and D.datetime.now(D.timezone(D.timedelta(hours=9))).strftime('%H:%M') < a.after:
        print(f'{a.after} 전 — 건너뜀')
        return
    u = jl(a.universe, {})
    chains = jl(a.chains, {})
    alias = chains.get('alias') or {}
    uni = {e['ticker']: e for e in u.get('entries', [])}
    top = {t for t, e in uni.items() if e['group'] in ('top100', 'outside')}
    radar = pub_radar(a.hub, a.radar)
    # 공개 레이더는 옛 이름(alias)으로 들어온 티커가 있음 — 바꿔 읽음
    comp = {alias.get(k, k): v for k, v in (radar.get('companies') or {}).items()}
    for v in comp.values():
        for l in v.get('links') or []:
            l['ticker'] = alias.get(l['ticker'], l['ticker'])
    radar = dict(radar, companies=comp)
    ko = dict(chains.get('names') or {})
    ko.update({t: c.get('ko') for t, c in comp.items() if c.get('ko')})
    ko2t = {v: k for k, v in ko.items() if v}
    ko2t.update({k: alias.get(k, k) for k in list(alias) + list(uni)})
    links = parse_links(radar, top, ko2t)
    t100 = {}
    try:
        src = a.top100
        t100 = json.loads(urllib.request.urlopen(urllib.request.Request(src, headers={'User-Agent': 'SeoksRadar'}), timeout=60).read()) \
            if src.startswith('http') else jl(src, {})
    except Exception:
        t100 = {'rows': [{'t': t, 'n': (e.get('en') or ''), 'rank': e.get('rank')} for t, e in uni.items() if t in top]}
    pats = name_pats([r for r in t100.get('rows', []) if alias.get(r['t'], r['t']) in top], alias)
    cik = {k: v for k, v in (jl(os.path.join(a.hub, 'stock', 'data', 'fund', 'sec_cik.json'), {}) or {}).items()}
    cik.update(CIK_FIX)
    sec = Sec(a.cache, off=a.no_sec)
    proxy = {t for t in uni if re.search(r'\.(TW|KS|KQ|T|HK)$', t)}
    targets = [t for t, e in uni.items() if e['group'] == 'core' and not e.get('private')]
    # 명부 밖 새 이름: TOP100 연결선에 나온 상장사
    new = sorted({b for a_, b, k, d in links if a_ in top and b not in uni} | {l['ticker'] for c in comp.values() for l in (c.get('links') or []) if l['ticker'] not in uni})
    for t in new:
        uni.setdefault(t, {'ticker': t, 'name': ko.get(t, t), 'home': None, 'group': 'new'})
        if re.search(r'\.(TW|KS|KQ|T|HK)$', t):
            proxy.add(t)
    targets += new
    if a.only:
        targets = [t for t in targets if t in set(a.only.split(','))]
    need = [t for t in targets if t not in cik and t not in proxy]
    if need and not a.no_sec:
        try:
            ct = sec.get('https://www.sec.gov/files/company_tickers.json')
            m = {v['ticker'].upper(): v['cik_str'] for v in ct.values()}
            for t in need:
                if t in m:
                    cik[t] = m[t]
        except Exception:
            pass
    fund = jl(os.path.join(a.hub, 'stock', 'data', 'fund', 'US_STOCK.json'), {}) or {}
    ctx = {'asof': a.asof, 'top': top, 'links': links, 'radar': radar, 'uni': uni, 'alias': alias, 'cik': cik, 'proxy': proxy,
           'sec': sec, 'pats': pats, 'fund': fund, 'hub': a.hub, 'ko': ko}
    rows = []
    for t in targets:
        r = score_one(t, uni[t], ctx)
        rows.append(r)
        print(t, r['total'], '/', r['max'], r['score'], r['gate'].get('mcap_b'), ';'.join(r['note']), flush=True)
    prev = jl(a.out)
    judge(rows, prev, uni, a.asof)
    rows.sort(key=lambda r: (r['group'] != 'core', r['node'] or '', -r['total']))
    out = {'version': 1, 'asof': a.asof, 'owner': 'radar-candidates',
           'note': '체인 밖 회사 점수표(코드 chain_candidates.py, 토큰 0). 티커·마디·점수만 — 인용·녹취 문장 없음. null = 자료 없어 못 봄. 확정은 월간 협의체.',
           'rules': {'weights': W, 'candidate': CAND, 'drop_below': LOW, 'drop_months': LOW_MONTHS, 'cap': CAP, 'node_cap': NODE_CAP,
                     'mcap_min_usd': MCAP_MIN, 'offseason': OFFSEASON},
           'sources': {'radar_asof': radar.get('asof'), 'radar_built': radar.get('built_at'), 'universe_asof': u.get('asof'),
                       'links': len(links)},
           'sec': {'calls': sec.calls, 'failed': sec.fail, 'off': a.no_sec},
           'counts': {v: sum(1 for r in rows if r['verdict'] == v) for v in sorted({r['verdict'] for r in rows})},
           'rows': rows}
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('SEC 호출', sec.calls, '실패', sec.fail, '→', a.out)


if __name__ == '__main__':
    main()
