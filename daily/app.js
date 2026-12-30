/* Seoks Daily. 잠긴 판을 받아 그린다. 글과 숫자는 이 저장소에 없고, 로그인 뒤 /api/radar/daily가 준다. */
(() => {
const $ = s => document.querySelector(s);
const e = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const day = d => { const [y, m, n] = d.split('-').map(Number); return `${y}년 ${m}월 ${n}일 ${'일월화수목금토'[new Date(y, m - 1, n).getDay()]}요일`; };
const md = d => { const p = d.split('-').map(Number); return `${p.at(-2)}월 ${p.at(-1)}일`; };
const ps = a => (a || []).map(t => `<p>${e(t)}</p>`).join('');
const big = n => `<span class="big">${e(n.v)}${n.u ? `<small>${e(n.u)}</small>` : ''}</span>`;
let D = null;
/* 글자와 간격의 배율. 넓은 화면은 창에 맞춰 함께 커지고, 내려 읽는 좁은 화면은 1이다(daily.css의 갈림과 같은 조건) */
const fit = () => { const w = innerWidth, h = innerHeight; document.documentElement.style.setProperty('--u', w <= 800 ? 1 : Math.max(.84, Math.min(1.7, w / 1366, h / 905)).toFixed(3)); };
fit(); addEventListener('resize', fit);

/* 그림: 칸 크기를 재어 그 크기대로 그린다(글자가 늘어나거나 눌리지 않게) */
function draw(box) {
  const f = box._f, W = box.clientWidth, H = box.clientHeight; if (!f || W < 40 || H < 30) return;
  const P = f.pts, v = P.map(p => p[1]), mini = f.mini, fs = mini ? 0 : Math.max(14, Math.min(20, H / 14)), top = mini ? 24 : fs * 1.7, bot = mini ? 26 : f.kind === 'bar' ? Math.max(38, fs * 1.9) : fs * 1.9;
  const u = f.unit || '', say = x => (f.dp != null ? x.toFixed(f.dp) : String(x)) + u;
  let lo = Math.min(...v), hi = Math.max(...v); if (f.kind === 'bar') { lo = Math.min(0, lo); hi = Math.max(0, hi); } const low = lo;
  // 큰 선 그림에서 가장 낮은 값이 가장 높은 값의 절반보다 작으면 바닥을 0으로 둔다(차이가 부풀어 보이지 않게)
  if (f.kind !== 'bar' && !mini && lo > 0 && lo < hi / 2) lo = 0;
  if (f.dom) [lo, hi] = f.dom; if (hi === lo) hi = lo + 1;
  const y = x => top + (hi - x) / (hi - lo) * (H - top - bot);
  let s = '';
  if (f.kind === 'bar') {
    const w = W / P.length, wide = t => [...t].reduce((n, c) => n + (c > '~' ? .92 : c === ' ' ? .28 : .62), 0), one = (w - 6) / Math.max(...P.map(p => wide(p[0]))), b = Math.min(w * .62, 90);
    // 이름이 한 줄에 안 들면 띄어쓰기에서 두 줄로 나눈다
    const two = one < 16, ls = two ? Math.max(12, Math.min(14, (w - 4) / Math.max(...P.flatMap(p => p[0].split(' ').map(wide))))) : Math.min(fs, one), txt = (t, x, y) => `<text x="${x}" y="${y}" font-size="${ls}" text-anchor="middle">${e(t)}</text>`;
    const name = (l, x) => two ? l.split(' ').map((t, k) => txt(t, x, H - 4 - (l.split(' ').length - 1 - k) * ls * 1.2)).join('') : txt(l, x, H - fs * .3);
    P.forEach(([l, x], i) => { const cx = w * (i + .5), on = i === (f.on ?? P.length - 1), y0 = y(Math.max(0, x)), h = Math.max(2, Math.abs(y(0) - y(x)));
      s += `<rect class="bar${on ? ' on' : ''}" x="${cx - b / 2}" y="${y0}" width="${b}" height="${h}"/><text class="${on ? 'end' : ''}" x="${cx}" y="${y0 - fs * .45}" font-size="${fs}" text-anchor="middle">${e(say(x))}</text>${name(l, cx)}`; });
    s = `<line class="base" x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}"/>` + s;
  } else {
    // 끝 숫자는 점 오른쪽 빈 자리에 쓴다. 선이 글자를 지나지 않는다
    const r = mini ? 4 : 6, n = P.length - 1, tw = (t, z) => [...t].reduce((a, c) => a + (/[.,\s]/.test(c) ? .3 : c > '~' ? .92 : .64), 0) * z, Rs = [f.rule || []].flat().filter(q => q.v > lo && q.v < hi), R = Rs[0], room = mini ? (R ? tw(R.t, 14) + r + 6 : r * 2) : Math.max(tw(say(v[n]), fs), R ? tw(R.t, fs) : 0) + r * 2 + 6, x = i => r + i / n * (W - r - room), z = mini ? 14 : fs;
    const rs = mini ? 14 : fs;
    s = `<line class="base" x1="0" x2="${W}" y1="${H - bot + 4}" y2="${H - bot + 4}"/>`;
    for (const R of Rs) { const ry = y(R.v), ey = y(v[n]), gap = !mini && Math.abs(ry - ey) < fs * 1.2 ? (ry <= ey ? ey - fs * 1.2 : ey + fs * 1.2) : ry; s += `<line class="rule" x1="0" x2="${W - room}" y1="${ry}" y2="${ry}"/><text x="${W - room + r + 6}" y="${gap + rs * .36}" font-size="${rs}">${e(R.t)}</text>`; }
    s += `<path class="ln" stroke-width="${mini ? 2 : 3}" d="M${P.map((p, i) => x(i).toFixed(1) + ' ' + y(p[1]).toFixed(1)).join('L')}"/><circle class="dot" cx="${x(n)}" cy="${y(v[n])}" r="${r}"/>`;
    const at = (i, t, yy) => { const w = tw(t, z), q = Math.max(0, Math.min(W - w, x(i) - w / 2)); return `<text x="${q}" y="${yy}" font-size="${z}">${e(t)}</text>`; };
    if (mini && f.dom) s += '';   // 0부터 100까지 그대로 그리니 기준선이면 된다
    else if (mini) s += at(v.indexOf(Math.max(...v)), '최고 ' + say(Math.max(...v)), z * .9) + at(v.indexOf(low), '최저 ' + say(low), H - 4);
    else {
      if (n - v.indexOf(hi) > n * .08) s += at(v.indexOf(hi), say(hi), Math.max(fs, y(hi) - fs * .6));
      s += `<text class="end" x="${x(n) + r + 6}" y="${y(v[n]) + fs * .36}" font-size="${fs}">${e(say(v[n]))}</text><text x="0" y="${H - fs * .2}" font-size="${fs}">${e(P[0][0])}</text><text x="${x(n) + r}" y="${H - fs * .2}" font-size="${fs}" text-anchor="end">${e(P[n][0])}</text>`;
    }
  }
  box.innerHTML = `<svg class="fig" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${e(f.t || '')}">${s}</svg>`;
}
const seen = new ResizeObserver(L => L.forEach(x => draw(x.target)));
let figs = [];
const pic = f => { if (!f || !f.pts || f.pts.length < 2) return '<div class="pic"></div>'; figs.push(f); return `<div class="pic no-fit" data-f="${figs.length - 1}"></div>`; };
// 바닥이 0이 아닌 선 그림은 그 사실을 밝힌다
const floor = f => { const v = f.pts.map(p => p[1]), a = Math.min(...v); return f.kind !== 'bar' && a > 0 && a >= Math.max(...v) / 2 ? `세로 눈금은 ${f.dp != null ? a.toFixed(f.dp) : a}${f.unit || ''}부터` : ''; };
const cap = f => f ? `<p class="cap">${e([f.t, floor(f), f.src].filter(Boolean).join('. '))}</p>` : '<p></p>';
const srcs = L => L?.length ? `<div class="srcs" data-textfit="off">근거: ${L.map(s => s.u ? `<a href="${e(s.u)}" target="_blank" rel="noopener">${e(s.t)}</a>` : e(s.t)).join(', ')}</div>` : '';
const key = n => n ? `<div class="key">${big(n)}<p class="cap" data-textfit="off">${e(n.l)}</p></div>` : '<div></div>';

const V = {
  front: () => `<div class="front${D.articles.length < 2 ? ' one' : ''}">${D.articles.map((a, i) => `<a class="lead" href="#a${i + 1}"><p class="kick" data-textfit="off">${e(a.kick)}</p><h2>${e(a.h)}</h2><p class="dek">${e(a.dek)}</p>${key(a.num)}${pic(a.fig)}<span class="more">이어서 읽기</span></a>`).join('')}</div>`,
  art(i) {
    const a = D.articles[i], len = s => s.p.join('').length + 40, all = a.body.reduce((n, s) => n + len(s), 0); let n = 0, cut = a.body.length;
    // 두 단의 길이가 가장 비슷해지는 소제목에서 나눈다
    let best = 1e9; a.body.forEach((s, k) => { if (k && Math.abs(all - 2 * n) < best) { best = Math.abs(all - 2 * n); cut = k; } n += len(s); });
    const col = L => `<div>${L.map(s => `<section><h3>${e(s.h)}</h3>${ps(s.p)}</section>`).join('')}</div>`, o = D.articles.length > 1 ? (i ? 0 : 1) : null;
    return `<article class="art"><div class="l"><p class="kick" data-textfit="off">${e(a.kick)}</p><h1>${e(a.h)}</h1><p class="ans">${e(a.ans)}</p>${key(a.num)}${pic(a.fig)}${cap(a.fig)}</div>
    <div class="r"><div class="text">${col(a.body.slice(0, cut))}<div>${col(a.body.slice(cut)).slice(5, -6)}${srcs(a.src)}</div></div>
    <div><div class="foot"><div><h3>이 답이 틀릴 수 있는 이유</h3><p>${e(a.con)}</p></div><div><h3>다음에 볼 날</h3><ul>${a.next.map(x => `<li><b>${e(md(x.d))}</b><span>${e(x.t)}</span></li>`).join('')}</ul></div></div>
    <div class="hop"><a class="more" href="#front">두 편 모두 보기</a>${o == null ? '' : `<a class="more" href="#a${o + 1}">다른 기사 읽기</a>`}</div></div></div></article>`;
  },
  ind() {
    const x = D.ind, last = x.cards.map(c => c.date).sort().at(-1), weeks = c => Math.round((new Date(c.hist.at(-1)[0]) - new Date(c.hist[0][0])) / 6048e5), late = c => (new Date(last) - new Date(c.date)) / 864e5 > 3, d = c => c.chg == null ? '' : `<span class="${c.chg > 0 ? 'up' : c.chg < 0 ? 'down' : ''}">${c.chg > 0 ? '▲ +' : c.chg < 0 ? '▼ −' : ''}${Math.abs(c.chg).toFixed(c.dp ?? 2)}${e(c.cu || '')}</span>`;
    return `<div class="ind"><div class="sum"><h1>${e(x.h)}</h1><p>${e(x.sum)}</p></div>
    <div class="cards">${x.cards.map(c => `<div class="card"><h2>${e(c.n)}</h2><div>${big(c)}</div><p class="chg" data-textfit="off">${d(c)} <span class="cap${late(c) ? ' old' : ''}">${e(md(c.date))}${late(c) ? ' 기준' : ''}</span></p>${pic({ pts: c.hist, mini: 1, rule: { vix: { v: 20, t: '20' }, fg: [{ v: 25, t: '25' }, { v: 75, t: '75' }] }[c.id], dom: c.id === 'fg' ? [0, 100] : null, dp: c.dp, t: `${c.n}, ${md(c.hist[0]?.[0] || c.date)}부터` })}<p class="cap from" data-textfit="off">${c.hist.length > 1 ? `${e(md(c.hist[0][0]))}부터${weeks(c) < 16 ? `<b class="old"> ${weeks(c)}주치</b>` : ''}` : ''}</p><p>${e(c.why)}</p></div>`).join('')}</div>
    <div class="rows"><div><h2>방금 나온 숫자</h2>${x.out.length ? `<ul class="days">${x.out.map(o => `<li><b>${e(md(o.d))}</b><span>${e(o.t)}</span></li>`).join('')}</ul>` : `<p>${e(x.none || '오늘은 새로 나온 큰 지표가 없습니다.')}</p>`}</div><div><h2>곧 나올 숫자</h2><ul class="days two">${x.ahead.map(o => `<li><b>${e(md(o.d))}</b><span>${e(o.t)}</span></li>`).join('')}</ul></div></div></div>`;
  },
  res() {
    const r = D.res;
    return `<article class="res"><div class="l"><p class="kick" data-textfit="off">${e(r.org)}, ${e(md(r.date))}</p><h1>${e(r.h)}</h1>${key(r.num)}${ps(r.p)}${r.fig ? pic(r.fig) + cap(r.fig) : ''}${srcs(r.src)}</div>
    <div class="r"><h2>다른 기관은 어떻게 보나</h2>${r.others.map(o => `<div class="oth"><h3>${e(o.org)}<span>${e(md(o.date))}</span></h3><p>${e(o.p)}</p></div>`).join('')}<div class="split"><div class="in"><h2>갈리는 곳</h2><p>${e(r.split)}</p></div></div></div></article>`;
  },
};
/* 글이 제 칸에 꼭 차는 글자 배율을 고른다. 가장 작게 해도 넘치면 아래를 흐려 더 있음을 알린다 */
function fill(T) {
  if (innerWidth <= 800) return;
  let t = T.matches('.res .l') ? 1 : 1.2; const over = () => T.scrollHeight - T.clientHeight > 1;
  for (T.style.setProperty('--t', t); over() && t > .88; T.style.setProperty('--t', t)) t = +(t - .02).toFixed(2);
  const cue = () => T.classList.toggle('long', T.scrollHeight - T.clientHeight - T.scrollTop > 48); T.onscroll = cue; setTimeout(cue, 700);
}
let at = null, wait = 0; const again = () => { clearTimeout(wait); wait = setTimeout(go, 200); };
addEventListener('resize', again); document.fonts?.addEventListener('loadingdone', again);   // 글꼴이 늦게 오면 줄 수가 달라진다
function go() {
  if (!D) return;
  const h = location.hash.slice(1), i = /^a[1-9]$/.test(h) ? +h[1] - 1 : -1, t = h === 'ind' && D.ind ? 'ind' : h === 'res' && D.res ? 'res' : 'front';
  figs = []; seen.disconnect();
  $('#page').innerHTML = D.articles[i] ? V.art(i) : V[t]();
  document.querySelectorAll('.pic[data-f]').forEach(b => { b._f = figs[+b.dataset.f]; draw(b); seen.observe(b); });
document.querySelectorAll('.text,.res .l,.res .r').forEach(fill);
  document.querySelectorAll('#tabs a').forEach(a => a.setAttribute('aria-selected', a.hash === '#' + t));
  if (at !== h) scrollTo(0, 0); at = h;
}
function show(o) { D = o; $('#gate').hidden = true; $('#app').hidden = false; $('#date').textContent = day(o.date) + (o.sample ? ', 견본' : ''); $('#date').dateTime = o.date;
  $('#tabs a[href="#ind"]').hidden = !o.ind; $('#tabs a[href="#res"]').hidden = !o.res; go(); }
const door = window.SeoksDoor.keep({ open: () => load(), paint(s, say, busy) {
  $('#app').hidden = true; $('#gate').hidden = false; $('#gate label').hidden = $('#pw').hidden = !!busy; $('#pw').required = !busy;
  $('#how').innerHTML = busy; $('#how').hidden = !busy; $('#gate button').textContent = busy ? '지금 다시 열기' : '열기'; $('#gmsg').textContent = say;
  if (s === 'soon') { $('#gate label').hidden = $('#pw').hidden = $('#gate button').hidden = true; $('#how').hidden = false; $('#how').textContent = '첫 호를 만들고 있습니다. 1월 1일 아침 7시에 열립니다.'; }
} });
async function load() {
  if (window.DAILY) return show(window.DAILY);
  let r; try { r = await fetch('/api/radar/daily', { cache: 'no-store', signal: AbortSignal.timeout(20000) }); } catch { return door.at(navigator.onLine === false ? 'net' : 'busy'); }
  if (r.status === 401) return door.at('lock');
  const j = await r.json().catch(() => null);
  if (j?.soon) return door.at('soon');
  if (!r.ok || !j?.daily) return door.at('busy');
  $('#pw').value = ''; show(j.daily);
}
$('#gate').addEventListener('submit', async x => { x.preventDefault(); const b = $('#gate button'); b.disabled = true; await door.push($('#pw').value); b.disabled = false; });
addEventListener('hashchange', go);
load();
/* 열어 둔 채 다음 날이 되면 새 판을 저절로 받는다 */
document.addEventListener('visibilitychange', async () => { if (document.hidden || !D || window.DAILY) return; try { const r = await fetch('/api/radar/daily', { cache: 'no-store' }); if (r.status === 401) return door.at('lock'); const j = r.ok && await r.json(); if (j?.daily && JSON.stringify(j.daily) !== JSON.stringify(D)) show(j.daily); } catch { /* 다음에 볼 때 다시 */ } });
})();
