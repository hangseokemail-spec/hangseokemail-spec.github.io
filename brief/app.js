/* 석스 브리프 — 탭·판 읽기·Front·Brief (S1 설계 2절, 계약 core/brief/CONTRACT.md · RUNBOOK 1절 판정표)
   공개 판 = core/brief/editions/<판>.json 한 파일. 원고 칸은 S2 이름(front.meaning.line·hot[]·street[]·contra, brief.regime·exposure).
   숫자는 글 속 {{nN}} + nums.nN = {v,unit,asof,src} — 화면이 끼운다(lib.js fillNums). Wind·Chart·Models는 처음 누를 때 스크립트·자료를 받는다. */
const Q = new URLSearchParams(location.search);
const ED_DIR = '../core/brief/editions/';
const VAULT_DIR = '../core/brief/vault/';
const AX = {ai: 'AI', semi: '반도체', cyber: '보안'};
const WIN = {macro: '거시', policy: '정책', geo: '지정학', energy: '에너지', consumer: '소비', bio: '바이오', china: '중국', eujp: '유럽·일본'};
const VIEWS = ['front', 'hot', 'brief', 'desk', 'earn', 'etf', 'lens', 'flow', 'chart', 'port'];  // 12/12 14:18·14:50 석스님 단순화: 탭마다 한 쪽, 핫이슈·실적·ETF 탭 독립(계획서 core/council/2026-12-12-brief-simplify/final.md)  // 12/11 17:42 석스님: 자산관리사 추천 포트를 Port 탭으로(잠김 — 장부 API)  // 12/9 석스님 25번: Desk를 Brief 옆으로  // 12/8 19:05 석스님 "멋진 말로 탭하나" — Lens(리포트로 세상을 보는 눈)  // 12/8 구성 개편: Models 탭 → Desk, 12:43 석스님 A안: Wind 탭을 풀어 Brief(풍향계)·Flow(심리·유동성)·Desk(미국 증시 현황)·Chart(산업 풍향계)로
const boards = () => need('desk.js?v=40').then(() => window.BRIEF_BOARDS ? window.BRIEF_BOARDS.load().then(() => window.BRIEF_BOARDS) : null).catch(() => null);
function validDay(s) {
  if (typeof s !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  const d = new Date(s + 'T00:00:00Z');
  return Number.isFinite(d.getTime()) && d.toISOString().slice(0, 10) === s;
}
const dayOf = s => String(s ?? '').slice(0, 10);
const wdk = s => { const day = dayOf(s); if (!validDay(day)) return ''; const d = new Date(day + 'T00:00:00Z'); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일(${'일월화수목금토'[d.getUTCDay()]})`; };
const edDate = e => e && (e.edition || e.ed || e.date);
const readFail = date => failBox(date ? `${sdate(date)} 판을 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.` : '오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.');

/* ---------- 지난 호 목록 ---------- */
function normIndex(x) {
  if (!x) return null;
  let list = Array.isArray(x) ? x : x.list || x.editions || x.issues || [];
  if (!Array.isArray(list)) list = [];
  list = list.map(it => typeof it === 'string' ? {edition: it} : Object.assign({}, it, {edition: edDate(it)})).filter(it => validDay(it.edition));
  list.sort((a, b) => b.edition.localeCompare(a.edition));
  const latest = validDay(x.latest) ? x.latest : list[0]?.edition;
  if (latest && !list.some(it => it.edition === latest)) list.unshift({edition: latest});
  return {latest, list};
}
let indexPending;
async function loadIndex() {
  if (D.bidx?.latest) return D.bidx;
  if (!indexPending) indexPending = (async () => {
    const I = normIndex(await get(ED_DIR + 'index.json').catch(() => null));
    if (I?.latest) return D.bidx = I;
    const h = await get('../core/brief/hub.json').catch(() => null);
    const latest = [h?.date, h?.key].find(validDay);
    return latest ? D.bidx = {latest, list: [{edition: latest, no: h.no}]} : null;
  })().finally(() => { indexPending = null; });
  return indexPending;
}
function archFill(cur) {
  const el = $('#arch'), I = D.bidx; if (!el || !I || !I.list.length) return;
  el.innerHTML = I.list.map(it => `<option value="${esc(it.edition)}" ${it.edition === cur ? 'selected' : ''}>${it.no ? `제${esc(it.no)}호 · ` : ''}${sdate(it.edition)}</option>`).join('');
}
$('#arch').onchange = ev => { const v = document.querySelector('.view.on')?.id.slice(2); if (!validDay(ev.target.value)) return; location.hash = (['brief', 'lens', 'hot', 'desk', 'earn', 'flow'].includes(v) ? v + '/' : 'front/') + ev.target.value; scrollTo(0, 0); };   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호   // 12/12 석스님: Lens에서 지난 호 → Lens 지난 호

/* ---------- 판 읽기 ---------- */
D.ed = {};
async function loadEd(date) {
  const file = Q.get('file');  // 점검·시험용: ?file=../core/brief/sample/2026-12-08.json
  if (file) { D.ed._file = D.ed._file || prep(await get(file)); return D.ed._file; }
  if (!date) { const I = await loadIndex(); date = I && I.latest; }
  if (!validDay(date)) throw new Error('판 날짜 없음');
  return D.ed[date] = D.ed[date] || prep(await get(ED_DIR + date + '.json'));
}
// 글 속에 ⟦…⟧ 토큰이 남은 판(대기판·시험 판)은 로컬 흉내 numfill로 잠근 판 모양을 만든다(계약 2절)
const prep = e => { if (e && e.gloss) addGloss(e.gloss); return JSON.stringify(e).includes('⟦') ? mockFill(e) : e; };
function head(e) {
  const d = edDate(e), sat = new Date(dayOf(d) + 'T00:00:00Z').getUTCDay() === 6;
  const asof = dayOf(e.asof);
  $('#edno').textContent = e.no ? ` 제${e.no}호` : '';
  const rev = (e.revisions || []).slice(-1)[0];
  const pa = String(e.published_at || e.publishedAt || ''), pub = (/T(\d{2}:\d{2})/.exec(pa) || [])[1] || '';
  const test = e.sample || e.rehearsal ? `<p class="bf-test">시험 판 — 문장은 자리 채움이고 숫자는 잠글 때 들어간다${e._mock ? `(숫자 자리 ${e._mock}곳)` : ''}</p>` : '';
  return `${test}<p class="dateline bf-date"><b>${e.no ? `제${esc(e.no)}호` : ''}${sat ? ' · 토요판' : ''}</b>${e.no || sat ? ' · ' : ''}${wdk(d)} · ${validDay(asof) ? `미국 ${sdate(asof)} 종가까지` : '미국 종가 기준일 없음'}${pub && (e.late || pub !== '08:30') ? ` · ${esc(pub)} 공개` : ''}${rev ? ` <span class="bf-rev" title="${esc(rev.what || '')}">${rev.kind === '개정판' ? '개정판' : '수정판'} ${esc(rev.at || '')}</span>` : ''}</p>`;
}
const failBox = msg => `<div class="empty">${msg}</div>`;

/* ---------- Front ---------- */
function threadName(id) { const t = (D.threads || {})[id]; return t ? t.name : String(id).replace(/^new:/, ''); }
function hotItem(h, i, N, wide) {
  const ax = [].concat(h.axis || h.axes || []).filter(Boolean), thr = [].concat(h.thr || h.threads || []).filter(Boolean);
  const off = h.off_axis ?? !ax.length;
  const chips = (off ? `<span class="bf-chip win">창문${h.window && WIN[h.window] ? ' · ' + WIN[h.window] : ''}</span>` : '') + ax.map(a => `<span class="bf-chip ax-${esc(a)}">${esc(AX[a] || a)}</span>`).join('') + (h.conf != null && h.conf !== '' ? `<span class="bf-chip conf">확신 ${esc(h.conf)}<button class="term bf-i" type="button" data-k="확신" aria-label="확신 뜻">ⓘ</button></span>` : '');
  if (h.conf == null || h.conf === '') console.warn('[브리프] 핫이슈 확신 숫자 빠짐:', h.rank || i + 1, h.title || '');  // 12/9 석스님 5번 — 검사(RUN-judge)에서 막혀야 하는 칸
  const nr = (Array.isArray(h.numrow) ? h.numrow : []).filter(Boolean).map(c => typeof c === 'string' ? {label: c, tok: `{{${c}}}`} : c);
  // 12/9 석스님 2번: 출처(src) 표시는 뺀다 — 자료(판 json)는 그대로
  return `<details class="bf-hot" ${i < 3 ? 'open' : ''}>
    <summary><span class="rk">${esc(h.rank || i + 1)}</span><h3>${esc(h.title || '')}</h3><span class="chips">${chips}</span></summary>
    <div class="bf-hot-g">
      <div class="fact"><p class="lab">사실</p><ul data-g>${lines(h.fact).map(l => `<li>${fillNums(l, N)}</li>`).join('')}</ul>
        ${nr.length ? `<div class="bf-numrow num">${nr.map(c => `<div class="nc"${tokKey(c.tok) !== c.tok ? ` data-nk="${esc(tokKey(c.tok))}" data-lab="${esc(c.label || '')}"` : ''}><div class="nl">${esc(c.label || '')}</div><div class="nv">${fillNums(c.tok || c.value || '', N)}</div></div>`).join('')}</div>` : ''}
</div>
      <div class="mean"><p class="lab">이면의 의미</p>${lines(h.meaning).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}
        ${h.link || thr.length ? `<p class="link"><b>함께 볼 흐름</b> ${h.link ? fillNums(h.link, N) : ''}${thr.map(t => ` <span class="bf-thr" data-thr="${esc(t)}">${esc(threadName(t))}</span>`).join('')}</p>` : ''}</div>
    </div>
    ${h.wrong_if ? `<p class="bf-wrong"><b>이 해석이 틀리려면</b>${fillNums(h.wrong_if, N)}</p>` : ''}
  </details>`;
}
const VIEW_MARK = {up: ['▲', '상향', 'up'], down: ['▼', '하향', 'down'], keep: ['–', '유지', ''], hold: ['–', '유지', ''], new: ['●', '신규', ''], none: ['', '', '']};
function streetCard(s, N) {
  const v = VIEW_MARK[s.target_dir || s.view] || VIEW_MARK.none, ch = s.target_chg_pct ?? (s.report && s.report.target_chg_pct);
  const chHtml = ch == null || ch === '' || ch === 0 || /숫자 빠짐/.test(ch) ? '' : typeof ch === 'number' ? `<span class="num ${cls(ch)}">${pct(ch, 1)}</span>` : fillNums(String(ch), N);
  const diff = s.same_as_us === false || s.vs_us === 'diff';
  return `<article class="bf-st ${diff ? 'diff' : ''}">
    <p class="who"><b>${esc(s.broker || s.house || '')}</b>${s.grade ? `<span class="g">${esc(s.grade)}</span>` : ''}${diff ? '<span class="bf-chip dif">우리와 다름</span>' : s.same_as_us === true ? '<span class="bf-chip same">우리와 같음</span>' : ''}</p>
    <h3>${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title || '')}</a>` : esc(s.title || '')}</h3>
    <p class="th" data-g>${fillNums(s.thesis || s.view_text || '', N)}</p>
    ${v[1] ? `<p class="mv ${v[2]}"><b>${v[0]} 목표가 ${v[1]}</b>${chHtml ? ' ' + chHtml : ''}</p>` : ''}
  </article>`;
}
function tapeHtml(F, N) {
  let t = F.ticker || F.tape || [];
  t = t.map(x => typeof x === 'string' ? (N[x] ? {label: N[x].label || x, tok: `{{${x}}}`} : null) : x).filter(Boolean);
  if (!t.length) return '';
  return `<div class="bf-tape num" role="list">${t.map(x => `<span role="listitem"><i>${esc(x.label || '')}</i>${fillNums(x.tok || '', N)}</span>`).join('')}</div>`;
}
/* ---------- 대장 업종 (12/12 석스님: 옆칸 AI·반도체·보안 → '지금 시장을 이끄는 업종'과 그 대장주의 행동)
   숫자·순위·행동 낱말 = 코드(core/brief/tools/lead_sector.py → 판 snap.lead), 글(왜 대장인가·그 업종에서 나오는 이야기) = 편집장 meaning.lead{text,talk}. */
function leadHtml(T, S, N) {
  const L = (S || {}).lead || {}, R = L.rel || {};
  const chip = x => `<a href="#chart/${encodeURIComponent(x.t)}" title="RS ${esc(x.rs ?? '')} · 1주 ${x.w1 == null ? '-' : pct(x.w1, 1)} · 1달 ${x.m1 == null ? '-' : pct(x.m1, 1)}"><b>${esc(x.t)}</b> <small>${esc(x.act || '')}</small>${x.d1 == null ? '' : ` <small class="num ${cls(x.d1)}">${pct(x.d1, 1)}</small>`}${x.h52 == null ? '' : ` <small>고점 ${pct(x.h52, 1)}</small>`}</a>`;
  const ax = Object.values((S || {}).axes || {});
  return `<div class="bf-axes bf-lead1"><div class="ax-lead">
    <b>지금 시장을 이끄는 업종${L.name ? ` — ${esc(L.name)}` : ''}</b>
    ${L.name ? `<p class="lm"><span>${esc(S.streak || 1)}거래일째 1위</span>${R.m1 == null ? '' : ` · S&amp;P 대비 1달 <span class="num ${cls(R.m1)}">${pct(R.m1, 1).replace('%', '%p')}</span>`}${R.w1 == null ? '' : ` · 1주 <span class="num ${cls(R.w1)}">${pct(R.w1, 1).replace('%', '%p')}</span>`}${S.prev_lead && S.prev_lead.name ? ` · 어제 1위 ${esc(S.prev_lead.name)}` : ''}</p>` : ''}
    ${(L.leaders || []).length ? `<p class="lk">대장주는 지금</p><div class="chips">${L.leaders.map(chip).join('')}</div>` : ''}
    ${T.text ? `<p data-g>${fillNums(T.text, N)}</p>` : ''}
    ${T.talk ? `<p class="lk">이 업종에서 나오는 이야기</p><p data-g>${fillNums(T.talk, N)}</p>` : ''}
    ${(S && (S.chase || []).length) ? `<p class="ln">뒤쫓는 업종 · ${S.chase.slice(0, 3).map(c => esc(c.name)).join(' · ')}${(S.dropped || []).length ? ` <br>위에서 밀려난 업종 · ${S.dropped.map(esc).join(' · ')}` : ''}</p>` : ''}
    ${ax.length ? `<p class="ln">관심 업종 자리 · ${ax.map(a => `${esc(a.label)} ${esc(a.rank)}위${a.review ? ' <b class="dn">점검</b>' : ''}`).join(' · ')} <small>(무리 ${esc(S.groups_n || '')}개 중)</small></p>` : ''}
  </div></div>`;
}
/* 총평 문단이 기댄 핫이슈 — 문단의 숫자 자리({{nN}}·⟦⟧)가 그 핫이슈 사실·의미·숫자 줄에 있거나, meaning.basis(카드 id)가 가리키는 기사. 못 찾으면 -1(링크 없음) */
function evOf(M, H) {
  const T = /\{\{\s*n\d+\s*\}\}|⟦[^⟧]*⟧/g, flat = x => typeof x === 'string' ? x : Array.isArray(x) ? x.map(flat).join(' ') : x && typeof x === 'object' ? Object.values(x).map(flat).join(' ') : '';
  const own = {}, basis = new Set(Array.isArray(M.basis) ? M.basis.map(String) : []);
  H.forEach((h, i) => { (flat([h.fact, h.numrow, h.meaning, h.grid && h.grid.big]).match(T) || []).forEach(t => { const k = t.replace(/\s/g, ''); if (!(k in own)) own[k] = i; }); });
  const bi = H.findIndex(h => basis.has(String(h.card || (h.cards || [])[0] || '')));
  return l => { const ts = (String(l).match(T) || []).map(t => t.replace(/\s/g, '')); const hit = ts.map(t => own[t]).filter(i => i != null);
    if (hit.length) return Math.min(...hit);
    return bi >= 0 && H[bi] && String(l).includes(String(H[bi].title || '').split(/\s/)[0] || '\u0000') ? bi : -1; };
}
/* 내일 갈림길 → 조건판 줄 — 예측(fork.pid)의 계열이 조건판 계열과 같거나, 갈림길 글과 조건판 글이 같은 숫자 자리를 쓰면 그 줄. 없으면 -1 */
function forkIft(fork, fpred, rows) {
  if (!fork || !Array.isArray(rows) || !rows.length) return -1;
  const MAP = {DGS10: 'us10y', '^TNX': 'us10y', '^GSPC': 'spx', SPY: 'spx', '^NDX': 'ndx', QQQ: 'ndx', '^VIX': 'vix', 'DX-Y.NYB': 'dxy', UUP: 'dxy', 'CL=F': 'wti', USO: 'wti', 'GC=F': 'gold', GLD: 'gold', '^KS11': 'kospi', HYG: 'hy', BAMLH0A0HYM2: 'hy'};
  const s0 = String((fpred && fpred.check && fpred.check.series) || '').replace(/^(px|fred):/, ''), s = MAP[s0] || s0.toLowerCase();
  let k = s ? rows.findIndex(r => r && r.series === s) : -1;
  if (k >= 0) return k;
  const T = /\{\{\s*n\d+\s*\}\}|⟦[^⟧]*⟧/g, ft = new Set((String(fork.text || '').match(T) || []).map(t => t.replace(/\s/g, '')));
  k = ft.size ? rows.findIndex(r => r && (String(r.if || '') + ' ' + String(r.then || '')).match(T)?.some(t => ft.has(t.replace(/\s/g, '')))) : -1;
  if (k >= 0) return k;
  // 마지막: 조건 글의 이름 낱말(3자 이상 — 오라클·하이일드·브로드컴 등, 조사 뗌)이 갈림길 글에 나오는 첫 줄
  const ftx = String(fork.text || ''), STOP = /^(스프레드|아래로|위로|가까이|넘으면|내려오면|좁혀지면|다음|이달|수준|발표|실적|다시|값|1년|한달|오늘)/;
  const words = r => String((r && r.if) || '').split(/[\s·,()]+/).map(w => w.replace(/(이|가|은|는|을|를|의|에|로|와|과|이나|부터|까지|에서)$/, '')).filter(w => w.length >= 3 && !STOP.test(w) && !/^\d/.test(w));
  return rows.findIndex(r => words(r).some(w => ftx.includes(w)));
}
async function showFront(date, active) {
  const el = $('#v-front');
  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
  const F = e.front || {}, N = e.nums || {}, M = F.meaning || {}, H = F.hot || [], S = F.street || [], C = F.contra, wide = innerWidth > 640;
  const axes = M.axes || {}, axList = Array.isArray(axes) ? axes.map(a => [a.axis, a.text]) : Object.entries(axes);
  const fork = M.fork, BB = await boards();
  if (!active()) return;
  D.cur = dayOf(edDate(e)); archFill(D.cur);
  // 12/20 석스님 B 결정: Front에는 실적 내용을 쓰지 않고 '최근 7일 어닝콜 N건 ›' 링크 한 줄만(실적 탭과 같은 기준·같은 함수, 0건이면 숨김)
  let earnN = 0; try { earnN = BB && BB.earnN ? await BB.earnN(date ? String(D.cur).slice(0, 10) : '') : 0; } catch (err) { earnN = 0; }
  if (!active()) return;
  // 12/11 외부 검수(GPT): 표지에 '1/15까지'라고 쓰고 '다음 판에 채점'이라 적었다 — 채점은 만기(check.by)에만, 다음 판은 중간 점검
  const fpred = fork && fork.pid ? [].concat(F.preds || [], (e.brief || {}).preds || []).find(p => p && p.id === fork.pid) : null;
  const fby = fork && (fork.by || (fpred && fpred.check && fpred.check.by));
  // 12/11 석스님 검수(본문·숫자표 숫자 대조): Front 숫자 10칸은 오늘 판도 본문과 같은 기준일(미국 종가일)까지만 — 원자재처럼 밤사이 더 쌓인 계열이 본문 숫자와 엇갈리지 않게
  const asof = dayOf(e.asof), cal = BB && validDay(asof);
  if (cal) BB.cut = asof;
  // 12/12 석스님 단순화: Front = 이번 주 볼 것(맨 위) → 총평(오늘의 의미 그대로 — "10% 이상 줄이지 마", 이 칸만 스크롤).
  // 숫자 10칸은 Desk, 핫이슈·반대로 보면은 핫이슈 탭, 대장 업종은 Desk, 오늘의 논쟁·사건 확률은 뺌, 실적은 실적 탭.
  // 12/12 16:56 석스님 3차: 제목은 한 문장(— 앞), 그 아래 작은 글씨로 덧붙임(— 뒤), 선 아래 내일 갈림길. 본문 끝 갈림길·'금요일 미국 지수는…' 요약은 뺌.
  // 이번 주 볼 것은 월~금·기호·티커 한 줄(B.cal compact). 제목 칸 폭을 줄여 본문을 더 넓게.
  const L0 = String(M.line || ''), cut = L0.search(/\s[—–-]\s/), tt = cut > 0 ? L0.slice(0, cut) : L0, sub = cut > 0 ? L0.slice(cut).replace(/^\s[—–-]\s/, '') : '';
  // 12/13 GPT 검토 14번 — 탭 잇기: 총평 문단 → 그 문단이 기댄 핫이슈 상세(닫으면 읽던 자리로), 내일 갈림길 → Brief 조건판의 같은 조건. 대응이 없으면 링크 없음
  const ev = evOf(M, H), ift = forkIft(fork, fpred, (e.brief || {}).ifthen);
  const forkHtml = fork && fork.text ? `<div class="fr-fork"><b>내일 갈림길</b><span data-g>${fillNums(fork.text, N)}</span>${ift >= 0 ? `<button type="button" class="fr-go" data-ift="${ift}">Brief 조건 ›</button>` : ''}${fby ? `<span class="by">${fby > String(D.cur || '').slice(0, 10) ? '다음 판부터 중간 점검 · ' : ''}${sdate(fby)} 종가로 채점</span>` : fork.pid ? '<span class="by">만기에 채점</span>' : ''}</div>` : '';
  el.innerHTML = `${head(e)}<div class="fr-wrap">
    <div class="fr-cal">${cal ? BB.cal(F.cal_look || {}, {compact: true}) : '<p class="note">이번 주 일정을 읽지 못했습니다.</p>'}</div>
    <section class="fr-tp" aria-label="총평">
      <div class="fr-tl">
        <p class="bf-kick">총평 · 오늘의 의미 <a class="fr-hot" href="#hot${date ? '/' + esc(D.cur) : ''}">핫이슈 ›</a>${earnN ? `<a class="fr-hot fr-earn" href="#earn${date ? '/' + esc(D.cur) : ''}">최근 7일 어닝콜 ${earnN}건 ›</a>` : ''}</p>
        <h1 class="head">${tt ? fillNums(tt, N) : '<span class="miss-t">빠짐</span>'}</h1>
        ${sub ? `<p class="fr-sub" data-g>${fillNums(sub, N)}</p>` : ''}
        ${forkHtml}
      </div>
      <div class="fr-body" tabindex="0">${M.why ? lines(M.why).map((l, i) => { const k = ev(l); return `<p class="lede" data-g data-p="${i}">${fillNums(l, N)}${k >= 0 ? ` <button type="button" class="fr-ev" data-h="${k}" aria-label="근거 — 핫이슈 ${esc(H[k].rank || k + 1)}위 자세히">근거 ${esc(H[k].rank || k + 1)}위 ›</button>` : ''}</p>`; }).join('') : '<p class="miss-t">총평 빠짐</p>'}</div>
    </section></div>`;
  gloss(el); if (BB) BB.bind(el); mvBind(el, N, e.asof);
  el.querySelectorAll('.fr-cal .ev').forEach(v => { if (!v.querySelector('.why')) return; v.tabIndex = 0; v.setAttribute('role', 'button');
    v.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); v.click(); } };
    v.onclick = ev => { ev.stopPropagation(); const o = v.classList.contains('open'); el.querySelectorAll('.fr-cal .ev.open').forEach(x => x.classList.remove('open')); if (!o) v.classList.add('open'); }; });
  el.onclick = () => el.querySelectorAll('.fr-cal .ev.open').forEach(x => x.classList.remove('open'));
  const day = date ? '/' + D.cur : '', body = el.querySelector('.fr-body');
  el.querySelectorAll('.fr-ev').forEach(b => b.onclick = ev2 => { ev2.stopPropagation();
    window.__bfReturn = {hash: location.hash || '#front', top: body ? body.scrollTop : 0, p: +b.closest('[data-p]').dataset.p};
    window.__hxOpenAfter = {i: +b.dataset.h, hash: '#hot' + day}; location.hash = '#hot' + day; });
  el.querySelectorAll('.fr-go').forEach(b => b.onclick = ev2 => { ev2.stopPropagation(); window.__bfFocus = {ift: +b.dataset.ift, hash: '#brief' + day}; location.hash = '#brief' + day; });
  const R0 = window.__bfRestore; window.__bfRestore = null;
  if (R0 && body) { body.scrollTop = R0.top || 0; const p = body.querySelector(`[data-p="${R0.p}"]`); if (p) { p.classList.add('fr-back'); setTimeout(() => p.classList.remove('fr-back'), 1600); } }
  if (!D.threads && el.querySelector('.bf-thr')) get('../core/data/threads.json').then(x => { if (!active()) return; D.threads = {}; (x.threads || []).forEach(t => D.threads[t.id] = t); el.querySelectorAll('.bf-thr').forEach(s => s.textContent = threadName(s.dataset.thr)); }).catch(err => console.warn('[브리프] 흐름 이름을 읽지 못했습니다.', err));
}

/* ---------- 지난 호 표시 (12/11 외부 검수 2번: 지난 호에 최신 풍향계·맥박이 섞였다) ----------
   숫자 칸·그림은 판 기준일에서 자른다(desk.js ser). 풍향계·산업 풍향계 화면은 앱 하나를 그대로 띄우므로 지금 데이터 —
   그래서 지난 호에서는 그 판 기준일의 풍향계 점수(wind.json)와 맥박(판 snap.turn, 12/12판부터)을 띠로 먼저 보이고 '지금 데이터'라고 적는다. */
async function isPast(date) { if (!date) return false; const I = await loadIndex().catch(() => null); return !!(I && I.latest && date < I.latest); }
async function pastBand(e) {
  const d = dayOf(e.asof); let w = null;
  if (e.snap && e.snap.wind) w = e.snap.wind.w;
  try { const W = await get('/seoks/data/wind.json'), D0 = W.dates || [], i = D0.lastIndexOf(D0.filter(x => x <= d).pop());
    if (i >= 0 && w == null) w = (Array.isArray(W.w) ? W.w : [])[i]; } catch (err) { console.warn('[브리프] 지난 호 풍향계 점수를 읽지 못했습니다.', err); }
  const t = e.snap && e.snap.turn;
  return `<p class="bf-past"><b>지난 호를 보는 중</b>${e.no ? `제${esc(e.no)}호 · ` : ''}미국 ${sdate(d)} 종가 기준 판이다. ${w != null ? `그날 풍향계 ${fmt(w, 1)}점. ` : ''}${t ? `맥박(꼭지 점수)은 그 판 값 ${fmt(t.top_score, 0)}점(${esc(t.top_band || '')}). ` : ''}아래 풍향계·사분면·업종·심리·유동성 화면은 그날(미국 ${sdate(d)}) 값이다. ${t ? '' : '이 판에는 맥박 값이 없어 맥박 칸을 뺐다. '}풍향계 '자세히' 겹창만 앱 그대로라 지금 데이터다.</p>`;   // 12/12 19:32 석스님 "지난 호는 그때 당시 값으로"
}

/* ---------- Brief — 어떻게 꿰고 무엇을 의심하나 (12/8 구성 개편: 모델 셋 뺌) ---------- */
/* Brief 안쪽 탭 4 (12/8 13:06·13:10 석스님): 증시 풍향계 · 산업 풍향계 · 맥박(낙폭 경고등 + 시장 체력) · 레이더(신호와 소음 + 조건판 + 판단 장부) */
const BSUB = [['wind', '증시 풍향계'], ['ind', '산업 풍향계'], ['pulse', '맥박'], ['radar', '레이더']];
const BSUB_CAP = {wind: '바람이 얼마나 센가 — 심리와 돈의 흐름을 합친 점수', ind: '바람이 어디로 부나 — 업종·세부 산업·강한 종목', pulse: '크게 빠질 위험과 대장주의 버티는 힘', radar: '오늘 눈여겨볼 신호, 생각을 고칠 문턱, 지난 판단의 성적'};
let bsub = 'wind';
function briefSub(el, k) {
  bsub = BSUB.some(x => x[0] === k) ? k : 'wind';
  el.querySelectorAll('[data-bs]').forEach(b => b.setAttribute('aria-pressed', b.dataset.bs === bsub));
  el.querySelectorAll('[data-bp]').forEach(p => p.hidden = p.dataset.bp !== bsub);
  const cap = el.querySelector('.bf-bcap'); if (cap) cap.textContent = BSUB_CAP[bsub];
  if (bsub === 'wind') windIn($('#slot-brief'), 'wind', 'brief');
  if (bsub === 'ind') windIn($('#slot-ind'), 'ind', 'brief-ind');
}
async function showBrief(date, sub, active) {
  const el = $('#v-brief');
  // 12/12 단순화: 증시 풍향계·산업 풍향계·맥박을 한 쪽(w1.js). 실패하면 옛 화면.
  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
  if (!active()) return;
  const asof = dayOf(e.asof);
  if (date && !validDay(asof)) { el.innerHTML = failBox('이 판에는 미국 종가 기준일이 없습니다.'); return; }
  try {
    await need('w1.js?v=11');
    if (!active()) return;
      if (window.BRIEF_W1 && window.BRIEF_W1.brief) { const done = await window.BRIEF_W1.brief(el, date, sub); if (done !== false) return; }
  } catch (err) { console.warn('[브리프] w1 brief', err); }
  if (!active()) return;
  const B = e.brief || {}, R = B.regime || B.phase || {}, N = e.nums || {}, BB = await boards();
  const past = await isPast(date);
  const PB = past ? await pastBand(e) : '';
  if (!active()) return;
  D.cur = dayOf(edDate(e)); archFill(D.cur);
  if (BB) BB.cut = date ? asof : '';   // 판을 고르면 그림도 그 판 기준일까지(desk.js ser)
  if (BB) BB.snapTurn = past && e.snap && e.snap.turn ? e.snap.turn : null;
  const Y = B.yesterday, sig = B.signals || [], noi = B.noise || [];
  el.innerHTML = `${head(e)}
    <section class="bf-reg nodial">
      <div><p class="bf-kick">지금 시장의 위치</p><h1 class="head">${esc(R.name || '판단 빠짐')}</h1>
        ${R.why || R.line ? `<p data-g>${fillNums(R.why || R.line, N)}</p>` : ''}</div>
    </section>
    <div class="bf-btabs" role="tablist">${BSUB.map(([k, n]) => `<button role="tab" data-bs="${k}" aria-pressed="false">${n}</button>`).join('')}</div>
    <p class="bf-bcap"></p>
    <div data-bp="wind" hidden>${PB}<div id="slot-brief" class="bf-wslot"></div></div>
    <div data-bp="ind" hidden>${PB}${BB ? BB.secFlow() : ''}<h2 class="sec">산업 풍향계 <small>세부 산업 약 145개 중 돈이 몰린 곳·빠진 곳, 강세주·약세주, 신고가 업종</small></h2><div id="slot-ind" class="bf-wslot"></div></div>
    <div data-bp="pulse" hidden>${past && !(e.snap && e.snap.turn) ? PB : ''}${BB ? BB.pulse() + BB.leaders() : ''}</div>
    <div data-bp="radar" hidden>
    ${sig.length || noi.length ? `<h2 class="sec">신호와 소음 <small>눈여겨볼 것과 흘려도 될 것</small></h2><div class="bf-sn">
      <div class="sg"><p class="lab">신호 <small>눈여겨볼 것</small></p>${sig.map(x => `<article class="it"><h4>${fillNums(x.what || '', N)}</h4>${lines(x.why).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}</article>`).join('')}</div>
      <div class="ns"><p class="lab">소음 <small>흘려도 될 것</small></p>${noi.map(x => `<article class="it"><h4>${fillNums(x.what || '', N)}</h4>${lines(x.why).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}</article>`).join('')}</div></div>` : ''}
    ${BB ? BB.ifthen(B.ifthen, N, e.asof) : ''}
    <h2 class="sec">판단 장부 <small>지난 예측이 맞았나</small></h2>
    ${Y ? `<div class="bf-score">${typeof Y === 'string' ? `<p>${fillNums(Y, N)}</p>` : `${Y.n && Y.hit != null ? `<b class="num">${fmt(Y.hit, 0)} / ${fmt(Y.n, 0)}</b>` : ''}<p>${fillNums(Y.text || '', N)}</p>`}</div>` : `<p class="note">첫 채점은 12/11 마감 예측부터 나온다. 20건이 쌓이기 전에는 비율 대신 건수만 싣는다.</p>`}
    <div id="bf-lock"></div></div>
    <p class="note bf-foot">${['규칙값', '코드판'].includes(B.by) ? '오늘은 판단이 빠져 숫자 칸만 실었다. ' : B.fallback || B.by === '편집장 대체' ? '오늘 판단은 편집장이 대신 정리했다. ' : ''}<b>Brief</b>는 지금 시장이 어디에 있고 무엇이 바뀌면 생각을 고칠지. 오늘 일어난 일과 그 뜻은 <a href="#front">Front</a>, 심리·유동성 지표는 <a href="#desk">Desk</a>, 종목은 <a href="#chart">Chart</a>.</p>`;
  gloss(el); if (BB) { BB.bind(el); BB.secBind(el); }
  el.querySelectorAll('[data-bs]').forEach(b => b.onclick = () => { if (!date) history.replaceState(null, '', '#brief/' + b.dataset.bs); briefSub(el, b.dataset.bs); });
  briefSub(el, sub || bsub);
  if (B.locked_seat) lockSlot(D.cur, B.locked_seat.vault, active);
}
// 보유 잠금 칸 — 암호문(core/brief/vault/<판>.json)이 있을 때만 단추를 보인다. 없으면 아무것도 그리지 않는다(안내 문구 없음)
async function lockSlot(ed, path, active = () => true) {
  const box = $('#bf-lock'); if (!box || !ed) return;
  try {
    const v = await get(path ? '../' + String(path).replace(/^\/+/, '') : VAULT_DIR + ed + '.json');
    if (!active() || !box.isConnected || !v || !v.ct) return;
    await need('lock.js?v=2');
    if (!active() || !box.isConnected) return;
    if (!window.BRIEF_LOCK) throw new Error('잠금 화면 없음');
    window.BRIEF_LOCK.mount(box, v);
  } catch (err) {
    console.warn('[브리프] 잠금 칸을 열지 못했습니다.', err);
  }
}

/* ---------- 늦은 탭: 처음 누를 때 스크립트를 넣는다 ---------- */
/* ---------- 풍향계(옛 Wind 탭) — 한 벌만 띄워 두고, 지금 보이는 탭 안으로 옮겨 그 칸만 보인다 (12/8 12:43 석스님 A안 "내용 요소는 빼지 말고")
   Brief = 풍향계(점수·사분면·코멘트·앞으로 이렇게 되면) · Flow = 심리·유동성 · Desk 시장 = 미국 증시 현황 · Chart = 산업 풍향계.
   풍향계 계산·화면 코드는 seoks 저장소 한 곳(wind.js가 번역해 그림) — 여기서는 자리만 옮긴다. */
let windHost = null, windReady = null;
async function windFact() {
  try {
    const [w, t] = await Promise.all([get('/seoks/data/wind.json'), get('../chart/data/market_turn.json').catch(() => null)]);
    const last = a => Array.isArray(a) ? a[a.length - 1] : a;
    const score = last(w.w), p3 = last(w.pct3y), Z = w.zones || [];
    const zone = Z.filter(z => score >= z.from).pop() || {}, st = ((w.stats || {}).spx || {})['60'] || {}, zs = st[zone.name] || {};
    const word = (window.WIND_ZONE || (x => x))(zone.name || ''), tr = (t && t.turn) || {};
    window.WIND_FACT = `지금 <b>${esc(word)}</b> 구간(${fmt(score)}점${POS3Y(p3) ? ', ' + POS3Y(p3) : ''}) — 과거 3년 이 구간이던 ${fmt(zs.n || 0, 0)}일 뒤 석 달 S&amp;P 500은 평균 <b class="${cls(zs.mean)}">${pct(zs.mean)}</b>, 오른 비율 <b>${fmt(zs.win, 0)}%</b> · 꼭지 점수 ${fmt(tr.top_score)} ${esc(tr.top_band || '')}`;
  } catch (err) { console.warn('[브리프] 풍향계 설명을 읽지 못했습니다.', err); }
}
let windRequest = 0;
async function windIn(slot, t, g) {
  if (!slot) return;
  const request = ++windRequest, hash = location.hash;
  if (!windHost) { windHost = document.createElement('div'); windHost.className = 'wwrap'; windHost.innerHTML = '<div id="wind-app"></div>'; }
  windHost.dataset.g = g || '';
  if (windHost.parentNode !== slot) slot.appendChild(windHost);
  if (!windReady) windReady = (async () => {
    await windFact();
    await need('wind.js?v=12');
    if (!window.WIND) throw new Error('wind');
    await WIND.mount(windHost.querySelector('#wind-app'));
    for (let i = 0; i < 80 && !windHost.querySelector('.wtab.on'); i++) await new Promise(r => setTimeout(r, 100));
  })().catch(err => {
    console.warn('[브리프] 풍향계 화면을 열지 못했습니다.', err);
    windHost.innerHTML = failBox('풍향계 화면을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.');
    windReady = null;
  });
  await windReady;
  if (request !== windRequest || hash !== location.hash || !slot.isConnected || !slot.closest('.view.on, .w1-ov.on') || slot.closest('[hidden]')) return;
  const cur = windHost.querySelector('.wtab.on'), b = windHost.querySelector(`.wtab[data-t="${t}"]`);
  if (b && (!cur || cur.dataset.t !== t)) b.click();
}
window.windIn = windIn;
async function showFlow(date, active) {
  const el = $('#v-flow');
  // 12/12 단순화: 심리·유동성 한 쪽(w1.js). 실패하면 옛 화면.
  try { await need('w1.js?v=11'); if (!active()) return; if (window.BRIEF_W1 && window.BRIEF_W1.flow) { const done = await window.BRIEF_W1.flow(el, date); if (done !== false) return; } } catch (err) { console.warn('[브리프] w1 flow', err); }
  if (!active()) return;
  if (date) { el.innerHTML = failBox('이 판의 심리·유동성 화면을 불러오지 못했습니다.'); return; }
  if (!el.querySelector('#slot-flow')) {
    el.innerHTML = `<div id="slot-flow" class="bf-wslot"></div>`; }
  const cur = windHost && windHost.querySelector('.wtab.on');
  windIn($('#slot-flow'), cur && ['tc', 'lq'].includes(cur.dataset.t) ? cur.dataset.t : 'tc', 'flow');
}
async function showChart(t, active) {
  await need('chart.js?v=29');
  if (!active()) return;
  if (window.BRIEF_CHART) return window.BRIEF_CHART.show($('#v-chart'), t);
  $('#v-chart').innerHTML = failBox('차트 화면을 불러오지 못했습니다.');
}
async function showLens(date, active) {
  await need('lens.js?v=15');
  const I = await loadIndex();
  if (!active()) return;
  archFill(date || I?.latest);
  if (window.BRIEF_LENS) return window.BRIEF_LENS.show($('#v-lens'), date && date !== I?.latest ? date : undefined);
  $('#v-lens').innerHTML = failBox('Lens 화면을 불러오지 못했습니다.');
}
async function showPort(active) {
  await need('port.js?v=14');
  if (!active()) return;
  if (window.BRIEF_PORT) return window.BRIEF_PORT.show($('#v-port'));
  $('#v-port').innerHTML = failBox('Model Port 화면을 불러오지 못했습니다.');
}
async function showHot(date, active) {
  const el = $('#v-hot');
  let e; try { e = await loadEd(date); } catch (err) { if (active()) el.innerHTML = readFail(date); return; }
  if (!active()) return;
  await need('hot.js?v=5');
  if (!active()) return;
  D.cur = dayOf(edDate(e)); archFill(D.cur);
  if (window.BRIEF_HOT) { window.BRIEF_HOT.show(el, e, head(e)); gloss(el); mvBind(el, e.nums || {}, e.asof);
    const q = window.__hxOpenAfter; window.__hxOpenAfter = null; if (q && q.hash === location.hash && Number.isInteger(q.i)) window.BRIEF_HOT.open(q.i); }   // 총평 근거에서 왔으면 그 상세를 바로(14번)
  else el.innerHTML = failBox('핫이슈 화면을 불러오지 못했습니다.');
}
async function showEarn(date, active) {
  const el = $('#v-earn');
  let e = null; try { e = await loadEd(date); } catch (err) { if (date) { if (active()) el.innerHTML = readFail(date); return; } }   // 지난 호를 못 읽으면 지금 자료로 대신하지 않음
  if (!active()) return;
  const asof = dayOf(e && e.asof);
  if (date && !validDay(asof)) { el.innerHTML = failBox('이 판에는 미국 종가 기준일이 없습니다.'); return; }
  const BB = await boards();
  if (!active()) return;
  if (!BB || !BB.earnPage) { el.innerHTML = failBox('실적 화면을 불러오지 못했습니다.'); return; }
  if (e) { D.cur = dayOf(edDate(e)); archFill(D.cur); }
  BB.cut = date ? asof : '';
  BB.earnPage(el, e); BB.bind(el); gloss(el);
}
async function showEtfTab(active) {
  await need('models.js?v=9');
  if (!active()) return;
  if (window.BRIEF_MODELS) return window.BRIEF_MODELS.etf();
  $('#v-etf').innerHTML = failBox('Active ETF 화면을 불러오지 못했습니다.');
}
async function showDesk(date, sub, active) {
  const el = $('#v-desk-in');
  let e = null; try { e = await loadEd(date); } catch (err) { if (date) { if (active()) el.innerHTML = readFail(date); return; } }   // 지난 호를 못 읽으면 지금 자료로 대신하지 않음
  if (!active()) return;
  const asof = dayOf(e && e.asof);
  if (date && !validDay(asof)) { el.innerHTML = failBox('이 판에는 미국 종가 기준일이 없습니다.'); return; }
  const BB = await boards();
  if (!active()) return;
  if (!BB) { el.innerHTML = failBox('숫자판을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
  if (BB.loadKR) await BB.loadKR();
  if (!active()) return;
  if (e) { D.cur = dayOf(edDate(e)); archFill(D.cur); }
  BB.cut = date ? asof : '';   // 판을 고르면 그림도 그 판 기준일까지(desk.js ser)
  el.innerHTML = `${BB.desk(e, sub)}`;
  BB.bind(el); gloss(el);
  if (BB.deskAfter) return BB.deskAfter(el, e);
}

/* ---------- 탭과 주소: #front(기본) #brief #flow #desk[/sector|etf] #chart[/티커] #port, 지난 판 #front/2026-12-08 (옛 #wind·#models도 받음) ---------- */
let routeNumber = 0;
async function route() {
  const number = ++routeNumber, hash = location.hash;
  const active = () => number === routeNumber && hash === location.hash;
  pop.classList.remove('on');
  const [v0, a] = location.hash.replace(/^#/, '').split('/');
  // 옛 주소: #models·#model → Desk, #wind → Brief, #desk/etf → ETF 탭, #desk/sector → 실적 탭(12/12 단순화)
  const v = ['model', 'models', 'flow'].includes(v0) ? 'desk' : v0 === 'wind' ? 'brief' : v0 === 'desk' && a === 'etf' ? 'etf' : v0 === 'desk' && a === 'sector' ? 'earn' : v0;
  const view = VIEWS.includes(v) ? v : 'front';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === view));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
  const date = /^\d{4}-\d{2}-\d{2}$/.test(a || '') ? a : undefined;
  // 탭 잇기 요청은 그 주소에서 한 번만 — 다른 주소로 가면 버림(두 번째 시각 9)
  if (window.__hxOpenAfter && window.__hxOpenAfter.hash !== hash) window.__hxOpenAfter = null;
  if (window.__bfFocus && window.__bfFocus.hash !== hash) window.__bfFocus = null;
  const target = view === 'desk' ? $('#v-desk-in') : $('#v-' + view);
  D.cur = date;
  archFill(date || D.bidx?.latest);
  if (window.BRIEF_BOARDS) { window.BRIEF_BOARDS.cut = ''; window.BRIEF_BOARDS.snapTurn = null; }
  if (date && view !== 'chart' && !validDay(date)) { target.innerHTML = failBox('주소의 판 날짜가 올바르지 않습니다.'); return; }
  try {
    if (view === 'front') await showFront(date, active);
    if (view === 'brief') await showBrief(date, date ? undefined : a, active);
    if (view === 'lens') await showLens(date, active);
    if (view === 'flow') await showFlow(date, active);
    if (view === 'chart') await showChart(a ? decodeURIComponent(a) : '', active);
    if (view === 'port') await showPort(active);
    if (view === 'desk') await showDesk(date, date ? undefined : a, active);
    if (view === 'hot') await showHot(date, active);
    if (view === 'earn') await showEarn(date, active);
    if (view === 'etf') await showEtfTab(active);
  } catch (err) {
    if (!active()) return;
    console.warn('[브리프] 화면을 불러오지 못했습니다.', view, err);
    target.innerHTML = failBox('화면을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.');
  }
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
addEventListener('hashchange', route);
let rt, lastW = innerWidth;
addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (Math.abs(innerWidth - lastW) < 40) return; lastW = innerWidth; /* 모델 화면 없음(12/8) */ }, 250); });
const hdSet = () => { const h = document.querySelector('header.top'); if (h) document.documentElement.style.setProperty('--hd', h.offsetHeight + 'px'); };
hdSet(); addEventListener('resize', hdSet);
loadIndex().then(I => {
  if (!I) console.warn('[브리프] 지난 호 목록을 읽지 못했습니다.');
  else archFill(D.cur || I.latest);
}).catch(err => console.warn('[브리프] 지난 호 목록을 읽지 못했습니다.', err));
route();
