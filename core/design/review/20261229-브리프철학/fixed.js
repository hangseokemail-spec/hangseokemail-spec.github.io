#!/usr/bin/env node
/* 브리프가 바뀌지 않을 것을 지켰는지 잰다. 값은 fixed.json.
   node fixed.js front <주소나 파일> · node fixed.js article <주소나 파일> · node fixed.js pair <첫 장> <기사>   어긋난 곳이 있으면 1로 끝난다 */
const fs = require('fs'), path = require('path'), {chromium} = require('playwright');
const F = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixed.json'), 'utf8'));
// 첫 장과 그 주제를 다룬 기사는 같은 조건으로 판단을 거둔다
async function pair(front, article) {
  const b = await chromium.launch(), said = [];
  for (const [u, box] of [[front, '.verdict>div'], [article, '.chk>div']]) {
    const p = await b.newPage(); await p.goto(/^https?:/.test(u) ? u : 'file://' + path.resolve(u));
    said.push(await p.evaluate(box => { const e = [...document.querySelectorAll(box)].find(e => e.querySelector('h2').textContent.includes('생각을 바꿀 조건')); return e ? e.querySelector('p').textContent.trim() : ''; }, box));
  }
  await b.close(); const ok = said[0] && said[0] === said[1];
  console.log(ok ? '첫 장과 기사의 판단 조건이 같음' : `판단 조건이 다름: ${said.join(' / ')}`); process.exit(ok ? 0 : 1);
}
(async () => {
  const [kind, where, second] = process.argv.slice(2), S = F.sheets[kind];
  if (kind === 'pair' && second) return pair(where, second);
  if (!S || !where) { console.error('쓰는 법: node fixed.js front|article <주소나 파일>'); process.exit(2); }
  const url = /^https?:/.test(where) ? where : 'file://' + path.resolve(where), b = await chromium.launch(), bad = [];
  for (const [w, h] of [[1366, 1024], [390, 844]]) {
    const p = await b.newPage({viewport: {width: w, height: h}});
    await p.goto(url); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
    const got = await p.evaluate(({F, S, w, h}) => {
      const out = [], $ = s => [...document.querySelectorAll(s)], t = e => e.textContent.replace(/\s+/g, ' ').trim(), px = e => parseFloat(getComputedStyle(e).fontSize);
      const main = document.querySelector('main'), all = [...main.querySelectorAll('*')].filter(e => e.getClientRects().length);
      // 칸의 차례
      let last = null;
      for (const s of S.order) { const e = $(s)[0]; if (!e) { out.push(`칸이 없음: ${s}`); continue; } if (last && !(last.compareDocumentPosition(e) & 4)) out.push(`차례가 바뀜: ${s}`); last = e; }
      for (const [s, L] of Object.entries(S.labels)) { const g = $(s).map(t); if (g.length !== L.length || L.some((x, i) => !x.split('|').some(y => g[i].startsWith(y)))) out.push(`칸 이름이 다름: ${g.join(', ')}`); }
      for (const [s, [a, z]] of Object.entries(S.count)) { const n = $(s).length; if (n < a || n > z) out.push(`개수 ${n}: ${s}은 ${a}~${z}`); }
      // 글의 길이
      for (const [s, [a, z]] of Object.entries(S.len)) for (const e of $(s)) { const n = t(e).length; if (n < a || n > z) out.push(`글 길이 ${n}자(${a}~${z}): ${t(e).slice(0, 24)}`); }
      for (const s of S.one) for (const e of $(s)) if ((t(e).match(/[.?!](\s|$)/g) || []).length !== 1) out.push(`한 문장이 아님: ${t(e).slice(0, 30)}`);
      for (const x of F.hard) if (all.some(e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.includes(x)))) out.push(`풀어 써야 할 말: ${x}`);
      // 글자 크기. 가장 큰 글자는 제목 하나
      const say = all.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim())), odd = [...new Set(say.map(px))].filter(n => !F.sizes.some(s => Math.abs(n / s - 1) < .031));   // 문단 끝을 고르게 맞추는 evenfit.js가 글자를 3%까지 줄이거나 키운다
      if (odd.length) out.push(`정하지 않은 글자 크기: ${odd.join(', ')}`);
      const h1 = main.querySelector('h1'); if (w > 899 && say.some(e => e !== h1 && !h1.contains(e) && px(e) >= px(h1))) out.push('제목보다 큰 글자가 있음');
      // 그림의 종류, 색의 뜻, 크기의 정직함
      const boxes = $('.fig>div,.pic,.fig .dots').filter(e => !e.parentElement.closest('.ten,.pic,.made'));
      for (const e of boxes) if (![...e.classList].some(c => F.kinds[c])) out.push(`정하지 않은 그림: ${e.className}`);
      for (const e of boxes) {
        for (const m of e.querySelectorAll('i')) { const c = getComputedStyle(m).backgroundColor; if (c !== 'rgba(0, 0, 0, 0)' && c !== F.colors.on && !F.colors.base.includes(c)) out.push(`뜻이 없는 색: ${c}`); }
        const V = [...e.querySelectorAll('[data-v]')].filter(m => +m.dataset.v > 0), side = e.classList.contains('bar') ? 'height' : 'width';
        const top = Math.max(...V.map(m => +m.dataset.v));
        V.forEach((m, i) => { const err = Math.abs(m.getBoundingClientRect()[side] - m.dataset.v / top * Math.max(...V.map(x => x.getBoundingClientRect()[side]))); if (err > 2) out.push(`막대 길이가 값과 다름: ${m.dataset.v}`); });
        if (!V.length && !e.matches('.ten,.dots,.day,.made')) out.push(`막대에 값(data-v)이 없음: ${e.className}`);
      }
      for (const e of $('.u,.d')) if (!/^[▲▼+−-]/.test(t(e))) out.push(`빨강과 파랑은 오르고 내린 값에만: ${t(e)}`);
      // 열 번 가운데 몇 번: 비율과 센 횟수를 함께 적는다
      for (const e of $('.ten')) {
        for (const s of e.querySelectorAll('small')) if (!/\d+%.*\d+회/.test(t(s))) out.push(`비율과 센 횟수가 없음: ${t(s)}`);
      }
      // 시장 전망의 과거 비율은 몇 번 가운데 몇 번인지 적는다
      const past = $('.market p')[0]; if (past && /(올랐|내렸)다/.test(t(past)) && !/\d+번 (중|가운데)/.test(t(past))) out.push(`과거 비율에 센 횟수가 없음: ${t(past).slice(0, 40)}`);
      // 어디까지 왔나에는 지금 몇 %인지 적고, 켜진 칸과 맞아야 한다
      for (const e of $('.stage p')) { const now = e.querySelector('[data-now]'), v = now ? parseFloat(t(now)) : NaN, said = t(e.querySelector('strong')); if (!now || !/\d/.test(t(now))) out.push('어디까지 왔나에 지금 값이 없음'); else if (/%/.test(t(now)) && said !== (v < 2 ? '막 시작' : v <= 20 ? '퍼지는 중' : '자리 잡음')) out.push(`지금 값 ${v}%와 단계 이름이 다름: ${said}`); }
      for (const e of $('.src span')) if (!/\d/.test(t(e.querySelector('small') || e))) out.push(`출처에 날짜가 없음: ${t(e)}`);
      // 한 화면
      if (document.documentElement.scrollWidth > w) out.push('가로로 넘침');
      if (w === 1366) { const y = main.getBoundingClientRect().bottom; if (y > h + 1) out.push(`한 화면을 ${Math.round(y - h)}px 넘음`); if (y < h - 32) out.push(`아래가 ${Math.round(h - y)}px 빔`); }
      return [...new Set(out)];
    }, {F, S, w, h});
    got.forEach(x => bad.push(`${w}: ${x}`)); await p.close();
  }
  await b.close(); console.log(bad.join('\n') || '바뀌지 않을 것을 모두 지킴'); process.exit(bad.length ? 1 : 0);
})();
