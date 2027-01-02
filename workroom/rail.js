/* 상황실 지도의 둘째 장, 금융 노선도. 답할 물음은 셋이다(1/2 05:30 석스님): 지금 정보가 어디서 어디로 가나, 그 길이 살아 있나, 앱끼리 이어져 있나.
   왼쪽은 자료 역, 가운데는 「공동 데이터 풀」, 오른쪽은 앱 역. 모두 짧은 길 하나로 풀에 닿고, 앱끼리 읽는 길은 오른쪽의 곡선이다. 길을 길게 돌리거나 나무처럼 갈라지게 하지 않는다.
   역과 길의 수는 자료(state.map, core/workroom/map_state.py)가 정한다. 여기에 앱이나 작업 이름을 적지 않는다(ICON은 그림만, 없으면 이름 첫 글자).
   움직이는 것은 지금 실제로 도는 작업의 열차뿐이다. 도는 것이 없으면 그림도 멈춘다. 움직임을 더 꾸미지 않는다(1/2 석스님 "지금 하는 만큼이면 충분하니까"). */
window.WRRail = (() => {
  const $ = s => document.querySelector(s), esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), lerp = (a, b, t) => a + (b - a) * t;
  const BAD = '#be1220', LATE = '#b9770a', INK = '#1f2c40', AFTER = 30;   // 실패 빨강, 늦음 호박색. 끝난 자국은 AFTER분에 걸쳐 옅어진다
  const HUE = { src: ['#2a6fdb', '#a478f2', '#14994f', '#ee6a1f', '#0b9cbd', '#cf3f97', '#5c3a21'], app: ['#2a22b4', '#0b6d50', '#9a4100', '#6c1456', '#7d920c'] };   // 노선색. 실패의 빨강과 늦음의 호박색은 쓰지 않는다
  const ICON = {   // 24칸 선 그림
    s_text: 'M4 5h16v11H10l-4 4v-4H4zM8 9h8M8 12h5', s_rep: 'M6 3h9l4 4v14H6zM15 3v4h4M9 12h7M9 16h7', s_earn: 'M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM6 11a6 6 0 0 0 12 0M12 17v4M8 21h8', s_px: 'M7 4v4M7 16v4M5 8h4v8H5zM17 3v3M17 13v5M15 6h4v7h-4z',
    s_mac: 'M4 19 20 5M7.5 5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM16.5 14a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5z', s_big: 'M3 13c0-5 4-8 9-8 4 0 6 3 6 6 1 0 2-1 3-3 0 6-3 10-9 10-5 0-9-1-9-5zM8 11h.01M6 15c2 1 4 1 6 0',
    s_box: 'M4 4h16v5H4zM5.5 9v11h13V9M9.500 13h5',
    daily: 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 12h7M7 15h4', brief: 'M5 4h14v16H5zM8 8h8M8 12h8M8 16h5', radar: 'M12 12 18 6M12 3a9 9 0 1 0 9 9M12 7.500a4.500 4.500 0 1 0 4.500 4.500', top100: 'M4 20h16M5 20v-7h4v7M10 20V5h4v15M15 20v-10h4v10', tech: 'M4 4v16h16M7 15l4-5 3 3 5-7',
    wealth: 'M4 8h15v11H4zM4 8l11-4v4M15 13h5v3h-5z' };
  let M = null, on = false, G = null, sig = '', raf = 0, jobs = new Map(), pick = null, link = { at: 0, ok: null }, lastTick = 0, flash = [], opened = null;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const hm = x => new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Seoul', hour: 'numeric', minute: '2-digit', hour12: false }).format(new Date(x)), day = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(new Date(x));
  const clock = () => window.WR_FIXED || Date.now();
  const when = x => { const n = Math.round((Date.parse(day(x)) - Date.parse(day(clock()))) / 864e5); return `${{ '-1': '어제 ', 0: '', 1: '내일 ' }[n] ?? new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric' }).format(new Date(x)) + ' '}${hm(x)}`; };
  const took = x => { const s = Math.max(0, Math.round((clock() - Date.parse(x)) / 1e3)); return s < 10 ? '방금 시작' : s < 60 ? `${s}초째` : s < 3600 ? `${Math.floor(s / 60)}분째` : `${Math.floor(s / 3600)}시간째`; };
  // 기기가 글자를 키워도 가운데 글은 환승역 안에, 칸 이름은 서로 안 겹치게 줄인다
  const fit = L => {
    const c = L.querySelector('.core'), t = c.firstChild, k = Math.min(1, c.clientWidth / t.offsetWidth, c.clientHeight / t.offsetHeight); if (k < 1) t.style.transform = `scale(${k.toFixed(3)})`;
    const T = [...L.querySelectorAll('.stn')].map(e => [e.classList.contains('inn'), e.querySelector('.tx')]), cross = () => { const B = T.map(([, e]) => [...e.children].map(k => k.getBoundingClientRect())); B.push(...['.wkey', '#seg', '#r-cap'].map(q => $(q)?.getBoundingClientRect()).filter(q => q?.width).map(q => [{ left: q.left, right: q.right, top: q.top - 6, bottom: q.bottom + 8 }])); const E = $('#rail').getBoundingClientRect(); return B.slice(0, T.length).flat().some(p => p.width && (p.left < E.left + 5 || p.right > E.right - 5)) || B.some((a, i) => i < T.length && B.slice(i + 1).some(b => a.some(p => b.some(q => p.left < q.right + 4 && q.left < p.right + 4 && p.top < q.bottom - 3 && q.top < p.bottom - 3)))); };
    for (let k = .95; k > .7 && cross(); k -= .05) for (const [up, e] of T) { const c = e.parentElement.classList; e.style.transformOrigin = c.contains('at-und') ? c.contains('at-end') ? '100% 50%' : '0 50%' : c.contains('at-top') ? c.contains('at-end') ? '100% 100%' : '0 100%' : c.contains('lft') ? '100% 50%' : c.contains('at-rgt') ? '0 50%' : up ? '50% 100%' : '50% 0'; e.style.scale = k; }
  };
  const all = () => M ? [...M.src.map(x => ({ ...x, side: 'src' })), ...M.app.map(x => ({ ...x, side: 'app' }))] : [];
  const mine = id => [...jobs].filter(([, v]) => v.at.includes(id)).map(([n, v]) => ({ n, ...v }));
  const dead = () => !M || !M.live || link.ok === false;
  const stateOf = J => J.some(j => j.s === 'run') ? 'run' : J.some(j => j.s === 'bad') ? 'bad' : J.some(j => j.s === 'late') ? 'late' : 'rest';
  const ago = J => { const m = J.filter(j => j.end && !j.skip && j.s !== 'bad').map(j => Math.floor((clock() - Date.parse(j.end)) / 6e4)).filter(x => x >= 0 && x < 30).sort((a, b) => a - b)[0]; return m ?? null; };
  const linked = () => pick && G.N[pick] ? new Set([pick, ...M.edges.filter(e => e[1] === pick).map(e => e[0]), ...M.edges.filter(e => e[0] === pick).map(e => e[1])]) : null;
  const next = J => J.map(j => j.next).filter(x => Date.parse(x) > clock()).sort((a, b) => Date.parse(a) - Date.parse(b))[0];

  /* ---------- 모양 ---------- */
  function road(V, rad) {   // 꺾이는 점들을 지하철 노선처럼 둥글게 잇고 3px 간격으로 고르게 나눈다
    const Q = [V[0]]; for (let i = 1; i < V.length - 1; i++) { const [a, b, c] = [V[i - 1], V[i], V[i + 1]], A = Math.hypot(a[0] - b[0], a[1] - b[1]), B = Math.hypot(c[0] - b[0], c[1] - b[1]), q = Math.min(rad, A / 2, B / 2); if (q < .5) { if (!rad) Q.push(b); continue; } const s = [lerp(b[0], a[0], q / A), lerp(b[1], a[1], q / A)], e = [lerp(b[0], c[0], q / B), lerp(b[1], c[1], q / B)]; for (let k = 0; k <= 10; k++) { const t = k / 10, u = 1 - t; Q.push([u * u * s[0] + 2 * u * t * b[0] + t * t * e[0], u * u * s[1] + 2 * u * t * b[1] + t * t * e[1]]); } }
    Q.push(V.at(-1)); const P = [Q[0]]; let left = 3; for (let i = 1; i < Q.length; i++) { let [x, y] = Q[i - 1], l = Math.hypot(Q[i][0] - x, Q[i][1] - y); while (l >= left) { const t = left / l; x = lerp(x, Q[i][0], t); y = lerp(y, Q[i][1], t); P.push([x, y]); l -= left; left = 3; } left -= l; } P.push(Q.at(-1)); return P;
  }
  const at = (P, s) => { const i = Math.max(0, Math.min(P.length - 1.001, s / 3)), k = Math.floor(i), a = P[k], b = P[k + 1] || a; return [lerp(a[0], b[0], i - k), lerp(a[1], b[1], i - k), Math.atan2(b[1] - a[1], b[0] - a[0])]; };
  const line = (c, P, w, col, a = 1) => { c.globalAlpha = a; c.strokeStyle = col; c.lineWidth = w; c.lineCap = c.lineJoin = 'round'; c.beginPath(); P.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.stroke(); c.globalAlpha = 1; };
  const mix = (h, k) => `rgb(${[1, 3, 5].map(i => Math.round(lerp(parseInt(h.slice(i, i + 2), 16), [248, 249, 250][(i - 1) / 2], k))).join()})`;   // 종이 쪽으로 옅게
  const LINK = '#8793a6', PALE = '#c9d1dc';
  function rank(A) {   // 서로 많이 읽는 앱이 곁에 오게 세운다. 앱이 일곱을 넘으면 받은 차례 그대로
    const E = M.edges.filter(e => A.some(a => a.id === e[0]) && A.some(a => a.id === e[1])), F = (M.want || []); if (A.length < 3 || A.length > 7) return A; let best = A, low = 1e9;
    const go = (L, R) => { if (!R.length) { const i = Object.fromEntries(L.map((a, k) => [a.id, k])), s = E.reduce((z, e) => z + (i[e[0]] - i[e[1]]) ** 2, 0) + F.reduce((z, e) => z + (e[0] in i && e[1] in i ? .3 * (i[e[0]] - i[e[1]]) ** 2 : 0), 0); if (s < low) low = s, best = L; return; } R.forEach((a, k) => go([...L, a], R.filter((_, j) => j !== k))); };
    go([], A); return best;
  }
  const two = (name, w) => { const P = name.split(' '); if (w(name) < 88 || P.length < 2) return [name]; return P.slice(1).map((_, i) => [P.slice(0, i + 1).join(' '), P.slice(i + 1).join(' ')]).sort((a, b) => Math.max(...a.map(w)) - Math.max(...b.map(w)))[0]; };   // 휴대폰에서 긴 이름은 두 줄로
  function lay() {   // 1/2 05:30 석스님 "가는 길이 너무 길어..좀더 직관적으로", "지금 정보가 어디서 어디로 움직이는가", "그 길이 살아있는가", "앱간에 연동이 되는가". 왼쪽 자료, 가운데 세로로 긴 풀, 오른쪽 앱. 어느 역이든 곧은 길 하나로 풀에 닿고, 앱끼리 읽는 길은 오른쪽의 줄 하나를 함께 쓴다(곡선으로 저마다 그으니 열한 개가 엉켰다)
    const box = $('#rail'), W = box.clientWidth, H = box.clientHeight; if (!W || !H || !M) return false;
    const D = Math.min(2, devicePixelRatio || 1), ph = W < 640, u = Math.max(.8, Math.min(1.15, W / 1000, H / 760)), d = ph ? 15 : 24 * u, w = ph ? 5.5 : 11 * u, N = all(), S = N.filter(n => n.side === 'src'), A = rank(N.filter(n => n.side === 'app')), nS = S.length, nA = A.length;
    const ink = $('#r-cell').getContext('2d'), wide = L => { ink.font = `750 ${ph ? 12.5 : 17}px Pretendard,sans-serif`; const w = t => ink.measureText(t).width; for (const n of L) n.two = ph ? two(n.name, w) : [n.name]; return Math.max(ph ? 70 : 100, ...L.flatMap(n => n.two.map(w))) * (ph ? .97 : 1); };
    const top = ph ? 64 : 72, y0 = top + (ph ? 54 : 62), foot = ph ? 84 : H < 660 ? 92 : 118, y1 = H - foot - (ph ? 8 : 12), tight = (y1 - y0) / Math.max(nS, nA) < (ph ? 44 : 58);
    const pad = ph ? 8 : 20, far = ph ? 25 : 84 * u, l1 = wide(S) + (ph ? 8 : (tight ? 110 : 64) * u), l2 = wide(A) + (ph ? 8 : (tight ? 110 : 64) * u), pw = ph ? Math.max(56, W - pad - d * 4 - l1 - l2 - far) : Math.min(176 * u, W - pad * 2 - d * 4 - l1 - l2 - far), x0 = Math.max(pad, (W - d * 4 - l1 - l2 - pw - far) / 2), row = (i, n) => lerp(y0, y1, (i + .5) / n), sx = x0 + d, xl = sx + d + l1, xr = xl + pw, ax = xr + l2 + d;
    G = { W, H, D, u, ph, tight: tight && !ph, d, w, xl, xr, top, bot: y1 + (ph ? 4 : 6), bus: ax + d + far * .56, N: {}, jobs: [], A: A.map(a => a.id), R: null, rkey: '' };
    for (const id of ['cell', 'bead', 'live']) { const c = $('#r-' + id); c.width = W * D; c.height = H * D; c.getContext('2d').setTransform(D, 0, 0, D, 0, 0); }
    const to = id => [...new Set(M.edges.filter(e => e[0] === id && A.some(a => a.id === e[1])).map(e => e[1]))];
    S.forEach((s, i) => G.N[s.id] = { ...s, x: sx, y: row(i, nS), at: 'at-und', c: HUE.src[M.src.findIndex(x => x.id === s.id) % HUE.src.length], to: to(s.id), pool: true });
    A.forEach((s, i) => G.N[s.id] = { ...s, x: ax, y: row(i, nA), i, at: 'at-und at-end', c: HUE.app[M.app.findIndex(x => x.id === s.id) % HUE.app.length], to: to(s.id).filter(x => x !== s.id), pool: !!M.back?.includes(s.id) });   // pool: 만든 것을 풀에 내놓는 앱. 그 전에는 다른 앱이 그 앱의 결과를 바로 읽는다
    for (const n of Object.values(G.N)) for (const j of mine(n.id)) G.jobs.push({ job: j.n, id: n.id });
    return true;
  }
  const pairs = () => M.edges.filter(e => G.N[e[0]]?.side === 'app' && !G.N[e[0]].pool && G.N[e[1]]?.side === 'app' && e[0] !== e[1]);   // 앱이 다른 앱의 것을 읽는 이음
  // 지금 정보가 지나는 길. 자료마다 풀 안에서 제 줄을 하나씩 쓰고, 한 앱에 여럿이 닿으면 나란히 선다
  const slots = new Map(), lanes = new Map();
  function routes(ids, peek = []) {
    const key = ids.join() + '|' + peek.map(p => p.join('>')).join(); if (G.R && key === G.rkey) return G.R; G.rkey = key; const { w, d, xl, xr } = G, R = G.R = new Map(), L = [...new Set([...ids, ...peek.map(p => p[0])])].filter(i => G.N[i]);
    for (const Z of [slots, lanes]) { for (const k of Z.keys()) if (!L.includes(k) || G.N[k].pool !== (Z === slots)) Z.delete(k); for (const i of L) if (G.N[i].pool === (Z === slots) && !Z.has(i)) { const u = [...Z.values()]; Z.set(i, [...Array(u.length + 1).keys()].find(k => !u.includes(k))); } }
    const n = Math.max(1, ...[...slots.values()].map(v => v + 1)), gap = Math.min(w * 2.1, (xr - xl - w * 3) / n), X = k => (xl + xr) / 2 + (k - (n - 1) / 2) * gap, goal = i => ids.includes(i) ? G.N[i].to : peek.filter(p => p[0] === i).map(p => p[1]), came = {}, side = {}, v = w * .58, nl = Math.max(1, ...[...lanes.values()].map(k => k + 1)), BX = k => G.bus + (k - (nl - 1) / 2) * Math.min(v * 2, (G.ph ? 20 : 48 * G.u) / nl);   // side: 앱의 오른쪽에서 나가고 들어오는 줄
    for (const i of L) if (G.N[i].pool) for (const t of goal(i)) (came[t] ??= []).push(i);
    for (const i of L) if (!G.N[i].pool && goal(i).length) for (const t of [i, ...goal(i)]) (side[t] ??= []).push(i);
    const ey = (t, i) => { const m = side[t]; return G.N[t].y + (m.indexOf(i) - (m.length - 1) / 2) * Math.min(v * 1.8, d * 1.5 / m.length); };
    for (const i of L) { const a = G.N[i], T = goal(i), r = { id: i, hot: ids.includes(i), P: null, len: 0, arms: [] }; R.set(i, r);
      if (!a.pool) { const x = BX(lanes.get(i)); r.arms = T.map(t => ({ id: t, P: road([[a.x, ey(i, i)], [x, ey(i, i)], [x, ey(t, i)], [G.N[t].x, ey(t, i)]], v * 2), w: v, g: side[t].length > 1 ? Math.min(v * 1.8, d * 1.5 / side[t].length) : 0 })); }
      else { const x = X(slots.get(i)), y = a.side === 'app' ? a.y + w * 1.2 : a.y; const z = a.side === 'app' ? xr : xl; r.P = road([[a.x, y], [z, y]], 0); r.len = (r.P.length - 1) * 3; r.arms = T.map(t => { const b = G.N[t], m = came[t].length, h = m > 1 ? Math.min(w * .9, w * 3 / m) : w, e = b.y + (came[t].indexOf(i) - (m - 1) / 2) * h * 1.25; return { id: t, P: road([[z, y], [x, y], [x, e], [b.x, e]], w * 1.8), w: h, g: m > 1 ? h * 1.25 : 0 }; }); }
      for (const m of r.arms) m.len = (m.P.length - 1) * 3; }
    return R;
  }

  /* ---------- 상태 ---------- */
  const hotIds = () => dead() ? [] : [...new Set(G.jobs.filter(b => jobs.get(b.job)?.s === 'run' || flash.some(f => f.job === b.job)).map(b => b.id))];
  const peeks = () => !pick || !G.N[pick] ? [] : G.N[pick].side === 'src' ? G.N[pick].to.map(t => [pick, t]) : [...M.edges.filter(e => e[1] === pick && G.N[e[0]]).map(e => [e[0], e[1]]), ...G.N[pick].to.map(t => [pick, t])];   // 누른 역이 주고받는 길
  const mark = (X, x, y, r, st) => { const f = st === 'bad' ? BAD : LATE; X.fillStyle = '#f8f9fa'; X.beginPath(); X.arc(x, y, r * 1.45, 0, 7); X.fill(); X.fillStyle = f; X.beginPath(); X.arc(x, y, r, 0, 7); X.fill(); X.strokeStyle = '#fff'; X.lineWidth = r * .32; X.lineCap = 'round'; const z = r * .38; X.beginPath(); if (st === 'bad') { X.moveTo(x - z, y - z); X.lineTo(x + z, y + z); X.moveTo(x + z, y - z); X.lineTo(x - z, y + z); } else { X.moveTo(x, y - r * .55); X.lineTo(x, y); X.lineTo(x + r * .42, y + r * .2); } X.stroke(); };
  function way(X, a, b, y, c, st, m) {   // 길 하나. 살아 있으면 이어진 선, 늦으면 이어진 선에 시계(점선은 끊긴 길처럼 보인다), 실패하면 가운데가 끊긴 선에 가위표
    const { w } = G, r = w * .95;
    if (st === 'bad') { line(X, [[a, y], [m - r * 2.1, y]], w, c); line(X, [[m + r * 2.1, y], [b, y]], w, c); } else line(X, [[a, y], [b, y]], w, c);
  }
  function beads() {   // 길과 풀. 작업이 시작되거나 끝날 때와 1분마다 다시 칠한다
    const { W, H, w, d, xl, xr, top, bot, ph } = G, X = $('#r-bead').getContext('2d'), off = dead(), ids = hotIds(), peek = peeks(), lit = linked(), L = Object.values(G.N), R = routes(ids, peek); X.clearRect(0, 0, W, H);
    const spot = n => n.side === 'src' ? xl - w * 2.6 : xr + w * 2.6, st = n => off ? 'rest' : stateOf(mine(n.id)), box = (g, f) => { X.fillStyle = f; X.beginPath(); X.roundRect(xl - g, top - g, xr - xl + g * 2, bot - top + g * 2, (ph ? 16 : 26) + g); X.fill(); };
    // 앱끼리: 줄 하나에 모두 매단다. 누구에게서 누구에게인지는 지금 가는 길과 누른 역이 짙게 보여 준다. 화살표는 남의 것을 읽는 앱 쪽으로
    const E = pairs(), on2 = Object.values(G.N).filter(n => E.some(e => e[0] === n.id || e[1] === n.id)).sort((a, b) => a.y - b.y), lk = lit ? '#dfe4ea' : '#a9b3c1';
    if (on2.length > 1) { const a = on2[0], z = on2.at(-1), e = n => [[n.x + d, n.y], [G.bus, n.y]]; line(X, road([e(a)[0], e(a)[1], e(z)[1], e(z)[0]], w * 1.6), w * .5, lk); for (const n of on2.slice(1, -1)) line(X, e(n), w * .5, lk); for (const n of on2) if (E.some(e => e[1] === n.id)) tip(X, [[G.bus, n.y], [n.x + d + w * .9, n.y]], 3, w * .8, lk); }
    for (const n of L) { const src = n.side === 'src', dim = lit && !lit.has(n.id); way(X, src ? n.x + d : xr, src ? xl : n.x - d, n.y, src ? mix(n.c, dim ? .85 : .5) : dim ? '#e3e7ec' : PALE, st(n), spot(n)); }
    box(w * .3, '#f8f9fa'); box(0, off ? '#7b8494' : INK); box(-w * .42, '#eef3f8');
    for (const n of L) { const x = n.side === 'src' ? xl + w * .2 : xr - w * .2; X.fillStyle = '#fff'; X.beginPath(); X.arc(x, n.y, w * .78, 0, 7); X.fill(); X.fillStyle = n.side === 'src' ? mix(n.c, .25) : LINK; X.beginPath(); X.arc(x, n.y, w * .42, 0, 7); X.fill(); }
    for (const r of [...R.values()].sort((a, b) => a.hot - b.hot)) { const n = G.N[r.id], c = r.hot ? n.c : mix(n.c, .3), only = r.hot && !peek.length || !r.hot || peek.some(p => p[0] === r.id); for (const [P, k] of [...(r.P ? [[r.P, w]] : []), ...r.arms.map(m => [m.P, m.w])]) { if (r.hot) line(X, P, k + w * .5, '#fff'); line(X, P, r.hot ? k : k * .6, only ? c : mix(n.c, .6)); } }   // 지금 가는 길만 짙게
    for (const r of R.values()) if (r.hot) for (const P of [r.P, ...r.arms.map(m => m.P)]) if (P) { const k = r.arms.find(m => m.P === P)?.w || w; line(X, P, k, !peek.length || peek.some(p => p[0] === r.id) ? G.N[r.id].c : mix(G.N[r.id].c, .6)); }   // 같은 줄기를 나눠 쓰는 곳에서 흰 테두리가 제 색을 덮지 않게 한 번 더
    for (const n of L) if (['bad', 'late'].includes(st(n))) mark(X, spot(n), n.y, w * .95, st(n));
  }
  const tip = (X, P, s, r, c) => { const [x, y, a] = at(P, s); X.save(); X.translate(x, y); X.rotate(a); X.fillStyle = c; X.strokeStyle = '#f8f9fa'; X.lineWidth = r * .3; X.beginPath(); X.moveTo(r * .7, 0); X.lineTo(-r * .5, -r * .62); X.lineTo(-r * .5, r * .62); X.closePath(); X.stroke(); X.fill(); X.restore(); };
  const last = J => J.filter(j => j.end && !j.skip && j.s !== 'bad').map(j => j.end).sort((a, b) => Date.parse(b) - Date.parse(a))[0];
  function words() {   // 글: 역 이름, 상태 한마디, 풀의 한 줄, 지금 가는 곳
    const { ph, d, xl, xr, top, w } = G, off = dead(), L = $('#r-word'), rows = Object.values(G.N), live = [...jobs.values()].filter(v => v.s === 'run' && v.at.some(i => G.N[i]));
    const say = (n, J) => { const st = off ? 'rest' : stateOf(J), run = J.filter(j => j.s === 'run').sort((a, b) => Date.parse(a.start) - Date.parse(b.start))[0], t = next(J); return st === 'run' ? ((d, t) => ph || d.startsWith('방금') ? t : `${t} ${d}`)(took(run.start), n.side === 'src' ? '받는 중' : '만드는 중') : st === 'bad' ? `${J.filter(j => j.s === 'bad').length}개 실패` : off ? '' : st === 'late' ? `${J.filter(j => j.s === 'late').length}개 늦음` : ago(J) != null ? `${ago(J) < 1 ? '방금' : ago(J) + '분 전'} ${n.side === 'src' ? '받음' : '만듦'}` : t ? `${day(t) === day(clock()) ? '다음 ' : ''}${when(t)}` : ''; };
    const cj = mine('core'), cs = { bad: cj.filter(j => j.s === 'bad').length, late: cj.filter(j => j.s === 'late').length }, ids = off ? [] : rows.filter(n => mine(n.id).some(j => j.s === 'run')).map(n => n.id);
    L.innerHTML = rows.map(n => `<div class="hit" data-stop="${esc(n.id)}" style="left:${n.side === 'src' ? n.x : xr}px;width:${n.side === 'src' ? xl - n.x : n.x - xr}px;top:${n.y - 22}px"></div>`).join('') + rows.map(n => { const J = mine(n.id), st = off ? 'rest' : stateOf(J), got = n.side === 'src' ? [] : ids.filter(i => G.N[i].to.includes(n.id)).map(i => G.N[i].c);   // got: 지금 이 앱으로 오는 것의 색
      return `<button type="button" class="stn ${n.at}${n.two.length > 1 ? ' ln2w' : ''}${got.length ? ' get' : ''} s-${st}${pick ? pick === n.id ? ' on' : ' dim' : ''}" data-stop="${esc(n.id)}" style="--c:${n.c};${got.length ? `--got:conic-gradient(${got.map((c, i) => `${c} ${i / got.length * 360}deg ${(i + 1) / got.length * 360}deg`).join()});` : ''}left:${n.x}px;top:${n.y}px;--d:${d * 2}px;--g:${w * (got.length > 1 ? 3 : 1.5) + 3}px"><span class="disc">${ICON[n.id] ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[n.id]}"/></svg>` : `<b>${esc([...n.name][0])}</b>`}</span><span class="tx"><span class="nm">${n.two.map(t => esc(t).replace(/·/g, '·<wbr>')).join('<br>')}</span><span class="ln">${esc(say(n, J))}</span></span></button>`; }).join('')
      + `<button type="button" class="core" data-stop="core" style="left:${xl + w}px;top:${top + w * .7}px;width:${xr - xl - w * 2}px;height:${ph ? 60 : 70}px"><span class="cin"><strong>공동 데이터 풀</strong>${off ? '<em>끊김</em>' : cs.bad || cs.late ? `<em class="${cs.bad ? 'cb' : 'cl'}">살피는 일 ${cs.bad ? cs.bad + '개 실패' : cs.late + '개 늦음'}</em>` : live.length ? `<em class="rs">${ph ? '' : '지금 '}${ids.length}곳 움직임</em>` : cj.some(j => j.s === 'run') ? '<em class="rs">자료 살피는 중</em>' : '<em>지금은 쉼</em>'}</span></button>`;
    // 지금 어디서 어디로 가는지 글 한 줄
    const go = '<svg viewBox="0 0 20 12" aria-label="에서"><path d="M1 6h16M12 1l5 5-5 5"/></svg>', names = T => T.map(t => esc(G.N[t].name)).join(', '), nx = next([...jobs.values()].filter(j => j.at.some(i => G.N[i]))), nj = nx && [...jobs.values()].find(j => j.next === nx && j.at.some(i => G.N[i]));
    const trip = n => `<b style="--c:${n.c}">${esc(n.name)}</b>${n.to.length ? `${n.pool ? `${go}<i>풀</i>` : ''}<span class="to">${go}${names(G.A.filter(t => n.to.includes(t)))}</span>` : `<span>${n.side === 'app' ? '만드는 중' : '받아서 풀에 둠'}</span>`}`, was = rows.map(n => [n, last(mine(n.id))]).filter(x => x[1]).sort((a, b) => Date.parse(b[1]) - Date.parse(a[1]))[0], most = ph ? 2 : 3;
    $('#r-cap').innerHTML = off ? `<p><b class="bad">소식이 끊겼습니다.</b> ${M.at ? `${when(link.at || M.at)}의 모습입니다` : ''}</p>` : ids.length ? ids.slice(0, most).map((i, k) => `<p>${trip(G.N[i])}${k === most - 1 && ids.length > most ? `<em>외 ${ids.length - most}곳</em>` : ''}</p>`).join('') : `<p>${[was ? `마지막 ${when(was[1])} ${esc(was[0].name)}` : '', nj ? `다음 ${when(nx)} ${esc(G.N[nj.at.find(i => G.N[i])].name)}` : ''].filter(Boolean).join(ph ? '</p><p>' : '<em class="sep"></em>')}</p>`;
    const J = [...jobs.values()], key = [['hot', '지금 가는 길'], ['way', '살아 있는 길'], ...(pairs().length ? [['link', '앱끼리']] : []), ...(J.some(j => j.s === 'late' && j.at.some(i => G.N[i])) ? [['late', '늦은 길']] : []), ...(J.some(j => j.s === 'bad' && j.at.some(i => G.N[i])) ? [['bad', '끊긴 길']] : [])].filter(x => !ph || !['late', 'bad'].includes(x[0]));   // 휴대폰은 늦음과 실패를 역 이름 밑에서 읽는다
    $('#r-key').innerHTML = `<p>${key.slice(0, ph ? 2 : 9).map(([k, t]) => `<span><i class="${k}"></i>${t}</span>`).join('')}</p>${ph ? `<p>${key.slice(2).map(([k, t]) => `<span><i class="${k}"></i>${t}</span>`).join('')}</p>` : ''}`; $('#rail').classList.toggle('dead', off); $('#rail').classList.toggle('ph', ph); $('#rail').classList.toggle('tight', G.tight); fit(L);
  }

  /* ---------- 움직임: 지금 도는 작업의 길만 ---------- */
  function train(Y, P, len, s, c, k0) {   // 객차 셋. 머리 쪽에 화살표
    const w = k0, l = w * 2.1, h = w * 1.3;
    for (let k = 2; k >= 0; k--) { const q = s - k * (l + w * .2); if (q < 0 || q > len) continue; const [x, y, r] = at(P, q); Y.save(); Y.translate(x, y); Y.rotate(r);
      Y.fillStyle = c; Y.strokeStyle = '#fff'; Y.lineWidth = w * .56; Y.beginPath(); Y.roundRect(-l / 2, -h / 2, l, h, k ? h * .2 : [h * .2, h * .5, h * .5, h * .2]); Y.stroke(); Y.strokeStyle = INK; Y.lineWidth = w * .24; Y.fill(); Y.stroke(); Y.fillStyle = '#fff';
      if (k) Y.fillRect(-l * .3, -h * .17, l * .6, h * .34); else { Y.beginPath(); Y.moveTo(l * .32, 0); Y.lineTo(-l * .2, -h * .32); Y.lineTo(-l * .04, 0); Y.lineTo(-l * .2, h * .32); Y.fill(); }
      Y.restore(); }
  }
  // 자료의 열차는 풀까지 온 뒤, 그것을 쓰는 앱의 수만큼 같은 색 열차가 함께 떠난다(1/1 석스님 "동일한 색의 열차가 서버 들렀다가 동시에"). 가는 곳은 코드에서 확인한 이음(edges)뿐
  const full = r => r.len + Math.max(0, ...r.arms.map(m => m.len)), pace = () => G.w * 9, trip = r => full(r) + G.w * 7, span = r => trip(r) / pace() * 1e3;
  const cab = m => m.g ? Math.min(Math.max(m.w, G.w * .72), m.g / 1.54) : Math.max(m.w, G.w * .72);   // 여러 길이 나란히 닿는 곳에서는 열차를 길 사이에 맞춘다
  function ride(Y, r, s) {
    const { w, d } = G, c = G.N[r.id].c; if (r.P && s < r.len + (r.arms.length ? 0 : w * 7)) train(Y, r.P, r.len, s, c, w);
    if (s >= r.len - w * .1) { for (const m of r.arms) train(Y, m.P, m.len - d, s - r.len, c, cab(m)); if (r.P && s < r.len + w * 7) train(Y, r.P, r.len, s, c, w); }
  }
  function live(ms) {
    raf = 0; if (!on || !G) return; const { W, H } = G, Y = $('#r-live').getContext('2d'); Y.clearRect(0, 0, W, H); const off = dead() || document.hidden, still = reduce.matches, had = flash.length;
    flash = flash.filter(f => { const L = G.jobs.filter(b => b.job === f.job); return L.length && ms - f.t < Math.max(...L.map(b => G.R?.get(b.id)).map(r => r ? span(r) : 4e3)); });
    if (had > flash.length && !off) { beads(); words(); }   // 짧은 일이 지나가고 나면 길을 다시 옅게
    const ids = off ? [] : hotIds(), R = routes(ids, peeks()); if (off) return;
    for (const n of Object.values(G.N)) if (!ids.includes(n.id)) n.ms = null;
    for (const id of ids) { const r = R.get(id); if (!r) continue; const f = jobs && !G.jobs.some(b => b.id === id && jobs.get(b.job)?.s === 'run') ? flash.find(f => G.jobs.some(b => b.job === f.job && b.id === id)) : null, T = trip(r); if (!full(r)) continue;
      if (still) { const c = G.N[id].c; if (r.P) train(Y, r.P, r.len, r.len * .8, c, G.w); for (const m of r.arms) train(Y, m.P, m.len - G.d, (m.len - G.d) * .6, c, cab(m)); continue; }
      const n = G.N[id]; if (f) { ride(Y, r, (ms - f.t) / 1e3 * pace()); continue; } n.p = n.ms == null ? 0 : (n.p + (ms - n.ms) / 1e3 * pace()) % T; n.ms = ms; ride(Y, r, n.p); }   // 지나온 거리를 쌓는다. 길 길이가 바뀌어도 열차가 건너뛰지 않는다
    if (!still && (ids.some(i => full(R.get(i))) || flash.length)) raf = requestAnimationFrame(live); else if (still && flash.length) { clearTimeout(G.ft); G.ft = setTimeout(kick, 1e3); }   // 도는 것이 없으면 그리기도 멈춘다
  }
  const kick = () => { if (!raf && on) raf = requestAnimationFrame(live); };

  function draw(force) {
    const box = $('#rail'); if (!box || !on) return; if (!M) { $('#r-cap').innerHTML = '<p>노선도 자료를 기다리고 있습니다</p>'; return; }
    let fresh = false; const shape = [M.back, M.want, M.edges.map(e => e[0] + e[1]), box.clientWidth, box.clientHeight, devicePixelRatio, ...all().map(n => n.id + mine(n.id).map(j => j.n).sort()), ...all().map(n => n.name)].join('|');
    if (shape !== sig) { if (!lay()) return; sig = shape; force = fresh = true; }
    if (force || Date.now() - lastTick > (M && [...jobs.values()].some(j => j.s === 'run') ? 1000 : 20000)) { lastTick = Date.now(); beads(); const f = document.activeElement?.dataset?.stop; words(); if (f) $(`#r-word [data-stop="${CSS.escape(f)}"]`)?.focus({ preventScroll: true }); }
    if (fresh) { cancelAnimationFrame(raf); live(performance.now()); } else if (force || (!dead() && !document.hidden && (flash.length || (!reduce.matches && G.jobs.some(b => jobs.get(b.job)?.s === 'run'))))) kick();   // 새로 놓으면 그림판이 비므로 열차를 그 자리에서 바로 그린다
  }

  /* ---------- 받는 자료 ---------- */
  function set(m) { if (!m?.jobs || !m.src) return; M = { ...m, edges: [...new Map((m.edges || []).map(e => [e[0] + '>' + e[1], e])).values()], want: Array.isArray(m.want) ? m.want.filter(Array.isArray) : [] }; const old = jobs; jobs = new Map(Object.entries(m.jobs)); for (const [n, o] of old) { const j = jobs.get(n); if (j && o.seen && (!j.end || Date.parse(o.seen) > Date.parse(j.end))) jobs.set(n, { ...j, s: o.s, start: o.start, end: o.end, skip: o.skip, seen: o.seen }); } if (pick && !all().some(n => n.id === pick)) shut(); if (on) { draw(true); if (opened) open(opened, true); } }   // 3초 소식이 지도 자료보다 새것이면 소식을 지킨다
  function beat(list) {   // [{job, phase: run|ok|skip|fail|oom, start, end}] 지금 도는 것과 방금 끝난 것. 목록에서 빠진 것은 끝난 지 오래된 것
    let hit = false;
    for (const x of list || []) { const j = jobs.get(x.job); if (!j) continue; const s = x.phase === 'run' ? 'run' : ['fail', 'oom'].includes(x.phase) ? 'bad' : 'rest', at = s === 'run' ? x.start : x.end;
      if (j.s === s && (s === 'run' ? j.start === x.start : j.end === x.end)) continue; if (j.end && Date.parse(s === 'run' ? x.start : x.end) < Date.parse(j.end)) continue;   // 늦게 온 옛 소식은 버린다
     
      if (s !== 'run' && j.s !== 'run' && clock() - Date.parse(x.end) < 15e3) flash.push({ job: x.job, t: performance.now() });   // 소식 사이에 시작해서 끝난 짧은 일은 열차 하나가 한 번 지나간다
      jobs.set(x.job, { ...j, s, start: s === 'run' ? x.start : null, end: x.end || j.end, skip: x.phase === 'skip', seen: at }); hit = true; }
    const now = new Set((list || []).map(x => x.job)); for (const [n, j] of jobs) if (j.s === 'run' && j.seen && !now.has(n)) { jobs.set(n, { ...j, s: 'rest', start: null, seen: null }); hit = true; }   // 할 일이 없어 그냥 끝난 작업은 소식에서 빠진다
    if (hit && on) { draw(true); if (opened) open(opened, true); }
  }
  function conn(at, ok) { const was = link.ok; link = { at, ok }; if (was !== ok && on) draw(true); }

  /* ---------- 누르면 ---------- */
  function open(id, again) {   // again: 열어 둔 사이에 작업이 바뀌어 글만 새로 쓴다
    const n = all().find(x => x.id === id) || (id === 'core' && M?.core); if (!n) return; const J = mine(id).sort((a, b) => ({ run: 0, bad: 1, late: 2, rest: 3 }[a.s] - { run: 0, bad: 1, late: 2, rest: 3 }[b.s]) || (Date.parse(b.end) || 0) - (Date.parse(a.end) || 0)), nm = i => all().find(x => x.id === i)?.name;
    const src = i => M.src.some(x => x.id === i), by = (k, f) => M.edges.filter(e => e[1 - k] === id && f(e[k])).map(e => [nm(e[k]), e[2]]), via = i => src(i) || M.back?.includes(i), not = (M.want || []).filter(e => e[0] === id && !M.edges.some(x => x[0] === id && x[1] === e[1]) && nm(e[1])).map(e => [nm(e[1]), e[2]]), pass = last(J), way = (t, L) => L.length ? `<h3>${t}</h3>${L.map(([a, b]) => `<p><b>${esc(a)}</b><span>${esc(b || '')}</span></p>`).join('')}` : '', W = { run: n.side === 'app' ? '만드는 중' : '도는 중', bad: '실패', late: '늦음', rest: '' };
    const d = $('#stopm') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'stopm' })), top = again && d.querySelector('.stopc')?.scrollTop, held = again && d.contains(document.activeElement); d.hidden = false; opened = id; if (!again) { pick = id === 'core' ? null : id; draw(true); }
    const row = j => `<li class="${esc(j.s)}"><i class="${esc(j.s)}"></i><b>${esc(j.t)}</b><span>${j.s === 'run' ? took(j.start).startsWith('방금') ? '방금 시작' : `${W.run} ${took(j.start)}` : [W[j.s], j.end ? `마지막 ${when(j.end)}` : '', Date.parse(j.next) > clock() ? `다음 ${when(j.next)}` : ''].filter(Boolean).join(', ')}</span></li>`;
    d.innerHTML = `<div class="mcard2 stopc" role="dialog" aria-labelledby="stoph"><div class="mhead"><div class="mht"><h2 id="stoph">${esc(n.name)}</h2><p class="msub">${esc(id === 'core' ? '들어온 자료를 모아 두고 나눠 쓰는 곳' : n.q || (n.side === 'src' ? '들어오는 자료' : ''))}</p></div>${/^(https?:\/\/|\/)/.test(n.url || '') ? `<a class="go" href="${esc(n.url)}">앱 열기</a>` : ''}<button type="button" class="mx">닫기</button></div>
      ${J.some(j => j.s === 'run') ? `<ul>${J.filter(j => j.s === 'run').map(row).join('')}</ul>` : ''}${pass ? `<p class="pass">마지막으로 지나간 때 <b>${when(pass)}</b></p>` : ''}${M.edges.some(e => e[0] === id || e[1] === id) || not.length ? `<div class="ways" data-textfit="off">${way('풀에서 꺼내 쓰는 것', by(0, via))}${way('다른 앱이 만든 것 가운데 읽는 것', by(0, i => !via(i)))}${way(via(id) ? '이것을 풀에서 꺼내 쓰는 곳' : '이것을 읽는 앱', by(1, () => true))}${way('아직 잇지 않은 곳', not)}</div><h3 class="jt">서버 작업</h3>` : ''}
      <ul>${J.filter(j => j.s !== 'run').map(row).join('')}</ul><p class="dn" aria-hidden="true">아래로 더 보기</p></div>`;
    place(); if (again) d.querySelector('.stopc').scrollTop = top; if (!again || held) d.querySelector('.mx').focus({ preventScroll: true });
  }
  function shut() { const d = $('#stopm'); if (!opened) return; const id = opened; opened = pick = null; if (d) d.hidden = true; if (on) { draw(true); $(`#r-word [data-stop="${CSS.escape(id)}"]`)?.focus({ preventScroll: true }); } }
  function more() { const c = $('#stopm .stopc'); c?.classList.toggle('end', c.scrollTop + c.clientHeight > c.scrollHeight - 6); }   // 남은 줄이 없으면 「아래로 더 보기」를 지운다
  function place() {   // 그림을 덮지 않게 그림의 왼쪽이나 오른쪽에, 자리가 없으면 아래에 연다
    const c = $('#stopm .stopc'); if (!c || !opened) return; const B = $('#mapbox').getBoundingClientRect(), W = innerWidth, H = innerHeight, side = B.left >= 240 ? 'left' : W - B.right >= 240 ? 'right' : '', h = Math.max(H - B.bottom - 18, Math.min(250, H * .32));
    c.classList.toggle('side', !!side); Object.assign(c.style, side ? { left: `${side === 'left' ? 10 : B.right + 10}px`, top: `${B.top}px`, width: `${(side === 'left' ? B.left : W - B.right) - 20}px`, height: `${B.height}px` } : { left: '10px', top: `${H - h - 8}px`, width: `${W - 20}px`, height: `${h}px` }); more(); c.onscroll = more;
  }
  function show(v) { on = v; if (!v) shut(); document.body.classList.toggle('rail', v); document.querySelectorAll('#seg button').forEach(b => b.setAttribute('aria-pressed', (b.dataset.v === 'rail') === v)); if (v) draw(true); }
  document.addEventListener('DOMContentLoaded', () => {
    $('#mapbox').insertAdjacentHTML('beforeend', '<div id="rail" aria-label="금융 노선도"><canvas id="r-cell"></canvas><canvas id="r-bead"></canvas><canvas id="r-live"></canvas><div id="r-key" class="wkey" data-textfit="off"></div><div id="r-word"></div><div id="r-cap" role="status" data-textfit="off"></div></div><div id="seg" role="group" aria-label="지도 고르기"><button type="button" data-v="home" aria-pressed="true">상황실</button><button type="button" data-v="rail" aria-pressed="false">금융 노선도</button></div>');
    $('#seg').addEventListener('click', e => { const b = e.target.closest('button'); if (b) show(b.dataset.v === 'rail'); });
    $('#rail').addEventListener('click', e => { const b = e.target.closest('[data-stop]'); if (b) b.dataset.stop === opened ? shut() : open(b.dataset.stop); });
    document.addEventListener('click', e => { if (e.target.closest('#stopm .mx')) shut(); }); document.addEventListener('keydown', e => { if (e.key === 'Escape') shut(); }); addEventListener('resize', place); addEventListener('scroll', place, { passive: true });
    setInterval(() => { if (on && !document.hidden) draw(); }, 500); document.addEventListener('visibilitychange', () => { if (!document.hidden) draw(true); });
    if (/[?&#]rail/.test(location.href)) show(true);
  });
  return { set, show, beat, live: conn };
})();
