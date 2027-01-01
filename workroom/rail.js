/* 상황실 지도의 둘째 장, 금융 노선도(1/1 석스님 "세련된 과학 잡지 느낌으로", "지금 어떤 과정이 일어나고 있는지 색이나 움직이는 도형, 화살표로").
   신경세포 한 그림: 위쪽 가지 = 들어오는 자료, 몸통 = 서버, 아래 가지 = 앱. 가지에 달린 돌기 하나가 서버 작업 하나다.
   칸, 가지, 돌기의 수는 자료(state.map, core/workroom/map_state.py)가 정한다. 여기에 앱이나 작업 이름을 적지 않는다(ICON은 그림만, 없으면 이름 첫 글자).
   움직이는 것은 지금 실제로 도는 작업의 화살표뿐이다. 도는 것이 없으면 그림도 멈춘다. 꾸미는 움직임을 더하지 않는다(12/29 석스님 "뭐가 날라다니는데 그건 별로"). */
window.WRRail = (() => {
  const $ = s => document.querySelector(s), esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), lerp = (a, b, t) => a + (b - a) * t;
  const INK = '38,40,74', IN = '226,74,34', OUT = '0,132,120', BAD = '190,18,32', LATE = '#b9770a', AFTER = 30;   // 들어옴 주홍, 만듦 청록, 실패 빨강. 끝난 자국은 AFTER분에 걸쳐 옅어진다
  const ICON = {   // 24칸 선 그림
    s_text: 'M4 5h16v11H10l-4 4v-4H4zM8 9h8M8 12h5', s_rep: 'M6 3h9l4 4v14H6zM15 3v4h4M9 12h7M9 16h7', s_earn: 'M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM6 11a6 6 0 0 0 12 0M12 17v4M8 21h8', s_px: 'M7 4v4M7 16v4M5 8h4v8H5zM17 3v3M17 13v5M15 6h4v7h-4z',
    s_mac: 'M4 19 20 5M7.5 5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM16.5 14a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5z', s_big: 'M3 13c0-5 4-8 9-8 4 0 6 3 6 6 1 0 2-1 3-3 0 6-3 10-9 10-5 0-9-1-9-5zM8 11h.01M6 15c2 1 4 1 6 0',
    daily: 'M4 5h13v14H6a2 2 0 0 1-2-2zM17 9h3v8a2 2 0 0 1-2 2M7 9h7M7 12h7M7 15h4', brief: 'M5 4h14v16H5zM8 8h8M8 12h8M8 16h5', radar: 'M12 12 18 6M12 3a9 9 0 1 0 9 9M12 7.500a4.500 4.500 0 1 0 4.500 4.500', top100: 'M4 20h16M5 20v-7h4v7M10 20V5h4v15M15 20v-10h4v10', tech: 'M4 4v16h16M7 15l4-5 3 3 5-7',
    wealth: 'M4 8h15v11H4zM4 8l11-4v4M15 13h5v3h-5z' };
  let M = null, on = false, G = null, sig = '', raf = 0, jobs = new Map(), pick = null, link = { at: 0, ok: null }, lastTick = 0, flash = [], opened = null;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const hm = x => new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Seoul', hour: 'numeric', minute: '2-digit', hour12: false }).format(new Date(x)), day = x => new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Seoul' }).format(new Date(x));
  const clock = () => window.WR_FIXED || Date.now();
  const when = x => { const n = Math.round((Date.parse(day(x)) - Date.parse(day(clock()))) / 864e5); return `${{ '-1': '어제 ', 0: '', 1: '내일 ' }[n] ?? new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric' }).format(new Date(x)) + ' '}${hm(x)}`; };
  const took = x => { const s = Math.max(0, Math.round((clock() - Date.parse(x)) / 1e3)); return s < 60 ? `${s}초째` : s < 3600 ? `${Math.floor(s / 60)}분째` : `${Math.floor(s / 3600)}시간째`; };
  const rnd = s => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.codePointAt(0), 16777619); return () => { h = Math.imul(h ^ h >>> 15, 2246822507); h ^= h >>> 13; return (h >>> 0) / 4294967296; }; };   // 이름이 씨앗: 같은 칸은 늘 같은 모양으로 자란다
  // 기기가 글자를 키워도 가운데 글은 동그라미 안에, 칸 이름은 서로 안 겹치게 줄인다
  const fit = L => {
    const c = L.querySelector('.core'), t = c.firstChild, o = c.getBoundingClientRect(), r = o.width / 2, x = o.left + r, y = o.top + r; let far = 0;
    for (const e of t.querySelectorAll('em,b,i')) { const g = document.createRange(); g.selectNodeContents(e); for (const q of g.getClientRects()) for (const X of [q.left, q.right]) for (const Y of [q.top + 2, q.bottom - 2]) far = Math.max(far, Math.hypot(X - x, Y - y)); }
    if (far > r) t.style.transform = `scale(${(r / far).toFixed(3)})`;
    const T = [...L.querySelectorAll('.stn')].map(e => [e.classList.contains('inn'), e.querySelector('.tx')]), cross = () => { const B = T.map(([, e]) => [...e.children].map(k => k.getBoundingClientRect())); return B.some((a, i) => B.slice(i + 1).some(b => a.some(p => b.some(q => p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 3 && q.top < p.bottom - 3)))); };
    for (let k = .95; k > .7 && cross(); k -= .05) for (const [up, e] of T) { e.style.transformOrigin = up ? '50% 100%' : '50% 0'; e.style.scale = k; }
  };
  const all = () => M ? [...M.src.map(x => ({ ...x, side: 'src' })), ...M.app.map(x => ({ ...x, side: 'app' }))] : [];
  const mine = id => [...jobs].filter(([, v]) => v.at.includes(id)).map(([n, v]) => ({ n, ...v }));
  const dead = () => !M || !M.live || link.ok === false;
  const stateOf = J => J.some(j => j.s === 'run') ? 'run' : J.some(j => j.s === 'bad') ? 'bad' : J.some(j => j.s === 'late') ? 'late' : 'rest';
  const ago = J => { const m = J.filter(j => j.end && !j.skip && j.s !== 'bad').map(j => Math.floor((clock() - Date.parse(j.end)) / 6e4)).filter(x => x >= 0 && x < 30).sort((a, b) => a - b)[0]; return m ?? null; };
  const linked = () => { const n = pick && G.N[pick]; return n ? new Set([pick, ...M.edges.filter(e => n.side === 'app' ? e[1] === pick : e[0] === pick).map(e => n.side === 'app' ? e[0] : e[1])]) : null; };
  const gives = id => G.N[pick]?.side === 'app' && id !== pick && G.N[id].side === 'app';   // 누른 앱에 자료를 주는 다른 앱. 주는 길은 모두 주홍, 받는 길은 청록
  const next = J => J.map(j => j.next).filter(x => Date.parse(x) > clock()).sort((a, b) => Date.parse(a) - Date.parse(b))[0];

  /* ---------- 모양 ---------- */
  function curve(a, b, c, d, n, r, amp) { const L = [], f = r() * 6, g = r() * 6; for (let i = 0; i <= n; i++) { const t = i / n, u = 1 - t, e = Math.sin(Math.PI * t) * amp, q = k => u * u * u * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t * t * t * d[k]; L.push([q(0) + Math.sin(t * 9 + f) * e + Math.sin(t * 21 + g) * e * .35, q(1) + Math.cos(t * 8 + g) * e + Math.sin(t * 19 + f) * e * .35]); } return L; }
  function tube(c, P, w0, w1, fill, pw = 1, ox = 0, oy = 0, k = 1) {   // 몸통 쪽(w0)에서 끝(w1)으로 가늘어지는 관
    const A = [], B = [], n = P.length - 1;
    P.forEach((p, i) => { const q = P[Math.min(i + 1, n)], o = P[Math.max(i - 1, 0)], dx = q[0] - o[0], dy = q[1] - o[1], l = Math.hypot(dx, dy) || 1, w = lerp(w0, w1, (i / n) ** pw), x = p[0] + ox * w, y = p[1] + oy * w, h = w * k / 2; A.push([x - dy / l * h, y + dx / l * h]); B.push([x + dy / l * h, y - dx / l * h]); });
    c.beginPath(); A.concat(B.reverse()).forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); c.fillStyle = fill; c.fill();
  }
  function shadow(c, u, on) { c.shadowColor = on ? 'rgba(30,44,66,.22)' : 'transparent'; c.shadowBlur = on ? 9 * u * G.D : 0; c.shadowOffsetX = on ? 3 * u * G.D : 0; c.shadowOffsetY = on ? 7 * u * G.D : 0; }
  function limb(c, P, w0, w1, pw) {   // 가지 하나: 그림자, 몸, 왼쪽 위에서 드는 빛
    const u = G.u, g = c.createLinearGradient(P[0][0], P[0][1], P.at(-1)[0], P.at(-1)[1]); g.addColorStop(0, '#33435c'); g.addColorStop(.28, '#8597ae'); g.addColorStop(1, '#bccada');
    shadow(c, u, true); tube(c, P, w0, w1, g, pw); shadow(c, u, false);
    for (const [k, o, a] of [[.72, .07, .16], [.5, .13, .22], [.26, .19, .42]]) tube(c, P, w0, w1, `rgba(226,236,247,${a})`, pw, -o * .7, -o, k);
  }
  function grow() {   // 자료의 칸 수와 자리 크기로 세포를 한 번 키운다(칸이 바뀌거나 창 크기가 바뀔 때만)
    const box = $('#rail'), W = box.clientWidth, H = box.clientHeight; if (!W || !H || !M) return false;
    const D = Math.min(2, devicePixelRatio || 1), ph = W < 640, u = Math.min(W / 900, H / 818) * (ph ? 1.12 : 1), C = [W * .5, H * (ph ? .497 : .486)], R = (ph ? 104 : 92) * u, N = all(), top = ph ? 74 : 66, lab = ph ? 42 : 44, d = ph ? 17 : 27 * Math.max(u, .8);
    G = { W, H, D, u, C, R, ph, d, N: {}, buds: [] };
    for (const id of ['cell', 'bead', 'live']) { const c = $('#r-' + id); c.width = W * D; c.height = H * D; c.getContext('2d').setTransform(D, 0, 0, D, 0, 0); }
    const X = $('#r-cell').getContext('2d'); X.clearRect(0, 0, W, H);
    { const g = X.createRadialGradient(C[0], C[1], 0, C[0], C[1], Math.max(W, H) * .6); g.addColorStop(0, '#ffffff'); g.addColorStop(1, 'rgba(255,255,255,0)'); X.fillStyle = g; X.fillRect(0, 0, W, H); const r = rnd('종이'); for (let k = 0; k < W * H / 300; k++) { X.fillStyle = r() < .5 ? `rgba(70,66,120,${r() * .05})` : `rgba(255,255,255,${r() * .4})`; X.fillRect(r() * W, r() * H, 1 + r() * 1.5, 1); } }
    const arc = (L, y0, dip) => L.forEach((s, i) => { const n = L.length, m = Math.max(.5 / n, ph ? .088 : .09), t = n < 2 ? .5 : lerp(m, 1 - m, i / (n - 1)), k = Math.abs(t - .5) * 2; G.N[s.id] = { ...s, x: W * t, y: y0 + dip * k * k }; });
    arc(N.filter(n => n.side === 'src'), top + lab + d, H * (ph ? .1 : .115)); arc(N.filter(n => n.side === 'app'), H - (ph ? 42 : 74) - lab - d, -H * (ph ? .085 : .1));
    for (const n of Object.values(G.N)) {
      const r = rnd(n.id), src = n.side === 'src', dx = n.x - C[0], sg = src ? 1 : -1, tip = [n.x + (dx > 0 ? -1 : 1) * d * .25 * Math.min(1, Math.abs(dx) / 200), n.y + sg * d * .92], a = src ? Math.atan2(tip[1] - C[1], dx * 1.05) : Math.PI / 2 - dx / W * 1.5, s0 = [C[0] + Math.cos(a) * R * .8, C[1] + Math.sin(a) * R * .8];
      const P = src ? curve(s0, [lerp(s0[0], tip[0], .5), lerp(s0[1], tip[1], .42)], [tip[0], tip[1] + H * .085], tip, 90, r, 5 * u) : curve(s0, [lerp(C[0], n.x, .18), C[1] + R + H * .07], [n.x, C[1] + R + H * .055], tip, 90, r, 5 * u);
      n.P = P; limb(X, P, (src ? 32 : 25) * u, 5.5 * u, .5);
      const J = mine(n.id).sort((p, q) => p.n < q.n ? -1 : 1), lo = Math.max(J.length > 12 ? .3 : .44, P.findIndex(p => Math.hypot(p[0] - C[0], p[1] - C[1]) > R * 1.3) / 90), hi = .95, big = ph ? 1.12 : 1;
      J.forEach((j, i) => { const t = lerp(hi, lo, J.length < 2 ? .3 : i / (J.length - 1)), k = Math.round(t * 90), p = P[k], q = P[Math.min(k + 1, 90)], o = P[Math.max(k - 1, 0)], an = Math.atan2(q[1] - o[1], q[0] - o[0]) + (i % 2 ? 1 : -1) * (1.05 + r() * .3), l = ([19, 31, 25, 37][(i >> 1) % 4] + r() * 5) * u * (ph ? 1.15 : 1), e = [Math.max(8, Math.min(W - 8, p[0] + Math.cos(an) * l)), p[1] + Math.sin(an) * l];
        const Q = curve(p, [lerp(p[0], e[0], .35), lerp(p[1], e[1], .3)], [lerp(p[0], e[0], .7) + (r() - .5) * 5 * u, lerp(p[1], e[1], .6)], e, 10, r, 1.4 * u); limb(X, Q, 5 * u, 2.2 * u, 1); G.buds.push({ job: j.n, id: n.id, src, e, Q, k, r: 5.2 * u * big }); });
    }
    const r = rnd('몸통'), pts = Array.from({ length: 72 }, (_, i) => { const a = i / 72 * 2 * Math.PI; return [C[0] + Math.cos(a) * R * (1 + .045 * Math.sin(a * 3 + 1) + .025 * Math.sin(a * 7)), C[1] + Math.sin(a) * R * (1.02 + .04 * Math.cos(a * 2 + 2))]; }), shape = () => { X.beginPath(); pts.forEach((p, i) => i ? X.lineTo(p[0], p[1]) : X.moveTo(p[0], p[1])); X.closePath(); };
    const g = X.createRadialGradient(C[0] - R * .4, C[1] - R * .45, R * .1, C[0], C[1], R * 1.15); g.addColorStop(0, '#8fa3bd'); g.addColorStop(.5, '#43566f'); g.addColorStop(1, '#1f2c40'); shadow(X, u * 1.6, true); X.fillStyle = g; shape(); X.fill(); shadow(X, u, false);
    X.save(); shape(); X.clip(); for (let i = 0; i < 300; i++) { const a = r() * 6.28, q = R * (.68 + r() * .36), l = (4 + r() * 9) * u; X.strokeStyle = r() < .55 ? `rgba(222,234,246,${.1 + r() * .22})` : `rgba(26,26,58,${.1 + r() * .25})`; X.lineWidth = 1.1 * u; X.beginPath(); X.arc(C[0], C[1], q, a, a + l / q); X.stroke(); } X.restore();
    const nu = X.createRadialGradient(C[0] - R * .2, C[1] - R * .25, 2, C[0], C[1], R * .68); nu.addColorStop(0, '#fffdf7'); nu.addColorStop(.7, '#f3f6f9'); nu.addColorStop(1, '#c3d0de'); X.fillStyle = nu; X.beginPath(); X.arc(C[0], C[1], R * .64, 0, 7); X.fill(); X.strokeStyle = '#1f2c40'; X.lineWidth = 1.6 * u; X.stroke();
    for (const b of G.buds) { const P = G.N[b.id].P; b.path = b.src ? [...P].reverse() : P; const L = b.len = [0]; for (let i = 1; i < b.path.length; i++) L.push(L[i - 1] + Math.hypot(b.path[i][0] - b.path[i - 1][0], b.path[i][1] - b.path[i - 1][1])); }
    return true;
  }

  /* ---------- 상태 ---------- */
  function beads() {   // 돌기마다 상태. 작업이 시작되거나 끝날 때와 1분마다 다시 칠한다
    const { W, H, u } = G, X = $('#r-bead').getContext('2d'), off = dead(); X.clearRect(0, 0, W, H);
    const lit = linked();
    if (lit) {   // 누른 칸과 실제로 이어진 가지만 물든다
      for (const id of lit) if (G.N[id]) { const s = G.N[id].side === 'src'; tube(X, G.N[id].P, (s ? 32 : 25) * u, 5.5 * u, `rgba(${s || gives(id) ? IN : OUT},.9)`, .5); }
    }
    if (!off) for (const n of Object.values(G.N)) { if (pick || !mine(n.id).some(j => j.s === 'run')) continue; const sr = n.side === 'src', h = sr ? IN : OUT, w = (sr ? 32 : 25) * u; tube(X, n.P, w, 5.5 * u, `rgb(${h})`, .5); for (const [k, o, a] of [[.66, .1, .14], [.3, .2, .3]]) tube(X, n.P, w, 5.5 * u, `rgba(255,255,255,${a})`, .5, -o * .7, -o, k); }
    for (const b of G.buds) {
      const j = jobs.get(b.job); if (!j) continue; const h = b.src ? IN : OUT, [x, y] = b.e, run = j.s === 'run' && !off, bad = j.s === 'bad', age = j.end && !j.skip && !bad ? (clock() - Date.parse(j.end)) / 6e4 : 1e9, a = age < AFTER ? 1 - age / AFTER : 0;
      const halo = (k, al, q) => { X.fillStyle = `rgba(${q},${al})`; X.beginPath(); X.arc(x, y, b.r * k, 0, 7); X.fill(); };
      if (run) { halo(3.1, .2, h); tube(X, [...b.Q], 5 * u, 3 * u, `rgba(${h},1)`); } else if (bad) { halo(2.7, .2, BAD); tube(X, b.Q, 5 * u, 3 * u, `rgba(${BAD},1)`); } else if (a) halo(2, .1 + .2 * a, h);
      const g = X.createRadialGradient(x - b.r * .35, y - b.r * .4, 0, x, y, b.r), q = bad ? BAD : run ? h : '120,139,163'; g.addColorStop(0, '#fff'); g.addColorStop(.42, `rgb(${q})`); g.addColorStop(1, `rgb(${q})`); X.globalAlpha = 1; X.fillStyle = g; X.beginPath(); X.arc(x, y, b.r, 0, 7); X.fill();
      if (a && !run) { X.fillStyle = `rgba(${h},${.35 + .65 * a})`; X.beginPath(); X.arc(x, y, b.r, 0, 7); X.fill(); X.fillStyle = 'rgba(255,255,255,.75)'; X.beginPath(); X.arc(x - b.r * .35, y - b.r * .35, b.r * .28, 0, 7); X.fill(); }
      if (bad) { X.strokeStyle = '#fff'; X.lineWidth = 1.8 * u; const z = b.r * .42; X.beginPath(); X.moveTo(x - z, y - z); X.lineTo(x + z, y + z); X.moveTo(x + z, y - z); X.lineTo(x - z, y + z); X.stroke(); }
      if (j.s === 'late') { X.strokeStyle = LATE; X.lineWidth = 2 * u; X.beginPath(); X.arc(x, y, b.r + 3.4 * u, 0, 7); X.stroke(); }
    }
  }
  function words() {   // 글: 칸 이름, 상태 한마디, 몸통의 수, 맨 아래 풀이
    const { ph, d, C, R } = G, off = dead(), runs = [...jobs].filter(([, v]) => v.s === 'run' && v.at.some(i => G.N[i])), L = $('#r-word');
    const say = (n, J) => { const st = off ? 'rest' : stateOf(J), run = J.filter(j => j.s === 'run').sort((a, b) => Date.parse(a.start) - Date.parse(b.start))[0], t = next(J); return st === 'run' ? `${n.side === 'src' ? '받는 중' : '만드는 중'}${ph ? '' : ` ${took(run.start)}`}` : st === 'bad' ? `${J.filter(j => j.s === 'bad').length}개 실패` : off ? '' : st === 'late' ? `${J.filter(j => j.s === 'late').length}개 늦음` : ago(J) != null ? `${ago(J) < 1 ? '방금' : ago(J) + '분 전'} ${n.side === 'src' ? '받음' : '만듦'}` : t ? `${day(t) === day(clock()) ? '다음 ' : ''}${when(t)}` : ''; };
    const cj = mine('core'), cs = { bad: cj.filter(j => j.s === 'bad').length, late: cj.filter(j => j.s === 'late').length }, rin = new Set(runs.filter(([, v]) => v.at.some(i => G.N[i]?.side === 'src')).map(x => x[0])).size, rout = runs.length - rin, nx0 = next([...jobs.values()].filter(j => j.at.some(i => G.N[i]))), two = runs.length ? `<span class="two">${rin ? `<i class="ci"><b>${rin}</b>${ph ? '받기' : '받는 중'}</i>` : ''}${rout ? `<i class="co"><b>${rout}</b>${ph ? '만들기' : '만드는 중'}</i>` : ''}</span>` : '';
    L.innerHTML = Object.values(G.N).map(n => { const J = mine(n.id), st = off ? 'rest' : stateOf(J), src = n.side === 'src';
      return `<button type="button" class="stn ${src ? 'inn' : 'outt'} s-${st}${pick ? pick === n.id ? ' on' : ' dim' : ''}" data-stop="${esc(n.id)}" style="left:${n.x}px;top:${n.y}px;--d:${d * 2}px;--w:${Math.floor(G.W / Math.max(src ? M.src.length : M.app.length, 3)) - 2}px"><span class="disc">${ICON[n.id] ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[n.id]}"/></svg>` : `<b>${esc([...n.name][0])}</b>`}</span><span class="tx"><span class="nm">${esc(n.name).replace(/·/g, '·<wbr>')}</span><span class="ln">${esc(say(n, J))}</span></span></button>`; }).join('')
      + `<button type="button" class="core" data-stop="core" style="left:${C[0]}px;top:${C[1]}px;width:${R * 1.3}px;height:${R * 1.3}px"><span class="cin">${off ? '<em>끊김</em>' : cs.bad || cs.late ? `<em class="${cs.bad ? 'cb' : 'cl'}">${!runs.length ? '서버가<br>살피는 일<br>' : ph ? '' : '살피는 일<br>'}${cs.bad ? cs.bad + '개 실패' : cs.late + '개 늦음'}</em>${two}` : runs.length ? two : [...jobs.values()].some(j => j.s === 'run') ? '<em>받은 자료<br>살피는 중</em>' : (() => { const m = nx0 ? Math.max(1, Math.round((Date.parse(nx0) - clock()) / 6e4)) : 0; return `<em>지금은 쉼</em>${m ? `<b class="sm">${m}분 뒤</b><em>다음 일</em>` : ''}`; })()}</span></button>`;
    fit(L);
    const first = runs.sort((a, b) => Date.parse(b[1].start) - Date.parse(a[1].start)), nx = next([...jobs.values()].filter(j => j.at.some(i => G.N[i]))), nj = nx && [...jobs.values()].find(j => j.next === nx && j.at.some(i => G.N[i]));
    const name = j => G.N[j.at.find(i => G.N[i])]?.name, line = j => `<b class="${G.N[j.at.find(i => G.N[i])]?.side === 'src' ? 'inn' : 'outt'}">${esc(name(j))}</b> ${esc(j.t)}`;
    $('#r-cap').innerHTML = off ? `<p><b class="bad">소식이 끊겼습니다.</b> ${M.at ? `${when(link.at || M.at)}의 모습입니다` : ''}</p>` : first.length ? first.slice(0, ph ? 1 : 2).map(([, j], i, L) => `<p>${line(j)}${i === L.length - 1 && first.length > L.length ? ` <em>외 ${first.length - L.length}가지</em>` : ''}</p>`).join('') : nj ? `<p>다음은 ${when(nx)}, ${line(nj)}</p>` : '';
    const J = [...jobs.values()], key = [['in', G.ph ? '받는 중' : '들어오는 자료'], ['out', G.ph ? '만드는 중' : '만들어지는 앱']], seen = [['done', '방금 끝남', J.some(j => j.end && !j.skip && j.s !== 'bad' && clock() - Date.parse(j.end) < AFTER * 6e4)], ['late', '늦음', J.some(j => j.s === 'late')], ['bad', '실패', J.some(j => j.s === 'bad')]].filter(x => x[2]);
    $('#r-key').innerHTML = `<p>${key.map(([k, t]) => `<span><i class="${k}"></i>${t}</span>`).join('')}</p><p>${seen.map(([k, t]) => `<span><i class="${k}"></i>${k === 'done' ? '<i class="done d2"></i>' : ''}${t}</span>`).join('')}</p>`; $('#rail').classList.toggle('dead', off);
  }

  /* ---------- 움직임: 도는 작업의 길만 ---------- */
  function live(ms) {
    raf = 0; if (!on || !G) return; const { W, H, u, ph } = G, Y = $('#r-live').getContext('2d'); Y.clearRect(0, 0, W, H);
    flash = flash.filter(f => ms - f.t < 2600);
    const B = dead() || document.hidden ? [] : G.buds.filter(b => jobs.get(b.job)?.s === 'run').concat(flash.flatMap(f => G.buds.filter(b => b.job === f.job).map(b => ({ ...b, once: f.t })))), still = reduce.matches, lit = linked();
    for (const b of B) { if (lit && (!lit.has(b.id) || gives(b.id))) continue;   // 칸을 눌러 본 동안에는 이어진 길만 움직인다
     
      const P = b.path, L = b.len, T = L.at(-1), h = b.src ? IN : OUT, at = s => { let i = 1; while (i < L.length - 1 && L[i] < s) i++; const t = (s - L[i - 1]) / (L[i] - L[i - 1] || 1); return [lerp(P[i - 1][0], P[i][0], t), lerp(P[i - 1][1], P[i][1], t)]; };
      if (b.once) { const k = Math.min(1, (ms - b.once) / 200, (2600 - ms + b.once) / 700); tube(Y, G.N[b.id].P, (b.src ? 32 : 25) * u, 5.5 * u, `rgba(${h},${Math.max(0, k) * .9})`, .5); }   // 짧은 일도 지나가는 동안 가지를 통째로 물들인다
      Y.lineCap = Y.lineJoin = 'round'; Y.strokeStyle = `rgba(${h},.34)`; Y.lineWidth = 5 * u; Y.beginPath(); P.forEach((p, i) => i ? Y.lineTo(p[0], p[1]) : Y.moveTo(p[0], p[1])); Y.stroke();
      const gap = (ph ? 78 : 104) * u, v = 120 * u, z = (ph ? 15 : 12.5) * u, len = gap * .62, go = still ? gap * .5 : ms / 1e3 * v, list = b.once ? [(ms - b.once) / 1e3 * v * 1.6] : Array.from({ length: Math.ceil(T / gap) + 1 }, (_, i) => go % gap + i * gap);
      for (const s of list) { if (s > T || s < z) continue; const fade = Math.min(1, s / (30 * u), (T - s) / (16 * u) + .25), p = at(s), q = at(Math.max(0, s - 7 * u)), a = Math.atan2(p[1] - q[1], p[0] - q[0]);
        for (let i = 9; i > 0; i--) { const t0 = at(Math.max(0, s - z * .6 - len * i / 9)), t1 = at(Math.max(0, s - z * .6 - len * (i - 1) / 9)); Y.strokeStyle = `rgba(255,255,255,${fade * .75 * (1 - i / 10)})`; Y.lineWidth = lerp(6, 1.5, i / 9) * u; Y.beginPath(); Y.moveTo(t0[0], t0[1]); Y.lineTo(t1[0], t1[1]); Y.stroke(); }
        Y.save(); Y.translate(p[0], p[1]); Y.rotate(a); Y.globalAlpha = Math.max(0, fade); Y.fillStyle = '#fff'; Y.strokeStyle = `rgb(${h})`; Y.lineWidth = 4.5 * u; Y.beginPath(); Y.moveTo(z, 0); Y.lineTo(-z * .8, -z * .86); Y.lineTo(-z * .38, 0); Y.lineTo(-z * .8, z * .86); Y.closePath(); Y.stroke(); Y.fill(); Y.restore(); }
    }
    if (B.length && !(still && !flash.length)) raf = requestAnimationFrame(live);   // 도는 것이 없으면 그리기도 멈춘다
  }
  const kick = () => { if (!raf && on) raf = requestAnimationFrame(live); };

  function draw(force) {
    const box = $('#rail'); if (!box || !on) return; if (!M) { $('#r-cap').innerHTML = '<p>노선도 자료를 기다리고 있습니다</p>'; return; }
    const shape = [box.clientWidth, box.clientHeight, devicePixelRatio, ...all().map(n => n.id + mine(n.id).map(j => j.n).sort()), ...all().map(n => n.name)].join('|');
    if (shape !== sig) { if (!grow()) return; sig = shape; force = true; }
    if (force || Date.now() - lastTick > (M && [...jobs.values()].some(j => j.s === 'run') ? 1000 : 20000)) { lastTick = Date.now(); beads(); const f = document.activeElement?.dataset?.stop; words(); if (f) $(`#r-word [data-stop="${CSS.escape(f)}"]`)?.focus({ preventScroll: true }); }
    kick();
  }

  /* ---------- 받는 자료 ---------- */
  function set(m) { if (!m?.jobs || !m.src) return; M = m; const old = jobs; jobs = new Map(Object.entries(m.jobs)); for (const [n, o] of old) { const j = jobs.get(n); if (j && o.seen && (!j.end || Date.parse(o.seen) > Date.parse(j.end))) jobs.set(n, { ...j, s: o.s, start: o.start, end: o.end, skip: o.skip, seen: o.seen }); } if (pick && !all().some(n => n.id === pick)) shut(); if (on) { draw(true); if (opened) open(opened, true); } }   // 3초 소식이 지도 자료보다 새것이면 소식을 지킨다
  function beat(list) {   // [{job, phase: run|ok|skip|fail|oom, start, end}] 지금 도는 것과 방금 끝난 것. 목록에서 빠진 것은 끝난 지 오래된 것
    let hit = false;
    for (const x of list || []) { const j = jobs.get(x.job); if (!j) continue; const s = x.phase === 'run' ? 'run' : ['fail', 'oom'].includes(x.phase) ? 'bad' : 'rest', at = s === 'run' ? x.start : x.end;
      if (j.s === s && (s === 'run' ? j.start === x.start : j.end === x.end)) continue; if (s !== 'run' && j.end && Date.parse(x.end) < Date.parse(j.end)) continue;
      if (s !== 'run' && j.s !== 'run' && clock() - Date.parse(x.end) < 15e3) flash.push({ job: x.job, t: performance.now() });   // 소식 사이에 시작해서 끝난 짧은 일은 화살표 하나가 한 번 지나간다
      jobs.set(x.job, { ...j, s, start: s === 'run' ? x.start : null, end: x.end || j.end, skip: x.phase === 'skip', seen: at }); hit = true; }
    const now = new Set((list || []).map(x => x.job)); for (const [n, j] of jobs) if (j.s === 'run' && j.seen && !now.has(n)) { jobs.set(n, { ...j, s: 'rest', start: null, seen: null }); hit = true; }   // 할 일이 없어 그냥 끝난 작업은 소식에서 빠진다
    if (hit && on) { draw(true); if (opened) open(opened, true); }
  }
  function conn(at, ok) { const was = link.ok; link = { at, ok }; if (was !== ok && on) draw(true); }

  /* ---------- 누르면 ---------- */
  function open(id, again) {   // again: 열어 둔 사이에 작업이 바뀌어 글만 새로 쓴다
    const n = all().find(x => x.id === id) || (id === 'core' && M?.core); if (!n) return; const J = mine(id).sort((a, b) => ({ run: 0, bad: 1, late: 2, rest: 3 }[a.s] - { run: 0, bad: 1, late: 2, rest: 3 }[b.s]) || (Date.parse(b.end) || 0) - (Date.parse(a.end) || 0)), nm = i => all().find(x => x.id === i)?.name;
    const from = M.edges.filter(e => e[1] === id).map(e => nm(e[0])), to = M.edges.filter(e => e[0] === id).map(e => nm(e[1])), W = { run: n.side === 'app' ? '만드는 중' : '도는 중', bad: '실패', late: '늦음', rest: '' };
    const d = $('#stopm') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'stopm' })), top = again && d.querySelector('.stopc')?.scrollTop, held = again && d.contains(document.activeElement); d.hidden = false; opened = id; if (!again) { pick = id === 'core' ? null : id; draw(true); }
    d.innerHTML = `<div class="mcard2 stopc" role="dialog" aria-labelledby="stoph"><div class="mhead"><div class="mht"><h2 id="stoph">${esc(n.name)}</h2><p class="msub">${esc(id === 'core' ? '받은 자료를 모아 두고 살피는 곳' : n.q || (n.side === 'src' ? '들어오는 자료' : ''))}</p></div>${n.url ? `<a class="go" href="${esc(n.url)}">앱 열기</a>` : ''}<button type="button" class="mx">닫기</button></div>
      ${from.length || to.length ? `<div class="ways" data-textfit="off">${from.length ? `<p><i class="in"></i><span>${from.map(esc).join(', ')}에서 받음</span></p>` : ''}${to.length ? `<p><i class="out"></i><span>${to.map(esc).join(', ')}에 넘김</span></p>` : ''}</div>` : ''}
      <ul>${J.map(j => `<li class="${j.s}"><i class="${j.s}"></i><b>${esc(j.t)}</b><span>${j.s === 'run' ? `${W.run} ${took(j.start)}` : [W[j.s], j.end ? `마지막 ${when(j.end)}` : '', Date.parse(j.next) > clock() ? `다음 ${when(j.next)}` : ''].filter(Boolean).join(', ')}</span></li>`).join('')}</ul><p class="dn" aria-hidden="true">아래로 더 보기</p></div>`;
    place(); if (again) d.querySelector('.stopc').scrollTop = top; if (!again || held) d.querySelector('.mx').focus({ preventScroll: true });
  }
  function shut() { const d = $('#stopm'); if (!opened) return; const id = opened; opened = pick = null; if (d) d.hidden = true; if (on) { draw(true); $(`#r-word [data-stop="${CSS.escape(id)}"]`)?.focus({ preventScroll: true }); } }
  function more() { const c = $('#stopm .stopc'); c?.classList.toggle('end', c.scrollTop + c.clientHeight > c.scrollHeight - 6); }   // 남은 줄이 없으면 「아래로 더 보기」를 지운다
  function place() {   // 물든 가지를 덮지 않게 그림의 왼쪽이나 오른쪽에, 자리가 없으면 아래에 연다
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
