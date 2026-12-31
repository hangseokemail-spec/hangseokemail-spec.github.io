'use strict';
{
const $ = document.getElementById('c'), g = $.getContext('2d'), Q = new URLSearchParams(location.search);
let W = 390, H = 780, K = 1;
let TOP = 0, BOT = 0, dirty = 0, soft = 1, lag = 0;
// 휴대폰은 너비 390 기준으로 길이를 늘리고, 아이패드는 하늘을 옆으로 넓힌다. 노치와 아래 막대 자리는 비운다
function fit() {
  const w = innerWidth, h = innerHeight, r = Math.min(.78, w / h), cw = Math.min(w, h * r), n = $.nextElementSibling && getComputedStyle(document.documentElement);
  if (r <= .6) { W = 390; H = 390 / r } else { H = 650; W = 650 * r }
  const u = W / cw, dpr = Math.min(2.5, devicePixelRatio || 1); TOP = (parseFloat(n && n.getPropertyValue('--st')) || 0) * u; BOT = (parseFloat(n && n.getPropertyValue('--sb')) || 0) * u;
  const p = document.getElementById('safe'); if (p) { const q = getComputedStyle(p); TOP = (parseFloat(q.paddingTop) || 0) * u; BOT = (parseFloat(q.paddingBottom) || 0) * u }
  K = Math.min(1200, cw * dpr) * soft / W; $.style.width = cw + 'px'; $.style.height = h + 'px'; $.width = W * K | 0; $.height = H * K | 0;
  dirty = 1; if (S) { S.y = S.py = S.mode === 'play' ? cl(S.y, topY(), lowY()) : homeY(); S.x = cl(S.x, 24, W - 24); S.px = cl(S.px, 24, W - 24) }
}
const homeY = () => H * .78 - BOT * .6, lowY = () => H * .84 - BOT * .6, topY = () => Math.max(H * .4, 304 + TOP); // 앞으로는 보스 바로 아래까지
// 얼마나 앞으로 나갔나(0~1). 앞일수록 다트가 세지고 빨리 나아간다
const fwd = () => cl((homeY() - S.y) / (homeY() - topY()), 0, 1);
let S = null;
const quiet = () => calm || !save.fx; // 켜면 흔들림, 화면 빛, 적의 흰빛, 고리, 섬광을 모두 그리지 않는다
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches; // 기기의 '동작 줄이기'
const R = (a = 1, b = 0) => b + Math.random() * (a - b), cl = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t;

// 높이 구간: [거리, 실제 높이(m), 이름, 한 줄, 하늘 위색, 하늘 아래색]
const ZONES = [
  [0, 0, '우리 동네', '옥상에서 막 떠올랐어요', '#0a3fd8', '#2f9dff'],
  [1300, 1000, '뭉게구름', '뭉게구름은 이쯤에서 피어나요', '#0a48dd', '#58b2ff'],
  [2900, 10000, '여객기 길', '큰 비행기들이 다니는 높이예요', '#4a3fc4', '#ff8f5a'],
  [4600, 25000, '오존층', '햇빛 속 자외선을 막아 줘요', '#101f8c', '#8a4fd0'],
  [6400, 80000, '별똥별 하늘', '별똥별은 이쯤에서 타올라요', '#0b1160', '#5b2fb8'],
  [8400, 110000, '오로라', '하늘에 빛의 커튼이 걸려요', '#070b45', '#075560'],
  [10800, 400000, '우주정거장', '여기서 사람들이 살며 연구해요', '#03051f', '#131a56'],
  [15000, 900000, '먼 우주', '이제 아무도 안 가 본 하늘이에요', '#02030f', '#28104a']
];
const zone = d => { let i = 0; while (i < ZONES.length - 1 && d >= ZONES[i + 1][0]) i++; return i };
const alt = d => { const i = zone(d); if (i === ZONES.length - 1) return ZONES[i][1] + (d - ZONES[i][0]) * 100; const a = ZONES[i], b = ZONES[i + 1]; return lerp(a[1], b[1], (d - a[0]) / (b[0] - a[0])) };
const say = m => m < 1000 ? Math.round(m) + 'm' : (m < 100000 ? (m / 1000).toFixed(1) : Math.round(m / 1000).toLocaleString()) + 'km';
// 끝없이 날기에 서는 다른 사람들의 최고 높이. 서버 순위에서 받아 온다
let FLAGS = [];
// 적: 0 벌(작음) 1 박쥐 2 가오리 3 매(덤빔) 4 방패연(쏨) 5 복어(큼, 터짐). RX·RY 는 맞는 넓이, KB 는 맞을 때 밀려나는 거리
const HP = [2, 7, 9, 10, 26, 68], RX = [25, 33, 40, 42, 54, 87], RY = [25, 27, 32, 46, 64, 82], KB = [10, 6, 4, 4, 1.6, 1], NL = () => Math.round(W / 78), LANE = i => (i + .5) * W / NL();

// 난이도: hp 적 겹, sp 내려오는 빠르기, gap 줄 사이, bul 탄 빠르기, n 탄 수, life 다시 펴는 횟수
const DIFF = [
  { name: '쉬움', hp: .7, sp: .82, gap: 1.22, bul: .72, n: .7, life: 3, warn: 1.3 },
  { name: '보통', hp: 1, sp: 1, gap: 1, bul: 1, n: 1, life: 2, warn: 1 },
  { name: '어려움', hp: 1.25, sp: 1.17, gap: .86, bul: 1.22, n: 1.35, life: 1, warn: .85 }
];
// 판 여덟: 높이 구간 하나가 한 판. first 는 처음 나오는 차례, pool 은 그 뒤에 섞여 나오는 편대
const STAGES = [
  { boss: 'cloud', T: 46, first: ['swarm', 'wall', 'arrow', 'swarm', 'hawk'], pool: ['swarm', 'wall', 'arrow', 'stairs', 'hawk'], ball: 1.8, wind: 99 },
  { boss: 'pin', T: 50, first: ['arrow', 'ring', 'wall', 'kite', 'swarm'], pool: ['ring', 'wall', 'kite', 'arrow', 'swarm', 'stairs'], ball: 1.4, wind: 12 },
  { boss: 'dragon', T: 54, first: ['cross', 'wall', 'hawk', 'puff', 'swarm'], pool: ['cross', 'hawk', 'wall', 'stairs', 'puff', 'arrow'], ball: 1.2, wind: 24 },
  { boss: 'whale', T: 56, first: ['puff', 'ring', 'hawk', 'pincer', 'cross'], pool: ['puff', 'ring', 'pincer', 'hawk', 'cross', 'kite'], ball: 1, wind: 26 },
  { boss: 'cloud', T: 58, first: ['meteor', 'swarm', 'cross', 'meteor', 'hawk'], pool: ['meteor', 'pincer', 'swarm', 'hawk', 'cross', 'wall'], ball: 1.3, wind: 40 },
  { boss: 'pin', T: 60, first: ['kite', 'ring', 'pincer', 'puff', 'stairs'], pool: ['kite', 'ring', 'pincer', 'stairs', 'puff', 'hawk'], ball: 1, wind: 13 },
  { boss: 'dragon', T: 62, first: ['wall', 'meteor', 'hawk', 'kite', 'pincer'], pool: ['wall', 'stairs', 'hawk', 'kite', 'meteor', 'pincer', 'puff'], ball: .9, wind: 30 },
  { boss: 'whale', T: 66, first: ['cross', 'puff', 'meteor', 'ring', 'hawk'], pool: ['cross', 'puff', 'meteor', 'ring', 'hawk', 'kite', 'pincer', 'wall'], ball: .8, wind: 22 }
];
const BOSS = { cloud: { n: '먹구름', art: 'bossC', rx: 104, ry: 70, y: 176, c: ['#8a9ad0', '#fff', '#ffd21f'] }, pin: { n: '바람개비', art: 'bossP', rx: 96, ry: 84, y: 186, c: ['#ff8a1f', '#7fd6a4', '#fff'] }, dragon: { n: '종이 용', art: 'boss', rx: 120, ry: 60, y: 184, c: ['#0d8f7c', '#e9e2ff', '#fff'] }, whale: { n: '별고래', art: 'bossW', rx: 118, ry: 86, y: 190, c: ['#4a3fa8', '#ffe14a', '#fff'] } };
const save = { d: 1, st: {}, pt: {}, best: [0, 0, 0], sfx: 1, mus: 1, fx: 1 };
// 난이도와 소리는 기기 것, 별과 점수는 아이디마다 따로 둔다. 아이디가 없으면 plane.save 에, 있으면 plane.u번호 에 담는다
const LS = { get(k, d) { try { return JSON.parse(localStorage.getItem('plane.' + k)) ?? d } catch (e) { return d } }, set(k, v) { try { localStorage.setItem('plane.' + k, JSON.stringify(v)) } catch (e) {} } };
const blank = () => ({ st: {}, pt: {}, best: [0, 0, 0] }); let uid = 0;
Object.assign(save, LS.get('save', {})); let guest = { st: save.st, pt: save.pt, best: save.best };
const keep = () => { const mine = { st: save.st, pt: save.pt, best: save.best }; if (uid) LS.set('u' + uid, mine); else guest = mine; LS.set('save', { ...save, ...guest }) };
// 아이디 바꾸기. srv 는 서버에 남은 기록, take 는 아이디 없이 논 기록을 새 아이디로 옮길지
function who(u, srv, take) {
  if (u !== uid) { keep(); uid = u; Object.assign(save, u ? { ...blank(), ...LS.get('u' + u, {}) } : guest) }
  const up = (o, k, d, v) => { const a = o[k] = o[k] || [0, 0, 0]; a[d] = Math.max(a[d], v) };
  if (u && take) { for (const k in guest.st) guest.st[k].forEach((v, d) => up(save.st, k, d, v)); for (const k in guest.pt) guest.pt[k].forEach((v, d) => up(save.pt, k, d, v)); guest.best.forEach((v, d) => save.best[d] = Math.max(save.best[d], v)); guest = blank() }
  for (const r of srv || []) { up(save.pt, r.lv, r.d, r.score); if (r.lv < 0) save.best[r.d] = Math.max(save.best[r.d], alt(r.dist)); else if (r.stars) up(save.st, r.lv, r.d, r.stars) }
  keep();
}
const starsOf = (i, d) => (save.st[i] || [0, 0, 0])[d] || 0, opened = i => i === 0 || Q.has('all') || [0, 1, 2].some(d => starsOf(i - 1, d));
const DF = () => DIFF[S.d], age = () => S.lv < 0 ? S.tm : S.lv * 7 + S.tm * .55;
function fresh(lv = -1, d = save.d) {
  S = { mode: 'menu', lv, d, lives: DIFF[d].life, hurts: 0, clk: 0, kp: 0, pt: 0, bossW: 0, spawn: 0, wep: '', wl: 0, wt: 0, items: [], nextItem: 7, orb: 0, cols: [], zap: [], beam: 0, shield: 0, magnet: 0, ang: 0, win: 0, bossN: 0, nextBoss: 7000, t: 0, y: homeY(), py: homeY(), vy: 0, x: W / 2, vx: 0, px: W / 2, lean: 0, dist: lv < 0 ? 0 : ZONES[lv][0], sc: 0, fire: 0, wide: 2 + (lv > 2) + (lv > 5), pow: 1 + (lv > 3), rate: 1, foes: [], shots: [], balls: [], bits: [], txt: [], pick: [], gates: [], rings: [],
    waves: [], chains: [], fly: [], shards: [], bow: [], sparks: [], shotN: 0, wind: null, nextWind: lv < 0 ? 24 : STAGES[lv].wind, zoom: 0, bestCh: 0, nextRow: .5, tm: 0, nextBall: 9, nextGate: 8, gateN: 0, gauge: 0, dash: 0, combo: 0, comboT: 0, stop: 0, slow: 0, shake: 0, flash: 0, z: Math.max(0, lv), banner: null, tail: [], gnd: 1, sq: 1, glide: 0, need: 0, safe: 0, passed: 0, boss: null, bossDone: false, kills: 0, near: 0, lastWarn: 0, sway: 0, over: 0 };
  for (let i = 0; i < 9; i++) S.tail.push({ x: S.x, y: S.y + i * 7 });
}
fit(); fresh(); fit(); addEventListener('resize', fit);

// 조작: 손가락이 어디 있든 움직인 만큼만 간다. 위아래로 밀면 앞뒤로도 난다. 돌진은 게이지가 차면 저절로 나간다(급히 피하다 잘못 나가는 일이 없게)
let P = null, keys = {};
$.addEventListener('pointerdown', e => { Snd.start(); if (P && e.pointerId !== P.id) return; P = { id: e.pointerId, x: e.clientX, y: e.clientY }; try { $.setPointerCapture(e.pointerId) } catch (_) {} });
$.addEventListener('pointermove', e => { if (!P || e.pointerId !== P.id) return; const u = W / $.getBoundingClientRect().width; if (S.mode === 'play') { S.px = cl(S.px + (e.clientX - P.x) * u * 1.35, 24, W - 24); S.py = cl(S.py + (e.clientY - P.y) * u * 1.35, topY(), lowY()) } P.x = e.clientX; P.y = e.clientY });
const up = e => { if (P && e.pointerId === P.id) P = null }; $.addEventListener('pointerup', up); $.addEventListener('pointercancel', up);
addEventListener('keydown', e => { keys[e.key] = 1; if (e.key === 'Escape' && S.mode === 'play') UI.pause() }); addEventListener('keyup', e => keys[e.key] = 0);
// 두 손가락 확대, 두 번 눌러 확대, 당겨서 새로 고침, 길게 눌러 메뉴를 막는다
for (const n of ['gesturestart', 'gesturechange', 'dblclick', 'contextmenu', 'selectstart']) document.addEventListener(n, e => e.preventDefault());
document.addEventListener('touchmove', e => { if (!e.target.closest('.scroll')) e.preventDefault() }, { passive: false });
document.addEventListener('visibilitychange', () => { P = null; if (document.hidden) { Snd.sleep(true); if (S.mode === 'play') UI.pause() } else { last = 0; Snd.sleep(false) } });
let held = false;

function launch() { S.mode = 'play'; S.sq = 1.35; S.boost = 1; S.shake = .5; Snd.dash(); banner(S.z); burst(S.x, S.y + 30, ['#fff', '#bcd0ff'], 14, 260) }
function dash(free) { if (S.mode !== 'play' || S.dash > 0 || (S.gauge < 100 && !free)) return; S.gauge = 0; S.dash = 1.7; S.stop = .085; S.sq = 1.4; S.shake = Math.max(S.shake, .8); Snd.dash(); S.rings.push({ x: S.x, y: S.y, r: 20, a: 1 }) }
function banner(i) { S.z = i; S.banner = { t: 0, z: i }; if (i) Snd.stage() }
function text(x, y, s, c = '#fff', z = 20) { F(z); const m = Math.min(W / 2, g.measureText(s).width * .62 + 10); x = cl(x, m, W - m); for (let k = 0; k < 4 && S.txt.some(q => q.t < .5 && Math.abs(q.y - y) < 34 && Math.abs(q.x - x) < 130); k++) y -= 34; S.txt.push({ x, y, s, c, z, t: 0 }); if (S.txt.length > 14) S.txt.shift() }
function burst(x, y, cols, n, v = 320, up = 0) { for (let i = 0; i < n; i++) { const a = R(6.283), k = R(v, v * .25); S.bits.push({ x, y, vx: Math.cos(a) * k, vy: Math.sin(a) * k - up, r: R(6.28), vr: R(12, -12), f: R(6.28), vf: R(16, 7), s: R(11, 4), c: cols[i % cols.length], t: 0, l: R(1.1, .55), tri: i % 2 }) } if (S.bits.length > 260) S.bits.splice(0, S.bits.length - 260) }
function gauge(n) { if (S.dash > 0) n *= .2; const b = S.gauge; S.gauge = Math.min(100, S.gauge + n); if (b < 100 && S.gauge === 100) S.arm = .1 }

const foe = (k, x, y, o) => { const hp = Math.ceil(HP[k] * (1 + age() / 48) * DF().hp); S.spawn++; S.foes.push(Object.assign({ x, y, x0: x, k, hp, max: hp, hit: 0, w: R(6.28), sq: 1 }, o)) };
// 적은 다섯 가지 편대로 온다. 바로 앞에 나온 편대는 다시 고르지 않는다
const FORM = {
  // 벽: 줄마다 꼭 뚫리는 벌 자리를 하나 둔다. 앞 줄의 약한 자리에서 세 칸 안에 둔다
  wall() { const n = NL(); let w = cl((S.weak ?? 2) + Math.round(R(3.4, -3.4)), 0, n - 1); if (w === S.weak) w = (w + 2) % n; S.weak = w; const k = age() > 26 && R() < .5 ? 2 : 1; for (let i = 0; i < n; i++) foe(i === w ? 0 : k, LANE(i), -50 - Math.abs(i - n / 2) * 8); return 1 },
  // 계단: 비스듬히 내려와 한쪽으로 몰아간다
  stairs() { const n = NL(), d = R() < .5, k = age() > 20 ? 1 : 0; for (let i = 0; i < n; i++) foe(i === (d ? n - 1 : 0) ? 0 : i % 2 ? k : 1, LANE(d ? i : n - 1 - i), -46 - i * 44); return 1.15 },
  // 고리: 벌이 빙글빙글 돌며 내려오고 가운데 박쥐가 있다
  ring() { const c = R(W - 125, 125), n = 8; for (let i = 0; i < n; i++) foe(0, c, -130, { orb: i / n * 6.28, or: 82, cx: c, sp: .72 }); foe(age() > 30 ? 2 : 1, c, -130, { sp: .72 }); return 1.3 },
  // 엇갈리기: 가오리가 양쪽에서 가로지른다
  cross() { for (const d of [-1, 1]) for (let i = 0; i < (age() > 35 ? 3 : 2); i++) foe(2, d < 0 ? -60 - i * 76 : W + 60 + i * 76, H * (d < 0 ? .2 : .3), { vx: -d * 150, sp: .34 }); for (let i = 0; i < 4; i++) foe(0, W / 2 + (i - 1.5) * 46, -150); return 1.1 },
  // 집게: 두 줄이 가운데로 좁혀 온다
  pincer() { for (let i = 0; i < 6; i++) for (const d of [-1, 1]) foe(i % 3 === 2 ? 1 : 0, W / 2 + d * (W / 2 - 28), -40 - i * 42, { x0: W / 2 + d * (W / 2 - 28), pin: d }); return 1.25 },
  // 불똥비: 떨어질 자리가 줄로 먼저 보인다. 한 자리는 꼭 비운다
  meteor() { const n = NL(), a = [...Array(n).keys()].filter(i => i !== (R(n) | 0)).sort(() => R() - .5).slice(0, Math.min(n - 2, DF().n < 1 ? 2 : 3)); a.forEach((i, q) => S.balls.push({ x: LANE(i), y: -60, t: 1.25 * DF().warn + q * .28, k: 0, fix: 1 })); for (let i = 0; i < 5; i++) foe(0, LANE(i % n), -60 - i * 30); return 1.35 },
  // 벌 떼: 뱀처럼 줄지어 내려온다. 한꺼번에 터뜨리는 맛
  swarm() { const n = 9 + Math.min(5, age() / 18 | 0), c = R(W - 120, 120), d = R() < .5 ? 1 : -1; for (let i = 0; i < n; i++) foe(0, c, -40 - i * 34, { x0: c, amp: (W * .5 - 111) * d, ph: i * .42, sp: 1.25 }); return 1.15 },
  // 화살촉: 벌이 감싸고 가운데에 박쥐가 있다
  arrow() { const c = R(W - 130, 130); for (let i = -3; i <= 3; i++) foe(Math.abs(i) < 2 ? 1 : 0, c + i * 36, -40 - (3 - Math.abs(i)) * 38, { sp: 1.1 }); return .9 },
  // 매: 빨간 줄로 노린 뒤 한 번에 내리꽂는다
  hawk() { const n = age() > 45 ? 3 : age() > 18 ? 2 : 1; for (let i = 0; i < n; i++) foe(3, cl(S.x + R(110, -110), 40, W - 40), -60, { dv: 1, aim: (age() < 25 ? 1.4 : 1.05) * DF().warn + i * .5 }); return .9 },
  // 방패연: 위에 버티고 서서 종이 탄을 쏜다
  kite() { const n = age() > 42 ? 2 : 1; for (let i = 0; i < n; i++) foe(4, n > 1 ? W * (.27 + i * .46) : R(W - 110, 110), -80, { stay: 5, gun: 1.1 + i * .6 }); for (let i = 0; i < NL() - 1; i++) foe(0, LANE(i) + 39, -190 - i % 2 * 30); return 1.2 },
  // 복어: 혼자 화면 절반을 막고, 터지면 둘레를 모두 휩쓴다
  puff() { const c = R(W - 130, 130); foe(5, c, -110, { sp: .62 }); for (let i = 0; i < 7; i++) { const a = i / 7 * 6.28; foe(i % 2 ? 1 : 0, cl(c + Math.cos(a) * 150, 26, W - 26), -110 + Math.sin(a) * 140, { sp: .62 }) } text(W / 2, H * .3, '큰 복어다!', '#ffe14a', 30); return 1.7 }
};
const PLAN = ['swarm', 'wall', 'arrow', 'hawk', 'swarm', 'puff', 'wall', 'kite'], POOL = ['wall', 'stairs', 'swarm', 'arrow', 'hawk', 'kite', 'puff', 'ring', 'cross', 'pincer', 'meteor'];
function row() {
  const L = S.lv < 0 ? null : STAGES[S.lv], n = S.rows = (S.rows || 0) + 1; let k = (L ? L.first : PLAN)[n - 1];
  if (!k) { const pool = (L ? L.pool : POOL).filter(x => x !== S.lastF && !(x === 'puff' && n - (S.lastP || 0) < 5) && !(x === 'kite' && S.foes.some(f => f.k === 4))); k = pool[R(pool.length) | 0] }
  S.lastF = k; if (k === 'puff') S.lastP = n;
  if (!L && n > 7 && R() < .35) { const d = R() < .5 ? -1 : 1; foe(2, d < 0 ? -60 : W + 60, H * R(.34, .2), { vx: -d * 165, sp: .4 }) }
  const m = S.foes.length, w = FORM[k]();
  // 발사 장치를 들고 오는 적: 반짝이는 고리로 알아본다
  if (S.nextItem <= 0) { const c = S.foes.slice(m).filter(f => f.k < 3 && !f.vx); if (c.length) { c[R(c.length) | 0].item = pickItem(); S.nextItem = R(11, 8) } }
  return w;
}
// 발사 장치 일곱(기본 다트에 더해진다)과 도움 물건 넷. 같은 장치를 또 먹으면 3단계까지 세진다
const WEP = { fan: ['부채', '#7ac51f'], ddak: ['왕딱지', '#4a63e0'], bolt: ['번개', '#ffb21f'], boom: ['부메랑', '#12b8a4'], rocket: ['폭죽', '#ff4a2a'], pin: ['팔랑개비', '#ffc21f'], ribbon: ['리본 빛줄기', '#38b6ff'] };
const HELP = { shield: ['연꽃 방패', '#12b8a4'], magnet: ['자석', '#9a5cff'], star: ['별 돌진', '#ffd21f'], bell: ['방울', '#ffd21f'] };
const ART = { fan: 'it_fan', ddak: 'it_ddak', bolt: 'it_bolt', boom: 'it_boom', rocket: 'it_rocket', pin: 'it_pin', ribbon: 'it_ribbon', shield: 'it_shield', magnet: 'it_magnet', star: 'it_star', bell: 'it_bell' };
function pickItem() { const W1 = Object.keys(WEP), n = S.itemN = (S.itemN || 0) + 1; if (n === 1 || n % 2 === 0) { if (S.wep && S.wl < 3 && R() < .4) return S.wep; const o = W1.filter(k => k !== S.wep && k !== S.lastW); return S.lastW = o[R(o.length) | 0] } const h = Object.keys(HELP).filter(k => k !== S.lastH && !(k === 'shield' && S.shield)); return S.lastH = h[R(h.length) | 0] }
function take(k) {
  const w = WEP[k], c = (w || HELP[k])[1], n = (w || HELP[k])[0]; S.sq = 1.4; S.zoom = Math.max(S.zoom, .5); S.rings.push({ x: S.x, y: S.y, r: 16, a: 1.2, s: 1 }); burst(S.x, S.y, [c, '#fff', '#ffe14a'], 26, 460); Snd.item(Object.keys(ART).indexOf(k)); buzz(25);
  if (w) { S.wl = S.wep === k ? Math.min(3, S.wl + 1) : Math.max(1, S.wep ? S.wl : 1); S.wep = k; S.wt = 0; text(W / 2, H * .42, n + (S.wl > 1 ? ' ' + S.wl + '단계!' : '!'), c, 38) }
  else { text(W / 2, H * .42, n + '!', c, 36); if (k === 'shield') S.shield = 1; if (k === 'magnet') S.magnet = 10; if (k === 'star') { S.gauge = 100; S.arm = .15 } if (k === 'bell') { S.balls = []; S.cols = []; flash(.35); Snd.bell(); for (let i = 0; i < 3; i++) S.rings.push({ x: S.x, y: S.y, r: 20 + i * 60, a: 1.6, s: 1 }); wave(S.x, S.y - 160, 420, { n: 0, r: 0 }, 14 + S.pow * 4) } }
}
// 번쩍임은 화면 전체와 보스를 합쳐 0.5초에 한 번까지만(1초에 두 번). 아이들 눈을 지키는 줄이라 풀지 않는다
const flare = () => S.t - (S.flareT ?? -9) >= .5 && (S.flareT = S.t, true), flash = a => { if (flare()) S.flash = a };
// 작은 적의 흰빛도 화면을 통틀어 0.5초에 네 마리까지만
const glint = () => { if (S.t - (S.gliT ?? -9) >= .5) { S.gliT = S.t; S.gliN = 0 } return S.gliN++ < 4 };
const inn = f => f.y > TOP + 64; // 위쪽 표시 줄 아래로 내려온 적만 맞는다
const near1 = (x, y, not, far = 1e9) => { let b = null, bd = far; for (const f of S.foes) if (!f.dead && !f.away && inn(f) && f.y < S.y + 10 && !(not && not.includes(f))) { const d = Math.hypot(f.x - x, f.y - y); if (d < bd) { bd = d; b = f } } return b };
const bossHit = (n, x, y, big) => { const b = S.boss; if (!b || b.y < 20 || b.hp <= 0) return; b.hp -= n; if (!b.cr && flare()) b.hit = 1; if (S.t - (b.sqT ?? -9) > .4) { b.sqT = S.t; b.sq = .94; b.y -= big ? 7 : 3 } Snd.hit(1); S.sparks.push({ x, y, z: big ? 60 : 34, t: 0, r: R(1.5) }); burst(x, y, ['#fff', b.B.c[0]], 2, 240); gauge(.35); const fo = Math.ceil(b.hp / b.max * 3); if (fo < b.fold && fo > 0) { b.fold = fo; b.torn = 1; { const o = Art[b.B.art]; if (!b.cr) b.cr = Crack.make(o, cl(x - b.x, -o.w * .2, o.w * .2), o.h * .12); b.cr.stage = 3 - fo; b.cr.t = 0; Snd.crack() } S.stop = .14; S.slow = .28; b.y -= 26; S.shake = 1; S.zoom = 1; Snd.boom(); shove(b.x, b.y, 420, 700); burst(b.x, b.y, b.B.c, 50, 620); for (let i = 0; i < 4; i++) S.pick.push({ x: b.x + R(90, -90), y: b.y, vx: R(120, -120), vy: -160, r: 0 }); if (fo === 1) S.items.push({ x: b.x, y: b.y + 30, k: pickItem(), t: 0 }) } };
const inBoss = (x, y, e = 0) => { const b = S.boss; return b && b.y > 20 && Math.abs(b.x - x) < b.B.rx + e && Math.abs(b.y - y) < b.B.ry + e };
function weapon(dt) {
  const k = S.wep, L = S.wl, P2 = S.pow; if (!k || S.dash > 0) { S.beam = 0; return } S.wt -= dt;
  if (k === 'pin') { S.orb += dt * (4.2 + L * .5); const n = L + 1, rr = 74; for (let i = 0; i < n; i++) { const a = S.orb + i / n * 6.28, x = S.x + Math.cos(a) * rr, y = S.y - 30 + Math.sin(a) * rr; for (const b of S.balls) if (b.s && Math.hypot(b.x - x, b.y - y) < 30) { b.dead = 1; burst(b.x, b.y, ['#ff2d78', '#fff'], 5, 220) } if (S.wt <= 0) { for (const f of S.foes) if (!f.dead && !f.away && inn(f) && Math.hypot(f.x - x, f.y - y) < RX[f.k] + 26) hit(f, 4 + P2 * 2, null, x, y); if (inBoss(x, y, 20)) bossHit(4 + P2, x, y) } } if (S.wt <= 0) { S.wt = .16; for (const d of n > 2 ? [-1, 0, 1] : [-1, 1]) if ((S.pinN = (S.pinN || 0) + 1) % 2) S.shots.push({ x: S.x + d * 40, y: S.y - 40, vx: d * 90, vy: -760, p: P2, kind: 'pin' }) } return }
  if (k === 'ribbon') { S.beam = 14 + L * 7; if (S.wt <= 0) { S.wt = .09; const w = S.beam, top = S.boss && Math.abs(S.boss.x - S.x) < S.boss.B.rx ? S.boss.y : 0; Snd.beam(); for (const f of S.foes) if (!f.dead && !f.away && f.y < S.y - 20 && inn(f) && Math.abs(f.x - S.x) < RX[f.k] + w * .6) hit(f, 1 + P2 * .7 + L * .4, null, f.x, f.y + RY[f.k] * .5); if (top) bossHit(1 + P2 * .7 + L * .4, S.x, top + 40) } return }
  if (S.wt > 0) return;
  if (k === 'fan') { S.wt = .34; const n = 3 + L * 2; for (let i = 0; i < n; i++) { const a = (i / (n - 1) - .5) * 1.5; S.shots.push({ x: S.x, y: S.y - 34, vx: Math.sin(a) * 760, vy: -Math.cos(a) * 760, p: P2 + 1, kind: 'fan', l: .55 }) } Snd.fire('fan') }
  if (k === 'ddak') { S.wt = .62 - L * .08; const n = L > 2 ? 2 : 1; for (let i = 0; i < n; i++) S.shots.push({ x: S.x + (n > 1 ? (i - .5) * 60 : 0), y: S.y - 42, vx: 0, vy: -640, p: 5 + P2 * 2 + L * 2, big: 1, got: [], kind: 'ddak', z: 1 + L * .16 }); S.kick = 1.6; Snd.fire('ddak') }
  if (k === 'boom') { S.wt = 1 - L * .1; for (const d of L > 1 ? [-1, 1] : [S.bmD = -(S.bmD || 1)]) S.shots.push({ x: S.x, y: S.y - 30, vx: d * 190, vy: -780, p: 4 + P2 * 2, big: 1, got: [], kind: 'boom', back: 1, d, t: 0 }); Snd.fire('boom') }
  if (k === 'rocket') { S.wt = .8 - L * .1; for (let i = 0; i < L; i++) { const d = L === 1 ? (S.rkD = -(S.rkD || 1)) : i - (L - 1) / 2; S.shots.push({ x: S.x + d * 30, y: S.y - 6, vx: d * 300, vy: -300, p: 5 + P2 * 2, home: 1, kind: 'rocket' }) } Snd.fire('rocket') }
  if (k === 'bolt') { let x = S.x, y = S.y - 40, got = []; const pts = [[x, y]]; let n = 2 + L * 2; while (n--) { const f = near1(x, y, got, got.length ? 190 : 620); if (!f) break; got.push(f); x = f.x; y = f.y; pts.push([x, y]) } if (got.length || S.boss) { S.wt = .42; if (S.boss && pts.length < 4) { pts.push([S.boss.x, S.boss.y + 40]); bossHit(6 + P2 * 2 + L * 2, S.boss.x, S.boss.y + 40, 1) } for (const f of got) hit(f, 4 + P2 * 1.5 + L, null); S.zap.push({ p: pts, t: 0 }); Snd.fire('bolt') } else S.wt = .1 }
}
// 90초까지 빨라지고 그 뒤로는 배치로 어려워진다. 줄 사이 거리는 거의 그대로 두고 생각할 시간만 줄인다
const curve = (t, a) => { for (let i = 1; i < a.length; i++) if (t < a[i][0]) return lerp(a[i - 1][1], a[i][1], (t - a[i - 1][0]) / (a[i][0] - a[i - 1][0])); return a[a.length - 1][1] };
const speed = () => DF().sp * curve(age(), [[0, 170], [10, 180], [20, 215], [40, 270], [60, 325], [90, 390]]) * (S.dash > 0 ? 3 : 1);
const every = () => DF().gap * curve(age(), [[0, 1.2], [10, 1.3], [20, 1.3], [40, 1.15], [60, 1.02], [90, .88]]);

const FC = { wide: '#12b886', pow: '#7a4fe0', rate: '#ff8a1f' };
// 연쇄: 마지막 겹이 터지면 색종이가 퍼져 옆 적의 겹도 벗긴다. 가까이서 터뜨릴수록 넓게 퍼진다
function wave(x, y, r, ch, p) { S.waves.push({ x, y, r, ch, p, t: .06 }) }
// 터진 자리에서 옆 적이 바깥과 위로 밀려난다. 아래(나에게)로는 밀지 않는다
function shove(x, y, r, v) { for (const f of S.foes) { if (f.dead || f.away || f.k === 5) continue; const dx = f.x - x, dy = f.y - y, d = Math.hypot(dx, dy) || 1; if (d < r) { const q = (1 - d / r) * v / (f.k > 2 ? 2 : 1); f.kx = (f.kx || 0) + dx / d * q; f.ky = (f.ky || 0) + Math.min(0, dy / d) * q - q * .25 } } }
const buzz = n => { try { navigator.vibrate && navigator.vibrate(n) } catch (e) {} };
const stop = (t, gap = .12) => { if (S.t - (S.lastStop || -9) > gap) { S.stop = t; S.lastStop = S.t } };
// 지금까지 모은 점수(판을 깨기 전). 남은 체력과 통과 시간 점수는 깬 뒤에 더한다
const run = () => ({ lv: S.lv, d: S.d, win: S.lv >= 0 && S.bossDone ? 1 : 0, kp: S.kp, kills: S.kills, hurts: S.hurts, time: Math.round(S.clk * 10) / 10, sc: S.sc, pct: Math.min(100, Math.round(S.kills / Math.max(1, S.spawn) * 100)), boss: S.bossW, dist: S.lv < 0 ? Math.floor(S.dist) : 0 });
const points = () => { const q = Score.parts({ ...run(), win: 0 }); return q.kill + q.paper + (q.high || 0) + (q.boss || 0) };
function kill(f, dashed, ch) {
  if (f.dead) return; f.dead = 1; ch = ch || { n: 0, r: 0 }; ch.n++; ch.x = f.x; ch.y = f.y; ch.t = .22; if (!S.chains.includes(ch)) S.chains.push(ch); S.kills++; S.combo++; S.comboT = 1.6;
  const d = S.y - f.y, m = dashed ? 1 : d < 120 ? 5 : d < 190 ? 3 : d < 300 ? 2 : 1, huge = f.k === 5, big = m >= 5 || f.k >= 3, c = Art.tint[f.k], late = S.lv >= 0 && S.boss && S.clk > Score.par(S.lv), pt = late ? 0 : Math.round(Score.foe(f.k, S.d) * Score.combo(S.combo) * (m >= 5 ? Score.near : 1)); S.kp += pt; if (m > 1) S.lift = Math.max(S.lift || 0, m * .1);
  if (huge) { shatter(f, ch); shove(f.x, f.y, 330, 900); S.slow = .3; wave(f.x, f.y, 270, ch, 99); S.stop = .15; S.lastStop = S.t; S.shake = .7; S.zoom = 1; flash(.55); S.balls = S.balls.filter(b => b.t > 0); S.rings.push({ x: f.x, y: f.y, r: 40, a: 1.4, s: 1 }); text(f.x, f.y, '펑! +' + pt, '#ffe14a', 50); Snd.boom(); buzz(60); gauge(16); for (let i = 0; i < 6; i++) S.pick.push({ x: f.x + R(60, -60), y: f.y, vx: R(140, -140), vy: -200, r: 0 }) }
  else {
    if (ch.n === 1) ch.r = m >= 5 ? 130 : m === 3 ? 108 : m === 2 ? 84 : 0; if (ch.r && !dashed) wave(f.x, f.y, ch.r, ch);
    // 맞은 적은 구겨진 채 튕겨 날아가 다른 적을 친다
    if (f.k > 1 || f.cr) shatter(f, ch); else if (m > 1 || dashed || R() < .4) S.fly.push({ x: f.x, y: f.y, vx: (dashed ? Math.sign(f.x - S.x || 1) * R(620, 260) : cl((f.x - S.x) * 5, -260, 260) + R(170, -170)), vy: -R(880, 640), k: f.k, r: 0, vr: R(20, 11) * (R() < .5 ? -1 : 1), t: 0, n: 3, ch });
    shove(f.x, f.y, big ? 170 : 105, big ? 620 : 330);
    if (big) { stop(.07); S.zoom = Math.max(S.zoom, .5); buzz(18); if (m >= 5 && !dashed && S.t - (S.lastSlow ?? -9) > .8) { S.lastSlow = S.t; S.slow = .13; S.kick = 2.4; Snd.close() } } else stop(.03, .1);
    S.shake = Math.min(1, Math.max(S.shake, dashed ? .55 : 0) + (big ? .4 : .2));
  }
  if (f.item) { S.items.push({ x: f.x, y: f.y, k: f.item, t: 0 }); S.rings.push({ x: f.x, y: f.y, r: 14, a: 1.3, s: 1 }) }
  Snd.pop(S.combo, big);
  burst(f.x, f.y, [c, Art.lit(c, .45), c, Art.lit(c, -.2)], huge ? 20 : f.k > 1 || f.cr ? 5 : big ? 14 : 10, huge ? 760 : big ? 480 : 340);
  if (!huge && S.rings.length < 6) S.rings.push({ x: f.x, y: f.y, r: 12, a: 1, s: big }); S.sparks.push({ x: f.x, y: f.y, z: huge ? 110 : big ? 80 : 54, t: 0, r: R(1.5) });
  if (f.go && !dashed) { text(f.x, f.y, '받아쳤다!', '#ffe14a', 32); gauge(14) } else if (m >= 5 && !dashed && !huge) { text(f.x, f.y, '코앞! +' + pt, '#ffe14a', 27); gauge(7) }
  gauge(1.7); if (!huge && R() < .22 + f.k * .1) S.pick.push({ x: f.x, y: f.y, vx: R(60, -60), vy: -120, r: 0 });
}
// 겹이 깎일 만큼 때린다. 맞을 때마다 뒤로 밀리고 금이 간다
// 금: 체력의 3분의 1이 깎일 때마다 한 단계. 조각에 맞으면 성한 적은 금이 가고, 금 간 적은 바로 부서진다
function crack(f, stage, x, y) {
  const o = Art.foes[f.k]; if (!f.cr) f.cr = Crack.make(o, cl((x - f.x) * .7, -o.w * .28, o.w * .28), cl((y - f.y) * .7, -o.h * .28, o.h * .28));
  if (f.cr.stage >= stage) return; f.cr.stage = stage; f.cr.t = 0; Snd.crack(); buzz(8); stop(.033, .09);
}
function shatter(f, ch) {
  const o = Art.open[f.k] || Art.foes[f.k], c = f.cr || Crack.make(o, 0, 0), up = f.k === 5 ? 420 : 300;
  for (const p of Crack.shards(o, c)) { const a = Math.atan2(p.my - c.y, p.mx - c.x), v = R(up, up * .6); S.shards.push({ p, x: f.x + p.mx, y: f.y + p.my, vx: Math.cos(a) * v + (f.x - S.x) * .5, vy: Math.sin(a) * v * .7 - R(260, 140), r: 0, vr: R(7, -7), t: 0, ch }) }
  if (S.shards.length > 48) S.shards.splice(0, S.shards.length - 48);
  if (f.k > 2) S.bow.push({ x: f.x, y: f.y, k: f.k, t: 0, d: f.x < W / 2 ? -1 : 1 });
}
function hit(f, n, ch, x = f.x, y = f.y) {
  const lay = Math.ceil(f.hp / f.max * 3), c = Art.tint[f.k]; f.hp -= n; if (!f.cr && S.t - (f.lit ?? -9) > .5 && (f.k < 4 ? glint() : flare())) { f.lit = S.t; f.hit = 1 } if (f.k < 4) f.sq = .8; else if (S.t - (f.sqT ?? -9) > .4) { f.sqT = S.t; f.sq = f.k === 5 ? .93 : .88 } f.tw = cl((f.x - x) / RX[f.k], -1, 1) * (f.k > 3 ? .1 : .3); if (!f.go) f.y -= KB[f.k]; S.sparks.push({ x, y, z: 30, t: 0, r: R(1.5) });
  if (f.hp <= 0) return kill(f, 0, ch); Snd.hit(f.k > 3); { const g3 = 3 - Math.ceil(f.hp / f.max * 3); if (g3 > 0) crack(f, g3, x, y) }
  if (Math.ceil(f.hp / f.max * 3) < lay) { burst(x, y, [c, '#fffaf0'], 4, 300); f.sq = f.k > 3 ? .84 : .64; S.shake = Math.min(1, S.shake + .12); stop(.02, .09) } else burst(x, y, ['#fff', c], 2, 220);
}
function hurt(by = '') {
  if (S.dash > 0 || S.safe > 0 || S.mode !== 'play' || S.glide > 0 || S.win) return;
  if (S.shield) { S.shield = 0; S.safe = 1.2; S.stop = .06; S.shake = .7; Snd.guard(); burst(S.x, S.y, ['#12b8a4', '#fff'], 26, 420); S.rings.push({ x: S.x, y: S.y, r: 24, a: 1.5, s: 1 }); text(S.x, S.y - 70, '방패가 막았다!', '#9ff5e6', 26); S.balls = S.balls.filter(b => b.t > 0); return }
  S.hurts++; if (Q.has('bot')) (window.__hurt ||= []).push(by); S.stop = .1; S.shake = 1; flash(.5); S.combo = 0; Snd.tear(); burst(S.x, S.y, ['#fff', '#dfe6ff', '#bcd0ff'], 26, 420);
  S.wide > 1 && S.wide--; if (S.wl > 1) S.wl--;
  for (const f of S.foes) f.away = 1; S.balls = []; S.gates = []; S.cols = []; S.wind = null; buzz(80);
  if (S.lives <= 0) return end();
  S.lives--; S.glide = 1.6; S.pick = []; for (let i = 0; i < 14; i++) S.bits.push({ x: S.x, y: S.y, fold: i / 14, r: 0, vr: 6, f: i, vf: 9, s: 9, c: i % 2 ? '#f0a81f' : '#ff8a5c', t: 0, l: 1.6, tri: i % 2 }); if (S.boss) S.boss.wait = 2.4;
}
function end() { S.mode = 'over'; S.over = 0; Snd.over(); if (S.lv < 0) { const a = alt(S.dist); S.isBest = a > save.best[S.d]; if (S.isBest) save.best[S.d] = a } done(); setTimeout(() => S.mode === 'over' && UI.over(), Q.has('step') ? 0 : 900) }
function clear() { S.mode = 'clear'; const p = S.kills / Math.max(1, S.spawn); S.pct = Math.min(100, Math.round(p * 100)); S.stars = [1, S.hurts ? 0 : 1, S.pct >= 80 ? 1 : 0]; const n = S.stars[0] + S.stars[1] + S.stars[2], a = save.st[S.lv] = save.st[S.lv] || [0, 0, 0]; a[S.d] = Math.max(a[S.d], n); done(); UI.clear() }
// 한 판이 끝나면 점수를 매겨 남긴다
function done() { const r = S.run = run(); r.parts = Score.parts(r); r.score = Score.total(r); const a = save.pt[S.lv] = save.pt[S.lv] || [0, 0, 0]; S.was = Math.max(...a); S.top = r.score > S.was; a[S.d] = Math.max(a[S.d], r.score); keep(); if (!Q.has('bot') || Q.has('net') && location.hostname === '127.0.0.1') S.sent = Net.record(r) }
// ───── 적 탄과 보스 ─────
const bul = (x, y, a, v) => S.balls.push({ x, y, t: 0, k: 0, s: 1, vx: Math.cos(a) * v * DF().bul, vy: Math.sin(a) * v * DF().bul });
const col = (x, w = 30, t = 1) => S.cols.push({ x: cl(x, w, W - w), w, t: t * DF().warn, on: 0, seed: R(9) });
function spawnBoss(kind, hard) { const B = BOSS[kind], a = Math.min(75, age()), hp = Math.round((520 + a * 14) * DF().hp * (hard ? 1.25 : S.lv ? 1 : .85)); S.boss = { kind, B, hard, x: W / 2, y: -160, hp, max: hp, t: 0, hit: 0, sq: 1, wait: 1.4, fold: 3, n: 0, r: 0 }; S.bossN++; S.wind = null; text(W / 2, H * .42, B.n + (hard ? ' 다시 나타났다!' : ' 나타났다!'), '#ffe14a', 32); Snd.boss() }
function think(b, dt) {
  const last = b.fold < 2, N = q => Math.max(1, Math.round(q * DF().n)); b.r += dt * (b.kind === 'pin' ? (b.spin > 0 ? 1.5 : .8 + (3 - b.fold) * .35) : 0);
  if (b.spin > 0) { b.spin -= dt; if ((b.sg = (b.sg || 0) - dt) <= 0) { b.sg = (b.hard ? .17 : .21) / Math.min(1.15, DF().n); b.sa = (b.sa || 0) + .47; Snd.spit(); for (let i = 0; i < (last ? 3 : 2); i++) { const a = b.sa + i * 6.283 / (last ? 3 : 2); bul(b.x + Math.cos(a) * 50, b.y + Math.sin(a) * 50, a, 185) } } }
  if (b.suck > 0) { b.suck -= dt; S.px += (b.x - S.px) * Math.min(1, dt * .9) }
  if ((b.wait -= dt) > 0 || S.glide > 0) return; const n = ++b.n % 3; b.sq = 1.16; b.wait = (last ? 1.55 : 2) * (DF().gap + .05) * (S.lv ? 1 : 1.3);
  if (b.kind === 'cloud') {
    if (n === 1) { col(S.x); if (b.hard || last) { col(S.x + (S.x < W / 2 ? 1 : -1) * 120, 30, 1.25) } if (b.hard && last) col(W - S.x, 30, 1.5); Snd.charge(); b.wait += .7 }
    // 첫 판은 처음 하는 아이도 깨야 한다: 탄 셋만 넓게, 천천히
    else if (n === 2 && !S.lv) { for (const i of [-1, 0, 1]) bul(b.x + i * 60, b.y + 60, 1.571 - i * .32, 165); Snd.spit() }
    else if (n === 2) { const m = N(b.hard ? 7 : 5), g0 = R(m) | 0; for (let i = 0; i < m; i++) if (i !== g0) bul(b.x + (i / (m - 1) - .5) * 190, b.y + 60, 1.571 + (i / (m - 1) - .5) * .7, 215); Snd.spit() }
    else for (let i = 0; i < (S.lv ? 7 : 5); i++) foe(0, W / 2, b.y + 30 - i * 26, { x0: W / 2, amp: W * .36, ph: i * .42 })
  } else if (b.kind === 'pin') {
    if (n === 1) { b.spin = b.hard ? 2.2 : 1.7; b.wait += 1.6; Snd.gust() }
    else if (n === 2) { S.wind = { t: 3, d: R() < .5 ? -1 : 1 }; Snd.gust(); for (let i = 0; i < NL(); i++) foe(i % 2, LANE(i), -40 - i * 26) }
    else { const a = Math.atan2(S.y - b.y, S.x - b.x), m = N(b.hard ? 5 : 3); for (let i = 0; i < m; i++) bul(b.x, b.y + 40, a + (i - (m - 1) / 2) * .22, 280); Snd.spit() }
  } else if (b.kind === 'whale') {
    if (n === 1) { const m = N(b.hard ? 22 : 17), g0 = Math.atan2(S.y - b.y, S.x - b.x) + (R() < .5 ? .3 : -.3); for (let q = 0; q < (last ? 2 : 1); q++) for (let i = 0; i < m; i++) { const a = i / m * 6.283 + q * .1; if (Math.abs(Math.atan2(Math.sin(a - g0), Math.cos(a - g0))) > .24) bul(b.x, b.y + 30, a, 190 + q * 50) } Snd.spit() }
    else if (n === 2) { FORM.meteor(); b.wait += .8 }
    else { b.suck = 1.4; for (const d of [-1, 1]) foe(2, d < 0 ? -60 : W + 60, H * .4, { vx: -d * 130, sp: .3 }); if (b.hard) foe(3, S.x, 60, { dv: 1, aim: 1.1 }); Snd.gust() }
  } else {
    if (n === 0) for (const d of [-1, 1]) foe(3, W / 2 + d * 120, 60, { dv: 1, aim: (.9 + (d > 0 ? .5 : 0)) * DF().warn });
    else if (n === 1) { const c = NL(), gap = R(c - 1) | 0; for (let i = 0; i < c; i++) if (i !== gap) foe(i % 2 ? 0 : 1, LANE(i), b.y + 40, { sq: .6 }) }
    else { Snd.spit(); const a = Math.atan2(S.y - b.y, S.x - b.x), m = N(b.hard ? 9 : 7); for (let i = 0; i < m; i++) bul(b.x, b.y + 50, a + (i - (m - 1) / 2) * .2, 300) }
  }
}
function tick(dt) {
  S.t += dt; S.sway += dt; if (S.mode === 'play' && !S.win && !(S.lv >= 0 && S.bossDone)) S.clk += dt; { const n = points(); S.pt = n - S.pt < 2 ? n : S.pt + (n - S.pt) * Math.min(1, dt * 9) }
  if (S.stop > 0) { S.stop -= dt; S.shake = Math.max(0, S.shake - dt * 1.5); return }
  let k = S.slow > 0 ? .35 : 1; S.slow = Math.max(0, S.slow - dt); const real = dt; dt *= k;
  S.shake = Math.max(0, S.shake - real * 2.6); S.flash = Math.max(0, S.flash - real * 3); S.sq += (1 - S.sq) * Math.min(1, real * 9); S.zoom = Math.max(0, S.zoom - real * 4.5); for (const q of S.sparks) q.t += real; S.sparks = S.sparks.filter(q => q.t < .11).slice(-7);
  for (const b of S.bits) { b.t += dt; if (b.fold !== undefined) { const q = b.t / b.l, a = b.fold * 6.28 + q * 9, d = 130 * Math.sin(Math.min(1, q * 1.02) * 3.14) + 8; b.x = S.x + Math.cos(a) * d; b.y = S.y + Math.sin(a) * d * .7; b.r += b.vr * dt; b.f += b.vf * dt; continue } b.vx *= 1 - 2.2 * dt; b.vy = b.vy * (1 - 2 * dt) + 420 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.r += b.vr * dt; b.f += b.vf * dt }
  S.bits = S.bits.filter(b => b.t < b.l); for (const t of S.txt) t.t += real; S.txt = S.txt.filter(t => t.t < .8);
  for (const r of S.rings) { r.r += (r.s ? 520 : 340) * real; r.a -= real * 3.6 } S.rings = S.rings.filter(r => r.a > 0);
  if (S.banner && (S.banner.t += real) > 2.6) S.banner = null;
  // 비행기: 손가락에 바로 붙고(60ms), 기울기와 꼬리는 늦게 따라온다
  if (S.mode === 'play') { if (keys.ArrowLeft) S.px = Math.max(24, S.px - 430 * real); if (keys.ArrowRight) S.px = Math.min(W - 24, S.px + 430 * real); if (keys.ArrowUp) S.py = Math.max(topY(), S.py - 400 * real); if (keys.ArrowDown) S.py = Math.min(lowY(), S.py + 400 * real); if (Q.has('bot')) bot() }
  const ox = S.x; S.x += (S.px - S.x) * Math.min(1, real * (S.glide > 0 ? 9 : 26)); S.vx = real ? (S.x - ox) / real : 0; { const oy = S.y; S.y += ((S.mode === 'play' ? S.py : homeY()) - S.y) * Math.min(1, real * (S.glide > 0 ? 9 : 26)); S.vy += ((real ? (S.y - oy) / real : 0) - S.vy) * Math.min(1, real * 14) } if (S.mode === 'play' && !save.mv && fwd() > .45) { save.mv = 1; keep(); text(S.x, S.y - 80, '앞에서 쏘면 더 세요!', '#ffe14a', 24) } S.lean += (cl(S.vx / 900, -.5, .5) - S.lean) * Math.min(1, real * 12);
  let a = { x: S.x, y: S.y + (S.glide > 0 ? 12 : 20) }; S.tail.forEach((p, i) => { const tx = a.x + Math.sin(S.sway * 7 - i * .7) * (1 + i * .35), ty = a.y + 7; p.x += (tx - p.x) * Math.min(1, real * 24); p.y += (ty - p.y) * Math.min(1, real * 34); a = p });
  for (const q of S.zap) q.t += real; S.zap = S.zap.filter(q => q.t < .16); if (S.mode === 'menu') { S.px = W / 2 + Math.sin(S.t * .7) * W * .2; return }
  S.gnd += (0 - S.gnd) * Math.min(1, real * 7);
  if (S.mode === 'over' || S.mode === 'clear') { S.over += real; for (const f of S.foes) f.y -= 60 * real; return }

  if (S.arm > 0 && (S.arm -= dt) <= 0) { if (S.glide > 0) S.arm = .1; else { dash(); text(S.x, S.y - 80, '돌진!', '#ffe14a', 34) } }
  S.lift = Math.max(0, (S.lift || 0) - dt); S.boost = Math.max(0, (S.boost || 0) - real * .8); S.safe = Math.max(0, S.safe - dt);
  if (S.win > 0) { S.win -= real; S.boost = 1; S.dist += dt * 300; if (S.win <= 0) { S.win = 0; clear(); return } }
  S.ang += dt; S.magnet = Math.max(0, S.magnet - dt); S.nextItem -= dt; if (S.lv >= 0 && S.tm < .1) S.tm = .1;
  if (S.lv < 0) S.dist += dt * (S.dash > 0 ? 430 : 105 + Math.min(75, S.dist * .009)) * (S.lift > 0 ? 1.6 : 1) * (S.boss ? .12 : 1) * (1 + fwd() * .5);
  else { const L = STAGES[S.lv], a = ZONES[S.lv][0], b = S.lv < 7 ? ZONES[S.lv + 1][0] - 520 : a + 4200; S.prog = Math.min(1, (S.prog || 0) + (S.boss ? 0 : dt * (S.dash > 0 ? 2.2 : 1 + fwd() * .25) / L.T)); if (!S.win) S.dist = lerp(a, b, S.prog) }
  if (!S.boss) S.tm += dt;
  const z = zone(S.dist); if (S.lv < 0 && z !== S.z) { banner(z); Snd.play(S.boss ? 2 : 1, z) }
  if (S.lv < 0 && S.passed < FLAGS.length && S.dist > FLAGS[S.passed][0]) { const f = FLAGS[S.passed++]; text(W / 2, H * .36, `${f[1]} 기록을 넘었어요!`, f[2], 26); Snd.stage(); burst(W / 2, H * .3, [f[2], '#fff'], 26, 420) }
  if (S.comboT > 0 && (S.comboT -= dt) <= 0) S.combo = 0;

  if (S.glide > 0) {
    if ((S.glide -= dt) <= 0) { S.glide = 0; S.safe = 1.4; S.sq = 1.4; flash(.5); Snd.gate(); text(S.x, S.y - 80, '다시 접었다!', '#ffe14a', 30); burst(S.x, S.y, ['#fff', '#ffe14a', '#f03a24'], 24, 420); S.nextRow = .7 }
  } else {
    // 발사: 기본 다트는 늘 나가고, 발사 장치가 그 위에 더해진다
    if (S.dash <= 0 && !S.win && (S.fire -= dt) <= 0) {
      S.fire = .115 / S.rate; const n = S.wide, fan = n > 2 ? 34 : 0;
      for (let i = 0; i < n; i++) { const o = i - (n - 1) / 2; S.shots.push({ x: S.x + o * 15, y: S.y - 36 + Math.abs(o) * 8, vx: o * fan, vy: -980, p: S.pow * (1 + fwd() * .5) }) }
      S.kick = Math.max(S.kick, 1); Snd.shot()
    }
    if (!S.win) weapon(dt);
    if (S.dash > 0) { S.dash -= dt; if (S.dash <= 0) { S.safe = .9; S.dash = 0; S.rings.push({ x: S.x, y: S.y, r: 30, a: 1.6, s: 1 }); for (const f of S.foes) if (f.y > 0) kill(f, 1); S.balls = [] } }
    if (!S.boss) {
      if ((S.nextRow -= dt * (S.dash > 0 ? 2.6 : 1)) <= 0) S.nextRow = S.win || (S.lv >= 0 && S.prog > .97) ? 9 : row() * every()
      if ((S.nextGate -= dt) <= 0 && !S.win) {
        S.nextGate = 13; S.nextRow += 1.3; let l, r2; const q = S.gateN++;
        if (q % 2) { const o = Object.keys(WEP).filter(k => k !== S.wep).sort(() => R() - .5); l = S.wep && S.wl < 3 ? S.wep : o[1]; r2 = o[0]; if (R() < .5) [l, r2] = [r2, l]; l = [l, WEP[l][0], 1]; r2 = [r2, WEP[r2][0], 1] }
        else { const o = [['wide', '넓게'], ['pow', '세게'], ['rate', '빠르게']], a = (q >> 1) % 3; l = o[a]; r2 = o[(a + 1) % 3] }
        S.gates.push({ y: -70, l, r: r2 })
      }
      if (S.lv >= 0 ? S.prog >= 1 && !S.bossDone && !S.win && !S.gates.length : S.dist > S.nextBoss) { if (S.lv >= 0) spawnBoss(STAGES[S.lv].boss, S.lv > 3); else { spawnBoss(['dragon', 'cloud', 'pin', 'whale'][S.bossN % 4], S.bossN > 3); S.nextBoss = S.dist + 5200 } }
    }
    if ((S.nextBall -= dt) <= 0 && S.dash <= 0) { S.nextBall = S.boss ? R(5.5, 3.6) : (R(4.6, 2.6) - Math.min(1.2, age() / 60)) * (S.lv < 0 ? 1 : STAGES[S.lv].ball) * DF().gap; if (!S.win && (!S.boss || S.boss.kind === 'dragon')) S.balls.push({ x: S.x, y: -60, t: .95 * DF().warn, k: 0 }) }
  }
  S.kick = Math.max(0, (S.kick || 0) - dt * 14);
  if (!S.boss && !S.win && S.glide <= 0 && !S.wind && (S.nextWind -= dt) <= 0) { S.wind = { t: 4, d: R() < .5 ? -1 : 1 }; S.nextWind = S.lv < 0 ? R(30, 22) : STAGES[S.lv].wind * R(1.2, .9); text(W / 2, H * .36, '돌풍이다!', '#7dffb0', 34); Snd.gust() }
  if (S.wind) { S.wind.t -= dt; const q = Math.min(1, S.wind.t, 4 - S.wind.t) * S.wind.d; S.px = cl(S.px + q * 74 * dt, 24, W - 24); for (const f of S.foes) if (f.k < 2 && !f.away) { f.x0 = f.x0 + q * 46 * dt; if (!f.amp) f.x = f.x + q * 46 * dt } if (S.wind.t <= 0) S.wind = null }

  const v = speed();
  for (const f of S.foes) {
    f.w += dt * 9; if (f.tw) f.tw *= Math.max(0, 1 - dt * 13); if (f.kx || f.ky) { const q = Math.max(0, 1 - dt * 9); if (!f.go) { f.x = cl(f.x + f.kx * dt, 10, W - 10); f.x0 += f.kx * dt; f.y += f.ky * dt } f.kx *= q; f.ky *= q } if (f.cr) f.cr.t += dt; f.hit = Math.max(0, f.hit - dt * 9); f.sq += (1 - f.sq) * Math.min(1, dt * 14); if (f.dead) continue;
    if (f.away) { f.y -= 700 * dt; if (f.y < -120) f.dead = 1; continue }
    if (f.dv) {
      if (f.aim > 0) { f.y += (112 + TOP - f.y) * Math.min(1, dt * 5); f.aim -= dt; if (f.aim > .34) f.x += (S.x - f.x) * Math.min(1, dt * 3.4); else if (!f.lock) { f.lock = 1; Snd.warn(3) } if (f.aim <= 0) { f.go = 1; Snd.dive() } }
      else { f.v = Math.min(1150, (f.v || 260) + 2600 * dt); f.y += f.v * dt * (S.dash > 0 ? 1.4 : 1); const o = Math.abs(f.x - S.x); if (!f.near && f.y > S.y + 20) { f.near = 1; if (o < 88 && S.dash <= 0) { S.near++; S.slow = .2; S.lift = .5; gauge(18); Snd.graze(); text(S.x, S.y - 58, '아슬아슬!', '#7dffb0', 28); burst(S.x + (f.x > S.x ? 26 : -26), S.y, ['#7dffb0', '#fff'], 10, 260) } } }
    } else if (f.stay > 0) {
      f.y += (150 + TOP - f.y) * Math.min(1, dt * 2.6); f.x += Math.sin(f.w * .2) * 26 * dt; f.stay -= dt * (S.dash > 0 ? 3 : 1);
      if ((f.gun -= dt) <= 0 && S.dash <= 0 && S.glide <= 0) { f.gun = 1.6 / DF().n; f.sq = 1.3; Snd.spit(); const a = Math.atan2(S.y - f.y, S.x - f.x); for (const o of age() > 40 ? [-.24, 0, .24] : [-.13, .13]) bul(f.x, f.y + 40, a + o, 280) }
    } else {
      f.y += v * dt * (f.sp || 1);
      if (f.orb !== undefined) { f.cy = (f.cy ?? f.y) + v * dt * f.sp; f.orb += dt * 2.4; f.x = cl(f.cx + Math.cos(f.orb) * f.or, 24, W - 24); f.y = f.cy + Math.sin(f.orb) * f.or }
      else if (f.pin) f.x = W / 2 + f.pin * lerp(W / 2 - 28, 26, cl((f.y - H * .1) / (H * .5), 0, 1));
      else if (f.vx) { f.x += f.vx * dt; if (f.vx * (f.x - W / 2) > 0 && Math.abs(f.x - W / 2) > W / 2 + 90) f.dead = 1 } else if (f.amp) f.x = cl(f.x0 + Math.sin(f.y * .011 + f.ph) * f.amp, 26, W - 26);
    }
    if (S.dash > 0 && f.y > S.y - 120 - (f.k === 5 ? 60 : 0) && Math.abs(f.x - S.x) < 125 + (f.k === 5 ? 40 : 0)) kill(f, 1); else if (Math.abs(f.x - S.x) < RX[f.k] * .62 + 13 && Math.abs(f.y - S.y) < RY[f.k] * .62 + 15) hurt('적' + f.k); if (f.y > H + 90) f.dead = 1
  }
  for (const w of S.waves) if ((w.t -= dt) <= 0) { w.dead = 1; S.rings.push({ x: w.x, y: w.y, r: 20, a: .8, s: w.p }); for (const f of S.foes) if (!f.dead && !f.away && inn(f) && Math.hypot(f.x - w.x, f.y - w.y) < w.r + RX[f.k] * .4) hit(f, w.p || Math.ceil(Math.min(f.max, 14) * .5), w.ch) }
  for (const q of S.fly) { q.t += dt; q.x += q.vx * dt; q.y += q.vy * dt; q.vy += 300 * dt; q.r += q.vr * dt; if (q.x < 16 || q.x > W - 16) { q.vx *= -1; q.x = cl(q.x, 16, W - 16) } if (q.t > .06) for (const f of S.foes) if (!f.dead && !f.away && inn(f) && q.last !== f && Math.hypot(f.x - q.x, f.y - q.y) < RX[f.k] + 20) { q.last = f; q.vx = -q.vx * .7 + R(120, -120); stop(.03, .1); hit(f, 5 + S.pow * 2, q.ch, (f.x + q.x) / 2, (f.y + q.y) / 2); if (--q.n <= 0) q.dead = 1; break } if (q.t > 1.1 || q.y < -60) q.dead = 1 }
  for (const q of S.shards) {
    q.t += dt; q.x += q.vx * dt; q.y += q.vy * dt; q.vy += 900 * dt; q.r += q.vr * dt; if (q.t > 1.3 || q.y > H + 120) { q.dead = 1; continue } if (q.t < .07 || q.t > .8) continue;
    const sx = q.x, sy = q.y;
    for (const f of S.foes) if (!f.dead && !f.away && inn(f) && Math.hypot(f.x - sx, f.y - sy) < RX[f.k] + 14) {
      q.dead = 1; burst(sx, sy, ['#fffaf0', Art.tint[f.k]], 5, 260);
      // 셋째로 이어진 것부터는 성한 적도 바로 부서진다. 복어는 늘 한 단계씩만
      if (f.k !== 5 && (f.cr || q.ch.n >= 3)) { stop(.034, .1); f.hp = 0; crack(f, 1, sx, sy); kill(f, 0, q.ch) } else { hit(f, Math.ceil(f.max * (f.k === 5 ? .1 : .34)), q.ch, sx, sy) } break;
    }
  }
  for (const b of S.bow) { b.t += dt; b.y += (b.t < .45 ? 34 : -120) * dt; b.x += b.d * (26 + b.t * 90) * dt; if (b.t > 1.7) b.dead = 1 }
  for (const c of S.chains) if ((c.t -= dt) <= 0) { c.dead = 1; if (c.n >= 3) { text(W / 2, H * .27, `한 번에 ${c.n}장!`, '#ffe14a', 24 + Math.min(20, c.n * 2)); S.bestCh = Math.max(S.bestCh, c.n); S.shake = Math.min(1, S.shake + c.n * .1); gauge(c.n * .8) } }
  for (const s of S.shots) {
    if (s.home) { let b = null, bd = 1e9; for (const f of S.foes) if (!f.dead && !f.away && inn(f) && f.y < S.y - 20) { const d = Math.hypot(f.x - s.x, f.y - s.y); if (d < bd) { bd = d; b = f } } if (b) { const a = Math.atan2(b.y - s.y, b.x - s.x), q = Math.min(1, dt * 9); s.vx += (Math.cos(a) * 820 - s.vx) * q; s.vy += (Math.sin(a) * 820 - s.vy) * q } else if (S.boss) { const q = Math.min(1, dt * 7), a = Math.atan2(S.boss.y - s.y, S.boss.x - s.x); s.vx += (Math.cos(a) * 820 - s.vx) * q; s.vy += (Math.sin(a) * 820 - s.vy) * q } else s.vy -= 900 * dt }
    if (s.back) { s.t += dt; s.vy += 1500 * dt; s.vx -= s.d * 420 * dt; if (s.vy > 0) { if (!s.turn) { s.turn = 1; s.got = [] } s.vx += (S.x - s.x) * 5 * dt; if (s.y > S.y - 10) s.dead = 1 } } if (s.l && (s.l -= dt) <= 0) s.dead = 1;
    s.y += s.vy * dt; s.x += s.vx * dt; if ((s.y < -40 && !s.back) || s.x < -40 || s.x > W + 40 || s.y > H + 40) s.dead = 1; const e = s.big ? 20 * (s.z || 1) : 0;
    for (const f of S.foes) if (!f.dead && !f.away && inn(f) && Math.abs(f.x - s.x) < RX[f.k] + 4 + e && Math.abs(f.y - s.y) < RY[f.k] * .8 + e) { if (s.big) { if (s.got.includes(f)) continue; s.got.push(f); stop(.025, .1); hit(f, s.p, null, s.x, s.y); continue } s.dead = 1; if (s.kind === 'rocket') { boomAt(s); break } hit(f, s.p, null, s.x, s.y); break }
    if (!s.dead && !s.bs && inBoss(s.x, s.y)) { if (s.big) s.bs = 1; else s.dead = 1; if (s.kind === 'rocket') boomAt(s); else bossHit(s.p, s.x, s.y, s.big) } if (s.turn && s.bs === 1) s.bs = s.turn = 2;
  }
  if (S.boss) { const b = S.boss; b.t += dt; if (b.cr) b.cr.t += dt; b.hit = Math.max(0, b.hit - dt * 9); b.sq += (1 - b.sq) * Math.min(1, dt * 12); b.y += (b.B.y + TOP - b.y) * Math.min(1, dt * 1.6); b.x = W / 2 + Math.sin(b.t * .8) * (W / 2 - b.B.rx - 14); if (S.dash > 0 && b.hp > 0) { b.hp -= 95 * dt; if (!b.cr && flare()) b.hit = 1 }
    if (b.hp > 0) think(b, dt); else if (b.end === undefined) { b.end = .75; b.pop = 0; S.safe = 2; S.balls = []; S.cols = []; S.slow = .3; S.stop = .16; S.shake = 1; Snd.boom() }
    else { b.end -= dt; S.safe = Math.max(S.safe, .5); if ((b.pop -= dt) <= 0) { b.pop = .13; const x = b.x + R(b.B.rx, -b.B.rx) * .7, y = b.y + R(b.B.ry, -b.B.ry) * .7; burst(x, y, b.B.c, 9, 420); S.sparks.push({ x, y, z: 70, t: 0, r: R(1.5) }); b.sq = .94; b.y -= 4; S.shake = .8; Snd.pop(14 - Math.ceil(b.end * 8), 1); buzz(14) } }
    if (b.end <= 0) { S.boss = null; S.bossDone = true; S.bossW++; S.zoom = 1; Snd.boom(1); buzz(120); S.stop = .4; S.shake = 1; flash(.8); S.balls = []; S.cols = []; for (let i = 0; i < 4; i++) S.rings.push({ x: b.x + R(80, -80), y: b.y + R(40, -40), r: 10 + i * 30, a: 1.5, s: 1 }); burst(b.x, b.y, [...b.B.c, '#ffe14a', '#ff8a1f', '#12b886'], 150, 760); text(W / 2, H * .4, '활짝 펴졌다!', '#ffe14a', 36); for (const f of S.foes) kill(f, 1); S.nextRow = 2.4; S.nextGate = 1.2; if (S.lv >= 0) { S.win = 2.6; Snd.win() } else { S.lives = Math.min(DF().life, S.lives + 1); Snd.play(1); Snd.stage() } } }
  for (const c of S.cols) { if (c.t > 0) { c.t -= dt; if (c.t <= 0) { c.on = .34; Snd.strike(); S.shake = Math.max(S.shake, .6) } } else if ((c.on -= dt) <= 0) c.dead = 1; else if (Math.abs(S.x - c.x) < c.w + 6) hurt('줄') }
  for (const q of S.items) { q.t += dt; q.y = Math.min(q.y + 92 * dt, H + 60); q.x = cl(q.x + Math.sin(q.t * 2.4) * 46 * dt, 34, W - 34); const d = Math.hypot(q.x - S.x, q.y - S.y); if (d < 120) { q.x += (S.x - q.x) * Math.min(1, dt * 6); q.y += (S.y - q.y) * Math.min(1, dt * 6) } if (d < 46) { q.dead = 1; take(q.k) } if (q.y > H + 50) q.dead = 1 }
  for (const b of S.balls) {
    if (b.t > 0) { b.t -= dt; if (b.t > .38 && !b.fix) b.x += (S.x - b.x) * Math.min(1, dt * 5); const q = b.t / .95 * 4 | 0; if (q !== b.q) { b.q = q; Snd.warn(4 - q) } continue }
    if (b.s) { b.x += b.vx * dt; b.y += b.vy * dt } else b.y += (760 + S.dist * .02) * dt; b.k += dt * 7; const d = Math.hypot(b.x - S.x, (b.y - S.y) * .9);
    if (d < (b.s ? 20 : 33)) { if (S.dash > 0) { b.dead = 1; burst(b.x, b.y, ['#c9bda6', '#fff', '#ff8a1f'], 16) } else hurt(b.s ? '탄' : '불덩이') } b.min = Math.min(b.min ?? 999, d);
    if (!b.near && b.y > S.y + 14 && b.min < (b.s ? 58 : 74)) { b.near = 1; S.near++; S.slow = .16; S.lift = .5; gauge(b.s ? 9 : b.min < 50 ? 26 : 18); Snd.graze(); text(S.x, S.y - 58, b.min < 50 ? '스쳤다!' : '아슬아슬!', '#7dffb0', 27); burst(S.x + (b.x > S.x ? 26 : -26), S.y, ['#7dffb0', '#fff'], 9, 240) }
    if (b.y > H + 60 || b.x < -40 || b.x > W + 40) b.dead = 1;
  }
  for (const G of S.gates) { if (G.done) { G.out += dt; if (G.out > .2) G.dead = 1 } G.y += (150 + S.dist * .008) * dt; if (!G.done && G.y > S.y - 24) { G.done = 1; G.out = 0; const c = S.x < W / 2 ? G.l : G.r; if (c[2]) take(c[0]); else if (c[0] === 'wide') S.wide = Math.min(5, S.wide + 1); else if (c[0] === 'pow') S.pow++; else if (c[0] === 'rate') S.rate = Math.min(2, S.rate * 1.22); S.sq = 1.4; S.shake = Math.max(S.shake, .4); Snd.gate(); if (!c[2]) text(S.x, S.y - 66, c[1] + '!', '#ffe14a', 30); burst(S.x, S.y, ['#fff', '#ffe14a'], 18, 380); S.rings.push({ x: S.x, y: S.y, r: 16, a: 1, s: 1 }); for (const f of S.foes) if (f.y > S.y - 90) f.dead = 1 } if (G.y > H + 80) G.dead = 1 }
  for (const p of S.pick) { p.r += dt * 5; if (p.piece) { p.y += p.vy * dt } else { p.vy = Math.min(190, p.vy + 420 * dt); p.x = cl(p.x + p.vx * dt, 14, W - 14); p.y += p.vy * dt } const d = Math.hypot(p.x - S.x, p.y - S.y), m = S.dash > 0 || S.magnet > 0 || S.win ? 340 : 84; if (d < m) { p.x += (S.x - p.x) * Math.min(1, dt * 14); p.y += (S.y - p.y) * Math.min(1, dt * 14) } if (d < 26) { p.dead = 1; S.sc++; gauge(2); Snd.pick(S.combo) } if (p.y > H + 30) p.dead = 1 }
  for (const k of ['cols', 'items', 'waves', 'chains', 'foes', 'shots', 'balls', 'gates', 'pick', 'fly', 'shards', 'bow']) S[k] = S[k].filter(o => !o.dead);
}
const boomAt = s => { wave(s.x, s.y, 74, { n: 0, r: 0 }, s.p); if (inBoss(s.x, s.y, 10)) bossHit(s.p, s.x, s.y, 1); burst(s.x, s.y, ['#ff4a2a', '#ffd21f', '#38b6ff', '#fff'], 16, 420); S.rings.push({ x: s.x, y: s.y, r: 10, a: .9 }); Snd.puff() };
function bot() { // 시험용: 스스로 피하고 쏜다
  let bx = S.px, bs = -1e9; for (let x = 30; x < W - 20; x += 12) { let s = -Math.abs(x - S.x) * .15; for (const f of S.foes) { const d = S.y - f.y; if (d < -30 || f.away) continue; const o = Math.abs(f.x - x), rx = RX[f.k] + 14; if (f.dv && f.lock && o < 60) s -= 420; if (o < rx && d < 170 + (f.k === 5 ? 120 : 0)) s -= 400 * (1 - d / 400); if (o < 34) s += 60 / (1 + f.hp * .25) } for (const b of S.balls) { const o = Math.abs(b.x - x); if (b.s) { const q = (S.y - b.y) / Math.max(1, b.vy), bx2 = b.x + b.vx * q; if (q > -.1 && q < .7 && Math.abs(bx2 - x) < 38) s -= 380 } else if (o < 62) s -= b.t > .38 ? 0 : 500; else if (o < 78 && b.t <= .38) s += 30 } for (const c of S.cols) if (Math.abs(c.x - x) < c.w + 22) s -= 460; for (const q of S.items) s += 90 / (1 + Math.abs(q.x - x) * .05) * (q.y > H * .3 ? 1 : .3); if (S.boss) s += 40 / (1 + Math.abs(S.boss.x - x) * .02); if (S.glide > 0) for (const p of S.pick) s += 80 / (1 + Math.abs(p.x - x) * .1 + Math.abs(p.y - S.y) * .02); if (s > bs) { bs = s; bx = x } } S.px += cl(bx - S.px, -9, 9);
  if (Q.has('fwd')) { const near = S.foes.some(f => !f.away && Math.abs(f.x - S.x) < RX[f.k] + 40 && S.y - f.y > -40 && S.y - f.y < 210) || S.balls.some(b => Math.hypot(b.x - S.x, b.y - S.y) < 190) || S.cols.length; S.py = cl(S.py + (near ? 6 : -3.5), topY(), lowY()) } }

// ───── 그리기 ─────
const spr = (o, x, y, r = 0, sx = 1, sy = sx) => { g.save(); g.translate(x, y); if (r) g.rotate(r); g.scale(sx, sy); g.drawImage(o.img, -o.w / 2, -o.h / 2, o.w, o.h); g.restore() };
const F = (z, w = 0) => g.font = w ? `600 ${z}px "Gothic A1",sans-serif` : `${z}px "Black Han Sans","Gothic A1",sans-serif`;
function label(s, x, y, z, c = '#fff', w = 0, al = 'center') { F(z, w); g.textAlign = al; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.strokeStyle = '#0a1550'; g.lineWidth = Math.max(3, z * .22); g.strokeText(s, x, y); g.fillStyle = c; g.fillText(s, x, y) }
// 하얗게 번쩍이는 그림은 한 번만 만들어 두고 쓴다
function lite(o, x, y, r, sx, sy, a) {
  if (quiet()) return;
  if (!o.white) { const c = o.white = document.createElement('canvas'), q = c.getContext('2d'); c.width = Math.ceil(o.w); c.height = Math.ceil(o.h); q.drawImage(o.img, 0, 0, c.width, c.height); q.globalCompositeOperation = 'source-in'; q.fillStyle = '#fff'; q.fillRect(0, 0, c.width, c.height) }
  g.globalAlpha = a; spr({ img: o.white, w: o.w, h: o.h }, x, y, r, sx, sy); g.globalAlpha = 1
}
const stars = Array.from({ length: 70 }, (_, i) => [R(W), R(1), R(2.4, .8), R(6)]), city = Array.from({ length: 13 }, (_, i) => [i * 34 - 20, R(120, 46), R(36, 26), i]);
function sky() {
  const i = zone(S.dist), n = ZONES[Math.min(ZONES.length - 1, i + 1)], z = ZONES[i], t = n === z ? 0 : cl((S.dist - n[0] + 500) / 500, 0, 1), G = g.createLinearGradient(0, 0, 0, H);
  G.addColorStop(0, Art.mix(z[4], n[4], t)); G.addColorStop(1, Art.mix(z[5], n[5], t)); g.fillStyle = G; g.fillRect(-20, -20, W + 40, H + 40);
  const im = k => Art.bg['bg' + k], d = S.dist;
  if (Art.hanji) { const t = Art.hanji, o = d * .3 % t.h; g.globalAlpha = i > 4 ? .1 : .16; for (let y = o - t.h; y < H; y += t.h) for (let x = 0; x < W; x += t.w) g.drawImage(t.img, x, y, t.w + .5, t.h + .5); g.globalAlpha = 1 }
  const dark = cl((d - 4600) / 2600, 0, 1); if (dark > 0) { for (const s of stars) { const y = (s[1] * H + d * .12 * s[2]) % H; g.globalAlpha = dark * (.55 + .45 * Math.sin(S.t * 2 + s[3])); g.fillStyle = '#fff'; g.fillRect(s[0], y, s[2], s[2] * (S.dash > 0 ? 9 : 1)) } g.globalAlpha = 1 }
  const au = cl(1 - Math.abs(d - 9500) / 1700, 0, 1); if (au > 0) for (let k = 0; k < 3; k++) { g.globalAlpha = au * .34; g.fillStyle = ['#2cffb0', '#26d3ff', '#c04dff'][k]; g.beginPath(); for (let x = -10; x <= W + 10; x += 20) g.lineTo(x, H * (.16 + k * .1) + Math.sin(x * .013 + S.t * .7 + k * 2) * 42); for (let x = W + 10; x >= -10; x -= 20) g.lineTo(x, H * (.4 + k * .1) + Math.sin(x * .016 + S.t * .5 + k) * 60); g.fill() } g.globalAlpha = 1;
  // 떠나온 동네
  const gy = S.mode === 'menu' ? 0 : d * .62, tw = Art.town; if (tw && gy < 460) g.drawImage(tw.img, -10, H - (W + 20) * tw.h / tw.w + gy + 4, W + 20, (W + 20) * tw.h / tw.w);
  const cd = cl(1 - (d - 3300) / 1500, 0, 1) * cl((d + 400) / 700, 0, 1); if (cd > 0) for (let k = 0; k < 9; k++) { const o = Art.clouds[k % Art.clouds.length], par = .5 + (k % 3) * .42, y = ((k * 197 + d * par) % (H + 260)) - 130, x = k % 2 ? W - 14 + (k * 31 % 46) : 14 - (k * 23 % 46); g.globalAlpha = cd * (.55 + (k % 3) * .2); { const z = .5 + (k % 3) * .28; spr(o, x, y, 0, (k % 2 ? 1 : -1) * z, z) } } g.globalAlpha = 1;
  if (d > 9900 && Art.station) { const y = (d - 9900) * .16 - 130; if (y < H + 160) spr(Art.station, W * .66, y, -.22) }
  if (S.lv < 0 && S.mode !== 'menu') for (let k = S.passed; k < FLAGS.length; k++) { const f = FLAGS[k], y = S.y - (f[0] - d) * 1.1; if (y > -60) { g.globalAlpha = .9; g.fillStyle = f[2]; for (let x = 0; x < W; x += 22) g.fillRect(x, y, 13, 3); g.globalAlpha = 1; label(f[1] + ' 기록 ' + say(alt(f[0])), W - 62, y - 16, 17, f[2], 0, 'right') } }
  const sp = S.dash > 0 ? 1 : S.boost || 0; if (sp > 0) { g.fillStyle = '#fff'; for (let i = 0; i < 26; i++) { const x = (i * 67.3) % W, l = 90 + i % 5 * 40, y = (i * 131 + S.t * 1300) % (H + 260) - 200; g.globalAlpha = .2 * sp; g.beginPath(); g.moveTo(x - 2.4, y + l); g.lineTo(x, y); g.lineTo(x + 2.4, y + l); g.fill() } g.globalAlpha = 1 }
}
function hero() {
  if (S.mode === 'menu') return;
  const out = S.mode === 'over', gl = S.glide > 0 || out, bl = S.safe > 0 && S.dash <= 0; if (bl) g.globalAlpha = .72 + Math.sin(S.t * 12) * .2;
  const torn = S.glide > 1.34, y = S.y + Math.sin(S.sway * 3) * 3 - (S.mode === 'menu' ? H * .02 : 0) - (S.win > 0 && S.win < 1.5 ? (1.5 - S.win) ** 2 * H * .55 : 0) - (S.mode === 'clear' ? H : 0) - (S.dash > 0 ? Math.min(1, S.dash * 2.5, (1.7 - S.dash) * 7) * 34 : 0) + (S.kick || 0) * 3 + (out ? S.over * S.over * 60 : 0), sy = S.sq * (1 + cl(-S.vy / 5200, -.1, .16)), sx = 1 / Math.sqrt(sy);
  if (S.shield) { g.globalAlpha = .3 + Math.sin(S.t * 5) * .06; g.fillStyle = '#5fe0cf'; g.beginPath(); g.arc(S.x, y, 62, 0, 7); g.fill(); g.globalAlpha = 1; for (let i = 0; i < 8; i++) { const a = S.t * 1.6 + i * .785; Art.poly(g, [[S.x + Math.cos(a) * 74, y + Math.sin(a) * 74], [S.x + Math.cos(a - .28) * 58, y + Math.sin(a - .28) * 58], [S.x + Math.cos(a + .28) * 58, y + Math.sin(a + .28) * 58]], i % 2 ? '#eafffb' : '#12b8a4') } }
  if (S.dash > 0) { const f = 1 + Math.sin(S.t * 15) * .08; for (const [w, h, c] of [[64, 210, '#ff5a1f'], [44, 156, '#ffd21f'], [22, 100, '#fff']]) Art.poly(g, [[S.x - w / 2, y + 10], [S.x, y + h * f], [S.x + w / 2, y + 10], [S.x, y - 40]], c) }
  else if (!gl && S.mode === 'play') for (const s of [-1, 1]) Art.poly(g, [[S.x + s * 20 - 4, y + 11], [S.x + s * 21, y + 33 + R(12) + cl(-S.vy * .06, -14, 34) + fwd() * 10], [S.x + s * 20 + 4, y + 11]], '#ffd21f');
  // 꼬리는 몸보다 늦게(약 0.25초) 따라와 두 번 흔들린다
  const e = S.tail[6], a = Math.atan2(S.x - e.x, 52), t = Art.tail; g.save(); g.translate(S.x - S.lean * 8, y + (gl ? 14 : 17)); g.rotate(a + Math.sin(S.sway * 7) * .05); g.scale(1, S.dash > 0 ? 1.15 : 1); g.drawImage(t.img, -t.w / 2, 0, t.w, t.h); g.restore();
  const o = torn ? Art.torn : gl ? Art.glide : S.dash > 0 ? Art.jet : Math.abs(S.lean) > .2 ? Art.bank : Art.hero;
  if (o === Art.bank) spr(o, S.x, y, S.lean * .35, sx * (S.lean > 0 ? -1 : 1), sy);
  else spr(o, S.x, y, torn ? (1.6 - S.glide) * 22 : S.lean * .6 + (gl ? Math.sin(S.sway * 5) * .1 : 0), sx, gl ? 1 + Math.sin(S.sway * 9) * .03 : sy);
  if (S.dash > 0) { g.strokeStyle = '#fff'; g.lineWidth = 5; g.globalAlpha = .85; g.beginPath(); g.moveTo(S.x - 66, y + 30); g.quadraticCurveTo(S.x, y - 130, S.x + 66, y + 30); g.stroke() }
  g.globalAlpha = 1;
}
// 위험한 자리는 모두 한 가지 분홍빨강. 양옆 굵은 줄과 아래로 흐르는 빗금으로 보인다
const RED = '#ff1f5a';
function lane(x, w, e, from = 0) {
  g.save(); g.beginPath(); g.rect(x - w, from, w * 2, H - from); g.clip(); g.globalAlpha = .52 + e * .22; g.fillStyle = RED; g.fillRect(x - w, from, w * 2, H);
  g.globalAlpha = .5 + e * .3; g.fillStyle = '#fff'; for (let y = from + (S.t * 110) % 62 - 62; y < H; y += 62) { g.beginPath(); g.moveTo(x - w, y); g.lineTo(x, y + w * .7); g.lineTo(x + w, y); g.lineTo(x + w, y + 11); g.lineTo(x, y + w * .7 + 11); g.lineTo(x - w, y + 11); g.fill() } g.restore();
  g.globalAlpha = 1; g.fillStyle = '#fff'; g.fillRect(x - w - 3, from, 3, H); g.fillRect(x + w, from, 3, H); g.fillStyle = '#3a0418'; g.fillRect(x - w - 5, from, 2, H); g.fillRect(x + w + 3, from, 2, H);
  if (!from) { const z = (S.t * 10 | 0) % 2 ? 50 : 42; label('!', x, 130 + TOP, z, '#fff'); }
}
// 적 탄: 흰 심, 분홍빨강 테, 짙은 테두리, 바깥 흰 빛. 폭발과 물건보다 위에 그린다
let orb; function orbImg() { if (orb) return orb; orb = document.createElement('canvas'); orb.width = orb.height = 132; const q = orb.getContext('2d'); q.scale(3, 3); q.translate(22, 22); const c = (r, f) => { q.fillStyle = f; q.beginPath(); q.arc(0, 0, r, 0, 7); q.fill() }; const G = q.createRadialGradient(0, 0, 12, 0, 0, 21); G.addColorStop(0, '#ffffffcc'); G.addColorStop(1, '#ffffff00'); c(21, G); c(15.5, '#3a0418'); c(13, RED); c(7.5, '#fff'); return orb }
function danger() {
  for (const c of S.cols) if (c.t <= 0) { const w = c.w; g.fillStyle = '#3a0418'; g.fillRect(c.x - w - 4, 0, w * 2 + 8, H); g.fillStyle = RED; g.fillRect(c.x - w, 0, w * 2, H); for (const [k, f] of [[1, '#ffe14a'], [.55, '#fff']]) { g.fillStyle = f; g.beginPath(); for (let y = 0, i = 0; y <= H; y += 46, i++) g.lineTo(c.x - w * .5 * k + Math.sin(i * 4.7 + c.seed + (S.t * 30 | 0)) * w * .4, y); for (let y = H + 46, i = 40; y >= 0; y -= 46, i--) g.lineTo(c.x + w * .5 * k + Math.sin(i * 4.7 + c.seed + (S.t * 30 | 0)) * w * .4, y); g.fill() } }
  const z = 44 * (1 + Math.sin(S.t * 22) * .09); for (const b of S.balls) if (b.t <= 0 && b.s) g.drawImage(orbImg(), b.x - z / 2, b.y - z / 2, z, z);
  for (const b of S.balls) if (b.t <= 0 && !b.s) { g.globalAlpha = .5; g.fillStyle = '#fff'; g.beginPath(); g.arc(b.x, b.y, 38, 0, 7); g.fill(); g.globalAlpha = 1; g.strokeStyle = RED; g.lineWidth = 5; g.beginPath(); g.arc(b.x, b.y, 35, 0, 7); g.stroke(); spr(Art.ball, b.x + 4, b.y - 30, -.5 + Math.sin(b.k * 3) * .06, 1 + Math.sin(b.k * 5) * .05) }
}
function draw() {
  g.setTransform(K, 0, 0, K, 0, 0); const still = quiet(), q = still ? 0 : S.shake ** 2 * 2; g.save(); g.translate(Math.sin(S.t * 38) * q, Math.cos(S.t * 31) * q); if (S.zoom > 0 && !still) { const z = 1 + S.zoom * .035; g.translate(W / 2, H / 2); g.scale(z, z); g.translate(-W / 2, -H / 2) }
  sky();
  for (const G of S.gates) for (const [o, x] of [[G.l, W * .25], [G.r, W * .75]]) { const near = !G.done && (S.x < W / 2) === (x < W / 2), c = o[2] ? WEP[o[0]][1] : FC[o[0]]; g.save(); g.translate(x, G.y); const al = G.done ? Math.max(0, 1 - G.out / .2) : 1; g.globalAlpha = al * (near || G.done ? .95 : .6); Art.poly(g, [[-90, -36], [90, -36], [-90, 36]], c); Art.poly(g, [[90, -36], [90, 36], [-90, 36]], Art.lit(c, -.2)); g.globalAlpha = al; if (o[2]) { const m = Art[ART[o[0]]]; if (m) spr(m, -56, 0, 0, 1.15); label(o[1].replace(' 빛줄기', ''), 20, 1, o[1].length > 3 && o[0] !== 'ribbon' ? 24 : 29) } else label(o[1], 0, 1, near ? 34 : 29); g.restore() }
  for (const b of S.balls) if (b.t > 0) lane(b.x, 24, cl(1 - b.t, 0, 1));
  for (const c of S.cols) if (c.t > 0) lane(c.x, c.w, cl(1.1 - c.t, 0, 1));
  for (const p of S.pick) { if (p.piece) { g.globalAlpha = .35; g.fillStyle = '#ffe14a'; g.beginPath(); g.arc(p.x, p.y, 24 + Math.sin(S.t * 8) * 3, 0, 7); g.fill(); g.globalAlpha = 1 } const s = p.piece ? 1.5 : .85; if (!p.piece) { g.save(); g.translate(p.x, p.y); g.rotate(p.r * .4); g.scale(Math.cos(p.r), 1); g.fillStyle = '#3b2417'; g.fillRect(-12, -12, 24, 24); g.fillStyle = '#ffd21f'; g.fillRect(-9, -9, 18, 18); Art.poly(g, [[9, -9], [9, 9], [-9, 9]], '#ff9f1f'); g.restore() } else spr(Art.sheet, p.x, p.y, p.r * .4, s * Math.cos(p.r), s) }
  if (S.boss) { const b = S.boss, sq = b.sq * (1 + Math.sin(b.t * 2.4) * .02), o = Art[b.B.art], ro = b.kind === 'pin' ? b.r : Math.sin(b.t * .8) * .06, jx = b.fold < 2 ? Math.sin(S.t * 16) * 3 : 0; if (b.cr) { g.save(); g.translate(b.x + jx, b.y); g.rotate(ro); g.scale(1 / sq, sq); Crack.draw(g, o, b.cr); g.restore() } else spr(o, b.x + jx, b.y, ro, 1 / sq, sq); if (b.hit > .1) lite(o, b.x + jx, b.y, ro, 1 / sq, sq, b.hit * .15); }
  for (const f of S.foes) if (f.dv && f.aim > 0 && !f.away) { if (f.lock) lane(f.x, 20, 1, f.y + 30); else { g.globalAlpha = .55; g.fillStyle = RED; g.fillRect(f.x - 4, f.y + 30, 8, H); g.fillStyle = '#fff'; g.fillRect(f.x - 1, f.y + 30, 2, H); g.globalAlpha = 1 } }
  for (const f of S.foes) {
    const o = (f.hp < f.max * .55 && Art.open[f.k]) || Art.foes[f.k], sq = f.sq, fl = f.k === 4 ? 1 : 1 + Math.sin(f.w * (f.k ? 1 : 2.4)) * (f.k === 5 ? .025 : .09), low = 1 - Math.max(0, f.hp / f.max), s = f.k === 5 ? 1 + low * .22 : 1, r = Math.sin(f.w * .5) * (f.k === 4 ? .09 : .05) + (f.tw || 0), jx = f.k === 5 && low > .5 ? Math.sin(S.t * 17) * 3 * low : 0, st = f.go ? 1.25 : 1;
    if (f.item) { const a = S.t * 5; g.strokeStyle = '#ffe14a'; g.lineWidth = 5; g.beginPath(); g.arc(f.x, f.y, 44 + Math.sin(a) * 3, 0, 7); g.stroke(); g.strokeStyle = '#fff'; g.lineWidth = 2; g.stroke() }
    if (f.cr) { const e = Math.max(0, .12 - f.cr.t) * 60; g.save(); g.translate(f.x + jx + Math.sin(S.t * 90) * e, f.y); g.rotate(r); g.scale(fl * s / sq / Math.sqrt(st), s * sq * st); Crack.draw(g, o, f.cr); g.restore() } else spr(o, f.x + jx, f.y, r, fl * s / sq / Math.sqrt(st), s * sq * st); if (f.item) spr(Art[ART[f.item]], f.x, f.y + RY[f.k] + 12, 0, .62); if (f.hit > .15) lite(o, f.x + jx, f.y, r, fl * s / sq, s * sq * st, f.hit * .15)
  }
  for (const q of S.fly) { const o = Art.open[q.k] || Art.foes[q.k]; g.globalAlpha = .3; spr(o, q.x - q.vx * .03, q.y - q.vy * .03, q.r - .4, .8); g.globalAlpha = 1; spr(o, q.x, q.y, q.r, .86) }
  for (const q of S.shards) { g.globalAlpha = Math.min(1, (1.3 - q.t) * 5); spr(q.p, q.x, q.y, q.r) } g.globalAlpha = 1;
  // 진 적은 사라지지 않고, 펴진 색종이가 되어 웃으며 물러난다
  for (const b of S.bow) { const c = Art.tint[b.k], z = 17, w = Math.sin(b.t * 9) * .22; g.save(); g.translate(b.x, b.y); g.rotate(w); g.scale(Math.min(1, b.t * 7), 1); g.globalAlpha = Math.min(1, (1.7 - b.t) * 4); Art.poly(g, [[-z - 2, -z - 2], [z + 2, -z - 2], [z + 2, z + 2], [-z - 2, z + 2]], '#3b2417'); Art.poly(g, [[-z, -z], [z, -z], [-z, z]], c); Art.poly(g, [[z, -z], [z, z], [-z, z]], Art.lit(c, .22)); g.strokeStyle = '#fff'; g.lineWidth = 5; for (const [cl2, wd] of [['#fffaf0', 6], ['#3b2417', 2.6]]) { g.strokeStyle = cl2; g.lineWidth = wd; g.lineCap = 'round'; for (const d of [-7, 7]) { g.beginPath(); g.arc(d, -1, 4, 3.5, 5.9); g.stroke() } g.beginPath(); g.arc(0, 4, 5, .3, 2.8); g.stroke() } g.restore() } g.globalAlpha = 1;
  if (S.beam && S.mode === 'play' && S.dash <= 0) { const w = S.beam * (1 + Math.sin(S.t * 40) * .08), t = S.boss && Math.abs(S.boss.x - S.x) < S.boss.B.rx ? S.boss.y + 30 : -10; for (const [k, c, a] of [[1, '#1c7fe0', .45], [.66, '#5fd0ff', .7], [.28, '#fff', .9]]) { g.globalAlpha = a; g.fillStyle = c; g.beginPath(); for (let y = S.y - 34; y >= t; y -= 22) g.lineTo(S.x - w * k + Math.sin(y * .05 + S.t * 20) * 4, y); for (let y = t; y <= S.y - 34; y += 22) g.lineTo(S.x + w * k + Math.sin(y * .05 + S.t * 20) * 4, y); g.fill() } g.globalAlpha = 1 }
  for (const s of S.shots) {
    const a = Math.atan2(s.vx, -s.vy);
    if (s.kind === 'ddak') { const z = 1.25 * (s.z || 1); g.globalAlpha = .3; spr(Art.it_ddak, s.x, s.y + 22, S.t * 22 - .5, z * .9); g.globalAlpha = 1; spr(Art.it_ddak, s.x, s.y, S.t * 22, z) }
    else if (s.kind === 'boom') { g.globalAlpha = .3; spr(Art.it_boom, s.x - s.vx * .03, s.y - s.vy * .03, S.t * 24 - .6, 1.1); g.globalAlpha = 1; spr(Art.it_boom, s.x, s.y, S.t * 24, 1.2) }
    else if (s.kind === 'rocket') { Art.poly(g, [[s.x - Math.sin(a) * 18 - 5, s.y + Math.cos(a) * 18], [s.x - Math.sin(a) * (34 + R(12)), s.y + Math.cos(a) * (34 + R(12))], [s.x - Math.sin(a) * 18 + 5, s.y + Math.cos(a) * 18]], '#ffd21f'); spr(Art.it_rocket, s.x, s.y, a, .82) }
    else if (s.kind === 'fan') { g.globalAlpha = .9; g.save(); g.translate(s.x, s.y); g.rotate(a); Art.poly(g, [[0, -17], [-6, 9], [0, 5]], '#d6ff7a'); Art.poly(g, [[0, -17], [6, 9], [0, 5]], '#7ac51f'); g.restore(); g.globalAlpha = 1 }
    else if (s.kind === 'pin') { g.globalAlpha = .9; spr(Art.sheet, s.x, s.y, S.t * 14, .62); g.globalAlpha = 1 }
    else { g.globalAlpha = .82; spr(Art.dart, s.x, s.y, a, 1.05 + (s.p - 1) * .14, 1.4 + (s.p - 1) * .1); g.globalAlpha = 1 }
  }
  for (const q of S.zap) { g.lineJoin = 'round'; for (const [w, c] of [[13, '#ff9f1f'], [7, '#ffe14a'], [3, '#fff']]) { g.globalAlpha = 1 - q.t / .16; g.strokeStyle = c; g.lineWidth = w; g.beginPath(); q.p.forEach((p, i) => { if (!i) return g.moveTo(p[0], p[1]); const o = q.p[i - 1]; for (let k = 1; k < 5; k++) g.lineTo(lerp(o[0], p[0], k / 5) + Math.sin(k * 7 + i * 3 + (q.t * 60 | 0)) * 13, lerp(o[1], p[1], k / 5) + Math.cos(k * 5 + i) * 8); g.lineTo(p[0], p[1]) }); g.stroke() } g.globalAlpha = 1 }
  if (S.wep === 'pin' && S.mode === 'play' && S.dash <= 0) for (let i = 0, n = S.wl + 1; i < n; i++) { const a = S.orb + i / n * 6.28; spr(Art.it_pin, S.x + Math.cos(a) * 74, S.y - 30 + Math.sin(a) * 74, S.t * 16, .95) }
  for (const q of S.items) { const z = 1 + Math.sin(q.t * 6) * .07, c = (WEP[q.k] || HELP[q.k])[1]; g.globalAlpha = .35; g.fillStyle = '#fff'; g.beginPath(); g.arc(q.x, q.y, 38 * z, 0, 7); g.fill(); g.globalAlpha = 1; g.fillStyle = '#fff'; g.beginPath(); g.arc(q.x, q.y, 30 * z, 0, 7); g.fill(); g.strokeStyle = c; g.lineWidth = 5; g.stroke(); spr(Art[ART[q.k]], q.x, q.y, 0, .95 * z); label((WEP[q.k] || HELP[q.k])[0], q.x, q.y + 46, 16) }
  if (S.wind) { g.strokeStyle = '#fff'; g.lineWidth = 3; g.globalAlpha = .4 * Math.min(1, S.wind.t, 4 - S.wind.t); for (let i = 0; i < 12; i++) { const y = i * 71 % H, x = ((S.t * 700 + i * 97) % (W + 200)) * S.wind.d + (S.wind.d < 0 ? W + 100 : -100); g.beginPath(); g.moveTo(x, y); g.lineTo(x - S.wind.d * (60 + i % 4 * 30), y - 6); g.stroke() } g.globalAlpha = 1 }
  if (S.kick > .55 && S.mode === 'play' && S.dash <= 0) Art.poly(g, [[S.x - 14, S.y - 37], [S.x, S.y - 66], [S.x + 14, S.y - 37], [S.x, S.y - 30]], S.wep ? Art.lit(WEP[S.wep][1], .5) : '#fff3b0');
  hero();
  if (!still) for (const q of S.sparks) { const e = q.t / .11, z = q.z * (.55 + e * .6); g.save(); g.translate(q.x, q.y); g.rotate(q.r); g.globalAlpha = .75 - e * .5; g.fillStyle = '#ffe9b8'; g.beginPath(); for (let i = 0; i < 8; i++) { const a = i * .7854, r = i % 2 ? z * .16 : z * (i % 4 ? .62 : 1) * .6; g.lineTo(Math.cos(a) * r, Math.sin(a) * r) } g.fill(); g.restore() }
  if (!still) for (const r of S.rings) { g.globalAlpha = Math.min(r.s ? .55 : .45, r.a); g.strokeStyle = '#fff'; g.lineWidth = (r.s ? 9 : 5) * Math.min(1, r.a); g.beginPath(); for (let i = 0; i <= 10; i++) { const a = i / 10 * 6.283; g.lineTo(r.x + Math.cos(a) * r.r, r.y + Math.sin(a) * r.r) } g.stroke() } g.globalAlpha = 1;
  for (const b of S.bits) { g.save(); g.translate(b.x, b.y); g.rotate(b.r); const c = Math.cos(b.f); g.scale(c, 1); g.globalAlpha = Math.min(1, (b.l - b.t) * 4); g.fillStyle = c > 0 ? b.c : Art.lit(b.c, -.25); g.beginPath(); g.moveTo(-b.s, -b.s); g.lineTo(b.s, -b.s); if (!b.tri) g.lineTo(b.s, b.s); g.lineTo(-b.s, b.s); g.fill(); g.restore() } g.globalAlpha = 1;
  danger();
  for (const t of S.txt) { const e = t.t < .1 ? .5 + t.t * 7 : Math.max(1, 1.2 - (t.t - .1) * 2); g.save(); g.translate(t.x, t.y - t.t * 46); g.scale(e, e); g.globalAlpha = Math.min(1, (.8 - t.t) * 4); label(t.s, 0, 0, t.z, t.c); g.restore() }
  g.restore();
  if (S.flash > 0 && !still) { g.globalAlpha = S.flash * .16; g.fillStyle = '#ffe9b8'; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
  hud();
}
function hud() {
  if (S.mode !== 'play') return; const a = alt(S.dist), T = TOP;
  if (S.lv < 0) label(say(a), 14, 32 + T, 34, '#fff', 0, 'left');
  else { label(S.lv + 1 + '판', 14, 30 + T, 28, '#fff', 0, 'left'); }
  // 가는 길 줄. 보스가 나오면 같은 자리가 보스 체력 줄이 된다
  if (S.lv >= 0 || S.boss) { const b = S.boss, end = S.lv < 0, x = end ? 128 : 78, w = W - x - 78, y = 27 + T, p = b ? Math.max(0, b.hp / b.max) : S.prog, o = Art[(b ? b.B : BOSS[STAGES[S.lv].boss]).art], th = b ? 14 : 8; g.fillStyle = '#0a1550'; g.fillRect(x - 3, y - 3 - (th - 8) / 2, w + 6, th + 6); g.fillStyle = b ? '#ff9f1f' : '#7dffb0'; g.fillRect(x, y - (th - 8) / 2, w * p, th); if (b) { g.fillStyle = '#0a1550'; for (const q of [1, 2]) g.fillRect(x + w * q / 3 - 1, y - 3, 3, 14) } spr(o, x + w, y + 4, 0, 40 / o.w); if (!b) spr(Art.hero, x + w * p, y + 4, .5, .3) }
  for (let i = 0; i < DF().life; i++) { g.globalAlpha = i < S.lives ? 1 : .28; spr(Art.hero, 28 + i * 31, 64 + T, 0, .3) } g.globalAlpha = 1;
  label(Math.round(S.pt).toLocaleString() + '점', 34 + DF().life * 31, 66 + T, 22, '#fff', 0, 'left');
  if (S.combo > 3) label(S.combo + '연속', W - 14, 92 + T, 22, '#ffe14a', 0, 'right');
  if (S.glide > 0) label('다람쥐 활공!', W / 2, H * .3, 30, '#ffe14a');
  const full = S.gauge >= 100, w = Math.min(230, W - 150), x = W / 2 - w / 2, y = H - 38 - BOT; g.fillStyle = '#0a1550'; g.fillRect(x - 4, y - 4, w + 8, 20); g.fillStyle = full ? '#ffe14a' : '#ff8a1f'; g.fillRect(x, y, w * (S.dash > 0 ? cl(S.dash / 1.7, 0, 1) : S.gauge / 100), 12); spr(Art.it_star, x - 6, y + 6, 0, full ? .66 + Math.sin(S.t * 6) * .06 : .56);
  if (S.wep) { const o = Art[ART[S.wep]], bx = 38, by = H - 44 - BOT; g.fillStyle = '#fff'; g.beginPath(); g.arc(bx, by, 25, 0, 7); g.fill(); g.strokeStyle = WEP[S.wep][1]; g.lineWidth = 4; g.stroke(); spr(o, bx, by, 0, .8); for (let i = 0; i < 3; i++) { g.fillStyle = i < S.wl ? '#ffe14a' : '#0a1550'; g.strokeStyle = '#0a1550'; g.lineWidth = 2; g.beginPath(); g.arc(bx - 13 + i * 13, by + 29, 5, 0, 7); g.fill(); g.stroke() } }
  if (S.magnet > 0) { spr(Art.it_magnet, W - 34, H - 42 - BOT, 0, .75 + (S.magnet < 2 && (S.t * 8 | 0) % 2 ? .12 : 0)) }
  if (S.tm < 5 && S.lv === 0 && !S.gnd01) label('손가락을 밀면 앞뒤 양옆으로 날아요', W / 2, S.y + 74, 21, '#ffe14a'); else if (S.tm > 1.5 && S.tm < 9 && !save.mv) label('위로 밀면 앞으로 날아요', W / 2, S.y + 74, 21, '#ffe14a'); else if (S.tm < 13 && S.near < 1 && S.lv <= 0 && !S.boss) label('터뜨리고 스칠수록 돌진이 차요', W / 2, y - 22, 16, '#fff', 1);
  if (S.banner) { const b = S.banner, z = ZONES[b.z], e = b.t < .2 ? b.t / .2 : b.t > 2.2 ? (2.6 - b.t) / .4 : 1; g.globalAlpha = cl(e, 0, 1); label((S.lv < 0 ? '' : S.lv + 1 + '판 ') + z[2] + (z[1] ? ' ' + say(z[1]) : ''), W / 2, H * .15 + 6 + T, 27); label(z[3], W / 2, H * .15 + 34 + T, 16, '#fff', 1); g.globalAlpha = 1 }
}
// 글꼴은 이 게임에 나오는 글자만 받는다
if (document.fonts) Promise.all(['game.js', 'ui.js', 'net.js', './'].map(u => fetch(u).then(r => r.ok ? r.text() : '').catch(() => ''))).then(t => { const c = [...new Set(t.join(''))].filter(x => /[가-힣0-9a-zA-Z!%.,]/.test(x)).join(''); document.fonts.load('30px "Black Han Sans"', c); document.fonts.load('600 16px "Gothic A1"', c); document.fonts.load('800 16px "Gothic A1"', c) });
let last = 0;
function loop(n) { requestAnimationFrame(loop); if (held && dirty) draw(); dirty = 0; if (held || Q.has('step')) return; const dt = last ? Math.min(.034, (n - last) / 1000) : .016; last = n; tick(dt); draw(); lag += ((dt > .024 ? 1 : 0) - lag) * .012; if (lag > .6 && soft > .55 && S.mode === 'play') { soft -= .2; lag = 0; fit() } } // 느린 기기는 그림을 조금 거칠게 그려 빠르기를 지킨다
Art.ready.then(() => { last = 0; UI.boot(); requestAnimationFrame(loop) });
window.Game = { get S() { return S }, save, keep, DIFF, STAGES, ZONES, BOSS, starsOf, opened, say, alt, hold(v) { held = v; last = 0; P = null }, menu() { fresh(); held = false; last = 0 }, who, LS, set flags(v) { FLAGS = v }, play(lv, d) { save.d = d; keep(); fresh(lv, d); held = false; last = 0; launch(); Snd.play(1, S.z) }, fit };
window.__g = { get S() { return S }, set S(v) { S = v }, step(sec) { for (let i = 0; i < sec * 60; i++) tick(1 / 60); draw() }, launch, dash, hurt, fresh, take, best: () => save.best[save.d], alt, say, zone, draw, spawnBoss };
}
