/* 석스 브리프 — 핫이슈 탭 (12/12 석스님 단순화: 핫이슈 8을 한 쪽 격자로, 누르면 짧은 상세가 겹쳐 뜸)
   12/12 15:58 석스님: 격자는 늘 앞 8건(4×2)만, 9~12위는 격자 아래 '그 밖의 핫이슈' 줄에 순위·제목·갈래 칩만(누르면 같은 상세, ←→는 1~12위 전체). 최대 12건.
   계획서 core/council/2026-12-12-brief-simplify/final.md 3절 · 본보기 core/council/2026-12-12-infographic/ref.png
   판 칸: front.hot[i].grid{title,big,big_label,one,dir?,by?} · front.hot[i].short{core,lines[{t,ref{p,s}}],caution,next} · front.contra{text,would_show}
   새 칸이 없는 옛 판: 격자는 title·numrow[0]·meaning 첫 문장으로, 상세는 app.js hotItem(옛 본문 그대로).
   12/12 16:56 석스님(3차): 카드 글은 3줄 안팎 — grid.one의 첫 문장만(자르지 않고 문장 단위), one 전문은 상세 머리에 한 번.
   카드는 글 높이만큼만, '반대로 보면' 띠가 남는 높이를 다 갖고 머리에 작은 꼬리표 탭, 글은 띠 전체 폭. 9위 아래는 제목만 한 줄에 이어서.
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
  function cellsOf(H, C) {
    const cells = H.map((h, i) => {
      const g = h.grid || {}, nr = numrowOf(h), oneAll = meanStr(g.one).trim();
      return {h, i, nr, old: !h.grid,
        title: g.title || h.title || '',
        big: g.big || (nr[0] && nr[0].tok) || '',
        label: g.big_label || (g.big ? '' : (nr[0] && nr[0].label) || ''),
        one: firstSent(oneAll || h.meaning), oneAll,
        dir: g.dir || '', by: g.by || g.judge || ''};
    });
    // 같은 숫자 두 번 금지(WORK.md·계획서 3절 '8칸끼리, 아래 띠와도'): 제목·한 문장·반대로 보면 띠에 이미 나온 숫자와 앞 칸 큰 숫자를 피해 numrow 다음 칸으로
    const used = new Set(toks((C && C.text) + ' ' + (C && C.would_show)));
    const grid = cells.slice(0, GRID);   // 격자 8칸만 — 9~12위는 제목만 줄로 나와 큰 숫자가 없음(12/12 GPT안 app-review-2 low)
    grid.forEach(c => { toks(c.title).concat(toks(c.one)).forEach(k => used.add(k)); });
    grid.forEach(c => {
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
  function chipsOf(h, noSec) {
    const ax = [].concat(h.axis || h.axes || []).filter(Boolean), off = h.off_axis ?? !ax.length;
    return (off ? `<span class="bf-chip win">창문${h.window && WIN[h.window] ? ' · ' + WIN[h.window] : ''}</span>` : '') +
      ax.map(a => `<span class="bf-chip ax-${esc(a)}">${esc(AX[a] || a)}</span>`).join('') +
      (h.sector && !noSec ? `<span class="hx-sec">${esc(h.sector)}</span>` : '');
  }
  // 큰 숫자 + 이름. 방향색: 편집장이 dir(up·down — 오르면 나쁜 지표는 거꾸로 적음)을 주면 그대로, 없으면 보이는 부호(+·−)대로
  function bigBox(c, N, cl) {
    if (!c.big) return '';
    const h = fillNums(c.big, N).replace(/ tabindex="0"/g, '');
    let dc = c.dir === 'up' ? ' up' : c.dir === 'down' ? ' down' : '';
    if (!c.dir) { const t = h.replace(/<[^>]+>/g, '').trim(); dc = /^\+/.test(t) ? ' up' : /^[−-]/.test(t) ? ' down' : ''; }
    return `<div class="${cl}"><span class="hx-big num${dc}">${h}</span>${c.label ? `<span class="hx-bl" data-textfit="off">${esc(c.label)}</span>` : ''}</div>`;
  }
  function cellHtml(c, N) {
    const s = c.h.short, n = s ? shortLines(s).length : 0;
    const bigH = bigBox(c, N, 'hx-bigw');
    return `<div class="hx-cell" role="button" tabindex="0" data-i="${c.i}" aria-label="${esc((c.h.rank || c.i + 1) + '위 ' + (c.title || '') + ' 자세히')}">
      <div class="hx-row1"><b class="hx-rk">${esc(c.h.rank || c.i + 1)}</b><span class="hx-chips">${chipsOf(c.h)}</span>${c.by ? `<span class="hx-by">판정 ${esc(c.by)}</span>` : ''}<span class="hx-more">${n ? `근거 ${n} · ` : ''}자세히 ›</span></div>
      <h3 class="hx-t" data-textfit="off">${esc(c.title)}</h3>
      ${bigH}
      ${c.one ? `<p class="hx-one">${fillNums(c.one, N).replace(/ tabindex="0"/g, '')}</p>` : ''}
    </div>`;
  }

  // 9~12위 — 순위·제목만 한 줄에 이어 씀(넘치면 그 줄 안에서 두 줄까지 흐름, 갈래 칩·큰 숫자·한 문장은 상세에서)
  function etcHtml(cs) {
    if (!cs.length) return '';
    return `<section class="hx-etc" aria-label="그 밖의 핫이슈"><span class="hx-ek">그 밖의 핫이슈</span><ul class="hx-el">${cs.map(c =>
      `<li><button type="button" class="hx-ei" data-i="${c.i}" aria-label="${esc((c.h.rank || c.i + 1) + '위 ' + (c.title || '') + ' 자세히')}"><b class="hx-rk">${esc(c.h.rank || c.i + 1)}</b><span class="hx-et" data-textfit="off">${esc(c.title)}</span></button></li>`).join('')}</ul></section>`;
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
  function srcHtml(h, ref, N) {
    const ps = [].concat(ref.p ?? []).filter(x => x !== '' && x != null), ss = [].concat(ref.s ?? []).filter(x => x !== '' && x != null);
    const src = h.src || [];
    const paras = ps.map(p => paraOf(h, p)).filter(Boolean);
    const list = ss.map(i => src[+i]).filter(Boolean);
    // 글자 맞춤(textfit data-all)이 상자 사이 빈칸을 글로 잡지 않게 사이 공백 없이 잇는다
    return '<div class="hx-orig">' +
      (paras.length ? '<p class="hx-ol">원문</p>' + paras.map(t => lines(t).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')).join('') : '') +
      (list.length ? '<p class="hx-ol">출처</p><ul class="hx-srcs">' + list.map(x => `<li>${x.url ? `<a href="${esc(x.url)}" target="_blank" rel="noopener">${esc(x.name || x.url)}</a>` : esc(x.name || '')}</li>`).join('') + '</ul>' : '') +
      (!paras.length && !list.length ? '<p class="hx-ol">원문 자리를 찾지 못했다</p>' : '') + '</div>';
  }
  function detailHtml(c, N, all) {
    const h = c.h, s = h.short, nav = `<div class="hx-nav"><button type="button" class="hx-pv" aria-label="앞 순위">‹</button><span>${esc(h.rank || c.i + 1)} / ${all}</span><button type="button" class="hx-nx" aria-label="다음 순위">›</button><button type="button" class="hx-x" aria-label="닫기">×</button></div>`;
    const L = s ? shortLines(s) : [];
    if (!s || !(L.length || [s.core, s.caution, s.next].some(hasText))) return `${nav}<div class="hx-old">${hotItem(h, c.i, N).replace(/<details class="bf-hot"\s*(?:open)?\s*>/, '<details class="bf-hot" open>')}</div>`;   // short가 비었으면({}·빈 글) 옛 본문
    let no = 0; const refs = [];
    const mark = x => { const r = refOf(x); if (!r) return ''; refs.push(r); const k = no++; return ` <button type="button" class="hx-ref" data-r="${k}" aria-expanded="false" aria-label="원문 ${k + 1}번">${CIRC(k)}</button>`; };
    const block = (x, cl, lab) => { if (!hasText(x)) return ''; const t = txt(x); return `<div class="hx-blk ${cl}">${lab ? `<p class="hx-lab">${lab}</p>` : ''}<p data-g>${fillNums(t, N)}${mark(x)}</p></div>`; };
    const html = `${nav}<article class="hx-d">
      <p class="hx-row1"><b class="hx-rk">${esc(h.rank || c.i + 1)}</b><span class="hx-chips">${chipsOf(h)}</span></p>
      <h2 class="hx-dt">${esc(h.title || c.title || '')}</h2>
      ${c.oneAll ? `<p class="hx-lead" data-g>${fillNums(c.oneAll, N)}</p>` : ''}
      ${bigBox(c, N, 'hx-dbig')}
      ${hasText(s.core) ? `<p class="hx-core" data-g><strong>${fillNums(txt(s.core), N)}</strong>${mark(s.core)}</p>` : ''}
      ${L.length ? `<ul class="hx-lines">${L.map(x => `<li><span data-g>${fillNums(txt(x), N)}</span>${mark(x)}</li>`).join('')}</ul>` : ''}
      ${block(s.caution, 'hx-cau', '반대·주의')}
      ${block(s.next, 'hx-next', '다음에 볼 것')}
    </article>`;
    return {html, refs};
  }

  /* ---------- 그리기 ---------- */
  let ST = null;   // 지금 화면 상태 {el, e, cells, N, cur}
  function open(i) {
    if (!ST || !ST.el.classList.contains('on') || !ST.cells.length || !Number.isInteger(i)) return;
    const {el, cells, N} = ST; i = ((i % cells.length) + cells.length) % cells.length; ST.cur = i;
    let m = el.querySelector('.hx-modal');
    if (!m) { m = document.createElement('div'); m.className = 'hx-modal'; m.innerHTML = '<div class="hx-panel" role="dialog" aria-modal="true" tabindex="-1"></div>'; el.appendChild(m);
      m.addEventListener('click', ev => { if (ev.target === m) close(); }); }
    const P = m.querySelector('.hx-panel'), d = detailHtml(cells[i], N, cells.length);
    const refs = typeof d === 'string' ? [] : d.refs;
    P.innerHTML = typeof d === 'string' ? d : d.html; P.scrollTop = 0;
    P.setAttribute('aria-label', `${cells[i].h.rank || i + 1}위 자세히`);
    P.querySelector('.hx-x').onclick = close;
    if (window.__bfReturn) { const x = P.querySelector('.hx-x'); x.setAttribute('aria-label', '닫고 총평으로'); x.insertAdjacentHTML('beforebegin', '<button type="button" class="hx-back">‹ 총평</button>'); P.querySelector('.hx-back').onclick = close; }
    P.querySelector('.hx-pv').onclick = () => open(i - 1);
    P.querySelector('.hx-nx').onclick = () => open(i + 1);
    P.querySelectorAll('.hx-ref').forEach(b => b.onclick = ev => {
      ev.stopPropagation(); const k = +b.dataset.r, host = b.closest('li,.hx-blk,.hx-core');
      const had = host.nextElementSibling && host.nextElementSibling.classList.contains('hx-origw') && host.nextElementSibling.dataset.r === String(k);
      P.querySelectorAll('.hx-origw').forEach(x => x.remove()); P.querySelectorAll('.hx-ref').forEach(x => { x.setAttribute('aria-expanded', 'false'); x.classList.remove('on'); });
      if (had) return;
      const w = document.createElement(host.tagName === 'LI' ? 'li' : 'div'); w.className = 'hx-origw'; w.dataset.r = k;
      w.innerHTML = srcHtml(cells[i].h, refs[k] || {}, N); host.after(w); b.setAttribute('aria-expanded', 'true'); b.classList.add('on');
      if (typeof gloss === 'function') gloss(w); if (typeof mvBind === 'function') mvBind(w, N, ST.e.asof);
      w.scrollIntoView({block: 'nearest'});
    });
    m.classList.add('on'); document.documentElement.classList.add('hx-lock');
    if (typeof gloss === 'function') gloss(P); if (typeof mvBind === 'function') mvBind(P, N, ST.e.asof);
    P.focus({preventScroll: true});
  }
  function close() {
    if (!ST) return; const m = ST.el.querySelector('.hx-modal'); if (m) m.classList.remove('on');
    document.documentElement.classList.remove('hx-lock');
    const R = window.__bfReturn; if (R) { window.__bfReturn = null; window.__bfRestore = R; location.hash = R.hash; return; }   // 총평 근거에서 왔으면 읽던 자리로(14번)
    const b = ST.el.querySelector(`.hx-cell[data-i="${ST.cur}"],.hx-ei[data-i="${ST.cur}"]`); if (b) b.focus({preventScroll: true});
  }
  const isOpen = () => ST && ST.el.isConnected && ST.el.classList.contains('on') && ST.el.querySelector('.hx-modal.on');
  if (!window.__hxKeys) { window.__hxKeys = 1;
    addEventListener('keydown', ev => { if (!isOpen()) return;
      if (ev.key === 'Escape') { ev.preventDefault(); close(); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); open(ST.cur - 1); }
      else if (ev.key === 'ArrowRight') { ev.preventDefault(); open(ST.cur + 1); } });
    addEventListener('hashchange', () => { const m = ST && ST.el.querySelector('.hx-modal.on'); if (m) m.classList.remove('on'); document.documentElement.classList.remove('hx-lock');
      if (!/^#hot/.test(location.hash)) window.__bfReturn = null; });
  }

  // 한 쪽 틀(넓은 화면 고정 높이): 카드는 글 높이만큼, 띠가 나머지를 가짐. 카드만으로 틀을 넘거나 띠가 최소 높이도 못 받으면 높이를 풀어 아래로 쌓는다(글은 자르지 않음)
  function fitCheck(el) {
    const w = el.querySelector('.hx-wrap'); if (!w || !el.classList.contains('on')) return;
    w.classList.remove('hx-free');
    const cb = w.querySelector('.hx-cb');
    if (w.scrollHeight > w.clientHeight + 2 || (cb && getComputedStyle(w).height !== 'auto' && cb.clientHeight < 90 && cb.scrollHeight > cb.clientHeight + 2)) { w.classList.add('hx-free'); console.warn('[핫이슈] 칸 글이 넘쳐 한 쪽 높이를 풂'); }
  }
  let rzT = null; addEventListener('resize', () => { clearTimeout(rzT); rzT = setTimeout(() => ST && fitCheck(ST.el), 300); });
  const GRID = 8, MAXN = 12;
  function show(el, e, headHtml) {
    const F = e.front || {}, N = e.nums || {}, H0 = (Array.isArray(F.hot) ? F.hot : []).filter(h => h && typeof h === 'object' && !Array.isArray(h)), C = F.contra;
    if (H0.length > MAXN) console.warn(`[핫이슈] ${H0.length}건 — 최대 ${MAXN}건만 보임`);
    const H = H0.slice(0, MAXN);
    const cells = cellsOf(H, C && typeof C === 'object' ? C : {text: C});
    ST = {el, e, cells, N, cur: 0};
    const ct = C ? (typeof C === 'string' ? C : C.text || '') : '', cw = C && typeof C === 'object' ? C.would_show || '' : '';
    document.documentElement.classList.remove('hx-lock');
    el.innerHTML = `<div class="hx-wrap${cells.length > GRID ? ' hx-has-etc' : ''}">
      <div class="hx-top">${headHtml || ''}<p class="hx-cap">핫이슈 ${cells.length} — 오늘 시장을 움직인 일</p></div>
      ${cells.length ? `<div class="hx-grid">${cells.slice(0, GRID).map(c => cellHtml(c, N)).join('')}</div>` : '<div class="empty">오늘 판에는 핫이슈가 없다.</div>'}
      ${etcHtml(cells.slice(GRID))}
      ${ct || cw ? `<section class="hx-contra" aria-label="반대로 보면"><span class="hx-ck">반대로 보면</span>
        <div class="hx-cb" tabindex="0">${lines(ct).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}${cw ? `<p class="hx-would" data-g><b>반론이 맞으려면</b> ${fillNums(cw, N)}</p>` : ''}</div></section>` : ''}
    </div>`;
    fitCheck(el); setTimeout(() => { if (ST && ST.cells === cells) fitCheck(el); }, 700);
    el.querySelectorAll('.hx-ei').forEach(b => { b.onclick = () => open(+b.dataset.i); });
    el.querySelectorAll('.hx-cell').forEach(b => { b.onclick = () => open(+b.dataset.i); b.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); open(+b.dataset.i); } }; });
  }
  window.BRIEF_HOT = {show, open, close};
})();
