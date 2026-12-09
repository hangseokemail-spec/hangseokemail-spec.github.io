#!/usr/bin/env python3
"""X·한경 서버 수집 — 그림자 1단계(한경). 설계 core/b/results/20261210/X한경-서버수집-설계.md (석스님 12/9 19:18 "x 한경,, 서버로 수집하는 경로로 바꾸자").

지금 하는 일(석스님 손 없이 되는 것만):
  hk  — 한경 프리미엄9 목록(공개 쪽)에서 최근 기사 id·제목·시각을 모아 서버 자료 폴더(ledger.root() — 비공개, 깃 아님) shadow/hankyung/<날짜>.json에 둔다.
        로그인 쿠키(HK_COOKIE, 비밀값 — 값은 어디에도 안 씀)가 서버에 있으면 기사 몇 건을 열어 '로그인됨'·AI 요약 칸이 읽히는지만 센다
        (본문·요약 글은 저장하지 않음 — 유료 기사). RSS 후보 주소도 한 번씩 열어 되는지 센다.
  news-data(x_evening.json·hankyung_evening.json)에는 쓰지 않는다 — 집 컴퓨터 길의 건너뛰기 판단(hk_passes)을 흔들지 않게. 본 길 전환은 설계 6절(2주 비교 뒤).
허브에는 core/data/feeds/status.json 'shadow-hk' 줄(개수·상태)만.

    python3 core/data/feed_xhk.py hk
    python3 core/data/feed_xhk.py selftest
"""
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import feed  # noqa: E402

LIST = 'https://www.hankyung.com/premium9'
ART = 'https://www.hankyung.com/article/{}'
RSS = ['https://www.hankyung.com/feed/all-news', 'https://www.hankyung.com/feed/economy', 'https://www.hankyung.com/feed/finance']
OPEN_MAX = 8          # 집 길과 같게 — 중요한 것 8건만 연다
ID_RE = re.compile(r'href="(?:https?://www\.hankyung\.com)?/article/(\d{10,}[a-z]?)(?:[?#][^"]*)?"[^>]*>(.*?)</a>', re.S)


def _txt(s):
    s = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', s or '', flags=re.S | re.I)
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def parse_list(page):
    """목록 HTML → [{id, title}] (같은 id는 가장 긴 제목, 나온 순서)."""
    out = {}
    for aid, inner in ID_RE.findall(page or ''):
        t = _txt(inner)
        if len(t) >= 6 and len(t) > len(out.get(aid, '')):
            out[aid] = t
    return [{'id': k, 'title': v[:120]} for k, v in out.items()]


def parse_article(page):
    """기사 HTML → 로그인 표지·입력 시각·요약 칸 길이(글은 안 돌려줌)."""
    p = page or ''
    m = re.search(r'입력\s*([0-9]{4}[.\-][0-9]{2}[.\-][0-9]{2}\s*[0-9]{2}:[0-9]{2})', _txt(p))
    sm = re.search(r'class="[^"]*summary-news-cont[^"]*"[^>]*>(.*?)</div>', p, re.S)
    body = re.search(r'class="[^"]*article-body[^"]*"[^>]*>(.{0,6000})', p, re.S)   # 안에 div가 끼어도 잘리지 않게 넉넉히 떼어 길이만 잼
    return {'login': '마이한경' in p, 'time': m.group(1).replace('.', '-') if m else None,
            'summary_len': len(_txt(sm.group(1))) if sm else 0, 'body_len': len(_txt(body.group(1))) if body else 0}


def _get(url, cookie=None):
    h = {'Cookie': cookie} if cookie else None
    return feed.get(url, headers=h, raw=True, tries=2, timeout=30).decode('utf-8', 'ignore')


def hk():
    import ledger
    day = feed.now().strftime('%Y-%m-%d')
    cookie = os.environ.get('HK_COOKIE') or None
    errs, rss = [], {}
    for u in RSS:
        try:
            rss[u.rsplit('/', 1)[1]] = _get(u).count('<item')
        except Exception as e:  # noqa: BLE001
            rss[u.rsplit('/', 1)[1]] = type(e).__name__
    try:
        items = parse_list(_get(LIST, cookie))
    except Exception as e:  # noqa: BLE001
        items, errs = [], [f'목록: {e}'[:120]]
    opened, login = [], None
    if cookie:
        for it in items[:OPEN_MAX]:
            try:
                a = parse_article(_get(ART.format(it['id']), cookie))
            except Exception as e:  # noqa: BLE001
                errs.append(f'기사: {type(e).__name__}')
                continue
            it.update(time=a['time'], summary_ok=a['summary_len'] > 0, body_ok=a['body_len'] > 300)
            opened.append(a)
        login = any(a['login'] for a in opened) if opened else None
    doc = {'date': day, 'at': feed.now().isoformat(timespec='minutes'), 'cookie': bool(cookie), 'login': login,
           'articles': [{'id': i['id'], 'url': ART.format(i['id']), 'title': i['title'], 'time': i.get('time'),
                         'summary_ok': i.get('summary_ok'), 'body_ok': i.get('body_ok')} for i in items],
           'rss': rss, 'errors': errs}
    p = os.path.join(ledger.root(), 'shadow', 'hankyung', f'{day}.json')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    ok = bool(items)
    feed.report('shadow-hk', ok, articles=len(items), opened=len(opened), cookie=bool(cookie), login=login,
                body_ok=sum(1 for i in items if i.get('body_ok')), rss=rss, errors=len(errs), error_sample=errs[:3])
    return 0 if ok else 1


def selftest():
    page = ('<a href="/article/2026120912345">반도체 수출 <b>급증</b>의 이면</a> <a href="https://www.hankyung.com/article/202612091111i">짧</a>'
            '<a href="/article/2026120912345">반도체 수출 급증의 이면 — 메모리 사이클</a><a href="/article/2026120900001">AI 서버 투자, 내년에도 늘까</a>')
    ls = parse_list(page)
    assert [x['id'] for x in ls] == ['2026120912345', '2026120900001'] and ls[0]['title'].endswith('메모리 사이클'), ls
    a = parse_article('<header>마이한경</header><span>입력2026.12.09 18:01</span><div class="summary-news-cont">요약 셋</div>'
                      '<div class="article-body">' + '가' * 400 + '</div>')
    assert a['login'] and a['time'] == '2026-12-09 18:01' and a['summary_len'] == 4 and a['body_len'] >= 400, a
    assert parse_list('<a href="/article/2026120912999?utm=x">쿼리 붙은 기사 제목</a>')[0]['id'] == '2026120912999'
    assert parse_article('<div class="article-body"><div>캡션</div>' + '나' * 500 + '<script>var x=1;</script></div>')['body_len'] > 300
    assert parse_article('<a>개인회원</a>')['login'] is False
    print('feed_xhk selftest 통과')
    return 0


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    sys.exit(hk() if cmd == 'hk' else selftest() if cmd == 'selftest' else 2)
