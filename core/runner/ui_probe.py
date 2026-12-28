#!/usr/bin/env python3
"""서버 화면 점검(ui-probe, 토큰 0) — seoks.app 실제 화면을 머리 없는 브라우저로 열어 본다.
2026-12-22, 금융 프로젝트 일감 20261221-2040(담당표 core/a/FINANCE.md 2절). 화면 코드는 고치지 않고 알리기만 한다.

  python3 core/runner/ui_probe.py brief  [--date YYYY-MM-DD] [--no-letter] [--force]
  python3 core/runner/ui_probe.py market [--date YYYY-MM-DD] [--no-letter]
  python3 core/runner/ui_probe.py selftest

brief  : 1366×1024(기준 화면)로 탭마다(12/29 판부터 새 첫 장은 첫 장과 기사 쪽마다) — 가로 넘침, 칸 안 넘침·칸 밖으로 나온 글, 빈 탭·'준비 중'·'불러오기 실패'·NaN·안 채운 토큰,
         콘솔 오류, 화면의 판 날짜 = core/brief/hub.json = 오늘. 판이 없는 날(일·월·미국 휴장 다음 날)은 건너뜀.
market : 금융 탭 카드 수(projects.json과 같은가)와 카드 상태 글 ↔ 일정·hub.json으로 계산한 기대.
결과   : core/ops/ui_probe/<날짜>-<brief|market>.json {ok, hard[], soft[], tabs} + 첫 화면·문제 탭 jpg(14일 뒤 지움).
편지   : hard(못 엶·빈 탭·날짜 틀림 …)가 있거나 전날에 없던 soft(칸 밖 글 …)가 새로 나오면 hq 편지 한 장(하루·화면마다 한 장). 정상이면 없음.
끝 코드: 0 = 점검함(문제가 있어도), 3 = 브라우저를 못 띄움·주소를 못 엶(점검 자체 실패).
"""
import argparse
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys

KST = dt.timezone(dt.timedelta(hours=9))
HUB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
SITE = 'https://seoks.app'
KEEP_DAYS = 14
BAD = re.compile(r'NaN|undefined|불러오기 실패|불러오는 중|못 불러|못 받|불러오지 못|받지 못|준비 중입니다|여는 중입니다|\{\{|⟦')
# 이름표만 있고 값이 빈 칸(화면마다 정한 것) — (탭, 셀렉터, 말)
HOLES = [('desk', '.dk-lead:not(:has(.nm))', "'대장 업종' 칸에 업종 이름이 없음"),
         ('*', '.n.miss', '판에 없는 숫자 칸')]
WD = '일월화수목금토'

MEASURE = r"""(root) => {
  const v = document.querySelector(root) || document.body, clip = [], spill = [], scroll = [];
  const nm = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  const vis = e => e.offsetWidth && e.offsetHeight && (!e.checkVisibility || e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}));
  const boxed = e => { for (let p = e; p && p !== v; p = p.parentElement) { const s = getComputedStyle(p); if (parseFloat(s.borderTopLeftRadius) >= 4 && (parseFloat(s.borderRightWidth) > 0 || !/rgba\(0, 0, 0, 0\)|transparent/.test(s.backgroundColor)) && p.offsetWidth > 60) return p; } return null; };
  const rg = document.createRange();
  for (const e of v.querySelectorAll('*')) {
    if (e.closest('svg,select,script,style') || !vis(e)) continue;
    const s = getComputedStyle(e), dy = e.scrollHeight - e.clientHeight, dx = e.scrollWidth - e.clientWidth, t = (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 30);
    if (s.display !== 'inline' && e.clientHeight) {
      if (dy > 3 && /auto|scroll/.test(s.overflowY)) scroll.push([nm(e), dy, t]);
      else if (t && !e.classList.contains('folded') && ((dy > 3 && /hidden|clip/.test(s.overflowY)) || (dx > 3 && /hidden|clip/.test(s.overflowX)))) clip.push([nm(e), Math.max(dy, dx), t]);
    }
    for (const n of e.childNodes) {
      if (n.nodeType !== 3 || !n.data.trim()) continue;
      const b = boxed(e); if (!b) continue;
      rg.selectNodeContents(n); const r = rg.getBoundingClientRect(), q = b.getBoundingClientRect();
      if (r.width && r.right > q.right + 1.5 && !/auto|scroll|hidden|clip/.test(getComputedStyle(b).overflowX)) spill.push([nm(e), Math.round(r.right - q.right), n.data.trim().slice(0, 30)]);
    }
  }
  return {len: (v.innerText || '').trim().length, text: v.innerText || '', clip: clip.slice(0, 20), spill: spill.slice(0, 20), scroll: scroll.slice(0, 20),
    sw: document.documentElement.scrollWidth, iw: innerWidth};
}"""


def now():
    return dt.datetime.now(KST)


def load(p, d=None):
    try:
        with open(p, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return d


def us_closed(day, cfg):
    us = day - dt.timedelta(days=1)
    return us.weekday() >= 5 or us.isoformat() in (cfg.get('usMarketClosed') or [])


def last_slot(sch, t, cfg):
    """일정에서 지금(t) 이전의 마지막 발행 시각 — hub.js occ()와 같은 규칙(days 0=일…6=토)."""
    hh, mm = (int(x) for x in sch['time'].split(':'))
    for i in range(13):
        d = (t - dt.timedelta(days=i)).date()
        if (d.weekday() + 1) % 7 not in sch['days'] or (sch.get('usMarket') and us_closed(d, cfg)):
            continue
        at = dt.datetime.combine(d, dt.time(hh, mm), KST)
        if at <= t:
            return at
    return None


def pub_day(j):
    """hub.json의 발행 날(KST)."""
    p = (j or {}).get('publishedAt')
    try:
        return dt.datetime.fromisoformat(p.replace('Z', '+00:00')).astimezone(KST).date().isoformat()
    except (AttributeError, ValueError):
        return (j or {}).get('date')


def feed_day(p, hub):
    """카드 자료(projects.json source)의 최신 발행 날 — hub.json 꼴과 목록(index) 꼴만, 못 읽으면 None."""
    s = p.get('source') or {}
    if s.get('type') == 'hub':
        return pub_day(load(os.path.join(hub, s['feed'].lstrip('/'))))
    if s.get('type') == 'index':
        j = load(os.path.join(hub, s['index'].lstrip('/')), {})
        return max((str(x.get(s.get('publishAt') or 'date') or '')[:10] for x in (j.get(s.get('list') or 'issues') or []) if isinstance(x, dict)), default='') or None
    return None


def expect_card(p, t, cfg, hub):
    """카드 상태 글이 어떤 꼴이어야 하나 → (정규식, 말) | None(기대를 정할 수 없음)."""
    s = p.get('schedule')
    if not s:
        return (r'\S', '글이 있음')
    if s.get('every') == 'quarter':
        return (r'^다음 공시', '다음 공시')
    if not s.get('days'):
        return None
    slot, day = last_slot(s, t, cfg), feed_day(p, hub)
    if slot and day and day < slot.date().isoformat():   # 판이 아직 안 나온 게 사실이면 늦음 글이 맞다
        return (r'^(새 호 준비 중|예정보다 늦어지고)', '새 호 준비 중·늦음(허브에도 새 판 없음)')
    return (r'^다음 호', '다음 호')


def sig(x):
    """전날과 견줄 이름 — 숫자는 날마다 바뀌므로 지운다."""
    return re.sub(r'[-+−]?\d[\d.,]*', '#', x)


def browser(p):
    """서버에 크롬이 없으면 한 번 받아 본다(관리자 권한 없이 되는 만큼만)."""
    exe = '/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None   # B 클라우드
    arg = ['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu']
    try:
        return p.chromium.launch(executable_path=exe, args=arg)
    except Exception as e:  # noqa: BLE001
        if exe or "Executable doesn't exist" not in str(e):
            raise
        subprocess.run([sys.executable, '-m', 'playwright', 'install', 'chromium'], check=True, timeout=240, capture_output=True)
        return p.chromium.launch(args=arg)


def watch(pg, bucket):
    pg.on('pageerror', lambda e: bucket.append('스크립트 오류: ' + str(e)[:140]))
    pg.on('response', lambda r: bucket.append(f'{r.status} {r.url.split("?")[0][:120]}') if r.status >= 400 and r.url.startswith(SITE) else None)


def shot(pg, out, day, name):
    f = f'{day}-{name}.jpg'
    pg.screenshot(path=os.path.join(out, f), type='jpeg', quality=45)
    return f


def settle(pg, root, ms):
    """'불러오는 중'이 사라질 때까지 기다린다(서버가 바쁘면 8초로 모자라 헛경보 — 12/23). 안 사라지면 그대로 재서 알린다."""
    try:
        pg.wait_for_function("r => { const v = document.querySelector(r); return !!v && !v.innerText.includes('불러오는 중'); }", arg=root, timeout=ms)
    except Exception:  # noqa: BLE001
        pass


def judge_tab(name, m, errs, holes):
    hard, soft = [], []
    if m['sw'] > m['iw'] + 1:
        hard.append(f'{name}: 가로 넘침 {m["sw"] - m["iw"]}px')
    b = sorted(set(BAD.findall(m['text'])))
    if b:
        hard.append(f'{name}: 화면에 {" · ".join(b)}')
    elif m['len'] < 60:
        hard.append(f'{name}: 빈 탭(글자 {m["len"]})')
    hard += [f'{name}: {h}' for h in holes]
    hard += [f'{name}: {e}' for e in errs if e.startswith('스크립트')]
    soft += [f'{name}: 요청 실패 {e}' for e in dict.fromkeys(errs) if not e.startswith('스크립트')]
    soft += [f'{name}: 칸 밖으로 나온 글 "{t}" {px}px({c})' for c, px, t in m['spill']]
    soft += [f'{name}: 잘린 글 "{t}" {px}px({c})' for c, px, t in m['clip']]
    return hard, soft


def brief_views(l3, names, arts, day):
    """점검할 화면 (이름, 주소 뒤 #, 잴 칸). 새 첫 장(layout 3, 12/29 판부터)은 탭이 없어 첫 장과 기사 쪽만 본다 —
    감춘 옛 탭 칸은 '불러오는 중'인 채로 남으므로 재지 않는다."""
    if l3:
        return [('front', 'front', '#v-front')] + [(f'art{i}', f'front/{day}/{i}', '#v-front') for i in range(1, arts + 1)]
    return [(n, n, '#v-' + n) for n in names]


def run_brief(pw, day, out):
    hard, soft, tabs, shots = [], [], {}, []
    b = browser(pw)
    try:
        ctx = b.new_context(viewport={'width': 1366, 'height': 1024}, locale='ko-KR', timezone_id='Asia/Seoul')
        pg = ctx.new_page()
        errs = []
        watch(pg, errs)
        pg.goto(SITE + '/brief/', wait_until='load', timeout=45000)
        pg.wait_for_timeout(5000)
        settle(pg, '#v-front', 40000)
        head = pg.evaluate("() => document.body.innerText.slice(0, 600)")
        l3 = pg.evaluate("() => document.body.classList.contains('l3')")
        names, arts = [], 0
        if l3:
            arts = pg.evaluate("() => document.querySelectorAll('#v-front .arts > li').length")
            if not arts:
                hard.append('첫 장에 기사가 없음')
        else:
            names = pg.evaluate("() => [...document.querySelectorAll('[role=tab][data-v]')].map(e => e.dataset.v)")
            names = list(dict.fromkeys(names))
            if len(names) < 5:
                hard.append(f'탭 줄을 못 읽음({len(names)}개)')
                names = names or ['front']
        hub = load(os.path.join(HUB, 'core', 'brief', 'hub.json'), {})
        d = dt.date.fromisoformat(day)
        if f'{d.month}월 {d.day}일' not in re.sub(r'\s+', ' ', head):
            hard.append(f'첫 화면의 판 날짜가 오늘({d.month}월 {d.day}일)이 아님')
        if hub.get('date') != day:
            hard.append(f'허브 hub.json 판 날짜 {hub.get("date")} ≠ 오늘 {day}')
        views = brief_views(l3, names, arts, hub.get('date') or day)
        for n, frag, root in views:
            pg.evaluate('t => { location.hash = t; }', frag)
            pg.wait_for_timeout(3500)
            settle(pg, root, 20000)
            m = pg.evaluate(MEASURE, root)
            holes = [w for t, s, w in HOLES if t in ('*', n) and pg.evaluate('([r, s]) => !!(document.querySelector(r) || document).querySelector(s)', [root, s])]
            if l3 and n != 'front' and not pg.evaluate("() => document.querySelector('#v-front').dataset.s3 === 'art'"):
                holes.append('기사 쪽이 안 열림')
            h, s = judge_tab(n, m, errs, holes)
            errs.clear()
            hard += h
            soft += s
            tabs[n] = {'len': m['len'], 'scroll': m['scroll'], 'spill': len(m['spill']), 'clip': len(m['clip'])}
            if h or s or n == views[0][0]:
                shots.append(shot(pg, out, day, f'brief-{n}'))
    finally:
        b.close()
    return hard, soft, tabs, shots


def run_market(pw, day, out):
    hard, soft, cards = [], [], {}
    cfg = load(os.path.join(HUB, 'projects.json'), {})
    want = [p for p in cfg.get('projects', []) if p.get('tab') == 'market' and not p.get('hidden')]
    b = browser(pw)
    try:
        pg = b.new_context(viewport={'width': 1366, 'height': 1024}, locale='ko-KR', timezone_id='Asia/Seoul').new_page()
        errs = []
        watch(pg, errs)
        pg.goto(SITE + '/market/', wait_until='load', timeout=45000)
        pg.wait_for_timeout(6000)
        s = shot(pg, out, day, 'market')
        # 12/24 새 가판대: 접힌 카드가 없어 한 화면에 다 있다. 상태 글은 칸(.it)의 data-st·data-cls에 적힌다
        got = pg.evaluate("() => [...document.querySelectorAll('.st .it')].filter(c => c.offsetWidth).map(c => ({id: c.dataset.id, cls: c.dataset.cls || '', st: c.dataset.st || '', eb: ''}))")
        sw = pg.evaluate('() => document.documentElement.scrollWidth - innerWidth')
    finally:
        b.close()
    if sw > 1:
        hard.append(f'가로 넘침 {sw}px')
    ids = {c['id'] for c in got}
    miss = [p['name'] for p in want if p['id'] not in ids]
    if miss:
        hard.append(f'금융 탭에 빠진 카드 {len(miss)}: ' + ' · '.join(miss))
    t = now()
    for p in want:
        c = next((x for x in got if x['id'] == p['id']), None)
        if not c:
            continue
        cards[p['id']] = {'st': c['st'], 'eb': c['eb']}
        e = expect_card(p, t, cfg, HUB)
        if '읽지 못했어요' in c['st']:
            hard.append(f'{p["name"]}: 상태 "{c["st"]}"')
        elif e and not re.search(e[0], c['st']):
            hard.append(f'{p["name"]}: 상태 "{c["st"]}" ≠ 기대 "{e[1]}"')
        elif '늦어지고' in c['st'] or '준비 중' in c['st']:
            soft.append(f'{p["name"]}: {c["st"]}')
    hard += [e for e in errs if e.startswith('스크립트')]
    soft += [f'요청 실패 {e}' for e in dict.fromkeys(errs) if not e.startswith('스크립트')]
    return hard, soft, cards, [s]


def prev(out, day, what):
    for p in sorted(glob.glob(os.path.join(out, f'20??-??-??-{what}.json')), reverse=True):
        if os.path.basename(p)[:10] < day:
            return load(p, {})
    return {}


def fresh_soft(soft, before):
    old = {sig(x) for x in (before.get('soft') or [])}
    return [x for x in soft if sig(x) not in old]


def letter(day, what, hard, new, shots):
    name = {'brief': '브리프', 'market': '금융탭카드'}[what]
    base = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
    tag = f'금융-화면-{name}-{day}'
    if any(glob.glob(os.path.join(base, *s, f'*{tag}.md')) for s in ([], ['done'])):
        return None
    os.makedirs(base, exist_ok=True)
    p = os.path.join(base, f'{now():%Y%m%d-%H%M}-{tag}.md')
    L = [f'# 금융-화면 — {name} {day} 실제 화면에서 본 문제 {len(hard) + len(new)}', '- 보낸 곳: 서버 ui-probe(core/runner/ui_probe.py)', '- 받는 곳: hq(계정 A 「금융 프로젝트」)', '- 급함: 즉시', '- 종류: 경보', '',
         f'- 본 화면: {SITE}/{"brief" if what == "brief" else "market"}/ 1366×1024', '## 고칠 것'] + [f'- {x}' for x in hard + new[:15]]
    L += ['', f'- 화면 그림: {", ".join("core/ops/ui_probe/" + s for s in shots[:6])} · 전체 core/ops/ui_probe/{day}-{what}.json', '- 큰 화면 고침은 /brief-preview/ 먼저(석스님 일하는 방식 ③).', '']
    with open(p, 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))
    return p


def prune(out, day):
    lim = (dt.date.fromisoformat(day) - dt.timedelta(days=KEEP_DAYS)).isoformat()
    for p in glob.glob(os.path.join(out, '20??-??-??-*.jpg')):
        if os.path.basename(p)[:10] < lim:
            os.remove(p)


def selftest():
    cfg = {'usMarketClosed': ['2026-12-25']}
    k = lambda s: dt.datetime.fromisoformat(s).replace(tzinfo=KST)   # noqa: E731
    br = {'days': [2, 3, 4, 5, 6], 'time': '08:30', 'usMarket': True}
    T = [last_slot(br, k('2026-12-22T09:05'), cfg) == k('2026-12-22T08:30'),
         last_slot(br, k('2026-12-22T08:00'), cfg) == k('2026-12-19T08:30'),
         last_slot(br, k('2026-12-26T10:00'), cfg) == k('2026-12-25T08:30'),      # 12/25 미국 휴장 → 토요일 판 없음
         last_slot({'days': [0], 'time': '07:00'}, k('2026-12-22T09:00'), cfg) == k('2026-12-20T07:00'),
         pub_day({'publishedAt': '2026-12-21T23:30:00+00:00'}) == '2026-12-22']
    import tempfile
    h = tempfile.mkdtemp()
    os.makedirs(os.path.join(h, 'core', 'brief'))
    P = {'id': 'brief', 'schedule': br, 'source': {'type': 'hub', 'feed': '/core/brief/hub.json'}}
    for d, want in (('2026-12-22', '다음 호'), ('2026-12-19', '새 호 준비')):
        json.dump({'date': d}, open(os.path.join(h, 'core', 'brief', 'hub.json'), 'w'))
        T.append(expect_card(P, k('2026-12-22T09:05'), cfg, h)[1].startswith(want))
    m = {'sw': 1366, 'iw': 1366, 'text': '추천 포트를 준비 중입니다.', 'len': 15, 'spill': [], 'clip': []}
    T.append(judge_tab('port', m, [], [])[0] == ['port: 화면에 준비 중입니다'])
    ok = dict(m, text='가' * 100, len=100, spill=[['b', 3, '+17.4%']])
    T.append(judge_tab('desk', ok, ['404 https://seoks.app/x'], []) == ([], ['desk: 요청 실패 404 https://seoks.app/x', 'desk: 칸 밖으로 나온 글 "+17.4%" 3px(b)']))
    T.append(fresh_soft(['desk: 칸 밖으로 나온 글 "+18.1%" 5px(b)', 'x: 새것'], {'soft': ['desk: 칸 밖으로 나온 글 "+17.4%" 3px(b)']}) == ['x: 새것'])
    T.append(brief_views(True, [], 2, '2026-12-29') == [('front', 'front', '#v-front'), ('art1', 'front/2026-12-29/1', '#v-front'), ('art2', 'front/2026-12-29/2', '#v-front')])
    T.append(brief_views(False, ['front', 'hot'], 0, '2026-12-29')[1] == ('hot', 'hot', '#v-hot'))
    print(f'화면 점검 시험 {sum(T)}/{len(T)}', '' if all(T) else [i for i, x in enumerate(T) if not x])
    return 0 if all(T) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', choices=['brief', 'market', 'selftest'])
    ap.add_argument('--date')
    ap.add_argument('--no-letter', action='store_true')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.what == 'selftest':
        return selftest()
    day = a.date or now().date().isoformat()
    cfg = load(os.path.join(HUB, 'projects.json'), {})
    if a.what == 'brief' and not a.force:
        s = next((p.get('schedule') for p in cfg.get('projects', []) if p['id'] == 'brief'), None)
        d = dt.date.fromisoformat(day)
        if s and ((d.weekday() + 1) % 7 not in s['days'] or us_closed(d, cfg)):
            print(f'{day} 브리프 없는 날 — 건너뜀')
            return 0
    out = os.path.join(HUB, 'core', 'ops', 'ui_probe')
    os.makedirs(out, exist_ok=True)
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as pw:
            hard, soft, parts, shots = (run_brief if a.what == 'brief' else run_market)(pw, day, out)
    except Exception as e:  # noqa: BLE001 — 점검 자체가 안 된 것은 화면 문제와 가른다(fin-watch가 B에 넘김)
        print(f'화면 점검을 못 함: {type(e).__name__} {str(e)[:300]}', file=sys.stderr)
        return 3
    new = fresh_soft(soft, prev(out, day, a.what))
    doc = {'at': now().isoformat(timespec='minutes'), 'date': day, 'what': a.what, 'ok': not hard, 'hard': hard, 'soft': soft, 'new_soft': new, ('tabs' if a.what == 'brief' else 'cards'): parts, 'shots': shots}
    with open(os.path.join(out, f'{day}-{a.what}.json'), 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    if (hard or new) and not a.no_letter:
        p = letter(day, a.what, hard, new, shots)
        print('편지', p and os.path.basename(p))
    prune(out, day)
    print(f'{a.what} {day}: 큰 문제 {len(hard)} · 작은 문제 {len(soft)}(새것 {len(new)})')
    for x in hard + soft:
        print(' -', x)
    return 0


if __name__ == '__main__':
    sys.exit(main())
