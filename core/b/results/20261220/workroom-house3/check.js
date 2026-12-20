/* 라이브 화면(/workroom/) 검수 — 실제 페이지에서 사람들 상태를 계속 바꿔 가며 걷게 하고 틀린 곳을 셈
   쓰기(저장소 맨 위): python3 -m http.server 8765 & node core/b/results/20261220/workroom-house3/check.js [초] */
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const SEC = +(process.argv[2] || 100), BASE = process.env.BASE || 'http://localhost:8765';
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), errs = []; p.on('pageerror', e => errs.push(String(e.stack || e)));
  const K = ['code', 'research', 'art', 'lead', 'post', 'media'], ids = ['ca', 'bd', 'cb', 'astra', 'gem', 'muse', 'pickle', 'grok', 'dot', 'vooy'];
  let n = 0; const rnd = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })(), M = {};
  const TX = { code: '화면 고치기', research: '자료 찾기', art: '표지 그리기', lead: '고르기', post: '편지 전달', media: ['노래 녹음', '피아노 곡', '영상 편집', '카메라 촬영'] };
  const STATE = () => { n++; const t = new Date().toISOString();   // 조회(8초)마다 셋 안팎의 일이 바뀜, 동시 일(분신)·답 기다림·연결 끊김(현관으로 나감)도 섞음
    ids.forEach((id, i) => { if (n > 1 && rnd() > .38) { M[id] && (M[id].last = t); return; }
      const r = rnd(), k = K[Math.floor(rnd() * K.length)], tx = Array.isArray(TX[k]) ? TX[k][Math.floor(rnd() * 4)] : TX[k];
      M[id] = r < .5 ? { state: 'work', kind: k, task: tx + ' ' + n, asker: rnd() < .3 ? '클로드 A' : '' } : r < .65 ? { state: 'meet', kind: 'meet', task: '협의체 ' + n } : r < .75 ? { state: 'wait', kind: 'code', task: '답 ' + n } : r < .83 ? { state: 'off' } : { state: 'rest', kind: 'rest', task: '쉼' };
      Object.assign(M[id], { since: t, last: t, project: '시험' + i });
      if (M[id].state === 'work' && rnd() < .35) M[id].also = Array.from({ length: 1 + Math.floor(rnd() * 3) }, (_, j) => ({ sid: id + n + j, state: 'work', kind: K[Math.floor(rnd() * 5)], task: '동시 일 ' + j, since: t, last: t })); });
    return { v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: JSON.parse(JSON.stringify(M)) }; };
  await p.route(/\/state\.json|api\/workroom\/state/, r => r.fulfill({ contentType: 'application/json', body: JSON.stringify(STATE()) }));
  await p.route(/open-meteo/, r => r.abort()); await p.route(/^https:\/\/cdn\.jsdelivr/, r => r.abort());
  await p.goto(BASE + '/workroom/?T=2026-12-20T21:00&wx=clear'); await p.waitForFunction(() => window.WRT && Object.keys(WRT.chars).length > 8);
  await p.evaluate(() => {
    const R = window.RES = { ticks: 0, float: 0, wall: 0, shut: 0, jump: 0, two: 0, north: 0, courOut: 0, empty: 0, lampBad: 0, doors: {}, seats: {}, people: 0, stuck: [], ex: [], vanish: 0, pJump: 0, pOther: 0, pMax: 0, pDesk: 0, pFiled: 0, pTaken: 0, hline: 0, call: 0, ring: 0, callBad: 0, pHand: 0, pSize: 0, sitBad: 0, sitN: 0 };
    const { HE } = WRT, pp = new Map(), prev = new Map(), still = new Map(), sh = new Map(), lampT = {}; const seatsF = HE.m.seats.map(s => [...s.foot, ...s.approach, s.id]);
    const note = (k, c, x) => { R[k]++; if (R.ex.length < 14) R.ex.push([k, c.m.name + (c.m.clone ? '(분신)' : ''), x]); };
    const tick = () => { R.ticks++;
      const L = Object.values(WRT.chars); if (WRT.courier) L.push(WRT.courier); R.people = Math.max(R.people, L.filter(c => !c.el.hidden).length);
      const cross = {};
      for (const c of L) { const q = prev.get(c); if (c.el.hidden) { if (q && !q.bye && !c.el.classList.contains('bye') && !(q.f[0] > 1100 || q.f[1] < 40) && !c.m.clone) note('vanish', c, q.f.map(Math.round)); prev.delete(c); continue; }
        const f = WRT.toF(c.x, c.y), k = HE.key(...f), role = c === WRT.courier ? 'courier' : 'person';
        const nearSeat = seatsF.find(s => { const dx = s[2] - s[0], dy = s[3] - s[1], L2 = dx * dx + dy * dy || 1, t = Math.max(0, Math.min(1, ((f[0] - s[0]) * dx + (f[1] - s[1]) * dy) / L2)); return Math.hypot(f[0] - s[0] - t * dx, f[1] - s[1] - t * dy) < 3.5; });
        const D = HE.DK.find(d => HE.inR(HE.m.doors[d].rect, ...f));
        const okCell = HE.MASK[role][k] || [1, -1, HE.GW, -HE.GW].some(o => HE.MASK[role][k + o]);
        if (!okCell && !nearSeat && !D) note('float', c, f.map(Math.round));
        if (D) { R.doors[D] = 1; (cross[D] = cross[D] || []).push(c); if (HE.doors[D].open < .999) note('shut', c, D + ' ' + HE.doors[D].open.toFixed(2)); }
        if (nearSeat && !c.path.length) R.seats[nearSeat[4]] = 1;
        if (role === 'person' && HE.zoneAt(...f) === 'northPath') note('north', c, f.map(Math.round));
        if (role === 'courier' && !['northPath', 'post'].includes(HE.zoneAt(...f))) note('courOut', c, f.map(Math.round));
        if (q) { const d = Math.hypot(f[0] - q.f[0], f[1] - q.f[1]); if (d > 24) note('jump', c, [q.f.map(Math.round), f.map(Math.round)]);
          else if (d > .1 && !nearSeat) { const N = Math.ceil(d / 2); for (let i = 1; i < N; i++) { const x = q.f[0] + (f[0] - q.f[0]) * i / N, y = q.f[1] + (f[1] - q.f[1]) * i / N; if (!HE.raw[HE.key(x, y)]) { note('wall', c, [x, y].map(Math.round)); break; } } }
          const s = c.path.length && d < .05 ? (still.get(c) || 0) + 1 : 0; still.set(c, s); if (s === 900) R.stuck.push([c.m.name, f.map(Math.round), c.path[0].door || '']); }
        prev.set(c, { f, bye: c.el.classList.contains('bye') }); }
      for (const q of WRT.PAPERS) { const o = pp.get(q); R.pMax = Math.max(R.pMax, WRT.PAPERS.length);   // 종이: 순간 이동(한 프레임 24px 넘게) · 주인 아닌 손/멀리서 집기
        if (o && o.st !== 'queue' && q.st !== 'queue' && Math.hypot(q.x - o.x, q.y - o.y) > 24) { R.pJump++; if (R.ex.length < 14) R.ex.push(['pJump', q.owner.m.name, [o.x, o.y, q.x, q.y].map(Math.round)]); }
        if (o && o.st === 'desk' && q.st === 'hand') { R.pTaken++; const h = q.owner; if (h.el.hidden || Math.hypot(h.x - q.x, h.y - q.y) > 110) { R.pOther++; if (R.ex.length < 14) R.ex.push(['pOther', h.m.name, Math.round(Math.hypot(h.x - q.x, h.y - q.y))]); } }
        if (q.st === 'hand' && Math.hypot(q.owner.x - q.x, q.owner.y - 22 - q.y) > 60 && o && o.st === 'hand' && Math.hypot(q.owner.x - o.x, q.owner.y - 22 - o.y) <= 60) R.pOther++;   // 손에 든 종이가 주인에게서 떨어짐
        pp.set(q, { x: q.x, y: q.y, st: q.st }); }
      R.pDesk = Math.max(R.pDesk, WRT.PAPERS.filter(q => q.st === 'desk').length); R.pFiled = Object.values(WRT.FILED).reduce((a, b) => a + b, 0);
      for (const d in cross) if (cross[d].length > 1) note('two', cross[d][0], d);
      for (const r of Object.keys(HE.m.rooms)) { const on = WRT.occ[r] > 0, v = WRT.LAMP[r] || 0, want = r === 'lounge' ? (on ? .45 : .18) : on ? .55 : 0; lampT[r] = Math.abs(v - want) < .01 ? 0 : (lampT[r] || 0) + 1; if (lampT[r] === 60) R.lampBad++; }
      for (const k of HE.DK) { const o = HE.doors[k], busy = (WRT.occ[o.d.owner] || 0) || ((k === 'post' || k === 'D3') && WRT.occ.post) || o.queue.length || o.holder || cross[k]; const t = busy || o.open === 0 ? 0 : (sh.get(k) || 0) + 1; sh.set(k, t); if (t === 90) R.empty++; }
      for (const q of WRT.PAPERS) { if (q.st !== 'hand' && q.st !== 'bag') continue; const o = q.st === 'bag' ? WRT.courier : q.owner; if (!o || o.el.hidden) continue;   // 12/20 편지-손 거리 4px · 크기 비율(캐릭터 44px의 1/7~1/4)
        const hx = o.x + (o.dir < 0 ? -9 : 9), hy = o.y - 14 + (o.hov || 0), d = Math.hypot(q.x - hx, q.y - hy); q.hd = d > 4 ? (q.hd || 0) + 1 : 0; if (q.hd === 20) { R.pHand++; if (R.ex.length < 14) R.ex.push(['pHand', o.m.name, Math.round(d)]); } }
      for (const q of WRT.PAPERS) { const w = q.el.offsetWidth; if (w && !q.fold && (w < 44 / 7 || w > 44 / 4)) { if (!q.sz) { q.sz = 1; R.pSize++; } } }
      for (const c of Object.values(WRT.chars)) { if (c.el.hidden || !c.sid || !(c.sitT <= 0) || !c.el.classList.contains('seat')) continue;   // 12/20 떠 있음 3 '그림 기준 접지' — 앉은 그림 맨 아래 Y와 자리 앉는 면 Y(house.json sitY) 3px
        const s = HE.m.seats.find(q => q.id === c.sid); if (!s || typeof s.sitY !== 'number') continue; R.sitN = (R.sitN || 0) + 1;
        const ty = +(/translate\([^,]+,\s*([-\d.]+)px/.exec(c.el.style.transform) || [])[1], d = ty + 44 - s.sitY; if (Math.abs(d) > 3 && !(R.sitSeen = R.sitSeen || {})[c.sid]) { R.sitSeen[c.sid] = 1; R.sitBad = (R.sitBad || 0) + 1; if (R.ex.length < 14) R.ex.push(['sitBad', c.m.name, c.sid, Math.round(d)]); } }
      R.hline = Math.max(R.hline, document.querySelectorAll('.hline').length);   // 12/20 빛 점선 0이어야
      for (const e of document.querySelectorAll('.ph')) { if (e.dataset.seen) continue; e.dataset.seen = 1; const k = e.classList.contains('call') ? 'call' : 'ring'; R[k]++; if (k === 'call' && !e.parentElement.matches('.ch') ) R.callBad++; }
      for (const c of Object.values(WRT.chars)) if (c.el.querySelector('.ph.call') && !c.m.leader) R.callBad++;   // 전화는 대장만
      requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
  });
  await p.waitForTimeout(SEC * 1000);
  const R = await p.evaluate(() => ({ ...RES, seats: Object.keys(RES.seats).length, doors: Object.keys(RES.doors).join(' '), holders: WRT.HE.DK.filter(k => WRT.HE.doors[k].holder && !WRT.HE.doors[k].holder.path.length).length }));
  R.err = errs.length; R.errs = errs.slice(0, 3); R.sec = SEC; console.log(JSON.stringify(R, null, 1));
  fs.writeFileSync(path.join(__dirname, 'check-out.json'), JSON.stringify(R, null, 1)); await b.close();
})();
