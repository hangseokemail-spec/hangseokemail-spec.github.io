/* 같은 비밀번호를 쓰는 앱의 문(12/30 석스님 "비번을 다시 입력해야 하는 상황이면 번호 치게 창 띄워줘").
   '비밀번호가 필요함'과 '서버가 답을 못 함'을 가린다. 앞의 것일 때만 입력 창을 띄우고, 뒤의 것이면 바쁘다고 알리고 스스로 다시 잇는다.
   look() -> 'open' | 'lock' | 'busy' | 'net',  enter(비밀번호) -> {s: 'open'|'wrong'|'wait'|'busy'|'net', t: 화면에 쓸 말},  again(할 일) -> 답이 올 때까지 다시 묻고 부름 */
window.SeoksDoor = (() => {
  const LIMIT = 9000, GAP = [5, 8, 12, 20, 30];
  let since = 0, last = '';   // 바빠진 때, 마지막으로 물어본 때
  const hm = () => new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hour12: false });
  /* 바쁠 때 문에 쓰는 말(큰 한 줄, 작은 글, 1분 넘으면 마지막 확인 시각). held: 비밀번호를 이미 넣었나 */
  function html(s, held) {
    const [h, t] = s === 'net' ? ['인터넷이 끊겼습니다', '이어지면 저절로 열립니다.'] : ['서버가 잠깐 바쁩니다', held ? '풀리면 넣으신 비밀번호로 저절로 열립니다.' : '서버가 풀리면 저절로 열립니다.\n비밀번호 문제는 아닙니다.'];
    return `<b style="display:block;font-size:18px;font-weight:700;line-height:1.4;color:var(--ink,#17181c)">${h}</b><span style="display:block;margin-top:4px;white-space:pre-line">${t}</span>${since && Date.now() - since > 6e4 ? `<small style="display:block;margin-top:6px;font-size:13px">마지막으로 확인한 때 ${last}</small>` : ''}`;
  }
  async function ask(u, o = {}) {
    const c = new AbortController(), t = setTimeout(() => c.abort(), LIMIT);
    try { const r = await fetch(u, { credentials: 'same-origin', cache: 'no-store', signal: c.signal, ...o }); return { code: r.status, j: await r.json().catch(() => null) }; }
    catch { return { code: navigator.onLine === false ? -1 : 0, j: null }; }
    finally { clearTimeout(t); }
  }
  const down = (r) => { since ||= Date.now(); last = hm(); return r.code === -1 ? 'net' : 'busy'; };
  async function look() {
    const r = await ask('/api/radar/me');
    const s = r.code === 200 && r.j ? (r.j.unlocked ? 'open' : 'lock') : r.code === 401 ? 'lock' : down(r);
    if (s === 'open' || s === 'lock') since = 0;
    return s;
  }
  async function enter(pw) {
    const r = await ask('/api/radar/login', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ pw }) });
    if (r.code === 200 && r.j?.ok) return { s: 'open', t: '' };
    if (r.code === 401 && r.j) return { s: 'wrong', t: '비밀번호가 다릅니다.' };
    if (r.code === 429 && r.j) return { s: 'wait', t: r.j.error || '여러 번 틀려 막혔습니다. 잠시 뒤 다시 넣어 주세요.' };
    return { s: down(r), t: '' };
  }
  let T = 0, run = 0;
  function again(fn) {
    clearTimeout(T); const me = ++run; let i = 0;
    const next = () => { T = setTimeout(tick, GAP[Math.min(i++, GAP.length - 1)] * 1000); };
    async function tick() { clearTimeout(T); const s = await look(); if (me !== run) return; if (s === 'busy' || s === 'net') { fn(s); next(); } else { run++; fn(s); } }
    next(); return tick;   // 「지금 다시 열기」를 누르면 tick()
  }
  /* 문 하나를 맡는다. open(): 자료를 읽고 화면을 엶, paint(상태, 틀렸을 때 할 말, 바쁠 때 쓸 글): 문 화면을 그림. 돌려주는 at(상태)로 그리고 push(비밀번호)로 단추를 처리한다 */
  function keep({ open, paint }) {
    let tick = null, held = '', busy = false;   // held: 서버가 바빠 확인하지 못한 비밀번호(이 화면을 닫으면 사라짐)
    function at(s, say = '') {
      busy = s === 'busy' || s === 'net'; paint(s, say, busy ? html(s, held) : '');
      if (busy) tick ??= again(async (r) => { if (r === 'busy' || r === 'net') return at(r); tick = null; if (r === 'open') return open(); if (held) return knock(held); at('lock'); });
    }
    async function knock(pw) { const r = await enter(pw), b = r.s === 'busy' || r.s === 'net'; held = b ? pw : ''; if (r.s === 'open') return open(pw); at(b ? r.s : 'lock', b ? '' : r.t); }
    return { at, push: (pw) => (busy ? tick?.() : pw ? knock(pw) : undefined) };
  }
  return { look, enter, again, keep, html };
})();
