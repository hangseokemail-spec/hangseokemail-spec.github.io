{
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)], main = $('#main'), dlg = $('#dlg');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const keep = {get(k, d) { try { return JSON.parse(localStorage.getItem('diary.' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('diary.' + k, JSON.stringify(v)) } catch {} }};
const SIDE = {buy: '샀어요', sell: '팔았어요', skip: '안 샀어요', keep: '안 팔았어요'};
const TAG = {earn: '실적', value: '값', chart: '차트', macro: '시장', news: '소식', size: '비중', gut: '느낌', heard: '남의 말'};
const WORD = {buy: '사세요', wait: '기다리세요', avoid: '사지 마세요', hold: '들고 가세요', trim: '줄이세요', sell: '파세요'};
const APPS = [['total', '종합'], ['fund', '펀더멘털'], ['chart', '차트'], ['macro', '매크로']];
const DEMO = new URLSearchParams(location.search).has('demo'), wide = matchMedia('(min-width:900px)');
const pp = v => (v > 0 ? '+' : v < 0 ? '−' : '') + (Math.abs(v) * 100).toFixed(1) + '%p';
const kst = s => new Date(Date.parse(s) + 324e5), day = s => { const d = s.length > 10 ? kst(s) : new Date(s + 'T00:00Z'); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일` };
let V, U = [], names = new Map(), sel = null, H = '20', list = false;

const toast = t => { const e = $('#toast'); e.textContent = t; e.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => e.classList.remove('on'), 3200) };
const fit = el => window.TextFit?.run?.(el);

/* ── 서버 ── */
class Locked extends Error {}
const call = async (url, body) => {
  const r = await fetch(url, body ? {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify(body)} : {cache: 'no-store'});
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) throw new Locked(j.error);
  if (!r.ok) throw Object.assign(new Error(j.error || '서버가 답하지 않습니다'), {said: r.status === 400});
  return j;
};
const send = async body => { if (DEMO) { toast('표본에서는 저장하지 않습니다'); return false } V = (await call('/api/wealth/book', {op: 'diary', ...body})).diary; return true };
const flush = async () => {                                 // 신호가 없을 때 적은 것. 이름표가 같아 두 번 가도 한 번만 남는다
  for (const b of keep.get('out', [])) {
    try { await send(b) } catch (e) { if (e instanceof Locked || !e.said) return; toast(`적지 못했습니다. ${e.message}`) }
    keep.set('out', keep.get('out', []).filter(x => x.id !== b.id));
  }
};

/* ── 한 줄 읽기: 규칙은 서버가 준 것을 그대로 쓴다(core/wealth/diary.py) ── */
const rx = (s, f = '') => new RegExp(s, f);
const readSide = t => rx(V.rx.ask).test(t) && !/[살팔]까 ?하다/.test(t) ? null : /팔까 ?하다/.test(t) ? 'keep' : (V.rx.side.find(([, s]) => rx(s).test(t)) || [])[0] || null;
const readTags = t => Object.keys(V.rx.tag).filter(k => rx(V.rx.tag[k], 'i').test(t));
const readStop = t => (t.match(rx(V.rx.stop)) || [''])[0].trim();
const flat = s => String(s).toLowerCase().replace(/\s+/g, '');
const readTicker = t => {                                   // 가장 먼저 나온 종목. 까닭에 나온 다른 회사는 뒤에 온다
  const low = ' ' + t.toLowerCase() + ' '; let best = null;
  for (const u of U) for (const n of u.keys) {
    let i = low.indexOf(n); if (i < 1) continue;
    const a = low[i - 1], z = low.slice(i + n.length), latin = /^[a-z.\-]+$/.test(n);
    if (/[가-힣a-z0-9]/.test(a) || !(latin ? /^[^a-z0-9]/ : /^(?:은|는|이|가|을|를|도|만|주식|주)?[^가-힣a-z0-9]/).test(z)) continue;
    if (latin && n.length < 3 && !t.includes(n.toUpperCase())) continue;
    if (!best || i < best.i || (i === best.i && n.length > best.n)) best = {i, n: n.length, u};
  }
  return best?.u || null;
};
const search = s => { s = flat(s); if (!s) return []; const rank = u => { const t = u.t.toLowerCase(), n = flat(u.n); return t === s || n === s ? 0 : n.startsWith(s) ? 1 : t.startsWith(s) ? 2 : u.keys.some(k => flat(k).includes(s)) ? 3 : 9 }; return U.map(u => [rank(u), u]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0] || a[1].n.length - b[1].n.length).slice(0, 5).map(x => x[1]) };
const loadNames = async () => {
  if (V.names) U = Object.entries(V.names).map(([t, n]) => ({t, n, keys: [n.toLowerCase(), t.toLowerCase()]}));
  else try { U = (await (await fetch('/stock/data/universe.json')).json()).items.filter(x => x.t === 'stock' || x.t === 'etf').map(x => ({t: x.y, n: x.n, keys: [x.n, x.y, ...(x.al || [])].map(k => k.toLowerCase()).filter(k => k.length > 1)})) } catch { U = [] }
  names = new Map(U.map(u => [u.t, u.n]));
};
const nameOf = t => names.get(t) || t;

/* ── 쪽 넘김 ── */
let eye;
const pages = (box, items, h) => {
  let p = 0, was = ''; eye?.disconnect();
  const lay = () => {
    const room = box.clientHeight, per = Math.max(1, Math.floor(room / h)) >= items.length ? items.length || 1 : Math.max(1, Math.floor((room - 52) / h)), n = Math.max(1, Math.ceil(items.length / per)); p = Math.min(p, n - 1);
    const key = [per, p].join(); if (key === was) return; was = key;
    box.innerHTML = `<div style="display:grid;grid-auto-rows:${h}px">${items.slice(p * per, (p + 1) * per).join('')}</div>${n > 1 ? `<div class="pn"><button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span aria-live="polite">${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button></div>` : ''}`;
    $$('.pn button', box).forEach(b => b.onclick = () => { p += +b.dataset.g; lay() });
    $$('[data-id]', box).forEach(b => b.onclick = () => openOne(b.dataset.id));
  };
  eye = new ResizeObserver(lay); eye.observe(box);
};

/* ── 적기 ── */
const fresh = () => ({line: '', u: null, side: null, tags: null, stop: '', on: '', ref: null, id: null});
let D = (!DEMO && keep.get('draft', null)) || fresh(), own = {};       // own: 손으로 고른 칸은 글이 바뀌어도 그대로 둔다
const status = n => {
  const s = n.s || {}, r = s['60'] || s['20'];
  if (r) return `<b>${pp(r.ex)}</b>${s['60'] ? 60 : 20}일 뒤`;
  if (s.why) return '채점 못 함';
  const k = s.days || 0; return `${k ? `${k}일째` : '채점 전'}<u><i style="width:${k * 5}%"></i></u>`;
};
const row = n => `<button type="button" class="row" data-id="${n.id}"><span class="sd ${n.side}">${SIDE[n.side]}</span><span><span class="nm">${esc(n.name)}<small>${day(n.on || n.at)}</small></span><span class="ln">${esc(n.line || '까닭 없음')}</span></span><span class="st">${status(n)}</span></button>`;
const drawWrite = () => {
  main.innerHTML = `<div class="two write ${list ? 'list' : ''}"><section class="side">${demoBar()}<form class="pen">
    <textarea id="line" maxlength="400" aria-label="무엇을 왜 했는지 한 줄" placeholder="엔비디아 샀어, 실적이 좋아서"></textarea>
    <div class="f"><label for="tk">종목</label><div class="pick"><input id="tk" autocomplete="off" spellcheck="false" placeholder="이름이나 티커" role="combobox" aria-expanded="false" aria-controls="hits"><ul id="hits" role="listbox" hidden></ul></div></div>
    <div class="f"><b>한 일</b><div class="seg">${Object.entries(SIDE).map(([k, l]) => `<button type="button" class="${k}" data-side="${k}">${l}</button>`).join('')}</div></div>
    <div class="f"><b>까닭</b><div class="chips">${Object.entries(TAG).map(([k, l]) => `<button type="button" data-tag="${k}">${l}</button>`).join('')}</div></div>
    <div class="f"><label for="stop">조건</label><input id="stop" class="t" maxlength="160" autocomplete="off" placeholder="틀렸다고 볼 조건. 예: 매출이 꺾이면 판다"></div>
    <div class="f"><b>언제</b><div class="when chips"><button type="button" data-on="">지금</button><button type="button" data-on="last">지난 장</button><input type="date" id="on" aria-label="날짜 고르기"></div></div>
    <button class="go" type="submit">적기</button><div class="phone"><button type="button" id="toList">적어 둔 판단 ${V.notes.length}건${V.fills.length ? `, 까닭 없는 거래 ${V.fills.length}건` : ''}</button></div></form></section>
  <section class="body"><div class="phone" style="margin-bottom:12px"><button type="button" id="toPen">새로 적기</button></div>
    ${V.fills.length ? `<div class="wait"><h2>까닭을 기다리는 거래 ${V.fills.length}건</h2><ul>${V.fills.slice(0, wide.matches ? 4 : 2).map((f, i) => `<li class="${f.side}"><button type="button" data-fill="${i}"><b>${esc(nameOf(f.ticker))}</b><small>${day(f.on)}에 ${SIDE[f.side]}</small></button><button type="button" class="x" data-pass="${i}" aria-label="${esc(nameOf(f.ticker))} 거래는 적지 않기">×</button></li>`).join('')}</ul></div>` : ''}
    <div class="log"><h2>적어 둔 판단 ${V.notes.length}건</h2><div class="fill">${V.notes.length ? '' : `<p class="none"><b>첫 판단을 기다립니다</b>사고판 것도, 참고 넘긴 것도 한 줄이면 됩니다. 20거래일이 지나면 채점합니다. <a href="?demo#grade">쌓이면 이렇게 보입니다</a></p>`}</div></div></section></div>`;
  if (V.notes.length) pages($('.fill'), V.notes.map(row), wide.matches ? 76 : 66);
  const L = $('#line'), T = $('#tk'), S = $('#stop'), O = $('#on'), hits = $('#hits'); let found = [], at = 0;
  const t0 = new Date(Date.now() + 324e5); O.max = t0.toISOString().slice(0, 10); O.min = new Date(t0 - 30 * 864e5).toISOString().slice(0, 10);
  L.value = D.line; S.value = D.stop;
  const paint = () => {
    if (document.activeElement !== T) T.value = D.u ? `${D.u.n}  ${D.u.t}` : '';
    if (document.activeElement !== S) S.value = D.stop;
    $$('[data-side]').forEach(b => b.setAttribute('aria-pressed', b.dataset.side === D.side));
    $$('[data-tag]').forEach(b => b.setAttribute('aria-pressed', (D.tags || []).includes(b.dataset.tag)));
    $$('[data-on]').forEach(b => b.setAttribute('aria-pressed', b.dataset.on === D.on)); O.value = /^\d/.test(D.on) ? D.on : '';
    const g = $('.go'), no = !D.u ? '종목을 알려 주세요' : !D.side ? '한 일을 골라 주세요' : ''; g.disabled = !!no; g.textContent = no || (D.id ? '고쳐 적기' : '적기');
    if (!DEMO) keep.set('draft', D);
  };
  L.oninput = () => { D.line = L.value; const t = D.line; if (!own.u) D.u = readTicker(t); if (!own.side) D.side = readSide(t); if (!own.tags) D.tags = readTags(t); if (!own.stop) D.stop = readStop(t); paint() };
  L.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); if (!$('.go').disabled) $('.pen').requestSubmit() } };
  const drop = () => { hits.hidden = !found.length; T.setAttribute('aria-expanded', !hits.hidden); hits.innerHTML = found.map((u, i) => `<li role="option" data-i="${i}" aria-selected="${i === at}"><b>${esc(u.n)}</b><span>${esc(u.t)}</span></li>`).join('') };
  const choose = u => { D.u = u; own.u = true; found = []; drop(); T.blur(); paint() };
  T.onfocus = () => T.select(); T.oninput = () => { found = search(T.value); at = 0; if (!found.length && /^[A-Za-z][A-Za-z.\-]{0,6}$/.test(T.value.trim())) { const t = T.value.trim().toUpperCase(); found = [{t, n: t, keys: []}] } drop() };
  T.onkeydown = e => { if (/^Arrow(Up|Down)$/.test(e.key) && found.length) { e.preventDefault(); at = (at + (e.key === 'ArrowDown' ? 1 : -1) + found.length) % found.length; drop() } if (e.key === 'Enter') { e.preventDefault(); if (found[at]) choose(found[at]) } };
  T.onblur = () => setTimeout(() => { found = []; if (hits.isConnected) { drop(); paint() } }, 150);
  hits.onpointerdown = e => { const li = e.target.closest('li'); if (li) { e.preventDefault(); choose(found[li.dataset.i]) } };
  S.oninput = () => { D.stop = S.value; own.stop = true; paint() };
  $$('[data-side]').forEach(b => b.onclick = () => { D.side = b.dataset.side; own.side = true; paint() });
  $$('[data-tag]').forEach(b => b.onclick = () => { const k = b.dataset.tag, a = D.tags || []; D.tags = a.includes(k) ? a.filter(x => x !== k) : [...a, k]; own.tags = true; paint() });
  $$('[data-on]').forEach(b => b.onclick = () => { D.on = b.dataset.on; paint() }); O.onchange = () => { D.on = O.value; paint() };
  $$('[data-fill]').forEach(b => b.onclick = () => { const f = V.fills[b.dataset.fill]; D = {...fresh(), u: {t: f.ticker, n: nameOf(f.ticker)}, side: f.side, on: f.on, ref: f.ref}; own = {u: true, side: true}; list = false; drawWrite(); $('#line').placeholder = '왜 그렇게 했나요?'; $('#line').focus() });
  $$('[data-pass]').forEach(b => b.onclick = async () => { try { if (await send({act: 'pass', ref: V.fills[b.dataset.pass].ref})) drawWrite() } catch (e) { fail(e) } });
  $('#toList').onclick = () => { list = true; drawWrite() }; $('#toPen').onclick = () => { list = false; drawWrite(); $('#line').focus() };
  $('.pen').onsubmit = async e => {
    e.preventDefault(); $('.go').disabled = true;
    const b = {act: D.id ? 'edit' : 'add', id: D.id || [...crypto.getRandomValues(new Uint8Array(8))].map(x => x.toString(16).padStart(2, '0')).join(''), side: D.side, ticker: D.u.t, name: D.u.n, line: D.line, tags: D.tags || [], stop: D.stop, on: D.on || undefined, ref: D.ref || undefined}, who = D.u.n;
    try { if (!await send(b)) return paint() }
    catch (x) { if (x instanceof Locked || x.said) { fail(x); return paint() } if (D.id) { toast('신호가 없어 고치지 못했습니다'); return paint() } keep.set('out', [...keep.get('out', []), b]); toast('신호가 없어 이 기기에 두었습니다. 연결되면 보냅니다'); D = fresh(); own = {}; return drawWrite() }
    D = fresh(); own = {}; keep.set('draft', D); drawWrite(); toast(`${who}, 적었습니다`);
  };
  if (D.id || D.ref) own = {u: true, side: true, ...own};
  paint();
};

/* ── 한 건 ── */
const verdict = n => {
  const s = n.s || {}, r = s[H] || s['20'];
  if (!r) return s.why || (s.days ? `${s.days}거래일이 지났습니다. ${20 - s.days}거래일 뒤에 처음 채점합니다.` : '다음 장이 끝난 값부터 셉니다. 20거래일 뒤에 처음 채점합니다.');
  if (Math.abs(r.z) < 1) return '결과가 이 종목이 흔히 움직이는 폭 안입니다. 잘했는지 못했는지 운과 가릴 수 없습니다.';
  return n.good ? r.z > 0 ? '갖춘 판단이었고 결과도 좋았습니다.' : '판단은 갖췄는데 결과가 나빴습니다. 운이 나빴을 수 있으니 이 한 번으로 방식을 바꾸지는 마세요.'
    : r.z > 0 ? '결과는 좋았지만 판단은 덜 갖춰졌습니다. 운이 도왔을 수 있습니다.' : '판단도 덜 갖춰졌고 결과도 나빴습니다. 배울 것이 가장 많은 기록입니다.';
};
const bar = (s, h) => {
  const r = s[h]; if (!r) return `<li><span>${h}거래일</span><span class="soft">${s.now != null ? `${s.days}일째 ${pp(s.now)}` : '아직'}</span><b class="soft">–</b></li>`;
  const m = Math.max(2.4, Math.abs(r.z) * 1.12), x = z => 50 + z / m * 50;
  return `<li><span>${h}거래일</span><span class="rule" role="img" aria-label="흔한 폭 ${pp(r.width).slice(1)}, 결과 ${pp(r.ex)}"><i style="left:${x(-1)}%;width:${x(1) - x(-1)}%"></i><u style="left:50%"></u><s style="left:${x(r.z)}%"></s></span><b>${pp(r.ex)}</b></li>`;
};
const one = n => `<div class="one"><div class="top"><span class="sd ${n.side}">${SIDE[n.side]}</span><h2>${esc(n.name)}</h2><span class="day">${day(n.on || n.at)}</span></div>
  <div><p class="quote">${esc(n.line || '까닭을 적지 않았습니다.')}</p>${n.stop && !n.line.includes(n.stop) ? `<p class="cond">조건: ${esc(n.stop)}</p>` : ''}</div>
  <p class="verd">${esc(verdict(n))}</p>
  <div><ul class="res">${bar(n.s || {}, '20')}${bar(n.s || {}, '60')}</ul>${n.s?.['20'] ? `<p class="soft" style="margin-top:12px;font-size:14.5px">시장과의 차이입니다. ${n.side === 'sell' || n.side === 'skip' ? '이 종목이 시장보다 못했으면 플러스입니다. ' : ''}칠한 곳은 이 종목이 같은 기간에 흔히 벌어지는 폭입니다.</p>` : ''}</div>
  <div class="pair"><div><h3>적을 때 갖춘 것</h3><ul>${n.checks.map(c => `<li class="${c.ok === false ? 'no' : ''}"><span>${c.t}</span><b>${c.ok == null ? '확인 전' : c.ok ? '갖춤' : '빠짐'}</b></li>`).join('')}</ul></div>
  <div><h3>그때 앱의 답</h3><ul class="apps">${APPS.map(([k, l]) => `<li><span>${l}</span><b>${n.snap?.[k] ? WORD[n.snap[k].a] : '답 없음'}</b></li>`).join('')}</ul></div></div>
  <div class="act">${n.open ? '<button type="button" data-do="edit">고치기</button>' : ''}<button type="button" data-do="del">지우기</button></div></div>`;
const wire = (root, n) => $$('[data-do]', root).forEach(b => b.onclick = async () => {
  if (b.dataset.do === 'edit') { D = {...fresh(), id: n.id, line: n.line, u: {t: n.ticker, n: n.name}, side: n.side, tags: n.tags, stop: n.stop, on: n.on || ''}; own = {u: true, side: true, tags: true, stop: true}; dlg.close(); list = false; if (location.hash === '#write' || !location.hash) drawWrite(); else location.hash = 'write'; return }
  if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = '한 번 더 누르면 지웁니다'; return }
  try { if (await send({act: 'del', id: n.id})) { dlg.close(); sel = null; draw(); toast('지웠습니다') } } catch (e) { fail(e) }
});
const show = html => { dlg.innerHTML = html + '<button type="button" class="close">닫기</button>'; $('.close', dlg).onclick = () => dlg.close(); if (!dlg.open) dlg.showModal(); dlg.scrollTop = 0; fit(dlg) };
const openOne = id => { const n = V.notes.find(n => n.id === id); show(one(n)); wire(dlg, n) };
dlg.onclick = e => { if (e.target === dlg) dlg.close() };

/* ── 채점 ── */
const drawGrade = () => {
  const done = V.notes.filter(n => n.s?.[H]);
  if (!done.length) {
    const next = V.notes.map(n => n.s?.days || 0).sort((a, b) => b - a)[0];
    main.innerHTML = `<div class="two one-col" style="grid-template-columns:1fr">${`<p class="none"><b>아직 ${H}거래일이 지난 판단이 없습니다</b>${V.notes.length && H === '20' ? `가장 오래된 기록이 ${next || 0}일째입니다. ` : ''}${H === '60' ? '<a href="#grade" id="b20">20거래일 채점 보기</a>' : '<a href="?demo#grade">쌓이면 이렇게 보입니다</a>'}</p>`}</div>`;
    $('#b20')?.addEventListener('click', e => { e.preventDefault(); H = '20'; drawGrade() }); return;
  }
  if (!done.some(n => n.id === sel)) sel = done[0].id;
  const c = (g, f) => done.filter(n => n.good === g && f(n.s[H].z)).length, part = g => `<div><b>${g ? '갖춘 판단' : '덜 갖춘 판단'} ${done.filter(n => n.good === g).length}건</b><ul>${[['좋음', z => z >= 1], ['가릴 수 없음', z => Math.abs(z) < 1], ['나쁨', z => z <= -1]].map(([t, f]) => `<li>${t} <strong>${c(g, f)}</strong></li>`).join('')}</ul></div>`;
  main.innerHTML = `<div class="two grade"><section class="side">${demoBar()}<div class="head"><h2>판단과 결과를 나눠 봅니다</h2><div class="tog" role="group" aria-label="기간">${['20', '60'].map(h => `<button type="button" data-h="${h}" aria-pressed="${h === H}">${h}거래일 뒤</button>`).join('')}</div></div><div class="plot"></div><div class="cnt">${part(false)}${part(true)}</div></section><section class="body"></section></div>`;
  $$('[data-h]').forEach(b => b.onclick = () => { H = b.dataset.h; drawGrade() });
  const box = $('.plot'), pane = $('.body');
  const pickOne = (id, tap) => { sel = id; $$('.dot', box).forEach(d => d.setAttribute('aria-pressed', d.dataset.id === id)); if (wide.matches) { const n = V.notes.find(n => n.id === id); pane.innerHTML = one(n); wire(pane, n); fit(pane) } else if (tap) openOne(id) };
  const lay = () => {
    const w = box.clientWidth, h = box.clientHeight, mid = h / 2, top = 30, M = 3, y = z => mid - Math.max(-M, Math.min(M, z)) / M * (mid - top - 6), taken = [], R = 7;
    const dots = done.map(n => { const cx0 = n.good ? w * .75 : w * .25, cy = y(n.s[H].z); let cx = cx0; for (let i = 1; taken.some(([a, b]) => Math.hypot(a - cx, b - cy) < R * 2 + 1) && i < 60; i++) cx = cx0 + (i % 2 ? 1 : -1) * Math.ceil(i / 2) * (R + 1); taken.push([cx, cy]); return `<g class="dot ${Math.abs(n.s[H].z) < 1 ? 'dim' : ''}" data-id="${n.id}" role="button" tabindex="0" aria-pressed="${n.id === sel}" aria-label="${esc(n.name)} ${SIDE[n.side]} ${pp(n.s[H].ex)}"><circle cx="${cx}" cy="${cy}" r="16" fill="transparent"/><circle cx="${cx}" cy="${cy}" r="${R}"/></g>` }).join('');
    box.innerHTML = `<svg viewBox="0 0 ${w} ${h}"><rect class="band" x="0" width="${w}" y="${y(1)}" height="${y(-1) - y(1)}" rx="10"/><line class="ax" x1="${w / 2}" x2="${w / 2}" y1="0" y2="${h}"/><text class="q" x="0" y="15">운이 도왔을 수 있음</text><text class="q" x="${w}" y="15" text-anchor="end">잘 짚음</text><text class="q" x="0" y="${h - 4}">배울 것이 많음</text><text class="q" x="${w}" y="${h - 4}" text-anchor="end">운이 나빴을 수 있음</text><text x="10" y="${y(1) + 21}">${w < 500 ? '운의 폭' : '운과 가릴 수 없는 폭'}</text>${dots}</svg>`;
    $$('.dot', box).forEach(d => { d.onclick = () => pickOne(d.dataset.id, true); d.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pickOne(d.dataset.id, true) } } });
  };
  eye?.disconnect(); eye = new ResizeObserver(lay); eye.observe(box); pickOne(sel);
};

/* ── 습관 ── */
const drawHabit = () => {
  const known = V.habits.filter(h => h.say).length, ready = V.habits.filter(h => h.lo != null).length;
  const top = Math.max(.02, ...V.habits.filter(h => h.lo != null).flatMap(h => [-h.lo, h.hi])) * 1.12, x = v => 50 + v / top * 50;      // 여섯 줄이 같은 눈금을 쓴다
  const cell = h => {
    const more = Math.max(0, h.need - h.n), wk = Math.max(0, h.need_weeks - h.weeks), on = h.lo != null;
    const say = h.say ? h.say + '.' : on ? '아직 습관이라고 할 만큼 뚜렷하지 않습니다.' : more ? `${h.pair ? '적은 쪽과 안 적은 쪽 저마다 ' : ''}${more}건 더 모이면 말씀드립니다.` : `${wk}주 더 지나면 말씀드립니다.`;
    return `<li class="${h.say ? 'on' : ''}"><div><h2>${h.ask}</h2><p class="say">${say}</p></div>${on
      ? `<span class="iv" role="img" aria-label="있을 법한 범위 ${pp(h.lo)}에서 ${pp(h.hi)}"><i style="left:${x(h.lo)}%;width:${x(h.hi) - x(h.lo)}%"></i><s style="left:${x(h.mean)}%"></s></span><p class="big">${pp(h.mean)}<small>${h.n}건</small></p>`
      : `<span class="pg"><i style="width:${Math.min(100, (more ? h.n / h.need : h.weeks / h.need_weeks) * 100)}%"></i></span><p class="big wait2">${more ? `${h.n} / ${h.need}건` : `${h.weeks} / ${h.need_weeks}주`}</p>`}</li>`;
  };
  main.innerHTML = `<section class="habit">${demoBar()}<div><h2 class="t">${known ? `뚜렷한 습관이 ${['', '한', '두', '세', '네', '다섯', '여섯'][known]} 가지 보입니다` : ready ? '아직 뚜렷한 습관은 없습니다' : '습관을 말하기에는 아직 기록이 적습니다'}</h2><p class="lead soft">여섯 물음을 미리 정해 두고 20거래일 뒤 결과로만 답합니다. 물음마다 20건, 서로 다른 12주가 모이기 전에는 단정하지 않습니다.</p></div><div class="key" aria-hidden="true" ${ready ? '' : 'hidden'}><span>결과가 나빴음</span><span>결과가 좋았음</span></div><ul class="six">${V.habits.map(cell).join('')}</ul></section>`;
};

const demoBar = () => DEMO ? '<p class="demo"><span>모두 지어낸 표본입니다.</span><a href="/wealth/diary/">내 일기로</a></p>' : '';
const HOW = `<h2>채점 방법</h2><ul class="rules">
<li><h3>결과</h3><p>적은 뒤 처음 끝나는 장의 종가에서 시작해 20거래일과 60거래일 뒤를 시장과 견줍니다. 팔았거나 안 산 것은 그 종목이 시장보다 못했을 때 플러스입니다.</p></li>
<li><h3>운</h3><p>종목마다 같은 기간에 시장과 흔히 벌어지는 폭이 있습니다. 결과가 그 폭 안이면 운과 가릴 수 없다고 적습니다. 폭 밖도 실력과 상관없이 셋 중 하나는 나옵니다.</p></li>
<li><h3>판단</h3><p>결과를 보지 않고 적은 때의 사실로만 봅니다. 확인할 수 있는 까닭, 틀렸다고 볼 조건, 급히 따라가지 않음, 큰 경고가 없는 자리 가운데 해당하는 것의 4분의 3을 갖추면 갖춘 판단입니다.</p></li>
<li><h3>고치기</h3><p>적고 하루 안에만 고칠 수 있습니다. 나흘 넘게 지나 적은 것은 습관을 볼 때 빼놓습니다.</p></li></ul>`;
$('#how').onclick = () => show(HOW);

const fail = e => { if (e instanceof Locked) return lock(); toast(e.message) };
const lock = () => {
  main.innerHTML = `<form class="lock"><h2>자산관리사와 같은 잠금입니다</h2><input type="password" autocomplete="current-password" aria-label="비밀번호" placeholder="비밀번호"><button class="go">열기</button><p class="err" role="alert"></p><a href="?demo#grade">지어낸 표본 먼저 보기</a></form>`;
  $('.lock').onsubmit = async e => { e.preventDefault(); const er = $('.err'); er.textContent = ''; try { await call('/api/radar/login', {pw: $('.lock input').value}); start() } catch (x) { er.textContent = x.message || '비밀번호가 다릅니다' } };
};
const draw = () => {
  if (!V) return; const v = ['write', 'grade', 'habit'].find(k => location.hash === '#' + k) || 'write';
  $$('nav a').forEach(a => a.dataset.v === v ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  eye?.disconnect(); ({write: drawWrite, grade: drawGrade, habit: drawHabit})[v](); fit(main);
};
const start = async () => {
  try { V = DEMO ? await (await fetch('demo.json')).json() : (await call('/api/wealth/diary')).diary }
  catch (e) { if (e instanceof Locked) return lock(); main.innerHTML = '<p class="none"><b>일기를 불러오지 못했습니다</b>잠시 뒤 다시 열어 주세요.</p>'; return }
  if (!DEMO) await flush();
  await loadNames(); draw();
};
if (DEMO) $$('nav a').forEach(a => a.href = '?demo' + a.hash);
addEventListener('hashchange', draw); wide.addEventListener('change', draw); addEventListener('online', async () => { if (V && !DEMO && keep.get('out', []).length) { await flush(); draw() } });
start();
}
