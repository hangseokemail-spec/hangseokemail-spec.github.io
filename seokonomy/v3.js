/* 석코노미 v3 그리기 (2026-12-13 석스님 13:41 재기획 — core/council/2026-12-13-seokonomy-v3/).
   호 원고가 탭과 블록을 그대로 담는다: x.tabs[{id,name,title,dek,blocks[]}]. 화면은 블록을 순서대로 그릴 뿐 — 칸 이름·배지·이동 단추·표지 줄이 없다.
   블록 t: p · h · pair(left{h,items}|right{h,scorecard}) · box{h,text} · table{cols,rows,align,note} · flow{items[{h,text}]} · list{items} ·
           est{text}(추정 — 화면이 [추정] 표시) · watch{h,rows[{what,when,if,else}]} · src{items} · quote{text,who}.
   숫자 토큰 {{nN}}·⟦…⟧는 lib.js fillNums가 x.nums로 채운다. 숫자 성적표(pair.right.scorecard)는 서버 표 core/seokonomy/week/<date>-tables.json(코드 칸).
   제목(h1.v3-title)은 본문 폭(가로선)과 같은 길이로 맞춘다 — fitTitle: 한 줄로 들면 글자 크기를 폭에 맞추고, 아니면 두 줄로 나눠 두 줄 다 폭에 맞춘다. */
window.SKV3 = (() => {
  const T = s => s == null ? '' : String(s);
  const F = (s, N) => fillNums(T(s), N);
  const arr = v => v == null ? [] : Array.isArray(v) ? v : [v];
  const P = (v, N, cls) => arr(v).flatMap(s => T(s).split(/\n\s*\n/)).filter(s => s.trim()).map(s => `<p${cls ? ` class="${cls}"` : ''}>${F(s, N)}</p>`).join('');
  const H = (s, N) => s ? `<h2 class="v3-h">${F(s, N)}</h2>` : '';
  const pctx = v => v == null ? '–' : (v > 0 ? '+' : '') + Number(v).toFixed(2) + '%';

  function scorecard(TB) {
    const S = (TB && TB.numbers && TB.numbers.series || []).filter(r => r.last != null);
    if (!S.length) return '';
    return `<table class="v3-tbl v3-score" data-textfit="off"><thead><tr><th>이름</th><th class="r">지금</th><th class="r">한 주</th></tr></thead><tbody>${S.map(r =>
      `<tr><td>${esc(r.label)}</td><td class="r">${fmt(r.last, 2)}</td><td class="r ${r.d5 > 0 ? 'up' : r.d5 < 0 ? 'down' : ''}">${esc(r.d5_text || pctx(r.d5))}</td></tr>`).join('')}</tbody></table>`;
  }
  function side(s, N, TB) {
    if (!s) return '';
    const head = s.h ? `<h3>${F(s.h, N)}${s.scorecard && TB && TB.asof ? ` <small>${esc(sdate(TB.asof))} 마감</small>` : ''}</h3>` : '';
    const body = s.scorecard ? scorecard(TB) : (s.items ? `<ul class="v3-list">${arr(s.items).map(i => `<li>${F(i.text || i, N)}</li>`).join('')}</ul>` : P(s.text, N));
    return `<div class="v3-side">${head}${body}</div>`;
  }
  function table(b, N) {
    const al = b.align || [];
    const th = (b.cols || []).map((c, i) => `<th class="${al[i] === 'r' ? 'r' : ''}">${F(c, N)}</th>`).join('');
    const tr = (b.rows || []).map(r => `<tr${r._hl ? ' class="hl"' : ''}>${(Array.isArray(r) ? r : r.c || []).map((c, i) => `<td class="${al[i] === 'r' ? 'r' : ''}">${F(c, N)}</td>`).join('')}</tr>`).join('');
    return `<div class="v3-tw">${b.h ? `<h3 class="v3-th">${F(b.h, N)}</h3>` : ''}<table class="v3-tbl${b.wide ? ' wide' : ''}" data-textfit="off">${th ? `<thead><tr>${th}</tr></thead>` : ''}<tbody>${tr}</tbody></table>${b.note ? `<p class="v3-note">${F(b.note, N)}</p>` : ''}</div>`;
  }
  const BL = {
    p: (b, N) => P(b.text, N),
    h: (b, N) => H(b.text, N),
    pair: (b, N, TB) => `<div class="v3-pair">${side(b.left, N, TB)}${side(b.right, N, TB)}</div>`,
    box: (b, N) => `<div class="v3-box">${b.h ? `<h3>${F(b.h, N)}</h3>` : ''}${P(b.text, N)}</div>`,
    table,
    flow: (b, N) => `<div class="v3-flow">${b.h ? `<h3 class="v3-th">${F(b.h, N)}</h3>` : ''}<ol>${arr(b.items).map((it, i) => `<li><span class="v3-n">${i + 1}</span><div><b>${F(it.h, N)}</b>${P(it.text, N)}</div></li>`).join('')}</ol></div>`,
    list: (b, N) => `${b.h ? `<h3 class="v3-th">${F(b.h, N)}</h3>` : ''}<ul class="v3-list">${arr(b.items).map(i => `<li>${F(i.text || i, N)}</li>`).join('')}</ul>`,
    est: (b, N) => `<div class="v3-est">${P(b.text, N)}</div>`,
    quote: (b, N) => `<blockquote class="v3-q">${P(b.text, N)}${b.who ? `<cite>${esc(b.who)}</cite>` : ''}</blockquote>`,
    watch: (b, N) => `<div class="v3-watch"><h3 class="v3-th">${F(b.h || '앞으로 볼 것', N)}</h3>${arr(b.rows).map(r => `<div class="v3-w"><p class="v3-wh"><b>${F(r.what, N)}</b>${r.when ? `<span>${F(r.when, N)}</span>` : ''}</p>${r.if ? `<p class="v3-wi"><i>이렇게 나오면</i> ${F(r.if, N)}</p>` : ''}${r.else ? `<p class="v3-wi"><i>저렇게 나오면</i> ${F(r.else, N)}</p>` : ''}</div>`).join('')}</div>`,
    src: (b, N) => `<div class="v3-src"><p class="v3-srch">출처</p>${arr(b.items).map(s => `<p>${F(s, N)}</p>`).join('')}</div>`,
  };
  function render(id, x, TB) {
    const N = x.nums || {};
    const tab = (x.tabs || []).find(t => t.id === id) || (x.tabs || [])[0];
    if (!tab) return '<p>이 호를 읽지 못했습니다.</p>';
    const first = tab === (x.tabs || [])[0];
    const title = first && x.title ? x.title : tab.title;
    const head = `<div class="v3-head"><h1 class="v3-title${first ? ' cover' : ''}" data-textfit="off">${F(title, N)}</h1>${first && x.title && tab.title && tab.title !== x.title ? `<p class="v3-sub">${F(tab.title, N)}</p>` : ''}${tab.dek ? `<p class="v3-dek">${F(tab.dek, N)}</p>` : ''}</div>`;
    const R = b => (BL[b.t] || BL.p)(b, N, TB);
    const blocks = tab.blocks || [];
    if (!WIDE()) return `<article class="v3">${head}${blocks.map(R).join('')}${tab.id === 'week' ? react(x) : ''}</article>`;
    /* 넓은 가로 화면(아이패드 프로 12.9 가로·모니터 — 12/13 14:34·14:38 석스님 "가로형 한 페이지, 스크롤 안 내리고 필요한 걸 누르면 더 보이게"):
       일간지 Front·핫이슈처럼 한 화면 판. 본문은 절(h)마다 카드(제목 + 요약 short) — 누르면 그 절 전체가 떠 있는 창(ov)으로.
       한 주: 왼쪽 단(제목·지난주와 달라진 것) · 가운데 단(숫자 성적표·숫자로 본 한 주) · 오른쪽 단(칼럼 카드·앞으로 볼 것).
       다른 탭: 왼쪽 단(제목·머리글·앞으로 볼 것) · 오른쪽 판(맨 위 넓은 카드 lead + 절 카드). */
    OV = {};
    const secs = [], intro = [];
    let cur = null;
    for (const b of blocks) { if (b.t === 'h') { cur = {h: b, blocks: []}; secs.push(cur); } else if (cur) cur.blocks.push(b); else intro.push(b); }
    const watches = blocks.filter(b => b.t === 'watch'), srcs = blocks.filter(b => b.t === 'src');
    const keep = b => b.t !== 'watch' && b.t !== 'src';
    const reg = (k, html) => { OV[k] = html; return k; };   // 창에 띄울 글을 열쇠로 둠
    const firstP = arr => { const p = arr.find(b => b.t === 'p' || b.t === 'est'); const t = p ? arr_(p.text)[0] : ''; return T(t); };
    const more = (k, label) => `<button class="v3-more" data-ov="${k}">${label || '자세히'} ›</button>`;
    const wrows = watches.flatMap(w => arr(w.rows)), WMAX = 4;   // 왼쪽 단이 한 화면을 넘지 않게 넷까지, 나머지는 '전부 보기'
    const wlist = wrows.length ? `<div class="v3-wl"><h3 class="v3-th">앞으로 볼 것</h3>${wrows.slice(0, WMAX).map((r, i) =>
      `<button class="v3-wli" data-ov="${reg('w' + i, BL.watch({h: '앞으로 볼 것', rows: [r]}, N))}"><b>${F(r.what, N)}</b>${r.when ? `<span>${F(r.when, N)}</span>` : ''}</button>`).join('')}${wrows.length > WMAX ? `<p class="v3-srcbtn">${more(reg('wall', BL.watch({h: '앞으로 볼 것', rows: wrows}, N)), `전부 보기(${wrows.length})`)}</p>` : ''}</div>` : '';
    const srcBtn = srcs.length ? `<p class="v3-srcbtn">${more(reg('src', srcs.map(R).join('')), '출처')}</p>` : '';
    if (tab.id === 'week') {
      const pair = blocks.find(b => b.t === 'pair');
      const pre = intro.filter(b => b !== pair && keep(b));
      const col = secs[0];
      const colHtml = col ? `<div class="v3-card v3-col">${H(col.h.text, N)}<p class="v3-short">${F(col.h.short || firstP(col.blocks), N)}</p>${more(reg('col', H(col.h.text, N) + col.blocks.filter(keep).map(R).join('')), '칼럼 전문')}</div>` : '';
      return `<article class="v3 v3w week"><div class="v3c v3c1">${head}${pair && pair.left ? side(pair.left, N, TB) : ''}</div>
        <div class="v3c v3c2">${pair && pair.right ? side(pair.right, N, TB) : ''}${pre.map(R).join('')}</div>
        <div class="v3c v3c3">${colHtml}${wlist}${srcBtn}${react(x)}</div></article>`;
    }
    const leadTxt = tab.lead || firstP(intro);
    const leadCard = `<div class="v3-card v3-lead"><p class="v3-short">${F(leadTxt, N)}</p>${intro.filter(keep).length ? more(reg('intro', intro.filter(keep).map(R).join('')), '처음부터 읽기') : ''}</div>`;
    const cards = secs.map((c, i) => `<div class="v3-card"><p class="v3-cn">${i + 1}</p>${H(c.h.text, N)}<p class="v3-short">${F(c.h.short || firstP(c.blocks), N)}</p>${more(reg('s' + i, H(c.h.text, N) + c.blocks.filter(keep).map(R).join('')))}</div>`).join('');
    return `<article class="v3 v3w"><div class="v3c v3c1">${head}${wlist}${srcBtn}</div>
      <div class="v3c v3-board n${secs.length}">${leadCard}${cards}</div></article>`;
  }
  /* 석스님 반응(12/13 15:06 "그리고 내 반응") — 한 번 누르면 메일 앱에 제목이 채워진 편지(보내기만). 토요일 편집장이 [석코노미반응] 메일을 읽어
     core/seokonomy/feedback.jsonl에 적고 다음 호 주제 가중치·기준서에 반영(FEEDBACK.md). 주소는 이미 공개된 privacy 페이지의 것. */
  const REACT = [['좋았다', '남은 게 있었다'], ['보통', '그저 그랬다'], ['없었다', '남은 게 없었다']];
  function react(x) {
    const no = x.issue, d = x.date, to = 'hangseokemail' + '@' + 'gmail.com';
    const href = r => `mailto:${to}?subject=${encodeURIComponent(`[석코노미반응] 제${no}호(${d}) ${r}`)}&body=${encodeURIComponent('한 줄(선택): \n어느 탭(선택): ')}`;
    return `<div class="v3-react"><p class="v3-rq">이번 호에서 남은 게 있었나요?</p><div class="v3-rb">${REACT.map(([k, t]) => `<a class="v3-rbtn" href="${href(t)}" data-r="${k}">${k}</a>`).join('')}</div></div>`;
  }
  let OV = {};
  const arr_ = v => Array.isArray(v) ? v : [v];
  /* 떠 있는 창: 카드의 '자세히 ›'를 누르면 그 절 전체 — 창 안에서만 스크롤, 바깥·닫기·Esc로 닫음 */
  function openOv(k) {
    const html = OV[k]; if (!html) return;
    let ov = document.getElementById('v3ov');
    if (!ov) { ov = document.createElement('div'); ov.id = 'v3ov'; ov.innerHTML = '<div class="v3-ovbox" role="dialog" aria-modal="true"><button class="v3-x" aria-label="닫기">×</button><div class="v3-ovin v3"></div></div>'; document.body.appendChild(ov);
      ov.addEventListener('click', e => { if (e.target === ov || e.target.closest('.v3-x')) closeOv(); }); }
    const inner = ov.querySelector('.v3-ovin'); inner.innerHTML = html; ov.classList.add('on'); inner.scrollTop = 0; ov.querySelector('.v3-ovbox').scrollTop = 0;
    if (typeof gloss === 'function') gloss(inner);
  }
  function closeOv() { const ov = document.getElementById('v3ov'); if (ov) ov.classList.remove('on'); }
  document.addEventListener('click', e => { const b = e.target.closest('[data-ov]'); if (b && !b.closest('#v3ov')) { e.preventDefault(); openOv(b.dataset.ov); } });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') closeOv(); });
  addEventListener('hashchange', closeOv);
  const MQ = matchMedia('(min-width: 1180px) and (min-height: 680px)');
  const WIDE = () => MQ.matches;
  /* 판 높이: 화면 아래까지(넓은 화면만). 단마다 안에서 스크롤 */
  function fitWide(root) {
    (root || document).querySelectorAll('article.v3w').forEach(a => {
      const top = a.getBoundingClientRect().top + scrollY;
      a.style.setProperty('--v3h', Math.max(520, innerHeight - top - 18) + 'px');
      // 화면이 낮으면(사파리 도구 막대 등) 카드 글이 잘리지 않게 글 크기를 한 단계씩 줄임(16→14px, 맨 위 큰 카드 19→16px)
      const cut = () => [...a.querySelectorAll('.v3-card .v3-short')].some(x => x.scrollHeight > x.clientHeight + 1);
      for (const [cf, lf, cp] of [[16, 17.5, 14], [15.5, 17, 13], [15, 16.5, 12], [14.5, 16, 10], [14, 15.5, 9]]) {
        a.style.setProperty('--v3cf', cf + 'px'); a.style.setProperty('--v3lf', lf + 'px'); a.style.setProperty('--v3cp', cp + 'px');
        if (!cut()) break;
      }
      a.classList.toggle('tall', cut());   // 가장 작게 해도 넘치면(아주 낮은 창) 카드 판만 안에서 스크롤 — 글을 자르지 않음
    });
  }
  /* 제목을 가로선 길이에 맞춘다: 한 줄로 34~54px 안에서 꽉 차면 한 줄, 아니면 가운데 가까운 띄어쓰기에서 두 줄로 나누고
     긴 줄이 폭을 채우는 크기(최대 46px)를 고른 뒤 짧은 줄은 글자 사이로 같은 폭까지 늘린다. 창 폭이 바뀌면 다시. */
  function fitTitle(root) {
    (root || document).querySelectorAll('h1.v3-title').forEach(h => {
      const raw = h.dataset.raw || (h.dataset.raw = h.innerHTML);
      h.innerHTML = raw; h.style.fontSize = ''; h.style.letterSpacing = '';
      const W = h.clientWidth; if (!W) return;
      const probe = document.createElement('span');
      probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;font:inherit;letter-spacing:-.035em';
      h.appendChild(probe);
      const width = (html, px) => { probe.style.fontSize = px + 'px'; probe.innerHTML = html; return probe.getBoundingClientRect().width; };
      const text = h.textContent;
      const one = W / width(raw, 100) * 100;
      const cov = h.classList.contains('cover'), narrow = W < 600, max1 = narrow ? (cov ? 40 : 32) : 54, min1 = narrow ? 24 : cov ? 34 : 30;   // 좁은 단(폰·넓은 화면 왼쪽 단)은 작게·세 줄까지   // 표지(첫 탭)는 크게, 다른 탭 제목은 한 줄(30px 이상)이면 한 줄로
      if (one >= min1 && one <= max1 * 1.02) { probe.remove(); h.style.fontSize = Math.min(one, max1) + 'px'; h.classList.add('one'); h.classList.remove('two'); return; }
      // 여러 줄: 낱말 사이에서 나눠 줄 폭이 가장 고른 자리를 고른다(두 줄, 좁은 화면은 세 줄까지).
      const words = raw.split(' ');
      if (words.length < 2) { probe.remove(); h.style.fontSize = Math.max(min1, Math.min(max1, one)) + 'px'; return; }
      const ww = words.map(w => width(w, 100)), sp100 = width('가 나', 100) - width('가나', 100);
      const lineW = (a, b) => ww.slice(a, b).reduce((x, y) => x + y, 0) + sp100 * (b - a - 1);
      // 나누는 자리 후보(두 줄 전부 + 좁은 화면은 세 줄)를 모두 재서, 남는 폭(벌어짐)이 가장 적은 것을 고른다
      const cap = narrow ? (cov ? 40 : 32) : cov ? 60 : 44, floor = narrow ? 22 : 30, cuts = [];
      for (let a = 1; a < words.length; a++) {
        cuts.push([[0, a], [a, words.length]]);
        if (narrow) for (let b = a + 1; b < words.length; b++) cuts.push([[0, a], [a, b], [b, words.length]]);
      }
      let best = null;
      for (const c of cuts) {
        const ws = c.map(([p, q]) => lineW(p, q)), pxc = Math.min(cap, W / Math.max(...ws) * 100);
        if (pxc < floor) continue;
        const slack = ws.reduce((t, w) => t + (W - w * pxc / 100) / W, 0) + (c.length - 2) * 0.12;
        if (!best || slack < best.slack) best = {cut: c, ws, slack};
      }
      if (!best) best = {cut: cuts[0], ws: cuts[0].map(([p, q]) => lineW(p, q))};
      const px = Math.min(cap, W / Math.max(...best.ws) * 100 * 0.995);
      probe.remove();
      h.style.fontSize = px + 'px'; h.classList.add('two'); h.classList.remove('one');
      // 12/13 13:52 석스님 "자간을 조절해서 이쁘게, 단순하게 양쪽 정렬 하려고 하지 말고":
      // 가장 긴 줄이 가로선 길이에 닿는 크기로 하고, 짧은 줄은 낱말 사이는 그대로 두고 글자 사이만 조금(-0.03em → 최대 +0.03em) 넓혀 길이를 맞춘다.
      // 그래도 모자라면 억지로 늘리지 않고 그 길이로 둔다.
      h.innerHTML = best.cut.map(([p, q]) => `<span class="v3-tl">${words.slice(p, q).join(' ')}</span>`).join('');
      h.querySelectorAll('.v3-tl').forEach(sp => {
        const chars = Math.max(1, [...sp.textContent].length - 1);
        const r = document.createRange(); r.selectNodeContents(sp); const extra = W - r.getBoundingClientRect().width;
        if (extra <= 1) return;
        const add = Math.min(extra / chars, px * 0.06);   // 최종: −0.035em에서 +0.025em까지(0.06em 폭)
        sp.style.letterSpacing = `calc(-.035em + ${add.toFixed(2)}px)`; sp.style.marginRight = `-${add.toFixed(2)}px`;
      });
      void text;
    });
  }
  let rt = 0; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { fitWide(); fitTitle(); }, 120); });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { fitWide(); fitTitle(); });
  if (document.fonts && document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', () => { fitTitle(); fitWide(); });   // 명조 글꼴이 늦게 오면 제목 폭을 다시 잼
  return {render, fitTitle, fitWide, MQ};
})();
