#!/usr/bin/env python3
"""지수 변경 수집기 — S&P 500·Nasdaq-100·다우·S&P 400/600·러셀 편입·편출·정기 변경 발표 (2026-12-12 전략실).

석스님 12/12 15:58: "이번에 나스닥 편입 종목 발표되었는데 그런 거 놓치면 안 됨. 지수 변경 이런 건 무조건 실어 줘야 함 — 중요한 부분이라."
그 전까지 체계 어디에도 지수 편입·편출을 모으는 곳이 없었다. 이 파일 하나가 공개 RSS(키 없음, 표준 라이브러리만)를 읽어
허브 `core/data/index_changes.json`에 최근 4일 발표만 남긴다. 브리프는 그 판 기준 36시간 안 발표를 핫이슈에 반드시 싣는다
(`core/brief/RUN-front.md` 맨 위 상자 · `brief_select.py` 후보 끼워 넣기 · `checks.py` '지수 변경 빠짐').

    python3 core/data/index_watch.py run --hub .      # 서버 작업 index-watch(06:20·07:40·12:40·21:40 KST)
    python3 core/data/index_watch.py selftest         # 네트워크 없이 RSS 견본으로

원천: Google News RSS 검색(질의 여럿, when:4d) + PR Newswire 금융 RSS(S&P 다우존스 지수 보도자료가 여기로 나옴).
GlobeNewswire(나스닥 보도자료) RSS는 12/12 작업 공간에서 403 — 시도는 하고 실패는 status에만 적는다(나스닥 발표는 Google 질의로 잡힘).
칸: {id, index(대표 지수), indexes[], tier(major|minor), kind(편입·편출·편입·편출·정기 변경·비중 조정·전망 — 전망은 발표가 아니라 필수 자리 없음), title, link, src, pub(KST ISO), tickers[]}.
티커는 제목·요약의 '(Nasdaq: XXX)'·'(NYSE: XXX)' 꼴만 — 회사 이름으로 추정하지 않는다.
지수 이름 + 변경 낱말(join·add·remove·reconstitution…)이 함께 있는 제목만 받는다('S&P 500 오늘 마감' 같은 시황 기사는 버림).
실패해도 다른 작업을 막지 않게: 원천마다 오류는 status 칸에 적고, 하나라도 읽었으면 끝 상태 0. 모두 실패하면 옛 items를 지우지 않고 끝 상태 1.
"""
import argparse
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..'))
KST = dt.timezone(dt.timedelta(hours=9))
OUT_REL = os.path.join('core', 'data', 'index_changes.json')
VER = 1
KEEP_H = 96          # 최근 4일 발표만
SEEN_DAYS = 60       # 같은 지수·같은 회사 쌍을 이만큼 기억 — 재게시 기사를 새 발표로 세지 않음(12/19 ②, 편지 20261217-0815)
MAX_ITEMS = 60
UA = 'Mozilla/5.0 (compatible; seoks-index-watch/1.0)'

GN = 'https://news.google.com/rss/search?'
QUERIES = [
    '"set to join S&P 500"',
    '"S&P 500" index changes',
    '"join the S&P 500"',
    '"Nasdaq-100" annual reconstitution',
    '"added to the Nasdaq-100"',
    '"join the Nasdaq-100"',
    '"Dow Jones Industrial Average" change join replace',
    'Russell reconstitution',
    '"S&P MidCap 400" "S&P SmallCap 600" join',
    '"S&P Dow Jones Indices" site:prnewswire.com',
    'Nasdaq-100 site:globenewswire.com',
]
FEEDS = [
    ('PR Newswire', 'https://www.prnewswire.com/rss/financial-services-latest-news/financial-services-latest-news-list.rss'),
    ('GlobeNewswire', 'https://www.globenewswire.com/RssFeed/subjectcode/27-Index%20Changes/feedTitle/GlobeNewswire%20-%20Index%20Changes'),
]

# 지수 이름 — 앞쪽이 대표(제목에 여럿이면 앞쪽 것이 index). alias는 브리프 검사(checks.py)가 판 글에서 찾는 이름.
INDEXES = [
    ('S&P 500', 'major', r'S\s?&\s?P\s?500(?!\s*(?:futures|e-mini))|S&amp;P\s?500',
     ['S&P 500', 'S&P500', 'S&P 500 지수', '에스앤피500', 'S&P 500에']),
    ('Nasdaq-100', 'major', r'Nasdaq[\s-]?100|\bNDX\b',
     ['Nasdaq-100', 'Nasdaq 100', '나스닥100', '나스닥 100', '나스닥-100', 'NDX']),
    ('Dow Jones Industrial Average', 'major', r'Dow Jones Industrial Average|\bDJIA\b|\bthe Dow\b|\bDow\b',
     ['Dow Jones', '다우존스 산업', '다우 지수', '다우지수', '다우 산업', '다우30', '다우 30', 'DJIA']),
    ('S&P MidCap 400', 'minor', r'S&P\s?(?:MidCap\s?)?400',
     ['S&P MidCap 400', 'S&P 400', 'S&P400', '미드캡 400', '미드캡400']),
    ('S&P SmallCap 600', 'minor', r'S&P\s?(?:SmallCap\s?)?600',
     ['S&P SmallCap 600', 'S&P 600', 'S&P600', '스몰캡 600', '스몰캡600']),
    ('Russell', 'minor', r'\bRussell\s?(?:1000|2000|3000|Indexes|Indices|index|reconstitution|reconstitutions|US Indexes)\b|\bRussell\b(?=.*\breconstitut)',
     ['Russell', '러셀']),
]
INDEX_RE = [(n, t, re.compile(p, re.I), al) for n, t, p, al in INDEXES]
ALIASES = {n: al for n, _, _, al in INDEXES}

# 변경 낱말 — 하나라도 있어야 받음
K_REBAL = re.compile(r'reconstitut|rebalanc|reshuffl|annual (?:reset|review|update)|quarterly (?:review|rebalance)|index changes|'
                     r'changes to the|constituent (?:change|adjust)|semi-annual', re.I)
K_WEIGHT = re.compile(r'special rebalance|re-?weight|weighting|capping|share change|float adjust|weight (?:cap|change)', re.I)
K_ADD = re.compile(r'\bset to join\b|\bto join\b|\bjoins?\b|\bjoining\b|\bwill join\b|\badded to\b|\badds?\b|\bto enter\b|\benters?\b|'
                   r'\binclusion\b|\bto replace\b|\breplaces?\b|\bwins?\b.*\bentry\b|\bmove (?:up )?(?:from|to)\b|\bto move\b|\bsecures?\b.*\bseat\b', re.I)
K_DEL = re.compile(r'\bremoved?\b|\bto leave\b|\bleaves?\b|\bremoves\b|\bdropped\b|\bdrops? (?:out|from|off)\b|\bto drop\b|\bexits?\b|\bdeleted?\b|\bdeletion\b|\bto be replaced\b|\bkicked\b|\bgets the boot\b|\bout of\b', re.I)
# 시황·차트·선물 기사 — 지수 이름이 있어도 버림
NOISE = re.compile(r'charts?, data and news|stock market today|futures overview|\bfutures\b|closing bell|options\b|'
                   r'weekly recap|week in review|'   # 지난 한 주 정리는 새 발표가 아니다(12/29: 12/11에 발표돼 세 판이 다룬 킴벌리클라크 편입이 다시 잡힘)
                   r'real returns|price vs\.|in focus|heading into|mixed at close|interactive stock chart|\bETF\b.*\bflows?\b|'
                   r'\bwhale\b|unrealized|\bshort\b|'
                   # 12/19 O-hq-편지묶음-1219 ②(편지 20261217-0815): 'Dow Jones: Nvidia Leads 786-Point Drop …' 같은 시황 기사를 편출로 잡던 것
                   r'\b\d[\d,.]*[- ]points?\b|\bpoint (?:drop|gain|rally|loss)\b|\bweighs? on\b|\bsell-?off\b|\brall(?:y|ies)\b|\bslides?\b|\bslumps?\b|\btumbles?\b', re.I)
# 산식·선정 기준을 바꾼 소식은 종목 편입이 아니다(12/28: 'S&P 500 Value index adds free cash flow … to its criteria'가 S&P 500 편입으로 잡혀 잠금을 막음)
RULE_NEWS = re.compile(r'\bindex (?:adds?|drops?|removes?|changes?|revises?|updates?)\b[^:;]*\b(?:criteria|methodology)\b', re.I)
TICK_RE = re.compile(r'\(\s*(?:NASDAQ|Nasdaq|NasdaqGS|NasdaqGM|NasdaqCM|Nasdaq\s?GS|Nasdaq\s?GM|Nasdaq\s?CM|NYSE|NYSE\s?American|NYSE\s?Arca|NYSEAmerican)'
                     r'\s*:\s*([A-Z][A-Z0-9]{0,5}(?:[.\-][A-Z])?)\s*\)')

# 전망 글(12/23, 편지 20261222-0745 ③: 'Prediction: Nike Will Get Removed From the Dow in 2027 …' 칼럼이 다우 편입·편출로 잡혀 필수 자리가 생김)
# 발표가 아니라 예측이면 kind '전망' — 목록에는 남기되 브리프 필수 자리(for_edition)·재게시 기억(seen)에는 넣지 않는다.
FORE_LEAD = re.compile(r'^\W*(?:prediction|predicting|my prediction)\b|^\W*(?:will|could|might|should|is|are)\b[^:;]*\?', re.I)
FORE_WEAK = re.compile(r"\b(?:could|might|may|should|likely to|poised to|next to|candidates? to|contenders? to|who will|which stocks? will)\s+"
                       r"(?:(?:soon|also|next|finally|eventually|even|be|get|not)\s+){0,3}"
                       r"(?:join|enter|replace|added|add|removed|remove|leave|dropped|drop|exit|deleted|included|move|kicked|the boot)\w*", re.I)
# 확정 발표 기사가 뒤에 전망을 덧붙인 것('A Set to Join S&P 500; B could be added next')은 전망 부분을 떼고도 변경 낱말이 남아 그대로 발표로 본다.


def is_forecast(title, src=''):
    t = title or ''
    if src in ('PR Newswire', 'GlobeNewswire'):   # 보도자료는 발표
        return False
    if FORE_LEAD.search(t):
        return True
    return bool(FORE_WEAK.search(t)) and kind_of(FORE_WEAK.sub(' ', t)) is None


CALLS = {}


def now_kst():
    return dt.datetime.now(KST)


def _ctx():
    for p in (os.environ.get('SSL_CERT_FILE'), '/root/.ccr/ca-bundle.crt'):
        if p and os.path.exists(p):
            return ssl.create_default_context(cafile=p)
    return ssl.create_default_context()


def fetch(url, src, timeout=25, tries=2):
    last = None
    for k in range(tries):
        CALLS[src] = CALLS.get(src, 0) + 1
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/rss+xml, application/xml, text/xml'})
            with urllib.request.urlopen(req, timeout=timeout, context=_ctx()) as r:
                return r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            last = f'HTTP {e.code}'
            if e.code not in (429, 500, 502, 503, 504):
                break
        except Exception as e:  # noqa: BLE001 — 연결·시간 초과
            last = type(e).__name__
        time.sleep(1.5 * (k + 1))
    raise RuntimeError(f'{src} 실패: {last}')


def gn_url(q):
    return GN + urllib.parse.urlencode({'q': f'{q} when:4d', 'hl': 'en-US', 'gl': 'US', 'ceid': 'US:en'})


def _text(el, tag):
    x = el.find(tag)
    return (x.text or '') if x is not None else ''


def strip_tags(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))).strip()


def parse_rss(xml_text, default_src):
    """RSS 2.0 → [{title, link, pub(datetime UTC), src, desc}]. Google News 제목 끝 ' - 매체'는 떼고 src로."""
    try:
        root = ET.fromstring(xml_text.encode('utf-8') if isinstance(xml_text, str) else xml_text)
    except ET.ParseError:
        return []
    out = []
    for it in root.iter('item'):
        title = html.unescape(_text(it, 'title')).strip()
        src_el = it.find('source')
        src = (src_el.text or '').strip() if src_el is not None and src_el.text else default_src
        if src_el is not None and title.endswith(' - ' + src):
            title = title[: -len(' - ' + src)].strip()
        pub = None
        p = _text(it, 'pubDate')
        if p:
            try:
                pub = email.utils.parsedate_to_datetime(p)
                if pub.tzinfo is None:
                    pub = pub.replace(tzinfo=dt.timezone.utc)
            except (TypeError, ValueError):
                pub = None
        out.append({'title': title, 'link': _text(it, 'link').strip(), 'pub': pub, 'src': src,
                    'desc': strip_tags(_text(it, 'description'))})
    return out


def norm_title(t):
    t = re.sub(r'\s+[-–|]\s+[^-–|]{2,40}$', '', t or '')   # 남은 ' - 매체' 꼬리
    t = t.lower().replace('&amp;', '&').replace('®', '')
    t = re.sub(r'nasdaq[\s-]?100', 'nasdaq100', t)
    t = re.sub(r's\s?&\s?p\s?(\d{3})', r'sp\1', t)
    return re.sub(r'[^0-9a-z가-힣]+', '', t)


def indexes_of(text):
    found = []
    for n, tier, rx, _ in INDEX_RE:
        if rx.search(text):
            found.append((n, tier))
    # 'S&P 500'과 'S&P 400/600'이 함께면 둘 다, 'Dow'는 'S&P Dow Jones Indices'(회사 이름)만 걸렸으면 뺌
    if any(n == 'Dow Jones Industrial Average' for n, _ in found):
        rest = re.sub(r'S&P Dow Jones Indices', '', text, flags=re.I)
        if not INDEX_RE[2][2].search(rest):
            found = [x for x in found if x[0] != 'Dow Jones Industrial Average']
    return found


def kind_of(text):
    if K_WEIGHT.search(text):
        return '비중 조정'
    if K_REBAL.search(text):
        return '정기 변경'
    a, d = bool(K_ADD.search(text)), bool(K_DEL.search(text))
    if a and d:
        return '편입·편출'
    if a:
        return '편입'
    if d:
        return '편출'
    return None


def tickers_of(*texts):
    out = []
    for t in texts:
        for m in TICK_RE.finditer(t or ''):
            s = m.group(1)
            if s not in out:
                out.append(s)
    return out


def classify(raw):
    """한 항목 → 받을 칸 dict 또는 None(지수 변경 아님)."""
    title = raw.get('title') or ''
    if not title or NOISE.search(title) or RULE_NEWS.search(title):
        return None
    idx = indexes_of(title)
    kind = kind_of(title)
    if not idx or not kind:
        return None
    if is_forecast(title, raw.get('src') or ''):
        kind = '전망'
    pub = raw.get('pub')
    pub_s = pub.astimezone(KST).isoformat(timespec='minutes') if pub else None
    nt = norm_title(title)
    return {'id': 'ix:' + hashlib.sha1(nt.encode('utf-8')).hexdigest()[:12], 'index': idx[0][0], 'indexes': [n for n, _ in idx],
            'tier': 'major' if any(t == 'major' for _, t in idx) else 'minor', 'kind': kind, 'title': title,
            'link': raw.get('link') or '', 'src': raw.get('src') or '', 'pub': pub_s,
            'tickers': tickers_of(title, raw.get('desc'))}


def collect(raws, now=None, keep_h=KEEP_H):
    """여러 원천의 raw 항목 → 중복(정규화 제목) 뺀 최근 keep_h시간 지수 변경 목록(새것 먼저)."""
    now = now or now_kst()
    cut = now - dt.timedelta(hours=keep_h)
    by = {}
    for r in raws:
        pub = r.get('pub')
        if pub is None or pub < cut or pub > now + dt.timedelta(hours=1):
            continue
        x = classify(r)
        if not x:
            continue
        k = x['id']
        if k in by:   # 같은 제목 — 티커는 합치고, 보도자료(PR Newswire·GlobeNewswire) 링크를 앞세움
            old = by[k]
            old['tickers'] += [t for t in x['tickers'] if t not in old['tickers']]
            if x['src'] in ('PR Newswire', 'GlobeNewswire') and old['src'] not in ('PR Newswire', 'GlobeNewswire'):
                old.update(link=x['link'], src=x['src'])
            if x['pub'] and (not old['pub'] or x['pub'] < old['pub']):
                old['pub'] = x['pub']   # 첫 보도 시각
            continue
        by[k] = x
    items = sorted(by.values(), key=lambda x: x['pub'] or '', reverse=True)
    return items[:MAX_ITEMS]


def jload(p, default=None):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return default


# ── 브리프가 쓰는 판 기준 묶음(brief_select.py·checks.py가 파일 경로로 불러 씀) ──
ED_HM = (8, 30)       # 판 기준 시각 = 판 날짜 08:30 KST(공개)
WINDOW_H = 36         # 그 판 기준 최근 36시간 발표만 '반드시 싣기'
PRESS = ('PR Newswire', 'GlobeNewswire', 'Nasdaq', 'S&P Dow Jones Indices', 'FTSE Russell')
TIER_ORDER = {'major': 0, 'minor': 1}
CHANGE_WORDS = re.compile(r'편입|편출|제외|빠지|빠진|빠졌|퇴출|교체|합류|들어가|들어간|들어온|정기\s?변경|재조정|리밸런싱|재구성|구성\s?종목|'
                          r'신규\s?종목|새로\s?들|join|added|removed|reconstitut|rebalanc|reshuffl', re.I)


def _key(s):
    return re.sub(r'[\s\-‐–·]+', '', str(s or '')).lower()


def edition_ref(ed):
    d = dt.date.fromisoformat(str(ed)[:10])
    return dt.datetime(d.year, d.month, d.day, ED_HM[0], ED_HM[1], tzinfo=KST)


def for_edition(ed, path=None, doc=None, hours=WINDOW_H):
    """판 날짜 → 그 판 기준 최근 hours시간 지수 변경을 지수별로 묶음
    [{index, tier, kinds[], n, tickers[], aliases[], rep{title, link, src, pub, kind}, ids[]}] (major 먼저, 새것 먼저). 파일이 없거나 판 날짜가 없으면 []."""
    if not ed:
        return []
    if doc is None:
        doc = jload(path or os.path.join(HUB, OUT_REL), {}) or {}
    ref = edition_ref(ed)
    lo = ref - dt.timedelta(hours=hours)
    groups = {}
    for x in doc.get('items') or []:
        if x.get('kind') == '전망' or RULE_NEWS.search(x.get('title') or '') or is_forecast(x.get('title'), x.get('src') or ''):   # 예측 글은 필수 자리를 만들지 않음(옛 파일의 항목도)
            continue
        try:
            pub = dt.datetime.fromisoformat(x.get('pub'))
        except (TypeError, ValueError):
            continue
        if not (lo <= pub <= ref):
            continue
        g = groups.setdefault(x.get('index'), {'index': x.get('index'), 'tier': x.get('tier') or 'minor', 'kinds': [], 'n': 0,
                                               'tickers': [], 'aliases': list(ALIASES.get(x.get('index'), [x.get('index')])), 'items': []})
        g['n'] += 1
        g['items'].append(x)
        if x.get('kind') and x['kind'] not in g['kinds']:
            g['kinds'].append(x['kind'])
        g['tickers'] += [t for t in x.get('tickers') or [] if t not in g['tickers']]
        if x.get('tier') == 'major':
            g['tier'] = 'major'
    out = []
    for g in groups.values():
        its = g.pop('items')
        rep = sorted(its, key=lambda x: (x.get('src') not in PRESS, x.get('pub') or ''))[0]   # 보도자료 먼저, 그다음 첫 보도
        g['rep'] = {k: rep.get(k) for k in ('title', 'link', 'src', 'pub', 'kind')}
        g['ids'] = [x.get('id') for x in its]
        g['last'] = max(x.get('pub') or '' for x in its)
        out.append(g)
    out.sort(key=lambda g: (TIER_ORDER.get(g['tier'], 2), -dt.datetime.fromisoformat(g['last']).timestamp()))
    return out


def mentions(group, text):
    """판 글(text)이 이 지수 변경을 다뤘나 — 티커가 있거나, 지수 이름과 변경 낱말이 같은 글에 함께 있으면 참.
    (지수 이름만으로는 안 됨 — 'S&P 500이 1% 올랐다' 같은 시황 줄이 매 판 있어서)"""
    t = str(text or '')
    if any(re.search(rf'(?<![A-Za-z]){re.escape(s)}(?![A-Za-z])', t) for s in group.get('tickers') or []):
        return True
    k = _key(t)
    return any(_key(a) in k for a in group.get('aliases') or []) and bool(CHANGE_WORDS.search(t))


SIG_STOP = {'the', 'and', 'for', 'set', 'join', 'joins', 'joining', 'replace', 'replaces', 'index', 'indices', 'indexes', 'inc', 'corp',
            'corporation', 'company', 'holdings', 'group', 'industries', 'technologies', 'will', 'into', 'from', 'with', 'move', 'moves',
            'others', 'other', 'removed', 'added', 'stock', 'shares', 'announces', 'change', 'changes', 'midcap', 'smallcap', 'dow',
            'jones', 'nasdaq', 'russell', 'average', 'industrial', 'enter', 'leave', 'out', 'stocks'}


def sig_of(x):
    """같은 발표인지 볼 열쇠 — 지수 이름을 뺀 제목의 회사 낱말(대문자로 시작, 3자 이상) + 티커."""
    t = x.get('title') or ''
    for _, _, rx, _ in INDEX_RE:
        t = rx.sub(' ', t)
    w = {m.lower() for m in re.findall(r"\b[A-Z][A-Za-z&'.-]{2,}", t)} - SIG_STOP
    return sorted(w | {'$' + k for k in (x.get('tickers') or [])})


def mark_reruns(items, prev_seen, now):
    """지난 SEEN_DAYS 안에 같은 지수·같은 회사(낱말 2개 이상 또는 티커 1개 이상 겹침)를 이미 본 항목은 재게시 —
    pub을 처음 본 시각으로 되돌리고 rerun_of를 단다(판 36시간 창 밖으로). → (items, 새 seen 목록)"""
    cut = (now - dt.timedelta(days=SEEN_DAYS)).isoformat(timespec='minutes')
    fore = {x['id'] for x in items if x.get('kind') == '전망'}   # 예측 글을 기억하면 뒤에 난 진짜 발표가 '재게시'로 밀려난다
    seen = [e for e in (prev_seen or []) if (e.get('pub') or '') >= cut and e.get('id') not in fore]
    for x in sorted(items, key=lambda y: y.get('pub') or ''):
        if x['id'] in fore:
            continue
        sg = set(sig_of(x))
        hit = None
        for e in seen:
            if e.get('id') == x['id'] or e.get('index') != x['index']:
                continue
            same = sg & set(e.get('sig') or [])
            if (len(same) >= 2 or any(k.startswith('$') for k in same)) and (e.get('pub') or '') < (x.get('pub') or ''):
                hit = e
                break
        if hit and (dt.datetime.fromisoformat(x['pub']) - dt.datetime.fromisoformat(hit['pub'])).total_seconds() > 36 * 3600:
            x.update(rerun_of=hit['id'], pub_seen=x['pub'], pub=hit['pub'])
        elif not any(e.get('id') == x['id'] for e in seen):
            seen.append({'id': x['id'], 'index': x['index'], 'sig': sorted(sg), 'pub': x.get('pub')})
    return items, seen[-600:]


def run(hub):
    raws, status = [], {}
    for q in QUERIES:
        try:
            got = parse_rss(fetch(gn_url(q), 'google'), 'Google News')
            raws += got
            status[f'gn:{q}'] = len(got)
        except Exception as e:  # noqa: BLE001
            status[f'gn:{q}'] = str(e)[:80]
    for name, url in FEEDS:
        try:
            got = parse_rss(fetch(url, name), name)
            raws += got
            status[name] = len(got)
        except Exception as e:  # noqa: BLE001
            status[name] = str(e)[:80]
    ok_src = sum(1 for v in status.values() if isinstance(v, int))
    p = os.path.join(hub, OUT_REL)
    now = now_kst()
    if not ok_src:   # 모두 실패 — 옛 목록을 지우지 않음
        old = jload(p, {}) or {}
        old['status'] = {'at': now.isoformat(timespec='minutes'), 'ok': False, 'src': status}
        save(p, old)
        print('지수 변경: 원천 모두 실패', json.dumps(status, ensure_ascii=False))
        return 1
    items = collect(raws, now)
    items, seen = mark_reruns(items, (jload(p, {}) or {}).get('seen'), now)
    doc = {'v': VER, 'made': now.isoformat(timespec='minutes'),
           '_설명': '지수 편입·편출·정기 변경 발표(최근 4일) — core/data/index_watch.py(서버 index-watch). 브리프는 그 판 기준 36시간 안 발표를 '
                    '핫이슈에 반드시 싣는다(RUN-front 맨 위 상자·checks.py index_check). tickers는 (Nasdaq: X)·(NYSE: X) 꼴만.',
           'items': items, 'seen': seen,
           'status': {'at': now.isoformat(timespec='minutes'), 'ok': True, 'raw': len(raws), 'calls': dict(CALLS), 'src': status}}
    save(p, doc)
    print(f'지수 변경 {len(items)}건(원 {len(raws)}건, 원천 {ok_src}/{len(status)})')
    for x in items[:12]:
        print(' ', x['pub'], x['index'], x['kind'], x['title'][:90], x['tickers'] or '')
    return 0


def save(p, doc):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


# ── 시험(네트워크 없음) ──
SAMPLE_GN = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>t</title>
<item><title>Nasdaq Announces 2026 Nasdaq-100 Index Reconstitution; Anthropic, General Motors, Hilton to Join Index - GlobeNewswire</title>
<link>https://news.google.com/rss/articles/A1</link><pubDate>Sat, 12 Dec 2026 01:10:00 GMT</pubDate>
<description>&lt;a href="x"&gt;Nasdaq Announces ... (Nasdaq: NDAQ)&lt;/a&gt;</description><source url="https://www.globenewswire.com">GlobeNewswire</source></item>
<item><title>Nasdaq Announces 2026 Nasdaq-100 Index Reconstitution; Anthropic, General Motors, Hilton to Join Index - Yahoo Finance</title>
<link>https://news.google.com/rss/articles/A2</link><pubDate>Sat, 12 Dec 2026 01:30:00 GMT</pubDate><description>x</description><source url="https://finance.yahoo.com">Yahoo Finance</source></item>
<item><title>Anthropic to Enter Nasdaq 100, CoreWeave Exit in Index Reshuffle - Bloomberg</title>
<link>https://news.google.com/rss/articles/B</link><pubDate>Sat, 12 Dec 2026 01:43:00 GMT</pubDate><description>x</description><source url="https://www.bloomberg.com">Bloomberg</source></item>
<item><title>Stock Market Today: Dow, S&amp;P 500, and Nasdaq in Focus Heading Into Noon Trading - 24/7 Wall St.</title>
<link>https://news.google.com/rss/articles/C</link><pubDate>Fri, 11 Dec 2026 16:48:00 GMT</pubDate><description>x</description><source url="https://247wallst.com">24/7 Wall St.</source></item>
<item><title>S&amp;P 400 (^SP400) charts, data and news - Yahoo Finance UK</title>
<link>https://news.google.com/rss/articles/D</link><pubDate>Fri, 11 Dec 2026 10:35:00 GMT</pubDate><description>x</description><source url="https://uk.finance.yahoo.com">Yahoo Finance UK</source></item>
<item><title>S&amp;P Dow Jones Indices and Kalshi Launch First Indices Based on Kalshi Event Contracts - PR Newswire</title>
<link>https://news.google.com/rss/articles/E</link><pubDate>Tue, 08 Dec 2026 15:00:00 GMT</pubDate><description>x</description><source url="https://www.prnewswire.com">PR Newswire</source></item>
<item><title>ETH Short Shows $24.86 Million in Unrealized Gains as Whale Adds $26.3 Million Nasdaq 100 Short - TradingView</title>
<link>https://news.google.com/rss/articles/H</link><pubDate>Sat, 12 Dec 2026 01:23:00 GMT</pubDate><description>x</description><source url="https://www.tradingview.com">TradingView</source></item>
<item><title>Old Co Set to Join S&amp;P 500 - Reuters</title>
<link>https://news.google.com/rss/articles/F</link><pubDate>Fri, 04 Dec 2026 22:00:00 GMT</pubDate><description>x</description><source url="https://www.reuters.com">Reuters</source></item>
<item><title>Whirlpool stock to move from S&amp;P MidCap 400 to SmallCap 600 - ad-hoc-news.de</title>
<link>https://news.google.com/rss/articles/G</link><pubDate>Thu, 10 Dec 2026 12:31:00 GMT</pubDate><description>x</description><source url="https://ad-hoc-news.de">ad-hoc-news.de</source></item>
</channel></rss>"""
SAMPLE_PR = """<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>PR</title>
<item><title>Perimeter Group Set to Join S&amp;P SmallCap 600</title><link>https://www.prnewswire.com/news-releases/perimeter-1.html</link>
<pubDate>Fri, 11 Dec 2026 23:13:00 +0000</pubDate><description><![CDATA[<p>NEW YORK, Dec. 11, 2026 /PRNewswire/ -- Perimeter Group Inc. (NYSE: PRM) will replace Acme Corp. (NASDAQ: ACME) in the S&P SmallCap 600...</p>]]></description></item>
<item><title>DoorDash, TKO Group and WillScot Set to Join S&amp;P 500; Others to Join S&amp;P MidCap 400 and S&amp;P SmallCap 600</title><link>https://www.prnewswire.com/news-releases/sp500-1.html</link>
<pubDate>Fri, 11 Dec 2026 22:15:00 +0000</pubDate><description><![CDATA[<p>DoorDash Inc. (NASD: DASH) and TKO Group Holdings Inc. (NYSE:TKO) will replace ... WillScot (NasdaqGS: WSC)</p>]]></description></item>
<item><title>Hogan Lovells and Cahill announce intent to combine</title><link>https://www.prnewswire.com/x.html</link>
<pubDate>Sat, 12 Dec 2026 04:17:00 +0000</pubDate><description><![CDATA[<p>law firm (NYSE: ZZZ)</p>]]></description></item>
</channel></rss>"""


def selftest():
    now = dt.datetime(2026, 12, 12, 16, 0, tzinfo=KST)
    raws = parse_rss(SAMPLE_GN, 'Google News') + parse_rss(SAMPLE_PR, 'PR Newswire')
    assert len(raws) == 12, len(raws)
    assert raws[0]['title'].endswith('to Join Index') and raws[0]['src'] == 'GlobeNewswire', raws[0]
    items = collect(raws, now)
    titles = [x['title'] for x in items]
    # 같은 제목 둘(매체만 다름) → 하나, 보도자료(GlobeNewswire) 링크가 남음
    ndx = [x for x in items if x['title'].startswith('Nasdaq Announces')]
    assert len(ndx) == 1 and ndx[0]['src'] == 'GlobeNewswire' and ndx[0]['link'].endswith('A1'), ndx
    assert ndx[0]['index'] == 'Nasdaq-100' and ndx[0]['kind'] == '정기 변경' and ndx[0]['tier'] == 'major' and ndx[0]['tickers'] == ['NDAQ'], ndx
    b = next(x for x in items if x['title'].startswith('Anthropic to Enter'))
    assert b['index'] == 'Nasdaq-100' and b['kind'] == '정기 변경', b   # reshuffle = 정기 변경
    # 시황·차트 기사, S&P 다우존스 지수(회사 이름) 출시 기사, 4일 넘은 기사, 지수 없는 보도자료는 버림
    assert not any('Stock Market Today' in t or 'charts, data' in t or 'Kalshi' in t or 'Old Co' in t or 'Hogan' in t or 'Whale' in t for t in titles), titles
    pr = next(x for x in items if x['title'].startswith('Perimeter'))
    assert pr['index'] == 'S&P SmallCap 600' and pr['tier'] == 'minor' and pr['kind'] == '편입' and pr['tickers'] == ['PRM', 'ACME'], pr
    sp = next(x for x in items if x['title'].startswith('DoorDash'))
    assert sp['index'] == 'S&P 500' and sp['indexes'] == ['S&P 500', 'S&P MidCap 400', 'S&P SmallCap 600'] and sp['tier'] == 'major', sp
    assert sp['tickers'] == ['TKO', 'WSC'], sp['tickers']   # '(NASD: DASH)'는 정한 꼴이 아니라 뽑지 않음(추정 금지)
    wh = next(x for x in items if x['title'].startswith('Whirlpool'))
    assert wh['index'] == 'S&P MidCap 400' and wh['kind'] == '편입', wh
    assert [x['pub'] for x in items] == sorted([x['pub'] for x in items], reverse=True)
    assert all(x['pub'].endswith('+09:00') for x in items)
    assert kind_of('CoreWeave removed from NASDAQ 100') == '편출' and kind_of('Mosaic to leave S&P 500') == '편출' and kind_of('Acme added to Dow, replaces Intel') == '편입'
    assert kind_of('Nvidia to join Dow; Intel dropped') == '편입·편출' and kind_of('Nasdaq-100 special rebalance') == '비중 조정'
    assert classify({'title': 'Dow Jones: Nvidia Leads 786-Point Drop as Hot Core PPI Weighs on Stocks'}) is None   # 12/19 ② 시황 기사
    assert classify({'title': 'Dow falls 500 points as Intel drops'}) is None and kind_of('Intel to be dropped from the Dow') == '편출'
    h0 = {'id': 'ix:a', 'index': 'S&P MidCap 400', 'title': 'James Hardie Industries Set to Join S&P MidCap 400; Roku to leave', 'pub': '2026-11-06T09:00+09:00', 'tickers': []}
    h1 = {'id': 'ix:b', 'index': 'S&P MidCap 400', 'title': 'James Hardie Industries to replace Roku in S&P MidCap 400 index', 'pub': '2026-12-16T21:00+09:00', 'tickers': []}
    h2 = {'id': 'ix:c', 'index': 'S&P MidCap 400', 'title': 'Acme Widgets Set to Join S&P MidCap 400', 'pub': '2026-12-16T22:00+09:00', 'tickers': []}
    _, sn = mark_reruns([dict(h0)], [], dt.datetime(2026, 11, 7, tzinfo=KST))
    got, sn2 = mark_reruns([dict(h1), dict(h2)], sn, dt.datetime(2026, 12, 17, tzinfo=KST))
    assert got[0]['rerun_of'] == 'ix:a' and got[0]['pub'] == h0['pub'] and 'rerun_of' not in got[1] and len(sn2) == 2, (got, sn2)
    # 12/23 전망 글 — 목록에는 kind '전망'으로, 필수 자리·재게시 기억에는 없음
    nk = 'Prediction: Nike Will Get Removed From the Dow in 2027. Here Are 3 Stocks That Could Replace It.'
    for t in (nk, '3 Stocks That Could Join the S&P 500 Next', 'Palantir might be added to the Dow', 'Will SpaceX Join the Nasdaq-100?'):
        assert classify({'title': t, 'src': 'Nasdaq'})['kind'] == '전망', t
    for t in ('Anthropic Joins Nasdaq-100 Monday: Share Unlocks Could Require More Index Fund Buying', 'Acme Set to Join S&P 500; Zeta could be added next',
              'Anthropic will enter the Nasdaq 100 this Monday', 'Acme to replace Intel in the Dow effective May 4', 'Nasdaq-100 May reconstitution: Acme joins'):
        assert classify({'title': t, 'src': 'CNBC'})['kind'] != '전망', t
    assert not is_forecast(nk, 'PR Newswire')
    rn = 'S&P 500 Value index adds free cash flow and forward earnings to its criteria'
    assert classify({'title': 'Weekly Recap: Kimberly-Clark joins Nasdaq-100 and completes Kenvue transaction', 'src': 'TradingView'}) is None
    assert classify({'title': rn, 'src': 'PrimeXBT'}) is None and classify({'title': 'Acme added to S&P 500 after meeting index criteria', 'src': 'CNBC'})['kind'] == '편입'
    fx = {'id': 'ix:n', 'index': 'Dow Jones Industrial Average', 'tier': 'major', 'kind': '전망', 'title': nk, 'src': 'Nasdaq', 'pub': '2026-12-21T22:35+09:00', 'tickers': []}
    assert for_edition('2026-12-22', doc={'items': [fx, dict(fx, id='ix:o', kind='편입·편출')]}) == []
    real = dict(fx, id='ix:r', kind='편출', title='Nike removed from the Dow, Prediction Markets', pub='2026-12-24T22:35+09:00')
    gotf, snf = mark_reruns([dict(fx), dict(real)], [{'id': 'ix:n', 'index': fx['index'], 'sig': sig_of(fx), 'pub': fx['pub']}], dt.datetime(2026, 12, 25, tzinfo=KST))
    assert 'rerun_of' not in gotf[1] and [e['id'] for e in snf] == ['ix:r'], (gotf, snf)
    assert indexes_of('S&P Dow Jones Indices announces changes') == [] and indexes_of('Nvidia to join the Dow')[0][0] == 'Dow Jones Industrial Average'
    # 판 기준 36시간 묶음: 12/12 판(기준 12/12 08:30) → 12/10 20:30~12/12 08:30 발표만, 지수별, major 먼저, 보도자료가 대표
    gs = for_edition('2026-12-12', doc={'items': items})
    assert [g['index'] for g in gs] == ['S&P 500', 'S&P SmallCap 600', 'S&P MidCap 400'], [(g['index'], g['last']) for g in gs]   # 나스닥(12/12 10:00 KST, 08:30 뒤)은 밖, 12/10 21:31 KST는 안
    assert gs[1]['rep']['src'] == 'PR Newswire' and gs[1]['tickers'] == ['PRM', 'ACME']
    g13 = for_edition('2026-12-13', doc={'items': items})
    assert g13[0]['index'] == 'Nasdaq-100' and g13[0]['n'] == 2 and g13[0]['rep']['src'] == 'GlobeNewswire', g13
    assert for_edition(None, doc={'items': items}) == [] and for_edition('2026-12-20', doc={'items': items}) == []
    assert 'S&P MidCap 400' not in [g['index'] for g in for_edition('2026-12-12', doc={'items': items}, hours=10)]
    ng = g13[0]
    assert mentions(ng, '나스닥 100 정기 변경 — 앤트로픽 편입') and mentions(ng, 'Nasdaq-100 재구성에서 코어위브가 빠졌다')
    assert not mentions(ng, '나스닥100은 1.2% 올랐다') and mentions(gs[1], '페리미터(PRM) 이야기')
    assert not mentions(gs[1], 'APRM 실적') and not mentions(gs[0], 'S&P 500이 사상 최고')
    # 출력 모양 — 모두 실패면 옛 items 보존
    import tempfile
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, OUT_REL)
    save(p, {'v': VER, 'made': 'x', 'items': items})
    d = jload(p)
    assert d['v'] == VER and len(d['items']) == len(items) and set(d['items'][0]) >= {'id', 'index', 'kind', 'title', 'link', 'src', 'pub', 'tickers'}
    global fetch
    keep = fetch
    def _fail(*a, **k):
        raise RuntimeError('막힘')
    fetch = _fail
    try:
        assert run(tmp) == 1 and len(jload(p)['items']) == len(items) and jload(p)['status']['ok'] is False
    finally:
        fetch = keep
    print(f'index_watch selftest 통과 — {len(items)}건:', [(x['index'], x['kind'], x['tickers']) for x in items])
    return 0


def main():
    ap = argparse.ArgumentParser(description='지수 변경 수집기(편입·편출·정기 변경)')
    ap.add_argument('what', choices=['run', 'selftest'])
    ap.add_argument('--hub', default=HUB)
    a = ap.parse_args()
    if a.what == 'selftest':
        return selftest()
    hub = os.path.abspath(a.hub)
    try:
        return run(hub)
    except Exception as e:  # noqa: BLE001 — 어떤 경우에도 다른 작업을 막지 않게
        print('지수 변경 수집 실패', type(e).__name__, e)
        return 1


if __name__ == '__main__':
    sys.exit(main())
