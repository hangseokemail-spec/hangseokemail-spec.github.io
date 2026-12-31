#!/usr/bin/env python3
"""TOP100이 한 화면에 맞는지 날마다 잰다(12/29 15:30 석스님 "top100도 스크롤 내리지 않게.. 여차하면 탭을 더 만들어").

첫 화면과 회사 화면의 모든 탭과 쪽을 다섯 크기로 열어 스크롤, 칸 안에서 잘린 글, 줄 맞춤, 아래 빈자리, 빈 쪽, 스크립트 오류를 잰다.
회사는 하루 PER곳씩 돌아가며 보고, 어제 걸린 곳은 먼저 본다. 걸리면 core/ops/radar_onepage.json에 적고 hq 편지함에 한 장 보낸다. AI를 부르지 않는다.

  python3 core/radar/onepage.py [--site https://seoks.app] [--only CAT,GEV] [--no-letter]
"""
import argparse, glob, json, os, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HUB, 'core', 'runner'))
import ui_probe as U  # noqa: E402

PER = 12
PER_CO = 4      # 옛 틀 100곳(top100/?all)은 하루 네 곳씩
SIZES_CO = [('노트북', 1366, 650), ('낮은 창', 1180, 750)]
SIZES = [('PC', 1366, 650), ('큰 PC', 1920, 945), ('아이패드 가로', 1180, 750), ('아이패드 세로', 1032, 1300), ('작은 아이패드 세로', 820, 1100)]
OUT = os.path.join(HUB, 'core', 'ops', 'radar_onepage.json')

JS = r'''() => {
  const o = [], H = innerHeight, d = document.scrollingElement, R = e => e.getBoundingClientRect(), nm = e => (typeof e.className === 'string' && e.className.split(' ')[0]) || e.id || e.tagName.toLowerCase();
  if (d.scrollHeight - H > 2) o.push('아래로 ' + (d.scrollHeight - H) + '픽셀 넘침');
  const on = document.querySelector('.pg.on') || document.querySelector('main'), box = on.querySelector('.y-pp.on') || on.querySelector('.pin') || on;
  for (const e of [on, ...on.querySelectorAll('*')]) { if (!e.getClientRects().length || e.closest('svg')) continue; const y = getComputedStyle(e).overflowY, m = e.scrollHeight - e.clientHeight;
    if (/auto|scroll/.test(y) && m > 2 && e.clientHeight > 20) o.push('칸 안 스크롤 ' + nm(e) + ' ' + m); else if (/hidden|clip/.test(y) && m > 4 && e.clientHeight > 20) o.push('잘림 ' + nm(e) + ' ' + m) }
  for (const g of on.querySelectorAll('.y-two,.y-g,.y-pt,.y-fl,.row,.g')) { const by = {}; for (const c of g.children) { const r = R(c); if (r.height && c.tagName !== 'svg') (by[Math.round(r.top / 3)] ||= []).push(r.bottom) }
    for (const k in by) { const x = Math.max(...by[k]) - Math.min(...by[k]); if (x > 3) o.push('같은 줄 칸 끝이 ' + Math.round(x) + '픽셀 어긋남 ' + nm(g)) } }
  const kids = [...box.children].filter(c => R(c).height > 1 && !c.hidden), end = Math.max(0, ...kids.map(c => R(c).bottom));
  if (H - end > 48) o.push('아래 빈자리 ' + Math.round(H - end) + '픽셀');
  if (box.classList.contains('y-pp') && !kids.some(c => !c.matches('.y-keep,.y-wb'))) o.push('빈 쪽');
  if (/NaN|undefined/.test(on.innerText)) o.push('NaN이나 undefined가 보임');
  return [...new Set(o)] }'''
AT = "() => (document.querySelector('.pg.on')||{}).id + ' ' + (document.querySelector('.pg.on .y-ix .on')||{textContent:''}).textContent"


CO = r'''() => { const o = [], d = document.scrollingElement, g = document.querySelector('.fp.on'); if (!g) return ['쪽이 안 그려짐']; if (d.scrollHeight > innerHeight + 2) o.push('아래로 ' + (d.scrollHeight - innerHeight) + '픽셀 넘침');
  const h = g.getBoundingClientRect(); let m = 0; for (const e of g.querySelectorAll('*')) { if (e.closest('svg,.tip')) continue; const q = e.getBoundingClientRect(); if (q.height && q.width) m = Math.max(m, q.bottom - h.bottom) } if (m > 4) o.push('아래로 ' + Math.round(m) + '픽셀 잘림');
  for (const c of g.querySelectorAll('.q5')) if (c.clientHeight && c.scrollHeight > c.clientHeight + 3) o.push('카드 안에서 잘림'); if (+g.dataset.zoom < .86) o.push('글자가 작음 ' + g.dataset.zoom); if (+g.dataset.left > 300) o.push('아래 빈자리 ' + g.dataset.left + '픽셀'); return [...new Set(o)] }'''


HOME = r'''() => { const o = [], d = document.scrollingElement, V = document.querySelector('#view').getBoundingClientRect(), f = document.querySelector('#view footer').getBoundingClientRect(); if (d.scrollHeight > innerHeight + 2) o.push('아래로 ' + (d.scrollHeight - innerHeight) + '픽셀 넘침');
  for (const e of document.querySelectorAll('#view .map,#view .er,#view .erow,#view .lst,#view .lst tbody tr')) { const q = e.getBoundingClientRect(); if (q.height && (q.bottom > f.top + 2 || q.right > innerWidth + 2)) { o.push('상자가 아래 띠를 넘음'); break } } return o }'''


def look_home(pg, site):
    """100곳을 모아 보는 화면(top100/?all#map). 네 탭과 목록의 쪽을 끝까지 넘기며 잰다"""
    errs, bad, n = [], [], 0
    h = lambda e: errs.append('스크립트 오류 ' + str(e)[:120])  # noqa: E731
    pg.on('pageerror', h)
    pg.goto(f'{site}/top100/?all&t=home#map', wait_until='load', timeout=40000)
    pg.wait_for_selector('.hv [data-v=ext]', timeout=20000)
    for v in ('map', 'mv', 'lst', 'ext'):
        pg.click(f'.hv [data-v={v}]')
        pg.wait_for_timeout(300)
        for i in range(60):
            bad += [(f'{v} {i + 1}쪽', x) for x in pg.evaluate(HOME)]
            n += 1
            if v in ('map', 'mv') or pg.locator('.lsth .fb button').last.is_disabled():
                break
            pg.locator('.lsth .fb button').last.click()
    pg.remove_listener('pageerror', h)
    return bad + [('', e) for e in errs], n


def look_co(pg, site, t):
    """옛 틀의 회사 화면(top100/?all#co-<티커>). 탭마다 쪽을 끝까지 넘기며 잰다"""
    errs, bad, n = [], [], 0
    h = lambda e: errs.append('스크립트 오류 ' + str(e)[:120])  # noqa: E731
    pg.on('pageerror', h)
    pg.goto(f'{site}/top100/?all&t={t}#co-{t.lower()}', wait_until='load', timeout=40000)
    pg.wait_for_selector('.fp.one', timeout=20000)
    pg.wait_for_timeout(1500)
    for k in pg.evaluate("() => [...document.querySelectorAll('.side .tab')].map(x => x.dataset.k)"):
        pg.evaluate("k => document.querySelector(`.side .tab[data-k=\"${k}\"]`).click()", k)
        pg.wait_for_timeout(500)
        for i in range(max(1, pg.evaluate("() => document.querySelectorAll('.fp').length"))):
            if i:
                pg.evaluate("() => document.querySelectorAll('.fv')[1].click()")
            pg.wait_for_timeout(1200)
            bad += [(f'{k} {i + 1}쪽', x) for x in pg.evaluate(CO)]
            n += 1
    pg.remove_listener('pageerror', h)
    return bad + [('', e) for e in errs], n


def look(pg, site, path, first):
    """한 주소의 모든 쪽을 넘기며 잰다. [(자리, 문제)], 본 쪽 수"""
    errs, bad, n = [], [], 0
    h = lambda e: errs.append('스크립트 오류 ' + str(e)[:120])  # noqa: E731
    pg.on('pageerror', h)
    pg.goto(site + path, wait_until='load', timeout=40000)
    pg.wait_for_timeout(700)
    if first:
        tabs = pg.locator('.tb button')
        for i in range(max(1, tabs.count())):
            if tabs.count() > 1:
                tabs.nth(i).click()
            bad += [(f'{i + 1}번째 탭', x) for x in pg.evaluate(JS)]
            n += 1
    else:
        seen = set()
        for _ in range(60):
            k = pg.evaluate(AT)
            if k in seen:
                break
            seen.add(k)
            pg.wait_for_timeout(60)
            bad += [(k, x) for x in pg.evaluate(JS)]
            n += 1
            pg.evaluate("() => document.querySelector('.tabs .nx [data-step=\"1\"]').click()")
            pg.wait_for_timeout(110)
    pg.remove_listener('pageerror', h)
    return bad + [('', e) for e in errs], n


def pick(all_, before, per=PER):
    """어제 걸린 곳 먼저, 나머지는 어제 본 다음 차례부터 돌아가며"""
    hot = [t for t in all_ if t in {b['t'] for b in before.get('bad', [])}]
    last = before.get('last')
    i = all_.index(last) + 1 if last in all_ else 0
    turn = [t for t in all_[i:] + all_[:i] if t not in hot][:max(0, per - len(hot))]
    return hot[:per] + turn, (turn[-1] if turn else last)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default='https://seoks.app')
    ap.add_argument('--only')
    ap.add_argument('--co', help='옛 틀 100곳 가운데 볼 티커')
    ap.add_argument('--no-letter', action='store_true')
    a = ap.parse_args()
    req = urllib.request.Request(a.site + '/top100/c/list.json', headers={'User-Agent': 'Mozilla/5.0'})
    all_ = json.load(urllib.request.urlopen(req, timeout=30))
    before = U.load(OUT, {}) or {}
    todo, last = (a.only.split(','), before.get('last')) if a.only else pick(all_, before)
    req = urllib.request.Request(a.site + '/top100/data/reports.json', headers={'User-Agent': 'Mozilla/5.0'})
    old = sorted(json.load(urllib.request.urlopen(req, timeout=30)))
    b_co = {'last': before.get('last_co'), 'bad': [x for x in before.get('bad', []) if x.get('co')]}
    todo_co, last_co = (a.co.split(','), b_co['last']) if a.co else ([], b_co['last']) if a.only else pick(old, b_co, PER_CO)
    from playwright.sync_api import sync_playwright
    bad, seen = [], 0
    with sync_playwright() as pw:
        b = U.browser(pw)
        for name, w, h in SIZES:
            pg = b.new_page(viewport={'width': w, 'height': h})
            for t in [''] + todo:
                try:
                    r, n = look(pg, a.site, f'/top100/c/{t}.html' if t else '/top100/first/', not t)
                except Exception as e:  # noqa: BLE001
                    r, n = [('', f'열지 못함 {type(e).__name__}')], 0
                seen += n
                bad += [{'t': t or '첫 화면', 'size': f'{name} {w}×{h}', 'at': at.strip(), 'what': x} for at, x in r]
            pg.close()
        for name, w, h in SIZES_CO if todo_co else []:
            pg = b.new_page(viewport={'width': w, 'height': h})
            for t in ['모아 보는 화면'] + todo_co:
                try:
                    r, n = look_co(pg, a.site, t) if t in old else look_home(pg, a.site)
                except Exception as e:  # noqa: BLE001
                    r, n = [('', f'열지 못함 {type(e).__name__}')], 0
                seen += n
                bad += [{'t': t, 'co': 1, 'size': f'{name} {w}×{h}', 'at': at.strip(), 'what': x} for at, x in r]
            pg.close()
        b.close()
    doc = {'at': U.now().isoformat(timespec='minutes'), 'companies': todo, 'companies_100': todo_co, 'pages': seen, 'last': last, 'last_co': last_co, 'bad': bad[:80]}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(f'TOP100 한 화면 검사: 회사 {len(todo) + len(todo_co)}곳, 쪽 {seen}, 문제 {len(bad)}')
    for x in bad[:20]:
        print(' -', x['t'], x['size'], x['at'], x['what'])
    base = os.path.join(HUB, 'core', 'signal', 'hq', 'inbox')
    if bad and not a.no_letter and not glob.glob(os.path.join(base, '*TOP100-한화면.md')):          # 아직 안 읽은 편지가 있으면 또 보내지 않는다
        os.makedirs(base, exist_ok=True)
        with open(os.path.join(base, f'{U.now():%Y%m%d-%H%M}-TOP100-한화면.md'), 'w', encoding='utf-8') as f:
            f.write('\n'.join([f'# TOP100 화면이 한 장에 안 맞는 곳 {len(bad)}군데', '- 보낸 곳: 서버 radar-onepage(core/radar/onepage.py)', '- 받는 곳: hq(스레드 「실적 레이더와 TOP100 함께 만들기」)', '- 급함: 다음 정기', '- 종류: 경보', '',
                               '## 고칠 것'] + [f"- {x['t']}, {x['size']}, {x['at']}: {x['what']}" for x in bad[:15]] + ['', '전체는 core/ops/radar_onepage.json. 틀은 core/radar/v3/book.js와 top100/first/first.js, 100곳은 top100 저장소의 fit.js.', '']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
