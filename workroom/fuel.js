/* AI별 남은 사용량. 자료는 state.usage: [{who, name?, h5:{left,reset}, day:{left,reset}(하루 한도), wk:{left,reset}, mo:{left,reset}, usable?, note?, at, how:'공식'|'계산값', old?}], left는 남은 %(0~100). mo는 우리가 정한 이달 예산이고 충전 잔액이 아니다. usable이 false면(또는 note가 있고 0%이면) 지금 못 쓰는 것이라 건전지를 비우고, 자세히 보기에서 예산과 note를 따로 보인다. old는 이번에 못 재어 마지막 값을 보인다는 뜻. 평소에는 아래 줄에 작게, 20% 밑으로 내려간 AI만 이름과 함께 나온다. */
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
  const name = u => u.name || (u.who === 'gemchat' ? '제미나이 채팅' : u.who === 'gem' && duo(C.usage) ? '안티그래비티' : C.NM(u.who));
  const HAND = new Set(['muse', 'pickle', 'grok', 'gemchat']);   // 저절로 재지 못해 사람이 화면을 보고 적는 값. 숫자 뒤에 언제 확인한 값인지 적고, 30분이 지나면 회색으로 둔다
  const past = iso => { const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 6e4)); return m < 1 ? '방금' : m < 60 ? `${m}분 전` : m < 1440 ? `${Math.floor(m / 60)}시간 전` : `${Math.floor(m / 1440)}일 전`; };
  const short = iso => { const f = o => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', ...o }).format(new Date(iso)); return Date.parse(iso) - Date.now() < 9 * 36e5 ? f({ hour: '2-digit', minute: '2-digit', hour12: false }) : at(iso).trim(); };
  const stale = u => u.old || HAND.has(u.who) && Date.now() - Date.parse(u.at) > 30 * 6e4;   // 컴퓨터의 감시기가 30분마다 재므로 그보다 묵은 값은 지금 값이 아니다. 저절로 재는 AI는 서버가 붙이는 old(210분)를 따른다
  const when = u => u.at && (HAND.has(u.who) || u.old) ? `<small>(${past(u.at)} 확인)</small>` : '';
  const told = (v, u) => `<span class="fubox told${stale(u) ? ' old' : ''}"><span>${cell(v)}<em class="funum">${v}%</em></span>${when(u)}</span>`;
  const pair = ({ g, k, go }) => { const a = num(min(g)), b = k ? num(min(k)) : null, st = C.all.find(c => c.m.id === 'gem')?.st || {}, last = k?.at ? `(${at(k.at).trim()}에 잰 값)` : '';
    const here = go || st.via === 'chat' ? 'k' : 'g', on = st.state === 'work' ? '<i class="now">일하는 중</i>' : go ? '<i class="now rest">이어 감</i>' : '';
    const slot = (who, t, v, tail, old) => `<span class="slot${old ? ' old' : ''}"><b>${t}${here === who ? on : ''}</b>${v == null ? '' : `<span>${cell(v)}${tail}</span>`}</span>`;
    return `<span class="fu duo${go ? ' go' : ''}" title="네온: 안티그래비티 ${a}% 남음${k ? `, 제미나이 채팅 ${b}% 남음${last}` : ''}">${face(g)}${slot('g', a ? '안티그래비티' : '안티그래비티<em>다 씀</em>', a, `<em class="funum">${a}%</em>${a ? '' : `<small>${esc(short(min(g).reset))}에 다시 참</small>`}`)}${slot('k', '제미나이 채팅', b, k ? `<em class="funum">${b}%</em>${when(k)}` : '', k && stale(k))}</span>`; };
  function strip(ctx) {
    C = ctx = { ...ctx, usage: two(ctx.usage) }; const U = usable(ctx.usage); if (!U.length) return '';
    const D = duo(ctx.usage), hold = u => D && (u === D.g || u === D.k) && (D.go || !isLow(D.g) && !isLow(D.k));   // 한 얼굴에 묶어 보이는 둘
    const W = U.filter(u => isLow(u) && !(D?.go && u === D.g)).sort((a, b) => rank(a) - rank(b))[0]; let k = document.querySelector('#lowp');   // 휴대폰과 세로: 아래 줄이 멀어 지도 오른쪽 위에도 가장 적게 남은 하나를 둔다
    if (!k) { k = document.createElement('button'); k.type = 'button'; k.id = 'lowp'; document.querySelector('#mapbox')?.append(k); }
    k.hidden = !W; k.textContent = W ? `${name(W)} ${num(min(W)) ? num(min(W)) + '% 남음' : '다 씀'}${ctx.example ? ' (예시)' : ''}` : '';
    return `<button type="button" id="fuel" aria-label="AI별 남은 사용량 자세히 보기"><b>남은 사용량</b>${ctx.example ? '<small>예시</small>' : ''}${D && hold(D.g) ? pair(D) : ''}${U.filter(u => !hold(u)).sort((a, b) => rank(a) - rank(b)).map(u => { const m = min(u), v = num(m), low = isLow(u); return `<span class="fu${low ? ' low' : ''}${off(u) ? ' no' : ''}" title="${esc(name(u))} ${off(u) ? esc(u.note || '지금은 쓸 수 없습니다') : v + '% 남음'}">${face(u)}${low ? `<b>${esc(name(u))} ${v ? v + '%' : '다 씀'}</b><em>${esc(at(m.reset))}에 다시 참</em>` : (HAND.has(u.who) || u.old) && !off(u) ? told(v, u) : `<span class="fubox">${cell(off(u) ? null : v)}<span class="funum">${off(u) ? '못 씀' : v + '%'}</span></span>`}</span>`; }).join('')}</button>`;
  }
  const lowOf = id => { if (id === 'gem' && duo(C?.usage)?.go) return null; const u = usable(C?.usage).find(u => u.who === id); return u && isLow(u) ? num(min(u)) : null; };
  function open() {
    let d = document.querySelector('#fuelm'); if (!d) { d = document.createElement('div'); d.id = 'fuelm'; d.className = 'mon'; document.body.append(d); d.addEventListener('click', e => { if (e.target === d || e.target.closest('.mx')) d.hidden = true; }); addEventListener('keydown', e => { if (e.key === 'Escape') d.hidden = true; }); }
    const row = (x, t, no, k = '') => { const v = num(x); return v == null ? '' : `<div class="fg ${k}"><span>${t}<b>${v}%</b></span><i class="${no ? 'na' : v < LOW ? 'low' : ''}"><u style="width:${no ? 0 : v}%"></u></i>${x.reset ? `<small${v < LOW ? ' class="lo"' : ''}>${esc(at(x.reset).replace(/ 오전 12시$/, ''))}에 ${t === '이달 예산' ? '새로 시작' : '다시 참'}</small>` : ''}</div>`; };
    const note = u => u.note ? `<div class="fg note" data-textfit="off">${u.note.split(/(?<=[.다]) (?=지금)/).sort((a, b) => /^지금/.test(b) - /^지금/.test(a)).map(x => /^지금/.test(x) ? `<b>${esc(x)}</b>` : `<small>${esc(x)}</small>`).join('')}</div>` : off(u) ? '<div class="fg note">지금은 쓸 수 없습니다</div>' : '';
    const gr = usable(C.usage).find(u => u.who === 'gem'), rk = u => u.who === 'gemchat' && gr ? rank(gr) + .1 : rank(u), U = [...usable(C.usage)].sort((a, b) => rk(a) - rk(b));   // 네온의 두 자리는 붙여 놓는다
    d.innerHTML = `<div class="mcard2 fuelc" role="dialog" aria-modal="true" aria-labelledby="fuelh"><div class="mhead"><div class="mht"><h2 id="fuelh">AI별 남은 사용량</h2><p class="msub" data-textfit="off">${C.example ? '모두 예시 숫자입니다. ' : ''}가장 적게 남은 한도 순서입니다</p></div><button type="button" class="mx">닫기</button></div><ul>${U.map(u => `<li>${face(u)}<p><b>${esc(name(u))}</b><small>${esc(u.how || '')}${u.at ? `<br> ${esc(at(u.at))}${u.old ? '<br> 마지막 값' : ''}` : ''}</small></p>${note(u)}${off(u) && num(min(u)) === 0 ? '' : row(u.h5, '5시간', off(u), 'l') + row(u.day, '오늘', off(u), u.h5 ? '' : 'l') + row(u.wk, '이번 주', off(u)) + row(u.mo, '이달 예산', off(u))}</li>`).join('')}</ul></div>`;
    d.hidden = false; d.querySelector('.mx').focus();
  }
  document.addEventListener('click', e => { if (e.target.closest('#fuel,#lowp')) open(); });
  return { strip, lowOf };
})();
