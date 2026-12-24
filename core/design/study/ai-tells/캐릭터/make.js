/* 티 카드 일곱 장을 다시 만든다: node make.js [카드,카드]
   그림은 teams/M/sheet의 110명을 그대로 불러 쓰고, 티 하나만 넣고 뺀다. 글은 cards.json. 나가는 곳은 elements/ai-char-* */
const { chromium } = require('playwright'), fs = require('fs'), http = require('http'), path = require('path');
const S = path.join(__dirname, '../../teams/M/sheet'), OUT = path.join(__dirname, '../../elements'), T = JSON.parse(fs.readFileSync(path.join(__dirname, 'cards.json'))), pick = (process.argv[2] || '').split(',').filter(Boolean);

/* 브라우저 안에서 도는 그림 그리기. side: 0 왼쪽(티 있음), 1 오른쪽(티 뺌) */
async function scenes(id, side) {
  const { wrap, wrapF, defs, extent, at, heroOf } = window.KIT.draw, info = window.KIT.info, W = 800, H = 760;
  const need = async k => { const g = (info[k] || {}).group; if (g && !Cards[k]) await new Promise(r => { const s = document.createElement('script'); s.src = `cast/${g}.js`; s.onload = r; document.body.append(s); }); };
  let D = '', B = ''; const seen = new Set(), def = k => { if (!seen.has(k)) { seen.add(k); D += defs(k); } }, bg = k => Cards[k].stage || Cards[k].bg || '#eee';
  const rect = (x, y, w, h, c) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"/>`;
  const box = (x, y, w, h, inner) => { const c = 'b' + side + D.length + '_' + Math.round(x + y); D += `<clipPath id="${c}"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath>`; return `<g clip-path="url(#${c})">${inner}</g>`; };
  /* 얼굴 한 칸. z 배로 키우고 (dx, dy)만큼 옮긴다 */
  const face = (k, x, y, w, h, f, o = {}) => { def(k); const c = Cards[k], fb = c.faceBox, U = Math.max(w, h) / fb.h * (o.z || 1), svg = c.draw({ yaw: o.yaw ?? 24, tilt: o.tilt || 0, bust: 1, face: f }); return rect(x, y, w, h, bg(k)) + box(x, y, w, h, at(x + w / 2 + (fb.x || 0) * U + (o.dx || 0) * w, y + h + fb.y * U + (o.dy || 0) * h, U, wrapF(k, svg))); };
  /* 온몸. (cx, base)에 발을 놓고 w×h 안에 맞춘다 */
  const body = (k, cx, base, w, h, o, f) => { def(k); const d = Cards[k].draw(o), e = extent(d), u = Math.min(w / (e[2] - e[0]), h / (e[3] - e[1])), x = cx - (e[0] + e[2]) / 2 * u, y = base - Math.max(0, e[3]) * u; return { x, y, u, e, d, svg: at(x, y, u, f ? `<g filter="url(#${f})">${d}</g>` : wrap(k, d)) }; };
  const quad = (L, fn) => L.map((k, i) => fn(k, i % 2 * W / 2, (i >> 1) * H / 2, W / 2, H / 2)).join('');
  if (id === 'cheek') { const L = ['icegolem', 'knightess', 'baker', 'centaur']; for (const k of L) await need(k); B = quad(L, (k, x, y, w, h) => face(k, x, y, w, h, side ? {} : { flush: 1, cheek: .8 }, { z: 1.08 })); }
  if (id === 'eye-shine') { const L = [['nurse', { look: [-.5, .1] }], ['empress', {}], ['wheelchair', { look: [.5, .2] }], ['samuraiw', {}]], DY = { nurse: 2.1, empress: 1.72, wheelchair: 1.88, samuraiw: 2.2 }; for (const [k] of L) await need(k); B = L.map(([k, f], i) => face(k, 0, i * 190, W, 190, { ...f, shine: side ? 0 : 1 }, { z: 1.35, dy: DY[k] })).join(''); }
  if (id === 'smile') { const L = ['boxerold', 'empress', 'schoolgirl', 'popstar']; for (const k of L) await need(k); B = quad(L, (k, x, y, w, h) => face(k, x, y, w, h, side ? window.MOOD[k] : { mouthCurve: 1, mouthW: 1.05 }, { z: 1.06 })); }
  if (id === 'ground-oval') {
    const L = [['knightess', 225, 400], ['penguin', 580, 380]]; for (const [k] of L) await need(k);
    B = rect(0, 0, W, H, '#F3D9A4') + rect(0, 470, W, 290, '#E4BE7C');
    const P = L.map(([k, cx, w]) => ({ k, cx, ...body(k, cx, 600, w, 540, heroOf(k).o) }));
    if (side) { D += `<filter id="sil" x="-50%" y="-50%" width="200%" height="200%" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="0 0 0 0 .50  0 0 0 0 .30  0 0 0 0 .16  0 0 0 .62 0"/></filter>`; B += P.map(p => `<g transform="translate(${p.x} ${p.y - 4}) matrix(1 0 .62 -.3 0 0) scale(${p.u})" filter="url(#sil)">${p.d}</g>`).join(''); }
    else B += P.map(p => `<ellipse cx="${p.cx}" cy="602" rx="${(p.e[2] - p.e[0]) * p.u * .36}" ry="13" fill="#000" opacity=".16"/>`).join('');
    B += P.map(p => p.svg).join('');
  }
  if (id === 'airbrush') {
    const L = [['wyrmling', 410, 690, 700, 640]]; for (const [k] of L) await need(k);
    if (!side) D += `<filter id="air" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feGaussianBlur in="SourceGraphic" stdDeviation=".06" result="soft"/><feComposite in="soft" in2="SourceAlpha" operator="in" result="s1"/><feGaussianBlur in="SourceAlpha" stdDeviation=".17" result="a"/><feDiffuseLighting in="a" surfaceScale=".3" diffuseConstant="1.2" lighting-color="#fff" result="lit0"><feDistantLight azimuth="240" elevation="58"/></feDiffuseLighting><feGaussianBlur in="lit0" stdDeviation=".05" result="lit"/><feBlend in="s1" in2="lit" mode="multiply" result="m"/><feSpecularLighting in="a" surfaceScale=".3" specularConstant=".5" specularExponent="18" lighting-color="#fff" result="sp"><feDistantLight azimuth="240" elevation="50"/></feSpecularLighting><feComposite in="sp" in2="SourceAlpha" operator="in" result="sp2"/><feBlend in="sp2" in2="m" mode="screen" result="r"/><feComposite in="SourceGraphic" in2="r" operator="arithmetic" k2=".34" k3=".72" result="mix"/><feComposite in="mix" in2="SourceAlpha" operator="in"/></filter>`;
    B = rect(0, 0, W, H, '#CFE6DC') + L.map(([k, cx, b, w, h]) => body(k, cx, b, w, h, heroOf(k).o, side ? '' : 'air').svg).join('');
  }
  if (id === 'outline-even') {
    const L = [['pirateq', 235, 690, 400, 600], ['chickking', 590, 690, 370, 430]]; for (const [k] of L) await need(k);
    for (const [k] of L) { const t = Cards[k].top || 3, e = t / 100; D += side
      ? `<filter id="ol-${k}" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">${[[1.5, -1.7], [1.2, -.4], [.3, -1.5], [-.5, -.5], [-.5, .4], [.5, .4]].map(([x, y], i) => `<feOffset in="SourceGraphic" dx="${x * e}" dy="${y * e}" result="o${i}"/>`).join('')}<feMerge result="m">${[0, 1, 2, 3, 4, 5].map(i => `<feMergeNode in="o${i}"/>`).join('')}</feMerge><feColorMatrix type="matrix" values=".42 0 0 0 0  0 .30 0 0 .01  0 0 .34 0 .03  0 0 0 1 0" result="d"/><feMerge><feMergeNode in="d"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`
      : `<filter id="ol-${k}" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feMorphology in="SourceAlpha" operator="dilate" radius="${1.15 * e}"/><feColorMatrix type="matrix" values="0 0 0 0 .13  0 0 0 0 .11  0 0 0 0 .13  0 0 0 1 0" result="d"/><feMerge><feMergeNode in="d"/><feMergeNode in="SourceGraphic"/></feMerge></filter>`; }
    B = rect(0, 0, W, H, '#F2C9A8') + L.map(([k, cx, b, w, h]) => body(k, cx, b, w, h, heroOf(k).o, 'ol-' + k).svg).join('');
  }
  if (id === 'pose-front') {
    const L = [['ninjakid', 135, 330, 250, 230], ['ostrich', 385, 710, side ? 370 : 300, 560], ['boxerold', side ? 672 : 665, 690, 250, 330]]; for (const [k] of L) await need(k);
    B = rect(0, 0, W, H, '#F6E2B8') + rect(0, 640, W, 120, '#EBCB90');
    B += L.map(([k, cx, b, w, h]) => body(k, cx, side ? b : 690, w, h, side ? heroOf(k).o : { yaw: 0, face: heroOf(k).o.face }).svg).join('');
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" role="img"><defs>${D}</defs>${B}</svg>`;
}

const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const page = (c, a, b) => `<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(c.name)}</title>
<style>*{box-sizing:border-box;margin:0}body{font-family:Pretendard,"Apple SD Gothic Neo","Noto Sans KR",sans-serif;word-break:keep-all;color:#1d1c1a;background:#fff;min-height:100vh;display:flex;flex-direction:column}main{display:grid;grid-template-columns:1fr 1fr;gap:0 10px}section{display:flex;flex-direction:column}h2{font-size:clamp(19px,1.9vw,32px);font-weight:800;line-height:1.3;padding:20px 28px 16px}section:first-child h2{color:#76716a}svg{display:block;width:100%;height:auto}footer{display:grid;grid-template-columns:1fr 1fr;gap:0 10px;flex:1;align-items:center;padding:16px 0}dl{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;padding:0 28px}dt{font-size:16px;color:#5d5953}dd{font-size:30px;font-weight:800;font-variant-numeric:tabular-nums;line-height:1.2}dd.lo{color:#a39e96}footer p{font-size:20px;line-height:1.5;padding:0 28px}@media(max-width:760px){main,footer{grid-template-columns:1fr}h2{padding:16px 18px 12px}dl{padding:4px 18px 14px;gap:8px}dt{font-size:14px}dd{font-size:24px}footer p{font-size:17px;padding:0 18px 10px}}</style></head><body>
<main><section><h2>이래서 AI 같다</h2>${a}</section><section><h2>이렇게 바꾼다</h2>${b}</section></main>
<footer><dl>${c.count.map(([t, v]) => `<div><dt>${esc(t)}</dt><dd${v < 25 ? ' class="lo"' : ''}>${v}%</dd></div>`).join('')}</dl><p>${esc(c.how)}</p></footer></body></html>`;

(async () => {
  const srv = http.createServer((q, r) => { const p = path.join(S, decodeURIComponent(q.url.split('?')[0])); if (!fs.existsSync(p)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': p.endsWith('.html') ? 'text/html' : p.endsWith('.js') ? 'text/javascript' : 'application/json' }); r.end(fs.readFileSync(p)); }).listen(0);
  const b = await chromium.launch(), p = await b.newPage(); p.on('pageerror', e => console.log('오류', e.message));
  await p.addInitScript(() => { window.GALLERY = o => { window.KIT = o; }; }); await p.goto(`http://localhost:${srv.address().port}/one.html`); await p.waitForFunction(() => window.KIT);
  const v = await b.newPage({ viewport: { width: 1600, height: 1000 } });
  for (const c of T.filter(c => !pick.length || pick.includes(c.key))) {
    const [l, r] = [await p.evaluate(`(${scenes})(${JSON.stringify(c.key)},0)`), await p.evaluate(`(${scenes})(${JSON.stringify(c.key)},1)`)];
    /* 같은 화면에 둘이 들어가니 이름이 겹치지 않게 앞글자를 붙인다 */
    const uniq = (s, z) => s.replace(/\bid="/g, `id="${z}`).replace(/url\(#/g, `url(#${z}`).replace(/href="#/g, `href="#${z}`), d = path.join(OUT, 'ai-char-' + c.key); fs.mkdirSync(d, { recursive: true });
    fs.writeFileSync(path.join(d, 'demo.html'), page(c, uniq(l, 'L'), uniq(r, 'R')));
    fs.writeFileSync(path.join(d, 'card.json'), JSON.stringify({ id: 'ai-char-' + c.key, name: c.name, date: '2026-12-24', art: '티', work: ['AI 티 빼기/캐릭터'], ...c.card, demo: 'demo.html', by: 'M', rebuild: 'node ai-tells/캐릭터/make.js ' + c.key }, null, 1) + '\n');
    await v.goto('file://' + path.join(d, 'demo.html')); await v.screenshot({ path: path.join(d, 'demo.jpg'), type: 'jpeg', quality: 88 }); console.log(c.key, Math.round(fs.statSync(path.join(d, 'demo.html')).size / 1024) + 'KB');
  }
  await b.close(); srv.close();
})();
