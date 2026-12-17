#!/usr/bin/env python3
"""공용 사용자 점검 도구 — 어느 앱·게임이든 사람처럼 열고 눌러 본다(2026-12-18, 스킬 seoks-dev 4절).

    python3 core/tools/userflow.py https://omok.seoks.app/            # 주소
    python3 core/tools/userflow.py city-monster                        # 저장소 안 폴더(작은 서버로 띄움)
    python3 core/tools/userflow.py play --devices ipad,phone,pc --flow 흐름.json --out /tmp/userflow

기기(기본 ipad,phone,pc — tools/check.py DEVICES 재사용):
  ipad  = 아이패드 프로 11·13 세로·가로 4가지(먼저) · phone = 390×844 · pc = 1280×900
  check.py 기기 이름(tab_v·phone_h·laptop …)을 그대로 써도 된다.

기기마다 하는 일
  1. 연다 → 콘솔 error·pageerror·실패 요청(4xx·5xx·끊김)을 모은다. 다른 도메인 실패는 '외부'로 따로(참고, 문제 아님).
  2. 가로 넘침(문서 너비 > 창 너비).
  3. 보이는 button·[role=button]·.tab 을 차례로 눌러(최대 --max-clicks, 기본 40) 화면 변화(DOM 해시, 움직임이 없는
     화면이면 화면 그림 해시도)를 본다. 새 창·외부 주소·'삭제·결제·탈퇴·구매·로그아웃·초기화'가 든 단추는 건너뛴다.
     누른 뒤 다른 쪽으로 넘어가면 처음 주소로 돌아온다. 사라진 단추는 처음 화면을 다시 열어 한 번 더 찾는다.
  4. 스크린샷 <out>/<기기>_<n>.png (0 = 처음 화면, 그 뒤 반응한 단추 몇 장 — --shots, 기본 4).
  5. --flow 흐름.json 이 있으면 새 화면에서 차례로 돌려 단계마다 통과·실패:
     [{"goto":"/"},{"click":"text=시작"},{"fill":["#name","테스트"]},{"press":["#name","Enter"]},
      {"expect":"text=저장됨"},{"wait":800},{"shot":"저장 뒤"}]
     (goto의 '/'로 시작하는 주소는 점검 대상 기준, 실패한 단계 뒤는 건너뜀)
     --flow-first 면 흐름을 먼저 돌리고(입장·로그인) 그 뒤 화면의 단추를 누른다.
폴더 점검은 정적 파일만 띄우므로 앱 서버 API(/api/…)는 404가 난다 — --ignore '/api/' 로 참고(외부)로 돌린다.
끝에 기기별 한 줄 요약과 <out>/report.json. 문제(오류·같은 도메인 실패 요청·반응 없는 단추·넘침·흐름 실패) 0이면 끝 코드 0, 아니면 1.
필요한 것: playwright(파이썬) + chromium. 로그인 흐름의 비밀번호는 흐름 파일에 쓰지 말고 {"fill":["#pw","$ENV:UF_PW"]}처럼 환경 변수로.
"""
import argparse, asyncio, functools, hashlib, http.server, importlib.util, json, os, re, socketserver, sys, threading
from urllib.parse import urljoin, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 저장소 맨 위
FALLBACK_DEVICES = [
    ('pc', 1280, 900, False), ('ipadpro13_v', 1032, 1376, True), ('ipadpro13_h', 1376, 1032, True),
    ('ipadpro11_v', 834, 1210, True), ('ipadpro11_h', 1210, 834, True), ('phone_v', 390, 844, True),
]
ALIASES = {'ipad': ['ipadpro11_v', 'ipadpro11_h', 'ipadpro13_v', 'ipadpro13_h'], 'phone': ['phone_v'], 'pc': ['pc']}
DANGER = re.compile(r'삭제|결제|탈퇴|구매|로그아웃|초기화|지우기|delete|remove|pay|purchase|checkout|logout|sign ?out|reset', re.I)

MARK = """(max) => {
  const sel = 'button, [role=button], .tab';
  const vis = el => { const r = el.getBoundingClientRect(), s = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05; };
  const out = [];
  document.querySelectorAll('[data-uf]').forEach(el => el.removeAttribute('data-uf'));
  for (const el of document.querySelectorAll(sel)) {
    if (out.length >= max) break;
    if (!vis(el) || el.disabled || el.getAttribute('aria-disabled') === 'true') continue;
    const label = (el.innerText || el.getAttribute('aria-label') || el.title || el.id || el.className || el.tagName)
      .toString().replace(/\\s+/g, ' ').trim().slice(0, 40);
    const a = el.closest('a');
    const href = a ? a.getAttribute('href') || '' : '';
    const blank = a ? a.target === '_blank' : false;
    el.setAttribute('data-uf', out.length);
    out.push({ i: out.length, label, href, blank, tag: el.tagName.toLowerCase() });
  }
  return out;
}"""
DOMHASH = """() => { const s = document.body ? document.body.innerHTML : ''; let h = 0;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0;
  return h + ':' + s.length + ':' + location.href + ':' + Math.round(scrollY); }"""
HSCROLL = "() => document.documentElement.scrollWidth > innerWidth + 1 ? document.documentElement.scrollWidth - innerWidth : 0"


def load_devices():
    try:  # tools/check.py DEVICES 재사용(가판대 점검과 같은 크기)
        spec = importlib.util.spec_from_file_location('hub_check', os.path.join(ROOT, 'tools', 'check.py'))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return list(mod.DEVICES)
    except Exception:
        return FALLBACK_DEVICES


def pick_devices(arg):
    table = {d[0]: d for d in load_devices()}
    names = []
    for part in [p.strip() for p in arg.split(',') if p.strip()]:
        for n in ALIASES.get(part, [part]):
            if n not in table:
                sys.exit(f'모르는 기기: {n} (쓸 수 있는 것: ipad, phone, pc, {", ".join(table)})')
            if n not in names:
                names.append(n)
    return [table[n] for n in names]


def serve(directory):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    class Server(socketserver.ThreadingMixIn, socketserver.TCPServer):
        daemon_threads = True
        allow_reuse_address = True
    httpd = Server(('127.0.0.1', 0), functools.partial(Quiet, directory=directory))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{httpd.server_address[1]}/'


def resolve_target(target):
    """주소면 그대로, 폴더면 작은 서버. 저장소 안 폴더는 맨 위를 띄워 /core/… 같은 절대 경로도 살린다."""
    if re.match(r'https?://', target):
        return target
    path = os.path.abspath(target)
    if not os.path.isdir(path):
        sys.exit(f'주소도 폴더도 아님: {target}')
    if os.path.commonpath([path, ROOT]) == ROOT:
        rel = os.path.relpath(path, ROOT)
        return serve(ROOT) + ('' if rel == '.' else rel.strip('/') + '/')
    return serve(path)


def env_fill(v):
    if isinstance(v, str) and v.startswith('$ENV:'):
        return os.environ.get(v[5:], '')
    return v


class Watch:
    """한 화면에서 생기는 오류·실패 요청을 모은다(같은 도메인 = 문제, 다른 도메인 = 외부 참고)."""

    def __init__(self, origin, ignore=None):
        self.origin, self.errors, self.external, self.failed, self.dialogs = origin, [], [], [], []
        self.ignore = re.compile(ignore) if ignore else None

    def own(self, url):
        if url and self.ignore and self.ignore.search(url):
            return False  # --ignore(예 '/api/' — 폴더 점검엔 앱 서버가 없음)는 참고로만
        return not url or urlparse(url).netloc in ('', self.origin)

    def attach(self, pg):
        def on_console(m):
            if m.type != 'error':
                return
            loc = (m.location or {}).get('url', '')
            (self.errors if self.own(loc) else self.external).append(f'console: {m.text[:200]}')
        pg.on('console', on_console)
        pg.on('pageerror', lambda e: self.errors.append(f'pageerror: {str(e)[:200]}'))

        def on_resp(r):
            if r.status >= 400:
                (self.failed if self.own(r.url) else self.external).append(f'{r.status} {r.url[:160]}')
        pg.on('response', on_resp)

        def on_fail(req):
            if req.failure and 'ERR_ABORTED' in req.failure:
                return  # 화면을 옮기며 끊은 요청은 잡음
            (self.failed if self.own(req.url) else self.external).append(f'끊김 {req.url[:160]} ({req.failure})')
        pg.on('requestfailed', on_fail)

        async def on_dialog(d):
            self.dialogs.append(f'{d.type}: {d.message[:80]}')
            await d.dismiss()
        pg.on('dialog', on_dialog)


async def open_page(pg, url):
    try:
        await pg.goto(url, wait_until='load', timeout=30000)
    except Exception as e:
        return str(e)[:200]
    try:
        await pg.wait_for_load_state('networkidle', timeout=6000)
    except Exception:
        pass  # 계속 도는 요청(게임 소켓 등)이 있으면 그냥 넘어간다
    await pg.wait_for_timeout(800)
    return None


async def shot_hash(pg):
    return hashlib.md5(await pg.screenshot()).hexdigest()


async def sweep(pg, url, max_clicks, shots, out, dev, watch):
    """보이는 단추를 차례로 눌러 반응을 본다."""
    first = await shot_hash(pg)
    await pg.wait_for_timeout(500)
    animated = first != await shot_hash(pg)  # 저절로 움직이는 화면이면 그림 비교는 믿지 않는다
    items = await pg.evaluate(MARK, max_clicks)
    origin = urlparse(url).netloc
    res, n_shot = [], 0
    for it in items:
        rec = {'i': it['i'], 'label': it['label'] or it['tag']}
        href = it['href']
        if DANGER.search(it['label'] or ''):
            res.append({**rec, 'result': '건너뜀(위험 단추)'}); continue
        if it['blank'] or (href and re.match(r'https?://', href) and urlparse(href).netloc != origin):
            res.append({**rec, 'result': '건너뜀(새 창·외부 주소)'}); continue
        loc = f'[data-uf="{it["i"]}"]'
        if not await pg.locator(loc).count() or not await pg.locator(loc).first.is_visible():
            await open_page(pg, url)  # 앞 단추가 화면을 바꿨으면 처음 화면에서 다시 찾는다
            await pg.evaluate(MARK, max_clicks)
            if not await pg.locator(loc).count() or not await pg.locator(loc).first.is_visible():
                res.append({**rec, 'result': '못 찾음(앞 단추가 바꾼 화면)'}); continue
        try:  # 초점·마우스를 먼저 올려 두어 초점 테두리·hover 만으로 '반응'이 되지 않게
            await pg.locator(loc).first.hover(timeout=1500)
            await pg.locator(loc).first.focus(timeout=1500)
            await pg.wait_for_timeout(150)
        except Exception:
            pass
        before_dom = await pg.evaluate(DOMHASH)
        before_img = None if animated else await shot_hash(pg)
        before_dialogs = len(watch.dialogs)
        try:
            await pg.locator(loc).first.click(timeout=3000)
        except Exception as e:
            msg = str(e).split('\n')[0][:120]
            res.append({**rec, 'result': '못 누름', 'why': msg}); continue
        await pg.wait_for_timeout(450)
        try:
            after_dom = await pg.evaluate(DOMHASH)
        except Exception:
            after_dom = 'navigating'
        changed = after_dom != before_dom or len(watch.dialogs) > before_dialogs  # 알림창도 반응
        if not changed and before_img is not None:
            changed = await shot_hash(pg) != before_img
        moved = pg.url.split('#')[0] != url.split('#')[0]
        rec['result'] = '반응' if changed or moved else '반응 없음'
        if moved:
            rec['to'] = pg.url
        if changed and n_shot < shots:
            n_shot += 1
            await pg.screenshot(path=os.path.join(out, f'{dev}_{n_shot}.png'))
            rec['shot'] = f'{dev}_{n_shot}.png'
        res.append(rec)
        if moved:
            await open_page(pg, url)
            await pg.evaluate(MARK, max_clicks)
        else:
            await pg.keyboard.press('Escape')  # 열린 창·메뉴 닫기(안 닫혀도 다음 단추에서 다시 찾음)
    return res, animated


async def run_flow(pg, url, flow, out, dev):
    steps, broke = [], False
    for k, st in enumerate(flow, 1):
        (op, arg), = st.items()
        if broke:
            steps.append({'n': k, 'op': op, 'result': '건너뜀'}); continue
        try:
            if op == 'goto':
                arg = str(arg)  # '/…'는 점검 대상 주소 기준(폴더 점검이면 그 폴더 안)
                err = await open_page(pg, urljoin(url, arg.lstrip('/')) if arg.startswith('/') else arg)
                if err:
                    raise RuntimeError(err)
            elif op == 'click':
                await pg.locator(arg).first.click(timeout=5000)
            elif op == 'fill':
                await pg.locator(arg[0]).first.fill(str(env_fill(arg[1])), timeout=5000)
            elif op == 'press':
                await pg.locator(arg[0]).first.press(arg[1], timeout=5000)
            elif op == 'expect':
                await pg.locator(arg).first.wait_for(state='visible', timeout=6000)
            elif op == 'wait':
                await pg.wait_for_timeout(int(arg))
            elif op == 'shot':
                await pg.screenshot(path=os.path.join(out, f'{dev}_flow_{re.sub(r"[^0-9A-Za-z가-힣_-]+", "_", str(arg))}.png'))
            else:
                raise ValueError(f'모르는 단계 {op}')
            if op in ('click', 'press'):
                await pg.wait_for_timeout(400)
            steps.append({'n': k, 'op': op, 'arg': arg if op != 'fill' else [arg[0], '…'], 'result': '통과'})
        except Exception as e:
            broke = True
            steps.append({'n': k, 'op': op, 'arg': arg if op != 'fill' else [arg[0], '…'], 'result': '실패',
                          'why': str(e).split('\n')[0][:160]})
    return steps


async def check_device(browser, dev, url, args, flow):
    name, w, h, mobile = dev
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                                    device_scale_factor=1, locale='ko-KR', timezone_id='Asia/Seoul')
    main_pg = await ctx.new_page()
    ctx.on('page', lambda p: asyncio.ensure_future(p.close()) if p != main_pg else None)  # 새 창은 닫는다
    watch = Watch(urlparse(url).netloc, args.ignore)
    watch.attach(main_pg)
    rep = {'device': name, 'size': f'{w}x{h}'}
    err = await open_page(main_pg, url)
    if err:
        rep['open_error'] = err
        watch.errors.append(f'열기 실패: {err}')
    await main_pg.screenshot(path=os.path.join(args.out, f'{name}_0.png'))
    rep['hscroll'] = await main_pg.evaluate(HSCROLL)
    clicks, animated = ([], False)
    if flow and args.flow_first and not err:  # 흐름(입장·로그인)을 먼저 돌려 그 뒤 화면 단추를 누른다(브라우저 저장은 이어짐)
        rep['flow'] = await run_flow(main_pg, url, flow, args.out, name)
        await open_page(main_pg, url)
    if not err and not args.no_click:
        clicks, animated = await sweep(main_pg, url, args.max_clicks, args.shots, args.out, name, watch)
        rep['hscroll'] = max(rep['hscroll'], await main_pg.evaluate(HSCROLL))
    rep['animated'] = animated
    rep['clicks'] = clicks
    if flow and 'flow' not in rep:
        await open_page(main_pg, url)
        rep['flow'] = await run_flow(main_pg, url, flow, args.out, name)
    uniq = lambda xs: list(dict.fromkeys(xs))  # 처음 화면을 다시 열며 같은 오류가 되풀이되므로 한 번씩만
    watch.errors, watch.failed, watch.external = uniq(watch.errors), uniq(watch.failed), uniq(watch.external)
    rep.update(errors=watch.errors[:30], failed_requests=watch.failed[:30], external=watch.external[:30],
               dialogs=uniq(watch.dialogs)[:10])
    rep['n'] = {
        'errors': len(watch.errors), 'failed': len(watch.failed), 'external': len(watch.external),
        'clicked': sum(c['result'] in ('반응', '반응 없음') for c in clicks),
        'no_response': sum(c['result'] == '반응 없음' for c in clicks),
        'cannot_click': sum(c['result'] == '못 누름' for c in clicks),
        'flow_fail': sum(s['result'] == '실패' for s in rep.get('flow', [])),
    }
    rep['problems'] = (rep['n']['errors'] + rep['n']['failed'] + rep['n']['no_response'] +
                       (1 if rep['hscroll'] else 0) + rep['n']['flow_fail'])
    await ctx.close()
    return rep


async def main(args):
    from playwright.async_api import async_playwright
    os.makedirs(args.out, exist_ok=True)
    url = resolve_target(args.target)
    flow = json.load(open(args.flow, encoding='utf-8')) if args.flow else None
    devices = pick_devices(args.devices)
    reports = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--no-sandbox'])
        for dev in devices:
            rep = await check_device(browser, dev, url, args, flow)
            reports.append(rep)
            n = rep['n']
            flow_s = f" · 흐름 실패 {n['flow_fail']}" if flow else ''
            print(f"{rep['device']:12} 오류 {n['errors']} · 실패 요청 {n['failed']} · 반응 없는 단추 {n['no_response']}/{n['clicked']}"
                  f" · 넘침 {str(rep['hscroll']) + 'px' if rep['hscroll'] else '없음'}{flow_s}"
                  f"{' · 외부 ' + str(n['external']) if n['external'] else ''}{' · 못 누름 ' + str(n['cannot_click']) if n['cannot_click'] else ''}")
        await browser.close()
    total = sum(r['problems'] for r in reports)
    summary = {'target': args.target, 'url': url, 'devices': [r['device'] for r in reports], 'problems': total}
    with open(os.path.join(args.out, 'report.json'), 'w', encoding='utf-8') as f:
        json.dump({'summary': summary, 'reports': reports}, f, ensure_ascii=False, indent=1)
    print(f"합계: 문제 {total}건 · 화면 {args.out}/ · 보고 {args.out}/report.json")
    return 0 if total == 0 else 1


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='공용 사용자 점검 — 기기마다 열고 눌러 본다')
    ap.add_argument('target', help='주소(https://…) 또는 폴더(저장소 안이면 맨 위를 띄움)')
    ap.add_argument('--devices', default='ipad,phone,pc')
    ap.add_argument('--flow', help='흐름 JSON 파일')
    ap.add_argument('--out', default='/tmp/userflow')
    ap.add_argument('--max-clicks', type=int, default=40)
    ap.add_argument('--shots', type=int, default=4, help='기기마다 반응한 단추 스크린샷 수')
    ap.add_argument('--flow-first', action='store_true', help='흐름을 먼저 돌리고 그 뒤 화면에서 단추 누르기(입장·로그인 뒤 화면 점검)')
    ap.add_argument('--ignore', help="문제로 세지 않을 요청 주소 정규식(예 '/api/' — 폴더 점검엔 앱 서버 API가 없음)")
    ap.add_argument('--no-click', action='store_true', help='단추 누르기 생략(열기·오류·넘침·흐름만)')
    sys.exit(asyncio.run(main(ap.parse_args())))
