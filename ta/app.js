{
const $ = (s, el = document) => el.querySelector(s), main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const LIGHT = {buy: 'go', wait: 'slow', edge: 'slow', avoid: 'stop'}, OWN = {buy: 'go', wait: 'go', edge: 'slow', avoid: 'stop'};
const LETTER = {B: 'go', W: 'slow', E: 'slow', A: 'stop'};
const keep = {get(k, d) { try { return JSON.parse(localStorage.getItem('ta.' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('ta.' + k, JSON.stringify(v)) } catch {} }};
const won = t => /\.K[SQ]$/.test(t);
const usd = (v, t) => won(t) ? Math.round(v).toLocaleString('ko-KR') + '원' : '$' + (v < 1000 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US'));
const sgn = (v, d = 1) => (Math.abs(v).toFixed(d) == 0 ? '' : v > 0 ? '+' : '−') + Math.abs(v).toFixed(d) + '%';
const day = s => { const [, m, d] = s.split('-'); return `${+m}월 ${+d}일` };
const word = s => esc(s).replace(/파는 선/g, '파는 가격');
const p0 = v => Math.round(v * 100) + '%';
let chart, IX0, Q = {}, IX, EV, TP, TM, SPY, S, held = new Set(keep.get('held', [])), own = false, wake = () => {}, light = '', filt = [keep.get('filt', 'all')].map(f => 'nte'.includes(f) ? f : 'all')[0], seq = 0;
const NM = {SPY: 'S&P500 ETF', VOO: '뱅가드 S&P500', VTI: '뱅가드 미국 전체', IBIT: '비트코인 ETF', SOXX: '아이셰어즈 반도체', XLI: '산업재 ETF', XLP: '필수소비재 ETF', XLU: '유틸리티 ETF', TM: '도요타자동차', BHP: 'BHP', HPE: 'HP 엔터프라이즈', FOX: '폭스 B', NWS: '뉴스코프 B', H: '하얏트 호텔', S: '센티넬원', FIS: '피델리티 내셔널 정보'};   // 영어 이름이 길어 잘리던 ETF와 한국 이름이 없던 회사
const rowOf = r => { const z = Object.fromEntries(IX.cols.map((c, i) => [c, r[i]])); if (NM[z.t]) z.name = NM[z.t];      // 반올림하면 지금 값과 같아 보이는 경계는 1센트 떨어뜨려 적는다
  const side = {gate: z.state === 'buy' ? -1 : 1, sell: z.state === 'avoid' ? 1 : -1, cut: -1, peak: 1}; if (!won(z.t)) for (const k in side) if (z[k] && usd(z[k], z.t) === usd(z.close, z.t) && !(k === 'gate' && !z.door && z.close >= z.gate)) z[k] = z.close + side[k] * .01;
  const b = IX.live && !IX.live.done && base(z.t); return b ? ACT.mark(z, b) : z };
/* 미국 장이 끝나는 한국 시각: 여름 5시, 겨울 6시 */
const shut = () => { const h = z => +new Date().toLocaleString('en-US', {timeZone: z, hour: 'numeric', hourCycle: 'h23'}); return `한국 새벽 ${(h('Asia/Seoul') - h('America/New_York') + 24) % 24 - 8}시` };
let bases, baseOf; const base = t => { if (baseOf !== IX0) { baseOf = IX0; bases = new Map(IX0.rows.map(r => [r[0], r])) } const r = bases.get(t); return r && Object.fromEntries(IX0.cols.map((c, i) => [c, r[i]])) };
const json = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(r.status); return r.json() });

/* 괄호, 따옴표, 쉼표, % 옆에서 줄이 갈라지지 않게 붙이는 글자(U+2060)를 넣는다. 띄어쓰기에서는 그대로 갈라진다 */
const JOIN = /(?<=[^\s\u2060])(?=["'()%,.])(?!^)|(?<=["'()%,.])(?=[^\s\u2060])/g, glue = n => { if (n.nodeType === 3) { if (n.parentElement && !n.parentElement.closest('svg,script,style')) { const s = n.data.replace(JOIN, '\u2060').replace(/(\d)\u2060([.,])\u2060(\d)/g, '$1$2$3').replace(/S&P 500/g, 'S&P\u00a0500'); if (s !== n.data) n.data = s } } else if (n.nodeType === 1 && !/^(svg|INPUT)$/.test(n.tagName)) n.childNodes.forEach(glue) };
new MutationObserver(L => L.forEach(m => m.type === 'characterData' ? glue(m.target) : m.addedNodes.forEach(glue))).observe(main, {childList: true, subtree: true, characterData: true});

/* ── 화면 틀: 스크롤 없이 한 화면에 담고, 넘치는 것은 탭과 쪽으로 나눈다 ── */
const wideNow = matchMedia('(min-width:1000px)'), roomy = matchMedia('(min-width:1000px),(min-width:700px) and (min-height:900px)'), phone = matchMedia('(max-width:600px),(max-width:999px) and (max-height:559px)');   // 휴대폰은 한 화면에 눌러 담지 않고 쪽을 밀어 읽는다
let eyes = [];
const watch = (el, fn) => { const o = new ResizeObserver(fn); o.observe(el); eyes.push([el, o]) };
const sweep = all => { eyes = eyes.filter(([el, o]) => all || !el.isConnected ? (o.disconnect(), false) : true) };
const tabs = (root, name, list) => {                       // list: [이름, HTML, 그린 뒤 할 일]
  root.innerHTML = `<div class="tabs" role="tablist">${list.map(([l], i) => `<button type="button" role="tab" id="tab${i}" aria-controls="panel">${l}</button>`).join('')}</div><div class="panel" id="panel" role="tabpanel"></div>`;
  const B = [...root.querySelectorAll('.tabs button')], P = $('.panel', root);
  const open = i => { B.forEach((b, j) => { b.setAttribute('aria-selected', i === j); b.tabIndex = i === j ? 0 : -1 }); P.setAttribute('aria-labelledby', 'tab' + i); keep.set('tab.' + name, list[i][0]); const tb = B[i].parentNode; tb.scrollLeft = B[i].offsetLeft - tb.offsetLeft - (tb.clientWidth - B[i].offsetWidth) / 2; P.innerHTML = list[i][1]; P.scrollTop = 0; sweep(); list[i][2]?.(P) };
  B.forEach((b, i) => { b.onclick = () => { open(i); if (phone.matches && P.getBoundingClientRect().top < 0) P.scrollIntoView({block: 'start'}) }; b.onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (d) { const j = (i + d + B.length) % B.length; open(j); B[j].focus() } } });
  const at = l => list.findIndex(x => x[0] === l), again = () => open(Math.max(0, at(keep.get('tab.' + name, ''))));
  again(); return {again, to: l => open(at(l))};
};
const paged = {};                                          // 장중에 다시 그려도 보던 쪽을 지킨다
const pages = (box, items, h, colw = 1e9, memo = '', bar = 52) => {   // 들어갈 만큼만 보이고 나머지는 쪽 넘김
  let p = paged[memo] || 0, was = '';
  const lay = () => {
    const gap = 48, cols = Math.max(1, Math.floor((box.clientWidth + gap) / (colw + gap))), fit = H => Math.max(1, Math.floor(H / h)) * cols, H = box.clientHeight;
    const roll = phone.matches, per = roll ? (h > 80 ? 8 : 10) * cols : fit(H) >= items.length ? fit(H) : fit(H - bar), n = Math.ceil(items.length / per); p = Math.max(0, Math.min(p, n - 1)); if (memo) paged[memo] = p;
    const key = [cols, per, p, n > 1 && !roll ? H : 0].join(); if (key === was) return; was = key;
    box.innerHTML = `<div class="pg" style="grid-template-columns:repeat(${cols},minmax(0,1fr));grid-auto-rows:${roll ? `minmax(${h}px,auto)` : n > 1 ? Math.max(h, Math.min(h * 1.5, Math.floor((H - bar) / (per / cols)))) : h}px">${items.slice(p * per, (p + 1) * per).join('')}</div>${n > 1 ? `<div class="pn"><button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span aria-live="polite">${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button></div>` : ''}`;
    box.querySelectorAll('.pn button').forEach(b => b.onclick = () => { p += +b.dataset.g; lay(); ($(`[data-g="${b.dataset.g}"]:not([disabled])`, box) || $('.pn button:not([disabled])', box))?.focus({preventScroll: phone.matches}); if (phone.matches) box.scrollIntoView({block: 'start'}) });
  };
  if (phone.matches) lay(); watch(box, lay);
};

/* 넓은 화면의 공통 틀: 제목 줄 84px(제목, 설명, 오른쪽에 쪽 넘김이나 답의 수)과 본문. 모든 탭이 같은 선에서 시작하고 끝난다(석스님 2026-12-24) */
const frame = (t, sub, right, body, cls = '') => `<div class="hdr"><div><h2>${t}</h2><p class="sub">${sub}</p></div><div class="hdx">${right}</div></div><div class="bd ${cls}">${body}</div>`;
const pager = '<div class="pn" data-pn></div>';
/* 틀 안의 목록: 정한 줄 수로 높이를 똑같이 나눠 끝선까지 채운다. 낮은 화면에서만 줄을 줄인다. host는 쪽 넘김이 들어갈 자리 */
const grid = (box, items, {cols = 1, rows = 5, min = 48, host, memo = '', floor = 3}) => {
  let p = paged[memo] || 0, was = '';
  const lay = () => {
    const H = box.clientHeight; if (!H) return; const r = Math.max(1, Math.min(rows, Math.floor(H / min))), per = r * cols, n = Math.ceil(items.length / per) || 1; p = Math.max(0, Math.min(p, n - 1)); if (memo) paged[memo] = p;
    const key = [r, p].join(); if (key === was) return; was = key;
    const k = n > 1 ? r : Math.max(Math.min(r, floor), Math.ceil(items.length / cols));   // 한 쪽뿐이면 줄을 늘려 채운다
    box.innerHTML = `<div class="pg gd" style="--cols:${cols};grid-template-columns:repeat(${cols},minmax(0,1fr));grid-template-rows:repeat(${k},minmax(0,1fr))">${items.slice(p * per, (p + 1) * per).join('')}</div>`;
    if (!host) return; host.innerHTML = n > 1 ? `<button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span aria-live="polite">${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button>` : '';
    host.querySelectorAll('button').forEach(b => b.onclick = () => { p += +b.dataset.g; lay(); ($(`[data-g="${b.dataset.g}"]:not([disabled])`, host) || $('button:not([disabled])', host))?.focus() });
  };
  watch(box, lay);
};

const LEAN = {'1': ['up', '▲ 오름'], '0': ['mid', '중립'], '-1': ['down', '▼ 내림']};
const tally = Q => { const cnt = d => Q.filter(x => x.dir === d).length;
  return `<div class="tally" role="img" aria-label="오름 ${cnt(1)}개, 중립 ${cnt(0)}개, 내림 ${cnt(-1)}개">${[1, 0, -1].map(d => cnt(d) ? `<span class="${LEAN[d][0]}" style="flex:${cnt(d)}">${LEAN[d][1]} ${cnt(d)}</span>` : '').join('')}</div><p class="sub">참고용입니다. 판정에는 200일 평균과 1년 흐름만 쓰입니다.</p>` };

/* ── 찾기 ── */
const q = $('#q'), hits = $('#hits'); let sel = 0, found = [];
const search = s => {
  s = s.trim().toUpperCase().replace(/\s+/g, ''); if (!s) return [];
  const rank = r => { const t = r[0], n = (r[1] + '').toUpperCase().replace(/\s+/g, ''), e = (r[2] + '').toUpperCase().replace(/\s+/g, '');
    return t === s ? 0 : n === s ? 1 : t.startsWith(s) ? 2 : n.startsWith(s) ? 3 : e.startsWith(s) ? 4 : n.includes(s) || e.includes(s) ? 5 : 9 };
  return IX.rows.map(r => [rank(r), r]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0] || a[1][0].length - b[1][0].length).slice(0, 7).map(x => x[1]);
};
const list = () => {
  hits.hidden = !found.length; q.setAttribute('aria-expanded', !hits.hidden);
  hits.innerHTML = found.map((r, i) => `<li role="option" id="h${i}" data-t="${esc(r[0])}" aria-selected="${i === sel}"><i class="dot ${LIGHT[r[3]]}"></i><b>${esc(r[1] === r[0] ? r[2] || r[0] : r[1])}</b><span>${esc(r[0])}</span></li>`).join('');
  found.length ? q.setAttribute('aria-activedescendant', 'h' + sel) : q.removeAttribute('aria-activedescendant');
};
const close = () => { found = []; list() };
const go = t => { close(); q.value = ''; q.blur(); location.hash = t };
q.addEventListener('input', () => { if (!IX) return; found = search(q.value); sel = 0; list() });
q.addEventListener('keydown', e => {
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + found.length) % (found.length || 1); list() }
  if (e.key === 'Escape') close();
});
q.addEventListener('blur', () => setTimeout(close, 150));
hits.addEventListener('pointerdown', e => { const li = e.target.closest('li'); if (li) { e.preventDefault(); go(li.dataset.t) } });
$('#find').addEventListener('submit', e => { e.preventDefault(); if (!IX) return; const s = q.value.trim(); if (!s) return; const r = found[sel] || search(s)[0]; go(r ? r[0] : s.toUpperCase().replace(/[^A-Z0-9.\-]/g, '') || 'board') });

/* ── 종목 ── */
const CHECK = n => [
  [n.checks[0], '200일 평균 위에 있다', sgn((n.close / n.sma200 - 1) * 100)],
  [n.checks[1], '200일 평균이 오르고 있다', '한 달 ' + sgn(n.slope200 * 100)],
  [n.checks[2], '1년 흐름이 상승세다', sgn(n.mom * 100, 0)],
  [n.checks[3], '1년 최고가에서 15% 이내다', sgn((n.close / n.high252 - 1) * 100)]];

/* 네 조건의 자리: 기준선에서 얼마나 떨어져 있나. 칸 끝을 넘는 값은 끝에 붙인다 */
const GAUGE = n => [['200일 평균보다', (n.close / n.sma200 - 1) * 100, 0, -50, 50], ['200일 평균이 한 달 동안', n.slope200 * 100, 0, -10, 10], ['주가가 1년 동안', n.mom * 100, 0, -100, 100], ['1년 최고가보다', (n.close / n.high252 - 1) * 100, -15, -60, 0]];
const gauges = n => `<ul class="gau">${CHECK(n).map(([ok, a, b], i) => { const [w, v, cut, lo, hi] = GAUGE(n)[i], X = x => (Math.min(hi, Math.max(lo, x)) - lo) / (hi - lo) * 100, p = X(v), c = X(cut);
  return `<li class="${ok ? 'y' : 'n'}"><i aria-label="${ok ? '맞음' : '아님'}">${ok ? '✓' : '✕'}</i><b>${a}</b><span>${w} <strong>${i === 1 ? b.replace('한 달 ', '') : b}</strong></span><div class="g"><u style="left:${Math.min(p, c)}%;width:${Math.abs(p - c)}%"></u><s style="left:${c}%"></s><em style="left:${p}%"></em></div><div class="ge"><span>${sgn(lo, 0)}</span><span style="left:${c}%">기준 ${cut ? sgn(cut, 0) : '0%'}</span><span>${hi ? sgn(hi, 0) : ''}</span></div></li>` }).join('')}</ul>`;
/* 점 100개 가운데 몇 개 */
const dots100 = (v, c, cols = 10, plan = 0, say) => { const k = plan ? Math.floor(v * 100 + 1e-6) : Math.round(v * 100), part = plan ? v * 100 - k : 0, rows = 100 / cols; return `<svg class="d100 ${c}" viewBox="0 0 ${cols} ${rows}" role="img" aria-label="${say || `100번 중 ${k}번`}">${Array.from({length: 100}, (_, i) => `<circle cx="${i % cols + .5}" cy="${Math.floor(i / cols) + .5}" r="${i >= k && i < plan ? '.33' : '.38'}"${i < k ? ' class="y"' : i < plan ? ' class="p"' : ''}/>`).join('')}${part > .05 ? `<circle cx="${k % cols + .5}" cy="${Math.floor(k / cols) + .5}" r=".38" class="y" style="clip-path:inset(0 ${((1 - part) * 100).toFixed(0)}% 0 0)"/>` : ''}</svg>` };
let openRuler = false;                                     // 가격 자는 접어 두고 누르면 편다(석스님 2026-12-24 "한 줄로 간단하게")
const stock = async t => {
  const my = ++seq; let o;
  try { o = await json(`data/t/${encodeURIComponent(t)}.json`) } catch (e) {
    if (my !== seq) return;
    const why = IX.failed[t], near = search(t).slice(0, 4);
    main.innerHTML = `<section class="page miss"><h2>${esc(t)}: ${why ? '아직 판정할 수 없습니다' : '목록에 없는 종목입니다'}</h2><p class="sub">${esc(why || '미국 대형주와 관심 종목을 매일 판정합니다. 티커를 다시 확인해 보세요.')}</p>${near.length ? `<div class="gap">${near.map(item).join('')}</div>` : ''}</section>`; return;
  }
  if (!SPY) SPY = await json('data/t/SPY.json').then(x => x.chart).catch(() => null);
  if (my !== seq) return;
  document.title = `${o.subject.name} 타점`;
  const base = o; let n = o.detail.numbers, T, z;
  own = held.has(t);
  const bare = () => ({t, name: o.subject.name, state: n.state, close: n.close, sell: n.sell, gate: n.floor || Math.max(n.need || 0, n.sell), door: n.state === 'buy' || n.earliest === 1, early: n.earliest, vol: .02, stage: o.detail.trend?.stage, cut: o.detail.trend?.cut, peak: o.detail.trend?.peak});
  const place = () => { const r = (o.live && !o.live.plain && taLive.board(IX0, Q)?.rows || IX0.rows).find(r => r[0] === t); z = {...(r ? rowOf(r) : bare()), own} };
  /* 맨 위: 갖고 있지 않은 사람과 가진 사람의 할 일을 한 그림에. 바늘 아래 칸이 지금 할 일이다 */
  const hero = () => {
    const {px, chg} = o.live || {px: n.close, chg: n.chg}, el = $('.top'), row = IX0.rows.find(r => r[0] === t), full = (row && row[1] === t ? row[2] : row?.[1]) || o.subject.name, k = o.detail.trend?.market, was = o.live?.was; place();
    el.innerHTML = `<div class="hd"><h1>${esc(full)}${full === t ? '' : ` <small>${esc(t)}</small>`}</h1><p class="px"><b>${usd(px, t)}</b><span class="${chg > 0 ? 'rise' : chg < 0 ? 'fall' : ''}">${chg > 0 ? '▲' : chg < 0 ? '▼' : ''} ${sgn(chg * 100, 2)}</span></p><p class="at">${o.live && !o.live.plain ? `${o.live.done ? '오늘 종가' : '한국 시각 ' + taLive.clock(o.live.at) + ' 시세'}로 낸 답. ${was ? `<b>어제는 "${was[+(own || !!z.freshSell)]}"였습니다.</b>` : '어제와 답이 같습니다.'}` : `${day(o.inputs[0].as_of)} 종가로 내린 판단`}</p><button type="button" id="mine" aria-pressed="${own}">${own ? '✓ 내 종목' : '내 종목에 추가'}</button></div><div class="one">${ACT.one(z, k && !k.on)}</div><div class="full" hidden></div>`;
    $('#mine').onclick = () => { own = !own; own ? held.add(t) : held.delete(t); keep.set('held', [...held]); draw(); $('#mine').focus() };
    const b = $('.full', el), x = $('.more', el), put = () => { b.hidden = !openRuler; x.setAttribute('aria-expanded', openRuler); x.textContent = openRuler ? '접기 ▴' : '가격별로 보기 ▾'; if (openRuler) ACT.full(b, z, ACT.words(z, k && !k.on)) };
    x.onclick = () => { openRuler = !openRuler; put() }; put(); watch(b, () => openRuler && ACT.full(b, z, ACT.words(z, k && !k.on)));
  };
  const list = () => {
    const sc = o.scores?.buy, g = o.detail.trend, Q = seoksChart.reads(o, SPY), L = [['차트', '<div class="ck"></div>', P => { chart?.destroy(); chart = seoksChart($('.ck', P), o, {size: 'full', tuck: true, spy: SPY, gate: () => { const q = ACT.zones(z, true); return {gate: z.gate, door: z.door, cut: q.Z.length === 3 && q.at === 2 ? z.cut : 0} }}) }], ...(g ? TR.list(o, roomy.matches, SPY, CHECK(o.detail.numbers)) : []),
      ...(sc ? [['점수', scored(o)]] : []),
      ['지표', `${tally(Q)}<div class="fill"></div>`, P => { const X = Q.map(x => `<div class="ind"><b>${x.name}</b><span class="lean ${LEAN[x.dir][0]}">${LEAN[x.dir][1]}</span><em>${x.value}</em><p>${x.say}</p></div>`); if (!roomy.matches) return pages($('.fill', P), X, 96, 340); const cols = wideNow.matches && innerWidth > innerHeight ? 4 : 2, rows = Math.ceil(X.length / cols), left = rows * cols - X.length; if (left) X.push(X.pop().replace('class="ind"', `class="ind" style="grid-column:span ${left + 1}"`)); grid($('.fill', P), X, {cols, rows, min: 40, floor: rows}) }],
      ...(roomy.matches ? [['이유와 주문', `<div class="wo"><section><h2>${own ? '새로 산다면 ' : ''}왜 "${COLOR[LIGHT[n.state]]}"인가</h2><p class="sub">판정은 기술적 분석만으로 합니다. 네 가지가 모두 맞으면 BUY, 종가가 200일 평균보다 3% 넘게 낮으면 위험, 그 밖에는 HOLD입니다.</p>${gauges(n)}</section><section><h2>주문은 이렇게</h2><ol class="how">${how(n, t)}</ol></section></div>`]] : [
      ['이유와 주문', `<h2>${own ? '새로 산다면 ' : ''}왜 "${COLOR[LIGHT[n.state]]}"인가</h2><ul class="chk">${CHECK(n).map(([ok, a, b]) => `<li class="${ok ? 'y' : 'n'}"><i aria-label="${ok ? '맞음' : '아님'}">${ok ? '✓' : '✕'}</i><b>${a}</b><span>${b}</span></li>`).join('')}</ul><p class="sub gap wd">판정은 기술적 분석만으로 합니다. 네 가지가 모두 맞으면 BUY, 종가가 200일 평균보다 3% 넘게 낮으면 위험, 그 밖에는 HOLD입니다.</p><h2 class="gap">주문은 이렇게</h2><ol class="how">${how(n, t)}</ol>`]]),
            ['과거', `<h2>"${COLOR[LIGHT[n.state]]}"이던 종목은 그 뒤 어땠나</h2>${past(n)}`]];
    if (n.state === 'buy') L.push(['수량', `<h2>${own ? '더 산다면 몇 주' : '몇 주를 살까'}</h2><div class="calc"><label for="cash">투자할 수 있는 돈 (${won(t) ? '원' : '달러'})<input id="cash" inputmode="numeric" value="${esc(keep.get('cash', won(t) ? '10000000' : '10000'))}"></label><label for="lose">감수할 수 있는 손실 비율 (%)<input id="lose" inputmode="decimal" value="${esc(keep.get('lose', '1'))}"></label><label for="at">매수 가격<input id="at" inputmode="decimal" value="${(o.live?.px || n.close).toFixed(won(t) ? 0 : 2)}"></label></div><p class="out" id="out" aria-live="polite"></p><div class="qty" id="qty"></div>`, () => { ['cash', 'lose', 'at'].forEach(i => $('#' + i).addEventListener('input', calc)); calc() }]);
    const h = o.detail.history || [];
    if (h.length > 1) L.push(['기록', `<h2 class="hp">이 규칙대로 했다면${roomy.matches ? pager : ''}</h2><p class="sub">${h[0].buy.slice(0, 4)}년부터 ${h.length}번 사서 ${h.filter(x => x.ret > 0).length}번 수익을 냈습니다. 한 종목의 기록은 표본이 적어 참고만 하세요.${roomy.matches ? ` 가로 막대는 ${h[0].buy.slice(0, 4)}년부터 지금까지 가운데 갖고 있던 기간이고, 초록은 이익, 빨강은 손실입니다.` : ''}</p><div class="fill"></div>`, P => { const yr = d => +d.slice(0, 4) + (+d.slice(5, 7) - 1) / 12 + +d.slice(8, 10) / 372, a = yr(h[0].buy), b = yr(o.inputs[0].as_of), X = d => (yr(d) - a) / (b - a) * 100, rows = h.slice().reverse().map(x => `<p class="trade"><span>${x.buy}</span><span>${x.sell || '보유 중'}</span><span>${x.days}거래일</span>${roomy.matches ? `<i class="when ${x.ret > 0 ? 'go' : 'stop'}"><s></s><u style="left:${X(x.buy)}%;width:${(x.sell ? X(x.sell) : 100) - X(x.buy)}%"></u></i>` : ''}<b>${sgn(x.ret * 100)}</b></p>`); roomy.matches ? grid($('.fill', P), rows, {rows: 12, min: 44, floor: 1, host: $('[data-pn]', P), memo: 'log'}) : pages($('.fill', P), rows, 46) }]);
    const calc = () => {
      const v = i => parseFloat($('#' + i).value.replace(/,/g, '')), cash = v('cash'), lose = v('lose'), at = v('at'), out = $('#out'), box = $('#qty'); box.innerHTML = '';
      if (!(cash > 0 && lose > 0 && at > 0)) return out.textContent = '세 칸에 숫자를 넣어 주세요.';
      keep.set('cash', $('#cash').value); keep.set('lose', $('#lose').value);
      const sell = n.sell; if (at <= sell) return out.textContent = `파는 가격 ${usd(sell, t)}보다 낮은 가격입니다. 이 가격이면 이미 상승세가 꺾인 뒤입니다.`;
      const byRisk = Math.floor(cash * lose / 100 / (at - sell)), byCash = Math.floor(cash / at), k = Math.min(byRisk, byCash);
      const many = l => Math.min(Math.floor(cash * l / 100 / (at - sell)), byCash), top = Math.max(1, ...[.5, 1, 2, 3].map(many)), full = Math.max(cash, 1), b1 = (l, x, m, e, c) => `<li class="on ${c}"><span>${l}</span><div class="tk"><s></s>${x > 0 ? `<u style="width:${Math.min(100, x / m * 100)}%"></u>` : ''}</div><em>${e}</em></li>`;
      box.innerHTML = `<section><h3>투자할 돈 ${usd(cash, t)} 가운데</h3><ul class="bars">${b1('사는 데 쓰는 돈', k * at, full, usd(k * at, t), 'k1')}${b1('남는 돈', cash - k * at, full, usd(cash - k * at, t), 'k0')}${b1('잃을 수 있는 돈', k * (at - sell), full, usd(k * (at - sell), t), 'stop')}</ul></section><section><h3>감수할 손실을 바꾸면</h3><ul class="bars">${[.5, 1, 2, 3].map(l => b1(`${l}%까지`, many(l), top, `${many(l).toLocaleString()}주`, 'k1')).join('')}</ul></section>`;
      out.textContent = k < 1 ? (byCash < 1 ? '이 돈으로는 한 주도 살 수 없습니다.' : `한 주만 사도 파는 가격까지 ${usd(at - sell, t)}를 잃어 정한 한도 ${usd(cash * lose / 100, t)}를 넘습니다.`) : `${k.toLocaleString()}주, ${usd(k * at, t)}어치입니다. 파는 가격까지 내려가면 약 ${usd(k * (at - sell), t)}를 잃습니다.${byCash < byRisk ? ' 가진 돈이 한도입니다.' : ''}`;
    };
    return L;
  };
  let L;
  const draw = () => { main.innerHTML = '<section class="stock"><div class="top"></div><div class="side"></div></section>'; hero(); T = tabs($('.side'), 'stock', L = list()) };
  /* 장중에는 1분마다 지금 시세로 다시 낸다. 보던 탭과 차트 자리, 넣던 숫자는 건드리지 않는다 */
  const tick = () => {
    if (my !== seq) return; const v = taLive.view(base, Q); if (!v) return; taLive.spyBar(SPY, Q);
    const was = L.map(x => x[0]).join(), id = document.activeElement?.id; o = v; n = o.detail.numbers; hero(); if (id === 'mine') $('#mine').focus({preventScroll: true}); const N = list();
    if (N.map(x => x[0]).join() !== was) return draw();
    L.splice(0, L.length, ...N); const tab = $('.side [aria-selected=true]')?.textContent;
    if (tab === '차트') chart?.set(o); else if (['추세', '점수', '이유', '이유와 주문'].includes(tab) || tab === '지표' && !$('.pn [data-g="-1"]:not([disabled])')) { const f = $('.side').contains(document.activeElement) && document.activeElement.id; T.again(); if (f) document.getElementById(f)?.focus({preventScroll: true}) }
  };
  wake = tick; need = [t]; draw(); tick(); pull([t]);
};
/* 시세: 열어 둔 종목은 1분마다, 목록 전체는 2분마다. 창이 가려져 있거나 장이 닫혀 있으면 받지 않는다 */
let need = [], last = 0;
const stamp = () => { const v = IX.live; $('#asof').textContent = `차트만 보고 내린 판단 · ${v ? (v.done ? `${day(window.PBLive.ny(v.at * 1000).day)} 종가` : '한국 ' + taLive.clock(v.at) + ' 시세') : day(IX.asof) + ' 종가'}` };
const pull = async list => {
  if (!taLive.ready()) return; const got = await taLive.quotes([...new Set([...list, 'SPY', taLive.src()])].filter(Boolean)).catch(e => (console.error(e), {}));
  if (!Object.keys(got).length) return; Object.assign(Q, got); const v = taLive.board(IX0, Q); if (v) IX = v; stamp(); wake();
};
const beat = first => { if (document.hidden || !first && !taLive.open()) return; if (first || !need.length && Date.now() - last > 11e4) { last = Date.now(); pull(taLive.all()) } else if (need.length) pull(need) };
document.addEventListener('visibilitychange', () => { if (!document.hidden && IX) beat(!last) });
const note = (o, n, t) => { const live = o.detail.live;
  return `${live && !o.live && live.state !== n.state ? `지금 장중 가격 ${usd(live.price, t)}로 마감하면 판정이 '${esc(live.label)}'로 바뀝니다. ` : ''}${n.since_days > 1 ? `${own ? '새로 살 때의 신호가' : '이 신호가'} ${n.since_days}거래일${n.since_more ? ' 넘게' : '째'} 이어지고 있습니다.` : '이날 바뀐 신호입니다.'}${!own && n.state === 'buy' ? o.detail.risk?.rate > o.detail.risk?.base ? ' 상승세지만 변동성이 커서 큰 손실을 볼 위험은 보통 종목보다 높습니다.' : ' 상승세가 유지되고 있다는 뜻이지, 곧 오른다는 뜻은 아닙니다.' : ''}${o.reason ? ' ' + word(o.reason) : ''}` };
const pt = v => Math.round(v);
const scored = o => {
  const g = o.detail.risk, was = g ? `<p class="was">변동성이 이 정도인 회사는 석 달 안에 100번 중 <b>${Math.round(g.rate * 100)}번</b> 20% 넘게 빠졌습니다. S&P&nbsp;500 전체는 ${Math.round(g.base * 100)}번입니다.</p>` : '', one = (k, h, c, end) => { const x = o.scores[k]; return `<div class="${c}"><h2>${h} <b class="tot">${pt(x.value)}</b></h2><p class="sub">${end}</p><ul class="part">${x.parts.map(p => `<li><b>${word(p.name)}</b><em>${p.points > 0 ? '+' : ''}${p.points}<small> / ${p.max}</small></em><u><s></s><i style="width:${p.points / p.max * 100}%"></i></u><span>${word(p.text)}</span></li>`).join('')}</ul>${roomy.matches ? '' : was}</div>` }, st = o.detail.numbers.state;
  const b = one('buy', '사는 점수', LIGHT[st], '상승세 조건을 갖추고 변동성이 작을수록 높습니다. 70점부터 BUY입니다.'), s = one('sell', '파는 점수', OWN[st], '상승세가 꺾이고 변동성이 클수록 높습니다. 70점부터 위험입니다.');
  return roomy.matches ? `<div class="two sco">${own ? s + b : b + s}</div>${was}` : own ? s : b;
};
const COLOR = {go: 'BUY', slow: 'HOLD', stop: '위험'};
const row = (k, v, x = '') => `<div><dt>${k}</dt><dd><b>${v}</b>${x ? `<span>${x}</span>` : ''}</dd></div>`;
const todo = (n, t) => {
  const far = v => sgn((v / n.close - 1) * 100), up = n.need > n.close * 1.0001, line = row('파는 가격', `${usd(n.sell, t)} 아래`, `지금보다 ${far(n.sell)}`);
  if (own) return n.state === 'avoid' ? row('파는 때', '다음 장이 열릴 때', `파는 가격 ${usd(n.sell, t)} 아래입니다`) : line + row('더 사는 것', n.state === 'buy' ? n.turn ? '오늘 종가를 보고' : '괜찮습니다' : '기다리세요');
  if (n.state === 'buy') return row('사는 때', n.turn ? '오늘 종가를 보고' : '다음 장이 열릴 때') + line;
  return row('살 가격', up ? `${usd(n.need, t)} 위` : `${usd(n.need, t)}를 유지하면`, up ? `지금보다 ${far(n.need)}` : '지금 가격') + row('빠르면', n.earliest === 0 ? '오늘' : n.earliest === 1 ? '다음 거래일' : n.earliest ? `${n.earliest}거래일 뒤` : '반년 안에는 없음', n.earliest === 0 || n.earliest === 1 ? '그날 종가가 이 가격보다 높으면 다음 장에 삽니다' : n.earliest ? '그 가격을 유지하면' : '1년 흐름이 바뀌려면 시간이 더 걸립니다');
};
const how = (n, t) => {
  const A = S.wait_arrival, o = [`매일 아침 이 화면에서 새 종가를 확인합니다. 미국 장은 한국 시간으로 새벽 6시(여름에는 5시)에 끝납니다.`];
  if (own || n.state === 'buy') o.push(`종가가 파는 가격 ${usd(n.sell, t)} 아래로 마감하면 그날 밤 장이 열릴 때 팝니다. 장중에 잠깐 내려간 것은 무시합니다.`, '목표 가격은 없습니다. 주가가 오르면 파는 가격도 200일 평균을 따라 올라와 이익을 지킵니다.');
  if (!own && n.state === 'buy') o.push(`사기 전에 종가가 ${usd(n.floor, t)} 아래로 내려갔다면 사지 않습니다.`);
  if (!own && n.state !== 'buy') o.push(n.earliest === 0 || n.earliest === 1 ? `종가가 ${usd(n.need, t)} 위로 마감하면 "BUY"로 바뀌고, 그날 밤 장이 열릴 때 삽니다.` : `${usd(n.need, t)} 위에서 버티는 동안 나머지 조건이 채워지면 "BUY"로 바뀝니다. 그 가격이 됐다고 바로 사지는 않습니다.`, '매수 기준 가격은 평균선을 따라 매일 조금씩 바뀝니다.');
  if (!own && n.state === 'wait') o.push(`과거 이렇게 기다린 종목의 ${p0(A['20'])}가 20거래일 안에 "BUY"로 바뀌었고, ${p0(A.broke_first)}는 먼저 파는 가격 아래로 내려갔습니다.`);
  return o.map(x => `<li>${x}</li>`).join('');
};
const past = n => {
  const s = S.states[n.state], c = LIGHT[n.state], bar = (l, v, k, m) => `<li class="${k ? 'on ' + k : ''}"><span>${l}</span><u style="width:${v / m * 100}%"></u><em>${p0(v)}</em></li>`;
  const say = {buy: '오른 비율은 아무 때나 샀을 때와 같았고, 크게 빠진 비율은 낮았습니다.', wait: 'BUY보다 크게 빠지는 일이 잦았습니다. 그래서 조건이 채워지기를 기다립니다.', edge: '크게 빠지는 일이 많지는 않았지만, 파는 가격이 바로 아래라 사자마자 팔게 되기 쉽습니다.', avoid: '크게 빠지는 일이 가장 잦았던 경우입니다. 반등하는 종목도 많지만 차트로는 가려낼 수 없었습니다.'}[n.state];
  const cell = (l, v, k) => `<div><p><b>${Math.round(v * 100)}번</b><span>${l}</span></p>${dots100(v, k)}</div>`;
  if (roomy.matches) return `<div class="pst"><h3>석 달 안에 20% 넘게 빠진 횟수, 100번 중</h3><h3>석 달 뒤 오른 횟수, 100번 중</h3>${cell(NAME[n.state], s.drop20, c)}${cell('아무 때나', S.all.drop20, 'all')}${cell(NAME[n.state], s.win60, c)}${cell('아무 때나', S.all.win60, 'all')}</div><p class="sub gap">${say} <span class="nb">${esc(S.period)}</span>, 미국 ${S.stocks.toLocaleString()}종목. <a href="#record">성적표 보기</a></p>`;
  return `<h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bar(NAME[n.state], s.drop20, c, .5)}${bar('전체', S.all.drop20, '', .5)}</ul><h3 class="gap">석 달 뒤 오른 비율</h3><ul class="bars">${bar(NAME[n.state], s.win60, c, 1)}${bar('전체', S.all.win60, '', 1)}</ul><p class="sub gap">${say} ${esc(S.period)}, 미국 ${S.stocks.toLocaleString()}종목. <a href="#record">성적표 보기</a></p>`;
};
const NAME = {buy: 'BUY', wait: 'HOLD, 평균선 위', edge: 'HOLD, 평균선 아래', avoid: '위험'};
/* ── 목록: 모두 점수 순서. 거르면 그 안에서 순위를 다시 매긴다 ── */
const FILT = [['all', 'S&P500'], ['n', '나스닥100'], ['t', '시총 50위'], ['e', 'ETF']];
// 순위에는 S&P 500 회사만 올린다(석스님 2026-12-22). 바깥 회사는 찾기와 보유 목록에서만 보인다.
const pass = z => filt === 'e' ? z.tag.includes('e') : z.tag.includes('s') && (filt === 'all' || z.tag.includes(filt));
const by = (k, on = () => 1) => IX.rows.map(rowOf).filter(z => z[k] != null && pass(z) && on(z)).sort((a, b) => b[k] - a[k] || (a.t < b.t ? -1 : 1));
const why = z => { const gap = sgn((z.sell / z.close - 1) * 100).slice(1), up = (z.need / z.close - 1) * 100;
  return z.state === 'buy' ? `파는 가격까지 ${gap}` : z.state === 'avoid' ? `${z.days === 1 ? '방금 이탈' : `이탈한 지 ${z.days}일째`}, 파는 선보다 ${sgn((z.close / z.sell - 1) * 100).slice(1)} 아래` : up > .01 ? `${usd(z.need, z.t)} 위로 ${sgn(up)} 남음` : z.early ? `가격은 충족, ${z.early}거래일 더` : '반년 안에는 충족 안 됨' };
const spark = ([line, ...a], c) => { const X = i => (i / (a.length - 1) * 92 + 1).toFixed(1), Y = v => (33 - v / 99 * 30).toFixed(1);
  return `<svg viewBox="0 0 96 36" aria-hidden="true"><path d="M1 ${Y(line)}H93" stroke="var(--soft)" stroke-width="1.2" stroke-dasharray="4 3"/><path d="M${a.map((v, i) => X(i) + ' ' + Y(v)).join('L')}" fill="none" stroke="var(--ink)" stroke-width="1.6" stroke-linejoin="round"/><circle cx="${X(a.length - 1)}" cy="${Y(a[a.length - 1])}" r="3.4" fill="var(--${c})" stroke="var(--bg)" stroke-width="1.2"/></svg>` };
/* 이름 옆에는 늘 티커(석스님 2026-12-23 07:11) */
const who = z => { const n = z.name; if (n === z.t) return `<b class="wn"><span>${esc(n)}</span></b>`; return `<b class="wn">${n ? `<span>${esc(n)}</span>` : ''}<i>${esc(z.t)}</i></b>` };
const line = (z, i, k, sub, tone) => `<a class="pick" href="#${esc(z.t)}">${i == null ? '' : `<i class="rk">${i + 1}</i>`}<div class="nm">${who(z)}<small>${sub || why(z)}</small></div>${spark(z.spark, LIGHT[z.state])}<div class="r"><b>${usd(z.close, z.t)}</b><small>${z.chg > 0 ? '▲' : z.chg < 0 ? '▼' : ''} ${sgn(z.chg)}</small></div>${z[k] == null ? '<b class="sc">없음</b>' : `<b class="sc ${typeof z[k] === 'string' ? 'tx ' : ''}${tone || (k === 'hold' ? OWN : LIGHT)[z.state]}">${typeof z[k] === 'string' ? z[k] : z[k].toFixed(1)}</b>`}</a>`;
const item = r => line(rowOf(r), null, 'buy');
const RH = 68, ACT = makeAct({usd, sgn, esc}), TR = makeTrend({$, usd, sgn, day, esc, pages, line, by, ACT, dots100, frame, pager, grid, tint: h => tint(h), row: (k, z) => ROW[k](z)});
/* 오늘 할 일: 지금과 곧, 사기와 팔기의 네 칸. 맨 위 막대를 누르면 그 답의 종목이 모두 나온다 */
const ALL = {go: ['BUY', '차트의 네 조건을 모두 갖춘 종목입니다. 막 오르기 시작했거나 쉬었다가 다시 오르는 종목이 먼저이고, 그 안에서 추세 점수(100점 만점)가 높은 순서입니다.'], slow: ['HOLD', '매수 조건을 아직 다 채우지 못한 종목입니다. 사는 가격에 가까운 순서이고, 점선은 그 가격이 돼도 날짜가 더 필요한 종목입니다.'], stop: ['위험', '갖고 있으면 모두 팔고, 없으면 사지 않습니다. 위험이 된 지 얼마 안 된 순서입니다.']};
const COR = {trim: 1, hold: 1}, orderBuy = (a, b) => (TR.fresh(b) - TR.fresh(a)) || ((a.stage in COR) - (b.stage in COR)) || (b.trend ?? -1) - (a.trend ?? -1);
const act = (z, own, a, b) => `<a class="ar" href="#${esc(z.t)}"><div class="nm">${who(z)}<small>${usd(z.close, z.t)} ${z.chg > 0 ? '▲' : z.chg < 0 ? '▼' : ''}${sgn(z.chg).replace(/^[+−]/, '')}</small></div>${ACT.mini(z, own)}<div class="r"><b>${a}</b><small>${b}</small></div></a>`;
const gapTo = (z, v) => { const d = Math.abs(v - z.close), x = d / z.close * 100; return x < .05 ? `${usd(d, z.t)} 남음` : `${x.toFixed(1)}% 남음` };
const ROW = {
  go: z => z.freshBuy ? ROW.up(z) : act(z, false, z.trend == null ? 'BUY' : `추세 ${pt(z.trend)}점`, z.stage === 'turn' ? `막 시작, ${z.tdays}일째` : z.stage === 'load' ? (z.back ? '쉬었다 다시 오름' : `오른 지 ${z.tdays}일${z.more ? ' 넘음' : '째'}`) : TR.NAME[z.stage] || ''),
  slow: z => z.freshBuy ? ROW.up(z) : z.freshSell ? ROW.down(z) : act(z, false, z.door ? (z.gate > z.close ? gapTo(z, z.gate) : '가격은 충족') : z.early == null ? '반년 넘게' : `${z.early}일 유지하면`, z.door ? `${usd(z.gate, z.t)} 위면` : z.early == null ? '주가가 올라도 아직' : `${usd(z.gate, z.t)} 위를`),
  stop: z => z.freshSell ? ROW.down(z) : z.state === 'avoid' ? act(z, true, '위험', `${z.days}일째`) : act(z, true, '위험 시작', '막 내려옴'),
  hold: z => act(z, true, z.stage === 'load' ? `추세 ${pt(z.trend)}점` : 'HOLD', z.stage === 'load' ? `오른 지 ${z.tdays}일${z.more ? ' 넘음' : '째'}` : z.p == null ? '' : `과거 ${Math.round(z.p * 100)}% 회복`),
  up: z => z.freshBuy ? act(z, false, '장중에 넘음', '<span class="now">이대로 마감하면</span>') : act(z, false, gapTo(z, z.gate), `${usd(z.gate, z.t)} 위면`),
  down: z => { if (z.freshSell) return act(z, true, '장중에 이탈', '<span class="now">이대로 마감하면</span>'); const x = ACT.nearSell(z); return act(z, true, gapTo(z, x.v), `${usd(x.v, z.t)} 아래면`) }};
let all = '';
const tint = h => h.replace(/BUY|위험/, w => `<em class="${w === 'BUY' ? 'go' : 'stop'}">${w}</em>`);
const today = (P, wide, one) => {
  const Z = by('buy'), G = {go: [], slow: [], stop: []}; Z.forEach(z => G[z.freshBuy || (z.freshSell && z.state === 'avoid') ? 'slow' : LIGHT[z.state]].push(z));
  G.go.sort(orderBuy); G.slow.sort((a, b) => (b.door - a.door) || (a.door ? a.gate / a.close - b.gate / b.close : (a.early ?? 999) - (b.early ?? 999)) || (a.t < b.t ? -1 : 1)); G.stop.sort((a, b) => a.days - b.days || b.hold - a.hold);
  const some = Z.filter(z => z.stage === 'trim' && z.state !== 'avoid' && !z.freshSell).sort((a, b) => a.close / a.peak - b.close / b.peak), fresh = G.stop.filter(z => z.days <= 5), up = Z.map(z => [z, z.freshBuy ? {g: -1} : ACT.nearBuy(z)]).filter(x => x[1]).sort((a, b) => a[1].g - b[1].g).map(x => x[0]), down = Z.map(z => [z, z.freshSell ? {g: -1} : ACT.nearSell(z)]).filter(x => x[1]).sort((a, b) => a[1].g - b[1].g).map(x => x[0]);
  const bar = `<div class="dist" role="group" aria-label="오늘의 답">${Object.entries(ALL).map(([k, [w]]) => `<button type="button" class="${k}" data-k="${k}" aria-pressed="${all === k}" style="flex:${Math.max(G[k].length, 1)}"><b>${w}</b> ${G[k].length}</button>`).join('')}</div>`;
  const cell = (k, h, who, sub, X) => `<section class="qd q-${k}"><h2><span>${tint(h)}</span><small>${who}, ${X.length}곳</small>${wide ? pager : ''}</h2><p class="sub">${sub}</p><div class="fill" data-k="${k}">${X.length ? '' : '<p class="sub">지금은 없습니다.</p>'}</div></section>`;
  const four = {now: ['지금 BUY', '갖고 있지 않다면', '막 오르는 종목부터, 추세 점수(100점 만점)순', G.go, 'go'], out: ['지금 위험', '갖고 있다면', `모두 ${G.stop.length}곳, 일부만 ${some.length}곳. 최근 종목부터`, [...fresh, ...some, ...G.stop.filter(z => z.days > 5)], 'stop'], up: ['마감 보고 BUY', '갖고 있지 않다면', `${shut()} 종가가 BUY 칸에 들면 그다음 장에 삽니다`, up, 'up'], down: ['마감하면 위험', '갖고 있다면', `${shut()} 종가가 위험 칸에 들면 그다음 장에 팝니다`, down, 'down']};
  const show = one ? {[one]: four[one]} : four, h = wide ? 58 : 94;
  if (wide) { const [t, s] = TR.head(IX.market);
    P.innerHTML = frame(t, s, bar, all ? `<section class="qd"><h2><span class="${all}"><em>${ALL[all][0]}</em></span><small>${G[all].length}곳</small><button type="button" class="back">네 칸으로 돌아가기</button>${pager}</h2><p class="sub">${ALL[all][1]}</p><div class="fill"></div></section>` : Object.entries(four).map(([k, x]) => cell(k, ...x)).join(''), all ? '' : 'q4');
    if (all) { if (G[all].length) grid($('.fill', P), G[all].map(ROW[all]), {cols: 2, rows: 11, min: 56, host: $('[data-pn]', P), memo: 'all'}) }
    else Object.entries(four).forEach(([k, x]) => x[3].length && grid($(`[data-k=${k}].fill`, P), x[3].map(ROW[x[4]]), {rows: 5, host: $(`.q-${k} [data-pn]`, P), memo: k})) }
  else P.innerHTML = `${TR.market(IX.market)}${one ? '' : bar}${all && !one ? `<p class="sub all">${ALL[all][1]} <button type="button" class="back">네 칸으로 돌아가기</button></p><div class="fill"></div>` : `<div class="quad${one ? ' one' : ''}">${Object.entries(show).map(([k, x]) => cell(k, ...x)).join('')}</div>`}`;
  P.querySelectorAll('.dist button').forEach(b => b.onclick = () => { all = all === b.dataset.k ? '' : b.dataset.k; paged.all = 0; today(P, wide, one); $(`.dist [data-k="${b.dataset.k}"]`, P)?.focus() });
  if ($('.back', P)) $('.back', P).onclick = () => { all = ''; today(P, wide, one) };
  if (wide) return;
  if (all && !one) { if (G[all].length) pages($('.fill', P), G[all].map(ROW[all]), h, 560, 'all') } else Object.entries(show).forEach(([k, x]) => x[3].length && pages($(`[data-k=${k}].fill`, P), x[3].map(ROW[x[4]]), h, 1e9, k, wide ? 0 : 52));
};
/* 급락 위험: 출렁임 열 묶음에서 하나를 고르면 그 종목들과 줄여 살 금액 */
const ORD = {go: 0, slow: 1, stop: 2};
let step = 9;
const riskBoard = P => {
  const K = IX.risk, Z = by('vol', z => z.risk != null), of = z => K.cuts.filter(c => z.vol > c).length, G = K.rates.map((_, i) => Z.filter(z => of(z) === i)), S5 = IX.rows.map(rowOf).filter(z => z.vol && z.tag.includes('s')).map(z => z.vol).sort((a, b) => a - b), mid = S5[S5.length >> 1];
  while (step && !G[step].length) step--;
  const A = G[step].sort((a, b) => ORD[LIGHT[a.state]] - ORD[LIGHT[b.state]] || b.vol - a.vol), amt = z => Math.min(100, Math.round(mid / z.vol * 20) * 5), n = Math.round(K.rates[step] * 100), md = A.map(z => z.vol).sort((a, b) => a - b)[A.length >> 1], mv = md * 100, m = A.length ? amt({vol: md}) : 100, tone = v => v > K.base * 1.5 ? 'k2' : v > K.base ? 'k1' : 'k0';
  const h = '변동성이 큰 종목은 그만큼 적게 삽니다', sub = '막대는 석 달 안에 20% 넘게 빠진 비율입니다. S&amp;P 500 회사를 변동성이 작은 순서대로 열 그룹으로 나눴습니다. 눌러서 종목을 보세요.', wide = wideNow.matches, B = `<ol class="ten10">${K.rates.map((v, i) => `<li><button type="button" class="${tone(v)}" data-i="${i}" aria-pressed="${i === step}" aria-label="${i + 1}번째 묶음, 급락 ${Math.round(v * 100)}%"><i style="height:${Math.max(4, v / .3 * 64)}px"></i><b>${Math.round(v * 100)}%</b></button></li>`).join('')}</ol><p class="ends"><span>변동성 가장 작은 회사</span><span>변동성 가장 큰 회사</span></p>
  <p class="plain say10"><b>${m < 100 ? `보통 종목을 100만 원어치 살 때 이 그룹은 ${m}만 원어치 정도만 삽니다.` : '이 그룹은 변동성 때문에 덜 살 필요가 없습니다.'}</b> ${A.length ? `하루에 보통 ${mv.toFixed(1)}%씩 움직이고, ` : ''}석 달 안에 크게 빠진 일이 100번 중 ${n}번이었습니다. 전체는 ${Math.round(K.base * 100)}번입니다.</p>
  <div class="fill">${A.length ? '' : '<p class="sub">이 그룹에는 없습니다.</p>'}</div>`;
  P.innerHTML = wide ? frame(h, sub, pager, B, 'rkb') : `<h2>${h}</h2><p class="sub">${sub}</p>${B}`;
  P.querySelectorAll('.ten10 button').forEach(b => b.onclick = () => { step = +b.dataset.i; riskBoard(P); $(`.ten10 [data-i="${step}"]`, P).focus() });
  const L = A.map((z, i) => line({...z, amt: z.state === 'avoid' ? '위험' : amt(z) + '만'}, i, 'amt', `${z.state === 'avoid' ? '새로 사지 않기' : ALL[LIGHT[z.state]][0]}, 하루 보통 ${(z.vol * 100).toFixed(1)}%${phone.matches ? '' : ' 움직임'}`));
  if (A.length) wide ? grid($('.fill', P), L, {cols: 2, rows: 6, min: 54, host: $('[data-pn]', P), memo: 'risk' + step}) : pages($('.fill', P), L, RH, 520);
};
const board = () => {
  document.title = '타점';
  const L = [], wide = wideNow.matches;
  wide ? L.push(['오늘 할 일', '', P => today(P, true)]) : L.push(['지금 BUY', '', P => today(P, false, 'now')], ['지금 위험', '', P => today(P, false, 'out')], ['마감 보고 BUY', '', P => today(P, false, 'up')], ['마감하면 위험', '', P => today(P, false, 'down')]);
  if (IX.cols.includes('stage')) L.push(['추세 단계', '', P => TR.board(P, IX, wide)]);
  const has = f => IX.rows.map(rowOf).some(z => pass(z) && f(z)), voted = new Set(TM?.rows.map(r => r[0]));   // 볼 종목이 하나도 없는 탭은 내지 않는다
  if (TM && IX.cols.includes('stage') && (filt !== 'e' || has(z => voted.has(z.t)))) L.push(['여러 방법이 고른 종목', '', P => TR.team(P, TM, TP, wide)]);
  const mine = IX.rows.map(rowOf).filter(z => held.has(z.t)).sort((a, b) => b.hold - a.hold);
  const mySub = '파는 점수가 높은 순서입니다. 이 기기에만 저장됩니다.';
  if (mine.length) L.push(['내 종목', wide ? frame(`내 종목 ${mine.length}곳`, mySub, pager, '<div class="fill"></div>') : `<p class="sub">${mySub}</p><div class="fill"></div>`, P => { const L = mine.map(z => { const [, [a, b]] = ACT.words(z, IX.market && !IX.market.on), x = ACT.nearSell(z); return act(z, true, a, x ? `파는 가격까지 ${gapTo(z, x.v)}` : `파는 점수 ${pt(z.hold)}`) }); wide ? grid($('.fill', P), L, {cols: L.length > 5 ? 2 : 1, rows: 10, min: 60, floor: 1, host: $('[data-pn]', P), memo: 'mine'}) : pages($('.fill', P), L, 94, 560, 'mine') }]);
  if (IX.risk?.cuts?.length && IX.cols.includes('vol') && has(z => z.risk != null)) L.push(['급락 위험', '', riskBoard]);
  main.innerHTML = '<section class="page board"></section>'; const root = $('.page'); let T = {again() {}}; T = tabs(root, 'board', L);
  root.insertAdjacentHTML('beforeend', `<div class="filt" role="group" aria-label="종목 거르기">${FILT.map(([k, l]) => `<button type="button" data-f="${k}" aria-pressed="${filt === k}">${l}</button>`).join('')}</div>`);
  root.querySelectorAll('.filt button').forEach(b => b.onclick = () => { filt = b.dataset.f; keep.set('filt', filt); board(); $(`.filt [data-f="${filt}"]`).focus() });
  need = []; wake = () => { if (!root.isConnected) return; const A = [...root.querySelectorAll('.panel a, .panel button')], i = A.indexOf(document.activeElement); T.again(); if (i >= 0) [...root.querySelectorAll('.panel a, .panel button')][i]?.focus({preventScroll: true}) }; if (Date.now() - last > 11e4) beat();
};
addEventListener('claude:export', e => { if ($('.board .fill')) e.detail.setRows('.board .fill', by('buy').map(z => ({종목: z.name, 티커: z.t, 신호: NAME[z.state], '사는 점수': z.buy, '파는 점수': z.hold, 종가: usd(z.close, z.t), '살 가격': z.need > z.close ? usd(z.need, z.t) : '', '파는 가격': usd(z.sell, z.t)}))) });

/* ── 성적표: RECORD는 record.js ── */
const view = () => {
  const h = decodeURIComponent(location.hash.slice(1)), v = h === 'record' || h === 'board' || !h ? h || 'board' : 'stock'; sweep(1); seq++; wake = () => {}; need = [];
  document.querySelectorAll('nav a').forEach(a => a.dataset.v === v ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  v === 'board' ? board() : v === 'record' ? (document.title = '타점 성적표', main.innerHTML = '<section class="page rec"></section>', tabs($('.page'), 'record', [...record(S, {sgn, p0, esc, frame, dots100}, roomy.matches), ...riskTab(IX.risk, p0, roomy.matches && frame), ...proofTabs(IX.proof, p0, roomy.matches && frame, EV), ...trendProof(TP, {sgn, frame}, roomy.matches)])) : stock(h);
};
Promise.all([json('data/index.json'), json('evo/book.json').catch(() => null), json('evo/trend.json').catch(() => null), json('data/team.json').catch(() => null)]).then(([d, e, tp, tm]) => { TP = tp; TM = tm?.asof === d.asof ? tm : null; EV = e; S = d.stats; return taLive.load(d.asof).then(() => d) }).then(d => { IX = IX0 = taLive.dress(d); stamp(); addEventListener('hashchange', view); wideNow.addEventListener('change', view); roomy.addEventListener('change', view); phone.addEventListener('change', view); view(); beat(true); setInterval(beat, 6e4) })
  .catch(e => { console.error(e); main.innerHTML = '<p class="load">판정 자료를 불러오지 못했습니다. 잠시 뒤 새로고침해 주세요.</p>' });
}
