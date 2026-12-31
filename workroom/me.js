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
  function html({ data, all, jobs, stuck, av, NM, nmOf, esc, dur, answered, goalOf }) {
    const A = (data?.asks || []).filter(a => a.state === 'open' && !answered.has(a.id));
    const hand = stuck.filter(r => r.me && !A.some(a => String(r.task).includes(a.q))), bad = stuck.filter(r => !r.me);
    const go = jobs, idle = all.filter(c => ['rest', 'sleep'].includes(c.st.state)), T = data?.todo || [], n = A.length + hand.length + T.length;
    const nx = (data?.next || []).filter(x => Date.parse(x.at) > Date.now()).slice(0, 3);
    // 함께 살핀 사람을 묶기 전에 지금 맡은 사람만 가린다. 디자인팀의 대표 얼굴은 작업 기록이 아니다.
    const open = [], waiting = [], fin = [], solo = [...jobs];
    for (const x of data?.relay || []) {
      if (!x.steps?.length) continue;
      const row = fold(x);
      if (x.steps.every(s => s.to)) { if (fin.length < 3) fin.push(row); continue; }
      const owners = new Set(x.steps.filter(s => s.from && !s.to && !s.as).map(s => s.who));
      if (!jobs.some(c => owners.has(c.m.base || c.m.id))) { waiting.push(row); continue; }
      open.push(row);
      for (const id of owners) {
        const i = solo.findIndex(c => (c.m.base || c.m.id) === id);
        if (i >= 0) solo.splice(i, 1);
      }
    }
    const face = (id, k = '') => { const c = all.find(c => c.m.id === id); return c ? av(c.m, 'mav ' + k) : ''; };
    const nm = s => s.as || NM(s.who), who = s => s.team?.length ? `<span class="mteam">${s.team.slice(0, 3).map(id => face(id)).join('')}</span>` : face(s.who);   // as: '디자인팀'처럼 보일 이름, team: 함께 맡은 얼굴들
    const mk = x => { const s = x.steps.find(s => s.from && !s.to), g = s && goalOf(s.who); return g ? `<i class="gm" style="color:${esc(g.color)}">${esc(g.mark)}</i>` : ''; };
    const relay = (x, end) => { const at = x.steps.findIndex(s => s.from && !s.to), w = x.steps[at];
      return `<div class="mr${end ? ' end' : ''}" ${end ? '' : ` data-relay="${esc(x.id)}" role="button" tabindex="0" aria-pressed="${x.id === cur(data)}"`}><p class="mt">${mk(x)}${esc(x.title)}</p><ol class="ol">${x.steps.map((s, i) => `<li class="${s.to ? 'ok' : i === at ? 'now' : 'yet'}">${who(s)}<b>${esc(nm(s))}</b><i>${esc(s.do)}${i === at ? ' ' + esc(dur(s.from).replace('째', '')) : ''}</i></li>`).join('')}</ol>${w ? `<small class="mw"><b>${esc(nm(w))}</b> ${esc(w.do)} ${esc(dur(w.from).replace('째', ''))}</small>` : ''}</div>`; };
    const wait = waiting.length ? `<div class="mwaiting"><h3>기다리는 일<em>${waiting.length}</em></h3>${waiting.map(x => {
      const s = x.steps.find(s => s.from && !s.to) || x.steps.find(s => !s.to);
      return `<button type="button" data-relay="${esc(x.id)}"><b>${esc(x.title)}</b> · ${esc(nm(s))} ${esc(s.do)}</button>`;
    }).join('')}</div>` : '';
    const ok = x => `<button type="button" class="mok" data-todone="${esc(x.id)}" aria-label="${esc(x.t)}, 했음으로 표시"></button>`;
    const td = (x, big) => { const t = x.url ? 'a' : 'div', w = x.where && !x.url ? `<small>${esc(x.where)}</small>` : ''; return `<div class="mtr${big ? ' big' : ''}">${ok(x)}<${t}${x.url ? ` href="${esc(x.url)}" target="_blank" rel="noopener"` : ''} class="${big ? 'mq' : 'mq2'} mtd">${big ? `<p>${esc(x.t)}${w}</p>${face('ca', 'l')}` : `<b>${esc(x.t)}${w}</b>`}${x.url ? '<i class="mgt" aria-hidden="true">›</i>' : ''}</${t}></div>`; };   // 동그라미를 누르면 했음으로 빠지고, 글을 누르면 그 일을 하는 곳으로, 갈 주소가 없으면 어디서 하는지
    const q = (A.length + hand.length ? '' : T.slice(0, 1).map(x => td(x, 1)).join('')) + A.map((a, i) => i ? `<button type="button" class="mq2" data-ask="${esc(a.id)}">${face(a.who, 's')}<b>${esc(a.q)}</b></button>`
      : `<div class="mq"><p>${esc(a.q)}</p>${face(a.who, 'l')}</div><button type="button" class="mgo" data-ask="${esc(a.id)}">고르기</button>`).slice(0, 3).join('')
      + hand.slice(0, 2).map(r => `<div class="mq2">${face(r.who, 's')}<b>${esc(r.note || r.task)}</b></div>`).join('')
      + (T.length > (A.length + hand.length ? 0 : 1) ? `<div class="mtl">${T.slice(A.length + hand.length ? 0 : 1, 3).map(x => td(x)).join('')}${T.length > 3 ? `<small class="mmore">그 밖에 ${T.length - 3}가지</small>` : ''}</div>` : '');
    return `<section class="mc mdo${n ? ' on' : ''}" data-n="${n}"><h3>석스님이 하실 일${n ? `<em>${n}</em>` : ''}</h3>${n ? q : `<div class="mq"><p>지금은 없습니다</p>${face((idle[0] || go[0])?.m.id, 'l hi')}</div>`}</section>`
      + (bad.length ? `<section class="mc mbad"><h3>막힌 것<em>${bad.length}</em></h3>${bad.slice(0, 2).map(r => `<div class="ml" data-who="${esc(r.who || '')}">${face(r.who)}<p><b>${esc(r.task)}</b><small>${esc([['줄 서는 중', '끊김'].includes(r.why) ? r.why : '', r.note || r.why, r.t ? dur(r.t) : ''].filter(Boolean).join(', '))}</small></p></div>`).join('')}</section>` : '')
      + `<section class="mc mgoing"><h3>하는 일<em>${jobs.length}</em></h3><div class="mls">${open.map(x => relay(x)).join('')}${solo.map(c => `<div class="ml" data-who="${esc(c.m.id)}" role="button" tabindex="0">${av(c.m, 'mav')}<p><b>${esc(c.st.task)}</b><small>${esc([nmOf(c) + ' 혼자', dur(c.st.since)].filter(Boolean).join(', '))}</small></p></div>`).join('')}${jobs.length ? '' : '<p class="mno">지금 도는 일이 없습니다</p>'}</div>${wait}${fin.length && open.length < 3 ? `<div class="mfin"><h3>함께 끝낸 일</h3>${fin.map(x => relay(x, 1)).join('')}</div>` : ''}${idle.length ? `<div class="mrest"><span>${idle.slice(0, idle.length > 6 ? 5 : 6).map(c => av(c.m, 'mav')).join('')}${idle.length > 6 ? `<u>+${idle.length - 5}</u>` : ''}</span><small>쉬는 동료 ${idle.length}명</small></div>` : ''}</section>`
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
  // 지도에서 이름을 크게 보일 일 하나: 누른 일, 누르지 않았으면 가장 최근에 넘어간 일
  let picked = null;
  const cur = data => { const L = (data?.relay || []).filter(x => x.steps.some(s => s.from && !s.to)); if (L.some(x => x.id === picked)) return picked;
    const at = x => { const i = x.steps.findIndex(s => s.from && !s.to); return i > 0 ? Date.parse(x.steps[i].from) : 0; }; return L.filter(at).sort((a, b) => at(b) - at(a))[0]?.id; };
  const pick = id => { picked = id; };
  const named = (data, id) => { const x = (data?.relay || []).find(x => x.id === cur(data)); if (!x) return false; const i = x.steps.findIndex(s => s.from && !s.to); return [x.steps[i - 1]?.who, x.steps[i]?.who].includes(id); };
  return { html, fit, pick, named };
})();
