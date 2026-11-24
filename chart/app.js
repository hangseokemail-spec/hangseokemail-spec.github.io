/* Seok's Chart v0.2 — 화면 그리기. 데이터: data/index.json, data/t/{티커}.json, data/glossary.json */
(() => {
  const $ = (s) => document.querySelector(s);
  const MINUS = '−';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const num = (x, d = 2) => (x == null || isNaN(x) ? '–' : Number(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const sgn = (x, d = 1, unit = '%') => (x == null || isNaN(x) ? '–' : (x > 0 ? '+' : x < 0 ? MINUS : '') + Math.abs(x).toFixed(d) + unit);
  const usd = (x) => (x == null ? '–' : '$' + num(x));
  const VC = (v) => 'v-' + String(v || '').replace(/\s/g, '');
  const COL = { up: '#e03131', dn: '#1c7ed6', ma20: '#f59f00', ma50: '#7950f2', ma200: '#212529', buy: '#d6336c', sell: '#1971c2', stop: '#495057' };
  const RECENT_KEY = 'seoks-chart-recent-v1';

  let G = { patterns: {}, terms: {} };
  let charts = [], main = null, bars = 0, cur = null;

  const getJSON = async (u) => { const r = await fetch(u, { cache: 'no-cache' }); if (!r.ok) throw new Error(r.status); return r.json(); };

  /* 최근 본 종목(이 기기에만 저장) */
  const recentGet = () => { try { return JSON.parse(localStorage.getItem(RECENT_KEY) || '[]'); } catch (e) { return []; } };
  const recentAdd = (tk) => { try { const a = [tk, ...recentGet().filter((x) => x !== tk)].slice(0, 8); localStorage.setItem(RECENT_KEY, JSON.stringify(a)); } catch (e) {} };
  function renderRecent() {
    const a = recentGet();
    const el = $('#recent');
    el.hidden = a.length < 2;
    el.innerHTML = '<span>최근 본 종목</span>' + a.map((t) => `<button data-t="${esc(t)}">${esc(t)}</button>`).join('');
  }

  async function boot() {
    try { G = await getJSON('data/glossary.json'); } catch (e) {}
    try {
      const ix = await getJSON('data/index.json');
      $('#tickers').innerHTML = ix.list.map((x) => `<option value="${esc(x.t)}">${esc(x.n)}${x.rk ? ` · 시총 ${x.rk}위` : ''}${x.ai ? ' · AI 판정' : ''}</option>`).join('');
      $('#ver').textContent = `v0.3 · 판단 모델 ${ix.model || ''} · 시총 상위 100 매일 갱신(${ix.asof}) · 전 종목 매주 갱신(${ix.full_asof || ix.asof})`;
    } catch (e) {}
    renderGlossary();
  }

  function showMsg(html) { const m = $('#state-msg'); m.innerHTML = html; m.hidden = !html; }
  function showBlocks(on) { ['#hero', '#chart-card', '#more'].forEach((s) => ($(s).hidden = !on)); }

  async function load(tk) {
    tk = (tk || '').trim().toUpperCase().replace('.', '-');
    if (!tk) return;
    $('#q').value = tk;
    if (location.hash.slice(1) !== tk) history.replaceState(null, '', '#' + tk);
    showMsg(`<b>${esc(tk)}</b> 불러오는 중…`);
    try {
      const d = await getJSON(`data/t/${encodeURIComponent(tk)}.json`);
      showMsg(''); cur = d; render(d); recentAdd(tk); renderRecent();
    } catch (e) {
      showBlocks(false);
      showMsg(`<b>${esc(tk)}</b>는 아직 분석 자료가 없습니다.<br>지금은 S&amp;P 500 전 종목과 미국 상장 시가총액 상위 100개 기업이 들어 있어요. 다른 종목은 프로젝트 채팅에서 "${esc(tk)} 분석"을 요청하면 추가합니다.`);
    }
  }

  function render(d) {
    showBlocks(true);
    const v = d.view;
    document.title = `${d.ticker} · ${v.verdict} — Seok's Chart`;
    $('#h-ticker').textContent = d.ticker;
    $('#h-name').textContent = d.name;
    $('#h-chips').innerHTML = (d.sector ? `<span class="chip">${esc(d.sector)}</span>` : '') + (d.rank ? `<span class="chip">시총 ${d.rank}위</span>` : '');
    $('#h-price').textContent = usd(d.price);
    const chg = $('#h-chg'); chg.textContent = sgn(d.chg1d, 2); chg.className = 'chg ' + (d.chg1d >= 0 ? 'up' : 'dn');
    $('#h-asof').textContent = `${d.asof} 종가`;
    $('.h-verdict').className = 'h-verdict ' + VC(v.verdict);
    const vv = $('#h-verdict'); vv.textContent = v.verdict; vv.className = 'verdict ' + VC(v.verdict);
    $('#h-conf').innerHTML = v.confidence != null ? '확신도 ' + confMeter(v.confidence) : '';
    const phase = v.phase_label || d.phase;
    const ph = $('#h-phase'); ph.textContent = phase;
    ph.className = 'phase-chip ' + (phase.startsWith('상승') ? 'up' : phase === '하락 추세' ? 'dn' : 'mid');
    const m = d.model;
    $('#h-src').innerHTML = v.src === 'ai'
      ? `<b>판정자 A·B·C${d.ai && d.ai.d ? ' + 의견 종합' : ' 합의'}</b> · ${esc(v.date)} 판정 · 다각도 모델은 <b>${esc(m.verdict)}</b>(10단계 중 ${m.dec_up})`
      : `<b>다각도 모델</b> · 점수 상위 ${11 - m.dec_up}0% 구간(10단계 중 ${m.dec_up}) · 과거 같은 구간 20거래일 뒤 시장보다 잘 간 비율 ${num(m.hist.hit, 0)}%` + (v.ai_note ? ` · ${esc(v.ai_note)}` : '');
    $('#h-headline').textContent = v.headline || '';
    $('#h-watch').innerHTML = (v.watch || []).map((x) => `<li>${esc(x)}</li>`).join('') || '<li>특별히 볼 것 없음</li>';
    renderPlan(d, v);
    renderLadder(d);
    $('#h-odds').innerHTML = '';
    renderChart(d, v);
    renderWhy(d);
    renderAI(d);
    renderInd(d);
    renderPatterns(d);
    renderMetrics(d);
  }

  function levelsOf(d) {
    const f = d.view.src === 'ai' && d.ai && d.ai.final && d.ai.final.levels;
    return f || d.levels;
  }

  function renderPlan(d, v) {
    const p = d.price;
    let rows = v.plan || [];
    if (!rows.length) {
      const L = levelsOf(d);
      (L.buy || []).forEach((x, i) => rows.push({ when: '내려오면', do: `${i + 1}차 매수`, price: x }));
      if (L.stop) rows.push({ when: '종가가 깨지면', do: '손절', price: L.stop });
      (L.sell || []).forEach((x, i) => rows.push({ when: '올라가면', do: `${i + 1}차 매도`, price: x }));
    }
    const cls = (s) => (/매수/.test(s) ? 'buy' : /매도|정리|줄이기/.test(s) ? 'sell' : /손절/.test(s) ? 'stop' : '');
    $('#h-plan').innerHTML = rows.map((r) => `<tr class="${cls(r.do)}"><td class="w">${esc(r.when)}</td><td class="a">${esc(r.do)}</td><td class="p">${r.price != null ? usd(r.price) : ''}</td><td class="d">${r.price != null ? sgn((r.price / p - 1) * 100) : ''}</td></tr>`).join('');
  }

  /* 가격 사다리: 손절 · 매수 · 현재가 · 매도를 한 줄에 */
  function renderLadder(d) {
    const L = levelsOf(d), p = d.price;
    const pts = [];
    if (L.stop != null) pts.push({ x: L.stop, k: 'stop', t: '손절' });
    (L.buy || []).forEach((x, i) => pts.push({ x, k: 'buy', t: `매수${i + 1}` }));
    (L.sell || []).forEach((x, i) => pts.push({ x, k: 'sell', t: `매도${i + 1}` }));
    if (!pts.length) { $('#h-ladder').innerHTML = ''; return; }
    const xs = [...pts.map((q) => q.x), p], lo = Math.min(...xs), hi = Math.max(...xs), pad = (hi - lo) * 0.06 || 1;
    const X = (v) => ((v - lo + pad) / (hi - lo + 2 * pad)) * 100;
    const buys = (L.buy || []), sells = (L.sell || []);
    const band = (a, b, cls) => `<span class="lz ${cls}" style="left:${X(Math.min(a, b))}%;width:${Math.max(1.2, Math.abs(X(b) - X(a)))}%"></span>`;
    let html = '';
    if (L.stop != null) html += band(lo - pad, L.stop, 'stop');
    if (buys.length) html += band(Math.min(...buys), Math.max(...buys), 'buy');
    if (sells.length) html += band(Math.min(...sells), Math.max(...sells), 'sell');
    html += pts.map((q, i) => `<span class="lp ${q.k} ${i % 2 ? 'dn' : 'up'}" style="left:${X(q.x)}%"><i></i><em>${q.t}<br>${num(q.x)}</em></span>`).join('');
    html += `<span class="lp now" style="left:${X(p)}%"><i></i><em>지금<br>${num(p)}</em></span>`;
    $('#h-ladder').innerHTML = `<div class="ladder">${html}</div>`;
  }

  /* 차트: 가격 + RSI + MACD (시간축 맞춤) */
  function mk(el, opts = {}) {
    return LightweightCharts.createChart(el, {
      autoSize: true,
      layout: { background: { color: '#ffffff' }, textColor: '#4b5563', fontFamily: 'Pretendard, sans-serif', fontSize: 12 },
      grid: { vertLines: { color: '#f3f4f6' }, horzLines: { color: '#f3f4f6' } },
      rightPriceScale: { borderVisible: false, minimumWidth: 74 },
      timeScale: { borderVisible: false, rightOffset: 4, visible: opts.time !== false },
      ...(opts.logo === false ? { layout: { background: { color: '#ffffff' }, textColor: '#4b5563', fontFamily: 'Pretendard, sans-serif', fontSize: 12, attributionLogo: false } } : {}),
      crosshair: { mode: 0 }, handleScroll: true, handleScale: true,
      localization: { locale: 'ko-KR', priceFormatter: opts.fmt || ((x) => x.toFixed(2)) },
    });
  }
  /* 종가로 이동평균·RSI(와일더)·MACD 계산 — TA-Lib과 같은 방식 */
  function sma(a, n) { const o = Array(a.length).fill(null); let s = 0; for (let i = 0; i < a.length; i++) { s += a[i]; if (i >= n) s -= a[i - n]; if (i >= n - 1) o[i] = s / n; } return o; }
  function ema(a, n, start = 0) {
    const o = Array(a.length).fill(null), k = 2 / (n + 1); let s = 0, cnt = 0, prev = null;
    for (let i = start; i < a.length; i++) {
      if (a[i] == null) continue;
      if (prev == null) { s += a[i]; cnt++; if (cnt === n) { prev = s / n; o[i] = prev; } continue; }
      prev = a[i] * k + prev * (1 - k); o[i] = prev;
    }
    return o;
  }
  function rsi(a, n = 14) {
    const o = Array(a.length).fill(null); let g = 0, l = 0;
    for (let i = 1; i < a.length; i++) {
      const ch = a[i] - a[i - 1], up = Math.max(ch, 0), dn = Math.max(-ch, 0);
      if (i <= n) { g += up; l += dn; if (i === n) { g /= n; l /= n; o[i] = l === 0 ? 100 : 100 - 100 / (1 + g / l); } continue; }
      g = (g * (n - 1) + up) / n; l = (l * (n - 1) + dn) / n; o[i] = l === 0 ? 100 : 100 - 100 / (1 + g / l);
    }
    return o;
  }
  function withIndicators(c) {
    if (c.rsi) return c;
    const e12 = ema(c.c, 12), e26 = ema(c.c, 26);
    const macd = c.c.map((_, i) => (e12[i] == null || e26[i] == null ? null : e12[i] - e26[i]));
    const first = macd.findIndex((x) => x != null);
    const sig = ema(macd, 9, Math.max(0, first));
    return { ...c, ma20: sma(c.c, 20), ma50: sma(c.c, 50), rsi: rsi(c.c, 14), macd, macds: sig, macdh: macd.map((x, i) => (x == null || sig[i] == null ? null : x - sig[i])) };
  }

  function renderChart(d) {
    charts.forEach((c) => c.remove()); charts = [];
    const c = withIndicators(d.chart); bars = c.t.length;
    const ts = c.t;
    main = mk($('#chart'), { fmt: (x) => '$' + x.toFixed(2), time: false });
    main.priceScale('right').applyOptions({ scaleMargins: { top: 0.06, bottom: 0.2 } });
    const candle = main.addCandlestickSeries({ upColor: COL.up, downColor: COL.dn, borderVisible: false, wickUpColor: COL.up, wickDownColor: COL.dn });
    candle.setData(ts.map((t, i) => ({ time: t, open: c.o[i], high: c.h[i], low: c.l[i], close: c.c[i] })));
    const line = (ch, arr, color, w, opts = {}) => {
      const s = ch.addLineSeries({ color, lineWidth: w, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false, ...opts });
      s.setData(ts.map((t, i) => (arr[i] == null ? { time: t } : { time: t, value: arr[i] })));
      return s;
    };
    line(main, c.ma20, COL.ma20, 1.5); line(main, c.ma50, COL.ma50, 1.5); line(main, c.ma200, COL.ma200, 2);
    const vol = main.addHistogramSeries({ priceFormat: { type: 'volume' }, priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false });
    main.priceScale('vol').applyOptions({ scaleMargins: { top: 0.84, bottom: 0 } });
    vol.setData(ts.map((t, i) => ({ time: t, value: c.v[i], color: c.c[i] >= (c.c[i - 1] ?? c.o[i]) ? 'rgba(224,49,49,.25)' : 'rgba(28,126,214,.25)' })));
    const L = levelsOf(d);
    const pl = (price, color, title, style, w) => price != null && candle.createPriceLine({ price, color, lineWidth: w, lineStyle: style, axisLabelVisible: true, title });
    (L.buy || []).forEach((x, i) => pl(x, COL.buy, `매수${i + 1}`, 0, 2));
    (L.sell || []).forEach((x, i) => pl(x, COL.sell, `매도${i + 1}`, 0, 2));
    pl(L.stop, '#000000', '손절', 2, 3);
    // RSI
    const cr = mk($('#chart-rsi'), { time: false, logo: false, fmt: (x) => x.toFixed(0) });
    line(cr, c.rsi, '#7048e8', 1.5);
    const rs = cr.addLineSeries({ color: 'rgba(0,0,0,0)', lastValueVisible: false, priceLineVisible: false });
    rs.setData(ts.map((t) => ({ time: t, value: 50 })));
    [70, 30].forEach((y) => rs.createPriceLine({ price: y, color: y === 70 ? COL.up : COL.dn, lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '' }));
    cr.priceScale('right').applyOptions({ autoScale: false, scaleMargins: { top: 0.05, bottom: 0.05 } });
    rs.applyOptions({ autoscaleInfoProvider: () => ({ priceRange: { minValue: 10, maxValue: 90 } }) });
    // MACD
    const cm = mk($('#chart-macd'), { logo: false, fmt: (x) => x.toFixed(2) });
    const h = cm.addHistogramSeries({ priceLineVisible: false, lastValueVisible: false });
    h.setData(ts.map((t, i) => (c.macdh[i] == null ? { time: t } : { time: t, value: c.macdh[i], color: c.macdh[i] >= 0 ? 'rgba(224,49,49,.45)' : 'rgba(28,126,214,.45)' })));
    line(cm, c.macd, '#212529', 1.5); line(cm, c.macds, '#f59f00', 1.5);
    charts = [main, cr, cm];
    let syncing = false;
    charts.forEach((ch) => ch.timeScale().subscribeVisibleLogicalRangeChange((r) => {
      if (syncing || !r) return; syncing = true;
      charts.forEach((o) => o !== ch && o.timeScale().setVisibleLogicalRange(r)); syncing = false;
    }));
    setRange(+($('#range .on') || {}).dataset?.n || 130);
  }
  function setRange(n) {
    if (!main) return;
    main.timeScale().setVisibleLogicalRange({ from: Math.max(0, bars - n), to: bars + 3 });
    document.querySelectorAll('#range button').forEach((b) => b.classList.toggle('on', +b.dataset.n === n));
  }

  /* 왜 이렇게 판단했나 */
  function renderWhy(d) {
    const m = d.model;
    $('#angles').innerHTML = m.angles.map((a) => {
      const s = a.score || 0, w = Math.min(50, Math.abs(s) * 50);
      const why = [a.pos.length ? '＋ ' + a.pos.join(', ') : '', a.neg.length ? MINUS + ' ' + a.neg.join(', ') : ''].filter(Boolean).join(' · ') || '영향 작음';
      return `<div class="ang"><span class="nm">${esc(a.angle)}</span><span class="bar"><i class="${s >= 0 ? 'p' : 'n'}" style="width:${w}%"></i></span><span class="why">${esc(why)}</span></div>`;
    }).join('');
    $('#model-note').innerHTML = `빨간 막대는 앞으로 20거래일 동안 시장보다 잘 갈 쪽, 파란 막대는 못 갈 쪽으로 미는 힘입니다. 이 종목의 모델 확률 ${num(m.p_up, 1)}%(평균 ${num(m.base_up, 1)}%) · 과거 같은 구간 평균 시장 대비 ${sgn(m.hist.ex20, 2)}.<br>`
      + `변곡점(지금이 바닥·고점 근처인지) 예측은 20년 검증에서 우연 수준이라 판단에 쓰지 않습니다. 참고값: 바닥 근처 ${num(m.p_bottom, 0)}%(평소 ${num(m.base_bottom, 0)}%), 고점 근처 ${num(m.p_top, 0)}%(평소 ${num(m.base_top, 0)}%). 매달 다시 시험합니다.`;
    const mk = d.market;
    const rows = [
      ['시장 SPY', mk.state, `12개월 ${sgn(mk.r12)} · 1개월 ${sgn(mk.r1)}`, `200일선 ${mk.above200 ? '위' : '아래'} · 시장 폭 ${num(mk.breadth200, 0)}% · VIX ${num(mk.vix, 1)} · 분산일 ${num(mk.dist25, 0)}일`],
    ];
    if (d.sector_state) rows.push([`섹터 ${d.sector_etf}`, d.sector_state.state, `6개월 ${sgn(d.sector_state.r6)} · 1개월 ${sgn(d.sector_state.r1)}`, `200일선 ${d.sector_state.above200 ? '위' : '아래'}`]);
    rows.push([d.ticker, d.stock_state.state, `12개월 ${sgn(d.stock_state.r12)} · 1개월 ${sgn(d.stock_state.r1)}`, `200일선 ${sgn(d.trend.dist200)}`]);
    $('#regimes').innerHTML = rows.map(([w, st, a, b]) => `<div class="rg"><div class="who">${esc(w)}</div><div class="st ${esc(st)}">${esc(st || '–')}</div><div class="nums">${esc(a)}<br>${esc(b)}</div></div>`).join('');
  }

  /* 확신도 그림: 10칸 막대 + 숫자 + 말 */
  function confMeter(c) {
    if (c == null) return '';
    const n = Math.round(c / 10), lab = c >= 70 ? '강함' : c >= 55 ? '보통' : c >= 45 ? '약함' : '매우 약함';
    const cls = c >= 70 ? 'hi' : c >= 55 ? 'md' : 'lo';
    return `<span class="cm ${cls}" title="확신도 ${c}/100"><span class="cm-bar">${Array.from({ length: 10 }, (_, i) => `<i class="${i < n ? 'on' : ''}"></i>`).join('')}</span><b>${c}</b><em>${lab}</em></span>`;
  }
  const median = (xs) => { const v = xs.filter((x) => x != null).sort((p, q) => p - q); if (!v.length) return null; const m = v.length >> 1; return v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2; };

  /* 판정자 A·B·C + 의견 종합 */
  function renderAI(d) {
    const a = d.ai, box = $('#f-ai');
    if (!a) { box.hidden = true; return; }
    box.hidden = false;
    $('#ai-date').textContent = `${a.date} 판정 · ${a.basis || ''}`;
    $('#ai-flow').innerHTML = (a.flow || []).map((s, i) => `${i ? '<span>→</span>' : ''}<span class="badge ${/의견 종합/.test(s) ? 'd' : ''}">${esc(s)}</span>`).join('');
    $('#judges').innerHTML = a.judges.map((j) => `
      <article class="judge">
        <div class="j-name">판정자 ${esc(j.judge)} <span class="j-role">${esc(j.role)}</span></div>
        <div class="j-line"><span class="j-v ${VC(j.verdict)}">${esc(j.verdict)}</span>${confMeter(j.confidence)}</div>
        <div class="j-sub">판단 기준</div>
        <ol class="j-num">${(j.points || j.evidence || []).slice(0, 4).map((x) => `<li>${esc(x)}</li>`).join('')}</ol>
        <details class="more"><summary>판단 이유 자세히</summary>
          <p class="j-sum">${esc(j.summary || j.headline || '')}</p>
          ${j.points && (j.evidence || []).length ? `<div class="j-sub">근거 원문(자료 수치)</div><ol class="j-num small">${j.evidence.map((x) => `<li>${esc(x)}</li>`).join('')}</ol>` : ''}
          ${(j.counter || []).length ? `<div class="j-sub con">반대 근거</div><ol class="j-num">${j.counter.map((x) => `<li>${esc(x)}</li>`).join('')}</ol>` : ''}
          ${j.top_risk ? `<div class="j-sub con">가장 큰 위험</div><p class="j-sum">${esc(j.top_risk)}</p>` : ''}
        </details>
      </article>`).join('');
    // 의견 종합: 세 판정자 가격 비교 + 중앙값 + 최종
    const J = a.judges, F = a.final || {}, FL = F.levels || {};
    const rows = [['1차 매수', (L) => (L.buy || [])[0], 'buy'], ['2차 매수', (L) => (L.buy || [])[1], 'buy'], ['손절(종가)', (L) => L.stop, 'stop'], ['1차 매도', (L) => (L.sell || [])[0], 'sell'], ['2차 매도', (L) => (L.sell || [])[1], 'sell']];
    const cell = (x) => (x == null ? '<td class="na">–</td>' : `<td>${num(x)}</td>`);
    const table = `<table class="cmp"><thead><tr><th></th>${J.map((j) => `<th>${esc(j.judge)}</th>`).join('')}<th>중앙값</th><th class="fin">최종</th></tr></thead><tbody>${rows.map(([lab, f, cls]) => {
      const vals = J.map((j) => f(j.levels || {}));
      return `<tr class="${cls}"><th>${lab}</th>${vals.map(cell).join('')}<td class="med">${median(vals) == null ? '–' : num(median(vals))}</td><td class="fin">${f(FL) == null ? '–' : num(f(FL))}</td></tr>`;
    }).join('')}</tbody></table>`;
    const D = a.d;
    const zone = (k) => { const v = [...J.map((j) => (j.levels || {})[k]).flat(), ...[].concat(FL[k] || [])].filter((x) => x != null); return v.length ? [Math.min(...v), Math.max(...v)] : null; };
    const bz = zone('buy'), sz = zone('sell'), st = [...J.map((j) => (j.levels || {}).stop), FL.stop].filter((x) => x != null);
    const auto = [bz && `매수는 <b>${num(bz[0])}~${num(bz[1])}</b> 구간`, st.length && `손절은 종가 <b>${num(Math.max(...st))}~${num(Math.min(...st))}</b> 아래(최종 ${num(FL.stop)})`, sz && `매도는 <b>${num(sz[0])}~${num(sz[1])}</b> 구간`].filter(Boolean).join(', ');
    $('#dbox').innerHTML = `<section class="dbox">
      <div class="j-name">의견 종합 <span class="j-role">${esc((a.d_reasons || []).join(' · ') || a.aggregate?.rule || '')}</span></div>
      <div class="j-line"><span class="j-v ${VC(F.verdict)}">${esc(F.verdict)}</span>${confMeter(F.confidence)}</div>
      <div class="j-sub">총평</div><p class="review">${esc((D && (D.review || D.summary)) || F.summary || F.headline || '')}</p>
      <div class="j-sub">세 판정자의 가격 비교</div>${table}
      <p class="lvnote"><b>어느 수준을 보면 되나</b> · ${D && D.levels_note ? esc(D.levels_note) : auto}</p>
      ${D ? `<details class="more"><summary>종합 판단 이유 자세히</summary>
        ${D.ruling ? `<p class="j-sum">${esc(D.ruling)}</p>` : ''}
        ${(D.adopted || []).length ? `<div class="j-sub">받아들인 근거</div><ol class="j-num">${D.adopted.map((x) => `<li>${esc(x)}</li>`).join('')}</ol>` : ''}
        ${(D.rejected || []).length ? `<div class="j-sub con">버린 근거</div><ol class="j-num">${D.rejected.map((x) => `<li>${esc(x)}</li>`).join('')}</ol>` : ''}
        ${(D.triggers || []).length ? `<div class="j-sub">판정이 바뀌는 조건</div><ol class="j-num">${D.triggers.map((x) => `<li>${esc(x)}</li>`).join('')}</ol>` : ''}
        ${D.profile ? `<div class="j-sub">종목 성격</div><p class="j-sum">${esc(D.profile)}</p>` : ''}
      </details>` : ''}
    </section>`;
  }

  /* 보조지표 */
  function renderInd(d) {
    const L = d.indicators || [];
    $('#ind-count').textContent = `${L.length}종`;
    const mx = Math.max(...L.map((x) => x.weight || 0), 0.1);
    $('#ind').innerHTML = L.map((x) => `<tr>
      <td><button class="lnk" data-g="${esc(x.key)}" data-n="${esc(x.note)}" data-t="${esc(x.name)}">${esc(x.name)}</button></td>
      <td class="val">${esc(x.value)}</td>
      <td class="tone ${x.tone > 0 ? 'p' : x.tone < 0 ? 'n' : 'z'}">${esc(x.state)}</td>
      <td class="hint"><span class="wbar" style="width:${Math.max(2, (x.weight || 0) / mx * 60)}px"></span>판단 비중 ${num(x.weight, 1)}%</td></tr>`).join('');
  }

  function renderPatterns(d) {
    $('#pat-count').textContent = `${d.patterns.length}개 · 검증된 것 ${d.patterns.filter((p) => p.valid).length}개`;
    if (!d.patterns.length) { $('#pats').innerHTML = '<tr><td class="hint">최근 10거래일에 감지된 패턴이 없습니다.</td></tr>'; return; }
    $('#pats').innerHTML = d.patterns.map((p) => {
      const s = p.stat || {};
      const eff = p.valid ? (s.ex > 0 ? ['good', '검증: 맞는 편'] : ['bad', '검증: 틀리는 편']) : ['none', '근거 없음'];
      const st = `${s.cond || ''} 20년: 20거래일 뒤 시장보다 잘 간 비율 ${num(s.hit, 1)}% (평균보다 ${sgn(s.ex, 1, '%p')}) · ${num(s.n, 0)}번`;
      return `<tr><td style="white-space:nowrap">${esc(p.date.slice(5))}</td>
        <td><button class="lnk" data-g="${esc(p.base)}" data-t="${esc(p.name)}" data-s="${esc(st)}">${esc(p.name)}</button> <span class="hint">${esc(p.kind)}</span></td>
        <td><span class="dir ${p.dir > 0 ? 'b' : 's'}">${p.dir > 0 ? '상승' : '하락'} 신호</span></td>
        <td><span class="eff ${eff[0]}">${eff[1]}</span></td></tr>`;
    }).join('');
  }

  function renderMetrics(d) {
    const t = d.trend;
    const it = [
      ['RSI(14)', num(t.rsi14, 1), t.rsi14 >= 70 ? '과열' : t.rsi14 <= 30 ? '과매도' : '중립'],
      ['ATR(14)', usd(t.atr14), `하루 평균 변동 ${num(t.atr_pct, 2)}%`],
      ['60일 변동성', num(t.vol60, 1) + '%', t.vol_group || ''],
      ['52주 고점 근접', num(t.near52, 1) + '%', `고점 ${usd(t.hi52)}`],
      ['200일선 괴리', sgn(t.dist200), `200일선 ${usd(t.ma200)}`],
      ['상대 거래량', num(t.relvol, 2) + '배', '최근 50일 평균 대비'],
      ['베타', num(t.beta, 2), '시장이 1% 움직일 때'],
      ['추세 템플릿', `${num(t.tt_score, 0)}/7`, '미너비니 조건 충족 수'],
    ];
    $('#metrics').innerHTML = it.map(([k, v, s]) => `<div class="mt"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join('');
  }

  function renderGlossary() {
    const all = { ...(G.terms || {}), ...(G.patterns || {}) };
    $('#gloss').innerHTML = Object.entries(all).map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('');
  }

  /* 설명 창 */
  const IND_GLOSS = { rsi14: 'RSI', macd_h: 'MACD 골든크로스' };
  function explain(key, title, note, stat) {
    const body = (G.patterns || {})[key] || (G.terms || {})[key] || (G.terms || {})[IND_GLOSS[key]] || (G.patterns || {})[IND_GLOSS[key]] || note || '';
    $('#pop-t').textContent = title || key;
    $('#pop-b').textContent = key === 'macd_h' ? 'MACD는 12일 지수평균에서 26일 지수평균을 뺀 값이고, 신호선은 MACD의 9일 평균입니다. MACD가 신호선 위로 올라서면 상승 탄력이 붙는 것으로, 아래로 내려가면 꺾이는 것으로 봅니다. 막대(히스토그램)는 둘의 차이입니다.' : body;
    $('#pop-s').textContent = stat || (body && note && body !== note ? note : '');
    $('#pop').hidden = false;
  }
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-g]');
    if (b) { explain(b.dataset.g, b.dataset.t || b.dataset.g, b.dataset.n, b.dataset.s); return; }
    if (e.target.id === 'pop' || e.target.closest('.pop-x')) $('#pop').hidden = true;
    const r = e.target.closest('#recent button'); if (r) load(r.dataset.t);
    const rg = e.target.closest('#range button'); if (rg) setRange(+rg.dataset.n);
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') $('#pop').hidden = true; });
  $('#search').addEventListener('submit', (e) => { e.preventDefault(); load($('#q').value); });
  window.addEventListener('hashchange', () => load(location.hash.slice(1)));

  boot().then(() => { renderRecent(); load(location.hash.slice(1) || 'AAPL'); });
})();
