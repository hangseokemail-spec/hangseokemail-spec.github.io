/* Seoks Daily. 글과 숫자는 이 저장소에 없고 /api/radar/daily가 준다. 읽기는 누구나(1/1 07:16 석스님 "공개해"), 글마다의 답 칸은 비밀번호를 넣은 기기에만 온다. */
(() => {
const $ = s => document.querySelector(s);
const e = s => String(s ?? '').replace(/%(?=[가-힣])/g, '%\u2060').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const day = d => { const [y, m, n] = d.split('-').map(Number); return `${y}년 ${m}월 ${n}일 ${'일월화수목금토'[new Date(y, m - 1, n).getDay()]}요일`; };
const md = d => { if (!/^\d/.test(d) || !d.includes('-')) return d; const p = d.split('-').map(Number); return `${p.at(-2)}월 ${p.at(-1)}일`; };
const ps = a => (a || []).map(t => `<p>${e(t)}</p>`).join('');
const big = n => `<span class="big">${e(n.v)}${n.u ? `<small>${e(n.u)}</small>` : ''}</span>`;
let D = null, SAY = null;
/* 글자와 간격의 배율. 넓은 화면은 창에 맞춰 함께 커지고, 내려 읽는 좁은 화면은 1이다(daily.css의 갈림과 같은 조건) */
const fit = () => { const w = innerWidth, h = innerHeight; document.documentElement.style.setProperty('--u', w <= 800 ? 1 : Math.max(.84, Math.min(1.7, w / 1366, h / 905)).toFixed(3)); };
/* 앱이 글자를 키운 아이패드에서 지표가 한 화면을 조금 넘치면 배율을 8%까지만 낮춘다 */
// 네 편인 날 창이 낮으면 그림이 눌린다. 그때는 큰 숫자를 글 안에서만 보인다
// 유동성과 심리의 지도가 눌리면 「다음에 볼 것」을 접고 칸에는 어떻게 할 자리인지만 쓴다
const room = () => { const w = $('.flow'); if (w) { w.classList.remove('low'); w.classList.toggle('low', innerWidth > 800 && w.querySelector('.plane').clientHeight < 240); } const f = $('.front'); if (!f) return; f.classList.remove('low'); if (innerWidth > 1000 && f.children.length > 3 && f.querySelector('.pic').clientHeight < 140) f.classList.add('low'); };
const snug = () => { fit(); room(); if (innerWidth < 1001 || !$('.ind')) return; const r = document.documentElement, u = +r.style.getPropertyValue('--u'), over = () => r.scrollHeight > innerHeight; if (!over()) return;
  for (let k = .985; k > .915; k -= .015) { r.style.setProperty('--u', (u * k).toFixed(3)); if (!over()) return; } fit(); };
fit(); addEventListener('resize', fit);
new ResizeObserver(([h]) => document.documentElement.style.setProperty('--head', h.target.offsetHeight + 'px')).observe($('header'));

/* 그림: 칸 크기를 재어 그 크기대로 그린다(글자가 늘어나거나 눌리지 않게) */
function draw(box) {
  const f = box._f, W = box.clientWidth, H = box.clientHeight; if (!f || W < 40 || H < 30) return;
  const P = f.pts, v = P.map(p => p[1]), mini = f.mini, fs = mini ? 0 : Math.max(14, Math.min(20, H / 14)), top = mini ? (f.dom ? 8 : 24) : fs * 1.7, bot = mini ? 26 : f.kind === 'bar' ? Math.max(38, fs * 1.9) + (Math.min(...v) < 0 ? fs * 1.3 : 0) : Math.max(38, fs * 1.9);
  const u = f.unit || '', sign = f.kind === 'bar' && Math.min(...v) < 0, say = x => (sign && x > 0 ? '+' : '') + (f.dp != null ? x.toFixed(f.dp) : String(x)).replace('-', '−').replace(/\B(?=(\d{3})+$)/g, ',') + u;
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
    // 가장 작은 글자로도 이웃한 이름이 닿으면 하나 걸러 한 줄 올린다
    const near = two && Math.max(...P.flatMap(p => p[0].split(' ').map(wide))) * ls > w - 3;
    const vs = Math.min(fs, (w - 2) / Math.max(...v.map(x => wide(say(x)))));
    const name = (l, x, i) => near && i % 2 && !l.includes(' ') ? txt(l, x, H - 4 - ls * 1.2) : two ? l.split(' ').map((t, k) => txt(t, x, H - 4 - (l.split(' ').length - 1 - k) * ls * 1.2)).join('') : txt(l, x, H - fs * .3);
    P.forEach(([l, x], i) => { const cx = w * (i + .5), on = i === (f.on ?? P.length - 1), y0 = y(Math.max(0, x)), h = Math.max(2, Math.abs(y(0) - y(x)));
      s += `<rect class="bar${on ? ' on' : ''}" x="${cx - b / 2}" y="${y0}" width="${b}" height="${h}"/><text class="${on ? 'end' : ''}" x="${cx}" y="${x < 0 ? y0 + h + fs * 1.05 : y0 - fs * .45}" font-size="${vs}" text-anchor="middle">${e(say(x))}</text>${name(l, cx, i)}`; });
    s = `<line class="base" x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}"/>` + s;
  } else {
    // 끝 숫자는 점 오른쪽 빈 자리에 쓴다. 선이 글자를 지나지 않는다
    const r = mini ? 4 : 6, n = P.length - 1, tw = (t, z) => [...t].reduce((a, c) => a + (/[.,\s]/.test(c) ? .3 : c > '~' ? .92 : .64), 0) * z, Rs = [f.rule || []].flat().filter(q => q.v > lo && q.v < hi), R = Rs[0], room = mini ? (R ? tw(R.t, 14) + r + 6 : r * 2) : Math.max(tw(say(v[n]), fs), R ? tw(R.t, fs) : 0) + r * 2 + 6, x = i => r + i / n * (W - r - room), z = mini ? 14 : fs;
    const rs = mini ? 14 : fs;
    s = `<line class="base" x1="0" x2="${W}" y1="${H - bot + 4}" y2="${H - bot + 4}"/>`;
    let was = H - bot + 8 + rs * .4;   // 납작한 그림에서도 기준선 이름끼리, 바닥선과 겹치지 않게 위로 민다
    for (const R of Rs) { const ry = y(R.v), ey = y(v[n]), want = !mini && Math.abs(ry - ey) < fs * 1.2 ? (ry <= ey ? ey - fs * 1.2 : ey + fs * 1.2) : ry; const gap = mini ? Math.min(want, was - rs * 1.1) : want; was = gap; s += `<line class="rule" x1="0" x2="${W - room}" y1="${ry}" y2="${ry}"/><text x="${W - room + r + 6}" y="${gap + rs * .36}" font-size="${rs}">${e(R.t)}</text>`; }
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

/* 긴 글 한 편. 왼쪽에는 답과 숫자와 그림이 머물고, 오른쪽을 내려 읽는다. 기사와 글로벌 리서치가 함께 쓴다 */
const story = (a, c, id) => `<article class="story ${c}"><div class="l"><p class="kick" data-textfit="off">${e(a.kick)}</p><h1>${e(a.h)}</h1><p class="ans">${e(a.ans)}</p>${key(a.num)}<ol class="toc" data-textfit="off">${a.body.map((s, i) => `<li><button type="button" data-to="${i}">${e(s.h)}</button></li>`).join('')}</ol></div>
    <div class="text">${a.fig ? `<figure class="lede">${pic(a.fig)}${cap(a.fig)}</figure>` : ''}${a.body.map((s, i) => `<section id="s${i}"><h2>${e(s.h)}</h2>${ps(s.p)}${s.fig ? pic(s.fig) + cap(s.fig) : ''}</section>`).join('')}
    ${a.checks?.length ? `<section class="checks"><h2>숫자와 주장을 따로 확인했습니다</h2>${[['ok', '확인됨'], ['mix', '엇갈림'], ['no', '확인 못 함']].map(([k, t]) => { const L = a.checks.filter(c => c.k === k); return L.length ? `<div class="${k}"><h3>${t}</h3><ul>${L.map(c => `<li>${e(c.t)}</li>`).join('')}</ul></div>` : ''; }).join('')}</section>` : ''}
    ${a.con ? `<section class="con"><h2>이 답이 틀릴 수 있는 이유</h2>${ps([a.con].flat())}</section>` : ''}
    ${a.next?.length ? `<section><h2>다음에 볼 날</h2><ul class="days">${a.next.map(x => `<li><b>${e(md(x.d))}</b><span>${e(x.t)}</span></li>`).join('')}</ul></section>` : ''}${srcs(a.src)}${SAY ? `<section class="say" data-id="${id}"${SAY[id]?.ok ? ' data-ok' : ''}>${said(id)}</section>` : was() ? '<section class="say"><p class="how"><a href="#login">비밀번호를 넣으면 「올리기」와 「고칠 곳」이 나옵니다</a></p></section>' : ''}</div></article>`;

/* 글마다 석스님의 답(12/31 "내가 오케이 할 때 등록하면 됨.. 각 글별로"). 기사는 올리기와 고칠 곳, 리서치는 고칠 곳만 */
// 적던 글은 보낼 때까지 이 기기에 둔다. 다른 글에 다녀오거나 다시 열어도 남는다
const keep = { k: id => `seoks-daily-fix|${D.date}|${id}`, get(id) { try { return localStorage.getItem(this.k(id)) || ''; } catch { return ''; } }, set(id, t) { try { t ? localStorage.setItem(this.k(id), t) : localStorage.removeItem(this.k(id)); } catch { /* 저장이 막힌 기기 */ } } };
const state = id => { const s = SAY?.[id]; return !s ? '' : s.ok ? '올리기로 함' : s.fix.length ? '고치는 중' : s.again ? '고친 글' : ''; };
const said = id => { const s = SAY[id] || { ok: false, fix: [] }, a = id[0] === 'a', old = keep.get(id);
  return `<h2>${s.fix.length ? '고쳐서 다시 보여 드립니다' : a ? s.ok ? '올리기로 하셨습니다' : s.again ? '고친 글을 올릴까요?' : '이 글을 올릴까요?' : '고칠 곳이 있나요?'}</h2>${a && (s.ok || s.fix.length) ? `<p class="how">${s.ok ? '홈페이지에 나가기 전까지 취소할 수 있습니다.' : '고친 글을 보시고 「올리기」를 누르셔야 올립니다.'}</p>` : ''}${s.fix.length ? `<ul>${s.fix.map(t => `<li>${e(t)}</li>`).join('')}</ul>` : ''}
  <div class="do">${a && !s.fix.length ? `<button type="button" class="${s.ok ? '' : 'go'}" data-op="${s.ok ? 'undo' : 'ok'}">${s.ok ? '올리기 취소' : '올리기'}</button>` : ''}<button type="button" data-op="open">${s.fix.length ? '고칠 곳 더 적기' : '고칠 곳 적기'}</button></div>
  <form ${old ? '' : 'hidden'}><label for="fix-${id}">고칠 곳</label><textarea id="fix-${id}" rows="4" maxlength="3000">${e(old)}</textarea><button class="go">보내기</button></form><p class="told" role="status"></p>`; };
async function tell(box, op, text) {
  const id = box.dataset.id, B = [...box.querySelectorAll('button')], say = (t, bad) => { const p = box.querySelector('.told'); p.textContent = t; p.classList.toggle('bad', !!bad); }; if (box._t > Date.now()) return; B.forEach(b => { b.disabled = true; }); say('보내는 중입니다.');
  let r, j; if (window.DAILY) { const s = SAY[id] ||= { ok: false, fix: [] }; if (op === 'fix') { s.fix.push(text); s.ok = false; } else s.ok = op === 'ok'; r = { ok: true }; j = { say: SAY }; }   // 시안에서는 보내지 않고 모양만
  else try { r = await fetch('/api/radar/daily/say', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ date: D.date, id, op, text, h: (id[0] === 'r' ? D.res : D.articles)[id[1] - 1].h }), signal: AbortSignal.timeout(20000) }); j = await r.json(); } catch { /* 아래에서 알린다 */ }
  if (r?.ok && j?.say) { SAY = j.say; if (op === 'fix') keep.set(id, ''); box.toggleAttribute('data-ok', !!SAY[id]?.ok); box.innerHTML = said(id); box._t = Date.now() + 700; box.querySelector('.told').textContent = op === 'fix' ? '받았습니다.' : keep.get(id) ? '적으신 고칠 곳은 아직 보내지 않았습니다.' : ''; return; }   // 두 번 연달아 눌러도 바로 취소되지 않게
  B.forEach(b => { b.disabled = false; }); say(r?.status === 401 ? '전하지 못했습니다. 화면을 새로 열어 비밀번호를 넣어 주세요. 적으신 글은 이 기기에 남아 있습니다.' : r?.status === 400 && j?.error ? j.error : { ok: '아직 올리기로 되지 않았습니다. 다시 눌러 주세요.', undo: '아직 취소되지 않았습니다. 다시 눌러 주세요.' }[op] || '아직 보내지 못했습니다. 적으신 글은 이 기기에 남아 있습니다. 다시 눌러 주세요.', true);
}

/* 글마다 제 색: 기사 c1~c3, 리서치 cr */
const tint = (k, i) => k === 'r' ? 'cr' : 'c' + (i + 1);
const leads = (L, k) => `<div class="front" style="--n:${L.length}">${L.map((a, i) => `<a class="lead ${tint(k, i)}" href="#${k}${i + 1}"><p class="kick" data-textfit="off">${e(a.kick)}</p><h2>${e(a.h)}</h2><p class="dek">${e(a.dek)}</p>${key(a.num)}<div class="gf">${a.fig?.t ? `<p class="ft">${e(a.fig.t)}</p>` : ''}${pic(a.fig)}</div><span class="more">${state(k + (i + 1)) ? `<i>${state(k + (i + 1))}</i>` : ''}이어서 읽기 →</span></a>`).join('')}</div>`;

const V = {
  front: () => leads(D.articles, 'a'),
  res: () => leads(D.res, 'r'),
  read(L, i, k) {
    const o = L.map((a, n) => n === i ? '' : `<a class="${tint(k, n)}" href="#${k}${n + 1}"><span class="kick" data-textfit="off">${state(k + (n + 1)) ? `<i>${state(k + (n + 1))}</i>` : ''}${e(a.kick)}</span><b>${e(a.h)}</b></a>`).join('');
    return story(L[i], tint(k, i), k + (i + 1)) + (o ? `<div class="hop">${o}</div>` : '');
  },
  flow: () => window.DailyFlow(D.flow),
  ind() {
    const x = D.ind, last = x.cards.map(c => c.date).sort().at(-1), weeks = c => Math.round((new Date(c.hist.at(-1)[0]) - new Date(c.hist[0][0])) / 6048e5), late = c => (new Date(last) - new Date(c.date)) / 864e5 > 3, d = c => c.chg == null ? '' : `<span class="${c.chg > 0 ? 'up' : c.chg < 0 ? 'down' : ''}">${c.chg > 0 ? '▲ +' : c.chg < 0 ? '▼ −' : ''}${Math.abs(c.chg).toFixed(c.dp ?? 2)}${e(c.cu || '')}</span>`;
    // 이름표: 나누는 기준은 core/daily/indic.py의 side()에 있다
    const tag = [['부담', '주식에 부담', 'bad'], ['가운데', '가운데', ''], ['안심', '한숨 돌림', '']].map(([k, t, c]) => { const L = x.cards.filter(v => v.side === k); return L.length ? `<div class="${c}"><b>${t}</b><p>${L.map(v => `<span>${e(v.n)}</span>`).join('')}</p></div>` : ''; }).join('');
    return `<div class="ind"><div class="sum"><div><h1>${e(x.h)}</h1><div class="tag">${tag}</div></div><dl>${x.sum.map(o => `<div><dt>${e(o.k)}</dt><dd><p>${e(o.t)}</p></dd></div>`).join('')}</dl></div>
    <div class="cards">${x.cards.map(c => `<div class="card"><h2>${e(c.n)}</h2><div>${big(c)}</div><p class="chg" data-textfit="off">${d(c)} <span class="cap${late(c) ? ' old' : ''}">${e(md(c.date))}${late(c) ? ' 기준' : ''}</span></p>${pic({ pts: c.hist, mini: 1, rule: { vix: { v: 20, t: '20' }, fg: [{ v: 25, t: '25' }, { v: 75, t: '75' }] }[c.id], dom: c.id === 'fg' ? [0, 100] : null, dp: c.dp, t: `${c.n}, ${md(c.hist[0]?.[0] || c.date)}부터` })}<p class="cap from" data-textfit="off">${c.hist.length > 1 ? `${e(md(c.hist[0][0]))}부터${{ hy: ', ICE BofA, FRED', usd: ', ICE', fg: ', CNN', vix: ', Cboe' }[c.id] || ''}${weeks(c) < 16 ? `<b class="old"> ${weeks(c)}주치</b>` : ''}` : ''}</p>${c.now ? `<h3>${e(c.now)}</h3>` : ''}<p>${e(c.why)}</p></div>`).join('')}</div>
    <div class="rows"><div><h2>방금 나온 숫자</h2>${x.out.length ? `<ul class="days">${x.out.map(o => `<li><b>${e(md(o.d))}</b><span>${e(o.t)}</span></li>`).join('')}</ul>` : `<p>${e(x.none || '오늘은 새로 나온 큰 지표가 없다.')}</p>`}</div><div><h2>곧 나올 숫자</h2><ul class="days two">${x.ahead.map(o => `<li><b>${e(md(o.d))}</b><span>${e(o.t)}</span></li>`).join('')}</ul></div></div></div>`;
  },
};
// 차례를 누르면 그 소제목으로 가고, 읽고 있는 소제목을 짙게 한다
$('#page').addEventListener('click', v => { const b = v.target.closest('[data-to]'); if (b) scrollTo({ top: $('#s' + b.dataset.to).getBoundingClientRect().top + scrollY - $('header').offsetHeight - 24, behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); });
$('#page').addEventListener('click', v => { const b = v.target.closest('.say [data-op]'); if (!b) return; const box = b.closest('.say'); if (b.dataset.op !== 'open') return tell(box, b.dataset.op); const f = box.querySelector('form'); f.hidden = !f.hidden; if (!f.hidden) { f.querySelector('textarea').focus({ preventScroll: true }); f.scrollIntoView({ block: 'start' }); } });
$('#page').addEventListener('input', v => { const b = v.target.closest('.say'); if (b) keep.set(b.dataset.id, v.target.value); });
$('#page').addEventListener('submit', v => { v.preventDefault(); const t = v.target.querySelector('textarea').value.trim(); if (t) tell(v.target.closest('.say'), 'fix', t); });
const mark = () => { const L = [...document.querySelectorAll('.toc button')]; if (!L.length) return; let k = 0; L.forEach((b, i) => { if ($('#s' + i).getBoundingClientRect().top < innerHeight * .4) k = i; }); L.forEach((b, i) => b.toggleAttribute('data-on', i === k)); };
addEventListener('scroll', mark, { passive: true });
let at = null, wait = 0; const again = () => { clearTimeout(wait); wait = setTimeout(go, 200); };
addEventListener('resize', again); document.fonts?.addEventListener('loadingdone', again);   // 글꼴이 늦게 오면 줄 수가 달라진다
function go() {
  if (!D) return;
  if ($('.say form:not([hidden])') && at === location.hash.slice(1)) return;   // 적는 중에 화면을 새로 그려 글을 잃지 않게
  const h = location.hash.slice(1), L = h[0] === 'r' ? D.res || [] : D.articles, i = /^[ar][1-9]$/.test(h) && L[h[1] - 1] ? h[1] - 1 : -1, t = h === 'flow' && D.flow && window.DailyFlow ? 'flow' : h === 'ind' && D.ind ? 'ind' : D.res?.length && (h === 'res' || i >= 0 && h[0] === 'r') ? 'res' : 'front';
  figs = []; seen.disconnect(); document.documentElement.classList.toggle('long', i >= 0);   // 긴 글은 화면 전체를 내려 읽는다
  $('#page').innerHTML = i >= 0 ? V.read(L, i, h[0]) : V[t]();
  snug();
  document.querySelectorAll('.pic[data-f]').forEach(b => { b._f = figs[+b.dataset.f]; draw(b); seen.observe(b); });
  document.querySelectorAll('#tabs a').forEach(a => a.setAttribute('aria-selected', a.hash === '#' + t));
  if (at !== h) scrollTo(0, 0); at = h; mark();
}
function show(o) { D = o; $('#gate').hidden = true; $('#app').hidden = false; $('#date').textContent = day(o.date) + (o.sample ? ', 견본' : ''); $('#date').dateTime = o.date;
  $('#tabs a[href="#ind"]').hidden = !o.ind; $('#tabs a[href="#flow"]').hidden = !o.flow; $('#tabs a[href="#res"]').hidden = !o.res?.length; go(); }
const door = window.SeoksDoor.keep({ open: () => load(), paint(s, say, busy) {
  $('#app').hidden = true; $('#gate').hidden = false; $('#gate label').hidden = $('#pw').hidden = !!busy; $('#pw').required = !busy;
  $('#how').innerHTML = busy; $('#how').hidden = !busy; $('#gate button').textContent = busy ? '지금 다시 열기' : '열기'; $('#gmsg').textContent = say;
  if (s === 'soon') { $('#gate label').hidden = $('#pw').hidden = $('#gate button').hidden = true; $('#how').hidden = false; $('#how').textContent = '첫 호를 만들고 있습니다. 1월 1일 아침 7시에 열립니다.'; }
} });
// 답 칸을 쓰던 기기에서 잠금이 풀리면, 그 기기에만 다시 들어가는 길을 보인다
const MINE = 'seoks-daily-mine', was = () => { try { return localStorage.getItem(MINE) === '1'; } catch { return false; } };
function mine() { if (SAY) try { localStorage.setItem(MINE, '1'); } catch { /* 저장이 막힌 기기 */ } }
async function load() {
  if (window.DAILY) { SAY = {}; return show(window.DAILY); }
  let r; try { r = await fetch('/api/radar/daily', { cache: 'no-store', signal: AbortSignal.timeout(20000) }); } catch { return door.at(navigator.onLine === false ? 'net' : 'busy'); }
  if (r.status === 401) return door.at('lock');   // 서버가 옛 코드일 때
  const j = await r.json().catch(() => null);
  if (j?.soon) return door.at('soon');
  if (!r.ok || !j?.daily) return door.at('busy');
  $('#pw').value = ''; SAY = j.say || null; mine(); show(j.daily);
  if (location.hash === '#login' && !SAY) door.at('lock');
}
$('#gate').addEventListener('submit', async x => { x.preventDefault(); const b = $('#gate button'); b.disabled = true; await door.push($('#pw').value); b.disabled = false; });
addEventListener('hashchange', () => location.hash === '#login' && !SAY && D ? door.at('lock') : ($('#app').hidden && D && ($('#gate').hidden = true, $('#app').hidden = false), go()));
load();
/* 열어 둔 채 다음 날이 되면 새 판을 저절로 받는다 */
document.addEventListener('visibilitychange', async () => { if (document.hidden || !D || window.DAILY || $('.say textarea')?.value) return; try { const r = await fetch('/api/radar/daily', { cache: 'no-store' }); if (r.status === 401 || !$('#gate').hidden) return; const j = r.ok && await r.json(); if (j?.daily && JSON.stringify([j.daily, j.say || null]) !== JSON.stringify([D, SAY])) { SAY = j.say || null; show(j.daily); } } catch { /* 다음에 볼 때 다시 */ } });
})();
