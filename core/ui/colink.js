/* 석스 공용 기업 연결 — 글에 기업 이름이나 티커가 나오면 TOP100의 그 기업 화면(/top100/#co-<티커>)으로 잇는다.
   석스님 2026-12-27 "기본적으로 기업티커가 나오면 top100이랑 링크 연결..없으면 어쩔 수 없지만 있으면 연결.."
   대상: TOP100 분석(reports.json)과 101~150위 확장 목록(ext150.json)에 있는 기업만. 목록에 없으면 그대로 둔다(빈 화면으로 보내지 않는다).
   빼는 곳: 이미 링크나 단추인 글(석스 콜 단추 포함), 누르면 다른 일이 일어나는 카드, 큰 제목(h1), 입력 칸, data-noco를 붙인 곳. 한 문단에서 같은 기업은 처음 한 번만.
   한국어 이름과 줄여 부르는 이름은 티커로 맞춘다(ALIAS). 영어 낱말이나 약어와 헷갈리는 티커(AMB)는 칸 전체가 티커일 때만 잇는다.
   쓰기: <script src="/core/ui/colink.js" data-root="main"></script> 한 줄(textfit.js보다 앞). 새로 그려지는 글도 스스로 찾는다. 그림(svg) 안의 이름은 CoLink.of(이름)로 티커를 받아 그리는 쪽이 잇는다.
   시험 node core/ui/test_colink.mjs */
(() => {
  if (typeof window !== 'undefined' && window.CoLink) return;
  const ALIAS = {'어플라이드머티어리얼즈': 'AMAT', '어플라이드 머티어리얼즈': 'AMAT', '어플라이드머티리얼즈': 'AMAT', '어플라이드': 'AMAT', '팔로알토네트웍스': 'PANW', '팔로알토': 'PANW', '구글': 'GOOGL', '알파벳': 'GOOGL', 'JP모건': 'JPM', '버크셔': 'BRK-A', '아리스타': 'ANET', '마벨': 'MRVL', '아날로그 디바이스': 'ADI', '아날로그디바이스': 'ADI', '텍사스인스트루먼트': 'TXN', '릴리': 'LLY', '일라이릴리': 'LLY', '노보노디스크': 'NVO', '하이닉스': 'SKHY', 'SK 하이닉스': 'SKHY', '델': 'DELL', '델테크놀로지스': 'DELL', 'GE버노바': 'GEV', '버노바': 'GEV', '골드만': 'GS', '모간스탠리': 'MS', '모건스탠리': 'MS', '뱅크오브아메리카': 'BAC', '웰스파고': 'WFC', '씨티': 'C', '앱플로빈': 'APP', '유나이티드헬스': 'UNH', '디즈니': 'DIS', '길리어드': 'GILD', 'P&G': 'PG', '블랙스톤': 'BX', '록히드마틴': 'LMT', '록히드': 'LMT', '웨스턴디지털': 'WDC', '세일즈포스': 'CRM', '액센츄어': 'ACN', '부킹': 'BKNG', '브로드컴': 'AVGO', '써모피셔': 'TMO', '크라우드스트라이크': 'CRWD', '넥스트에라': 'NEE', '핀둬둬': 'PDD', 'ARM': 'ARM', 'Arm': 'ARM', 'TSMC': 'TSM'};
  const AMB = new Set('T V C MA SO NET UL MO BA CB HD KO PM RY TD SAN LOW MS DE GE PH ADP BP TM PG BX RTX CRM APP BUD NEM RIO MCK SAP TJX WELL CME PLD LIN CAT ICE ALL'.split(' ')), NOKO = new Set(['비자', '디어', '셸', '부킹 홀딩스']);
  const JOSA = '은|는|이|가|을|를|과|와|의|에|도|로|으로|만|나|이나|보다|까지|부터|처럼|에서|에게|에는|에도|에서는|에서도|와의|과의|와는|과는|측|발|식|용|향|주|라|이라|라는|이라는|였|이었|이다|다|인|랑|이며|며|이고|고';
  let MAP = null, RE = null, BASE = '/top100/#co-';
  const norm = t => { const k = String(t || '').trim().toUpperCase().replace('.', '-'); return k === 'GOOG' ? 'GOOGL' : k === 'BRK-B' ? 'BRK-A' : k; };
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function build(rep, ext) {   // 티커 목록과 이름표 → 찾는 식
    const T = new Set(), N = {}; const put = (ko, t) => { const n = String(ko || '').replace(/\s*\([^)]*\)/g, '').trim(); if (n.length > 1 && !NOKO.has(n) && (/[가-힣]/.test(n) || n.toUpperCase() !== norm(t))) N[n] = t; };
    Object.entries(rep || {}).forEach(([t, v]) => { T.add(t); put(v && v.ko, t); }); ((ext && ext.rows) || []).forEach(r => { if (r.t) { T.add(r.t); if (/[가-힣]/.test(r.ko || '')) put(r.ko, r.t); } });
    if (!T.size) return; Object.entries(ALIAS).forEach(([n, t]) => { if (T.has(t)) N[n] = t; });
    MAP = {T, N}; const K = Object.keys(N).sort((a, b) => b.length - a.length), tk = [...T].filter(t => t.length > 1 && !AMB.has(t)).sort((a, b) => b.length - a.length);
    RE = new RegExp(`(?<![A-Za-z0-9가-힣&])(?:(${K.map(esc).join('|')})(?=$|[^A-Za-z0-9가-힣]|(?:${JOSA})(?![가-힣])|(?:${JOSA})(?=[가-힣]?[\\s.,)]))|(${tk.map(esc).join('|')})(?![A-Za-z0-9&]|-[A-Za-z0-9]))`, 'g');
  }
  const url = t => BASE + norm(t).toLowerCase();
  const of = s => { if (!MAP) return ''; const n = String(s || '').trim(), k = norm(n); return MAP.N[n] || (MAP.T.has(k) && k === n.toUpperCase().replace('.', '-').replace(/^GOOG$/, 'GOOGL').replace(/^BRK-B$/, 'BRK-A') ? k : ''); };
  function find(txt) {   // [시작, 끝, 티커]
    if (!RE) return []; const w = txt.trim(); if (/^[A-Z][A-Z.-]{1,5}$/.test(w)) { const t = of(w); if (t) { const i = txt.indexOf(w); return [[i, i + w.length, t]]; } return []; }
    const out = []; let m; RE.lastIndex = 0; while ((m = RE.exec(txt))) out.push([m.index, m.index + m[0].length, m[1] ? MAP.N[m[1]] : m[2]]); return out;
  }
  const API = {build, of, find, url, has: t => !!MAP && MAP.T.has(norm(t)), ready: null};
  if (typeof document === 'undefined') { globalThis.CoLink = API; return; }
  window.CoLink = API;
  const SKIP = 'header,nav,footer,a,button,svg,select,textarea,input,label,summary,script,style,h1,[role=button],[role=tab],[contenteditable],[data-noco]', BLOCK = 'p,li,td,th,dt,dd,h2,h3,h4,figcaption,blockquote,div';
  const used = new WeakMap(), me = document.currentScript, sel = (me && me.dataset.root) || 'main';
  const css = document.createElement('style'); css.textContent = 'a.co-l{color:inherit!important;font:inherit;letter-spacing:inherit;background:none!important;border:0!important;padding:0!important;margin:0!important;display:inline!important;min-height:0!important;text-decoration:underline!important;text-decoration-thickness:1px!important;text-decoration-color:color-mix(in srgb,currentColor 42%,transparent)!important;text-underline-offset:.2em;cursor:pointer}a.co-l:hover,a.co-l:focus-visible{text-decoration-color:currentColor!important}svg a.co-s{cursor:pointer}svg a.co-s text{text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:3px;text-decoration-color:color-mix(in srgb,currentColor 42%,transparent)}@media print{a.co-l{text-decoration:none!important}}'; document.head.append(css);
  const link = (t, s) => { const a = document.createElement('a'); a.className = 'co-l'; a.href = url(t); a.target = '_blank'; a.rel = 'noopener'; a.dataset.co = t; a.textContent = s; return a; };
  function one(n) {
    const p = n.parentElement; if (!p || n.data.length < 2 || p.closest(SKIP) || !p.closest(sel)) return; const H = find(n.data); if (!H.length || getComputedStyle(p).cursor === 'pointer') return;
    const b = p.closest(BLOCK) || p, U = used.get(b) || new Set(); used.set(b, U); const f = document.createDocumentFragment(); let at = 0;
    for (const [s, e, t] of H) { if (U.has(t)) continue; U.add(t); if (s > at) f.append(n.data.slice(at, s)); f.append(link(t, n.data.slice(s, e))); at = e; } if (!at) return; if (at < n.data.length) f.append(n.data.slice(at)); n.replaceWith(f);
  }
  function run(root) { if (!RE || !root) return; if (root.nodeType === 3) return one(root); if (root.nodeType !== 1 || root.closest('a,svg,button')) return; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), L = []; while (w.nextNode()) if (/[A-Z가-힣]/.test(w.currentNode.data)) L.push(w.currentNode); L.forEach(one); }
  API.run = run;
  document.addEventListener('click', e => { if (e.target.closest && e.target.closest('a.co-l,a.co-s')) e.stopPropagation(); }, true);   // 카드 안의 기업 이름을 눌러도 카드가 열리지 않게
  // 새로 그려진 글: 줄을 맞추기(textfit) 전에 먼저 잇는다. 줄맞춤이 나눈 조각(tf-l)은 이미 본 글이라 다시 보지 않는다
  const start = () => { const box = document.querySelector(sel); if (!box) return; run(box); new MutationObserver(M => { for (const m of M) for (const x of m.addedNodes) if (x.isConnected && !(x.nodeType === 1 && /^(TF-L|BR)$/.test(x.tagName)) && !(x.parentElement && x.parentElement.closest('tf-l,a.co-l'))) run(x); }).observe(box, {childList: true, subtree: true}); };
  const KEY = 'seoks-colink-v1', put = d => { build(d.rep, d.ext); };
  try { const d = JSON.parse(localStorage.getItem(KEY) || 'null'); if (d) put(d); } catch (e) { /* 저장된 목록이 없으면 받아서 */ }
  const had = !!RE, go = f => document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', f, {once: true}) : f(); if (had) go(start);
  const get = u => fetch(u, {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null);
  API.ready = Promise.all([get('/top100/data/reports.json'), get('/top100/data/ext150.json')]).then(([r, x]) => { if (!r && !x) return false;
    const rep = {}; Object.entries(r || {}).forEach(([t, v]) => rep[t] = {ko: v && v.ko}); const d = {rep, ext: {rows: ((x && x.rows) || []).map(q => ({t: q.t, ko: q.ko}))}}; put(d); try { localStorage.setItem(KEY, JSON.stringify(d)); } catch (e) { /* 저장 못 해도 그대로 */ }
    if (!had) go(start); return true; });
})();
