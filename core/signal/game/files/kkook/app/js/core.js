// 규칙만 담은 파일. 화면도 소리도 모른다. 일어난 일은 events 에 쌓고, 화면이 꺼내 쓴다.
(function (root) {
  'use strict';
  const W = 8, H = 12, TOP = 3, R = H + TOP;           // 위 세 줄은 숨은 자리
  // 조각: 이름, 칸들(x,y), 나올 비율, 천 번호
  const SHAPES = {
    two:   { c: [[0,0],[1,0]], w: 20, f: 6 },
    sock3: { c: [[0,0],[1,0],[2,0]], w: 18, f: 8 },
    corner:{ c: [[0,0],[0,1],[1,1]], w: 22, f: 4 },
    pad:   { c: [[0,0],[1,0],[0,1],[1,1]], w: 17, f: 1 },
    hill:  { c: [[1,0],[0,1],[1,1],[2,1]], w: 9, f: 0 },
    boot:  { c: [[0,0],[0,1],[1,1],[2,1]], w: 3, f: 2 },
    boot2: { c: [[2,0],[0,1],[1,1],[2,1]], w: 3, f: 3 },
    step:  { c: [[1,0],[2,0],[0,1],[1,1]], w: 1.5, f: 7 },
    step2: { c: [[0,0],[1,0],[1,1],[2,1]], w: 1.5, f: 5 },
    scarf: { c: [[0,0],[1,0],[2,0],[3,0]], w: 8, f: 6 },
    mitten:{ c: [[0,0],[1,0],[0,1],[1,1],[2,1]], w: 3, f: 8 },
    pants: { c: [[0,0],[2,0],[0,1],[1,1],[2,1]], w: 1.5, f: 4 },
    yarn1: { c: [[0,0]], w: 0, f: 9 },
    yarn2: { c: [[0,0],[1,0]], w: 0, f: 9 },
  };
  // 네 줄을 노릴 만하게 만든 비율(끝없이 하기에서 쓴다. 모험은 위의 w)
  const HARD = { two: 8, sock3: 12, corner: 14, pad: 17, hill: 14, boot: 7, boot2: 7, step: 1.5, step2: 1.5, scarf: 15.5, mitten: 3, pants: 1.5 };
  function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  const rot = (cells) => { const h = Math.max(...cells.map(c => c[1])); return cells.map(([x, y]) => [h - y, x]); };
  function masks(cells) { const s = new Set(cells.map(c => c[0] + ',' + c[1])); return cells.map(([x, y]) => (s.has(x + ',' + (y - 1)) ? 1 : 0) | (s.has((x + 1) + ',' + y) ? 2 : 0) | (s.has(x + ',' + (y + 1)) ? 4 : 0) | (s.has((x - 1) + ',' + y) ? 8 : 0)); }

  class Game {
    constructor(opt = {}) {
      this.o = Object.assign({ mode: 'endless', seed: Date.now() & 0xffffffff, hero: 'sheep', speed: 1, goal: null, board: null, tick: 1, grace: .6, charge: 0, wind: 0, boss: null, ban: [], easy: false }, opt);
      this.rand = rng(this.o.seed);
      this.g = Array.from({ length: R }, () => Array(W).fill(null));
      this.events = []; this.uid = 1; this.queue = []; this.recent = [];
      this.hold = null; this.held = false; this.cur = null;
      this.score = 0; this.rows = 0; this.since5 = 0; this.since2 = 0; this.sinceSq = 0; this.undoLeft = this.o.boss || this.o.mode !== 'stage' ? 0 : 1; this.snap = null; this.pieces = 0; this.maxSqueeze = 0; this.perfects = 0; this.chainBest = 0;
      this.charge = this.o.charge; this.need = 100; this.fever = 0; this.combo = 0; this.comboBest = 0; this.gifts = []; this.gap = this.o.easy ? 3 : 0; this.blasts = 0; this.yarn = 0; this.rescued = false;
      this.state = 'play';                              // play | squeeze | settle | aim | win | over
      this.sq = 0; this.fallT = 0; this.lockT = 0; this.lockMoves = 0; this.windT = 0;
      this.got = { btn: 0, ice: 0, nest: 0, big: 0, rows: 0, warm: 0, star: 0 };
      this.quilt = [];                                  // 이불이 된 줄들의 천 번호
      // 끝없이 하기는 시작 모양이 매번 다르다: 골짜기, 우물, 두 탑, 계단, 빈 판
      if (this.o.mode !== 'stage' && !this.o.board) { const f = [null, ['00....11', '222..333', '4444.555'], ['0011122.', '3334455.', '6667788.'], ['.00..11.', '.22..33.', '.44..55.'], ['0.......', '111.....', '22233...', '444455..']]; this.o.board = f[Math.floor(this.rand() * f.length)]; }
      if (this.o.board) this.load(this.o.board);
      if (this.o.boss) { this.boss = Object.assign({ hp: 10, every: 6 }, this.o.boss); this.boss.max = this.boss.hp; this.boss.cd = Math.max(8, this.boss.every); }
      while (this.queue.length < 4) this.queue.push(this.pick());
      this.spawn();
    }
    ev(t, d = {}) { this.events.push(Object.assign({ t }, d)); }
    load(rows) {                                        // 아래부터 맞춘다. 0-9 천, . 빈칸, i 얼음, b 단추, n 둥지
      rows.forEach((s, k) => { const y = R - rows.length + k; [...s].forEach((ch, x) => {
        if (ch === '.') return; const c = { id: this.uid++, f: (x * 3 + k * 5) % 9, m: 0 };
        if (ch === 'i') { c.sp = 'ice'; } else if (ch === 'b') c.sp = 'btn'; else if (ch === 'n') c.sp = 'nest'; else if (ch === 's') c.sp = 'star'; else c.f = +ch;
        this.g[y][x] = c; }); });
      // 같은 천이 이웃이면 한 조각처럼 잇는다
      for (let y = 0; y < R; y++) for (let x = 0; x < W; x++) { const c = this.g[y][x]; if (!c || c.sp === 'nest' || c.sp === 'ice') continue; const r = x + 1 < W && this.g[y][x + 1]; if (r && r.sp !== 'nest' && r.sp !== 'ice' && r.f === c.f) { r.id = c.id; } }
      this.remask(); this.mark(true);
    }
    // 다섯 칸 조각은 처음 여덟 번 안 나오고 여덟 번에 한 번 넘게 나오지 않는다. 두 칸 조각은 여섯 번 안에 꼭 나온다.
    pick() {
      this.made = (this.made || 0) + 1; this.since5++; this.since2++;
      const names = Object.keys(SHAPES).filter(n => SHAPES[n].w && !this.o.ban.includes(n) && !(SHAPES[n].c.length === 5 && (this.made <= 8 || this.since5 < 8)) && !(this.recent[0] === n && this.recent[1] === n));
      let name; if (this.o.mode === 'stage' && this.since2 >= 6) name = 'two'; else if (this.sinceSq >= 7 && names.includes('pad')) name = 'pad'; else { let tot = 0; const ws = names.map(n => { let w = this.o.mode === 'stage' ? SHAPES[n].w : HARD[n]; const k = this.recent.indexOf(n); if (k === 0) w *= .35; if (this.o.easy && (n === 'pants' || n === 'step' || n === 'step2')) w *= .3; tot += w; return w; }); let r = this.rand() * tot, i = 0; while ((r -= ws[i]) > 0 && i < names.length - 1) i++; name = names[i]; }
      if (name === 'two') this.since2 = 0; this.sinceSq = name === 'pad' ? 0 : this.sinceSq + 1; if (SHAPES[name].c.length === 5) this.since5 = 0;
      this.recent.unshift(name); this.recent.length = Math.min(3, this.recent.length); return name;
    }
    make(n) { const s = SHAPES[n], cells = s.c.map(c => c.slice()), w = Math.max(...cells.map(c => c[0])) + 1, h = Math.max(...cells.map(c => c[1])) + 1; return { n, f: s.f, cells, m: masks(cells), x: Math.floor((W - w) / 2), y: TOP - h, id: this.uid++, r: 0, face: this.faceCell(cells) }; }
    faceCell(cells) { const cx = cells.reduce((a, c) => a + c[0], 0) / cells.length, cy = cells.reduce((a, c) => a + c[1], 0) / cells.length; let b = 0, d = 9e9; cells.forEach((c, i) => { const e = (c[0] - cx) ** 2 + (c[1] - cy) ** 2 * .3 + c[1] * 9; if (e < d) { d = e; b = i; } }); return b; }
    // 윗줄에 나란히 이어진 칸들의 한가운데로 눈을 옮긴다
    faceOff(cells, i) { const [x, y] = cells[i], on = X => cells.some(q => q[0] === X && q[1] === y); let a = x, b = x; while (on(a - 1)) a--; while (on(b + 1)) b++; return (a + b) / 2 - x; }
    // 다음 조각의 한 칸에 솜폭탄(b), 로켓(r), 무지개(w)를 심는다. 크게 터뜨리면 받고, 한동안 못 받으면 하나 온다
    wrap(p) { if (++this.gap >= 9 && !this.gifts.length && !this.fever) this.gifts.push('b'); if (this.gifts.length && p.cells.length > 1) { p.gift = this.gifts.shift(); p.gi = Math.floor(this.rand() * p.cells.length); this.gap = 0; this.ev('wrap', { k: p.gift }); } return p; }
    free(cells, x, y) { return cells.every(([a, b]) => { const X = x + a, Y = y + b; return X >= 0 && X < W && Y < R && (Y < 0 || !this.g[Y][X]); }); }
    spawn(name) {
      const p = this.wrap(this.make(name || this.queue.shift())); if (name && this.holdGift) { if (!p.gift) { p.gift = this.holdGift; p.gi = 0; } this.holdGift = null; } while (this.queue.length < 4) this.queue.push(this.pick());
      this.held = !!name && this.held; this.fallT = this.calm ? -.3 : 0; this.calm = false; this.lockT = 0; this.lockMoves = 0;
      if (!this.free(p.cells, p.x, p.y)) { this.cur = null; return this.topout(p); } while (p.y < TOP && this.free(p.cells, p.x, p.y + 1)) p.y++;
      this.cur = p; this.ev('spawn'); if (this.gust) { this.gust--; const dx = this.rand() < .5 ? -1 : 1; if (this.free(p.cells, p.x + dx, p.y)) { p.x += dx; this.ev('wind', { dx }); } } return true;
    }
    topout(p) {
      if (this.fever && this.banked().length) { this.after = p.n; this.fever = 0; this.doSqueeze(true); return false; }
      if (!this.rescued) { this.rescued = true; this.ev('rescue');
        if (this.banked().length) { this.after = p.n; this.fever = 0; this.doSqueeze(false, true); }
        else { const n = 5, cells = []; for (let y = R - n; y < R; y++) for (let x = 0; x < W; x++) { const c = this.g[y][x]; if (c && c.sp !== 'nest') { cells.push({ x, y, f: c.f }); if (c.sp) this.collect(c, x, y); this.g[y][x] = null; } } this.ev('sweep', { cells }); this.after = p.n; this.state = 'settle'; this.wait = .5; this.next = 'fall'; }
        return false; }
      this.state = 'over'; this.ev('over'); return false;
    }
    get playing() { return this.state === 'play' && !!this.cur; }
    move(dx) { if (!this.playing) return false; const p = this.cur; if (this.free(p.cells, p.x + dx, p.y)) { p.x += dx; this.touch(); this.ev('move', { dx }); return true; } this.ev('bump', { dx }); return false; }
    rotate() {
      if (!this.playing) return false; const p = this.cur, c = rot(p.cells);
      for (const [kx, ky] of [[0,0],[-1,0],[1,0],[0,-1],[-1,-1],[1,-1],[-2,0],[2,0],[0,-2]]) if (this.free(c, p.x + kx, p.y + ky)) {
         
        p.cells = c; p.m = masks(c); p.x += kx; p.y += ky; p.r++; p.face = this.faceCell(c); this.touch(); this.ev('rotate'); return true; }
      this.ev('bump', { dx: 0 }); return false;
    }
    touch() { if (this.lockT > 0 && this.lockMoves < 5) { this.lockT = 0; this.lockMoves++; } }
    soft() { if (!this.playing) return false; const p = this.cur; if (this.free(p.cells, p.x, p.y + 1)) { p.y++; this.fallT = 0; this.score += 1; this.ev('soft'); return true; } return false; }
    ghost() { const p = this.cur; if (!p) return 0; let y = p.y; while (this.free(p.cells, p.x, y + 1)) y++; return y; }
    drop() { if (!this.playing) return 0; const p = this.cur, y = this.ghost(), d = y - p.y; p.y = y; this.score += d * 2; this.lock(d + 3); return d; }
    swap() { if (!this.playing || this.held) { this.ev('nohold'); return false; } const n = this.cur.n, h = this.hold, gf = this.cur.gift; this.hold = n; this.held = true; this.cur = null; this.ev('hold'); if (h) this.spawn(h); else { this.spawn(); this.held = true; } this.holdGift = gf || null; return true; }
    lock(power = 0) {
      const KEEP = ['g', 'cur', 'queue', 'hold', 'held', 'score', 'uid', 'recent', 'since5', 'since2', 'sinceSq', 'made', 'pieces', 'charge', 'gifts', 'gap', 'holdGift', 'combo'];
      if (this.undoLeft) { this.snap = JSON.stringify(KEEP.map(k => this[k])); this.keep = KEEP; }
      const p = this.cur, cells = []; let above = true; this.cur = null; this.pieces++;
      p.cells.forEach(([a, b], i) => { const X = p.x + a, Y = p.y + b; if (Y >= TOP) above = false; if (Y < 0) return; this.g[Y][X] = { id: p.id, f: p.f, m: p.m[i], face: i === p.face, fo: this.faceOff(p.cells, p.face), gift: p.gift && i === p.gi ? p.gift : null }; cells.push([X, Y]); }); if (this.dark) this.dark--;
      this.ev('lock', { cells, power, f: p.f }); const n = this.mark(!this.fever); if (this.boss) this.boss.cd--; if (!this.fever) { if (n) { this.combo++; this.comboBest = Math.max(this.comboBest, this.combo); } else this.combo = 0; }
      if (above && !n) { this.topout({ n: this.queue.shift() }); return; }
      if (n && !this.fever) return this.doSqueeze(false);           // 줄이 차면 그 자리에서 터진다
      if (this.boss && this.state === 'play' && !this.fever) { if (this.boss.cd <= 0) { this.boss.cd = this.boss.every; this.attack(); if (this.pop()) return; if (this.state !== 'play') return; } }
      if (this.goalDone()) return this.win();
      this.spawn();
    }
    canUndo() { return !!(this.undoLeft && this.snap && this.state === 'play'); }
    undo() { if (!this.canUndo()) return false; JSON.parse(this.snap).forEach((v, i) => { this[this.keep[i]] = v; }); this.snap = null; this.undoLeft--; const p = this.cur; p.x = Math.floor((W - 1 - Math.max(...p.cells.map(c => c[0]))) / 2); p.y = 0; while (p.y > -3 && !this.free(p.cells, p.x, p.y)) p.y--; this.fallT = -.4; this.lockT = 0; this.lockMoves = 0; this.ev('undo'); return true; }
    pop() { if (this.fever || this.state !== 'play' || !this.banked().length) return false; this.doSqueeze(false); return true; }
    full(y) { return this.g[y].every(c => c); }
    banked() { const r = []; for (let y = 0; y < R; y++) if (this.g[y][0] && this.g[y][0].bank) r.push(y); return r; }
    mark(silent) { let n = 0; for (let y = 0; y < R; y++) { const f = this.full(y) && this.g[y].some(c => c.sp !== 'nest'); if (f && !this.g[y][0].bank) { n++; this.g[y].forEach(c => c.bank = true); if (!silent) this.ev('bank', { y, n: this.banked().length }); if (this.fever) this.sink(y); } else if (!f) this.g[y].forEach(c => { if (c) c.bank = false; }); } return n; }
    // 꼬옥 타임: 찬 줄은 바닥으로 내려가 차곡차곡 쌓이고, 위쪽은 계속 놀 자리로 남는다
    sink(y) { let b = R - 1; while (b > y && this.g[b][0] && this.g[b][0].bank && this.g[b].every(c => c && c.bank)) b--; const row = this.g[y]; let id = 0, was = null; row.forEach(c => { if (c.id !== was) { was = c.id; id = this.uid++; } c.id = id; }); if (b > y) { this.g.splice(y, 1); this.g.splice(b, 0, row); } this.remask(); }
    remask() { const g = this.g; for (let y = 0; y < R; y++) for (let x = 0; x < W; x++) { const c = g[y][x]; if (!c) continue; const s = (X, Y) => X >= 0 && X < W && Y >= 0 && Y < R && g[Y][X] && g[Y][X].id === c.id && !c.sp && !g[Y][X].sp; c.m = (s(x, y - 1) ? 1 : 0) | (s(x + 1, y) ? 2 : 0) | (s(x, y + 1) ? 4 : 0) | (s(x - 1, y) ? 8 : 0); } }
    // 꼬옥: 누르기 시작 → 떼기
    start(x, y) { if (!this.canSkill() || !this.cur) { this.ev('noSqueeze'); return false; } this.fever = this.feverMax = 12; this.combo = 0; this.snap = null; this.ev('fever'); if (!this.skill(x, y)) this.charge = 0; this.queue.unshift('pad', 'scarf', 'two', 'sock3'); this.queue.length = 6; return true; }
    static power(t) { return Math.min(1, t / .6); }
    finish() { this.fever = 0; if (!this.banked().length) { this.ev('feverEnd'); return; } this.state = 'squeeze'; this.sq = 0; this.ev('press', { n: this.banked().length }); }
    collect(c, x, y) { if (c.sp === 'btn') { this.got.btn++; this.ev('btn', { x, y }); } else if (c.sp === 'ice') { this.got.ice++; this.ev('ice', { x, y }); } else if (c.sp === 'star') { this.got.star++; this.ev('btn', { x, y }); } }
    doSqueeze(perfect, saved, chain = 1) { const rows = this.banked(), n = rows.length, lines = [], btn0 = this.got.btn; this.snap = null; const boom = [];
      for (const y of rows) { lines.push(this.g[y].map(c => c.sp === 'nest' ? 9 : c.f));
        this.g[y] = this.g[y].map((c, x) => { if (c.sp === 'nest') { c.bank = false; return c; } if (c.gift) boom.push([c.gift, x, y, c.f]); if (c.sp === 'ice') { this.collect(c, x, y); c.sp = null; c.bank = false; c.id = this.uid++; return c; } if (c.sp) this.collect(c, x, y); return null; }); }
      const boomed = boom.length; if (boomed) this.blast(boom);
      this.chain = chain; const pts = Math.round((n < 5 ? [0, 100, 300, 600, 1000][n] : 1000 + (n - 4) * 300) * (n === 4 && this.last4 && !perfect ? 1.5 : 1) * Math.min(3, 1 + .5 * (chain - 1))) + 50 * Math.max(0, this.combo - 1); if (!perfect && chain === 1) this.last4 = n === 4; this.score += pts; this.rows += n; this.got.rows += n; const warm = Game.warm(n); this.got.warm += warm; 
      this.maxSqueeze = Math.max(this.maxSqueeze, n); if (n >= 2) this.got.big++; if (perfect) this.perfects++; this.chainBest = Math.max(this.chainBest, chain);
      this.quilt.push(...lines); const was = this.charge; this.charge = Math.min(this.need, this.charge + (perfect ? 0 : 9 + warm * 6 + Math.min(12, this.combo * 3))); if (!perfect && !saved) { const k = n > 3 ? 'w' : n > 2 ? 'r' : n > 1 ? 'b' : chain === 3 ? 'r' : 0; if (k) this.gifts.push(k); } if (was < this.need && this.charge >= this.need) this.ev('ready');
      let dmg = 0; if (this.boss) { dmg = warm + (this.got.btn - btn0); this.boss.hp = Math.max(0, this.boss.hp - dmg); if (n >= 2 && this.boss.cd <= 2) { this.boss.cd = this.boss.every; this.ev('foil'); } }
      this.ev('squeeze', { rows, n, perfect, pts, chain, saved, lines, dmg, warm, combo: this.combo }); this.puff = perfect && n > 1 ? Math.min(6, n) : 0; this.from = rows; this.calm = true;
      this.state = 'settle'; this.wait = perfect ? .55 + n * .09 : [0, .2, .28, .38, .66][Math.min(4, n)] + (boomed ? .22 : 0); this.next = 'fall';
    }
    // 솜폭탄은 둘레 여덟 칸, 로켓은 세로 한 줄, 무지개는 같은 천을 모두 터뜨린다. 옆의 특별한 칸도 이어서 터진다
    blast(q) {
      let k = 0; while (q.length && k++ < 20) { const [t, x, y, f0] = q.shift(), cells = []; let f = f0; if (t === 'w') { const c = {}; for (const r of this.g) for (const v of r) if (v && !v.sp) c[v.f] = (c[v.f] || 0) + 1; const top = Object.keys(c).sort((a, b) => c[b] - c[a])[0]; if ((c[f] || 0) < 5 && top) f = +top; }
        for (let r = 0; r < R; r++) for (let c = 0; c < W; c++) { const v = this.g[r][c]; if (!v || v.sp === 'nest') continue; if (!(t === 'b' ? Math.abs(r - y) < 2 && Math.abs(c - x) < 2 : t === 'r' ? c === x : v.f === f && !v.sp)) continue; if (v.gift) q.push([v.gift, c, r, v.f]); if (v.sp) this.collect(v, c, r); cells.push({ x: c, y: r, f: v.f }); this.g[r][c] = null; }
        this.blasts++; this.score += cells.length * 15; this.ev('blast', { k: t, x, y, f, cells }); }
    }
    static warm(n) { return n <= 4 ? [0, 1, 3, 5, 7][n] : 7 + n - 4; }
    // 꾹 눌린 솜이 거의 다 찬 줄의 빈칸으로 튀어 들어간다. 여러 줄을 모을수록 솜이 많이 난다.
    cotton(k) {
      const cells = [], rows = []; for (let y = TOP; y < R; y++) { const gaps = this.g[y].filter(c => !c).length; if (gaps && gaps <= Math.max(3, k)) rows.push([gaps, y]); }
      rows.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
      for (const [n, y] of rows) { if (n > k) break; for (let x = 0; x < W; x++) if (!this.g[y][x]) { this.g[y][x] = { id: this.uid++, f: 9, m: 0, cotton: true }; cells.push([x, y]); k--; } }
      if (cells.length) this.ev('cotton', { cells, from: this.from }); return cells.length;
    }
    // 지금 누르면 솜이 어느 빈칸으로 갈지 미리 본다
    foresee() {
      if (this.banked().length < 2 || this.state !== 'play') return [];
      const q = Object.create(Game.prototype); for (const k in this) q[k] = k === 'o' || k === 'rand' ? this[k] : this[k] === undefined ? undefined : JSON.parse(JSON.stringify(this[k])); q.rand = () => .5; q.events = []; q.boss = null; q.o = Object.assign({}, this.o, { goal: null });
      for (let y = 0; y < R; y++) for (let x = 0; x < W; x++) if (q.g[y][x]) q.g[y][x].y0 = y; const old = this.g.map(r => r.map(c => !!c));
      q.doSqueeze(false); let n = 0; while (q.state === 'settle' && n++ < 12) { q.wait = 0; q.settleStep(); const e = q.events.find(v => v.t === 'cotton'); if (e) return e.cells.map(([x, y]) => { const m = q.g[y].find(c => c && c.y0 !== undefined); return [x, m ? m.y0 : y]; }).filter(([x, y]) => !old[y][x]); if (q.puff === 0 && q.next !== 'fall') break; }
      return [];
    }
    // 이어진 조각끼리 함께 내려앉는다
    fall() {
      const g = this.g, seen = new Set(), groups = [];
      this.remask();
      for (let y = R - 1; y >= 0; y--) for (let x = 0; x < W; x++) { const c = g[y][x], k = y * W + x; if (!c || seen.has(k)) continue; const st = [[x, y]], cs = []; seen.add(k); while (st.length) { const [a, b] = st.pop(); cs.push([a, b]); const m = g[b][a].m; for (const [bit, dx, dy] of [[1,0,-1],[2,1,0],[4,0,1],[8,-1,0]]) if (m & bit) { const q = (b + dy) * W + a + dx; if (!seen.has(q)) { seen.add(q); st.push([a + dx, b + dy]); } } } groups.push({ cs, d: 0 }); }
      let moved = true, any = false;
      while (moved) { moved = false; for (const G of groups) { const own = new Set(G.cs.map(([x, y]) => y * W + x)); if (G.cs.every(([x, y]) => y + 1 < R && (!g[y + 1][x] || own.has((y + 1) * W + x)))) { const t = G.cs.map(([x, y]) => g[y][x]); G.cs.forEach(([x, y]) => g[y][x] = null); G.cs = G.cs.map(([x, y]) => [x, y + 1]); G.cs.forEach(([x, y], i) => g[y][x] = t[i]); G.d++; moved = any = true; } } }
      const list = []; groups.forEach(G => { if (G.d) G.cs.forEach(([x, y]) => list.push({ x, y, d: G.d })); });
      if (any) this.ev('fall', { list }); return any;
    }
    nests() { let n = 0; for (let x = 0; x < W; x++) { const c = this.g[R - 1][x]; if (c && c.sp === 'nest') { this.g[R - 1][x] = null; this.got.nest++; n++; this.ev('nest', { x, y: R - 1 }); } } return n; }
    settleStep() {
      if (this.next === 'fall') { const any = this.fall(); const nn = this.nests(); this.next = nn ? 'fall' : 'check'; this.wait = any ? .15 : .01; return; }
      if (this.next === 'check' && this.puff) { const k = this.puff; this.puff = 0; const c = this.cotton(k); if (c) { this.wait = .55 + c * .06; return; } }
      if (this.next === 'check') { const n = this.mark();
        if (this.goalDone()) { this.state = 'play'; return this.win(); }
        if (n && !this.fever) { this.next = 'chain'; this.wait = .12; return; }
        this.resume(); return; }
      if (this.next === 'chain') { this.doSqueeze(false, false, (this.chain || 1) + 1); }
    }
    resume() { this.state = 'play'; const a = this.after; this.after = null; if (a && !this.cur) this.spawn(a); else if (!this.cur) this.spawn(); else if (!this.free(this.cur.cells, this.cur.x, this.cur.y)) { let y = this.cur.y; while (y > -3 && !this.free(this.cur.cells, this.cur.x, y)) y--; if (y <= -3) { const n = this.cur.n; this.cur = null; this.topout({ n }); } else this.cur.y = y; } }
    goalDone() { const k = this.o.goal; if (this.boss) return this.boss.hp <= 0; if (!k) return false; return this.got[k.type] >= k.n; }
    win() { this.state = 'win'; this.cur = null; this.ev('win'); }
    // 대장의 장난
    attack() {
      const b = this.boss, kinds = b.moves || ['ice'], k = kinds[(b.turn = (b.turn || 0) + 1) % kinds.length]; const hit = [];
      if (k === 'ice') { const n = b.power || 2, xs = [...Array(W).keys()].sort(() => this.rand() - .5).slice(0, n); for (const x of xs) { let y = 0; while (y + 1 < R && !this.g[y + 1][x]) y++; if (y >= TOP + 2 && !this.g[y][x]) { this.g[y][x] = { id: this.uid++, f: 8, m: 0, sp: 'ice' }; hit.push([x, y]); } } this.mark(); }
      if (k === 'row') { if (this.height() < 10) { this.g.shift(); const gap = Math.floor(this.rand() * W); this.g.push(Array.from({ length: W }, (_, x) => x === gap ? null : { id: this.uid + (x < gap ? 0 : 1), f: x < gap ? 3 : 7, m: 0 })); this.uid += 2; this.remask(); this.mark(true); hit.push([gap, R - 1]); } }
      if (k === 'freeze') { const c = []; for (let y = TOP; y < R; y++) for (let x = 0; x < W; x++) if (this.g[y][x] && !this.g[y][x].sp && !this.g[y][x].bank) c.push([x, y]); c.sort(() => this.rand() - .5).slice(0, b.power || 2).forEach(([x, y]) => { const q = this.g[y][x]; q.sp = 'ice'; q.id = this.uid++; hit.push([x, y]); }); this.remask(); }
      if (k === 'blow') { this.gust = 2; }                 // 북극곰: 다음 두 조각이 살짝 밀린다
      if (k === 'button') { const c = []; for (let y = TOP; y < R; y++) for (let x = 0; x < W; x++) if (this.g[y][x] && !this.g[y][x].sp && !this.g[y][x].bank) c.push([x, y]); c.sort(() => this.rand() - .5).slice(0, 2).forEach(([x, y]) => { this.g[y][x].sp = 'btn'; hit.push([x, y]); }); this.remask(); }
      if (k === 'juggle') { const q = this.queue.splice(0, 3).reverse(); this.queue.unshift(...q); }   // 물개: 다음 조각을 튕겨 순서를 바꾼다
      if (k === 'dark') this.dark = 5;                      // 올빼미: 다섯 조각 동안 아래가 어둡다
      if (k === 'wave') { this.waveN = (this.waveN || 0) + 1; }  // 별고래: 판이 한 번 출렁인다
      this.ev('attack', { k, hit });
    }
    // 친구 재주
    canSkill() { return this.charge >= this.need && this.state === 'play'; }
    skill(x, y) {
      if (!this.canSkill()) return false; this.snap = null; const h = this.o.hero;
      if (h === 'sheep') { const rows = []; for (let r = R - 1; r >= TOP; r--) { const gaps = this.g[r].filter(c => !c).length; if (gaps && gaps < W) rows.push([gaps, r]); }
        if (!rows.length) return this.ev('noSkill'), false; rows.sort((a, b) => a[0] - b[0] || b[1] - a[1]); const cells = []; for (const [, r] of rows) for (let c = 0; c < W; c++) if (cells.length < 4 && !this.g[r][c] && !(this.cur && this.cur.cells.some(q => q[0] + this.cur.x === c && q[1] + this.cur.y === r))) { this.g[r][c] = { id: this.uid++, f: 9, m: 0, cotton: true }; cells.push([c, r]); } this.charge = 0; this.ev('skill', { h, cells }); this.mark(); return true; }
      if (h === 'cat') { this.charge = 0; const n = this.cur.n; this.cur = null; this.queue.unshift('yarn1', 'yarn1', 'yarn1', n); this.spawn(); this.ev('skill', { h, cells: [] }); return true; }
      if (h === 'dragon') { if (x == null) return false; const x0 = Math.max(0, Math.min(W - 3, x - 1)), list = []; for (let c = x0; c < x0 + 3; c++) { const st = []; for (let r = R - 1; r >= 0; r--) if (this.g[r][c]) st.push([this.g[r][c], r]); for (let r = 0; r < R; r++) this.g[r][c] = null; st.forEach(([q, r], i) => { q.id = q.sp ? q.id : this.uid++; this.g[R - 1 - i][c] = q; const d = R - 1 - i - r; if (d) list.push({ x: c, y: R - 1 - i, d }); }); }
        this.remask(); this.charge = 0; this.ev('skill', { h, x: x0, cells: [] }); if (list.length) this.ev('fall', { list }); const nn = this.nests(); if (nn) { this.state = 'settle'; this.next = 'fall'; this.wait = .3; } else { this.mark(!this.fever); if (this.cur && !this.free(this.cur.cells, this.cur.x, this.cur.y)) this.resume(); this.pop(); } return true; }
      if (h === 'heron') { if (x == null) return false; const cells = []; for (let r = y - 1; r <= y + 1; r++) for (let c = x - 1; c <= x + 1; c++) { const q = r >= 0 && r < R && c >= 0 && c < W && this.g[r][c]; if (q && q.sp !== 'nest' && q.sp !== 'star' && !q.bank) { cells.push({ x: c, y: r, f: q.f }); if (q.sp) this.collect(q, c, r); this.g[r][c] = null; } }
        if (!cells.length) return false; this.charge = 0; this.ev('skill', { h, x, y, cells }); this.mark(); this.state = 'settle'; this.next = 'fall'; this.wait = .3; return true; }
      return false;
    }
    interval() { return this.o.mode === 'stage' ? this.o.tick : Math.max(.3, Math.pow(.9, Math.floor(this.rows / 10))); }
    level() { return 1 + Math.floor(this.rows / 8); }
    height() { for (let y = 0; y < R; y++) if (this.g[y].some(c => c)) return R - y; return 0; }
    step(dt) {
      if (this.state === 'squeeze') { this.sq += dt; if (this.sq > .85) this.doSqueeze(true); return; }
      if (this.state === 'settle') { this.wait -= dt; let k = 0; while (this.state === 'settle' && this.wait <= 0 && k++ < 9) this.settleStep(); return; }
      if (this.state !== 'play' || !this.cur) return;
      if (this.fever) { this.fever -= dt; if (this.fever <= 0) return this.finish(); }
      const p = this.cur;
      if (this.o.wind && !this.fever) { this.windT += dt; if (this.windT > this.o.wind) { this.windT = 0; const dx = this.rand() < .5 ? -1 : 1; if (this.free(p.cells, p.x + dx, p.y)) { p.x += dx; this.ev('wind', { dx }); } } }
      if (this.free(p.cells, p.x, p.y + 1)) { this.lockT = 0; if (this.o.waitFirst && this.pieces < this.o.waitFirst) return; this.fallT += dt; const I = this.fever ? 1.3 : this.interval(); while (this.fallT >= I && this.free(p.cells, p.x, p.y + 1)) { this.fallT -= I; p.y++; } }
      else { this.lockT += dt; if (this.lockT > this.o.grace) this.lock(1); }
    }
  }
  root.KK = { Game, SHAPES, W, H, TOP, R, rng, rot, masks };
  if (typeof module !== 'undefined') module.exports = root.KK;
})(typeof window !== 'undefined' ? window : globalThis);
