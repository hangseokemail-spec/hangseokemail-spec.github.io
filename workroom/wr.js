/* AI 연합 작업실 2판 — 가운데 내려다본 지도, 둘레 방 카드, 방 모니터, 명령 칸, 프로젝트 탭, 새 계정 연결.
   상태 원본: core/workroom/build_state.py가 만든 state.json(공개 허브 기록만, 순서 코드). 없거나 '시연'이면 시연 엔진.
   명령: POST /api/workroom/order(비공개 장부로 대장에게) — 길이 아직 없으면 텔레그램 「연합 작전 중계」 방에 붙일 글로 복사. 공개 허브에는 쓰지 않는다. */
(() => {
'use strict';
const $ = s => document.querySelector(s);
const HUBRAW = 'https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io';
const STATE_URLS = ['/api/workroom/state', HUBRAW + '/workroom-state/core/workroom/state.json', HUBRAW + '/main/core/workroom/state.json', '/core/workroom/state.json'];
const POLL = 8000;   // 12/18 석스님 "언제나 실시간으로" — 잠금 뒤 서버가 물을 때마다 실행기 기록을 얹어 줌
const LOCAL = /^(localhost|127\.|0\.0\.0\.0|$)|\.test$/.test(location.hostname) || location.protocol === 'file:';

/* ---------- 지도: 아파트 한 층(12/19 석스님 "거실에서 쉬다가 일이 생기면 문 열고 방으로") ----------
   좌표 = 한 장 그림 img/apt/whole(1152×864) 위 픽셀. 북쪽이 위. 자리 [x, y, 바라보는 쪽, 종류]
   바라보는 쪽: B 뒤(왼쪽 위를 봄) · BR 뒤(오른쪽 위) · F 앞(왼쪽 아래) · FR 앞(오른쪽 아래) · P 옆(오른쪽을 봄) · PR 옆(왼쪽을 봄) · S 서서
   12/19 석스님 "탁자 옆에 있는데 몸 반쪽이 안 나오니까 이상함 — 옆으로 돌아서 옆모습": 탁자 왼쪽 줄 P, 오른쪽 줄 PR(-d 아틀라스 8~11) */
const MW = 1152, MH = 864, IMG_W = 1152;
const VIEW0 = { x: 52, y: 96, w: 1046, h: 700 };   // 건물만 보이게 자른 첫 화면
let VIEW = VIEW0;
// 12/19 석스님 "벽을 뚫고 지나가면 안 됨 — 도면의 사람 다니는 길로": 그림에서 잰 복도 한가운데 마디
// 왼쪽 복도(개발실 벽 x≈400과 부엌 섬 사이) · 거실 앞(소파 뒤·스툴 아래) · 부엌 오른쪽 문(x≈750, y 410~485) · 오른쪽 복도(x≈775)
const NODES = { LT: [418, 340], LM: [418, 490], LB: [404, 512], LC: [600, 500], K1: [700, 492], K2: [742, 452], RM: [776, 456], RT: [776, 316], RB: [776, 530], LD: [418, 462] };   // LD = 왼쪽 복도 벽 끝(개발실로 들어가는 틈, y≈414~466)
const EDGES = [['LT', 'LD'], ['LD', 'LM'], ['LM', 'LB'], ['LM', 'LC'], ['LC', 'K1'], ['K1', 'K2'], ['K2', 'RM'], ['RM', 'RT'], ['RM', 'RB']];
const GATE = { x: 1000, y: 428 };   // 현관(대기실 옆)
const FRONT = [];   // 앞 가림 층(그림 조각) — 빛 효과와 어긋나 지금은 쓰지 않고, 자리마다 '책상 윗면 선' 아래를 잘라 냄(seat[5])
const ROOMS = [
  { id: 'lead', name: '대장실', box: [155, 112, 390, 320], door: [388, 462], inn: [[352, 318], [356, 410]], at: 'LD', seats: [[284, 262, 'F', 'chair', 0, 253], [222, 312, 'S', '', 1], [346, 312, 'S', '', -1]], floor: [[178, 258, 214, 288], [342, 256, 384, 316]] },
  { id: 'meet', name: '회의실', box: [400, 112, 575, 320], door: [420, 324], at: 'LT', seats: [[452, 247, 'P', 'chair'], [522, 249, 'PR', 'chair'], [452, 282, 'P', 'chair'], [522, 284, 'PR', 'chair'], [452, 316, 'P', 'chair'], [522, 316, 'PR', 'chair'], [487, 228, 'F', 'chair', 0, 224], [487, 314, 'B', 'chair', 0, undefined, [0, 0]]], floor: [[412, 248, 438, 316], [542, 252, 568, 316]] },
  { id: 'post', name: '우편함', box: [580, 112, 780, 300], door: [757, 298], inn: [[752, 252]], at: 'RT', seats: [[687, 248, 'B', 'chair'], [646, 260, 'S', '', 1], [732, 260, 'S', '', -1]], floor: [[628, 256, 668, 264], [708, 256, 770, 264]] },
  { id: 'research', name: '리서치실', box: [790, 112, 962, 330], door: [780, 400], inn: [[840, 312], [840, 398]], at: 'RM', seats: [[848, 275, 'P', 'chair'], [934, 275, 'PR', 'chair'], [848, 298, 'P', 'chair'], [934, 298, 'PR', 'chair'], [897, 312, 'B', 'chair', 0, undefined, [0, 0]]], floor: [[806, 284, 844, 318], [920, 304, 946, 318]] },
  { id: 'dev', name: '개발실', box: [130, 322, 382, 500], door: [388, 462], inn: [[352, 480]], at: 'LD', seats: [[207, 481, 'B', 'chair'], [308, 481, 'B', 'chair'], [360, 486, 'S'], [150, 488, 'S']], floor: [[140, 478, 374, 496]] },
  { id: 'lounge', name: '거실', box: [420, 322, 776, 700], door: null, at: 'LC', seats: [[560, 557, 'FR', 'sofa'], [594, 557, 'FR', 'sofa'], [527, 557, 'FR', 'sofa'], [622, 557, 'FR', 'sofa'], [524, 592, 'FR', 'sofa'], [524, 618, 'FR', 'sofa'], [655, 420, 'P', 'chair'], [722, 420, 'PR', 'chair'], [655, 442, 'P', 'chair'], [722, 442, 'PR', 'chair'], [690, 464, 'B', 'chair'], [482, 476, 'B', 'stool'], [520, 476, 'B', 'stool'], [560, 476, 'B', 'stool'], [686, 606, 'S'], [704, 628, 'S']], floor: [[592, 484, 700, 498], [662, 592, 724, 640]] },
  { id: 'waitroom', name: '대기실', box: [796, 332, 1002, 496], door: [794, 470], at: 'RM', seats: [[886, 417, 'F', 'sofa'], [906, 417, 'F', 'sofa'], [926, 417, 'F', 'sofa'], [860, 440, 'S'], [880, 464, 'S'], [935, 467, 'S']], floor: [[806, 446, 990, 490]] },
  { id: 'art', name: '그림방', box: [110, 502, 386, 700], door: [388, 462], inn: [[333, 560], [333, 492], [352, 478]], at: 'LD', seats: [[207, 604, 'B', 'stool'], [180, 650, 'B', 'stool'], [300, 602, 'S'], [262, 657, 'S']], floor: [[212, 600, 318, 640]] },
  { id: 'media', name: '음악·영상실', box: [790, 502, 1050, 700], door: [790, 550], at: 'RB', seats: [[905, 598, 'B', 'piano'], [975, 642, 'BR', 'edit'], [902, 652, 'S', 'cam', -1], [856, 600, 'S', 'mic', 1], [935, 678, 'S'], [870, 682, 'S']], floor: [[866, 624, 934, 668]] },
];
// 12/19 석스님 "책상이 있으면 책상에 앉아야지 — 캐릭터가 도구들과 어우러지게": 자리 = 방 그림 속 의자·소파·이젤 앞(발끝 좌표)
const RM = Object.fromEntries(ROOMS.map(r => [r.id, r]));
/* 12/19 석스님 "도면을 잘 그려서 정해진 길로, 문도 열렸다 닫히고, 기물 위를 통과하지 말고 … 갑자기 사라지지 말고": walkmap.json(바닥·막힌 기물·문 안밖 점) → walk.js 격자 A*.
   길은 목적지가 바뀔 때만 찾는다. 도면을 못 읽으면 예전 마디 길(NODES·EDGES)로 돈다. */
let WG = null, WDOOR = { gate: { in: [992, 444], out: [1012, 444] } };
async function loadWalk() { try { const r = await fetch('walkmap.json?v=2', { cache: 'no-store' }); if (r.ok && window.WALK) { const m = await r.json(); WG = WALK.build(m, MW, MH); WDOOR = m.doors || WDOOR; } } catch (e) { /* 마디 길로 */ } }
const KROOM = { code: 'dev', research: 'research', write: 'dev', art: 'art', archive: 'research', meet: 'meet', deliver: 'lounge', lead: 'lead', school: 'dev', media: 'media', post: 'post', broadcast: 'post' };   // 12/19 방송실 → 우편함(옛 보고 broadcast도 우편함)
const KNAME = { code: '코드', research: '조사', write: '글', art: '그림', archive: '자료', meet: '회의', deliver: '배달', lead: '나누기', school: '학교', media: '음악·영상', post: '편지·전달', broadcast: '편지·전달' };
const SNAME = { sleep: '자는 중', work: '일하는 중', meet: '회의 중', rest: '쉬는 중', wait: '답 기다림', deliver: '배달 중', off: '연결 전' };
const COL = { sleep: 'c-sleep', work: 'c-work', meet: 'c-meet', rest: 'c-rest', wait: 'c-wait', deliver: 'c-deliver', off: 'c-off' };
const LAMP = { on: false };   // 방 전등: 해 고도 0° 아래(밤)에만 — paintSun이 1분마다 정함
const ORDER_L = ['lead', 'meet', 'research', 'dev', 'lounge', 'waitroom', 'art', 'post', 'media'];
const MCOL = ['#e8775a', '#d9a035', '#7a6ee0', '#3a9bd1', '#4fae7b', '#5b7bd9', '#c85fa0', '#2fa59a', '#8a7c70', '#b5644a', '#6a9a3a', '#d65a5a', '#9a6ad6', '#3a8a9b'];
const mcol = id => { const i = roster.findIndex(m => m.id === id); return id === 'me' ? '#f2c14e' : MCOL[(i < 0 ? 0 : i) % MCOL.length]; };

/* ---------- 상태 ---------- */
let roster = [], spares = [], chars = {}, sel = null, tab = 'all', data = null, demo = false, demoT = null, lastReal = null, monRoom = null, autoDemo = false, pollSeq = 0;
/* 12/19 점검 ④(아스트라 ⑫·석스님 '모니터링 전용') — 명령·대장 바꾸기·시키기·받아쓰기 모두 막고 api()도 쓰기 차단(새 계정 연결 단추는 그대로) */
const MONITOR_ONLY = true;
const seatUse = {};
const esc = s => String(s ?? '').replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
function el(tag, cls, css, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (css) Object.assign(e.style, css); if (html != null) e.innerHTML = html; return e; }
function ago(iso) {
  if (!iso) return '';
  const m = Math.round((Date.now() - new Date(iso)) / 60000);
  const sec = Math.round((Date.now() - new Date(iso)) / 1000);
  if (sec < 60) return sec < 10 ? '방금' : sec + '초 전'; if (m < 60) return m + '분 전'; const h = Math.floor(m / 60); if (h < 24) return h + '시간 전'; return Math.floor(h / 24) + '일 전';
}
function dur(iso) {   // '12분째'
  if (!iso) return '';
  const m = Math.max(0, Math.round((Date.now() - new Date(iso)) / 60000));
  if (m < 1) return '막 시작'; if (m < 60) return m + '분째'; const h = Math.floor(m / 60); if (h < 24) return h + '시간째'; return Math.floor(h / 24) + '일째';
}

/* ---------- 지도 그리기 ---------- */
const map = $('#map');
function buildMap() {
  for (const r of ROOMS) {
    const [x0, y0, x1, y1] = r.box;
    const d = el('div', 'tile', { left: x0 + 'px', top: y0 + 'px', width: (x1 - x0) + 'px', height: (y1 - y0) + 'px' });
    d.dataset.room = r.id;
    // 12/19 석스님 "글자는 빛 작용에 영향 받지 않아도 됨" — 방 이름은 빛·어둠 층 위 따로 한 층에 또렷하게
    const tl = el('div', 'tl', { left: ((x0 + x1) / 2) + 'px', top: (y0 + 4) + 'px' }, esc(r.name) + '<em></em>'); tl.dataset.room = r.id; r.tl = tl; map.append(tl);
    d.addEventListener('click', e => { e.stopPropagation(); zoomed === r.id ? openMon(r.id) : zoomTo(r.id); });
    d.addEventListener('mouseenter', () => hov(r.id, true)); d.addEventListener('mouseleave', () => hov(r.id, false));
    r.el = d; map.append(d);
  }
  // 앞 가림 층: 캐릭터보다 카메라 쪽(남쪽)에 있는 가구를 그림에서 그대로 오려 위에 덮음 — 책상 뒤에 앉으면 다리가 책상에 가려짐
  for (const [x0, y0, x1, y1, zz] of FRONT) { const f = el('div', 'front', { left: x0 + 'px', top: y0 + 'px', width: (x1 - x0) + 'px', height: (y1 - y0) + 'px', backgroundPosition: `${-x0}px ${-y0}px`, zIndex: zz || y1 }); f.style.setProperty('--fx', -x0 + 'px'); f.style.setProperty('--fy', -y0 + 'px'); map.append(f); }
  // 12/19 석스님 "오늘 끝·입구 창구는 뺌" — 입구·창구 띠와 '오늘 끝' 진열장은 만들지 않음(점검 ② ⑤)
  const mb = el('div', 'mbox', null, '<span>📮</span><b></b>'); mb.id = 'mbox'; mb.hidden = true; mb.dataset.textfit = 'off'; map.append(mb);
  mb.addEventListener('click', e => { e.stopPropagation(); const L = REAL().filter(needsMe); toast(L.length ? '석스님 손 필요: ' + L.map(c => `${nmOf(c)} — ${c.st.waiting_on || c.st.task}`).join(' · ') : '석스님 손이 필요한 일은 없습니다'); });
}
// 방을 누르면 그 방 문을 열고 들여다보듯 가까이(다시 누르면 그 방 자세히), 빈 곳·✕는 전체로
let zoomed = null;
function zoomTo(id) {
  if (id && zoomed === id) return;
  zoomed = id; map.classList.toggle('zoom', !!id);
  if (id) {
    const [x0, y0, x1, y1] = RM[id].box, w = x1 - x0, h = y1 - y0, cw = Math.max(w * 1.25, 300), ch = Math.max(h * 1.25, 220);
    VIEW = { x: (x0 + x1) / 2 - cw / 2, y: (y0 + y1) / 2 - ch / 2, w: cw, h: ch };
    if (!$('#zoomx')) { const b = el('button', 'zoomx', null, '← 집 전체'); b.id = 'zoomx'; b.type = 'button'; b.addEventListener('click', e => { e.stopPropagation(); zoomed = null; VIEW = VIEW0; map.classList.remove('zoom'); b.remove(); fit(); }); $('#mapbox').append(b); }
  } else { VIEW = VIEW0; $('#zoomx')?.remove(); }
  fit();
}
function fit() {
  const b = $('#mapbox'), V = VIEW, s = Math.min(b.clientWidth / V.w, b.clientHeight / V.h);
  map.style.transform = `translate(${(b.clientWidth - V.w * s) / 2 - V.x * s}px,${(b.clientHeight - V.h * s) / 2 - V.y * s}px) scale(${s})`;
  map.style.setProperty('--zs', (1 / s).toFixed(3));   // 이름표는 확대해도 화면에서 같은 크기
  b.style.setProperty('--hz', Math.round((b.clientHeight - V.h * s) / 2 - V.y * s + 104 * s) + 'px');   // 12/19 바깥 풍경: 지평선은 건물 윗변(y≈115) 바로 위 — 확대하면 위로 밀려 하늘이 사라짐
  renderCards();
}
function hov(id, on) {
  RM[id]?.el?.classList.toggle('hov', on);
  document.querySelector(`.rc[data-room="${id}"]`)?.classList.toggle('hov', on);
}

/* ---------- 캐릭터 ---------- */
const SZ = 44;   // 아파트 그림 속 의자·소파 크기에 맞춤
const FR = { walk: [0, 1, 2, 3], run: [4, 5], idle: [6], type: [8, 9], sleep: [10], wave: [11] };
// 12/18 석스님 "마스코트 느낌으로 다채로운 동작 … 일에 맞게" — 둘째 아틀라스 img/ch/<캐릭터>-b.webp(같은 칸 160px)
const FR2 = { draw: [0, 1], read: [2, 3], talk: [4, 5], check: [6, 7], joy: [8, 9], think: [10, 11] };
// 12/18 석스님 "모션이 훨씬 더 다양하고 많으면" — 셋째 아틀라스 img/ch/<캐릭터>-c.webp: 0~1 노래 2~3 촬영 4 수업 5 채점 6~7 코코아 8 서류 나르기 9 상자 나르기 10 기지개 11 춤
const FR3 = { sing: [0, 1], film: [2, 3], teach: [4], grade: [5], cocoa: [6, 7], papers: [8], carry: [9], stretch: [10], dance: [11] };
// 12/19 석스님 "다리도 팔도 움직여야지" — 넷째 아틀라스 img/ch/<캐릭터>-w.webp: 0~7 걷기 한 바퀴(팔다리 엇갈림), 8~11 뛰기(오른쪽 보기)
const FRW = { walk: [0, 1, 2, 3, 4, 5, 6, 7], run: [8, 9, 10, 11] };
const FPS = { walk: 8, run: 11, type: 3, draw: 2, read: 1, talk: 3, check: 1.5, joy: 4, think: 1, sing: 2.5, film: 1, cocoa: 0.7 };
// 12/19 석스님 20:44 "힉스필드에서 제대로 다양한 동작 그림 받아서" — 일곱째 아틀라스 img/ch/<캐릭터>-m.webp(같은 규격, 받아 보고 있으면 씀)
// 0~1 문 열기 2~3 편지 건네기 4~5 편지 받기 6~7 편지 분류(칸에 꽂기) 8 서류 넘기기 9 하품 10 서서 끄덕 11 가리키며 발표
const FRM = { open: [0, 1], give: [2, 3], take: [4, 5], sort: [6, 7], flip: [8], yawn: [9], nod: [10], point: [11] };
const FRM_FB = { open: 'wave', give: 'papers', take: 'papers', sort: 'check', flip: 'read', yawn: 'stretch', nod: 'talk', point: 'teach' };   // -m이 없는 캐릭터는 비슷한 옛 동작으로
const MSET = new Set();   // -m 아틀라스가 실제로 있는 캐릭터
Object.assign(FPS, { open: 2, give: 2, take: 2, sort: 2.5, yawn: 1, nod: 2, point: 1.5 });
const mPose = (c, p) => FRM[p] && !MSET.has(c.m.sprite) ? FRM_FB[p] : p;
const sheetOf = p => FRM[p] ? 7 : FRW[p] ? 4 : FR3[p] ? 3 : FR2[p] ? 2 : 1;
// 12/19 석스님 "의자를 빼서 정확히 앉고 앞 친구를 쳐다보고, 소파에선 TV 쪽을" — 다섯째 아틀라스 img/ch/<캐릭터>-i.webp(사선 위에서 본 앉은 모습)
// 0~1 뒷모습 타자 2~3 뒷모습 말하기 4 뒷모습 가만히(TV·화면 보기) 5 뒷모습 쓰기 6 앉는 중(뒤) 7 앉는 중(앞) 8~9 앞모습 말하기 10 끄덕 11 소파 머그
// 뒷모습은 왼쪽 위(북서)를, 앞모습은 왼쪽 아래를 본다 → 자리 방향 끝에 R이 붙으면 좌우를 뒤집는다
const ISIT = new Set(['courier', 'claude_a', 'duet_b', 'claude_b', 'astra', 'gemini', 'muse', 'pickle', 'grok', 'dot', 'vooy']);
const SIT_B = { type: [0, 1], talk: [2, 3], idle: [4], think: [4], read: [4], check: [5], draw: [5], grade: [5], sing: [2, 3], film: [4], teach: [2, 3], joy: [2, 3], sleep: [4] };
const SIT_F = { talk: [8, 9], teach: [8, 9], joy: [8, 9], sing: [8, 9], idle: [11], cocoa: [11], think: [10], check: [10], read: [10], type: [8, 10], draw: [10], grade: [10], film: [10], sleep: [10] };
const SIT_P = { type: [8], talk: [9, 10], teach: [9, 10], joy: [9, 10], sing: [9, 10], idle: [10], cocoa: [10], think: [10], read: [10], sleep: [10], check: [11], draw: [11], grade: [11], film: [10] };   // -d 8 타자 9 말하기 10 가만히 11 쓰기(오른쪽 보기)
const SIT_FPS = { type: 3, talk: 2.5, teach: 2.5, sing: 2.5, joy: 3, type_f: 1 };
const PULL = { B: [0, 13], BR: [0, 13], F: [0, -11], FR: [-12, -4], P: [-13, 0], PR: [13, 0] };   // 의자를 빼는 쪽(탁자 반대쪽)으로 한 걸음
// 12/19 석스님 "발이 움직여야지 — 부족한 그림은 힉스필드로": 여섯째 아틀라스 img/ch/<캐릭터>-d.webp
// 0~3 앞으로 걸어옴(아래로) 4~7 뒤로 걸어감(위로) 8~11 옆모습 앉기(타자·말·가만·쓰기, 오른쪽 보기)
const DWALK = new Set();   // -d 아틀라스가 실제로 있는 캐릭터(받아 보고 채움)
const sheetUrl = (m, n) => n === 7 ? `img/ch/${m.sprite}-m.webp` : n === 6 ? `img/ch/${m.sprite}-d.webp` : n === 5 ? `img/ch/${m.sprite}-i.webp` : n === 4 ? `img/ch/${m.sprite}-w.webp` : n === 3 ? `img/ch/${m.sprite}-c.webp` : n === 2 ? `img/ch/${m.sprite}-b.webp` : `img/ch/${m.sprite}.webp`;
const spriteUrl = m => `img/ch/${m.sprite}.webp`;
const sprite2Url = m => `img/ch/${m.sprite}-b.webp`;
const REVIEW = /검수|검토|점검|확인|리뷰|review|시각|판정/i;
function poseOf(c, st) {   // 일의 종류·상태 → 동작
  const s = st.state || 'off', t = String(st.task || '');
  if (s === 'sleep') return 'sleep';
  if (s === 'wait') return 'think';
  if (s === 'meet') return 'talk';
  if (s === 'deliver') return 'carry';
  if (s === 'rest') return /^방금 끝냄|^끝냄/.test(t) && (!st.since || Date.now() - new Date(st.since) < 15 * 60000) ? 'joy' : 'idle';
  if (s !== 'work') return 'idle';
  if (REVIEW.test(t)) return 'check';
  if (st.kind === 'media') return /영상|쇼츠|촬영|뮤비|video|film/i.test(t) ? 'film' : 'sing';
  if (st.kind === 'post' || st.kind === 'broadcast') return /전달|넘김|배달|보냄|보내/.test(t) ? 'papers' : 'check';   // 우편실: 분류대에서 편지 가려 읽기(12/19 — 상자 나르기는 배달원)
  if (st.kind === 'school') return /채점|평가|시험|출제|생기부|세특|성적/.test(t) ? 'grade' : 'teach';
  const k = { art: 'draw', research: 'read', archive: 'read', meet: 'talk', lead: 'talk', deliver: 'carry' }[st.kind];
  if (k) return k;
  // 12/19 석스님 "다양한 상황을 모두 고려해서 다채로운 동작" — 종류가 코드·글이어도 할 일 글을 보고 고름
  for (const [re, p] of TASK_POSE) if (re.test(t)) return p;
  return 'type';
}
const TASK_POSE = [[/그림|표지|일러|디자인|스케치|캐릭터 ?시트/, 'draw'], [/노래|작곡|가사|음악|수노/, 'sing'], [/영상|촬영|쇼츠|편집/, 'film'],
  [/발표|설명|보고회|브리핑|수업/, 'teach'], [/채점|평가|성적/, 'grade'], [/읽기|읽고|리포트|논문|녹취|자료 ?찾|요약/, 'read'], [/회의|협의|상의|토론/, 'talk'], [/기획|구상|아이디어|설계|고민/, 'think']];
// 일하는 중 섞는 짝 동작(서 있을 때 12~24초마다 3초) — 앉은 자리는 drawSit의 타자→생각→메모 순환이 맡음
const WORK_MIX = { type: ['think', 'yawn', 'stretch'], read: ['flip', 'think', 'nod'], draw: ['think', 'joy', 'cocoa'], check: ['think', 'flip', 'sort'], talk: ['nod', 'point', 'joy'],
  sing: ['dance', 'joy'], film: ['check', 'talk'], teach: ['point', 'nod', 'talk'], grade: ['check', 'think', 'cocoa'], think: ['read', 'stretch', 'cocoa'], papers: ['sort', 'flip'], };
const IDLE_FUN = ['wave', 'read', 'talk', 'joy', 'cocoa', 'stretch', 'dance', 'sing', 'think', 'papers', 'yawn', 'nod', 'flip'];
const hueCss = m => m.hue ? `filter:hue-rotate(${m.hue}deg);` : '';
const av = (m, cls = 'av') => `<span class="${cls}" style="background-image:url(${spriteUrl(m)});${hueCss(m)}"></span>`;
function makeChar(m) {
  const d = el('div', 'ch'), sp = el('div', 'sp'), tag = el('div', 'tag', null, esc(m.name)), zz = el('div', 'zz', null, 'z'), bub = el('div', 'bub'), hand = el('div', 'hand'); bub.dataset.textfit = 'off'; hand.dataset.textfit = 'off';
  for (const n of (ISIT.has(m.sprite) ? [2, 3, 4, 5] : [2, 3, 4])) new Image().src = sheetUrl(m, n);
  if (!MSET.has(m.sprite)) { const im = new Image(); im.onload = () => MSET.add(m.sprite); im.src = sheetUrl(m, 7); }
  if (ISIT.has(m.sprite) && !DWALK.has(m.sprite)) { const im = new Image(); im.onload = () => DWALK.add(m.sprite); im.src = sheetUrl(m, 6); }   // 동작 바꿀 때 깜빡이지 않게 미리 받음
  sp.style.backgroundImage = `url(${spriteUrl(m)})`; if (m.hue) sp.style.filter = `hue-rotate(${m.hue}deg)`;
  d.append(bub, sp, tag, zz, hand); d.hidden = true; map.append(d);
  const c = { m, el: d, sp, bub, hand, say: 0, x: GATE.x, y: GATE.y, dir: 1, pose: 'idle', t: Math.random() * 3, path: [], room: null, seat: null, blink: 2 + Math.random() * 4, st: { state: 'off' }, dest: null };
  d.addEventListener('click', e => { e.stopPropagation(); if (c.room) openMon(c.room, m.id); });
  chars[m.id] = c; return c;
}
function drawSit(c) {   // 자리에 앉은 모습: 자리 방향(face)에 맞는 뒷모습·앞모습, R이면 뒤집기
  c.el.classList.add('seat');
  const f = c.face, side = f[0] === 'P' && DWALK.has(c.m.sprite), back = f[0] === 'B';
  // 옆자리: -d가 있으면 옆모습(P 그대로·PR 뒤집기), 없으면 예전처럼 앞모습(P→FR 뒤집기, PR→F)
  const fl = f[0] === 'P' ? (side ? f === 'PR' : f === 'P') : f.length > 1 && f.endsWith('R');
  let k;
  if (side) {
    const pose = c.pose;
    let fr = SIT_P[pose] || [10];
    if (c.sitT > 0) fr = [10];
    else if (pose === 'type' || pose === 'check' || pose === 'draw' || pose === 'grade' || pose === 'read') {
      const cyc = (c.t + (c.m.id.charCodeAt(0) % 7) * 1.7) % 14;
      fr = cyc < 7 ? [8] : cyc < 9 ? [10] : cyc < 11 ? [11] : cyc < 12 ? [9] : [8];
    } else if (pose === 'idle' && c.fun === 'talk') fr = [9, 10];
    k = fr.length > 1 ? fr[Math.floor(c.t * 2.5) % fr.length] : fr[0];
  } else if (c.sitT > 0) k = back ? 6 : 7;
  else {
    const pose = c.pose;
    let fr = (back ? SIT_B : SIT_F)[pose] || (back ? [4] : [10]), fps = SIT_FPS[pose] || 2;
    // 12/19 석스님 "개발실에 들어가 있는 애들도 뭔가 액션은" — 일하는 동안 타자 → 화면 보며 생각 → 메모 → 다시 타자, 앞모습은 말하기·끄덕·커피
    if (pose === 'type' || pose === 'check' || pose === 'draw' || pose === 'grade' || pose === 'read') {
      const cyc = (c.t + (c.m.id.charCodeAt(0) % 7) * 1.7) % 14;
      if (back) fr = cyc < 7 ? [0, 1] : cyc < 9 ? [4] : cyc < 11 ? [5] : cyc < 12 ? [2, 3] : [0, 1];
      else fr = cyc < 5 ? [8, 9] : cyc < 8 ? [10] : cyc < 10 ? [11] : [8, 10];
      fps = 3;
    }
    k = fr.length > 1 ? fr[Math.floor(c.t * fps) % fr.length] : fr[0];
    if (!back && pose === 'idle' && c.fun === 'talk') k = 8 + (Math.floor(c.t * 2.5) % 2);   // 소파 옆 친구와 수다
  }
  const sh = side ? 6 : 5;
  if (c.sheet !== sh) { c.sheet = sh; c.sp.style.backgroundImage = `url(${sheetUrl(c.m, sh)})`; }
  c.sp.style.backgroundPosition = `${-k * SZ}px 0`;
  const breathe = c.sitT > 0 ? 0 : (side ? k === 8 : k === 0 || k === 1) ? -Math.abs(Math.sin(c.t * 9)) * 0.8 : Math.sin(c.t * 1.6) * 0.6;
  c.sp.style.transform = (fl ? 'scaleX(-1)' : '');
  const cut = c.sitT > 0 ? 0 : c.dest?.cut;   // 책상 뒤에 앉으면 책상 윗면 선 아래 몸은 책상에 가려짐
  c.sp.style.clipPath = cut ? `inset(0 0 ${Math.max(0, c.y - cut)}px 0)` : '';
  c.sp.style.filter = c.m.hue ? `hue-rotate(${c.m.hue}deg)` : '';
  const slide = c.sitT > 0 ? (c.standing ? 1 - c.sitT / 0.35 : c.sitT / 0.45) : 0, P = c.pull || PULL[f] || [0, 0];   // 의자 뺀 자리 → 의자 위로 스르륵
  c.el.style.transform = `translate(${c.x + P[0] * slide - SZ / 2}px,${c.y + P[1] * slide - SZ + breathe}px)`;
  c.el.style.zIndex = Math.round(c.y);
}
const seated = c => !c.path.length && c.face && c.face !== 'S' && c.room && c.seat && ISIT.has(c.m.sprite) && c.pose !== 'carry';
function draw(c) {
  if (seated(c) || c.sitT > 0 && c.face) return drawSit(c);
  c.el.classList.remove('seat'); if (c.sp.style.clipPath) c.sp.style.clipPath = '';
  const pose = mPose(c, c.fun || c.pose), vert = c.path.length && (pose === 'walk' || pose === 'run') && c.wdir !== 's' && DWALK.has(c.m.sprite);
  const sh = vert ? 6 : sheetOf(pose);
  const fr = vert ? (c.wdir === 'f' ? [0, 1, 2, 3] : [4, 5, 6, 7]) : FRM[pose] || FRW[pose] || FR3[pose] || FR2[pose] || FR[pose] || FR.idle;
  let k = fr[0];
  if (fr.length > 1) k = fr[Math.floor(c.t * (vert ? (pose === 'run' ? 9 : 6) : FPS[pose] || 6)) % fr.length];
  if (pose === 'idle' && c.blink < 0.14) k = 7;
  if (c.sheet !== sh) { c.sheet = sh; c.sp.style.backgroundImage = `url(${sheetUrl(c.m, sh)})`; }
  c.sp.style.backgroundPosition = `${-k * SZ}px 0`;
  const flip = vert ? false : pose === 'dance' ? Math.sin(c.t * 5) < 0 : c.dir < 0 && c.pose !== 'sleep';
  const lean = pose === 'run' ? 6 : pose === 'walk' ? Math.sin(c.t * Math.PI * 2.5) * 2.5 : 0;   // 걸을 때 살짝 흔들, 뛸 때 앞으로 기울임
  c.sp.style.transform = (flip ? 'scaleX(-1) ' : '') + (lean ? `rotate(${lean.toFixed(1)}deg)` : '');
  let bob = c.pose === 'sleep' ? Math.sin(c.t * 2) : pose === 'joy' || pose === 'dance' ? -Math.abs(Math.sin(c.t * 7)) * 7
    : pose === 'walk' ? -Math.abs(Math.sin(c.t * Math.PI * 2.5)) * 3 : pose === 'run' ? -Math.abs(Math.sin(c.t * Math.PI * 3)) * 6
    : (pose === 'carry' || pose === 'papers') ? -Math.abs(Math.sin(c.t * 9)) * 4 : (pose === 'teach' || pose === 'grade' || pose === 'stretch') ? Math.sin(c.t * 2.4) * 1.5 : 0;
  if (c.m.sprite === 'dot' && c.pose !== 'sleep') {   // 12/19 석스님 "dot는 별로 움직임이 없는데" — 로봇은 떠서 둥실·빙글·고개 갸웃
    const t = c.t, hop = pose === 'walk' || pose === 'run';
    bob = (hop ? bob : 0) - 10 + Math.sin(t * 2.2) * 7 + Math.sin(t * 5.3) * 1.5;   // 늘 바닥에서 떠 있고 크게 오르내림
    const spin = Math.sin(t * 0.9) * 9 + (hop ? (pose === 'run' ? 10 : 5) : 0) + (Math.sin(t * 0.37) > 0.93 ? Math.sin(t * 9) * 14 : 0);   // 가끔 고개를 갸웃
    const sq = 1 + Math.sin(t * 4.4) * 0.04;
    c.sp.style.transform = (flip ? 'scaleX(-1) ' : '') + `rotate(${spin.toFixed(1)}deg) scale(${(2 - sq).toFixed(3)},${sq.toFixed(3)})`;
    c.sp.style.filter = `drop-shadow(0 0 ${(4 + Math.sin(t * 3) * 3).toFixed(1)}px #5fd8ffaa)`;   // 몸에서 푸른빛이 숨 쉬듯
  }
  c.el.style.transform = `translate(${c.x - SZ / 2}px,${c.y - SZ + bob}px)`;
  c.el.style.zIndex = Math.round(c.y);
}
/* 길: 자리 → 방 문 → 복도 마디 → … → 목적 방 문 → 자리 (벽을 뚫지 않게 정해 둔 마디로만 걷는다) */
function nodePath(a, b) {   // 마디 사이 가장 짧은 길(마디 6개라 단순 BFS)
  if (a === b) return [a];
  const prev = { [a]: null }, q = [a];
  while (q.length) { const n = q.shift(); for (const [u, v] of EDGES) for (const [p, w] of [[u, v], [v, u]]) if (p === n && !(w in prev)) { prev[w] = n; q.push(w); } }
  const out = []; for (let n = b; n; n = prev[n]) out.unshift(n); return out;
}
// 12/19 길 고침(wallcheck): 방마다 '안쪽 점'(inn, 안→밖 순서)을 거쳐 문으로 — 나갈 땐 [inn…, door], 들어갈 땐 거꾸로
function exitPts(room) { const r = RM[room]; return r?.door ? [...(r.inn || []), r.door] : []; }
// 거실 소파는 등받이를 넘지 않게 소파 앞(탁자 사이) → 오른쪽 끝 → 소파 뒤 길로
const SOFA = (x, y) => y > 545;   // 12/19 소파 아래쪽(오른쪽 서 있는 자리 포함)은 모두 소파 오른쪽 끝을 돌아서
const sofaWay = (x, y) => [[x, 581], [668, 581], [668, 524]];
function walkRoute(c, d, hid) {   // 격자 길: 지금 자리(앉아 있으면 의자 뺀 자리) → 목적 자리(의자 뺀 자리 → 의자)
  const sitP = seated(c) ? (c.pull || PULL[c.face] || [0, 0]) : [0, 0];
  let s = [c.x + sitP[0], c.y + sitP[1]];
  const pts = [];
  if (hid) { c.x = WDOOR.gate.out[0]; c.y = WDOOR.gate.out[1]; s = WDOOR.gate.in; pts.push(WDOOR.gate.in); }   // 현관 문턱 밖에서 나타나 걸어 들어옴
  if (d.room) {
    const P = d.face && d.face !== 'S' ? (d.pull || PULL[d.face]) : null, ap = P ? [d.x + P[0], d.y + P[1]] : [d.x, d.y];
    pts.push(...WALK.path(WG, s, ap)); if (P) pts.push([d.x, d.y]);
  } else if (d.merge) pts.push(...WALK.path(WG, s, [d.x, d.y]));   // 분신: 본체 곁으로 걸어가 합쳐짐
  else pts.push(...WALK.path(WG, s, WDOOR.gate.in), WDOOR.gate.out);   // 현관 문턱까지 걸어 나감
  return pts;
}
function route(c, toRoom, sx, sy) {
  const from = c.room && RM[c.room] ? RM[c.room] : null;
  const pts = [];
  let start = from ? from.at : 'RM';
  if (from) { if (from.id === 'lounge' && SOFA(c.x, c.y)) pts.push(...sofaWay(c.x, c.y)); pts.push(...exitPts(from.id)); }
  else pts.push([GATE.x - 30, GATE.y + 10], RM.waitroom.door);   // 현관으로 들어옴
  const endRoom = toRoom && RM[toRoom] ? RM[toRoom] : null;
  const end = endRoom ? endRoom.at : 'RM';
  for (const n of nodePath(start, end)) pts.push(NODES[n]);
  if (endRoom) { pts.push(...exitPts(endRoom.id).reverse()); if (endRoom.id === 'lounge' && SOFA(sx, sy)) pts.push(...sofaWay(sx, sy).reverse()); pts.push([sx, sy]); }
  else pts.push(RM.waitroom.door, [GATE.x, GATE.y]);   // 현관으로 나감
  return pts;
}
function tickChar(c, dt) {
  c.t += dt; c.blink -= dt; if (c.blink < -0.1) c.blink = 2.5 + Math.random() * 4;
  if (c.say > 0 && (c.say -= dt) <= 0) c.bub.textContent = '';
  if (c.wave > 0) { c.wave -= dt; c.pose = 'wave'; draw(c); return; }
  if (c.holdT > 0) { c.holdT -= dt; c.pose = c.holdT > .6 ? 'take' : 'nod'; if (c.holdT <= 0 && c.after) { const a = c.after; c.after = null; c.pose = 'papers'; go(c, a); } draw(c); return; }
  if (c.sitT > 0) { c.sitT -= dt; if (c.standing && c.sitT <= 0) { const P = c.pull || PULL[c.face] || [0, 0]; c.pull = null; c.x += P[0]; c.y += P[1]; c.standing = false; c.face = null; } draw(c); return; }   // 앉는 중·일어나는 중
  if (!c.path.length && c.room && c.pose !== 'idle' && WORK_MIX[c.pose] && !seated(c) && c.st.state === 'work') {   // 일하는 중 짝 동작 섞기
    c.mixT = (c.mixT ?? 6 + Math.random() * 14) - dt;
    if (c.fun) { if (c.mixT < -3) { c.fun = null; c.mixT = 12 + Math.random() * 12; } }
    else if (c.mixT < 0) { const a = WORK_MIX[c.pose]; c.fun = a[(c.mixN = ((c.mixN || 0) + 1)) % a.length]; }
  } else if (!c.path.length && c.pose === 'idle' && c.room) {   // 쉬는 동안 가끔 손 흔들기·책 읽기·수다·폴짝(마스코트 느낌)
    c.funT = (c.funT ?? 5 + Math.random() * 12) - dt;
    if (c.fun) { if (c.funT < -2.6) { c.fun = null; c.funT = 8 + Math.random() * 14; } }
    else if (c.funT < 0) { let f; do f = IDLE_FUN[Math.floor(Math.random() * IDLE_FUN.length)]; while ((c.lastFun || []).includes(f)); c.lastFun = [f, ...(c.lastFun || [])].slice(0, 2); c.fun = seated(c) ? (Math.random() < .5 ? 'talk' : null) : f; }
    if (seated(c) && c.fun && c.fun !== 'talk') c.fun = null;
  } else c.fun = null;
  const p = c.path[0];
  if (p) {
    const sp = (c.run ? 130 : 62) * dt, dx = p[0] - c.x, dy = p[1] - c.y, d = Math.hypot(dx, dy);
    c.pose = c.run ? 'run' : 'walk';   // 12/19 석스님 "발이 움직여야지" — 들고 가도 걷기 칸으로
    if (Math.abs(dx) > 0.5) c.dir = Math.sign(dx);
    c.wdir = Math.abs(dy) > Math.abs(dx) * 0.9 ? (dy > 0 ? 'f' : 'b') : 's';   // 위아래로 걸으면 앞·뒷모습, 옆으로 걸으면 옆모습
    if (d <= sp) { c.x = p[0]; c.y = p[1]; c.path.shift(); if (!c.path.length) arrive(c); }
    else { c.x += dx / d * sp; c.y += dy / d * sp; }
  }
  draw(c);
}
function arrive(c) {
  const d = c.dest; c.run = false; c.carry = null;
  if (!d) return;
  if (!d.room) { c.room = null; if (c.pending) { const p = c.pending; c.pending = null; go(c, p); return; } bye(c); return; }
  c.room = d.room; c.pose = d.pose; c.dir = d.dir || 1; c.face = d.face; c.pull = d.pull || null;
  if (d.pickup && !c.pending) { c.holdT = 1.6; c.after = d.after; c.pose = 'papers'; return; }   // 분류대에서 편지 받기
  if (seated(c)) { c.sitT = 0.45; c.standing = false; }   // 의자를 빼고 앉음
  if (c.pending) { const p = c.pending; c.pending = null; go(c, p); }
}
function bye(c) {   // 문턱(또는 본체 곁)에 닿은 뒤에만 스르륵 사라짐 — 벽·문 한가운데서 지우지 않음
  const k = c.byeK = (c.byeK || 0) + 1; c.el.classList.add('bye');
  setTimeout(() => { if (c.byeK !== k) return; c.el.hidden = true; c.el.classList.remove('bye'); }, 520);
}
function go(c, d) {
  if (c.holdT > 0) { c.holdT = 0; c.after = null; }   // 편지 받던 중 상태가 바뀌면 바로 새 길로
  if (c.path.length) { c.pending = d; return; }
  if (seated(c) && !(d.room === c.room && d.x === c.dest?.x && d.y === c.dest?.y)) { c.standing = true; c.sitT = 0.35; }   // 일어나서 의자를 밀고 나감
  c.dest = d;
  const P = d.face && d.face !== 'S' ? (d.pull || PULL[d.face]) : null;   // 자리마다 따로 정한 의자 빼기(seat[6]) 먼저
  c.byeK = (c.byeK || 0) + 1; c.el.classList.remove('bye');
  if (WG && !(!d.room && !c.room && c.el.hidden)) { const wasHidden = c.el.hidden; c.el.hidden = false; c.path = walkRoute(c, d, wasHidden); if (wasHidden) draw(c); c.run = !!d.run && c.room !== d.room; c.room = null; if (!c.standing) c.face = null; return; }
  if (d.room && c.room === d.room) { c.path = P ? [[d.x + P[0], d.y + P[1]], [d.x, d.y]] : [[d.x, d.y]]; if (d.room === 'lounge' && SOFA(c.x, c.y) !== SOFA(d.x, d.y)) c.path.unshift(...(SOFA(c.x, c.y) ? sofaWay(c.x, c.y) : sofaWay(d.x, d.y).reverse())); c.run = false; if (!c.standing) c.face = null; return; }
  if (!d.room && !c.room && c.el.hidden) return;
  c.el.hidden = false;
  c.path = route(c, d.room, d.x, d.y); c.run = !!d.run;
  if (P && d.room) c.path.splice(c.path.length - 1, 0, [d.x + P[0], d.y + P[1]]);   // 의자 뒤에서 멈췄다가 앉음
  c.room = null; if (!c.standing) c.face = null;
}
function seatIn(room, id, want) {
  const r = RM[room];
  const pos = i => ({ k: room + ':' + i, x: r.seats[i][0], y: r.seats[i][1], face: r.seats[i][2] || 'S', kind: r.seats[i][3] || '', dir: r.seats[i][4], cut: r.seats[i][5], pull: r.seats[i][6] });
  if (want) {   // 일에 맞는 자리(피아노·편집 책상·카메라 앞·마이크)가 비어 있으면 그 자리로 옮김
    const i = r.seats.findIndex(x => x[3] === want);
    if (i >= 0 && (!seatUse[room + ':' + i] || seatUse[room + ':' + i] === id)) { for (const k in seatUse) if (seatUse[k] === id) delete seatUse[k]; seatUse[room + ':' + i] = id; return pos(i); }
  }
  for (let i = 0; i < r.seats.length; i++) if (seatUse[room + ':' + i] === id) return pos(i);
  for (let i = 0; i < r.seats.length; i++) if (!seatUse[room + ':' + i]) { seatUse[room + ':' + i] = id; return pos(i); }
  // 12/19 석스님 "우편함에 있는 애들이 공중에 둥둥" — 자리가 다 차면 상자 아무 데나(책상·벽 위)가 아니라 그림에서 잰 빈 바닥 칸(floor)에만 섬
  const fs = floorSlots(room);
  for (let i = 0; i < fs.length; i++) if (seatUse[room + ':f' + i] === id) return { k: room + ':f' + i, x: fs[i][0], y: fs[i][1], face: 'S' };
  for (let i = 0; i < fs.length; i++) if (!seatUse[room + ':f' + i]) { seatUse[room + ':f' + i] = id; return { k: room + ':f' + i, x: fs[i][0], y: fs[i][1], face: 'S' }; }
  const q = queueSlots(room), n = Object.keys(seatUse).filter(k => k.startsWith(room + ':q')).length, j = Math.min(n, q.length - 1);   // 그래도 꽉 차면 문 밖 복도에 줄을 섬
  if (!seatUse[room + ':q' + j]) seatUse[room + ':q' + j] = id;
  return { k: room + ':q' + j, x: q[j][0], y: q[j][1], face: 'S' };
}
const FLOOR_GAP = 18, SEAT_GAP = 14;
const _fs = {};
function floorSlots(room) {   // 빈 바닥 칸 → 서는 점(발끝) 목록, 자리와 겹치지 않게
  if (_fs[room]) return _fs[room];
  const r = RM[room], out = [];
  for (const [x0, y0, x1, y1] of r.floor || []) for (let y = y1; y >= y0; y -= FLOOR_GAP) for (let x = x0 + 4; x <= x1 - 4; x += FLOOR_GAP)
    if (!r.seats.some(s => Math.hypot(s[0] - x, s[1] - y) < SEAT_GAP) && !out.some(o => Math.hypot(o[0] - x, o[1] - y) < FLOOR_GAP - 2)) out.push([x, y]);
  return (_fs[room] = out);
}
function queueSlots(room) {   // 방 문 밖 복도(마디 at) 둘레에 줄 — 거실은 문이 없어 거실 바닥
  const r = RM[room], [ax, ay] = NODES[r.at] || [776, 456];
  return [0, 1, 2, 3, 4, 5].map(i => [ax + (i % 2 ? 10 : -6), ay + 14 + i * 12]);
}
const roomMid = id => { const b = RM[id].box; return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]; };
// 12/19 석스님 "여러 명일 거면 회의실로, 대장실은 혼자 뭔가 결정할 때만" — 대장실 일인데 분신이 있거나(동시 세션) 분신 자신이면 회의실
function roomOf(c, st) {
  const r = roomOf0(c, st);
  if (r !== 'lead') return r;
  const many = c.m.clone || (st.also || []).some(a => a.why !== '통로 멈춤' && a.state !== 'rest')
    || (st.state === 'work' && Object.values(chars).some(o => o !== c && o.dest?.room === 'lead' && o.st.state === 'work'));   // 이미 누가 대장실에서 결정 중이면 회의실로
  return many ? 'meet' : r;
}
const GATHER = /결과 ?(줍|모으|모음|모아|취합|수합)|줍기|취합|수합|동료 ?결과|결과 ?종합|교차 ?확인/;
function roomOf0(c, st) {
  const s = st.state || 'off';
  if (s === 'off') return null;
  if (s === 'work' && GATHER.test((st.task || '') + ' ' + (st.project || ''))) return 'meet';   // 동료 결과 모으기(줍기·취합)는 여럿 일 — 회의실(12/19 점검 ② ④)
  if (s === 'work' && /협의체/.test((st.task || '') + ' ' + (st.project || ''))) return 'meet';   // 12/19 점검 ④: 일하는 중이라도 협의체는 회의실
  if (s === 'work' && /찾기|리포트 ?읽|조사/.test(st.task || '')) return 'research';   // 찾기·리포트 읽기·조사는 리서치실
  if (s === 'work') return st.kind === 'lead' ? 'lead' : (KROOM[st.kind] || c.m.home || 'dev');
  if (s === 'meet') return 'meet';
  if (s === 'wait') return 'waitroom';   // 12/19 석스님 — 답 기다림은 대기실
  if (s === 'deliver') return 'lounge';   // 12/19 석스님 '입구·창구 빼고' — 배달(끝낸 뒤)은 휴게실로
  if (c.m.leader) return 'lead';   // 12/18 석스님 "대장 … 쉬는중인데 대장실에 없음" — 대장은 대장실에서 대기
  return 'lounge';   // 쉬는 중·답 기다림·자는 중 — 활동 안 할 때는 휴게실
}
/* 일감이 방으로 날아들고(서류), 끝나면 그 방에서 반짝 — 12/18 석스님 "방에 뭔가가 들어오고 … 시각 효과". 12/19 "오늘 끝·입구 창구는 뺌" — 결과 상자를 창구로 보내지 않음 */
function fx(c, prev, st, room) {
  const startW = st.state === 'work' && (prev.state !== 'work' || prev.task !== st.task);
  const doneW = prev.state === 'work' && st.state !== 'work' && st.state !== 'wait';
  if (startW && RM[room]) {
    const g = giver(c, st), [x1, y1] = roomMid(room);
    if (g) { handLine(g.x, g.y - 30, x1, y1, mcol(g.m.id)); fly('doc', g.x, g.y - 30, x1, y1); }
    else { courierBring(); if (room !== 'post') c.viaPost = true; }   // 12/19 — 종이가 문을 뚫고 날아드는 대신 배달원이 우편실 북쪽 문으로
    c.carry = 'papers';
  }
  if (doneW && c.room && RM[c.room] && st.state !== 'off') burst(...roomMid(c.room), 14);
  if (doneW) c.carry = null;
}
/* 일 넘김 선(깃허브 agent-flow·hermes 아이디어): 누가 시킨 일이면 시킨 동료 자리에서 받는 방까지 빛 점선이 3초 흐른다 */
const GIVER = [[/클로드\s*A|계정\s*A|전략실|A\s*듀엣|대장/, 'ca'], [/클로드\s*B|계정\s*B|B\s*실행기|B\s*듀엣/, 'cb'], [/아스트라|GPT/i, 'astra'], [/네온|제미나이|gemini/i, 'gem'], [/그록/, 'grok'], [/뮤즈/, 'muse']];
function giver(c, st) {
  const a = String(st.asker || st.from || ''); if (!a) return null;
  const hit = GIVER.find(([re, id]) => re.test(a) && id !== c.m.id && chars[id] && !chars[id].el.hidden);
  return hit ? chars[hit[1]] : null;
}
function handLine(x0, y0, x1, y1, col) {
  const NS = 'http://www.w3.org/2000/svg', sv = document.createElementNS(NS, 'svg'), pa = document.createElementNS(NS, 'path');
  sv.setAttribute('class', 'hline'); sv.setAttribute('width', MW); sv.setAttribute('height', MH);
  const mx = (x0 + x1) / 2, my = Math.min(y0, y1) - 60;
  pa.setAttribute('d', `M${x0},${y0} Q${mx},${my} ${x1},${y1}`); pa.setAttribute('stroke', col);
  sv.append(pa); map.append(sv); setTimeout(() => sv.classList.add('out'), 2600); setTimeout(() => sv.remove(), 3300);
}
function fly(kind, x0, y0, x1, y1) {
  const f = el('div', 'fly ' + kind, { left: x0 + 'px', top: y0 + 'px' });
  map.append(f);
  requestAnimationFrame(() => requestAnimationFrame(() => { f.style.left = x1 + 'px'; f.style.top = y1 + 'px'; f.classList.add('go'); }));
  setTimeout(() => { f.classList.add('land'); }, 1500);
  setTimeout(() => f.remove(), 2300);
}
/* 12/19 석스님 20:44 "1층 주택 … 우편함 북쪽으로 문을 하나 내서 배달원이 편지 가지고 들어와" — 우편실 북쪽 바깥문 + 배달원
   바깥 편지(시킨 동료가 없는 일감)는 배달원이 북쪽 문을 열고 들어와 분류대에 놓고 → 받을 친구가 우편실에 들러 받아 자기 방으로 간다.
   문은 그림(whole.webp)에 닫힌 채 그려 두고, 열릴 때만 .ndoor 층(바깥빛 + 젖혀진 문짝)이 덮는다. */
const NDOOR = { x0: 586, y0: 170, x1: 620, y1: 243, at: [603, 252], out: [603, 238] };
const POST_DESK = [652, 258];   // 분류대(책상) 앞 — 배달원이 편지를 놓는 자리
const POST_PICK = [[700, 262], [722, 262], [676, 263]];   // 받을 친구가 편지를 받는 자리(돌려 씀)
let courier = null, ndoorEl = null, cq = 0, pickN = 0;
function ndoor(open) { ndoorEl?.classList.toggle('open', !!open); }
function courierInit() {
  ndoorEl = el('div', 'ndoor', { left: NDOOR.x0 + 'px', top: NDOOR.y0 + 'px', width: NDOOR.x1 - NDOOR.x0 + 'px', height: NDOOR.y1 - NDOOR.y0 + 'px' }); map.append(ndoorEl);
  const m = { id: 'courier', name: '배달원', sprite: 'courier' };
  const probe = new Image(); probe.onerror = () => { m.sprite = 'new_peach'; m.hue = 205; if (courier) { courier.sheet = 0; } };   // 배달원 그림이 아직 없으면 남는 캐릭터에 색만 바꿔 대신
  probe.src = `img/ch/courier.webp`;
  courier = makeChar(m); delete chars.courier;   // 명부·칸·세기에 넣지 않음
  courier.el.classList.add('courier'); courier.el.hidden = true; courier.job = null;
}
function courierBring() {   // 편지 한 통 배달(이미 오는 중이면 줄을 세움, 최대 3)
  if (!courier) return;
  if (courier.job) { cq = Math.min(3, cq + 1); return; }
  const c = courier; c.job = 'open'; c.jt = 0.5; ndoor(true);
  c.x = NDOOR.out[0]; c.y = NDOOR.out[1]; c.dir = 1; c.pose = 'open'; c.path = []; c.el.hidden = false; c.wdir = 'f';
}
function courierTick(dt) {
  const c = courier; if (!c || !c.job) return;
  c.t += dt; c.blink -= dt; if (c.blink < -0.1) c.blink = 3 + Math.random() * 4;
  if (c.jt > 0) c.jt -= dt;
  const walk = pts => { c.path = pts; };
  if (c.path.length) {   // 걷기(tickChar와 같은 걸음)
    const p = c.path[0], sp = 58 * dt, dx = p[0] - c.x, dy = p[1] - c.y, d = Math.hypot(dx, dy);
    c.pose = 'walk'; if (Math.abs(dx) > 0.5) c.dir = Math.sign(dx);
    c.wdir = Math.abs(dy) > Math.abs(dx) * 0.9 ? (dy > 0 ? 'f' : 'b') : 's';
    if (d <= sp) { c.x = p[0]; c.y = p[1]; c.path.shift(); } else { c.x += dx / d * sp; c.y += dy / d * sp; }
  } else if (c.jt <= 0) {
    if (c.job === 'open') { c.job = 'in'; walk([NDOOR.at, POST_DESK]); }   // 문이 열리면 편지를 들고 들어옴
    else if (c.job === 'in') { c.job = 'drop'; c.jt = 1.6; c.pose = 'sort'; c.dir = 1; burst(POST_DESK[0] + 14, POST_DESK[1] - 30, 8); }   // 분류대에 놓음
    else if (c.job === 'drop') { c.job = 'bye'; c.jt = 0.9; c.pose = Object.values(chars).some(o => o.dest?.pickup) ? 'give' : 'wave'; }
    else if (c.job === 'bye') { c.job = 'out'; walk([NDOOR.at, NDOOR.out]); }
    else if (c.job === 'out') { c.el.hidden = true; c.job = 'shut'; c.jt = 0.4; }
    else if (c.job === 'shut') { ndoor(false); c.job = null; if (cq > 0) { cq--; setTimeout(courierBring, 600); } }
  }
  if (!c.el.hidden) draw(c);
}
/* 받을 친구: 자기 방으로 가기 전에 우편실 분류대 앞에 들러 편지를 받는다(이미 우편실이면 그 자리에서) */
function viaPost(c, d) {
  if (!d.room || d.room === 'post') { go(c, d); return; }
  const [x, y] = POST_PICK[pickN++ % POST_PICK.length];
  go(c, { room: 'post', x, y, face: 'S', pose: 'idle', pickup: true, after: d, dir: -1 });
  if (c.pending && c.pending.pickup) c.pending.after = d;
}
/* 12/18 아이디어 모음(깃허브 officepals·cubicle·pixtuoid + GPT·네온·그록 협의):
   ① 석스님 손이 필요한 막힘만 오래될수록 크게 — 5분 안 ✋, 20분 안 💧, 그 뒤 💢(방도 붉게 숨 쉼), 보통 답 기다림은 ⏳
   ② 주특기 맞춤 — 그 동료가 잘하는 종류의 일을 하면 이름표에 ✦ (석스님 "각 계정이 잘하는 걸 활용하는 게 포인트") */
const pipeW = st => st.state === 'wait' && st.why === '통로 멈춤';   // 서버 일감 통로 멈춤 — AI 잘못 아님, 경고 색 안 씀(12/19)
const sn = st => pipeW(st) ? '통로 대기' : SNAME[st.state || 'off'];
const sc = st => pipeW(st) ? 'c-rest' : COL[st.state || 'off'];
const waitMin = st => st.state === 'wait' && !pipeW(st) ? Math.max(0, (Date.now() - new Date(st.since || st.last || Date.now())) / 60000) : -1;
/* 12/19 석스님 "대기실 아스트라·네온은 왜 빡침?" — 답 기다림은 대기실의 보통 상태라 늘 차분한 ⏳(단계 1).
   ✋→💧→💢로 커지는 건 석스님 손이 필요한 막힘(ME_RE)만 */
const meWait = st => st.state === 'wait' && ME_RE.test(`${st.waiting_on || ''} ${st.task || ''}`);
const waitLv = st => { const m = waitMin(st); return m < 0 ? 0 : !meWait(st) ? 1 : m < 5 ? 1 : m < 20 ? 2 : 3; };
const HAND = ['', '✋', '💧', '💢'];
const handOf = st => !meWait(st) ? (st.state === 'wait' ? '⏳' : '') : HAND[waitLv(st)];
const isFit = c => c.st.state === 'work' && !!c.st.kind && (c.m.good || []).includes(c.st.kind);
/* ③ 석스님 손 필요(GPT '전용 우편함' + 그록 '내 손 연결'): 사람만 풀 수 있는 막힘만 따로 — 입구 우편함 📮과 오른쪽 맨 위 칸
   ④ 남는 연산력(GPT): 쉬는데 이번 주 사용량이 실제로 넉넉한(60% 아래) 계정만 민트 ⚡ — 사용량을 모르면 표시하지 않음 */
const ME_RE = /석스님|로그인|승인|결정|비밀번호|비번|결제|허락|폴더|손이 필요|직접 해|골라 주|확인 부탁/;
const needsMe = c => c.st.state === 'wait' && ME_RE.test(`${c.st.waiting_on || ''} ${c.st.task || ''}`);
const hasSpare = c => ['rest', 'sleep'].includes(c.st.state) && c.st.use?.pct != null && c.st.use.pct < 60;
// 12/19 석스님 "음악이면 피아노 치는 모습, 영상이면 컴퓨터 앞 편집이나 카메라 앞" — 음악·영상실 안 자리와 동작
function mediaSpot(st) {
  if (st.state !== 'work' || st.kind !== 'media') return null;
  const t = String(st.task || '');
  if (/영상|쇼츠|뮤비|비디오|video|film|촬영|카메라|편집|렌더/i.test(t)) return /촬영|카메라|출연|녹화|찍/.test(t) ? 'cam' : 'edit';
  return /보컬|노래 부르|가창|녹음|마이크/.test(t) ? 'mic' : 'piano';
}
const SPOT_POSE = { piano: 'type', edit: 'type', cam: 'talk', mic: 'sing' };
function apply(id, st, instant) {
  const c = chars[id]; if (!c) return;
  const prev = c.st; c.st = st;
  const room = roomOf(c, st);
  const spot = mediaSpot(st);
  const pose = spot ? SPOT_POSE[spot] : poseOf(c, st);
  const wl = waitLv(st);
  c.el.className = 'ch k-' + (st.state || 'off') + (c.m.clone ? ' clone' : '') + (sel === id ? ' sel' : '') + (dimmed(c) ? ' dim' : '') + (isFit(c) ? ' fit' : '') + (wl ? ' w' + wl : '');
  c.hand.textContent = handOf(st);
  if (needsMe(c)) c.el.classList.add('me'); if (hasSpare(c)) c.el.classList.add('spare');
  if (prev && c.dest && c.dest.room === room && c.pending) {   // 12/19 점검 ④: A로 가다 B로 바뀌었다가 다시 A — 남은 B(pending)를 버리고 A 자리를 다시 잡음
    c.pending = null;
    if (c.seat && c.seat !== c.dest.k) delete seatUse[c.seat];
    if (c.dest.k && (!seatUse[c.dest.k] || seatUse[c.dest.k] === id)) { seatUse[c.dest.k] = id; c.seat = c.dest.k; } else if (c.dest.k) { go(c, { ...c.dest }); }
    c.spot = spot;
  }
  if (prev && c.dest && c.dest.room === room && (c.spot || null) === spot) { if (!instant && st.state === 'work' && prev.task !== st.task) fx(c, prev, st, room); c.dest.pose = pose; if (!c.path.length) c.pose = pose; if (c.viaPost) { c.viaPost = false; if (!c.path.length) viaPost(c, { ...c.dest }); } return; }
  if (c.seat && (!room || !c.seat.startsWith(room + ':'))) { delete seatUse[c.seat]; c.seat = null; }
  if (!room) { if (instant) { c.el.hidden = true; c.room = null; c.dest = { room: null }; } else go(c, { room: null, x: GATE.x, y: GATE.y }); return; }
  if (!instant && prev) fx(c, prev, st, room);
  const s = seatIn(room === 'desk' ? 'lounge' : room, id, spot); c.seat = s.k; c.spot = spot;
  const d = { k: s.k, room: room === 'desk' ? 'lounge' : room, x: s.x, y: s.y, face: s.face, cut: s.cut, pull: s.pull, pose, run: st.state === 'meet' || st.state === 'deliver', dir: s.dir || (s.x > (RM[room]?.box ? (RM[room].box[0] + RM[room].box[2]) / 2 : 0) ? -1 : 1) };
  if (instant) { c.path = []; c.dest = d; c.room = d.room; c.x = d.x; c.y = d.y; c.pose = pose; c.dir = d.dir; c.face = d.face; c.pull = d.pull || null; c.el.hidden = false; draw(c); return; }
  if (c.viaPost) { c.viaPost = false; viaPost(c, d); return; }
  go(c, d);
}
const REAL = () => Object.values(chars).filter(c => !c.m.clone);
/* 분신 — 한 계정이 동시에 하는 다른 일마다 그 방에 같은 캐릭터를 하나 더 세운다(12/18 석스님 "그림방에 사람 없는데?").
   일 하나 = 캐릭터 하나 = 카드 한 줄이라 지도와 카드가 늘 같다. 끝난 분신은 입구로 나가 사라진다. */
/* 12/19 석스님 "오퍼스 A, 페이블 B … 동시에 여럿이면 오퍼스 A1, A2" — 계정 A·B 클로드는 모델+계정(+번호)으로 부름 */
const ACC = { ca: 'A', cb: 'B' };
const nmOf = c => c.el?.querySelector('.tag')?.textContent || c.m.name;
/* 띠·카드·대화·방 모니터 어디서나 같은 이름표 — 계정 A·B 클로드는 늘 모델+계정(오퍼스 A·페이블 B), 그 밖은 명부 이름 */
const NM = id => { const c = chars[id]; if (!c) return id || '?'; return ACC[c.m.base || c.m.id] ? (c.m.clone ? nmOf(c) : labelOf(c.m, c.st?.model, 1, 1)) : c.m.name; };
const MK = { opus: '오퍼스', fable: '페이블', sonnet: '소넷', haiku: '하이쿠' };
const modelKo = v => { const f = String(v || '').toLowerCase().match(/opus|fable|sonnet|haiku/); return f ? MK[f[0]] : ''; };
/* 12/19 작업실 점검 ② ① 모델을 모르는 줄: 이 기기가 마지막으로 본 그 계정 모델 → 명부 기본 모델(roster model) → '클로드'(거의 안 나옴) */
const LMK = 'wr-lastmodel-v1', LM = (() => { try { return JSON.parse(localStorage.getItem(LMK) || '{}'); } catch (e) { return {}; } })();
function noteModel(id, model) { const k = modelKo(model); if (!k || LM[id] === k) return; LM[id] = k; try { localStorage.setItem(LMK, JSON.stringify(LM)); } catch (e) { /* 기억 못 해도 화면은 돎 */ } }
function labelOf(m, model, i, n) {
  const base = m.base || m.id;
  if (ACC[base]) return (modelKo(model) || LM[base] || modelKo(chars[base]?.m.model || m.model) || '클로드') + ' ' + ACC[base] + (n > 1 ? i : '');
  return (chars[base]?.m.name || m.name) + (n > 1 ? ' ' + i : '');
}
function syncClones(instant) {
  const want = {};
  for (const c of REAL()) {
    c.more = 0;
    if ((c.st.state || 'off') === 'off') continue;   // 12/19 점검 ④: 본체가 쉬어도 살아 있는 동시 일은 따로 봄(각 줄 fresh로 만료)
    const L = (c.st.also || []).filter(a => a.why !== '통로 멈춤' && !['rest', 'sleep', 'off', 'done'].includes(a.state));   // 통로 멈춤은 '외 n건'으로, 끝난·쉬는 줄은 일로 되살리지 않음
    c.more = Math.max(0, L.length - 6);   // 6건 넘는 동시 일은 분신 대신 카드에 '그 밖에 동시 N건'
    L.slice(0, 6).forEach(a => {
      const cid = c.m.id + '~' + (a.sid || JSON.stringify([a.project || '', a.task || '', a.since || '']));   // 세션 id 우선 — 같은 프로젝트·같은 앞글자 일이 서로 덮지 않게
      const st = fresh({ state: a.state === 'wait' ? 'wait' : a.state === 'meet' ? 'meet' : 'work', kind: a.kind || 'code', task: a.task, project: a.project || '', since: a.since, last: a.last || a.since, model: a.model || '', why: a.why || '', src: c.m.name + '의 동시 진행 일' + (a.sid ? ' (세션 ' + a.sid.slice(-4) + ')' : '') });
      if (st.state === 'rest') return;   // 소식 끊긴 동시 일은 분신 없이
      want[cid] = { c, st };
    });
  }
  for (const cid in want) {
    const { c, st } = want[cid];
    let k = chars[cid];
    if (!k) {
      k = makeChar({ ...c.m, id: cid, clone: true, base: c.m.id, leader: false });
      if (!instant) { k.x = c.x; k.y = c.y; k.room = c.room; }   // 본체 자리에서 갈라져 나감(본체 방 문으로 나가야 벽을 안 뚫음)   // 본체 자리에서 갈라져 나감
    }
    k.dying = false;
    apply(cid, st, instant);
  }
  // 이름표: 본체가 1번, 분신이 2번부터(한 명뿐이면 번호 없음)
  for (const c of REAL()) {
    const cl = Object.keys(want).filter(id => want[id].c === c), n = 1 + cl.length;
    const tag = c.el.querySelector('.tag'), nm = ['work', 'meet', 'wait'].includes(c.st.state) || ACC[c.m.id] ? labelOf(c.m, c.st.model, 1, n) : c.m.name;
    if (tag.textContent !== nm) tag.textContent = nm;
    cl.forEach((id, j) => { const t = chars[id].el.querySelector('.tag'), x = labelOf(chars[id].m, want[id].st.model, j + 2, n); if (t.textContent !== x) t.textContent = x; });
  }
  for (const id of Object.keys(chars)) {
    const k = chars[id];
    if (!k.m.clone || want[id] || k.dying) continue;
    k.dying = true;
    if (instant) { if (k.seat) delete seatUse[k.seat]; k.el.remove(); delete chars[id]; continue; }
    // 12/19 석스님 "b3가 문을 통과해서 사라졌어 … 이런 액션 없애고": 그 자리·문에서 지우지 않고 본체 곁까지 걸어가 합쳐짐(본체가 안 보이면 현관 문턱으로 나감)
    const base = chars[k.m.base];
    if (k.seat) { delete seatUse[k.seat]; k.seat = null; }
    k.st = { state: 'off' }; k.el.className = 'ch k-off clone';
    if (WG && base && !base.el.hidden) { const P = seated(base) ? (base.pull || PULL[base.face] || [0, 0]) : [0, 0]; go(k, { room: null, merge: true, x: base.x + P[0] + 14, y: base.y + P[1] + 4 }); }
    else go(k, { room: null, x: GATE.x, y: GATE.y });
  }
}
const dimmed = c => tab !== 'all' && (c.st.project || '') !== tabName();
const tabName = () => (data?.projects || []).find(p => p.id === tab)?.name;
const inRoom = id => Object.values(chars).filter(c => c.dest?.room === id);

/* ---------- 방 카드(지도 둘레) ---------- */
function stLine(c, rich) {
  const st = c.st, s = st.state || 'off';
  const kind = s === 'work' && st.kind && KNAME[st.kind] ? KNAME[st.kind] + ' · ' : '';
  const code = st.repo ? ` <code>${esc(st.repo)}${st.files?.length ? ' ' + esc(st.files[0]) : ''}</code>` : '';
  const task = st.task ? esc(st.task) : (s === 'sleep' ? '쉬면서 다음 일 기다림' : SNAME[s]);
  return `<b>${esc(nmOf(c))}</b><i class="${sc(st)}">${sn(st)}</i>${kind}${st.project && rich ? `<u>${esc(st.project)}</u> — ` : ''}${task}${code}${s === 'work' || s === 'meet' ? ` <u>· ${dur(st.since)}</u>` : (st.last ? ` <u>· 마지막 소식 ${ago(st.last)}</u>` : '')}`;
}
const RANK = { work: 0, meet: 1, deliver: 2, wait: 3, rest: 4, sleep: 5 };
function line(c, task, project, kind, since) {
  const s = c.st.state || 'off', k = c.m.clone ? '<em class="cl">동시</em>' : '', more = c.more ? ` <u>· 그 밖에 동시 ${c.more}건</u>` : '';
  return `<div class="ro${dimmed(c) ? ' dim' : ''}">${av(c.m)}<span class="ot"><b>${esc(nmOf(c))}</b><i class="${sc(c.st)}">${sn(c.st)}</i>${k}<span class="tk">${esc(task || SNAME[s])}</span>${project || since ? ` <u>${project ? esc(project) : ''}${since && (s === 'work' || s === 'meet') ? (project ? ' · ' : '') + dur(since) : ''}</u>` : ''}${more}</span></div>`;
}
function card(id) {
  const r = RM[id], occ = inRoom(id).sort((a, b) => (RANK[a.st.state] ?? 9) - (RANK[b.st.state] ?? 9));
  const hot = tab !== 'all' && occ.some(c => !dimmed(c));
  const busy = occ.filter(c => ['work', 'meet', 'deliver', 'wait'].includes(c.st.state) || c.m.leader);
  const idle = occ.filter(c => !busy.includes(c));
  const rows = busy.map(c => line(c, c.st.task, c.st.project, c.st.state === 'work' ? c.st.kind : '', c.st.since));
  // 한 계정이 동시에 하는 다른 일은 그 일의 방 카드에 한 줄씩
  const MAXR = 3, more = rows.length - MAXR;
  const faces = idle.length ? `<div class="faces">${idle.slice(0, 9).map(c => av(c.m, 'fav')).join('')}<span>${id === 'lounge' ? '쉬는 중' : '대기'} ${idle.length}명</span></div>` : '';
  return `<div style="flex-grow:${rows.length ? (0.7 + 0.35 * Math.min(rows.length, MAXR)).toFixed(2) : .55}" class="rc${rows.length ? '' : ' calm'}${hot ? ' hot' : ''}${tab !== 'all' && !hot ? ' dimr' : ''}" data-room="${id}" role="button" tabindex="0">
    <div class="rh"><span class="rpic" style="background-image:url(img/top/${id}.webp)"></span><span class="rn">${r.name}</span><span class="rcnt">${occ.length ? occ.length + '명' : ''}</span><span class="rmore">›</span></div>
    ${rows.slice(0, MAXR).join('')}${more > 0 ? `<div class="rmore2" data-n="${more}">그 밖에 ${more}가지 일 ›</div>` : ''}${faces}${!rows.length && !faces ? `<div class="rempty">${id === 'lounge' ? '쉬는 동료 없음' : '비어 있음'}</div>` : ''}</div>`;
}
function fitKan() {
  for (const kc of document.querySelectorAll('#kan .kc')) {
    const ks = [...kc.querySelectorAll('.kt')]; let n = 0, m;
    while (kc.scrollHeight > kc.clientHeight + 1 && ks.length) { ks.pop().remove(); n++;
      if (!m) { m = document.createElement('div'); m.className = 'kmore'; kc.appendChild(m); } m.textContent = `그 밖에 ${n}건`; }
  }
}
/* 카드 글은 자르지 않는다 — 안 들어가는 줄은 통째로 '그 밖에'로 넘긴다 */
function fitCards() {
  const over = rc => rc.scrollHeight > rc.clientHeight + 1;
  for (const rc of document.querySelectorAll('#colL .rc')) {
    const rows = [...rc.querySelectorAll(':scope > .ro')];
    let m2 = rc.querySelector('.rmore2'), extra = m2 ? +(m2.dataset.n || 0) : 0;
    for (;;) {
      for (const fs of [11.5, 11, 10.5, 10, 9.5, 9]) { rc.style.setProperty('--fs', fs + 'px'); if (!over(rc)) break; }
      if (!over(rc) || rows.length < 2) break;
      rows.pop().remove(); extra++;
      if (!m2) { m2 = document.createElement('div'); m2.className = 'rmore2'; const f = rc.querySelector('.faces'); f ? rc.insertBefore(m2, f) : rc.appendChild(m2); }
      m2.dataset.n = extra; m2.textContent = `그 밖에 ${extra}가지 일 ›`;
    }
    // 그래도 넘치면 '그 밖에'를 머리 줄 오른쪽으로 올림
    if (m2 && over(rc)) { rc.querySelector('.rmore').textContent = `+${extra}가지 일 ›`; m2.remove(); for (const fs of [11.5, 11, 10.5, 10, 9.5, 9]) { rc.style.setProperty('--fs', fs + 'px'); if (!over(rc)) break; } }
  }
}
function renderCards() {
  $('#colL').innerHTML = ORDER_L.map(card).join('');
  fitCards();
  // 12/19 석스님 20:47 "방에 들어가면 방 불이 켜지고.. 거실엔 은은한 조명.. 밤에만.. 낮에는 빛이 들어오니까" — 해가 진 뒤에만 누가 있으면 그 방 불(마지막이 나가면 꺼짐), 거실(.cozy)은 밤 내내 은은하게
  for (const r of ROOMS) { const n = inRoom(r.id).length; r.tl.querySelector('em').textContent = n ? n + '명' : ''; r.el.classList.toggle('hot', tab !== 'all' && inRoom(r.id).some(c => !dimmed(c))); r.el.classList.toggle('dimr', tab !== 'all' && !r.el.classList.contains('hot')); r.el.classList.toggle('lit', LAMP.on && n > 0); r.el.classList.toggle('cozy', LAMP.on && r.id === 'lounge'); r.el.classList.toggle('alarm', inRoom(r.id).some(c => waitLv(c.st) === 3)); }
  renderSide();
}
/* 막힘 띠(12/18 협의체 — 오르카 stuck 감지): 답 기다림 캐릭터 + 사람이 wait 아닌 막힘 일감. 숫자 카드 '막힘·대기'도 이 줄 수에서만 센다 */
function blockRows(all, steps) {
  const ago = t => { const m = Math.max(0, (Date.now() - new Date(t)) / 60000); return !t ? '' : m < 60 ? Math.round(m) + '분째' : Math.floor(m / 60) + '시간째'; };
  const rows = all.filter(c => c.st.state === 'wait').map(c => ({ who: c.m.id, name: nmOf(c), me: needsMe(c), why: c.st.why || (needsMe(c) ? '석스님 손' : '답 기다림'), task: c.st.task || '', note: c.st.waiting_on || '', t: c.st.since || c.st.last }));
  for (const x of steps.filter(x => x.s === 'stuck' && !(x.who && chars[x.who] && chars[x.who].st.state === 'wait'))) rows.push({ who: x.who, name: x.who ? NM(x.who) : '?', me: false, why: '멈춤 의심', task: x.t, note: x.pj, t: x.at });
  // 12/19 석스님 "안 멈췄는데 왜 멈췄다고" — 서버 일감 통로가 통째로 멈춘 것은 AI마다 경고하지 않고 한 줄로(누구 잘못인지 분명히)
  const pr = rows.filter(r => r.why === '통로 멈춤');
  if (pr.length) {
    const lo = data?.pipe?.last_out, lod = lo ? new Date(lo) : null, hm = lod && !isNaN(lod) ? new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).format(lod) : '';   // 12/19 점검 ④: UTC 문자열도 서울 시각으로
    const n = data?.pipe?.waiting || pr.length;
    rows.splice(0, rows.length, ...rows.filter(r => r.why !== '통로 멈춤'), { who: 'pipe', name: pr.map(r => r.name).join('·'), me: false, why: '일감 통로 멈춤', task: 'AI 잘못 아님 — 서버 쪽 멈춤', note: `받은 일 ${n}건 대기${hm ? ' · ' + hm + ' 뒤로 결과 없음' : ''} · 살아나면 바로 돎`, t: pr.map(r => r.t).sort()[0] });
  }
  rows.sort((a, b) => (b.me - a.me) || String(a.t).localeCompare(String(b.t)));
  const el = $('#blockband');
  if (el) {   // 12/18 석스님 "경고 문구는 보여 주되 내가 누르면 사라지게" — 누른 줄은 이 기기에서 숨김, 새 막힘은 다시 뜸
    const hid = bandHidden(), show = rows.filter(r => !hid[bandKey(r)]);
    el.classList.toggle('ok', !show.length);
    el.innerHTML = !show.length ? (rows.length || hid.ok ? '' : '<span class="bdot"></span><b>막힌 것 없음</b>') : show.slice(0, 3).map(r => `<div class="brow${r.me ? ' me' : ''}" data-k="${esc(bandKey(r))}" title="누르면 닫힘"><span class="bdot"></span><b>${esc(r.name)}</b><em>${esc(r.why)}</em><span class="btask">${esc(r.task)}${r.note ? ' · ' + esc(r.note) : ''}</span><time>${esc(ago(r.t))}</time><span class="bx" aria-hidden="true">✕</span></div>`).join('') + (show.length > 3 ? `<div class="bmore" data-k="*">외 ${show.length - 3}건 · 모두 닫기</div>` : '');
    el.hidden = !el.innerHTML;
    el.dataset.keys = show.map(bandKey).join('\n');
  }
  return rows;
}
/* 쉬는 동료 → 맡길 만한 일(서버 idle_suggest.py가 짝지음, 점수 없음). 화면은 보기만 — 맡기는 건 클로드 A·코디네이터 */
let idleOpen = '';
function renderIdle() {
  const el = $('#idle'); if (!el) return;
  const rows = (data?.idle || []).filter(r => r.items?.length && (!chars[r.who] || ['rest', 'sleep'].includes(chars[r.who].st.state))).slice(0, 3);
  el.hidden = demo || !rows.length;
  el.innerHTML = rows.length ? '<div class="ih">쉬는 동료 → 맡길 만한 일</div>' + rows.map(r => { const it = r.items[0], k = r.who + '|' + it.t; return `<div class="ir${idleOpen === k ? ' open' : ''}" data-k="${esc(k)}" title="${esc(it.why)}"><b>${esc(NM(r.who))} 쉼 →</b><span>${esc(it.t)}${r.items.length > 1 ? ` 외 ${r.items.length - 1}` : ''}</span><small>${esc(it.src)} · ${esc(it.why)}</small></div>`; }).join('') : '';
}
$('#idle')?.addEventListener('click', e => { const t = e.target.closest('.ir'); if (!t) return; idleOpen = idleOpen === t.dataset.k ? '' : t.dataset.k; renderIdle(); });
const BAND_K = 'seoks-workroom-band-hide-v1';
const bandKey = r => `${r.who}|${r.why}|${r.task}`.slice(0, 160);
function bandHidden() { try { const o = JSON.parse(localStorage.getItem(BAND_K) || '{}'), now = Date.now(); for (const k in o) if (now - o[k] > 864e5) delete o[k]; return o; } catch (e) { return {}; } }
function bandHide(keys) { const o = bandHidden(); for (const k of keys) o[k] = Date.now(); try { localStorage.setItem(BAND_K, JSON.stringify(o)); } catch (e) { } }
$('#blockband')?.addEventListener('click', e => {
  const el = $('#blockband'), t = e.target.closest('[data-k]');
  if (el.classList.contains('ok')) bandHide(['ok']);
  else if (t) bandHide(t.dataset.k === '*' ? (el.dataset.keys || '').split('\n') : [t.dataset.k]);
  else return;
  e.stopPropagation(); renderSide();
});
/* 오른쪽 한눈판 — 첫 시안의 숫자 카드·네 칸 판·작업실 대화 */
function renderSide() {
  const all = REAL(), cnt = f => all.filter(f).length;
  const P = (data?.projects || []).filter(p => tab === 'all' || p.id === tab);
  const steps = P.flatMap(p => p.steps.map(x => ({ ...x, pj: p.name })));
  const done = steps.filter(x => x.s === 'done').length;
  const stuck = steps.filter(x => x.s === 'stuck' && !(x.who && chars[x.who] && chars[x.who].st.state === 'wait')).length;   // 사람이 이미 wait이면 두 번 세지 않음(12/18 협의체)
  const longW = Math.max(0, ...all.map(c => waitMin(c.st)));
  const band = blockRows(all, steps);
  $('#nums').innerHTML = [
    ['w', Object.values(chars).filter(c => c.st.state === 'work' && !c.dying).length, '일하는 자리'],   // 12/19 점검 ② ⑥: 지도에서 일하는 캐릭터 수(분신 포함) — 오른쪽 '진행 일감'(프로젝트 단계 수)과 다른 것
    ['m', cnt(c => c.st.state === 'meet'), '회의 중'],
    ['r', cnt(c => ['rest', 'sleep'].includes(c.st.state)), '휴게실'],
    ['x', band.length, band.length && band.every(r => r.who === 'pipe') ? '통로 대기' : longW > 0 ? `막힘 ${longW < 60 ? Math.round(longW) + '분' : Math.floor(longW / 60) + '시간'}` : '막힘·대기'],
    ['d', `${done}/${steps.length}`, tab === 'all' ? '일감 끝' : '끝'],
  ].map(([k, n, t]) => `<div class="num ${k}${String(n).length > 4 ? ' long' : ''}${k === 'x' && longW >= 20 ? ' alarm' : ''}"><b>${n}</b><span>${t}</span></div>`).join('');
  const colOf = x => x.s === 'done' ? 3 : (x.s === 'doing' || x.s === 'stuck') ? 2 : x.who ? 1 : 0;
  const K = [[], [], [], []]; steps.forEach(x => K[colOf(x)].push(x));
  K[3].reverse();
  const kt = x => `<div class="kt${x.s === 'stuck' ? ' stuck' : ''}"><p>${esc(x.t)}</p><small>${esc(x.pj)}</small>${x.who && chars[x.who] ? `<i style="background:${mcol(x.who)}">${esc(NM(x.who))}</i>` : ''}</div>`;
  const kc = i => `<div class="kc"><h4>${['접수 일감', '배정 일감', '진행 일감', '끝난 일감'][i]}<span>${K[i].length}</span></h4>${K[i].slice(0, 6).map(kt).join('')}</div>`;
  const ME = all.filter(needsMe).sort((a, b) => waitMin(b.st) - waitMin(a.st));
  const meBox = `<div class="kme${ME.length ? ' on' : ''}"><h4>${ME.length ? `석스님 손 필요 <span>${ME.length}</span>` : '석스님 손 필요한 일 없음'}</h4>${ME.slice(0, 3).map(c => `<p>${av(c.m)}<b>${esc(nmOf(c))}</b> ${esc(c.st.waiting_on || c.st.task || '')}<s>${dur(c.st.since || c.st.last)}</s></p>`).join('')}</div>`;
  const slim = !K[0].length && !K[1].length;   // GPT: 접수·배정이 0이면 접어서 자리를 비움
  $('#kan').className = 'kan' + (slim ? ' slim' : '');
  $('#kan').innerHTML = meBox + (slim ? '<div class="kslim">접수 0 · 배정 0 — 새로 들어온 일 없음</div>' : kc(0) + kc(1)) + kc(2) + kc(3);
  const mbx = $('#mbox'); if (mbx) { mbx.hidden = !ME.length; mbx.querySelector('b').textContent = ME.length || ''; }
  fitKan();
  const ev = mergedEvents().slice(0, 30), off = all.filter(c => (c.st.state || 'off') === 'off');
  $('#tcnt').innerHTML = `${ev.length}줄${off.length ? ` · <a href="#" id="offl">연결 전 ${off.length}명</a>` : ''}`;
  const hm = iso => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(iso));
  renderIdle();
  $('#talk').innerHTML = ev.length ? ev.map(e => `<div class="tr${e.who === 'me' ? ' me' : e.who === 'lead' ? ' lead' : ''}"><s>${hm(e.at)}</s><span class="dt" style="background:${mcol(e.who)}"></span><span><b>${e.who === 'me' ? '석스님' : esc(NM(e.who))}</b>${esc(e.text)}</span></div>`).join('') : '<div class="rempty">아직 대화가 없습니다</div>';
}
$('#tcnt').addEventListener('click', e => { if (e.target.id !== 'offl') return; e.preventDefault(); const off = REAL().filter(c => (c.st.state || 'off') === 'off'); toast('연결 전: ' + off.map(c => nmOf(c)).join(' · ') + ' — 기록 통로가 생기면 입구로 들어옵니다'); });
for (const col of ['#colL']) {
  const e = $(col);
  e.addEventListener('click', ev => {
    const rc = ev.target.closest('.rc'); if (rc && rc.dataset.room) openMon(rc.dataset.room);
  });
  e.addEventListener('mouseover', ev => { const rc = ev.target.closest('.rc'); ROOMS.forEach(r => r.el.classList.toggle('hov', rc?.dataset.room === r.id)); });
  e.addEventListener('mouseleave', () => ROOMS.forEach(r => r.el.classList.remove('hov')));
}

/* ---------- 방 모니터 ---------- */
function useBar(st) {
  const u = st.use; if (!u || u.pct == null) return '사용량 모름 — 계정이 아직 남기지 않음';
  return `${Math.round(u.pct)}% 씀${u.label ? ' · ' + esc(u.label) : ''}<div class="ub"><i style="width:${Math.min(100, u.pct)}%"></i></div>`;
}
function openMon(id, focus) {
  monRoom = id; sel = focus || null; $('#mon').hidden = false; renderMon();
}
function detail(st) {
  let h = '';
  if (st.orders?.length) h += `<details class="dt" open><summary>석스님 명령 ${st.orders.length}건</summary>${st.orders.map(o => `<div class="od"><s>${ago(o.at)}${o.project ? ' · ' + esc(o.project) : ''}${o.state ? ' · ' + esc(o.state) : ''}</s>${esc(o.text)}</div>`).join('')}</details>`;
  if (st.ask) h += `<details class="dt"${st.state === 'work' || st.state === 'wait' ? ' open' : ''}><summary>받은 지시${st.asker ? ' — ' + esc(st.asker) + '에게서' : ''}</summary><div class="tx">${esc(st.ask)}</div></details>`;
  if (st.doing) h += `<details class="dt" open><summary>지금 하는 중</summary><div class="tx">${esc(st.doing)}</div></details>`;
  if (st.result) h += `<details class="dt"><summary>내놓은 결과 앞부분</summary><div class="tx">${esc(st.result)}</div></details>`;
  return h;
}
function renderMon() {
  if (!monRoom) return;
  const r = RM[monRoom], occ = inRoom(monRoom);
  $('#monpic').style.backgroundImage = `url(img/top/${r.id}.webp)`;
  $('#monh').textContent = r.name;
  const w = occ.filter(c => c.st.state === 'work').length;
  $('#monsub').textContent = occ.length ? `${occ.length}명 · 일하는 ${w}명${occ.some(c => c.path.length) ? ' · 오는 중 있음' : ''}` : '지금 비어 있습니다';
  $('#mstage').style.backgroundImage = `url(img/room/${r.id}.webp)`;
  $('#mstage').innerHTML = occ.map((c, i) => {
    const p = poseOf(c, c.st);
    return `<div class="mv ${p}${sel === c.m.id ? ' on' : ''}" data-id="${c.m.id}" style="left:${(i + 1) / (occ.length + 1) * 100}%;background-image:url(${sheetUrl(c.m, sheetOf(p))});${hueCss(c.m)}animation-delay:-${(i * .37) % 1}s"><span class="mtag">${esc(nmOf(c))}</span></div>`;
  }).join('');
  const P = data?.projects || [];
  $('#mlist').innerHTML = occ.length ? occ.map(c => {
    const st = c.st, s = st.state || 'off', pj = P.find(p => p.name === st.project);
    const steps = pj ? pj.steps.slice(-7).map(x => `<span class="${x.s}">${esc(x.t)}${x.who && chars[x.who] ? ' — ' + esc(NM(x.who)) : ''}</span>`).join('') : '';
    return `<div class="mrow${sel === c.m.id ? ' on' : ''}" data-id="${c.m.id}" style="border-left:5px solid ${mcol(c.m.id)}">
      <div class="mh">${av(c.m)}<div><div class="nm">${esc(c.el.querySelector('.tag').textContent || c.m.name)}</div><div class="ac">${esc(c.m.acct)} · ${esc(c.m.tier)} 등급</div></div><span class="stc ${sc(c.st)}">${sn(c.st)}</span></div>
      <div class="tk">${esc(st.task || (s === 'sleep' ? '쉬면서 다음 일을 기다립니다' : '지금 맡은 일이 없습니다'))}</div>
      <dl class="kv">
        ${st.project ? `<dt>프로젝트</dt><dd>${esc(st.project)}</dd>` : ''}
        ${st.kind && KNAME[st.kind] ? `<dt>하는 일</dt><dd>${KNAME[st.kind]}${isFit(c) ? ' <em class="fitm">✦ 주특기</em>' : ''}${st.why ? ' — ' + esc(st.why) : ''}</dd>` : ''}
        ${c.m.goodT ? `<dt>주특기</dt><dd>${esc(c.m.goodT)}</dd>` : ''}
        ${s === 'wait' ? `<dt>${meWait(st) ? '막힌 지' : '기다린 지'}</dt><dd class="wtime">${handOf(st)} ${dur(st.since || st.last)}${st.waiting_on ? ' — ' + esc(st.waiting_on) + ' 기다림' : ''}</dd>` : ''}
        ${st.repo || st.files?.length ? `<dt>코드</dt><dd><code>${esc(st.repo || '')}</code> ${(st.files || []).map(f => `<code>${esc(f)}</code>`).join(' ')}</dd>` : ''}
        <dt>마지막 소식</dt><dd>${st.last ? ago(st.last) + (st.live ? ' — 지금 실행기에서 돌고 있음' : '') : '아직 기록 없음 — 이 계정이 일하면 바로 뜹니다'}</dd>
        ${st.since ? `<dt>언제부터</dt><dd>${ago(st.since)} (${dur(st.since)})</dd>` : ''}
        ${st.model ? `<dt>모델</dt><dd>${esc((modelKo(st.model) ? modelKo(st.model) + ' ' : '') + st.model)}</dd>` : ''}
        ${st.today ? `<dt>오늘</dt><dd>보고 ${st.today.n}줄 · 끝낸 일 ${st.today.done}건</dd>` : ''}
        <dt>연산</dt><dd>${useBar(st)}</dd>
        <dt>근거</dt><dd>${esc(st.src || '시연')}</dd>
        <dt>깨우는 길</dt><dd>${esc(c.m.wake || '')}</dd>
      </dl>
      ${detail(st)}
      ${steps ? `<div class="stp">${steps}</div>` : ''}
      ${MONITOR_ONLY ? '' : `<div class="mbtn2"><button type="button" class="ask" data-id="${c.m.id}">이 동료에게 시키기</button></div>`}
    </div>`;
  }).join('') : '<div class="mempty">이 방에는 지금 아무도 없습니다. 일이 들어오면 맞는 동료가 이 방으로 걸어옵니다.</div>';
  const ids = new Set(occ.map(c => c.m.id));
  const ev = mergedEvents().filter(e => ids.has(e.who)).slice(0, 8);
  $('#mlog').innerHTML = '<h3>이 방 최근 활동</h3>' + (ev.length ? ev.map(e => `<div class="lg"><s>${ago(e.at)}</s><b>${esc(NM(e.who))}</b>${esc(e.text)}</div>`).join('') : '<div class="lg">아직 기록이 없습니다.</div>');
  if (sel) document.querySelector(`.mrow[data-id="${sel}"]`)?.scrollIntoView({ block: 'nearest' });
}
function closeMon() { $('#mon').hidden = true; monRoom = null; sel = null; Object.values(chars).forEach(c => c.el.classList.remove('sel')); }
$('#monx').addEventListener('click', closeMon);
$('#mon').addEventListener('click', e => {
  if (e.target.id === 'mon') return closeMon();
  const a = !MONITOR_ONLY && e.target.closest('.ask'); if (a) { closeMon(); $('#cto').value = a.dataset.id; $('#ctext').focus(); return; }
  const r = e.target.closest('.mrow,.mv'); if (r) { sel = r.dataset.id; renderMon(); }
});
addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#mon').hidden) closeMon(); });

/* ---------- 탭 ---------- */
let GOALS = null; const GSEEN = 'wr-goal-seen-v1';
// 12/19 석스님 "목표마다 도형·색을 다르게 — 클로드 A2 옆에 녹색 동그라미가 있으면 아~ 쟤는 이걸 하는구나": 일 이름·프로젝트로 목표를 맞춰 이름표 앞에 같은 표시
function goalOf(st) {
  if (!GOALS || !['work', 'meet', 'wait', 'deliver'].includes(st?.state)) return null;
  const s = [st.project, st.task, st.why].filter(Boolean).join(' ');
  for (const g of [...GOALS].filter(g => !g.done && g.match).sort((a, b) => (a.pri || 9) - (b.pri || 9))) { try { if (new RegExp(g.match, 'i').test(s)) return g; } catch (e) { /* 잘못된 낱말 */ } }
  return { id: 'none', text: '목표 밖 일', mark: '○', color: '#9a8f84' };   // 어느 목표에도 안 맞으면 회색 ○ — 목표에 이을 낱말을 goals.json match에 더함
}
function paintGoalMarks() {
  for (const c of Object.values(chars)) {
    const t = c.el.querySelector('.tag'), g = goalOf(c.st);
    const m = g ? g.mark || '●' : '';
    if ((t.dataset.gm || '') !== m) { if (m) t.dataset.gm = m; else delete t.dataset.gm; }
    if (g) t.style.setProperty('--gc', g.color || '#2f9b5a');
    t.title = g ? '목표: ' + g.text : '';
  }
}
setInterval(paintGoalMarks, 1500);
async function loadGoals() { try { const r = await fetch('goals.json?t=' + Date.now(), { cache: 'no-store' }); if (r.ok) { GOALS = (await r.json()).goals || []; renderTabs(); } } catch (e) { /* 다음에 */ } }
function renderTabs() {
  const P = data?.projects || [];
  const active = P.filter(p => p.doing > 0).length;
  const busy = REAL().filter(c => ['work', 'meet', 'deliver'].includes(c.st.state)).length;
  const left = P.reduce((a, p) => a + (p.total - p.done), 0);
  tab = 'all';
  let h = '';   // 12/19 석스님 — 맨 윗줄은 '지금 목표'만(동시 진행·일하는 수는 오른쪽 숫자 카드에 있음)
  // 12/19 석스님 "맨 윗줄 그밖의 일 같은 버튼 없애고, 내 계정 전체의 목표를 써 줘 — 마무리되면 사라지는 모습" — 목표 원본 workroom/goals.json
  const seen = (() => { try { return JSON.parse(localStorage.getItem(GSEEN) || '{}'); } catch (e) { return {}; } })();
  const now = Date.now(), G = (GOALS || []).filter(g => !g.done || !seen[g.id] || now - seen[g.id] < 9000);
  h += `<div class="goals"><span class="gh">지금 목표</span>${G.map(g => `<span class="goal${g.done ? ' done' : ''}" data-g="${esc(g.id)}" title="${esc(g.note || '')}"><i style="color:${esc(g.done ? '#2f9b78' : g.color || 'var(--work)')}">${g.done ? '✓' : esc(g.mark || '●')}</i>${esc(g.text)}${g.done ? '<s>마무리</s>' : ''}</span>`).join('') || '<span class="gnone">진행 중인 큰 목표 없음</span>'}</div>`;
  for (const g of G) if (g.done && !seen[g.id]) { seen[g.id] = now; setTimeout(renderTabs, 9200); }   // 끝난 목표는 이 기기에서 처음 본 뒤 9초 동안 반짝이고 접혀 사라짐
  try { localStorage.setItem(GSEEN, JSON.stringify(seen)); } catch (e) { /* 저장 막힘 — 화면은 계속 */ }
  $('#tabs').innerHTML = h;
}
$('#tabs').addEventListener('click', e => { const b = e.target.closest('.tab'); if (!b) return; tab = b.dataset.t; { const pn = tabName() || ''; $('#cpj').value = pn; if (pn && leadMap[pn]) $('#cto').value = leadMap[pn]; } for (const id in chars) apply(id, chars[id].st, false); renderTabs(); renderCards(); });
function renderSrc() {
  const e = $('#src');
  if (demo) { e.className = 'src demo'; e.textContent = '시연 화면'; return; }
  if (!data) { e.className = 'src'; e.textContent = '상태 읽는 중'; return; }
  e.className = 'src real'; e.textContent = `${data.live ? '실시간' : '기록'} · ${ago(data.updated)} · 기록 연결 ${(data.connected || []).length}/${roster.length}`;
}

/* ---------- 명령 칸 — 프로젝트마다 대장(석스님 12/18 06:27) ---------- */
// 보낸 명령은 서버(잠금 쿠키) → 자료 폴더 → 실행기 workroom-order가 비공개 장부 지시서·대장 깨움·텔레그램 '받음'.
// 이 기기에는 내 명령 기록·못 보낸 명령(서버 길이 잠깐 안 될 때 자동 다시 보냄)·대장 표만 둔다. 공개 저장소에는 쓰지 않는다.
const OK = 'wr-orders-v1', OB = 'wr-outbox-v1', LK = 'wr-leads-v1';
const jget = k => { try { return JSON.parse(localStorage.getItem(k) || (k === LK ? '{}' : '[]')); } catch (e) { return k === LK ? {} : []; } };
const jset = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* 저장 막힘 */ } };
const orders = () => jget(OK);
let srvOrders = null;          // 서버가 아는 명령(상태 포함)
let leadMap = jget(LK);        // 프로젝트 이름 → 대장 id
function mergedEvents() {
  const mine = (srvOrders || orders()).slice(-6).map(x => ({ at: x.at, who: 'me', text: `명령${x.project ? ' [' + x.project + ']' : ''} → ${chars[x.lead]?.m.name || x.lead_name || '대장'} — ${x.text} (${x.state || (x.via === 'queued' ? '보내는 중' : '접수')})` }));
  const q = jget(OB).map(x => ({ at: x.at, who: 'me', text: `명령 → ${chars[x.lead]?.m.name || '대장'} — ${x.text} (서버 길 기다리는 중, 자동으로 보냄)` }));
  return [...mine, ...q, ...(data?.events || [])].sort((a, b) => new Date(b.at) - new Date(a.at));
}
const projNames = () => (data?.projects || []).map(p => p.name);
function fillTo() {
  const pj = $('#cpj').value, curL = $('#cto').value;
  $('#cpj').innerHTML = `<option value="">새 일</option>` + projNames().map(n => `<option value="${esc(n)}">${esc(n)}</option>`).join('');
  if ([...$('#cpj').options].some(o => o.value === pj)) $('#cpj').value = pj;
  const cand = REAL().filter(c => c.m.id === 'lead' || (c.st.state || 'off') !== 'off' || ['ca', 'bd', 'cb'].includes(c.m.id));
  $('#cto').innerHTML = cand.map(c => `<option value="${c.m.id}">대장 ${esc(NM(c.m.id))}</option>`).join('');
  const want = ($('#cpj').value && leadMap[$('#cpj').value]) || curL || 'lead';
  $('#cto').value = [...$('#cto').options].some(o => o.value === want) ? want : 'lead';
}
function renderLast() {
  const L = srvOrders || orders(), o = L.at(-1), q = jget(OB);
  if (q.length) { $('#clast').innerHTML = `<b style="color:var(--work)">보내는 중 ${q.length}</b> 서버 길이 켜지면 자동으로`; return; }
  $('#clast').innerHTML = o ? `<b>${esc(o.state || '접수')}</b> ${ago(o.at)} · ${esc(o.text)}` : '';
}
async function api(path, body) {
  if (MONITOR_ONLY && body) throw new Error('보기 전용');   // 쓰기(POST)는 보내지 않음
  const r = await fetch('/api/workroom/' + path, body ? { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) } : { credentials: 'same-origin', cache: 'no-store' });
  const j = await r.json().catch(() => ({}));
  if (!r.ok || !j.ok) throw new Error(j.error || r.status);
  return j;
}
async function pullOrders() {
  if (LOCAL || demo) return;
  try {
    const j = await api('orders');
    srvOrders = j.orders || []; leadMap = { ...leadMap, ...(j.leads || {}) }; jset(LK, leadMap);
  } catch (e) { /* 서버 길이 아직이면 기기 기록으로 */ }
  await flushOut(); renderLast(); renderSide();
}
async function flushOut() {
  const q = jget(OB); if (!q.length || LOCAL || demo || MONITOR_ONLY) return;   // 12/18 모니터링 전용 — 기기에 남은 옛 명령을 보내지 않음
  const left = [];
  for (const o of q) { try { await api('order', o); } catch (e) { left.push(o); } }
  jset(OB, left);
  if (q.length && !left.length) toast(`기다리던 명령 ${q.length}건을 대장에게 보냈어요`);
}
$('#cpj').addEventListener('change', () => { const pj = $('#cpj').value; if (pj && leadMap[pj]) $('#cto').value = leadMap[pj]; });
$('#cto').addEventListener('change', async () => {
  if (MONITOR_ONLY) return;
  const pj = $('#cpj').value, lead = $('#cto').value; if (!pj) return;
  leadMap[pj] = lead; jset(LK, leadMap); renderTabs();
  toast(`${pj} 대장을 ${chars[lead]?.m.name}(으)로 정했어요`);
  if (!LOCAL && !demo) { try { await api('lead', { project: pj, lead }); } catch (e) { /* 다음 명령 때 같이 감 */ } }
});
$('#cmd').addEventListener('submit', async e => {
  e.preventDefault();
  if (MONITOR_ONLY) { toast('보기 전용 화면이라 명령을 보내지 않아요'); return; }
  const text = $('#ctext').value.trim(); if (!text) return;
  const project = $('#cpj').value, lead = $('#cto').value;
  const body = { text, project, lead, names: { [lead]: chars[lead]?.m.name || '' }, remember: !!project, at: new Date().toISOString() };
  $('#ctext').value = '';
  if (demo) {
    const L = orders(); L.push({ ...body, via: 'server', state: '대장 깨움' }); jset(OK, L.slice(-30));
    toast(`시연: ${chars[lead]?.m.name || '대장'}이(가) 명령을 받아 쪼개기 시작합니다`); demoOrder(text, lead, project);
  } else if (LOCAL) {
    toast('이 화면은 시험 주소라 보내지 않았어요');
  } else {
    try {
      const j = await api('order', body);
      const L = orders(); L.push({ ...body, id: j.id, via: 'server', state: '접수' }); jset(OK, L.slice(-30));
      toast(`${project || '새 일'} → 대장 ${chars[lead]?.m.name || ''}에게 보냈어요 — 1분 안에 깨우고 텔레그램 방에도 '받음'이 떠요`);
      setTimeout(pullOrders, 70000);
    } catch (err) {
      const q = jget(OB); q.push(body); jset(OB, q);
      toast('서버 길이 잠깐 안 닿아 이 기기에 담아 뒀어요 — 닿는 대로 자동으로 보냅니다');
    }
  }
  pullOrders(); renderLast(); renderCards();
});
// 받아쓰기(아이패드 사파리·크롬) — 글로 바뀐 것을 보고 보냄
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SR && !MONITOR_ONLY) {
  const b = el('button', 'mic', null, '말로'); b.type = 'button'; b.setAttribute('aria-label', '말로 적기');
  $('#csend').before(b);
  let rec = null;
  b.addEventListener('click', () => {
    if (rec) { rec.stop(); return; }
    rec = new SR(); rec.lang = 'ko-KR'; rec.interimResults = true;
    const base = $('#ctext').value ? $('#ctext').value + ' ' : '';
    rec.onresult = ev => { $('#ctext').value = base + [...ev.results].map(x => x[0].transcript).join(''); };
    rec.onend = () => { rec = null; b.classList.remove('on'); $('#ctext').focus(); };
    rec.onerror = () => toast('받아쓰기를 못 했어요 — 마이크 허용을 확인해 주세요');
    b.classList.add('on'); rec.start();
  });
}

/* ---------- 자료 ---------- */
async function getJSON(u) { const r = await fetch(u + (u.includes('?') ? '&' : '?') + 't=' + Date.now(), { cache: 'no-store' }); if (!r.ok) throw new Error(r.status); return r.json(); }
async function loadState() {
  for (const u of STATE_URLS) { if (LOCAL && u.startsWith('/api/')) continue; try { const d = await getJSON(u); if (d && d.members) return d; } catch (e) { /* 다음 */ } }
  return null;
}
let seenEv = null;
/* 끝났거나 소식이 끊긴 친구는 곧장 휴게실로(12/18 석스님 "끝나고 거기 남으면 안 됨").
   마지막 소식에서 일 30분(실행기가 지금 돌린다고 한 일은 4시간)·회의 30분·배달 10분·답 기다림 60분이 지나면 쉬는 중. */
const STALE = { work: 30, meet: 30, deliver: 10, wait: 60 };
function fresh(st) {
  // 12/19 점검 ③ 네온: 일감 통로(req/) 일은 서버가 시한(limit)+10분을 넘기면 '멈춤 의심'으로 바꿔 주므로, 화면은 그 시한까지 일로 둔다(옛: 30분 뒤 거실로)
  const lim = st.state === 'work' && /^일감 통로 req\//.test(st.src || '') ? Math.max(STALE.work, (+st.limit || 0) + 15)
    : st.state === 'work' && st.live && /^실행기/.test(st.src || '') ? 240 : STALE[st.state];   // 세션 보고는 자동 고리가 5분마다 살아 있음을 보내므로 30분
  const t = st.last || st.since;
  if (!lim || !t || data?.source === 'demo' || (st.state === 'wait' && st.why)) return st;   // 순서 코드가 잡은 막힘(why)은 저절로 휴게실로 보내지 않음(12/18 협의체)
  const min = (Date.now() - new Date(t)) / 60000;
  return min > lim ? { ...st, state: 'rest', kind: 'rest', live: false, task: '소식 끊김 — 휴게실로 (' + (st.task || '') + ')', since: t } : st;
}
function applyData(d, instant) {
  if (d.members?.lead) {   // 대장 듀엣 = 클로드 A(같은 계정) — 옛 상태 파일도 한 캐릭터로
    const L = d.members.lead, C = d.members.ca; delete d.members.lead;
    if (!C || (!['work', 'meet'].includes(C.state) && ['work', 'meet'].includes(L.state))) d.members.ca = L;
  }
  for (const e of d.events || []) if (e.who === 'lead') e.who = 'ca';
  data = d;
  const evs = d.events || [], key = e => e.at + e.who + e.text;
  if (seenEv && !instant) evs.filter(e => !seenEv.has(key(e))).slice(0, 3).forEach(e => { const c = chars[e.who]; if (c) { c.bub.textContent = e.text; c.say = 6; } });
  seenEv = new Set(evs.map(key));
  for (const j of d.join || []) addMember(j, false);
  for (const id in ACC) { const M = d.members?.[id]; noteModel(id, M?.model); for (const a of M?.also || []) noteModel(id, a.model); }
  for (const id in chars) if (!chars[id].m.clone) apply(id, d.members?.[id] ? fresh(d.members[id]) : (chars[id].m.wake ? { state: 'rest', task: '대기 — 부르면 바로 옵니다', src: '깨우는 길: ' + chars[id].m.wake } : { state: 'off' }), instant);
  syncClones(instant);
  if (tab !== 'all' && !(d.projects || []).some(p => p.id === tab)) tab = 'all';
  renderTabs(); renderCards(); renderSrc(); fillTo(); renderBar(); if (monRoom) renderMon();
}
async function poll(first) {
  if (demo && !autoDemo) return;   // 12/19 점검 ④: 손으로 켠 시연만 조회를 쉼 — 자동 시연(첫 조회 실패) 중에도 실제 자료를 계속 찾음
  const seq = ++pollSeq;
  const d = await loadState();
  if (seq !== pollSeq) return;   // 늦게 온 옛 응답이 새 상태를 덮지 않게(8초 주기·화면 복귀 조회 겹침)
  if (d && autoDemo) { autoDemo = false; demo = false; clearInterval(demoT); $('#demo').setAttribute('aria-pressed', false); toast('실제 상태가 들어와 시연을 껐어요'); }
  if (d) { lastReal = d; applyData(d, first); }
  else if (lastReal) applyData(lastReal, false);   // 상태 길이 끊겨도 무소식 만료는 계속 계산
  else if (first) { setDemo(true, '실제 상태 파일을 아직 못 읽어 시연으로 보여 줍니다'); autoDemo = true; }
  renderSrc();
}

/* ---------- 시연 엔진 ---------- */
const DEMO_P = [
  { id: 'd1', name: '석코노미 12/19호', steps: ['증권가 리포트 모으기', '산업 구조 초안', '인뎁스 초안', '숫자 대조', '윤문', '검수', '표지', '발행 잠금'] },
  { id: 'd2', name: '실적 레이더 갱신', steps: ['새 어닝콜 받기', '문답 나누기', '한국어 풀이', '카드 다시 짓기', '화면 반영'] },
  { id: 'd3', name: 'AI 작업실 1주차', steps: ['이름표 5개', '상태 장부', '배정 코드', '구독 전용 막기', '화면 잇기', '시험'] },
];
const DK = { d1: ['research', 'write', 'write', 'archive', 'write', 'code', 'art', 'deliver'], d2: ['archive', 'code', 'write', 'code', 'code'], d3: ['code', 'archive', 'code', 'code', 'code', 'research'] };
const DREPO = { code: [['hangseokemail-spec.github.io', 'core/workroom/dispatch.py'], ['hangseokemail-spec.github.io', 'radar/v2/render.py'], ['seoks-ledger', 'workroom/book.json'], ['hangseokemail-spec.github.io', 'workroom/wr.js']] };
let D = null;
function demoInit() {
  D = { p: DEMO_P.map(p => ({ id: p.id, name: p.name, k: DK[p.id], steps: p.steps.map((t, i) => ({ t, s: i < 2 ? 'done' : 'todo', who: '' })) })), ev: [], meet: 0 };
  Object.keys(chars).forEach((id, i) => { D[id] = i % 3 === 2 ? { state: 'sleep', src: '시연' } : { state: 'rest', task: '다음 일을 기다리는 중', src: '시연', use: { pct: 10 + (i * 17) % 70, label: '이번 주' } }; });
  for (let i = 0; i < 5; i++) demoStep(true);
}
function demoState() {
  const P = D.p.map(p => ({ id: p.id, name: p.name, steps: p.steps, done: p.steps.filter(s => s.s === 'done').length, doing: p.steps.filter(s => s.s === 'doing').length, total: p.steps.length }));
  const m = {}; for (const id in chars) if (!chars[id].m.clone) m[id] = D[id] || { state: 'sleep' };
  return { source: 'demo', updated: new Date().toISOString(), connected: Object.keys(chars), projects: P, members: m, events: D.ev.slice(0, 10) };
}
function demoOrder(text, to, project) {
  const now = new Date().toISOString(), id = 'o' + Date.now().toString(36), name = project || text.slice(0, 14);
  const steps = [['조사', 'research'], ['초안 만들기', 'write'], ['코드 짜기', 'code'], ['그림·표', 'art'], ['검수', 'write'], ['보고', 'deliver']];
  const old = D.p.find(p => p.name === name);
  if (old) steps.forEach(x => { old.steps.push({ t: x[0], s: 'todo', who: '' }); old.k.push(x[1]); });
  else D.p.unshift({ id, name, k: steps.map(s => s[1]), steps: steps.map(s => ({ t: s[0], s: 'todo', who: '' })) });
  const who = D[to] ? to : 'ca';
  D[who] = { state: 'work', kind: 'lead', task: '석스님 명령을 쪼개는 중 — ' + text, project: name, since: now, src: '시연', use: D[who]?.use };
  D.ev.unshift({ at: now, who, text: `${name} 대장으로 명령 받음 — 6단계로 쪼갬` });
  applyData(demoState(), false);
}
function demoStep(quiet) {
  const ids = Object.keys(chars), now = new Date().toISOString();
  ids.forEach(i => { D[i] ??= { state: 'sleep', src: '시연' }; });
  const log = (who, text) => D.ev.unshift({ at: now, who, text });
  const keep = (id, o) => { D[id] = { ...o, use: D[id]?.use || { pct: 20, label: '이번 주' } }; };
  if (!D.meet && Math.random() < .16) {
    const free = ids.filter(id => D[id].state !== 'work').sort(() => Math.random() - .5).slice(0, 4);
    if (free.length >= 3) {
      D.meet = 4 + Math.floor(Math.random() * 3);
      const pj = D.p[Math.floor(Math.random() * D.p.length)];
      free.forEach(id => keep(id, { state: 'meet', kind: 'meet', task: pj.name + ' — 순서 정하는 회의', project: pj.name, since: now, src: '시연' }));
      log(free[0], '회의실로 모임 — ' + pj.name); return;
    }
  }
  if (D.meet && --D.meet === 0) ids.filter(id => D[id].state === 'meet').forEach(id => keep(id, { state: 'rest', task: '회의 끝 — 정리 중', since: now, src: '시연' }));
  const id = ids[Math.floor(Math.random() * ids.length)], st = D[id];
  if (st.state === 'meet') return;
  if (st.state === 'work') {
    const p = D.p.find(x => x.name === st.project), s = p?.steps.find(x => x.t === st.step);
    if (s) s.s = 'done';
    log(id, '끝냄 — ' + st.task);
    if (st.use) st.use.pct = Math.min(99, st.use.pct + 4);
    keep(id, Math.random() < .3 ? { state: 'rest', task: '방금 끝냄 — ' + st.task, project: st.project, since: now, src: '시연' } : { state: 'rest', task: '방금 끝냄 — ' + st.task, project: st.project, since: now, src: '시연' });
  } else if (st.state === 'deliver') {
    keep(id, { state: 'rest', task: '배달 끝', since: now, src: '시연' });
  } else {
    const opts = D.p.flatMap(p => p.steps.map((s, i) => ({ p, s, k: p.k[i] })).filter(x => x.s.s === 'todo'));
    if (!opts.length) { D.p.forEach(p => p.steps.forEach((s, i) => { s.s = i < 1 ? 'done' : 'todo'; })); return; }
    if (st.state === 'sleep' && Math.random() < .5) { keep(id, { state: 'rest', task: '막 일어남', since: now, src: '시연' }); log(id, '일어나 기지개'); return; }
    if (Math.random() < .1) { keep(id, { state: 'sleep', since: now, src: '시연' }); log(id, '휴게실에서 잠깐 잠'); return; }
    if (Math.random() < .08) { keep(id, { state: 'wait', task: '석스님 확인 기다림 — 표지 시안 A·B 중 고르기', since: now, src: '시연' }); log(id, '답을 기다림'); return; }
    const o = opts[Math.floor(Math.random() * opts.length)];
    o.s.s = 'doing'; o.s.who = id;
    const rp = o.k === 'code' ? DREPO.code[Math.floor(Math.random() * DREPO.code.length)] : null;
    keep(id, { state: 'work', kind: o.k, task: o.s.t, step: o.s.t, project: o.p.name, since: now, src: '시연', ...(rp ? { repo: rp[0], files: [rp[1]], why: o.p.name + ' — ' + o.s.t } : {}) });
    if (!quiet) log(id, '맡음 — ' + o.p.name + ' · ' + o.s.t);
  }
}
function setDemo(on, why) {
  demo = on; autoDemo = false; $('#demo').setAttribute('aria-pressed', on);
  clearInterval(demoT);
  if (on) { demoInit(); applyData(demoState(), false); demoT = setInterval(() => { demoStep(); applyData(demoState(), false); }, 3800); if (why) toast(why); }
  else if (lastReal) applyData(lastReal, false); else poll(false);
  renderSrc();
}
$('#demo').addEventListener('click', () => setDemo(!demo));

/* ---------- 새 계정 연결 ---------- */
function nextSprite() {
  const u = Object.values(chars).map(c => c.m.sprite + ':' + (c.m.hue || 0));
  for (const hue of [0, 140, 250, 60]) for (const s of spares) if (!u.includes(s + ':' + hue)) return { sprite: s, hue };
  return { sprite: spares[0], hue: Math.floor(Math.random() * 360) };
}
function addMember(j, arrive) {
  if (chars[j.id]) return chars[j.id];
  const m = { id: j.id, name: j.name, acct: j.acct || '새 계정', sprite: j.sprite || 'new_mint', hue: j.hue || 0, tier: j.tier || '시간', home: j.room || 'research', wake: j.wake || '' };
  roster.push(m);
  const c = makeChar(m);
  if (arrive) {
    c.el.hidden = false; c.x = GATE.x; c.y = GATE.y; c.wave = 1.4; c.room = null;
    burst(GATE.x, GATE.y - 50);
    setTimeout(() => apply(m.id, { state: 'rest', task: '방금 도착 — 휴게실에서 첫 일 기다림', since: new Date().toISOString(), src: '새 계정 연결' }, false), 50);
  }
  return c;
}
function burst(x, y, n = 26) {
  const C = ['#e8775a', '#f2c14e', '#4fae7b', '#7a6ee0', '#3a9bd1'];
  for (let i = 0; i < n; i++) {
    const b = el('div', 'burst', { left: x + 'px', top: y + 'px', background: C[i % 5] }); map.append(b);
    const a = Math.random() * Math.PI * 2, r = 60 + Math.random() * 80;
    b.animate([{ transform: 'translate(0,0) rotate(0)', opacity: 1 }, { transform: `translate(${Math.cos(a) * r}px,${Math.sin(a) * r - 40}px) rotate(${Math.random() * 540}deg)`, opacity: 0 }], { duration: 1100 + Math.random() * 500, easing: 'cubic-bezier(.2,.7,.3,1)' }).onfinish = () => b.remove();
  }
}
function toast(t) { const e = $('#toast'); e.textContent = t; e.classList.add('on'); clearTimeout(toast.k); toast.k = setTimeout(() => e.classList.remove('on'), 3600); }
const LS = 'wr-joins-v1';
const savedJoins = () => { try { return JSON.parse(localStorage.getItem(LS) || '[]'); } catch (e) { return []; } };
$('#connect').addEventListener('click', () => { $('#modal').hidden = false; $('#step1').hidden = false; $('#step2').hidden = true; $('#jname').value = ''; setTimeout(() => $('#jname').focus(), 50); });
$('#jcancel').addEventListener('click', () => { $('#modal').hidden = true; });
$('#jclose').addEventListener('click', () => { $('#modal').hidden = true; });
$('#joinf').addEventListener('submit', e => {
  e.preventDefault();
  const name = $('#jname').value.trim(); if (!name) return;
  const sp = nextSprite(), id = 'n' + Date.now().toString(36);
  const j = { id, name, acct: $('#jtype').value + ' 구독', sprite: sp.sprite, hue: sp.hue, tier: '시간', wake: $('#jwake').value, room: $('#jroom').value, at: new Date().toISOString() };
  const L = savedJoins(); L.push(j); try { localStorage.setItem(LS, JSON.stringify(L)); } catch (e) { /* 이 기기만 */ }
  $('#modal').hidden = true;
  addMember(j, true); renderCards(); fillTo();
  toast(`새 동료 ${name} 도착 — 입구에서 인사하고 휴게실로 갑니다`);
  const kst = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10).replace(/-/g, '');
  const path = `core/workroom/join/${kst}-${id}.json`;
  $('#jgh').href = `https://github.com/hangseokemail-spec/hangseokemail-spec.github.io/new/main?filename=${encodeURIComponent(path)}&value=${encodeURIComponent(JSON.stringify(j, null, 1) + '\n')}`;
  $('#j2msg').textContent = `${name}가 이 기기에서는 바로 들어왔습니다. 다른 기기와 서버 배정에도 올리려면 아래 단추로 깃허브 새 파일 화면을 열고 'Commit changes'를 한 번 누르세요. 그 뒤 서버가 2분 안에 상태 파일에 넣고, ${$('#jwake').value} 길로 깨웁니다.`;
  setTimeout(() => { $('#modal').hidden = false; $('#step1').hidden = true; $('#step2').hidden = false; }, 2600);
});

/* ---------- 시계·돌리기 ---------- */
function clock() { $('#clock').textContent = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date()); }
let last = performance.now(), cardT = 0, tagT = 0, moving = false;
/* 12/19 작업실 점검 ② ②: 거실 소파처럼 붙어 앉으면 이름표가 겹쳐 '아스트라 ᄏ로' 네온'처럼 읽힘 — 보이는 이름표끼리 겹치면 위아래로 비켜 놓음(충돌 검사) */
function untangleTags() {
  const T = [];
  for (const c of Object.values(chars)) {
    if (c.el.hidden) continue;
    const t = c.el.querySelector('.tag');
    if (!t || !t.offsetWidth) continue;   // display:none(쉬는 중 이름표 숨김)은 빼고
    const r = t.getBoundingClientRect(), k = r.width / t.offsetWidth || 1, ty = parseFloat(t.style.getPropertyValue('--ty')) || 0;
    T.push({ t, k, x0: r.left, x1: r.right, y0: r.top - ty * k, y1: r.bottom - ty * k });
  }
  T.sort((a, b) => a.y0 - b.y0 || a.x0 - b.x0);
  const put = [], hit = (a, d) => put.some(b => a.x0 < b.x1 - 1 && a.x1 > b.x0 + 1 && a.y0 + d < b.y1 - 1 && a.y1 + d > b.y0 + 1);
  for (const a of T) {
    const h = a.y1 - a.y0 + 1;
    const d = [0, h, -h, 2 * h, -2 * h, 3 * h].find(v => !hit(a, v)) ?? 0;
    put.push({ x0: a.x0, x1: a.x1, y0: a.y0 + d, y1: a.y1 + d });
    const v = Math.round(d / a.k) + 'px';
    if (a.t.style.getPropertyValue('--ty') !== v) a.t.style.setProperty('--ty', v);
  }
}
function loop(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now;
  let mv = false;
  courierTick(dt);
  for (const id in chars) { const c = chars[id]; if (c.path.length) mv = true; tickChar(c, dt); if (c.dying && c.el.hidden) { c.el.remove(); delete chars[id]; } }
  cardT += dt; tagT += dt;
  if (tagT > .3) { tagT = 0; untangleTags(); }
  if ((moving && !mv) || cardT > 20) { cardT = 0; renderCards(); if (monRoom) renderMon(); }
  moving = mv;
  requestAnimationFrame(loop);
}

async function start() {
  $('#app').hidden = false;
  buildMap(); await loadWalk(); courierInit();
  try { const r = await getJSON('roster.json'); spares = r.spares || []; r.members.forEach(m => { roster.push(m); makeChar(m); }); } catch (e) { toast('명부를 못 읽었어요'); }
  for (const j of savedJoins()) addMember(j, false);
  fit(); new ResizeObserver(fit).observe($('#mapbox'));
  addEventListener('resize', () => { renderTabs(); fit(); });
  clock(); setInterval(clock, 20000);
  renderTabs(); renderSrc(); fillTo(); renderLast(); loadGoals(); setInterval(loadGoals, 120000);
  requestAnimationFrame(loop);
  const q = new URLSearchParams(location.search);
  if (q.has('demo')) setDemo(true); else await poll(true);
  setInterval(() => poll(false), POLL);
  pullOrders(); setInterval(pullOrders, 20000);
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

/* ---------- 아래 상태 줄: 지금 대장 · 계정별 일 · 원주 날씨와 빛 ---------- */
function renderBar() {
  const all = REAL(), L = all.find(c => c.m.leader);
  $('#blead').innerHTML = L ? `${av(L.m)}<b>${esc(NM(L.m.id))}</b><i class="${COL[L.st.state || 'off']}">${SNAME[L.st.state || 'off']}</i>` : '정하지 않음';
  const W = all.filter(c => c.st.state === 'work' && c.st.kind), F = W.filter(isFit);
  const SP = all.filter(hasSpare);
  $('#bfit').innerHTML = (W.length ? `<b>✦ 주특기 맞춤</b> ${F.length}/${W.length}` : '') + (SP.length ? `${W.length ? ' · ' : ''}<b class="sp">⚡ 여유 연산</b> ${SP.map(c => esc(nmOf(c))).join('·')}` : '');
  $('#bfit').title = W.length ? W.map(c => `${nmOf(c)}: ${KNAME[c.st.kind] || c.st.kind}${isFit(c) ? ' ✦' : ' (주특기 ' + (c.m.goodT || '모름') + ')'}`).join('\n') : '';
  const T = [['A', '계정 A'], ['B', '계정 B'], ['구독', '구독 AI'], ['바깥', '바깥 동료']];
  $('#bteams').innerHTML = T.map(([k, n]) => {
    const g = all.filter(c => c.m.team === k); if (!g.length) return '';
    const w = g.filter(c => ['work', 'meet', 'deliver'].includes(c.st.state)).length, x = g.filter(c => c.st.state === 'wait' && !pipeW(c.st)).length, pw = g.filter(c => pipeW(c.st)).length;
    return `<span class="bt"><b>${n}</b> ${g.map(c => `<span class="bdot ${COL[c.st.state || 'off']}" title="${esc(nmOf(c))} — ${SNAME[c.st.state || 'off']}"></span>`).join('')} 일 ${w}${x ? ` · 막힘 ${x}` : ''}${pw ? ` · 통로 대기 ${pw}` : ''}</span>`;
  }).join('');
}
// 원주(37.34, 127.92) 날씨·해 뜨고 지는 시각 → 지도 빛(밤엔 일하는 방만 불이 켜짐), 비·눈 내림
const SKY = { code: null, temp: null, rise: null, set: null, at: 0 };
const WXN = c => c == null ? '' : c === 0 ? '맑음' : c <= 2 ? '구름 조금' : c === 3 ? '흐림' : c <= 48 ? '안개' : c <= 67 || (c >= 80 && c <= 82) ? '비' : c <= 77 || c === 85 || c === 86 ? '눈' : c >= 95 ? '뇌우' : '흐림';
async function loadSky() {
  try {
    const r = await fetch('https://api.open-meteo.com/v1/forecast?latitude=37.34&longitude=127.92&current=temperature_2m,weather_code,is_day&daily=sunrise,sunset&timezone=Asia%2FSeoul&forecast_days=1');
    const j = await r.json();
    Object.assign(SKY, { code: j.current?.weather_code, temp: j.current?.temperature_2m, rise: j.daily?.sunrise?.[0], set: j.daily?.sunset?.[0], at: Date.now() });
  } catch (e) { /* 못 받으면 시각만으로 */ }
  if (Date.now() - SKY.at > 3600000) Object.assign(SKY, { code: null, temp: null, rise: null, set: null });   // 12/19 점검 ④: 1시간 넘게 묵은 날씨는 비움
  paintSky();
}
// 시험: ?T=21:00 · ?T=2026-12-20T04:00 (서울 시각) — 그 시각부터 시계가 흐름 · ?wx=rain|snow|cloud|clear
const TQ = new URLSearchParams(location.search);
const TOFF = (() => { const t = TQ.get('T'); if (!t) return 0; const k = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  const m = /^(\d{4}-\d\d-\d\d)?T?(\d\d):?(\d\d)$/.exec(t); if (!m) return 0; return Date.parse(`${m[1] || k}T${m[2]}:${m[3]}:00+09:00`) - Date.now(); })();
const NOW = () => new Date(Date.now() + TOFF);
const WXQ = { rain: 61, snow: 71, cloud: 3, clear: 0 }[TQ.get('wx')] ?? null;
function paintSky() {
  // 12/19 점검 ④: 서울 시각은 UTC+9 산술로(기기 지역 설정에 기대지 않음), 일출·일몰은 'YYYY-MM-DDTHH:MM'(서울) 글자에서 바로 읽음
  const now = NOW(), k = new Date(now.getTime() + 9 * 3600e3);
  const t = k.getUTCHours() * 60 + k.getUTCMinutes(), m = k.getUTCMonth(), today = k.toISOString().slice(0, 10);
  if (SKY.at && Date.now() - SKY.at > 3600000) Object.assign(SKY, { code: null, temp: null });
  if (SKY.rise && SKY.rise.slice(0, 10) !== today) { SKY.rise = SKY.set = null; if (Date.now() - (paintSky.re || 0) > 300000) { paintSky.re = Date.now(); loadSky(); } }   // 날짜가 바뀌면 일출·일몰 다시 받기
  const hm = s => +s.slice(11, 13) * 60 + +s.slice(14, 16);
  const rise = SKY.rise ? hm(SKY.rise) : [460, 445, 410, 370, 335, 315, 320, 345, 370, 395, 425, 450][m];
  const set = SKY.set ? hm(SKY.set) : [1050, 1080, 1105, 1130, 1155, 1175, 1175, 1150, 1110, 1070, 1035, 1025][m];
  const ph = t < rise - 30 || t > set + 45 ? 'night' : t < rise + 50 ? 'dawn' : t > set - 50 ? 'dusk' : 'day';
  const w = WXN(WXQ != null ? WXQ : SKY.code), wx = /비|뇌우/.test(w) ? 'rain' : /눈/.test(w) ? 'snow' : /흐림|안개/.test(w) ? 'cloud' : '';
  const b = $('#mapbox'); b.className = 'mapbox ph-' + ph + (wx ? ' wx-' + wx : '');
  const PN = { night: '밤', dawn: '새벽', day: '낮', dusk: '저녁' }[ph];
  const mo = paintSun(now, wx);
  $('#bsky').innerHTML = `원주 ${SKY.temp != null ? Math.round(SKY.temp) + '° · ' : ''}${w ? w + ' · ' : ''}${PN}${mo && mo.el > 0 && ph !== 'day' ? ` · 달 ${Math.round(mo.f * 100)}%` : ''}`;
}
// 12/19 석스님 "동서남북 공간처럼, 원주 해 뜨고 지는 데 따라 창가 빛·그림자가 방마다 다르게" — 지도 위쪽이 북, 오른쪽이 동

const WIN = { lead: ['N', 'W'], meet: ['N'], post: ['N'], research: ['N', 'E'], dev: ['W'], lounge: ['S'], waitroom: ['E'], art: ['W', 'S'], media: ['E', 'S'] };
function sunAt(d) {   // NOAA 간이식: 원주 37.34N 127.92E의 해 방위각(북에서 시계 방향)·고도(도)
  const rad = Math.PI / 180, lat = 37.34 * rad, lon = 127.92;
  const jd = d.getTime() / 864e5 + 2440587.5, n = jd - 2451545;
  const L = (280.46 + 0.9856474 * n) % 360, g = ((357.528 + 0.9856003 * n) % 360) * rad;
  const lam = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * rad, eps = (23.439 - 4e-7 * n) * rad;
  const dec = Math.asin(Math.sin(eps) * Math.sin(lam)), ra = Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam));
  const gmst = (280.46061837 + 360.98564736629 * n) % 360, ha = ((gmst + lon) * rad - ra);
  const el = Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(ha));
  const az = Math.atan2(-Math.sin(ha), Math.tan(dec) * Math.cos(lat) - Math.sin(lat) * Math.cos(ha));
  return { az: ((az / rad) + 360) % 360, el: el / rad };
}
// 12/19 석스님 "달이 뜨고 달빛에 의해 빛이 움직이고" — 달 위치·위상(Meeus 47장 줄인 식: 경도 32항·위도 20항·거리, 원주 37.34N 127.92E). 한국천문연구원 월출·월몰과 ±2분(검증 core/b/results/20261220/workroom-house/moon-table.txt)
const MLR = [[0,0,1,0,6288774,-20905355],[2,0,-1,0,1274027,-3699111],[2,0,0,0,658314,-2955968],[0,0,2,0,213618,-569925],[0,1,0,0,-185116,48888],[0,0,0,2,-114332,-3149],[2,0,-2,0,58793,246158],[2,-1,-1,0,57066,-152138],[2,0,1,0,53322,-170733],[2,-1,0,0,45758,-204586],[0,1,-1,0,-40923,-129620],[1,0,0,0,-34720,108743],[0,1,1,0,-30383,104755],[2,0,0,-2,15327,10321],[0,0,1,2,-12528,0],[0,0,1,-2,10980,79661],[4,0,-1,0,10675,-34782],[0,0,3,0,10034,-23210],[4,0,-2,0,8548,-21636],[2,1,-1,0,-7888,24208],[2,1,0,0,-6766,30824],[1,0,-1,0,-5163,-8379],[1,1,0,0,4987,-16675],[2,-1,1,0,4036,-12831],[2,0,2,0,3994,-10445],[4,0,0,0,3861,-11650],[2,0,-3,0,3665,14403],[0,1,-2,0,-2689,-7003],[2,0,-1,2,-2602,0],[2,-1,-2,0,2390,10056],[1,0,1,0,-2348,6322],[2,-2,0,0,2236,-9884]];
const MB = [[0,0,0,1,5128122],[0,0,1,1,280602],[0,0,1,-1,277693],[2,0,0,-1,173237],[2,0,-1,1,55413],[2,0,-1,-1,46271],[2,0,0,1,32573],[0,0,2,1,17198],[2,0,1,-1,9266],[0,0,2,-1,8822],[2,-1,0,-1,8216],[2,0,-2,-1,4324],[2,0,1,1,4200],[2,1,0,-1,-3359],[2,-1,-1,1,2463],[2,-1,0,1,2211],[2,-1,-1,-1,2065],[0,1,-1,-1,-1870],[4,0,-1,-1,1828],[0,1,0,1,-1794]];
function moonAt(d) {
  const rad = Math.PI / 180, lat = 37.34 * rad, lon = 127.92, n = d.getTime() / 864e5 + 2440587.5 - 2451545, T = (n + 69 / 86400) / 36525;   // T는 지구 시(ΔT 69초)
  const Lp = 218.3164477 + 481267.88123421 * T, D = (297.8501921 + 445267.1114034 * T) * rad, Ms = (357.5291092 + 35999.0502909 * T) * rad;
  const Mm = (134.9633964 + 477198.8675055 * T) * rad, F = (93.272095 + 483202.0175233 * T) * rad, E = 1 - 0.002516 * T;
  const A1 = (119.75 + 131.849 * T) * rad, A2 = (53.09 + 479264.29 * T) * rad, A3 = (313.45 + 481266.484 * T) * rad, L = Lp * rad;
  let sl = 3958 * Math.sin(A1) + 1962 * Math.sin(L - F) + 318 * Math.sin(A2), sr = 0;
  let sb = -2235 * Math.sin(L) + 382 * Math.sin(A3) + 175 * Math.sin(A1 - F) + 175 * Math.sin(A1 + F) + 127 * Math.sin(L - Mm) - 115 * Math.sin(L + Mm);
  for (const [a, b, c, f, kl, kr] of MLR) { const x = a * D + b * Ms + c * Mm + f * F, e = Math.abs(b) === 1 ? E : b ? E * E : 1; sl += kl * e * Math.sin(x); sr += kr * e * Math.cos(x); }
  for (const [a, b, c, f, k] of MB) { const e = Math.abs(b) === 1 ? E : b ? E * E : 1; sb += k * e * Math.sin(a * D + b * Ms + c * Mm + f * F); }
  const lam = (Lp + sl / 1e6) * rad, bet = sb / 1e6 * rad, dist = 385000.56 + sr / 1000, ep = (23.439291 - 0.0130042 * T) * rad;
  const ra = Math.atan2(Math.sin(lam) * Math.cos(ep) - Math.tan(bet) * Math.sin(ep), Math.cos(lam));
  const dec = Math.asin(Math.sin(bet) * Math.cos(ep) + Math.cos(bet) * Math.sin(ep) * Math.sin(lam));
  const Tu = n / 36525, H = (280.46061837 + 360.98564736629 * n + 0.000387933 * Tu * Tu + lon) * rad - ra;
  let el = Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(H));
  el -= Math.asin(6378.14 / dist) * Math.cos(el);   // 시차(지구 반지름만큼 달이 낮아 보임)
  const az = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(lat) - Math.tan(dec) * Math.cos(lat)) / rad + 180;   // 북에서 시계 방향
  // 위상: 해와 달 사이 각 → 밝은 비율 f, 삭 0 → 보름 .5 → 다음 삭 1
  const Mo = (357.5291 + 0.98560028 * n) * rad, ls = Mo + (1.9148 * Math.sin(Mo) + 0.02 * Math.sin(2 * Mo) + 0.0003 * Math.sin(3 * Mo)) * rad + 102.9372 * rad + Math.PI;
  const e0 = 23.4397 * rad, sra = Math.atan2(Math.sin(ls) * Math.cos(e0), Math.cos(ls)), sdec = Math.asin(Math.sin(e0) * Math.sin(ls)), sd = 149598000;
  const phi = Math.acos(Math.sin(sdec) * Math.sin(dec) + Math.cos(sdec) * Math.cos(dec) * Math.cos(sra - ra));
  const inc = Math.atan2(sd * Math.sin(phi), dist - sd * Math.cos(phi));
  const ang = Math.atan2(Math.cos(sdec) * Math.sin(sra - ra), Math.sin(sdec) * Math.cos(dec) - Math.cos(sdec) * Math.sin(dec) * Math.cos(sra - ra));
  return { az: (az + 360) % 360, el: el / rad, f: (1 + Math.cos(inc)) / 2, p: 0.5 + 0.5 * inc * (ang < 0 ? -1 : 1) / Math.PI, dist };
}
// 아스트라 빛 설계(core/agents/tasks/out/20261219-gpt-작업실-달빛.gpt.md) — [색, 불투명도]: ov 덮개(multiply) · win 창빛 · pool 바닥 웅덩이 · sh 그림자 · land 바깥 땅 덮개
const LIGHT = {
  day:   { ov: ['#FFF3DB', .04], win: ['#FFF1CE', .34], pool: ['#FFE4A3', .48], sh: ['#493C32', .22], land: ['#FFF3DB', 0] },
  dusk:  { ov: ['#E9A078', .14], win: ['#FFB879', .42], pool: ['#FFAB62', .52], sh: ['#593949', .26], land: ['#E9A078', .30] },
  dawn:  { ov: ['#A5AED1', .16], win: ['#E2DFFF', .26], pool: ['#FFD9BC', .24], sh: ['#454963', .15], land: ['#A5AED1', .32] },
  // 밤 덮개: 아스트라 .28·.32(상한)는 12/19 점검 인계 화면 비교('42%도 밤인데 밝음')보다 밝아 multiply .62·.70으로(옛 보통 덮개 .62와 비슷한 어둠, 달 뜬 밤이 더 밝고 푸름) — 글자·캐릭터는 덮개 위라 그대로 또렷
  moon:  { ov: ['#293858', .62], win: ['#C5DBFF', .20], pool: ['#B7D2FF', .32], sh: ['#192541', .12], land: ['#293858', .62] },
  dark:  { ov: ['#222D49', .70], win: ['#91AAD5', .05], pool: ['#B7D2FF', 0], sh: ['#192541', 0], land: ['#222D49', .72] }
};
const HX = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const MIXC = (a, b, t) => '#' + HX(a).map((v, i) => Math.round(v + (HX(b)[i] - v) * t).toString(16).padStart(2, '0')).join('');
const SM = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const MIXL = (A, B, t) => { const o = {}; for (const k in A) o[k] = [MIXC(A[k][0], B[k][0], t), A[k][1] + (B[k][1] - A[k][1]) * t]; return o; };
function lightAt(sun, M) {   // 해 고도·달빛 세기 M → 다섯 때 사이를 smoothstep으로 이음(지는 해: 낮 → +10°~0° 노을 → 0°~−8° 밤, 뜨는 해는 새벽)
  const tw = sun.az < 180 ? LIGHT.dawn : LIGHT.dusk;
  const N = MIXL(LIGHT.dark, LIGHT.moon, M);
  N.win[1] = 0.05 + 0.15 * M;
  if (sun.el >= 10) return LIGHT.day;
  if (sun.el >= 0) return MIXL(tw, LIGHT.day, SM(0, 10, sun.el));
  if (sun.el >= -8) return MIXL(N, tw, SM(-8, 0, sun.el));
  return N;
}
// 하늘색(해 고도 따라): 밤 남색 → 여명(보라·분홍) → 아침·노을 금빛 → 낮 파랑. [위, 지평선]
const SKYC = [[-18, '#0a1230', '#18244a'], [-12, '#141d48', '#3a3a6c'], [-6, '#2e3d7c', '#c98a8e'], [0, '#4f68a8', '#f4a77e'], [6, '#6b9ad4', '#ffcf9c'], [14, '#4f8fd8', '#bfdcf3']];
function skyAt(el, dusk) {
  let i = 0; while (i < SKYC.length - 2 && el > SKYC[i + 1][0]) i++;
  const [a, b] = [SKYC[i], SKYC[i + 1]], t = SM(a[0], b[0], el);
  let top = MIXC(a[1], b[1], t), hor = MIXC(a[2], b[2], t);
  if (dusk && el < 8) hor = MIXC(hor, '#ff8a5c', 0.35 * SM(8, 0, el) * SM(-10, -2, el));   // 노을은 여명보다 붉게
  return [top, hor];
}
function buildScene() {
  const b = $('#mapbox'); if (!b || $('#scene')) return;
  const s = el('div', 'scene'); s.id = 'scene'; s.setAttribute('aria-hidden', 'true');
  // 원주 느낌 풍경(실제 장소·사람 없음): 먼 산 능선 · 낮은 산 · 먼 아파트 · 들
  const apt = [[70, 34], [100, 46], [128, 40], [560, 38], [590, 52], [622, 44], [652, 36], [860, 42], [890, 50]].map(([x, h]) =>
    `<rect class="ap" x="${x}" y="${120 - h}" width="24" height="${h}"/>` + Array.from({ length: Math.floor(h / 9) }, (_, r) => [4, 11, 18].map(c => (x * 7 + r * 13 + c * 5) % 3 ? '' : `<rect class="aw" x="${x + c}" y="${120 - h + 4 + r * 9}" width="3" height="3"/>`).join('')).join('')).join('');
  s.innerHTML = `<div class="sk"></div><div class="glow"></div><div class="stars"></div><div class="cl"></div>
  <div class="orb sun"></div><svg class="orb moon" viewBox="-12 -12 24 24"><circle r="10" class="md"/><path class="ml"/></svg>
  <svg class="land" viewBox="0 0 1000 140" preserveAspectRatio="xMidYMax slice">
    <path class="m1" d="M0 96 L60 78 120 86 190 62 260 74 330 58 410 72 470 60 540 76 620 54 700 70 770 60 840 74 920 58 1000 72 V140 H0Z"/>
    <path class="m2" d="M0 112 Q80 88 160 104 T320 100 T480 108 T640 98 T800 106 T1000 100 V140 H0Z"/>${apt}
    <path class="m3" d="M0 126 Q120 112 240 124 T500 122 T760 126 T1000 120 V140 H0Z"/>
  </svg><div class="gnd"></div>`;
  b.prepend(s);
}
function moonPath(p, f) {   // 밝은 쪽 반원 + 경계 타원(반지름 |cos 2πp|·r) — 차는 달은 오른쪽이 밝음
  const r = 10, k = Math.cos(2 * Math.PI * p), rx = Math.abs(k) * r, wax = p < 0.5;
  return `M0 -${r} A${r} ${r} 0 0 ${wax ? 1 : 0} 0 ${r} A${rx.toFixed(2)} ${r} 0 0 ${(k > 0) === wax ? 0 : 1} 0 -${r}Z`;
}
function paintSun(now, wx) {
  const sun = sunAt(now), { az, el: ev } = sun, m = $('#map'), B = $('#mapbox'); if (!m) return;
  const mo = moonAt(now);
  LAMP.on = ev < 0 || /[?&]lamp=1/.test(location.search);
  const cloud = wx === 'rain' || wx === 'snow' ? 0.25 : wx === 'cloud' ? 0.5 : 1;
  // 달빛 세기 M(아스트라 식): 고도·남쪽에 있는 정도·위상, 해가 지고 난 뒤에만, 구름이면 약하게
  const M = ev < 0 ? Math.pow(Math.max(0, Math.sin(mo.el * Math.PI / 180)), 0.7) * Math.max(0, Math.cos((mo.az - 180) * Math.PI / 180) * 0.6 + 0.4) * Math.pow((1 - Math.cos(2 * Math.PI * mo.p)) / 2, 1.5) * cloud * SM(-2, -8, ev) : 0;
  const Lt = lightAt(sun, M);
  B.classList.toggle('moonlit', M > 0.08);
  for (const k of ['ov', 'win', 'pool', 'sh', 'land']) { B.style.setProperty('--' + k + 'C', Lt[k][0]); B.style.setProperty('--' + k + 'A', Lt[k][1].toFixed(3)); }
  const I = ev <= -4 ? 0 : Math.min(1, Math.max(0, (ev + 4) / 26)) * cloud;   // 해가 낮을수록 약하게, 흐리면 더 약하게
  const low = ev < 12;   // 해 뜰 무렵·질 무렵은 주황빛
  // 그림자: 낮엔 해 반대쪽, 달 뜬 밤엔 달 반대쪽으로 옅게
  const nightL = ev <= 0 && M > 0.05, src = nightL ? mo : sun, se = Math.max(src.el, 6);
  const sh = (src.az + 180) * Math.PI / 180, len = src.el > 1 ? Math.min(26, 7 / Math.tan(se * Math.PI / 180)) : 0;
  const dx = Math.sin(sh), dy = -Math.cos(sh) * 0.55;   // 그림자는 빛 반대쪽(사선 위에서 보니 남북은 납작하게)
  m.style.setProperty('--sunA', ((az + 180) % 360).toFixed(0) + 'deg');
  m.style.setProperty('--sunI', I.toFixed(2));
  m.style.setProperty('--sunC', low ? '#ffae6a' : '#fff0c0');
  m.style.setProperty('--shx', (dx * len * 0.5).toFixed(1) + 'px');
  m.style.setProperty('--shy', (dy * len * 0.5).toFixed(1) + 'px');
  m.style.setProperty('--sha', (Math.atan2(dy, dx) * 180 / Math.PI).toFixed(0) + 'deg');
  m.style.setProperty('--shw', (24 + len).toFixed(0) + 'px');
  m.style.setProperty('--sho', ev > 0 ? (0.15 + I * 0.25).toFixed(2) : nightL ? (0.12 + 0.18 * M).toFixed(2) : '0');   // 해가 지면 그림자 0, 달 뜬 밤은 옅게
  m.style.setProperty('--shc', Lt.sh[0]);
  // 남쪽 발코니 유리문으로 든 빛이 거실 바닥에 길게 눕는다 — 낮엔 햇빛, 달 뜬 밤엔 위상만큼 푸른 달빛(방위 따라 기울기)
  let p = $('#sunpool'); if (!p) { p = el('div', 'sunpool'); p.id = 'sunpool'; m.append(p); }
  const L = ev > 0 ? sun : mo, south = Math.cos((L.az - 180) * Math.PI / 180);
  const reach = L.el > 0 && south > 0 ? Math.min(230, 60 / Math.tan(Math.max(L.el, 8) * Math.PI / 180)) : 0;
  p.style.height = reach.toFixed(0) + 'px';
  p.style.transform = `skewX(${(-Math.sin((L.az - 180) * Math.PI / 180) * 38).toFixed(0)}deg)`;
  p.style.opacity = (ev > 0 ? (south > 0 ? I * south : 0) : Math.min(1, south > 0 ? 2.2 * M * south : 0)).toFixed(2);
  p.style.setProperty('--pc', Lt.pool[0]);
  // 창빛: 빛(해, 밤엔 달)을 마주 보는 창이 있는 방만 그 벽 쪽에서 번짐 — 아침엔 동쪽 방, 오후엔 서쪽 방, 달 뜬 밤엔 차가운 빛
  const sx = Math.sin(L.az * Math.PI / 180), sy = -Math.cos(L.az * Math.PI / 180);
  const direct = ev > 0 ? cloud * Math.min(1, ev / 5) : Math.min(1, M * 1.6);
  const NRM = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] }, POS = { N: '50% 0%', E: '100% 50%', S: '50% 100%', W: '0% 50%' };
  for (const r of ROOMS) {
    if (!r.el) continue;
    let g = r.el.querySelector('.sunlt'); if (!g) { g = el('i', 'sunlt'); r.el.prepend(g); }
    let best = 0, side = null;
    for (const w of WIN[r.id] || []) { const f = Math.max(0, NRM[w][0] * sx + NRM[w][1] * sy); if (f > best) { best = f; side = w; } }
    const a = ev > 0 ? best * direct * (0.55 + 0.45 * (1 - Math.min(1, ev / 40))) : best * direct * Lt.win[1] / 0.2 * 0.6;   // 낮게 깊이 들어오는 겨울 해가 더 진함 · 달빛은 창빛 세기만큼
    g.style.opacity = a.toFixed(2);
    if (side) g.style.background = `radial-gradient(ellipse at ${POS[side]},${ev > 0 ? (low ? '#ffb56e' : Lt.win[0]) : Lt.win[0]} 0%,transparent 70%)`;
  }
  paintScene(sun, mo, M, wx, Lt);
  B.title = `원주 해 — 방위 ${az.toFixed(0)}°, 높이 ${ev.toFixed(0)}° · 달 — 방위 ${mo.az.toFixed(0)}°, 높이 ${mo.el.toFixed(0)}°, 밝은 쪽 ${Math.round(mo.f * 100)}%`;
  return mo;
}
// 바깥 풍경: 하늘(해 고도), 해·달(실제 방위·고도 — 화면 오른쪽 동, 가운데 남, 왼쪽 서), 별, 구름·비·눈, 창 칸에 비치는 하늘
function paintScene(sun, mo, M, wx, Lt) {
  buildScene(); const s = $('#scene'), B = $('#mapbox'); if (!s) return;
  const cl = wx === 'rain' ? 0.8 : wx === 'snow' ? 0.65 : wx === 'cloud' ? 0.55 : 0;
  let [top, hor] = skyAt(sun.el, sun.az >= 180);
  const dim = SM(-10, 8, sun.el);   // 흐린 하늘의 회색도 밤엔 어둡게
  if (cl) { top = MIXC(top, MIXC('#2a3040', '#8c95a6', dim), cl); hor = MIXC(hor, MIXC('#353b4c', '#b9c0ca', dim), cl); }
  s.style.setProperty('--skT', top); s.style.setProperty('--skH', hor);
  const X = a => 50 + Math.max(-1.15, Math.min(1.15, (180 - a) / 100)) * 42;   // 방위 → 화면 가로 %(남 180° 가운데)
  const H = Math.max(0, parseFloat(getComputedStyle(B).getPropertyValue('--hz')) || 0);
  const Y = e => H - Math.min(1, e / 38) * (H - 24);   // 고도 → 지평선 위 높이
  const so = s.querySelector('.sun'), mn = s.querySelector('.moon');
  so.style.left = X(sun.az) + '%'; so.style.top = Y(sun.el) + 'px'; so.style.opacity = sun.el > -2 ? (1 - cl * 0.85).toFixed(2) : '0';
  so.style.background = sun.el < 8 ? 'radial-gradient(circle,#fff4d6 0 38%,#ffb35c 40%,#ff8a3d00 72%)' : 'radial-gradient(circle,#fffbe8 0 38%,#ffe38a 40%,#ffd56a00 72%)';
  mn.style.left = X(mo.az) + '%'; mn.style.top = Y(mo.el) + 'px';
  mn.style.opacity = mo.el > -1 ? ((sun.el > 0 ? 0.55 : 1) * (1 - cl * 0.8)).toFixed(2) : '0';
  mn.querySelector('.ml').setAttribute('d', moonPath(mo.p, mo.f));
  const g = s.querySelector('.glow');   // 해가 지평선 가까이 있을 때 그쪽 하늘이 달아오름
  g.style.left = X(sun.az) + '%'; g.style.opacity = (SM(-14, -4, sun.el) * SM(14, 2, sun.el) * (1 - cl * 0.7)).toFixed(2);
  g.style.setProperty('--gc', sun.az < 180 ? '#ffc6a0' : '#ff9a5c');
  s.querySelector('.stars').style.opacity = (SM(-4, -12, sun.el) * (1 - cl) * (1 - 0.5 * M)).toFixed(2);
  s.querySelector('.cl').style.opacity = cl.toFixed(2);
  s.style.setProperty('--lights', SM(2, -6, sun.el).toFixed(2));   // 먼 아파트 창에 불
  // 바깥 땅 색: 낮 색에 land 덮개(아스트라 multiply 값)를 직접 곱함 — 하늘·해·달은 덮지 않게
  const [lc, la] = Lt.land, T = HX(lc), MUL = h => '#' + HX(h).map((v, i) => Math.round(v * (1 - la + la * T[i] / 255)).toString(16).padStart(2, '0')).join('');
  const sn = wx === 'snow', C = { m1: '#8fa2a8', m2: '#62805c', m3: sn ? '#e6eaee' : '#8c955f', ap: '#d8d8d2' };
  for (const k in C) s.querySelectorAll('.land .' + k).forEach(e => e.style.fill = MUL(C[k]));
  const G = sn ? ['#e6eaee', '#dde2e6', '#d4dadf'] : ['#8c955f', '#7e8a5a', '#74825a'];
  s.querySelector('.gnd').style.background = `repeating-linear-gradient(172deg,#ffffff06 0 26px,#00000006 26px 52px),linear-gradient(180deg,${MUL(G[0])},${MUL(G[1])} 30%,${MUL(G[2])})`;
  // 창 칸(대장실·회의실 북쪽 창)에 그 하늘이 비침 — 밤에 일하는 친구가 있으면 따뜻한 전등빛이 조금
  const map = $('#map');
  for (const [id, x0, y0, x1, y1] of [['lead', 252, 139, 326, 191], ['meet', 454, 139, 526, 191]]) {
    let w = map.querySelector(`.wpane[data-room="${id}"]`);
    if (!w) { w = el('i', 'wpane', { left: x0 + 'px', top: y0 + 'px', width: (x1 - x0) + 'px', height: (y1 - y0) + 'px' }); w.dataset.room = id; map.append(w); }
    const lit = RM[id]?.el?.classList.contains('lit') && sun.el < 2;
    w.style.background = `linear-gradient(180deg,${top},${hor})`;
    w.style.boxShadow = lit ? 'inset 0 0 14px 4px #ffcf7aaa' : 'none';
  }
}
if (!$('#mapbox .sky')) { $('#mapbox').append(el('div', 'sky')); $('#mapbox').append(el('div', 'wx')); }
loadSky(); setInterval(loadSky, 30 * 60000); setInterval(paintSky, 60000);

})();
