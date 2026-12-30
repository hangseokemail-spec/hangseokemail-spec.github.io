/* 석스 공용 글자 맞춤 — 양쪽 정렬 + 줄마다 글자 사이 고르게 (2026-12-10 석스님 "양쪽 정렬에만 신경쓰면 안되고.. 글자간 간격을 어느정도 비슷하게 맞춰.. 앞으로 모든글 적용")
   규칙 core/WRITING.md 3절 '문단 짜임', 쓰는 법 core/ui/README.md.

   붙이기:  <script src="/core/ui/textfit.js?v=1" defer></script>      기본으로 p·li·dd·blockquote·.j·[data-textfit] 를 다듬는다.
     data-sel=".note,.why"   div 같은 다른 본문 자리 더하기        data-skip="#pop,.tile"   건드리지 않을 자리
     data-nowrap="all"       끊기면 안 되는 덩어리(S&P 500·12월 9일)를 제목·표까지 화면 전체에서 묶음(기본은 다듬는 문단 안에서만)
     data-chars=".sm"        낱말이 아니라 글자에서 줄을 바꾸는 자리(가판대 카드 요약처럼 아주 좁은 칸) — 남는 폭이 모두 글자 사이로 간다
     data-phone="left"       폭 760px까지는 줄을 벌리지 않고 왼쪽 정렬, 낱말에서 줄바꿈(12/24 석스님 아이폰 "글자 깨지는데" — 좁은 칸은 한 줄에 낱말이 서넛이라 양쪽 정렬이 구멍을 만든다)
     data-words              아주 좁은 칸에서도 글자가 아니라 낱말에서 줄을 바꾸고, 그러느라 한 줄이 크게 벌어질 문단은 왼쪽 정렬로 둔다
     한 자리만 빼려면 그 요소에 data-textfit="off", 전후를 견주려면 주소 끝에 ?textfit=0
     data-engine="even"      줄 맞춤을 evenfit.js에 맡긴다(12/27 석스님 "글자정렬 완전 구린대"). 태그 앞에 evenfit.js를 건다. data-even-skip="선택자"는 그 안의 글만 옛 길로(폭이 나중에 줄어드는 칸) 고르기와 다시 하는 때는 이 파일 그대로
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
  const CAPX = D.cap != null && D.cap !== '' && !isNaN(D.cap) ? Number(D.cap) : null;   // data-cap: 줄마다 더하는 자간 상한(석코노미 12/13 '자간은 조금만' — 0.03em). 주면 0.22em 넓히기·박은 줄바꿈 채우기도 끔
  const STEP = [0, -0.01, 0.01, -0.02, 0.02], LO = -0.035, CAP0 = CAPX != null ? CAPX : ALL ? 0.12 : 0.06, USE = 0.95, MINCH = ALL ? 8 : 50;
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
  // 여는 괄호·따옴표 뒤("한 달(/20거래일)"), 소수점 뒤("6./9%"), 닫는 괄호와 마침표 사이: 사파리는 keep-all에서도 여기서 줄을 바꾼다.
  // 앞뒤 한 글자(소수는 그 수)만 묶으므로 자리는 그대로고, 그래서 다듬지 않는 칸(SKIP)까지 화면 전체에 건다
  const GLUE = /[(\[{「『《〈‘“]+[^\s()\[\]{}]|(?:^|[\s(])['"](?=[^\s'"])[^\s]|\d+\.\d+%?[가-힣.,!?)\]’”'"]{0,5}|[^\s][)\]}」』》〉’”'"%…]+[.,!?:;)\]}」』》〉’”%…]/g, OPENER = /[(\[{「『《〈‘“]$/;
  const TAIL = /^[.,!?:;)\]}」』》〉’”%…]{1,3}/;
  const MARKSKIP = 'tf-n,.nb,.nw,svg,pre,code,select,option,textarea,input,script,style,noscript,math,.katex,mjx-container,[contenteditable]';
  function marks(root) {
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), N = [], rows = new Map(), row = p => { if (!rows.has(p)) rows.set(p, /flex|grid/.test(getComputedStyle(p).display)); return rows.get(p); };
    while (w.nextNode()) if (/[(\[{「『《〈‘“'")\]}」』》〉’”%…]|\d\.\d|^[.,!?:;]/.test(w.currentNode.data)) N.push(w.currentNode);
    for (const node of N) {
      const p = node.parentElement; if (!p || p.closest(MARKSKIP) || row(p)) continue; let t = node.data; const hit = [], nx = node.nextSibling; let m; GLUE.lastIndex = 0;
      const pv = node.previousSibling, tl = pv && pv.nodeName === 'TF-N' && pv.lastChild && pv.lastChild.nodeType === 3 && t.match(TAIL);
      if (tl) { pv.lastChild.data += tl[0]; node.data = t = t.slice(tl[0].length); }   // 묶인 덩어리 바로 뒤의 부호는 그 안으로("+10.9%) / ." 막기)
      while ((m = GLUE.exec(t))) { const lead = /^\s/.test(m[0]) ? 1 : 0; if (m[0].length - lead > 1) hit.push([m.index + lead, m.index + m[0].length]); }
      if (OPENER.test(t) && nx && nx.nodeName === 'TF-N' && nx.firstChild && nx.firstChild.nodeType === 3) { nx.firstChild.data = t.slice(-1) + nx.firstChild.data; node.data = t.slice(0, -1); }   // 바로 뒤가 이미 묶인 덩어리면 괄호를 그 안으로
      for (const [s, e] of hit.reverse()) if (e <= node.length) put('tf-n', node, s, e);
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
    const auto = ALL && D.words == null && !chars && W < fs * 26 && fs <= 15 && !/^H\d$/.test(el.tagName) && /[가-힣]/.test(el.textContent);   // '모든 글' 모드의 아주 좁은 칸(달력 칸 등): 낱말 사이가 벌어지지 않게 글자에서 줄을 바꾼다(숫자·단위 덩어리는 묶은 채)
    let kids = false; for (const k of el.children) { const d = getComputedStyle(k); if (d.display !== 'none' && !isInline(d.display) && !isAtom(d.display) && !outFlow(d) && d.float === 'none') { kids = true; break; } }
    if (!was && !ALL) { const t = el.textContent, h = (t.match(/[가-힣\u1100-\u11FF]/g) || []).length; if (h < t.length * .2) return null; }   // 영어 글은 원래 정렬 그대로
    return {el, chars: chars || auto, auto, cap: CAPX != null ? CAPX : ALL && W < fs * 24 ? 0.15 : CAP0, was, ind: num(c.textIndent), ow: c.overflowWrap === 'normal', fs, W, full, cn, cg, kids, ls0: num(c.letterSpacing) / fs, lh: num(c.lineHeight) || fs * 1.6, padR: num(c.paddingRight) + num(c.borderRightWidth)};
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
          if (n.tagName === 'BR') { if (!n.classList.contains('tf-br')) run++; sp = true; continue; }   // tf-br = 줄바꿈 자리 다시 고르기가 넣은 줄바꿈(덩이를 끊지 않음)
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
    if (ALL) {   // '모든 글' 모드: 두 줄에 걸친 낱말(괄호 앞 등 브라우저가 낱말 안에서 끊은 자리)은 끊긴 자리에서 둘로 나눠, 빈칸 없이 끊을 수 있는 두 덩이로 본다
      const out = [];
      for (const w of p.words) {
        if (!w.atom && w.e - w.s > 1) { range.setStart(w.node, w.s); range.setEnd(w.node, w.e); const q = range.getClientRects();
          if (q.length > 1 && q[q.length - 1].top > q[0].top + w.fs * .5) { let lo = 1, hi = w.e - w.s - 1, k = 0;
            while (lo <= hi) { const m = (lo + hi) >> 1; range.setStart(w.node, w.s); range.setEnd(w.node, w.s + m); const z = range.getClientRects(); if (z.length && z[z.length - 1].top <= z[0].top + w.fs * .5) { k = m; lo = m + 1; } else hi = m - 1; }
            if (k > 0 && k < w.e - w.s) { const cnt = s => { let n = 0; for (let i = 0; i < s.length; i++) { const c = s.charCodeAt(i); if (!(c >= 0xD800 && c < 0xDC00)) n++; } return n; }, t1 = w.node.data.slice(w.s, w.s + k), t2 = w.node.data.slice(w.s + k, w.e);
              out.push({...w, e: w.s + k, ch: cnt(t1), pad: 0}, {...w, s: w.s + k, ch: cnt(t2), glue: false, adj: true}); continue; } } }
        out.push(w);
      }
      p.words = out;
    }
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

  /* ---------- 줄바꿈 자리 다시 고르기('모든 글' 모드) ----------
     브라우저는 앞에서부터 꽉 채워 줄을 바꾸므로 긴 낱말 앞에서 줄이 짧게 끝나면 그 줄만 크게 벌어진다.
     낱말은 쪼개지 않고 줄 수는 그대로 두고, 줄마다 더할 자간이 가장 고른 줄바꿈 자리를 셈으로 골라 <br class="tf-br">로 박는다.
     (12/12 석스님 "글자들의 자간을 조금씩 조정해서 보기 좋게 만들어주면 됨") */
  function rebreak(p) {
    const ws = p.words; if (!ws.length || ws.some(w => w.atom || w.multi || w.run !== ws[0].run)) return false;
    const R = rows(p); if (R.length < 2 || R.length > 40) return false;
    const fs = p.fs, W = p.W, sp = p.sp || fs * .25, C = [];
    for (let i = 0; i < ws.length;) { let j = i, w = 0, ch = 0;
      do { const q = ws[j]; w += q.r - q.l + q.pad; if (j > i && Math.abs(q.t - ws[j - 1].t) < fs * .5) w += Math.max(0, q.l - ws[j - 1].r); ch += q.ch; j++; } while (j < ws.length && ws[j].glue);
      C.push({i, w, ch, gb: ws[i].adj ? 0 : sp, gc: ws[i].adj ? 0 : 1}); i = j; }
    const n = C.length, L0 = R.length;
    const firstOf = new Map(C.map((c, k) => [c.i, k]));
    const cur = R.map(r => firstOf.get(ws.indexOf(r.ws[0]))); if (cur.some(k => k == null)) return false;
    const pre = [0], preC = [0], preG = [0], preN = [0]; for (const c of C) { pre.push(pre[pre.length - 1] + c.w); preC.push(preC[preC.length - 1] + c.ch); preG.push(preG[preG.length - 1] + c.gb); preN.push(preN[preN.length - 1] + c.gc); }
    let L = L0; const cost = (a, b, last) => {   // 덩어리 a..b-1을 한 줄로
      const nat = pre[b] - pre[a] + (preG[b] - preG[a + 1]) + (a === 0 ? p.ind : 0); if (nat > W - fs * .3) return Infinity;   // 셈 오차 몫으로 0.3글자 남김
      if (last) return nat < W * .15 && L > 1 ? .002 : 0;
      const e = (W - nat) / ((preC[b] - preC[a] + (preN[b] - preN[a + 1])) * fs);
      return e * e + (e > p.cap ? 4 * (e - p.cap) ** 2 + .01 : 0);
    };
    const now = cur.reduce((s, a, k) => s + cost(a, k + 1 < L ? cur[k + 1] : n, k === L - 1), 0);
    // 줄 수는 그대로(한 줄 더 늘리는 안은 12/12 시험에서 오히려 고르지 않아 뺌 — solve(L0 + 1)을 s1로 되살릴 수 있음)
    const solve = LL => { L = LL; const best = Array.from({length: L + 1}, () => new Float64Array(n + 1).fill(Infinity)), from = Array.from({length: L + 1}, () => new Int32Array(n + 1).fill(-1));
      best[0][0] = 0;
      for (let k = 1; k <= L; k++) for (let b = k; b <= n; b++) { if (k === L && b !== n) continue;
        for (let a = b - 1; a >= k - 1; a--) { if (best[k - 1][a] === Infinity) continue; const c = cost(a, b, k === L); if (c === Infinity) break; const v = best[k - 1][a] + c; if (v < best[k][b]) { best[k][b] = v; from[k][b] = a; } } }
      const brk = []; if (best[L][n] < Infinity) for (let k = L, b = n; k > 0; k--) { const a = from[k][b]; if (k > 1) brk.push(a); b = a; }
      return {v: best[L][n] + (LL > L0 ? .004 * L0 : 0), brk, L: LL}; };
    const s0 = solve(L0), s1 = {v: Infinity}, S = s1.v < s0.v ? s1 : s0; L = S.L;
    if (!(S.v < now * .9 - 1e-5)) return false;
    const brk = S.brk;
    if (L === L0 && brk.slice().reverse().every((a, k) => a === cur[k + 1])) return false;
    for (const a of brk) {   // 뒤에서부터 넣어 앞 낱말 자리가 안 흔들리게(brk는 이미 뒤→앞 순서)
      const w = ws[C[a].i], node = w.node, mid = w.s > 0 ? node.splitText(w.s) : node, br = document.createElement('br');
      br.className = 'tf-br'; mid.parentNode.insertBefore(br, mid); p.st.wraps.push(br); }
    p.L = L; return true;
  }
  function unbreak(p) { for (const b of p.st.wraps.filter(x => x.tagName === 'BR')) b.remove(); p.st.wraps = p.st.wraps.filter(x => x.tagName !== 'BR'); p.el.normalize(); }

  /* ---------- 다듬기 ---------- */
  const done = new WeakMap(); let gen = 0;   // gen = 글꼴이 새로 들어온 차례
  const sigOf = el => el.clientWidth + '|' + getComputedStyle(el).fontSize + '|' + gen + '|' + (shown(el) ? 1 : 0) + '|' + el.textContent;   // 보이는지도 넣음 — 숨어 있을 때 건너뛴 문단을 보일 때 다시 다듬게(12/12 Flow 접힌 칸)
  const set = (el, k, v) => el.style.setProperty(k, v, 'important');
  function undo(el, st) {
    for (const b of st.wraps) if (b.parentNode) { while (b.firstChild) b.parentNode.insertBefore(b.firstChild, b); b.remove(); }
    if (st.wraps.length) el.normalize(); st.wraps = [];
  }
  const PROPS = ['text-align', 'text-align-last', 'text-wrap', 'word-break', 'letter-spacing', 'overflow-wrap'];
  // 앱이 요소에 직접 적어 둔 꾸밈. white-space는 우리가 고치지 않지만 맨 뒤에 함께 적어 둔다: text-wrap을 지우면 브라우저가 white-space:nowrap까지 지워서, 다시 맞출 때 표의 날짜가 두 줄로 꺾였다(12/29)
  const keep = el => { const a = PROPS.map(k => [k, el.style.getPropertyValue(k), el.style.getPropertyPriority(k)]), w = el.style.getPropertyValue('white-space'); if (w) a.push(['white-space', w, el.style.getPropertyPriority('white-space')]); return a; };
  const EVEN = () => D.engine === 'even' && window.EvenFit;
  function reset(el) {
    if (EVEN()) EvenFit.undo(el);
    const st = done.get(el); if (!st) return; undo(el, st); for (const [k] of st.kids || []) if (!done.has(k)) k.style.textAlign = '';
    for (const [k, v, i] of st.own || []) { el.style.removeProperty(k); if (v) el.style.setProperty(k, v, i); } done.delete(el);
  }

  function tune(list) {
    const t0 = performance.now(), P = [];
    const wide = new Set(list); for (const el of list) if (el.isConnected && el.offsetWidth && el.children.length) inner(el, wide);
    for (const el of wide) watch(el, true);
    const todo = [...wide].filter(el => { if (!el.isConnected || !el.offsetWidth || !done.has(el) && el.closest('[data-textfit="off"]')) return false; const st = done.get(el); return !(st && st.sig === sigOf(el) && (!st.wraps.length || el.contains(st.wraps[0]) && el.contains(st.wraps[st.wraps.length - 1]))); });
    for (const el of todo) reset(el);
    const short = [], few = el => D.chars && el.matches(D.chars) ? 20 : MINCH;
    for (const el of todo) { const n = (el.textContent || '').trim().length; if (n < few(el)) { if (n > 8 && !el.closest(SKIP)) { const c = getComputedStyle(el); if (c.textAlign === 'justify' && el.offsetHeight > num(c.fontSize) * 2.6) short.push(el); } done.set(el, {sig: sigOf(el), wraps: [], own: keep(el)}); continue; } const p = probe(el); if (p) P.push(p); else done.set(el, {sig: sigOf(el), wraps: []}); }
    if (!ALL) for (const el of short) set(el, 'text-align', 'left');   // 50자 안 글은 늘리지 않는다('모든 글' 모드는 빼고)
    if (!D.nowrap) for (const p of P) if (!p.chars) nowrap(p.el);
    if (!D.nowrap) for (const p of P) marks(p.el);
    for (const p of P) if (!p.chars) josa(p.el, p.W < p.fs * 24 ? 9 : 18);
    for (const p of P) { p.st = {sig: '', wraps: [], own: keep(p.el), kids: []}; if (p.kids && !p.was) for (const k of p.el.children) if (blockish(k) && !k.style.textAlign) p.st.kids.push([k, getComputedStyle(k).textAlign]); done.set(p.el, p.st); set(p.el, 'text-align', 'left'); set(p.el, 'text-wrap', 'wrap'); if (!p.chars) set(p.el, 'word-break', 'keep-all'); else if (p.auto) set(p.el, 'word-break', 'normal'); if (p.ow) p.el.style.overflowWrap = 'break-word'; }
    for (const p of P) for (const [k, a] of p.st.kids) if (!k.style.textAlign) k.style.textAlign = a;   // 안쪽 덩이는 저마다 하던 정렬 그대로
    if (EVEN()) {   // 문단마다 줄바꿈과 벌어짐을 셈으로 고르게(evenfit.js). 안에 다른 덩이가 든 글과 옆에 뜬 상자가 있는 글만 아래의 옛 길로
      const G = new Map();   // 같은 목록·같은 칸의 짧은 글은 정렬을 함께 정한다(하나만 왼쪽이면 들쭉날쭉해 보인다)
      for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; if (p.kids || floated(p) || D.evenSkip && p.el.closest(D.evenSkip)) continue; const q = EvenFit.fit(p.el); P.splice(i, 1);
        if (q && q.L > 6 && q.gp > .18) EvenFit.fit(p.el, 'tight'); if (q && q.L <= 6) { const g = p.el.closest('ol,ul,dl,.nf-side,[data-ef-group]') || p.el.parentElement; if (!G.has(g)) G.set(g, []); G.get(g).push([p, q.gp]); } else p.st.sig = sigOf(p.el); }
      for (const L of G.values()) { if (L.some(x => x[1] > (x[0].W < x[0].fs * 26 ? .16 : .18))) for (const [p] of L) EvenFit.fit(p.el, 'tight'); for (const [p] of L) p.st.sig = sigOf(p.el); }
    }
    if (D.phone === 'left' && innerWidth <= 760) {   // 휴대폰: 자간과 낱말 사이는 그대로 두고 마지막 줄에 한 낱말만 남지 않게만 한다
      for (const p of P) { set(p.el, 'word-break', 'keep-all'); set(p.el, 'text-wrap', 'pretty'); if (!p.kids) p.el.style.overflowWrap = 'break-word'; p.st.sig = sigOf(p.el); }
      return;
    }
    for (const p of P) { words(p); if (p.len >= (p.chars && !p.auto ? 20 : MINCH)) { measure(p); p.h0 = p.h; } else p.no = 1; }
    const F = P.filter(p => !p.no && floated(p)); if (F.length) edges(F);
    for (const p of P) if (!p.no) p.d = p.kids ? 0 : pick(p);
    if (!ALL) for (const p of P) if (!p.no && !p.was && p.gap > .55) { p.no = p.plain = 1; p.d = 0; }   // 앱이 왼쪽 정렬로 둔 좁은 칸에서 낱말 사이가 한 글자 가까이 벌어질 바에는 왼쪽 그대로
    for (const p of P) if (p.d) set(p.el, 'letter-spacing', (p.ls0 + p.d).toFixed(4) + 'em');
    for (const p of P) if (p.d) { for (const w of p.words) if (w.same) w.ls = (p.ls0 + p.d) * p.fs / w.fs; measure(p); }   // 물려받은 자간은 px로 온다
    const X = P.filter(p => p.d && p.chars && p.h > p.h0 + 1);   // 셈과 달리 줄이 늘었으면 기준 자간을 되돌림(카드 높이 그대로)
    for (const p of X) p.el.style.removeProperty('letter-spacing');
    for (const p of X) { for (const w of p.words) if (w.same) w.ls = p.ls0 * p.fs / w.fs; p.d = 0; measure(p); }
    const G = F.filter(p => p.d); if (G.length) edges(G);
    if (ALL && CAPX == null) for (const p of P) if (!p.no && !p.chars && !p.kids && p.cn === 1 && !F.includes(p) && rebreak(p)) { words(p); measure(p); p.forced = 1; p.h0 = p.h;
      if (rows(p).length !== p.L) { unbreak(p); words(p); measure(p); p.forced = 0; } }   // 셈과 달리 줄 수가 바뀌면 원래 줄바꿈으로
    let lines = 0;
    for (const p of P) { if (p.no) continue; p.cut = [];
      let ri = -1; for (const row of p.rows || rows(p)) { ri++; if (row.last || row.cut || !row.ws.length) continue; lines++;
        const seg = []; let cur = null, wt = 0;
        for (const w of row.ws) { if (w.atom || w.multi) { cur = null; continue; } if (cur && cur.node === w.node) { wt += (w.s - cur.e + w.ch) * w.fs; cur.e = w.e; } else { seg.push(cur = {node: w.node, s: w.s, e: w.e, ls: w.ls}); wt += w.ch * w.fs; } }
        const sl = room(edge(p, row) - row.right); let e = wt ? Math.min(p.cap, sl / wt) : 0;
        if (p.forced && wt) { e = Math.min(.22, Math.max(0, (edge(p, row) - row.right - .6) / wt)); if (D.words != null && e > .07) p.loose = 1; for (const s of seg) p.cut.push({...s, x: e, ri, wt, edge: edge(p, row)}); continue; }   // 박은 줄바꿈 앞 줄은 브라우저가 양쪽 정렬을 안 하므로 자간으로 끝까지 채운다
        // '모든 글' 모드: 상한을 넘는 몫이 낱말 사이를 0.3글자 넘게 더 벌리면 그 줄만 자간을 조금 더(최대 0.22em) — 낱말은 쪼개지 않고 글자 사이로 고르게(12/12 석스님 "자간을 조금씩 조정해서 보기 좋게")
        if (ALL && CAPX == null && wt && !p.chars) { const gaps = Math.max(1, row.ws.filter((w, i) => i && !w.glue && !w.adj).length), fs = p.fs; if ((sl - e * wt) / gaps > fs * .3) e = Math.min(.22, Math.max(e, (sl - fs * .3 * gaps) / wt)); }
        if (D.words != null && e > .07) p.loose = 1;   // 한 줄이 글자 폭의 7%보다 더 벌어질 문단은 왼쪽 정렬로 둔다(12/24 석스님)
        if (e < .0015) continue;
        for (const s of seg) p.cut.push({...s, x: e}); } }
    for (const p of P) if (p.kids && !p.no) p.h = p.el.getBoundingClientRect().height;   // 안쪽 문단의 자간이 바뀐 뒤 높이
    for (const p of P) { if (p.no || p.loose) continue;
      for (let i = p.cut.length - 1; i >= 0; i--) { const c = p.cut[i], b = put('tf-l', c.node, c.s, c.e); b.style.letterSpacing = (c.ls + c.x).toFixed(4) + 'em'; p.st.wraps.push(b); c.b = b; }
      if (p.forced) {   // 박은 줄바꿈 앞 줄: 셈과 실제의 차이(낱말 사이 빈칸·꾸밈 경계)를 한 번 재서 끝까지 맞춘다
        const by = new Map(); for (const c of p.cut) { if (!by.has(c.ri)) by.set(c.ri, []); by.get(c.ri).push(c); }
        for (const L of by.values()) { const last = L[L.length - 1].b, rr = last.getClientRects(); if (!rr.length) continue; const short = L[0].edge - rr[rr.length - 1].right - .3; if (Math.abs(short) < .5) continue;
          const dx = short / L[0].wt; for (const c of L) { c.x = Math.min(.3, Math.max(-.03, c.x + dx)); c.b.style.letterSpacing = (c.ls + c.x).toFixed(4) + 'em'; } }
      }
    }
    let back = 0;
    for (const p of P) if (p.st.wraps.length && (Math.abs(p.el.getBoundingClientRect().height - p.h) > 1 || p.st.wraps.some(b => b.getClientRects().length > 1))) p.bad = 1;
    for (const p of P) { if (p.bad) { undo(p.el, p.st); back++; p.el.setAttribute('data-tf-back', '1'); } else p.el.removeAttribute('data-tf-back'); if (p.loose && EVEN() && !p.kids && !floated(p) && innerWidth > 760) { undo(p.el, p.st); if (EvenFit.fit(p.el, 'tight')) continue; } if (p.loose) { undo(p.el, p.st); set(p.el, 'text-align', 'left'); set(p.el, 'text-wrap', 'pretty'); if (p.d) set(p.el, 'letter-spacing', p.ls0.toFixed(4) + 'em'); continue; } if (p.plain) { const o = p.st.own[0]; p.el.style.removeProperty('text-align'); if (o[1]) p.el.style.setProperty(...o); continue; } set(p.el, 'text-align', 'justify'); set(p.el, 'text-align-last', 'left'); }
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
    if (root.matches(SEL)) watch(root); root.querySelectorAll(SEL).forEach(el => watch(el));   // forEach의 순번이 quiet 자리로 들어가 첫 요소 말고는 다듬기에서 빠지던 것(12/13 B — 한 번에 통째로 그리는 13F 화면)
  }
  const onMut = ms => {
    const add = new Set(), mk = new Set();
    for (const m of ms) if (m.type === 'childList') for (const n of m.addedNodes) if (n.nodeType === 1) mk.add(n); else if (n.nodeType === 3 && m.target.isConnected) mk.add(m.target);
    for (const m of ms) {
      const t = m.target.nodeType === 1 ? m.target : m.target.parentElement; if (!t || !t.isConnected) continue;
      let host = t.closest(SEL); while (host && !own(host)) host = host.parentElement && host.parentElement.closest(SEL);
      if (host) { if (host.closest(SKIP)) continue; watch(host); q.add(host); if (m.type !== 'childList') continue; }
      for (const n of m.addedNodes) if (n.nodeType === 1) add.add(n); else if (D.nowrap === 'all' && n.nodeType === 3) add.add(t);
    }
    add.forEach(n => { if (n.isConnected && !(n.parentElement && add.has(n.parentElement))) scan(n); });
    mk.forEach(n => { if (n.isConnected) marks(n); });
    mo.takeRecords(); if (q.size) soon();
  };
  const mo = new MutationObserver(onMut), mine = f => { const pre = mo.takeRecords(); if (pre.length) onMut(pre); f(); mo.takeRecords(); };   // 내가 바꾼 기록만 비우고 앱이 바꾼 것은 먼저 챙긴다
  let ft = 0;
  function start() {
    scan(document.body); marks(document.body); mo.observe(document.body, {childList: true, subtree: true, characterData: true});
    // 접힌 칸(details)을 열면 안쪽 글을 곧바로 다시 본다 — 폭 감시만으로는 겹친 접힌 칸에서 놓치는 일이 있었다(12/12 Lens)
    // 주소 # 로 탭을 바꾸는 화면(브리프)은 바꾼 뒤 보이는 글을 한 번 더 훑는다
    addEventListener('hashchange', () => setTimeout(() => { document.querySelectorAll(SEL).forEach(el => { if (el.offsetWidth && own(el) && !el.closest(SKIP)) { watch(el, true); q.add(el); } }); soon(); }, 400));
    document.addEventListener('toggle', e => { const d = e.target; if (!d.open || !d.querySelectorAll) return; d.querySelectorAll(SEL).forEach(el => { if (own(el) && !el.closest(SKIP)) { watch(el, true); q.add(el); } }); soon(); }, true);
    const F = document.fonts, again = () => { clearTimeout(ft); ft = setTimeout(() => { gen++; document.querySelectorAll(SEL).forEach(el => { if (el.offsetWidth && own(el)) q.add(el); }); soon(); }, 200); };
    // 사파리는 글꼴을 다 받아도 loadingdone을 보내지 않을 때가 있다(12/29 확인). 그러면 먼저 뜬 글꼴로 잰 폭이 그대로 남아 줄 끝이 모자란다. 그래서 받기 시작하면 다 받을 때까지 상태를 직접 본다
    let fw = 0; const wait = (n = 0) => { clearTimeout(fw); fw = setTimeout(() => { if (F.status === 'loaded') again(); else if (n < 200) wait(n + 1); }, 150); };
    if (F && F.addEventListener) { F.addEventListener('loadingdone', again); F.addEventListener('loading', () => wait()); if (F.status !== 'loaded') wait(); } else if (F && F.ready) F.ready.then(again);
  }
  const TextFit = window.TextFit = {v: 4, on: !OFF, stats: {paras: 0, lines: 0, back: 0, ms: 0, runs: 0, lastMs: 0, lastN: 0}, nowrap,
    run(root = document.body) { if (OFF) return; const a = [...root.querySelectorAll(SEL)].filter(own); if (root.matches(SEL) && own(root)) a.unshift(root); mine(() => tune(a)); }, reset, all: ALL};
  if (!OFF) { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start(); }
})();
