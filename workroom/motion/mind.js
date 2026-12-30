/* 떠다니거나 흐르는 표시는 되풀이하지 않는다(석스님이 싫어하심, 12/30 디자인팀 전달). 땀, 느낌표, 하트는 감정 한 번에 한 번만 나오고, 최근에 한 버릇은 잇따라 하지 않는다. */
/* 마음과 몸짓. 행동(ACT)은 '목표 자세'만 적는다. 감정(EMO)은 얼굴 + 몸짓 + 작은 표시 한 벌, 버릇(MINDS)은 캐릭터마다 다른 걸음과 습관.
   상태(일하는 중, 막힘, 끝냄, 쉼, 자는 중, 회의, 남은 연산 적음)는 상황실의 실제 자료에서 온다. 여기서 없는 일을 지어내지 않는다. */
const { sin, cos, abs, min, max, exp, PI } = Math;
const sm = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); }, bump = (a, b, c, d, x) => sm(a, b, x) * (1 - sm(c, d, x));

/* 얼굴 */
export const FACE = {
  calm: { smile: .5 }, focus: { eye: .78, bang: .35, brow: -.3, smile: .15 }, happy: { kind: 'happy', smile: 1, blush: .7 }, joy: { kind: 'happy', mouth: 1, smile: 1, blush: .9 },
  proud: { kind: 'shut', smile: 1, brow: .5, blush: .6 }, think: { eye: .95, lx2: .8, ly2: .9, brow: .6, bang: -.2, smile: -.2 }, worry: { eye: 1.08, brow: .4, bang: -.9, smile: -.7 },
  stuck: { kind: 'squint', brow: -.5, bang: .8, smile: -1, mouth: 0 }, wow: { eye: 1.28, brow: 1, mouth: .75, round: 1, smile: 0 }, sleepy: { eye: .42, brow: .2, bang: -.4, smile: .1 }, asleep: { kind: 'shut', smile: .3 },
  yawn: { kind: 'shut', mouth: 1, round: 1, brow: .5, bang: -.3 }, sad: { eye: .82, ly2: -.8, brow: .2, bang: -1, smile: -1 }, relief: { kind: 'shut', smile: .8, mouth: .22, brow: .4, bang: -.4 }, hello: { eye: 1.1, mouth: .55, smile: 1, brow: .5, blush: .5 }, talk: { smile: .7 },
};
export function wear(A, T, name) { const f = FACE[name] || FACE.calm; A.expr = name; A.eyeKind = f.kind || 'open'; A.round = !!f.round; for (const k in f) if (k in T) T[k] = f[k]; }

const hands = (T, l, r) => { if (l) [T.lx, T.ly, T.lz] = l; if (r) [T.rx, T.ry, T.rz] = r; };
/* 행동: d 길이(초, 없으면 계속), f(몸, 지난 시간, 목표) */
export const ACT = {
  stand: { f(A, t, T) { const s = sin(t * .55 + A.t0); T.hx = s * .02; T.hrz = -s * .035; T.nrz = s * .05; T.nry = sin(t * .37 + 2 * A.t0) * .28; T.lx2 = sin(t * .9) * .5; } },
  look: { d: 2.6, f(A, t, T) { const s = t < 1.2 ? 1 : -1; T.nry = s * .5; T.cry = s * .16; T.lx2 = s; T.ear = -.3; T.nrx = -.06; } },
  type: { f(A, t, T) { const r = t * 8.5, a = sin(t * .7) > -.75, k = a ? 1 : 0; wear(A, T, 'focus'); hands(T, [-.11, .375 + k * .022 * max(0, sin(r)), .27], [.11, .375 + k * .022 * max(0, -sin(r)), .27]); T.hrx = .1; T.crx = .06; T.nrx = .04 + (a ? 0 : -.1); T.nry = sin(t * .8) * .12; T.lx2 = sin(t * 2.1) * .7; T.ear = -.12; } },
  read: { prop: ['book', 'C'], f(A, t, T) { const u = t % 5; wear(A, T, 'calm'); hands(T, [-.1, .4, .27], [.1 - bump(4.2, 4.5, 4.7, 5, u) * .14, .4 + bump(4.2, 4.5, 4.7, 5, u) * .07, .27]); T.nrx = .26; T.lx2 = -1 + 2 * ((t * .55) % 1); T.ly2 = -.9; T.smile = .3; T.eye = .8; } },
  write: { prop: ['note', 'L'], prop2: ['pencil', 'R'], f(A, t, T) { hands(T, [-.09, .38, .26], [.08 + sin(t * 9) * .014 + ((t * .7) % 1) * .04, .42 + sin(t * 13) * .008, .27]); wear(A, T, 'focus'); T.nrx = .25; T.ly2 = -1; } },
  think: { d: 3.6, f(A, t, T) { wear(A, T, 'think'); const n = sin(t * 5) * .012; hands(T, [-.06, .37, .2], [.075, .55 + n, .245]); T.nrz = .17; T.nrx = -.1; T.hx = .015; T.tside = .4; if (t > 2.7) { T.ly2 = .2; T.lx2 = 0; T.smile = .8; T.brow = .9; T.nrz = -.04; } } },
  scratch: { d: 2.2, f(A, t, T) { wear(A, T, 'worry'); hands(T, null, [.25, .8 + sin(t * 26) * .022, .06 + cos(t * 26) * .01]); T.nrz = -.2; T.nrx = .08; T.ear = .3; } },
  stretch: { d: 2.8, f(A, t, T) { const k = bump(.25, 1.1, 2, 2.5, t); if (t < .25) T.s = .93; wear(A, T, k > .4 ? 'yawn' : 'relief'); if (k > .4) T.mouth = .5; hands(T, [-.26 + .06 * k, .245 + .62 * k, .05], [.26 - .06 * k, .245 + .62 * k, .05]); T.crx = -.22 * k; T.nrx = -.2 * k; T.s = 1 + .075 * k; T.fl = T.fr = 0; T.ear = .7 * k; T.tail = .7 * k; } },
  yawn: { d: 2.4, f(A, t, T) { const k = bump(.2, .8, 1.5, 2.1, t); wear(A, T, k > .25 ? 'yawn' : 'sleepy'); if (k > .25) T.mouth = k; hands(T, null, [.26 - .12 * k, .245 + .24 * k, .05 + .18 * k]); T.nrx = -.24 * k; T.crx = -.1 * k; T.ear = .5 * k; } },
  sip: { d: 4.2, prop: ['mug', 'C'], f(A, t, T) { const k = bump(.7, 1.3, 2.3, 2.9, t); hands(T, [-.055, .4 + .14 * k, .25], [.055, .4 + .14 * k, .25]); wear(A, T, k > .5 ? 'relief' : t > 2.9 ? 'happy' : 'calm'); T.mouth = 0; T.nrx = k > .5 ? -.14 : .14; if (t > 3) T.nrz = .1; T.ly2 = -.4; } },
  hold: { prop: ['mug', 'C'], f(A, t, T) { hands(T, [-.055, .38, .24], [.055, .38, .24]); wear(A, T, 'happy'); T.nrz = sin(t * .8) * .07; T.nry = sin(t * .4) * .3; } },
  wave: { d: 1.7, f(A, t, T) { const k = bump(0, .25, 1.35, 1.7, t); wear(A, T, 'hello'); hands(T, null, [.262 + .13 * k + sin(t * 13) * .05 * k, .245 + .45 * k, .05 + .05 * k]); T.nrz = -.1; T.crz = .06; } },
  nod: { d: 1.1, f(A, t, T) { wear(A, T, 'happy'); T.nrx = .3 * max(0, sin(t * 11)) * (t < .9 ? 1 : 0); T.hrx = .06; } },
  talk: { f(A, t, T) { const w = sin(t * 1.7), v = sin(t * 9) * sin(t * 2.3) + .15; wear(A, T, 'talk'); T.mouth = max(0, v) * .75; hands(T, [-.2, .36 + .05 * sin(t * 3.1), .2], [.2 + .05 * w, .42 + .08 * sin(t * 2.7), .2]); T.nrx = sin(t * 3.4) * .06; T.nrz = w * .07; T.brow = max(0, w) * .5; } },
  listen: { f(A, t, T) { wear(A, T, 'calm'); hands(T, [-.07, .3, .2], [.07, .3, .2]); T.nrz = .09 * sin(t * .9); T.nrx = .1 + .14 * max(0, sin(t * 2.1) - .6) * 2; T.ear = -.3; } },
  jump: { d: 2.1, f(A, t, T) { wear(A, T, 'joy'); const u = t % .78; if (t < 1.56) { if (u < .2) { T.s = .8; hands(T, [-.24, .2, -.08], [.24, .2, -.08]); } else { hands(T, [-.45, .5, .1], [.45, .5, .1]); T.s = 1.03; } if (u >= .2 && A.jn !== (t / .78 | 0)) { A.jn = t / .78 | 0; if (A.air <= 0) { A.airV = A.mind.jump || 1.25; A.air = .001;  } } } else { hands(T, [-.4, .46, .1], [.4, .46, .1]); T.nrz = sin(t * 9) * .1; A.jn = -1; } T.tail = .6; } },
  proud: { d: 2.6, f(A, t, T) { wear(A, T, 'proud'); hands(T, [-.205, .27, .09], [.205, .27, .09]); T.crx = -.18; T.nrx = -.14; T.hz = .02; T.s = 1.03; T.nrz = sin(t * 3) * .05; T.tail = .7; } },
  cheer: { d: 1.8, f(A, t, T) { const k = t > .35 && t < 1.4; wear(A, T, k ? 'joy' : 'focus'); hands(T, [-.16, .36, .16], k ? [.21, .78 + .05 * sin(t * 15), .1] : [.2, .33, .14]); T.s = k ? 1.04 : .92; T.crz = k ? -.08 : 0; } },
  sigh: { d: 2.4, f(A, t, T) { const k = sm(.2, .9, t) * (1 - sm(1.1, 1.5, t)); wear(A, T, t < 1.05 ? 'stuck' : 'sad'); T.s = t < 1.05 ? 1 + .05 * k : .94; T.crx = t < 1.05 ? -.12 : .17; T.nrx = t < 1.05 ? -.05 : .24; if (t > 1.1 && A.sg !== A.actN) { A.sg = A.actN; A.puff('sigh', 2); } T.ear = t > 1.05 ? .9 : 0; T.tail = -.5; hands(T, [-.24, t < 1.05 ? .27 : .19, .06], [.24, t < 1.05 ? .27 : .19, .06]); } },
  sulk: { d: 3, f(A, t, T) { wear(A, T, 'sad'); T.crx = .2; T.nrx = .28; T.s = .93; T.ear = 1; T.tail = -.8; T.nry = sin(t * .9) * .14; hands(T, [-.09, .21, .16], [.09, .21, .16]); T.fr = 0; T.frz = .05 * max(0, sin(t * 4)); } },
  startle: { d: 1.6, f(A, t, T) { wear(A, T, 'wow'); if (t < .1 && A.air <= 0) { A.airV = .85; A.air = .001; A.puff('bang'); } T.s = t < .5 ? 1.12 : 1; hands(T, [-.3, .5, .1], [.3, .5, .1]); T.hz = -.04; T.crx = -.14; T.ear = -1; T.tail = 1.1; } },
  fume: { d: 2.4, f(A, t, T) { wear(A, T, 'stuck'); const j = sin(t * 24) * .012; hands(T, [-.2 + j, .78, .1], [.2 + j, .78, .1]); T.nrz = sin(t * 12) * .06; T.nrx = .16; T.crx = .1; T.ear = .9; T.s = .97; if (t > .5 && A.sw !== A.actN) { A.sw = A.actN; A.puff('sweat', 2); } } },
  love: { d: 2.2, f(A, t, T) { wear(A, T, 'happy'); hands(T, [-.09, .47, .23], [.09, .47, .23]); T.nrz = sin(t * 4) * .12; T.hrz = -sin(t * 4) * .07; if (t > .4 && A.hv !== A.actN) { A.hv = A.actN; A.puff('heart', 1); } T.tail = .5; } },
  relief: { d: 2.3, f(A, t, T) { const k = bump(.1, .5, 1.3, 1.9, t); wear(A, T, 'relief'); hands(T, null, [.26 - .1 * k, .245 + .55 * k, .05 + .17 * k]); T.rx += sin(t * 7) * .05 * k; T.nrx = -.05; T.s = t < .9 ? 1.03 : .97; } },
  droop: { f(A, t, T) { wear(A, T, 'sleepy'); T.crx = .13; T.nrx = .16 + .16 * max(0, sin(t * .9)) ** 6; T.s = .95; T.ear = .8; T.tail = -.6; hands(T, [-.235, .2, .08], [.235, .2, .08]); } },
  sleep: { f(A, t, T) { wear(A, T, 'asleep'); T.s = 1 + .018 * sin(t * 1.3); T.nrz = .16; T.ear = .5; if (t < .5) A.zz = 0; if (!A.zz && t > .8) { A.zz = 1; A.puff('z'); } } },
  dance: { d: 3.4, f(A, t, T) { const s = sin(t * 7.4), c = abs(cos(t * 7.4)); wear(A, T, 'joy'); T.mouth = .5; T.hx = s * .05; T.hrz = s * .16; T.crz = -s * .2; T.nrz = s * .14; T.hy = .02 * c; T.s = 1 - .05 * c; hands(T, [-.29, .45 + .17 * s, .12], [.29, .45 - .17 * s, .12]); T.fl = .04 * max(0, s); T.fr = .04 * max(0, -s); } },
  /* 물건: 다가가 몸을 낮추고, 두 손을 대고, 다리 힘으로 일어선다 */
  lift: { d: 1.7, box: 1, f(A, t, T) { const dn = bump(0, .45, .8, 1.35, t), g = t > .55; wear(A, T, t < .9 ? 'focus' : t < 1.3 ? 'stuck' : 'calm'); T.s = 1 - .14 * dn; T.hrx = .38 * dn - (t > .9 ? .1 : 0); T.nrx = .16 * dn; const y = g ? .16 + .22 * sm(.7, 1.45, t) : .245 - .08 * dn; hands(T, [-.185, y, .27], [.185, y, .27]); A.boxOn = g; } },
  put: { d: 1.4, box: 1, f(A, t, T) { const dn = bump(0, .5, .8, 1.3, t); wear(A, T, t > .9 ? 'happy' : 'focus'); T.s = 1 - .13 * dn; T.hrx = .4 * dn; const y = .38 - .2 * dn; if (t < .75) hands(T, [-.185, y, .27], [.185, y, .27]); A.boxOn = t < .72; } },
  carryIdle: { box: 1, f(A, t, T) { hold(A, t, T); } },
  /* 저마다의 버릇 */
  specs: { d: 1.5, f(A, t, T) { const k = bump(.05, .35, .95, 1.4, t); hands(T, null, [.262 - .2 * k, .245 + .47 * k, .05 + .25 * k]); wear(A, T, t > .7 ? 'proud' : 'calm'); T.blush = .22; T.nrx = t > .35 && t < .8 ? -.1 : .05; A.specY = t > .4 && t < .9 ? .012 : 0; } },
  groom: { d: 3.4, f(A, t, T) { const k = bump(0, .4, 3, 3.4, t), u = t * 5.2, up = t > 1.2 ? 1 : 0; wear(A, T, 'happy'); hands(T, null, [.262 - .1 * k + up * .05, .245 + (.33 + up * (.16 + .1 * sin(u))) * k, .05 + (.2 - up * .05) * k]); T.nrz = k * (up ? .22 + .08 * sin(u) : .06); T.nrx = k * .12; if (!up) T.mouth = .3 * max(0, sin(u)); T.ear = up * max(0, sin(u)) * .7; } },
  tailchase: { d: 2.4, f(A, t, T) { wear(A, T, 'wow'); T.mouth = 0; T.cry = .5; T.nry = .8; T.lx2 = 1; T.tside = sin(t * 6) * 1.2; T.hrz = .08; T.ear = -.6; } },
  flap: { d: 2, f(A, t, T) { const s = sin(t * 22), k = bump(0, .2, 1.6, 2, t); wear(A, T, 'joy'); T.mouth = .4; hands(T, [-.27 - .06 * k, .245 + (.15 + .13 * s) * k, .02], [.27 + .06 * k, .245 + (.15 + .13 * s) * k, .02]); T.hy = .012 * abs(s) * k; T.s = 1 + .03 * k; T.nrx = -.1 * k; } },
  shake: { d: 1.8, f(A, t, T) { const k = bump(.1, .3, 1.2, 1.7, t); wear(A, T, 'stuck'); T.smile = .2; T.bang = 0; T.brow = 0; T.nry = sin(t * 26) * .34 * k; T.cry = sin(t * 26 - 1) * .24 * k; T.hry = sin(t * 26 - 2) * .2 * k; T.s = t < .15 ? .92 : 1; hands(T, [-.29, .25, .02], [.29, .25, .02]); if (t > 1.45) wear(A, T, 'happy'); } },
  boing: { d: 2.4, f(A, t, T) { wear(A, T, t < 1.6 ? 'think' : 'happy'); T.lx2 = 0; T.ly2 = 1; T.nrx = -.16; T.nrz = t < 1.5 ? sin(t * 8) * .16 : 0; } },
  tiptoe: { d: 2, f(A, t, T) { const k = bump(.1, .5, 1.4, 1.9, t); T.hy = .035 * k; T.ftl = T.ftr = -.35 * k; T.nrx = -.12 * k; T.eye = 1.15; T.nry = sin(t * 3) * .3; T.s = 1 + .03 * k; } },
  /* 같은 감정을 온몸으로 하는 판(b). 위의 것(a)은 손끝, 귀, 꼬리로 한다 */
  hopflap: { d: 2.4, f(A, t, T) { const s = sin(t * 20), u = t % .42, i = t / .42 | 0, r = i % 2 ? 1 : -1; wear(A, T, 'joy'); if (t < 2.1) { if (u > .1 && A.jn !== i) { A.jn = i; if (A.air <= 0) { A.airV = .62; A.air = .001; } } T.hrz = r * .24; T.nrz = -r * .16; T.hx = -r * .03; hands(T, [-.36, .36 + .12 * s, .02], [.36, .36 + .12 * s, .02]); } else A.jn = -1; } },
  puffup: { d: 2.8, f(A, t, T) { const k = bump(.1, .6, 2.2, 2.7, t); wear(A, T, 'proud'); T.crx = -.3 * k; T.hrx = -.1 * k; T.nrx = -.2 * k; T.hz = .05 * k; T.s = 1 + .07 * k; T.hrz = sin(t * 3.2) * .09 * k; hands(T, [-.27, .3, -.17 * k], [.27, .3, -.17 * k]); } },
  stomp: { d: 2, f(A, t, T) { const s = sin(t * 13), g = t < 1.2; wear(A, T, g ? 'focus' : 'joy'); T.s = g ? .9 : 1.07; T.hrz = g ? s * .13 : 0; T.fl = g ? .075 * max(0, s) : 0; T.fr = g ? .075 * max(0, -s) : 0; hands(T, g ? [-.22, .28, .16] : [-.34, .66, .04], g ? [.22, .28, .16] : [.34, .66, .04]); T.nrx = g ? .1 : -.16; } },
  bow: { d: 2.4, f(A, t, T) { const k = bump(.1, .55, 1.1, 1.6, t); wear(A, T, 'happy'); T.hrx = .55 * k; T.nrx = .25 * k; T.hz = -.05 * k; hands(T, [-.3, .3 + .06 * k, -.15 * k], [.3, .3 + .06 * k, -.15 * k]); if (t > 1.6) { T.nrz = sin(t * 7) * .13; T.s = 1.03; } if (t > 1.6 && A.hv !== A.actN) { A.hv = A.actN; A.puff('heart', 1); } } },
  waddle: { d: 3.6, f(A, t, T) { const s = sin(t * 6.4), q = sin(t * 1.75); wear(A, T, 'joy'); T.hry = q * .85; T.hrz = s * .3; T.hx = s * .05; T.crz = -s * .16; T.nrz = -s * .16; T.fl = .06 * max(0, s); T.fr = .06 * max(0, -s); hands(T, [-.34, .33 - .08 * s, 0], [.34, .33 + .08 * s, 0]); } },
  lie: { f(A, t, T) { wear(A, T, 'asleep'); T.lie = 1; T.s = 1 + .012 * sin(t * 1.3); T.nrz = .1; T.nrx = .05; T.tail = .1; T.tside = 1.5; hands(T, [-.24, .27, .1], [.24, .27, .1]); if (t < .5) A.zz = 0; if (!A.zz && t > 1.6) { A.zz = 1; A.puff('z'); } } },   // 대기실 침대: 연산 제한에 걸렸을 때
  melt: { d: 2.6, f(A, t, T) { const k = sm(.3, 1.1, t) * (1 - sm(2.1, 2.5, t)); wear(A, T, 'relief'); T.s = 1.05 - .2 * k; T.crx = .1 * k; T.nrz = .24 * k; T.hrz = -.07 * k; hands(T, [-.3, .24 - .06 * k, .06], [.3, .24 - .06 * k, .06]); if (t > .45 && A.sg !== A.actN) { A.sg = A.actN; A.puff('sigh', 1); } } },
  lean: { d: 3.4, f(A, t, T) { const s = t < 1.5 ? 1 : -1; wear(A, T, 'think'); T.lx2 = s * .7; T.hrz = -s * .2; T.nrz = -s * .22; T.nrx = -.14; T.hx = s * .03; T[s > 0 ? 'fl' : 'fr'] = .03; hands(T, [-.22, .27, -.13], [.22, .27, -.13]); if (t > 2.8) { wear(A, T, 'wow'); T.hrz = T.nrz = 0; T.s = 1.07; } } },
  tremble: { d: 2.4, f(A, t, T) { const j = sin(t * 34), s = sin(t * 15); wear(A, T, 'stuck'); T.hx = j * .012; T.s = .9; T.hrz = s * .1; T.nry = sin(t * 9) * .45; T.fl = .06 * max(0, s); T.fr = .06 * max(0, -s); hands(T, [-.33, .2, .02], [.33, .2, .02]); if (t > .6 && A.sw !== A.actN) { A.sw = A.actN; A.puff('sweat', 1); } } },
  topple: { d: 2, f(A, t, T) { wear(A, T, t < 1.5 ? 'wow' : 'relief'); const k = exp(-t * 1.9), w = sin(t * 13) * k; if (t < .1 && A.pf !== A.actN) { A.pf = A.actN; A.puff('bang'); } T.hrx = t < 1.5 ? -.26 - w * .12 : 0; T.ftl = T.ftr = t < 1.5 ? .4 : 0; T.hrz = w * .22; hands(T, [-.38, .44 - w * .16, .05], [.38, .44 + w * .16, .05]); T.nrx = .14; } },
  turnaway: { d: 3.4, f(A, t, T) { const k = bump(.1, .7, 2.6, 3.2, t); wear(A, T, 'sad'); T.hry = 1.25 * k; T.nrx = .3 * k; T.crx = .14 * k; T.s = 1 - .06 * k; T.fr = .035 * max(0, sin(t * 5)) * k; hands(T, [-.24, .2, -.05], [.24, .2, -.05]); if (t > 1.6 && t < 2.3) T.nry = -.55; } },
  nodoff: { d: 3.6, f(A, t, T) { const u = t % 1.8, k = sm(.1, 1.25, u) * (1 - sm(1.3, 1.42, u)); wear(A, T, u > 1.35 ? 'wow' : u > .35 ? 'asleep' : 'sleepy'); if (u > 1.35) { T.mouth = 0; T.eye = 1; } T.nrx = .5 * k; T.crx = .18 * k; T.hrz = .13 * k * (t < 1.8 ? 1 : -1); hands(T, [-.26, .2, .03], [.26, .2, .03]); } },
  bigwave: { d: 2, f(A, t, T) { const k = bump(0, .3, 1.6, 2, t), s = sin(t * 9); wear(A, T, 'hello'); hands(T, [-.262 - .1 * k - s * .05 * k, .245 + .36 * k, .02], [.262 + .1 * k - s * .05 * k, .245 + .36 * k, .02]); T.hrz = s * .15 * k; T.hx = s * .03 * k; T.fl = .04 * max(0, s) * k; T.fr = .04 * max(0, -s) * k; } },
};
const hold = (A, t, T) => { T.lx = -.185; T.rx = .185; T.ly = T.ry = .375 + .008 * sin(t * 3); T.lz = T.rz = .25; T.crx = -.1; T.hrx = -.07; T.nrx = .05; A.boxOn = true; };   // 무거우면 몸을 뒤로 젖혀 균형

/* 감정 열두 가지(보기 단추와 실제 상태가 같은 것을 쓴다) */
export const EMO = {
  joy: ['기쁨', { a: ['jump'], b: ['hopflap'] }], proud: ['뿌듯', { a: ['proud'], b: ['puffup'] }], cheer: ['의욕', { a: ['cheer'], b: ['stomp'] }], love: ['고마움', { a: ['love'], b: ['bow'] }],
  dance: ['신남', { a: ['dance'], b: ['waddle'] }], relief: ['안도', { a: ['relief'], b: ['melt'] }], think: ['고민', { a: ['think'], b: ['lean'] }], stuck: ['답답', { a: ['fume', 'sigh'], b: ['tremble'] }],
  wow: ['놀람', { a: ['startle'], b: ['topple'] }], sulk: ['시무룩', { a: ['sulk'], b: ['turnaway'] }], sleepy: ['졸림', { a: ['yawn'], b: ['nodoff'] }], hello: ['반가움', { a: ['wave'], b: ['bigwave'] }] };

/* 버릇: 걸음(보폭, 흔들림, 빠르기)과 혼자 있을 때 하는 짓의 비율. w 일할 때, i 쉴 때, s 막혔을 때 */
export const MINDS = {
  claude_a: { say: '안경을 밀어 올리고 앞발로 세수해요', emo: 'a', stride: .32, bob: .012, sway: .014, roll: .05, arm: .075, walk: 47, snap: 1.12, jump: 1.22, joy: 'jump', greet: 'nod', w: { specs: 3, think: 2, stretch: 2, sip: 2, write: 2 }, i: { groom: 4, stretch: 2, look: 2, tailchase: 1, sip: 3, yawn: 1 }, s: { think: 3, scratch: 2, sigh: 2, fume: 1 } },
  astra: { say: '뒤뚱뒤뚱 걷고 신나면 날개를 퍼덕여요', emo: 'b', stride: .25, bob: .012, sway: .034, roll: .17, arm: .03, walk: 39, snap: .92, jump: 1.05, wag: .1, joy: 'flap', greet: 'bigwave', w: { boing: 3, lean: 3, look: 1, stretch: 1, sip: 1 }, i: { flap: 2, shake: 3, boing: 2, tiptoe: 2, look: 1, sip: 2 }, s: { lean: 3, tremble: 2, melt: 1, boing: 1 } },
  pickle: { say: '모자를 까딱이고 둘레를 살피며 수첩에 적어요', perch: .08, emo: 'b', stride: .22, bob: .016, sway: .024, roll: .11, arm: .05, walk: 43, snap: 1.05, jump: 1.15, joy: 'dance', greet: 'bow', w: { write: 4, look: 3, lean: 1, stretch: 1 }, i: { tiptoe: 3, look: 3, write: 2, dance: 1, stretch: 1 }, s: { lean: 3, tremble: 1, sigh: 2 } },
  claude_b: { say: '안전모를 고쳐 쓰고 발을 구르며 힘을 내요', emo: 'b', stride: .3, bob: .02, sway: .016, roll: .07, arm: .085, walk: 49, snap: 1.15, jump: 1.3, joy: 'stomp', greet: 'wave', w: { stomp: 2, write: 3, think: 2, stretch: 2, sip: 1 }, i: { stretch: 3, scratch: 2, stomp: 1, look: 2, sip: 2 }, s: { scratch: 3, sigh: 2, fume: 2 } },
  gemini: { say: '고개를 갸웃하고 신나면 춤을 춰요', emo: 'a', stride: .29, bob: .024, sway: .02, roll: .09, arm: .06, walk: 45, snap: .98, jump: 1.38, joy: 'dance', greet: 'bigwave', w: { lean: 3, think: 2, look: 2, stretch: 1, sip: 1 }, i: { dance: 2, tiptoe: 3, lean: 2, look: 2, yawn: 1 }, s: { lean: 3, sigh: 2, tremble: 1 } },
  muse: { say: '스케치를 끄적이다 고개를 갸웃하고 멀리서 바라봐요', emo: 'b', stride: .27, bob: .018, sway: .026, roll: .08, arm: .07, walk: 41, snap: .95, jump: 1.1, joy: 'dance', greet: 'bow', w: { write: 5, lean: 3, think: 1, look: 1 }, i: { lean: 3, look: 3, dance: 2, sip: 2, yawn: 1 }, s: { lean: 2, sigh: 3, think: 2 } },
  grok: { say: '후드를 여미고 툭툭 어깨를 풀어요', emo: 'a', stride: .3, bob: .012, sway: .022, roll: .09, arm: .05, walk: 44, snap: 1.1, jump: 1, joy: 'proud', greet: 'nod', w: { think: 3, look: 2, stretch: 2, sip: 1 }, i: { shake: 2, look: 3, stretch: 2, yawn: 2 }, s: { fume: 3, scratch: 2, think: 2 } },
  vooy: { say: '경찰모를 바로 하고 둘레를 살펴요', emo: 'b', stride: .3, bob: .015, sway: .014, roll: .06, arm: .08, walk: 48, snap: 1.18, jump: 1.15, joy: 'stomp', greet: 'wave', w: { look: 3, write: 3, stretch: 1, think: 1 }, i: { look: 4, stretch: 2, tiptoe: 2, sip: 1 }, s: { scratch: 2, think: 3, sigh: 1 } },
  duet_b: { say: '늘 책을 들고 다니며 틈나면 읽어요', emo: 'a', stride: .27, bob: .02, sway: .016, roll: .06, arm: .05, walk: 43, snap: 1, jump: 1.25, joy: 'jump', greet: 'nod', swap: { stand: 'read', listen: 'read' }, w: { think: 3, write: 3, lean: 1, sip: 1 }, i: { think: 1, stretch: 2, look: 2, sip: 2 }, s: { lean: 3, sigh: 1, think: 3 } },
  lead: { say: '제모를 바로 하고 모두를 한 번씩 둘러봐요', emo: 'a', stride: .33, bob: .01, sway: .012, roll: .05, arm: .06, walk: 45, snap: 1.05, jump: 1.05, joy: 'proud', greet: 'nod', w: { look: 4, think: 3, write: 2, sip: 1 }, i: { look: 3, stretch: 2, sip: 3, yawn: 1 }, s: { think: 4, sigh: 2, lean: 1 } },
  new_lemon: { say: '배낭을 메고 종종걸음으로 여기저기 살펴요', emo: 'b', stride: .19, bob: .02, sway: .022, roll: .13, arm: .04, walk: 45, snap: 1.2, jump: 1.3, joy: 'flap', greet: 'bigwave', w: { look: 3, write: 3, stretch: 1 }, i: { tiptoe: 4, flap: 2, look: 3 }, s: { tremble: 3, lean: 2, sigh: 1 } },
  new_mint: { say: '헤드셋 소리에 맞춰 몸을 흔들어요', emo: 'b', stride: .21, bob: .024, sway: .024, roll: .1, arm: .05, walk: 44, snap: 1.12, jump: 1.15, joy: 'dance', greet: 'wave', w: { think: 2, write: 3, lean: 2 }, i: { dance: 4, shake: 1, look: 2, sip: 2 }, s: { scratch: 3, tremble: 2, think: 1 } },
  new_peach: { say: '느긋하게 뒤뚱거리다 자꾸 하품을 해요', emo: 'a', stride: .22, bob: .012, sway: .032, roll: .15, arm: .03, walk: 36, snap: .85, jump: .95, joy: 'flap', greet: 'bow', w: { lean: 3, sip: 2, look: 1 }, i: { yawn: 4, stretch: 2, lean: 2, sip: 2 }, s: { sigh: 3, lean: 3 } },
  /* 닷과 버드는 날지 않는다. 걸음 모양은 gait가 정한다: roll은 굴러가기(팔다리 없음), hop은 두 발로 콩콩 */
  dot: { say: '바닥을 데굴데굴 굴러다니며 눈으로 말해요', gait: 'roll', size: .8, perch: .26, bed: .19, nohand: 1, emo: 'a', stride: .3, walk: 46, snap: 1.1, jump: 1.1, joy: 'jump', greet: 'nod', w: { nod: 2, lean: 3 }, i: { look: 3, lean: 2, boing: 1 }, s: { lean: 3, tremble: 2 } },
  bird: { say: '두 발로 콩콩 뛰고 고개를 갸웃해요', gait: 'hop', perch: .17, bed: .12, nohand: 1, emo: 'b', stride: .22, lift: .075, walk: 40, snap: 1.2, jump: 1.25, joy: 'flap', greet: 'nod', w: { lean: 3, look: 3 }, i: { flap: 2, look: 3, shake: 2 }, s: { lean: 3, tremble: 2 } },
  courier: { say: '총총 걷고 몸을 흔들어 가시를 털어요', emo: 'b', stride: .24, bob: .022, sway: .02, roll: .1, arm: .07, walk: 52, snap: 1.2, jump: 1.2, joy: 'hopflap', greet: 'bow', w: { look: 2, write: 2, stretch: 2 }, i: { shake: 4, tiptoe: 2, look: 2, sip: 1 }, s: { scratch: 2, tremble: 2, sigh: 1 } },
};
const POOLI = ['look', 'stretch', 'yawn', 'tiptoe', 'dance', 'flap', 'shake', 'sip', 'tailchase'], POOLW = ['think', 'stretch', 'sip', 'write', 'look'], POOLS = ['scratch', 'sigh', 'fume', 'think', 'lean', 'tremble'];
/* 처음 보는 캐릭터도 이름에서 정해지는 자기 걸음과 버릇을 갖는다(늘 같은 값) */
export function mindOf(id) {
  if (MINDS[id]) return MINDS[id]; let h = 2166136261; for (const c of id) h = Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0; const r = () => (h = Math.imul(h ^ h >>> 13, 1597334677) >>> 0) / 4294967296, bag = L => Object.fromEntries(L.slice().sort(() => r() - .5).slice(0, 4).map((k, i) => [k, 4 - i]));
  const emo = Object.fromEntries(Object.keys(EMO).map(k => [k, r() < .5 ? 'a' : 'b']));
  return { emo, stride: .24 + r() * .1, bob: .01 + r() * .008, sway: .012 + r() * .02, roll: .04 + r() * .11, arm: .04 + r() * .06, walk: 38 + r() * 12, snap: .9 + r() * .3, jump: 1 + r() * .35, joy: ['jump', 'flap', 'dance'][r() * 3 | 0], greet: r() < .5 ? 'nod' : 'wave', w: bag(POOLW), i: bag(POOLI), s: bag(POOLS) };
}
const NOHAND = { sip: 'look', write: 'lean', read: 'look', hold: 'stand', specs: 'look', scratch: 'lean' };   // 손이 없는 몸(닷, 버드)은 물건 드는 짓을 하지 않는다
const draw = (bag, last) => { let L = Object.entries(bag).filter(([k]) => !last.includes(k)); if (!L.length) L = Object.entries(bag).filter(([k]) => k !== last[0]); const S = L.reduce((a, x) => a + x[1], 0); let r = Math.random() * S; for (const [k, w] of L) if ((r -= w) <= 0) return k; return L[0][0]; };

/* 이 캐릭터가 이 감정을 드러내는 법 */
export const feel = (M, k) => EMO[k][1][typeof M.emo === 'object' ? M.emo[k] : M.emo || 'a'];
/* 한 몸의 행동 차례표: play(이름) 한 번, base(이름) 바탕으로 계속. 사이사이에 버릇을 끼운다 */
export class Doer {
  constructor(A) { this.A = A; A.t0 = Math.random() * 9; this.base = 'stand'; this.q = []; this.past = []; this.cur = null; this.t = 0; this.bt = 0; this.gap = 3 + Math.random() * 3; this.mode = 'i'; A.actN = 0; }
  play(...L) { this.q.push(...L); return this; }
  now(...L) { this.cur = null; this.q = L; return this; }
  set(base, mode) { if (this.base !== base) { this.base = base; this.bt = 0; } this.mode = mode; }
  busy() { return !!this.cur || this.q.length > 0; }
  tick(dt, o = {}) {
    const A = this.A, T = Object.assign(A.T, A.rest); A.eyeKind = 'open'; A.round = false; A.expr = 'calm'; A.boxOn = false; A.specY = 0;
    if (!this.cur && this.q.length) { this.cur = this.q.shift(); this.t = 0; this.past = [this.cur, ...this.past].slice(0, 2); A.actN++; }
    if (!this.cur && !o.walk && !o.box && this.mode && (this.gap -= dt) < 0) { this.gap = (o.low ? 10 : 6) + Math.random() * 9; this.q.push(o.low && Math.random() < .5 ? 'yawn' : draw(A.mind[this.mode], this.past)); }
    let name = this.cur || (o.walk ? null : A.mind.swap?.[this.base] || this.base); if (A.mind.nohand) name = NOHAND[name] || name; let X = ACT[name], done = false;
    if (X) { X.f(A, this.cur ? this.t : this.bt, T); } if (this.cur) { this.t += dt; if (this.t >= (X.d || 3)) { done = true; this.cur = null; this.bt = 0; } } else this.bt += dt;
    if (o.walk && !this.cur) { if (o.low) { ACT.droop.f(A, A.t, T); } else if (o.mood === 's') { wear(A, T, 'worry'); T.nrx = .12; T.ear = .6; } else if (o.mood === 'j') wear(A, T, 'happy'); if (o.look) T.nry = o.look; }
    if (o.box && !X?.box && !A.mind.nohand) hold(A, A.t, T);
    if (o.low && !o.walk && !this.cur) { T.crx += .08; T.nrx += .08; T.eye = min(T.eye, .5); T.s -= .03; T.ear = .6; T.tail = -.5; }
    if (o.sit) { T.hy -= .085; T.flz = T.frz = .17; T.fl = .035 + .02 * sin(A.t * 2.6 + 1); T.fr = .035 + .02 * sin(A.t * 2.6 + 4); T.ftl = T.ftr = .6; if (A.B.model) { T.fl -= .04; T.fr -= .04; T.flz = T.frz = .15; T.hy -= .015; T.ftl = T.ftr = .8; A.air = A.airV = 0; } T.hrz *= .4; T.hx *= .3; }
    A.wagF = A.expr === 'happy' || A.expr === 'joy' ? 5 : A.expr === 'stuck' || A.expr === 'focus' ? 2.6 : 1.4; A.wag = (A.expr === 'joy' ? .5 : A.mind.wag ?? .24) * (o.low ? .3 : 1); A.antDroop = o.low || A.expr === 'sad' ? .5 : 0;
    if (Math.random() < dt * .12) A.earTw = .28; A.hold = !!(X?.prop || A.boxOn);
    this.props(dt, X); this.name = name || (o.walk ? 'walk' : this.base); return done;
  }
  props(dt, X) { const A = this.A, on = {}; for (const p of [X?.prop, X?.prop2]) if (p) on[p[0]] = p[1]; if (A.boxOn) on.box = 'C'; for (const k of new Set([...Object.keys(A.props), ...Object.keys(on)])) { A.offs = k === 'box' ? [0, .02, .13] : k === 'mug' ? [0, .01, .03] : k === 'book' ? [0, .01, .02] : k === 'note' ? [.03, .02, .04] : [.02, .02, .05]; if (on[k]) A.props[k] && (A.props[k].at = on[k]); A.carry(k, !!on[k], on[k] || A.props[k]?.at || 'C', dt, k === 'box'); } if (A.specs) A.specs.position.y += ((A.specY || 0) - A.specs.position.y) * min(1, dt * 14); }
}
