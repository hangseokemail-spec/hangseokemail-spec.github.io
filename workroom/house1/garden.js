/* 작업실 마당 — 날짜(KST)로 바뀌는 계절 정원 (12/20 석스님 "마당에도 그 계절에 피는 꽃들이 정원으로 … 계절의 변화도 이걸로 알 수 있게 … 코드화").
   정본 = garden-table.md(원주 평년 날짜표, 출처). 식물마다 잎·꽃·열매·땅(떨어진 꽃잎·낙엽) 네 줄을 '월-일' 마디로 적고, 그 사이는 하루 단위로 부드럽게 잇는다.
   해마다 같은 날 같은 모습(모델 호출 0, 무작위는 식물마다 고정 씨앗). 좌표는 house.json 바닥 좌표, 화면 위 = 남(그림 위쪽 띠가 볕이 가장 오래 드는 남향 화단).
   정원 칸은 걷기 도면에서 막힘(house.js opt.garden) — 배달원 북쪽 길(x 588~632)·현관 동쪽 길(y 336~384)·발코니와 떨어뜨려 둠. */
(function (root) {
'use strict';
const DAYS = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
const doyOf = md => { const [m, d] = md.split('-').map(Number); return DAYS[m - 1] + d - 1; };   // 윤년 무시(2/29는 2/28과 같은 모습)
function kstDoy(v) {   // 'YYYY-MM-DD' 또는 ms → 0~364
  const s = typeof v === 'string' ? v : new Date(v + 9 * 3600e3).toISOString().slice(0, 10);
  return Math.min(364, doyOf(s.slice(5, 10)));
}
const HX = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mixc = (a, b, t) => { const A = HX(a), B = HX(b); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, '0')).join(''); };
/* 마디 [['월-일', 값], …] → 그날 값(해를 넘어 이어짐). 값이 색(#)이면 색을 섞음 */
function curve(K, d) {
  if (!K || !K.length) return null;
  const P = K.map(([md, v]) => [doyOf(md), v]).sort((x, y) => x[0] - y[0]);   // 해를 넘는 마디(겨울 열매 등)도 날짜순으로
  const i = P.findIndex(p => p[0] > d);
  let a, b, ad, bd;
  if (i < 0) { a = P[P.length - 1]; b = P[0]; ad = a[0]; bd = b[0] + 365; }
  else if (i === 0) { a = P[P.length - 1]; b = P[0]; ad = a[0] - 365; bd = b[0]; }
  else { a = P[i - 1]; b = P[i]; ad = a[0]; bd = b[0]; }
  const t = bd === ad ? 0 : (d - ad) / (bd - ad), e = t * t * (3 - 2 * t);
  return typeof a[1] === 'string' ? mixc(a[1], b[1], e) : a[1] + (b[1] - a[1]) * e;
}
const G = '#5f8a3e', GL = '#8fb257';   // 한여름 잎 · 새잎 연두 · 늦여름

/* 12/20 아스트라 점검 ② 받음: 키 큰 나무(소나무·왕벚·백목련·감)를 담장 쪽(남, y≈40)으로 물리고 화단과 x를 엇갈려 둠 — 남향 화단(작약·감국·장미)에 나무 그림자가 안 드리우게. 그늘에 강한 진달래만 왕벚 아래 */
/* 식물(원주에서 마당에 실제로 키우는 것만 — 배롱나무·남천은 원주 겨울(평년 최저 −20℃ 안팎)에 얼어 죽기 쉬워 무궁화·낙상홍으로 바꿈, garden-table.md 1절)
   kind: tree 낙엽 큰키나무 · pine 늘푸른 바늘잎 · shrub 떨기나무 · bed 화단(사각) — h 높이, r 수관 반지름(바닥 단위 32 = 1m) */
/* 12/20 11:00 석스님 "정원에 나무는 없애자.. 나무 좀 이상하다.. 그냥 꽃으로 … 계절에 맞는 꽃으로.. 다양한 색의 꽃으로" — 나무·떨기나무를 모두 빼고 꽃 화단만.
   공원 계절 화단처럼 화단마다 철 따라 갈아 심음(rot): 겨울 꽃양배추 → 봄 팬지·튤립·수선화 → 여름 페튜니아·백일홍·메리골드 → 가을 국화·코스모스·감국. 그날 가장 한창인 것 하나가 그 화단을 채움. 한 화단에 여러 색(fcs) */
const CROPS = {
  kale: { id: 'kale', ko: '꽃양배추', sci: 'Brassica oleracea var. acephala', kind: 'bed', shape: 'kale',
    leaf: [['9-25', 0], ['10-10', .8], ['3-20', .8], ['4-10', 0]], lc: '#5f8078', fl: [['10-25', 0], ['11-15', 1], ['3-5', 1], ['3-30', 0]], fcs: ['#a8387e', '#e88ab8', '#f4efe2', '#7a3a9a'] },
  cosmos: { id: 'cosmos', ko: '코스모스', sci: 'Cosmos bipinnatus', kind: 'bed', tall: 1,
    leaf: [['5-5', 0], ['6-1', .4], ['7-15', 1], ['10-12', .9], ['10-20', .3], ['10-30', 0]], lc: [['5-10', '#9ab85a'], ['7-1', '#6a9a3e'], ['10-8', '#6a9a3e'], ['10-18', '#7a6a3a'], ['10-28', '#8a6a4a']],
    fl: [['8-22', 0], ['9-5', .6], ['9-25', 1], ['10-10', .7], ['10-18', 0]], fcs: ['#f0a0c8', '#e0609a', '#faf4f6', '#b8306a'] },   // 첫서리(평년 10/13 무렵) 뒤 시듦,
  tulip: { id: 'tulip', ko: '튤립', sci: 'Tulipa gesneriana', kind: 'bed', shape: 'tulip',
    leaf: [['3-25', 0], ['4-10', .7], ['5-10', .8], ['5-30', 0]], lc: '#6a9a5a', fl: [['4-8', 0], ['4-18', 1], ['4-30', .8], ['5-8', 0]], fcs: ['#d8283a', '#f2c62a', '#f07aa0', '#f8f4ec', '#e8702a'] },
  chrys: { id: 'chrys', ko: '감국·구절초', sci: 'Chrysanthemum indicum · C. zawadskii', kind: 'bed', rect: [384, 84, 484, 106],
    leaf: [['8-20', 0], ['9-5', .7], ['9-20', 1], ['11-5', .8], ['11-20', .2], ['11-30', 0]], lc: [['8-25', GL], ['6-10', '#5a7a3a'], ['10-25', '#5a7a3a'], ['11-10', '#6a5a3a']],
    fl: [['9-20', 0], ['10-1', .5], ['10-15', 1], ['10-30', .9], ['11-12', .3], ['11-20', 0]], fcs: ['#fbf6ee', '#f2c62a', '#f8f0dc'] },   // 구절초 흰 꽃 · 감국 노란 꽃,
  daffodil: { id: 'daffodil', ko: '수선화', sci: 'Narcissus', kind: 'bed', rect: [394, 46, 484, 72],
    leaf: [['3-10', 0], ['3-25', .7], ['5-10', .6], ['5-30', 0]], lc: '#6a9a5a', fl: [['3-28', 0], ['4-5', 1], ['4-20', .6], ['4-28', 0]], fcs: ['#f6d21e', '#fbf1c8', '#f2e08a'] },
  pansy: { id: 'pansy', ko: '팬지', sci: 'Viola × wittrockiana', kind: 'bed', rect: [496, 50, 578, 104],
    leaf: [['3-15', 0], ['3-25', .8], ['6-10', .7], ['6-25', 0]], lc: '#4f7a3a', fl: [['3-20', 0], ['4-5', 1], ['5-30', .8], ['6-15', 0]], fcs: ['#5a3a9a', '#f2c62a', '#f4f0e6', '#e8803a', '#9a4aa8'] },
  zinnia: { id: 'zinnia', ko: '백일홍', sci: 'Zinnia elegans', kind: 'bed', rect: [750, 46, 836, 72],
    leaf: [['5-20', 0], ['6-10', .7], ['10-5', .8], ['10-25', 0]], lc: '#5a8a3a', fl: [['6-10', 0], ['6-30', 1], ['9-30', .8], ['10-15', 0]], fcs: ['#e8502a', '#d8283a', '#f07aa0', '#f2b81a', '#f4f0e6'] },
  petunia: { id: 'petunia', ko: '페튜니아', sci: 'Petunia × atkinsiana', kind: 'bed', rect: [848, 50, 950, 104],
    leaf: [['5-5', 0], ['5-20', .8], ['10-10', .8], ['10-25', 0]], lc: '#5a8a3a', fl: [['5-8', 0], ['5-22', 1], ['9-25', .8], ['10-15', 0]], fcs: ['#c8287a', '#7a3aa8', '#f4f0f4', '#e86aa8'] },
  marigold: { id: 'marigold', ko: '메리골드', sci: 'Tagetes erecta', kind: 'bed', shape: 'ball',
    leaf: [['5-15', 0], ['6-1', .7], ['10-15', .8], ['10-30', 0]], lc: '#4f7a3a', fl: [['6-1', 0], ['6-20', 1], ['10-10', .9], ['10-25', 0]], fcs: ['#f29a1a', '#f2c62a', '#c8581a'] },
  mum: { id: 'mum', ko: '국화', sci: 'Chrysanthemum morifolium', kind: 'bed', rect: [790, 784, 900, 830],
    leaf: [['8-20', 0], ['9-5', .7], ['11-10', .8], ['11-30', 0]], lc: '#4f6a3a', fl: [['9-25', 0], ['10-15', 1], ['11-10', .7], ['11-25', 0]], fcs: ['#f2c62a', '#d8484a', '#f4f0e6', '#c86aa8', '#e8803a'] },
};
const BEDS = [   // 바닥 좌표 사각 — 위 = 남향 띠(담장 앞), 아래 = 북쪽 띠(데크 양옆). 이웃 화단은 서로 다른 갈이
  ['b1', [40, 50, 150, 104], ['kale', 'pansy', 'petunia', 'mum']],
  ['b2', [164, 50, 266, 104], ['kale', 'tulip', 'pansy', 'zinnia', 'cosmos']],
  ['b3', [280, 50, 380, 104], ['kale', 'daffodil', 'pansy', 'marigold', 'chrys']],
  ['b4', [394, 50, 494, 104], ['kale', 'pansy', 'petunia', 'mum']],
  ['b5', [506, 50, 578, 104], ['kale', 'tulip', 'pansy', 'zinnia', 'cosmos']],
  ['b6', [642, 50, 736, 104], ['kale', 'daffodil', 'pansy', 'marigold', 'mum']],
  ['b7', [748, 50, 840, 104], ['kale', 'pansy', 'zinnia', 'chrys']],
  ['b8', [852, 50, 952, 104], ['kale', 'tulip', 'pansy', 'petunia', 'cosmos']],
  ['b9', [964, 50, 1060, 104], ['kale', 'daffodil', 'pansy', 'marigold', 'mum']],
  ['b10', [1072, 50, 1140, 104], ['kale', 'pansy', 'zinnia', 'chrys']],
  ['b11', [120, 784, 240, 830], ['kale', 'tulip', 'pansy', 'petunia', 'mum']],
  ['b12', [256, 784, 370, 830], ['kale', 'pansy', 'marigold', 'chrys']],
  ['b13', [790, 784, 900, 830], ['kale', 'daffodil', 'pansy', 'zinnia', 'mum']],
  ['b14', [916, 784, 1030, 830], ['kale', 'tulip', 'pansy', 'petunia', 'cosmos']],
];
const PLANTS = BEDS.map(([id, rect, rot]) => ({ id, ko: rot.map(c => CROPS[c].ko).join('→'), kind: 'bed', rect, rot }));
const val = (K, d, def) => K == null ? def : typeof K === 'string' ? K : curve(K, d);

/* 그날 모습: 잎 0~1·잎색·꽃 0~1·꽃색·열매·열매색·땅(떨어진 것)·덮개, 그리고 이름(싹·봉오리·만개·지는 중·열매·단풍·낙엽·빈 화단·눈 덮임) */
function stageOf(p, s, s3, white) {
  if (white > .3 && (p.kind !== 'bed' || s.leaf < .2)) return '눈 덮임';
  if (p.kind === 'pine') return s.fl > .1 ? '송화' : '늘푸름';
  if (p.shape === 'kale' && s.fl > .1) return '잎 물듦';
  if (s.fl > .75) return '만개';
  if (s.fl > .08) return s3.fl > s.fl ? (s.fl < .35 ? '봉오리' : '개화') : '지는 중';
  if (s.fr > .1) return s.leaf < .2 ? '열매(잎 진 뒤)' : '열매';
  if (s.leaf < .05) return p.kind === 'bed' ? (s.mulch > .3 ? '덮개' : '빈 화단') : '낙엽(빈 가지)';
  if (s3.leaf > s.leaf + .02) return '싹';
  const [r, g] = HX(s.lc); if (r > g * 1.05) return '단풍';
  return '잎';
}
function at(v, white) {
  const d = kstDoy(v), w = white || 0;
  const S = (c, dd) => ({ leaf: val(c.leaf, dd, 0), lc: val(c.lc, dd, G), fl: val(c.fl, dd, 0), fc: val(c.fc, dd, '#ffffff'), fr: 0, frc: '#c81e1e', gnd: 0, gc: '#b8562e', mulch: 0 });
  return PLANTS.map(b => {
    let best = null, bs = -1;
    b.rot.forEach((id, i) => { const c = CROPS[id], x = S(c, d), sc = x.leaf * .4 + x.fl - i * .05; if (sc > bs) { bs = sc; best = c; } });   // 그날 가장 한창인 갈이(같으면 앞에 적힌 것 — 팬지는 봄 내내 받쳐 주는 밑꽃)
    const p = { ...best, bed: b.id, kind: 'bed', rect: b.rect }, s = S(best, d), s3 = S(best, (d + 3) % 365); s.stage = stageOf(p, s, s3, w); return { p, s };
  });
}
/* 걷기 도면에 막을 사각(바닥 좌표) — 수관이 아니라 밑동·화단 땅만(사람은 마당에 안 나가지만 혹시 길이 바뀌어도 꽃밭을 밟지 않게) */
function footprints() {
  const out = [];
  for (const p of PLANTS) {
    if (p.rect) out.push(p.rect.slice());
    for (const [x, y] of p.row || (p.at ? [p.at] : [])) { const k = p.kind === 'shrub' ? p.r * .8 : Math.max(10, p.r * .4); out.push([x - k, y - k * .6, x + k, y + k * .6].map(Math.round)); }
  }
  return out;
}
/* 그림자를 드리우는 것(집 그림자 식 그대로: 높이 h, 수관 r — 잎이 진 나무는 성기게) */
function casters(st) {
  const out = [];
  for (const { p, s } of st) { if (p.kind === 'bed') continue; const k = p.kind === 'pine' ? 1 : .35 + .65 * s.leaf;
    for (const [x, y] of p.row || [p.at]) out.push([x, y, p.h, p.r * k]); }
  return out;
}
/* 고정 씨앗 무작위(식물마다 같은 자리에 같은 꽃·열매) */
const rng = seed => { let s = 0; for (const c of seed) s = (s * 31 + c.charCodeAt(0)) >>> 0; s = s || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; };
const rgba = (h, a) => { const [r, g, b] = HX(h); return `rgba(${r},${g},${b},${Math.max(0, Math.min(1, a)).toFixed(3)})`; };
/* 꽃 한 송이 모양(지도 위 크기 2~6px): 꽃잎 수·생김새를 식물마다 */
function flower(g, id, x, y, R, c, rot, shape) {
  if (shape === 'kale') {   // 꽃양배추: 바깥 청록 주름잎 고리 + 가운데 물든 잎(장미꼴)
    for (let i = 0; i < 8; i++) { const a = rot + i * .785; g.fillStyle = '#5f8078'; g.beginPath(); g.arc(x + Math.cos(a) * R * .8, y + Math.sin(a) * R * .62, R * .42, 0, 7); g.fill(); }
    g.fillStyle = c; g.beginPath(); g.ellipse(x, y, R * .72, R * .58, 0, 0, 7); g.fill();
    g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = .6; g.beginPath(); g.arc(x, y, R * .38, rot, rot + 4.4); g.stroke(); return; }
  if (shape === 'tulip') { g.fillStyle = c; g.beginPath(); g.ellipse(x, y, R * .62, R * .9, 0, 0, 7); g.fill(); g.fillStyle = 'rgba(0,0,0,.14)'; g.fillRect(x - .3, y - R * .8, .6, R * 1.2); return; }   // 컵 모양 한 송이
  if (shape === 'ball') { g.fillStyle = c; g.beginPath(); g.arc(x, y, R, 0, 7); g.fill(); g.fillStyle = 'rgba(120,40,0,.22)'; for (let i = 0; i < 5; i++) { const a = rot + i * 1.26; g.beginPath(); g.arc(x + Math.cos(a) * R * .5, y + Math.sin(a) * R * .5, R * .22, 0, 7); g.fill(); } return; }   // 공처럼 꽉 찬 겹꽃
  const petals = { rose: 0, peony: 0, cosmos: 8, chrys: 14, mum: 14, daffodil: 6, zinnia: 12, pansy: 5, pansy2: 5, petunia: 5 }[id] ?? 5;
  g.fillStyle = c;
  if (id === 'sansuyu') { for (let i = 0; i < 7; i++) { const a = rot + i * .9; g.beginPath(); g.arc(x + Math.cos(a) * R * .7, y + Math.sin(a) * R * .55, R * .32, 0, 7); g.fill(); } return; }   // 작은 꽃 20~30송이가 우산처럼
  if (/hydrangea/.test(id)) { for (let i = 0; i < 9; i++) { const a = i * 2.4, r = R * Math.sqrt((i + .5) / 9); g.beginPath(); g.arc(x + Math.cos(a) * r, y + Math.sin(a) * r * .85, R * .36, 0, 7); g.fill(); } g.fillStyle = 'rgba(255,255,255,.25)'; g.beginPath(); g.arc(x - R * .3, y - R * .3, R * .4, 0, 7); g.fill(); return; }   // 공 모양 송이
  if (id === 'rose' || id === 'peony') { g.beginPath(); g.arc(x, y, R, 0, 7); g.fill(); g.strokeStyle = 'rgba(0,0,0,.18)'; g.lineWidth = .5; g.beginPath(); g.arc(x, y, R * .55, rot, rot + 4.6); g.stroke(); return; }   // 겹꽃 — 동그란 송이에 감긴 꽃잎 선
  if (id === 'pine') { g.fillRect(x - .6, y - R, 1.2, R * 1.6); return; }   // 송화 이삭
  const n = petals;
  for (let i = 0; i < n; i++) { const a = rot + i * 2 * Math.PI / n; g.beginPath(); g.ellipse(x + Math.cos(a) * R * .55, y + Math.sin(a) * R * .55, R * (n > 8 ? .42 : .5), R * (n > 8 ? .16 : .34), a, 0, 7); g.fill(); }
  if (id === 'cherry') { g.fillStyle = 'rgba(255,255,255,.35)'; for (let i = 0; i < n; i++) { const a = rot + i * 2 * Math.PI / n; g.beginPath(); g.arc(x + Math.cos(a) * R * .95, y + Math.sin(a) * R * .95, R * .12, 0, 7); g.fill(); } }   // 끝이 갈라진 꽃잎(끝 밝은 틈)
  g.fillStyle = id === 'daffodil' ? '#e8902a' : /pansy/.test(id) ? '#2a1a3a' : id === 'petunia' ? 'rgba(255,255,255,.7)' : /chrys|mum|cosmos|zinnia/.test(id) ? '#e8b81a' : '#f0d070';
  g.beginPath(); g.arc(x, y, R * (id === 'daffodil' ? .34 : .2), 0, 7); g.fill();
}
function fruit(g, id, x, y, R, c) {
  g.fillStyle = c;
  if (id === 'kaki') { g.beginPath(); g.ellipse(x, y, R * 1.15, R * .85, 0, 0, 7); g.fill(); g.fillStyle = '#4a5a2a'; g.fillRect(x - R * .4, y - R * .95, R * .8, R * .3); return; }   // 납작 둥근 감 + 꼭지
  if (id === 'mogwa') { g.beginPath(); g.ellipse(x, y, R * 1.05, R * 1.35, .3, 0, 7); g.fill(); g.fillStyle = 'rgba(120,90,20,.25)'; g.beginPath(); g.arc(x + R * .3, y + R * .2, R * .45, 0, 7); g.fill(); return; }   // 울퉁불퉁 길쭉
  if (id === 'sansuyu') { g.beginPath(); g.ellipse(x, y, R * .55, R * 1.0, .4, 0, 7); g.fill(); return; }   // 길쭉한 빨간 핵과
  g.beginPath(); g.arc(x, y, R, 0, 7); g.fill();
  g.fillStyle = 'rgba(255,255,255,.35)'; g.beginPath(); g.arc(x - R * .35, y - R * .35, R * .3, 0, 7); g.fill();
}
/* 그리기: 바닥 좌표 → 화면(Yp). 밑동 깊이 순(바닥 y)으로 — 앞(아래)에 있는 것이 뒤를 가림 */
function paint(g, st, Yp, opt) {
  const white = (opt && opt.white) || 0, items = [];
  for (const it of st) for (const at of it.p.row || (it.p.at ? [it.p.at] : [null])) items.push([at ? at[1] : it.p.rect[3], it, at]);
  items.sort((a, b) => a[0] - b[0]);
  // 땅에 떨어진 꽃잎·낙엽 먼저(모든 것 아래)
  for (const [, { p, s }, at] of items) if (s.gnd > .02 && at) { const R = rng(p.id + 'g'); g.fillStyle = rgba(s.gc, .85);
    for (let i = 0, n = Math.round(160 * s.gnd); i < n; i++) { const a = R() * 7, r = p.r * 1.25 * Math.sqrt(R()); g.beginPath(); g.ellipse(at[0] + Math.cos(a) * r, Yp(at[1] + Math.sin(a) * r * .9), 1.4, .9, a, 0, 7); g.fill(); } }
  for (const [, { p, s }, at] of items) {
    const R = rng(p.id + (p.bed || '') + (at ? at.join() : ''));
    if (p.kind === 'bed') { bed(g, p, s, R, Yp, white); continue; }
    const [x, y] = at, base = Yp(y, 0), cy = Yp(y, p.h - p.r), r = p.r;
    // 밑동 그늘(작은 접지 그림자) — 붕 뜬 것처럼 보이지 않게
    g.fillStyle = 'rgba(30,36,24,.22)'; g.beginPath(); g.ellipse(x, base, r * (p.kind === 'shrub' ? .9 : .45), r * .22, 0, 0, 7); g.fill();
    if (p.kind === 'pine') { pine(g, x, base, cy, r, s, R, white); continue; }
    // 줄기·가지(잎이 적을수록 또렷)
    const bark = p.id === 'cherry' ? '#5a3a34' : p.id === 'ginkgo' ? '#6a5a4a' : p.id === 'mogwa' ? '#7a6a4a' : '#5a4634';
    if (p.kind === 'tree') { g.strokeStyle = bark; g.lineCap = 'round'; g.lineWidth = Math.max(3, r * .16); g.beginPath(); g.moveTo(x, base); g.lineTo(x, cy + r * .2); g.stroke();
      g.lineWidth = Math.max(1, r * .06); g.globalAlpha = .55 + .45 * (1 - s.leaf);
      for (let i = 0; i < (p.id === 'ginkgo' ? 9 : 11); i++) { const a = -Math.PI / 2 + (R() - .5) * (p.id === 'ginkgo' ? 1.4 : 2.6), L = r * (.6 + .4 * R()); g.beginPath(); g.moveTo(x, cy + r * .25); g.quadraticCurveTo(x + Math.cos(a) * L * .4, cy + Math.sin(a) * L * .5, x + Math.cos(a) * L, cy + r * .1 + Math.sin(a) * L * .8); g.stroke(); }
      g.globalAlpha = 1; }
    else { g.strokeStyle = '#6a5038'; g.lineWidth = 1; for (let i = 0; i < 7; i++) { const a = -Math.PI / 2 + (R() - .5) * 2.4; g.beginPath(); g.moveTo(x, base); g.lineTo(x + Math.cos(a) * r, base + Math.sin(a) * (p.h * .5)); g.stroke(); } }
    // 잎(수관) — 덩어리 여럿, 위쪽(남·해 쪽)이 밝게
    const top = p.kind === 'shrub' ? Yp(y, p.h * .55) : cy, n = p.kind === 'shrub' ? 16 : 30, ry = p.kind === 'shrub' ? .7 : .9;
    if (s.leaf > .02) for (let i = 0; i < n; i++) { const a = i * 2.4, d = r * .92 * Math.sqrt((i + .5) / n), z = r * (.3 + .16 * R()) * (p.id === 'ginkgo' ? .8 : 1), lx = x + Math.cos(a) * d * (p.id === 'ginkgo' ? .75 : 1), ly = top + Math.sin(a) * d * ry;
      g.fillStyle = rgba(mixc(s.lc, '#1e2a14', .28 * Math.max(0, Math.sin(a))), s.leaf * .9); g.beginPath(); g.ellipse(lx, ly, z, z * .85, 0, 0, 7); g.fill();
      g.fillStyle = rgba(mixc(s.lc, '#ffffff', .2), s.leaf * .35); g.beginPath(); g.ellipse(lx - z * .25, ly - z * .3, z * .5, z * .4, 0, 0, 7); g.fill(); }
    // 꽃 — 잎보다 꽃이 먼저인 나무(벚·매화·목련·산수유·개나리·진달래)는 빈 가지를 꽃구름이 덮음
    if (s.fl > .08 && s.leaf < .6 && /cherry|maesil|magnolia|sansuyu|forsythia|azalea/.test(p.id)) for (let i = 0; i < n; i++) { const a = i * 2.4 + .7, d = r * .85 * Math.sqrt((i + .5) / n), z = r * (.26 + .12 * R());
      g.fillStyle = rgba(s.fc, .5 * s.fl * (1 - s.leaf * .8)); g.beginPath(); g.ellipse(x + Math.cos(a) * d, top + Math.sin(a) * d * ry, z, z * .8, 0, 0, 7); g.fill(); }
    if (s.fl > .02) { const big = { magnolia: 3.4, hibiscus: 3.2, mogwa: 2.4, hydrangea: 4.2, hydrangea2: 3.8, cherry: 1.9, maesil: 1.8, forsythia: 1.5, azalea: 2.2, sansuyu: 2.2, kaki: 1.2, nak: 1, pine: 2.4 }[p.id] || 2;
      const cnt = Math.round({ cherry: 260, maesil: 110, sansuyu: 40, magnolia: 26, forsythia: 34, azalea: 18, hibiscus: 10, mogwa: 12, hydrangea: 7, hydrangea2: 6, kaki: 10, nak: 10, pine: 14 }[p.id] * s.fl) || 1;
      for (let i = 0; i < cnt; i++) { const a = R() * 7, d = r * .95 * Math.sqrt(R()); flower(g, p.id, x + Math.cos(a) * d, top + Math.sin(a) * d * ry, big * (.8 + .4 * R()), s.fc, R() * 7); } }
    // 열매
    if (s.fr > .03) { const sz = { kaki: 2.6, mogwa: 3, sansuyu: 1.6, cherry: 1.1, maesil: 1.8, nak: 1.1 }[p.id] || 1.4, cnt = Math.round({ kaki: 22, mogwa: 9, sansuyu: 46, cherry: 40, maesil: 22, nak: 26 }[p.id] * s.fr) || 1;
      for (let i = 0; i < cnt; i++) { const a = R() * 7, d = r * .9 * Math.sqrt(R()); fruit(g, p.id, x + Math.cos(a) * d, top + Math.sin(a) * d * ry, sz, s.frc); } }
    // 겨울 짚 덮개(수국 — 원주 겨울 꽃눈 보호)
    if (s.mulch > .05) { g.fillStyle = rgba('#c8a868', .9 * s.mulch); g.beginPath(); g.ellipse(x, base - p.h * .28, r * .7, p.h * .32, 0, 0, 7); g.fill(); g.strokeStyle = rgba('#8a6a3a', .8 * s.mulch); g.lineWidth = 1; g.beginPath(); g.moveTo(x - r * .6, base - p.h * .25); g.lineTo(x + r * .6, base - p.h * .3); g.stroke(); }
    if (white > .02) snowCap(g, x, top - r * (p.kind === 'shrub' ? .5 : .6), r, white * (p.kind === 'tree' ? .4 + .6 * s.leaf : 1), R);
  }
}
function pine(g, x, base, cy, r, s, R, white) {
  g.strokeStyle = '#8a4a30'; g.lineWidth = Math.max(3, r * .17); g.lineCap = 'round'; g.beginPath(); g.moveTo(x, base); g.quadraticCurveTo(x + r * .35, (base + cy) / 2, x + r * .05, cy - r * .2); g.stroke();   // 붉은 줄기(적송), 살짝 굽음
  const pads = [[-.55, .45, .62], [.5, .2, .58], [-.25, -.2, .6], [.2, -.55, .5], [0, -.9, .36]];   // 가지 끝 잎뭉치(옆으로 퍼진 구름 모양)
  g.lineWidth = Math.max(1.2, r * .06);
  for (const [ox, oy] of pads) { g.beginPath(); g.moveTo(x + r * .1, cy + oy * r * .6 + r * .2); g.lineTo(x + ox * r, cy + oy * r); g.stroke(); }
  for (const [ox, oy, w] of pads) { const px = x + ox * r, py = cy + oy * r, W = w * r;
    for (let i = 0; i < 16; i++) { const a = R() * 7, d = Math.sqrt(R()), z = r * (.12 + .08 * R());
      g.fillStyle = rgba(mixc(s.lc, '#0c160a', .1 + .35 * Math.max(0, Math.sin(a))), .92); g.beginPath(); g.ellipse(px + Math.cos(a) * d * W, py + Math.sin(a) * d * W * .38, z * 1.3, z * .75, 0, 0, 7); g.fill(); }
    g.fillStyle = rgba(mixc(s.lc, '#ffffff', .25), .5); g.beginPath(); g.ellipse(px - W * .2, py - W * .18, W * .45, W * .12, 0, 0, 7); g.fill();
    if (white > .02) { g.fillStyle = rgba('#ffffff', Math.min(.95, .3 + white)); g.beginPath(); g.ellipse(px, py - W * .2, W * .8, W * .16, 0, 0, 7); g.fill(); } }
  if (s.fl > .05) for (let i = 0; i < 18 * s.fl; i++) { g.fillStyle = s.fc; g.fillRect(x + (R() - .5) * r * 1.6, cy + (R() - .7) * r, 1.2, 2.4); }
}
function snowCap(g, x, y, r, a, R) {
  g.fillStyle = rgba('#ffffff', Math.min(.95, .25 + a * .8));
  for (let i = 0; i < 7; i++) { const ox = (R() - .5) * r * 1.4; g.beginPath(); g.ellipse(x + ox, y + Math.abs(ox) * .3, r * (.25 + .15 * R()), r * .1, 0, 0, 7); g.fill(); }
}
function bed(g, p, s, R, Yp, white) {
  const [x0, y0, x1, y1] = p.rect, Y0 = Yp(y0), Y1 = Yp(y1);
  // 테두리 돌(자연석) + 흙(겨울엔 짚·바크 덮개)
  g.fillStyle = '#6e5440'; g.beginPath(); g.roundRect ? g.roundRect(x0, Y0, x1 - x0, Y1 - Y0, 6) : g.rect(x0, Y0, x1 - x0, Y1 - Y0); g.fill();
  g.fillStyle = 'rgba(40,28,18,.25)'; for (let i = 0; i < 60; i++) { g.beginPath(); g.arc(x0 + R() * (x1 - x0), Y0 + R() * (Y1 - Y0), .8, 0, 7); g.fill(); }
  if (s.leaf < .25) { g.fillStyle = rgba('#a88a5a', .5 * (1 - s.leaf * 4)); for (let i = 0; i < 70; i++) { g.fillRect(x0 + 2 + R() * (x1 - x0 - 4), Y0 + 2 + R() * (Y1 - Y0 - 4), 2.4, .8); } }   // 겨울 화단 = 빈 흙과 덮개
  g.strokeStyle = '#b8ad98'; g.lineWidth = 2.2; g.setLineDash([5, 2.5]); g.beginPath(); g.roundRect ? g.roundRect(x0, Y0, x1 - x0, Y1 - Y0, 6) : g.rect(x0, Y0, x1 - x0, Y1 - Y0); g.stroke(); g.setLineDash([]);
  if (white > .02) { g.fillStyle = rgba('#ffffff', Math.min(.92, .2 + white)); g.beginPath(); g.roundRect ? g.roundRect(x0 + 1, Y0 + 1, x1 - x0 - 2, Y1 - Y0 - 2, 6) : g.rect(x0, Y0, x1 - x0, Y1 - Y0); g.fill(); }   // 눈은 흙 위에 — 겨울 꽃양배추는 눈 위로 보임
  // 포기: 줄 맞춰 심은 포기마다 잎덩이 → 꽃
  const step = p.tall ? 9 : 13, rows = Math.max(1, Math.floor((y1 - y0) / step));
  for (let j = 0; j < rows; j++) for (let xx = x0 + 7 + (j % 2) * step / 2; xx < x1 - 5; xx += step) {
    const yy = y0 + (j + .5) * (y1 - y0) / rows, hh = (p.tall ? 30 : 16) * (.3 + .7 * s.leaf), bx = xx + (R() - .5) * 3, by = Yp(yy), ty = Yp(yy, hh);
    if (s.leaf > .03) { g.strokeStyle = rgba(s.lc, .9); g.lineWidth = p.tall ? .7 : 1;
      for (let k = 0; k < (p.tall ? 3 : 5); k++) { g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + (R() - .5) * 7, ty + R() * 3); g.stroke(); }
      g.fillStyle = rgba(s.lc, s.leaf * .85); g.beginPath(); g.ellipse(bx, (by + ty) / 2 + 1, p.tall ? 3 : 5.2, p.tall ? 4 : 3.4, 0, 0, 7); g.fill(); }
    const fc = p.fcs ? mixc(p.fcs[Math.floor(R() * p.fcs.length) % p.fcs.length], '#6a8a5a', 1 - Math.min(1, s.fl * 1.4) ) : s.fc;   // 한 화단에 여러 색 — 피기 전·질 때는 잎색 쪽으로
    if (s.fl > .04 && R() < .3 + .7 * s.fl) flower(g, p.id, bx + (R() - .5) * 3, ty, { rose: 2.4, peony: 3.6, cosmos: 2.6, chrys: 2, mum: 2.6, tulip: 2.6, daffodil: 2.6, pansy: 2.4, pansy2: 2.4, petunia: 2.6, zinnia: 2.8, marigold: 2.8 }[p.id] || (p.shape === 'kale' ? 5.6 : 2), fc, R() * 7, p.shape);
  }
}
/* 오늘 마당 한 줄(화면 아래 글·검수용): 지금 보이는 것 */
function line(st) {
  if (st.some(({ s }) => s.stage === '눈 덮임')) { const fr = st.filter(({ p, s }) => s.fr > .1).map(({ p }) => p.ko); return '눈 덮인 마당' + (fr.length ? ' — ' + [...new Set(fr)].join('·') + ' 열매' : ''); }
  const show = st.filter(({ s }) => /만개|개화|봉오리|열매|물듦/.test(s.stage)).map(({ p, s }) => `${p.ko} ${s.stage}`);
  return [...new Set(show)].slice(0, 5).join(' · ') || '꽃 없는 계절 — 빈 화단';
}
/* 잔디(들잔디 Zoysia japonica): 원주에선 늦가을에 누렇게 잠들고 4월 말~5월 초에 다시 푸르러짐 → 마당 바탕에 덧입힐 마른 잔디색과 진하기 */
const LAWN = [['1-1', .42], ['4-18', .42], ['5-12', 0], ['10-8', 0], ['10-28', .25], ['11-15', .42]];
const lawn = v => ['#b59a64', curve(LAWN, kstDoy(v))];
const API = { PLANTS, CROPS, at, lawn, footprints, casters, paint, line, kstDoy, curve };
if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.GARDEN = API;
})(typeof window !== 'undefined' ? window : this);
