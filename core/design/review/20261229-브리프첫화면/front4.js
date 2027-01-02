/* 순위판(판 겉봉 layout 4, 12/29 판부터). 여러 AI가 자유롭게 쓴 글을 오퍼스 둘이 순위로 매겨 4편부터 8편까지 보인다.
   2026-12-29 석스님 "화면에 보여주는건 … 순위별로 4등까지 보여주고.. 기사의 수를 바로 조절하게 해서 최대 8개까지".
   원고 칸과 검사는 core/brief/tools/sheet4.py. 글씨와 색은 front3.css를 그대로 쓰고 여기서 새로 생긴 것은 front4.css(번호, 막대, 자리)뿐. */
(() => {
  const WD = '일월화수목금토', MIN = 4, KEY = 'bf-count';
  const day = s => { const d = new Date(String(s).slice(0, 10) + 'T00:00:00Z'); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 ${WD[d.getUTCDay()]}요일`; };
  const keep = n => { try { localStorage.setItem(KEY, n); } catch (e) { /* 저장이 막힌 브라우저 */ } };
  const kept = () => { try { return Number(localStorage.getItem(KEY)) || MIN; } catch (e) { return MIN; } };
  let keepY = 0;

  // 막대 그림: 값 그대로 0에서 시작. 초록은 이 글에서 볼 것, 모래색은 견줄 것
  // rows에 parts가 있으면 이어 붙인 막대(줄 끝에 합계), 없으면 막대 하나씩
  const head = f => `<h3>${esc(f.title)}</h3>${f.note ? `<small>${esc(f.note)}</small>` : ''}`, foot = f => f.foot ? `<small class="ft">${esc(f.foot)}</small>` : '';
  const pct = (v, top) => `width:${(v / top * 100).toFixed(2)}%`;
  const bars = f => { const top = Math.max(...f.rows.map(r => r.v), 1e-9); return f.rows.map(r => `<span>${esc(r.label)}</span><span class="t"><i data-v="${r.v}"${r.on ? ' class="on"' : ''} style="${pct(r.v, top)}"></i></span><b>${esc(r.show)}</b>`).join(''); };
  const stack = f => { const sum = r => r.parts.reduce((n, q) => n + q.v, 0), top = Math.max(...f.rows.map(sum), 1e-9);
    return f.rows.map(r => `<div class="sk"><span>${esc(r.label)}</span><div class="t">${r.parts.map(q => `<i data-v="${q.v}"${q.on ? ' class="on"' : ''} style="${pct(q.v, top)}"><em>${esc(q.name)}</em> ${esc(q.v)}</i>`).join('')}</div><b>${esc(r.show)}</b></div>`).join(''); };
  const fig = f => !f || !(f.rows || []).length ? '' : `<div class="fig" role="group" data-textfit="off">${head(f)}${f.rows[0].parts ? stack(f) : `<div class="gap" style="--n:${f.rows.length}">${bars(f)}</div>`}${foot(f)}</div>`;
  // 2~4위의 한눈 칸: 큰 숫자 하나(big) 또는 막대 둘. 높이는 셋이 같다
  // big.part(0~1)가 있으면 말로 적은 비율이라 그만큼 찬 막대로 그린다
  const eye = h => h.big && h.big.part ? `<div class="eye pct1" data-textfit="off"><div class="t" role="img" aria-label="${esc(h.big.show)}"><i style="${pct(h.big.part, 1)}"></i></div><small>${esc(h.big.label)}</small></div>` : h.big ? `<div class="eye" data-textfit="off"><b>${esc(h.big.show)}</b><small>${esc(h.big.label)}</small></div>` : h.fig ? `<div class="eye two" role="group" aria-label="${esc(h.fig.note || h.fig.title)}" data-textfit="off">${bars(h.fig)}</div>` : '';
  const two = t => String(t || '').split(/(?<=[.?!])\s+/).slice(0, 2).join(' ');
  const also = h => h.also > 1 ? `<small class="al" data-textfit="off">AI ${h.also}곳이 함께 고름</small>` : '';
  const so = t => `<p class="so"><b>그래서</b> ${esc(t)}</p>`;
  const item = (h, i, d, n = i + 1) => `<li${i ? '' : ' class="top"'}><a href="#front/${d}/${n}"><div class="no" data-textfit="off">${n}</div><div class="tx"><strong data-textfit="off">${esc(h.title)}</strong><p${i < 4 ? ' class="ln"' : ''}>${esc(h.line)}</p>${also(h)}${i ? '' : `<p>${esc((h.text || [])[0])}</p>${so(h.so)}`}</div>${i > 3 ? '' : `<div class="ex">${i ? eye(h) + so(two(h.so)) : fig(h.fig)}</div>`}</a></li>`;

  // 공부거리(미국 장이 쉰 다음 날, front.kind 'study'): 긴 글 한 편. 표지에 머리글과 그림, 아래에 장 목록이 있고 장 하나가 기사 한 화면이다
  const study = e => (e.front || {}).kind === 'study' ? e.front.study : null;
  const NUM = ['', '한', '두', '세', '네', '다섯', '여섯'];
  const mins = (S, H) => Math.max(1, Math.round([...(S.text || []), ...H.flatMap(h => [...(h.text || []), h.so || ''])].join('').length / 500));
  function cover(e, test) {
    const S = e.front.study, H = e.front.hot || [], d = dayOf(edDate(e));
    return `<div class="s3 s4 s4-st">
      <div class="dl" data-textfit="off"><small>${test}${day(d)}, 미국 장이 쉰 다음 날</small><small class="kd">공부거리, ${NUM[H.length] || H.length} 장, 읽는 데 약 ${mins(S, H)}분</small></div>
      <div class="rk"><div class="top"><a href="#front/${d}/1"><div class="tx"><strong data-textfit="off">${esc(S.title)}</strong><p class="ln">${esc(S.line)}</p>${(S.text || []).map(p => `<p>${esc(p)}</p>`).join('')}<span class="st-go" data-textfit="off">1장부터 읽기 ›</span></div><div class="ex">${fig(S.fig)}</div></a></div></div>
      <ol class="rk rest" aria-label="차례">${H.map((h, i) => item(h, i + 4, d, i + 1)).join('')}</ol>
    </div>`;
  }
  const mini = f => f && f.rows && f.rows.length === 2 && !f.rows[0].parts ? `<div class="ex2" role="group" data-textfit="off"><small>${esc(f.title)}</small>${bars(f)}</div>` : '';
  // 첫 화면 칸 하나: 번호와 제목, 숫자 하나(num), 왜(why), 그래서(look). 1위는 그림까지. 누르면 근거와 자세한 설명
  const cell = (h, i, d) => { const m = h.num || h.big; return `<li class="r${i + 1}"><a href="#front/${d}/${i + 1}">
      <div class="hd4" data-textfit="off"><span class="no">${i + 1}</span><strong>${esc(h.title)}</strong></div>
      <div class="bd4">${m ? `<p class="nm" data-textfit="off"><b>${esc(m.show)}</b><span>${esc(m.label)}</span></p>` : ''}<p class="wy" data-textfit="off"><b>왜</b> ${esc(h.why || h.line)}</p><p class="wy" data-textfit="off"><b>그래서</b> ${esc(h.look || two(h.so))}</p></div>
      ${i ? mini(h.fig) : `<div class="ex">${fig(h.fig && {...h.fig, foot: ''})}</div>`}</a></li>`; };
  function front(e, test) {
    if (study(e)) return cover(e, test);
    const F = e.front || {}, H = F.hot || [], W = F.wrap, d = dayOf(edDate(e)), top = Math.min(8, H.length);
    const pick = top > MIN ? `<div class="cnt" data-textfit="off"><span id="cnt-l">기사 수</span><div class="tr" role="slider" tabindex="0" aria-labelledby="cnt-l" aria-valuemin="${MIN}" aria-valuemax="${top}">${Array.from({length: top - MIN + 1}, (_, k) => `<i data-n="${MIN + k}">${MIN + k}</i>`).join('')}</div></div>` : '';
    return `<div class="s3 s4 day4" data-n="${Math.min(MIN, top)}">
      <div class="dl" data-textfit="off"><small>${test}${day(d)}</small>${pick}</div>
      ${W ? `<section class="wrap4" aria-label="하루 총평"><div data-textfit="off"><h2>하루 총평</h2><strong>${esc(W.title)}</strong></div><p data-textfit="off">${esc(W.text)}</p></section>` : ''}
      <ol class="g4" aria-label="순위별 기사">${H.slice(0, top).map((h, i) => cell(h, i, d)).join('')}</ol>
    </div>`;
  }
  function bind(el) {
    const tr = el.querySelector('.cnt .tr'); if (!tr) return;
    const dots = [...tr.children], hi = Number(tr.getAttribute('aria-valuemax')), more = [...el.querySelectorAll('.g4>li')].slice(MIN), box = el.querySelector('.day4');
    let now = 0;
    const set = (n, save) => { n = Math.max(MIN, Math.min(hi, n)); if (n === now) return; now = n;
      dots.forEach(x => { const on = Number(x.dataset.n) === n; x.classList.toggle('on', on); x.textContent = x.dataset.n + (on ? '편' : ''); }); tr.setAttribute('aria-valuenow', n); tr.setAttribute('aria-valuetext', `기사 ${n}편`);
      more.forEach((li, k) => { li.hidden = k + MIN >= n; }); box.dataset.n = n; fit(); if (save) { keep(n); dispatchEvent(new Event('resize')); } };
    const at = x => { const r = tr.getBoundingClientRect(); return MIN + Math.floor(Math.max(0, Math.min(.999, (x - r.left) / r.width)) * dots.length); };
    tr.addEventListener('pointerdown', ev => { ev.preventDefault(); try { tr.setPointerCapture(ev.pointerId); } catch (e) { /* 이미 뗀 손가락 */ } set(at(ev.clientX), 1); });
    tr.addEventListener('pointermove', ev => { if (ev.buttons & 1) set(at(ev.clientX), 1); });
    tr.addEventListener('keydown', ev => { const k = {ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1}[ev.key], n = ev.key === 'Home' ? MIN : ev.key === 'End' ? hi : k ? now + k : 0; if (n) { ev.preventDefault(); set(n, 1); } });
    set(kept());
    addEventListener('resize', fit); if (document.fonts) document.fonts.ready.then(fit);
  }
  // 남는 높이만큼 글자를 키운다(1~1.36배). 1배보다 줄이지는 않는다: 글이 한도 안이면 1배에서 들어간다.
  // 이 칸들의 줄 맞춤은 크기를 정한 뒤 여기서 한 번만 한다(textfit이 먼저 줄을 박으면 크기를 바꿀 때 옛 줄이 남는다)
  let sized = '';
  function fit(ev) {
    const b = document.querySelector('.day4'); if (!b) return;
    const key = [innerWidth, innerHeight, b.dataset.n].join(); if (ev && ev.type === 'resize' && key === sized && b.dataset.ok) return; sized = key; b.dataset.ok = 1;
    const P = [...b.querySelectorAll('.wy,.wrap4 p')], long = () => document.documentElement.scrollHeight > innerHeight;
    // 끝줄이 아닌 줄이 칸의 4% 넘게 남으면 억지로 벌리지 않고 왼쪽에 맞춘다
    const wide = p => { const r = document.createRange(), L = {}, R = p.getBoundingClientRect(); r.selectNodeContents(p); for (const c of r.getClientRects()) { const y = Math.round(c.bottom / 8); const k = L[y] != null ? y : L[y - 1] != null ? y - 1 : y; L[k] = Math.max(L[k] || 0, c.right); }
      return Object.keys(L).map(Number).sort((a, b) => a - b).slice(0, -1).some(y => R.right - L[y] > R.width * .04); };
    const undo = () => P.forEach(p => p.classList.remove('ju')), over = k => { b.style.setProperty('--k', k.toFixed(2)); return long(); }, even = () => P.map(p => p.offsetWidth && !wide(p)).forEach((ok, j) => P[j].classList.toggle('ju', !!ok));
    undo(); b.classList.remove('tight'); b.style.removeProperty('--k');
    if (innerWidth < 800) return;
    if (over(1)) b.classList.add('tight');
    let lo = 0, hi = 18; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (over(1 + m / 50)) hi = m - 1; else lo = m; }
    for (;; lo--) { undo(); over(1 + lo / 50); even(); if (lo <= 0 || !long()) return; }
  }
  function article(e, i, test) {
    const H = (e.front || {}).hot || [], h = H[i], d = dayOf(edDate(e)), S = study(e), W = S ? '장' : '기사';
    const go = (k, t) => H[k] ? `<a href="#front/${d}/${k + 1}"><small>${t}</small>${esc(H[k].title)}</a>` : `<a href="#front/${d}"><small>${t}</small>${S ? '표지로' : '첫 장으로'}</a>`;
    return `<article class="s3 s3-art s4-art${S ? ' st-art' : ''}">
      <p class="s3-back"><a href="#front/${d}">‹ ${S ? '표지' : '첫 장'}</a><span>${test}${day(d)}, ${S ? `${H.length}장 중 ${i + 1}장` : `${i + 1}위`}</span></p>
      ${S ? `<div class="pg" aria-hidden="true">${H.map((_, k) => `<i${k <= i ? ' class="on"' : ''}></i>`).join('')}</div>` : ''}
      <header class="ah"><h1 data-textfit="off">${esc(h.title)}</h1><p>${esc(h.line)}</p>${also(h)}</header>
      <div class="art${h.fig ? '' : ' one'}"><div class="body">${(h.text || []).map(p => `<p data-g>${esc(p)}</p>`).join('')}</div>
        <div class="side">${fig(h.fig)}<div class="chk one"><div>${S && i && i === H.length - 1 ? `<h2>${NUM[H.length] || H.length} 장에서 가져갈 것</h2><ol class="rv">${H.map((x, k) => `<li><b data-textfit="off">${k + 1}</b><p>${esc(x.so)}</p></li>`).join('')}</ol>` : `<h2>${S ? '이 장에서 가져갈 것' : '그래서'}</h2><p>${esc(h.so)}</p>`}</div></div></div></div>
      <div class="src"${S || (h.src || []).length ? '' : ' hidden'}>${(h.src || []).length ? '<h2>출처</h2>' : ''}${(h.src || []).map(s => { const t = s.at ? ` ${s.at.slice(0, 4) === d.slice(0, 4) || !S ? '' : `${s.at.slice(0, 4)}년 `}${Number(s.at.slice(5, 7))}/${Number(s.at.slice(8, 10))}` : ''; return `<span>${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>` : `<b>${esc(s.name)}</b>`}${t}</span>`; }).join('')}${S ? `<small class="wr">글쓴 AI ${esc(S.writer)}${S.helper ? `, 다듬은 AI ${esc(S.helper)}` : ''}</small>` : ''}</div>
      ${S ? '' : `<p class="wr">글쓴 AI ${esc(h.writer)}</p>`}
      <nav class="s3-nav" aria-label="다른 ${W}">${go(i - 1, H[i - 1] ? `‹ 앞 ${W}` : '‹ 처음')}${go(i + 1, H[i + 1] ? `다음 ${W} ›` : '모두 읽음')}</nav>
    </article>`;
  }
  function show(el, e, {art}) {
    const H = (e.front || {}).hot || [], i = Number(art) - 1, was = el.dataset.s3, open = Number.isInteger(i) && H[i], test = e.sample || e.rehearsal ? '시험 판, ' : '';
    if (open && was === 'front') keepY = scrollY;
    el.innerHTML = open ? article(e, i, test) : front(e, test);
    el.dataset.s3 = open ? 'art' : 'front';
    if (!open) { bind(el); fit(); }
    if (open) scrollTo(0, 0); else if (was === 'art') scrollTo(0, keepY);
  }
  window.BRIEF_SHEET4 = {show};
})();
