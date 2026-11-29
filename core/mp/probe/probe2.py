#!/usr/bin/env python3
"""Street MP 넓히기 시험(2026-11-30 선생님 "street mp 자료가 너무 허접한데? 3곳밖예 없어?") — 서울 서버에서 한 번.
1) 네이버 리서치 목록(투자전략·데일리·해외/산업이 있으면 그것도)을 최근 약 90일 내려 읽어, 모델 포트·추천 목록다운 제목을 증권사별로 모은다.
2) 삼성(samsungpop) 리서치 화면을 **운영 시간에** 열어 목록·PDF 요청 주소를 모은다(밤 9시~아침 7시 30분은 사이트가 닫힘 — 지금까지 21:47·23:47 수집이 늘 닫힌 때였음).
3) 미래에셋 리서치 게시판을 오래 기다려 화면이 받아 오는 목록 요청(XHR)을 모은다.
결과: core/mp/probe/result2.json (제목·증권사·날짜·주소만)
"""
import asyncio, json, os, re

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'result2.json')
KW = re.compile(r'Top\s*Pick|TOP\s*PICK|탑픽|Top\s*\d+|포트폴리오|Portfolio|PORTFOLIO|\bMP\b|모델\s*포트|Watch\s*List|Watchlist|추천\s*종목|최선호|관심\s*종목|Best|BEST|Picks|유망\s*종목|월간\s*전략|해외\s*주식|미국\s*주식|글로벌\s*주식|ETF', re.I)
R = {'naver': {}, 'naver_hits': {}, 'samsung': {}, 'mirae': {}, 'hankyung': {}}


async def naver(p):
    b = await p.chromium.launch()
    for cat in ('invest', 'daily', 'global', 'overseas', 'industry'):
        items = {}
        pg = await b.new_page(locale='ko-KR')

        async def on(r):
            if '/researches/v2/' in r.url:
                try:
                    for it in (await r.json()).get('items', []):
                        items[it.get('nid')] = {k: it.get(k) for k in ('nid', 'title', 'brokerName', 'writeDate', 'researchDate', 'date', 'regDate') if it.get(k)}
                except Exception:
                    pass
        pg.on('response', lambda r: asyncio.ensure_future(on(r)))
        try:
            await pg.goto(f'https://stock.naver.com/research/{cat}', wait_until='networkidle', timeout=60000)
            for _ in range(40):
                await pg.mouse.wheel(0, 30000)
                await pg.wait_for_timeout(700)
            await pg.wait_for_timeout(1500)
            R['naver'][cat] = {'n': len(items), 'url': pg.url}
        except Exception as e:
            R['naver'][cat] = {'error': str(e)[:160], 'n': len(items)}
        await pg.close()
        for it in items.values():
            t = it.get('title') or ''
            if KW.search(t):
                br = it.get('brokerName') or '?'
                R['naver_hits'].setdefault(br, []).append({'cat': cat, 'title': t[:90], 'nid': it.get('nid'),
                                                           'date': it.get('writeDate') or it.get('researchDate') or it.get('date') or it.get('regDate')})
    await b.close()


async def site(p, key, url, wait_ms, pat):
    b = await p.chromium.launch()
    pg = await b.new_page(locale='ko-KR')
    reqs = []
    pg.on('request', lambda r: reqs.append(r.url) if re.search(pat, r.url, re.I) else None)
    try:
        r = await pg.goto(url, wait_until='load', timeout=60000)
        await pg.wait_for_timeout(wait_ms)
        txt = await pg.evaluate('document.body ? document.body.innerText : ""')
        links = await pg.evaluate("[...document.querySelectorAll('a')].map(a=>((a.innerText||'').trim().slice(0,70)+' | '+(a.getAttribute('href')||a.getAttribute('onclick')||'').slice(0,160))).filter(s=>/Top|Pick|포트폴리오|Portfolio|ETF|해외|글로벌|미국|전략|pdf|down|view|detail/i.test(s)).slice(0,80)")
        R[key] = {'status': r.status if r else None, 'url': pg.url, 'text_len': len(txt), 'text_head': txt[:1500], 'links': links, 'requests': reqs[:80]}
    except Exception as e:
        R[key] = {'error': str(e)[:200], 'requests': reqs[:40]}
    await b.close()


async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        await naver(p)
        await site(p, 'samsung', 'https://www.samsungpop.com/?MENU_CODE=M1231752589437', 9000, r'research|\.pdf|common\.do|board|list|json')
        await site(p, 'samsung_global', 'https://www.samsungpop.com/?MENU_CODE=M1231752590001', 9000, r'research|\.pdf|common\.do|board|list|json')
        await site(p, 'hankyung', 'https://markets.hankyung.com/consensus', 9000, r'consensus|pdf|list|json|api')  # 한경 컨센서스(모든 증권사 리포트·PDF) — 11/30 깃허브 조사에서 찾은 원천
        await site(p, 'mirae', 'https://securities.miraeasset.com/bbs/board/message/list.do?categoryId=1539', 15000, r'list|json|board|message|ajax')
    for br in R['naver_hits']:
        R['naver_hits'][br].sort(key=lambda x: str(x.get('date')), reverse=True)
    json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({'naver': R['naver'], 'hits': {k: len(v) for k, v in R['naver_hits'].items()},
                      'samsung': {k: R['samsung'].get(k) for k in ('status', 'text_len', 'error')},
                      'mirae': {k: R['mirae'].get(k) for k in ('status', 'text_len', 'error')},
                      'hankyung': {k: R['hankyung'].get(k) for k in ('status', 'text_len', 'error')}}, ensure_ascii=False))


asyncio.run(main())
