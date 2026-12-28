B.art = 'duo';
B.start(() => { document.documentElement.classList.toggle('rest', !B.D.need.length && !B.D.stuck.length); const { D, esc, ago, dot, spr } = B, n = D.need[B.cur], rest = D.need.map((x, i) => [x, i]).filter(([, i]) => i !== B.cur);
  const poses = { live: 'work', recent: 'work', unknown: 'stand', given: 'take' };
  /* 같은 AI의 일은 한 캐릭터 아래에 모은다. 한 일을 하나씩 세되 같은 얼굴이 되풀이되지 않게 */
  const group = (rows, key) => { const m = new Map(); rows.forEach(r => { const k = r.who + key(r); m.has(k) ? m.get(k).push(r) : m.set(k, [r]); }); return [...m.values()]; };
  const one = (g, act, cls, say) => `<li class="${cls}">${spr(g[0].who, act)}<div><p class="who">${esc(g[0].who || '서버')}</p>${g.slice(0, 2).map(w => `<b>${esc(w.title || w.task)}</b><p><em>${esc(say(w))}</em> ${dot(w.why, ago(w.seen || w.since))}</p>`).join('')}${g.length > 2 ? `<p>그 밖에 ${g.length - 2}건</p>` : ''}</div></li>`;
  let crew = [...group(D.stuck, () => '').map(g => one(g, 'fret', 'stuck', () => '막힘')), ...group(B.work, w => poses[w.st]).map(g => one(g, poses[g[0].st], g[0].st, w => w.say))];
  if (!crew.length) crew = group(D.done, () => '').slice(0, 5).map(g => one(g, 'joy', 'done', () => '끝남'));
  const over = crew.length - 7; crew = crew.slice(0, 7);
  const nx = B.next.slice(0, 4);
  return `<section class="stage"><div class="in"><div>${B.sent()}${n ? `<h1 class="${B.size(n.title)}">${esc(n.title)}</h1><p class="why">${esc(n.why || '')} <span>${dot(n.who, n.project, ago(n.since), n.kind === 'ask' ? '' : '마치면 채팅에 알려 주세요')}</span></p>${B.ask(n)}` : `<h1>석스님이 하실 일은 <br>지금 없습니다</h1><p class="why">${D.stuck.length ? '' : '막힌 일도 없습니다.'}</p>`}
    ${rest.length ? `<ul class="more">${rest.map(([x, i]) => `<li><button type="button" data-go="${i}"><b>${esc(x.title)}</b><span>${dot(x.who, x.project, ago(x.since))}</span></button></li>`).join('')}</ul>` : ''}</div></div></section>
  <ul class="crew" style="--n:${crew.length}">${crew.join('')}</ul>${over > 0 ? `<p class="over">이 밖에 ${over}곳의 소식이 더 있습니다.</p>` : ''}
  <section class="foot" style="--n:${nx.length}"><h2 class="lab">다음 <br>일정</h2>${nx.map(x => `<div><h2>${x.w}요일${x.day ? '' : ' ' + x.hm}</h2><p class="d">${x.m}/${x.d}</p><b>${esc(x.head)}</b>${x.list.length ? `<p>${esc(x.list.join(', '))}</p>` : `<p>${esc(x.auto)}</p>`}</div>`).join('')}
  <div><h2>금융 앱</h2><p class="d">${B.on.length}<small>개 켜짐, ${B.off.length}개 멈춤</small></p><b>켜짐: ${esc(B.on.map(a => a.name).join(', ') || '없음')}${B.on[0] && B.ran(B.on[0]) ? ', ' + B.ran(B.on[0]) : ''}</b>${Object.entries(B.later).map(([k, v]) => `<p>${esc(v.join(', '))}: ${esc(k)}</p>`).join('')}</div></section>`; });
