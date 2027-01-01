/* 상황실 지도의 둘째 장, 금융 노선도(1/1 석스님 "세련된 과학 잡지 느낌으로", "지금 어떤 과정이 일어나고 있는지 색이나 움직이는 도형, 화살표로", 20:11 "길의 형태로 하자. 지하철도 좋고").
   지하철 노선도 한 장: 위쪽 역 = 들어오는 자료, 가운데 환승역 = 서버, 아래 역 = 앱. 노선 위의 작은 정거장 하나가 서버 작업 하나다.
   역, 노선, 정거장의 수는 자료(state.map, core/workroom/map_state.py)가 정한다. 여기에 앱이나 작업 이름을 적지 않는다(ICON은 그림만, 없으면 이름 첫 글자).
   움직이는 것은 지금 실제로 도는 작업의 열차뿐이다. 도는 것이 없으면 그림도 멈춘다. 꾸미는 움직임을 더하지 않는다(12/29 석스님 "뭐가 날라다니는데 그건 별로"). */
window.WRRail = (() => {
  const $ = s => document.querySelector(s), esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])), lerp = (a, b, t) => a + (b - a) * t;
  const BAD = '#be1220', LATE = '#b9770a', INK = '#1f2c40', AFTER = 30;   // 실패 빨강, 늦음 호박색. 끝난 자국은 AFTER분에 걸쳐 옅어진다
  const HUE = { src: ['#2a6fdb', '#a478f2', '#14994f', '#ee6a1f', '#0b9cbd', '#cf3f97'], app: ['#2a22b4', '#0b6d50', '#9a4100', '#6c1456', '#7d920c'] };   // 노선색. 실패의 빨강과 늦음의 호박색은 쓰지 않는다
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
  const took = x => { const s = Math.max(0, Math.round((clock() - Date.parse(x)) / 1e3)); return s < 10 ? '방금 시작' : s < 60 ? `${s}초째` : s < 3600 ? `${Math.floor(s / 60)}분째` : `${Math.floor(s / 3600)}시간째`; };
  // 기기가 글자를 키워도 가운데 글은 환승역 안에, 칸 이름은 서로 안 겹치게 줄인다
  const fit = L => {
    const c = L.querySelector('.core'), t = c.firstChild, k = Math.min(1, (c.clientWidth - 14) / t.offsetWidth, (c.clientHeight - 16) / t.offsetHeight); if (k < 1) t.style.transform = `scale(${k.toFixed(3)})`;
    const T = [...L.querySelectorAll('.stn')].map(e => [e.classList.contains('inn'), e.querySelector('.tx')]), cross = () => { const B = T.map(([, e]) => [...e.children].map(k => k.getBoundingClientRect())); B.push(...['.wkey', '#seg', '#r-cap'].map(q => $(q)?.getBoundingClientRect()).filter(q => q?.width).map(q => [{ left: q.left, right: q.right, top: q.top - 6, bottom: q.bottom + 8 }])); return B.some((a, i) => i < T.length && B.slice(i + 1).some(b => a.some(p => b.some(q => p.left < q.right + 4 && q.left < p.right + 4 && p.top < q.bottom - 3 && q.top < p.bottom - 3)))); };
    const out = T.filter(x => !x[0]).map(x => x[1].querySelector('.nm')), tall = Math.max(...out.map(e => e.offsetHeight)); out.forEach(e => e.style.minHeight = tall + 'px');   // 이름이 두 줄인 역이 있으면 상태 글의 높이를 함께 맞춘다
    for (let k = .95; k > .7 && cross(); k -= .05) for (const [up, e] of T) { e.style.transformOrigin = up ? '50% 100%' : '50% 0'; e.style.scale = k; }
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
  const at = (P, s) => { const i = Math.max(0, Math.min(P.length - 1.001, s / 3)), k = Math.floor(i), a = P[k], b = P[k + 1]; return [lerp(a[0], b[0], i - k), lerp(a[1], b[1], i - k), Math.atan2(b[1] - a[1], b[0] - a[0])]; };
  const line = (c, P, w, col, a = 1) => { c.globalAlpha = a; c.strokeStyle = col; c.lineWidth = w; c.lineCap = c.lineJoin = 'round'; c.beginPath(); P.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.stroke(); c.globalAlpha = 1; };
  const mix = (h, k) => `rgb(${[1, 3, 5].map(i => Math.round(lerp(parseInt(h.slice(i, i + 2), 16), [248, 249, 250][(i - 1) / 2], k))).join()})`;   // 종이 쪽으로 옅게
  function lay() {   // 역의 수와 자리 크기로 노선을 한 번 놓는다(칸이 바뀌거나 창 크기가 바뀔 때만)
    const box = $('#rail'), W = box.clientWidth, H = box.clientHeight; if (!W || !H || !M) return false;
    const D = Math.min(2, devicePixelRatio || 1), ph = W < 640, u = ph ? W / 560 : Math.min(W / 1000, H / 818), N = all(), d = ph ? 17 : 27 * Math.max(u, .8), cap = ph ? 48 : 66, y0 = (ph ? 66 : 78) + 46 + d, y1 = H - cap - (ph ? 46 : 52) - d, C = [W / 2, (y0 + y1) / 2], HW = ph ? W * .5 : 330 * u, HH = ph ? 66 : 96 * u, w = ph ? 7 : 13.5 * u;
    G = { W, H, D, u, C, HW, HH, ph, d, w, N: {}, buds: [] };
    for (const id of ['cell', 'bead', 'live']) { const c = $('#r-' + id); c.width = W * D; c.height = H * D; c.getContext('2d').setTransform(D, 0, 0, D, 0, 0); }
    { const X = $('#r-cell').getContext('2d'); X.clearRect(0, 0, W, H); }
    for (const side of ['src', 'app']) {
      const L = N.filter(n => n.side === side), n = L.length, src = side === 'src', sg = src ? 1 : -1, y = src ? y0 : y1, edge = C[1] - sg * HH / 2, m = Math.max(.5 / n, .085), mid = (n - 1) / 2, lane = w * (src ? 1.72 : 3.05);
      L.forEach((s, i) => { const x = W * (n < 2 ? .5 : lerp(m, 1 - m, i / (n - 1))), slot = C[0] + (i - mid) * lane, rank = Math.abs(i - mid), ty = edge - sg * (Math.abs(edge - y) * .36 + (mid - rank - mid / 2) * lane), dx = slot - x, c = Math.min(Math.abs(dx) / 2, w * 3.2), q = Math.sign(dx) * c;   // 바깥 노선일수록 환승역 가까이에서 꺾여 서로 건너지 않는다
        const cut = Math.min(c, w * 3.2), K = Math.sign(dx) * cut, V = Math.abs(dx) < 2 ? [[x, y], [slot, edge]] : Math.abs(dx) < c + cut ? [[x, y], [x, ty - sg * Math.abs(dx) / 2], [slot, ty + sg * Math.abs(dx) / 2], [slot, edge]] : [[x, y], [x, ty - sg * c], [x + q, ty], [slot - K, ty], [slot, ty + sg * cut], [slot, edge]], P = road(V, w * 1.1); if (!src) P.reverse();
        const g = G.N[s.id] = { ...s, x, y, P: src ? P : road([...V].reverse(), w * 1.1), len: 0, c: HUE[side][i % HUE[side].length], slot: [slot, edge], to: !src && !M.back?.includes(s.id) ? [] : M.edges.filter(e => e[0] === s.id && M.app.some(a => a.id === e[1])).map(e => e[1]) }; g.two = !src && g.to.length > 0; g.len = (g.P.length - 1) * 3;
        const J = mine(s.id).sort((a, b) => a.n < b.n ? -1 : 1), a = d + w * 1.1, b = g.len - w * 1.5, lo = src ? a : g.len - a, hi = src ? b : g.len - b, k = J.length, gap = (hi - lo) / k; J.forEach((j, i) => { const e = at(g.P, lo + gap * (i + .5)); G.buds.push({ job: j.n, id: s.id, e, r: Math.min(w * .3, Math.abs(gap) * .36) }); }); });
    }
    return true;
  }

  /* ---------- 상태 ---------- */
  function paint(X, n, c, k = 0, a = 1) {   // 노선 하나. 만든 것을 풀로 돌려보내는 앱은 오가는 두 줄
    const { w } = G, W = w * (n.two ? 2.24 : 1.3); if (k) { line(X, n.P, W + w * .5, INK); line(X, n.P, W + w * .2, '#fff'); } line(X, n.P, W, c, a); if (n.two) line(X, n.P, w * .5, '#f8f9fa', a);
  }
  function beads() {   // 노선과 정거장. 작업이 시작되거나 끝날 때와 1분마다 다시 칠한다
    const { W, H, w, C, HW, HH, ph } = G, X = $('#r-bead').getContext('2d'), off = dead(), lit = linked(); X.clearRect(0, 0, W, H);
    for (const n of Object.values(G.N)) { const hot = !off && mine(n.id).some(j => j.s === 'run'), tied = lit?.has(n.id); paint(X, n, hot ? n.c : mix(n.c, lit && !tied ? .8 : .3), tied); }   // 진한 색과 열차는 도는 작업만, 누른 역과 이어진 노선은 짙은 테두리
    for (const b of G.buds) {
      const j = jobs.get(b.job), n = G.N[b.id]; if (!j) continue; const [x, y] = b.e, run = j.s === 'run' && !off, bad = j.s === 'bad', late = j.s === 'late', age = j.end && !j.skip && !bad ? (clock() - Date.parse(j.end)) / 6e4 : 1e9, a = age < AFTER ? 1 - age / AFTER : 0, big = run || bad || late;
      const dot = (r, f, al = 1) => { X.globalAlpha = al; X.fillStyle = f; X.beginPath(); X.arc(x, y, r, 0, 7); X.fill(); X.globalAlpha = 1; };
      if (big) { dot(w * .72, bad ? BAD : late ? LATE : n.c); dot(w * .47, bad ? BAD : '#fff'); } else if (a) { dot(w * .52, n.c); dot(w * .33, '#fff'); } else dot(w * .2, n.two ? n.c : '#fff');
      if (a && !big) dot(w * .2, n.c, .3 + .7 * a);
      if (bad) { const z = w * .27; X.strokeStyle = '#fff'; X.lineWidth = w * .16; X.beginPath(); X.moveTo(x - z, y - z); X.lineTo(x + z, y + z); X.moveTo(x + z, y - z); X.lineTo(x - z, y + z); X.stroke(); }
    }
    // 환승역: 짙은 테 안의 흰 승강장. 노선이 닿는 곳마다 갈아타는 점
    X.save(); X.shadowColor = 'rgba(31,44,64,.2)'; X.shadowBlur = 14 * G.D; X.shadowOffsetY = 5 * G.D; X.fillStyle = INK; X.beginPath(); X.roundRect(C[0] - HW / 2 - w * .5, C[1] - HH / 2, HW + w, HH, w * 1.2); X.fill(); X.restore();
    X.fillStyle = '#fff'; X.beginPath(); X.roundRect(C[0] - HW / 2, C[1] - HH / 2 + w * .5, HW, HH - w, w * .7); X.fill();
  }
  function words() {   // 글: 칸 이름, 상태 한마디, 몸통의 수, 맨 아래 풀이
    const { ph, d, C, HW, HH } = G, off = dead(), runs = [...jobs].filter(([, v]) => v.s === 'run' && v.at.some(i => G.N[i])), L = $('#r-word');
    const say = (n, J) => { const st = off ? 'rest' : stateOf(J), run = J.filter(j => j.s === 'run').sort((a, b) => Date.parse(a.start) - Date.parse(b.start))[0], t = next(J); return st === 'run' ? ((d, t) => ph || d.startsWith('방금') ? t : `${t} ${d}`)(took(run.start), n.side === 'src' ? '받는 중' : '만드는 중') : st === 'bad' ? `${J.filter(j => j.s === 'bad').length}개 실패` : off ? '' : st === 'late' ? `${J.filter(j => j.s === 'late').length}개 늦음` : ago(J) != null ? `${ago(J) < 1 ? '방금' : ago(J) + '분 전'} ${n.side === 'src' ? '받음' : '만듦'}` : t ? `${day(t) === day(clock()) ? '다음 ' : ''}${when(t)}` : ''; };
    const cj = mine('core'), cs = { bad: cj.filter(j => j.s === 'bad').length, late: cj.filter(j => j.s === 'late').length }, rin = new Set(runs.filter(([, v]) => v.at.some(i => G.N[i]?.side === 'src')).map(x => x[0])).size, rout = runs.length - rin, nx0 = next([...jobs.values()].filter(j => j.at.some(i => G.N[i]))), two = runs.length ? `<span class="two">${rin ? `<i class="ci"><b>${rin}</b>${ph ? '받기' : '받는 중'}</i>` : ''}${rout ? `<i class="co"><b>${rout}</b>${ph ? '만들기' : '만드는 중'}</i>` : ''}</span>` : '';
    L.innerHTML = Object.values(G.N).map(n => { const J = mine(n.id), st = off ? 'rest' : stateOf(J), src = n.side === 'src';
      return `<button type="button" class="stn ${src ? 'inn' : 'outt'} s-${st}${pick ? pick === n.id ? ' on' : ' dim' : ''}" data-stop="${esc(n.id)}" style="--c:${n.c};left:${n.x}px;top:${n.y}px;--d:${d * 2}px;--w:${Math.floor(G.W / Math.max(src ? M.src.length : M.app.length, 3)) - 2}px"><span class="disc">${ICON[n.id] ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[n.id]}"/></svg>` : `<b>${esc([...n.name][0])}</b>`}</span><span class="tx"><span class="nm">${esc(n.name).replace(/·/g, '·<wbr>')}</span><span class="ln">${esc(say(n, J))}</span></span></button>`; }).join('')
      + `<button type="button" class="core" data-stop="core" style="left:${C[0]}px;top:${C[1]}px;width:${HW}px;height:${HH}px"><span class="cin"><strong>공동 데이터 풀</strong>${off ? '<em>끊김</em>' : cs.bad || cs.late ? `<em class="${cs.bad ? 'cb' : 'cl'}">풀을 살피는 일 ${cs.bad ? cs.bad + '개 실패' : cs.late + '개 늦음'}</em>${two}` : runs.length ? two : [...jobs.values()].some(j => j.s === 'run') ? '<em>받은 자료 살피는 중</em>' : (() => { const m = nx0 ? Math.max(1, Math.round((Date.parse(nx0) - clock()) / 6e4)) : 0; return `<em class="rs">지금은 쉼${m ? `, 다음 일 ${m}분 뒤` : ''}</em>`; })()}</span></button>`;
    L.insertAdjacentHTML('beforeend', `<p class="tell" style="right:${(G.W + HW) / 2 + (ph ? 8 : 20)}px;left:${ph ? 6 : 16}px;top:${C[1]}px">${ph ? '자료를<br>모으고' : '들어온 자료를<br>한곳에 모으고'}</p><p class="tell r" style="left:${(G.W + HW) / 2 + (ph ? 8 : 20)}px;right:${ph ? 6 : 16}px;top:${C[1]}px">${ph ? M.back?.length ? '나눠 쓰고<br>다시 모음' : '앱이<br>나눠 씀' : M.back?.length ? '앱이 나눠 쓰고, 만든 것도<br>다시 이곳에 모읍니다' : '아래 앱들이<br>나눠 씁니다'}</p>`);   // 길의 뜻(1/1 석스님 "정보가 어디서 어디로 가는가를 알려주는 건가?")
    const first = runs.sort((a, b) => Date.parse(b[1].start) - Date.parse(a[1].start)), nx = next([...jobs.values()].filter(j => j.at.some(i => G.N[i]))), nj = nx && [...jobs.values()].find(j => j.next === nx && j.at.some(i => G.N[i]));
    const name = j => G.N[j.at.find(i => G.N[i])]?.name, line = j => `<b style="--c:${G.N[j.at.find(i => G.N[i])]?.c}">${esc(name(j))}</b> ${esc(j.t)}`;
    $('#r-cap').innerHTML = off ? `<p><b class="bad">소식이 끊겼습니다.</b> ${M.at ? `${when(link.at || M.at)}의 모습입니다` : ''}</p>` : first.length ? first.slice(0, ph ? 1 : 2).map(([, j], i, L) => `<p>${line(j)}${i === L.length - 1 && first.length > L.length ? ` <em>외 ${first.length - L.length}가지</em>` : ''}</p>`).join('') : nj ? `<p>다음은 ${when(nx)}, ${line(nj)}</p>` : '';
    const J = [...jobs.values()], key = [['train', ph ? '오가는 중' : '지금 오가는 자료'], ['way', '이어진 길']], seen = [['done', '방금 끝남', J.some(j => j.end && !j.skip && j.s !== 'bad' && clock() - Date.parse(j.end) < AFTER * 6e4)], ['late', '늦음', J.some(j => j.s === 'late')], ['bad', '실패', J.some(j => j.s === 'bad')]].filter(x => x[2]);
    $('#r-key').innerHTML = `<p>${key.map(([k, t]) => `<span><i class="${k}"></i>${t}</span>`).join('')}</p><p>${seen.map(([k, t]) => `<span><i class="${k}"></i>${t}</span>`).join('')}</p>`; $('#rail').classList.toggle('dead', off); fit(L);
  }

  /* ---------- 움직임: 도는 작업의 길만 ---------- */
  function train(Y, n, s, c, way = 0, a = 1) {   // 객차 셋. 머리 쪽에 화살표. way: 두 줄 노선에서 1은 풀에서 앱으로, -1은 앱에서 풀로(늘 오른쪽 줄)
    const { w } = G, l = w * 2, h = w * 1.3, o = n.two ? w * .67 : 0, back = way < 0;
    for (let k = 2; k >= 0; k--) { const q = s - k * (l + w * .2); if (q < l / 2 + w * .4 || q > n.len - l / 2 - w * .4) continue; const [x, y, r] = at(n.P, back ? n.len - q : q); Y.save(); Y.translate(x, y); Y.rotate(back ? r + Math.PI : r); Y.translate(0, o); Y.globalAlpha = a;
      Y.fillStyle = c; Y.strokeStyle = '#fff'; Y.lineWidth = w * .46; Y.beginPath(); Y.roundRect(-l / 2, -h / 2, l, h, k ? h * .2 : [h * .2, h * .5, h * .5, h * .2]); Y.stroke(); Y.strokeStyle = INK; Y.lineWidth = w * .2; Y.fill(); Y.stroke(); Y.fillStyle = '#fff';
      if (k) Y.fillRect(-l * .3, -h * .17, l * .6, h * .34); else { Y.beginPath(); Y.moveTo(l * .32, 0); Y.lineTo(-l * .2, -h * .32); Y.lineTo(-l * .04, 0); Y.lineTo(-l * .2, h * .32); Y.fill(); }
      Y.restore(); }
  }
  // 길 하나: 일하는 역에서 풀까지, 풀에 잠깐 들렀다가, 그것을 쓰는 앱 모두로 같은 색 열차가 함께 나간다(1/1 석스님 "동일한 색의 열차가 서버 들렀다가 동시에"). 보내는 곳은 코드에서 확인한 이음(edges)뿐
  const STOP = 5, SLOT = 6, slots = new Map();
  const trip = n => { const own = n.side === 'app' && !n.to.length, L0 = own ? 0 : n.len, D = own ? [n.id] : n.to; return { L0, D, all: L0 + G.w * (STOP + 8) + Math.max(0, ...D.map(i => G.N[i].len)) }; };   // 돌려보내는 것이 없는 앱은 풀에서 꺼내 오는 열차만
  function ride(Y, n, s, a = 1) { const { L0, D } = trip(n); if (L0) train(Y, n, s, n.c, n.side === 'app' ? -1 : 0, a); const t = s - L0 - (L0 ? G.w * STOP : 0); if (t > 0) for (const i of D) train(Y, G.N[i], t, n.c, 1, a); }
  const pace = () => G.w * 7.2, last = n => trip(n).all / pace() * 1e3;
  function live(ms) {
    raf = 0; if (!on || !G) return; const { W, H, w } = G, Y = $('#r-live').getContext('2d'); Y.clearRect(0, 0, W, H);
    const off = dead() || document.hidden, still = reduce.matches, ids = new Set(off ? [] : G.buds.filter(b => jobs.get(b.job)?.s === 'run').map(b => b.id));
    flash = flash.filter(f => G.buds.some(b => b.job === f.job && ms - f.t < last(G.N[b.id])));
    const once = off ? [] : flash.flatMap(f => G.buds.filter(b => b.job === f.job && !ids.has(b.id)).map(b => [b.id, f.t]));
    for (const [id, t] of once) { const n = G.N[id], k = Math.min(1, (ms - t) / last(n)); paint(Y, n, n.c, 0, Math.max(0, Math.min(1, k * 20, (1 - k) * 6))); }
    for (const [id, t] of once) if (!still) ride(Y, G.N[id], (ms - t) / 1e3 * pace());   // 짧은 일은 열차가 한 번 지나간다
    for (const k of slots.keys()) if (!ids.has(k)) slots.delete(k);
    for (const id of ids) if (!slots.has(id)) { const u = [...slots.values()]; slots.set(id, [...Array(u.length + 1).keys()].find(i => !u.includes(i))); }
    const Q = Math.max(SLOT, 1 + Math.max(0, ...slots.values())), P = w * 52 / SLOT * Q;   // 일곱 이상이 함께 돌면 자리를 그만큼 늘린다
    for (const id of ids) { const n = G.N[id], T = trip(n);
      if (still) { if (T.L0) ride(Y, n, T.L0 * .6); for (const i of T.D) train(Y, G.N[i], G.N[i].len * (.35 + .5 * (slots.get(id) % 3) / 3), n.c, 1); continue; }
      const go = ms / 1e3 * pace() + T.L0 + (T.L0 ? w * STOP : 0) + slots.get(id) * P / Q; for (let s = go % P; s < T.all; s += P) ride(Y, n, s); }   // 풀을 떠나는 때를 서로 어긋나게 해 같은 줄에서 겹치지 않는다
    if ((ids.size && !still) || (flash.length && !off)) raf = requestAnimationFrame(live);   // 도는 것이 없으면 그리기도 멈춘다
  }
  const kick = () => { if (!raf && on) raf = requestAnimationFrame(live); };

  function draw(force) {
    const box = $('#rail'); if (!box || !on) return; if (!M) { $('#r-cap').innerHTML = '<p>노선도 자료를 기다리고 있습니다</p>'; return; }
    let fresh = false; const shape = [M.back, M.edges.map(e => e[0] + e[1]), box.clientWidth, box.clientHeight, devicePixelRatio, ...all().map(n => n.id + mine(n.id).map(j => j.n).sort()), ...all().map(n => n.name)].join('|');
    if (shape !== sig) { if (!lay()) return; sig = shape; force = fresh = true; }
    if (force || Date.now() - lastTick > (M && [...jobs.values()].some(j => j.s === 'run') ? 1000 : 20000)) { lastTick = Date.now(); beads(); const f = document.activeElement?.dataset?.stop; words(); if (f) $(`#r-word [data-stop="${CSS.escape(f)}"]`)?.focus({ preventScroll: true }); }
    if (fresh) { cancelAnimationFrame(raf); live(performance.now()); } else kick();   // 새로 놓으면 그림판이 비므로 열차를 그 자리에서 바로 그린다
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
    const row = j => `<li class="${j.s}"><i class="${j.s}"></i><b>${esc(j.t)}</b><span>${j.s === 'run' ? took(j.start).startsWith('방금') ? '방금 시작' : `${W.run} ${took(j.start)}` : [W[j.s], j.end ? `마지막 ${when(j.end)}` : '', Date.parse(j.next) > clock() ? `다음 ${when(j.next)}` : ''].filter(Boolean).join(', ')}</span></li>`;
    d.innerHTML = `<div class="mcard2 stopc" role="dialog" aria-labelledby="stoph"><div class="mhead"><div class="mht"><h2 id="stoph">${esc(n.name)}</h2><p class="msub">${esc(id === 'core' ? '들어온 자료를 모아 두고 나눠 쓰는 곳' : n.q || (n.side === 'src' ? '들어오는 자료' : ''))}</p></div>${n.url ? `<a class="go" href="${esc(n.url)}">앱 열기</a>` : ''}<button type="button" class="mx">닫기</button></div>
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
