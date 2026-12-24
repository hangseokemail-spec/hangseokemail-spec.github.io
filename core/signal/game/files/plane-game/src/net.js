// 아이디와 순위. 서버가 있는 주소에서만 로그인하고, 없는 곳에서는 이 기기에만 점수를 남긴다
const Net = (() => {
  const LS = { get(k, d) { try { return JSON.parse(localStorage.getItem('plane.' + k)) ?? d } catch (e) { return d } }, set(k, v) { try { localStorage.setItem('plane.' + k, JSON.stringify(v)) } catch (e) {} } };
  const N = { on: false, cur: null, users: [] };
  async function call(path, body) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), 8000);
    try {
      const r = await fetch('api/' + path, body ? { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body), signal: c.signal } : { signal: c.signal, cache: 'no-store' }), j = await r.json();
      if (!j.ok) throw Object.assign(new Error(j.msg || '다시 해 주세요'), { told: 1, code: r.status }); return j;
    } catch (e) { throw e.told ? e : new Error('인터넷이 잠깐 끊겼어요. 다시 눌러 주세요') } finally { clearTimeout(t) }
  }
  const took = (j, take) => { N.users = j.users; N.cur = j.users.find(u => u.uid === j.cur) || null; Game.who(N.cur ? N.cur.uid : 0, j.best, take); LS.set('last', { users: N.users, cur: j.cur }) };
  // 인터넷이 끊긴 채 열어도 지난번 아이디로 논다. 기록은 줄 세워 두었다가 이어지면 보낸다
  N.boot = async () => { const l = LS.get('last', null); if (l && l.cur) { N.on = true; N.users = l.users; N.cur = l.users.find(u => u.uid === l.cur) || null; if (N.cur) Game.who(N.cur.uid) }
    try { const j = await call('me'); if (j.plane !== 1) return; N.on = true; took(j); await N.send() } catch (e) {} };
  // 아이디 없이 논 기록은 새로 만든 아이디만 가져간다. 다른 사람 아이디에 섞이지 않게 한다
  N.join = async (id, pw) => { took(await call('join', { id, pw }), true); const w = LS.get('wait', []); for (const r of w) if (!r.uid) r.uid = N.cur.uid; LS.set('wait', w); await N.send() };
  N.login = async (id, pw) => { took(await call('login', { id, pw })); await N.send() };
  N.swap = async uid => { took(await call('switch', { uid })); N.send() };
  N.leave = async uid => took(await call('out', { uid }));
  const key = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8).padEnd(6, '0');
  N.record = r => { const { parts, score, ...p } = r, w = LS.get('wait', []); w.push({ ...p, k: key(), ts: Date.now(), uid: N.cur ? N.cur.uid : 0 }); LS.set('wait', w.slice(-60)); return N.send() };
  let going = null;
  N.send = () => {
    if (!N.on || !N.cur) return Promise.resolve(false); if (going) return going.then(N.send);
    const run = async () => { const uid = N.cur.uid, w = LS.get('wait', []).filter(r => r.uid === uid); if (!w.length) return true; try { await call('save', { uid, plays: w }); const sent = new Set(w.map(r => r.k)); LS.set('wait', LS.get('wait', []).filter(r => !sent.has(r.k))); return true } catch (e) { return false } };
    const me = going = run(); me.then(() => { if (going === me) going = null }); return me;
  };
  N.rank = (lv, w) => call(`rank?lv=${lv}&w=${w}`);
  addEventListener('online', () => N.send());
  return N;
})();
