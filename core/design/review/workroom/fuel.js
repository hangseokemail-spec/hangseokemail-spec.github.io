/* AI별 남은 사용량. 자료는 state.usage: [{who, name?, h5:{left,reset}, wk:{left,reset}, mo:{left,reset}, note?, at, how:'공식'|'계산값', old?}], left는 남은 %(0~100). note가 있고 0%이면 다 쓴 것이 아니라 못 쓰는 까닭이라, 경고하지 않고 그 글을 그대로 보인다. old는 이번에 못 재어 마지막 값을 보인다는 뜻. 평소에는 아래 줄에 작게, 20% 밑으로 내려간 AI만 이름과 함께 나온다. */
window.WRFuel = (() => {
  const LOW = 20, esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let C = null;
  const usable = U => (U || []).filter(u => min(u));   // 값이 하나도 없는 AI는 지어내지 않고 넣지 않는다
  const num = x => Number.isFinite(x?.left) ? Math.max(0, Math.min(100, Math.round(x.left))) : null;
  const min = u => { const L = [u.h5, u.wk, u.mo].filter(x => num(x) != null).sort((a, b) => a.left - b.left); return L[0] || null; };   // 둘 중 먼저 바닥날 쪽
  const off = u => !!u.note && num(min(u)) === 0, rank = u => off(u) ? 101 : num(min(u)), isLow = u => !off(u) && num(min(u)) < LOW;
  const at = iso => { const d = new Date(iso), k = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(x), n = Math.round((Date.parse(k(d)) - Date.parse(k(Date.now()))) / 864e5), [h, m] = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(d).split(':').map(Number);
    return `${n === 0 || Date.parse(iso) - Date.now() < 9 * 36e5 && Date.parse(iso) > Date.now() ? '' : n === 1 ? '내일 ' : new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'long', day: 'numeric' }).format(d) + ' '}${h < 12 ? '오전' : '오후'} ${h % 12 || 12}시${m && Math.abs(n) < 2 ? ` ${m}분` : ''}`; };
  const cell = v => `<i class="fc${v == null ? ' na' : v < LOW ? ' low' : ''}"><u style="width:${v ?? 0}%"></u></i>`;
  const face = u => { const c = C.all.find(c => c.m.id === u.who); return c ? C.av(c.m, 'mav s') : '<span class="mav s fsv" aria-hidden="true"></span>'; };
  const name = u => u.name || C.NM(u.who);
  function strip(ctx) {
    C = ctx; const U = usable(ctx.usage); if (!U.length) return '';
    const W = U.filter(isLow).sort((a, b) => rank(a) - rank(b))[0]; let k = document.querySelector('#lowp');   // 휴대폰과 세로: 아래 줄이 멀어 지도 오른쪽 위에도 가장 적게 남은 하나를 둔다
    if (!k) { k = document.createElement('button'); k.type = 'button'; k.id = 'lowp'; document.querySelector('#mapbox')?.append(k); }
    k.hidden = !W; k.textContent = W ? `${name(W)} ${num(min(W)) ? num(min(W)) + '% 남음' : '다 씀'}${ctx.example ? ' (예시)' : ''}` : '';
    return `<button type="button" id="fuel" aria-label="AI별 남은 사용량 자세히 보기"><b>남은 사용량</b>${ctx.example ? '<small>예시</small>' : ''}${[...U].sort((a, b) => rank(a) - rank(b)).map(u => { const m = min(u), v = num(m), low = isLow(u); return `<span class="fu${low ? ' low' : ''}" title="${esc(name(u))} ${off(u) ? esc(u.note) : v + '% 남음'}">${face(u)}${low ? `<b>${esc(name(u))} ${v ? v + '%' : '다 씀'}</b><em>${esc(at(m.reset))}에 다시 참</em>` : cell(off(u) ? null : v)}</span>`; }).join('')}</button>`;
  }
  const lowOf = id => { const u = usable(C?.usage).find(u => u.who === id); return u && isLow(u) ? num(min(u)) : null; };
  function open() {
    let d = document.querySelector('#fuelm'); if (!d) { d = document.createElement('div'); d.id = 'fuelm'; d.className = 'mon'; document.body.append(d); d.addEventListener('click', e => { if (e.target === d || e.target.closest('.mx')) d.hidden = true; }); addEventListener('keydown', e => { if (e.key === 'Escape') d.hidden = true; }); }
    const row = (x, t) => { const v = num(x); return v == null ? '' : `<div class="fg"><span>${t}<b>${v}%</b></span><i class="${v < LOW ? 'low' : ''}"><u style="width:${v}%"></u></i>${x.reset ? `<small${v < LOW ? ' class="lo"' : ''}>${esc(at(x.reset))}에 다시 참</small>` : ''}</div>`; };
    const U = [...usable(C.usage)].sort((a, b) => rank(a) - rank(b));
    d.innerHTML = `<div class="mcard2 fuelc" role="dialog" aria-modal="true" aria-labelledby="fuelh"><div class="mhead"><div class="mht"><h2 id="fuelh">AI별 남은 사용량</h2><p class="msub">${C.example ? '모두 예시 숫자입니다. ' : ''}적게 남은 순서</p></div><button type="button" class="mx">닫기</button></div><ul>${U.map(u => `<li>${face(u)}<p><b>${esc(name(u))}</b><small>${esc(u.how || '')}${u.at ? `<br> ${esc(at(u.at))}${u.old ? ' 마지막 값' : ''}` : ''}</small></p>${off(u) ? `<div class="fg note">${esc(u.note)}</div>` : row(u.h5, '5시간') + row(u.wk, '이번 주') + row(u.mo, '이번 달') + (u.note ? `<div class="fg note">${esc(u.note)}</div>` : '')}</li>`).join('')}</ul></div>`;
    d.hidden = false; d.querySelector('.mx').focus();
  }
  document.addEventListener('click', e => { if (e.target.closest('#fuel,#lowp')) open(); });
  return { strip, lowOf };
})();
