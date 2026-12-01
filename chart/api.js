/* Seok's Picker — 설정 창·판정 단추·질문하기(선생님 지시 2026-11-27, 판정 단추는 2026-11-29 서버 받는 곳으로 — 주문 O-picker-화면전환)
   ① 설정 창: Claude API 키(질문하기용, 이 기기에만) · 판정 단추 비밀번호(이 기기에만) · 질문하기 모델 · 이번 달 사용액.
      깃허브 토큰·저장소 비밀값 넣기(예전 gh.enc.json·'예약 작업에도 쓰기')는 없앴다 — 서버 비밀값은 지휘 본부가 넣는다.
      판정 담당별 모델·비용 한도·예약 작업 켜기는 저장소 설정 db/api/config.json을 읽기만 한다(화면에서 바꾸지 않음).
   ② 사요? 마요? '다시 판정'·'꼼꼼히'·'긴급 재판정'·'바로 판정하기': Picker 서버 받는 곳(core/runner/README.md 8절)
      POST /sayo(헤더 X-Picker-Key) → GET /status?req= 를 몇 초마다 → done이면 서버 작업이 저장소에 올린 판정 기록을 다시 읽어 그린다.
      진행 중 요청은 이 기기에 남겨 화면을 닫았다 열어도 이어 본다.
   ③ 질문하기: 이 종목 자료를 붙여 Claude에 바로 묻기(브라우저 → Claude API, 키는 이 기기에만)
   공개 저장소다 — 키·비밀번호는 코드·파일 어디에도 쓰지 않는다. app.js가 window.PICKER로 화면 함수를 넘겨준다. */
(() => {
  'use strict';
  const REPO = 'hangseokemail-spec/hangseokemail-spec.github.io';
  const K_STORE = 'seoks-picker-api-v1', K_RUNS = 'seoks-picker-api-runs-v1', K_ASK = 'seoks-picker-ask-v1', K_USE = 'seoks-picker-ask-usd-v1';
  const MINUS = '−';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = (s, r = document) => r.querySelector(s);
  const ls = { get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  const money = (x) => '$' + (x < 0.1 ? x.toFixed(3) : x.toFixed(2));
  const month = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 7);
  const sleep = (ms) => new Promise((ok) => setTimeout(ok, ms));

  /* 모델과 값(백만 토큰당 달러, 2026-11 공식 가격 — 페이블은 5.1 공개 가격, 실제 청구는 콘솔이 정확). 배치는 절반 */
  const MODELS = [
    { id: 'claude-fable-5-2', name: '페이블 5.2', note: '가장 깊게 — 비쌈', p: { in: 10, out: 50, cw: 12.5, cr: 1 } },
    { id: 'claude-opus-5-5', name: '오퍼스 5.5', note: '깊게 — 지금 기본', p: { in: 4, out: 20, cw: 5, cr: 0.2 } },
    { id: 'claude-sonnet-5-5', name: '소네트 5.5', note: '빠르고 오퍼스의 절반 값', p: { in: 2, out: 10, cw: 2.5, cr: 0.1 } },
    { id: 'claude-haiku-5-5', name: '하이쿠 5.5', note: '가장 싸고 빠름 — 판정엔 비추천', p: { in: 0.1, out: 0.5, cw: 0.125, cr: 0.01 } },
  ];
  const PM = Object.fromEntries(MODELS.map((m) => [m.id, m]));
  const DEF = {
    models: { sayo_tech: 'claude-opus-5-5', sayo_biz: 'claude-opus-5-5', sayo_macro: 'claude-opus-5-5', sayo_final: 'claude-fable-5-2', sayo_update: 'claude-opus-5-5', sayo_review: 'claude-fable-5-2',
      week_a: 'claude-opus-5-5', week_b: 'claude-opus-5-5', week_c: 'claude-opus-5-5', week_d: 'claude-fable-5-2', ask: 'claude-sonnet-5-5' },
    thinking: true, cache: true, batch_scheduled: true, auto_sayo: true, auto_weekly: true, monthly_budget_usd: 60, daily_limit: { four: 2, one: 4 },
  };
  let CFG = JSON.parse(JSON.stringify(DEF)), AUTO = null;
  const kstDate = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  async function loadAuto() { try { const r = await fetch('db/api/sayo_auto.json', { cache: 'no-cache' }); AUTO = r.ok ? await r.json() : null; } catch (e) { AUTO = null; } }

  /* ── 키(모두 이 기기 localStorage에만 — 읽기·쓰기 모두 ls가 try/catch) ── */
  const keys = () => ls.get(K_STORE, {});
  const pkey = () => String(keys().pk || '');
  const ready = () => !!pkey();
  const canAsk = () => !!keys().ck;
  const askModel = () => keys().askModel || CFG.models.ask || 'claude-sonnet-5-5';

  /* ── 판정 단추 받는 곳(Picker 서버 — core/runner/picker_api.py가 응답 모양의 정답) ── */
  const DEV = /^(localhost|127\.0\.0\.1)$/.test(location.hostname);
  const SRV = (() => {   // 시험 때만: localhost에서 열고 ?srv= 또는 localStorage 'seoks-picker-srv-dev'가 있으면 그 주소
    if (DEV) { try { const v = new URLSearchParams(location.search).get('srv') || localStorage.getItem('seoks-picker-srv-dev'); if (v) return v.replace(/\/+$/, ''); } catch (e) {} }
    return 'https://picker-api.3-34-169-45.sslip.io';
  })();
  const ON_SEOKS = location.origin === 'https://seoks.app';   // 서버 CORS는 seoks.app만 받는다
  let SRV_LAST = null;
  async function srvHealth() {
    try {
      const c = new AbortController(), t = setTimeout(() => c.abort(), 5000);
      const r = await fetch(SRV + '/health', { cache: 'no-store', signal: c.signal }); clearTimeout(t);
      SRV_LAST = r.ok ? await r.json() : null;
    } catch (e) { SRV_LAST = null; }
    return SRV_LAST;
  }
  async function srv(path, opt = {}) {
    let r;
    try { r = await fetch(SRV + path, { ...opt, cache: 'no-store', headers: { 'X-Picker-Key': pkey(), ...(opt.body ? { 'Content-Type': 'application/json' } : {}) } }); }
    catch (e) { const x = new Error('서버에 닿지 않아요'); x.code = 'network'; throw x; }
    let j = null; try { j = await r.json(); } catch (e) {}
    if (!r.ok) {
      const e = new Error(`서버 ${r.status}`); e.status = r.status; e.code = (j && j.error) || '';
      e.retry = +(r.headers.get('Retry-After') || (j && j.retry_after_s) || 0);
      throw e;
    }
    return j;
  }
  const SRV_WHY = {
    'bad-key': '판정 단추 비밀번호가 틀렸어요',
    'day-limit': '오늘 판정 요청 한도(20건)를 다 썼어요 — 내일 다시',
    'reason-required': '긴급 재판정은 이유를 꼭 적어 주세요',
    'no-server-key': '서버 비밀값이 아직 없어요 — 지휘 본부가 넣는 중',
    'too-many-fails': '비밀번호가 여러 번 틀려 10분 동안 막혔어요 — 설정에서 비밀번호를 확인하고 10분 뒤 다시',
    origin: '이 주소에서는 판정 단추를 쓸 수 없어요 — seoks.app/chart/에서 열어 주세요',
    'bad-ticker': '티커 모양이 맞지 않아요', 'bad-mode': '요청 종류가 맞지 않아요', 'bad-body': '요청 내용이 비었어요', 'bad-json': '요청 내용이 깨졌어요',
    'bad-req': '요청 번호가 맞지 않아요', 'no-such-req': '서버에서 이 요청을 찾지 못했어요 — 다시 눌러 주세요',
    'no-api-key': '서버에 Claude API 키가 아직 없어요 — 지휘 본부가 넣는 중', 'sayo-failed': '판정이 끝나지 못했어요', exception: '서버에서 오류가 났어요',
    stale: '작업이 너무 오래 멈춰 있어 끝냈어요 — 다시 요청해 주세요',
  };
  const srvWhy = (e) => {
    if (e.code === 'network') return '서버에 닿지 않아요' + (ON_SEOKS || DEV ? ' — 잠시 뒤 다시 눌러 주세요' : ' — 판정 단추는 seoks.app/chart/에서 열어야 돼요');
    if (e.code === 'ticker-wait') return `같은 종목은 10분에 한 번 — ${Math.max(1, Math.ceil((e.retry || 60) / 60))}분 뒤 다시`;
    return SRV_WHY[e.code] || (e.status ? `서버가 요청을 받지 않았어요(${e.status})` : e.message);
  };
  const hasKo = (s) => /[가-힣]/.test(s || '');
  function errNote(S) {   // /status 의 error → 한국어 한 줄(서버 note가 한국어면 그것을 쓰고, 아니면 코드별 문구)
    const n = (S.result && S.result.note) || '', head = SRV_WHY[S.error] || '판정이 끝나지 못했어요';
    return (hasKo(n) ? n : head) + (/지난 판정은 그대로/.test(n) ? '' : ' — 지난 판정은 그대로예요.');
  }
  async function readSayo(p) {   // 서버 작업이 저장소에 올린 판정: 저장소 원본(공개 raw — Pages 반영 1~10분을 기다리지 않음) → 안 되면 사이트 파일
    try { const r = await fetch(`https://raw.githubusercontent.com/${REPO}/main/chart/${p}?t=${Date.now()}`, { cache: 'no-store' }); if (r.ok) return await r.json(); } catch (e) {}
    const r = await fetch(p, { cache: 'no-cache' }); if (!r.ok) throw new Error('파일 없음'); return r.json();
  }
  async function loadCfg() { try { const r = await fetch('db/api/config.json', { cache: 'no-cache' }); if (r.ok) mergeCfg(await r.json()); } catch (e) {} }
  function mergeCfg(c) { const o = JSON.parse(JSON.stringify(DEF)); for (const [k, v] of Object.entries(c || {})) { if (v && typeof v === 'object' && !Array.isArray(v) && o[k]) Object.assign(o[k], v); else o[k] = v; } CFG = o; }

  /* ── Claude API(질문하기·연결 확인 — 브라우저에서 바로) ── */
  const CH = () => ({ 'x-api-key': keys().ck, 'anthropic-version': '2023-06-01', 'anthropic-dangerous-direct-browser-access': 'true', 'content-type': 'application/json' });
  async function testClaude(k) {
    const r = await fetch('https://api.anthropic.com/v1/models?limit=1', { headers: { ...CH(), 'x-api-key': k } });
    if (!r.ok) { let m = ''; try { m = (await r.json()).error.message; } catch (e) {} throw new Error(`Claude ${r.status}${m ? ' · ' + m : ''}`); }
  }
  function costOf(model, u, batch) {
    const p = (PM[model] || PM['claude-opus-5-5']).p;
    return ((u.input_tokens || 0) * p.in + (u.output_tokens || 0) * p.out + (u.cache_creation_input_tokens || 0) * p.cw + (u.cache_read_input_tokens || 0) * p.cr) / 1e6 * (batch ? 0.5 : 1);
  }
  function addLocalUse(usd) { const u = ls.get(K_USE, {}); u[month()] = (u[month()] || 0) + usd; ls.set(K_USE, u); }

  /* 예상 비용(가정: 사요 묶음 약 3만 토큰 · 답 7천(생각 포함) / 질문 약 1.5만 · 답 1.5천) — 판정 담당 모델은 저장소 설정을 읽어 계산 */
  function est() {
    const M = CFG.models, c = CFG.cache, P = (id) => (PM[id] || PM['claude-opus-5-5']).p;
    const call = (id, i, o, how) => { const p = P(id); return (i * (how === 'w' ? p.cw : how === 'r' ? p.cr : p.in) + o * p.out) / 1e6; };
    const t = M.sayo_tech;
    const four = call(t, 30e3, 7e3, c ? 'w' : '') + ['sayo_biz', 'sayo_macro'].reduce((s, k) => s + call(M[k], 30e3, 7e3, c && M[k] === t ? 'r' : ''), 0) + call(M.sayo_final, 40e3, 8e3);
    const one = call(M.sayo_update, 32e3, 9e3), rev = call(M.sayo_review, 42e3, 9e3);
    const ask = call(askModel(), 15e3, 1.5e3, c ? 'r' : '');
    return { four, one, rev, ask };
  }

  /* ───────────────── 설정 창 ───────────────── */
  function modal() {
    let ov = $('#api-ov');
    if (ov) return ov;
    ov = document.createElement('div'); ov.id = 'api-ov'; ov.className = 'api-ov'; ov.hidden = true;
    ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', '설정');
    ov.innerHTML = '<div class="api-sheet"><div class="api-bar"><b>설정</b><button type="button" class="co-x" data-api="close" aria-label="닫기">×</button></div><div class="api-body" id="api-body"></div></div>';
    document.body.appendChild(ov);
    return ov;
  }
  async function openSettings(focus, notice) {
    const ov = modal(); ov.hidden = false; document.body.style.overflow = 'hidden';
    const body = $('#api-body'); body.innerHTML = '<p class="hint">불러오는 중…</p>';
    await loadCfg();
    const k = keys(), am = askModel();
    body.innerHTML = `
      <section class="api-sec" id="api-sec-pk"><h3>1. 판정 단추 비밀번호</h3>
        <p class="hint">'다시 판정'·'꼼꼼히'·'긴급 재판정'·'바로 판정하기'를 Picker 서버로 보내는 비밀번호예요. <b>이 기기 브라우저에만</b> 저장되고 저장소·기록에는 남지 않아요. 다른 기기에서는 한 번 더 넣어 주세요.</p>
        <p class="hint">서버 비밀값은 지휘 본부가 넣어요 — 선생님은 받은 비밀번호만 여기에.</p>
        <div class="api-msg" id="api-pkmsg"></div>
        <label class="api-f"><span>판정 단추 비밀번호</span><input type="password" id="api-pk" autocomplete="off" spellcheck="false" placeholder="받은 비밀번호" value="${esc(k.pk || '')}"><button type="button" class="api-eye" data-api="eye" data-for="api-pk">보기</button></label>
        <div class="api-row"><button type="button" class="api-btn" data-api="savepk">저장하고 확인</button></div>
        <p class="hint" id="api-pkstate"></p>
      </section>
      <section class="api-sec" id="api-sec-key"><h3>2. 질문하기 — Claude API 키</h3>
        <p class="hint">종목 화면 아래 '물어보기'에만 써요(판정 단추에는 필요 없어요). 키는 <b>이 기기 브라우저에만</b> 저장되고 공개 저장소·코드에는 남지 않아요.</p>
        <label class="api-f"><span>Claude API 키</span><input type="password" id="api-ck" autocomplete="off" spellcheck="false" placeholder="sk-ant-…" value="${esc(k.ck || '')}"><button type="button" class="api-eye" data-api="eye" data-for="api-ck">보기</button></label>
        <div class="api-row"><button type="button" class="api-btn" data-api="savekeys">확인하고 저장</button><button type="button" class="api-btn sub" data-api="forget">이 기기에서 지우기</button></div>
        <div class="api-msg" id="api-keymsg"></div>
        <label class="api-m"><span><b>질문 답변 모델</b><small>이 기기에서만</small></span><select id="api-askm">${MODELS.map((m) => `<option value="${m.id}"${am === m.id ? ' selected' : ''}>${m.name} · 입력 $${m.p.in}/출력 $${m.p.out}</option>`).join('')}</select></label>
        <label class="api-f sm"><span>질문할 때 앞 대화</span><span class="api-two">최근 <input type="number" min="0" max="20" id="api-hist" value="${k.hist ?? 6}"> 번까지만 함께 보내기</span></label>
        <div class="api-row"><button type="button" class="api-btn sub" data-api="saveask">질문 설정 저장</button><span class="api-msg" id="api-askmsg"></span></div>
      </section>
      <section class="api-sec"><h3>3. 이번 달 사용액</h3><div id="api-use"><p class="hint">불러오는 중…</p></div></section>`;
    renderUse(); pkState();
    if (notice) msg('api-pkmsg', notice, true);
    const f = focus === 'key' ? $('#api-ck') : focus === 'pk' || notice ? $('#api-pk') : null;
    if (f) f.focus();
  }
  async function pkState() {
    const m = $('#api-pkstate'); if (!m) return;
    const set = (t, bad) => { m.textContent = t; m.classList.toggle('bad', !!bad); };
    if (!pkey()) return set('비밀번호 없음 — 판정 단추를 누르면 이 칸부터 채워 달라고 안내해요.');
    set('서버 확인하는 중…');
    const H = await srvHealth();
    if (!H) return set(srvWhy({ code: 'network' }) + ' (비밀번호는 저장해 두었어요)', true);
    if (!H.key_set) return set(SRV_WHY['no-server-key'], true);
    try { await srv('/status?req=000000'); }   // 없는 요청 번호 — 비밀번호가 맞으면 404(no-such-req)
    catch (e) { if (e.code !== 'no-such-req') return set(srvWhy(e), true); }
    set(`준비됨 ✓ — 판정 단추를 서버로 보내요(오늘 ${H.today ?? 0}/${H.limit_day ?? 20}건).`);
  }
  async function renderUse() {   // 비용 기록은 공개 저장소 폴더 목록(토큰 없이)
    const box = $('#api-use'); if (!box) return;
    const m = month(); let runs = [], err = '';
    try {
      const r = await fetch(`https://api.github.com/repos/${REPO}/contents/chart/db/api/runs/${m}?ref=main`, { cache: 'no-store', headers: { Accept: 'application/vnd.github+json' } });
      if (r.ok) runs = ((await r.json()) || []).map((f) => f.name); else if (r.status !== 404) err = `기록 목록을 지금 못 읽었어요(${r.status})`;
    } catch (e) { err = '기록 목록을 지금 못 읽었어요'; }
    const P = runs.map((n) => { const x = n.match(/^(\d{2})(\d{2})(\d{2})\d{2}-(.+?)-(.+)-(\d+\.\d+)\.json$/); return x ? { d: `${x[1]}일 ${x[2]}:${x[3]}`, job: x[4], t: x[5], usd: +x[6] } : null; }).filter(Boolean);
    const srvUsd = P.reduce((s, x) => s + x.usd, 0), loc = ls.get(K_USE, {})[m] || 0, lim = +CFG.monthly_budget_usd || 0;
    const JOB = { sayo: '바로 판정', 'sayo-auto': '아침 자동 갱신', 'sayo-weekend': '주말 갱신', weekly: '주간 판정' };
    box.innerHTML = `<p class="api-big">${m.replace('-', '년 ')}월 약 <b>${money(srvUsd + loc)}</b>${lim ? ` <span class="hint">/ 한도 $${lim}</span>` : ''}</p>
      ${lim ? `<div class="api-bar2"><i style="width:${Math.min(100, ((srvUsd + loc) / lim) * 100).toFixed(1)}%"></i></div>` : ''}
      <p class="hint">판정·예약 ${money(srvUsd)}(저장소 기록) + 이 기기 질문하기 ${money(loc)}. 토큰 수로 계산한 추정이라 실제 청구는 <a href="https://console.anthropic.com/usage" target="_blank" rel="noopener">Claude 콘솔</a>이 정확해요.${err ? ` (${esc(err)})` : ''}</p>
      ${P.length ? `<ul class="api-runs">${P.slice(-8).reverse().map((x) => `<li><span>${esc(x.d)}</span> ${esc(JOB[x.job] || x.job)} ${esc(x.t)} <b>${money(x.usd)}</b></li>`).join('')}</ul>` : ''}`;
  }
  function closeSettings() { const ov = $('#api-ov'); if (ov) ov.hidden = true; document.body.style.overflow = ''; window.PICKER && window.PICKER.rerender(); }
  function msg(id, t, bad) { const m = $('#' + id); if (m) { m.textContent = t; m.classList.toggle('bad', !!bad); } }

  let BUSY = false;
  async function onApi(a, el) {
    if (a === 'open') return openSettings(el.dataset.focus);
    if (a === 'close') return closeSettings();
    if (a === 'eye') { const i = $('#' + el.dataset.for); i.type = i.type === 'password' ? 'text' : 'password'; el.textContent = i.type === 'password' ? '보기' : '숨기기'; return; }
    if (a === 'forget') { const k = keys(); delete k.ck; ls.set(K_STORE, k); $('#api-ck').value = ''; msg('api-keymsg', '이 기기에서 Claude 키를 지웠어요.'); return; }
    if (a === 'savepk') {
      const k = keys(), v = ($('#api-pk').value || '').trim();
      if (v) k.pk = v; else delete k.pk; ls.set(K_STORE, k);
      msg('api-pkmsg', v ? '이 기기에 저장했어요.' : '이 기기에서 비밀번호를 지웠어요.'); pkState(); return;
    }
    if (a === 'saveask') {
      const k = keys(); k.askModel = $('#api-askm').value; k.hist = Math.max(0, Math.min(20, +$('#api-hist').value || 0)); ls.set(K_STORE, k);
      msg('api-askmsg', '이 기기에 저장했어요 ✓'); return;
    }
    if (a === 'savekeys') {
      if (BUSY) return; BUSY = true; el.disabled = true;
      try {
        const ck = $('#api-ck').value.trim();
        if (!ck) { msg('api-keymsg', 'Claude API 키를 넣어 주세요.', true); return; }
        if (/[^\x21-\x7e]/.test(ck)) { msg('api-keymsg', '키에 한글·공백 같은 글자가 섞였어요. 복사한 키만 그대로 붙여 넣어 주세요.', true); return; }
        msg('api-keymsg', '확인하는 중…');
        try { await testClaude(ck); } catch (e) { msg('api-keymsg', 'Claude 키 확인 실패: ' + e.message, true); return; }
        const k = keys(); k.ck = ck; ls.set(K_STORE, k);
        msg('api-keymsg', 'Claude 키 확인 ✓ — 이 기기에 저장했어요.');
      } finally { BUSY = false; el.disabled = false; }
    }
  }

  /* ───────────────── 판정 단추(서버 받는 곳) ───────────────── */
  const runs = () => ls.get(K_RUNS, {});
  const setRun = (tk, v) => { const r = runs(); if (v) r[tk] = v; else delete r[tk]; ls.set(K_RUNS, r); };
  const MODE_TXT = { auto: '바뀐 것만 갱신(한 명 + 검토, 큰 일이면 네 명)', panel4: '꼼꼼히 — 네 명', full: '처음부터 — 네 명', first: '처음 판정 — 네 명', urgent: '긴급 재판정 — 심사 통과면 바로 반영' };
  const MODE_SRV = { auto: '다시', first: '바로', panel4: '꼼꼼히', urgent: '긴급', full: '처음부터' };
  const POLL_MS = 4000, POLL_MAX = 20 * 60e3, LIVE = ['start', 'queued', 'running'];
  /* 긴급 재판정(선생님 결정 2026-11-28, core/REMODEL.md 7절): 이유 한 줄 → 코드 1차(실적·인수·±7%·공시) + 한 명 2차 심사 → 통과면 즉시, 거절이면 정시 */
  const urgBox = (tk) => `<details class="api-urg"><summary>급한 사건이면 — 긴급 재판정 요청</summary>
      <div class="api-urg-b"><input type="text" class="urg-why" data-tk="${esc(tk)}" maxlength="120" placeholder="이유 한 줄(예: 실적 발표 뒤 −9%, 인수 발표)">
      <button type="button" class="sy-req-btn sub" data-sayo-urgent="${esc(tk)}">긴급 재판정 요청</button></div>
      <p class="hint">코드가 지난 판정 뒤 실적·인수 같은 큰 사건, ±7% 급등락, 주요 공시가 있었는지 먼저 보고, 이어서 한 명이 '원판정을 뒤집을 새 근거인가'를 심사해요. 통과하면 바로 화면 판정이 바뀌고, 거절되면 이유를 남기고 다음 정시(화~토 06:35)에 반영해요. 같은 종목은 하루 한 번.</p></details>`;
  function sayoBox(tk, again, need) {
    const R = runs()[tk];
    if (R) return `<div class="api-run" id="api-run" data-tk="${esc(tk)}">${progressHtml(R)}</div>`;
    const e = est();
    const nopk = ready() ? '' : `<p class="hint">판정 단추 비밀번호가 아직 이 기기에 없어요 — 단추를 누르면 설정 창에서 넣을 수 있어요.</p>`;
    if (again) {   // 선생님 결정 11/29: '다시 판정'·'꼼꼼히' 단추 없앰 — 정기 판정(매일 아침 표시 → 자동 갱신)이 다시 보고, 급한 사건만 긴급 요청
      const au = AUTO && AUTO.date === kstDate() && AUTO.status === 'running' && (AUTO.tickers || []).includes(tk);
      const when = need && need.when;
      const head = au ? '<b>아침 자동 갱신이 지금 다시 판정하는 중이에요.</b> 끝나면 이 탭에 새 판정이 떠요.'
        : need && need.need ? `<b>다시 볼 이유가 생겼어요</b> — ${need.why.map(esc).join(' · ')}. ${esc(when || '정기 자동 갱신')}이 다시 판정해요.`
        : '<b>지금 판정이 최신이에요.</b> 실적·큰 기사·새 분기 보고서·손절선 이탈 같은 일이 생기면 매일 아침 코드가 찾아 정기 자동 갱신이 다시 판정해요. 가격만 움직이는 건 위 \'지금 가격 기준 판정\'이 바로 맞춰 줘요.';
      return `<div class="api-go api-auto"><p class="api-why">${head}</p>${urgBox(tk)}${nopk}</div>`;
    }
    return `<div class="api-go">
      <button type="button" class="sy-req-btn" data-sayo-go="first" data-tk="${esc(tk)}">바로 판정하기</button>
      <p class="hint">기술·기업·시장 담당 셋 + 자산관리사(약 ${money(e.four)}, 5~10분). 결과는 이 탭에 바로 떠요. 그 뒤 다시 판정은 정기 판정이 알아서 해요. 요청은 Picker 서버가 받아요(하루 20건, 같은 종목은 10분에 한 번).</p>${nopk}</div>`;
  }
  function progressHtml(R) {
    const el = Math.max(0, Math.round((Date.now() - R.started) / 1000)), mm = Math.floor(el / 60), ss = el % 60;
    const fail = R.state === 'failure', done = R.state === 'done', stall = R.state === 'stalled';
    const head = fail ? (R.req ? '판정이 끝나지 못했어요' : '요청을 보내지 못했어요') : done ? '새 판정이 올라왔어요' : stall ? '아직 끝났다는 소식이 없어요' : '판정하는 중';
    const line = fail || done || stall ? '' : R.state === 'queued' ? `Picker 서버 줄에서 기다리는 중${R.pos ? `(${R.pos}번째)` : ''} — 보통 1분 안에 시작해요(화~토 04:20~08:45엔 아침 발행이 끝난 뒤)`
      : R.state === 'running' ? 'Picker 서버가 판정하는 중이에요(몇 분)…' : 'Picker 서버에 보내는 중…';
    return `<div class="api-prog${fail ? ' bad' : ''}"><div class="api-prog-h"><b>${head}</b><span class="hint">${esc(MODE_TXT[R.mode] || '')} · ${mm}분 ${String(ss).padStart(2, '0')}초</span></div>
      ${line ? `<p class="hint">${esc(line)}</p>` : ''}
      ${R.note ? `<p class="hint">${esc(R.note)}</p>` : ''}
      <div class="api-row">${R.fix === 'pk' ? `<button type="button" class="api-btn" data-api="open" data-focus="pk">설정 열기</button>` : ''}${stall ? `<button type="button" class="api-btn" data-api-recheck="${esc(R.tk)}">다시 확인</button>` : ''}${fail || done || stall ? `<button type="button" class="api-btn sub" data-api-clear="${esc(R.tk)}">닫기</button>` : ''}</div></div>`;
  }
  function paint(tk) { const box = $('#api-run'); if (box && box.dataset.tk === tk && runs()[tk]) box.innerHTML = progressHtml(runs()[tk]); }
  const rerender = () => window.PICKER && window.PICKER.rerender();
  const POLL = {};
  async function go(tk, mode, reason) {
    if (!pkey()) { await openSettings('pk', '판정 단추를 쓰려면 지휘 본부에서 받은 판정 단추 비밀번호를 여기에 한 번 넣어 주세요.'); return; }
    const old = runs()[tk]; if (old && LIVE.includes(old.state)) return;   // 이미 보낸 요청이 진행 중
    const R = { tk, mode, started: Date.now(), state: 'start' };
    setRun(tk, R); rerender();
    try {
      const j = await srv('/sayo', { method: 'POST', body: JSON.stringify({ ticker: tk, mode: MODE_SRV[mode] || '다시', reason: (reason || '').slice(0, 120) }) });
      R.req = j.req; R.state = 'queued'; R.pos = j.position; R.from = Date.now();
    } catch (e) {
      R.state = 'failure'; R.note = srvWhy(e); if (e.code === 'bad-key' || e.code === 'too-many-fails') R.fix = 'pk';
      setRun(tk, R); paint(tk); return;
    }
    setRun(tk, R); paint(tk); poll(tk);
  }
  async function finish(tk, R, res) {   // done → 서버 작업이 올린 판정 기록을 다시 읽어 그린다(저장소 반영이 늦으면 몇 번 더)
    let sy = null, fl = null, pd = null, fresh = false;
    for (let i = 0; i < 4 && !fresh; i++) {
      if (i) await sleep(5000);
      [sy, fl, pd] = await Promise.all([readSayo(`data/sayo/${tk}.json`).catch(() => null), readSayo('data/sayo/flags.json').catch(() => null), res.pending ? readSayo(`data/sayo/pending/${tk}.json`).catch(() => null) : null]);
      const H0 = (sy && sy.history && sy.history[0]) || {}, latest = [H0.made || '', (pd && pd.rec && pd.rec.made) || ''].sort().pop();
      fresh = !!sy && (!res.made || latest >= res.made);
    }
    R.state = 'done';
    R.note = `${res.date || ''} ${res.verdict || ''} — ${res.headline || ''}${res.pending ? ' (화면 반영은 다음 정시 06:35)' : res.urgent ? ' (긴급 — 바로 반영)' : ''}${res.pushed === false ? ' · 저장소 올리기가 늦어져 화면 기록은 다음 자동 올리기 뒤에 떠요' : ''}`.trim();
    if (fresh && window.PICKER) { setRun(tk, null); window.PICKER.setSayo(tk, sy, fl, R, pd && pd.rec && res.pending ? pd : null); return; }
    R.note += ' · 새 기록이 저장소에 올라가는 중이에요 — 몇 분 뒤 화면을 다시 열면 떠요.';
    setRun(tk, R); paint(tk);
  }
  async function poll(tk) {
    if (POLL[tk]) return; POLL[tk] = true;
    try {
      for (;;) {
        let R = runs()[tk]; if (!R || !R.req || !LIVE.includes(R.state)) break;
        if (Date.now() - (R.from || R.started) > POLL_MAX) {
          R.state = 'stalled'; R.note = '20분이 지나도 끝났다는 소식이 없어요 — 서버는 계속 판정하고 있을 수 있어요. 조금 뒤 \'다시 확인\'을 눌러 주세요.';
          setRun(tk, R); paint(tk); break;
        }
        let S = null, err = null;
        try { S = await srv(`/status?req=${encodeURIComponent(R.req)}`); } catch (e) { err = e; }
        R = runs()[tk]; if (!R || !LIVE.includes(R.state)) break;   // 그새 닫았으면 그만
        if (S && S.state === 'done') { await finish(tk, R, S.result || {}); return; }
        if (S && S.state === 'error') { R.state = 'failure'; R.note = errNote(S); }
        else if (S) { R.state = S.state === 'running' ? 'running' : 'queued'; R.pos = S.position; R.note = ''; }
        else if (['bad-key', 'too-many-fails', 'no-server-key', 'no-such-req', 'origin', 'bad-req'].includes(err.code)) {
          R.state = 'failure'; R.note = '진행을 확인하지 못했어요: ' + srvWhy(err); if (err.code === 'bad-key' || err.code === 'too-many-fails') R.fix = 'pk';
        } else R.note = srvWhy(err) + ' — 몇 초 뒤 다시 확인해요';
        setRun(tk, R); paint(tk);
        if (R.state === 'failure') break;
        await sleep(POLL_MS);
      }
    } finally { POLL[tk] = false; }
  }
  function recheck(tk) { const R = runs()[tk]; if (!R || !R.req) return; R.state = 'queued'; R.from = Date.now(); R.note = ''; setRun(tk, R); paint(tk); poll(tk); }
  function resume(tk) {   // 화면을 닫았다 다시 열어도 진행 중 요청을 이어 본다
    const R = runs()[tk]; if (!R || !LIVE.includes(R.state)) return;
    if (!R.req) { if (Date.now() - R.started > 120e3) { setRun(tk, null); rerender(); } return; }   // 보내는 중에 닫힘 — 받았는지 모름
    if (Date.now() - R.started > 6 * 3600e3) { setRun(tk, null); rerender(); return; }
    poll(tk);
  }

  /* ───────────────── 질문하기 ───────────────── */
  const ASK = { tk: null, busy: false, ctrl: null };
  const askLog = (tk) => (ls.get(K_ASK, {})[tk] || []);
  const setAskLog = (tk, L) => { const a = ls.get(K_ASK, {}); a[tk] = L.slice(-30); const ks = Object.keys(a); if (ks.length > 40) delete a[ks[0]]; ls.set(K_ASK, a); };
  function ctxOf(d, P) {
    const c = d.chart || {}, n = (c.t || []).length;
    const last = Array.from({ length: Math.min(20, n) }, (_, i) => n - Math.min(20, n) + i).map((i) => [c.t[i], c.o[i], c.h[i], c.l[i], c.c[i], c.v[i]]);
    const { chart, ...rest } = d;
    const H = P.sy && P.sy.history && P.sy.history[0];
    const sy = H ? (({ snap, panel, ...h }) => ({ ...h, '담당 의견 한 줄': (panel || []).map((o) => `${o.role}: ${o.verdict} — ${o.oneline}`) }))(H) : '아직 판정 없음';
    return { '종목 분석(Seok\'s Picker, 차트만 — 코드 계산)': rest, '최근 20거래일 [날짜,시가,고가,저가,종가,거래량]': last, '지금 가격(15~30분 지연)': P.live || null,
      '사요? 마요? 최신 판정': sy, '재평가 표시': P.flag || null, '시장(시총 상위 100 보드)': P.market || null, '오늘(한국 시각)': new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 16).replace('T', ' ') };
  }
  const SYS = '너는 Seok\'s Picker 앱 안에서 선생님 한 사람의 질문에 답하는 도우미다. 아래 붙인 이 종목 자료(차트 분석·사요? 마요? 판정·지금 가격)만 근거로 쉬운 한국어 해요체로 답한다. '
    + '숫자는 자료에 있는 것만 쓰고, 계산하면 식을 짧게 밝힌다. 자료에 없는 사실(뉴스·실적 등)은 지어내지 말고 "이 앱 자료에는 없어요"라고 말한다. 결론부터 2~6문장, 필요하면 짧은 목록. '
    + '판정을 바꿔야 할 것 같으면 그렇게 말하되 최종 판정은 \'바로 다시 판정\'에서 정식으로 다시 받으라고 안내한다. 매수·매도를 대신 결정해 주지 않고 판단을 돕는다. 마이너스는 −를 쓴다. 영어 단어는 쓰지 않는다.';
  const QUICK = ['왜 이 손절가예요?', '지금 1차 매수해도 될까요?', '가장 큰 위험은 뭐예요?', '실적 전에 사도 돼요?'];
  function mdLite(t) {
    const L = esc(t).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').split(/\n/);
    let h = '', inList = false;
    for (const x of L) {
      const m = x.match(/^\s*(?:[-•*]|\d+[.)])\s+(.*)$/);
      if (m) { if (!inList) { h += '<ul>'; inList = true; } h += `<li>${m[1]}</li>`; continue; }
      if (inList) { h += '</ul>'; inList = false; }
      if (x.trim()) h += `<p>${x.replace(/^#+\s*/, '')}</p>`;
    }
    return h + (inList ? '</ul>' : '');
  }
  function askHtml(tk) {
    const L = askLog(tk);
    if (!canAsk()) return `<div class="card ask-card"><h3>이 종목에 물어보기</h3><p class="hint">설정에서 Claude API 키를 넣으면 이 종목 자료(차트 분석·사요? 마요? 판정·지금 가격)를 붙여 바로 물어볼 수 있어요.</p><button type="button" class="api-btn sub" data-api="open" data-focus="key">설정 열기</button></div>`;
    return `<div class="card ask-card"><div class="ask-h"><h3>${esc(tk)}에 물어보기</h3>${L.length ? `<button type="button" class="ask-clear" data-ask-clear="${esc(tk)}">대화 지우기</button>` : ''}</div>
      <div class="ask-log" id="ask-log">${L.map((m) => `<div class="ask-m ${m.role}">${m.role === 'user' ? esc(m.content) : mdLite(m.content)}${m.usd ? `<span class="ask-usd">${money(m.usd)}</span>` : ''}</div>`).join('')}</div>
      ${L.length ? '' : `<div class="ask-quick">${QUICK.map((q) => `<button type="button" data-ask-q="${esc(q)}">${esc(q)}</button>`).join('')}</div>`}
      <form class="ask-f" id="ask-f"><textarea id="ask-in" rows="2" placeholder="예: 46달러까지 안 내려오면 어떻게 해요?"></textarea><button type="submit" id="ask-send">묻기</button></form>
      <p class="hint">이 앱 자료만 보고 답해요(뉴스 검색 없음). 이 기기에 대화가 남아요. 질문 한 번 약 ${money(est().ask)}.</p></div>`;
  }
  function askRender() {
    const box = $('#ask-card'); if (!box) return;
    const P = window.PICKER && window.PICKER.state(); const d = P && P.cur;
    if (!d) { box.innerHTML = ''; return; }
    if (ASK.busy && ASK.tk === d.ticker) return;
    ASK.tk = d.ticker; box.innerHTML = askHtml(d.ticker);
    const lg = $('#ask-log'); if (lg) lg.scrollTop = lg.scrollHeight;
  }
  async function ask(q) {
    const P = window.PICKER && window.PICKER.state(); const d = P && P.cur;
    if (!d || !q.trim() || ASK.busy) return;
    const tk = d.ticker, model = askModel(), nh = keys().hist ?? 6;
    const L = askLog(tk); L.push({ role: 'user', content: q.trim() }); setAskLog(tk, L);
    ASK.busy = true; ASK.tk = tk; $('#ask-card').innerHTML = askHtml(tk);
    const lg = $('#ask-log'), out = document.createElement('div'); out.className = 'ask-m assistant on'; out.innerHTML = '<p class="hint">생각하는 중…</p>'; lg.appendChild(out); lg.scrollTop = lg.scrollHeight;
    $('#ask-send').disabled = true;
    const hist = L.slice(-(nh * 2 + 1)).map((m) => ({ role: m.role, content: m.content }));
    while (hist.length && hist[0].role !== 'user') hist.shift();
    const ctx = JSON.stringify(ctxOf(d, P));
    const sys = [{ type: 'text', text: SYS }, { type: 'text', text: '이 종목 자료:\n' + ctx, ...(CFG.cache !== false ? { cache_control: { type: 'ephemeral' } } : {}) }];
    let text = '', usage = {};
    try {
      ASK.ctrl = new AbortController();
      const r = await fetch('https://api.anthropic.com/v1/messages', { method: 'POST', headers: CH(), signal: ASK.ctrl.signal,
        body: JSON.stringify({ model, max_tokens: 2000, stream: true, system: sys, messages: hist }) });
      if (!r.ok) { let m = ''; try { m = (await r.json()).error.message; } catch (e) {} throw new Error(`${r.status}${m ? ' · ' + m : ''}`); }
      const rd = r.body.getReader(), dec = new TextDecoder(); let buf = '';
      for (;;) {
        const { value, done } = await rd.read(); if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split('\n'); buf = parts.pop();
        for (const ln of parts) {
          if (!ln.startsWith('data:')) continue;
          let ev; try { ev = JSON.parse(ln.slice(5)); } catch (e) { continue; }
          if (ev.type === 'message_start') Object.assign(usage, (ev.message || {}).usage || {});
          else if (ev.type === 'content_block_delta' && ev.delta && ev.delta.type === 'text_delta') { text += ev.delta.text; out.innerHTML = mdLite(text); lg.scrollTop = lg.scrollHeight; }
          else if (ev.type === 'message_delta') Object.assign(usage, ev.usage || {});
          else if (ev.type === 'error') throw new Error((ev.error || {}).message || '스트림 오류');
        }
      }
      const usd = costOf(model, usage); addLocalUse(usd); seoksUsage('picker', 'ask', model, usage);
      L.push({ role: 'assistant', content: text || '(빈 답)', usd }); setAskLog(tk, L);
    } catch (e) {
      L.pop(); setAskLog(tk, L);
      out.innerHTML = `<p class="bad">답을 받지 못했어요: ${esc(e.message)}${/401/.test(e.message) ? ' — 설정에서 키를 다시 확인해 주세요.' : ''}</p>`;
      ASK.busy = false; $('#ask-send').disabled = false; $('#ask-in').value = q; return;
    }
    ASK.busy = false; askRender();
  }


  /* ── 이벤트 ── */
  document.addEventListener('click', (e) => {
    const a = e.target.closest('[data-api]'); if (a) { e.preventDefault(); onApi(a.dataset.api, a); return; }
    if (e.target.id === 'api-ov') { closeSettings(); return; }
    const g = e.target.closest('[data-sayo-go]'); if (g) { go(g.dataset.tk, g.dataset.sayoGo); return; }
    const u = e.target.closest('[data-sayo-urgent]');
    if (u) {
      const tk = u.dataset.sayoUrgent, inp = u.parentElement.querySelector('.urg-why'), why = (inp && inp.value || '').trim();
      if (!why) { if (inp) { inp.classList.add('need'); inp.placeholder = '긴급 재판정은 이유를 꼭 적어 주세요'; inp.focus(); } return; }
      go(tk, 'urgent', why); return;
    }
    const rc = e.target.closest('[data-api-recheck]'); if (rc) { recheck(rc.dataset.apiRecheck); return; }
    const cl = e.target.closest('[data-api-clear]'); if (cl) { setRun(cl.dataset.apiClear, null); rerender(); return; }
    const q = e.target.closest('[data-ask-q]'); if (q) { ask(q.dataset.askQ); return; }
    const ac = e.target.closest('[data-ask-clear]'); if (ac) { setAskLog(ac.dataset.askClear, []); askRender(); }
  });
  document.addEventListener('submit', (e) => { if (e.target.id === 'ask-f') { e.preventDefault(); const t = $('#ask-in'); const v = t.value; t.value = ''; ask(v); } });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && $('#api-ov') && !$('#api-ov').hidden) { e.stopImmediatePropagation(); closeSettings(); }
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.target.id === 'ask-in') { e.preventDefault(); $('#ask-f').requestSubmit(); }
  }, true);

  loadCfg(); loadAuto(); setInterval(loadAuto, 300000);
  window.PickerAPI = { ready, canAsk, sayoBox, resume, askRender, openSettings };
})();

// 질문하기 사용량 한 줄(숫자만, 질문·답 내용 없음) → 서버 /usage. seoks.app에서만. 실패해도 화면은 그대로(주문 O-hq-질문사용량 12/1)
function seoksUsage(app, feature, model, u) {
  try {
    if (location.hostname !== 'seoks.app' || !u) return;
    const P = { 'claude-fable-5-2': [10, 50, 12.5, 1], 'claude-opus-5-5': [4, 20, 5, 0.2], 'claude-sonnet-5-5': [2, 10, 2.5, 0.1], 'claude-haiku-5-5': [0.1, 0.5, 0.125, 0.01] };
    const p = P[model] || P['claude-opus-5-5'];
    const i = u.input_tokens || 0, o = u.output_tokens || 0, cw = u.cache_creation_input_tokens || 0, cr = u.cache_read_input_tokens || 0;
    const usd = (i * p[0] + o * p[1] + cw * p[2] + cr * p[3]) / 1e6;
    fetch('https://picker-api.3-34-169-45.sslip.io/usage', { method: 'POST', mode: 'no-cors', keepalive: true, headers: { 'Content-Type': 'text/plain' },
      body: JSON.stringify({ app, feature, model: String(model || '').slice(0, 40), in: i, out: o, cache_write: cw, cache_read: cr, usd: +usd.toFixed(6) }) }).catch(() => {});
  } catch (e) { /* 기록 실패는 무시 */ }
}
