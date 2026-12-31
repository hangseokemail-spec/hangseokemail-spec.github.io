/* Seok's Picker(예전 이름 Seok's Chart) v0.4 — 화면 그리기. 데이터: data/index.json, data/t/{티커}.json, data/glossary.json */
(() => {
  const $ = (s) => document.querySelector(s);
  const MINUS = '−';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const num = (x, d = 2) => (x == null || isNaN(x) ? '–' : Number(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const sgn = (x, d = 1, unit = '%') => (x == null || isNaN(x) ? '–' : (x > 0 ? '+' : x < 0 ? MINUS : '') + Math.abs(x).toFixed(d) + unit);
  const usd = (x) => (x == null ? '–' : '$' + num(x));
  const VC = (v) => 'v-' + String(v || '').replace(/\s/g, '');
  /* 미너비니 SEPA 결론 칩(판정·국면 옆): 매수 후보 빨강 · 관심 목록 주황 · 탈락 회색 · 자료 부족 점선 */
  const SEPA_CLS = { '매수 후보': 'sv-buy', '관심 목록': 'sv-wait', 탈락: 'sv-no' };
  function sepaChip(sv, st, tt, rs, cls) {
    const k = SEPA_CLS[sv] || 'sv-na';
    const tip = sv ? `미너비니 SEPA 결론 · 스테이지 ${st ?? '–'} · 상승 추세 조건 ${tt ?? '–'}/8 · RS 등급 ${rs != null ? Math.round(rs) : '–'}` : '미너비니 SEPA — 상장 기간이 짧아(200거래일 미만) 판단하지 않음';
    return `<span class="sepa-chip ${k}${cls ? ' ' + cls : ''}" title="${esc(tip)}"><i>SEPA</i>${esc(sv || '자료 부족')}</span>`;
  }
  const COL = { up: '#e03131', dn: '#1c7ed6', ma20: '#f59f00', ma50: '#7950f2', ma200: '#212529', buy: '#d6336c', sell: '#1971c2', stop: '#495057', sig: '#7f858c', macd: '#e8590c', rsi: '#00917a' };
  const RECENT_KEY = 'seoks-chart-recent-v1';

  let G = { patterns: {}, terms: {} }, FK = {}, IX = null, LIVE = null;
  /* 지금 가격: 종가 날짜보다 새로운 값이면 쓴다. 화면 표시용이고 판정과 TOP10 고르기는 확정 종가로 한다(2026-12-23 석스님) */
  const etDate = (ts) => new Date(ts * 1000).toLocaleDateString('en-CA', { timeZone: 'America/New_York' });
  const kstTime = (ts) => new Date(ts * 1000).toLocaleString('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });
  function liveOf(tk, asof) {
    const q = LIVE && LIVE.q && LIVE.q[tk];
    if (!q || !asof || etDate(q[2]) <= asof) return null;
    return { p: q[0], chg: q[1], ts: q[2], vol: q[3] };
  }
  /* 12/01 선생님 "토큰 안 드는 실시간에 가까운 시세": 서버(Picker 받는 곳 GET /quote)가 대신 받아 줌. 12/23부터 장중엔 연 종목 5초, 보드 15초마다.
     서버가 안 되면(다른 주소에서 열었거나 서버 꺼짐) 30분마다 쓰는 data/live.json 그대로. 거래량은 live.json 것을 둔다. */
  const QSRV = 'https://picker-api.3-34-169-45.sslip.io';
  let QLAST = 0;
  const usOpen = () => { const n = new Date(new Date().toLocaleString('en-US', { timeZone: 'America/New_York' })), m = n.getHours() * 60 + n.getMinutes();
    return n.getDay() > 0 && n.getDay() < 6 && m >= 570 && m <= 980; };
  async function loadQuotes() {
    if (location.origin !== 'https://seoks.app' || !usOpen() || document.hidden) return false;
    let t10 = []; try { t10 = T10 && T10.pool ? T10.pool.slice(0, 19).map((z) => z.t) : []; } catch (e) { /* 아직 TOP10 전 */ }
    const want = cur && !$('#tk-tabs').hidden ? [cur.ticker, 'SPY'] : [...new Set(['SPY', ...t10, ...(IX ? IX.list.filter((x) => x.top).map((x) => x.t) : [])])];
    try {
      const r = await fetch(`${QSRV}/quote?t=${encodeURIComponent(want.slice(0, 120).join(','))}`, { cache: 'no-store' });
      if (!r.ok) return false;
      const j = await r.json(); LIVE = LIVE || { q: {} }; LIVE.q = LIVE.q || {};
      for (const [t, v] of Object.entries(j.q || {})) { const o = LIVE.q[t]; LIVE.q[t] = [v[0], v[1], v[2], o && etDate(o[2]) === etDate(v[2]) ? o[3] : (o ? o[3] : 0)]; }
      LIVE.fast = j.at; QLAST = Date.now(); return true;
    } catch (e) { return false; }
  }
  async function loadLive() { try { LIVE = await getJSON('data/live.json'); } catch (e) { LIVE = null; } await loadQuotes(); }
  const redraw = () => { if (cur && !$('#tk-tabs').hidden) { renderTop(cur); renderSepa(cur); if (TK.tab === 'sayo') renderSayo(cur); } else if (!$('#board').hidden) showBoard(); };
  setInterval(async () => { await loadLive(); INTRA = null; redraw(); }, 300000);
  /* 가격 글자만 바꾼다(판을 다시 그리면 읽던 자리와 펼친 칸이 흔들린다). 매매 계획의 거리는 1분마다 다시 그린다 */
  function paintQuotes() {
    if (cur && !$('#tk-tabs').hidden) {
      const lv = liveOf(cur.ticker, cur.asof); if (!lv) return;
      const chg = $('#h-chg'); $('#h-price').textContent = usd(lv.p); chg.textContent = sgn(lv.chg, 2); chg.className = 'chg ' + (lv.chg >= 0 ? 'up' : 'dn');
      const at = $('#h-asof .q-at'); if (at) at.textContent = kstTime(lv.ts); else renderTop(cur);
      return;
    }
    if ($('#board').hidden || !IX) return;
    document.querySelectorAll('#board [data-px]').forEach((el) => { const lv = liveOf(el.dataset.px, IX.asof); if (lv) el.innerHTML = tilePx(lv, lv.p, lv.chg); });
    document.querySelectorAll('#board [data-t10]').forEach((el) => { const z = T10 && T10.pool && T10.pool.find((x) => x.t === el.dataset.t10); if (z) el.innerHTML = t10Px(t10Pick(z)); });
    const s = liveOf('SPY', IX.asof), a = $('#b-asof .q-at'), c = $('#b-asof .q-spy'); if (s && a) { a.textContent = kstTime(s.ts); c.textContent = sgn(s.chg, 2); }
  }
  const tilePx = (lv, p, c) => `<span>${lv ? '<i class="ldot"></i>' : ''}${num(p)}</span><span class="${(c ?? 0) >= 0 ? 'up' : 'dn'}">${sgn(c, 2)}</span>`;
  let QBUSY = false, QDRAW = Date.now();
  setInterval(async () => {
    const one = cur && !$('#tk-tabs').hidden; if (QBUSY || Date.now() - QLAST < (one ? 4500 : 14500)) return;
    QBUSY = true; try { if (!await loadQuotes()) { QLAST = Math.max(QLAST, Date.now() - (one ? 0 : 10000)); return; } } finally { QBUSY = false; }
    if (one && Date.now() - QDRAW > 60000) { QDRAW = Date.now(); redraw(); } else paintQuotes();
  }, 5000);
  /* 장중 임시 판정(tools/intraday.py, 장중 30분마다): 종가 판정보다 새 날짜면 보드에 '장중'으로 */
  let INTRA = null;
  async function loadIntra() { if (INTRA !== null) return INTRA; try { INTRA = await getJSON('data/intraday.json'); } catch (e) { INTRA = false; } return INTRA; }
  const intraOk = () => INTRA && IX && INTRA.asof > IX.asof && Date.now() - Date.parse(INTRA.at) < 3 * 3600e3;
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

  /* 기업 세부 분석: 보드의 기업 칸마다·종목 화면 티커 옆의 '기업 세부 분석' 버튼을 누르면
     선생님의 다른 앱 「미국 초거대 기업 TOP100」(같은 주소의 /top100/, 다른 저장소)의 그 기업 화면을 창으로 띄운다.
     top100의 코드·자료는 건드리지도 복사하지도 않는다. iframe은 처음 열 때 한 번 만들고, 그 뒤로는 닫아도 지우지 않고 숨기기만 하며
     다른 기업을 열면 다시 불러오지 않고 iframe 주소의 # 만 바꾼다(#co-{티커 소문자}, BRK-B → #co-brk-b). 주소 #티커 규칙에는 넣지 않는다. */
  const CO_BASE = '/top100/';
  const CO = { frame: null, ready: false, key: null, opener: null };
  const normTk = (s) => (s || '').trim().toUpperCase().replace('.', '-');
  try { localStorage.removeItem('seoks-chart-tab-v1'); } catch (e) {}   // 잠깐 있었던 탭 기억(2026-11-25) 지우기
  function coNowUrl() {   // 창 안에서 다른 기업·탭으로 옮겼으면 그 주소
    try { const w = CO.ready && CO.frame.contentWindow; if (w && w.location.pathname.startsWith(CO_BASE)) return w.location.pathname + w.location.search + w.location.hash; } catch (e) {}
    return CO_BASE + '#' + (CO.key || 'top');
  }
  function coSyncOpen() { $('#co-open').href = coNowUrl(); }
  function coHash() {
    if (CO.frame && CO.ready) {
      try {
        const w = CO.frame.contentWindow, h = w.location.hash.slice(1);
        // 같은 기업의 다른 탭(#co-nvda--res)을 보고 있었으면 그대로 둔다. # 만 바꾸고(다시 불러오지 않음) replace라 뒤로 가기 기록도 안 쌓인다
        if (h !== CO.key && !h.startsWith(CO.key + '--')) w.location.replace(w.location.pathname + w.location.search + '#' + CO.key);
      } catch (e) {}
    }
    coSyncOpen();
  }
  function coOpen(tk, opener) {
    tk = normTk(tk); if (!tk) return;
    CO.key = 'co-' + tk.toLowerCase(); CO.opener = opener || null;
    $('#co-ov-tk').textContent = tk;
    if (!CO.frame) {
      const f = document.createElement('iframe');
      f.title = '미국 초거대 기업 TOP100 — 기업 세부 분석';
      f.src = CO_BASE + '#' + CO.key;
      f.addEventListener('load', () => {
        CO.ready = true;
        try { f.contentWindow.addEventListener('hashchange', coSyncOpen); } catch (e) {}
        coHash();   // 불러오는 동안 다른 기업을 눌렀으면 여기서 맞춘다
      });
      $('#co-body').appendChild(f); CO.frame = f;
    } else coHash();
    coSyncOpen();
    $('#co-ov').hidden = false; document.body.classList.add('co-on');
    $('#co-x').focus({ preventScroll: true });
  }
  function coClose() {
    if ($('#co-ov').hidden) return;
    $('#co-ov').hidden = true; document.body.classList.remove('co-on');
    if (CO.opener && document.body.contains(CO.opener)) CO.opener.focus({ preventScroll: true });
  }
  $('#co-open').addEventListener('pointerdown', coSyncOpen);
  $('#co-open').addEventListener('focus', coSyncOpen);
  $('#co-open').addEventListener('click', coSyncOpen);
  const coBtn = (tk, cls = '') => `<button type="button" class="co-btn ${cls}" data-co="${esc(tk)}" title="${esc(tk)} 기업 세부 분석(미국 초거대 기업 TOP100)">기업 세부 분석</button>`;


  /* ───────── 오늘의 TOP10 (기술 지표만, 매일 코드가 고른 후보 + 지금 가격으로 다시 거름) ───────── */
  let T10 = null;
  const T10_ART = (n) => (n === 0 ? 0 : n <= 3 ? 1 : n <= 7 ? 2 : 3);
  const T10_SAY = [
    ['오늘은 살 기업이 없네요.', '현금도 종목이에요. 조건이 맞는 종목이 생기면 여기 올라와요.'],
    ['딱 {n}개만 눈에 띄네요.', '고르고 골랐어요. 정해 둔 가격까지만, 계획한 비중 안에서.'],
    ['살 만한 게 {n}개 있네요.', '그래도 계획한 비중을 넘기지 말고, 종목마다 상한을 지켜요.'],
    ['오늘 조건을 충족한 후보가 많아요.', '종목별 상한을 확인해요.'],
  ];
  function t10Pick(z) {   // 고르기(ok·gap)는 확정 종가로만. 지금 가격은 보여 주고, 살 가격을 벗어났을 때 알리는 데만 쓴다
    const lv = liveOf(z.t, z.asof), px = lv ? lv.p : z.close, b1 = z.buy[0];
    const lim = b1 != null ? b1 + (T10.rule.atr_k || 1) * z.atr : null;
    const dm = T10.rule.dec_min;   // 모델 점수 하한(10단계 중, 2026-12-02) — 예전 기록 파일엔 없어 그때 규칙 그대로 보인다
    const sc = dm == null || (z.dec != null && z.dec >= dm);
    const cl = z.close, ok = sc && !(z.stop != null && cl <= z.stop) && (z.now_buy || (lim != null && cl <= lim));
    const out = !lv ? '' : z.stop != null && px <= z.stop ? '손절가 아래로 내려왔어요' : !z.now_buy && lim != null && px > lim ? '살 가격보다 올랐어요' : '';
    return { ...z, px, live: !!lv, b1, lim, ok, out, gap: lim != null ? (cl / lim - 1) * 100 : null };
  }
  const t10Px = (z) => `${z.live ? '지금' : '종가'} <b>${num(z.px)}</b>${z.b1 != null ? ` · 1차 매수 ${num(z.b1)}<i>(${sgn((z.b1 / z.px - 1) * 100)})</i>` : ''}${z.out ? ` · <i>${z.out}</i>` : ''}`;
  /* 'SEPA 지수란?' 설명(오늘의 TOP10 아래, 기본은 접힘) */
  const SEPA_HELP = `<details class="t10-how sepa-help"><summary>SEPA 지수란?</summary>
    <p><b>한 줄로:</b> 미국의 전설적인 개인 투자자 마크 미너비니가 쓰는 '오를 준비가 된 성장주인지' 고르는 점검표예요. SEPA는 '정확한 매수 지점 분석(Specific Entry Point Analysis)'의 줄임말이에요. 종목 옆의 <span class="sepa-chip sv-buy"><i>SEPA</i>매수 후보</span> <span class="sepa-chip sv-wait"><i>SEPA</i>관심 목록</span> <span class="sepa-chip sv-no"><i>SEPA</i>탈락</span> 표시가 이 점검표의 결론이에요.</p>
    <div class="sh-h">무엇을 보나 — 다섯 가지</div>
    <ol class="sh-list">
      <li><b>지금 몇 단계인가(스테이지).</b> 주가는 보통 <em>1 바닥 다지기 → 2 상승 → 3 고점 다지기 → 4 하락</em>을 돌아요. 미너비니는 <b>2단계(상승)에서만</b> 사요.</li>
      <li><b>상승 추세 조건 8가지(트렌드 템플릿).</b> ① 주가가 150일·200일 이동평균선 위 ② 150일선이 200일선 위 ③ 200일선이 한 달 전보다 올라감 ④ 50일선이 150·200일선 위 ⑤ 주가가 50일선 위 ⑥ 52주 최저가보다 30% 이상 위 ⑦ 52주 최고가에서 25% 안 ⑧ 시장 대비 강도(RS 등급) 70 이상. 많이 통과할수록 '건강하게 오르는 종목'이에요.</li>
      <li><b>RS 등급(1~99).</b> 최근 1년 수익률을 모든 종목과 비교한 순위예요(최근 3개월에 두 배 무게). 90이면 상위 10% 안에 드는 강한 종목이에요.</li>
      <li><b>VCP와 피벗.</b> 강한 종목은 오르다 쉬는 동안 조정 폭이 점점 줄어들어요(예: −20% → −10% → −5%). 거래량도 줄어요. 이렇게 잠잠해진 뒤 돌파하는 가격이 <b>피벗(돌파 가격)</b>이에요.</li>
      <li><b>매수 시점과 손절.</b> 종가가 피벗을 넘고, 그날 거래량이 50일 평균의 1.4배 이상일 때 사요. 피벗보다 5% 넘게 오른 뒤에는 추격 매수하지 않고, 매수가에서 7~8% 빠지면 바로 팔아요.</li>
    </ol>
    <div class="sh-h">결론은 어떻게 나오나</div>
    <ul class="sh-list">
      <li><span class="sepa-chip sv-buy"><i>SEPA</i>매수 후보</span> 2단계이고, 8가지를 모두 통과하고, 피벗 근처이거나 막 돌파했어요. 다만 시장 비중 제안이 30% 이하(조정장)이면 새로 사지 않도록 '관심 목록'으로 낮춰요.</li>
      <li><span class="sepa-chip sv-wait"><i>SEPA</i>관심 목록</span> 2단계에 7가지 이상 통과했거나, 6가지 이상 통과하고 조정 폭이 줄어드는 중이에요. 피벗을 넘는지 지켜볼 종목이에요.</li>
      <li><span class="sepa-chip sv-no"><i>SEPA</i>탈락</span> 위 조건에 들지 못했어요. 하락 단계이거나, 아직 바닥을 다지는 중이거나, 추세가 약해요.</li>
      <li><span class="sepa-chip sv-na"><i>SEPA</i>자료 부족</span> 상장한 지 200거래일이 안 돼서 계산할 수 없어요.</li>
    </ul>
    <div class="sh-h">이 앱에서는 어떻게 쓰나</div>
    <p><b>SEPA는 여러 관점 중 하나예요.</b> 시총 상위 대형주 20년 자료로 따로 시험해 보니, SEPA 신호만 보고 산 종목이 시장을 웃돈 비율은 50.5~50.8%로 동전 던지기와 거의 같았어요. 원래 빠르게 크는 성장주·중소형주용 방법이라 대형주에선 효과가 약해요. 그래서 판정에 그대로 섞지 않고 다각도 모델의 재료로만 넣었어요. 넣은 뒤 최근 1년 예측력이 조금 나아졌어요.</p>
    <p><b>'매수'인데 'SEPA 탈락'일 수 있어요.</b> 이 앱의 판정은 '오르던 종목이 잠깐 밀렸을 때 싸게 사기(눌림 매수)'를 주로 보고, SEPA는 '쉬었다가 다시 치고 나갈 때 사기(돌파 매수)'를 봐요. 서로 다른 매매 방식이라 둘이 함께 좋으면 더 든든하고, 엇갈리면 '어떤 방식으로 사는 자리인가'를 알려 주는 정보로 읽으면 돼요.</p>
    <p class="hint">종목 화면 맨 위의 'SEPA 점검'을 펼치면 8가지 조건을 하나씩 통과했는지, 피벗까지 얼마 남았는지, 지침대로 사면 손절가가 얼마인지 볼 수 있어요.</p>
  </details>`;
  /* ───── 오늘의 TOP10 기록 달력(선생님 요청 2026-11-26 "달력에서 그 날 클릭하면 그 날의 화면으로 … 얼마나 신뢰할 수 있는지 직관적으로") ─────
     data/top10_hist.json(요약·성적) · 실제 하루 db/top10/{날짜}.json · 모의 전체 db/top10/sim.json(tools/top10_hist.py) */
  let TH = null, TSIM = null;
  const CAL = { open: false, ym: null, day: null };
  const WK = ['일', '월', '화', '수', '목', '금', '토'];
  const pc = (x, d = 1) => (x == null ? '–' : (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(d) + '%');
  const tone = (x) => (x == null ? 'wait' : x > 0 ? 'pos' : x < 0 ? 'neg' : 'flat');
  const avg = (a) => (a.length ? a.reduce((p, q) => p + q, 0) / a.length : null);
  function realScore(d) {   // 실제 기록 하루의 대표 성적: 20일 끝났으면 20일, 아니면 지금까지(시장 대비)
    const ps = (d.picks || []);
    const x20 = ps.map((p) => p.x20).filter((v) => v != null);
    if (x20.length) return { v: avg(x20), lab: '20일' };
    const xn = ps.filter((p) => (p.since || 0) > 0).map((p) => p.xnow).filter((v) => v != null);
    return xn.length ? { v: avg(xn), lab: '지금까지' } : { v: null, lab: '' };
  }
  function trustHtml() {
    const S = TH.summary || {}, R = S.real || {}, M = S.sim || {};
    const yr = Object.entries(M.by_year || {}).map(([y, o]) => `<button type="button" class="cy-btn" data-cy="${y}">${y} <b class="${o.hit20 >= 50 ? 'up' : 'dn'}">${num(o.hit20, 0)}%</b></button>`).join('');
    const rLine = R.n20 ? `20거래일 지난 ${R.n20}개 중 시장을 웃돈 비율 <b>${num(R.hit20, 0)}%</b>(평균 ${pc(R.ex20)})`
      : R.n_now ? `아직 20거래일이 안 지났어요 · 지금까지 ${R.n_now}개 중 시장을 웃도는 비율 <b>${num(R.hit_now, 0)}%</b>(평균 ${pc(R.ex_now)})` : '아직 결과가 나올 만큼 시간이 지나지 않았어요';
    return `<div class="trust">
      <div class="tr-box"><div class="tr-h">실제 기록 <em>${R.days || 0}일 · 고른 종목 ${R.picks || 0}개</em></div><p>${rLine}</p></div>
      <div class="tr-box"><div class="tr-h">모의 기록 <em>지난 ${M.years || 3}년 매주 ${M.days || 0}번 · 고른 종목 ${M.picks || 0}개</em></div>
        <p>20거래일 뒤 시장(S&amp;P 500)을 웃돈 비율 <b class="${(M.hit20 || 0) >= 50 ? 'up' : 'dn'}">${num(M.hit20, 1)}%</b> · 평균 ${pc(M.ex20)} · 중간값 ${pc(M.med20)} <span class="hint">(무작위로 샀을 때 약 50%)</span></p>
        <div class="cy">연도별 ${yr}</div></div>
      <p class="hint">모의 기록 = 같은 선정 규칙을 그때 알 수 있던 자료로만(매년 과거 자료로만 학습한 모델) 지난 3년 동안 매주 다시 계산한 것. 지금 시총 상위 100으로 과거를 봐서 실제보다 조금 좋게 나올 수 있어요. 고른 날 종가에 샀다고 보고, 시장 대비 = 그 종목 수익률 − 같은 기간 S&amp;P 500 수익률.</p></div>`;
  }
  function calGrid() {
    const [y, m] = CAL.ym, first = new Date(Date.UTC(y, m - 1, 1)), days = new Date(Date.UTC(y, m, 0)).getUTCDate();
    const lead = first.getUTCDay(), cells = [];
    for (let i = 0; i < lead; i++) cells.push('<i class="cd e"></i>');
    for (let d = 1; d <= days; d++) {
      const k = `${y}-${String(m).padStart(2, '0')}-${String(d).padStart(2, '0')}`, dow = (lead + d - 1) % 7;
      const R = TH.real[k], M = TH.sim[k];
      let inner = `<span class="dn0">${d}</span>`, cls = 'cd', data = '';
      if (R) { const sc = realScore(R); cls += ` has real ${tone(sc.v)}`; data = ` data-day="${k}" data-kind="real"`;
        inner += `<b>${R.n}개</b><small>${R.n ? (sc.v == null ? '결과 전' : pc(sc.v)) : '0개'}</small>`; }
      else if (M) { cls += ` has sim ${M.n ? tone(M.x20) : 'zero'}`; data = ` data-day="${k}" data-kind="sim"`;
        inner += `<b>${M.n}개</b><small>${M.n ? pc(M.x20) : '없음'}</small>`; }
      if (dow === 0 || dow === 6) cls += ' we';
      if (CAL.day === k) cls += ' on';
      cells.push(`<button type="button" class="${cls}"${data}${data ? '' : ' disabled'}>${inner}</button>`);
    }
    return cells.join('');
  }
  function calRange() {
    const ks = [...Object.keys(TH.sim), ...Object.keys(TH.real)].sort();
    return [ks[0].slice(0, 7), ks[ks.length - 1].slice(0, 7)];
  }
  const CAL_ICON = '<svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><rect x="1.5" y="2.5" width="13" height="12" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M1.5 6.5h13M5 1v3M11 1v3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>';
  const calBtn = () => (TH ? `<button type="button" class="cal-btn${CAL.open ? ' on' : ''}" data-cal="toggle" aria-expanded="${CAL.open}">${CAL_ICON}<span>${CAL.day ? esc(CAL.day.slice(5).replace('-', '/')) : '날짜 선택'}</span><i>${CAL.open ? '▴' : '▾'}</i></button>` : '');
  function calHtml() {   // 머리의 '날짜 선택'을 누르면 머리 바로 아래 펼침: 성적 요약 → 달력(날을 누르면 그날 화면)
    if (!TH || !CAL.open) return '';
    if (!CAL.ym) { const ks = Object.keys(TH.real).sort(); const k = CAL.day || ks[ks.length - 1] || Object.keys(TH.sim).sort().pop(); CAL.ym = [+k.slice(0, 4), +k.slice(5, 7)]; }
    const [lo, hi] = calRange(), cur = `${CAL.ym[0]}-${String(CAL.ym[1]).padStart(2, '0')}`;
    return `<div class="t10-cal">
        <div class="cal-top"><b>지난 날 보기</b><span class="hint">날을 누르면 그날 고른 종목과 그 뒤 결과가 나와요</span><button type="button" class="cal-x" data-cal="toggle" aria-label="닫기">×</button></div>
        ${trustHtml()}
        <div class="cal-nav"><button type="button" data-cal="prev" ${cur <= lo ? 'disabled' : ''}>‹</button><b>${CAL.ym[0]}년 ${CAL.ym[1]}월</b><button type="button" data-cal="next" ${cur >= hi ? 'disabled' : ''}>›</button>
          <button type="button" class="cal-today" data-cal="last">최근으로</button></div>
        <div class="cal-grid">${WK.map((w) => `<i class="cw">${w}</i>`).join('')}${calGrid()}</div>
        <p class="cal-leg"><span class="lg real">실제 기록(매일)</span><span class="lg sim">모의 기록(매주)</span><span class="lg pos">시장보다 높음</span><span class="lg neg">시장보다 낮음</span> · 숫자 = 고른 개수와 평균 시장 대비(실제는 20거래일 전이면 지금까지)</p>
      </div>`;
  }
  async function renderT10Day(box, k) {
    const R = TH.real[k], kind = R ? 'real' : 'sim';
    let picks = [], mk = '', n = 0;
    if (R) {
      const snap = await getJSON(`db/top10/${k}.json`).catch(() => null);
      const pool = Object.fromEntries(((snap && snap.pool) || []).map((z) => [z.t, z]));
      picks = R.picks.map((p) => ({ ...(pool[p.t] || {}), ...p, px: (pool[p.t] || {}).close, b1: ((pool[p.t] || {}).buy || [])[0] }));
      const tn = (snap && snap.turn) || {};
      mk = tn.phase ? `그날 시장: ${esc(tn.phase)} · 꼭지 경고 ${tn.top_score} · 바닥 확인 ${tn.bottom_score} ${fin(tn.exposure) ? ` · 비중 제안(참고) ${num(tn.exposure, 0)}%` : ''}` : `그날 시장: ${esc((snap && snap.market && snap.market.state) || '–')}`;
    } else {
      if (!TSIM) TSIM = await getJSON('db/top10/sim.json').catch(() => ({ days: {} }));
      const D = TSIM.days[k] || { picks: [] };
      picks = D.picks; mk = D.expo != null ? `그날 시장 비중 제안 ${Math.round(20 + 0.8 * D.expo)}%(모의)` : '';
    }
    n = picks.length;
    const tier = T10_ART(n), [msg] = T10_SAY[tier];
    const wd = WK[new Date(k + 'T00:00:00Z').getUTCDay()];
    const res = (p) => {
      if (kind === 'sim') return `<span class="t10-rsi t10-res"><em>시장 대비</em> 5일 <b class="${tone(p.x5)}">${pc(p.x5)}</b> · 20일 <b class="${tone(p.x20)}">${pc(p.x20)}</b> ${p.x20 > 0 ? '<i class="ok">✓</i>' : '<i class="no">✗</i>'}</span>`;
      const parts = [];
      if (p.x20 != null) parts.push(`20일 <b class="${tone(p.x20)}">${pc(p.x20)}</b>`); else if (p.x5 != null) parts.push(`5일 <b class="${tone(p.x5)}">${pc(p.x5)}</b>`);
      if ((p.since || 0) > 0) parts.push(`지금까지 <b class="${tone(p.xnow)}">${pc(p.xnow)}</b><small>(${p.since}거래일, 수익 ${pc(p.now)})</small>`);
      return `<span class="t10-rsi t10-res"><em>시장 대비</em> ${parts.join(' · ') || '아직 결과 전'}${p.stop_hit ? ' <i class="no" title="그 뒤 종가가 손절선 아래로 내려간 적 있음">손절선 도달</i>' : ''}</span>`;
    };
    const row = (p, i) => `<li class="t10-row">
        <span class="t10-no">${i + 1}</span>
        <a class="t10-tk" href="#${esc(p.t)}"><b>${esc(p.t)}</b><em>${esc(p.n || '')}</em></a>
        <span class="t10-v ${VC(p.v)}">${esc(p.v || '')}</span>
        <span class="t10-ph">${esc(p.p || '')}${kind === 'real' && p.sepa ? sepaChip(p.sepa.sv, p.sepa.st, p.sepa.tt, p.sepa.rs) : ''}</span>
        <span class="t10-px">그날 종가 <b>${num(p.px)}</b>${p.b1 != null ? ` · 1차 매수 ${num(p.b1)}` : ''}</span>
        ${res(p)}</li>`;
    const xs = kind === 'sim' ? picks.map((p) => p.x20) : picks.map((p) => (p.x20 != null ? p.x20 : (p.since || 0) > 0 ? p.xnow : null)).filter((v) => v != null);
    const good = xs.filter((v) => v > 0).length;
    const verdict = !n ? '이날은 고른 종목이 없었어요.' : !xs.length ? '아직 결과가 나올 만큼 시간이 지나지 않았어요.'
      : `${xs.length}개 중 <b>${good}개</b>가 시장을 웃돌았어요(평균 <b class="${tone(avg(xs))}">${pc(avg(xs))}</b>${kind === 'sim' ? ', 20거래일 뒤' : (picks.some((p) => p.x20 != null) ? ', 20거래일 뒤' : ', 지금까지')}).`;
    box.innerHTML = `<div class="card-head"><h2>오늘의 TOP10 <small>${kind === 'sim' ? '모의 기록' : '지난 기록'}</small></h2><div class="ch-r">${calBtn()}<button type="button" class="day-back" data-cal="back">오늘로 돌아가기</button></div></div>${calHtml()}
      <div class="day-ban ${kind}"><b>${k}(${wd})</b> 화면이에요 · ${kind === 'sim' ? '같은 규칙을 그때 자료로 다시 계산한 모의 기록(매주)' : '그날 아침 실제로 보였던 목록'}${mk ? ` · ${mk}` : ''}</div>
      <div class="t10-hero t${tier}">
        <img class="t10-img" src="img/top10-${tier}.webp" alt="${esc(msg)}" onerror="this.style.display='none'">
        <div class="t10-say"><div class="t10-n"><b>${n}</b>개</div><p class="t10-msg">${esc(msg.replace('{n}', n).replace('오늘은', '이날은'))}</p><p class="t10-sub day-verdict">${verdict}</p></div>
      </div>
      ${n ? `<ol class="t10-list day-list">${picks.map(row).join('')}</ol>` : ''}`;
    box.hidden = false;
  }
  let IXM = {};   // 티커 → index.json 행(SEPA 결론 sv·스테이지 st·템플릿 tt·RS rs)
  async function renderTop10() {
    const box = $('#b-top10');
    try { T10 = await getJSON('data/top10.json'); } catch (e) { box.hidden = true; return; }
    if (!TH) { try { TH = await getJSON('data/top10_hist.json'); } catch (e) { TH = null; } }
    if (CAL.day) { await renderT10Day(box, CAL.day); return; }
    IXM = IX ? Object.fromEntries(IX.list.map((x) => [x.t, x])) : {};
    // 12/02: 확신 높음 → 후보 순(각각 점수 순)으로 최대 10개. pool은 그 순서로 와 있지만 예전 파일도 같게 다시 정렬
    const all = T10.pool.map(t10Pick).sort((a, b) => ((a.tier === 'cand') - (b.tier === 'cand')) || ((b.pct || 0) - (a.pct || 0)));
    const picks = all.filter((z) => z.ok).slice(0, T10.rule.max || 10), n = picks.length;
    const nHigh = picks.filter((z) => z.tier !== 'cand').length;
    const near = all.filter((z) => !z.ok && z.gap != null).sort((a, b) => a.gap - b.gap).slice(0, 3);
    const tier = T10_ART(n), [msg, sub] = T10_SAY[tier];
    const anyLive = all.some((z) => z.live);
    const c = T10.counts || {};
    const row = (z, i) => `<li class="t10-row">
        <span class="t10-no">${i + 1}</span>
        <a class="t10-tk" href="#${esc(z.t)}"><b>${esc(z.t)}</b><em>${esc(z.n)}</em></a>
        <span class="t10-tier ${z.tier === 'cand' ? 'cand' : 'high'}" title="${z.tier === 'cand' ? '판정은 아직 매수 쪽이 아니지만 점수·추세·가격 조건을 통과한 후보' : '판정 매수·분할매수 + 점수·추세·가격 조건 모두 통과'}">${z.tier === 'cand' ? '후보' : '확신 높음'}</span>
        <span class="t10-v ${VC(z.v)}">${esc(z.v)}</span>
        <span class="t10-ph" data-rf-t="${esc(z.t)}">${esc(z.p)}${(() => { const q = IXM[z.t] || {}; return sepaChip(q.sv, q.st, q.tt, q.rs); })()}${window.XSIG ? XSIG.tags((IXM[z.t] || {}).xs, 'dot') + XSIG.refDot((IXM[z.t] || {}).rf, z.t) : ''}</span>
        <span class="t10-px" data-t10="${esc(z.t)}">${t10Px(z)}</span>
        <span class="t10-rsi">RSI ${num(z.rsi, 0)}</span>
      </li>`;
    box.innerHTML = `<div class="card-head"><h2>오늘의 TOP10 <small>기술 지표로 본 '지금 당장 산다면'</small></h2><div class="ch-r"><span class="hint">${esc(T10.asof)} 종가로 고름${anyLive ? ' · 가격은 지금 시세' : ''}</span>${window.XSIG ? XSIG.link() : ''}${calBtn()}</div></div>${calHtml()}
      <div class="t10-hero t${tier}">
        <img class="t10-img" src="img/top10-${tier}.webp" alt="${esc(msg)}" onerror="this.style.display='none'">
        <div class="t10-say"><div class="t10-n"><b>${n}</b>개</div><p class="t10-msg">${esc(msg.replace('{n}', n))}</p><p class="t10-sub">${n ? `확신 높음 <b>${nHigh}</b> · 후보 <b>${n - nHigh}</b> — ` : ''}${esc(sub)}</p>
          ${n === 0 && near.length ? `<div class="t10-near"><span>가장 가까운 후보</span>${near.map((z) => `<a href="#${esc(z.t)}"><b>${esc(z.t)}</b> 매수가까지 ${sgn((z.lim / z.close - 1) * 100)}</a>`).join('')}</div>` : ''}
        </div>
      </div>
      ${n ? `<ol class="t10-list">${picks.map(row).join('')}</ol>` : ''}
      <div class="t10-more"><details class="t10-how"><summary>어떻게 골랐나</summary>
        ${T10.rule.scope === 'all' ? `<p><b>대상은 S&amp;P 500 등 분석하는 전 종목 ${c.base ?? '–'}개</b>예요. 아래 조건을 모두 통과하면 <b>확신 높음</b>, 판정(①)만 아직 매수 쪽이 아니고 나머지를 통과하면 <b>후보</b>예요. 확신 높음을 점수 순으로 먼저 놓고, 10개가 안 되면 후보를 점수 순으로 채워 10개까지 보여 줘요(후보 쪽: 점수 ${c.cand_score_ok ?? '–'} → 추세 ${c.cand_phase_ok ?? '–'} → RSI ${c.cand_rsi_ok ?? '–'}개).</p>` : ''}
        <p>${T10.rule.scope === 'all' ? '확신 높음 조건 — ' : `시총 상위 100 + 요청 종목 ${c.base ?? '–'}개 가운데`} ① 판정이 매수·분할매수(${c.buy_side ?? '–'}개)${T10.rule.dec_min != null ? ` ② 다각도 모델 점수가 10단계 중 ${T10.rule.dec_min}단계 이상 — 판정이 좋아도 점수가 하위 절반이면 제외(${c.score_ok ?? '–'}개) ③` : ' ②'} 상승 추세 또는 상승 추세 중 조정(${c.phase_ok ?? '–'}개) ${T10.rule.dec_min != null ? '④' : '③'} RSI 70 미만 — 과열 추격 안 함(${c.rsi_ok ?? '–'}개) ${T10.rule.dec_min != null ? '⑤' : '④'} 종가가 1차 매수가 + 하루 평균 변동폭(ATR) 이하이고 손절가 위. 모델 점수가 높은 순으로 최대 10개만, 없으면 0개예요.</p>${T10.rule.dec_min != null ? `
        <p>②는 2026-12-02에 추가했어요. 지난 3년을 매주 다시 계산해 보니, 나머지 조건을 통과한 종목 가운데 모델 점수 6단계 이상은 20거래일 뒤 시장보다 평균 1~3% 앞섰고, 5단계 이하는 시장과 비슷하거나 조금 뒤처졌어요(앞 기간 +1.2% 대 −0.2%, 뒤 기간 +2.7% 대 +0.1%). 다만 주마다 들쭉날쭉해서 차이가 확실하다고 말할 만큼은 아니에요.</p>` : ''}
        <p>기술 지표만 본 후보예요. 다각도 모델 상위 10% 구간의 과거 20거래일 뒤 시장을 웃돈 비율은 ${T10.hist && T10.hist['상위 10%'] ? num(T10.hist['상위 10%'].hit * 100, 1) + '%' : '약 54%'}로, 우위는 작아요.</p>
      </details>${SEPA_HELP}</div>`;
    box.hidden = false;
    if (window.XSIG) XSIG.ready.then(() => {   // 참고(검증 미달) 축소 도형 — 등록부를 읽은 뒤 빠진 줄에만(chart/TURNPTS.md 14절)
      box.querySelectorAll('[data-rf-t]').forEach((sp) => { if (!sp.querySelector('.xref-dot')) sp.insertAdjacentHTML('beforeend', XSIG.refDot((IXM[sp.dataset.rfT] || {}).rf, sp.dataset.rfT)); });
      XSIG.bind(box); });
  }

  /* ───────── 사요? 마요? (종목 화면 탭 + 모아 보기 #sayo) ───────── */
  const TK = { tab: 'chart', dirty: false };
  let SY = null;   // 지금 종목의 사요? 마요? 기록(data/sayo/{티커}.json)
  let SYP = null;  // 정시 반영을 기다리는 재판정(data/sayo/pending/{티커}.json — 선생님 결정 11/28: 재판정은 기록·채점 후 다음 정시 관문에 반영)
  const SV = (v) => ({ 사요: 'sv-buy', 기다려요: 'sv-wait', 마요: 'sv-no' }[v] || '');
  /* 판정 의뢰: 의뢰 문구를 복사하고 Claude 프로젝트 목록을 연다(「Seoks 검증실」을 골라) → 채팅에 붙여 보내면 SAYO.md 절차대로 판정해 답하고 이 탭에 올린다 */
  const PROJECT_URL = 'https://claude.ai/projects';   // 11/28 지휘 본부: 소관이 계정 A 「Seoks 검증실」로 옮겨 프로젝트 목록 주소로
  /* 의뢰 문구: '' = 처음 · 'again' = 지난 판정 갱신(바뀐 것만, 보통 갱신 담당 1명 — 큰 일이면 네 명) · 'full' = 꼼꼼히(네 명이 처음부터) */
  const reqText = (tk, mode) => `${tk} 사요?${mode === 'urgent' ? ' (긴급: 여기에 이유 한 줄 — 예: 실적 발표 뒤 −9%)' : ''} — Seok's Picker '사요? 마요?' 판정 의뢰예요. 저장소 chart/SAYO.md 절차대로 판단해서 답해 주고 앱의 '사요? 마요?' 탭에도 올려 주세요.`;
  const reqBoxChat = (tk, again) => `<div class="sy-req">
      <button type="button" class="sy-req-btn${again ? ' sub' : ''}" data-req="${esc(tk)}" data-mode="${again ? 'urgent' : ''}">${again ? '긴급 재판정 의뢰하기(채팅)' : '판정 의뢰하기'}</button>
      <p class="hint">${again ? '다시 판정은 정기 판정이 알아서 해요. 실적·인수·급등락처럼 급한 사건이 있을 때만 — ' : ''}누르면 의뢰 문구를 복사하고 Claude 프로젝트 목록을 열어요. 「Seoks 검증실」을 골라 새 채팅에 붙여 넣어 보내 주세요.</p>
      <div class="sy-req-done" hidden>
        <p><b>의뢰 문구를 복사했어요.</b> 「Seoks 검증실」 프로젝트의 새 채팅에 붙여 넣어 보내 주세요. <span class="sy-req-msg"></span> 답은 채팅으로 드리고 이 탭에도 올려요.</p>
        <textarea readonly rows="3"></textarea>
        <a class="sy-req-open" href="${PROJECT_URL}" target="_blank" rel="noopener">Claude 프로젝트 열기 ↗</a>
        <p class="hint">목록이 열리지 않으면 Claude에서 「Seoks 검증실」 프로젝트를 직접 여세요.</p>
      </div></div>`;
  /* 판정 단추 비밀번호가 있으면 '바로 (다시) 판정'(api.js — Picker 서버 받는 곳)을 앞에 두고 채팅 의뢰는 접어 둔다(선생님 지시 2026-11-27, 서버로 11-29) */
  /* 다시 판정할 이유(선생님 지시 2026-11-27 "이미 한번 물어봐서 정보가 갱신되면 다시 판정하기 버튼이 불활성화 되게 해줘. 다시 판정할 필요가 있을 때 활성화"):
     재평가 표시(실적·큰 기사·손절·조건·국면·목표가 등 — 매일 아침 코드) · 판정표 기간 끝 · 종가가 손절선 아래 · 다시 판정하라는 종가 조건(recheck)이 맞음.
     가격만 움직인 것은 '지금 가격 기준 판정'이 바로 반영하므로 다시 판정할 이유가 아니다. */
  function needOf(N, H) {
    const why = [];
    if (!N) return { need: true, why };
    if (N.flag && N.flag.level) why.push(...(N.flag.reasons || []).slice(0, 4), ...(N.flag.reasons || []).length ? [] : ['재평가 표시']);
    if (N.expired) why.push(`판정표 기간(${H.valid_until}까지)이 지남`);
    if (N.stopClose) why.push(`종가가 손절선 ${usd(N.S)} 아래`);
    if (N.rule && N.rule.recheck) why.push(`종가 조건이 맞음(${usd(N.rule.price)} ${N.rule.type === 'close_above' ? '위' : '아래'} ${N.rule.days}일)`);
    return { need: why.length > 0, why, when: N.flag && N.flag.when };
  }
  const reqBox = (tk, again, need) => {
    const A = window.PickerAPI;
    if (!A) return reqBoxChat(tk, again);
    if (A.ready()) return `${A.sayoBox(tk, again, need)}${!again ? `<details class="sy-alt"><summary>Claude 채팅으로 의뢰하기</summary>${reqBoxChat(tk, again)}</details>` : ''}`;
    return `${reqBoxChat(tk, again)}${A.sayoBox(tk, again, need)}`;
  };
  let JUST = null;   // 방금 '바로 다시 판정'으로 올라온 판정(한 번 알림)
  const REQ_MSG = {
    '': '처음 판정은 기술·기업·시장 담당 셋이 따로 판단하고 자산관리사가 결론을 내요(10분 안팎).',
    again: '지난 판정 근거에서 바뀐 것만 더해 판단해요. 갱신 담당 한 명이 보고 검토자가 한 번 더 보며, 실적·큰 사건·가격 계획 이탈·매수 쪽↔매도 쪽 판정 변화가 있거나 판정이 뒤집히면 네 명이 다시 봐요. 화면 판정은 다음 정시(화~토 06:35)에 바뀌어요 — 주말엔 바로(급하면 문구 끝에 \'긴급: 이유\'를 붙여 주세요).',
    full: '지난 판정과 상관없이 담당 셋과 자산관리사가 처음부터 다시 판단해요(10분 안팎).',
    urgent: '문구의 이유 칸을 고쳐 보내 주세요. 실적·인수·±7% 급등락·주요 공시가 있었는지 먼저 확인하고, 담당 한 명이 원판정을 뒤집을 새 근거인지 심사해요. 통과하면 바로, 아니면 다음 정시에 반영해요.',
  };
  function sendReq(btn) {
    const tk = btn.dataset.req, mode = btn.dataset.mode || '', text = reqText(tk, mode), box = btn.parentElement.querySelector('.sy-req-done');
    try { navigator.clipboard.writeText(text).catch(() => {}); } catch (e) {}
    box.hidden = false;
    box.querySelector('.sy-req-msg').textContent = REQ_MSG[mode] || '';
    const ta = box.querySelector('textarea'); if (ta) { ta.value = text; ta.focus({ preventScroll: true }); ta.select(); }
    try { window.open(PROJECT_URL, '_blank', 'noopener'); } catch (e) {}
  }
  let SYF = null;   // 재평가 표시(data/sayo/flags.json — 매일 아침 코드가 씀)
  async function loadSayo() { SY = null; SYP = null; SYF = null; }   // 12/2 석스님 폐지(O-picker-사요폐지) — 안 보이는 옛 판정 파일을 종목마다 받지 않음(12/22). 기록 파일·채점(sayo.py)은 그대로
  /* 지금 가격으로 본 판정(AI 없이): 판정 때 코드가 만든 가격대별 판정표(table) + 판정 뒤 종가 조건(rules)
     - 표: 지금 가격이 든 구간의 판정·할 일 / 조건: 판정 뒤 종가가 n일 연속 위·아래면 그 조건의 판정이 앞선다
     - 손절: 장중 가격이 손절선 아래면 '종가로 확인', 종가가 아래면 '계획대로 정리' / 기간·재평가 표시: flags.json */
  function sayoNow(d, H) {
    const p = d._now || d.price, T = H.table || [];
    const zone = T.find((z) => (z.from == null || p >= z.from) && (z.to == null || p < z.to)) || null;
    const c = d.chart || {}, day = (H.basis || {}).chart || '';
    const cl = (c.t || []).map((t, i) => [t, c.c[i]]).filter((x) => x[0] > day);
    const fired = (H.rules || []).filter((r) => { const n = r.days || 1; if (cl.length < n) return false; const last = cl.slice(-n).map((x) => x[1]); return r.type === 'close_above' ? last.every((x) => x > r.price) : last.every((x) => x < r.price); });
    const rule = fired.length ? fired[fired.length - 1] : null;
    const stops = ((H.plan || {}).steps || []).filter((s) => /손절/.test(s.do || '') && s.price != null).map((s) => s.price);
    const S = stops.length ? Math.max(...stops) : null, lastC = cl.length ? cl[cl.length - 1] : null;
    const flag = SYF && SYF.list && SYF.list[d.ticker] && SYF.list[d.ticker].made === H.made ? SYF.list[d.ticker] : null;   // 그 판정에 붙은 표시만(다시 판정한 뒤에는 옛 표시를 보이지 않음)
    return { p, zone, rule, S, lastC, flag, v: rule ? rule.verdict : zone ? zone.verdict : H.verdict, doTxt: rule ? rule.do : zone ? zone.do : (H.plan || {}).now || '',
      size: rule ? '' : (zone && zone.size) || '', stopClose: S != null && lastC && lastC[1] < S, stopLive: S != null && p < S, expired: !!(H.valid_until && d.asof > H.valid_until) };
  }
  function applyTkTab() {
    const sy = TK.tab === 'sayo';
    ['#hero', '#chart-card', '#more'].forEach((q) => ($(q).hidden = sy));
    $('#sayo-pane').hidden = !sy;
    const dl = $('#tk-diff-line');
    if (dl) { $('#tk-diff').hidden = !!$('#tk-tabs').hidden;
      dl.innerHTML = sy ? '<b>사요? 마요?</b> = 차트 + 회사·시장·뉴스까지 본 <b>자산관리사</b> 판단'
                        : '<b>차트 분석</b> = 가격·거래량만 본 <b>기술적</b> 판단'; }
    document.querySelectorAll('#tk-tabs [data-tk]').forEach((b) => { const on = b.dataset.tk === TK.tab; b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
  }
  function switchTk(t) {
    TK.tab = 'chart';   // 사요? 마요? 폐지(2026-12-02, O-picker-사요폐지) — 늘 차트 분석 탭
    applyTkTab();
    if (TK.tab === 'sayo' && cur) {   // 누를 때마다 최신 판정·재평가 표시·지금 가격을 다시 읽어 맞춘다
      const c0 = cur;
      Promise.all([loadLive(), loadSayo(c0.ticker)]).then(() => { if (cur === c0 && TK.tab === 'sayo') { renderTop(c0); renderSayo(c0); } });
    }
    if (TK.tab === 'chart' && TK.dirty && cur) { TK.dirty = false; renderChart(cur); }   // 숨긴 채 그린 차트는 다시 그린다
  }
  function renderSayo(d) {
    const pane = $('#sayo-pane'), tk = d.ticker, H = SY && SY.history && SY.history[0];
    const N0 = H ? sayoNow(d, H) : null;
    $('#tk-badge').className = 'tk-badge ' + (N0 ? SV(N0.v) : '');
    $('#tk-badge').textContent = N0 ? N0.v : '';
    const inTop = IX && IX.list.some((x) => x.t === tk && x.top);
    if (!H && IX && !inTop) {   // 12/02 선생님: 시총 100위 밖은 판정 의뢰를 받지 않음(단추 없이 안내만)
      pane.innerHTML = `<div class="card sy-empty sy-out"><img class="sy-sorry" src="img/sayo-sorry.webp?v=3" alt="" width="180" height="180" loading="lazy">
        <h3>미안해요, ${esc(tk)}는 아직 판정해 드릴 수 없어요</h3>
        <p><b>사요? 마요?</b>는 <b>미국 시가총액 상위 100개 기업</b>만 판정해요. 기업 세부 분석·주간 점검 자료가 그 100곳에만 있어서, 그 밖의 종목은 근거가 부족한 판정이 되기 쉽거든요.</p>
        <p class="hint">대신 위 <b>차트 분석</b> 탭에서 가격·거래량으로 본 기술적 판정과 살 자리·손절선은 그대로 볼 수 있어요. 시총 순위는 매달 2일에 다시 확인해서, 100위 안에 들어오면 판정할 수 있게 돼요.</p></div>`;
      return;
    }
    if (!H) {
      pane.innerHTML = `<div class="card sy-empty"><div class="sy-q">?</div><h3>${esc(tk)}, 사요? 마요?</h3>
        <p>아직 이 종목의 판정이 없어요. 의뢰하시면 기술 담당·기업 담당·시장 담당 셋이 따로 판단하고, 자산관리사가 <b>사요 · 기다려요 · 마요</b>와 가격 계획을 정해 답해 드려요.</p>
        <p class="hint">보는 자료: 이 앱의 기술적 분석 · 미국 초거대 기업 TOP100의 기업 세부 분석 · 증시 풍향계와 현황판 · 석스 페이퍼 최근 호. 한 번 판정한 근거는 데이터베이스에 남겨, 다음에 물으면 바뀐 정보만 더해 판단해요.</p>
        ${reqBox(tk, false)}
        <div class="sy-co">${coBtn(tk)}</div></div>`;
      if (window.PickerAPI) window.PickerAPI.resume(tk);
      return;
    }
    const now = d._now || d.price, P = H.plan || {}, N = N0, C = H.plan_calc;
    const dist = (x) => (x == null ? '' : sgn((x / now - 1) * 100));
    const li = (a) => (a || []).map((x) => `<li>${esc(x)}</li>`).join('');
    const since = H.price ? (now / H.price - 1) * 100 : null;
    const light = /^하나/.test(H.team || '');
    const teamTxt = light ? `갱신 담당(한 명)${H.team === '하나+검토' ? ' + 검토자' : ''} · 기초 ${esc(String(H.base || '').slice(0, 10))} 네 명 판정` : (H.escalated_from ? '네 명(갱신 중 큰 변화로 올림)' : '네 명(담당 셋 + 자산관리사)');
    const panel = (H.panel || []).map((o) => `<article class="sy-judge">
        <div class="j-name">${esc(o.role)} <span class="sy-v sm ${SV(o.verdict)}">${esc(o.verdict)}</span>${confMeter(o.confidence)}</div>
        <p class="sy-one">${esc(o.oneline || '')}</p>${o.since_last ? `<p class="hint">${esc(o.since_last)}</p>` : ''}
        ${(o.points || []).length || (o.against || []).length ? `<details class="more"><summary>근거·반대 근거 자세히</summary>
          ${(o.points || []).length ? `<div class="j-sub">근거</div><ol class="j-num">${li(o.points)}</ol>` : ''}
          ${(o.against || []).length ? `<div class="j-sub con">반대 근거</div><ol class="j-num">${li(o.against)}</ol>` : ''}
          ${(o.flip || []).length ? `<div class="j-sub">판정이 바뀌는 조건</div><ol class="j-num">${li(o.flip)}</ol>` : ''}
        </details>` : ''}</article>`).join('');
    const hist = (SY.history || []).slice(1, 8).map((h) => `<li><span class="sy-v sm ${SV(h.verdict)}">${esc(h.verdict)}</span> ${esc(h.date)}${/^하나/.test(h.team || '') ? ' · 갱신' : ' · 네 명'} · ${esc(h.headline || '')}</li>`).join('');
    /* 지금 가격으로 본 판정(누를 때마다 다시 계산) */
    const alerts = [];
    if (N.stopClose) alerts.push(`<div class="sy-alert hot"><b>종가가 손절선 ${usd(N.S)} 아래예요</b>(${esc(N.lastC[0])} ${usd(N.lastC[1])}) — 계획대로라면 보유분을 정리할 때예요.</div>`);
    else if (N.stopLive) alerts.push(`<div class="sy-alert hot"><b>지금 가격이 손절선 ${usd(N.S)} 아래예요</b> — 손절은 종가 기준이라 장 마감 가격으로 확인해요.</div>`);
    if (N.flag && N.flag.level) alerts.push(`<div class="sy-alert"><b>다시 판정할 때예요</b> — ${N.flag.level === '넷' ? '등급을 바꿀 만한 변화라 네 명이 다시 봐요' : '갱신 담당이 바뀐 것만 보고 검토자가 한 번 더 봐요'}${N.flag.when ? ` · ${esc(N.flag.when)}` : ''}<ul>${li(N.flag.reasons)}</ul>
        <span class="hint">화~토 아침 자동 갱신이 차례대로 다시 판정해요(${esc(N.flag.since || '')}부터 대기). 급하면 아래 '긴급 재판정 요청'${window.PickerAPI && window.PickerAPI.ready() ? '' : '(설정에 판정 단추 비밀번호) 또는 \'다시 물어보기\''}.</span></div>`);
    else if (N.expired) alerts.push(`<div class="sy-alert">판정표 기간(${esc(H.valid_until)}까지)이 지났어요 — 내일 아침 자동 갱신 차례를 기다려요.</div>`);
    const info = (N.flag && N.flag.info) || [];
    const zones = (H.table || []).slice().reverse().map((z) => `<tr class="${N.zone === z ? 'on' : ''}"><td class="rg">${z.from != null ? usd(z.from) : ''} ~ ${z.to != null ? usd(z.to) : ''}</td><td><span class="sy-v sm ${SV(z.verdict)}">${esc(z.verdict)}</span></td><td>${esc(z.do)}${z.size ? `<div class="sh">${esc(z.size)}</div>` : ''}</td></tr>`).join('');
    const live = H.table ? `<div class="card sy-live ${SV(N.v)}">
        <div class="sy-live-h"><span class="lab">지금 가격 <b>${usd(now)}</b> 기준 판정</span><span class="sy-v md ${SV(N.v)}">${esc(N.v)}</span></div>
        <p class="sy-live-do">${esc(N.doTxt)}${N.size ? ` <span class="sz">${esc(N.size)}</span>` : ''}</p>
        ${N.rule ? `<p class="sy-live-rule">판정 뒤 조건이 맞았어요: 종가가 ${usd(N.rule.price)} ${N.rule.type === 'close_above' ? '위' : '아래'}로 ${N.rule.days}일 → <b>${esc(N.rule.verdict)}</b></p>` : ''}
        ${alerts.join('')}${info.length ? `<p class="hint">${info.map(esc).join(' · ')}</p>` : ''}
        <p class="hint">${esc(H.date)} 판정 때 정해 둔 가격대별 계획을 지금 가격에 맞춰 보여 줘요. 누를 때마다 다시 계산하고, 판정을 바꿀 일(실적·기사·손절·국면 변화·기간 끝)이 생기면 '다시 판정할 때예요'가 떠요. 판정표 유효 ${esc(H.valid_until || '–')}까지.</p>
        <details class="sy-zones"><summary>가격대별 판정표 보기</summary><table>${zones}</table></details>
      </div>` : '';
    const EXP = d.sepa && d.sepa.market_exposure != null ? d.sepa.market_exposure : null;
    const calc = C ? `<p class="sy-calc">계획대로 다 사면 평균 단가 <b>${usd(C['평균 단가'])}</b>(준비한 돈의 ${num(C['매수 비중 합%'], 0)}%${EXP != null ? ` · 시장 노출 제안 ${num(EXP, 0)}%` : ''}${C['남긴 돈%'] > 0 ? ` · 남긴 돈 ${num(C['남긴 돈%'], 0)}%` : ''}) · 손절까지 ${sgn(C['손절까지%'])} · 준비한 돈 기준 최대 손실 ${sgn(C['준비한 돈 기준 최대 손실%'])}${(C['줄이기'] || []).length ? ` · 첫 매도가까지 ${sgn(C['줄이기'][0]['평균 단가 대비%'])}` : ''}${C['손익비(첫 줄이기)'] != null ? `(손익비 ${num(C['손익비(첫 줄이기)'])})` : ''}${N.S != null && (C['줄이기'] || []).length && now > N.S ? `<br>지금 가격에서 산다면: 손절까지 ${sgn((N.S / now - 1) * 100)} · 첫 매도가까지 ${sgn((C['줄이기'][0]['가격'] / now - 1) * 100)}(손익비 ${num((C['줄이기'][0]['가격'] - now) / (now - N.S))})` : ''}</p>` : '';
    const PR = SYP && SYP.rec && (SYP.rec.made || '') > (H.made || '') ? SYP.rec : null;
    const tName = (t, e) => (/^하나/.test(t || '') ? `갱신 담당 한 명${t === '하나+검토' ? ' + 검토' : ''}` : e ? '네 명(큰 변화로 올림)' : '네 명');
    const just = JUST && JUST.tk === tk ? (PR ? `<div class="card sy-just">다시 판정했어요 — <b>${esc(PR.verdict)}</b>(${tName(PR.team, PR.escalated_from)}) · 화면 판정은 다음 정시(화~토 06:35)에 바뀌어요.${PR.urgent && PR.urgent.result === '거절' ? ` 긴급 심사는 거절됐어요: ${esc(PR.urgent.why || '')}` : ''}</div>`
      : `<div class="card sy-just">방금 새 판정이 올라왔어요 — <b>${esc(H.verdict)}</b>(${tName(H.team, H.escalated_from)})${H.urgent ? ' · 긴급 심사 통과로 바로 반영' : ''} · ${esc(H.headline || '')}</div>`) : '';
    JUST = null;
    const pend = PR ? `<div class="card sy-pend"><div class="sy-pend-h"><b>기다리는 재판정</b> <span class="sy-v sm ${SV(PR.verdict)}">${esc(PR.verdict)}</span>${confMeter(PR.confidence)}</div>
        <p class="sy-one">${esc(PR.headline || '')}</p>
        <p class="hint">${esc(PR.made || '')} 다시 판정(${tName(PR.team, PR.escalated_from)}) · 그때 가격 ${usd(PR.price)}. 재판정은 기록·채점부터 하고, 아래 지금 판정은 <b>다음 정시(화~토 06:35)</b>에 이것으로 바뀌어요${PR.urgent && PR.urgent.result === '거절' ? ` · 긴급 심사 거절: ${esc(PR.urgent.why || '')}` : ''}.</p></div>` : '';
    pane.innerHTML = `${just}${pend}${live}<div class="card sy-top ${SV(H.verdict)}">
        <div class="sy-head"><span class="sy-v ${SV(H.verdict)}">${esc(H.verdict)}</span>${confMeter(H.confidence)}
          <span class="sy-meta">${esc(H.date)} 판정(${teamTxt})${H.urgent && H.urgent.result === '즉시 가동' ? ' · 긴급 재판정' : ''}${H.provisional ? ' · 임시 갱신(네 명 확정은 주말)' : ''} · 그때 가격 ${usd(H.price)}${since != null ? ` → 지금 ${usd(now)} <b class="${since >= 0 ? 'up' : 'dn'}">${sgn(since)}</b>` : ''}</span></div>
        <p class="sy-headline">${esc(H.headline || '')}</p>
        <p class="sy-sum">${esc(H.summary || '')}</p>
        ${H.changes ? `<p class="sy-chg"><b>지난 판정 대비</b> · ${esc(H.changes)}</p>` : ''}
        ${P.now ? `<div class="sy-now"><b>판정 때 할 일</b> · ${esc(P.now)}</div>` : ''}
      </div>
      <div class="sy-cols">
        <div class="card"><h3>가격 계획${P.horizon ? ` <span class="hint">보는 기간 ${esc(P.horizon)}</span>` : ''}</h3>
          <table class="plan">${(P.steps || []).map((r) => `<tr class="${/매수/.test(r.do) ? 'buy' : /손절/.test(r.do) ? 'stop' : /줄이|매도/.test(r.do) ? 'sell' : ''}"><td class="w">${esc(r.when || '')}</td><td class="a">${esc(r.do || '')}<div class="sh">${esc(r.size || '')}</div></td><td class="p">${r.price != null ? usd(r.price) : ''}</td><td class="d">${dist(r.price)}</td></tr>`).join('')}</table>
          ${calc}${P.stop_note ? `<p class="size">${esc(P.stop_note)}</p>` : ''}</div>
        <div class="card"><h3>왜 이렇게 봤나</h3><ol class="j-num">${li(H.why)}</ol></div>
      </div>
      <div class="sy-cols three">
        <div class="card"><h3>무엇을 보고 살까</h3><ul class="sy-ul">${li(H.watch)}</ul></div>
        <div class="card"><h3>가장 큰 위험</h3><ul class="sy-ul con">${li(H.risks)}</ul></div>
        <div class="card"><h3>판정이 바뀌는 조건</h3><ul class="sy-ul">${li(H.flip)}</ul>${H.for_holders ? `<p class="size"><b>이미 가졌다면</b> · ${esc(H.for_holders)}</p>` : ''}</div>
      </div>
      <details class="card fold sy-panel"><summary><span>${light ? '갱신 담당이 본 세 관점' : '담당 셋의 의견'}</span><span class="hint">${light ? '기술 관점 · 기업 관점 · 시장 관점(반대편) → 결론' : '기술 담당 · 기업 담당 · 시장 담당 → 자산관리사(최종)'}</span></summary>
        <div class="fold-body"><div class="judges">${panel}</div>
          ${(H.team_reasons || []).length ? `<p class="lvnote"><b>이번 판정 방식</b> · ${H.team_reasons.map(esc).join(' · ')}</p>` : ''}
          ${H.panel_note ? `<p class="lvnote"><b>${light ? '정리' : '자산관리사 정리'}</b> · ${esc(H.panel_note)}</p>` : ''}
          ${(H.consulted || []).length ? `<p class="lvnote"><b>참고한 의견</b> · ${H.consulted.map(esc).join(' · ')}</p>` : ''}</div></details>
      <p class="sy-basis hint">자료 기준: 차트 ${esc((H.basis || {}).chart || '–')} 종가 · 증시 풍향계 ${esc((H.basis || {}).wind || '–')} · 석스 페이퍼 ${esc(((H.basis || {}).paper || []).join(', ') || '–')} 호${(H.basis || {}).top100 ? ` · TOP100 보고서 ${esc((H.basis.top100.rv || ''))}` : ''} · 차트·기업·시장 자료로 본 참고 판단이며 투자 권유가 아닙니다.</p>
      ${hist ? `<div class="card sy-hist"><h3>지난 판정</h3><ul>${hist}</ul></div>` : ''}
      <div class="card sy-again">${reqBox(tk, true, needOf(N, H))}<div class="sy-co">${coBtn(tk)}</div></div>`;
    if (window.PickerAPI) window.PickerAPI.resume(tk);
  }

  async function boot() {
    try { G = await getJSON('data/glossary.json'); } catch (e) {}
    try { FK = await getJSON('data/features_ko.json'); } catch (e) {}
    await loadLive();
    try {
      const ix = await getJSON('data/index.json'); IX = ix;
      $('#tickers').innerHTML = ix.list.map((x) => `<option value="${esc(x.t)}">${esc(x.n)}${x.rk ? ` · 시총 ${x.rk}위` : ''}${x.ai ? ' · AI 판정' : ''}</option>`).join('');
      $('#ver').textContent = `v0.4 · 판단 모델 ${ix.model || ''} · 기술적 분석 S&P 500 전 종목 매일 갱신(${ix.asof}) · 장중 30분마다 임시 판정`;
    } catch (e) {}
    renderGlossary();
  }

  function showMsg(html) { const m = $('#state-msg'); m.innerHTML = html; m.hidden = !html; }
  function showBlocks(on) { ['#hero', '#chart-card', '#more'].forEach((s) => ($(s).hidden = !on)); $('#tk-tabs').hidden = !on; if (!on && $('#tk-diff')) $('#tk-diff').hidden = true; $('#sayo-pane').hidden = true; $('#ask-card').hidden = !on; if (on) applyTkTab(); }

  async function load(tk) {
    tk = normTk(tk);
    if (!tk) { showBoard(); return; }
    $('#board').hidden = true;
    TK.tab = 'chart'; TK.dirty = false;
    $('#q').value = tk;
    if (location.hash.slice(1) !== tk) history.replaceState(null, '', '#' + tk);
    showMsg(`<b>${esc(tk)}</b> 불러오는 중…`);
    try {
      const [d] = await Promise.all([getJSON(`data/t/${encodeURIComponent(tk)}.json`), loadHist(tk), loadTa(tk), loadSayo(tk)]);
      showMsg(''); cur = d; const hc = $('#h-calc'); if (hc) hc.remove(); render(d); recentAdd(tk); renderRecent(); window.scrollTo(0, 0);
      freshen(d);
      if (window.PickerAPI) window.PickerAPI.askRender();
    } catch (e) {
      showBlocks(false);
      showMsg(`<b>${esc(tk)}</b>는 아직 분석 자료가 없습니다.<br>지금은 S&amp;P 500 전 종목과 미국 상장 시가총액 상위 100개 기업(ADR 포함)이 들어 있어요. 다른 종목은 프로젝트 채팅에서 "${esc(tk)} 분석"을 요청하면 추가합니다.<div class="msg-co">${coBtn(tk)}</div>`);
    }
  }

  /* 찾아본 종목은 즉시(2026-12-02 O-picker-전종목실시간 3): 종목 파일 기준일이 목록(index.json) 기준일보다 묵었으면
     Picker 받는 곳(POST /calc)에 그 한 종목 기술적 분석을 맡기고, 끝나면 새 결과로 다시 그린다(토큰 없음, 보통 1~3분).
     서버가 안 되면 '○일 종가 기준' 띠를 크게 남긴다. */
  const CALC = {};
  async function freshen(d) {
    try { if (!IX) IX = await getJSON('data/index.json'); } catch (e) { return; }
    const tk = d.ticker;
    if (!IX || !IX.asof || !d.asof || d.asof >= IX.asof || CALC[tk]) return;
    CALC[tk] = 'run';
    const note = (h) => {
      if (!cur || cur.ticker !== tk) return;
      let el = $('#h-calc');
      if (!el) { $('#h-asof').insertAdjacentHTML('afterend', '<span id="h-calc" class="asof"></span>'); el = $('#h-calc'); }
      el.innerHTML = h;
    };
    note(` · <b>${esc(d.asof)} 종가 기준</b> — 최신 종가(${esc(IX.asof)})로 다시 계산하는 중…`);
    try {
      let r = await fetch(`${QSRV}/calc`, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: JSON.stringify({ ticker: tk }), cache: 'no-store' });
      const j = await r.json();
      if (!j.req) throw new Error(j.error || String(r.status));
      for (let i = 0; i < 48; i++) {   // 5초마다, 최대 4분
        await new Promise((ok) => setTimeout(ok, 5000));
        r = await fetch(`${QSRV}/calc?req=${encodeURIComponent(j.req)}`, { cache: 'no-store' });
        const st = await r.json();
        if (st.state === 'done' && st.data && st.data.asof) {
          CALC[tk] = 'done';
          if (cur && cur.ticker === tk) { cur = st.data; render(st.data); note(` · ${esc(st.data.asof)} 종가로 방금 다시 계산했어요`); }
          return;
        }
        if (st.state === 'error') throw new Error('error');
      }
      throw new Error('timeout');
    } catch (e) {
      CALC[tk] = 'fail';
      note(` · <b class="dn">${esc(d.asof)} 종가 기준이에요</b>(최신 ${esc(IX.asof)}) — 지금은 다시 계산하지 못했어요. 매일 06:35 판에 새로 나와요`);
    }
  }

  function render(d) {
    showBlocks(true);
    const v = d.view;
    document.title = `${d.ticker} · ${v.verdict} — Seok's Picker`;
    $('#h-ticker').textContent = d.ticker;
    $('#h-name').textContent = d.name;
    $('#h-chips').innerHTML = (d.sector ? `<span class="chip">${esc(d.sector)}</span>` : '') + (d.rank ? `<span class="chip">시총 ${d.rank}위</span>` : '')
      + (d.tech_only ? '<span class="chip" title="실적·밸류·섹터 비교가 없는 종목(ETF·펀드 등) — 차트·기술 지표만 봐요">기술적 분석만(ETF·펀드)</span>' : '')
      + (window.XSIG ? XSIG.tags(d.xsig) + XSIG.refChip(d.ref, d.ticker) + XSIG.link() : '');   // 12/13 검증된 보조 신호(chart/XSIG.md) — 세 화면 같은 자리 · 12/14 참고(검증 미달) 칩(TURNPTS.md 14절)
    if (window.XSIG) XSIG.ready.then(() => { const h = $('#h-chips'); if (h && h.isConnected) { h.querySelectorAll('.xsig-tag,.xsig-link,.xref-chip').forEach(b => b.remove()); h.insertAdjacentHTML('beforeend', XSIG.tags(d.xsig) + XSIG.refChip(d.ref, d.ticker) + XSIG.link()); XSIG.bind(h); } });
    $('#h-co').innerHTML = d.tech_only ? '' : coBtn(d.ticker);
    renderTop(d);
    $('.h-verdict').className = 'h-verdict ' + VC(v.verdict);
    const vv = $('#h-verdict'); vv.textContent = v.verdict; vv.className = 'verdict ' + VC(v.verdict);
    $('#h-conf').innerHTML = v.confidence != null ? '확신도 ' + confMeter(v.confidence) : '';
    const phase = v.phase_label || d.phase;
    const ph = $('#h-phase'); ph.textContent = phase;
    ph.className = 'phase-chip ' + (phase.startsWith('상승') ? 'up' : phase === '하락 추세' ? 'dn' : 'mid');
    const S = d.sepa || {};
    $('#h-sv').outerHTML = `<span id="h-sv">${d.sepa ? sepaChip(S.ok === false ? null : S.verdict, S.stage, S.tt_pass, S.rs_rating, 'lg') : ''}</span>`;
    const m = d.model;
    $('#h-src').innerHTML = v.src === 'ai'
      ? `<b>판정자 A·B·C${d.ai && d.ai.d ? ' + 의견 종합' : ' 합의'}</b> · ${esc(v.date)} 판정 · 다각도 모델은 <b>${esc(m.verdict)}</b>(10단계 중 ${m.dec_up})` + (v.conflict ? ` · <b>엇갈림</b> — ${esc(v.conflict.note)}` : '')
      : `<b>다각도 모델</b> · 점수 상위 ${11 - m.dec_up}0% 구간(10단계 중 ${m.dec_up}) · 과거 같은 구간 20거래일 뒤 시장을 웃돈 비율 ${num(m.hist.hit, 0)}%` + (v.ai_note ? ` · ${esc(v.ai_note)}` : '')
        + (v.conflict ? ` · <b>엇갈림</b> — ${esc(v.conflict.note)}` : '')
        + (v.ai_opinion ? ` · 주간 판정자 A·B·C 의견(${esc(v.ai_opinion.date || '')}): <b>${esc(v.ai_opinion.verdict)}</b>` : '');
    $('#h-headline').textContent = v.headline || '';
    $('#h-watch').innerHTML = (v.watch || []).map((x) => `<li>${esc(x)}</li>`).join('') || '<li>특별히 볼 것 없음</li>';

    $('#h-odds').innerHTML = '';
    renderChart(d, v);
    if (window.XSIG && d.ref) XSIG.ready.then(() => { if (cur === d && XSIG.refMarks(d.ref).length && !$('.legend .xref-lg')) renderChart(d); });   // 등록부를 읽기 전에 그렸으면 참고 표식과 함께 다시
    renderChartRead(d);
    renderCalls(d);
    renderWhy(d);
    renderSepa(d);
    renderAI(d);
    renderInd(d);
    renderPatterns(d);
    renderMetrics(d);
    renderSayo(d);
    if (TK.tab === 'sayo') TK.dirty = true;
    applyTkTab();
  }

  /* 미너비니 SEPA 점검(2026-11-26 선생님 지시 — 하나의 스타일로 보여 주고, 표본 밖 성적을 함께 밝힌다) */
  let SEPAV = null;
  async function loadSepaVal() { if (SEPAV === null) { try { SEPAV = await getJSON('db/sepa_validation.json'); } catch (e) { SEPAV = false; } } return SEPAV; }
  const SVC = (v) => (v === '매수 후보' ? 'sv-buy' : v === '관심 목록' ? 'sv-wait' : 'sv-no');
  function renderSepa(d) {
    const s = d.sepa, box = $('#h-sepa'), body = $('#sepa-body'), fold = $('#f-sepa');
    if (!box || !body) return;
    if (!s) { box.innerHTML = ''; fold.hidden = true; return; }
    fold.hidden = false;
    if (!s.ok) { box.innerHTML = ''; body.innerHTML = `<p class="hint">${esc(s.why || '')}</p>`; $('#sepa-hint').textContent = '계산 안 됨'; return; }
    const now = d._now || d.price, V = s.vcp || {}, P = s.plan || {};
    const dist = V.pivot ? (now / V.pivot - 1) * 100 : null;
    const L = liveOf(d.ticker, d.asof);
    const vv = (d.chart && d.chart.v) || [], av50 = vv.length > 50 ? vv.slice(-51, -1).reduce((a, b) => a + b, 0) / 50 : null;
    const volNow = L && L.vol && av50 ? L.vol / av50 : null;
    box.innerHTML = `<div class="sepa-line"><span class="lab">미너비니 SEPA</span><span class="sv-chip ${SVC(s.verdict)}">${esc(s.verdict)}</span>
      <span>${s.stage}단계 · 템플릿 ${s.tt_pass}/8 · RS ${num(s.rs_rating, 0)} · ${esc(V.status || '')}${V.pivot ? ` · 피벗 ${usd(V.pivot)}(지금 ${sgn(dist)})` : ''}</span>
      <a href="#" class="sepa-more" data-open="f-sepa">자세히</a></div>`;
    $('#sepa-hint').textContent = `${s.verdict} · ${s.stage}단계 · 템플릿 ${s.tt_pass}/8`;
    body.innerHTML = `<p class="sepa-stage"><b>${s.stage}단계</b> · ${esc(s.stage_note)}</p>
      <table class="tt">${(s.tt || []).map((x) => `<tr class="${x.ok ? 'ok' : 'no'}"><td class="mk">${x.ok ? '✓' : '✗'}</td><td>${x.no}. ${esc(x.name)}</td><td class="v">${esc(x.val)}</td></tr>`).join('')}</table>
      ${(s.tt_missing || []).length ? `<p class="hint">미충족 조건 · ${s.tt_missing.map(esc).join(' · ')}</p>` : '<p class="hint">트렌드 템플릿 8개 모두 충족</p>'}
      <h4>VCP(변동성 수축)와 피벗</h4>
      <p>수축 ${V.T}번${(V.depths || []).length ? `(${V.depths.map((x) => num(x, 1) + '%').join(' → ')})` : ''} · ${V.decreasing ? '차례로 줄어듦' : '차례로 줄지 않음'} · 베이스 ${num(V.base_weeks, 0)}주 · 거래량 감소(10일/50일 평균) ${num(V.vol_dry)}배 · 피벗 ${usd(V.pivot)} — 지금 ${sgn(dist)} · <b>${esc(V.status)}</b>${V.recent_breakout ? ` · 최근 돌파 ${esc(V.recent_breakout)}` : ''}</p>
      ${volNow != null ? `<p class="hint">오늘 거래량(지금까지) 50일 평균의 ${num(volNow)}배 — 피벗 돌파는 장 마감 거래량이 1.4배 이상이어야 인정</p>` : ''}
      ${(V.warnings || []).length ? `<p class="warn">${V.warnings.map(esc).join(' · ')}</p>` : ''}
      <h4>지침의 매매 계획(예시)</h4>
      <p>진입 ${usd(P.entry)} — ${esc(P.entry_note || '')} · 손절 ${usd(P.stop)}(−${num(P.risk_pct, 1)}%, 최대 7~8%) · ${usd(P.breakeven_at)} 도달하면 손절가를 본전으로 · ${(P.take || []).map(usd).join('·')}에서 일부 차익 · ${esc(P.size_example || '')}</p>
      ${(s.sell_signals || []).length ? `<p class="warn"><b>매도·경고 신호</b> · ${s.sell_signals.map(esc).join(' · ')}</p>` : ''}
      <p class="hint">시장 노출 제안 ${s.market_exposure != null ? num(s.market_exposure, 0) + '%' : '–'}(보드 '시장 꼭지·바닥 점검') — 시장이 조정이면 '매수 후보'도 '관심 목록'으로 낮춰요.</p>
      <p class="hint" id="sepa-val"></p>`;
    loadSepaVal().then((v) => { const el = $('#sepa-val'); if (el && v) el.innerHTML = sepaValText(v); });
  }
  function sepaValText(v) {
    const sd = (v['신호 단독'] || {}), su = sd['셋업별'] || {}, all = sd['전체 평균'] || {}, dec = v['판단 반영'] || {};
    const g = (k) => su[k] ? `${num(su[k]['적중20%'], 1)}%(시장 대비 ${sgn(su[k]['시장대비20%'], 2)})` : '–';
    return `<b>20년 표본 밖 검증</b>(${esc(sd['기간'] || '')}, 시총 상위 100 + S&amp;P 500): 20거래일 뒤 시장을 웃돈 비율 — 전체 ${num(all['적중20%'], 1)}% · 템플릿 8/8 ${g('트렌드 템플릿 8/8')} · 거래량 동반 돌파 ${g('거래량 동반 돌파(최근 1주, 템플릿 7+)')}. ${esc(dec['요약'] || '')}`;
  }
  /* 시장 꼭지·바닥 점검 — 고민 없이 읽히게: 한 줄 결론 → 국면 3단계 중 어디 → 두 점수의 뜻과 눈금 → 주식 비중 */
  const PHASES = [
    ['상승', '오르는 중', 'S&P 500이 고점에서 5% 안, 50일선 위', '앱 비중 제안 계산에 쓰이는 시장 단계'],
    ['압력', '밀리기 시작', '고점에서 5~10% 밀렸거나 50일선 아래', '앱 비중 제안 계산에 쓰이는 시장 단계'],
    ['조정', '크게 밀린 상태', '고점에서 10% 넘게 밀렸거나 200일선 아래', '앱 비중 제안 계산에 쓰이는 시장 단계'],
  ];
  const TOP_SCALE = [[20, '정상', '#2f9e44'], [40, '주의', '#94d82d'], [60, '경계', '#fab005'], [80, '위험', '#f76707'], [100, '심각', '#e03131']];
  const BOT_SCALE = [[25, '미확인', '#adb5bd'], [50, '찾는 중', '#74c0fc'], [75, '확인 가까움', '#339af0'], [100, '새 상승', '#1c7ed6']];
  const TOP_ITEM = {
    분산일: [20, '최근 25거래일 동안 거래량이 늘면서 지수가 내린 날(큰손이 파는 날). 6번이면 만점'],
    '주도주 약화': [20, '가장 강했던 종목(RS 90+)이 50일선 아래로 떨어진 비율'],
    '시장 폭': [20, '50일선 위에 있는 종목이 줄고 있는지 — 지수만 버티고 내부는 약해지는 신호'],
    '방어 순환': [20, '돈이 유틸리티·필수소비·헬스케어 같은 방어주로 옮겨 가는지'],
    '추세·심리': [20, 'S&P 500이 21일·50일선 아래인지, 공포지수(VIX)가 오르는지'],
  };
  const BOT_ITEM = {
    FTD: [30, '바닥 확인 급등일(반등 4~7일째에 지수가 많은 거래량과 함께 크게 오른 날)이 나왔고 아직 무너지지 않았는지'],
    '시장 폭 개선': [25, '바닥권에서 50일선 위 종목이 다시 늘고, 지수는 저점인데 신저가 종목은 줄어드는지'],
    '심리 극단': [12, '공포(VIX 30 이상)가 정점을 찍고 내려오는지'],
    '주도주 출현': [25, '지수가 빠지는 동안에도 신고가 근처·돌파 종목이 나오는지'],
  };
  const bandOf = (v, sc) => sc.find((x) => v <= x[0]) || sc[sc.length - 1];
  function gauge(v, sc) {
    let lo = 0;
    const segs = sc.map(([hi, lab, col]) => { const w = hi - lo, cur = v > lo && v <= hi || (lo === 0 && v === 0); const h = `<i style="width:${w}%;background:${col}" class="${cur ? 'on' : ''}"></i>`; lo = hi; return h; }).join('');
    lo = 0;
    const labs = sc.map(([hi, lab]) => { const h = `<span style="width:${hi - lo}%" class="${bandOf(v, sc)[1] === lab ? 'on' : ''}">${esc(lab)}</span>`; lo = hi; return h; }).join('');
    return `<div class="gauge"><div class="g-bar">${segs}<b style="left:${Math.min(100, Math.max(0, v))}%"></b></div><div class="g-lab">${labs}</div></div>`;
  }
  let TS = null;   // data/turn_stats.json — 점수 구간별 '그 뒤 S&P 500'(월간 재계산)
  // 시장 통계 칸이 실제로 있고 유효한 숫자인지(아스트라 검증 must_fix 3) — 칸이 없거나 숫자가 아니면 '자료 결손'으로 보고 문구를 내지 않는다(표본 0번과 구분).
  const fin = (v) => typeof v === 'number' && Number.isFinite(v);
  const tsYear = () => (TS && typeof TS.from === 'string' && /^\d{4}-\d{2}-\d{2}/.test(TS.from) ? TS.from.slice(0, 4) : '');   // 관찰 시작 연도 — 결손이면 ''
  const tsOk = (o, keys) => !!o && typeof o === 'object' && keys.every((k) => Object.prototype.hasOwnProperty.call(o, k) && fin(o[k]));
  function tsFact(kind, band) {
    if (!tsOk(TS && TS[kind] && TS[kind][band], ['n', 'dd5', 'up20']) || !(TS[kind][band].n > 0) || !tsOk(TS.all, ['n', 'dd5', 'up20'])) return '';   // 결손은 표본 0과 구분해 아무것도 안 냄
    const x = TS[kind][band], A = TS.all, few = x.n < 30;
    const y = tsYear();
    let take;
    if (few) take = `표본 적음 — 이런 날이 ${x.n}번뿐이라 방향은 말하지 않아요.`;   // 12/14 합의(ref_final.md 3절): n<30 구간은 방향 문장 대신 '표본 적음'
    else if (kind === 'top') take = x.dd5 >= A.dd5 * 1.3 ? '방향보다 <b>변동성</b>이 커지는 신호예요. 팔 신호는 아니고, 매매는 정해 둔 비중·상한대로 해요.' : '평소와 크게 다르지 않았어요.';
    else take = band === '미확인' ? '아직 바닥 신호가 없다는 뜻이지, 더 떨어진다는 뜻은 아니에요.' : x.up20 > A.up20 ? '평소보다 올라 있던 때가 많았어요.' : '바닥을 찾는 동안엔 아직 변동성이 커요.';
    return `<div class="ts-fact"><div class="ts-h">${y ? `${y}년부터, ` : ''}이 구간(${esc(band)})이던 날 뒤 20거래일 S&amp;P 500은</div>
      <div class="ts-nums"><span><b class="${x.dd5 > A.dd5 ? 'dn' : ''}">${num(x.dd5, 0)}%</b>중간에 −5% 넘게 빠짐<em>평소 ${num(A.dd5, 0)}%</em></span><span><b class="${x.up20 >= A.up20 ? 'up' : ''}">${num(x.up20, 0)}%</b>20일 뒤 올라 있음<em>평소 ${num(A.up20, 0)}%</em></span></div>
      <p>→ ${take}</p></div>`;
  }
  // 시장 한 줄(12/14 합의 core/council/2026-12-13-turnpts/ref_final.md 3절 → 2026-12-14 '평소 매매 기준' core/council/2026-12-14-practice/final.md '화면 문구' 그대로 — 문구를 바꾸려면 협의) — 점수 칸 아래, 그 구간에 맞는 한 줄만.
  // 숫자는 turn_stats.json에서, 조건도 자료에 건다: '조심' = 그 구간 dd5 ≥ 평소×1.3 그리고 n ≥ 30 · 확인 가까움은 표본 30번 미만일 때만 · 새 상승은 표본 0번일 때만.
  // 조건이 안 맞으면(자료가 바뀌어 문구가 틀려지면) 아무 줄도 안 냄. 행동 낱말만 굵게, 새 색 없이 그 구간 눈금 색 왼쪽 2px 줄.
  // 합의(final.md): 행동은 '정해 둔 날·계획한 비중'으로만 — 시장 단계로 매수 배수 조절·나눠 사면 덜 위험·비중 제안대로 사세요 같은 말은 쓰지 않음.
  function turnLine(kind, band, col, T) {
    if (!TS || !TS[kind] || !tsOk(TS.all, ['n', 'dd5', 'up20']) || !(TS.all.dd5 > 0)) return '';
    const y = tsYear(); if (!y) return '';   // 관찰 시작일(TS.from)이 없거나 날짜가 아니면 공통 꼬리가 '~ 주 1회'로 비므로 줄 전체를 숨김(아스트라 검증 must_fix 4)
    const x = TS[kind][band], A = TS.all;
    if (!x || typeof x !== 'object' || !tsOk(x, ['n']) || x.n < 0) return '';   // 그 구간 칸이 없으면(결손) 아무 줄도 안 냄
    const n = x.n, need = (ks) => tsOk(x, ks);
    const careful = n >= 30 && need(['dd5']) && x.dd5 >= A.dd5 * 1.3, r0 = (v) => Math.round(v), ratio = (x.dd5 / A.dd5).toFixed(1);
    let t = '';
    if (kind === 'top' && band === '위험' && careful && need(['up20'])) t = `<b>조심</b> — 지난 20년 이 구간 뒤 20일 안에 −5% 넘게 빠진 적 ${r0(x.dd5)}%(평소 ${r0(A.dd5)}%). 20일 뒤 올라 있던 때도 ${r0(x.up20)}%라 팔 때라는 뜻은 아니에요. <b>정해 둔 날 사던 건 계획대로.</b>`;
    // 이 화면은 석스님 실제 비중을 모름 — 시장 경고 + '정해 둔 상한·비중 확인'까지만(실제 초과 계산·줄이기 안내는 자산관리사 몫, final.md 갈린 곳 4).
    else if (kind === 'top' && band === '심각' && careful) t = `<b>많이 조심</b> — 20일 안에 −5% 넘게 빠진 적 ${r0(x.dd5)}%(평소의 ${ratio}배). 이 표시만으로 팔지는 않아요 — <b>정해 둔 비중·종목 상한을 넘었는지 확인</b>해요.`;
    else if (kind === 'bot' && band === '미확인') t = `아직 바닥 신호 없음 — 더 떨어진다는 뜻은 아니에요. <b>계획대로.</b>`;
    else if (kind === 'bot' && band === '찾는 중' && careful) t = `<b>아직 흔들릴 수 있어요</b> — 이 구간 뒤 20일 안에 −5% 넘게 빠진 적 ${r0(x.dd5)}%(평소 ${r0(A.dd5)}%). 미루거나 몰아 사는 쪽이 나았다는 자료는 없어요. <b>이번 주 계획대로.</b>`;
    else if (kind === 'bot' && band === '확인 가까움' && n > 0 && n < 30 && need(['up20', 'dd5'])) t = `바닥 확인에 가까운 모습 — 계획한 비중에 못 미치면 <b>정해 둔 날 매수를 이어가요.</b> 지난 20년 ${n}번뿐이라 통계로는 판단 유보(${r0(n * x.up20 / 100)}번 상승, ${r0(n * x.dd5 / 100)}번은 중간에 −5% 넘게).`;
    else if (kind === 'bot' && band === '새 상승' && n === 0) t = `새 상승으로 분류됐어요 — 지난 20년 비교 사례가 없어 이어질지는 판단하기 어려워요. 계획한 비중에 못 미치면 <b>정해 둔 날에.</b>`;   // n이 실제 숫자 0일 때만(칸 없음·숫자 아님은 위에서 걸러짐)
    if (!t) return '';
    // 공통 꼬리(final.md) — '2017년 이후 시험' = 비중 제안 과거 복원 시험(result_practice_c.json exposure_value, 표본 밖 2017~).
    return `<p class="turn-line" style="--bc:${col}">${t} <small>과거 관찰값이며 예측이 아니에요 · ${y}~ 주 1회, 20일 창 겹침 · 앱 비중 제안은 참고값 — 2017년 이후 시험에서 고정 비중보다 수익이 높지 않았어요.</small></p>`;
  }
  // 꼭지 경고가 높을 때 −5% 넘게 빠진 비율 — '두세 배' 같은 고정 배수 대신 turn_stats.json 관찰값(아스트라 검증 must_fix 1). 결손이면 숫자 없는 문장.
  function ddNote() {
    const y = tsYear(), A = TS && TS.all, H = TS && TS.top, ok = (k) => H && tsOk(H[k], ['n', 'dd5', 'up20']) && H[k].n > 0;
    if (!y || !tsOk(A, ['dd5', 'up20']) || !(A.dd5 > 0) || !ok('위험') || !ok('심각')) return '꼭지 경고가 높을 때는 20일 뒤 방향보다 도중의 변동성이 큰 편이었어요. ';
    const w = H['위험'], c = H['심각'], r0 = (v) => Math.round(v);
    return `${y}년부터 보면 꼭지 경고가 위험·심각일 때도 20일 뒤 올라 있던 때가 ${r0(Math.min(w.up20, c.up20))}~${r0(Math.max(w.up20, c.up20))}%였지만, 20거래일 안에 −5% 넘게 빠진 비율은 위험 ${r0(w.dd5)}%·심각 ${r0(c.dd5)}%로 평소 ${r0(A.dd5)}%보다 높았어요(평소의 ${(w.dd5 / A.dd5).toFixed(1)}배·${(c.dd5 / A.dd5).toFixed(1)}배). `;
  }
  function turnHtml(T, mk) {
    if (!T) return '';
    const F = T.facts || {}, f = T.ftd;
    const pi = Math.max(0, PHASES.findIndex((x) => x[0] === T.phase));
    const tb = bandOf(T.top_score, TOP_SCALE), bb = bandOf(T.bottom_score, BOT_SCALE);
    const phSay = ['시장이 오르는 중이에요', '시장이 밀리기 시작했어요', '시장이 크게 밀린 조정 중이에요'][pi];
    const topSay = T.top_score <= 40 ? '하락 전환 신호는 적고' : T.top_score <= 60 ? '하락 전환 신호가 쌓이는 중이고' : '하락 전환 신호가 많이 쌓였고';
    const botSay = T.bottom_score <= 25 ? '아직 바닥 신호는 없어요' : T.bottom_score <= 50 ? '바닥을 찾는 중이에요' : T.bottom_score <= 75 ? '바닥이 확인되는 중이에요' : '새 상승이 확인됐어요';
    const why = [];
    if (T.spy_dd != null) why.push(`S&P 500 고점 대비 ${sgn(T.spy_dd)}`);
    if (mk && mk.above200 != null) why.push(`200일선 ${mk.above200 ? '위' : '아래'}`);
    if (F['SPY 50일선 위'] != null) why.push(`50일선 ${F['SPY 50일선 위'] ? '위' : '아래'}`);
    if (T.qqq_dd != null) why.push(`나스닥100 ${sgn(T.qqq_dd)}`);
    const items = (o, M) => Object.entries(o || {}).map(([k, x]) => { const [mx, ex] = M[k] || [20, '']; const w = Math.min(100, (x / mx) * 100);
      return `<li><div class="ti-h"><b>${esc(k)}</b><span class="ti-bar"><i style="width:${w.toFixed(0)}%"></i></span><em>${num(x, 0)} / ${mx}</em></div><p>${esc(ex)}</p></li>`; }).join('');
    // 비중 값·범위는 각각 유한한 숫자일 때만(아스트라 검증 must_fix 4 — [0, 0] 대체·undefined%·null% 금지)
    const exOk = fin(T.exposure), rg = T.exposure_range, rgOk = Array.isArray(rg) && rg.length === 2 && fin(rg[0]) && fin(rg[1]) && rg[0] <= rg[1];
    const ex = rgOk ? rg : null;
    return `<div class="turn"><div class="turn-h"><b>시장 꼭지·바닥 점검</b><span class="hint">미너비니·오닐 규칙 · ${esc(T.asof)} 종가</span></div>
      <p class="turn-say">${phSay}. ${topSay} ${botSay}.${exOk ? ` → 앱 비중 제안(참고)은 주식 <b>${num(T.exposure, 0)}%</b> 안팎이에요.` : ''}</p>
      <div class="turn-grid">
        <div class="tg tg-phase"><div class="tg-t">지금 시장은 <b>3단계 중 ${pi + 1}단계 '${esc(T.phase)}'</b></div>
          <ol class="steps">${PHASES.map(([n, s1, rule, act], i) => `<li class="${i === pi ? 'on' : ''} p${i}"><b>${i + 1}. ${n}</b><span>${s1}</span><small>${rule}<br>→ ${act}</small></li>`).join('')}</ol>
          <p class="tg-why">${why.map(esc).join(' · ')}</p></div>
        <div class="tg"><div class="tg-t">꼭지 경고 <b class="sc" style="color:${tb[2]}">${T.top_score}</b><span class="of">/100 · ${esc(tb[1])}</span></div>
          <p class="tg-mean">오르던 시장이 꺾일 때 먼저 나오는 신호(큰손 매도·주도주 약세·방어주 쏠림)가 얼마나 쌓였나. <b>'곧 떨어진다'가 아니라 '크게 흔들릴 수 있다'는 경고</b>예요.</p>${gauge(T.top_score, TOP_SCALE)}${turnLine('top', tb[1], tb[2], T)}${tsFact('top', tb[1])}</div>
        <div class="tg"><div class="tg-t">바닥 확인 <b class="sc" style="color:${bb[2]}">${T.bottom_score}</b><span class="of">/100 · ${esc(bb[1])}</span></div>
          <p class="tg-mean">떨어지던 시장이 바닥을 다졌다는 신호(바닥 확인 급등일·종목들 회복)가 얼마나 나왔나. <b>높을수록 바닥 확인 조건이 많이 충족됐어요.</b> 낮다고 더 떨어진다는 뜻은 아니에요.</p>${gauge(T.bottom_score, BOT_SCALE)}${turnLine('bot', bb[1], bb[2], T)}${tsFact('bot', bb[1])}</div>
        ${exOk ? `<div class="tg tg-ex"><div class="tg-t">비중 제안(참고) <b class="sc">${num(T.exposure, 0)}%</b>${ex ? `<span class="of">(${num(ex[0], 0)}~${num(ex[1], 0)}%)</span>` : ''}</div>
          <p class="tg-mean">앱 규칙으로 계산한 참고값 — 투자할 돈 100 중 주식 ${num(T.exposure, 0)} 정도. 행동 기준은 스스로 정해 둔 비중이에요.</p>
          <div class="ex-bar">${ex ? `<i style="left:${ex[0]}%;width:${Math.max(1, ex[1] - ex[0])}%"></i>` : ''}<b style="left:${Math.min(100, Math.max(0, T.exposure))}%"></b></div><div class="ex-lab"><span>0%</span><span>50%</span><span>100%</span></div></div>` : ''}
      </div>
      <p class="hint turn-note">두 점수는 '언제 떨어지고 언제 오른다'를 맞히는 예측이 아니에요. ${ddNote()}그래서 '팔아라'가 아니라 <b>마음 준비</b>로 읽고, 행동은 정해 둔 날·비중·상한으로 해요. 앱 비중 제안은 상승 단계에선 꼭지 경고로, 조정 단계에선 바닥 확인으로 계산한 참고값이에요(최소 20%).</p>
      <details class="turn-d"><summary>왜 이 점수인가 — 항목별로 보기</summary>
        <div class="turn-sub">꼭지 경고 ${T.top_score}점 = 아래 다섯 항목의 합(각 0~20)</div><ul class="t-items">${items(T.top_items, TOP_ITEM)}</ul>
        <div class="turn-sub">바닥 확인 ${T.bottom_score}점 = 아래 네 항목의 합</div><ul class="t-items bot">${items(T.bottom_items, BOT_ITEM)}</ul>
        ${f ? `<p class="hint">바닥 확인 급등일(FTD): ${f.ago}거래일 전, 반등 ${f.day_no}일째 ${sgn(f.gain_pct, 2)}·거래량 ${num(f.volx)}배 — ${f.failed ? '그 뒤 그날 저가를 깨서 실패(바닥 확인 안 됨)' : '아직 유지 중'}</p>` : '<p class="hint">최근 60일 안에 바닥 확인 급등일(FTD) 없음</p>'}
        ${(T.leaders || []).length ? `<p class="hint">주도주(RS 90+) ${T.leaders.map((x) => `${esc(x.t)}${x.below50 ? '↓' : ''}`).join(' · ')} — ↓는 50일선 아래</p>` : ''}
        <p class="hint">${Object.entries(F).filter(([, x]) => x != null).map(([k, x]) => `${esc(k)} ${typeof x === 'boolean' ? (x ? '예' : '아니오') : esc(x)}`).join(' · ')}</p>
        <p class="hint">${esc(T.exposure_note || '')}</p></details></div>`;
  }

  function renderTop(d) {
    const lv = liveOf(d.ticker, d.asof);
    const p = lv ? lv.p : d.price, c = lv ? lv.chg : d.chg1d;
    $('#h-price').textContent = usd(p);
    const chg = $('#h-chg'); chg.textContent = sgn(c, 2); chg.className = 'chg ' + (c >= 0 ? 'up' : 'dn');
    // 장중 임시 판정(전 종목, 12/2): 이 종목 파일보다 새 날짜의 장중 값이 있으면 머리에 함께 보인다
    const ir = INTRA && INTRA.list && INTRA.asof > d.asof && Date.now() - Date.parse(INTRA.at) < 3 * 3600e3 ? INTRA.list.find((r) => r.t === d.ticker) : null;
    if (INTRA === null) loadIntra().then(() => { if (INTRA && cur === d) renderTop(d); });
    const irTxt = ir ? ` · <span class="live">장중 판정</span> <b>${esc(ir.v)}</b>(${esc(kstTime(Date.parse(INTRA.at) / 1000))}, 매수 ${usd((ir.buy || [])[0])} · 손절 ${usd(ir.stop)} — 확정은 장 마감 뒤)` : '';
    $('#h-asof').innerHTML = (lv ? `<span class="live">지금</span> <span class="q-at">${esc(kstTime(lv.ts))}</span> 시세 · 판정은 ${esc(d.asof)} 종가 ${usd(d.price)} 기준`
      : `${esc(d.asof)} 종가`) + irTxt;
    d._now = p;
    renderPlan(d, d.view); renderLadder(d);
  }
  function levelsOf(d) {
    const f = d.view.src === 'ai' && d.ai && d.ai.final && d.ai.final.levels;
    return f || d.levels;
  }

  /* 비중 제안: 매수는 나눠 사기, 매도는 보유분 기준 */
  function shares(rows, verdict) {
    const buys = rows.filter((r) => /매수/.test(r.do) && !/검토/.test(r.do)), sells = rows.filter((r) => /매도/.test(r.do));
    const plan = {};
    if (buys.length) {
      const w = buys.some((r) => r.when === '지금') ? [30, 30, 40] : buys.length === 1 ? [100] : buys.length === 2 ? [40, 60] : [30, 30, 40];
      buys.forEach((r, i) => (plan[rows.indexOf(r)] = `준비한 돈의 ${w[i] ?? Math.round(100 / buys.length)}%`));
    }
    if (sells.length) {
      const w = sells.length === 1 ? [50] : [50, 100];
      sells.forEach((r, i) => (plan[rows.indexOf(r)] = i === sells.length - 1 && sells.length > 1 ? '남은 물량 전부' : `보유분의 ${w[i]}%`));
    }
    rows.forEach((r, i) => { if (/손절|정리/.test(r.do)) plan[i] = '남은 물량 전부'; if (/검토/.test(r.do)) plan[i] = '조건 맞으면 30%부터'; if (/줄이기/.test(r.do)) plan[i] = '보유분의 50%'; });
    return plan;
  }
  function renderPlan(d, v) {
    const p = d._now || d.price;
    let rows = (v.plan || []).slice();
    if (!rows.length) {
      const L = levelsOf(d);
      (L.buy || []).forEach((x, i) => rows.push({ when: '내려오면', do: `${i + 1}차 매수`, price: x }));
      if (L.stop) rows.push({ when: '종가가 깨지면', do: '손절', price: L.stop });
      (L.sell || []).forEach((x, i) => rows.push({ when: '올라가면', do: `${i + 1}차 매도`, price: x }));
    }
    const sh = shares(rows, v.verdict);
    const cls = (s) => (/매수/.test(s) ? 'buy' : /매도|정리|줄이기/.test(s) ? 'sell' : /손절/.test(s) ? 'stop' : '');
    /* 12/17 20:25 석스님 "앞으로의 계획 세로폭을 줄이고 … 지금, 내려오면 이런걸 좀 더 시각화": 표(한 줄에 하나) → 작은 칸 격자(한 줄에 셋).
       칸마다 언제(● 지금 · ▼ 내려오면 · ▲ 올라가면 · ✕ 종가 이탈)를 색 꼬리표로, 지금 가격에서의 거리를 가운데(지금) 기준 막대로 보인다. */
    const ds = rows.map((r) => (r.price != null && p ? (r.price / p - 1) * 100 : null));
    const dmax = Math.max(5, ...ds.filter((x) => x != null).map(Math.abs));
    const ic = (r, d) => (/손절|깨지|이탈/.test(r.do + r.when) ? ['x', '✕'] : r.price == null && /올라|반등/.test(r.when) ? ['up', '▲'] : d == null || Math.abs(d) < 0.05 || /지금/.test(r.when) ? ['now', '●'] : d < 0 ? ['dn', '▼'] : ['up', '▲']);
    $('#h-plan').innerHTML = rows.map((r, i) => { const d = ds[i], [k, sym] = ic(r, d), w = d == null ? 0 : Math.max(1.5, Math.abs(d) / dmax * 50);
      return `<div class="pc ${cls(r.do)}${k === 'now' ? ' now' : ''}"><span class="pc-w ${k}"><i>${sym}</i>${esc(r.when || '')}</span><b class="pc-a">${esc(r.do.replace('(확인 중)', ''))}</b>
        <span class="pc-p"><b>${r.price != null ? usd(r.price) : /확인 중/.test(r.do) ? '확인 중' : ''}</b>${d != null && k !== 'now' ? `<small>${sgn(d)}</small>` : ''}</span>
        ${sh[i] ? `<span class="pc-sh">${esc(sh[i])}</span>` : ''}</div>`; }).join('');
    // 한 종목에 넣을 최대 금액(참고): 손절까지 잃는 돈이 계좌의 1%가 되도록
    const L = levelsOf(d), buys = (L.buy || []).length ? L.buy : [p];
    const avg = buys.reduce((s, x) => s + x, 0) / buys.length;
    const loss = L.stop ? (avg - L.stop) / avg : null;
    $('#h-size').innerHTML = loss && loss > 0 && /매수/.test(v.verdict)
      ? `<b>얼마나 살까(참고)</b> · 평균 매수가 ${usd(avg)}에서 손절까지 −${(loss * 100).toFixed(1)}%. 손절됐을 때 잃는 돈을 전체 투자금의 1~2%로 묶으려면 이 종목에는 <b>전체의 ${Math.min(25, 1 / loss).toFixed(0)}~${Math.min(25, 2 / loss).toFixed(0)}%</b>까지만 넣습니다(최대 25%).`
      : /매도/.test(v.verdict) ? '<b>보유 중이라면</b> · 1차 매도가에서 절반, 2차 매도가에서 나머지를 정리하고, 종가가 손절가(또는 지지선) 아래로 내려가면 남은 물량을 모두 정리합니다.' : '';
  }


  /* 가격 사다리: 손절 · 매수 · 현재가 · 매도를 한 줄에 */
  function renderLadder(d) {
    const L = levelsOf(d), p = d._now || d.price;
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
    // 12/17 디자인 점검(아스트라·제미나이): 값은 아래 계획 칸에 한 번만 — 사다리는 위치와 이름만. 12/17 석스님 화면(AMD 매수1·지금 이름표 겹침): '지금'까지 값 순서로 세워 위·아래를 번갈아 — 가까운 두 값은 서로 반대쪽에
    const all = [...pts, { x: p, k: 'now', t: '지금' }].sort((a, b) => a.x - b.x);
    html += all.map((q, i) => `<span class="lp ${q.k} ${i % 2 ? 'dn' : 'up'}" style="left:${X(q.x)}%"><i></i><em>${q.t}</em></span>`).join('');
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
      crosshair: { mode: 0 }, trackingMode: { exitMode: 0 }, handleScroll: true, handleScale: true,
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

  /* 차트 상태 */
  let TF = 'd', H = null, SHOW = { ma: true, plan: true, tl: true, sup: false, res: false, calls: true, pat: false };
  const TF_MA = { d: [[20, COL.ma20, '20일선'], [50, COL.ma50, '50일선'], [200, COL.ma200, '200일선']], w: [[10, COL.ma20, '10주선'], [30, COL.ma50, '30주선'], [40, COL.ma200, '40주선']], m: [[10, COL.ma20, '10개월선'], [20, COL.ma50, '20개월선'], [60, COL.ma200, '60개월선']] };

  /* 주봉·월봉: 긴 기록(h 파일) + 최근 일봉으로 마지막 봉을 새로 만든다 */
  function aggBars(c, key) {
    const out = { t: [], o: [], h: [], l: [], c: [], v: [] };
    for (let i = 0; i < c.t.length; i++) {
      const k = key(c.t[i]);
      const n = out.t.length;
      if (n && out._k === k) { out.h[n - 1] = Math.max(out.h[n - 1], c.h[i]); out.l[n - 1] = Math.min(out.l[n - 1], c.l[i]); out.c[n - 1] = c.c[i]; out.v[n - 1] += c.v[i]; out.t[n - 1] = c.t[i]; }
      else { out._k = k; out.t.push(c.t[i]); out.o.push(c.o[i]); out.h.push(c.h[i]); out.l.push(c.l[i]); out.c.push(c.c[i]); out.v.push(c.v[i]); }
    }
    return out;
  }
  const weekKey = (s) => { const d = new Date(s + 'T00:00:00Z'); const day = (d.getUTCDay() + 2) % 7; d.setUTCDate(d.getUTCDate() - day); return d.toISOString().slice(0, 10); };
  const monthKey = (s) => s.slice(0, 7);
  function seriesFor(d) {
    if (TF === 'd') return { ...d.chart };
    const long = H && H[TF];
    const recent = aggBars(d.chart, TF === 'w' ? weekKey : monthKey);
    if (!long) return recent;
    const keyf = TF === 'w' ? weekKey : monthKey, first = keyf(recent.t[0]);
    const out = { t: [], o: [], h: [], l: [], c: [], v: [] };
    long.t.forEach((t, i) => { if (keyf(t) < first) ['t', 'o', 'h', 'l', 'c', 'v'].forEach((k) => out[k].push(long[k][i])); });
    // 일봉 범위의 첫 주·달은 일봉이 일부만 있으므로 긴 기록 쪽 값을 쓴다
    const fromLong = long.t.findIndex((t) => keyf(t) === first);
    recent.t.forEach((t, i) => {
      if (i === 0 && fromLong >= 0) ['t', 'o', 'h', 'l', 'c', 'v'].forEach((k) => out[k].push(long[k][fromLong]));
      else ['t', 'o', 'h', 'l', 'c', 'v'].forEach((k) => out[k].push(recent[k][i]));
    });
    return out;
  }

  async function loadHist(tk) {
    try { H = await getJSON(`data/h/${encodeURIComponent(tk)}.json`); } catch (e) { H = null; }
  }

  /* 지표 하나만 본 매수·매도 화살표: 타점(ta/chart.js)의 규칙과 자료를 그대로 써서 두 앱의 화살표가 늘 같다. 판정·콜·알림과는 이어져 있지 않다. */
  let TA = null;
  async function loadTa(tk) { TA = null; if (!window.seoksChart) return; try { const j = await getJSON(`../ta/data/t/${encodeURIComponent(tk)}.json`); TA = { tk, c: j.chart }; } catch (e) { TA = null; } }
  const seoksChartNear = () => (window.seoksChart && seoksChart.NEAR) || 0;
  function indMarks(tk, key, snap) {
    if (!TA || TA.tk !== tk) return [];
    const C = TF === 'w' ? TA.c.w : TF === 'm' ? TA.c.mo : TA.c; if (!C) return [];
    return seoksChart.arrows(key, C, seoksChart.calc(C), TF).map((e) => ({ t: snap(C.t[e.i]), u: e.u })).filter((e) => e.t)
      .map((e) => ({ time: e.t, position: e.u ? 'belowBar' : 'aboveBar', shape: e.u ? 'arrowUp' : 'arrowDown', color: e.u ? COL.up : COL.dn, size: 0.8 }));
  }

  /* 추세선 — 꼭짓점(앞뒤 K봉 안 최저 저가·최고 고가) 두 개를 잇고, 그 뒤 저가(고가)가 3% 넘게·종가가 1.5% 넘게 깨지지 않은 선 가운데
     닿은 횟수·길이·최근성 점수가 가장 높은 것(로그 가격). 브리프 Chart 탭 일봉 6개월과 같은 규칙(brief/chart.js trendLine). */
  function trendLine(B, lo, o = {}) {
    const n = B.length, K = o.K || 5, v = B.map((b) => Math.log(lo ? b.l : b.h)), cl = B.map((b) => Math.log(b.c)), sg = lo ? 1 : -1;
    const piv = []; for (let i = K; i < n - 2; i++) { const a = Math.max(0, i - K), z = Math.min(n - 1, i + K); let ok = true;
      for (let j = a; j <= z; j++) if (j !== i && sg * (v[j] - v[i]) < 0) { ok = false; break; } if (ok) piv.push(i); }
    let best = null; const from = Math.max(0, n - (o.back || 170)), GAP = o.gap || 8, LEN = o.len || 26;
    for (let x = 0; x < piv.length; x++) for (let y = x + 1; y < piv.length; y++) { const a = piv[x], b = piv[y];
      if (a < from || b - a < GAP || n - 1 - a < LEN) continue;
      const s = (v[b] - v[a]) / (b - a), Y = (i) => v[a] + s * (i - a);
      let bad = false; for (let i = a; i < n; i++) if (sg * (v[i] - Y(i)) < -0.03 || sg * (cl[i] - Y(i)) < -0.015) { bad = true; break; }
      if (bad || Math.abs(cl[n - 1] - Y(n - 1)) > 0.35) continue;
      const touch = piv.filter((i) => i >= a && Math.abs(v[i] - Y(i)) < 0.03).length, score = touch * 2 + (b - a) / 26 + (b - from) / 52;
      if (!best || score > best.score) best = { a, b, s, y0: v[a], score, touch }; }
    return best;
  }
  function renderChart(d) {
    charts.forEach((c) => c.remove()); charts = [];
    const c0 = seriesFor(d);
    const c = { ...c0, ...withIndicators({ t: c0.t, c: c0.c }) };
    const mas = TF_MA[TF].map(([n, col, lab]) => [sma(c.c, n), col, lab, n]);
    bars = c.t.length;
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
    // 일봉 200일선은 긴 과거가 필요해 서버 값을 쓴다
    if (TF === 'd' && d.chart.ma200) mas[2][0] = d.chart.ma200;
    const maSeries = SHOW.ma ? mas.map(([arr, col, lab, n], i) => line(main, arr, col, i === 2 ? 2 : 1.5)) : [];
    const vol = main.addHistogramSeries({ priceFormat: { type: 'volume' }, priceScaleId: 'vol', lastValueVisible: false, priceLineVisible: false });
    main.priceScale('vol').applyOptions({ scaleMargins: { top: 0.84, bottom: 0 } });
    vol.setData(ts.map((t, i) => ({ time: t, value: c.v[i], color: c.c[i] >= (c.c[i - 1] ?? c.o[i]) ? 'rgba(224,49,49,.25)' : 'rgba(28,126,214,.25)' })));
    const L = levelsOf(d);
    const pl = (price, color, title, style, w) => price != null && candle.createPriceLine({ price, color, lineWidth: w, lineStyle: style, axisLabelVisible: true, title });
    if (SHOW.plan) {
      (L.buy || []).forEach((x, i) => pl(x, COL.buy, `매수${i + 1}`, 0, 2));
      (L.sell || []).forEach((x, i) => pl(x, COL.sell, `매도${i + 1}`, 0, 2));
      pl(L.stop, '#000000', '손절', 2, 3);
    }
    // 12/17 22:13 석스님 "추세선을 따로 그리지 말고 본 차트에 합쳐줘": 고점끼리 이은 저항선·저점끼리 이은 지지선을 본 차트에(일봉·주봉·월봉 모두)
    if (SHOW.tl) { const O = TF === 'm' ? { K: 3, gap: 4, len: 8, back: 80 } : TF === 'w' ? { K: 5, gap: 8, len: 26, back: 170 } : { K: 5, gap: 10, len: 40, back: Math.min(260, ts.length) };
      const B = ts.map((_, i) => ({ h: c.h[i], l: c.l[i], c: c.c[i] }));
      [[true, '#12b886', '지지선'], [false, '#f03e3e', '저항선']].forEach(([lo, col, nm]) => { const q = trendLine(B, lo, O); if (!q) return; const e = ts.length - 1, at = (k) => Math.exp(q.y0 + q.s * (k - q.a));
        const s = main.addLineSeries({ color: col, lineWidth: 2, priceLineVisible: false, lastValueVisible: true, crosshairMarkerVisible: false, title: nm });
        s.setData([{ time: ts[q.a], value: at(q.a) }, { time: ts[e], value: at(e) }]); }); }
    if (SHOW.sup) (d.levels.supports || []).forEach((s) => pl(s.price, '#2b8a3e', `지지 ${s.touches}회`, 1, 1));
    if (SHOW.res) (d.levels.resistances || []).forEach((s) => pl(s.price, '#e8590c', `저항 ${s.touches}회`, 1, 1));
    // 화살표(매매 콜)와 패턴 표시
    const marks = [];
    const tset = new Set(ts);
    const snap = (date) => { if (tset.has(date)) return date; const k = TF === 'w' ? weekKey(date) : TF === 'm' ? monthKey(date) : null; if (!k) { const later = ts.find((t) => t >= date); return later || null; } return ts.find((t) => (TF === 'w' ? weekKey(t) : monthKey(t)) === k) || null; };
    if (SHOW.calls && H && H.calls) H.calls.forEach(([dt, k, pct, ex, ok]) => {
      const t = snap(dt); if (!t) return;
      const res = ok == null ? '(채점 전)' : ok ? '✓' : '✗';
      marks.push(k === 'buy' ? { time: t, position: 'belowBar', color: ok === false ? '#f783ac' : '#c2255c', shape: 'arrowUp', text: `매수${res}`, size: 1.4 }
        : { time: t, position: 'aboveBar', color: ok === false ? '#74c0fc' : '#1864ab', shape: 'arrowDown', text: `매도${res}`, size: 1.4 });
    });
    if (SHOW.pat && TF === 'd') d.patterns.forEach((p) => { const t = snap(p.date); if (t) marks.push({ time: t, position: p.dir > 0 ? 'belowBar' : 'aboveBar', color: p.valid ? '#7048e8' : '#adb5bd', shape: 'circle', text: p.name.replace('(상승)', '').replace('(하락)', '') }); });
    const XM = window.XSIG ? XSIG.marks(d.xsig) : [];   // 검증된 보조 신호(표시 중인 것만, chart/XSIG.md)
    XM.forEach((m) => { const seen = new Set(); m.days.forEach((dt, k) => { const t = snap(dt); if (!t || seen.has(t)) return; seen.add(t);
      marks.push({ time: t, position: m.side === 'warn' ? 'aboveBar' : 'belowBar', color: m.color, shape: 'square', size: 0.7, text: k === m.days.length - 1 ? m.short : '' }); }); });
    marks.sort((x, y) => (x.time < y.time ? -1 : 1));
    candle.setMarkers(marks);
    // 참고(검증 미달) — 속 빈 무채색 ◇(분할매수, 봉 아래)·□(매수 보류, 봉 위) + '참고'. 기존 표식과 따로 그림(xsig.js refPrim, TURNPTS.md 14절)
    const RM = window.XSIG && TF === 'd' ? XSIG.refMarks(d.ref, d.ticker) : [];
    if (RM.length && candle.attachPrimitive) {
      const pos = new Map(ts.map((t, i) => [t, i]));
      const items = RM.map((m) => { const t = snap(m.day), i = t == null ? null : pos.get(t); if (i == null) return null;
        const busy = marks.some((k) => k.time === t && k.position === (m.pos === 'above' ? 'aboveBar' : 'belowBar'));
        return { time: t, kind: m.kind, shape: m.shape, pos: m.pos, low: c.l[i], high: c.h[i], lift: busy ? 22 : 0 }; }).filter(Boolean);
      if (items.length) {
        const prim = XSIG.refPrim(items, XSIG.refColor($('#chart')), XSIG.refBg ? XSIG.refBg($('#chart')) : '#fff');
        candle.attachPrimitive(prim);
        // 표식 누르기·손가락 탭 → 그 종목·그 종류 팝업(켜진 날·원인). 손가락은 판정 칸을 조금 넓게(아스트라 검증 must_fix 5)
        const coarse = matchMedia('(pointer: coarse)').matches, cel = $('#chart');
        if (prim.hit) {
          main.subscribeClick((p) => { const it = p && p.point ? prim.hit(p.point.x, p.point.y, coarse ? 8 : 2) : null; if (it) XSIG.refPopup(`${d.ticker}|${it.kind}`); });
          if (!coarse) main.subscribeCrosshairMove((p) => { const on = !!(p && p.point && prim.hit(p.point.x, p.point.y, 2)); if (cel.dataset.xrefHover !== String(on)) { cel.dataset.xrefHover = on; cel.style.cursor = on ? 'pointer' : ''; } });
        }
      }
    }
    // 화살표 자리만큼 눈금이 벌어져 선이 납작해지지 않게
    const noPad = (f) => { const a = f(); return a && { priceRange: a.priceRange }; };
    // RSI
    const cr = mk($('#chart-rsi'), { time: false, logo: false, fmt: (x) => x.toFixed(0) });
    line(cr, c.rsi, COL.rsi, 2, { autoscaleInfoProvider: noPad }).setMarkers(indMarks(d.ticker, 'rsi', snap));
    const rs = cr.addLineSeries({ color: 'rgba(0,0,0,0)', lastValueVisible: false, priceLineVisible: false });
    rs.setData(ts.map((t) => ({ time: t, value: 50 })));
    [70, 30].forEach((y) => rs.createPriceLine({ price: y, color: y === 70 ? COL.up : COL.dn, lineWidth: 1, lineStyle: 2, axisLabelVisible: true, title: '' }));
    rs.applyOptions({ autoscaleInfoProvider: () => ({ priceRange: { minValue: 10, maxValue: 90 } }) });
    // MACD
    const cm = mk($('#chart-macd'), { logo: false, fmt: (x) => x.toFixed(2) });
    const hh = cm.addHistogramSeries({ priceLineVisible: false, lastValueVisible: false });
    hh.setData(ts.map((t, i) => (c.macdh[i] == null ? { time: t } : { time: t, value: c.macdh[i], color: c.macdh[i] >= 0 ? 'rgba(224,49,49,.45)' : 'rgba(28,126,214,.45)' })));
    cm.priceScale('right').applyOptions({ scaleMargins: { top: 0.18, bottom: 0.18 } });
    line(cm, c.macds, COL.sig, 2, { lastValueVisible: true }); line(cm, c.macd, COL.macd, 2, { lastValueVisible: true, autoscaleInfoProvider: noPad }).setMarkers(indMarks(d.ticker, 'macd', snap));
    charts = [main, cr, cm];
    let syncing = false;
    charts.forEach((ch) => ch.timeScale().subscribeVisibleLogicalRangeChange((r) => {
      if (syncing || !r) return; syncing = true;
      charts.forEach((o) => o !== ch && o.timeScale().setVisibleLogicalRange(r)); syncing = false;
    }));
    // 십자선 정보 상자
    const idx = new Map(ts.map((t, i) => [t, i]));
    const box = $('#ohlc');
    const show = (i) => {
      if (i == null || i < 0) return;
      const ch = i > 0 ? (c.c[i] / c.c[i - 1] - 1) * 100 : 0;
      box.innerHTML = `<b>${ts[i]}</b> 시 ${num(c.o[i])} 고 ${num(c.h[i])} 저 ${num(c.l[i])} 종 <b>${num(c.c[i])}</b> <span class="${ch >= 0 ? 'up' : 'dn'}">${sgn(ch, 2)}</span> · 거래량 ${(c.v[i] / 1e6).toFixed(1)}백만`
        + (SHOW.ma ? '<br>' + mas.map(([arr, col, lab]) => `<span style="color:${col}">${lab} ${num(arr[i])}</span>`).join(' · ') : '')
        + ` · <span style="color:${COL.rsi}">RSI ${num(c.rsi[i], 0)}</span> · <span style="color:${COL.macd}">MACD ${num(c.macd[i])}</span>, <span style="color:${COL.sig}">시그널 ${num(c.macds[i])}</span>`;
    };
    main.subscribeCrosshairMove((p) => show(p && p.time ? idx.get(p.time) : bars - 1));
    // 누르고 있거나 가리키면 가격·RSI·MACD를 한 번에 꿰뚫는 세로선 + 그날과 앞뒤 3봉의 신호(보여 주기만, 판정 아님)
    const els = ['#chart', '#chart-rsi', '#chart-macd'].map($), card = $('#chart-card');
    let xl = $('#xline'); if (!xl) { xl = document.createElement('div'); xl.id = 'xline'; xl.hidden = true; xl.innerHTML = '<i></i><b></b><div class="skc-t" data-textfit="off"></div>'; card.append(xl); els.forEach((e) => e.addEventListener('contextmenu', (v) => v.preventDefault())); }
    xl.hidden = true;
    const sigs = window.seoksChart && TA && TA.tk === d.ticker ? [['rsi', 'RSI', COL.rsi], ['macd', 'MACD', COL.macd]].map(([k, name, col]) => ({ name, c: col, hits: indMarks(d.ticker, k, snap).map((m) => ({ i: idx.get(m.time), u: m.position === 'belowBar' })) })) : [];
    charts.forEach((ch, z) => ch.subscribeCrosshairMove((p) => {
      const i = !p || !p.point || p.logical == null ? null : p.time ? idx.get(p.time) : Math.max(0, Math.min(bars - 1, Math.round(p.logical))), x = i == null ? null : ch.timeScale().timeToCoordinate(ts[i]);
      if (x == null) { xl.hidden = true; return; }
      if (z) show(i);
      const o = card.getBoundingClientRect(), a = els[0].getBoundingClientRect(), b = els[2].getBoundingClientRect(), e = els[z].getBoundingClientRect(), [ln, band, tip] = xl.children;
      const sp = ch.timeScale().options().barSpacing, w = (seoksChartNear() + 0.5) * sp, top = a.top - o.top - card.clientTop, X = e.left - o.left - card.clientLeft + x, H_ = b.bottom - a.top - 26, W = e.width - 74, l = Math.max(0, x - w), r = Math.min(W, x + w);
      ln.style.cssText = `left:${X - 0.8}px;top:${top}px;height:${H_}px`; band.style.cssText = `left:${X - x + l}px;width:${Math.max(0, r - l)}px;top:${top}px;height:${H_}px`;
      xl.hidden = false; tip.hidden = !sigs.length;
      if (sigs.length) { tip.innerHTML = seoksChart.overlap(sigs, i, TF); const left = x > W / 2, y = e.top - o.top - card.clientTop + (z ? -tip.offsetHeight - 3 : box.offsetHeight + 12); tip.style.cssText = `top:${y}px;` + (left ? `left:${X - x + 4}px` : `left:auto;right:${o.width - (X - x + W) + 4}px`); }
    }));
    show(bars - 1);
    // 범위 단추는 일봉에서만
    $('#range').style.visibility = TF === 'd' ? 'visible' : 'hidden';
    if (TF === 'd') setRange(+($('#range .on') || {}).dataset?.n || 130);
    else main.timeScale().setVisibleLogicalRange({ from: Math.max(0, bars - (TF === 'w' ? 156 : 120)), to: bars + 2 });
    document.querySelectorAll('#tf button').forEach((b) => b.classList.toggle('on', b.dataset.tf === TF));
    document.querySelectorAll('#toggles button').forEach((b) => b.classList.toggle('on', !!SHOW[b.dataset.k]));
    document.querySelectorAll('.pane-label .tfn').forEach((x) => (x.textContent = TF === 'd' ? '' : TF === 'w' ? '(주봉)' : '(월봉)'));
    $('.legend').innerHTML = TF_MA[TF].map(([n, col, lab]) => `<span><i class="ln" style="border-color:${col}"></i>${lab}</span>`).join('')
      + '<span><i class="ln buy"></i>분할매수</span><span><i class="ln sell"></i>분할매도</span><span><i class="ln stop"></i>손절(종가)</span>'
      + '<span><i class="ln" style="border-color:#2b8a3e;border-top-style:dashed"></i>지지선</span><span><i class="ln" style="border-color:#e8590c;border-top-style:dashed"></i>저항선</span>'
      + '<span style="color:#c2255c">▲ 매수 콜</span><span style="color:#1864ab">▼ 매도 콜</span><span class="hint">✓ 맞음 · ✗ 틀림(연한 색)</span>'
      + XM.map((m) => `<span style="color:${m.color}" class="xsig-lg" data-xsig="${esc(m.id)}" role="button" tabindex="0">■ ${esc(m.short)}</span>`).join('')
      + (RM.length ? XSIG.refLegend(d.ref, d.ticker) : '');
    if (XM.length || RM.length) XSIG.bind($('.legend'));
  }
  function setRange(n) {
    if (!main) return;
    main.timeScale().setVisibleLogicalRange({ from: Math.max(0, bars - n), to: bars + 3 });
    document.querySelectorAll('#range button').forEach((b) => b.classList.toggle('on', +b.dataset.n === n));
  }

  /* 지금 차트 읽기: 차트에 보이는 것을 말로 */
  function renderChartRead(d) {
    const t = d.trend, p = d.price, L = d.levels, out = [];
    const rel = (x, name) => x == null ? null : `${name} ${usd(x)}보다 ${p >= x ? '위' : '아래'}(${sgn((p / x - 1) * 100)})`;
    out.push(`<b>이동평균</b> · 가격이 ${[rel(t.ma20, '20일선'), rel(t.ma50, '50일선'), rel(t.ma200, '200일선')].filter(Boolean).join(', ')}. `
      + (t.ma20 > t.ma50 && t.ma50 > t.ma200 ? '짧은 평균이 위에 있는 정배열이라 큰 흐름은 상승입니다.' : t.ma20 < t.ma50 && t.ma50 < t.ma200 ? '짧은 평균이 아래에 있는 역배열이라 큰 흐름은 하락입니다.' : '평균선 순서가 섞여 있어 방향을 정하는 중입니다.'));
    const s0 = (L.supports || [])[0], r0 = (L.resistances || [])[0];
    if (s0 || r0) out.push(`<b>지지·저항</b> · ${s0 ? `아래 지지선 ${usd(s0.price)}(과거 ${s0.touches}번 멈춘 자리, ${sgn((s0.price / p - 1) * 100)})` : ''}${s0 && r0 ? ', ' : ''}${r0 ? `위 저항선 ${usd(r0.price)}(${r0.touches}번 막힌 자리, ${sgn((r0.price / p - 1) * 100)})` : ''}. '지지선·저항선' 단추로 차트에 표시합니다.`);
    const rsi = t.rsi14;
    out.push(`<b>RSI</b> · ${num(rsi, 0)} — ${rsi >= 70 ? '과열 구간입니다. 강한 추세에서는 오래 머물 수 있지만 추격 매수는 조심합니다.' : rsi <= 30 ? '과매도 구간입니다. 반등이 나올 수 있지만 하락 추세라면 더 빠질 수 있습니다.' : rsi >= 55 ? '매수세가 조금 더 강한 중립 위쪽입니다.' : rsi <= 45 ? '매도세가 조금 더 강한 중립 아래쪽입니다.' : '어느 쪽으로도 쏠리지 않은 중립입니다.'}`);
    const mi = (d.indicators || []).find((x) => x.key === 'macd_h');
    if (mi) out.push(`<b>MACD</b> · ${esc(mi.state).replace(/신호선/g, '시그널')} — ${mi.tone > 0 ? '상승 탄력이 붙고 있습니다.' : mi.tone < 0 ? '상승 탄력이 약해지고 있습니다.' : '탄력이 엇갈립니다.'}`);
    if (t.relvol != null) out.push(`<b>거래량</b> · 마지막 날 거래량이 평소(50일 평균)의 ${num(t.relvol, 2)}배 — ${t.relvol >= 1.5 ? '관심이 크게 몰렸습니다. 오른 날이면 매수세가 실린 것, 내린 날이면 매도 물량이 많은 것입니다.' : t.relvol <= 0.7 ? '거래가 한산합니다.' : '평소 수준입니다.'}`);
    $('#chart-read').innerHTML = `<div class="cr-head">지금 차트 읽기</div><ul>${out.map((x) => `<li>${x}</li>`).join('')}</ul>`;
  }

  /* 매매 콜 성적 */
  function renderCalls(d) {
    const tail = d.model.tail || {}, st = (H && H.stats) || {};
    const row = (k, lab) => st[k] ? `<span><b>${lab} ${st[k].n}번</b> · 맞음 ${num(st[k].hit, 1)}% · 20일 뒤 시장 대비 평균 ${sgn(st[k].avg, 2, '%p')}</span>` : `<span>${lab} 기록 없음</span>`;
    const pct = d.model.pct;
    $('#calls-card').innerHTML = `<div class="cr-head">매매 콜(화살표)과 성공률</div>
      <p>화살표는 다각도 모델이 그날까지의 자료만으로 계산했을 때 <b>전체 상위 2%</b>(매수 콜 ▲)·<b>하위 2%</b>(매도 콜 ▼)였던 날입니다. 20거래일 뒤 수익률이 시장(SPY)보다 높으면 매수 콜 성공, 낮으면 매도 콜 성공으로 채점합니다.</p>
      <div class="cc-row">${H ? `${d.ticker} ${esc(H.stats_since || '')}부터 · ` : ''}${row('buy', '매수 콜')} ${row('sell', '매도 콜')}</div>
      <div class="cc-row hint">전체 종목 20년 표본 밖 성적: 상위 0.5% ${num((tail['상위 0.5%'] || {}).hit * 100, 1)}% · 상위 1% ${num((tail['상위 1%'] || {}).hit * 100, 1)}% · 상위 2% ${num((tail['상위 2%'] || {}).hit * 100, 1)}% · 하위 2% 매도 콜 ${num(100 - (tail['하위 2%'] || {}).hit * 100, 1)}% 맞음.${pct != null ? ` 오늘 이 종목은 전체 중 <b>상위 ${num(100 - pct, 1)}%</b>.` : ''}</div>`;
  }

  /* 왜 이렇게 판단했나 */
  const fmtF = (k, v) => {
    const f = (FK[k] || {}).fmt;
    if (v == null) return '–';
    if (f === 'pct') return sgn(v * 100, 1);
    if (f === 'rank') return num(v * 100, 0) + '%';
    if (f === 'x') return num(v, 2) + '배';
    if (f === 'n0') return num(v, 0);
    if (f === 'n1') return num(v, 1);
    return num(v, 2);
  };
  const dots = (c) => { const n = Math.min(3, Math.max(1, Math.round(Math.abs(c) / 0.02))); return '●'.repeat(n) + '○'.repeat(3 - n); };
  function renderWhy(d) {
    const m = d.model, feats = m.feats || [];
    const byAngle = {};
    feats.forEach(([k, v, c, rk]) => { const a = (FK[k] || {}).angle || '기타'; (byAngle[a] = byAngle[a] || []).push([k, v, c, rk]); });
    $('#angles').innerHTML = m.angles.map((a) => {
      const s = a.score || 0, w = Math.min(50, Math.abs(s) * 50);
      const why = [a.pos.length ? '＋ ' + a.pos.join(', ') : '', a.neg.length ? MINUS + ' ' + a.neg.join(', ') : ''].filter(Boolean).join(' · ') || '영향 작음';
      const items = (byAngle[a.angle] || []).filter((z) => Math.abs(z[2]) >= 0.003).slice(0, 6);
      const body = items.length ? items.map(([k, v, c, rk]) => {
        const f = FK[k] || { name: k, what: '', read: '' };
        const dir = c > 0 ? '<span class="tone p">시장보다 잘 갈 쪽 ▲</span>' : '<span class="tone n">못 갈 쪽 ▼</span>';
        return `<details class="feat"><summary><span class="fn">${esc(f.name)}</span><span class="fv">${fmtF(k, v)}</span>${dir}<span class="fd" title="영향 크기">${dots(c)}</span></summary>
          <div class="fx"><p><b>무엇인가</b> · ${esc(f.what)}</p><p><b>읽는 법</b> · ${esc(f.read)}</p>
          <p><b>이 종목은</b> · 현재 수치 ${fmtF(k, v)}${rk != null ? `, 오늘 분석 종목 523개 가운데 큰 쪽에서 ${num((1 - rk) * 100, 0)}% 위치` : ''}. 20년 자료로 배운 모델은 이 값을 이 종목·지금 시장 상황에서 <b>${c > 0 ? '시장보다 잘 갈 쪽' : '시장보다 못 갈 쪽'}</b>으로 봤습니다(영향 ${dots(c)}).</p></div></details>`;
      }).join('') : '<p class="hint">이 각도는 이번 판단에 거의 영향이 없습니다.</p>';
      return `<details class="ang-d"><summary class="ang"><span class="nm">${esc(a.angle)}</span><span class="bar"><i class="${s >= 0 ? 'p' : 'n'}" style="width:${w}%"></i></span><span class="why">${esc(why)}</span></summary><div class="ang-body">${body}</div></details>`;
    }).join('');
    $('#model-note').innerHTML = `각도 이름을 누르면 어떤 수치가 어떻게 판단을 움직였는지, 항목을 누르면 그 수치의 뜻과 읽는 법이 나옵니다. 빨간 막대는 앞으로 20거래일 동안 시장보다 나을 것으로, 파란 막대는 못할 것으로 보게 한 요인입니다.<br>`
      + `이 종목의 모델 확률 ${num(m.p_up, 1)}%(평균 ${num(m.base_up, 1)}%) · 오늘 전체 중 상위 ${num(100 - (m.pct ?? 50), 1)}% · 과거 같은 구간 평균 시장 대비 ${sgn(m.hist.ex20, 2)}.<br>`
      + `모델은 여러 수치를 함께 볼 때의 방향을 배운 것이라, 한 항목만 떼어 보면 상식과 반대로 나올 수 있습니다(예: 조정장에서는 최근 많이 오른 종목이 더 쉬어 가는 경향). 변곡점(지금이 바닥·고점 근처인지) 예측은 20년 검증에서 우연 수준이라 판단에 쓰지 않습니다(매달 다시 시험).`;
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


  /* 첫 화면: 시총 상위 100 보드(index.json의 top 표시, 순위는 매달 월간 작업이 확인) */
  const BTABS = [
    ['all', '전체', () => true],
    ['buy', '매수 쪽', (x) => /매수/.test(x.v)],
    ['sell', '매도 쪽', (x) => /매도/.test(x.v)],
    ['strong', '강한 상승 추세', (x) => x.p === '상승 추세' && (x.d2 ?? 0) > 10],
    ['dip', '상승 추세 중 조정', (x) => x.p === '상승 추세 중 조정'],
    ['down', '하락 추세', (x) => x.p === '하락 추세'],
    ['sig', '오늘 새 신호', (x) => (x.sig || []).length > 0],
    ['top', '모델 상위 2%', (x) => (x.pct ?? 0) >= 98],
    ['sepa', '미너비니 후보', (x) => x.sv === '매수 후보' || x.sv === '관심 목록'],
    ['kis', '오늘 신고가·돈 몰림', (x) => !!kisOf(x.t)],
  ];
  /* 한국투자증권 관찰 표시(11/29 — 지휘 본부 PLAN 8-4 1단계): 신고가·거래량 급증·매수 체결강도 상위에 든 종목. 판정에는 안 씀 */
  let KW = null;
  async function loadKW() { try { KW = await getJSON('data/kis_watch.json'); } catch (e) { KW = null; } }
  function kisOf(t) {
    if (!KW) return null;
    const f = [];
    if ((KW.new_high || []).includes(t)) f.push(['신고가', 'kh']);
    if ((KW.volume_surge || []).includes(t)) f.push(['거래량 급증', 'kv']);
    if ((KW.buy_power || []).includes(t)) f.push(['매수세 강함', 'kp']);
    if ((KW.new_low || []).includes(t)) f.push(['신저가', 'kl']);
    return f.length ? f : null;
  }
  const kisChips = (t) => (kisOf(t) || []).map(([lab, c]) => `<span class="kis-chip ${c}" title="한국투자증권 ${esc(KW.date || '')} 순위 — 관찰 표시(판정에 쓰지 않음)">${lab}</span>`).join('');
  let BT = 'all', BG = 'rank';
  const OPEN = { mk: false, tiles: false };   // 보드의 접는 칸이 열려 있나(5분마다 다시 그려도 유지)
  document.addEventListener('toggle', (e) => { if (e.target.id === 'mk-more') OPEN.mk = e.target.open; if (e.target.id === 'b-more') OPEN.tiles = e.target.open; }, true);
  /* ───────── 섹터 흐름 탭(12/2 선생님 "강한·약한 섹터, 신고가·신저가를 탭 하나로 나눠 한눈에 비교 · S&P 500 섹터별 수익률도",
     16:15 "뭐가 강한지 바로 보이게 · 한글로 · 도표로 · 1일·연초·1년 · 모든 칸 정렬 · 200일선 위아래 몇 % · 신고가 막대 아래 종목") ─────────
     data/sectors.json·data/hilo.json(tools/sectors.py) · data/index.json(종목 섹터·RS·200일선) · db/sp500.csv + db/subind_ko.json(세부 산업 한글)
     판단 문장 없이 숫자만 — 행동 조언은 Bridge에서 */
  const SEC_ETF = { 정보기술: 'XLK', 커뮤니케이션: 'XLC', 경기소비재: 'XLY', 금융: 'XLF', 헬스케어: 'XLV', 산업재: 'XLI', 에너지: 'XLE', 소재: 'XLB', 필수소비재: 'XLP', 유틸리티: 'XLU', 부동산: 'XLRE' };
  const SEC_P = [['d1', '1일'], ['w1', '1주'], ['m1', '1개월'], ['m3', '3개월'], ['m6', '6개월'], ['ytd', '연초 이후'], ['y1', '1년']];
  let BD = (() => { try { return localStorage.getItem('pk-bd') || 'stocks'; } catch (e) { return 'stocks'; } })();
  let SECS = null, HILO = null, WHY = null, SUBIND = null, SUBKO = {}, SEC_PER = 'm1', SEC_SORT = { k: 'm1', dir: -1 };
  function parseCSV(txt) {
    const out = []; let row = [], f = '', q = false;
    for (let i = 0; i < txt.length; i++) {
      const c = txt[i];
      if (q) { if (c === '"') { if (txt[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
      else if (c === '"') q = true; else if (c === ',') { row.push(f); f = ''; }
      else if (c === '\n') { row.push(f); out.push(row); row = []; f = ''; } else if (c !== '\r') f += c;
    }
    if (f || row.length) { row.push(f); out.push(row); }
    return out;
  }
  async function loadSecData() {
    if (!SECS) {
      SECS = await getJSON('data/sectors.json').catch(() => null);
      if (!SECS && IX) {   // sectors.json이 처음 생기기 전: 종목 파일의 섹터 ETF 상태(1개월·6개월)로 대신
        const rep = {}; IX.list.forEach((x) => { if (x.s && !rep[x.s]) rep[x.s] = x.t; });
        const rows = await Promise.all(Object.entries(rep).map(async ([s, t]) => {
          const d = await getJSON(`data/t/${t}.json`).catch(() => null); const ss = d && d.sector_state;
          return ss ? { etf: d.sector_etf || SEC_ETF[s], s, m1: ss.r1, m6: ss.r6, above200: ss.above200 } : null; }));
        SECS = { asof: IX.asof, list: rows.filter(Boolean), partial: true };
      }
    }
    if (!HILO) HILO = await getJSON('data/hilo.json').catch(() => ({ list: {} }));
    if (!WHY) WHY = await getJSON('data/why.json').catch(() => ({}));
    if (!SUBIND) {
      SUBIND = {};
      SUBKO = await getJSON('db/subind_ko.json').catch(() => ({}));
      try { const r = await fetch('db/sp500.csv', { cache: 'no-cache' }); parseCSV(await r.text()).slice(1).forEach((c) => { if (c[0]) { SUBIND[c[0]] = c[3]; SUBIND[c[0].replace('.', '-')] = c[3]; } }); } catch (e) { /* 세부 산업 없이 */ }
    }
  }
  const sMed = (a) => { const b = a.filter((v) => v != null && !isNaN(v)).sort((p, q) => p - q); if (!b.length) return null; const m = b.length >> 1; return b.length % 2 ? b[m] : (b[m - 1] + b[m]) / 2; };
  const sAvg = (a) => { const b = a.filter((v) => v != null && !isNaN(v)); return b.length ? b.reduce((p, q) => p + q, 0) / b.length : null; };
  const sHeat = (v, cap) => { if (v == null) return ''; const a = Math.min(1, Math.abs(v) / cap) * 0.55 + 0.05; return `background:${v >= 0 ? `rgba(224,49,49,${a.toFixed(2)})` : `rgba(28,126,214,${a.toFixed(2)})`}`; };
  const PCAP = { d1: 2, w1: 4, m1: 8, m3: 15, m6: 20, ytd: 25, y1: 30 };
  async function renderSectors() {
    const box = $('#bd-sectors');
    if (!IX) { try { IX = await getJSON('data/index.json'); } catch (e) { box.innerHTML = '<div class="card">자료를 불러오지 못했습니다.</div>'; return; } }
    if (!KW) await loadKW();
    await loadSecData();
    const L = IX.list.filter((x) => x.s);
    const HL = (HILO && HILO.list) || {}, hasHL = Object.keys(HL).length > 100;
    const isNH = (x) => hasHL ? !!(HL[x.t] || {}).nh : ((KW && (KW.new_high || []).includes(x.t)) || (x.sig || []).some((g) => g.includes('52주 신고가')));
    const isNL = (x) => hasHL ? !!(HL[x.t] || {}).nl : ((KW && (KW.new_low || []).includes(x.t)) || (x.sig || []).some((g) => g.includes('52주 신저가')));
    const koInd = (g) => SUBKO[g] || g;
    /* '왜 움직였나' 한 줄(구독 예약이 매일 아침 data/why.json에 씀 — 사실·원인만, 사라·팔라 없음) */
    const W = WHY || {}, wOk = W.asof && W.asof === ((SECS && SECS.asof) || IX.asof);
    const wSec = wOk ? Object.fromEntries((W.sectors || []).map((x) => [x.s, x.line])) : {};
    const wInd = wOk ? Object.fromEntries((W.industries || []).map((x) => [x.g, x.line])) : {};
    const wTk = wOk ? Object.fromEntries([...(W.nh || []), ...(W.nl || []), ...(W.movers || [])].map((x) => [x.t, x.line])) : {};
    /* 섹터별 종목 통계 */
    const bySec = {}; L.forEach((x) => (bySec[x.s] = bySec[x.s] || []).push(x));
    const st = Object.fromEntries(Object.entries(bySec).map(([s, xs]) => [s, {
      n: xs.length, up: xs.filter((x) => /상승 추세/.test(x.p || '')).length / xs.length * 100,
      a200: xs.filter((x) => (x.d2 ?? -1) > 0).length / xs.length * 100, rs: sAvg(xs.map((x) => x.rs)),
      nh: xs.filter(isNH), nl: xs.filter(isNL) }]));
    const rows = (SECS && SECS.list || []).map((x) => { const s = st[x.s] || {}; return { ...x, a200s: s.a200, ups: s.up, nhc: (s.nh || []).length, nlc: (s.nl || []).length, rs: s.rs }; });
    const spy = rows.find((x) => x.etf === 'SPY');
    if (spy) Object.assign(spy, { a200s: L.filter((x) => (x.d2 ?? -1) > 0).length / L.length * 100, ups: L.filter((x) => /상승 추세/.test(x.p || '')).length / L.length * 100, nhc: L.filter(isNH).length, nlc: L.filter(isNL).length, rs: sAvg(L.map((x) => x.rs)) });
    const secs = rows.filter((x) => x.etf !== 'SPY');
    const pers = SEC_P.filter(([k]) => rows.some((x) => x[k] != null));
    if (!pers.some(([k]) => k === SEC_PER)) SEC_PER = (pers[0] || ['m1'])[0];
    const perLab = (k) => (SEC_P.find((p) => p[0] === k) || [, k])[1];

    /* ① 한눈에: 기간별 섹터 막대(가운데 0, 오른쪽 빨강 오름 · 왼쪽 파랑 내림) */
    const byPer = secs.filter((x) => x[SEC_PER] != null).sort((p, q) => q[SEC_PER] - p[SEC_PER]);
    const maxAbs = Math.max(0.5, ...byPer.map((x) => Math.abs(x[SEC_PER])), spy && spy[SEC_PER] != null ? Math.abs(spy[SEC_PER]) : 0);
    const all = byPer.map((x) => x[SEC_PER]).concat(spy && spy[SEC_PER] != null ? spy[SEC_PER] : []), hiV = Math.max(0, ...all), loV = Math.max(0, -Math.min(0, ...all)), span = Math.max(maxAbs, hiV + loV), z0 = loV + hiV ? loV / span * 100 : 50; // 0의 자리는 오르내린 폭대로(빈 반쪽을 남기지 않음, 12/23)
    const best = byPer[0], worst = byPer[byPer.length - 1];
    const bar = (x, cls = '') => { const v = x[SEC_PER], w = Math.abs(v) / span * 100;
      return `<div class="sb-row ${cls}"><span class="sb-nm">${esc(x.s)}<em>${esc(x.etf)}</em></span>
        <span class="sb-track"><i class="sb-mid" style="left:${z0}%"></i><i class="sb-bar ${v >= 0 ? 'up' : 'dn'}" style="${v >= 0 ? `left:${z0}%;width:${w}%` : `left:${z0 - w}%;width:${w}%`}"></i></span>
        <b class="sb-v ${v >= 0 ? 'up' : 'dn'}">${sgn(v)}</b></div>`; };
    const spyV = spy && spy[SEC_PER];
    const ahead = byPer.filter((x) => spyV != null && x[SEC_PER] > spyV).length;
    /* 세부 산업(종목 3개 이상) — 위 기간 단추의 기간 수익률(산업 안 종목 단순 평균)로 줄 세움(12/2 선생님 "기간 바꾸면 같이 바뀌어야") */
    const pr = (x) => { const r = ((HL[x.t] || {}).r || {})[SEC_PER]; return r != null ? r : (SEC_PER === 'm1' ? x.r1 : null); };
    const secRet = Object.fromEntries(secs.map((x) => [x.s, x[SEC_PER]]));
    const byInd = {}; L.forEach((x) => { const g = SUBIND && SUBIND[x.t]; if (g) (byInd[g] = byInd[g] || []).push(x); });
    const indAll = Object.entries(byInd).filter(([, xs]) => xs.length >= 3).map(([g, xs]) => {
      const v = sAvg(xs.map(pr)), sr = secRet[xs[0].s];
      return { key: g, g: koInd(g), s: xs[0].s, n: xs.length, v, vs: v != null && sr != null ? v - sr : null,
        lead: xs.slice().sort((p, q) => (pr(q) ?? -1e9) - (pr(p) ?? -1e9)) }; });
    const inds = indAll.filter((z) => z.v != null).sort((p, q) => q.v - p.v);
    const indMax = Math.max(1, ...inds.slice(0, 5).concat(inds.slice(-5)).map((z) => Math.abs(z.v)));
    const indBar = (z) => { const up = z.v >= 0, w = Math.max(3, Math.abs(z.v) / indMax * 100), out = w < 34;
      return `<div class="ib-row"><div class="ib-top"><b>${esc(z.g)}</b><span class="ib-sec">${esc(z.s)} · ${z.n}종목</span></div>${wInd[z.g] ? `<p class="why-line">${esc(wInd[z.g])}</p>` : ''}
        <div class="ib-track"><i class="${up ? 'up' : 'dn'}" style="width:${w.toFixed(1)}%"></i><span${out ? ` class="out" style="padding-left:calc(${w.toFixed(1)}% + 8px)"` : ''}>${sgn(z.v)}${z.vs != null ? ` · 섹터보다 ${sgn(z.vs, 1, '%p')}` : ''}</span></div>
        <div class="ib-meta">${z.lead.map((x) => { const r = pr(x); return `<a href="#${esc(x.t)}" title="${esc(x.n)}" class="${r == null ? '' : r >= 0 ? 'u' : 'd'}">${esc(x.t)}<em>${r == null ? '' : sgn(r, 1)}</em></a>`; }).join('')}</div></div>`; };
    /* 세 축 산업 자리(산업 단위까지만 — 공개 화면) */
    const AXIS_IND = [['Semiconductors', '반도체'], ['Semiconductor Materials & Equipment', '반도체'], ['Systems Software', '사이버보안'], ['Application Software', '소프트웨어'], ['Internet Services & Infrastructure', 'AI 인프라'], ['Interactive Media & Services', '빅테크']];
    const axisRows = AXIS_IND.map(([k, ax]) => { const z = indAll.find((y) => y.key === k); if (!z || z.v == null) return '';
      const rk = inds.indexOf(z) + 1;
      return `<div class="ax-row"><span class="ax-nm">${esc(z.g)}<em>${esc(ax)}</em></span><span class="ax-rk"><b>${rk}</b> / ${inds.length}위</span>
        <span class="ax-pos"><i style="left:${((rk - 1) / Math.max(1, inds.length - 1) * 100).toFixed(1)}%"></i></span><b class="${z.v >= 0 ? 'up' : 'dn'}">${sgn(z.v)}</b><span class="ax-vs">${z.vs != null ? `섹터보다 ${sgn(z.vs, 1, '%p')}` : ''}</span></div>`; }).join('');
    const hasPer = Object.values(HL).some((v) => v.r);

    /* ② 표: 모든 칸 정렬 */
    const COLS = [['s', '섹터', 'txt'], ...pers.map(([k, lab]) => [k, lab, 'ret']), ['d200', '200일선 대비', 'd200'], ['a200s', '200일선 위 종목', 'pct'], ['ups', '상승 추세 종목', 'pct'], ['rs', '평균 상대강도', 'n0'], ['nhc', '신고가', 'n0'], ['nlc', '신저가', 'n0']];
    const sk = SEC_SORT.k, dir = SEC_SORT.dir;
    const sorted = secs.slice().sort((p, q) => { const a = p[sk], b = q[sk]; if (a == null && b == null) return 0; if (a == null) return 1; if (b == null) return -1; return (typeof a === 'string' ? a.localeCompare(b, 'ko') : a - b) * dir; });
    const cell = (x, [k, , t]) => {
      if (t === 'txt') return `<td class="sec-nm"><b>${esc(x.s)}</b><em>${esc(x.etf)}</em></td>`;
      if (t === 'ret') return `<td class="sec-v${k === sk ? ' on' : ''}" style="${sHeat(x[k], PCAP[k])}">${sgn(x[k])}</td>`;
      if (t === 'd200') return `<td class="sec-b${k === sk ? ' on' : ''}">${x.d200 != null ? `<span class="${x.d200 >= 0 ? 'up' : 'dn'}">${x.d200 >= 0 ? '위 ' : '아래 '}${Math.abs(x.d200).toFixed(1)}%</span>` : x.above200 == null ? '–' : x.above200 ? '<span class="up">위</span>' : '<span class="dn">아래</span>'}</td>`;
      if (t === 'pct') return `<td class="sec-b${k === sk ? ' on' : ''}">${num(x[k], 0)}%</td>`;
      return `<td class="sec-b${k === sk ? ' on' : ''}">${num(x[k], 0)}</td>`; };
    const arrow = (k) => k === sk ? (dir < 0 ? ' ▼' : ' ▲') : '';

    /* ③ 신고가·신저가: 섹터 막대 + 그 아래 종목 */
    const nhAll = L.filter(isNH), nlAll = L.filter(isNL);
    const maxB = Math.max(1, ...Object.values(st).map((s) => Math.max(s.nh.length, s.nl.length)));
    const hlBlock = (k, cls) => Object.entries(st).filter(([, s]) => s[k].length).sort((p, q) => q[1][k].length - p[1][k].length)
      .map(([s, v]) => `<div class="hl-sec"><div class="hl-bar"><span>${esc(s)}</span><i class="${cls}" style="width:${(v[k].length / maxB * 100).toFixed(0)}%"></i><b>${v[k].length}</b></div>
        <div class="hl-tks">${v[k].slice().sort((p, q) => (q.rs ?? 0) - (p.rs ?? 0)).map((x) => `<a class="hl-tk ${cls}" href="#${esc(x.t)}" title="${esc(x.n)}"><b>${esc(x.t)}</b><em>${esc((x.n || '').replace(/,? Inc\.?$|,? Corp(oration)?\.?$|,? Co\.?$/,'').slice(0, 18))}</em></a>`).join('')}</div>${v[k].filter((x) => wTk[x.t]).map((x) => `<p class="why-line"><b>${esc(x.t)}</b> ${esc(wTk[x.t])}</p>`).join('')}</div>`).join('') || '<p class="hint">오늘은 없어요.</p>';
    const MT = await getJSON('data/market_turn.json').catch(() => null);
    const asof = (SECS && SECS.asof) || IX.asof;

    box.innerHTML = `
      <div class="card">
        <div class="card-head"><h2>어디가 강하고, 어디가 약한가</h2><div class="seg" id="sec-per">${pers.map(([k, lab]) => `<button type="button" data-sp="${k}" class="${k === SEC_PER ? 'on' : ''}">${lab}</button>`).join('')}</div></div>
        ${best && worst ? `<div class="sec-head">
          <div class="sh-box up"><span>가장 강한 섹터</span><b>${esc(best.s)}</b><em>${sgn(best[SEC_PER])}</em></div>
          <div class="sh-box mid"><span>S&amp;P 500</span><b>${spyV != null ? sgn(spyV) : '–'}</b><em>${spyV != null ? `11개 중 ${ahead}개가 시장보다 강함` : perLab(SEC_PER)}</em></div>
          <div class="sh-box dn"><span>가장 약한 섹터</span><b>${esc(worst.s)}</b><em>${sgn(worst[SEC_PER])}</em></div></div>` : ''}
        <div class="sb-wrap">${spy && spyV != null ? bar(spy, 'spy') : ''}${byPer.map((x) => bar(x)).join('')}</div>
        <p class="hint">${esc(perLab(SEC_PER))} 수익률 · 섹터 ETF ${esc(asof)} 종가 · 오른쪽 빨강 = 상승, 왼쪽 파랑 = 하락${SECS && SECS.partial ? ' · 지금은 1개월·6개월만 있어요(곧 1일~1년이 채워져요)' : ''}</p>
        ${Object.keys(wSec).length ? `<div class="why-box"><h4>왜 움직였나</h4>${secs.filter((x) => wSec[x.s]).sort((p, q) => (q[SEC_PER] ?? 0) - (p[SEC_PER] ?? 0)).map((x) => `<p><b class="${(x[SEC_PER] ?? 0) >= 0 ? 'up' : 'dn'}">${esc(x.s)}</b> ${esc(wSec[x.s])}</p>`).join('')}${W.note ? `<p class="hint">${esc(W.note)}</p>` : ''}</div>` : ''}
        <h3 class="sec-sub">세부 산업 — ${esc(perLab(SEC_PER))} 수익률이 가장 높은 곳 · 낮은 곳</h3>
        <div class="sec-two">
          <div class="sec-col up"><h3>강한 산업 5</h3>${inds.slice(0, 5).map(indBar).join('')}</div>
          <div class="sec-col dn"><h3>약한 산업 5</h3>${inds.slice(-5).reverse().map(indBar).join('')}</div>
        </div>
        <p class="hint">산업 수익률 = 그 산업 S&amp;P 500 종목(3개 이상)의 ${esc(perLab(SEC_PER))} 수익률 단순 평균. '섹터보다'는 속한 섹터 ETF와의 차이 — 섹터가 빠져도 버티는 산업, 섹터가 올라도 뒤처지는 산업이 보여요. 종목은 같은 기간 수익률 순.${!hasPer && SEC_PER !== 'm1' ? ' (종목별 기간 수익률이 아직 없어 곧 채워져요)' : ''}</p>
        ${axisRows ? `<h3 class="sec-sub">세 축 산업은 지금 어디쯤 <small class="hint">${esc(perLab(SEC_PER))} · 전체 ${inds.length}개 산업 중 순위</small></h3><div class="ax-wrap">${axisRows}</div>` : ''}
      </div>
      <div class="card">
        <div class="card-head"><h2>S&amp;P 500 섹터별 수익률</h2><span class="hint">칸 이름을 누르면 정렬 · 한 번 더 누르면 반대로</span></div>
        <div class="sec-wrap"><table class="sec-t"><thead><tr>${COLS.map(([k, lab]) => `<th><button type="button" data-ss="${k}" class="${k === sk ? 'on' : ''}">${lab}${arrow(k)}</button></th>`).join('')}</tr></thead>
        <tbody>${spy ? `<tr class="sec-spy">${COLS.map((c) => cell(spy, c)).join('')}</tr>` : ''}${sorted.map((x) => `<tr>${COLS.map((c) => cell(x, c)).join('')}</tr>`).join('')}</tbody></table></div>
        <p class="hint">수익률·200일선 대비는 섹터 ETF 종가 기준. 200일선 위 종목·상승 추세 종목·상대강도·신고가·신저가는 그 섹터의 S&amp;P 500 종목으로 셌어요. 빨강 = 상승, 파랑 = 하락(진할수록 큼).</p>
      </div>
      <div class="card">
        <div class="card-head"><h2>52주 신고가 · 신저가</h2><span class="hint">${esc(asof)} 종가${MT && MT.near_hi_share != null ? ` · 신고가 5% 안 종목 ${num(MT.near_hi_share * 100, 0)}%` : ''}</span></div>
        <div class="hl-sum"><div class="up"><span>신고가</span><b>${nhAll.length}</b></div><div class="hl-ratio"><i class="up" style="flex:${nhAll.length || 0.001}"></i><i class="dn" style="flex:${nlAll.length || 0.001}"></i></div><div class="dn"><span>신저가</span><b>${nlAll.length}</b></div></div>
        <div class="sec-two">
          <div class="sec-col up"><h3>신고가 — 섹터별</h3>${hlBlock('nh', 'up')}</div>
          <div class="sec-col dn"><h3>신저가 — 섹터별</h3>${hlBlock('nl', 'dn')}</div>
        </div>
        <p class="hint">종가가 최근 1년 중 가장 높은(낮은) 종목. 종목을 누르면 차트로 가요.</p>
      </div>`;
  }
  function setBD(k) {
    BD = k; try { localStorage.setItem('pk-bd', k); } catch (e) { /* 저장 안 돼도 됨 */ }
    document.querySelectorAll('#bd-tabs button').forEach((b) => { const on = b.dataset.bd === k; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); });
    $('#bd-stocks').hidden = k !== 'stocks'; $('#bd-sectors').hidden = k !== 'sectors';
    if (k === 'sectors') renderSectors();
  }
  async function showBoard() {
    if ($('#ask-card')) $('#ask-card').hidden = true;
    showBlocks(false); showMsg(''); $('#board').hidden = false; document.title = "Seok's Picker · 시총 상위 100 보드"; setBD(BD);
    if (location.hash) history.replaceState(null, '', location.pathname);
    if (!IX) { try { IX = await getJSON('data/index.json'); } catch (e) { showMsg('목록을 불러오지 못했습니다.'); return; } }
    if (!TS) { try { TS = await getJSON('data/turn_stats.json'); } catch (e) { TS = null; } }
    if (!KW) await loadKW();
    const mk = IX.market || {};
    await loadIntra();
    const IM = intraOk() ? Object.fromEntries(INTRA.list.map((x) => [x.t, x])) : null;
    /* 12/02 선생님: S&P 500 전체(약 524)를 판정하고, 탭마다 100개까지 — 시총 상위 100 종목을 위에(시총 순), 그다음 나머지(모델 점수 순) */
    const ov = (x) => { const i = IM && IM[x.t]; return i ? { ...x, v: i.v, mv: i.mv, d: i.d, pct: i.pct, p: i.p, sv: i.sv ?? x.sv, was: i.was, cf: i.cf, av: i.av, intra: true } : x; };
    const every = IX.list.filter((x) => !x.auto).map(ov).sort(   /* 자동 차트 종목(ETF 등, 12/11)은 보드·분포 밖 — 찾으면 차트는 나옴 */
      (p, q) => ((q.top ? 1 : 0) - (p.top ? 1 : 0)) || (p.top ? (p.rk || 999) - (q.rk || 999) : (q.pct ?? 0) - (p.pct ?? 0)));
    const top = every.filter((x) => x.top);
    const cnt = (f) => every.filter(f).length;
    /* 11/29 선생님 요청: 시장 판정만 보이고, 수치와 '시장 꼭지·바닥 점검'은 접어 둠(펼친 상태는 5분 새로 그림에도 유지) */
    const T = mk.turn || {};
    const er = T.exposure_range, expo = Array.isArray(er) && er.length === 2 && fin(er[0]) && fin(er[1]) && er[0] <= er[1] ? ` · 비중 제안(참고) ${num(er[0], 0)}~${num(er[1], 0)}%` : '';
    $('#b-mkt').innerHTML = `<div class="mk-row mk-only"><div><div class="hint">시장 판정(S&amp;P 500, SPY)</div><div class="mk-st st ${esc(mk.state)}">${esc(mk.state || '')}</div></div>
        <p class="mk-say">${mkSay(mk)}${T.phase ? ` <b>${esc(T.phase)} 단계</b>${expo}.` : ''}</p></div>
      <details class="mk-more" id="mk-more"${OPEN.mk ? ' open' : ''}><summary>시장 수치와 꼭지·바닥 점검 보기</summary>
      <div class="mk-cells">
        <span><em>12개월</em>${sgn(mk.r12)}</span><span><em>1개월</em>${sgn(mk.r1)}</span><span><em>200일선</em>${mk.above200 ? '위' : '아래'}</span>
        <span><em>시장 폭</em>${num(mk.breadth200, 0)}%</span><span><em>VIX</em>${num(mk.vix, 1)}</span><span><em>분산일(25일)</em>${num(mk.dist25, 0)}일</span></div>
      ${turnHtml(mk.turn, mk)}</details>`;
    renderTop10();
    const spyL = liveOf('SPY', IX.asof);
    const jud = IM ? `판정은 <b>장중 임시 ${esc(kstTime(Date.parse(INTRA.at) / 1000))}</b>(지금 가격을 오늘 봉으로 다시 계산 · ${esc(IX.asof)} 종가 판정과 다른 종목 ${INTRA.changed}개, 확정은 장 마감 뒤)` : `판정은 ${esc(IX.asof)} 종가`;
    $('#b-asof').innerHTML = spyL ? `<i class="ldot"></i><span class="q-at">${esc(kstTime(spyL.ts))}</span> 시세 · ${jud} · SPY <span class="q-spy">${sgn(spyL.chg, 2)}</span>` : `${esc(IX.asof)} 종가 · 판정은 매일 아침 갱신`;
    $('#b-sum').innerHTML = [['매수', '#c92a2a'], ['분할매수', '#e8590c'], ['관망', '#868e96'], ['분할매도', '#1c7ed6'], ['매도', '#1864ab']].map(([v, col]) => {
      const n = cnt((x) => x.v === v); return `<span class="bs" style="--c:${col}"><b>${n}</b>${v}</span>`; }).join('')
      + `<div class="vbar">${[['매수', '#c92a2a'], ['분할매수', '#e8590c'], ['관망', '#ced4da'], ['분할매도', '#1c7ed6'], ['매도', '#1864ab']].map(([v, col]) => `<i style="width:${(cnt((x) => x.v === v) / Math.max(1, every.length) * 100).toFixed(2)}%;background:${col}"></i>`).join('')}</div>`
      + `<span class="hint bs-scope">S&amp;P 500 등 ${every.length}종목 판정</span>`;
    $('#b-tabs').innerHTML = BTABS.map(([k, lab, f]) => `<button data-bt="${k}" class="${k === BT ? 'on' : ''}">${k === 'all' ? '시총 TOP100' : lab} <em>${k === 'all' ? top.length : cnt(f)}</em></button>`).join('');
    const f = BTABS.find((x) => x[0] === BT)[2];
    const hit = every.filter(f), list = BT === 'all' ? top : hit.slice(0, 100);
    const tile = (x) => `<div class="tile ${VC(x.v)}" title="${esc(x.n)}">
        <div class="tt"><a class="tile-a" href="#${esc(x.t)}"><b>${esc(x.t)}</b></a>${x.ai ? '<span class="aib">AI</span>' : ''}<span class="rk">${x.top ? x.rk + '위' : 'S&amp;P'}</span></div>
        <div class="tn">${esc(x.n)}</div>
        ${(() => { const lv = liveOf(x.t, IX.asof); const p = lv ? lv.p : x.pr, c = lv ? lv.chg : x.c; return `<div class="tp" data-px="${esc(x.t)}">${tilePx(lv, p, c)}</div>`; })()}
        <div class="tv">${esc(x.v)}${x.cf ? `<span class="intra-tag" title="${x.cf === 'down' ? `판정자는 ${esc(x.av)}, 다각도 모델은 10단계 중 ${x.d}단계 — 엇갈려 관망으로 낮춤` : `판정자는 ${esc(x.av)}, 다각도 모델은 10단계 중 ${x.d}단계 — 엇갈려 모델 판정을 보여 줌`}">${x.cf === 'down' ? '엇갈림 · 낮춤' : '엇갈림 · 모델 판정'}</span>` : ''}${x.intra ? `<span class="intra-tag" title="장중 임시 판정${x.was ? ` — 종가 판정은 ${esc(x.was)}` : ''}">${x.was ? `장중 바뀜 · 종가 ${esc(x.was)}` : '장중'}</span>` : ''}</div>
        <div class="tph"><span>${esc(x.p)}</span>${sepaChip(x.sv, x.st, x.tt, x.rs, 'sm')}</div>
        <div class="tbar" title="모델 점수 백분위"><i style="width:${x.pct ?? 50}%"></i></div>
        ${(x.sig || []).length ? `<div class="tsig">${x.sig.map(esc).join(' · ')}</div>` : ''}
        ${kisOf(x.t) ? `<div class="tkis">${kisChips(x.t)}</div>` : ''}
        <div class="tfoot">${x.top ? coBtn(x.t, 'sm') : ''}</div>
      </div>`;
    /* 11/29 선생님 요청: 한눈에는 15개 정도만, 나머지는 접어 두고 궁금하면 펴 보기 */
    const gw = ($('#b-grid') && $('#b-grid').clientWidth) || 900, tw = matchMedia('(max-width: 760px)').matches ? 130 : 150;
    const cols = Math.max(1, Math.floor((gw + 8) / (tw + 8)));
    const SHOW = cols * 2;   // 12/02 선생님: 탭마다 두 줄만 보이고 나머지는 접기
    const more = (n, inner) => `<details class="b-more" id="b-more"${OPEN.tiles ? ' open' : ''}><summary>나머지 ${n}개 펴 보기</summary>${inner}</details>`;
    let html = '';
    if (BG === 'sector') {
      const groups = {}; list.forEach((x) => (groups[x.s || '기타'] = groups[x.s || '기타'] || []).push(x));
      let shown = 0; const head = [], tail = []; let nTail = 0;
      Object.entries(groups).sort((p, q) => q[1].length - p[1].length).forEach(([s, xs]) => {
        const g = `<div class="bgrp"><div class="bgh">${esc(s)} <em>${xs.length}</em></div><div class="tiles">${xs.map(tile).join('')}</div></div>`;
        if (shown < SHOW) { head.push(g); shown += xs.length; } else { tail.push(g); nTail += xs.length; }
      });
      html = head.join('') + (tail.length ? more(nTail, tail.join('')) : '');
    } else html = `<div class="tiles">${list.slice(0, SHOW).map(tile).join('')}</div>` + (list.length > SHOW ? more(list.length - SHOW, `<div class="tiles">${list.slice(SHOW).map(tile).join('')}</div>`) : '');
    $('#b-grid').innerHTML = (list.length ? html : '<p class="hint">해당하는 종목이 없습니다.</p>')
      + (BT !== 'all' && hit.length > 100 ? `<p class="hint">해당 종목 ${hit.length}개 중 100개만 보여요(시총 상위 100 먼저, 그다음 모델 점수 순).</p>` : '');
    $('#b-note').textContent = '칸 색 = 판단(빨강 매수 쪽, 파랑 매도 쪽) · SEPA = 미너비니 결론(빨강 매수 후보 · 주황 관심 목록 · 회색 탈락) · 아래 막대 = 모델 점수 백분위 · AI = 판정자 검토 종목'
      + (KW ? ` · 신고가·거래량 급증·매수세·신저가 = 한국투자증권 ${KW.date || ''} 순위(거래소당 100개까지) 중 이 종목, 관찰 표시만(판정에 쓰지 않음)` : '');
    renderPerf();
  }
  function mkSay(mk) {
    const s = [];
    if (mk.state === '상승') s.push('시장은 1년·1개월 모두 오르는 상승 국면입니다.');
    else if (mk.state === '조정') s.push('시장은 1년 흐름은 상승이지만 최근 한 달은 밀리는 조정 국면입니다.');
    else if (mk.state === '반등') s.push('시장은 1년 흐름은 하락인데 최근 한 달은 반등하는 국면입니다.');
    else if (mk.state === '하락') s.push('시장은 1년·1개월 모두 내리는 하락 국면입니다. 매수 신호의 신뢰도가 낮아집니다.');
    if (mk.dist25 >= 5) s.push(`최근 25거래일 분산일이 ${mk.dist25}일로 많아 큰손 매도 흔적이 보입니다.`);
    if (mk.vix >= 25) s.push(`VIX ${num(mk.vix, 1)}로 불안이 큰 장입니다.`);
    if (mk.breadth200 != null) s.push(`S&P 500 종목의 ${num(mk.breadth200, 0)}%가 200일선 위에 있습니다.`);
    return s.join(' ');
  }
  async function renderPerf() {
    if (!$('#b-perf')) return;   // 12/2: 공개 화면에서 뺌
    let g = null; try { g = await getJSON('db/grades.json'); } catch (e) {}
    const tail = (await getJSON('data/model/meta.json').catch(() => null))?.calibration?.up20?.tail || {};
    const all = g && g.by_src && g.by_src['전체'] || {};
    const live = Object.entries(all).filter(([k, e]) => e.n20 || e.n5).map(([k, e]) => `<tr><td>${esc(k)}</td><td>${e.n5 ?? 0}</td><td>${e.hit5 ?? '–'}%</td><td>${e.n20 ?? 0}</td><td>${e.hit20 ?? '–'}%</td><td>${e.edge20 ?? '–'}</td></tr>`).join('');
    $('#b-perf').innerHTML = `<div class="card-head"><h2>판단 성적표</h2><span class="hint">맞힌 비율이 50% 근처면 동전 던지기와 같습니다</span></div>
      <div class="pf-grid"><div><div class="j-sub">20년 표본 밖 검증(전 종목, 20거래일 뒤 시장 대비)</div>
        <table class="pf"><tr><th>신호</th><th>횟수</th><th>맞음</th><th>평균</th></tr>
        ${[['상위 0.5% (가장 강한 매수 콜)', '상위 0.5%', 1], ['상위 1%', '상위 1%', 1], ['상위 2% (매수 콜 화살표)', '상위 2%', 1], ['상위 10% (매수 판정)', '상위 10%', 1], ['하위 2% (매도 콜 화살표)', '하위 2%', -1], ['하위 1%', '하위 1%', -1]].map(([lab, k, s]) => { const e = tail[k] || {}; const hit = s > 0 ? e.hit * 100 : 100 - e.hit * 100; return `<tr><td>${lab}</td><td>${num(e.n, 0)}</td><td><b>${num(hit, 1)}%</b></td><td>${sgn(e.ex20 * 100, 2, '%p')}</td></tr>`; }).join('')}</table>
        <p class="hint">강한 신호만 골라 쓸수록 맞히는 비율이 올라가지만(상위 0.5% 60%), 신호 수는 줄어듭니다. 70%는 아직 어떤 조합으로도 나오지 않았습니다.</p></div>
      <div><div class="j-sub">실제 운영 채점(2026-11-24부터 쌓임)</div>
        ${live ? `<table class="pf"><tr><th>출처</th><th>5일 채점</th><th>맞음</th><th>20일 채점</th><th>맞음</th><th>판단 수익</th></tr>${live}</table>` : '<p class="hint">첫 판정이 5거래일을 넘기면(12월 초) 여기에 쌓이기 시작합니다.</p>'}</div></div>`;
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
      const st = `${s.cond || ''} 20년: 20거래일 뒤 시장을 웃돈 비율 ${num(s.hit, 1)}% (평균보다 ${sgn(s.ex, 1, '%p')}) · ${num(s.n, 0)}번`;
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
    $('#pop-b').textContent = key === 'macd_h' ? 'MACD는 12일 지수평균에서 26일 지수평균을 뺀 값이고, 시그널(회색 선)은 MACD의 9일 평균입니다. MACD가 시그널 위로 올라서면 상승 탄력이 붙는 것으로, 아래로 내려가면 꺾이는 것으로 봅니다. 막대(히스토그램)는 둘의 차이입니다.' : body;
    $('#pop-s').textContent = stat || (body && note && body !== note ? note : '');
    $('#pop').hidden = false;
  }
  document.addEventListener('click', (e) => {
    const cd = e.target.closest('[data-day]'); if (cd) { CAL.day = cd.dataset.day; CAL.open = false; renderTop10().then(() => { const b = $('#b-top10'); if (b) b.scrollIntoView({ behavior: 'smooth', block: 'start' }); }); return; }
    const cy = e.target.closest('[data-cy]'); if (cy) { CAL.ym = [+cy.dataset.cy, 1]; const [lo] = calRange(); if (`${cy.dataset.cy}-01` < lo) CAL.ym = [+lo.slice(0, 4), +lo.slice(5, 7)]; renderTop10(); return; }
    const ca = e.target.closest('[data-cal]'); if (ca) {
      const a = ca.dataset.cal;
      if (a === 'toggle') CAL.open = !CAL.open;
      else if (a === 'back') { CAL.day = null; CAL.open = false; CAL.ym = null; }
      else if (a === 'last') { CAL.ym = null; }
      else { let [y, m] = CAL.ym; m += a === 'next' ? 1 : -1; if (m < 1) { m = 12; y--; } if (m > 12) { m = 1; y++; } CAL.ym = [y, m]; }
      renderTop10(); return;
    }
    const rq = e.target.closest('[data-req]'); if (rq) { sendReq(rq); return; }
    const tkb = e.target.closest('#tk-tabs [data-tk]'); if (tkb) { switchTk(tkb.dataset.tk); return; }
    const cb = e.target.closest('[data-co]'); if (cb) { e.preventDefault(); coOpen(cb.dataset.co, cb); return; }
    if (e.target.id === 'co-ov' || e.target.closest('#co-x')) { coClose(); return; }
    const b = e.target.closest('[data-g]');
    if (b) { explain(b.dataset.g, b.dataset.t || b.dataset.g, b.dataset.n, b.dataset.s); return; }
    if (e.target.id === 'pop' || e.target.closest('.pop-x')) $('#pop').hidden = true;
    const r = e.target.closest('#recent button'); if (r) load(r.dataset.t);
    const rg = e.target.closest('#range button'); if (rg) setRange(+rg.dataset.n);
    const tf = e.target.closest('#tf button'); if (tf && cur) { TF = tf.dataset.tf; renderChart(cur); }
    const tg = e.target.closest('#toggles button'); if (tg && cur) { SHOW[tg.dataset.k] = !SHOW[tg.dataset.k]; renderChart(cur); }
    const so = e.target.closest('.sepa-more'); if (so) { e.preventDefault(); const f = $('#' + so.dataset.open); if (f) { f.open = true; f.scrollIntoView({ behavior: 'smooth', block: 'start' }); } return; }
    const bt = e.target.closest('#b-tabs button'); if (bt) { BT = bt.dataset.bt; showBoard(); }
    const bd = e.target.closest('#bd-tabs button'); if (bd) { setBD(bd.dataset.bd); return; }
    const ss = e.target.closest('[data-ss]'); if (ss) { const k = ss.dataset.ss; SEC_SORT = SEC_SORT.k === k ? { k, dir: -SEC_SORT.dir } : { k, dir: k === 's' ? 1 : -1 }; renderSectors(); return; }
    const sp = e.target.closest('[data-sp]'); if (sp) { SEC_PER = sp.dataset.sp; renderSectors(); return; }
    const bg = e.target.closest('#b-group button'); if (bg) { BG = bg.dataset.g; document.querySelectorAll('#b-group button').forEach((b) => b.classList.toggle('on', b === bg)); showBoard(); }
    const hm = e.target.closest('#home'); if (hm) { e.preventDefault(); $('#q').value = ''; showBoard(); }
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (!$('#pop').hidden) $('#pop').hidden = true; else coClose(); } });
  $('#search').addEventListener('submit', (e) => { e.preventDefault(); load($('#q').value); });
  window.addEventListener('hashchange', () => load(location.hash.slice(1)));

  /* api.js(설정 창·바로 다시 판정·질문하기)에 넘기는 화면 함수 */
  window.PICKER = {
    state: () => ({ cur, sy: SY, live: cur ? liveOf(cur.ticker, cur.asof) : null, flag: cur && SYF && SYF.list ? SYF.list[cur.ticker] || null : null, market: IX && IX.market }),
    setSayo(tk, sy, flags, R, pend) {   // 서버 작업이 저장소에 올린 새 판정(공개 raw에서 바로)(Pages 반영 1~10분을 기다리지 않음) · pend = 정시 반영 대기
      if (!cur || cur.ticker !== tk) return;
      SY = sy; SYP = pend || null; if (flags) SYF = flags; JUST = { tk, note: R && R.note };
      renderTop(cur); renderSayo(cur); if (window.PickerAPI) window.PickerAPI.askRender();
    },
    rerender() { if (cur && TK.tab === 'sayo') renderSayo(cur); if (cur && window.PickerAPI) window.PickerAPI.askRender(); },
  };
  boot().then(() => { renderRecent(); load(location.hash.slice(1)); });
})();
