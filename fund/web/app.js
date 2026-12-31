'use strict';
{
  const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pc = (x, n = 0) => x == null ? '없음' : (x * 100).toFixed(n) + '%', sg = (x, n = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x * 100).toFixed(n) + '%';
  const px = x => x == null ? '없음' : x >= 100 ? Math.round(x).toLocaleString() + '달러' : x.toFixed(1) + '달러';
  const usd = x => Math.abs(x) >= 1e12 ? (x / 1e12).toFixed(2) + '조 달러' : Math.abs(x) < 1e8 ? Math.round(x / 1e4).toLocaleString() + '만 달러' : Math.round(x / 1e8).toLocaleString() + '억 달러';
  const KO = { buy: '사세요', wait: '기다리세요', avoid: '비쌉니다', moat: '더 확인하세요', none: '판정 보류' }, HO = { hold: '그대로 두세요', trim: '일부 줄이세요', sell: '파세요' };
  const ymd = d => { const [y, m, n] = d.split('-').map(Number); return `${y}년 ${m}월 ${n}일`; }, ym = d => { const [y, m] = d.split('-').map(Number); return `${y}년 ${m}월`; };
  let IX, obs = []; const packs = {}, main = $('#main'), wide = matchMedia('(min-width:1000px)'), slim = matchMedia('(max-width:760px)');
  // 지금 시세(표시만). 판정과 점수는 종가로 낸 그대로다
  const LQ = window.LiveQuote; let Q = {}, lw = null;
  const now = r => { const q = Q[r.t]; return q && q.open && r.price && Math.abs(q.p / r.price - 1) < .5 ? q : null; };
  const quotes = (syms, f, s) => { lw?.stop(); lw = LQ ? LQ.watch(syms, q => { Object.assign(Q, q); f(); }, s) : null; };
  const KEEP = '다른 조건이 그대로일 때 판정이 바뀌는 수치입니다. ';
  const foot = () => { const L = Object.values(Q).filter(q => q.open), t = Math.max(0, ...L.map(q => q.at)); $('#foot').textContent = `${$('.w2') ? KEEP : ''}${t ? `주가 ${LQ.clock(t)} 시세, 판정은 ` : '주가 '}${ymd(IX.price_d)} 종가. SEC 공시와 어닝콜만 씁니다.`; if ($('#hpt')) $('#hpt').textContent = t ? ` · 주가 ${LQ.clock(t)} 시세` : ''; };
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
  // 글자를 키운 기기나 낮은 창에서 글이 칸보다 크면, 눌러 담지 않고 칸을 키워 아래로 밀어 읽게 한다(석스님 12/24 "선이랑 글자가 겹치잖아")
  function roomy(root) {
    const box = root.closest('.comp') || $('.trust', root); if (!box) return; let k = '';
    const over = e => e.scrollHeight > e.clientHeight + 1, fit = () => { const n = innerWidth + 'x' + main.clientHeight; if (n === k) return; k = n; box.classList.remove('tall'); if (innerWidth < 1000) return;
      const B = $('.nw', box) ? [$('.body', box)] : $('.qs', box) ? [$('.body', box), ...$$('.mo,.mo li', box)] : box.matches('.trust') ? $$('.rtop,.col,.col>ul,.col li', box) : []; if ([...B].some(over)) box.classList.add('tall'); };
    watch(main, fit); fit(); document.fonts?.ready.then(() => { if (box.isConnected) { k = ''; fit(); } });
  }
  // "4%입니다"가 % 뒤에서 줄이 갈라지지 않게 보이지 않는 이음표를 넣는다
  const glue = root => { const w = document.createTreeWalker(root, 4); for (let n; n = w.nextNode();) if (/[%)][가-힣]/.test(n.data) && !n.parentElement.closest('svg')) n.data = n.data.replace(/([%)])(?=[가-힣])/g, '$1\u2060'); };
  const settle = root => { glue(root); cols(root); $$('ul.pl,ol.pl', root).forEach(paged); roomy(root); };

  // 점수 탭: 결론, 다섯 가지 이유(좋음·보통·나쁨), 점수 자. 이유의 글은 engine/score.py grades
  const GD = { good: '좋음', mid: '보통', bad: '나쁨', mix: '엇갈림' }, GN = ['지금 주가', '성장', '이익률', '과거와 비교', '문제 있나'];
  const trustRow = (k, t, p) => `<p class="${k}"><b>${t}</b><span>${p}</span></p>`;
  const gauge = (r, side, more = '') => { const b = side === 'buy', v = b ? r.sb : r.ss, S = b ? [['avoid', '비쌉니다', 40], ['wait', '기다리세요', 30], ['buy', '사세요', 30]] : [['hold', '그대로', 40], ['trim', '일부 줄이기', 30], ['sell', '팔기', 30]], on = v < 40 ? 0 : v < 70 ? 1 : 2;
    return `<div class="gz"><h3>${b ? '살 점수' : '팔 점수'} ${v.toFixed(1)}점 <small>100점 만점, ${IX.of}곳 중 ${b ? r.rb : r.rs}위</small></h3><p>${b ? '높을수록 먼저 살 만한 회사입니다.' : '이미 갖고 있을 때 봅니다. 살 점수와 따로 매기며, 높을수록 먼저 팔 회사입니다.'}</p><div class="gb" role="img" aria-label="100점 가운데 ${v.toFixed(1)}점, ${S[on][1]} 구간">${S.map(([k, t, w], i) => `<i class="${k}${i === on ? r.hc && !b ? ' on chk' : ' on' : ''}" style="flex:${w} 0 0">${i === on && r.hc && !b ? '확인 중' : t}</i>`).join('')}<u style="left:${v}%"></u></div>${more ? `<p class="own">${more}</p>` : ''}</div>`; };
  function scoreTab(o, r) {
    const w = o.why, h = o.entry === 'buy' ? '앞으로 벌 돈에 비해 싸고, 두 AI가 모두 탄탄하다고 봤습니다' : w === 'moat' ? (unread(r) ? '가격은 맞지만 아직 어닝콜을 읽지 않았습니다' : '가격은 맞지만 두 AI 모두의 통과를 받지 못했습니다') : w === 'quality' ? (o.er >= IX.BUY ? '가격은 맞지만 확인 항목에서 걸렸습니다' : '가격도 기준에 못 미치고, 확인 항목에서도 걸렸습니다') : w === 'range' ? '가격은 맞지만 추정이 빗나갈 폭이 큽니다' : o.entry === 'wait' ? '조금 비쌉니다. 기대 수익이 기준에 못 미칩니다' : '회사가 앞으로 벌 돈에 비해 주가가 너무 높습니다';
    const own = { hold: `국채 이자(연 ${pc(IX.RF)})보다 많이 벌 것으로 보여, 갖고 있다면 그대로 두라고 합니다.`, trim: `국채 이자(연 ${pc(IX.RF)})만큼도 벌기 어려워 보여, 갖고 있다면 일부 줄이라고 합니다.`, sell: `국채 이자(연 ${pc(IX.RF)})만큼도 벌기 어려운 가격이고, ${o.bad.includes('growth') ? '매출' : '이익률'}이 크게 준 것도 공시로 확인해 갖고 있다면 팔라고 합니다.` }[o.holder];
    // 봉인 시험(SEALED_TEST.md)에서 합격한 것은 '연 5%도 어려운 가격 피하기'이고, 탈락한 것은 '더 오를 종목 고르기'다. '파세요'만 따로 잰 시험은 없다
    const T = IX.rec, W = T.low, big = pc(W.low.big, 1), etc = pc(W.other.big, 1), beat = k => pc(T.entry[k].beat, 1), hist = `회사 ${T.cos}곳의 ${T.since.slice(0, 4)}~${T.until.slice(0, 4)}년 기록에서`;
    const ok = o.holder === 'hold' ? `크게 잃기 쉬운 비싼 가격은 아닙니다. ${hist} 3년 뒤 30% 넘게 잃은 비율은 기대 수익이 연 ${pc(IX.RF)}에 못 미칠 때 ${big}, 그 밖에는 ${etc}였습니다.` : `이만큼 비쌀 때 사면 크게 잃는 경우가 두 배 넘게 많았습니다. ${hist} 3년 뒤 30% 넘게 잃은 비율은 기대 수익이 연 ${pc(IX.RF)}에 못 미칠 때 ${big}, 그 밖에는 ${etc}였습니다.`;
    const no = (o.hchk ? `${o.hchk} ` : '') + { buy: `더 오를 종목이라는 뜻은 아닙니다. '사세요'였던 회사가 3년 뒤 다른 회사들의 중간보다 더 오른 비율은 ${beat('buy')}, 반반이었습니다. 두 AI에게 어닝콜을 읽히는 방법은 이번 달에 시작해 아직 성적이 없습니다.`, wait: `기다리면 더 싸진다는 뜻은 아닙니다. '기다리세요'였던 회사도 절반(${beat('wait')})은 3년 뒤 다른 회사들의 중간보다 더 올랐습니다.`, avoid: `주가가 곧 내린다는 뜻은 아닙니다. '비쌉니다'였던 회사도 절반 가까이(${beat('avoid')})는 3년 뒤 다른 회사들의 중간보다 더 올랐습니다.${o.er_keep >= IX.AVOID ? ` 지금 이익률이 10년 동안 이어지면 기대 수익이 연 ${pc(o.er_keep, 1)}로 올라 '기다리세요'가 됩니다.` : ''}` }[o.entry] + (!o.hchk && o.holder === 'sell' ? " '파세요'만 따로 시험한 적은 없습니다." : '') + (farPx(o) ? ` 가격이 맞는 선(${px(o.buy_px)})은 지금 주가와 너무 멀어 다시 확인하는 중입니다.` : '');
    const use = o.hchk ? '새로 사지 않는 데 쓰세요. 갖고 있다면 확인이 끝날 때까지 이 답만 보고 팔지 마세요.' : o.holder !== 'hold' ? '크게 잃을 위험을 줄이는 데 쓰세요. 언제 내릴지 맞히는 답은 아닙니다.' : { buy: '비싸게 사는 실수를 막는 데 쓰세요. 이 답만 보고 더 오를 종목이라고 믿지는 마세요.', wait: '서둘러 비싸게 사지 않는 데 쓰세요.', avoid: '서둘러 비싸게 사지 않는 데 쓰세요.' }[o.entry];
    return `<h2>${h}</h2><div class="sc"><ul class="w5">${o.gd.map(([g, t, s], i) => `<li><b class="gd ${g}">${GD[g]}</b><div><h3>${GN[i]}</h3><p>${esc(t)}.</p>${s ? `<small>${esc(s)}.</small>` : ''}</div></li>`).join('')}</ul><div class="gs2"><div class="tr"><h3>이 답을 어디까지 믿어도 되나 <small><a href="#/trust">시험 성적</a></small></h3>${trustRow('ok', '확인된 것', ok)}${trustRow('no', '확인 안 된 것', no)}${trustRow('us', '이렇게 쓰세요', use)}</div>${gauge(r, 'buy')}${gauge(r, 'sell', o.hchk ? '규칙으로는 팔 점수가 높지만, 근거를 공시로 확인할 때까지 팔라고 하지 않습니다.' : own)}</div></div>`;
  }

  // ── 순위: 점 하나가 회사 하나인 그림과, 모든 줄이 같은 '가격이 맞는 선'에 맞춰 선 목록
  // 가격과 확인 항목은 맞지만 두 AI가 아직 탄탄하다고 보지 않은 회사. 자료의 판정(entry)은 기다리세요다
  const say = r => r.why === 'moat' ? 'moat' : r.entry, ko = o => KO[say(o)] || KO.none, unread = r => r.why === 'moat' && (r.rk === 'none' || r.rk === 'old');   // unread: 두 AI가 아직 읽지 않았거나 새 분기를 다시 읽어야 하는 회사
  const F = { side: 'buy', v: 'all', set: 'all', p: 0, sel: null };
  const SETS = { ndx100: '나스닥100', top50: '시총 50위' }, SHORT = { ...KO, moat: '더 확인', unread: '읽기 전', sell: '파세요', check: '확인 중', trim: '일부 줄이세요', hold: '그대로' };   // check: 규칙은 파세요지만 근거를 공시로 다시 확인하는 회사(hc)
  const WHY = { growth: '매출이 줄고 있음', peak: '이익률이 평소보다 높음', margin: '이익률이 떨어지는 중', cash: '현금이 덜 들어옴', fcf: '남는 현금이 없음', oneoff: '이익이 평소와 다름', short: '흑자 기간이 짧음', late: '새 실적이 늦어짐' };
  const inSet = r => F.set === 'all' || IX.sets[F.set].includes(r.t), sell = () => F.side === 'sell', ans = r => sell() ? (r.hc ? 'check' : r.holder) : unread(r) ? 'unread' : say(r), val = r => sell() ? r.ss : r.sb, kx = r => r.price / r.buy_px;
  const scored = () => IX.rows.filter(r => r.sb != null && inSet(r)).sort((a, b) => F.side === 'cheap' ? kx(a) - kx(b) : val(b) - val(a) || (sell() ? a.er - b.er : b.er - a.er)), held = () => IX.rows.filter(r => r.sb == null && inSet(r)).sort((a, b) => a.n.localeCompare(b.n, 'ko'));
  const list = () => F.v === 'none' ? held() : scored().filter(r => F.v === 'all' || ans(r) === F.v);
  const d$ = v => '$' + (v >= 100 ? Math.round(v).toLocaleString() : v.toFixed(1)), p1 = v => v >= 10 ? Math.round(v) : Math.max(.1, v).toFixed(1), open = r => r.why && r.why !== 'price' && kx(r) <= 1;
  const gap = r => { const x = kx(r); return sell() ? r.hc || (r.holder === 'sell' && WHY[r.ckf]) || `기대수익 연 ${pc(r.er, 1)}` : r.why === 'moat' ? r.rd1 : r.why === 'quality' ? WHY[r.ckf] || '확인할 것이 남음' : r.why === 'range' ? '빗나갈 폭이 큼' : r.turn ? '종가로 다시 정함' : farPx(r) ? '가격 다시 확인 중' : x <= 1 ? `${p1((1 - x) * 100)}% 쌈` : `${p1((1 - 1 / x) * 100)}% 더 내리면`; };
  const lv = r => { const q = now(r); return q && r.buy_px ? { ...r, price: q.p, turn: (r.why === 'price' || r.why === 'moat' || r.entry === 'buy') && (q.p <= r.buy_px) !== (r.price <= r.buy_px) } : r; };
  const tone = a => a === 'hold' || a === 'moat' || a === 'unread' || a === 'check' ? 'wait' : a === 'sell' ? 'avoid' : a;
  const TAB0 = { unread: '읽기 전', moat: '통과 못 함' };   // 목록 위 갈래의 이름
  let nRow = 0, pack = null;
  function rank() {
    document.title = '펀더멘털 저울'; const S = IX.sets && Object.keys(SETS).filter(k => IX.sets[k]?.length);
    main.innerHTML = `<div class="rk"><div class="rtop"><div><h1 id="h"></h1><p id="hp"></p></div><div class="sg"><div id="side"><button data-k="buy">살 점수<s> 순</s></button><button data-k="cheap">싼 순</button><button data-k="sell">팔 점수<s> 순</s></button></div>${S?.length ? `<div id="set" class="seg"><button data-k="all">S&amp;P500</button>${S.map(k => `<button data-k="${k}">${k === 'top50' ? '시총 50<s>위</s>' : '나스닥<s>100</s>'}</button>`).join('')}</div>` : ''}</div></div>
      <svg id="swm" role="img" aria-label="점 하나가 회사 하나. 검은 선보다 싸면 가격이 맞고, 왼쪽일수록 싸고 오른쪽일수록 비쌉니다"></svg>
      <div class="rm"><section class="rl0"><div class="rtab" id="vf"></div><div id="rows"></div></section><aside id="sd"></aside></div></div>`;
    $('.sg').onclick = e => { const b = e.target.closest('button'); if (!b) return; F[b.parentNode.id] = b.dataset.k; if (b.parentNode.id === 'side') F.v = 'all'; F.p = 0; F.sel = null; draw(); };
    $('#vf').onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.k) { F.v = b.dataset.k; F.p = 0; } else F.p += +b.dataset.p; F.sel = null; draw(); };
    $('#rows').onclick = e => { const b = e.target.closest('.row'); if (!b) return; const r = IX.rows.find(x => x.t === b.dataset.t); if (!wide.matches || F.sel === r.t) { location.hash = r.t.toLowerCase(); return; } F.sel = r.t; draw(); };
    $('#swm').onclick = e => { const t = e.target.dataset?.t; if (!t) return; const r = IX.rows.find(x => x.t === t); F.sel = t; if (F.v !== 'all' && ans(r) !== F.v) F.v = 'all'; F.p = Math.floor(list().indexOf(r) / nRow); draw(); };
    let k = ''; const fit = () => { const a = $('#rows'), n = a.clientWidth + 'x' + a.clientHeight; if (n !== k) { k = n; draw(); } }; watch($('#rows'), fit); fit();
    // 장중에는 보이는 줄의 가격 자와 거리, 옆 카드만 지금 값으로 바꾼다. 순위와 답은 종가 그대로
    quotes(() => $$('#rows .row').map(e => e.dataset.t), () => { $$('#rows .row').forEach(e => { const r = IX.rows.find(x => x.t === e.dataset.t); if (r.sb == null || !now(r)) return; const h = lane(lv(r)); if (e.dataset.l !== h) { e.dataset.l = h; $('.ln', e).outerHTML = h; $('.vd', e).innerHTML = `<b>${SHORT[ans(r)]}</b>${gap(lv(r))}`; } }); side(IX.rows.find(r => r.t === F.sel)); foot(); }, 5);
  }
  // 가격이 맞는 선에 견준 지금 값을 로그 눈금에 놓고, 점이 겹치지 않게 위아래로 쌓는다
  const A0 = Math.log(.3), A1 = Math.log(5.6), ax = x => (Math.max(A0, Math.min(A1, Math.log(x))) - A0) / (A1 - A0);
  const FAME = ['TSLA', 'NVDA', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NFLX', 'COST', 'JPM', 'WMT', 'LLY', 'V', 'ADBE', 'KO'];
  function swarm(L) {
    const el = $('#swm'), W = el.clientWidth, H = el.clientHeight, ph = W < 700, pad = 8, top = ph ? 26 : 44, bot = 24, cy = (top + H - bot) / 2, one = pad + ax(1) * (W - 2 * pad), gp = ph ? 7 : 10, X = x => x <= 1 ? pad + ax(x) / ax(1) * (one - gp - pad) : one + gp + (ax(x) - ax(1)) / (1 - ax(1)) * (W - pad - one - gp) /* 가격 선 양옆 gp만큼 비워 점이 선을 덮지 않게 */, key = [W, H, F.set, L.length].join(); el.setAttribute('viewBox', `0 0 ${W} ${H}`);
    if (pack?.key !== key) {
      const S = [...L].sort((a, b) => (!ph && FAME.includes(a.t)) - (!ph && FAME.includes(b.t)) || kx(a) - kx(b)); let R = ph ? 4.2 : 8, P;   // 이름을 적는 회사는 맨 나중에 더미의 꼭대기에 놓아, 이름에서 내린 선이 다른 점을 지나지 않게 한다
      for (; ; R -= .3) {
        P = []; let out = 0; const d = 2 * R + 1.4;
        for (const r of S) { const x = X(kx(r)), near = P.filter(o => Math.abs(o.x - x) < d), c = [0]; near.forEach(o => { const h = Math.sqrt(d * d - (o.x - x) ** 2); c.push(o.y + h, o.y - h); }); const M = (H - bot - top) / 2 - R; let y = !ph && FAME.includes(r.t) ? Math.min(...c) : c.sort((a, b) => Math.abs(a) - Math.abs(b)).find(y => near.every(o => (o.x - x) ** 2 + (o.y - y) ** 2 >= d * d - .01)); if (Math.abs(y) > M) { out++; y = Math.sign(y) * M; } P.push({ r, x, y }); }
        if (out <= (ph ? S.length * .02 : 0) || R < (ph ? 1.4 : 2.6)) break;
      }
      pack = { key, R, P };
    }
    const { R, P } = pack, x1 = one, txt = (x, t, c = '', a = 'middle') => `<text x="${x}" y="${H - 5}" text-anchor="${a}" class="${c}">${t}</text>`; let lb = ''; const used = [[], []];
    if (!ph) [F.sel, ...FAME.filter(t => t !== F.sel)].map(t => P.find(o => o.r.t === t)).filter(Boolean).slice(0, 13).forEach(o => {
      const w = o.r.n.length * 13 + 14, me = o.r.t === F.sel, x = Math.max(w / 2, Math.min(W - w / 2, o.x));
      for (let j = 0; j < 2; j++) { if (!me && Math.abs(o.x - x1) < 14 || used[j].some(([a, b]) => x - w / 2 < b && x + w / 2 > a) || (j ? used[0].some(q => q[2] > x - w / 2 && q[2] < x + w / 2) : used[1].some(([a, b]) => o.x > a && o.x < b))) continue; used[j].push([x - w / 2, x + w / 2, o.x]); const y = 13 + j * 17; lb += `<path d="M${o.x} ${y + 4}V${cy + o.y - R - 1}" stroke="var(--sub)" opacity=".45"/><text x="${x}" y="${y}" text-anchor="middle" class="${me ? 'big' : ''}">${esc(o.r.n)}</text>`; break; }
    });
    el.innerHTML = `<path d="M${x1} ${ph ? 20 : 36}V${H - (ph ? 28 : 23)}" stroke="var(--ink)" stroke-width="2"/>` + lb + P.map(o => { const me = o.r.t === F.sel, h = !sell() && open(o.r), c = `var(--${tone(ans(o.r))})`; return `<circle data-t="${esc(o.r.t)}" class="${F.v === 'all' || ans(o.r) === F.v || me ? '' : 'off'}" cx="${o.x.toFixed(1)}" cy="${(cy + o.y).toFixed(1)}" r="${h ? R - 1.2 : R}" fill="${h ? 'var(--bg)' : c}" stroke="${me ? 'var(--ink)' : h ? c : 'none'}" stroke-width="${me ? 3 : 2.4}"><title>${esc(o.r.n)}</title></circle>`; }).join('')
      + txt(pad, ph ? '쌈' : '← 가격이 맞음', '', 'start') + txt(X(.5), '절반') + txt(x1, LN, 'big') + txt(X(2), '2배') + txt(X(3), '3배') + txt(W - pad, ph ? '비쌈' : '5배 넘게 비쌈 →', '', 'end');
  }
  const B0 = Math.log(.3), B1 = Math.log(2.6), bx = x => (Math.max(B0, Math.min(B1, Math.log(x))) - B0) / (B1 - B0) * 53 + 19, ONE = bx(1);
  const lane = r => { const x = bx(kx(r)), lo = x <= ONE; return `<span class="ln" style="--one:${ONE}%"><u style="left:${Math.min(x, ONE)}%;width:${Math.abs(x - ONE)}%"></u><i class="${!sell() && open(r) ? 'h' : ''}" style="left:${x}%"></i><em style="${lo ? `right:calc(${100 - x}% + 14px)` : `left:calc(${x}% + 14px)`}">${d$(r.price)}</em><em class="b" style="${lo ? `left:calc(${ONE}% + 10px)` : `right:calc(${100 - ONE}% + 10px)`}">${farPx(r) ? '확인 중' : d$(r.buy_px)}</em></span>`; };
  function draw() {
    const box = $('#rows'); if (!box) return; const A = scored(), N = held(), cnt = v => A.filter(r => ans(r) === v).length, h = box.clientHeight; const rh = F.v === 'none' && innerWidth < 761 ? 60 : 48, flow = innerWidth < 1000; nRow = flow ? innerWidth < 761 ? 10 : Math.max(8, Math.floor(h / (rh + 4))) : Math.max(3, Math.floor(h / rh)); box.style.setProperty('--h', (flow ? rh + 4 : Math.min(rh + 10, Math.floor(h / nRow))) + 'px');
    const L = list(), P = Math.max(1, Math.ceil(L.length / nRow)); F.p = Math.max(0, Math.min(F.p, P - 1)); const pg = L.slice(F.p * nRow, F.p * nRow + nRow); if (!pg.some(r => r.t === F.sel)) F.sel = pg[0]?.t;
    $$('.sg button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === F[b.parentNode.id]));
    $('#h').innerHTML = sell() ? `줄이거나 팔 가격은 <em class="dn">${cnt('sell') + cnt('trim')}곳</em>` : cnt('buy') ? `지금 사도 되는 회사는 <em>${cnt('buy')}곳</em>` : `지금 사세요 <em>0곳</em>${cnt('unread') ? `, 아직 읽지 않음 <em class="mo">${cnt('unread')}곳</em>` : ''}`; $('#hp').textContent = !sell() && !cnt('buy') && cnt('moat') + cnt('unread') ? `가격이 맞는 ${cnt('moat') + cnt('unread')}곳 가운데 ${cnt('moat')}곳은 어닝콜을 읽었지만 두 AI 모두의 통과를 받지 못했습니다` : `${F.set === 'all' ? 'S&P 500' : SETS[F.set]}에서 가치를 평가할 수 있는 ${A.length}곳 가운데${!sell() && cnt('unread') ? `. 가격이 맞는 ${cnt('unread')}곳은 아직 어닝콜을 읽기 전입니다` : ''}`; $('#hp').insertAdjacentHTML('beforeend', '<span id="hpt"></span>'); foot();
    $('#vf').innerHTML = [['all', '모두', A.length], ...(sell() ? ['sell', 'check', 'trim', 'hold'] : ['buy', 'unread', 'moat', 'wait', 'avoid']).filter(v => v !== 'unread' && v !== 'check' && v !== 'sell' || cnt(v)).map(v => [v, TAB0[v] || SHORT[v], cnt(v), tone(v)]), ['none', '보류', N.length, 'none']].map(([v, t, z, d]) => `<button data-k="${v}" aria-pressed="${F.v === v}">${d ? `<i style="--d:var(--${d})"></i>` : ''}${t}<small>${z}</small></button>`).join('') + `<div class="rpg"><button data-p="-1" ${F.p ? '' : 'disabled'} aria-label="이전 쪽">‹</button><span>${F.p + 1} / ${P}</span><button data-p="1" ${F.p < P - 1 ? '' : 'disabled'} aria-label="다음 쪽">›</button></div>`;
    box.innerHTML = pg.map(r => r.sb == null ? `<button class="row no" data-t="${esc(r.t)}" aria-current="${r.t === F.sel}"><span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)}</small></span><span class="vd">${esc(r.r || '')}</span></button>` : `<button class="row ${tone(ans(r))}" data-t="${esc(r.t)}" aria-current="${r.t === F.sel}"><span class="n1">${F.side === 'cheap' ? 1 + A.indexOf(r) : 1 + A.filter(x => val(x) > val(r)).length}</span><span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)}${r.w ? `<s> · ${esc(r.w)}</s>` : ''}</small></span>${lane(lv(r))}<span class="vd"><b>${SHORT[ans(r)]}${r.est ? ' <s class="gs">추정</s>' : ''}</b>${gap(lv(r))}</span><span class="pt">${val(r).toFixed(0)}</span></button>`).join('') || '<p class="none0">여기에 해당하는 회사가 없습니다.</p>';
    swarm(A); side(IX.rows.find(r => r.t === F.sel)); lw?.now();
  }
  function side(r) {
    if (r) r = lv(r);
    const el = $('#sd'); if (!r || !wide.matches) { el.innerHTML = ''; return; } const go = t => `<a class="rgo" href="#${r.t.toLowerCase()}">${t}</a>`; el.className = r.sb == null ? '' : tone(ans(r));
    if (r.sb == null) { el.innerHTML = `<p class="co">${esc(r.n)} ${esc(r.t)}</p><h2>판정 보류</h2><p class="hr0">${esc(r.r || '')}. ${esc(r.h?.need || '새 자료가 들어오면 다시 계산합니다.')}</p>${go(r.st === 'unsupported' ? '무엇이 확인되면 답이 나오나' : '보류한 이유와 공시된 숫자 보기')}`; return; }
    const v = ans(r), x = Math.max(3, Math.min(97, 50 + 50 * Math.log(kx(r)) / Math.log(3.2)));
    el.innerHTML = `<div class="a"><div><p class="co">${esc(r.n)} ${esc(r.t)}</p><h2>${SHORT[v]}${r.est ? '<small class="gs">추정</small>' : ''}</h2><p class="ry">${sell() || r.why && r.why !== 'price' ? gap(r) : r.turn ? '답은 오늘 종가로 다시 정합니다' : farPx(r) ? FAR : kx(r) <= 1 ? line(r) + '보다 ' + gap(r) : gap(r) + ' ' + line(r)}</p></div><p class="scr"><b>${val(r).toFixed(0)}</b>${sell() ? '팔' : '살'} 점수 ${sell() ? r.rs : r.rb}위</p></div><div class="g"><u></u><s></s><i style="left:${x}%"></i><em class="n" style="left:${Math.max(14, Math.min(86, x))}%">지금 ${d$(r.price)}</em><em class="p">${farPx(r) ? '확인 중' : `${line(r)} ${d$(r.buy_px)}`}</em></div>
      <ul>${r.gd.map((g, i) => `<li><b>${GN[i]}</b><em class="gd ${g}">${GD[g]}</em><p>${esc(r.tx[i]).replace(/\([^()]*\)|, \d개는 자료 없음/g, '<s>$&</s>')}</p></li>`).join('')}</ul>${go(esc(r.n) + ' 자세히 보기')}`; fitSide(); requestAnimationFrame(fitSide);   // 목록이 다시 그려진 뒤의 높이로 한 번 더 맞춘다
  }
  // 옆 칸의 점수 줄은 단추 위에서 끝나야 한다. 모자라면 괄호 설명, 시작 점수, 설명, 가격 자 순서로 뺀다
  function fitSide() {
    const u = $('#sd ul'); if (!u) return; const free = () => u.clientHeight - [...u.children].reduce((s, e) => s + (e.offsetHeight ? e.offsetHeight + gap : 0), 8 - gap); let gap = 6;
    for (const c of ['', 'f1', 'f1 f2', 'f1 f2 f3', 'f1 f2 f3 f4', 'f1 f2 f3 f4 f5']) { u.className = c; gap = c.length > 8 ? 4 : c === 'f1 f2' ? 3 : 6; if (free() >= 0) break; }
  }
  document.fonts?.ready.then(fitSide);

  // ── 한눈에
  let mset = 'ndx100';
  const mrows = () => IX.rows.filter(r => r.entry && r.sb != null && (mset === 'all' || IX.sets[mset].includes(r.t)));
  function map() {
    const S = IX.sets && Object.keys(SETS).filter(k => IX.sets[k]?.length); if (!S?.includes(mset)) mset = 'all';
    const J = mrows(), n = k => J.filter(r => r.entry === k).length; document.title = '한눈에 · 펀더멘털 저울';
    main.innerHTML = `<div class="pane solo"><div class="rtop"><div><h1>${(b => { const c = b.filter(r => r.why === 'moat').length; return c ? `가격이 맞는 ${b.length}곳 가운데 ${c}곳은 어닝콜 확인만 남았습니다` : `가격이 맞는 회사는 ${b.length}곳입니다`; })(J.filter(r => r.er >= IX.BUY))}</h1><p class="lead">${mset === 'all' ? 'S&amp;P500' : SETS[mset]} ${J.length}곳입니다. 점 하나가 회사 하나이며, 오른쪽일수록 지금 주가에 샀을 때 기대할 수 있는 수익이 큽니다. 이 그림은 가격만 봅니다.</p></div>${S?.length ? `<div class="seg" id="ms">${['all', ...S].map(k => `<button data-k="${k}" aria-pressed="${k === mset}">${SETS[k] || 'S&amp;P500'}</button>`).join('')}</div>` : ''}</div><div class="fit"><svg id="field" role="img" aria-label="회사별 기대수익률 분포"></svg></div></div>`;
    if ($('#ms')) $('#ms').onclick = e => { const b = e.target.closest('button'); if (b) { mset = b.dataset.k; route(); } }; fig($('#field'), field);
  }
  function field(el, w, h) {
    const J = mrows().sort((a, b) => a.er - b.er), x0 = .03, x1 = .165; let r = w < 600 ? 13 : 28, P, top, gap, X;
    for (; r > 2; r -= r > 6 ? .5 : .25) { gap = r * 2 + (r < 9 ? 1.5 : 3); X = v => r + 2 + (Math.min(x1, Math.max(x0, v)) - x0) / (x1 - x0) * (w - 2 * r - 4); const c = []; P = J.map(d => { const x = X(d.er); let k = 0; while (c.some(q => q[1] === k && Math.abs(q[0] - x) < gap)) k++; c.push([x, k]); return [d, x, k]; }); top = Math.max(...P.map(p => p[2])); if ((top + 1) * gap + 80 <= h) break; }
    const B = h - 46, z = (a, b, c) => `<rect x="${a}" y="26" width="${b - a}" height="${B - 26}" fill="${c}" opacity=".09"/>`, A = X(IX.AVOID), Y = X(IX.BUY), s = w < 600;
    el.innerHTML = z(0, A, 'var(--avoid)') + z(A, Y, 'var(--wait)') + z(Y, w, 'var(--buy)') + T(2, 18, '비쌉니다', 'font-weight="700" style="fill:var(--avoidT)"') + T((A + Y) / 2, 18, '기다리세요', 'font-weight="700" text-anchor="middle" style="fill:var(--waitT)"') + T(w - 2, 18, '가격이 맞음', 'font-weight="700" text-anchor="end" style="fill:var(--buyT)"')
      + P.map(([d, x, k]) => `<a href="#${d.t.toLowerCase()}" class="dot" aria-label="${esc(d.n)} 연 ${pc(d.er)} ${KO[say(d)]}"><title>${esc(d.n)} · 연 ${pc(d.er)} · ${KO[say(d)]}</title><circle cx="${x}" cy="${B - r - 3 - k * gap}" r="${r}" fill="var(--${d.why === 'moat' ? 'wait' : d.entry})"/>${r > 12 && Math.min(r * .72, r * 2.35 / d.t.length) > 10 ? `<text x="${x}" y="${B - r + 1 - k * gap}" text-anchor="middle" font-size="${Math.max(d.t.length > 4 ? 12 : 13, Math.min(r * .72, r * 2.35 / d.t.length))}" font-weight="700" style="pointer-events:none;${d.t.length > 4 ? "letter-spacing:-.06em;" : ""}fill:${d.why === 'moat' || d.entry === 'wait' ? '#15171a' : '#fff'}">${esc(d.t)}</text>` : ''}</a>`).join('')
      + `<path d="M0 ${B}H${w}" stroke="var(--ink)" stroke-width="1.5"/>` + [.04, IX.AVOID, IX.BUY, .12, .15].map(v => T(X(v), B + 20, pc(v, v === .065 ? 1 : 0), 'text-anchor="middle"')).join('') + T(w / 2, B + 41, s ? '기대할 수 있는 연 수익률 (추정)' : '지금 주가에 샀을 때 기대할 수 있는 연 수익률 (추정, 양 끝 값은 한데 묶음)', 'text-anchor="middle" style="fill:var(--sub)"');
  }

  // ── 얼마나 믿을까: 성적, 판정 기준, 직접 확인할 것을 한 화면에
  function trust() {
    document.title = '얼마나 믿을까 · 펀더멘털 저울'; const R = IX.rec, E = R.entry, f3 = R.forecast.find(f => f.h === 3), p1 = v => pc(v, v * 100 % 1 ? 1 : 0);
    const row = k => { const p = E[k].beat; return `<li class="${k}"><span class="tag">${KO[k]}</span><div class="half"><u style="left:${p * 100}%"></u></div><b>${pc(p, 1)}</b><small>30% 넘게 손실 난 비율 ${pc(E[k].big, 1)}</small></li>`; };
    // 옛 기준과 두 AI의 답에 같은 돈을 넣었을 때를 나란히. 추천이 적어 놓친 수익도 여기서 드러난다
    const race = () => { const K = IX.tk; if (!K) return ''; const W = [['old', '가격만 본 옛 기준'], ['me', '클로드가 통과시킨 곳'], ['as_', '아스트라가 통과시킨 곳'], ['both', '둘 다 통과, 지금 기준']], m = w => K.sum ? K.sum[w].n ? sg(K.sum[w].mean, 1) : '현금' : '';
      const A = K.acct, V = w => A?.vs?.[w], set = `한 회사에 최대 ${pc(K.rule.cap)}, 거래 비용은 사고판 금액의 ${(K.rule.fee * 100).toFixed(2)}%로 정했습니다. 근거가 있는 값이 아니라 미리 정한 가정입니다.${A && !A.sofr ? ' 현금 이자는 아직 넣지 못했습니다.' : ''}${K.held ? ` 주식 수를 확인하고 있는 ${K.held}곳은 채점에서 뺍니다.` : ''}`;
      if (A) return `<h3>기준마다 계좌를 만들어 채점합니다</h3><table class="race"><thead><tr><th>${ymd(A.at).slice(6)}까지</th><td>회사</td><td>수익</td><td>고른 몫</td></tr></thead><tbody>${W.map(([w, n]) => `<tr><th>${n}</th><td>${K.n[w]}곳</td><td>${sg(A.net[w], 1)}</td><td>${V(w) ? sg(V(w).pick - V(w).same, 1) : ''}</td></tr>`).join('')}</tbody></table><p class="rn">수익은 비용을 뺀 것이고, 고른 몫은 같은 돈을 옛 기준 회사 전체에 나눠 넣었을 때와의 차이입니다.${V('both')?.one ? ' 지금 기준은 아직 한 회사의 결과입니다.' : V('both')?.rank != null ? ` 지금 기준은 이달 무작위로 고른 결과의 ${pc(V('both').rank)}보다 낫습니다.` : ''} ${set}</p>`;
      return `<h3>어느 기준이 나은지 앞으로 채점합니다</h3><table class="race"><tbody>${W.map(([w, n]) => `<tr><th>${n}</th><td>${K.n[w]}곳</td>${K.sum ? `<td>${m(w)}</td>` : ''}</tr>`).join('')}</tbody></table><p class="rn">${K.sum && K.missed != null ? `지금 기준은 옛 기준보다 ${Math.abs(K.missed * 100).toFixed(1)}%포인트 ${K.missed > 0 ? '덜 벌었습니다' : '덜 잃었습니다'}. ` : ''}${ymd(K.since).slice(6)}부터 회사마다 성적을 재고, 2027년 1월 4일부터는 기준마다 계좌를 만들어 견줍니다. ${set}</p>`; };
    const it = (a, b) => `<li><span><b>${a}</b>${b}</span></li>`;
    main.innerHTML = `<div class="pane solo trust"><div class="rtop"><div><h1>'사세요'는 오를 종목이라는 뜻이 아닙니다</h1><p class="lead">과거에 '사세요'였던 회사가 3년 뒤 다른 회사들의 중간값보다 더 오른 비율은 ${pc(E.buy.beat, 1)}로 반반이었습니다. 가격만 보던 때의 성적입니다. 두 AI가 어닝콜까지 읽는 지금 기준은 과거로 시험하지 않았고, 더 낫다는 증거도 아직 없습니다.</p></div></div><div class="cols">
      <div class="col" data-l="과거 성적"><h3>3년 뒤 중간값보다 더 오른 비율 <small>가운데 선이 50%</small></h3><ul class="tests">${row('buy')}${row('wait')}${row('avoid')}</ul>${race()}</div>
      <div class="col" data-l="판정 기준"><h3>판정 기준</h3><ul class="list pl one">${it('기대수익', '앞으로 10년 동안 주주에게 남을 현금을 지금 주가와 비교한 연 수익률입니다.')}${it('사세요', `기대수익이 연 ${p1(IX.BUY)} 이상이고 확인 항목을 통과했으며, 클로드와 아스트라가 어닝콜을 따로 읽고 모두 탄탄하다고 본 회사입니다.`)}${it('더 확인하세요', '가격은 맞지만 두 AI 가운데 하나라도 더 확인하자고 했거나 아직 읽지 않았습니다.')}${it('기다리세요', '그 사이이거나 아직 확인할 것이 남았습니다.')}${it('비쌉니다', `기대수익이 연 ${p1(IX.AVOID)}에 못 미칩니다.`)}${it('이미 갖고 있다면', `연 ${p1(IX.RF)} 아래면 일부 줄이고, 실적까지 크게 나빠지면 팝니다.`)}</ul></div>
      <div class="col" data-l="직접 확인할 것"><h3>사기 전에 직접 확인할 것</h3><ul class="list pl one">${it('빚과 현금', '부채, 현금, 주식 보상은 계산에 들어 있지 않습니다.')}${it('차트와 시장 분위기', '실적과 어닝콜만 봅니다. 차트, 수급, 경기는 넣지 않습니다.')}${it('추정이 빗나가는 폭', `3년 성장률 추정은 보통 매년 ${f3.model.toFixed(1)}%포인트쯤 빗나갔습니다.`)}${it('점수', '점수가 높다고 더 오르는 것은 아닙니다.')}${it('과거 성적', '파산하거나 사라진 회사가 빠져 있어, 실제로는 이보다 나쁠 수 있습니다.')}${it('비싼 회사 피하기', `기대수익이 연 ${p1(IX.RF)} 아래였던 회사는 ${pc(R.low.low.big, 1)}가 30% 넘게 손실이 났고, 나머지는 ${pc(R.low.other.big, 1)}였습니다.`)}</ul></div></div></div>`;
    settle(main);
  }

  // ── 회사 화면
  let tab = 'score';
  const TAB = { hold: '보류한 이유', score: '점수', news: '소식', moat: '해자', price: '가격', when: '이렇게 되면', grow: '성장', margin: '이익률', own: '과거 수준', said: '어닝콜', check: '확인' };
  let per = 'y';   // 성장과 이익률 탭이 함께 쓰는 연·분기 선택
  const PER = `<div class="seg" id="per"><button data-k="y">연 단위</button><button data-k="q">분기 단위</button></div>`, q4 = o => `지난 4분기, ${ym(o.end)} 분기까지`, q1 = o => `지난 분기 말, ${ym(o.end)}`;
  const msg = (h, p) => { document.title = `${h} · 펀더멘털 저울`; main.innerHTML = `<div class="pane solo"><div><h1>${h}</h1><p class="lead">${p}</p><a class="go" href="#">순위로 돌아가기</a></div></div>`; };
  // 판정을 보류한 회사: 무엇이 확인되면 답이 나오는지(engine/held.py)와 지금 공시로 말할 수 있는 것
  const holdL = (h, more = '') => `<ul class="list pl one hl"><li><span><b>확인해야 하는 것</b>${esc(h.need)}</span></li><li><span><b>언제 나오나</b>${esc(h.when)}</span></li>${more}<li><span><b>보류의 뜻</b>사지 말라거나 팔라는 뜻이 아닙니다. 이 앱이 아직 이 회사의 적당한 가격을 모른다는 뜻입니다.</span></li></ul>`;
  const holdTab = o => { const h = o.hold, k = o.kind === 'bank' ? 'pb' : ['pe', 'pb', 'ps'].find(k => o.own[k].pct != null && o.own[k].now), x = k && o.own[k], p = x?.pct; const lv = p == null || h.warn && /주식 수|이익률이 실제/.test(h.warn) ? '' : `<li><span><b>과거와 비교한 주가</b>${NM[k]} ${x.now.toFixed(1)}배로, 이 회사의 ${x.since.slice(0, 4)}년 이후 기록에서 ${p < .5 ? `싼 쪽 ${pc(Math.max(p, .01))}` : `비싼 쪽 ${pc(Math.max(1 - p, .01))}`} 안에 듭니다.</span></li>`;
    return `<h2>${esc(h.head)}</h2><div class="cols"><div class="col" data-l="답이 나오려면"><h3>답이 나오려면</h3>${holdL(h, lv)}</div><div class="col" data-l="지금 아는 것"><h3>지금 공시로 말할 수 있는 것 <small>${ym(o.end)} 분기까지</small></h3><ul class="list ck pl">${o.checks.map(c => `<li><b class="st ${c.st}">${ST[c.st]}</b><span>${esc(c.name)}${`<br><small>${esc(c.text || '공시에 이 항목의 숫자가 없어 계산하지 못했습니다')}</small>`}</span></li>`).join('')}</ul></div></div>`; };
  const holdOnly = r => { document.title = `${r.n} 판정 보류`; main.innerHTML = `<div class="comp solo2" data-tab="hold"><div class="hero none"><div class="nm"><p class="co">${esc(r.n)} <span>${esc(r.t)}<i> · ${esc(r.w || '')}</i></span></p><h1>판정 보류</h1></div><p class="ln"><span id="ln">${esc(r.r)}. 그래서 사라거나 팔라는 판정을 하지 않습니다.</span></p></div><div class="pane body" id="cb"><h2>${esc(r.h.head)}</h2>${holdL(r.h, r.d ? `<li><span><b>어떤 회사인가</b>${esc(r.d)}</span></li>` : '')}</div></div>`; settle($('#cb')); };
  async function company(t) {
    const row = IX.rows.find(r => r.t === t), EDGE = / 기준인 연 9%를 겨우.*?바뀝니다\./;   // 이 문장은 아래 칸에 따로 보여 준다
    if (!row && IX.fresh?.some(r => r.t === t)) return fresh(t);
    if (!row) return msg(`${esc(t)}는 여기서 다루지 않습니다`, `S&amp;P500 회사 가운데 자료가 갖춰진 ${IX.rows.length}곳을 봅니다. ETF는 회사가 아니라서 실적으로 가치를 평가하지 않습니다. 위에서 다른 회사를 찾아 주세요.`);
    if (row.st === 'unsupported' && row.h) return holdOnly(row);
    if (row.st === 'unsupported') return msg(`${esc(row.n)}, 판정 보류`, `${esc(row.r)}. 새 자료가 들어오면 다시 계산합니다.`);
    let o; try { o = (await (packs[row.g] ||= fetch(`g${row.g}.json`, { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).catch(e => { packs[row.g] = null; throw e; })))[t]; if (!o) throw 0; } catch { return msg('자료를 불러오지 못했습니다', '잠시 뒤 새로 고쳐 주세요.'); }
    if (key() !== t) return; const v = row.sb == null ? 'none' : o.entry; document.title = `${o.name} ${KO[v]}`;
    const L = list(), at = L.findIndex(r => r.t === t), pv = at > 0 ? L[at - 1] : null, nx = at >= 0 && at < L.length - 1 ? L[at + 1] : null, can = r => r, bank = o.kind === 'bank', N0 = await heard(t), N = N0 || [], K = Object.keys(TAB).filter(k => ({ hold: !!o.hold, score: row.sb != null, news: N.length, moat: !!o.read && !(o.hold && !o.read.q), price: !!o.buy_px, grow: !!o.gs || bank && !!o.roes, margin: o.years.length > 2 && !bank, own: ['pe', 'pb', 'ps'].some(x => o.own[x].now), said: !!o.said, check: !o.hold && (o.checks.length || o.counter.length), when: !!o.when?.length })[k]);
    if (key() !== t) return; o.news = N; o.lost = N0 === null; const B = strip(o, v);
    if (!K.includes(tab)) tab = K[0];
    main.innerHTML = `<div class="comp${B ? ' md' : ''}"><div class="hero ${v}"><div class="nm"><p class="co">${esc(o.name)} <span>${esc(t)}<i> · ${esc(o.what || '')}</i></span></p><p class="nowq" id="nowq" hidden></p><h1>${say(o) === 'moat' ? '더 확인<s>하세요</s>' : ko(o)}${o.est ? '<small class="gs">추정</small>' : ''}</h1></div>${row.sb != null ? `<div class="pt"><b>${row.sb.toFixed(1)}</b><small>살 점수 <i>${IX.of}곳 중 </i>${row.rb}위</small></div>` : ''}<p class="ln"><span id="ln">${esc(o.line.replace(EDGE, ''))}</span>${row.sb != null ? ` <b>이미 갖고 있다면 ${o.hchk ? '팔지 말지 확인하는 중입니다' : HO[o.holder]}.</b>` : ''}</p><div class="pn">${can(pv) ? `<a href="#${pv.t.toLowerCase()}" aria-label="앞 순위 ${esc(pv.n)}">‹</a>` : '<span></span>'}${can(nx) ? `<a href="#${nx.t.toLowerCase()}" aria-label="다음 순위 ${esc(nx.n)}">›</a>` : '<span></span>'}</div></div>
      ${B}
      <div class="seg full tabs" id="ct" style="--n:${K.length}">${K.map(k => `<button data-k="${k}">${TAB[k]}</button>`).join('')}</div><div class="pane body" id="cb"></div></div>`;
    const cb = $('#cb'), top = [...obs]; const go = () => { cb.parentElement.dataset.tab = tab; obs.filter(x => !top.includes(x)).forEach(x => x.disconnect()); obs = [...top]; $$('#ct button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === tab)); cb.innerHTML = VIEW[tab](o, row); settle(cb); AFTER[tab]?.(o, row); $('#foot').textContent = ($('.w2') ? KEEP : '') + $('#foot').textContent.replace(KEEP, ''); const p = $('#per'); if (p) { $$('button', p).forEach(b => b.setAttribute('aria-pressed', b.dataset.k === per)); p.onclick = e => { const b = e.target.closest('button'); if (b && b.dataset.k !== per) { per = b.dataset.k; go(); } }; } };
    $('#ct').onclick = e => { const b = e.target.closest('button'); if (b) { tab = b.dataset.k; go(); } }; go();
    const live = () => { const q = now({ t, price: o.price }), was = o.live; if (!q || !$('#nowq')) return; const e = $('#nowq'); e.hidden = false; e.innerHTML = `지금 <b>${px(q.p)}</b> ${sg(q.chg / 100, 1)} <span>${LQ.stamp(q)}</span>`; $('#ln').textContent = o.line.replace(EDGE, '').replace(/^지금 (?:값|주가)/, `${ymd(o.price_d).slice(6)} 종가`); o.live = q; foot(); if ((tab === 'price' || tab === 'when') && (!was || px(was.p) !== px(q.p))) go(); };
    o.live = null; quotes(() => [t], live, 5); live();
  }
  // ── 확인된 소식(engine/heard.py). 답과 숫자는 바꾸지 않고, 어느 추정을 흔드는지와 얼마나 달라져야 답이 바뀌는지를 보인다
  let HEARD = null, HSAY = '';
  const heard = async t => ((await (HEARD ||= fetch('heard.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).then(d => { HSAY = [d.bad, d.say].filter(Boolean).join(' '); return d; }).catch(() => HEARD = null)))?.rows || (HEARD ? {} : { [t]: null }))[t];
  const md = d => { const [, m, n] = d.split('-').map(Number); return `${m}월 ${n}일`; }, AGAIN = { '읽는 중': '두 AI가 이 소식을 넣고 어닝콜을 다시 읽고 있습니다. 결과가 나온 뒤에 사도 늦지 않습니다.', '그대로 탄탄': '두 AI가 이 소식을 넣고 다시 읽어도 모두 탄탄하다고 봤습니다.', 걸림: '두 AI가 이 소식을 넣고 다시 읽자 탄탄하지 않다는 답이 나왔습니다. 소식으로 답을 바꾸는 방법은 아직 시험 중이라 답은 그대로 두었습니다. 사기 전에 이 소식을 꼭 읽어 보세요.', '가릴 수 없음': '두 AI가 다시 읽었지만 소식 때문에 답이 달라지는지 가릴 수 없었습니다.' };
  // 회사 이름 아래의 띠. 답이 아직 모르는 것(새 실적, 새 소식)을 먼저, '사세요'에는 바뀌는 가격과 걱정되는 점을 늘 적는다
  function strip(o, v) {
    const L = [], H = o.news.filter(x => x.check !== '그대로' || x.again === '걸림'), hot = H[0], P = (h, t) => `<p><b>${h}</b>${t}</p>`;
    if (o.hold?.warn) L.push(['아직 믿으면 안 되는 숫자', esc(o.hold.warn)]);
    if (o.newq) L.push(['새 실적 반영 전', `${md(o.newq)}에 새 분기 실적이 나왔지만 ${v === 'none' ? `아직 들어 있지 않습니다. 이 화면의 숫자는 ${ym(o.end)}까지이며, 분기` : `이 답에는 아직 들어 있지 않습니다. ${ym(o.end)}까지의 실적으로 계산한 답이며, 분기`} 보고서가 들어오면 다시 계산합니다.`]);
    else if (o.late) L.push(['오래된 실적', `${ym(o.end)}까지의 실적으로 계산한 ${v === 'none' ? '숫자' : '답'}입니다. 그 뒤 분기의 실적이 나올 때가 지났지만 아직 받지 못했습니다. 들어오면 다시 계산합니다.`]);
    if (o.halt && !o.halt.sure) L.push(['공시 확인 중', `${md(o.halt.d)}에 ${o.halt.no === '1.03' ? '파산 절차' : '예전 재무제표'}에 관한 공시가 나왔습니다. 이 회사의 계산에 닿는 일인지 확인하고 있습니다.${v === 'buy' ? ' 확인이 끝난 뒤에 사도 늦지 않습니다.' : ''} <a href="${esc(o.halt.url)}" target="_blank" rel="noopener">공시 보기</a>`]);
    if (o.lost) L.push(['소식을 불러오지 못했습니다', '이 답에 아직 넣지 않은 소식이 있을 수 있습니다. 잠시 뒤 새로 고쳐 주세요.']);
    if (hot) L.push([hot.check === '바꿈' ? '회사가 전망을 바꿈' : hot.check === '사실' ? '확인된 소식' : '아직 답에 넣지 않은 소식', `${md(hot.day)}, ${esc(hot.line)} ${hot.again === '걸림' ? '' : esc(hot.note)}${hot.again ? ` ${AGAIN[hot.again]}` : ''}${H.length > 1 ? ` 이런 소식이 ${H.length - 1}건 더 있습니다. 소식 탭에서 보세요.` : ''}`]);
    if (v === 'buy' && o.read?.against) return `<div class="mind">${L.map(([h, t]) => `<p class="wd"><b>${h}</b>${t}</p>`).join('')}<p><b>${o.edge ? '기준을 겨우 넘음' : '답이 바뀌는 가격'}</b>기대 수익은 연 ${pc(o.er, 1)}, 기준은 연 9%입니다. 종가가 ${o.buy_px.toFixed(2)}달러를 넘으면 '기다리세요'로 바뀝니다.</p>${P('가장 걱정되는 점', esc(o.read.brief || o.read.against))}</div>`;
    if (!L.length) return '';
    if (L.length === 1) return `<div class="mind one">${P(...L[0])}</div>`;
    return `<div class="mind">${L.map(([h, t], i) => `<p${L.length % 2 && i === L.length - 1 ? ' class="wd"' : ''}><b>${h}</b>${t}</p>`).join('')}</div>`;
  }
  // 소식이 가리키는 쪽으로 그 추정이 얼마나 움직이면 답이 바뀌나. 선은 이렇게 되면 탭과 같은 값(engine/when.py). 여러 해 이어지는 일에만 견준다
  const swing = (o, x) => { const id = { '매출 성장': 'g5', 이익률: 'm5' }[x.part], up = x.dir === '커짐'; if (!id || x.dir === '모름' || x.span !== '여러 해') return null; return (o.when || []).filter(w => w.id === id && (w.to === 'buy') === up).sort((a, b) => a.near - b.near)[0] || null; };
  const BY = { 공시: 'SEC 공시로 확인', '회사 발표': '회사 발표로 확인', '정부 발표': '정부 발표로 확인', '당사자 발표': '당사자 발표로 확인', '측정 기관': '측정 기관의 값으로 확인' };
  const newsTab = o => { const S = o.news, n = S.filter(x => x.check === '흔듦').length, k = S.filter(x => x.check === '바꿈').length, w8 = S.filter(x => x.check === '확인 중').length, held = S.some(x => x.check === '사실'), one = x => { const w = swing(o, x); return `<li><h3>${esc(x.line).replace(/\S*\d\.\d\S*/g, s => `<span style="white-space:nowrap">${s}</span>`)}</h3><p class="by">${ymd(x.day)}, ${x.by === '보도' ? '서로 다른 언론사 두 곳이 보도' : BY[x.seen]}<span>${x.src.map((s, i) => `<a href="${esc(s.url)}" target="_blank" rel="noopener">${x.by === '보도' ? esc(s.name) : i ? esc(s.name) : '원문 보기'}</a>`).join('')}</span></p><dl><dt>${x.check === '사실' ? '판정에 넣었나' : '추정에 미치는 영향'}</dt><dd>${esc(x.note)}${x.again ? ` ${AGAIN[x.again]}` : ''}</dd>${w ? `<dt>얼마나 달라지면 답이 바뀌나</dt><dd>${esc(w.what)} ${w.to === 'sell' ? '이미 갖고 있을 때의 답이 ' : ''}'${esc(w.ans)}'로 바뀝니다. 지금 추정은 ${esc(w.now)}입니다.</dd>` : ''}${x.settle ? `<dt>무엇을 보면 알 수 있나</dt><dd>${esc(x.settle)}</dd>` : ''}</dl></li>`; };
    // 소식이 한두 건이면 오른쪽에 그 소식을 견줄 지금 추정을 둔다. 답이 바뀌는 선은 이렇게 되면 탭과 같은 값
    const near = id => (o.when || []).filter(w => w.id === id).sort((a, b) => a.near - b.near)[0], turn = id => { const w = near(id); return w ? `${esc(w.what)} ${w.to === 'sell' ? '이미 갖고 있을 때의 답이 ' : ''}'${esc(w.ans)}'로 바뀝니다.` : ''; };
    const now = [o.g5 != null && ['앞으로 5년 매출 성장', `연 ${near('g5')?.now || pc(o.g5, 1)}`, turn('g5')], o.ms?.length > 4 && ['5년 뒤 이익률', near('m5')?.now || pc(o.ms[4], 1), turn('m5')], ['지금 사면 기대할 수 있는 수익', `연 ${pc(o.er, 1)}`, `연 ${pc(IX.BUY)}가 넘어야 가격이 맞습니다.`], o.next && ['다음 실적', `${md(o.next)}${o.next_guess ? '쯤' : ''}`, '새 실적이 나오면 추정과 답을 다시 냅니다.']].filter(Boolean);
    const pair = S.length < 3 && now.length > 2, body = `<ul class="nw${S.length === 1 || pair ? ' solo1' : ''}">${S.map(one).join('')}</ul><p class="nf">${esc(HSAY)}</p>`;
    return `<h2>${k ? `회사가 매출 전망을 바꿨습니다${n + w8 ? `. 답에 넣지 않은 소식도 ${n + w8}건 있습니다` : ''}` : held ? `확인된 나쁜 소식이 ${S.length}건 있습니다` : n ? `추정이 달라질 수 있는 소식이 ${n}건 있습니다. 답에는 아직 넣지 않았습니다` : w8 ? '확인된 소식이 있습니다. 추정이 달라지는지 따져 보는 중입니다' : '확인된 소식이 있지만 추정은 그대로입니다'}</h2>${pair ? `<div class="cols nws"><div class="col" data-l="소식"><h3>확인된 소식</h3><div>${body}</div></div><div class="col" data-l="지금 추정"><h3>소식과 견줄 지금 추정</h3><ul class="list pl">${now.map(([a, b, c]) => `<li><span>${a}</span><b>${b}</b><small>${c}</small></li>`).join('')}</ul></div></div>` : body}`; };
  // ── 상장한 지 얼마 안 된 회사(engine/listed.py). 판정, 점수, 순위에는 없고 이 화면만 있다. 숫자는 SEC 원문에서 옮긴 것
  let NEW = null, ntab = 'why';
  const NT = { why: '답이 없는 이유', res: '실적', val: '가격', both: '좋은 점과 걱정', next: '다음에 볼 것' };
  async function fresh(t) {
    let o; try { o = (await (NEW ||= fetch('new.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).catch(e => { NEW = null; throw e; })))[t]; if (!o) throw 0; } catch { return msg('자료를 불러오지 못했습니다', '잠시 뒤 새로 고쳐 주세요.'); }
    if (key() !== t) return; document.title = `${o.name} ${KO.none}`; const K = Object.keys(NT), C = FRESH[t];
    main.innerHTML = `<div class="comp md fresh"><div class="hero none"><div class="nm"><p class="co">${esc(o.name)} <span>${t}<i> · ${esc(o.what)}</i></span></p><h1>${KO.none}</h1></div><p class="ln">${C.line(o)}</p></div>
      <div class="mind">${(o.newq ? [['새 실적 반영 전', `${md(o.newq)}에 새 분기 실적이 나왔지만 아래 숫자에는 아직 들어 있지 않습니다. 옮기는 대로 바꿉니다.`], C.mind[1]] : C.mind).map(([a, b]) => `<p><b>${a}</b>${b}</p>`).join('')}</div>
      <div class="seg full tabs" id="ct" style="--n:${K.length}">${K.map(k => `<button data-k="${k}">${NT[k]}</button>`).join('')}</div><div class="pane body" id="cb"></div></div>`;
    const cb = $('#cb'), top = [...obs], go = () => { obs.filter(x => !top.includes(x)).forEach(x => x.disconnect()); obs = [...top]; $$('#ct button').forEach(b => b.setAttribute('aria-pressed', b.dataset.k === ntab)); cb.innerHTML = C[ntab](o); settle(cb);
      if (ntab === 'res') fig($('#yrs'), (e, w, h) => years(e, w, { only: 1, use: 'oi_a', rev: 0, q: o.q.map(q => [q.end, q.rev * 1e6, null, q.oi / q.rev]) }, h)); };
    $('#ct').onclick = e => { const b = e.target.closest('button'); if (b) { ntab = b.dataset.k; go(); } }; go();
    $('#foot').textContent = `주가 ${ymd(o.price_d)} 종가. 숫자는 ${o.doc}에서 옮겼습니다.`;
  }
  const M = v => usd(v * 1e6).replace(/^-/, '−'), li3 = ([a, b, c]) => `<li><span>${a}</span><b>${b}</b>${c ? `<small>${c}</small>` : ''}</li>`, two = (h, la, A, lb, B) => `<h2>${h}</h2><div class="cols">${[[la, A], [lb, B]].map(([l, L]) => `<div class="col" data-l="${l}"><h3>${l}</h3><ul class="list pl">${L.map(li3).join('')}</ul></div>`).join('')}</div>`;
  const FRESH = { ANT: {
    line: o => `분기 실적이 ${o.q.length}개뿐이고 지난 4분기 영업이익률도 ${pc(o.ttm.oi / o.ttm.rev)}라 살 가격을 계산할 수 없습니다. 지금 주가는 지난 4분기 매출의 ${Math.round(o.ps.out)}배입니다.`,
    mind: [['추천과 순위에 넣지 않습니다', 'S&amp;P 500 회사가 아닙니다. 상장한 지 12개월이 지나고 최근 4분기 합계가 흑자여야 들어갈 수 있어, 빨라야 2027년 11월입니다.'], ['이 화면을 쓴 클로드는 앤트로픽이 만든 AI입니다', '글이 기울 수 있어, 회사 숫자는 SEC에 낸 서류에서만 옮기고 판단은 다른 회사의 AI인 아스트라에게 따로 검토받았습니다.']],
    why: o => two('실적 기록과 이익이 모자라 답을 내지 않습니다', '답을 내지 않는 이유', [
      ['지난 4분기 영업이익', M(o.ttm.oi), '2025년 4분기부터 2026년 3분기까지 합계입니다. 흑자는 2026년 2분기 한 번이었습니다.'],
      ['3분기 매출, 1년 전의', `${o.yoy.toFixed(1)}배`, '분기 매출이 50억 달러를 넘는 회사가 합병 없이 이만큼 자란 예는 우리 기록에 한 곳뿐이라, 앞으로의 성장을 추정하기 어렵습니다.'],
      ['앞으로 12개월에 낼 약정', M(o.commit12), `지난 4분기 매출의 약 ${(o.commit12 / o.ttm.rev).toFixed(0)}배입니다. 2045년까지는 모두 ${M(o.commit)}이고 거의 다 AI 계산 시설 비용입니다.`],
      ['상장 뒤 어닝콜', '없음', "답이 나온 뒤에도, '사세요'가 되려면 두 AI가 어닝콜을 읽고 모두 탄탄하다고 봐야 합니다."]], '답이 나오려면', [
      ['분기 실적 9개', `지금 ${o.q.length}개`, '2027년 1분기 실적이 나오면 채워집니다.'],
      ['지난 4분기 이익률 2% 초과', `지금 ${pc(o.ttm.oi / o.ttm.rev)}`, '흑자로 돌아서는 것만으로는 모자랍니다. 다른 회사에도 똑같이 쓰는 기준입니다.'],
      ['다음에 나올 실적', '2027년 3월 31일까지', '첫 연간 보고서를 내야 하는 마지막 날입니다. 회사는 발표일을 아직 밝히지 않았습니다.']]),
    res: o => { const Y = o.y['2026-9M'], z = o.q.at(-1), p = o.q.at(-2); return `<h2>3분기 매출은 ${M(z.rev)}로 1년 전의 ${o.yoy.toFixed(1)}배, 영업손실은 ${M(-z.oi)}입니다</h2><div class="cols"><div class="col" data-l="분기 매출"><h3>분기 매출과 영업이익률</h3><div class="fit"><svg id="yrs" role="img" aria-label="분기 매출과 영업이익률"></svg></div></div><div class="col" data-l="숫자 읽기"><h3>숫자 읽기</h3><ul class="list pl">${[
      ['영업이익률, 2분기에서 3분기', `${pc(p.oi / p.rev)} → ${pc(z.oi / z.rev)}`, '회사는 급히 빌린 계산 시설 50억 달러와 기부 약속 비용 20억 달러 때문이라고 설명합니다. 주식 보상과 기부 비용을 뺀 회사 기준으로도 19%에서 15%로 내려갔습니다.'],
      ['1~9월 순이익', M(Y.ni), `이 가운데 ${M(Y.fv)}는 회사 가치가 올라 전환사채 등의 장부 값이 커진 손실로, 현금이 나가지 않았습니다. 이것을 빼도 ${M(-Y.ni - Y.fv)} 손실입니다.`],
      ['1~9월에 남은 현금', M(Y.cfo - Y.capex - Y.prepay), `영업으로 들어온 ${M(Y.cfo)}에서 설비투자와 시설 선급금 ${M(Y.capex + Y.prepay)}를 뺀 돈입니다.`],
      ['9월 말 현금과 단기투자', M(o.cash), `11월 20일 상장과 사모로 받은 약 ${M(o.ipo_net)}는 따로입니다.`]].map(li3).join('')}</ul></div></div>`; },
    val: o => two(`지금 주가는 지난 4분기 매출의 ${Math.round(o.ps.out)}배입니다`, '지금 가격', [
      ['시가총액', M(o.mc.out), `종가 ${o.price.toFixed(2)}달러에 지금 발행한 주식 ${(o.sh.out / 1e8).toFixed(0)}억 주를 곱했습니다. 공모가는 ${o.ipo_px.toFixed(0)}달러였습니다.`],
      ['잠재 주식까지 모두 발행된다면', M(o.mc.all), `직원 주식, 전환사채, 기부 약속까지 더하면 주식이 ${pc(o.sh.all / o.sh.out - 1)} 늘어납니다. 그만큼 한 주의 몫은 ${pc(1 - o.sh.out / o.sh.all)} 줄어듭니다.`],
      ['지난 4분기 매출과 비교', `${Math.round(o.ps.out)}~${Math.round(o.ps.all)}배`, '뒤의 숫자는 잠재 주식까지 센 값입니다.'],
      ['3분기 매출이 1년 이어진다면', `${Math.round(o.ps1.out)}~${Math.round(o.ps1.all)}배`, '3분기 매출에 4를 곱해 비교했습니다.']],
      '연 9%를 벌려면', [...o.need.map(([p, v, w], i) => [`10년 뒤 순이익, PER ${p}배라면`, M(v), `지금 발행한 주식만 세면 ${M(w)}입니다.${i ? '' : ' 배당은 없다고 봤습니다.'}`]),
        ['연 6.5%에 만족한다면', M(o.need65), `PER 25배 기준입니다. 이보다 적게 벌 것 같은 가격에는 이 저울이 '비쌉니다'라고 답합니다.`],
        [`참고, ${o.ref.n}의 지난 4분기 순이익`, M(o.ref.ni), `${ym(o.ref.end)}까지입니다. 위의 숫자는 예측이 아니라 지금 주가에서 거꾸로 계산한 값입니다.`]]),
    both: o => two('고객은 빠르게 늘었지만, 약속한 비용도 그만큼 큽니다', '좋은 점', [
      ['한 해 10만 달러 넘게 쓰는 고객', '950 → 11,900곳', '2025년 9월 말에서 2026년 9월 말까지 약 12.5배가 됐습니다.'],
      ['1년 전 고객이 지금 쓰는 돈', '약 9배', '회사가 밝힌 순매출유지율 900%입니다. 개인 구독은 빠져 있고, 회사는 앞으로 성장률이 낮아질 것으로 봅니다.'],
      ['매출 가운데 계산 비용', '251% → 58%', '2025년 1분기와 2026년 3분기입니다. 2분기의 48%보다는 다시 올랐습니다.'],
      ['1~9월 영업 현금흐름', '+' + M(o.y['2026-9M'].cfo), '1년 전 같은 기간에는 20억 달러가 빠져나갔습니다.']], '걱정되는 점', [
      ['2045년까지의 약정', M(o.commit), `${M(o.commit_cond)}는 해지할 수 있거나 조건이 붙었습니다. 금액을 정하지 않은 약정 1,500억~1,750억 달러는 따로입니다.`],
      ['계산 비용, 2분기에서 3분기', '48% → 58%', '회사도 당분간 이익률이 눌릴 수 있다고 적었습니다.'],
      ['클라우드 회사의 장터를 거친 매출', '44%', '아마존, 구글, 마이크로소프트입니다. 시설을 빌려주는 곳이면서 AI 경쟁사이기도 해, 조건이 바뀌면 영향을 받습니다.'],
      ['약관을 어긴 고객의 매출', '5~7%', '1~9월 매출에서 회사가 추정한 몫입니다. 거래를 끊으면 그만큼 매출이 줄 수 있습니다.']]),
    next: o => { const z = o.q.at(-1), p = o.q.at(-2), L = o.ttm; return two('영업이익이 흑자로 돌아와 이어지는지부터 보세요', '좋아지는 신호', [
      ['영업이익이 두 분기 이어서 흑자', `지금 ${pc(z.oi / z.rev)}`, `지난 4분기 합계 이익률이 2%를 넘는지도 함께 봅니다. 지금은 ${pc(L.oi / L.rev)}입니다.`],
      ['계산 비용 비중이 두 분기 이어서 내려감', `지금 ${pc(z.comp / z.rev)}`, `2분기 ${pc(p.comp / p.rev)}에서 올랐습니다.`],
      ['투자하고도 현금이 남음', `지난 4분기 ${M(L.cfo - L.capex - L.prepay)}`, '영업으로 들어온 돈에서 설비투자와 시설 선급금을 뺀 값입니다.']], '나빠지는 신호', [
      ['계산 비용 비중이 또 오름', `지금 ${pc(z.comp / z.rev)}`, '두 분기 이어서 오르면 시설 비용이 매출보다 빨리 늘고 있다는 뜻입니다.'],
      ['12개월 안에 낼 약정이 매출보다 빨리 늘어남', `매출의 ${(o.commit12 / L.rev).toFixed(1)}배`, '지난 4분기 매출과 비교한 값입니다.'],
      ['투자하고 나면 현금이 모자람', `지난 4분기 ${M(L.cfo - L.capex - L.prepay)}`, '회사는 설비투자가 크게 늘어 현금이 빠져나갈 것으로 봅니다.']]); }
  } };
  // 두 AI가 읽기 전에도 공시만으로 보이는 것. 세 물음의 답이 아니라 물음에 닿는 숫자다
  const seen = o => { const b = o.kind === 'bank', y = o.years, z = y.at(-1), a = y.findLast(v => new Date(z.end) - new Date(v.end) > 4.8 * 31557e6);
    return [b ? '' : o.fcf == null ? '' : `지난 4분기에 투자를 하고 ${o.fcf < 0 ? `${usd(-o.fcf)}가 모자랐습니다` : `${usd(o.fcf)}를 남겼습니다`}.`,
      b ? `자기자본이익률은 지난 4분기 ${pc(o.roe, 1)}, 5년 평균 ${pc(o.roe_avg, 1)}입니다.` : o.m == null || o.mb == null ? '' : `이익률은 지난 4분기 ${pc(o.m, 1)}, 5년 평균 ${pc(o.mb, 1)}입니다.`,
      z?.ni != null && a?.ni != null ? `${ym(a.end)}까지 4분기에 ${usd(Math.abs(a.ni))}${a.ni < 0 ? ' 손실을 냈고' : '를 벌었고'}, 지난 4분기에는 ${usd(Math.abs(z.ni))}${z.ni < 0 ? ' 손실을 냈습니다' : '를 벌었습니다'}. 한 주로 나눈 값은 어닝콜을 읽을 때 봅니다.` : '']; };
  const VIEW = {
    hold: holdTab,
    score: scoreTab,
    news: o => newsTab(o),
    moat: o => {
      const R = o.read, N = ['지금 모습으로 버틸 돈이 있나', '고객이 계속 돈을 낼 이유가 있나', '회사가 커질수록 내 몫도 커지나'], SK = { pass: ['pass', '통과'], check: ['care', '확인'], fail: ['fail', '탈락'] }, k = v => `<b class="st ${SK[v][0]}">${SK[v][1]}</b>`;
      const H = { none: '두 AI가 아직 이 회사의 어닝콜을 읽지 않았습니다', old: '새 분기 어닝콜을 다시 읽어야 합니다', split: '두 AI의 답이 갈렸습니다', check: '두 AI 모두 더 확인해야 한다고 봅니다', solid: '두 AI가 모두 탄탄하다고 봅니다' };
      if (!R.q) return `<h2>${H[R.a]}</h2><p class="lead">가격이 맞는 회사부터 클로드와 아스트라가 서로의 답을 보지 않고 세 가지를 확인합니다. 둘 다 통과라고 해야 '사세요'가 됩니다.</p><ul class="list one ask">${N.map((q, i) => `<li><b class="st na">확인 전</b><span><b>${q}</b><small>${['성장이 늦어져도 견딜 현금이 있는지, 1년 안에 갚을 돈은 얼마인지 봅니다.', 'AI로 일하는 방식이 바뀐 뒤에도 고객이 남아 있을지, 가격을 지킬 수 있을지 봅니다.', '매출이 늘 때 한 주의 이익과 현금도 함께 늘었는지 봅니다.'][i]}</small></span>${seen(o)[i] ? `<p class="sn"><b>지금 공시로 보이는 것</b>${seen(o)[i]}</p>` : ''}</li>`).join('')}</ul>`;
      return `<h2>${H[R.a]} <small>${ymd(R.call)} ${esc(R.src || '어닝콜')}${R.re ? `, ${esc(R.re)}` : ''}</small></h2><p class="lead x">${esc(R.line)}</p><div class="cols c3 qs">${R.q.map((q, i) => `<div class="col" data-l="${['버틸 돈', '고객', '내 몫'][i]}"><h3>${N[i]}</h3><div class="two"><span>${k(q.me)}클로드</span><span>${k(q.as_)}아스트라</span></div><p class="mq">${esc(q.text)}</p><div class="ms">${q.src ? `<p class="mq s">근거: ${esc(q.src)}</p>` : ''}${q.other ? `<p class="mq s">다른 의견: ${esc(q.other)}</p>` : ''}</div></div>`).join('')}</div><ul class="list mo">${R.a === 'solid' ? o.entry === 'buy' ? '' : `<li class="no"><span><b>가장 걱정되는 점</b> ${esc(R.brief || R.against)}</span></li>` : `<li class="ok"><span><b>탄탄으로 바뀌려면</b> ${esc(R.up)}.</span></li>`}<li class="no"><span><b>나빠지는 신호</b> ${esc(R.signal.by)}까지 ${esc(R.signal.what)}.<i class="sm"> 그럴 가능성은 ${R.signal.p}%로 봅니다.</i></span><em><b>${R.signal.p}%</b>그럴 가능성</em></li></ul>`; },
    price: (o, r) => { const risk = o.said?.changed.find(c => c.kind === 'risk'); const P = o.live?.p ?? o.price, turn = o.live && (P <= o.buy_px) !== (o.price <= o.buy_px); const far = farPx(o); return `<h2>${far ? `지금 주가는 매출이 매년 ${pc(o.g_need)}씩 늘어야 맞는 값입니다. 추정은 ${pc(o.g5)}입니다` : P <= o.buy_px ? `지금 주가는 ${line(o)}보다 ${pc(1 - P / o.buy_px)} 아래에 있습니다` : `${pc(1 - o.buy_px / P)} 내려오면 ${onlyPrice(o) ? '가격이 맞습니다' : '살 가격입니다'}`}${turn ? ' <small>답은 오늘 종가로 다시 정합니다</small>' : ''}</h2><div class="hero ${o.entry} rl"><svg id="ruler" role="img" aria-label="${line(o)}과 현재 주가"></svg></div><ul class="list pl"><li><span>${px(o.buy_px)} 아래면 연 9%를 기대할 수 있습니다</span><b>${line(o)}${o.est ? ' (추정)' : ''}</b><small>${far ? FAR + '. 지금 주가와 너무 멀어 기다릴 가격으로 쓰지 마세요. ' : ''}추정 오차까지 넣으면 ${px(o.buy_lo)}~${px(o.buy_hi)}입니다.${o.est ? ' 공시 첫 장의 주식 수를 아직 읽지 못해 주식 수도 추정입니다. 10% 달라도 답은 같습니다.' : ''}</small></li><li><span>${px(o.rf_px)} 위면 국채 이자 수준이라 일부 줄일 가격입니다</span><b>줄일 가격</b></li><li><span>성장과 이익률을 낮게 잡으면 연 ${pc(o.er_lo, 1)}, 높게 잡으면 연 ${pc(o.er_hi, 1)}입니다</span><b>연 ${pc(o.er, 1)}</b></li><li><span>${ymd(o.price_d)} 종가, ${ymd(o.end)} 분기까지 반영했습니다</span><b>${o.next_guess ? ym(o.next) + '쯤' : ymd(o.next).slice(6)}</b><small>오른쪽은 다음 실적일입니다${o.next_guess ? ' (날짜 미정)' : ''}. 나오면 다시 계산합니다.</small></li>${risk ? `<li><span>계산에 넣지 않은 위험: ${esc(risk.text)}</span><b class="rk0">위험</b></li>` : ''}</ul>`; },
    grow: o => {
      const Y = per === 'y', bank = o.kind === 'bank', need = o.g_need, chart = `<div class="col" data-l="${Y ? '해마다' : '분기마다'}"><h3>매출 성장률 <small>${Y ? `${ym(o.end).slice(6)} 분기까지 4분기 합계, 1년 전과 비교` : '분기 매출, 1년 전 같은 분기와 비교'}</small></h3><div class="fit"><svg id="gb" role="img" aria-label="${Y ? '해마다' : '분기마다'} 매출 성장률"></svg></div>${bank ? '' : `<div class="key"><span><i class="fact"></i>공시된 숫자</span>${Y ? '<span><i class="est"></i>추정, 붉은 선은 빗나갈 수 있는 범위</span>' : ''}</div>`}</div>`;
      if (bank) return `<div class="hr"><h2>자기자본 100달러로 한 해 ${(o.roe * 100).toFixed(1)}달러를 벌었습니다 <small>${q4(o)}</small></h2>${PER}</div><div class="cols"><div class="col" data-l="ROE"><h3>자기자본이익률(ROE) <small>4분기 합계, 5년 평균 ${pc(o.roe_avg, 1)}</small></h3><div class="fit"><svg id="roe" role="img" aria-label="자기자본이익률 추이"></svg></div></div>${chart}</div>`;
      const g = o.gsrc, h = !Y ? `최근 분기 매출은 1년 전 같은 분기보다 ${sg(o.y0)}입니다` : need == null ? `매출은 앞으로 5년 동안 매년 ${pc(o.g5)}쯤 늘 것으로 봅니다` : need > o.g5 + .005 ? `지금 주가에는 매년 ${pc(need)} 성장한다는 기대가 반영돼 있는데, 추정치는 ${pc(o.g5)}입니다` : need < -.005 ? `매출이 매년 ${pc(-need)}씩 줄어도 연 9% 수익이 나오는 주가입니다` : `매년 ${pc(need)}만 성장해도 되는 주가인데, 추정치는 ${pc(o.g5)}입니다`;
      return `<div class="hr"><h2>${h}</h2>${PER}</div><div class="cols">${chart}<div class="col" data-l="근거"><h3>비교와 근거</h3><ul class="list pl">${o.g5past != null ? `<li><span>지난 5년 실제</span><b>연 ${pc(o.g5past)}</b><small>${ym(o.end)} 분기까지, SEC 공시</small></li>` : ''}<li><span>앞으로 5년 추정</span><b>연 ${pc(o.g5)}</b><small>빗나갈 수 있는 범위 ${pc(o.g5lo)}~${pc(o.g5hi)}</small></li>${need != null ? `<li><span>연 9%를 벌려면 필요한 성장</span><b>연 ${pc(need)}</b><small>지금 주가에 샀을 때, 앞으로 5년 기준</small></li>` : ''}<li><span>최근 분기 매출</span><b>${sg(o.y0)}</b><small>${ym(o.end)}에 끝난 분기, 1년 전 같은 분기와 비교</small></li>${g ? `<li><span>회사 전망: ${esc(g.item || '')}</span><b>${esc(g.value || '')}</b><small>${ymd(g.call)} 어닝콜${g.y0 != null ? ` · 1년 전과 비교하면 ${sg(g.y0)}` : ''}${g.beat ? ` (전망치를 웃돌아 온 경향을 반영해 ${sg(g.beat, 1)} 더함)` : ''}</small></li>` : ''}${g && g.item2 && g.item2 !== g.item ? `<li><span>회사 전망: ${esc(g.item2)}</span><b>${esc(g.value2)}</b><small>${ymd(g.call)} 어닝콜</small></li>` : ''}
        <li><span>비슷했던 과거 사례</span><b>${o.sample.length ? '100건' : '없음'}</b><small>${esc(o.sample.slice(0, 3).map(s => `${s[0]} ${s[1].slice(0, 4)}년(그때 ${sg(s[2])}, 다음 해 ${sg(s[3][0])})`).join(', '))}</small></li>${o.cyc ? '<li><span>원자재 가격에 따라 변동이 큰 업종</span><b>평균 성장률</b><small>최근 성장이 이어진다고 보지 않고 큰 회사의 평균 성장률을 씁니다.</small></li>' : ''}</ul></div></div>`;
    },
    margin: o => { const Y = per === 'y', Q = o.q.filter(x => x[3] != null), z = Q.at(-1), y = z && Q.find(x => Math.abs(new Date(z[0]) - new Date(x[0]) - 31557e6) < 30 * 864e5), m5 = o.ms?.[4], md = m5 - o.m, N = o.use === 'oi_a' ? '영업이익률' : '순이익률';
      return `<div class="hr"><h2>${!Y && z ? `최근 분기 ${N}은 ${pc(z[3], 1)}${y ? `, 1년 전 같은 분기는 ${pc(y[3], 1)}였습니다` : '입니다'}` : o.gs ? `지난 4분기 ${N} ${pc(o.m, 1)}, 5년 뒤 ${pc(m5, 1)}로 ${Math.abs(md) < .01 ? '비슷하게 갈' : md < 0 ? '내려올' : '오를'} 것으로 봅니다` : `최근 분기 매출은 1년 전 같은 분기보다 ${sg(o.y0)}입니다`}</h2>${PER}</div><div class="fit"><svg id="yrs" role="img" aria-label="매출과 이익률"></svg></div><div class="key"><span><i class="fact"></i>공시된 숫자, ${ym(o.end)} 분기까지</span>${!Y ? '<span>계절 영향을 받는 회사는 1년 전 같은 분기와 비교하세요</span>' : o.gs ? '<span><i class="est"></i>추정</span>' : '<span>판정을 보류한 회사라 추정은 그리지 않습니다</span>'}${o.odd.length ? `<span>일회성 손익으로 보고 뺀 분기: ${o.odd.slice(0, 2).map(x => `${ym(x.end)} ${x.v > 0 ? '+' : '−'}${usd(Math.abs(x.v))}`).join(', ')}${o.odd.length > 2 ? ` 외 ${o.odd.length - 2}개` : ''}</span>` : ''}</div>`; },
    own: o => { const k = o.kind === 'bank' ? 'pb' : ['pe', 'pb', 'ps'].find(k => o.own[k].pct != null && o.own[k].now), x = k && o.own[k], p = x?.pct; return `<div class="hr"><h2>${!x || p == null ? '이 회사의 과거와 비교할 만큼 기록이 쌓이지 않았습니다' : `${NM[k]} ${x.now.toFixed(1)}배는 이 회사의 ${x.since.slice(0, 4)}년 이후 기록에서 ${p < .02 ? '거의 가장 싼 때' : p > .98 ? '거의 가장 비싼 때' : p < .5 ? `싼 쪽 ${pc(p)} 안` : `비싼 쪽 ${pc(1 - p)} 안`}입니다`}</h2><div class="seg" id="mt">${['pe', 'pb', 'ps'].map(a => `<button data-k="${a}" aria-pressed="${a === (k || 'pe')}">${NM[a]}</button>`).join('')}</div></div><p class="lead x" id="bn"></p><div class="fit" id="band"></div><div class="nums" id="on"></div>`; },
    said: o => { const s = o.said, tr = o.track, ic = { up: ['▲', 'up'], dn: ['▼', 'dn'], risk: ['위험', 'rk0'], gone: ['중단', ''], new: ['새로', ''] };
      return `<h2>${tr.length >= 2 ? `실제 매출은 회사 전망을 최근 ${tr.length}번 중 ${tr.filter(x => x.gap > 0).length}번 웃돌았습니다` : `${ymd(s.date)} 어닝콜에서 회사가 한 말`}</h2>${tr.length >= 2 ? `<p class="lead x">${ymd(s.date)} 어닝콜 기준입니다.</p>` : ''}<div class="cols c3"><div class="col" data-l="앞으로"><h3>앞으로의 전망에 대해 한 말</h3><ul class="list pl">${s.guide.length ? s.guide.map(g => `<li><span>${esc(g.item)}</span><b>${esc(g.value)}</b>${g.prev ? `<small>지난번보다 ${esc(g.prev)}</small>` : ''}${g.quote ? `<q lang="en">${esc(g.quote)}</q>` : ''}</li>`).join('') : '<li><span>숫자로 밝힌 전망이 없습니다.</span></li>'}</ul></div>
        <div class="col" data-l="달라진 것"><h3>지난 분기와 달라진 것</h3><ul class="list chg pl">${s.changed.map(c => { const i = ic[c.kind] || ['·', '']; return `<li><b class="${i[1]}">${i[0]}</b><span>${esc(c.text)}</span></li>`; }).join('') || '<li><span></span><span>뚜렷이 달라진 말이 없습니다.</span></li>'}</ul></div>
        ${tr.length ? `<div class="col" data-l="약속과 실제"><h3>전망한 매출과 실제</h3><ul class="list pl">${tr.map(x => `<li><span>${ym(x.end)} 분기</span><b class="${x.gap > 0 ? 'up' : 'dn'}">${x.gap > 0 ? '▲ ' : '▼ '}${sg(x.gap, 1)}</b><small>전망 ${usd(x.guide)}, 실제 ${usd(x.actual)}</small></li>`).join('')}</ul></div>` : ''}</div>`; },
    check: o => { const b = o.checks.filter(c => c.ok === false), n = o.checks.filter(c => c.ok === null).length; return `<h2>${b.length ? `확인 항목 ${o.checks.length}개 가운데 ${b.length}개를 통과하지 못했습니다` : n ? '확인할 수 있는 항목은 모두 통과했습니다' : '확인 항목을 모두 통과했습니다'}</h2><p class="lead x">탈락한 항목이 있으면 주가가 싸도 '사세요'라고 하지 않습니다. 주의는 판정을 바꾸지는 않지만 살펴볼 항목입니다.${n ? ` 자료가 없어 확인하지 못한 것은 ${n}개입니다.` : ''}</p><div class="cols"><div class="col" data-l="확인 항목"><h3>확인 항목 <small>${ym(o.end)} 분기까지의 공시</small></h3><ul class="list ck pl">${o.checks.map(c => `<li><b class="st ${c.st}">${ST[c.st]}</b><span>${esc(c.name)}${c.text ? `<br><small>${esc(c.text)}</small>` : ''}</span></li>`).join('')}</ul></div><div class="col" data-l="틀릴 수 있는 이유"><h3>이 판정이 틀릴 수 있는 이유</h3><ul class="list pl one">${o.counter.filter(c => !(o.entry === 'buy' && c.text.startsWith('가장 걱정되는 점'))).map(c => `<li><span>${esc(c.text)}</span></li>`).join('')}</ul></div></div>`; },
    when: o => {
      // 나쁜 답이 풀리는 가격(engine/when.py back). 엔진이 그 주가로 다시 판정해 확인한 값만 온다
      const back = (to, ans, x) => { const near = px(x) === px(o.price), p2 = v => near ? v.toFixed(2) + '달러' : px(v); return { to, id: 'price', x, ans, what: `주가가 ${p2(x)} 아래로 내려오면`, now: p2(o.price), gap: `지금보다 ${sg(x / o.price - 1, Math.abs(x / o.price - 1) < .01 ? 1 : 0)}`, near: Math.abs(Math.log(x / o.price)) / .3, when: 'price', back: true }; };
      const B = o.back || [], W = [...o.when, ...B.filter(b => b.k === 'entry').map(b => back('careful', b.ans, b.x))], off = B.filter(b => b.k === 'holder').map(b => back('sell', b.ans, b.x)), at = { buy: 'buy', wait: 'careful', avoid: 'careful' }[o.entry], day = `${ymd(o.next).slice(6)}${o.next_guess ? '쯤' : ''} 실적`, first = [...W, ...off].filter(x => !x.both).sort((a, b) => a.near - b.near)[0] || W[0];
      const now = { buy: o.entry === 'buy' && ['지금 답: 사세요', `주가가 ${px(o.buy_px)} 아래에 있고 탈락한 항목이 없는 동안 이어집니다.`], careful: at === 'careful' && [`지금 답: ${ko(o)}`, o.entry === 'avoid' ? `주가가 ${px(o.avoid_px)} 위라 연 6.5% 수익도 기대하기 어렵습니다.` : o.why === 'moat' ? '가격은 맞고, 해자를 확인하는 일이 남았습니다.' : o.why === 'price' ? `주가가 ${px(o.buy_px)}과 ${px(o.avoid_px)} 사이에 있습니다.` : o.why === 'quality' ? '주가보다 확인 항목의 문제가 먼저 풀려야 합니다.' : '추정 오차가 커서 여유가 부족합니다.'], sell: o.holder !== 'hold' && [`지금 답: ${o.hchk ? '팔지 말지 확인 중' : HO[o.holder]}`, o.hchk || `주가가 ${px(o.rf_px)} 아래로 내려오면 '그대로 두세요'로 돌아갑니다.`] };
      const p3 = c => o.buy_px && o.avoid_px && o.rf_px ? `<dl class="p3 ${c}">${WAYN(o).map(([n, x]) => `<div><dt>${n}</dt><dd>${px(x)}</dd><dd>${x === o.buy_px && onlyPrice(o) || `지금보다 ${sg(x / o.price - 1, Math.abs(x / o.price - 1) < .01 ? 1 : 0)}`}</dd></div>`).join('')}</dl>` : '';
      const pend = ['none', 'old'].includes(o.read?.a);   // 아직 읽지 않은 회사는 다음 실적이 아니라 우리가 읽는 날 답이 정해진다
      const li = x => `<li><span>${esc(x.what)}</span><b>${esc(x.gap)}</b><small><i class="to">${esc(x.ans)}</i>지금 ${esc(x.now)}<i class="dt"> · </i><span class="nb">${x.when === 'price' ? '날마다 종가로 확인' : pend && (x.id === 'moat' || x.both && x.to === 'buy') ? (x.id === 'moat' ? '두 AI가 차례로 읽는 중' : '조건이 맞으면 어닝콜을 읽음') : day + '에서 확인'}</span></small></li>`;
      const col = (k, t, c) => { const L = W.filter(x => x.to === k), near = L.filter(x => x.near <= 6), S = near.length ? near : L.slice(0, 1), n = now[k]; return `<div class="col w ${c}${S.length + (n ? 1 : 0) > 4 ? ' big' : ''}" data-l="${t.slice(7)}"><h3>${t}</h3><ul class="list wl pl">${n ? `<li class="now"><span>${n[0]}</span><small>${n[1]}</small>${k === 'careful' ? p3('in') : ''}</li>` : ''}${S.map(li).join('') || (n ? '' : '<li><span>지금 자료로는 충족될 만한 조건이 없습니다.</span></li>')}</ul></div>`; };
      if (wide.matches) {   // 넓은 화면: 모든 회사가 같은 높이의 가격 자와 같은 높이의 세 칸. 줄은 가까운 것부터 AFTER.when이 넣는다
        const box = (k, t, c) => `<div class="col w ${c}" data-l="${t.slice(7)}"><h3>${t}</h3><ul class="list wl w2" data-k="${k}"></ul><button class="mo2" hidden></button></div>`;
        const P3 = o.buy_px && o.avoid_px && o.rf_px, A2 = [...W, ...off]; o.way = { L: Object.fromEntries(['buy', 'careful', 'sell'].map(k => { const L = A2.filter(x => x.to === k).sort((a, b) => a.near - b.near), n = L.filter(x => x.near <= 6); return [k, n.length ? n : L.slice(0, 1)]; })), now: Object.fromEntries(Object.entries(now).map(([k, n]) => [k, n ? `<li class="now"><span>${n[1]}</span><b>${n[0]}</b></li>` : '<li class="now"><span>지금 자료로는 충족될 만한 조건이 없습니다.</span></li>'])) };
        // 조건이 하나뿐인 칸은 아래 반에 이미 있는 근거를 붙인다: 해자 문장, 또는 그 가격에 샀을 때의 기대수익(기준 가격과 같을 때만)
        const why = x => { if (!x) return ''; if (x.what.includes('두 AI가 어닝콜을 읽고 모두 탄탄')) return o.read?.up && o.read.a !== 'solid' ? `<b>탄탄으로 바뀌려면</b><span>${esc(o.read.up)}.</span>` : ''; const e = x.id === 'price' && !x.both && [[o.avoid_px, IX.AVOID], [o.rf_px, IX.RF]].find(([p]) => p && Math.abs(x.x / p - 1) < .0005); return e ? `<b>기대수익 연 ${pc(e[1], e[1] === IX.AVOID ? 1 : 0)}</b><span>${px(x.x)}에 샀을 때</span>` : ''; };
        for (const k in o.way.L) { const L = o.way.L[k], w = L.length === 1 && why(L[0]); o.way.L[k] = L.map(li); if (w) o.way.L[k].push(`<li class="ev">${w}</li>`); }
        return `<h2>${farPx(o) && first.id === 'price' && first.near > 2 ? `주가만 내려서는 답이 바뀌기 어렵습니다. 가장 가까운 선도 ${esc(first.gap)}입니다` : `${esc(first.what)} "${esc(first.ans)}"로 바뀝니다`} <small>가장 가까운 조건${first.to === 'sell' ? ', 이미 갖고 있을 때' : ', 새로 살 때'}, 지금 ${esc(first.now)}</small></h2><div class="fit way">${P3 ? '<svg id="way" role="img" aria-label="주가에 따라 판정이 바뀌는 자리"></svg>' : '<p class="lead">이 회사는 판정이 바뀌는 가격을 계산할 자료가 부족합니다.</p>'}</div><div class="cols cw3">${box('buy', '이렇게 되면 사자', 'buy')}${box('careful', '이렇게 되면 조심하자', 'wait')}${box('sell', '이렇게 되면 팔자', 'avoid')}</div>`;
      }
      const size = ['buy', 'careful', 'sell'].map(k => { const L = W.filter(x => x.to === k), n = L.filter(x => x.near <= 6).length || Math.min(1, L.length); return n + (now[k] ? 1 : 0); }), big = size.map(n => n > 4);   // 줄이 많은 칸은 두 배로 넓혀 두 줄로 편다
      return `<h2>${farPx(o) && first.id === 'price' && first.near > 2 ? `주가만 내려서는 답이 바뀌기 어렵습니다. 가장 가까운 선도 ${esc(first.gap)}입니다` : `${esc(first.what)} "${esc(first.ans)}"로 바뀝니다`} <small>가장 가까운 조건${first.to === 'sell' ? ', 이미 갖고 있을 때' : ', 새로 살 때'}, 지금 ${esc(first.now)}</small></h2>${p3('top')}<p class="lead x">다른 조건이 그대로일 때 판정이 바뀌는 수치입니다. 굵은 숫자는 남은 차이입니다.</p><div class="cols cw" style="--g:${big.map(b => b ? '2.6fr' : '1fr').join(' ')}">${col('buy', '이렇게 되면 사자', 'buy')}${col('careful', '이렇게 되면 조심하자', 'wait')}${col('sell', '이렇게 되면 팔자', 'avoid')}</div>`;
    }
  };
  const AFTER = {
    score: () => {   // 한 화면에 다 들어가게: 왼쪽은 덧붙이는 말부터, 오른쪽은 설명, 팔 점수, 살 점수 순서로 뺀다. 이유 다섯과 '어디까지 믿어도 되나'는 늘 남긴다
      const b = $('.sc'), u = $('.w5'), g = $('.gs2'); const fit = () => { b.className = 'sc'; if (innerWidth < 1000) return; const L = () => [...u.children].some(li => li.firstElementChild.nextElementSibling.offsetHeight > li.clientHeight - 6) || u.scrollHeight > u.clientHeight + 1; const H = () => b.clientHeight; if (L()) b.classList.add('s1'); for (const c of ['k1', 'k2', 'k3', 'k4']) { if (g.offsetHeight + (g.offsetTop > u.offsetTop + 40 ? u.offsetHeight + 36 : 0) <= H()) break; b.classList.add(c); } };
      watch(b, fit); fit(); document.fonts?.ready.then(() => b.isConnected && fit());
    },
    price: o => fig($('#ruler'), (e, w) => ruler(e, w, o)), margin: o => fig($('#yrs'), (e, w, h) => years(e, w, o, h)),
    when: o => {   // 한 칸에 같은 높이로 두 줄까지. 안 들어가는 칸은 한 줄. 나머지는 단추를 누르면 같은 자리에서 바뀐다
      const U = $$('.w2'); if (!U.length) return; const h = $('#cb h2'); if (h.clientHeight > 44) $('small', h)?.remove(); if (h.clientHeight > 44) h.style.fontSize = '22px'; const at = {}, N = {};
      const put = u => { const k = u.dataset.k, n = N[k], L = o.way.L[k], P = Math.max(1, Math.ceil(L.length / n)), i = at[k] = Math.min(at[k] || 0, P - 1), b = u.nextElementSibling, left = L.length - (i + 1) * n; u.innerHTML = L.length ? L.slice(i * n, (i + 1) * n).join('') : o.way.now[k]; b.style.visibility = P < 2 ? 'hidden' : ''; b.textContent = P < 2 ? '' : left > 0 ? `조건 ${left}개 더 ›` : '‹ 가까운 조건부터'; b.onclick = () => { at[k] = left > 0 ? i + 1 : 0; put(u); }; };
      const bad = u => { const k = u.dataset.k, was = at[k]; let r = false; for (let i = 0; i < Math.max(1, Math.ceil(o.way.L[k].length / N[k])) && !r; i++) { at[k] = i; put(u); r = [...u.children].some(l => l.scrollHeight > l.clientHeight + 1); } at[k] = was; put(u); return r; };
      const EV = {}, mo = v => U.forEach(u => { u.nextElementSibling.hidden = !v; });   // 단추 자리는 세 칸이 함께 두거나 함께 뺀다(가로선 높이가 같게)
      const fitU = u => { const k = u.dataset.k, L = o.way.L[k]; if (EV[k]) L.push(EV[k]); EV[k] = 0; N[k] = 2; if (!bad(u)) return; if (L[1]?.includes('class="ev"')) EV[k] = L.pop(); N[k] = 1; put(u); };   // 근거가 안 들어가면 조건만 가운데에
      const more = () => U.some(u => o.way.L[u.dataset.k].length > N[u.dataset.k]), all = () => { mo(0); U.forEach(fitU); if (more()) { mo(1); U.forEach(fitU); } };
      watch(U[0].closest('.cols'), all); all(); $('#way') && fig($('#way'), (e, w) => way(e, w, o));
    },
    grow: o => { fig($('#gb'), (e, w, h) => gbars(e, w, h, o)); $('#roe') && fig($('#roe'), (e, w, h) => lineChart(e, w, (per === 'y' ? o.roes.filter((_, i) => (o.roes.length - 1 - i) % 4 === 0) : o.roes).map(r => [r[0].slice(0, 7), r[1] * 100]), v => v.toFixed(1) + '%', h)); },
    own: o => {
      let k = $('#mt [aria-pressed=true]').dataset.k, off, J = null; const f = v => (v >= 100 ? Math.round(v) : v.toFixed(1)) + '배', box = $('#band'), say = t => box.innerHTML = `<p class="none0">${t}</p>`;
      const go = () => { const x = o.own[k], F = k === 'pe' && J?.fwd; off?.(); if (J) off = bandChart(box, J, { kind: k }); $('#bn').textContent = J ? bandChart.note(J, k) : WHAT[k];
        $('#on').className = F && x.med ? 'nums n4' : 'nums'; $('#on').innerHTML = `<div><small>${NM[k]} (${k === 'pb' ? q1(o) : q4(o)})</small><b>${x.now ? f(x.now) : '적자'}</b></div>${F ? `<div><small>Fwd PER (다음 회계연도 추정)</small><b>${f(F.pe)}</b></div>` : ''}${x.med ? `<div><small>과거 중간값 (${x.since.slice(0, 4)}년부터)</small><b>${f(x.med)}</b></div><div><small>평소 범위 (가운데 60%)</small><b>${f(x.p20)}~${f(x.p80)}</b></div>` : '<div><small>기록이 3년보다 짧아 범위를 내지 않습니다</small></div>'}`; };
      $('#mt').onclick = e => { const x = e.target.closest('button'); if (!x) return; k = x.dataset.k; $$('#mt button').forEach(a => a.setAttribute('aria-pressed', a === x)); go(); };
      if (o.band) (bands[o.t] ||= fetch(`band/${o.t}.json`, { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); })).then(j => { if (box.isConnected) { J = j; go(); } }, () => { delete bands[o.t]; if (box.isConnected) say('차트 자료를 불러오지 못했습니다. 잠시 뒤 새로 고쳐 주세요.'); }); else say('과거 기록이 1년보다 짧아 차트를 그리지 않습니다.');
      go(); obs.push({ disconnect: () => off?.() });
    }
  };
  // 살 가격까지 내려와도 가격만으로는 '사세요'가 되지 않는 회사에 붙이는 말. 가격 하나로 답이 바뀌는 줄(engine/when.py)이 있거나 이미 사세요면 붙이지 않는다
  const onlyPrice = o => o.entry === 'buy' || (o.when || []).some(x => x.to === 'buy' && x.id === 'price' && !x.both) ? '' : o.why === 'moat' || (o.when || []).some(x => x.to === 'buy' && x.id === 'price') ? '어닝콜 확인도 필요' : '다른 조건도 필요';
  // 가격 하나만 맞아서는 살 수 없는 회사에는 '살 가격'이라고 쓰지 않는다. 순위, 가격, 이렇게 되면 세 탭이 모두 이 이름을 쓴다
  // 계산한 가격이 지금 주가의 3분의 1에도 못 미치면 아스트라와 다시 확인하는 중이라고 밝힌다(review/far_price)
  const farPx = o => !!o.buy_px && o.buy_px < o.price / 3, FAR = '이 가격은 다시 확인하는 중입니다';
  const LN = '가격이 맞는 선', line = o => o.entry === 'buy' || (o.when ? !onlyPrice(o) : o.rk === 'solid') ? '살 가격' : LN;   // 순위 줄에는 when이 없어 rk로 가린다
  // 가격 자의 세 이름. 마지막은 그 값을 넘으면 가진 사람에게 나올 답(engine.decide와 같은 식)
  const WAYN = o => { const b = new Set(o.checks.filter(c => c.ok === false).map(c => c.id)); return [[line(o), o.buy_px], ['비쌈', o.avoid_px], [!b.has('oneoff') && (b.has('growth') || b.has('margin')) ? '팔기' : '일부 줄이기', o.rf_px]]; };
  function way(el, w, o) {   // 주가가 어디까지 가면 판정이 바뀌는지 가로 한 줄로. 높이 110px은 모든 회사가 같다
    const P = o.live?.p ?? o.price, Q = WAYN(o).map(q => [q[1], q[0]]), a = Math.min(P, o.buy_px) * .72, b = Math.max(P, o.rf_px) * 1.3, X = v => (Math.log(v) - Math.log(a)) / (Math.log(b) - Math.log(a)) * w, x = Q.map(q => X(q[0])), N = X(P), y = 27, T = 28, bw = (o.when || []).find(q => q.id === 'price' && !q.both && (o.entry === 'buy' ? q.to === 'careful' && q.ans === KO.wait : q.to === 'buy')), g = bw?.x ? Math.min(x[0], X(bw.x)) : x[0], hx = (o.back || []).find(q => q.k === 'entry')?.x, hk = hx && hx < o.avoid_px * .995 ? X(hx) : x[1];   // hk~비쌈: 매출 기준이 바뀌어 판정을 보류하는 구간
    const more = onlyPrice(o), why = o.why === 'moat' ? '가격은 맞음, ' + (o.read && !['none', 'old'].includes(o.read.a) ? '어닝콜 확인은 통과 못 함' : '어닝콜은 아직 읽기 전') : ko(o), tw = why.length * 14 + 130, an = N + tw > w ? 'end' : 'start', tx = an === 'start' ? Math.max(0, N - 7) : Math.min(w, N + 7);
    const lb = x.map(v => Math.max(74, Math.min(w - 74, v))); for (let i = 1; i < 3; i++) lb[i] = Math.max(lb[i], lb[i - 1] + 156); if (lb[2] > w - 74) { lb[2] = w - 74; for (let i = 1; i >= 0; i--) lb[i] = Math.min(lb[i], lb[i + 1] - 156); }
    el.innerHTML = [[0, g, more ? 'wait' : 'buy'], [g, hk, 'wait'], ...(hk < x[1] - 1 ? [[hk, x[1], 'hold']] : []), [x[1], w, 'avoid']].map(z => `<rect x="${z[0]}" y="${y}" width="${Math.max(0, z[1] - z[0] - 2)}" height="${T}" rx="3" fill="var(--${z[2]})"/>`).join('') + `<path d="M${x[2]} ${y}V${y + T}" stroke="var(--bg)" stroke-width="2"/>`
      + Q.map((q, i) => `<path d="M${x[i]} ${y + T + 2}V${y + T + 6}L${lb[i]} ${y + T + 11}" fill="none" stroke="var(--sub)" stroke-width="1.5"/><text x="${lb[i]}" y="${y + T + 27}" font-size="16" font-weight="700" text-anchor="middle" style="fill:var(--ink)">${q[1]} ${px(q[0])}</text><text x="${lb[i]}" y="${y + T + 46}" font-size="14" text-anchor="middle" style="fill:var(--sub)">${!i && more ? more : i === 1 && hk < x[1] - 1 ? '회색은 판정 보류' : `지금보다 ${sg(q[0] / P - 1, Math.abs(q[0] / P - 1) < .01 ? 1 : 0)}`}</text>`).join('')
      + `<circle cx="${N}" cy="${y + T / 2}" r="9" fill="#15171a" stroke="#fff" stroke-width="3"/><path d="M${N} ${y - 5}V${y}" stroke="var(--ink)" stroke-width="2"/><text x="${tx}" y="16" text-anchor="${an}" font-size="17" font-weight="800" style="fill:var(--ink)">지금 ${px(P)}<tspan dx="10" font-size="15" font-weight="600">${why}</tspan></text>`;
  }
  function ruler(el, w, o) {
    const P = o.live?.p ?? o.price, a = Math.min(P, o.buy_px, o.buy_lo) * .8, b = Math.max(P, o.avoid_px) * 1.22, X = v => 2 + (Math.log(v) - Math.log(a)) / (Math.log(b) - Math.log(a)) * (w - 4), B = X(o.buy_px), A = X(o.avoid_px), N = X(P), y = 62, h = 34, an = x => x < 90 ? 'start' : x > w - 90 ? 'end' : 'middle', W = 'style="fill:var(--on)"';
    const near = w < 600 || Math.abs(A - B) < 160; el.setAttribute('height', near ? 158 : 138);
    el.innerHTML = `<rect x="0" y="${y}" width="${B}" height="${h}" fill="var(--on)" opacity=".96"/><rect x="${B}" y="${y}" width="${A - B}" height="${h}" fill="var(--on)" opacity=".45"/><rect x="${A}" y="${y}" width="${w - A}" height="${h}" fill="var(--on)" opacity=".18"/>
      <path d="M${X(o.buy_lo)} ${y + h + 7}H${X(Math.min(b, o.buy_hi))}" stroke="var(--on)" stroke-width="3" opacity=".75"/>
      <path d="M${N} ${y + h + 2}V34" stroke="var(--on)" stroke-width="3"/><path d="M${N} ${y}V${y + h}" stroke="var(--c)" stroke-width="3"/><circle cx="${N}" cy="34" r="6" fill="var(--on)"/>` + `<text x="${N}" y="20" font-size="19" font-weight="800" text-anchor="${an(N)}" ${W}>지금 ${px(P)}</text>`
      + (B > 130 ? `<text x="${12}" y="${y + 22}" font-size="15" font-weight="700" style="fill:var(--c)">${onlyPrice(o) ? '가격이 맞음' : '살 가격'}</text>` : '') + (w - A > 90 ? `<text x="${w - 10}" y="${y + 22}" font-size="15" font-weight="700" text-anchor="end" ${W}>비싼 가격</text>` : '')
      + `<text x="${B}" y="${y + h + 30}" font-size="15" font-weight="700" text-anchor="${an(B)}" ${W}>${px(o.buy_px)} (연 9%)</text><text x="${A}" y="${y + h + (near ? 52 : 30)}" font-size="15" font-weight="700" text-anchor="${an(A)}" ${W}>${px(o.avoid_px)} (연 6.5%)</text>`;
  }
  const qn = d => `${d.slice(2, 4)}.${+d.slice(5, 7)}`;   // 분기 이름: 26.10 = 2026년 10월에 끝난 분기
  const PAT = '<defs><pattern id="hp" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V6" stroke="var(--ink)" stroke-width="1.6" opacity=".35"/></pattern></defs>';
  function gbars(el, w, h, o) {
    const Y = per === 'y', n = w < 480 ? (Y ? 5 : 7) : Y ? 8 : 13, A = Y ? o.years.map((y, i, a) => i && a[i - 1].rev ? { l: y.end.slice(0, 4), v: y.rev / a[i - 1].rev - 1 } : null).filter(Boolean) : o.q.filter(q => q[2] != null).map(q => ({ l: qn(q[0]), v: q[2] })), D = A.slice(-n); if (Y && o.gs) o.gs.forEach((g, i) => D.push({ l: `+${i + 1}년`, v: g[1], lo: g[0], hi: g[2], e: 1 }));
    if (!D.length) { el.innerHTML = T(w / 2, h / 2, '1년 전과 비교할 기록이 없습니다', 'text-anchor="middle" style="fill:var(--sub)"'); return; }
    const V = D.map(d => d.v), srt = V.map(Math.abs).sort((a, b) => a - b), cap = Math.max(.1, srt[Math.floor((srt.length - 1) * .8)] * 2.2), hi = Math.min(cap, Math.max(.04, ...V, ...D.map(d => d.hi || 0))), lo = Math.max(-cap, Math.min(0, ...V, ...D.map(d => d.lo || 0))), P = v => 22 + (hi - Math.max(lo, Math.min(hi, v))) / (hi - lo) * (h - 52 - (lo < 0 ? 20 : 0)), cw = w / D.length, bw = Math.min(56, cw * .66), fs = cw < 46 ? 12 : 14, z = P(0), skip = i => cw < 34 && i % 2 !== (D.length - 1) % 2;
    el.innerHTML = PAT + `<path d="M0 ${z}H${w}" stroke="var(--rule)"/>` + D.map((d, i) => { const x = i * cw + cw / 2, y = P(d.v), up = d.v >= 0, t = d.e ? (up ? Math.min(y, P(d.hi)) : Math.max(y, P(d.lo))) : y, a = `text-anchor="middle" font-size="${fs}"`; return `<rect x="${x - bw / 2}" y="${Math.min(y, z)}" width="${bw}" height="${Math.max(1, Math.abs(z - y))}" ${d.e ? 'fill="url(#hp)" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 3"' : 'fill="var(--ink)"'}/>${d.e ? `<path d="M${x} ${P(d.lo)}V${P(d.hi)}" stroke="var(--mark)" stroke-width="3"/>` : ''}` + (skip(i) ? '' : `<text x="${x}" y="${up ? t - 7 : t + fs + 4}" ${a} fill="var(--ink)">${d.v >= 5 ? Math.round(1 + d.v) + '배' : cw < 46 ? (d.v < -.005 ? '−' : '') + Math.abs(d.v * 100).toFixed(0) + '%' : sg(d.v)}</text><text x="${x}" y="${h - 6}" ${a} fill="var(--sub)">${d.l}</text>`); }).join('');
  }
  function years(el, w, o, h) {
    const Q = o.only || per === 'q', n = Q ? (w < 600 ? 6 : 13) : w < 600 ? 5 : 8, H = Math.max(40, h - 202), F = (Q ? o.q.filter(q => q[1]).map(q => ({ l: qn(q[0]), r: q[1], m: q[3] })) : o.years.filter(y => y.rev).map(y => ({ l: y.end.slice(0, 4), r: y.rev, m: y.m }))).slice(-n), G = []; let r = o.rev, lo = r, hi = r;
    if (o.gs && !Q) o.gs.forEach((g, i) => { r *= 1 + g[1]; lo *= 1 + g[1] - .55 * (g[1] - g[0]); hi *= 1 + g[1] + .55 * (g[2] - g[1]); G.push({ l: `+${i + 1}년`, r, lo, hi, m: o.ms[i], e: 1 }); });
    const D = [...F, ...G], cw = w / D.length, bw = Math.min(64, cw * .66), mx = Math.max(...D.map(d => Math.max(d.r, Math.min(d.hi || 0, d.r * 1.8)))), Y = v => 46 + H - Math.min(1, v / mx) * H, ms = D.map(d => d.m).filter(x => x != null), a = Math.min(0, ...ms), b = Math.max(...ms, .05), M = v => H + 160 - (v - a) / (b - a) * 62, short = v => v >= 1e12 ? (v / 1e12).toFixed(1) + '조' : v >= 1e10 || v >= 1e9 ? Math.round(v / 1e8).toLocaleString() + '억' : (v / 1e8).toFixed(1) + '억', fs = w < 600 ? 13 : 14;
    
    el.innerHTML = PAT + D.map((d, i) => { const x = i * cw + cw / 2; return `<rect x="${x - bw / 2}" y="${Y(d.r)}" width="${bw}" height="${46 + H - Y(d.r)}" ${d.e ? 'fill="url(#hp)" stroke="var(--ink)" stroke-width="1.5" stroke-dasharray="4 3"' : 'fill="var(--ink)"'}/>${d.e ? `<path d="M${x} ${Y(d.lo)}V${Math.max(46, Y(d.hi))}" stroke="var(--mark)" stroke-width="3"/>` : ''}<text x="${Math.max(x, short(d.r).length * (cw < 44 ? 11 : fs) * .36)}" y="${(d.e ? Math.min(Y(d.r), Math.max(46, Y(d.hi))) : Y(d.r)) - 7}" text-anchor="middle" font-size="${cw < 44 ? 11 : fs}" fill="var(--ink)">${cw < 36 && i % 2 ? '' : short(d.r)}</text><text x="${x}" y="${H + 66}" text-anchor="middle" font-size="${fs}" fill="var(--sub)">${cw < 36 && /^\d{4}$/.test(d.l) ? '’' + d.l.slice(2) : d.l}</text>`; }).join('')
      + `<path d="${D.slice(0, F.length).map((d, i) => d.m == null ? '' : `${i && D[i - 1].m != null ? 'L' : 'M'}${i * cw + cw / 2} ${M(d.m)}`).join('')}" fill="none" stroke="var(--ink)" stroke-width="2.5"/>` + (G.length ? `<path d="M${(F.length - 1) * cw + cw / 2} ${M(F[F.length - 1].m ?? o.m)}${G.map((d, i) => `L${(F.length + i) * cw + cw / 2} ${M(d.m)}`).join('')}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-dasharray="4 4"/>` : '')
      + D.map((d, i) => d.m == null ? '' : `<circle cx="${i * cw + cw / 2}" cy="${M(d.m)}" r="4" fill="${d.e ? 'var(--bg)' : 'var(--ink)'}" stroke="var(--ink)" stroke-width="2"/>${cw < 60 && a < -1 && i % 2 || cw < 40 && i % 2 && i < D.length - 1 ? '' : `<text x="${Math.max(i * cw + cw / 2, pc(d.m).length * fs * .31)}" y="${M(d.m) - 10}" text-anchor="middle" font-size="${fs}" fill="var(--ink)">${pc(d.m)}</text>`}`).join('') + T(0, 14, Q ? '분기 매출 (달러)' : '매출 (4분기 합계, 달러)', 'style="fill:var(--sub)"') + T(0, H + 194, (Q ? '분기 ' : '4분기 합계 ') + (o.use === 'oi_a' ? '영업이익률' : '순이익률'), 'style="fill:var(--sub)"');
  }
  function lineChart(el, w, S, fmt, H) { // S: [[라벨, 값]]
    const V = S.map(s => s[1]).filter(v => v != null), srt = [...V].sort((a, b) => a - b), cap = srt[Math.floor(srt.length * .97)] * 1.25, hi = Math.min(Math.max(...V), Math.max(cap, V[V.length - 1] * 1.05)), lo = Math.min(...V), pad = (hi - lo) * .08 || 1, R = 90, X = i => i / (S.length - 1) * (w - R), Y = v => 14 + (hi + pad - Math.min(hi, v)) / (hi - lo + 2 * pad) * (H - 40);
    let d = '', up = 0; S.forEach((s, i) => { if (s[1] == null) { up = 0; return; } d += `${up ? 'L' : 'M'}${X(i).toFixed(1)} ${Y(s[1]).toFixed(1)}`; up = 1; });
    const li = S.length - 1, lv = S[li][1], yrs = []; S.forEach((s, i) => { if (i ? S[i - 1][0].slice(0, 4) !== s[0].slice(0, 4) : s[0].slice(5) === '01') yrs.push([i, s[0].slice(0, 4)]); }); const st = Math.ceil(yrs.length / (w < 600 ? 4 : 8)); 
    const ny = lv != null ? Y(lv) + 5 : 0;
    el.innerHTML = `<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="2.4" stroke-linejoin="round"/>` + (lv != null ? `<circle cx="${X(li)}" cy="${Y(lv)}" r="6.5" fill="var(--mark)"/>` + T(X(li) + 12, ny, fmt(lv), 'font-weight="800" style="fill:var(--markT)"') : '') + (Math.max(...V) > hi ? T(0, 12, '위쪽은 잘라서 표시 (최고 ' + fmt(Math.max(...V)) + ')', 'style="fill:var(--sub)"') : '') + yrs.filter((_, i) => i % st === 0).map(([i, y]) => T(X(i), H - 6, y, 'text-anchor="' + (X(i) < 20 ? 'start' : 'middle') + '" style="fill:var(--sub)"')).join('');
  }
  const ST = { pass: '통과', care: '주의', fail: '탈락', na: '모름' }, bands = {};
  const NM = { pe: 'PER', pb: 'PBR', ps: 'PSR' }, WHAT = { pe: '주가가 지난 4분기 순이익의 몇 배인가', pb: '주가가 지난 분기 말 자기자본의 몇 배인가', ps: '주가가 지난 4분기 매출의 몇 배인가' };

  // ── 찾기와 길잡이
  const inp = $('#find'), hits = $('#hits'); let sel = 0;
  const search = () => { const q = inp.value.trim().toLowerCase(), L = q ? [...IX.rows, ...(IX.fresh || [])].map(r => { const a = [r.t, r.n, r.e || '', r.w || ''].map(x => x.toLowerCase()); return [a[0] === q ? 0 : a[0].startsWith(q) || a[1].startsWith(q) ? 1 : a[1].includes(q) || a[2].includes(q) ? 2 : a[3].includes(q) ? 3 : 9, r]; }).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0]).slice(0, 12).map(x => x[1]) : []; sel = Math.min(sel, Math.max(0, L.length - 1)); hits.innerHTML = L.map((r, i) => `<button role="option" aria-selected="${i === sel}" data-t="${esc(r.t)}"><span><b>${esc(r.n)}</b> <small>${esc(r.t)} ${esc(r.w || '')}</small></span><span class="tag ${r.entry || 'none'}">${KO[r.entry || 'none']}</span></button>`).join('') || (q ? `<p style="padding:12px 14px" class="s">찾는 회사가 없습니다. 지금은 미국 상장사 ${IX.rows.length}곳을 봅니다.</p>` : ''); inp.setAttribute('aria-expanded', !!L.length); };
  const pick = t => { hits.innerHTML = ''; inp.value = ''; inp.blur(); location.hash = t.toLowerCase(); };
  inp.oninput = () => { sel = 0; if (IX) search(); };
  inp.onkeydown = e => { const B = $$('button', hits); if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(0, Math.min(B.length - 1, sel + (e.key === 'ArrowDown' ? 1 : -1))); search(); $('[aria-selected=true]', hits)?.scrollIntoView({ block: 'nearest' }); } else if (e.key === 'Enter' && B[sel]) pick(B[sel].dataset.t); else if (e.key === 'Escape') hits.innerHTML = ''; };
  hits.onclick = e => { const b = e.target.closest('button'); if (b) pick(b.dataset.t); }; document.addEventListener('pointerdown', e => { if (!e.target.closest('.find')) hits.innerHTML = ''; });
  const key = () => decodeURIComponent(location.hash.replace(/^#\/?/, '')).toUpperCase().replace('.', '-');
  const route = () => { clear(); lw?.stop(); lw = null; const k = key(), v = !k ? 'rank' : k === 'MAP' ? 'map' : k === 'TRUST' ? 'trust' : 'co'; document.body.dataset.v = v; $$('nav a').forEach(a => a.toggleAttribute('aria-current', a.dataset.v === v)); $('#foot').textContent = v === 'rank' ? `${ymd(IX.price_d)} 종가. 점 하나가 회사 하나. 속이 빈 점은 가격은 맞지만 확인할 것이 남은 회사. 가격이 맞는 선은 매년 9%의 수익을 기대할 수 있는 가장 높은 가격. 점수가 높다고 더 오르는 것은 아닙니다.` : `주가 ${ymd(IX.price_d)} 종가. 추정은 틀릴 수 있고 투자 결정과 책임은 본인에게 있습니다.`; ({ rank, map, trust, co: () => company(k) })[v](); };
  addEventListener('hashchange', route); wide.addEventListener('change', () => { if (document.body.dataset.v === 'rank') draw(); }); slim.addEventListener('change', () => IX && route()); document.fonts?.ready.then(() => { pack = null; if (IX && document.body.dataset.v === 'rank') draw(); });
  addEventListener('keydown', e => { if (e.target.closest('input') || document.body.dataset.v !== 'co') return; const a = $$('.pn > *')[e.key === 'ArrowLeft' ? 0 : e.key === 'ArrowRight' ? 1 : 9]; if (a?.href) location.hash = a.hash; });
  addEventListener('claude:export', e => { if ($('#tb')) e.detail.setRows('#tb', list().map(r => ({ 순위: r.rb ?? '', 회사: r.n, 티커: r.t, 판정: KO[r.entry || 'none'], '살 점수': r.sb ?? '', '팔 점수': r.ss ?? '', 기대수익률: r.er == null ? '' : pc(r.er, 1), '현재 주가': r.price || '', '가격이 맞는 선': r.buy_px || '' }))); });
  fetch('index.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json(); }).then(j => { IX = j; foot(); route(); }).catch(() => { main.innerHTML = '<div class="pane solo"><div><h1>자료를 불러오지 못했습니다</h1><p class="lead">잠시 뒤 새로 고쳐 주세요.</p></div></div>'; });
}
