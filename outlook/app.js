'use strict';
const $ = s => document.querySelector(s), main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pct = p => Math.round(p * 100) + '%', num = x => x.toLocaleString('ko-KR', { maximumFractionDigits: 0 });
const md = s => { const [y, m, d] = s.split('-'); return `${+m}월 ${+d}일`; }, ymd = s => `${s.slice(0, 4)}년 ${md(s)}`, short = s => { const [, m, d] = s.split('-'); return `${+m}/${+d}`; };
/* 반올림한 확률의 합이 100이 되게 한다 */
const whole = a => { const f = a.map(x => Math.floor(x * 100)), k = 100 - f.reduce((x, y) => x + y, 0); a.map((x, i) => [x * 100 - f[i], i]).sort((x, y) => y[0] - x[0]).slice(0, k).forEach(x => f[x[1]]++); return f; };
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
   왼쪽은 지금까지의 종가, 오른쪽은 기한 날의 값을 네 구간으로 나눈 막대. 막대의 길이가 확률이다. 가는 길은 그리지 않는다. 기한이 지난 호에는 실제로 간 길을 덧그린다. */
/* 지난 선의 가장 높은 값과 낮은 값을 적는다 */
const ends = (past, x, Y, f) => [Math.max, Math.min].map((g, k) => { const v = g(...past.map(p => p[1])), i = past.findIndex(p => p[1] === v), X = x(i); return `<text x="${X < 60 ? 0 : X}" y="${Y(v) + (k ? 18 : -9)}" class="lb hl" text-anchor="${X < 60 ? 'start' : 'middle'}">${f(v)}</text>`; }).join('');
/* 시장과 견주는 글: 두 갈래 막대와 그동안의 비율 */
function duel(r) {
  const el = $('.road'), b = r.versus, W = el.clientWidth, H = el.clientHeight, i0 = b.line.findIndex(x => x[0] === r.asof); if (W < 50 || H < 80 || i0 < 0) return;
  const past = b.line.slice(Math.max(0, i0 - 90), i0 + 1), real = b.line.slice(i0).filter(x => x[0] <= r.due), X1 = W * .43, w = W - X1 - 14, top = 32, bot = H - 62, mid = top + (bot - top) / 2, e = (bot - top) / 2;
  const span = Math.max(...past.concat(real).map(p => Math.abs(p[1] - 100)), 5), Y = v => mid - (v - 100) / span * e * .92, x = i => i / (past.length - 1) * X1, n = whole(b.rows.map(q => q.p)), line = a => a.map(([x, y], i) => (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1)).join('');
  el.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(b.rows.map((q, i) => `${q.name} ${n[i]}%`).join(', '))}">${b.rows.map((q, i) => { const y = top + e * i; return `<g class="${q.tone}" opacity="${b.hit == null || b.hit === i ? 1 : .35}"><rect x="${X1 + 14}" y="${y + 3}" width="${w}" height="${e - 6}" fill="var(--c)" opacity=".1"/><rect x="${X1 + 14}" y="${y + e - 11}" width="${n[i] / 100 * w}" height="8" fill="var(--c)"/><text x="${X1 + 26}" y="${y + e / 2 - 6}" class="pc">${n[i]}%</text><text x="${X1 + 26}" y="${y + e / 2 + 18}" class="nm">${q.name}</text></g>`; }).join('')}
  <line x1="0" x2="${W}" y1="${mid}" y2="${mid}" class="lv"/><path d="${line(past.map((p, i) => [x(i), Y(p[1])]))}" class="ln"/>${real.length > 1 ? `<path d="${line(real.map(p => [X1 + (new Date(p[0]) - new Date(r.asof)) / (new Date(r.due) - new Date(r.asof)) * (w + 6), Y(p[1])]))}" class="ln re"/>` : ''}<circle cx="${X1}" cy="${mid}" r="6" class="dot"/>${ends(past, x, Y, v => `${v >= 100 ? '+' : ''}${(v - 100).toFixed(0)}%`)}
  <text x="0" y="${H - 26}" class="lb">${short(past[0][0])}</text><text x="${X1 + 4}" y="${H - 26}" class="lb" text-anchor="end">${short(r.asof)}</text><text x="${W}" y="${H - 26}" class="lb" text-anchor="end">${md(r.due)}</text><text x="0" y="${H - 4}" class="lb">선은 ${esc(b.name.match(/^.*?[가이] /)?.[0] || b.name + '이 ')}시장보다 앞선 정도. 지금이 0%</text></svg>`;
}
function road(r) {
  const el = $('.road'); if (r.versus) return duel(r); const b = r.branch; if (!el || !b) return;
  const W = el.clientWidth, H = el.clientHeight, i0 = D.spx.findIndex(x => x[0] === r.asof); if (W < 50 || H < 80 || i0 < 0) return;
  const back = { week: 22, month: 45, quarter: 90, year: 190 }[r.kind], past = D.spx.slice(Math.max(0, i0 - back), i0 + 1), real = D.spx.slice(i0).filter(x => x[0] <= r.due);
  const up = b.hi, dn = b.lo, st = b.start, v = past.map(x => x[1]).concat(real.map(x => x[1]), up, dn), min = Math.min(...v), max = Math.max(...v);
  const X1 = W * .43, X2 = W, top = 32, bot = H - 50, e = (bot - top) / 4;
  /* 구간마다 두 줄이 들어갈 높이를 먼저 주고, 종가의 선은 그 높이에 맞춰 잇는다 */
  const at = [[Math.max(max, up * 1.0001), top], [up, top + e], [st, top + 2 * e], [dn, top + 3 * e], [Math.min(min, dn * .9999), bot]];
  const Y = p => { for (let i = 0; i < 4; i++) { const [p1, y1] = at[i], [p2, y2] = at[i + 1]; if (p >= p2 || i === 3) return y1 + (p1 - p) / (p1 - p2 || 1) * (y2 - y1); } }, x = i => i / (past.length - 1) * X1;
  const n = whole(b.rows.map(q => q.p)), says = [`${num(up)} 위`, `${num(up)}까지`, `${num(dn)}까지`, `${num(dn)} 아래`], line = a => a.map(([x, y], i) => (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1)).join('');
  el.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(b.rows.map((q, i) => `${says[i]} ${n[i]}%`).join(', '))}">
  ${b.rows.map((q, i) => { const y = top + e * i; return `<g class="${q.tone}" opacity="${b.hit == null || b.hit === i ? 1 : .35}"><rect x="${X1 + 14}" y="${y + 3}" width="${X2 - X1 - 14}" height="${e - 6}" fill="var(--c)" opacity=".1"/><rect x="${X1 + 14}" y="${y + e - 11}" width="${Math.max(3, n[i] / 100 * (X2 - X1 - 14))}" height="8" fill="var(--c)" opacity="${i % 3 ? .6 : 1}"/><text x="${X1 + 26}" y="${y + e / 2 + 4}" class="pc">${n[i]}%</text><text x="${X1 + 88}" y="${y + e / 2 - 8}" class="nm">${q.name}</text><text x="${X1 + 88}" y="${y + e / 2 + 11}" class="lb">${says[i]}</text></g>`; }).join('')}
  <line x1="0" x2="${X2}" y1="${Y(st)}" y2="${Y(st)}" class="lv"/><path d="${line(past.map((p, i) => [x(i), Y(p[1])]))}" class="ln"/>
  ${real.length > 1 ? `<path d="${line(real.map(p => [X1 + (new Date(p[0]) - new Date(r.asof)) / (new Date(r.due) - new Date(r.asof)) * (X2 - X1 - 8), Y(p[1])]))}" class="ln re"/>` : ''}<circle cx="${X1}" cy="${Y(st)}" r="6" class="dot"/>
  ${ends(past, x, Y, num)}<text x="0" y="${H - 4}" class="lb">${short(past[0][0])}</text><text x="${X1 + 4}" y="${H - 4}" class="lb" text-anchor="end">${short(r.asof)}</text><text x="${X2}" y="${H - 4}" class="lb" text-anchor="end">${r.kind === 'year' ? `${r.due.slice(0, 4)}년 말` : md(r.due)}</text></svg>`;
}
const trig = (T, q) => T?.length ? `<section><h3>방아쇠</h3><ul>${[...T].sort((a, b) => a.by < b.by ? -1 : 1).map(t => `<li><b>${md(t.by)}</b> ${esc(t.what)}. 나오면 ‘${esc(t.name || q?.[t.id]?.short)}’ 확률을 ${pct(t.from)}에서 ${pct(t.then)}로${t.do ? `. ${esc(t.do)}` : ''}</li>`).join('')}</ul></section>` : '';
function vRep(kind, asof) {
  const L = D.reports.filter(r => r.kind === kind), r = L.find(x => x.asof === asof) || L[0];
  if (!r) { main.innerHTML = '<p class="load">아직 나온 글이 없습니다.</p>'; return; }
  const w = who[r.lead], a = who[r.against?.by], prev = L[L.indexOf(r) + 1];
  main.innerHTML = `<article class="rep"><section class="top"><p class="when">${KIND[kind]} ${r.no}호. ${md(r.from)}부터 ${kind === 'year' ? ymd(r.due) : md(r.due)}까지</p><h1>${esc(r.title)}</h1><p class="line">${esc(r.line)}</p>
  <figure class="fig"><figcaption>최종 예보. ${r.kind === 'year' ? ymd(r.due) : md(r.due)}${r.versus ? '까지 누가 더 벌까' : ` S&amp;P 500, 지금은 ${num(r.branch?.start || 0)}${r.branch?.end ? `. 실제 ${num(r.branch.end)}` : ''}`}</figcaption><div class="road"></div></figure>
  <button class="by" data-w="${esc(r.lead)}">${face(w)}<span><b>${esc(w.name)} 기자</b><small>${esc(w.seat)} 담당. ${esc(w.line)}</small></span></button></section>
  <section class="read one"><div class="cols" id="main1"><div class="txt">${r.body.map(p => `<p>${esc(p)}</p>`).join('')}</div><div class="aid">
  ${trig(r.trigger) || list('준비할 것', r.prepare?.map(esc))}${a ? `<section class="vs"><h3>${esc(a.name)} 기자의 반대 의견</h3><p>${esc(r.against.text)}</p></section>` : ''}
  <section><h3>틀렸다고 인정할 때</h3><p>${esc(r.wrong_if)}</p></section></div></div>
  <div class="cols" id="more" hidden><div class="aid">${watch(r.watch)}${r.trigger?.length ? list('준비할 것', r.prepare?.map(esc)) : ''}${list('조심할 것', r.careful?.map(esc))}${r.items?.length ? `<section><h3>같은 기한의 다른 예보</h3><ul>${r.items.map(i => `<li class="num"><span>${esc(i.short)}${i.hit == null ? '' : i.hit ? ' (일어남)' : ' (일어나지 않음)'}</span><b>${pct(i.p)}</b><small>${i.base == null ? '' : '평소 ' + pct(i.base)}</small></li>`).join('')}</ul></section>` : ''}</div>
  <div class="aid"><section><h3>데스크가 이 글을 고른 이유</h3><p>${esc(r.why_lead)}</p></section>${prev ? `<section><h3>지난 호는 어땠나</h3><p>${prev.no}호 「${esc(prev.title)}」${prev.branch?.end ? `은 실제로 ${prev.branch.rows[prev.branch.hit].name} 구간에서 끝났습니다. 그 확률을 ${pct(prev.branch.rows[prev.branch.hit].p)}로 봤습니다.` : `의 기한은 ${ymd(prev.due)}입니다. 아직 채점 전입니다.`}</p></section>` : ''}${src(r.sources)}</div></div>
  <div class="pn"><small>AI 기자가 쓰고 데스크가 골라 실었습니다.</small><button id="tog" aria-expanded="false">날짜·근거·출처</button></div></section></article>`;
  $('#tog').onclick = e => { const m = $('#more'), on = m.hidden; m.hidden = !on; $('#main1').hidden = on; e.target.textContent = on ? '글로 돌아가기' : '날짜·근거·출처'; e.target.setAttribute('aria-expanded', on); };
  $('.by').onclick = () => location.hash = 'press/' + r.lead + '/' + r.asof; now = r; road(r);
}

/* ── 기자단 ── */
const vs = r => r.vs == null ? '채점 전' : `${r.n}건 채점. 남보다 ${Math.abs(r.vs * 100).toFixed(1)}점 ${r.vs < 0 ? '잘' : '못'} 맞힘`;
function vPress() {
  const cur = D.reports.filter(r => r.asof === D.latest), s = D.spread || {}, k = D.desk || {};
  main.innerHTML = `<div class="press"><section class="top"><h1>눈이 다른 기자 여덟,<br>싣는 글은 하나</h1><p>${esc(D.word)}</p>
  <div class="split"><h2>가장 크게 갈린 물음</h2>${D.split.map(q => { const v = Object.entries(q.p).sort((a, b) => a[1] - b[1]), lo = v[0], hi = v.at(-1); return `<div><b>${esc(q.title)}</b><svg viewBox="0 0 400 26" preserveAspectRatio="none" aria-hidden="true"><line x1="0" x2="400" y1="13" y2="13" class="lv"/></svg><span class="dots">${v.map(([r, p]) => `<i style="left:${p * 100}%" title="${esc(who[r]?.name)} ${pct(p)}"></i>`).join('')}<i class="dk" style="left:${q.desk * 100}%"></i></span><small><span>${esc(who[lo[0]].name)} ${pct(lo[1])}</span><span class="d">데스크 ${pct(q.desk)}</span><span>${esc(who[hi[0]].name)} ${pct(hi[1])}</span></small></div>`; }).join('')}</div>
  ${s.same_model ? `<p class="sub">답이 닮은 정도(1이면 똑같음): 같은 모델끼리 ${s.same_model.alike.toFixed(2)}, 다른 모델끼리 ${s.other_model.alike.toFixed(2)}</p>` : ''}<p class="sub">첫 26주는 모두 똑같은 몫을 갖고 아무도 바꾸지 않습니다. 그 뒤에는 석 달에 한 번, 동료들보다 뚜렷이 못한 한 명까지만 바꿉니다.</p><p class="sub">${k.desk ? `지금까지 데스크 ${k.desk.toFixed(3)}, 여덟의 평균 ${k.avg.toFixed(3)}, 과거 빈도 ${k.climo.toFixed(3)}. 낮을수록 잘 맞힌 것입니다.` : `데스크도 채점합니다. 상대는 여덟의 평균과 과거 빈도입니다. 첫 채점은 ${md(D.first_due)}입니다.`}${D.gone.length ? ` 지금까지 ${D.gone.length}명이 바뀌었습니다.` : ''}</p></section>
  <section class="who">${[...D.staff].sort((a, b) => (a.vs ?? 9) - (b.vs ?? 9)).map(r => { const w = cur.filter(x => x.lead === r.id).map(x => KIND[x.kind].slice(0, 2)), c = cur.filter(x => x.against?.by === r.id).map(x => KIND[x.kind].slice(0, 2)); return `<button data-w="${r.id}"><span class="hd"><span class="nm">${esc(r.name)}</span>${w.length ? `<span class="tag on">${w.join('·')}에 실림</span>` : c.length ? `<span class="tag">${c.join('·')} 반대 의견</span>` : ''}</span><small>${esc(r.seat)}. ${esc(r.model)}</small><span class="q">${esc(r.line)}</span>${r.now ? `<span class="tt">${r.now.titles.map(t => `<span><small>${KIND[t[0]].slice(0, 2)}</small>${esc(t[1])}</span>`).join('')}</span><span class="yr"><small>내년 말 S&amp;P 상승</small><b>${pct(r.now.year)}</b></span>` : '<span class="yr"><small>이번 호 원고 없음</small></span>'}${r.n ? `<small>${vs(r)}</small>` : ''}</button>`; }).join('')}</section></div>`;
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
  ${trig(x.trigger, j.q)}${list('준비할 것', x.prepare?.map(esc))}${watch(x.watch)}<section><h3>틀렸다고 인정할 때</h3><p>${esc(x.wrong_if)}</p></section>${src(x.sources)}</div></div>${pager('원래 글의 확률은 이 기자의 것이라 실린 예보와 다를 수 있습니다.')}</section></article>`;
  $('#bk').onclick = () => location.hash = 'press'; main.querySelectorAll('[data-n]').forEach(b => b.onclick = () => vOne(id, asof, +b.dataset.n)); ready();
}

/* ── 지난 호 ── */
function vPast() {
  const per = Math.max(4, Math.floor((innerHeight - 190) / 71)), np = Math.ceil(D.reports.length / per); let p = Math.min(+(sessionStorage.pp || 0), np - 1);
  main.innerHTML = `<div class="past"><div><h2>지금까지 낸 글</h2><p class="sub">낸 글은 고치지 않습니다. 기한이 지나면 실제 결과를 함께 적습니다.</p></div><ol>${D.reports.slice(p * per, p * per + per).map(r => `<li><button data-k="${r.kind}/${r.asof}"><b>${KIND[r.kind].slice(0, 2)} ${r.no}호</b><small>${short(r.from)}~${r.kind === 'year' ? r.due.slice(0, 4) + '년 말' : short(r.due)}</small><span><b>${esc(r.title)}</b><br><small>${esc(who[r.lead]?.name)} 기자. ${esc(r.line)}</small></span><small>${r.branch?.end ? `실제 ${num(r.branch.end)}. 확률 ${pct(r.branch.rows[r.branch.hit].p)}로 본 구간` : `${r.kind === 'year' ? ymd(r.due) : md(r.due)}에 채점`}</small></button></li>`).join('')}</ol>${np > 1 ? `<div class="pn"><small></small><div><button ${p ? '' : 'disabled'}>‹</button><span>${p + 1} / ${np}쪽</span><button ${p < np - 1 ? '' : 'disabled'}>›</button></div></div>` : ''}</div>`;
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
