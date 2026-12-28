/* 작업실 지도의 둘째 장, 금융 노선도. 자료는 state.map(없으면 map.json). 하늘과 산과 들은 작업실 것을 그대로 쓴다. */
window.WRRail = (() => {
  const $ = s => document.querySelector(s), esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const AT = { data: [25, 22], view: [75, 22], news: [25, 76], acct: [75, 76] };
  const W = { run: '도는 중', rest: '쉬는 중', late: '늦음', bad: '고장', off: '멈춤' };
  let M = null, on = false, sig = '';
  const kst = o => iso => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', ...o }).format(new Date(iso));
  const day = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(x);
  function when(iso) { if (!iso) return ''; const d = new Date(iso), n = Math.round((Date.parse(day(d)) - Date.parse(day(Date.now()))) / 864e5), [h, m] = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(d).split(':').map(Number);
    return `${{ '-1': '어제', 0: '오늘', 1: '내일', 2: '모레' }[n] || kst({ month: 'long', day: 'numeric' })(iso)} ${h < 12 ? '오전' : '오후'} ${h % 12 || 12}시${m ? ` ${m}분` : ''}`; }
  const stateOf = s => { const A = s.apps.map(a => a.s), live = A.filter(x => x !== 'off'); return A.includes('bad') ? 'bad' : A.includes('late') ? 'late' : A.includes('run') ? 'run' : live.length ? 'rest' : 'off'; };
  const soon = s => s.apps.filter(a => a.next).sort((a, b) => Date.parse(a.next) - Date.parse(b.next))[0];
  function line(s) {
    const st = stateOf(s), L = s.apps.filter(a => a.s === st).map(a => a.name), n = soon(s);
    if (st === 'off') return '모두 멈춤';
    if (st === 'bad' || st === 'late') return `${L.join(', ')} ${W[st]}`;
    if (st === 'run') return `${L.join(', ')} 받는 중`;
    return n ? `${when(n.next)} 시작` : '쉬는 중';
  }
  function draw() {
    const box = $('#rail'); if (!box || !M) return;
    const k = JSON.stringify(M) + day(Date.now()); if (k === sig) return; sig = k;
    const by = Object.fromEntries(M.stops.map(s => [s.id, s])), live = s => !['off'].includes(stateOf(s));
    box.innerHTML = `<svg viewBox="0 0 100 100" preserveAspectRatio="none">${M.links.map(([a, b]) => { const [x, y] = AT[a], [X, Y] = AT[b]; return `<path class="bed" d="M${x} ${y}L${X} ${Y}"/><path class="${live(by[b]) ? 'go' : 'no'}" d="M${x} ${y}L${X} ${Y}"/>`; }).join('')}</svg>`
      + M.links.filter(([, b]) => live(by[b])).map(([a, b]) => `<span class="rw" style="--x:${AT[a][0]}%;--y:${AT[a][1]}%;--X:${AT[b][0]}%;--Y:${AT[b][1]}%"></span>`).join('')
      + M.stops.map(s => { const st = stateOf(s), [x, y] = AT[s.id]; return `<button type="button" class="stn s-${st}" data-stop="${esc(s.id)}" style="left:${x}%;top:${y}%"><span class="pic" style="background-image:url(img/top/${esc(s.pic)}.webp?v=3)"></span><span class="nm">${esc(s.name)}<em>${W[st]}</em></span><span class="ap">${s.apps.map(a => `<i class="${a.s}"></i>`).join('')}</span><span class="ln">${esc(line(s))}</span></button>`; }).join('');
    $('#stale').innerHTML = M.live ? '' : `<b>노선도가 멈춰 있습니다</b>${M.map_last ? `마지막 갱신 ${when(M.map_last)}` : ''}`;
  }
  function open(id) {
    const s = M.stops.find(x => x.id === id); if (!s) return; let d = $('#stopm');
    if (!d) { d = document.createElement('div'); d.id = 'stopm'; d.className = 'mon'; document.body.append(d); d.addEventListener('click', e => { if (e.target === d || e.target.closest('.mx')) d.hidden = true; }); addEventListener('keydown', e => { if (e.key === 'Escape') d.hidden = true; }); }
    d.innerHTML = `<div class="mcard2 stopc" role="dialog" aria-modal="true" aria-labelledby="stoph"><div class="mhead"><div class="monpic" style="background-image:url(img/top/${esc(s.pic)}.webp?v=3)"></div><div class="mht"><h2 id="stoph">${esc(s.name)}</h2><p class="msub">${esc(line(s))}</p></div><button type="button" class="mx">닫기</button></div>
      <ul>${s.apps.map(a => `<li class="${a.s}"><i class="${a.s}"></i><b>${esc(a.name)}</b><em>${W[a.s]}</em><span>${a.last ? `마지막 ${when(a.last)}` : '기록 없음'}</span><span>${a.next ? `다음 ${when(a.next)}` : a.s === 'off' ? '예약 꺼 둠' : ''}</span></li>`).join('')}</ul></div>`;
    d.hidden = false; d.querySelector('.mx').focus();
  }
  function show(v) { on = v; document.body.classList.toggle('rail', v); document.querySelectorAll('#seg button').forEach(b => b.setAttribute('aria-pressed', (b.dataset.v === 'rail') === v)); if (v) draw(); }
  function set(m) { if (m) { M = m; if (on) draw(); } }
  document.addEventListener('DOMContentLoaded', () => {
    const box = $('#mapbox');
    box.insertAdjacentHTML('beforeend', '<div id="rail" aria-label="금융 노선도"></div><p id="stale" role="status"></p><div id="seg" role="group" aria-label="지도 고르기"><button type="button" data-v="home" aria-pressed="true">작업실</button><button type="button" data-v="rail" aria-pressed="false">금융 노선도</button></div>');
    $('#seg').addEventListener('click', e => { const b = e.target.closest('button'); if (b) show(b.dataset.v === 'rail'); });
    $('#rail').addEventListener('click', e => { const b = e.target.closest('[data-stop]'); if (b) open(b.dataset.stop); });
    fetch('map.json').then(r => r.ok ? r.json() : null).then(m => { if (!M) set(m); }).catch(() => {});
    if (/[?&#]rail/.test(location.href)) show(true);
  });
  return { set, show };
})();
