#!/usr/bin/env python3
"""석스 브리프 화면 점검 — 고친 뒤 올리기 전에 돌린다(S1 설계 7절).

    python3 tools/brief_check.py                       # 판: 공개 목록 → 시험 판 → 개발용 가짜 판 순서로 찾음
    python3 tools/brief_check.py --file core/brief/sample/2026-12-08.json
    python3 tools/brief_check.py --tabs front,brief    # 탭만 골라서
    python3 tools/brief_check.py --all                 # 좋음 줄까지 출력

이 저장소 맨 위를 작은 서버로 띄우고, 로컬에 없는 파일(/seoks/·풍향계·모델 자료 등)은 seoks.app에서 받아 준다.
폭 1440·820·390 × 탭 5(Front·Brief·Wind·Chart·Models)마다 확인:
  - 콘솔 오류·페이지 오류 0
  - 가로 넘침 0
  - 숫자 토큰 미치환 0 — 화면 글에 '{{'·'⟦'가 남거나, 판에 없는 숫자 키(.n.miss)
  - Front: 핫이슈 7~12 · 반대로 보면 (12/8 12:25 석스님 — 증권가 칸 폐지)
  - Front·Brief를 열 때 chart/data 요청 0(Chart를 누르기 전에는 차트 자료를 받지 않는다)
화면은 /tmp/brief_check/<폭>_<탭>.png.
"""
import asyncio, http.server, os, socketserver, sys, threading, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = '/tmp/brief_check'
REMOTE = os.environ.get('BRIEF_REMOTE', 'https://seoks.app')
SIZES = [(1440, 900, False), (820, 1180, True), (390, 844, True)]
TABS = ['front', 'brief', 'flow', 'desk', 'chart']   # 12/8 Models 탭 → Desk, Wind 탭 → Flow(A안)
CACHE = {}


def pick_file():
    for p in ['core/brief/editions/index.json', 'core/brief/sample/2026-12-08.json']:
        if os.path.exists(os.path.join(ROOT, p)):
            return None if p.endswith('index.json') else p
    return None


def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=ROOT, **k)

        def log_message(self, *a):
            pass

        def do_GET(self):
            path = self.path.split('?')[0].split('#')[0]
            local = os.path.join(ROOT, urllib.request.url2pathname(path).lstrip('/'))
            if os.path.isdir(local):
                local = os.path.join(local, 'index.html')
            if os.path.exists(local):
                return super().do_GET()
            if path not in CACHE:  # 로컬에 없으면 실제 사이트에서
                try:
                    with urllib.request.urlopen(urllib.request.Request(REMOTE + path, headers={'User-Agent': 'Mozilla/5.0 (brief-check)'}), timeout=20) as r:
                        CACHE[path] = (r.status, r.headers.get('Content-Type', 'application/octet-stream'), r.read())
                except urllib.error.HTTPError as e:
                    CACHE[path] = (e.code, 'text/plain', b'')
                except Exception:
                    CACHE[path] = (502, 'text/plain', b'')
            st, ct, body = CACHE[path]
            self.send_response(st)
            self.send_header('Content-Type', ct)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    class S(socketserver.ThreadingMixIn, socketserver.TCPServer):
        daemon_threads = True
        allow_reuse_address = True
    httpd = S(('127.0.0.1', 0), H)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{httpd.server_address[1]}'


MEASURE = """(tab) => {
  const v = document.querySelector('#v-' + tab), txt = v ? v.innerText : '';
  return {
    hscroll: document.documentElement.scrollWidth > innerWidth + 1,
    sw: document.documentElement.scrollWidth,
    raw: (txt.match(/\\{\\{|⟦/g) || []).length,
    miss: v ? v.querySelectorAll('.n.miss').length : 0,
    hot: document.querySelectorAll('#v-front .bf-hot').length,
    street: document.querySelectorAll('#v-front .bf-st').length,
    contra: !!document.querySelector('#v-front .bf-contra'),
    empty: v ? (v.innerText.trim().length < 20) : true,
  };
}"""


async def main(argv):
    from playwright.async_api import async_playwright
    os.makedirs(OUT, exist_ok=True)
    verbose = '--all' in argv
    file = argv[argv.index('--file') + 1] if '--file' in argv else pick_file()
    tabs = argv[argv.index('--tabs') + 1].split(',') if '--tabs' in argv else TABS
    base = os.environ.get('CHECK_URL') or serve()
    q = f'?file=/{file}' if file else ''
    print(f'판: {file or "core/brief/editions (공개 목록)"} · 서버 {base}')
    problems = ok = 0
    async with async_playwright() as p:
        try:
            b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
        except Exception:
            b = await p.chromium.launch(args=['--no-sandbox'])
        for w, h, mobile in SIZES:
            for tab in tabs:
                ctx = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile)
                page = await ctx.new_page()
                errs, reqs = [], []
                page.on('console', lambda m, errs=errs: errs.append(m.text) if m.type == 'error' else None)
                page.on('pageerror', lambda e, errs=errs: errs.append('페이지 오류: ' + str(e)))
                page.on('request', lambda r, reqs=reqs: reqs.append(r.url))
                page.on('response', lambda r, errs=errs: errs.append(f'{r.status} {r.url.replace(base, "")}') if r.status >= 400 else None)
                await page.goto(f'{base}/brief/{q}#{tab}', wait_until='networkidle', timeout=60000)
                await page.wait_for_timeout(2500 if tab in ('brief', 'flow', 'desk', 'chart') else 600)
                m = await page.evaluate(MEASURE, tab)
                await page.screenshot(path=f'{OUT}/{w}_{tab}.png', full_page=False)
                # 외부 글꼴 등 제3자 실패는 따로(화면 오류로 세지 않음)
                errs = [e for e in errs if 'fonts.g' not in e and 'jsdelivr' not in e and 'Failed to load resource' not in e and 'home.js' not in e]
                bad = []
                if errs: bad.append(f'콘솔 오류 {len(errs)}: ' + ' | '.join(e[:120] for e in errs[:3]))
                if m['hscroll']: bad.append(f'가로 넘침 {m["sw"]}px')
                if m['raw']: bad.append(f'숫자 토큰 미치환 {m["raw"]}')
                if m['miss']: bad.append(f'판에 없는 숫자 키 {m["miss"]}')
                if m['empty']: bad.append('화면이 비어 있음')
                if tab == 'front':
                    if not 7 <= m['hot'] <= 12: bad.append(f'핫이슈 {m["hot"]}건(7~12이어야)')
                    if not m['contra']: bad.append('반대로 보면 없음')
                if tab in ('front', 'brief'):
                    # 코드 칸(desk.js)이 쓰는 sectors·market_turn은 허용 — 무거운 TOP10·종목 자료만 막는다
                    ch = [u for u in reqs if '/chart/data/' in u and not any(k in u for k in ('sectors.json', 'market_turn.json', 'turn_stats.json'))]
                    if ch: bad.append(f'Chart 누르기 전 chart 자료 요청 {len(ch)}')
                if bad:
                    problems += len(bad)
                    print(f'✗ {w:>4} {tab:<7} ' + ' · '.join(bad))
                else:
                    ok += 1
                    if verbose:
                        print(f'✓ {w:>4} {tab:<7} 좋음' + (f' (핫이슈 {m["hot"]})' if tab == 'front' else ''))
                await ctx.close()
        # 자료실·석코노미(빈 틀) — 오류·가로 넘침만
        if '--tabs' not in argv:
            for w, h, mobile in SIZES:
                for path in ('/shelf/', '/seokonomy/#story', '/seokonomy/#next'):
                    ctx = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile)
                    page = await ctx.new_page()
                    errs = []
                    page.on('pageerror', lambda e, errs=errs: errs.append('페이지 오류: ' + str(e)))
                    page.on('response', lambda r, errs=errs: errs.append(f'{r.status} {r.url.replace(base, "")}') if r.status >= 400 and 'core/seokonomy/issues/' not in r.url else None)
                    await page.goto(base + path, wait_until='networkidle', timeout=60000)
                    await page.wait_for_timeout(400)
                    m = await page.evaluate("() => ({hs: document.documentElement.scrollWidth > innerWidth + 1, sw: document.documentElement.scrollWidth, raw: (document.body.innerText.match(/\\{\\{|⟦/g) || []).length})")
                    bad = ([f'오류 {len(errs)}: ' + ' | '.join(e[:100] for e in errs[:3])] if errs else []) + ([f'가로 넘침 {m["sw"]}px'] if m['hs'] else []) + ([f'숫자 토큰 미치환 {m["raw"]}'] if m['raw'] else [])
                    if bad:
                        problems += len(bad); print(f'✗ {w:>4} {path:<18} ' + ' · '.join(bad))
                    else:
                        ok += 1
                        if verbose: print(f'✓ {w:>4} {path:<18} 좋음')
                    await ctx.close()
        await b.close()
    print(f'합계: 좋음 {ok} · 문제 {problems} (폭 {len(SIZES)} × 탭 {len(tabs)}' + (' + 자료실·석코노미 9' if '--tabs' not in argv else '') + f') · 화면 {OUT}/')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(asyncio.run(main(sys.argv[1:])))
