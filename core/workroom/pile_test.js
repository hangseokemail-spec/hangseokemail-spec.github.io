/* 끝난 AI가 지도에 쌓이지 않는지(12/30 석스님 "지금 이만큼이 일하는거 맞아?"): 화면을 가린 채 일하는 세션을 40번 갈아 치우고, 지도에 선 수와 「하는 일」 수를 서버 자료와 견준다.
   새 판이 올라오면 열어 둔 화면이 스스로 바뀌는지, 하신 일 동그라미가 바로 빼는지도 본다.  NODE_PATH=$(npm root -g) node core/workroom/pile_test.js */
const PW = require('playwright'), fs = require('fs'), http = require('http'), path = require('path'), HUB = path.resolve(__dirname, '../..');
const T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp', svg: 'image/svg+xml' };
(async () => {
  let n = 0, bump = 0, posted = [], opens = 0; const st = JSON.parse(fs.readFileSync(path.join(HUB, 'core/workroom/state.json')));
  const hidden = new Set(), todo = ['전시 날짜 정하기', '전시 안내문에 들어갈 그림과 소개 글을 모두 확인하고 전시장에 보낼 마지막 문안 정하기'].map((t, i) => ({ id: i ? 'y' : 'x', t, at: new Date(Date.now() - 60000).toISOString() }));
  let release, mixed = false;
  const w = (sid, t) => ({ state: 'work', kind: 'code', task: '일 ' + sid, project: '집 컴퓨터에서 하는 일', since: t, last: t, live: true, sid, model: '' }), at = () => new Date().toISOString();
  const s = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); const js = o => { r.setHeader('content-type', 'application/json'); r.end(JSON.stringify(o)); }, t = at();
    if (p === '/api/radar/me') return js({ unlocked: true });
    if (p === '/api/workroom/todo') {
      let raw = ''; q.on('data', d => { raw += d; });
      q.on('end', () => {
        const v = JSON.parse(raw); posted.push(v);
        if (v.undo) hidden.delete(v.id); else hidden.add(v.id);
        const reply = () => js({ ok: true, stamp: 'first' });
        if (posted.length === 1) release = reply; else reply();
      });
      return;
    }
    if (/workroom\/state(\.json)?$/.test(p)) { n++; const m = Object.fromEntries(Object.keys(st.members).map(k => [k, { state: 'rest', kind: 'rest', task: '쉬는 중', since: t, last: t }])); m.ca = { ...w('m' + n, t), also: [w('a' + n, t), w('b' + n, t), w('c' + n, t)] };
      if (mixed) {
        m.gem = { ...m.gem, state: 'wait', why: '줄 서는 중', task: '그림 확인' };
        m.cb = { ...m.cb, state: 'wait', why: '답 기다림', task: '문안 확인' };
        m.grok = { ...m.grok, state: 'wait', why: '연결 실패', task: '전시장 찾기' };
      }
      const relay = ['ca', 'gem'].map(who => ({ id: who, title: who === 'gem' ? '기다리는 그림' : '작업 중인 그림',
        steps: [{ who: 'cb', do: '그리기', from: t, to: t }, { who, do: '확인', from: t }] }));
      return js({ ...st, at: t, built: t, updated: t, live: true, members: m, projects: [], relay, asks: [], next: [], usage: [{ who: 'ca', at: t, how: '공식', wk: { left: 13, reset: new Date(Date.now() + 9e7).toISOString() } }], todo: todo.filter(x => !hidden.has(x.id)) }); }
    if (p.startsWith('/api/')) return js({ ok: true, asks: [] });
    if (p.endsWith('/')) { p += 'index.html'; } const f = path.join(HUB, p); try { let b = fs.readFileSync(f); if (p === '/workroom/index.html') { opens++; if (bump) b = String(b).replace('</body>', '<script src="new.js?v=9"></script></body>'); } r.setHeader('content-type', T[p.split('.').pop()] || 'application/octet-stream'); r.end(b); } catch { r.statusCode = 404; r.end(); } });
  await new Promise(k => s.listen(0, '127.0.0.1', k)); const b = await PW.chromium.launch(), p = await (await b.newContext({ viewport: { width: 1366, height: 1024 }, serviceWorkers: 'block' })).newPage(), bad = [];
  p.on('pageerror', e => { if (!/met\.no/.test(e.message)) bad.push('오류 ' + e.message); });
  await p.addInitScript(() => { window.WRTEST = 1; const raf = window.requestAnimationFrame.bind(window); window.__hide = false; window.requestAnimationFrame = f => window.__hide ? (window.__held = f, 0) : raf(f); Object.defineProperty(document, 'hidden', { get: () => window.__hide }); });
  await p.goto(`http://127.0.0.1:${s.address().port}/workroom/`); await p.waitForSelector('.mc'); await p.waitForTimeout(1500);
  const see = () => p.evaluate(() => ({ el: document.querySelectorAll('.map .ch.clone').length, tags: [...document.querySelectorAll('.map .ch')].filter(e => !e.hidden && /^클로드 A\d?$/.test(e.querySelector('.tag').textContent) && getComputedStyle(e.querySelector('.tag')).display !== 'none').map(e => e.querySelector('.tag').textContent), go: document.querySelector('.mgoing h3 em').textContent, ca: [...document.querySelectorAll('.ch .tag')].filter(t => /\d%/.test(getComputedStyle(t, '::after').content)).length }));
  const eq = (name, got, want) => { console.log(got === want ? '  통과' : '  틀림', name, got, want); if (got !== want) bad.push(name); };
  let v = await see(); eq('처음 이름표', v.tags.sort().join(), '클로드 A1,클로드 A2,클로드 A3,클로드 A4'); eq('처음 하는 일', v.go, '4'); eq('이름표의 %', v.ca, 0);
  eq('지도의 일하는 수와 같음', +v.go, await p.locator('.map .ch.k-work:not(.dying)').count());
  eq('쉬는 동료에게 넘긴 일', await p.locator('.mwaiting h3 em').textContent(), '1');
  eq('작업 표시', await p.locator('#nums .w span').textContent(), '일하는 중');
  eq('막힘 표시', await p.locator('#nums .x span').textContent(), '막힘');
  eq('인계 대기는 막힘 아님', await p.locator('#nums .x b').textContent(), '0');
  mixed = true; await p.evaluate(() => WRpoll(true));
  eq('줄 서기와 답 대기는 빼고 연결 실패만', await p.locator('#nums .x').textContent(), '1막힘');
  eq('막힌 것 목록', await p.locator('.mbad .ml b').allTextContents().then(a => a.join()), '전시장 찾기');
  eq('인계 대기는 그대로', await p.locator('.mwaiting h3 em').textContent(), '1');
  mixed = false; await p.evaluate(() => WRpoll(true));
  eq('기다리는 일의 이름', await p.locator('.mwaiting [data-relay=gem] b').textContent(), '기다리는 그림');
  eq('하는 일에 기다리는 줄 없음', await p.locator('.mls [data-relay=gem]').count(), 0);
  eq('일하는 대장 한 칸', await p.locator('#fuel [data-leader]').count(), 1);
  eq('대장 이름 중복 없음', (await p.locator('#bar').innerText()).split('클로드 A').length - 1, 1);
  await p.evaluate(async () => { window.__hide = true; for (let i = 0; i < 40; i++) await WRpoll(false); }); v = await see(); eq('가려진 채 40번 뒤 분신', v.el, 3); eq('하는 일', v.go, '4');
  await p.evaluate(async () => { window.__hide = false; if (window.__held) requestAnimationFrame(window.__held); for (let i = 0; i < 12; i++) { await WRpoll(false); } }); v = await see(); console.log('  보이는 채 연달아 바뀔 때(걸어 나가는 중 포함)', v.el); eq('이름표는 일하는 넷만', v.tags.length, 4);
  await p.evaluate(() => { const t0 = Date.now; Date.now = () => t0() + 21000; return WRpoll(false); }); v = await see(); eq('20초 뒤 걸어 나가던 분신', v.el <= 6, true);
  await p.click('[data-todone=x]'); eq('누른 줄이 바로 빠짐', await p.locator('.mtr').count(), 1);
  eq('완료 알림', await p.locator('#todoUndo>div>span').textContent(), "'전시 날짜 정하기' 끝냈습니다");
  for (let i = 0; i < 40 && !release; i++) await p.waitForTimeout(25);
  eq('서버에 알림', posted[0]?.id, 'x');
  await p.evaluate(() => WRpoll(false));   // 완료 응답 전에 서버 목록에서 빠진 경우
  await p.click('#todoUndo button'); eq('답 오기 전에 원래 자리로', await p.locator('.mtr.big [data-todone=x]').count(), 1);
  eq('저장 순서', posted.length, 1); release();
  for (let i = 0; i < 40 && posted.length < 2; i++) await p.waitForTimeout(25);
  eq('같은 기록을 되돌림', [posted[1]?.id, posted[1]?.undo, posted[1]?.stamp].join(), 'x,true,first');
  await p.evaluate(() => WRpoll(false)); eq('다시 읽어도 돌아옴', await p.locator('.mtr').count(), 2);
  await p.click('[data-todone=y]'); const finishedAt = Date.now();
  await p.setViewportSize({ width: 360, height: 740 });
  eq('360에서 일 이름만 줄이고 완료 글과 단추는 화면 안', await p.locator('#todoUndo>div').evaluate(bar => {
    const name = bar.querySelector('.undo-name'), end = bar.querySelector('.undo-end'), button = bar.querySelector('button');
    const inside = el => {
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight && el.scrollWidth <= el.clientWidth;
    };
    return innerWidth === 360 && name.scrollWidth > name.clientWidth && getComputedStyle(name).textOverflow === 'ellipsis'
      && end.textContent === "' 끝냈습니다" && button.textContent === '되돌리기' && inside(end) && inside(button);
  }), true);
  await p.setViewportSize({ width: 1366, height: 1024 });
  await p.waitForTimeout(Math.max(0, finishedAt + 5200 - Date.now()));
  eq('6초 전에는 되돌리기 보임', await p.locator('#todoUndo button').isVisible(), true);
  await p.waitForTimeout(1000); eq('6초 뒤 되돌리기 사라짐', await p.locator('#todoUndo button').count(), 0);
  await p.evaluate(() => WRpoll(false)); eq('완료한 줄은 빠진 채 유지', await p.locator('.mtr').count(), 1);
  await p.evaluate(() => WRnew()); await p.waitForTimeout(300); eq('같은 판이면 그대로', opens, 2); bump = 1; await p.evaluate(() => { WRnew(); }); await p.waitForTimeout(2500); const o1 = opens; eq('새 판이면 스스로 다시 엶', o1 >= 4 && await p.evaluate(() => !!document.querySelector('script[src^="new.js"]')), true); await p.evaluate(() => WRnew()); await p.waitForTimeout(1500); eq('되풀이해 열지 않음', opens, o1 + 1);
  await b.close(); s.close(); console.log(bad.length ? '틀림 ' + bad.join(' / ') : '모두 통과'); process.exit(bad.length ? 1 : 0);
})();
