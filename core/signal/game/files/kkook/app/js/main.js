(function () {
  'use strict';
  const { Game, SHAPES, W, H, TOP, R, masks } = KK, $ = s => document.querySelector(s), app = $('#app'), cv = $('#cv'), g2 = cv.getContext('2d');
  const VER = 'v1.1.3', FAB = 'img/fabric.jpg';
  const HERO = { sheep: { n: '솜이', d: '꼬옥 타임에 빈칸 넷을 솜으로 메워요', f: 9 }, heron: { n: '싹둑이', d: '꼬옥 타임에 막힌 곳을 잘라 줘요', f: 5 }, dragon: { n: '뜨끈이', d: '꼬옥 타임에 세 줄기를 꾹 눌러요', f: 2 }, cat: { n: '실뭉이', d: '꼬옥 타임에 한 칸 실뭉치를 셋 줘요', f: 6 } };
  const blank = { at: 0, stars: {}, hero: 'sheep', best: 0, quilts: [], learn: {}, sfx: true, music: true, calm: false, day: {}, race: null, tech: {} };
  // 이름표: 아이마다 진행을 따로 둔다. 첫 이름표는 예전부터 쓰던 칸(kkook2)을 그대로 쓰고, 이름은 이 기기 밖으로 나가지 않는다
  const TAGS = [{ f: 3, d: '#1c2f57', n: '파랑' }, { f: 0, d: '#6d1512', n: '빨강' }, { f: 2, d: '#0b4a43', n: '초록' }, { f: 1, d: '#8a5a08', n: '노랑' }], slotKey = i => i ? 'kkook2.' + i : 'kkook2';
  const read = (k, d) => { try { return Object.assign(d, JSON.parse(localStorage.getItem(k) || '{}')); } catch (e) { return d; } }, write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} };
  let acc = null;   // 들어와 있는 아이디. 서버가 없는 곳에서는 비어 있고 이름표를 쓴다
  const tags = read('kkook.tags', { cur: 0, t: { 0: '' } }); if (!(tags.cur in tags.t)) { tags.cur = 0; tags.t[0] = tags.t[0] || ''; }
  const fresh = () => JSON.parse(JSON.stringify(blank)), peekSlot = i => read(slotKey(i), fresh()), save = peekSlot(tags.cur), store = () => { write(acc ? Net.slot(acc) : slotKey(tags.cur), save); if (acc) Net.touch(); }, tagName = i => tags.t[i] || TAGS[i].n + ' 이름표';
  function wear(i) { const n = peekSlot(i); tags.cur = i; for (const k in save) delete save[k]; Object.assign(save, n); write('kkook.tags', tags); setCalm(); Snd.on.sfx = save.sfx; Snd.on.music = save.music; }
  function enterAs(uid) { acc = uid; const n = read(Net.slot(uid), fresh()); for (const k in save) delete save[k]; Object.assign(save, n); setCalm(); Snd.on.sfx = save.sfx; Snd.on.music = save.music; Net.quilt = null; Net.news = []; }
  Net.merged = (uid, m) => { if (uid === acc) Object.assign(save, m); };
  const reduce = matchMedia('(prefers-reduced-motion:reduce)').matches; const setCalm = () => FX.calm = reduce || save.calm; setCalm(); Snd.on.sfx = save.sfx; Snd.on.music = save.music;
  $('#mus').innerHTML = MusicBtn.html('mini'); MusicBtn.init({ on: () => !!save.music, live: Snd.live, set: v => { save.music = v; store(); Snd.on.music = v; Snd.init(); Snd.apply(); } });
  const S = Snd.S, buzz = p => { if (!FX.calm && navigator.vibrate) try { navigator.vibrate(p); } catch (e) {} };

  let puffs = [], seen = [], slept = new Map(), eye = 'calm', fitKey = '';
  let g = null, meta = null, dpr = 1, cell = 50, bx = 0, by = 0, vw = 0, vh = 0, T = 0, stop = 0, paused = false, sheet = null, aim = null, endT = 0;
  let vis = { x: 0, y: 0, a: 0, sx: 1, sy: 1, born: 0, id: 0, pushT: 0, pushD: 0 }, squash = new Map(), drops = new Map(), pops = new Map(), rip = [], fly = [], rel = null, bankT = {}, cover = 0, coverV = 0, idle = 0, sayN = 0;

  $('#sky').append(Hill.el);

  // ---------- 크기 ----------
  function layout() {
    vw = innerWidth; vh = innerHeight; dpr = Math.min(2.5, devicePixelRatio || 1);
    // 세로 전용: 옆으로 넓은 컴퓨터 창에서는 가운데에 세로 화면을 세운다
    const cw = vw > vh ? Math.round(vh * .62) : vw, tab = cw >= 700; app.style.width = cw + 'px'; app.classList.toggle('tab', tab);
    const stg = tab ? Math.min(210, vh * .15) : Math.max(78, Math.min(150, vh * .125)), room = vh - 46 - stg - (tab ? 210 : vh < 720 ? 138 : 150);
    cell = Math.floor(Math.min((cw - 26) / W, room / H, 96)); cell = Math.max(24, cell);
    const st = document.documentElement.style; st.setProperty('--cell', cell + 'px'); st.setProperty('--stg', stg + 'px');
    // 음악 단추: 멈춤 왼쪽이 비면 거기, 아니면 멈춤 오른쪽(하트 앞). 좁으면 폭을 44로
    const gap = (cw - 8 * cell) / 2, tight = cell * 4 < 131, mw = tab ? 64 : gap >= 56 || !tight ? 52 : 44;
    st.setProperty('--musw', mw + 'px'); st.setProperty('--mus', (gap >= mw + 4 ? gap - mw - (tab ? 16 : 2) : gap + 46) + 'px');
    cv.width = vw * dpr; cv.height = vh * dpr; if (sheet) Art.setup(Math.round(cell * dpr), sheet);
    Hill.size(cw, vh);
    const b = $('#board').getBoundingClientRect(); bx = b.left; by = b.top; if (g) { drawSide(); drawQuilt(true); }
  }
  const cx = x => bx + x * cell, cyRow = y => by + (y - TOP) * cell;
  const fit = (c, w, h) => { const a = Math.round(w * dpr), b = Math.round(h * dpr); if (c.width !== a || c.height !== b) { c.width = a; c.height = b; } const q = c.getContext('2d'); q.setTransform(dpr, 0, 0, dpr, 0, 0); q.clearRect(0, 0, w, h); return q; };

  // ---------- 판 시작 ----------
  const hero = p => `img/hero_${save.hero}_${p}.webp`, pal = (v, boss, k) => `img/${boss ? 'boss' : 'fr'}_${v}_${k}.webp`;
  function begin(m) {
    meta = m; const w = KKW[m.v || 0], s = m.stage ? w.stages[m.k] : {}, o = m.stage ? Object.assign({ mode: 'stage' }, s, { hero: save.hero, seed: (Math.random() * 1e9) | 0 }) : { mode: 'endless', hero: save.hero, seed: m.seed || (Math.random() * 1e9) | 0 };
    if (m.stage && save.fail && save.fail[0] === m.v * 8 + m.k && save.fail[1] > 0) { o.charge = 100; o.tick = (o.tick || 1) * (1 + .12 * Math.min(4, save.fail[1])); }
    if (m.stage && acc && Net.quilt && Net.quilt.done) o.charge = 100;   // 함께 짠 이불의 선물
    g = new Game(o); g.events.length = 0; if (s.first) { g.queue = [...s.first, ...g.queue]; g.cur = null; g.spawn(); }
    if (m.stage && !m.v && !m.k) { g.queue.splice(1, 0, 'sock3', 'pad', 'two'); }
    document.querySelectorAll('#app>.hs').forEach(e => e.remove()); snug = 0; buf = []; trail = []; puffs = []; seen = []; ghosts = []; blooms = []; lastG = ''; app.classList.remove('fever'); slept.clear(); squash.clear(); drops.clear(); pops.clear(); rip = []; fly = []; rel = null; bankT = {}; cover = coverV = 0; aim = null; endT = 0; stop = 0; paused = false; idle = 0; vis.id = 0; FX.clear(); shownScore = -1;
    app.className = 'playing'; $('#over').className = ''; $('#over').innerHTML = ''; sky(w.id);
    m.pal = w.id; m.boss = !!s.boss;  app.classList.toggle('whale', m.boss && w.id === 'star' && !Hill.has('star')); setMood('cold'); $('#himg').src = hero('idle'); drawGoal(); layout(); drawSide(); drawQuilt(true);
    if (m.boss && app.classList.contains('hill')) { app.classList.add('bear'); Hill.wake(bearY(), () => { S.yawn(); FX.text(vw / 2, by + cell * 9.6, Hill.say, Math.min(34, vw * .08), '#ffe27a', 1.6); }); }
    Snd.music(m.boss ? 'boss' : w.music); Snd.tempo(tp()); app.classList.toggle('race', !!m.race); if (m.race) { m.left = RACE; m.log = [0]; raceBar(); }
  }
  // 2분 겨루기: 가장 잘했던 판의 점수를 1초마다 적어 두었다가 나란히 달리게 한다
  const RACE = 120; let raceK = '';
  const tp = () => meta.stage ? 1 : Math.min(1.12, 1 + .015 * (meta.lv || 0));   // 단계가 오르면 음악도 조금 빨라진다
  function raceStep(dt) {
    const m = meta; if (m.left > 0) { m.left -= dt; const s = Math.floor(RACE - m.left); while (m.log.length <= s && s <= RACE) m.log.push(g.score); if (m.left <= 10 && Math.ceil(m.left) !== m.sec) { m.sec = Math.ceil(m.left); if (m.sec > 0) S.count(11 - m.sec); if (m.sec === 10) Snd.tempo(1.14); } }
    else if (!m.end && g.state === 'play' && !g.fever) { m.end = true; g.state = 'over'; g.cur = null; endT = T + 1; S.win(); FX.text(vw / 2, by + cell * 5, '시간 끝!', Math.min(56, vw * .13), '#ffe27a', 1); }
    raceBar();
  }
  function raceBar() {
    const m = meta, r = m.rival || save.race, t = Math.max(0, Math.ceil(m.left)), sec = Math.min(RACE, RACE - m.left), i = Math.floor(sec), gh = r ? r.log[i] + ((r.log[Math.min(RACE, i + 1)] || r.score) - r.log[i]) * (sec - i) : 0, top = Math.max(r ? r.score : 0, g.score, 3000), me = Math.round(g.score / top * 100), he = Math.round(gh / top * 100), k = t + ',' + me + ',' + he;
    if (k === raceK) return; raceK = k; const el = $('#race'); el.innerHTML = `<b>${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}</b><i class="me" style="width:${Math.max(4, me)}%"></i>${r ? `<i class="he" style="width:${Math.max(4, he)}%"></i>` : ''}`; el.classList.toggle('hot', t <= 10);
    if (r && gh > 200) { const lead = g.score > gh; if (m.lead !== undefined && lead !== m.lead && T - (m.lt || -9) > 6) { m.lt = T; FX.text(vw / 2, by + cell * 2.4, lead ? m.rival ? '친구를 앞질렀어!' : '내 기록을 앞질렀어!' : m.rival ? '친구가 앞서가!' : '기록이 앞서가!', Math.min(30, vw * .07), lead ? '#ffe27a' : '#cfe3ff', 1.1); if (lead) S.ready(); } m.lead = lead; }
  }

  // 기술 도감: 솜씨를 부릴 때마다 세고, 1번·10번·50번에 별을 하나씩 준다
  const TECH = [['two', '두 줄 팡', '두 줄을 한꺼번에'], ['three', '세 줄 팡', '세 줄을 한꺼번에'], ['four', '네 줄 팡', '네 줄을 한꺼번에'], ['combo', '다섯 번 연속', '놓을 때마다 줄을 채워 다섯 번'], ['chain', '이어서 팡', '내려앉은 조각이 또 줄을 채우기'], ['snug', '착! 다섯', '빈틈 없이 다섯 번 이어 놓기'], ['b', '솜폭탄', '솜이 든 조각을 터뜨리기'], ['r', '로켓', '세 줄 팡 뒤에 나오는 조각'], ['w', '무지개', '네 줄 팡 뒤에 나오는 조각'], ['fever', '꼬옥 여덟 줄', '꼬옥 타임에 여덟 줄 모으기'], ['clear', '싹 비우기', '판에 아무것도 안 남기기'], ['save', '아슬아슬', '꼭대기 바로 밑에서 줄 채우기']];
  const TN = [1, 10, 50], techStar = k => TN.filter(n => (save.tech[k] || 0) >= n).length;
  function tech(k) { const a = techStar(k); save.tech[k] = (save.tech[k] || 0) + 1; const b = techStar(k); if (b > a) { store(); const el = document.createElement('div'); el.className = 'got'; el.innerHTML = `<b>${a ? '' : '새 기술! '}${TECH.find(t => t[0] === k)[1]}</b>${starRow(b)}`; toast.push(el); if (toast.length === 1) nextToast(); } }
  const toast = []; function nextToast() { const el = toast[0]; if (!el) return; app.append(el); S.ready(); setTimeout(() => { el.remove(); toast.shift(); nextToast(); }, 2100); }
  function techs(e) {
    if (e.t === 'blast') return tech(e.k);
    if (e.perfect) { if (e.n >= 8) tech('fever'); } else { if (e.n > 1) tech(['', '', 'two', 'three', 'four'][Math.min(4, e.n)]); if (e.chain > 1) tech('chain'); if (e.combo === 5) tech('combo'); if (meta.hi >= 11) tech('save'); }
    if (g.g.every(l => l.every(c => !c))) { tech('clear'); FX.text(vw / 2, by + cell * 4, '싹 비웠어!', Math.min(50, vw * .12), '#9ff0e0', 1.3); FX.stars(vw / 2, by + cell * 6, 30, 520); }
  }
  let land = 'snow'; function sky(id) { const t = id === 'title', hl = t || Hill.has(id); land = t ? 'snow' : id; app.classList.toggle('hill', hl); app.classList.remove('bear', 'bed'); app.classList.add('open'); Hill.on(hl, land); Hill.calm(hero('idle')); $('#sky').style.backgroundImage = hl ? 'none' : `url(img/bg_${id}.jpg)`; }
  function setMood(k) { const f = $('#fwrap'); f.classList.toggle('shiver', k === 'cold'); const u = pal(meta.pal, meta.boss, k); if (!$('#fimg').src.endsWith(u)) $('#fimg').src = u; meta.mood = k; }
  const bear = () => app.classList.contains('bear'), bearY = () => Math.max(by + cell * 5, Math.min(by + cell * 8.6, by + cell * (H - g.height() - .4)));
  function hop() { if (bear() && Hill.awake) { Hill.hop(); if (g) Hill.tired(prog()); } const f = $('#fwrap'); f.classList.remove('hop'); void f.offsetWidth; f.classList.add('hop'); }

  // ---------- 위아래 칸 ----------
  function prog() { if (g.boss) return 1 - g.boss.hp / g.boss.max; const k = g.o.goal; if (!k) return (g.rows % 8) / 8; return Math.min(1, g.got[k.type] / k.n); }
  function drawGoal() {
    const k = g.o.goal, el = $('#goal'); let t = g.boss ? 'warm' : k ? k.type : 'row', n = g.boss ? g.boss.hp : k ? Math.max(0, k.n - g.got[k.type]) : g.rows; const key = t + n; if (el.dataset.k === key) return; const had = el.dataset.k; el.dataset.k = key;
    el.innerHTML = '<canvas></canvas><span></span>'; el.lastChild.textContent = n; const c = fit(el.firstChild, 26, 26); icon(c, t, 26); el.setAttribute('aria-label', '남은 목표 ' + n);
    if (had) { el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump'); }
  }
  function icon(c, t, s) {
    if (t === 'btn') return Art.button(c, s / 2, s / 2, s * .44); if (t === 'nest') return Art.nest(c, 0, 0, s, 0); if (t === 'ice') return c.drawImage(Art.ice(), 1, 1, s - 2, s - 2);
    if (t === 'star') return star(c, s / 2, s / 2, s * .48);
    const n = t === 'big' ? 2 : 1, f = [0, 1, 2]; const h = s * (n === 2 ? .38 : .5); for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) c.drawImage(Art.cell(f[(i + j) % 3], (j ? 8 : 0) | (j < 2 ? 2 : 0)), j * s / 3, (s - h * n) / 2 + i * h, s / 3 + .5, h);
    if (t === 'warm') { c.fillStyle = '#ff6a55'; c.beginPath(); c.moveTo(s * .5, s * .76); c.bezierCurveTo(s * .06, s * .42, s * .3, s * .12, s * .5, s * .36); c.bezierCurveTo(s * .7, s * .12, s * .94, s * .42, s * .5, s * .76); c.lineWidth = 2.5; c.strokeStyle = '#fff'; c.stroke(); c.fill(); }
  }
  function star(c, x, y, r) { c.save(); c.translate(x, y); for (const [k, col] of [[1, '#b26d08'], [.86, '#ffd84d']]) { c.fillStyle = col; c.beginPath(); for (let i = 0; i < 10; i++) { const q = (i % 2 ? .48 : 1) * r * k, a = i * Math.PI / 5; c.lineTo(Math.sin(a) * q, -Math.cos(a) * q); } c.lineJoin = 'round'; c.fill(); } c.restore(); }
  function mini(c, n, x, y, w, h, max) { const s = SHAPES[n], cs = s.c, cw = Math.max(...cs.map(q => q[0])) + 1, ch = Math.max(...cs.map(q => q[1])) + 1, k = Math.min(max, w / cw, h / ch); Art.piece(c, cs, masks(cs), s.f, x + (w - cw * k) / 2, y + (h - ch * k) / 2, k, g.faceCell(cs), 'calm'); }
  let sideKey = '';
  function drawSide() {
    if (!sheet || !g) return; const a = $('#cNext'), w = a.clientWidth, h = a.clientHeight; if (!w) return; let c = fit(a, w, h); mini(c, g.queue[0], 9, 8, w - 18, h * .54, cell * .5); c.globalAlpha = .8; mini(c, g.queue[1], 16, h * .66, w - 32, h * .27, cell * .3);
    const b = $('#cHold'); c = fit(b, b.clientWidth, b.clientHeight); if (g.hold) mini(c, g.hold, 13, 15, w - 26, h - 34, cell * .42); $('#bHold').classList.toggle('used', g.held);
  }
  // 친구를 덮는 이불. 실제로 만든 줄이 아래에서부터 쌓인다.
  function quiltOn(c, lines, w, h, up) { const n = Math.min(lines.length, Math.max(2, Math.round(h * up / (w / 8) / .8)), 6), rows = lines.slice(-n), rh = h * up / Math.max(1, n); if (!n || up <= 0) return; c.save(); c.beginPath(); const top = h * (1 - up); c.moveTo(w * .03, h * .97); c.lineTo(w * .07, top + rh * .5); c.quadraticCurveTo(w * .1, top + 2, w * .3, top + 3); c.quadraticCurveTo(w * .5, top - Math.min(12, h * .06), w * .7, top + 3); c.quadraticCurveTo(w * .9, top + 2, w * .93, top + rh * .5); c.lineTo(w * .97, h * .97); c.quadraticCurveTo(w * .5, h * 1.02, w * .03, h * .97); c.closePath(); c.save(); c.clip(); rows.forEach((l, i) => { const y = h - rh * (i + 1); l.forEach((f, x) => { const im = Art.cell(f, (l[x - 1] === f ? 8 : 0) | (l[x + 1] === f ? 2 : 0)); for (let k = 0; k < 4; k++) { const u = (x + k / 4) / 8, sag = Math.sin((u + .03) * Math.PI) * rh * .3 + Math.sin(u * 19 + i) * rh * .05 - rh * .12; c.drawImage(im, im.width * k / 4, 0, im.width / 4, im.height, u * w, y + sag, w / 32 + .7, rh + .8); } }); });
    for (const u of [.2, .43, .68, .86]) { const f = c.createLinearGradient(w * (u - .06), 0, w * (u + .06), 0); f.addColorStop(0, 'rgba(20,8,50,0)'); f.addColorStop(.45, 'rgba(20,8,50,.26)'); f.addColorStop(.6, 'rgba(255,255,255,.2)'); f.addColorStop(1, 'rgba(255,255,255,0)'); c.fillStyle = f; c.fillRect(w * (u - .06), top, w * .12, h); } const q = c.createLinearGradient(0, 0, w, 0); q.addColorStop(0, 'rgba(20,8,50,.4)'); q.addColorStop(.3, 'rgba(255,255,255,.12)'); q.addColorStop(.62, 'rgba(20,8,50,0)'); q.addColorStop(1, 'rgba(20,8,50,.45)'); c.fillStyle = q; c.fillRect(0, 0, w, h); c.restore(); c.lineWidth = 3; c.strokeStyle = '#fff3d6'; c.setLineDash([6, 5]); c.lineCap = 'round'; c.beginPath(); c.moveTo(w * .1, top + 8); c.quadraticCurveTo(w * .5, top - 2, w * .9, top + 8); c.stroke(); c.restore(); }
  const LAP = { boss_snow: .2, boss_star: .17, boss_lake: .36, boss_button: .36, boss_nest: .4, fr_button: .33 }, lap = () => LAP[(meta.boss ? 'boss_' : 'fr_') + meta.pal] || .4;
  function drawQuilt(force) { const q = $('#quilt'); if (!sheet || !q.clientWidth) return; q.style.height = lap() * 118 + '%'; const c = fit(q, q.clientWidth, q.clientHeight); quiltOn(c, meta.laid || [], q.clientWidth, q.clientHeight, Math.min(1, cover)); }
  let prevKey = '';

  // ---------- 그리기 ----------
  const E = { out: k => 1 - (1 - k) ** 3, back: k => 1 + 2.7 * (k - 1) ** 3 + 1.7 * (k - 1) ** 2, inout: k => k < .5 ? 4 * k * k * k : 1 - (-2 * k + 2) ** 3 / 2 };
  function rowMap() { // 누르는 동안 금실 줄이 납작해지고 위 줄은 따라 내려온다
    const y = [], h = []; let p = 0, k = null; if (g.state === 'squeeze') { p = Game.power(g.sq); k = E.out(p); } let bot = by + H * cell;
    for (let r = R - 1; r >= 0; r--) { let s = 1; if (k !== null && g.g[r][0] && g.g[r][0].bank) s = 1 - .5 * k + (p >= 1 ? Math.sin(T * 9) * .02 : 0); h[r] = cell * s; bot -= h[r]; y[r] = bot; } return { y, h, p };
  }
  function ripple(x, y) { let d = 0; for (const q of rip) { const e = T - q.t; if (e < 0) continue; d += q.a * Math.exp(-6 * e) * Math.cos(18 * e) * Math.exp(-(Math.abs(x - q.x) + Math.abs(y - q.y) * .7) / 2.6); } return d; }
  function draw() {
    const c = g2; c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, vw, vh); const [ox, oy] = FX.off; c.save(); c.translate(ox, oy);
    const m = rowMap(), hi = g.height(), t = T; { const e = T - punch.t, z = 1 + (FX.calm ? 0 : m.p * .035 + (e < .5 ? punch.a * Math.exp(-9 * e) * Math.cos(e * 24) : 0)); if (z !== 1) { const X = bx + cell * 4, Y = punch.y || by + cell * H; c.translate(X, Y); c.scale(z, z); c.translate(-X, -Y); if (m.p >= .8 && !FX.calm) c.translate(Math.sin(T * 90) * 1.3, Math.cos(T * 77) * 1.1); } } c.save(); c.beginPath(); c.roundRect(bx - 2, by - 2, cell * W + 4, cell * H + 4, 12); c.clip();
    let k0 = 1; if (rel) { const e = (T - rel.t); if (e > rel.d * 2) rel = null; else k0 = 1 + rel.a * Math.exp(-8 * e) * Math.sin(e * 26); }
    if (k0 !== 1) { const b = by + H * cell; c.translate(0, b); c.scale(1, k0); c.translate(0, -b); }
    const p = g.cur;
    // 놓일 자리: 박음질 점선
    if (p && g.state === 'play' && !aim) { const gy = g.ghost(); if (gy > p.y) { c.save(); c.globalAlpha = .26; p.cells.forEach(([a, b], i) => c.drawImage(Art.cell(p.f, p.m[i]), cx(p.x + a), cyRow(gy + b), cell + .5, cell + .5)); c.globalAlpha = .95; c.strokeStyle = Art.THREAD[p.f]; c.lineWidth = 2.6; c.setLineDash([6, 5]); c.lineCap = 'round'; p.cells.forEach(([a, b], i) => { const X = cx(p.x + a), Y = cyRow(gy + b), n = p.m[i]; c.beginPath(); if (!(n & 1)) { c.moveTo(X + 3, Y + 2); c.lineTo(X + cell - 3, Y + 2); } if (!(n & 4)) { c.moveTo(X + 3, Y + cell - 2); c.lineTo(X + cell - 3, Y + cell - 2); } if (!(n & 8)) { c.moveTo(X + 2, Y + 3); c.lineTo(X + 2, Y + cell - 3); } if (!(n & 2)) { c.moveTo(X + cell - 2, Y + 3); c.lineTo(X + cell - 2, Y + cell - 3); } c.stroke(); }); c.restore(); } }
    const faces = [];
    for (let r = 0; r < R; r++) for (let x = 0; x < W; x++) { const q = g.g[r][x]; if (!q) continue; let X = cx(x), Y = m.y[r], w = cell, h = m.h[r]; if (g.state === 'squeeze' && q.bank) { const o = m.p * 5; X = bx + (x - 4) * cell * (1 + o * .004) + 4 * cell; w = cell * 1.02; }
      const sq = squash.get(q.id); if (sq) { const e = T - sq.t; if (e > .5) squash.delete(q.id); else { const z = 1 - sq.a * Math.exp(-11 * e) * Math.cos(24 * e); Y = sq.b - (sq.b - Y) * z; h *= z; const wx = 1 + (1 - z) * .45; X = sq.cx + (X - sq.cx) * wx; w *= wx; } }
      const dk = x + ',' + r, dr = drops.get(dk); if (dr) { const e = (T - dr.t) / dr.d; if (e >= 1) drops.delete(dk); else Y -= dr.n * cell * (e < .75 ? 1 - (e / .75) ** 2 : -.0 + .06 * Math.sin((e - .75) / .25 * Math.PI)); }
      const po = pops.get(q.id); let z = 1; if (po) { const e = (T - po) / .3; if (e < 0) continue; if (e >= 1) pops.delete(q.id); else z = E.back(e); }
      Y += ripple(x, r); if (z !== 1) { X += w * (1 - z) / 2; Y += h * (1 - z) / 2; w *= z; h *= z; }
      if (q.sp === 'nest') { Art.nest(c, X, Y, cell, t + x); continue; } if (q.sp === 'ice') { c.drawImage(Art.ice(), X, Y, w, h); continue; }
      c.drawImage(Art.cell(q.f, q.m), X, Y, w + .6, h + .6); if (q.sp === 'btn') Art.button(c, X + w / 2, Y + h / 2, cell * .34 * (1 + Math.sin(t * 4 + x) * .03)); else if (q.sp === 'star') star(c, X + w / 2, Y + h / 2, cell * .4 * (1 + Math.sin(t * 5 + x) * .05)); else if (q.gift) Art.gift(c, q.gift, X, Y, cell, t); else if (q.face) faces.push([q, X, Y, w, h]); }
    // 금실 줄
    for (let r = 0; r < R; r++) if (g.g[r][0] && g.g[r][0].bank && !drops.size) { const Y = m.y[r], h = m.h[r], e = Math.min(1, (T - (bankT[r] || 0)) / .26), L = cell * W * E.out(e); c.save(); c.globalCompositeOperation = 'lighter'; const u = ((t * .7 + r * .13) % 1.8) / 1.0, q = c.createLinearGradient(bx, 0, bx + cell * W, 0); [[-.2, 0], [0, .42], [.2, 0]].forEach(([o, a]) => q.addColorStop(Math.max(0, Math.min(1, u + o)), `rgba(255,214,110,${a})`)); c.fillStyle = q; c.fillRect(bx, Y, cell * W, h); c.restore(); c.save(); c.lineCap = 'round'; c.setLineDash([9, 7]); c.lineDashOffset = -t * (g.state === 'squeeze' ? 60 : 10); c.beginPath(); c.moveTo(bx + 4, Y + 3); c.lineTo(bx + 4 + L - 8, Y + 3); c.moveTo(bx + 4, Y + h - 3); c.lineTo(bx + 4 + L - 8, Y + h - 3); c.strokeStyle = 'rgba(120,58,0,.75)'; c.lineWidth = 6.5; c.stroke(); c.strokeStyle = '#ffdc5e'; c.lineWidth = 3.6; c.stroke(); c.restore(); }
    for (const [q, X, Y, w, h] of faces) { const z = g.state === 'squeeze' && q.bank, e = T - (slept.get(q.id) ?? -9); if (!z && e > 1.5) continue; c.save(); c.globalAlpha = z ? 1 : Math.min(1, (1.5 - e) * 2); c.translate(X, Y); c.scale(w / cell, h / cell); Art.face(c, (q.fo || 0) * cell, 0, cell, z || e < .12 ? 'hit' : 'sleep'); c.restore(); }
    // 솜이 갈 빈칸을 미리 밝힌다
    if (seen.length && (g.state === 'play' || g.state === 'squeeze')) { c.save(); c.lineCap = 'round'; const a = .55 + .35 * Math.sin(t * 5); for (const [x, y] of seen) { const X = cx(x), Y = m.y[y]; c.globalAlpha = a * .5; c.fillStyle = '#fff1cf'; c.fillRect(X + 4, Y + 4, cell - 8, m.h[y] - 8); c.globalAlpha = a; c.strokeStyle = '#ffe9a8'; c.lineWidth = 3; c.setLineDash([7, 6]); c.lineDashOffset = -t * 14; c.beginPath(); c.roundRect(X + 4, Y + 4, cell - 8, m.h[y] - 8, 10); c.stroke(); } c.restore(); }
    if (g.dark) { const q = c.createLinearGradient(0, by + cell * 8.5, 0, by + cell * 11); q.addColorStop(0, 'rgba(8,4,28,0)'); q.addColorStop(1, 'rgba(8,4,28,.86)'); c.fillStyle = q; c.fillRect(bx, by + cell * 8.5, cell * W, cell * 3.5); }
    if (p && g.state === 'play' && !aim && !g.fever) drawDye(c, p);
    if (p) drawCur(c, p);
    // 떨어진 자리에 남는 빛줄기
    for (let i = trail.length - 1; i >= 0; i--) { const q = trail[i], e = (T - q.t) / .2; if (e >= 1) { trail.splice(i, 1); continue; } c.save(); c.globalCompositeOperation = 'lighter'; const u = c.createLinearGradient(0, q.y0, 0, q.y1); u.addColorStop(0, 'rgba(255,240,200,0)'); u.addColorStop(1, `rgba(255,240,200,${.5 * (1 - e)})`); c.fillStyle = u; const w = q.w * (1 - e * .6); c.fillRect(q.x + (q.w - w) / 2, q.y0, w, q.y1 - q.y0); c.restore(); }
    // 바늘이 줄을 꿰매며 지나간다
    for (let r = 0; r < R; r++) { const e = (T - (bankT[r] || -9)) / .3; if (e < 0 || e > 1.15 || !g.g[r][0] || !g.g[r][0].bank) continue; const X = bx + cell * W * Math.min(1, E.out(e)), Y = m.y[r] + m.h[r] / 2 + Math.sin(e * 34) * cell * .3; c.save(); c.translate(X, Y); c.rotate(Math.cos(e * 34) * .5); c.strokeStyle = '#ffdc5e'; c.lineWidth = 3; c.lineCap = 'round'; c.beginPath(); c.moveTo(-cell * .5, 0); c.quadraticCurveTo(-cell * 1.1, Math.sin(e * 34 - 1) * 14, -cell * 1.7, 0); c.stroke(); const u = c.createLinearGradient(0, -4, 0, 4); u.addColorStop(0, '#fff'); u.addColorStop(1, '#8fa0c8'); c.fillStyle = u; c.strokeStyle = '#2a2350'; c.lineWidth = 1.5; c.beginPath(); c.moveTo(cell * .75, 0); c.lineTo(-cell * .4, -4.5); c.quadraticCurveTo(-cell * .62, 0, -cell * .4, 4.5); c.closePath(); c.fill(); c.stroke(); c.fillStyle = '#2a2350'; c.fillRect(-cell * .4, -1.2, cell * .16, 2.4); c.restore(); }
    // 터지는 순간의 빛
    { const e = (T - burst.t) / .42; if (e >= 0 && e < 1 && !FX.calm) { c.save(); c.globalCompositeOperation = 'lighter'; const X = bx + cell * 4, k = 1 - e; if (e < .28) { c.globalAlpha = (1 - e / .28) * (.22 + burst.n * .1); c.fillStyle = '#fff3cf'; c.fillRect(bx, burst.y - cell * burst.n * .5 - 6, cell * W, cell * burst.n + 12); } if (burst.n > 2) { c.translate(X, burst.y); c.rotate(e * .5); for (let i = 0; i < 14; i++) { c.rotate(Math.PI / 7); c.globalAlpha = k * .3; c.fillStyle = i % 2 ? '#ffe27a' : '#fff'; c.beginPath(); c.moveTo(0, 0); c.lineTo(cell * 9 * E.out(e), -cell * .55); c.lineTo(cell * 9 * E.out(e), cell * .55); c.fill(); } } c.restore(); } }
    c.restore(); drawBlooms(c); drawGhosts(c);
    for (const f of puffs) { const e = (T - f.t) / .28; if (e < 0) continue; const k = Math.min(1, e), l = e > 1 ? Math.min(1, (T - f.t - .28) / .09) : 0, X = f.x0 + (f.x1 - f.x0) * k, Y = f.y0 + (f.y1 - f.y0) * k - Math.sin(k * Math.PI) * cell * 2.2; c.save(); c.translate(X, Y); c.scale(1 + .3 * Math.sin(l * Math.PI), 1 - .35 * Math.sin(l * Math.PI)); Art.cotton(c, 0, 0, cell * .4, (1 - k) * 4 * f.s); c.restore(); }
    for (const f of fly) { if (T < f.t) continue; strip(c, f, Math.min(1, (T - f.t) / f.d)); }
    FX.draw(c); c.restore();
  }
  function strip(c, f, k) { const e = E.inout(k), s = (.42 - .16 * e) * Math.min(1, k * 6 + .3), X = f.x0 + (f.x1 - f.x0) * e, Y = f.y0 + (f.y1 - f.y0) * e - Math.sin(e * Math.PI) * 46, w = cell * W * s, h = cell * (.62 + .2 * Math.sin(Math.min(1, k * 5) * Math.PI)) * s; c.save(); c.translate(X, Y); c.rotate(Math.sin(k * 9) * .12 * (1 - k)); f.l.forEach((q, i) => { const wob = Math.sin(k * 14 + i * .8) * 7 * s * (1 - k * .5); c.drawImage(Art.cell(q, (i ? 8 : 0) | (i < 7 ? 2 : 0)), -w / 2 + i * w / 8, -h / 2 + wob, w / 8 + .8, h); }); c.restore(); }
  // 눈은 갈 곳을 본다. 빈틈 없이 들어맞으면 커지고, 아래에 구멍이 생기면 반쯤 감긴다
  let look = 0; function judge(p) { const k = p.id + ',' + p.x + ',' + p.r + ',' + g.pieces; if (k === fitKey) return; fitKey = k; const y = g.ghost(), own = new Set(p.cells.map(([a, b]) => (p.x + a) + ',' + (y + b))); let hole = 0, touch = 0, n = 0; for (const [a, b] of p.cells) { const X = p.x + a, Y = y + b; for (const [u, v] of [[0, 1], [-1, 0], [1, 0]]) { if (own.has((X + u) + ',' + (Y + v))) continue; const f = X + u < 0 || X + u >= W || Y + v >= R || g.g[Y + v][X + u]; n++; if (f) touch++; else if (v) hole++; } } eye = hole ? 'bad' : touch / n > .74 ? 'good' : 'calm'; }
  function drawCur(c, p) { judge(p); look += ((p.x - vis.x) * 3 - look) * .2;
    const w = Math.max(...p.cells.map(q => q[0])) + 1, h = Math.max(...p.cells.map(q => q[1])) + 1; const X = bx + (vis.x + w / 2) * cell, Y = by + (vis.y - TOP + h / 2) * cell; c.save(); let sx = vis.sx, sy = vis.sy; const e = (T - vis.born) / .16; if (e < 1) { const z = .55 + .45 * E.back(Math.max(0, e)); sx *= z; sy *= z; }
    const pu = T - vis.pushT; if (pu < .16) sx *= 1 - .08 * Math.sin(pu / .16 * Math.PI); c.translate(X + (pu < .16 ? vis.pushD * 3 * Math.sin(pu / .16 * Math.PI) : 0), Y); c.rotate(vis.a); c.scale(sx, sy); c.shadowColor = 'rgba(6,2,30,.45)'; c.shadowBlur = 0;
    if (g.lockT > 0) { const k = g.lockT / g.o.grace; c.globalAlpha = 1 - .12 * Math.sin(k * 14); } Art.piece(c, p.cells, p.m, p.f, -w * cell / 2, -h * cell / 2, cell, p.face, drag && drag.soft ? 'fall' : eye === 'bad' && p.y < TOP + 3 ? 'calm' : eye, (T * .7) % 3 < .1, look); if (p.gift) { const [a, b] = p.giC || p.cells[p.gi]; Art.gift(c, p.gift, (a - w / 2) * cell, (b - h / 2) * cell, cell, T); } c.restore();
  }

  // ---------- 일어난 일 ----------
  const mid = (rows) => rows.reduce((a, y) => a + cyRow(y) + cell / 2, 0) / rows.length;
  function on(e) {
    switch (e.t) {
      case 'spawn': if (buf.length) { const b = buf; buf = []; setTimeout(() => b.forEach(f => g && g.playing && f()), 0); } vis.born = T; vis.a = 0; vis.sx = vis.sy = 1; if (g.cur) { vis.x = g.cur.x; vis.y = g.cur.y; } if (drag && drag.on) { drag.sx = drag.x; drag.cx0 = g.cur ? g.cur.x : 0; drag.noSoft = true; } drawSide(); break;
      case 'move': S.move(); vis.sx = 1.05; idle = 0; break;
      case 'rotate': S.rotate(); vis.a = -Math.PI / 2; vis.spin = T; learn('turn'); idle = 0; break;
      case 'bump': S.bump(); vis.pushT = T; vis.pushD = e.dx || 0; break;
      case 'hold': S.hold(); learn('hold'); drawSide(); break; case 'nohold': S.no(); break;
      case 'undo': S.hold(); prevKey = ''; drawSide(); break;
      case 'lock': { if (!e.cells.length) break; meta.hi = Math.max(...e.cells.map(q => R - q[1])); meta.dropX = e.cells.reduce((a, q) => a + q[0], 0) / e.cells.length; const P = e.power, b = Math.max(...e.cells.map(q => q[1])), x0 = e.cells.reduce((a, q) => a + q[0], 0) / e.cells.length; const id = g.g[e.cells[0][1]][e.cells[0][0]]?.id; if (id) slept.set(id, T); if (id) squash.set(id, { t: T, a: P > 2 ? Math.min(.3, .17 + P * .012) : .15, b: cyRow(b + 1), cx: cx(x0 + .5) }); rip.push({ t: T, x: x0, y: b, a: Math.min(9, 2.5 + P * .55) }); while (rip.length > 12) rip.shift(); S.lock(P); buzz(P > 2 ? 14 : 7); FX.fluff(cx(x0 + .5), cyRow(b + 1) - 4, P > 2 ? 9 : 4, P > 2 ? 190 : 90, '#fffaf0', 20); if (P > 2) { FX.shake(Math.min(3, P * .3)); learn('drop'); } undoT = T;
        if (P > 4) { const lo = Math.min(...e.cells.map(q => q[1])), xs = e.cells.map(q => q[0]), a = Math.min(...xs), w = Math.max(...xs) - a + 1; trail.push({ t: T, x: cx(a), w: w * cell, y0: Math.max(by, cyRow(lo) - (P - 3) * cell), y1: cyRow(b + 1) }); punch = { t: T, a: .008 + Math.min(10, P) * .0012, y: cyRow(b + 1) }; FX.threads(cx(x0 + .5), cyRow(b + 1) - 4, 3, Art.THREAD[e.f]); }
        // 빈틈 없이 맞춰 넣으면 '착!', 이어질수록 소리가 올라간다
        if (e.cells.length > 1) { if (eye === 'good') { snug++; S.snug(snug); if (snug === 5) tech('snug'); FX.stars(cx(x0 + .5), cyRow(b) + cell / 2, 5 + Math.min(7, snug), 190); if (snug > 1) FX.text(Math.max(bx + 60, Math.min(bx + cell * W - 60, cx(x0 + .5))), cyRow(b) - cell * .7, '착! ' + snug, 22 + Math.min(12, snug * 2), '#9ff0e0', .7); } else if (eye === 'bad') snug = 0; } break; }
      case 'bank': { const n = e.n, y = R - n; bankT[y] = T; S.count(n); blooms.push({ t: T, x: bx + cell * 4, y: cyRow(e.y) + cell / 2, n: 1, f: 1 }); FX.text(bx + cell * 4, by + cell * 4.6, String(n), 58 + Math.min(40, n * 6), '#ffe27a', .7); FX.threads(bx + cell * 4, cyRow(e.y) + cell / 2, 8); buzz(15); punch = { t: T, a: .02 + n * .004, y: by + cell * H }; break; }
      case 'press': S.press(); $('#bHug').classList.add('down'); Snd.duck(.3); break;
      case 'fever': S.fever(); buzz([20, 30, 20]); app.classList.add('fever'); $('#bHug').classList.add('go'); Snd.tempo(1.14); FX.text(vw / 2, by + cell * 3, '꼬옥 타임!', Math.min(58, vw * .14), '#ffe27a', 1.3); FX.stars(vw / 2, by + cell * 4, 30, 560); punch = { t: T, a: .08, y: by + cell * 6 }; learn('skill'); break;
      case 'feverEnd': S.hush(); app.classList.remove('fever'); $('#bHug').classList.remove('go'); Snd.tempo(tp()); break;
      case 'wrap': S.wrap(); break; case 'blast': blastFx(e); break;
      case 'noSqueeze': S.no(); break;
      case 'squeeze': squeeze(e); break;
      case 'cotton': { const y0 = Math.min(by + H * cell - cell * .5, mid(e.from || [R - 1])); seen = []; FX.fluff(bx + cell * 4, y0, 14, 340); S.cotton(e.cells.length); e.cells.forEach(([x, y], i) => { const q = g.g[y][x], t = T + .1 + i * .06, X = cx(x + .5), Y = cyRow(y) + cell / 2; if (!q) return; pops.set(q.id, t + .34); if (FX.calm) return; puffs.push({ t, x0: bx + cell * (2 + i * 1.3 % 5), y0, x1: X, y1: Y, s: i % 2 ? -1 : 1, i, done: 0 }); }); break; }
      case 'fall': { const mx = Math.max(...e.list.map(q => q.d)); e.list.forEach(q => drops.set(q.x + ',' + q.y, { t: T, n: q.d, d: .13 + .025 * Math.min(8, q.d) })); if (mx) setTimeout(() => S.lock(1), 140); break; }
      case 'btn': S.btn(); FX.buttons(cx(e.x + .5), cyRow(e.y) + cell / 2, 5); break; case 'ice': S.ice(); FX.chips(cx(e.x + .5), cyRow(e.y) + cell / 2, 9, '#c9f1ff'); break;
      case 'nest': S.nest(); FX.stars(cx(e.x + .5), cyRow(e.y) + cell / 2, 12); FX.text(cx(Math.max(1, Math.min(7, e.x + .5))), cyRow(e.y) - 10, '짹!', 32, '#ffe27a'); break;
      case 'stars': S.ready(); FX.stars(bx + cell * 4, mid(e.rows), 26, 420); break;
      case 'ready': S.ready(); { const r = $('#bHug').getBoundingClientRect(); FX.stars(r.left + r.width / 2, r.top + r.height / 2, 18, 260); } break;
      case 'noSkill': S.no(); break;
      case 'skill': skillFx(e); break;
      case 'attack': S.attack(); bossSay(e); break;
      case 'foil': FX.text(vw / 2, by + 20, '하암…', 30, '#cfe3ff'); break;
      case 'wind': S.wind(); FX.fluff(e.dx > 0 ? bx : bx + cell * W, by + 80, 6, 220, '#dff1ff'); break;
      case 'rescue': S.rescue(); buzz([15, 30, 15]); FX.text(vw / 2, by + cell * 4, '친구가 도와줬어!', Math.min(34, vw * .078), '#ffe27a', 1.4); break;
      case 'sweep': e.cells.forEach(q => { if (Math.random() < .5) FX.chips(cx(q.x + .5), cyRow(q.y) + cell / 2, 1, Art.THREAD[q.f]); }); FX.fluff(vw / 2, by + cell * 10, 26, 400); drawSide(); break;
      case 'win': $('#himg').src = hero('cheer'); endT = T + 1.15; meta.won = true; break;
      case 'over': endT = T + 1; S.over(); break;
    }
  }
  let undoT = -9, punch = { t: -9, a: 0, y: 0 }, burst = { t: -9, n: 0, y: 0 }, trail = [], snug = 0, tick = 0;
  let ghosts = [], blooms = [], lastG = '';
  const KNUM = ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열', '열한', '열두'];
  // 터질 칸을 잠깐 남겨 두었다가 놓은 자리에서 양옆으로 차례차례 터뜨린다
  function squeeze(e) {
    techs(e);
    const n = e.n, y = mid(e.rows), big = e.perfect, x0 = meta.dropX === undefined ? 3.5 : meta.dropX, hush = n === 4 && !big && !FX.calm ? .29 : 0, step = big || hush ? .012 : .026; if (n > 1) learn('big');
    S.hush(); $('#bHug').classList.remove('down', 'go'); app.classList.remove('fever'); Snd.duck(1); if (big) { S.release(n, true, 1); learn('hug'); Snd.tempo(tp()); } else setTimeout(() => S.clear(n, Math.max(1, (e.combo || 1) + (e.chain - 1) * 2)), hush * 1e3);
    const rows = e.rows.slice().sort((a, b) => b - a), end = {}; rows.forEach((ry, i) => { const dl = big ? .05 + i * .085 : hush ? .3 : .06 + i * .045; let far = 0; for (let x = 0; x < W; x++) { const f = e.lines[e.rows.indexOf(ry)][x], t = T + dl + Math.abs(x - x0) * step; far = Math.max(far, t); ghosts.push({ x, y: ry, f, t, i, n, x0, hush, t0: T, my: y, snd: !big && !i || (big && x === 3) }); } end[ry] = far; blooms.push({ t: T + dl, y: cyRow(ry) + cell / 2, x: cx(x0 + .5), n: big ? 2 : hush ? .2 : n, soft: big || hush ? .45 : 1, f: e.lines[e.rows.indexOf(ry)][3] }); });
    const r = bear() ? (q => ({ left: q.x, width: 0, top: q.y, height: 0 }))(Hill.face()) : $('#fwrap').getBoundingClientRect(); rows.forEach((ry, i) => fly.push({ l: e.lines[e.rows.indexOf(ry)], x0: bx + cell * 4, y0: cyRow(ry) + cell / 2, x1: r.left + r.width / 2, y1: r.top + r.height * .7, t: end[ry] + .1 + i * .02, d: .46 }));
    const q = Math.min(4, n); stop = FX.calm ? .03 : [0, .04, .06, .09, .14][q]; const thump = () => FX.shake(big ? 8 : [0, 0, 3, 5, 8][q]); hush ? setTimeout(() => { thump(); buzz([30, 60, 30]); if (hill4()) S.yawn(); }, 430) : thump(); punch = { t: T, a: big ? .11 : [0, .018, .035, .06, .1][q], y }; rel = { t: T, a: [0, .02, .045, .075, .11][q], d: .3 }; burst = { t: T + (hush ? .3 : 0), n: big ? n : n > 3 ? 4 : 0, y }; buzz(n > 3 ? [30, 60, 30] : n > 1 ? 22 : 12);
    const pomp = () => { if (!g) return; if (n > 3 || big) { FX.buttons(bx + cell * 4, y, 18); FX.stars(bx + cell * 4, y, 26, 520); FX.ring(bx + cell * 4, y, cell * 6, '#ffe9a8', .5); } else if (n > 1) FX.ring(bx + cell * 4, y, cell * (2 + n)); }; hush ? setTimeout(pomp, 430) : pomp();
    const ty = Math.max(by + cell * 2, Math.min(by + cell * 8, y - cell * .4)), X = bx + cell * 4; if (big) FX.text(X, ty, (KNUM[n] || n) + ' 줄' + (n > 3 ? '!!' : '!'), Math.min(vw * .19, 74), '#ffe27a', 1.2);
    const ww = Math.min(cell * W * .8, cell * [0, 2.4, 3.1, 4, 5.4][q] * (1 + Math.min(4, (e.combo || 1) - 1) * .07)), top = by + cell * (H - g.height()), wy = Math.max(by + cell * 1.6 + ww * .5, Math.min(y, top) - ww * .6 - cell * .3); if (!big) setTimeout(() => { if (g) FX.word('폭퐁펑뻥'[q - 1], X, wy, ww, [0, .62, .8, .95, 1.25][q]); }, hush ? 460 : 110);
    const cb = e.chain > 1 ? `이어서 팡 ×${e.chain}` : e.combo > 1 ? `${e.combo}번 연속!` : ''; const yy = Math.min(by + cell * (H - .5), y + cell * .4); if (cb) FX.text(X, big ? ty + 60 : yy, cb, 24 + Math.min(16, (e.combo || 0) * 2 + e.chain * 2), '#9ff0e0', .85); FX.text(X, big ? ty + 104 : yy + (cb ? 34 : 0), '+' + e.pts, n > 1 ? 26 : 22, '#ffd9cf', .8);
    $('#himg').src = hero('cheer'); clearTimeout(meta.ht); meta.ht = setTimeout(() => { $('#himg').src = hero(g && g.height() > 8 ? 'worry' : 'idle'); }, n > 1 ? 1300 : 700); drawGoal(); $('#fwrap').classList.toggle('shiver', false);
    if (!meta.stage) { const lv = Math.floor(g.rows / 10); if (lv !== (meta.lv || 0)) { meta.lv = lv; const w = KKW[(meta.v + lv) % 5]; setTimeout(() => { if (!g) return; sky(w.id); meta.pal = w.id; setMood('cold'); layout(); FX.text(vw / 2, by + cell * 2, `${lv + 1}단계 · ${w.name}`, Math.min(30, vw * .07), '#ffe27a', 1.5); if (g.interval() > .3) FX.text(vw / 2, by + cell * 3, '조금 빨라져요!', Math.min(25, vw * .06), '#fff', 1.5); if (!g.fever && !(meta.race && meta.left < 10)) Snd.tempo(tp()); S.ready(); Snd.music(w.music); }, 700); } }
  }
  // 네 줄을 터뜨리면 풍경 속 대장이 잠깐 눈을 뜬다. 대장을 만나기 전에는 들썩이기만 한다
  function hill4() { if (!app.classList.contains('hill') || bear()) return false; if (save.at < KKW.findIndex(w => w.id === land) * 8 + 8) { Hill.hop(); return true; } app.classList.add('peek'); Hill.peek(bearY(), () => app.classList.remove('peek')); return true; }
  function blastFx(e) {
    techs(e);
    const X = cx(e.x + .5), Y = cyRow(e.y) + cell / 2; setTimeout(() => { S.blast(e.k); FX.shake(e.k === 'b' ? 6 : 4); buzz(25); }, 60);
    if (e.k === 'b') { FX.ring(X, Y, cell * 2.4, '#fff', .4); FX.fluff(X, Y, 26, 420); } else if (e.k === 'r') blooms.push({ t: T + .05, x: X, y: Y, v: 1, n: 3, f: 1 });
    e.cells.forEach(q => { const d = Math.hypot(q.x - e.x, q.y - e.y); ghosts.push({ x: q.x, y: q.y, f: q.f, t: T + .1 + d * (e.k === 'w' ? .03 : .025), n: 2, x0: e.x, i: 1, from: e.k === 'w' ? [X, Y] : null }); });
    FX.text(Math.max(bx + 80, Math.min(bx + cell * W - 80, X)), Math.max(by + 30, Y - cell), { b: '솜폭탄!', r: '로켓!', w: '무지개!' }[e.k], 34, { b: '#fff', r: '#ffe27a', w: '#ffb3e6' }[e.k], .9);
  }
  function drawGhosts(c) {
    for (let i = ghosts.length - 1; i >= 0; i--) {
      const q = ghosts[i], e = T - q.t; let M = cx(q.x) + cell / 2, N = cyRow(q.y) + cell / 2, up = 1;
      if (e > 0) { ghosts.splice(i, 1); FX.burst(M, N, cell, q.f, q.n > 4 ? 2 : [0, 3, 4, 4, 3][q.n], [0, 1, 1.12, 1.25, 1.45][Math.min(4, q.n)], (q.x - q.x0) / 4 || 0); if (q.snd) S.pop(Math.round(Math.abs(q.x - 3.5) * 2) + 2, Math.min(8, (g.combo || 0))); continue; }
      // 네 줄은 가운데로 모여 숨을 죽인다
      if (q.hush) { const k = Math.max(0, Math.min(1, (T - q.t0) / .2)), z = 1 - .2 * E.out(k); M = bx + cell * 4 + (M - bx - cell * 4) * z; N = q.my + (N - q.my) * z; up = z; }
      const u = Math.max(0, Math.min(1, 1 + e / .1)); up *= 1 + .14 * u;
      c.save(); if (q.from && e > -.12) { c.globalCompositeOperation = 'lighter'; c.strokeStyle = Art.COL[q.f]; c.lineWidth = 5; c.lineCap = 'round'; c.beginPath(); c.moveTo(q.from[0], q.from[1]); c.quadraticCurveTo((q.from[0] + M) / 2, (q.from[1] + N) / 2 - 30, M, N); c.stroke(); c.globalCompositeOperation = 'source-over'; }
      c.translate(M, N); c.scale(up, up); const s = cell, im = Art.cell(q.f, 0);
      // 솔기가 벌어지며 솜이 비집고 나온다
      if (u > 0) { const o = s * .17 * u, w = im.width, h = im.height; FX.cot(c, q.x, -s * .2, 0, s * .75 * u); FX.cot(c, (q.x + 4) % 9, s * .2, 0, s * .75 * u); c.drawImage(im, 0, 0, w, h / 2, -s / 2, -s / 2 - o, s, s / 2); c.drawImage(im, 0, h / 2, w, h / 2, -s / 2, o, s, s / 2); }
      else c.drawImage(im, -s / 2, -s / 2, s, s);
      c.globalCompositeOperation = 'lighter'; c.globalAlpha = q.n > 4 ? .25 : .16 + .3 * u; c.fillStyle = '#fff0cc'; c.beginPath(); c.roundRect(-s * .46, -s * .46, s * .92, s * .92, s * .22); c.fill(); c.restore();
    }
  }
  // 놓기 전에, 채워질 줄이 조각 색으로 물들고 바느질이 달린다
  let dyeK = '', dyeT = 0;
  function drawDye(c, p) {
    const gy = g.ghost(), own = new Set(p.cells.map(([a, b]) => (p.x + a) + ',' + (gy + b))), rows = [...new Set(p.cells.map(q => gy + q[1]))].filter(y => { if (y < 0) return false; for (let x = 0; x < W; x++) { const q = g.g[y][x]; if (!own.has(x + ',' + y) && (!q || q.sp === 'nest')) return false; } return true; }), k = rows.join() + p.f;
    if (k !== dyeK) { dyeK = k; dyeT = T; } if (!rows.length) return; const a = Math.min(1, (T - dyeT) / .09);
    for (const y of rows) { const Y = cyRow(y); c.save(); c.globalAlpha = .8 * a; for (let x = 0; x < W; x++) if (!own.has(x + ',' + y) && !g.g[y][x].sp && !g.g[y][x].gift) c.drawImage(Art.cell(p.f, g.g[y][x].m), cx(x), Y, cell + .5, cell + .5); c.globalAlpha = a; c.strokeStyle = '#fff6d7'; c.lineWidth = 3; c.lineCap = 'round'; c.setLineDash([9, 7]); c.lineDashOffset = -T * 40; c.beginPath(); c.roundRect(bx + 3, Y + 3, cell * W - 6, cell - 6, 9); c.stroke(); c.restore(); }
  }
  function drawBlooms(c) {
    for (let i = blooms.length - 1; i >= 0; i--) { const q = blooms[i], e = (T - q.t) / (.26 + q.n * .05); if (e < 0) continue; if (e >= 1) { blooms.splice(i, 1); continue; } if (FX.calm) continue; const L = (q.v ? vh : vw) * E.out(Math.min(1, e * 2.2)), h = cell * (1.15 + q.n * .22) * (1 - e) ** 1.2; c.save(); c.translate(q.x, q.y); if (q.v) c.rotate(Math.PI / 2); c.globalCompositeOperation = 'lighter'; const u = c.createLinearGradient(-L, 0, L, 0), col = Art.COL[q.f] || '#ffd84d'; u.addColorStop(0, 'rgba(0,0,0,0)'); u.addColorStop(.25, col); u.addColorStop(.5, '#fff'); u.addColorStop(.75, col); u.addColorStop(1, 'rgba(0,0,0,0)'); const so = q.soft || 1; c.globalAlpha = Math.min(1, (1 - e) * 1.3) * so; c.fillStyle = u; c.fillRect(-L, -h / 2, L * 2, h); c.globalAlpha = (1 - e) * so; c.fillStyle = '#fff'; c.fillRect(-L * .85, -h * .16, L * 1.7, h * .32); c.restore(); }
  }
  function skillFx(e) { const h = e.h; S.skill(h); learn('skill'); aim = null; $('#himg').src = hero('skill'); clearTimeout(meta.ht); meta.ht = setTimeout(() => $('#himg').src = hero('idle'), 1300); show = { t: T, h, x: e.x, y: e.y }; buzz(18); heroFly(h, e);
    if (h === 'sheep') e.cells.forEach(([x, y], i) => { const q = g.g[y][x]; if (q) pops.set(q.id, T + .25 + i * .08); setTimeout(() => FX.fluff(cx(x + .5), cyRow(y) + cell / 2, 8, 150), 250 + i * 80); });
    if (h === 'heron') { stop = .09; e.cells.forEach(q => FX.chips(cx(q.x + .5), cyRow(q.y) + cell / 2, 4, Art.DARK[q.f])); FX.threads(cx(e.x + .5), cyRow(e.y) + cell / 2, 14, '#fff'); FX.shake(4); }
    if (h === 'dragon') { FX.fluff(cx(e.x + 1.5), cyRow(R - 2), 22, 260, '#eef6ff', 60); FX.shake(6); rip.push({ t: T, x: e.x + 1, y: R - 1, a: 9 }); }
    if (h === 'cat') { FX.threads(vw / 2, by + cell * 2, 18, '#ff4fa3'); prevKey = ''; } drawSide(); }
  let show = null;
  function heroFly(h, e) { const d = document.createElement('img'); d.className = 'hs'; d.src = hero('skill'); const s = cell * 4.4; d.style.cssText = `height:${s}px;left:${h === 'heron' || h === 'dragon' ? Math.max(0, Math.min(vw - s, cx(e.x || 0) - s * .3)) : vw / 2 - s / 2}px;top:${h === 'heron' ? cyRow(e.y) - s * .8 : by + cell * 3}px;z-index:6`; app.append(d);
    const K = { sheep: [['translateY(-60px) scale(.5)', 0], ['scale(1.15,.9)', .3], ['scale(1)', .6], ['translateY(-30px) scale(.8)', 1, 0]], heron: [[`translateX(${-vw * .6}px) rotate(-14deg)`, 0], ['rotate(6deg) scale(1.1)', .3], ['rotate(0)', .55], [`translateX(${vw * .8}px) rotate(12deg)`, 1]], dragon: [['translateY(-200px) scale(1)', 0], [`translateY(${cell * 4}px) scale(1.25,.72)`, .3], [`translateY(${cell * 4}px) scale(1)`, .55], ['translateY(-40px) scale(.8)', 1, 0]], cat: [['scale(.4) rotate(-200deg)', 0], ['scale(1.1) rotate(0)', .35], ['scale(1) rotate(6deg)', .7], ['scale(.7) rotate(0)', 1, 0]] }[h];
    const an = d.animate(K.map(([t, o, a]) => ({ transform: t, offset: o, opacity: a === 0 ? 0 : 1, easing: 'cubic-bezier(.3,.9,.4,1)' })), { duration: 760 }); an.onfinish = () => d.remove(); setTimeout(() => d.remove(), 1200); }
  function bossSay(e) { hop(); const w = { blow: '후우!', button: '내 단추!', juggle: '통통!', dark: '불 꺼!', wave: '하아암', ice: '으슬으슬', freeze: '꽁꽁', row: '뒤척!' }[e.k]; FX.text(vw / 2, by + 26, w, 32, '#cfe3ff', 1.1); if (e.k === 'wave') for (let i = 0; i < W; i++) rip.push({ t: T + i * .05, x: i, y: 9, a: 9 }); if (e.k === 'juggle') drawSide(); FX.fluff(vw / 2, by, 14, 300, '#dff1ff'); e.hit.forEach(([x, y]) => { FX.chips(cx(x + .5), cyRow(y) + cell / 2, 6, '#c9f1ff'); const q = g.g[y] && g.g[y][x]; if (q) pops.set(q.id, T + .1); }); FX.shake(3); prevKey = ''; drawSide(); }

  // ---------- 손가락 ----------
  let drag = null; const bd = $('#play');
  bd.addEventListener('pointerdown', e => { Snd.init(); if (e.target.closest('button') || !g || paused || drag) return; drag = { id: e.pointerId, on: true, x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, x0: e.clientX, y0: e.clientY, t: performance.now(), cx0: g.cur ? g.cur.x : 0, softY: e.clientY, h: [[performance.now(), e.clientY]], axis: 0, piece: g.cur && g.cur.id }; try { bd.setPointerCapture(e.pointerId); } catch (x) {} if (aim) aimAt(e); });
  bd.addEventListener('pointermove', e => {
    if (!drag || e.pointerId !== drag.id) return; const now = performance.now(), dx = e.clientX - drag.x0, dy = e.clientY - drag.y0; drag.x = e.clientX; drag.y = e.clientY; drag.h.push([now, e.clientY]); while (drag.h.length > 2 && now - drag.h[0][0] > 90) drag.h.shift();
    if (!drag.axis) { if (Math.max(Math.abs(dx), Math.abs(dy)) < cell * .22) return; drag.axis = Math.abs(dy) > Math.abs(dx) * 1.35 ? 2 : 1; if (drag.axis === 1) drag.sx = drag.x0 + Math.sign(dx) * cell * .1; }
    if (!g.playing) return;
    if (drag.axis === 1) { const u = (e.clientX - drag.sx) / cell, want = drag.cx0 + Math.sign(u) * Math.floor(Math.abs(u) + .62); let k = 0; while (g.cur && g.cur.x !== want && k++ < 8) { if (!g.move(Math.sign(want - g.cur.x))) { if (!drag.hit) { drag.hit = 1; } else g.events.pop(); drag.cx0 = g.cur.x; drag.sx = e.clientX; break; } else drag.hit = 0; }
      if (dy - (drag.baseY || 0) > cell * 1.1 && Math.abs(e.clientX - drag.sx) < cell * .5 && drag.h.length > 1 && e.clientY - drag.h[0][1] > cell * .5) { drag.axis = 2; drag.softY = e.clientY; } }
    else if (dy > 0 && !drag.noSoft) { if (now - drag.t > 170) { drag.soft = true; while (e.clientY - drag.softY > cell * .8) { drag.softY += cell * .8; if (!g.soft()) break; } } }
  });
  function up(e, bad) {
    if (!drag || e.pointerId !== drag.id) return; const d = drag; drag = null; if (bad || !g) return; const now = performance.now(), dt = now - d.t, dx = e.clientX - d.x0, dy = e.clientY - d.y0;
    if (!d.axis && dt < 260) return void act(() => g.rotate()); const a = d.h[0], v = (e.clientY - a[1]) / Math.max(8, now - a[0]) * 1000 / cell;   // 초당 몇 칸
    if (d.axis === 2 && dy < -cell * .9 && dt < 400) return void act(doHold); if (d.axis === 2 && !d.noSoft && dy > cell * 1.2 && v > 9) act(() => g.drop());
  }
  bd.addEventListener('pointerup', e => up(e)); bd.addEventListener('pointercancel', e => up(e, true)); bd.addEventListener('lostpointercapture', e => { if (drag && e.pointerId === drag.id) setTimeout(() => { if (drag && drag.id === e.pointerId) drag = null; }, 0); });
  function doHold() { if (g.swap()) { prevKey = prevKey; } }
  const tap = (id, f) => $(id).addEventListener('pointerdown', e => { e.preventDefault(); Snd.init(); if (g && !paused) f(e); });
  tap('#bHold', doHold); tap('#bUndo', () => { if (!g.undo()) S.no(); });
  // 꼬옥 타임을 부르면 친구가 먼저 한 번 도와준다. 왜가리와 용은 구멍이 가장 많은 자리로 간다
  function holeX() { let b = 3, bh = -1; for (let x = 1; x < W - 1; x++) { let n = 0; for (let c = x - 1; c <= x + 1; c++) { let seen = 0; for (let r = TOP; r < R; r++) { if (g.g[r][c]) seen = 1; else if (seen) n++; } } if (n > bh) { bh = n; b = x; } } return b; }
  // 터지는 동안 누른 것은 두 개까지 받아 두었다가 다음 조각에 이어서 한다
  let buf = []; const act = f => { if (!g || paused) return; if (g.playing) f(); else if (g.state === 'settle' && buf.length < 2) buf.push(f); };
  const callHug = () => { if (g && !paused) g.start(holeX(), R - 2); };
  const hug = $('#bHug'); hug.addEventListener('pointerdown', e => { e.preventDefault(); Snd.init(); callHug(); });
  document.addEventListener('contextmenu', e => e.preventDefault());
  function rest() { if (!g) return; drag = null; if (app.classList.contains('playing') && !$('#over').classList.contains('on') && !endT) pause(); }
  addEventListener('visibilitychange', () => { if (document.hidden) rest(); });
  const keys = {}; addEventListener('keydown', e => { if (!g || paused || keys[e.code]) return; Snd.init(); const k = e.code; if (k === 'ArrowLeft') g.move(-1); else if (k === 'ArrowRight') g.move(1); else if (k === 'ArrowUp' || k === 'KeyX') g.rotate(); else if (k === 'ArrowDown') g.soft(); else if (k === 'Space') g.drop(); else if (k === 'KeyC') doHold(); else if (k === 'KeyZ') g.undo(); else if (k === 'Enter') callHug(); else return; keys[k] = performance.now(); e.preventDefault(); });
  addEventListener('keyup', e => { delete keys[e.code]; });
  // 휴대폰과 아이패드를 눕히면 멈추고 세워 달라고 한다. 세로로 돌아오면 멈춘 자리에서 잇는다
  const touch = matchMedia('(pointer:coarse)');
  function turned() {
    const flat = touch.matches && innerWidth > innerHeight, was = app.classList.contains('flat'); app.classList.toggle('flat', flat);
    if (!flat || !vw) layout();
    if (flat && !was) rest();
  }
  addEventListener('resize', turned); $('#bPause').addEventListener('click', () => { S.tap(); pause(); });

  // ---------- 손 시범: 글 없이 ----------
  function learn(k) { if (!save.learn[k]) { save.learn[k] = 1; store(); } hint = null; }
  let hint = null; const hand = $('#hand');
  function hints(dt) {
    idle += dt; if (drag || g.state !== 'play' || paused) { idle = 0; hand.style.opacity = 0; return; } const n = g.canSkill() && !g.fever, L = save.learn, st = meta.stage ? meta.v * 8 + meta.k : 99; let h = null; const p = g.cur; if (!p) return; const wx = cx(p.x + 1), wy = cyRow(p.y) + cell * 3.2;
    const first = st === 0; let aimX = null; if (first && p.n === 'scarf') { aimX = 2; if (p.x !== 2) h = 'side'; }
    if (n && (!L.hug || idle > 9)) h = 'hug'; else if (!h && st >= 1 && !L.turn && p.cells.length > 2) h = 'turn'; else if (!h && (st >= 1 || g.pieces > 0) && !L.drop) h = 'drop'; else if (!h && st >= 4 && !L.hold && idle > 4) h = 'hold';
    if (!h || idle < (first ? .7 : 2.2)) { hand.style.opacity = 0; return; } let x = wx, y = wy, s = 1; const k = (T % 1.5) / 1.5;
    if (h === 'side') { x = cx(p.x + .8) + E.inout(Math.min(1, k * 1.4)) * (2 - p.x) * cell; y = cyRow(p.y) + cell * 1.2; s = k > .05 && k < .8 ? .88 : 1; } else if (h === 'turn') { s = k < .25 ? .82 : 1; } else if (h === 'drop') { y += E.out(Math.min(1, k * 2)) * cell * 3.5; s = k < .5 ? .88 : 1; } else { const b = $(h === 'hug' ? '#bHug' : h === 'hold' ? '#bHold' : '#bSkill').getBoundingClientRect(); x = b.left + b.width * .55; y = b.top + b.height * .5; s = h === 'hug' ? (k < .62 ? .84 : 1.06) : k < .3 ? .84 : 1; }
    hand.style.opacity = 1; hand.style.transform = `translate(${x - 22}px,${y}px) scale(${s})`;
  }

  // ---------- 되풀이 ----------
  let pace = 16, last = 0, shownScore = -1, ch = -1;
  function frame(now) {
    requestAnimationFrame(frame); const raw = now - last, dt = Math.min(.05, raw / 1000 || 0); last = now; if (raw < 200) { pace += (raw - pace) * .03; if (pace > 23 && !FX.lite) FX.lite = true; } if (!sheet || !g || !app.classList.contains('playing')) return; if (paused) return;
    T += dt; if (stop > 0) { stop -= dt; } else { const first = meta.stage && !meta.v && !meta.k; if (first) { const p = g.cur; g.o.waitFirst = p && p.n === 'scarf' && p.x !== 2 ? 999 : 0; } g.step(dt); for (let i = fly.length - 1; i >= 0; i--) if (T > fly[i].t + fly[i].d) { const f = fly.splice(i, 1)[0]; (meta.laid = meta.laid || []).push(f.l); hop(); FX.fluff(f.x1, f.y1, 6, 120); coverV = prog(); S.tapSoft && S.tapSoft(); mood(); } FX.step(dt); for (let i = puffs.length - 1; i >= 0; i--) { const f = puffs[i]; if (T > f.t + .37) { puffs.splice(i, 1); S.puff(f.i); FX.fluff(f.x1, f.y1, 5, 90); FX.threads(f.x1, f.y1, 2); buzz(6); } } }
    if (g.events.length) { const ev = g.events.splice(0); ev.forEach(on); if (ev.some(e => e.t === 'lock' || e.t === 'squeeze' || e.t === 'btn' || e.t === 'nest' || e.t === 'ice')) drawGoal(); }
    if (g.cur) { const k = 1 - Math.exp(-dt * 38); vis.x += (g.cur.x - vis.x) * k; vis.y += (g.cur.y - vis.y) * (1 - Math.exp(-dt * 26)); vis.sx += (1 - vis.sx) * k * .5; if (vis.a) { const e = (T - (vis.spin || 0)) / .115; vis.a = e >= 1 ? 0 : -Math.PI / 2 * (1 - (e < .75 ? E.out(e / .75) * 1.09 : 1.09 - (e - .75) / .25 * .09)); } }
    if (g.state === 'squeeze') { const q = Math.floor(Game.power(g.sq) * 6); if (q > tick) { tick = q; S.strain(q); buzz(5 + q * 2); FX.threads(bx + cell * (q % 2 ? .3 : 7.7), by + cell * (H - 1), 2); } } else tick = 0;
    { const f = g.fever, k = f > 0 ? 'f' + Math.ceil(f) : 'c' + Math.round(g.charge); if (k !== lastG) { lastG = k; hug.style.setProperty('--g', f > 0 ? f / g.feverMax * 100 : g.charge); hug.classList.toggle('on', !f && g.charge >= 100); hug.lastChild.textContent = f > 0 ? Math.ceil(f) : '꼬옥'; if (f > 0 && f < 4) S.count(9 - Math.ceil(f)); } }
    if (Math.abs(coverV - cover) > .004) { cover += (coverV - cover) * (1 - Math.exp(-dt * 9)); drawQuilt(); }
    if (g.score !== shownScore) { shownScore = shownScore < 0 ? g.score : shownScore + Math.ceil((g.score - shownScore) * .25); $('#score').textContent = shownScore.toLocaleString('ko'); }
    const u = $('#bUndo'); u.classList.toggle('on', g.canUndo()); u.classList.toggle('new', g.canUndo() && T - undoT < 2); u.style.visibility = meta.stage && !meta.boss ? '' : 'hidden';
    if (bear() && Hill.awake) { const y = Math.round(bearY()); if (y !== meta.by) { meta.by = y; Hill.look(y); } }
    const hi = g.height(), risk = hi >= 9 && g.state !== 'win'; if (risk !== meta.risk) { meta.risk = risk; app.classList.toggle('risk', risk); if (risk) $('#himg').src = hero('worry'); else $('#himg').src = hero('idle'); }
    if (g.boss) { const m = g.boss.cd <= 2 && !g.fever ? `${g.boss.cd}` : ''; if ($('#mood').textContent !== m) { $('#mood').textContent = m; if (m) hop(); } } else if ($('#mood').textContent) $('#mood').textContent = '';
    if (meta.race) raceStep(dt); hints(dt); draw(); if (endT && T > endT && !fly.length) { endT = 0; meta.won ? win() : over(); }
  }
  function mood() { const p = prog(); setMood(p >= .5 || (!g.o.goal && !g.boss) ? 'warm' : 'cold'); }

  // ---------- 다른 화면 ----------
  const ov = $('#over'); function page(html, cls = '') { ov.innerHTML = `<div class="pg ${cls}">${html}</div>`; ov.className = 'on'; hand.style.opacity = 0; ov.querySelectorAll('button').forEach(b => b.addEventListener('click', () => { Snd.init(); S.tap(); })); return ov.firstChild; }
  const click = (s, f) => { const e = ov.querySelector(s); if (e) e.addEventListener('click', f); };
  const BACK = '<button class="ico back" aria-label="뒤로"><svg viewBox="0 0 48 48"><path d="M30 8 14 24l16 16"/></svg></button>';
  const starRow = n => `<div class="st">${[1, 2, 3].map(i => `<i class="${n >= i ? 'y' : ''}"></i>`).join('')}</div>`;
  function starsOf() { return [1, g.maxSqueeze >= 5 ? 1 : 0, g.rescued ? 0 : 1]; }
  function win() {
    const id = meta.v * 8 + meta.k, got = starsOf(), n = got[0] + got[1] + got[2]; sendPlay({ mode: 'stage', stage: id, stars: n }); const lines = g.quilt.slice(-10); save.stars[id] = Math.max(save.stars[id] || 0, n); save.at = Math.max(save.at, Math.min(40, id + 1)); if (lines.length) { save.quilts.unshift({ l: lines, w: meta.pal, b: meta.boss }); save.quilts.length = Math.min(24, save.quilts.length); } store();
    Snd.music(null); S.win(); const last40 = id >= 39, next = () => { click('#wm', () => map()); click('#wn', () => last40 ? map() : begin({ stage: true, v: Math.floor((id + 1) / 8), k: (id + 1) % 8 })); };
    if (bear()) return bed(got, next);
    page(`<h2>${meta.boss ? '드디어 잠들었어!' : '따뜻하게 덮어 줘'}</h2><div class="tuck"><img id="tk" style="object-position:50% 100%" src="${pal(meta.pal, meta.boss, 'warm')}" alt=""><canvas></canvas></div><div id="res" style="visibility:hidden;width:100%"><div class="stars">${[1, 2, 3].map(i => `<i data-i="${i}"></i>`).join('')}</div><div class="why"><span>재웠어요</span><span>${got[1] ? '다섯 줄 팡' : '다섯 줄<br>한꺼번에!'}</span><span>${g.rescued ? '도움 받았어요' : '혼자 힘으로'}</span></div><div class="row"><button class="fab" id="wm" style="--f:3;--d:#1c2f57">마을</button><button class="fab" id="wn" style="--f:0">${last40 ? '끝!' : '다음'}</button></div></div>`, 'dim');
    const c = ov.querySelector('canvas'), box = ov.querySelector('.tuck'), bw = box.clientWidth, w = bw * .82, h = bw * lap() * 1.1; c.style.width = w + 'px'; c.style.height = h + 'px'; const q = fit(c, w, h); quiltOn(q, lines, w, h, .94); let x = bw * .09, y = bw * 1.02, done = false, off = null; const put = (a, b, tr) => { x = a; y = b; c.style.transition = tr ? 'transform .45s cubic-bezier(.3,1.5,.5,1)' : 'none'; c.style.transform = `translate(${a}px,${b}px)`; }; put(x, y);
    // 내가 만든 이불을 손가락으로 덮어 준다. 가만히 있으면 저절로 덮인다
    const lay = () => { if (done) return; done = true; clearTimeout(tm); put(bw * .09, bw * (1.03 - lap() * 1.1), true); setTimeout(() => { if (!box.isConnected) return; ov.querySelector('#tk').src = pal(meta.pal, meta.boss, 'sleep'); ov.querySelector('#tk').className = 'slp'; if (meta.pal === 'lake' && !meta.boss) ov.querySelector('#tk').style.setProperty('--tilt', '12deg'); const z = document.createElement('div'); z.className = 'zz'; z.textContent = 'z'; box.append(z); S.yawn(); ov.querySelector('#res').style.visibility = ''; ov.querySelector('h2').textContent = '잘 자!'; ov.querySelectorAll('.stars i').forEach((e, i) => { if (got[i]) setTimeout(() => { e.className = 'y'; S.star(i); buzz(10); }, 250 + i * 260); }); }, 420); };
    const tm = setTimeout(lay, 3600); c.addEventListener('pointerdown', e => { if (done) return; clearTimeout(tm); off = [e.clientX - x, e.clientY - y]; c.setPointerCapture(e.pointerId); S.hold(); }); c.addEventListener('pointermove', e => { if (off && !done) { put(e.clientX - off[0], e.clientY - off[1]); if (y < bw * .75) lay(); } }); c.addEventListener('pointerup', () => { off = null; if (!done) lay(); });
    next();
  }
  // 손가락으로 이불을 끌어 올려 대장을 덮는다. 가만히 있으면 저절로 덮인다
  function bed(got, next) {
    app.classList.add('bed'); Hill.bed(); let p = 0, y0 = null, done = false, auto = 0;
    page(`<h2>이불을 올려 덮어 줘</h2><div id="res" style="visibility:hidden"><div class="stars">${[1, 2, 3].map(() => '<i></i>').join('')}</div><div class="why"><span>재웠어요</span><span>${got[1] ? '다섯 줄 팡' : '다섯 줄<br>한꺼번에!'}</span><span>${got[2] ? '혼자 힘으로' : '도움 받았어요'}</span></div></div><div class="pull"></div><div class="row" id="nx" style="visibility:hidden"><button class="fab" id="wm" style="--f:3;--d:#1c2f57">마을</button><button class="fab" id="wn" style="--f:0">다음</button></div>`, 'sky'); next();
    const pull = ov.querySelector('.pull'), set = v => { p = Math.max(p, Math.min(1, v)); Hill.cover(E.inout(p)); if (p >= 1 && !done) fin(); };
    const fin = () => { done = true; Hill.sleep(); S.yawn(); buzz([12, 40, 12]); ov.querySelector('h2').textContent = '잘 자!'; for (const s of ['#res', '#nx']) ov.querySelector(s).style.visibility = ''; ov.querySelectorAll('.stars i').forEach((e, i) => { if (got[i]) setTimeout(() => { e.className = 'y'; S.star(i); buzz(10); }, 300 + i * 260); }); };
    const run = () => { if (done || !pull.isConnected) return; if (y0 === null && auto > 100) set(p + .014); auto++; requestAnimationFrame(run); }; set(.12); run();
    pull.addEventListener('pointerdown', e => { y0 = e.clientY + p * vh * .4; pull.setPointerCapture(e.pointerId); S.hold(); }); pull.addEventListener('pointermove', e => { if (y0 !== null) set((y0 - e.clientY) / (vh * .4)); }); const off = () => { y0 = null; auto = 101; }; pull.addEventListener('pointerup', off); pull.addEventListener('pointercancel', off);
  }
  const FRESH = { laid: null, won: false, lv: 0, dropX: undefined, end: false, lead: undefined, lt: undefined, hi: 0, sec: 0, risk: undefined };
  // 끝난 판을 기록에 올린다
  const sendPlay = p => { if (acc) Net.play(Object.assign({ score: g.score, rows: g.rows, multi: g.maxSqueeze, combo: g.comboBest }, p), acc); };
  function over() {
    Snd.music('title'); const st = meta.stage, mode = meta.race ? 'race' : meta.seed ? 'daily' : 'endless', rv = meta.rival, beat = rv && g.score > rv.score; let rec = false; if (meta.race) while (meta.log.length <= RACE) meta.log.push(g.score); sendPlay(st ? { mode: 'stage', stage: meta.v * 8 + meta.k } : { mode, log: meta.log, day: meta.day }); if (st) { const id = meta.v * 8 + meta.k; save.fail = [id, save.fail && save.fail[0] === id ? save.fail[1] + 1 : 1]; store(); } if (!st) { rec = g.score > (meta.race ? save.race ? save.race.score : 0 : meta.seed ? save.day[meta.day] || 0 : save.best); if (rec) { if (meta.race) { save.race = { score: g.score, log: meta.log }; } else if (meta.seed) save.day = { [meta.day]: g.score }; else save.best = g.score; } if (g.quilt.length >= 4) { save.quilts.unshift({ l: g.quilt.slice(-10), w: meta.pal }); save.quilts.length = Math.min(24, save.quilts.length); } store(); }
    page(`<h2>${st ? '천이 꼭대기까지 찼어' : beat ? '친구를 이겼어!' : rec ? '새 기록!' : rv ? '아깝다, 조금만 더!' : '이불 완성!'}</h2>${st ? `<div class="tuck"><img src="${hero('worry')}" alt=""></div>` : `<div class="tuck"><canvas></canvas></div><h2 style="font-size:46px">${g.score.toLocaleString('ko')}</h2><p style="margin:6px 0 16px">${g.rows}줄 · 한 번에 ${g.maxSqueeze}줄 · ${g.comboBest}번 연속</p>${acc ? '<p class="place"></p>' : ''}`}<div class="row"><button class="fab" id="om" style="--f:3;--d:#1c2f57">나가기</button><button class="fab" id="or">한 번 더</button></div>`, 'dim'); if (!st) { const c = ov.querySelector('.tuck canvas'), w = ov.querySelector('.tuck').clientWidth; c.style.width = c.style.height = w + 'px'; flat(fit(c, w, w), g.quilt.slice(-8), w, w); }
    const pl = ov.querySelector('.place'); if (pl) Net.push().then(() => Net.rank(mode)).then(r => { if (r.me) pl.innerHTML = `<b>${mode === 'daily' ? '오늘' : '이번 주'} ${r.me.no}등</b> ${r.n}명 가운데`; }).catch(() => { pl.textContent = '인터넷이 이어지면 순위에 올라가요'; });
    click('#om', () => st ? map() : home()); click('#or', () => begin(Object.assign({}, meta, FRESH)));
  }
  function flat(c, lines, w, h) { const n = Math.max(4, lines.length); for (let i = 0; i < n; i++) { const l = lines[i % Math.max(1, lines.length)] || Array(8).fill(9); l.forEach((f, x) => c.drawImage(Art.cell(f, (l[x - 1] === f ? 8 : 0) | (l[x + 1] === f ? 2 : 0) | 5), x * w / 8, i * h / n, w / 8 + .6, h / n + .6)); } c.strokeStyle = '#fff3d6'; c.lineWidth = 3; c.setLineDash([8, 6]); c.strokeRect(7, 7, w - 14, h - 14); }
  function pause() { if (paused || !g) return; paused = true; Snd.duck(.3); const sw = (k, t) => `<button class="sw ${save[k] ? 'y' : ''}" data-k="${k}">${t}<i></i></button>`; page(`<h2>잠깐 쉬는 중</h2><div style="height:16px"></div><button class="fab big" id="pr">계속</button><div style="height:18px"></div>${sw('sfx', '소리')}${sw('calm', '흔들림 줄이기')}<div style="height:12px"></div><div class="row"><button class="fab" id="pq" style="--f:3;--d:#1c2f57">나가기</button><button class="fab" id="pa" style="--f:7;--d:#3c6a14">처음부터</button></div>`, 'dim');
    ov.querySelectorAll('.sw').forEach(b => b.addEventListener('click', () => { const k = b.dataset.k; save[k] = !save[k]; b.classList.toggle('y', save[k]); store(); Snd.on.sfx = save.sfx; Snd.on.music = save.music; Snd.apply(); setCalm(); })); click('#pr', () => { paused = false; ov.className = ''; ov.innerHTML = ''; Snd.duck(1); last = performance.now(); }); click('#pq', () => { paused = false; meta.stage ? map() : home(); }); click('#pa', () => begin(Object.assign({}, meta, FRESH))); }
  function leave() { g = null; FX.clear(); fly = []; g2.setTransform(1, 0, 0, 1, 0, 0); g2.clearRect(0, 0, cv.width, cv.height); paused = false; app.classList.remove('playing', 'whale', 'risk'); hand.style.opacity = 0; }
  function home() {
    if (Net.on && (!acc || Net.lost)) return enter(); leave(); sky('title'); Snd.music('title'); const at = Math.min(39, save.at), v = Math.floor(at / 8), day = KKSave.ymd(Date.now());
    const go = () => begin({ stage: true, v, k: at % 8 }), rest4 = () => { click('#mp', map); click('#en', () => rounds(v, day)); click('#hr', heroes); click('#ql', quilts); click('#dy', techPage); };
    hillHome(go); rest4(); if (acc) { click('#rk', () => ranks()); const p = ov.firstChild, tell = () => { if (p.isConnected) told(p, v); }; tell(); Net.home().then(tell).catch(() => {}); }
  }
  // 내 기록을 넘은 친구가 있으면 첫 화면에서 알려 준다
  function told(p, v) {
    const n = Net.news[0]; if (!n || p.querySelector('#news')) return; const b = document.createElement('button'); b.id = 'news'; b.innerHTML = '<b></b><span></span><em>다시 도전</em>'; b.firstChild.textContent = n.name; b.children[1].textContent = `${n.mode === 'race' ? '2분 겨루기' : '끝없이'}에서 내 기록을 넘었어요`; p.append(b);
    b.addEventListener('click', () => { Snd.init(); S.tap(); Net.seen(); if (n.mode === 'race') duel(n.uid, v); else begin({ v }); });
  }
  const duel = (of, v, w) => Net.ghost(of, w).then(r => begin({ v: v || 0, race: true, rival: { name: r.name, score: r.score, log: r.log } }));
  // 이름은 늘 글자로만 넣는다
  const put = (el, t) => { el.textContent = t; return el; };
  function enter(join) {
    leave(); sky('title'); Snd.music('title'); const lost = Net.lost && Net.users.find(u => u.uid === Net.lost), back = Net.users.length && !lost; if (join === undefined) join = !lost && !Net.users.length && !read('kkook.met', {}).y;
    page(`${back ? BACK : '<i style="height:44px"></i>'}<h2 style="margin-top:-40px">${join ? '새 아이디' : '들어가기'}</h2><form class="login"><label class="nameit fab" style="--f:3;--d:#1c2f57"><span>아이디</span><input name="username" maxlength="10" placeholder="${join ? '별명' : ''}" autocomplete="username" autocapitalize="off" spellcheck="false"></label><label class="nameit fab" style="--f:2;--d:#0b4a43"><span>비밀번호</span><input name="password" type="password" maxlength="40" autocomplete="${join ? 'new' : 'current'}-password"></label><p class="err" role="alert"></p><button class="fab" id="ok" style="--f:0;--d:#6d1512">${join ? '만들기' : '들어가기'}</button></form><p class="hint">${join ? '<b>진짜 이름 말고 별명으로 지어요!</b><br>다른 친구들도 순위에서 볼 수 있어요.<br>비밀번호는 네 글자 이상이에요.' : '한 번 들어오면 이 기기가 기억해요.<br>비밀번호를 잊으면 들어와 있는 다른 기기에서 바꿀 수 있어요.'}</p><button id="sw">${join ? '아이디가 벌써 있어요' : '새 아이디 만들기'}</button>`);
    const f = ov.querySelector('form'), [a, b] = f.querySelectorAll('input'), err = f.querySelector('.err'), ok = f.querySelector('#ok'); if (lost) { a.value = lost.name; err.textContent = '비밀번호를 한 번만 다시 적어 주세요'; }
    f.querySelectorAll('input').forEach(i => i.addEventListener('keydown', e => e.stopPropagation())); click('.back', who); click('#sw', () => enter(!join));
    f.addEventListener('submit', e => { e.preventDefault(); if (ok.disabled) return; ok.disabled = true; err.textContent = ''; document.activeElement && document.activeElement.blur(); (join ? Net.join : Net.login)(a.value, b.value).then(() => { write('kkook.met', { y: 1 }); enterAs(Net.cur); const old = leftover(); old.length ? bring(old) : started(); }).catch(x => { ok.disabled = false; err.textContent = x.msg || '잠깐 문제가 생겼어요. 다시 해 주세요'; }); });
  }
  const started = () => save.at || new URLSearchParams(location.search).has('home') ? home() : begin({ stage: true, v: 0, k: 0 });
  // 이름표로 놀던 기록을 새 아이디에 붙인다. 이름표 하나는 한 번만 붙일 수 있다
  const moved = read('kkook.moved', {}), leftover = () => Object.keys(tags.t).map(Number).filter(i => { const q = peekSlot(i); return !moved[i] && (q.at || q.best || q.race || q.quilts.length); });
  function bring(ids) {
    page(`<h2 style="margin-top:4vh">전에 놀던 기록이 있어요</h2><p class="hint">내 것을 누르면 별과 이불이 따라와요.</p><div class="scroll"><div class="tags">${ids.map(i => `<div class="tag">${tagRow(i, peekSlot(i), i, false)}</div>`).join('')}<button id="add">새로 시작할래요</button></div></div>`);
    ov.querySelectorAll('.nm').forEach(b => { const i = +b.dataset.i; put(b.querySelector('b'), tagName(i)); b.addEventListener('click', () => { const q = KKSave.clean(peekSlot(i)); Object.assign(save, KKSave.merge(q, save)); moved[i] = acc; write('kkook.moved', moved); if (q.race) Net.play({ k: 'oldrace' + i, mode: 'race', score: q.race.score, log: q.race.log, old: true }, acc); if (q.best) Net.play({ k: 'oldendless' + i, mode: 'endless', score: q.best, old: true }, acc); store(); home(); }); }); click('#add', started);
  }
  const tagRow = (i, q, c, sel) => { const at = Math.min(39, q.at), n = typeof q.stars === 'number' ? q.stars : Object.values(q.stars).reduce((a, b) => a + b, 0); return `<button class="fab nm ${sel ? 'sel' : ''}" data-i="${i}" style="--f:${TAGS[c % 4].f};--d:${TAGS[c % 4].d}"><img src="img/hero_${HERO[q.hero] ? q.hero : 'sheep'}_${sel ? 'cheer' : 'idle'}.webp" alt=""><b></b><span>${KKW[Math.floor(at / 8)].name} ${at % 8 + 1}판 · 별 ${n}개</span></button>`; };
  const PEN = i => `<button class="ico pen" data-i="${i}" aria-label="고치기"><svg viewBox="0 0 48 48"><path d="M12 36l3-10 16-16 7 7-16 16zM28 13l7 7"/></svg></button>`;
  const colorOf = uid => Math.max(0, Net.users.findIndex(u => u.uid === uid)) % 4;
  function people() {
    leave(); sky('title'); Snd.music('title'); page(`${acc ? BACK : '<i style="height:44px"></i>'}<h2 style="margin-top:-40px">누가 놀까?</h2><div class="scroll"><div class="tags">${Net.users.map((u, c) => `<div class="tag">${tagRow(u.uid, u, c, u.uid === acc)}${PEN(u.uid)}</div>`).join('')}${Net.users.length < 8 ? '<button id="add">+ 다른 아이디</button>' : ''}</div></div>`);
    ov.querySelectorAll('.nm').forEach(b => { const u = Net.users.find(x => x.uid === +b.dataset.i); put(b.querySelector('b'), u.name); b.addEventListener('click', () => { if (u.uid !== acc) { Net.use(u.uid); enterAs(u.uid); } home(); }); });
    ov.querySelectorAll('.pen').forEach(b => b.addEventListener('click', () => account(Net.users.find(u => u.uid === +b.dataset.i)))); click('.back', home); click('#add', () => enter(false));
  }
  function account(u) {
    const c = colorOf(u.uid), box = (id, f, d, t, i, b) => `<form class="login" id="${id}"><label class="nameit fab" style="--f:${f};--d:${d}"><span>${t}</span><input ${i}></label><p class="err" role="alert"></p><button class="fab" style="--f:0;--d:#6d1512">${b}</button></form>`;
    page(`${BACK}<h2 style="margin-top:-40px" class="who"></h2><div class="scroll acc">${box('fn', TAGS[c].f, TAGS[c].d, '새 아이디', 'maxlength="10" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="별명"', '아이디 바꾸기')}<p class="hint">별과 기록은 그대로 따라와요.<br>다음부터 새 아이디로 들어와요.</p>${box('fp', 2, '#0b4a43', '새 비밀번호', 'type="password" maxlength="40" autocomplete="new-password"', '비밀번호 바꾸기')}<button id="del">이 기기에서 나가기</button><p class="err" id="oe"></p></div>`); put(ov.querySelector('h2'), u.name); click('.back', people);
    const err = ov.querySelector('#oe'), form = (id, go) => { const f = ov.querySelector(id), i = f.querySelector('input'), e1 = f.querySelector('.err'); i.addEventListener('keydown', e => e.stopPropagation()); f.addEventListener('submit', e => { e.preventDefault(); e1.textContent = ''; go(i.value).then(() => { i.value = ''; e1.textContent = '바꿨어요!'; }).catch(x => e1.textContent = x.msg); }); };
    form('#fn', v => Net.rename(u.uid, v).then(() => { u = Net.users.find(x => x.uid === u.uid) || u; put(ov.querySelector('h2'), u.name); })); form('#fp', v => Net.pw(u.uid, v));
    const del = ov.querySelector('#del'); let sure = 0; del.addEventListener('click', () => { if (!sure++) { del.textContent = '기록은 서버에 남아요. 한 번 더 누르면 나가요'; del.classList.add('sure'); return; } Net.out(u.uid).then(() => { if (acc === u.uid) { acc = null; if (Net.cur) enterAs(Net.cur); } Net.users.length ? people() : enter(false); }).catch(x => { sure = 0; err.textContent = x.msg; }); });
  }
  // 순위: 2분, 끝없이, 오늘, 함께
  const CROWN = '<svg class="crown" viewBox="0 0 48 34"><path d="M4 30 2 8l12 9L24 3l10 14 12-9-2 22z"/></svg>', RK = [['race', '2분'], ['endless', '끝없이'], ['daily', '오늘'], ['quilt', '함께']]; let rkWeek = '';
  function ranks(m = 'race') {
    leave(); sky('title'); const p = page(`${BACK}<h2 style="margin-top:-40px">${m === 'quilt' ? '함께 짜는 이불' : '순위'}</h2><div class="tabs">${RK.map(([k, t]) => `<button class="${k === m ? 'y' : ''}" data-m="${k}">${t}</button>`).join('')}</div>${m === 'race' || m === 'endless' ? `<div class="span"><button class="${rkWeek ? '' : 'y'}" data-w="">이번 주</button><button class="${rkWeek ? 'y' : ''}" data-w="all">지금까지</button></div>` : ''}<div class="scroll"><div class="rank"><p class="hint">불러오는 중</p></div></div>`), box = p.querySelector('.rank');
    click('.back', home); p.querySelectorAll('.tabs button').forEach(b => b.addEventListener('click', () => ranks(b.dataset.m))); p.querySelectorAll('.span button').forEach(b => b.addEventListener('click', () => { rkWeek = b.dataset.w; ranks(m); }));
    const fail = x => { box.innerHTML = '<p class="hint"></p><button class="fab" id="again">다시</button>'; box.firstChild.textContent = x.msg || '잠깐 문제가 생겼어요'; box.lastChild.addEventListener('click', () => ranks(m)); };
    if (m === 'quilt') return Net.push().catch(() => {}).then(() => Net.home()).then(r => { if (box.isConnected) together(box, r.quilt); }).catch(fail);
    Net.push().catch(() => {}).then(() => Net.rank(m, rkWeek)).then(r => {
      if (!box.isConnected) return; if (!r.list.length) { box.innerHTML = `<p class="hint">${m === 'daily' ? '오늘의 이불은 아직 아무도 안 했어요.' : '아직 아무도 없어요.'}<br>첫 번째가 되어 볼까요?</p><button class="fab" id="again" style="--f:0;--d:#6d1512">도전하기</button>`; click('#again', () => play()); return; }
      box.innerHTML = r.list.map(x => `<div class="rk ${x.uid === acc ? 'me' : ''} n${x.no}"><i>${x.no}</i><img src="img/hero_${HERO[x.hero] ? x.hero : 'sheep'}_${x.no === 1 ? 'cheer' : 'idle'}.webp" alt=""><div><b></b><span>${x.score.toLocaleString('ko')}</span></div>${m === 'race' && x.uid !== acc ? `<button data-u="${x.uid}">겨루기</button>` : ''}</div>`).join('') + `<button class="fab" id="again" style="--f:0;--d:#6d1512">${r.me ? '다시 도전' : '나도 도전'}</button>`;
      const cr = Net.crown[m]; box.querySelectorAll('.rk').forEach((e, i) => { put(e.querySelector('b'), r.list[i].name); if (cr && cr.uid === r.list[i].uid) { e.querySelector('div').insertAdjacentHTML('afterbegin', CROWN); e.querySelector('.crown').setAttribute('aria-label', '지난주 1등'); } });
      box.querySelectorAll('.rk button').forEach(b => b.addEventListener('click', () => { Snd.init(); S.tap(); duel(+b.dataset.u, 0, rkWeek).catch(x => { b.textContent = '다시'; }); })); click('#again', () => play());
    }).catch(fail);
    const play = () => { const d = KKSave.ymd(Date.now()); begin(m === 'race' ? { v: 0, race: true } : m === 'daily' ? { v: d % 5, seed: d, day: d } : { v: 0 }); };
  }
  // 모두가 채운 줄이 한 칸씩 천이 되어 이불 한 채를 만든다
  function together(box, q) {
    const cur = q.rows % q.goal, all = q.rows || 1, CO = 10, RO = q.goal / CO; box.innerHTML = `<p class="big2"><b>${cur}</b> / ${q.goal}줄</p><canvas></canvas><p class="hint">${q.done ? `이번 주에 이불 ${q.done}채를 지었어요!<br>모험을 꼬옥 버튼이 가득 찬 채로 시작해요.` : '누가 채운 줄이든 모두 여기 모여요.<br>한 채를 다 지으면 모험이 쉬워지는 선물!'}</p><div class="by">${q.by.map((b, i) => `<div><canvas></canvas><b></b><span>${b.n}줄</span></div>`).join('')}</div>`;
    box.querySelectorAll('.by b').forEach((e, i) => put(e, q.by[i].name)); const FC = [0, 1, 3, 2, 6, 7, 5, 4, 8], c0 = box.querySelector('canvas'), w = Math.min(box.clientWidth, 420), s = w / CO, h = s * RO * .62; c0.style.width = w + 'px'; c0.style.height = h + 'px'; const c = fit(c0, w, h), rh = h / RO, own = []; q.by.forEach((b, i) => { for (let k = 0; k < Math.round(b.n / all * cur); k++) own.push(FC[i % 9]); });
    for (let i = 0; i < q.goal; i++) { const x = i % CO, y = RO - 1 - Math.floor(i / CO), f = own[i]; if (i < cur) { const v = f ?? own[own.length - 1] ?? 0; c.drawImage(Art.cell(v, 0), x * s, y * rh, s + .5, rh + .5); } else { c.fillStyle = 'rgba(12,10,50,.55)'; c.fillRect(x * s + 1, y * rh + 1, s - 2, rh - 2); c.strokeStyle = 'rgba(255,240,214,.35)'; c.lineWidth = 1.4; c.setLineDash([4, 4]); c.strokeRect(x * s + 2.5, y * rh + 2.5, s - 5, rh - 5); } }
    box.querySelectorAll('.by canvas').forEach((e, i) => { e.style.width = e.style.height = '34px'; fit(e, 34, 34).drawImage(Art.cell(FC[i % 9], 0), 0, 0, 34, 34); });
  }
  function who() {
    if (Net.on) return people();
    leave(); sky('title'); Snd.music('title'); const ids = Object.keys(tags.t).map(Number), free = [0, 1, 2, 3].find(i => !(i in tags.t));
    page(`${BACK}<h2 style="margin-top:-40px">누가 놀까?</h2><div class="scroll"><div class="tags">${ids.map(i => `<div class="tag">${tagRow(i, i === tags.cur ? save : peekSlot(i), i, i === tags.cur)}${PEN(i)}</div>`).join('')}${free === undefined ? '' : '<button id="add">+ 새 이름표</button>'}</div></div>`);
    ov.querySelectorAll('.nm').forEach(b => { b.querySelector('b').textContent = tagName(+b.dataset.i); b.addEventListener('click', () => { wear(+b.dataset.i); home(); }); });
    ov.querySelectorAll('.pen').forEach(b => b.addEventListener('click', () => rename(+b.dataset.i))); click('.back', home); click('#add', () => rename(free));
  }
  function rename(i) {
    const old = i in tags.t; page(`${BACK}<h2 style="margin-top:-40px">${old ? '이름 고치기' : '새 이름표'}</h2><div class="nameit fab" style="--f:${TAGS[i].f};--d:${TAGS[i].d}"><input maxlength="6" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="이름"></div><p class="hint">이름은 이 기기에만 남아요.<br>비워 두면 「${TAGS[i].n} 이름표」가 돼요.</p><button class="fab" id="ok" style="--f:0;--d:#6d1512">좋아!</button>${old && Object.keys(tags.t).length > 1 ? '<button id="del">이 이름표 지우기</button>' : ''}`);
    const inp = ov.querySelector('input'); inp.value = tags.t[i] || ''; const ok = () => { const set = { sfx: save.sfx, music: save.music, calm: save.calm }; tags.t[i] = inp.value.trim().slice(0, 6); if (old) { write('kkook.tags', tags); who(); } else { write(slotKey(i), Object.assign(fresh(), set)); wear(i); home(); } };
    click('.back', who); click('#ok', ok); inp.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter' && !e.isComposing) ok(); });
    const del = ov.querySelector('#del'); let sure = 0; if (del) del.addEventListener('click', () => { if (!sure++) { del.textContent = '별과 이불이 모두 사라져요. 한 번 더 누르면 지워요'; del.classList.add('sure'); return; } delete tags.t[i]; try { localStorage.removeItem(slotKey(i)); } catch (e) {} if (tags.cur === i) wear(Number(Object.keys(tags.t)[0])); else write('kkook.tags', tags); who(); });
  }
  // 떠 있는 조각을 빈자리로 끌거나 누르면 바로 시작한다
  function hillHome(go) {
    const p = page(`<h1><small>줄을 채우면 팡!</small>꼬옥!<small>이불공방</small></h1><div class="lay"><canvas></canvas></div><canvas id="pc"></canvas><button id="go">${save.at ? '이어서 놀기' : '놀기'}</button><div class="menu"><button class="fab" id="mp" style="--f:3;--d:#1c2f57">마을</button><button class="fab" id="en" style="--f:7;--d:#3c6a14">기록</button><button class="fab" id="hr" style="--f:6;--d:#3c1457">친구</button><button class="fab" id="ql" style="--f:1;--d:#8a5a08">이불장</button><button class="fab" id="dy" style="--f:2;--d:#0b4a43">기술</button></div>${acc ? `<button class="fab" id="rk" style="--f:1;--d:#8a5a08">${CROWN}순위</button>` : ''}<button class="fab" id="who" style="--f:${TAGS[acc ? colorOf(acc) : tags.cur].f};--d:${TAGS[acc ? colorOf(acc) : tags.cur].d}"><img src="img/hero_${save.hero}_idle.webp" alt=""><b></b></button>`); p.id = 'home'; p.className = 'pg hl'; p.querySelector('#who b').textContent = acc ? (Net.users.find(u => u.uid === acc) || { name: '' }).name : tagName(tags.cur); click('#who', who);
    const s = cell, lay = p.querySelector('.lay'), c0 = lay.firstChild, pc = p.querySelector('#pc'), rows = [[2, 2, 5, null, null, 6, 4, 4], [1, 1, 1, 7, null, 6, 6, 1], [6, 5, 5, 7, null, 2, 2, 1]];
    c0.style.width = s * 8 + 'px'; c0.style.height = s * 3 + 'px'; const c = fit(c0, s * 8, s * 3); rows.forEach((l, y) => l.forEach((f, x) => { if (f === null) { c.save(); c.strokeStyle = 'rgba(255,240,214,.85)'; c.lineWidth = 2.4; c.setLineDash([6, 5]); c.beginPath(); c.roundRect(x * s + 3, y * s + 3, s - 6, s - 6, 8); c.stroke(); c.restore(); return; } const at = (a, b) => rows[b] && rows[b][a] === f; c.drawImage(Art.cell(f, (at(x, y - 1) ? 1 : 0) | (at(x + 1, y) ? 2 : 0) | (at(x, y + 1) ? 4 : 0) | (at(x - 1, y) ? 8 : 0)), x * s, y * s, s + .6, s + .6); }));
    const J = [[0, 0], [1, 0], [1, 1], [1, 2]]; pc.style.width = s * 2 + 'px'; pc.style.height = s * 3 + 'px'; Art.piece(fit(pc, s * 2, s * 3), J, masks(J), 0, 0, 0, s, 1, 'calm');
    const L = lay.getBoundingClientRect(), P = p.getBoundingClientRect(), gx = L.left - P.left + s * 3, gy = L.top - P.top; let x = gx - s * .5, y = gy - s * 5.2, o = null, done = false; const put = () => { pc.style.left = x + 'px'; pc.style.top = y + 'px'; }; put();
    const drop = () => { if (done) return; done = true; Snd.init(); pc.style.animation = 'none'; pc.style.transition = 'left .16s ease-out,top .2s cubic-bezier(.6,0,1,1)'; x = gx; y = gy; put(); setTimeout(() => { S.slam ? S.slam() : S.tap(); buzz(15); lay.classList.add('hit'); }, 200); setTimeout(go, 520); };
    pc.addEventListener('pointerdown', e => { if (done) return; Snd.init(); S.hold(); pc.style.animation = 'none'; o = [e.clientX - x, e.clientY - y, e.clientX, e.clientY]; pc.setPointerCapture(e.pointerId); }); pc.addEventListener('pointermove', e => { if (!o || done) return; x = e.clientX - o[0]; y = e.clientY - o[1]; put(); if (y > gy - s * 1.4) drop(); }); pc.addEventListener('pointerup', () => { if (o) drop(); o = null; }); click('#go', drop); c0.addEventListener('click', drop);
  }
  function map() {
    leave(); sky('title'); Snd.music('title'); page(`${BACK}<h2 style="margin-top:-40px">겨울밤 마을</h2><div class="scroll">${KKW.map((w, v) => `<div class="vil ${save.at < v * 8 ? 'lock' : ''}" style="background-image:url(img/bg_${w.id}.jpg)"><h3>${w.name}</h3><div class="nodes">${w.stages.map((s, k) => { const id = v * 8 + k, open = id <= save.at; return `<button class="node ${open ? '' : 'no'} ${id === save.at ? 'now' : ''} ${s.boss ? 'bossn' : ''}" data-id="${id}" ${open ? '' : 'disabled'}>${s.boss ? '대장' : k + 1}${save.stars[id] ? starRow(save.stars[id]) : ''}</button>`; }).join('')}</div></div>`).join('')}</div>`);
    click('.back', home); ov.querySelectorAll('.node:not(.no)').forEach(b => b.addEventListener('click', () => begin({ stage: true, v: Math.floor(b.dataset.id / 8), k: b.dataset.id % 8 }))); const n = ov.querySelector('.now'); if (n) n.closest('.vil').scrollIntoView({ block: 'start' });
  }
  function rounds(v, day) {
    const N = n => n ? `최고 ${n.toLocaleString('ko')}` : '아직 기록이 없어요', c = (id, f, d, t, p, b) => `<button class="fab card" id="${id}" style="--f:${f};--d:${d}"><b>${t}</b><span>${p}</span><em>${b}</em></button>`;
    page(`${BACK}<h2 style="margin-top:-40px">기록에 도전</h2><div class="cards">${c('c1', 0, '#7e1f19', '2분 겨루기', save.race ? '가장 잘했던 나와 나란히 달려요' : '2분 동안 몇 점까지 갈까요?', N(save.race && save.race.score))}${c('c2', 7, '#3c6a14', '끝없이', '열 줄마다 다음 마을로, 조금 더 빠르게', N(save.best))}${c('c3', 2, '#0b4a43', '오늘의 이불', '오늘은 모두 같은 조각이 나와요', N(save.day[day]))}</div>`);
    click('.back', home); click('#c1', () => begin({ v, race: true })); click('#c2', () => begin({ v })); click('#c3', () => begin({ v: day % 5, seed: day, day }));
  }
  function techPage() {
    const n = TECH.reduce((a, t) => a + techStar(t[0]), 0);
    page(`${BACK}<h2 style="margin-top:-40px">기술 도감</h2><p class="sum">별 ${n} / ${TECH.length * 3}</p><div class="scroll"><div class="tech">${TECH.map(([k, t, d]) => { const q = save.tech[k] || 0, s = techStar(k), nx = TN[s]; return `<div class="${s ? 'y' : ''}"><b>${t}</b><span>${d}</span>${starRow(s)}<em>${nx ? `${q} / ${nx}` : `${q}번`}</em></div>`; }).join('')}</div></div>`); click('.back', home);
  }
  function heroes() { page(`${BACK}<h2 style="margin-top:-40px">누구랑 만들까?</h2><div class="scroll"><div class="heroes">${Object.keys(HERO).map(h => `<button class="hero ${h === save.hero ? 'sel' : ''}" data-h="${h}"><img src="img/hero_${h}_${h === save.hero ? 'cheer' : 'idle'}.webp" alt=""><b>${HERO[h].n}</b><span>${HERO[h].d}</span></button>`).join('')}</div></div>`); click('.back', home); ov.querySelectorAll('.hero').forEach(b => b.addEventListener('click', () => { save.hero = b.dataset.h; store(); heroes(); })); }
  function quilts() { page(`${BACK}<h2 style="margin-top:-40px">내가 만든 이불</h2><div class="scroll">${save.quilts.length ? `<div class="quilts">${save.quilts.map(q => `<figure><canvas></canvas>${(KKW.find(w => w.id === q.w) || KKW[0]).name}</figure>`).join('')}</div>` : '<p style="text-align:center;margin-top:20vh">한 판을 깨면<br>여기에 이불이 걸려요</p>'}</div>`); click('.back', home); ov.querySelectorAll('.quilts canvas').forEach((c, i) => { const w = c.clientWidth || 160, h = w * 1.05; c.style.height = h + 'px'; flat(fit(c, w, h), save.quilts[i].l, w, h); }); }

  // 옛 주소에서 넘어올 때 주소 끝(#move=)에 담겨 온 이름표 기록을 받는다. 바깥에서 온 글이므로 모두 다듬어 쓴다
  function carried() {
    const m = /^#move=([\w-]+)$/.exec(location.hash); if (!m) return; history.replaceState(null, '', location.pathname + location.search);
    try { const j = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(m[1].replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0)))); for (let i = 0; i < 4; i++) if (j.s && j.s[i] && !moved[i]) { const had = localStorage.getItem(slotKey(i)); write(slotKey(i), had ? KKSave.merge(peekSlot(i), j.s[i]) : KKSave.clean(j.s[i])); tags.t[i] = tags.t[i] || String((j.t && j.t[i]) || '').slice(0, 6); } write('kkook.tags', tags); } catch (e) {}
  }
  const net = Net.boot(), im = new Image(); im.onload = async () => {
    sheet = im; layout(); carried(); await net; if (Net.on) { if (Net.cur) enterAs(Net.cur); return !acc ? enter() : Net.users.length > 1 ? who() : started(); }
    if (Object.keys(tags.t).length > 1) who(); else if (new URLSearchParams(location.search).has('home') || save.at) home(); else begin({ stage: true, v: 0, k: 0 }); }; im.src = FAB; $('#ver').textContent = VER;
  requestAnimationFrame(frame); window.__kk = { meta: () => meta, tech, get g() { return g; }, begin: m => begin(m), save, home, who, ranks, map, heroes, quilts, step: (n, dt = 1 / 60) => { }, get T() { return T; } };
})();
