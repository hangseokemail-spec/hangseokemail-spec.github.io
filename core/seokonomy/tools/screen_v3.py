#!/usr/bin/env python3
"""석코노미 v3 화면 검사 — 발행 전에 실제 화면을 열어 본다(12/13 16:00 석스님 "코드 오류 보임… 앞으로 이런 일 없게").

하는 일: 저장소 뿌리를 작은 웹 서버로 띄우고, 호의 모든 탭을 세 크기(가로 1366×1024 · 세로 1024×1366 · 폰 390×844)로 연 뒤
  ① 화면 글과 ② 모든 '자세히·칼럼 전문·처음부터 읽기·앞으로 볼 것' 창의 글에서 코드가 새어 나온 흔적
     (undefined · NaN · {{ }} · tabindex=" 같은 속성 조각 · 태그 · &lt; · null · 숨은 자리표)을 찾고,
  ③ 가로 화면에서 카드의 단추가 카드 바닥에 잘리는지, ④ 자바스크립트 오류가 났는지 본다.
쓰기: python3 core/seokonomy/tools/screen_v3.py [--issue 2026-12-12] [--root .]
      하나라도 걸리면 끝 코드 1 — 잠금·발행 전에 고친다. playwright(크로미움)가 필요하다.
"""
import argparse
import asyncio
import functools
import http.server
import json
import os
import re
import socket
import sys
import threading

BAD = re.compile(r'undefined|\[object|NaN|\{\{|\}\}|\w+="|">|</?\w+[ >]|&lt;|&amp;|\bnull\b|[\u0001\u0002]')
SIZES = {'가로': (1366, 1024), '세로': (1024, 1366), '폰': (390, 844)}


def serve(root):
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Quiet, directory=root)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{port}'


async def run(base, tabs, issue):
    from playwright.async_api import async_playwright
    probs = []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for size, (w, h) in SIZES.items():
            pg = await b.new_page(viewport={'width': w, 'height': h})
            errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            for t in tabs:
                await pg.goto(f'{base}/seokonomy/?d={issue}#{t}' if issue else f'{base}/seokonomy/#{t}')
                await pg.wait_for_timeout(1800)
                body = await pg.evaluate("()=>document.querySelector('main, #view, body').innerText")
                for m in set(BAD.findall(body)):
                    probs.append(f'{size} {t} 화면: {m!r}')
                if size == '가로':
                    cut = await pg.evaluate("""()=>[...document.querySelectorAll('article.v3w:not(.tall) .v3-card')].filter(c=>c.offsetParent!==null).filter(c=>{const m=c.querySelector(':scope>.v3-more');return m&&m.getBoundingClientRect().bottom>c.getBoundingClientRect().bottom-4}).map(c=>(c.querySelector('h2')||c).innerText.slice(0,20))""")
                    probs += [f'{size} {t} 단추 잘림: {x}' for x in cut]
                n = await pg.locator('[data-ov]').count()
                for i in range(n):
                    el = pg.locator('[data-ov]').nth(i)
                    if not await el.is_visible():
                        continue
                    lab = (await el.inner_text()).strip().replace('\n', ' ')[:18]
                    await el.click()
                    await pg.wait_for_timeout(350)
                    txt = await pg.evaluate("()=>{const o=document.querySelector('#v3full.on')||document.querySelector('#v3ov.on');return o?o.innerText:''}")
                    if not txt.strip():
                        probs.append(f'{size} {t} 창이 비었음: {lab}')
                    for m in set(BAD.findall(txt)):
                        probs.append(f'{size} {t} 창 「{lab}」: {m!r}')
                    await pg.evaluate("()=>document.querySelectorAll('#v3full,#v3ov').forEach(o=>o.classList.remove('on'))")
            probs += [f'{size} 자바스크립트 오류: {e[:120]}' for e in errs]
            await pg.close()
        await b.close()
    return probs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
    ap.add_argument('--issue', default='')
    a = ap.parse_args()
    ix = json.load(open(os.path.join(a.root, 'core', 'seokonomy', 'issues', 'index.json')))
    date = a.issue or ix['issues'][0]['date']
    d = json.load(open(os.path.join(a.root, 'core', 'seokonomy', 'issues', f'{date}.json')))
    tabs = [t['id'] for t in d.get('tabs', [])]
    probs = asyncio.run(run(serve(a.root), tabs, a.issue))
    print(f'## 석코노미 화면 검사 — {date} · 탭 {len(tabs)} · 크기 {len(SIZES)} · 걸림 {len(probs)}')
    for x in probs:
        print('-', x)
    sys.exit(1 if probs else 0)


if __name__ == '__main__':
    main()
