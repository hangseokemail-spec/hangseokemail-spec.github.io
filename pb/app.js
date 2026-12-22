{
const $ = (s, el = document) => el.querySelector(s), main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const keep = {get(k, d) { try { return JSON.parse(localStorage.getItem('pb.' + k)) ?? d } catch { return d } }, set(k, v) { try { localStorage.setItem('pb.' + k, JSON.stringify(v)) } catch {} }};
const usd = v => v == null ? '' : '$' + (v < 1000 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US'));
const sgn = v => (Math.abs(v).toFixed(1) == 0 ? '' : v > 0 ? '+' : '−') + Math.abs(v).toFixed(1) + '%';
const pc = v => Math.round(v * 100) + '%', pt = v => Math.round(v), day = s => { const [, m, d] = s.split('-'); return `${+m}월 ${+d}일` };
const SAY = {buy: '사세요', wait: '기다리세요', avoid: '사지 마세요', sell: '파세요', trim: '일부만 파세요', hold: '계속 가져가세요'};
const APP = {f: '펀더멘털', t: '차트', m: '매크로'}, K = ['f', 't', 'm'];
const SEASON = {긴장: '흔들리는 장', 보통: '보통인 장', 잔잔함: '잔잔한 장'};
const wide = matchMedia('(min-width:1000px)'), roomy = matchMedia('(min-width:1000px) and (min-height:850px)');
let B, by, T, own = false;

/* ── 화면 틀: 스크롤 없이 한 화면에 담고, 넘치는 것은 탭과 쪽으로 ── */
let eyes = [];
const sweep = () => { eyes = eyes.filter(([el, o]) => el.isConnected || o.disconnect()) };
const tabs = (root, name, list) => {                       // list: [이름, 개수, HTML, 그린 뒤 할 일]
  root.innerHTML = `<div class="tabs" role="tablist">${list.map(([l, n], i) => `<button type="button" role="tab" id="tab${i}" aria-controls="panel">${l}${n == null ? '' : `<small>${n}</small>`}</button>`).join('')}</div><div class="panel" id="panel" role="tabpanel"></div>`;
  const all = [...root.querySelectorAll('.tabs button')], P = $('.panel', root);
  const open = i => { all.forEach((b, j) => { b.setAttribute('aria-selected', i === j); b.tabIndex = i === j ? 0 : -1 }); P.setAttribute('aria-labelledby', 'tab' + i); keep.set('tab.' + name, i); P.innerHTML = list[i][2]; P.scrollTop = 0; sweep(); list[i][3]?.(P) };
  all.forEach((b, i) => { b.onclick = () => open(i); b.onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (d) { const j = (i + d + all.length) % all.length; open(j); all[j].focus() } } });
  open(Math.min(keep.get('tab.' + name, 0), list.length - 1));
};
const pages = (box, items, h, colw = 1e9) => {             // 들어갈 만큼만 보이고 나머지는 쪽 넘김
  let p = 0, was = '';
  const lay = () => {
    const cols = Math.max(1, Math.floor((box.clientWidth + 48) / (colw + 48))), fit = H => Math.max(1, Math.floor(H / h)) * cols, H = box.clientHeight;
    const per = fit(H) >= items.length ? fit(H) : fit(H - 52), n = Math.max(1, Math.ceil(items.length / per)); p = Math.min(p, n - 1);
    const key = [cols, per, p].join(); if (key === was) return; was = key;
    box.innerHTML = `<div class="pg" style="grid-template-columns:repeat(${cols},minmax(0,1fr));grid-auto-rows:${h}px">${items.slice(p * per, (p + 1) * per).join('')}</div>${n > 1 ? `<div class="pn"><button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span aria-live="polite">${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button></div>` : ''}`;
    box.querySelectorAll('.pn button').forEach(b => b.onclick = () => { p += +b.dataset.g; lay(); ($(`[data-g="${b.dataset.g}"]:not([disabled])`, box) || $('.pn button:not([disabled])', box))?.focus() });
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
const two = (l, s) => `<span class="lg">${l}</span><span class="sh">${s}</span>`;   // 휴대폰에서는 짧은 이름
const MARKET = {buy: ['시장 전체로는 사도 될 때', '값이 맞는 회사만 사세요로 답합니다.'], wait: ['시장 전체로는 기다릴 때', '그래도 값이 맞는 회사는 사세요로 답합니다. 과거 이런 장에서는 기다렸다 사도 값이 싸지지 않았습니다.'], avoid: ['시장 전체로는 사지 않을 때', '값이 맞는 회사도 지금은 사세요로 답하지 않습니다.']};
/* 방아쇠: 무엇이 일어나면, 지금에서 얼마나 떨어졌고, 한 달 안에 닿을 가능성은, 그러면 어떻게 되나 */
const odds = p => p == null ? '' : p < .01 ? '1% 미만' : pc(p), far = g => g == null ? '' : sgn(g * 100);
const trig = (o, name = '') => `<div class="tg ${o.k}">${name}<b class="w">${o.by ? day(o.by) : esc(o.what)}<small>${o.by ? esc(o.what) : o.gap == null ? '' : `지금에서 ${far(o.gap)}`}</small></b><span class="pb">${o.p == null ? '' : `<em>${odds(o.p)}</em><u><i style="width:${o.p * 100}%"></i></u>`}</span><p>${esc(o.then)}</p></div>`;
const flips = r => (r.buy.next || []).find(o => o.p >= .5 && (o.k === 'answer' || o.k === 'risk' && r.buy.a === 'buy'));   // 답이 바뀌거나, 사라는 회사의 차트 표시가 바뀌는 것 가운데 가능성이 절반을 넘는 것만
const three = (s, side) => `<span class="three">${['f', 't'].map(k => `<span class="${side === 'sell' ? '' : k}"><em>${APP[k]}<s>${side === 'sell' ? ' 팔 점수' : ''}</s></em><b>${pt(s[k])}</b><u><i style="width:${s[k]}%"></i></u></span>`).join('')}</span>`;   // 매크로 점수는 모든 회사가 같아 줄마다 적지 않는다
const risky = (r, side) => side === 'buy' && r.buy.a === 'buy' && r.c === 'avoid';
/* 급락 위험은 출렁임으로 잰 비율이 S&P 500 전체보다 높을 때만, 차트가 꺾인 것은 꺾였다고만 말한다(ta/risk.json) */
const wild = r => B.crash && r.cr > B.crash, flag = (r, side) => side !== 'buy' || r.buy.a !== 'buy' ? '' : wild(r) ? '급락 위험 높은 편' : risky(r, side) ? '차트가 꺾임' : '';
const row = side => (r, i) => `<a class="row ${r[side].a}" href="#${esc(r.t)}"><i class="rk">${i + 1}</i><span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)}${side !== 'sell' && !flag(r, side) ? `<span class="sh"> · ${usd(r.px)} ${r.chg == null ? '' : sgn(r.chg * 100)}</span>` : ''}${side === 'sell' ? ' · ' + SAY[r.sell.a] : flag(r, side) ? ' · ' + flag(r, side) : ''}</small></span>${three(r[side].s, side)}<span class="pr">${usd(r.px)}<small>${r.chg == null ? '' : sgn(r.chg * 100)}</small></span><b class="sc" aria-label="${pt(r[side].v)}점">${pt(r[side].v)}</b></a>`;
const mix = () => `<div class="mix"><h2>점수에 반영하는 비중</h2><div class="bar">${K.map(k => `<i class="${k}" style="--w:${B.weights[k]}">${pc(B.weights[k])}</i>`).join('')}</div><p>${K.map(k => `<span class="${k}">${APP[k]}</span>`).join('')}</p><p class="sub wd">순서를 정하는 데만 씁니다. 시기에 따라 비중을 바꾸면 더 번다는 증거는 아직 없습니다.</p></div>`;
const gauge = z => `<div class="gauge"><p><b>시장 긴장도</b><b>${pt(z.stress * 100)}<small> / 100</small></b></p><u><i style="left:${z.stress * 100}%"></i></u><p class="sub"><span>잔잔함</span><span>최근 3년 기준, 50이 보통</span><span>긴장</span></p></div>`;
const now = () => {
  document.title = '석스 콜'; const z = B.season;
  main.innerHTML = `<section class="split"><div class="side"><div><p class="now">지금은<span class="sh">${day(B.asof)} 종가 · 긴장도 ${pt(z.stress * 100)}</span></p><h1 class="big">${SEASON[z.name]}</h1></div>
    ${gauge(z)}<div class="mk"><p class="from">매크로 앱의 답 · ${pt(B.rows[0].buy.s.m)}점</p><h2>${MARKET[B.macro.entry][0]}</h2><p>${MARKET[B.macro.entry][1]}</p></div>${mix()}</div><div class="body"></div></section>`;
  const F = [['all', 'S&P 500 전체'], ['ndx100', '나스닥100'], ['top50', '시총 50위']];
  const draw = () => {
    const f = keep.get('set', 'all'), ok = B.sets[f] && new Set(B.sets[f]), rows = B.rows.filter(r => !ok || ok.has(r.t));
    const pick = (side, ...a) => rows.filter(r => a.includes(r[side].a)).sort((x, y) => x[side].rank - y[side].rank);
    const bar = note => `<div class="filt" role="group" aria-label="범위">${F.map(([k, n]) => `<button type="button" data-f="${k}" aria-pressed="${k === f}">${n}</button>`).join('')}<p>${note}</p></div><div class="fill"></div>`;
    const tab = (name, side, note, ...a) => { const L = pick(side, ...a); return [name, L.length, bar(note), P => { P.querySelectorAll('.filt button').forEach(b => b.onclick = () => { keep.set('set', b.dataset.f); draw(); $(`[data-f="${b.dataset.f}"]`)?.focus() });
      L.length ? pages($('.fill', P), L.map(row(side)), 66) : $('.fill', P).innerHTML = '<p class="sub">이 범위에는 해당하는 회사가 없습니다.</p>' }] };
    const soon = rs => {                                    // 가능성 큰 순서
      const L = rs.flatMap(r => { const o = flips(r); return o ? [[o, r]] : [] }).sort((a, b) => b[0].p - a[0].p);
      return [two('곧 바뀔 답', '곧 바뀜'), L.length, bar('한 달 안에 바뀔 가능성 50%부터, 큰 순서'), P => { P.querySelectorAll('.filt button').forEach(b => b.onclick = () => { keep.set('set', b.dataset.f); draw(); $(`[data-f="${b.dataset.f}"]`)?.focus() });
        L.length ? pages($('.fill', P), L.map(([o, r]) => `<a class="go" href="#${esc(r.t)}">${trig(o, `<span class="nm"><b>${esc(r.n)}</b><small>${esc(r.t)} · 지금 ${SAY[r.buy.a]}</small></span>`)}</a>`), 74) : $('.fill', P).innerHTML = `<p class="sub">${B.rows[0].buy.next ? '이 범위에는 해당하는 회사가 없습니다.' : '새 점수판을 만드는 중입니다. 저녁 7시 전에 채워집니다.'}</p>` }];
    };
    tabs($('.body'), 'now', [tab('사세요', 'buy', '사는 점수 높은 순서', 'buy'), soon(rows), tab(two('기다리세요', '기다림'), 'buy', '사는 점수 높은 순서', 'wait'), tab(two('사지 마세요', '사지 마'), 'buy', '사는 점수 높은 순서', 'avoid'), tab('팔 때', 'sell', '갖고 있을 때, 파는 점수 높은 순서', 'sell', 'trim'),
      [two('답을 미룸', '미룸'), B.later.length, '<div class="fill"></div>', P => pages($('.fill', P), B.later.map(r => `<div class="late"><b>${esc(r.n)}</b> ${esc(r.t)}<p>${esc(r.later)}</p></div>`), 84, 340)]]);
  };
  draw();
};

/* ── 종목 ── */
const stock = t => {
  const r = by.get(t);
  if (!r?.buy) { main.innerHTML = `<section class="page miss"><div><h2>${r ? `${esc(r.n)}: 지금은 답을 미룹니다` : `${esc(t)}: 순위에 없는 종목입니다`}</h2><p class="lead">${r ? esc(r.later) : '이 화면은 S&P 500에 든 회사만 다룹니다. 그 가운데 아직 값을 잴 자료가 없는 회사도 빠져 있습니다. 차트만 보려면 타점에서 찾아보세요.'}</p><p class="lead"><a href="/ta/#${esc(t)}">타점에서 ${esc(t)} 보기</a></p></div></section>`; return }
  document.title = `${r.n} · 석스 콜`;
  const draw = () => {
    const side = own ? 'sell' : 'buy', x = r[side], w = B.weights;
    main.innerHTML = `<section class="split"><div class="side ans ${x.a}"><div><h1>${esc(r.n)} ${esc(r.t)}</h1><p class="px"><b>${usd(r.px)}</b><span>${r.chg == null ? '' : sgn(r.chg * 100)}</span><span class="wd">${day(B.asof)} 종가</span></p></div>
      <div class="who" role="group" aria-label="이 종목을 갖고 있나요"><button type="button" data-o="" aria-pressed="${!own}">안 갖고 있어요</button><button type="button" data-o="1" aria-pressed="${own}">갖고 있어요</button></div>
      <p class="big">${SAY[x.a]}</p>${flag(r, side) ? `<p class="warn"><b>${flag(r, side)}</b>${risky(r, side) ? '값은 맞지만 주가 흐름이 꺾여 있습니다. ' : ''}${B.crash && r.cr ? `이만큼 출렁이는 회사는 석 달 안에 100번 중 ${pt(r.cr * 100)}번 20% 넘게 빠졌습니다. 전체는 ${pt(B.crash * 100)}번입니다.` : ''}</p>` : ''}
      <p class="tot"><b>${pt(x.v)}</b><span>${own ? '파는' : '사는'} 점수<br>"${SAY[x.a]}" ${B.rows.filter(q => q[side].a === x.a).length}곳 중 ${x.rank}위</span></p>
      ${x.a === 'wait' && x.re ? `<p class="say wd">늦어도 ${day(x.re)}에 다시 봅니다.</p>` : ''}</div><div class="body"></div></section>`;
    const link = {f: ['/fund/#' + r.t, r.fl, r.say[0]], t: ['/ta/#' + r.t, r.tl, r.say[1]], m: ['/regime/', B.macro.label, B.macro.line]};
    const ul = a => `<ul class="list">${a.map(s => `<li>${esc(s)}</li>`).join('')}</ul>`, flip = `<div class="tgs"><p class="th"><b>무엇이 일어나면</b><span>한 달 안에 닿을 가능성</span><span>그러면</span></p>${x.next?.length ? x.next.map(o => trig(o)).join('') : `<p class="sub">${x.next ? '숫자로 정해 둔 조건이 없습니다.' : '새 점수판을 만드는 중입니다. 저녁 7시 전에 채워집니다.'}</p>`}</div>`;
    const apps = `<div class="apps">${K.map(k => `<a class="${k}" href="${esc(link[k][0])}"><span class="n"><span>${APP[k]}</span><b>${pt(x.s[k])}</b></span><span><h3>${esc(link[k][1])}</h3><p class="sub">${esc(link[k][2])}</p></span><em aria-hidden="true">›</em></a>`).join('')}</div>`;
    const calc = `<div class="stack">${K.map((k, i) => `<i class="${k}" style="--w:${x.p[i][0]}%"></i>`).join('')}</div><table class="eq"><tr><th>앱</th><th>${own ? '팔' : '살'} 점수</th><th>비중</th><th>곱한 값</th></tr>${K.map((k, i) => `<tr class="${k}"><td><i></i>${APP[k]}</td><td>${pt(x.s[k])}</td><td>${pc(w[k])}</td><td>${x.p[i][0].toFixed(1)}</td></tr>`).join('')}<tr><td>종합 점수</td><td></td><td></td><td>${x.v.toFixed(1)}</td></tr></table><p class="sub gap">답은 정해진 규칙이 내리고, 점수는 답이 같은 회사들의 순서를 정합니다. 그래서 기다리라는 회사의 점수가 사라는 회사보다 높을 수도 있습니다.</p>`;
    tabs($('.body'), 'stock', roomy.matches
      ? [['한눈에', null, `<h2 class="ah">앞으로 지켜볼 것</h2>${flip}<h2 class="ah">세 앱의 지금 답</h2>${apps}`], ['왜 이 답인가', null, `${ul([x.line, ...x.why])}<p class="sub gap">가능성은 2012년부터 2018년까지 미국 큰 회사 159곳에서 지금만큼 떨어진 값에 20거래일 안의 종가가 닿은 비율입니다. 2019년부터 2026년까지로 확인했을 때 실제와의 차이는 2%포인트 안쪽이었습니다.</p>`], ['점수 계산', null, calc]]
      : [['지켜볼 것', null, flip], ['까닭', null, ul([x.line, ...x.why])], ['세 앱의 답', null, apps], ['점수 계산', null, calc]]);
    main.querySelectorAll('.who button').forEach(b => b.onclick = () => { own = !!b.dataset.o; draw(); $(`[data-o="${own ? 1 : ''}"]`).focus() });
  };
  draw();
};

/* ── 비중의 진화: 서로 다르게 고르는 후보들의 닮음과 성적 ── */
let V;
const evolve = async box => {
  try { V ??= await fetch('evo.json', {cache: 'no-cache'}).then(r => { if (!r.ok) throw 0; return r.json() }) } catch { box.innerHTML = '<p class="sub">후보들의 기록을 아직 불러올 수 없습니다.</p>'; return }
  if (!box.isConnected) return;
  if (!V.heads) { box.innerHTML = '<p class="sub">새 후보들의 기록을 만드는 중입니다.</p>'; return }
  const g = V.graded, k = g[60] ? 'r60' : 'r20', on = g[20] > 0, p1 = x => x == null ? '·' : (x > 0 ? '+' : x < 0 ? '−' : '') + (Math.abs(x) * 100).toFixed(1) + '%p';
  const H = V.heads, same = V.rows.filter(r => r.split), show = V.rows.filter(r => r.id === V.champion || r.eye || r.control);   // 비중만 다른 벌은 한 사람이나 마찬가지라 지금 쓰는 것만 보인다
  const line = (r, i) => `<tr class="${r.id === V.champion ? 'me' : ''}${r.control ? ' ctl' : ''}"><td>${r.control ? '견줌' : on ? i + 1 : ''}</td><td>${r.id === V.champion ? '지금 쓰는 비중' : r.name}<small>${r.id === V.champion ? `펀더멘털 ${pc(r.share)}, 차트 ${pc(1 - r.share)}` : r.control ? '' : esc(r.say)}</small></td><td>${r.same}곳</td><td>${r.adds == null ? '' : r.adds.toFixed(1) + '명'}${r.twin ? ' <br>겹침' : ''}</td><td>${on ? p1(r[k]) : '채점 전'}</td></tr>`;
  const note = on ? `${k === 'r60' ? '석 달' : '한 달'} 성적으로 줄 세웠습니다. 채점한 날은 ${g[k.slice(1)]}일입니다. 순서를 아무렇게나 정하면 0%p가 나옵니다.` : '첫 성적은 기록한 날에서 20거래일이 지난 뒤에 나옵니다.';
  box.innerHTML = `<div class="two"><div><h2>서로 다르게 고르는 ${H.size}가지가 겨룹니다</h2><p class="lead">${V.logged ? `${day(V.asof)} 종가까지 ${V.logged}일을 기록했습니다.` : `기록은 ${day(V.since)} 종가부터 시작합니다.`} ${note}</p><ul class="list how wd"><li><h3>다양성</h3>비중만 바꾼 ${same.length}벌은 고르는 회사가 거의 같아 ${H.weights.toFixed(1)}명 몫이었습니다. 그래서 재료와 고르는 규칙이 다른 후보를 넣었고, 지금 비중까지 ${H.size}가지가 ${H.team == null ? '몇 명 몫인지 재는 중입니다' : `${H.team.toFixed(1)}명 몫입니다`}.${H.enough ? '' : ' 닷새치가 쌓이면 겹치는 후보를 가립니다.'}</li><li><h3>자연선택</h3>날마다 점수와 재료를 기록해 두고, 후보마다 태어난 뒤의 날로만 성적을 매깁니다. 더 번다는 증거가 있어 넣은 것은 아닙니다.</li><li><h3>누적</h3>한 해에 한 번 못한 후보를 버리고, 남은 것을 섞고 조금 바꾼 새 후보로 채웁니다. 지금 쓰는 비중은 약 3년 넘는 기록에서 뚜렷이 진 때만 바꿉니다.</li></ul></div>
    <table class="cmp evt"><tr><th></th><th>고르는 법</th><th>위 10곳 중 <br>지금과 같은 곳</th><th>다양성에 <br>보태는 몫</th><th>"사세요" <br>전부와의 차이</th></tr>${show.map(line).join('')}</table></div>`;
};
/* ── 비중과 성적 ── */
const why = () => {
  document.title = '시기 · 석스 콜'; const z = B.season, w = B.weights;
  const how = `<li><h3>매크로</h3>잔잔하면 25%, 보통이면 33%, 가장 긴장하면 40%로 봅니다. 지금은 ${pc(w.m)}입니다.</li><li><h3>펀더멘털과 차트</h3>과거 이런 시기에 석 달 안의 큰 하락을 더 잘 가려낸 쪽을 크게 봅니다. ${Math.abs(w.f - w.t) < .03 ? '지금은 차이가 거의 없어 비슷하게 봅니다.' : `지금은 ${w.t > w.f ? '차트' : '펀더멘털'} 쪽입니다.`}</li><li><h3>비중이 하는 일</h3>답이 같은 회사들의 순서를 정합니다. 사라는 답은 정해진 규칙이 내립니다. 비중으로 답까지 바꾸는 방법은 과거 시험을 통과하지 못했습니다.</li>`;
  main.innerHTML = '<section class="page"></section>';
  tabs($('.page'), 'why', [
    ['지금 시기', null, `<div class="two"><div><h2>긴장도 ${pt(z.stress * 100)}: ${SEASON[z.name]}</h2><p class="lead">최근 3년의 날들 가운데 지금보다 잔잔했던 날이 몇 퍼센트인지를 세 가지로 재고 평균합니다. 50이 보통입니다.</p><ul class="meter">${z.parts.map(p => `<li><span>${esc(p.name)}</span><b>${p.value}</b><u><i style="width:${p.value}%"></i></u></li>`).join('')}</ul></div>
      <div>${mix()}${wide.matches ? `<ul class="list how">${how}</ul>` : ''}</div></div>`],
    ...(wide.matches ? [] : [['비중을 정하는 법', null, `<ul class="list">${how}</ul>`]]),
    ['비중의 진화', null, '<div class="fill evo"><p class="sub">기록을 불러오는 중입니다.</p></div>', P => evolve($('.evo', P))]]);
};
const test = async () => {
  document.title = '성적 · 석스 콜';
  T ??= await fetch('test.json', {cache: 'no-cache'}).then(r => r.json()); if (location.hash !== '#test') return;
  const a = T.accounts, v = T.versus.rule[T.gene].r252, g = a[T.gene], p1 = x => (x * 100).toFixed(1) + '%', line = (n, x, c = '', d = '') => `<tr class="${c}"><td>${n}${d && `<small>${d}</small>`}</td><td>${p1(x.r252)}</td><td>${p1(x.crash60)}</td><td>${x.picks.toFixed(0)}곳</td></tr>`;
  const tried = `<li>비중 후보 열두 벌을 해마다 그때까지 나온 결과로만 배우게 하고, 다음 해에 써 봤습니다.</li><li>합격하려면 지금 규칙과 고정 비중 둘 다보다 뚜렷이 나아야 했습니다. 기준은 결과를 보기 전에 적었고, 합격한 후보는 없습니다.</li><li>지금 순위에 쓰는 비중은 지금 규칙보다 1년 수익이 ${p1(Math.abs(v[0]))}포인트 ${v[0] < 0 ? '낮았고' : '높았고'}, 오차 범위는 ${p1(v[1]).replace('-', '−')}에서 +${p1(v[2])}포인트입니다.</li>`;
  main.innerHTML = '<section class="page"></section>';
  tabs($('.page'), 'test', [
    ['과거 성적', null, `<div class="two"><div><h2>더 버는 방법은 찾지 못했습니다</h2><p class="lead">${T.since.slice(0, 4)}년부터 ${T.until.slice(0, 4)}년까지 ${T.months}달, 달마다 "사세요" 회사를 똑같이 나눠 사서 1년 들고 갔을 때입니다. 네 방법의 차이는 모두 우연으로 나올 수 있는 크기입니다. "사세요"는 값이 맞다는 뜻이지, 다른 회사보다 더 오른다는 뜻이 아닙니다.</p>${wide.matches ? `<ul class="list how">${tried}</ul>` : ''}</div>
      <table class="cmp"><tr><th>방법</th><th>1년 수익</th><th>산 회사 중 석 달 안 <br>20% 넘게 빠진 비율</th><th>달마다 산 <br>회사 수</th></tr>${line('지금 답하는 규칙', a.rule, 'me', '이 화면의 "사세요"')}${line('시기별 비중으로 답하기', g, '', '점수가 높으면 사라고 답할 때')}${line('늘 같은 비중으로 답하기', a.equal)}${line('모든 회사 사기', a.all)}</table></div>`],
    ...(wide.matches ? [] : [['시험한 방법', null, `<ul class="list">${tried}</ul>`]]),
    ['한계', null, `<ul class="list"><li>과거에는 값을 잴 수 있던 회사가 달마다 평균 ${a.all.picks.toFixed(0)}곳이라, 지금 순위에 있는 ${B.rows.length}곳보다 훨씬 적습니다.</li><li>지금까지 살아남은 큰 회사만 담겨 있어 수익이 실제보다 높게 나옵니다. 방법끼리의 차이만 보세요.</li><li>차트 앱의 공식 점수는 과거 기록이 없어, 판정과 최고가까지의 거리로 만든 비슷한 점수로 시험했습니다. 펀더멘털도 기대수익률로 만든 비슷한 점수를 썼습니다.</li><li>파는 점수의 순서는 아직 과거로 시험하지 않았습니다.</li><li>이 화면은 가진 주식의 내용을 묻지도, 저장하지도 않습니다.</li></ul>`]]);
};

const route = () => {
  if (!B) return; const h = decodeURIComponent(location.hash.slice(1)) || 'now', v = {now, why, test}[h];
  document.querySelectorAll('nav a').forEach(a => a.dataset.v === h ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  v ? v() : stock(h.toUpperCase()); sweep();
};
addEventListener('hashchange', route); wide.addEventListener('change', route); roomy.addEventListener('change', route);
fetch('board.json', {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(r.status); return r.json() }).then(b => {
  B = b; by = new Map([...b.rows, ...b.later].map(r => [r.t, r]));
  const old = (Date.now() - Date.parse(b.asof)) / 864e5 > 5;
  $('#asof').textContent = `${day(b.asof)} 미국 종가${old ? ' · 갱신이 늦었습니다' : ''}`; route();
}).catch(() => { main.innerHTML = '<p class="load">점수판을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });
}
