#!/usr/bin/env python3
"""feed-blogs — 선생님 이웃 네이버 블로그 6곳 RSS → 사건 장부 (O-hq-블로그RSS, 2026-12-02 선생님 요청).

- 원천: https://rss.blog.naver.com/<아이디>.xml (공개 RSS). 네이버 검색 API는 쓰지 않는다(한도 0회).
  블로그당 한 번 요청, 실패하면 한 번만 다시. 로그인·우회 금지 — 유료(프리미엄) 글은 RSS에 보이는 만큼만.
- 장부: 글마다 사건 한 줄 kind 'blog', src 'blog', private True(공개 화면엔 제목·출처·링크만).
  제목·링크·시각·RSS 요약(짧게)만 서버 장부에 — 글 원문 전체는 받지 않는다.
- 등급(12/2 19:05 선생님 "이 6개 블로그글은 가장 낮게 보긴 애매하고.. 중간 이상으로"):
  이 6곳은 일반 SNS·블로그(D)가 아니라 '선생님 이웃 블로그' — 장부 등급 C(기사 줄) + metrics.tier 'neighbor_blog'·weight 1.2.
  순서 = 긴 리포트 A 1.5 > 이웃 블로그 1.2 ≥ 기사 C 1.0 > 일반 SNS·블로그 D 0.5 (core/reports/WEIGHTS.md 1절).
- 종목: 제목·요약의 티커(symbols.json 키)와 대표 한글 이름(feed_reports.KO)으로 태그.
- 상태: core/data/feeds/status.json 'feed-blogs' 칸 — 블로그별 채널 제목·마지막 글 시각·연속 실패 수, 14일 넘게 새 글 없으면 stale 표시만.
id = blog:<아이디>:<글번호>(같은 글은 한 줄).

    python3 core/data/feed_blogs.py
"""
import datetime as dt
import email.utils
import html
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import feed  # noqa: E402
import ledger  # noqa: E402
from feed_reports import KO  # noqa: E402

# 아이디: 선생님이 알려 준 닉네임(추정은 첫 수집 때 채널 제목으로 확인 — status.json channel)
BLOGS = {
    'ranto28': '메르',
    'ssh_fedinsight': '매크로 비욘드(레오성)',
    'oilpro1': '오일전문가(임인홍)',
    'egzion': '이그전',
    'doctordk': '의교창(추정)',
    'tosoha1': '농구천재',
}
TIER, WEIGHT, GRADE = 'neighbor_blog', 1.2, 'C'
STALE_DAYS = 14
SUMMARY_MAX = 400
# 본문 읽기(12/9 18:49 석스님 "블로그 글 모으라고 내 이웃목록 주지 않았어? 그거 모으고 있어?" — RSS 요약만 받고 카드로 안 쓰이던 구멍):
# 새 글은 본문(PostView 안쪽 페이지)을 비공개 장부 사건 `text`에 넣고, LINK_BLOGS는 글 속 링크도 열어 `links[]`에.
BODY_DAYS = 3          # 이 날수 안의 새 글만 본문을 받는다(지난 글을 매번 다시 받지 않음)
BODY_MAX = 30000
LINK_BLOGS = {'egzion', 'tosoha1'}   # 이그전(18:46 "링크도 열어서 내용 꼼꼼하게")·농구천재(18:59 "농구천재 블로그도")
LINK_MAX, LINK_CHARS = 5, 20000


def _html_text(h):
    t = re.search(r'<title[^>]*>(.*?)</title>', h, re.S | re.I)
    title = html.unescape(re.sub(r'\s+', ' ', t.group(1))).strip() if t else ''
    b = re.sub(r'(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>', ' ', h)
    b = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>|</tr>', '\n', b)
    b = html.unescape(re.sub(r'<[^>]+>', ' ', b))
    return title, '\n'.join(x for x in (' '.join(l.split()) for l in b.split('\n')) if len(x) > 1)


def post_body(blog, no):
    """네이버 글 본문(스마트에디터 본문 칸만, 없으면 페이지 전체)과 본문 속 바깥 링크."""
    h = feed.get(f'https://blog.naver.com/PostView.naver?blogId={blog}&logNo={no}&redirect=Dlog&widgetTypeCall=true',
                 tries=2, timeout=30, raw=True, headers={'User-Agent': 'Mozilla/5.0 (seoks-feed)'})
    h = h.decode('utf-8', 'replace') if isinstance(h, bytes) else h
    i = h.find('se-main-container')
    if i < 0:
        i = h.find('postViewArea')
    part = h[h.find('>', i) + 1:] if i >= 0 else h
    for stop in ('post_footer_contents', 'wrap_postcomment', 'area_sympathy'):
        j = part.find(stop)
        if j > 0:
            part = part[:max(0, part.rfind('<', 0, j))]
            break
    urls = []
    for u in re.findall(r'href=["\'](https?://[^"\']+)', part):
        u = html.unescape(u)
        if 'blog.naver.com' in u or 'naver.com/redirect' in u or 'nid.naver' in u or u in urls:
            continue
        urls.append(u)
    return _html_text('<div>' + part)[1][:BODY_MAX], urls[:LINK_MAX]


def open_link(u):
    import io
    try:
        raw = feed.get(u, tries=1, timeout=25, raw=True, headers={'User-Agent': 'Mozilla/5.0 (seoks-feed)'})
        b = raw if isinstance(raw, bytes) else raw.encode('utf-8', 'replace')
        if b[:4] == b'%PDF':
            from pypdf import PdfReader
            r = PdfReader(io.BytesIO(b))
            t = ' '.join(' '.join((pg.extract_text() or '') for pg in r.pages[:40]).split())
            return {'url': u, 'kind': 'pdf', 'ok': bool(t), 'pages': len(r.pages), 'text': t[:60000]}
        title, t = _html_text(b.decode('utf-8', 'replace'))
        return {'url': u, 'kind': 'html', 'ok': len(t) > 200, 'title': title[:200], 'text': t[:LINK_CHARS]}
    except Exception as e:  # noqa
        return {'url': u, 'ok': False, 'why': type(e).__name__}


def add_bodies(blog, events, have):
    """장부에 없는 최근 글만 본문(+이그전은 링크). 실패해도 RSS 요약으로 넣는다."""
    cut = (feed.now() - dt.timedelta(days=BODY_DAYS)).isoformat()
    n = 0
    for e in events:
        if e['id'] in have or e['known_at'] < cut:
            continue
        no = e['id'].rsplit(':', 1)[1]
        try:
            text, urls = post_body(blog, no)
            if text:
                e['text'] = text
                e['metrics']['body_chars'] = len(text)
                n += 1
            if blog in LINK_BLOGS and urls:
                e['links'] = [open_link(u) for u in urls]
        except Exception as ex:  # noqa
            e['metrics']['body_error'] = type(ex).__name__
    return n


def clean(s):
    s = html.unescape(re.sub(r'<[^>]+>', ' ', s or ''))
    return re.sub(r'\s+', ' ', s).strip()


def parse(blog, raw, syms):
    root = ET.fromstring(raw)
    ch = root.find('channel')
    channel = clean(ch.findtext('title')) if ch is not None else ''
    events = []
    for it in root.iter('item'):
        link = (it.findtext('link') or '').strip()
        m = re.search(r'/(\d{6,})', link)
        if not m:
            continue
        no = m.group(1)
        title = clean(it.findtext('title'))
        summary = clean(it.findtext('description'))[:SUMMARY_MAX]
        try:
            known = email.utils.parsedate_to_datetime(it.findtext('pubDate')).astimezone(feed.KST)
        except (TypeError, ValueError):
            known = feed.now()
        text = f'{title} {summary}'
        found = {t for t in re.findall(r'\b[A-Z]{2,5}\b', text) if t in syms} | {v for k, v in KO.items() if k in text}
        events.append({'id': f'blog:{blog}:{no}', 'src': 'blog', 'kind': 'blog',
                       'date': known.date().isoformat(), 'known_at': known.isoformat(timespec='seconds'),
                       'syms': sorted(found), 'axis': [], 'title': title, 'grade': GRADE, 'private': True,
                       'link': f'https://blog.naver.com/{blog}/{no}', 'summary': summary,
                       'metrics': {'blog': blog, 'nick': BLOGS[blog], 'channel': channel, 'tier': TIER, 'weight': WEIGHT,
                                   'category': clean(it.findtext('category'))}})
    return channel, events


def main():
    st_path = os.path.join(HERE, 'feeds', 'status.json')
    prev = {}
    if os.path.exists(st_path):
        prev = (json.load(open(st_path, encoding='utf-8')).get('feed-blogs') or {}).get('blogs') or {}
    syms = {s['sym'] for s in feed.symbols()}
    now = feed.now()
    blogs, added, ok_n = {}, 0, 0
    for blog in BLOGS:
        p = prev.get(blog, {})
        row = {'nick': BLOGS[blog], 'channel': p.get('channel'), 'last_post': p.get('last_post'), 'fail': p.get('fail', 0)}
        try:
            raw = feed.get(f'https://rss.blog.naver.com/{blog}.xml', tries=2, timeout=30, raw=True)
            channel, events = parse(blog, raw, syms)
            have = {x['id'] for x in ledger.get_events(kinds=['blog'], since=(now - dt.timedelta(days=BODY_DAYS + 1)).date().isoformat())}
            row['bodies'] = add_bodies(blog, events, have)
            n = ledger.put_events(events)
            added += n
            ok_n += 1
            last = max((e['known_at'] for e in events), default=None)
            row.update(channel=channel or row['channel'], items=len(events), new=n, fail=0,
                       last_post=max(filter(None, [last, row['last_post']]), default=None))
        except Exception as e:  # noqa
            row.update(fail=row['fail'] + 1, error=str(e)[:120])
        if row.get('last_post'):
            age = (now - dt.datetime.fromisoformat(row['last_post'])).days
            row['stale'] = age > STALE_DAYS
        blogs[blog] = row
    feed.report('feed-blogs', ok_n > 0, blogs=blogs, blogs_ok=ok_n, total=len(BLOGS), events_added=added,
                tier=TIER, weight=WEIGHT)
    return 0 if ok_n else 1


def _fill_local():
    """사건 원장이 서버에만 있어 클라우드 예약 세션에서는 pending이 늘 빈 목록이던 구멍(12/10·12/15·12/17·12/18 소화 편지) —
    RSS를 한 번 받아 이 세션의 로컬 원장에만 넣는다. feeds/status.json은 건드리지 않는다(서버 기록과 어긋나지 않게)."""
    syms = {s['sym'] for s in feed.symbols()}
    now = feed.now()
    n = 0
    for blog in BLOGS:
        try:
            raw = feed.get(f'https://rss.blog.naver.com/{blog}.xml', tries=2, timeout=30, raw=True)
            channel, events = parse(blog, raw, syms)
            have = {x['id'] for x in ledger.get_events(kinds=['blog'], since=(now - dt.timedelta(days=BODY_DAYS + 1)).date().isoformat())}
            add_bodies(blog, events, have)
            n += ledger.put_events(events)
        except Exception as e:  # noqa
            print(f'[feed_blogs] {blog} 받기 실패: {str(e)[:80]}', file=sys.stderr)
    return n


def pending(hours=36, fill=True):
    """아직 카드가 없는 이웃 블로그 글(본문·링크 포함) — 소화(RUN-digest am·pm)가 카드로 쓴다.
    원장에 그 기간 블로그 사건이 하나도 없으면(클라우드 세션) 먼저 RSS로 로컬 원장을 채운다(fill=False면 안 함)."""
    import digest
    have = digest._have_cards()
    since = (feed.now() - dt.timedelta(hours=hours)).date().isoformat()
    evs = ledger.get_events(kinds=['blog'], since=since)
    if fill and not evs:
        _fill_local()
        evs = ledger.get_events(kinds=['blog'], since=since)
    out = [e for e in evs
           if (e.get('metrics') or {}).get('tier') == TIER and e['id'] not in have]
    out.sort(key=lambda e: e['known_at'])
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'pending':
        h = int(sys.argv[2]) if len(sys.argv) > 2 else 36
        rows = pending(h, fill='--no-fill' not in sys.argv)
        print(json.dumps([{k: e.get(k) for k in ('id', 'known_at', 'title', 'link', 'text', 'summary', 'links', 'syms')}
                          | {'channel': (e.get('metrics') or {}).get('channel'), 'nick': (e.get('metrics') or {}).get('nick')}
                          for e in rows], ensure_ascii=False, indent=1))
        sys.exit(0)
    sys.exit(main())
