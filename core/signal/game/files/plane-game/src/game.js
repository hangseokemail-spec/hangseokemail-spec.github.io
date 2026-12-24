'use strict';
{
const $ = document.getElementById('c'), g = $.getContext('2d'), Q = new URLSearchParams(location.search);
let W = 390, H = 780, K = 1;
function fit() { const w = innerWidth, h = innerHeight; const cw = Math.min(w, h * .62); W = 390; H = Math.min(900, Math.max(600, W * h / cw)); K = cw / W * Math.min(2, devicePixelRatio || 1); $.style.width = cw + 'px'; $.style.height = cw * H / W + 'px'; $.width = W * K | 0; $.height = H * K | 0; if (S) S.y = H * .79 }
let S = null;
const still = matchMedia('(prefers-reduced-motion:reduce)').matches;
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
// 보기용 기록. 실제 게임에서는 가족의 최고 높이가 선다
const FLAGS = [[2050, '가', '#ff3d7f'], [5300, '나', '#12b886'], [9300, '다', '#ffd21f']];
// 적: 0 벌(작음) 1 박쥐 2 가오리 3 매(덤빔) 4 방패연(쏨) 5 복어(큼, 터짐). RX·RY 는 맞는 넓이, KB 는 맞을 때 밀려나는 거리
const HP = [2, 7, 9, 10, 26, 68], RX = [25, 33, 40, 42, 54, 87], RY = [25, 27, 32, 46, 64, 82], KB = [10, 6, 4, 4, 1.6, 1], LANE = i => 39 + i * 78;

let best = 0; try { best = +localStorage.getItem('plane.best') || 0 } catch (e) {}
function fresh() {
  S = { mode: 'ready', t: 0, y: H * .79, x: W / 2, vx: 0, px: W / 2, lean: 0, dist: 0, sc: 0, hp: 1, saved: false, fire: 0, wide: 2, pow: 1, rate: 1, foes: [], shots: [], balls: [], bits: [], txt: [], pick: [], gates: [], rings: [],
    waves: [], chains: [], fly: [], sparks: [], form: '', shotN: 0, wind: null, nextWind: 24, zoom: 0, bestCh: 0, nextRow: .5, tm: 0, nextBall: 9, nextGate: 8, gateN: 0, gauge: 0, dash: 0, combo: 0, comboT: 0, stop: 0, slow: 0, shake: 0, flash: 0, z: 0, banner: null, tail: [], gnd: 1, sq: 1, glide: 0, need: 0, safe: 0, passed: 0, boss: null, bossDone: false, kills: 0, near: 0, lastWarn: 0, sway: 0, over: 0 };
  for (let i = 0; i < 9; i++) S.tail.push({ x: S.x, y: S.y + i * 7 });
}
fit(); fresh(); fit(); addEventListener('resize', fit);

// 조작: 손가락이 어디 있든 움직인 만큼만 간다. 할 일은 좌우뿐이고 돌진은 게이지가 차면 저절로 나간다(급히 피하다 잘못 나가는 일이 없게)
let P = null, keys = {};
$.addEventListener('pointerdown', e => {
  Snd.start(); P = { id: e.pointerId, x: e.clientX, y: e.clientY, y0: e.clientY, t: performance.now() }; try { $.setPointerCapture(e.pointerId) } catch (_) {}
  if (S.mode === 'over' && S.over > .9) { const y = (e.clientY - $.getBoundingClientRect().top) / $.getBoundingClientRect().height * H; if (y > H * .55) { fresh(); launch() } }
});
$.addEventListener('pointermove', e => {
  if (!P || e.pointerId !== P.id) return; const u = W / $.getBoundingClientRect().width;
  if (S.mode === 'play') S.px = cl(S.px + (e.clientX - P.x) * u * 1.35, 24, W - 24);
  if (S.mode === 'ready') { S.pull = cl(P.y0 - e.clientY, 0, 90); if (S.pull > 40) launch() }
  P.x = e.clientX; P.y = e.clientY;
});
const up = e => { if (P && e.pointerId === P.id) { if (S.mode === 'ready' && performance.now() - P.t < 400) launch(); P = null } };
$.addEventListener('pointerup', up); $.addEventListener('pointercancel', () => P = null);
addEventListener('keydown', e => { keys[e.key] = 1; if (e.key === ' ' || e.key === 'ArrowUp') { Snd.start(); if (S.mode === 'ready') launch(); else if (S.mode === 'over' && S.over > .9) { fresh(); launch() } } });
addEventListener('keyup', e => keys[e.key] = 0);
document.addEventListener('visibilitychange', () => { P = null; if (document.hidden) { if (Snd.ac) Snd.ac.suspend(); held = true } else { held = false; last = 0; if (Snd.ac) Snd.ac.resume() } });
const sb = document.getElementById('snd'); sb.onclick = () => { Snd.start(); Snd.mute(Snd.on); sb.textContent = Snd.on ? '소리 켬' : '소리 끔' };
let held = false;

function launch() { if (S.mode !== 'ready') return; S.mode = 'play'; S.sq = 1.35; S.boost = 1; S.shake = .5; Snd.dash(); banner(0); burst(S.x, S.y + 30, ['#fff', '#bcd0ff'], 14, 260) }
function dash(free) { if (S.mode !== 'play' || S.dash > 0 || (S.gauge < 100 && !free)) return; S.gauge = 0; S.dash = 1.7; S.stop = .085; S.sq = 1.4; S.shake = Math.max(S.shake, .8); S.flash = .5; Snd.dash(); S.rings.push({ x: S.x, y: S.y, r: 20, a: 1 }) }
function banner(i) { S.z = i; S.banner = { t: 0, z: i }; if (i) Snd.stage() }
function text(x, y, s, c = '#fff', z = 20) { F(z); const m = Math.min(W / 2, g.measureText(s).width * .62 + 10); S.txt.push({ x: cl(x, m, W - m), y, s, c, z, t: 0 }); if (S.txt.length > 14) S.txt.shift() }
function burst(x, y, cols, n, v = 320, up = 0) { for (let i = 0; i < n; i++) { const a = R(6.283), k = R(v, v * .25); S.bits.push({ x, y, vx: Math.cos(a) * k, vy: Math.sin(a) * k - up, r: R(6.28), vr: R(12, -12), f: R(6.28), vf: R(16, 7), s: R(11, 4), c: cols[i % cols.length], t: 0, l: R(1.1, .55), tri: i % 2 }) } if (S.bits.length > 260) S.bits.splice(0, S.bits.length - 260) }
function gauge(n) { if (S.dash > 0) n *= .2; const b = S.gauge; S.gauge = Math.min(100, S.gauge + n); if (b < 100 && S.gauge === 100) S.arm = .1 }

const foe = (k, x, y, o) => { const hp = Math.ceil(HP[k] * (1 + S.tm / 48)); S.foes.push(Object.assign({ x, y, x0: x, k, hp, max: hp, hit: 0, w: R(6.28), sq: 1 }, o)) };
// 적은 다섯 가지 편대로 온다. 바로 앞에 나온 편대는 다시 고르지 않는다
const FORM = {
  // 벽: 줄마다 꼭 뚫리는 벌 자리를 하나 둔다. 앞 줄의 약한 자리에서 세 칸 안에 둔다
  wall() { let w = cl((S.weak ?? 2) + Math.round(R(3.4, -3.4)), 0, 4); if (w === S.weak) w = (w + 2) % 5; S.weak = w; const k = S.tm > 26 && R() < .5 ? 2 : 1; for (let i = 0; i < 5; i++) foe(i === w ? 0 : k, LANE(i), -50 - Math.abs(i - 2) * 8); return 1 },
  // 벌 떼: 뱀처럼 줄지어 내려온다. 한꺼번에 터뜨리는 맛
  swarm() { const n = 9 + Math.min(5, S.tm / 18 | 0), c = R(W - 120, 120), d = R() < .5 ? 1 : -1; for (let i = 0; i < n; i++) foe(0, c, -40 - i * 34, { x0: c, amp: 84 * d, ph: i * .42, sp: 1.25 }); return 1.15 },
  // 화살촉: 벌이 감싸고 가운데에 박쥐가 있다
  arrow() { const c = R(W - 130, 130); for (let i = -3; i <= 3; i++) foe(Math.abs(i) < 2 ? 1 : 0, c + i * 36, -40 - (3 - Math.abs(i)) * 38, { sp: 1.1 }); return .9 },
  // 매: 빨간 줄로 노린 뒤 한 번에 내리꽂는다
  hawk() { const n = S.tm > 45 ? 3 : S.tm > 18 ? 2 : 1; for (let i = 0; i < n; i++) foe(3, cl(S.x + R(110, -110), 40, W - 40), -60, { dv: 1, aim: (S.tm < 25 ? 1.4 : 1.05) + i * .5 }); return .9 },
  // 방패연: 위에 버티고 서서 종이 탄을 쏜다
  kite() { const n = S.tm > 50 ? 2 : 1; for (let i = 0; i < n; i++) foe(4, n > 1 ? W * (.27 + i * .46) : R(W - 110, 110), -80, { stay: 5, gun: 1.1 + i * .6 }); for (let i = 0; i < 4; i++) foe(0, LANE(i) + 39, -190 - i % 2 * 30); return 1.2 },
  // 복어: 혼자 화면 절반을 막고, 터지면 둘레를 모두 휩쓴다
  puff() { const c = R(W - 130, 130); foe(5, c, -110, { sp: .62 }); for (let i = 0; i < 7; i++) { const a = i / 7 * 6.28; foe(i % 2 ? 1 : 0, cl(c + Math.cos(a) * 150, 26, W - 26), -110 + Math.sin(a) * 140, { sp: .62 }) } text(W / 2, H * .3, '큰 복어다!', '#ffe14a', 30); return 1.7 }
};
const PLAN = ['swarm', 'wall', 'arrow', 'hawk', 'swarm', 'puff', 'wall', 'kite'];
function row() {
  const n = S.rows = (S.rows || 0) + 1; let k = PLAN[n - 1];
  if (!k) { const pool = ['wall', 'wall', 'swarm', 'arrow', 'hawk', 'kite', 'puff'].filter(x => x !== S.lastF && !(x === 'puff' && n - (S.lastP || 0) < 6) && !(x === 'kite' && S.foes.some(f => f.k === 4))); k = pool[R(pool.length) | 0] }
  S.lastF = k; if (k === 'puff') S.lastP = n;
  if (n > 7 && R() < .4) { const d = R() < .5 ? -1 : 1; foe(2, d < 0 ? -60 : W + 60, H * R(.34, .2), { vx: -d * 165, sp: .4 }) }
  return FORM[k]();
}
// 90초까지 빨라지고 그 뒤로는 배치로 어려워진다. 줄 사이 거리는 거의 그대로 두고 생각할 시간만 줄인다
const curve = (t, a) => { for (let i = 1; i < a.length; i++) if (t < a[i][0]) return lerp(a[i - 1][1], a[i][1], (t - a[i - 1][0]) / (a[i][0] - a[i - 1][0])); return a[a.length - 1][1] };
const speed = () => curve(S.tm, [[0, 170], [10, 180], [20, 215], [40, 270], [60, 325], [90, 390]]) * (S.dash > 0 ? 3 : 1);
const every = () => curve(S.tm, [[0, 1.2], [10, 1.3], [20, 1.3], [40, 1.15], [60, 1.02], [90, .88]]);

const FC = { wide: '#12b886', pow: '#ff3d7f', rate: '#ff8a1f' };
// 연쇄: 마지막 겹이 터지면 색종이가 퍼져 옆 적의 겹도 벗긴다. 가까이서 터뜨릴수록 넓게 퍼진다
function wave(x, y, r, ch, p) { S.waves.push({ x, y, r, ch, p, t: .06 }) }
const buzz = n => { try { navigator.vibrate && navigator.vibrate(n) } catch (e) {} };
const stop = (t, gap = .12) => { if (S.t - (S.lastStop || -9) > gap) { S.stop = t; S.lastStop = S.t } };
function kill(f, dashed, ch) {
  if (f.dead) return; f.dead = 1; ch = ch || { n: 0, r: 0 }; ch.n++; ch.x = f.x; ch.y = f.y; ch.t = .22; if (!S.chains.includes(ch)) S.chains.push(ch); S.kills++; S.combo++; S.comboT = 1.6;
  const d = S.y - f.y, m = dashed ? 1 : d < 120 ? 5 : d < 190 ? 3 : d < 300 ? 2 : 1, huge = f.k === 5, big = m >= 5 || f.k >= 3, c = Art.tint[f.k]; if (m > 1) S.lift = Math.max(S.lift || 0, m * .1);
  if (huge) { wave(f.x, f.y, 270, ch, 99); S.stop = .15; S.lastStop = S.t; S.shake = 1; S.zoom = 1; S.flash = .55; S.balls = S.balls.filter(b => b.t > 0); for (let i = 0; i < 3; i++) S.rings.push({ x: f.x, y: f.y, r: 20 + i * 46, a: 1.5 - i * .2, s: 1 }); text(f.x, f.y, '펑!', '#ffe14a', 62); Snd.boom(); buzz(60); gauge(16); for (let i = 0; i < 6; i++) S.pick.push({ x: f.x + R(60, -60), y: f.y, vx: R(140, -140), vy: -200, r: 0 }) }
  else {
    if (ch.n === 1) ch.r = m >= 5 ? 130 : m === 3 ? 108 : m === 2 ? 84 : 0; if (ch.r && !dashed) wave(f.x, f.y, ch.r, ch);
    // 맞은 적은 구겨진 채 튕겨 날아가 다른 적을 친다
    if (f.k !== 4 && (m > 1 || dashed || R() < .4)) S.fly.push({ x: f.x, y: f.y, vx: (dashed ? Math.sign(f.x - S.x || 1) * R(620, 260) : cl((f.x - S.x) * 5, -260, 260) + R(170, -170)), vy: -R(880, 640), k: f.k, r: 0, vr: R(20, 11) * (R() < .5 ? -1 : 1), t: 0, n: 3, ch });
    if (big) { stop(.055); S.zoom = Math.max(S.zoom, .45); buzz(18) } else stop(.022, .09);
    S.shake = Math.min(1, Math.max(S.shake, dashed ? .55 : 0) + (big ? .4 : .2));
  }
  Snd.pop(S.combo, big);
  burst(f.x, f.y, [c, Art.lit(c, .45), '#fff', c], huge ? 70 : big ? 22 : 12, huge ? 760 : big ? 480 : 340);
  S.rings.push({ x: f.x, y: f.y, r: 12, a: 1, s: big }); S.sparks.push({ x: f.x, y: f.y, z: huge ? 190 : big ? 92 : 58, t: 0, r: R(1.5) });
  if (f.go && !dashed) { text(f.x, f.y, '받아쳤다!', '#ffe14a', 32); gauge(14) } else if (m >= 5 && !dashed && !huge) { text(f.x, f.y, '코앞!', '#ffe14a', 28); gauge(7) }
  gauge(1.7); if (!huge && R() < .22 + f.k * .1) S.pick.push({ x: f.x, y: f.y, vx: R(60, -60), vy: -120, r: 0 });
}
// 겹이 깎일 만큼 때린다. 맞을 때마다 뒤로 밀리고 하얗게 번쩍인다
function hit(f, n, ch, x = f.x, y = f.y) {
  const lay = Math.ceil(f.hp / f.max * 3), c = Art.tint[f.k]; f.hp -= n; if (S.t - (f.lit ?? -9) > .2) { f.lit = S.t; f.hit = 1 } f.sq = f.k === 5 ? .95 : f.k === 4 ? .9 : .8; if (!f.go) f.y -= KB[f.k]; S.sparks.push({ x, y, z: 30, t: 0, r: R(1.5) });
  if (f.hp <= 0) return kill(f, 0, ch); Snd.hit(f.k > 3);
  if (Math.ceil(f.hp / f.max * 3) < lay) { burst(x, y, [c, Art.lit(c, .5)], 8, 330); f.sq = f.k > 3 ? .84 : .64; S.shake = Math.min(1, S.shake + .12); stop(.02, .09) } else burst(x, y, ['#fff', c], 2, 220);
}
function hurt() {
  if (S.dash > 0 || S.safe > 0 || S.mode !== 'play' || S.glide > 0) return;
  S.stop = .1; S.shake = 1; S.flash = .7; S.combo = 0; Snd.tear(); burst(S.x, S.y, ['#fff', '#dfe6ff', '#bcd0ff'], 26, 420);
  S.wide > 1 && S.wide--;
  for (const f of S.foes) f.away = 1; S.balls = []; S.gates = []; S.wind = null; buzz(80);
  if (S.saved) return end();
  S.saved = true; S.glide = 2; S.pick = []; for (let i = 0; i < 14; i++) S.bits.push({ x: S.x, y: S.y, fold: i / 14, r: 0, vr: 6, f: i, vf: 9, s: 9, c: i % 2 ? '#f03a24' : '#ff8a5c', t: 0, l: 2, tri: i % 2 }); if (S.boss) S.boss.wait = 3;
}
function end() { S.mode = 'over'; S.over = 0; Snd.over(); const a = alt(S.dist); S.isBest = a > best; if (S.isBest) { best = a; try { localStorage.setItem('plane.best', a) } catch (e) {} } }

function tick(dt) {
  S.t += dt; S.sway += dt;
  if (S.stop > 0) { S.stop -= dt; S.shake = Math.max(0, S.shake - dt * 1.5); return }
  let k = S.slow > 0 ? .35 : 1; S.slow = Math.max(0, S.slow - dt); const real = dt; dt *= k;
  S.shake = Math.max(0, S.shake - real * 2.6); S.flash = Math.max(0, S.flash - real * 3); S.sq += (1 - S.sq) * Math.min(1, real * 9); S.zoom = Math.max(0, S.zoom - real * 4.5); for (const q of S.sparks) q.t += real; S.sparks = S.sparks.filter(q => q.t < .11);
  for (const b of S.bits) { b.t += dt; if (b.fold !== undefined) { const q = b.t / b.l, a = b.fold * 6.28 + q * 9, d = 130 * Math.sin(Math.min(1, q * 1.02) * 3.14) + 8; b.x = S.x + Math.cos(a) * d; b.y = S.y + Math.sin(a) * d * .7; b.r += b.vr * dt; b.f += b.vf * dt; continue } b.vx *= 1 - 2.2 * dt; b.vy = b.vy * (1 - 2 * dt) + 420 * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.r += b.vr * dt; b.f += b.vf * dt }
  S.bits = S.bits.filter(b => b.t < b.l); for (const t of S.txt) t.t += real; S.txt = S.txt.filter(t => t.t < .8);
  for (const r of S.rings) { r.r += (r.s ? 520 : 340) * real; r.a -= real * 3.6 } S.rings = S.rings.filter(r => r.a > 0);
  if (S.banner && (S.banner.t += real) > 2.6) S.banner = null;
  // 비행기: 손가락에 바로 붙고(60ms), 기울기와 꼬리는 늦게 따라온다
  if (S.mode === 'play') { if (keys.ArrowLeft) S.px = Math.max(24, S.px - 430 * real); if (keys.ArrowRight) S.px = Math.min(W - 24, S.px + 430 * real); if (Q.has('bot')) bot() }
  const ox = S.x; S.x += (S.px - S.x) * Math.min(1, real * (S.glide > 0 ? 9 : 26)); S.vx = (S.x - ox) / real; S.lean += (cl(S.vx / 900, -.5, .5) - S.lean) * Math.min(1, real * 12);
  let a = { x: S.x, y: S.y + (S.glide > 0 ? 12 : 20) }; S.tail.forEach((p, i) => { const tx = a.x + Math.sin(S.sway * 7 - i * .7) * (1 + i * .35), ty = a.y + 7; p.x += (tx - p.x) * Math.min(1, real * 24); p.y += (ty - p.y) * Math.min(1, real * 34); a = p });
  if (S.mode === 'ready') return;
  S.gnd += (0 - S.gnd) * Math.min(1, real * 7);
  if (S.mode === 'over') { S.over += real; for (const f of S.foes) f.y -= 60 * real; return }

  if (S.arm > 0 && (S.arm -= dt) <= 0) { if (S.glide > 0) S.arm = .1; else { dash(); text(S.x, S.y - 80, '돌진!', '#ffe14a', 34) } }
  S.lift = Math.max(0, (S.lift || 0) - dt); S.boost = Math.max(0, (S.boost || 0) - real * .8); S.safe = Math.max(0, S.safe - dt);
  S.tm += dt; S.dist += dt * (S.dash > 0 ? 430 : 105 + Math.min(75, S.dist * .009)) * (S.lift > 0 ? 1.6 : 1) * (S.boss ? .12 : 1);
  const z = zone(S.dist); if (z !== S.z) banner(z);
  if (S.passed < FLAGS.length && S.dist > FLAGS[S.passed][0]) { const f = FLAGS[S.passed++]; text(W / 2, H * .36, `${f[1]} 기록을 넘었어요!`, f[2], 26); Snd.stage(); burst(W / 2, H * .3, [f[2], '#fff'], 26, 420) }
  if (S.comboT > 0 && (S.comboT -= dt) <= 0) S.combo = 0;

  if (S.glide > 0) {
    if ((S.glide -= dt) <= 0) { S.glide = 0; S.safe = 1.4; S.sq = 1.4; S.flash = .5; Snd.gate(); text(S.x, S.y - 80, '다시 접었다!', '#ffe14a', 30); burst(S.x, S.y, ['#fff', '#ffe14a', '#f03a24'], 24, 420); S.nextRow = .7 }
  } else {
    // 발사
    if (S.dash <= 0 && (S.fire -= dt) <= 0) {
      S.fire = .115 / S.rate; const n = S.wide + (S.form === 'wide' ? 2 : 0), fan = S.form === 'wide' ? 150 : n > 2 ? 34 : 0; S.shotN++;
      for (let i = 0; i < n; i++) { const o = i - (n - 1) / 2; S.shots.push({ x: S.x + o * 15, y: S.y - 36 + Math.abs(o) * 8, vx: o * fan, vy: -980, p: S.pow }) }
      if (S.form === 'pow' && S.shotN % 5 === 0) S.shots.push({ x: S.x, y: S.y - 42, vx: 0, vy: -640, p: 5 + S.pow * 2, big: 1, got: [] });
      if (S.form === 'rate' && S.shotN % 3 === 0) for (const d of [-1, 1]) S.shots.push({ x: S.x + d * 34, y: S.y - 10, vx: d * 330, vy: -420, p: S.pow, home: 1 });
      S.kick = 1; Snd.shot()
    }
    if (S.dash > 0) { S.dash -= dt; if (S.dash <= 0) { S.safe = .9; S.rings.push({ x: S.x, y: S.y, r: 30, a: 1.6, s: 1 }); for (const f of S.foes) if (f.y > 0) kill(f, 1); S.balls = [] } }
    if (!S.boss) {
      if ((S.nextRow -= dt * (S.dash > 0 ? 2.6 : 1)) <= 0) S.nextRow = row() * every()
      if ((S.nextGate -= dt) <= 0) { S.nextGate = 13; S.nextRow += 1.3; const up = S.gateN % 2, o = up ? [['wide', '부채날개', 1], ['pow', '딱지날개', 1], ['rate', '번개날개', 1]].filter(q => q[0] !== S.form) : [['wide', '넓게'], ['pow', '세게'], ['rate', '빠르게']], a = (S.gateN++ >> 1) % o.length; S.gates.push({ y: -70, l: o[a], r: o[(a + 1) % o.length] }) }
      if (!S.bossDone && S.dist > 7000) { S.boss = { x: W / 2, y: -140, hp: 420, max: 420, t: 0, hit: 0, sq: 1, wait: 1.2, fold: 3 }; text(W / 2, H * .4, '종이 용이다!', '#ffe14a', 34); Snd.tear() }
    }
    if ((S.nextBall -= dt) <= 0 && S.dash <= 0) { S.nextBall = S.boss ? R(1.6, .9) : R(4.2, 2.2) - Math.min(1.2, S.dist / 9000); S.balls.push({ x: S.x, y: -60, t: .95, k: 0 }) }
  }
  S.kick = Math.max(0, (S.kick || 0) - dt * 14);
  if (!S.boss && S.glide <= 0 && !S.wind && (S.nextWind -= dt) <= 0) { S.wind = { t: 4, d: R() < .5 ? -1 : 1 }; S.nextWind = R(30, 22); text(W / 2, H * .36, '돌풍이다!', '#7dffb0', 34); Snd.gust() }
  if (S.wind) { S.wind.t -= dt; const q = Math.min(1, S.wind.t, 4 - S.wind.t) * S.wind.d; S.px = cl(S.px + q * 74 * dt, 24, W - 24); for (const f of S.foes) if (f.k < 2 && !f.away) { f.x0 = f.x0 + q * 46 * dt; if (!f.amp) f.x = f.x + q * 46 * dt } if (S.wind.t <= 0) S.wind = null }

  const v = speed();
  for (const f of S.foes) {
    f.w += dt * 9; f.hit = Math.max(0, f.hit - dt * 9); f.sq += (1 - f.sq) * Math.min(1, dt * 14); if (f.dead) continue;
    if (f.away) { f.y -= 700 * dt; if (f.y < -120) f.dead = 1; continue }
    if (f.dv) {
      if (f.aim > 0) { f.y += (92 - f.y) * Math.min(1, dt * 5); f.aim -= dt; if (f.aim > .34) f.x += (S.x - f.x) * Math.min(1, dt * 3.4); else if (!f.lock) { f.lock = 1; Snd.warn(3) } if (f.aim <= 0) { f.go = 1; Snd.dive() } }
      else { f.v = Math.min(1150, (f.v || 260) + 2600 * dt); f.y += f.v * dt * (S.dash > 0 ? 1.4 : 1); const o = Math.abs(f.x - S.x); if (!f.near && f.y > S.y + 20) { f.near = 1; if (o < 88 && S.dash <= 0) { S.near++; S.slow = .2; S.lift = .5; gauge(18); Snd.graze(); text(S.x, S.y - 58, '아슬아슬!', '#7dffb0', 28); burst(S.x + (f.x > S.x ? 26 : -26), S.y, ['#7dffb0', '#fff'], 10, 260) } } }
    } else if (f.stay > 0) {
      f.y += (128 - f.y) * Math.min(1, dt * 2.6); f.x += Math.sin(f.w * .2) * 26 * dt; f.stay -= dt * (S.dash > 0 ? 3 : 1);
      if ((f.gun -= dt) <= 0 && S.dash <= 0 && S.glide <= 0) { f.gun = 1.5; f.sq = 1.3; Snd.spit(); const a = Math.atan2(S.y - f.y, S.x - f.x); for (const o of S.tm > 40 ? [-.24, 0, .24] : [-.13, .13]) S.balls.push({ x: f.x, y: f.y + 40, t: 0, k: 0, s: 1, vx: Math.cos(a + o) * 310, vy: Math.sin(a + o) * 310 }) }
    } else {
      f.y += v * dt * (f.sp || 1);
      if (f.vx) { f.x += f.vx * dt; if (Math.abs(f.x - W / 2) > W / 2 + 90) f.dead = 1 } else if (f.amp) f.x = cl(f.x0 + Math.sin(f.y * .011 + f.ph) * f.amp, 26, W - 26);
    }
    if (S.dash > 0 && f.y > S.y - 120 - (f.k === 5 ? 60 : 0) && Math.abs(f.x - S.x) < 125 + (f.k === 5 ? 40 : 0)) kill(f, 1); else if (Math.abs(f.x - S.x) < RX[f.k] * .62 + 13 && Math.abs(f.y - S.y) < RY[f.k] * .62 + 15) hurt(); if (f.y > H + 90) f.dead = 1
  }
  for (const w of S.waves) if ((w.t -= dt) <= 0) { w.dead = 1; S.rings.push({ x: w.x, y: w.y, r: 20, a: .8, s: w.p }); for (const f of S.foes) if (!f.dead && !f.away && f.y > -20 && Math.hypot(f.x - w.x, f.y - w.y) < w.r + RX[f.k] * .4) hit(f, w.p || Math.ceil(Math.min(f.max, 14) * .5), w.ch) }
  for (const q of S.fly) { q.t += dt; q.x += q.vx * dt; q.y += q.vy * dt; q.vy += 300 * dt; q.r += q.vr * dt; if (q.x < 16 || q.x > W - 16) { q.vx *= -1; q.x = cl(q.x, 16, W - 16) } if (q.t > .06) for (const f of S.foes) if (!f.dead && !f.away && f.y > -30 && q.last !== f && Math.hypot(f.x - q.x, f.y - q.y) < RX[f.k] + 20) { q.last = f; q.vx = -q.vx * .7 + R(120, -120); stop(.03, .1); hit(f, 5 + S.pow * 2, q.ch, (f.x + q.x) / 2, (f.y + q.y) / 2); if (--q.n <= 0) q.dead = 1; break } if (q.t > 1.1 || q.y < -60) q.dead = 1 }
  for (const c of S.chains) if ((c.t -= dt) <= 0) { c.dead = 1; if (c.n >= 3) { text(W / 2, H * .27, `한 번에 ${c.n}장!`, '#ffe14a', 24 + Math.min(20, c.n * 2)); S.bestCh = Math.max(S.bestCh, c.n); S.shake = Math.min(1, S.shake + c.n * .1); gauge(c.n * .8) } }
  for (const s of S.shots) {
    if (s.home) { let b = null, bd = 1e9; for (const f of S.foes) if (!f.dead && !f.away && f.y > 0 && f.y < S.y - 20) { const d = Math.hypot(f.x - s.x, f.y - s.y); if (d < bd) { bd = d; b = f } } if (b) { const a = Math.atan2(b.y - s.y, b.x - s.x), q = Math.min(1, dt * 9); s.vx += (Math.cos(a) * 820 - s.vx) * q; s.vy += (Math.sin(a) * 820 - s.vy) * q } else s.vy -= 900 * dt }
    s.y += s.vy * dt; s.x += s.vx * dt; if (s.y < -40 || s.x < -40 || s.x > W + 40 || s.y > H + 40) s.dead = 1; const e = s.big ? 20 : 0;
    for (const f of S.foes) if (!f.dead && !f.away && Math.abs(f.x - s.x) < RX[f.k] + 4 + e && Math.abs(f.y - s.y) < RY[f.k] * .8 + e) { if (s.big) { if (s.got.includes(f)) continue; s.got.push(f); stop(.025, .1); hit(f, s.p, null, s.x, s.y); continue } s.dead = 1; hit(f, s.p, null, s.x, s.y); break }
    const b = S.boss; if (b && !s.dead && b.y > 20 && Math.abs(b.x - s.x) < 120 && s.y < b.y + 60 && s.y > b.y - 60 && !s.bs) { if (s.big) s.bs = 1; else s.dead = 1; b.hp -= s.p; if (S.t - (b.lit ?? -9) > .2) { b.lit = S.t; b.hit = 1 } b.sq = .96; Snd.hit(1); S.sparks.push({ x: s.x, y: s.y, z: 34, t: 0, r: R(1.5) }); burst(s.x, s.y, ['#fff', '#2fc0a0'], 2, 240); gauge(.35); const fo = Math.ceil(b.hp / b.max * 3); if (fo < b.fold) { b.fold = fo; S.stop = .12; S.shake = 1; S.zoom = 1; Snd.boom(); burst(b.x, b.y, ['#0d8f7c', '#e9e2ff', '#fff'], 50, 620); for (let i = 0; i < 4; i++) S.pick.push({ x: b.x + R(90, -90), y: b.y, vx: R(120, -120), vy: -160, r: 0 }) } }
  }
  if (S.boss) { const b = S.boss; b.t += dt; b.hit = Math.max(0, b.hit - dt * 9); b.sq += (1 - b.sq) * Math.min(1, dt * 12); b.y += (184 - b.y) * Math.min(1, dt * 1.6); b.x = W / 2 + Math.sin(b.t * .8) * 34; if (S.dash > 0) { b.hp -= 95 * dt; if (S.t - (b.lit ?? -9) > .2) { b.lit = S.t; b.hit = 1 } }
    if ((b.wait -= dt) <= 0 && S.glide <= 0) { b.wait = b.fold < 2 ? 1.5 : 1.9; b.n = (b.n || 0) + 1; b.sq = 1.16;
      if (b.n % 3 === 0) for (const d of [-1, 1]) foe(3, W / 2 + d * 120, 60, { dv: 1, aim: .9 + (d > 0 ? .5 : 0) });
      else if (b.n % 2) { const gap = R(4) | 0; for (let i = 0; i < 5; i++) if (i !== gap) foe(i % 2 ? 0 : 1, LANE(i), b.y + 40, { sq: .6 }) }
      else { Snd.spit(); const a = Math.atan2(S.y - b.y, S.x - b.x); for (let i = -3; i <= 3; i++) S.balls.push({ x: b.x, y: b.y + 50, t: 0, k: 0, s: 1, vx: Math.cos(a + i * .2) * 330, vy: Math.sin(a + i * .2) * 330 }) } }
    if (b.hp <= 0) { S.boss = null; S.bossDone = true; S.saved = false; S.zoom = 1; Snd.boom(); buzz(120); S.stop = .4; S.shake = 1; S.flash = 1; for (let i = 0; i < 4; i++) S.rings.push({ x: b.x + R(80, -80), y: b.y + R(40, -40), r: 10 + i * 30, a: 1.5, s: 1 }); burst(b.x, b.y, ['#0d8f7c', '#e9e2ff', '#fff', '#ffe14a', '#ff3d7f', '#12b886'], 150, 760); Snd.pop(12, 1); Snd.dash(); Snd.stage(); text(W / 2, H * .4, '활짝 펴졌다!', '#ffe14a', 36); for (const f of S.foes) kill(f, 1); S.nextRow = 2.4; S.nextGate = 1.2 } }
  for (const b of S.balls) {
    if (b.t > 0) { b.t -= dt; if (b.t > .38) b.x += (S.x - b.x) * Math.min(1, dt * 5); const q = b.t / .95 * 4 | 0; if (q !== b.q) { b.q = q; Snd.warn(4 - q) } continue }
    if (b.s) { b.x += b.vx * dt; b.y += b.vy * dt } else b.y += (760 + S.dist * .02) * dt; b.k += dt * 7; const d = Math.hypot(b.x - S.x, (b.y - S.y) * .9);
    if (d < (b.s ? 23 : 33)) { if (S.dash > 0) { b.dead = 1; burst(b.x, b.y, ['#c9bda6', '#fff', '#ff8a1f'], 16) } else hurt() } b.min = Math.min(b.min ?? 999, d);
    if (!b.near && b.y > S.y + 14 && b.min < (b.s ? 58 : 74)) { b.near = 1; S.near++; S.slow = .16; S.lift = .5; gauge(b.s ? 9 : b.min < 50 ? 26 : 18); Snd.graze(); text(S.x, S.y - 58, b.min < 50 ? '스쳤다!' : '아슬아슬!', '#7dffb0', 27); burst(S.x + (b.x > S.x ? 26 : -26), S.y, ['#7dffb0', '#fff'], 9, 240) }
    if (b.y > H + 60 || b.x < -40 || b.x > W + 40) b.dead = 1;
  }
  for (const G of S.gates) { G.y += (150 + S.dist * .008) * dt; if (!G.done && G.y > S.y - 24) { G.done = 1; const c = S.x < W / 2 ? G.l : G.r; if (c[2]) { S.form = c[0]; S.zoom = 1; S.flash = .5; S.stop = .1; Snd.dash(); burst(S.x, S.y, [FC[c[0]], '#fff', '#ffe14a'], 40, 620); text(W / 2, H * .42, c[1] + '로 변신!', '#ffe14a', 38) } else if (c[0] === 'wide') S.wide = Math.min(5, S.wide + 1); else if (c[0] === 'pow') S.pow++; else if (c[0] === 'rate') S.rate = Math.min(2, S.rate * 1.28); S.sq = 1.4; S.shake = Math.max(S.shake, .4); Snd.gate(); if (!c[2]) text(S.x, S.y - 66, c[1] + '!', '#ffe14a', 30); burst(S.x, S.y, ['#fff', '#ffe14a'], 18, 380); S.rings.push({ x: S.x, y: S.y, r: 16, a: 1, s: 1 }); for (const f of S.foes) if (f.y > S.y - 90) f.dead = 1 } if (G.y > H + 80) G.dead = 1 }
  for (const p of S.pick) { p.r += dt * 5; if (p.piece) { p.y += p.vy * dt } else { p.vy = Math.min(190, p.vy + 420 * dt); p.x = cl(p.x + p.vx * dt, 14, W - 14); p.y += p.vy * dt } const d = Math.hypot(p.x - S.x, p.y - S.y), m = S.dash > 0 ? 260 : p.piece ? 58 : 84; if (d < m) { p.x += (S.x - p.x) * Math.min(1, dt * 14); p.y += (S.y - p.y) * Math.min(1, dt * 14) } if (d < 26) { p.dead = 1; S.sc++; gauge(2); Snd.pick(S.combo) } if (p.y > H + 30) p.dead = 1 }
  for (const k of ['waves', 'chains', 'foes', 'shots', 'balls', 'gates', 'pick', 'fly']) S[k] = S[k].filter(o => !o.dead);
}
function bot() { // 시험용: 스스로 피하고 쏜다
  let bx = S.px, bs = -1e9; for (let x = 30; x < W - 20; x += 12) { let s = -Math.abs(x - S.x) * .15; for (const f of S.foes) { const d = S.y - f.y; if (d < -30 || f.away) continue; const o = Math.abs(f.x - x), rx = RX[f.k] + 14; if (f.dv && f.lock && o < 60) s -= 420; if (o < rx && d < 170 + (f.k === 5 ? 120 : 0)) s -= 400 * (1 - d / 400); if (o < 34) s += 60 / (1 + f.hp * .25) } for (const b of S.balls) { const o = Math.abs(b.x - x); if (b.s) { const q = (S.y - b.y) / Math.max(1, b.vy), bx2 = b.x + b.vx * q; if (q > -.1 && q < .7 && Math.abs(bx2 - x) < 38) s -= 380 } else if (o < 62) s -= b.t > .38 ? 0 : 500; else if (o < 78 && b.t <= .38) s += 30 } if (S.glide > 0) for (const p of S.pick) s += 80 / (1 + Math.abs(p.x - x) * .1 + Math.abs(p.y - S.y) * .02); if (s > bs) { bs = s; bx = x } } S.px += cl(bx - S.px, -9, 9) }

// ───── 그리기 ─────
const spr = (o, x, y, r = 0, sx = 1, sy = sx) => { g.save(); g.translate(x, y); if (r) g.rotate(r); g.scale(sx, sy); g.drawImage(o.img, -o.w / 2, -o.h / 2, o.w, o.h); g.restore() };
const F = (z, w = 0) => g.font = w ? `600 ${z}px "Gothic A1",sans-serif` : `${z}px "Black Han Sans","Gothic A1",sans-serif`;
function label(s, x, y, z, c = '#fff', w = 0, al = 'center') { F(z, w); g.textAlign = al; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.strokeStyle = '#0a1550'; g.lineWidth = Math.max(3, z * .22); g.strokeText(s, x, y); g.fillStyle = c; g.fillText(s, x, y) }
// 하얗게 번쩍이는 그림은 한 번만 만들어 두고 쓴다
function lite(o, x, y, r, sx, sy, a) {
  if (!o.white) { const c = o.white = document.createElement('canvas'), q = c.getContext('2d'); c.width = Math.ceil(o.w); c.height = Math.ceil(o.h); q.drawImage(o.img, 0, 0, c.width, c.height); q.globalCompositeOperation = 'source-in'; q.fillStyle = '#fff'; q.fillRect(0, 0, c.width, c.height) }
  g.globalAlpha = a; spr({ img: o.white, w: o.w, h: o.h }, x, y, r, sx, sy); g.globalAlpha = 1
}
const stars = Array.from({ length: 70 }, (_, i) => [R(W), R(1), R(2.4, .8), R(6)]), city = Array.from({ length: 13 }, (_, i) => [i * 34 - 20, R(120, 46), R(36, 26), i]);
function sky() {
  const i = zone(S.dist), n = ZONES[Math.min(ZONES.length - 1, i + 1)], z = ZONES[i], t = n === z ? 0 : cl((S.dist - n[0] + 500) / 500, 0, 1), G = g.createLinearGradient(0, 0, 0, H);
  G.addColorStop(0, Art.mix(z[4], n[4], t)); G.addColorStop(1, Art.mix(z[5], n[5], t)); g.fillStyle = G; g.fillRect(-20, -20, W + 40, H + 40);
  const im = k => Art.bg['bg' + k], d = S.dist;
  const dark = cl((d - 4600) / 2600, 0, 1); if (dark > 0) { for (const s of stars) { const y = (s[1] * H + d * .12 * s[2]) % H; g.globalAlpha = dark * (.55 + .45 * Math.sin(S.t * 2 + s[3])); g.fillStyle = '#fff'; g.fillRect(s[0], y, s[2], s[2] * (S.dash > 0 ? 9 : 1)) } g.globalAlpha = 1 }
  const au = cl(1 - Math.abs(d - 9500) / 1700, 0, 1); if (au > 0) for (let k = 0; k < 3; k++) { g.globalAlpha = au * .34; g.fillStyle = ['#2cffb0', '#26d3ff', '#c04dff'][k]; g.beginPath(); for (let x = -10; x <= W + 10; x += 20) g.lineTo(x, H * (.16 + k * .1) + Math.sin(x * .013 + S.t * .7 + k * 2) * 42); for (let x = W + 10; x >= -10; x -= 20) g.lineTo(x, H * (.4 + k * .1) + Math.sin(x * .016 + S.t * .5 + k) * 60); g.fill() } g.globalAlpha = 1;
  // 떠나온 동네
  const gy = d * .62, tw = Art.town; if (tw && gy < 460) g.drawImage(tw.img, -10, H - (W + 20) * tw.h / tw.w + gy + 4, W + 20, (W + 20) * tw.h / tw.w);
  const cd = cl(1 - (d - 3300) / 1500, 0, 1) * cl((d + 400) / 700, 0, 1); if (cd > 0) for (let k = 0; k < 9; k++) { const o = Art.clouds[k % Art.clouds.length], par = .5 + (k % 3) * .42, y = ((k * 197 + d * par) % (H + 260)) - 130, x = k % 2 ? W - 14 + (k * 31 % 46) : 14 - (k * 23 % 46); g.globalAlpha = cd * (.55 + (k % 3) * .2); { const z = .5 + (k % 3) * .28; spr(o, x, y, 0, (k % 2 ? 1 : -1) * z, z) } } g.globalAlpha = 1;
  if (d > 9900 && Art.station) { const y = (d - 9900) * .16 - 130; if (y < H + 160) spr(Art.station, W * .66, y, -.22) }
  for (let k = S.passed; k < FLAGS.length; k++) { const f = FLAGS[k], y = S.y - (f[0] - d) * 1.1; if (y > -60) { g.globalAlpha = .9; g.fillStyle = f[2]; for (let x = 0; x < W; x += 22) g.fillRect(x, y, 13, 3); g.globalAlpha = 1; label(f[1] + ' 기록 ' + say(alt(f[0])), W - 12, y - 16, 17, f[2], 0, 'right') } }
  const sp = S.dash > 0 ? 1 : S.boost || 0; if (sp > 0) { g.fillStyle = '#fff'; for (let i = 0; i < 26; i++) { const x = (i * 67.3) % W, l = 90 + i % 5 * 40, y = (i * 131 + S.t * 2300) % (H + 260) - 200; g.globalAlpha = .5 * sp; g.beginPath(); g.moveTo(x - 2.4, y + l); g.lineTo(x, y); g.lineTo(x + 2.4, y + l); g.fill() } g.globalAlpha = 1 }
}
// 가만히 두면 2초마다 스스로 한 번 떴다 내려와 방법을 보여 준다
const hop = () => { const q = S.t % 2.6 - 1.6; return q > 0 && !P ? Math.sin(q * 3.14) * 46 : 0 };
function hero() {
  const out = S.mode === 'over', gl = S.glide > 0 || out, bl = S.safe > 0 && S.dash <= 0 && (S.t * 14 | 0) % 2; if (bl) g.globalAlpha = .55;
  const torn = S.glide > 1.72, y = S.y + Math.sin(S.sway * 3) * 3 + S.gnd * (H * .21 - 86) - (S.mode === 'ready' ? (S.pull || 0) * .5 + hop() : 0) + (S.kick || 0) * 3 + (out ? S.over * S.over * 60 : 0), sy = S.sq, sx = 1 / Math.sqrt(sy);
  if (S.mode === 'ready' || S.gnd > .02) { g.fillStyle = '#0a155066'; g.beginPath(); g.ellipse(S.x, H - 50, 46, 9, 0, 0, 7); g.fill() }
  if (S.dash > 0) { const f = 1 + Math.sin(S.t * 60) * .1; for (const [w, h, c] of [[64, 210, '#ff5a1f'], [44, 156, '#ffd21f'], [22, 100, '#fff']]) Art.poly(g, [[S.x - w / 2, y + 10], [S.x, y + h * f], [S.x + w / 2, y + 10], [S.x, y - 40]], c) }
  else if (!gl && S.mode === 'play') for (const s of [-1, 1]) Art.poly(g, [[S.x + s * 20 - 4, y + 11], [S.x + s * 21, y + 33 + R(12)], [S.x + s * 20 + 4, y + 11]], '#ffd21f');
  // 꼬리는 몸보다 늦게(약 0.25초) 따라와 두 번 흔들린다
  const e = S.tail[6], a = Math.atan2(S.x - e.x, 52), t = Art.tail; g.save(); g.translate(S.x - S.lean * 8, y + (gl ? 14 : 17)); g.rotate(a + Math.sin(S.sway * 7) * .05); g.scale(1, S.dash > 0 ? 1.15 : 1); g.drawImage(t.img, -t.w / 2, 0, t.w, t.h); g.restore();
  const o = torn ? Art.torn : gl ? Art.glide : S.dash > 0 ? Art.jet : Math.abs(S.lean) > .2 ? Art.bank : Art.hero;
  if (o === Art.bank) spr(o, S.x, y, S.lean * .35, sx * (S.lean > 0 ? -1 : 1), sy);
  else spr(o, S.x, y, torn ? (2 - S.glide) * 22 : S.lean * .6 + (gl ? Math.sin(S.sway * 5) * .1 : 0), sx, gl ? 1 + Math.sin(S.sway * 9) * .03 : sy);
  if (S.dash > 0) { g.strokeStyle = '#fff'; g.lineWidth = 5; g.globalAlpha = .85; g.beginPath(); g.moveTo(S.x - 66, y + 30); g.quadraticCurveTo(S.x, y - 130, S.x + 66, y + 30); g.stroke() }
  g.globalAlpha = 1;
}
function draw() {
  g.setTransform(K, 0, 0, K, 0, 0); const q = still ? 0 : S.shake ** 2 * 8; g.save(); g.translate(Math.sin(S.t * 91) * q, Math.cos(S.t * 77) * q); if (S.zoom > 0 && !still) { const z = 1 + S.zoom * .035; g.translate(W / 2, H / 2); g.scale(z, z); g.translate(-W / 2, -H / 2) }
  sky();
  for (const G of S.gates) for (const [o, x] of [[G.l, W * .25], [G.r, W * .75]]) { const near = !G.done && (S.x < W / 2) === (x < W / 2), c = FC[o[0]]; g.save(); g.translate(x, G.y); if (G.done) g.globalAlpha = .25; g.globalAlpha *= near ? .95 : .6; Art.poly(g, [[-90, -36], [90, -36], [-90, 36]], c); Art.poly(g, [[90, -36], [90, 36], [-90, 36]], Art.lit(c, -.2)); g.globalAlpha = 1; label(o[1], 0, 1, near ? 34 : 29); g.restore() }
  for (const b of S.balls) if (b.t > 0) { const f = (b.t * 12 | 0) % 2; g.globalAlpha = .2 + .3 * (1 - b.t); g.fillStyle = '#ff2b2b'; g.fillRect(b.x - 23, 0, 46, H); g.globalAlpha = 1; label('!', b.x, 104, f ? 46 : 38, '#ff4a3a') }
  for (const p of S.pick) { if (p.piece) { g.globalAlpha = .35; g.fillStyle = '#ffe14a'; g.beginPath(); g.arc(p.x, p.y, 24 + Math.sin(S.t * 8) * 3, 0, 7); g.fill(); g.globalAlpha = 1 } const s = p.piece ? 1.5 : .85; spr(Art.sheet, p.x, p.y, p.r * .4, s * Math.cos(p.r), s) }
  if (S.boss) { const b = S.boss, sq = b.sq * (1 + Math.sin(b.t * 2.4) * .02); spr(Art.boss, b.x, b.y, Math.sin(b.t * .8) * .06, 1 / sq, sq); if (b.hit > .1) lite(Art.boss, b.x, b.y, Math.sin(b.t * .8) * .06, 1 / sq, sq, b.hit * .4); g.fillStyle = '#0a1550'; g.fillRect(45, 80, W - 90, 14); g.fillStyle = '#ff3d7f'; g.fillRect(48, 83, (W - 96) * Math.max(0, b.hp / b.max), 8) }
  for (const f of S.foes) if (f.dv && f.aim > 0 && !f.away) { const q = f.lock ? .55 : .22, w = f.lock ? 15 : 7; g.globalAlpha = q; g.fillStyle = '#ff2b2b'; g.fillRect(f.x - w, f.y + 30, w * 2, H); g.globalAlpha = 1 }
  for (const f of S.foes) {
    const o = (f.hp < f.max * .55 && Art.open[f.k]) || Art.foes[f.k], sq = f.sq, fl = f.k === 4 ? 1 : 1 + Math.sin(f.w * (f.k ? 1 : 2.4)) * (f.k === 5 ? .025 : .09), low = 1 - Math.max(0, f.hp / f.max), s = f.k === 5 ? 1 + low * .22 : 1, r = Math.sin(f.w * .5) * (f.k === 4 ? .09 : .05), jx = f.k === 5 && low > .5 ? Math.sin(S.t * 70) * 3 * low : 0, st = f.go ? 1.25 : 1;
    spr(o, f.x + jx, f.y, r, fl * s / sq / Math.sqrt(st), s * sq * st); if (f.hit > .15) lite(o, f.x + jx, f.y, r, fl * s / sq, s * sq * st, f.hit * .45)
  }
  for (const q of S.fly) { const o = Art.open[q.k] || Art.foes[q.k]; g.globalAlpha = .3; spr(o, q.x - q.vx * .03, q.y - q.vy * .03, q.r - .4, .8); g.globalAlpha = 1; spr(o, q.x, q.y, q.r, .86) }
  for (const s of S.shots) if (s.big) { g.globalAlpha = .35; spr(Art.ddakji, s.x, s.y + 20, S.t * 22 - .5, 1.7); g.globalAlpha = 1; spr(Art.ddakji, s.x, s.y, S.t * 22, 1.8) } else spr(Art.dart, s.x, s.y, Math.atan2(s.vx, -s.vy), (s.home ? 1.1 : 1.53) + (s.p - 1) * .2, (s.home ? .9 : 1.53) + (s.p - 1) * .14);
  for (const b of S.balls) if (b.t <= 0 && b.s) { g.save(); g.translate(b.x, b.y); g.rotate(b.k); Art.poly(g, [[-13, 0], [0, -13], [13, 0], [0, 13]], '#3b2417'); Art.poly(g, [[-10, 0], [0, -10], [10, 0], [0, 10]], '#ff4a3a'); Art.poly(g, [[-10, 0], [0, -10], [0, 10]], '#ffd0a0'); g.restore() }
  for (const b of S.balls) if (b.t <= 0 && !b.s) spr(Art.ball, b.x + 4, b.y - 30, -.5 + Math.sin(b.k * 3) * .06, 1 + Math.sin(b.k * 5) * .05)
  if (S.wind) { g.strokeStyle = '#fff'; g.lineWidth = 3; g.globalAlpha = .4 * Math.min(1, S.wind.t, 4 - S.wind.t); for (let i = 0; i < 12; i++) { const y = i * 71 % H, x = ((S.t * 700 + i * 97) % (W + 200)) * S.wind.d + (S.wind.d < 0 ? W + 100 : -100); g.beginPath(); g.moveTo(x, y); g.lineTo(x - S.wind.d * (60 + i % 4 * 30), y - 6); g.stroke() } g.globalAlpha = 1 }
  if (S.kick > .55 && S.mode === 'play' && S.dash <= 0) Art.poly(g, [[S.x - 14, S.y - 37], [S.x, S.y - 66], [S.x + 14, S.y - 37], [S.x, S.y - 30]], S.form ? Art.lit(FC[S.form], .5) : '#fff3b0');
  hero();
  for (const q of S.sparks) { const e = q.t / .11, z = q.z * (.55 + e * .6); g.save(); g.translate(q.x, q.y); g.rotate(q.r); g.globalAlpha = 1 - e * .6; g.fillStyle = '#fff'; g.beginPath(); for (let i = 0; i < 8; i++) { const a = i * .7854, r = i % 2 ? z * .16 : z * (i % 4 ? .62 : 1) * .6; g.lineTo(Math.cos(a) * r, Math.sin(a) * r) } g.fill(); g.restore() }
  for (const r of S.rings) { g.globalAlpha = Math.min(1, r.a); g.strokeStyle = '#fff'; g.lineWidth = (r.s ? 12 : 7) * Math.min(1, r.a); g.beginPath(); for (let i = 0; i <= 10; i++) { const a = i / 10 * 6.283; g.lineTo(r.x + Math.cos(a) * r.r, r.y + Math.sin(a) * r.r) } g.stroke() } g.globalAlpha = 1;
  for (const b of S.bits) { g.save(); g.translate(b.x, b.y); g.rotate(b.r); const c = Math.cos(b.f); g.scale(c, 1); g.globalAlpha = Math.min(1, (b.l - b.t) * 4); g.fillStyle = c > 0 ? b.c : Art.lit(b.c, -.25); g.beginPath(); g.moveTo(-b.s, -b.s); g.lineTo(b.s, -b.s); if (!b.tri) g.lineTo(b.s, b.s); g.lineTo(-b.s, b.s); g.fill(); g.restore() } g.globalAlpha = 1;
  for (const t of S.txt) { const e = t.t < .1 ? .5 + t.t * 7 : Math.max(1, 1.2 - (t.t - .1) * 2); g.save(); g.translate(t.x, t.y - t.t * 46); g.scale(e, e); g.globalAlpha = Math.min(1, (.8 - t.t) * 4); label(t.s, 0, 0, t.z, t.c); g.restore() }
  g.restore();
  if (S.flash > 0 && !still) { g.globalAlpha = S.flash * .6; g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); g.globalAlpha = 1 }
  hud();
}
function hud() {
  if (S.mode === 'ready') { const u = Math.sin(S.t * 4); label('종이비행단', W / 2, H * .2, 58); label('위로 밀면 이륙', W / 2, H - 218, 27, '#ffe14a'); for (let i = 0; i < 3; i++) { g.globalAlpha = .35 + .65 * Math.max(0, Math.sin(S.t * 5 - i)); Art.poly(g, [[W / 2 - 15, H - 165 - i * 13], [W / 2, H - 176 - i * 13], [W / 2 + 15, H - 165 - i * 13], [W / 2, H - 170 - i * 13]], '#fff') } g.globalAlpha = 1; if (best) label('내 최고 높이 ' + say(best), W / 2, H * .2 + 48, 18, '#fff', 1); return }
  const a = alt(S.dist);
  if (S.mode === 'play') {
    label(say(a), 14, 32, 34, '#fff', 0, 'left'); label('색종이 ' + S.sc + '장', 14, 60, 16, '#fff', 1, 'left');
    if (S.combo > 3) label(S.combo + '연속', W - 14, 88, 22, '#ffe14a', 0, 'right');
    if (S.glide > 0) label('다람쥐 활공!', W / 2, H * .3, 30, '#ffe14a');
    const full = S.gauge >= 100, w = 220, x = W / 2 - w / 2, y = H - 40; g.fillStyle = '#0a1550'; g.fillRect(x - 4, y - 4, w + 8, 20); g.fillStyle = full ? ((S.t * 8 | 0) % 2 ? '#fff' : '#ffe14a') : '#ff8a1f'; g.fillRect(x, y, w * (S.dash > 0 ? cl(S.dash / 1.7, 0, 1) : S.gauge / 100), 12); if (S.tm < 14 && S.near < 1) label('터뜨리고 스칠수록 돌진이 차요', W / 2, y - 20, 16, '#fff', 1);
    if (S.banner) { const b = S.banner, z = ZONES[b.z], e = b.t < .2 ? b.t / .2 : b.t > 2.2 ? (2.6 - b.t) / .4 : 1; g.globalAlpha = e; label(z[2] + (z[1] ? ' ' + say(z[1]) : ''), W / 2, H * .13 + 6, 27); label(z[3], W / 2, H * .13 + 32, 16, '#fff', 1); g.globalAlpha = 1 }
  } else {
    const e = cl(S.over * 1.6, 0, 1); g.globalAlpha = e * .72; g.fillStyle = '#081250'; g.fillRect(0, 0, W, H); g.globalAlpha = e;
    label('여기까지 날았어요', W / 2, H * .17, 25); label(say(a), W / 2, H * .17 + 58, 66, '#ffe14a'); if (S.isBest) label('내 최고 높이!', W / 2, H * .17 + 106, 23, '#7dffb0');
    label(S.bestCh > 2 ? `한 번에 ${S.bestCh}장!` : `종이 동물 ${S.kills}마리`, W / 2, H * .41, 30, '#7dffb0'); const n = FLAGS.find(f => alt(f[0]) > a); label(n ? `${n[1]} 기록까지 ${say(alt(n[0]) - a)}` : '세 기록을 모두 넘었어요', W / 2, H * .41 + 40, 20);
    const bw = 236, by = H * .62; Art.poly(g, [[W / 2 - bw / 2, by], [W / 2 + bw / 2, by], [W / 2 - bw / 2, by + 74]], '#ff5a36'); Art.poly(g, [[W / 2 + bw / 2, by], [W / 2 + bw / 2, by + 74], [W / 2 - bw / 2, by + 74]], '#e23c1c'); label('다시 날기', W / 2, by + 38, 34); label('기록 셋은 보기로 넣은 값이에요', W / 2, H - 34, 14, '#fff', 1); g.globalAlpha = 1
  }
}
const chars = [...new Set(document.querySelector('script[src="game.js"]') ? '종이비행단큰복펑받쳤풍채딱지번변신터뜨리칠수록위로밀면륙돌진스쳐피하차요다람쥐활공시접었넓게세빠르아슬코앞한번에장색연속내최고높여기까지날가나기록남은넘이용활짝펴졌!0123456789,.kmㆍ마리동물셋을모두보값예어뜬뭉구름객길오존층별똥늘로라우주정거먼 !' : '')].join('');
if (document.fonts) document.fonts.load('30px "Black Han Sans"', chars), document.fonts.load('600 16px "Gothic A1"', chars + '옥상에서막떠올랐이쯤피큰행들니햇빛속자외선타하커튼걸려사람살며연해안제무도본');
let last = 0;
function loop(n) { requestAnimationFrame(loop); if (held || Q.has('step')) return; const dt = last ? Math.min(.034, (n - last) / 1000) : .016; last = n; tick(dt); draw(); if (S.mode === 'play') Snd.music(S.boss ? 3 : Math.min(3, S.z), S.boss || S.dash > 0) }
Art.ready.then(() => { last = 0; requestAnimationFrame(loop) });
window.__g = { get S() { return S }, set S(v) { S = v }, step(sec) { for (let i = 0; i < sec * 60; i++) tick(1 / 60); draw() }, launch, dash, hurt, fresh, best: () => best, alt, say, zone, draw };
}
