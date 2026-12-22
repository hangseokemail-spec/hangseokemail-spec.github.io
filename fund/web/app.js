'use strict';
{
  const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pc = (x, n = 0) => x == null ? '없음' : (x * 100).toFixed(n) + '%', sg = (x, n = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x * 100).toFixed(n) + '%';
  const px = x => x == null ? '없음' : x >= 100 ? Math.round(x).toLocaleString() + '달러' : x.toFixed(1) + '달러';
  const usd = x => Math.abs(x) >= 1e12 ? (x / 1e12).toFixed(2) + '조 달러' : Math.round(x / 1e8).toLocaleString() + '억 달러';
  const KO = { buy: '사세요', wait: '기다리세요', avoid: '비쌉니다', none: '판정 보류' }, HO = { hold: '그대로 두세요', trim: '일부 줄이세요', sell: '파세요' };
  const ymd = d => { const [y, m, n] = d.split('-').map(Number); return `${y}년 ${m}월 ${n}일`; }, ym = d => { const [y, m] = d.split('-').map(Number); return `${y}년 ${m}월`; };
  let IX, obs = []; const packs = {}, main = $('#main'), wide = matchMedia('(min-width:1000px)'), slim = matchMedia('(max-width:760px)');
  // 지금 시세(표시만). 판정과 점수는 종가로 낸 그대로다
  const LQ = window.LiveQuote; let Q = {}, lw = null;
  const now = r => { const q = Q[r.t]; return q && q.open && r.price && Math.abs(q.p / r.price - 1) < .5 ? q : null; };
  const quotes = (syms, f, s) => { lw?.stop(); lw = LQ ? LQ.watch(syms, q => { Object.assign(Q, q); f(); }, s) : null; };
  const foot = () => { const L = Object.values(Q).filter(q => q.open), t = Math.max(0, ...L.map(q => q.at)); $('#foot').textContent = `${t ? `주가 ${LQ.clock(t)} 시세, 판정은 ` : '주가 '}${ymd(IX.price_d)} 종가. SEC 공시와 어닝콜만 씁니다.`; if ($('#hpt')) $('#hpt').textContent = t ? ` · 주가 ${LQ.clock(t)} 시세` : ''; };
  const T = (x, y, s, o = '') => `<text x="${x}" y="${y}" fill="var(--ink)" font-size="14" ${o}>${esc(s)}</text>`;
  function clear() { obs.forEach(o => o.disconnect()); obs = []; }
  const watch = (el, f) => { const r = new ResizeObserver(f); r.observe(el); obs.push(r); };
  // 자리의 너비와 높이에 맞춰 그린다. svg는 .fit 안에 있다
  function fig(el, draw) { const b = el.parentElement; let k = ''; const go = () => { const c = getComputedStyle(b), w = b.clientWidth - parseFloat(c.paddingLeft) - parseFloat(c.paddingRight), h = b.clientHeight, n = w + 'x' + h; if (w && h && n !== k) { k = n; el.setAttribute('width', w); el.setAttribute('height', h); draw(el, w, h); } }; watch(b, go); go(); }
  // 목록이 자리보다 길면 스크롤 대신 쪽을 나눈다
  function paged(ul) {
    const it = [...ul.children], nav = document.createElement('div'); nav.className = 'pg'; ul.after(nav); let p = 0, G = [], busy = 0;
    const split = H => { const g = [[]]; let t0 = 0; it.forEach((e, i) => { const a = e.offsetTop, b = a + e.offsetHeight; if (g.at(-1).length && b - t0 > H + 1) { g.push([]); t0 = a; } g.at(-1).push(i); }); return g; };
    const show = () => { p = Math.max(0, Math.min(p, G.length - 1)); it.forEach((e, i) => e.hidden = !G[p].includes(i)); ul.style.overflowY = ul.scrollHeight > ul.clientHeight + 1 ? 'auto' : ''; nav.innerHTML = G.length > 1 ? `<button data-d="-1" ${p ? '' : 'disabled'} aria-label="이전 쪽">‹</button><span>${p + 1} / ${G.length}</span><button data-d="1" ${p < G.length - 1 ? '' : 'disabled'} aria-label="다음 쪽">›</button>` : ''; };
    const fit = () => { if (busy) return; busy = 1; nav.hidden = true; it.forEach(e => e.hidden = false); G = split(ul.clientHeight); if (G.length > 1) { nav.hidden = false; G = split(ul.clientHeight); } show(); requestAnimationFrame(() => busy = 0); };
    nav.onclick = e => { const b = e.target.closest('button'); if (b) { p += +b.dataset.d; show(); } }; watch(ul.parentElement, fit); fit();
  }
  // 좁은 화면에서는 나란한 두 칸을 단추로 바꿔 본다
  function cols(root) { $$('.cols', root).forEach(c => { const K = [...c.children]; const n = document.createElement('div'); n.className = 'sw'; n.innerHTML = K.map((k, i) => `<button aria-pressed="${!i}">${k.dataset.l}</button>`).join(''); c.before(n); K[0].classList.add('on'); n.onclick = e => { const i = $$('button', n).indexOf(e.target.closest('button')); if (i < 0) return; $$('button', n).forEach((b, j) => b.setAttribute('aria-pressed', i === j)); K.forEach((k, j) => k.classList.toggle('on', i === j)); }; }); }
  const settle = root => { cols(root); $$('ul.pl,ol.pl', root).forEach(paged); };

  // ── 점수 풀이: 판정이 정한 시작 점수 + 다섯 항목
  const PN = ['값', '성장', '이익률', '자기 과거 대비 값', '위험'], LO = { buy: 70, wait: 40, avoid: 0, sell: 70, trim: 40, hold: 0 };
  function parts(r, side) {
    const P = side === 'buy' ? r.pb : r.ps, v = side === 'buy' ? r.entry : r.holder, lo = LO[v], tot = side === 'buy' ? r.sb : r.ss, seg = P.map((p, i) => [i ? p[0] : p[0] - lo, i ? p[1] : p[1] - lo]);
    return `<div class="stack" role="img" aria-label="100점 가운데 ${tot}점">${lo ? `<i class="b" style="width:${lo}%"></i>` : ''}${seg.map(s => `<i style="width:${Math.max(0, s[0])}%"></i>`).join('')}</div>
      <ul class="parts">${lo ? `<li><b>판정</b><span>${side === 'buy' ? KO[v] : HO[v]}면 ${lo}점에서 시작</span><em>${lo}</em></li>` : ''}${seg.map((s, i) => `<li><b>${PN[i]}</b><span>${esc(r.tx[i])}</span><em>${s[0] < 0 ? '−' : '+'}${Math.abs(s[0]).toFixed(1)}<small> / ${s[1].toFixed(1)}</small></em></li>`).join('')}</ul>`;
  }

  // ── 순위: 점 하나가 회사 하나인 그림과, 모든 줄이 같은 '살 값' 선에 맞춰 선 목록
  const F = { side: 'buy', v: 'all', set: 'all', p: 0, sel: null };
  const SETS = { ndx100: '나스닥100', top50: '시총 50위' }, SHORT = { ...KO, sell: '파세요', trim: '일부 줄이세요', hold: '그대로' };
  const WHY = { growth: '매출이 줄고 있음', peak: '이익률이 평소보다 높음', margin: '이익률이 떨어지는 중', cash: '현금이 덜 들어옴', fcf: '남는 현금이 없음', oneoff: '이익이 평소와 다름', short: '흑자 기간이 짧음', late: '새 실적이 늦어짐' };
  const inSet = r => F.set === 'all' || IX.sets[F.set].includes(r.t), sell = () => F.side === 'sell', ans = r => sell() ? r.holder : r.entry, val = r => sell() ? r.ss : r.sb, kx = r => r.price / r.buy_px;
  const scored = () => IX.rows.filter(r => r.sb != null && inSet(r)).sort((a, b) => F.side === 'cheap' ? kx(a) - kx(b) : val(b) - val(a) || (sell() ? a.er - b.er : b.er - a.er)), held = () => IX.rows.filter(r => r.sb == null && inSet(r)).sort((a, b) => a.n.localeCompare(b.n, 'ko'));
  const list = () => F.v === 'none' ? held() : scored().filter(r => F.v === 'all' || ans(r) === F.v);
  const d$ = v => '$' + (v >= 100 ? Math.round(v).toLocaleString() : v.toFixed(1)), p1 = v => v >= 10 ? Math.round(v) : Math.max(.1, v).toFixed(1), open = r => r.why && r.why !== 'price' && kx(r) <= 1;
  const gap = r => { const x = kx(r); return sell() ? (r.holder === 'sell' && WHY[r.ckf]) || `기대수익 연 ${pc(r.er, 1)}` : r.why === 'quality' ? WHY[r.ckf] || '확인할 것이 남음' : r.why === 'range' ? '빗나갈 폭이 큼' : r.turn ? '종가로 다시 정함' : x <= 1 ? `${p1((1 - x) * 100)}% 쌈` : `${p1((1 - 1 / x) * 100)}% 더 내리면`; };
  const lv = r => { const q = now(r); return q && r.buy_px ? { ...r, price: q.p, turn: (r.why === 'price' || r.entry === 'buy') && (q.p <= r.buy_px) !== (r.price <= r.buy_px) } : r; };
  const tone = a => a === 'hold' ? 'wait' : a === 'sell' ? 'avoid' : a;
  let nRow = 0, pack = null;
  function rank() {
    document.title = '펀더멘털 저울'; const S = IX.sets && Object.keys(SETS).filter(k => IX.sets[k]?.length);
    main.innerHTML = `<div class="rk"><div class="rtop"><div><h1 id="h"></h1><p id="hp"></p></div><div class="sg"><div id="side"><button data-k="buy">살 점수<s> 순</s></button><button data-k="cheap">싼 순</button><button data-k="sell">팔 점수<s> 순</s></button></div>${S?.length ? `<div id="set"><button data-k="all">S&amp;P500</button>${S.map(k => `<button data-k="${k}">${k === 'top50' ? '시총 50<s>위</s>' : '나스닥<s>100</s>'}</button>`).join('')}</div>` : ''}</div></div>
      <svg id="swm" role="img" aria-label="점 하나가 회사 하나. 검은 선이 살 값이고, 왼쪽일수록 싸고 오른쪽일수록 비쌉니다"></svg>
      <div class="rm"><section class="rl0"><div class="rtab" id="vf"></div><div id="rows"></div></section><aside id="sd"></aside></div></div>`;
    $('.sg').onclick = e => { const b = e.target.closest('button'); if (!b) return; F[b.parentNode.id] = b.dataset.k; if (b.parentNode.id === 'side') F.v = 'all'; F.p = 0; F.sel = null; draw(); };
    $('#vf').onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.k) { F.v = b.dataset.k; F.p = 0; } else F.p += +b.dataset.p; F.sel = null; draw(); };
    $('#rows').onclick = e => { const b = e.target.closest('.row'); if (!b) return; const r = IX.rows.find(x => x.t === b.dataset.t); if (!wide.matches || F.sel === r.t) { if (r.st !== 'unsupported') location.hash = r.t.toLowerCase(); return; } F.sel = r.t; draw(); };
    $('#swm').onclick = e => { const t = e.target.dataset?.t; if (!t) return; const r = IX.rows.find(x => x.t === t); F.sel = t; if (F.v !== 'all' && ans(r) !== F.v) F.v = 'all'; F.p = Math.floor(list().indexOf(r) / nRow); draw(); };
    let k = ''; const fit = () => { const a = $('#rows'), n = a.clientWidth + 'x' + a.clientHeight; if (n !== k) { k = n; draw(); } }; watch($('#rows'), fit); fit();
    // 장중에는 보이는 줄의 가격 자와 거리, 옆 카드만 지금 값으로 바꾼다. 순위와 답은 종가 그대로
    quotes(() => $$('#rows .row').map(e => e.dataset.t), () => { $$('#rows .row').forEach(e => { const r = IX.rows.find(x => x.t === e.dataset.t); if (r.sb == null || !now(r)) return; const h = lane(lv(r)); if (e.dataset.l !== h) { e.dataset.l = h; $('.ln', e).outerHTML = h; $('.vd', e).innerHTML = `<b>${SHORT[ans(r)]}</b>${gap(lv(r))}`; } }); side(IX.rows.find(r => r.t === F.sel)); foot(); }, 5);
  }
  // 살 값에 견준 지금 값을 로그 눈금에 놓고, 점이 겹치지 않게 위아래로 쌓는다
  const A0 = Math.log(.3), A1 = Math.log(5.6), ax = x => (Math.max(A0, Math.min(A1, Math.log(x))) - A0) / (A1 - A0);
  function swarm(L) {
    const el = $('#swm'), W = el.clientWidth, H = el.clientHeight, ph = W < 700, pad = 8, top = ph ? 26 : 44, bot = 24, cy = (top + H - bot) / 2, X = x => pad + ax(x) * (W - 2 * pad), key = [W, H, F.set, L.length].join(); el.setAttribute('viewBox', `0 0 ${W} ${H}`);
    if (pack?.key !== key) {
      const S = [...L].sort((a, b) => kx(a) - kx(b)); let R = ph ? 4.2 : 8, P;
      for (; ; R -= .3) {
        P = []; let out = 0; const d = 2 * R + 1.4;
        for (const r of S) { const x = X(kx(r)), near = P.filter(o => Math.abs(o.x - x) < d), c = [0]; near.forEach(o => { const h = Math.sqrt(d * d - (o.x - x) ** 2); c.push(o.y + h, o.y - h); }); const M = (H - bot - top) / 2 - R; let y = c.sort((a, b) => Math.abs(a) - Math.abs(b)).find(y => near.every(o => (o.x - x) ** 2 + (o.y - y) ** 2 >= d * d - .01)); if (Math.abs(y) > M) { out++; y = Math.sign(y) * M; } P.push({ r, x, y }); }
        if (out <= (ph ? S.length * .02 : 0) || R < (ph ? 1.4 : 2.6)) break;
      }
      pack = { key, R, P };
    }
    const { R, P } = pack, x1 = X(1), txt = (x, t, c = '', a = 'middle') => `<text x="${x}" y="${H - 5}" text-anchor="${a}" class="${c}">${t}</text>`; let lb = ''; const used = [[], []];
    if (!ph) [F.sel, ...['TSLA', 'NVDA', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NFLX', 'COST', 'JPM', 'WMT', 'LLY', 'V', 'ADBE', 'KO'].filter(t => t !== F.sel)].map(t => P.find(o => o.r.t === t)).filter(Boolean).slice(0, 13).forEach(o => {
      const w = o.r.n.length * 13 + 14, me = o.r.t === F.sel, x = Math.max(w / 2, Math.min(W - w / 2, o.x));
      for (let j = 0; j < 2; j++) { if (!me && Math.abs(o.x - x1) < 14 || used[j].some(([a, b]) => x - w / 2 < b && x + w / 2 > a) || (j ? used[0].some(q => q[2] > x - w / 2 && q[2] < x + w / 2) : used[1].some(([a, b]) => o.x > a && o.x < b))) continue; used[j].push([x - w / 2, x + w / 2, o.x]); const y = 13 + j * 17; lb += `<path d="M${o.x} ${y + 4}V${cy + o.y - R - 1}" stroke="var(--sub)" opacity=".45"/><text x="${x}" y="${y}" text-anchor="middle" class="${me ? 'big' : ''}">${esc(o.r.n)}</text>`; break; }
    });
    el.innerHTML = `<path d="M${x1} ${ph ? 20 : 36}V${H - (ph ? 28 : 23)}" stroke="var(--ink)" stroke-width="2"/>` + lb + P.map(o => { const me = o.r.t === F.sel, h = !sell() && open(o.r), c = `var(--${tone(ans(o.r))})`; return `<circle data-t="${esc(o.r.t)}" class="${F.v === 'all' || ans(o.r) === F.v || me ? '' : 'off'}" cx="${o.x.toFixed(1)}" cy="${(cy + o.y).toFixed(1)}" r="${h ? R - 1.2 : R}" fill="${h ? 'var(--bg)' : c}" stroke="${me ? 'var(--ink)' : h ? c : 'none'}" stroke-width="${me ? 3 : 2.4}"><title>${esc(o.r.n)}</title></circle>`; }).join('')
      + txt(pad, ph ? '쌈' : '← 살 값보다 쌈', '', 'start') + txt(X(.5), '절반') + txt(x1, '살 값', 'big') + txt(X(2), '2배') + txt(X(3), '3배') + txt(W - pad, ph ? '비쌈' : '5배 넘게 비쌈 →', '', 'end');
  }
  const B0 = Math.log(.3), B1 = Math.log(2.6), bx = x => (Math.max(B0, Math.min(B1, Math.log(x))) - B0) / (B1 - B0) * 62 + 19, ONE = bx(1);
  const lane = r => { const x = bx(kx(r)), lo = x <= ONE; return `<span class="ln" style="--one:${ONE}%"><u style="left:${Math.min(x, ONE)}%;width:${Math.abs(x - ONE)}%"></u><i class="${!sell() && open(r) ? 'h' : ''}" style="left:${x}%"></i><em style="${lo ? `right:calc(${100 - x}% + 14px)` : `left:calc(${x}% + 14px)`}">${d$(r.price)}</em><em class="b" style="${lo ? `left:calc(${ONE}% + 10px)` : `right:calc(${100 - ONE}% + 10px)`}">${d$(r.buy_px)}</em></span>`; };
  function draw() {
    const box = $('#rows'); if (!box) return; const A = scored(), N = held(), cnt = v => A.filter(r => ans(r) === v).length, h = box.clientHeight; nRow = Math.max(3, Math.floor(h / 48)); box.style.setProperty('--h', Math.min(58, Math.floor(h / nRow)) + 'px');
    const L = list(), P = Math.max(1, Math.ceil(L.length / nRow)); F.p = Math.max(0, Math.min(F.p, P - 1)); const pg = L.slice(F.p * nRow, F.p * nRow + nRow); if (!pg.some(r => r.t === F.sel)) F.sel = pg[0]?.t;
    $$('.sg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === F[b.parentNode.id]));
    $('#h').innerHTML = sell() ? `줄이거나 팔 값은 <em class="dn">${cnt('sell') + cnt('trim')}곳</em>` : `지금 사도 되는 값은 <em>${cnt('buy')}곳</em>`; $('#hp').textContent = `${F.set === 'all' ? 'S&P 500' : SETS[F.set]}에서 값을 잴 수 있는 ${A.length}곳 가운데`; $('#hp').insertAdjacentHTML('beforeend', '<span id="hpt"></span>'); foot();
    $('#vf').innerHTML = [['all', '모두', A.length], ...(sell() ? ['sell', 'trim', 'hold'] : ['buy', 'wait', 'avoid']).map(v => [v, SHORT[v], cnt(v), tone(v)]), ['none', '보류', N.length, 'none']].map(([v, t, z, d]) => `<button data-k="${v}" aria-pressed="${F.v === v}">${d ? `<i style="--d:var(--${d})"></i>` : ''}${t}<small>${z}</small></button>`).join('') + `<div class="rpg"><button data-p="-1" ${F.p ? '' : 'disabled'} aria-label="이전 쪽">‹</button><span>${F.p + 1} / ${P}</span><button data-p="1" ${F.p < P - 1 ? '' : 'disabled'} aria-label="다음 쪽">›</button></div>`;
    box.innerHTML = pg.map(r => r.sb == null ? `<button class="row no" data-t="${esc(r.t)}" aria-current="${r.t === F.sel}"><span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)}</small></span><span class="vd">${esc(r.r || '')}</span></button>` : `<button class="row ${ans(r)}" data-t="${esc(r.t)}" aria-current="${r.t === F.sel}"><span class="n1">${F.side === 'cheap' ? 1 + A.indexOf(r) : 1 + A.filter(x => val(x) > val(r)).length}</span><span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)}${r.w ? ' · ' + esc(r.w) : ''}</small></span>${lane(lv(r))}<span class="vd"><b>${SHORT[ans(r)]}</b>${gap(lv(r))}</span><span class="pt">${val(r).toFixed(0)}</span></button>`).join('') || '<p class="none0">여기에 해당하는 회사가 없습니다.</p>';
    swarm(A); side(IX.rows.find(r => r.t === F.sel)); lw?.now();
  }
  function side(r) {
    if (r) r = lv(r);
    const el = $('#sd'); if (!r || !wide.matches) { el.innerHTML = ''; return; } const go = t => `<a class="rgo" href="#${r.t.toLowerCase()}">${t}</a>`; el.className = r.sb == null ? '' : ans(r);
    if (r.sb == null) { el.innerHTML = `<p class="co">${esc(r.n)} ${esc(r.t)}</p><h2>판정 보류</h2><p class="hr0">${esc(r.r || '')}. 새 자료가 들어오면 다시 계산합니다.</p>${r.st === 'unsupported' ? '' : go('공시된 숫자 보기')}`; return; }
    const v = ans(r), P = sell() ? r.ps : r.pb, lo = LO[v], seg = P.map((p, i) => i ? p : [p[0] - lo, p[1] - lo]), x = Math.max(3, Math.min(97, 50 + 50 * Math.log(kx(r)) / Math.log(3.2)));
    el.innerHTML = `<div class="a"><div><p class="co">${esc(r.n)} ${esc(r.t)}</p><h2>${SHORT[v]}</h2><p class="ry">${sell() || r.why && r.why !== 'price' ? gap(r) : r.turn ? '답은 오늘 종가로 다시 정합니다' : kx(r) <= 1 ? '살 값보다 ' + gap(r) : gap(r) + ' 살 값'}</p></div><p class="scr"><b>${val(r).toFixed(0)}</b>${sell() ? '팔' : '살'} 점수 ${sell() ? r.rs : r.rb}위</p></div><div class="g"><u></u><s></s><i style="left:${x}%"></i><em class="n" style="left:${Math.max(14, Math.min(86, x))}%">지금 ${d$(r.price)}</em><em class="p">살 값 ${d$(r.buy_px)}</em></div>
      <ul>${lo ? `<li class="st0"><b>${SHORT[v]}에서 시작</b><em><b>${lo}</b>점</em></li>` : ''}${seg.map((s, i) => `<li><b>${PN[i]}</b><em><b>${s[0] < 0 ? '−' : '+'}${Math.abs(s[0]).toFixed(1)}</b> / ${s[1].toFixed(1)}</em><u><i style="width:${Math.max(0, s[0] / s[1] * 100)}%"></i></u><p>${esc(r.tx[i])}</p></li>`).join('')}</ul>${go(esc(r.n) + ' 자세히 보기')}`;
  }

  // ── 한눈에
  let mset = 'ndx100';
  const mrows = () => IX.rows.filter(r => r.entry && r.sb != null && (mset === 'all' || IX.sets[mset].includes(r.t)));
  function map() {
    const S = IX.sets && Object.keys(SETS).filter(k => IX.sets[k]?.length); if (!S?.includes(mset)) mset = 'all';
    const J = mrows(), n = k => J.filter(r => r.entry === k).length; document.title = '한눈에 · 펀더멘털 저울';
    main.innerHTML = `<div class="pane solo"><div><h1>${mset === 'all' ? 'S&amp;P500 ' : SETS[mset] + ' '}${J.length}곳 가운데 지금 값이 맞는 곳은 ${n('buy')}곳입니다</h1><p class="lead">점 하나가 회사 하나입니다. 오른쪽일수록 지금 값에 사서 기대할 수 있는 수익이 큽니다. 누르면 이유가 나옵니다.</p></div>${S?.length ? `<div class="seg" id="ms">${['all', ...S].map(k => `<button data-k="${k}" aria-pressed="${k === mset}">${SETS[k] || 'S&amp;P500'}</button>`).join('')}</div>` : ''}<div class="fit"><svg id="field" role="img" aria-label="회사별 기대수익률 분포"></svg></div></div>`;
    if ($('#ms')) $('#ms').onclick = e => { const b = e.target.closest('button'); if (b) { mset = b.dataset.k; route(); } }; fig($('#field'), field);
  }
  function field(el, w, h) {
    const J = mrows().sort((a, b) => a.er - b.er), x0 = .03, x1 = .165; let r = w < 600 ? 13 : 24, P, top, gap, X;
    for (; r > 2; r -= r > 6 ? .5 : .25) { gap = r * 2 + (r < 9 ? 1.5 : 3); X = v => r + 2 + (Math.min(x1, Math.max(x0, v)) - x0) / (x1 - x0) * (w - 2 * r - 4); const c = []; P = J.map(d => { const x = X(d.er); let k = 0; while (c.some(q => q[1] === k && Math.abs(q[0] - x) < gap)) k++; c.push([x, k]); return [d, x, k]; }); top = Math.max(...P.map(p => p[2])); if ((top + 1) * gap + 80 <= h) break; }
    const B = h - 46, z = (a, b, c) => `<rect x="${a}" y="26" width="${b - a}" height="${B - 26}" fill="${c}" opacity=".09"/>`, A = X(IX.AVOID), Y = X(IX.BUY), s = w < 600;
    el.innerHTML = z(0, A, 'var(--avoid)') + z(A, Y, 'var(--wait)') + z(Y, w, 'var(--buy)') + T(2, 18, '비쌉니다', 'font-weight="700" style="fill:var(--avoidT)"') + T((A + Y) / 2, 18, '기다리세요', 'font-weight="700" text-anchor="middle" style="fill:var(--waitT)"') + T(w - 2, 18, s ? '값이 맞음' : '사도 되는 값', 'font-weight="700" text-anchor="end" style="fill:var(--buyT)"')
      + P.map(([d, x, k]) => `<a href="#${d.t.toLowerCase()}" class="dot" aria-label="${esc(d.n)} 연 ${pc(d.er)} ${KO[d.entry]}"><title>${esc(d.n)} · 연 ${pc(d.er)} · ${KO[d.entry]}</title><circle cx="${x}" cy="${B - r - 3 - k * gap}" r="${r}" fill="var(--${d.entry})"/>${r > 12 ? `<text x="${x}" y="${B - r + 1 - k * gap}" text-anchor="middle" font-size="${Math.min(r * .72, r * 2.35 / d.t.length)}" font-weight="700" fill="#fff" style="pointer-events:none">${esc(d.t)}</text>` : ''}</a>`).join('')
      + `<path d="M0 ${B}H${w}" stroke="var(--ink)" stroke-width="1.5"/>` + [.04, IX.AVOID, IX.BUY, .12, .15].map(v => T(X(v), B + 20, pc(v, v === .065 ? 1 : 0), 'text-anchor="middle"')).join('') + T(w / 2, B + 41, s ? '기대할 수 있는 연 수익률 (추정)' : '지금 값에 샀을 때 기대할 수 있는 연 수익률 (추정, 양 끝은 묶음)', 'text-anchor="middle" style="fill:var(--sub)"');
  }

  // ── 얼마나 믿을까: 성적, 판정 기준, 직접 확인할 것을 한 화면에
  function trust() {
    document.title = '얼마나 믿을까 · 펀더멘털 저울'; const R = IX.rec, E = R.entry, f3 = R.forecast.find(f => f.h === 3), p1 = v => pc(v, v * 100 % 1 ? 1 : 0);
    const row = k => { const p = E[k].beat; return `<li class="${k}"><span class="tag">${KO[k]}</span><div class="half"><u style="left:${p * 100}%"></u></div><b>${pc(p, 1)}</b><small>30% 넘게 잃은 비율 ${pc(E[k].big, 1)}</small></li>`; };
    const it = (a, b) => `<li><span><b>${a}</b>${b}</span></li>`;
    main.innerHTML = `<div class="pane solo trust"><div><h1>'사세요'는 오를 종목이라는 뜻이 아닙니다</h1><p class="lead">과거에 '사세요'였던 회사가 3년 뒤 다른 회사들의 중간보다 더 오른 비율은 ${pc(E.buy.beat, 1)}로 반반이었습니다. 버는 돈에 비해 가격이 싸다는 뜻으로만 보세요.</p></div><div class="cols">
      <div class="col" data-l="과거 성적"><h3>3년 뒤 중간보다 더 오른 비율 <small>가운데 선이 50%</small></h3><ul class="tests">${row('buy')}${row('wait')}${row('avoid')}</ul><p class="use"><b>너무 비싼 회사를 피하는 데는 도움이 됩니다.</b> 기대수익이 연 ${p1(IX.RF)} 아래였던 회사는 ${pc(R.low.low.big, 1)}가 30% 넘게 잃었고, 나머지는 ${pc(R.low.other.big, 1)}였습니다.</p></div>
      <div class="col" data-l="판정 기준"><h3>판정 기준</h3><ul class="list pl one">${it('기대수익', '앞으로 10년 동안 주주 몫으로 남을 현금을 지금 가격과 견준 연 수익률입니다.')}${it('사세요', `기대수익이 연 ${p1(IX.BUY)} 이상이고 확인 항목을 통과했습니다.`)}${it('기다리세요', '그 사이이거나 아직 확인할 것이 남았습니다.')}${it('비쌉니다', `기대수익이 연 ${p1(IX.AVOID)}에 못 미칩니다.`)}${it('이미 갖고 있다면', `연 ${p1(IX.RF)} 아래면 일부 줄이고, 실적까지 무너지면 팝니다.`)}</ul></div>
      <div class="col" data-l="직접 확인할 것"><h3>사기 전에 직접 확인할 것</h3><ul class="list pl one">${it('빚과 현금', '부채, 현금, 주식 보상은 계산에 들어 있지 않습니다.')}${it('차트와 시장 분위기', '실적과 어닝콜만 봅니다. 차트, 수급, 경기는 넣지 않습니다.')}${it('추정이 빗나가는 폭', `3년 성장률 추정은 보통 해마다 ${f3.model.toFixed(1)}%포인트쯤 빗나갔습니다.`)}${it('점수', '점수가 높다고 더 오르는 것은 아닙니다.')}${it('과거 성적', '망하거나 사라진 회사가 빠져 있어, 실제로는 이보다 나쁠 수 있습니다.')}</ul></div></div></div>`;
    settle(main);
  }

  // ── 회사 화면
  let tab = 'score';
  const TAB = { score: '점수', price: '살 값', when: '이렇게 되면', grow: '성장', margin: '이익률', own: '과거 값', said: '어닝콜', check: '확인' };
  let per = 'y';   // 성장과 이익률 탭이 함께 쓰는 연·분기 선택
  const PER = `<div class="seg" id="per"><button data-k="y">연 단위</button><button data-k="q">분기 단위</button></div>`, q4 = o => `지난 4분기, ${ym(o.end)} 분기까지`, q1 = o => `지난 분기 말, ${ym(o.end)}`;
  const msg = (h, p) => { main.innerHTML = `<div class="pane solo"><div><h1>${h}</h1><p class="lead">${p}</p><a class="go" href="#">순위로 돌아가기</a></div></div>`; };
  async function company(t) {
    const row = IX.rows.find(r => r.t === t);
    if (!row) return msg(`${esc(t)}는 여기서 다루지 않습니다`, `S&amp;P500 회사 가운데 자료가 갖춰진 ${IX.rows.length}곳을 봅니다. ETF는 회사가 아니라서 실적으로 값을 재지 않습니다. 위에서 다른 회사를 찾아 주세요.`);
    if (row.st === 'unsupported') return msg(`${esc(row.n)}, 판정 보류`, `${esc(row.r)}. 새 자료가 들어오면 다시 계산합니다.`);
    let o; try { o = (await (packs[row.g] ||= fetch(`g${row.g}.json`, { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).catch(e => { packs[row.g] = null; throw e; })))[t]; if (!o) throw 0; } catch { return msg('자료를 불러오지 못했습니다', '잠시 뒤 새로 고쳐 주세요.'); }
    if (key() !== t) return; const v = row.sb == null ? 'none' : o.entry; document.title = `${o.name} ${KO[v]}`;
    const L = list(), at = L.findIndex(r => r.t === t), pv = at > 0 ? L[at - 1] : null, nx = at >= 0 && at < L.length - 1 ? L[at + 1] : null, can = r => r && r.st !== 'unsupported', bank = o.kind === 'bank', K = Object.keys(TAB).filter(k => ({ score: row.sb != null, price: !!o.buy_px, grow: !!o.gs || bank && !!o.roes, margin: o.years.length > 2 && !bank, own: ['pe', 'pb', 'ps'].some(x => o.own[x].now), said: 1, check: o.checks.length || o.counter.length, when: !!o.when?.length })[k]);
    if (!K.includes(tab)) tab = K[0];
    main.innerHTML = `<div class="comp"><div class="hero ${v}"><div class="nm"><p class="co">${esc(o.name)} <span>${esc(t)}<i> · ${esc(o.what || '')}</i></span></p><p class="nowq" id="nowq" hidden></p><h1>${KO[v]}</h1></div>${row.sb != null ? `<div class="pt"><b>${row.sb.toFixed(1)}</b><small>점 · ${IX.of}곳 중 ${row.rb}위</small></div>` : ''}<p class="ln"><span id="ln">${esc(o.line)}</span>${row.sb != null ? ` <b>이미 갖고 있다면 ${HO[o.holder]}.</b>` : ''}</p><div class="pn">${can(pv) ? `<a href="#${pv.t.toLowerCase()}" aria-label="앞 순위 ${esc(pv.n)}">‹</a>` : '<span></span>'}${can(nx) ? `<a href="#${nx.t.toLowerCase()}" aria-label="다음 순위 ${esc(nx.n)}">›</a>` : '<span></span>'}</div></div>
      <div class="seg full tabs" id="ct" style="--n:${K.length}">${K.map(k => `<button data-k="${k}">${TAB[k]}</button>`).join('')}</div><div class="pane body" id="cb"></div></div>`;
    const cb = $('#cb'), top = [...obs]; const go = () => { obs.filter(x => !top.includes(x)).forEach(x => x.disconnect()); obs = [...top]; $$('#ct button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === tab)); cb.innerHTML = VIEW[tab](o, row); settle(cb); AFTER[tab]?.(o, row); const p = $('#per'); if (p) { $$('button', p).forEach(b => b.setAttribute('aria-pressed', b.dataset.k === per)); p.onclick = e => { const b = e.target.closest('button'); if (b && b.dataset.k !== per) { per = b.dataset.k; go(); } }; } };
    $('#ct').onclick = e => { const b = e.target.closest('button'); if (b) { tab = b.dataset.k; go(); } }; go();
    const live = () => { const q = now({ t, price: o.price }), was = o.live; if (!q || !$('#nowq')) return; const e = $('#nowq'); e.hidden = false; e.innerHTML = `지금 <b>${px(q.p)}</b> ${sg(q.chg / 100, 1)} <span>${LQ.stamp(q)}</span>`; $('#ln').textContent = o.line.replace(/^지금 값/, `${ymd(o.price_d).slice(6)} 종가`); o.live = q; foot(); if (tab === 'price' && (!was || px(was.p) !== px(q.p))) go(); };
    o.live = null; quotes(() => [t], live, 5); live();
  }
  const VIEW = {
    score: (o, r) => `<div class="cols"><div class="col" data-l="살 점수"><h3>살 점수 ${r.sb.toFixed(1)}점 <small>${IX.of}곳 중 ${r.rb}위</small></h3>${parts(r, 'buy')}</div><div class="col" data-l="팔 점수"><h3>팔 점수 ${r.ss.toFixed(1)}점 <small>${IX.of}곳 중 ${r.rs}위 · ${HO[r.holder]}</small></h3>${parts(r, 'sell')}</div></div><p class="s mean">점수가 높다고 더 오르는 것은 아닙니다. 과거에 '사세요'였던 회사가 3년 뒤 다른 회사들의 중간보다 더 오른 비율은 ${pc(IX.rec.entry.buy.beat, 1)}로 반반이었습니다. <a href="#/trust">과거 성적</a></p>`,
    price: (o, r) => { const risk = o.said?.changed.find(c => c.kind === 'risk'); const P = o.live?.p ?? o.price, turn = o.live && (P <= o.buy_px) !== (o.price <= o.buy_px); return `<h2>${P <= o.buy_px ? `지금 값은 살 값보다 ${pc(1 - P / o.buy_px)} 아래에 있습니다` : `${pc(1 - o.buy_px / P)} 내려오면 살 값입니다`}${turn ? ' <small>답은 오늘 종가로 다시 정합니다</small>' : ''}</h2><div class="hero ${o.entry} rl"><svg id="ruler" role="img" aria-label="살 값과 지금 값"></svg></div><ul class="list pl"><li><span>${px(o.buy_px)} 아래면 연 9%를 기대할 수 있습니다</span><b>살 값</b><small>추정이 빗나갈 폭까지 넣으면 ${px(o.buy_lo)}~${px(o.buy_hi)}입니다.</small></li><li><span>${px(o.rf_px)} 위면 국채 이자 수준이라 일부 줄일 값입니다</span><b>줄일 값</b></li><li><span>성장과 이익률을 낮게 잡으면 연 ${pc(o.er_lo, 1)}, 높게 잡으면 연 ${pc(o.er_hi, 1)}입니다</span><b>연 ${pc(o.er, 1)}</b></li><li><span>${ymd(o.price_d)} 종가, ${ymd(o.end)} 분기까지 반영했습니다</span><b>${o.next_guess ? ym(o.next) + '쯤' : ymd(o.next).slice(6)}</b><small>오른쪽은 다음 실적일입니다${o.next_guess ? ' (날짜 미정)' : ''}. 나오면 다시 계산합니다.</small></li>${risk ? `<li><span>계산에 넣지 않은 위험: ${esc(risk.text)}</span><b class="dn">위험</b></li>` : ''}</ul>`; },
    grow: o => {
      const Y = per === 'y', bank = o.kind === 'bank', need = o.g_need, chart = `<div class="col" data-l="${Y ? '해마다' : '분기마다'}"><h3>매출 성장률 <small>${Y ? `${ym(o.end).slice(6)} 분기까지 4분기 합계, 1년 전과 견줌` : '분기 매출, 1년 전 같은 분기와 견줌'}</small></h3><div class="fit"><svg id="gb" role="img" aria-label="${Y ? '해마다' : '분기마다'} 매출 성장률"></svg></div>${bank ? '' : `<div class="key"><span><i class="fact"></i>공시된 값</span>${Y ? '<span><i class="est"></i>추정, 붉은 선은 빗나갈 수 있는 범위</span>' : ''}</div>`}</div>`;
      if (bank) return `<div class="hr"><h2>자기자본 100달러로 한 해 ${(o.roe * 100).toFixed(1)}달러를 벌었습니다 <small>${q4(o)}</small></h2>${PER}</div><div class="cols"><div class="col" data-l="ROE"><h3>자기자본이익률(ROE) <small>4분기 합계, 5년 평균 ${pc(o.roe_avg, 1)}</small></h3><div class="fit"><svg id="roe" role="img" aria-label="자기자본이익률 추이"></svg></div></div>${chart}</div>`;
      const g = o.gsrc, h = !Y ? `최근 분기 매출은 1년 전 같은 분기보다 ${sg(o.y0)}입니다` : need == null ? `매출은 앞으로 5년 동안 해마다 ${pc(o.g5)}쯤 늘 것으로 봅니다` : need > o.g5 + .005 ? `지금 값은 해마다 ${pc(need)} 성장을 바라는데, 추정은 ${pc(o.g5)}입니다` : need < -.005 ? `매출이 해마다 ${pc(-need)}씩 줄어도 연 9%가 나오는 값입니다` : `해마다 ${pc(need)}만 자라도 되는 값인데, 추정은 ${pc(o.g5)}입니다`;
      return `<div class="hr"><h2>${h}</h2>${PER}</div><div class="cols">${chart}<div class="col" data-l="근거"><h3>견주기와 근거</h3><ul class="list pl">${o.g5past != null ? `<li><span>지난 5년 실제</span><b>연 ${pc(o.g5past)}</b><small>${ym(o.end)} 분기까지, SEC 공시</small></li>` : ''}<li><span>앞으로 5년 추정</span><b>연 ${pc(o.g5)}</b><small>빗나갈 수 있는 범위 ${pc(o.g5lo)}~${pc(o.g5hi)}</small></li>${need != null ? `<li><span>연 9%를 벌려면 필요한 성장</span><b>연 ${pc(need)}</b><small>지금 주가에 샀을 때, 앞으로 5년 기준</small></li>` : ''}<li><span>최근 분기 매출</span><b>${sg(o.y0)}</b><small>${ym(o.end)}에 끝난 분기, 1년 전 같은 분기와 견줌</small></li>${g ? `<li><span>회사 전망: ${esc(g.item || '')}</span><b>${esc(g.value || '')}</b><small>${ymd(g.call)} 어닝콜${g.y0 != null ? ` · 1년 전과 견주면 ${sg(g.y0)}` : ''}${g.beat ? ` (전망을 넘겨 온 버릇 ${sg(g.beat, 1)} 더함)` : ''}</small></li>` : ''}${g && g.item2 && g.item2 !== g.item ? `<li><span>회사 전망: ${esc(g.item2)}</span><b>${esc(g.value2)}</b><small>${ymd(g.call)} 어닝콜</small></li>` : ''}
        <li><span>비슷했던 과거 사례</span><b>${o.sample.length ? '100건' : '없음'}</b><small>${esc(o.sample.slice(0, 3).map(s => `${s[0]} ${s[1].slice(0, 4)}년(그때 ${sg(s[2])}, 다음 해 ${sg(s[3][0])})`).join(', '))}</small></li>${o.cyc ? '<li><span>원자재 값에 따라 출렁이는 업종</span><b>평균 성장률</b><small>최근 성장이 이어진다고 보지 않고 큰 회사의 평균 성장률을 씁니다.</small></li>' : ''}</ul></div></div>`;
    },
    margin: o => { const Y = per === 'y', Q = o.q.filter(x => x[3] != null), z = Q.at(-1), y = z && Q.find(x => Math.abs(new Date(z[0]) - new Date(x[0]) - 31557e6) < 30 * 864e5), m5 = o.ms?.[4], md = m5 - o.m, N = o.use === 'oi_a' ? '영업이익률' : '순이익률';
      return `<div class="hr"><h2>${!Y && z ? `최근 분기 ${N}은 ${pc(z[3], 1)}${y ? `, 1년 전 같은 분기는 ${pc(y[3], 1)}였습니다` : '입니다'}` : o.gs ? `지난 4분기 ${N} ${pc(o.m, 1)}, 5년 뒤 ${pc(m5, 1)}로 ${Math.abs(md) < .01 ? '비슷하게 갈' : md < 0 ? '내려올' : '오를'} 것으로 봅니다` : `최근 분기 매출은 1년 전 같은 분기보다 ${sg(o.y0)}입니다`}</h2>${PER}</div><div class="fit"><svg id="yrs" role="img" aria-label="매출과 이익률"></svg></div><div class="key"><span><i class="fact"></i>공시된 값, ${ym(o.end)} 분기까지</span>${!Y ? '<span>계절을 타는 회사는 1년 전 같은 분기와 견주세요</span>' : o.gs ? '<span><i class="est"></i>추정</span>' : '<span>판정을 보류한 회사라 추정은 그리지 않습니다</span>'}${o.odd.length ? `<span>한 번뿐인 손익으로 보고 걷어 낸 분기: ${o.odd.slice(0, 2).map(x => `${ym(x.end)} ${x.v > 0 ? '+' : '−'}${usd(Math.abs(x.v))}`).join(', ')}${o.odd.length > 2 ? ` 외 ${o.odd.length - 2}개` : ''}</span>` : ''}</div>`; },
    own: o => { const k = o.kind === 'bank' ? 'pb' : ['pe', 'pb', 'ps'].find(k => o.own[k].pct != null && o.own[k].now), x = k && o.own[k], p = x?.pct; return `<div class="hr"><h2>${!x || p == null ? '자기 과거와 견줄 만큼 기록이 쌓이지 않았습니다' : `${NM[k]} ${x.now.toFixed(1)}배는 이 회사의 ${x.since.slice(0, 4)}년 이후 기록에서 ${p < .02 ? '거의 가장 싼 때' : p > .98 ? '거의 가장 비싼 때' : p < .5 ? `싼 쪽 ${pc(p)} 안` : `비싼 쪽 ${pc(1 - p)} 안`}입니다`}</h2><div class="seg" id="mt">${['pe', 'pb', 'ps'].map(a => `<button data-k="${a}" aria-pressed="${a === (k || 'pe')}">${NM[a]}</button>`).join('')}</div></div><p class="lead x" id="bn"></p><div class="fit" id="band"></div><div class="nums" id="on"></div>`; },
    said: o => { const s = o.said; if (!s) return '<h2>확인을 마친 어닝콜 기록이 아직 없습니다</h2><p class="lead">이 회사는 공시된 숫자만으로 추정했습니다.</p>'; const tr = o.track, ic = { up: ['▲', 'up'], dn: ['▼', 'dn'], risk: ['위험', 'dn'], gone: ['중단', ''], new: ['새로', ''] };
      return `<h2>${tr.length >= 2 ? `회사는 매출 전망을 최근 ${tr.length}번 중 ${tr.filter(x => x.gap > 0).length}번 넘겼습니다` : `${ymd(s.date)} 어닝콜에서 회사가 한 말`}</h2>${tr.length >= 2 ? `<p class="lead x">${ymd(s.date)} 어닝콜 기준입니다.</p>` : ''}<div class="cols c3"><div class="col" data-l="앞으로"><h3>앞으로에 대해 한 말</h3><ul class="list pl">${s.guide.length ? s.guide.map(g => `<li><span>${esc(g.item)}</span><b>${esc(g.value)}</b>${g.prev ? `<small>지난번보다 ${esc(g.prev)}</small>` : ''}${g.quote ? `<q lang="en">${esc(g.quote)}</q>` : ''}</li>`).join('') : '<li><span>숫자로 밝힌 전망이 없습니다.</span></li>'}</ul></div>
        <div class="col" data-l="달라진 것"><h3>지난 분기와 달라진 것</h3><ul class="list chg pl">${s.changed.map(c => { const i = ic[c.kind] || ['·', '']; return `<li><b class="${i[1]}">${i[0]}</b><span>${esc(c.text)}</span></li>`; }).join('') || '<li><span></span><span>뚜렷이 달라진 말이 없습니다.</span></li>'}</ul></div>
        ${tr.length ? `<div class="col" data-l="약속과 실제"><h3>약속한 매출과 실제</h3><ul class="list pl">${tr.map(x => `<li><span>${ym(x.end)} 분기</span><b class="${x.gap > 0 ? 'up' : 'dn'}">${x.gap > 0 ? '▲ ' : '▼ '}${sg(x.gap, 1)}</b><small>전망 ${usd(x.guide)}, 실제 ${usd(x.actual)}</small></li>`).join('')}</ul></div>` : ''}</div>`; },
    check: o => { const b = o.checks.filter(c => c.ok === false), n = o.checks.filter(c => c.ok === null).length; return `<h2>${b.length ? `확인 항목 ${o.checks.length}개 가운데 ${b.length}개를 통과하지 못했습니다` : n ? '확인할 수 있는 항목은 모두 통과했습니다' : '확인 항목을 모두 통과했습니다'}</h2><p class="lead x">탈락이 있으면 값이 싸도 사세요라고 하지 않습니다. 주의는 답을 바꾸지는 않지만 살펴볼 항목입니다.${n ? ` 자료가 없어 확인하지 못한 것은 ${n}개입니다.` : ''}</p><div class="cols"><div class="col" data-l="확인 항목"><h3>확인 항목 <small>${ym(o.end)} 분기까지의 공시</small></h3><ul class="list ck pl">${o.checks.map(c => `<li><b class="st ${c.st}">${ST[c.st]}</b><span>${esc(c.name)}${c.text ? `<br><small>${esc(c.text)}</small>` : ''}</span></li>`).join('')}</ul></div><div class="col" data-l="틀릴 수 있는 이유"><h3>이 판정이 틀릴 수 있는 이유</h3><ul class="list pl one">${o.counter.map(c => `<li><span>${esc(c.text)}</span></li>`).join('')}</ul></div></div>`; },
    when: o => {
      const W = o.when, at = { buy: 'buy', wait: 'careful', avoid: 'careful' }[o.entry], day = `${ymd(o.next).slice(6)}${o.next_guess ? '쯤' : ''} 실적`, first = W.filter(x => !x.both).sort((a, b) => a.near - b.near)[0] || W[0];
      const now = { buy: o.entry === 'buy' && ['지금 답: 사세요', `주가가 ${px(o.buy_px)} 아래에 있고 탈락 도장이 없는 동안 이어집니다.`], careful: at === 'careful' && [`지금 답: ${KO[o.entry]}`, o.entry === 'avoid' ? `주가가 ${px(o.avoid_px)} 위라 연 6.5%도 어렵습니다.` : o.why === 'price' ? `주가가 ${px(o.buy_px)}과 ${px(o.avoid_px)} 사이에 있습니다.` : o.why === 'quality' ? '값보다 확인 항목이 먼저 풀려야 합니다.' : '추정이 빗나갈 폭이 커서 여유가 모자랍니다.'], sell: o.holder !== 'hold' && [`지금 답: ${HO[o.holder]}`, `주가가 ${px(o.rf_px)} 아래로 내려오면 그대로 두세요로 돌아옵니다.`] };
      const li = x => `<li><span>${esc(x.what)}</span><b>${esc(x.gap)}</b><small><i class="to">${esc(x.ans)}</i>지금 ${esc(x.now)} · ${x.when === 'price' ? '날마다 종가로 확인' : day + '에서 확인'}</small></li>`;
      const col = (k, t, c) => { const L = W.filter(x => x.to === k), near = L.filter(x => x.near <= 6), S = near.length ? near : L.slice(0, 1), n = now[k]; return `<div class="col w ${c}" data-l="${t.slice(7)}"><h3>${t}</h3><ul class="list wl pl">${n ? `<li class="now"><span>${n[0]}</span><small>${n[1]}</small></li>` : ''}${S.map(li).join('') || (n ? '' : '<li><span>지금 자료에서 닿을 만한 조건이 없습니다.</span></li>')}</ul></div>`; };
      return `<h2>${esc(first.what)} ${esc(first.ans)}로 바뀝니다 <small>가장 가까운 조건, 지금 ${esc(first.now)}</small></h2><p class="lead x">다른 조건이 그대로일 때 답이 바뀌는 값입니다. 굵은 숫자는 남은 거리입니다.</p><div class="cols cw">${col('buy', '이렇게 되면 사자', 'buy')}${col('careful', '이렇게 되면 조심하자', 'wait')}${col('sell', '이렇게 되면 팔자', 'avoid')}</div>`;
    }
  };
  const AFTER = {
    price: o => fig($('#ruler'), (e, w) => ruler(e, w, o)), margin: o => fig($('#yrs'), (e, w, h) => years(e, w, o, h)),
    grow: o => { fig($('#gb'), (e, w, h) => gbars(e, w, h, o)); $('#roe') && fig($('#roe'), (e, w, h) => lineChart(e, w, (per === 'y' ? o.roes.filter((_, i) => (o.roes.length - 1 - i) % 4 === 0) : o.roes).map(r => [r[0].slice(0, 7), r[1] * 100]), v => v.toFixed(1) + '%', h)); },
    own: o => {
      let k = $('#mt [aria-pressed=true]').dataset.k, off, J = null; const f = v => (v >= 100 ? Math.round(v) : v.toFixed(1)) + '배', box = $('#band'), say = t => box.innerHTML = `<p class="none0">${t}</p>`;
      const go = () => { const x = o.own[k], F = k === 'pe' && J?.fwd; off?.(); if (J) off = bandChart(box, J, { kind: k }); $('#bn').textContent = J ? bandChart.note(J, k) : WHAT[k];
        $('#on').className = F && x.med ? 'nums n4' : 'nums'; $('#on').innerHTML = `<div><small>${NM[k]} (${k === 'pb' ? q1(o) : q4(o)})</small><b>${x.now ? f(x.now) : '적자'}</b></div>${F ? `<div><small>Fwd PER (다음 회계연도 추정)</small><b>${f(F.pe)}</b></div>` : ''}${x.med ? `<div><small>과거 중간 (${x.since.slice(0, 4)}년부터)</small><b>${f(x.med)}</b></div><div><small>평소 범위 (가운데 60%)</small><b>${f(x.p20)}~${f(x.p80)}</b></div>` : '<div><small>기록이 3년보다 짧아 범위를 내지 않습니다</small></div>'}`; };
      $('#mt').onclick = e => { const x = e.target.closest('button'); if (!x) return; k = x.dataset.k; $$('#mt button').forEach(a => a.setAttribute('aria-pressed', a === x)); go(); };
      if (o.band) (bands[o.t] ||= fetch(`band/${o.t}.json`, { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); })).then(j => { if (box.isConnected) { J = j; go(); } }, () => { delete bands[o.t]; if (box.isConnected) say('차트 자료를 불러오지 못했습니다. 잠시 뒤 새로 고쳐 주세요.'); }); else say('과거 기록이 1년보다 짧아 차트를 그리지 않습니다.');
      go(); obs.push({ disconnect: () => off?.() });
    }
  };
  function ruler(el, w, o) {
    const P = o.live?.p ?? o.price, a = Math.min(P, o.buy_px, o.buy_lo) * .8, b = Math.max(P, o.avoid_px) * 1.22, X = v => 2 + (Math.log(v) - Math.log(a)) / (Math.log(b) - Math.log(a)) * (w - 4), B = X(o.buy_px), A = X(o.avoid_px), N = X(P), y = 62, h = 34, an = x => x < 90 ? 'start' : x > w - 90 ? 'end' : 'middle', W = 'style="fill:#fff"';
    const near = w < 600 || Math.abs(A - B) < 160; el.setAttribute('height', near ? 158 : 138);
    el.innerHTML = `<rect x="0" y="${y}" width="${B}" height="${h}" fill="#fff" opacity=".96"/><rect x="${B}" y="${y}" width="${A - B}" height="${h}" fill="#fff" opacity=".45"/><rect x="${A}" y="${y}" width="${w - A}" height="${h}" fill="#fff" opacity=".18"/>
      <path d="M${X(o.buy_lo)} ${y + h + 7}H${X(Math.min(b, o.buy_hi))}" stroke="#fff" stroke-width="3" opacity=".75"/>
      <path d="M${N} ${y + h + 2}V34" stroke="#fff" stroke-width="3"/><path d="M${N} ${y}V${y + h}" stroke="var(--c)" stroke-width="3"/><circle cx="${N}" cy="34" r="6" fill="#fff"/>` + `<text x="${N}" y="20" font-size="19" font-weight="800" text-anchor="${an(N)}" ${W}>지금 ${px(P)}</text>`
      + (B > 130 ? `<text x="${12}" y="${y + 22}" font-size="15" font-weight="700" style="fill:var(--c)">살 만한 값</text>` : '') + (w - A > 90 ? `<text x="${w - 10}" y="${y + 22}" font-size="15" font-weight="700" text-anchor="end" ${W}>비싼 값</text>` : '')
      + `<text x="${B}" y="${y + h + 30}" font-size="15" font-weight="700" text-anchor="${an(B)}" ${W}>${px(o.buy_px)} (연 9%)</text><text x="${A}" y="${y + h + (near ? 52 : 30)}" font-size="15" font-weight="700" text-anchor="${an(A)}" ${W}>${px(o.avoid_px)} (연 6.5%)</text>`;
  }
  const qn = d => `${d.slice(2, 4)}.${+d.slice(5, 7)}`;   // 분기 이름: 26.10 = 2026년 10월에 끝난 분기
  const PAT = '<defs><pattern id="hp" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V6" stroke="var(--ink)" stroke-width="1.6" opacity=".35"/></pattern></defs>';
  function gbars(el, w, h, o) {
    const Y = per === 'y', n = w < 480 ? (Y ? 5 : 7) : Y ? 8 : 13, A = Y ? o.years.map((y, i, a) => i && a[i - 1].rev ? { l: y.end.slice(0, 4), v: y.rev / a[i - 1].rev - 1 } : null).filter(Boolean) : o.q.filter(q => q[2] != null).map(q => ({ l: qn(q[0]), v: q[2] })), D = A.slice(-n); if (Y && o.gs) o.gs.forEach((g, i) => D.push({ l: `+${i + 1}년`, v: g[1], lo: g[0], hi: g[2], e: 1 }));
    if (!D.length) { el.innerHTML = T(w / 2, h / 2, '1년 전과 견줄 기록이 없습니다', 'text-anchor="middle" style="fill:var(--sub)"'); return; }
    const V = D.map(d => d.v), srt = V.map(Math.abs).sort((a, b) => a - b), cap = Math.max(.1, srt[Math.floor((srt.length - 1) * .8)] * 2.2), hi = Math.min(cap, Math.max(.04, ...V, ...D.map(d => d.hi || 0))), lo = Math.max(-cap, Math.min(0, ...V, ...D.map(d => d.lo || 0))), P = v => 22 + (hi - Math.max(lo, Math.min(hi, v))) / (hi - lo) * (h - 52 - (lo < 0 ? 20 : 0)), cw = w / D.length, bw = Math.min(56, cw * .66), fs = cw < 46 ? 12 : 14, z = P(0), skip = i => cw < 34 && i % 2 !== (D.length - 1) % 2;
    el.innerHTML = PAT + `<path d="M0 ${z}H${w}" stroke="var(--rule)"/>` + D.map((d, i) => { const x = i * cw + cw / 2, y = P(d.v), up = d.v >= 0, t = d.e ? (up ? Math.min(y, P(d.hi)) : Math.max(y, P(d.lo))) : y, a = `text-anchor="middle" font-size="${fs}"`; return `<rect x="${x - bw / 2}" y="${Math.min(y, z)}" width="${bw}" height="${Math.max(1, Math.abs(z - y))}" ${d.e ? 'fill="url(#hp)" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 3"' : 'fill="var(--ink)"'}/>${d.e ? `<path d="M${x} ${P(d.lo)}V${P(d.hi)}" stroke="var(--buy)" stroke-width="3"/>` : ''}` + (skip(i) ? '' : `<text x="${x}" y="${up ? t - 7 : t + fs + 4}" ${a} fill="var(--ink)">${cw < 46 ? (d.v < -.005 ? '−' : '') + Math.abs(d.v * 100).toFixed(0) + '%' : sg(d.v)}</text><text x="${x}" y="${h - 6}" ${a} fill="var(--sub)">${d.l}</text>`); }).join('');
  }
  function years(el, w, o, h) {
    const Q = per === 'q', n = Q ? (w < 600 ? 6 : 13) : w < 600 ? 5 : 8, H = Math.max(40, h - 202), F = (Q ? o.q.filter(q => q[1]).map(q => ({ l: qn(q[0]), r: q[1], m: q[3] })) : o.years.filter(y => y.rev).map(y => ({ l: y.end.slice(0, 4), r: y.rev, m: y.m }))).slice(-n), G = []; let r = o.rev, lo = r, hi = r;
    if (o.gs && !Q) o.gs.forEach((g, i) => { r *= 1 + g[1]; lo *= 1 + g[1] - .55 * (g[1] - g[0]); hi *= 1 + g[1] + .55 * (g[2] - g[1]); G.push({ l: `+${i + 1}년`, r, lo, hi, m: o.ms[i], e: 1 }); });
    const D = [...F, ...G], cw = w / D.length, bw = Math.min(64, cw * .66), mx = Math.max(...D.map(d => Math.max(d.r, Math.min(d.hi || 0, d.r * 1.8)))), Y = v => 46 + H - Math.min(1, v / mx) * H, ms = D.map(d => d.m).filter(x => x != null), a = Math.min(0, ...ms), b = Math.max(...ms, .05), M = v => H + 160 - (v - a) / (b - a) * 62, short = v => v >= 1e12 ? (v / 1e12).toFixed(1) + '조' : v >= 1e10 || v >= 1e9 ? Math.round(v / 1e8).toLocaleString() + '억' : (v / 1e8).toFixed(1) + '억', fs = w < 600 ? 13 : 14;
    
    el.innerHTML = PAT + D.map((d, i) => { const x = i * cw + cw / 2; return `<rect x="${x - bw / 2}" y="${Y(d.r)}" width="${bw}" height="${46 + H - Y(d.r)}" ${d.e ? 'fill="url(#hp)" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 3"' : 'fill="var(--ink)"'}/>${d.e ? `<path d="M${x} ${Y(d.lo)}V${Math.max(46, Y(d.hi))}" stroke="var(--buy)" stroke-width="3"/>` : ''}<text x="${x}" y="${(d.e ? Math.min(Y(d.r), Math.max(46, Y(d.hi))) : Y(d.r)) - 7}" text-anchor="middle" font-size="${cw < 44 ? 11 : fs}" fill="var(--ink)">${cw < 36 && i % 2 ? '' : short(d.r)}</text><text x="${x}" y="${H + 66}" text-anchor="middle" font-size="${fs}" fill="var(--sub)">${d.l}</text>`; }).join('')
      + `<path d="${D.slice(0, F.length).map((d, i) => d.m == null ? '' : `${i && D[i - 1].m != null ? 'L' : 'M'}${i * cw + cw / 2} ${M(d.m)}`).join('')}" fill="none" stroke="var(--ink)" stroke-width="2.5"/>` + (G.length ? `<path d="M${(F.length - 1) * cw + cw / 2} ${M(F[F.length - 1].m ?? o.m)}${G.map((d, i) => `L${(F.length + i) * cw + cw / 2} ${M(d.m)}`).join('')}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="4 4"/>` : '')
      + D.map((d, i) => d.m == null ? '' : `<circle cx="${i * cw + cw / 2}" cy="${M(d.m)}" r="4" fill="${d.e ? 'var(--bg)' : 'var(--ink)'}" stroke="var(--ink)" stroke-width="2"/>${cw < 60 && a < -1 && i % 2 || cw < 40 && i % 2 && i < D.length - 1 ? '' : `<text x="${i * cw + cw / 2}" y="${M(d.m) - 10}" text-anchor="middle" font-size="${fs}" fill="var(--ink)">${pc(d.m)}</text>`}`).join('') + T(0, 14, Q ? '분기 매출 (달러)' : '매출 (4분기 합계, 달러)', 'style="fill:var(--sub)"') + T(0, H + 194, (Q ? '분기 ' : '4분기 합계 ') + (o.use === 'oi_a' ? '영업이익률' : '순이익률'), 'style="fill:var(--sub)"');
  }
  function lineChart(el, w, S, fmt, H) { // S: [[라벨, 값]]
    const V = S.map(s => s[1]).filter(v => v != null), srt = [...V].sort((a, b) => a - b), cap = srt[Math.floor(srt.length * .97)] * 1.25, hi = Math.min(Math.max(...V), Math.max(cap, V[V.length - 1] * 1.05)), lo = Math.min(...V), pad = (hi - lo) * .08 || 1, R = 90, X = i => i / (S.length - 1) * (w - R), Y = v => 14 + (hi + pad - Math.min(hi, v)) / (hi - lo + 2 * pad) * (H - 40);
    let d = '', up = 0; S.forEach((s, i) => { if (s[1] == null) { up = 0; return; } d += `${up ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(s[1]).toFixed(1)}`; up = 1; });
    const li = S.length - 1, lv = S[li][1], yrs = []; S.forEach((s, i) => { if (i ? S[i - 1][0].slice(0, 4) !== s[0].slice(0, 4) : s[0].slice(5) === '01') yrs.push([i, s[0].slice(0, 4)]); }); const st = Math.ceil(yrs.length / (w < 600 ? 4 : 8)); 
    const ny = lv != null ? Y(lv) + 5 : 0;
    el.innerHTML = `<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="2.4" stroke-linejoin="round"/>` + (lv != null ? `<circle cx="${X(li)}" cy="${Y(lv)}" r="6.5" fill="var(--buy)"/>` + T(X(li) + 12, ny, fmt(lv), 'font-weight="800" style="fill:var(--buyT)"') : '') + (Math.max(...V) > hi ? T(0, 12, '위쪽은 잘라 그림 (가장 높을 때 ' + fmt(Math.max(...V)) + ')', 'style="fill:var(--sub)"') : '') + yrs.filter((_, i) => i % st === 0).map(([i, y]) => T(X(i), H - 6, y, 'text-anchor="' + (X(i) < 20 ? 'start' : 'middle') + '" style="fill:var(--sub)"')).join('');
  }
  const ST = { pass: '통과', care: '주의', fail: '탈락', na: '모름' }, bands = {};
  const NM = { pe: 'PER', pb: 'PBR', ps: 'PSR' }, WHAT = { pe: '주가가 지난 4분기 순이익의 몇 배인가', pb: '주가가 지난 분기 말 자기자본의 몇 배인가', ps: '주가가 지난 4분기 매출의 몇 배인가' };

  // ── 찾기와 길잡이
  const inp = $('#find'), hits = $('#hits'); let sel = 0;
  const search = () => { const q = inp.value.trim().toLowerCase(), L = q ? IX.rows.map(r => { const a = [r.t, r.n, r.e || '', r.w || ''].map(x => x.toLowerCase()); return [a[0] === q ? 0 : a[0].startsWith(q) || a[1].startsWith(q) ? 1 : a[1].includes(q) || a[2].includes(q) ? 2 : a[3].includes(q) ? 3 : 9, r]; }).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, 12).map(x => x[1]) : []; sel = Math.min(sel, Math.max(0, L.length - 1)); hits.innerHTML = L.map((r, i) => `<button role="option" aria-selected="${i === sel}" data-t="${esc(r.t)}"><span><b>${esc(r.n)}</b> <small>${esc(r.t)} ${esc(r.w || '')}</small></span><span class="tag ${r.entry || 'none'}">${KO[r.entry || 'none']}</span></button>`).join('') || (q ? `<p style="padding:12px 14px" class="s">찾는 회사가 없습니다. 지금은 미국 상장사 ${IX.rows.length}곳을 봅니다.</p>` : ''); inp.setAttribute('aria-expanded', !!L.length); };
  const pick = t => { hits.innerHTML = ''; inp.value = ''; inp.blur(); location.hash = t.toLowerCase(); };
  inp.oninput = () => { sel = 0; if (IX) search(); };
  inp.onkeydown = e => { const B = $$('button', hits); if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(0, Math.min(B.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1))); search(); $('[aria-selected=true]', hits)?.scrollIntoView({ block: 'nearest' }); } else if (e.key === 'Enter' && B[sel]) pick(B[sel].dataset.t); else if (e.key === 'Escape') hits.innerHTML = ''; };
  hits.onclick = e => { const b = e.target.closest('button'); if (b) pick(b.dataset.t); }; document.addEventListener('pointerdown', e => { if (!e.target.closest('.find')) hits.innerHTML = ''; });
  const key = () => decodeURIComponent(location.hash.replace(/^#\/?/, '')).toUpperCase().replace('.', '-');
  const route = () => { clear(); lw?.stop(); lw = null; const k = key(), v = !k || k === 'ALL' ? 'rank' : k === 'MAP' ? 'map' : k === 'TRUST' ? 'trust' : 'co'; document.body.dataset.v = v; $$('nav a').forEach(a => a.toggleAttribute('aria-current', a.dataset.v === v)); $('#foot').textContent = v === 'rank' ? `${ymd(IX.price_d)} 종가. 점 하나가 회사 하나. 속이 빈 점은 살 값 아래지만 확인할 것이 남은 회사. 살 값은 해마다 9%를 기대할 수 있는 가장 높은 값. 점수가 높다고 더 오르는 것은 아닙니다.` : `주가 ${ymd(IX.price_d)} 종가. 추정은 틀릴 수 있고 투자 결정과 책임은 본인에게 있습니다.`; ({ rank, map, trust, co: () => company(k) })[v](); };
  addEventListener('hashchange', route); wide.addEventListener('change', () => { if (document.body.dataset.v === 'rank') draw(); }); slim.addEventListener('change', () => IX && route()); document.fonts?.ready.then(() => { pack = null; if (IX && document.body.dataset.v === 'rank') draw(); });
  addEventListener('keydown', e => { if (e.target.closest('input') || document.body.dataset.v !== 'co') return; const a = $$('.pn > *')[e.key === 'ArrowLeft' ? 0 : e.key === 'ArrowRight' ? 1 : 9]; if (a?.href) location.hash = a.hash; });
  addEventListener('claude:export', e => { if ($('#tb')) e.detail.setRows('#tb', list().map(r => ({ 순위: r.rb ?? '', 회사: r.n, 티커: r.t, 판정: KO[r.entry || 'none'], '살 점수': r.sb ?? '', '팔 점수': r.ss ?? '', 기대수익률: r.er == null ? '' : pc(r.er, 1), '지금 값': r.price || '', '살 값': r.buy_px || '' }))); });
  fetch('index.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => { IX = j; foot(); route(); }).catch(() => { main.innerHTML = '<div class="pane solo"><div><h1>자료를 불러오지 못했습니다</h1><p class="lead">잠시 뒤 새로 고쳐 주세요.</p></div></div>'; });
}
