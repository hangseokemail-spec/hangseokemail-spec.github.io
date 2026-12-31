#!/usr/bin/env python3
"""그날 많이 본 증권사 리포트 목록 — 코드만, 토큰 0.

텔레그램 '석학들의 마켓 (인)사이트 PRO'(@getfeed)가 매일 올리는 '데일리 리포트(조회수 순)'와 같은 목록을
원천(네이버 증권 리서치 공개 화면)에서 직접 만든다. 공개 저장소라 PDF는 쌓지 않고 제목·증권사·조회수·주소만 둔다.

  python3 core/reports/top.py              # 오늘(KST) 목록 → core/reports/daily/<날짜>.json, latest.json
  python3 core/reports/top.py 2026-11-27   # 그 날짜(목록에 남아 있는 동안)
"""
import asyncio, datetime as dt, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
KST = dt.timezone(dt.timedelta(hours=9))
DAY = sys.argv[1] if len(sys.argv) > 1 else dt.datetime.now(KST).date().isoformat()
# (화면 주소, 화면이 받아 오는 목록 이름, 한글 이름)
CATS = [('daily', 'market', '데일리'), ('invest', 'invest', '투자전략'), ('industry', 'industry', '산업분석'),
        ('company', 'company', '국내종목'), ('economy', 'economy', '경제분석'), ('debenture', 'debenture', '채권분석')]


async def scan(page_cat, api, scrolls=4):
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
                        items[it['nid']] = it
                except Exception:
                    pass
        pg.on('response', lambda r: asyncio.ensure_future(on(r)))
        await pg.goto(f'https://stock.naver.com/research/{page_cat}', wait_until='networkidle', timeout=60000)
        for _ in range(scrolls):
            if items and min(x['writeDate'] for x in items.values()) < DAY:
                break
            await pg.mouse.wheel(0, 30000)
            await pg.wait_for_timeout(900)
        await b.close()
    return list(items.values())


async def pdf_urls(rows):
    import naver_pdf
    from playwright.async_api import async_playwright
    out = {}
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for r in rows:
            pg = await b.new_page(locale='ko-KR')
            urls = []
            pg.on('request', lambda q: urls.append(q.url))
            try:
                await pg.goto(r['url'], wait_until='networkidle', timeout=60000)
                await pg.wait_for_timeout(2000)
            except Exception:
                pass
            out[r['nid']] = await naver_pdf.pdf_of(pg, urls)
            await pg.close()
        await b.close()
    return out


def save_pdfs(rows):
    """REPORT_PDF_DIR(서버: 비공개 seoks-ledger/reports)이 있으면 많이 본 리포트 원문을 남긴다."""
    d = os.environ.get('REPORT_PDF_DIR')
    if not d or not rows:
        return 0
    n = 0
    for nid, u in asyncio.run(pdf_urls(rows)).items():
        r = next(x for x in rows if x['nid'] == nid)
        if not u:
            continue
        r['pdf'] = u
        name = re.sub(r'[\\/:*?"<>|\s]+', '_', f"{DAY}_{r['broker']}_{r['title']}")[:120] + '.pdf'
        folder = os.path.join(d, DAY[:7])
        os.makedirs(folder, exist_ok=True)
        f = os.path.join(folder, name)
        if os.path.exists(f):
            continue
        try:
            open(f, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read())
            n += 1
        except Exception as e:
            print('원문 받기 실패', r['title'], e)
    return n


def main():
    rows = []
    for page_cat, api, ko in CATS:
        try:
            for it in asyncio.run(scan(page_cat, api)):
                if it.get('writeDate') == DAY:
                    rows.append({'cat': ko, 'nid': it['nid'], 'title': it.get('title', '').strip(),
                                 'broker': it.get('brokerName', ''), 'item': it.get('itemName') or it.get('industryName') or '',
                                 'views': int(it.get('readCount') or 0),
                                 'url': f'https://stock.naver.com/research/{page_cat}/{it["nid"]}'})
        except Exception as e:
            print(f'{ko}: 읽기 실패 {e}')
    rows.sort(key=lambda x: -x['views'])
    out = {'date': DAY, 'at': dt.datetime.now(KST).isoformat(timespec='minutes'), 'count': len(rows),
           'top10': [r for r in rows if r['cat'] != '국내종목'][:10], 'top10_company': [r for r in rows if r['cat'] == '국내종목'][:10], 'all': rows}
    saved = save_pdfs(out['top10'] + out['top10_company'])
    os.makedirs(os.path.join(ROOT, 'daily'), exist_ok=True)
    for f in (os.path.join(ROOT, 'daily', f'{DAY}.json'), os.path.join(ROOT, 'latest.json')):
        json.dump(out, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{DAY}: 리포트 {len(rows)}건, 원문 저장 {saved}건')
    for i, r in enumerate(out['top10'], 1):
        print(f"{i:2}. [{r['cat']}] {r['broker']} — {r['title']} ({r['views']})")


if __name__ == '__main__':
    main()
