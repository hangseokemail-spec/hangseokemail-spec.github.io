/* Seok's Chart — 화면 그리기. 데이터: data/index.json(종목 목록), data/t/{티커}.json(종목 분석) */
(() => {
  const $ = (s) => document.querySelector(s);
  const MINUS = '−';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const num = (x, d = 2) => (x == null || isNaN(x) ? '–' : Number(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const sgn = (x, d = 1, unit = '%') => (x == null || isNaN(x) ? '–' : (x > 0 ? '+' : x < 0 ? MINUS : '') + Math.abs(x).toFixed(d) + unit);
  const usd = (x) => (x == null ? '–' : '$' + num(x));
  const VCLASS = (v) => 'v-' + String(v || '').replace(/\s/g, '');
  const COLORS = { up: '#e03131', dn: '#1c7ed6', ma20: '#f59f00', ma50: '#7950f2', ma200: '#212529', buy: '#d6336c', sell: '#1971c2', stop: '#495057' };

  let chart = null, candle = null, priceLines = [], bars = 0, known = new Set();

  async function getJSON(url) {
    const r = await fetch(url, { cache: 'no-cache' });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }

  async function loadIndex() {
    try {
      const ix = await getJSON('data/index.json');
      const dl = $('#tickers');
      dl.innerHTML = ix.list.map((x) => `<option value="${esc(x.t)}">${esc(x.n)}${x.ai ? ' · AI 판정' : ''}</option>`).join('');
      ix.list.forEach((x) => known.add(x.t));
    } catch (e) { /* 목록이 없어도 직접 입력은 됨 */ }
  }

  function showMsg(html) {
    const m = $('#state-msg');
    m.innerHTML = html; m.hidden = !html;
  }
  function showBlocks(on) {
    ['#hero', '#main-grid', '#detail-grid', '#metrics-card'].forEach((s) => ($(s).hidden = !on));
  }

  async function load(tk) {
    tk = (tk || '').trim().toUpperCase().replace('.', '-');
    if (!tk) return;
    $('#q').value = tk;
    if (location.hash.slice(1) !== tk) history.replaceState(null, '', '#' + tk);
    showMsg(`<b>${esc(tk)}</b> 불러오는 중…`);
    try {
      const d = await getJSON(`data/t/${encodeURIComponent(tk)}.json`);
      showMsg('');
      render(d);
    } catch (e) {
      showBlocks(false); $('#ai-card').hidden = true;
      showMsg(`<b>${esc(tk)}</b>는 아직 분석 데이터가 없습니다.<br>지금은 S&amp;P 500 종목만 들어 있어요. 다른 종목은 프로젝트 채팅에서 요청하면 추가합니다.`);
    }
  }

  function finalOf(d) {
    if (d.ai && d.ai.final) return { ...d.ai.final, src: 'ai' };
    return { verdict: d.verdict, confidence: null, summary: `규칙 점수 ${sgn(d.score.total, 1, '')}점(범위 약 ${MINUS}8~+8). 학술 근거가 있는 추세·국면 지표만 더한 값입니다.`, levels: d.levels, src: 'rule' };
  }

  function render(d) {
    showBlocks(true);
    const f = finalOf(d);
    document.title = `${d.ticker} · ${f.verdict} — Seok's Chart`;
    $('#h-ticker').textContent = d.ticker;
    $('#h-name').textContent = d.name;
    $('#h-sector').textContent = d.sector || '';
    $('#h-price').textContent = usd(d.price);
    const chg = $('#h-chg'); chg.textContent = sgn(d.chg1d, 2); chg.className = 'chg ' + (d.chg1d >= 0 ? 'up' : 'dn');
    $('#h-asof').textContent = `${d.asof} 종가`;
    const phase = (f.src === 'ai' && f.phase_label) || d.phase;
    const ph = $('#h-phase'); ph.textContent = phase;
    ph.className = 'phase ' + (phase.startsWith('상승') ? 'up' : phase === '하락 추세' ? 'dn' : 'mid');
    $('#h-phase-note').textContent = (f.src === 'ai' && f.phase) ? f.phase : d.phase_note;
    $('#h-vlabel').textContent = f.src === 'ai' ? '최종 판단 · AI 합의' : '규칙 판정 · AI 판정 전';
    const v = $('#h-verdict'); v.textContent = f.verdict; v.className = 'verdict ' + VCLASS(f.verdict);
    const conf = $('.conf');
    if (f.confidence != null) { conf.hidden = false; $('#h-conf-fill').style.width = f.confidence + '%'; $('#h-conf').textContent = `확신도 ${f.confidence}`; }
    else conf.hidden = true;
    $('#h-path').innerHTML = (d.ai ? d.ai.path : ['규칙 점수만 반영']).map((p) => `<span class="badge ${/페이블/.test(p) ? 'fable' : /만장일치|합의/.test(p) ? 'ok' : ''}">${esc(p)}</span>`).join('');
    $('#h-summary').textContent = f.summary || '';

    renderRegimes(d);
    renderPlan(d, f);
    renderChart(d, f);
    renderAI(d);
    renderScore(d);
    renderPatterns(d);
    renderMetrics(d);
  }

  function renderRegimes(d) {
    const rows = [
      ['시장 SPY', d.market.state, `12개월 ${sgn(d.market.r12)}<br>1개월 ${sgn(d.market.r1)}`, d.market.above200 ? '200일선 위' : '200일선 아래'],
    ];
    if (d.sector_state) rows.push([`섹터 ${d.sector_etf}`, d.sector_state.state, `6개월 ${sgn(d.sector_state.r6)}<br>1개월 ${sgn(d.sector_state.r1)}`, d.sector_state.above200 ? '200일선 위' : '200일선 아래']);
    rows.push([d.ticker, d.stock_state.state, `12개월 ${sgn(d.stock_state.r12)}<br>1개월 ${sgn(d.stock_state.r1)}`, `200일선 ${sgn(d.trend.dist200)}`]);
    $('#regimes').innerHTML = rows.map(([who, st, nums, sub]) => `<div class="rg"><span class="who">${esc(who)}</span><span class="st ${esc(st)}">${esc(st || '–')}</span><span class="nums">${nums.replace('<br>', ' · ')}<br>${esc(sub)}</span></div>`).join('');
  }

  function renderPlan(d, f) {
    const L = f.levels || d.levels; const p = d.price;
    const dist = (x) => (x == null ? '' : sgn((x / p - 1) * 100));
    const rows = [];
    (L.buy || []).forEach((x, i) => rows.push(['buy', `매수 ${i + 1}차`, x]));
    if (!(L.buy || []).length) rows.push(['buy', '분할매수', null, '지금은 매수 구간 아님']);
    rows.push(['stop', '손절', L.stop]);
    rows.push(['sep']);
    (L.sell || []).forEach((x, i) => rows.push(['sell', `매도 ${i + 1}차`, x]));
    if (d.levels.trail) rows.push(['stop', '추적 손절', d.levels.trail, '22일 고점 − 3×ATR']);
    $('#plan').innerHTML = rows.map(([c, k, x, note]) => c === 'sep' ? '<tr class="sep"><td colspan="3"></td></tr>' :
      `<tr class="${c}"><td class="k">${esc(k)}</td><td class="p">${x == null ? `<span class="hint">${esc(note || '–')}</span>` : usd(x)}</td><td class="d">${x == null ? '' : note ? `<span title="${esc(note)}">${dist(x)}</span>` : dist(x)}</td></tr>`).join('');
    $('#plan-src').textContent = f.src === 'ai' ? 'AI 합의 가격' : '엔진 계산 가격';
  }

  function renderChart(d, f) {
    const c = d.chart; bars = c.t.length;
    const el = $('#chart');
    if (!chart) {
      chart = LightweightCharts.createChart(el, {
        autoSize: true,
        layout: { background: { color: '#ffffff' }, textColor: '#4b5563', fontFamily: 'Pretendard, sans-serif', fontSize: 12 },
        grid: { vertLines: { color: '#f3f4f6' }, horzLines: { color: '#f3f4f6' } },
        rightPriceScale: { borderVisible: false, scaleMargins: { top: 0.08, bottom: 0.22 } },
        timeScale: { borderVisible: false, rightOffset: 4 },
        crosshair: { mode: 0 },
        localization: { locale: 'ko-KR', priceFormatter: (x) => '$' + x.toFixed(2) },
      });
    } else {
      chart.remove(); chart = null; priceLines = [];
      return renderChart(d, f);
    }
    const ts = c.t;
    candle = chart.addCandlestickSeries({ upColor: COLORS.up, downColor: COLORS.dn, borderVisible: false, wickUpColor: COLORS.up, wickDownColor: COLORS.dn });
    candle.setData(ts.map((t, i) => ({ time: t, open: c.o[i], high: c.h[i], low: c.l[i], close: c.c[i] })));
    const line = (key, color, w) => {
      const s = chart.addLineSeries({ color, lineWidth: w, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false });
      s.setData(ts.map((t, i) => (c[key][i] == null ? { time: t } : { time: t, value: c[key][i] })));
    };
    line('ma20', COLORS.ma20, 1.5); line('ma50', COLORS.ma50, 1.5); line('ma200', COLORS.ma200, 2);
    const vol = chart.addHistogramSeries({ priceFormat: { type: 'volume' }, priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false });
    chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
    vol.setData(ts.map((t, i) => ({ time: t, value: c.v[i], color: c.c[i] >= (c.c[i - 1] ?? c.o[i]) ? 'rgba(224,49,49,.28)' : 'rgba(28,126,214,.28)' })));
    const L = f.levels || d.levels;
    const pl = (price, color, title, style) => price != null && priceLines.push(candle.createPriceLine({ price, color, lineWidth: 1.5, lineStyle: style, axisLabelVisible: true, title }));
    (L.buy || []).forEach((x, i) => pl(x, COLORS.buy, `매수${i + 1}`, 2));
    (L.sell || []).forEach((x, i) => pl(x, COLORS.sell, `매도${i + 1}`, 2));
    pl(L.stop, COLORS.stop, '손절', 1);
    const mk = d.patterns.filter((p) => p.valid).map((p) => ({ time: p.date, position: p.dir > 0 ? 'belowBar' : 'aboveBar', color: p.dir > 0 ? COLORS.up : COLORS.dn, shape: p.dir > 0 ? 'arrowUp' : 'arrowDown', text: p.name }));
    candle.setMarkers(mk.sort((a, b) => (a.time < b.time ? -1 : 1)));
    setRange(Number(document.querySelector('#range .on')?.dataset.n || 130));
  }
  function setRange(n) {
    if (!chart) return;
    chart.timeScale().setVisibleLogicalRange({ from: Math.max(0, bars - n), to: bars + 3 });
  }

  function lvText(l) {
    if (!l) return '';
    const b = (l.buy || []).map(usd).join(' / ') || '없음';
    const s = (l.sell || []).map(usd).join(' / ') || '없음';
    return `매수 ${b}<br>손절 ${usd(l.stop)} · 매도 ${s}`;
  }

  function renderAI(d) {
    const card = $('#ai-card');
    if (!d.ai) {
      card.hidden = false;
      $('#ai-date').textContent = '';
      $('#ai-flow').innerHTML = '';
      $('#judges').innerHTML = `<div class="msg" style="grid-column:1/-1;margin:0">이 종목은 아직 AI 판정자 합의가 없습니다. 위 판단은 규칙 점수만으로 낸 1차 판정입니다.<br>프로젝트 채팅에서 <b>"${esc(d.ticker)} 분석"</b>을 요청하면 오퍼스 3명이 판정하고, 필요하면 페이블이 중재해 여기에 올라옵니다.</div>`;
      $('#fable').innerHTML = '';
      return;
    }
    const a = d.ai; card.hidden = false;
    $('#ai-date').textContent = `${a.date} 판정 · ${a.basis || ''}`;
    $('#ai-flow').innerHTML = (a.flow || []).map((s, i) => `${i ? '<span class="arrow">→</span>' : ''}<span class="badge ${/페이블/.test(s) ? 'fable' : ''}">${esc(s)}</span>`).join('');
    $('#judges').innerHTML = a.judges.map((j) => `
      <article class="judge">
        <div class="j-top"><div><div class="j-name">오퍼스 ${esc(j.judge)}</div><div class="j-role">${esc(j.role)}</div></div>
          <div style="text-align:right"><div class="j-v ${VCLASS(j.verdict)}">${esc(j.verdict)}</div><div class="j-conf">확신도 ${esc(j.confidence)}</div></div></div>
        <p class="j-sum">${esc(j.summary)}</p>
        <div class="j-lv">${lvText(j.levels)}</div>
        <details class="more"><summary>근거 ${(j.evidence || []).length}개 · 반대 근거 ${(j.counter || []).length}개 보기</summary>
          <div class="j-sub">근거</div><ul class="j-list">${(j.evidence || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
          <div class="j-sub con">반대 근거</div><ul class="j-list">${(j.counter || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
          ${j.top_risk ? `<div class="j-sub con">가장 큰 위험</div><p class="j-sum" style="font-size:12.5px">${esc(j.top_risk)}</p>` : ''}
        </details>
      </article>`).join('');
    const fb = a.fable;
    $('#fable').innerHTML = fb ? `
      <section class="fable">
        <div class="j-top"><div><div class="j-name">페이블 · 중재</div><div class="j-role">${esc((a.fable_reasons || []).join(' · '))}</div></div>
          <div style="text-align:right"><div class="j-v ${VCLASS(fb.verdict)}">${esc(fb.verdict)}</div><div class="j-conf">확신도 ${esc(fb.confidence)}</div></div></div>
        <p class="j-sum" style="margin-top:10px">${esc(fb.summary)}</p>
        ${fb.ruling ? `<div class="j-sub">중재 이유</div><p class="j-sum" style="font-size:13px">${esc(fb.ruling)}</p>` : ''}
        ${(fb.triggers || []).length ? `<div class="j-sub">판정이 바뀌는 조건</div><ul class="j-list trig">${fb.triggers.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}
        <details class="more"><summary>채택 ${(fb.adopted || []).length}개 · 기각 ${(fb.rejected || []).length}개 근거${fb.profile ? ' · 종목 프로필' : ''} 보기</summary>
          ${fb.profile ? `<div class="j-sub">처음 보는 종목 프로필</div><p class="j-sum" style="font-size:13px">${esc(fb.profile)}</p>` : ''}
          <div class="fable-grid">
            <div><div class="j-sub">채택한 근거</div><ul class="j-list">${(fb.adopted || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
            <div><div class="j-sub con">기각한 근거</div><ul class="j-list">${(fb.rejected || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
          </div>
        </details>
      </section>` : '';
  }

  function renderScore(d) {
    const rows = d.score.items.map((x) => {
      const cls = x.points > 0 ? 'pos' : x.points < 0 ? 'neg' : 'zero';
      return `<tr><td>${esc(x.name)}<span class="gr">${esc(x.grade)}</span><span class="why">${esc(x.why)}</span></td><td class="val">${esc(x.value)}</td><td class="pt ${cls}">${sgn(x.points, 1, '')}</td></tr>`;
    }).join('');
    $('#score').innerHTML = `<tbody>${rows}</tbody><tfoot><tr><td>합계 → <span class="${VCLASS(d.verdict)}">${esc(d.verdict)}</span></td><td></td><td class="pt">${sgn(d.score.total, 1, '')}</td></tr></tfoot>`;
  }

  function renderPatterns(d) {
    if (!d.patterns.length) { $('#pats').innerHTML = '<tbody><tr><td class="hint">최근 10거래일에 감지된 패턴이 없습니다.</td></tr></tbody>'; return; }
    const rows = d.patterns.map((p) => {
      const s = p.stat || {};
      const eff = p.valid ? (s.ex > 0 ? ['good', '검증: 맞는 편'] : ['bad', '검증: 틀리는 편']) : ['none', '근거 없음'];
      return `<tr><td style="white-space:nowrap">${esc(p.date.slice(5))}</td>
        <td><b>${esc(p.name)}</b> <span class="hint">${esc(p.kind)}</span><div class="stat">${esc(s.cond || '')} · 적중 ${num(s.hit, 1)}% · 기준 대비 ${sgn(s.ex, 1, '%p')} · t ${s.t == null ? '–' : sgn(s.t, 1, '')} · ${num(s.n, 0)}건</div></td>
        <td><span class="dir ${p.dir > 0 ? 'b' : 's'}">${p.dir > 0 ? '매수' : '매도'}</span></td>
        <td><span class="eff ${eff[0]}">${eff[1]}</span></td></tr>`;
    }).join('');
    $('#pats').innerHTML = `<thead><tr><th>날짜</th><th>패턴 · 지금 조건의 20년 통계</th><th>신호</th><th>판정</th></tr></thead><tbody>${rows}</tbody>`;
  }

  function renderMetrics(d) {
    const t = d.trend;
    const m = [
      ['RSI(14)', num(t.rsi14, 1), t.rsi14 >= 70 ? '과매수 구간' : t.rsi14 <= 30 ? '과매도 구간' : '중립'],
      ['ATR(14)', usd(t.atr14), `하루 평균 진폭 ${num(t.atr_pct, 2)}%`],
      ['60일 변동성', num(t.vol60, 1) + '%', t.vol_group],
      ['52주 고점 근접', num(t.near52, 1) + '%', `고점 ${usd(t.hi52)}`],
      ['200일선 괴리', sgn(t.dist200), `200일선 ${usd(t.ma200)}`],
      ['상대 거래량', t.relvol == null ? '–' : num(t.relvol, 2) + '배', '최근 50일 평균 대비'],
    ];
    $('#metrics').innerHTML = m.map(([k, v, s]) => `<div class="m"><div class="k">${esc(k)}</div><div class="v">${esc(v)}</div><div class="s">${esc(s)}</div></div>`).join('');
  }

  $('#search').addEventListener('submit', (e) => { e.preventDefault(); load($('#q').value); });
  $('#range').addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return;
    document.querySelectorAll('#range button').forEach((x) => x.classList.toggle('on', x === b));
    setRange(Number(b.dataset.n));
  });
  window.addEventListener('hashchange', () => load(location.hash.slice(1)));
  loadIndex();
  load(location.hash.slice(1) || 'AAPL');
})();
