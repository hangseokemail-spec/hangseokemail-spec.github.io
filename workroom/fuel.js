/* AI별 남은 사용량. 자료는 state.usage: [{who, name?, h5:{left,reset}, day:{left,reset}(하루 한도), wk:{left,reset}, mo:{left,reset}, usable?, note?, at, how:'공식'|'계산값', old?}], left는 남은 %(0~100). mo는 우리가 정한 이달 예산이고 충전 잔액이 아니다. usable이 false면(또는 note가 있고 0%이면) 지금 못 쓰는 것이라 건전지를 비우고, 자세히 보기에서 예산과 note를 따로 보인다. old는 이번에 못 재어 마지막 값을 보인다는 뜻. 평소에는 아래 줄에 작게, 20% 밑으로 내려간 AI만 이름과 함께 나온다. */
/* 긴 목록은 줄이 온전히 끝나는 높이에서 멈추고 '아래로 더 보기'를 보인다. 정거장 창(rail.js)도 함께 쓴다 */
window.WRends = (d, rows) => { const ul = d.querySelector('ul'), dn = d.querySelector('.dn'); if (!ul || !dn || ul.scrollHeight <= ul.clientHeight + 2) return; dn.hidden = false;
  const top = ul.getBoundingClientRect().top, room = ul.clientHeight, ends = [...ul.querySelectorAll(rows)].map(x => x.getBoundingClientRect().bottom - top).filter(y => y <= room + 1); if (ends.length) ul.style.height = Math.floor(Math.max(...ends)) + 'px';
  ul.onscroll = () => { dn.style.visibility = ul.scrollTop + ul.clientHeight >= ul.scrollHeight - 4 ? 'hidden' : ''; }; };
window.WRFuel = (() => {
  const LOW = 20, esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let C = null;
  const two = U => (U || []).flatMap(u => u.who === 'gem' && u.chat ? [u, { ...u.chat, who: 'gemchat' }] : [u]);   // 네온은 자리가 둘이고 사용량이 따로 돈다: gem 줄은 안티그래비티, 그 안의 chat은 제미나이 채팅(모르면 null)
  const usable = U => (U || []).filter(u => min(u));   // 값이 하나도 없는 AI는 지어내지 않고 넣지 않는다
  const num = x => Number.isFinite(x?.left) ? Math.max(0, Math.min(100, Math.round(x.left))) : null;
  const min = u => { const L = [u.h5, u.day, u.wk, u.mo].filter(x => num(x) != null).sort((a, b) => a.left - b.left); return L[0] || null; };   // 둘 중 먼저 바닥날 쪽
  const off = u => u.usable === false || !!u.note && num(min(u)) === 0, rank = u => off(u) ? 101 : num(min(u)), isLow = u => !off(u) && num(min(u)) < LOW;
  const at = iso => { const d = new Date(iso), k = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(x), n = Math.round((Date.parse(k(d)) - Date.parse(k(Date.now()))) / 864e5), [h, m] = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(d).split(':').map(Number);
    return `${n === 0 || Date.parse(iso) - Date.now() < 9 * 36e5 && Date.parse(iso) > Date.now() ? '' : n === 1 ? '내일 ' : n === -1 ? '어제 ' : new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'long', day: 'numeric' }).format(d) + ' '}${h < 12 ? '오전' : '오후'} ${h % 12 || 12}시${m && Math.abs(n) < 2 ? ` ${m}분` : ''}`; };
  const duo = U => { const g = usable(U).find(u => u.who === 'gem'), k = usable(U).find(u => u.who === 'gemchat'), go = g?.via === 'chat' && num(min(g)) === 0; return g && (k || go) ? { g, k, go } : null; };   // go: 안티그래비티를 다 써서 채팅으로 이어 가는 중. '다 씀'으로 세우지 않는다
  const cell = v => `<i class="fc${v == null ? ' na' : v < LOW ? ' low' : ''}"><u style="width:${v ?? 0}%"></u></i>`;
  const face = u => { const c = C.all.find(c => c.m.id === (u.who === 'gemchat' ? 'gem' : u.who)); return c ? C.av(c.m, 'mav s') : '<span class="mav s fsv" aria-hidden="true"></span>'; };
  const name = u => u.name || (u.who === 'gemchat' ? '제미나이 채팅' : u.who === 'gem' && duo(C.usage) ? '안티그래비티' : { ca: '클로드 A', cb: '클로드 B' }[u.who] || C.NM(u.who));   // 한도는 계정마다라 모델 이름을 붙이지 않는다
  const HAND = new Set(['muse', 'pickle', 'gemchat']);   // 때마다 저절로 재지 못하는 값. 숫자 뒤에 언제 확인한 값인지 적고, 재는 주기(한 시간)를 넘기면 회색으로 둔다
  const past = iso => { const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 6e4)); return m < 1 ? '방금' : m < 60 ? `${m}분 전` : m < 1440 ? `${Math.floor(m / 60)}시간 전` : `${Math.floor(m / 1440)}일 전`; };
  const short = iso => { const f = o => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', ...o }).format(new Date(iso)); return Date.parse(iso) - Date.now() < 9 * 36e5 ? f({ hour: '2-digit', minute: '2-digit', hour12: false }) : at(iso).trim(); };
  const stale = u => u.old || HAND.has(u.who) && Date.now() - Date.parse(u.at) >= 75 * 6e4;   // 저절로 재는 AI는 서버가 붙이는 old(core/workroom/extra.py)를 따른다
  /* 모든 AI가 같은 꼴이다(석스님 12/30): 위에 이름, 아래에 배터리, 그 옆에 남은 %. 모자란 AI는 다시 차는 때, 묵은 값은 확인한 때를 뒤에 붙인다 */
  const slot = (u, badge = '', calm) => { const m = min(u), v = num(m), no = off(u), low = !no && v < LOW && !calm, h = hurry(u);
    const tail = no ? '' : low || v === 0 ? m.reset ? `<small class="re">${esc(short(m.reset))}에 참</small>` : '' : h ? `<small class="re">${h}시간 안에 먼저 쓰기</small>` : u.at && stale(u) ? `<small class="ago">${past(u.at)}</small>` : '';
    return `<span class="slot${!no && stale(u) ? ' old' : ''}"><b>${esc(name(u))}${badge}</b><span>${cell(no ? null : v)}<em class="funum">${no ? '못 씀' : v + '%'}</em>${tail}</span></span>`; };
  /* 곧 새로 차는데 많이 남은 AI: 밀린 일을 몰아 줄 자리(석스님 12/30). 주간이나 이달 한도가 하루 안에 새로 차고 30% 넘게 남았으며, 5시간 한도에 막히지 않은 것. 자기 재는 주기(저절로 30분, 뮤즈와 피클과 제미나이 채팅 1시간)를 넘긴 옛 값에는 붙이지 않는다 */
  const HURRY = 24, MUCH = 30, hurry = u => { const w = u.wk || (u.mo?.reset && u.who !== 'api' ? u.mo : null), h = w?.reset ? (Date.parse(w.reset) - Date.now()) / 36e5 : 0; return w && h > 0 && h <= HURRY && num(w) >= MUCH && !off(u) && !isLow(u) && !stale(u) && Date.now() - Date.parse(u.at) < (HAND.has(u.who) ? 75 : 45) * 6e4 ? Math.max(1, Math.floor(h)) : 0; };
  const say = u => `${name(u)} ${off(u) ? u.note || '지금은 쓸 수 없습니다' : num(min(u)) + '% 남음'}${u.at && !off(u) ? `(${past(u.at)} 확인)` : ''}`;
  const one = u => {
    const lead = C.leader && u.who === C.leader;
    const badge = lead ? `<span class="lead-status"><b>대장</b>${esc((C.status || '').replace(/^석스님 /, ''))}</span>` : '';
    return `<span class="fu${isLow(u) ? ' low' : ''}${off(u) ? ' no' : ''}${hurry(u) ? ' soon' : ''}"${lead ? ' data-leader' : ''} title="${esc(say(u))}">${face(u)}${slot(u)}${badge}</span>`;
  };
  const pair = ({ g, k, go }) => { const st = C.all.find(c => c.m.id === 'gem')?.st || {}, here = go || st.via === 'chat' ? 'k' : 'g', on = st.state === 'work' ? '<i class="now">일하는 중</i>' : go ? '<i class="now rest">이어 감</i>' : '';
    return `<span class="fu duo${go ? ' go' : ''}" title="${esc('네온: ' + say(g) + (k ? ', ' + say(k) : ''))}">${face(g)}${slot(g, here === 'g' ? on : '', go)}${k ? slot(k, here === 'k' ? on : '') : `<span class="slot"><b>제미나이 채팅${on}</b></span>`}</span>`; };
  /* API 크레딧(석스님 12/30 "api 남은양을 볼 수 있으면"): 구독 한도와 달리 돈이라 %가 아니라 금액으로 적고, 동전 그림으로 가른다. 자료는 state.credits: {at, old, items:[{name, cur, left, given, expires, free, usable, note}]}. 회사마다 묶고, 남은 돈을 모르는 회사는 자세히 보기에서만 '모름'이라고 적는다 */
  const FIRM = [[/오픈AI|openai|gpt/i, '오픈AI'], [/구글|google|gemini|제미나이/i, '구글'], [/클로드|앤트로픽|claude/i, '클로드']], money = (v, cur) => cur === 'KRW' ? Math.floor(v).toLocaleString('ko-KR') + '원' : '$' + (v >= 100 ? Math.floor(v) : v.toFixed(2).replace('.00', ''));
  const days = x => x ? Math.round((Date.parse(x.slice(0, 10)) - Date.parse(new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(Date.now()))) / 864e5) : null, gone = x => `${+x.slice(5, 7)}월 ${+x.slice(8, 10)}일`;
  const firms = cr => { const M = new Map(); for (const x of cr?.items || []) { const f = FIRM.find(([r]) => r.test(x.name))?.[1] || x.name, k = f + x.cur; M.has(k) || M.set(k, { f, cur: x.cur, L: [] }); M.get(k).L.push(x); }
    return [...M.values()].map(g => { const K = g.L.filter(x => x.left != null), full = K.length && K.every(x => x.given > 0), left = K.reduce((a, x) => a + x.left, 0), due = K.filter(x => x.usable && x.left > 0 && x.expires && days(x.expires) >= 0).sort((a, b) => a.expires.localeCompare(b.expires))[0];
      return { ...g, known: K.length > 0, left, pct: full ? Math.max(0, Math.min(100, Math.round(left / K.reduce((a, x) => a + x.given, 0) * 100))) : null, due, ok: g.L.some(x => x.usable) }; }); };
  const SOON = 7, coins = '<span class="mav s fcoin" aria-hidden="true"></span>';   // 이레 안에 사라지면 초록으로 세운다
  const purse = cr => { const F = firms(cr).filter(g => g.known); if (!F.length) return ''; const hot = F.some(g => g.due && days(g.due.expires) <= SOON);
    return `<span class="fu api${hot ? ' hot' : ''}" title="${esc('API 크레딧: ' + F.map(g => `${g.f} ${money(g.left, g.cur)} 남음${g.ok ? '' : '(아직 못 씀)'}`).join(', '))}">${coins}${F.map(g => { const n = g.due ? days(g.due.expires) : null, low = g.pct != null && g.pct < LOW;
      return `<span class="slot${cr.old || !g.ok ? ' old' : ''}${n != null && n <= SOON ? ' first' : ''}${n != null && n <= SOON && g.due.left < g.left ? ' part' : ''}"><b>${esc(g.f)} API</b><span>${g.pct == null ? '' : `<i class="fc${low ? ' low' : ''}"><u style="width:${g.pct}%"></u></i>`}<em class="funum">${money(g.left, g.cur)}${n != null && n <= SOON ? '<span>,</span>' : ''}</em>${n != null && n <= SOON ? `<small class="re">${n ? n + '일' : '오늘'} 안에 ${g.due.left < g.left ? money(g.due.left, g.cur) + '<span> 먼저</span> ' : ''}쓰기</small>` : ''}</span></span>`; }).join('')}</span>`; };
  function strip(ctx) {
    C = ctx = { ...ctx, usage: two(ctx.usage) }; const U = usable(ctx.usage); if (!U.length && !firms(ctx.credits).some(g => g.known)) return '';
    const D = duo(ctx.usage), hold = u => D && (u === D.g || u === D.k) && (D.go || !isLow(D.g) && !isLow(D.k));   // 한 얼굴에 묶어 보이는 둘
    const W = U.filter(u => isLow(u) && !(D?.go && u === D.g)).sort((a, b) => rank(a) - rank(b))[0]; let k = document.querySelector('#lowp');   // 휴대폰과 세로: 아래 줄이 멀어 지도 오른쪽 위에도 가장 적게 남은 하나를 둔다
    if (!k) { k = document.createElement('button'); k.type = 'button'; k.id = 'lowp'; document.querySelector('#mapbox')?.append(k); }
    k.hidden = !W; k.textContent = W ? `${name(W)} ${num(min(W)) ? num(min(W)) + '% 남음' : '다 씀'}${ctx.example ? ' (예시)' : ''}` : '';
    return `<button type="button" id="fuel" aria-label="AI별 남은 사용량 자세히 보기"><b>남은 사용량</b>${ctx.example ? '<small>예시</small>' : ''}${D && hold(D.g) ? pair(D) : ''}${U.filter(u => !hold(u)).sort((a, b) => rank(a) - rank(b)).map(one).join('')}${purse(ctx.credits)}</button>`;
  }
  /* 한 줄에 다 들어갈 때까지 덜 중요한 것부터 한 단계씩 뺀다(fuel.css의 data-lv). 두 줄로 쌓는 세로 화면과 휴대폰은 빼지 않는다 */
  function fit() {
    const bar = document.querySelector('#bar'), f = bar?.querySelector('#fuel');
    if (!f) return;
    bar.dataset.lv = 0;
    if (getComputedStyle(bar).flexWrap === 'wrap') return;
    const over = () => {
      const right = f.getBoundingClientRect().right;
      return f.scrollWidth > f.clientWidth || right > f.parentElement.getBoundingClientRect().right || bar.scrollWidth > bar.clientWidth
        || [...f.children].some(item => item.getBoundingClientRect().right > right);
    };
    for (let n = 1; n <= 7 && over(); n++) bar.dataset.lv = n;
  }
  // 날씨가 나중에 들어오면 창 너비가 그대로여도 사용량 자리가 좁아진다.
  const teams = document.querySelector('#bteams');
  if (teams) new ResizeObserver(() => requestAnimationFrame(fit)).observe(teams);
  addEventListener('resize', fit); document.fonts?.ready.then(fit);
  document.fonts?.addEventListener('loadingdone', fit);
  function open() {
    let d = document.querySelector('#fuelm'); if (!d) { d = document.createElement('div'); d.id = 'fuelm'; d.className = 'mon'; document.body.append(d); d.addEventListener('click', e => { if (e.target === d || e.target.closest('.mx')) d.hidden = true; }); addEventListener('keydown', e => { if (e.key === 'Escape') d.hidden = true; }); }
    const row = (x, t, no, k = '') => { const v = num(x); return v == null ? '' : `<div class="fg ${k}"><span>${t}<b>${v}%</b></span><i class="${no ? 'na' : v < LOW ? 'low' : ''}"><u style="width:${no ? 0 : v}%"></u></i>${x.reset ? `<small${v < LOW ? ' class="lo"' : ''}>${esc(at(x.reset).replace(/ 오전 12시$/, ''))}에 ${t === '이달 예산' ? '새로 시작' : '다시 참'}</small>` : ''}</div>`; };
    const note = u => u.note ? `<div class="fg note" data-textfit="off">${u.note.split(/(?<=[.다]) (?=지금)/).sort((a, b) => /^지금/.test(b) - /^지금/.test(a)).map(x => /^지금/.test(x) ? `<b>${esc(x)}</b>` : `<small>${esc(x)}</small>`).join('')}</div>` : off(u) ? '<div class="fg note">지금은 쓸 수 없습니다</div>' : '';
    const gr = usable(C.usage).find(u => u.who === 'gem'), rk = u => u.who === 'gemchat' && gr ? rank(gr) + .1 : rank(u), U = [...usable(C.usage)].sort((a, b) => rk(a) - rk(b));   // 네온의 두 자리는 붙여 놓는다
    d.innerHTML = `<div class="mcard2 fuelc${C.credits ? ' two' : ''}" role="dialog" aria-modal="true" aria-labelledby="fuelh"><div class="mhead"><div class="mht"><h2 id="fuelh">AI별 남은 사용량</h2><p class="msub" data-textfit="off">${C.example ? '모두 예시 숫자입니다. ' : ''}가장 적게 남은 한도 순서입니다</p></div><button type="button" class="mx">닫기</button></div><ul>${U.map(u => `<li>${face(u)}<p><b>${esc(name(u))}</b><small>${esc(u.how || '')}${u.at ? `<br> ${esc(at(u.at))}${u.old ? '<br> 마지막 값' : ''}` : ''}</small></p>${note(u)}${off(u) && num(min(u)) === 0 ? '' : row(u.h5, '5시간', off(u), 'l') + row(u.day, '오늘', off(u), u.h5 ? '' : 'l') + row(u.wk, '이번 주', off(u)) + row(u.mo, '이달 예산', off(u))}</li>`).join('')}${C.credits ? `<li class="fwal">${wallet(C.credits)}</li>` : ''}</ul><p class="dn" hidden>아래로 더 보기</p></div>`;
    d.hidden = false; d.querySelector('.mx').focus();
    WRends(d, 'li:not(.fwal), .fcr');
  }
  /* 자세히 보기의 아래 묶음. 크레딧마다 한 줄: 남은 돈과 받은 돈, 사라지는 날, 못 쓰면 이유 */
  function wallet(cr) { if (!cr?.items?.length) return ''; const I = [...cr.items].sort((a, b) => (a.left == null) - (b.left == null) || (a.expires || '9').localeCompare(b.expires || '9'));
    return `<h3 class="fch">API 크레딧<small>${cr.old ? '마지막 값, ' : ''}${esc(at(cr.at))} 계산</small></h3>${I.map(x => { const p = x.left != null && x.given > 0 ? Math.max(0, Math.min(100, x.left / x.given * 100)) : null, n = days(x.expires), end = x.left === 0 || n == null ? '' : n < 0 ? '사라짐' : `${n > 90 ? x.expires.slice(0, 4) + '년 ' : ''}${gone(x.expires)}에 사라짐${n <= 30 ? `, ${n ? n + '일 남음' : '오늘'}` : ''}`;
      return `<div class="fcr${x.usable && n != null && n >= 0 && n <= SOON && x.left > 0 ? ' due' : ''}${x.usable ? '' : ' off'}">${coins}<p><b>${esc(x.name)}</b><small>${x.usable ? '지금 쓸 수 있음' : esc((x.note || '지금은 쓸 수 없음').split(' — ')[0] + (x.resets ? `, ${gone(x.resets)}에 다시 쓸 수 있음` : /키/.test(x.note || '') ? '' : ', 언제 풀리는지 모름'))}</small></p><div><span><b>${x.left == null ? '남은 돈 모름' : money(x.left, x.cur)}</b>${x.given > 0 ? `<small>${x.left == null ? '받은 크레딧 ' + money(x.given, x.cur) : money(x.given, x.cur) + ' 가운데'}</small>` : ''}</span>${p == null ? '' : `<i><u style="width:${p}%"></u></i>`}${end ? `<small class="end">${end}</small>` : ''}</div></div>`; }).join('')}`; }
  document.addEventListener('click', e => { if (e.target.closest('#fuel,#lowp')) open(); });
  return { strip, fit };
})();
