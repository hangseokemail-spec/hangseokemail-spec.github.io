/* 석스 브리프 Chart 탭 — 옛 Seok's Picker 엔진 자료를 그대로 읽어 브리프 디자인으로 그린다(S1 2-4, chart/ 파일은 고치지 않음).
   읽는 곳(처음 누를 때만): ../chart/data/top10.json · market_turn.json · sectors.json · live.json(장중 15분).
   종목 화면은 다시 만들지 않는다 — 창 iframe으로 ../chart/view.html#티커(chart/index.html 복사본)를 열고 Picker 머리를 숨긴다. */
(() => {
  const C = {};
  const DIR = '../chart/data/';
  const VCLS = {'매수': 'up', '분할매수': 'up', '관망': '', '매도': 'down', '분할매도': 'down', '손절': 'down'};
  const money = x => x == null || isNaN(x) ? '–' : fmt(x, x >= 100 ? 2 : 2);
  const ladder = a => (a || []).filter(v => v != null).map(v => money(v)).join(' · ') || '–';
  // 미국 정규장(한국 시각, 서머타임 무시한 넓은 창 22:30~06:00, 주말 제외)
  const usOpen = () => { const k = new Date(Date.now() + 9 * 3600e3), h = k.getUTCHours() + k.getUTCMinutes() / 60, d = k.getUTCDay(); return (h >= 22.5 && d >= 1 && d <= 5) || (h < 6 && d >= 2 && d <= 6); };

  async function load() {
    if (C.t10) return;
    const [t10, turn, sec, live] = await Promise.all(['top10.json', 'market_turn.json', 'sectors.json', 'live.json'].map(f => get(DIR + f).catch(() => null)));
    Object.assign(C, {t10, turn, sec, live});
  }
  function liveCell(t) {
    const q = C.live && C.live.q && C.live.q[t];
    if (!q) return '';
    if (C.t10 && (C.t10.pool || []).some(z => z.t === t && Math.abs(z.close - q[0]) < 1e-6)) return '';  // 종가와 같으면 겹쳐 쓰지 않음
    return `<span class="num ${cls(q[1])}">${money(q[0])} <small>${pct(q[1], 1)}</small></span>`;
  }
  function marketLine() {
    const m = (C.t10 || {}).market || {}, t = ((C.turn || {}).turn) || m.turn || {};
    const er = t.exposure_range || [];
    return `<section class="ch-mkt">
      <p class="bf-kick">시장 판정 · ${esc(sdate(t.asof || m.asof))} 종가</p>
      <h1 class="head">${esc(t.phase || m.state || '–')}</h1>
      <div class="ch-kpi num">
        <div><span>꼭지 점수</span><b>${fmt(t.top_score)}</b><small>${esc(t.top_band || '')}</small></div>
        <div><span>바닥 점수</span><b>${fmt(t.bottom_score)}</b><small>${esc(t.bottom_band || '')}</small></div>
        <div><span>권하는 노출</span><b>${er.length ? `${fmt(er[0])}~${fmt(er[1])}%` : fmt(t.exposure) + '%'}</b><small>Picker 기준</small></div>
        <div><span>200일선 위 종목</span><b>${fmt(m.breadth200)}%</b><small>VIX ${fmt(m.vix, 1)}</small></div>
      </div>
      ${t.note ? `<p class="note" data-g>${esc(t.note)}</p>` : ''}
    </section>`;
  }
  function top10() {
    const T = C.t10; if (!T || !(T.pool || []).length) return '<p class="empty">오늘의 TOP10이 아직 없습니다.</p>';
    const all = T.pool.slice().sort((a, b) => ((a.tier === 'cand') - (b.tier === 'cand')) || ((b.pct || 0) - (a.pct || 0)));
    return `<div class="ch-top">${all.map((z, i) => `<a class="ch-row" href="#chart/${encodeURIComponent(z.t)}">
      <span class="rk">${i + 1}</span>
      <span class="who"><b>${esc(z.t)}</b><small>${esc(z.n || '')}</small></span>
      <span class="vd ${VCLS[z.v] || ''}"><b>${esc(z.v || '')}</b><small>${fmt(z.dec)}/10단계${z.tier === 'cand' ? ' · 후보' : ''}</small></span>
      <span class="px num">${money(z.close)}${liveCell(z.t) ? `<br>${liveCell(z.t)}` : ''}</span>
      <span class="lad num"><i>매수</i>${ladder(z.buy)} <i>손절</i>${money(z.stop)} <i>매도</i>${ladder(z.sell)}</span>
      ${z.headline ? `<span class="hl">${esc(z.headline)}</span>` : ''}
    </a>`).join('')}</div>`;
  }
  function sectors() {
    const L = ((C.sec || {}).list || []).slice(); if (!L.length) return '';
    const mx = Math.max(1, ...L.map(x => Math.abs(x.m1 || 0)));
    L.sort((a, b) => (b.m1 || 0) - (a.m1 || 0));
    return `<h2 class="sec">섹터 흐름 <small>한 달 수익률 순 · 막대 = 1개월 · ${esc(sdate(C.sec.asof))} 종가</small></h2>
      <table class="board num ch-sec"><thead><tr><th>섹터</th><th class="bar-h">1개월</th><th>1주</th><th class="opt">3개월</th><th>200일선</th></tr></thead><tbody>
      ${L.map(x => `<tr><td><b>${esc(x.etf)}</b> <small>${esc(x.s || '')}</small></td>
        <td class="bar-c"><span class="hb ${cls(x.m1)}" style="width:${Math.abs(x.m1 || 0) / mx * 100}%"></span><em class="${cls(x.m1)}">${pct(x.m1, 1)}</em></td>
        <td class="${cls(x.w1)}">${pct(x.w1, 1)}</td><td class="opt ${cls(x.m3)}">${pct(x.m3, 1)}</td><td>${x.above200 ? '위' : '<span class="down">아래</span>'}</td></tr>`).join('')}
      </tbody></table>`;
  }
  function form() {
    return `<form class="ch-find" autocomplete="off"><label for="ch-q">종목 화면 열기</label><input id="ch-q" name="q" placeholder="티커 (예: NVDA)" maxlength="12" autocapitalize="characters" spellcheck="false"><button type="submit">열기</button></form>`;
  }
  function stock(el, t) {
    t = String(t).toUpperCase().replace(/[^A-Z0-9.\-^=]/g, '');
    el.innerHTML = `<p class="dateline ch-back"><a href="#chart">‹ TOP10</a> · <b>${esc(t)}</b> 종목 화면 <a class="ch-new" href="../chart/view.html#${encodeURIComponent(t)}" target="_blank" rel="noopener">새 창으로</a></p>
      <iframe class="ch-frame" title="${esc(t)} 종목 화면" src="../chart/view.html#${encodeURIComponent(t)}" loading="eager"></iframe>`;
    const f = el.querySelector('iframe');
    f.addEventListener('load', () => {  // 같은 출처라 Picker 머리를 숨긴다(S1 2-4)
      try { const d = f.contentDocument, s = d.createElement('style'); s.textContent = 'header.top{display:none!important}'; d.head.appendChild(s); } catch (e) {}
    });
  }
  async function show(el, t) {
    if (t) { stock(el, t); return; }
    if (!C.t10) el.innerHTML = '<div class="empty">차트 자료를 불러오는 중입니다.</div>';
    await load();
    if (!C.t10 && !C.turn) { el.innerHTML = '<div class="empty">차트 자료를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'; return; }
    const lv = C.live && C.live.at ? `장중 가격 ${new Date(C.live.at).toLocaleTimeString('ko-KR', {hour: '2-digit', minute: '2-digit'})} 기준(15~30분 늦음)` : '';
    el.innerHTML = `${marketLine()}
      <h2 class="sec">오늘의 TOP10 <small>${esc(sdate((C.t10 || {}).asof))} 종가 판정 · 누르면 종목 화면</small></h2>
      ${top10()}${lv ? `<p class="note">${esc(lv)}</p>` : ''}
      ${form()}
      ${sectors()}
      <p class="note bf-foot">판정은 종가 기준 하루 한 번(화~토 06:35) Seok's Picker 엔진이 낸다. 오늘 어떻게 할지는 <a href="#brief">Brief</a>가 말한다.</p>`;
    el.querySelector('.ch-find').onsubmit = ev => { ev.preventDefault(); const q = ev.target.q.value.trim(); if (q) location.hash = 'chart/' + encodeURIComponent(q.toUpperCase()); };
    gloss(el);
    if (!C.timer) C.timer = setInterval(async () => {  // 장중 15분 — Chart가 보이고 미국 장중일 때만
      if (document.hidden || !$('#v-chart').classList.contains('on') || location.hash.startsWith('#chart/') || !usOpen()) return;
      C.live = await get(DIR + 'live.json').catch(() => C.live);
      show($('#v-chart'));
    }, 15 * 60e3);
  }
  window.BRIEF_CHART = {show};
})();
