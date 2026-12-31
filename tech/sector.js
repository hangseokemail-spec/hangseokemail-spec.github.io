/* 셈은 sector.py가 끝냈고 여기서는 그리기만 한다. 주소: sector.html(섹터 견줌), sector.html#tech(그 섹터의 회사들), #tech/2(둘째 쪽) */
(() => {
  const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '%', whole = v => (Math.round(v) > 0 ? '+' : Math.round(v) < 0 ? '−' : '') + Math.abs(Math.round(v)) + '%', cl = v => v > 0 ? 'pos' : v < 0 ? 'neg' : '';
  const day = d => { const [y, m, a] = d.split('-').map(Number); return `${m}월 ${a}일` };
  const WORD = { up: '200일선 위', near: '200일선 근처', down: '200일선 아래' }, SORT = { cap: '큰 회사부터', hi: '200일선 위로 먼 곳부터', lo: '200일선 아래로 먼 곳부터', ret: '많이 오른 곳부터' };
  const main = $('#main'), got = {};
  let IX, sort = 'cap', seq = 0;
  // 화면 크기에 맞는 칸 수. 한 칸에 이름, 주가, RSI가 다 읽히는 가장 작은 크기로 나눈다
  function shape(n) {
    const w = innerWidth, h = innerHeight - 60;
    let x = w < 600 ? 2 : w < 1000 ? 3 : 4, y = Math.max(1, Math.min(w < 1000 ? 5 : 3, Math.floor((h - 90) / (w < 600 ? 168 : 200))));
    if (n <= 9 && w >= 600 && y >= 3) { x = 3; y = 3 }
    if (w < 600 && h > 700 && n > x * y && n <= 10) y = 5;   // 빅테크 아홉 곳은 휴대폰에서도 한 쪽에
    if (n && n < x * y) y = Math.ceil(n / x);
    if (w < 600) y = Math.ceil(n / 2);return [x, Math.max(1, y)];
  }
  const path = (a, X, Y, keep = () => true) => { let o = '', pen = false; a.forEach((v, i) => { if (v == null || !keep(i)) { pen = false; return } o += `${pen ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`; pen = true }); return o };
  // 색이 바뀌는 자리에서 선이 끊기지 않게 다음 점까지 잇는다
  function runs(a, s, X, Y) {
    let o = '';
    for (let i = 0; i < a.length - 1;) { let j = i + 1; while (j < a.length - 1 && s[j] === s[i]) j++; o += `<path d="${path(a.slice(i, j + 1), k => X(k + i), Y)}" fill="none" stroke="${{ 0: 'var(--on)', 3: 'var(--off)' }[s[i]] || 'var(--ink)'}" stroke-width="1.8" stroke-linejoin="round"/>`; i = j }
    return o;
  }
  function chart(r) {
    const n = r.c.length, X = i => i / (n - 1 || 1) * 300, Y = v => 97 - v / 999 * 94;
    return `<svg viewBox="0 0 300 100" preserveAspectRatio="none" aria-hidden="true"><path d="${path(r.m, X, Y)}" fill="none" stroke="var(--mute)" stroke-width="1.5" stroke-dasharray="4 3"/>${runs(r.c, r.s, X, Y)}</svg>`;
  }
  function rsi(r) {
    const n = r.r.length, X = i => i / (n - 1 || 1) * 300, Y = v => 25 - (Math.min(85, Math.max(15, v)) - 15) / 70 * 24;
    return `<svg class="rsi" viewBox="0 0 300 26" preserveAspectRatio="none" aria-hidden="true"><rect y="${Y(70)}" width="300" height="${Y(30) - Y(70)}" fill="var(--hair)"/><path d="${path(r.r, X, Y)}" fill="none" stroke="var(--ink)" stroke-width="1.2"/></svg>`;
  }
  const cell = r => `<a class="c ${r.light || ''}" href="./#${esc(r.t)}" aria-label="${esc(r.n)}, ${r.light ? WORD[r.light] : '200일선이 아직 없음'}, ${r.whole ? '1년' : '상장 뒤'} ${sg(r.ret)}"><div class="t"><b class="${r.n.length>7?"ln":""}">${esc(r.n)}</b><em class="${cl(innerWidth < 600 ? Math.round(r.ret) : r.ret)}">${innerWidth < 600 ? whole(r.ret) : sg(r.ret)}</em></div>
<div class="d"><span>${r.gap == null ? `${day(r.from)} 상장` : `<i class="tag">${{up:'위',near:'근처',down:'아래'}[r.light]} ${r.light==='near'?sg(r.gap):Math.abs(r.gap).toFixed(1)+'%'}</i>`}</span><span>RSI <b>${r.rsi ?? '없음'}</b></span></div>${chart(r)}${innerWidth < 600 ? '' : rsi(r)}</a>`;

  function breadth(r) {
    const L = r.line, n = L.length, X = i => i / (n - 1) * 300, Y = v => 98 - v * .96, d = path(L, X, Y);
    return `<svg viewBox="0 0 300 100" preserveAspectRatio="none" aria-hidden="true"><defs><clipPath id="hi"><rect width="300" height="50"/></clipPath><clipPath id="lo"><rect y="50" width="300" height="50"/></clipPath></defs>${[["hi","--on"],["lo","--off"]].map(([c,v])=>`<g clip-path="url(#${c})"><path d="${d}L300 50L0 50Z" fill="var(${v})" opacity=".2"/><path d="${d}" fill="none" stroke="var(${v})" stroke-width="2" stroke-linejoin="round"/></g>`).join("")}<path d="M0 50H300" stroke="var(--mute)" stroke-width="1"/></svg>`;
  }
  function home() {
    const [x] = shape(0), all = IX.rows.slice(1), rows = [IX.rows[0], ...all.sort((a, b) => b.on / b.have - a.on / a.have)];
    const on = all.reduce((s, r) => s + r.on, 0), have = all.reduce((s, r) => s + r.have, 0), move = r => r.was == null ? '' : r.on === r.was ? '지난주와 같음' : `지난주보다 ${Math.abs(r.on - r.was)}곳 ${r.on > r.was ? '늘어남' : '줄어듦'}`;
    document.body.classList.remove('long');
    main.innerHTML = `<div class="bar"><h2>${have}곳 중 ${on}곳이 200일선 위</h2><p>지난 1년. 가운데 줄이 절반이고 넘으면 빨강, 못 넘으면 파랑</p><div class="r"><button type="button" class="q" id="how">읽는 법</button></div></div>
<div class="grid" style="--x:${x};--y:${12 / x}">${rows.map(r => `<a class="c" href="#${r.k}"><div class="t"><b>${r.n}</b><em class="pc ${r.on*2>=r.have?"pos":"neg"}">${Math.round(100 * r.on / r.have)}%</em></div><div class="d"><span>${r.have}곳 중 <b>${r.on}곳</b></span><span>${r.was==null?'':r.on===r.was?(innerWidth<600?'그대로':'지난주와 같음'):`${innerWidth<380?'':'지난주 '}${r.on>r.was?'+':'−'}${Math.abs(r.on-r.was)}곳`}</span></div>${breadth(r)}</a>`).join('')}</div>`;
    document.title = '섹터별 추세';
  }
  async function firms(k, page) {
    const me = ++seq;
    try { got[k] ??= await fetch(`data/s/${k}.json?v=${IX.asof}`).then(r => { if (!r.ok) throw 0; return r.json() }) }
    catch { if (me === seq) main.innerHTML = '<p class="load">이 섹터의 자료를 받지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>'; return }
    if (me !== seq) return;
    const o = got[k], R = [...o.rows], g = r => r.gap ?? null, late = (a, b, f) => a == null ? 1 : b == null ? -1 : f(a, b);
    if (sort === 'hi') R.sort((a, b) => late(g(a), g(b), (p, q) => q - p)); if (sort === 'lo') R.sort((a, b) => late(g(a), g(b), (p, q) => p - q)); if (sort === 'ret') R.sort((a, b) => b.ret - a.ret);
    const [x, y] = shape(R.length), per = x * y, pages = Math.ceil(R.length / per); page = Math.min(pages, Math.max(1, page));
    const s = IX.rows.find(r => r.k === k), to = p => `${k}${p > 1 ? '/' + p : ''}`;
    document.body.classList.toggle('long', innerWidth < 600 && R.length > 10);const q=c=>o.rows.filter(r=>r.light===c).length,no=o.rows.filter(r=>!r.light).length;main.innerHTML = `<div class="bar"><button type="button" id="back">전체</button><select id="pick" aria-label="섹터 고르기">${IX.rows.map(r => `<option value="${r.k}"${r.k === k ? ' selected' : ''}>${r.n}</option>`).join('')}</select>
<p class="lg">200일선 <i class="tag up">위 ${q("up")}곳</i><i class="tag near">근처 ${q("near")}곳</i><i class="tag down">아래 ${q("down")}곳</i>${no?`<span>새로 상장 ${no}곳</span>`:""}<span class="yr">오른쪽 위는 1년 수익률</span></p><div class="key"><button type="button" class="q" id="how">읽는 법</button></div>
<div class="r"><select id="sort" aria-label="차례">${Object.entries(SORT).map(([v, w]) => `<option value="${v}"${v === sort ? ' selected' : ''}>${w}</option>`).join('')}</select>${pages > 1 ? `<button type="button" id="prev" aria-label="앞쪽"${page < 2 ? ' disabled' : ''}>앞</button><span class="pg">${page} / ${pages}</span><button type="button" id="next" aria-label="다음 쪽"${page >= pages ? ' disabled' : ''}>뒤</button>` : ''}</div></div>
<div class="grid" style="--x:${x};--y:${y}">${R.slice((page - 1) * per, page * per).map(cell).join('')}</div>`;
    document.title = o.n + ' 섹터별 추세';
    $('#pick').onchange = e => location.hash = e.target.value;
    $('#sort').onchange = e => { sort = e.target.value; location.hash === '#' + k ? firms(k, 1) : location.hash = k };
    $('#back').onclick = () => location.hash = '';
    if (pages > 1) { $('#prev').onclick = () => location.hash = to(page - 1); $('#next').onclick = () => location.hash = to(page + 1) }
  }
  function how() {
    const d = $('#help'), P = IX.past;
    d.innerHTML = `<h2>읽는 법</h2><table><tr><th><i class="tag up">위</i></th><td>200일선보다 ${IX.near}% 넘게 높음</td></tr><tr><th><i class="tag near">근처</i></th><td>200일선에서 ${IX.near}% 안쪽</td></tr><tr><th><i class="tag down">아래</i></th><td>200일선보다 ${IX.near}% 넘게 낮음</td></tr></table>
<p>회사 칸의 큰 선은 1년 주가입니다. 200일선 위에 있던 때는 빨강, 아래에 있던 때는 파랑이고 점선이 200일선입니다.${innerWidth < 600 ? '' : ' 맨 아래 가는 선은 RSI이고 색을 깐 띠가 30에서 70 사이입니다.'}</p>
<p><b>색은 지금 자리만 알려 줍니다.</b> 지난 5년을 세어 보니 석 달 뒤 S&amp;P 500보다 더 오른 경우가 위 ${P.up[0]}%, 근처 ${P.near[0]}%, 아래 ${P.down[0]}%로 거의 같았습니다. 빨강이라고 사라는 뜻이 아니고 파랑이라고 팔라는 뜻도 아닙니다. 지금 명단에 있는 회사만 세어 사라진 회사는 빠졌습니다.</p>
<p>상장한 지 200거래일이 안 된 회사는 위와 아래를 나누지 않고, 1년이 안 된 회사의 수익률은 상장 첫날 종가부터 셉니다. 알파벳처럼 주식이 두 가지인 회사는 한 번만 셉니다.</p><button type="button" id="shut">닫기</button>`;
    d.showModal();
  }
  addEventListener('click', e => { if (e.target.closest('#how')) how(); else if (e.target.closest('#shut') || e.target.id === 'help') $('#help').close() });
  function go() { const [k, p] = location.hash.slice(1).split('/'); if (!IX) return; IX.rows.some(r => r.k === k) ? firms(k, +p || 1) : (seq++, home()) }
  addEventListener('hashchange', go);
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(go, 120) });
  addEventListener('keydown', e => { if (e.target.matches('select') || $('#help').open) return; if (e.key === 'ArrowRight') $('#next')?.click(); if (e.key === 'ArrowLeft') $('#prev')?.click() });
  fetch('data/s/index.json', { cache: 'no-cache' }).then(r => r.json()).then(j => { IX = j; $('#asof').textContent = day(j.asof) + ' 미국 장 마감'; go() }).catch(() => main.innerHTML = '<p class="load">자료를 받지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>');
})();
