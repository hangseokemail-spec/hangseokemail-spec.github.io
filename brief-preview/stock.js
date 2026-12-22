/* 종목 화면 미리보기. 자료는 읽기만 한다: 판단 chart/data/t, 차트 ta/data/t, 낙폭 core/data/drawdown.json, 지금 시세 chart/data/live.json */
(() => {
const $ = (q, r = document) => r.querySelector(q), esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const get = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return r.json() });
const usd = v => '$' + Number(v).toLocaleString('en-US', {minimumFractionDigits: 2, maximumFractionDigits: 2}), pct = (v, d = 1) => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + '%', arrow = v => v > 0 ? '▲' : v < 0 ? '▼' : '', cl = v => v > 0 ? 'u' : v < 0 ? 'd' : '';
/* 판단 이름은 처음 보는 사람도 아는 말로 */
const WORD = {매수: ['사기', 'u', '새로 산다면'], 분할매수: ['나눠 사기', 'u', '새로 산다면'], 관망: ['지켜보기', '', '지금은'], 분할매도: ['나눠 팔기', 'd', '갖고 있다면'], 매도: ['팔기', 'd', '갖고 있다면']};
/* 계획 한 줄: [누구에게, 때, 할 일, 가격표의 말, 색] */
const STEP = {'일부 매수': ['new', '지금', '일부 사기', '일부 사기', 'u'], '1차 매수': ['new', '내려오면', '첫 번째로 사기', '1차 사기', 'u'], '2차 매수': ['new', '내려오면', '두 번째로 사기', '2차 사기', 'u'], '분할매수 검토': ['new', '내려와 버티면', '나눠 사기 검토', '버티면 사기', 'u'], '매수 검토': ['new', '마감 가격이 넘으면', '사기 검토', '넘으면 사기', 'u'], '판단 다시': ['new', '마감 가격이 넘으면', '다시 판단', '넘으면 다시', 'k'],
  '1차 매도': ['own', '올라가면', '첫 번째로 팔기', '1차 팔기', 'd'], '2차 매도': ['own', '올라가면', '두 번째로 팔기', '2차 팔기', 'd'], '남은 것 정리': ['own', '마감 가격이 깨지면', '모두 팔기', '깨지면 팔기', 'd'], '보유분 줄이기': ['own', '마감 가격이 깨지면', '절반 팔기', '깨지면 절반', 'd'], 손절: ['own', '마감 가격이 깨지면', '손해 보고 팔기', '깨지면 손절', 'd']};
const ANG = {추세: '추세', 모멘텀: '최근 오르는 힘', 되돌림: '단기 되돌림', 보조지표: '보조지표', 거래량: '거래량', 변동성: '흔들림', 상대강도: '시장과 비교', 시장: '시장 분위기', 패턴: '캔들 모양', 미너비니: '미너비니 점검'};
const spark = (a, {col = 'var(--ink2)', base = null, fill = false} = {}) => { const q = a.filter(v => v != null && isFinite(v)); let lo = Math.min(...q, base ?? Infinity), hi = Math.max(...q, base ?? -Infinity); const W = 300, H = 60, y = v => 3 + (hi - v) / (hi - lo || 1) * (H - 6), x = i => i / (q.length - 1) * W, p = q.map((v, i) => `${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join('L');
  return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">${base != null ? `<line x1="0" x2="${W}" y1="${y(base)}" y2="${y(base)}" stroke="#9fb0b8" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>` : ''}${fill ? `<path d="M0 ${y(base ?? lo)}L${p}L${W} ${y(base ?? lo)}Z" fill="${col}" opacity=".12"/>` : ''}<path d="M${p}" fill="none" stroke="${col}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>` };

let SPY, DD, LIVE, TOP, PAGES, chart, seq = 0;
const view = () => new URLSearchParams(location.search).get('v') || '1';
async function show() {
  const t = decodeURIComponent(location.hash.slice(1)).toUpperCase().replace(/[^A-Z0-9.\-]/g, '') || 'NVDA', my = ++seq, S = $('#s');
  const none = () => null;
  const fast = location.origin === 'https://seoks.app' ? await get(`https://picker-api.3-34-169-45.sslip.io/quote?t=${encodeURIComponent(t)}`).then(x => x.q?.[t]).catch(none) : null;
  [SPY, DD, LIVE, TOP, PAGES] = await Promise.all([SPY || get('/ta/data/t/SPY.json').then(x => x.chart).catch(none), DD || get('/core/data/drawdown.json').catch(none), get('/chart/data/live.json').catch(none), TOP || get('/chart/data/index.json').catch(none), PAGES || get('/radar/v3/pages.json').then(x => x.pages).catch(none)]);
  let d, k; try { [d, k] = await Promise.all([get(`/chart/data/t/${t}.json`), get(`/ta/data/t/${t}.json`).catch(none)]) } catch (e) { S.innerHTML = `<p class="say">${esc(t)} 자료가 없습니다. 다른 티커를 넣어 주세요.</p>`; return }
  if (my !== seq) return;
  const ko = k?.subject?.name || d.name, v = d.view, q = fast || LIVE?.q?.[t], ny = q && new Date(q[2] * 1000).toLocaleDateString('en-CA', {timeZone: 'America/New_York'}), live = q && ny > d.asof ? {p: q[0], c: q[1], day: ny} : null, now = live ? live.p : d.price, chg = live ? live.c : d.chg1d;
  const day = s => `${+s.slice(5, 7)}월 ${+s.slice(8)}일`, [phase, body] = v.headline.includes(' — ') ? v.headline.split(' — ') : [d.phase, v.headline], money = s => esc(s).replace(/(\d[\d,]*\.\d{2})/g, '$$$1').replace(/·\$/g, ', $');
  const say = money(body).replace('버티면 분할매수, ', '버티면 나눠 사고, ').replace('분할매수', '나눠 사기').replace('매수를 검토', '사는 것을 검토').replace('반등 때', '올라갈 때'), [word, wc, who] = WORD[v.verdict] || [v.verdict, '', '지금은'];
  /* 같은 가격의 할 일은 한 줄로 모은다. 위에서부터 비싼 순서, 지금 가격이 제자리에 낀다 */
  const by = new Map(); v.plan.filter(p => STEP[p.do] && p.do !== '일부 매수').forEach(p => { const s = STEP[p.do]; by.set(p.price, [...(by.get(p.price) || []), s]) });
  const rows = [...by].sort((a, b) => b[0] - a[0]), gap = p => pct((p / now - 1) * 100);
  const tags = () => rows.map(([p, s]) => { const c = s.length > 1 ? 'k' : s[0][4]; return [p, s.length > 1 ? '갈림길' : s[0][3], {u: 'var(--up)', d: 'var(--down)', k: '#5b6b75'}[c], '#fff'] });
  const li = ([p, s]) => `<li><span class="p">${usd(p)}<small>${gap(p)}</small></span><span>${s.map(x => `<span class="r"><span class="w">${x[1]}</span><b class="${x[4] === 'k' ? '' : x[4]}">${x[2]}</b></span>`).join('')}</span></li>`, at = `<li class="now"><span class="p">${usd(now)}</span><span><b>지금${v.plan.some(p => p.do === '일부 매수') ? ', 일부 사기' : ''}</b></span></li>`;
  const ladder = `<ol class="lad">${rows.filter(r => r[0] > now).map(li).join('')}${at}${rows.filter(r => r[0] <= now).map(li).join('')}</ol>`;
  const A = d.model.angles.slice().sort((a, b) => b.score - a.score), m = Math.max(...A.map(a => Math.abs(a.score)), .5), why = `<ul class="why">${A.map(a => `<li><span>${ANG[a.angle] || a.angle}</span><i role="img" aria-label="${a.score > 0 ? '사는 쪽' : '파는 쪽'}"><u style="${a.score >= 0 ? 'left:50%' : 'right:50%'};width:${(Math.abs(a.score) / m * 50).toFixed(1)}%;background:var(--${a.score >= 0 ? 'up' : 'down'})"></u></i></li>`).join('')}</ul>`;
  const C = d.chart, ds = C.c.map((c, i) => C.ma200[i] ? (c / C.ma200[i] - 1) * 100 : null).slice(-252), dd = DD?.[t], atr = C.c.map((_, i) => i < 20 ? null : C.h.slice(i - 19, i + 1).reduce((s, h, j) => s + (h - C.l[i - 19 + j]) / C.c[i - 19 + j], 0) / 20 * 100).slice(-252), dist = ds[ds.length - 1], sw = atr[atr.length - 1];
  const F = [dd && ['1년 최고가에서', `<span class="${cl(dd.dd52)}">${pct(dd.dd52)}</span>`, `3년 중 가장 컸을 때 ${pct(dd.mdd3)}`, spark(dd.dd_w, {col: 'var(--down)', base: 0, fill: true})], ['200일 평균 가격보다', `<span class="${cl(dist)}">${pct(dist)}</span>`, dist < 0 ? '긴 흐름의 아래에 있습니다' : '긴 흐름의 위에 있습니다', spark(ds, {col: dist < 0 ? 'var(--down)' : 'var(--up)', base: 0, fill: true})], ['하루에 움직이는 폭', sw.toFixed(1) + '%', `${usd(now * sw / 100)} 정도는 하루에도 오르내립니다`, spark(atr)]].filter(Boolean);
  const facts = `<div class="fx">${F.map(([a, b, c, s]) => `<section class="card"><h2>${a}</h2><p class="v" style="color:var(--ink)">${b}</p><p>${c}</p>${s}</section>`).join('')}</div>`;
  const hit = d.model.hist, trust = `비슷한 점수였던 종목이 한 달 뒤 시장보다 더 오른 비율은 ${Math.round(hit.hit)}%입니다.`;
  const links = `<nav class="go">${d.top100 ? `<a href="/top100/#co-${t}">기업 한눈에</a>` : ''}${PAGES?.[t] ? `<a href="${PAGES[t].url}">실적 콜</a>` : ''}<form class="find"><input name="q" placeholder="다른 티커" aria-label="다른 티커" autocapitalize="characters" autocomplete="off" spellcheck="false"></form></nav>`;
  const head = `<header class="hd"><h1>${esc(ko)}<small>${t}</small></h1><p class="px"><b>${usd(now)}</b><span class="${cl(chg)}">${arrow(chg)} ${pct(chg, 2)}</span><small>${live ? `${day(live.day)} 가격, 판단은 ${day(d.asof)} 마감 가격으로` : `${day(d.asof)} 마감 가격`}</small></p>${links}</header>`;
  const box = '<section class="card cc"><div class="ck"></div></section>', whyBox = `<section class="card"><h2>이렇게 본 이유<small><span class="d">◀ 파는 쪽</span> · <span class="u">사는 쪽 ▶</span></small></h2>${why}</section>`;
  const V = view(); S.className = 'v' + V;
  if (V === '1') S.innerHTML = `${head}<div class="mid">${box}<section class="card ans"><p class="ph">${esc(phase)}, ${who}</p><p class="big ${wc}">${word}</p><p class="say">${say}</p>${ladder}<p class="trust">${trust}</p></section></div><div class="bot">${whyBox}${facts}</div>`;
  if (V === '2') { const L = w => v.plan.filter(p => STEP[p.do]?.[0] === w).map(p => `<li><span>${STEP[p.do][1]} ${STEP[p.do][2]}</span><b class="${STEP[p.do][4]}">${usd(p.price)}</b></li>`).join('');
    S.innerHTML = `${head}<div class="q"><section class="card"><h2>${esc(phase)}, ${who}</h2><p class="big ${wc}">${word}</p><p class="say">${say}</p></section><section class="card"><h2>새로 산다면</h2><ul class="lines">${L('new') || '<li>지금은 사는 계획이 없습니다.</li>'}</ul></section><section class="card"><h2>갖고 있다면</h2><ul class="lines">${L('own')}</ul></section></div><div class="low">${box}<div class="rt">${whyBox}<section class="card"><h2>얼마나 맞았나</h2><i class="hit"><u style="width:${hit.hit}%"></u></i><p style="font-size:15px">${trust}</p></section></div></div>` }
  if (V === '3') { const P = rows.map(r => r[0]).concat(now), lo0 = Math.min(...P), hi0 = Math.max(...P), pad = (hi0 - lo0) * .12, lo = lo0 - pad, hi = hi0 + pad, X = p => (p - lo) / (hi - lo) * 100, E = rows.slice().reverse();
    const cuts = [lo, ...E.map(e => e[0]), hi], zs = cuts.slice(0, -1).map((a, i) => { const b = cuts[i + 1], inn = now >= a && now < b, up = i > 0 && a >= now ? E[i - 1][1] : i < E.length && b <= now ? E[i][1] : null, s = up && up[up.length - 1]; return `<div class="z" style="left:${X(a)}%;width:${X(b) - X(a)}%;background:${inn ? '#dfe5e8' : s[4] === 'u' ? '#f3b9b9' : s[4] === 'd' ? '#bccdf4' : '#eceff1'};${i === 0 ? 'border-radius:12px 0 0 12px' : i === cuts.length - 2 ? 'border-radius:0 12px 12px 0;border:0' : ''}">${X(b) - X(a) > 9 ? inn ? word : s[2] : ''}</div>` }).join('');
    S.innerHTML = `${head}<section class="card rul"><div><p class="ph">${esc(phase)}, ${who}</p><p class="big ${wc}">${word}</p><p class="say" style="font-size:15px">${say}</p></div><div class="rz">${zs}${E.map(e => `<span class="e" style="left:${X(e[0])}%">${usd(e[0])}<small>${gap(e[0])}</small></span>`).join('')}<span class="n" style="left:${X(now)}%"><b>지금 ${usd(now)}</b></span></div></section><div class="low">${box}<div class="rt">${whyBox}<section class="card"><h2>얼마나 맞았나</h2><i class="hit"><u style="width:${hit.hit}%"></u></i><p style="font-size:15px">${trust}</p></section></div></div>` }
  $('.find').onsubmit = e => { e.preventDefault(); const q = e.target.q.value.trim(); if (q) location.hash = q.toUpperCase() };
  document.title = `${ko} ${t} 종목 화면`;
  chart?.destroy(); chart = null;
  const src = k?.chart || C, ch = {...src}; delete ch.s;                       // 타점의 날마다 답은 이 화면의 판단이 아니라서 뺀다
  const today = live && {t: live.day, c: live.p, done: true};
  chart = seoksChart($('.ck'), {subject: {ticker: t, name: ko}, detail: {numbers: {}}, chart: ch, ...(today ? {today} : {})}, {size: 'full', spy: SPY, tags});
  window.TextFit?.run?.(S);
}
addEventListener('hashchange', show); show().catch(e => { console.error(e); $('#s').innerHTML = '<p class="say">자료를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });
})();
