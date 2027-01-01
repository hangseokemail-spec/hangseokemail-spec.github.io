/* 상황실 지도의 둘째 장, 금융 노선도(1/1 석스님 "세련된 과학 잡지 느낌으로", "지금 어떤 과정이 일어나고 있는지 색이나 움직이는 도형, 화살표로", 20:11 "길의 형태로 하자. 지하철도 좋고").
   지하철 노선도 한 장(22:03 "나무 모양 말고"): 자료마다 노선 하나가 환승역 「공동 데이터 풀」을 지나 그것을 쓰는 앱마다 선다. 짙은 순환선은 앱이 풀에서 꺼내 오고 만든 것을 돌려보내는 길이다. 노선 위의 작은 점 하나가 서버 작업 하나다.
   역, 노선, 정거장의 수는 자료(state.map, core/workroom/map_state.py)가 정한다. 여기에 앱이나 작업 이름을 적지 않는다(ICON은 그림만, 없으면 이름 첫 글자).
   움직이는 것은 지금 실제로 도는 작업의 열차뿐이다. 도는 것이 없으면 그림도 멈춘다. 꾸미는 움직임을 더하지 않는다(12/29 석스님 "뭐가 날라다니는데 그건 별로"). */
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
    const cap = $('#r-cap'); cap.classList.remove('short'); if (G.room < cap.offsetHeight * .86) cap.classList.add('short'); cap.style.scale = Math.min(1, G.room / (cap.offsetHeight || 1));   // 글자를 키워도 가운데 글이 순환선을 넘지 않게
    const T = [...L.querySelectorAll('.stn')].map(e => [e.classList.contains('inn'), e.querySelector('.tx')]), cross = () => { const B = T.map(([, e]) => [...e.children].map(k => k.getBoundingClientRect())); B.push(...['.wkey', '#seg', '#r-cap'].map(q => $(q)?.getBoundingClientRect()).filter(q => q?.width).map(q => [{ left: q.left, right: q.right, top: q.top - 6, bottom: q.bottom + 8 }])); const E = $('#rail').getBoundingClientRect(); return B.slice(0, T.length).flat().some(p => p.width && (p.left < E.left + 5 || p.right > E.right - 5)) || B.some((a, i) => i < T.length && B.slice(i + 1).some(b => a.some(p => b.some(q => p.left < q.right + 4 && q.left < p.right + 4 && p.top < q.bottom - 3 && q.top < p.bottom - 3)))); };
    const out = T.filter(x => !x[0]).map(x => x[1].querySelector('.nm')), tall = Math.max(...out.map(e => e.offsetHeight)); out.forEach(e => e.style.minHeight = tall + 'px');   // 이름이 두 줄인 역이 있으면 상태 글의 높이를 함께 맞춘다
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
    const Q = [V[0]]; for (let i = 1; i < V.length - 1; i++) { const [a, b, c] = [V[i - 1], V[i], V[i + 1]], A = Math.hypot(a[0] - b[0], a[1] - b[1]), B = Math.hypot(c[0] - b[0], c[1] - b[1]), q = Math.min(rad, A / 2, B / 2); if (q < .5) continue; const s = [lerp(b[0], a[0], q / A), lerp(b[1], a[1], q / A)], e = [lerp(b[0], c[0], q / B), lerp(b[1], c[1], q / B)]; for (let k = 0; k <= 10; k++) { const t = k / 10, u = 1 - t; Q.push([u * u * s[0] + 2 * u * t * b[0] + t * t * e[0], u * u * s[1] + 2 * u * t * b[1] + t * t * e[1]]); } }
    Q.push(V.at(-1)); const P = [Q[0]]; let left = 3; for (let i = 1; i < Q.length; i++) { let [x, y] = Q[i - 1], l = Math.hypot(Q[i][0] - x, Q[i][1] - y); while (l >= left) { const t = left / l; x = lerp(x, Q[i][0], t); y = lerp(y, Q[i][1], t); P.push([x, y]); l -= left; left = 3; } left -= l; } P.push(Q.at(-1)); return P;
  }
  const at = (P, s) => { const i = Math.max(0, Math.min(P.length - 1.001, s / 3)), k = Math.floor(i), a = P[k], b = P[k + 1] || a; return [lerp(a[0], b[0], i - k), lerp(a[1], b[1], i - k), Math.atan2(b[1] - a[1], b[0] - a[0])]; };
  const line = (c, P, w, col, a = 1) => { c.globalAlpha = a; c.strokeStyle = col; c.lineWidth = w; c.lineCap = c.lineJoin = 'round'; c.beginPath(); P.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.stroke(); c.globalAlpha = 1; };
  const mix = (h, k) => `rgb(${[1, 3, 5].map(i => Math.round(lerp(parseInt(h.slice(i, i + 2), 16), [248, 249, 250][(i - 1) / 2], k))).join()})`;   // 종이 쪽으로 옅게
  const shift = (V, d) => {   // 꺾인 길을 안쪽으로 d만큼 나란히 옮긴다(노선을 한 다발로 묶는다)
    V = V.filter((p, i) => !i || Math.hypot(p[0] - V[i - 1][0], p[1] - V[i - 1][1]) > 1e-6);   // 길이가 없는 마디는 방향을 셀 수 없다
    const S = V.slice(1).map((b, i) => { const a = V[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = [-(b[1] - a[1]) / l * d, (b[0] - a[0]) / l * d]; return [[a[0] + n[0], a[1] + n[1]], [b[0] + n[0], b[1] + n[1]]]; });
    return [S[0][0], ...S.slice(1).map(([c, e], i) => { const [a, b] = S[i], D = (b[0] - a[0]) * (e[1] - c[1]) - (b[1] - a[1]) * (e[0] - c[0]), t = Math.abs(D) < 1e-6 ? 1 : ((c[0] - a[0]) * (e[1] - c[1]) - (c[1] - a[1]) * (e[0] - c[0])) / D; return [lerp(a[0], b[0], t), lerp(a[1], b[1], t)]; }), S.at(-1)[1]];
  };
  const near = (P, q) => { let k = 0, m = 1e9; P.forEach((p, i) => { const e = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2; if (e < m) m = e, k = i; }); return k; };
  function lay() {   // 지하철 노선도처럼 놓는다(1/1 22:03 석스님 "이런 나무 모양 말고 지하철 노선도 같은 형태"). 노선 하나하나가 제 종점(자료)에서 떠나 환승역 「공동 데이터 풀」을 그대로 지나고, 쓰는 앱마다 선 뒤 마지막 앱에서 끝난다. 짙은 순환선은 그 안쪽에서 풀과 앱을 잇는다
    const box = $('#rail'), W = box.clientWidth, H = box.clientHeight; if (!W || !H || !M) return false;
    const D = Math.min(2, devicePixelRatio || 1), ph = W < 640, u = ph ? W / 390 : Math.min(W / 1000, H / 818), N = all(), d = ph ? 15 : 23 * Math.max(u, .85), w = ph ? 4.7 : 11 * u, g = w * (ph ? 1.36 : 1.4), lab = ph ? 34 : 46, low = !ph && H < 780, c0 = ph ? 12 : 30 * u;
    const used = a => M.edges.filter(e => e[1] === a.id && M.src.some(s => s.id === e[0])).length, S = N.filter(n => n.side === 'src'), A = N.filter(n => n.side === 'app').map((a, i) => [a, i]).sort((x, y) => used(y[0]) - used(x[0]) || x[1] - y[1]).map(x => x[0]), nS = S.length, nA = A.length;   // 여러 자료를 쓰는 앱이 풀에 가까워야 노선이 일찍 끝나 가벼워진다
    const reach = s => Math.max(-1, ...A.map((a, i) => M.edges.some(e => e[0] === s.id && e[1] === a.id) ? i : -1)), L = S.map(s => [s, reach(s)]).sort((a, b) => b[1] - a[1]), rt = nA % 2 ? 1 : Math.min(2, nA), tn = (nA - rt) / 2, far = i => d + w * 1.5 + L.filter(x => x[1] >= i).length * g;   // far: 그 앱까지 지나는 노선의 수만큼 역을 바깥에 둔다
    const er = Math.max(0, ...[...Array(rt).keys()].map(i => far(tn + i))), c1 = nA % 2, nR = Math.floor(nS / 2), nL = nS - nR;
    const half = ph ? L.slice(0, nR).map(([s]) => [s, A.findIndex(a => M.edges.some(e => e[0] === s.id && e[1] === a.id))]).sort((a, b) => a[1] - b[1]) : [], rows = ph ? [...half.map(([s, lo], k) => ({ s, lo, hi: nA - 1, k, off: k + 1, cw: 1 })), ...L.slice(nR).map(([s, hi], k) => ({ s, lo: 0, hi, k, off: nR + k + 1 }))] : L.map(([s, hi], k) => ({ s, lo: 0, hi, k, off: k + 1 }));   // 휴대폰은 오른쪽 자료가 순환선을 오른쪽으로, 왼쪽 자료가 왼쪽으로 돈다
    // 휴대폰의 풀은 좌우 두 다발이 내려오는 긴 승강장이다. 가운데로 모아 묶으면 병목이나 벌레 허리처럼 보인다(1/1 글자를 지우고 물은 답). xo: 맨 바깥 노선의 자리, 이름이 안쪽 노선에 닿지 않는 곳
    const ink = $('#r-cell').getContext('2d'), wide = t => (ink.font = '750 12.5px Pretendard,sans-serif', ink.measureText(t).width * .97), edge = (R, n) => Math.max(...R.map((r, j) => wide(r.s.name) - (n - j) * g)), xo = ph ? Math.min(W / 2 - nL * g - 16, Math.max(W / 2 - 62, 10 + d * 2 + 9 + Math.max(edge(rows.filter(r => !r.cw), nL), edge(rows.filter(r => r.cw), nR) - g))) : 0;
    const low0 = nR + L.slice(nR).filter(x => x[1] >= nA >> 1).length, hn = nA >> 1;   // 휴대폰 아래 앱까지 가는 노선의 수
    // 가로: 자료 역이 왼쪽, 노선 다발과 순환선이 가운데, 앱이 오른쪽과 위아래. 휴대폰: 좌우가 맞는 짜임. 자료 역이 위쪽 양옆, 풀이 팔각 순환선의 꼭대기, 앱이 순환선 양옆과 아래
    const sx = (ph ? 10 : 26) + d, lx = ph ? xo + nL * g : sx + d + 124 + c0 * .5 + w + nS * g, xr = ph ? W - xo - nR * g : 0, lj = ph ? 86 + nS * g : lx, R = ph ? W - 88 - nR * g : W - er - 104 + d - 8, sy = (ph ? 66 : low ? 70 : 88) + d;
    const B = H - (ph ? 14 : low ? 16 : 20 + lab) - d - (ph ? c1 ? d + w * 1.5 + low0 * g : w * 2 : tn ? far(0) : 0), T = ph ? sy : 88 + lab + d + (tn ? far(nA - 1) : 0), q = Math.min(ph ? 30 : 62 * u, (B - T) / 4), row = ph ? Math.max(41, Math.min(48, (H - 440) / 4.3)) : 0;
    const C = [ph ? W / 2 : lx - (nS - 1) / 2 * g - g / 2, ph ? sy + Math.max((nL - 1) * row + 50, (nR - .5) * row + 74) : Math.min(B - q - w * 2, Math.max(lerp(T, B, .76), sy + (nS - 1) * 56 + c0 + w * 1.5 + 8))], HW = ph ? W - xo * 2 + w * 3.4 : (nS + 1) * g + w * 1.5, HH = w * (ph ? 3.4 : 3), yj = C[1] + HH / 2 + w * 1.5, yl = yj + lx - lj;
    G = { W, H, D, u, C, HW, HH, ph, d, w, g, lx, xr, lj, yl, R, few: ph || C[1] - T < 330, room: ph ? B - yl - 68 - w * 2 : (C[1] - T) * .88 - w * 3, N: {}, buds: [] };
    for (const id of ['cell', 'bead', 'live']) { const c = $('#r-' + id); c.width = W * D; c.height = H * D; c.getContext('2d').setTransform(D, 0, 0, D, 0, 0); }
    $('#r-cell').getContext('2d').clearRect(0, 0, W, H);
    // 순환선은 풀에서 아래로 떠나 앱을 차례로 돌고 풀로 돌아온다
    const loopV = ph ? [[lx, C[1]], [lx, yj], [lj, yl], [lj, B - q], [lj + q, B], [R - q, B], [R, B - q], [R, yj + R - xr], [xr, yj], [xr, C[1]]] : [[lx, C[1]], [lx, B - q], [lx + q, B], [R - q, B], [R, B - q], [R, T + q], [R - q, T], [lx + q, T], [lx, T + q], [lx, C[1]]], loop = G.loop = road(loopV, w * 2); G.round = (loop.length - 1) * 3; G.out = HH / 2 + w * 8;   // 순환선이 풀 밖으로 나오는 자리
    const ya = i => lerp(yl + nR * g + 8, B - q, hn < 2 ? .5 : i / (hn - 1));   // 휴대폰 양옆 앱의 높이
    A.forEach((s, i) => { const bot = i < tn, top = i >= nA - tn, k0 = bot ? i : nA - 1 - i, f = (k0 + .5) / tn, a = lx + q * .5, b = R - q * .5, low1 = ph && c1 && i === hn;
      const on = ph ? low1 ? [(lj + R) / 2, B] : i < hn ? [lj, ya(i)] : [R, ya(nA - 1 - i)] : bot || top ? [lerp(a, b, f), bot ? B : T] : [R, lerp(B, T, (i - tn + 1) / (rt + 1))], left = on[0] === lj, out = ph ? low1 ? [on[0], B + d + w * 1.5 + low0 * g] : [left ? lj - nS * g - w - d - 3 : R + nR * g + w + d + 3, on[1]] : bot ? [on[0], B + far(i)] : top ? [on[0], T - far(i)] : [R + far(i), on[1]], k = near(loop, on);
      G.N[s.id] = { ...s, x: out[0], y: out[1], on, up: !bot, at: ph ? low1 ? 'at-rgt' : left ? 'at-top at-end' : 'at-top' : bot ? low ? 'at-rgt' : '' : top ? '' : 'at-top', k, s: k * 3, c: HUE.app[M.app.findIndex(x => x.id === s.id) % HUE.app.length], to: M.back?.includes(s.id) ? M.edges.filter(e => e[0] === s.id && M.app.some(a => a.id === e[1])).map(e => e[1]) : [], stops: [], runs: [] }; });
    // 노선마다 한 번만 꺾어 나란한 다발로 내려온다. 멀리 가는 노선이 순환선 바로 곁이라 짧은 노선이 끝나도 사이가 비지 않는다
    const r1 = Math.min(C[1] - HH / 2 - c0 - 8, Math.max(C[1] - HH / 2 - c0 - 74 * u, sy + (nS - 1) * (d * 2 + 16)));
    const Vr = [...loopV].reverse(), Vl = ph ? shift(loopV, nR * g) : loopV; if (ph) { Vl[0] = [lx, C[1]]; Vl[1] = [lx, yj]; if (Vl.length === loopV.length) Vl[2] = [Vl[2][0], yj + lx - Vl[2][0]]; }   // 왼쪽으로 도는 노선은 오른쪽에서 돌아오는 노선의 바깥을 지난다
    rows.forEach(({ s, lo, hi, k: i, off, cw }) => { const y = ph ? sy + row * (i + (cw ? .5 : 0)) : lerp(sy, r1, nS < 2 ? 0 : i / (nS - 1)), x = cw ? xr + off * g : lx - (i + 1) * g, x0 = cw ? W - sx : sx, P = road([[x0, y], [x + (cw ? c0 : -c0), y], [x, y + c0], [x, C[1]]], w * 2), n = G.N[s.id] = { ...s, x: x0, y, at: cw ? 'at-und at-end' : 'at-und', P, len: (P.length - 1) * 3, c: HUE.src[M.src.findIndex(x => x.id === s.id) % HUE.src.length], arms: [] };
      const to = A.filter(a => M.edges.some(e => e[0] === s.id && e[1] === a.id)).map(a => G.N[a.id]); if (!to.length) return; if (cw) to.reverse();
      const K = road(shift(cw ? Vr : Vl, cw ? -off * g : (i + 1) * g), w * 2), out = a => { const v = [a.x - a.on[0], a.y - a.on[1]], l = Math.hypot(...v); return [a.on[0] + v[0] / l * off * g, a.on[1] + v[1] / l * off * g]; };
      n.arms.push({ P: K.slice(0, near(K, out(to.at(-1))) + 1), to: to.map((a, r) => ({ id: a.id, r, len: near(K, out(a)) * 3 })) });
      A.slice(lo, hi + 1).forEach(a => { const t = G.N[a.id], p = out(t), z = near(K, p); (to.includes(t) ? t.stops : t.runs).push({ n, p, P: K.slice(Math.max(0, z - 7), z + 8) }); }); });
    { const c = $('#r-cap'), m = ph ? w * 1.6 : w * 2.5, l = ph ? lj : lx; Object.assign(c.style, { left: `${l + m}px`, width: `${R - l - m * 2}px`, right: 'auto', top: `${ph ? (yl + 60 + B) / 2 : lerp(T, C[1], .44)}px`, bottom: 'auto' }); }   // 지금 무엇이 오가는지는 빈자리에 적는다. 순환선 안쪽
    for (const n of Object.values(G.N)) { const J = mine(n.id).sort((a, b) => a.n < b.n ? -1 : 1), k = J.length, src = n.side === 'src', prev = src ? 0 : Math.max(HH / 2 + w * 1.5, ...A.map(a => G.N[a.id].s).filter(x => x < n.s).map(x => x + w * 1.6)), lo = src ? d + w * .9 : prev, hi = src ? n.len - HH / 2 - w * 1.2 : n.s - w * 1.6, gap = (hi - lo) / k; J.forEach((j, i) => G.buds.push({ job: j.n, id: n.id, e: at(src ? n.P : loop, lo + gap * (i + .5)), r: Math.min(w * .22, Math.abs(gap) * .26) })); }
    return true;
  }

  /* ---------- 상태 ---------- */
  function paint(X, n, c, k = 0, a = 1) {   // 자료 노선 하나: 들어오는 길과, 풀을 지나 쓰는 앱까지 가는 길
    for (const P of n.side === 'app' ? [G.loop] : [n.P, ...n.arms.map(x => x.P)]) { if (k) { line(X, P, G.w * 1.75, INK); line(X, P, G.w * 1.4, '#fff'); } line(X, P, G.w, c, a); }
  }
  const pill = (X, a, b, r, f) => line(X, [a, b], r * 2, f);
  function beads() {   // 노선과 역. 작업이 시작되거나 끝날 때와 1분마다 다시 칠한다
    const { W, H, w, g, C, HW, HH } = G, X = $('#r-bead').getContext('2d'), off = dead(), lit = linked(), L = Object.values(G.N), S = L.filter(n => n.side === 'src'), A = L.filter(n => n.side === 'app'); X.clearRect(0, 0, W, H);
    const tone = n => { const hot = !off && mine(n.id).some(j => j.s === 'run'); return hot ? n.c : mix(n.c, lit && !lit.has(n.id) ? .84 : .34); };
    X.fillStyle = '#eef3f8'; X.beginPath(); G.loop.forEach((p, i) => i ? X.lineTo(...p) : X.moveTo(...p)); if (!G.ph) X.fill();   // 가로는 순환선 안쪽에 옅은 바탕(휴대폰은 병처럼 보여 뺀다)
    line(X, G.loop, w * 1.4, lit && !(G.N[pick]?.side === 'app') ? '#ccd3dd' : '#8793a6');
    for (const n of S.filter(n => pick !== n.id).concat(S.filter(n => pick === n.id))) paint(X, n, tone(n), pick === n.id);   // 진한 색과 열차는 도는 작업만, 누른 역의 노선은 짙은 테두리
    for (const a of A) {   // 환승역: 서는 노선에는 그 노선색의 동그라미, 서지 않고 지나는 노선은 역 위로 그대로 지나간다
      const all = [...a.stops, ...a.runs], end = a.stops.length ? [a.on, ...a.stops.map(s => s.p)].sort((p, q) => Math.hypot(q[0] - a.x, q[1] - a.y) - Math.hypot(p[0] - a.x, p[1] - a.y))[0] : a.on, from = [a.x, a.y], dim = lit && !lit.has(a.id);
      pill(X, from, end, w * .92, '#f8f9fa'); pill(X, from, end, w * .76, dim ? '#a9b2c0' : INK); pill(X, from, end, w * .5, '#fff');
      for (const s of a.runs) line(X, s.P, w, tone(s.n));
      for (const s of [{ p: a.on, c: '#5b6880' }, ...a.stops.map(s => ({ p: s.p, c: tone(s.n), hot: tone(s.n) === s.n.c }))]) { X.fillStyle = s.c; X.beginPath(); X.arc(s.p[0], s.p[1], w * (s.hot ? .5 : .32), 0, 7); X.fill(); }
    }
    for (const b of G.buds) {
      const j = jobs.get(b.job), n = G.N[b.id]; if (!j) continue; const [x, y] = b.e, run = j.s === 'run' && !off, bad = j.s === 'bad', late = j.s === 'late', age = j.end && !j.skip && !bad ? (clock() - Date.parse(j.end)) / 6e4 : 1e9, a = age < AFTER ? 1 - age / AFTER : 0, big = run || bad || late;
      const dot = (r, f, al = 1) => { X.globalAlpha = al; X.fillStyle = f; X.beginPath(); X.arc(x, y, r, 0, 7); X.fill(); X.globalAlpha = 1; };
      if (big) { dot(w * .86, bad ? BAD : late ? LATE : n.c); dot(w * .56, bad ? BAD : '#fff'); } else if (a) { dot(w * .48, n.c); dot(w * .3, '#fff'); } else dot(b.r, '#fff');
      if (a && !big) dot(w * .16, n.c, .3 + .7 * a);
      if (bad) { const z = w * .32; X.strokeStyle = '#fff'; X.lineWidth = w * .19; X.beginPath(); X.moveTo(x - z, y - z); X.lineTo(x + z, y + z); X.moveTo(x + z, y - z); X.lineTo(x - z, y + z); X.stroke(); }
    }
    // 가장 큰 환승역: 공동 데이터 풀. 노선을 덮는 상자가 아니라 모든 노선이 서는 긴 승강장이다
    { const a = [C[0] - HW / 2 + HH / 2 - w * .9, C[1]], b = [C[0] + HW / 2 - HH / 2 + w * .9, C[1]], r = HH / 2; pill(X, a, b, r + w * .3, '#f8f9fa'); pill(X, a, b, r, off ? '#7b8494' : INK); pill(X, a, b, r - w * .42, '#fff');
      for (const [x, c, hot] of [[G.lx, '#5b6880'], ...(G.ph ? [[G.xr, '#5b6880']] : []), ...S.map(n => [n.P.at(-1)[0], tone(n), tone(n) === n.c])]) { X.fillStyle = c; X.beginPath(); X.arc(x, C[1], w * (hot ? .58 : .46), 0, 7); X.fill(); } }
  }
  function words() {   // 글: 칸 이름, 상태 한마디, 몸통의 수, 맨 아래 풀이
    const { ph, d, C, HW, HH } = G, off = dead(), runs = [...jobs].filter(([, v]) => v.s === 'run' && v.at.some(i => G.N[i])), L = $('#r-word');
    const say = (n, J) => { const st = off ? 'rest' : stateOf(J), run = J.filter(j => j.s === 'run').sort((a, b) => Date.parse(a.start) - Date.parse(b.start))[0], t = next(J); return st === 'run' ? ((d, t) => ph || d.startsWith('방금') ? t : `${t} ${d}`)(took(run.start), n.side === 'src' ? '받는 중' : '만드는 중') : st === 'bad' ? `${J.filter(j => j.s === 'bad').length}개 실패` : off ? '' : st === 'late' ? `${J.filter(j => j.s === 'late').length}개 늦음` : ago(J) != null ? `${ago(J) < 1 ? '방금' : ago(J) + '분 전'} ${n.side === 'src' ? '받음' : '만듦'}` : t ? `${day(t) === day(clock()) ? '다음 ' : ''}${when(t)}` : ''; };
    const cj = mine('core'), cs = { bad: cj.filter(j => j.s === 'bad').length, late: cj.filter(j => j.s === 'late').length }, rin = new Set(runs.filter(([, v]) => v.at.some(i => G.N[i]?.side === 'src')).map(x => x[0])).size, rout = runs.length - rin, nx0 = next([...jobs.values()].filter(j => j.at.some(i => G.N[i]))), two = runs.length ? `<span class="two">${rin ? `<i class="ci"><b>${rin}</b>${ph ? '받기' : '받는 중'}</i>` : ''}${rout ? `<i class="co"><b>${rout}</b>${ph ? '만들기' : '만드는 중'}</i>` : ''}</span>` : '';
    L.innerHTML = Object.values(G.N).map(n => { const J = mine(n.id), st = off ? 'rest' : stateOf(J), src = n.side === 'src', got = off || src ? [] : n.stops.map(s => s.n).filter(s => mine(s.id).some(j => j.s === 'run')).map(s => s.c);   // got: 지금 이 앱으로 오는 자료의 색
      return `<button type="button" class="stn ${n.at || (n.up ? 'inn' : 'outt')}${got.length ? ' get' : ''} s-${st}${pick ? pick === n.id ? ' on' : ' dim' : ''}" data-stop="${esc(n.id)}" style="--c:${n.c};${got.length ? `--got:conic-gradient(${got.map((c, i) => `${c} ${i / got.length * 360}deg ${(i + 1) / got.length * 360}deg`).join()});` : ""}left:${n.x}px;top:${n.y}px;--d:${d * 2}px;--w:${ph ? 92 : Math.round(G.W * .165)}px"><span class="disc">${ICON[n.id] ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[n.id]}"/></svg>` : `<b>${esc([...n.name][0])}</b>`}</span><span class="tx"><span class="nm">${esc(n.name).replace(/·/g, '·<wbr>')}</span><span class="ln">${esc(say(n, J))}</span></span></button>`; }).join('')
      + `<button type="button" class="core" data-stop="core" style="left:${ph ? G.lj + G.w * 1.6 : G.lx + G.w * 2.9}px;top:${ph ? G.yl + 32 : C[1]}px;width:${ph ? G.R - G.lj - G.w * 3.2 : G.R - G.lx - G.w * 5}px;height:${ph ? 60 : 92}px"><span class="cin"><strong>공동 데이터 풀</strong>${off ? '<em>끊김</em>' : cs.bad || cs.late ? `<em class="${cs.bad ? 'cb' : 'cl'}">풀을 살피는 일 ${cs.bad ? cs.bad + '개 실패' : cs.late + '개 늦음'}</em>${two}` : runs.length ? two : [...jobs.values()].some(j => j.s === 'run') ? '<em>받은 자료 살피는 중</em>' : (() => { const m = nx0 ? Math.max(1, Math.round((Date.parse(nx0) - clock()) / 6e4)) : 0; return `<em class="rs">지금은 쉼${m ? `, 다음 일 ${m}분 뒤` : ''}</em>`; })()}</span></button>`;
    const first = runs.sort((a, b) => Date.parse(b[1].start) - Date.parse(a[1].start)), nx = next([...jobs.values()].filter(j => j.at.some(i => G.N[i]))), nj = nx && [...jobs.values()].find(j => j.next === nx && j.at.some(i => G.N[i]));
    const line = j => { const n = G.N[j.at.find(i => G.N[i])], to = n.to || n.arms.flatMap(a => a.to.map(t => t.id)); return `<b style="--c:${n.c}">${esc(n.name)}</b> <span>${esc(j.t)}</span>${to.length ? `<small>${M.app.filter(a => to.includes(a.id)).map(a => `<i>${esc(a.name)}</i>`).join('')}</small>` : ''}`; };
    $('#r-cap').innerHTML = off ? `<p><b class="bad">소식이 끊겼습니다.</b> ${M.at ? `${when(link.at || M.at)}의 모습입니다` : ''}</p>` : first.length ? first.slice(0, G.few ? 1 : 2).map(([, j], i, L) => `<p>${line(j)}${i === L.length - 1 && first.length > L.length ? ` <em>외 ${first.length - L.length}가지</em>` : ''}</p>`).join('') : nj ? `<p>다음은 ${when(nx)}, ${line(nj)}</p>` : '';
    const J = [...jobs.values()], key = [['train', ph ? '오가는 중' : '지금 오가는 자료'], ...(ph ? [] : [['way', '자료가 가는 길']]), ['ring', ph ? '앱 순환선' : '앱이 도는 순환선'], ...(ph ? [] : [['bud', '서버 작업']])], seen = [['done', '방금 끝남', J.some(j => j.end && !j.skip && j.s !== 'bad' && clock() - Date.parse(j.end) < AFTER * 6e4)], ['late', '늦음', J.some(j => j.s === 'late')], ['bad', '실패', J.some(j => j.s === 'bad')]].filter(x => x[2]);
    $('#r-key').innerHTML = `<p>${key.map(([k, t]) => `<span><i class="${k}"></i>${t}</span>`).join('')}</p><p>${seen.map(([k, t]) => `<span><i class="${k}"></i>${t}</span>`).join('')}</p>`; $('#rail').classList.toggle('dead', off); $('#rail').classList.toggle('ph', ph); fit(L);
  }

  /* ---------- 움직임: 도는 작업의 길만 ---------- */
  function train(Y, P, len, s, c, a = 1) {   // 객차 셋. 머리 쪽에 화살표. 풀 안에 든 객차는 보이지 않는다
    const { w, C, HW, HH } = G, l = w * 2.3, h = w * 1.22;
    for (let k = 2; k >= 0; k--) { const q = s - k * (l + w * .2); if (q < 0 || q > len) continue; const [x, y, r] = at(P, q); if (Math.abs(x - C[0]) < HW / 2 + l * .45 && Math.abs(y - C[1]) < HH / 2 + l * .45) continue; Y.save(); Y.translate(x, y); Y.rotate(r); Y.globalAlpha = a;
      Y.fillStyle = c; Y.strokeStyle = '#fff'; Y.lineWidth = w * .56; Y.beginPath(); Y.roundRect(-l / 2, -h / 2, l, h, k ? h * .2 : [h * .2, h * .5, h * .5, h * .2]); Y.stroke(); Y.strokeStyle = INK; Y.lineWidth = w * .24; Y.fill(); Y.stroke(); Y.fillStyle = '#fff';
      if (k) Y.fillRect(-l * .3, -h * .17, l * .6, h * .34); else { Y.beginPath(); Y.moveTo(l * .32, 0); Y.lineTo(-l * .2, -h * .32); Y.lineTo(-l * .04, 0); Y.lineTo(-l * .2, h * .32); Y.fill(); }
      Y.restore(); }
  }
  // 자료의 열차는 풀까지 온 뒤, 그것을 쓰는 앱의 수만큼 같은 색 열차가 함께 떠나 저마다 제 역에 함께 닿는다(1/1 석스님 "동일한 색의 열차가 서버 들렀다가 동시에"). 가는 곳은 코드에서 확인한 이음(edges)뿐
  const STOP = 5, SLOT = 6, CAR = 8, slots = new Map();
  const edge = () => G.HH / 2;
  const trip = n => { const { w } = G; if (n.side === 'app') { const go = n.to.length ? G.round - n.s + Math.max(...n.to.map(i => G.N[i].s)) : n.s; return { all: go, every: w * 52 }; } const far = Math.max(0, ...n.arms.flatMap(a => a.to.map(t => t.len))) * .7, burst = STOP * w + far + w * 9; return { far, all: n.len + burst, every: Math.max(burst, w * 30) }; };
  function ride(Y, n, s, a = 1) {
    const { w } = G; if (n.side === 'app') { const x = n.to.length ? (n.s + s) % G.round : s; if (x <= G.round) train(Y, G.loop, G.round, x, n.c, a); return; }   // 앱의 열차는 순환선을 한 방향으로만 돈다
    if (s < n.len) return train(Y, n.P, n.len, s, n.c, a); const t = (s - n.len - w * STOP) / trip(n).far; if (t <= 0) return;
    for (const m of n.arms) for (const o of m.to) { const h = Math.min(o.len * .8, edge() + w * 3 + o.r * w * CAR); train(Y, m.P, (m.P.length - 1) * 3, lerp(h, o.len, Math.min(1, t)), n.c, a * Math.min(1, t * 12)); }
  }
  const pace = () => G.w * 9.5, last = n => trip(n).all / pace() * 1e3;
  function live(ms) {
    raf = 0; if (!on || !G) return; const { W, H, w } = G, Y = $('#r-live').getContext('2d'); Y.clearRect(0, 0, W, H);
    const off = dead() || document.hidden, still = reduce.matches, ids = new Set(off ? [] : G.buds.filter(b => jobs.get(b.job)?.s === 'run').map(b => b.id));
    flash = flash.filter(f => G.buds.some(b => b.job === f.job && ms - f.t < last(G.N[b.id])));
    const once = off ? [] : flash.flatMap(f => G.buds.filter(b => b.job === f.job && !ids.has(b.id)).map(b => [b.id, f.t]));
    for (const [id, t] of once) { const n = G.N[id], k = Math.min(1, (ms - t) / last(n)); paint(Y, n, n.c, 0, Math.max(0, Math.min(1, k * 20, (1 - k) * 6))); }
    for (const [id, t] of once) if (!still) ride(Y, G.N[id], (ms - t) / 1e3 * pace());   // 짧은 일은 열차가 한 번 지나간다
    for (const k of slots.keys()) if (!ids.has(k)) slots.delete(k);
    for (const id of ids) if (G.N[id].side === 'app' && !slots.has(id)) { const u = [...slots.values()]; slots.set(id, [...Array(u.length + 1).keys()].find(i => !u.includes(i))); }
    const Q = Math.max(SLOT, 1 + Math.max(0, ...slots.values())), P = G.round / Math.max(1, Math.min(Math.floor(G.round / (w * 52)), Math.floor(G.round / (Q * w * 8.6))));   // 간격이 순환선 한 바퀴를 똑 나누게 해서, 한 바퀴를 돌아온 열차가 다른 열차와 겹치지 않는다
    for (const id of ids) { const n = G.N[id], T = trip(n); n.t0 ??= ms;
      if (still) { if (n.side === 'src') { ride(Y, n, n.len * .6); ride(Y, n, n.len + w * STOP + T.far * .7); } else train(Y, G.loop, G.round, G.out + slots.get(id) * (G.round - G.out * 2 + w * 7) / (Q - 1), n.c); continue; }
      if (n.side === 'src') { for (let s = (ms - n.t0) / 1e3 * pace() % T.every; s < T.all; s += T.every) ride(Y, n, s); continue; }
      const go = ms / 1e3 * pace() + slots.get(id) * P / Q, a = n.to.length ? n.s : 0; for (let x = a + ((go - a) % P + P) % P; x < a + T.all; x += P) ride(Y, n, x - a); }   // 순환선의 열차는 모두 같은 빠르기로 자리를 나눠 달려 서로 겹치지 않는다
    if ((ids.size && !still) || (flash.length && !off)) raf = requestAnimationFrame(live);   // 도는 것이 없으면 그리기도 멈춘다
  }
  const kick = () => { if (!raf && on) raf = requestAnimationFrame(live); };

  function draw(force) {
    const box = $('#rail'); if (!box || !on) return; if (!M) { $('#r-cap').innerHTML = '<p>노선도 자료를 기다리고 있습니다</p>'; return; }
    let fresh = false; const shape = [M.back, M.edges.map(e => e[0] + e[1]), box.clientWidth, box.clientHeight, devicePixelRatio, ...all().map(n => n.id + mine(n.id).map(j => j.n).sort()), ...all().map(n => n.name)].join('|');
    if (shape !== sig) { if (!lay()) return; sig = shape; force = fresh = true; }
    if (force || Date.now() - lastTick > (M && [...jobs.values()].some(j => j.s === 'run') ? 1000 : 20000)) { lastTick = Date.now(); beads(); const f = document.activeElement?.dataset?.stop; words(); if (f) $(`#r-word [data-stop="${CSS.escape(f)}"]`)?.focus({ preventScroll: true }); }
    if (fresh) { cancelAnimationFrame(raf); live(performance.now()); } else if (force || (!dead() && !document.hidden && (flash.length || (!reduce.matches && G.buds.some(b => jobs.get(b.job)?.s === 'run'))))) kick();   // 새로 놓으면 그림판이 비므로 열차를 그 자리에서 바로 그린다
  }

  /* ---------- 받는 자료 ---------- */
  function set(m) { if (!m?.jobs || !m.src) return; M = m; const old = jobs; jobs = new Map(Object.entries(m.jobs)); for (const [n, o] of old) { const j = jobs.get(n); if (j && o.seen && (!j.end || Date.parse(o.seen) > Date.parse(j.end))) jobs.set(n, { ...j, s: o.s, start: o.start, end: o.end, skip: o.skip, seen: o.seen }); } if (pick && !all().some(n => n.id === pick)) shut(); if (on) { draw(true); if (opened) open(opened, true); } }   // 3초 소식이 지도 자료보다 새것이면 소식을 지킨다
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
    const from = M.edges.filter(e => e[1] === id).map(e => [nm(e[0]), e[2]]), to = M.edges.filter(e => e[0] === id).map(e => [nm(e[1]), e[2]]), way = (t, L) => L.length ? `<h3>${t}</h3>${L.map(([a, b]) => `<p><b>${esc(a)}</b><span>${esc(b || '')}</span></p>`).join('')}` : '', W = { run: n.side === 'app' ? '만드는 중' : '도는 중', bad: '실패', late: '늦음', rest: '' };
    const d = $('#stopm') || document.body.appendChild(Object.assign(document.createElement('div'), { id: 'stopm' })), top = again && d.querySelector('.stopc')?.scrollTop, held = again && d.contains(document.activeElement); d.hidden = false; opened = id; if (!again) { pick = id === 'core' ? null : id; draw(true); }
    const row = j => `<li class="${esc(j.s)}"><i class="${esc(j.s)}"></i><b>${esc(j.t)}</b><span>${j.s === 'run' ? took(j.start).startsWith('방금') ? '방금 시작' : `${W.run} ${took(j.start)}` : [W[j.s], j.end ? `마지막 ${when(j.end)}` : '', Date.parse(j.next) > clock() ? `다음 ${when(j.next)}` : ''].filter(Boolean).join(', ')}</span></li>`;
    d.innerHTML = `<div class="mcard2 stopc" role="dialog" aria-labelledby="stoph"><div class="mhead"><div class="mht"><h2 id="stoph">${esc(n.name)}</h2><p class="msub">${esc(id === 'core' ? '들어온 자료를 모아 두고 나눠 쓰는 곳' : n.q || (n.side === 'src' ? '들어오는 자료' : ''))}</p></div>${/^(https?:\/\/|\/)/.test(n.url || '') ? `<a class="go" href="${esc(n.url)}">앱 열기</a>` : ''}<button type="button" class="mx">닫기</button></div>
      ${J.some(j => j.s === 'run') ? `<ul>${J.filter(j => j.s === 'run').map(row).join('')}</ul>` : ''}${from.length || to.length ? `<div class="ways" data-textfit="off">${way('풀에서 꺼내 쓰는 것', from)}${way('이것을 꺼내 쓰는 곳', to)}</div><h3 class="jt">서버 작업</h3>` : ''}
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
