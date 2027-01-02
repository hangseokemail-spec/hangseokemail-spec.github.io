/* 상황실의 두 판: 「석스님이 하실 일」과 「하는 일」(1/1 석스님 "정확한것들 위주로 남기고 없앨것 없애자").
   둘 다 서버의 한 줄기(core/workroom/now.py → /api/workroom/tick)에서만 그린다. 사람이나 AI가 손으로 적는 칸은 없다. wr.js renderCards가 부른다.
   줄의 자리를 지키며 달라진 판만 다시 그려, 3초마다 새로 받아도 밀어 둔 자리와 누르던 단추가 그대로다. */
window.WRNow = (() => {
  const PART = [['work', '하는 중'], ['ask', '석스님 답을 기다림'], ['line', '서버 차례를 기다림'], ['soon', '방금까지 일함'], ['quiet', '멈춤, 올릴 것이 남음'], ['done', '방금 끝남'], ['unk', '']];
  const ago = iso => { const m = Math.max(0, Math.round((Date.now() - Date.parse(iso)) / 6e4)); return !iso ? '' : m < 1 ? '방금' : m < 60 ? m + '분 전' : m < 1440 ? Math.floor(m / 60) + '시간 전' : Math.floor(m / 1440) + '일 전'; };
  let open = false, old = false, unk = false, last = null;   // 휴대폰에서 하실 일을 펼쳤나, 오래 멈춘 일을 펼쳤나
  const DOWN = new Map();   // 방금 내린 멈춘 일. 서버가 받아 줄에서 뺄 때까지 먼저 숨긴다
  const same = {};
  const put = (id, html) => { if (same[id] === html) return; same[id] = html; const e = document.querySelector(id), y = e.querySelector('.nl')?.scrollTop || 0; e.innerHTML = html; const L = e.querySelector('.nl'); if (L) { L.scrollTop = y; size.observe(L); for (const r of L.children) size.observe(r); } edge(); };
  const edge = () => document.querySelectorAll('.nl').forEach(L => L.classList.toggle('more', L.scrollTop + L.clientHeight < L.scrollHeight - 6));   // 아래에 더 있으면 끝을 흐리게
  const size = new ResizeObserver(() => requestAnimationFrame(edge));   // 글꼴이 늦게 오거나 펼칠 때도 다시 잰다
  document.addEventListener('scroll', edge, true); addEventListener('resize', edge);
  function render(ctx) {
    last = ctx; let { todo, asks, work, bad, lost, name, all, av, esc, dur } = ctx;
    work = work.filter(r => !(/quiet|unk/.test(r.st) && DOWN.get(r.id) === r.since));
    const face = id => { const c = all.find(c => c.m.id === id); return c ? av(c.m, 'mav') : '<span class="mav" aria-hidden="true"></span>'; };
    const n = asks.length + todo.length;
    const ask = a => `<button type="button" class="nr nt" data-ask="${esc(a.id)}">${face(a.who)}<p><b>${esc(a.q)}</b><small>누르면 바로 고르기</small></p><i class="go" aria-hidden="true">›</i></button>`;
    const td = x => { const t = x.url ? 'a' : 'div', [, head, tail] = x.t.match(/^(.+?)\s*\(([^()]+)\)$/) || [0, x.t, ''], sub = tail || (x.url ? '' : x.where || '');   // 끝의 괄호(언제까지)는 작은 글씨로 내려 제목을 짧게
      return `<div class="nr nt"><button type="button" class="mok" data-todone="${esc(x.id)}" aria-label="${esc(x.t)}, 했음으로 표시"></button><${t} class="ntx"${x.url ? ` href="${esc(x.url)}" target="_blank" rel="noopener"` : ''}><p><b>${esc(head)}</b>${sub ? `<small>${esc(sub)}</small>` : ''}</p>${x.url ? '<i class="go" aria-hidden="true">›</i>' : ''}</${t}></div>`; };
    put('#colL', `<section class="mc mdo${n ? ' on' : ''}${open ? ' open' : ''}"><h3>석스님이 하실 일${n > 1 ? `<button type="button" class="nmore" aria-expanded="${open}">${open ? '접기' : `${n - 1}가지 더 보기`}</button>` : ''}${n ? `<em>${n}</em>` : ''}</h3>${n ? `<div class="nl">${asks.map(ask).join('')}${todo.map(td).join('')}</div>` : '<p class="no">지금은 없습니다</p>'}</section>`);
    if (lost) return put('#work', '<section class="mc mgoing cutoff"><h3>하는 일</h3><p class="no">지금 도는 일을 받지 못하고 있습니다. 받는 대로 나옵니다</p></section>');
    const gone = work.filter(r => r.st === 'lost'), run = work.filter(r => r.st === 'work').length, rest = work.filter(r => r.st === 'quiet').length, B = bad.length + gone.length;
    const row = (r, tail) => `<div class="nr st-${r.st}" data-id="${esc(r.id)}" data-who="${esc(r.who)}" role="button" tabindex="0">${face(r.who)}<p><b>${esc(r.t)}${r.more ? ` ${r.more}가지` : ''}</b><small>${esc([name(r), r.where === '스레드' ? '' : r.where, tail].filter(Boolean).join(', '))}${r.st === 'work' ? live(r) : ''}</small></p>${/quiet|unk/.test(r.st) && r.where === '스레드' ? `<button type="button" class="nd" data-down="${esc(r.id)}" aria-label="${esc(r.t)}, 목록에서 내리기">내리기</button>` : ''}</div>`;
    const live = r => { const m = (Date.now() - Date.parse(r.seen)) / 6e4; return !r.seen ? '' : m < 3 ? ', <i class="on">방금도 일함</i>' : `, ${ago(r.seen)}까지 일함`; };   // 마지막으로 일한 자국
    const stop = bad.map(x => `<div class="nr st-bad"><i class="ex" aria-hidden="true">!</i><p><b>${esc(x.t)}</b><small>${esc([x.why, ago(x.since)].filter(Boolean).join(', '))}</small></p></div>`).join('') + gone.map(r => row(r, `소식 끊김, ${ago(r.since)}`)).join('');
    const pack = L => { const M = new Map(); for (const r of L) { const k = /^이름을 아직 모르는 일$/.test(r.t) ? r.who + r.st : r.id; const o = M.get(k); o ? o.more = (o.more || 1) + 1 : M.set(k, { ...r }); } return [...M.values()]; };
    const tail = { work: r => dur(r.since), ask: r => ago(r.since), line: r => dur(r.since), soon: r => `${ago(r.since)}까지 일함`, quiet: r => `${ago(r.since)} 멈춤`, done: r => ago(r.since), unk: r => `${ago(r.since)}까지 일함` };
    put('#work', `<section class="mc mgoing"><h3>하는 일</h3><div class="cnt"><p class="c-ok"><b>${run}</b>하는 중</p><p class="c-rest${rest ? '' : ' zero'}"><b>${rest}</b>멈춤</p><p class="c-bad${B ? '' : ' zero'}"><b>${B}</b>막힘</p></div><div class="nl">`
      + stop
      + PART.map(([k, t]) => { if (k === 'unk') { const U = work.filter(r => r.st === k); return U.length ? `<button type="button" class="nold nunk" aria-expanded="${unk}">${unk ? '접기' : `멈췄는데 끝났는지 모르는 일 ${U.length}가지 보기`}</button>${unk ? pack(U).map(r => row(r, tail[k](r))).join('') : ''}` : ''; } const A = work.filter(r => r.st === k), O = A.filter(r => r.old), L = old ? A : A.filter(r => !r.old); return A.length ? `${k === 'work' ? '' : `<h4 class="h-${k}">${t} ${A.length}</h4>`}${pack(L).map(r => row(r, tail[k](r))).join('')}${O.length ? `<button type="button" class="nold" aria-expanded="${old}">${old ? '오래된 것 접기' : `세 시간 넘게 멈춘 일 ${O.length}가지 보기`}</button>` : ''}` : k === 'work' ? '<p class="no">지금 하는 일이 없습니다</p>' : ''; }).join('') + '</div></section>');
  }
  document.querySelector('#colL').addEventListener('click', e => { const b = e.target.closest('.nmore'); if (!b) return; open = !open; const s = b.closest('.mdo'), k = s.querySelectorAll('.nr').length - 1; s.classList.toggle('open', open); b.textContent = open ? '접기' : `${k}가지 더 보기`; b.setAttribute('aria-expanded', open); delete same['#colL']; });
  document.querySelector('#work').addEventListener('click', e => {
    if (e.target.closest('.nunk')) { e.stopImmediatePropagation(); unk = !unk; render(last); return; }
    if (e.target.closest('.nold')) { e.stopImmediatePropagation(); old = !old; render(last); return; }
    const b = e.target.closest('[data-down]'); if (!b) return; e.stopImmediatePropagation();
    const r = last.work.find(x => x.id === b.dataset.down); if (!r) return;
    DOWN.set(r.id, r.since); render(last);
    const back = say => { DOWN.delete(r.id); render(last); if (say) last.toast(say); }, bar = last.undoBar(r.t, '내렸습니다'), t = setTimeout(() => bar.remove(), 6000);
    const sent = last.down(r.id).catch(() => { clearTimeout(t); bar.remove(); back('내리지 못했어요. 다시 눌러 주세요'); });
    bar.querySelector('button').onclick = () => { clearTimeout(t); bar.remove(); back(); sent.then(stamp => stamp === undefined ? 0 : last.down(r.id, stamp)).catch(() => { DOWN.set(r.id, r.since); render(last); last.toast('되돌리지 못했어요. 다시 확인해 주세요'); }); };
  }, true);
  return { render };
})();
