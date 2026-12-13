"""글자 맞춤 검사 — 화면의 여러 줄 글 상자 가운데 양쪽 끝이 안 맞는(들쭉) 자리를 찾아 셀렉터별로 센다.
2026-12-12 석스님 "브리프 모든 부분 자간 조정, 양쪽 정렬.. 10번도 더 얘기한 거 같아 / 이것도 어디 스킬로 넣든 지침으로 넣든 해".
화면을 새로 만들거나 고치면 이 검사 '들쭉 0'이 끝낸 조건이다(core/WRITING.md 3절).

  python3 core/ui/audit_textfit.py                     # 브리프 7탭 × 세로·폰
  python3 core/ui/audit_textfit.py --tabs front,lens --sizes 세로,가로,폰
  python3 core/ui/audit_textfit.py --url /seokonomy/   # 다른 화면 한 장
저장소 뿌리를 그대로 띄우고, 없는 파일은 seoks.app에서 받는다(브라우저 요청). 끝 코드: 들쭉 0이면 0, 있으면 1.
예외로 세지 않는 것: 한 줄짜리, 가운데·오른쪽 정렬, 글자 6개보다 좁은 칸, data-textfit="off", 옆에 뜬 상자(float) 옆 줄은 그 상자 앞까지로 잰다.
"""
import asyncio, json, sys, os
from playwright.async_api import async_playwright

import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--root', default=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
ap.add_argument('--tabs', default='front,brief,desk,lens,flow,chart,port')
ap.add_argument('--url', default='', help='브리프 대신 볼 화면 주소(예: /seokonomy/)')
ap.add_argument('--sizes', default='세로,폰')
ap.add_argument('--wait', type=float, default=5.0)
ap.add_argument('--font-dir', default='', help='CDN이 막힌 곳: npm pack pretendard 푼 폴더(package) — jsdelivr Pretendard 요청을 여기서 채움(12/13 B)')
A = ap.parse_args()
ROOT = A.root
ALLSIZE = {'세로': (1032, 1376), '가로': (1376, 1032), '폰': (390, 844)}
SIZES = {k: ALLSIZE[k] for k in A.sizes.split(',')}
TABS = [A.url] if A.url else ['/brief/#' + t for t in A.tabs.split(',')]
CACHE = {}

AUDIT = r"""
() => {
  const out = [], rg = document.createRange();
  const path = el => { const p = []; let e = el; for (let i = 0; e && i < 3 && e !== document.body; i++, e = e.parentElement) { let s = e.tagName.toLowerCase(); if (e.id) s += '#' + e.id; const c = [...e.classList].filter(x => !/^(on|up|down)$/.test(x)).slice(0, 2); if (c.length) s += '.' + c.join('.'); p.unshift(s); } return p.join(' > '); };
  const v = document.querySelector('#v-' + (location.hash.replace(/^#/, '').split('/')[0] || 'front'));
  const all = (v && v.classList.contains('view') ? v : document.body).querySelectorAll('*');
  for (const el of all) {
    if (el.closest('svg,button,select,textarea,input,nav,script,style,code,pre,[data-textfit="off"]')) continue;
    if (/^(TF-L|TF-N|TF-J|B|I|EM|STRONG|SPAN|A|SMALL|SUP|SUB|MARK|BR|WBR|IMG)$/.test(el.tagName)) continue;
    const cs = getComputedStyle(el); if (/^(inline|contents|none)$/.test(cs.display) || /flex|grid/.test(cs.display)) continue;
    if (!el.offsetWidth || (el.checkVisibility && !el.checkVisibility())) continue;
    // 이 상자가 직접 가진 글(안의 블록 자식은 빼고)
    let txt = ''; for (const n of el.childNodes) { if (n.nodeType === 3) txt += n.data; else if (n.nodeType === 1) { const d = getComputedStyle(n).display; if (/^inline/.test(d) || d === 'contents') txt += n.textContent; } }
    txt = txt.replace(/\s+/g, ' ').trim(); if (txt.length < 12) continue;
    rg.selectNodeContents(el); const rects = [...rg.getClientRects()].filter(r => r.width > 1 && r.height > 4);
    const lines = []; for (const r of rects) { const L = lines.find(l => Math.abs(l.top - r.top) < r.height * .5 || (r.top >= l.top - 2 && r.bottom <= l.bottom + 2)); if (L) { L.left = Math.min(L.left, r.left); L.right = Math.max(L.right, r.right); L.bottom = Math.max(L.bottom, r.bottom); } else lines.push({top: r.top, bottom: r.bottom, left: r.left, right: r.right}); }
    lines.sort((a, b) => a.top - b.top);
    // 블록 자식 줄 빼기: 이 상자 안 블록 자식 영역에 든 줄은 버림
    const kids = [...el.children].filter(k => { const d = getComputedStyle(k).display; return !/^inline/.test(d) && d !== 'contents' && d !== 'none'; }).map(k => k.getBoundingClientRect());
    const own = lines.filter(l => !kids.some(k => l.top >= k.top - 1 && l.bottom <= k.bottom + 1));
    if (own.length < 2) continue;
    const b = el.getBoundingClientRect(), R = b.right - parseFloat(cs.paddingRight) - parseFloat(cs.borderRightWidth);
    if (!/^(start|left|justify)$/.test(cs.textAlign)) continue;
    if (el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) < parseFloat(cs.fontSize) * 6) continue;
    const fl = [...document.querySelectorAll('*')].filter(x => getComputedStyle(x).float !== 'none').map(x => { const r = x.getBoundingClientRect(); const s = getComputedStyle(x); return {l: r.left - parseFloat(s.marginLeft), t: r.top - parseFloat(s.marginTop), b: r.bottom + parseFloat(s.marginBottom)}; });
    // 줄 끝이 <br> 이거나 바로 아래가 블록 자식이면 그 줄은 덩이의 마지막 줄 — 세지 않는다
    const brs = [...el.querySelectorAll('br:not(.tf-br)')].map(x => { const r = x.getBoundingClientRect(); return (r.top + r.bottom) / 2; });
    const runEnd = (l, i) => brs.some(y => y >= l.top - 1 && y <= l.bottom + 1) || (own[i + 1] && kids.some(k => k.top >= l.bottom - 2 && k.top <= own[i + 1].top + 2));
    const body = own.slice(0, -1).filter((l, i) => !runEnd(l, i)); if (!body.length) continue; const rag = body.map(l => { let r = R; for (const f of fl) if (f.t < l.bottom && f.b > l.top && f.l > l.left + 20) r = Math.min(r, f.l); return r - l.right; });
    const bad = rag.filter(x => x > 4).length;
    out.push({sel: path(el), align: cs.textAlign, ls: cs.letterSpacing, n: own.length, bad, maxrag: Math.round(Math.max(...rag)), fitted: el.hasAttribute('data-tf-back') ? 'back' : !!el.querySelector('tf-l'), chars: txt.length, sample: txt.slice(0, 40)});
  }
  return out;
}
"""

async def main():
    async with async_playwright() as p:
        br = await p.chromium.launch()
        res = {}
        for sz, (w, h) in SIZES.items():
            ctx = await br.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1)
            async def handle(route):
                u = route.request.url.split('x.test', 1)[1]
                pth = u.split('?')[0].split('#')[0]
                if pth.endswith('/'): pth += 'index.html'
                f = os.path.join(ROOT, pth.lstrip('/'))
                if os.path.isfile(f):
                    return await route.fulfill(path=f)
                r = await route.fetch(url='https://seoks.app' + u)
                if r.status >= 400: print('못 받음', u, r.status, file=sys.stderr)
                await route.fulfill(response=r)
            await ctx.route('http://x.test/**', handle)
            if A.font_dir:
                async def font(route):
                    rel = route.request.url.split('/dist/', 1)[-1].split('?')[0]
                    f = os.path.join(A.font_dir, 'dist', rel)
                    if os.path.isfile(f):
                        return await route.fulfill(path=f, headers={'access-control-allow-origin': '*'})
                    return await route.continue_()
                await ctx.route('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@*/dist/**', font)
            pg = await ctx.new_page()
            for t in TABS:
                await pg.goto(f'http://x.test{t}')
                await pg.wait_for_timeout(A.wait * 1000)
                await pg.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
                await pg.wait_for_timeout(2000)
                if t == TABS[0]:
                    fok = await pg.evaluate("document.fonts.check('16px \"Pretendard Variable\"') && [...document.fonts].some(f => /Pretendard/.test(f.family) && f.status === 'loaded')")
                    print(f'글꼴 {sz}: Pretendard {"실제" if fok else "못 읽음(대체 글꼴)"}', file=sys.stderr)
                r = await pg.evaluate(AUDIT)
                res[f'{sz} {t}'] = r
            await ctx.close()
        await br.close()
    for k, rows in res.items():
        badrows = [r for r in rows if r['bad']]
        print(f'## {k}: 여러 줄 상자 {len(rows)} · 들쭉 {len(badrows)}')
        agg = {}
        for r in badrows:
            a = agg.setdefault(r['sel'], [0, 0, r['align'], r['fitted'], r['sample'], 0])
            a[0] += 1; a[1] += r['bad']; a[5] = max(a[5], r['maxrag'])
        for s, a in sorted(agg.items(), key=lambda x: -x[1][1])[:40]:
            print(f'  {a[0]:>3}상자 {a[1]:>3}줄 최대{a[5]:>4}px {a[2]:<8} 맞춤={a[3]} | {s} | {a[4]}')
    total = sum(1 for rows in res.values() for r in rows if r['bad'])
    print(f'합계 들쭉 {total}상자' + (' — 통과' if not total else ' — 고칠 것'))
    return total

sys.exit(1 if asyncio.run(main()) else 0)
