/* 왼쪽 「석스님 자리」: 빈 방 목록 대신 하실 일, 막힌 것, 하는 중, 다음 일정. wr.js renderCards가 부른다. 방은 지도에서 누른다. */
window.WRMe = (() => {
  const when = iso => { const d = new Date(iso), f = o => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', ...o }).format(d), k = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(x);
    const n = Math.round((Date.parse(k(d)) - Date.parse(k(Date.now()))) / 864e5), h = +new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Seoul', hour: '2-digit', hour12: false }).format(d), m = f({ minute: 'numeric' }).replace(/\D/g, '');
    return [n === 0 ? '오늘' : n === -1 ? '어제' : n === 1 ? '내일' : n === 2 ? '모레' : f({ month: 'numeric', day: 'numeric' }), `${h < 12 ? '오전' : '오후'} ${h % 12 || 12}시${+m ? ` ${+m}분` : ''}`]; };
  /* 여럿이 나란히 살핀 자리는 한 자리로 묶는다: 만든 이, 함께 본 이들, 확인. 그래도 셋이 넘으면 지금 자리 둘레의 셋만 */
  function fold(x) {
    const G = []; for (const s of x.steps || []) { const g = G[G.length - 1]; if (g && g[0].do === s.do) g.push(s); else G.push([s]); }
    let S = G.map(g => { if (g.length < 2) return g[0]; const live = g.filter(s => s.from && !s.to), ids = [...new Set(g.map(s => s.who))]; const { to, ...o } = live[0] || g[g.length - 1];
      return { ...o, ...(live.length || g.some(s => !s.to) ? {} : { to: g.map(s => s.to).sort().pop() }), ...(ids.length > 1 ? { team: ids, as: `${ids.length}명 함께` } : {}) }; });
    if (S.length > 3) { const i = S.findIndex(s => s.from && !s.to), e = i < 0 ? S.length : Math.min(S.length, Math.max(3, i + 2)); S = S.slice(e - 3, e); }
    return { ...x, steps: S };
  }
  function html({ data, all, stuck, av, NM, nmOf, esc, dur, answered, goalOf }) {
    const A = (data?.asks || []).filter(a => a.state === 'open' && !answered.has(a.id));
    const hand = stuck.filter(r => r.me && !A.some(a => String(r.task).includes(a.q))), bad = stuck.filter(r => !r.me);
    const go = all.filter(c => c.st.state === 'work' || c.st.state === 'meet'), idle = all.filter(c => ['rest', 'sleep'].includes(c.st.state)), n = A.length + hand.length;
    const nx = (data?.next || []).filter(x => Date.parse(x.at) > Date.now()).slice(0, 3);
    const R = (data?.relay || []).map(fold).filter(x => x.steps?.length > 1), open = R.filter(x => x.steps.some(s => !s.to)), fin = R.filter(x => x.steps.every(s => s.to)).slice(0, 3);
    const inR = new Set(open.flatMap(x => x.steps.filter(s => s.from && !s.to).map(s => s.who))), solo = go.filter(c => !inR.has(c.m.id));
    const face = (id, k = '') => { const c = all.find(c => c.m.id === id); return c ? av(c.m, 'mav ' + k) : ''; };
    const nm = s => s.as || NM(s.who), who = s => s.team?.length ? `<span class="mteam">${s.team.slice(0, 3).map(id => face(id)).join('')}</span>` : face(s.who);   // as: '디자인팀'처럼 보일 이름, team: 함께 맡은 얼굴들
    const mk = x => { const s = x.steps.find(s => s.from && !s.to), g = s && goalOf(s.who); return g ? `<i class="gm" style="color:${esc(g.color)}">${esc(g.mark)}</i>` : ''; };
    const relay = (x, end) => { const at = x.steps.findIndex(s => s.from && !s.to), w = x.steps[at];
      return `<div class="mr${end ? ' end' : ''}" ${end ? '' : ` data-relay="${esc(x.id)}" role="button" tabindex="0" aria-pressed="${x.id === cur(data)}"`}><p class="mt">${mk(x)}${esc(x.title)}</p><ol class="ol">${x.steps.map((s, i) => `<li class="${s.to ? 'ok' : i === at ? 'now' : 'yet'}">${who(s)}<b>${esc(nm(s))}</b><i>${esc(s.do)}${i === at ? ' ' + esc(dur(s.from).replace('째', '')) : ''}</i></li>`).join('')}</ol>${w ? `<small class="mw"><b>${esc(nm(w))}</b> ${esc(w.do)} ${esc(dur(w.from).replace('째', ''))}</small>` : ''}</div>`; };
    const q = A.map((a, i) => i ? `<button type="button" class="mq2" data-ask="${esc(a.id)}">${face(a.who, 's')}<b>${esc(a.q)}</b></button>`
      : `<div class="mq"><p>${esc(a.q)}</p>${face(a.who, 'l')}</div><button type="button" class="mgo" data-ask="${esc(a.id)}">고르기</button>`).slice(0, 3).join('')
      + hand.slice(0, 2).map(r => `<div class="mq2">${face(r.who, 's')}<b>${esc(r.note || r.task)}</b></div>`).join('');
    return `<section class="mc mdo${n ? ' on' : ''}"><h3>석스님이 하실 일${n ? `<em>${n}</em>` : ''}</h3>${n ? q : `<div class="mq"><p>지금은 없습니다</p>${face((idle[0] || go[0])?.m.id, 'l hi')}</div>`}</section>`
      + (bad.length ? `<section class="mc mbad"><h3>막힌 것<em>${bad.length}</em></h3>${bad.slice(0, 2).map(r => `<div class="ml" data-who="${esc(r.who || '')}">${face(r.who)}<p><b>${esc(r.task)}</b><small>${esc([['줄 서는 중', '끊김'].includes(r.why) ? r.why : '', r.note || r.why, r.t ? dur(r.t) : ''].filter(Boolean).join(', '))}</small></p></div>`).join('')}</section>` : '')
      + `<section class="mc mgoing"><h3>하는 일<em>${open.length + solo.length}</em></h3><div class="mls">${open.map(x => relay(x)).join('')}${solo.map(c => `<div class="ml" data-who="${esc(c.m.id)}" role="button" tabindex="0">${av(c.m, 'mav')}<p><b>${esc(c.st.task)}</b><small>${esc([nmOf(c) + ' 혼자', dur(c.st.since)].filter(Boolean).join(', '))}</small></p></div>`).join('')}${open.length + solo.length ? '' : '<p class="mno">지금 도는 일이 없습니다</p>'}</div>${fin.length && open.length < 3 ? `<div class="mfin"><h3>함께 끝낸 일</h3>${fin.map(x => relay(x, 1)).join('')}</div>` : ''}${idle.length ? `<div class="mrest"><span>${idle.slice(0, idle.length > 6 ? 5 : 6).map(c => av(c.m, 'mav')).join('')}${idle.length > 6 ? `<u>+${idle.length - 5}</u>` : ''}</span><small>쉬는 동료 ${idle.length}명</small></div>` : ''}</section>`
      + (nx.length ? `<section class="mc mnext"><h3>다음 일정${nx.length > 2 ? `<span class="n2">그 밖에 ${nx.length - 2}건</span>` : ''}${nx.length > 1 ? `<span class="n1">그 밖에 ${nx.length - 1}건</span>` : ''}</h3>${nx.map(x => { const [d, h] = when(x.at); return `<div class="mn"><time><b>${d}</b>${h}</time><p>${esc(x.t)}</p></div>`; }).join('')}</section>` : '');
  }
  function fit() { const L = document.querySelector('.mls'); if (!L) return; let n = 0, m; const s = L.closest('.mc'), D = s.querySelector('.mfin'), Z = s.querySelector('.mrest');
    const names = () => L.querySelectorAll('.mr:not(.end)').forEach(r => { const o = r.querySelector('ol'); r.classList.remove('nonext'); if (getComputedStyle(o).display === 'flex' && o.scrollWidth > o.clientWidth + 1) r.classList.add('nonext'); });   // 한 줄로 줄었을 때 자리가 모자란 줄만 다음 차례의 이름을 뺀다
    names();
    if (Z && s.scrollHeight > s.clientHeight + 1) Z.remove();
    if (s.scrollHeight > s.clientHeight + 1) s.classList.add('snug');   // 조금 넘치면 사이부터 좁힌다
    if (s.scrollHeight > s.clientHeight + 1) { s.classList.remove('snug'); s.classList.add('tight'); names(); };   // 한 줄씩으로 줄이고, 그래도 넘칠 때만 덜어 낸다
    if (s.scrollHeight > s.clientHeight + 1) document.querySelector('.mnext')?.classList.add('short');   // 하는 일을 덜어 내기 전에 셋째 일정부터 접는다
    while (D && s.scrollHeight > s.clientHeight + 1 && D.querySelector('.ml,.mr')) { [...D.querySelectorAll('.ml,.mr')].pop().remove(); if (!D.querySelector('.ml,.mr')) D.remove(); }
   
    while (s.scrollHeight > s.clientHeight + 1 && L.querySelectorAll('.ml,.mr').length > 1) { [...L.querySelectorAll('.ml,.mr')].pop().remove(); n++; if (!m) { m = document.createElement('small'); m.className = 'mmore'; L.append(m); } m.textContent = `그 밖에 ${n}가지`; } }
  // 지도에 한 번에 한 길만: 누른 일, 누르지 않았으면 가장 최근에 넘어간 일
  let picked = null;
  const cur = data => { const L = (data?.relay || []).filter(x => x.steps.some(s => s.from && !s.to)); if (L.some(x => x.id === picked)) return picked;
    const at = x => { const i = x.steps.findIndex(s => s.from && !s.to); return i > 0 ? Date.parse(x.steps[i].from) : 0; }; return L.filter(at).sort((a, b) => at(b) - at(a))[0]?.id; };
  const pick = id => { picked = id; };
  const named = (data, id) => { const x = (data?.relay || []).find(x => x.id === cur(data)); if (!x) return false; const i = x.steps.findIndex(s => s.from && !s.to); return [x.steps[i - 1]?.who, x.steps[i]?.who].includes(id); };
  /* 지도: 일을 넘긴 동료에게서 받은 동료에게로 점선과 화살촉을 잇는다(움직이지 않음) */
  let svg, key = '', aroundK, aroundD;
  /* 개발실 책상의 컴퓨터를 점선이 가리지 않게: 길이 컴퓨터에 닿으면 넘긴 동료와 받는 동료의 머리 위나 옆을 잇는 길 가운데 가장 짧은 것을 고른다. pad는 점선 굵기의 반과 화면 2px */
  function around(x, y, X, Y, sa, sb, pad) {
    const k = [x, y, X, Y, pad].map(Math.round).join(); if (k !== aroundK) { aroundK = k; aroundD = find(x, y, X, Y, sa, sb, pad); } return aroundD;
  }
  function find(x, y, X, Y, sa, sb, pad) {
    const R = window.WRPcs?.at() || [], P = (a, b, c, t) => (1 - t) * (1 - t) * a + 2 * t * (1 - t) * b + t * t * c;
    const hit = (x, y, cx, cy, ex, ey) => { for (let t = 0; t <= 1; t += .02) { const px = P(x, cx, ex, t), py = P(y, cy, ey, t); if (R.some(r => px > r[0] - pad && px < r[2] + pad && py > r[1] - pad && py < r[3] + pad)) return true; } return false; };
    const h = Math.min(120, 30 + Math.hypot(X - x, Y - y) * .22); if (!hit(x, y, (x + X) / 2, Math.min(y, Y) - h, X, Y)) return '';
    let best = '', len = 1e9;
    for (const [sx, sy] of [[x, y], [x + 30, sa], [x - 30, sa]]) for (const [ex, ey] of [[X, Y], [X + 30, sb], [X - 30, sb]]) for (let cx = 40; cx <= 1120; cx += 30) for (let cy = 200; cy <= 800; cy += 30) { const l = Math.hypot(cx - sx, cy - sy) + Math.hypot(ex - cx, ey - cy); if (l < len && !hit(sx, sy, cx, cy, ex, ey)) { len = l; best = `M${sx | 0} ${sy | 0}Q${cx} ${cy} ${ex | 0} ${ey | 0}`; } }
    return best;
  }
  function lines(map, chars, data, goalOf) {
    const small = innerWidth < 641;
    const L = (data?.relay || []).filter(x => x.id === cur(data)).map(x => { const i = x.steps.findIndex(s => s.from && !s.to); return i > 0 ? [x.steps[i - 1].who, x.steps[i].who] : 0; }).filter(Boolean);
    if (!svg) { svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); svg.setAttribute('class', 'mpass'); map.append(svg); }
    const G = []; const D = L.map(([a, b]) => {  const body = id => chars[id] && !chars[id].el.hidden ? chars[id] : Object.values(chars).find(c => c.m.base === id && !c.el.hidden), A = body(a), B = body(b); if (!A || !B) return ''; const x = A.x, y = A.y - 40, X = B.x, Y = B.y - 62, h = Math.min(120, 30 + Math.hypot(X - x, Y - y) * .22); if (Math.hypot(X - x, Y - y) < 110) return ''; G.push(goalOf(b)); const by = around(x, y, X, Y, A.y - 24, B.y - 24, 6 + 2 * (+getComputedStyle(map).getPropertyValue('--zs') || 1)); if (by) return by; return `M${x | 0} ${y | 0}Q${(x + X) / 2 | 0} ${Math.min(y, Y) - h | 0} ${X | 0} ${Y | 0}`; }).filter(Boolean);
    if (D.join() === key) return; key = D.join();
    svg.innerHTML = '<defs><marker id="mpA" viewBox="0 0 12 12" refX="7" refY="6" markerWidth="17" markerHeight="17" markerUnits="userSpaceOnUse" orient="auto"><path d="M2 1.5 11 6 2 10.5Z" class="ah"/></marker></defs>'
      + D.map((d, i) => `<path class="u" d="${d}"/><path class="d" d="${d}"/><path class="h" d="${d}" marker-end="url(#mpA)"/>`).join('');
  }
  return { html, fit, lines, pick, named };
})();
