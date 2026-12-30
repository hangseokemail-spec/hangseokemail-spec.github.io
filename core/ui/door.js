/* 같은 비밀번호를 쓰는 앱의 문(12/30 석스님 "비번을 다시 입력해야 하는 상황이면 번호 치게 창 띄워줘").
   '비밀번호가 필요함'과 '서버가 답을 못 함'을 가린다. 앞의 것일 때만 입력 창을 띄우고, 뒤의 것이면 바쁘다고 알리고 스스로 다시 잇는다.
   look() -> 'open' | 'lock' | 'busy' | 'net',  enter(비밀번호) -> {s: 'open'|'wrong'|'wait'|'busy'|'net', t: 화면에 쓸 말},  again(할 일) -> 답이 올 때까지 다시 묻고 부름 */
window.SeoksDoor = (() => {
  const LIMIT = 9000, GAP = [5, 8, 12, 20, 30];
  const SAY = { busy: '서버가 잠깐 바쁩니다. 비밀번호 문제는 아닙니다.\n답이 오면 스스로 엽니다.', net: '인터넷이 끊겼습니다.\n이어지면 스스로 엽니다.' };
  async function ask(u, o = {}) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), LIMIT);
    try { const r = await fetch(u, { credentials: 'same-origin', cache: 'no-store', signal: c.signal, ...o }); return { code: r.status, j: await r.json().catch(() => null) }; }
    catch { return { code: navigator.onLine === false ? -1 : 0, j: null }; }
    finally { clearTimeout(t); }
  }
  const down = (r) => (r.code === -1 ? 'net' : 'busy');
  async function look() {
    const r = await ask('/api/radar/me');
    return r.code === 200 && r.j ? (r.j.unlocked ? 'open' : 'lock') : r.code === 401 ? 'lock' : down(r);
  }
  async function enter(pw) {
    const r = await ask('/api/radar/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ pw }) });
    if (r.code === 200 && r.j?.ok) return { s: 'open', t: '' };
    if (r.code === 401 && r.j) return { s: 'wrong', t: '비밀번호가 다릅니다.' };
    if (r.code === 429 && r.j) return { s: 'wait', t: '여러 번 틀려 10분 동안 막혔습니다. 10분 뒤 다시 넣어 주세요.' };
    return { s: down(r), t: SAY[down(r)] };
  }
  let T = 0, run = 0;
  function again(fn) {
    clearTimeout(T); const me = ++run; let i = 0;
    const next = () => { T = setTimeout(tick, GAP[Math.min(i++, GAP.length - 1)] * 1000); };
    async function tick() { clearTimeout(T); const s = await look(); if (me !== run) return; if (s === 'busy' || s === 'net') { fn(s); next(); } else { run++; fn(s); } }
    next(); return tick;   // 「지금 다시 열기」를 누르면 tick()
  }
  return { look, enter, again, SAY };
})();
