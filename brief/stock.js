/* 브리프 종목 화면(#chart/티커). 석스님 2026-12-23 08:09 "수정한걸로"로 정한 판. 자료는 읽기만 한다: 판단 chart/data/t, 차트 ta/data/t, 낙폭 core/data/drawdown.json, 지금 시세 chart/data/live.json */
(() => {
const $ = (q, r = document) => r.querySelector(q), esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const get = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json() });
const usd = v => '$' + Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}), pct = (v, d = 1) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + '%', arrow = v => v > 0 ? '▲' : v < 0 ? '▼' : '', cl = v => v > 0 ? 'u' : v < 0 ? 'd' : '';
/* 판단 이름은 처음 보는 사람도 아는 말로 */
const WORD = {매수: ['사기', 'ab', '새로 산다면'], 분할매수: ['나눠 사기', 'ab', '새로 산다면'], 관망: ['지켜보기', 'aw', '지금은'], 분할매도: ['나눠 팔기', 'as', '갖고 있다면'], 매도: ['팔기', 'as', '갖고 있다면']};
/* 계획 한 줄: [누구에게, 때, 할 일, 가격표의 말, 색] */
const STEP = {'일부 매수': ['new', '지금', '$ 사기', '일부 사기', 'ab'], '1차 매수': ['new', '내려오면', '$ 사기', '1차 사기', 'ab'], '2차 매수': ['new', '더 내려오면', '$ 사기', '2차 사기', 'ab'], '분할매수 검토': ['new', '이 근처에서 버티면', '나눠 사기 검토', '버티면 사기', 'ab'], '매수 검토': ['new', '종가가 넘으면', '사기 검토', '넘으면 사기', 'ab'], '판단 다시': ['new', '종가가 넘으면', '살지 다시 판단', '넘으면 다시', 'k'],
  '1차 매도': ['own', '올라가면', '절반 팔기', '절반 팔기', 'as'], '2차 매도': ['own', '더 올라가면', '나머지 팔기', '나머지 팔기', 'as'], '남은 것 정리': ['own', '종가가 깨지면', '모두 팔기', '깨지면 팔기', 'as'], '보유분 줄이기': ['own', '종가가 깨지면', '절반 팔기', '깨지면 절반', 'as'], 손절: ['own', '종가가 깨지면', '손해 봐도 모두 팔기', '깨지면 손절', 'as']};
const ANG = {추세: '추세', 모멘텀: '최근 상승세', 되돌림: '단기 되돌림', 보조지표: '보조지표', 거래량: '거래량', 변동성: '흔들림', 상대강도: '시장과 비교', 시장: '시장 분위기', 패턴: '캔들 모양', 미너비니: '상승 추세 조건'};
const spark = (a, {col = 'var(--ink2)', base = null, fill = false} = {}) => { const q = a.filter(v => v != null && isFinite(v)); let lo = Math.min(...q, base ?? Infinity), hi = Math.max(...q, base ?? -Infinity); const W = 300, H = 60, y = v => 3 + (hi - v) / (hi - lo || 1) * (H - 6), x = i => i / (q.length - 1) * W, p = q.map((v, i) => `${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join('L');
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">${base != null ? `<line x1="0" x2="${W}" y1="${y(base)}" y2="${y(base)}" stroke="#9fb0b8" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>` : ''}${fill ? `<path d="M0 ${y(base ?? lo)}L${p}L${W} ${y(base ?? lo)}Z" fill="${col}" opacity=".12"/>` : ''}<path d="M${p}" fill="none" stroke="${col}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>` };

let SPY, DD, PAGES, TA, seq = 0, stop = null;
const none = () => null, usOpen = () => { const n = new Date(new Date().toLocaleString('en-US', {timeZone: 'America/New_York'})), m = n.getHours() * 60 + n.getMinutes(); return n.getDay() > 0 && n.getDay() < 6 && m >= 570 && m <= 980 };
const taLib = () => window.seoksChart ? Promise.resolve() : TA = TA || new Promise((ok, no) => { const x = document.createElement('script'); x.src = '/ta/chart.js?v=' + Date.now().toString(36).slice(0, -4); x.onload = ok; x.onerror = () => { TA = null; no(new Error('ta/chart.js')) }; document.head.append(x) });
const css = () => { if (!document.getElementById('bs-css')) { const x = document.createElement('link'); x.id = 'bs-css'; x.rel = 'stylesheet'; x.href = '/brief/css/stock.css?v=4'; document.head.append(x) } };
/* 시세: 서버의 1분 묶음, 안 되면 30분마다 쓰는 live.json */
const quote = async t => { const q = location.origin === 'https://seoks.app' ? await get(`https://picker-api.3-34-169-45.sslip.io/quote?t=${encodeURIComponent(t)}`).then(x => x.q?.[t]).catch(none) : null; return q || await get('/chart/data/live.json').then(x => x.q?.[t]).catch(none) };
const FIND = `<form class="find"><input name="q" placeholder="다른 티커" aria-label="다른 티커" autocapitalize="characters" autocomplete="off" spellcheck="false"></form>`;
const bind = S => S.querySelector('.find').onsubmit = e => { e.preventDefault(); const v = e.target.q.value.trim(); if (v) location.hash = 'chart/' + encodeURIComponent(v.toUpperCase()) };
/* 타점 일봉에 빠진 날(12/24 아침: 12/22 봉이 361종목에서 빠져 하루 등락률이 이틀 치로 나옴)은 Chart 엔진의 봉으로 채운다. 빠진 날이 없으면 그대로 */
const fill = (a, b) => {
  const miss = b.t.map((d, i) => i).filter(i => b.t[i] > a.t[0] && b.t[i] < a.t[a.t.length - 1] && !a.t.includes(b.t[i])); if (!miss.length) return a;
  const r = {...a}; for (const k of ['t', 'o', 'h', 'l', 'c', 'v', 'm', 'q']) r[k] = [...a[k]];
  for (const i of miss) { const at = r.t.findIndex(d => d > b.t[i]); for (const k of ['t', 'o', 'h', 'l', 'c', 'v']) r[k].splice(at, 0, b[k][i]); r.m.splice(at, 0, b.ma200[i]); r.q.splice(at, 0, null) }
  const from = r.q.indexOf(null, 119); if (from > 0) for (let i = from; i < r.c.length; i++) r.q[i] = r.c.slice(i - 119, i + 1).reduce((s, x) => s + x, 0) / 120;
  return r };
async function show(el, t) {
  const my = ++seq; if (stop) stop(); css();
  el.innerHTML = '<div class="bs"><p class="say">자료를 불러오는 중입니다.</p></div>';
  const S = el.firstElementChild, on = () => my === seq && S.isConnected;
  let d, k, q; const kit = Promise.all([SPY || get('/ta/data/t/SPY.json').then(x => x.chart).catch(none), DD || get('/core/data/drawdown.json').catch(none), PAGES || get('/radar/v3/pages.json').then(x => x.pages).catch(none), taLib(), quote(t)]);
  try { [d, k] = await Promise.all([get(`/chart/data/t/${t}.json`), get(`/ta/data/t/${t}.json`).catch(none)]) } catch (e) { if (on()) S.innerHTML = `<p class="say"><a href="#chart">‹ Chart</a> ${esc(t)} 자료가 없습니다. 다른 티커를 넣어 주세요.</p>${FIND}`; bind(S); return }
  [SPY, DD, PAGES, , q] = await kit; if (!on()) return;
  let chart = null, tags = () => [];
  const draw = q => {
  const ko = k?.subject?.name || d.name, v = d.view, ny = q && new Date(q[2] * 1000).toLocaleDateString('en-CA', {timeZone: 'America/New_York'}), live = q && ny > d.asof ? {p: q[0], c: q[1], day: ny} : null, now = live ? live.p : d.price, chg = live ? live.c : d.chg1d;
  const day = s => `${+s.slice(5, 7)}월 ${+s.slice(8)}일`, [phase, body] = v.headline.includes(' — ') ? v.headline.split(' — ') : [d.phase, v.headline], money = s => esc(s).replace(/(\d[\d,]*\.\d{2})/g, '$$$1').replace(/·\$/g, ', $');
  const say = money(body).replace('버티면 분할매수, ', '버티면 나눠 사고, ').replace('분할매수', '나눠 사기').replace('매수를 검토', '사는 것을 검토').replace('반등 때', '올라갈 때'), [word, wc, who] = WORD[v.verdict] || [v.verdict, '', '지금은'];
  v.plan = v.plan.map(p => ({...p, do: p.do.replace('(확인 중)', '')}));
  /* 같은 가격의 할 일은 한 줄로 모은다. 위에서부터 비싼 순서, 지금 가격이 제자리에 낀다 */
  const by = new Map(); v.plan.filter(p => STEP[p.do] && p.price != null && p.do !== '일부 매수').forEach(p => { const s = STEP[p.do]; by.set(p.price, [...(by.get(p.price) || []), s]) });
  const rows = [...by].sort((a, b) => b[0] - a[0]), gap = p => pct((p / now - 1) * 100);
  tags = () => rows.map(([p, s]) => { const c = s.length > 1 ? 'k' : s[0][4]; return [p, s.length > 1 ? '갈림길' : s[0][3], {ab: 'var(--ans-buy)', as: 'var(--ans-sell)', k: '#5b6b75'}[c], '#fff'] });
  /* 살 돈을 나누는 비율은 chart/app.js shares()와 같다 */
  const buys = v.plan.filter(p => /^(일부|\d차) 매수$/.test(p.do)), W = buys.some(p => p.do === '일부 매수') ? [30, 30, 40] : buys.length === 1 ? [100] : buys.length === 2 ? [40, 60] : [30, 30, 40];
  const li = p => { const x = STEP[p.do], n = buys.indexOf(p), here = p.do === '일부 매수'; return `<li><span class="p">${p.price == null ? '확인 중' : `${usd(here ? now : p.price)}<small>${here ? '지금' : gap(p.price)}</small>`}</span><span><span class="w">${here ? '바로' : x[1]}</span><b class="${x[4] === 'k' ? '' : x[4]}">${x[2].replace('$', () => `준비한 돈의 ${W[n]}%`)}</b></span></li>` };
  /* 종가보다 낮게 나온 매도가는 엔진이 비운다('1차 매도(확인 중)', 값 없음). 줄은 남기고 가격 자리에 '확인 중'을 쓴다 */
  const at = p => p.price ?? d.price, part = (w, t) => { const q = v.plan.filter(p => STEP[p.do]?.[0] === w).sort((a, b) => at(b) - at(a)); return `<h2>${t}</h2>${q.length ? `<ul class="lad" style="flex-grow:${q.length}">${q.map(li).join('')}</ul>` : '<p class="none">지금은 살 가격이 없다.</p>'}` }, plan = v.verdict.includes('매도') ? part('own', '갖고 있다면') + part('new', '새로 산다면') : part('new', '새로 산다면') + part('own', '갖고 있다면');
  const A = d.model.angles.slice().sort((a, b) => b.score - a.score), m = Math.max(...A.map(a => Math.abs(a.score)), .5), why = `<ul class="why">${A.map(a => `<li><span>${ANG[a.angle] || a.angle}</span><i role="img" aria-label="${a.score > 0 ? '사는 쪽' : '파는 쪽'}"><u style="${a.score >= 0 ? 'left:50%' : 'right:50%'};width:${(Math.abs(a.score) / m * 50).toFixed(1)}%;background:var(--ans-${a.score >= 0 ? 'buy' : 'sell'})"></u></i></li>`).join('')}</ul>`;
  const C = d.chart, ds = C.c.map((c, i) => C.ma200[i] ? (c / C.ma200[i] - 1) * 100 : null).slice(-252), dd = DD?.[t], atr = C.c.map((_, i) => i < 20 ? null : C.h.slice(i - 19, i + 1).reduce((s, h, j) => s + (h - C.l[i - 19 + j]) / C.c[i - 19 + j], 0) / 20 * 100).slice(-252), dist = ds[ds.length - 1], sw = atr[atr.length - 1];
  const F = [dd && ['1년 최고가에서', `<span class="${cl(dd.dd52)}">${pct(dd.dd52)}</span>`, `3년 중 가장 컸을 때 ${pct(dd.mdd3)}`, spark(dd.dd_w, {col: 'var(--down)', base: 0, fill: true})], ['200일 평균 가격보다', `<span class="${cl(dist)}">${pct(dist)}</span>`, dist < 0 ? '긴 흐름의 아래에 있다' : '긴 흐름의 위에 있다', spark(ds, {col: dist < 0 ? 'var(--down)' : 'var(--up)', base: 0, fill: true})], ['하루에 움직이는 폭', sw.toFixed(1) + '%', `${usd(now * sw / 100)} 정도는 하루에도 오르내린다`, spark(atr)]].filter(Boolean);
  const facts = `<div class="fx">${F.map(([a, b, c, s]) => `<section class="card"><h2>${a}</h2><p class="v" style="color:var(--ink)">${b}</p><p>${c}</p>${s}</section>`).join('')}</div>`;
  const hit = d.model.hist, trust = `비슷한 점수였던 과거 ${Math.round(hit.n / 1000) / 10}만 번 가운데 20거래일 뒤 시장보다 더 오른 비율은 ${Math.round(hit.hit)}%다.`;
  const links = `<nav class="go"><a href="/chart/view.html#${encodeURIComponent(t)}">지표 자세히</a>${(window.CoLink && CoLink.has(t)) || (!window.CoLink && d.top100) ? `<a href="/top100/#co-${t}">기업 한눈에</a>` : ''}${PAGES?.[t] ? `<a href="${PAGES[t].url}">실적 콜</a>` : ''}${FIND}</nav>`;
  const head = `<header class="hd"><a class="bk" href="#chart">‹ Chart</a><h1>${esc(ko)}<small>${t}</small></h1><p class="px"><b>${usd(now)}</b><span class="${cl(chg)}">${arrow(chg)} ${pct(chg, 2)}</span><small>${live ? `가격 ${day(live.day)} · 판단 ${day(d.asof)} 종가` : `가격과 판단 ${day(d.asof)} 종가`}</small></p>${links}</header>`;
  const box = '<section class="card cc"><div class="ck"></div></section>', whyBox = `<section class="card"><h2>이렇게 본 이유<small><span class="as">◀ 파는 쪽</span> · <span class="ab">사는 쪽 ▶</span></small></h2>${why}<p class="trust">막대가 길수록 판단에 크게 작용했다. ${trust}</p></section>`;
  const ans = `<p class="ph">${esc(phase)} · ${who}</p><p class="big ${wc}">${word}</p><p class="say">${say}</p>${plan}`, low = `${whyBox}${facts}`;
  if (!chart) { S.classList.add('v1'); S.innerHTML = `<div class="tp">${head}</div><div class="mid">${box}<section class="card ans">${ans}</section></div><div class="bot">${low}</div>` }
  else { if (!S.querySelector('.find input').value && document.activeElement !== S.querySelector('.find input')) S.querySelector('.tp').innerHTML = head; S.querySelector('.ans').innerHTML = ans; S.querySelector('.bot').innerHTML = low }
  bind(S);
  const src = k?.chart ? fill(k.chart, C) : C, ch = {...src}; delete ch.s;                       // 타점의 날마다 답은 이 화면의 판단이 아니라서 뺀다
  const today = live && {t: live.day, c: live.p, done: !usOpen()};
  const data = {subject: {ticker: t, name: ko}, detail: {numbers: {}}, chart: ch, ...(today ? {today} : {})};
  if (chart) chart.set(data); else chart = seoksChart($('.ck', S), data, {size: 'full', spy: SPY, tagw: 130, tags: () => tags()});
  };
  draw(q);
  /* 장중에는 1분마다 새 시세로 다시 쓴다. 보던 차트 자리는 그대로 둔다 */
  const tm = setInterval(async () => { if (!on()) return stop && stop(); if (document.hidden || !el.classList.contains('on') || !usOpen()) return; const n = await quote(t); if (on() && n) draw(n) }, 60e3);
  stop = () => { clearInterval(tm); chart?.destroy(); chart = null; stop = null };
}
window.BRIEF_STOCK = {show, fill, taLib};
})();
