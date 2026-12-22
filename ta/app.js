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
const p0 = v => Math.round(v * 100) + '%';
let chart, IX, EV, TP, TM, SPY, S, held = new Set(keep.get('held', [])), own = false, wake = () => {}, light = '', filt = [keep.get('filt', 'all')].map(f => 'nte'.includes(f) ? f : 'all')[0], seq = 0;
const rowOf = r => Object.fromEntries(IX.cols.map((c, i) => [c, r[i]]));
const json = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(r.status); return r.json() });

/* ── 화면 틀: 스크롤 없이 한 화면에 담고, 넘치는 것은 탭과 쪽으로 나눈다 ── */
const wideNow = matchMedia('(min-width:1000px)');
let eyes = [];
const watch = (el, fn) => { const o = new ResizeObserver(fn); o.observe(el); eyes.push([el, o]) };
const sweep = all => { eyes = eyes.filter(([el, o]) => all || !el.isConnected ? (o.disconnect(), false) : true) };
const tabs = (root, name, list) => {                       // list: [이름, HTML, 그린 뒤 할 일]
  root.innerHTML = `<div class="tabs" role="tablist">${list.map(([l], i) => `<button type="button" role="tab" id="tab${i}" aria-controls="panel">${l}</button>`).join('')}</div><div class="panel" id="panel" role="tabpanel"></div>`;
  const B = [...root.querySelectorAll('.tabs button')], P = $('.panel', root);
  const open = i => { B.forEach((b, j) => { b.setAttribute('aria-selected', i === j); b.tabIndex = i === j ? 0 : -1 }); P.setAttribute('aria-labelledby', 'tab' + i); keep.set('tab.' + name, list[i][0]); P.innerHTML = list[i][1]; P.scrollTop = 0; sweep(); list[i][2]?.(P) };
  B.forEach((b, i) => { b.onclick = () => open(i); b.onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (d) { const j = (i + d + B.length) % B.length; open(j); B[j].focus() } } });
  const at = l => list.findIndex(x => x[0] === l), again = () => open(Math.max(0, at(keep.get('tab.' + name, ''))));
  again(); return {again, to: l => open(at(l))};
};
const pages = (box, items, h, colw = 1e9) => {             // 들어갈 만큼만 보이고 나머지는 쪽 넘김
  let p = 0, was = '';
  const lay = () => {
    const gap = 48, cols = Math.max(1, Math.floor((box.clientWidth + gap) / (colw + gap))), fit = H => Math.max(1, Math.floor(H / h)) * cols, H = box.clientHeight;
    const per = fit(H) >= items.length ? fit(H) : fit(H - 52), n = Math.ceil(items.length / per); p = Math.min(p, n - 1);
    const key = [cols, per, p].join(); if (key === was) return; was = key;
    box.innerHTML = `<div class="pg" style="grid-template-columns:repeat(${cols},minmax(0,1fr));grid-auto-rows:${h}px">${items.slice(p * per, (p + 1) * per).join('')}</div>${n > 1 ? `<div class="pn"><button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span aria-live="polite">${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button></div>` : ''}`;
    box.querySelectorAll('.pn button').forEach(b => b.onclick = () => { p += +b.dataset.g; lay(); ($(`[data-g="${b.dataset.g}"]:not([disabled])`, box) || $('.pn button:not([disabled])', box))?.focus() });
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
  hits.innerHTML = found.map((r, i) => `<li role="option" id="h${i}" data-t="${esc(r[0])}" aria-selected="${i === sel}"><i class="dot ${LIGHT[r[3]]}"></i><b>${esc(r[0])}</b><span>${esc(r[1])}</span></li>`).join('');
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
  [n.checks[2], '1년 흐름이 위쪽이다', sgn(n.mom * 100, 0)],
  [n.checks[3], '1년 최고가에서 15% 안이다', sgn((n.close / n.high252 - 1) * 100)]];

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
  const base = o; let n = o.detail.numbers, T;
  own = held.has(t);
  const hero = () => { const c = own ? OWN[n.state] : LIGHT[n.state], lab = own ? o.detail.holder_label : o.verdict.label, sc = o.scores?.[own ? 'sell' : 'buy'], {px, chg} = o.live || {px: n.close, chg: n.chg}, turn = o.live?.say?.[+own] !== lab && o.live?.say?.[+own];
    const el = $('.hero'), id = document.activeElement?.id; el.className = 'hero ' + c;
    $('.say', el).innerHTML = `
      <div class="top"><div><h1>${esc(o.subject.name)}${o.subject.name === t ? '' : ' ' + esc(t)}</h1><p class="px"><b>${usd(px, t)}</b><span>${chg > 0 ? '▲' : chg < 0 ? '▼' : ''} ${sgn(chg * 100, 2)}</span><span${o.live ? '' : ' class="wd"'}>${o.live ? o.live.done ? day(o.today.t) + ' 마감값' : taLive.clock(o.live.at) + ' 시세' : day(o.inputs[0].as_of) + ' 종가'}</span></p></div>
      <div class="who" role="group" aria-label="이 종목을 갖고 있나요"><button type="button" id="no" aria-pressed="${!own}">없어요</button><button type="button" id="yes" aria-pressed="${own}">있어요</button></div></div>
      <div class="v"><p class="big">${esc(lab)}</p>${sc ? `<button type="button" class="chipsc">${own ? '파는' : '사는'} 점수 <b>${pt(sc.value)}</b><span>${sc.rank ? `${sc.of}곳 중 ${sc.rank}위` : ''}</span></button>` : ''}</div>${turn ? `<p class="turn ${(own ? OWN : LIGHT)[o.live.state]}">${o.live.done ? '오늘 종가로는' : '이대로 마감하면'} "${turn}"로 바뀝니다${o.live.done ? '. 아침에 확정됩니다' : ''}.</p>` : ''}<dl class="do">${todo(o.live ? {...n, turn, close: px, earliest: n.earliest && n.earliest - 1} : n, t)}</dl>${o.detail.trend ? `<button type="button" class="chipsc tg">추세 <b>${TR.NAME[o.detail.trend.stage]}</b>${(x => x && x < 1 ? `<span>${own ? '보유는 ' : '사더라도 '}${TR.PART(x)}만</span>` : '')(o.detail.trend.share[own ? 0 : 1])}</button>` : ''}<p class="fine">기술적 분석, 곧 차트만 보고 ${o.live ? day(o.inputs[0].as_of) + ' 종가로 ' : ''}낸 답입니다. <span class="wd">${note(o, n, t)}</span></p>`;
    $('#no').onclick = () => { own = false; held.delete(t); keep.set('held', [...held]); draw(); $('#no').focus() };
    $('#yes').onclick = () => { own = true; held.add(t); keep.set('held', [...held]); draw(); $('#yes').focus() };
    $('.chipsc:not(.tg)')?.addEventListener('click', () => T.to('점수')); $('.tg')?.addEventListener('click', () => T.to('추세'));
    if (id === 'no' || id === 'yes') $('#' + id).focus({preventScroll: true});
  };
  const list = () => {
    const sc = o.scores?.buy, g = o.detail.trend, Q = seoksChart.reads(o, SPY), L = [['차트', '<div class="ck"></div>', P => { chart?.destroy(); chart = seoksChart($('.ck', P), o, {size: 'full', spy: SPY}) }], ...(g ? TR.list(o, own, wideNow.matches, SPY, watch, CHECK(o.detail.numbers)) : []),
      ...(sc ? [['점수', scored(o)]] : []),
      ['지표', `${tally(Q)}<div class="fill"></div>`, P => pages($('.fill', P), Q.map(x => `<div class="ind"><b>${x.name}</b><span class="lean ${LEAN[x.dir][0]}">${LEAN[x.dir][1]}</span><em>${x.value}</em><p>${x.say}</p></div>`), 96, 340)],
      ['이유', `<h2>${own ? '새로 산다면 ' : ''}왜 "${COLOR[LIGHT[n.state]]}"인가</h2><ul class="chk">${CHECK(n).map(([ok, a, b]) => `<li class="${ok ? 'y' : 'n'}"><i aria-label="${ok ? '맞음' : '아님'}">${ok ? '✓' : '✕'}</i><b>${a}</b><span>${b}</span></li>`).join('')}</ul><p class="sub gap wd">기술적 분석만으로 정합니다. 네 가지가 모두 맞으면 사도 되고, 종가가 200일 평균보다 3% 넘게 낮으면 팔 때, 그 사이는 기다리기입니다.</p><p class="sub gap nr">${note(o, n, t)}</p>`],
      ['과거', `<h2>"${COLOR[LIGHT[n.state]]}"이던 종목은 그 뒤 어땠나</h2>${past(n)}`],
      ['주문', `<h2>주문은 이렇게</h2><ol class="how">${how(n, t)}</ol>`]];
    if (n.state === 'buy') L.push(['수량', `<h2>${own ? '더 산다면 몇 주' : '몇 주를 살까'}</h2><div class="calc"><label for="cash">투자할 수 있는 돈 (${won(t) ? '원' : '달러'})<input id="cash" inputmode="numeric" value="${esc(keep.get('cash', won(t) ? '10000000' : '10000'))}"></label><label for="lose">틀렸을 때 잃어도 되는 비율 (%)<input id="lose" inputmode="decimal" value="${esc(keep.get('lose', '1'))}"></label><label for="at">사는 가격<input id="at" inputmode="decimal" value="${(o.live?.px || n.close).toFixed(won(t) ? 0 : 2)}"></label></div><p class="out" id="out" aria-live="polite"></p>`, () => { ['cash', 'lose', 'at'].forEach(i => $('#' + i).addEventListener('input', calc)); calc() }]);
    const h = o.detail.history || [];
    if (h.length > 1) L.push(['기록', `<h2>이 규칙대로 했다면</h2><p class="sub">${h[0].buy.slice(0, 4)}년부터 ${h.length}번 사서 ${h.filter(x => x.ret > 0).length}번 벌었습니다. 한 종목의 기록은 표본이 적어 참고만 하세요.</p><div class="fill"></div>`, P => pages($('.fill', P), h.slice().reverse().map(x => `<p class="trade"><span>${x.buy}</span><span>${x.sell || '보유 중'}</span><span>${x.days}거래일</span><b>${sgn(x.ret * 100)}</b></p>`), 46)]);
    const calc = () => {
      const v = i => parseFloat($('#' + i).value.replace(/,/g, '')), cash = v('cash'), lose = v('lose'), at = v('at'), out = $('#out');
      if (!(cash > 0 && lose > 0 && at > 0)) return out.textContent = '세 칸에 숫자를 넣어 주세요.';
      keep.set('cash', $('#cash').value); keep.set('lose', $('#lose').value);
      const sell = n.sell; if (at <= sell) return out.textContent = `파는 선 ${usd(sell, t)}보다 낮은 가격입니다. 이 가격이면 이미 오름세가 깨진 뒤입니다.`;
      const byRisk = Math.floor(cash * lose / 100 / (at - sell)), byCash = Math.floor(cash / at), k = Math.min(byRisk, byCash);
      out.textContent = k < 1 ? (byCash < 1 ? '이 돈으로는 한 주도 살 수 없습니다.' : `한 주만 사도 파는 선까지 ${usd(at - sell, t)}를 잃어 정한 한도 ${usd(cash * lose / 100, t)}를 넘습니다.`) : `${k.toLocaleString()}주, ${usd(k * at, t)}어치입니다. 파는 선까지 내려가면 약 ${usd(k * (at - sell), t)}를 잃습니다.${byCash < byRisk ? ' 가진 돈이 한도입니다.' : ''}`;
    };
    return L;
  };
  let L;
  const draw = () => { main.innerHTML = '<section class="hero"><div class="say"></div><div class="side"></div></section>'; hero(); T = tabs($('.side'), 'stock', L = list()) };
  /* 장중에는 1분마다 지금 시세로 다시 낸다. 보던 탭과 차트 자리, 넣던 숫자는 건드리지 않는다 */
  const tick = async first => {
    if (my !== seq) return clearInterval(clock);
    if (document.hidden || !first && !taLive.open()) return;
    const v = await taLive.now(base, SPY).catch(e => { console.error(e); return null }); if (!v || my !== seq) return;
    const was = L.map(x => x[0]).join(); o = v; n = o.detail.numbers; hero(); const N = list();
    if (N.map(x => x[0]).join() !== was) return draw();
    L.splice(0, L.length, ...N); const tab = $('.side [aria-selected=true]')?.textContent;
    if (tab === '차트') chart?.set(o); else if (['추세', '할 일', '점수', '이유'].includes(tab) || tab === '지표' && !$('.pn [data-g="-1"]:not([disabled])')) { const f = $('.side').contains(document.activeElement) && document.activeElement.id; T.again(); if (f) document.getElementById(f)?.focus({preventScroll: true}) }
  };
  draw(); const clock = setInterval(tick, 6e4); wake = () => my === seq && tick(); tick(true);
};
document.addEventListener('visibilitychange', () => { if (!document.hidden) wake() });
const note = (o, n, t) => { const live = o.detail.live;
  return `${live && !o.live && live.state !== n.state ? `장중 ${usd(live.price, t)}로 마감하면 판정이 '${esc(live.label)}'로 바뀝니다. ` : ''}${n.since_days > 1 ? `${own ? '새로 살 때의 신호가' : '이 신호가'} ${n.since_days}거래일${n.since_more ? ' 넘게' : '째'} 이어지고 있습니다.` : '이날 바뀐 신호입니다.'}${!own && n.state === 'buy' ? o.detail.risk?.rate > o.detail.risk?.base ? ' 오름세지만 움직임이 거칠어, 크게 다칠 위험은 보통 종목보다 높습니다.' : ' 오름세가 살아 있다는 뜻이지, 곧 오른다는 뜻은 아닙니다.' : ''}${o.reason ? ' ' + esc(o.reason) : ''}` };
const pt = v => Math.round(v);
const scored = o => {
  const one = (k, h, c, end) => { const x = o.scores[k], g = o.detail.risk; return `<div class="${c}"><h2>${h} <b class="tot">${pt(x.value)}</b></h2><p class="sub">${end}</p><ul class="part">${x.parts.map(p => `<li><b>${esc(p.name)}</b><em>${p.points > 0 ? '+' : ''}${p.points}<small> / ${p.max}</small></em><u><i style="width:${p.points / p.max * 100}%"></i></u><span>${esc(p.text)}</span></li>`).join('')}</ul>${g ? `<p class="was">이만큼 출렁이는 회사는 석 달 안에 100번 중 <b>${Math.round(g.rate * 100)}번</b> 20% 넘게 빠졌습니다. S&P 500 전체는 ${Math.round(g.base * 100)}번입니다.</p>` : ''}</div>` }, st = o.detail.numbers.state;
  const b = one('buy', '사는 점수', LIGHT[st], '오름세를 갖추고 조용히 움직일수록 높습니다. 70점부터 사도 됩니다.'), s = one('sell', '파는 점수', OWN[st], '오름세가 깨지고 많이 출렁일수록 높습니다. 70점부터 팔 때입니다.');
  return wideNow.matches ? `<div class="two">${own ? s + b : b + s}</div>` : own ? s : b;
};
const COLOR = {go: '사도 됨', slow: '기다리기', stop: '팔 때'};
const row = (k, v, x = '') => `<div><dt>${k}</dt><dd><b>${v}</b>${x ? `<span>${x}</span>` : ''}</dd></div>`;
const todo = (n, t) => {
  const far = v => sgn((v / n.close - 1) * 100), up = n.need > n.close * 1.0001, line = row('파는 선', `${usd(n.sell, t)} 아래`, `지금보다 ${far(n.sell)}`);
  if (own) return n.state === 'avoid' ? row('파는 때', '다음 장이 열릴 때', `파는 선 ${usd(n.sell, t)} 아래입니다`) : line + row('더 사는 것', n.state === 'buy' ? n.turn ? '오늘 종가를 보고' : '괜찮습니다' : '기다리세요');
  if (n.state === 'buy') return row('사는 때', n.turn ? '오늘 종가를 보고' : '다음 장이 열릴 때') + line;
  return row('살 가격', up ? `${usd(n.need, t)} 위` : `${usd(n.need, t)}를 지키면`, up ? `지금보다 ${far(n.need)}` : '지금 가격') + row('빠르면', n.earliest === 0 ? '오늘' : n.earliest === 1 ? '다음 거래일' : n.earliest ? `${n.earliest}거래일 뒤` : '반년 안에는 없음', n.earliest === 0 || n.earliest === 1 ? '그날 종가가 이 위면 다음 장에 삽니다' : n.earliest ? '그 가격을 지킬 때' : '1년 흐름이 바뀌려면 더 걸립니다');
};
const how = (n, t) => {
  const A = S.wait_arrival, o = [`매일 아침 이 화면에서 새 종가를 확인합니다. 미국 장은 한국 시간으로 새벽 6시(여름에는 5시)에 끝납니다.`];
  if (own || n.state === 'buy') o.push(`종가가 파는 선 ${usd(n.sell, t)} 아래로 끝나면 그날 밤 장이 열릴 때 팝니다. 장중에 잠깐 내려간 것은 무시합니다.`, '목표 가격은 없습니다. 주가가 오르면 파는 선도 200일 평균을 따라 올라와 이익을 지킵니다.');
  if (!own && n.state === 'buy') o.push(`사기 전에 종가가 ${usd(n.floor, t)} 아래로 내려갔다면 사지 않습니다.`);
  if (!own && n.state !== 'buy') o.push(n.earliest === 0 || n.earliest === 1 ? `종가가 ${usd(n.need, t)} 위로 끝나면 "사도 됨"으로 바뀌고, 그날 밤 장이 열릴 때 삽니다.` : `${usd(n.need, t)} 위에서 버티는 동안 나머지 조건이 채워지면 "사도 됨"으로 바뀝니다. 그 가격에 닿았다고 바로 사지 않습니다.`, '살 가격은 평균선과 함께 날마다 조금씩 움직입니다.');
  if (!own && n.state === 'wait') o.push(`과거 이렇게 기다린 종목의 ${p0(A['20'])}가 20거래일 안에 "사도 됨"으로 바뀌었고, ${p0(A.broke_first)}는 먼저 파는 선을 깼습니다.`);
  return o.map(x => `<li>${x}</li>`).join('');
};
const past = n => {
  const s = S.states[n.state], c = LIGHT[n.state], bar = (l, v, k, m) => `<li class="${k ? 'on ' + k : ''}"><span>${l}</span><u style="width:${v / m * 100}%"></u><em>${p0(v)}</em></li>`;
  const say = {buy: '오른 비율은 아무 때나 산 것과 같았고, 크게 빠진 비율은 낮았습니다.', wait: '"사도 됨"보다 크게 빠지는 일이 잦았습니다. 그래서 조건이 채워지기를 기다립니다.', edge: '크게 빠지는 일이 많지는 않았지만, 파는 선이 바로 아래라 사자마자 팔게 되기 쉽습니다.', avoid: '크게 빠지는 일이 가장 잦았던 자리입니다. 반등하는 종목도 많지만 차트로는 가려낼 수 없었습니다.'}[n.state];
  return `<h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bar(NAME[n.state], s.drop20, c, .5)}${bar('전체', S.all.drop20, '', .5)}</ul><h3 class="gap">석 달 뒤 오른 비율</h3><ul class="bars">${bar(NAME[n.state], s.win60, c, 1)}${bar('전체', S.all.win60, '', 1)}</ul><p class="sub gap">${say} ${esc(S.period)}, 미국 ${S.stocks.toLocaleString()}종목. <a href="#record">성적표 보기</a></p>`;
};
const NAME = {buy: '사도 됨', wait: '기다리기, 평균선 위', edge: '기다리기, 평균선 아래', avoid: '팔 때'};
/* ── 목록: 모두 점수 순서. 거르면 그 안에서 순위를 다시 매긴다 ── */
const FILT = [['all', 'S&P500'], ['n', '나스닥100'], ['t', '시총 50위'], ['e', 'ETF']];
// 순위에는 S&P 500 회사만 올린다(석스님 2026-12-22). 바깥 회사는 찾기와 보유 목록에서만 보인다.
const pass = z => filt === 'e' ? z.tag.includes('e') : z.tag.includes('s') && (filt === 'all' || z.tag.includes(filt));
const by = (k, on = () => 1) => IX.rows.map(rowOf).filter(z => z[k] != null && pass(z) && on(z)).sort((a, b) => b[k] - a[k] || (a.t < b.t ? -1 : 1));
const why = z => { const gap = sgn((z.sell / z.close - 1) * 100).slice(1), up = (z.need / z.close - 1) * 100;
  return z.state === 'buy' ? `파는 선까지 ${gap}` : z.state === 'avoid' ? `${z.days === 1 ? '방금 깨짐' : `깨진 지 ${z.days}일째`}, 선보다 ${sgn((z.close / z.sell - 1) * 100).slice(1)} 아래` : up > .01 ? `${usd(z.need, z.t)} 위로 ${sgn(up)} 남음` : z.early ? `가격은 됐고 ${z.early}거래일 더` : '반년 안에는 안 됨' };
const spark = ([line, ...a], c) => { const X = i => (i / (a.length - 1) * 92 + 1).toFixed(1), Y = v => (33 - v / 99 * 30).toFixed(1);
  return `<svg viewBox="0 0 96 36" aria-hidden="true"><path d="M1 ${Y(line)}H93" stroke="var(--stop)" stroke-width="1.6" stroke-dasharray="4 3"/><path d="M${a.map((v, i) => X(i) + ' ' + Y(v)).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round"/><circle cx="${X(a.length - 1)}" cy="${Y(a[a.length - 1])}" r="3.4" fill="var(--${c})" stroke="var(--bg)" stroke-width="1.2"/></svg>` };
const line = (z, i, k, sub, tone) => `<a class="pick" href="#${esc(z.t)}">${i == null ? '' : `<i class="rk">${i + 1}</i>`}<div class="nm"><b>${esc(z.name)}</b><small>${sub || why(z)}</small></div>${spark(z.spark, LIGHT[z.state])}<div class="r"><b>${usd(z.close, z.t)}</b><small>${z.chg > 0 ? '▲' : z.chg < 0 ? '▼' : ''} ${sgn(z.chg)}</small></div>${z[k] == null ? '<b class="sc">없음</b>' : `<b class="sc ${typeof z[k] === 'string' ? 'tx ' : ''}${tone || (k === 'hold' ? OWN : LIGHT)[z.state]}">${typeof z[k] === 'string' ? z[k] : z[k].toFixed(1)}</b>`}</a>`;
const item = r => line(rowOf(r), null, 'buy');
const TR = makeTrend({$, usd, sgn, day, esc, pages, line, by});
const RH = 68;
/* 살까 팔까: 신호마다 없는 사람과 가진 사람이 할 일 */
const DO = {go: ['사도 됨', '갖고 있으면 보유'], slow: ['기다리기', '갖고 있으면 보유'], stop: ['팔 때', '없으면 사지 않기']};
const SAY = {go: '차트의 오름세 조건 네 가지를 다 갖춘 종목입니다. 조용히 움직이고 팔아야 할 가격에 가까워, 틀려도 덜 잃을 종목부터 놓았습니다. 더 오를 순서는 아닙니다.', slow: '살 조건이 아직 덜 찼습니다. 종목마다 적힌 가격이나 날짜가 될 때까지 기다립니다.', stop: '200일 평균보다 3% 넘게 내려간 종목입니다. 갖고 있으면 다음 장에 팔고, 없으면 사지 않습니다. 많이 출렁이는 종목이 앞입니다.'};
const choose = P => {
  const k = light || 'go', A = by('buy'), n = x => A.filter(z => LIGHT[z.state] === x).length, key = k === 'stop' ? 'hold' : 'buy', Z = by(key, z => LIGHT[z.state] === k);
  P.innerHTML = `<div class="lights">${Object.entries(DO).map(([x, [a, b]]) => `<button type="button" class="${x}" data-k="${x}" aria-pressed="${k === x}"><b>${n(x)}</b><span>${a}<small>${b}</small></span></button>`).join('')}</div><p class="sub">${SAY[k]}</p><div class="fill">${Z.length ? '' : '<p class="sub">오늘은 없습니다.</p>'}</div>`;
  P.querySelectorAll('.lights button').forEach(x => x.onclick = () => { light = x.dataset.k; choose(P); $(`.lights [data-k=${light}]`, P).focus() });
  if (Z.length) pages($('.fill', P), Z.map((z, i) => line(z, i, key, (k === 'slow' && z.need > z.close * 1.0001 ? '살 가격 ' : '') + why(z))), RH, 520);
};
/* 급락 위험: 출렁임 열 묶음에서 하나를 고르면 그 종목들과 줄여 살 금액 */
const ORD = {go: 0, slow: 1, stop: 2};
let step = 9;
const riskBoard = P => {
  const K = IX.risk, Z = by('vol', z => z.risk != null), of = z => K.cuts.filter(c => z.vol > c).length, G = K.rates.map((_, i) => Z.filter(z => of(z) === i)), S5 = IX.rows.map(rowOf).filter(z => z.vol && z.tag.includes('s')).map(z => z.vol).sort((a, b) => a - b), mid = S5[S5.length >> 1];
  const A = G[step].sort((a, b) => ORD[LIGHT[a.state]] - ORD[LIGHT[b.state]] || b.vol - a.vol), amt = z => Math.min(100, Math.round(mid / z.vol * 20) * 5), n = Math.round(K.rates[step] * 100), md = A.map(z => z.vol).sort((a, b) => a - b)[A.length >> 1], mv = md * 100, m = A.length ? amt({vol: md}) : 100, tone = v => v > K.base * 1.5 ? 'stop' : v > K.base ? 'slow' : 'go';
  P.innerHTML = `<h2>많이 출렁이는 종목은 그만큼 적게 삽니다</h2><p class="sub">막대는 석 달 안에 20% 넘게 빠진 비율입니다. S&amp;P 500 회사를 조용한 순서로 열 묶음으로 나눴습니다. 눌러서 종목을 보세요.</p>
  <ol class="ten10">${K.rates.map((v, i) => `<li><button type="button" class="${tone(v)}" data-i="${i}" aria-pressed="${i === step}" aria-label="${i + 1}번째 묶음, 급락 ${Math.round(v * 100)}%"><i style="height:${Math.max(4, v / .3 * 64)}px"></i><b>${Math.round(v * 100)}%</b></button></li>`).join('')}</ol><p class="ends"><span>가장 조용한 회사들</span><span>가장 거친 회사들</span></p>
  <p class="plain say10"><b>${m < 100 ? `보통 종목을 100만 원어치 살 때, 이 묶음은 ${m}만 원쯤만 삽니다.` : '이 묶음은 출렁임 때문에 줄여 살 필요가 없습니다.'}</b> ${A.length ? `하루에 보통 ${mv.toFixed(1)}%씩 움직이고, ` : ''}석 달 안에 크게 빠진 일이 100번 중 ${n}번이었습니다. 전체는 ${Math.round(K.base * 100)}번입니다.</p>
  <div class="fill">${A.length ? '' : '<p class="sub">이 묶음에는 없습니다.</p>'}</div>`;
  P.querySelectorAll('.ten10 button').forEach(b => b.onclick = () => { step = +b.dataset.i; riskBoard(P); $(`.ten10 [data-i="${step}"]`, P).focus() });
  if (A.length) pages($('.fill', P), A.map((z, i) => line({...z, amt: z.state === 'avoid' ? '팔 때' : amt(z) + '만'}, i, 'amt', `${z.state === 'avoid' ? '사지 않기' : DO[LIGHT[z.state]][0]}, 하루 보통 ${(z.vol * 100).toFixed(1)}% 움직임`)), RH, 520);
};
const board = () => {
  document.title = '타점';
  const OL = {go: '계속 보유하세요', slow: '팔 준비를 하세요', stop: '파세요'}, L = [], wide = wideNow.matches;
  if (IX.cols.includes('stage')) wide ? L.push(['오르는 추세', '', P => TR.board(P, IX, true)]) : L.push(['오르는 추세', '', P => TR.board(P, IX, false, 'l')], ['곧 바뀔 종목', '', P => TR.board(P, IX, false, 'r')]);
  L.push(['살까 팔까', '', choose]);
  if (TM && IX.cols.includes('stage')) L.push(['매수 투표', '', P => TR.team(P, TM, TP, wide)]);
  const mine = IX.rows.map(rowOf).filter(z => held.has(z.t)).sort((a, b) => b.hold - a.hold);
  if (mine.length) L.push(['내 종목', '<p class="sub">파는 점수가 높은 순서입니다. 이 기기에만 저장됩니다.</p><div class="fill"></div>', P => pages($('.fill', P), mine.map((z, i) => line(z, i, 'hold', `${OL[OWN[z.state]]}. 파는 선 ${usd(z.sell, z.t)}`)), RH, 520)]);
  if (IX.risk?.cuts?.length && IX.cols.includes('vol')) L.push(['급락 위험', '', riskBoard]);
  main.innerHTML = '<section class="page board"></section>'; const root = $('.page'); let T = {again() {}}; T = tabs(root, 'board', L);
  root.insertAdjacentHTML('beforeend', `<div class="filt" role="group" aria-label="종목 거르기">${FILT.map(([k, l]) => `<button type="button" data-f="${k}" aria-pressed="${filt === k}">${l}</button>`).join('')}</div>`);
  root.querySelectorAll('.filt button').forEach(b => b.onclick = () => { filt = b.dataset.f; keep.set('filt', filt); root.querySelectorAll('.filt button').forEach(x => x.setAttribute('aria-pressed', x === b)); T.again() });
};
addEventListener('claude:export', e => { if ($('.board .fill')) e.detail.setRows('.board .fill', by('buy').map(z => ({종목: z.name, 티커: z.t, 신호: NAME[z.state], '사는 점수': z.buy, '파는 점수': z.hold, 종가: usd(z.close, z.t), '살 가격': z.need > z.close ? usd(z.need, z.t) : '', '파는 선': usd(z.sell, z.t)}))) });

/* ── 성적표: RECORD는 record.js ── */
const view = () => {
  const h = decodeURIComponent(location.hash.slice(1)), v = h === 'record' || h === 'board' || !h ? h || 'board' : 'stock'; sweep(1); seq++;
  document.querySelectorAll('nav a').forEach(a => a.dataset.v === v ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  v === 'board' ? board() : v === 'record' ? (document.title = '타점 성적표', main.innerHTML = '<section class="page"></section>', tabs($('.page'), 'record', [...record(S, {sgn, p0, esc}, wideNow.matches), ...riskTab(IX.risk, p0), ...proofTabs(IX.proof, p0, wideNow.matches, EV), ...trendProof(TP, {sgn}, wideNow.matches)])) : stock(h);
};
Promise.all([json('data/index.json'), json('evo/book.json').catch(() => null), json('evo/trend.json').catch(() => null), json('data/team.json').catch(() => null)]).then(([d, e, tp, tm]) => { TP = tp; TM = tm?.asof === d.asof ? tm : null; EV = e; IX = d; S = d.stats; $('#asof').textContent = `기술적 분석, 차트만 보고 낸 답. ${day(d.asof)} 종가`; addEventListener('hashchange', view); wideNow.addEventListener('change', view); view() })
  .catch(e => { console.error(e); main.innerHTML = '<p class="load">판정 자료를 불러오지 못했습니다. 잠시 뒤 새로고침해 주세요.</p>' });
}
