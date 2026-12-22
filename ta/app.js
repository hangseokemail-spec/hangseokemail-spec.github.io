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
let IX, SPY, S, early, held = new Set(keep.get('held', [])), own = false, light = 'go', shown = 24, ro, seq = 0;
const rowOf = r => Object.fromEntries(IX.cols.map((c, i) => [c, r[i]]));
const json = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(r.status); return r.json() });

const TA = makeChart({$, main, usd, sgn, day, esc, keep, LETTER, spy: () => SPY});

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
    main.innerHTML = `<section class="wrap"><h2>${esc(t)}: ${why ? '아직 판정할 수 없습니다' : '목록에 없는 종목입니다'}</h2><p class="sub">${esc(why || '미국 대형주와 관심 종목을 매일 판정합니다. 티커를 다시 확인해 보세요.')}</p>${near.length ? `<div class="rows gap">${near.map(item).join('')}</div>` : ''}</section>`; return;
  }
  if (!SPY) SPY = await json('data/t/SPY.json').then(x => x.chart).catch(() => null);
  if (my !== seq) return;
  document.title = `${o.subject.name} 타점`;
  const n = o.detail.numbers, live = o.detail.live; early = o.next_checks[0]?.date;
  own = held.has(t);
  const draw = () => {
    const c = own ? OWN[n.state] : LIGHT[n.state], lab = own ? o.detail.holder_label : o.verdict.label;
    main.innerHTML = `<section class="hero ${c}"><div class="say">
      <div><h1>${esc(o.subject.name)}${o.subject.name === t ? '' : ' ' + esc(t)}</h1><p class="px"><b>${usd(n.close, t)}</b><span>${n.chg > 0 ? '▲' : n.chg < 0 ? '▼' : ''} ${sgn(n.chg * 100, 2)}</span><span>${day(o.inputs[0].as_of)} 종가</span></p></div>
      <div class="who" role="group" aria-label="이 종목을 갖고 있나요"><button type="button" id="no" aria-pressed="${!own}">아직 없어요</button><button type="button" id="yes" aria-pressed="${own}">갖고 있어요</button></div>
      <p class="big">${esc(lab)}</p><dl class="do">${todo(n, t)}</dl>
      ${live && live.state !== n.state ? `<p class="fine">장중 ${usd(live.price, t)}로 마감하면 판정이 '${esc(live.label)}'로 바뀝니다.</p>` : ''}
      <p class="fine">${n.since_days > 1 ? `${own ? '새로 살 때의 신호가' : '이 신호가'} ${n.since_days}거래일${n.since_more ? ' 넘게' : '째'} 이어지고 있습니다.` : '이날 바뀐 신호입니다.'}${!own && n.state === 'buy' ? ' 크게 빠질 위험이 낮은 자리라는 뜻이지, 곧 오른다는 뜻은 아닙니다.' : ''}${o.reason ? ' ' + esc(o.reason) : ''}</p></div>
      ${TA.frame(o, t)}</section>
      ${TA.panel(o)}
      <section class="wrap two"><div><h2>${own ? '새로 산다면 ' : ''}왜 ${COLOR[LIGHT[n.state]]}인가</h2><ul class="chk">${CHECK(n).map(([ok, a, b]) => `<li class="${ok ? 'y' : 'n'}"><i aria-label="${ok ? '맞음' : '아님'}">${ok ? '✓' : '✕'}</i><b>${a}</b><span>${b}</span></li>`).join('')}</ul><p class="sub gap">네 가지가 모두 맞으면 초록불입니다. 종가가 200일 평균보다 3% 넘게 낮으면 빨간불, 그 사이는 노란불입니다.</p></div>
      <div><h2>${COLOR[LIGHT[n.state]]} 종목은 그 뒤 어땠나</h2>${past(n)}</div></section>
      <section class="wrap two"><div><h2>주문은 이렇게</h2><ol class="how">${how(n, t)}</ol></div>
      ${n.state === 'buy' ? `<div><h2>${own ? '더 산다면 몇 주' : '몇 주를 살까'}</h2><div class="calc"><label for="cash">투자할 수 있는 돈 (${won(t) ? '원' : '달러'})<input id="cash" inputmode="numeric" value="${esc(keep.get('cash', won(t) ? '10000000' : '10000'))}"></label><label for="lose">틀렸을 때 잃어도 되는 비율 (%)<input id="lose" inputmode="decimal" value="${esc(keep.get('lose', '1'))}"></label><label for="at">사는 가격<input id="at" inputmode="decimal" value="${n.close.toFixed(won(t) ? 0 : 2)}"></label></div><p class="out" id="out" aria-live="polite"></p></div>` : '<div></div>'}</section>
      ${hist(o, t)}`;
    $('#no').onclick = () => { own = false; held.delete(t); keep.set('held', [...held]); draw(); $('#no').focus() };
    $('#yes').onclick = () => { own = true; held.add(t); keep.set('held', [...held]); draw(); $('#yes').focus() };
    TA.bind(o, t);
    const calc = () => {
      const v = i => parseFloat($('#' + i).value.replace(/,/g, '')), cash = v('cash'), lose = v('lose'), at = v('at'), out = $('#out');
      if (!(cash > 0 && lose > 0 && at > 0)) return out.textContent = '세 칸에 숫자를 넣어 주세요.';
      keep.set('cash', $('#cash').value); keep.set('lose', $('#lose').value);
      const sell = n.sell; if (at <= sell) return out.textContent = `파는 선 ${usd(sell, t)}보다 낮은 가격입니다. 이 가격이면 이미 오름세가 깨진 뒤입니다.`;
      const byRisk = Math.floor(cash * lose / 100 / (at - sell)), byCash = Math.floor(cash / at), k = Math.min(byRisk, byCash);
      out.textContent = k < 1 ? (byCash < 1 ? '이 돈으로는 한 주도 살 수 없습니다.' : `한 주만 사도 파는 선까지 ${usd(at - sell, t)}를 잃어 정한 한도 ${usd(cash * lose / 100, t)}를 넘습니다.`) : `${k.toLocaleString()}주, ${usd(k * at, t)}어치입니다. 파는 선까지 내려가면 약 ${usd(k * (at - sell), t)}를 잃습니다.${byCash < byRisk ? ' 가진 돈이 한도입니다.' : ''}`;
    };
    if (n.state === 'buy') { ['cash', 'lose', 'at'].forEach(i => $('#' + i).addEventListener('input', calc)); calc() }
    ro?.disconnect(); ro = new ResizeObserver(() => TA.draw(o, t)); ro.observe($('.pic'));
  };
  draw();
};
const COLOR = {go: '초록불', slow: '노란불', stop: '빨간불'};
const when = iso => { if (!iso) return '다음 장 시작'; const d = new Date(Date.parse(iso) + 324e5); return `${d.getUTCMonth() + 1}월 ${d.getUTCDate()}일 밤 ${d.getUTCHours() - 12}시 ${d.getUTCMinutes()}분` };
const row = (k, v, x = '') => `<div><dt>${k}</dt><dd><b>${v}</b>${x ? `<span>${x}</span>` : ''}</dd></div>`;
const todo = (n, t) => {
  const far = v => sgn((v / n.close - 1) * 100), up = n.need > n.close * 1.0001, line = row('파는 선', `${usd(n.sell, t)} 아래`, `지금보다 ${far(n.sell)}`);
  if (own) return n.state === 'avoid' ? row('파는 때', when(n.open), `미국 장이 열릴 때. 파는 선 ${usd(n.sell, t)} 아래입니다`) : line + row('더 사는 것', n.state === 'buy' ? '괜찮습니다' : '기다리세요');
  if (n.state === 'buy') return row('사는 때', when(n.open), '미국 장이 열릴 때') + line;
  return row('살 가격', up ? `${usd(n.need, t)} 위` : `${usd(n.need, t)}를 지키면`, up ? `지금보다 ${far(n.need)}` : '지금 가격') + row('가장 이른 날', n.earliest ? day(early) : '반년 안에는 없음', n.earliest === 1 ? '그날 종가가 이 위면 다음 장에 삽니다' : n.earliest ? '그 가격을 지킬 때' : '1년 흐름이 바뀌려면 더 걸립니다');
};
const how = (n, t) => {
  const A = S.wait_arrival, o = [`매일 아침 이 화면에서 새 종가를 확인합니다. 미국 장은 한국 시간으로 새벽 6시(여름에는 5시)에 끝납니다.`];
  if (own || n.state === 'buy') o.push(`종가가 파는 선 ${usd(n.sell, t)} 아래로 끝나면 그날 밤 장이 열릴 때 팝니다. 장중에 잠깐 내려간 것은 무시합니다.`, '목표 가격은 없습니다. 주가가 오르면 파는 선도 200일 평균을 따라 올라와 이익을 지킵니다.');
  if (!own && n.state === 'buy') o.push(`사기 전에 종가가 ${usd(n.floor, t)} 아래로 내려갔다면 사지 않습니다.`);
  if (!own && n.state !== 'buy') o.push(n.earliest === 1 ? `종가가 ${usd(n.need, t)} 위로 끝나면 초록불이 켜지고, 그날 밤 장이 열릴 때 삽니다.` : `${usd(n.need, t)} 위에서 버티는 동안 나머지 조건이 채워지면 초록불이 켜집니다. 그 가격에 닿았다고 바로 사지 않습니다.`, '살 가격은 평균선과 함께 날마다 조금씩 움직입니다.');
  if (!own && n.state === 'wait') o.push(`과거 노란불의 ${p0(A['20'])}가 20거래일 안에 초록불로 바뀌었고, ${p0(A.broke_first)}는 먼저 파는 선을 깼습니다.`);
  return o.map(x => `<li>${x}</li>`).join('');
};
const past = n => {
  const s = S.states[n.state], c = LIGHT[n.state], bar = (l, v, k, m) => `<li class="${k ? 'on ' + k : ''}"><span>${l}</span><u style="width:${v / m * 100}%"></u><em>${p0(v)}</em></li>`;
  const say = {buy: '오른 비율은 아무 때나 산 것과 같았고, 크게 빠진 비율은 낮았습니다.', wait: '초록불보다 크게 빠지는 일이 잦았습니다. 그래서 조건이 채워지기를 기다립니다.', edge: '크게 빠지는 일이 많지는 않았지만, 파는 선이 바로 아래라 사자마자 팔게 되기 쉽습니다.', avoid: '크게 빠지는 일이 가장 잦았던 자리입니다. 반등하는 종목도 많지만 차트로는 가려낼 수 없었습니다.'}[n.state];
  return `<h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bar(NAME[n.state], s.drop20, c, .5)}${bar('전체', S.all.drop20, '', .5)}</ul><h3 class="gap">석 달 뒤 오른 비율</h3><ul class="bars">${bar(NAME[n.state], s.win60, c, 1)}${bar('전체', S.all.win60, '', 1)}</ul><p class="sub gap">${say} ${esc(S.period)}, 미국 ${S.stocks.toLocaleString()}종목. <a href="#record">성적표 보기</a></p>`;
};
const NAME = {buy: '초록불', wait: '노란불, 평균선 위', edge: '노란불, 평균선 아래', avoid: '빨간불'};
const hist = (o, t) => {
  const h = o.detail.history || []; if (h.length < 2) return '';
  const w = h.filter(x => x.ret > 0).length;
  return `<section class="wrap"><h2>${esc(o.subject.name)}에서 이 규칙대로 했다면</h2><p class="sub">${h[0].buy.slice(0, 4)}년부터 ${h.length}번 사서 ${w}번 벌었습니다. 한 종목의 기록은 표본이 적어 참고만 하세요.</p><div class="scroll gap"><table><thead><tr><th>산 날</th><th>판 날</th><th>거래일</th><th>수익</th></tr></thead><tbody>${h.slice().reverse().slice(0, 12).map(x => `<tr><td>${x.buy}</td><td>${x.sell || '보유 중'}</td><td>${x.days}</td><td>${sgn(x.ret * 100)}</td></tr>`).join('')}</tbody></table></div></section>`;
};

/* ── 목록 ── */
const item = r => { const z = rowOf(r), loss = sgn((z.sell / z.close - 1) * 100), up = (z.need / z.close - 1) * 100;
  const right = z.state === 'buy' ? [`파는 선 ${usd(z.sell, z.t)}`, `지금보다 ${loss}`] : z.state !== 'avoid' ? up > .01 ? [`${usd(z.need, z.t)} 위로`, `${sgn(up)} 남음`] : ['가격은 됐습니다', z.early ? `${z.early}거래일 더` : '반년 넘게'] : ['파는 선 아래', `선보다 ${sgn((z.close / z.sell - 1) * 100)}`];
  return `<a href="#${esc(z.t)}"><i class="dot ${LIGHT[z.state]}"></i><div class="nm"><b>${esc(z.name)}</b><small>${esc(z.t)} ${usd(z.close, z.t)} (${sgn(z.chg)})</small></div><div class="r"><b>${right[0]}</b><small>${right[1]}</small></div></a>` };
const spark = (a, c, line) => { const lo = Math.min(...a, line), hi = Math.max(...a, line), X = i => (i / (a.length - 1) * 92 + 1).toFixed(1), Y = v => (33 - (v - lo) / (hi - lo || 1) * 30).toFixed(1);
  return `<svg viewBox="0 0 96 36" aria-hidden="true"><path d="M1 ${Y(line)}H93" stroke="var(--stop)" stroke-width="1.6" stroke-dasharray="4 3"/><path d="M${a.map((v, i) => X(i) + ' ' + Y(v)).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round"/><circle cx="${X(a.length - 1)}" cy="${Y(a[a.length - 1])}" r="3.4" fill="var(--${c})" stroke="var(--bg)" stroke-width="1.2"/></svg>` };
let wide = {buy: false, sell: false};
const spots = k => {
  const P = IX.picks[k], m = new Map(IX.rows.map(r => [r[0], rowOf(r)])), all = P.length, show = wide[k] ? all : 5, buy = k === 'buy', Q = IX.rank;
  const why = z => buy ? `${z.days <= 5 ? `초록불 ${z.days}일째, ` : ''}파는 선까지 ${sgn((z.sell / z.close - 1) * 100).slice(1)}` : `${z.days === 1 ? '마지막 종가에 깨짐' : `깨진 지 ${z.days}일째`}, 선보다 ${sgn((z.close / z.sell - 1) * 100).slice(1)} 아래`;
  const row = (t, i) => { const z = m.get(t); return `<li><a href="#${esc(t)}"><i class="rk">${i + 1}</i><div class="nm"><b>${esc(z.name)}</b><small>${why(z)}</small></div>${spark(IX.picks.spark[t], buy ? 'go' : 'stop', z.sell)}<div class="r"><b>${usd(z.close, t)}</b><small>파는 선 ${usd(z.sell, t)}</small></div></a></li>` };
  const late = Q.sell[Q.sell.length - 1];
  return `<div class="spot ${buy ? 'go' : 'stop'}"><h2>${buy ? '지금 살 자리' : '지금 팔 자리'}</h2><p class="sub">${buy ? `초록불 회사 가운데 파는 선이 가장 가까운 순서입니다. 최근 5년, 이 자리의 상위 10곳은 석 달 안에 20% 넘게 빠진 일이 100번 중 ${Math.round(Q.buy.drop * 100)}번으로, 초록불 전체의 ${Math.round(Q.buy.base_drop * 100)}번보다 적었습니다. 많이 오를 순서는 아닙니다.` : `갖고 있다면 다음 장에 팔 회사입니다. 막 깬 순서입니다. 팔지 않고 석 달 넘게 끈 자리에서는 20% 넘게 더 빠진 일이 100번 중 ${Math.round(late.drop * 100)}번으로, 전체의 ${Math.round(late.base_drop * 100)}번보다 많았습니다.`}</p>
  ${all ? `<ol>${P.slice(0, show).map(row).join('')}</ol>` : `<p class="sub gap">오늘은 없습니다.</p>`}${all > 5 ? `<button type="button" class="open" data-w="${k}" aria-expanded="${wide[k]}">${wide[k] ? '접기' : `${all - 5}곳 더 보기`}</button>` : ''}</div>`;
};
const board = () => {
  document.title = '타점 신호등';
  const g = {go: [], slow: [], stop: []}; IX.rows.forEach(r => g[LIGHT[r[3]]].push(r));
  const near = r => Math.max(0, r[6] / r[4] - 1) * 100 + (r[7] || 200) / 4;
  g.go.sort((a, b) => b[8] / b[4] - a[8] / a[4]); g.slow.sort((a, b) => near(a) - near(b)); g.stop.sort((a, b) => a[9] - b[9] || b[4] / b[8] - a[4] / a[8]);
  const L = {go: ['지금 사도 됩니다', '파는 선이 가까워 틀려도 덜 잃는 종목이 앞에 옵니다.'], slow: ['기다리세요', '초록불에 가까운 종목이 앞에 옵니다.'], stop: ['사지 마세요', '최근에 파는 선을 깬 종목이 앞에 옵니다.']};
  const mine = IX.rows.filter(r => held.has(r[0])), OL = {go: '계속 보유', slow: '팔 준비', stop: '파세요'};
  const own_ = r => { const z = rowOf(r), c = OWN[z.state]; return `<a href="#${esc(z.t)}"><i class="dot ${c}"></i><div class="nm"><b>${esc(z.name)}</b><small>${esc(z.t)} ${usd(z.close, z.t)} (${sgn(z.chg)})</small></div><div class="r"><b>${OL[c]}</b><small>파는 선 ${usd(z.sell, z.t)}</small></div></a>` };
  const lights = `<section class="lights">${Object.keys(L).map(k => `<button type="button" class="${k}" data-k="${k}" aria-pressed="${k === light}"><b>${g[k].length}</b><span>${L[k][0]}</span></button>`).join('')}</section>`;
  main.innerHTML = `${IX.picks ? `<section class="wrap two spots">${spots('buy')}${spots('sell')}</section>` : ''}${mine.length ? `<section class="wrap"><h2>갖고 있는 종목</h2><div class="rows">${mine.map(own_).join('')}</div></section>` : ''}<section class="wrap all"><h2>전체 ${IX.rows.length}종목</h2></section>${lights}<section class="wrap"><h2>${L[light][0]}</h2><p class="sub">${day(IX.asof)} 종가 기준입니다. ${g[light].length ? L[light][1] : ''}</p><div class="rows gap" id="rows">${g[light].slice(0, shown).map(item).join('') || `<p class="sub">오늘은 이 신호의 종목이 없습니다.</p>`}</div>${g[light].length > shown ? `<button type="button" class="more">${g[light].length - shown}종목 더 보기</button>` : ''}</section>`;
  main.querySelectorAll('.lights button').forEach(b => b.onclick = () => { light = b.dataset.k; shown = 24; board(); $(`[data-k=${light}]`).focus() });
  main.querySelectorAll('.open').forEach(b => b.onclick = () => { wide[b.dataset.w] = !wide[b.dataset.w]; const y = scrollY; board(); scrollTo(0, y); $(`[data-w=${b.dataset.w}]`)?.focus({preventScroll: true}) });
  const m = $('.more'); if (m) m.onclick = () => { shown += 60; board() };
};
addEventListener('claude:export', e => { if ($('#rows')) e.detail.setRows('#rows', IX.rows.map(rowOf).map(z => ({종목: z.name, 티커: z.t, 신호: NAME[z.state], 종가: usd(z.close, z.t), '살 가격': z.need > z.close ? usd(z.need, z.t) : '', '파는 선': usd(z.sell, z.t)}))) });

/* ── 성적표: RECORD는 record.js ── */
const view = () => {
  const h = decodeURIComponent(location.hash.slice(1)), v = h === 'record' || h === 'board' || !h ? h || 'board' : 'stock'; ro?.disconnect(); seq++;
  document.querySelectorAll('nav a').forEach(a => a.dataset.v === v ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  v === 'board' ? board() : v === 'record' ? (document.title = '타점 성적표', main.innerHTML = record(S, {sgn, p0, esc})) : stock(h); scrollTo(0, 0);
};
json('data/index.json').then(d => { IX = d; S = d.stats; $('#foot').textContent = `규칙 ${d.version}, ${day(d.asof)} 종가 기준. 미국 장이 끝난 뒤 매일 새로 계산합니다.`; addEventListener('hashchange', view); view() })
  .catch(e => { console.error(e); main.innerHTML = '<p class="load">판정 자료를 불러오지 못했습니다. 잠시 뒤 새로고침해 주세요.</p>' });
}
