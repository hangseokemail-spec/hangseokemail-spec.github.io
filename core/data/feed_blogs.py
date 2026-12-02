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
    'egzion': '이그전(추정)',
    'doctordk': '의교창(추정)',
    'tosoha1': '농구천재(추정)',
}
TIER, WEIGHT, GRADE = 'neighbor_blog', 1.2, 'C'
STALE_DAYS = 14
SUMMARY_MAX = 400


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


if __name__ == '__main__':
    sys.exit(main())
