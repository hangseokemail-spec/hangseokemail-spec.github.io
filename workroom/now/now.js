/* 지금 하는 일(2026-12-28 석스님 "하는 일을 실시간으로 알 수 있는 모니터링 도구"). 자료는 GET /api/workroom/board 한 곳(core/workroom/board.py).
   20초마다 새로 읽고, 나이는 화면이 매번 다시 센다. 연결이 끊기면 '확인됨'이 저절로 '모름'으로 바뀐다. 남이 쓴 글은 모두 textContent로만 넣는다. */
(() => {
  const $ = id => document.getElementById(id);
  const EVERY = 20000, LIVE = 10, RECENT = 30;
  let D = null, gap = 0, okAt = 0, asking = null, note = null, last = '', sent = '';
  const open = new Set(), shown = {};

  const el = (tag, cls, ...kids) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    for (const k of kids) if (k || k === 0) e.append(k);
    return e;
  };
  const now = () => Date.now() + gap;
  const age = at => Math.max(0, (now() - Date.parse(at)) / 60000);
  const kst = at => { const d = new Date(Date.parse(at) + 9 * 3600e3); return { md: `${d.getUTCMonth() + 1}/${d.getUTCDate()}`, hm: d.toISOString().slice(11, 16), day: d.toISOString().slice(0, 10) }; };
  const today = () => kst(new Date(now()).toISOString()).day;
  const clock = at => { const k = kst(at); return k.day === today() ? k.hm : `${k.md} ${k.hm}`; };
  const ago = at => { const m = Math.floor(age(at)); return m < 1 ? '방금' : m < 60 ? `${m}분 전` : m < 1440 ? `${Math.floor(m / 60)}시간 전` : `${Math.floor(m / 1440)}일 전`; };
  const tie = t => t.split(', ').map(x => x.replace(/ /g, '\u00a0').replace('(', '\u2060(')).join(', ');   // 앱 이름 하나가 두 줄로 갈라지지 않게
  const md = at => { const d = new Date(Date.parse(at) + 9 * 36e5); return `${d.getUTCMonth() + 1}/${d.getUTCDate()}`; };
  const due = n => { const k = kst(n.at), d = Math.round((Date.parse(k.day) - Date.parse(today())) / 86400e3);
    return (d === 0 ? '오늘' : d === 1 ? '내일' : k.md) + (n.day ? '' : ' ' + k.hm); };
  const dot = (...a) => a.filter(Boolean).join(' · ');
  const meta = (s, ...rest) => { const p = el('p', 'meta'); [s && el('span', 's', s), ...rest.map(t => t && el('span', '', t))].filter(Boolean).forEach((x, i) => p.append(i ? ' ' : '', x)); return p; };

  /* 목록 하나: 처음엔 n줄, 나머지는 눌러서 */
  function list(id, rows, n, make, empty, foot, hid) {
    const box = $(id), all = open.has(id), few = rows.length <= n + 1, out = (all || few ? rows : rows.slice(0, n)).map(make);
    if (!rows.length) out.push(el('p', 'none', empty));
    if (!few) {   // 하나만 숨기느라 단추를 두지는 않는다

      const b = el('button', 'more', all ? '접기 ▴' : `${rows.length - n}개 더 보기${hid ? hid(rows.slice(n)) : ''} ▾`);
      b.type = 'button'; b.dataset.f = 'more'; b.setAttribute('aria-expanded', all);
      b.onclick = () => { all ? open.delete(id) : open.add(id); draw(); };
      out.push(b);
    }
    if (foot) out.push(el('p', 'row meta', foot));
    const key = out.map(x => x.outerHTML).join('');   // 바뀐 것이 없으면 그대로 둔다. 읽거나 누르는 사이에 화면이 흔들리지 않게
    if (shown[id] !== key) {
      const f = box.contains(document.activeElement) && document.activeElement.dataset.f;
      shown[id] = key; box.replaceChildren(...out);
      if (f) { const b = [...box.querySelectorAll('[data-f]')].find(x => x.dataset.f === f); if (b) b.focus(); }
    }
    box.parentElement.classList.toggle('has', rows.length > 0);
  }

  function needRow(n) {
    const r = el('div', 'row', el('p', '', el('b', '', n.title)), n.why && el('p', '', n.why), el('div', 'from', meta(n.kind === 'ask' ? '' : '마치면 채팅에 알려 주세요', n.who, n.project, ago(n.since)), n.link && Object.assign(el('a', 'open', '물은 곳 열기'), { href: n.link })));
    if (n.kind !== 'ask') return r;
    /* 보기는 고른 뒤에도 제자리에 두고, 보내기 단추는 처음부터 아래 한자리에 둔다. 두 번 눌러 그대로 보내지는 일을 막으려고 고른 뒤 0.6초는 잠근다 */
    const mine = asking && asking.id === n.id ? asking : null, o = el('div', 'opts');
    for (const x of n.options) {
      const b = el('button', mine && mine.k === x.k ? 'pick' : '', x.t, x.rec && el('span', 'rec', '추천'));
      b.type = 'button'; b.dataset.f = n.id + x.k; b.setAttribute('aria-pressed', !!mine && mine.k === x.k); b.disabled = !!(mine && mine.busy);
      b.onclick = () => { if (mine && mine.k === x.k) return; asking = { id: n.id, k: x.k, t: x.t, wait: true }; note = null; draw();
        const me = asking; setTimeout(() => { me.wait = false; draw(); }, 600); };
      o.append(b);
    }
    const go = el('button', 'main', !mine ? '위에서 하나를 골라 주세요' : mine.busy ? '보내는 중' : mine.again ? '다시 보내기' : '고른 답 보내기');
    go.type = 'button'; go.dataset.f = n.id + 'go'; go.disabled = !mine || mine.wait || mine.busy; go.onclick = () => send(n);
    o.append(go);
    if (note && note.id === n.id) o.append(el('p', 'fail', note.t));
    r.append(o);
    return r;
  }

  async function send(n) {
    const pick = asking; pick.busy = true; draw();
    try {
      const r = await fetch('/api/workroom/answer', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id: n.id, choice: pick.k }) });
      const j = await r.json().catch(() => ({}));
      if (!r.ok || !j.ok) throw new Error(j.error || '');
      D.need = D.need.filter(x => x.id !== n.id); asking = note = null; sent = `답을 보냈습니다: ${pick.t}`;
      setTimeout(() => { sent = ''; draw(); }, 8000);
      await pull();
    } catch (e) {
pick.busy = false; pick.again = true; note = { id: n.id, t: !(e instanceof TypeError) && e.message || '답을 보내지 못했습니다. 다시 보내 주세요.' }; draw();   // 고른 답은 그대로 둔다. 연결 오류의 영어 문구는 띄우지 않는다
    }
  }

  const doState = d => { const m = age(d.seen); return m <= LIVE ? ['live', '하고 있음'] : m <= RECENT ? ['recent', '최근 보고'] : ['unknown', '지금 하는지 모름']; };
  const APP = { on: '켜짐', part: '일부만 켜짐', off: '멈춤', unknown: '모름' };
  const back = a => a.back ? (Date.parse(a.back) < now() ? '켤 때가 지남' : `${kst(a.back).md}에 켬`) : a.later || '';

  const rank = a => a.state === 'on' ? 0 : a.back ? Date.parse(a.back) : 9e15;

  function draw() {
    if (!D) return;
    const q = D.need.filter(n => n.kind === 'ask').length, self = D.need.length - q, next = D.next.filter(n => Date.parse(n.at) > now()), B = !!$('line');
    const say = [q && `답하실 질문 ${q}건`, self && `직접 하실 일 ${self}건`, D.stuck.length && `막힌 일 ${D.stuck.length}건`].filter(Boolean).join(', ') || '지금 하실 일도 막힌 일도 없습니다';
    const tail = next.length ? `다음 일정은 ${due(next[0])}입니다.` : '';
    const line = `${say}. ${tail}`.replace(/ (?=일 |일은|\d+건|하실|질문|일정은|내일입)/g, '\u00a0');   // 뜻 한 덩이가 두 줄로 갈라지지 않게
    if (line !== last) $('say').textContent = last = line;
    list('need', D.need, 3, needRow, '답하실 질문도 직접 하실 일도 없습니다.');
    $('sent').textContent = sent;
    list('stuck', D.stuck, 4, s => el('div', 'row', el('p', '', el('b', '', s.title)), meta('', s.why, s.who && `알린 쪽 ${s.who}`, s.project, s.since && ago(s.since))), '막혔다고 알린 일이 없습니다.');
    document.querySelector('main').classList.toggle('calm', !q);   // 고를 것이 없으면 위 세 칸을 나란히 줄이고 아래 목록을 늘린다
    list('next', B ? next.slice(0, 1) : next, 3, n => el('div', 'row', B ? el('p', 'date', due(n), /^\d/.test(due(n)) ? null : el('span', 'day', md(n.at))) : null, el('p', '', !B && el('span', 'when', due(n) + ' '), n.title),
      n.of ? meta('', n.off ? '그날 자동 작업을 켤 예정' : '자동 작업은 이미 켜 둠') : null), '정해 둔 일정이 없습니다.');
    const work = [...D.doing, ...D.given.map(g => ({ ...g, given: 1 }))];
    const lost = work.filter(d => d.given || doState(d)[0] === 'unknown').length;
    $('h-need').textContent = self && !q ? '직접 하실 일' : '석스님이 하실 일';
    $('unsure').textContent = lost ? `전체 ${work.length}건 중 ${lost}건은 상태 확인 안 됨` : '';
    list('doing', work, B && q ? 3 : 7, d => { const [c, t] = d.given ? ['unknown', '맡김, 시작은 확인 안 됨'] : doState(d);
      return el('div', 'row ' + c, el('p', '', d.task), meta(t, d.who, d.project, d.given ? `${ago(d.seen)} 맡김` : `${d.proof} ${ago(d.seen)}`)); }, '최근 두 시간 안에 보고나 커밋을 남긴 일이 없습니다.', D.lost && `두 시간 넘게 소식이 없어 뺀 일 ${D.lost}건`,
      rest => { const u = rest.filter(d => d.given || doState(d)[0] === 'unknown').length; return u ? ` (상태 확인 안 된 일 ${u}건)` : ''; });
    const idle = B && !q && !work.length;   // 하는 일이 없으면 그 칸을 한 줄로 줄이고 끝난 일을 넓게 편다
    document.querySelector('main').classList.toggle('idle', idle);
    list('done', D.done, B && q ? 3 : idle ? 9 : 7, d => el('div', 'row', el('p', '', d.task), meta('', d.result, d.who, d.project, ago(d.seen))), '최근 사흘 안에 끝났다고 알린 일이 없습니다.');
    /* 앱은 상태와 켤 때가 같은 것끼리 한 줄로. 켜진 것이 먼저, 그다음 켤 날 차례 */
    const G = new Map(), nm = as => tie(as.map(a => a.name).join(', '));
    for (const a of D.apps) { const k = a.state === 'on' ? APP.on : dot(APP[a.state], back(a)); G.has(k) ? G.get(k).push(a) : G.set(k, [a]); }
    const sets = [...G].sort((x, y) => rank(x[1][0]) - rank(y[1][0]));
    if (!B) list('apps', sets, 6, ([k, as]) => el('div', 'row ' + as[0].state, meta(k, as[0].state === 'on' && as[0].ran && `마지막 실행 ${clock(as[0].ran)}`), el('p', '', nm(as))), '금융 앱 목록을 읽지 못했습니다.');
    else {
      /* 일정 노선: 날짜마다 역 하나. 가장 가까운 것은 위 '다음 마감'에 있으니 그다음부터 */
      const stops = new Map(), st = [];
      for (const n of next.slice(1)) { const d = kst(n.at).day; if (!stops.has(d)) stops.set(d, []); stops.get(d).push(n); }
      for (const ns of stops.values()) {
        const li = el('li', '', el('p', 'date', due({ ...ns[0], day: true })));
        for (const n of ns) { const [head, names] = n.title.split(/:\s(.+)/); li.append(el('p', '', !n.day && el('b', '', kst(n.at).hm + ' '), head)); if (names || n.of) li.append(el('p', 'names', names ? tie(names) : `자동 작업은 ${n.off ? '그때 켤 예정' : '이미 켜 둠'}`)); }
        st.push(li);
      }
      const k = st.map(x => x.outerHTML).join('');
      if (shown.line !== k) { shown.line = k; $('line').replaceChildren(...st); }
      const on = D.apps.filter(a => a.state === 'on'), onDay = a => a.state === 'off' && a.back && Date.parse(a.back) > now(), later = D.apps.filter(onDay), rest = sets.filter(([, as]) => as[0].state !== 'on' && !onDay(as[0]));
      const sum = ['on', 'part', 'off', 'unknown'].map(s => [s, D.apps.filter(a => a.state === s).length]).filter(x => x[1]).flatMap(([s, n], i) => [i ? ', ' : '', el(s === 'on' ? 'i' : 'span', '', `${APP[s]} ${n}`)]);
      $('on').replaceChildren(el('b', '', ...sum), ...[on.length && `켜진 것은 ${nm(on)}${on[0].ran ? `, 마지막 실행 ${clock(on[0].ran)}` : ''}`, later.length && `멈춘 앱 ${later.length}개는 위 날짜에 켤 예정`].filter(Boolean).map(t => el('span', '', t)));
      $('undated').replaceChildren(...rest.map(([k, as]) => el('span', '', el('b', '', k), el('span', '', nm(as)))));
      $('line').style.setProperty('--n', st.length || 1); $('undated').style.setProperty('--n', rest.length || 1);
    }
    const w = D.watch.map(x => { const m = x.at ? age(x.at) : 0, late = x.state !== 'off' && x.at && m > x.limit;
      return el('span', late ? 'late' : '', `${x.name} ${x.state === 'off' ? '꺼 둠' : x.at ? clock(x.at) : '모름'}${late ? ' 늦음' : ''}`); });
    $('watch').replaceChildren(el('span', '', `${clock(D.at)}에 읽음`), ...w, ...D.bad.map(b => el('span', 'late', `${b} 읽지 못함`)));
    const cut = (Date.now() - okAt) / 60000 > 1.2, src = D.watch.find(x => x.name === '허브 사본' && x.at && age(x.at) > x.limit);
    $('stale').hidden = !cut && !src;
    $('stale').textContent = cut ? `연결이 끊겨 ${clock(D.at)}에 멈춘 화면입니다. 이어지면 저절로 바뀝니다.` : src ? `서버가 ${clock(src.at)} 뒤로 새 기록을 받지 못했습니다. 하는 중과 금융 앱 칸은 그때 기준입니다.` : '';
  }

  async function pull() {
    let r;
    try { r = await fetch('/api/workroom/board', { credentials: 'same-origin', cache: 'no-store' }); } catch { return fail(); }
    if (r.status === 401 || r.status === 403) { $('app').hidden = true; $('lock').hidden = false; return; }
    const j = r.ok ? await r.json().catch(() => null) : null;
    if (!j || !j.at) return fail();
    D = j; okAt = Date.now(); gap = Date.parse(j.at) - okAt;
    if (Math.abs(gap) < 30000) gap = 0;   // 서버가 10초 묶어 둔 값이라 작은 차이는 시계 차이가 아니다
    $('lock').hidden = true; $('app').hidden = false; draw();
  }
  function fail() {
    if (D) return draw();
    $('app').hidden = false; $('say').textContent = '현황을 읽지 못했습니다.';
    $('stale').hidden = false; $('stale').textContent = '서버가 답하지 않습니다. 20초마다 다시 읽습니다.';
  }

  $('lock').addEventListener('submit', async e => {
    e.preventDefault();
    const pw = $('pw').value; if (!pw) return;
    $('lockmsg').textContent = '확인 중';
    try {
      const r = await fetch('/api/radar/login', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ pw }) });
      const j = await r.json().catch(() => ({}));
      if (r.ok && j.ok) { $('pw').value = $('lockmsg').textContent = ''; pull(); } else $('lockmsg').textContent = j.error || '비밀번호가 다릅니다.';
    } catch { $('lockmsg').textContent = '서버에 연결하지 못했습니다.'; }
  });
  setInterval(() => { if (!document.hidden && !(asking && asking.busy)) pull(); }, EVERY);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) pull(); });
  pull();
})();
