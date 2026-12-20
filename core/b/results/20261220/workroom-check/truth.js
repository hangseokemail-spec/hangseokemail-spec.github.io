/* 작업실 '당연한 것' 검사 — 실제 서버 상태(beat-check, 잠금 없는 요약)로 화면을 띄워
   쓰기(저장소 맨 위): python3 -m http.server 8765 & curl -s https://seoks.app/api/workroom/beat-check > /tmp/bc.json && node core/b/results/20261220/workroom-check/truth.js /tmp/bc.json 40000
   ① 일하는 계정·동시 세션이 빠짐없이 캐릭터로 ② 그 방에 ③ 하는 일에 어울리는 동작 ④ 이름표 목표 표식 = 윗줄 목표 ⑤ 끝난 목표 없음 ⑥ 도형 겹침 없음 */
const { chromium } = require('playwright'), fs = require('fs');
const RK = { '개발실': 'dev', '리서치실': 'research', '승인실': 'art', '그림방': 'media', '회의실': 'meet', '창작실': 'media', '음악·영상실': 'media', '우편함': 'post', '대기실': 'waitroom', '휴게실': 'lounge', '수면실': 'lead', '거실': 'lounge' };
const KIND = { dev: 'code', research: 'research', art: 'art', meet: 'meet', media: 'media', post: 'post' };
const OK = { dev: ['type', 'think', 'check', 'read', 'talk', 'teach', 'grade'], research: ['read', 'check', 'think', 'type'], art: ['draw', 'think', 'check'], meet: ['talk', 'check', 'teach'],
  media: ['sing', 'film', 'type', 'talk', 'piano', 'edit'], post: ['check', 'papers', 'sort'], waitroom: ['think'], lounge: ['idle', 'joy'], lead: ['sleep'] };
(async () => {
  const bc = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')).rooms, now = new Date().toISOString(), mem = {}, expect = [];
  for (const [who, r] of Object.entries(bc)) {
    const room = RK[r.room] || 'lounge', st = r.state === 'work' || r.state === 'meet' ? r.state : r.state;
    mem[who] = { state: st, kind: KIND[room] || 'rest', task: (r.project || '일') + ' 진행', project: r.project || '', since: now, last: now, sid: who + 'main' };
    const liveA = (r.also || []).map((a, i) => ({ ...a, sid: who + 's' + i })).filter(a => !['rest', 'sleep', 'off', 'done'].includes(a.state)).sort((x, y) => x.sid.localeCompare(y.sid));   // 화면과 같은 순서(시작 시각 같으면 세션 id 순)
    if (['work', 'meet', 'wait', 'sleep'].includes(st)) expect.push({ who, room, main: true });
    if (r.also) { mem[who].also = r.also.map((a, i) => ({ sid: who + 's' + i, state: a.state, kind: KIND[RK[a.room]] || 'code', task: (a.project || '일') + ' ' + i, project: a.project || '', since: now, last: now }));
      liveA.slice(0, 6).forEach(a => expect.push({ who, room: RK[a.room] || 'dev', clone: true })); }
  }
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.route(/open-meteo|api\.met\.no/, r => r.abort());
  let M = mem;
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify({ v: 1, source: 'test', updated: new Date().toISOString(), projects: [], events: [], join: [], members: M }) }));
  await p.goto('http://localhost:8765/workroom/?wx=clear'); await p.waitForFunction(() => window.WRT);
  await p.waitForTimeout(+process.argv[3] || 45000);   // 다 걸어가 앉을 때까지
  const R = await p.evaluate(({ expect, OK }) => {
    const C = window.WRT.chars, B = window.WRT.board, out = { miss: [], room: [], pose: [], noMark: [], markNotInBar: [], barNoOwner: [], dupMark: [], fin: 0, walking: 0, n: 0 };
    const vis = Object.entries(C).filter(([, c]) => !c.el.hidden && !c.dying);
    for (const e of expect) {
      const pool = vis.filter(([id, c]) => (e.clone ? c.m.base === e.who : id === e.who) && !c._used);
      const hit = pool.find(([, c]) => c.dest?.room === e.room) || pool[0];
      if (!hit) { out.miss.push(e.who + (e.clone ? '(동시)' : '') + '→' + e.room); continue; }
      const [id, c] = hit; c._used = 1; out.n++;
      if (c.dest?.room !== e.room) out.room.push(`${id} 있어야 ${e.room} / 실제 ${c.dest?.room}`);
      if (c.path.length) { out.walking++; continue; }
      const pose = c.pose; if (!(OK[e.room] || []).includes(pose)) out.pose.push(`${c.el.querySelector('.tag').textContent} ${e.room}: ${pose}`);
    }
    const bar = [...document.querySelectorAll('#tabs .goal')]; out.fin = bar.filter(g => g.classList.contains('fin')).length;
    const barM = bar.map(g => g.dataset.m), barSet = new Set(barM); if (barSet.size !== barM.length) out.dupMark.push(barM.join(' '));
    const owners = {};
    for (const [id, c] of vis) { const st = c.st.state; if (!['work', 'meet', 'wait'].includes(st)) continue; const m = c.el.querySelector('.tag').dataset.gm;
      if (!m) { out.noMark.push(id); continue; } if (!barSet.has(m)) out.markNotInBar.push(id + ' ' + m); owners[m] = 1; }
    for (const m of barM) if (!owners[m]) out.barNoOwner.push(m);
    out.tags = vis.map(([id, c]) => c.el.querySelector('.tag').style.display === 'none' ? null : c.el.querySelector('.tag').textContent).filter(Boolean);
    // ⑧ 12/20 석스님 "같은 회사 상품이 어딘가에서 일하고 있다면 그 회사 상품은 대기실에서 사라지게": 쉬는 자리에 보이는 캐릭터의 계정 묶음에 일하는 캐릭터가 있으면 안 됨
    const pool = c => c.m.pool || c.m.base || c.m.id, busyP = new Set(vis.filter(([, c]) => ['work', 'meet', 'wait', 'deliver'].includes(c.st.state)).map(([, c]) => pool(c)));
    out.idleBusy = vis.filter(([, c]) => ['rest', 'done'].includes(c.st.state) && busyP.has(pool(c))).map(([id]) => id);
    // ⑨ 번호는 일하는 것만 1번부터 빈틈없이(같은 이름 묶음마다 1..n)
    const grp = {}; for (const [, c] of vis) { if (!['work', 'meet', 'wait', 'deliver'].includes(c.st.state)) continue; const t = c.el.querySelector('.tag'); if (t.style.display === 'none') continue; const m = t.textContent.match(/^(.*?)\s?(\d+)$/); const k = m ? m[1] : t.textContent; (grp[k] = grp[k] || []).push(m ? +m[2] : 0); }
    out.numGap = Object.entries(grp).filter(([, a]) => { a.sort((x, y) => x - y); return a.length > 1 ? a.some((x, i) => x !== i + 1) : a[0] > 1; }).map(([k, a]) => k + ':' + a.join(','));
    const tg = out.tags; out.dupTag = tg.filter((t, i) => tg.indexOf(t) !== i);
    out.bar = bar.map(g => g.dataset.m + ' ' + g.textContent);
    return out;
  }, { expect, OK });
  // ⑦ 일이 끝나면: 모두 '방금 끝냄'으로 바꾼 뒤 30초 — 윗줄 목표가 비고(끝난 목표 안 남음), 표식 단 친구 없음, 한도 계정은 수면실에서 잠
  M = JSON.parse(JSON.stringify(mem)); for (const k in M) { M[k] = { state: 'rest', kind: 'rest', task: '방금 끝냄 — ' + (M[k].task || ''), since: new Date().toISOString(), last: new Date().toISOString() }; }
  M.ca = { state: 'sleep', kind: 'rest', task: '사용량 한도로 자는 중', since: new Date().toISOString(), last: new Date().toISOString() };
  await p.waitForTimeout(30000);
  R.after = await p.evaluate(() => { const C = window.WRT.chars, ca = C.ca; return { bar: [...document.querySelectorAll('#tabs .goal')].map(g => g.textContent), marked: Object.values(C).filter(c => !c.el.hidden && c.el.querySelector('.tag').dataset.gm).length,
    caRoom: ca.dest?.room, caPose: ca.pose, clones: Object.values(C).filter(c => c.m.clone && !c.el.hidden).length }; });
  R.err = errs.length; R.expect = expect.length;
  console.log(JSON.stringify(R, null, 1));
  await p.screenshot({ path: process.argv[4] || '/tmp/tt/truth.jpg', type: 'jpeg', quality: 80 }); await b.close();
})();
