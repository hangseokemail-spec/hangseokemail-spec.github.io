"""이미 와 있는 미래: 바깥 공개 원천 읽기. 코드만 쓰고 AI와 키를 쓰지 않는다. 표는 sources.json.

read(since)가 (줄들, 원천별 상태)를 낸다. 한 원천이 막혀도 나머지는 읽는다.
"""
import concurrent.futures as cf
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import sys
import urllib.parse as up
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'data'))
import feed  # noqa: E402

MOST = 100   # 한 원천에서 한 번에 받는 가장 많은 건수


def conf():
    with open(os.path.join(HERE, 'sources.json'), encoding='utf-8') as f:
        return json.load(f)


# 태그만 지운다. '20% 초과'를 적은 > 20%나 < 1%의 비교 기호는 남긴다. 둘째 줄은 글이 태그 중간에서 잘린 것
TAG = re.compile(r'''</?[a-zA-Z][^<>]*>|<![^<>]*(?:>|$)
    |</?[a-zA-Z][\w:-]*(?:\s+[\w:-]+\s*=[^<>]*)?$''', re.X)


def clean(s):
    return re.sub(r'\s+', ' ', TAG.sub(' ', html.unescape(html.unescape(s or '')))).strip()


def day_of(s):
    """여러 날짜 모양 → YYYY-MM-DD. 못 읽거나 없는 날이면 None(오늘로 바꾸지 않는다)."""
    d = _day(s)
    try:
        return d and dt.date.fromisoformat(d).isoformat()
    except ValueError:
        return None


def _day(s):
    s = (s or '').strip()
    m = re.match(r'\d{4}-\d\d-\d\d', s)
    if m:
        return m.group(0)
    m = re.fullmatch(r'(\d{4})(\d\d)(\d\d)', s)
    if m:
        return '-'.join(m.groups())
    try:
        return email.utils.parsedate_to_datetime(s).date().isoformat()
    except (TypeError, ValueError, IndexError):
        pass
    for f in ('%Y %b %d', '%Y/%m/%d %H:%M'):
        try:
            return dt.datetime.strptime(s, f).date().isoformat()
        except ValueError:
            continue
    return None


def jget(url, get):
    d = json.loads(get(url).decode('utf-8-sig'))
    bad = isinstance(d, dict) and (d.get('error') or d.get('errors'))
    if bad:     # 오류와 빈 목록이 함께 오기도 한다. 0건으로 읽지 않는다
        raise ValueError(f'원천이 오류를 냄: {bad}'[:120])
    return d


def listing(d, k):
    """목록 칸이 없는 답은 0건이 아니라 고장이다(막힘 안내, 모양 바뀜)."""
    if not isinstance(d.get(k), list):
        raise ValueError(f"답에 {k} 칸이 없음: {str(d.get('error') or d.get('errors') or list(d))[:80]}")
    return d[k]


def same(url):
    """같은 글을 가리는 이름. 꼬리표(utm), 끝의 /, http와 https 차이는 보지 않는다. # 뒤가 화면 주소(#/, #!)면 다른 글이다."""
    u = up.urlsplit(url)
    q = up.urlencode([(k, v) for k, v in up.parse_qsl(u.query, keep_blank_values=True) if not k.lower().startswith('utm_')])
    return f"{u.netloc.lower()}{u.path.rstrip('/')}" + (f'?{q}' if q else '') + (f'#{u.fragment}' if u.fragment[:1] in ('/', '!') else '')


def _tag(e):
    return e.tag.rsplit('}', 1)[-1]


# 읽는 법마다 (고유 이름, 날짜, 제목, 요약, 주소, 숫자들)을 낸다
def rss(s, since, get):
    raw = re.sub(rb'&(?!#?\w{1,8};)', b'&amp;', get(s['url']).strip())     # 주소 속 맨몸 &를 그대로 내는 곳이 있다
    for e in ET.fromstring(raw).iter():
        if _tag(e) not in ('item', 'entry'):
            continue
        g = {}
        for c in e:
            t = _tag(c)
            g.setdefault(t, c.get('href') if t == 'link' and c.get('href') else ''.join(c.itertext()))
        url = (g.get('link') or g.get('id') or '').strip()
        d = day_of(g.get('pubDate') or g.get('published') or g.get('date') or g.get('updated'))
        try:
            key = same(url)
        except ValueError:     # 잘못된 주소 하나가 나머지 글을 막지 않게
            continue
        if url.lower().startswith(('http://', 'https://')):
            yield key, d, clean(g.get('title')), clean(g.get('description') or g.get('summary') or g.get('content') or g.get('encoded')), url, []


def arxiv(s, since, get):
    u = 'https://export.arxiv.org/api/query?' + up.urlencode({'search_query': s['q'], 'sortBy': 'submittedDate', 'sortOrder': 'descending', 'max_results': MOST})
    for e in ET.fromstring(get(u)).iter():
        if _tag(e) == 'entry':
            g = {_tag(c): ''.join(c.itertext()) for c in e}
            i = re.sub(r'v\d+$', '', g['id'].strip())
            yield i, day_of(g.get('published')), clean(g['title']), clean(g.get('summary')), i, []


def fedreg(s, since, get):
    u = 'https://www.federalregister.gov/api/v1/documents.json?' + up.urlencode(
        [('per_page', MOST), ('order', 'newest'), ('conditions[term]', s['q']), ('conditions[publication_date][gte]', since)]
        + [('fields[]', x) for x in ('title', 'abstract', 'publication_date', 'html_url', 'document_number', 'type')])
    d = jget(u, get)
    for r in [] if d.get('count') == 0 else listing(d, 'results'):     # 0건이면 results 칸이 빠진다
        yield r['document_number'], day_of(r['publication_date']), clean(r['title']), clean(r.get('abstract')), r['html_url'], []


def ctgov(s, since, get):
    u = 'https://clinicaltrials.gov/api/v2/studies?' + up.urlencode({
        'query.term': f"({s['q']}) AND AREA[StudyFirstPostDate]RANGE[{since},MAX]", 'pageSize': MOST,
        'fields': 'NCTId,BriefTitle,OfficialTitle,StudyFirstPostDate,EnrollmentCount,InterventionName'})
    for r in listing(jget(u, get), 'studies'):
        p = r['protocolSection']
        i, n = p['identificationModule'], ((p.get('designModule') or {}).get('enrollmentInfo') or {}).get('count')
        body = ' '.join([i.get('officialTitle') or '', *(x.get('name') or '' for x in (p.get('armsInterventionsModule') or {}).get('interventions') or [])])     # 설명까지 보면 곁다리로 한 번 나온 말에 걸린다
        yield (i['nctId'], day_of(p['statusModule']['studyFirstPostDateStruct']['date']), clean(i['briefTitle']), clean(body),
               f"https://clinicaltrials.gov/study/{i['nctId']}", [f'모집 목표 {n}명'] if n else [])


def pma(s, since, get):
    u = 'https://api.fda.gov/device/pma.json?' + up.urlencode({'search': s['q'], 'sort': 'decision_date:desc', 'limit': MOST})
    for r in listing(jget(u, get), 'results'):
        k = r['pma_number'] + (r.get('supplement_number') or '')
        yield (k, day_of(r['decision_date']), clean(f"{r.get('applicant')} {r.get('trade_name')} {r.get('decision_code')}"), clean(r.get('ao_statement') or r.get('generic_name')),
               f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpma/pma.cfm?id={k}", [])


def pubmed(s, since, get):
    base = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
    q = up.urlencode({'db': 'pubmed', 'term': s['q'], 'datetype': 'edat', 'mindate': since.replace('-', '/'), 'maxdate': '3000/01/01', 'retmax': MOST, 'retmode': 'json'})
    found = jget(base + 'esearch.fcgi?' + q, get)['esearchresult']
    if found.get('ERROR'):
        raise ValueError(f"펍메드 {found['ERROR']}"[:80])
    ids = listing(found, 'idlist')
    if not ids:
        return
    res = jget(base + 'esummary.fcgi?' + up.urlencode({'db': 'pubmed', 'id': ','.join(ids), 'retmode': 'json'}), get)['result']
    for i in ids:
        r = res.get(i) or {}
        h = {x.get('pubstatus'): x.get('date') for x in r.get('history') or []}
        yield i, day_of(h.get('entrez') or h.get('pubmed') or r.get('sortpubdate')), clean(r.get('title')), clean(r.get('source')), f'https://pubmed.ncbi.nlm.nih.gov/{i}/', []


def eurostat(s, since, get):
    """가장 최근 해의 값 한 줄. 해나 값이 바뀔 때만 새 이름이 되어 다시 담긴다."""
    d = jget(s['url'], get)
    if any(n != 1 for k, n in zip(d['id'], d['size']) if k != 'time'):
        raise ValueError('칸이 하나로 좁혀지지 않음')
    yr = {v: k for k, v in d['dimension']['time']['category']['index'].items()}
    v = {yr[int(i)]: x for i, x in d['value'].items() if x is not None}
    if not v:
        raise ValueError('값이 없음')
    y = max(v)
    past = ', '.join(f'{k}년 {v[k]}%' for k in sorted(v))
    yield f'{y}:{v[y]}', day_of(d['updated']), f"{s['name']} {y}년 {v[y]}%", past, 'https://ec.europa.eu/eurostat/databrowser/view/isoc_eb_ain2/default/table', [past]


KINDS = {f.__name__: f for f in (rss, arxiv, fedreg, ctgov, pma, pubmed, eurostat)}


ALWAYS = ('rss', 'arxiv', 'eurostat')     # 언제나 글이 있는 목록. 0건이면 막힌 것이다


def fetch(url):
    return feed.get(url, tries=2, timeout=25, raw=True)


def one(s, find, since, get):
    out, n, undated, ahead = [], 0, 0, 0
    last = (dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date() + dt.timedelta(days=1)).isoformat()
    for uid, day, title, body, url, nums in KINDS[s['kind']](s, since, get):
        n += 1
        if not day:
            undated += 1
            continue
        if day > last:     # 앞날 날짜는 받지 않는다
            ahead += 1
            continue
        if day < since:
            continue
        text = f'{title}. {body}'[:900]
        for p in s['pieces']:
            if s.get('direct') or s['kind'] == 'eurostat' or find[p].search(title if s.get('title_only') else text):
                key = 'pub:' + hashlib.sha1(uid.encode()).hexdigest()[:16]     # 같은 글이 두 원천에 있어도 한 번
                out.append({'key': key, 'day': day, 'root': '공개 원천', 'src': s['name'], 'text': text[:400], 'nums': nums, 'piece': p, 'url': url, 'from': s['id']})
    if not n and s['kind'] in ALWAYS:
        raise ValueError('글이 하나도 없음')
    if n and undated == n:
        raise ValueError(f'글 {n}건의 날짜를 하나도 못 읽음')
    return out, {'ok': True, 'read': n, 'hit': len(out)} | ({'undated': undated} if undated else {}) | ({'ahead': ahead} if ahead else {})


def read(since, get=fetch, c=None):
    c = c or conf()
    find = {k: re.compile(v, re.I | re.S) for k, v in c['find'].items()}
    out, st, seen = [], {}, set()

    def host(group):      # 같은 곳은 차례로, 다른 곳은 동시에(펍메드 초당 3번 제한)
        res = []
        for s in group:
            try:
                res.append((s['id'], *one(s, find, since, get)))
            except Exception as e:   # 한 원천의 고장이 나머지를 막지 않게 — 까닭은 상태에 남긴다
                res.append((s['id'], [], {'ok': False, 'why': f'{type(e).__name__}: {e}'[:160]}))
        return res

    groups = {}
    for s in c['sources']:
        groups.setdefault(up.urlsplit(s['url']).netloc if s.get('url') else s['kind'], []).append(s)
    with cf.ThreadPoolExecutor(6) as ex:
        for res in ex.map(host, groups.values()):
            for i, rows, state in res:
                st[i] = state
                for r in rows:
                    if (r['key'], r['piece']) not in seen:
                        seen.add((r['key'], r['piece']))
                        out.append(r)
    return sorted(out, key=lambda r: (r['day'], r['key'], r['piece'])), st
