"""질문에서 종목과 의도(살까 / 팔까)를 읽는다. 모델을 부르지 않는다."""
import json
import os
import re

HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
JOSA = r'(?:은|는|이|가|을|를|도|만|의|랑|이랑|하고|으로|로|요|주식|주)?'
# 티커이기도 하지만 문장에서는 보통 다른 뜻으로 쓰는 말. $를 붙이면 티커로 읽는다.
COMMON = {'AI', 'ETF', 'PER', 'PBR', 'EPS', 'IT', 'CEO', 'CFO', 'GDP', 'CPI', 'PCE', 'PPI', 'FOMC', 'US', 'USA', 'OK', 'PB', 'A', 'IPO', 'ROE', 'HBM', 'GPU'}
HOLDER = re.compile(r'팔까|팔아|팔지|팔고|팔아야|매도|들고|갖고|가지고|보유|익절|손절|정리할|줄일까|물렸|홀딩|홀드')
ENTRY = re.compile(r'살까|사도|사야|살지|살만|살 만|사 ?말아|사요|매수|들어가|담을|담아|진입|추가|더 사')
# 한 앱만 묻는 말. 여러 갈래가 함께 나오면 종합 질문으로 본다.
ONLY = {'macro': re.compile(r'매크로|거시|경기|데드 ?캣|변곡점'),
        'technical': re.compile(r'차트|기술적|타점|이평선|지지선|저항선'),
        'fundamental': re.compile(r'펀더멘[털탈]|실적|어닝|이익률|성장성|밸류|저평가|고평가|PER|PBR', re.I)}
# 주식시장이 내려도 함께 내리지 않거나 거꾸로 가는 상품. 매크로 앱은 주식시장 이야기라 이들을 막지 않는다.
OTHER_ASSET = re.compile(r'국고채|국채|채권|회사채|금현물|골드|금 ?선물|달러선물|인버스|treasury|\bbond|\bgold\b|\bsilver\b|inverse|ultrashort|\bbear\b|\bshort\b(?! ?term)', re.I)
OTHER_TICKERS = {'TLT', 'IEF', 'SHY', 'BIL', 'SGOV', 'AGG', 'BND', 'LQD', 'TMF', 'GLD', 'IAU', 'SLV', 'SH', 'SDS', 'PSQ', 'SQQQ', 'SPXU', 'SPXS', 'SOXS', 'TZA', 'UVXY', 'VXX', 'UUP'}
# 종목을 대지 않고 "지금 뭐 사?"처럼 순위를 묻는 말
LIST = re.compile(r'뭐|뭘|무엇|무얼|어떤 ?(?:걸|거|것|종목|주식|회사|기업)|어느 ?(?:종목|주식|회사|기업)|살 ?만한|순서|순위|추천|목록|리스트|점수')
SETS = {'ndx100': re.compile(r'(?:나스닥|NASDAQ|QQQ) ?(?:100)?', re.I), 'sp500': re.compile(r'(?:S&P|에스앤피|SP) ?500|S&P|에스앤피', re.I), 'top50': re.compile(r'(?:시총|시가총액) ?(?:상위)? ?(?:50위?)?|대형주')}
MARKET = re.compile(r'시장|장세|미국 ?주식|증시|나스닥|S&P|에스앤피|지수|미장|미국장|주식 ?비중|현금 ?비중', re.I)


class Universe:
    def __init__(self, names, etfs=()):
        """names: [(티커, [이름, ...])]"""
        self.tickers, self.by_name, self.etfs = {}, {}, set(etfs)
        for t, ns in names:
            ns = [n for n in ns if n]
            self.tickers.setdefault(t, ns[0] if ns else t)
            for n in ns:
                if len(n) >= 2 and re.search(r'[가-힣 ]', n):   # 한 낱말 영문은 티커 쪽에서 읽는다
                    self.by_name.setdefault(n.lower(), t)
        self.sorted_names = sorted(self.by_name, key=len, reverse=True)

    @classmethod
    def load(cls, hub=HUB):
        def read(*p):
            with open(os.path.join(hub, *p), encoding='utf-8') as f:
                return json.load(f)
        # 앞의 목록이 이긴다: 이름과 별명이 잘 갖춰진 것부터
        names, etfs = [], set()
        for x in read('stock', 'data', 'universe.json')['items']:
            if x['t'] in ('stock', 'etf'):
                names.append((x['y'], [x['n'], *x.get('al', [])]))
                if x['t'] == 'etf':
                    etfs.add(x['y'])
        u = read('core', 'data', 'companies', 'us_profile.json')
        c = {k: i for i, k in enumerate(u['cols'])}
        for r in u['rows']:
            if r[c['t']]:
                names.append((r[c['t']], [r[c['name_ko']], r[c['name']]]))
                if r[c['etf']]:
                    etfs.add(r[c['t']])
        k = read('core', 'data', 'kr_universe.json')
        c = {x: i for i, x in enumerate(k['cols'])}
        names += [(f"{r[c['k']]}.{r[c['m']]}", [r[c['n']]]) for r in k['rows'] if not r[c['del']]]
        uni = cls(names, etfs)
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'aliases.json'), encoding='utf-8') as f:
            uni.add_aliases(json.load(f))
        return uni

    def add_aliases(self, aliases):
        """사람들이 부르는 이름. 목록에 없는 티커는 넣지 않는다."""
        self.by_name.update({n.lower(): t for n, t in aliases.items() if t in self.tickers})
        self.sorted_names = sorted(self.by_name, key=len, reverse=True)

    def subject(self, t):
        s = {'type': 'etf' if t in self.etfs else 'stock', 'ticker': t, 'name': self.tickers.get(t, t)}
        if s['type'] == 'etf' and (t in OTHER_TICKERS or OTHER_ASSET.search(s['name'])) and '혼합' not in s['name']:
            s['stock_market'] = False
        return s

    def find(self, text):
        """나온 순서대로 티커 목록."""
        hits, rest = [], text
        for m in re.finditer(r'\$([A-Za-z]{1,5}(?:[.\-][A-Za-z])?)', text):
            t = m.group(1).upper()
            if t in self.tickers:
                hits.append((m.start(), t))
        rest = re.sub(r'\$[A-Za-z.\-]+', lambda m: ' ' * len(m.group()), rest)
        low = rest.lower()
        for n in self.sorted_names:
            if n not in low:
                continue
            for m in re.finditer(rf'(?<![가-힣a-z0-9]){re.escape(n)}{JOSA}(?![가-힣a-z0-9])', low):
                hits.append((m.start(), self.by_name[n]))
                low = low[:m.start()] + ' ' * (m.end() - m.start()) + low[m.end():]
        for m in re.finditer(r'(?<![A-Za-z0-9])([A-Za-z]{1,5}(?:[.\-][A-Za-z])?)(?![A-Za-z0-9])', low):
            raw = rest[m.start():m.end()]
            t = raw.upper().replace('.', '-')
            t = t if t in self.tickers else raw.upper()
            if t in self.tickers and t not in COMMON and (raw.isupper() or len(raw) >= 3):
                hits.append((m.start(), t))
        for m in re.finditer(r'(?<!\d)(\d{6})(?!\d)', low):
            for t in (m.group(1) + '.KS', m.group(1) + '.KQ'):
                if t in self.tickers:
                    hits.append((m.start(), t))
        out = []
        for _, t in sorted(hits):
            if t not in out:
                out.append(t)
        return out


def kinds(text):
    h, e = bool(HOLDER.search(text)), bool(ENTRY.search(text))
    if h and not e:
        return ['holder']
    if e and not h:
        return ['entry']
    return ['entry', 'holder']


def only(text):
    hits = [k for k, rx in ONLY.items() if rx.search(text)]
    return hits[0] if len(hits) == 1 else None


MARKET_SUBJECT = {'type': 'market', 'ticker': '^GSPC', 'name': '미국 주식시장'}


def parse(text, uni, limit=3):
    """→ {subjects, kinds, extra(잘린 수), only(한 앱만 물었으면 그 이름)}. 무엇을 묻는지 모르면 subjects가 비어 있다."""
    ts, one = uni.find(text), only(text)
    if ts and LIST.search(text):      # "나스닥100에서 뭐 사?"의 나스닥은 QQQ가 아니라 고를 범위다
        rest = text
        for rx in SETS.values():
            rest = rx.sub(' ', rest)
        ts = uni.find(rest) if rest != text else ts
    if not ts and one != 'macro' and LIST.search(text):
        side = 'sell' if kinds(text) == ['holder'] else 'buy'
        return {'subjects': [], 'kinds': kinds(text), 'extra': 0, 'only': one, 'list': side, 'set': next((k for k, rx in SETS.items() if rx.search(text)), None)}
    if one == 'macro' or (not ts and one is None and MARKET.search(text)):
        return {'subjects': [MARKET_SUBJECT], 'kinds': kinds(text), 'extra': 0, 'only': 'macro'}
    if ts:
        return {'subjects': [uni.subject(t) for t in ts[:limit]], 'kinds': kinds(text), 'extra': max(0, len(ts) - limit), 'only': one}
    return {'subjects': [], 'kinds': kinds(text), 'extra': 0, 'only': one}
