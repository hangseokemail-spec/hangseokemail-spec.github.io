#!/usr/bin/env python3
"""가판대 화면 점검 — 고친 뒤 올리기 전에 돌린다.

    python3 tools/check.py market     # 고친 탭만 (작업 중엔 이것)
    python3 tools/check.py            # 기기 7가지 × 탭 전부 (올리기 직전에 한 번)
    python3 tools/check.py --all      # '좋음' 줄까지 모두 출력(기본은 문제·넘침 줄과 합계만)

이 저장소 맨 위를 작은 서버로 띄우고(가판대 파일은 내 컴퓨터 것, 각 프로그램 데이터는 실제 사이트 것),
휴대폰·태블릿·PC 크기마다 탭을 하나씩 눌러 아래를 확인한다.
  - 자바스크립트 오류가 없는가
  - 앱마다 칸 가운데와 이름을 누르면 그 앱이 열리는가, 누르는 칸이 44px보다 작지 않은가
  - 이름이 칸 밖으로 넘치지 않는가, 그림이 빠지지 않았는가, 자료를 읽었는가
  - 머리줄이 겹치거나 화면이 가로로 넘치지 않는가
  - '전체' 탭에 projects.json의 앱이 하나도 빠짐없이 있는가, 탭 주소 다섯 쪽이 맨 위와 같은가
화면은 /tmp/hub_check/<기기>_<탭>.png 로 남는다(Read로 열어 눈으로 본다).
필요한 것: pip install playwright && playwright install chromium
"""
import asyncio, datetime, functools, http.server, json, os, socketserver, subprocess, sys, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = '/tmp/hub_check'
DEVICES = [  # 이름, 너비, 높이, 휴대 기기
    ('pc', 1280, 900, False), ('laptop', 1366, 768, False), ('wide', 1536, 864, False),
    ('tab_v', 820, 1180, True), ('tab_h', 1180, 820, True), ('ipadpro13_v', 1032, 1376, True), ('ipadpro13_h', 1376, 1032, True), ('ipadpro11_v', 834, 1210, True), ('ipadpro11_h', 1210, 834, True), ('phone_v', 390, 844, True), ('phone_h', 844, 390, True),
]
MEASURE = """() => {
  const W = innerWidth, H = innerHeight, cells = [...document.querySelectorAll('.st .it')], box = (e) => e.getBoundingClientRect();
  const over = [], miss = [], small = [];
  const nameOf = (e) => document.querySelector(`.nm2[data-for="${e.dataset.id}"]`) || e.querySelector('.n') || e;
  cells.forEach((e) => {
    const r = box(e), n = nameOf(e), q = box(n), id = e.dataset.id;
    if (Math.min(r.width, r.height) < 43.5) small.push(id);
    if (n !== e && (q.left < r.left - 4 || q.right > r.right + 4 || q.bottom > r.bottom + 4)) over.push(id);
    for (const [x, y] of [[r.x + r.width / 2, r.y + r.height / 2], [q.x + q.width / 2, q.y + q.height / 2]]) {
      if (y > H || y < 0) continue;   // 휴대폰 '전체'는 내려서 본다
      const t = document.elementFromPoint(x, y), a = t && t.closest('.it');
      if (!a || a.dataset.id !== id) miss.push(id + '>' + (a ? a.dataset.id : '빈 곳'));
    }
  });
  const broken = [...document.querySelectorAll('.st img')].filter((i) => i.complete && !i.naturalWidth).map((i) => i.getAttribute('src'));
  const head = [...document.querySelector('#stand header').children].filter((x) => x.offsetWidth).map(box);
  return { n: cells.length, over, miss, small, broken, bad: cells.filter((e) => /읽지 못했어요/.test(e.dataset.st)).map((e) => e.dataset.id),
    head: head.some((r, i) => i && r.left < head[i - 1].right - 1), hscroll: document.documentElement.scrollWidth > W + 1 };
}"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    httpd = socketserver.TCPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{httpd.server_address[1]}/'


async def main(only, verbose=False):
    from playwright.async_api import async_playwright
    os.makedirs(OUT, exist_ok=True)
    url = os.environ.get('CHECK_URL') or serve()  # 다른 저장소 자료까지 보려면 CHECK_URL로 프록시
    async with async_playwright() as p:
        try:
            b = await p.chromium.launch(channel='chrome', args=['--no-sandbox'])
        except Exception:
            b = await p.chromium.launch(args=['--no-sandbox'])
        problems = subprocess.call([sys.executable, os.path.join(ROOT, 'tools', 'copy_tabs.py'), '--check'])
        ok = 0
        want = len([p for p in json.load(open(os.path.join(ROOT, 'projects.json'), encoding='utf-8'))['projects'] if not p.get('hidden') and not (p.get('from') and datetime.datetime.now(datetime.timezone.utc) < datetime.datetime.fromisoformat(p['from']))])
        gate = asyncio.Semaphore(4)   # 기기 넷씩 함께

        async def one(name, w, h, mobile):
            nonlocal problems, ok
            async with gate:
                ctx = await b.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                                          device_scale_factor=2 if mobile else 1, locale='ko-KR', timezone_id='Asia/Seoul')
                pg = await ctx.new_page()
                errs = []
                pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto(url + os.environ.get('CHECK_PATH', ''), wait_until='networkidle', timeout=60000)  # 11/28 오후: 맨 위가 다시 가판대(섹션 다섯). 섹션 주소는 CHECK_PATH=bio/ 처럼
                await pg.wait_for_selector('#stand[data-ready]', timeout=30000)
                tabs = await pg.evaluate("() => [...document.querySelectorAll('.tab')].map(b => b.dataset.tab)")
                for t in tabs:
                    if only and t != only:
                        continue
                    await pg.click(f'.tab[data-tab="{t}"]')
                    await pg.wait_for_timeout(1300)   # 들어오는 움직임이 끝난 뒤에 잰다
                    await pg.mouse.move(1, 1)
                    await pg.wait_for_timeout(300)
                    m = await pg.evaluate(MEASURE)
                    await pg.screenshot(path=f'{OUT}/{name}_{t}.png')
                    flags = [f'{k} {" ".join(m[v])}' for k, v in (('이름 넘침', 'over'), ('다른 앱이 눌림', 'miss'), ('칸이 작음', 'small'), ('그림 없음', 'broken'), ('자료 못 읽음', 'bad')) if m[v]]
                    if m['head']: flags.append('머리줄 겹침')
                    if m['hscroll']: flags.append('가로 넘침')
                    if t == 'all' and m['n'] != want: flags.append(f"앱 {m['n']}개(목록은 {want}개)")
                    problems += bool(flags)
                    ok += not flags
                    if flags or verbose:
                        print(f"{name:8} {t:9} 앱 {m['n']} · {' · '.join(flags) or '좋음'}")
                if errs:
                    problems += 1
                    print(f'{name:8} 오류: {errs[:3]}')
                await ctx.close()

        await asyncio.gather(*(one(*d) for d in DEVICES))
        await b.close()
    print(f'화면: {OUT}/  ·  좋음 {ok}칸 · 꼭 고칠 문제 {problems}건')


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    asyncio.run(main(args[0] if args else None, '--all' in sys.argv))
