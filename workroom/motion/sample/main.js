import { Actor } from '../actor.js';
import { fixHouse } from '../house-fix.js';
import { MINDS, EMO, mindOf, feel } from '../mind.js';
import { Body } from '../world.js';
import { Stage, Closeup } from '../stage.js';
import { STATES, plan } from '../story.js';
import { glbBody } from '../glb.js'; import { skin } from '../skin.js'; import { skin as skin2 } from '../skin2.js';
import glb from '../body/claude_a.glb'; import peng from '../body/astra.glb'; import pick from '../body/pickle.glb'; import opb from '../body/claude_b.glb'; import neon from '../body/gemini.glb'; import muse from '../body/muse.glb'; import grok from '../body/grok.glb'; import vooy from '../body/vooy.glb'; import duet from '../body/duet_b.glb'; import courier from '../body/courier.glb'; import house from '../../house1/house.json';
const $ = s => document.querySelector(s), HE = globalThis.HOUSE1.create(fixHouse(house), {});
globalThis.createImageBitmap = undefined;   // 견본은 한 장짜리라 그림을 fetch 없이 읽게 함
const body = async (url, id, mat, hand, wing) => Object.assign(await glbBody(url, { name: id, mat, hand, wing }), { mind: id });
const BODY = await Promise.all([body(glb, 'claude_a', skin), body(peng, 'astra', skin2, [.315, .24, .04], 1), body(pick, 'pickle', skin2, [.30, .27, .07]), body(opb, 'claude_b', skin2, [.30, .24, .06]), body(neon, 'gemini', skin2, [.30, .24, .06]), body(muse, 'muse', skin2, [.30, .22, .06]), body(grok, 'grok', skin2, [.33, .24, .06]), body(vooy, 'vooy', skin2, [.30, .24, .06]), body(duet, 'duet_b', skin2, [.28, .24, .06]), body(courier, 'courier', skin2, [.28, .24, .06])]);   // 새 모델이 오면 여기에 하나씩 더함
const NAME = ['오퍼스 A', '아스트라', '피클', '오퍼스 B', '네온', '뮤즈', '그록', '부이', '듀엣', '배달'], L = BODY.map((B, i) => { const A = new Actor(B, mindOf(B.mind)); return new Body(B.mind, A, HE, [[690, 600], [650, 620], [725, 620], [610, 660], [680, 660], [740, 650], [640, 690], [600, 700], [710, 690], [560, 700]][i]); });
L[0].yaw = .4; { const c = $('.cu'); for (const o of [...document.querySelectorAll('.cu')].slice(1)) o.remove(); for (let i = 1; i < L.length; i++) $('.duo').append(c.cloneNode(true)); $('.duo').style.setProperty('--n', L.length); if (L.length > 3) $('.duo').classList.add('many'); if (L.length > 5) $('.duo').classList.add(L.length > 6 ? 'ten' : 'six'); }
const stage = new Stage($('#all canvas'), HE), CU = [...document.querySelectorAll('.cu canvas')].slice(0, L.length).map(c => new Closeup(c)); let state = L.map(() => ''), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const FULL = { x: 124, y: 128, w: 904, h: 640 }; window.M = { L, HE, stage, set, plan, EMO, emo(k) { L.forEach(b => b.D.now(...feel(b.A.mind, k))); }, run(s) { for (let i = 0; i < s * 30; i++) { T += 1 / 30; sim(1 / 30); CU.forEach((c, j) => c.draw && turn(c, L[j])); } VW.forEach(o => { o.V = null; }); } }; const turn = (c, b) => c.follow(b, 1 / 30);
function fit() { const d = Math.min(2, devicePixelRatio || 1); for (const c of document.querySelectorAll('canvas')) { const r = c.getBoundingClientRect(); c.width = r.width * d; c.height = r.height * d; } }
function set(i, st, late = 0) { state[i] = st; if (state[0] === 'sleep') HE.wake = 0; L[i].todo([...(late ? [{ wait: late }] : []), ...plan(L[i], st, i, HE)]); paint(); }
if (L.length !== 2) delete STATES.pass; const now = L.map(() => '');
const SAY = { stand: '둘러보는 중', look: '둘러보는 중', walk: '걸어가는 중', type: '컴퓨터로 일하는 중', think: '곰곰이 생각', scratch: '머리 긁적', stretch: '기지개', yawn: '하품', sip: '한 모금', hold: '코코아 들고 쉼', wave: '손 흔들기', nod: '끄덕', talk: '이야기하는 중', listen: '듣는 중', jump: '폴짝', proud: '뿌듯해하는 중', cheer: '힘내자', sigh: '한숨', sulk: '시무룩', startle: '깜짝', fume: '답답해하는 중', love: '고마워하는 중', relief: '한숨 돌리는 중', droop: '꾸벅꾸벅', sleep: '쿨쿨', dance: '춤', lie: '침대에서 쿨쿨', lift: '몸 숙여 상자 들기', put: '상자 내려놓기', specs: '안경 밀어 올리기', groom: '앞발로 세수', tailchase: '제 꼬리 쳐다보기', flap: '날개 퍼덕', shake: '온몸 부르르', boing: '머리 위 별 흔들기', tiptoe: '까치발', write: '적는 중', hopflap: '총총 뛰며 퍼덕', puffup: '배 내밀고 으쓱', stomp: '발 구르기', bow: '꾸벅 인사', waddle: '뒤뚱뒤뚱 춤', melt: '한숨 돌리는 중', lean: '고개를 갸우뚱해요', tremble: '부들부들', topple: '뒤로 휘청', turnaway: '돌아서서 시무룩', nodoff: '꾸벅 졸기', bigwave: '두 날개로 인사', read: '읽는 중' };
let who = L.length; const WHO = [...NAME, '모두'], both = f => [...L.keys()].forEach(i => { if (who === L.length || who === i) f(i); }), press = (b, on) => { if ((b.getAttribute('aria-pressed') === 'true') !== on) b.setAttribute('aria-pressed', on); };
const add = (box, text, f) => { const b = document.createElement('button'); b.textContent = text; b.onclick = f; $(box).append(b); return b; }, WB = WHO.map((n, i) => add('.who', n, () => { who = i; paint(); })), SB = Object.entries(STATES).map(([k, n]) => [k, add('.st', n, () => k === 'pass' ? [...L.keys()].forEach(i => set(i, k)) : both(i => set(i, k, who === L.length ? i * .6 : 0)))]), EB = Object.entries(EMO).map(([k, [n]]) => [k, add('.em', n, () => both(i => L[i].D.now(...feel(L[i].A.mind, k))))]);
function paint() { const on = i => who === L.length || who === i, any = f => [...L.keys()].some(i => on(i) && f(i)); WB.forEach((b, i) => press(b, who === i)); SB.forEach(([k, b]) => press(b, any(i => state[i] === k))); EB.forEach(([k, b]) => press(b, any(i => feel(L[i].A.mind, k).includes(L[i].D.cur)))); }
let last = 0, acc = 0, T = 0; const cost = window.COST = [];
function sim(dt) { const occ = {}, on = {}; for (const b of L) { const z = HE.zoneAt(b.x, b.y); occ[z] = (occ[z] || 0) + 1; for (const k of HE.DK) if (HE.inR(HE.m.doors[k].rect, b.x, b.y)) on[k] = 1; } HE.doorTick(dt, occ, on); for (const b of L) b.tick(dt, L); }
const VW = [{ box: '#all', V: null, S: stage }, { box: '#near', V: null, S: new Stage($('#near canvas'), HE, stage.P) }];
function view(o, near) {
  const r = o.box.getBoundingClientRect(), a = r.width / r.height; let t = { ...FULL };
  if (near) { const p = L.map(b => HE.proj(b.x, b.y, 0)), xs = p.map(q => q[0]), ys = p.map(q => q[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), cx = (x0 + x1) / 2, cy = (y0 + y1) / 2 - 16, w = Math.max(230, x1 - x0 + 150, (y1 - y0 + 110) * a); t = w < 420 ? { x: cx - w / 2, y: cy - w / a / 2, w, h: w / a } : (() => { const q = p[pickNear()], W = 270; return { x: q[0] - W / 2, y: q[1] - 16 - W / a / 2, w: W, h: W / a }; })(); }
  if (t.w / t.h < a) { const w = t.h * a; t.x -= (w - t.w) / 2; t.w = w; } else { const h = t.w / a; t.y -= (h - t.h) / 2; t.h = h; }
  t.x = Math.min(Math.max(t.x, 0), Math.max(0, 1152 - t.w)); t.y = Math.min(Math.max(t.y, 65), Math.max(65, 799 - t.h)); if (!o.V) o.V = { ...t }; const V = o.V; for (const k in V) V[k] += (t[k] - V[k]) * (still ? 1 : .05);
  const k = r.width / V.w; o.img.style.transform = `translate(${-V.x * k}px,${(64.8 - V.y) * k}px) scale(${k / 2})`; o.S.view = { x: V.x, y: V.y, k: k * o.cv.width / r.width };
}
let nearI = 0, nearT = 0; const pickNear = () => { if (T - nearT > 9) { nearT = T; nearI = (nearI + 1) % L.length; } return nearI; };   // 둘이 멀면 번갈아 따라감
for (const o of VW) { o.box = $(o.box); o.img = o.box.querySelector('img'); o.cv = o.box.querySelector('canvas'); o.img.src = $('#all img').src; }
function frame(t) {
  requestAnimationFrame(frame); if (document.hidden) { last = t; return; } if (t - last < 31) return; const dt = Math.min(.05, (t - last) / 1000); last = t; if (M.hold === 2) return; T += dt; if (!M.hold) sim(dt); show(dt);
}
M.step = d => { for (let i = 0; i < 2; i++) { T += d / 2; sim(d / 2); VW.forEach((o, j) => view(o, j)); } show(d); };   // 영상으로 찍을 때 한 장씩 앞으로
function show(dt) {
  const c0 = performance.now(); VW.forEach((o, i) => { if (!o.box.clientWidth) return; view(o, i); o.S.draw(L, T * 1000); }); CU.forEach((c, i) => c.draw(stage.P, L[i], dt)); cost.push(performance.now() - c0); if (cost.length > 600) cost.shift();
  paint(); L.forEach((b, i) => { const n = b.step?.box === true ? 'lift' : b.D.name, s = b.box && n === 'walk' ? '상자 들고 걷는 중' : SAY[n] || SAY.stand; if (now[i] !== s) { now[i] = s; document.querySelectorAll('.cu .now')[i].textContent = s; } });
}
document.querySelectorAll('.cu h2').forEach((h, i) => h.textContent = NAME[i]); document.querySelectorAll('.cu .habit').forEach((p, i) => p.textContent = "평소 버릇: " + MINDS[L[i].id].say);
fit(); addEventListener('resize', fit); if (!new URLSearchParams(location.search).has('hold')) { L.forEach((_, i) => set(i, 'work', i * .6)); } requestAnimationFrame(frame);
