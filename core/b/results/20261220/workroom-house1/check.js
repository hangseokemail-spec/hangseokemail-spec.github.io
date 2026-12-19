// 작업실 house-1 화면 검수 — node check.js <주소 뿌리> <그림 폴더>
// ① 시뮬 점검(빨리 감기): 떠 있음·벽 통과·문 닫힌 채 통과·순간 이동·일반인 북쪽 길·배달원 길 밖·빈 방 문 열림
// ② 시간대 5장 + 방 9장 + 좌표 겹침 1장, 글자 겹침·빛 번짐·명부 빠짐
const { chromium } = require('playwright');
const [ROOT, OUT] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(), res = { errors: [] };
  const page = async (q, vw) => { const p = await b.newPage({ viewport: vw || { width: 1180, height: 820 } }); p.on('pageerror', e => res.errors.push(e.message)); await p.goto(ROOT + '/house1/?' + q); await p.waitForFunction(() => window.H1 && H1.ready); return p; };
  // ① 시뮬
  const p = await page('t=12:30&d=2026-12-20&fill=10&speed=8');
  await p.evaluate(() => {
    const E = H1.E, m = E.m, V = H1.v = { frames: 0, floating: 0, wall: 0, doorShut: 0, teleport: 0, northPerson: 0, courierOut: 0, staleOpen: 0, crossings: 0, seatsReached: new Set(), doorsUsed: new Set(), ex: [] };
    const prev = new Map(), openIdle = {};
    const onSeg = (a) => { const s = a.st === 'sitdown' ? a.seat : a.cur || (a.st === 'seated' ? a.seat : null); if (!s) return false; const [ax, ay] = s.approach, [fx, fy] = s.foot; const t = ((a.x - ax) * (fx - ax) + (a.y - ay) * (fy - ay)) / (((fx - ax) ** 2 + (fy - ay) ** 2) || 1); const qx = ax + (fx - ax) * t, qy = ay + (fy - ay) * t; return t >= -0.01 && t <= 1.01 && Math.hypot(a.x - qx, a.y - qy) < 0.5; };
    H1.onStep = (dt) => {
      V.frames++;
      for (const a of H1.agents) {
        if (a.hidden) { prev.delete(a); continue; }
        const k = E.key(a.x, a.y), mask = E.MASK[a.role];
        const ok = mask[k] || onSeg(a);
        if (!ok) { V.floating++; if (V.ex.length < 8) V.ex.push([a.id, a.st, Math.round(a.x), Math.round(a.y)]); }
        const pv = prev.get(a), seg = onSeg(a) || a.st === 'standup' || a.st === 'sitdown'; if (pv && Math.hypot(a.x - pv[0], a.y - pv[1]) > 12) V.teleport++;
        if (pv && !E.lineOK(E.raw, pv, [a.x, a.y]) && !(a.st === 'standup' || a.st === 'sitdown') && !pv[2]) { V.wall++; if ((V.exw = V.exw || []).length < 6) V.exw.push([a.id, a.st, pv.map(Math.round), [Math.round(a.x), Math.round(a.y)]]); }
        prev.set(a, [a.x, a.y, seg]);
        for (const kk of E.DK) if (E.inR(m.doors[kk].rect, a.x, a.y)) { V.doorsUsed.add(kk); if (E.doors[kk].open < 1) { V.doorShut++; if ((V.exd = V.exd || []).length < 6) V.exd.push([a.id, a.st, kk, E.doors[kk].open.toFixed(2), Math.round(a.x), Math.round(a.y), a.crossing || '', JSON.stringify(a.path.slice(0, 2))]); } }
        if (a.role === 'person' && E.inR(m.floor.find(f => f[0] === 'northPath').slice(1), a.x, a.y)) V.northPerson++;
        if (a.role === 'courier' && !E.MASK.courier[k]) V.courierOut++;
        if (a.st === 'seated' && a.cur) V.seatsReached.add(a.cur.id);
      }
      const occ = {}; for (const a of H1.agents) if (!a.hidden) { const z = E.zoneAt(a.x, a.y); occ[z] = (occ[z] || 0) + 1; }
      for (const kk of E.DK) { const D = E.doors[kk], busy = (occ[D.d.owner] || 0) || D.queue.length || D.holder || ((kk === 'D3' || kk === 'post') && occ.post);
        openIdle[kk] = !busy && D.open > 0 ? (openIdle[kk] || 0) + dt : 0; if (openIdle[kk] > 0.25 + 0.28 + 0.05) { V.staleOpen++; openIdle[kk] = -99; if ((V.exo = V.exo || []).length < 6) V.exo.push([kk, D.open.toFixed(2), H1.agents.filter(a => !a.hidden && E.inR(D.d.rect, a.x, a.y)).map(a => a.id + ':' + a.st).join(',')]); } }
    };
  });
  await p.waitForTimeout(+process.env.SIMMS || 75000);
  res.sim = await p.evaluate(() => { const V = H1.v; return { ...V, seatsReached: V.seatsReached.size, doorsUsed: [...V.doorsUsed].sort(), simSeconds: V.frames * 0.05, agents: H1.agents.length, roster: H1.roster, drawn: H1.agents.map(a => a.id) }; });
  await p.close();
  res.missing = res.sim.roster.filter(id => !res.sim.drawn.includes(id));
  // ② 그림
  const shots = []; if (process.env.NOSHOT) { console.log(JSON.stringify({ ...res.sim, roster: 0, drawn: 0 })); await b.close(); return; }
  for (const t of ['07:20', '12:30', '15:00', '17:05', '21:00']) shots.push(['time-' + t.replace(':', ''), `t=${t}&d=2026-12-20&shot&courier`]);
  for (const r of ['lead', 'meet', 'post', 'research', 'dev', 'art', 'lounge', 'waitroom', 'media']) shots.push(['room-' + r, `t=12:30&d=2026-12-20&shot&fill=14&room=${r}`]);
  shots.push(['overlay-grid', 't=12:30&d=2026-12-20&shot&grid'], ['night-full', 't=21:00&d=2026-12-20&shot&fill=8']);
  res.shots = {};
  for (const [n, q] of shots) {
    const p = await page(q); await p.waitForTimeout(1500);
    res.shots[n] = await p.evaluate(() => {
      const E = H1.E, m = E.m, L = [...document.querySelectorAll('.rl')].map(e => e.getBoundingClientRect());
      let lab = 0; for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const a = L[i], c = L[j]; if (a.left < c.right && c.left < a.right && a.top < c.bottom && c.top < a.bottom) lab++; }
      const PL = E.pools(Date.parse(document.querySelector('#clk') ? '2026-12-20T' + document.querySelector('#clk').textContent + ':00+09:00' : Date.now()), 'clear', E.doors.bal.open);
      const spill = PL.cells.filter(([x, y, , r]) => !E.inR(m.rooms[r].rect, x, y)).length;
      const lamps = E.lampTarget(Date.parse('2026-12-20T' + document.querySelector('#clk').textContent + ':00+09:00'), (() => { const o = {}; for (const a of H1.agents) if (!a.hidden) { const z = E.zoneAt(a.x, a.y); o[z] = (o[z] || 0) + 1; } return o; })());
      const floating = H1.agents.filter(a => !a.hidden && !E.MASK[a.role][E.key(a.x, a.y)] && !(a.st === 'seated' && a.cur && a.cur.foot[0] === a.x && a.cur.foot[1] === a.y)).length;
      return { labelOverlap: lab, lightSpill: spill, poolCells: PL.cells.length, poolKind: PL.kind, poolRooms: [...new Set(PL.cells.map(c => c[3]))], lamps, floating, info: document.querySelector('#info').textContent };
    });
    await p.screenshot({ path: `${OUT}/${n}.png` }); await p.close();
  }
  console.log(JSON.stringify(res, null, 1)); await b.close();
})();
