/* AI 연합 작업실 — 건물 단면, 캐릭터 움직임, 프로젝트 탭, 실제 상태 읽기, 새 계정 연결.
   상태 원본: core/workroom/build_state.py가 만든 state.json(공개 허브 기록만, 순서 코드). 없거나 '시연'이면 시연 엔진. */
(() => {
'use strict';
const $ = s => document.querySelector(s);
const HUBRAW = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io';
const STATE_URLS = [HUBRAW + '/workroom-state/core/workroom/state.json', HUBRAW + '/main/core/workroom/state.json', '/core/workroom/state.json'];
const POLL = 30000;
const LOCAL = /^(localhost|127\.|0\.0\.0\.0|$)|\.test$/.test(location.hostname) || location.protocol === 'file:';

/* ---------- 건물 치수(논리 좌표 1200×1008) ---------- */
const W = 1200, H = 1008, ROOF = 36, SLAB = 12, FH = 228, SZ = 108, ELX = 1160;
const ftop = f => ROOF + SLAB + f * (FH + SLAB);
const feet = f => ftop(f) + FH - 10;
const FLOORS = ['3층', '2층', '1층', '숙소'];
const ROOMS = [
  { id: 'lead', name: '대장실', f: 0, x: 0, w: 300, seats: [.28, .5] },
  { id: 'meet', name: '회의실', f: 0, x: 300, w: 560, seats: [.13, .24, .35, .46, .57, .68, .79, .9, .19, .73] },
  { id: 'research', name: '조사실', f: 0, x: 860, w: 260, seats: [.32, .6, .82] },
  { id: 'dev', name: '개발실', f: 1, x: 0, w: 300, seats: [.2, .5, .78] },
  { id: 'write', name: '편집실', f: 1, x: 300, w: 280, seats: [.3, .6, .82] },
  { id: 'art', name: '그림방', f: 1, x: 580, w: 280, seats: [.3, .62, .82] },
  { id: 'archive', name: '자료실', f: 1, x: 860, w: 260, seats: [.35, .65, .85] },
  { id: 'lobby', name: '로비', f: 2, x: 0, w: 380, seats: [.4, .6] },
  { id: 'lounge', name: '휴게실', f: 2, x: 380, w: 440, seats: [.14, .3, .46, .62, .78, .9] },
  { id: 'desk', name: '창구', f: 2, x: 820, w: 300, seats: [.3, .55, .78] },
];
const RM = Object.fromEntries(ROOMS.map(r => [r.id, r]));
const KROOM = { code: 'dev', research: 'research', write: 'write', art: 'art', archive: 'archive', meet: 'meet', deliver: 'desk', lead: 'lead' };
const KWORD = { code: '코드 짜는 중', research: '조사 중', write: '글 쓰는 중', art: '그리는 중', archive: '자료 정리 중', meet: '회의 중', deliver: '배달 중', lead: '나누는 중' };
const SNAME = { sleep: '자는 중', work: '일하는 중', meet: '회의 중', rest: '쉬는 중', wait: '답 기다림', deliver: '배달 중', off: '연결 전' };
const PODS = 14, POD_W = 160, POD_H = 114;
const podPos = i => { const c = i % 7, up = i < 7; return { x: c * POD_W + POD_W / 2, y: up ? ftop(3) + POD_H - 8 : feet(3), up, c }; };

/* ---------- 상태 ---------- */
let roster = [], spares = [], chars = {}, sel = null, tab = 'all', data = null, demo = false, demoT = null, lastReal = null;
const seatUse = {};   // 'room:i' → member id
const car = { y: feet(3), q: [], busy: false, cur: null };

/* ---------- 그리기: 건물 ---------- */
const bld = $('#bld');
function el(tag, cls, css, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (css) Object.assign(e.style, css); if (html != null) e.innerHTML = html; return e; }
function buildHouse() {
  bld.append(el('div', 'roof', { top: '0px' }, '<span>AI 연합 작업실</span>'));
  for (let f = 0; f <= 4; f++) bld.append(el('div', 'slab', { top: (ROOF + f * (FH + SLAB)) + 'px' }));
  for (const r of ROOMS) {
    const d = el('div', 'room', { left: r.x + 'px', top: ftop(r.f) + 'px', width: r.w + 'px', height: FH + 'px', backgroundImage: `url(img/room/${r.id}.webp)` });
    d.dataset.room = r.id; d.append(el('div', 'rl', null, r.name + '<em></em>'));
    r.el = d; bld.append(d);
  }
  const dorm = el('div', 'dorm', { left: '0px', top: ftop(3) + 'px', width: '1120px', height: FH + 'px' });
  bld.append(dorm);
  for (let i = 0; i < PODS; i++) {
    const p = podPos(i);
    const d = el('div', 'pod', { left: (p.c * POD_W) + 'px', top: (ftop(3) + (p.up ? 0 : POD_H)) + 'px' });
    d.append(el('div', 'np', null, ''), el('div', 'door open', null, '<span class="zz"></span>'));
    d.dataset.i = i; bld.append(d);
  }
  bld.append(el('div', 'shaft', { top: ftop(0) + 'px', height: (feet(3) - ftop(0) + 10) + 'px' }));
  for (let f = 0; f < 4; f++) bld.append(el('div', 'flr', { top: (ftop(f) + 6) + 'px' }, FLOORS[f]));
  car.el = el('div', 'car'); bld.append(car.el); placeCar();
}
const podEl = i => bld.querySelector(`.pod[data-i="${i}"]`);
function placeCar() { car.el.style.transform = `translateY(${car.y - 118}px)`; }

function fit() {
  const b = $('#stagebox').getBoundingClientRect();
  const s = Math.min(b.width / W, b.height / H);
  bld.style.transform = `translate(${(b.width - W * s) / 2}px,${(b.height - H * s) / 2}px) scale(${s})`;
}

/* ---------- 캐릭터 ---------- */
const FR = { walk: [0, 1, 2, 3], run: [4, 5], idle: [6], type: [8, 9], sleep: [10], wave: [11], jump: [4] };
const FPS = { walk: 8, run: 9, type: 3 };
function spriteUrl(m) { return `img/ch/${m.sprite}.webp`; }
function hueOf(m) { return m.hue ? `hue-rotate(${m.hue}deg)` : ''; }
function makeChar(m, idx) {
  const d = el('div', 'ch'), sp = el('div', 'sp'), tag = el('div', 'tag', null, m.name), bub = el('div', 'bub');
  sp.style.backgroundImage = `url(${spriteUrl(m)})`; if (m.hue) sp.style.filter = hueOf(m);
  d.append(bub, sp, tag); bld.append(d);
  const c = { m, el: d, sp, tag, bub, f: 3, x: 0, y: 0, dir: 1, pose: 'sleep', t: 0, q: [], pod: idx % PODS, inPod: true, seat: null, blink: 2 + Math.random() * 4, st: { state: 'off' } };
  const p = podPos(c.pod); c.x = p.x; c.y = p.y;
  d.addEventListener('click', e => { e.stopPropagation(); select(m.id); });
  const pe = podEl(c.pod); pe.querySelector('.np').textContent = m.name; setDoor(c.pod, false);
  chars[m.id] = c; draw(c); return c;
}
function setDoor(i, open) { const d = podEl(i)?.querySelector('.door'); if (d) d.classList.toggle('open', open); }
function draw(c) {
  const fr = FR[c.pose] || FR.idle;
  let k = fr[0];
  if (fr.length > 1) k = fr[Math.floor(c.t * (FPS[c.pose] || 6)) % fr.length];
  if (c.pose === 'idle' && c.blink < 0.14) k = 7;
  c.sp.style.backgroundPosition = `${-k * SZ}px 0`;
  const flip = (c.pose === 'walk' || c.pose === 'run' || c.pose === 'jump' || c.pose === 'type') && c.dir < 0;
  c.sp.style.transform = flip ? 'scaleX(-1)' : '';
  let bob = 0;
  if (c.pose === 'sleep') bob = Math.sin(c.t * 2) * 1.2;
  if (c.m.sprite === 'dot' && c.pose !== 'sleep') bob = Math.sin(c.t * 3) * 4 - 6;
  c.el.style.transform = `translate(${c.x - SZ / 2}px,${c.y - SZ + bob}px)`;
  c.el.classList.toggle('inpod', c.inPod);
}

/* 할 일 큐: walk, elev, door, jump, hold, wave, call */
function plan(c, dest) {
  c.q = [];
  if (c.seat) { delete seatUse[c.seat]; c.seat = null; }
  if (c.inPod) {
    const p = podPos(c.pod);
    c.q.push({ a: 'door', i: c.pod, open: true }, { a: 'hold', pose: 'idle', ms: 350 }, { a: 'wave', ms: 500 });
    if (p.up) c.q.push({ a: 'jump', y: feet(3), dx: 18 }); else c.q.push({ a: 'step', dx: 14 });
    c.q.push({ a: 'leavepod' });
  }
  const df = dest.f;
  if (c.f !== df || (c.inPod && df !== 3)) { c.q.push({ a: 'walk', x: ELX, run: dest.run }, { a: 'elev', to: df }); }
  if (dest.pod != null) {
    const p = podPos(dest.pod);
    c.q.push({ a: 'walk', x: p.x - (p.up ? 18 : 14), run: dest.run }, { a: 'door', i: dest.pod, open: true });
    if (p.up) c.q.push({ a: 'jump', y: p.y, dx: 18 }); else c.q.push({ a: 'step', dx: 14 });
    c.q.push({ a: 'enterpod' }, { a: 'hold', pose: 'sleep', ms: 400 }, { a: 'door', i: dest.pod, open: false }, { a: 'settle', pose: 'sleep' });
  } else {
    c.q.push({ a: 'walk', x: dest.x, run: dest.run }, { a: 'settle', pose: dest.pose || 'idle' });
  }
}
function tickChar(c, dt) {
  c.t += dt; c.blink -= dt; if (c.blink < -0.1) c.blink = 2.5 + Math.random() * 4;
  const s = c.q[0];
  if (!s) { draw(c); return; }
  switch (s.a) {
    case 'walk': {
      const sp = (s.run ? 230 : 120) * dt, d = s.x - c.x;
      c.pose = s.run ? 'run' : 'walk';
      if (Math.abs(d) <= sp) { c.x = s.x; c.q.shift(); } else { c.dir = Math.sign(d); c.x += sp * c.dir; }
      break;
    }
    case 'step': { s.t0 ??= c.x; c.pose = 'walk'; c.dir = 1; c.x += 70 * dt; if (c.x - s.t0 >= s.dx) c.q.shift(); break; }
    case 'door': setDoor(s.i, s.open); s.w = (s.w || 0) + dt; c.pose = c.inPod ? (c.pose === 'sleep' ? 'sleep' : 'idle') : 'idle'; if (s.w > .5) c.q.shift(); break;
    case 'hold': s.w = (s.w || 0) + dt * 1000; c.pose = s.pose; if (s.w >= s.ms) c.q.shift(); break;
    case 'wave': s.w = (s.w || 0) + dt * 1000; c.pose = 'wave'; if (s.w >= s.ms) c.q.shift(); break;
    case 'jump': {
      if (s.y0 == null) { s.y0 = c.y; s.x0 = c.x; s.k = 0; }
      s.k = Math.min(1, s.k + dt / .45); c.pose = 'jump'; c.dir = s.dx >= 0 ? 1 : -1;
      c.x = s.x0 + s.dx * s.k; c.y = s.y0 + (s.y - s.y0) * s.k - Math.sin(s.k * Math.PI) * 34;
      if (s.k >= 1) { c.y = s.y; c.q.shift(); }
      break;
    }
    case 'leavepod': { const i = c.pod; c.inPod = false; c.f = 3; c.y = feet(3); setTimeout(() => { if (!chars[c.m.id].inPod) setDoor(i, false); }, 900); c.q.shift(); break; }
    case 'enterpod': c.inPod = true; c.q.shift(); break;
    case 'elev': {
      c.pose = 'idle';
      if (!s.req) { s.req = { c, from: c.f, to: s.to, phase: 'wait' }; car.q.push(s.req); }
      if (s.req.phase === 'wait') { const k = car.q.indexOf(s.req) + 1, wx = ELX - 26 * Math.max(0, k); c.x += (wx - c.x) * Math.min(1, dt * 6); }
      if (s.req.phase === 'ride') { c.y = car.y; c.x = ELX + ((s.req.slot || 0) % 3 - 1) * 14; c.el.style.zIndex = 6; }
      if (s.req.phase === 'done') { c.f = s.to; c.y = feet(s.to); c.el.style.zIndex = ''; c.q.shift(); }
      break;
    }
    case 'settle': c.pose = s.pose; c.q = []; break;
    default: c.q.shift();
  }
  draw(c);
}
function tickCar(dt) {
  if (!car.cur) {
    const r = car.q.shift() || null;
    if (r) { r.step = 0; r.group = [r]; car.cur = r; }
  }
  const r = car.cur; if (!r) return;
  const go = y => { const d = y - car.y, sp = 700 * dt; if (Math.abs(d) <= sp) { car.y = y; return true; } car.y += Math.sign(d) * sp; return false; };
  if (r.step === 0) { if (go(feet(r.from))) { r.step = 1; r.w = 0; } }
  else if (r.step === 1) {
    r.w += dt;
    // 같은 층에서 같은 곳으로 가는 동료는 한 번에 태운다
    for (let i = car.q.length - 1; i >= 0; i--) { const o = car.q[i]; if (o.from === r.from && o.to === r.to) { r.group.push(o); car.q.splice(i, 1); } }
    if (r.w > .25) { r.group.forEach((o, k) => { o.phase = 'ride'; o.slot = k; }); r.step = 2; }
  }
  else if (r.step === 2) { if (go(feet(r.to))) { r.step = 3; r.w = 0; } }
  else if (r.step === 3) { r.w += dt; if (r.w > .2) { r.group.forEach(o => { o.phase = 'done'; }); car.cur = null; } }
  placeCar();
}
/* ---------- 상태 → 자리 ---------- */
function seatIn(room, id) {
  const r = RM[room];
  for (let i = 0; i < r.seats.length; i++) { const k = room + ':' + i; if (seatUse[k] === id) return { k, x: r.x + r.w * r.seats[i] }; }
  for (let i = 0; i < r.seats.length; i++) { const k = room + ':' + i; if (!seatUse[k]) { seatUse[k] = id; return { k, x: r.x + r.w * r.seats[i] }; } }
  return { k: null, x: r.x + r.w * (.2 + Math.random() * .6) };
}
function destOf(c, st) {
  const s = st.state || 'off';
  if (s === 'sleep' || s === 'off') return { pod: c.pod, f: 3 };
  let room = 'lounge', pose = 'idle';
  if (s === 'work') { room = c.m.id === 'lead' && !['meet', 'deliver'].includes(st.kind) ? 'lead' : (KROOM[st.kind] || c.m.home || 'dev'); pose = 'type'; }
  else if (s === 'meet') { room = 'meet'; pose = 'idle'; }
  else if (s === 'deliver') { room = 'desk'; pose = 'type'; }
  else if (s === 'wait' || s === 'rest') { room = 'lounge'; pose = 'idle'; }
  const seat = seatIn(room, c.m.id);
  return { f: RM[room].f, x: seat.x, pose, room, seat: seat.k, run: s === 'deliver' || s === 'meet' };
}
function apply(id, st, instant) {
  const c = chars[id]; if (!c) return;
  const prev = c.st; c.st = st;
  const same = prev && prev.state === st.state && prev.kind === st.kind && (c.q.length || c.dest);
  updBubble(c);
  if (same && c.dest) return;
  const d = destOf(c, st);
  if (instant) {
    c.q = []; c.dest = d;
    if (d.pod != null) { const p = podPos(d.pod); c.inPod = true; c.f = 3; c.x = p.x; c.y = p.y; c.pose = 'sleep'; setDoor(d.pod, false); }
    else { c.inPod = false; setDoor(c.pod, false); c.f = d.f; c.x = d.x; c.y = feet(d.f); c.pose = d.pose; c.dir = 1; }
    if (d.seat) seatUse[d.seat] = id; c.seat = d.seat || null;
    draw(c); return;
  }
  if (c.seat && c.seat !== d.seat) delete seatUse[c.seat];
  plan(c, d); c.dest = d; c.seat = d.seat || null; if (d.seat) seatUse[d.seat] = id;
}
function updBubble(c) {
  const s = c.st.state || 'off';
  let t = '';
  if (s === 'work') t = KWORD[c.st.kind] || '일하는 중';
  else if (s === 'meet') t = '회의 중';
  else if (s === 'wait') t = '답 기다림';
  else if (s === 'deliver') t = '배달 중';
  else if (s === 'rest') t = '쉬는 중';
  c.bub.textContent = t;
  c.el.className = 'ch k-' + s + (sel === c.m.id ? ' sel' : '') + (dimmed(c) ? ' dim' : '') + (c.inPod ? ' inpod' : '');
  const pe = podEl(c.pod); if (pe) pe.querySelector('.zz').textContent = (s === 'sleep' || s === 'off') ? (s === 'off' ? '연결 전' : 'Z z z') : '';
}
const dimmed = c => tab !== 'all' && (c.st.project || '') !== tabName();
const tabName = () => (data?.projects || []).find(p => p.id === tab)?.name;

/* ---------- 옆판·탭 ---------- */
const COL = { sleep: 'c-sleep', work: 'c-work', meet: 'c-meet', rest: 'c-rest', wait: 'c-wait', deliver: 'c-deliver', off: 'c-off' };
function ago(iso) {
  if (!iso) return '';
  const m = Math.round((Date.now() - new Date(iso)) / 60000);
  if (m < 1) return '방금'; if (m < 60) return m + '분 전'; const h = Math.floor(m / 60); if (h < 24) return h + '시간 전'; return Math.floor(h / 24) + '일 전';
}
const esc = s => String(s ?? '').replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
function renderTabs() {
  const P = (data?.projects || []);
  const active = P.filter(p => p.doing > 0).length;
  const busy = Object.values(chars).filter(c => ['work', 'meet', 'deliver'].includes(c.st.state)).length;
  const left = P.reduce((a, p) => a + (p.total - p.done), 0);
  let h = `<button class="tab all${tab === 'all' ? ' on' : ''}" data-t="all"><span class="tn">전체</span><span class="tm big"><span><b>${active}</b>개 동시 진행</span><span><b>${busy}</b>명 일하는 중</span><span>남은 일 <b>${left}</b></span></span></button>`;
  const room = Math.max(2, Math.floor(($('#tabs').clientWidth - 330) / 190));
  for (const p of P.slice(0, room)) {
    const dn = p.total ? p.done / p.total * 100 : 0, dg = p.total ? p.doing / p.total * 100 : 0;
    h += `<button class="tab${tab === p.id ? ' on' : ''}" data-t="${esc(p.id)}"><span class="tn">${esc(p.name)}</span>
      <span class="tm"><span class="bar"><i style="width:${dn}%"></i><i class="d" style="width:${dg}%"></i></span>${p.doing ? `<span>${p.doing} 진행</span>` : ''}<span>남은 ${p.total - p.done}</span></span></button>`;
  }
  $('#tabs').innerHTML = h;
}
function renderSide() {
  const det = $('#detail');
  if (sel && chars[sel]) {
    const c = chars[sel], m = c.m, st = c.st, s = st.state || 'off';
    const where = s === 'sleep' || s === 'off' ? `숙소 캡슐 ${c.pod + 1}번` : (RM[c.dest?.room]?.name || '이동 중');
    det.innerHTML = `<div class="dh"><div class="dpic" style="background-image:url(${spriteUrl(m)});${m.hue ? 'filter:' + hueOf(m) : ''}"></div>
      <div><div class="dn">${esc(m.name)}</div><div class="da">${esc(m.acct)} · ${esc(m.tier)} 등급</div></div></div>
      <div><span class="dst ${COL[s]}">${SNAME[s]}</span><span class="dm">${esc(where)}${st.since ? ' · ' + ago(st.since) + '부터' : ''}</span></div>
      <p class="dt">${esc(st.task || (s === 'off' ? '아직 이 계정의 기록 통로가 연결되지 않았습니다.' : '지금 맡은 일이 없습니다.'))}</p>
      <p class="dm">${st.project ? '프로젝트 ' + esc(st.project) + ' · ' : ''}근거: ${esc(st.src || (s === 'off' ? '깨우는 길 — ' + m.wake : '시연'))}</p>`;
  } else if (tab !== 'all') {
    const p = (data?.projects || []).find(x => x.id === tab);
    if (p) {
      const dn = p.total ? p.done / p.total * 100 : 0, dg = p.total ? p.doing / p.total * 100 : 0;
      const C = { done: '#4fae7b', doing: '#e8a13a', stuck: '#d65a5a', todo: '#c9c0b4' };
      det.innerHTML = `<div class="dn">${esc(p.name)}</div>
        <div class="pbar"><i style="width:${dn}%"></i><i class="d" style="width:${dg}%"></i></div>
        <p class="dm">끝난 일 ${p.done} · 진행 ${p.doing} · 남은 일 ${p.total - p.done} / 전체 ${p.total}</p>
        <div class="steps">${[...p.steps].reverse().slice(0, 7).map(s => `<div class="st"><span class="sd" style="background:${C[s.s] || C.todo}"></span><span>${esc(s.t)}</span><span class="sw">${esc(chars[s.who]?.m.name || '')}</span></div>`).join('')}</div>`;
    }
  } else {
    const n = k => Object.values(chars).filter(c => (c.st.state || 'off') === k).length;
    det.innerHTML = `<div class="dn">지금 작업실</div>
      <p class="dt">일하는 ${n('work') + n('deliver')}명 · 회의 ${n('meet')}명 · 쉬는 ${n('rest') + n('wait')}명 · 자는 ${n('sleep')}명${n('off') ? ' · 연결 전 ' + n('off') + '명' : ''}</p>
      <p class="dm">캐릭터나 아래 이름을 누르면 그 AI가 지금 하는 일과 근거가 여기 나옵니다. 위 탭을 누르면 그 프로젝트에 붙은 AI만 밝게 보입니다.</p>`;
  }
  const L = $('#list'), all = Object.values(chars);
  L.classList.toggle('two', all.length > 12);
  L.innerHTML = all.map(c => {
    const s = c.st.state || 'off';
    const line = s === 'off' ? '연결 전' : (c.st.task || SNAME[s]);
    return `<div class="lrow${sel === c.m.id ? ' on' : ''}${dimmed(c) ? ' dim' : ''}" role="listitem" data-id="${c.m.id}">
      <div class="lpic" style="background-image:url(${spriteUrl(c.m)});${c.m.hue ? 'filter:' + hueOf(c.m) : ''}"></div>
      <span class="ln">${esc(c.m.name)}</span><span class="ldot ${COL[s]}"></span><span class="lt">${esc(line)}</span></div>`;
  }).join('');
  const ev = (data?.events || []).slice(0, 4);
  $('#log').innerHTML = ev.length ? ev.map(e => `<div class="lg"><s>${ago(e.at)}</s><b>${esc(chars[e.who]?.m.name || e.who)}</b>${esc(e.text)}</div>`).join('') : '<div class="lg">아직 소식이 없습니다.</div>';
  for (const r of ROOMS) {
    const n = Object.values(chars).filter(c => c.dest?.room === r.id && !c.inPod).length;
    r.el.querySelector('em').textContent = n ? n + '명' : '';
    const hot = tab !== 'all' && Object.values(chars).some(c => c.dest?.room === r.id && !dimmed(c));
    r.el.classList.toggle('hot', hot); r.el.classList.toggle('dimr', tab !== 'all' && !hot);
  }
}
function renderSrc() {
  const e = $('#src');
  if (demo) { e.className = 'src demo'; e.textContent = '시연 화면'; return; }
  if (!data) { e.className = 'src'; e.textContent = '상태 읽는 중'; return; }
  const n = (data.connected || []).length;
  e.className = 'src real'; e.textContent = `실제 · ${ago(data.updated)} · 기록 연결 ${n}/${roster.length}`;
}
function select(id) { sel = sel === id ? null : id; Object.values(chars).forEach(updBubble); renderSide(); }
$('#tabs').addEventListener('click', e => { const b = e.target.closest('.tab'); if (!b) return; tab = b.dataset.t; sel = null; Object.values(chars).forEach(updBubble); renderTabs(); renderSide(); });
$('#list').addEventListener('click', e => { const r = e.target.closest('.lrow'); if (r) select(r.dataset.id); });
$('#stagebox').addEventListener('click', () => { if (sel) select(sel); });

/* ---------- 자료 ---------- */
async function getJSON(u) { const r = await fetch(u + (u.includes('?') ? '&' : '?') + 't=' + Date.now(), { cache: 'no-store' }); if (!r.ok) throw new Error(r.status); return r.json(); }
async function loadState() {
  for (const u of STATE_URLS) { try { const d = await getJSON(u); if (d && d.members) return d; } catch (e) { /* 다음 */ } }
  return null;
}
function applyData(d, instant) {
  data = d;
  for (const j of d.join || []) addMember(j, false);
  for (const id in chars) apply(id, d.members?.[id] || { state: (d.connected || []).includes(id) ? 'sleep' : 'off' }, instant);
  if (tab !== 'all' && !(d.projects || []).some(p => p.id === tab)) tab = 'all';
  renderTabs(); renderSide(); renderSrc();
}
async function poll(first) {
  if (demo) return;
  const d = await loadState();
  if (d) { lastReal = d; applyData(d, first); }
  else if (first) { setDemo(true, '실제 상태 파일을 아직 못 읽어 시연으로 보여 줍니다'); }
  renderSrc();
}

/* ---------- 시연 엔진 ---------- */
const DEMO_P = [
  { id: 'd1', name: '석코노미 12/19호', steps: ['증권가 리포트 모으기', '산업 구조 초안', '인뎁스 초안', '숫자 대조', '윤문', '검수', '표지', '발행 잠금'] },
  { id: 'd2', name: '실적 레이더 갱신', steps: ['새 어닝콜 받기', '문답 나누기', '한국어 풀이', '카드 다시 짓기', '화면 반영'] },
  { id: 'd3', name: 'AI 작업실 1주차', steps: ['이름표 5개', '상태 장부', '배정 코드', '구독 전용 막기', '화면 잇기', '시험'] },
];
const DK = { d1: ['research', 'write', 'write', 'archive', 'write', 'code', 'art', 'deliver'], d2: ['archive', 'code', 'write', 'code', 'code'], d3: ['code', 'archive', 'code', 'code', 'code', 'research'] };
let D = null;
function demoInit() {
  D = { p: DEMO_P.map(p => ({ id: p.id, name: p.name, steps: p.steps.map((t, i) => ({ t, s: i < 2 ? 'done' : 'todo', who: '' })) })), ev: [], meet: 0 };
  const ids = Object.keys(chars);
  ids.forEach((id, i) => { D[id] = i % 3 === 2 ? { state: 'sleep' } : { state: 'rest', task: '다음 일을 기다리는 중' }; });
  demoStep(true); demoStep(true); demoStep(true); demoStep(true);
}
function demoState() {
  const P = D.p.map(p => ({ id: p.id, name: p.name, steps: p.steps, done: p.steps.filter(s => s.s === 'done').length, doing: p.steps.filter(s => s.s === 'doing').length, total: p.steps.length }));
  const m = {}; for (const id in chars) m[id] = D[id] || { state: 'sleep' };
  return { source: 'demo', updated: new Date().toISOString(), connected: Object.keys(chars), projects: P, members: m, events: D.ev.slice(0, 8) };
}
function demoStep(quiet) {
  const ids = Object.keys(chars), now = new Date().toISOString();
  ids.forEach(i => { D[i] ??= { state: 'sleep' }; });
  const log = (who, text) => D.ev.unshift({ at: now, who, text });
  // 회의: 가끔 3~4명이 모였다 흩어짐
  if (!D.meet && Math.random() < .18) {
    const free = ids.filter(id => !['work'].includes(D[id].state)).sort(() => Math.random() - .5).slice(0, 4);
    if (free.length >= 3) {
      D.meet = 4 + Math.floor(Math.random() * 3);
      const pj = D.p[Math.floor(Math.random() * D.p.length)];
      free.forEach(id => { D[id] = { state: 'meet', kind: 'meet', task: pj.name + ' — 순서 정하는 회의', project: pj.name, since: now, src: '시연' }; });
      log(free[0], '회의실로 모임 — ' + pj.name); return;
    }
  }
  if (D.meet && --D.meet === 0) ids.filter(id => D[id].state === 'meet').forEach(id => { D[id] = { state: 'rest', task: '회의 끝 — 정리 중', since: now, src: '시연' }; });
  const id = ids[Math.floor(Math.random() * ids.length)], st = D[id];
  if (st.state === 'meet') return;
  if (st.state === 'work') {
    const p = D.p.find(x => x.name === st.project), s = p?.steps.find(x => x.t === st.step);
    if (s) s.s = 'done';
    log(id, '끝냄 — ' + st.task);
    D[id] = Math.random() < .3 ? { state: 'deliver', kind: 'deliver', task: '결과를 창구로 가져가는 중', project: st.project, since: now, src: '시연' } : { state: 'rest', task: '방금 끝냄 — ' + st.task, project: st.project, since: now, src: '시연' };
  } else if (st.state === 'deliver') {
    D[id] = { state: 'rest', task: '배달 끝', since: now, src: '시연' };
  } else {
    const opts = D.p.flatMap(p => p.steps.map((s, i) => ({ p, s, k: DK[p.id][i] })).filter(x => x.s.s === 'todo'));
    if (!opts.length) { D.p.forEach(p => p.steps.forEach((s, i) => { s.s = i < 1 ? 'done' : 'todo'; })); return; }
    if (st.state === 'sleep' && Math.random() < .5) { D[id] = { state: 'rest', task: '막 일어남', since: now, src: '시연' }; log(id, '일어나 문 열고 나옴'); return; }
    if (Math.random() < .12) { D[id] = { state: 'sleep', since: now, src: '시연' }; log(id, '숙소로 들어가 잠'); return; }
    const o = opts[Math.floor(Math.random() * opts.length)];
    o.s.s = 'doing'; o.s.who = id;
    D[id] = { state: 'work', kind: o.k, task: o.s.t, step: o.s.t, project: o.p.name, since: now, src: '시연' };
    if (!quiet) log(id, '맡음 — ' + o.p.name + ' · ' + o.s.t);
  }
}
function setDemo(on, why) {
  demo = on; $('#demo').setAttribute('aria-pressed', on);
  clearInterval(demoT);
  if (on) { demoInit(); applyData(demoState(), false); demoT = setInterval(() => { demoStep(); applyData(demoState(), false); }, 3800); if (why) toast(why); }
  else if (lastReal) applyData(lastReal, false); else poll(false);
  renderSrc();
}
$('#demo').addEventListener('click', () => setDemo(!demo));

/* ---------- 새 계정 연결 ---------- */
function usedSprites() { return Object.values(chars).map(c => c.m.sprite + ':' + (c.m.hue || 0)); }
function nextSprite() {
  const u = usedSprites();
  for (const hue of [0, 140, 250, 60]) for (const s of spares) if (!u.includes(s + ':' + hue)) return { sprite: s, hue };
  return { sprite: spares[0], hue: Math.floor(Math.random() * 360) };
}
function addMember(j, arrive) {
  if (chars[j.id]) return chars[j.id];
  const m = { id: j.id, name: j.name, acct: j.acct || '새 계정', sprite: j.sprite || 'new_mint', hue: j.hue || 0, tier: j.tier || '시간', home: j.room || 'research', wake: j.wake || '' };
  roster.push(m);
  const c = makeChar(m, roster.length - 1);
  if (arrive) {
    c.inPod = false; c.f = 2; c.x = 30; c.y = feet(2); c.dir = 1; setDoor(c.pod, true);
    c.st = { state: 'rest', task: '방금 도착 — 숙소 캡슐 ' + (c.pod + 1) + '번 배정', since: new Date().toISOString(), src: '새 계정 연결' };
    c.q = [{ a: 'walk', x: 150 }, { a: 'wave', ms: 1400 }, { a: 'walk', x: ELX, run: false }, { a: 'elev', to: 3 }];
    const p = podPos(c.pod);
    c.q.push({ a: 'walk', x: p.x - (p.up ? 18 : 14) }, { a: 'door', i: c.pod, open: true });
    if (p.up) c.q.push({ a: 'jump', y: p.y, dx: 18 }); else c.q.push({ a: 'step', dx: 14 });
    c.q.push({ a: 'enterpod' }, { a: 'door', i: c.pod, open: false }, { a: 'settle', pose: 'sleep' });
    c.dest = { pod: c.pod, f: 3 };
    burst(150, feet(2) - 60); updBubble(c);
  }
  return c;
}
function burst(x, y) {
  const C = ['#e8775a', '#f2c14e', '#4fae7b', '#7a6ee0', '#3a9bd1'];
  for (let i = 0; i < 26; i++) {
    const b = el('div', 'burst', { left: x + 'px', top: y + 'px', background: C[i % 5] }); bld.append(b);
    const a = Math.random() * Math.PI * 2, r = 60 + Math.random() * 80;
    b.animate([{ transform: 'translate(0,0) rotate(0)', opacity: 1 }, { transform: `translate(${Math.cos(a) * r}px,${Math.sin(a) * r - 40}px) rotate(${Math.random() * 540}deg)`, opacity: 0 }], { duration: 1100 + Math.random() * 500, easing: 'cubic-bezier(.2,.7,.3,1)' }).onfinish = () => b.remove();
  }
}
function toast(t) { const e = $('#toast'); e.textContent = t; e.classList.add('on'); clearTimeout(toast.k); toast.k = setTimeout(() => e.classList.remove('on'), 3200); }
const LS = 'wr-joins-v1';
const savedJoins = () => { try { return JSON.parse(localStorage.getItem(LS) || '[]'); } catch (e) { return []; } };
$('#connect').addEventListener('click', () => { $('#modal').hidden = false; $('#step1').hidden = false; $('#step2').hidden = true; $('#jname').value = ''; setTimeout(() => $('#jname').focus(), 50); });
$('#jcancel').addEventListener('click', () => { $('#modal').hidden = true; });
$('#jclose').addEventListener('click', () => { $('#modal').hidden = true; });
$('#joinf').addEventListener('submit', e => {
  e.preventDefault();
  const name = $('#jname').value.trim(); if (!name) return;
  const sp = nextSprite();
  const id = 'n' + Date.now().toString(36);
  const j = { id, name, acct: $('#jtype').value + ' 구독', sprite: sp.sprite, hue: sp.hue, tier: '시간', wake: $('#jwake').value, room: $('#jroom').value, at: new Date().toISOString() };
  const L = savedJoins(); L.push(j); localStorage.setItem(LS, JSON.stringify(L));
  $('#modal').hidden = true;
  addMember(j, true); renderSide();
  toast(`새 동료 ${name} 도착 — 숙소 캡슐 ${chars[id].pod + 1}번을 받았어요`);
  const kst = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, '');
  const path = `core/workroom/join/${kst}-${id}.json`;
  const url = `https://github.com/hangseokemail-spec/hangseokemail-spec.github.io/new/main?filename=${encodeURIComponent(path)}&value=${encodeURIComponent(JSON.stringify(j, null, 1) + '\n')}`;
  $('#jgh').href = url;
  $('#j2msg').textContent = `${name}가 이 기기에서는 바로 들어왔습니다. 다른 기기와 서버 배정에도 올리려면 아래 단추로 깃허브 새 파일 화면을 열고 'Commit changes'를 한 번 누르세요. 그 뒤 서버가 2분 안에 상태 파일에 넣고, ${$('#jwake').value} 길로 깨웁니다.`;
  setTimeout(() => { $('#modal').hidden = false; $('#step1').hidden = true; $('#step2').hidden = false; }, 2600);
});

/* ---------- 시계·돌리기 ---------- */
function clock() { $('#clock').textContent = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date()); }
let last = performance.now(), sideT = 0;
function loop(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now;
  tickCar(dt);
  for (const id in chars) tickChar(chars[id], dt);
  sideT += dt; if (sideT > 2) { sideT = 0; for (const r of ROOMS) { const n = Object.values(chars).filter(c => c.dest?.room === r.id && !c.inPod && !c.q.length).length; r.el.querySelector('em').textContent = n ? n + '명' : ''; } }
  requestAnimationFrame(loop);
}

async function start() {
  $('#app').hidden = false;
  buildHouse(); fit(); addEventListener('resize', fit); new ResizeObserver(fit).observe($('#stagebox'));
  try { const r = await getJSON('roster.json'); roster = []; spares = r.spares || []; r.members.forEach((m, i) => { roster.push(m); makeChar(m, i); }); } catch (e) { toast('명부를 못 읽었어요'); }
  for (const j of savedJoins()) addMember(j, false);
  clock(); setInterval(clock, 20000);
  renderTabs(); renderSide(); renderSrc();
  requestAnimationFrame(loop);
  const q = new URLSearchParams(location.search);
  if (q.has('demo')) setDemo(true); else await poll(true);
  setInterval(() => poll(false), POLL);
  addEventListener('visibilitychange', () => { if (!document.hidden) poll(false); });
}

/* ---------- 잠금(실적 레이더와 같은 비밀번호·쿠키) ---------- */
async function gate() {
  if (LOCAL) return start();
  let ok = false;
  try { const r = await fetch('/api/radar/me', { credentials: 'same-origin', cache: 'no-store' }); ok = r.ok && (await r.json()).unlocked; } catch (e) { $('#lockmsg').textContent = '잠금 서버에 닿지 못했어요 — 잠시 뒤 다시 열어 주세요'; }
  if (ok) return start();
  $('#lock').hidden = false; setTimeout(() => $('#pw').focus(), 80);
}
$('#lockf').addEventListener('submit', async e => {
  e.preventDefault();
  const pw = $('#pw').value; if (!pw) return;
  $('#lockmsg').textContent = '확인 중';
  try {
    const r = await fetch('/api/radar/login', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ pw }) });
    const j = await r.json().catch(() => ({}));
    if (r.ok && j.ok) { $('#pw').value = ''; $('#lock').hidden = true; start(); }
    else $('#lockmsg').textContent = j.error || '비밀번호가 달라요';
  } catch (err) { $('#lockmsg').textContent = '잠금 서버에 닿지 못했어요'; }
});
gate();
})();
