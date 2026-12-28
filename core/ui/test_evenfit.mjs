/* 고른 줄 맞춤 시험(evenfit.js) — node core/ui/test_evenfit.mjs. playwright가 있어야 한다.
   2026-12-27 석스님 "글자정렬 완전 구린대.. 이러면 보기가 싫어". 보는 것: 끝이 맞나, 낱말 사이가 벌어지지 않았나, 옆으로 넘치지 않나, 풀면 원래 글로 돌아오나. */
import { createRequire } from 'module';
import { readFileSync, readdirSync } from 'fs';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
const JS = readFileSync(new URL('./evenfit.js', import.meta.url), 'utf8');
const DIR = new URL('../brief/editions/', import.meta.url), LAST = readdirSync(DIR).filter(f => /^\d{4}-\d\d-\d\d\.json$/.test(f)).sort().pop();   // 가장 새 판의 글로 잰다
const ED = JSON.parse(readFileSync(new URL(LAST, DIR), 'utf8'));
const num = t => t.replace(/\{\{(n\d+)\}\}/g, (_, k) => ED.nums[k]?.d ?? '1.2%');
const T = [ED.front.summary, ED.front.meaning.why, ...ED.front.hot.slice(0, 4).flatMap(h => [].concat(h.meaning, h.fact))].flat().filter(x => typeof x === 'string').flatMap(x => num(x).split('\n\n'));
T.push('가격이올랐다가내려간매우긴낱말하나가칸보다길면한줄로펴진채잘리지않아야한다 그렇다 정말로 그렇다.');
const b = await chromium.launch(), bad = []; let n = 0;
for (const [w, ls] of [[330, 0], [480, 0], [620, 0], [900, 0], [620, -.1], [900, -.1]]) {   // -.1em: 빈칸이 글자의 0.2배보다 좁은 글(사파리의 명조, 12/29). 이런 글을 통째로 포기하던 것
  const p = await b.newPage({ viewport: { width: 1000, height: 900 } });
  await p.setContent(`<body style="font:17px/1.7 sans-serif;letter-spacing:${ls}em;margin:0">${T.map(t => `<p style="width:${w}px;margin:0 0 14px">${t.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</p>`).join('')}`);
  await p.addScriptTag({ content: JS });
  const R = await p.evaluate(() => [...document.querySelectorAll('p')].map(e => {
    const t0 = e.textContent; const f = EvenFit.fit(e), lf = f && (f.L <= 6 && f.gp > .55 || f.gp > .32); if (f && f.L <= 6 && f.gp > .55) EvenFit.fit(e, true); const W = e.getBoundingClientRect(), L = new Map(), r = document.createRange(), wk = document.createTreeWalker(e, 4); let gap = 0, x;
    while ((x = wk.nextNode())) for (let i = 0; i < x.length; i++) { r.setStart(x, i); r.setEnd(x, i + 1); const q = r.getClientRects()[0]; if (!q || !q.width) continue; const k = Math.round(q.top / 6); if (x.data[i] === ' ') { gap = Math.max(gap, q.width); continue; } const o = L.get(k) || [1e9, 0]; L.set(k, [Math.min(o[0], q.left), Math.max(o[1], q.right)]); }
    const K = [...L.keys()].sort((a, b) => a - b), on = !!e.dataset.ef, off = on && !lf && e.style.letterSpacing !== 'x' && f ? Math.max(0, ...K.slice(0, -1).map(k => Math.abs(W.right - L.get(k)[1]))) : 0, over = Math.max(...K.map(k => L.get(k)[1])) - W.right;
    EvenFit.undo(e); return { on, off, over, gap: gap / 17, back: e.textContent === t0 && !e.querySelector('tf-l,br'), s: t0.slice(0, 30) };
  }));
  for (const q of R) { n++; if (q.off > 3) bad.push([w, '끝이 안 맞음', q.off, q.s]); if (q.over > 1.5 && q.on) bad.push([w, '옆으로 넘침', q.over, q.s]); if (q.on && w >= 480 && q.gap > .75) bad.push([w, '낱말 사이가 벌어짐', q.gap, q.s]); if (!q.back) bad.push([w, '풀어도 원래대로 안 됨', 0, q.s]); }
  if (R.filter(q => q.on).length < R.length * .6 && w >= 480) bad.push([w, '맞춘 글이 너무 적음', 0, '']);
  await p.close();
}
// 14px 문장은 그보다 작아지지 않는다(12/29: 사파리 핫이슈 본문이 13.58px로 줄었다)
{ const p = await b.newPage(); await p.setContent(`<body style="font:14px/1.7 sans-serif;margin:0">${T.map((t, i) => `<p style="width:${400 + i % 9 * 60}px">${t.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</p>`).join('')}`); await p.addScriptTag({ content: JS });
  const low = await p.evaluate(() => [...document.querySelectorAll('p')].filter(e => { EvenFit.fit(e, 'tight'); return parseFloat(getComputedStyle(e).fontSize) < 13.99; }).length); n += T.length; if (low) bad.push([14, '14px보다 작아진 글', low, '']); await p.close(); }
await b.close();
for (const x of bad) console.log('✗', ...x);
console.log(bad.length ? `막음 ${bad.length}` : `통과 · 글 ${n}`); process.exit(bad.length ? 1 : 0);
