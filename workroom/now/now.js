/* 지금 하는 일(2026-12-28 석스님 "하는 일을 실시간으로 알 수 있는 모니터링 도구"). 자료는 GET /api/workroom/board 한 곳(core/workroom/board.py).
   20초마다 새로 읽고, 나이는 화면이 매번 다시 센다. 연결이 끊기면 '확인됨'이 저절로 '모름'으로 바뀐다. 남이 쓴 글은 모두 textContent로만 넣는다. */
(() => {
  const $ = id => document.getElementById(id);
  const EVERY = 20000, LIVE = 10, RECENT = 30;
  let D = null, gap = 0, okAt = 0, asking = null, note = null, last = '';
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
  const due = n => { const k = kst(n.at), d = Math.round((Date.parse(k.day) - Date.parse(today())) / 86400e3);
    return (d === 0 ? '오늘' : d === 1 ? '내일' : k.md) + (n.day ? '' : ' ' + k.hm); };
  const dot = (...a) => a.filter(Boolean).join(' · ');
  const meta = (s, ...rest) => { const p = el('p', 'meta'); if (s) p.append(el('span', 's', s)); const t = dot(...rest); if (t) p.append((s ? ' · ' : '') + t); return p; };

  /* 목록 하나: 처음엔 n줄, 나머지는 눌러서 */
  function list(id, rows, n, make, empty, foot) {
    const box = $(id), all = open.has(id), out = (all ? rows : rows.slice(0, n)).map(make);
    if (!rows.length) out.push(el('p', 'none', empty));
    if (rows.length > n) {
      const b = el('button', 'more', all ? '접기' : `${rows.length - n}개 더 보기`);
      b.type = 'button'; b.setAttribute('aria-expanded', all);
      b.onclick = () => { all ? open.delete(id) : open.add(id); draw(); };
      out.push(b);
    }
    if (foot) out.push(el('p', 'row meta', foot));
    const key = out.map(x => x.outerHTML).join('');   // 바뀐 것이 없으면 그대로 둔다. 읽거나 누르는 사이에 화면이 흔들리지 않게
    if (shown[id] !== key) { shown[id] = key; box.replaceChildren(...out); }
    box.parentElement.classList.toggle('has', rows.length > 0);
  }

  function needRow(n) {
    const r = el('div', 'row', el('p', '', el('b', '', n.title)), n.why && el('p', '', n.why), meta('', n.who, n.project, ago(n.since)), n.link && el('p', 'meta', Object.assign(el('a', '', '물은 곳 열기'), { href: n.link })));
    if (n.kind !== 'ask') return r;
    const o = el('div', 'opts');
    if (asking && asking.id === n.id) {
      const go = el('button', 'main', asking.busy ? '보내는 중' : '이대로 보내기'), no = el('button', 'quiet', '다시 고르기');
      go.type = no.type = 'button'; go.disabled = no.disabled = !!asking.busy;
      go.onclick = () => send(n); no.onclick = () => { asking = note = null; draw(); };
      o.append(el('p', '', `고르신 답은 「${asking.t}」입니다.`), el('div', 'pair', no, go));
    } else for (const x of n.options) {
      const b = el('button', '', x.t, x.rec && el('span', 'rec', '추천'));
      b.type = 'button'; b.onclick = () => { asking = { id: n.id, k: x.k, t: x.t }; note = null; draw(); };
      o.append(b);
    }
    if (note && note.id === n.id) o.append(el('p', '', note.t));
    r.append(o);
    return r;
  }

  async function send(n) {
    asking.busy = true; draw();
    try {
      const r = await fetch('/api/workroom/answer', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ id: n.id, choice: asking.k }) });
      const j = await r.json().catch(() => ({}));
      if (!r.ok || !j.ok) throw new Error(j.error || '');
      asking = note = null;
      await pull();
    } catch (e) {
      asking = null; note = { id: n.id, t: e.message || '답을 보내지 못했습니다. 다시 골라 주세요.' }; draw();
    }
  }

  const doState = d => { const m = age(d.seen); return m <= LIVE ? ['live', '확인됨'] : m <= RECENT ? ['recent', '조금 전'] : ['unknown', '지금 하는지 모름']; };
  const APP = { on: '켜짐', part: '일부만 켜짐', off: '멈춤', unknown: '모름' };
  const back = a => a.back ? (Date.parse(a.back) < now() ? '켤 때가 지남' : `${kst(a.back).md}에 켬`) : a.later || '';

  const rank = a => a.state === 'on' ? 0 : a.back ? Date.parse(a.back) : 9e15;

  function draw() {
    if (!D) return;
    const live = D.doing.filter(d => doState(d)[0] !== 'unknown').length;
    const say = (D.need.length ? `답하실 것이 ${D.need.length}건 있습니다. ` : '작업실로 온 질문은 없습니다. ') + (D.stuck.length ? `막힌 일은 ${D.stuck.length}건, ` : '막힌 일은 없고, ') + (live ? `지금 ${live}건을 하고 있습니다.` : '하는 중으로 확인된 일은 없습니다.');
    if (say !== last) $('say').textContent = last = say;
    list('need', D.need, 3, needRow, '작업실로 온 질문이 없습니다.', '작업실로 온 질문만 모았습니다. 클로드 채팅에서 물은 것은 채팅에서 답해 주세요.');
    list('stuck', D.stuck, 4, s => el('div', 'row', el('p', '', el('b', '', s.title)), meta('', s.why, s.who, s.project, s.since && ago(s.since))), '막혔다고 알린 일이 없습니다.');
    list('next', D.next.filter(n => Date.parse(n.at) > now()), 3, n => el('div', 'row', el('p', '', el('span', 'when', due(n)), ' ' + n.title), n.of ? meta('', n.off ? (n.off === n.of ? `자동 작업 ${n.of}개를 그때 켤 예정` : `자동 작업 ${n.of}개 가운데 ${n.off}개는 아직 꺼 둠`) : '자동 작업은 이미 켜 둠') : null), '정해 둔 마감이 없습니다.');
    const work = [...D.doing, ...D.given.map(g => ({ ...g, given: 1 }))];
    list('doing', work, 6, d => { const [c, t] = d.given ? ['unknown', '맡김, 시작은 확인 안 됨'] : doState(d);
      return el('div', 'row ' + c, el('p', '', d.task), meta(t, d.who, d.project, `${d.proof} ${ago(d.seen)}`)); }, '최근 두 시간 안에 보고나 커밋을 남긴 일이 없습니다.', D.lost && `두 시간 넘게 소식이 없어 뺀 일 ${D.lost}건`);
    list('done', D.done, 6, d => el('div', 'row', el('p', '', d.task), meta('', d.result, d.who, d.project, ago(d.seen))), '최근 여섯 시간 안에 끝났다고 알린 일이 없습니다.');
    /* 앱은 상태가 같은 것끼리 한 줄로. 켜진 것이 먼저, 그다음 켤 날 차례 */
    const G = new Map();
    for (const a of D.apps) { const k = a.state === 'on' ? APP.on : dot(APP[a.state], back(a)); G.has(k) ? G.get(k).push(a) : G.set(k, [a]); }
    const sets = [...G].sort((x, y) => rank(x[1][0]) - rank(y[1][0]));
    list('apps', sets, 9, ([k, as]) => { const p = el('p');
      as.forEach((a, i) => p.append(i ? ', ' : '', a.url ? Object.assign(el('a', '', a.name), { href: a.url }) : a.name));
      return el('div', 'row ' + as[0].state, meta(k, as[0].state === 'on' && as[0].ran && `마지막 실행 ${clock(as[0].ran)}`), p); }, '금융 앱 목록을 읽지 못했습니다.');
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
