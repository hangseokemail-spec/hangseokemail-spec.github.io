/* 석스 공용 글자 맞춤 — 양쪽 정렬 + 줄마다 글자 사이 고르게 (2026-12-10 석스님 "양쪽 정렬에만 신경쓰면 안되고.. 글자간 간격을 어느정도 비슷하게 맞춰.. 앞으로 모든글 적용")
   규칙 core/WRITING.md 3절 '문단 짜임', 쓰는 법 core/ui/README.md.

   붙이기:  <script src="/core/ui/textfit.js?v=1" defer></script>      기본으로 p·li·dd·blockquote·.j·[data-textfit] 를 다듬는다.
     data-sel=".note,.why"   div 같은 다른 본문 자리 더하기        data-skip="#pop,.tile"   건드리지 않을 자리
     data-nowrap="all"       끊기면 안 되는 덩어리(S&P 500·12월 9일)를 제목·표까지 화면 전체에서 묶음(기본은 다듬는 문단 안에서만)
     data-chars=".sm"        낱말이 아니라 글자에서 줄을 바꾸는 자리(가판대 카드 요약처럼 아주 좁은 칸) — 남는 폭이 모두 글자 사이로 간다
     한 자리만 빼려면 그 요소에 data-textfit="off", 전후를 견주려면 주소 끝에 ?textfit=0
     data-all                '모든 글' 모드(12/12 석스님 "브리프 모든 부분 자간 조정, 양쪽 정렬.. 10번도 더 얘기한 거 같아") — 제목·표 칸·요약 줄·
                             글을 직접 가진 div까지 두 줄 넘는 글은 모두 양쪽 정렬 + 자간 맞춤. 짧은 글(50자 안)·왼쪽 정렬 좁은 칸·영어 글도 예외 없이,
                             줄마다 자간 상한 0.12em(기본 0.06em). 가운데·오른쪽 정렬과 한 줄짜리는 그대로.

   하는 일(문단마다): ① 문단 기준 자간을 다섯 단계 가운데서 고름 — 줄마다 필요한 글자 사이가 서로 가장 비슷해지는 값
     ② 줄마다 남는 폭의 95%까지를 그 줄 글자 수로 나눠 자간에 더함(상한 0.06em) ③ 나머지만 justify가 낱말 사이에
     ④ 마지막 줄·<br> 앞 줄·50자 안 문단·가운데 정렬·아주 좁은 칸은 그대로.
   낱말이 아니라 '한 줄에 이어진 글'만 <tf-l>로 감싼다 — 화면 읽기·찾기·복사에 영향이 없고 앱의 span 꾸밈에도 안 걸린다.
   감싼 뒤 줄이 달라지면(높이가 바뀌면) 그 문단은 감싸기를 되돌린다. 바뀐 문단만 다시 한다(폭·글·글꼴이 같으면 건너뜀). */
(() => {
  if (window.TextFit) return;
  const D = (document.currentScript || {dataset: {}}).dataset;
  const OFF = /[?&]textfit=0\b/.test(location.search) || typeof ResizeObserver !== 'function';
  const ALL = D.all != null && D.all !== 'false' && D.all !== '0';
  const SEL = 'p,li,dd,blockquote,.j,[data-textfit]' + (ALL ? ',h1,h2,h3,h4,h5,h6,dt,summary,td,th,caption,figcaption,div,section,article,aside,header,footer,label' : '') + (D.sel ? ',' + D.sel : '') + (D.chars ? ',' + D.chars : '');
  const SKIP = 'svg,pre,code,button,select,option,textarea,input,nav,script,style,math,.katex,mjx-container,[contenteditable],[data-textfit="off"]' + (D.skip ? ',' + D.skip : '');
  const STEP = [0, -0.01, 0.01, -0.02, 0.02], LO = -0.035, CAP0 = ALL ? 0.12 : 0.06, USE = 0.95, MINCH = ALL ? 8 : 50;
  // '모든 글' 모드: 글을 직접 가진 상자만(안에 블록만 든 껍데기 div는 빼고)
  const INL = /^(B|I|EM|STRONG|SPAN|A|SMALL|SUP|SUB|MARK|ABBR|Q|U|S|TIME|DATA|BDI|FONT|CITE|DFN|KBD|VAR|TF-N|TF-L|TF-J)$/;
  const own = el => { if (!ALL || !/^(DIV|SECTION|ARTICLE|ASIDE|HEADER|FOOTER|LABEL|TD|TH)$/.test(el.tagName)) return true;
    for (let n = el.firstChild; n; n = n.nextSibling) { if (n.nodeType === 3 ? /\S/.test(n.data) : n.nodeType === 1 && INL.test(n.tagName) && /\S/.test(n.textContent)) return true; } return false; };

  const css = document.createElement('style');
  css.textContent = 'tf-n{white-space:nowrap}tf-j::before{content:"\\2060"}@media print{tf-l{letter-spacing:inherit!important}}';
  (document.head || document.documentElement).appendChild(css);

  /* ---------- 끊기면 안 되는 덩어리 ---------- */
  const NW = /S&P\s?500|S&P\s?동일가중|나스닥\s?(?:100|종합)|러셀\s?2000|다우\s?존스|[−\-+]?\$?\d[\d,]*(?:\.\d+)?\s?(?:%p|%|bp|pt|배|달러|원|GW|MW|TB|GB|nm|만\s?명|억\s?달러|조\s?원)|\d{1,2}\/\d{1,2}(?:\(\S\))?|\d{4}년\s\d{1,2}월(?:\s\d{1,2}일)?|\d{1,2}월\s\d{1,2}일/g;
  const NWSKIP = 'tf-n,tf-l,.nw,.num,b.n,' + SKIP + (D.chars ? ',' + D.chars : '');
  function nowrap(root) {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), nodes = [];
    while (w.nextNode()) { NW.lastIndex = 0; if (NW.test(w.currentNode.data)) nodes.push(w.currentNode); }
    for (const node of nodes) {
      if (!node.parentElement || node.parentElement.closest(NWSKIP)) continue;
      const t = node.data, hit = []; let m; NW.lastIndex = 0;
      while ((m = NW.exec(t))) {
        if (!/\s|\//.test(m[0])) continue;   // 띄어쓰기·빗금이 없는 덩어리는 원래 안 끊긴다
        if (/^\d{1,2}\/\d/.test(m[0]) && (/[\d./]/.test(t[m.index - 1] || '') || /[\d/]/.test(t[m.index + m[0].length] || ''))) continue;   // 2026/12/10·100/200의 일부는 날짜가 아님
        let e = m.index + m[0].length; const tl = (t.slice(e).match(/^[가-힣.,!?:;%)\]’”'"]{1,6}(?=[\s]|$)/) || [''])[0]; hit.push([m.index, e + tl.length]);   // 바로 붙은 조사·부호까지
      }
      for (const [s, e] of hit.reverse()) put('tf-n', node, s, e);
    }
  }
  // 부호 뒤 조사 — '값)은'·"'두 번 더'를"이 줄 끝에서 갈라지지 않게. 글과 꾸밈 요소의 경계(<b>−3.1%</b>다)에는 글자로 안 잡히는 이음표 <tf-j>를 둔다
  const JOSA = /[^\s]*[%)\]」』'"’”][가-힣][^\s]*/g, LET = /[가-힣A-Za-z0-9]/, tail = t => (t.match(/[^\s]*$/) || [''])[0], head = t => (t.match(/^[^\s]*/) || [''])[0];
  function josa(el, most = 18) {
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), N = []; while (w.nextNode()) N.push(w.currentNode);
    for (const node of N) { if (node.parentElement.closest(NWSKIP)) continue; const hit = []; let m; JOSA.lastIndex = 0; while ((m = JOSA.exec(node.data))) if (m[0].length <= most) hit.push([m.index, m.index + m[0].length]); for (const [s, e] of hit.reverse()) put('tf-n', node, s, e); }
    for (const k of el.querySelectorAll('*')) {
      if (/^(BR|WBR|TF-J|TF-L|IMG|SVG)$/i.test(k.tagName) || k.closest('svg')) continue; const t = k.textContent; if (!t) continue;
      for (const side of ['nextSibling', 'previousSibling']) { const n = k[side]; if (!n || n.nodeType !== 3 && (n.nodeType !== 1 || !/^TF-[NL]$/.test(n.tagName) && side === 'previousSibling')) continue;
        const a = tail(side === 'nextSibling' ? t : n.textContent), b = head(side === 'nextSibling' ? n.textContent : t); if (!a || !b || a.length + b.length > most + 6 || LET.test(a[a.length - 1]) && LET.test(b[0])) continue;
        k.parentNode.insertBefore(document.createElement('tf-j'), side === 'nextSibling' ? k.nextSibling : k); }
    }
  }
  function put(tag, node, s, e) {
    if (e < node.length) node.splitText(e);
    const mid = s > 0 ? node.splitText(s) : node, box = document.createElement(tag);
    mid.parentNode.insertBefore(box, mid); box.appendChild(mid); return box;
  }

  const room = s => Math.min(USE * s, s - 1.2);   // 자간에 줄 몫 — 감싸면서 생기는 소수점 어긋남 1px은 남긴다

  /* ---------- 재기 ---------- */
  const num = x => parseFloat(x) || 0, isInline = d => d === 'inline' || d === 'contents' || d === 'ruby';
  const isAtom = d => /^inline-|math/.test(d), outFlow = c => c.position === 'absolute' || c.position === 'fixed';
  const shown = el => el.checkVisibility ? el.checkVisibility() : el.offsetParent !== null;
  const range = document.createRange();

  // 가로 줄(flex·grid)로 짠 li처럼 글이 안쪽 div에 든 자리 — 그 안의 글 덩이를 찾아 낸다
  const blockish = k => { const d = getComputedStyle(k); return d.display !== 'none' && !isInline(d.display) && !isAtom(d.display) && !outFlow(d) && !/table/.test(d.display); };
  function inner(el, out, deep = 0) {
    const row = /flex|grid/.test(getComputedStyle(el).display);
    for (const k of el.children) { if (k.matches(SEL) || k.matches(SKIP) || (k.textContent || '').trim().length < MINCH || !row && !blockish(k)) continue; out.add(k); if (deep < 4 && k.children.length) inner(k, out, deep + 1); }
  }
  // 다듬을 문단 하나의 성질 — 아니면 null
  function probe(el) {
    if (!el.isConnected || !el.offsetWidth || !shown(el) || el.closest(SKIP)) return null;
    const c = getComputedStyle(el), chars = !!D.chars && el.matches(D.chars); if (/flex|grid|box/.test(c.display) || c.display === 'none' || isInline(c.display) || isAtom(c.display) || /^table(?!-cell|-caption)/.test(c.display)) return null;
    if (!/^(start|left|justify)$/.test(c.textAlign) || c.direction === 'rtl' || !/^(normal|break-spaces)$/.test(c.whiteSpace) && /nowrap|pre/.test(c.whiteSpace)) return null;
    const fs = num(c.fontSize), pad = num(c.paddingLeft) + num(c.paddingRight), fr = el.getClientRects(), bw = num(c.borderLeftWidth) + num(c.borderRightWidth);
    const full = (fr.length > 1 ? fr[0].width - bw : el.clientWidth) - pad; let W = full, cn = 1, cg = 0;   // clientWidth는 테두리를 뺀 폭
    if (c.columnCount !== 'auto' || c.columnWidth !== 'auto') { cg = c.columnGap === 'normal' ? fs : num(c.columnGap); const most = c.columnWidth === 'auto' ? 99 : Math.max(1, Math.floor((W + cg) / (num(c.columnWidth) + cg))); cn = Math.min(most, c.columnCount === 'auto' ? 99 : +c.columnCount); W = (W - cg * (cn - 1)) / cn; }
    const was = c.textAlign === 'justify'; if (W < fs * (ALL ? 6 : was ? 8 : 15)) return null;
    const auto = ALL && !chars && W < fs * 26 && fs <= 15 && !/^H\d$/.test(el.tagName) && /[가-힣]/.test(el.textContent);   // '모든 글' 모드의 아주 좁은 칸(달력 칸 등): 낱말 사이가 벌어지지 않게 글자에서 줄을 바꾼다(숫자·단위 덩어리는 묶은 채)
    let kids = false; for (const k of el.children) { const d = getComputedStyle(k); if (d.display !== 'none' && !isInline(d.display) && !isAtom(d.display) && !outFlow(d) && d.float === 'none') { kids = true; break; } }
    if (!was && !ALL) { const t = el.textContent, h = (t.match(/[가-힣\u1100-\u11FF]/g) || []).length; if (h < t.length * .2) return null; }   // 영어 글은 원래 정렬 그대로
    return {el, chars: chars || auto, auto, cap: ALL && W < fs * 24 ? 0.15 : CAP0, was, ind: num(c.textIndent), ow: c.overflowWrap === 'normal', fs, W, full, cn, cg, kids, ls0: num(c.letterSpacing) / fs, lh: num(c.lineHeight) || fs * 1.6, padR: num(c.paddingRight) + num(c.borderRightWidth)};
  }

  // 글을 낱말로 훑는다. run = <br>·안쪽 블록으로 끊긴 한 덩이(마지막 줄은 손대지 않음)
  const CH = /[([{「『《〈‘“]*(?:[A-Za-z0-9$%.,&+\-−/]+|[^ \t\n\r\f\u200b])[)\]}」』》〉’”'".,!?:;…%·]*/g;   // 글자에서 끊을 때의 한 덩이(여는·닫는 부호와 영문·숫자는 붙임)
  function words(p) {
    const out = []; let run = 0, sp = true, nc = 0;
    const walk = (box, ctx) => {
      for (let n = box.firstChild; n; n = n.nextSibling) {
        if (n.nodeType === 3) {
          const t = n.data, re = p.chars && !ctx.nw ? CH : /[^ \t\n\r\f\u200b]+/g; let m, at = 0; re.lastIndex = 0;
          while ((m = re.exec(t))) {
            const len = m[0].length; if (m.index > at) sp = true; const adj = p.chars && !ctx.nw && !sp && out.length > 0 && out[out.length - 1].run === run;
            let ch = len; for (let i = 0; i < len; i++) { const k = m[0].charCodeAt(i); if (k >= 0xD800 && k < 0xDC00) ch--; }
            out.push({node: n, s: m.index, e: m.index + len, ch, fs: ctx.fs, ls: ctx.ls, same: ctx.same, run, adj, glue: !sp && !adj || ctx.nw && m.index > 0 && at > 0, pad: ctx.pr && !n.nextSibling && m.index + len === t.length ? ctx.pr : 0});
            nc += ch; sp = false; at = m.index + len;
          }
          if (t.length > at) sp = true;
        } else if (n.nodeType === 1) {
          if (n.tagName === 'BR') { run++; sp = true; continue; }
          if (n.tagName === 'WBR') { sp = true; continue; }
          const c = getComputedStyle(n); if (c.display === 'none' || outFlow(c) || c.float !== 'none') continue;
          if (isInline(c.display) && n.tagName !== 'IMG' && n.tagName !== 'svg') { const fs = num(c.fontSize); walk(n, {fs, ls: num(c.letterSpacing) / fs, same: ctx.same && Math.abs(num(c.letterSpacing) - p.ls0 * p.fs) < .02, nw: c.whiteSpace === 'nowrap', pr: num(c.paddingRight) + num(c.borderRightWidth) + num(c.marginRight)}); }
          else if (isInline(c.display) || isAtom(c.display)) { out.push({atom: n, ch: 0, fs: p.fs, run, glue: !sp, pad: num(c.marginRight)}); sp = true; }
          else { run++; sp = true; }
        }
      }
    };
    walk(p.el, {fs: p.fs, ls: p.ls0, same: true, nw: false, pr: 0}); p.words = out; p.len = nc;
  }
  function measure(p) {
    const b = p.el.getBoundingClientRect(), f = p.el.getClientRects(); p.h = b.height; p.cols = [];
    if (p.cn > 1) for (let i = 0, l = b.right - p.padR - p.full; i < p.cn; i++) p.cols.push([l + i * (p.W + p.cg), l + i * (p.W + p.cg) + p.W]);   // 문단 자체가 다단
    else for (const r of f) p.cols.push([r.right - p.padR - p.W, r.right - p.padR]);   // 다단 안에서 나뉜 문단은 조각마다
    for (const w of p.words) {
      let r; w.multi = false;
      if (w.atom) r = w.atom.getBoundingClientRect();
      else { range.setStart(w.node, w.s); range.setEnd(w.node, w.e); r = range.getBoundingClientRect(); }
      w.l = r.left; w.r = r.right; w.t = r.top;
      if (!w.atom && r.height > w.fs * 1.9) { const q = range.getClientRects(); if (q.length > 1 && q[q.length - 1].top > q[0].top + w.fs * .5) { w.multi = true; w.l = q[0].left; w.l2 = q[q.length - 1].left; w.t2 = q[q.length - 1].top; w.r1 = q[0].right; w.r = q[q.length - 1].right; } }
    }
  }
  const edge = (p, row) => { if (row.edge) return row.edge; const x = row.ws[0].l + 1; if (p.cols.length < 2) return p.cols[0][1]; for (const c of p.cols) if (x >= c[0] - p.fs && x <= c[1]) return c[1]; return -1e9; };   // 그 줄이 든 단의 오른쪽 끝
  // 옆에 떠 있는 상자(float)가 줄을 좁히는 문단인가 — 그러면 줄마다 오른쪽 끝을 justify로 한 번 펴서 잰다
  // 뜬 상자의 크기가 바뀌면(옆 칸의 접힌 글을 열면) 그 옆 문단의 줄이 달라지므로 다시 다듬는다(12/12)
  const floaters = new Set(), fseen = new WeakSet(); let fro = null;
  const hold = (k, el) => { floaters.add(el); if (fseen.has(k) || typeof ResizeObserver !== 'function') return; fseen.add(k);
    fro = fro || new ResizeObserver(() => { floaters.forEach(x => { if (x.isConnected) { reset(x); q.add(x); } else floaters.delete(x); }); soon(); }); fro.observe(k); };
  function floated(p) {
    const b = p.el.getBoundingClientRect();
    for (let a = p.el, i = 0; a && i < 3; a = a.parentElement, i++) { if (/^inline-block|flex|grid|flow-root$/.test(getComputedStyle(a).display) && a !== p.el) return false;
      for (let k = a.previousElementSibling, n = 0; k && n < 12; k = k.previousElementSibling, n++) if (getComputedStyle(k).float !== 'none') { const q = k.getBoundingClientRect(); hold(k, p.el); if (q.bottom > b.top && q.top < b.bottom && q.width) return true; } }
    for (const k of p.el.children) if (getComputedStyle(k).float !== 'none') { hold(k, p.el); return true; }
    return false;
  }
  function edges(L) {   // [문단] — 왼쪽 정렬로 잰 줄(p.rows)에 실제 오른쪽 끝을 적는다
    for (const p of L) { p.rows = rows(p); set(p.el, 'text-align', 'justify'); set(p.el, 'text-align-last', 'left'); }
    for (const p of L) { p.lw = []; for (const row of p.rows) { const w = row.ws[row.ws.length - 1]; if (!w) { p.lw.push(p.W); continue; } const l = row.ws[0].l; let x = w.r;
      if (w.atom) x = w.atom.getBoundingClientRect().right; else if (!w.multi) { range.setStart(w.node, w.s); range.setEnd(w.node, w.e); x = range.getBoundingClientRect().right; }
      if (!row.last) { row.edge = Math.max(x + w.pad, row.right); p.lw.push(row.edge - l); } else p.lw.push(p.lw.length ? Math.max(p.lw[p.lw.length - 1], 1) : p.W); } }
    for (const p of L) set(p.el, 'text-align', 'left');
  }
  // 지금 화면의 줄: [{ws, right}] — 같은 run에서 왼쪽 자리가 되돌아가면 새 줄
  function rows(p) {
    const out = []; let row = null, prev = null;
    for (const w of p.words) {
      if (!row || w.run !== prev.run || w.l < prev.r - p.fs * .5 || w.t < prev.t - p.lh * .9 || w.fs === prev.fs && !w.atom && !prev.atom && w.t > prev.t + p.lh * .7) { if (row && w.run === prev.run) row.last = false; out.push(row = {ws: [], right: 0, last: true}); }
      row.ws.push(w); row.right = Math.max(row.right, (w.multi ? w.r1 : w.r) + w.pad);
      if (w.multi) { row.last = false; out.push(row = {ws: [], right: w.r + w.pad, last: true, cut: 1}); }
      prev = w.multi ? {...w, l: w.l2, t: w.t2} : w;
    }
    return out;
  }

  /* ---------- 문단 기준 자간 고르기: 줄바꿈을 셈으로 흉내 내어 '줄마다 필요한 글자 사이'가 가장 고른 값 ---------- */
  function pick(p) {
    const ws = p.words, gs = [];
    for (let i = 1; i < ws.length; i++) { const g = ws[i].l - ws[i - 1].r; ws[i].g = !ws[i].glue && !ws[i].adj && ws[i].run === ws[i - 1].run && ws[i].l > ws[i - 1].l && g >= 0 ? g : null; if (ws[i].g != null) gs.push(g); }
    gs.sort((a, b) => a - b); const sp = gs.length ? gs[gs.length >> 1] : p.fs * .25; p.sp = sp;
    let best = null, n0 = 0;
    for (const d of STEP) {
      if (d && p.ls0 + d < LO) continue;
      const T = [], G = []; let x = 0, ch = 0, gaps = 0, run = -1, lastW = 0, n = 0;
      const Wk = () => p.lw ? p.lw[Math.min(n, p.lw.length - 1)] : p.W;
      const close = () => { const s = Math.max(0, Wk() - x), e = Math.min(p.cap, USE * s / Math.max(1, ch * p.fs)); T.push(d + e); G.push((s - e * ch * p.fs) / Math.max(1, gaps) / p.fs); n++; };
      for (let i = 0; i < ws.length;) {
        let j = i, w = 0, c = 0;   // 안 끊기는 덩어리 하나
        do { const q = ws[j]; w += (q.multi ? q.r - q.l2 + q.r1 - q.l : q.r - q.l) + q.pad + q.ch * d * q.fs + (j > i && !q.glue ? 0 : j > i && q.g ? q.g : 0); c += q.ch; j++; } while (j < ws.length && ws[j].glue && ws[j].run === ws[i].run);
        const adj = ws[i].adj, g = adj ? 0 : (ws[i].g == null ? sp : ws[i].g) + d * p.fs;
        if (ws[i].run !== run) { if (run >= 0) { lastW = x; n++; } run = ws[i].run; x = w + (i ? 0 : p.ind); ch = c; gaps = 0; }
        else if (x + g + w > Wk() + .5) { close(); x = w; ch = c; gaps = 0; }
        else { x += g + w; ch += c + (adj ? 0 : 1); if (!adj) gaps++; }
        i = j;
      }
      lastW = x; n++; if (!d) n0 = n; else if (p.chars && n > n0) continue;   // 높이가 정해진 카드는 줄을 늘리지 않는다
      let cost = Math.abs(d) * 12 + n * .02 + (lastW < p.W * .18 && n > 1 ? .5 : 0);
      if (T.length) { const mt = T.reduce((a, b) => a + b, 0) / T.length, mg = G.reduce((a, b) => a + b, 0) / G.length;
        cost += Math.sqrt(T.reduce((a, b) => a + (b - mt) ** 2, 0) / T.length) * 25 + Math.abs(mt) * 10 + Math.sqrt(G.reduce((a, b) => a + (b - mg) ** 2, 0) / G.length) * 6 + mg * 4 + Math.max(...G) * 1.5; }
      if (!best || cost < best.cost - 1e-6) best = {d, cost, gap: G.length ? Math.max(...G) : 0};
    }
    p.gap = best ? best.gap : 0; return best ? best.d : 0;
  }

  /* ---------- 다듬기 ---------- */
  const done = new WeakMap(); let gen = 0;   // gen = 글꼴이 새로 들어온 차례
  const sigOf = el => el.clientWidth + '|' + getComputedStyle(el).fontSize + '|' + gen + '|' + (shown(el) ? 1 : 0) + '|' + el.textContent;   // 보이는지도 넣음 — 숨어 있을 때 건너뛴 문단을 보일 때 다시 다듬게(12/12 Flow 접힌 칸)
  const set = (el, k, v) => el.style.setProperty(k, v, 'important');
  function undo(el, st) {
    for (const b of st.wraps) if (b.parentNode) { while (b.firstChild) b.parentNode.insertBefore(b.firstChild, b); b.remove(); }
    if (st.wraps.length) el.normalize(); st.wraps = [];
  }
  const PROPS = ['text-align', 'text-align-last', 'text-wrap', 'word-break', 'letter-spacing', 'overflow-wrap'];
  const keep = el => PROPS.map(k => [k, el.style.getPropertyValue(k), el.style.getPropertyPriority(k)]);   // 앱이 요소에 직접 적어 둔 꾸밈
  function reset(el) {
    const st = done.get(el); if (!st) return; undo(el, st); for (const [k] of st.kids || []) if (!done.has(k)) k.style.textAlign = '';
    for (const [k, v, i] of st.own || []) { el.style.removeProperty(k); if (v) el.style.setProperty(k, v, i); } done.delete(el);
  }

  function tune(list) {
    const t0 = performance.now(), P = [];
    const wide = new Set(list); for (const el of list) if (el.isConnected && el.offsetWidth && el.children.length) inner(el, wide);
    for (const el of wide) watch(el, true);
    const todo = [...wide].filter(el => { if (!el.isConnected || !el.offsetWidth) return false; const st = done.get(el); return !(st && st.sig === sigOf(el) && (!st.wraps.length || el.contains(st.wraps[0]) && el.contains(st.wraps[st.wraps.length - 1]))); });
    for (const el of todo) reset(el);
    const short = [], few = el => D.chars && el.matches(D.chars) ? 20 : MINCH;
    for (const el of todo) { const n = (el.textContent || '').trim().length; if (n < few(el)) { if (n > 8 && !el.closest(SKIP)) { const c = getComputedStyle(el); if (c.textAlign === 'justify' && el.offsetHeight > num(c.fontSize) * 2.6) short.push(el); } done.set(el, {sig: sigOf(el), wraps: [], own: keep(el)}); continue; } const p = probe(el); if (p) P.push(p); else done.set(el, {sig: sigOf(el), wraps: []}); }
    if (!ALL) for (const el of short) set(el, 'text-align', 'left');   // 50자 안 글은 늘리지 않는다('모든 글' 모드는 빼고)
    if (!D.nowrap) for (const p of P) if (!p.chars) nowrap(p.el);
    for (const p of P) if (!p.chars) josa(p.el, p.W < p.fs * 24 ? 9 : 18);
    for (const p of P) { p.st = {sig: '', wraps: [], own: keep(p.el), kids: []}; if (p.kids && !p.was) for (const k of p.el.children) if (blockish(k) && !k.style.textAlign) p.st.kids.push([k, getComputedStyle(k).textAlign]); done.set(p.el, p.st); set(p.el, 'text-align', 'left'); set(p.el, 'text-wrap', 'wrap'); if (!p.chars) set(p.el, 'word-break', 'keep-all'); else if (p.auto) set(p.el, 'word-break', 'normal'); if (p.ow) p.el.style.overflowWrap = 'break-word'; }
    for (const p of P) for (const [k, a] of p.st.kids) if (!k.style.textAlign) k.style.textAlign = a;   // 안쪽 덩이는 저마다 하던 정렬 그대로
    for (const p of P) { words(p); if (p.len >= (p.chars ? 20 : MINCH)) { measure(p); p.h0 = p.h; } else p.no = 1; }
    const F = P.filter(p => !p.no && floated(p)); if (F.length) edges(F);
    for (const p of P) if (!p.no) p.d = p.kids ? 0 : pick(p);
    if (!ALL) for (const p of P) if (!p.no && !p.was && p.gap > .55) { p.no = p.plain = 1; p.d = 0; }   // 앱이 왼쪽 정렬로 둔 좁은 칸에서 낱말 사이가 한 글자 가까이 벌어질 바에는 왼쪽 그대로
    for (const p of P) if (p.d) set(p.el, 'letter-spacing', (p.ls0 + p.d).toFixed(4) + 'em');
    for (const p of P) if (p.d) { for (const w of p.words) if (w.same) w.ls = (p.ls0 + p.d) * p.fs / w.fs; measure(p); }   // 물려받은 자간은 px로 온다
    const X = P.filter(p => p.d && p.chars && p.h > p.h0 + 1);   // 셈과 달리 줄이 늘었으면 기준 자간을 되돌림(카드 높이 그대로)
    for (const p of X) p.el.style.removeProperty('letter-spacing');
    for (const p of X) { for (const w of p.words) if (w.same) w.ls = p.ls0 * p.fs / w.fs; p.d = 0; measure(p); }
    const G = F.filter(p => p.d); if (G.length) edges(G);
    let lines = 0;
    for (const p of P) { if (p.no) continue; p.cut = [];
      for (const row of p.rows || rows(p)) { if (row.last || row.cut || !row.ws.length) continue; lines++;
        const seg = []; let cur = null, wt = 0;
        for (const w of row.ws) { if (w.atom || w.multi) { cur = null; continue; } if (cur && cur.node === w.node) { wt += (w.s - cur.e + w.ch) * w.fs; cur.e = w.e; } else { seg.push(cur = {node: w.node, s: w.s, e: w.e, ls: w.ls}); wt += w.ch * w.fs; } }
        const e = wt ? Math.min(p.cap, room(edge(p, row) - row.right) / wt) : 0; if (e < .0015) continue;
        for (const s of seg) p.cut.push({...s, x: e}); } }
    for (const p of P) if (p.kids && !p.no) p.h = p.el.getBoundingClientRect().height;   // 안쪽 문단의 자간이 바뀐 뒤 높이
    for (const p of P) { if (p.no) continue;
      for (let i = p.cut.length - 1; i >= 0; i--) { const c = p.cut[i], b = put('tf-l', c.node, c.s, c.e); b.style.letterSpacing = (c.ls + c.x).toFixed(4) + 'em'; p.st.wraps.push(b); }
    }
    let back = 0;
    for (const p of P) if (p.st.wraps.length && (Math.abs(p.el.getBoundingClientRect().height - p.h) > 1 || p.st.wraps.some(b => b.getClientRects().length > 1))) p.bad = 1;
    for (const p of P) { if (p.bad) { undo(p.el, p.st); back++; p.el.setAttribute('data-tf-back', '1'); } else p.el.removeAttribute('data-tf-back'); if (p.plain) { const o = p.st.own[0]; p.el.style.removeProperty('text-align'); if (o[1]) p.el.style.setProperty(...o); continue; } set(p.el, 'text-align', 'justify'); set(p.el, 'text-align-last', 'left'); }
    for (const p of P) p.st.sig = sigOf(p.el);
    const s = TextFit.stats; s.paras += P.length; s.lines += lines; s.back += back; s.ms += performance.now() - t0; s.runs++; s.lastMs = performance.now() - t0; s.lastN = P.length;
  }

  /* ---------- 언제: 새로 생긴 문단(MutationObserver)·폭이 바뀐 문단(ResizeObserver — 탭 전환·접힌 칸 열기·창 크기)·글꼴 ---------- */
  const q = new Set(), seen = new WeakSet(); let timer = 0, lastRun = 0;
  const soon = (ms = 0) => { if (timer) return; const wait = Math.max(ms, lastRun ? 160 - (performance.now() - lastRun) : 0); timer = setTimeout(() => requestAnimationFrame(flush), Math.max(0, wait)); };
  function flush() {
    timer = 0; if (!q.size) return;
    const H = innerHeight, all = [...q].filter(el => el.isConnected); q.clear();
    let now = all;
    if (all.length > 80) { const pos = all.map(el => { const r = el.getBoundingClientRect(); return r.width && r.bottom > -H && r.top < 2 * H ? 0 : 1; }); now = all.filter((_, i) => !pos[i]).slice(0, 80); if (!now.length) now = all.slice(0, 80); const s = new Set(now); all.forEach(el => { if (!s.has(el)) q.add(el); }); }   // 긴 화면은 보이는 곳부터
    mine(() => { try { tune(now); } catch (e) { console.warn('글자 맞춤', e); } });
    lastRun = performance.now(); if (q.size) soon();
  }
  let hot = new WeakMap(); const wid = new WeakMap();   // 마지막 폭 · 짧은 사이 다시 잰 횟수(옆 칸과 폭을 주고받으며 끝없이 도는 것을 끊는다)
  const calm = el => { const t = performance.now(), h = hot.get(el); if (!h || t - h.t > 3000) { hot.set(el, {t, n: 1}); return true; } return ++h.n <= 6; };
  let vw = innerWidth; addEventListener('resize', () => { if (innerWidth !== vw) { vw = innerWidth; hot = new WeakMap(); } });
  // 짧은 사이 폭이 너무 자주 바뀐 문단은 버리지 않고 잠잠해진 뒤(3.2초) 한 번 더 본다(12/12 — 탭을 바꾼 직후 Desk 글이 안 다듬어지던 것)
  const later = new Set(); let lt = 0;
  const retry = el => { later.add(el); if (!lt) lt = setTimeout(() => { lt = 0; later.forEach(x => { if (x.isConnected) q.add(x); }); later.clear(); soon(); }, 3200); };
  const ro = OFF ? null : new ResizeObserver(es => { for (const e of es) { const w = e.contentRect.width, was = wid.get(e.target); wid.set(e.target, w); if (w && (was == null || Math.abs(was - w) >= 1)) { if (calm(e.target)) q.add(e.target); else retry(e.target); } } if (q.size) soon(); });
  const watch = (el, quiet) => { if (!seen.has(el)) { if (el.closest(SKIP) || !own(el)) return; seen.add(el); if (quiet) wid.set(el, el.clientWidth - num(getComputedStyle(el).paddingLeft) - num(getComputedStyle(el).paddingRight)); ro.observe(el); } else if (!quiet) q.add(el); };
  function scan(root) {
    if (root.nodeType !== 1) return; if (D.nowrap === 'all') nowrap(root);
    if (root.matches(SEL)) watch(root); root.querySelectorAll(SEL).forEach(watch);
  }
  const onMut = ms => {
    const add = new Set();
    for (const m of ms) {
      const t = m.target.nodeType === 1 ? m.target : m.target.parentElement; if (!t || !t.isConnected) continue;
      let host = t.closest(SEL); while (host && !own(host)) host = host.parentElement && host.parentElement.closest(SEL);
      if (host) { if (host.closest(SKIP)) continue; watch(host); q.add(host); if (m.type !== 'childList') continue; }
      for (const n of m.addedNodes) if (n.nodeType === 1) add.add(n); else if (D.nowrap === 'all' && n.nodeType === 3) add.add(t);
    }
    add.forEach(n => { if (n.isConnected && !(n.parentElement && add.has(n.parentElement))) scan(n); });
    mo.takeRecords(); if (q.size) soon();
  };
  const mo = new MutationObserver(onMut), mine = f => { const pre = mo.takeRecords(); if (pre.length) onMut(pre); f(); mo.takeRecords(); };   // 내가 바꾼 기록만 비우고 앱이 바꾼 것은 먼저 챙긴다
  let ft = 0;
  function start() {
    scan(document.body); mo.observe(document.body, {childList: true, subtree: true, characterData: true});
    // 접힌 칸(details)을 열면 안쪽 글을 곧바로 다시 본다 — 폭 감시만으로는 겹친 접힌 칸에서 놓치는 일이 있었다(12/12 Lens)
    // 주소 # 로 탭을 바꾸는 화면(브리프)은 바꾼 뒤 보이는 글을 한 번 더 훑는다
    addEventListener('hashchange', () => setTimeout(() => { document.querySelectorAll(SEL).forEach(el => { if (el.offsetWidth && own(el) && !el.closest(SKIP)) { watch(el, true); q.add(el); } }); soon(); }, 400));
    document.addEventListener('toggle', e => { const d = e.target; if (!d.open || !d.querySelectorAll) return; d.querySelectorAll(SEL).forEach(el => { if (own(el) && !el.closest(SKIP)) { watch(el, true); q.add(el); } }); soon(); }, true);
    const F = document.fonts, again = () => { clearTimeout(ft); ft = setTimeout(() => { gen++; document.querySelectorAll(SEL).forEach(el => { if (el.offsetWidth && own(el)) q.add(el); }); soon(); }, 200); };
    if (F && F.addEventListener) F.addEventListener('loadingdone', again); else if (F && F.ready) F.ready.then(again);
  }
  const TextFit = window.TextFit = {v: 4, on: !OFF, stats: {paras: 0, lines: 0, back: 0, ms: 0, runs: 0, lastMs: 0, lastN: 0}, nowrap,
    run(root = document.body) { if (OFF) return; const a = [...root.querySelectorAll(SEL)].filter(own); if (root.matches(SEL) && own(root)) a.unshift(root); mine(() => tune(a)); }, reset, all: ALL};
  if (!OFF) { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start(); }
})();
