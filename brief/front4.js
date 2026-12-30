/* 순위판(판 겉봉 layout 4, 12/29 판부터). 여러 AI가 자유롭게 쓴 글을 아스트라와 오퍼스가 순위로 매겨 4편부터 8편까지 보인다.
   2026-12-29 석스님 "화면에 보여주는건 … 순위별로 4등까지 보여주고.. 기사의 수를 바로 조절하게 해서 최대 8개까지".
   같은 날 10:07 "맨 첫 날은 총평을", "클릭하지 않아도 주는 정보", "8개가 한 화면에": 총평 띠 아래에 기사 칸이 편수마다 정한 짜임(front4.css의 data-n, 디자인팀 12/29 10:31)으로 놓인다.
   원고 칸과 검사는 core/brief/tools/sheet4.py. 글씨와 색은 front3.css를 그대로 쓰고 여기서 새로 생긴 것은 front4.css(번호, 막대, 자리)뿐. */
(() => {
  const WD = '일월화수목금토', MIN = 4, KEY = 'bf-count';
  const day = s => { const d = new Date(String(s).slice(0, 10) + 'T00:00:00Z'); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 ${WD[d.getUTCDay()]}요일`; };
  const keep = n => { try { localStorage.setItem(KEY, n); } catch (e) { /* 저장이 막힌 브라우저 */ } };
  const kept = () => { try { return Number(localStorage.getItem(KEY)) || 8; } catch (e) { return 8; } };   // 고르신 적이 없으면 실린 기사를 모두 보인다(12/30 20:11 "4~8개까지 넣어줘")
  let keepY = 0;

  // 막대 그림: 값 그대로 0에서 시작. 초록은 이 글에서 볼 것, 모래색은 견줄 것
  // rows에 parts가 있으면 이어 붙인 막대(줄 끝에 합계), 없으면 막대 하나씩
  const head = f => `<h3>${esc(f.title)}</h3>${f.note ? `<small>${esc(f.note)}</small>` : ''}`, foot = f => f.foot ? `<small class="ft">${esc(f.foot)}</small>` : '';
  const pct = (v, top) => `width:${(v / top * 100).toFixed(2)}%`;
  const bars = f => { const top = Math.max(...f.rows.map(r => r.v), 1e-9); return f.rows.map(r => `<span>${esc(r.label)}</span><span class="t"><i data-v="${r.v}"${r.on ? ' class="on"' : ''} style="${pct(r.v, top)}"></i></span><b>${esc(r.show)}</b>`).join(''); };
  const stack = f => { const sum = r => r.parts.reduce((n, q) => n + q.v, 0), top = Math.max(...f.rows.map(sum), 1e-9);
    return f.rows.map(r => `<div class="sk"><span>${esc(r.label)}</span><div class="t">${r.parts.map(q => `<i data-v="${q.v}"${q.on ? ' class="on"' : ''} style="${pct(q.v, top)}"><em>${esc(q.name)}</em> ${esc(q.v)}</i>`).join('')}</div><b>${esc(r.show)}</b></div>`).join(''); };
  const fig = f => !f || !(f.rows || []).length ? '' : `<div class="fig" role="group" data-textfit="off">${head(f)}${f.rows[0].parts ? stack(f) : `<div class="gap" style="--n:${f.rows.length}">${bars(f)}</div>`}${foot(f)}</div>`;
  // 날짜는 언제나 연도까지(12/29 13:17 석스님 "날짜를 주면 좀 더 판단하기 편할듯")
  const ymd = s => String(s || '').slice(0, 10).replace(/-/g, '.');
  // 기사 머리 아래 한 줄: 언제 나온 소식인지(when이 없으면 가장 새 출처의 현지 날짜). 글쓴이 이름은 어디에도 싣지 않는다(12/30 20:01 석스님 "이런거 다 지워"). 만든 쪽 이야기(글쓴 AI, 함께 고른 수, 읽는 시간)도 싣지 않는다
  const by = h => { const w = h.when || (ds => ds.length ? `${ymd(ds[ds.length - 1])} 소식` : '')((h.src || []).map(x => x.at).filter(Boolean).sort()); return w ? `<div class="by4" data-textfit="off"><span>${esc(w)}</span></div>` : ''; };
  // 영향을 받는 미국 기업. way는 '유리', '불리', '엇갈림' 셋 중 하나
  const firm = f => `<li class="w${{유리: 1, 불리: 2}[f.way] || 0}"><div class="fn" data-textfit="off"><i>${esc(f.way)}</i><b>${esc(f.name)}</b><small>${esc(f.t)}</small></div><p class="jp" data-textfit="off">${esc(f.why)}</p></li>`;
  const firms = (L, t) => (L || []).length ? `<section class="us4"><h2>${t}</h2><ul style="--n:${L.length}">${L.map(firm).join('')}</ul></section>` : '';
  // 그림이 없는 기사의 자리: 날짜, 무엇, 숫자
  const keys = L => (L || []).length ? `<section class="ky4"><h2>날짜와 숫자</h2><ul data-textfit="off">${L.map(k => `<li><time>${esc(k.at)}</time><span>${esc(k.t)}</span><b>${esc(k.v || '')}</b></li>`).join('')}</ul></section>` : '';
  const AI = '<span class="ai4">기자는 모두 AI입니다</span>';   // 앱에서 이 말은 첫 장 머리 한 곳에만 둔다
  const dot = t => /[다요]$/.test(t || '') ? t + '.' : t;   // 문장이면 마침표를 붙인다
  const two = t => String(t || '').split(/(?<=[.?!])\s+/).slice(0, 2).join(' ');
  const mini = f => f && f.rows && f.rows.length < 5 && !f.rows[0].parts ? `<div class="ex2" role="group" data-textfit="off"><small>${esc(f.title)}</small>${bars(f)}</div>` : '';
  const date = L => (L || []).length ? `<div class="ex2 kx" role="group" data-textfit="off"><small>날짜와 숫자</small>${L.slice(0, 2).map(k => `<span>${esc(k.at)}</span><em>${esc(k.t)}</em><b>${esc(k.v || '')}</b>`).join('')}</div>` : '';
  // 첫 화면 칸 하나: 번호와 제목, 숫자 하나(num), 왜(why), 그래서(look). 1위는 그림까지. 누르면 근거와 자세한 설명
  const cell = (h, i, d) => { const m = h.big; return `<li class="r${i + 1}"><a href="#front/${d}/${i + 1}">
      <div class="hd4" data-textfit="off"><span class="no">${i + 1}</span><strong>${esc(h.title)}</strong></div>
      <div class="bd4">${m ? `<p class="nm" data-textfit="off"><b>${esc(m.show)}</b><span>${esc(m.label)}</span></p>` : ''}<p class="wy" data-textfit="off"><b>왜</b> ${esc(dot(h.why || h.line))}</p><p class="wy" data-textfit="off"><b>그래서</b> ${esc(dot(h.watch || two(h.so)))}</p></div>
      ${i ? mini(h.fig) || date(h.keys) : `<div class="ex">${fig(h.fig && {...h.fig, foot: ''})}</div>`}</a></li>`; };
  const row = (h, i, d) => `<li><a href="#front/${d}/${i + 1}"><div class="no" data-textfit="off">${i + 1}</div><div class="tx"><strong data-textfit="off">${esc(h.title)}</strong><p>${esc(h.line)}</p></div></a></li>`;

  // 공부거리(미국 장이 쉰 다음 날, front.kind 'study'): 긴 글 한 편. 표지에 머리글과 그림, 아래에 장 목록이 있고 장 하나가 기사 한 화면이다
  const study = e => (e.front || {}).kind === 'study' ? e.front.study : null;
  const NUM = ['', '한', '두', '세', '네', '다섯', '여섯'];
  function cover(e, test) {
    const S = e.front.study, H = e.front.hot || [], d = dayOf(edDate(e));
    return `<div class="s3 s4 s4-st">
      <div class="dl" data-textfit="off"><small>${test}${day(d)}, 미국 장이 쉰 다음 날${AI}</small><small class="kd">공부거리, ${NUM[H.length] || H.length} 장</small></div>
      <div class="rk"><div class="top"><a href="#front/${d}/1"><div class="tx"><strong data-textfit="off">${esc(S.title)}</strong><p class="ln">${esc(S.line)}</p>${(S.text || []).map(p => `<p>${esc(p)}</p>`).join('')}<span class="st-go" data-textfit="off">1장부터 읽기 ›</span></div><div class="ex">${fig(S.fig)}</div></a></div></div>
      <ol class="rk rest" aria-label="차례">${H.map((h, i) => row(h, i, d)).join('')}</ol>
    </div>`;
  }
  function front(e, test) {
    if (study(e)) return cover(e, test);
    const F = e.front || {}, H = F.hot || [], W = F.editorial, d = dayOf(edDate(e)), top = Math.min(8, H.length);
    const pick = top > MIN ? `<div class="cnt" data-textfit="off"><span id="cnt-l">기사 수</span><div class="tr" role="slider" tabindex="0" aria-labelledby="cnt-l" aria-valuemin="${MIN}" aria-valuemax="${top}">${Array.from({length: top - MIN + 1}, (_, k) => `<i data-n="${MIN + k}">${MIN + k}</i>`).join('')}</div></div>` : '';
    return `<div class="s3 s4 day4" data-n="${top}">
      <div class="dl" data-textfit="off"><small>${test}${day(d)}${AI}</small>${pick}</div>
      ${W ? `<section class="wrap4" aria-label="하루 총평"><div data-textfit="off"><div class="eh"><h2>하루 총평</h2><a class="e-go" href="#front/${d}/0">자세히 읽기 ›</a></div><strong><a href="#front/${d}/0">${esc(W.title)}</a></strong></div><p data-textfit="off">${esc(W.text.join(' '))}</p></section>` : ''}
      <ol class="g4" aria-label="순위별 기사">${H.slice(0, top).map((h, i) => cell(h, i, d)).join('')}</ol>
    </div>`;
  }
  function bind(el, e) {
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
  }
  // 남는 높이만큼 글자를 키운다(1~1.6배). 5편부터는 막대까지 넣고도 글자가 1.1배로 들어가면 rich를 붙여 막대를 보인다(12/30 총평을 뺀 자리를 기사로 채움). 1배보다 줄이지는 않는다: 글이 한도 안이면 1배에서 들어간다.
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
    undo(); b.classList.remove('tight', 'rich'); b.style.removeProperty('--k');
    if (innerWidth < 800) return;
    if (over(1)) b.classList.add('tight'); else { b.classList.add('rich'); if (b.dataset.n !== '4' && over(1.1)) b.classList.remove('rich'); }
    let lo = 0, hi = 30; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (over(1 + m / 50)) hi = m - 1; else lo = m; }
    for (;; lo--) { undo(); over(1 + lo / 50); even(); if (lo <= 0 || !long()) return; }
  }
  addEventListener('resize', fit); if (document.fonts) document.fonts.ready.then(() => fit());
  // 기사는 스크롤 없이 한 화면(12/29 석스님 15:28 "총평은 사설 처럼", 15:29 "한페이지에 잘 맞춰.. 다른 것도 비슷하네").
  // 본문은 두 단, 옆 칸은 그림과 회사, 아래 띠는 왜와 볼 것. 높이는 화면에 고정하고 page()가 글자 크기, 줄 간격, 문단 사이 차례로 맞춰 두 단과 옆 칸이 같은 선에서 끝나게 한다
  // 본문 문단이 <p>가 아니라 <tx-p>인 까닭: textfit.js는 글꼴이 다 뜨면 꺼 둔 <p>의 줄 맞춤까지 되돌린다. 이 문단들의 줄은 page()만 맞춘다
  const NUMS = /\d[\d,.]*(?:조|억|만)?(?:[\d,]+만)?\s?(?:%|달러(?!대))/g, brk = t => t.replace(/(\S)\((?=\d{4}\.)/g, '$1<span class="z4"> </span>(');
  const lead = t => { const s = esc(t).replace(NUMS, '<b class="n">$&</b>'), m = s.match(/^.*?[다까요]\.(?=\s|$)/); return brk(m ? `<strong>${m[0]}</strong>${s.slice(m[0].length)}` : s); };
  // 출처 이름은 낱말째 줄을 바꾼다: 사파리는 '사업보고서(10-K)'를 여는 괄호 뒤에서 가른다
  const whole = t => String(t).split(' ').map(w => [...w].reduce((n, c) => n + (c > '\u1100' ? 1 : .6), 0) <= 10 ? `<tx-n>${esc(w)}</tx-n>` : esc(w)).join(' ');
  const srcs = h => { const L = h.src || [], one = s => `${s.url ? `<a href="${esc(s.url)}" target="_blank" rel="noopener"><tx-w>${whole(s.name)}</tx-w></a>` : `<b>${whole(s.name)}</b>`}${s.at ? ` <small>${ymd(s.at)}</small>` : ''}`; return L.length > 1 ? `<details class="src4"><summary>출처 ${L.length}곳</summary><ul>${L.map(s => `<li>${one(s)}</li>`).join('')}</ul></details>` : L.length ? `<div class="src4"><div class="o1"><small>출처</small> ${one(L[0])}</div></div>` : '<span></span>'; };
  const foot4 = (l, h, r) => `<nav class="ft4" aria-label="앞뒤 글" data-textfit="off">${l}${srcs(h)}${r}</nav>`, to = (href, small, t) => `<a href="${href}"><small>${small}</small><span>${esc(t)}</span></a>`;
  function article(e, i, test) {
    const H = (e.front || {}).hot || [], h = H[i], d = dayOf(edDate(e)), S = study(e), W = S ? '장' : '기사', end = S && i && i === H.length - 1;
    const go = (k, t) => H[k] ? to(`#front/${d}/${k + 1}`, t, H[k].title) : k < 0 && (e.front || {}).editorial ? to(`#front/${d}/0`, '‹ 앞 글', '오늘의 총평') : to(`#front/${d}`, t, S ? '표지로' : '첫 장으로');
    const band = (S || !h.why ? [[S ? '이 장에서 가져갈 것' : '그래서', h.so]] : [['왜 중요한가', h.why], ['무엇을 보나', h.watch], ...(h.guess ? [['예측', h.guess.say, `그럴 가능성 ${h.guess.p}%, ${ymd(h.guess.by)}에 확인한다. ${h.guess.wrong}`]] : [])]).filter(x => x[1]);
    const side = `${fig(h.fig)}${S ? '' : firms(h.us, '영향을 받는 미국 기업')}${S || h.fig ? '' : keys(h.keys)}${end ? `<section class="rv4"><h2>${NUM[H.length] || H.length} 장에서 가져갈 것</h2><ol>${H.map((x, k) => `<li><b>${k + 1}</b><p data-textfit="off">${esc(x.so)}</p></li>`).join('')}</ol></section>` : ''}`;
    return `<article class="s3 s4 pg4${side ? '' : ' solo'}" data-textfit="off">
      <p class="s3-back" data-textfit="off"><a href="#front/${d}">‹ ${S ? '표지' : '첫 장'}</a><span>${test}${day(d)}, ${S ? `${H.length}장 중 ${i + 1}장` : `${i + 1}위`}</span></p>
      ${S ? `<div class="pgb" aria-hidden="true">${H.map((_, k) => `<i${k <= i ? ' class="on"' : ''}></i>`).join('')}</div>` : ''}
      <header class="ah4" data-textfit="off"><h1>${esc(h.title)}</h1><p>${esc(h.what || h.line)}</p>${S ? '' : by(h)}</header>
      <div class="mn4"><div class="tx4">${(h.text || []).map(p => `<tx-p role="paragraph">${brk(esc(p))}</tx-p>`).join('')}</div>${side ? `<div class="sd" style="--f:${((h.fig || {}).rows || []).length}">${side}</div>` : ''}</div>
      ${end ? '' : `<div class="bn4" data-textfit="off">${band.map(([t, p, q]) => `<section><h2>${t}</h2><p data-textfit="off">${esc(dot(p))}</p>${q ? `<small data-textfit="off">${esc(q)}</small>` : ''}</section>`).join('')}</div>`}
      ${foot4(go(i - 1, H[i - 1] ? `‹ 앞 ${W}` : '‹ 처음'), h, go(i + 1, H[i + 1] ? `다음 ${W} ›` : '모두 읽음'))}
    </article>`;
  }
  // 하루 총평: 12월 25일 제14호까지의 총평 전문처럼 고딕 두 단에 문단 첫 문장이 굵은 사설 한 편
  function opinion(e, test) {
    const r = e.front.editorial, H = e.front.hot || [], d = dayOf(edDate(e)), T = r.essay || [...(r.text || []), ...(r.why || []).map(w => `${w.h}. ${w.p}`)];
    return `<article class="s3 s4 pg4 solo es4" data-textfit="off">
      <p class="s3-back" data-textfit="off"><a href="#front/${d}">‹ 첫 장</a><span>${test}${day(d)}, 하루 총평</span></p>
      <header class="ah4" data-textfit="off"><h1>${esc(r.title)}</h1></header>
      <div class="mn4"><div class="tx4">${T.map(p => `<tx-p role="paragraph">${lead(p)}</tx-p>`).join('')}</div></div>
      ${foot4(to(`#front/${d}`, '‹ 처음', '첫 장으로'), {}, H[0] ? to(`#front/${d}/1`, '1위 기사 ›', H[0].title) : '<span></span>')}
    </article>`;
  }
  // 한 화면 맞춤. 글자를 키울 수 있는 만큼 키우고, 남은 몫은 줄 간격, 그래도 남으면 문단 사이에 나눈다. 15px에서도 안 들어가면(창이 아주 낮으면) free로 풀어 아래로 읽게 한다
  // 맞춘 뒤에 회사 이름 링크, 늦게 온 글꼴, 머리띠 높이(아이패드 홈 화면 앱의 상태 줄)로 줄이 밀리면 끝줄이 잘린다(12/30 20:12 석스님 "세부 기사들 한페이지에 맞춰줘").
  // 그래서 링크를 먼저 걸고 맞추고, 바뀔 때마다 다시 재서 넘쳤으면 give(비워 둘 줄 수)를 늘려 다시 맞춘다
  let paged = '', give = 0;
  const hd = () => (document.querySelector('header.top') || {}).offsetHeight || 0;
  function cut() {
    const b = document.querySelector('.pg4'); if (!b || innerWidth < 800 || b.classList.contains('free')) return false;
    const T = b.querySelector('.tx4'), D = b.querySelector('.sd'), B = T.getBoundingClientRect(), r = document.createRange(), H = document.documentElement;
    r.selectNodeContents(T); return H.scrollHeight > innerHeight + 1 || (D && D.scrollHeight > D.clientHeight + 2) || [...r.getClientRects()].some(q => q.width > 1 && (q.left > B.right + 3 || q.bottom > B.bottom + 3));
  }
  const stub = p => { const r = document.createRange(), w = document.createTreeWalker(p, 4), C = []; while (w.nextNode()) for (let i = 0; i < w.currentNode.data.length; i++) if (w.currentNode.data[i].trim()) C.push([w.currentNode, i]); const Y = C.slice(-4).map(([n, i]) => { r.setStart(n, i); r.setEnd(n, i + 1); const q = r.getBoundingClientRect(); return q.top + q.height / 2; }); return Math.max(...Y) - Math.min(...Y) > parseFloat(getComputedStyle(p).fontSize) * .6; };   // 글자 단위로 꺾어 끝줄에 '다.'만 남는 것은 쓰지 않는다
  const again = () => { paged = ''; sized = ''; page(); fit(); }, sure = () => { document.querySelectorAll('.pg4 .jb').forEach(p => { if (stub(p)) { p.classList.remove('jb'); if (window.EvenFit) EvenFit.fit(p); } }); while (give < 3 && cut()) { give++; paged = ''; page(); } };
  let late; const recheck = () => { clearTimeout(late); late = setTimeout(sure, 60); };
  function page(ev) {
    const b = document.querySelector('.pg4'); if (!b) return;
    const key = [innerWidth, innerHeight, hd()].join(); if (ev && ev.type === 'resize' && key === paged && b.dataset.ok) return; paged = key; b.dataset.ok = 1;
    const T = b.querySelector('.tx4'), D = b.querySelector('.sd'), P = [...T.children], E = window.EvenFit, N = b.querySelector('.bn4'), set = (k, v) => b.style.setProperty(k, v);
    [...P, ...b.querySelectorAll('.jp,.bn4 p,.bn4 small')].forEach(p => { if (E) E.undo(p); p.classList.remove('jb'); p.style.marginTop = ''; }); T.style.height = ''; b.classList.remove('free', 'few', 'low', 'gl'); if (N) b.insertBefore(N, b.querySelector('.ft4')); ['--k', '--lh', '--s', '--pm'].forEach(k => b.style.removeProperty(k));
    if (innerWidth < 800) return;
    // 문단의 네모가 아니라 글자의 네모로 잰다: 사파리는 두 단에 걸친 문단의 네모를 하나로 합쳐 준다
    const rg = document.createRange(), inT = () => { rg.selectNodeContents(P[P.length - 1]); const B = T.getBoundingClientRect(), L = rg.getClientRects(), z = L[L.length - 1], h = (parseFloat(getComputedStyle(P[0]).lineHeight) - z.height) / 2; return z.left < B.right && z.bottom + h + give * z.height <= B.bottom + 1; }, inD = () => !D || D.scrollHeight <= D.clientHeight + 1;
    // 단 하나의 끝: 그 단에서 시작한 문단(맨 위는 뺌) G와 칸 바닥까지 남은 높이 left
    const cols = () => parseInt(getComputedStyle(T).columnCount) || 1, r = document.createRange();
    const end4 = c => { const B = T.getBoundingClientRect(), w = B.width / cols(), at = i => Math.floor((i.left - B.left + 2) / w), c0 = getComputedStyle(P[0]), hl = (parseFloat(c0.lineHeight) - parseFloat(c0.fontSize) * 1.2) / 2, G = []; let bot = 0, n = 0;
      P.forEach(p => { r.selectNodeContents(p); const L = [...r.getClientRects()].filter(q => q.width > 1), M = L.filter(q => at(q) === c); if (!M.length) return; if (n && at(L[0]) === c) G.push(p); n++; bot = Math.max(bot, ...M.map(q => q.bottom)); });
      return {G, n, left: B.bottom - hl - bot - 1}; };
    const left4 = () => Array.from({length: cols()}, (_, c) => end4(c).left);
    const most = (lo, hi, put, ok) => { put(lo); if (!ok()) return null; while (lo < hi) { const m = (lo + hi + 1) >> 1; put(m); if (ok()) lo = m; else hi = m - 1; } put(lo); return lo; };
    const K = x => set('--k', x / 100), LH = x => set('--lh', x / 100), Z = x => set('--s', x / 100), M = x => set('--pm', x / 100), S = [], clear = () => P.forEach(p => { if (E) E.undo(p); p.classList.remove('jb'); p.style.marginTop = ''; });
    // 줄을 맞춘 뒤에도 낱말 사이가 반 글자 넘게 벌어진 글은 신문처럼 글자 단위로 줄을 바꾼다(12/30 디자인팀 "옆 줄의 1.5배")
    const wide = p => { const fs = parseFloat(getComputedStyle(p).fontSize), w = document.createTreeWalker(p, 4), g = document.createRange(); let m = 0; while (w.nextNode()) { const n = w.currentNode, t = n.data; for (let i = 1; i < t.length - 1; i++) if (t[i] === ' ') { g.setStart(n, i); g.setEnd(n, i + 1); m = Math.max(m, g.getBoundingClientRect().width / fs); } } return m; };
    const even = p => { const way = [() => E.fit(p), () => { E.fit(p); E.fit(p, 'tight'); }, () => p.classList.add('jb')]; let m = 9, at = 0;
      const go = n => { E.undo(p); p.classList.remove('jb'); return way[n](); };
      for (let n = 0; n < 3; n++) { const q = go(n), a = n === 2 && stub(p) ? 9 : wide(p); if (a < m - .02) { m = a; at = n; } if (n === at && m <= .5 && !(q && q.gp > .18)) return; if (n === 1 && m <= .5) break; } go(at); };
    const side = () => { S.length = 0; if (D) S.push(...D.querySelectorAll('.jp,.bn4 p,.bn4 small')); if (!E) return; let z = parseFloat(b.style.getPropertyValue('--s')) * 100 || 100; S.forEach(even); while (D && !inD() && z > 92) { Z(z -= 2); S.forEach(even); } if (D && !inD()) S.forEach(p => { E.undo(p); p.classList.remove('jb'); }); };   // 옆 칸 글도 본문과 같은 양쪽 맞춤(12/30 20:14 석스님 "오른쪽 아래 글자 정렬 상태")
    // 글이 짧으면 옆 칸을 넓히고, 옆 칸에 든 것이 적으면(그림 하나, 회사 한 곳) 아래 띠를 옆 칸으로 옮겨 채운다
    const tall = D && getComputedStyle(D).display === 'grid', few = D && T.textContent.length < 850; let top = 125;
    if (few) b.classList.add('few');
    if (D && !tall && N) { D.style.alignSelf = 'start'; const h = D.offsetHeight; D.style.alignSelf = ''; if (h < T.clientHeight * .66) { D.append(N); if (inD()) top = 145; else b.insertBefore(N, b.querySelector('.ft4')); } }
    Z(90); LH(160); let k = most(94, 190, K, inT), lo = 160; if (k == null) { b.classList.add('low'); lo = 146; LH(lo); M(42); k = most(94, 100, K, inT); }
    const C = [], m0 = b.classList.contains('low') ? 42 : 50; let open = false;
    if (tall && few) { LH(175); Z(125); const M = T.parentElement; most(94, 135, K, () => inD() && M.scrollHeight <= M.clientHeight + 1); if (E) P.forEach(p => E.fit(p)); side(); return; }   // 아이패드 세로에서 글이 짧으면 한 단으로 쓰고 남는 높이는 그림이 받는다
    if (k == null || most(90, Math.max(100, Math.min(top, k)), Z, inD) == null) {   // 창이 아주 낮다: 글자는 그대로 두고 두 단이 끝까지 차는 가장 낮은 높이로 푼다
      b.classList.add('free'); K(100); LH(165); Z(100); const H = x => { T.style.height = `${2800 - x * 4}px`; }; H(700); const h = D && getComputedStyle(D).display === 'flex' ? D.offsetHeight : 0; most(0, Math.floor((2800 - h) / 4), H, inT); C.push([0, 100, 165, 70]); open = true;
    }
    // 문단 사이를 빈 줄 하나로 두어 두 단의 줄이 나란히 간다(12/30 디자인팀). 글자와 줄 간격만 고르고, 단 끝은 한 줄 차이까지 둔다
    const grid = () => { b.classList.add('gl'); const G = [];
      for (const w of [0, 1]) { b.classList.toggle('ow', !!w); for (let j = 0; j < 10; j++) { const x = Math.min(k, 145) - j * 3; if (x < 94) break; K(x); const l = most(150, 190, LH, inT); if (l != null) G.push([Math.max(...left4()) + j * 2 + w * 6 + (l < 160 ? 12 : 0), x, l, w]); } }
      G.sort((x, y) => x[0] - y[0]); let best = null;
      const put = ([, x, l, w]) => { b.classList.toggle('ow', !!w); clear(); K(x); LH(l); if (E) P.forEach(even); while (!inT() && l > 148) LH(--l); if (!inT()) return 999; while (l < 190) { LH(l + 1); if (!inT()) { LH(l); break; } l++; } return Math.max(...left4()) / parseFloat(getComputedStyle(P[0]).lineHeight); };
      for (const c of G.slice(0, 6)) { const f = put(c); if (!best || f < best[0]) best = [f, c]; if (f < .5) break; }
      if (best && best[0] < 1.3) { put(best[1]); side(); return true; } b.classList.remove('gl', 'ow'); clear(); return false; };
    if (!open && grid()) return;
    const seek = () => { C.length = 0; for (let j = 0; j < 7 && k - j >= 94; j += 2) {   // 두 단은 글자, 줄 간격, 문단 사이가 모두 같다. 문단 사이를 키울 수 있는 만큼 키운 뒤 두 단 끝에 남는 높이가 가장 작은 벌부터 써 본다
      K(k - j); M(m0); const l1 = most(lo, 190, LH, inT); for (let l = l1; l != null && l >= Math.max(lo, l1 - 10); l -= 2) { LH(l); const m = most(m0, 130, M, inT); if (m == null) continue; C.push([Math.max(...left4()) + j * 2, k - j, l, m]); M(m0); } }
      C.sort((x, y) => x[0] - y[0]); C.length = Math.min(C.length, 9); for (let j = 0; j < 8; j++) C.push([999, k - j, lo, m0]); };   // 끝의 여덟은 줄 맞춤 뒤 모두 넘칠 때 글자를 한 단계씩 줄이는 길
    const lay = (c, cap = .45) => { clear(); K(c[1]); LH(c[2]); M(c[3]);
      if (E) P.forEach(even);
      if (most(m0, 135, M, inT) == null) { M(m0); for (let l = c[2]; !inT() && l > 146; l--) LH(l - 1); }   // 줄 맞춤 뒤 한두 줄이 밀렸으면 문단 사이와 줄 간격을 조금 되돌린다
      if (!inT()) return 999;
      const fs = parseFloat(getComputedStyle(P[0]).fontSize);
      for (let i = 0; i < cols(); i++) { const {G, left, n} = end4(i), m0 = G.length && parseFloat(getComputedStyle(G[0]).marginTop);   // 남은 몇 픽셀만 그 단의 문단 앞에 나눈다(글자 크기의 절반 안쪽)
        for (let add = Math.min(left / (G.length || 1), fs * cap), t = 0; G.length && add > .5 && t < 7; add *= .8, t++) { G.forEach(p => { p.style.marginTop = (m0 + add).toFixed(2) + 'px'; }); if (inT() && end4(i).n === n) break; G.forEach(p => { p.style.marginTop = ''; }); } }
      return Math.max(...left4()); };
    const go = () => { let best = null; for (const c of C) { if (best && best[0] < 999 && c[0] === 999) break; const f = lay(c); if (!best || f < best[0]) best = [f, c]; if (f < 11) break; } return best; };
    b.classList.remove('ow'); if (open) { lay(C[0], 1.8); return side(); }
    seek(); let best = go(); if (best && best[0] > 20) { const f = lay(best[1], 1); best = [f, best[1], 1]; }
    if (best && best[0] > 20) { b.classList.add('ow'); seek(); const o = go(); if (o && o[0] < best[0]) best = o; else b.classList.remove('ow'); }   // 단 끝에 한 줄만 남는 것까지 허락하면 맞는지
    if (best) lay(best[1], best[2] || .45); side();
  }
  addEventListener('resize', () => { give = 0; page({type: 'resize'}); recheck(); });
  if (document.fonts) { document.fonts.ready.then(() => { page(); recheck(); }); document.fonts.addEventListener('loadingdone', recheck); }
  if (window.CoLink && CoLink.ready) CoLink.ready.then(recheck);
  if (window.ResizeObserver) { const h = document.querySelector('header.top'); let was = 0; if (h) new ResizeObserver(() => { const n = hd(); if (was && n !== was) { document.documentElement.style.setProperty('--hd', n + 'px'); give = 0; again(); recheck(); } was = n; }).observe(h); }
  function show(el, e, {art}) {
    const H = (e.front || {}).hot || [], i = Number(art) - 1, was = el.dataset.s3, ed = String(art) === '0' && (e.front || {}).editorial, open = ed || (Number.isInteger(i) && H[i]), test = e.sample || e.rehearsal ? '시험 판, ' : '';
    if (open && was === 'front') keepY = scrollY;
    el.innerHTML = ed ? opinion(e, test) : open ? article(e, i, test) : front(e, test);
    el.dataset.s3 = open ? 'art' : 'front';
    if (window.CoLink && CoLink.run) CoLink.run(el);   // 링크를 먼저 걸고 줄을 맞춘다
    give = 0; if (!open) { bind(el, e); fit(); } else { page(); recheck(); }
    if (open) scrollTo(0, 0); else if (was === 'art') scrollTo(0, keepY);
  }
  window.BRIEF_SHEET4 = {show};
})();
