/* 석스 브리프 — 탭·판 읽기·Front·Brief (S1 설계 2절, 계약 core/brief/CONTRACT.md · RUNBOOK 1절 판정표)
   공개 판 = core/brief/editions/<판>.json 한 파일. 원고 칸은 S2 이름(front.meaning.line·hot[]·street[]·contra, brief.regime·exposure).
   숫자는 글 속 {{nN}} + nums.nN = {v,unit,asof,src} — 화면이 끼운다(lib.js fillNums). Wind·Chart·Models는 처음 누를 때 스크립트·자료를 받는다. */
const Q = new URLSearchParams(location.search);
const ED_DIR = '../core/brief/editions/';
const VAULT_DIR = '../core/brief/vault/';
const AX = {ai: 'AI', semi: '반도체', cyber: '보안'};
const WIN = {macro: '거시', policy: '정책', geo: '지정학', energy: '에너지', consumer: '소비', bio: '바이오', china: '중국', eujp: '유럽·일본'};
const VIEWS = ['front', 'brief', 'wind', 'chart', 'models'];
const MODELS3 = [['Keel', '방어', '#1f6f6a'], ['Alpha', '중립', '#9c7a2b'], ['Spinnaker', '공격', '#7a4fb0']];
const wdk = s => { if (!s) return ''; const d = new Date(String(s).slice(0, 10) + 'T12:00:00'); return `${d.getMonth() + 1}월 ${d.getDate()}일(${'일월화수목금토'[d.getDay()]})`; };
const edDate = e => e && (e.edition || e.ed || e.date);

/* ---------- 지난 호 목록 ---------- */
function normIndex(x) {
  if (!x) return null;
  let list = Array.isArray(x) ? x : x.list || x.editions || x.issues || [];
  list = list.map(it => typeof it === 'string' ? {edition: it} : Object.assign({}, it, {edition: edDate(it)})).filter(it => it.edition);
  list.sort((a, b) => a.edition < b.edition ? 1 : -1);
  return {latest: x.latest || (list[0] || {}).edition, list};
}
async function loadIndex() {
  if ('bidx' in D) return D.bidx;
  D.bidx = normIndex(await get(ED_DIR + 'index.json').catch(() => null));
  if (!D.bidx || !D.bidx.latest) {  // 목록이 아직 없으면 가판대 카드 파일에서 최신 날짜를 얻는다
    const h = await get('../core/brief/hub.json').catch(() => null);
    if (h && (h.date || h.key)) D.bidx = {latest: h.date || h.key, list: [{edition: h.date || h.key, no: h.no}]};
  }
  return D.bidx;
}
function archFill(cur) {
  const el = $('#arch'), I = D.bidx; if (!el || !I || !I.list.length) return;
  el.innerHTML = I.list.map(it => `<option value="${esc(it.edition)}" ${it.edition === cur ? 'selected' : ''}>${it.no ? `제${esc(it.no)}호 · ` : ''}${sdate(it.edition)}</option>`).join('');
}
$('#arch').onchange = ev => { const v = (location.hash.replace(/^#/, '').split('/')[0]) || 'front'; location.hash = (v === 'brief' ? 'brief/' : 'front/') + ev.target.value; scrollTo(0, 0); };

/* ---------- 판 읽기 ---------- */
D.ed = {};
async function loadEd(date) {
  const file = Q.get('file');  // 점검·시험용: ?file=../core/brief/sample/2026-12-08.json
  if (file) { D.ed._file = D.ed._file || prep(await get(file)); return D.ed._file; }
  if (!date) { const I = await loadIndex(); date = I && I.latest; }
  if (!date) throw new Error('판 없음');
  return D.ed[date] = D.ed[date] || prep(await get(ED_DIR + date + '.json'));
}
// 글 속에 ⟦…⟧ 토큰이 남은 판(대기판·시험 판)은 로컬 흉내 numfill로 잠근 판 모양을 만든다(계약 2절)
const prep = e => JSON.stringify(e).includes('⟦') ? mockFill(e) : e;
function head(e) {
  const d = edDate(e), sat = new Date(String(d).slice(0, 10) + 'T12:00:00').getDay() === 6;
  $('#edno').textContent = e.no ? ` 제${e.no}호` : '';
  const rev = (e.revisions || []).slice(-1)[0];
  const pa = String(e.published_at || e.publishedAt || ''), pub = (/T(\d{2}:\d{2})/.exec(pa) || [])[1] || '';
  const test = e.sample || e.rehearsal ? `<p class="bf-test">시험 판 — 문장은 자리 채움이고 숫자는 잠글 때 들어간다${e._mock ? `(숫자 자리 ${e._mock}곳)` : ''}</p>` : '';
  return `${test}<p class="dateline bf-date"><b>${e.no ? `제${esc(e.no)}호` : ''}${sat ? ' · 토요판' : ''}</b>${e.no || sat ? ' · ' : ''}${wdk(d)} · 미국 ${sdate(e.asof)} 종가까지${pub && (e.late || pub !== '08:30') ? ` · ${esc(pub)} 공개` : ''}${rev ? ` <span class="bf-rev" title="${esc(rev.what || '')}">수정판 ${esc(rev.at || '')}</span>` : ''}</p>`;
}
const failBox = msg => `<div class="empty">${msg}</div>`;

/* ---------- Front ---------- */
function threadName(id) { const t = (D.threads || {})[id]; return t ? t.name : String(id).replace(/^new:/, ''); }
function hotItem(h, i, N, wide) {
  const ax = [].concat(h.axis || h.axes || []).filter(Boolean), thr = [].concat(h.thr || h.threads || []).filter(Boolean);
  const off = h.off_axis ?? !ax.length;
  const chips = (off ? `<span class="bf-chip win">창문${h.window && WIN[h.window] ? ' · ' + WIN[h.window] : ''}</span>` : '') + ax.map(a => `<span class="bf-chip ax-${esc(a)}">${esc(AX[a] || a)}</span>`).join('') + (h.conf != null && h.conf < 80 ? `<span class="bf-chip conf">확신 ${esc(h.conf)}</span>` : '');
  const nr = (h.numrow || []).map(c => typeof c === 'string' ? {label: c, tok: `{{${c}}}`} : c);
  const src = (h.src || []).map(s => typeof s === 'string' ? s : `${s.name || ''}${s.grade ? ` <i>${esc(s.grade)}</i>` : ''}`);
  return `<details class="bf-hot" ${wide || i < 4 ? 'open' : ''}>
    <summary><span class="rk">${esc(h.rank || i + 1)}</span><h3>${esc(h.title || '')}</h3><span class="chips">${chips}</span></summary>
    <div class="bf-hot-g">
      <div class="fact"><p class="lab">사실</p><ul data-g>${lines(h.fact).map(l => `<li>${fillNums(l, N)}</li>`).join('')}</ul>
        ${nr.length ? `<table class="bf-numrow num"><tr>${nr.map(c => `<th>${esc(c.label || '')}</th>`).join('')}</tr><tr>${nr.map(c => `<td>${fillNums(c.tok || c.value || '', N)}</td>`).join('')}</tr></table>` : ''}
        ${src.length ? `<p class="src">출처 ${src.map(s => s.replace(/^([^<]*)/, m => esc(m))).join(' · ')}</p>` : ''}</div>
      <div class="mean"><p class="lab">이면의 의미</p>${lines(h.meaning).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}
        ${h.link || thr.length ? `<p class="link"><b>세 축·실</b> ${h.link ? fillNums(h.link, N) : ''}${thr.map(t => ` <span class="bf-thr" data-thr="${esc(t)}">${esc(threadName(t))}</span>`).join('')}</p>` : ''}</div>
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
async function showFront(date) {
  const el = $('#v-front');
  let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
  D.cur = edDate(e); archFill(D.cur);
  const F = e.front || {}, N = e.nums || {}, M = F.meaning || {}, H = F.hot || [], S = F.street || [], C = F.contra, wide = innerWidth > 640;
  const axes = M.axes || {}, axList = Array.isArray(axes) ? axes.map(a => [a.axis, a.text]) : Object.entries(axes);
  const fork = M.fork, outN = H.filter(h => h.off_axis ?? ![].concat(h.axis || h.axes || []).filter(Boolean).length).length;
  el.innerHTML = `${head(e)}${tapeHtml(F, N)}
    <section class="bf-meaning" aria-label="오늘의 의미">
      <p class="bf-kick">오늘의 의미</p>
      <h1 class="head">${M.line ? fillNums(M.line, N) : '<span class="miss-t">빠짐</span>'}</h1>
      ${M.why ? lines(M.why).map(l => `<p class="lede" data-g>${fillNums(l, N)}</p>`).join('') : ''}
      ${axList.length ? `<div class="bf-axes">${axList.map(([k, t]) => `<div class="ax-${esc(k)}"><b>${esc(AX[k] || k)}</b><p data-g>${fillNums(t || '', N)}</p></div>`).join('')}</div>` : ''}
      ${fork && fork.text ? `<div class="bf-fork"><b>내일 갈림길</b><p data-g>${fillNums(fork.text, N)}</p>${fork.by ? `<span class="by">${sdate(fork.by)}에 코드가 채점</span>` : fork.pid ? '<span class="by">다음 판에 코드가 채점</span>' : ''}</div>` : ''}
    </section>
    ${H.length ? `<h2 class="sec">핫이슈 ${H.length} <small>사실 위에 이면의 의미 · 축 밖 ${outN}건</small></h2><div class="bf-hots">${H.map((h, i) => hotItem(h, i, N, wide)).join('')}</div>` : `<h2 class="sec">핫이슈 <span class="miss-t">빠짐</span></h2>`}
    ${S.length ? `<h2 class="sec">증권가는 어떻게 보나 <small>오늘 읽은 리포트 ${S.length}편 · 목표가는 방향과 변화율만</small></h2><div class="bf-street">${S.map(s => streetCard(s, N)).join('')}</div>` : `<h2 class="sec">증권가는 어떻게 보나 <span class="miss-t">빠짐</span></h2>`}
    ${C && C.text ? `<h2 class="sec">반대로 보면 <small>오늘 해석에 대한 가장 강한 반론</small></h2><div class="bf-contra"><p data-g>${fillNums(C.text, N)}</p>${C.would_show ? `<p class="ws"><b>반론이 맞으려면 보여야 할 것</b>${fillNums(C.would_show, N)}</p>` : ''}</div>` : F.contra_none ? '' : `<h2 class="sec">반대로 보면 <span class="miss-t">빠짐</span></h2>`}
    ${(F.calendar || []).length ? `<h2 class="sec">일정 <small>한국 시각</small></h2><ul class="bf-cal num">${F.calendar.map(c => `<li><b>${esc(sdate(c.date))}${c.time ? ' ' + esc(c.time) : ''}</b><span>${fillNums(c.what || '', N)}</span></li>`).join('')}</ul>` : ''}
    <p class="note bf-foot">숫자는 코드가 자료 풀에서 끼워 넣었다(숫자에 마우스를 올리면 기준일·출처). 비중·매매 이야기는 <a href="#brief">Brief</a>에만 싣는다.</p>`;
  gloss(el);
  if (!D.threads && el.querySelector('.bf-thr')) get('../core/data/threads.json').then(x => { D.threads = {}; (x.threads || []).forEach(t => D.threads[t.id] = t); el.querySelectorAll('.bf-thr').forEach(s => s.textContent = threadName(s.dataset.thr)); }).catch(() => {});
}

/* ---------- Brief ---------- */
const pctOf = (v, all) => v == null || isNaN(v) ? null : all ? v * 100 : +v;
function expRow([k, ko, c], X, N) {
  const x0 = X[k], x = x0 && Object.assign({}, x0, {rule: numVal(x0.rule, N), brief: numVal(x0.brief, N), dev_pp: numVal(x0.dev_pp, N), sib: [].concat(numVal(x0.sib, N) ?? []).filter(v => v != null && !isNaN(v))});
  if (x && x.brief == null && x.rule != null && x.dev_pp != null) x.brief = x.rule + x.dev_pp;  // 계약 4절: brief = rule + dev_pp
  if (!x) return `<div class="bf-exp"><p class="nm"><b style="color:${c}">${k}</b><small>${ko}</small></p><p class="note">빠짐</p></div>`;
  const vals = [x.rule, x.brief].concat(x.sib || []).filter(v => v != null && !isNaN(v)), frac = vals.length && vals.every(v => Math.abs(v) <= 1.0001);
  const rule = pctOf(x.rule, frac), br = pctOf(x.brief, frac), sib = (x.sib || []).map(v => pctOf(v, frac));
  const P = v => Math.max(0, Math.min(100, v)), lo = sib.length ? Math.min(...sib) : rule - 10, hi = sib.length ? Math.max(...sib) : rule + 10;
  if (rule == null) return `<div class="bf-exp" style="--c:${c}"><p class="nm"><b>${k}</b><small>${ko}</small><span class="v num">규칙값은 잠글 때 들어간다${x.dev_pp ? ` · 판단 <em class="${cls(x.dev_pp)}">${x.dev_pp > 0 ? '+' : '−'}${fmt(Math.abs(x.dev_pp), 0)}%p</em>` : ''}</span></p>${x.why ? `<p class="why" data-g>${fillNums(x.why, N)}</p>` : ''}</div>`;
  const dev = x.dev_pp ?? (br != null && rule != null ? br - rule : null);
  return `<div class="bf-exp" style="--c:${c}">
    <p class="nm"><b>${k}</b><small>${ko}</small><span class="v num">${rule != null ? `규칙 ${fmt(rule, 0)}%` : ''} → <strong>${br != null ? fmt(br, 0) + '%' : '빠짐'}</strong>${dev ? ` <em class="${cls(dev)}">${dev > 0 ? '+' : '−'}${fmt(Math.abs(dev), 0)}%p</em>` : ''}</span></p>
    <div class="bar" role="img" aria-label="${k} 주식 비중 규칙 ${fmt(rule, 0)}%, 브리프 ${fmt(br, 0)}%">
      <i class="band" style="left:${P(Math.min(lo, rule - 10))}%;width:${P(Math.max(hi, rule + 10)) - P(Math.min(lo, rule - 10))}%"></i>
      ${sib.length ? `<i class="sib" style="left:${P(lo)}%;width:${P(hi) - P(lo)}%"></i>` : ''}
      ${rule != null ? `<i class="rule" style="left:${P(rule)}%"></i>` : ''}${br != null ? `<i class="me" style="left:${P(br)}%"></i>` : ''}
    </div>
    ${x.why ? `<p class="why" data-g>${fillNums(x.why, N)}</p>` : ''}
  </div>`;
}
async function showBrief(date) {
  const el = $('#v-brief');
  let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
  D.cur = edDate(e); archFill(D.cur);
  const B = e.brief || {}, R = B.regime || B.phase || {}, X = B.exposure || {}, N = e.nums || {};
  const pv = numVal(R.pctile, N), si = STANCE.indexOf(R.name), pos = si >= 0 ? (si + .5) / 5 : pv != null ? pv / 100 : .5;
  const Y = B.yesterday, todo = (B.todo || []).filter(Boolean);
  el.innerHTML = `${head(e)}
    <section class="bf-reg ${si >= 0 ? '' : 'nodial'}">
      ${si >= 0 ? `<div class="dial">${dial(STANCE_SEGS, pos, true)}</div>` : ''}
      <div><p class="bf-kick">오늘의 국면</p><h1 class="head">${esc(R.name || '판단 빠짐')}${R.pctile != null && R.pctile !== '' ? ` <small class="num">${typeof R.pctile === 'number' ? fmt(R.pctile, 0) : fillNums(String(R.pctile), N)}백분위</small>` : ''}</h1>
        ${R.name && STANCE_LINE[R.name] ? `<p class="lede">${esc(STANCE_LINE[R.name])}</p>` : ''}
        ${R.why || R.line ? `<p data-g>${fillNums(R.why || R.line, N)}</p>` : ''}</div>
    </section>
    <h2 class="sec">노출 — 모델 셋 <small>규칙값에서 출발 · 판단은 ±10%p 안 · 띠 = 규칙 ±10%p, 진한 띠 = 형제 규칙 범위</small></h2>
    <div class="bf-exps">${MODELS3.map(m => expRow(m, X, N)).join('')}</div>
    <p class="note bf-legend"><i class="rule"></i>규칙값 <i class="me"></i>오늘 브리프 판단</p>
    ${todo.length ? `<h2 class="sec">오늘 할 일</h2><ul class="bf-todo">${todo.map(t => `<li data-g>${fillNums(typeof t === 'string' ? t : t.text || '', N)}</li>`).join('')}</ul>` : ''}
    ${Y ? `<h2 class="sec">어제 판단 성적 <small>코드가 채점</small></h2><div class="bf-score">${typeof Y === 'string' ? `<p>${fillNums(Y, N)}</p>` : `${Y.n && Y.hit != null ? `<b class="num">${fmt(Y.hit, 0)} / ${fmt(Y.n, 0)}</b>` : ''}<p>${fillNums(Y.text || '', N)}</p>`}</div>` : ''}
    ${(B.seats || []).length ? `<h2 class="sec">분석가 자리 <small>세 자리가 따로 본 것 · C는 변방 자리</small></h2><ul class="bf-seats">${B.seats.map(x => `<li><b>${esc(x.seat || '')}</b><span data-g>${fillNums(x.line || '', N)}</span></li>`).join('')}</ul>` : ''}
    <div id="bf-lock"></div>
    <p class="note bf-foot">${B.by === '규칙값' ? '오늘은 판단이 빠져 규칙값 숫자만 실었다. ' : B.fallback || B.by === '편집장 대체' ? '오늘 판단은 편집장이 대신 정리했다. ' : ''}해석은 <a href="#front">Front</a>, 판단은 여기. 숫자는 규칙 모델(<a href="#models">Models</a>)에서 출발한다.</p>`;
  gloss(el);
  if (B.locked_seat) lockSlot(D.cur, B.locked_seat.vault);
}
// 보유 잠금 칸 — 암호문(core/brief/vault/<판>.json)이 있을 때만 단추를 보인다. 없으면 아무것도 그리지 않는다(안내 문구 없음)
async function lockSlot(ed, path) {
  const box = $('#bf-lock'); if (!box || !ed) return;
  const v = await get(path ? '../' + String(path).replace(/^\/+/, '') : VAULT_DIR + ed + '.json').catch(() => null);
  if (!v || !v.ct) return;
  await need('lock.js?v=1');
  if (window.BRIEF_LOCK) window.BRIEF_LOCK.mount(box, v);
}

/* ---------- 늦은 탭: 처음 누를 때 스크립트를 넣는다 ---------- */
async function showWind() {
  const el = $('#v-wind');
  if (el.dataset.done) return;
  el.dataset.done = 1;
  el.innerHTML = `<p class="dateline"><b>증시 풍향계</b> · 숫자와 차트만 싣고, 오늘 어떻게 할지는 <a href="#brief">Brief</a>가 말한다</p><div id="wind-app"></div>`;
  // desk showWind() 그대로 — 첫 화면 설명 줄 안에 사실 한 줄
  try {
    const [w, t] = await Promise.all([get('/seoks/data/wind.json'), get('../chart/data/market_turn.json').catch(() => null)]);
    const last = a => Array.isArray(a) ? a[a.length - 1] : a;
    const score = last(w.w), p3 = last(w.pct3y), Z = w.zones || [];
    const zone = Z.filter(z => score >= z.from).pop() || {}, st = ((w.stats || {}).spx || {})['60'] || {}, zs = st[zone.name] || {};
    const word = (window.WIND_ZONE || (x => x))(zone.name || ''), tr = (t && t.turn) || {};
    window.WIND_FACT = `지금 <b>${esc(word)}</b> 구간(${fmt(score)}점, 3년 백분위 ${fmt(p3)}) — 과거 3년 이 구간이던 ${fmt(zs.n || 0, 0)}일 뒤 석 달 S&amp;P 500은 평균 <b class="${cls(zs.mean)}">${pct(zs.mean)}</b>, 오른 비율 <b>${fmt(zs.win, 0)}%</b> · 꼭지 점수 ${fmt(tr.top_score)} ${esc(tr.top_band || '')}`;
  } catch (err) {}
  await need('wind.js?v=1');
  if (window.WIND) WIND.mount($('#wind-app')); else el.innerHTML = failBox('풍향계 화면을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.');
}
async function showChart(t) {
  await need('chart.js?v=1');
  if (window.BRIEF_CHART) window.BRIEF_CHART.show($('#v-chart'), t); else $('#v-chart').innerHTML = failBox('차트 화면을 불러오지 못했습니다.');
}
async function showModels(sub) {
  const etf = sub === 'etf';
  document.querySelectorAll('[data-m]').forEach(b => b.setAttribute('aria-pressed', (b.dataset.m === 'etf') === etf));
  $('#v-model').hidden = etf; $('#v-etf').hidden = !etf;
  await need('models.js?v=1');
  if (!window.BRIEF_MODELS) { $('#v-model').innerHTML = failBox('모델 화면을 불러오지 못했습니다.'); return; }
  if (etf) window.BRIEF_MODELS.etf(); else window.BRIEF_MODELS.model();
}
document.querySelectorAll('[data-m]').forEach(b => b.onclick = () => { location.hash = b.dataset.m === 'etf' ? 'models/etf' : 'models'; });

/* ---------- 탭과 주소: #front(기본) #brief #wind #chart[/티커] #models[/etf], 지난 판 #front/2026-12-08 ---------- */
function route() {
  pop.classList.remove('on');
  const [v0, a] = location.hash.replace(/^#/, '').split('/');
  const v = v0 === 'model' ? 'models' : v0 === 'etf' ? 'models' : v0;
  const view = VIEWS.includes(v) ? v : 'front';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === view));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
  const date = /^\d{4}-\d{2}-\d{2}$/.test(a || '') ? a : undefined;
  if (view === 'front') showFront(date);
  if (view === 'brief') showBrief(date);
  if (view === 'wind') showWind();
  if (view === 'chart') showChart(a ? decodeURIComponent(a) : '');
  if (view === 'models') showModels(v0 === 'etf' ? 'etf' : a);
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
addEventListener('hashchange', route);
let rt, lastW = innerWidth;
addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (Math.abs(innerWidth - lastW) < 40) return; lastW = innerWidth; if (window.rmChart && $('#v-models').classList.contains('on')) rmChart(); }, 250); });
loadIndex().then(() => archFill(D.cur)).catch(() => {});
route();
