/* 석스 브리프 Port 탭 — 자산관리사 추천 포트(모아보기 판단의 추천 카드)를 브리프 모양으로 그대로 (석스님 12/11 17:42 "이건 매일 볼만할것 같아")
   자료는 공개 저장소에 없다 — 자산관리사와 같은 장부 API(/api/wealth/book, 잠금 쿠키 Path=/api)에서 이 화면이 받아 그릴 뿐, 어디에도 저장·전송하지 않는다.
   잠금이 안 풀린 기기는 비밀번호 칸(/api/radar/login — 자산관리사·실적 레이더와 같은 잠금, 기기마다 한 번).
   근거 9칸 순서·이름은 wealth/panels.js와 같게 둔다('fit' = '보유 포트와 궁합' — 12/11 석스님 '내 포트와 맞나' 말 바꿈). 칸 원본은 core/wealth/JUDGE.md 14절. */
(function () {
  const NINE = [['flow', '시대 흐름'], ['growth', '성장(실적)'], ['est', '추정치 변화'], ['val', '밸류(선행 PER·PEG)'], ['trend', '추세'], ['money', '자금흐름'], ['fit', '보유 포트와 궁합'], ['counter', '반론'], ['break', '깨지는 조건']];
  const DIRK = {'공격 강화': 'atk', '방어 보강': 'def', 'MDD 낮추기': 'mdd', '편집장 포트': 'editor', '바벨': 'barbell'};
  const ETF_RE = /^(DBMF|BTAL|GLD|IAU|USMV|QQQ|QQQM|SPY|VOO|IVV|RSP|TLT|IEF|SHY|BIL|SGOV|SCHD|VIG|SMH|SOXX|XL.|KMLM|CTA|TAIL)$/;
  const arr = x => Array.isArray(x) ? x : x ? [x] : [];
  const txt = x => x == null ? '' : typeof x === 'string' || typeof x === 'number' ? String(x) : x.text || x.what || x.why || x.line || '';
  const LV = v => { const l = v && v.level; return l === 'g' || l === 'ok' ? 'g' : l === 'r' || l === 'warn' ? 'r' : l === 'y' || l === 'mid' ? 'y' : 'n'; };
  const LVW = {g: '좋음', y: '보통', r: '조심', n: '자료 없음'};
  const sg = (x, d = 1) => x == null || !isFinite(x) ? '–' : pct(+x, d);
  const p0 = x => x == null || x === '' ? '–' : `${x}%`;
  let T100 = null;   // TOP100 분석이 있는 티커(공개 /top100/data만 읽음)

  async function loadT100() {
    if (T100) return T100;
    T100 = new Set();
    const [a, b] = await Promise.all([get('/top100/data/top100.json').catch(() => null), get('/top100/data/ext150.json').catch(() => null)]);
    [a, b].forEach(d => ((d && d.rows) || []).forEach(r => r.t && T100.add(String(r.t).toUpperCase())));
    return T100;
  }
  const tk = t => { const k = String(t || '').toUpperCase(), c = k === 'GOOG' ? 'GOOGL' : k === 'BRK-B' || k === 'BRK.B' ? 'BRK-A' : k; return T100 && T100.has(c) ? `<a href="/top100/#co-${esc(c.toLowerCase())}" target="_blank" rel="noopener">${esc(k)}</a>` : esc(k); };

  async function book() {
    try {
      await fetch('/api/radar/me', {cache: 'no-store'}).catch(() => null);   // 옛 쿠키(Path=/api/radar)를 /api 전체로 다시 심음
      const r = await fetch('/api/wealth/book', {cache: 'no-store'});
      if (r.status === 401 || r.status === 403) return {lock: true};
      if (!r.ok) return {err: `서버 ${r.status}`};
      const j = await r.json();
      return {b: j.book || null};
    } catch (e) { return {err: '서버에 닿지 못함'}; }
  }

  /* 판단 고르기 — 모아보기 판단(wealth/panels.js judgmentFor('all')와 같음) */
  function picksOf(j) {
    if (arr(j.picks).length) return arr(j.picks).map(p => Object.assign({}, p, {title: p.title || p.ticker || p.direction, ev: p.evidence || p.cells || {}}));
    return arr(j.alternatives).map((a, i) => {
      const pth = arr(j.paths)[i] || {};
      return {title: a.direction || a.dir || `대안 ${i + 1}`, thesis: a.thesis || '', why: a.why, in: a.in, out: a.out, weights: a.weights || pth.weights_after, backtest: a.backtest || pth.backtest_after, ev: {}};
    });
  }
  const kindOf = (p, k) => (arr(p.holdings).find(h => h.ticker === k) || {}).kind || (ETF_RE.test(k) ? 'ETF' : '기업');
  function firstLine(s) { const t = txt(s).split('—').slice(1).join('—').trim() || txt(s); const m = t.match(/^(.+?[.다요])(\s|$)/); return (m ? m[1] : t).trim(); }

  /* 비중 막대 — 100% 가로 막대 한 줄 + 아래 이름표. 기업은 진한 색, ETF는 옅은 색 */
  function wbar(p) {
    const W = Object.entries(p.weights || {}).map(([k, v]) => [k, +v]).filter(([, v]) => v > 0);
    if (!W.length) return '';
    const sum = W.reduce((a, [, v]) => a + v, 0) || 100;
    const rows = W.map(([k, v]) => ({k, v, etf: kindOf(p, k) === 'ETF'})).sort((x, y) => (x.etf - y.etf) || (y.v - x.v));
    let ci = 0, ei = 0;
    rows.forEach(r => { r.col = r.etf ? PALETTE[(ei++ + 3) % PALETTE.length] : PALETTE[ci++ % PALETTE.length]; });
    return `<div class="pt-bar" role="img" aria-label="${esc(p.title || '')} 비중">${rows.map(r => `<i class="${r.etf ? 'e' : ''}" style="width:${(r.v / sum * 100).toFixed(2)}%;background:${r.col}" title="${esc(r.k)} ${r.v}%">${r.v / sum >= 0.09 ? esc(r.k) : ''}</i>`).join('')}</div>
      <ul class="pt-leg">${rows.map(r => `<li><i class="${r.etf ? 'e' : ''}" style="background:${r.col}"></i><b>${tk(r.k)}</b> <span class="num">${fmt(r.v, r.v % 1 ? 1 : 0)}%</span>${r.etf ? ' <small>ETF</small>' : ''}</li>`).join('')}</ul>`;
  }
  /* 근거 9칸 — 색 칸 3×3(누르면 아래 펼친 목록의 그 줄로) */
  function nine(ev, id) {
    return `<div class="pt-nine" aria-label="근거 9칸">${NINE.map(([k, nm]) => { const v = ev && ev[k], l = LV(v); return `<a href="#${id}-${k}" class="pt-c ${l}" data-pt="${id}-${k}" title="${esc(txt(v) || '자료 없음')}"><b>${nm}</b><small>${LVW[l]}</small></a>`; }).join('')}</div>`;
  }
  function evList(ev, id) {
    return `<ol class="pt-ev">${NINE.map(([k, nm]) => { const v = ev && ev[k], l = LV(v); return `<li class="${l}" id="${id}-${k}"><b>${nm}</b><span data-g>${v && txt(v) ? esc(txt(v)) : '<span class="note">자료 없음</span>'}${v && v.asof ? ` <small>(${esc(v.asof)})</small>` : ''}</span></li>`; }).join('')}</ol>`;
  }
  /* 백테스트 — 이 포트와 QQQ(3년·5년 위 CAGR 아래 MDD) */
  function btTable(bt, bm) {
    if (!bt || !Object.keys(bt).length) return '<p class="note">백테스트 없음</p>';
    const q = (bm && bm.QQQ) || {};
    const c = x => x && x.cagr != null ? `${x.cagr}%` : '–', m = x => x && x.mdd != null ? `${x.mdd}%` : '–';
    const row = (n, b) => `<tr><td><b>${n}</b></td><td>${c(b['3y'])}<small><br>${m(b['3y'])}</small></td><td>${c(b['5y'])}<small><br>${m(b['5y'])}</small></td><td>${p0(b['2022_mdd'])}</td><td>${c(b['1y'])}<small><br>${m(b['1y'])}</small></td><td>${b.beta ?? '–'}</td></tr>`;
    return `<table class="board num pt-bt"><thead><tr><th></th><th>3년</th><th>5년</th><th>2022 낙폭</th><th>1년</th><th>베타</th></tr></thead><tbody>${row('이 포트', bt)}${Object.keys(q).length ? row('QQQ', q) : ''}</tbody></table><p class="note pt-cap">위는 연 수익률(CAGR), 아래는 가장 깊은 낙폭(MDD). 오늘 고른 종목으로 과거를 돌린 값이라 수익은 부풀려진다 — 낙폭 비교용.</p>`;
  }
  /* 추천 뒤 실제 — 서버 perf.py가 추천 날부터 쌓는 성적(장부 perf.model.ports) */
  function after(perf, dir) {
    const k = DIRK[dir], P = (perf && perf.model && perf.model.ports) || {};
    const pt = k && (P[`blank-all-${k}`]);
    const v = pt && pt.periods && pt.periods.all && pt.periods.all.pct;
    return pt && v != null ? `<p class="pt-after">추천한 날(${esc(sdate(pt.start || ''))}) 뒤 실제 <b class="num ${cls(v)}">${sg(v)}</b></p>` : '';
  }
  function pickLine(perf, t) {
    const m = perf && perf.model; if (!m || !t) return '';
    const l = arr(m.lines).filter(x => x.ticker === t).slice(-1)[0];
    if (l) return `<li>${esc(l.line)}${l.sold ? ' · 판 것으로 기록' : ''}</li>`;
    return arr(m.pending).some(x => x.ticker === t) ? `<li><b>${esc(t)}</b> 추천만 — 아직 담지 않음(트리거가 울리면 그날 종가로 기록)</li>` : '';
  }
  function holds(p, id) {
    const H = arr(p.holdings); if (!H.length) return '';
    return `<details class="pt-more"><summary>담은 것 ${H.length}개 — 고른 이유</summary><table class="board pt-ht"><thead><tr><th>종목</th><th>비중</th><th>고른 이유</th></tr></thead><tbody>${H.map((h, k) => `<tr><td><b>${tk(h.ticker)}</b><small><br>${esc(h.kind || kindOf(p, h.ticker))}</small></td><td class="num">${esc(h.weight)}%</td><td class="pt-why"><span data-g>${esc(txt(h.why) || '')}</span>${h.evidence ? `<details class="pt-hev"><summary>근거 9칸</summary>${nine(h.evidence, `${id}h${k}`)}${evList(h.evidence, `${id}h${k}`)}</details>` : ''}</td></tr>`).join('')}</tbody></table></details>`;
  }
  function card(p, i, j, perf) {
    const id = `pt${i}`, filled = NINE.filter(([k]) => p.ev[k] && txt(p.ev[k])).length, watch = filled < 6;
    const thesis = p.thesis || firstLine(p.why) || '';
    const ins = [p.ticker, ...arr(p.in)].filter(Boolean).map(txt), outs = arr(p.out).map(txt);
    const pl = ins.map(t => pickLine(perf, t)).filter(Boolean).join('');
    const ed = /편집장/.test(p.title || p.direction || '');
    return `<article class="pt-card${watch ? ' watch' : ''}">
      <header><span class="rk">${i + 1}</span><h3>${esc(p.title || '')}</h3><span class="bf-chip ${watch ? 'pt-w' : 'pt-ok'}">${watch ? '관찰' : '추천'}</span></header>
      ${thesis ? `<p class="pt-th" data-g>${esc(thesis)}</p>` : ''}
      ${p.note ? `<p class="note" data-g>${esc(txt(p.note))}</p>` : ''}
      <div class="pt-g">
        <div><p class="lab">담는 것</p>${wbar(p) || '<p class="note">비중 자료 없음</p>'}${ins.length || outs.length || p.when ? `<p class="pt-io">${outs.length ? `<span><b>뺀다</b> ${outs.map(tk).join(', ')}</span>` : ''}${ins.length ? `<span><b>넣는다</b> ${ins.map(tk).join(', ')}</span>` : ''}${p.when ? `<span><b>언제</b> ${esc(txt(p.when))}</span>` : ''}</p>` : ''}</div>
        <div><p class="lab">근거 9칸 <small>초록 좋음 · 노랑 보통 · 빨강 조심</small></p>${nine(p.ev, id)}${watch ? `<p class="note">근거 숫자 ${filled}/9칸 — 3칸 넘게 비어 '추천' 대신 '관찰'.</p>` : ''}</div>
      </div>
      <p class="lab pt-lab2">과거로 돌려 보면</p>${btTable(p.backtest || {}, j.benchmarks)}${after(perf, p.direction || p.title)}
      ${pl ? `<ul class="pt-pl">${pl}</ul>` : ''}
      ${ed && j.editor && j.editor.honest ? `<p class="note">${esc(j.editor.honest)}</p>` : ''}
      <details class="pt-more"><summary>근거 순서대로 읽기</summary>${evList(p.ev, id)}${ed && j.editor && j.editor.method ? `<p class="note">고른 방법: ${esc(j.editor.method)}</p>` : ''}</details>
      ${holds(p, id)}
    </article>`;
  }
  /* 예전 판단(picks 없이 model_ports만) — 백지 협의체 표 */
  function oldTable(M, perf) {
    return `<h2 class="sec">백지 협의체 포트 <small>석스님 포트와 상관없이 방향별로 짠 것</small></h2><div class="pt-scroll"><table class="board num"><thead><tr><th>방향</th><th>담는 것</th><th>3년 CAGR</th><th>3년 MDD</th><th>2022 낙폭</th><th>베타</th></tr></thead><tbody>${M.map(m => { const b = m.backtest || {}; return `<tr><td><b>${esc(m.direction || '')}</b>${after(perf, m.direction)}</td><td class="pt-l">${arr(m.holdings).map(h => `${tk(h.ticker)} ${esc(h.weight)}`).join(' · ')}</td><td>${p0((b['3y'] || {}).cagr)}</td><td>${p0((b['3y'] || {}).mdd)}</td><td>${p0(b['2022_mdd'])}</td><td>${b.beta ?? '–'}</td></tr>`; }).join('')}</tbody></table></div>`;
  }
  function when(iso) {
    const d = new Date(iso); if (isNaN(d)) return esc(String(iso || '').slice(0, 16).replace('T', ' '));
    const k = new Date(d.getTime() + 9 * 3600e3), p = x => String(x).padStart(2, '0');
    return `${k.getUTCMonth() + 1}월 ${k.getUTCDate()}일(${'일월화수목금토'[k.getUTCDay()]}) ${p(k.getUTCHours())}:${p(k.getUTCMinutes())}`;
  }
  function lockBox(el, msg) {
    el.innerHTML = `<section class="pt-lock"><p class="bf-kick">자산관리사 추천 포트</p><h1 class="head">잠긴 칸입니다</h1>
      <p data-g>추천 포트는 석스님 장부에서 나오는 판단이라 공개 화면에 싣지 않습니다. 자산관리사·실적 레이더와 같은 비밀번호로 이 기기를 한 번 열면, 그다음부터는 이 탭에서 바로 보입니다.</p>
      <form class="ch-find lk-f" autocomplete="off"><label for="pt-p">비밀번호</label><input id="pt-p" type="password" name="pw" style="text-transform:none" autocomplete="current-password"><button type="submit">열기</button><span class="note lk-e" role="alert">${msg ? esc(msg) : ''}</span></form>
      <p class="note">자산관리사에서 보기: <a href="/wealth/">석스 자산관리사 ›</a></p></section>`;
    const f = el.querySelector('form'), err = el.querySelector('.lk-e');
    f.onsubmit = async ev => {
      ev.preventDefault(); err.textContent = ''; const b = f.querySelector('button'); b.disabled = true;
      try {
        const r = await fetch('/api/radar/login', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({pw: f.pw.value})});
        const j = await r.json().catch(() => ({}));
        if (!r.ok) { err.textContent = j.error || `안 됐어요(${r.status})`; b.disabled = false; return; }
      } catch (e) { err.textContent = '서버에 닿지 못했어요'; b.disabled = false; return; }
      show(el);
    };
  }

  async function show(el) {
    if (!el.dataset.done) el.innerHTML = '<div class="empty">자산관리사 장부를 여는 중입니다.</div>';
    const [res] = await Promise.all([book(), loadT100()]);
    if (res.lock) return lockBox(el);
    if (res.err) { el.innerHTML = `<div class="empty">자산관리사 장부에 닿지 못했습니다(${esc(res.err)}). 잠시 뒤 다시 열어 주세요. <a href="/wealth/">자산관리사 ›</a></div>`; return; }
    const B = res.b || {}, J = B.judgments || {}, j = J.all && J.all.latest;
    if (!j) { el.innerHTML = '<div class="empty">아직 모아보기 판단이 없습니다. 판단이 나오면 추천 포트가 여기에 뜹니다.</div>'; return; }
    el.dataset.done = 1;
    const P = picksOf(j), M = arr(j.model_ports), perf = B.perf || {};
    const bm = j.benchmarks ? Object.entries(j.benchmarks).map(([k, v]) => `${esc(k)} ${p0(((v || {})['3y'] || {}).cagr)}·${p0(((v || {})['3y'] || {}).mdd)}`).join(' · ') : '';
    const sc = perf.score && perf.score.month;
    el.innerHTML = `<p class="dateline bf-date"><b>자산관리사 판단</b>${j.at ? ` · ${when(j.at)}` : ''} · 모아보기 기준</p>
      <section class="pt-top"><p class="bf-kick">자산관리사 추천 포트</p>
        <h1 class="head">${esc(j.thesis || j.headline || '지금 시대에 맞춰 짠 포트')}</h1>
        ${j.thesis && j.headline && j.headline !== j.thesis ? `<p class="lede" data-g>${esc(j.headline)}</p>` : ''}
        ${sc ? `<p class="pt-sc">이번 달 <b>S&amp;P 500</b> <span class="num ${cls(sc.spy)}">${sg(sc.spy)}</span> · <b>${esc(sc.model_label || '추천 포트')}</b> <span class="num ${cls(sc.model)}">${sg(sc.model)}</span></p>` : ''}
      </section>
      ${P.length ? `<h2 class="sec">추천 ${P.length} <small>포트마다 한 문장 논지 · 담는 것 · 근거 9칸 · 과거 성적</small></h2><div class="pt-cards">${P.map((p, i) => card(p, i, j, perf)).join('')}</div>` : '<p class="note">이번 판단엔 추천이 없습니다.</p>'}
      ${M.length && !arr(j.picks).length ? oldTable(M, perf) : ''}
      ${bm ? `<p class="note">비교(3년 CAGR·MDD) — ${bm}</p>` : ''}
      <p class="note bf-foot">투자 권유가 아니라 장부 자료로 낸 점검이다. 결정은 석스님 몫. 계좌별 판단·백테스트·트리거는 <a href="/wealth/">자산관리사</a>에서. 종목 이름을 누르면 TOP100 분석.</p>`;
    if (typeof gloss === 'function') gloss(el);
    el.querySelectorAll('[data-pt]').forEach(a => a.onclick = ev => {
      ev.preventDefault();
      const li = el.querySelector('#' + CSS.escape(a.dataset.pt)); if (!li) return;
      const d = li.closest('details'); if (d) d.open = true;
      const d2 = d && d.parentElement && d.parentElement.closest('details'); if (d2) d2.open = true;
      el.querySelectorAll('.pt-ev li.on').forEach(x => x.classList.remove('on')); li.classList.add('on');
      li.scrollIntoView({behavior: 'smooth', block: 'center'});
    });
  }
  window.BRIEF_PORT = {show};
})();
