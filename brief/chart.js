/* 석스 브리프 Chart 탭 — 종목을 고르는 곳 (2026-12-08 12:25·12:29 석스님 지시로 다시 짬)
   "오늘의 top10은 좀 더 보기 편한 구조로, 10개만, 종목 화면 열기는 위에 바로, 차트 탭이 어떤 정보를 줘야 할지 고민해서 다시"
   "차트는 매수 매도 top10을 같이 알려줘"
   순서: ① 종목 화면 열기(맨 위) ② 매수 TOP10 · 매도 TOP10(나란히) ③ 오늘 신고가·신저가와 그 까닭 ④ 섹터 흐름과 까닭.
   시장 전체 판정(꼭지·바닥 점수)은 Brief 위험 바늘이 맡아 여기서는 뺐다(같은 숫자를 두 번 싣지 않음).
   읽는 곳(처음 누를 때만): ../chart/data/top10.json · index.json · why.json · sectors.json · live.json(장중 15분) — 옛 Seok's Picker 엔진 자료, chart/ 파일은 고치지 않음.
   종목 화면은 다시 만들지 않는다 — iframe으로 ../chart/view.html#티커를 열고 Picker 머리를 숨긴다. */
(() => {
  const C = {};
  const DIR = '../chart/data/';
  const VCLS = {'매수': 'up', '분할매수': 'up', '관망': '', '매도': 'down', '분할매도': 'down', '손절': 'down'};
  const SELL = ['손절', '매도', '분할매도'];
  const money = x => x == null || isNaN(x) ? '–' : fmt(x, 2);
  // 미국 정규장(한국 시각, 서머타임 무시한 넓은 창 22:30~06:00, 주말 제외)
  const usOpen = () => { const k = new Date(Date.now() + 9 * 3600e3), h = k.getUTCHours() + k.getUTCMinutes() / 60, d = k.getUTCDay(); return (h >= 22.5 && d >= 1 && d <= 5) || (h < 6 && d >= 2 && d <= 6); };

  async function load() {
    if (C.t10 || C.idx) return;
    const [t10, idx, why, sec, live] = await Promise.all(['top10.json', 'index.json', 'why.json', 'sectors.json', 'live.json'].map(f => get(DIR + f).catch(() => null)));
    Object.assign(C, {t10, idx, why, sec, live});
  }
  const liveQ = t => C.live && C.live.q && C.live.q[t];
  function pxCell(t, close, d1) {
    const q = liveQ(t), lv = q && Math.abs(q[0] - close) > 1e-6;
    return `<span class="px num"><b>${money(lv ? q[0] : close)}</b><small class="${cls(lv ? q[1] : d1)}">${(lv ? q[1] : d1) == null ? '' : pct(lv ? q[1] : d1, 1)}${lv ? ' 장중' : ''}</small></span>`;
  }
  // 매수 줄의 '자리 막대' — 손절선부터 매도 목표까지 한 줄에, 매수 구간·지금 가격을 표시
  function lane(z) {
    const b = (z.buy || []).filter(v => v != null), s = (z.sell || []).filter(v => v != null), px = (liveQ(z.t) || [z.close])[0];
    const lo = Math.min(z.stop ?? px, ...b, px), hi = Math.max(...s, px); if (!(hi > lo)) return '';
    const X = v => ((v - lo) / (hi - lo) * 100).toFixed(1);
    const b0 = Math.min(...b, px), b1 = Math.max(...b);
    return `<span class="lane" aria-hidden="true"><i class="stop" style="left:${X(z.stop ?? lo)}%"></i><i class="buyz" style="left:${X(b0)}%;width:${(X(b1) - X(b0)).toFixed(1)}%"></i>${s.length ? `<i class="sellz" style="left:${X(Math.min(...s))}%;width:${(X(Math.max(...s)) - X(Math.min(...s))).toFixed(1)}%"></i>` : ''}<i class="now" style="left:${X(px)}%"></i></span>
      <span class="lane-t num"><em class="down">손절 ${money(z.stop)}</em><em class="up">매수 ${b.map(money).join('~')}</em><em>목표 ${s.map(money).join('·') || '–'}</em></span>`;
  }
  function buyList() {
    const T = C.t10; if (!T || !(T.pool || []).length) return '<p class="empty">오늘의 매수 TOP10이 아직 없습니다.</p>';
    const by = Object.fromEntries(T.pool.map(z => [z.t, z]));
    let L = (T.picks_close || []).map(t => by[t]).filter(Boolean);
    if (L.length < 10) L = L.concat(T.pool.filter(z => !L.includes(z)).sort((a, b) => ((a.tier === 'cand') - (b.tier === 'cand')) || ((b.pct || 0) - (a.pct || 0))));
    L = L.slice(0, 10);
    return `<ol class="ch-list buy">${L.map((z, i) => `<li><a href="#chart/${encodeURIComponent(z.t)}">
      <span class="rk">${i + 1}</span><span class="who"><b>${esc(z.t)}</b><small>${esc(z.n || '')}</small></span>
      <span class="vd ${VCLS[z.v] || ''}">${esc(z.v || '')}</span>${pxCell(z.t, z.close, null)}
      <span class="sub">${lane(z)}</span></a></li>`).join('')}</ol>`;
  }
  function sellList() {
    const L0 = ((C.idx || {}).list || []).filter(x => SELL.includes(x.v) && x.pr != null);
    if (!L0.length) return '<p class="empty">오늘 매도 판정 종목이 없습니다.</p>';
    const L = L0.sort((a, b) => (SELL.indexOf(a.v) - SELL.indexOf(b.v)) || ((a.pct ?? 50) - (b.pct ?? 50))).slice(0, 10);
    return `<ol class="ch-list sell">${L.map((x, i) => `<li><a href="#chart/${encodeURIComponent(x.t)}">
      <span class="rk">${i + 1}</span><span class="who"><b>${esc(x.t)}</b><small>${esc(x.n || '')}</small></span>
      <span class="vd ${VCLS[x.v] || 'down'}">${esc(x.v)}</span>${pxCell(x.t, x.pr, x.c)}
      <span class="sub num">${esc(x.p || '')}${x.r1 != null ? ` · 1달 <em class="${cls(x.r1)}">${pct(x.r1, 1)}</em>` : ''}${x.h52 != null ? ` · 52주 고점 대비 <em class="${cls(x.h52)}">${pct(x.h52, 1)}</em>` : ''}</span></a></li>`).join('')}</ol>`;
  }
  function moves() {
    const W = C.why; if (!W || !((W.nh || []).length || (W.nl || []).length)) return '';
    const row = (x, k) => `<li><a href="#chart/${encodeURIComponent(x.t)}" class="${k}"><b>${esc(x.t)}</b></a><span data-g>${esc(x.line || '')}</span></li>`;
    const blk = (L, k, name) => L.length ? `<details class="ch-why" ${k === 'up' ? 'open' : ''}><summary><b class="${k}">${name} ${L.length}</b> <small>${L.slice(0, 6).map(x => esc(x.t)).join(' · ')}${L.length > 6 ? ' …' : ''}</small></summary><ul>${L.map(x => row(x, k)).join('')}</ul></details>` : '';
    return `<h2 class="sec">오늘 움직인 종목과 까닭 <small>${esc(sdate(W.asof))} 52주 신고가·신저가 · 기사로 확인한 원인(없으면 '추정')</small></h2>
      <div class="ch-moves">${blk(W.nh || [], 'up', '신고가')}${blk(W.nl || [], 'down', '신저가')}</div>`;
  }
  function sectors() {
    const L = ((C.sec || {}).list || []).slice(); if (!L.length) return '';
    const mx = Math.max(1, ...L.map(x => Math.abs(x.m1 || 0))), W = C.why || {};
    const why = Object.fromEntries((W.sectors || []).map(x => [x.s, x.line]));
    L.sort((a, b) => (b.m1 || 0) - (a.m1 || 0));
    const ind = (W.industries || []).length ? `<details class="ch-why"><summary><b>세부 산업 · 1주 위아래</b> <small>${W.industries.map(x => esc(x.g)).slice(0, 4).join(' · ')}…</small></summary><ul>${W.industries.map(x => `<li><b>${esc(x.g)}</b><span data-g>${esc(x.line || '')}</span></li>`).join('')}</ul></details>` : '';
    return `<h2 class="sec">섹터 흐름 <small>1개월 수익률 순 · ${esc(sdate(C.sec.asof))} 종가 · 까닭이 있는 줄은 눌러서</small></h2>
      <div class="ch-secs">${L.map(x => { const w = why[x.s]; const inner = `<span class="nm"><b>${esc(x.s || x.etf)}</b><small>${esc(x.etf)}</small></span>
        <span class="bar"><i class="${cls(x.m1)}" style="width:${Math.abs(x.m1 || 0) / mx * 100}%"></i></span><span class="m num ${cls(x.m1)}">${pct(x.m1, 1)}</span>
        <span class="o num">하루 <em class="${cls(x.d1)}">${pct(x.d1, 1)}</em> · 1주 <em class="${cls(x.w1)}">${pct(x.w1, 1)}</em>${x.above200 ? '' : ' · <em class="down">200일선 아래</em>'}</span>`;
        return w ? `<details class="sr"><summary>${inner}</summary><p data-g>${esc(w)}</p></details>` : `<div class="sr">${inner}</div>`; }).join('')}</div>${ind}`;
  }
  function form() {
    return `<form class="ch-find" autocomplete="off"><label for="ch-q">종목 화면 열기</label><input id="ch-q" name="q" placeholder="티커 (예: NVDA)" maxlength="12" autocapitalize="characters" spellcheck="false"><button type="submit">열기</button></form>`;
  }
  function stock(el, t) {
    t = String(t).toUpperCase().replace(/[^A-Z0-9.\-^=]/g, '');
    el.innerHTML = `<p class="dateline ch-back"><a href="#chart">‹ Chart</a> · <b>${esc(t)}</b> 종목 화면 <a class="ch-new" href="../chart/view.html#${encodeURIComponent(t)}" target="_blank" rel="noopener">새 창으로</a></p>
      <iframe class="ch-frame" title="${esc(t)} 종목 화면" src="../chart/view.html#${encodeURIComponent(t)}" loading="eager"></iframe>`;
    const f = el.querySelector('iframe');
    f.addEventListener('load', () => {  // 같은 출처라 Picker 머리를 숨긴다(S1 2-4)
      try { const d = f.contentDocument, s = d.createElement('style'); s.textContent = 'header.top{display:none!important}'; d.head.appendChild(s); } catch (e) {}
    });
  }
  async function show(el, t) {
    if (t) { stock(el, t); return; }
    if (!C.t10 && !C.idx) el.innerHTML = '<div class="empty">차트 자료를 불러오는 중입니다.</div>';
    await load();
    if (!C.t10 && !C.idx) { el.innerHTML = '<div class="empty">차트 자료를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'; return; }
    const asof = (C.t10 || {}).asof || (C.idx || {}).asof;
    const lv = C.live && C.live.at ? ` · 장중 가격 ${new Date(C.live.at).toLocaleTimeString('ko-KR', {hour: '2-digit', minute: '2-digit'})} 기준(15~30분 늦음)` : '';
    el.innerHTML = `${form()}
      <p class="dateline ch-date"><b>Chart</b> · 종목을 고르는 곳 — ${esc(sdate(asof))} 종가 판정(Seok's Picker 엔진, 화~토 06:35)${esc(lv)}</p>
      <div class="ch-two">
        <section><h2 class="sec">매수 TOP10 <small>살 자리에 온 종목 · 막대 = 손절선부터 목표가까지, 점 = 지금</small></h2>${buyList()}</section>
        <section><h2 class="sec">매도 TOP10 <small>팔 신호가 켜진 종목 · S&amp;P 500 안에서 점수 낮은 순</small></h2>${sellList()}</section>
      </div>
      ${moves()}
      ${sectors()}
      <h2 class="sec">산업 풍향계 <small>세부 산업 약 145개 중 돈이 몰린 곳·빠진 곳, 52주 신고가·신저가 개수</small></h2><div class="bf-wslot" data-wt="ind"></div>
      <p class="note bf-foot">판정은 규칙(추세·상대 강도·변동성)으로 종가에 한 번 낸다 — 권유가 아니라 기술적 신호다. 시장 전체의 위험(꼭지 점수)은 <a href="#brief">Brief</a> 위험 바늘에.</p>`;
    el.querySelector('.ch-find').onsubmit = ev => { ev.preventDefault(); const q = ev.target.q.value.trim(); if (q) location.hash = 'chart/' + encodeURIComponent(q.toUpperCase()); };
    gloss(el);
    const ws = el.querySelector('.bf-wslot'); if (ws && window.windIn) windIn(ws, 'ind', 'chart');
    if (!C.timer) C.timer = setInterval(async () => {  // 장중 15분 — Chart가 보이고 미국 장중일 때만
      if (document.hidden || !$('#v-chart').classList.contains('on') || location.hash.startsWith('#chart/') || !usOpen()) return;
      C.live = await get(DIR + 'live.json').catch(() => C.live);
      show($('#v-chart'));
    }, 15 * 60e3);
  }
  window.BRIEF_CHART = {show};
})();
