B.start(() => { const { D, esc, ago, dot } = B, n = D.need[B.cur], rest = D.need.map((x, i) => [x, i]).filter(([, i]) => i !== B.cur), R = document.documentElement.classList;
  R.toggle('free', !D.need.length);
  const sure = B.work.filter(w => w.st === 'live' || w.st === 'recent'), dim = B.work.filter(w => !sure.includes(w)), room = Math.max(1, 6 - dim.slice(0, 2).length);
  const row = (c, num, name, body) => `<section class="r ${c}"><div><p class="big">${num}</p><h2>${name}</h2></div>${body}</section>`;
  const li = a => `<ul class="li">${a.map(([t, m, c]) => `<li class="${c || ''}"><span>${esc(t)}</span>${m ? `<span class="meta">${m}</span>` : ''}</li>`).join('')}</ul>`;
  const more = (k, s) => k > 0 ? [[`${s} ${k}건 더`, '', 'sep']] : [];
  const g = [['on', '켜짐' + (B.on[0] && B.ran(B.on[0]) ? ', ' + B.ran(B.on[0]) : ''), B.on], ['part', '일부만 켜짐', B.part], ['unknown', '켜졌는지 모름', B.unk]].filter(x => x[2].length).map(([c, t, a]) => [c, t, a.map(x => x.name)]);
  const by = {}; B.dated.forEach(a => { const d = B.date(a.back); (by[`${d.m}/${d.d}에 켬`] ||= []).push(a.name); }); g.push(...Object.entries({ ...by, ...B.later }).map(([t, a]) => ['off', t, a]));
  const calm = !D.need.length;
  /* 하실 일이 많을수록 색면이 넓다. 없으면 접히고, 비운 자리에 다음 일정과 끝난 일을 펼친다 */
  document.documentElement.style.setProperty('--w', calm ? '25fr' : ['50fr', '57fr', '60fr'][Math.min(D.need.length, 3) - 1]);
  document.documentElement.style.setProperty('--v', calm ? '75fr' : ['50fr', '43fr', '40fr'][Math.min(D.need.length, 3) - 1]);
  const days = `<ul class="wide" style="--n:${Math.max(1, B.next.slice(0, 4).length)}">${B.next.slice(0, 4).map(x => `<li><p class="w">${x.w}요일${x.day ? '' : ' ' + x.hm}</p><p class="big">${x.m}/${x.d}</p><b>${esc(x.head)}</b><p>${esc(x.list.join(', ') || x.auto)}</p></li>`).join('')}</ul>`;
  return `<section class="you"><div class="plane p0">${n ? `<p class="big">${D.need.length}<small>석스님이 <br>하실 일</small></p>${B.sent()}<h1 class="${B.size(n.title)}">${esc(n.title)}</h1>${n.why ? `<p class="why">${esc(n.why)}</p>` : ''}<p class="meta">${dot(n.who, n.project, ago(n.since), n.kind === 'ask' ? '' : '마치면 채팅에 알려 주세요')}</p>${B.ask(n)}`
    : `<p class="big">0<small>석스님이 <br>하실 일</small></p>${B.sent()}<h1>하실 일이 없습니다</h1><p class="why">${D.stuck.length ? '' : '막힌 일도 없습니다.'}</p>`}</div>
    ${rest.map(([x, i], k) => `<button type="button" class="plane p${Math.min(k + 1, 4)}" data-go="${i}"><b>${esc(x.title)}</b><span class="meta">${dot(x.who, x.project, ago(x.since), x.kind === 'ask' ? '눌러서 답하기' : '마치면 채팅에 알려 주세요')}</span></button>`).join('')}</section>
  <div class="rows">${calm ? days : ''}${D.stuck.length ? row('stuck' + (D.stuck.length > 1 ? ' many' : ''), D.stuck.length, '막힌 것', li(D.stuck.slice(0, 3).map(s => [s.title, dot(s.why || s.who, ago(s.since))]))) : ''}
  ${B.work.length ? row('', sure.length, '하는 중', li([...sure.slice(0, room).map(w => [w.task, `${esc(w.who)} ${ago(w.seen)}`]), ...more(sure.length - room, '하는 중'), ...(dim.length ? [[`지금 하는지 확인 안 됨 ${dim.length}건`, '', 'sep']] : []), ...dim.slice(0, 2).map(w => [w.task, `${esc(w.who)} ${ago(w.seen)}`, w.st])])) : row('', D.done.length, '최근<br>끝난 일', li([...D.done.slice(0, 6).map(d => [d.task, dot(d.who, ago(d.seen))]), ...more(D.done.length - 6, '끝난 일')]))}
  ${calm ? '' : row('', B.next.length, '다음<br>일정', li(B.next.slice(0, 4).map(x => [x.head, `${x.m}/${x.d} ${x.w}${x.day ? '' : ' ' + x.hm}`])))}
  ${row('', B.on.length, '켜진<br>금융 앱', `<ul class="lamps">${g.map(([c, t, a]) => `<li><div class="o ${c}">${a.map(() => '<i></i>').join('')}<span>${esc(t)}</span></div><p>${esc(a.join(', '))}</p></li>`).join('')}</ul>`)}</div>`; });
