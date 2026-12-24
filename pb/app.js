{
const $ = (s, el = document) => el.querySelector(s), main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const keep = {get(k, d) { try { return JSON.parse(localStorage.getItem('pb.' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('pb.' + k, JSON.stringify(v)) } catch {} }};
const usd = v => v == null ? '' : '$' + (v < 1000 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US'));
const sgn = v => (Math.abs(v).toFixed(1) == 0 ? '' : v > 0 ? '+' : '−') + Math.abs(v).toFixed(1) + '%';
const pc = v => Math.round(v * 100) + '%', pt = v => Math.round(v), day = s => { const [, m, d] = s.split('-'); return `${+m}월 ${+d}일` };
const SAY = {buy: '사세요', wait: '기다리세요', avoid: '사지 마세요', sell: '파세요', trim: '일부만 파세요', hold: '계속 가져가세요'};
const APP = {f: '회사 가치', t: '주가 흐름', m: '시장 상황'}, ASK = {f: '실적에 비해 지금 주가가 적당한가', t: '주가가 오르고 있나', m: '지금 새로 사도 되는 시장인가'}, K = ['f', 't', 'm'];
const FLOW = {buy: '상승 흐름', wait: '아직 확인이 필요한 흐름', avoid: '하락 흐름'};   // 차트 앱의 '사지 마세요'가 종합한 답과 헷갈리지 않게 흐름으로만 말한다
const SEASON = {긴장: '불안합니다', 보통: '보통입니다', 잔잔함: '차분합니다'};
const wide = matchMedia('(min-width:1000px)'), roomy = matchMedia('(min-width:1000px) and (min-height:850px)');
let B, by, own = false;
let J, Q = {}, at = 0;                                     // 장중 재료(live.json), 받은 시세, 시세의 시각(초). 계산은 live.js

/* ── 화면 틀: 스크롤 없이 한 화면에 담고, 넘치는 것은 탭과 쪽으로 ── */
let eyes = [], place = '', pos = {};                       // pos: 시세가 바뀌어 다시 그려도 보던 쪽을 지킨다
const sweep = () => { eyes = eyes.filter(([el, o]) => el.isConnected || o.disconnect()) };
const tabs = (root, name, list, first = 0) => {                       // list: [이름, 개수, HTML, 그린 뒤 할 일]
  root.innerHTML = `<div class="tabs" role="tablist">${list.map(([l, n], i) => `<button type="button" role="tab" id="tab${i}" aria-controls="panel">${l}${n == null ? '' : `<small>${n}</small>`}</button>`).join('')}</div><div class="panel" id="panel" role="tabpanel"></div>`;
  const all = [...root.querySelectorAll('.tabs button')], P = $('.panel', root);
  const open = i => { all.forEach((b, j) => { b.setAttribute('aria-selected', i === j); b.tabIndex = i === j ? 0 : -1 }); P.setAttribute('aria-labelledby', 'tab' + i); keep.set('tab.' + name, i); place = location.hash + name + i; P.innerHTML = list[i][2]; P.scrollTop = 0; sweep(); list[i][3]?.(P) };
  all.forEach((b, i) => { b.onclick = () => { pos = {}; open(i) }; b.onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (d) { const j = (i + d + all.length) % all.length; pos = {}; open(j); all[j].focus() } } });
  open(Math.min(keep.get('tab.' + name, first), list.length - 1));
};
const pages = (box, items, h, colw = 1e9) => {             // 들어갈 만큼만 보이고 나머지는 쪽 넘김
  const me = place; let p = pos[me] || 0, was = '';
  const lay = () => {
    const cols = Math.max(1, Math.floor((box.clientWidth + 48) / (colw + 48))), fit = H => Math.max(1, Math.floor(H / h)) * cols, H = box.clientHeight;
    const per = fit(H) >= items.length ? fit(H) : fit(H - 52), n = Math.max(1, Math.ceil(items.length / per)); p = Math.min(p, n - 1);
    const key = [cols, per, p].join(); if (key === was) return; was = key;
    box.innerHTML = `<div class="pg" style="grid-template-columns:repeat(${cols},minmax(0,1fr));grid-auto-rows:${h}px">${items.slice(p * per, (p + 1) * per).join('')}</div>${n > 1 ? `<div class="pn"><button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span aria-live="polite">${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button></div>` : ''}`;
    box.querySelectorAll('.pn button').forEach(b => b.onclick = () => { p += +b.dataset.g; pos[me] = p; lay(); ($(`[data-g="${b.dataset.g}"]:not([disabled])`, box) || $('.pn button:not([disabled])', box))?.focus() });
  };
  const o = new ResizeObserver(lay); o.observe(box); eyes.push([box, o]);
};

/* ── 찾기 ── */
const q = $('#q'), hits = $('#hits'); let sel = 0, found = [];
const flat = s => String(s).toUpperCase().replace(/\s+/g, '');
const search = s => {
  s = flat(s); if (!s) return [];
  const rank = r => { const t = r.t, n = flat(r.n); return t === s ? 0 : n === s ? 1 : t.startsWith(s) ? 2 : n.startsWith(s) ? 3 : n.includes(s) ? 4 : 9 };
  return [...by.values()].map(r => [rank(r), r]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0] || a[1].t.length - b[1].t.length).slice(0, 7).map(x => x[1]);
};
const list = () => {
  hits.hidden = !found.length; q.setAttribute('aria-expanded', !hits.hidden);
  hits.innerHTML = found.map((r, i) => `<li role="option" id="h${i}" data-t="${esc(r.t)}" aria-selected="${i === sel}"><i class="${r.buy?.a || ''}"></i><b>${esc(r.t)}</b><span>${esc(r.n)}</span></li>`).join('');
  found.length ? q.setAttribute('aria-activedescendant', 'h' + sel) : q.removeAttribute('aria-activedescendant');
};
const close = () => { found = []; list() }, go = t => { close(); q.value = ''; q.blur(); location.hash = t };
q.addEventListener('input', () => { if (B) { found = search(q.value); sel = 0; list() } });
q.addEventListener('keydown', e => { if (/^Arrow(Up|Down)$/.test(e.key)) { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + found.length) % (found.length || 1); list() } if (e.key === 'Escape') close() });
q.addEventListener('blur', () => setTimeout(close, 150));
hits.addEventListener('pointerdown', e => { const li = e.target.closest('li'); if (li) { e.preventDefault(); go(li.dataset.t) } });
$('#find').addEventListener('submit', e => { e.preventDefault(); const s = q.value.trim(); if (!B || !s) return; const r = found[sel] || search(s)[0]; go(r ? r.t : flat(s).replace(/[^A-Z0-9.\-]/g, '') || 'now') });

/* ── 순위 ── */
const lamp = (a, t) => `<i class="dot ${a}"></i>${t}`;
const two = (l, s) => `<span class="lg">${l}</span><span class="sh">${s}</span>`;   // 휴대폰에서는 짧은 이름
const MARKET = {buy: ['시장만 보면 사도 될 때', '가격이 적당한 회사만 "사세요"입니다.'], wait: ['시장만 보면 기다릴 때', '가격이 적당한 회사는 지금도 "사세요"입니다.'], avoid: ['시장만 보면 사지 않을 때', '가격이 적당한 회사도 지금은 기다립니다.']};
/* 방아쇠: 무엇이 일어나면, 지금에서 얼마나 떨어졌고, 한 달 안에 닿을 가능성은, 그러면 어떻게 되나.
   퍼센트는 오를 확률로 읽히기 쉬워 무엇의 가능성인지 늘 바로 옆이나 위에 적는다 */
/* 답은 신호등 세 색으로 칠하되 색만으로 말하지 않게 늘 글자와 함께 쓴다 */
const COLOR = Object.fromEntries(Object.entries(SAY).map(([k, v]) => [v, k])), chip = a => `<mark class="${a}">${SAY[a]}</mark>`, say = s => esc(s).replace(/&quot;(.+?)&quot;/g, (m, w) => COLOR[w] ? chip(COLOR[w]) : m);
const odds = p => p == null ? '' : p < .01 ? '1% 미만' : pc(p), far = (g, hit) => hit ? `지금 이미 이보다 ${hit === '위' ? '높음' : '낮음'}` : (Math.abs(g) * 100).toFixed(1) == 0 ? '지금 주가와 거의 같음' : `지금보다 ${(Math.abs(g) * 100).toFixed(1)}% ${g > 0 ? '높은' : '낮은'} 가격`;
const trig = (o, name = '') => `<div class="tg ${o.k}">${name}<b class="w">${o.by ? day(o.by) : esc(o.what)}<small>${o.by ? esc(o.what) : o.gap == null ? '' : far(o.gap, o.hit)}</small></b><span class="pb">${o.hit ? '<span><small>이대로 마감하면</small></span>' : o.p == null ? '' : `<span><em>${odds(o.p)}</em> <small>그럴 가능성</small></span><u><i style="width:${o.p * 100}%"></i></u>`}</span><p>${say(o.then)}</p></div>`;
const flips = r => (r.buy.next || []).find(o => (o.hit || o.p >= .5) && (o.k === 'answer' || o.k === 'risk' && r.buy.a === 'buy'));   // 답이 바뀌거나, 사라는 회사의 차트 표시가 바뀌는 것 가운데 가능성이 절반을 넘는 것만
const three = (s, side) => `<span class="three">${['f', 't'].map(k => `<span class="${side === 'sell' ? '' : k}"><em>${APP[k]}<s>${side === 'sell' ? '로 본 팔 이유' : ''}</s></em><b>${pt(s[k])}</b><u><i style="width:${s[k]}%"></i></u></span>`).join('')}</span>`;   // 매크로 점수는 모든 회사가 같아 줄마다 적지 않는다
const risky = (r, side) => side === 'buy' && r.buy.a === 'buy' && r.c === 'avoid';
/* 급락 위험은 출렁임으로 잰 비율이 S&P 500 전체보다 높을 때만, 차트가 꺾인 것은 꺾였다고만 말한다(ta/risk.json) */
const wild = r => B.crash && r.cr > B.crash, flag = (r, side) => side !== 'buy' || r.buy.a !== 'buy' ? '' : wild(r) ? '급락 위험 높은 편' : risky(r, side) ? '주가 흐름 나쁨' : '';
const row = side => (r, i) => `<a class="row ${r[side].a}" href="#${esc(r.t)}"><i class="rk">${i + 1}</i><span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)}${r.est ? ' · 추정' : ''}${side !== 'sell' && !flag(r, side) && !r[side].soon ? `<span class="sh"> · ${usd(r.px)} ${r.chg == null ? '' : sgn(r.chg * 100)}</span>` : ''}${r[side].soon ? ` · 이대로면 ${SAY[r[side].soon]}` : side === 'sell' ? ' · ' + SAY[r.sell.a] : flag(r, side) ? ' · ' + flag(r, side) : ''}</small></span>${three(r[side].s, side)}<span class="pr">${usd(r.px)}<small>${r.chg == null ? '' : sgn(r.chg * 100)}</small></span><b class="sc" aria-label="${pt(r[side].v)}점">${pt(r[side].v)}</b></a>`;
const gauge = z => `<div class="gauge"><p><b>시장 불안 정도</b><b>${pt(z.stress * 100)}<small> / 100</small></b></p><u><i style="left:${z.stress * 100}%"></i></u><p class="sub" data-textfit="off"><span>차분함</span><span>최근 3년과 비교, 보통이 50</span><span>불안함</span></p></div>`;
const parts = z => `<ul class="meter">${z.parts.map(p => `<li><span data-textfit="off">${esc(p.name)}</span><b>${p.value}</b><u><i style="width:${p.value}%"></i></u></li>`).join('')}</ul>`;
const market = () => `<div class="mk"><h2>${MARKET[B.macro.entry][0]}</h2><p data-textfit="off">${rule(MARKET[B.macro.entry][1])}</p></div>`;
/* 가격은 맞지만 클로드와 아스트라의 어닝콜 확인이 남은 회사(12/24 석스님 결정). mt는 확인이 어디까지 왔는지 한 문장 */
const unread = r => ['none', 'old'].includes(r.mk);          // 살 회사가 없는 것과 아직 읽지 않은 것을 나눠 보인다
const CHECK = '클로드와 아스트라가 어닝콜을 따로 읽고 둘 다 탄탄하다고 본 회사';
const rule = s => B.moat ? s.replace('가격이 적당한 회사만', '가격이 적당하고 두 AI가 탄탄하다고 본 회사만').replace('가격이 적당한 회사는', '가격이 적당하고 두 AI가 탄탄하다고 본 회사는') : s;
const spx = () => { const v = Q['^GSPC']; return v && at && v[1] != null ? `<span class="ix">${clock(at)} S&P 500 ${sgn(v[1]) || '0.0%'}</span>` : '' };
const now = () => {
  document.title = '석스 콜'; const z = B.season;
  main.innerHTML = `<section class="split"><div class="side"><div><p class="now" data-textfit="off">${day(B.asof)} 종가로 본 미국 시장은<span class="sh">불안 ${pt(z.stress * 100)} · 보통 50</span>${spx()}</p><h1 class="big word" style="--n:${SEASON[z.name].length}" data-textfit="off">${SEASON[z.name]}</h1></div>
    ${gauge(z)}${parts(z)}${market()}</div><div class="body"></div></section>`;
  const F = [['all', 'S&P 500 전체'], ['ndx100', '나스닥100'], ['top50', '큰 회사 50곳']];
  const draw = () => {
    const f = keep.get('set', 'all'), ok = B.sets[f] && new Set(B.sets[f]), rows = B.rows.filter(r => !ok || ok.has(r.t));
    const pick = (side, ...a) => rows.filter(r => a.includes(r[side].a)).sort((x, y) => x[side].rank - y[side].rank);
    const bar = note => `<div class="filt" role="group" aria-label="범위">${F.map(([k, n]) => `<button type="button" data-f="${k}" aria-pressed="${k === f}">${n}</button>`).join('')}</div><p class="ex">${note}</p><div class="fill"></div>`;
    const near = pick('buy', 'wait').filter(r => r.mt), unseen = near.filter(unread), failed = near.filter(r => !unread(r));
    const tab = (name, side, note, ...a) => { const L = Array.isArray(a[0]) ? a[0] : pick(side, ...a).filter(r => side === 'sell' || !r.mt); return [name, L.length, bar(note), P => { P.querySelectorAll('.filt button').forEach(b => b.onclick = () => { keep.set('set', b.dataset.f); draw(); $(`[data-f="${b.dataset.f}"]`)?.focus() });
      L.length ? pages($('.fill', P), L.map(row(side)), 66) : $('.fill', P).innerHTML = `<p class="sub">${B.moat && a[0] === 'buy' ? `지금은 없습니다. ${CHECK}에만 "사세요"라고 답합니다.${near.length ? ` 가격이 맞는 ${near.length}곳 가운데 ${unseen.length}곳은 아직 읽지 않았고, ${failed.length}곳은 읽었지만 통과하지 못했습니다.` : ''}` : '이 범위에는 해당하는 회사가 없습니다.'}</p>` }] };
    const soon = rs => {                                    // 가능성 큰 순서
      const L = rs.flatMap(r => { const o = flips(r); return o ? [[o, r]] : [] }).sort((a, b) => !!b[0].hit - !!a[0].hit || b[0].p - a[0].p);
      return [B.moat ? '바뀔 곳' : two('답이 바뀔 수 있음', '바뀔 수 있음'), L.length, bar('%는 <b>한 달 안에 하루라도 그렇게 마감할 가능성</b>입니다. 주가가 오를 확률이 아닙니다.'), P => { P.querySelectorAll('.filt button').forEach(b => b.onclick = () => { keep.set('set', b.dataset.f); draw(); $(`[data-f="${b.dataset.f}"]`)?.focus() });
        L.length ? pages($('.fill', P), L.map(([o, r]) => `<a class="go" href="#${esc(r.t)}">${trig(o, `<span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)} · <i class="dot ${r.buy.a}"></i>${SAY[r.buy.a]}</small></span>`)}</a>`), 74) : $('.fill', P).innerHTML = `<p class="sub">${B.rows[0].buy.next ? '이 범위에는 해당하는 회사가 없습니다.' : '새 순위를 만드는 중입니다. 저녁 7시 전에 채워집니다.'}</p>` }];
    };
    tabs($('.body'), B.moat ? 'now3' : 'now', [tab(lamp('buy', '사세요'), 'buy', B.moat ? '실적에 비해 주가가 적당하고, 두 AI가 어닝콜을 읽고 탄탄하다고 본 회사입니다.' : '실적에 비해 주가가 적당한 회사입니다. 순위가 높다고 더 오른다는 뜻은 아닙니다.', 'buy'),
      ...(B.moat ? [tab('읽기 전', 'buy', '가격은 맞지만 두 AI가 최근 어닝콜을 아직 읽지 않은 회사입니다. 읽고 모두 탄탄하다고 보면 "사세요"로 바뀝니다.', unseen), tab(two('통과 못 함', '탈락'), 'buy', '가격은 맞고 어닝콜도 읽었지만, 두 AI가 모두 탄탄하다고 보지는 않은 회사입니다.', failed)] : []), soon(rows), tab(lamp('wait', two('기다리세요', '기다림')), 'buy', '아직 조금 비싸거나 더 확인할 것이 있는 회사입니다.', 'wait'), tab(lamp('avoid', two('사지 마세요', '피하기')), 'buy', '실적에 비해 너무 비싸거나 실적이 기준에 못 미치는 회사입니다.', 'avoid'), tab(lamp('sell', '파세요'), 'sell', '이미 갖고 있다면 전부 또는 일부를 팔 회사입니다.', 'sell', 'trim'),
      [B.moat ? '보류' : two('판단 보류', '보류'), B.later.length, '<p class="ex">자료가 부족하거나 계산이 맞지 않아 답하지 않은 회사입니다.</p><div class="fill"></div>', P => pages($('.fill', P), B.later.map(r => `<div class="late"><b>${esc(r.n)}</b> ${esc(r.t)}<p>${esc(r.later)}</p></div>`), 104, 340)]], near.length && !pick('buy', 'buy').length ? (unseen.length ? 1 : 2) : 0);
  };
  draw();
};

/* ── 종목 ── */
const stock = t => {
  const r = by.get(t);
  if (!r?.buy) { main.innerHTML = `<section class="page miss"><div><h2>${r ? `${esc(r.n)}: 지금은 판단할 수 없습니다` : `${esc(t)}: 순위에 없는 종목입니다`}</h2><p class="lead">${r ? esc(r.later) : '이 화면은 S&P 500에 든 회사만 다룹니다. 그 가운데 자료가 아직 없는 회사도 빠져 있습니다. 주가 흐름만 보려면 타점 앱에서 찾아보세요.'}</p><p class="lead"><a href="/ta/#${esc(t)}">타점에서 ${esc(t)} 보기</a></p></div></section>`; return }
  document.title = `${r.n} · 석스 콜`;
  const draw = () => {
    const side = own ? 'sell' : 'buy', x = r[side], w = B.weights;
    main.innerHTML = `<section class="split"><div class="side ans ${x.a}"><div><h1>${esc(r.n)} ${esc(r.t)}</h1><p class="px"><b>${usd(r.px)}</b><span>${r.chg == null ? '' : sgn(r.chg * 100)}</span><span class="wd">${r.wd || day(B.asof) + ' 종가'}</span></p></div>
      <div class="who" role="group" aria-label="이 종목을 갖고 있나요"><button type="button" data-o="" aria-pressed="${!own}">안 갖고 있어요</button><button type="button" data-o="1" aria-pressed="${own}">갖고 있어요</button></div>
      <p class="big">${SAY[x.a]}${r.est ? '<small class="gs">추정</small>' : ''}</p>${r.est ? '<p class="prov" data-textfit="off"><b>답과 가격은 추정</b>주식 수가 자료마다 달라 추정한 값으로 계산했습니다.</p>' : ''}${!own && r.mt ? `<p class="prov" data-textfit="off"><b>${unread(r) ? '가격은 맞고 아직 읽지 않은 회사' : '가격은 맞고 더 확인할 회사'}</b>${esc(r.mt)}</p>` : ''}${x.soon ? `<p class="prov" data-textfit="off"><b>${r.live} "${SAY[x.soon]}"로 바뀝니다</b>${two(`위의 답은 ${day(J.asof)} 종가 기준입니다.`, '')}</p>` : ''}${flag(r, side) ? `<p class="warn"><b>${flag(r, side)}</b>${risky(r, side) ? '가격은 적당하지만 주가는 하락 흐름입니다. ' : ''}${B.crash && r.cr ? `주가 변동성이 이 정도인 회사는 과거 100번 중 ${pt(r.cr * 100)}번꼴로 석 달 안에 20% 넘게 떨어졌습니다. 큰 회사 전체로는 ${pt(B.crash * 100)}번입니다.` : ''}</p>` : ''}${!own && r.con && x.a === 'buy' ? `<p class="prov con"><b>가장 센 반대</b>${esc(r.con)}</p>` : ''}
      <p class="tot"><b>${pt(x.v)}</b><span data-textfit="off">${own ? '팔' : '살'} 이유 점수(100점 만점)<br>"${SAY[x.a]}" ${B.rows.filter(q => q[side].a === x.a).length}곳 중 ${x.rank}위</span></p>
      ${x.a === 'wait' && x.re ? `<p class="say wd" data-textfit="off">늦어도 ${day(x.re)}에는 다시 판단합니다.</p>` : ''}</div><div class="body"></div></section>`;
    const link = {f: ['/fund/#' + r.t, r.fl, r.say[0]], t: ['/ta/#' + r.t, FLOW[r.c] || r.tl, r.say[1]], m: ['/regime/', B.macro.label, B.macro.line]};
    const ul = a => `<ul class="list">${a.map(s => `<li>${esc(s)}</li>`).join('')}</ul>`, flip = `<div class="tgs"><p class="th"><b>이렇게 되면</b><span>한 달 안에</span><span>이렇게 바뀝니다</span></p>${!own && r.mt ? trig({k: 'answer', what: '두 AI가 어닝콜을 읽고 모두 탄탄하다고 보면', then: '"사세요"로 바뀝니다'}) : ''}${x.next?.length ? x.next.map(o => trig(o)).join('') : `<p class="sub">${x.next ? '답이 바뀌는 가격을 따로 정해 두지 않은 회사입니다.' : '새 순위를 만드는 중입니다. 저녁 7시 전에 채워집니다.'}</p>`}${x.next?.some(o => o.p != null) ? '<p class="sub ex">%는 한 달 안에 하루라도 그렇게 마감할 가능성입니다. 주가가 오를 확률이 아닙니다.</p>' : ''}${!own && r.con && x.a === 'buy' ? `<p class="con2"><b>가장 센 반대</b>${esc(r.con)}</p>` : ''}</div>`;
    const apps = `<div class="apps">${K.map(k => `<a class="${k}" href="${esc(link[k][0])}"><span class="n"><span>${APP[k]}</span><b>${pt(x.s[k])}</b><small>${pc(w[k])} 반영</small></span><span><h3>${esc(link[k][1])}<small>${ASK[k]}${k === 't' ? ` · ${day(J?.asof > B.asof ? J.asof : B.asof)} 종가 기준` : ''}</small></h3><p class="sub">${esc(link[k][2])}</p></span><em aria-hidden="true">›</em></a>`).join('')}</div>`;
    const other = ['다른 앱은', null, '<div class="oth"></div>', P => { P.className = 'panel'; Others.show($('.oth', P), 'pb', r.t) }];
    if (roomy.matches) {                                   // 한 장에 다 담는다. 아래 세 칸에 이미 있는 문장은 다시 쓰지 않는다
      const said = [...r.say, B.macro.line], own1 = [x.line, ...x.why].filter((s, i, a) => a.indexOf(s) === i && !said.includes(s));
      const one = `${own1.length ? `<section class="because"><h2 class="ah">왜 이 답인가</h2>${own1.map(s => `<p>${esc(s)}</p>`).join('')}</section>` : ''}<section><h2 class="ah">답이 바뀌는 때</h2>${flip}</section><section class="gr"><h2 class="ah">세 가지로 나눠 보면</h2>${apps}</section>`;
      tabs($('.body'), 'stock1', [['한눈에', null, one, b => {
        b.className = 'panel body one';
        for (const c of ['t1', 't2', 't3']) if (b.scrollHeight > b.clientHeight + 1) b.classList.add(c);   // 바뀌는 때가 많은 회사는 줄 사이부터 줄인다
      }], other]);
    } else tabs($('.body'), 'stock', [['답이 바뀌는 때', null, flip], ['이유', null, ul([x.line, ...x.why])], ['세 가지 근거', null, apps], other]);
    main.querySelectorAll('.who button').forEach(b => b.onclick = () => { own = !!b.dataset.o; draw(); $(`[data-o="${own ? 1 : ''}"]`).focus() });
  };
  draw();
};

/* ── 시장(휴대폰과 작은 화면. 넓은 화면은 왼쪽 칸에 같은 내용이 늘 보인다) ── */
const why = () => {
  document.title = '시장 · 석스 콜'; const z = B.season;
  main.innerHTML = `<section class="page mkt"><div><p class="now" data-textfit="off">${day(B.asof)} 종가로 본 미국 시장은</p><h1 class="big word" style="--n:${SEASON[z.name].length}" data-textfit="off">${SEASON[z.name]}</h1></div>${gauge(z)}${parts(z)}${market()}<p><a class="more" href="/regime/">시장 국면 앱에서 자세히 보기 ›</a></p></section>`;
};

/* ── 장중 값: 지금 주가로 답과 점수와 순위를 다시 낸다 ── */
const L = window.PBLive, clock = s => { const [h, m] = new Date(s * 1000).toLocaleTimeString('en-GB', {timeZone: 'Asia/Seoul'}).split(':'); return `${+h}:${m}` };
const kst = () => new Date(Date.now() + 324e5).toISOString().slice(0, 10), num = v => (v < 1000 ? v.toFixed(v < 100 ? 1 : 0) : Math.round(v).toLocaleString('en-US'));
const PRICE = {buy: ['가격이 적당함', '기준인 연 9%를 넘습니다'], wait: ['조금 비쌈', '사는 데 필요한 여유에 못 미칩니다'], avoid: ['비쌈', '최소 기준인 연 6.5%에도 못 미칩니다']};
const lines = (o, p, vol) => o.next?.map(n => { const m = n.what.match(/(S&P 500이 |\$)([\d,.]*\d)\S* (위|아래)/); if (!m) return n; const ix = m[1] !== '$', now = ix ? Q['^GSPC']?.[0] : p; if (!now) return n;
  const gap = +m[2].replace(/,/g, '') / now - 1, hit = m[3] === '위' ? gap < 0 : gap > 0; return {...n, gap, hit: hit && !/이틀/.test(n.what) && m[3], p: n.p == null || ix ? n.p : L.reach(J, gap, vol)} });
/* 답, 점수, 순위는 확정된 종가로만 낸다(12/23 05:22 석스님 "매수매도 판단은 미리 해둔게 좋으니"). 지금 값으로는 가격과 선까지의 거리, 그리고 이대로 마감하면 바뀔 답(soon)만 낸다 */
const today = () => {
  const done = !L.open() || L.ny(Date.now()).min >= 960, T = kst(), w = B.weights, newer = J.asof > B.asof; at = 0;
  for (const r of B.rows) {
    const q = J.q[r.t], b = r.base; Object.assign(r, JSON.parse(JSON.stringify(b)), {wd: null}); if (!q) continue;
    if (newer) {                                           // 점수판보다 새 종가가 확정돼 있으면 그 종가로 답을 다시 낸다
      const t = L.settled(q[0]), p = q[0][0], f = L.fund(q[1], p), a = L.decide(J, f, t, q[1][6], T), same = f.entry === b.f && t.state === b.c;
      const mt = b.mt && f.entry === 'wait' && f.er >= .09 ? b.mt : null;   // 새 종가로도 가격이 맞을 때만
      Object.assign(r, {px: p, chg: p / b.px - 1, mt, f: f.entry, c: t.state, fl: b.mt && !mt ? PRICE[f.entry][0] : f.entry === b.f ? b.fl : PRICE[f.entry][0], wd: `${day(J.asof)} 종가`,
        say: [`주가 ${num(p)}달러에 사면 매년 약 ${(f.er * 100).toFixed(1)}%의 수익을 기대할 수 있다고 추정합니다. ${mt || PRICE[f.entry][1] + '.'}`, t.state === b.c ? b.say[1] : `${day(J.asof)} 종가로 ${FLOW[t.state]}${t.state === 'buy' ? '이 됐습니다' : '으로 바뀌었습니다'}.`]});
      for (const [side, key] of [['buy', 'entry'], ['sell', 'holder']]) { const o = b[side], s = {f: f[side], t: t[side], m: o.s.m};
        r[side] = {...o, a: a[key], s, v: Math.round((w.f * s.f + w.t * s.t + w.m * s.m) * 10) / 10, line: r.say[0], why: same && a[key] === o.a ? o.why : [r.say[1], B.macro.line], next: lines(o, p, q[0][12])} }
    }
    const v = Q[r.t], k = L.kind(J, q[0], v); if (k !== 'today' && k !== 'stale') continue;
    const p = v[0], t = k === 'today' ? L.tech(q[0], p, J.ta) : null, a = t && L.decide(J, L.fund(q[1], p), t, q[1][6], T); at = Math.max(at, v[2]);
    Object.assign(r, {px: p, chg: p / (v[3] || q[0][0]) - 1, wd: done ? `${day(L.ny(v[2] * 1000).day)} 종가` : `${clock(v[2])} 시세`, live: done ? '확정되면' : '이대로 마감하면',
      say: r.say.map(x => x.replace(/^지금 주가/, '종가')), buy: {...r.buy, line: r.buy.line.replace(/^지금 주가/, '종가')}, sell: {...r.sell, line: r.sell.line.replace(/^지금 주가/, '종가')}});
    for (const [side, key] of [['buy', 'entry'], ['sell', 'holder']]) { const o = r[side]; o.next = lines(o, p, q[0][12]); o.soon = a && a[key] !== o.a ? a[key] : null }
  }
  if (newer) for (const side of ['buy', 'sell']) { const n = {}; [...B.rows].sort((x, y) => y[side].v - x[side].v || y[side].s.f - x[side].s.f || (x.t < y.t ? -1 : 1)).forEach(r => { r[side].rank = n[r[side].a] = (n[r[side].a] || 0) + 1 }) }
  const base = `답은 ${day(newer ? J.asof : B.asof)} 종가`; $('#asof').textContent = at ? `${base} · 가격은 ${done ? `${day(L.ny(at * 1000).day)} 종가` : clock(at)}` : base;
};
let full = 0, busy = false;
const tick = async first => {                              // 열어 둔 회사는 15초, 모든 회사는 1분마다
  if (busy || document.hidden || !first && !L.open()) return; busy = true;
  try {
    const h = decodeURIComponent(location.hash.slice(1)).toUpperCase(), all = first || Date.now() - full > 55e3;
    const got = await L.quotes(all ? ['^GSPC', ...B.rows.map(r => r.t)] : by.get(h)?.buy ? ['^GSPC', h] : []);
    if (all) full = Date.now(); const news = Object.keys(got).filter(t => t[0] !== '^' && (got[t][0] !== Q[t]?.[0] || got[t][2] - (Q[t]?.[2] || 0) > 50)); Object.assign(Q, got); if (!news.length) return; today();
    if (document.activeElement === q) return; const id = document.activeElement?.id, down = ['.panel', '.side'].map(c => [c, $(c)?.scrollTop || 0]), y = scrollY;
    route(); if (id) document.getElementById(id)?.focus({preventScroll: true}); down.forEach(([c, n]) => { if (n && $(c)) $(c).scrollTop = n }); if (y) scrollTo(0, y);
  } finally { busy = false }
};
const start = async () => {
  if (!L) return; J = await fetch('live.json', {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null);
  if (!J || J.policy !== B.policy) return; if (J.asof > B.asof) { today(); route() }
  await tick(true); setInterval(() => tick(), 15e3); document.addEventListener('visibilitychange', () => tick());
};

const route = () => {
  if (!B) return; const h = decodeURIComponent(location.hash.slice(1)) || 'now', v = {now, why, test: now}[h];
  document.querySelectorAll('nav a').forEach(a => a.dataset.v === h ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  v ? v() : stock(h.toUpperCase()); sweep();
};
addEventListener('hashchange', route); wide.addEventListener('change', route); roomy.addEventListener('change', route);
fetch('board.json', {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(r.status); return r.json() }).then(b => {
  B = b; by = new Map([...b.rows, ...b.later].map(r => [r.t, r]));
  for (const r of b.rows) r.base = JSON.parse(JSON.stringify(r));
  const old = (Date.now() - Date.parse(b.asof)) / 864e5 > 5;
  $('#asof').textContent = `${day(b.asof)} 미국 종가${old ? ' · 갱신이 늦었습니다' : ''}`; route(); start();
}).catch(() => { main.innerHTML = '<p class="load">순위를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });
}
