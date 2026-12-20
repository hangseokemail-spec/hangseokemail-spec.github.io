/* 번호 당김 시험(12/20 석스님 "1번이 빠지면 2,3,4,5가 1,2,3,4로") — 네온 본체+동시 4건 → 본체가 쉼으로 바뀐 뒤 20초 동안 0.5초마다
   ① 보이는 이름표 겹침 ② 번호 빈틈 ③ 본체가 휴게실에 남는지 ④ 카드 줄 이름 = 이름표 를 잰다. 쓰기: python3 -m http.server 8765 & node renum.js */
const { chromium } = require('playwright');
(async () => {
  const now = () => new Date().toISOString(), also = n => [...Array(n)].map((_, i) => ({ sid: 'g' + i, state: 'work', kind: ['code', 'research', 'art', 'code'][i], task: '네온 일 ' + (i + 2), project: '시험', since: now(), last: now() }));
  let M = { gem: { state: 'work', kind: 'code', task: '네온 일 1', project: '시험', since: now(), last: now(), also: also(4) }, cb: { state: 'work', kind: 'code', task: 'B 일', project: '시험', since: now(), last: now() }, bd: { state: 'rest', kind: 'rest', task: '쉼', since: now(), last: now() } };
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/open-meteo|api\.met\.no/, r => r.abort());
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ v: 1, source: 'test', updated: now(), projects: [], events: [], join: [], members: M }) }));
  await p.goto('http://localhost:8765/workroom/?wx=clear'); await p.waitForFunction(() => window.WRT); await p.waitForTimeout(25000);
  const snap = () => p.evaluate(() => { const C = window.WRT.chars, vis = Object.entries(C).filter(([, c]) => !c.el.hidden);
    const tags = vis.map(([, c]) => c.el.querySelector('.tag')).filter(t => t.style.display !== 'none').map(t => t.textContent);
    const neon = tags.filter(t => t.startsWith('네온')).map(t => +(t.match(/\d+$/) || [0])[0]).sort((a, b) => a - b);
    const cards = [...document.querySelectorAll('#colL .ro b')].map(e => e.textContent);
    return { tags, neon, dup: tags.filter((t, i) => tags.indexOf(t) !== i), gemRoom: C.gem.el.hidden ? 'hidden' : C.gem.dest?.room, bd: C.bd.el.hidden ? 'hidden' : C.bd.dest?.room, cardBad: cards.filter(n => n.startsWith('네온') && !tags.includes(n)) }; });
  const before = await snap();
  M = JSON.parse(JSON.stringify(M)); M.gem.state = 'rest'; M.gem.kind = 'rest'; M.gem.task = '방금 끝냄 — 네온 일 1';
  await p.evaluate(() => window.WRT.poll ? window.WRT.poll() : 0).catch(() => 0);
  let dup = 0, gap = 0, cardBad = 0, last;
  for (let i = 0; i < 70; i++) { await p.waitForTimeout(500); last = await snap(); if (last.dup.length) dup++; if (last.neon.some((x, j) => x !== j + 1)) gap++; if (last.cardBad.length) cardBad++; }
  console.log(JSON.stringify({ before: { neon: before.neon, bd: before.bd }, after: { neon: last.neon, gem: last.gemRoom, bd: last.bd }, dup, gap, cardBad, err: errs.length }));
  await b.close();
})();
