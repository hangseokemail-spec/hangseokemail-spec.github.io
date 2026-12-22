'use strict';
const $ = s => document.querySelector(s), main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pct = p => Math.round(p * 100) + '%', num = x => x.toLocaleString('ko-KR', { maximumFractionDigits: 0 });
const md = s => { const [y, m, d] = s.split('-'); return `${+m}월 ${+d}일`; }, ymd = s => `${s.slice(0, 4)}년 ${md(s)}`, short = s => { const [, m, d] = s.split('-'); return `${+m}/${+d}`; };
const KIND = { week: '주간 전망', month: '월간 전망', quarter: '분기 전망', year: '연간 전망' };
const cache = {}; let D, now, who = {}, page = 0, pages = 1;

/* ── 쪽 넘김: 글을 두 단으로 흘리고, 넘치면 화면 너비만큼 옆으로 옮긴다 ── */
function lay() {
  const f = $('.flow'); if (!f) return;
  const wide = innerWidth > 1100; f.style.transform = '';
  if (!wide) return;
  const w = f.clientWidth + 44; pages = Math.max(1, Math.round((f.scrollWidth + 44) / w)); page = Math.min(page, pages - 1); turn(0);
}
function turn(d) {
  const f = $('.flow'), n = $('.pn'); if (!f || !n) return;
  page = Math.min(Math.max(page + d, 0), pages - 1); f.style.transform = page ? `translateX(${-page * (f.clientWidth + 44)}px)` : '';
  const [a, b] = n.querySelectorAll('button'); a.disabled = !page; b.disabled = page >= pages - 1; n.querySelector('.pg').textContent = `${page + 1} / ${pages}쪽`; n.querySelector('div').hidden = pages < 2;
}
const pager = left => `<div class="pn"><small>${left}</small><div><button aria-label="앞쪽">‹</button><span class="pg"></span><button aria-label="다음 쪽">›</button></div></div>`;
function ready() {
  const n = $('.pn'); if (n) { const [a, b] = n.querySelectorAll('button'); a.onclick = () => turn(-1); b.onclick = () => turn(1); }
  const c = $('.clip'); if (c) { let x0; c.onpointerdown = e => x0 = e.clientX; c.onpointerup = e => { const d = e.clientX - x0; if (Math.abs(d) > 60 && innerWidth > 1100 && !String(getSelection())) turn(d < 0 ? 1 : -1); }; c.onscroll = () => c.scrollLeft = 0; }
  page = 0; requestAnimationFrame(lay); setTimeout(lay, 350); setTimeout(lay, 1200);       // 글자 맞춤이 끝난 뒤 쪽수를 다시 센다
}
const list = (t, a, c = '') => a?.length ? `<section class="${c}"><h3>${t}</h3><ul>${a.map(x => `<li>${x}</li>`).join('')}</ul></section>` : '';
const src = a => a?.length ? `<section><h3>출처</h3><p class="src">${a.map(s => `<a href="${esc(s.url)}">${esc(s.name)}</a>`).join(', ')}</p></section>` : '';
const watch = a => list('볼 날짜', (a || []).map(x => `<time datetime="${esc(x.d)}">${/^\d{4}-\d\d-\d\d$/.test(x.d) ? short(x.d) : esc(x.d)}</time>${esc(x.what)}`));
const face = r => `<i aria-hidden="true">${esc(r.name[0])}</i>`;

/* ── 전망 한 편 ──
   지금까지 온 길에서 네 갈래로 나뉘는 그림. 갈래의 굵기가 확률이다. 기한이 지난 호에는 실제로 간 길을 덧그린다. */
function road(r) {
  const el = $('.road'), b = r.branch; if (!el || !b) return;
  const W = el.clientWidth, H = el.clientHeight, i0 = D.spx.findIndex(x => x[0] === r.asof); if (W < 50 || H < 80 || i0 < 0) return;
  const back = { week: 22, month: 45, quarter: 90, year: 190 }[r.kind], past = D.spx.slice(Math.max(0, i0 - back), i0 + 1), real = D.spx.slice(i0).filter(x => x[0] <= r.due);
  const up = b.hi, dn = b.lo, st = b.start, v = past.map(x => x[1]).concat(real.map(x => x[1]), up, dn);
  let lo = Math.min(...v), hi = Math.max(...v); const need = (hi - lo) * 46 / (H - 60); hi = Math.max(hi, up + need); lo = Math.min(lo, dn - need);
  const X0 = 0, X1 = W * .42, X2 = W - 146, top = 8, bot = H - 26, Y = p => top + (hi - p) / (hi - lo) * (bot - top), x = i => X0 + i / (past.length - 1) * (X1 - X0);
  const edge = [hi, up, st, dn, lo], days = (new Date(r.due) - new Date(r.asof)) / 864e5;
  const rib = b.rows.map((q, i) => { const y = (Y(edge[i]) + Y(edge[i + 1])) / 2, h = Math.max(2, q.p * 64), m = X1 + (X2 - X1) * .55; return { q, y, i, d: `M${X1} ${Y(st)} C${m} ${Y(st)} ${m} ${y} ${X2} ${y}`, h }; });
  let last = -99; const ys = rib.map(q => last = Math.max(q.y, last + 40)); for (let k = 3, cap = bot - 8; k >= 0; k--) { ys[k] = Math.min(ys[k], cap); cap = ys[k] - 40; }
  el.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(b.rows.map(q => `${q.name} ${pct(q.p)}`).join(', '))}">
  ${[up, st, dn].map(p => `<line x1="${X1}" x2="${X2}" y1="${Y(p)}" y2="${Y(p)}" class="lv"/>`).join('')}
  ${rib.map(q => `<path d="${q.d}" class="${q.q.tone}" stroke="var(--c)" stroke-width="${q.h}" fill="none" opacity="${b.hit == null || b.hit === q.i ? .82 : .25}"/>`).join('')}
  <path d="${past.map((p, i) => (i ? 'L' : 'M') + x(i).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('')}" class="ln"/>
  ${real.length > 1 ? `<path d="${real.map((p, i) => (i ? 'L' : 'M') + (X1 + (new Date(p[0]) - new Date(r.asof)) / 864e5 / days * (X2 - X1)).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('')}" class="ln re"/>` : ''}
  <circle cx="${X1}" cy="${Y(st)}" r="6" class="dot"/>
  ${[up, dn].map(p => `<text x="${X1 - 10}" y="${Y(p) + 5}" class="lb hl" text-anchor="end">${num(p)}</text>`).join('')}
  ${rib.map((q, i) => `<text x="${X2 + 14}" y="${ys[i] + 9}" class="pc ${q.q.tone}">${pct(q.q.p)}</text><text x="${X2 + 76}" y="${ys[i] + 7}" class="nm">${q.q.name}</text>`).join('')}
  <text x="0" y="${H - 4}" class="lb">${W < 420 ? short(past[0][0]) : md(past[0][0])}</text><text x="${X1}" y="${H - 4}" class="lb" text-anchor="middle">${W < 420 ? short(r.asof) : md(r.asof)}</text><text x="${X2 + 4}" y="${H - 4}" class="lb" text-anchor="middle">${r.kind === 'year' ? `${r.due.slice(0, 4)}년 말` : W < 420 ? short(r.due) : md(r.due)}</text></svg>`;
}
function vRep(kind, asof) {
  const L = D.reports.filter(r => r.kind === kind), r = L.find(x => x.asof === asof) || L[0];
  if (!r) { main.innerHTML = '<p class="load">아직 나온 글이 없습니다.</p>'; return; }
  const w = who[r.lead], a = who[r.against?.by], prev = L[L.indexOf(r) + 1];
  main.innerHTML = `<article class="rep"><section class="top"><p class="when">${KIND[kind]} ${r.no}호. ${md(r.from)}부터 ${kind === 'year' ? ymd(r.due) : md(r.due)}까지</p><h1>${esc(r.title)}</h1><p class="line">${esc(r.line)}</p>
  <figure class="fig"><figcaption>${r.kind === 'year' ? ymd(r.due) : md(r.due)} S&amp;P 500이 있을 곳. ${md(r.asof)} ${num(r.branch?.start || 0)}${r.branch?.end ? `. 실제 ${num(r.branch.end)}` : ''}</figcaption><div class="road"></div></figure>
  <button class="by" data-w="${esc(r.lead)}">${face(w)}<span><b>${esc(w.name)} 기자</b><small>${esc(w.seat)} 담당. ${esc(w.line)}</small></span></button></section>
  <section class="read"><div class="clip"><div class="flow">${r.body.map(p => `<p>${esc(p)}</p>`).join('')}
  ${list('준비할 것', r.prepare?.map(esc))}${list('조심할 것', r.careful?.map(esc))}
  ${a ? `<section class="vs"><h3>${esc(a.name)} 기자의 반대 의견</h3><p>${esc(r.against.text)}</p></section>` : ''}
  ${watch(r.watch)}
  ${r.items?.length ? `<section><h3>같은 기한의 다른 예보</h3><ul>${r.items.map(i => `<li class="num"><span>${esc(i.short)}${i.hit == null ? '' : i.hit ? ' (일어남)' : ' (일어나지 않음)'}</span><b>${pct(i.p)}</b><small>${i.base == null ? '' : '평소 ' + pct(i.base)}</small></li>`).join('')}</ul></section>` : ''}
  <section><h3>이 글이 틀렸다고 인정할 때</h3><p>${esc(r.wrong_if)}</p></section>
  <section><h3>데스크가 이 글을 고른 까닭</h3><p>${esc(r.why_lead)}</p></section>
  ${prev ? `<section><h3>지난 호는 어땠나</h3><p>${prev.no}호 「${esc(prev.title)}」${prev.branch?.end ? `은 실제로 ${prev.branch.rows[prev.branch.hit].name} 갈래로 끝났습니다. 그 확률을 ${pct(prev.branch.rows[prev.branch.hit].p)}로 봤습니다.` : `의 기한은 ${ymd(prev.due)}입니다. 아직 채점 전입니다.`}</p></section>` : ''}
  ${src(r.sources)}</div></div>${pager('AI 기자가 쓴 글입니다. 사고팔라는 권유가 아닙니다.')}</section></article>`;
  $('.by').onclick = () => location.hash = 'press/' + r.lead + '/' + r.asof; now = r; road(r); ready();
}

/* ── 기자단 ── */
const vs = r => r.vs == null ? '채점 전' : `${r.n}건 채점. 남보다 ${Math.abs(r.vs * 100).toFixed(1)}점 ${r.vs < 0 ? '잘' : '못'} 맞힘`;
function vPress() {
  const cur = D.reports.filter(r => r.asof === D.latest), s = D.spread || {}, k = D.desk || {};
  main.innerHTML = `<div class="press"><section class="top"><h1>눈이 다른 기자 여덟,<br>싣는 글은 하나</h1><p>${esc(D.word)}</p>
  <div class="split"><h2>가장 크게 갈린 물음</h2>${D.split.map(q => { const v = Object.entries(q.p).sort((a, b) => a[1] - b[1]), lo = v[0], hi = v.at(-1); return `<div><b>${esc(q.title)}</b><svg viewBox="0 0 400 26" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="400" y1="13" y2="13" class="lv"/></svg><span class="dots">${v.map(([r, p]) => `<i style="left:${p * 100}%" title="${esc(who[r]?.name)} ${pct(p)}"></i>`).join('')}<i class="dk" style="left:${q.desk * 100}%"></i></span><small><span>${esc(who[lo[0]].name)} ${pct(lo[1])}</span><span class="d">데스크 ${pct(q.desk)}</span><span>${esc(who[hi[0]].name)} ${pct(hi[1])}</span></small></div>`; }).join('')}</div>
  <p class="sub">${s.gap ? `기자 둘의 확률은 평균 ${s.gap}%포인트 다릅니다. 과거 빈도에서 벗어난 쪽까지 견주면 여덟 가운데 서로 다른 목소리는 ${s.eff}개쯤입니다. 이 수를 늘리는 것이 숙제입니다. ` : ''}12호가 채점된 뒤 나머지 일곱보다 못하다는 것이 99% 확실하면 기자를 바꿉니다.</p><p class="sub">${k.desk ? `지금까지 데스크 ${k.desk.toFixed(3)}, 여덟의 평균 ${k.avg.toFixed(3)}, 과거 빈도 ${k.climo.toFixed(3)}. 낮을수록 잘 맞힌 것입니다.` : `데스크도 채점합니다. 상대는 여덟의 평균과 과거 빈도입니다. 첫 채점은 ${md(D.first_due)}입니다.`}${D.gone.length ? ` 지금까지 ${D.gone.length}명이 바뀌었습니다.` : ''}</p></section>
  <section class="who">${[...D.staff].sort((a, b) => (a.vs ?? 9) - (b.vs ?? 9)).map(r => { const w = cur.filter(x => x.lead === r.id).map(x => KIND[x.kind].slice(0, 2)), c = cur.filter(x => x.against?.by === r.id).map(x => KIND[x.kind].slice(0, 2)); return `<button data-w="${r.id}"><span class="hd"><span class="nm">${esc(r.name)}</span>${w.length ? `<span class="tag on">${w.join('·')}에 실림</span>` : c.length ? `<span class="tag">${c.join('·')} 반대 의견</span>` : ''}</span><small>${esc(r.seat)}. ${esc(r.model)}</small><span class="q">${esc(r.line)}</span>${r.now ? `<span class="tt">${r.now.titles.map(t => `<span><small>${KIND[t[0]].slice(0, 2)}</small>${esc(t[1])}</span>`).join('')}</span><span class="yr"><small>내년 말 상승 확률</small><b>${pct(r.now.year)}</b></span>` : '<span class="yr"><small>이번 호 원고 없음</small></span>'}${r.n ? `<small>${vs(r)}</small>` : ''}</button>`; }).join('')}</section></div>`;
  main.querySelectorAll('[data-w]').forEach(b => b.onclick = () => location.hash = 'press/' + b.dataset.w);
}
async function vOne(id, asof, n) {
  asof = D.issues.includes(asof) ? asof : D.latest; const j = cache[asof] ??= await fetch(`issue/${asof}.json`).then(r => r.json()), r = who[id], a = j.press[id];
  if (!a) return vPress();
  const x = a.articles[n] || a.articles[0], far = Object.entries(a.p).filter(([k]) => j.q[k]?.avg != null).map(([k, p]) => ({ ...j.q[k], mine: p, d: p - j.q[k].avg })).sort((a, b) => Math.abs(b.d) - Math.abs(a.d)).slice(0, 7);
  main.innerHTML = `<article class="rep"><section class="top"><button class="back" id="bk">‹ 기자단</button><h1>${esc(r.name)}</h1><p class="line">${esc(r.line)}</p><p class="sub">${esc(r.lens)}</p><p class="sub">${esc(r.habit)}</p>
  <div class="sw" style="margin-top:auto">${a.articles.map((y, i) => `<button data-n="${i}" aria-pressed="${y === x}">${KIND[y.kind]}</button>`).join('')}</div><p class="when">${ymd(asof)} 종가로 쓴 원래 글입니다. 데스크가 고치기 전 그대로 남깁니다. ${esc(r.model)}. ${esc(a.note || '')}</p>${a.errors ? `<p class="sub"><b>${esc(a.errors)}</b></p>` : ''}</section>
  <section class="read"><div class="clip"><div class="flow"><p style="font-size:24px;line-height:1.4;font-weight:800">${esc(x.title)}</p>${x.body.map(p => `<p>${esc(p)}</p>`).join('')}
  <section><h3>남들과 가장 다르게 본 것</h3><p>${esc(a.odd)}</p></section>
  <section><h3>여덟의 평균에서 가장 먼 답</h3><ul>${far.map(i => `<li class="num"><span>${esc(i.short)} ${{ '1w': '1주', '1m': '1개월', '3m': '3개월', '6m': '6개월', ye: '연말' }[i.h]}</span><b>${pct(i.mine)}</b><small>평균 ${pct(i.avg)}</small></li>`).join('')}</ul></section>
  ${list('준비할 것', x.prepare?.map(esc))}${watch(x.watch)}<section><h3>틀렸다고 인정할 때</h3><p>${esc(x.wrong_if)}</p></section>${src(x.sources)}</div></div>${pager('원래 글의 확률은 이 기자의 것이라 실린 예보와 다를 수 있습니다.')}</section></article>`;
  $('#bk').onclick = () => location.hash = 'press'; main.querySelectorAll('[data-n]').forEach(b => b.onclick = () => vOne(id, asof, +b.dataset.n)); ready();
}

/* ── 지난 호 ── */
function vPast() {
  const per = Math.max(4, Math.floor((innerHeight - 190) / 71)), np = Math.ceil(D.reports.length / per); let p = Math.min(+(sessionStorage.pp || 0), np - 1);
  main.innerHTML = `<div class="past"><div><h2>지금까지 낸 글</h2><p class="sub">낸 글은 고치지 않습니다. 기한이 지나면 실제 결과를 함께 적습니다.</p></div><ol>${D.reports.slice(p * per, p * per + per).map(r => `<li><button data-k="${r.kind}/${r.asof}"><b>${KIND[r.kind].slice(0, 2)} ${r.no}호</b><small>${short(r.from)}~${r.kind === 'year' ? r.due.slice(0, 4) + '년 말' : short(r.due)}</small><span><b>${esc(r.title)}</b><br><small>${esc(who[r.lead]?.name)} 기자. ${esc(r.line)}</small></span><small>${r.branch?.end ? `실제 ${num(r.branch.end)}. 확률 ${pct(r.branch.rows[r.branch.hit].p)}로 본 갈래` : `${r.kind === 'year' ? ymd(r.due) : md(r.due)}에 채점`}</small></button></li>`).join('')}</ol>${np > 1 ? `<div class="pn"><small></small><div><button ${p ? '' : 'disabled'}>‹</button><span>${p + 1} / ${np}쪽</span><button ${p < np - 1 ? '' : 'disabled'}>›</button></div></div>` : ''}</div>`;
  main.querySelectorAll('[data-k]').forEach(b => b.onclick = () => location.hash = b.dataset.k);
  const n = main.querySelectorAll('.pn button'); if (n.length) { n[0].onclick = () => { sessionStorage.pp = p - 1; vPast(); }; n[1].onclick = () => { sessionStorage.pp = p + 1; vPast(); }; }
}

function go() {
  const [k, a, b] = location.hash.slice(1).split('/'), t = KIND[k] || k === 'press' || k === 'past' ? k : 'week';
  document.querySelectorAll('nav a').forEach(x => x.hash === '#' + t ? x.setAttribute('aria-current', 'page') : x.removeAttribute('aria-current'));
  if (KIND[t]) vRep(t, a); else if (t === 'past') vPast(); else if (who[a]) vOne(a, b, 0); else vPress();
  if (innerWidth <= 1100) scrollTo(0, 0);
}
addEventListener('hashchange', go); addEventListener('resize', () => { clearTimeout(go.t); go.t = setTimeout(() => { now && road(now); lay(); }, 150); });
addEventListener('keydown', e => { if (e.key === 'ArrowRight') turn(1); if (e.key === 'ArrowLeft') turn(-1); });
fetch('index.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw r; return r.json(); }).then(d => { D = d; for (const r of [...d.gone, ...d.staff]) who[r.id] = r; go(); })
  .catch(e => { console.error(e); main.innerHTML = '<p class="load">전망을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>'; });
