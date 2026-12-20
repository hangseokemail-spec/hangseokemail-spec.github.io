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
const G = '#5f8a3e', GL = '#8fb257', GY = '#9cb85a';   // 한여름 잎 · 새잎 연두 · 늦여름

/* 12/20 아스트라 점검 ② 받음: 키 큰 나무(소나무·왕벚·백목련·감)를 담장 쪽(남, y≈40)으로 물리고 화단과 x를 엇갈려 둠 — 남향 화단(작약·감국·장미)에 나무 그림자가 안 드리우게. 그늘에 강한 진달래만 왕벚 아래 */
/* 식물(원주에서 마당에 실제로 키우는 것만 — 배롱나무·남천은 원주 겨울(평년 최저 −20℃ 안팎)에 얼어 죽기 쉬워 무궁화·낙상홍으로 바꿈, garden-table.md 1절)
   kind: tree 낙엽 큰키나무 · pine 늘푸른 바늘잎 · shrub 떨기나무 · bed 화단(사각) — h 높이, r 수관 반지름(바닥 단위 32 = 1m) */
const PLANTS = [
  { id: 'pine', ko: '소나무', sci: 'Pinus densiflora', kind: 'pine', at: [132, 40], h: 150, r: 32,
    leaf: [['1-1', 1]], lc: [['1-15', '#3f5d36'], ['5-20', '#4f7140'], ['9-1', '#4a6b3c'], ['12-1', '#3f5d36']],
    fl: [['5-1', 0], ['5-15', .5], ['5-30', 0]], fc: '#d8c25a' },   // 5월 송화(노란 수꽃 이삭)
  { id: 'cherry', ko: '왕벚나무', sci: 'Prunus × yedoensis', kind: 'tree', at: [322, 40], h: 150, r: 46,
    leaf: [['4-14', 0], ['4-22', .45], ['5-10', 1], ['10-20', .95], ['11-8', .1], ['11-14', 0]],
    lc: [['4-14', '#a6b86a'], ['5-15', G], ['9-20', '#6a8a42'], ['10-12', '#d08a3a'], ['10-28', '#b8452a']],
    fl: [['3-30', 0], ['4-5', .12], ['4-9', .55], ['4-12', 1], ['4-17', .75], ['4-22', 0]], fc: [['4-5', '#f4c6d2'], ['4-12', '#fbe6ec'], ['4-20', '#f6dfe4']],
    fr: [['5-15', 0], ['5-30', .6], ['6-12', .7], ['6-25', 0]], frc: [['5-20', '#8fae4a'], ['6-2', '#c03a3a'], ['6-14', '#3a1420']],   // 버찌: 초록 → 빨강 → 검붉음
    gnd: [['4-14', 0], ['4-19', .7], ['4-26', 0], ['11-1', 0], ['11-10', .5], ['11-25', 0]], gc: [['4-20', '#f7e2e8'], ['10-30', '#b8562e']] },
  { id: 'sansuyu', ko: '산수유', sci: 'Cornus officinalis', kind: 'tree', at: [514, 44], h: 96, r: 30,
    leaf: [['4-12', 0], ['4-25', .5], ['5-10', 1], ['10-25', .9], ['11-10', 0]], lc: [['4-15', GL], ['5-20', G], ['9-25', G], ['10-5', '#7a7a3a'], ['10-25', '#a84a2e']],
    fl: [['3-18', 0], ['3-24', .3], ['3-31', 1], ['4-10', .7], ['4-20', 0]], fc: '#f2c81e',   // 잎보다 먼저, 노란 우산 모양 꽃송이
    fr: [['6-1', 0], ['6-20', .7], ['9-1', .85], ['10-20', 1], ['1-31', .85], ['3-10', .5], ['3-25', 0]], frc: [['6-10', '#9cb85a'], ['9-10', '#c9a040'], ['10-10', '#c81e1e'], ['12-20', '#a8141c'], ['3-10', '#7a1a1e']] },   // 길쭉한 빨간 열매, 겨울 내내 달림
  { id: 'maesil', ko: '매실나무', sci: 'Prunus mume', kind: 'tree', at: [548, 84], h: 84, r: 24,
    leaf: [['4-12', 0], ['4-28', .6], ['5-12', 1], ['10-25', .85], ['11-8', 0]], lc: [['4-15', GL], ['5-20', G], ['9-25', G], ['10-10', '#9a9a40'], ['10-30', '#b88a2e']],
    fl: [['3-22', 0], ['3-28', .4], ['4-3', 1], ['4-10', .6], ['4-17', 0]], fc: [['3-25', '#ffffff'], ['4-5', '#fbf3f4']],   // 흰 매화, 잎보다 먼저
    fr: [['4-28', 0], ['5-20', .6], ['6-20', 1], ['6-26', 0]], frc: [['5-1', '#a8c25a'], ['6-15', '#c6c84a']] },   // 6월 매실 따기 → 없음
  { id: 'magnolia', ko: '백목련', sci: 'Magnolia denudata', kind: 'tree', at: [700, 42], h: 132, r: 36,
    leaf: [['4-18', 0], ['4-30', .5], ['5-15', 1], ['10-25', .9], ['11-12', 0]], lc: [['4-20', GL], ['5-20', '#5a8540'], ['9-30', '#5a8540'], ['10-15', '#a08a48'], ['11-1', '#8a6a3a']],
    fl: [['3-31', 0], ['4-5', .3], ['4-10', 1], ['4-15', .6], ['4-21', 0]], fc: '#fbf7ee',   // 잎보다 먼저 큰 흰 꽃(꽃잎 6~9장)
    gnd: [['4-12', 0], ['4-17', .5], ['4-24', 0]], gc: '#efe3cf' },
  { id: 'kaki', ko: '감나무', sci: 'Diospyros kaki', kind: 'tree', at: [986, 44], h: 136, r: 38,
    leaf: [['4-28', 0], ['5-12', .6], ['5-28', 1], ['10-15', .95], ['11-3', .15], ['11-10', 0]], lc: [['5-1', '#b6cc6a'], ['6-10', '#4f7a34'], ['9-20', '#4f7a34'], ['10-5', '#7a7a34'], ['10-25', '#c8582a']],
    fl: [['5-25', 0], ['6-1', .35], ['6-10', 0]], fc: '#efe6b0',   // 잎 사이 작은 연노랑 꽃
    fr: [['6-12', 0], ['7-10', .7], ['10-1', .9], ['10-28', 1], ['11-10', .3], ['12-25', .12], ['2-10', 0]], frc: [['6-20', '#8aa848'], ['9-15', '#b8a63a'], ['10-10', '#e8862a'], ['11-5', '#e26a1c'], ['12-20', '#b8461c']] },   // 납작 둥근 주황, 까치밥 몇 알
  { id: 'maple', ko: '단풍나무', sci: 'Acer palmatum', kind: 'tree', at: [318, 806], h: 96, r: 30,
    leaf: [['4-15', 0], ['4-28', .6], ['5-12', 1], ['10-30', .95], ['11-12', .2], ['11-18', 0]], lc: [['4-20', '#b8603a'], ['5-15', '#6a9040'], ['9-25', '#6a8a3a'], ['10-10', '#c87a2a'], ['10-28', '#c4281e'], ['11-10', '#8a2a1e']],
    gnd: [['10-28', 0], ['11-12', .55], ['11-28', 0]], gc: '#b8301e' },
  { id: 'ginkgo', ko: '은행나무(수나무)', sci: 'Ginkgo biloba', kind: 'tree', at: [964, 804], h: 160, r: 30,
    leaf: [['4-18', 0], ['5-1', .6], ['5-15', 1], ['11-3', .95], ['11-12', .1], ['11-16', 0]], lc: [['4-25', '#a8c45a'], ['5-20', '#5f8a3e'], ['9-30', '#5f8a3e'], ['10-12', '#8aa040'], ['10-25', '#e8c22a'], ['11-5', '#f2c418']],
    gnd: [['11-4', 0], ['11-12', .9], ['11-26', 0]], gc: '#f0c020' },   // 은행 냄새 없게 수나무(열매 없음)
  { id: 'mogwa', ko: '모과나무', sci: 'Pseudocydonia sinensis', kind: 'tree', at: [832, 812], h: 104, r: 28,
    leaf: [['4-15', 0], ['4-28', .7], ['5-12', 1], ['10-28', .85], ['11-15', 0]], lc: [['4-20', GL], ['5-20', G], ['9-30', G], ['10-10', '#a8a040'], ['10-30', '#c8862e']],
    fl: [['4-25', 0], ['5-2', .6], ['5-8', .7], ['5-15', 0]], fc: '#f0a0b0',   // 잎이 난 뒤 분홍 꽃 한 송이씩
    fr: [['5-25', 0], ['6-25', .8], ['9-20', .9], ['10-20', 1], ['11-12', 0]], frc: [['6-1', '#8ab04a'], ['9-15', '#b8c040'], ['10-15', '#ecd23a']] },   // 울퉁불퉁 큰 노란 열매
  { id: 'hibiscus', ko: '무궁화', sci: 'Hibiscus syriacus', kind: 'shrub', at: [884, 766], h: 70, r: 20,
    leaf: [['5-5', 0], ['5-25', .7], ['6-10', 1], ['10-22', .9], ['11-8', 0]], lc: [['5-10', GL], ['6-10', G], ['9-30', G], ['10-10', '#a8a040'], ['10-30', '#c8a03a']],
    fl: [['7-5', 0], ['7-15', .7], ['8-10', 1], ['9-10', .7], ['9-30', 0]], fc: '#d88ab8' },   // 분홍 꽃잎 다섯, 가운데 붉은 단심
  { id: 'hydrangea', ko: '수국', sci: 'Hydrangea macrophylla', kind: 'shrub', at: [146, 762], h: 44, r: 20, mulch: [['11-15', 0], ['11-25', 1], ['3-25', 1], ['4-10', 0]],
    leaf: [['4-25', 0], ['5-15', .7], ['6-1', 1], ['10-20', .7], ['11-5', 0]], lc: [['5-1', GL], ['6-1', G], ['9-25', G], ['10-15', '#8a8a3a']],
    fl: [['6-15', 0], ['6-28', .6], ['7-10', 1], ['8-5', .8], ['8-30', .5], ['10-25', .3], ['11-10', 0]], fc: [['6-20', '#a8c8e8'], ['7-10', '#7a9ae0'], ['8-20', '#a8a0c8'], ['9-25', '#b8b08a'], ['10-20', '#a08a6a']] },   // 공 모양 송이, 늦여름 빛바램 → 마른 꽃, 겨울엔 짚 덮개
  { id: 'hydrangea2', ko: '수국', sci: 'Hydrangea macrophylla', kind: 'shrub', at: [172, 794], h: 40, r: 18, same: 'hydrangea' },
  { id: 'nak', ko: '낙상홍', sci: 'Ilex serrata', kind: 'shrub', at: [1008, 96], h: 54, r: 16,
    leaf: [['4-25', 0], ['5-15', 1], ['10-25', .8], ['11-5', 0]], lc: [['5-1', GL], ['6-1', G], ['9-30', G], ['10-15', '#9a8a3a']],
    fl: [['6-1', 0], ['6-8', .3], ['6-18', 0]], fc: '#e8c8d8',
    fr: [['6-20', 0], ['7-20', .6], ['9-20', .8], ['10-15', 1], ['2-20', .7], ['3-20', 0]], frc: [['7-1', '#8ab04a'], ['9-1', '#a8b048'], ['9-30', '#d8281e'], ['2-1', '#b81c1c']] },   // 잎 지고도 겨울 내내 빨간 알
  { id: 'forsythia', ko: '개나리', sci: 'Forsythia koreana', kind: 'shrub', row: [[660, 28], [706, 30], [752, 28], [798, 30], [844, 28]], h: 44, r: 20,
    leaf: [['4-10', 0], ['4-22', .6], ['5-5', 1], ['10-25', .85], ['11-15', 0]], lc: [['4-15', '#a8c45a'], ['5-20', G], ['9-30', G], ['10-15', '#7a6a3a'], ['11-1', '#6a3a3a']],
    fl: [['3-28', 0], ['4-2', .5], ['4-8', 1], ['4-15', .6], ['4-24', 0]], fc: '#f6d01a' },   // 잎보다 먼저, 네 갈래 노란 꽃
  { id: 'azalea', ko: '진달래', sci: 'Rhododendron mucronulatum', kind: 'shrub', row: [[290, 98], [322, 104], [354, 98]], h: 36, r: 16,
    leaf: [['4-15', 0], ['4-28', .6], ['5-10', 1], ['10-25', .9], ['11-10', 0]], lc: [['4-20', GL], ['5-20', G], ['9-25', G], ['10-12', '#b8603a'], ['10-28', '#a03a2a']],
    fl: [['3-30', 0], ['4-4', .5], ['4-10', 1], ['4-16', .6], ['4-24', 0]], fc: '#e070b8' },   // 잎보다 먼저 연분홍 자주
  { id: 'peony', ko: '작약', sci: 'Paeonia lactiflora', kind: 'bed', rect: [160, 80, 262, 106],
    leaf: [['4-12', 0], ['4-25', .4], ['5-15', 1], ['9-30', .9], ['10-25', .3], ['11-5', 0]], lc: [['4-15', '#a8402e'], ['5-10', '#5a8040'], ['9-20', '#6a7a3a'], ['10-20', '#8a5a2e']],
    fl: [['5-18', 0], ['5-24', .3], ['5-30', 1], ['6-6', .7], ['6-14', 0]], fc: [['5-22', '#d83a6a'], ['6-1', '#f08aa8']] },   // 붉은 새순 → 겹꽃 분홍
  { id: 'rose', ko: '장미', sci: 'Rosa hybrida', kind: 'bed', rect: [742, 82, 836, 106],
    leaf: [['4-12', 0], ['4-28', .6], ['5-15', 1], ['10-30', .8], ['11-20', 0]], lc: [['4-18', '#8a5a3a'], ['5-15', '#4f7a3a'], ['9-30', '#4f7a3a'], ['10-30', '#6a6a3a']],
    fl: [['5-18', 0], ['5-26', .4], ['6-5', 1], ['6-25', .5], ['7-20', .2], ['8-25', .2], ['9-20', .6], ['10-15', .5], ['11-5', 0]], fc: [['5-25', '#c8203a'], ['10-1', '#d8304a']] },   // 5월 말~6월 한창, 가을 다시
  { id: 'cosmos', ko: '코스모스', sci: 'Cosmos bipinnatus', kind: 'bed', rect: [170, 46, 258, 64], tall: 1,
    leaf: [['5-5', 0], ['6-1', .4], ['7-15', 1], ['10-12', .9], ['10-20', .3], ['10-30', 0]], lc: [['5-10', '#9ab85a'], ['7-1', '#6a9a3e'], ['10-8', '#6a9a3e'], ['10-18', '#7a6a3a'], ['10-28', '#8a6a4a']],
    fl: [['8-22', 0], ['9-5', .6], ['9-25', 1], ['10-10', .7], ['10-18', 0]], fc: [['8-25', '#f0a0c8'], ['9-20', '#e0609a']] },   // 첫서리(평년 10/13 무렵) 뒤 시듦 → 걷어 냄
  { id: 'chrys', ko: '감국·구절초', sci: 'Chrysanthemum indicum · C. zawadskii', kind: 'bed', rect: [384, 84, 484, 106],
    leaf: [['4-15', 0], ['5-10', .6], ['6-10', 1], ['11-5', .8], ['11-20', .2], ['11-30', 0]], lc: [['4-20', GL], ['6-10', '#5a7a3a'], ['10-25', '#5a7a3a'], ['11-10', '#6a5a3a']],
    fl: [['9-20', 0], ['10-1', .5], ['10-15', 1], ['10-30', .9], ['11-12', .3], ['11-20', 0]], fc: [['9-25', '#fbf6ee'], ['10-12', '#f8f0dc'], ['10-20', '#f2c62a']] },   // 구절초 흰 꽃 → 감국 노란 꽃
];
for (const p of PLANTS) if (p.same) { const s = PLANTS.find(q => q.id === p.same); for (const k of ['leaf', 'lc', 'fl', 'fc', 'fr', 'frc', 'gnd', 'gc', 'mulch']) if (s[k] && !p[k]) p[k] = s[k]; }
const val = (K, d, def) => K == null ? def : typeof K === 'string' ? K : curve(K, d);

/* 그날 모습: 잎 0~1·잎색·꽃 0~1·꽃색·열매·열매색·땅(떨어진 것)·덮개, 그리고 이름(싹·봉오리·만개·지는 중·열매·단풍·낙엽·빈 화단·눈 덮임) */
function stageOf(p, s, s3, white) {
  if (white > .3 && (p.kind !== 'bed' || s.leaf < .2)) return '눈 덮임';
  if (p.kind === 'pine') return s.fl > .1 ? '송화' : '늘푸름';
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
  return PLANTS.map(p => {
    const S = dd => ({ leaf: val(p.leaf, dd, 0), lc: val(p.lc, dd, G), fl: val(p.fl, dd, 0), fc: val(p.fc, dd, '#ffffff'), fr: val(p.fr, dd, 0), frc: val(p.frc, dd, '#c81e1e'), gnd: val(p.gnd, dd, 0), gc: val(p.gc, dd, '#b8562e'), mulch: val(p.mulch, dd, 0) });
    const s = S(d), s3 = S((d + 3) % 365); s.stage = stageOf(p, s, s3, w); return { p, s };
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
function flower(g, id, x, y, R, c, rot) {
  const petals = { cherry: 5, maesil: 5, magnolia: 6, forsythia: 4, azalea: 5, hibiscus: 5, mogwa: 5, rose: 0, peony: 0, cosmos: 8, chrys: 14, nak: 4, kaki: 4, sansuyu: 0, hydrangea: 0, hydrangea2: 0, pine: 0 }[id] ?? 5;
  g.fillStyle = c;
  if (id === 'sansuyu') { for (let i = 0; i < 7; i++) { const a = rot + i * .9; g.beginPath(); g.arc(x + Math.cos(a) * R * .7, y + Math.sin(a) * R * .55, R * .32, 0, 7); g.fill(); } return; }   // 작은 꽃 20~30송이가 우산처럼
  if (/hydrangea/.test(id)) { for (let i = 0; i < 9; i++) { const a = i * 2.4, r = R * Math.sqrt((i + .5) / 9); g.beginPath(); g.arc(x + Math.cos(a) * r, y + Math.sin(a) * r * .85, R * .36, 0, 7); g.fill(); } g.fillStyle = 'rgba(255,255,255,.25)'; g.beginPath(); g.arc(x - R * .3, y - R * .3, R * .4, 0, 7); g.fill(); return; }   // 공 모양 송이
  if (id === 'rose' || id === 'peony') { g.beginPath(); g.arc(x, y, R, 0, 7); g.fill(); g.strokeStyle = 'rgba(0,0,0,.18)'; g.lineWidth = .5; g.beginPath(); g.arc(x, y, R * .55, rot, rot + 4.6); g.stroke(); return; }   // 겹꽃 — 동그란 송이에 감긴 꽃잎 선
  if (id === 'pine') { g.fillRect(x - .6, y - R, 1.2, R * 1.6); return; }   // 송화 이삭
  const n = petals;
  for (let i = 0; i < n; i++) { const a = rot + i * 2 * Math.PI / n; g.beginPath(); g.ellipse(x + Math.cos(a) * R * .55, y + Math.sin(a) * R * .55, R * (n > 8 ? .42 : .5), R * (n > 8 ? .16 : .34), a, 0, 7); g.fill(); }
  if (id === 'cherry') { g.fillStyle = 'rgba(255,255,255,.35)'; for (let i = 0; i < n; i++) { const a = rot + i * 2 * Math.PI / n; g.beginPath(); g.arc(x + Math.cos(a) * R * .95, y + Math.sin(a) * R * .95, R * .12, 0, 7); g.fill(); } }   // 끝이 갈라진 꽃잎(끝 밝은 틈)
  g.fillStyle = id === 'hibiscus' ? '#a01a4a' : id === 'chrys' || id === 'cosmos' ? '#e8b81a' : id === 'magnolia' ? '#d8c89a' : '#f0d070';
  g.beginPath(); g.arc(x, y, R * (id === 'hibiscus' ? .3 : .2), 0, 7); g.fill();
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
    const R = rng(p.id + (at ? at.join() : ''));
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
  // 포기: 줄 맞춰 심은 포기마다 잎덩이 → 꽃
  const step = p.tall ? 9 : 13, rows = Math.max(1, Math.floor((y1 - y0) / step));
  for (let j = 0; j < rows; j++) for (let xx = x0 + 7 + (j % 2) * step / 2; xx < x1 - 5; xx += step) {
    const yy = y0 + (j + .5) * (y1 - y0) / rows, hh = (p.tall ? 30 : 16) * (.3 + .7 * s.leaf), bx = xx + (R() - .5) * 3, by = Yp(yy), ty = Yp(yy, hh);
    if (s.leaf > .03) { g.strokeStyle = rgba(s.lc, .9); g.lineWidth = p.tall ? .7 : 1;
      for (let k = 0; k < (p.tall ? 3 : 5); k++) { g.beginPath(); g.moveTo(bx, by); g.lineTo(bx + (R() - .5) * 7, ty + R() * 3); g.stroke(); }
      g.fillStyle = rgba(s.lc, s.leaf * .85); g.beginPath(); g.ellipse(bx, (by + ty) / 2 + 1, p.tall ? 3 : 5.2, p.tall ? 4 : 3.4, 0, 0, 7); g.fill(); }
    if (s.fl > .04 && R() < .3 + .7 * s.fl) flower(g, p.id, bx + (R() - .5) * 3, ty, { rose: 2.4, peony: 3.6, cosmos: 2.6, chrys: 2 }[p.id] || 2, s.fc, R() * 7);
  }
  if (white > .02) { g.fillStyle = rgba('#ffffff', Math.min(.92, .2 + white)); g.beginPath(); g.roundRect ? g.roundRect(x0 + 1, Y0 + 1, x1 - x0 - 2, Y1 - Y0 - 2, 6) : g.rect(x0, Y0, x1 - x0, Y1 - Y0); g.fill(); }
}
/* 오늘 마당 한 줄(화면 아래 글·검수용): 지금 보이는 것 */
function line(st) {
  if (st.some(({ s }) => s.stage === '눈 덮임')) { const fr = st.filter(({ p, s }) => s.fr > .1).map(({ p }) => p.ko); return '눈 덮인 마당' + (fr.length ? ' — ' + [...new Set(fr)].join('·') + ' 열매' : ''); }
  const show = st.filter(({ s }) => /만개|개화|봉오리|열매|단풍/.test(s.stage)).map(({ p, s }) => `${p.ko} ${s.stage}`);
  return [...new Set(show)].slice(0, 5).join(' · ') || '꽃 없는 계절 — 빈 화단과 늘푸른 소나무';
}
/* 잔디(들잔디 Zoysia japonica): 원주에선 늦가을에 누렇게 잠들고 4월 말~5월 초에 다시 푸르러짐 → 마당 바탕에 덧입힐 마른 잔디색과 진하기 */
const LAWN = [['1-1', .42], ['4-18', .42], ['5-12', 0], ['10-8', 0], ['10-28', .25], ['11-15', .42]];
const lawn = v => ['#b59a64', curve(LAWN, kstDoy(v))];
const API = { PLANTS, at, lawn, footprints, casters, paint, line, kstDoy, curve };
if (typeof module !== 'undefined' && module.exports) module.exports = API; else root.GARDEN = API;
})(typeof window !== 'undefined' ? window : this);
