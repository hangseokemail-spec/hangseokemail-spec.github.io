// 서버와 이야기하기: 아이디, 기록 올리기, 랭킹. 서버가 없는 곳에서 열면 on이 꺼져 있고 게임은 이름표로 그대로 돌아간다
window.Net = (() => {
  'use strict';
  const rd = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } }, wr = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }, rm = k => { try { localStorage.removeItem(k); } catch (e) {} };
  const slot = u => 'kkook2.u' + u, qk = u => 'kkook.q.' + u, dk = u => 'kkook.d.' + u;
  const N = { on: false, users: [], cur: null, lost: null, quilt: null, news: [], crown: {}, slot, merged: null };
  async function api(method, path, data, wait = 9000) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), wait); let r, j;
    try { r = await fetch('api/' + path + (method === 'GET' && data ? '?' + new URLSearchParams(data) : ''), { method, signal: c.signal, credentials: 'same-origin', cache: 'no-store', headers: method === 'POST' ? { 'content-type': 'application/json' } : {}, body: method === 'POST' ? JSON.stringify(data || {}) : undefined }); j = await r.json(); }
    catch (e) { throw { code: 0, msg: '인터넷이 끊겼어요. 이어지면 다시 해 주세요' }; } finally { clearTimeout(t); }
    if (!r.ok || !j.ok) { if (r.status === 401 && data && data.uid && data.uid === N.cur) N.lost = N.cur; throw { code: r.status, msg: j.msg || '잠깐 문제가 생겼어요. 다시 해 주세요' }; } return j;
  }
  const keep = () => wr('kkook.net', { users: N.users, cur: N.cur });
  function set(r) { N.users = r.users; N.cur = r.cur; N.lost = null; if (r.cur && r.save) { const l = rd(slot(r.cur), null); wr(slot(r.cur), l ? KKSave.merge(l, r.save) : r.save); } keep(); return r; }
  N.boot = async () => { const c = rd('kkook.net', null); try { const r = await api('GET', 'me', null, 3000); if (r.kkook !== 1) throw 0; N.on = true; set(r); for (const u of N.users) if (rd(qk(u.uid), []).length || rd(dk(u.uid), 0)) push(u.uid).catch(() => {}); } catch (e) { if (c && c.users && c.users.length) { N.on = true; N.users = c.users; N.cur = c.cur || c.users[0].uid; } } };
  N.join = (id, pw) => api('POST', 'join', { id, pw }).then(set); N.login = (id, pw) => api('POST', 'login', { id, pw }).then(set);
  N.rename = (uid, id) => api('POST', 'name', { uid, id }).then(set);
  N.pw = (uid, pw) => api('POST', 'pw', { uid, pw });
  N.use = uid => { N.cur = uid; keep(); api('POST', 'switch', { uid }).then(set).catch(() => {}); };
  N.out = async uid => { await push(uid); const r = await api('POST', 'out', { uid }); for (const k of [slot(uid), qk(uid), dk(uid)]) rm(k); return set(r); };
  // 기록은 먼저 기기에 적어 두고 올린다. 인터넷이 끊겨도 사라지지 않고, 같은 판을 두 번 올려도 한 번만 센다
  let tm = 0, line = Promise.resolve(); const id = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 10);
  async function send(uid) { const plays = rd(qk(uid), []), mark = rd(dk(uid), 0), r = await api('POST', 'save', { uid, save: rd(slot(uid), {}), plays }), sent = new Set(plays.map(p => p.k)); wr(qk(uid), rd(qk(uid), []).filter(p => !sent.has(p.k))); if (rd(dk(uid), 0) === mark) rm(dk(uid)); const m = KKSave.merge(rd(slot(uid), {}), r.save); wr(slot(uid), m); const u = N.users.find(x => x.uid === uid); if (u) { u.hero = m.hero; u.at = m.at; u.stars = Object.values(m.stars).reduce((a, b) => a + b, 0); keep(); } if (N.merged) N.merged(uid, m); return r; }
  function push(uid = N.cur) { const p = line.then(() => send(uid)); line = p.catch(() => {}); return p; } N.push = push;
  N.touch = () => { const u = N.cur; if (!N.on || !u) return; wr(dk(u), Date.now()); clearTimeout(tm); tm = setTimeout(() => push(u).catch(() => {}), 1500); };
  N.play = (p, uid = N.cur) => { if (!N.on || !uid) return; const q = rd(qk(uid), []); q.push(Object.assign({ k: id(), ts: Date.now() }, p)); wr(qk(uid), q.slice(-60)); wr(dk(uid), Date.now()); };
  N.rank = (m, w) => api('GET', 'rank', { uid: N.cur, m, w }); N.ghost = (of, w) => api('GET', 'ghost', { uid: N.cur, of, w }); N.seen = () => { N.news = []; api('POST', 'seen', { uid: N.cur }).catch(() => {}); };
  N.home = async () => { const u = N.cur, r = await api('GET', 'home', { uid: u }); if (u === N.cur) { N.quilt = r.quilt; N.news = r.news; N.crown = r.crown; } return r; };
  addEventListener('online', () => N.on && N.cur && push().catch(() => {}));
  addEventListener('visibilitychange', () => { const u = N.cur; if (document.visibilityState !== 'hidden' || !N.on || !u || !rd(dk(u), 0)) return; try { fetch('api/save', { method: 'POST', keepalive: true, credentials: 'same-origin', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ uid: u, save: rd(slot(u), {}), plays: rd(qk(u), []).slice(-20) }) }).catch(() => {}); } catch (e) {} });
  return N;
})();
