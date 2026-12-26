/* 석스 브리프 — 핫이슈 탭 (12/12 석스님 단순화: 핫이슈 8을 한 쪽 격자로, 누르면 짧은 상세가 겹쳐 뜸)
   12/12 15:58 석스님: 격자는 늘 앞 8건(4×2)만, 9~12위는 격자 아래 '그 밖의 핫이슈' 줄에 순위·제목·갈래 칩만(누르면 같은 상세, ←→는 1~12위 전체). 최대 12건.
   계획서 core/council/2026-12-12-brief-simplify/final.md 3절 · 본보기 core/council/2026-12-12-infographic/ref.png
   판 칸: front.hot[i].grid{title,big,big_label,one,dir?,by?} · front.hot[i].short{core,lines[{t,ref{p,s}}],caution,next} · front.contra{text,would_show}
   새 칸이 없는 옛 판: 격자는 title·numrow[0]·meaning 첫 문장으로, 상세는 app.js hotItem(옛 본문 그대로).
   12/12 16:56 석스님(3차): 카드 글은 3줄 안팎 — grid.one의 첫 문장만(자르지 않고 문장 단위), one 전문은 상세 머리에 한 번.
   카드는 글 높이만큼만, '반대로 보면' 띠가 남는 높이를 다 갖고 머리에 작은 꼬리표 탭, 글은 띠 전체 폭. 9위 아래는 제목만 한 줄에 이어서.
   12/22 19:06 석스님: 왼쪽 목록에서 고르면 오른쪽에 풍부한 요약이 바로 보이는 두 칸 형식(넓은 화면), 좁은 화면은 같은 요약이 겹쳐 뜬다.
   요약 = 숫자 넷 + 핵심 + 무슨 일인가(short.lines) + 왜 중요한가(meaning 첫 문단) + 반대·다음. 전문(사실·의미·출처)은 '기사 전문 읽기'.
   전역 도우미(lib.js·app.js): esc · fillNums · lines · tokKey · AX · WIN · hotItem · gloss · mvBind */
(function () {
  const CIRC = i => i < 20 ? String.fromCharCode(0x2460 + i) : `(${i + 1})`;   // ①②③…
  const TOK = /\{\{\s*([^}\s]+)\s*\}\}/g;
  const toks = s => { const o = []; String(s || '').replace(TOK, (a, k) => { o.push(k); return a; }); return o; };
  const meanStr = m => Array.isArray(m) ? m.filter(Boolean).join('\n\n') : String(m || '');
  const firstSent = s => { const p = meanStr(s).split(/\n\s*\n/)[0].trim(); const m = /^([\s\S]+?[.?!])(\s|$)/.exec(p); return m ? m[1] : p; };
  const numrowOf = h => (Array.isArray(h.numrow) ? h.numrow : []).map(c => typeof c === 'string' ? {label: c, tok: `{{${c}}}`} : c).filter(c => c && c.tok);
  const txt = x => x == null ? '' : typeof x === 'string' ? x : x.t || x.text || x.line || '';
  const hasText = x => typeof txt(x) === 'string' && txt(x).trim() !== '';
  const shortLines = s => [].concat(s.lines || []).filter(hasText);
  const refOf = x => x && typeof x === 'object' ? x.ref || (x.p != null || x.s != null ? {p: x.p, s: x.s} : null) : null;

  /* ---------- 격자 칸 만들기 — 새 칸(grid)이 있으면 그대로, 없으면 옛 칸에서 꺼냄 ---------- */
  // H = [{h, src}] — src는 판에 적힌 원래 자리(총평 근거가 이 번호로 찾아온다)
  function cellsOf(H) {
    const cells = H.map(({h, src}, i) => {
      const g = h.grid || {}, nr = numrowOf(h), oneAll = meanStr(g.one).trim();
      return {h, i, src, nr,
        title: g.title || h.title || '',
        big: g.big || (nr[0] && nr[0].tok) || '',
        label: g.big_label || (g.big ? '' : (nr[0] && nr[0].label) || ''),
        one: firstSent(oneAll || h.meaning), oneAll,
        dir: g.dir || ''};
    });
    // 같은 숫자 두 번 금지: 목록에 함께 보이는 제목들과 앞 칸 큰 숫자를 피해 numrow 다음 칸으로
    const used = new Set(); cells.forEach(c => toks(c.title).forEach(k => used.add(k)));
    cells.forEach(c => {
      const k = tokKey(c.big);
      if (k && k !== c.big && used.has(k)) {
        const alt = c.nr.find(x => { const kk = tokKey(x.tok); return kk !== x.tok && !used.has(kk); });
        if (alt) { c.big = alt.tok; c.label = alt.label || ''; }
        else { console.warn('[핫이슈] 큰 숫자 겹침 — 바꿀 칸 없음, 큰 숫자 칸 비움:', c.h.rank || c.i + 1, k); c.big = ''; c.label = ''; }
      }
      const k2 = tokKey(c.big); if (k2 && k2 !== c.big) used.add(k2);
    });
    return cells;
  }
  // 방향색: 편집장이 dir(up·down — 오르면 나쁜 지표는 거꾸로 적음)을 주면 그대로, 없으면 보이는 부호(+·−)대로
  function dirOf(c, html) {
    // 색은 오르내린 값에만. 기간·금액·비율에는 방향이 적혀 있어도 먹색(12/22 디자인 점검)
    const t = String(html).replace(/<[^>]+>/g, '').trim(); if (/^[+−-]/.test(t) && (c.dir === 'up' || c.dir === 'down')) return c.dir; return /^\+/.test(t) ? 'up' : /^[−-]/.test(t) ? 'down' : '';
  }
  function rowHtml(c, N) {
    const h = c.big ? fillNums(c.big, N).replace(/ tabindex="0"/g, '') : '';
    return `<button type="button" data-i="${c.i}" aria-pressed="false"><i>${esc(c.h.rank || c.i + 1)}</i><span class="t" data-textfit="off">${esc(c.title)}</span>${h ? `<span class="v" data-textfit="off"><b class="num ${dirOf(c, h)}">${h}</b>${c.label ? `<small>${esc(c.label)}</small>` : ''}</span>` : ''}</button>`;
  }

  /* ---------- 상세 ---------- */
  // ref.p가 가리키는 원래 문단: fact:i · meaning:i(빈 줄로 나눈 i번째) · wrong_if · link (여럿이면 배열)
  function paraOf(h, p) {
    const m = /^\s*([a-z_]+)\s*(?:[:.\[]\s*(\d+)\]?)?\s*$/.exec(String(p)); if (!m) return '';
    const k = m[1], i = m[2] == null ? null : +m[2];
    if (k === 'fact') { const L = lines(h.fact); return i == null ? L.join('\n') : L[i] || ''; }
    if (k === 'meaning') { const P = meanStr(h.meaning).split(/\n\s*\n/).map(x => x.trim()).filter(Boolean); return i == null ? P.join('\n') : P[i] || ''; }
    if (k === 'wrong_if' || k === 'link' || k === 'caution') return txt(h[k]);
    return '';
  }
  // 출처 주소는 http(s)만 링크로
  const linkOf = x => { let u = ''; try { const q = new URL(x.url); if (/^https?:$/.test(q.protocol)) u = q.href; } catch (e) { u = ''; } return u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(x.name || u)}</a>` : esc(x.name || ''); };
  function srcHtml(h, ref, N) {
    const ps = [].concat(ref.p ?? []).filter(x => x !== '' && x != null), ss = [].concat(ref.s ?? []).filter(x => x !== '' && x != null);
    const src = h.src || [];
    const paras = ps.map(p => paraOf(h, p)).filter(Boolean);
    const list = ss.map(i => src[+i]).filter(Boolean);
    // 글자 맞춤(textfit data-all)이 상자 사이 빈칸을 글로 잡지 않게 사이 공백 없이 잇는다
    return '<div class="hx-orig">' +
      (paras.length ? '<p class="hx-ol">원문</p>' + paras.map(t => lines(t).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')).join('') : '') +
      (list.length ? '<p class="hx-ol">출처</p><ul class="hx-srcs">' + list.map(x => `<li>${linkOf(x)}</li>`).join('') + '</ul>' : '') +
      (!paras.length && !list.length ? '<p class="hx-ol">원문 위치를 찾지 못했습니다</p>' : '') + '</div>';
  }
  const sentsOf = t => String(t || '').split(/(?<=[다요까][.?!])\s+/).map(x => x.trim()).filter(Boolean);
  // 고른 소식의 요약 — 넓은 화면 오른쪽 칸과 좁은 화면 겹창이 같이 쓴다
  function paneHtml(c, N, back) {
    const h = c.h, s = h.short || {}, L = shortLines(s), refs = [];
    const mark = x => { const r = refOf(x); if (!r) return ''; refs.push(r); return ` <button type="button" class="hx-ref" data-r="${refs.length - 1}" aria-label="원문과 출처 ${refs.length}번">${CIRC(refs.length - 1)}</button>`; };
    const bk = tokKey(c.big), nums = [{label: c.label, tok: c.big, first: 1}].concat(c.nr.filter(x => tokKey(x.tok) !== bk)).filter(x => x.tok).slice(0, 4);
    const M = meanStr(h.meaning).split(/\n\s*\n/).map(x => x.trim()).filter(Boolean), why = sentsOf(M[0]);
    const core = hasText(s.core) ? s.core : c.oneAll || firstSent(h.meaning), left = L.length ? L : lines(h.fact).slice(0, 3).map(t => ({t}));
    const box = (x, t) => hasText(x) ? `<div><h3>${t}</h3><p>${fillNums(txt(x), N)}${mark(x)}</p></div>` : '';
    const html = `<p class="k">${esc([c.h.sector, ...[].concat(h.axis || []).map(a => AX[a] || a)].filter(Boolean).filter((x, i, a) => a.indexOf(x) === i).join(', '))}<span class="sp"></span>${back ? '<button type="button" class="hx-back">‹ 총평으로</button>' : ''}<button type="button" class="nu-btn" data-full>기사 전문 읽기</button></p>
      <h2 data-textfit="off">${esc(String(h.title || c.title || '').replace(/\s[—–]\s/, ', '))}</h2>
      ${nums.length ? `<div class="hn-f" style="--n:${nums.length}" data-textfit="off">${nums.map(x => { const v = fillNums(x.tok, N); return `<div><b class="num ${x.first ? dirOf(c, v) : dirOf({}, v)}">${v}</b><span class="l">${esc(x.label || '')}</span></div>`; }).join('')}</div>` : ''}
      <p class="core">${fillNums(txt(core), N)}${mark(core)}</p>
      <div class="hn-2"><div><h3>무슨 일인가</h3><ul>${left.map(x => `<li>${fillNums(txt(x), N)}${mark(x)}</li>`).join('')}</ul></div>${why.length ? `<div><h3>왜 중요한가</h3><p>${why.map((t, i) => `<span${i > 1 ? ' class="opt"' : ''}>${fillNums(t, N)} </span>`).join('')}</p></div>` : ''}</div>
      <div class="hn-2 bx">${box(s.caution, '다르게 볼 이유') || box(h.wrong_if, '이 전망이 빗나가는 경우')}${box(s.next, '다음에 볼 것')}</div>`;
    return {html, refs};
  }
  // 기사 전문 — 사실 | 이면의 의미, 아래 출처
  function fullHtml(c, N) {
    const h = c.h, P = t => lines(t).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('');
    // 긴 글은 굴리지 않고 안쪽 탭 둘로 나눠 한 화면에(12/22 19:17 석스님). 좁은 화면은 이어서 다 보인다
    const S = [['사실', P(h.fact)], ['이면의 의미', P(meanStr(h.meaning)) + (h.link ? `<h3>이어지는 흐름</h3>${P(h.link)}` : '') + (h.wrong_if ? `<h3>이 해석이 틀리는 경우</h3>${P(h.wrong_if)}` : '')]].filter(x => x[1]);
    return `<article class="ar"><h2 data-textfit="off">${esc(String(h.title || '').replace(/\s[—–]\s/, ', '))}</h2>
      <div class="tb" role="group" aria-label="나눠 읽기">${S.map(([n], i) => `<button type="button" data-s="${i}" aria-pressed="${!i}">${n}</button>`).join('')}</div>
      ${S.map(([n, t], i) => `<div class="sx${i ? '' : ' on'}" data-x="${i}"><h3 class="nm">${n}</h3>${t}</div>`).join('')}
      ${(h.src || []).length ? `<p class="src" data-textfit="off"><b>출처</b> ${h.src.filter(Boolean).map(linkOf).join(' ')}</p>` : ''}</article>`;
  }
  // 겹창 글자 크기: 겹창이 화면을 넘지 않는 가장 큰 크기
  const fitPanel = P => { if (!P || !wide() || !P.querySelector('.ar')) return; const TF = window.TextFit, L = TF && TF.reset ? [...P.querySelectorAll('[data-ef]')] : []; L.forEach(TF ? TF.reset : () => 0);   // 줄이 굳은 채로 글자 크기를 바꾸면 줄이 옆 단까지 넘친다. 풀고 재고 다시 맞춘다
    for (let f = 18; f >= 14; f -= .5) { P.style.setProperty('--fs', f + 'px'); if (P.scrollHeight <= P.clientHeight + 1) break; } if (L.length) TF.run(P); };

  /* ---------- 그리기 ---------- */
  let ST = null;   // 지금 화면 상태 {el, e, cells, N, cur, mode}
  // 목록과 요약을 함께 보이는 창: 넓은 창(옆으로 나란히)과 세로 아이패드(위아래로, css/tall.css와 같은 조건)
  const TALL = matchMedia('(min-width:761px) and (max-width:1099px) and (min-height:900px)'), wide = () => innerWidth >= 1100 || TALL.matches, MAXN = 12;
  const dress = (root) => { if (window.BRIEF_FRONT) window.BRIEF_FRONT.glue(root); if (typeof gloss === 'function') gloss(root); if (typeof mvBind === 'function') mvBind(root, ST.N, ST.e.asof); };
  function modal(html, label) {
    const el = ST.el; let m = el.querySelector('.hx-modal');
    if (!m) { m = document.createElement('div'); m.className = 'hx-modal'; m.innerHTML = '<div class="hx-panel wide" role="dialog" aria-modal="true" tabindex="-1"></div>'; el.appendChild(m); m.addEventListener('click', ev => { if (ev.target === m) close(); }); }
    const P = m.querySelector('.hx-panel'); P.innerHTML = html; P.scrollTop = 0; P.setAttribute('aria-label', label);
    P.querySelectorAll('.hx-x').forEach(b => b.onclick = close); m.classList.add('on'); document.documentElement.classList.add('hx-lock'); dress(P); P.focus({preventScroll: true}); return P;
  }
  const nav = (c, all, step) => `<div class="hx-nav">${step ? `<button type="button" class="hx-pv" aria-label="앞 소식">‹</button><span>${esc(c.h.rank || c.i + 1)} / ${all}</span><button type="button" class="hx-nx" aria-label="다음 소식">›</button>` : ''}<button type="button" class="hx-x">닫기</button></div>`;
  function wire(root, c, refs) {
    root.querySelectorAll('[data-full]').forEach(b => b.onclick = () => { ST.mode = 'full'; const P = modal(nav(c, 0) + fullHtml(c, ST.N), '기사 전문'); P.querySelectorAll('[data-s]').forEach(t => t.onclick = () => { P.querySelectorAll('[data-s]').forEach(x => x.setAttribute('aria-pressed', String(x === t))); P.querySelectorAll('[data-x]').forEach(x => x.classList.toggle('on', x.dataset.x === t.dataset.s)); fitPanel(P); }); fitPanel(P); setTimeout(() => fitPanel(P), 250); });
    root.querySelectorAll('.hx-ref').forEach(b => b.onclick = ev => { ev.stopPropagation(); ST.mode = 'ref'; modal(nav(c, 0) + srcHtml(c.h, refs[+b.dataset.r] || {}, ST.N), '원문과 출처'); });
    root.querySelectorAll('.hx-back').forEach(b => b.onclick = goBack);
  }
  const goBack = () => { const R = window.__bfReturn; if (!R) return; window.__bfReturn = null; window.__bfRestore = R; document.documentElement.classList.remove('hx-lock'); location.hash = R.hash; };   // 총평 근거에서 왔으면 읽던 자리로(14번)
  const refit = () => { if (!ST || !ST.el.classList.contains('on') || !wide() || !window.BRIEF_FRONT) return; const d = ST.el.querySelector('.hn-d'); if (d) window.BRIEF_FRONT.fit(d, 18, 15.5); };
  function conHtml(c) { return `<p class="k">오늘 판의 반론${window.__bfReturn ? '<button type="button" class="hx-back">‹ 총평으로</button>' : ''}</p><h2 data-textfit="off">반대로 보면</h2><div class="hn-con">${lines(c.ct).map(l => `<p>${fillNums(l, ST.N)}</p>`).join('')}</div>${c.cw ? `<div class="hn-2 bx" style="grid-template-columns:minmax(0,1fr)"><div><h3>반론이 맞는 경우</h3>${lines(c.cw).map(l => `<p>${fillNums(l, ST.N)}</p>`).join('')}</div></div>` : ''}`; }
  // 고르기: i = 0부터의 순번, 'con' = 반대로 보면. quiet면 좁은 화면에서 겹창을 띄우지 않는다
  function open(i, quiet) {
    if (!ST || !ST.cells.length && i !== 'con') return;
    const {el, cells, N} = ST, con = i === 'con'; if (!con) { if (!Number.isInteger(i)) return; i = ((i % cells.length) + cells.length) % cells.length; }
    ST.cur = i; el.querySelectorAll('.hn-l button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.i === String(i))));
    const c = con ? null : cells[i], d = con ? {html: conHtml(ST), refs: []} : paneHtml(c, N, !!window.__bfReturn);
    if (wide()) { const box = el.querySelector('.hn-d'); box.innerHTML = d.html; wire(box, c, d.refs); dress(box); refit(); return; }
    if (quiet) return;
    ST.mode = 'pane'; const P = modal((con ? nav({h: {}, i: 0}, 0) : nav(c, cells.length, 1)) + `<div class="hn-d">${d.html}</div>`, con ? '반대로 보면' : `${c.h.rank || i + 1}위 요약`); wire(P, c, d.refs);
    const a = P.querySelector('.hx-pv'), z = P.querySelector('.hx-nx'); if (a) a.onclick = () => open(i - 1); if (z) z.onclick = () => open(i + 1);
  }
  const openSrc = i => { const c = ST && ST.cells.find(x => x.src === i); if (c) open(c.i); };   // 판에 적힌 자리로 열기(없으면 그대로 둔다)
  function close() {
    if (!ST) return; const m = ST.el.querySelector('.hx-modal'), on = m && m.classList.contains('on');
    if (on && !wide() && ST.mode !== 'pane') { open(ST.cur); return; }   // 좁은 화면: 전문을 닫으면 요약으로
    if (m) m.classList.remove('on'); document.documentElement.classList.remove('hx-lock');
    if (!wide() && window.__bfReturn) { goBack(); return; }
    const b = ST.el.querySelector(`.hn-l button[data-i="${ST.cur}"]`); if (b) b.focus({preventScroll: true});
  }
  const live = () => ST && ST.el.isConnected && ST.el.classList.contains('on');
  if (!window.__hxKeys) { window.__hxKeys = 1;
    addEventListener('keydown', ev => { if (!live() || ev.altKey || ev.ctrlKey || ev.metaKey || ev.isComposing) return; const on = ST.el.querySelector('.hx-modal.on');
      if (ev.key === 'Escape' && on) { ev.preventDefault(); close(); }
      else if ((ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') && ST.cur !== 'con' && (on ? ST.mode === 'pane' : wide() && !(ev.target.closest && ev.target.closest('input,textarea,select,[contenteditable]')))) { ev.preventDefault(); open(ST.cur + (ev.key === 'ArrowLeft' ? -1 : 1)); } });
    addEventListener('hashchange', () => { const m = ST && ST.el.querySelector('.hx-modal.on'); if (m) m.classList.remove('on'); if (/^#hot/.test(location.hash) || m) document.documentElement.classList.remove('hx-lock');
      if (!/^#hot/.test(location.hash)) window.__bfReturn = null; });
    let rz, was = wide(); addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (!live()) return; if (wide() !== was) { was = wide(); const m = ST.el.querySelector('.hx-modal.on'); if (m) { m.classList.remove('on'); document.documentElement.classList.remove('hx-lock'); } open(ST.cur, true); } else refit(); }, 200); });
  }
  function show(el, e, headHtml) {
    const F = e.front || {}, N = e.nums || {}, H0 = (Array.isArray(F.hot) ? F.hot : []).map((h, src) => ({h, src})).filter(({h}) => h && typeof h === 'object' && !Array.isArray(h)), C = F.contra;
    if (H0.length > MAXN) console.warn(`[핫이슈] ${H0.length}건 — 최대 ${MAXN}건만 보임`);
    const cells = cellsOf(H0.slice(0, MAXN)), ct = C ? (typeof C === 'string' ? C : C.text || '') : '', cw = C && typeof C === 'object' ? C.would_show || '' : '';
    ST = {el, e, cells, N, cur: 0, ct, cw, mode: ''}; document.documentElement.classList.remove('hx-lock');
    el.innerHTML = `${headHtml || ''}${cells.length ? `<div class="hn"><nav class="hn-l" aria-label="핫이슈 ${cells.length}">${cells.map(c => rowHtml(c, N)).join('')}${ct || cw ? '<button type="button" class="con" data-i="con" aria-pressed="false"><span>반대로 보면</span><span>›</span></button>' : ''}</nav><article class="hn-d" aria-live="polite"></article></div>` : '<div class="empty">오늘 판에는 핫이슈가 없습니다.</div>'}`;
    el.querySelectorAll('.hn-l button').forEach(b => { b.onclick = () => { if (b.dataset.i !== String(ST.cur)) window.__bfReturn = null; open(b.dataset.i === 'con' ? 'con' : +b.dataset.i); }; });
    if (cells.length) open(0, true);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(refit);
  }
  window.BRIEF_HOT = {show, open, openSrc, close};
})();
