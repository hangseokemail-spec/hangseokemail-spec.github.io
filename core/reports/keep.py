#!/usr/bin/env python3
"""쓸 만한 증권사 리포트 보관(2026-11-30 선생님 06:07: "리포트는 9시에 한번 돌려보고 리포트 쓸만한 것들(월간, 주간 단위 추천,
산업 리포트 20페이지 이상짜리들, 인뎁스 보고서 30페이지 이상) 은 보관해놔..그리고 동일한 형태로 지속적으로 확인해서 가져올 방법 연구해줘").

  python3 core/reports/keep.py [--days 7] [--max 160] [--ledger <seoks-ledger 폐더>]
보관 기준(kind)
  rec       월간·주간 추천(제목에 월간·주간·Weekly·Monthly·Top Pick·탑픽·추천·포트폴리오·Watchlist·유망·MP) — 쪽수 상관없이
  industry  네이버 '산업분석' 칸 20쪽 이상
  indepth   그 밖의 칸(투자전략·경제·데일리·국내종목·채권) 30쪽 이상, 또는 제목에 In-depth·심층·Deep Dive·이니시에이션이 있고 20쪽 이상
원천: 네이버 증권 리서치 공개 화면(core/reports/SOURCES.md 2-1) + 텔레그램 @getfeed가 이미 받아 둔 원문(reports/telegram/getfeed/links.json의 쪽수)
두는 곳
  원문 PDF: 서버 디스크 $RUNNER_ROOT/share/reports/keep/<kind>/<YYYY-MM>/ (깃 저장소에 PDF를 쌓으면 금세 1GB를 넘어서)
            드라이브 키(GDRIVE_RCLONE_TOKEN)가 들어오면 'AI/Seoks App/리포트/보관/<kind>/'에도 — telegram.py to_drive와 같은 길(나중)
  목록:     원장 reports/keep/index.json(전체) · reports/keep/<날짜>.json(그날 새로 보관한 것) — 제목·증권사·날짜·칸·쪽수·원문 주소·서버 경로
  한 번 본 nid는 index.json의 seen에 남겨 다시 내려받지 않는다.
"""
import argparse, asyncio, datetime as dt, json, os, re, subprocess, sys, tempfile, urllib.request

KST = dt.timezone(dt.timedelta(hours=9))
NOW = dt.datetime.now(KST)
CATS = [('invest', 'invest', '투자전략'), ('industry', 'industry', '산업분석'), ('economy', 'economy', '경제분석'),
        ('daily', 'market', '데일리'), ('company', 'company', '국내종목'), ('debenture', 'debenture', '채권분석')]
REC = re.compile(r'월간|주간|Weekly|WEEKLY|Monthly|MONTHLY|Top\s*Pick|TOP\s*PICK|탑\s*픽|추천|포트폴리오|Portfolio|Watch\s*list|Watchlist|유망|\bMP\b|최선호', re.I)
DEEP = re.compile(r'In[-\s]?depth|INDEPTH|심층|Deep\s*Dive|이니시|Initiation|initiate|Big\s*Picture|빅\s*픽처', re.I)


def pages_of(path):
    try:
        out = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=30).stdout
        m = re.search(r'Pages:\s+(\d+)', out)
        return int(m.group(1)) if m else 0
    except Exception:
        return 0


def decide(cat_ko, title, pages):
    if REC.search(title or '') and pages >= 2:
        return 'rec'
    if cat_ko == '산업분석' and pages >= 20:
        return 'industry'
    if pages >= 30 or (DEEP.search(title or '') and pages >= 20):
        return 'indepth'
    return None


def worth_download(cat_ko, title):
    """쪽수를 재려면 받아야 하므로, 걸릴 가능성이 있는 것만 받는다(국내종목·데일리는 제목에 단서가 있을 때만)."""
    if REC.search(title or '') or DEEP.search(title or ''):
        return True
    return cat_ko in ('산업분석', '투자전략', '경제분석', '채권분석')


async def scan(page_cat, api, since, scrolls):
    from playwright.async_api import async_playwright
    items = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(locale='ko-KR')

        async def on(r):
            if f'/researches/v2/{api}?' in r.url:
                try:
                    for it in (await r.json()).get('items', []):
                        it.pop('content', None)
                        items[str(it['nid'])] = it
                except Exception:
                    pass
        pg.on('response', lambda r: asyncio.ensure_future(on(r)))
        await pg.goto(f'https://stock.naver.com/research/{page_cat}', wait_until='networkidle', timeout=60000)
        for _ in range(scrolls):
            if items and min(str(x.get('writeDate')) for x in items.values()) < since:
                break
            await pg.mouse.wheel(0, 30000)
            await pg.wait_for_timeout(900)
        await b.close()
    return [x for x in items.values() if str(x.get('writeDate')) >= since]


async def pdf_urls(rows):
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for r in rows:
            pg = await b.new_page(locale='ko-KR')
            urls = []
            pg.on('request', lambda q: urls.append(q.url))
            try:
                await pg.goto(r['url'], wait_until='networkidle', timeout=45000)
                await pg.wait_for_timeout(1500)
            except Exception:
                pass
            out[r['nid']] = next((u for u in urls if u.split('?')[0].endswith('.pdf')), None)
            await pg.close()
        await b.close()
    return out


def safe_name(s):
    return re.sub(r'[\\/:*?"<>|\s]+', '_', s)[:120]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--days', type=int, default=2)
    ap.add_argument('--max', type=int, default=120, help='한 번에 새로 내려받을 원문 수')
    ap.add_argument('--ledger', default='.')
    ap.add_argument('--store', default=os.path.join(os.environ.get('RUNNER_ROOT', '/srv/seoks'), 'share', 'reports', 'keep'))
    a = ap.parse_args()
    since = (NOW - dt.timedelta(days=a.days)).strftime('%Y-%m-%d')
    idx_p = os.path.join(a.ledger, 'reports', 'keep', 'index.json')
    try:
        idx = json.load(open(idx_p, encoding='utf-8'))
    except (OSError, ValueError):
        idx = {'about': 'core/reports/keep.py — 쓸 만한 리포트 보관 목록(원문은 서버 share/reports/keep)', 'kept': {}, 'seen': {}}
    new, checked, fail = [], 0, 0

    # 1) 텔레그램 @getfeed가 이미 받아 둔 원문(쪽수 있음) — 새로 안 받음
    try:
        links = json.load(open(os.path.join(a.ledger, 'reports', 'telegram', 'getfeed', 'links.json'), encoding='utf-8'))
    except (OSError, ValueError):
        links = {}
    ko = {c[0]: c[2] for c in CATS}
    for k, v in links.items():
        key = f"{v.get('cat')}/{v.get('nid')}"
        if key in idx['kept'] or not v.get('pages'):
            continue
        kind = decide(ko.get(v.get('cat'), v.get('cat')), v.get('title'), v['pages'])
        if kind:
            row = {'kind': kind, 'title': v.get('title'), 'broker': v.get('broker'), 'date': v.get('day'), 'cat': ko.get(v.get('cat'), v.get('cat')),
                   'pages': v['pages'], 'url': f"https://stock.naver.com/research/{v.get('cat')}/{v.get('nid')}", 'via': 'telegram-getfeed',
                   'ledger_pdf': ('reports/' + v['pdf']) if v.get('pdf') else None, 'kept_at': NOW.isoformat(timespec='minutes')}
            idx['kept'][key] = row
            new.append(row)

    # 2) 네이버 리서치 목록
    cand = []
    for page_cat, api, cat_ko in CATS:
        try:
            for it in asyncio.run(scan(page_cat, api, since, 12 if a.days > 3 else 5)):
                key = f"{page_cat}/{it['nid']}"
                if key in idx['kept'] or key in idx['seen']:
                    continue
                t = (it.get('title') or '').strip()
                if not worth_download(cat_ko, t):
                    continue
                cand.append({'key': key, 'nid': str(it['nid']), 'cat': cat_ko, 'title': t, 'broker': it.get('brokerName', ''),
                             'date': str(it.get('writeDate')), 'item': it.get('itemName') or it.get('industryName') or '',
                             'url': f'https://stock.naver.com/research/{page_cat}/{it["nid"]}'})
        except Exception as e:
            print(f'{cat_ko}: 목록 읽기 실패 {type(e).__name__}')
    # 추천·인뎁스 단서가 있는 것 먼저, 그다음 산업·투자전략
    cand.sort(key=lambda r: r['date'], reverse=True)
    cand.sort(key=lambda r: 0 if (REC.search(r['title']) or DEEP.search(r['title'])) else 1 if r['cat'] == '산업분석' else 2)
    todo = cand[:a.max]
    urls = asyncio.run(pdf_urls(todo)) if todo else {}
    for r in todo:
        u = urls.get(r['nid'])
        if not u:
            fail += 1
            continue
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tf:
            tmp = tf.name
        try:
            data = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
            open(tmp, 'wb').write(data)
        except Exception:
            fail += 1
            os.unlink(tmp)
            continue
        checked += 1
        pg = pages_of(tmp)
        kind = decide(r['cat'], r['title'], pg)
        idx['seen'][r['key']] = {'pages': pg, 'at': NOW.strftime('%Y-%m-%d')}
        if kind:
            folder = os.path.join(a.store, kind, r['date'][:7])
            os.makedirs(folder, exist_ok=True)
            f = os.path.join(folder, safe_name(f"{r['date']}_{r['broker']}_{r['title']}") + '.pdf')
            os.replace(tmp, f)
            row = {'kind': kind, 'title': r['title'], 'broker': r['broker'], 'date': r['date'], 'cat': r['cat'], 'item': r['item'],
                   'pages': pg, 'url': r['url'], 'pdf_url': u, 'server_pdf': os.path.relpath(f, a.store), 'via': 'naver',
                   'kept_at': NOW.isoformat(timespec='minutes')}
            idx['kept'][r['key']] = row
            new.append(row)
        else:
            os.unlink(tmp)
    # 오래된 seen은 60일 뒤 지움(목록에서 사라짐)
    cut = (NOW - dt.timedelta(days=60)).strftime('%Y-%m-%d')
    idx['seen'] = {k: v for k, v in idx['seen'].items() if v.get('at', '') >= cut}
    idx['updated'] = NOW.isoformat(timespec='minutes')
    os.makedirs(os.path.dirname(idx_p), exist_ok=True)
    json.dump(idx, open(idx_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    day_p = os.path.join(os.path.dirname(idx_p), NOW.strftime('%Y-%m-%d') + '.json')
    old = []
    try:
        old = json.load(open(day_p, encoding='utf-8')).get('new', [])
    except (OSError, ValueError):
        pass
    json.dump({'date': NOW.strftime('%Y-%m-%d'), 'new': old + new}, open(day_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    by = {}
    for r in new:
        by[r['kind']] = by.get(r['kind'], 0) + 1
    print(f"후보 {len(cand)} · 쪽수 잰 원문 {checked} · 못 받음 {fail} · 새로 보관 {len(new)} {by} · 전체 보관 {len(idx['kept'])}")
    for r in new[:30]:
        print(f"  [{r['kind']}] {r['date']} {r['broker']} {r['title'][:50]} ({r['pages']}쪽)")
    gho = os.environ.get('GITHUB_OUTPUT')
    if gho:
        open(gho, 'a').write(f"kept={len(new)}\n")


if __name__ == '__main__':
    main()
