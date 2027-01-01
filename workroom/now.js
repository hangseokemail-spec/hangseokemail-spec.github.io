/* 상황실의 두 판: 「석스님이 하실 일」과 「하는 일」(1/1 석스님 "정확한것들 위주로 남기고 없앨것 없애자").
   둘 다 서버의 한 줄기(core/workroom/now.py → /api/workroom/tick)에서만 그린다. 사람이나 AI가 손으로 적는 칸은 없다. wr.js renderCards가 부른다.
   줄의 자리를 지키며 달라진 판만 다시 그려, 3초마다 새로 받아도 밀어 둔 자리와 누르던 단추가 그대로다. */
window.WRNow = (() => {
  const PART = [['work', '하는 중'], ['ask', '석스님 답을 기다림'], ['line', '서버 차례를 기다림'], ['quiet', '멈춰 있음'], ['done', '방금 끝남']];
  const ago = iso => { const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 6e4)); return !iso ? '' : m < 1 ? '방금' : m < 60 ? m + '분 전' : m < 1440 ? Math.floor(m / 60) + '시간 전' : Math.floor(m / 1440) + '일 전'; };
  let open = false;   // 휴대폰에서 하실 일을 펼쳤나
  const same = {};
  const put = (id, html) => { if (same[id] === html) return; same[id] = html; const e = document.querySelector(id), y = e.querySelector('.nl')?.scrollTop || 0; e.innerHTML = html; const L = e.querySelector('.nl'); if (L) L.scrollTop = y; edge(); };
  const edge = () => document.querySelectorAll('.nl').forEach(L => L.classList.toggle('more', L.scrollTop + L.clientHeight < L.scrollHeight - 6));   // 아래에 더 있으면 끝을 흐리게
  document.addEventListener('scroll', edge, true); addEventListener('resize', edge);
  function render({ todo, asks, work, bad, lost, name, all, av, esc, dur }) {
    const face = id => { const c = all.find(c => c.m.id === id); return c ? av(c.m, 'mav') : '<span class="mav" aria-hidden="true"></span>'; };
    const n = asks.length + todo.length;
    const ask = a => `<button type="button" class="nr nt" data-ask="${esc(a.id)}">${face(a.who)}<p><b>${esc(a.q)}</b><small>누르면 바로 고르기</small></p><i class="go" aria-hidden="true">›</i></button>`;
    const td = x => { const t = x.url ? 'a' : 'div';
      return `<div class="nr nt"><button type="button" class="mok" data-todone="${esc(x.id)}" aria-label="${esc(x.t)}, 했음으로 표시"></button><${t} class="ntx"${x.url ? ` href="${esc(x.url)}" target="_blank" rel="noopener"` : ''}><p><b>${esc(x.t)}</b>${x.where && !x.url ? `<small>${esc(x.where)}</small>` : ''}</p>${x.url ? '<i class="go" aria-hidden="true">›</i>' : ''}</${t}></div>`; };
    put('#colL', `<section class="mc mdo${n ? ' on' : ''}${open ? ' open' : ''}"><h3>석스님이 하실 일${n > 1 ? `<button type="button" class="nmore" aria-expanded="${open}">${open ? '접기' : `${n - 1}가지 더 보기`}</button>` : ''}${n ? `<em>${n}</em>` : ''}</h3>${n ? `<div class="nl">${asks.map(ask).join('')}${todo.map(td).join('')}</div>` : '<p class="no">지금은 없습니다</p>'}</section>`);
    if (lost) return put('#work', '<section class="mc mgoing cutoff"><h3>하는 일</h3><p class="no">지금 도는 일을 받지 못하고 있습니다. 받는 대로 나옵니다</p></section>');
    const gone = work.filter(r => r.st === 'lost'), run = work.filter(r => r.st === 'work').length, B = bad.length + gone.length;
    const row = (r, tail) => `<div class="nr st-${r.st}" data-id="${esc(r.id)}" data-who="${esc(r.who)}" role="button" tabindex="0">${face(r.who)}<p><b>${esc(r.t)}${r.more ? ` ${r.more}가지` : ''}</b><small>${esc([name(r), r.where, tail].filter(Boolean).join(', '))}</small></p></div>`;
    const stop = bad.map(x => `<div class="nr st-bad">${face(x.who)}<p><b>${esc(x.t)}</b><small>${esc([x.why, ago(x.since)].filter(Boolean).join(', '))}</small></p></div>`).join('') + gone.map(r => row(r, `소식 끊김, ${ago(r.since)}`)).join('');
    const pack = L => { const M = new Map(); for (const r of L) { const k = /^이름을 아직 모르는 일$/.test(r.t) ? r.who + r.st : r.id; const o = M.get(k); o ? o.more = (o.more || 1) + 1 : M.set(k, { ...r }); } return [...M.values()]; };
    const tail = { work: r => dur(r.since), ask: r => ago(r.since), line: r => dur(r.since), quiet: r => `${ago(r.since)} 멈춤`, done: r => ago(r.since) };
    put('#work', `<section class="mc mgoing"><h3>하는 일<em>${run}</em></h3><div class="nl">`
      + (B ? `<h4 class="hb">막힌 것 ${B}</h4>${stop}` : '')
      + PART.map(([k, t]) => { const L = work.filter(r => r.st === k); return L.length ? `${k === 'work' ? '' : `<h4>${t} ${L.length}</h4>`}${pack(L).map(r => row(r, tail[k](r))).join('')}` : k === 'work' ? '<p class="no">지금 하는 일이 없습니다</p>' : ''; }).join('') + '</div></section>');
  }
  document.querySelector('#colL').addEventListener('click', e => { const b = e.target.closest('.nmore'); if (!b) return; open = !open; const s = b.closest('.mdo'), k = s.querySelectorAll('.nr').length - 1; s.classList.toggle('open', open); b.textContent = open ? '접기' : `${k}가지 더 보기`; b.setAttribute('aria-expanded', open); delete same['#colL']; });
  return { render };
})();
