/* 상황실 지도의 둘째 장, 금융 노선도. 자료는 state.map(core/workroom/map_state.py가 서버 작업표에서 만든다). 하늘과 산과 들은 작업실 것을 그대로 쓴다. */
window.WRRail = (() => {
  const $ = s => document.querySelector(s), esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const AT4 = { data: [25, 22], view: [75, 22], news: [25, 76], acct: [75, 76] }, FIVE = [[50, 45.5], [20, 15], [80, 15], [20, 76], [80, 76], [50, 76]], SIX = [[50, 41], ...FIVE.slice(1)];
  let AT = AT4;   // 정거장이 다섯부터는 첫째(재료)가 가운데, 나머지 네 앱이 네 모서리(왼쪽 위, 오른쪽 위, 왼쪽 아래, 오른쪽 아래), 여섯째는 가운데 아래
  const W = { run: '도는 중', rest: '대기', late: '늦음', bad: '고장', off: '쉼' };
  let M = null, on = false, sig = '';
  const kst = o => iso => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', ...o }).format(new Date(iso));
  const day = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(x);
  function when(iso, short) { if (!iso) return ''; const d = new Date(iso), n = Math.round((Date.parse(day(d)) - Date.parse(day(Date.now()))) / 864e5), [h, m] = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(d).split(':').map(Number);
    const dd = { '-1': '어제', 0: '오늘', 1: '내일', 2: '모레' }[n] || kst({ month: 'long', day: 'numeric' })(iso);
    if (short) return `${n ? dd + ' ' : ''}${h}:${String(m).padStart(2, '0')}`;   // 휴대폰 이름표: 7:49, 내일 7:49
    return `${dd} ${h < 12 ? '오전' : '오후'} ${h % 12 || 12}시${m ? ` ${m}분` : ''}`; }
  const stateOf = s => { const A = s.apps.map(a => a.s), live = A.filter(x => x !== 'off'); return A.includes('bad') ? 'bad' : A.includes('late') ? 'late' : A.includes('run') ? 'run' : live.length ? 'rest' : 'off'; };
  const soon = s => s.apps.filter(a => Date.parse(a.next) > Date.now()).sort((a, b) => Date.parse(a.next) - Date.parse(b.next))[0];
  const say = s => s.apps.length && s.apps.every(a => a.s === 'off') && s.apps.find(a => a.say)?.say || '';   // 쉼 대신 할 말(예: 아직 만들지 않음)
  const part = s => ['bad', 'late'].includes(stateOf(s)) && s.apps.some(a => a.s !== 'off' && a.s !== stateOf(s));   // 여러 재료 가운데 몇만 고장이거나 늦음
  function line(s, short) {
    const st = stateOf(s), one = s.apps.length === 1, L = s.apps.filter(a => a.s === st).map(a => a.name), n = soon(s), ing = s.ing || (s.id === 'data' ? '받는 중' : '도는 중'), at = x => when(x, short).replace(/^오늘 /, '');
    if (st === 'off') return say(s);   // 쉼은 이름 옆 표시 하나로 충분하다
    if (st === 'run') return one || s.id !== 'data' ? ing : `${L.join(', ')} ${ing}`;
    if (short && !one && (st === 'bad' || st === 'late')) { const T = s.apps.filter(a => a.s === 'bad' || a.s === 'late'); return `${L[0]} ${W[st]}${T.length > 1 ? ` 외 ${T.length - 1}` : ''}`; }
    if (st === 'bad' || st === 'late') return !one ? [st, st === 'bad' ? 'late' : ''].map(k => [k, s.apps.filter(a => a.s === k).map(a => a.name)]).filter(x => x[1].length).map(([k, v]) => `${v[0]}${v.length > 1 ? ` 외 ${v.length - 1}곳` : ''} ${W[k]}`).join(', ') : s.apps[0].last ? `마지막 ${at(s.apps[0].last)}` : '';
    return n ? `${at(n.next)} 시작` : '';
  }
  function draw() {
    const box = $('#rail'); if (!box || !M) return;
    const bw = box.clientWidth, bh = box.clientHeight, k = JSON.stringify(M) + bw + ',' + bh + day(Date.now()) + Math.floor(Date.now() / 6e4) + (document.querySelector('#map')?.dataset.season || '') + Math.round(($('#ground')?.getBoundingClientRect().top || 0) - $('#mapbox').getBoundingClientRect().top); if (k === sig) return;
    const five = M.stops.length > 4; AT = five ? Object.fromEntries(M.stops.map((s, i) => [s.id, (M.stops.length > 5 ? SIX : FIVE)[i]])) : AT4; box.classList.toggle('five', five); box.classList.toggle('six', M.stops.length > 5);
    const by = Object.fromEntries(M.stops.map(s => [s.id, s])), way = (a, b) => { const A = stateOf(by[a]), B = stateOf(by[b]), sent = M.links.find(l => l[0] === a && l[1] === b)?.[2], c = A === 'off' || B === 'off' ? 'no' : sent || (A === 'bad' || A === 'late' ? A : 'on'); return c === 'on' && by[a].apps.some(x => x.s === 'run') && B === 'run' ? 'on go' : c; };   // 노선도 앱(/map/)과 같은 뜻: 실선은 이어진 길, 점선은 쉬거나 아직 없는 길, 굵은 빨간 줄은 고장으로 막힌 길, 검은 테두리의 노란 줄은 늦은 길. links의 셋째 값(on, late, bad, no)이 있으면 그것을 따른다. 초록은 양쪽이 모두 도는 중이라 지금 흐르는 길
    const KEY = { go: '흐르는 중', on: '이어짐', late: '늦음', bad: '고장', no: '쉼·만들기 전' }, has = M.links.map(([a, b]) => way(a, b).split(' ').pop());
    const hit = id => stateOf(by[id]) !== 'off' && M.links.some(([a, b]) => b === id && way(a, b) === 'bad');   // 고장 난 길이 닿는 앱
    const tight = innerWidth <= 640 || $('#mapbox').clientHeight <= 720;   // 좁거나 낮은 지도: 이름표가 길을 덮지 않게 짧은 글
    const G = $('#ground'); sig = G ? k : '';
    if (G && innerWidth > 640) { const m = $('#mapbox').getBoundingClientRect(), y = G.getBoundingClientRect().top - m.top; if (y > 0 && y < m.height * .5) box.style.top = y + 'px'; }   // 작업실과 같은 지평선에서 들이 시작한다
    box.innerHTML = `<span class="fen" style="background-image:${G ? getComputedStyle(G).backgroundImage.replace(/"/g, "'") : 'none'}"></span><svg viewBox="0 0 100 100" preserveAspectRatio="none">${M.links.map(([a, b]) => { const [x, y] = AT[a], [X, Y] = AT[b]; return `<path class="bed${way(a, b) === 'no' ? ' cut' : ''}" d="M${x} ${y}L${X} ${Y}"/>${way(a, b) === 'late' ? `<path class="edge" d="M${x} ${y}L${X} ${Y}"/>` : ''}<path class="${way(a, b)}" d="M${x} ${y}L${X} ${Y}"/>`; }).join('')}</svg>`
      + M.links.map(([a, b, , both]) => { const [x, y] = AT[a], [X, Y] = AT[b]; return `<i class="way ${way(a, b)}${both ? ' both' : ''}" style="left:${(x + X) / 2}%;top:${(y + Y) / 2}%;rotate:${Math.round(Math.atan2((Y - y) * bh, (X - x) * bw) * 180 / Math.PI)}deg"></i>`; }).join('')
      + M.stops.map(s => { const st = stateOf(s), [x, y] = AT[s.id], h = hit(s.id), ln = h && (tight || st === 'bad' || st === 'late') ? '' : line(s, tight); return `<button type="button" class="stn s-${st}${h ? ' hit' : ''}" data-stop="${esc(s.id)}" style="left:${x}%;top:${y}%"><span class="pic" style="background-image:url(img/top/${esc(s.pic)}.webp?v=3)"></span><span class="nm">${esc(s.name)}${say(s) ? '' : `<em>${part(s) ? '일부 ' : ''}${W[st]}</em>`}</span>${ln || h ? `<span class="ln">${h ? `<b>영향 받음</b>${ln ? ', ' : ''}` : ''}${esc(ln)}</span>` : ''}</button>`; }).join('')
      + `<p class="wkey" data-textfit="off" aria-label="길의 뜻">${Object.keys(KEY).filter(k => has.includes(k)).map(k => `<span><i class="${k}"></i>${KEY[k]}</span>`).join('')}</p>`;
    const dead = !M.live || (!window.WR_FIXED && Date.now() - Date.parse(M.built) > 90 * 6e4);   // 자료가 한 시간 반 넘게 안 오면 브라우저가 스스로 멈춤을 알린다
    $('#stale').className = dead ? 'dead' : ''; $('#stale').innerHTML = `${dead ? '<b>갱신 멈춤</b>' : ''}${M.map_last ? `${when(M.map_last, innerWidth <= 640)} ${dead ? '상태' : '갱신'}` : ''}`;
  }
  function open(id) {
    const s = M.stops.find(x => x.id === id); if (!s) return; const act = s.apps.filter(a => a.s !== 'off'), off = s.apps.filter(a => a.s === 'off'), row = a => `<li class="${a.s}"><i class="${a.s}"></i><b>${esc(a.name)}</b><em>${W[a.s]}</em><span>${a.last ? `마지막 ${when(a.last).replace(/^오늘 /, '')}` : '기록 없음'}</span><span>${Date.parse(a.next) > Date.now() ? `다음 ${when(a.next).replace(/^오늘 /, '')}` : ''}</span></li>`; let d = $('#stopm');
    if (!d) { d = document.createElement('div'); d.id = 'stopm'; d.className = 'mon'; document.body.append(d); d.addEventListener('click', e => { if (e.target === d || e.target.closest('.mx')) d.hidden = true; }); addEventListener('keydown', e => { if (e.key === 'Escape') d.hidden = true; }); }
    d.innerHTML = `<div class="mcard2 stopc" role="dialog" aria-modal="true" aria-labelledby="stoph"><div class="mhead"><div class="monpic" style="background-image:url(img/top/${esc(s.pic)}.webp?v=3)"></div><div class="mht"><h2 id="stoph">${esc(s.name)}</h2><p class="msub">${M.links.some(l => l[1] === id && l[2] === 'bad') ? '영향 받음, ' : ''}${esc(line(s) || W[stateOf(s)])}</p></div>${s.url ? `<a class="go" href="${esc(s.url)}">앱 열기</a>` : ''}<button type="button" class="mx">닫기</button></div>
      ${act.length ? `<ul>${act.map(row).join('')}</ul><p class="dn" hidden>아래로 더 보기</p>` : ''}${off.length && !say(s) ? `<details${act.length ? '' : ' open'}><summary>쉬는 앱 ${off.length}개</summary><p>${off.map(a => esc(a.name) + (a.say ? ` (${esc(a.say)})` : '')).join(', ')}</p></details>` : ''}</div>`;
    d.hidden = false; d.querySelector('.mx').focus();
    const ul = d.querySelector('ul'), dn = d.querySelector('.dn');   // 긴 목록은 줄이 온전히 끝나는 높이에서 멈추고, 아래에 더 있음을 알린다
    if (ul && ul.scrollHeight > ul.clientHeight + 2) {
      dn.hidden = false; const top = ul.getBoundingClientRect().top, room = ul.clientHeight, ends = [...ul.children].map(x => x.getBoundingClientRect().bottom - top).filter(y => y <= room + 1);
      if (ends.length) ul.style.height = Math.floor(ends.pop()) + 'px';
      ul.onscroll = () => { dn.style.visibility = ul.scrollTop + ul.clientHeight >= ul.scrollHeight - 4 ? 'hidden' : ''; };
    }
  }
  function show(v) { on = v; document.body.classList.toggle('rail', v); document.querySelectorAll('#seg button').forEach(b => b.setAttribute('aria-pressed', (b.dataset.v === 'rail') === v)); if (v) draw(); }
  function set(m) { if (m) { M = m; if (on) draw(); } }
  document.addEventListener('DOMContentLoaded', () => {
    const box = $('#mapbox');
    box.insertAdjacentHTML('beforeend', '<div id="rail" aria-label="금융 노선도"></div><p id="stale" role="status"></p><div id="seg" role="group" aria-label="지도 고르기"><button type="button" data-v="home" aria-pressed="true">상황실</button><button type="button" data-v="rail" aria-pressed="false">금융 노선도</button></div>');
    $('#seg').addEventListener('click', e => { const b = e.target.closest('button'); if (b) show(b.dataset.v === 'rail'); });
    $('#rail').addEventListener('click', e => { const b = e.target.closest('[data-stop]'); if (b) open(b.dataset.stop); });
    setInterval(() => { if (on) draw(); }, 500);
    if (/[?&#]rail/.test(location.href)) show(true);
  });
  return { set, show };
})();
