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
  const srcs = (x, n) => { const r = uniq([...(x.proof || []), ...x.src]), a = uniq([r[0], r.find(s => s.name !== r[0].name)]); return a.slice(0, n).map(link).join(' '); };
  const from = (x, k) => x.src.filter(s => s.from === k);
  // 두 곳이 함께 전한 소식: 기사와 X가 각각 무엇을 말했는지 나란히
  const pair = x => `<li data-rel="${esc(x.rel)}"><h3 data-textfit="off">${esc(x.title)}</h3><p>${esc(x.sum)}</p>
    <dl data-textfit="off"><div><dt>기사와 리포트</dt><dd>${esc(x.sides.p)}</dd></div><div><dt>X</dt><dd>${esc(x.sides.g)}</dd></div></dl>
    <p class="xw" data-textfit="off">${level(x.level)}${x.rel === '다름' ? `<b class="lv" data-level="다름">${REL.다름}</b>` : ''} ${uniq([from(x, '피클')[0], from(x, '그록봇')[0], ...(x.proof || [])]).slice(0, 3).map(link).join(' ')}</p></li>`;
  // 갈래 이름은 그 갈래의 첫 소식과 단의 첫 소식 위에만 보인다(cut이 고른다). 접은 소식은 제목만 남으므로 제목에도 원문 주소를 건다
  const news = (x, i) => { const u = safe((x.proof || []).concat(x.src)[0].url); return `<li data-i="${i}" data-t="${esc(x.topic)}"><h2>${esc(x.topic)}</h2><h3 data-textfit="off">${level(x.level)}${x.rel === '다름' ? `<b class="lv" data-level="다름" title="기사와 X가 서로 다르게 전함">${REL.다름}</b>` : ''}${u ? `<a href="${u}" target="_blank" rel="noopener">${esc(x.title)}</a>` : esc(x.title)}</h3><p class="sum"${innerWidth < 600 ? ' data-textfit="off"' : ''}>${esc(x.sum)}</p><p class="xs" data-textfit="off">${srcs(x, 2)}</p></li>`; };
  function page(e, d, test, day) {
    const X = e.x, top = X.items.filter(x => x.rel).slice(0, 2), r = X.read || {}, g = [];
    X.items.forEach((x, i) => { if (top.includes(x)) return; let t = g.find(y => y.t === x.topic); if (!t) g.push(t = {t: x.topic, x: []}); t.x.push(news(x, i)); });
    return `<article class="s3 s3-art s3-x"><p class="s3-back"><a href="#front/${d}">‹ 첫 장</a><span>${test}${day}</span></p>
      <header class="ah"><h1 data-textfit="off">소식 정리</h1><p data-textfit="off">기사와 리포트 ${r.피클 || 0}건, X 글 ${r.그록봇 || 0}개를 소식 ${X.items.length}개로 묶었다.<span class="hint"> +를 누르면 요약이 펴진다.</span></p></header>
      ${top.length ? `<section class="xt" aria-label="기사와 X가 함께 전한 소식"><h2>기사와 X가 함께 전한 소식</h2><ol class="n${top.length}">${top.map(pair).join('')}</ol></section>` : ''}
      <div class="xg"><ol>${g.map(t => t.x.join('')).join('')}</ol><ol></ol><ol></ol></div></article>`;
  }
  // 긴 낱말이 다음 줄로 밀려 한 줄이 크게 비는 글은 양쪽으로 늘리지 않는다(글자 사이가 벌어져 보인다). 줄 맞춤이 손대기 전에 한 번만 잰다
  function loose(g) {
    g.querySelectorAll('.sum:not([data-m])').forEach(p => {
      p.dataset.m = 1;
      if (p.dataset.textfit || !p.firstChild || p.firstChild !== p.lastChild) return;
      const r = document.createRange(), box = p.getBoundingClientRect(), row = new Map(), old = p.style.textAlign;
      p.style.setProperty('text-align', 'left', 'important'); r.selectNodeContents(p);
      for (const q of r.getClientRects()) row.set(Math.round(q.top), Math.max(row.get(Math.round(q.top)) || 0, q.right));
      const w = [...row].sort((a, b) => a[0] - b[0]).slice(0, -1).map(y => box.right - y[1]);
      if (w.some(y => y > box.width * .085)) p.dataset.textfit = 'off'; else p.style.textAlign = old;
    });
  }
  // 갈래 차례를 지키며 세 단의 길이가 가장 고르게 되는 자리에서 자른다. 넓은 화면은 한 장에 끝나도록 덜 중요한 소식부터 요약을 접고 제목만 남긴다
  // 낮은 노트북 창에서는 요약을 더 접기보다 조금 내려 읽게 한다(아이패드 가로 높이까지)
  const tall = a => parseFloat(getComputedStyle(a).minHeight) + Math.max(0, 1024 - innerHeight);
  const GAP = 12, HEAD = 26;
  // 접힌 소식의 제목을 누르면 그 자리에서 요약과 출처가 펴진다. 편 뒤에는 다시 접지 않는다
  document.addEventListener('click', ev => {
    const x = ev.target.closest && ev.target.closest('.s3-x .xg li.min'); if (!x || !ev.target.closest('h3')) return;
    ev.preventDefault(); x.classList.remove('min'); x.dataset.open = 1; const a = x.closest('.s3-x'); a.dataset.hold = 1; x.querySelector('h3').removeAttribute('aria-expanded');
  });
  const fold = (x, on) => { x.classList.toggle('min', on); const h = x.querySelector('h3'); on ? h.setAttribute('aria-expanded', 'false') : h.removeAttribute('aria-expanded'); };
  function fit(el) {
    const a = el.querySelector('.s3-x'), g = a && a.querySelector('.xg');
    if (!g || a.dataset.hold) return;
    const ol = [...g.children], li = [...g.querySelectorAll('li')], wide = innerWidth >= 1280, n = li.length;
    if (!n) return;
    loose(g);
    if (ro) { ro.disconnect(); ro.observe(a); }
    li.forEach(x => { x.classList.remove('min', 'top', 'xcont'); x.hidden = false; });
    if (innerWidth < 900) { ol[0].append(...li); let k = 0; li.forEach((x, i) => { const t = !i || li[i - 1].dataset.t !== x.dataset.t; k = t ? 0 : k + 1; x.classList.toggle('top', t); fold(x, k > 1); }); return; }      // 휴대폰은 갈래마다 둘만 펴 둔다
    const full = li.map(x => x.offsetHeight); li.forEach(x => x.classList.add('min')); const low = li.map(x => x.offsetHeight);
    const room = wide ? tall(a) - (a.offsetHeight - g.offsetHeight) - 15 : Infinity;
    const less = li.map((x, i) => i).sort((x, y) => li[y].dataset.i - li[x].dataset.i);      // 원고는 중요한 차례다
    const size = (h, p, q) => { let s = 0; for (let i = p; i < q; i++) if (h[i]) s += h[i] + (s ? GAP : 0) + (i === p || li[i - 1].dataset.t !== li[i].dataset.t ? HEAD : 0); return s; };
    const cut = h => { let best = [Infinity]; for (let p = 1; p < n - 1; p++) { const l = size(h, 0, p); if (l >= best[0]) break; for (let q = p + 1; q < n; q++) { const m = Math.max(l, size(h, p, q), size(h, q, n)); if (m < best[0]) best = [m, p, q]; } } return best; };
    const h = [...full]; let c = n > 2 ? cut(h) : [0, 1, 2], k = 0;
    for (; k < n && c[0] > room; k++) { h[less[k]] = low[less[k]]; c = cut(h); }
    // 자리가 남으면 갈래마다 위에서부터 다시 편다(아래 것만 펴져 들쭉날쭉해 보이지 않게)
    for (let j = k - 1; j >= 0; j--) { const i = less[j], was = h[i]; if (i && li[i - 1].dataset.t === li[i].dataset.t && h[i - 1] !== full[i - 1]) continue; h[i] = full[i]; const t = cut(h); if (t[0] > room) h[i] = was; else c = t; }
    // 모두 접고도 넘칠 때만 뒤의 소식을 뺀다
    for (let j = 0; j < n && c[0] > room; j++) { h[less[j]] = 0; c = cut(h); }
    li.forEach((x, i) => { x.hidden = !h[i]; fold(x, h[i] !== full[i]); const s = i < c[1] ? 0 : i < c[2] ? 1 : 2; x.classList.toggle('top', i === 0 || i === c[1] || i === c[2] || li[i - 1].dataset.t !== x.dataset.t); x.classList.toggle('xcont', i > 0 && li[i - 1].dataset.t === x.dataset.t); ol[s].append(x); });
  }
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => fit(document), 120); });
  document.fonts && document.fonts.ready.then(() => fit(document));
  // 줄 맞춤(textfit)이 뒤늦게 줄 수를 바꾸면 한 번 더 맞춘다
  const ro = window.ResizeObserver && new ResizeObserver(([r]) => { const a = r.target; if (innerWidth >= 1280 && a.isConnected && a.offsetHeight > tall(a) + 1) requestAnimationFrame(() => fit(document)); });
  // 첫 장 맨 아래에서 이 지면으로 가는 한 줄
  const door = (e, d) => !e.x ? '' : `<nav class="xd" data-textfit="off" aria-label="소식 정리"><a href="#front/${d}/x"><b>소식 정리 ${e.x.items.length}개 <u>›</u></b><span>${esc(e.x.line)}</span></a></nav>`;
  window.BRIEF_SHEET3X = {page, door, fit};
})();
