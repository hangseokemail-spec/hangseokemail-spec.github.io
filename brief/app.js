/* 석스 브리프 화면(12/7, S1 1·2절 + 실행서 1절 판정 5·6·7 — 칸 이름은 S2·CONTRACT)
   처음엔 lib·app·판 JSON 하나만 받는다. Wind·Chart·Models는 탭을 처음 누를 때 스크립트와 자료를 받는다.
   숫자는 글 속 {{키}}를 판의 nums에서 꺼내 그린다(손으로 친 숫자 없음). 빈 칸은 숨긴다(안내 문구 없음). */
(() => {
const VIEWS = ['front', 'brief', 'wind', 'chart', 'models'];
const Q = new URLSearchParams(location.search);
const ED = '../core/brief/editions/';
const AXN = {ai: 'AI', semi: '반도체', cyber: '사이버'};
const RMK = ['Keel', 'Alpha', 'Spinnaker'];
const RMN = {Keel: {ko: '방어 · 용골', c: '#1f6f6a'}, Alpha: {ko: '중립 · 알파', c: '#9c7a2b'}, Spinnaker: {ko: '공격 · 스피네이커', c: '#7a4fb0'}};
const has = x => x != null && x !== '' && !(Array.isArray(x) && !x.length) && !(typeof x === 'object' && !Array.isArray(x) && !Object.keys(x).length);
const arr = x => Array.isArray(x) ? x : x == null ? [] : [x];
const hhmm = s => { if (!s) return ''; const m = String(s).match(/T?(\d{2}):(\d{2})/); return m ? `${m[1]}:${m[2]}` : ''; };

/* ---------- 늦은 탭: 처음 누를 때만 스크립트를 넣는다 ---------- */
const NEED = {};
const need = n => NEED[n] = NEED[n] || new Promise(ok => { const s = document.createElement('script'); s.src = `${n}.js?v=1`; s.onload = ok; s.onerror = ok; document.head.appendChild(s); });
window.BRIEF_NEED = need;

/* ---------- 판 목록·판 읽기 ---------- */
function idxNorm(x) {
  if (!x) return null;
  let list = x.issues || x.list || x.editions || x.items || (Array.isArray(x) ? x : []);
  list = list.map(r => typeof r === 'string' ? {edition: r} : {...r, edition: r.edition || r.ed || r.date || r.key}).filter(r => r.edition);
  list.sort((a, b) => a.edition < b.edition ? -1 : 1);
  return {latest: x.latest || (list.length ? list[list.length - 1].edition : null), list};
}
async function loadIdx() {
  if ('eidx' in D) return D.eidx;
  if (Q.get('sample')) return D.eidx = {latest: Q.get('sample'), list: [{edition: Q.get('sample')}], sample: true};
  return D.eidx = idxNorm(await get(ED + 'index.json').catch(() => null));
}
async function loadEd(date) {
  const idx = await loadIdx();
  if (!idx || !idx.latest) return null;
  const ed = date && idx.list.some(r => r.edition === date) ? date : idx.latest;
  D.eds = D.eds || {};
  if (!(ed in D.eds)) D.eds[ed] = await get(idx.sample ? `../core/brief/sample/${ed}.json` : `${ED}${ed}.json`).catch(() => null);
  return D.eds[ed];
}
const F_ = e => e.front || {};
const B_ = e => e.brief || {};
const edOf = e => e.edition || e.ed || F_(e).ed || '';
const noOf = e => e.no || F_(e).no || '';

/* ---------- 숫자: {{키}} → nums[키] (값·기준일·출처) ---------- */
// CONTRACT 2절: nums.nK = {v(fmt대로 반올림), unit(% bp $ 원 ''), asof, src, tok "series|measure|fmt"}
const FMT_D = {pct1: 1, pct2: 2, bp: 0, num0: 0, num1: 1, num2: 2, usd: 2, krw: 1, rate2: 2};
const SIGNED = new Set(['pct1', 'pct2', 'bp']);
const CHG = new Set(['d1', 'd5', 'd20', 'ytd', 'chg', 'rel']);
const tokPart = (n, i) => String((n && n.tok) || '').split('|')[i] || '';
const isChg = n => SIGNED.has(tokPart(n, 2)) || CHG.has(tokPart(n, 1)) || CHG.has(n.measure) || n.chg === true;
function numText(n) {
  if (!n) return '';
  if (n.text != null) return String(n.text);
  const v = n.v ?? n.value, u = n.unit ?? n.u ?? '';
  if (v == null || v === '') return '';
  if (typeof v !== 'number') return tokPart(n, 2) === 'date' && /^\d{4}-\d\d-\d\d$/.test(v) ? sdate(v) : String(v);
  const f = tokPart(n, 2), d = f in FMT_D ? FMT_D[f] : (String(v).split('.')[1] || '').length;
  const body = fmt(Math.abs(v), d), sign = isChg(n) ? (v > 0 ? '+' : v < 0 ? '−' : '') : (v < 0 ? '−' : '');
  if (u === '$') return `${sign}$${body}`;
  return sign + body + (u === '%' || u === 'bp' || u === '%p' ? u : u === '원' ? '원' : u ? ' ' + u : '');
}
function numCls(n) {
  if (!n) return '';
  const v = n.v ?? n.value;
  return isChg(n) && typeof v === 'number' ? cls(v) : '';
}
const numTip = n => n ? [n.asof || n.date ? `기준 ${n.asof || n.date}` : '', n.src || n.source || ''].filter(Boolean).join(' · ') : '';
function numSpan(N, k) {
  const n = N[k];
  if (!n) return '';  // nums에 없는 키는 그리지 않는다
  return `<span class="nv ${numCls(n)}" title="${esc(numTip(n))}">${esc(numText(n))}</span>`;
}
// 글: 먼저 이스케이프하고 {{키}}만 숫자로 바꾼다. 남은 ⟦…⟧ 토큰은 지운다(공개 판엔 남지 않음 — release가 막음)
function T(s, N) {
  if (!s) return '';
  return esc(s).replace(/\{\{\s*([\w.:\-|]+)\s*\}\}/g, (_, k) => numSpan(N || {}, k)).replace(/⟦[^⟧]*⟧/g, '');
}
const tokKey = t => { const m = String(t || '').match(/\{\{\s*([\w.:\-|]+)\s*\}\}/); return m ? m[1] : t; };

/* ---------- 머리줄: 판 표기·공개 시각·지난 호 ---------- */
function headLine(e) {
  const ed = edOf(e), dw = ed ? new Date(ed + 'T12:00:00').getDay() : -1;
  const pub = hhmm(e.published_at || e.publishedAt || e.released_at);
  const rv = arr(e.revisions), last = rv.length ? rv[rv.length - 1] : null;
  const bits = [noOf(e) ? `제${noOf(e)}호` : '', dw === 6 ? '토요판' : '', ed ? kdate(ed) : '', e.asof ? `미국 ${sdate(e.asof)} 종가까지` : '', pub ? `공개 ${pub}` : ''].filter(Boolean);
  $('#edl').innerHTML = esc(bits.join(' · ')) + (last ? ` <span class="rev" title="${esc(last.what || '')}">수정판 ${esc(hhmm(last.at) || last.at || '')}</span>` : '');
}
function archFill(cur) {
  const idx = D.eidx; if (!idx || idx.sample || idx.list.length < 2) return;
  $('#arch-l').hidden = false;
  $('#arch').innerHTML = idx.list.slice().reverse().map(r => `<option value="${esc(r.edition)}" ${r.edition === cur ? 'selected' : ''}>${r.no ? `제${r.no}호 · ` : ''}${wd(r.edition)}</option>`).join('');
}
$('#arch').onchange = ev => { const v = (location.hash.replace(/^#/, '').split('/')[0]) || 'front'; location.hash = (v === 'brief' ? 'brief/' : 'front/') + ev.target.value; scrollTo(0, 0); };

/* ---------- Front ---------- */
const wide = () => innerWidth > 900;
function chipsOf(h) {
  const ax = arr(h.axis).filter(Boolean).map(a => `<span class="chip ax">${esc(AXN[a] || a)}</span>`);
  if (h.off_axis || h.outside || h.window) ax.push(`<span class="chip win">창문${typeof h.window === 'string' ? ' · ' + esc(h.window) : ''}</span>`);
  return ax.join('');
}
function numRow(h, N) {
  const rows = arr(h.numrow || h.table).map(r => typeof r === 'string' ? {label: (N[r] || {}).label || r, tok: r} : r).filter(r => r && (r.tok || r.key));
  if (!rows.length) return '';
  return `<table class="nrow num"><tbody>${rows.map(r => { const k = tokKey(r.tok || r.key), n = N[k];
    return `<tr><th>${esc(r.label || (n || {}).label || '')}</th><td class="${numCls(n)}">${esc(numText(n))}</td><td class="m">${esc(n ? n.asof || n.date || '' : '')}</td><td class="m">${esc(n ? n.src || n.source || '' : '')}</td></tr>`; }).join('')}</tbody></table>`;
}
function srcLine(h) {
  const s = arr(h.src).map(x => typeof x === 'string' ? {name: x} : x).filter(x => x && x.name);
  const parts = s.map(x => (x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.name)}</a>` : esc(x.name)) + (x.grade ? ` <small>${esc(x.grade)}</small>` : ''));
  return parts.length ? `<p class="src">출처 ${parts.join(' · ')}</p>` : '';
}
function hotHtml(h, i, N) {
  const open = wide() || i < 3;
  return `<details class="hot" id="hot-${i + 1}" ${open ? 'open' : ''}>
    <summary class="hh"><span class="rk">${h.rank || i + 1}</span><h3>${esc(h.title)}</h3><span class="chips">${chipsOf(h)}</span></summary>
    <div class="hgrid">
      <div class="fact"><h4>사실</h4><div class="fl" data-g>${arr(h.fact || h.facts).filter(Boolean).map(x => `<p>${T(x, N)}</p>`).join('')}</div>${numRow(h, N)}${srcLine(h)}</div>
      ${has(h.meaning) ? `<div class="mean"><h4>이면의 의미</h4><p data-g>${T(h.meaning, N)}</p>${has(h.link) ? `<p class="lnk" data-g>${T(h.link, N)}</p>` : ''}</div>` : ''}
    </div>
    ${has(h.would_fail || h.wrong_if) ? `<p class="wrong"><b>틀리려면</b>${T(h.would_fail || h.wrong_if, N)}</p>` : ''}
  </details>`;
}
const VIEW = {up: ['▲', '상향', 'up'], down: ['▼', '하향', 'down'], keep: ['–', '유지', ''], hold: ['–', '유지', ''], new: ['●', '신규', ''], none: ['', '', '']};
function streetHtml(s, N) {
  const v = VIEW[s.view || s.move] || VIEW.none, r = s.report || {};
  const chg = s.tp_chg_pct ?? s.target_chg_pct ?? r.target_chg_pct;
  const diff = s.same_as_us === false || s.same_as_us === 'diff' || s.vs_us === 'diff';
  const title = s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title)}</a>` : esc(s.title || '');
  return `<article class="st ${diff ? 'vs' : ''}">
    <div class="sh"><b>${esc(s.broker || s.house || r.broker || '')}</b>${s.grade || r.grade ? `<span class="chip">${esc(s.grade || r.grade)}</span>` : ''}${diff ? '<span class="chip dif">우리와 다름</span>' : ''}</div>
    ${title ? `<h4>${title}</h4>` : ''}
    ${has(s.thesis) ? `<p data-g>${T(s.thesis, N)}</p>` : ''}
    ${v[1] ? `<div class="tp ${v[2]}">목표가 ${v[0]} ${v[1]}${chg != null && !isNaN(chg) ? ` <b class="num">${pct(+chg, 1)}</b>` : ''}</div>` : ''}
  </article>`;
}
const TAPE = {spx: 'S&P 500', ndx: '나스닥 100', sox: '필라델피아 반도체', us10y: '미 10년물', us2y: '미 2년물', vix: 'VIX', usdkrw: '원/달러', dxy: '달러 지수', wti: 'WTI', gold: '금', btc: '비트코인', kospi: '코스피'};
function tapeHtml(F, N) {
  // CONTRACT 4절: tape는 짧은 이름 → nums의 tape.<이름>.last·tape.<이름>.d1
  const t = arr(F.tape).filter(x => typeof x === 'string' && N[`tape.${x}.last`]);
  if (!t.length) return '';
  return `<div class="tape num">${t.map(x => { const a = N[`tape.${x}.last`], d = N[`tape.${x}.d1`];
    return `<span title="${esc(numTip(a))}"><small>${esc(TAPE[x] || x)}</small><b>${esc(numText(a))}</b>${d ? `<em class="${numCls(d)}">${esc(numText(d))}</em>` : ''}</span>`; }).join('')}</div>`;
}
function meaningHtml(M, N) {
  if (!has(M)) return '';
  const ax = M.axes || {};
  const cells = Array.isArray(ax) ? ax.map(a => [a.axis, a.text]) : Object.keys(AXN).filter(k => has(ax[k])).map(k => [k, ax[k]]);
  const fork = M.fork || {};
  return `<section class="meaning">
    <div class="kick">오늘의 의미</div>
    ${has(M.line || M.head) ? `<h1 class="head">${T(M.line || M.head, N)}</h1>` : ''}
    ${has(M.why) ? `<p class="lede" data-g>${T(M.why, N)}</p>` : ''}
    ${cells.length ? `<div class="axes3">${cells.map(([k, t]) => `<div><h4>${esc(AXN[k] || k)}</h4><p data-g>${T(t, N)}</p></div>`).join('')}</div>` : ''}
    ${has(fork.text) ? `<div class="fork"><b>내일 갈림길</b><p data-g>${T(fork.text, N)}</p></div>` : ''}
  </section>`;
}
function calHtml(F) {
  const c = arr(F.calendar).filter(x => x && (x.what || x.title));
  if (!c.length) return '';
  return `<h2 class="sec">일정</h2><ul class="cal">${c.map(x => `<li><span class="num">${esc(x.date ? sdate(x.date) : '')}${x.time ? ' ' + esc(x.time) : ''}</span>${esc(x.what || x.title)}</li>`).join('')}</ul>`;
}
async function showFront(date) {
  const el = $('#v-front');
  const e = await loadEd(date);
  if (!e) { el.innerHTML = ''; return; }
  D.cur = edOf(e); headLine(e); archFill(D.cur);
  const F = F_(e), N = e.nums || {};
  const hot = arr(F.hot || F.issues).filter(h => h && h.title);
  const st = arr(F.street).filter(s => s && (s.broker || s.house || s.title));
  const C = F.contra || {};
  el.innerHTML = `${tapeHtml(F, N)}
    ${meaningHtml(F.meaning, N)}
    ${hot.length ? `<h2 class="sec">핫이슈 <small>왼쪽은 사실, 오른쪽은 그 이면의 의미</small></h2><div class="hots">${hot.map((h, i) => hotHtml(h, i, N)).join('')}</div>` : ''}
    ${st.length ? `<h2 class="sec">증권가는 어떻게 보나</h2><div class="street">${st.map(s => streetHtml(s, N)).join('')}</div>` : ''}
    ${has(C.text) ? `<h2 class="sec">반대로 보면</h2><div class="contra"><p data-g>${T(C.text, N)}</p>${has(C.would_show) ? `<p class="ws"><b>맞으려면 보여야 할 것</b>${T(C.would_show, N)}</p>` : ''}</div>` : ''}
    ${calHtml(F)}`;
  gloss(el);
}

/* ---------- Brief: 국면 · 노출 모델 셋 · 반증 · 할 일 · 어제 성적 · 보유 잠금 칸 ---------- */
const num0 = v => v == null || v === '' || isNaN(v) ? null : +v;  // CONTRACT 5절: 노출은 0~100(%) 그대로
function expRow(k, x, N) {
  const rule = num0(x.rule), br = num0(x.brief), sib = arr(x.sib).map(num0).filter(v => v != null);
  const dev = x.dev_pp != null ? +x.dev_pp : rule != null && br != null ? br - rule : null;
  const L = v => `${Math.max(0, Math.min(100, v)).toFixed(2)}%`;
  const band = rule != null ? `<i class="band" style="left:${L(rule - 10)};width:${L(Math.min(100, rule + 10) - Math.max(0, rule - 10))}"></i>` : '';
  const sr = sib.length >= 2 ? `<i class="sib" style="left:${L(Math.min(...sib))};width:${L(Math.max(...sib) - Math.min(...sib))}" title="형제 규칙 범위"></i>` : '';
  const m = RMN[k] || {ko: '', c: '#5b6b75'};
  return `<div class="exp" style="--c:${m.c}">
    <div class="en"><b>${esc(k)}</b><small>${esc(m.ko)}</small></div>
    <div class="eb"><div class="track">${sr}${band}${rule != null ? `<i class="rule" style="left:${L(rule)}" title="규칙 ${fmt(rule, 0)}%"></i>` : ''}${br != null ? `<i class="ours" style="left:${L(br)}" title="브리프 ${fmt(br, 0)}%"></i>` : ''}</div>
      <div class="ticks"><span>0</span><span>50</span><span>100%</span></div></div>
    <div class="ev num">${rule != null ? `규칙 ${fmt(rule, 0)}%` : ''}${br != null ? ` → <b>브리프 ${fmt(br, 0)}%</b>` : ''}${dev != null ? ` <span class="${cls(dev)}">${dev > 0 ? '+' : dev < 0 ? '−' : '±'}${fmt(Math.abs(dev), 0)}%p</span>` : ''}</div>
    ${has(x.why) ? `<p class="ew" data-g>${T(x.why, N)}</p>` : ''}
  </div>`;
}
const OPW = {'>': '보다 크면', '>=': '이상이면', '<': '보다 작으면', '<=': '이하면'};
function predLine(p, N) {
  const c = p.check || {};
  const bits = [p.horizon ? {'1d': '하루', '1w': '1주', '4w': '4주', '13w': '13주'}[p.horizon] || p.horizon : '', c.by ? `${sdate(c.by)}에 채점` : '', p.confidence != null ? `확신 ${fmt(p.confidence * (p.confidence <= 1 ? 100 : 1), 0)}` : ''].filter(Boolean);
  return `<li>${T(p.claim || p.text || '', N)}${bits.length ? `<span class="m num">${esc(bits.join(' · '))}</span>` : ''}</li>`;
}
function yHtml(y, N) {
  if (!has(y)) return '';
  const items = arr(y.items || y.rows).filter(Boolean);
  const head = y.n ? `<b class="num">${fmt(y.hit || 0, 0)} / ${fmt(y.n, 0)}</b> 맞음` : '';
  if (!head && !has(y.text) && !items.length) return '';
  return `<h2 class="sec">어제 판단 성적</h2><div class="yday">${head || has(y.text) ? `<p>${head}${head && has(y.text) ? ' · ' : ''}${T(y.text, N)}</p>` : ''}
    ${items.length ? `<ul>${items.map(r => `<li class="${r.hit === true || r.result === 'hit' ? 'ok' : r.hit === false || r.result === 'miss' ? 'no' : ''}">${T(r.claim || r.text || '', N)}</li>`).join('')}</ul>` : ''}</div>`;
}
const REG_SEGS = Object.assign([{to: .2, color: '#3d4f5c'}, {to: .4, color: '#7a8992'}, {to: .6, color: '#cbd5d9'}, {to: .8, color: '#c9a85a'}, {to: 1, color: '#9c7a2b'}], {ends: ['0', '100']});
async function showBrief(date) {
  const el = $('#v-brief');
  const e = await loadEd(date);
  if (!e) { el.innerHTML = ''; return; }
  D.cur = edOf(e); headLine(e); archFill(D.cur);
  const B = B_(e), R = B.regime || {}, X = B.exposure || {}, N = e.nums || {};
  const si = STANCE.indexOf(R.name);
  const dl = si >= 0 ? dial(STANCE_SEGS, (si + .5) / 5, true) : R.pctile != null ? dial(REG_SEGS, Math.max(0, Math.min(100, +R.pctile)) / 100) : '';
  const preds = arr(B.preds).filter(p => p && (p.claim || p.text));
  const todo = arr(B.todo).filter(Boolean);
  const tag = B.judgment_missing ? '판단 빠짐' : B.by && B.by !== '의장' ? B.by : '';
  el.innerHTML = `
    ${has(R.name) ? `<section class="regime">${dl ? `<div class="dialw">${dl}</div>` : '<div></div>'}
      <div><div class="kick">오늘의 국면${tag ? ` <span class="chip">${esc(tag)}</span>` : ''}</div><h1 class="head">${esc(R.name)}${R.pctile != null ? ` <small class="num">백분위 ${fmt(R.pctile, 0)}</small>` : ''}</h1>${has(R.why) ? `<p class="lede" data-g>${T(R.why, N)}</p>` : ''}</div></section>` : ''}
    ${RMK.some(k => X[k]) ? `<h2 class="sec">노출 <small>모델마다 규칙값에서 브리프 판단으로 · 띠는 규칙 ±10%p</small></h2><div class="exps">${RMK.filter(k => X[k]).map(k => expRow(k, X[k], N)).join('')}</div>` : ''}
    ${preds.length ? `<h2 class="sec">틀렸다고 볼 조건 <small>예측으로 등록해 기한에 코드가 채점한다</small></h2><ul class="fals" data-g>${preds.map(p => predLine(p, N)).join('')}</ul>` : ''}
    ${todo.length ? `<h2 class="sec">할 일</h2><ul class="todo" data-g>${todo.map(t => `<li>${T(typeof t === 'string' ? t : t.text || '', N)}</li>`).join('')}</ul>` : ''}
    ${yHtml(B.yesterday, N)}
    <div id="vault"></div>`;
  gloss(el);
  if (B.lock) vault(e);
}

/* ---------- 보유 잠금 칸(단골집 방식: PBKDF2 → AES-GCM). 암호문 파일이 없으면 칸째 숨김 ---------- */
const b64 = s => { const bin = atob(s); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; };
async function openVault(v, pass) {
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pass.normalize('NFC')), 'PBKDF2', false, ['deriveKey']);
  const key = await crypto.subtle.deriveKey({name: 'PBKDF2', salt: b64(v.salt), iterations: v.iter, hash: 'SHA-256'}, base, {name: 'AES-GCM', length: 256}, false, ['decrypt']);
  const pt = await crypto.subtle.decrypt({name: 'AES-GCM', iv: b64(v.iv)}, key, b64(v.ct));
  return JSON.parse(new TextDecoder().decode(pt));
}
function vaultBody(x) {
  if (typeof x === 'string') return `<p>${esc(x)}</p>`;
  if (Array.isArray(x)) return `<ul>${x.map(r => `<li>${typeof r === 'object' ? esc(Object.values(r).join(' · ')) : esc(r)}</li>`).join('')}</ul>`;
  return Object.entries(x || {}).map(([k, v]) => `<h4>${esc(k)}</h4>${vaultBody(v)}`).join('');
}
async function vault(e) {
  const box = $('#vault'); if (!box) return;
  const v = await get(`../core/brief/vault/${edOf(e)}.json`).catch(() => null);
  if (!v || !v.ct) return;
  const draw = x => { box.innerHTML = `<h2 class="sec">보유 대응</h2><div class="vbody">${vaultBody(x)}</div>`; };
  const ss = (() => { try { return sessionStorage.getItem('brief-lock'); } catch (err) { return null; } })();
  if (ss) { try { draw(await openVault(v, ss)); return; } catch (err) {} }
  box.innerHTML = `<h2 class="sec">보유 대응</h2><form class="vform"><input type="password" autocomplete="current-password" aria-label="열쇠"><button type="submit">열기</button></form>`;
  box.querySelector('form').onsubmit = async ev => {
    ev.preventDefault(); const p = box.querySelector('input').value; if (!p) return;
    try { const x = await openVault(v, p); try { sessionStorage.setItem('brief-lock', p); } catch (err) {} draw(x); }
    catch (err) { box.querySelector('input').value = ''; box.querySelector('input').classList.add('bad'); }
  };
}

/* ---------- Wind (desk showWind 그대로 — 풍향계 원본 코드를 밝은 색으로) ---------- */
async function showWind() {
  const el = $('#v-wind');
  if (el.dataset.done) return;
  el.dataset.done = 1;
  el.innerHTML = `<p class="dateline"><b>증시 풍향계</b> · 숫자와 차트만 싣고, 오늘 어떻게 할지는 <a href="#brief">Brief</a>가 말한다</p><div id="wind-app"></div>`;
  try {
    const [w, t] = await Promise.all([get('/seoks/data/wind.json'), get('/chart/data/market_turn.json').catch(() => null)]);
    const last = a => Array.isArray(a) ? a[a.length - 1] : a;
    const score = last(w.w), p3 = last(w.pct3y), Z = w.zones || [];
    const zone = Z.filter(z => score >= z.from).pop() || {}, st = ((w.stats || {}).spx || {})['60'] || {}, zs = st[zone.name] || {};
    const tr = (t && t.turn) || {};
    window.WIND_FACT = `지금 <b>${esc(zone.name || '')}</b> 구간(${fmt(score)}점, 3년 백분위 ${fmt(p3)}) — 과거 3년 이 구간이던 ${fmt(zs.n || 0, 0)}일 뒤 석 달 S&amp;P 500은 평균 <b class="${cls(zs.mean)}">${pct(zs.mean)}</b>, 오른 비율 <b>${fmt(zs.win, 0)}%</b> · 꼭지 점수 ${fmt(tr.top_score)} ${esc(tr.top_band || '')}`;
  } catch (err) {}
  await need('wind');
  if (window.WIND) WIND.mount($('#wind-app'));
}

/* ---------- 탭과 주소: #front(기본) #brief #wind #chart[/티커] #models[/etf], 지난 판 #front/2026-12-08 ---------- */
function route() {
  pop.classList.remove('on');
  const [v, a] = location.hash.replace(/^#/, '').split('/');
  const view = VIEWS.includes(v) ? v : 'front';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === view));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
  if (view === 'front') showFront(a);
  if (view === 'brief') showBrief(a);
  if (view === 'wind') showWind();
  if (view === 'chart') need('chart').then(() => window.CHART && CHART.show(a));
  if (view === 'models') need('models').then(() => window.MODELS && MODELS.show(a));
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
addEventListener('hashchange', route);
let rt, wasWide = wide();
addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { if (wide() === wasWide) return; wasWide = wide(); if ($('#v-front').classList.contains('on')) route(); }, 250); });
route();
})();
