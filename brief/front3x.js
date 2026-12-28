/* 새 브리프의 한 지면 「X에서 먼저 보인 것」(2026-12-29 석스님 "그록봇이 주는 정보를 가지고 아예 한페이지를 만들자").
   원고는 판의 x 칸(core/grok/xpage/xpage.py가 만들고 lock.py가 넣는다). 주소 #front/<판>/x. 글자 크기와 색은 front3.css의 것을 그대로 쓴다. */
(() => {
  const MEAN = {소문: '확인할 원문이 없음', 주장: '말한 사람의 계산이나 판단', 사실: '다른 출처에서 확인함'};
  const kst = t => { const d = new Date(new Date(t).getTime() + 324e5); return `${d.getUTCMonth() + 1}/${d.getUTCDate()} ${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`; };
  const safe = u => /^https:\/\//.test(u || '') ? esc(u) : '#';
  const link = (u, t) => `<a href="${safe(u)}" target="_blank" rel="noopener">${t}</a>`;
  // 짧은 날짜 고리가 혼자 다음 줄로 떨어지지 않게 마지막 낱말과 묶는다
  const glue = (t, a) => { const i = t.lastIndexOf(' '); return `${t.slice(0, i + 1)}<span class="nb">${t.slice(i + 1)} ${a}</span>`; };
  const track = l => `<p class="xl" data-textfit="off" data-level="${esc(l)}" title="${MEAN[l] || ''}">${esc(l)}</p>`;
  const score = s => s ? `<span>지난 말 ${s.n}개 중 ${s.right}개 맞음</span>` : '';
  const who = (x, full) => `<p class="xw" data-textfit="off"><b>${esc(x.who)}</b> <span>${esc(x.role || '')}</span>${full ? ` <span>${esc(x.kind)}</span>` : ''} ${score(x.score)} ${link(x.url, `${kst(x.posted)} 원글`)}</p>`;
  const proof = (x, short) => `<p class="xc" data-textfit="off">${short && x.level === '사실' ? '<b>확인</b>' : esc(x.check)}${(x.src || []).map(s => ` ${link(s.url, `${esc(s.name)}${s.at ? ` ${esc(s.at)}` : ''}`)}`).join('')}</p>`;
  // 전체에서 차지하는 몫(whole)이면 막대 칸 전체가 100%다. 30%가 거의 다 찬 것처럼 보이지 않게
  const fig = (r, t, whole) => { if (!r || r.length < 2) return ''; const top = whole ? 100 : Math.max(...r.map(x => x.v), 1e-9); return `<div class="fig" role="group" data-textfit="off"><h3>${esc(t || '숫자로 보면')}</h3><div class="gap${whole ? ' whole' : ''}">${r.map(x => `<span>${esc(x.label)}</span><span class="t"><i data-v="${x.v}"${x.on ? ' class="on"' : ''} style="width:${(x.v / top * 100).toFixed(2)}%"></i></span><b>${esc(x.show)}</b>`).join('')}</div></div>`; };
  // 따로 보면 작은 사실을 이어 얻은 뜻. 글 하나를 옮긴 지면이 되지 않게 하는 자리(석스님 12/29 07:22)
  const chain = x => `<div class="xj"><h2>이어 읽으면</h2>${(x.join || []).length ? `<ol>${x.join.map(j => `<li>${glue(esc(j.fact), link(j.url, esc(j.on || '원문')))}</li>`).join('')}</ol>` : ''}<p class="so" data-textfit="off">${esc(x.so)}</p>${ours(x)}</div>`;
  const ours = x => x.ours && x.ours.say ? `<p class="xo" data-textfit="off"><b>우리 기록</b> ${esc(x.ours.say)}</p>` : '';
  const signal = x => `<li>${track(x.level)}<h3 data-textfit="off">${esc(x.title)}</h3><p>${esc(x.say)}</p><p class="so" data-textfit="off">${esc(x.so)}</p>${ours(x)}<div class="xz">${proof(x, 1)}${who(x)}</div></li>`;
  function split(s) {
    const side = x => `<div><h3>${esc(x.stand)}</h3><p>${esc(x.say)}</p><p class="xw"><b>${esc(x.who)}</b> ${score(x.score)} ${link(x.url, '원글')}</p></div>`;
    return `<section class="xs" aria-label="의견이 갈리는 곳"><div class="xh" data-textfit="off"><h2>의견이 갈리는 곳</h2><h3 class="q">${esc(s.q)}</h3></div><div class="vs">${side(s.a)}${side(s.b)}</div><p class="see"><b>가려질 때${s.on ? ` ${esc(s.on)}` : ''}</b> ${esc(s.see)}</p></section>`;
  }
  const row = (k, c, x, body) => `<li><b data-textfit="off" class="${c}">${k}</b><p>${link(x.url, body)} ${esc(x.text)}${x.why ? ` <span>${esc(x.why)}</span>` : ''}</p></li>`;
  const md = s => String(s || '').slice(5).split('-').map(Number).join('/');
  const waits = r => (r.wait || []).map(x => row(md(x.check_on), 'no', x, esc(x.who))).join('');
  // 답이 나온 말이 셋보다 적으면 확인할 날이 가까운 말로 채운다. 쉬는 날은 둘을 나란히 둔다
  function record(r, rest) {
    if (!r) return '';
    const rows = (r.rows || []).map(x => row(x.result, x.result === '맞음' ? 'ok' : 'no', x, `${esc(x.who)} ${kst(x.posted).split(' ')[0]}`)).join(''), w = rest && r.n ? '' : waits(r);
    return `<section class="xr" aria-label="먼저 나온 말, 그 뒤"><div class="xh" data-textfit="off"><h2>먼저 나온 말, 그 뒤</h2><h3 class="q">${r.n ? `지금까지 가려진 ${r.n}개 중 ${r.right}개가 맞았다` : '확인할 날이 가까운 말'}</h3></div><ol>${rows}${w}</ol><p class="see"><b>기다리는 말 ${r.open || 0}개</b> ${(r.wait || []).length && (r.wait || []).length < r.open ? `가운데 날이 가까운 ${r.wait.length}개다. ` : ''}날짜가 되면 맞았는지 가려 여기에 싣는다.</p></section>`;
  }
  const waiting = r => !r || !r.n || !(r.wait || []).length ? '' : `<section class="xr" aria-label="답을 기다리는 말"><div class="xh" data-textfit="off"><h2>답을 기다리는 말</h2><h3 class="q">확인할 날이 가까운 차례</h3></div><ol>${waits(r)}</ol></section>`;
  function page(e, d, test, day) {
    const X = e.x, L = X.lead, S = X.signals || [], n = (X.read || {}).posts || 0, a = (X.read || {}).accounts || 0;
    const top = `<p class="s3-back"><a href="#front/${d}">‹ 첫 장</a><span>${test}${day} · X에서 먼저 보인 것</span></p>`;
    const read = `X 글 ${n}개, 계정 ${a}개를 ${L ? `읽고 ${S.length + 1}개를 골랐다` : '읽었다'}`;
    if (!L) return `<article class="s3 s3-art s3-x">${top}<header class="ah"><h2>${read}</h2><h1 data-textfit="off">오늘은 X에서 새로 보인 변화가 없다</h1><p>검색하면 바로 나오는 이야기이거나 근거를 찾지 못한 글뿐이었다.</p></header><div class="xb${X.split || waiting(X.record) ? '' : ' one'}">${X.split ? split(X.split) : ''}${record(X.record, !X.split)}${X.split ? '' : waiting(X.record)}</div></article>`;
    return `<article class="s3 s3-art s3-x">${top}
      <header class="ah"><h2>${read}</h2><h1 data-textfit="off">${esc(L.title)}</h1></header>
      <section class="xt" aria-label="가장 먼저 볼 것"><div><p class="big">${esc(L.say)}</p>${fig(L.nums, L.num_title, L.num_whole)}<div class="xp">${track(L.level)}${who(L, 1)}</div></div><div>${chain(L)}${proof(L)}</div></section>
      <ol class="xg n${S.length}" aria-label="함께 보인 것">${S.map(signal).join('')}</ol>
      <div class="xb${X.split ? '' : ' one'}">${X.split ? split(X.split) : ''}${record(X.record)}</div></article>`;
  }
  // 첫 장 맨 아래에서 이 지면으로 가는 한 줄
  const door = (e, d) => !e.x ? '' : `<nav class="xd" data-textfit="off" aria-label="X에서 먼저 보인 것"><a href="#front/${d}/x"><b>X에서 먼저 보인 것</b><span>${esc(e.x.lead ? e.x.lead.title : '오늘은 새로 보인 변화가 없다')}</span>${e.x.lead ? `<i>${esc(e.x.lead.level)}</i>` : ''}<u>›</u></a></nav>`;
  window.BRIEF_SHEET3X = {page, door};
})();
