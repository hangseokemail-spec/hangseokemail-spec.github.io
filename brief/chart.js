/* Chart 탭 — Seok's Picker 엔진 자료를 그대로 읽는다(12/7, S1 2-4). chart/ 파일은 고치지 않는다.
   TOP10 → 시장 판정 → 섹터 흐름 → 티커 입력. 종목 화면은 다시 만들지 않고 창 안에 /chart/view.html#티커(배포 때 chart/index.html 복사)를 연다.
   이 스크립트는 Chart 탭을 처음 누를 때 들어오므로, 그 전에는 /chart/ 자료를 하나도 받지 않는다. */
(() => {
const C = '/chart/data/';
const S = {data: null, live: null, timer: null, view: null};
const VC = {'매수': 'buy', '분할매수': 'buy', '관망': '', '매도': 'sell', '회피': 'sell'};
const money = x => x == null || isNaN(x) ? '–' : '$' + fmt(x, x >= 100 ? 1 : 2);
const first = x => Array.isArray(x) ? x[0] : x;

// 미국 정규장(뉴욕 9:30~16:00, 평일)일 때만 15분마다 live.json
function usOpen() {
  const p = Object.fromEntries(new Intl.DateTimeFormat('en-US', {timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hour12: false}).formatToParts(new Date()).map(x => [x.type, x.value]));
  if (['Sat', 'Sun'].includes(p.weekday)) return false;
  const m = (+p.hour % 24) * 60 + +p.minute;
  return m >= 570 && m <= 960;
}
const shown = () => $('#v-chart').classList.contains('on') && !document.hidden;
async function tick() {
  if (!shown() || !usOpen()) return;
  S.live = await get(C + 'live.json').catch(() => S.live);
  drawLive();
}
function timer() {
  clearInterval(S.timer); S.timer = null;
  if (shown() && usOpen()) S.timer = setInterval(tick, 15 * 60 * 1000);
}
document.addEventListener('visibilitychange', timer);
addEventListener('hashchange', timer);

function drawLive() {
  const tb = $('#v-chart .ctop'), on = usOpen();
  if (tb) tb.classList.toggle('nolive', !on);
  const q = on ? (S.live || {}).q || {} : {};
  document.querySelectorAll('#v-chart [data-live]').forEach(td => {
    const x = q[td.dataset.live];
    td.innerHTML = x ? `${money(x[0])} <small class="${cls(x[1])}">${pct(x[1], 1)}</small>` : '';
  });
}

function marketHtml(m) {
  const t = m.turn || {}, er = t.exposure_range || [];
  const items = (o) => Object.entries(o || {}).map(([k, v]) => `<span>${esc(k)} <b>${fmt(v)}</b></span>`).join('');
  return `<section class="cmkt">
    <div class="kick">시장 판정 <small>${esc(sdate(m.asof || t.asof))} 종가</small></div>
    <div class="cm1"><b class="ph">${esc(t.phase || m.state || '')}</b>
      <span>꼭지 점수 <b>${fmt(t.top_score)}</b> ${esc(t.top_band || '')}</span>
      <span>바닥 점수 <b>${fmt(t.bottom_score)}</b> ${esc(t.bottom_band || '')}</span>
      ${t.exposure != null ? `<span>권장 노출 <b>${fmt(t.exposure)}%</b>${er.length === 2 ? ` <small>(${fmt(er[0])}~${fmt(er[1])}%)</small>` : ''}</span>` : ''}
      ${t.spy_dd != null ? `<span>고점 대비 S&amp;P <b class="${cls(t.spy_dd)}">${pct(t.spy_dd, 1)}</b> · 나스닥 100 <b class="${cls(t.qqq_dd)}">${pct(t.qqq_dd, 1)}</b></span>` : ''}
      ${m.vix != null ? `<span>VIX <b>${fmt(m.vix, 1)}</b></span>` : ''}
      ${m.breadth200 != null ? `<span>200일선 위 종목 <b>${fmt(m.breadth200, 0)}%</b></span>` : ''}</div>
    ${t.top_items ? `<div class="cm2"><small>꼭지 신호</small>${items(t.top_items)}</div>` : ''}
    ${t.bottom_items ? `<div class="cm2"><small>바닥 신호</small>${items(t.bottom_items)}</div>` : ''}
  </section>`;
}
function topHtml(d) {
  const rows = d.pool || [];
  if (!rows.length) return '';
  return `<h2 class="sec">오늘의 TOP10 <small>${esc(sdate(d.asof))} 종가 판정 · 누르면 종목 창</small></h2>
  <div class="tscroll"><table class="board num ctop nolive"><thead><tr><th>#</th><th>종목</th><th class="opt">업종</th><th>판정</th><th class="opt">흐름</th><th>종가</th><th class="opt">장중</th><th>살 자리</th><th class="opt">손절</th><th class="opt">목표</th></tr></thead><tbody>
  ${rows.map((r, i) => `<tr data-t="${esc(r.t)}" tabindex="0"><td>${i + 1}</td><td><b>${esc(r.t)}</b><small class="nm"> ${esc(r.n || '')}</small></td><td class="opt">${esc(r.s || '')}</td>
    <td><span class="cv ${VC[r.v] || ''}">${esc(r.v || '')}</span></td><td class="opt">${esc(r.p || '')}</td><td>${money(r.close)}</td><td class="opt" data-live="${esc(r.t)}"></td>
    <td>${money(first(r.buy))}</td><td class="opt">${money(r.stop)}</td><td class="opt">${money(first(r.sell))}</td></tr>`).join('')}
  </tbody></table></div>`;
}
function secHtml(s) {
  const L = (s && s.list) || [];
  if (!L.length) return '';
  const mx = Math.max(...L.map(x => Math.abs(x.m1 || 0)), 1);
  return `<h2 class="sec">섹터 흐름 <small>${esc(sdate(s.asof))} 종가 · 1개월 순</small></h2>
  <div class="csec num">${L.slice().sort((a, b) => (b.m1 || 0) - (a.m1 || 0)).map(x => `<div class="cs"><span class="e"><b>${esc(x.etf)}</b> <small>${esc(x.s || '')}</small></span>
    <span class="g"><i class="${x.m1 >= 0 ? 'p' : 'n'}" style="width:${(Math.abs(x.m1 || 0) / mx * 50).toFixed(1)}%"></i></span>
    <span class="v ${cls(x.m1)}">${pct(x.m1, 1)}</span><span class="v opt ${cls(x.w1)}">1주 ${pct(x.w1, 1)}</span><span class="v opt ${cls(x.m3)}">3개월 ${pct(x.m3, 1)}</span><span class="a">${x.above200 ? '200일선 위' : '200일선 아래'}</span></div>`).join('')}</div>`;
}

/* 종목 창: 같은 출처 iframe에 Picker를 열고 머리를 숨긴다 */
async function viewBase() {
  if (S.view) return S.view;
  const ok = await fetch('/chart/view.html', {method: 'HEAD', cache: 'no-store'}).then(r => r.ok).catch(() => false);
  return S.view = ok ? '/chart/view.html' : '/chart/';
}
async function openStock(t) {
  closeStock(true);
  const base = await viewBase(), src = `${base}#${encodeURIComponent(t)}`;
  const box = document.createElement('div');
  box.id = 'cwin';
  box.innerHTML = `<div class="cw"><div class="cwh"><b>${esc(t)}</b><a href="${esc(src)}" target="_blank" rel="noopener">새 탭</a><button type="button" aria-label="닫기">닫기</button></div><iframe title="${esc(t)} 종목 화면" src="${esc(src)}"></iframe></div>`;
  document.body.appendChild(box);
  document.documentElement.style.overflow = 'hidden';
  const f = box.querySelector('iframe');
  f.onload = () => { try { const st = f.contentDocument.createElement('style'); st.textContent = 'header.top{display:none!important}'; f.contentDocument.head.appendChild(st); } catch (e) {} };
  box.querySelector('button').onclick = () => { location.hash = 'chart'; };
  box.onclick = ev => { if (ev.target === box) location.hash = 'chart'; };
}
function closeStock(quiet) {
  const b = $('#cwin'); if (b) b.remove();
  document.documentElement.style.overflow = '';
}
addEventListener('keydown', e => { if (e.key === 'Escape' && $('#cwin')) location.hash = 'chart'; });
addEventListener('hashchange', () => { if (!/^#chart\/./.test(location.hash)) closeStock(); });

async function show(t) {
  const el = $('#v-chart');
  if (!S.data) {
    const [top, sec, live] = await Promise.all([get(C + 'top10.json').catch(() => null), get(C + 'sectors.json').catch(() => null), get(C + 'live.json').catch(() => null)]);
    let turn = null;
    if (!top || !(top.market || {}).turn) turn = await get(C + 'market_turn.json').catch(() => null);
    S.data = {top, sec, turn}; S.live = live;
    const m = top ? {...top.market} : {};
    if (turn && !m.turn) m.turn = turn.turn;
    el.innerHTML = `${m.turn || m.state ? marketHtml(m) : ''}
      ${top ? topHtml(top) : ''}
      ${secHtml(sec)}
      <h2 class="sec">종목 찾기</h2><form class="cq"><input type="text" inputmode="latin" autocapitalize="characters" placeholder="티커 (예: NVDA)" aria-label="티커"><button type="submit">열기</button></form>`;
    el.querySelectorAll('tr[data-t]').forEach(tr => { tr.onclick = () => location.hash = 'chart/' + tr.dataset.t; tr.onkeydown = e => { if (e.key === 'Enter') tr.onclick(); }; });
    el.querySelector('.cq').onsubmit = ev => { ev.preventDefault(); const q = ev.target.querySelector('input').value.trim().toUpperCase().replace('.', '-'); if (q) location.hash = 'chart/' + q; };
    drawLive(); gloss(el);
  }
  timer();
  if (t) openStock(decodeURIComponent(t)); else closeStock();
}
window.CHART = {show};
})();
