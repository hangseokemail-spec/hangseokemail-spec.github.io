/* 새 첫 장(판 겉봉 layout 3, 12/29 판부터) — 왼쪽 총평 한 편, 오른쪽 기사. 기사를 누르면 한 쪽에서 끝까지 읽는다(2026-12-28 석스님).
   원고 칸과 검사는 core/brief/tools/sheet3.py. 기사 주소는 #front/<판>/<순서>. */
(() => {
  const WD = '일월화수목금토', day = s => { const d = new Date(String(s).slice(0, 10) + 'T00:00:00Z'); return `${d.getUTCFullYear()}년 ${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 ${WD[d.getUTCDay()]}요일`; };
  const STANCE_KO = {bull: '상승 우세', neutral: '중립', bear: '하락 우세'};
  const numOf = (tok, N) => { const m = /\{\{\s*([^}\s]+)\s*\}\}/.exec(tok || ''), v = m && N[m[1]] ? Number(N[m[1]].v) : NaN; return Number.isFinite(v) ? v : null; };
  let keepY = 0;

  function strip(F, N) {
    const T = (F.ticker || []).filter(x => x && x.tok);
    return T.length ? `<dl class="s3-tape">${T.map(x => `<div><dt>${esc(x.label)}</dt><dd>${fillNums(x.tok, N)}${x.sub ? ` <small>${fillNums(x.sub, N)}</small>` : ''}</dd></div>`).join('')}</dl>` : '';
  }
  const sign = (c, N) => { const m = /^\{\{\s*([^}\s]+)\s*\}\}$/.exec(c || ''), v = String((m && N[m[1]] || {}).v ?? ''); return /^\+/.test(v) ? ' class="up"' : /^[−-]\d/.test(v) ? ' class="down"' : ''; };   // 등락 칸만 빨강·파랑
  function tableHtml(t, N) {
    return `<figure class="s3-fig"><figcaption>${fillNums(t.cap, N)}</figcaption><table class="num"><thead><tr>${t.cols.map(c => `<th scope="col">${esc(c)}</th>`).join('')}</tr></thead>
      <tbody>${t.rows.map(r => `<tr>${r.map((c, i) => i ? `<td${sign(c, N)}>${fillNums(c, N)}</td>` : `<th scope="row">${fillNums(c, N)}</th>`).join('')}</tr>`).join('')}</tbody></table>${t.note ? `<p class="s3-n">${fillNums(t.note, N)}</p>` : ''}</figure>`;
  }
  // 막대: 0에서 시작한다. 음수가 섞이면 가운데 0선 양쪽으로 그린다
  function chartHtml(c, N) {
    const R = c.rows.map(r => ({...r, v: numOf(r.tok, N)})), top = c.unit === '%' && R.every(r => r.v >= 0 && r.v <= 100) ? 100 : Math.max(...R.map(r => Math.abs(r.v || 0)), 1e-9), neg = R.some(r => r.v < 0);
    const bar = r => { const w = Math.abs(r.v || 0) / top * (neg ? 50 : 100); return `<i class="${r.on ? 'on' : ''} ${c.updown ? cls(r.v) : ''}" style="left:${neg ? (r.v < 0 ? 50 - w : 50) : 0}%;width:${w}%"></i>`; };
    return `<figure class="s3-fig"><figcaption>${fillNums(c.cap, N)} ${c.unit === '%' ? '' : `<small>단위 ${esc(c.unit)}</small>`}</figcaption>
      <div class="s3-bars${neg ? ' neg' : ''}">${R.map(r => `<div><span>${fillNums(r.label, N)}</span><span class="b">${bar(r)}</span><span class="num v">${fillNums(r.tok, N)}</span></div>`).join('')}</div>${c.note ? `<p class="s3-n">${fillNums(c.note, N)}</p>` : ''}</figure>`;
  }
  // 기사 옆 큰 숫자. 작은 그림은 셋: days 날짜 칸(on이 그날), dots [오른 수, 전체], bars는 0에서 시작하는 막대이고 마지막이 지금 값(at: 첫 막대와 마지막 막대의 날짜)
  function keyHtml(k, N) {
    if (!k) return '';
    const V = (k.bars || []).map(t => numOf(t, N)), top = Math.max(...V, 1e-9);
    const pic = k.days ? `<span class="s3-days">${k.days.map((d, i) => `<i${i === k.on ? ' class="on"' : ''}>${esc(d)}</i>`).join('')}</span>` : k.dots ? `<span class="s3-dots">${Array.from({length: k.dots[1]}, (_, i) => `<i${i < k.dots[0] ? ' class="on"' : ''}></i>`).join('')}</span>`
      : V.length && V.every(v => v > 0) ? `<span class="s3-mini">${V.map((v, i) => `<i${i === V.length - 1 ? ' class="on"' : ''} style="height:${(v / top * 100).toFixed(1)}%"></i>`).join('')}${(k.at || []).slice(0, 2).map(t => `<em>${esc(t)}</em>`).join('')}</span>` : '';
    return `<span class="s3-key"><b class="num">${fillNums(k.tok, N)}</b><small>${fillNums(k.label, N)}</small>${pic.replace('<span', '<span aria-hidden="true"')}</span>`;
  }
  const ttl = (t, N) => fillNums(String(t).replace(/·/g, '\u2060·\u2060'), N);   // '삼성·SK'가 가운뎃점에서 갈라지지 않게
  const by = h => `${esc((h.by || {}).desk || '')} ${esc((h.by || {}).name || '')} AI 기자`;

  function front(e, head) {
    const F = e.front || {}, N = e.nums || {}, M = F.meaning || {}, H = F.hot || [], K = M.fork || {}, d = dayOf(edDate(e));
    return `<div class="s3 s3-front${F.plan === 'b' ? ' s3-b' : ''}">
      <div class="s3-hd">${head}</div>${strip(F, N)}
      <section class="s3-lead" aria-label="총평">
        <p class="s3-k">총평 <b>${STANCE_KO[M.stance] || ''}</b></p>
        <h1 data-textfit="off">${fillNums(M.line, N)}</h1>
        <div class="s3-why">${lines(M.why).map(p => `<p data-g>${fillNums(p, N)}</p>`).join('')}</div>
        ${M.chart ? chartHtml(M.chart, N) : ''}
        <div class="s3-two"><div><h2>가장 강한 반대 근거</h2><p>${fillNums((F.contra || {}).text, N)}</p></div>
        <div><h2>다음 확인 ${esc(K.date || '')}</h2><p>${fillNums(K.text, N)}</p></div></div>
      </section>
      <ol class="s3-list" aria-label="기사">${H.map((h, i) => `<li><a href="#front/${d}/${i + 1}"><span class="s3-t"><span class="s3-by">${by(h)}</span><strong data-textfit="off">${ttl(h.title, N)}</strong><span class="s3-c">${fillNums(h.concl, N)}</span></span>${keyHtml(h.key, N)}</a></li>`).join('')}${F.short_note ? `<li class="s3-n">${fillNums(F.short_note, N)}</li>` : ''}</ol>
    </div>`;
  }
  function article(e, i) {
    const N = e.nums || {}, H = (e.front || {}).hot || [], h = H[i], d = dayOf(edDate(e)), nav = (k, t) => H[k] ? `<a href="#front/${d}/${k + 1}"><small>${t}</small>${ttl(H[k].title, N)}</a>` : `<a href="#front/${d}"><small>${t}</small>첫 장으로</a>`;
    return `<article class="s3 s3-art">
      <p class="s3-back"><a href="#front/${d}">‹ 첫 장</a><span>${e.sample ? "시험 판 · " : ""}${day(d)} · 기사 ${i + 1}/${H.length}</span></p>
      <header><p class="s3-by">${by(h)}</p><h1 data-textfit="off">${ttl(h.title, N)}</h1><p class="s3-c">${fillNums(h.concl, N)}</p></header>
      <div class="s3-body">${lines(h.body).map(p => `<p data-g>${fillNums(p, N)}</p>`).join('')}</div>
      <aside>${h.table ? tableHtml(h.table, N) : ''}${h.chart ? chartHtml(h.chart, N) : ''}
        <dl class="s3-chk"><dt>다음 확인 ${esc((h.next || {}).date || '')}</dt><dd>${fillNums((h.next || {}).what, N)}</dd><dt>해석을 바꿀 조건</dt><dd>${fillNums(h.wrong_if, N)}</dd></dl>
      </aside>
      <div class="s3-src"><h2>출처</h2><ul>${(h.src || []).map(s => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a> <span>${esc(s.at)}</span></li>`).join('')}</ul></div>
      <nav class="s3-nav" aria-label="다른 기사">${nav(i - 1, H[i - 1] ? '‹ 앞 기사' : '‹ 처음')}${nav(i + 1, H[i + 1] ? '다음 기사 ›' : '모두 읽음')}</nav>
    </article>`;
  }
  function show(el, e, {art, head}) {
    const H = (e.front || {}).hot || [], i = Number(art) - 1, was = el.dataset.s3;
    const open = Number.isInteger(i) && H[i];
    if (open && was === 'front') keepY = scrollY;
    el.innerHTML = open ? article(e, i) : front(e, head);
    // '1,300억 달러'의 빈칸은 굵은 글씨 밖에 둔다. 줄 끝을 맞출 때 굵은 글씨 안의 빈칸만 더 좁아져 붙어 보였다
    el.querySelectorAll('.s3 p b.n').forEach(b => { const w = b.textContent.trim().split(/ +/); if (w.length > 1 && !b.children.length) b.replaceWith(...w.flatMap((t, k) => { const c = b.cloneNode(false); c.textContent = t; return k ? [' ', c] : [c]; })); });
    el.dataset.s3 = open ? 'art' : 'front';
    gloss(el);
    if (open) scrollTo(0, 0); else if (was === 'art') scrollTo(0, keepY);   // 닫으면 읽던 자리로
  }
  window.BRIEF_SHEET3 = {show};
})();
