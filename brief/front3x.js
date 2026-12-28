/* 새 브리프의 한 지면 「소식 정리」(2026-12-29 08:01 석스님 "피클이 올려주는 정보랑 그록봇이 보내는 정보 합쳐서 한페이지").
   원고는 판의 x 칸(core/newsum/newsum.py가 만들고 lock.py가 넣는다). 주소 #front/<판>/x. 글자 크기와 색은 front3.css의 것을 그대로 쓴다. */
(() => {
  const MEAN = {소문: '뒷받침하는 원문이 없음', 주장: '누군가의 전망, 계산이나 의견', 사실: '발표나 취재로 뒷받침됨'}, REL = {같음: '같은 내용', 다름: '서로 다름', 보탬: '서로 보탬'};
  const safe = u => /^https:\/\//.test(u || '') ? esc(u) : '';
  const md = t => { const m = /^\d{4}-(\d\d)-(\d\d)/.exec(t || ''); return m ? `${+m[1]}/${+m[2]}` : esc(t || ''); };
  const link = s => { const t = `${esc(s.name)} ${md(s.at)}`; return safe(s.url) ? `<a href="${safe(s.url)}" target="_blank" rel="noopener">${t}</a>` : `<span>${t}</span>`; };
  const level = l => `<b class="xl" data-level="${esc(l)}" title="${MEAN[l] || ''}">${esc(l)}</b>`;
  const srcs = (x, n) => `<p class="xw" data-textfit="off">${level(x.level)} ${[...(x.proof || []), ...x.src].slice(0, n).map(link).join(' ')}</p>`;
  const from = (x, k) => x.src.filter(s => s.from === k);
  // 두 곳이 함께 전한 소식: 기사와 X가 각각 무엇을 말했는지 나란히
  const pair = x => `<li data-rel="${esc(x.rel)}"><h3 data-textfit="off">${esc(x.title)}</h3><p>${esc(x.sum)}</p>
    <dl data-textfit="off"><div><dt>기사와 리포트</dt><dd>${esc(x.sides.p)}</dd></div><div><dt>X</dt><dd>${esc(x.sides.g)}</dd></div></dl>
    <p class="xw" data-textfit="off">${level(x.level)} <b>${REL[x.rel] || ''}</b> ${[...from(x, '피클').slice(0, 1), ...from(x, '그록봇').slice(0, 1), ...(x.proof || []).slice(0, 1)].map(link).join(' ')}</p></li>`;
  const news = x => `<li><h3 data-textfit="off">${esc(x.title)}</h3><p class="sum">${esc(x.sum)}</p>${srcs(x, 2)}</li>`;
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
    const X = e.x, both = X.items.filter(x => x.rel), top = [...both.filter(x => x.rel === '다름'), ...both.filter(x => x.rel !== '다름')].slice(0, 2), rest = X.items.filter(x => !top.includes(x)), r = X.read || {};
    return `<article class="s3 s3-art s3-x"><p class="s3-back"><a href="#front/${d}">‹ 첫 장</a><span>${test}${day} · 소식 정리</span></p>
      <header class="ah"><h2>기사와 리포트 ${r.피클 || 0}건, X 글 ${r.그록봇 || 0}개를 읽고 소식 ${X.items.length}개로 묶었다</h2><h1 data-textfit="off">${esc(X.line)}</h1></header>
      ${top.length ? `<section class="xt" aria-label="두 곳이 함께 전한 소식"><h2>두 곳이 함께 전한 소식</h2><ol class="n${top.length}">${top.map(pair).join('')}</ol></section>` : ''}
      <div class="xg">${columns(rest)}</div></article>`;
  }
  // 넓은 화면은 한 장에 끝낸다. 넘치면 가장 긴 단의 뒤쪽 소식부터 요약을 접고 제목과 출처만 남긴다(좁은 화면은 모두 보인다)
  function fit(el) {
    const a = el.querySelector('.s3-x'), cols = [...el.querySelectorAll('.xg>div')];
    if (!a || !cols.length) return;
    const all = [...a.querySelectorAll('.xg li')], h = c => [...c.children].reduce((n, s) => n + s.scrollHeight, 0);
    all.forEach(x => { x.classList.remove('min'); x.hidden = false; });
    if (innerWidth < 1280) return;
    const lim = parseFloat(getComputedStyle(a).minHeight);
    for (let k = 0; k < 60 && a.offsetHeight > lim + 1; k++) {
      const c = cols.reduce((x, y) => h(y) > h(x) ? y : x), li = [...c.querySelectorAll('li:not(.min):not([hidden])')].pop() || [...c.querySelectorAll('li:not([hidden])')].pop();
      if (!li) break;
      if (li.classList.contains('min')) li.hidden = true; else li.classList.add('min');
    }
  }
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => fit(document), 120); });
  document.fonts && document.fonts.ready.then(() => fit(document));
  // 첫 장 맨 아래에서 이 지면으로 가는 한 줄
  const door = (e, d) => !e.x ? '' : `<nav class="xd" data-textfit="off" aria-label="소식 정리"><a href="#front/${d}/x"><b>소식 정리</b><span>${esc(e.x.line)}</span><i>${e.x.items.length}개</i><u>›</u></a></nav>`;
  window.BRIEF_SHEET3X = {page, door, fit};
})();
