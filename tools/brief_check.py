#!/usr/bin/env python3
"""석스 브리프 화면 점검(12/7, S1 7절) — 고친 뒤·올리기 전에 돌린다.

    python3 tools/brief_check.py                       # 1440·820·390 × 탭 5, 공개 판(core/brief/editions/)으로
    python3 tools/brief_check.py --sample 2026-12-08   # 시험 판(core/brief/sample/<날짜>.json)으로
    python3 tools/brief_check.py --overlay /tmp/ov     # 그 폴더 파일을 저장소 파일보다 먼저(커밋 안 한 시험 판 끼우기)
    python3 tools/brief_check.py --tabs front,brief    # 탭 일부만

tools/check.py처럼 저장소 맨 위를 작은 서버로 띄운다. 저장소에 없는 파일(/seoks/ 풍향계 자료 등)은 seoks.app에서 받아 준다.
확인하는 것:
  - 자바스크립트 오류 0(콘솔 error·pageerror)
  - 가로 넘침 0
  - Front: 핫이슈 8 · 증권가 1장 이상 · 반대로 보면 · 손 숫자 대신 남은 토큰(⟦ ⟧·{{ }}) 0 · 넓은 화면은 의미 칸이 사실 칸보다 넓음
  - Chart 탭을 누르기 전까지 /chart/ 요청 0(첫 화면이 Chart 자료를 받지 않음)
화면은 /tmp/brief_check/<너비>_<탭>.png
"""
import argparse, asyncio, functools, http.server, os, socketserver, ssl, sys, threading, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = '/tmp/brief_check'
SIZES = [(1440, 900, False), (820, 1180, True), (390, 844, True)]
TABS = ['front', 'brief', 'chart', 'wind', 'models']  # Wind도 /chart/data/market_turn.json을 읽으므로 Chart 점검을 Wind보다 먼저
REMOTE = 'https://seoks.app'


def ssl_ctx():
    ca = os.path.expanduser('~/.ccr/ca-bundle.crt')
    return ssl.create_default_context(cafile=ca) if os.path.exists(ca) else ssl.create_default_context()


def serve(overlay):
    ctx = ssl_ctx()
    cache = {}

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def translate_path(self, path):
            p = super().translate_path(path)
            if path.split('?')[0] == '/chart/view.html' and not os.path.exists(p):  # 배포 때 복사하는 종목 창 — 로컬은 원본으로
                p = os.path.join(ROOT, 'chart', 'index.html')
            if overlay:
                rel = os.path.relpath(p, ROOT)
                o = os.path.join(overlay, rel)
                if os.path.exists(o):
                    return o
            return p

        def do_GET(self):
            p = self.translate_path(self.path)
            if os.path.exists(p):
                return super().do_GET()
            u = REMOTE + self.path.split('?')[0]
            try:
                if u not in cache:
                    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'brief-check'}), timeout=20, context=ctx) as r:
                        cache[u] = (r.status, r.headers.get('Content-Type', 'application/octet-stream'), r.read())
                st, ct, body = cache[u]
            except Exception:
                st, ct, body = 404, 'text/plain', b''
            self.send_response(st)
            self.send_header('Content-Type', ct)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{httpd.server_address[1]}/'


FRONT = """() => {
  const q = s => [...document.querySelectorAll(s)];
  const txt = document.querySelector('#v-front').innerText;
  const f = document.querySelector('.hot[open] .fact'), m = document.querySelector('.hot[open] .mean');
  return {hot: q('#v-front .hot').length, street: q('#v-front .st').length, contra: !!document.querySelector('#v-front .contra'),
    meaning: !!document.querySelector('#v-front .meaning .head'), tokens: (txt.match(/⟦|\\{\\{/g) || []).length,
    fw: f ? Math.round(f.getBoundingClientRect().width) : 0, mw: m ? Math.round(m.getBoundingClientRect().width) : 0};
}"""


async def main(a):
    from playwright.async_api import async_playwright
    os.makedirs(OUT, exist_ok=True)
    base = os.environ.get('CHECK_URL') or serve(a.overlay)
    q = f'?sample={a.sample}' if a.sample else ''
    tabs = [t for t in TABS if t in a.tabs.split(',')] if a.tabs else TABS
    bad = 0
    async with async_playwright() as p:
        try:
            b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
        except Exception:
            b = await p.chromium.launch(args=['--no-sandbox'])
        for w, h, mobile in SIZES:
            ctx = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile)
            page = await ctx.new_page()
            errs, reqs = [], []
            page.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('request', lambda r: reqs.append(r.url))
            await page.goto(base + 'brief/' + q + '#front', wait_until='networkidle')
            for t in tabs:
                n0 = len(errs)
                if t == 'chart':
                    pre = [u for u in reqs if '/chart/' in u]
                await page.evaluate(f"location.hash = '{t}'")
                try:
                    await page.wait_for_load_state('networkidle', timeout=15000)
                except Exception:
                    pass
                await page.wait_for_timeout(1200 if t in ('wind', 'models', 'chart') else 300)
                hs = await page.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
                filled = await page.evaluate(f"document.querySelector('#v-{t}').innerText.trim().length")
                line, prob = [], []
                if hs:
                    prob.append('가로 넘침')
                if not filled:
                    prob.append('빈 탭')
                if t == 'front':
                    r = await page.evaluate(FRONT)
                    line.append(f"핫이슈 {r['hot']} · 증권가 {r['street']} · 반대 {'O' if r['contra'] else 'X'} · 토큰 {r['tokens']}")
                    if r['hot'] != 8: prob.append('핫이슈 8 아님')
                    if r['street'] < 1: prob.append('증권가 없음')
                    if not r['contra']: prob.append('반대로 보면 없음')
                    if not r['meaning']: prob.append('오늘의 의미 없음')
                    if r['tokens']: prob.append('남은 토큰')
                    if w > 900 and r['mw'] and r['mw'] <= r['fw']: prob.append(f"의미 칸({r['mw']})이 사실 칸({r['fw']})보다 좁음")
                if t == 'chart' and pre:
                    prob.append(f'Chart 전 /chart/ 요청 {len(pre)}')
                e = errs[n0:]
                if e:
                    prob.append(f'오류 {len(e)}: ' + ' | '.join(x[:120] for x in e[:3]))
                await page.screenshot(path=f'{OUT}/{w}_{t}.png', full_page=False)
                bad += bool(prob)
                if prob or a.all:
                    print(f"{w:>4} {t:<7} {'문제 ' + ' / '.join(prob) if prob else '좋음'}{'  (' + ' '.join(line) + ')' if line else ''}")
                elif line:
                    print(f"{w:>4} {t:<7} 좋음  ({' '.join(line)})")
            if not a.tabs:  # 곁 페이지: 자료실·석코노미(오류·가로 넘침만)
                for pg in ('shelf/', 'seokonomy/'):
                    n0 = len(errs)
                    await page.goto(base + pg, wait_until='networkidle')
                    await page.wait_for_timeout(300)
                    hs = await page.evaluate('document.documentElement.scrollWidth > innerWidth + 1')
                    e = errs[n0:]
                    prob = (['가로 넘침'] if hs else []) + ([f'오류 {len(e)}: ' + ' | '.join(x[:120] for x in e[:3])] if e else [])
                    await page.screenshot(path=f"{OUT}/{w}_{pg.strip('/')}.png")
                    bad += bool(prob)
                    if prob or a.all:
                        print(f"{w:>4} {pg:<11} {'문제 ' + ' / '.join(prob) if prob else '좋음'}")
            await ctx.close()
        await b.close()
    print(f'합계: 문제 {bad}칸 / {len(SIZES) * len(tabs)}칸 · 화면 {OUT}/')
    return bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sample')
    ap.add_argument('--overlay')
    ap.add_argument('--tabs')
    ap.add_argument('--all', action='store_true')
    sys.exit(1 if asyncio.run(main(ap.parse_args())) else 0)
