/* AI 연합 작업실 2판 — 가운데 내려다본 지도, 둘레 방 카드, 방 모니터, 명령 칸, 프로젝트 탭, 새 계정 연결.
   상태 원본: core/workroom/build_state.py가 만든 state.json(공개 허브 기록만, 순서 코드). 없거나 '시연'이면 시연 엔진.
   명령: POST /api/workroom/order(비공개 장부로 대장에게) — 길이 아직 없으면 텔레그램 「연합 작전 중계」 방에 붙일 글로 복사. 공개 허브에는 쓰지 않는다. */
(() => {
'use strict';
const $ = s => document.querySelector(s);
// 상태는 잠금 뒤 서버 길 하나만 읽는다. 공개 state.json은 12/18에 멈춘 사본이라, 서버가 한 번 흔들릴 때마다 화면이 옛것으로 바뀌었다(12/22 고침). 내 컴퓨터 시험만 파일로.
const STATE_URLS = ['/api/workroom/state', '/core/workroom/state.json'];
let srcErr = '';   // 마지막 조회가 실패한 까닭(성공하면 빈칸)
const POLL = 8000;   // 12/18 석스님 "언제나 실시간으로" — 잠금 뒤 서버가 물을 때마다 실행기 기록을 얹어 줌
const LOCAL = /^(localhost|127\.|0\.0\.0\.0|$)|\.test$/.test(location.hostname) || location.protocol === 'file:';

/* ---------- 지도: 1층 전원주택 house-1(12/19 석스님 "공간에 대한 부분은 한번만 제대로 세팅") ----------
   정본 = house1/house.json(아스트라 공간 확정 명세 — 방·문 11·창 16·자리 55·가구·길) + house1/house.js(길·문·창빛·조명) + house1/sky.js(원주 해·달).
   화면 좌표 = 바닥 좌표를 평행 투영(X=x, Y=432+0.85(y−432)−0.527z)한 값(1152×864). 그림 img/house1/whole.webp는 Y 64.8~799.2 자리에 놓인다.
   캐릭터 c.x·c.y는 화면 좌표, 길 찾기·문·재실은 바닥 좌표(toF·toS로 오감). 방 상자·자리·문·창 값은 여기서 다시 적지 않는다.
   바라보는 쪽: B 뒤 · F 앞 · P 옆(오른쪽) · PR 옆(왼쪽) · S 서서, 끝에 R이 붙으면 좌우 뒤집기 */
const MW = 1152, MH = 864;
const VIEW0 = { x: 110, y: -46, w: 932, h: 848 };   // 12/20 석스님 "집 크기가 화면에서 1/2보다는 컸으면" — 집 폭에 맞춰 당김, 마당 양끝은 화면 밖으로
let VIEW = VIEW0;
/* 12/20 석스님 "해·달도 실제 같이, 높이감도 … 전구처럼 수평으로 돌면 이상함": 화면 위쪽 = 남쪽(왼쪽 동·오른쪽 서). 우리가 남쪽 하늘을 바라보며 집을 내려다보는 시점이라
   해·달이 먼 산 위에 실제 방위·고도 그대로 뜨고, 그림자는 우리 쪽(북)으로 떨어진다. 0으로 바꾸면 위쪽 = 북 */
const TOP = 180;
const Yp = (y, z) => 432 + 0.85 * (y - 432) - Math.sqrt(1 - 0.85 * 0.85) * (z || 0);
const GATE = { x: 1002, y: Yp(362) };   // 현관 안쪽(새 계정이 나타나는 자리)
const ROOMS = [['meet', '회의실'], ['post', '우편함'], ['research', '리서치실'], ['dev', '개발실'], ['lounge', '거실'], ['waitroom', '대기실'], ['art', '승인실'], ['media', '창작실']].map(([id, name]) => ({ id, name, box: [0, 0, 1, 1], seats: [] }));
const RM = Object.fromEntries(ROOMS.map(r => [r.id, r]));
let HE = null, BLK = [];   // 집 엔진 · 앞을 가리는 가구(화면 상자)
const FRONT = {};   // 12/21 자리 id → 앉은 친구 앞에 오는 조각(원화 등받이·쿠션 외곽선, house.json front · 지도 화면 px)
/* 외곽선을 꼭짓점 x마다 세로 기둥으로 나눔 → [x0, x1, 위y(x0), 위y(x1), 아래y(x0), 아래y(x1)] */
function frontCols(P) {
  const xs = [...new Set(P.map(p => p[0]))].sort((a, b) => a - b), out = [];
  for (let i = 0; i < xs.length - 1; i++) {
    const a = xs[i], b = xs[i + 1], E = [];
    P.forEach((p, j) => { const q = P[(j + 1) % P.length], lo = Math.min(p[0], q[0]), hi = Math.max(p[0], q[0]); if (lo > a || hi < b || lo === hi) return; const at = x => p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0]); E.push([at(a), at(b)]); });
    E.sort((u, v) => u[0] + u[1] - v[0] - v[1]);
    for (let k = 0; k + 1 < E.length; k += 2) out.push([a, b, ...E[k], ...E[k + 1]]);
  }
  return out;
}
const toS = (x, y) => [x, Yp(y)], toF = (x, y) => HE.unproj(x, y);
const DECK = [[658, 734], [620, 724], [540, 722]];   // 거실 자리가 다 차면 발코니
async function loadHouse() {
  let m = null;
  for (let i = 0; !m; i++) {   // 도면 없이는 걷지 않는다(명세: 직선 점프 금지) — 받을 때까지 다시
    try { const r = await fetch('house1/house.json?v=8'); if (r.ok) m = await r.json(); } catch (e) { /* 다시 */ }
    if (!m) { if (i === 2) toast('집 도면을 다시 받는 중입니다'); await new Promise(f => setTimeout(f, Math.min(8000, 800 * (i + 1)))); }
  }
  HE = HOUSE1.create(m, { top: TOP, garden: window.GARDEN ? GARDEN.footprints() : [] });   // 정원 칸은 걷기 도면에서 막힘
  const SPOT = { media1: 'piano', media2: 'edit', media3: 'cam', media4: 'mic', media6: 'easel' };   // 12/21 창작실 이젤
  for (const r of ROOMS) {
    const [x0, y0, x1, y1] = m.rooms[r.id].rect;
    r.north = y0 === 176; r.box = [x0, Yp(y0, r.north ? m.wallHeight : 0), x1, Yp(y1)];
    r.auto = m.seats.filter(q => q.room === r.id).map(q => q.auto || '');   // 저절로 나오는 의자(seats.js)
    r.seats = m.seats.filter(q => q.room === r.id).map(q => { const [fx, fy] = toS(...q.foot), [ax, ay] = toS(...q.approach);
      return [fx, fy, q.face, SPOT[q.id] || q.kind, q.face !== 'S' ? undefined : /서/.test(q.look) ? -1 : /동/.test(q.look) ? 1 : undefined, q.cut, q.face === 'S' ? undefined : [ax - fx, ay - fy], q.lift, q.id]; });   // 7 = 자리별 높이 맞춤(house.json lift, 12/20 떠 있음 3) · 8 = 자리 id
  }
  for (const f of DECK) RM.lounge.seats.push([...toS(...f), 'S', 'deck', 1]);
  for (const q of m.seats) if (q.front) FRONT[q.id] = q.front.flatMap(frontCols);
  BLK = HE.blocks.map(b => ({ x0: b.rect[0], x1: b.rect[2], y0: Yp(b.rect[1], b.h), y1: Yp(b.rect[3]), chair: b.chair, r: b.rect, id: b.id }));
}
const KROOM = { code: 'dev', research: 'research', write: 'dev', art: 'media', archive: 'research', meet: 'meet', deliver: 'lounge', lead: 'meet', school: 'dev', media: 'media', post: 'post', broadcast: 'post' };   // 12/19 방송실 → 우편함(옛 보고 broadcast도 우편함)
const KNAME = { code: '코드', research: '조사', write: '글', art: '그림', archive: '자료', meet: '회의', deliver: '배달', lead: '나누기', school: '학교', media: '음악·영상', ask: '석스님께 물음', post: '편지·전달', broadcast: '편지·전달' };
const SNAME = { sleep: '자는 중', work: '일하는 중', meet: '회의 중', rest: '쉬는 중', wait: '답 기다림', deliver: '배달 중', off: '연결 전' };
const COL = { sleep: 'c-sleep', work: 'c-work', meet: 'c-meet', rest: 'c-rest', wait: 'c-wait', deliver: 'c-deliver', off: 'c-off' };
const LAMP = {}; let OCC = {};   // 방마다 지금 전등 밝기(0~1) · 실제 선 자리로 센 재실(문·전등이 씀)
const ORDER_L = ['meet', 'research', 'dev', 'lounge', 'waitroom', 'art', 'post', 'media'];
const MCOL = ['#e8775a', '#d9a035', '#7a6ee0', '#3a9bd1', '#4fae7b', '#5b7bd9', '#c85fa0', '#2fa59a', '#8a7c70', '#b5644a', '#6a9a3a', '#d65a5a', '#9a6ad6', '#3a8a9b'];
const mcol = id => { const i = roster.findIndex(m => m.id === id); return id === 'me' ? '#f2c14e' : MCOL[(i < 0 ? 0 : i) % MCOL.length]; };

/* ---------- 상태 ---------- */
let roster = [], spares = [], chars = {}, sel = null, tab = 'all', data = null, demo = false, demoT = null, lastReal = null, monRoom = null, autoDemo = false, pollSeq = 0;
/* 12/19 점검 ④(아스트라 ⑫·석스님 '모니터링 전용') — 명령·대장 바꾸기·시키기·받아쓰기 모두 막고 api()도 쓰기 차단(새 계정 연결 단추는 그대로) */
const MONITOR_ONLY = true;
const seatUse = {};
const ANSWERED = new Set();   // 승인실에서 이 기기가 이미 고른 질문(서버 다음 상태가 올 때까지 서류판 분신을 다시 세우지 않음)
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
    const tl = el('div', 'tl', { left: (x0 + (x1 - x0) * ({ dev: .82, art: .82, media: .8, waitroom: .18 }[r.id] || .5)) + 'px', top: (y0 + (r.north ? 1 : 5)) + 'px' }, esc(r.name) + '<em></em>'); tl.dataset.room = r.id; r.tl = tl; map.append(tl); tl.addEventListener('click', e => { e.stopPropagation(); zoomTo(r.id); });
    d.addEventListener('click', e => { e.stopPropagation(); zoomed === r.id ? openMon(r.id) : zoomTo(r.id); });
    d.addEventListener('mouseenter', () => hov(r.id, true)); d.addEventListener('mouseleave', () => hov(r.id, false));
    r.el = d; map.append(d);
  }
  buildDoors();
  // 12/19 석스님 "오늘 끝·입구 창구는 뺌" — 입구·창구 띠와 '오늘 끝' 진열장은 만들지 않음(점검 ② ⑤)
  const mb = el('div', 'mbox', null, '<span>📮</span><b></b>'); mb.id = 'mbox'; mb.hidden = true; mb.dataset.textfit = 'off'; map.append(mb);
  mb.addEventListener('click', e => { e.stopPropagation(); const L = REAL().filter(needsMe); toast(L.length ? '석스님 손 필요: ' + L.map(c => `${nmOf(c)} — ${c.st.waiting_on || c.st.task}`).join(' · ') : '석스님 손이 필요한 일은 없습니다'); });
}
// 방을 누르면 그 방 문을 열고 들여다보듯 가까이(다시 누르면 그 방 자세히), 빈 곳·✕는 전체로
let zoomed = null;
function zoomTo(id) {
  if (id && zoomed === id) return;
  zoomed = id; map.classList.toggle('zoom', !!id); map.dataset.zoom = id || '';
  if (id) {
    const [x0, y0, x1, y1] = RM[id].box, w = x1 - x0, h = y1 - y0, cw = Math.max(w * 1.25, 300), ch = Math.max(h * 1.25, 220);
    VIEW = { x: (x0 + x1) / 2 - cw / 2, y: (y0 + y1) / 2 - ch / 2, w: cw, h: ch };
    if (!$('#zoomx')) { const b = el('button', 'zoomx', null, '← 집 전체'); b.id = 'zoomx'; b.type = 'button'; b.addEventListener('click', e => { e.stopPropagation(); zoomed = null; VIEW = VIEW0; map.classList.remove('zoom'); b.remove(); fit(); }); $('#mapbox').append(b); }
  } else { VIEW = VIEW0; $('#zoomx')?.remove(); }
  fit();
}
function fit() {
  const b = $('#mapbox'), V = VIEW, s = Math.min(b.clientWidth / V.w, b.clientHeight / V.h);
  const oy = (b.clientHeight - V.h * s) * (zoomed ? .5 : .97) - V.y * s;   // 남는 높이는 하늘로 — 해·달의 높이가 보이게
  map.style.transform = `translate(${(b.clientWidth - V.w * s) / 2 - V.x * s}px,${oy}px) scale(${s})`; FIT = { x: (b.clientWidth - V.w * s) / 2 - V.x * s, y: oy, s };
  map.style.setProperty('--zs', (1 / s).toFixed(3));   // 이름표는 확대해도 화면에서 같은 크기
  b.style.setProperty('--hz', Math.round(oy + 70 * s) + 'px');   // 바깥 풍경: 지평선은 마당 북쪽 끝(y≈65) — 확대하면 위로 밀려 하늘이 사라짐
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
const SEAT_LIFT = { P: -6, PR: -6 };   // 자리 방향별 앉은 그림 높이 맞춤(지도 px) — 원화에서 잰 앉는 면(리서치·회의실 옆 의자: 자리 점보다 5~7px 위)
const SIT_EMO = { dance: 'joy', wave: 'joy', nod: 'think', idle: 'idle', stretch: 'joy', point: 'talk', take: 'talk', yawn: 'think', cocoa: 'cocoa' };
const SIT_FPS = { type: 3, talk: 2.5, teach: 2.5, sing: 2.5, joy: 3, type_f: 1 };
const PULL = { B: [0, 13], BR: [0, 13], F: [0, -11], FR: [-12, -4], P: [-13, 0], PR: [13, 0] };   // 의자를 빼는 쪽(탁자 반대쪽)으로 한 걸음
// 12/19 석스님 "발이 움직여야지 — 부족한 그림은 힉스필드로": 여섯째 아틀라스 img/ch/<캐릭터>-d.webp
// 0~3 앞으로 걸어옴(아래로) 4~7 뒤로 걸어감(위로) 8~11 옆모습 앉기(타자·말·가만·쓰기, 오른쪽 보기)
const DWALK = new Set();   // -d 아틀라스가 실제로 있는 캐릭터(받아 보고 채움)
// 12/20 석스님 "앉아서 일하는 장면도 조금 다양하게" — 여덟째 아틀라스 img/ch/<캐릭터>-s.webp(앉은 채 딴짓·생각, 힉스필드)
// 0~5 옆모습(오른쪽 보기): 커피 · 책 · 기지개 · 턱 괴기 · 전화 · 웃으며 손뼉 / 6~11 뒷모습: 커피 · 기지개 · 머리 긁기 · 전화 · 뒤로 기대 깍지 · 무릎 위 수첩
const SSET = new Set();   // -s 아틀라스가 실제로 있는 캐릭터
const SIT_X = { P: { work: [0, 3, 2, 4], read: [1, 0, 3], talk: [5, 4], idle: [0, 3, 2], think: [3, 0] }, B: { work: [6, 8, 10, 7, 11], read: [11, 6, 10], talk: [9], idle: [6, 10, 7], think: [10, 8] } };
function sitExtra(c, side) {   // 지금 끼울 딴짓 그림 번호(-s), 없으면 -1 — 사람마다 때를 달리하고 같은 그림이 이어지지 않게 돌아가며
  if (!SSET.has(c.m.sprite) || c.sitT > 0) return -1;
  const p = c.pose, g = /^(type|check|draw|grade)$/.test(p) ? 'work' : p === 'read' ? 'read' : /^(talk|teach|joy|sing)$/.test(p) ? 'talk' : p === 'think' ? 'think' : p === 'idle' && !c.fun ? 'idle' : '';
  if (!g) return -1;
  const L = SIT_X[side ? 'P' : 'B'][g], id = c.m.id, T = c.t + (id.charCodeAt(0) % 7) * 1.7 + id.length * 3.1, cyc = T % 28, n = Math.floor(T / 28);
  if (g === 'work' || g === 'read') return cyc >= 15 && cyc < 18.5 ? L[(2 * n) % L.length] : cyc >= 22 && cyc < 25 ? L[(2 * n + 1) % L.length] : -1;
  if (g === 'talk') return cyc >= 20 && cyc < 23 ? L[n % L.length] : -1;
  if (g === 'think') return cyc < 12 ? L[n % L.length] : -1;
  return cyc >= 10 && cyc < 16 ? L[n % L.length] : -1;
}
const sheetUrl = (m, n) => n === 8 ? `img/ch/${m.sprite}-s.webp` : n === 7 ? `img/ch/${m.sprite}-m.webp` : n === 6 ? `img/ch/${m.sprite}-d.webp` : n === 5 ? `img/ch/${m.sprite}-i.webp` : n === 4 ? `img/ch/${m.sprite}-w.webp` : n === 3 ? `img/ch/${m.sprite}-c.webp` : n === 2 ? `img/ch/${m.sprite}-b.webp` : `img/ch/${m.sprite}.webp`;
const spriteUrl = m => `img/ch/${m.sprite}.webp`;
const sprite2Url = m => `img/ch/${m.sprite}-b.webp`;
const MEDIA_RE = /노래|음악|음원|작곡|작사|가사|수노|suno|멜로디|bgm|배경 ?음악|효과음|영상|쇼츠|뮤비|비디오|렌더|render|ffmpeg|자막|촬영|\bfilm\b|video|music|movie/i;
const REVIEW = /검수|검토|점검|확인|리뷰|review|시각|판정/i;
function poseOf(c, st) {   // 일의 종류·상태 → 동작
  const s = st.state || 'off', t = String(st.task || '');
  if (s === 'sleep') return 'sleep';
  if (st.kind === 'ask') return 'papers';   // 승인실: 서류판 들고 석스님 기다림
  if (s === 'wait') return 'think';
  if (s === 'meet') return 'talk';
  if (s === 'deliver') return 'carry';
  if (s === 'rest') return /^방금 끝냄|^끝냄/.test(t) && (!st.since || Date.now() - new Date(st.since) < 15 * 60000) ? 'joy' : 'idle';
  if (s !== 'work') return 'idle';
  if (REVIEW.test(t)) return 'check';
  if (st.kind !== 'media' && MEDIA_RE.test(t + ' ' + (st.project || ''))) return /노래|음악|음원|작곡|작사|가사|수노|suno|멜로디|bgm|효과음|music/i.test(t) ? 'sing' : 'film';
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
  if (ISIT.has(m.sprite) && m.sprite !== 'courier' && !SSET.has(m.sprite)) { const im = new Image(); im.onload = () => SSET.add(m.sprite); im.src = sheetUrl(m, 8); }
  if (ISIT.has(m.sprite) && !DWALK.has(m.sprite)) { const im = new Image(); im.onload = () => DWALK.add(m.sprite); im.src = sheetUrl(m, 6); }   // 동작 바꿀 때 깜빡이지 않게 미리 받음
  sp.style.backgroundImage = `url(${spriteUrl(m)})`; if (m.hue) sp.style.filter = `hue-rotate(${m.hue}deg)`;
  d.append(el('div', 'sd'), bub, sp, tag, zz, hand); d.hidden = true; map.append(d);
  const c = { m, el: d, sp, bub, hand, say: 0, x: GATE.x, y: GATE.y, dir: 1, pose: 'idle', t: Math.random() * 3, path: [], room: null, seat: null, blink: 2 + Math.random() * 4, st: { state: 'off' }, dest: null };
  d.addEventListener('click', e => { e.stopPropagation(); if (c.st.askq && c.room === 'art' && !c.path.length) return openAsk(c.st.askq); if (c.room) openMon(c.room, m.id); });   // 승인실에 선 서류판 캐릭터는 누르면 바로 질문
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
  const x = back || side ? sitExtra(c, side) : -1;
  if (x >= 0) k = x;
  const sh = x >= 0 ? 8 : side ? 6 : 5;
  if (c.sheet !== sh) { c.sheet = sh; c.sp.style.backgroundImage = `url(${sheetUrl(c.m, sh)})`; }
  c.sp.style.backgroundPosition = `${-k * SZ}px 0`;
  const breathe = c.sitT > 0 ? 0 : x < 0 && (side ? k === 8 : k === 0 || k === 1) ? -Math.abs(Math.sin(c.t * 9)) * 0.8 : Math.sin(c.t * 1.6) * 0.6;
  c.sp.style.transform = (fl ? 'scaleX(-1)' : '');
  c.sp.style.filter = c.m.hue ? `hue-rotate(${c.m.hue}deg)` : '';
  const slide = c.sitT > 0 ? (c.standing ? 1 - c.sitT / 0.35 : c.sitT / 0.45) : 0, P = c.pull || PULL[f] || [0, 0];   // 의자 뺀 자리 → 의자 위로 스르륵
  const lift = (typeof c.lift === 'number' ? c.lift : SEAT_LIFT[f] || 0) * (1 - slide);   // 자리별 lift(house.json)가 있으면 그것, 없으면 방향별   // 12/20 석스님 "둥둥 떠 있어" — 그림 속 의자 앉는 면에 엉덩이가 닿게(자리 점은 의자 앞 끝이라 앉은 그림을 조금 올려 앉는 면 가운데로)
  c.el.style.transform = `translate(${c.x + P[0] * slide - SZ / 2}px,${c.y + P[1] * slide - SZ + breathe + lift}px)`;
  const sd = f[0] === 'P' ? (f === 'PR' ? 3 : -3) : 0; if (c.sd !== sd) { c.sd = sd; c.el.style.setProperty('--sdx', sd + 'px'); }   // 좌판 그림자는 엉덩이 쪽(등받이 쪽 3px)
  c.el.style.zIndex = Math.round(c.y);
  hide(c, c.x + P[0] * slide, c.y + P[1] * slide, breathe + lift, fl);   // 12/21 자리 높이(lift)만큼 그림이 옮겨졌으니 가림도 같은 만큼
}
/* 가구 뒤에 서면 그 가구에 가려짐: 바닥 그림이 한 장이라 앞 가구를 따로 얹지 않고, 캐릭터 그림에서 그 가구 상자만큼을 비운다.
   앞에 있는 가구 = 발보다 남쪽 변이 더 아래인 것. 자기 의자(발이 그 안)는 뺀다. 이름표·말풍선은 가리지 않음 */
function hide(c, x, y, bob, flip) {
  const L = x - SZ / 2, T = y - SZ + bob, H = [];
  // 12/20 석스님 "의자 위에 둥둥 … 침대 위에도 떠 있고 … 딱 앉아 있게": 자리에 닿아 있을 때 그 자리의 등받이·이불 높이(house.json cut)만큼 아래를 비워 바닥 그림의 등받이·이불이 몸 앞에 오게
  if (c.cut && !c.path.length && c.room && (seated(c) || c.pose === 'sleep') && !(c.sitT > 0)) H.push([-10, SZ - c.cut, SZ + 10, SZ + 20]);
  for (const b of BLK) {
    if (WRSeats.hid(b.id)) continue;
    if (b.y1 <= y + 1 || b.x1 <= L + 6 || b.x0 >= L + SZ - 6 || b.y0 >= T + SZ) continue;
    if (b.chair && Math.abs(x - (b.x0 + b.x1) / 2) < 21 && Math.abs(y - (b.y1 - 6.8)) < 18 && (c.face && c.face !== 'S' || c.dest?.face !== 'S')) continue;
    H.push([b.x0 - L, b.y0 - T, b.x1 - L, b.y1 - T]);
  }
  const low = H.some(h => h[1] < SZ - 3 && h[3] > SZ - 3) || c.face?.[0] === 'B' && FRONT[c.sid] && seated(c) ? 0 : 1;   // 발이 앞 가구에 가리면 접지 그림자도 감춤(그림자가 가구 위에 뜨지 않게)
  // 12/21 가림 순서: 앉아 있는 동안만 그 자리 등받이·쿠션 모양대로 몸을 비워, 원화의 의자가 몸 앞에 오게(빛·밤 색은 바닥 그림 그대로라 따로 맞출 것이 없음)
  if (FRONT[c.sid] && seated(c) && !(c.sitT > 0)) for (const f of FRONT[c.sid]) H.push([f[0] - L, f[2] - T, f[1] - L, f[4] - T, f[3] - T, f[5] - T]);
  let v = '';
  if (H.length) {   // 세로 띠로 나눠 보이는 조각만 이어 붙임(겹친 가구도 맞게) — 띠마다 위·아래 변은 기울 수 있음(h[4]·h[5] = 오른쪽 끝 위·아래)
    const xs = [...new Set([0, SZ, ...H.flatMap(h => [h[0], h[2]]).map(a => Math.min(SZ, Math.max(0, a)))])].sort((a, b) => a - b);
    const at = (h, x, k) => h.length > 4 ? h[k] + (h[k === 1 ? 4 : 5] - h[k]) * (x - h[0]) / (h[2] - h[0]) : h[k];
    for (let i = 0; i < xs.length - 1; i++) {
      const a = xs[i], b = xs[i + 1], m = (a + b) / 2, cut = H.filter(h => h[0] <= m && h[2] >= m).sort((p, q) => at(p, m, 1) - at(q, m, 1));
      let ta = -30, tb = -30; const X0 = flip ? SZ - a : a, X1 = flip ? SZ - b : b;
      const put = (wa, wb) => { if (wa > ta || wb > tb) v += `M${X0.toFixed(1)} ${ta.toFixed(1)}L${X1.toFixed(1)} ${tb.toFixed(1)}V${Math.max(wb, tb).toFixed(1)}L${X0.toFixed(1)} ${Math.max(wa, ta).toFixed(1)}Z`; };
      for (const h of cut) { put(at(h, a, 1), at(h, b, 1)); ta = Math.max(ta, at(h, a, 3)); tb = Math.max(tb, at(h, b, 3)); }
      put(SZ + 10, SZ + 10);
    }
    v = `path('${v}')`;
  }
  if (c.clip !== v) { c.clip = v; c.sp.style.clipPath = v; }
  if (c.shd !== low) { c.shd = low; c.el.style.setProperty('--shd', low); }
}
const seated = c => !c.path.length && c.face && c.face !== 'S' && c.room && ISIT.has(c.m.sprite) && c.pose !== 'carry';
function draw(c) {
  if (seated(c) || c.sitT > 0 && c.face) return drawSit(c);
  c.el.classList.remove('seat');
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
  c.sp.style.transform = (flip ? 'scaleX(-1) ' : '') + (lean ? `rotate(${lean.toFixed(1)}deg)` : '') + (c.emoT > 0 ? ' ' + emoTf(c) : '');
  let bob = c.pose === 'sleep' ? Math.sin(c.t * 2) : pose === 'joy' || pose === 'dance' ? -Math.abs(Math.sin(c.t * 7)) * 7
    : pose === 'walk' ? -Math.abs(Math.sin(c.t * Math.PI * 2.5)) * 3 : pose === 'run' ? -Math.abs(Math.sin(c.t * Math.PI * 3)) * 6
    : (pose === 'carry' || pose === 'papers') ? -Math.abs(Math.sin(c.t * 9)) * 4 : (pose === 'teach' || pose === 'grade' || pose === 'stretch') ? Math.sin(c.t * 2.4) * 1.5 : 0;
  if (c.m.sprite === 'bird' && c.pose !== 'sleep') {   // 12/21 버드(네이버 AI 에이전트) — 젤리 날개라 늘 떠서 살랑, 몸이 말랑하게 숨 쉼
    const t = c.t, hop = pose === 'walk' || pose === 'run';
    bob = hop ? bob * .5 : 0;
    c.hov = bob;
    const sq = 1 + Math.sin(t * 3.6) * 0.05, tilt = Math.sin(t * 1.1) * 5 + (hop ? (pose === 'run' ? -8 : -4) : 0);
    c.sp.style.transform = (flip ? 'scaleX(-1) ' : '') + `rotate(${tilt.toFixed(1)}deg) scale(${(2 - sq).toFixed(3)},${sq.toFixed(3)})`;
  }
  if (c.m.sprite === 'dot' && c.pose !== 'sleep') {   // 12/19 석스님 "dot는 별로 움직임이 없는데" — 로봇은 떠서 둥실·빙글·고개 갸웃
    const t = c.t, hop = pose === 'walk' || pose === 'run';
    bob = hop ? bob : 0;   // 늘 바닥에서 떠 있고 크게 오르내림
    c.hov = bob;
    const spin = Math.sin(t * 0.9) * 9 + (hop ? (pose === 'run' ? 10 : 5) : 0) + (Math.sin(t * 0.37) > 0.93 ? Math.sin(t * 9) * 14 : 0);   // 가끔 고개를 갸웃
    const sq = 1 + Math.sin(t * 4.4) * 0.04;
    c.sp.style.transform = (flip ? 'scaleX(-1) ' : '') + `rotate(${spin.toFixed(1)}deg) scale(${(2 - sq).toFixed(3)},${sq.toFixed(3)})`;
    c.sp.style.filter = `drop-shadow(0 0 ${(4 + Math.sin(t * 3) * 3).toFixed(1)}px #5fd8ffaa)`;   // 몸에서 푸른빛이 숨 쉬듯
  }
  c.el.style.transform = `translate(${c.x - SZ / 2}px,${c.y - SZ + bob}px)`;
  c.el.style.zIndex = Math.round(c.y);
  const nb = Math.round(-bob * 2) / 2; if (c.nb !== nb) { c.nb = nb; c.el.style.setProperty('--nb', nb + 'px'); }   // 12/21 석스님 "이름표 막 움직여 정신없어" — 몸이 튀어도 이름표는 제자리
  hide(c, c.x, c.y, bob, flip);
}
/* 길: 앉은 자리 → 의자 뺀 자리(접근점) → 문 앞점 → 문 뒷점 → … → 목적 접근점 → 자리. 바닥 좌표로 찾아 화면 좌표 점으로 바꿈(문 점엔 door·side) */
function hpath(a, b, role) { const P = HE.path(a, b, role); return P && P.map(q => Object.assign(toS(q.x, q.y), q.door ? { door: q.door, side: q.side } : {})); }
function walkRoute(c, d, hid) {
  const sitP = seated(c) ? (c.pull || PULL[c.face] || [0, 0]) : [0, 0], out = HE.m.routes.entry[0];
  let s = toF(c.x + sitP[0], c.y + sitP[1]);
  if (hid) { s = out; [c.x, c.y] = toS(...out); }   // 동쪽 마당길 끝에서 걸어 들어옴
  if (!d.room && !d.merge) return hpath(s, out);      // 현관을 나가 마당길 끝까지
  const P = d.face && d.face !== 'S' ? (d.pull || PULL[d.face]) : null;
  const pts = hpath(s, toF(d.x + (P ? P[0] : 0), d.y + (P ? P[1] : 0)));
  if (pts && P) pts.push([d.x, d.y]);
  return pts;
}
const doorClear = c => { if (HE) for (const k of HE.DK) HE.doorDone(c, k); c.crossing = null; };   // 자리로 바로 옮기거나 사라질 때 예약을 풂
/* 한 걸음: 문 앞점에서는 예약하고 다 열려 내 차례가 될 때까지 멈춤(한 번에 한 명, 나오는 사람 먼저, 뒤 사람은 20씩 떨어져 줄) */
function stepPath(c, v, dt) {
  let p = c.path[0]; if (!p) return 'end';
  if (p.door && p.side === 'near') {
    const d = Math.hypot(p[0] - c.x, p[1] - c.y);
    if (d < 48) {
      const ex = HE.zoneAt(...toF(c.x, c.y)) === HE.m.doors[p.door].owner, rank = HE.doorRank(c, p.door, ex);
      if (rank > 0 && d <= 20 * rank) return 'wait';
      if (d < 0.6) { if (!HE.doorAsk(c, p.door, ex)) return 'wait'; c.path.shift(); c.crossing = p.door; p = c.path[0]; }
    }
  }
  const dx = p[0] - c.x, dy = p[1] - c.y, d = Math.hypot(dx, dy), sp = v * dt;
  if (Math.abs(dx) > 0.5) c.dir = Math.sign(dx);
  c.wdir = Math.abs(dy) > Math.abs(dx) * 0.9 ? (dy > 0 ? 'f' : 'b') : 's';   // 위아래로 걸으면 앞·뒷모습, 옆으로 걸으면 옆모습
  if (d > sp) { c.x += dx / d * sp; c.y += dy / d * sp; return 'go'; }
  c.x = p[0]; c.y = p[1];
  if (p.door && p.side === 'near') return 'go';   // 다음 걸음에 문 예약
  c.path.shift();
  if (p.door) { HE.doorDone(c, p.door); c.crossing = null; }
  return c.path.length ? 'go' : 'end';
}
/* 재실·문·전등: 실제 선 자리로 셈(목적지 기준 아님) */
let envT = 0;
function envTick(dt) {
  const occ = {}, on = {}, L = Object.values(chars); if (courier) L.push(courier);
  for (const c of L) { if (c.el.hidden) { c.zone = null; continue; } const f = toF(c.x, c.y); c.zone = HE.zoneAt(...f); occ[c.zone] = (occ[c.zone] || 0) + 1;
    for (const k of HE.DK) if (HE.inR(HE.m.doors[k].rect, ...f)) on[k] = (on[k] || 0) + 1; }
  OCC = occ; HE.doorTick(dt, occ, on); paintDoors(); lampTick(dt);
  if ((envT += dt) > .2) { envT = 0; WRSeats.sync(RM, seatUse, $('#ground')); for (const c of L) if (c.zone) { const f = toF(c.x, c.y); c.el.classList.toggle('sunny', OUT.has(c.zone) || POOL.has(HE.key(...f))); c.el.classList.toggle('litch', (LAMP[c.zone] || 0) > .3); } }
}
const OUT = new Set(['deck', 'northPath', 'eastPath', 'out']);
/* 문짝 11장(벽 속으로 미는 미닫이) — 방문은 낮게 자른 벽 높이, 우편함 북문은 벽 높이 그대로 */
const LEAF = {};
function buildDoors() {
  for (const k of HE.DK) { const d = el('div', 'leaf' + (k === 'post' ? ' tall' : ''), null, '<i></i><b></b>'); LEAF[k] = { el: d, h: k === 'post' ? HE.m.wallHeight : 16, open: -1 }; map.append(d); }
}
function paintDoors() {
  for (const k of HE.DK) {
    const D = HE.doors[k], Lf = LEAF[k], f = D.open, peek = k === 'post' && courier && !courier.el.hidden && toF(courier.x, courier.y)[1] < 172;
    if (Lf.open === f && Lf.peek === peek) continue; Lf.open = f; Lf.peek = peek;
    const [sx, sy] = HE.SLIDE[D.d.slide]; let [x0, y0, x1, y1] = D.d.rect; const w = (x1 - x0) * f, h = (y1 - y0) * f;
    if (sx < 0) x1 -= w; if (sx > 0) x0 += w; if (sy < 0) y1 -= h; if (sy > 0) y0 += h;
    const e = Lf.el, T = Yp(y0, Lf.h), M = Yp(y1, Lf.h), B = Yp(y1), S = e.style;
    S.left = x0 + 'px'; S.top = T + 'px'; S.width = x1 - x0 + 'px'; S.height = B - T + 'px'; S.zIndex = Math.round(Yp(D.d.rect[3]));
    e.firstChild.style.height = M - T + 'px'; S.opacity = f >= .999 ? 0 : peek ? .5 : 1;   // 배달원이 벽 뒤로 다가오면 그 문만 반투명
  }
}
function tickChar(c, dt) {
  c.t += dt; c.blink -= dt; if (c.blink < -0.1) c.blink = 2.5 + Math.random() * 4;
  if (c.wave > 0) { c.wave -= dt; c.pose = 'wave'; draw(c); return; }
  if (c.callT > 0) { c.callT -= dt; c.pose = 'talk'; draw(c); return; }   // 대장 통화 중 — 그 자리에서(걷던 길은 통화 뒤 이어감)
  if (c.ringT > 0) { c.ringT -= dt; draw(c); return; }   // 전화 받는 중 — 울림이 끝나면 일어나 정해진 길로
  if (c.mailT > 0) { c.mailT -= dt; c.pose = 'idle'; const p = myPaper(c); if (!p || p.st === 'desk' || c.mailT <= 0) { c.mailT = 0; c.holdT = 1.6; } draw(c); return; }   // 배달원이 분류 책상에 놓기 전에는 받지 않음(내 종이가 아직 오는 중이면 기다림)
  if (c.holdT > 0) { c.holdT -= dt; c.pose = c.holdT > .6 ? 'take' : 'nod'; if (c.holdT < 1.1) { const p = myPaper(c); if (p && p.st === 'desk') { p.st = 'hand'; } } if (c.holdT <= 0 && c.after) { const a = c.after; c.after = null; c.pose = 'papers'; go(c, a); } draw(c); return; }   // 책상 위 종이 중 내 것만 집음
  if (c.emoWait > 0 && !c.path.length && !(c.sitT > 0) && (c.emoWait -= dt) <= 0) emote(c, 'cheer');
  if (c.emoQ && !c.path.length && !(c.sitT > 0)) { const q = c.emoQ; c.emoQ = null; if (performance.now() / 1000 - q.at < 10) emote(c, q.kind, q.force); }   // 걷다 멈추면 미뤄 둔 감정
  if (c.emoT > 0) { c.emoT -= dt; if (!c.path.length && !(c.sitT > 0) && EMO[c.emo]) { if (c.emoT <= 0) c.pose = c.dest?.pose || 'idle'; else { c.pose = emoPose(c); if (seated(c)) c.pose = SIT_EMO[c.pose] || c.pose; } draw(c); return; } }
  if (c.sitT > 0) { c.sitT -= dt; if (c.standing && c.sitT <= 0) { const P = c.pull || PULL[c.face] || [0, 0]; c.pull = null; c.x += P[0]; c.y += P[1]; c.standing = false; c.face = null; } draw(c); return; }   // 앉는 중·일어나는 중
  if (c.retryT > 0) { if ((c.retryT -= dt) <= 0) { const n = c.pending || c.dest; c.pending = null; go(c, n); } draw(c); return; }   // 길을 못 찾으면 그 자리에서 기다렸다 다시(직선으로 뛰지 않음)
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
  if (c.path.length) {
    const r = stepPath(c, c.run ? 130 : 62, dt);
    c.pose = r === 'wait' ? 'idle' : c.run ? 'run' : 'walk';   // 12/19 석스님 "발이 움직여야지" — 들고 가도 걷기 칸으로
    if (r === 'end') arrive(c);
  }
  draw(c);
}
function arrive(c) {
  const d = c.dest; c.run = false; c.carry = null;
  if (!d) return;
  if (!d.room) { c.room = null; if (c.pending) { const p = c.pending; c.pending = null; go(c, p); return; } bye(c); return; }
  c.room = d.room; c.pose = d.pose; c.dir = d.dir || 1; c.face = d.face; c.pull = d.pull || null; c.lift = d.lift; c.cut = d.cut || 0; c.sid = d.sid;
  if (d.pickup && !c.pending) { c.after = d.after; const p = myPaper(c); if (p && p.st !== 'desk') { c.mailT = 75; c.pose = 'idle'; return; } c.holdT = 1.6; c.pose = 'papers'; return; }   // 분류 책상에서 내 종이 편지 받기
  if (d.room && !c.pending) paperPutDown(c);
  if (seated(c)) { c.sitT = 0.45; c.standing = false; }   // 의자를 빼고 앉음
  if (c.cheer && !c.pending) { c.cheer = false; c.emoWait = 0.6; }   // 앉고 나서 화이팅
  if (c.pending) { const p = c.pending; c.pending = null; go(c, p); }
}
function bye(c) {   // 문턱(또는 본체 곁)에 닿은 뒤에만 스르륵 사라짐 — 벽·문 한가운데서 지우지 않음
  const k = c.byeK = (c.byeK || 0) + 1; c.el.classList.add('bye');
  setTimeout(() => { if (c.byeK !== k) return; c.el.hidden = true; c.el.classList.remove('bye'); }, 520);
}
function go(c, d) {
  if (c.holdT > 0 || c.mailT > 0) { c.holdT = c.mailT = 0; c.after = null; }   // 편지 받던 중 상태가 바뀌면 바로 새 길로
  if (c.path.length || c.retryT > 0) { c.pending = d; return; }
  if (seated(c) && !(d.room === c.room && d.x === c.dest?.x && d.y === c.dest?.y)) { c.standing = true; c.sitT = 0.35; }   // 일어나서 의자를 밀고 나감
  c.dest = d;
  c.byeK = (c.byeK || 0) + 1; c.el.classList.remove('bye');
  const wasHidden = c.el.hidden;
  if (!d.room && wasHidden) return;
  const pts = walkRoute(c, d, wasHidden);
  if (!pts) { c.retryT = 1.5; return; }
  c.el.hidden = false; c.path = pts; if (wasHidden) draw(c);
  c.run = !!d.run && c.room !== d.room; c.room = null; if (!c.standing) c.face = null;
}
function seatIn(room, id, want, not) { return WRSeats.pick({ RM, HE, seatUse, floorSlots, queueSlots }, room, id, want, not); }   // 한 자리에 하나, 넘치면 가구가 나오거나 거실로(seats.js)
const _fs = {};
function floorSlots(room) {   // 자리가 다 차면 서는 빈 바닥 칸(걷기 도면에서) — 자리·접근점·문 앞·편지 받는 곳과 떨어지게
  if (_fs[room]) return _fs[room];
  const m = HE.m, [x0, y0, x1, y1] = m.rooms[room].rect, out = [];
  const keep = [...m.seats.filter(s => s.room === room).flatMap(s => [s.foot, s.approach]), ...Object.values(m.doors).flatMap(d => [d.inside, d.outside]), ...(room === 'post' ? [...m.pickup, ...m.routes.courier] : [])];
  for (let y = y1 - 10; y > y0; y -= 42) for (let x = x0 + 14; x < x1; x += 38)   // 몸 너비보다 넓게
    if (HE.MASK.person[HE.key(x, y)] && !keep.some(q => Math.hypot(q[0] - x, q[1] - y) < 22)) out.push(toS(x, y));
  return (_fs[room] = out);
}
function queueSlots(room) {   // 그래도 꽉 차면 문 밖 복도에 한 줄(문 앞점은 비워 둠)
  const d = Object.values(HE.m.doors).find(q => q.owner === room && q.wall !== 'N'), [ax, ay] = d ? d.outside : [376, 560], v = d && (d.wall === 'E' || d.wall === 'W') || !d, out = [];
  for (let i = 1; i < 9 && out.length < 6; i++) for (const s of [1, -1]) { const x = ax + (v ? 0 : s * 24 * i), y = ay + (v ? s * 24 * i : 12); if (HE.MASK.person[HE.key(x, y)] && !Object.values(HE.m.doors).some(q => Math.hypot(q.outside[0] - x, q.outside[1] - y) < 18)) out.push(toS(x, y)); }
  return out.length ? out : [toS(ax, ay)];
}
const roomMid = id => { const b = RM[id].box; return [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2]; };
// 12/19 석스님 "여러 명일 거면 회의실로, 대장실은 혼자 뭔가 결정할 때만" — 대장실 일인데 분신이 있거나(동시 세션) 분신 자신이면 회의실
/* 12/30 07:19 석스님 "수면실을 없애고 대기실을 수면실 역할까지", "대기실에 연산 제한 걸리면 누워있게.. 그게 아니면 의자에 앉아 있게" */
const roomOf = (c, st) => roomOf0(c, st);
const GATHER = /결과 ?(줍|모으|모음|모아|취합|수합)|줍기|취합|수합|동료 ?결과|결과 ?종합|교차 ?확인/;
function roomOf0(c, st) {
  const s = st.state || 'off';
  if (s === 'off') return null;
  if (st.kind === 'ask') return 'art';   // 12/21 승인실(옛 그림방 자리) — 석스님께 물을 서류를 들고 옴
  // 12/20 석스님 "영상을 만들면 음악·영상실로 가야 하는데 아무도 안 가" — 보고 종류가 코드·조사로 와도 영상·음악 일이면 음악·영상실
  if (s === 'work' && MEDIA_RE.test((st.task || '') + ' ' + (st.project || ''))) return 'media';
  if (s === 'work' && GATHER.test((st.task || '') + ' ' + (st.project || ''))) return 'meet';   // 동료 결과 모으기(줍기·취합)는 여럿 일 — 회의실(12/19 점검 ② ④)
  if (s === 'work' && /협의체/.test((st.task || '') + ' ' + (st.project || ''))) return 'meet';   // 12/19 점검 ④: 일하는 중이라도 협의체는 회의실
  if (s === 'work' && /찾기|리포트 ?읽|조사/.test(st.task || '')) return 'research';   // 찾기·리포트 읽기·조사는 리서치실
  if (s === 'work') return st.kind === 'lead' ? 'meet' : (KROOM[st.kind] || (RM[c.m.home] ? c.m.home : 'meet') || 'dev');
  if (limSleep(st)) return 'waitroom';   // 연산 제한에 걸린 AI는 대기실 침대. 제한인지 모르면 눕히지 않음
  if (s === 'meet') return 'meet';
  if (s === 'wait') return 'waitroom';   // 12/19 석스님 — 답 기다림은 대기실
  if (s === 'deliver') return 'lounge';   // 12/19 석스님 '입구·창구 빼고' — 배달(끝낸 뒤)은 휴게실로
  // 12/20 석스님 "소넷a가 대장실에 있는 이유" — 쉬는 대장도 거실(12/19 11:42 '평소 거실, 일 생기면 목적 방' · 15시 '대장실은 혼자 결정할 때만'). 12/18 '대장은 대장실에서 대기' 줄은 뺌
  return 'lounge';   // 쉬는 중·답 기다림·자는 중 — 활동 안 할 때는 휴게실
}
/* 일감이 방으로 날아들고(서류), 끝나면 그 방에서 반짝 — 12/18 석스님 "방에 뭔가가 들어오고 … 시각 효과". 12/19 "오늘 끝·입구 창구는 뺌" — 결과 상자를 창구로 보내지 않음 */
/* 12/20 석스님 "이상한 동작 반복 금지": 같은 세션의 일 글만 바뀌어도(커밋 제목·'보고 N분 없음' 숫자) 새 일로 쳐서
   배달원·우편함 들르기가 몇 분마다 되풀이됐다(캡처 우편함 11명). 새 일 = 세션(sid)이 바뀌거나, sid가 없으면 프로젝트·일 글(숫자 머리 뺌)이 바뀔 때만 */
const jobKey = st => st.sid ? 's:' + st.sid : (st.project || '') + '|' + String(st.task || '').replace(/^(보고 \d+분 없음|방금 끝냄) — /, '');
function fx(c, prev, st, room) {
  const startW = st.state === 'work' && (prev.state !== 'work' || jobKey(prev) !== jobKey(st));
  const doneW = prev.state === 'work' && st.state !== 'work' && st.state !== 'wait';
  if (startW && RM[room]) {
    const g = giver(c, st), [x1, y1] = roomMid(room);
    if (g?.m.leader) phoneCall(g, c);   // 12/20 09:41 석스님 "이상한 화살표 … 대장만 쓸 수 있는 스킬로 … 대장이 누군가에게 전화하는 느낌" — 선·날아가는 종이 없이 대장이 그 자리에서 전화
    else { courierBring(c); c.viaPost = true; }   // 대장 아닌 동료끼리·바깥 편지는 배달원이 종이 편지로 우편실 북쪽 문(12/19) — 선 없음
    c.carry = 'papers';
  }
  if (doneW && c.room && RM[c.room] && st.state !== 'off') roomDone(c.room);
  if (startW && prev.state === 'wait') emote(c, 'phew'); else if (startW) c.cheer = true;   // 화이팅은 자리에 앉은 뒤
  if (st.state === 'wait' && prev.state && prev.state !== 'wait') emote(c, 'stuck');
  if (doneW && st.state !== 'off') { const t = performance.now() / 1000; c.dones = (c.dones || []).filter(x => t - x < 7200).concat(t); emote(c, c.dones.length >= 3 ? 'party' : 'proud'); }
  if (doneW) { c.carry = null; for (const p of PAPERS) if (p.owner === c && p.st === 'work') paperFile(p); }
}
/* 12/21 석스님 "일처리 잘하면 뿌듯 … 화이팅 … 승인 받으면 좋아하기도, 시무룩 … 살아있는 캐릭터" — 감정 한 토막(2~3초).
   걷는 중엔 머리 위 표정만, 멈춰 있거나 앉아 있으면 동작까지. 한 화면에 동시에 둘까지·한 친구 90초에 한 번(승인 반응은 늘). */
// 12/21 2판 — 협의체 반영(아스트라 core/agents/tasks/out/20261221-2050-gpt-작업실-감정동작설계.gpt.md · 네온 …-gem-작업실-감정동작디자인.gemini.md):
// 동작은 차례(seq: [동작, 초]), 몸은 그림(.sp)만 눌렀다 튀거나(hop) 처지게(droop, 발바닥 기준·최대 8px·±10%·±7°), 표정은 테두리 있는 작은 배지(밤에도 보이게).
// 걷는 중엔 미뤘다가 멈추면(10초 안) 재생, 가까운(44px) 친구와 겹치면 0.7초 늦춤, 동시 둘·한 친구 90초(승인 반응 hi는 늘).
const EMO = {
  proud: { seq: [['check', .5], ['joy', 1.3]], ic: '✨', c: '#D97706', fx: 'hop1', why: '일을 잘 끝냄 — 뿌듯' },
  party: { seq: [['joy', .8], ['dance', 1.2], ['wave', .6]], ic: '🎉', c: '#DB2777', fx: 'hop2', why: '연달아 끝냄 — 신바람', burst: 8 },
  cheer: { seq: [['stretch', .6], ['point', .8]], ic: '💪', c: '#EA580C', fx: 'pump', why: '일 시작 — 으쌰 파이팅' },
  stuck: { seq: [['think', 1.8]], ic: '💦', c: '#0284C7', fx: 'tilt', why: '막힘 — 끙끙' },
  phew:  { seq: [['think', .4], ['stretch', .6], ['nod', .6]], ic: '😮‍💨', c: '#059669', fx: 'hop1', why: '막힘 풀림 — 휴우' },
  night: { seq: [['yawn', .9], ['cocoa', 1.3]], ic: '☕', c: '#7C3AED', fx: '', why: '늦은 밤 일 — 졸려도 집중' },
  yay:   { seq: [['take', .4], ['joy', 1.2], ['dance', .7], ['wave', .5]], ic: '💛', c: '#EAB308', fx: 'hop2', why: '승인 받음 — 와아', hi: 1, burst: 10 },
  sulk:  { seq: [['idle', 1.5], ['think', .5], ['nod', .8]], ic: '🥺', c: '#475569', fx: 'droop', why: '다른 안으로 결정 — 시무룩했다가 받아들임', hi: 1 },
};
const emoLen = E => E.seq.reduce((a, x) => a + x[1], 0);
function emote(c, kind, force) {
  const E = EMO[kind]; if (!E || !c || c.el.hidden || c.m.id === 'courier') return;
  const now = performance.now() / 1000;
  if (c.path.length || c.sitT > 0) { if (E.hi || !c.emoQ) c.emoQ = { kind, force, at: now }; return; }   // 걷는 중엔 멈춘 뒤에
  if (!E.hi && !force) {
    if (now - (c.emoAt || -999) < 90) return;
    if (Object.values(chars).filter(o => o.emoT > 0).length >= 2) return;
  }
  if (!c.emoLate && Object.values(chars).some(o => o !== c && o.emoT > 0 && Math.hypot(o.x - c.x, o.y - c.y) < 44)) { c.emoLate = 1; setTimeout(() => { emote(c, kind, true); c.emoLate = 0; }, 700); return; }
  const L = emoLen(E);
  c.emo = kind; c.emoT = L; c.emoL = L; c.emoAt = now;
  c.el.querySelector('.emo')?.remove();
  const e = el('div', 'emo e-' + kind, null, E.ic); e.style.setProperty('--ec', E.c); e.style.setProperty('--el', L + 's'); e.dataset.textfit = 'off'; e.title = E.why;
  c.el.append(e); c.el.classList.add('emo-' + kind);
  setTimeout(() => { e.remove(); c.el.classList.remove('emo-' + kind); }, L * 1000);
  
}
function emoPose(c) {   // 지금 보여 줄 동작(차례 중 어디인지)
  const E = EMO[c.emo]; let t = c.emoL - c.emoT;
  for (const [p, d] of E.seq) { if (t < d) return p; t -= d; }
  return E.seq[E.seq.length - 1][0];
}
function emoTf(c) {   // 그림(.sp)에만 거는 몸짓 — 발바닥 기준이라 떠 보이지 않음
  if (!(c.emoT > 0) || matchMedia('(prefers-reduced-motion: reduce)').matches) return '';
  const E = EMO[c.emo], u = 1 - c.emoT / c.emoL, T = c.emoL - c.emoT;
  const hop = (h, n) => { const k = (u * n) % 1; return k < .5 ? -h * Math.sin(k * 2 * Math.PI) : 0; };
  if (E.fx === 'hop1') { const y = u < .35 ? hop(4, 2.86) : 0; return `translateY(${y.toFixed(1)}px) scale(${(1 + (y ? -.03 : .03 * Math.sin(T * 9))).toFixed(3)},${(1 + (y ? .04 : 0)).toFixed(3)})`; }
  if (E.fx === 'hop2') { const y = u < .6 ? hop(u < .3 ? 8 : 6, 3.33) : 0; const sq = y === 0 && u < .6 ? .06 : 0; return `translateY(${y.toFixed(1)}px) scale(${(1 + sq).toFixed(3)},${(1 - sq).toFixed(3)})`; }
  if (E.fx === 'pump') { const y = u < .7 ? hop(5, 2.86) : 0; return `translateY(${y.toFixed(1)}px) rotate(${(Math.sin(T * 14) * 3).toFixed(1)}deg)`; }
  if (E.fx === 'tilt') return `rotate(${(Math.sin(T * 3.4) * 4).toFixed(1)}deg)`;
  if (E.fx === 'droop') { const k = u < .15 ? u / .15 : u < .55 ? 1 : Math.max(0, 1 - (u - .55) / .2); return `rotate(${(-7 * k).toFixed(1)}deg) scale(${(1 + .03 * k).toFixed(3)},${(1 - .08 * k).toFixed(3)})`; }
  return '';
}
/* 승인실 답 → 물은 친구 반응: 추천안을 고르면 기쁨, 다른 안이면 잠깐 시무룩했다가 끄덕(받아들임) */
const EMO_ASK = new Set();
function askEmote(a, k) {
  if (!a || EMO_ASK.has(a.id)) return; EMO_ASK.add(a.id);
  const c = chars[a.who]; if (!c) return;
  const rec = (a.options || []).find(o => o.rec);
  emote(c, !k || !rec || rec.k === k ? 'yay' : 'sulk', true);
}
/* 일 넘김 = 대장 전화(12/20 — 옛 빛 점선 handLine은 뺌). 누가 시킨 일인지 asker로 찾고, 대장(roster leader)이 시켰을 때만 전화 */
const GIVER = [[/클로드\s*A|계정\s*A|전략실|A\s*듀엣|대장/, 'ca'], [/클로드\s*B|계정\s*B|B\s*실행기|B\s*듀엣/, 'cb'], [/아스트라|GPT/i, 'astra'], [/네온|제미나이|gemini/i, 'gem'], [/그록/, 'grok'], [/뮤즈/, 'muse'], [/피클|pickle/i, 'pickle'], [/\bdot\b|닷/i, 'dot'], [/vooy|부이/i, 'vooy'], [/버드|\bbird\b/i, 'bird']];
function giver(c, st) {
  const a = String(st.asker || st.from || ''); if (!a) return null;
  const hit = GIVER.find(([re, id]) => re.test(a) && id !== c.m.id && chars[id] && !chars[id].el.hidden);
  return hit ? chars[hit[1]] : null;
}
const CALL_S = 2.4;   // 통화 길이(초) — 대장은 그 자리에 멈춰 전화기를 귀에, 받는 친구는 머리 위 전화가 울린 뒤 일어나 길로 감
function phoneCall(L, c) {
  if (L.callT > 0) return;   // 이미 통화 중이면 겹쳐 걸지 않음(받는 친구는 그대로 길로)
  L.callT = CALL_S; phIcon(L, 'call', CALL_S);
  c.ringT = CALL_S - .4; phIcon(c, 'ring', CALL_S - .4);
}
function phIcon(c, kind, s) {
  c.el.querySelector('.ph')?.remove();
  const e = el('div', 'ph ' + kind, null, kind === 'call' ? '📱' : '📞'); e.dataset.textfit = 'off';
  c.el.append(e); setTimeout(() => e.remove(), s * 1000);
}
/* 지도를 가로지르는 선, 화살표, 날아가는 물건은 그리지 않는다(12/20 "이상한 화살표", 12/30 "이런 이상한 화살표 같은거 생기지 않게 해"). 누가 누구에게 맡겼는지는 왼쪽 「하는 일」과 말풍선이 말한다. look.js가 본다 */
/* 12/19 석스님 20:44 "1층 주택 … 우편함 북쪽으로 문을 하나 내서 배달원이 편지 가지고 들어와" — 배달원은 북쪽 마당길 끝에서 걸어와 북문으로만 드나든다.
   바깥 편지(시킨 동료가 없는 일감)를 분류대 서쪽에 놓고 → 받을 친구가 우편함에 들러 받아 자기 방으로 간다. 문·길은 house1 엔진(배달원 칸은 북쪽 길·북문·우편함 안만). */
let courier = null, cq = 0, pickN = 0;
function courierInit() {
  const m = { id: 'courier', name: '배달원', sprite: 'courier' };
  const probe = new Image(); probe.onerror = () => { m.sprite = 'new_peach'; m.hue = 205; if (courier) { courier.sheet = 0; } };   // 배달원 그림이 아직 없으면 남는 캐릭터에 색만 바꿔 대신
  probe.src = `img/ch/courier.webp`;
  courier = makeChar(m); delete chars.courier;   // 명부·칸·세기에 넣지 않음
  courier.el.classList.add('courier'); courier.el.hidden = true; courier.job = null;
}
function courierBring(owner) {   // 편지 한 통 배달(이미 오는 중이면 줄을 세움, 최대 3) — 12/20 종이 한 장(받을 친구 = owner)과 함께
  if (!courier) return;
  if (courier.job) { if (cq < 3) { cq++; if (owner) paperNew(owner, 'queue'); } return; }
  const c = courier, R = HE.m.routes.courier; [c.x, c.y] = toS(...R[0]);
  c.path = hpath(R[0], R.at(-1), 'courier') || []; if (!c.path.length) return;
  c.job = 'in'; c.jt = 0; c.pose = 'walk'; c.wdir = 'f'; c.el.hidden = false;
  for (const q of PAPERS) if (q.st === 'queue') { q.st = 'bag'; q.el.classList.remove('q'); paperAt(q, ...PHAND(c)); }   // 줄 선 편지는 이번 배달에 한꺼번에
  cq = 0; if (owner) paperNew(owner, 'bag');
}
/* 12/20 석스님 "배달원이 편지를 들고오면 그걸 종이형태로 책상위에 두고..그걸 다른 친구들이 가져가는 형태" — 종이 편지 한 장 = 일감 하나.
   queue(배달 차례 기다림·안 보임) → bag(배달원 손) → desk(우편실 분류 책상 위, 쌓인 장 수 = 아직 안 가져간 편지 수) → hand(받을 친구 손 — 주인만 집음)
   → work(그 친구 책상 위) → file(일이 끝나면 접혀 서랍으로). 종이는 늘 목표 자리로 초속 260px 안에서 미끄러져 감(순간 이동 없음). */
const PAPERS = []; let paperN = 0;
const PHAND = c => [c.x + (c.dir < 0 ? -9 : 9), c.y - 14 + (c.hov || 0)];   // 12/20 Dot은 늘 떠서 오르내림(hov) — 종이도 같이 떠야 손에 붙어 보임   // 12/20 석스님 "편지는 손에 들고" — 아틀라스에서 잰 앞손(걷기 옆모습·종이 든 칸: 몸 가운데서 9px 앞, 발에서 14px 위)
function paperNew(owner, st) {
  const p = { n: ++paperN, owner, st, x: 0, y: 0, el: el('i', 'paper' + (st === 'queue' ? ' q' : '')) };
  p.el.innerHTML = '<b></b>'; map.append(p.el); PAPERS.push(p);
  if (st === 'bag') paperAt(p, ...PHAND(courier)); else paperAt(p, ...toS(...HE.m.routes.courier[0]));
  return p;
}
function paperAt(p, x, y) { p.x = x; p.y = y; p.el.style.translate = `${x.toFixed(1)}px ${y.toFixed(1)}px`; }   // transform이 아니라 translate — 손에 들 때 기울이기(rotate)가 자리를 돌려 버리지 않게
function paperDesk() { return PAPERS.filter(p => p.st === 'desk'); }
function paperTarget(p) {
  if (p.st === 'bag') return courier && !courier.el.hidden ? [...PHAND(courier), 4000] : null;
  if (p.st === 'desk') { const i = paperDesk().indexOf(p), [x, y] = toS(665 + (i % 2) * 1.5, 238); return [x, y - 13 - i * 1.2, Math.round(Yp(250)) + 1]; }   // 12/20 석스님 "공중에 뿌리고 있어": 배달원이 선 책상 서쪽 끝에 한 묶음으로 내려놓음(장마다 1px씩 쌓임, 옛: 64px 너비에 다섯 칸으로 흩뿌림)
  if (p.st === 'hand') { const c = p.owner; return [...PHAND(c), Math.round(c.y) + 1]; }
  if (p.st === 'work' || p.st === 'file') { const c = p.owner, P = p.pull || [0, -11], L = Math.hypot(...P) || 1; return [p.sx - P[0] / L * 15, p.sy - P[1] / L * 15 - 13 + (p.st === 'file' ? 7 : 0), Math.round(p.sy - P[1] / L * 15) + 8]; }
  return null;
}
function paperTick(dt) {
  for (let i = PAPERS.length - 1; i >= 0; i--) {
    const p = PAPERS[i], o = p.owner;
    if (p.st === 'queue') { if (o.el.hidden && !o.path.length) { p.el.remove(); PAPERS.splice(i, 1); } continue; }   // 배달 전 주인이 나가면 그 편지는 오지 않음(안 보이던 종이)
    if (p.st === 'desk') {   // 책상에 남은 종이: 주인이 들르지 않으면 15초 뒤 가지러 옴, 주인이 없으면 30초 뒤 그 자리에서 접어 우편실 서랍에
      const coming = o.dest?.pickup || o.mailT > 0 || o.holdT > 0;
      p.wt = coming ? 0 : (p.wt || 0) + dt;
      if (!o.el.hidden && !o.dying && !o.path.length && p.wt > 15 && o.room) { p.wt = 0; viaPost(o, { ...(o.dest || {}), room: o.room, x: o.x, y: o.y, pickup: false }); }
      else if ((o.el.hidden || o.dying) && p.wt > 30) { const [x, y] = [p.x, p.y + 13]; Object.assign(p, { st: 'file', room: 'post', sx: x, sy: y, pull: [0, -1e-9] }); }
    }
    if ((p.st === 'hand' || p.st === 'work') && (o.el.hidden || o.dying)) { p.st = 'gone'; }   // 주인이 나가면 같이 나감(손에 든 채, 문턱에서 흐려짐)
    if (p.st === 'work' && (o.room !== p.room || o.path.length)) paperFile(p);
    if (p.st === 'gone') { p.el.classList.add('out'); if ((p.gt = (p.gt || 0) + dt) > .5) { p.el.remove(); PAPERS.splice(i, 1); } continue; }
    const T = paperTarget(p); if (!T) continue;
    const dx = T[0] - p.x, dy = T[1] - p.y, d = Math.hypot(dx, dy), v = (p.st === 'desk' ? 110 : 260) * dt;   // 손에서 책상 묶음으로 놓을 때는 천천히(배달원 손 바로 앞이라 짧게 내려놓음)
    if (d > .2) paperAt(p, ...[T[0], T[1]]);   // 손에 든 종이는 손에 붙어 다님(뛰며 오르내려도 안 처짐)
    p.el.style.zIndex = T[2]; p.el.classList.toggle('held', p.st === 'hand' || p.st === 'bag');
    if (p.st === 'file' && d < .5 && !p.fold) { p.fold = 1; p.el.classList.add('fold'); setTimeout(() => { p.el.remove(); const k = PAPERS.indexOf(p); if (k >= 0) PAPERS.splice(k, 1); FILED[p.room] = (FILED[p.room] || 0) + 1; }, 700); }
  }
  const b = $('#pcount'), n = paperDesk().length; if (b) { b.textContent = n; b.hidden = !n; }
}
const FILED = {};
function paperFile(p) { if (p.st === 'work') p.st = 'file'; }
function paperPutDown(c) {   // 자기 방 자리에 닿으면 손에 든 종이를 책상에(앉는 자리면 탁자 쪽, 바닥 자리면 발치 앞)
  const p = PAPERS.find(q => q.owner === c && q.st === 'hand'); if (!p) return;
  p.st = c.st?.state === 'work' ? 'work' : 'file'; p.room = c.room;   // 오는 사이 일이 끝났으면 바로 접어 서랍에
  p.sx = c.x; p.sy = c.y; p.pull = seated(c) || c.face ? (c.pull || PULL[c.face] || [0, -11]) : [0, -11];
}
function courierTick(dt) {
  const c = courier; if (!c || !c.job) return;
  c.t += dt; c.blink -= dt; if (c.blink < -0.1) c.blink = 3 + Math.random() * 4;
  if (c.path.length) c.pose = stepPath(c, 58, dt) === 'wait' ? 'open' : 'walk';
  else if ((c.jt -= dt) <= 0) {
    if (c.job === 'in') { c.job = 'drop'; c.jt = 1.6; c.pose = 'sort'; c.dir = 1; for (const p of PAPERS) if (p.st === 'bag') p.st = 'desk'; }   // 분류 책상에 종이 편지를 놓음(반짝 대신 종이가 손에서 책상으로)
    else if (c.job === 'drop') { c.job = 'bye'; c.jt = 0.9; c.pose = Object.values(chars).some(o => o.dest?.pickup) ? 'give' : 'wave'; }
    else if (c.job === 'bye') { c.job = 'out'; c.path = hpath(toF(c.x, c.y), HE.m.routes.courier[0], 'courier') || []; }
    else { c.el.hidden = true; doorClear(c); c.job = null; if (cq > 0) { cq--; setTimeout(courierBring, 600); } }   // 마당길 끝까지 걸어 나간 뒤 사라짐
  }
  if (!c.el.hidden) draw(c);
}
/* 받을 친구: 자기 방으로 가기 전에 우편실 분류대 앞에 들러 편지를 받는다(이미 우편실이면 그 자리에서) */
const myPaper = c => PAPERS.find(p => p.owner === c && (p.st === 'queue' || p.st === 'bag' || p.st === 'desk'));
function viaPost(c, d) {
  if (!d.room || (d.room === 'post' && !myPaper(c))) { go(c, d); return; }
  // 12/20: 편지 묶음(분류대 서쪽 끝)에 가장 가까운 빈 자리부터 — 먼 자리에서 종이가 책상 위를 멀리 날아오지 않게
  const busy = HE.m.pickup.map(q => Object.values(chars).filter(o => o !== c && o.dest?.pickup && Math.abs(o.dest.x - toS(...q)[0]) < 1).length);
  const k = busy.indexOf(Math.min(...busy)); pickN++;
  const [x, y] = toS(...HE.m.pickup[k < 0 ? 0 : k]);
  go(c, { room: 'post', x, y, face: 'S', pose: 'idle', pickup: true, after: d, dir: -1 });
  if (c.pending && c.pending.pickup) c.pending.after = d;
}
/* 12/18 아이디어 모음(깃허브 officepals·cubicle·pixtuoid + GPT·네온·그록 협의):
   ① 석스님 손이 필요한 막힘만 오래될수록 크게 — 5분 안 ✋, 20분 안 💧, 그 뒤 💢(방도 붉게 숨 쉼), 보통 답 기다림은 ⏳
   ② 주특기 맞춤 — 그 동료가 잘하는 종류의 일을 하면 이름표에 ✦ (석스님 "각 계정이 잘하는 걸 활용하는 게 포인트") */
const pipeW = st => st.state === 'wait' && ['통로 멈춤', '줄 서는 중', '끊김'].includes(st.why);   // 서버 일감 통로 멈춤 — AI 잘못 아님, 경고 색 안 씀(12/19)
const sn = st => pipeW(st) ? (st.why === '통로 멈춤' ? '통로 대기' : st.why) : SNAME[st.state || 'off'];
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
  if (st.kind === 'ask') return '서기';   // 승인실은 선 자리에서 서류판을 들고
  if (st.state === 'work' && st.kind === 'art') return 'easel';   // 12/21 석스님 "음악·영상·미술을 묶어서" — 그림 일은 창작실 이젤 앞
  if (st.state !== 'work' || st.kind !== 'media') return null;
  const t = String(st.task || '');
  if (/영상|쇼츠|뮤비|비디오|video|film|촬영|카메라|편집|렌더/i.test(t)) return /촬영|카메라|출연|녹화|찍/.test(t) ? 'cam' : 'edit';
  return /보컬|노래 부르|가창|녹음|마이크/.test(t) ? 'mic' : 'piano';
}
const SPOT_POSE = { piano: 'type', edit: 'type', cam: 'talk', mic: 'sing', easel: 'draw', 서기: 'papers' };
function apply(id, st, instant) {
  const c = chars[id]; if (!c) return;
  const prev = c.st; c.st = st;
  if (!instant && prev?.state === 'work' && st.state === 'work' && jobKey(prev) === jobKey(st)) { const h = (new Date().getUTCHours() + 9) % 24; if ((h >= 23 || h < 5) && performance.now() / 1000 - (c.nightAt || -9999) > 2700) { c.nightAt = performance.now() / 1000; emote(c, 'night'); } }   // 원주 23~05시 일하는 친구 — 45분에 한 번 하품·코코아
  const room = roomOf(c, st);
  const spot = WRSeats.spot(st, limSleep(st)) || mediaSpot(st);
  const pose = spot && SPOT_POSE[spot] || (st.state === 'sleep' && !limSleep(st) ? 'idle' : poseOf(c, st));   // 눕는 것은 연산 제한뿐
  const wl = waitLv(st);
  c.el.className = 'ch k-' + (st.state || 'off') + (c.m.clone ? ' clone' : '') + (sel === id ? ' sel' : '') + (dimmed(c) ? ' dim' : '') + (isFit(c) ? ' fit' : '') + (wl ? ' w' + wl : '') + ['mini', 'tiny', 'dense', 'goal2'].filter(k => c.el.classList.contains(k)).map(k => ' ' + k).join('');   // 상태를 새로 받을 때 이름이 0.3초쯤 모두 펼쳐졌다 접히지 않게
  c.hand.textContent = handOf(st);
  if (needsMe(c)) c.el.classList.add('me'); if (hasSpare(c)) c.el.classList.add('spare');
  const at = c.dest && (c.dest.want || c.dest.room);   // 자리가 넘쳐 다른 방에 앉았어도 원래 갈 방으로 견줌
  if (prev && c.dest && at === room && c.pending) {   // 12/19 점검 ④: A로 가다 B로 바뀌었다가 다시 A — 남은 B(pending)를 버리고 A 자리를 다시 잡음
    c.pending = null;
    if (c.seat && c.seat !== c.dest.k) delete seatUse[c.seat];
    if (c.dest.k && (!seatUse[c.dest.k] || seatUse[c.dest.k] === id)) { seatUse[c.dest.k] = id; c.seat = c.dest.k; } else if (c.dest.k) { go(c, { ...c.dest }); }
    c.spot = spot;
  }
  if (prev && c.dest && at === room && (c.spot || null) === spot) { if (!instant && st.state === 'work' && jobKey(prev) !== jobKey(st)) fx(c, prev, st, room); c.dest.pose = pose; if (!c.path.length) c.pose = pose; if (c.viaPost) { c.viaPost = false; if (!c.path.length) viaPost(c, { ...c.dest }); } return; }
  if (prev && !instant && c.dest?.pickup && (c.dest.after?.want || c.dest.after?.room) === room && !c.pending && (c.spot || null) === spot) { c.dest.after.pose = pose; return; }   // 편지 받으러 들른 중 — 갈 방이 그대로면 길을 다시 잡지 않음
  if (instant) { doorClear(c); c.pending = null; c.sitT = c.holdT = c.mailT = c.retryT = 0; c.standing = false; }
  if (c.seat && (!room || !c.seat.startsWith(room + ':'))) { delete seatUse[c.seat]; c.seat = null; }
  if (!room) { if (instant) { c.path = []; c.el.hidden = true; c.room = null; c.dest = { room: null }; } else go(c, { room: null, x: GATE.x, y: GATE.y }); return; }
  if (!instant && prev) fx(c, prev, st, room);
  const s = seatIn(room === 'desk' ? 'lounge' : room, id, spot); c.seat = s.k; c.spot = spot;
  const d = { k: s.k, room: s.room, want: room, x: s.x, y: s.y, face: s.face, cut: s.cut, pull: s.pull, lift: s.lift, sid: s.sid, pose, run: st.state === 'meet' || st.state === 'deliver', dir: s.dir || (s.x > (RM[room]?.box ? (RM[room].box[0] + RM[room].box[2]) / 2 : 0) ? -1 : 1) };
  if (instant) { c.path = []; c.dest = d; c.room = d.room; c.x = d.x; c.y = d.y; c.pose = pose; c.dir = d.dir; c.face = d.face; c.pull = d.pull || null; c.lift = d.lift; c.cut = d.cut || 0; c.sid = d.sid; c.el.hidden = false; draw(c); return; }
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
function labelOf(m, model, i, n) {
  const base = m.base || m.id;
  if (ACC[base]) return (modelKo(model) || '클로드') + ' ' + ACC[base] + (n > 1 ? i : '');
  return (chars[base]?.m.name || m.name) + (n > 1 ? ' ' + i : '');
}
/* 끝난 분신 지우기: 걸어 나가는 그림은 화면이 보일 때만 돌므로, 지우는 일을 그림에 맡기지 않는다(12/30 석스님 "지금 이만큼이 일하는거 맞아?", 가려진 화면에 139명이 쌓였다) */
const LEAVE_MS = 20000;
function dropChar(id) { const k = chars[id]; if (!k) return; if (k.seat) delete seatUse[k.seat]; doorClear(k); k.el.remove(); delete chars[id]; }
function syncClones(instant) {
  const want = {};
  for (const c of REAL()) {
    c.more = 0;
    if ((c.st.state || 'off') === 'off' && !c.st.away) continue;   // 12/20: 쉬다 빠진 본체(away)의 동시 일은 분신으로 그대로   // 12/19 점검 ④: 본체가 쉬어도 살아 있는 동시 일은 따로 봄(각 줄 fresh로 만료)
    const L = liveList(c.st);   // 12/20 아스트라: 소식 끊긴 줄을 먼저 거른 뒤 6개로 자름 · 시작 순 고정   // 통로 멈춤은 '외 n건'으로, 끝난·쉬는 줄은 일로 되살리지 않음
    c.more = Math.max(0, L.length - 6);   // 6건 넘는 동시 일은 분신 대신 카드에 '그 밖에 동시 N건'
    L.slice(0, 6).forEach(a => {
      const cid = c.m.id + '~' + (a.sid || JSON.stringify([a.project || '', a.task || '', a.since || '']));   // 세션 id 우선 — 같은 프로젝트·같은 앞글자 일이 서로 덮지 않게
      const st = fresh({ state: a.state === 'wait' ? 'wait' : a.state === 'meet' ? 'meet' : 'work', kind: a.kind || 'code', task: a.task, sid: a.sid || '', project: a.project || '', goal: a.goal || '', since: a.since, last: a.last || a.since, model: a.model || '', why: a.why || '', src: c.m.name + '의 동시 진행 일' + (a.sid ? ' (세션 ' + a.sid.slice(-4) + ')' : '') });
      if (st.state === 'rest') return;   // 소식 끊긴 동시 일은 분신 없이
      want[cid] = { c, st };
    });
  }
  // 12/21 승인실: 열린 질문 하나 = 서류판 든 분신 하나(본체는 하던 일 그대로)
  for (const a of Array.isArray(data?.asks) ? data.asks : []) {
    if (!a || a.state !== 'open' || ANSWERED.has(a.id) || !a.who) continue;
    const c = chars[a.who]; if (!c || c.m.clone) continue;
    want[c.m.id + '~ask~' + a.id] = { c, st: { state: 'wait', kind: 'ask', task: '석스님께 물음: ' + a.q, project: a.project || '', since: a.at, last: a.at, sid: a.sid || '', model: a.model || '', why: '승인실 — 석스님 답 기다림', askq: a, src: '승인실 질문 ' + a.id } };
  }
  for (const cid in want) {
    const { c, st } = want[cid];
    let k = chars[cid];
    if (!k) {
      k = makeChar({ ...c.m, id: cid, clone: true, base: c.m.id, leader: false });
      if (!instant) { const P = seated(c) ? (c.pull || PULL[c.face] || [0, 0]) : [0, 0]; k.x = c.x + P[0]; k.y = c.y + P[1]; k.room = c.room; }   // 본체 자리에서 갈라져 나감(본체 방 문으로 나가야 벽을 안 뚫음)   // 본체 자리에서 갈라져 나감
    }
    k.dying = 0; k.el.classList.remove('dying');
    apply(cid, st, instant);
  }
  // 이름표: 본체가 1번, 분신이 2번부터(한 명뿐이면 번호 없음)
  for (const c of REAL()) {
    // 12/20 석스님 "1번이 빠지면 자연스럽게 2,3,4,5가 1,2,3,4로": 번호는 일하는 것만 1번부터 빈틈없이 — 본체가 빠져 있으면 분신이 1번부터
    const cl = Object.keys(want).filter(id => want[id].c === c), on = !c.st.away && ['work', 'meet', 'wait', 'deliver'].includes(c.st.state), n = (on ? 1 : 0) + cl.length;
    const tag = c.el.querySelector('.tag'), nm = on || ACC[c.m.id] ? labelOf(c.m, c.st.model, 1, on ? n : 1) : c.m.name;
    if (tag.textContent !== nm) tag.textContent = nm;
    tag.style.display = c.st.away ? 'none' : '';   // 쉬다 빠지며 걸어 나가는 본체는 이름표를 숨김 — 번호가 겹치거나 빈틈처럼 보이지 않게
    cl.forEach((id, j) => { const t = chars[id].el.querySelector('.tag'), x = labelOf(chars[id].m, want[id].st.model, j + (on ? 2 : 1), n); if (t.textContent !== x) t.textContent = x; });
  }
  for (const id of Object.keys(chars)) {
    const k = chars[id];
    if (!k.m.clone || want[id]) continue;
    if (instant || k.dying && Date.now() - k.dying > LEAVE_MS) { dropChar(id); continue; }   // 걸어 나가다 막혔거나 화면이 멈춰 있던 분신은 시간이 지나면 지운다
    if (k.dying) continue;
    k.dying = Date.now();
    // 12/19 석스님 "b3가 문을 통과해서 사라졌어 … 이런 액션 없애고": 그 자리·문에서 지우지 않고 본체 곁까지 걸어가 합쳐짐(본체가 안 보이면 현관 문턱으로 나감)
    const base = chars[k.m.base];
    if (k.seat) { delete seatUse[k.seat]; k.seat = null; }
    k.st = { state: 'off' }; k.el.className = 'ch k-off clone dying';   // 떠나는 분신은 이름표를 숨긴다(wr.css .dying). 옛 번호를 단 채 새 분신과 겹쳐 보이던 것(12/20)
    if (base && !base.el.hidden && !OUT.has(base.zone)) { const P = seated(base) ? (base.pull || PULL[base.face] || [0, 0]) : [0, 0], q = HE.near(toF(base.x + P[0] + 14, base.y + P[1] + 4)); const [x, y] = toS(...(q || HE.m.doors.gate.inside)); go(k, { room: null, merge: true, x, y }); }
    else go(k, { room: null, x: GATE.x, y: GATE.y });
  }
}
const dimmed = c => tab !== 'all' && (c.st.project || '') !== tabName();
const tabName = () => (data?.projects || []).find(p => p.id === tab)?.name;
/* 방 이름 옆 사람 수는 그 방에 들어온 사람만(가는 중인 친구는 아직 세지 않는다, 디자인팀 12/30). 닿고 떠날 때 바로 바뀌게 프레임마다 보고, 달라질 때만 쓴다 */
function roomCount() { const n = {}; for (const c of Object.values(chars)) if (c.room && !c.el.hidden && !c.dying) n[c.room] = (n[c.room] || 0) + 1; for (const r of ROOMS) { const t = n[r.id] ? n[r.id] + '명' : ''; if (r.cnt !== t) r.tl.querySelector('em').textContent = r.cnt = t; } }
const inRoom = id => Object.values(chars).filter(c => c.dest?.room === id && !c.dying);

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
  const r = RM[id], occ = inRoom(id).sort((a, b) => ((RANK[a.st.state] ?? 9) - (RANK[b.st.state] ?? 9)) || nmOf(a).localeCompare(nmOf(b), 'ko', { numeric: true }));   // 같은 계정은 번호 순
  const hot = tab !== 'all' && occ.some(c => !dimmed(c));
  const busy = occ.filter(c => ['work', 'meet', 'deliver', 'wait'].includes(c.st.state) || c.m.leader);
  const idle = occ.filter(c => !busy.includes(c));
  const rows = busy.map(c => line(c, c.st.task, c.st.project, c.st.state === 'work' ? c.st.kind : '', c.st.since));
  // 한 계정이 동시에 하는 다른 일은 그 일의 방 카드에 한 줄씩
  const MAXR = 3, more = rows.length - MAXR;
  const faces = idle.length ? `<div class="faces">${idle.slice(0, 9).map(c => av(c.m, 'fav')).join('')}<span>${id === 'lounge' ? '쉬는 중' : '대기'} ${idle.length}명</span></div>` : '';
  return `<div style="flex-grow:${rows.length ? (0.7 + 0.35 * Math.min(rows.length, MAXR)).toFixed(2) : .55}" class="rc${rows.length ? '' : ' calm'}${hot ? ' hot' : ''}${tab !== 'all' && !hot ? ' dimr' : ''}" data-room="${id}" role="button" tabindex="0">
    <div class="rh"><span class="rpic" style="background-image:url(img/top/${id}.webp?v=3)"></span><span class="rn">${r.name}</span><span class="rcnt">${occ.length ? occ.length + '명' : ''}</span><span class="rmore">›</span></div>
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
// 누른 줄은 조회가 중간에 끼어도 원래 자리로 돌아오게 보관한다. 같은 번호는 누른 순서대로 저장한다.
const todoEdits = new Map();
function visibleTodos() {
  const rows = [...(data?.todo || [])];
  for (const { x, index, hidden, example } of todoEdits.values()) {
    if (example !== demo) continue;
    const i = rows.findIndex(t => t.id === x.id);
    if (hidden && i >= 0 && rows[i].at === x.at) rows.splice(i, 1);
    if (!hidden && i < 0) rows.splice(index, 0, x);
  }
  return rows;
}
async function saveTodo(body) {
  const r = await fetch('/api/workroom/todo', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) });
  const j = await r.json();
  if (!r.ok || !j.ok) throw new Error(j.error || r.status);
  return j.stamp;
}
function todoDone(id) {
  const rows = visibleTodos(), index = rows.findIndex(t => t.id === id), x = rows[index];
  if (!x) return;
  const prev = todoEdits.get(id), edit = { x, index, hidden: true, example: demo };
  prev?.bar.remove();
  todoEdits.set(id, edit);
  const bar = edit.bar = document.createElement('div');
  bar.innerHTML = `<span>${esc(x.t)}</span><button type="button">되돌리기</button>`;
  $('#todoUndo').append(bar);
  const timer = setTimeout(() => bar.remove(), 6000);
  renderCards();
  edit.pending = (async () => {
    if (prev) await prev.pending;
    try { if (!edit.example) edit.stamp = await saveTodo({ id }); }
    catch {
      edit.failed = true;
      if (edit.undo) return;
      edit.hidden = false; bar.remove(); renderCards();
      toast('완료로 표시하지 못했어요');
    } finally { if (!edit.undo) edit.saved = pollSeq; }
  })();
  bar.querySelector('button').onclick = () => {
    clearTimeout(timer); bar.remove(); edit.undo = true; edit.hidden = false; delete edit.saved; renderCards();
    edit.pending = edit.pending.then(async () => {
      try { if (!edit.example && !edit.failed) await saveTodo({ id, undo: true, stamp: edit.stamp }); }
      catch { edit.hidden = true; renderCards(); toast('되돌리지 못했어요. 다시 확인해 주세요'); }
    }).finally(() => { edit.saved = pollSeq; });
  };
}
const working = () => Object.values(chars).filter(c => !c.dying && c.st.state === 'work');
function renderCards() {
  { const all = REAL(), jobs = working(), P = (data?.projects || []).flatMap(p => p.steps.map(x => ({ ...x, pj: p.name })));
    $('#colL').innerHTML = WRMe.html({ data: { ...data, todo: visibleTodos() }, all, jobs, stuck: blockRows(all, P), av, NM, nmOf, esc, dur, answered: ANSWERED, goalOf: id => BOARD.of[id] }); WRMe.fit(); }
  // 12/19 석스님 20:47 "방에 들어가면 방 불이 켜지고.. 거실엔 은은한 조명.. 밤에만.. 낮에는 빛이 들어오니까" — 전등은 lampTick이 실제 선 자리로(일몰~일출, 빈 방 0·재실 55%, 거실 18%·45%)
  for (const r of ROOMS) { r.el.classList.toggle('hot', tab !== 'all' && inRoom(r.id).some(c => !dimmed(c))); r.el.classList.toggle('dimr', tab !== 'all' && !r.el.classList.contains('hot')); r.el.classList.toggle('alarm', inRoom(r.id).some(c => waitLv(c.st) === 3)); }
  renderSide();
}
/* 막힘 띠(12/18 협의체 — 오르카 stuck 감지): 답 기다림 캐릭터 + 사람이 wait 아닌 막힘 일감. 숫자 카드 '막힘·대기'도 이 줄 수에서만 센다 */
function blockRows(all, steps) {
  const ago = t => { const m = Math.max(0, (Date.now() - new Date(t)) / 60000); return !t ? '' : m < 60 ? Math.round(m) + '분째' : Math.floor(m / 60) + '시간째'; };
  const rows = all.filter(c => c.st.state === 'wait').map(c => ({ who: c.m.id, name: nmOf(c), me: needsMe(c), why: c.st.why || (needsMe(c) ? '석스님 손' : '답 기다림'), task: c.st.task || '', note: c.st.waiting_on || '', t: c.st.since || c.st.last }));
  // 12/20 석스님 "일을 받았고 작업을 하고 있으면 다 잡혀야": 받고 30분 넘게 새 보고가 없는 '작업 중' AI도 같은 빨간 띠로(서버 stale = 분)
  for (const c of all.filter(c => c.st.state === 'work' && +c.st.stale > 0)) rows.push({ who: c.m.id, name: nmOf(c), me: false, why: '보고 끊김', task: String(c.st.task || '').replace(/^보고 \d+분 없음 — /, ''), note: c.st.stale + '분째 새 보고 없음 — 받은 일이 있어 하는 중으로 표시', t: c.st.since || c.st.last });
  for (const x of steps.filter(x => x.s === 'stuck' && !(x.who && chars[x.who] && chars[x.who].st.state === 'wait'))) rows.push({ who: x.who, name: x.who ? NM(x.who) : '?', me: false, why: '멈춤 의심', task: x.t, note: x.pj, t: x.at });
  // 12/19 석스님 "안 멈췄는데 왜 멈췄다고" — 서버 일감 통로가 통째로 멈춘 것은 AI마다 경고하지 않고 한 줄로(누구 잘못인지 분명히)
  const pr = rows.filter(r => r.why === '통로 멈춤');
  if (pr.length) {
    const lo = data?.pipe?.last_out, lod = lo ? new Date(lo) : null, hm = lod && !isNaN(lod) ? new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).format(lod) : '';   // 12/19 점검 ④: UTC 문자열도 서울 시각으로
    const n = data?.pipe?.waiting || pr.length;
    rows.splice(0, rows.length, ...rows.filter(r => r.why !== '통로 멈춤'), { who: 'pipe', name: pr.map(r => r.name).join('·'), me: false, why: '일감 통로 멈춤', task: 'AI 문제가 아니라 서버가 멈춤', note: `받은 일 ${n}건 대기${hm ? ' · ' + hm + ' 이후로 결과 없음' : ''} · 살아나면 바로 처리`, t: pr.map(r => r.t).sort()[0] });
  }
  rows.sort((a, b) => (b.me - a.me) || String(a.t).localeCompare(String(b.t)));
  const el = $('#blockband');
  if (el) {   // 12/18 석스님 "경고 문구는 보여 주되 내가 누르면 사라지게" — 누른 줄은 이 기기에서 숨김, 새 막힘은 다시 뜸
    const hid = bandHidden(), show = rows.filter(r => !hid[bandKey(r)]);
    el.classList.toggle('ok', !show.length);
    el.innerHTML = !show.length ? (rows.length || hid.ok ? '' : '<span class="bdot"></span><b>막힌 것 없음</b>') : show.slice(0, 3).map(r => `<div class="brow${r.me ? ' me' : ''}" data-k="${esc(bandKey(r))}" title="누르면 닫힘"><span class="bdot"></span><b>${esc(r.name)}</b><em>${esc(r.why)}</em><span class="btask">${esc(r.task)}${r.note ? ' · ' + esc(r.note) : ''}</span><time>${esc(ago(r.t))}</time><span class="bx" aria-hidden="true">✕</span></div>`).join('') + (show.length > 3 ? `<div class="bmore" data-k="*">외 ${show.length - 3}건 · 모두 닫기</div>` : '');
    el.hidden = true;   // 막힌 것은 왼쪽 석스님 자리에 한 번만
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
    ['w', working().length, '일하는 자리'],
    ['m', cnt(c => c.st.state === 'meet'), '회의 중'],
    ['r', cnt(c => ['rest', 'sleep'].includes(c.st.state)), '휴게실'],
    ['x', band.length, band.length && band.every(r => r.who === 'pipe') ? '통로 대기' : longW > 0 ? `막힘 ${longW < 60 ? Math.round(longW) + '분' : Math.floor(longW / 60) + '시간'}` : '막힘·대기'],
    ['d', done, '끝난 일'],
  ].map(([k, n, t]) => `<div class="num ${k}${String(n).length > 3 ? ' long' : ''}${k === 'x' && longW >= 20 ? ' alarm' : ''}"><b>${n}</b><span>${t}</span></div>`).join('');
  const colOf = x => x.s === 'done' ? 3 : (x.s === 'doing' || x.s === 'stuck') ? 2 : x.who ? 1 : 0;
  const K = [[], [], [], []]; steps.forEach(x => K[colOf(x)].push(x));
  K[3].reverse();
  const kt = x => `<div class="kt${x.s === 'stuck' ? ' stuck' : ''}"><p>${esc(x.t)}</p><small>${esc(x.pj)}</small>${x.who && chars[x.who] ? `<i style="background:${mcol(x.who)}">${esc(NM(x.who))}</i>` : ''}</div>`;
  const kc = i => `<div class="kc"><h4>${['접수 일감', '배정 일감', '진행 일감', '끝난 일감'][i]}<span>${K[i].length}</span></h4>${K[i].slice(0, 6).map(kt).join('')}</div>`;
  const ME = all.filter(needsMe).sort((a, b) => waitMin(b.st) - waitMin(a.st));
  const meBox = `<div class="kme${ME.length ? ' on' : ''}"><h4>${ME.length ? `석스님 손 필요 <span>${ME.length}</span>` : '석스님 손 필요한 일 없음'}</h4>${ME.slice(0, 3).map(c => `<p>${av(c.m)}<b>${esc(nmOf(c))}</b> ${esc(c.st.waiting_on || c.st.task || '')}<s>${dur(c.st.since || c.st.last)}</s></p>`).join('')}</div>`;
  const slim = !K[0].length && !K[1].length;   // GPT: 접수·배정이 0이면 접어서 자리를 비움
  $('#kan').className = 'kan' + (slim ? ' slim' : '');
  $('#kan').innerHTML = (slim ? '<div class="kslim">접수 0 · 배정 0 — 새로 들어온 일 없음</div>' : kc(0) + kc(1)) + kc(2) + kc(3);
  const mbx = $('#mbox'); if (mbx) { mbx.hidden = !ME.length; mbx.querySelector('b').textContent = ME.length || ''; }
  // 12/20 지시 흐름(flow.js) — 자료가 있으면 '진행·끝' 두 칸 자리를 지시 → 실행 → 결과 판으로
  const fw = window.WRFlow && !demo ? WRFlow.side({ data, av, NM, esc, chars, working: new Set(working().map(c => c.m.base || c.m.id)) }) : '';
  if (fw) { $('#kan').className = 'kan hasflow' + (slim ? ' slim' : ''); $('#kan').innerHTML = (slim ? '' : kc(0) + kc(1)) + fw; }
  fitKan(); if (fw) WRFlow.fit();
  const ev = mergedEvents().slice(0, 30), off = all.filter(c => (c.st.state || 'off') === 'off');
  $('#tcnt').innerHTML = `${ev.length}줄${off.length ? ` · <a href="#" id="offl">연결 전 ${off.length}명</a>` : ''}`;
  const hm = iso => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(iso));
  renderIdle();
  $('#talk').innerHTML = ev.length ? ev.map(e => `<div class="tr${e.who === 'me' ? ' me' : e.who === 'lead' ? ' lead' : ''}"><s>${new Date(e.at).toDateString() === new Date().toDateString() ? hm(e.at) : new Date(e.at).toLocaleDateString('en-US', { month: '2-digit', day: '2-digit', timeZone: 'Asia/Seoul' })}</s><span class="dt" style="background:${mcol(e.who)}"></span><span><b>${e.who === 'me' ? '석스님' : esc(NM(e.who))}</b>${esc(e.text)}</span></div>`).join('') : '<div class="rempty">아직 대화가 없습니다</div>';
  fitTalk();
}
function fitTalk() {   // 칸 아래에 줄이 반만 걸리지 않게 온전한 줄까지만 높이를 잡는다(나머지는 밀어서 봄)
  const t = $('#talk'); t.style.maxHeight = ''; const room = t.clientHeight, y0 = t.getBoundingClientRect().top + t.clientTop - t.scrollTop;
  if (t.scrollHeight <= room + 1) return;
  let h = 0; for (const r of t.children) { const b = r.getBoundingClientRect().bottom - y0; if (b > room + 1) break; h = b; }
  if (h) t.style.maxHeight = h + 'px';
}
addEventListener('resize', fitTalk);
$('#tcnt').addEventListener('click', e => { if (e.target.id !== 'offl') return; e.preventDefault(); const off = REAL().filter(c => (c.st.state || 'off') === 'off'); toast('연결 전: ' + off.map(c => nmOf(c)).join(' · ') + ' — 기록 통로가 생기면 입구로 들어옵니다'); });
for (const col of ['#colL']) {
  const e = $(col);
  e.addEventListener('click', ev => {
    const k = ev.target.closest('[data-ask]'); if (k) { const a = (data?.asks || []).find(x => x.id === k.dataset.ask); if (a) openAsk(a); return; }
    const td = ev.target.closest('[data-todone]'); if (td) { ev.preventDefault(); todoDone(td.dataset.todone); return; }
    const re = ev.target.closest('[data-relay]'); if (re) { WRMe.pick(re.dataset.relay); renderCards(); return; }
    const rc = ev.target.closest('[data-who]'), c = rc && chars[rc.dataset.who]; if (c && c.room) openMon(c.room, c.m.id);
  });
  e.addEventListener('mouseover', ev => { const rc = ev.target.closest('[data-who]'), rm = rc && chars[rc.dataset.who]?.room; ROOMS.forEach(r => r.el.classList.toggle('hov', rm === r.id)); });
  e.addEventListener('mouseleave', () => ROOMS.forEach(r => r.el.classList.remove('hov')));
}

/* ---------- 방 모니터 ---------- */
function useBar(st) {
  const u = st.use; if (!u || u.pct == null) return '사용량 모름 — 계정에 아직 기록이 없음';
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
  if (st.result) h += `<details class="dt"><summary>결과 앞부분</summary><div class="tx">${esc(st.result)}</div></details>`;
  return h;
}
function renderMon() {
  if (!monRoom) return;
  const r = RM[monRoom], occ = inRoom(monRoom);
  $('#monpic').style.backgroundImage = `url(img/top/${r.id}.webp?v=3)`;
  $('#monh').textContent = r.name;
  const w = occ.filter(c => c.st.state === 'work').length;
  $('#monsub').textContent = occ.length ? `${occ.length}명 · 일하는 ${w}명${occ.some(c => c.path.length) ? ' · 오는 동료 있음' : ''}` : '지금 비어 있습니다';
  $('#mstage').style.backgroundImage = `url(img/room/${r.id}.webp?v=3)`;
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
        <dt>깨우는 방법</dt><dd>${esc(c.m.wake || '')}</dd>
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
let GOALS = null, BOARD = { chips: [], of: {} }; const GMEM = {};
// 12/19 석스님 "목표마다 도형·색을 다르게 — 클로드 A2 옆에 녹색 동그라미가 있으면 아~ 쟤는 이걸 하는구나" · 12/20 "새 목표의 도형과 실제 일하는 애의 도형이 동일하게 … 헛돌지 않게"
// → 윗줄과 이름표가 같은 목표판(goals.js board()) 하나를 함께 그린다. 여기서 도형을 따로 고르지 않는다
function syncGoals(force) {
  const src = data?.goals?.length ? data.goals : GOALS; if (!src || !window.GOALBOOK) return;   // 서버 상태에 실려 온 목표가 먼저(배포를 안 기다림), 없으면 goals.json
  const W = [], S = st => ({ state: st.state, project: st.project, task: st.task, why: st.why, goal: st.goal, src: st.src });
  for (const [id, c] of Object.entries(chars)) if (!c.dying) W.push({ key: id, ...S(c.st || {}) });
  for (const p of data?.projects || []) for (const x of p.steps || []) if (x.s !== 'todo') W.push({ state: 'work', project: p.name, task: x.t, goal: x.goal, at: Date.parse(x.at), done: x.s === 'done' });
  BOARD = GOALBOOK.board(src, W, GMEM);
  for (const [id, c] of Object.entries(chars)) { if (c.dying) continue;
    const t = c.el.querySelector('.tag'), g = BOARD.of[id], m = g ? g.mark : '';
    if ((t.dataset.gm || '') !== m) { if (m) t.dataset.gm = m; else delete t.dataset.gm; }
    if (g && t.dataset.gi !== g.id + g.color) { t.style.setProperty('--gc', g.color); t.dataset.gi = g.id + g.color; } else if (!g) delete t.dataset.gi;
    t.title = g ? '목표: ' + g.text : ''; }
  // 12/20 석스님 "마무리된 건 사라지고 지금 하고 있는 일이 목표로 … 각자 목표 표식": 윗줄에는 지금 화면에서 그 표식을 단 친구가 있는 목표만(끝난 것·프로젝트 칸에만 남은 것은 뺌)
  const liveG = new Set(Object.entries(BOARD.of).filter(([id, g]) => g && chars[id] && !chars[id].el.hidden).map(([, g]) => g.id));
  // 12/20 석스님 "동료일 나눔 이거 이상해.. 동료의 무슨일인지를 알아야지": show:"who" 목표는 뭉뚱그린 이름 대신 '누가: 무슨 일'을 칩에 바로 적는다
  const short = t => { t = String(t || '').replace(/^\[[^\]]*\]\s*/, '').replace(/\s+/g, ' ').trim(); return t.length > 18 ? t.slice(0, 17) + '…' : t; };
  const whoOf = g => Object.entries(BOARD.of).filter(([id, x]) => x && x.id === g.id && chars[id] && !chars[id].el.hidden).map(([id]) => ({ nm: chars[id].el.querySelector('.tag').textContent.replace(/^[^가-힣A-Za-z0-9]+/, ''), t: short(chars[id].st?.task) }));
  const one = x => x.t ? `${x.nm}: ${x.t}` : x.nm;
  const label = g => { const src0 = (src || []).find(x => x.id === g.id), w = whoOf(g);
    if (!src0 || src0.show !== 'who') return { b: g.text, tip: g.text + ' — ' + (w.length ? w.map(one).join(' / ') : `지금 ${g.n}건 하는 중: ${g.t}`) };
    if (!w.length) return { b: g.text, tip: g.text };
    return { b: one(w[0]) + (w.length > 1 ? ` 외 ${w.length - 1}` : ''), tip: (src0.tip || g.text) + ' — ' + w.map(one).join(' / ') }; };
  const h = `<div class="goals"><span class="gh">지금 목표</span>${BOARD.chips.filter(g => !g.fin && liveG.has(g.id)).map(g => { const L = label(g); return `<span class="goal${g.fin ? ' fin' : ''}" data-g="${esc(g.id)}" data-m="${esc(g.mark)}" title="${esc(L.tip)}"><i style="color:${esc(g.fin ? '#2f9b78' : g.color)}">${g.fin ? '✓' : esc(g.mark)}</i><b>${esc(L.b)}</b>${g.fin ? '<s>마무리</s>' : ''}</span>`; }).join('') || '<span class="gnone">지금 진행 중인 목표 없음</span>'}</div>`;
  if (force || h !== syncGoals.h) { syncGoals.h = h; $('#tabs').innerHTML = h; }
}
setInterval(syncGoals, 1500);
// 목표 칸을 누르면(아이패드는 마우스 올림이 없음) 그 목표를 누가 무슨 일로 하는지 칸 아래에 펼쳐 보임
document.addEventListener('click', e => { const c = e.target.closest && e.target.closest('.goal'); let P = $('#gpop');
  if (!c) { if (P) P.hidden = true; return; }
  if (!P) { P = el('div', 'gpop'); P.id = 'gpop'; document.body.append(P); }
  const [head, rest = ''] = (c.title || '').split(' — '), r = c.getBoundingClientRect();
  P.innerHTML = `<b>${esc(head)}</b>` + rest.split(' / ').filter(Boolean).map(x => `<div>${esc(x)}</div>`).join('');
  Object.assign(P.style, { left: Math.min(innerWidth - 330, r.left) + 'px', top: r.bottom + 6 + 'px' }); P.hidden = false; }, true);
async function loadGoals() { try { const r = await fetch('goals.json?t=' + Date.now(), { cache: 'no-store' }); if (r.ok) { GOALS = (await r.json()).goals || []; syncGoals(); } } catch (e) { /* 다음에 */ } }
function renderTabs() {
  tab = 'all'; syncGoals(true);   // 12/19 석스님 — 맨 윗줄은 '지금 목표'만(동시 진행·일하는 수는 오른쪽 숫자 카드에 있음)
}
$('#tabs').addEventListener('click', e => { const b = e.target.closest('.tab'); if (!b) return; tab = b.dataset.t; { const pn = tabName() || ''; $('#cpj').value = pn; if (pn && leadMap[pn]) $('#cto').value = leadMap[pn]; } for (const id in chars) apply(id, chars[id].st, false); renderTabs(); renderCards(); });
function renderSrc() {
  const e = $('#src');
  if (demo) { e.className = 'src demo'; e.textContent = '시연 화면'; return; }
  if (!data) { e.className = 'src'; e.textContent = srcErr ? srcErr + ' · 다시 읽는 중' : '상태 읽는 중'; return; }
  if (srcErr) { e.className = 'src'; e.textContent = `${srcErr} · 마지막 상태 ${ago(data.updated)}`; return; }
  e.className = 'src real'; e.innerHTML = `${data.live ? '실시간' : '기록'} · ${esc(ago(data.updated))}<span class="cn"> · 기록 연결 ${roster.filter(m => (data.connected || []).includes(m.id)).length}/${roster.length}</span>`;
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
  const q = jget(OB).map(x => ({ at: x.at, who: 'me', text: `명령 → ${chars[x.lead]?.m.name || '대장'} — ${x.text} (서버 연결을 기다리는 중, 연결되면 자동으로 보냄)` }));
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
  if (q.length) { $('#clast').innerHTML = `<b style="color:var(--work)">보내는 중 ${q.length}</b> 서버가 연결되면 자동으로`; return; }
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
      toast('서버에 잠깐 연결되지 않아 이 기기에 저장해 뒀어요 — 연결되는 대로 자동으로 보냅니다');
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
  try { const d = await getJSON(STATE_URLS[LOCAL ? 1 : 0]); if (d && d.members) { srcErr = ''; return d; } srcErr = '상태가 비어 있음'; }
  catch (e) { srcErr = e.message === '401' ? '로그인이 풀림' : '서버가 바쁨'; if (e.message === '401' && !LOCAL) door.at('lock'); }
  return null;
}
/* 끝났거나 소식이 끊긴 친구는 곧장 휴게실로(12/18 석스님 "끝나고 거기 남으면 안 됨").
   마지막 소식에서 일 30분(실행기가 지금 돌린다고 한 일은 4시간)·회의 30분·배달 10분·답 기다림 60분이 지나면 쉬는 중. */
const STALE = { work: 30, meet: 30, deliver: 10, wait: 60 };
/* 12/20 석스님 캡처 '✚ ���� A ���� ��…': 글자가 깨져 온 보고 줄(윈도 셸이 한글을 다른 인코딩으로 보냄)이 목표·이름표에 그대로 떴다.
   깨진 글자(U+FFFD)는 지우고, 깨진 글이 반 넘는 칸은 비운다(프로젝트가 비면 '그 밖의 일'). */
function unbreak(o) {
  if (typeof o === 'string') { if (!o.includes('\uFFFD')) return o; const n = (o.match(/\uFFFD/g) || []).length, t = o.replace(/\uFFFD+/g, '').replace(/\s{2,}/g, ' ').trim(); return n * 2 > o.length || t.replace(/[\s\dA-Za-z.,:;()\-—·|/]/g, '').length < 2 ? '' : t; }
  if (Array.isArray(o)) { for (let i = 0; i < o.length; i++) o[i] = unbreak(o[i]); return o; }
  if (o && typeof o === 'object') for (const k in o) o[k] = unbreak(o[k]);
  return o;
}
function fresh(st) {
  if (st.state === 'work' && st.work_until) {
    return Date.parse(st.work_until) > Date.now() ? st : { ...st, state: 'rest', kind: 'rest', task: '받은 일감의 시한이 지남' };
  }
  // 12/19 점검 ③ 네온: 일감 통로(req/) 일은 서버가 시한(limit)+10분을 넘기면 '멈춤 의심'으로 바꿔 주므로, 화면은 그 시한까지 일로 둔다(옛: 30분 뒤 거실로)
  const lim = st.state === 'work' && /^일감 통로 req\//.test(st.src || '') ? Math.max(STALE.work, (+st.limit || 0) + 15)
    : st.state === 'work' && st.live && /^실행기/.test(st.src || '') ? 240
    : st.state === 'work' && +st.hold_min ? Math.max(STALE.work, +st.hold_min) : STALE[st.state];   // 세션 보고는 자동 고리가 5분마다 살아 있음을 보내므로 30분 · 12/20 받은 일(대화 탭 받음·지휘 편지·B 일감)은 서버가 준 hold_min까지 '작업 중'
  const t = st.last || st.since;
  if (!lim || !t || data?.source === 'demo' || (st.state === 'wait' && st.why)) return st;   // 순서 코드가 잡은 막힘(why)은 저절로 휴게실로 보내지 않음(12/18 협의체)
  const min = (Date.now() - new Date(t)) / 60000;
  return min > lim ? { ...st, state: 'rest', kind: 'rest', live: false, task: '소식 끊김 — 휴게실로 (' + (st.task || '') + ')', since: t } : st;
}
/* 12/20 석스님 "네온2·3이 일하고 있으면 네온이 앉아 있는걸로 나오면 이상하잖아 … 그 회사 상품은 대기실에서 사라지게":
   본체 줄이 쉼·끝인데 같은 계정의 동시 일(also)이 살아 있으면 본체는 쉬는 자리에서 빠지고(away) 분신만 남는다(아래 awayIdle). */
const IDLE = ['rest', 'sleep', 'done'];
const asSt = a => ({ state: a.state === 'wait' ? 'wait' : a.state === 'meet' ? 'meet' : 'work', kind: a.kind || 'code', task: a.task, sid: a.sid || '', project: a.project || '', goal: a.goal || '', since: a.since, last: a.last || a.since, model: a.model || '', why: a.why || '' });
const liveAlso = a => a && a.why !== '통로 멈춤' && !['rest', 'sleep', 'off', 'done'].includes(a.state) && fresh(asSt(a)).state !== 'rest';   // 12/20 아스트라: 소식 끊긴 동시 일은 '일함'으로 세지 않음
const liveList = st => (st.also || []).filter(liveAlso).sort((a, b) => String(a.since || '').localeCompare(String(b.since || '')) || String(a.sid || '').localeCompare(String(b.sid || '')));   // 시작 순 — 들어오는 순서가 바뀌어도 번호가 안 바뀜
const limSleep = st => st.state === 'sleep' && !!st.limit;   // 한도 잠(일감 시한 limit 분과 헷갈리지 않게 잠일 때만)
/* 12/20 석스님 "듀엣 같은 경우도 클로드 b잖아 … 오퍼스 b가 열일하고 있으면 대기실에서 빠져야지":
   같은 계정·같은 회사(명부 pool — B 듀엣=클로드 B)에서 누구든(본체·분신) 일하면, 그 묶음의 쉬는 캐릭터는 자리에서 빠져 안 보인다.
   한도 잠(limit)은 그대로 수면실. */
const POOLOF = id => chars[id]?.m.pool || id;
const BUSY = ['work', 'meet', 'wait', 'deliver'];
function awayIdle(S) {
  const busy = new Set();
  for (const id in S) {
    const st = S[id]; if (!st) continue;
    if (BUSY.includes(st.state) || liveList(st).length) busy.add(POOLOF(id));
  }
  for (const id in S) {
    const st = S[id];
    if (!st || !(IDLE.includes(st.state) || (st.state === 'off' && liveList(st).length)) || limSleep(st) || !busy.has(POOLOF(id))) continue;   // 본체가 off여도 동시 일이 살아 있으면 분신은 그림
    const who = Object.keys(S).filter(o => o !== id && POOLOF(o) === POOLOF(id) && (BUSY.includes(S[o].state) || liveList(S[o]).length)).map(o => chars[o]?.m.name).filter(Boolean);
    S[id] = { ...st, state: 'off', away: true, task: '같은 계정' + (who.length ? '(' + who.join('·') + ')' : '') + '이 다른 방에서 일하는 중 — 휴게실에는 표시하지 않음', src: (st.src ? st.src + ' · ' : '') + '같은 계정 묶음 규칙' };
  }
}
function applyData(d, instant) {
  if (d.members?.lead) {   // 대장 듀엣 = 클로드 A(같은 계정) — 옛 상태 파일도 한 캐릭터로
    const L = d.members.lead, C = d.members.ca; delete d.members.lead;
    if (!C || (!['work', 'meet'].includes(C.state) && ['work', 'meet'].includes(L.state))) d.members.ca = { ...L, also: [...(L.also || []), ...(C?.also || [])] };
    else if (L.also?.length) C.also = [...(C.also || []), ...L.also];   // 12/20 아스트라: 버리는 쪽 동시 일도 남김
  }
  for (const e of d.events || []) if (e.who === 'lead') e.who = 'ca';
  unbreak(d);
  data = d;
  for (const a of Array.isArray(d.asks) ? d.asks : []) {   // 다른 기기·텔레그램에서 고른 승인도 물은 친구가 반응(방금 2분 안 답만, 처음 열 때는 표시만)
    if (a?.state !== 'answered' || EMO_ASK.has(a.id)) continue;
    if (instant || !a.answered_at || Date.now() - new Date(a.answered_at) > 120000) { EMO_ASK.add(a.id); continue; }
    askEmote(a, a.choice);
  }
  for (const j of d.join || []) addMember(j, false);
  const S = {};
  for (const id in chars) if (!chars[id].m.clone) S[id] = d.members?.[id] ? fresh(d.members[id]) : (chars[id].m.wake ? { state: 'rest', task: '대기 — 부르면 바로 옵니다', src: '깨우는 방법: ' + chars[id].m.wake } : { state: 'off' });
  awayIdle(S);
  for (const a of d.asks || []) if (a.state === 'open' && !ANSWERED.has(a.id) && S[a.who] && IDLE.includes(S[a.who].state)) S[a.who] = { ...S[a.who], state: 'off', away: true, asking: true };   // 쉬는 친구가 물으러 왔으면 몸은 승인실 하나만
  WRSeats.limits(S, d.usage, liveList);   // 잰 사용량이 0%이고 다시 차는 때가 남은 AI만 제한으로 봄
  for (const id in S) { try { apply(id, S[id], instant); } catch (e) { wrErr(e, id); } }   // 12/21 한 캐릭터 오류가 화면 전체를 멈추지 않게
  try { syncClones(instant); } catch (e) { wrErr(e, '분신'); }
  if (tab !== 'all' && !(d.projects || []).some(p => p.id === tab)) tab = 'all';
  window.WRRail?.set(data?.map);
  renderTabs(); renderCards(); renderSrc(); window.WRPcs?.render({ links: data?.links, members: data?.members, all: REAL(), av, NM, esc }); fillTo(); renderBar(); if (monRoom) renderMon();
}
async function poll(first) {
  if (demo && !autoDemo) return;   // 12/19 점검 ④: 손으로 켠 시연만 조회를 쉼 — 자동 시연(첫 조회 실패) 중에도 실제 자료를 계속 찾음
  const seq = ++pollSeq;
  const d = await loadState();
  if (seq !== pollSeq) return;   // 늦게 온 옛 응답이 새 상태를 덮지 않게(8초 주기·화면 복귀 조회 겹침)
  if (d && autoDemo) { autoDemo = false; demo = false; clearInterval(demoT); $('#demo').setAttribute('aria-pressed', false); toast('실제 상태가 들어와 시연을 껐어요'); }
  const still = first || document.hidden;   // 가려진 화면은 움직임이 멈추므로 걷기 없이 바로 제자리에
  if (d) {
    for (const [id, edit] of todoEdits) if (edit.saved < seq && !edit.bar.isConnected) todoEdits.delete(id);
    lastReal = d; applyData(d, still);
  }
  else if (lastReal) applyData(lastReal, still);   // 상태 길이 끊겨도 무소식 만료는 계속 계산
  else if (first && LOCAL) { setDemo(true, '실제 상태 파일을 아직 못 읽어 시연으로 보여 줍니다'); autoDemo = true; }
  renderSrc();
}

/* ---------- 시연 엔진 ---------- */
const DEMO_P = [
  { id: 'd1', name: '석코노미 12/19호', steps: ['증권가 리포트 모으기', '산업 구조 초안', '인뎁스 초안', '숫자 대조', '윤문', '검수', '표지', '발행 잠금'] },
  { id: 'd2', name: '실적 레이더 갱신', steps: ['새 어닝콜 받기', '문답 나누기', '한국어 풀이', '카드 다시 만들기', '화면 반영'] },
  { id: 'd3', name: 'AI 작업실 1주차', steps: ['이름표 5개', '상태 장부', '배정 코드', '구독 전용 막기', '화면 연결', '시험'] },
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
  const m = { id: j.id, name: j.name, acct: j.acct || '새 계정', sprite: j.sprite || 'new_mint', hue: j.hue || 0, tier: j.tier || '시간', home: j.room || 'research', wake: j.wake || '', pool: j.pool || '' };
  roster.push(m);
  const c = makeChar(m);
  if (arrive) {
    c.el.hidden = false; c.x = GATE.x; c.y = GATE.y; c.wave = 1.4; c.room = null;
    
    setTimeout(() => apply(m.id, { state: 'rest', task: '방금 도착 — 휴게실에서 첫 일 기다림', since: new Date().toISOString(), src: '새 계정 연결' }, false), 50);
  }
  return c;
}
function roomDone(id) { const t = RM[id]?.tl; if (!t) return; t.classList.add('did'); clearTimeout(t.did); t.did = setTimeout(() => t.classList.remove('did'), 6000); }
function burst(x, y, n = 26) {
  const C = ['#e8775a', '#f2c14e', '#4fae7b', '#7a6ee0', '#3a9bd1'];
  for (let i = 0; i < n; i++) {
    const b = el('div', 'burst', { left: x + 'px', top: y + 'px', background: C[i % 5] }); map.append(b);
    const a = Math.random() * Math.PI * 2, r = 60 + Math.random() * 80;
    b.animate([{ transform: 'translate(0,0) rotate(0)', opacity: 1 }, { transform: `translate(${Math.cos(a) * r}px,${Math.sin(a) * r - 40}px) rotate(${Math.random() * 540}deg)`, opacity: 0 }], { duration: 1100 + Math.random() * 500, easing: 'cubic-bezier(.2,.7,.3,1)' }).onfinish = () => b.remove();
  }
}
/* 12/21 승인실 — 서류판 든 캐릭터를 누르면 질문·보기(추천 표시), 고르면 서버에 답(물은 세션은 ?id로 받고, 명령 길로도 감) */
let ASKNOW = null;
function openAsk(a) {
  ASKNOW = a; const c = chars[a.who];
  $('#asksub').textContent = `${c ? NM(a.who) : a.who}${a.project ? ' · ' + a.project : ''} · ${ago(a.at)}`;
  $('#askq').textContent = a.q; $('#askwhy').textContent = a.why || '';
  $('#askops').innerHTML = (a.options || []).map(o => `<button type="button" class="askop${o.rec ? ' rec' : ''}" data-k="${esc(o.k)}"><b>${esc(o.k)}.</b><span>${esc(o.t)}</span>${o.rec ? '<i class="rt">추천</i>' : ''}</button>`).join('');
  $('#asknote').value = ''; $('#askmsg').textContent = ''; $('#asksend').hidden = true;
  $('#askm').hidden = false;
}
async function sendAsk(k) {
  const a = ASKNOW; if (!a) return;
  const note = $('#asknote').value.trim();
  if (!k && !note) return;
  document.querySelectorAll('#askops .askop').forEach(b => b.disabled = true); $('#askmsg').textContent = '보내는 중…';
  try {
    if (LOCAL || demo) { /* 시험 화면: 서버 없이 닫기만 */ } else {   // 보기 전용 화면에서 허락된 단 하나의 쓰기(석스님 12/21 "거기서 선택하면 반영") — api()의 쓰기 막음과 따로
      const r = await fetch('/api/workroom/answer', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id: a.id, choice: k || '', note }) });
      const j = await r.json().catch(() => ({})); if (!r.ok || !j.ok) throw new Error(j.error || r.status);
    }
    ANSWERED.add(a.id); $('#askm').hidden = true; ASKNOW = null;
    askEmote(a, k);
    const o = (a.options || []).find(x => x.k === k);
    toast(o ? `${k}. ${o.t} — 골랐어요. ${NM(a.who)}에게 전했어요` : '적은 말을 전했어요');
    if (data) syncClones(false); renderCards();
  } catch (e) { $('#askmsg').textContent = '못 보냄: ' + e.message + ' — 다시 눌러 주세요'; document.querySelectorAll('#askops .askop').forEach(b => b.disabled = false); }
}
document.addEventListener('DOMContentLoaded', () => {
  $('#askx')?.addEventListener('click', () => { $('#askm').hidden = true; });
  $('#askm')?.addEventListener('click', e => { if (e.target.id === 'askm') $('#askm').hidden = true; });
  $('#askops')?.addEventListener('click', e => { const b = e.target.closest('.askop'); if (b) sendAsk(b.dataset.k); });
  $('#asknote')?.addEventListener('input', () => { $('#asksend').hidden = !$('#asknote').value.trim(); });
  $('#asksend')?.addEventListener('click', () => sendAsk(''));
});
function wrErr(e, where) { console.error('작업실 오류', where, e); if ((wrErr.n = (wrErr.n || 0) + 1) <= 2) toast('화면 오류(' + where + '): ' + (e && e.message || e)); }
addEventListener('error', e => wrErr(e.error || e.message, '화면'));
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
  $('#j2msg').textContent = `${name}가 이 기기에서는 바로 들어왔습니다. 다른 기기와 서버 배정에도 반영하려면 아래 단추로 깃허브 새 파일 화면을 열고 'Commit changes'를 한 번 누르세요. 그 뒤 서버가 2분 안에 상태 파일에 넣고, ${$('#jwake').value} 길로 깨웁니다.`;
  setTimeout(() => { $('#modal').hidden = false; $('#step1').hidden = true; $('#step2').hidden = false; }, 2600);
});

/* ---------- 시계·돌리기 ---------- */
function clock() { $('#clock').textContent = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date()); }
let last = performance.now(), cardT = 0, tagT = 0, moving = false;
/* 12/19 작업실 점검 ② ②: 거실 소파처럼 붙어 앉으면 이름표가 겹쳐 '아스트라 ᄏ로' 네온'처럼 읽힘 — 보이는 이름표끼리 겹치면 위아래로 비켜 놓음(충돌 검사) */
function untangleTags() {
  const T = [], minis = [], R = ROOMS.map(r => r.el?.getBoundingClientRect()).filter(b => b && b.width);
  const waitN = Object.values(chars).filter(o => !o.el.hidden && o.room === 'waitroom').length;
  for (const c of Object.values(chars)) {
    if (c.el.hidden) continue;
    const t = c.el.querySelector('.tag');
    c.el.classList.toggle('mini', (innerWidth < 641 || !WRMe.named(data, c.m.base || c.m.id)) && !c.st.asking && c.st.state !== 'wait' && !!BOARD.of[c.m.id] && (innerWidth < 901 || innerHeight > innerWidth || Object.values(chars).some(o => o !== c && !o.el.hidden && o.room === c.room && o.st.state === 'work')));
    c.el.classList.toggle('tiny', c.room === 'dev' && c.el.classList.contains('mini') && (innerWidth < 641 || Object.values(chars).filter(o => !o.el.hidden && o.room === 'dev').length > 3));   // 개발실이 붐비면 일 표시를 줄여 서로 겹치지 않게
    c.el.classList.toggle('dense', innerWidth < 641 && ['dev', 'lounge', 'waitroom', 'media'].includes(c.room) && !c.st.asking || c.room === 'waitroom' && waitN > 4);   // 휴대폰 전체 지도에서는 표식이 얼굴을 덮으므로 방 이름의 사람 수만 둠. 방을 누르면 보임. 대기실은 다섯 명부터 어느 화면에서나(이름표가 옆 친구 것으로 읽힘, 디자인팀 12/30)
    c.el.classList.toggle('goal2', innerWidth < 641 && c.el.classList.contains('mini') && WRMe.named(data, c.m.base || c.m.id));
    if (!t || !t.offsetWidth) continue;   // display:none(쉬는 중 이름표 숨김)은 빼고
    if (c.el.classList.contains('mini') && !c.el.classList.contains('sel')) { t.style.setProperty('--ty', '0px'); t.style.setProperty('--tx', '0px'); t.dataset.tx = 0; const q = t.getBoundingClientRect(); const e = c.el.getBoundingClientRect(); minis.push({ t, foot: e.bottom, head: { x0: e.left + e.width * .15, x1: e.right - e.width * .15, y0: e.top + e.height * .1, y1: e.top + e.height * .6 }, x0: q.left, x1: q.right, y0: q.top, y1: q.bottom }); continue; }   // 표식만 있는 이름표는 제 머리 위에 둔다
    const r = t.getBoundingClientRect(), k = r.width / t.offsetWidth || 1, ty = parseFloat(t.style.getPropertyValue('--ty')) || 0, tx = parseFloat(t.dataset.tx) || 0, b = c.el.getBoundingClientRect();
    const fx = r.left - tx * k + r.width / 2, fy = b.bottom - b.height * .12;   // 발 자리 → 지금 선 방
    T.push({ t, k, foot: c.path.length ? 0 : b.bottom, x0: r.left - tx * k, x1: r.right - tx * k, y0: r.top - ty * k, y1: r.bottom - ty * k, room: R.find(q => fx > q.left && fx < q.right && fy > q.top && fy < q.bottom) || (!c.path.length && ROOMS.find(q => q.id === (c.room || c.dest?.room))?.el?.getBoundingClientRect()) || undefined });   // 등받이 높은 자리에 앉으면 발이 방 위로 재어져 이름표가 방 밖으로 나가던 것(12/29)
  }
  { const z = map.getBoundingClientRect().width / map.offsetWidth || 1, ph = innerWidth < 641; for (const r of ROOMS) { const l = r.tl, b = l?.getBoundingClientRect(), q = r.el?.getBoundingClientRect(); if (!b?.width || !q?.width) continue;
    const m = parseFloat(l.style.marginLeft) || 0, x = r.id === 'media' ? Math.min(0, q.right - (b.right - m * z)) / z : r.id === 'waitroom' ? -(ph ? 17 : 9) / z : r.id === 'lounge' ? -13 : 0, y = r.id === 'dev' ? -(zoomed && ph ? 36 / z : Math.max(9 / z, 10)) : r.id === 'waitroom' ? (ph && !zoomed ? -9 / z : -35) : r.id === 'media' && ph && !zoomed ? (q.bottom + 1 - b.top) / z + (parseFloat(l.style.marginTop) || 0) : r.id === 'lounge' ? -44 : 0;   // 대기실 이름은 침대 위 복도로(자는 얼굴을 덮지 않게), 휴대폰의 창작실 이름은 방 아래 바깥벽으로(앉은 발과 피아노 앞 얼굴을 덮지 않게, 디자인팀 12/30), 거실 이름은 복도와 위쪽 방 사이 벽 위로(걷는 친구 얼굴을 덮지 않게)
   
    if (Math.abs(x - m) > .5) l.style.marginLeft = x + 'px'; if (Math.abs(y - (parseFloat(l.style.marginTop) || 0)) > .5) l.style.marginTop = y + 'px'; } }   // 방 이름이 바깥벽에 걸리지 않게, 소파와 책상에 앉은 친구 얼굴을 덮지 않게
  T.sort((a, b) => a.y0 - b.y0 || a.x0 - b.x0);
  const PCS = window.WRPcs?.boxes() || [], lap = (a, b) => a.x0 < b.x1 + 1 && a.x1 > b.x0 - 1 && a.y0 < b.y1 + 1 && a.y1 > b.y0 - 1;
  /* 컴퓨터 화면의 불을 가리는 일 표시는(켜짐과 꺼짐이 안 보임, 석스님 12/30) 머리 위에서 내려 의자 발치나 옆에 둔다. 화면은 절대 덮지 않고, 얼굴과 다른 표시는 가장 덜 덮는 자리로 */
  const area = (a, b) => Math.max(0, Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)) * Math.max(0, Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0)), bad = m => PCS.some(b => lap(m, b));
  if (minis.some(bad)) { const done = minis.filter(m => !bad(m)), heads = minis.map(m => m.head).concat(ROOMS.map(r => r.tl?.getBoundingClientRect()).filter(b => b?.width).map(b => ({ x0: b.left, x1: b.right, y0: b.top, y1: b.bottom })));
    for (const m of minis.filter(bad).sort((a, b) => a.x0 - b.x0)) { const h = m.y1 - m.y0, w = m.x1 - m.x0, k = w / m.t.offsetWidth || 1, to = ([x, y]) => ({ x0: m.x0 + x, x1: m.x1 + x, y0: m.y0 + y, y1: m.y1 + y });
      const cost = v => { const q = to(v); return bad(q) ? 1e9 : heads.concat(done).reduce((n, b) => n + area(q, b) * (b === m.head ? 1 : 3), 0) + (Math.abs(v[0]) * 3 + Math.abs(v[1])) * w * .15; };
      const v = [m.foot + h * .1, m.foot - h * .2, m.foot - h * .6].flatMap(y => [0, .35, -.35, .7, -.7].map(x => [x * w, y - m.y0])).reduce((a, b) => cost(b) < cost(a) - .5 ? b : a);
      Object.assign(m, to(v)); done.push(m); m.t.dataset.tx = Math.round(v[0] / k); m.t.style.setProperty('--tx', m.t.dataset.tx + 'px'); m.t.style.setProperty('--ty', Math.round(v[1] / k) + 'px'); } }
  const put = ROOMS.map(r => r.tl?.getBoundingClientRect()).filter(b => b && b.width).map(b => ({ x0: b.left, x1: b.right, y0: b.top, y1: b.bottom })).concat(minis, PCS), hit = (a, d, e) => put.some(b => a.x0 + e < b.x1 - 1 && a.x1 + e > b.x0 + 1 && a.y0 + d < b.y1 - 1 && a.y1 + d > b.y0 + (b.who === a.t ? b.top : 1));   // 제 머리 위에는 살짝 걸쳐도 된다. 막으면 옆 친구에게 가서 붙었다(12/29)
  // 12/20 dot 검토: 음악·영상실 뮤즈 이름표가 위 대기실에 걸려 그 방 사람처럼 보임 → 이름표는 선 방 안에서만 비켜 남(옆 → 아래 순서), 자리가 없을 때만 예전처럼 위로
  // 12/21 리서치실: 앞 친구 이름표가 뒤 친구 얼굴을 덮어 그 친구가 안 보임 → 다른 친구들 머리(몸 위쪽 55%)도 피할 자리로 넣음
  for (const c of Object.values(chars)) { if (c.el.hidden || c.path.length || !c.dest || c.dest.room === 'lounge') continue; const b = c.el.getBoundingClientRect(), o = (c.nb || 0) * b.height / SZ; if (b.width) put.push({ who: c.el.querySelector('.tag'), top: b.height * .14, x0: b.left + b.width * .15, x1: b.right - b.width * .15, y0: b.top + o, y1: b.top + o + b.height * .55 }); }   // 튀는 몸짓을 뺀 제자리 머리
  const inR = (a, d, e) => !a.room || (a.y0 + d > a.room.top - 2 && a.x0 + e > a.room.left - 4 && a.x1 + e < a.room.right + 4);
  const under = a => { if (!a.foot || !a.room || a.y0 > a.room.top - 2) return null; const w = a.x1 - a.x0, x = Math.max(a.room.left + 2, Math.min(a.x0, a.room.right - w - 2)), v = [a.foot - a.y0, x - a.x0]; return a.foot + a.y1 - a.y0 < a.room.bottom + 2 && !hit(a, ...v) ? v : null; };   // 몸이 방 위로 솟은 자리는 발밑, 방 벽 안쪽에. 캐릭터를 가리지 않는다
  for (const a of T) {
    const px = +a.t.dataset.tx || 0, cost = v => Math.abs(v[0]) + Math.abs(v[1]) * .6 + (v[1] && px && v[1] * px < 0 ? 6 * a.k : 0);   // 좌우로 깜빡이지 않게 지금 쪽을 먼저
    // 12/20 B: 폰·아이패드 거실에 7명 앉으면 후보가 모자라 [0,0]으로 포개졌음 → 후보를 위아래 세 줄·옆 다섯 칸으로 넓히고, 그래도 없으면 덜 겹치는 자리
    const h = a.y1 - a.y0 + 1, w = a.x1 - a.x0, hw = w / 2 + 13 * a.k, C = [0, -h, h * .7, h * 1.3, -2 * h, h * 2.1, -3 * h].flatMap(d => (d > 0 ? [-hw, hw, -hw - w * .6, hw + w * .6] : [0, -w * .35, w * .35, -w * .7, w * .7, -w * 1.05, w * 1.05]).map(e => [d, e])).concat(a.room && a.y0 < a.room.top ? [w / 2 + 24 * a.k, -w / 2 - 24 * a.k].map(e => [a.room.top - a.y0 + 2, e]) : []).sort((p, q) => cost(p) - cost(q));   // 몸이 방 위로 솟은 자리는 방 안쪽 옆에
    const ovl = (d, e) => put.reduce((s, b) => s + Math.max(0, Math.min(a.x1 + e, b.x1) - Math.max(a.x0 + e, b.x0)) * Math.max(0, Math.min(a.y1 + d, b.y1) - Math.max(a.y0 + d, b.y0)) * (b.pc ? 20 : 1), 0);
    const cur = [(parseFloat(a.t.style.getPropertyValue('--ty')) || 0) * a.k, px * a.k], best = C.find(v => inR(a, ...v) && !hit(a, ...v)), better = best && cost(best) < cost(cur) - 1;
    a.t._bt = better ? (a.t._bt || 0) + 1 : 0;   // 더 좋은 자리가 2초(0.3초 × 7번) 이어서 비어 있을 때만 옮김
    const keep = (cur[0] || cur[1]) && inR(a, ...cur) && !hit(a, cur[0], cur[1]) && a.t._bt < 7;   // 지금 자리가 괜찮으면 그대로(이리저리 옮기지 않음)
    const [d, e] = under(a) || (keep ? cur : null) || best || [0, -h, -2 * h, h, -3 * h, 2 * h].map(v => [v, 0]).find(v => !hit(a, ...v)) || C.reduce((m, v) => { const o = ovl(...v) + (inR(a, ...v) ? 0 : w * h * .3) + cost(v) * .01; return o < m[1] ? [v, o] : m; }, [[0, 0], Infinity])[0];
    put.push({ x0: a.x0 + e, x1: a.x1 + e, y0: a.y0 + d, y1: a.y1 + d });
    const v = Math.round(d / a.k) + 'px', u = Math.round(e / a.k);
    if (a.t.style.getPropertyValue('--ty') !== v) a.t.style.setProperty('--ty', v);
    if ((+a.t.dataset.tx || 0) !== u) { a.t.dataset.tx = u; a.t.style.setProperty('--tx', u + 'px'); }   // 12/20 B: 옆 비킴도 scale(--zs) 뒤에 — 예전 translate 속성은 지도 축소(s)만큼 줄어 폰에서 옆으로 덜 비켜 포개졌음
  }
}
function loop(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now;
  let mv = false;
  envTick(dt); courierTick(dt); fxTick(dt);
  for (const id in chars) { const c = chars[id]; if (c.path.length) mv = true; try { tickChar(c, dt); } catch (e) { wrErr(e, id); } if (c.dying && c.el.hidden) dropChar(id); }
  roomCount(); WRSay.tick(chars, now);   // 말풍선: 걷는 동안만 한 줄(say.js)
  paperTick(dt);   // 12/20: 사람이 움직인 다음에 종이를 옮김 — 뛰는 친구 손에서 종이가 한 박자 뒤처지던 것
  cardT += dt; tagT += dt;
  if (tagT > .3) { tagT = 0; untangleTags(); }
  if ((moving && !mv) || cardT > 20) { cardT = 0; renderCards(); if (monRoom) renderMon(); }
  moving = mv;
  requestAnimationFrame(loop);
}

/* 12/21 석스님 "승인 받으러 오는 애들 텔레그램에도 … 거기서 선택하면 너한테 전달" — 텔레그램 「연합 작전 중계」 방 글의 보기 단추는
   /workroom/?ask=<번호>&pick=<A~D> 주소. 잠금이 풀린 뒤 한 번만 고른 답을 보내고 주소에서 지움. 이미 답한 건은 서버가 그 답을 돌려줌(두 번 처리 없음). */
async function deepAsk() {
  const q = new URLSearchParams(location.search), id = q.get('ask'), k = (q.get('pick') || '').toUpperCase().slice(0, 1);
  if (!id) return;
  q.delete('ask'); q.delete('pick'); history.replaceState(null, '', location.pathname + (q.toString() ? '?' + q : '') + location.hash);
  if (LOCAL || demo) return;
  if (!/^[A-D]$/.test(k)) { OPENASK = id; return; }
  try {
    const r = await fetch('/api/workroom/answer', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id, choice: k }) });
    const j = await r.json().catch(() => ({})); if (!r.ok || !j.ok) throw new Error(j.error || r.status);
    ANSWERED.add(id);
    toast(j.again ? `이미 답한 질문이에요 — 그때 고른 ${j.choice || '답'} 그대로 둡니다` : `${k} — 골랐어요. 물은 친구에게 전했어요`);
  } catch (e) { toast('승인 답을 못 보냈어요: ' + e.message + ' — 승인실에서 다시 골라 주세요'); }
}
/* 12/21 승인실 앱 알림 — 석스님 "나한테 해야 할 연락은 이 앱의 알림기능으로도". 자산관리사와 같은 웹 푸시, 범위 /workroom/ */
const STANDALONE = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const ub64 = s => { const b = atob((s + '='.repeat((4 - s.length % 4) % 4)).replace(/-/g, '+').replace(/_/g, '/')); return Uint8Array.from([...b].map(c => c.charCodeAt(0))); };
function bellPaint(on) {   // 12/21 석스님 "좌우로 미는 형식이든 좀 더 명확하게" — 켜짐: 초록 막대·동그라미 오른쪽 / 꺼짐: 회색·왼쪽
  const b = $('#bell'); if (!b) return;
  b.setAttribute('aria-checked', on); b.classList.toggle('on', on);
  b.querySelector('.ts').textContent = on ? '켜짐' : '꺼짐';
  b.title = on ? '누르면 이 기기 알림을 끕니다' : '누르면 승인실 질문을 이 기기로 알려 드립니다';
}
async function bellState() {
  const b = $('#bell'); if (!b) return;
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) { bellPaint(false); return; }
  try { const r = await navigator.serviceWorker.getRegistration('/workroom/'); const s = r && await r.pushManager.getSubscription(); bellPaint(!!s); } catch { /* 그대로 */ }
}
async function bellOn() {
  if (LOCAL || demo) return toast('시연 화면에서는 알림을 켜지 않아요');
  if (!STANDALONE() && /iPad|iPhone|Macintosh/.test(navigator.userAgent) && 'ontouchend' in document) return toast('아이패드는 사파리 공유 단추 → ‘홈 화면에 추가’로 연 상황실에서 켜 주세요');
  if (!('serviceWorker' in navigator) || !('PushManager' in window)) return toast('이 브라우저는 웹 알림을 못 받아요 — 홈 화면에 추가한 상황실에서 켜 주세요');
  try {
    const reg = await navigator.serviceWorker.register('/workroom/sw.js', { scope: '/workroom/' });
    const old = await reg.pushManager.getSubscription();
    if (old) {   // 12/21 석스님 "알림 켜짐 꺼짐" — 켜져 있으면 누를 때 끔(이 기기 구독을 서버에서도 지움)
      await fetch('/api/workroom/push/unsubscribe', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ endpoint: old.endpoint }) }).catch(() => {});
      await old.unsubscribe().catch(() => {});
      toast('이 기기 알림을 껐어요 — 다시 누르면 켜져요'); return bellState();
    }
    if (await Notification.requestPermission() !== 'granted') return toast('알림 허용이 꺼져 있어요 — 기기 설정에서 켜 주세요');
    await navigator.serviceWorker.ready;
    const kr = await fetch('/api/workroom/push/key', { credentials: 'same-origin', cache: 'no-store' }); const key = kr.ok && (await kr.json()).key;
    if (!key) return toast('알림 서버가 아직 준비 중이에요');
    const sub = await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: ub64(key) });
    const r = await fetch('/api/workroom/push/subscribe', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify(sub) });
    if (!r.ok) throw new Error('서버 ' + r.status);
    await fetch('/api/workroom/push/test', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: '{}' });
    toast('알림을 켰어요 — 시험 알림 한 통을 보냈어요'); bellState();
  } catch (e) { toast('알림을 못 켰어요: ' + e.message); }
}
$('#bell')?.addEventListener('click', bellOn);
let OPENASK = '';   // 알림·텔레그램 '보기'로 열면 그 질문 서류를 바로 띄움
async function openAskById(id) {
  try { const r = await fetch('/api/workroom/asks', { credentials: 'same-origin', cache: 'no-store' }); const j = await r.json(); const a = (j.asks || []).find(x => x.id === id);
    if (!a) return; if (a.state === 'open' && !ANSWERED.has(id)) openAsk(a); else toast(`이미 답한 질문이에요${a.choice ? ' — ' + a.choice + ' 골랐어요' : ''}`);
  } catch { /* 승인실 캐릭터를 눌러 열면 됨 */ }
}
async function start() {
  $('#app').hidden = false;
  deepAsk();
  await loadHouse(); buildMap(); courierInit();
  if (LOCAL) window.WRT = { get board() { return BOARD; }, sky: () => NOWX, loadSky, chars, HE, LAMP, seatUse, RM, apply, courierBring, toF, toS, get courier() { return courier; }, PAPERS, FILED, get occ() { return OCC; }, get pool() { return POOL; }, SSET, sitExtra, emote };   // 검수(check.js)용 — 내 컴퓨터에서 열 때만
  try { const r = await getJSON('roster.json'); spares = r.spares || []; r.members.forEach(m => { roster.push(m); makeChar(m); }); } catch (e) { toast('명부를 못 읽었어요'); }
  for (const j of savedJoins()) addMember(j, false);
  fit(); paintSky(); new ResizeObserver(fit).observe($('#mapbox'));
  addEventListener('resize', () => { renderTabs(); fit(); });
  clock(); setInterval(clock, 20000);
  renderTabs(); renderSrc(); fillTo(); renderLast(); loadGoals(); setInterval(loadGoals, 120000);
  requestAnimationFrame(loop);
  const q = new URLSearchParams(location.search);
  if (q.has('demo')) setDemo(true); else await poll(true);
  if (OPENASK) openAskById(OPENASK);
  bellState();
  setInterval(() => poll(false), POLL);
  setInterval(newPage, 300000);
  pullOrders(); setInterval(pullOrders, 20000);
  addEventListener('visibilitychange', () => { if (!document.hidden) { poll(false); newPage(); } });
}
/* 열어 둔 화면이 스스로 새 판으로 바뀐다(12/30: 어제 판이 열린 채 새 자료를 잘못 그렸다). 글을 쓰는 중이거나 창이 열려 있으면 다음 차례에 */
const verOf = h => (h.match(/[\w./-]+\.(?:js|css)\?v=\d+/g) || []).map(x => x.replace(/^.*\/workroom\//, '')).sort().join();
const MYVER = verOf([...document.querySelectorAll('script[src],link[rel=stylesheet]')].map(e => e.getAttribute('src') || e.getAttribute('href')).join('\n'));
async function newPage() {
  if (LOCAL && !window.WRTEST) return;
  const a = document.activeElement; if (a && /^(INPUT|TEXTAREA)$/.test(a.tagName) && a.value || document.querySelector('.mon:not([hidden]),dialog[open]')) return;
  try { const r = await fetch(location.pathname, { cache: 'no-store', credentials: 'same-origin' }); if (!r.ok) return; const v = verOf(await r.text()); if (!v || v === MYVER || sessionStorage.getItem('wr-ver') === v) return; sessionStorage.setItem('wr-ver', v); location.reload(); } catch (e) { /* 다음 차례에 */ }
}

if (window.WRTEST) Object.assign(window, { WRpoll: poll, WRnew: newPage });   // core/workroom/pile_test.js만 쓴다
/* ---------- 잠금(실적 레이더와 같은 비밀번호·쿠키) ---------- */
let opened = false;
const Door = window.SeoksDoor, door = Door.keep({ open() { $('#pw').value = ''; $('#lock').hidden = true; if (opened) return poll(false); opened = true; start(); }, paint(s, say, busy) {
  const L = $('#lock'), was = L.hidden || L.classList.contains('busy');
  L.hidden = false; L.classList.toggle('busy', !!busy);
  if (busy) $('#lockp').innerHTML = busy; else $('#lockp').textContent = opened ? '로그인이 풀렸습니다.\n비밀번호를 한 번 다시 넣어 주세요.' : '실적 레이더, 자산관리사와 같은 비밀번호입니다.\n한 번 열면 이 기기는 1년 동안 묻지 않습니다.';
  $('#lockb').textContent = busy ? '지금 다시 열기' : '들어가기'; $('#lockmsg').textContent = say;
  if (!busy && was) setTimeout(() => $('#pw').focus(), 80);
} });
async function gate() { if (LOCAL) return start(); const s = await Door.look(); if (s === 'open') { opened = true; $('#lock').hidden = true; start(); } else door.at(s); }
$('#lockf').addEventListener('submit', async e => { e.preventDefault(); const b = $('#lockb'); b.disabled = true; await door.push($('#pw').value); b.disabled = false; });
gate();

/* ---------- 아래 상태 줄: 지금 대장 · 계정별 일 · 원주 날씨와 빛 ---------- */
function renderBar() {
  const all = REAL(), L = all.find(c => c.m.leader);
  const status = L && (L.st.asking ? '석스님 답 기다림' : SNAME[L.st.state || 'off']);
  const W = all.filter(c => c.st.state === 'work' && c.st.kind), F = W.filter(isFit);
  const SP = all.filter(hasSpare);
  $('#bfit').innerHTML = (W.length ? `<b>✦ 주특기 맞춤</b> ${F.length}/${W.length}` : '') + (SP.length ? `${W.length ? ' · ' : ''}<b class="sp">⚡ 여유 연산</b> ${SP.map(c => esc(nmOf(c))).join('·')}` : '');
  $('#bfit').title = W.length ? W.map(c => `${nmOf(c)}: ${KNAME[c.st.kind] || c.st.kind}${isFit(c) ? ' ✦' : ' (주특기 ' + (c.m.goodT || '모름') + ')'}`).join('\n') : '';
  const fuel = window.WRFuel?.strip({ usage: data?.usage, credits: data?.credits, example: data?.usage_example, all, av, NM, leader: L?.m.id, status });
  if (fuel) $('#bteams').innerHTML = fuel;
  const merged = !!fuel && !!$('#fuel [data-leader]');
  $('#bar .bk').hidden = $('#blead').hidden = merged;
  $('#blead').innerHTML = merged ? '' : L ? `${av(L.m)}<b>${esc(NM(L.m.id))}</b><i class="${L.st.asking ? 'c-wait' : COL[L.st.state || 'off']}">${status}</i>` : '정하지 않음';
  if (fuel) { WRFuel.fit(); return; }
  const T = [['A', '계정 A'], ['B', '계정 B'], ['구독', '구독 AI'], ['바깥', '바깥 동료']];
  $('#bteams').innerHTML = T.map(([k, n]) => {
    const g = all.filter(c => c.m.team === k); if (!g.length) return '';
    const w = g.filter(c => ['work', 'meet', 'deliver'].includes(c.st.state)).length, x = g.filter(c => c.st.state === 'wait' && !pipeW(c.st)).length, pw = g.filter(c => pipeW(c.st)).length;
    return `<span class="bt"><b>${n}</b> ${g.map(c => `<span class="bdot ${c.st.asking ? 'c-wait' : COL[c.st.state || 'off']}" title="${esc(nmOf(c))} — ${SNAME[c.st.state || 'off']}"></span>`).join('')} 일 ${w}${x ? ` · 막힘 ${x}` : ''}${pw ? ` · 통로 대기 ${pw}` : ''}</span>`;
  }).join('');
}
// 원주(37.34, 127.92) 날씨·해 뜨고 지는 시각 → 지도 빛(밤엔 일하는 방만 불이 켜짐), 비·눈 내림
const SKY = { line: null, at: 0 };
const WXN = c => c == null ? '' : c === 0 ? '맑음' : c <= 2 ? '구름 조금' : c === 3 ? '흐림' : c <= 48 ? '안개' : c <= 67 || (c >= 80 && c <= 82) ? '비' : c <= 77 || c === 85 || c === 86 ? '눈' : c >= 95 ? '뇌우' : '흐림';
/* 12/20 석스님 "실제 원주 반곡관설동 날씨 … 비오면 비오고 눈오면 눈오고", "날씨와 자동 연동도 잘 … 그때그때 말하게 하지 말고":
   반곡관설동 좌표의 앞으로 12시간 시간표를 받아 두고(Open-Meteo 기상청 모델 → 통합 → 막히면 MET Norway) 지금 시각 값을 시간 사이에서 이어 읽는다. 10분마다·화면에 돌아올 때·인터넷이 다시 붙을 때 새로 받고,
   못 받으면 2분 뒤 다시 — 그동안은 받아 둔 시간표(기기에도 저장, 6시간까지)로 계속 맞게 흐른다. 빛은 전부 house1/light.js 식이 정함 */
const HERE = 'latitude=37.3235&longitude=127.9835', OMV = 'temperature_2m,weather_code,precipitation,snowfall,cloud_cover,wind_speed_10m,wind_direction_10m', OMX = ',cloud_cover_low,cloud_cover_mid,cloud_cover_high,snow_depth,shortwave_radiation,direct_normal_irradiance';
const J = async u => { try { const r = await fetch(u); return r.ok ? await r.json() : null; } catch (e) { return null; } };
const fromOM = j => { const h = j?.hourly; if (!h?.time) return []; const g = (n, i) => h[n]?.[i] ?? null;
  return h.time.map((t, i) => ({ t: Date.parse(t + ':00+09:00'), temp: g('temperature_2m', i), code: g('weather_code', i), rain: g('precipitation', i), snow: g('snowfall', i), all: g('cloud_cover', i), low: g('cloud_cover_low', i), mid: g('cloud_cover_mid', i), high: g('cloud_cover_high', i), wind: g('wind_speed_10m', i), dir: g('wind_direction_10m', i), depth: g('snow_depth', i), ghi: g('shortwave_radiation', i), dni: g('direct_normal_irradiance', i) })).filter(x => x.code != null || x.temp != null); };
const fromMET = j => (j?.properties?.timeseries || []).slice(0, 14).map(q => { const d = q.data.instant.details, h = q.data.next_1_hours || q.data.next_6_hours || {}, y = h.summary?.symbol_code || '', lv = /heavy/.test(y) ? 2 : /light/.test(y) ? 0 : 1, sn = /snow|sleet/.test(y), mm = h.details?.precipitation_amount ?? 0;
  return { t: Date.parse(q.time), temp: d.air_temperature, code: /thunder/.test(y) ? 95 : sn ? [71, 73, 75][lv] : /rain/.test(y) ? [61, 63, 65][lv] : /fog/.test(y) ? 45 : d.cloud_area_fraction > 80 ? 3 : d.cloud_area_fraction > 15 ? 2 : 0, rain: sn ? 0 : mm, snow: sn ? mm : 0, all: d.cloud_area_fraction, low: d.cloud_area_fraction_low ?? null, mid: d.cloud_area_fraction_medium ?? null, high: d.cloud_area_fraction_high ?? null, wind: d.wind_speed * 3.6, dir: d.wind_from_direction, depth: null, ghi: null, dni: null }; });
let skyT = 0, skyBusy = false;
function setLine(L, at) { SKY.line = L; SKY.at = at; }
async function loadSky() {
  if (skyBusy) return; skyBusy = true; clearTimeout(skyT);
  const om = q => J(`https://api.open-meteo.com/v1/forecast?${HERE}&timezone=Asia%2FSeoul&past_hours=1&forecast_hours=12&hourly=${q}`);
  const [a, k] = (await Promise.all([om(OMV + OMX), om(OMV + '&models=kma_seamless')])).map(fromOM);
  let L = a.length ? a.map(x => { const y = k.find(z => z.t === x.t); if (!y) return x; const o = { ...x }; for (const n of ['temp', 'code', 'rain', 'snow', 'wind', 'dir']) if (y[n] != null) o[n] = y[n]; return o; }) : k;   // 기온·비·눈은 기상청 모델, 구름 층·일사·적설은 통합
  if (!L.length) L = fromMET(await J('https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=37.3235&lon=127.9835'));
  const ok = L.length > 0;
  if (ok) { setLine(L, Date.now()); try { localStorage.setItem('seoks-wr-sky-v1', JSON.stringify({ at: SKY.at, L })); } catch (e) { /* 저장 못 해도 됨 */ } }
  skyBusy = false; skyT = setTimeout(loadSky, ok ? 10 * 60000 : 2 * 60000); paintSky();
}
try { const c = JSON.parse(localStorage.getItem('seoks-wr-sky-v1')); if (c && Date.now() - c.at < 6 * 3600e3) setLine(c.L, c.at); } catch (e) { /* 없으면 새로 받음 */ }
const wake = () => { if (!document.hidden && Date.now() - SKY.at > 10 * 60000) loadSky(); };
document.addEventListener('visibilitychange', wake); addEventListener('online', wake);
function skyNow() {   // 시간표에서 지금 값 — 구름·기온·바람은 앞뒤 시간 사이를 이어 읽고, 비·눈 종류는 지금 시간 칸
  const L = SKY.line, n = Date.now(); if (!L?.length || n - SKY.at > 6 * 3600e3) return null;
  let i = L.findLastIndex ? L.findLastIndex(x => x.t <= n) : L.map(x => x.t <= n).lastIndexOf(true); if (i < 0) i = 0; const a = L[i], b = L[i + 1]; if (!b) return n - a.t < 3600e3 ? a : null;
  const f = Math.min(1, Math.max(0, (n - a.t) / (b.t - a.t))), o = { ...a }; for (const q of ['temp', 'all', 'low', 'mid', 'high', 'wind', 'ghi', 'dni', 'depth']) o[q] = a[q] == null || b[q] == null ? a[q] : a[q] + (b[q] - a[q]) * f; return o;
}
/* 지금 날씨를 화면 값으로: kind 비·눈·안개·뇌우, pow 세기 0~1, cover 빛을 가리는 구름 0~1, white 쌓인 눈 0~1. 바뀔 때는 20여 초에 걸쳐 서서히(EZ) */
const EZ = { cover: null, pow: 0, white: 0, kind: '' }; let ezT = 0;
function weather() {
  const S = WXQ == null ? skyNow() : null, c = WXQ ?? S?.code ?? null, w0 = WXN(c), kind = /뇌우/.test(w0) ? 'storm' : /비/.test(w0) ? 'rain' : /눈/.test(w0) ? 'snow' : /안개/.test(w0) ? 'fog' : '';
  const heavy = [65, 67, 75, 82, 86, 95, 96, 99].includes(c) ? 1 : [63, 66, 73, 81, 85].includes(c) ? .6 : .32, mm = S?.rain != null ? Math.min(1, S.rain / 6) : 0, wet = kind && kind !== 'fog', cv = TQ.get('cv');
  let cover = cv != null ? +cv / 100 : WXQ != null ? (wet ? .85 + .15 * heavy : { 0: 0, 3: .95, 45: .8 }[WXQ] ?? .8) : S ? DAYLIGHT.cover(S.low, S.mid, S.high, S.all) ?? { 0: 0, 1: .2, 2: .45, 3: .95 }[c] ?? .8 : 0; if (wet) cover = Math.max(cover, .8 + .2 * heavy);
  const cm = +TQ.get('sd') || (S?.depth || 0) * 100, T = { cover, pow: kind ? Math.max(heavy, mm) : 0, white: Math.max(kind === 'snow' ? .3 + .25 * heavy : 0, Math.min(.85, cm ? .25 + cm / 12 : 0)) };
  if (EZ.cover == null || WXQ != null || cv != null || RATE > 1) Object.assign(EZ, T, { kind });
  else { let far = false; if (kind && kind !== EZ.kind) { EZ.kind = kind; EZ.pow = Math.min(EZ.pow, .05); } for (const q of ['cover', 'pow', 'white']) { const d = T[q] - EZ[q]; if (Math.abs(d) > .01) { EZ[q] += d * .15; far = true; } else EZ[q] = T[q]; } if (!kind && EZ.pow < .03) EZ.kind = ''; if (far && !ezT) ezT = setTimeout(() => { ezT = 0; paintSky(); }, 1000); }
  const K = EZ.kind, N = EZ.cover, w = wet || kind === 'fog' ? w0 : c == null && cv == null ? '' : cover < .15 ? '맑음' : cover < .5 ? '구름 조금' : cover < .8 ? '구름 많음' : '흐림';
  return { w, kind: K, pow: EZ.pow, cover: N, white: EZ.white, temp: S?.temp ?? null, ghi: S?.ghi ?? null, dni: S?.dni ?? null, wind: S?.wind ?? 6, dir: S?.dir ?? 300, wx: K === 'storm' ? 'rain' : K === 'fog' ? 'cloud' : K || (N > .65 ? 'cloud' : '') };
}
// 시험: ?T=21:00 · ?T=2026-12-20T04:00 (서울 시각) — 그 시각부터 시계가 흐름 · ?wx=rain|snow|cloud|clear
const TQ = new URLSearchParams(location.search);
const TOFF = (() => { const t = TQ.get('T'); if (!t) return 0; const k = new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  const m = /^(\d{4}-\d\d-\d\d)?T?(\d\d):?(\d\d)$/.exec(t); if (!m) return 0; return Date.parse(`${m[1] || k}T${m[2]}:${m[3]}:00+09:00`) - Date.now(); })();
const RATE = Math.min(7200, Math.max(1, +TQ.get('rate') || 1)), NOW0 = Date.now();   // 시험: ?rate=1440 → 하루를 1분에
const NOW = () => new Date(NOW0 + TOFF + (Date.now() - NOW0) * RATE);
const WXQ = { rain: 61, heavy: 65, storm: 95, snow: 71, blizzard: 75, cloud: 3, fog: 45, clear: 0 }[TQ.get('wx')] ?? null;
function paintSky() {
  // 12/19 점검 ④: 서울 시각은 UTC+9 산술로(기기 지역 설정에 기대지 않음)
  const now = NOW(), k = new Date(now.getTime() + 9 * 3600e3);
  const t = k.getUTCHours() * 60 + k.getUTCMinutes(), m = k.getUTCMonth(), today = k.toISOString().slice(0, 10);
  const ev = WONJU.eventsCached(today), rise = (ev[0] ?? 27000) / 60, set = (ev[1] ?? 64800) / 60;   // 날씨 서비스의 일출·일몰이 아니라 원주 계산값(천문연 표본과 31초 안)
  const ph = t < rise - 30 || t > set + 45 ? 'night' : t < rise + 50 ? 'dawn' : t > set - 50 ? 'dusk' : 'day';
  const WT = weather(), w = WT.w, wx = WT.wx; NOWX = WT;
  const b = $('#mapbox'); b.className = 'mapbox ph-' + ph + (RATE > 1 ? ' fast' : '') + (wx ? ' wx-' + wx : '') + (WT.kind === 'fog' ? ' wx-fog' : '');
  b.style.setProperty('--white', WT.white.toFixed(2)); b.style.setProperty('--cover', WT.cover.toFixed(2)); b.style.setProperty('--drift', Math.round(Math.max(60, 520 - WT.wind * 14)) + 's');
  const PN = { night: '밤', dawn: '새벽', day: '낮', dusk: '저녁' }[ph];
  const mo = paintSun(now, wx);
  $('#bsky').innerHTML = `원주 반곡관설동 ${WT.temp != null ? Math.round(WT.temp) + '° · ' : ''}${w ? w + ' · ' : ''}${PN}${mo && mo.el > 0 && ph !== 'day' ? ` · ${PHASE(mo.p, mo.f)} ${Math.round(mo.f * 100)}%` : ''}`;
}
// 12/19 석스님 "동서남북 공간처럼, 원주 해 뜨고 지는 데 따라 창가 빛·그림자가 방마다 다르게" — 지도 위쪽이 북, 오른쪽이 동

// 해·달 위치와 출몰은 house1/sky.js(WONJU — 명세 wonju.mjs 그대로, 천문연 2026 역서 원주 표본과 최대 31초)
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
  // 원주 풍경: 먼 산 img/house1/chiak.webp(반곡관설동에서 본 실제 치악산·백운산 능선) · 구름 clouds.webp · 잔디 lawn.webp
  s.innerHTML = `<div class="sk"></div><div class="glow"></div><div class="stars"></div><div class="cl"></div><div class="cl cl2"></div>
  <div class="land"></div><div class="gnd"></div>`;
  b.prepend(s);
  // 12/20 석스님 "아래쪽이 남쪽, 위쪽이 북쪽, 오른쪽이 동쪽 … 해도 시간별로 움직이고" — 해·달은 집 둘레를 실제 방위각 그대로 돈다(집 한가운데서 본 방향 = 방위각, 그림자는 정확히 반대쪽)
  const o = el('div', 'orbit'); o.id = 'orbit'; o.setAttribute('aria-hidden', 'true');
  o.innerHTML = `<div class="halo"></div><div class="orb sun"></div><div class="mhalo"></div><svg class="orb moon" viewBox="-12 -12 24 24"><defs><filter id="msoft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation=".35"/></filter><mask id="mmask"><path class="ml" fill="#fff" filter="url(#msoft)"/></mask></defs><image href="img/house1/moon.webp" x="-10" y="-10" width="20" height="20" class="md"/><g class="mg"><image href="img/house1/moon.webp" x="-10" y="-10" width="20" height="20" mask="url(#mmask)"/></g></svg>`;
  s.insertBefore(o, s.querySelector('.cl'));   // 구름·산이 해·달을 가림 — 실제 능선 위로 떠오름
}
/* 실제 방위각·고도 → 하늘 자리. 가운데 = 남(180°), 왼쪽 동·오른쪽 서. 고도 0° = 먼 산 능선, 위로 갈수록 높은 고도(낮은 고도를 조금 넓게) */
const FOV = 136;   // 하늘 가로 = 방위 44°(비로봉 너머)~316°
const horizon = B => (parseFloat(getComputedStyle(B).getPropertyValue('--hz')) || 0) - 6;   // 앙각 0°
/* 12/20 석스님 "지금 빛이면 태양이 좀 더 왼쪽에 있을 때 생겼어야" — 옛 식은 방위 272°를 하늘 폭에 고르게 펴서(1°=폭/272) 해가 가운데로 몰렸고,
   마당 그림자·창빛(바닥 방향 그대로)과 각이 어긋남(09:44 방위 145°: 그림자는 화면에서 39° 기울었는데 해는 집에서 본 각 17° 자리).
   이제 해 x = 집 한가운데에서 그 방위로 바닥에 그은 선이 지평선과 만나는 곳(투영 그대로: 옆 거리 = 높이차·tan(방위−180°)/0.85),
   해 뜰 녘·질 녘 먼 방위는 하늘 양끝 안으로 부드럽게 접음 — 남쪽 ±40° 안에서는 그림자 반대 방향과 5° 안. */
function skyX(W, y0, az) {
  const cx = FIT.x + 576 * FIT.s, D = Math.max(40, FIT.y + 432 * FIT.s - y0), E = Math.max(60, Math.min(cx, W - cx) - 16);
  const t = Math.max(-89.5, Math.min(89.5, az - 180)) * Math.PI / 180;
  const u = D * Math.tan(t) / 0.85 / E;
  return cx + E * u / Math.pow(1 + u ** 4, .25);   // 가운데는 거의 그대로, 끝에서만 접힘(tanh보다 무릎이 늦음)
}
function skyPos(B) {
  const W = B.clientWidth, y0 = horizon(B), top = 26;
  return (az, e) => [skyX(W, y0, az), y0 - (e >= 0 ? Math.pow(e / 78, 0.62) : e / 30) * (y0 - top)];
}
const PHASE = (p, f) => f < .02 ? '그믐(삭)' : f > .985 ? '보름달' : p < .5 ? (f < .42 ? '초승달' : f <= .58 ? '상현달' : '차오르는 달') : (f < .42 ? '그믐달' : f <= .58 ? '하현달' : '기우는 달');
function moonPath(p, f) {   // 밝은 쪽 반원 + 경계 타원(반지름 |cos 2πp|·r) — 차는 달은 오른쪽이 밝음
  const r = 10, k = Math.cos(2 * Math.PI * p), rx = Math.abs(k) * r, wax = p < 0.5;
  return `M0 -${r} A${r} ${r} 0 0 ${wax ? 1 : 0} 0 ${r} A${rx.toFixed(2)} ${r} 0 0 ${(k > 0) === wax ? 0 : 1} 0 -${r}Z`;
}
/* 빛 층 셋(모두 지도 그림 위·캐릭터 아래): shade 마당 그림자 → ov 밤 덮개(전등 켠 방은 걷어 냄) → pool 창빛 웅덩이 */
/* 비·눈을 실제로 내리게: 세기만큼 빗줄기·눈송이 수, 바람만큼 기울기. 지붕을 걷어 낸 집 안에는 내리지 않음(마당·발코니·하늘만) */
let NOWX = { w: '', kind: '', pow: 0, cover: 0, white: 0, wind: 6, dir: 300, wx: '' }, FIT = { x: 0, y: 0, s: 1 }, DROPS = [], flash = 0, fxOn = false;
function fxTick(dt) {
  const c = $('#mapbox .fx'); if (!c) return; const k = NOWX.kind, rain = k === 'rain' || k === 'storm', snow = k === 'snow';
  if (!rain && !snow) { if (fxOn) { c.getContext('2d').clearRect(0, 0, c.width, c.height); DROPS = []; fxOn = false; } return; }
  fxOn = true; const W = $('#mapbox').clientWidth, H = $('#mapbox').clientHeight; if (c.width !== W || c.height !== H) { c.width = W; c.height = H; DROPS = []; }
  const n = Math.round((rain ? 560 : 420) * (0.3 + 0.7 * NOWX.pow) * Math.min(1, NOWX.pow / .25) * W * H / 680000), g = c.getContext('2d'), side = Math.sin(NOWX.dir * Math.PI / 180) * Math.min(1, NOWX.wind / 45);   // 위쪽이 남이라 서풍(270°)은 화면 왼쪽으로
  while (DROPS.length < n) DROPS.push({ x: Math.random() * W, y: Math.random() * H, z: 0.4 + Math.random() * 0.6, p: Math.random() * 7, e: Math.random() }); DROPS.length = n;
  g.clearRect(0, 0, W, H); const vx = side * (rain ? 260 : 70);
  if (rain) { g.lineCap = 'round'; for (const d of DROPS) { const v = 620 + 420 * d.z; d.y += v * dt; d.x += vx * d.z * dt;
      if (d.y > H * (0.45 + 0.55 * d.e) + 10) { if (d.y > 0 && Math.random() < .5) { g.strokeStyle = 'rgba(214,230,245,.35)'; g.lineWidth = .8; g.beginPath(); g.ellipse(d.x, d.y, 3.2, 1.3, 0, 0, 7); g.stroke(); } d.y = -20 - Math.random() * 80; d.x = Math.random() * (W + 120) - 60; d.e = Math.random(); }
      const L = 10 + 12 * d.z; g.strokeStyle = `rgba(206,222,240,${(.16 + .3 * d.z).toFixed(2)})`; g.lineWidth = .7 + .6 * d.z; g.beginPath(); g.moveTo(d.x, d.y); g.lineTo(d.x - vx * d.z / v * L, d.y - L); g.stroke(); } }
  else for (const d of DROPS) { d.p += dt; d.y += (26 + 46 * d.z) * dt; d.x += (vx * d.z + Math.sin(d.p * 1.3) * 12) * dt; if (d.y > H + 5) { d.y = -6; d.x = Math.random() * W; } if (d.x < -8) d.x = W + 6; if (d.x > W + 8) d.x = -6;
      g.fillStyle = `rgba(255,255,255,${(.45 + .5 * d.z).toFixed(2)})`; g.beginPath(); g.arc(d.x, d.y, .8 + 1.9 * d.z * d.z, 0, 7); g.fill(); }
  const q = (x, y) => [FIT.x + x * FIT.s, FIT.y + y * FIT.s], [x0, y0] = q(128, Yp(168, 88)), [x1, y1] = q(1024, 673); g.clearRect(x0, y0, x1 - x0, y1 - y0);
  if (k === 'storm') { if (flash > 0) { flash -= dt; const y = q(0, 64.8)[1]; g.fillStyle = `rgba(235,240,255,${Math.max(0, flash * 1.6 * (Math.random() > .3 ? 1 : .2)).toFixed(2)})`; g.fillRect(0, 0, W, Math.max(0, y)); } else if (Math.random() < dt / 11) flash = .35; }
}
let SNOW = null, LIT = null, POOL = new Set(), balOpen = 0;
const CV = {};
function layer(id) { if (CV[id]) return CV[id]; const c = el('canvas', 'lay ' + id); c.width = MW; c.height = MH; let G = $('#ground'); if (!G) { G = el('div', 'ground'); G.id = 'ground'; map.prepend(G); } G.append(c); return (CV[id] = c.getContext('2d')); }
const rgba = (h, a) => `rgba(${HX(h).join(',')},${(+a).toFixed(3)})`;
/* 12/20 석스님 "마당에도 그 계절에 피는 꽃들이 정원으로 … 계절의 변화도 이걸로 알 수 있게" — house1/garden.js(원주 평년 날짜표)가 날짜로 정한 모습을 마당에 그림.
   지도 바로 위·캐릭터 아래 한 장(키 큰 나무가 먼 산 앞으로 솟아도 잘리지 않게 .ground 밖). 밤 덮개(ov)·집 그림자(shade)는 식물 모양 안에만 똑같이 입힘 — 밤에 꽃이 빛나지 않게 */
let GST = null, GKEY = '', GPIC = null;
function gardenState(ms) { if (!window.GARDEN) return null; const k = GARDEN.kstDoy(ms) + '|' + (NOWX.white > .02 ? NOWX.white.toFixed(2) : 0); if (k !== GKEY) { GKEY = k; GST = GARDEN.at(ms, NOWX.white); GPIC = null; } return GST; }
function paintGarden() {
  if (!window.GARDEN || !GST || !LIT) return;
  let c = $('#garden'); if (!c) { c = el('canvas', 'lay garden'); c.id = 'garden'; c.width = MW; c.height = MH; Object.assign(c.style, { position: 'absolute', left: 0, top: 0, width: MW + 'px', height: MH + 'px', zIndex: 1, pointerEvents: 'none' }); map.append(c); }
  if (!GPIC) { GPIC = document.createElement('canvas'); GPIC.width = MW; GPIC.height = MH; GARDEN.paint(GPIC.getContext('2d'), GST, Yp, { white: NOWX.white }); map.dataset.garden = GARDEN.line(GST); }   // 날·눈이 바뀔 때만 다시 그림
  const g = c.getContext('2d'); g.globalCompositeOperation = 'source-over'; g.clearRect(0, 0, MW, MH); g.drawImage(GPIC, 0, 0);
  if (CV.shade) { g.globalCompositeOperation = 'source-atop'; g.drawImage(CV.shade.canvas, 0, 0); }   // 집·나무 그림자가 꽃밭 위에도
  const [oc, oa] = LIT.Lt.ov || ['#000000', 0];
  if (oa > .005) { g.globalCompositeOperation = 'multiply'; g.fillStyle = rgba(oc, oa); g.fillRect(0, 0, MW, MH); g.globalCompositeOperation = 'destination-in'; g.drawImage(GPIC, 0, 0); }
  g.globalCompositeOperation = 'source-over';
}
function paintLawn() {   // 마당 잔디: 겨울엔 누런 들잔디, 봄에 다시 초록(garden.js lawn) — 집 안은 비움
  const g = layer('lawn'); g.clearRect(0, 0, MW, MH); if (!window.GARDEN || !LIT) return;
  const [c, a] = GARDEN.lawn(LIT.ms), k = a * (1 - Math.min(1, NOWX.white * 1.5)); if (k < .01) return;
  g.fillStyle = rgba(c, k); g.fillRect(0, 0, MW, MH); g.clearRect(128, Yp(168, HE.m.wallHeight), 1024 - 128, 673 - Yp(168, HE.m.wallHeight)); g.clearRect(388, Yp(696, 20), 376, Yp(780) - Yp(696, 20));   // 집·발코니는 그대로
}
/* 12/20 석스님 "꽃이 너무 구려.. 정말 진짜 꽃을 모델로 해서 실물같이" · "실제 마당 정원에 심는 꽃들 화초 들을 기준으로 사진 같은 실사" · "겨울에도 꽃피는 애들 … 군데군데 … 눈 오면 그 위에 눈이 덮힌 모습"
   → 코드로 그리던 네모 화단(garden.js)을 빼고, 같은 화단 자리에 철마다 다른 실사 마당 그림(img/house1/season/<철>.webp, 집 안은 그대로)을 날짜(KST)로 바꿔 깐다. 눈은 같은 화단에 눈이 덮인 whole-snow.webp를 쌓인 만큼 겹침(paintShade) */
const SEASONS = [['late', '02-01'], ['spring', '03-26'], ['early', '05-11'], ['summer', '06-26'], ['autumn', '09-16'], ['winter', '11-21']], SEAV = 3;
const seasonOf = ms => { const d = new Date(ms + 9 * 3600e3).toISOString().slice(5, 10); let k = 'winter'; for (const [s, from] of SEASONS) if (d >= from) k = s; return k; };
let SEAK = '';
function paintSeason(ms) { const k = seasonOf(ms); if (k === SEAK) return; SEAK = k; const u = `img/house1/season/${k}.webp?v=${SEAV}`, im = new Image();
  im.onload = () => { if (SEAK !== k) return; const G = $('#ground'); if (G) G.style.backgroundImage = `url(${u})`; map.dataset.season = k; }; im.src = u; }   // 다 받은 뒤 바꿔 깜빡임 없음, 못 받으면 whole.webp 그대로
function paintShade(sun, mo, wx) {   // 집 외벽·나무 높이를 해(밤엔 달) 방위·고도로 눕힌 그림자 — 마당에만. 길이 = 높이/tan(고도)
  const g = layer('shade'); g.clearRect(0, 0, MW, MH);
  const ms = LIT.ms; gardenState(ms); const TR = HE.m.trees.concat(GST ? GARDEN.casters(GST) : []), isN = HE.night(ms), b = sun.el > 0 ? sun : isN && mo.el > 0 ? mo : null, m = HE.m, HS = [128, Yp(168, m.wallHeight), 1024, 673];
  if (NOWX.white > .02) { if (!SNOW) { SNOW = new Image(); SNOW.onload = () => paintSky(); SNOW.src = 'img/house1/whole-snow.webp?v=2'; }   // 눈 덮인 마당 실사(집 안은 투명) — 쌓인 만큼 진하게, 눈 올 때만 받음
    if (SNOW.complete && SNOW.naturalWidth) { g.globalAlpha = Math.min(1, .25 + NOWX.white * 1.1); g.drawImage(SNOW, 0, 64.8, 1152, 734.4); g.globalAlpha = 1; } }
  else if (wx === 'rain') { g.fillStyle = `rgba(26,36,46,${(.14 + .16 * NOWX.pow).toFixed(2)})`; g.fillRect(0, 0, MW, MH); g.clearRect(HS[0], HS[1], HS[2] - HS[0], HS[3] - HS[1]); }   // 비 오면 젖은 색
  if (!b) return;
  const k = 1, A = (b === sun ? .5 : .42 * mo.f) * k * SM(0, 5, b.el) * LIT.gain; if (A < .004) return;
  const v = HE.shadowVec(b), cap = ([x, y], h) => { let a = v[0] * h, c = v[1] * h; const n = Math.hypot(a, c); if (n > 1200) { a *= 1200 / n; c *= 1200 / n; } return [x + a, y + c]; };
  const t = document.createElement('canvas'); t.width = MW; t.height = MH; const q = t.getContext('2d'); q.fillStyle = q.strokeStyle = b === sun ? '#26303f' : rgba(LIT.Lt.sh[0], 1);
  const H = [[128, 168], [1024, 168], [1024, 696], [128, 696]], C = H.map(p => cap(p, m.wallHeight));
  const poly = P => { q.beginPath(); P.forEach(([x, y], i) => i ? q.lineTo(x, Yp(y)) : q.moveTo(x, Yp(y))); q.closePath(); q.fill(); };
  poly(C); for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; poly([H[i], H[j], C[j], C[i]]); }   // 윗변 네 귀퉁이와 벽 네 면을 눕힘
  for (const [x, y, h, r] of TR) { const a = cap([x, y], h - r); for (let i = 0; i < 26; i++) { const w = i * 2.4, d = r * .95 * Math.sqrt((i + .5) / 26), z = r * (.2 + .13 * ((i * 7) % 5) / 4); q.beginPath(); q.ellipse(a[0] + Math.cos(w) * d, Yp(a[1]) + Math.sin(w) * d * .85, z, z * .85, 0, 0, 7); q.fill(); } q.lineWidth = 7; q.beginPath(); q.moveTo(x, Yp(y)); q.lineTo(a[0], Yp(a[1])); q.stroke(); }
  q.globalCompositeOperation = 'destination-out'; q.fillRect(HS[0], HS[1], HS[2] - HS[0], HS[3] - HS[1]);
  for (const [x, y, h, r] of TR) { q.beginPath(); q.arc(x, Yp(y, h - r), r + 2, 0, 7); q.fill(); }
  if (b === sun) { const w = document.createElement('canvas'); w.width = MW; w.height = MH; const e = w.getContext('2d'); e.fillStyle = MIXC('#6a5f48', '#6e4f30', 1 - SM(4, 22, b.el)); e.fillRect(0, 0, MW, MH); e.globalCompositeOperation = 'destination-out'; e.drawImage(t, 0, 0); e.fillRect(HS[0], HS[1], HS[2] - HS[0], HS[3] - HS[1]); for (const [x, y, h, r] of TR) { e.beginPath(); e.arc(x, Yp(y, h - r), r + 2, 0, 7); e.fill(); } LIT.yard = [w, .55 * k * k * A / .5 * (1 - NOWX.white)]; }   // 볕이 드는 마당은 조금 더 환하게(pool 층에서 color-dodge)
  g.globalAlpha = A; g.filter = 'blur(1.6px)'; g.drawImage(t, 0, 0); g.filter = 'none'; g.globalAlpha = 1;
}
/* 12/20 석스님 "그에 따라 그림자의 위치, 해 들어오는 방향 같은 것들이 달라져야 해": 햇살 기둥(창 → 방 안) + 바닥·가구 윗면의 햇빛 자국. 색은 color-dodge라 바닥 결이 살아 있는 채로 밝아짐 */
const RIDGE = [6.7,6.5,7.6,7.5,7.8,8.0,8.6,8.6,10.2,10.6,10.7,10.1,10.1,10.1,9.2,8.9,8.6,8.9,10.0,9.1,9.0,8.4,8.3,7.7,7.5,6.6,5.6,5.3,5.2,4.5,4.7,4.9,4.6,5.0,5.8,5.6,5.6,6.0,5.4,5.2,5.2,4.7,4.5,5.3,4.3,3.7,3.2,3.0,3.3,3.2,3.3,3.3,3.8,4.0,3.5,3.3,2.9,1.8,0.9,1.1,0.9,0.7,1.1,0.7,0.8,0.9,0.8,0.6,0.9];   // 실제 능선 앙각, 방위 44~316°를 4°마다(art/skyline.json) — 해가 능선 뒤에 있으면 직사광 없음
const overRidge = b => { const i = Math.max(0, Math.min(RIDGE.length - 1.001, (b.az - 44) / 4)), j = Math.floor(i), r = RIDGE[j] + (RIDGE[j + 1] - RIDGE[j]) * (i - j); return SM(r - .5, r + .5, b.el); };
function hull(P) { P = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); const c = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), H = Q => { const h = []; for (const p of Q) { while (h.length > 1 && c(h.at(-2), h.at(-1), p) <= 0) h.pop(); h.push(p); } h.pop(); return h; }; return [...H(P), ...H(P.reverse())]; }
let TMP = null;
function paintPool() {
  const g = layer('pool'); g.clearRect(0, 0, MW, MH); balOpen = HE.doors.bal.open >= .5 ? 1 : 0;
  const P = HE.pools(LIT.ms, 'clear', balOpen, LIT.gain); POOL = new Set(); LIT.cells = P.kind === 'sun' ? P.cells : []; LIT.sunIn = P.kind === 'sun' ? Math.max(0, ...P.beams.map(b => b.I)) : 0; const bm = layer('beam'); bm.clearRect(0, 0, MW, MH);
  if (LIT.yard) { g.globalAlpha = LIT.yard[1]; g.filter = 'blur(2px)'; g.drawImage(LIT.yard[0], 0, 0); g.filter = 'none'; g.globalAlpha = 1; }
  if (!P.kind) { paintOv(); return; }
  const day = P.kind === 'sun', low = day ? 1 - SM(6, 26, P.sun.el) : 0, c = day ? MIXC('#A08F6C', '#A8794A', low) : '#8FB0E8', hz = day ? MIXC('#FFF0CC', '#FFC98A', low) : '#BCD2FF', t = TMP || (TMP = document.createElement('canvas')); t.width = MW; t.height = MH;
  const q = t.getContext('2d'), px = (x, y, z) => [x, Yp(y, z)], sum = L => { const n = L.length, m = [0, 0]; for (const p of L) { m[0] += p[0] / n; m[1] += p[1] / n; } return m; };
  for (const b of P.beams) { const R0 = HE.m.rooms[b.room].rect, A = b.from.map(p => px(...p)), B = b.to.map(p => px(...p)), a0 = sum(A), b0 = sum(B), pts = hull([...A, ...B]), I = Math.min(1, b.I * (day ? .68 + .32 * low : 1.3));
    q.save(); q.beginPath(); q.rect(R0[0], Yp(R0[1], HE.m.wallHeight), R0[2] - R0[0], Yp(R0[3]) - Yp(R0[1], HE.m.wallHeight)); q.clip();
    const k = q.createLinearGradient(a0[0], a0[1], b0[0], b0[1]); k.addColorStop(0, rgba(hz, Math.min(.62, I * 1.9))); k.addColorStop(.5, rgba(hz, Math.min(.4, I * 1.15))); k.addColorStop(1, rgba(hz, Math.min(.26, I * .7)));
    q.fillStyle = k; q.beginPath(); pts.forEach((p, i) => i ? q.lineTo(...p) : q.moveTo(...p)); q.closePath(); q.fill(); q.restore(); }
  bm.filter = 'blur(3px)'; bm.drawImage(t, 0, 0); bm.filter = 'none'; q.clearRect(0, 0, MW, MH);
  for (const [x, y, I] of P.cells) { POOL.add(HE.key(x, y)); q.fillStyle = rgba(c, Math.min(.9, I * (day ? 1.35 : 2.2))); const a = Yp(y - 2); q.fillRect(x - 2, a, 4, Yp(y + 2) - a + .3); }
  for (const [x, y, I, h] of P.tops) { q.fillStyle = rgba(c, Math.min(.9, I * (day ? 1.2 : 2))); const a = Yp(y - 2, h); q.fillRect(x - 2, a, 4, Yp(y + 2, h) - a + .3); }
  g.filter = 'blur(2.2px)'; g.drawImage(t, 0, 0); g.filter = 'none';
  paintOv();
}
const VEIL = '#4c5664';
function paintOv() {   // 밤 덮개(곱하기) — 전등이 켜진 방은 걷어 내고 따뜻한 빛을 조금
  const g = layer('ov'), [c, a] = LIT.Lt.ov; g.clearRect(0, 0, MW, MH); g.fillStyle = rgba(c, a); g.fillRect(0, 0, MW, MH);
  if (LIT.dl.veil > .005) { g.fillStyle = rgba(VEIL, LIT.dl.veil); g.fillRect(0, 0, MW, MH); }   // 흐린 만큼 푸르스름하게 어두워짐
  if (LIT.sunIn > .02) {   // 낮 실내는 마당보다 한 톤 그늘지게, 창빛이 닿은 칸만 그늘을 걷음 — 그래야 해가 움직이는 게 보임
    g.fillStyle = `rgba(96,84,92,${(.2 * Math.min(1, LIT.sunIn * 3)).toFixed(3)})`; g.fillRect(136, Yp(176, HE.m.wallHeight), 880, Yp(688) - Yp(176, HE.m.wallHeight));
    g.globalCompositeOperation = 'destination-out'; for (const [x, y, I] of LIT.cells) { const t = Yp(y - 2); g.fillStyle = rgba('#000000', Math.min(1, I * 6)); g.fillRect(x - 2, t, 4, Yp(y + 2) - t + .3); }
    g.globalCompositeOperation = 'source-over';
  }
  for (const r of ROOMS) { const L = LAMP[r.id] || 0; if (L < .005) continue;
    const [x0, y0, x1, y1] = r.box, w = x1 - x0, h = y1 - y0, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, R = Math.hypot(w, h) * .56;
    g.save(); g.beginPath(); g.rect(x0, y0, w, h); g.clip();
    let k = g.createRadialGradient(cx, cy, 8, cx, cy, R); k.addColorStop(0, rgba('#000000', Math.min(1, L * 1.75))); k.addColorStop(1, rgba('#000000', L * 1.05));
    g.globalCompositeOperation = 'destination-out'; g.fillStyle = k; g.fillRect(x0, y0, w, h);
    g.globalCompositeOperation = 'source-over'; g.fillStyle = rgba('#FFC982', L * .42); g.fillRect(x0, y0, w, h); g.restore(); }
}
function lampTick(dt) {   // 일몰~다음 일출에만: 사람이 들어오면 0.35초에 걸쳐 켜지고 마지막이 나가면 꺼짐, 거실은 비어도 은은
  if (!LIT) return;
  const T = /[?&]lamp=1/.test(location.search) ? Object.fromEntries(ROOMS.map(r => [r.id, OCC[r.id] ? .55 : 0])) : HE.lampTarget(NOW().getTime(), OCC); let ch = false;
  if (LIT.dl.lamp > .01) for (const r of ROOMS) T[r.id] = Math.max(T[r.id] || 0, (r.id === 'lounge' ? (OCC.lounge ? .45 : .18) : OCC[r.id] ? .55 : 0) * LIT.dl.lamp);   // 흐려서 어두운 낮에도 사람 있는 방은 불을 켬
  for (const r of ROOMS) { const a = LAMP[r.id] ?? T[r.id], s = dt / .35 * .55, b = Math.abs(T[r.id] - a) <= s ? T[r.id] : a + Math.sign(T[r.id] - a) * s; if (b !== LAMP[r.id]) { LAMP[r.id] = b; ch = true; } }
  if (ch) paintOv();
  if ((HE.doors.bal.open >= .5 ? 1 : 0) !== balOpen) paintPool();
}
function paintSun(now, wx) {
  const { sun, moon: mo } = WONJU.sky(now.getTime()), { az, el: ev } = sun, onMap = b => ({ ...b, az: (b.az - TOP + 360) % 360 }), m = $('#map'), B = $('#mapbox'); if (!m) return;
  const DL = DAYLIGHT.model({ el: ev, cover: NOWX.cover, kind: NOWX.kind, pow: NOWX.pow, ghi: TOFF || RATE > 1 ? null : NOWX.ghi, dni: TOFF || RATE > 1 ? null : NOWX.dni }), cloud = DL.D; NOWX.L = DL;   // 자연광은 모두 이 한 값에서
  // 달빛 세기 M(아스트라 식): 고도·남쪽에 있는 정도·위상, 해가 지고 난 뒤에만, 구름이면 약하게 — 덮개 색·바깥 풍경에
  const M = ev < 0 ? Math.pow(Math.max(0, Math.sin(mo.el * Math.PI / 180)), 0.7) * Math.max(0, Math.cos((mo.az - 180) * Math.PI / 180) * 0.6 + 0.4) * Math.pow((1 - Math.cos(2 * Math.PI * mo.p)) / 2, 1.5) * cloud * SM(-2, -8, ev) : 0;
  const Lt = { ...lightAt(sun, M) };
  B.classList.toggle('moonlit', M > 0.08);
  { const [c, a] = Lt.land, v = DL.veil * .9, t = a + v - a * v; Lt.land = [t > .001 ? MIXC(c, VEIL, v * (1 - a) / t) : c, t]; } B.style.setProperty('--chB', (1 - .4 * DL.veil).toFixed(2));
  for (const k of ['sh', 'land']) { B.style.setProperty('--' + k + 'C', Lt[k][0]); B.style.setProperty('--' + k + 'A', Lt[k][1].toFixed(3)); }
  // 캐릭터 그림자: 창빛이 닿은 칸·마당·발코니(.sunny)에서만 빛 반대쪽으로, 그 밖에는 발밑 접지 그림자만(CSS)
  const nightL = ev <= 0 && mo.el > 0 && M > 0.02, src = nightL ? mo : sun, fd = SM(0, 5, src.el);
  const sh = (src.az - TOP + 180) * Math.PI / 180, len = src.el > 0 ? Math.min(46, 30 / Math.tan(Math.max(src.el, 4) * Math.PI / 180)) : 0;   // 캐릭터 키 30 단위, 화면이 어지럽지 않게 46까지
  const dx = Math.sin(sh), dy = -Math.cos(sh) * 0.85;
  m.style.setProperty('--shx', (dx * len * 0.5).toFixed(1) + 'px');
  m.style.setProperty('--shy', (dy * len * 0.5).toFixed(1) + 'px');
  m.style.setProperty('--sha', (Math.atan2(dy, dx) * 180 / Math.PI).toFixed(0) + 'deg');
  m.style.setProperty('--shw', (18 + len).toFixed(0) + 'px');
  m.style.setProperty('--sho', src.el <= 0 ? '0' : nightL ? (0.10 + 0.22 * M).toFixed(2) : (0.55 * overRidge(sun) * cloud).toFixed(2));
  if (HE) { LIT = { Lt, ms: now.getTime(), wx: wx || 'clear', gain: overRidge(nightL || ev <= 0 ? mo : sun) * DL.D, dl: DL }; for (const k of ['lawn', 'shade', 'ov', 'pool', 'beam']) layer(k); paintLawn(); paintShade(onMap(sun), onMap(mo), wx); paintPool(); paintGarden(); paintSeason(LIT.ms); }
  paintScene(sun, mo, M, wx, Lt, now.getTime());
  B.title = `원주 해 — 방위 ${az.toFixed(0)}°, 높이 ${ev.toFixed(0)}° · 달 — 방위 ${mo.az.toFixed(0)}°, 높이 ${mo.el.toFixed(0)}°, 밝은 쪽 ${Math.round(mo.f * 100)}%`;
  return mo;
}
// 바깥 풍경: 하늘(해 고도), 해·달(실제 방위·고도 — 화면 오른쪽 동, 가운데 남, 왼쪽 서), 별, 구름·비·눈, 창 칸에 비치는 하늘
function paintScene(sun, mo, M, wx, Lt, ms) {
  buildScene(); const s = $('#scene'), B = $('#mapbox'); if (!s) return;
  const cl = Math.min(.96, .86 * SM(.2, 1, NOWX.cover) + (NOWX.kind && NOWX.kind !== 'fog' ? .12 * NOWX.pow : 0)), br = SM(.3, .62, NOWX.L.L);   // 하늘이 구름색이 되는 정도 · 구름 밝기
  let [top, hor] = skyAt(sun.el, sun.az >= 180);
  const dim = SM(-10, 8, sun.el);   // 흐린 하늘의 회색도 밤엔 어둡게
  if (cl) { top = MIXC(top, MIXC('#2a3040', MIXC('#555f6d', '#98a2b1', br), dim), cl); hor = MIXC(hor, MIXC('#353b4c', MIXC('#7b8592', '#c3cad3', br), dim), cl); }
  s.style.setProperty('--skT', top); s.style.setProperty('--skH', hor);
  const H = Math.max(0, parseFloat(getComputedStyle(B).getPropertyValue('--hz')) || 0);
  const o = $('#orbit'), P = skyPos(B), so = o.querySelector('.sun'), mn = o.querySelector('.moon'), ha = o.querySelector('.halo'), mh = o.querySelector('.mhalo');
  const at = (e, [x, y], op) => { e.style.left = x.toFixed(1) + 'px'; e.style.top = y.toFixed(1) + 'px'; e.style.opacity = op.toFixed(2); };
  const ps = P(sun.az, sun.el), pm = P(mo.az, mo.el), low = sun.el < 8;
  at(so, ps, SM(-1.2, 0.4, sun.el) * Math.min(1, Math.max(.05, NOWX.L.D * 1.5))); so.classList.toggle('low', low);
  at(ha, ps, SM(-3, 3, sun.el) * (1 - cl) * (low ? 0.95 : 0.8)); ha.classList.toggle('low', low);   // 해 둘레 햇살 — 그 쪽 마당이 밝아짐
  at(mn, pm, SM(-0.8, 0.5, mo.el) * (sun.el > 0 ? 0.5 : 1) * (1 - cl * 0.8));
  at(mh, pm, SM(-0.8, 3, mo.el) * (sun.el > -4 ? 0 : 0.75) * mo.f * (1 - cl));
  mn.querySelectorAll('.ml').forEach(e => e.setAttribute('d', moonPath(mo.p, mo.f)));   // 오늘 날짜의 실제 위상(초승·상현·보름·하현·그믐)
  mn.style.rotate = ((mo.az - 180) * 0.45).toFixed(1) + 'deg';   // 뜰 때 왼쪽으로, 질 때 오른쪽으로 기움
  const g = s.querySelector('.glow');   // 해가 지평선 가까이 있을 때 그쪽 하늘이 달아오름
  g.style.left = (P(sun.az, 0)[0] / Math.max(1, B.clientWidth) * 100).toFixed(2) + '%'; g.style.opacity = (SM(-14, -4, sun.el) * SM(14, 2, sun.el) * (1 - cl * 0.7)).toFixed(2);
  g.style.setProperty('--gc', sun.az < 180 ? '#ffc6a0' : '#ff9a5c');
  s.querySelector('.stars').style.opacity = (SM(-4, -12, sun.el) * (1 - cl) * (1 - 0.5 * M)).toFixed(2);
  const cv = NOWX.cover, [c1, c2] = s.querySelectorAll('.cl');   // 구름 양 = 실제 운량. 흐린 날은 두 겹, 빗구름은 어둡게, 밤엔 달빛만큼만
  c1.style.opacity = (cv < .04 ? 0 : Math.min(.95, .4 + .7 * cv)).toFixed(2); c2.style.opacity = SM(.35, .9, cv).toFixed(2);
  s.style.setProperty('--clB', ((0.14 + 0.1 * M * mo.f + 0.8 * SM(-8, 12, sun.el)) * (1 - 0.3 * cl) * (.7 + .3 * br)).toFixed(2));
  // 북쪽 창 네 곳에 그 하늘이 비침 — 밤에 전등이 켜진 방이면 따뜻한 빛이 조금
  if (!HE) return;
  for (const q of HE.m.windows) { if (q.side !== 'N') continue;
    const [[x0], [x1]] = q.ends, y0 = Yp(176, q.z[1]), y1 = Yp(176, q.z[0]);
    let w = map.querySelector(`.wpane[data-w="${q.id}"]`);
    if (!w) { w = el('i', 'wpane', { left: x0 + 'px', top: y0 + 'px', width: x1 - x0 + 'px', height: y1 - y0 + 'px' }); w.dataset.w = q.id; map.append(w); }
    w.style.background = `linear-gradient(180deg,${top},${hor})`;
    w.style.boxShadow = (LAMP[q.room] || 0) > .3 && sun.el < 2 ? 'inset 0 0 14px 4px #ffcf7aaa' : 'none';
  }
}
if (!$('#mapbox .fx')) $('#mapbox').append(el('canvas', 'fx'));
loadSky(); setInterval(paintSky, RATE > 1 ? 250 : 60000);

})();
