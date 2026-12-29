// 올리기 전(화면 파일)과 올린 뒤(주소)에 글을 검사한다. PC와 휴대폰에서 열어 본다.
// 쓰는 법: node 글검사.js <주소 또는 글.html> [--그림 <만든 폴더>]
//   --그림  그 폴더의 1-, 2-, 3- 그림과 글에 든 그림이 같은지, 그림 설명의 사진 이름이 그림과 맞는지도 본다.
const 크기 = 17, 글자색 = 'rgb(34, 34, 34)';   // 정해진 본문 글자. #222222
let chromium; try { ({chromium} = require('playwright')) } catch (e) { console.error('playwright가 없다: npm i playwright && npx playwright install chromium'); process.exit(2) }
const fs = require('fs'), path = require('path'), {pathToFileURL} = require('url');
const opt = k => { const i = process.argv.indexOf(k); return i < 0 ? null : process.argv[i + 1] };
const src = process.argv[2]; if (!src) { console.error('주소나 파일을 적는다'); process.exit(2) }
const web = /^https?:/.test(src), dir = opt('--그림');
const VIEW = [['PC', {viewport: {width: 1440, height: 1000}}], ['휴대폰', {viewport: {width: 390, height: 844}, isMobile: true, hasTouch: true, userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'}]];

const look = ({size, color, web}) => {
  const bad = [], see = [], P = [...document.querySelectorAll('p')].filter(e => !e.closest('figure,figcaption,footer,blockquote') && !e.matches('.c'));
  const sum = new Map(); for (const e of P) sum.set(e.parentElement, (sum.get(e.parentElement) || 0) + e.innerText.trim().length);
  const box = [...sum].sort((a, b) => b[1] - a[1])[0]?.[0]; if (!box) return {bad: ['본문을 못 찾았다'], see, imgs: [], text: ''};
  const S = s => s.length > 24 ? s.slice(0, 24) + '…' : s, B = P.filter(e => e.parentElement === box && e.innerText.trim()), sizes = new Map(), colors = new Map();
  for (const e of B) {
    const t = e.innerText.trim(), cs = getComputedStyle(e), W = document.createTreeWalker(e, 4), L = []; let l = null, n;
    if (cs.textAlign !== 'justify') bad.push(`양쪽 정렬이 아니다(${cs.textAlign}): ${S(t)}`);
    if (/font-size/.test(e.getAttribute('style') || '')) bad.push(`글자 크기를 문단에 바로 넣었다. 휴대폰에서 줄 사이가 좁아지니 안쪽 span에 넣는다: ${S(t)}`);
    while (n = W.nextNode()) { const c = getComputedStyle(n.parentElement); if (n.data.trim()) sizes.set(c.fontSize, (sizes.get(c.fontSize) || 0) + n.data.trim().length); if (n.data.trim()) colors.set(c.color, 1); if (c.wordBreak === 'keep-all') { bad.push(`낱말째 줄을 바꾼다(keep-all): ${S(t)}`); break }
      for (let i = 0; i < n.data.length; i++) { const g = document.createRange(); g.setStart(n, i); g.setEnd(n, i + 1); const q = g.getBoundingClientRect(); if (!q.width) continue; if (!l || q.top > l.y + 8) L.push(l = {y: q.top, s: '', gap: 0, f: parseFloat(c.fontSize)}); l.s += n.data[i]; if (/\s/.test(n.data[i])) l.gap = Math.max(l.gap, q.width) } }
    L.forEach((x, i) => { if (i < L.length - 1 && x.gap > .6 * x.f) bad.push(`낱말 사이가 벌어졌다(${x.gap.toFixed(1)}px): ${S(x.s.trim())}`) });
    if (L.length > 1) { const h = (L[L.length - 1].y - L[0].y) / (L.length - 1); if (h < 1.55 * L[0].f) bad.push(`줄 사이가 좁다(글자 ${L[0].f}px에 줄 ${h.toFixed(1)}px): ${S(t)}`); if (L[L.length - 1].s.trim().length < 5) see.push(`끝줄이 너무 짧다: ${L[L.length - 1].s.trim()}`) }
  }
  const z = [...sizes].sort((a, b) => b[1] - a[1]).map(x => x[0]); if (z.length > 1) bad.push(`본문 글자 크기가 섞였다: ${z.join(', ')}`);
  for (const x of z) if (Math.abs(parseFloat(x) - size) > .1) bad.push(`본문 글자가 ${size}px이 아니다: ${x}`);
  for (const x of colors.keys()) if (x !== color) bad.push(`본문 글자색이 #222222가 아니다: ${x}`);
  const imgs = [...box.querySelectorAll('img')].filter(i => i.getBoundingClientRect().width > 200).map(i => { const f = i.closest('figure'), c = f ? f.querySelector('figcaption') : (i.nextElementSibling?.matches('.c,figcaption') ? i.nextElementSibling : null); if (c && c.innerText.trim() && getComputedStyle(c).textAlign !== 'center') bad.push(`그림 설명이 가운데가 아니다: ${S(c.innerText)}`); return {src: i.src, cap: c ? c.innerText.trim() : ''} });
  if (!web) { let e = box, c; while (e && /rgba\(.*, 0\)|transparent/.test(c = getComputedStyle(e).backgroundColor)) e = e.parentElement; if (!e) bad.push('흰 배경을 정하지 않았다. 어두운 화면에서 검게 보인다'); else if (Math.min(...c.match(/\d+/g).slice(0, 3)) < 230) bad.push(`배경이 희지 않다: ${c}`) }
  return {bad, see, imgs, z: z[0], text: B.map(e => e.innerText.trim())};
};
// '합니다'처럼 받침 ㅂ 뒤의 니다만 잡는다. '아니다'는 괜찮다
const polite = s => { const m = s.match(/(.)니다[.?!]*$/); return m ? (m[1].charCodeAt(0) - 0xAC00) % 28 === 17 : /(세요|[아어해예에]요|죠)[.?!]*$/.test(s) };
const words = T => { const bad = [], see = []; for (const t of T) {
  for (const s of t.split(/(?<=[다요까죠][.?!])\s+/)) if (polite(s.trim())) bad.push(`말끝이 '~한다, ~이다'가 아니다: ${s.trim().slice(-24)}`);
  if (/\d\s?%/.test(t) && /답|응답|조사|설문/.test(t) && !/\d\s?(곳|명|개사|개 회사|가구|사람)/.test(t)) see.push(`누가, 몇 곳이 답했는지 안 보인다: ${t.slice(0, 40)}…`);
} return {bad, see} };

(async () => {
  const b = await chromium.launch(), bad = new Set(), see = new Set(); let one;
  for (const [n, o] of VIEW) {
    const c = await b.newContext(o), p = await c.newPage(); const r = await p.goto(web ? encodeURI(decodeURI(src)) : pathToFileURL(path.resolve(src)).href, {waitUntil: 'load', timeout: 60000});
    if (web && !r.ok()) { console.error('못 열었다', r.status()); process.exit(2) }
    await p.evaluate(async () => { for (let y = 0; y < document.body.scrollHeight; y += 800) { scrollTo(0, y); await new Promise(r => setTimeout(r, 60)) } }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(800);
    const v = await p.evaluate(look, {size: 크기, color: 글자색, web}); v.bad.forEach(x => bad.add(`${n}: ${x}`)); v.see.forEach(x => see.add(`${n}: ${x}`)); console.log(`${n} 본문 글자 ${v.z}, 문단 ${v.text.length}, 그림 ${v.imgs.length}`);
    if (!one) { one = v; for (const i of v.imgs) i.buf = i.src.startsWith('file:') ? fs.readFileSync(require('url').fileURLToPath(i.src)) : await (await c.request.get(i.src)).body() }
    await c.close();
  }
  const w = words(one.text); w.bad.forEach(x => bad.add(x)); w.see.forEach(x => see.add(x));
  if (dir) {
    const F = fs.readdirSync(dir).filter(f => /^\d+-.*\.(jpe?g|png|gif)$/.test(f)).sort((a, c) => parseInt(a) - parseInt(c)), J = fs.existsSync(path.join(dir, '그림.json')) ? JSON.parse(fs.readFileSync(path.join(dir, '그림.json'))) : null;
    if (F.length !== one.imgs.length) bad.add(`그림 수가 다르다: 만든 것 ${F.length}, 글에 든 것 ${one.imgs.length}`);
    const p = await b.newPage(), small = f => p.evaluate(async u => { const i = await createImageBitmap(await (await fetch(u)).blob(), {resizeWidth: 48, resizeHeight: 36, resizeQuality: 'high'}); const c = document.createElement('canvas'); c.width = 48; c.height = 36; const g = c.getContext('2d'); g.drawImage(i, 0, 0); return [...g.getImageData(0, 0, 48, 36).data] }, 'data:image/jpeg;base64,' + f.toString('base64'));
    for (let i = 0; i < Math.min(F.length, one.imgs.length); i++) {
      const a = await small(fs.readFileSync(path.join(dir, F[i]))), q = await small(one.imgs[i].buf), d = a.reduce((s, x, k) => s + Math.abs(x - q[k]), 0) / a.length;
      if (d > 4) bad.add(`${i + 1}번째 그림이 만든 것(${F[i]})과 다르다. 옛 그림이 남았는지 본다(차이 ${d.toFixed(1)})`);
      const m = J && J[F[i].replace(/\.\w+$/, '')], cap = one.imgs[i].cap; if (!m) continue;
      for (const x of m['사진']) if (!cap.includes(x)) bad.add(`${i + 1}번째 그림 설명에 사진 작가 ${x}가 없다: "${cap}"`);
      if (!m['사진'].length && /사진/.test(cap)) bad.add(`${i + 1}번째 그림에는 사진이 없는데 설명에 사진이 있다. 옛 설명이다: "${cap}"`);
      const named = (cap.match(/사진\s+(.+)$/) || [])[1]; if (named && m['사진'].length) for (const x of named.split(/,\s*/)) if (!m['사진'].includes(x.trim())) bad.add(`${i + 1}번째 그림 설명의 이름 ${x.trim()}는 이 그림의 사진이 아니다. 옛 설명이다`);
    }
  }
  console.log(bad.size ? '고칠 것' : '이상 없음', src); bad.forEach(x => console.log('  - ' + x)); if (see.size) { console.log('눈으로 볼 것'); see.forEach(x => console.log('  - ' + x)) }
  await b.close(); process.exit(bad.size ? 1 : 0);
})();
