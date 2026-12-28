/* 세 시안이 함께 쓰는 부분. 자료는 GET /api/workroom/board 와 같은 모양(견본은 data.js, 지어낸 내용).
   ?day=busy 바쁜 날, empty 조용한 날, many 할 일이 많은 날. &off=1 연결이 끊긴 때. */
(() => {
  const P = new URLSearchParams(location.search), D = JSON.parse(JSON.stringify(DAYS[P.get('day')] || DAYS.busy)), NOW = Date.parse(D.at);
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const K = at => new Date(Date.parse(at) + 324e5), W = '일월화수목금토';
  const age = at => (NOW - Date.parse(at)) / 6e4;
  const ago = at => { if (!at) return ''; const m = Math.floor(age(at)); return m < 1 ? '방금' : m < 60 ? m + '분\u00a0전' : m < 1440 ? Math.floor(m / 60) + '시간\u00a0전' : Math.floor(m / 1440) + '일\u00a0전'; };
  const date = at => { const d = K(at); return { m: d.getUTCMonth() + 1, d: d.getUTCDate(), w: W[d.getUTCDay()], red: d.getUTCDay() === 0, hm: d.toISOString().slice(11, 16), key: d.toISOString().slice(0, 10) }; };
  const dot = (...a) => a.filter(Boolean).map(esc).join(' · ');
  const CH = { '클로드 A': 'claude_a', '클로드 B': 'claude_b', '듀엣 B': 'duet_b', '아스트라': 'astra', '네온': 'gemini', '뮤즈': 'muse', '피클': 'pickle', '그록': 'grok', '닷': 'dot', '부이': 'vooy', '버드': 'bird' };
  const spr = (who, act, cls = '') => { if (!CH[who]) return `<i class="ch none ${cls}"></i>`; const c = CH[who], [f, i] = { work: ['', 8], sleep: ['', 10], hand: ['', 11], stand: ['', 6], joy: ['-b', 8], fret: ['-b', 11], think: ['-b', 10], take: ['-c', 8] }[act];
    return `<i class="ch ${cls}" role="img" aria-label="${esc(who || '알린 쪽 모름')}" style="background-image:url(${B.art || 'img'}/${c}-${act}.webp)"></i>`; };
  const work = [...D.doing.map(d => ({ ...d, st: age(d.seen) <= 10 ? 'live' : age(d.seen) <= 30 ? 'recent' : 'unknown' })), ...D.given.map(d => ({ ...d, st: 'given' }))]
    .map(d => ({ ...d, say: { live: '하고 있음', recent: '최근 보고', unknown: '지금 하는지 모름', given: '맡김, 시작 확인 안 됨' }[d.st] }));
  const next = D.next.filter(n => Date.parse(n.at) > NOW).map(n => { const [head, rest] = n.title.split(/:\s*/); return { ...n, head, list: rest ? rest.split(/,\s*/) : [], ...date(n.at), auto: n.off ? '그날 자동 작업을 켤 예정' : n.of ? '자동 작업은 이미 켜 둠' : '' }; });
  const on = D.apps.filter(a => a.state === 'on'), part = D.apps.filter(a => a.state === 'part'), unk = D.apps.filter(a => a.state === 'unknown'), off = D.apps.filter(a => a.state === 'off');
  const dated = off.filter(a => a.back), later = {}; off.filter(a => !a.back).forEach(a => (later[a.later || '정한 날 없음'] ||= []).push(a.name));
  const B = { D, NOW, esc, ago, age, date, dot, spr, work, next, on, part, unk, off, dated, later, cur: 0, asks: () => D.need };
  /* 금융 앱: 앱 하나가 동그라미 하나. 이름은 눌러야 펼쳐진다 */
  let open = false;
  B.lamps = () => { const by = {}; B.dated.forEach(a => { const d = date(a.back), k = `${d.m}/${d.d}`; by[k] = (by[k] || 0) + 1; });
    const g = [['on', '켜짐', on], ['part', '일부만 켜짐', part], ['unknown', '켜졌는지 모름', unk]].filter(x => x[2].length), back = Object.entries(by).map(([k, n]) => `${k}에 ${n}개`).join(', ');
    const names = [...g.map(([, t, a]) => [t, a.map(x => x.name)]), ...Object.entries(B.dated.reduce((o, a) => { const d = date(a.back); (o[`${d.m}/${d.d}에 켬`] ||= []).push(a.name); return o; }, {})), ...Object.entries(later)];
    return `<details class="lamp" ${open ? 'open' : ''}><summary><span class="o">${D.apps.map(a => a.state).sort((a, b) => 'on part unknown off'.indexOf(a) - 'on part unknown off'.indexOf(b)).map(s => `<i class="${s}"></i>`).join('')}</span><b>${on.length}개 켜짐, ${off.length}개 멈춤</b>${back ? `<span class="back">${back} 다시 켭니다</span>` : ''}</summary><dl>${names.map(([t, a]) => `<dt>${esc(t)}</dt><dd>${esc(a.join(', '))}</dd>`).join('')}</dl></details>`; };
  B.under = x => x.list.length ? `앱 ${x.list.length}개` : '';
  document.addEventListener('toggle', e => { if (e.target.matches('.lamp')) open = e.target.open; }, true);
  B.ran = a => a.ran ? `마지막 실행 ${date(a.ran).m}/${date(a.ran).d}` : '';
  let pick = null, sent = '';
  /* 고르는 칸. 고른 뒤 0.6초는 보내기를 잠가 두 번 눌러 그대로 나가는 일을 막는다 */
  B.ask = n => { if (!n || n.kind !== 'ask') return ''; const mine = pick && pick.id === n.id ? pick : null;
    return `<div class="opts n${n.options.length}">${n.options.map(o => `<button type="button" data-k="${esc(o.k)}" aria-pressed="${!!mine && mine.k === o.k}"><span>${esc(o.t)}</span>${o.rec ? '<em>추천</em>' : ''}</button>`).join('')}</div><button type="button" class="send" data-send ${!mine || mine.wait ? 'disabled' : ''}>${mine ? '이 답으로 보내기' : '하나를 골라 주세요'}</button>`; };
  B.sent = () => sent ? `<p class="sent" role="status">답을 보냈습니다. ${esc(sent)}</p>` : '';
  B.size = t => t.length > 34 ? 's' : t.length > 22 ? 'm' : 'l';
  B.start = render => { const root = document.getElementById('app'), draw = () => { root.innerHTML = (P.get('off') ? '<p class="cut" role="alert">연결이 끊겼습니다. 21:30까지의 소식입니다.</p>' : '') + render(); document.documentElement.dataset.calm = !D.need.length; };
    root.onclick = e => { const b = e.target.closest('button'); if (!b) return; const n = D.need[B.cur];
      if (b.dataset.k) { const o = n.options.find(x => x.k === b.dataset.k); if (pick && pick.id === n.id && pick.k === o.k) return; const me = pick = { id: n.id, k: o.k, t: o.t, wait: true }; draw(); setTimeout(() => { me.wait = false; if (pick === me) draw(); }, 600); }
      else if ('send' in b.dataset) { sent = pick.t; D.need.splice(B.cur, 1); B.cur = 0; pick = null; draw(); setTimeout(() => { sent = ''; draw(); }, 6000); }
      else if (b.dataset.go) { B.cur = +b.dataset.go; draw(); } };
    draw(); };
  window.B = B;
})();
