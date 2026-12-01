/* 석스 가판대 — Claude로 요약·설명 바로 쓰기(설정 탭)
 *
 * - 새 호가 보이는데 summaries.json에 요약이 없으면: 그 호의 자료(projects.json `read`에 적힌 주소)를 읽어
 *   Claude가 가판대 요약 원칙대로 한 문장을 쓰고 카드에 바로 넣는다.
 * - 호가 없는 앱(도구·게임 등)은 앱 화면(index.html과 그 안의 이 주소 스크립트)의 지문을 기억해 두었다가,
 *   지문이 바뀌면 카드 설명 한 문장을 다시 쓴다. 처음 볼 때는 지문만 적고 손으로 쓴 설명을 그대로 둔다.
 * - 잠긴 앱(`noAI: true` — 단골 책방)과 다른 주소의 앱(구구탑)은 읽지 않는다.
 * - API 키·모델·써 둔 글은 이 기기 브라우저에만 저장한다. 키는 api.anthropic.com으로만 보낸다. 저장소에는 아무것도 쓰지 않는다.
 * - 카드 요약 순서: summaries.json(손·예약이 쓴 것) > 이 기기에서 Claude가 쓴 것 > 프로그램이 준 글 > 설명.
 *   예약 「가판대 요약 쓰기」가 summaries.json을 채우면 그쪽이 이긴다.
 */
(function () {
  'use strict';
  const CFG = 'seoks-hub-ai-cfg-v1';   // { key, model, auto, remember }
  const OUT = 'seoks-hub-ai-out-v1';   // { items: { "id|호키": {text, model, at} }, apps: { id: {fp, text, base, model, at} } }
  const API = 'https://api.anthropic.com/v1';
  const MODELS = [ // 키로 모델 목록을 못 받을 때 보이는 기본 목록
    ['claude-sonnet-5-5', 'Sonnet 5.5 · 기본'],
    ['claude-opus-5-5', 'Opus 5.5 · 가장 꼼꼼'],
    ['claude-haiku-5-5', 'Haiku 5.5 · 가장 빠르고 쌈'],
    ['claude-fable-5-2', 'Fable 5.2'],
  ];
  const DEFAULT_MODEL = MODELS[0][0];
  const MAX_PER_RUN = 6;       // 한 번 확인할 때 새로 쓰는 글 수 상한
  const SRC_CAP = 14000;       // 자료 하나에서 넣는 글자 수
  const TOTAL_CAP = 26000;     // 한 번에 보내는 자료 전체 글자 수

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const $ = (s, el = document) => el.querySelector(s);

  /* ---------- 저장 ---------- */
  const readJSON = (store, k) => { try { return JSON.parse(store.getItem(k)) || null; } catch (e) { return null; } };
  function cfg() {
    return readJSON(localStorage, CFG) || readJSON(sessionStorage, CFG) || { key: '', model: DEFAULT_MODEL, auto: true, remember: true };
  }
  function saveCfg(c) {
    try {
      if (c.remember) { localStorage.setItem(CFG, JSON.stringify(c)); sessionStorage.removeItem(CFG); }
      else { sessionStorage.setItem(CFG, JSON.stringify(c)); localStorage.removeItem(CFG); }
    } catch (e) { /* 저장 못 하면 이번 화면에서만 */ }
  }
  // 같은 주소의 선생님 다른 앱에 넣어 둔 Claude 키(단추를 눌렀을 때만 가져온다)
  function borrowed() {
    const found = [];
    const add = (from, k) => { if (k && typeof k === 'string' && !found.some((f) => f.key === k)) found.push({ from, key: k.trim() }); };
    try { add("Seok's Picker", (JSON.parse(localStorage.getItem('seoks-picker-api-v1')) || {}).ck); } catch (e) { /* 없음 */ }
    try { add('단골 책방', JSON.parse(localStorage.getItem('dangol.ai.key'))); } catch (e) { /* 없음 */ }
    return found;
  }
  const out = () => { const o = readJSON(localStorage, OUT) || {}; o.items = o.items || {}; o.apps = o.apps || {}; return o; };
  const saveOut = (o) => { try { localStorage.setItem(OUT, JSON.stringify(o)); } catch (e) { /* 무시 */ } };

  /* ---------- Claude 부르기 ---------- */
  const headers = (key) => ({
    'x-api-key': key,
    'anthropic-version': '2023-06-01',
    'anthropic-dangerous-direct-browser-access': 'true', // 브라우저에서 바로 부를 때 필요
    'content-type': 'application/json',
  });
  async function apiError(r) {
    let msg = '';
    try { const j = await r.json(); msg = (j.error && j.error.message) || ''; } catch (e) { /* 무시 */ }
    const why = r.status === 401 ? 'API 키가 맞지 않아요' : r.status === 403 ? '이 키로는 쓸 수 없는 기능이나 모델이에요'
      : r.status === 404 ? '모델 이름을 찾지 못했어요' : r.status === 429 ? '요청이 많아 잠시 막혔어요. 조금 뒤 다시 해요'
      : r.status === 529 || r.status >= 500 ? 'Claude 쪽이 바빠요. 조금 뒤 다시 해요' : `오류 ${r.status}`;
    const err = new Error(why + (msg ? ` (${msg})` : ''));
    err.status = r.status;
    return err;
  }
  async function listModels(key) {
    const r = await fetch(`${API}/models?limit=100`, { headers: headers(key) });
    if (!r.ok) throw await apiError(r);
    const j = await r.json();
    return (j.data || []).map((m) => [m.id, m.display_name || m.id]);
  }
  async function ask(c, system, user) {
    const r = await fetch(`${API}/messages`, {
      method: 'POST', headers: headers(c.key),
      body: JSON.stringify({ model: c.model || DEFAULT_MODEL, max_tokens: 600, system, messages: [{ role: 'user', content: user }] }),
    });
    if (!r.ok) throw await apiError(r);
    const j = await r.json();
    seoksUsage('hub', 'summary', c.model || DEFAULT_MODEL, j.usage);
    return (j.content || []).filter((b) => b.type === 'text').map((b) => b.text).join('').trim();
  }
  // 답에서 문장 하나만: 따옴표·머리말을 떼고, 말줄임표로 끝나면 버린다.
  function clean(t) {
    t = String(t || '').split(/\n+/).map((x) => x.trim()).filter(Boolean)
      .filter((x) => !/^(요약|설명|답|한 문장)\s*[:：]/.test(x) || x.replace(/^[^:：]+[:：]\s*/, '')).pop() || '';
    t = t.replace(/^(요약|설명|한 문장)\s*[:：]\s*/, '').replace(/^["'“‘「『]+|["'”’」』]+$/g, '').trim();
    if (/(\.\.\.|…)$/.test(t)) return '';
    return t;
  }

  /* ---------- 자료 모으기 ---------- */
  const same = (u) => { try { return new URL(u, location.href).origin === location.origin; } catch (e) { return false; } };
  function htmlText(html, hint) {
    const doc = new DOMParser().parseFromString(html, 'text/html');
    doc.querySelectorAll('script,style,noscript,svg,template').forEach((x) => x.remove());
    let root = doc.body || doc.documentElement;
    // 카드 제목과 같은 제목이 있으면 그 기사 부분만(바이오스 커버스토리처럼 한 쪽에 기사가 여럿일 때)
    const h = hint && String(hint).replace(/\s+/g, ' ').trim().slice(0, 14);
    if (h) {
      // 차례에도 같은 제목이 있으니, 같은 제목 가운데 딸린 글이 가장 긴 덩어리(본문)를 고른다.
      const boxes = [...doc.querySelectorAll('h1,h2,h3,h4')].filter((x) => x.textContent.replace(/\s+/g, ' ').includes(h))
        .map((x) => x.closest('article,section') || x.parentElement).filter(Boolean);
      const best = boxes.sort((a, b) => b.textContent.length - a.textContent.length)[0];
      if (best && best.textContent.length > 600) root = best;
    }
    const title = (doc.querySelector('title') || {}).textContent || '';
    const desc = (doc.querySelector('meta[name="description"]') || { getAttribute: () => '' }).getAttribute('content') || '';
    return [title, desc, (root.innerText || root.textContent || '')].join('\n').replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
  }
  function jsonFirst(raw, readText) {
    let o; try { o = JSON.parse(raw); } catch (e) { return raw; }
    if (!o || typeof o !== 'object' || Array.isArray(o)) return JSON.stringify(o);
    const want = Object.keys(o).filter((k) => k.length > 1 && new RegExp(`(^|[^\\w])${k}([^\\w]|$)`).test(readText || ''));
    if (!want.length) return JSON.stringify(o);
    const head = {}, rest = {};
    Object.keys(o).forEach((k) => { (want.includes(k) ? head : rest)[k] = o[k]; });
    return JSON.stringify(head) + '\n[그 밖의 칸]\n' + JSON.stringify(rest);
  }
  async function fetchText(u, hint, readText) {
    const r = await fetch(u, { cache: 'no-cache' });
    if (!r.ok) throw new Error(r.status + ' ' + u);
    const type = r.headers.get('content-type') || '';
    const raw = await r.text();
    if (/json/.test(type) || /\.json(\?|$)/.test(u)) {
      return jsonFirst(raw, readText);
    }
    return /html/.test(type) || /^\s*</.test(raw) ? htmlText(raw, hint) : raw;
  }
  // projects.json `read`(사람이 읽는 안내 글)에서 주소만 뽑아 {date}·{file} 같은 자리를 채운다.
  function readUrls(p, ctx, fill) {
    const txt = fill(String(p.read || ''), ctx);
    // 가판대 주소(hangseokemail-spec.github.io)로 적힌 것은 지금 열린 주소 기준으로 바꾼다(미리보기·점검에서도 같은 자료를 읽게).
    const local = (u) => { try { const x = new URL(u); return x.hostname === 'hangseokemail-spec.github.io' ? new URL(x.pathname + x.search, location.href).href : u; } catch (e) { return u; } };
    return [...new Set((txt.match(/https?:\/\/[^\s)'"，,]+/g) || []).map((u) => local(u.replace(/[.。]$/, ''))))].filter(same);
  }
  const trimJSON = (o) => { try { const s = JSON.stringify(o, (k, v) => (k === 'd' || k === 'svg' ? undefined : v)); return s.length > SRC_CAP ? s.slice(0, SRC_CAP) : s; } catch (e) { return ''; } };

  /* ---------- 글쓰기 지시 ---------- */
  const RULES = [
    '너는 「석스 가판대」 카드에 들어갈 한 문장을 쓰는 편집자다. 가판대는 석스 선생님이 직접 만든 신문·현황판·잡지·도구를 한 화면에 모은 페이지다.',
    '규칙:',
    '- 그 호(또는 앱) 전체를 관통하는 핵심 생각을 완결된 한 문장으로 직접 쓴다.',
    '- "이런 내용이 들어 있어요", "~를 다룹니다", "~를 소개합니다" 같은 소개 투를 쓰지 않는다.',
    '- 원문 문장을 잘라 붙이지 않고 새로 쓴다. 자료에 없는 사실을 지어내지 않는다. 숫자는 자료에 있는 그대로.',
    '- 결론으로 맺거나 질문으로 끝낸다. 말줄임표로 끝내지 않는다. 제목을 되풀이하지 않는다.',
    '- 길이는 70~120자 안팎.',
    '- 답에는 그 한 문장만 쓴다. 따옴표·머리말·설명·줄바꿈을 붙이지 않는다.',
  ].join('\n');

  /* ---------- 상태 ---------- */
  let hub = null;           // hub.js가 넘겨주는 손잡이
  let busy = false;
  let lastNote = '';        // 설정 화면에 보일 최근 상태
  const live = new Set();   // 지금 쓰는 중인 것

  const itemKey = (p, it) => `${p.sid || p.id}|${it.key}`;
  const appEligible = (p) => !p.noAI && same(p.url) && !p.extra;

  // 카드에 넣을 글(hub.js fillCard가 부른다): summaries.json에 없을 때만 쓰인다.
  function text(p, it) {
    if (!it) return '';
    const o = out();
    if (it.key) { const r = o.items[itemKey(p, it)]; return r ? r.text : ''; }
    const a = o.apps[p.sid || p.id];
    // 손으로 쓴 설명(projects.json)이 그사이 바뀌었으면 그쪽을 따른다.
    if (a && a.text && a.base === baseDesc(p)) return a.text;
    return '';
  }
  const baseDesc = (p) => (p.source && p.source.summary) || p.desc || '';

  async function fingerprint(p) {
    const u = new URL(p.url, location.href); u.hash = '';
    const page = await (await fetch(u.href, { cache: 'no-cache' })).text();
    // 같은 주소의 스크립트(가판대 단추 home.js는 빼고) 3개까지 함께 본다 — 화면 글이 스크립트 안에 있는 앱이 많다.
    const doc = new DOMParser().parseFromString(page, 'text/html');
    const srcs = [...doc.querySelectorAll('script[src]')].map((s) => new URL(s.getAttribute('src'), u.href).href)
      .filter((h) => same(h) && !/\/home\.js(\?|$)/.test(h)).slice(0, 3);
    const scripts = [];
    for (const h of srcs) { try { scripts.push(await (await fetch(h, { cache: 'no-cache' })).text()); } catch (e) { /* 무시 */ } }
    const all = page + '\n' + scripts.join('\n');
    const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(all));
    const fp = [...new Uint8Array(buf)].slice(0, 12).map((b) => b.toString(16).padStart(2, '0')).join('');
    const material = [htmlText(page), ...scripts.map((s) => s.slice(0, 6000))].join('\n\n').slice(0, TOTAL_CAP);
    return { fp, material };
  }

  async function writeIssue(c, p, it) {
    const ctx = it.ctx || { date: it.date, key: it.key };
    const parts = [];
    const entry = trimJSON(ctx);
    if (entry && entry.length > 2) parts.push(`[목록에 적힌 이 호 정보]\n${entry}`);
    const listUrl = p.source && p.source.index ? new URL(hub.fill(p.source.index, ctx), location.href).href : '';
    for (const u of readUrls(p, ctx, hub.fill)) {
      if (u === listUrl && parts.length) continue; // 목록 전체는 이미 이 호 항목으로 넣었다
      try { parts.push(`[자료: ${u}]\n${(await fetchText(u, it.title, p.read)).slice(0, SRC_CAP)}`); } catch (e) { /* 못 읽은 자료는 건너뜀 */ }
    }
    if (!parts.length) throw new Error('읽을 자료가 없어요');
    const examples = Object.values((hub.summaries() || {})[p.sid || p.id] || {}).filter((x) => typeof x === 'string').slice(-2);
    const user = [
      `프로그램: ${p.name}${p.kind ? ` (${p.kind})` : ''}`,
      `호: ${[it.label, it.date].filter(Boolean).join(' · ')}`,
      it.title ? `카드 제목(되풀이하지 말 것): ${it.title}` : '',
      `문체: ${p.summaryTone || '한다체'}`,
      p.read ? `무엇을 보고 쓸지: ${p.read}` : '',
      examples.length ? `같은 프로그램의 지난 요약(문체·길이 참고, 내용은 따라 하지 말 것):\n- ${examples.join('\n- ')}` : '',
      '',
      parts.join('\n\n').slice(0, TOTAL_CAP),
      '',
      '이 호의 카드 요약 한 문장을 써라.',
    ].filter((x) => x !== '').join('\n');
    return clean(await ask(c, RULES, user));
  }

  async function writeApp(c, p, material) {
    const user = [
      `앱: ${p.name}${p.kind ? ` (${p.kind})` : ''}`,
      `주소: ${new URL(p.url, location.href).href}`,
      `문체: ${p.summaryTone || (/요[.?!]?$/.test(baseDesc(p).trim()) ? '해요체(지금 설명과 같게)' : '한다체')}`,
      `지금 카드 설명(앱이 바뀌기 전, 참고): ${baseDesc(p)}`,
      '',
      '[앱 화면과 스크립트에서 모은 글]',
      material,
      '',
      '앱이 바뀌었다. 지금 앱이 무엇을 하게 해 주는지, 왜 쓸 만한지가 드러나는 카드 설명 한 문장을 새로 써라. 바뀐 점이 핵심이면 반영하고, 아니면 지금 설명의 결을 지켜라.',
    ].join('\n');
    return clean(await ask(c, RULES, user));
  }

  // 새로 고칠 때마다 hub.js가 부른다.
  async function run(opts = {}) {
    if (!hub) return;
    const c = cfg();
    if (!c.key || (!c.auto && !opts.force) || busy) return;
    busy = true;
    let made = 0, failed = '';
    try {
      const o = out();
      for (const p of hub.projects()) {
        if (made >= MAX_PER_RUN) break;
        const it = hub.item(p.id);
        if (!it || it.absent || it.empty) continue;
        if (it.key) {
          if (!p.read || p.noAI) continue;
          const curated = ((hub.summaries() || {})[p.sid || p.id] || {})[it.key];
          const k = itemKey(p, it);
          if (curated || (o.items[k] && !opts.redo) || live.has(k)) continue;
          if (opts.only && opts.only !== k) continue;
          live.add(k);
          try {
            const t = await writeIssue(c, p, it);
            if (t) { const o2 = out(); o2.items[k] = { text: t, model: c.model, at: Date.now() }; saveOut(o2); made++; hub.repaint(p); }
          } catch (e) { failed = `${p.name}: ${e.message}`; if (e.status === 401 || e.status === 403 || e.status === 404) break; }
          finally { live.delete(k); }
        } else if (appEligible(p)) {
          const id = p.sid || p.id;
          if (opts.only && opts.only !== id) continue;
          if (live.has(id)) continue;
          live.add(id);
          try {
            const { fp, material } = await fingerprint(p);
            const prev = o.apps[id];
            const changed = prev && prev.fp && prev.fp !== fp;
            if (!prev || !prev.fp) { const o2 = out(); o2.apps[id] = { fp, base: baseDesc(p), at: Date.now() }; saveOut(o2); } // 처음: 지문만
            else if (changed || opts.redo) {
              const t = await writeApp(c, p, material);
              const o2 = out();
              o2.apps[id] = t ? { fp, text: t, base: baseDesc(p), model: c.model, at: Date.now() } : { ...prev, fp };
              saveOut(o2);
              if (t) { made++; hub.repaint(p); }
            }
          } catch (e) { failed = `${p.name}: ${e.message}`; if (e.status === 401 || e.status === 403 || e.status === 404) break; }
          finally { live.delete(id); }
        }
      }
    } finally { busy = false; }
    lastNote = failed ? `마지막 확인에서 못 쓴 것: ${failed}` : made ? `방금 ${made}개를 새로 썼어요.` : '새로 쓸 것이 없었어요.';
    paintList();
    return { made, failed };
  }

  /* ---------- 설정 화면 ---------- */
  let panel = null;
  function mount(el) {
    panel = el;
    const c = cfg();
    el.innerHTML = `
      <div class="set-card">
        <h2>Claude로 요약 바로 쓰기</h2>
        <p class="set-lead">새 호가 올라왔는데 요약이 아직 없으면, 또 앱이 바뀌면 가판대를 여는 순간 Claude가 카드 문장을 써서 넣어요. 하루 세 번 도는 요약 예약이 나중에 쓴 글이 있으면 그 글을 먼저 보여요.</p>
        <label class="set-f"><span>API 키</span>
          <span class="set-row"><input id="ai-key" type="password" autocomplete="off" spellcheck="false" placeholder="sk-ant-로 시작하는 키">
          <button type="button" class="set-btn ghost" id="ai-eye">보기</button></span></label>
        <p class="set-borrow" id="ai-borrow" hidden></p>
        <label class="set-f"><span>모델</span>
          <span class="set-row"><select id="ai-model"></select>
          <button type="button" class="set-btn ghost" id="ai-test">연결 확인</button></span></label>
        <label class="set-chk"><input type="checkbox" id="ai-auto"> 새 호·바뀐 앱이 보이면 바로 쓰기</label>
        <label class="set-chk"><input type="checkbox" id="ai-remember"> 이 기기에서 키 기억하기(끄면 창을 닫을 때 잊어요)</label>
        <div class="set-acts">
          <button type="button" class="set-btn" id="ai-save">저장</button>
          <button type="button" class="set-btn ghost" id="ai-now">지금 빠진 것 쓰기</button>
          <button type="button" class="set-btn ghost danger" id="ai-forget">키 지우기</button>
        </div>
        <p class="set-msg" id="ai-msg" role="status"></p>
        <p class="set-note">키는 이 기기 브라우저에만 저장하고 Anthropic(api.anthropic.com)으로만 보내요. 가판대 저장소에는 올라가지 않아요. 같은 주소(hangseokemail-spec.github.io)의 다른 앱도 이 브라우저 저장 공간을 볼 수 있으니, 이 용도로만 쓰는 키를 따로 만들어 쓰면 안전해요. 잠긴 앱(단골 책방)과 구구탑은 읽지 않아요.</p>
      </div>
      <div class="set-card">
        <h2>이 기기에서 Claude가 쓴 글</h2>
        <div id="ai-list"></div>
      </div>`;
    const key = $('#ai-key', el), model = $('#ai-model', el), msg = $('#ai-msg', el);
    key.value = c.key || '';
    $('#ai-auto', el).checked = c.auto !== false;
    $('#ai-remember', el).checked = c.remember !== false;
    fillModels(model, MODELS, c.model || DEFAULT_MODEL);
    const say = (t, bad) => { msg.textContent = t; msg.classList.toggle('bad', !!bad); };
    const current = () => ({ key: key.value.trim(), model: model.value || DEFAULT_MODEL, auto: $('#ai-auto', el).checked, remember: $('#ai-remember', el).checked });
    $('#ai-eye', el).addEventListener('click', (e) => { const on = key.type === 'password'; key.type = on ? 'text' : 'password'; e.currentTarget.textContent = on ? '가리기' : '보기'; });
    $('#ai-save', el).addEventListener('click', () => {
      const n = current();
      if (n.key && !/^sk-ant-/.test(n.key)) say('키 모양이 조금 달라요(보통 sk-ant-로 시작). 그래도 저장했어요.', true);
      else say(n.key ? '저장했어요.' : '키 없이 저장했어요. 키를 넣어야 쓸 수 있어요.');
      saveCfg(n);
      if (n.key && n.auto) run();
    });
    $('#ai-test', el).addEventListener('click', async () => {
      const n = current();
      if (!n.key) { say('키를 먼저 넣어 주세요.', true); return; }
      say('확인하는 중이에요.');
      try {
        const list = await listModels(n.key);
        if (list.length) fillModels(model, list, n.model);
        saveCfg({ ...n, model: model.value });
        say(`연결됐어요. 쓸 수 있는 모델 ${list.length}개를 불러왔어요.`);
      } catch (e) { say(e.message, true); }
    });
    $('#ai-model', el).addEventListener('change', () => { const n = cfg(); n.model = model.value; saveCfg(n); });
    $('#ai-now', el).addEventListener('click', async () => {
      const n = current(); saveCfg(n);
      if (!n.key) { say('키를 먼저 넣어 주세요.', true); return; }
      say('빠진 것을 찾아 쓰는 중이에요.');
      const r = await run({ force: true });
      say(lastNote, r && r.failed);
    });
    $('#ai-forget', el).addEventListener('click', () => {
      const n = cfg(); n.key = ''; saveCfg(n);
      try { localStorage.removeItem(CFG); sessionStorage.removeItem(CFG); } catch (e) { /* 무시 */ }
      key.value = ''; say('키를 지웠어요.');
    });
    el.addEventListener('click', async (e) => {
      const b = e.target.closest('[data-act]');
      if (!b) return;
      const id = b.dataset.id, kind = b.dataset.kind;
      const o = out();
      if (b.dataset.act === 'del') {
        if (kind === 'item') delete o.items[id]; else if (o.apps[id]) { delete o.apps[id].text; delete o.apps[id].model; }
        saveOut(o); repaintAll(); paintList();
      } else if (b.dataset.act === 'redo') {
        if (!cfg().key) { say('키를 먼저 넣어 주세요.', true); return; }
        b.disabled = true; b.textContent = '쓰는 중';
        await run({ force: true, redo: true, only: id });
        say(lastNote);
      }
    });
    const bw = $('#ai-borrow', el), found = borrowed();
    if (!c.key && found.length) {
      bw.hidden = false;
      bw.innerHTML = '다른 앱에 넣어 둔 키가 있어요. ' + found.map((f, i) => `<button type="button" class="textbtn" data-borrow="${i}">${esc(f.from)} 키 쓰기</button>`).join('');
      bw.addEventListener('click', (e) => {
        const b = e.target.closest('[data-borrow]');
        if (!b) return;
        key.value = found[+b.dataset.borrow].key;
        saveCfg(current()); bw.hidden = true;
        say(`${found[+b.dataset.borrow].from}의 키를 넣고 저장했어요. '연결 확인'으로 모델 목록을 불러올 수 있어요.`);
        if (current().auto) run();
      });
    }
    paintList();
  }
  function fillModels(sel, list, want) {
    const ids = list.map((m) => m[0]);
    if (want && !ids.includes(want)) list = [[want, want], ...list];
    sel.innerHTML = list.map(([id, name]) => `<option value="${esc(id)}">${esc(name)}</option>`).join('');
    sel.value = want && list.some((m) => m[0] === want) ? want : list[0][0];
  }
  const when = (t) => { const d = new Date(t); return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };
  function repaintAll() { if (hub) hub.projects().forEach((p) => hub.item(p.id) && hub.repaint(p)); }
  function paintList() {
    if (!panel || !hub) return;
    const box = $('#ai-list', panel);
    if (!box) return;
    const o = out(), names = {};
    hub.projects().forEach((p) => { names[p.sid || p.id] = p.name; });
    const rows = [
      ...Object.entries(o.items).map(([k, v]) => { const [id, ...rest] = k.split('|'); return { kind: 'item', id: k, name: names[id] || id, sub: rest.filter(Boolean).join(' · '), ...v }; }),
      ...Object.entries(o.apps).filter(([, v]) => v.text).map(([id, v]) => ({ kind: 'app', id, name: names[id] || id, sub: '앱이 바뀌어 다시 쓴 설명', ...v })),
    ].sort((a, b) => b.at - a.at).slice(0, 30);
    const watched = Object.keys(o.apps).length;
    box.innerHTML = (lastNote ? `<p class="set-msg">${esc(lastNote)}</p>` : '') +
      (rows.length ? rows.map((r) => `
        <div class="set-item">
          <div class="set-item-h"><b>${esc(r.name)}</b><span>${esc(r.sub)} · ${esc(when(r.at))} · ${esc(r.model || '')}</span></div>
          <p>${esc(r.text)}</p>
          <div class="set-item-a"><button type="button" class="textbtn" data-act="redo" data-kind="${r.kind}" data-id="${esc(r.kind === 'item' ? r.id : r.id)}">다시 쓰기</button><button type="button" class="textbtn" data-act="del" data-kind="${r.kind}" data-id="${esc(r.id)}">지우기</button></div>
        </div>`).join('') : '<p class="set-empty">아직 쓴 글이 없어요.</p>') +
      `<p class="set-note">바뀌는지 지켜보는 앱 ${watched}개. 처음 본 앱은 지금 모습만 기억하고, 다음에 바뀌었을 때 설명을 새로 써요.</p>`;
  }

  window.HubAI = {
    init(h) { hub = h; },
    text, run, mount,
    ready: () => !!cfg().key,
  };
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
