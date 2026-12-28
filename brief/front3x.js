/* 새 브리프의 한 지면 「소식 정리」(2026-12-29 08:01 석스님 "피클이 올려주는 정보랑 그록봇이 보내는 정보 합쳐서 한페이지").
   원고는 판의 x 칸(core/newsum/newsum.py가 만들고 lock.py가 넣는다). 주소 #front/<판>/x. 글자 크기와 색은 front3.css의 것을 그대로 쓴다. */
(() => {
  const MEAN = {소문: '뒷받침하는 원문이 없음', 주장: '누군가의 전망, 계산이나 의견', 사실: '발표나 취재로 뒷받침됨'}, REL = {같음: '같은 내용', 다름: '서로 다름', 보탬: '서로 보탬'};
  const safe = u => /^https:\/\//.test(u || '') ? esc(u) : '';
  const md = t => { const m = /^\d{4}-(\d\d)-(\d\d)/.exec(t || ''); return m ? `${+m[1]}/${+m[2]}` : esc(t || ''); };
  const link = s => { const t = `${esc(s.name)} ${md(s.at)}`; return safe(s.url) ? `<a href="${safe(s.url)}" target="_blank" rel="noopener">${t}</a>` : `<span>${t}</span>`; };
  // 거의 모두 사실이라 사실에는 표시를 달지 않는다. 주장과 소문만 눈에 띄게
  const level = l => l === '사실' ? '' : `<b class="lv" data-level="${esc(l)}" title="${MEAN[l] || ''}">${esc(l)}</b>`;
  const uniq = r => r.filter((s, i) => s && r.findIndex(y => y && (y.url ? y.url === s.url : y.name === s.name)) === i);
  const srcs = (x, n) => { const r = uniq([...(x.proof || []), ...x.src]), a = uniq([r[0], r.find(s => s.name !== r[0].name)]); return `${x.rel === '다름' ? `<b>${REL.다름}</b>` : ''} ${a.slice(0, n).map(link).join(' ')}`; };
  const from = (x, k) => x.src.filter(s => s.from === k);
  // 두 곳이 함께 전한 소식: 기사와 X가 각각 무엇을 말했는지 나란히
  const pair = x => `<li data-rel="${esc(x.rel)}"><h3 data-textfit="off">${esc(x.title)}</h3><p>${esc(x.sum)}</p>
    <dl data-textfit="off"><div><dt>기사와 리포트</dt><dd>${esc(x.sides.p)}</dd></div><div><dt>X</dt><dd>${esc(x.sides.g)}</dd></div></dl>
    <p class="xw" data-textfit="off">${level(x.level)} <b>${REL[x.rel] || ''}</b> ${uniq([from(x, '피클')[0], from(x, '그록봇')[0], ...(x.proof || [])]).slice(0, 3).map(link).join(' ')}</p></li>`;
  // 접은 소식은 제목만 남으므로 제목에도 원문 주소를 건다
  const news = x => `<li><h3 data-textfit="off">${level(x.level)}${safe((x.proof || []).concat(x.src)[0].url) ? `<a href="${safe((x.proof || []).concat(x.src)[0].url)}" target="_blank" rel="noopener">${esc(x.title)}</a>` : esc(x.title)}</h3><p class="sum"><span class="t">${esc(x.sum)}</span> ${srcs(x, 2)}</p></li>`;
  // 갈래를 세 단에 고루 나눈다. 긴 갈래부터 가장 짧은 단에 넣고, 단 안에서는 중요한 차례
  function columns(items) {
    const g = [];
    items.forEach((x, i) => { let t = g.find(y => y.t === x.topic); if (!t) g.push(t = {t: x.topic, i, n: 60, x: []}); t.x.push(x); t.n += 90 + x.title.length + x.sum.length; });
    const c = [0, 1, 2].map(() => ({n: 0, g: []}));
    [...g].sort((a, b) => b.n - a.n).forEach(t => { const m = c.reduce((a, b) => b.n < a.n ? b : a); m.n += t.n; m.g.push(t); });
    return c.filter(y => y.g.length).sort((a, b) => Math.min(...a.g.map(t => t.i)) - Math.min(...b.g.map(t => t.i)))
      .map(y => `<div>${y.g.sort((a, b) => a.i - b.i).map(t => `<section><h2>${esc(t.t)}</h2><ol>${t.x.map(news).join('')}</ol></section>`).join('')}</div>`).join('');
  }
  function page(e, d, test, day) {
    const X = e.x, top = X.items.filter(x => x.rel).slice(0, 2), rest = X.items.filter(x => !top.includes(x)), r = X.read || {};
    return `<article class="s3 s3-art s3-x"><p class="s3-back"><a href="#front/${d}">‹ 첫 장</a><span>${test}${day} · 소식 정리</span></p>
      <header class="ah"><h2>기사와 리포트 ${r.피클 || 0}건, X 글 ${r.그록봇 || 0}개를 읽고 소식 ${X.items.length}개로 묶었다. 표시가 없으면 발표나 취재로 확인된 일이다</h2><h1 data-textfit="off">${esc(X.line)}</h1></header>
      ${top.length ? `<section class="xt" aria-label="두 곳이 함께 전한 소식"><h2>두 곳이 함께 전한 소식</h2><ol class="n${top.length}">${top.map(pair).join('')}</ol></section>` : ''}
      <div class="xg">${columns(rest)}</div></article>`;
  }
  // 넓은 화면은 한 장에 끝낸다. 넘치면 가장 긴 단의 뒤쪽 소식부터 요약을 접고 제목만 남긴다(좁은 화면은 모두 보인다)
  function fit(el) {
    const a = el.querySelector('.s3-x'), cols = [...el.querySelectorAll('.xg>div')];
    if (!a || !cols.length) return;
    const all = [...a.querySelectorAll('.xg li')], h = c => [...c.querySelectorAll('h2,li:not([hidden])')].reduce((n, x) => n + x.offsetHeight + 9, 0);
    all.forEach(x => { x.classList.remove('min'); x.hidden = false; });
    if (ro) { ro.disconnect(); ro.observe(a); }
    if (innerWidth < 1280) return;
    const lim = parseFloat(getComputedStyle(a).minHeight) + 1, over = () => a.offsetHeight > lim;
    for (let k = 0; k < 60 && over(); k++) {
      const open = q => cols.map(c => [h(c), [...c.querySelectorAll(q)].pop()]).filter(y => y[1]).sort((x, y) => y[0] - x[0]).map(y => y[1])[0];
      const li = open('li:not(.min):not([hidden])');
      if (li) { li.classList.add('min'); continue; }
      const last = open('li:not([hidden])');      // 모두 접고도 넘칠 때만 뒤의 소식을 뺀다
      if (!last) break;
      last.hidden = true;
    }
    // 접고 남은 자리가 있으면 단마다 앞의 소식부터 다시 편다. 하나가 안 들어가면 그 단은 거기까지
    all.forEach(x => { if (x.hidden) { x.hidden = false; if (over()) x.hidden = true; } });
    cols.forEach(c => [...c.querySelectorAll('.min:not([hidden])')].every(x => { x.classList.remove('min'); return !over() || !x.classList.add('min') && false; }));
  }
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => fit(document), 120); });
  document.fonts && document.fonts.ready.then(() => fit(document));
  // 줄 맞춤(textfit)이 뒤늦게 줄 수를 바꾸면 한 번 더 맞춘다
  const ro = window.ResizeObserver && new ResizeObserver(([r]) => { const a = r.target; if (innerWidth >= 1280 && a.isConnected && a.offsetHeight > parseFloat(getComputedStyle(a).minHeight) + 1) requestAnimationFrame(() => fit(document)); });
  // 첫 장 맨 아래에서 이 지면으로 가는 한 줄
  const door = (e, d) => !e.x ? '' : `<nav class="xd" data-textfit="off" aria-label="소식 정리"><a href="#front/${d}/x"><b>소식 정리</b><span>${esc(e.x.line)}</span><i>${e.x.items.length}개</i><u>›</u></a></nav>`;
  window.BRIEF_SHEET3X = {page, door, fit};
})();
