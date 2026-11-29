#!/usr/bin/env python3
"""서울 서버에서 증권사 사이트가 열리는지 한 번 시험(삼성·미래에셋·한화·KB). 결과: core/mp/probe/result.json"""
import asyncio, json, os, re, urllib.request
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'result.json')
R = {}
def get(name, url):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30)
        b = r.read(); R[name] = {'status': r.status, 'type': r.headers.get('Content-Type'), 'bytes': len(b), 'pdf': b[:4] == b'%PDF'}
    except Exception as e:
        R[name] = {'error': str(e)[:200]}
get('samsung_pdf', 'https://samsungpop.com/common.do?cmd=down&contentType=application%2Fpdf&fileName=3020%2F2026062907414311K_02_01.pdf&inlineYn=Y&saveKey=research.pdf')
get('mirae_pdf', 'https://securities.miraeasset.com/bbs/maildownload/20261030174045183_156')

async def pages():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, url in [('samsung_research', 'https://www.samsungpop.com/?MENU_CODE=M1231752589437'),
                          ('mirae_list', 'https://securities.miraeasset.com/bbs/board/message/list.do?categoryId=1539'),
                          ('hanwha_research', 'https://www.hanwhawm.com/main/research/main/list.cmd'),
                          ('kb_research', 'https://rc.kbsec.com/')]:
            pg = await b.new_page(locale='ko-KR')
            try:
                r = await pg.goto(url, wait_until='networkidle', timeout=45000); await pg.wait_for_timeout(2500)
                txt = await pg.evaluate('document.body ? document.body.innerText : ""')
                links = await pg.evaluate("[...document.querySelectorAll('a')].map(a=>((a.innerText||'').trim().slice(0,60)+' | '+(a.getAttribute('href')||'').slice(0,140))).filter(s=>/전략|ETF|포트폴리오|Portfolio|Top|해외|글로벌|미국|MP|view|messageId|pdf/i.test(s)).slice(0,40)")
                R[name] = {'status': r.status if r else None, 'url': pg.url, 'text_len': len(txt), 'text_head': txt[:600], 'links': links}
            except Exception as e:
                R[name] = {'error': str(e)[:200]}
            await pg.close()
        await b.close()
asyncio.run(pages())
json.dump(R, open(OUT, 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ('status', 'bytes', 'pdf', 'text_len', 'error')} for k, v in R.items()}, ensure_ascii=False))
