/* w1 — 12/12 석스님 단순화: Brief 한 쪽(증시 풍향계·산업 풍향계·맥박) · Flow 한 쪽(심리·유동성)
   계획서 core/council/2026-12-12-brief-simplify/final.md 1·2절. app.js가 부른다: BRIEF_W1.brief(#v-brief, date, sub) · BRIEF_W1.flow(#v-flow). false면 옛 화면.
   숫자는 새로 계산하지 않고 풍향계 앱(/seoks/assets/app.js)이 쓰는 칸을 그대로 읽는다:
     풍향계 점수·구간·3년 위치·구간 뒤 성적 = /seoks/data/wind.json(w·zones·pct3y·stats.spx["60"]) · 심리·유동성 = /seoks/data/series.json(tc·lq·tc_*·s_tc_*·lq2_*·s_lq2_*)
     강한·약한 산업·신고가 업종 = /seoks/data/board/<날짜>.json(ind_top·ind_bottom·sectors) · 업종 위·아래 = ../chart/data/sectors.json(Desk 섹터 강도와 같은 자료, 숫자는 Desk)
     맥박 = ../chart/data/market_turn.json(turn) + turn_stats.json — desk.js B.pulse·B.leaders와 같은 칸(지난 호면 판 snap.turn).
   전체 화면은 '자세히 ›' 겹창에 풍향계 앱 그대로(windIn) — 정보는 지우지 않는다. */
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
  const zoneWords = () => once('wz', () => need('wind.js?v=11').then(() => true).catch(() => false));   // 앱 화면은 띄우지 않고 구간 이름 함수만
  function idxOf(ds, d) { let lo = 0, hi = ds.length - 1, a = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (ds[m] <= d) { a = m; lo = m + 1; } else hi = m - 1; } return a; }

  /* ---------- 겹창(자세히·조건판·신호 까닭) ---------- */
  function ov() {
    let o = document.getElementById('w1-ov');
    if (!o) {
      o = document.createElement('div'); o.id = 'w1-ov'; o.className = 'w1-ov'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
      o.innerHTML = '<div class="w1-op"><div class="w1-oh"><b class="w1-ot"></b><button class="w1-x" type="button" aria-label="닫기">닫기 ✕</button></div><div class="w1-oc"></div></div>';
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
  const windOv = (title, t, g) => openOv(title, '<div class="w1-slot"></div>', c => windIn(c.querySelector('.w1-slot'), t, g));

  /* ---------- 풍향계 계기판 — 풍향계 앱 gauge()와 같은 모양(구간 색·휘어진 이름), 밝은 화면 글씨 ---------- */
  function gauge(v, zs) {
    const cx = 170, cy = 158, r = 124, sw = 28, ang = x => Math.PI * (1 - x / 100), pt = (x, rr) => [cx + rr * Math.cos(ang(x)), cy - rr * Math.sin(ang(x))];
    const bd = zs.map(z => z.from).concat([100]);
    const on = k => v != null && v >= bd[k] && v < bd[k + 1] + (k === zs.length - 1 ? 1 : 0);
    const arcs = zs.map((z, k) => { const [x1, y1] = pt(bd[k] + .4, r), [x2, y2] = pt(bd[k + 1] - .4, r);
      return `<path d="M${x1},${y1} A${r},${r} 0 0 1 ${x2},${y2}" stroke="${z.color}" stroke-width="${sw}" fill="none" opacity="${on(k) ? 1 : .38}"/>`; }).join('');
    const labs = zs.map((z, k) => { const [x1, y1] = pt(bd[k] + .4, r), [x2, y2] = pt(bd[k + 1] - .4, r);
      return `<path id="w1gz${k}" d="M${x1},${y1} A${r},${r} 0 0 1 ${x2},${y2}" fill="none" stroke="none"/><text fill="#14232e" font-size="13" font-weight="800" dy="4.5"><textPath href="#w1gz${k}" startOffset="50%" text-anchor="middle">${esc(zw(z.name))}</textPath></text>`; }).join('');
    const nd = v == null ? '' : (() => { const [x, y] = pt(v, r - sw / 2 - 8); return `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="#14232e" stroke-width="5" stroke-linecap="round"/><circle cx="${cx}" cy="${cy}" r="10" fill="#14232e"/><circle cx="${cx}" cy="${cy}" r="4" fill="#9c7a2b"/>`; })();
    return `<svg viewBox="0 0 340 172" class="w1-gsvg" role="img" aria-label="풍향계 ${v ?? ''}점">${arcs}${labs}<text x="${pt(0, r)[0]}" y="${cy + 14}" fill="#5b6b75" font-size="11" text-anchor="middle">0</text><text x="${pt(100, r)[0]}" y="${cy + 14}" fill="#5b6b75" font-size="11" text-anchor="middle">100</text>${nd}</svg>`;
  }

  /* ---------- ① 증시 풍향계 ---------- */
  const SEC_P = [['d1', '1일'], ['w1', '1주'], ['m1', '1달'], ['m3', '3달']];
  function secChips(BB) {
    const sec = (BB.d || {}).sec; if (!sec || !(sec.list || []).length) return '';
    const per = SEC_P.some(p => p[0] === BB.secPer) ? BB.secPer : 'm1';
    const L = sec.list.filter(x => x.etf !== 'SPY' && x[per] != null).sort((a, b) => b[per] - a[per]);
    if (L.length < 6) return '';
    const spy = (sec.list.find(x => x.etf === 'SPY') || {})[per] ?? 0, M = Math.max(.5, ...L.map(x => Math.abs(x[per] - spy)));
    // 숫자는 Desk 섹터 강도에만 — 여기서는 색(빨강 = S&P 500보다 강했다, 파랑 = 약했다, 진할수록 차이가 크다)과 이름만
    const chip = x => { const v = x[per] - spy, a = .22 + .78 * Math.min(1, Math.abs(v) / M), up = v >= 0;
      return `<span class="w1-sc" style="background:${up ? `rgba(198,47,47,${a.toFixed(2)})` : `rgba(36,86,200,${a.toFixed(2)})`};color:${a > .55 ? '#fff' : '#14232e'}">${esc(x.s)}</span>`; };
    return `<div class="w1-sec"><p class="w1-lab">업종 위 3 · 아래 3 <span class="w1-per" role="group" aria-label="기간">${SEC_P.map(([k, n]) => `<button type="button" data-per="${k}" aria-pressed="${k === per}">${n}</button>`).join('')}</span></p>
      <p class="w1-row"><i class="w1-w up">강한 업종</i>${L.slice(0, 3).map(chip).join('')}</p>
      <p class="w1-row"><i class="w1-w dn">약한 업종</i>${L.slice(-3).reverse().map(chip).join('')}</p>
      <p class="w1-cap">빨강 = S&amp;P 500보다 강함 · 파랑 = 약함 · 진할수록 차이가 큼 · ${esc(sdate(sec.asof || ''))} 종가 · 숫자는 <a href="#desk">Desk</a> 섹터 강도</p></div>`;
  }
  function windCol(BB) {
    const W = (BB.d || {}).w; if (!W || !(W.dates || []).length) return '<p class="w1-miss">풍향계 자료를 읽지 못했습니다.</p>';
    const k = W.dates.length - 1, v = W.w[k], v0 = k >= 5 ? W.w[k - 5] : null, p3 = (W.pct3y || [])[k];
    const zs = (W.zones || []).slice().sort((a, b) => a.from - b.from); let z = zs[0] || {}; zs.forEach(x => { if (v >= x.from) z = x; });
    const st = (((W.stats || {}).spx || {})['60'] || {})[z.name];
    const mv = v0 == null || v == null ? '' : `1주 전 ${n2(v0, 1)} → 지금 <b class="${v > v0 ? 'up' : v < v0 ? 'down' : ''}">${v > v0 ? '▲' : v < v0 ? '▼' : '–'} ${n2(Math.abs(v - v0), 1)}</b>`;
    return `<div class="w1-g">${gauge(v, zs)}</div>
      <p class="w1-score"><b class="num" style="color:${esc(z.color)};filter:brightness(.75) saturate(1.2)">${v == null ? '—' : n2(v, 1)}</b><span class="w1-zn" style="background:${esc(z.color)}">${esc(zw(z.name))}</span><span class="w1-sub">${POS3Y(p3) ? esc(POS3Y(p3)) + ' · ' : ''}지금은 <b>${esc(z.act || '')}</b><br>${mv}</span></p>
      ${st ? `<p class="w1-past">과거 3년 이 구간이던 <b class="num">${fmt(st.n, 0)}일</b> 뒤 석 달 S&amp;P 500 평균 <b class="num ${cls(st.mean)}">${sgn(st.mean, 2, '%')}</b>, 오른 비율 <b class="num">${fmt(st.win, 0)}%</b></p>` : ''}
      ${secChips(BB)}
      <p class="w1-cap">${esc(short(W.dates[k]))} 마감 · 심리와 돈의 흐름을 합친 0~100 점수</p>`;
  }

  /* ---------- ② 산업 풍향계 — 그날 현황판(board) ---------- */
  function indCol(b, M) {
    if (!b || !(b.ind_top || []).length) return '<p class="w1-miss">산업 풍향계 자료가 아직 없습니다. 자세히 ›에서 풍향계 앱을 보세요.</p>';
    const ko = x => (x && M && M.IND_KO && M.IND_KO[x]) || x || '';
    const top = b.ind_top.slice(0, 5), bot = (b.ind_bottom || []).slice(0, 5), mx = Math.max(.5, ...top.concat(bot).map(x => Math.abs(x.chg || 0)));
    const row = x => `<li><span class="w1-in">${esc(ko(x.name))}<small>${esc(x.sector || '')}</small></span><span class="w1-ib"><i class="${x.chg >= 0 ? 'u' : 'd'}" style="width:${(Math.abs(x.chg || 0) / mx * 100).toFixed(1)}%"></i></span><b class="num ${cls(x.chg)}">${sgn(x.chg, 2, '%')}</b></li>`;
    const nh = (b.sectors || []).slice().sort((p, q) => q.count - p.count), top40 = (b.top40 || []).length;
    return `<p class="w1-lab">돈이 몰린 곳 5</p><ol class="w1-ind">${top.map(row).join('')}</ol>
      <p class="w1-lab">돈이 빠진 곳 5</p><ol class="w1-ind">${bot.map(row).join('')}</ol>
      ${nh.length ? `<p class="w1-lab">신고가 업종 <small>52주 신고가 시총 상위 ${fmt(top40, 0)}종목이 어디서 나왔나</small></p><p class="w1-nh">${nh.map(s => `<span>${esc(s.name)} <b class="num">${fmt(s.count, 0)}</b></span>`).join('')}</p>` : ''}
      <p class="w1-cap">약 145개 세부 산업 · 시가총액 가중 · ${esc(short(b.date))} 마감</p>`;
  }

  /* ---------- ③ 맥박 — 위험 바늘 · 낙폭 경고등 · 시장 체력(색과 한 단어, 숫자는 Desk) ---------- */
  function pulseCol(BB) {
    const d = BB.d || {}, t = BB.snapTurn || (d.mt || {}).turn, S = d.ts;
    if (!t) return '<p class="w1-miss">맥박 자료를 읽지 못했습니다.</p>';
    const band = t.top_band || '', st = S && S.top && S.top[band], base = S && S.all;
    let lamp = '';
    if (st && base) { const r = st.dd5 / base.dd5, lv = r < .9 ? ['평소보다 낮음', 'lo'] : r <= 1.2 ? ['평소 수준', 'mid'] : r <= 1.8 ? ['평소의 1.5배 — 주의', 'hi'] : ['평소의 2배 넘음 — 경고', 'xx'];
      lamp = `<div class="w1-lamp ${lv[1]}"><i></i><p><span class="w1-lk">낙폭 경고등</span>한 달(20거래일) 안 S&amp;P 500이 5% 넘게 빠진 확률 <b class="num">${fmt(st.dd5, 0)}%</b> <small>평소 ${fmt(base.dd5, 0)}%</small> · <em>${lv[0]}</em></p></div>`; }
    const TI = Object.entries(t.top_items || {}).filter(([, x]) => x > 0).sort((a, b) => b[1] - a[1]).slice(0, 3);
    const L = t.leaders || [], held = L.filter(x => !x.below50), k = held.length, n = L.length;
    const hw = !n ? null : k / n >= .75 ? ['버틴다', 'ok', '대장주가 아직 버틴다'] : k / n >= .5 ? ['갈렸다', 'mid', '대장주 일부가 꺾였다'] : ['무너진다', 'bad', '대장주가 무너지고 있다'];
    return `<div class="w1-risk"><div class="w1-rd">${dial(RISK_SEGS, Math.max(0, Math.min(1, (t.top_score || 0) / 100)), true)}</div>
        <p class="w1-rt"><span class="w1-lk">위험 바늘 <small>꺾일 신호가 얼마나 쌓였나</small></span><b>${esc(band)}</b> <span class="num">${fmt(t.top_score, 0)}점</span><span class="w1-rr">${esc(RISK_LINE[band] || '')}</span></p></div>
      ${TI.length ? `<p class="w1-on">켜진 신호 · ${TI.map(([nm, x]) => `${esc(nm)} <b class="num">${fmt(x, 0)}</b>`).join(' · ')}</p>` : ''}
      ${lamp}
      ${hw ? `<div class="w1-hp ${hw[1]}"><p><span class="w1-lk">시장 체력 <small>대장주가 50일 평균 위에서 버티나</small></span><b>${hw[0]}</b><span class="w1-rr">${hw[2]}</span></p>
        <span class="w1-dots" aria-hidden="true">${held.concat(L.filter(x => x.below50)).map(x => `<i class="${x.below50 ? 'dn' : 'up'}"></i>`).join('')}</span></div>` : ''}
      <p class="w1-cap">${BB.snapTurn ? '이 판을 잠글 때의 값' : esc(short(t.asof || (d.mt || {}).asof || '')) + ' 마감'} · 시장 체력 숫자는 <a href="#desk">Desk</a></p>`;
  }

  /* ---------- Brief 한 쪽 ---------- */
  async function brief(el, date, sub) {
    let e; try { e = await loadEd(date); } catch (err) { el.innerHTML = failBox('오늘 판을 아직 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.'); return; }
    const BB = await boards(); if (!BB || !BB.d) return false;
    D.cur = edDate(e); archFill(D.cur);
    BB.cut = date && e && e.asof ? String(e.asof).slice(0, 10) : '';
    const past = await isPast(date);
    BB.snapTurn = past && e.snap && e.snap.turn ? e.snap.turn : null;
    const lat = BB.d.lat || {}, bd = lat.date || '';
    const [PB, b, M] = await Promise.all([past ? pastBand(e) : '', bd ? boardOf(bd) : null, meta().catch(() => null), zoneWords()]);
    const B = e.brief || {}, R = B.regime || B.phase || {}, N = e.nums || {}, Y = B.yesterday, sig = B.signals || [], noi = B.noise || [];
    const ttl = x => fillNums(x.what || '', N);
    const ledger = Y ? (typeof Y === 'string' ? fillNums(Y, N) : `${Y.n && Y.hit != null ? `<b class="num">${fmt(Y.n, 0)}건 중 ${fmt(Y.hit, 0)} 맞음</b> ` : ''}${fillNums(Y.text || '', N)}`)
      : '첫 채점은 12/11 마감 예측부터 나온다. 20건이 쌓이기 전에는 비율 대신 건수만 싣는다.';
    const fb = ['규칙값', '코드판'].includes(B.by) ? '오늘은 판단이 빠져 숫자 칸만 실었다.' : B.fallback || B.by === '편집장 대체' ? '오늘 판단은 편집장이 대신 정리했다.' : '';
    el.classList.add('op');
    el.innerHTML = `${head(e)}${PB}<div class="w1b">
      <section class="w1-reg" aria-label="지금 국면"><p class="w1-k">지금 국면</p><div><h1 data-textfit="off">${esc(R.name || '판단 빠짐')}</h1>${R.why || R.line ? `<p data-g>${fillNums(R.why || R.line, N)}</p>` : ''}</div></section>
      <div class="w1-cols">
        <section class="w1-col" aria-label="증시 풍향계"><header class="w1-h"><h2>증시 풍향계</h2><small>바람이 얼마나 센가</small><button type="button" class="w1-more" data-more="wind">자세히 ›</button></header><div class="w1-wind">${windCol(BB)}</div></section>
        <section class="w1-col" aria-label="산업 풍향계"><header class="w1-h"><h2>산업 풍향계</h2><small>바람이 어디로 부나</small><button type="button" class="w1-more" data-more="ind">자세히 ›</button></header>${indCol(b, M)}</section>
        <section class="w1-col" aria-label="맥박"><header class="w1-h"><h2>맥박</h2><small>크게 빠질 위험 · 대장주의 힘</small><button type="button" class="w1-more" data-more="pulse">자세히 ›</button></header>${pulseCol(BB)}</section>
      </div>
      <div class="w1-foot">
        <section class="w1-sg"><p class="w1-lab">신호 <small>눈여겨볼 것 · 누르면 까닭</small></p>${sig.length ? `<ol>${sig.map((x, i) => `<li><button type="button" data-sig="s${i}"><span class="num">${i + 1}</span>${ttl(x)}</button></li>`).join('')}</ol>` : '<p class="w1-miss">오늘 판에 없음</p>'}</section>
        <section class="w1-ns"><p class="w1-lab">흘려도 될 것 <small>누르면 까닭</small></p>${noi.length ? `<ol>${noi.map((x, i) => `<li><button type="button" data-sig="n${i}">${ttl(x)}</button></li>`).join('')}</ol>` : '<p class="w1-miss">오늘 판에 없음</p>'}</section>
        <section class="w1-ld"><p class="w1-lab">판단 장부 <small>지난 예측이 맞았나</small></p><p class="w1-lt" data-g>${ledger}</p>
          <p class="w1-bt">${(B.ifthen || []).length ? `<button type="button" class="w1-btn" data-more="ifthen">조건판 · ${fmt(B.ifthen.length, 0)}줄 ›</button>` : ''}</p><div id="bf-lock"></div>
          ${fb ? `<p class="w1-cap">${fb}</p>` : ''}</section>
      </div></div>`;
    gloss(el); mvBind(el, N, e.asof);
    const sigOv = id => { const x = (id[0] === 's' ? sig : noi)[+id.slice(1)]; if (!x) return;
      openOv(id[0] === 's' ? '신호 — 눈여겨볼 것' : '흘려도 될 것', `<h3 class="w1-oq">${fillNums(x.what || '', N)}</h3>${lines(x.why).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('')}`, c => mvBind(c, N, e.asof)); };
    el.querySelectorAll('[data-sig]').forEach(btn => btn.onclick = () => sigOv(btn.dataset.sig));
    const more = k => {
      if (k === 'wind') windOv('증시 풍향계 — 전체 화면', 'wind', 'brief');
      else if (k === 'ind') windOv('산업 풍향계 — 전체 표·강세주·약세주·신고가', 'ind', 'brief-ind');
      else if (k === 'pulse') openOv('맥박 — 낙폭 경고등 · 시장 체력', `${PB && !BB.snapTurn ? PB : ''}${BB.pulse()}${BB.leaders()}`, c => BB.bind(c));
      else if (k === 'ifthen') openOv('조건판 — 무엇이 바뀌면 생각을 고치나', BB.ifthen(B.ifthen, N, e.asof), c => { BB.bind(c); mvBind(c, N, e.asof); });
    };
    el.querySelectorAll('[data-more]').forEach(btn => btn.onclick = () => more(btn.dataset.more));
    const sb = el.querySelector('.w1-wind');
    const bindPer = () => sb.querySelectorAll('[data-per]').forEach(btn => btn.onclick = () => { BB.secPer = btn.dataset.per; sb.innerHTML = windCol(BB); bindPer(); });
    if (sb) bindPer();
    if (B.locked_seat) lockSlot(D.cur, B.locked_seat.vault);
    if (sub === 'wind' || sub === 'ind' || sub === 'pulse') more(sub);   // 옛 주소 #brief/wind 등은 그 칸의 전체 화면을 바로 연다
    return true;
  }

  /* ---------- Flow 한 쪽 — 심리·유동성 ---------- */
  const MANUAL = new Set(['fg', 'pc', 'aaii', 'margin']), SIGNED = new Set(['aaii', 'margin', 'dev', 'fed', 'nl', 'm2', 'effr', 'dxy', 'bank']);
  // 입력 점검(앱 inputHealth와 같은 기준 — 12/11 외부 검수): 기대 지연(일)
  const STALE_MAX = {us10y: [4, '10년물'], lq_hy: [4, '하이일드'], hy: [4, '하이일드'], fg: [4, '공포탐욕'], pc: [4, '풋콜'], vixts: [4, 'VIX 기간구조'], effr: [4, 'EFFR'],
    aaii: [10, 'AAII'], fed: [10, '연준자산'], nl: [10, '순유동성'], nfci: [10, 'NFCI'], bank: [14, '은행신용'], margin: [50, '신용융자'], m2: [75, 'M2']};
  const STALE = ['fg', 'pc', 'aaii', 'margin', 'hy', 'vixts', 'vix', 'us10y', 'fed', 'nl', 'm2', 'effr', 'lq_hy', 'bank', 'nfci'];
  // 방향·속도 경고(앱 WARN과 같은 규칙 — 점수와 따로 빨간 줄)
  const WARN = {
    hy: (C, i) => { const c = C.tc_hy || [], v = c[i], v0 = c[i - 63]; if (v == null || v0 == null) return ''; const ch = (v - v0) * 100; return ch >= 50 ? `신용 경계 · 하이일드 3개월 +${Math.round(ch)}bp — 빠르게 벌어지는 중(돈줄이 조이는 신호)` : ''; },
    vix: (C, i) => { const v = (C.tc_vix || [])[i]; return v != null && v >= 25 ? `VIX ${v.toFixed(1)} — 평소(17 안팎)보다 높다. 점수 '중립'이지만 겁이 커진 상태` : ''; },
    margin: (C, i) => { const c = C.tc_margin || [], v = c[i], v0 = c[i - 63]; if (v == null || v0 == null) return ''; return v0 - v >= 10 ? `빚투 3개월 새 ${v0.toFixed(0)}% → ${v.toFixed(0)}% — 증가세가 빠르게 식는 중` : ''; },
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
    const pts = (cm && cm[kind + '_points']) || [], line = (cm && cm[kind + '_conclusion']) || ((pts[0] || {}).h) || '';
    const ext = !tc && W && W.liq_ext ? W.liq_ext[idxOf(W.dates || [], ds[i])] : '';
    const cov = tc ? `${fmt((C.tc_n || [])[i] ?? 0, 0)}개 지표로 계산` : (ds[i] >= M.LQ2_FROM ? '2판 · 6지표 3개월 변화 점수의 평균' : '');
    const mv = v0 == null || v == null ? '' : `1주 전 ${v0}보다 <b class="${v > v0 ? 'up' : v < v0 ? 'down' : ''}">${v > v0 ? '▲' : v < v0 ? '▼' : '–'} ${Math.abs(v - v0).toFixed(1)}</b>`;
    return `<article class="w1-nd" aria-label="${tc ? '심리' : '유동성'} 바늘"><div class="w1-nd-d">${dial(segs, v == null ? .5 : (v - 1) / 4, true)}</div>
      <div class="w1-nd-t"><p class="w1-lk">${tc ? '심리 바늘 <small>투자자 마음 · 공포 ← → 광기</small>' : '유동성 바늘 <small>시장에 도는 돈 · 경색 ← → 풍부</small>'}</p>
        <p class="w1-nv"><b class="num" style="color:${lab ? (tc ? TCI : LQI)[Z.indexOf(lab)] : 'inherit'}">${v ?? '—'}</b>${lab ? pillS(V, Z.indexOf(lab) + 1, lab) : ''}${ext ? `<span class="w1-ext">${esc(ext)}</span>` : ''}</p>
        <p class="w1-na">${act ? `${tc ? '매매 판단' : '주식에'}: <b>${esc(act)}</b> · ` : ''}${mv}${cov ? ` · <small>${cov}</small>` : ''}</p>
        ${line ? `<p class="w1-nl" data-g>${esc(line)}</p>` : ''}</div></article>`;
  }
  function lq2Grid(C, i, M) {
    return (M.lq2 || []).map(m => {
      const s = (C['s_lq2_' + m.key] || [])[i], s0 = (C['s_lq2_' + m.key] || [])[i - 5], v = (C['lq2_' + m.key] || [])[i], r = s == null ? null : Math.min(5, Math.max(1, Math.round(s)));
      const d = s == null || s0 == null ? null : +(s - s0).toFixed(1);
      const ar = d == null ? '—' : d > 0 ? `<span class="up">▲${d}</span>` : d < 0 ? `<span class="down">▼${-d}</span>` : '<span>-</span>';
      return `<div class="w1-lq" style="border-left-color:${r ? LQV[r - 1][0] : '#cbd5d9'}"><p class="w1-tn">${esc(m.name)}</p>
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
      return `<div class="w1-tc" title="${esc(m.name)}${s && m.key === 'hy' ? ' — 스프레드가 좁을수록 낙관(점수 높음)' : ''}"><p class="w1-tn">${esc(m.short || m.name)}</p><p class="w1-tv"><b class="num">${v == null ? '—' : (SIGNED.has(m.key) ? sgn(v, m.dec) : n2(v, m.dec)) + esc(m.unit || '')}</b></p>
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
  async function flow(el) {
    const BB = await boards(); if (!BB || !BB.d || !BB.d.s) return false;
    const M = await meta().catch(() => null); if (!M || !M.lq2) return false;
    const S = BB.d.s, ds = S.dates || [], C = S.cols || {}, lat = BB.d.lat || {}, W = BB.d.w;
    const i = idxOf(ds, lat.date || ds[ds.length - 1]); if (i < 0) return false;
    const [F, cm] = await Promise.all([factors(), cmOf(ds[i])]);
    const L = tcList(M, F), warns = ['hy', 'vix', 'margin'].map(k => WARN[k](C, i)).filter(Boolean);
    el.classList.add('op');
    el.innerHTML = `<p class="dateline w1-fd" data-textfit="off"><b>심리 · 유동성</b> · 미국 ${esc(sdate(ds[i]))} 마감까지 · 풍향계 앱 자료 그대로 <span class="w1-fb"><button type="button" class="w1-more" data-fl="tc">심리 자세히 ›</button><button type="button" class="w1-more" data-fl="lq">유동성 · 매크로 보조판 자세히 ›</button></span></p>
      <div class="w1f">
        <section class="w1f-top">${needleCard('tc', C, ds, i, M, cm, W)}${needleCard('lq', C, ds, i, M, cm, W)}</section>
        <section class="w1f-lq"><p class="w1-lab">유동성 6지표 <small>공식 유동성 점수(2판) · 값 = 3개월 변화 · 점수 1~5 = 그 변화가 최근 3년 중 어디쯤(돈이 풀리는 쪽 5) · 비중 모두 같음</small></p><div class="w1-lqg">${lq2Grid(C, i, M)}</div></section>
        <section class="w1f-tc"><p class="w1-lab">심리 지표 ${fmt(L.length, 0)}개 <small>점수 1 = 공포 ~ 5 = 광기 · 화살표 = 1주 전보다</small></p><div class="w1-tcr" style="--n:${L.length}">${tcRow(C, ds, i, L, M, lat)}</div>
          ${warns.length ? `<p class="w1-warn">${warns.map(w => `<span>⚠ ${esc(w)}</span>`).join('')}</p>` : ''}</section>
        ${health(C, ds, i, L, M, lat)}
      </div>`;
    gloss(el);
    el.querySelectorAll('[data-fl]').forEach(btn => btn.onclick = () => windOv(btn.dataset.fl === 'tc' ? '심리 — 전체 화면(지표 차트·히트맵·과거 성적)' : '유동성 — 전체 화면(6지표·11지표 차트·매크로 보조판)', btn.dataset.fl, 'flow'));
    zoneWords();
    return true;
  }

  window.BRIEF_W1 = {brief, flow};
})();
