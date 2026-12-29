/* 자리 고르기(12/30 07:15 석스님 "모여있는 폼과 방에서의 위치 이런게 엄청 부자연스러운데.. 애들이 많아지면 의자 같은게 자동으로 생기게").
   한 자리에 하나, 이미 앉은 친구와 몸이 겹치는 자리는 쓰지 않는다. 방이 차면 저절로 나오는 서류 책상과 의자(house.json의 auto), 그래도 넘치면 거실 식탁과 테라스.
   개발실 컴퓨터 세 대(집, 노트북, 학교) 앞에는 그 컴퓨터에서 도는 일만, 대기실 침대에는 연산 제한에 걸린 AI만 앉거나 눕는다. 저절로 나오는 자리에는 컴퓨터를 놓지 않는다. */
window.WRSeats = (() => {
  const PC = ['집 컴퓨터', '노트북', '학교 컴퓨터'], ONLY = new Set([...PC, '침대']), W = 32, H = 34;   // W, H: 두 몸이 겹치지 않는 가로와 세로(지도 px)
  const SPILL = [['lounge', s => s[3] === '서류 책상'], ['lounge', s => /식탁|스툴|deck/.test(s[3])], ['meet', () => true], ['research', () => true], ['lounge', () => true]];
  function spot(st, lim) { if (lim) return '침대'; if (st.state !== 'work') return null; const m = /^(.+)에서 하는 일$/.exec(st.project || ''); return m && PC.includes(m[1]) ? m[1] : null; }
  function pick(X, room, id, want) {
    const { RM, seatUse } = X, at = {};   // at: 남이 쓰는 자리의 좌표
    for (const k in seatUse) { if (seatUse[k] === id) continue; const [r, i] = k.split(':'), s = /^\d+$/.test(i) ? RM[r]?.seats[i] : i[0] === 'f' ? X.floorSlots(r)[+i.slice(1)] : null; if (s) at[k] = s; }
    const free = (k, s) => !(seatUse[k] && seatUse[k] !== id) && !Object.values(at).some(o => Math.abs(o[0] - s[0]) < W && Math.abs(o[1] - s[1]) < H);
    const take = (r, i) => { const k = r + ':' + i, s = RM[r].seats[i]; for (const q in seatUse) if (seatUse[q] === id) delete seatUse[q]; seatUse[k] = id;
      return { k, room: r, x: s[0], y: s[1], face: s[2] || 'S', kind: s[3] || '', dir: s[4], cut: s[5], pull: s[6], lift: s[7], sid: s[8] }; };
    const open = (r, ok) => RM[r].seats.map((s, i) => i).filter(i => { const s = RM[r].seats[i]; return ok(s) && free(r + ':' + i, s); });
    const apart = (r, L) => { const O = Object.keys(at).filter(k => k.startsWith(r + ':')).map(k => at[k]), far = j => Math.min(999, ...O.map(o => Math.hypot(o[0] - RM[r].seats[j][0], o[1] - RM[r].seats[j][1]))); return L.reduce((b, j) => b == null || far(j) > far(b) + .5 ? j : b, null); };   // 작은 방은 서로 먼 자리부터(이름표가 겹치지 않게)
    const mine = L => L.find(i => seatUse[room + ':' + i] === id);
    if (want) { const L = open(room, s => s[3] === want), i = mine(L) ?? apart(room, L); if (i != null) return take(room, i); }
    const L = open(room, s => !ONLY.has(s[3]) && !(room === 'lounge' && s[3] === '서류 책상')), A = RM[room].auto || [], fixed = L.filter(i => !A[i]);
    let i = mine(L);
    if (i == null && fixed.length) i = ['lounge', 'dev'].includes(room) ? fixed[0] : apart(room, fixed);
    if (i == null) i = L[0];
    if (i != null) return take(room, i);
    for (const [r, ok] of room === 'waitroom' ? [['lounge', s => s[3] === '소파'], ...SPILL.slice(1)] : SPILL) { if (r === room) continue; const j = open(r, s => !ONLY.has(s[3]) && ok(s))[0]; if (j != null) return take(r, j); }
    const slot = (t, S) => { for (let n = 0; n < S.length; n++) { const k = room + ':' + t + n; if (seatUse[k] === id || free(k, S[n])) { seatUse[k] = id; return { k, room, x: S[n][0], y: S[n][1], face: 'S' }; } } };
    const Q = X.queueSlots(room); return slot('f', X.floorSlots(room)) || slot('q', Q) || { k: room + ':q0', room, x: Q[0][0], y: Q[0][1], face: 'S' };
  }
  const E = {}, SHOW = new Set();   // SHOW: 지금 나와 있는 자리의 id
  function sync(RM, seatUse, G) {   // 저절로 나오는 책상: 누가 그 자리로 오기 시작하면 나오고, 비면 들어감
    if (!G) return;
    for (const r in RM) (RM[r].auto || []).forEach((a, i) => { if (!a) return; const k = r + ':' + i, on = !!seatUse[k]; let e = E[k]; if (!e && !on) return;
      const [x, y, , , , , , , sid] = RM[r].seats[i];
      if (!e) { e = E[k] = document.createElement('i'); e.className = 'adesk'; e.style.cssText = `left:${x - 36}px;top:${y - 64.8 - 52}px`; G.prepend(e); e.offsetWidth; }
      e.classList.toggle('on', on); SHOW[on ? 'add' : 'delete'](sid);
    });
  }
  const f = d => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(d);
  function limits(S, usage, live) {   // 일하고 있으면 제한이 아니다. 오래된 값, 다시 차는 때를 모르는 값, 예산이 없어 못 쓰는 것은 제한으로 보지 않는다
    for (const u of usage || []) { const st = S[u.who]; if (!st || st.away || !['rest', 'done', 'off', 'sleep'].includes(st.state) || st.limit || live(st).length || u.old || u.usable === false || Date.now() - Date.parse(u.at) > 36e5) continue;
      const dry = x => ['h5', 'day', 'wk'].map(k => x?.[k]).filter(v => v && Number.isFinite(v.left) && v.left <= 0 && Date.parse(v.reset) > Date.now()).map(v => v.reset).sort().pop();   // 여럿이 바닥이면 늦게 풀리는 쪽
      let t = dry(u); if (u.who === 'gem') { const c = dry(u.chat); t = t && c ? [t, c].sort()[0] : null; }   // 네온은 두 자리가 모두 바닥일 때만
      if (t) S[u.who] = { ...st, state: 'sleep', kind: 'rest', limit: t, task: `연산 제한에 걸려 쉬는 중. ${f(new Date(t))}에 풀림` }; }
  }
  const hid = id => { const m = /^저절로 (\S+)/.exec(id); return !!m && !SHOW.has(m[1]); };   // 아직 안 나온 책상은 지나가는 친구를 가리지 않음
  return { pick, sync, spot, limits, hid };
})();
