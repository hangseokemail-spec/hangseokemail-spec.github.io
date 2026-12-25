/* w1 — 12/12 석스님 단순화: Brief 한 쪽(증시 풍향계·산업 풍향계·맥박) · Flow 한 쪽(심리·유동성)
   계획서 core/council/2026-12-12-brief-simplify/final.md 1·2절. app.js가 부른다: BRIEF_W1.brief(#v-brief, date, sub) · BRIEF_W1.flow(#v-flow). false면 옛 화면.
   숫자는 새로 계산하지 않고 풍향계 앱(/seoks/assets/app.js)이 쓰는 칸을 그대로 읽는다:
     풍향계 점수·구간·3년 위치·구간 뒤 성적 = /seoks/data/wind.json(w·zones·pct3y·stats.spx["60"]) · 심리·유동성 = /seoks/data/series.json(tc·lq·tc_*·s_tc_*·lq2_*·s_lq2_*)
     강한·약한 산업·신고가 업종 = /seoks/data/board/<날짜>.json(ind_top·ind_bottom·sectors) · 업종 위·아래 = ../chart/data/sectors.json(Desk 섹터 강도와 같은 자료, 숫자는 Desk)
     맥박 = ../chart/data/market_turn.json(turn) + turn_stats.json — desk.js B.pulse·B.leaders와 같은 칸(지난 호면 판 snap.turn).
   전체 화면은 '자세히 ›' 겹창에 풍향계 앱 그대로(windIn) — 정보는 지우지 않는다.
   2차(12/12 15:54·15:59 석스님): Brief 위 줄 = 증시 풍향계 | 심리·유동성 사분면(앱 quadrant와 같은 점) | 맥박, 그 아래 산업 풍향계 반반(신고가 칩 → 종목·TOP100 링크),
   신호 | 소음 반반, 시장 체력 꺾임 = 회색. Flow = 바늘 반반 → 심리 지표 줄 → 유동성 지표 줄(누르면 series.json 흐름 차트) → 총평(comments tc_/lq_ 코멘트),
   '자세히'는 앱을 띄우되 이 쪽에 있는 칸은 숨김(w1.css .w1-only). */
(() => {
  const SE = '/seoks/';
  const n2 = (v, d = 2) => v == null || isNaN(v) ? '—' : Number(v).toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
  const sgn = (v, d = 2, u = '') => v == null || isNaN(v) ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '') + n2(Math.abs(v), d) + u;
  const short = d => d ? `${+String(d).slice(5, 7)}/${+String(d).slice(8, 10)}` : '';
  const zw = t => (window.WIND_ZONE || (x => x))(t || '');   // 구간 이름(도망가~빨리 사) — wind.js가 정한 말 그대로
  // 5단계 색(밝은 화면) — wind.js LV(12/2 Fable 협의안, 대비 4.8 이상)와 같은 값 [바탕, 글씨]
  const TCV = [['#1d4ed8', '#fff'], ['#0ea5e9', '#06141f'], ['#cfd8e3', '#14232e'], ['#f97316', '#1a0d02'], ['#dc2626', '#fff']];
  const LQV = [['#9a3412', '#fff'], ['#f5a400', '#1f1300'], ['#cfd8e3', '#14232e'], ['#12b5cb', '#03181f'], ['#0b6e86', '#fff']];
  const TCI = ['#1d4ed8', '#0369a1', '#475569', '#c2410c', '#b91c1c'], LQI = ['#9a3412', '#946200', '#475569', '#0e7490', '#0b6e86'];   // 큰 숫자 글씨 색(wind.js LV 넷째 값)
  const TC_Z = ['공포', '불안', '중립', '과열', '광기'], LQ_Z = ['경색', '긴축', '중립', '우호', '풍부'];
  const labTC = x => x == null ? null : x >= 4.5 ? '광기' : x >= 3.5 ? '과열' : x >= 2.5 ? '중립' : x >= 1.5 ? '불안' : '공포';
  const labLQ = x => x == null ? null : x >= 4.5 ? '풍부' : x >= 3.5 ? '우호' : x >= 2.5 ? '중립' : x >= 1.5 ? '긴축' : '경색';
  const pillS = (V, s, txt) => { const r = Math.min(5, Math.max(1, Math.round(s))), c = V[r - 1]; return `<span class="w1-pill" style="background:${c[0]};color:${c[1]}">${txt}</span>`; };

  /* ---------- 자료: desk.js가 이미 받은 것(B.d: series·latest·wind·sectors·market_turn·turn_stats) + 그날 현황판·코멘트·지표 정의 ---------- */
  const CACHE = {};
  const once = (k, f) => CACHE[k] = CACHE[k] || f().catch(err => { delete CACHE[k]; throw err; });
  const meta = () => once('meta', async () => { if (!window.META) await need(SE + 'assets/meta.js'); return window.META; });
  const factors = () => once('fac', () => get(SE + 'data/factors.json').catch(() => null));
  const boardOf = d => once('b' + d, () => get(`${SE}data/board/${d}.json`).catch(() => null));
  const cmOf = d => once('c' + d, () => get(`${SE}data/comments/${d}.json`).catch(() => null));
  const newHighOf = d => once('nh' + d, () => get(`../core/data/newhigh/${d}.json`)
    .then(x => x && x.date === d && Array.isArray(x.sectors) && Array.isArray(x.top40) ? x : null))
    .catch(() => null);
  // 구간 이름이 제 칸의 호를 넘어 옆 이름과 붙지 않게 글자 크기를 맞춘다
  const zfs = (t, span, r) => { const n = [...String(t)].reduce((a, c) => a + (c === ' ' ? .28 : .92), 0); return Math.max(10.5, Math.min(16, (span / 100 * Math.PI * r - 5 + .8 * [...String(t)].length) / n)).toFixed(1); };
  const zoneWords = () => once('wz', () => need('wind.js?v=15').then(() => true).catch(() => false));   // 앱 화면은 띄우지 않고 구간 이름 함수만
  // 지난 호(12/12 석스님 19:32 "그때 당시 값으로"): CUT = 판 기준일(미국 장 날짜). 최신 판이면 ''(지금과 똑같이).
  let CUT = '';
  const dayBack = (d, k) => { const t = new Date(d + 'T00:00:00Z'); t.setUTCDate(t.getUTCDate() - k); return t.toISOString().slice(0, 10); };
  const cmNear = async d => { if (!d) return null; if (!CUT) return cmOf(d); for (let k = 0; k <= 5; k++) { const c = await cmOf(dayBack(d, k)); if (c) return c; } return null; };   // 그날 코멘트, 없으면 하루씩 뒤로 최대 5번
  async function boardNear(lat) {
    if (!CUT) return lat.date ? boardOf(lat.date) : null;
    const L = (lat.boards || []).filter(x => x <= CUT).sort().reverse();
    if (L.length) return boardOf(L[0]);
    for (let k = 0; k <= 5; k++) { const b = await boardOf(dayBack(CUT, k)); if (b) return b; }
    return null;
  }
  const windK = W => CUT ? idxOf(W.dates || [], CUT) : (W.dates || []).length - 1;
  function idxOf(ds, d) { let lo = 0, hi = ds.length - 1, a = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (ds[m] <= d) { a = m; lo = m + 1; } else hi = m - 1; } return a; }

  /* ---------- 겹창(자세히·조건판·신호 까닭) ---------- */
  function ov() {
    let o = document.getElementById('w1-ov');
    if (!o) {
      o = document.createElement('div'); o.id = 'w1-ov'; o.className = 'w1-ov'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
      o.innerHTML = '<div class="w1-op"><div class="w1-oh"><b class="w1-ot"></b><button class="w1-x" type="button" aria-label="닫기">닫기</button></div><div class="w1-oc"></div></div>';
      o.addEventListener('click', ev => { if (ev.target === o || ev.target.closest('.w1-x')) shut(); });
      addEventListener('keydown', ev => { if (ev.key === 'Escape' && o.classList.contains('on')) shut(); });
      addEventListener('hashchange', shut);
      document.body.appendChild(o);
    }
    return o;
  }
  function shut() { const o = document.getElementById('w1-ov'); if (o) o.classList.remove('on'); document.documentElement.classList.remove('w1-lock'); }
  function openOv(title, html, after) {
    const o = ov(), c = o.querySelector('.w1-oc');
    o.querySelector('.w1-ot').textContent = title; c.innerHTML = html;
    o.classList.add('on'); document.documentElement.classList.add('w1-lock'); c.scrollTop = 0;
    gloss(c); if (after) after(c);
  }
  const NOW_NOTE = () => CUT ? `<p class="w1-cap">지난 호입니다. 이 팝업 창은 풍향계 앱 화면 그대로라 지금(최신) 데이터를 보여 줍니다 · 이 판의 그날 값은 뒤 화면에 있습니다.</p>` : '';
  const windOv = (title, t, g) => openOv(title, NOW_NOTE() + '<div class="w1-slot"></div>', c => windIn(c.querySelector('.w1-slot'), t, g));

  /* ---------- 풍향계 계기판 — 풍향계 앱 gauge()와 같은 모양(구간 색·휘어진 이름), 밝은 화면 글씨 ---------- */
  function gauge(v, zs) {
    const cx = 170, cy = 158, r = 124, sw = 28, ang = x => Math.PI * (1 - x / 100), pt = (x, rr) => [cx + rr * Math.cos(ang(x)), cy - rr * Math.sin(ang(x))];
    const bd = zs.map(z => z.from).concat([100]);
    const on = k => v != null && v >= bd[k] && v < bd[k + 1] + (k === zs.length - 1 ? 1 : 0);
    const arcs = zs.map((z, k) => { const [x1, y1] = pt(bd[k] + .4, r), [x2, y2] = pt(bd[k + 1] - .4, r);
      return `<path d="M${x1},${y1} A${r},${r} 0 0 1 ${x2},${y2}" stroke="${z.color}" stroke-width="${sw}" fill="none" opacity="${on(k) ? 1 : .38}"/>`; }).join('');
    const labs = zs.map((z, k) => { const [x1, y1] = pt(bd[k] + .4, r), [x2, y2] = pt(bd[k + 1] - .4, r);
      return `<path id="w1gz${k}" d="M${x1},${y1} A${r},${r} 0 0 1 ${x2},${y2}" fill="none" stroke="none"/><text fill="#14232e" font-size="${zfs(zw(z.name), bd[k + 1] - bd[k], r)}" letter-spacing="-.8" font-weight="800" dy="5.5"><textPath href="#w1gz${k}" startOffset="50%" text-anchor="middle">${esc(zw(z.name))}</textPath></text>`; }).join('');
    const nd = v == null ? '' : (() => { const [x, y] = pt(v, r - sw / 2 - 8); return `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="#14232e" stroke-width="5" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="10" fill="#14232e"/><circle cx="${cx}" cy="${cy}" r="4" fill="#9c7a2b"/>`; })();
    return `<svg viewBox="22 16 296 160" class="w1-gsvg" role="img" aria-label="풍향계 ${v ?? ''}점">${arcs}${labs}<text x="${pt(0, r)[0]}" y="${cy + 14}" fill="#5b6b75" font-size="15" text-anchor="middle">0</text><text x="${pt(100, r)[0]}" y="${cy + 14}" fill="#5b6b75" font-size="15" text-anchor="middle">100</text>${nd}</svg>`;
  }

  /* ---------- ① 증시 풍향계 ---------- */
  const SEC_P = [['d1', '1일'], ['w1', '1주'], ['m1', '1달'], ['m3', '3달']];
  function secChips(BB) {
    const sec = (BB.d || {}).sec; if (!sec || !(sec.list || []).length) return '';
    if (CUT && String(sec.asof || '').slice(0, 10) > CUT) return '<p class="w1-cap">업종 상위·하위 표시는 그날 값이 따로 남아 있지 않아 지난 호에는 싣지 않는다.</p>';
    const per = SEC_P.some(p => p[0] === BB.secPer) ? BB.secPer : 'm1';
    const L = sec.list.filter(x => x.etf !== 'SPY' && x[per] != null).sort((a, b) => b[per] - a[per]);
    if (L.length < 6) return '';
    const spy = (sec.list.find(x => x.etf === 'SPY') || {})[per] ?? 0, M = Math.max(.5, ...L.map(x => Math.abs(x[per] - spy)));
    // 숫자는 Desk 섹터 강도에만 — 여기서는 색(빨강 = S&P 500보다 강했다, 파랑 = 약했다, 진할수록 차이가 크다)과 이름만
    const chip = x => { const v = x[per] - spy, a = .22 + .78 * Math.min(1, Math.abs(v) / M), up = v >= 0;
      return `<span class="w1-sc" style="background:${up ? `rgba(198,47,47,${a.toFixed(2)})` : `rgba(36,86,200,${a.toFixed(2)})`};color:${a > .55 ? '#fff' : '#14232e'}">${esc(x.s)}</span>`; };
    return `<div class="w1-sec"><p class="w1-lab">업종 상위 3 · 하위 3 <span class="w1-per" role="group" aria-label="기간">${SEC_P.map(([k, n]) => `<button type="button" data-per="${k}" aria-pressed="${k === per}">${n}</button>`).join('')}</span></p>
      <p class="w1-row"><i class="w1-w up">강한 업종</i>${L.slice(0, 3).map(chip).join('')}</p>
      <p class="w1-row"><i class="w1-w dn">약한 업종</i>${L.slice(-3).reverse().map(chip).join('')}</p>
      <p class="w1-cap">빨강 = S&amp;P 500보다 강함 · 파랑 = 약함 · 진할수록 차이가 큼 · ${esc(sdate(sec.asof || ''))} 종가 · 숫자는 <a href="#desk">Desk</a> 섹터 강도</p></div>`;
  }
  function windCol(BB) {
    const W = (BB.d || {}).w; if (!W || !(W.dates || []).length) return '<p class="w1-miss">풍향계 자료를 읽지 못했습니다.</p>';
    const k = windK(W); if (k < 0) return '<p class="w1-miss">이 판 기준일의 풍향계 값이 없습니다.</p>'; const v = W.w[k], v0 = k >= 5 ? W.w[k - 5] : null, p3 = (W.pct3y || [])[k];
    const zs = (W.zones || []).slice().sort((a, b) => a.from - b.from); let z = zs[0] || {}; zs.forEach(x => { if (v >= x.from) z = x; });
    const st = (((W.stats || {}).spx || {})['60'] || {})[z.name];
    const mv = v0 == null || v == null ? '' : `1주 전 ${n2(v0, 1)} → 지금 <b class="${v > v0 ? 'up' : v < v0 ? 'down' : ''}">${v > v0 ? '▲' : v < v0 ? '▼' : '–'} ${n2(Math.abs(v - v0), 1)}</b>`;
    // 15:59 석스님: 위 줄 세 카드 중 첫째 — 계기판(왼) · 점수·구간(오른), 그 아래 구간 뒤 성적·업종 위아래
    return `<div class="w1-wg"><div class="w1-g">${gauge(v, zs)}</div>
      <div class="w1-ws"><p class="w1-score"><b class="num" style="color:${esc(z.color)};filter:brightness(.75) saturate(1.2)">${v == null ? '—' : n2(v, 1)}</b></p><p class="w1-zw"><span class="w1-zn" style="background:${esc(z.color)}">${esc(zw(z.name))}</span></p>
      <p class="w1-sub">${POS3Y(p3) ? esc(POS3Y(p3)) + ' · ' : ''}지금은 <b>${esc(z.act || '')}</b><br>${mv}</p></div></div>
      ${st ? `<p class="w1-past">과거 3년 중 이 구간이었던 <b class="num">${fmt(st.n, 0)}일</b> 뒤 석 달 S&amp;P 500 평균 <b class="num ${cls(st.mean)}">${sgn(st.mean, 2, '%')}</b>, 오른 비율 <b class="num">${fmt(st.win, 0)}%</b></p>` : ''}
      ${secChips(BB)}`;
  }

  /* ---------- ② 심리 × 유동성 사분면 — 풍향계 앱 quadrant()와 같은 값·같은 점(주 마지막 거래일 9개, x = lq, y = tc), 밝은 화면 색 ---------- */
  const QZ = {'기회': '계획대로 나눠 사기 유지', '과열 주의': '추격 매수 자제', '위험': '비중 점검·현금 여유', '바닥 탐색': '유동성 완화 신호 기다리기'};
  const quadName = p => p.x >= 3 ? (p.y >= 3 ? '과열 주의' : '기회') : (p.y >= 3 ? '위험' : '바닥 탐색');
  function weekEnds(ds, i, count) {   // 앱 weekEnds 그대로: i 이하의 주 마지막 거래일 count개(마지막은 i 자신)
    const out = [i]; let k = i - 1;
    const wk = d => { const t = new Date(d + 'T00:00:00'); const day = (t.getDay() + 6) % 7; t.setDate(t.getDate() - day); return t.toISOString().slice(0, 10); };
    let cur = wk(ds[i]);
    while (k >= 0 && out.length < count) { if (wk(ds[k]) !== cur) { out.push(k); cur = wk(ds[k]); } k--; }
    return out.reverse();
  }
  function quadAdvice(pts) {   // 앱 quadAdvice 그대로(판단 보조 문장)
    const cur = pts[pts.length - 1]; if (!cur) return '';
    const old = pts[Math.max(0, pts.length - 5)], dx = cur.x - old.x, dy = cur.y - old.y, nm = quadName(cur);
    const base = {'기회': '유동성은 넉넉한데 심리는 식어 있는 상황입니다. 투자심리가 위축됐더라도 정해 둔 날에 하던 분할 매수를 계획대로 이어 가면 되는 구간입니다.',
      '과열 주의': '유동성도 넉넉하고 심리도 달아오른 상황입니다. 보유는 유지하되 추격 매수는 줄이고, 심리가 4(과열)를 넘으면 일부 차익 실현을 검토할 때입니다.',
      '위험': '유동성은 줄어드는데 심리는 달아오른 상황입니다. 가장 조심할 구간이라 비중을 점검하고 현금 여유를 두는 쪽이 낫습니다.',
      '바닥 탐색': '유동성도 줄고 심리도 식은 상황입니다. 급하게 팔기보다 정해 둔 날에 하던 분할 매수를 계획대로 이어 가며 유동성이 3 위로 올라서는지 지켜볼 때입니다.'}[nm];
    let mv = '';
    if (Math.abs(dx) >= 0.2 || Math.abs(dy) >= 0.2) {
      if (dx < 0 && dy > 0) mv = " 최근 4주는 '위험' 쪽(돈↓ 심리↑)으로 움직이고 있어 조심할 신호입니다.";
      else if (dx > 0 && dy < 0) mv = " 최근 4주는 '기회' 쪽(돈↑ 심리↓)으로 움직이고 있습니다.";
      else if (dy > 0) mv = ' 최근 4주 심리가 달아오르는 중입니다.';
      else if (dy < 0) mv = ' 최근 4주 심리가 식는 중입니다.';
    }
    return base + mv;
  }
  function quadPts(BB) {
    const S = (BB.d || {}).s; if (!S || !(S.dates || []).length) return null;
    const ds = S.dates, C = S.cols || {}, lat = (BB.d || {}).lat || {}, i = idxOf(ds, CUT || lat.date || ds[ds.length - 1]); if (i < 0) return null;
    const pts = weekEnds(ds, i, 9).map(k => ({k, d: ds[k], x: (C.lq || [])[k] ?? null, y: (C.tc || [])[k] ?? null})).filter(p => p.x != null && p.y != null);
    return pts.length ? {pts, ds, i} : null;
  }
  const hx = h => [1, 3, 5].map(k => parseInt(h.slice(k, k + 2), 16));
  const mixC = (a, b, t) => { const A = hx(a), B = hx(b); return '#' + A.map((x, k) => Math.round(x + (B[k] - x) * t).toString(16).padStart(2, '0')).join(''); };
  function quadSvg(pts, big) {
    const W = big ? 520 : 400, H = big ? 380 : 236, x0 = big ? 58 : 46, y0 = 8, w = W - x0 - 10, h = H - y0 - (big ? 40 : 34);
    const F = big ? {z: 14, zh: 12, t: 12, ax: 12.5} : {z: 15, zh: 12.5, t: 12.5, ax: 12.5};
    const fit = arr => { let lo = Math.min(...arr) - 0.22, hi = Math.max(...arr) + 0.22; if (hi - lo < 1.0) { const m = (lo + hi) / 2; lo = m - 0.5; hi = m + 0.5; }
      return [Math.max(1, Math.floor(lo * 4) / 4), Math.min(5, Math.ceil(hi * 4) / 4)]; };   // 앱과 같은 확대 범위(점이 모인 곳 + 중립선 3)
    const [xa, xb] = fit(pts.map(p => p.x).concat([2.7, 3.3])), [ya, yb] = fit(pts.map(p => p.y).concat([2.7, 3.3]));
    const X = v => x0 + (v - xa) / (xb - xa) * w, Y = v => y0 + h - (v - ya) / (yb - ya) * h;
    const n = pts.length, cur = pts[n - 1], tcol = m => mixC('#9aa8bf', '#9c7a2b', n > 1 ? m / (n - 1) : 1);
    let segs = '';
    for (let m = 1; m < n; m++) { const a = pts[m - 1], b = pts[m]; let ax = X(a.x), ay = Y(a.y), bx = X(b.x), by = Y(b.y); const L = Math.hypot(bx - ax, by - ay); if (L < 12) continue;
      const ux = (bx - ax) / L, uy = (by - ay) / L, rEnd = m === n - 1 ? 11 : 7; ax += ux * 5; ay += uy * 5; bx -= ux * rEnd; by -= uy * rEnd;
      segs += `<line x1="${ax.toFixed(1)}" y1="${ay.toFixed(1)}" x2="${bx.toFixed(1)}" y2="${by.toFixed(1)}" stroke="${tcol(m)}" stroke-width="${(1.6 + m * .22).toFixed(2)}" marker-end="url(#w1qa${big ? 'b' : ''})" opacity="${(.55 + .45 * (m / (n - 1 || 1))).toFixed(2)}"/>`; }
    const dots = pts.map((p, m) => m === n - 1 ? '' : `<circle cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="${(3 + m * .4).toFixed(1)}" fill="${tcol(m)}" stroke="#fff" stroke-width="1"><title>${esc(short(p.d))}: 심리 ${p.y} / 유동성 ${p.x}</title></circle>`).join('');
    const mx = X(3), my = Y(3);
    const zl = (x, y, anc, nm, col) => `<text x="${x}" y="${y}" fill="${col}" font-size="${F.z}" font-weight="800" text-anchor="${anc}">${nm}</text><text x="${x}" y="${y + F.zh + 4}" fill="${col}" font-size="${F.zh}" opacity=".9" text-anchor="${anc}">${QZ[nm]}</text>`;
    const tk = (a, b) => { const st = (b - a) <= 2.5 ? .5 : 1, o = []; for (let v = Math.ceil(a / st) * st; v <= b + 1e-9; v += st) o.push(+v.toFixed(1)); return o; };
    const first = pts[0];
    const cl = cur ? (() => { const cx = X(cur.x), cy = Y(cur.y), pv = pts[n - 2], right = cx > x0 + w * .55;   // 이름표는 지나온 길(직전 점) 반대쪽
      const below = pv ? Y(pv.y) <= cy : cy < y0 + h * .5, tx = right ? cx - 4 : cx + 4, ty = below ? Math.min(y0 + h - 4, cy + 24) : Math.max(y0 + 14, cy - 15);
      return `<text x="${tx.toFixed(1)}" y="${ty.toFixed(1)}" text-anchor="${right ? 'end' : 'start'}" font-size="${F.t + 1}" font-weight="900" fill="#14232e" stroke="#fff" stroke-width="3.5" paint-order="stroke">${esc(short(cur.d))} 심리 ${cur.y} · 유동성 ${cur.x}</text>`; })() : '';
    return `<svg viewBox="0 0 ${W} ${H}" class="w1-qsvg" role="img" aria-label="심리와 유동성 사분면">
      <defs><marker id="w1qa${big ? 'b' : ''}" viewBox="0 0 10 10" refX="8" refY="5" markerUnits="userSpaceOnUse" markerWidth="9" markerHeight="9" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#9c7a2b"/></marker></defs>
      <rect x="${x0}" y="${y0}" width="${mx - x0}" height="${my - y0}" fill="#f6e3e6"/><rect x="${mx}" y="${y0}" width="${x0 + w - mx}" height="${my - y0}" fill="#f7ecd6"/>
      <rect x="${x0}" y="${my}" width="${mx - x0}" height="${y0 + h - my}" fill="#e3e9f4"/><rect x="${mx}" y="${my}" width="${x0 + w - mx}" height="${y0 + h - my}" fill="#dcefea"/>
      <line x1="${mx}" x2="${mx}" y1="${y0}" y2="${y0 + h}" stroke="#7a8992" stroke-dasharray="4 4"/><line x1="${x0}" x2="${x0 + w}" y1="${my}" y2="${my}" stroke="#7a8992" stroke-dasharray="4 4"/>
      ${zl(x0 + 7, y0 + F.z + 4, 'start', '위험', '#a1263a')}${zl(x0 + w - 7, y0 + F.z + 4, 'end', '과열 주의', '#8a5a00')}
      ${zl(x0 + 7, y0 + h - F.zh - 10, 'start', '바닥 탐색', '#2b4a86')}${zl(x0 + w - 7, y0 + h - F.zh - 10, 'end', '기회', '#14695c')}
      ${tk(xa, xb).map(v => `<text x="${X(v).toFixed(1)}" y="${y0 + h + F.t + 3}" fill="${v === 3 ? '#9c7a2b' : '#5b6b75'}" font-size="${F.t}" font-weight="${v === 3 ? 800 : 500}" text-anchor="middle">${v}</text>`).join('')}
      ${tk(ya, yb).map(v => `<text x="${x0 - 6}" y="${(Y(v) + 4).toFixed(1)}" fill="${v === 3 ? '#9c7a2b' : '#5b6b75'}" font-size="${F.t}" font-weight="${v === 3 ? 800 : 500}" text-anchor="end">${v}</text>`).join('')}
      <text x="${x0 + w / 2}" y="${H - 4}" fill="#3a4852" font-size="${F.ax}" text-anchor="middle">유동성 점수 → (낮음 경색 · 3 중립 · 높음 풍부)</text>
      <text x="12" y="${y0 + h / 2}" fill="#3a4852" font-size="${F.ax}" text-anchor="middle" transform="rotate(-90 12 ${y0 + h / 2})">심리 점수 → (공포 · 광기)</text>
      ${segs}${dots}
      ${first && n > 1 ? `<text x="${X(first.x).toFixed(1)}" y="${(Y(first.y) + (Y(first.y) > y0 + h - 20 ? -10 : 18)).toFixed(1)}" fill="#5b6b75" font-size="${F.t}" text-anchor="middle">${n - 1}주 전</text>` : ''}
      ${cur ? `<circle cx="${X(cur.x).toFixed(1)}" cy="${Y(cur.y).toFixed(1)}" r="8.5" fill="#d9a21c" stroke="#14232e" stroke-width="2.5"><title>${esc(short(cur.d))}: 심리 ${cur.y} / 유동성 ${cur.x}</title></circle>${cl}` : ''}
    </svg>`;
  }
  function quadCol(BB) {
    const Q = quadPts(BB); if (!Q) return '<p class="w1-miss">사분면 자료를 읽지 못했습니다.</p>';
    const cur = Q.pts[Q.pts.length - 1], nm = quadName(cur);
    return `${quadSvg(Q.pts, false)}
      <p class="w1-qn"><b class="w1-qz q${['위험', '과열 주의', '바닥 탐색', '기회'].indexOf(nm)}">${esc(nm)}</b> ${esc(QZ[nm])}</p>
      <p class="w1-cap">점 하나 = 한 주(주 마지막 거래일) · 최근 ${fmt(Q.pts.length, 0)}주 궤적 · 진할수록 최근 · 점이 모인 범위를 확대 · 숫자는 <a href="#desk">Desk</a></p>`;
  }
  function quadOv(BB, cm) {
    const Q = quadPts(BB); if (!Q) return;
    const adv = (cm && cm.quad && (Array.isArray(cm.quad) ? cm.quad : [cm.quad]).filter(Boolean).length) ? (Array.isArray(cm.quad) ? cm.quad : [cm.quad]).filter(Boolean) : [quadAdvice(Q.pts)];
    openOv('심리 × 유동성 사분면 — 판단 보조', `<div class="w1-qbig">${quadSvg(Q.pts, true)}</div>
      <p class="w1-cap">점 하나 = 한 주(주 마지막 거래일) · 최근 ${fmt(Q.pts.length, 0)}주 궤적(${esc(short(Q.pts[0].d))} → ${esc(short(Q.pts[Q.pts.length - 1].d))}) · 화살표 = 움직인 방향 · 점선 = 중립선 3 · 풍향계 앱 사분면과 같은 값</p>
      ${adv.map(x => `<p data-g>${esc(x)}</p>`).join('')}<p class="w1-cap">숫자에 근거한 판단 보조입니다. 투자 권유가 아니며, 결정은 각자 하셔야 합니다.</p>`);
  }

  /* ---------- ② 산업 풍향계 — 그날 현황판(board) ---------- */
  function indCol(b, M) {
    if (!b || !(b.ind_top || []).length) return '<p class="w1-miss">산업 풍향계 자료가 아직 없습니다. 자세히 ›에서 풍향계 앱을 보세요.</p>';
    const ko = x => (x && M && M.IND_KO && M.IND_KO[x]) || x || '';
    const top = b.ind_top.slice(0, 5), bot = (b.ind_bottom || []).slice(0, 5), mx = Math.max(.5, ...top.concat(bot).map(x => Math.abs(x.chg || 0)));
    const row = x => `<li><span class="w1-in">${esc(ko(x.name))} <small>${esc(x.sector || '')}</small></span><span class="w1-ib"><i class="${x.chg >= 0 ? 'u' : 'd'}" style="width:${(Math.abs(x.chg || 0) / mx * 100).toFixed(1)}%"></i></span><b class="num ${cls(x.chg)}">${sgn(x.chg, 2, '%')}</b></li>`;
    return `<div class="w1-i2"><div><p class="w1-lab up">돈이 몰린 곳 5</p><ol class="w1-ind">${top.map(row).join('')}</ol></div>
      <div><p class="w1-lab dn">돈이 빠진 곳 5</p><ol class="w1-ind">${bot.map(row).join('')}</ol></div></div>`;
  }
  function nhChips(b) {
    if (!b || !(b.sectors || []).length) return '';
    const nh = b.sectors.slice().sort((p, q) => q.count - p.count), top40 = (b.top40 || []).length;
    return `<div class="w1-nhw"><p class="w1-lab">신고가 업종 <small>52주 신고가 시총 상위 ${fmt(top40, 0)}종목이 어느 업종에서 나왔나 · 누르면 종목</small></p><p class="w1-nh">${nh.map(s => `<button type="button" data-nh="${esc(s.name)}">${esc(s.name)} <b class="num">${fmt(s.count, 0)}</b></button>`).join('')}</p></div>`;
  }
  // 신고가 업종 칩 → 같은 날짜의 top40에서 그 업종의 종목을 표시. TOP100 보고서가 있는 종목만 링크(/top100/#co-소문자티커)
  const top100 = () => once('t100', () => get('/top100/data/reports.json').catch(() => null));
  async function nhOv(b, sec) {
    const L = (b.top40 || []).filter(x => x.sector === sec).sort((p, q) => (q.mcap || 0) - (p.mcap || 0));
    const R = (await top100()) || {};
    const has = t => Object.prototype.hasOwnProperty.call(R, String(t || '').toUpperCase());
    const row = x => { const t = String(x.t || ''), ko = has(t) && R[t.toUpperCase()].ko;
      const tk = has(t) ? `<a class="w1-tk" href="/top100/#co-${esc(t.toLowerCase())}" title="TOP100 기업 보고서">${esc(t)} ›</a>` : `<span class="w1-tk">${esc(t)}</span>`;
      return `<li>${tk}<span class="w1-nm"><b>${esc(ko || x.name || '')}</b>${ko && x.name ? ` <small>${esc(x.name)}</small>` : ''}${x.desc ? `<em>${esc(x.desc)}</em>` : ''}</span><span class="w1-ig">${esc(x.ind || '')}</span><b class="num ${cls(x.chg)}">${sgn(x.chg, 2, '%')}</b></li>`; };
    const n = L.filter(x => has(x.t)).length;
    openOv(`신고가 종목 — ${sec} ${fmt(L.length, 0)}`, L.length
      ? `<p class="w1-cap">${esc(short(b.date))} 마감 · 52주 신고가를 낸 시가총액 상위 종목 가운데 ${esc(sec)} 업종 · 시가총액 큰 순 · 오른쪽 숫자 = 그날 등락 · ${n ? `티커에 ›가 붙은 ${fmt(n, 0)}곳은 TOP100 기업 보고서로 이어진다` : 'TOP100 기업 보고서가 있는 종목은 없다'}</p><ol class="w1-nhl" data-textfit="off">${L.map(row).join('')}</ol>`
      : '<p class="w1-miss">이 업종의 신고가 종목 자료가 없습니다.</p>');
  }

  /* ---------- ③ 맥박 — 위험 바늘 · 낙폭 경고등 · 시장 체력(색과 한 단어, 숫자는 Desk) ---------- */
  function pulseCol(BB) {
    const d = BB.d || {}, t = BB.snapTurn || (CUT ? null : (d.mt || {}).turn), S = d.ts;
    if (!t) return CUT ? '<p class="w1-miss">이 판에는 그날 맥박 값이 저장돼 있지 않습니다(판에 맥박을 담기 시작한 12/12 판부터 그날 값을 보여 줍니다).</p>' : '<p class="w1-miss">맥박 자료를 읽지 못했습니다.</p>';
    const band = t.top_band || '', st = S && S.top && S.top[band], base = S && S.all;
    let lamp = '';
    if (st && base) { const r = st.dd5 / base.dd5, lv = r < .9 ? ['평소보다 낮음', 'lo'] : r <= 1.2 ? ['평소 수준', 'mid'] : r <= 1.8 ? ['평소의 1.5배 — 주의', 'hi'] : ['평소의 2배 넘음 — 경고', 'xx'];
      lamp = `<div class="w1-lamp ${lv[1]}"><i></i><p><span class="w1-lk">낙폭 경고등</span>한 달(20거래일) 안에 S&amp;P 500이 5% 넘게 빠진 비율 <b class="num">${fmt(st.dd5, 0)}%</b> <small>평소 ${fmt(base.dd5, 0)}%</small> · <em>${lv[0]}</em></p></div>`; }
    const TI = Object.entries(t.top_items || {}).filter(([, x]) => x > 0).sort((a, b) => b[1] - a[1]).slice(0, 3);
    const L = t.leaders || [], held = L.filter(x => !x.below50), k = held.length, n = L.length;
    const hw = !n ? null : k / n >= .75 ? ['버틴다', 'ok', '대장주가 아직 버틴다'] : k / n >= .5 ? ['갈렸다', 'mid', '대장주 일부가 꺾였다'] : ['무너진다', 'bad', '대장주가 무너지고 있다'];
    // 시장 체력 띠: 꺾인 대장주 = 회색(12/12 15:54 석스님 4번, 주황 대신)
    return `<div class="w1-risk"><div class="w1-rd">${dial(RISK_SEGS, Math.max(0, Math.min(1, (t.top_score || 0) / 100)), true)}</div>
        <p class="w1-rt"><span class="w1-lk">위험 바늘 <small>하락 전환 신호가 얼마나 쌓였나</small></span><b>${esc(band)}</b> <span class="num">${fmt(t.top_score, 0)}점</span><span class="w1-rr">${esc(RISK_LINE[band] || '')}</span></p></div>
      ${TI.length ? `<p class="w1-on">켜진 신호 · ${TI.map(([nm, x]) => `${esc(nm)} <b class="num">${fmt(x, 0)}</b>`).join(' · ')}</p>` : ''}
      ${lamp}
      ${hw ? `<div class="w1-hp ${hw[1]}"><p><span class="w1-lk">시장 체력</span><b>${hw[0]}</b><span class="w1-rr">${hw[2]} · 숫자 <a href="#desk">Desk</a></span></p>
        <span class="w1-dots" aria-hidden="true">${held.concat(L.filter(x => x.below50)).map(x => `<i class="${x.below50 ? 'dn' : 'up'}"></i>`).join('')}</span>
        <p class="w1-dl" data-textfit="off"><i class="up"></i>버팀 <i class="dn"></i>꺾임(50일 평균 아래) · 한 칸 = 대장주 하나</p></div>` : ''}
      ${fabLine(t.fab)}`;
  }

  /* ---------- 주도주 준비 · FTD (12/19 석스님 04:33·04:45 — 주문 O-picker-주도주준비도, 사전 등록 core/factors/fab/prereg.md)
     숫자는 market_turn.json turn.fab 그대로(지난 호는 snap.turn.fab — 없으면 칸 자체를 숨김). 사실 숫자·명단만, 예측 아님 → 회색 한 가지. ---------- */
  const ftdTxt = f => `${esc(short(f.date))} ${fmt(f.day_no, 0)}일차${f.failed ? ' · 그 뒤 FTD 날 저가 이탈' : ''}`;
  function ftdLine(F) {
    if (!F) return '';
    const a = F.v1, b = F.v2;
    if (!a && !b) return '';
    if (a && b && a.date === b.date) return `<p class="w1-ftd"><span class="w1-lk">FTD</span>${ftdTxt(a)}(ETF·거래소 거래량 모두)</p>`;
    if (a) return `<p class="w1-ftd"><span class="w1-lk">FTD</span>${ftdTxt(a)}(ETF 거래량) · 거래소 거래량 기준 아님</p>`;
    return `<p class="w1-ftd"><span class="w1-lk">FTD</span>${ftdTxt(b)}(거래소 거래량) · ETF 거래량 기준 아님</p>`;
  }
  function fabLine(f) {
    if (!f || f.setup_n == null) return '';
    return `<div class="w1-fab">${ftdLine(f.ftd)}
      <p><span class="w1-lk" title="사실 숫자 · 예측 아님">주도주 준비</span>매수 조건 갖춘 종목 <b class="num">${fmt(f.setup_n, 0)}개</b>${f.setup_n_20d == null ? '' : ` · 20일 전 <span class="num">${fmt(f.setup_n_20d, 0)}개</span>`} · 리더 비율 <span class="num">${fmt(f.leader_share, 1)}%</span> · 50·200일선 모두 위 <span class="num">${fmt(f.breadth_50_200, 1)}%</span>
        <button type="button" class="w1-btn w1-fbx" data-fab="1">자세히 ›</button></p></div>`;
  }
  function fabOv(f) {
    const nm = x => `<a href="#chart/${encodeURIComponent(x.t)}"><b>${esc(x.t)}</b>${x.n && x.n !== x.t ? ` <small>${esc(x.n)}</small>` : ''}</a>`;
    const S = f.setup || [], T = f.sf_top || [], B = (f.ftd || {}).base;
    const ftdBox = ftdLine(f.ftd) + (B ? `<p class="w1-cap">2005년 이후 FTD ${fmt(B.n, 0)}번 중 ${fmt(B.success, 0)}%만 성공 · 11일차 이후 늦은 FTD ${fmt(B.late_n, 0)}번 중 ${fmt(B.late_success, 0)}% 성공(참고 숫자, 판정 아님)</p>` : '');
    const v2 = (f.ftd || {}).v2, v1 = (f.ftd || {}).v1;
    const v2note = v1 && v2 && v1.date !== v2.date ? `<p class="w1-cap">거래소 거래량 기준 직전 FTD는 ${ftdTxt(v2)}. 고점·바닥 점수의 FTD는 지금처럼 ETF 거래량(SPY·QQQ)으로 집계합니다.</p>` : '';
    return `<p class="w1-cap">실제 수치 · 예측 아님 · ${esc(short(f.asof))} 마감 · S&amp;P 500 + 시총 상위 100 중 1년 넘게 거래된 ${fmt(f.n, 0)}종목</p>
      <div class="w1-fab w1-fab-o">${ftdBox}${v2note}</div>
      <h3 class="w1-oq">매수 조건 갖춘 종목 <small>${fmt(f.setup_n, 0)}개${f.setup_n_20d == null ? '' : ` · 20일 전 ${fmt(f.setup_n_20d, 0)}개`}${S.length < f.setup_n ? ` · 석스 Fab 높은 순 ${fmt(S.length, 0)}개` : ''}</small></h3>
      ${S.length ? `<table class="bf-tbl w1-ftb" data-textfit="off"><thead><tr><th>종목</th><th>석스 Fab</th><th>50일선 거리</th><th>수축</th></tr></thead><tbody>${S.map(x => `<tr><td>${nm(x)}</td><td class="num">${fmt(x.sf, 0)}</td><td class="num">${sgn(x.ext, 1, '%')}</td><td class="num">${fmt(x.tight, 2)}</td></tr>`).join('')}</tbody></table>` : '<p class="w1-cap">이날 조건을 모두 갖춘 종목이 없습니다.</p>'}
      <p class="w1-cap">매수 조건 = 미너비니 추세 조건 8개 모두 + 52주 고점에서 10% 안 + 50일선 위 10% 안 + 수축 0.40 이하. 수축 = 10일 종가 폭 ÷ 60일 종가 폭(작을수록 변동성이 작음).</p>
      <h3 class="w1-oq">석스 Fab 상위 <small>실적 가속 2 · 변동성 수축 1</small></h3>
      <table class="bf-tbl w1-ftb" data-textfit="off"><thead><tr><th>종목</th><th>석스 Fab</th><th>추세 조건</th></tr></thead><tbody>${T.map(x => `<tr><td>${nm(x)}</td><td class="num">${fmt(x.sf, 0)}</td><td><span class="w1-tt${x.tt ? ' on' : ''}">${x.tt ? '통과' : '밖'}</span></td></tr>`).join('')}</tbody></table>
      <p data-g>석스 Fab은 실적 증가세가 빨라지고 주가 변동성이 줄어든 정도를 매긴 점수다. 앞으로 오를 종목을 가려내는 힘은 약했다. 준비도 숫자는 지수가 오를지 내릴지를 맞히지 못했고, 급락 위험도 뚜렷이 가려내지 못했다.</p>
      <p class="w1-cap">리더 비율 = 추세 조건 8개를 모두 통과한 종목 비율 · 50·200일선 모두 위 = 종가가 두 평균선 위에 함께 있는 종목 비율(Desk의 '200일선 위 비율'과 다른 숫자). 실적은 공시일 기준, 실적 자료가 없는 종목은 실적 칸을 가운데(50)로 둔다.</p>`;
  }


  /* ---------- 12/20 석스님 "심리 유동성 사분면 이걸 직관적으로 바꾸자.. 한줄에. 증시 풍향계, 유동성, 심리, 맥박 4개의 계기판" ----------
     유동성 = series.json lq(1~5, 앱 유동성 바늘과 같은 값) · 심리 = 공포탐욕(tc_fg, 0~100) 큰 바늘 + AAII 강세−약세(tc_aaii) 작은 표식.
     섞지 않고 각각 — 백테스트(core/council/2026-12-20-sentiment-mix, 2012~2026 주 773개): 표본 밖에서 공포탐욕 하나가 섞은 것보다 나았고,
     둘 다 3년 평균보다 1표준편차 아래('둘 다 공포')일 때 4주·13주 성적이 가장 좋았다(흔들림도 큼). 기준값은 core/series/sent_mix.json. */
  const sentMix = () => once('smix', () => get('../core/series/sent_mix.json').catch(() => null));
  const atI = BB => { const S = (BB.d || {}).s; if (!S || !(S.dates || []).length) return null; const ds = S.dates, lat = (BB.d || {}).lat || {};
    const i = idxOf(ds, CUT || lat.date || ds[ds.length - 1]); return i < 0 ? null : {S, ds, C: S.cols || {}, i}; };
  const lastN = (a, i, n) => { const o = []; for (let k = i; k >= 0 && o.length < n; k--) if (a[k] != null && !isNaN(a[k])) o.push(a[k]); return o; };
  const LQ_ACT = {'경색': '돈줄이 막혔다 — 지키는 게 먼저', '긴축': '돈줄이 마르는 쪽 — 비중 확대는 천천히', '중립': '자금 흐름은 보통', '우호': '돈이 잘 도는 쪽 — 계획대로', '풍부': '돈이 넘친다 — 과열만 조심'};
  function liqCol(BB) {
    const X = atI(BB); if (!X) return '<p class="w1-miss">유동성 자료를 읽지 못했습니다.</p>';
    const {C, i} = X, v = (C.lq || [])[i], v0 = (C.lq || [])[i - 5], lab = labLQ(v); if (v == null) return '<p class="w1-miss">이 판 기준일의 유동성 값이 없습니다.</p>';
    const segs = LQ_Z.map((z, k) => ({to: (k + 1) / 5, color: LQV[k][0], label: z, ink: LQV[k][1]}));
    const mv = v0 == null ? '' : `1주 전 ${n2(v0, 1)} → <b class="${v > v0 ? 'up' : v < v0 ? 'down' : ''}">${v > v0 ? '▲' : v < v0 ? '▼' : '–'} ${n2(Math.abs(v - v0), 1)}</b>`;
    return `<div class="w1-gd">${dial(segs, (v - 1) / 4, true)}</div>
      <p class="w1-gv"><b class="num" style="color:${LQI[LQ_Z.indexOf(lab)]}">${n2(v, 1)}</b>${pillS(LQV, LQ_Z.indexOf(lab) + 1, lab)}<small>/ 5</small></p>
      <p class="w1-ga">${esc(LQ_ACT[lab] || '')}</p><p class="w1-gm">${mv}${mv ? ' · ' : ''}6지표 3개월 변화</p>`;
  }
  const FG_Z = [[25, '극공포'], [45, '공포'], [55, '중립'], [75, '탐욕'], [101, '극탐욕']];
  const fgLab = v => (FG_Z.find(z => v < z[0]) || FG_Z[4])[1];
  const PHI = z => 1 / (1 + Math.exp(-1.702 * z));   // 표준정규 누적(근사) — z를 0~100 위치로
  function sentState(BB, SM) {
    const X = atI(BB); if (!X || !SM || !SM.z) return null; const {C, i, ds} = X, Z = SM.z;
    const f5 = lastN(C.tc_fg || [], i, 5), a = lastN(C.tc_aaii || [], i, 1)[0];
    if (!f5.length) return null;
    const fg = f5[0], fgm = f5.reduce((p, q) => p + q, 0) / f5.length, zf = (fgm - Z.fg_mu) / Z.fg_sd, za = a == null ? null : (a - Z.aa_mu) / Z.aa_sd;
    const lo = zf < -1 && za != null && za < -1, hi = zf > 1 && za != null && za > 1;
    const st = lo ? ['둘 다 공포', 'lo', 'both_fear'] : hi ? ['둘 다 탐욕', 'hi', 'both_greed'] : zf < -1 ? ['공포탐욕만 공포', 'lo1', 'fg_only_fear'] : za != null && za < -1 ? ['AAII만 공포', 'lo1', 'aaii_only_fear'] : ['쏠림 없음 — 둘 다 보통', 'mid', 'all'];
    return {fg, fgm, a, zf, za, st, d: ds[i], ob: lastN(C.obs_aaii || [], i, 1)[0]};
  }
  function sentSvg(fg, pa) {
    const cx = 120, cy = 118, R = 98, r = 62, P = (f, rr) => { const t = Math.PI * (1 - f); return [cx + rr * Math.cos(t), cy - rr * Math.sin(t)]; };
    const cols = ['#1d4ed8', '#0ea5e9', '#cfd8e3', '#f97316', '#dc2626'], ink = ['#fff', '#06141f', '#14232e', '#1a0d02', '#fff'];
    let s = '', from = 0;
    FG_Z.forEach((z, k) => { const to = Math.min(100, z[0]) / 100, [x0, y0] = P(from, R), [x1, y1] = P(to, R), [x2, y2] = P(to, r), [x3, y3] = P(from, r);
      s += `<path d="M${x0} ${y0}A${R} ${R} 0 0 1 ${x1} ${y1}L${x2} ${y2}A${r} ${r} 0 0 0 ${x3} ${y3}Z" fill="${cols[k]}" stroke="#fff" stroke-width="2"/>`;
      if (to - from > .12) { const [tx, ty] = P((from + to) / 2, (R + r) / 2); s += `<text x="${tx}" y="${ty + 4.5}" text-anchor="middle" font-size="${z[1].length > 2 ? 12.5 : 14}" font-weight="800" fill="${ink[k]}">${z[1]}</text>`; }
      from = to; });
    // AAII = 반원 바깥 테두리의 금색 ◆(12/20 아스트라·네온 같은 의견) · 왼쪽 끝 옅은 점선 = 3년 평균 −1표준편차 아래(공포 극단 띠)
    { const lo = PHI(-1), [p0x, p0y] = P(0, R + 9), [p1x, p1y] = P(lo, R + 9); s += `<path d="M${p0x} ${p0y}A${R + 9} ${R + 9} 0 0 1 ${p1x.toFixed(1)} ${p1y.toFixed(1)}" fill="none" stroke="#1d4ed8" stroke-width="3" stroke-dasharray="3 3" opacity=".45"/>`; }
    if (pa != null) { const [mx, my] = P(pa / 100, R + 10); s += `<path d="M${mx.toFixed(1)} ${(my - 7).toFixed(1)}L${(mx + 6).toFixed(1)} ${my.toFixed(1)}L${mx.toFixed(1)} ${(my + 7).toFixed(1)}L${(mx - 6).toFixed(1)} ${my.toFixed(1)}Z" fill="#c9971f" stroke="#fff" stroke-width="1.2"/>`; }
    const ang = (Math.min(1, Math.max(0, fg / 100)) - .5) * 180;
    s += `<g style="transform-origin:${cx}px ${cy}px;transform:rotate(${ang}deg)"><path d="M${cx - 6} ${cy}L${cx} ${cy - r + 4}L${cx + 6} ${cy}Z" fill="#14232e"/></g><circle cx="${cx}" cy="${cy}" r="10" fill="#14232e"/><circle cx="${cx}" cy="${cy}" r="4" fill="#9c7a2b"/>`;
    return `<svg viewBox="0 -18 240 152" aria-hidden="true">${s}</svg>`;
  }
  const BTL = (SM, k) => { const x = (((SM || {}).bt || {}).states || {})[k], a = (((SM || {}).bt || {}).states || {}).all; return x && a ? `과거 같은 구간 ${fmt(x.n, 0)}주 · 4주 뒤 평균 <b class="num ${cls(x.f4)}">${sgn(x.f4, 1, '%')}</b>(평소 ${sgn(a.f4, 1, '%')}) · 한 달 안 −5% 하락 ${fmt(x.dd5, 0)}%(평소 ${fmt(a.dd5, 0)}%)` : ''; };
  function sentCol(BB, SM) {
    const T = sentState(BB, SM); if (!T) return '<p class="w1-miss">심리 자료를 읽지 못했습니다.</p>';
    const pa = T.za == null ? null : Math.round(PHI(T.za) * 100), lb = fgLab(T.fg), k = FG_Z.findIndex(z => z[1] === lb);
    const pos = z => z == null ? '' : z < -1 ? '3년 중 낮은 쪽 끝' : z < -.4 ? '3년 평균보다 낮음' : z <= .4 ? '3년 평균 수준' : z <= 1 ? '3년 평균보다 높음' : '3년 중 높은 쪽 끝';
    return `<div class="w1-gd">${sentSvg(T.fg, pa)}</div>
      <p class="w1-gv"><b class="num" style="color:${TCI[k]}">${fmt(T.fg, 0)}</b><span class="w1-pill" style="background:${TCV[k][0]};color:${TCV[k][1]}">${lb}</span><small>공포탐욕</small></p>
      <p class="w1-gs"><i class="w1-am" aria-hidden="true">◆</i>AAII 강세−약세 <b class="num">${T.a == null ? '—' : sgn(T.a, 1, '%p')}</b> · ${esc(pos(T.za))}${T.ob ? ` <small>주간 ${esc(short(T.ob))}</small>` : ''}</p>
      <p class="w1-gb ${T.st[1]}"><b>${esc(T.st[0])}</b>${T.st[1] === 'lo' ? '<span>반등 성적은 좋았지만 급락 위험도 2배</span>' : T.st[1] === 'hi' ? '<span>석 달 성적이 평소보다 약했다</span>' : ''}</p>`;
  }
  /* 맥박 — 계기판 줄 칸(위험 바늘 + 경고등·시장 체력 한 줄씩). 전체(켜진 신호·주도주 준비·대장주 칩·시장 폭)는 '자세히' */
  function pulseMini(BB) {
    const d = BB.d || {}, t = BB.snapTurn || (CUT ? null : (d.mt || {}).turn), S = d.ts;
    if (!t) return CUT ? '<p class="w1-miss">이 판에는 그날 맥박 값이 저장돼 있지 않습니다.</p>' : '<p class="w1-miss">맥박 자료를 읽지 못했습니다.</p>';
    const band = t.top_band || '', st = S && S.top && S.top[band], base = S && S.all, k = RISK_SEGS.findIndex(g => g.label === band);
    let lamp = '';
    if (st && base) { const r = st.dd5 / base.dd5, lv = r < .9 ? ['평소보다 낮음', 'lo'] : r <= 1.2 ? ['평소 수준', 'mid'] : r <= 1.8 ? ['평소의 1.5배', 'hi'] : ['평소의 2배 넘음', 'xx'];
      lamp = `<p class="w1-gl ${lv[1]}"><i></i>낙폭 경고등 <b class="num">${fmt(st.dd5, 0)}%</b> <small>평소 ${fmt(base.dd5, 0)}%</small> · <em>${lv[0]}</em></p>`; }
    const L = t.leaders || [], held = L.filter(x => !x.below50).length, n = L.length;
    const hw = !n ? '' : `<p class="w1-gh ${held / n >= .75 ? 'ok' : 'mid'}">시장 체력 <b>${held / n >= .75 ? '버틴다' : held / n >= .5 ? '갈렸다' : '무너진다'}</b> <span class="num">${held}/${n}</span><span class="w1-dots" aria-hidden="true">${L.map(x => `<i class="${x.below50 ? 'dn' : 'up'}"></i>`).join('')}</span></p>`;
    return `<div class="w1-gd">${dial(RISK_SEGS, Math.max(0, Math.min(1, (t.top_score || 0) / 100)), true)}</div>
      <p class="w1-gv"><b class="num" style="color:${k >= 3 ? '#b4532a' : '#14232e'}">${fmt(t.top_score, 0)}</b><span class="w1-pill" style="background:${(RISK_SEGS[k] || {}).color || '#e2e8ec'};color:${(RISK_SEGS[k] || {}).ink || '#14232e'}">${esc(band)}</span><small>위험 바늘</small></p>
      <p class="w1-ga">${esc(RISK_LINE[band] || '')}</p>${lamp}${hw}`;
  }
  function windMini(BB) {
    const W = (BB.d || {}).w; if (!W || !(W.dates || []).length) return '<p class="w1-miss">풍향계 자료를 읽지 못했습니다.</p>';
    const k = windK(W); if (k < 0) return '<p class="w1-miss">이 판 기준일의 풍향계 값이 없습니다.</p>'; const v = W.w[k], v0 = k >= 5 ? W.w[k - 5] : null, p3 = (W.pct3y || [])[k];
    const zs = (W.zones || []).slice().sort((a, b) => a.from - b.from); let z = zs[0] || {}; zs.forEach(x => { if (v >= x.from) z = x; });
    const st = (((W.stats || {}).spx || {})['60'] || {})[z.name];
    const mv = v0 == null || v == null ? '' : `1주 전 ${n2(v0, 1)} → <b class="${v > v0 ? 'up' : v < v0 ? 'down' : ''}">${v > v0 ? '▲' : v < v0 ? '▼' : '–'} ${n2(Math.abs(v - v0), 1)}</b>`;
    return `<div class="w1-gd w1-gdw">${gauge(v, zs)}</div>
      <p class="w1-gv"><b class="num" style="color:${esc(z.color)};filter:brightness(.75) saturate(1.2)">${v == null ? '—' : n2(v, 1)}</b><span class="w1-zn" style="background:${esc(z.color)}">${esc(zw(z.name))}</span><small>/ 100</small></p>
      <p class="w1-ga">지금은 <b>${esc(z.act || '')}</b>${POS3Y(p3) ? ' · ' + esc(POS3Y(p3)) : ''}</p><p class="w1-gm">${mv}</p>
      ${st ? `<p class="w1-gm">이 구간 ${fmt(st.n, 0)}일 뒤 석 달 S&amp;P 평균 <b class="num ${cls(st.mean)}">${sgn(st.mean, 1, '%')}</b> · 오른 비율 ${fmt(st.win, 0)}%</p>` : ''}`;
  }
  /* 총평 — 계기판 넷 + 산업 풍향계를 모은 규칙 문장(1~2줄, AI 아님). 위험 바늘 > 심리 극단 > 유동성 > 풍향계 순으로 무게 */
  function verdict(BB, SM, b, M) {
    const W = (BB.d || {}).w, k = W ? windK(W) : -1, v = k >= 0 ? W.w[k] : null;
    const zs = W ? (W.zones || []).slice().sort((a, c) => a.from - c.from) : []; let z = zs[0] || {}; zs.forEach(x => { if (v >= x.from) z = x; });
    const X = atI(BB), lq = X ? (X.C.lq || [])[X.i] : null, lql = labLQ(lq), T = sentState(BB, SM);
    const t = BB.snapTurn || (CUT ? null : ((BB.d || {}).mt || {}).turn), band = t ? t.top_band : '';
    const ko = x => (x && M && M.IND_KO && M.IND_KO[x]) || x || '';
    const top = b && (b.ind_top || []).length ? b.ind_top.slice(0, 2).map(x => ko(x.name)).join('·') : '';
    const parts = [v != null ? `바람 ${zw(z.name)}(${n2(v, 0)})` : '', lql ? `돈 흐름 ${lql}` : '', T ? `심리 ${fgLab(T.fg)}${T.st[1] === 'lo' || T.st[1] === 'hi' ? '·' + T.st[0] : ''}` : '', band ? `맥박 ${band}` : ''].filter(Boolean);
    const risk = ['위험', '심각'].includes(band), fear = T && T.st[1] === 'lo', greed = T && T.st[1] === 'hi';
    const act = risk ? '하락 전환 신호가 많다. 신규 매수보다 가진 주식을 지키는 쪽.'
      : fear ? '투자심리가 공포로 쏠린 구간이다. 과거엔 이런 때 분할 매수가 나았지만 변동성이 커서 한 번에 다 사지 않는다.'
      : greed ? '모두가 낙관하는 구간이다. 추격 매수는 줄이고 계획한 비중을 넘지 않는다.'
      : ['경색', '긴축'].includes(lql) ? (band === '경계' ? '돈줄이 마르고 하락 전환 신호도 늘었다. 비중 확대는 천천히, 지지선에서만.' : '돈줄이 마르는 쪽이라 비중 확대는 천천히.')
      : band === '경계' ? '하락 전환 신호가 늘고 있다. 가진 주식은 지키고 신규 매수는 조심.'
      : '쏠린 신호가 없다. 정해 둔 계획대로.';
    return `${parts.map(esc).join(' · ')}${top ? ` · 돈은 ${esc(top)}로` : ''}. ${act}`;
  }

  function sentNote(SM) {
    const B0 = (SM || {}).bt; if (!B0) return '';
    const o4 = B0.ic4_oos || {}, S = B0.states || {}, r = (k, nm) => S[k] ? `<tr><th>${nm}</th><td class="num">${fmt(S[k].n, 0)}주</td><td class="num ${cls(S[k].f4)}">${sgn(S[k].f4, 2, '%')}</td><td class="num ${cls(S[k].f13)}">${sgn(S[k].f13, 2, '%')}</td><td class="num">${fmt(S[k].dd5, 0)}%</td></tr>` : '';
    return `<div class="w1-snote"><p data-g>공포탐욕은 큰 바늘, AAII는 작은 표식(금색 ▲ = AAII의 3년 위치)이다. 둘 다 앞으로의 지수를 맞히는 힘은 약해 참고로만 본다.</p>
      <table class="bf-tbl w1-ftb" data-textfit="off"><thead><tr><th>구간(3년 평균 ±1표준편차 밖)</th><th>주</th><th>4주 뒤</th><th>13주 뒤</th><th>한 달 안 −5%</th></tr></thead><tbody>${r('both_fear', '둘 다 공포')}${r('fg_only_fear', '공포탐욕만 공포')}${r('aaii_only_fear', 'AAII만 공포')}${r('both_greed', '둘 다 탐욕')}${r('all', '전체 평균')}</tbody></table>
      <p class="w1-cap">S&amp;P 500 수익률 · 다음 거래일 종가부터 · 자료 CNN 공포탐욕·AAII 주간 설문·Yahoo ^GSPC</p></div>`;
  }

  /* ---------- Brief 한 쪽 ---------- */
  async function brief(el, date, sub) {
    const h0 = location.hash, gone = () => location.hash !== h0;   // 받는 사이 다른 판·탭으로 가면 그리지도, 공용 상태(BB.cut·CUT)를 바꾸지도 않음(12/12 GPT안 app-review-2 high를 w1에도)
    let e; try { e = await loadEd(date); } catch (err) { if (!gone()) el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
    const BB = await boards(); if (gone()) return true; if (!BB || !BB.d) return false;
    D.cur = edDate(e); archFill(D.cur);
    BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';
    const past = await isPast(date); if (gone()) return true;
    CUT = past && e.asof ? String(e.asof).slice(0, 10) : '';
    BB.snapTurn = past && e.snap && e.snap.turn ? e.snap.turn : null;
    const hidePulse = past && !BB.snapTurn;
    const lat = BB.d.lat || {};
    const [PB, b, M, SM] = await Promise.all([past ? pastBand(e) : '', boardNear(lat), meta().catch(() => null), sentMix(), zoneWords()]);
    // 신고가 칩(12/12 GPT안 past-gaps-2, B 판정): 그날 현황판(board)에 있으면 그대로, 지난 호인데 현황판에 없으면 서버가 매일 남긴 core/data/newhigh/<기준일>.json(t40_ret.py newhigh), 그것도 없으면 숨김
    const nh = b && (b.sectors || []).length ? b : CUT ? await newHighOf(CUT) : null;
    if (gone()) return true;
    const B = e.brief || {}, R = B.regime || B.phase || {}, N = e.nums || {}, Y = B.yesterday, sig = B.signals || [], noi = B.noise || [];
    const ttl = x => fillNums(x.what || '', N);
    const ledger = Y ? (typeof Y === 'string' ? fillNums(Y, N) : `${Y.n && Y.hit != null ? `<b class="num">${fmt(Y.n, 0)}건 중 ${fmt(Y.hit, 0)} 맞음</b> ` : ''}${fillNums(Y.text || '', N)}`)
      : '첫 채점은 12/11 마감 예측부터 나온다. 20건이 쌓이기 전에는 비율 대신 건수만 싣는다.';
    const fb = ['규칙값', '코드판'].includes(B.by) ? '오늘은 판단이 빠져 숫자 칸만 실었다.' : B.fallback || B.by === '편집장 대체' ? '오늘 판단은 편집장이 대신 정리했다.' : '';
    el.classList.add('op');
    el.innerHTML = `${head(e)}${PB}<div class="w1b${past ? ' w1-pst' : ''}">
      <section class="w1-reg" aria-label="지금 국면"><p class="w1-k">지금 국면</p><div><h1 data-textfit="off">${esc(R.name || '판단 빠짐')}</h1>${R.why || R.line ? `<p data-g>${fillNums(R.why || R.line, N)}</p>` : ''}</div></section>
      <div class="w1-four${hidePulse ? ' w1-3g' : ''}">
        <section class="w1-col w1-gc" aria-label="증시 풍향계"><header class="w1-h"><h2>증시 풍향계</h2><small>심리와 돈의 흐름</small><button type="button" class="w1-more" data-more="wind">자세히 ›</button></header>${windMini(BB)}</section>
        <section class="w1-col w1-gc" aria-label="유동성"><header class="w1-h"><h2>유동성</h2><button type="button" class="w1-more" data-more="lq">자세히 ›</button></header>${liqCol(BB)}</section>
        <section class="w1-col w1-gc" aria-label="심리"><header class="w1-h"><h2>심리</h2><button type="button" class="w1-more" data-more="tc">자세히 ›</button></header>${sentCol(BB, SM)}</section>
        ${hidePulse ? '' : `<section class="w1-col w1-gc" aria-label="맥박"><header class="w1-h"><h2>맥박</h2><button type="button" class="w1-more" data-more="pulse">자세히 ›</button></header>${pulseMini(BB)}</section>`}
      </div>
      <p class="w1-vd"><b>총평</b><span data-g>${verdict(BB, SM, b, M).replace(/ · /g, "\u00a0· ")}</span></p>
      <section class="w1-col w1-icol" aria-label="산업 풍향계"><header class="w1-h"><h2>산업 풍향계</h2><small>바람이 어디로 부나${b && b.date ? ` · 약 145개 세부 산업 · 시가총액 가중 · ${esc(short(b.date))} 마감` : ''}</small><button type="button" class="w1-more" data-more="ind">자세히 ›</button></header>${indCol(b, M)}<div class="w1-isub">${nhChips(nh)}<div class="w1-wind">${secChips(BB)}</div></div></section>
      <div class="w1-foot">
        <section class="w1-sg"><p class="w1-lab">신호 <small>눈여겨볼 것 · 누르면 이유</small></p>${sig.length ? `<ol>${sig.map((x, i) => `<li><button type="button" data-sig="s${i}"><span class="num">${i + 1}</span>${ttl(x)}</button></li>`).join('')}</ol>` : '<p class="w1-miss">오늘 판에 없음</p>'}</section>
        <section class="w1-ns"><p class="w1-lab">소음 <small>넘겨도 될 것 · 누르면 이유</small></p>${noi.length ? `<ol>${noi.map((x, i) => `<li><button type="button" data-sig="n${i}">${ttl(x)}</button></li>`).join('')}</ol>` : '<p class="w1-miss">오늘 판에 없음</p>'}</section>
        <section class="w1-ld"><p class="w1-lab">판단 장부 <small>지난 예측이 맞았나</small></p><p class="w1-lt" data-g>${ledger}</p>
          ${(B.ifthen || []).length ? `<button type="button" class="w1-btn" data-more="ifthen">조건판 · ${fmt(B.ifthen.length, 0)}줄 ›</button>` : ''}<div id="bf-lock"></div>
          ${fb ? `<p class="w1-cap">${fb}</p>` : ''}</section>
      </div></div>`;
    gloss(el); mvBind(el, N, e.asof);
    const sigOv = id => { const x = (id[0] === 's' ? sig : noi)[+id.slice(1)]; if (!x) return;
      openOv(id[0] === 's' ? '신호 — 눈여겨볼 것' : '소음 — 넘겨도 될 것', `<h3 class="w1-oq">${fillNums(x.what || '', N)}</h3>${lines(x.why).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}`, c => mvBind(c, N, e.asof)); };
    el.querySelectorAll('[data-sig]').forEach(btn => btn.onclick = () => sigOv(btn.dataset.sig));
    const more = k => {
      if (k === 'wind') windOv('증시 풍향계 — 전체 화면', 'wind', 'brief');
      else if (k === 'ind') windOv('산업 풍향계 — 전체 표·강세주·약세주·신고가', 'ind', 'brief-ind');
      else if (k === 'pulse') { const go = () => openOv('맥박 — 위험 바늘 · 낙폭 경고등 · 시장 체력', CUT && !BB.snapTurn ? '<p class="w1-miss">이 판에는 그날 맥박 값이 저장돼 있지 않습니다.</p>' : `${PB && !BB.snapTurn ? PB : ''}<div class="w1-pov">${pulseCol(BB)}</div>${BB.healthBox ? BB.healthBox() : ''}${BB.pulse()}${BB.leaders()}`, c => { BB.bind(c); c.querySelectorAll('[data-fab]').forEach(btn => btn.onclick = () => { const t = BB.snapTurn || (CUT ? null : ((BB.d || {}).mt || {}).turn); if (t && t.fab) openOv('주도주 준비 — 매수 조건 갖춘 종목 · 석스 Fab', fabOv(t.fab)); }); });
        (BB.loadKR ? BB.loadKR() : Promise.resolve()).catch(() => null).then(() => { if (location.hash === h0) go(); }); }
      else if (k === 'tc' || k === 'lq') openOv(k === 'tc' ? '심리 — 공포탐욕 · AAII · 10지표' : '유동성 — 6지표 · 보조판', `${k === 'tc' ? sentNote(SM) : ''}<div class="w1-slot"></div>`, c => flow(c.querySelector('.w1-slot'), date).then(() => { CUT = past && e.asof ? String(e.asof).slice(0, 10) : ''; }));
      else if (k === 'quad') {   // 12/20 계기판 줄로 바꾼 뒤에도 옛 단추·주소용으로 남김
 const h0 = location.hash; cmNear(CUT || (BB.d.lat || {}).date || '').catch(() => null).then(cm => { if (location.hash === h0) quadOv(BB, cm); }); }   // 코멘트를 받는 사이 다른 판·탭으로 가면 열지 않음(12/12 GPT안 wind-past-2 중 이 줄만)
      else if (k === 'ifthen') openOv('조건판 — 무엇이 바뀌면 판단을 바꾸나', BB.ifthen(B.ifthen, N, e.asof), c => { BB.bind(c); mvBind(c, N, e.asof); });
    };
    el.querySelectorAll('[data-more]').forEach(btn => btn.onclick = () => more(btn.dataset.more));
    el.querySelectorAll('[data-nh]').forEach(btn => btn.onclick = () => nhOv(nh, btn.dataset.nh));
    el.querySelectorAll('[data-fab]').forEach(btn => btn.onclick = () => { const t = BB.snapTurn || (CUT ? null : ((BB.d || {}).mt || {}).turn); if (t && t.fab) openOv('주도주 준비 — 매수 조건 갖춘 종목 · 석스 Fab', fabOv(t.fab)); });
    const sb = el.querySelector('.w1-wind');
    const bindPer = () => sb.querySelectorAll('[data-per]').forEach(btn => btn.onclick = () => { BB.secPer = btn.dataset.per; sb.innerHTML = secChips(BB); bindPer(); });
    if (sb) bindPer();
    if (B.locked_seat) lockSlot(D.cur, B.locked_seat.vault);
    if (sub === 'wind' || sub === 'ind' || sub === 'pulse') more(sub);
    const F0 = window.__bfFocus; window.__bfFocus = null;   // 12/13 GPT 검토 14번 — Front 내일 갈림길에서 왔으면 조건판의 그 줄을 열어 보임
    fitBrief(el);
    if (F0 && F0.hash === location.hash && Number.isInteger(F0.ift) && (B.ifthen || [])[F0.ift]) { more('ifthen'); const r = document.querySelectorAll('.w1-oc .bf-ift .row')[F0.ift]; if (r) { r.classList.add('fr-back'); r.scrollIntoView({block: 'center'}); setTimeout(() => r.classList.remove('fr-back'), 2000); } }   // 옛 주소 #brief/wind 등은 그 칸의 전체 화면을 바로 연다
    return true;
  }

  /* 12/21 금융 스레드 — Brief 한 쪽 자동 맞춤(기준 1366×1024 넘침 0): 넓은 화면에서 쪽이 창보다 길면 f1→f3 단계를 하나씩 붙인다.
     글꼴·textfit이 늦게 끝나도 맞게 조금 뒤 한 번 더, 창 크기가 바뀌면 다시. */
  const FIT = ['f1', 'f2', 'f3', 'f4'];
  function fitBrief(el) {
    const run = () => { if (!el.isConnected || !el.classList.contains('on')) return; el.classList.remove(...FIT); if (innerWidth < 1100) return;
      const ic = el.querySelector('.w1-icol'); for (const c of FIT) { if (document.documentElement.scrollHeight <= innerHeight + 1 && (!ic || ic.scrollHeight <= ic.clientHeight + 1)) break; el.classList.add(c); } };
    run(); (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => setTimeout(run, 60)); setTimeout(run, 900);
    if (!window.__w1Fit) { window.__w1Fit = true; let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(() => { const v = document.getElementById('v-brief'); if (v && v.classList.contains('on') && v.querySelector('.w1b')) fitBrief(v); }, 150); }); }
  }

  /* ---------- Flow 한 쪽 — 심리·유동성 ---------- */
  const MANUAL = new Set(['fg', 'pc', 'aaii', 'margin']), SIGNED = new Set(['aaii', 'margin', 'dev', 'fed', 'nl', 'm2', 'effr', 'dxy', 'bank']);
  // 입력 점검(앱 inputHealth와 같은 기준 — 12/11 외부 검수): 기대 지연(일)
  const STALE_MAX = {us10y: [4, '10년물'], lq_hy: [4, '하이일드'], hy: [4, '하이일드'], fg: [4, '공포탐욕'], pc: [4, '풋콜'], vixts: [4, 'VIX 기간구조'], effr: [4, 'EFFR'],
    aaii: [10, 'AAII'], fed: [10, '연준자산'], nl: [10, '순유동성'], nfci: [10, 'NFCI'], bank: [14, '은행신용'], margin: [50, '신용융자'], m2: [75, 'M2']};
  const STALE = ['fg', 'pc', 'aaii', 'margin', 'hy', 'vixts', 'vix', 'us10y', 'fed', 'nl', 'm2', 'effr', 'lq_hy', 'bank', 'nfci'];
  // 방향·속도 경고(앱 WARN과 같은 규칙 — 점수와 따로 빨간 줄)
  const WARN = {
    hy: (C, i) => { const c = C.tc_hy || [], v = c[i], v0 = c[i - 63]; if (v == null || v0 == null) return ''; const ch = (v - v0) * 100; return ch >= 50 ? `신용 경계 · 하이일드 3개월 +${Math.round(ch)}bp — 빠르게 벌어지는 중(돈줄이 마르는 신호)` : ''; },
    vix: (C, i) => { const v = (C.tc_vix || [])[i]; return v != null && v >= 25 ? `VIX ${v.toFixed(1)} — 평소(17 안팎)보다 높다. 점수는 '중립'이지만 불안이 커진 상태` : ''; },
    margin: (C, i) => { const c = C.tc_margin || [], v = c[i], v0 = c[i - 63]; if (v == null || v0 == null) return ''; return v0 - v >= 10 ? `빚투 3개월 새 ${v0.toFixed(0)}% → ${v.toFixed(0)}% — 증가세가 빠르게 둔화하는 중` : ''; },
  };
  const HYW = {광기: '매우 낙관', 과열: '낙관 쪽', 중립: '보통', 불안: '경계 쪽', 공포: '공포'};   // 12/12 석스님: 하이일드 칸은 뜻대로(스프레드가 좁을수록 낙관) — wind.js tidy와 같은 말
  function tcList(M, F) {
    const L = (M.tc || []).map(m => Object.assign({}, m));
    Object.entries((F && F.factors) || {}).forEach(([k, f]) => { if (f.status === 'active' && f.group === 'tc' && !L.some(m => m.key === k)) L.push({key: k, name: f.name, short: f.short || f.name, unit: f.unit || '', dec: f.dec ?? 2}); });
    return L;
  }
  function needleCard(kind, C, ds, i, M, cm, W) {
    const tc = kind === 'tc', v = (C[kind] || [])[i], v0 = (C[kind] || [])[i - 5], lab = tc ? labTC(v) : labLQ(v);
    const V = tc ? TCV : LQV, Z = tc ? TC_Z : LQ_Z, act = lab ? (tc ? M.TC_ACTION[lab] : M.LQ_STANCE[lab]) : '';
    const segs = Z.map((z, k) => ({to: (k + 1) / 5, color: V[k][0], label: z, ink: V[k][1]}));
    const ext = !tc && W && W.liq_ext ? W.liq_ext[idxOf(W.dates || [], ds[i])] : '';
    const cov = tc ? `${fmt((C.tc_n || [])[i] ?? 0, 0)}개 지표로 계산` : (ds[i] >= M.LQ2_FROM ? '2판 · 6지표 3개월 변화 점수의 평균' : '');
    const mv = v0 == null || v == null ? '' : `1주 전 ${Number(v0).toFixed(1)}보다 <b class="${v > v0 ? 'up' : v < v0 ? 'down' : ''}">${v > v0 ? '▲' : v < v0 ? '▼' : '–'} ${Math.abs(v - v0).toFixed(1)}</b>`;
    // 2차(12/12 15:54): 코멘트 한 줄은 아래 총평으로 옮김. 바늘을 누르면 종합 점수 흐름 차트
    return `<article class="w1-nd" aria-label="${tc ? '심리' : '유동성'} 바늘"><div class="w1-nd-d">${dial(segs, v == null ? .5 : (v - 1) / 4, true)}</div>
      <div class="w1-nd-t"><p class="w1-lk">${tc ? '심리 바늘 <small>투자자 심리 · 공포 ← → 광기</small>' : '유동성 바늘 <small>시장에 도는 돈 · 경색 ← → 풍부</small>'}</p>
        <p class="w1-nv"><b class="num" style="color:${lab ? (tc ? TCI : LQI)[Z.indexOf(lab)] : 'inherit'}">${v ?? '—'}</b>${lab ? pillS(V, Z.indexOf(lab) + 1, lab) : ''}${ext ? `<span class="w1-ext">${esc(ext)}</span>` : ''}</p>
        <p class="w1-na">${act ? `${tc ? '매매 판단' : '주식에'}: <b>${esc(act)}</b> · ` : ''}${mv}${cov ? ` · <small>${cov}</small>` : ''}</p>
        <p class="w1-nb"><button type="button" class="w1-btn" data-ch="${kind}:">${tc ? '심리' : '유동성'} 종합 점수 흐름 ›</button></p></div></article>`;
  }
  function lq2Grid(C, i, M) {
    return (M.lq2 || []).map(m => {
      const s = (C['s_lq2_' + m.key] || [])[i], s0 = (C['s_lq2_' + m.key] || [])[i - 5], v = (C['lq2_' + m.key] || [])[i], r = s == null ? null : Math.min(5, Math.max(1, Math.round(s)));
      const d = s == null || s0 == null ? null : +(s - s0).toFixed(1);
      const ar = d == null ? '—' : d > 0 ? `<span class="up">▲${d}</span>` : d < 0 ? `<span class="down">▼${-d}</span>` : '<span>-</span>';
      return `<div class="w1-lq w1-ck" role="button" tabindex="0" data-ch="lq2:${esc(m.key)}" title="누르면 흐름 차트" style="border-left-color:${r ? LQV[r - 1][0] : '#cbd5d9'}"><p class="w1-tn">${esc(m.name)}</p>
        <p class="w1-tv"><b class="num">${v == null ? '—' : sgn(v, m.dec) + esc(m.unit)}</b>${r ? pillS(LQV, r, `${n2(s, 1)} ${M.LQ_LABELS[r]}`) : '<span class="w1-pill nd">자료 없음</span>'}<small>1주 전 ${ar}</small></p>
        <p class="w1-te">${esc(m.easy || '')}</p></div>`;
    }).join('');
  }
  function tcRow(C, ds, i, L, M, lat) {
    const last = i === ds.length - 1;
    return L.map(m => {
      const s = (C['s_tc_' + m.key] || [])[i], s0 = (C['s_tc_' + m.key] || [])[i - 5], v = (C['tc_' + m.key] || [])[i];
      const ob = MANUAL.has(m.key) ? (C['obs_' + m.key] || [])[i] : (last && lat && lat.asof && lat.asof[m.key]) || ds[i];
      const lb = s ? M.TC_LABELS[s] : null, txt = s ? `${s} ${m.key === 'hy' ? HYW[lb] || lb : lb}` : '자료 없음';
      const ar = s == null || s0 == null ? '' : s > s0 ? ` <span class="up">▲${s - s0}</span>` : s < s0 ? ` <span class="down">▼${s0 - s}</span>` : '';
      return `<div class="w1-tc w1-ck" role="button" tabindex="0" data-ch="tc:${esc(m.key)}" title="${esc(m.name)}${s && m.key === 'hy' ? ' — 스프레드가 좁을수록 낙관(점수 높음)' : ''} · 누르면 흐름 차트"><p class="w1-tn">${esc(m.short || m.name)}</p><p class="w1-tv"><b class="num">${v == null ? '—' : (SIGNED.has(m.key) ? sgn(v, m.dec) : n2(v, m.dec)) + esc(m.unit || '')}</b></p>
        <p class="w1-tf">${s ? pillS(TCV, s, txt) : '<span class="w1-pill nd">자료 없음</span>'}${ar}</p>${ob ? `<p class="w1-ob">${esc(short(ob))} 기준</p>` : ''}</div>`;
    }).join('');
  }
  function health(C, ds, i, L, M, lat) {
    const miss = L.filter(m => (C['s_tc_' + m.key] || [])[i] == null).map(m => m.short || m.name)
      .concat((M.lq2 || []).filter(m => (C['s_lq2_' + m.key] || [])[i] == null).map(m => m.short || m.name));
    const old = [];
    if (i === ds.length - 1 && lat && lat.asof) { const t0 = Date.parse(ds[i]);
      STALE.forEach(k => { const a = lat.asof[k], mx = STALE_MAX[k]; if (!a || !mx) return; const age = Math.round((t0 - Date.parse(a)) / 864e5); if (age > mx[0] && !old.some(o => o.startsWith(mx[1]))) old.push(`${mx[1]} ${short(a)}(${age}일 전)`); }); }
    const ok = !miss.length && !old.length;
    return `<p class="w1-hl ${ok ? '' : 'bad'}">입력 점검 · 빠진 지표 <b>${miss.length ? esc(miss.join(' · ')) : '없음'}</b> · 오래된 입력 <b>${old.length ? esc(old.join(' · ')) : '없음'}</b></p>`;
  }

  /* ---------- 지표 흐름 차트(겹창) — series.json 그 계열을 코드로 그린 선 그래프, 기본 1년, 기준일 표시, 아래 띠 = 그날 점수 색 ---------- */
  const PER = [['3m', '3달', 92], ['1y', '1년', 366], ['3y', '3년', 1100]];
  // 3차(12/12 16:56 석스님): 지수 겹쳐 보기 — series.json의 spx·ndx 칸(지표와 같은 파일·같은 날짜 축, Desk SER.spx·ndx와 같은 원천).
  // 기간 첫날 = 100으로 바꿔 오른쪽 축에. 기본은 꺼짐, 고른 상태는 이 변수에 남아 겹창을 다시 열어도 그대로.
  const IXD = [['spx', 'S&P 500', '#4b5563'], ['ndx', '나스닥 100', '#8b5cf6']], IXON = {spx: false, ndx: false};
  const stepOf = span => { const raw = span / 4, p = Math.pow(10, Math.floor(Math.log10(raw))), m = raw / p; return (m < 1.5 ? 1 : m < 3 ? 2 : m < 7 ? 5 : 10) * p; };
  function chartSvg(sp, per) {
    const {ds, vals, sc, i} = sp, days = (PER.find(p => p[0] === per) || PER[1])[2], tEnd = Date.parse(ds[i]), tStart = tEnd - days * 864e5;
    const J = []; for (let j = 0; j <= i; j++) { if (vals[j] == null || isNaN(vals[j])) continue; const t = Date.parse(ds[j]); if (t >= tStart) J.push(j); }
    if (J.length < 2) return {svg: '<p class="w1-miss">이 기간에는 값이 두 개도 안 됩니다. 기간을 늘려 보세요.</p>', J};
    // 켠 지수: 지표 첫 점(J[0])부터 기준일(i)까지, 그 구간 첫 값 = 100
    const IXS = IXD.filter(([k]) => IXON[k] && sp.ix && (sp.ix[k] || []).length).map(([k, nm, col]) => {
      const a = sp.ix[k], P = []; let b0 = null;
      for (let j = J[0]; j <= i; j++) { const v = a[j]; if (v == null || isNaN(v)) continue; if (b0 == null) b0 = v; P.push([j, v / b0 * 100]); }
      return {k, nm, col, P, raw: a};
    }).filter(x => x.P.length > 1);
    const ph = innerWidth <= 760, W = ph ? 340 : 1000, H = ph ? 250 : 330, l = ph ? 34 : 62, r = IXS.length ? ph ? 40 : 58 : 18, t = 16, bstrip = 16, b = 50, w = W - l - r, h = H - t - b;
    const t0 = Date.parse(ds[J[0]]), X = tt => l + (tt - t0) / Math.max(1, tEnd - t0) * w;
    let lo = Math.min(...J.map(j => vals[j])), hi = Math.max(...J.map(j => vals[j])); if (hi === lo) { hi += 1; lo -= 1; }
    const pad = (hi - lo) * .08; lo -= pad; hi += pad; const Y = v => t + h - (v - lo) / (hi - lo) * h;
    const stp = stepOf(hi - lo);
    const dec = Math.max(0, Math.min(3, -Math.floor(Math.log10(stp) + 1e-9)));
    let grid = ''; for (let k0 = Math.ceil(lo / stp); k0 * stp <= hi; k0++) { const v = Math.abs(k0 * stp) < stp / 1e6 ? 0 : +(k0 * stp).toFixed(6), y = Y(v).toFixed(1); grid += `<line x1="${l}" x2="${l + w}" y1="${y}" y2="${y}" stroke="#e3e8eb"/><text x="${l - 8}" y="${(+y + 4).toFixed(1)}" font-size="13" fill="#5b6b75" text-anchor="end">${esc(n2(v, dec))}</text>`; }
    if (lo < 0 && hi > 0) grid += `<line x1="${l}" x2="${l + w}" y1="${Y(0).toFixed(1)}" y2="${Y(0).toFixed(1)}" stroke="#9aa8b0" stroke-dasharray="4 4"/>`;
    // 달 눈금
    const mons = []; let pm = ''; J.forEach(j => { const m = ds[j].slice(0, 7); if (m !== pm) { mons.push(j); pm = m; } });
    const mstep = Math.max(1, Math.ceil(mons.length / (ph ? 5 : 9)));
    const xl = mons.filter((_, k) => k % mstep === 0).map(j => { const x = X(Date.parse(ds[j])); return x < l + 20 ? '' : `<line x1="${x.toFixed(1)}" x2="${x.toFixed(1)}" y1="${t + h}" y2="${t + h + 4}" stroke="#9aa8b0"/><text x="${x.toFixed(1)}" y="${t + h + bstrip + 20}" font-size="13" fill="#5b6b75" text-anchor="middle">${ds[j].slice(2, 4)}.${+ds[j].slice(5, 7)}</text>`; }).join('');
    const path = J.map((j, k) => `${k ? 'L' : 'M'}${X(Date.parse(ds[j])).toFixed(1)} ${Y(vals[j]).toFixed(1)}`).join('');
    const dots = J.length <= 70 ? J.map(j => `<circle cx="${X(Date.parse(ds[j])).toFixed(1)}" cy="${Y(vals[j]).toFixed(1)}" r="${ph ? 2 : 3}" fill="#14232e"/>`).join('') : '';
    // 점수 띠(그날 점수 1~5 색 — 지표 칸 알약과 같은 색)
    let strip = ''; if (sc) { const V = sp.V; for (let k = 0; k < J.length; k++) { const j = J[k], s = sc[j]; if (s == null) continue; const x1 = X(Date.parse(ds[j])), x2 = k + 1 < J.length ? X(Date.parse(ds[J[k + 1]])) : x1 + 2; const rr = Math.min(5, Math.max(1, Math.round(s)));
      strip += `<rect x="${x1.toFixed(1)}" y="${t + h + 6}" width="${Math.max(1, x2 - x1).toFixed(1)}" height="${bstrip - 6}" fill="${V[rr - 1][0]}"/>`; } }
    const last = J[J.length - 1], lx = X(Date.parse(ds[last])), ly = Y(vals[last]), bx = X(tEnd);
    const base = `<line x1="${bx.toFixed(1)}" x2="${bx.toFixed(1)}" y1="${t}" y2="${t + h}" stroke="#9c7a2b" stroke-width="1.5" stroke-dasharray="5 4"/><text x="${(bx - 6).toFixed(1)}" y="${t + 13}" font-size="13" font-weight="800" fill="#7a5c1c" text-anchor="end">기준일 ${esc(short(ds[i]))}</text>`;
    // 지수 선(오른쪽 축, 시작 = 100) — 지표 선 밑에 깔고, 눈금은 오른쪽에만
    let ixg = '', Y2 = null;
    if (IXS.length) {
      let a2 = Math.min(...IXS.flatMap(x => x.P.map(q => q[1]))), b2 = Math.max(...IXS.flatMap(x => x.P.map(q => q[1]))); if (b2 - a2 < 2) { a2 -= 1; b2 += 1; }
      const pd = (b2 - a2) * .08; a2 -= pd; b2 += pd; Y2 = v => t + h - (v - a2) / (b2 - a2) * h;
      const st2 = stepOf(b2 - a2);
      for (let k0 = Math.ceil(a2 / st2); k0 * st2 <= b2; k0++) { const v = +(k0 * st2).toFixed(6), y = Y2(v);
        ixg += `<line x1="${l + w}" x2="${l + w + 4}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}" stroke="#9aa8b0"/><text x="${l + w + 7}" y="${(y + 4).toFixed(1)}" font-size="12.5" fill="${v === 100 ? '#14232e' : '#6b7780'}" font-weight="${v === 100 ? 800 : 500}">${esc(n2(v, st2 < 1 ? 1 : 0))}</text>`; }
      if (a2 < 100 && b2 > 100) ixg += `<line x1="${l}" x2="${l + w}" y1="${Y2(100).toFixed(1)}" y2="${Y2(100).toFixed(1)}" stroke="#b7c0c6" stroke-width="1" stroke-dasharray="2 5"/>`;
      ixg += `<line x1="${l + w}" x2="${l + w}" y1="${t}" y2="${t + h}" stroke="#c9d1d6"/>`;
      ixg += IXS.map(x => `<path d="${x.P.map((q, k) => `${k ? 'L' : 'M'}${X(Date.parse(ds[q[0]])).toFixed(1)} ${Y2(q[1]).toFixed(1)}`).join('')}" fill="none" stroke="${x.col}" stroke-width="1.8" stroke-linejoin="round" opacity=".9"/>`).join('');
    }
    const svg = `<svg viewBox="0 0 ${W} ${H}" class="w1-ch" role="img" aria-label="${esc(sp.title)} 흐름${IXS.length ? ' · ' + esc(IXS.map(x => x.nm).join('·')) + ' 겹침' : ''}">${grid}${strip}${xl}${ixg}<path d="${path}" fill="none" stroke="#2456c8" stroke-width="2.4" stroke-linejoin="round"/>${dots}${base}
      <circle cx="${lx.toFixed(1)}" cy="${ly.toFixed(1)}" r="6" fill="#9c7a2b" stroke="#fff" stroke-width="2"/>
      <g class="w1-chh" style="display:none"><line y1="${t}" y2="${t + h}" stroke="#14232e" stroke-width="1"/><circle r="5" fill="#14232e"/></g>
      <rect class="w1-chz" x="${l}" y="${t}" width="${w}" height="${h + bstrip}" fill="transparent"/></svg>`;
    return {svg, J, X, Y, l, w, W, IXS};
  }
  function seriesOv(sp) {
    let per = '1y';
    const fv = v => v == null || isNaN(v) ? '—' : (sp.signed ? sgn(v, sp.dec) : n2(v, sp.dec)) + (sp.unit || '');
    const scTxt = s => s == null ? '' : ` · 점수 ${n2(s, Number.isInteger(s) ? 0 : 1)} ${sp.labels[Math.min(5, Math.max(1, Math.round(s)))] || ''}`;
    // 켠 지수는 그날 종가와 기간 첫날 대비(시작 = 100)를 함께
    const ixTip = (R, j) => (R.IXS || []).map(x => { const q = x.P.find(p => p[0] === j); return q ? ` · <span class="w1-ixt" style="--c:${x.col}">${esc(x.nm)} ${esc(n2(x.raw[j], 1))} <small>(${esc(n2(q[1], 1))})</small></span>` : ''; }).join('');
    const tip = (j, R) => `${esc(short(sp.ds[j]))}(${sp.ds[j].slice(0, 4)}) · <b>${esc(fv(sp.vals[j]))}</b>${scTxt(sp.sc ? sp.sc[j] : null)}${sp.obs && sp.obs[j] && sp.obs[j] !== sp.ds[j] ? ` · 관측 ${esc(short(sp.obs[j]))}` : ''}${ixTip(R, j)}`;
    const nowTxt = `기준일 ${esc(short(sp.ds[sp.i]))} 값 <b>${esc(fv(sp.vals[sp.i]))}</b>${scTxt(sp.sc ? sp.sc[sp.i] : sp.selfScore ? sp.vals[sp.i] : null)}${sp.obs && sp.obs[sp.i] ? ` · 관측일 ${esc(short(sp.obs[sp.i]))}` : ''}`;
    openOv(`${sp.title} — 흐름`, `<div class="w1-chb"><p class="w1-chn">${nowTxt}</p><span class="w1-ix" role="group" aria-label="지수 겹쳐 보기">${sp.ix ? IXD.filter(([k]) => (sp.ix[k] || []).length).map(([k, nm, col]) => `<button type="button" data-ix="${k}" aria-pressed="${IXON[k]}" style="--c:${col}"><i></i>${nm}</button>`).join('') : ''}</span><span class="w1-per" role="group" aria-label="기간">${PER.map(([k, n]) => `<button type="button" data-cp="${k}" aria-pressed="${k === per}">${n}</button>`).join('')}</span></div>
      <p class="w1-chtip" aria-live="polite">선 위에 대면 그날 값</p><div class="w1-chw"></div>
      <p class="w1-cap">파란 선 = ${esc(sp.what || '값')}${sp.sc ? ` · 아래 띠 = 그날 점수(${esc(sp.band)}, 지표 칸 점수 표시와 같은 색)` : ''} · 금색 점선 = 기준일<span class="w1-ixc"></span> · 자료 = 풍향계 앱 series.json</p>
      ${sp.desc ? `<p data-g>${esc(sp.desc)}</p>` : ''}${sp.more || ''}`, c => {
      const wrap = c.querySelector('.w1-chw'), tipEl = c.querySelector('.w1-chtip');
      const ixc = c.querySelector('.w1-ixc');
      const draw = () => { const R = chartSvg(sp, per); wrap.innerHTML = R.svg; c.querySelectorAll('[data-cp]').forEach(b => b.setAttribute('aria-pressed', b.dataset.cp === per));
        c.querySelectorAll('[data-ix]').forEach(b => b.setAttribute('aria-pressed', !!IXON[b.dataset.ix]));
        if (ixc) ixc.innerHTML = (R.IXS || []).length ? ` · ${R.IXS.map(x => `<span class="w1-ixt" style="--c:${x.col}">${esc(x.nm)}</span>`).join(' · ')} = 오른쪽 축(기간 첫날 = 100, 종가)` : ' · 지수 단추를 켜면 S&amp;P 500·나스닥 100을 오른쪽 축(기간 첫날 = 100)에 겹쳐 그림';
        tipEl.textContent = '선 위에 대면 그날 값';
        const svg = wrap.querySelector('svg'), z = wrap.querySelector('.w1-chz'), hg = wrap.querySelector('.w1-chh'); if (!svg || !z) return;
        const move = ev => { const bb = svg.getBoundingClientRect(), x = (ev.clientX - bb.left) / bb.width * R.W; let best = R.J[0], bd = 1e9;
          R.J.forEach(j => { const d = Math.abs(R.X(Date.parse(sp.ds[j])) - x); if (d < bd) { bd = d; best = j; } });
          const px = R.X(Date.parse(sp.ds[best])), py = R.Y(sp.vals[best]); hg.style.display = ''; hg.querySelector('line').setAttribute('x1', px); hg.querySelector('line').setAttribute('x2', px);
          hg.querySelector('circle').setAttribute('cx', px); hg.querySelector('circle').setAttribute('cy', py); tipEl.innerHTML = tip(best, R); };
        z.addEventListener('pointermove', move); z.addEventListener('pointerdown', move); };
      c.querySelectorAll('[data-cp]').forEach(b => b.onclick = () => { per = b.dataset.cp; draw(); });
      c.querySelectorAll('[data-ix]').forEach(b => b.onclick = () => { IXON[b.dataset.ix] = !IXON[b.dataset.ix]; draw(); });
      draw();
    });
  }
  function chartSpec(key, C, ds, i, M, F, L) {
    const [kind, k] = key.split(':');
    if (kind === 'tc' && !k) return {title: '심리 종합 점수', what: '심리 종합 점수(1 공포 ~ 5 광기)', vals: C.tc || [], dec: 1, unit: '', labels: M.TC_LABELS, selfScore: true, desc: '심리 지표 점수의 평균입니다. 높을수록 낙관(과열·광기), 낮을수록 비관(불안·공포).'};
    if (kind === 'lq' && !k) return {title: '유동성 종합 점수', what: '유동성 종합 점수(1 경색 ~ 5 풍부)', vals: C.lq || [], dec: 1, unit: '', labels: M.LQ_LABELS, selfScore: true, desc: '12/3부터는 2판(6지표 3개월 변화 점수의 평균)입니다. 그 전은 1판 값입니다.'};
    if (kind === 'tc') { const m = L.find(x => x.key === k) || {}, mm = (M.tc || []).find(x => x.key === k) || m;
      return {title: m.name || k, what: `${m.name || k} 값${m.unit ? `(${m.unit})` : ''}`, vals: C['tc_' + k] || [], sc: C['s_tc_' + k], V: TCV, labels: M.TC_LABELS, band: '1 공포 ~ 5 광기', dec: m.dec ?? 2, unit: m.unit || '', signed: SIGNED.has(k), obs: MANUAL.has(k) ? C['obs_' + k] : null,
        desc: [mm.desc, mm.formula ? `계산: ${mm.formula}` : '', mm.freq ? `갱신: ${mm.freq}` : ''].filter(Boolean).join(' ')}; }
    const m = (M.lq2 || []).find(x => x.key === k) || {};
    return {title: m.name || k, what: `${m.name || k}${m.unit ? `(${m.unit})` : ''}`, vals: C['lq2_' + k] || [], sc: C['s_lq2_' + k], V: LQV, labels: M.LQ_LABELS, band: '1 경색 ~ 5 풍부, 돈이 풀리는 쪽 5', dec: m.dec ?? 2, unit: m.unit || '', signed: true, desc: [m.easy, m.desc].filter(Boolean).join(' ')};
  }
  // 총평 — 3차(12/12 16:56 석스님 "완성된 문장으로"): 소제목(points[].h — 명사형·질문형 조각)은 문장으로 쓰지 않는다.
  //   문장 = 코멘트 결론(tc_conclusion) > 앱 바늘 한 줄(cm.tc — 완성 문장) > 요약(tc_summary) 가운데 문장으로 끝나는 첫 것, 없으면 지표 값으로 코드가 만든 문장.
  //   소제목은 '살펴볼 것' 칩으로 따로(누르면 코멘트 전문).
  const isSent = s => /[.!?。다요][\s"'’”)]*$/.test(String(s || '').trim());
  function codeLine(k, C, i, M) {   // 숫자는 series.json(tc·lq), 구간 이름·판단은 앱 규칙(labTC·labLQ, meta TC_ACTION·LQ_STANCE)
    const tc = k === 'tc', a = C[k] || [], v = a[i], v0 = a[i - 5];
    if (v == null) return '';
    const lab = tc ? labTC(v) : labLQ(v), act = tc ? (M.TC_ACTION || {})[lab] : (M.LQ_STANCE || {})[lab], d = v0 == null ? null : +(v - v0).toFixed(1);
    const f1 = x => Number(x).toFixed(1), ro = x => /[036]$/.test(x) ? x + '으로' : x + '로';   // 숫자 끝 소리(영·삼·육 = 받침)로 조사
    const mv = d == null ? '' : d > 0 ? `, 1주 전 ${f1(v0)}보다 ${f1(d)} 올랐다` : d < 0 ? `, 1주 전 ${f1(v0)}보다 ${f1(-d)} 내렸다` : ', 1주 전과 같다';
    return tc ? `심리 점수는 ${ro(f1(v))} '${lab}' 구간이고${mv || '다'}.${act ? ` 풍향계 규칙의 매매 판단은 '${act}'다.` : ''}`
      : `유동성 점수는 ${ro(f1(v))} '${lab}' 구간이고${mv || '다'}.${act ? ` 주식에는 '${act}'으로 읽는다.` : ''}`;
  }
  function sumRows(cm, C, i, M) {
    const row = (k, nm) => {
      const P = ((cm || {})[k + '_points'] || []).filter(x => x && (x.h || x.t));
      const pick = cm ? [cm[k + '_conclusion'], typeof cm[k] === 'string' ? cm[k] : '', cm[k + '_summary']].map(x => String(x || '').trim()).find(x => x && isSent(x)) : '';
      const txt = pick || codeLine(k, C, i, M);
      if (!txt && !P.length) return '';
      return `<div class="w1-sr"><p class="w1-st"><b class="w1-sk ${k}">${nm}</b><span data-g>${esc(txt || '이날 문장이 없습니다.')}</span>${pick ? '' : '<small class="w1-so">지표 값으로 쓴 문장</small>'}</p>
        ${P.length ? `<p class="w1-sl" data-textfit="off"><i>살펴볼 것</i>${P.map((x, j) => `<button type="button" class="w1-sp t-${esc(x.tone || 'flat')}" data-pt="${k}:${j}">${esc(x.h || '')}</button>`).join('')}</p>` : ''}</div>`; };
    const out = row('tc', '심리') + row('lq', '유동성');
    return out ? `<div class="w1-s2">${out}</div>` : '<p class="w1-miss">이날 심리·유동성 총평이 아직 없습니다.</p>';
  }
  function ptOv(cm, key, d) {
    const [k, j] = key.split(':'), P = (cm[k + '_points'] || []), con = cm[k + '_conclusion'] || '';
    const tone = {up: '좋음', down: '나쁨', flat: '중립'};
    openOv(`${k === 'tc' ? '심리' : '유동성'} 코멘트 — ${short(d)}`, `${con ? `<h3 class="w1-oq">${esc(con)}</h3>` : ''}<ol class="w1-pts">${P.map((x, n) => `<li class="${String(n) === j ? 'on' : ''}"><span class="w1-pt t-${esc(x.tone || 'flat')}">${tone[x.tone] || '중립'}</span><b>${esc(x.h || '')}</b><p data-g>${esc(x.t || '')}</p></li>`).join('')}</ol>
      <p class="w1-cap">풍향계 앱 코멘트 그대로 · 숫자에 근거한 판단 보조입니다. 투자 권유가 아니며, 결정은 각자 하셔야 합니다.</p>`);
  }
  // '자세히' — 풍향계 앱을 띄우되 이 쪽에 있는 칸(종합 바늘·지표 칸·코멘트·입력 점검)은 숨기고 이 쪽에 없는 칸만 남긴다(w1.css .w1-only)
  function detailOv(t) {
    openOv(t === 'tc' ? '심리 — 이 페이지에 없는 것(지표별 히트맵 · 과거 성적 · 예측력)' : '유동성 — 이 페이지에 없는 것(매크로 보조판 · 옛 12지표 차트 · 히트맵 · 과거 성적 · 예측력)',
      NOW_NOTE() + `<div class="w1-slot w1-only w1-only-${t}"></div>`, async c => {
        await windIn(c.querySelector('.w1-slot'), t, 'flow');
        // 탭을 바꾸면 앱이 칸을 다시 그리므로 그려질 때까지 잠깐 기다렸다가 첫 칸(심리 = 히트맵, 유동성 = 매크로 보조판)을 펼친다
        const want = () => t === 'lq' ? (c.querySelector('#macroaux') || {closest: () => null}).closest('details') : c.querySelector('#view > details.wfold');
        for (let k = 0; k < 40 && !want(); k++) await new Promise(r => setTimeout(r, 100));
        const d = want(); if (d) d.open = true;
      });
  }
  async function flow(el, date) {
    const BB = await boards(); if (!BB || !BB.d || !BB.d.s) return false;
    date = date || (location.hash.match(/^#flow\/(\d{4}-\d{2}-\d{2})/) || [])[1];
    CUT = '';
    if (date) { const e = await loadEd(date).catch(() => null); if (e && e.asof && await isPast(date)) CUT = String(e.asof).slice(0, 10); }
    const M = await meta().catch(() => null); if (!M || !M.lq2) return false;
    const S = BB.d.s, ds = S.dates || [], C = S.cols || {}, lat = BB.d.lat || {}, W = BB.d.w;
    const i = idxOf(ds, CUT || lat.date || ds[ds.length - 1]); if (i < 0) return false;
    const [F, cm] = await Promise.all([factors(), cmNear(ds[i])]);
    const L = tcList(M, F), warns = ['hy', 'vix', 'margin'].map(k => WARN[k](C, i)).filter(Boolean);
    el.classList.add('op');
    // 2차(12/12 15:54): 심리 바늘 | 유동성 바늘 반반 → 심리 지표 줄 → 유동성 지표 줄 → 총평(코멘트 합침). 지표 칸을 누르면 흐름 차트
    el.innerHTML = `<p class="dateline w1-fd" data-textfit="off"><b>심리 · 유동성</b> · 미국 ${esc(sdate(ds[i]))} 마감까지 · 풍향계 앱 자료 그대로 · 지표 칸을 누르면 흐름 차트(S&amp;P 500·나스닥 100 겹쳐 보기) <span class="w1-fb"><button type="button" class="w1-more" data-fl="tc">심리 자세히 ›</button><button type="button" class="w1-more" data-fl="lq">유동성 · 보조판 자세히 ›</button></span></p>
      <div class="w1f">
        <section class="w1f-top">${needleCard('tc', C, ds, i, M, cm, W)}${needleCard('lq', C, ds, i, M, cm, W)}</section>
        <section class="w1f-tc"><p class="w1-lab">심리 지표 ${fmt(L.length, 0)}개 <small>점수 1 = 공포 ~ 5 = 광기 · 화살표 = 1주 전보다</small></p><div class="w1-tcr" style="--n:${L.length}">${tcRow(C, ds, i, L, M, lat)}</div>
          ${warns.length ? `<p class="w1-warn">${warns.map(w => `<span>⚠ ${esc(w)}</span>`).join('')}</p>` : ''}</section>
        <section class="w1f-lq"><p class="w1-lab">유동성 6지표 <small>공식 유동성 점수(2판) · 값 = 3개월 변화 · 점수 1~5 = 그 변화가 최근 3년 중 어디쯤(돈이 풀리는 쪽 5) · 비중 모두 같음</small></p><div class="w1-lqg">${lq2Grid(C, i, M)}</div></section>
        <section class="w1f-sum"><p class="w1-lab">총평 <small>풍향계 앱 코멘트의 결론 문장 · 없으면 지표 값으로 쓴 문장 · '살펴볼 것'을 누르면 코멘트 전문</small></p>${sumRows(cm, C, i, M)}</section>
        ${health(C, ds, i, L, M, lat)}
      </div>`;
    gloss(el);
    el.querySelectorAll('[data-fl]').forEach(btn => btn.onclick = () => detailOv(btn.dataset.fl));
    const openCh = key => { const sp = chartSpec(key, C, ds, i, M, F, L); seriesOv(Object.assign({ds, i, ix: {spx: C.spx, ndx: C.ndx}}, sp)); };
    el.querySelectorAll('[data-ch]').forEach(x => { x.onclick = () => openCh(x.dataset.ch); if (x.getAttribute('role') === 'button') x.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); openCh(x.dataset.ch); } }; });
    el.querySelectorAll('[data-pt]').forEach(b => b.onclick = () => ptOv(cm || {}, b.dataset.pt, ds[i]));
    zoneWords();
    return true;
  }

  /* ---------- Desk 오른쪽 — 심리 지표·유동성 6지표 빽빽한 목록(12/20 석스님 "데스크와 플로우 지표들을 모아서 … flow 탭은 없애줘")
     값·점수는 Flow 한 쪽과 같은 칸(series.json s_tc_*·s_lq2_*), 줄을 누르면 같은 흐름 차트 겹창. 경고·입력 점검 한 줄도 그대로. ---------- */
  async function deskFlow(el, cut) {
    const BB = await boards(); if (!BB || !BB.d || !BB.d.s || !el) return false;
    const M = await meta().catch(() => null); if (!M || !M.lq2) return false;
    CUT = cut || '';
    const S = BB.d.s, ds = S.dates || [], C = S.cols || {}, lat = BB.d.lat || {};
    const i = idxOf(ds, CUT || lat.date || ds[ds.length - 1]); if (i < 0) return false;
    const F = await factors(), L = tcList(M, F), warns = ['hy', 'vix', 'margin'].map(k => WARN[k](C, i)).filter(Boolean);
    const arr = (a, b) => a == null || b == null || a === b ? '' : a > b ? `<span class="up">▲${n2(a - b, Number.isInteger(a - b) ? 0 : 1)}</span>` : `<span class="down">▼${n2(b - a, Number.isInteger(b - a) ? 0 : 1)}</span>`;
    const tc = L.map(m => { const s = (C['s_tc_' + m.key] || [])[i], s0 = (C['s_tc_' + m.key] || [])[i - 5], v = (C['tc_' + m.key] || [])[i], lb = s ? M.TC_LABELS[s] : null;
      return `<li data-ch="tc:${esc(m.key)}" role="button" tabindex="0" title="${esc(m.name)} · 누르면 흐름 차트"><span class="n">${esc(m.short || m.name)}</span><b class="num">${v == null ? '—' : (SIGNED.has(m.key) ? sgn(v, m.dec) : n2(v, m.dec)) + esc(m.unit || '')}</b>${s ? (s === 3 ? `<span class="w1-pill nd">3 ${m.key === 'hy' ? HYW[lb] || lb : lb}</span>` : pillS(TCV, s, `${s} ${m.key === 'hy' ? HYW[lb] || lb : lb}`)) : '<span class="w1-pill nd">없음</span>'}<i>${arr(s, s0)}</i></li>`; }).join('');
    const lq = (M.lq2 || []).map(m => { const s = (C['s_lq2_' + m.key] || [])[i], s0 = (C['s_lq2_' + m.key] || [])[i - 5], v = (C['lq2_' + m.key] || [])[i], r = s == null ? null : Math.min(5, Math.max(1, Math.round(s)));
      return `<li data-ch="lq2:${esc(m.key)}" role="button" tabindex="0" title="${esc(m.name)} · ${esc(m.easy || '')} · 누르면 흐름 차트"><span class="n">${esc(({credit: '신용 스프레드', fci: '금융여건', dollar: '달러', pol2y: '2년물 금리', netliq: '순유동성', y10: '10년물 금리'})[m.key] || String(m.short || m.name).replace(/ ?3개월 변화$/, ''))}</span><b class="num">${v == null ? '—' : sgn(v, m.dec) + esc(m.unit)}</b>${r ? (r === 3 ? `<span class="w1-pill nd">${n2(s, 1)} ${M.LQ_LABELS[r]}</span>` : pillS(LQV, r, `${n2(s, 1)} ${M.LQ_LABELS[r]}`)) : '<span class="w1-pill nd">없음</span>'}<i>${arr(s == null ? null : +s.toFixed(1), s0 == null ? null : +s0.toFixed(1))}</i></li>`; }).join('');
    el.innerHTML = `<section class="dk-fl" aria-label="심리 지표"><h2 class="dk-h">심리 ${fmt(L.length, 0)}지표 <small>${esc(short(ds[i]))} 종가 · 1 공포 ~ 5 광기 · 화살표 = 1주 전보다</small></h2><ul class="dk-fll">${tc}</ul></section>
      <section class="dk-fl" aria-label="유동성 지표"><h2 class="dk-h">유동성 6지표 <small>3개월 변화 · 점수 5 = 돈이 풀리는 쪽</small></h2><ul class="dk-fll">${lq}</ul></section>
      ${warns.length ? `<p class="w1-warn dk-flw">${warns.map(w => `<span>⚠ ${esc(w)}</span>`).join('')}</p>` : ''}${health(C, ds, i, L, M, lat).replace('class="w1-hl', 'class="w1-hl dk-flh')}`;
    const openCh = key => { const sp = chartSpec(key, C, ds, i, M, F, L); seriesOv(Object.assign({ds, i, ix: {spx: C.spx, ndx: C.ndx}}, sp)); };
    el.querySelectorAll('[data-ch]').forEach(x => { x.onclick = ev => { ev.stopPropagation(); openCh(x.dataset.ch); }; x.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); openCh(x.dataset.ch); } }; });
    return true;
  }

  window.BRIEF_W1 = {brief, flow, deskFlow};
})();
