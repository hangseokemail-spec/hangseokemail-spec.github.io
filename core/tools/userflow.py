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
     누른 뒤 다른 쪽으로 넘어가면 처음 화면으로 돌아온다. 사라지거나 가려진 단추는 처음 화면을 다시 열어 이름으로 한 번 더 찾는다.
     시계처럼 저절로 바뀌는 화면이라 믿을 신호가 없으면 '판정 불가'(문제 아님 — --flow 의 expect로 확인).
  4. 스크린샷 <out>/<기기>_<n>.png (0 = 처음 화면, 그 뒤 반응한 단추 몇 장 — --shots, 기본 4).
  5. --flow 흐름.json 이 있으면 새 화면에서 차례로 돌려 단계마다 통과·실패:
     [{"goto":"/"},{"click":"text=시작"},{"fill":["#name","테스트"]},{"press":["#name","Enter"]},
      {"expect":"text=저장됨"},{"wait":800},{"shot":"저장 뒤"}]
     (goto의 '/'로 시작하는 주소는 점검 대상 기준, 실패한 단계 뒤는 건너뜀)
     --flow-first 면 흐름을 먼저 돌리고(입장·로그인) 흐름이 끝난 그 화면에서 단추를 누른다(흐름이 실패하면 누르지 않음).
폴더 점검은 정적 파일만 띄우므로 앱 서버 API(/api/…)는 404가 난다 — --ignore '/api/' 로 참고(외부)로 돌린다.
끝에 기기별 한 줄 요약과 <out>/report.json. 문제(오류·같은 도메인 실패 요청·반응 없는 단추·못 누른 단추·넘침·흐름 실패) 0이면 끝 코드 0, 아니면 1.
필요한 것: playwright(파이썬) + chromium. 로그인 흐름의 비밀번호는 흐름 파일에 쓰지 말고 {"fill":["#pw","$ENV:UF_PW"]}처럼 환경 변수로(없으면 그 단계 실패).
보고에는 주소의 ?·# 뒤와 $ENV 값을 지우고 적는다.
"""
import argparse, asyncio, functools, hashlib, http.server, importlib.util, json, os, re, socketserver, sys, threading, time
from urllib.parse import urljoin, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # 저장소 맨 위
FALLBACK_DEVICES = [
    ('pc', 1280, 900, False), ('ipadpro13_v', 1032, 1376, True), ('ipadpro13_h', 1376, 1032, True),
    ('ipadpro11_v', 834, 1210, True), ('ipadpro11_h', 1210, 834, True), ('phone_v', 390, 844, True),
]
ALIASES = {'ipad': ['ipadpro11_v', 'ipadpro11_h', 'ipadpro13_v', 'ipadpro13_h'], 'phone': ['phone_v'], 'pc': ['pc']}
DANGER = re.compile(r'삭제|결제|탈퇴|구매|로그아웃|초기화|지우기|\b(delete|remove|pay|purchase|buy|checkout|log ?out|sign ?out|reset)\b', re.I)
OPS = {'goto': 1, 'click': 1, 'expect': 1, 'wait': 1, 'shot': 1, 'fill': 2, 'press': 2}   # 흐름 단계와 인자 수
MAX_RESTORE = 15      # 기기마다 화면을 다시 여는 횟수 한도
SECRETS = set()       # $ENV로 채운 값 — 보고에 남기지 않는다


def clean(v):
    """보고에 적을 글 — 주소의 쿼리·조각과 $ENV 값을 지운다(로그인 토큰이 남지 않게)."""
    v = re.sub(r'(https?://)[^/\s@]*@', r'\1', str(v))
    v = re.sub(r'(https?://[^\s?#"\'()]+)[?#][^\s"\'()]*', r'\1?…', v)
    for x in SECRETS:
        v = v.replace(x, '***')
    return v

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
    const all = [el.innerText, el.getAttribute('aria-label'), el.title, el.value].filter(Boolean).join(' ').replace(/\\s+/g, ' ').slice(0, 600);
    const a = el.closest('a'), f = el.form && (el.type || 'submit') === 'submit' ? el.form : null;
    const href = a && a.getAttribute('href') ? a.href : f ? el.formAction || f.action || '' : '';
    const blank = (a ? a.target : f ? el.formTarget || f.target : '') === '_blank';
    el.setAttribute('data-uf', out.length);
    out.push({ i: out.length, label, all, href: String(href), blank, tag: el.tagName.toLowerCase() });
  }
  return out;
}"""
# [전체(글·입력값까지), 뼈대(태그·class·선택 상태만 — 시계·숫자가 저절로 바뀌는 화면용)]
DOMHASH = """() => { const hash = s => { let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) | 0; return h + ':' + s.length; };
  const b = document.body; if (!b) return ['', ''];
  const at = location.href + ':' + Math.round(scrollY); let form = '', bone = '';
  for (const el of b.querySelectorAll('*')) {
    if (el.value !== undefined && /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName)) form += '|' + el.value + (el.checked ? '1' : '');
    if (el.scrollTop) form += '|s' + Math.round(el.scrollTop);
    bone += el.tagName + '.' + (el.getAttribute('class') || '') + (el.hidden ? 'h' : '') + (el.open ? 'o' : '') + (el.getAttribute('aria-expanded') || '') + (el.getAttribute('aria-selected') || '') + (el.getAttribute('aria-pressed') || '') + ';';
  }
  return [hash(b.innerHTML + form) + at, hash(bone + form) + at]; }"""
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
    if not names:
        sys.exit('기기를 하나도 안 골랐음(--devices)')
    return [table[n] for n in names]


def serve(directory):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def send_head(self):
            if any(p.startswith('.') and p not in ('.', '..') for p in urlparse(self.path).path.split('/')):
                self.send_error(404)   # .git 같은 숨김 폴더는 안 내줌
                return None
            return super().send_head()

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
        x = os.environ.get(v[5:])
        if not x:
            raise RuntimeError(f'환경 변수 {v[5:]} 없음')
        SECRETS.add(x)
        return x
    return v


def load_flow(path):
    """흐름 파일을 브라우저를 띄우기 전에 검사 → [(op, arg)]. 'note' 같은 다른 칸은 있어도 된다."""
    with open(path, encoding='utf-8') as f:
        flow = json.load(f)
    out = []
    if not isinstance(flow, list):
        sys.exit('흐름은 단계 목록이어야 함')
    for k, st in enumerate(flow, 1):
        ops = [o for o in st if o in OPS] if isinstance(st, dict) else []
        if len(ops) != 1:
            sys.exit(f'흐름 {k}단계: {"·".join(OPS)} 중 하나만 있어야 함')
        op, arg = ops[0], st[ops[0]]
        if OPS[op] == 2 and not (isinstance(arg, list) and len(arg) == 2 and all(isinstance(v, (str, int, float)) for v in arg)):
            sys.exit(f'흐름 {k}단계: {op}은(는) [선택자, 값]')
        if OPS[op] == 1 and (isinstance(arg, (list, dict)) or arg is None or (op == 'wait' and not str(arg).isdigit())):
            sys.exit(f'흐름 {k}단계: {op}의 값이 틀림')
        out.append((op, arg))
    return out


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
            (self.errors if self.own(loc) else self.external).append(clean(f'console: {m.text[:200]}'))
        pg.on('console', on_console)
        pg.on('pageerror', lambda e: self.errors.append(clean(f'pageerror: {str(e)[:200]}')))

        def on_resp(r):
            if r.status >= 400:
                (self.failed if self.own(r.url) else self.external).append(f'{r.status} {clean(r.url)[:160]}')
        pg.on('response', on_resp)

        def on_fail(req):
            if req.failure and 'ERR_ABORTED' in req.failure:
                return  # 화면을 옮기며 끊은 요청은 잡음
            (self.failed if self.own(req.url) else self.external).append(f'끊김 {clean(req.url)[:160]} ({req.failure})')
        pg.on('requestfailed', on_fail)

        async def on_dialog(d):
            self.dialogs.append(clean(f'{d.type}: {d.message[:80]}'))
            await d.dismiss()
        pg.on('dialog', on_dialog)


async def open_page(pg, url, idle=6000):
    try:
        await pg.goto(url, wait_until='load', timeout=30000)
    except Exception as e:
        return clean(str(e)[:200])
    try:
        await pg.wait_for_load_state('networkidle', timeout=idle)
    except Exception:
        pass  # 계속 도는 요청(게임 소켓 등)이 있으면 그냥 넘어간다
    await pg.wait_for_timeout(800)
    return None


async def shot_hash(pg):
    return hashlib.md5(await pg.screenshot()).hexdigest()


async def sweep(pg, max_clicks, shots, out, dev, watch, restore, left):
    """보이는 단추를 차례로 눌러 반응을 본다. 기준은 지금 열린 화면(주소가 바뀌어 열렸거나 흐름 뒤 화면이어도).
    restore() = 그 화면으로 되돌리기 · left() = 이 기기에 남은 초."""
    base = pg.url   # 넣은 주소가 아니라 실제로 열린 주소 — 끝 '/'·넘김 때문에 모든 단추가 '반응'이 되지 않게
    first, dom0 = await shot_hash(pg), await pg.evaluate(DOMHASH)
    await pg.wait_for_timeout(1100)   # 1초마다 도는 시계도 걸리게
    animated = first != await shot_hash(pg)  # 저절로 움직이는 화면이면 그림 비교는 믿지 않는다
    dom1 = await pg.evaluate(DOMHASH)
    sig = 0 if dom0[0] == dom1[0] else 1 if dom0[1] == dom1[1] else None   # 글이 저절로 바뀌면 뼈대만, 뼈대도 바뀌면 믿을 신호 없음
    canvas = animated and await pg.evaluate("() => !!document.querySelector('canvas')")   # 움직이는 캔버스 안에서만 바뀌는 건 알 수 없음
    items = await pg.evaluate(MARK, max_clicks)
    origin = urlparse(base).netloc
    res, n_shot, n_back = [], 0, 0

    async def find(it):
        """이름·태그가 같은 단추(같은 번호 먼저) → 선택자 또는 None. 다시 연 화면에서 순서가 바뀌어도 엉뚱한 단추를 안 누르게."""
        now = await pg.evaluate(MARK, max_clicks * 2)
        same = [x for x in now if x['label'] == it['label'] and x['tag'] == it['tag'] and x['href'] == it['href']]
        same.sort(key=lambda x: x['i'] != it['i'])
        return f'[data-uf="{same[0]["i"]}"]' if same and (same[0]['i'] == it['i'] or len(same) == 1) else None

    async def back():
        nonlocal n_back
        n_back += 1
        if n_back <= MAX_RESTORE:
            await restore()

    for it in items:
        rec = {'i': it['i'], 'label': clean(it['label'] or it['tag'])}
        href = it['href']
        if DANGER.search(it['all'] or it['label'] or ''):
            res.append({**rec, 'result': '건너뜀(위험 단추)'}); continue
        u = urlparse(href)
        if it['blank'] or u.scheme not in ('', 'http', 'https', 'javascript') or (u.netloc and u.netloc != origin):
            res.append({**rec, 'result': '건너뜀(새 창·외부 주소)'}); continue
        if left() <= 0 or n_back > MAX_RESTORE:
            res.append({**rec, 'result': '건너뜀(시간·다시 열기 한도)'}); continue
        why = None
        for again in (False, True):   # 못 찾거나 못 누르면 처음 화면에서 한 번 더
            if again:
                await back()
            loc = await find(it)
            if not loc:
                why = None
                continue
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
                why = ''
                break
            except Exception as e:
                why = clean(str(e).split('\n')[0][:120])
        if why is None:
            res.append({**rec, 'result': '못 찾음(앞 단추가 바꾼 화면)'}); continue
        if why:
            res.append({**rec, 'result': '못 누름', 'why': why}); continue
        changed = False
        for ms in (450, 600, 900):   # 늦게 오는 반응까지 — 바뀌면 바로 끝
            await pg.wait_for_timeout(ms)
            moved = pg.url.split('#')[0] != base.split('#')[0]
            try:
                after = await pg.evaluate(DOMHASH)
            except Exception:
                after = ['navigating', 'navigating']
            changed = moved or len(watch.dialogs) > before_dialogs or (sig is not None and after[sig] != before_dom[sig])  # 알림창도 반응
            if not changed and before_img is not None:
                changed = await shot_hash(pg) != before_img
            if changed:
                break
        rec['result'] = '반응' if changed else '판정 불가(저절로 바뀌는 화면)' if sig is None or (sig and animated) or canvas else '반응 없음'
        if moved:
            rec['to'] = clean(pg.url)
        if changed and n_shot < shots:
            n_shot += 1
            await pg.screenshot(path=os.path.join(out, f'{dev}_{n_shot}.png'))
            rec['shot'] = f'{dev}_{n_shot}.png'
        res.append(rec)
        if moved:
            await back()
        else:
            await pg.keyboard.press('Escape')  # 열린 창·메뉴 닫기(안 닫혀도 다음 단추에서 다시 찾음)
    return res, animated


async def run_flow(pg, url, flow, out, dev):
    steps, broke = [], False
    for k, (op, arg) in enumerate(flow, 1):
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
            if op in ('click', 'press'):
                await pg.wait_for_timeout(400)
            steps.append({'n': k, 'op': op, 'arg': clean(arg) if op != 'fill' else [arg[0], '…'], 'result': '통과'})
        except Exception as e:
            broke = True
            steps.append({'n': k, 'op': op, 'arg': clean(arg) if op != 'fill' else [arg[0], '…'], 'result': '실패',
                          'why': clean(str(e).split('\n')[0][:160])})
    return steps


async def check_device(browser, dev, url, args, flow):
    name, w, h, mobile = dev
    t0 = time.monotonic()
    left = lambda: args.device_timeout - (time.monotonic() - t0)
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=mobile, has_touch=mobile,
                                    device_scale_factor=1, locale='ko-KR', timezone_id='Asia/Seoul')
    main_pg = await ctx.new_page()
    ctx.on('page', lambda p: asyncio.ensure_future(p.close()) if p != main_pg else None)  # 새 창은 닫는다
    watch = Watch(urlparse(url).netloc, args.ignore)
    watch.attach(main_pg)
    rep = {'device': name, 'size': f'{w}x{h}', 'hscroll': 0}
    clicks, animated = ([], False)
    try:
        err = await open_page(main_pg, url)
        if err:
            rep['open_error'] = err
            watch.errors.append(f'열기 실패: {err}')
        elif urlparse(main_pg.url).netloc:
            watch.origin = urlparse(main_pg.url).netloc   # www 등으로 넘어가 열렸으면 그곳이 '같은 도메인'
        await main_pg.screenshot(path=os.path.join(args.out, f'{name}_0.png'))
        rep['hscroll'] = await main_pg.evaluate(HSCROLL)
        ready = not err
        if flow and args.flow_first and not err:  # 흐름(입장·로그인)이 끝난 그 화면에서 단추를 누른다
            rep['flow'] = await run_flow(main_pg, url, flow, args.out, name)
            ready = all(x['result'] == '통과' for x in rep['flow'])
            if not ready:
                rep['clicks_skipped'] = '흐름이 실패해 단추는 누르지 않음'
        if ready and not args.no_click:
            landed = main_pg.url
            want = {x['label'] for x in await main_pg.evaluate(MARK, args.max_clicks)} if 'flow' in rep else set()

            async def restore():
                await open_page(main_pg, landed, 1500)
                if want:   # 흐름 뒤 화면이 새로 열기로 안 돌아오면(메모리에만 있는 입장 상태) 흐름을 다시 돌린다
                    have = {x['label'] for x in await main_pg.evaluate(MARK, args.max_clicks)}
                    if len(want & have) * 2 < len(want):
                        await open_page(main_pg, url, 1500)
                        await run_flow(main_pg, url, flow, args.out, name)
            clicks, animated = await sweep(main_pg, args.max_clicks, args.shots, args.out, name, watch, restore, left)
            rep['hscroll'] = max(rep['hscroll'], await main_pg.evaluate(HSCROLL))
        if flow and 'flow' not in rep and not err:
            await open_page(main_pg, url)
            rep['flow'] = await run_flow(main_pg, url, flow, args.out, name)
    except Exception as e:  # 한 기기가 죽어도 다음 기기·보고는 이어 간다
        watch.errors.append(clean(f'점검 중단: {type(e).__name__} {str(e).splitlines()[0][:160] if str(e) else ""}'))
    rep['animated'] = animated
    rep['clicks'] = clicks
    uniq = lambda xs: list(dict.fromkeys(xs))  # 처음 화면을 다시 열며 같은 오류가 되풀이되므로 한 번씩만
    watch.errors, watch.failed, watch.external = uniq(watch.errors), uniq(watch.failed), uniq(watch.external)
    rep.update(errors=watch.errors[:30], failed_requests=watch.failed[:30], external=watch.external[:30],
               dialogs=uniq(watch.dialogs)[:10])
    rep['n'] = {
        'errors': len(watch.errors), 'failed': len(watch.failed), 'external': len(watch.external),
        'clicked': sum(c['result'].startswith(('반응', '판정 불가')) for c in clicks),
        'no_response': sum(c['result'] == '반응 없음' for c in clicks),
        'cannot_click': sum(c['result'] == '못 누름' for c in clicks),
        'unsure': sum(c['result'].startswith('판정 불가') for c in clicks),
        'limited': sum('한도' in c['result'] for c in clicks),
        'flow_fail': sum(s['result'] == '실패' for s in rep.get('flow', [])),
    }
    rep['problems'] = (rep['n']['errors'] + rep['n']['failed'] + rep['n']['no_response'] + rep['n']['cannot_click'] +
                       (1 if rep['hscroll'] else 0) + rep['n']['flow_fail'])
    await ctx.close()
    return rep


async def main(args):
    from playwright.async_api import async_playwright
    os.makedirs(args.out, exist_ok=True)
    url = resolve_target(args.target)
    flow = load_flow(args.flow) if args.flow else None
    devices = pick_devices(args.devices)
    reports = []

    def save():   # 기기마다 저장 — 도중에 끊겨도 끝난 기기 결과는 남는다
        total = sum(r['problems'] for r in reports)
        summary = {'target': clean(args.target), 'url': clean(url), 'devices': [r['device'] for r in reports], 'problems': total}
        with open(os.path.join(args.out, 'report.json'), 'w', encoding='utf-8') as f:
            json.dump({'summary': summary, 'reports': reports}, f, ensure_ascii=False, indent=1)
        return total
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--no-sandbox'])
        for dev in devices:
            rep = await check_device(browser, dev, url, args, flow)
            reports.append(rep)
            save()
            n = rep['n']
            flow_s = f" · 흐름 실패 {n['flow_fail']}" if flow else ''
            print(f"{rep['device']:12} 오류 {n['errors']} · 실패 요청 {n['failed']} · 반응 없는 단추 {n['no_response']}/{n['clicked']}"
                  f" · 넘침 {str(rep['hscroll']) + 'px' if rep['hscroll'] else '없음'}{flow_s}"
                  f"{' · 외부 ' + str(n['external']) if n['external'] else ''}{' · 못 누름 ' + str(n['cannot_click']) if n['cannot_click'] else ''}"
                  f"{' · 판정 불가 ' + str(n['unsure']) if n['unsure'] else ''}{' · 한도로 남김 ' + str(n['limited']) if n['limited'] else ''}")
        await browser.close()
    total = save()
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
    ap.add_argument('--device-timeout', type=int, default=420, help='기기 하나에 쓸 초(넘으면 남은 단추는 안 누르고 보고에 적음)')
    ap.add_argument('--no-click', action='store_true', help='단추 누르기 생략(열기·오류·넘침·흐름만)')
    sys.exit(asyncio.run(main(ap.parse_args())))
