/* Seok's Picker — Claude API 연결(선생님 지시 2026-11-27)
   ① 설정 창: Claude API 키·GitHub 토큰(이 기기 브라우저에만 저장), 담당별 모델, 비용 줄이기, 예약 작업, 이번 달 사용액
   ② 사요? 마요? '바로 다시 판정': GitHub Actions chart-api를 켜고(키는 저장소 비밀값) 진행을 보여 준 뒤 새 판정을 바로 띄움
   ③ 질문하기: 이 종목 자료를 붙여 Claude에 바로 묻기(브라우저 → Claude API, 키는 이 기기에만)
   공개 저장소다 — 키는 코드·파일 어디에도 쓰지 않는다. app.js가 window.PICKER로 화면 함수를 넘겨준다. */
(() => {
  'use strict';
  const REPO = 'hangseokemail-spec/hangseokemail-spec.github.io';
  const WF = 'chart-api.yml';
  const K_STORE = 'seoks-picker-api-v1', K_RUNS = 'seoks-picker-api-runs-v1', K_ASK = 'seoks-picker-ask-v1', K_USE = 'seoks-picker-ask-usd-v1';
  const MINUS = '−';
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = (s, r = document) => r.querySelector(s);
  const ls = { get(k, d) { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} } };
  const money = (x) => '$' + (x < 0.1 ? x.toFixed(3) : x.toFixed(2));
  const month = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 7);

  /* 모델과 값(백만 토큰당 달러, 2026-11 공식 가격 — 페이블은 5.1 공개 가격, 실제 청구는 콘솔이 정확). 배치는 절반 */
  const MODELS = [
    { id: 'claude-fable-5-2', name: '페이블 5.2', note: '가장 깊게 — 비쌈', p: { in: 10, out: 50, cw: 12.5, cr: 1 } },
    { id: 'claude-opus-5-5', name: '오퍼스 5.5', note: '깊게 — 지금 기본', p: { in: 4, out: 20, cw: 5, cr: 0.2 } },
    { id: 'claude-sonnet-5-5', name: '소네트 5.5', note: '빠르고 오퍼스의 절반 값', p: { in: 2, out: 10, cw: 2.5, cr: 0.1 } },
    { id: 'claude-haiku-5-5', name: '하이쿠 5.5', note: '가장 싸고 빠름 — 판정엔 비추천', p: { in: 0.1, out: 0.5, cw: 0.125, cr: 0.01 } },
  ];
  const PM = Object.fromEntries(MODELS.map((m) => [m.id, m]));
  const ROLES = [
    ['사요? 마요?', [
      ['sayo_tech', '기술 담당', '지금 가격이 살 자리인가'], ['sayo_biz', '기업 담당', '이 값에 살 만한 회사인가'], ['sayo_macro', '시장 담당', '지금 시장에서 사도 되나 · 반대 근거'],
      ['sayo_final', '자산관리사', '네 명 판정의 최종 결론'], ['sayo_update', '갱신 담당', '바뀐 것만 보는 한 명 갱신'], ['sayo_review', '검토자', '품질 점검이 기준 미달일 때만 붙음']]],
    ['주간 판정(토요일)', [
      ['week_a', '판정자 A', '추세·국면'], ['week_b', '판정자 B', '패턴·매매 가격'], ['week_c', '판정자 C', '위험·반대 근거'], ['week_d', '의견 종합(D)', '갈린 종목만, 최대 12종목']]],
    ['질문하기', [['ask', '질문 답변', '종목 화면 아래 질문 창']]],
  ];
  const DEF = {
    models: { sayo_tech: 'claude-opus-5-5', sayo_biz: 'claude-opus-5-5', sayo_macro: 'claude-opus-5-5', sayo_final: 'claude-fable-5-2', sayo_update: 'claude-opus-5-5', sayo_review: 'claude-fable-5-2',
      week_a: 'claude-opus-5-5', week_b: 'claude-opus-5-5', week_c: 'claude-opus-5-5', week_d: 'claude-fable-5-2', ask: 'claude-sonnet-5-5' },
    thinking: true, cache: true, batch_scheduled: true, auto_sayo: true, auto_weekly: true, monthly_budget_usd: 60, daily_limit: { four: 1, one: 4 },
  };
  let CFG = JSON.parse(JSON.stringify(DEF)), CFG_SHA = null, AUTO = null;
  const kstDate = () => new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 10);
  async function loadAuto() { try { const r = await fetch('db/api/sayo_auto.json', { cache: 'no-cache' }); AUTO = r.ok ? await r.json() : null; } catch (e) { AUTO = null; } }

  /* ── 키 ── */
  const keys = () => ls.get(K_STORE, {});
  const ready = () => { const k = keys(); return !!(k.ck && k.gt); };
  const canAsk = () => !!keys().ck;

  /* ── GitHub API(이 저장소만) ── */
  async function gh(path, opt = {}) {
    const k = keys();
    if (!k.gt) throw new Error('GitHub 토큰이 없어요');
    const r = await fetch(`https://api.github.com/repos/${REPO}${path}`, { ...opt, cache: 'no-store',
      headers: { Accept: opt.raw ? 'application/vnd.github.raw+json' : 'application/vnd.github+json', Authorization: `Bearer ${k.gt}`, 'X-GitHub-Api-Version': '2022-11-28', ...(opt.body ? { 'Content-Type': 'application/json' } : {}) } });
    if (!r.ok) { let m = ''; try { m = (await r.json()).message; } catch (e) {} throw new Error(`GitHub ${r.status}${m ? ' · ' + m : ''}`); }
    const t = await r.text();
    if (opt.raw) return t;
    return t ? JSON.parse(t) : null;   // 204·201(빈 몸) 포함
  }
  const b64 = (s) => { const b = new TextEncoder().encode(s); let x = ''; for (let i = 0; i < b.length; i += 0x8000) x += String.fromCharCode.apply(null, b.subarray(i, i + 0x8000)); return btoa(x); };
  async function readFile(p) { return JSON.parse(await gh(`/contents/${p}?ref=main`, { raw: true })); }
  async function loadCfg() {
    try { const r = await fetch('db/api/config.json', { cache: 'no-cache' }); if (r.ok) mergeCfg(await r.json()); } catch (e) {}
    if (keys().gt) { try { const m = await gh('/contents/chart/db/api/config.json?ref=main'); CFG_SHA = m.sha; mergeCfg(JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(m.content.replace(/\n/g, '')), (c) => c.charCodeAt(0))))); } catch (e) {} }
  }
  function mergeCfg(c) { const o = JSON.parse(JSON.stringify(DEF)); for (const [k, v] of Object.entries(c || {})) { if (v && typeof v === 'object' && !Array.isArray(v) && o[k]) Object.assign(o[k], v); else o[k] = v; } CFG = o; }
  async function saveCfg() {
    if (!CFG_SHA) { try { CFG_SHA = (await gh('/contents/chart/db/api/config.json?ref=main')).sha; } catch (e) {} }
    const body = { ...CFG, updated: new Date(Date.now() + 9 * 3600e3).toISOString().slice(0, 16).replace('T', ' ') + ' KST (설정 창)' };
    const r = await gh('/contents/chart/db/api/config.json', { method: 'PUT', body: JSON.stringify({ message: 'Picker: API 설정 바꿈(설정 창)', content: b64(JSON.stringify(body, null, 1) + '\n'), sha: CFG_SHA || undefined, branch: 'main' }) });
    CFG_SHA = r.content.sha;
  }
  function loadScript(src) { return new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => no(new Error('스크립트를 못 불러옴')); document.head.appendChild(s); }); }
  async function putSecret(val) {   // 저장소 비밀값: 깃허브 공개키로 봉인(sealed box)해서 보냄 — 깃허브만 풀 수 있음
    if (!self.sealbox) await loadScript('vendor/sealbox.js?v=1');
    const pk = await gh('/actions/secrets/public-key');
    const c = self.sealbox(new TextEncoder().encode(val), Uint8Array.from(atob(pk.key), (x) => x.charCodeAt(0)));
    let s = ''; c.forEach((x) => (s += String.fromCharCode(x)));
    await gh('/actions/secrets/ANTHROPIC_API_KEY', { method: 'PUT', body: JSON.stringify({ encrypted_value: btoa(s), key_id: pk.key_id }) });
  }
  async function secretInfo() { try { return await gh('/actions/secrets/ANTHROPIC_API_KEY'); } catch (e) { return null; } }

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

  /* 예상 비용(가정: 사요 묶음 약 3만 토큰 · 답 7천(생각 포함) / 주간 묶음 약 5.5만 · 답 2.8만) */
  function est() {
    const M = CFG.models, c = CFG.cache, P = (id) => (PM[id] || PM['claude-opus-5-5']).p;
    const call = (id, i, o, how) => { const p = P(id); return (i * (how === 'w' ? p.cw : how === 'r' ? p.cr : p.in) + o * p.out) / 1e6; };
    const t = M.sayo_tech;
    const four = call(t, 30e3, 7e3, c ? 'w' : '') + ['sayo_biz', 'sayo_macro'].reduce((s, k) => s + call(M[k], 30e3, 7e3, c && M[k] === t ? 'r' : ''), 0) + call(M.sayo_final, 40e3, 8e3);
    const one = call(M.sayo_update, 32e3, 9e3), rev = call(M.sayo_review, 42e3, 9e3);
    const wa = M.week_a, week = 3 * (call(wa, 55e3, 28e3, c ? 'w' : '') + ['week_b', 'week_c'].reduce((s, k) => s + call(M[k], 55e3, 28e3, c && M[k] === wa ? 'r' : ''), 0)) + 3 * call(M.week_d, 30e3, 10e3);
    const ask = call(M.ask, 15e3, 1.5e3, c ? 'r' : '');
    return { four, one, rev, week, weekB: week / 2, ask };
  }

  /* ───────────────── 설정 창 ───────────────── */
  function modal() {
    let ov = $('#api-ov');
    if (ov) return ov;
    ov = document.createElement('div'); ov.id = 'api-ov'; ov.className = 'api-ov'; ov.hidden = true;
    ov.setAttribute('role', 'dialog'); ov.setAttribute('aria-modal', 'true'); ov.setAttribute('aria-label', 'API 설정');
    ov.innerHTML = '<div class="api-sheet"><div class="api-bar"><b>설정 · Claude API</b><button type="button" class="co-x" data-api="close" aria-label="닫기">×</button></div><div class="api-body" id="api-body"></div></div>';
    document.body.appendChild(ov);
    return ov;
  }
  const sel = (k) => `<select data-model="${k}">${MODELS.map((m) => `<option value="${m.id}"${CFG.models[k] === m.id ? ' selected' : ''}>${m.name} · 입력 $${m.p.in}/출력 $${m.p.out}</option>`).join('')}</select>`;
  const chk = (k, label, note) => `<label class="api-chk"><input type="checkbox" data-cfg="${k}"${CFG[k] ? ' checked' : ''}><span><b>${label}</b>${note ? `<small>${note}</small>` : ''}</span></label>`;
  function estHtml() {
    const e = est();
    return `<div class="api-est">지금 고른 모델로 한 번에 드는 값(대략): <b>네 명 판정 ${money(e.four)}</b> · <b>갱신 한 명 ${money(e.one)}</b>${CFG.models.sayo_review ? ` (검토자가 붙으면 +${money(e.rev)})` : ''} · <b>주간 판정 ${money(e.week)}</b>${CFG.batch_scheduled ? `(배치면 ${money(e.weekB)})` : ''} · <b>질문 한 번 ${money(e.ask)}</b></div>`;
  }
  async function openSettings(focus) {
    const ov = modal(); ov.hidden = false; document.body.style.overflow = 'hidden';
    const body = $('#api-body'); body.innerHTML = '<p class="hint">불러오는 중…</p>';
    await loadCfg();
    const k = keys();
    body.innerHTML = `
      <section class="api-sec" id="api-sec-key"><h3>1. 연결</h3>
        <p class="hint">키는 <b>이 기기 브라우저에만</b> 저장돼요(공개 저장소·코드에는 남지 않음). 다른 기기에서는 한 번 더 넣어 주세요.</p>
        <label class="api-f"><span>Claude API 키</span><input type="password" id="api-ck" autocomplete="off" spellcheck="false" placeholder="sk-ant-…" value="${esc(k.ck || '')}"><button type="button" class="api-eye" data-api="eye" data-for="api-ck">보기</button></label>
        <label class="api-f"><span>GitHub 토큰</span><input type="password" id="api-gt" autocomplete="off" spellcheck="false" placeholder="github_pat_…" value="${esc(k.gt || '')}"><button type="button" class="api-eye" data-api="eye" data-for="api-gt">보기</button></label>
        <details class="api-help"><summary>GitHub 토큰은 왜 필요하고 어떻게 만드나요?</summary>
          <p>'바로 다시 판정'은 판정 결과를 저장소 데이터베이스에 남겨야 해서 GitHub 작업(Actions)을 켜요. 그 단추를 누를 권한이 이 토큰이에요.</p>
          <ol><li><a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">GitHub → 새 토큰(Fine-grained)</a>을 열어요.</li>
          <li>Repository access: <b>Only select repositories</b> → <code>hangseokemail-spec.github.io</code> 하나만.</li>
          <li>Permissions: <b>Actions</b> 읽기·쓰기, <b>Contents</b> 읽기·쓰기, <b>Secrets</b> 읽기·쓰기. 기간은 1년 정도.</li>
          <li>만든 토큰(github_pat_…)을 위 칸에 붙여 넣어요.</li></ol>
          <p>이 저장소 하나에만 권한이 있어 다른 저장소·계정에는 손대지 못해요. 이 기기를 남이 쓴다면 아래 '이 기기에서 지우기'를 눌러 두세요.</p></details>
        <div class="api-row"><button type="button" class="api-btn" data-api="savekeys">연결 확인하고 이 기기에 저장</button><button type="button" class="api-btn sub" data-api="forget">이 기기에서 지우기</button></div>
        <div class="api-msg" id="api-keymsg"></div>
        <div class="api-secret"><b>예약 작업(아침 자동 갱신·주간 판정)에도 이 키 쓰기</b>
          <p class="hint">예약 작업은 GitHub에서 돌아서 키가 저장소 비밀값에 있어야 해요. 누르면 GitHub 공개키로 암호화해서 넣어요(GitHub만 풀 수 있고, 아무도 다시 볼 수 없음).</p>
          <div class="api-row"><button type="button" class="api-btn sub" data-api="secret">저장소 비밀값에 넣기</button><span class="hint" id="api-secmsg"></span></div></div>
      </section>
      <section class="api-sec"><h3>2. 담당별 모델</h3>
        <p class="hint">판정 화면에는 모델 이름 대신 담당 이름만 보여요. 기본은 지금까지와 같아요(담당 셋·갱신 담당·판정자 A·B·C 오퍼스, 자산관리사·검토자·의견 종합 페이블).</p>
        ${ROLES.map(([g, rs]) => `<div class="api-grp"><h4>${g}</h4>${rs.map(([key, nm, note]) => `<label class="api-m"><span><b>${nm}</b><small>${note}</small></span>${sel(key)}</label>`).join('')}</div>`).join('')}
        <div id="api-est">${estHtml()}</div>
      </section>
      <section class="api-sec"><h3>3. 비용 줄이기</h3>
        ${chk('cache', '프롬프트 캐시(권장)', '담당 셋이 같은 자료 묶음을 읽을 때 두 번째부터 1/20 값. 질문을 이어 물을 때도 종목 자료를 다시 내지 않아요.')}
        ${chk('batch_scheduled', '예약 작업은 배치 처리(값 절반)', '아침 자동 갱신·주간 판정만. 대부분 1시간 안에 끝나지만 늦으면 몇 시간 걸려요. 바로 다시 판정·질문하기는 늘 바로.')}
        ${chk('thinking', '깊이 생각하기', '판정 품질을 지금(하위 담당 방식)과 맞추려고 켜 둠. 끄면 답 토큰이 줄지만 판정이 얕아질 수 있어요.')}
        <label class="api-f sm"><span>월 한도(달러)</span><input type="number" min="0" step="5" id="api-budget" value="${+CFG.monthly_budget_usd || 0}"><small>이번 달 사용액이 넘으면 새 판정을 시작하지 않아요(0 = 한도 없음)</small></label>
        <label class="api-f sm"><span>아침 자동 갱신 하루 상한</span><span class="api-two">네 명 <input type="number" min="0" max="5" id="api-l4" value="${CFG.daily_limit.four}"> 종목 · 한 명 <input type="number" min="0" max="20" id="api-l1" value="${CFG.daily_limit.one}"> 종목</span></label>
        <label class="api-f sm"><span>질문할 때 앞 대화</span><span class="api-two">최근 <input type="number" min="0" max="20" id="api-hist" value="${ls.get(K_STORE, {}).hist ?? 6}"> 번까지만 함께 보내기</span></label>
      </section>
      <section class="api-sec"><h3>4. 예약 작업</h3>
        ${chk('auto_sayo', '사요? 마요? 아침 자동 갱신을 API로', '매일 갱신(06:35) 직후 재평가 표시 난 종목을 바로 다시 판정해요. 끄거나 키가 없으면 지금처럼 Claude 예약이 해요.')}
        ${chk('auto_weekly', '토요일 주간 판정자 A·B·C·D를 API로', '토 10:43에 GitHub가 돌려요. 끄거나 키가 없으면 지금처럼 Claude 예약이 해요.')}
        <p class="hint">월간 재조정(모델 재학습·논문 읽기·새 기법 시험·코드 고치기)은 여러 단계를 스스로 하는 일이라 지금처럼 Claude 예약이 해요.</p>
      </section>
      <section class="api-sec"><h3>5. 이번 달 사용액</h3><div id="api-use"><p class="hint">불러오는 중…</p></div></section>
      <div class="api-foot"><button type="button" class="api-btn" data-api="savecfg">모델·비용·예약 설정 저장</button><span class="api-msg" id="api-cfgmsg"></span></div>`;
    if (!k.gt) $('#api-cfgmsg').textContent = 'GitHub 토큰이 있어야 저장소 설정을 바꿀 수 있어요.';
    renderUse(); secState();
    if (focus === 'key') $('#api-ck').focus();
  }
  async function secState() {
    const m = $('#api-secmsg'); if (!m) return;
    if (!keys().gt) { m.textContent = 'GitHub 토큰을 먼저 넣어 주세요.'; return; }
    const s = await secretInfo();
    m.textContent = s ? `저장소에 키 있음(${String(s.updated_at || '').slice(0, 10)} 넣음)` : '아직 저장소에 키 없음 — 예약 작업은 Claude 예약이 해요';
  }
  async function renderUse() {
    const box = $('#api-use'); if (!box) return;
    const m = month(); let runs = [], err = '';
    try { runs = (await gh(`/contents/chart/db/api/runs/${m}?ref=main`)).map((f) => f.name); } catch (e) { if (!/404/.test(e.message)) err = e.message; }
    const P = runs.map((n) => { const x = n.match(/^(\d{2})(\d{2})(\d{2})\d{2}-(.+?)-(.+)-(\d+\.\d+)\.json$/); return x ? { d: `${x[1]}일 ${x[2]}:${x[3]}`, job: x[4], t: x[5], usd: +x[6] } : null; }).filter(Boolean);
    const srv = P.reduce((s, x) => s + x.usd, 0), loc = ls.get(K_USE, {})[m] || 0, lim = +CFG.monthly_budget_usd || 0;
    const JOB = { sayo: '바로 판정', 'sayo-auto': '아침 자동 갱신', weekly: '주간 판정' };
    box.innerHTML = `<p class="api-big">${m.replace('-', '년 ')}월 약 <b>${money(srv + loc)}</b>${lim ? ` <span class="hint">/ 한도 $${lim}</span>` : ''}</p>
      ${lim ? `<div class="api-bar2"><i style="width:${Math.min(100, ((srv + loc) / lim) * 100).toFixed(1)}%"></i></div>` : ''}
      <p class="hint">판정·예약 ${money(srv)}(저장소 기록) + 이 기기 질문하기 ${money(loc)}. 토큰 수로 계산한 추정이라 실제 청구는 <a href="https://console.anthropic.com/usage" target="_blank" rel="noopener">Claude 콘솔</a>이 정확해요.${err ? ` (${esc(err)})` : ''}</p>
      ${P.length ? `<ul class="api-runs">${P.slice(-8).reverse().map((x) => `<li><span>${esc(x.d)}</span> ${esc(JOB[x.job] || x.job)} ${esc(x.t)} <b>${money(x.usd)}</b></li>`).join('')}</ul>` : ''}`;
  }
  function closeSettings() { const ov = $('#api-ov'); if (ov) ov.hidden = true; document.body.style.overflow = ''; window.PICKER && window.PICKER.rerender(); }
  function msg(id, t, bad) { const m = $('#' + id); if (m) { m.textContent = t; m.classList.toggle('bad', !!bad); } }

  async function onApi(a, el) {
    if (a === 'open') return openSettings(el.dataset.focus);
    if (a === 'close') return closeSettings();
    if (a === 'eye') { const i = $('#' + el.dataset.for); i.type = i.type === 'password' ? 'text' : 'password'; el.textContent = i.type === 'password' ? '보기' : '숨기기'; return; }
    if (a === 'forget') { ls.set(K_STORE, {}); $('#api-ck').value = ''; $('#api-gt').value = ''; msg('api-keymsg', '이 기기에서 지웠어요.'); return; }
    if (a === 'savekeys') {
      const ck = $('#api-ck').value.trim(), gt = $('#api-gt').value.trim(), out = [];
      if (/[^\x21-\x7e]/.test(ck + gt)) { msg('api-keymsg', '키에 한글·공백 같은 글자가 섞였어요. 복사한 키만 그대로 붙여 넣어 주세요.', true); return; }
      msg('api-keymsg', '확인하는 중…');
      let okC = false, okG = false;
      if (ck) { try { await testClaude(ck); okC = true; out.push('Claude 키 확인 ✓'); } catch (e) { out.push('Claude 키 실패: ' + e.message); } }
      if (gt) { try { const r = await fetch(`https://api.github.com/repos/${REPO}`, { headers: { Authorization: `Bearer ${gt}`, Accept: 'application/vnd.github+json' } }); if (!r.ok) throw new Error(r.status); const j = await r.json(); okG = !!(j.permissions && j.permissions.push); out.push(okG ? 'GitHub 토큰 확인 ✓' : 'GitHub 토큰에 쓰기 권한이 없어요'); } catch (e) { out.push('GitHub 토큰 실패: ' + e.message); } }
      const k = keys(); if (okC) k.ck = ck; if (okG) k.gt = gt; ls.set(K_STORE, k);
      msg('api-keymsg', out.join(' · ') + (okC || okG ? ' — 이 기기에 저장했어요.' : ''), !(okC || okG));
      secState(); renderUse();
      if (okG && !$('#api-cfgmsg').textContent.startsWith('저장')) $('#api-cfgmsg').textContent = '';
      return;
    }
    if (a === 'secret') {
      const ck = keys().ck || $('#api-ck').value.trim();
      if (!ck || !keys().gt) { msg('api-secmsg', '먼저 위에서 두 키를 확인하고 저장해 주세요.', true); return; }
      msg('api-secmsg', '넣는 중…');
      try { await putSecret(ck); msg('api-secmsg', '넣었어요 ✓ — 이제 예약 작업도 이 키로 돌아요.'); } catch (e) { msg('api-secmsg', '실패: ' + e.message, true); }
      return;
    }
    if (a === 'savecfg') {
      readForm();
      const k = keys(); k.hist = Math.max(0, Math.min(20, +$('#api-hist').value || 0)); ls.set(K_STORE, k);
      if (!k.gt) { msg('api-cfgmsg', '질문 설정만 이 기기에 저장했어요. 모델·예약 설정은 GitHub 토큰이 있어야 저장돼요.', true); return; }
      msg('api-cfgmsg', '저장하는 중…');
      try { await saveCfg(); msg('api-cfgmsg', '저장했어요 ✓ 다음 판정부터 이 설정으로 돌아요.'); } catch (e) { msg('api-cfgmsg', '실패: ' + e.message, true); }
    }
  }
  function readForm() {
    document.querySelectorAll('#api-body [data-model]').forEach((s) => (CFG.models[s.dataset.model] = s.value));
    document.querySelectorAll('#api-body [data-cfg]').forEach((c) => (CFG[c.dataset.cfg] = c.checked));
    if ($('#api-budget')) CFG.monthly_budget_usd = Math.max(0, +$('#api-budget').value || 0);
    if ($('#api-l4')) CFG.daily_limit = { four: Math.max(0, +$('#api-l4').value || 0), one: Math.max(0, +$('#api-l1').value || 0) };
  }

  /* ───────────────── 바로 다시 판정 ───────────────── */
  const runs = () => ls.get(K_RUNS, {});
  const setRun = (tk, v) => { const r = runs(); if (v) r[tk] = v; else delete r[tk]; ls.set(K_RUNS, r); };
  const MODE_TXT = { auto: '바뀐 것만 갱신(보통 갱신 담당 한 명, 큰 일이면 네 명)', panel4: '꼼꼼히 — 네 명', full: '처음부터 — 네 명', first: '처음 판정 — 네 명' };
  function sayoBox(tk, again, need) {
    const R = runs()[tk];
    if (R) return `<div class="api-run" id="api-run" data-tk="${esc(tk)}">${progressHtml(R)}</div>`;
    if (!ready()) return `<div class="api-cta"><p>설정에서 <b>Claude API 키</b>와 <b>GitHub 토큰</b>을 넣으면 채팅 없이 이 자리에서 바로 판정해요.</p><button type="button" class="api-btn sub" data-api="open" data-focus="key">설정 열기</button></div>`;
    const e = est();
    if (again && need && !need.need) {   // 판정 뒤 바뀐 정보가 없으면 꺼 둠(가격만 움직인 것은 위 '지금 가격 기준 판정'이 바로 반영)
      return `<div class="api-go"><button type="button" class="sy-req-btn" disabled>지금 판정이 최신이에요</button>
        <p class="hint">판정 뒤 다시 볼 만한 정보가 아직 없어요. 실적·큰 기사·새 분기 보고서·손절선 종가 이탈·판정 조건 충족·판정표 기간 끝 같은 일이 생기면 매일 아침 확인해서 이 단추가 켜져요. 가격만 움직이는 건 위 '지금 가격 기준 판정'이 바로 맞춰 줘요.</p></div>`;
    }
    const au = AUTO && AUTO.date === kstDate() && AUTO.status === 'running' && (AUTO.tickers || []).includes(tk);
    if (again && au) return `<div class="api-go"><button type="button" class="sy-req-btn" disabled>아침 자동 갱신이 다시 판정하는 중</button><p class="hint">끝나면 이 탭에 새 판정이 떠요. 조금 뒤 다시 열어 주세요.</p></div>`;
    return `<div class="api-go">
      ${again ? `<button type="button" class="sy-req-btn" data-sayo-go="auto" data-tk="${esc(tk)}">바로 다시 판정</button><button type="button" class="sy-req-btn sub" data-sayo-go="panel4" data-tk="${esc(tk)}">꼼꼼히(네 명)</button>`
        : `<button type="button" class="sy-req-btn" data-sayo-go="auto" data-tk="${esc(tk)}">바로 판정하기</button>`}
      ${again && need && need.why.length ? `<p class="api-why"><b>다시 볼 이유</b> · ${need.why.map(esc).join(' · ')}</p>` : ''}
      <p class="hint">${again ? `보통 갱신 담당 한 명이 바뀐 것만 봐요(약 ${money(e.one)}, 2~4분). 실적·큰 사건이 있거나 판정이 뒤집히면 코드가 네 명으로 올려요(약 ${money(e.four)}, 5~10분).` : `기술·기업·시장 담당 셋 + 자산관리사(약 ${money(e.four)}, 5~10분).`} 결과는 이 탭에 바로 떠요.</p></div>`;
  }
  function progressHtml(R) {
    const el = Math.max(0, Math.round((Date.now() - R.started) / 1000)), mm = Math.floor(el / 60), ss = el % 60;
    const st = R.steps || [];
    const icon = (s) => (s.conclusion === 'success' ? '✓' : s.conclusion === 'skipped' ? '–' : s.conclusion ? '✗' : s.status === 'in_progress' ? '…' : '·');
    const show = st.filter((s) => !/^(Set up job|Run actions|Post |Complete job)/.test(s.name) && s.conclusion !== 'skipped');
    const fail = R.state === 'failure';
    return `<div class="api-prog${fail ? ' bad' : ''}"><div class="api-prog-h"><b>${fail ? '판정이 끝나지 못했어요' : R.state === 'done' ? '새 판정이 올라왔어요' : '판정하는 중'}</b><span class="hint">${esc(MODE_TXT[R.mode] || '')} · ${mm}분 ${String(ss).padStart(2, '0')}초</span></div>
      ${show.length ? `<ol class="api-steps">${show.map((s) => `<li class="${s.status === 'in_progress' ? 'on' : ''}"><i>${icon(s)}</i>${esc(s.name)}</li>`).join('')}</ol>` : `<p class="hint">${R.runId ? 'GitHub 작업 준비 중…' : 'GitHub 작업을 켜는 중…'}</p>`}
      ${R.note ? `<p class="hint">${esc(R.note)}</p>` : ''}
      <div class="api-row">${R.url ? `<a href="${esc(R.url)}" target="_blank" rel="noopener" class="hint">GitHub 작업 기록 ↗</a>` : ''}${fail || R.state === 'done' ? `<button type="button" class="api-btn sub" data-api-clear="${esc(R.tk)}">닫기</button>` : R.runId ? `<button type="button" class="api-btn sub" data-api-cancel="${esc(R.tk)}">멈추기</button>` : ''}</div></div>`;
  }
  function paint(tk) { const box = $('#api-run'); if (box && box.dataset.tk === tk && runs()[tk]) box.innerHTML = progressHtml(runs()[tk]); }
  const POLL = {};
  async function go(tk, mode) {
    const req = Math.random().toString(36).slice(2, 10);
    const R = { tk, mode, req, started: Date.now(), state: 'start' };
    setRun(tk, R); window.PICKER && window.PICKER.rerender();
    try {
      await gh(`/actions/workflows/${WF}/dispatches`, { method: 'POST', body: JSON.stringify({ ref: 'main', inputs: { job: 'sayo', ticker: tk, mode, req } }) });
    } catch (e) {
      R.state = 'failure'; R.note = '작업을 켜지 못했어요: ' + e.message + (/403|404/.test(e.message) ? ' — 토큰에 Actions 쓰기 권한이 있는지 확인해 주세요.' : ''); setRun(tk, R); paint(tk); return;
    }
    poll(tk);
  }
  async function poll(tk) {
    if (POLL[tk]) return; POLL[tk] = true;
    try {
      for (let i = 0; i < 400; i++) {
        const R = runs()[tk]; if (!R || R.state === 'done' || R.state === 'failure') break;
        try {
          if (!R.runId) {
            const L = await gh(`/actions/workflows/${WF}/runs?event=workflow_dispatch&per_page=15`);
            const r = (L.workflow_runs || []).find((x) => (x.display_title || x.name || '').includes(R.req));
            if (r) { R.runId = r.id; R.url = r.html_url; }
          }
          if (R.runId) {
            const [run, jobs] = await Promise.all([gh(`/actions/runs/${R.runId}`), gh(`/actions/runs/${R.runId}/jobs`)]);
            R.steps = ((jobs.jobs || [])[0] || {}).steps || [];
            if (run.status === 'completed') {
              if (run.conclusion === 'success') {
                const [sy, fl] = await Promise.all([readFile(`chart/data/sayo/${tk}.json`), readFile('chart/data/sayo/flags.json').catch(() => null)]);
                const H = (sy.history || [])[0] || {};
                R.state = 'done'; R.note = `${H.date || ''} ${H.verdict || ''} — ${H.headline || ''}`;
                setRun(tk, null);
                window.PICKER && window.PICKER.setSayo(tk, sy, fl, R);
                return;
              }
              R.state = 'failure';
              R.note = run.conclusion === 'cancelled' ? '멈췄어요.' : '중간에 실패했어요. 월 한도에 걸렸거나 키·자료 문제일 수 있어요 — GitHub 작업 기록에서 이유를 볼 수 있어요. 지난 판정은 그대로예요.';
            }
          } else if (Date.now() - R.started > 120e3) { R.note = 'GitHub 작업이 늦게 뜨고 있어요(깃허브가 바쁠 때 1~2분 더 걸려요).'; }
          setRun(tk, R); paint(tk);
        } catch (e) { const R2 = runs()[tk]; if (R2) { R2.note = '확인 중 문제: ' + e.message + ' — 다시 확인해요'; setRun(tk, R2); paint(tk); } }
        await new Promise((ok) => setTimeout(ok, runs()[tk] && runs()[tk].runId ? 8000 : 5000));
      }
    } finally { POLL[tk] = false; }
  }
  async function cancel(tk) {
    const R = runs()[tk]; if (!R || !R.runId) return;
    try { await gh(`/actions/runs/${R.runId}/cancel`, { method: 'POST' }); R.note = '멈추는 중…'; } catch (e) { R.note = '멈추지 못했어요: ' + e.message; }
    setRun(tk, R); paint(tk);
  }
  function resume(tk) { const R = runs()[tk]; if (R && R.state !== 'done' && R.state !== 'failure') { if (Date.now() - R.started > 6 * 3600e3) setRun(tk, null); else poll(tk); } }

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
    const tk = d.ticker, model = CFG.models.ask || 'claude-sonnet-5-5', nh = keys().hist ?? 6;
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
      const usd = costOf(model, usage); addLocalUse(usd);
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
    const c = e.target.closest('[data-api-cancel]'); if (c) { cancel(c.dataset.apiCancel); return; }
    const cl = e.target.closest('[data-api-clear]'); if (cl) { setRun(cl.dataset.apiClear, null); window.PICKER && window.PICKER.rerender(); return; }
    const q = e.target.closest('[data-ask-q]'); if (q) { ask(q.dataset.askQ); return; }
    const ac = e.target.closest('[data-ask-clear]'); if (ac) { setAskLog(ac.dataset.askClear, []); askRender(); }
  });
  document.addEventListener('change', (e) => {
    if (e.target.closest('#api-body [data-model], #api-body [data-cfg]')) { readForm(); const x = $('#api-est'); if (x) x.innerHTML = estHtml(); }
  });
  document.addEventListener('submit', (e) => { if (e.target.id === 'ask-f') { e.preventDefault(); const t = $('#ask-in'); const v = t.value; t.value = ''; ask(v); } });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && $('#api-ov') && !$('#api-ov').hidden) { e.stopImmediatePropagation(); closeSettings(); }
    if (e.key === 'Enter' && !e.shiftKey && !e.isComposing && e.target.id === 'ask-in') { e.preventDefault(); $('#ask-f').requestSubmit(); }
  }, true);

  loadCfg(); loadAuto(); setInterval(loadAuto, 300000);
  window.PickerAPI = { ready, canAsk, sayoBox, resume, askRender, openSettings };
})();
