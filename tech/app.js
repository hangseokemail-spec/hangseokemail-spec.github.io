/* 차트의 셈은 engine.py가 끝냈고 여기서는 그리기만 한다. */
(() => {
  const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const D = d => { const [y, m, a] = d.split('-').map(Number); return { y, m, a } }, day = d => `${D(d).m}월 ${D(d).a}일`;
  const usd = v => v == null ? '' : '$' + v.toLocaleString('en-US', v >= 10000 ? { maximumFractionDigits: 0 } : { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '%', cl = v => v > 0 ? 'up' : v < 0 ? 'down' : '', ar = v => (v > 0 ? '▲ ' : v < 0 ? '▼ ' : '') + sg(v);
  const SPAN = { '3개월': ['d', 63], '1년': ['d', 252], '5년': ['w', 260] };
  let host = null, IX, rows, cur, span = '1년', candle = false, now = null, nowOn = false, flt = null, word = '', at = null, seq = 0, more = new Set(), week = null, cards = null;
  window.PLAN0?.then(p => { if (p?.list?.length) { cards = new Set(p.list.map(x => x.t)); if (cur && !host) page() } });
  const keep = (k, v) => { try { if (v === undefined) return localStorage.getItem('tech.' + k); localStorage.setItem('tech.' + k, v) } catch { return null } };

  const ribbon = s => { let o = '', i = 0; while (i < s.length) { let j = i; while (s[j] === s[i]) j++; if (s[i] !== '-') o += `<rect x="${i}" width="${j - i + .05}" height="8" fill="var(--s${s[i]})"/>`; i = j } return `<svg class="rib" viewBox="${s.length - 42} 0 42 8" preserveAspectRatio="none" aria-hidden="true">${o}</svg>` };
  // [코드, 이름, 설명, 색]. 아래 차트는 한 번에 둘까지다.
  const IND = [['m', '20일선', '최근 20일 종가의 평균', '#8a5f10'], ['a', '50일선', '최근 50일 종가의 평균', 'var(--mute)'], ['e', '150일선', '최근 150일 종가의 평균', '#1f5c4a'], ['b', '200일선', '최근 200일 종가의 평균', 'var(--ink)'], ['u', '볼린저밴드', '최근 20일에 주로 움직인 폭', '#6f6755'], ['y', '1년 최고와 최저', '최근 1년 종가 기준', 'var(--ink-2)'], ['w', '거래량 평균', '최근 50일 하루 평균 거래량', 'var(--ink-2)']];
  const LOW = [['r', 'RSI', '오른 힘과 내린 힘의 비교'], ['q', 'MACD', '12일 평균과 26일 평균의 차이'], ['x', 'S&P 500과 견준 세기', '시장보다 잘 오르는지 비교'], ['n', 'ATR', '하루에 보통 움직이는 폭']];
  IND.push(['ichi','일목균형표','과거 가격으로 그린 띠와 주가 비교','#8a5f10'], ['trend','슈퍼트렌드','오르내리는 흐름을 보여 주는 선','#1f5c4a'],
    ['sar','파라볼릭 SAR','주가를 따라가는 점','#6b544d'], ['kc','켈트너 채널','평균 변동 폭으로 그린 띠','#4f5f78'],
    ['dc','돈치안 채널','20일 고가와 저가','#a8473a'], ['vwap','20일 VWAP','거래량을 반영한 평균가','#2456c8']);
  LOW.push(['stoch','스토캐스틱','최고가와 최저가 사이의 종가 위치'], ['srsi','스토캐스틱 RSI','최근 RSI의 위치'],
    ['adx','ADX와 DI','추세의 힘과 방향'], ['obv','OBV','오른 날과 내린 날의 누적 거래량 차이'],
    ['mfi','MFI','거래대금이 몰린 쪽'], ['cci','CCI','평균에서 벗어난 정도'], ['wr','윌리엄스 %R','최고가에서 떨어진 정도'], ['cmf','CMF','거래량을 반영한 종가 위치']);
  const catalog = new Map([...IND, ...LOW].map(row => [row[0], row]));
  // 저절로 긋는 선은 engine.py(lines.py)가 셈해 둔 것이다. 다른 지표의 켜는 한도에는 넣지 않는다
  // 1/1 석스님: 셈법을 새로 짠 뒤에 켠다. 그때 catalog에 tl을 넣고 auto와 row('tl') 둘을 되살린다
  const RAIL = { r: ['저항', '#8B3FD1'], s: ['지지', '#0E86B4'] };
  let auto = false;
  const first = ['a', 'b', 'w', 'r', 'x'];
  const tabs = [
    ['추세', ['m', 'e', 'ichi', 'trend', 'sar', 'q', 'adx']],
    ['움직이는 폭', ['u', 'kc', 'dc', 'y', 'n']],
    ['힘과 거래량', ['vwap', 'obv', 'mfi', 'cmf', 'stoch', 'srsi', 'cci', 'wr']]
  ];
  const bands = new Set(['u', 'ichi', 'kc', 'dc']);
  const over = new Set(IND.map(row => row[0]));
  const title = document.title;
  $('h1').textContent = title;
  const SIDE = {0: '200일선 위', 3: '200일선 아래', 2: '200일선과 같음', '-': '200일선 없음'};
  function unpack(part) {
    for (const [k, [scale, ...series]] of Object.entries(part.delta || {})) {
      let total = 0;
      part.i[k] = series.map(d => d == null ? null : (total += d) / scale);
    }
    for (const key of Object.keys(TECH_GUIDES)) part.i[key] ??= Array(part.t.length).fill(null);
    delete part.delta;
  }
  // 저장해 둔 목록도 켰던 순서대로 읽어 같은 한도를 적용한다.
  function enable(selected, k) {
    if (!catalog.has(k) || selected.has(k)) return;
    if (bands.has(k)) for (const id of bands) selected.delete(id);
    const group = [...selected].filter(id => over.has(id) === over.has(k));
    if (group.length >= (over.has(k) ? 3 : 2)) selected.delete(group[0]);
    selected.add(k);
  }
  let ind = new Set();
  for (const k of (keep('ind') ?? 'a,b').split(',')) enable(ind, k);
  // 계획 화면의 작은 차트는 주가와 두 평균선만. 보조지표는 크게 열었을 때 보인다(1/1 석스님 "보조지표는 크게 했을때만 보이게")
  const shown = () => host && !host.wide ? new Set([...ind].filter(k => k === 'a' || k === 'b')) : ind;
  const lows = () => [...shown()].filter(k => LOW.some(x => x[0] === k) && (k !== 'x' || !cur || cur.t !== 'SPY'));
  const LIST = { 'BRK-A': '버크셔' };
  const choose = on => { document.body.classList.toggle('choose', on); $('#open').textContent = document.body.classList.contains('choose') ? '닫기' : '회사 고르기' };
  function side() {
    const firms = rows.filter(r => !r.idx);
    $('#dh').textContent = `전체 ${firms.length}종목`;
    $('#dist').className = flt == null ? '' : 'pick';
    const groups = [['0','200일선 위'], ['3','200일선 아래'], ['2','200일선과 같음'], ['-','200일선 없음']];
    $('#dist').innerHTML = groups.map(([k, label]) => {
      const n = firms.filter(r => r.rib.endsWith(k)).length;
      return n ? `<button type="button" data-k="${k}" aria-pressed="${flt === k}" style="--c:var(--s${k === '-' ? 5 : k})"><span>${label}</span><i style="width:${Math.max(2, n / firms.length * 100)}%"></i><b>${n}개</b></button>` : '';
    }).join('');
    const w = word.trim().toLowerCase(), hit = rows.filter(r => w ? r.t.toLowerCase().startsWith(w) || r.n.toLowerCase().includes(w) || r.alias.includes(w) : flt == null || !r.idx && r.rib.endsWith(flt));
    hit.sort((a, b) => b.idx - a.idx || (a.idx ? 0 : a.n.localeCompare(b.n, 'ko')));
    $('#list').innerHTML = hit.map(r => `<li><button type="button" data-t="${esc(r.t)}" aria-current="${cur?.t === r.t}"><span class="n">${esc(LIST[r.t] || r.n)}${r.n === r.t ? '' : `<small>${esc(r.t)}</small>`}</span><span class="p">${usd(r.px)} <span class="${cl(r.chg)}">${sg(r.chg)}</span></span><span class="s">${SIDE[r.rib.slice(-1)] || ''}${r.asof === IX.asof ? '' : ' · ' + day(r.asof)}</span>${ribbon(r.rib)}</button></li>`).join('') || '<li class="none">이름이나 티커를 다시 확인해 주세요.</li>';
  }

  // 누르기 전에 미리 받아 두는 회사 자료. 한 번 받은 것은 다시 받지 않는다
  const box0 = new Map();
  const load = t => { if (!box0.has(t)) box0.set(t, fetch(`data/t/${encodeURIComponent(t)}.json?v=${encodeURIComponent(IX.made)}`).then(r => { if (!r.ok) throw 0; return r.json() }).then(o => { unpack(o.d); unpack(o.w); return o }).catch(e => { box0.delete(t); throw e })); return box0.get(t) };
  async function show(t) {
    const me = ++seq;
    if (cur?.t === t) { at = null; page(); side(); return }
    let o;
    try { o = await load(t) }
    catch { if (me === seq) (host ? host.el : $('#main')).innerHTML = '<p class="load">이 회사의 자료를 받지 못했습니다. 잠시 뒤 다시 눌러 주세요.</p>'; return }
    let nw = null; if (NOW.has(t)) try { const r = await fetch(`data/now/${encodeURIComponent(t)}.json?v=${encodeURIComponent(IX.made)}`); if (r.ok) nw = await r.json() } catch { }
    if (me !== seq) return;
    now = NOW.live(nw) && nw.asof === o.asof ? nw : null; if (now) NOW.set(now);
    cur = o; at = null; keep('last', t); choose(false);
    if (!host) document.title = o.n + ' ' + title;
    page(); side();
    const on = $('#list [aria-current=true]'); if (on && on.offsetParent) { const L = $('#list'), y = on.offsetTop - L.offsetTop; if (y < L.scrollTop || y + on.offsetHeight > L.scrollTop + L.clientHeight) { const b = on.parentNode.previousElementSibling; L.scrollTop = b ? b.offsetTop - L.offsetTop : 0 } }
  }

  const fig = s => `<svg viewBox="0 0 200 48" preserveAspectRatio="none" aria-hidden="true">${s}</svg>`;
  const nextEarn = e => e.next ? `다음 발표 ${day(e.next)} 예정, ${e.left}거래일 남음` : '다음 발표일은 아직 나오지 않음';
  function tiles(o) {
    const idx = o.t === 'SPY' || o.t === 'QQQ', T = [], put = (h, big, p, f, id) => T.push(`<${id ? `button type="button" id="${id}"` : 'section'} class="tile"><div><h2>${h}</h2><div class="big">${big}</div><p>${p}</p></div>${f}</${id ? 'button' : 'section'}>`);
    if (idx) {
      const all = rows.filter(r => !r.idx && r.ma200 != null), on = all.filter(r => r.rib.endsWith('0')).length;
      put('200일선 위에 있는 회사', `${all.length}곳 중 ${on}곳`, '이 앱의 회사 목록에서 센 수', fig(`<rect y="14" width="200" height="20" fill="var(--track)"/><rect y="14" width="${on / all.length * 200}" height="20" fill="var(--ink)"/>`));
    } else {
      const L = o.rel.line, lo = Math.min(...L, 100), hi = Math.max(...L, 100), y = v => 44 - (v - lo) / (hi - lo || 1) * 40, e = L.length - 1, r = o.rel.r3;
      put('S&amp;P 500과 견준 석 달', r == null ? '자료가 짧음' : `<span class="${cl(r)}">${sg(r)}</span><small>${r > 0 ? '더 올랐음' : r < 0 ? '뒤처짐' : '같음'}</small>`, o.rel.rank ? `1년 상승률은 ${o.rel.rank[1]}종목 중 ${o.rel.rank[0]}위` : '점선은 S&amp;P 500', fig(`<path d="M0 ${y(100)}H200" stroke="var(--line)" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/><path d="M${L.map((v, i) => (i / (e || 1) * 200).toFixed(1) + ' ' + y(v).toFixed(1)).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2" vector-effect="non-scaling-stroke"/>`));
    }
    if (!idx && o.er?.p.length >= 4) {
      const P = o.er.p, n = P.filter(x => x[3] <= -5).length, up = P.filter(x => x[3] >= 5).length, m = Math.max(6, ...P.map(x => Math.abs(x[3]))), w = 200 / P.length;
      put('실적 발표 뒤 첫날', n ? `${P.length}번 중 ${n}번<small>5% 넘게 하락</small>` : `5% 넘게 내린 적 없음<small>최근 ${P.length}번</small>`, `${nextEarn(o.er)}<small class="go">날짜별로 보기</small>`,
        fig(`<path d="M0 24H200" stroke="var(--line)" vector-effect="non-scaling-stroke"/>${P.map((x, i) => { const h = Math.max(1, Math.abs(x[3]) / m * 23); return `<rect x="${(i * w + w * .22).toFixed(1)}" y="${(x[3] > 0 ? 24 - h : 24).toFixed(1)}" width="${(w * .56).toFixed(1)}" height="${h.toFixed(1)}" fill="var(--s${x[3] > 0 ? 0 : 3})"/>` }).join('')}`), 'earn');
    } else if (!idx && o.tt) { const n = o.tt.filter(x => x[1]).length, no = o.tt.filter(x => x[1] === false).map(x => x[0]); put('미너비니 조건', `8개 가운데 ${n}개<small class="go">조건 보기</small>`, no.length ? `안 맞는 조건은 ‘${esc(no[0])}’${no.length > 1 ? `. 그 밖에 ${no.length - 1}가지` : ''}` : '모두 맞습니다', `<span class="dots" aria-hidden="true">${o.tt.map(x => `<i class="${x[1] ? 'y' : ''}"></i>`).join('')}</span>`, 'cond') }
    else put('1년 가운데 지금 자리', `최고가보다 ${sg(o.hip)}`, `최저 ${usd(o.lo)}, 최고 ${usd(o.hi)}`, fig(`<path d="M0 24H200" stroke="var(--line)" stroke-width="4" vector-effect="non-scaling-stroke"/><rect x="${(o.px - o.lo) / (o.hi - o.lo || 1) * 196}" y="10" width="4" height="28" fill="var(--ink)"/>`));
    return T.join('');
  }

  const gap = (v, u) => '<span class="nb">' + (v > 0 ? '+' : v < 0 ? '−' : '') + Math.round(Math.abs(v)) + u + '</span>';   // 이익 예상은 90일, 주가는 석 달 동안 S&P 500과 견준 차이(core/radar/gap.py)
  // 회사 화면 왼쪽에 늘 나와 있는 보조지표 이름(1/1 석스님). 작게 볼 때 누르면 크게 열리며 켜진다
  const lit = k => showing() ? false : k === 'tl' ? auto : shown().has(k);
  function rail() {
    const el = host?.el.parentNode.querySelector('.rail'); if (!el) return;
    const big = !!host.wide, top = el.scrollTop, left = el.scrollLeft, has = k => k !== 'x' || cur.t !== 'SPY';
    const row = k => { const [, n, , c] = catalog.get(k); return `<div><button type="button" data-r="${k}" aria-pressed="${lit(k)}"><i style="--c:${c || 'var(--ink)'}"></i>${esc(n)}</button>${big ? `<button type="button" class="q" data-guide="${k}" aria-label="${esc(n)} 설명">?</button>` : ''}</div>` };
    el.innerHTML = `<h3>보조지표</h3>${first.filter(has).map(k => row(k) + (k === 'b' && !big ? '<h4>누르면 크게 열립니다</h4>' : '')).join('')}${tabs.map(([n, K]) => `<h4>${n}</h4>${K.map(row).join('')}`).join('')}`;
    el.scrollTop = top; el.scrollLeft = left;
  }
  const mark = () => document.querySelectorAll('.rail [data-r]').forEach(b => b.setAttribute('aria-pressed', lit(b.dataset.r)));
  function tap(k) {
    if (showing()) { nowOn = false; page(); if (lit(k)) return }   // 「1년 들고 있으면」에서 누르면 주가 차트로 돌아와 그 지표를 보인다
    if (host.wide || k === 'tl' || k === 'a' || k === 'b') return flip(k);
    enable(ind, k); keep('ind', [...ind].join(',')); host.wide = true; page();
  }

  const showing = () => now && nowOn;   // 「1년 들고 있으면」 탭(now.js)
  function page() {
    const o = cur; G = null; $('#main').className = !host && showing() ? 'isnow' : '';
    const spans = `<div class="seg" id="span">${Object.keys(SPAN).map(k => `<button type="button" aria-pressed="${!showing() && k === span}">${k}</button>`).join('')}${now ? `<button type="button" id="year" aria-pressed="${!!showing()}">1년 들고 있으면</button>` : ''}</div>`;
    const wide = () => { host.el.querySelector('.read').insertAdjacentHTML('afterend', `<button type="button" id="wide" aria-pressed="${!!host.wide}">${host.wide ? '작게' : '크게'}</button>`); host.el.parentNode.classList.toggle('wide', !!host.wide) };
    if (showing()) {
      const read = `<div class="read" aria-live="off">${NOW.read()}</div>`;
      if (host) { $('#main').innerHTML = ''; host.el.innerHTML = `<div class="bar">${spans}${read}</div><div id="chart"></div><div class="nowlinks">${NOW.links()}</div>`; wide(); rail() }
      else $('#main').innerHTML = `<div class="top"><div><div class="who">${esc(o.n)}<small>${esc(o.t)}</small><span class="ok">${NOW.ok()}</span></div></div><div class="px"><b>${usd(o.px)}</b><span class="${cl(o.chg)}">${ar(o.chg)}</span></div></div>
<p class="turn">${NOW.turn()}</p><p class="say">${NOW.say()}</p>
<div class="bar">${spans}<div class="seg" id="sum" aria-label="산 돈">${[100, 500, 1000].map(v => `<button type="button" data-sum="${v}" aria-pressed="${v === NOW.sum}">${v.toLocaleString()}만 원</button>`).join('')}</div>${read}</div>
<div id="chart"></div><div class="tiles">${NOW.tiles()}</div>
<div class="foot">${o.rel && IX.radar?.includes(o.t) ? `<a href="/radar/#${esc(o.t)}">이번 실적 보기</a>` : ''}${more.has(o.t) ? `<a href="/top100/c/${esc(o.t)}.html">쌓인 기록 보기</a>` : ''}<p>미국 ${day(o.asof)} 종가 기준. 사고파는 결정은 스스로 하셔야 합니다</p></div>`;
      NOW.draw($('#chart')); watch.disconnect(); watch.observe($('#chart')); return;
    }
const bar = `<div class="bar">${spans}<div class="seg" id="kind"><button type="button" aria-pressed="${!candle}">선</button><button type="button" aria-pressed="${candle}">봉</button></div>${host ? '' : '<button type="button" id="ind">보조지표</button>'}<div class="read" aria-live="off"></div></div>`;
    if (host) { $('#main').innerHTML = ''; host.el.innerHTML = bar + '<ul id="notes" hidden></ul><button type="button" id="more-notes" hidden></button><div id="chart"></div>'; host.el.querySelector('.read').insertAdjacentHTML('afterend', `<button type="button" id="wide" aria-pressed="${!!host.wide}">${host.wide ? '작게' : '크게'}</button>`); host.el.parentNode.classList.toggle('wide', !!host.wide); rail() }
    else     $('#main').innerHTML = `<div class="top"><div><div class="who">${esc(o.n)}${o.n === o.t ? '' : `<small>${esc(o.t)}</small>`}</div><h2 class="now">${esc(o.say)}</h2></div><div class="px"><b>${usd(o.px)}</b><span class="${cl(o.chg)}">${ar(o.chg)}</span></div></div>
<p class="say">${cards && !cards.has(o.t) ? '매매 카드가 아직 없는 회사라 차트만 봅니다 <a class="wk" href="screen.html">조건으로 고르기로 돌아가기</a>' : '차트만 보는 화면입니다. 사고팔 값은 「지금 사?」 첫 화면에서 봅니다'}${week ? week.t === o.t ? `<a class="wk" href="/radar/v3/#f5-gap">이익 예상 ${gap(week.eps, '%')}인데 주가 ${gap(week.rel, '%p')}</a>` : `<a class="wk" href="#${esc(week.t)}">이번 주 살필 회사 ${esc(week.n)}, 예상 ${gap(week.eps, '%')}인데 주가 ${gap(week.rel, '%p')}</a>` : ''}</p>${bar}
<ul id="notes"></ul><button type="button" id="more-notes" aria-controls="notes" aria-expanded="false" hidden>더 보기</button>
<div id="chart"></div><div class="tiles">${tiles(o)}</div>
<div class="foot">${o.rel && o.t !== 'QQQ' && IX.radar?.includes(o.t) ? `<a href="/radar/#${esc(o.t)}">이번 실적 보기</a>` : ''}${more.has(o.t) ? `<a href="/top100/c/${esc(o.t)}.html">쌓인 기록 보기</a>` : ''}${o.er?.p.length >= 4 && o.tt ? `<button type="button" id="cond">미너비니 조건 ${o.tt.length}개 중 ${o.tt.filter(x => x[1]).length}개</button>` : ''}<button type="button" id="how">차트 읽는 법</button><p>미국 ${day(o.asof)} 종가 기준${o.partial ? ' · 일부 지표는 최근 일봉만 반영' : ''}</p></div>`;
    host?.m?.on?.(o); draw(); read(); watch.disconnect(); watch.observe($('#chart'));
  }
  const watch = new ResizeObserver(() => { const b = $('#chart'); if (b && showing()) return NOW.draw(b); if (G && b && (b.clientWidth !== G.W || b.clientHeight !== G.H)) { draw(); read() } });

  function how() {
    const d = $('#help');
    d.innerHTML = '<h2>차트 읽는 법</h2><p>주가 선과 색 띠는 종가가 200일선 위면 빨강, 아래면 파랑입니다. 회색은 값이 같거나 자료가 부족한 날입니다.</p><p>설명에서는 주가가 선과 1% 안쪽이면 걸쳐 있다고 씁니다.</p><p>봉은 시가보다 종가가 높거나 같으면 빨강입니다. 5년 차트의 지표는 매주 마지막 거래일 값입니다.</p><p>차트 위 지표 이름을 누르면 지금 값을 풀어 줍니다.</p><button type="button" id="shut">닫기</button>';
    d.showModal();
  }

  function cond() {
    const d = $('#help');
    d.innerHTML = `<h2>${esc(cur.n)}의 미너비니 조건</h2><p>오르는 힘이 센 회사를 고르는 여덟 조건</p><table>${cur.tt.map(x => `<tr><td>${esc(x[0])}</td><th class="${x[1] ? '' : 'no'}">${x[1] == null ? '자료가 짧음' : x[1] ? '맞음' : '안 맞음'}</th></tr>`).join('')}</table><button type="button" id="shut">닫기</button>`;
    d.showModal();
  }

  function earn() {
    const d = $('#help'), P = [...cur.er.p].reverse(), g = v => `<span class="${cl(v)}">${sg(v)}</span>`;
    d.innerHTML = `<h2>${esc(cur.n)}의 실적 발표 뒤 첫날</h2><p>${nextEarn(cur.er)}. 예정일은 바뀔 수 있습니다.</p><table class="er"><tr><td>발표한 날</td><th>장 시작</th><th>장 마감</th></tr>${P.map(x => `<tr><td>${x[0].slice(0, 4)}년 ${day(x[0])}</td><th>${g(x[2])}</th><th>${g(x[3])}</th></tr>`).join('')}</table><p>발표를 처음 반영한 거래일의 주가를 전날 종가와 견준 값입니다. 장이 시작할 때 이미 크게 움직이므로, 그날 팔려고 해도 전날 값에 팔리지 않을 수 있습니다.</p><button type="button" id="shut">닫기</button>`;
    d.showModal();
  }

  let activeTab = 0;
  function selectTab(index) {
    activeTab = index;
    tabs.forEach((_, i) => {
      const tab = $('#tab-' + i);
      tab.setAttribute('aria-selected', i === index);
      tab.tabIndex = i === index ? 0 : -1;
      $('#panel-' + i).hidden = i !== index;
    });
    $('#tab-' + index).focus();
  }
  function pick(focus) {
    const d = $('#help');
    if (!focus) activeTab = 0;
    const row = k => {
      const [, n, t, c] = catalog.get(k);
      if (k === 'x' && cur.t === 'SPY') return '<p class="self">S&amp;P 500은 자기 자신과 비교하지 않습니다.</p>';
      const place = bands.has(k) ? '겹침 · 띠' : over.has(k) ? '겹침' : '아래 칸';
      return `<div class="opt"><button type="button" class="toggle" data-i="${k}" aria-label="${esc(n)} 표시" aria-pressed="${kept(k)}"><i${c ? ` style="--c:${c}"` : ''}></i></button><button type="button" class="info" data-guide="${k}"><b>${esc(n)}</b><span>${place}</span><span>${esc(t)}</span></button></div>`;
    };
    d.innerHTML = `<div class="pick-head"><h2>보조지표</h2><button type="button" id="shut">닫기</button></div>
      <div class="options"><p>네모를 눌러 켜고 끕니다. 이름을 누르면 설명이 나옵니다.</p>
      <h3>먼저 볼 다섯</h3>${first.map(row).join('')}
      <p class="limits">차트에 겹치는 지표는 셋까지, 아래 칸은 둘까지입니다. 더 켜면 먼저 켠 지표가 꺼집니다. 띠는 하나만 켤 수 있어 새 띠가 이전 띠를 대신합니다.</p>
      <div class="tabs" role="tablist" aria-label="다른 보조지표">${tabs.map(([label], i) =>
        `<button type="button" role="tab" id="tab-${i}" data-tab="${i}" aria-controls="panel-${i}" aria-selected="${i === activeTab}" tabindex="${i === activeTab ? 0 : -1}">${label}</button>`).join('')}</div>
      ${tabs.map(([, keys], i) => `<div role="tabpanel" id="panel-${i}" aria-labelledby="tab-${i}"${i === activeTab ? '' : ' hidden'}>${keys.map(row).join('')}</div>`).join('')}</div>`;
    d.className = 'pick'; if (!d.open) d.showModal();
    if (focus) d.querySelector(`[data-guide="${focus}"]`).focus();
    else d.scrollTop = 0;
  }
  function guide(k, back) {
    const d = $('#help'), [name, value] = note(k, G.N - 1);
    const [question, reading, caution, formula] = TECH_GUIDES[k];
    const lines = [`${esc(cur.n)} · ${day(cur.asof)}<br><b>${name}</b><br>${value}`, question, reading, caution];
    d.className = 'guide';
    d.innerHTML = `<h2>${esc(catalog.get(k)[1])}</h2><dl>${lines.map((line,i) => `<div><dt>${['지금은','무엇을 재나','어떻게 보나','언제 속나'][i]}</dt><dd>${line}</dd></div>`).join('')}</dl>
      <small class="formula"><b>셈법</b> ${formula}</small>
      <button type="button" id="shut">닫기</button>${back ? `<button type="button" data-back="${k}">목록으로</button>` : ''}`;
    if (!d.open) d.showModal();
    d.scrollTop = 0; $('#shut').focus({preventScroll:true});
  }
  const kept = k => k === 'tl' ? auto : ind.has(k);
  function flip(k) {
    if (k === 'tl') { auto = !auto; keep('tl', auto ? '1' : '0') }
    else if (ind.has(k)) ind.delete(k);
    else enable(ind, k);
    keep('ind', [...ind].join(',')); document.querySelectorAll('.toggle').forEach(b => b.setAttribute('aria-pressed', kept(b.dataset.i))); mark(); draw(); read();
  }

  // 켠 지표마다 값과 뜻 한 줄. 그날의 값이며 앞날을 말하지 않는다
  function note(k, i) {
    const I = G.I, p = G.c[i], v = k === 'y' ? cur.hi : k === 'a' ? G.A[i] : k === 'b' ? G.B[i] : I[k]?.[i];
    const N = esc(catalog.get(k)[1]), week = span === '5년';
    if (k === 'tl') { const L = cur.tl || []; return [N, L.map(q => `${q[1] === 'flat' ? '가로' : '기운'} ${RAIL[q[0]][0]}선 ${usd(q[4])}, ${q[5].length}번 닿음`).join('. ') || '지금은 세 번 이상 닿은 선이 없습니다'] }
    const off = q => p === q ? '종가와 같습니다' : `종가가 ${Math.abs((p / q - 1) * 100).toFixed(1)}% ${p > q ? '위' : '아래'}입니다`;

    if (v == null) return [N, '계산할 자료가 부족합니다'];
    if (['a','b','e','m','vwap','trend','sar'].includes(k)) return [`${N} ${usd(v)}`, off(v)];
    if (['u','kc','dc'].includes(k)) {
      const l = k === 'u' ? 2 * I.m[i] - v : I[k + 'Low'][i];
      return [`${N} ${usd(l)}~${usd(v)}`, p > v ? '종가가 위쪽 선을 넘었습니다' : p < l ? '종가가 아래쪽 선을 밑돕니다' : `종가가 ${p >= (v + l) / 2 ? '위' : '아래'}쪽 절반에 있습니다`];
    }
    if (k === 'ichi') {
      const a = I.cloudA[i], b = I.cloudB[i], base = I.base[i];
      return [`${N} 전환 ${usd(v)}${base == null ? '' : ' 기준 ' + usd(base)}`, b == null ? '구름을 그릴 자료가 부족합니다' : `종가가 구름 ${p > Math.max(a,b) ? '위' : p < Math.min(a,b) ? '아래' : '안'}에 있습니다`];
    }
    if (k === 'y') return [N, `최고 ${usd(cur.hi)}, 최저 ${usd(cur.lo)}. ${cur.hip ? `최신 종가는 최고가보다 ${Math.abs(cur.hip)}% 낮습니다` : '최신 종가가 최고가입니다'}`];
    if (k === 'w') return [N + ' ' + v.toLocaleString('ko-KR') + '주', v ? `${week ? '그 주 하루 평균' : '하루'} 거래량은 평소의 ${(G.v[i] / v / (week ? I.k[i] : 1)).toFixed(1)}배입니다` : '거래가 없습니다'];
    if (k === 'r') return [`RSI ${v}`, Math.abs(v - 50) < 2 ? '오른 힘과 내린 힘이 비슷합니다' : v > 50 ? '오른 힘이 더 셉니다' : '내린 힘이 더 셉니다'];
    if (k === 'q') return [`MACD ${v.toFixed(2)}`, I.g[i] == null ? '시그널선을 그릴 자료가 부족합니다' : `9일 평균${v === I.g[i] ? '과 같습니다' : v > I.g[i] ? ' 위입니다' : ' 아래입니다'}`];
    if (k === 'x') {
      const b = Math.max(0, i - (week ? 13 : 63)), r = (v / I.x[b] - 1) * 100;
      return [`${N} ${v}`, i === b || !I.x[b] ? '비교할 이전 값이 없습니다' : `${i-b}${week ? '주' : '거래일'} 전보다 ${Math.abs(r).toFixed(1)}% ${r >= 0 ? '세졌습니다' : '약해졌습니다'}`];
    }
    if (k === 'n') return [`ATR ${v}%`, `하루에 ${usd(v / 100 * p)}쯤 움직였습니다`];
    if (k === 'obv') {
      const b = Math.max(0, i - (week ? 4 : 20)), prev = I.obv[b];
      return [`OBV ${v.toLocaleString('ko-KR')}주`, prev == null || b === i ? '비교할 자료가 부족합니다' : `${i-b}${week ? '주' : '거래일'} 전${v === prev ? '과 같습니다' : v > prev ? '보다 늘었습니다' : '보다 줄었습니다'}`];
    }
    if (k === 'adx') {
      const a = I.plus[i], b = I.minus[i];
      return [`ADX ${v} · +DI ${a} · −DI ${b}`, `${a === b ? '양쪽 힘이 비슷합니다' : a > b ? '상승 쪽이 우세합니다' : '하락 쪽이 우세합니다'}. 추세는 ${v >= 25 ? '뚜렷한 편입니다' : '약한 편입니다'}`];
    }
    if (k === 'cmf') return [`CMF ${v}`, v === 0 ? '양쪽 힘이 같습니다' : `${v > 0 ? '고가' : '저가'} 쪽에 무게가 실렸습니다`];
    if (k === 'cci') return [`CCI ${v}`, v === 0 ? '20일 평균과 같습니다' : `20일 평균보다 ${Math.abs(v) >= 100 ? '많이 ' : ''}${v > 0 ? '높습니다' : '낮습니다'}`];
    if (k === 'mfi') return [`MFI ${v}`, v === 50 ? '거래대금이 비슷합니다' : `${v > 50 ? '오른' : '내린'} 날 거래대금이 더 큽니다`];
    const z = k === 'wr' ? v + 100 : v, d = k === 'stoch' ? I.slow[i] : I.signal[i];
    return [k === 'wr' ? `${N} ${v}` : `${N} %K ${v}${d == null ? '' : ' · %D ' + d}`, `${k === 'srsi' ? 'RSI가' : '종가가'} 최근 범위의 ${z >= 80 ? '위쪽' : z <= 20 ? '아래쪽' : '가운데'}에 가깝습니다`];
  }
  function expandNotes(open) {
    const button = $('#more-notes');
    $('#notes').className = open ? 'expanded' : '';
    button.setAttribute('aria-expanded', open);
    button.textContent = open ? '접기' : '더 보기';
  }
  function notes() {
    const L = [...ind].filter(k => k !== 'x' || cur.t !== 'SPY'), i = at ?? G.N - 1;
    const target = $('#notes');
    if (target.dataset.keys !== L.join(',')) {
      target.dataset.keys = L.join(',');
      $('#more-notes').hidden = L.length <= 3;
      expandNotes(false);
      target.innerHTML = L.map(k => `<li><button type="button" data-guide="${k}"><b></b> <span></span></button></li>`).join('');
    }
    L.forEach((k,j) => {
      const [label, info] = note(k,i), btn = target.children[j].firstChild;
      btn.firstChild.innerHTML = label; btn.lastChild.textContent = info;
    });
  }

  let G = null;
  function draw() {
    const o = cur, box = $('#chart'), ind = shown(); if (!box) return;
    const P = lows(); box.style.setProperty('--n', P.length);
    const W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 50) return;
    const [k, n] = SPAN[span], S = o[k], a = Math.max(0, S.t.length - n), N = S.t.length - a, c = S.c.slice(a), h = S.h.slice(a), l = S.l.slice(a), op = S.o.slice(a), v = S.v.slice(a), A = S.a.slice(a), B = S.b.slice(a), st = S.s.slice(a), t = S.t.slice(a), I = Object.fromEntries(Object.entries(S.i).map(([k, x]) => [k, x.slice(a)]));
    const M = host && host.m, mi = d => t.findIndex(x => x >= d);
    G = { o, N, c, t, st, A, B, v, I, W, H }; notes(); if (box.clientHeight !== H) return draw();
    const overlays = [];
    function overlay(k, keys, colors) {
      if (!ind.has(k)) return;
      keys.forEach((key, i) => { if (I[key]) overlays.push([I[key], colors?.[i] || tone(k), i % 2 ? '5 3' : '', key]) });
    }
    const tone = k => catalog.get(k)[3];
    overlay('ichi', ['ichi','base','cloudA','cloudB'], ['#8a5f10','#2456c8','#a8473a','#4f5f78']);
    overlay('trend',['trend']); overlay('sar',['sar']); overlay('vwap',['vwap']);
    overlay('kc',['kc','kcLow']); overlay('dc',['dc','dcLow']);
    const R = Math.max(auto && o.tl?.length ? 120 : W < 560 ? 101 : 112, 67 + 7.2 * Math.max(...[o.ma200, o.ma50, o.px].map(x => short(x).length))), X1 = W - R, PH = P.length ? Math.max(56, Math.min(104, Math.round(H * .165))) : 0, LB = H - 22 - P.length * PH, VH = Math.round((LB + 22) * .13), RB = M ? 0 : 12, PB = LB - VH - RB - 18, PT = 10;
    const all = [...overlays.flatMap(x => x[0]), ...(candle ? h : c), ...(candle ? l : c), ...(ind.has('a') ? A : []), ...(ind.has('b') ? B : []), ...(ind.has('m') ? I.m : []), ...(ind.has('e') ? I.e : []), ...(ind.has('u') ? I.u.flatMap((x, i) => x == null ? [] : [x, 2 * I.m[i] - x]) : [])].filter(x => x);
    if (M) for (const q of M.lines) if (Math.abs(q[0] / o.px - 1) < .3) all.push(q[0]);
    let lo = Math.min(...all), hi = Math.max(...all);
    // 저절로 그은 선. 5년 그림은 주마다 본 값이라 가로선만 긋는다. 그림을 너무 누르면 그 선은 뺀다
    const full = S.t, Z = (auto && o.tl || []).filter(q => span !== '5년' || q[1] === 'flat').map(q => {
      const i0 = Math.max(0, full.findIndex(d => d >= q[2])) - a, e = N - 1, g = (q[4] - q[3]) / (e - i0 || 1), b = Math.max(0, i0);
      return { k: q[0], flat: q[1] === 'flat', b, p: q[3] + g * (b - i0), g, v: q[4], n: q[5].length, on: q[5].map(d => full.findIndex(x => x >= d) - a).filter(i => i >= 0) };
    }).filter(q => q.v > lo - (hi - lo) * .2 && q.v < hi + (hi - lo) * .2);
    Z.forEach(q => { lo = Math.min(lo, q.v); hi = Math.max(hi, q.v) });
    // 1년 최고와 최저는 그림을 너무 누르지 않을 때만 선으로 넣는다. 값은 글로 늘 보인다
    const EX = ind.has('y') ? [['1년 최고 ', o.hi], ['1년 최저 ', o.lo]].filter(x => x[1] > lo - (hi - lo) * .25 && x[1] < hi + (hi - lo) * .25) : []; EX.forEach(x => { lo = Math.min(lo, x[1]); hi = Math.max(hi, x[1]) });
    const log = span === '5년' && lo > 0, f = log ? Math.log : x => x, pd = (f(hi) - f(lo)) * .04 || 1, y0 = f(lo) - pd, y1 = f(hi) + pd;
    const Y = p => PT + (y1 - f(p)) / (y1 - y0) * (PB - PT), w = X1 / N, X = i => (i + .5) * w;
    let s = '';
    // 달과 해의 눈금
    let px = -99; t.forEach((d, i) => { if (!i) return; const p = D(t[i - 1]), q = D(d), nw = span === '5년' ? p.y !== q.y : p.m !== q.m; if (nw && X(i) - px > 40 && X(i) < X1 - 20) { px = X(i); s += `<path d="M${px.toFixed(1)} ${PT}V${H - 20}" stroke="var(--hair)"/><text x="${px.toFixed(1)}" y="${H - 5}">${span === '5년' ? q.y : q.m === 1 ? q.y + '년' : q.m + '월'}</text>` } });
    const path = (q, y = Y) => { let on = 0, z = ''; q.forEach((p, i) => { if (p == null) { on = 0; return } z += (on ? 'L' : 'M') + X(i).toFixed(1) + ' ' + y(p).toFixed(1); on = 1 }); return z }, line = (q, c, w = 1.4, d = '', y) => `<path d="${path(q, y)}" fill="none" stroke="${c}" stroke-width="${w}"${d && ` stroke-dasharray="${d}"`}/>`;
    if (ind.has('u')) { const q = I.u.map((x, i) => x == null ? null : 2 * I.m[i] - x), i = q.findIndex(x => x != null); if (i >= 0) s += `<path d="${path(I.u)}L${q.map((p, j) => [j, p]).slice(i).reverse().map(([j, p]) => X(j).toFixed(1) + ' ' + Y(p).toFixed(1)).join('L')}Z" fill="var(--track)" opacity=".5"/>` + line(I.u, tone('u'), 1) + line(q, tone('u'), 1) }
    EX.forEach(x => { s += `<path d="M0 ${Y(x[1]).toFixed(1)}H${X1}" stroke="${tone('y')}" stroke-dasharray="1 4"/>` });
    if (ind.has('m')) s += line(I.m, tone('m')); if (ind.has('e')) s += line(I.e, tone('e'));
    if (ind.has('b')) s += `<g opacity=".75">${line(B, tone('b'), 1.6)}</g>`; if (ind.has('a')) s += line(A, tone('a'), 1.4, '5 4');
    if (ind.has('ichi') && I.cloudB) {
      // 후행스팬은 종가 점을 26거래일 왼쪽에 놓는다. 주봉은 각 주의 거래일 수를 쓴다.
      let lag = '';
      c.forEach((p, i) => {
        let j = i, days = 26;
        while (j > 0 && days >= (I.k?.[j] || 1)) {
          days -= I.k?.[j] || 1;
          j--;
        }
        if (j > 0 || !days) lag += (lag ? 'L' : 'M') + X(j - days / (I.k?.[j] || 1)).toFixed(1) + ' ' + Y(p).toFixed(1);
      });
      s += `<path d="${lag}" fill="none" stroke="#1f5c4a" stroke-width="1.2" opacity=".8"/>`;
      for (let i = 1; i < N; i++) {
        const a = I.cloudA, b = I.cloudB;
        if ([a[i-1],b[i-1],a[i],b[i]].some(x => x == null)) continue;
        s += `<path d="M${X(i-1)} ${Y(a[i-1])}L${X(i)} ${Y(a[i])}V${Y(b[i])}L${X(i-1)} ${Y(b[i-1])}Z" fill="var(--s${a[i] >= b[i] ? 0 : 3})" opacity=".12"/>`;
      }
    }
    for (const [values, color, dash, key] of overlays) {
      if (key === 'sar') values.forEach((p,i) => { if (p != null) s += `<circle cx="${X(i)}" cy="${Y(p)}" r="1.65" fill="${color}"/>` });
      else if (key === 'trend') {
        for (const up of [true,false]) s += line(values.map((p,i) => p != null && (p <= c[i]) === up ? p : null), up ? 'var(--s0)' : 'var(--s3)', 1.8);
      } else s += line(values, color, 1.3, dash);
    }
    const col = i => M ? 'var(--ink)' : st[i] === '-' ? 'var(--soft)' : `var(--s${st[i]})`;
    if (candle) c.forEach((p, i) => { const u = p >= op[i], q = u ? 'var(--up)' : 'var(--down)', bw = Math.max(1, w * .64); s += `<path d="M${X(i).toFixed(1)} ${Y(h[i]).toFixed(1)}V${Y(l[i]).toFixed(1)}" stroke="${q}"/><rect x="${(X(i) - bw / 2).toFixed(1)}" y="${Y(Math.max(p, op[i])).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1, Math.abs(Y(p) - Y(op[i]))).toFixed(1)}" fill="${q}"/>` });
    else { let i = 0; while (i < N) { let j = i; while (j < N - 1 && st[j + 1] === st[i]) j++; const b = Math.max(0, i - 1); s += `<path d="M${c.slice(b, j + 1).map((p, q) => X(b + q).toFixed(1) + ' ' + Y(p).toFixed(1)).join('L')}" fill="none" stroke="${col(i)}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`; i = j + 1 } s += `<circle cx="${X(N - 1).toFixed(1)}" cy="${Y(c[N - 1]).toFixed(1)}" r="5" fill="${col(N - 1)}"/>` }
    if (Z.length) s += `<clipPath id="zone"><rect x="0" y="${PT}" width="${X1}" height="${PB - PT}"/></clipPath><g clip-path="url(#zone)">${Z.map(q => { const c = RAIL[q.k][1], y = i => Y(q.p + q.g * (i - q.b)); return `<path d="M${X(q.b).toFixed(1)} ${y(q.b).toFixed(1)}L${X1} ${y(N - 1).toFixed(1)}" fill="none" stroke="${c}" stroke-width="${q.flat ? 1.5 : 2}"/>${q.on.map(i => `<circle cx="${X(i).toFixed(1)}" cy="${y(i).toFixed(1)}" r="3.5" fill="#fff" stroke="${c}" stroke-width="1.8"/>`).join('')}` }).join('')}</g>`;
    if (M) s += marks(M, { X, Y, N, X1, PT, PB, c, t, mi });
    // 200일선 위아래
    const ry = PB + 8; let i = 0; if (!M) while (i < N) { let j = i; while (j < N && st[j] === st[i]) j++; s += `<rect x="${(i * w).toFixed(1)}" y="${ry}" width="${((j - i) * w).toFixed(1)}" height="${RB}" fill="${st[i] === '-' ? 'var(--track)' : col(i)}"/>`; i = j }
    if (!M) s += `<g class="band"><rect x="0" y="${PB}" width="${W}" height="${RB + 20}" fill="transparent"/><text x="${X1 + 14}" y="${ry + 10}">200일선</text></g>`;
    // 하루만 유난히 튄 거래량이 나머지를 다 눌러 버리지 않게, 큰 날들의 세 배에서 자른다
    const vm = Math.min(Math.max(...v), 3 * [...v].sort((p, q) => p - q)[Math.floor(N * .95)]) || 1, vb = LB; v.forEach((q, i) => { const z = Math.min(1, q / vm) * VH; s += `<rect x="${(X(i) - w * .34).toFixed(1)}" y="${(vb - z).toFixed(1)}" width="${Math.max(.8, w * .68).toFixed(1)}" height="${z.toFixed(1)}" fill="var(--soft)" opacity=".55"/>` });
    s += `<text x="${X1 + 14}" y="${vb - VH / 2 + 4}">거래량</text>`;
    if (ind.has('w')) s += line(I.k ? I.w.map((q, i) => q && q * I.k[i]) : I.w, tone('w'), 1.4, '', q => vb - Math.min(1, q / vm) * VH);
    P.forEach((k, j) => { s += low(k, LB + j * PH, PH, I, N, X, X1, line, W) });
    // 오른쪽 이름표. 겹치면 아래위로 벌린다
    const z = N - 1, on = (k, v, w) => ind.has(k) && v ? [[v, w + short(v), tone(k), '']] : [];
    // 자리가 모자라면 뒤의 것부터 뺀다. 뺀 값도 위의 글에는 있다
    const tg = [[o.px, usd(o.px), 'var(--ink)', 'tag'], ...(M ? M.lines.filter(q => q[0] >= lo && q[0] <= hi).map(q => [q[0], q[1] + ' ' + short(q[0]), q[2], 'tag']) : []), ...Z.map(q => [q.v, `${RAIL[q.k][0]} ${short(q.v)} (${q.n}번)`, RAIL[q.k][1], 'tag']), ...on('b', B[z], '200일선 '), ...on('a', A[z], '50일선 '), ...on('m', I.m[z], '20일선 '), ...on('e', I.e[z], '150일선 '), ...on('u', I.u[z], '밴드 위 '), ...on('u', I.u[z] && 2 * I.m[z] - I.u[z], '밴드 아래 '), ...EX.map(x => [x[1], x[0] + short(x[1]), tone('y'), ''])].filter(x => x[0]).slice(0, Math.max(3, Math.floor((PB - PT) / 17))).map(x => ({ y: Y(x[0]), at: Y(x[0]), s: x[1], c: x[2], k: x[3] })).sort((a, b) => a.y - b.y);
    const gap = 17; for (let r = 0; r < 60; r++) for (let j = 1; j < tg.length; j++) { const e = gap - (tg[j].y - tg[j - 1].y); if (e > .1) { tg[j].y += e / 2; tg[j - 1].y -= e / 2 } }
    tg.forEach((q, j) => { q.y = Math.max(q.y, j ? tg[j - 1].y + gap : PT + 6) }); for (let j = tg.length - 1; j >= 0; j--) tg[j].y = Math.min(tg[j].y, j < tg.length - 1 ? tg[j + 1].y - gap : PB - 2);
    // 이름표가 제 값에서 밀려나면 가는 선으로 잇는다
    tg.forEach(q => { s += `<path d="M${q.k ? X(N - 1).toFixed(1) : X1} ${q.at.toFixed(1)}L${X1 + 11} ${q.y.toFixed(1)}" stroke="${q.c}" opacity=".6"/><text class="${q.k}" x="${X1 + 14}" y="${(q.y + 4).toFixed(1)}" style="fill:${q.c}">${q.s}</text>` });
    s += `<g id="cur"></g>`;
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.n)} ${span} 주가">${s}</svg>`;
    Object.assign(G, { w, X, Y, PT, X1 });
  }
  // 「지금 사?」의 같은 자리들. 초록 점은 산 날, 굵은 띠는 판 날까지, 숫자는 그 결과(빨강은 번 때, 파랑은 잃은 때)
  function marks(M, { X, Y, N, X1, PT, PB, c, t, mi }) {
    let s = '', T = '', done = [];
    // 글자가 주가 선과 점을 가리지 않게, 가까운 빈자리를 찾는다
    const wall = c.flatMap((p, i) => candle ? [[X(i), Y(cur[SPAN[span][0]].h.at(i - N)), 1], [X(i), Y(cur[SPAN[span][0]].l.at(i - N)), 1]] : [[X(i), Y(p), 1]]); M.cases.forEach(z => { if (z.d >= t[0]) { const a = mi(z.d); if (a >= 0) wall.push([X(a), Y(c[a]), 4]) } });
    const say = (x, y, w, txt, k, end, big) => { const l = end ? x - w : x, hit = v => done.some(q => Math.abs(q[0] - l) < Math.max(q[2], w) && Math.abs(q[1] - v) < 17), on = v => wall.reduce((n, q) => n + (q[0] > l - 4 && q[0] < l + w + 2 && q[1] > v - 15 && q[1] < v + 5 ? q[2] : 0), 0); const y0 = Math.max(PT + 12, Math.min(PB - 4, y)); let z = null, best = 1e9; for (let i = 0; i <= 80; i += 4) for (const v of [y0 - i, y0 + i]) { if (v < PT + 12 || v > PB - 4 || hit(v)) continue; const e = on(v) * 12 + i; if (e < best) { best = e; z = v } } if (z == null) return; done.push([l, z, w]); T += `<text x="${x.toFixed(1)}" y="${z.toFixed(1)}"${end ? ' text-anchor="end"' : ''} style="font-size:${big ? 14 : 13}px;font-weight:700;paint-order:stroke;stroke:#fff;stroke-width:${candle ? 3 : 5}px;fill:${k}">${txt}</text>` };
    for (const q of M.lines) if (Math.abs(q[0] / c[N - 1] - 1) < .3) s += `<path d="M0 ${Y(q[0]).toFixed(1)}H${X1}" stroke="${q[2]}" stroke-width="1.6" stroke-dasharray="6 4"/>`;
    const L = M.cases.filter(z => z.d >= t[0] && (!M.quiet || z.d === M.focus)), F = L.find(z => z.d === M.focus), five = span === '5년';
    if (M.now) { const i = Math.max(0, t.findLastIndex(d => d <= (M.date || t[N - 1]))); if (M.now[0]) say(X(i) + 12, Y(c[i]) + 30, 62, M.now[0], 'var(--buy)', 1, 1); s += `<circle cx="${X(i).toFixed(1)}" cy="${Y(c[i]).toFixed(1)}" r="11" fill="none" stroke="${M.now[2] || 'var(--buy)'}" stroke-width="3"/>` }
    if (M.own && M.own >= t[0]) { const a = mi(M.own); s += `<circle cx="${X(a)}" cy="${Y(c[a])}" r="8" fill="var(--buy)" stroke="#fff" stroke-width="2"/>`; say(X(a) - 11, Y(c[a]) + 22, 48, '이번', 'var(--buy)', X(a) > 60, 1) }
    for (const z of [...L].sort((p, q) => (q === F) - (p === F))) {
      const a = mi(z.d), b = mi(z.e), on = z === F, k = `var(--${z.r > 0 ? 'up' : 'dn'})`; if (a < 0 || b < 0) continue;
      s += `<path d="M${X(a)} ${Y(c[a])}L${X(b)} ${Y(c[b])}" stroke="${k}" stroke-width="${on ? 9 : five ? 5 : 7}" opacity="${on ? .5 : F ? .1 : .22}" stroke-linecap="round"/><circle cx="${X(a)}" cy="${Y(c[a])}" r="${on ? 7 : five ? 3.5 : 5}" fill="${five && !on ? k : 'var(--buy)'}" stroke="#fff" stroke-width="${five ? 1 : 2}"/>`;
      if (on) s += `<path d="M${X(a)} ${PT + 18}V${PB}" stroke="${k}" stroke-dasharray="3 3"/>`;
      if (on) say(X(a), PT + 12, 230, `${z.d.slice(0, 4)}년 ${day(z.d)}에 샀다면 ${z.n}일 만에 ${sg(z.r * 100)}`, k, X(a) > X1 / 2, 1);
      else if (!five && !F) { const end = X(b) > X1 - 60; say(X(b) + (end ? -5 : 6), Y(c[b]) + (z.r > 0 ? -13 : 22), 48, sg(z.r * 100), k, end) }
    }
    return s + T;
  }
  // 아래 칸 하나. 이름과 지금 값은 오른쪽, 기준이 되는 값은 가는 선
  function low(k, y0, h, I, N, X, X1, line, W) {
    const T = y0 + 12, B = y0 + h - 4, z = N - 1, v = I[k][z], tx = (y, t, b) => `<text class="${b ? 'tag' : ''}" x="${X1 + 14}" y="${y.toFixed(1)}"${b ? ' style="fill:var(--ink)"' : ''}>${t}</text>`;
    const other = {q:['g'], stoch:['slow'], srsi:['signal'], adx:['plus','minus']}[k] || [];
    const rules = {r:[30,70], q:[0], stoch:[20,80], srsi:[20,80], adx:[25], mfi:[20,80], cci:[-100,100], wr:[-80,-20], cmf:[0]}[k] || [];
    const label = {x:'견준 세기', srsi:'Stoch RSI', stoch:'%K · %D', wr:'%R', adx:'ADX'}[k] || catalog.get(k)[1];
    const data = [k,...other].flatMap(key => I[key] || []).filter(x => x != null);
    let s = `<path d="M0 ${y0 + 5}H${W}" stroke="var(--line)"/>` + tx(y0 + 23, label, 1);
    if (!data.length) return s + tx(y0 + 41, '자료 부족');
    const bounds = ['r','stoch','srsi','mfi'].includes(k) ? [0,100] : k === 'wr' ? [-100,0] : ['adx','n'].includes(k) ? [0] : [];
    if (k === 'q') I.q.forEach((p,i) => { if (I.g[i] != null) data.push(p-I.g[i]) });
    const lo = Math.min(...data, ...rules, ...bounds), hi = Math.max(...data, ...rules, ...bounds);
    const Y = p => B - (p - lo) / (hi - lo || 1) * (B - T);
    for (const p of rules) s += `<path d="M0 ${Y(p)}H${X1}" stroke="var(--line)" stroke-dasharray="3 3"/>`;
    if (k === 'q') I.q.forEach((p,i) => {
      if (I.g[i] == null) return;
      const a = Y(p-I.g[i]), b = Y(0);
      s += `<rect x="${X(i) - X(0) * .68}" y="${Math.min(a,b)}" width="${Math.max(.8,X(0)*1.36)}" height="${Math.abs(a-b)}" fill="var(--soft)" opacity=".45"/>`;
    });
    other.forEach((key,i) => { if (I[key]) s += line(I[key], k === 'adx' ? (i ? 'var(--s3)' : 'var(--s0)') : SIGNAL, k === 'adx' ? 1.4 : 1.8, k === 'adx' && !i ? '4 3' : '', Y) });
    s += line(I[k], 'var(--ink)', k === 'q' ? 2.6 : 2, '', Y);
    // 봐야 할 선은 진한 남색, 견줄 신호선은 주황. 이름과 값을 제 색으로 적는다
    const pair = {q:['MACD','시그널'], stoch:['%K','%D'], srsi:['%K','%D']}[k], g = pair && I[other[0]]?.[z];
    if (pair && v != null) { const f = x => x.toLocaleString('ko-KR', {maximumFractionDigits:k === 'q' ? 2 : 1}); return s + `<text class="tag" x="${X1 + 14}" y="${y0 + 41}" style="fill:var(--ink)">${k === 'q' ? '' : pair[0] + ' '}${f(v)}</text>${g == null ? '' : `<text class="tag" x="${X1 + 14}" y="${y0 + 58}" style="fill:${SIGNAL}">${pair[1]} ${f(g)}</text>`}` }
    return s + tx(y0 + 41, v == null ? '자료 부족' : v.toLocaleString('ko-KR', {notation:'compact',maximumFractionDigits:k === 'cmf' ? 3 : 2}) + (k === 'n' ? '%' : ''));
  }
  const SIGNAL = '#B45309';
  const short = v => v == null ? '' : v >= 1000 ? Math.round(v).toLocaleString('en-US') : v.toFixed(v >= 100 ? 0 : 1);

  function read() {
    const e = $('.read'); if (!e || !G) return;
    const g = $('#cur'); notes();
    if (at == null) { e.innerHTML = host?.m ? span === '5년' ? '점은 지난 같은 자리. <b class="ok">빨강은 번 때</b>, <b class="no">파랑은 잃은 때</b>' : host.m.tip || '초록 점은 지난 같은 자리, 숫자는 그 뒤 결과' : '그림을 누르면 그날의 값이 나옵니다'; if (g) g.innerHTML = ''; return }
    const i = at; e.innerHTML = `${D(G.t[i]).y}년 ${day(G.t[i])} <b>${usd(G.c[i])}</b>`;
    g.innerHTML = `<path d="M${G.X(i).toFixed(1)} ${G.PT}V${G.H - 20}" stroke="var(--ink)" opacity=".5"/><circle cx="${G.X(i).toFixed(1)}" cy="${G.Y(G.c[i]).toFixed(1)}" r="4.5" fill="var(--bg)" stroke="var(--ink)" stroke-width="2"/>`;
  }

  document.addEventListener('keydown', e => {
    if (e.target.getAttribute?.('role') !== 'tab' || !e.target.closest('#help')) return;
    const n = tabs.length;
    const next = {ArrowLeft:(activeTab + n - 1) % n, ArrowRight:(activeTab + 1) % n, Home:0, End:n - 1}[e.key];
    if (next == null) return;
    e.preventDefault();
    selectTab(next);
  });
  document.addEventListener('click', e => {
    if (e.target.closest('.band')) return how();
    const b = e.target.closest('button'); if (!b) return;
    if (b.id === 'how') return how();
    if (b.dataset.now) { const d = $('#help'); d.className = ''; d.innerHTML = NOW.more(b.dataset.now); d.showModal(); d.scrollTop = 0; return }
    if (b.dataset.sum) { NOW.sum = +b.dataset.sum; return page() }
    if (b.id === 'cond') return cond();
    if (b.id === 'earn') return earn();
    if (b.id === 'wide') { host.wide = !host.wide; return page() }
    if (b.id === 'ind') return pick();
    if (b.id === 'more-notes') return expandNotes(b.getAttribute('aria-expanded') !== 'true');
    if (b.dataset.tab != null) return selectTab(+b.dataset.tab);
    if (b.dataset.guide && showing()) { nowOn = false; page() }
    if (b.dataset.guide) return guide(b.dataset.guide, b.closest('.opt'));
    if (b.dataset.back) return pick(b.dataset.back);
    if (b.dataset.r) return tap(b.dataset.r);
    if (b.dataset.i) return flip(b.dataset.i);
    if (b.id === 'shut') return $('#help').close();
    if (b.id === 'open') return choose()
    if (b.dataset.k) { const k = b.dataset.k; flt = flt === k ? null : k; word = $('#q').value = ''; side(); $('#list').scrollTop = 0 }
    else if (b.dataset.t) { if (location.hash.slice(1) === b.dataset.t) choose(false); else location.hash = b.dataset.t }
    else if (b.closest('#span')) { const was = showing(); nowOn = b.id === 'year'; at = null; if (!nowOn) span = b.textContent; if (was || nowOn) page(); else { seg(b); draw(); read() } }
    else if (b.closest('#kind')) { candle = b.textContent === '봉'; seg(b); draw(); read() }
  });
  const seg = b => [...b.parentNode.children].forEach(x => x.setAttribute('aria-pressed', x === b));
  const move = e => { const c = e.target.closest && e.target.closest('#chart'); if (showing()) { const q = c?.getBoundingClientRect(), ch = c ? NOW.pick(e.clientX - q.left, e.clientY - q.top) : e.pointerType === 'mouse' && NOW.clear(); if (ch) { NOW.draw($('#chart')); $('.read').innerHTML = NOW.read() } return } if (!c || !G) { if (e.type === 'pointermove' && e.pointerType === 'mouse' && at != null) { at = null; read() } return } const x = e.clientX - c.getBoundingClientRect().left; at = Math.max(0, Math.min(G.N - 1, Math.floor(x / G.w))); read() };
  document.addEventListener('pointermove', move); document.addEventListener('pointerdown', move);
  $('#q').addEventListener('input', e => { word = e.target.value; side(); $('#list').scrollTop = 0 });
  $('#q').addEventListener('keydown', e => { if (e.key === 'Enter') { const b = $('#list button'); if (b) b.click() } });
  $('#help').addEventListener('close', e => { e.target.className = '' });
  addEventListener('hashchange', () => { if (!host && !document.body.classList.contains('planned')) go() });
  // 계획 화면(plan.js)이 제 칸에 차트를 끼운다. m: 지난 자리와 살 값, 팔 값
  const code = t => IX.aliases?.[t] || t;
  window.TECH = {
    mount(el, t, m) { host = { el, t, m, wide: host?.wide }; if (IX) show(code(t)) },
    warm(t) { return IX ? load(code(t)).catch(() => {}) : Promise.resolve() },
    focus(d) { if (!host?.m || !cur) return; const m = host.m; m.focus = m.focus === d ? null : d; if (m.focus) nowOn = false; if (m.focus) span = d >= cur.d.t[Math.max(0, cur.d.t.length - 252)] ? '1년' : '5년'; page() },
    off() { const was = host; host = null; if (was) was.el.innerHTML = ''; if (IX && (was || !cur)) go() }
  };
  let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (cur && showing()) { if ($('#chart')) NOW.draw($('#chart')) } else if (cur) { draw(); if (G) read() } }, 80) });
  function go() { let t = ''; try { t = decodeURIComponent(location.hash.slice(1)).toUpperCase() } catch { } t = IX.aliases?.[t] || t; if (!rows.some(r => r.t === t)) { t = keep('last'); t = IX.aliases?.[t] || t; if (!rows.some(r => r.t === t)) t = rows.some(r => r.t === 'NVDA') ? 'NVDA' : rows[0].t } show(t) }
  fetch('data/index.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json() }).then(d => {
    IX = d; rows = d.rows.map(r => { const o = Object.fromEntries(d.cols.map((c, i) => [c, r[i]])); o.idx = +(o.t === 'SPY' || o.t === 'QQQ'); o.alias = Object.entries(d.aliases || {}).filter(([,to]) => to === o.t).map(([from]) => (from + ' ' + (d.rows.find(r => r[0] === from)?.[1] || '')).toLowerCase()).join(' '); return o }).filter(o => !d.aliases?.[o.t]);
    $('#asof').textContent = `미국 ${day(d.asof)} 종가`; side(); if (host) show(code(host.t)); else if (!document.body.classList.contains('planned')) go();
    // 기업 TOP100에 쌓인 기록이 있는 회사만 잇는다. 아직 없으면 조용히 넘어간다
    fetch('/core/data/gap.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).then(x => { week = x?.week; if (cur && week) page() }).catch(() => {});
    fetch('/top100/c/list.json').then(r => r.json()).then(x => { more = new Set((Array.isArray(x) ? x : x.list || x.companies || []).map(v => v.t || v)); if (cur && more.has(cur.t)) page() }).catch(() => {});
  }).catch(() => { $('#main').innerHTML = '<p class="load">자료를 받지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });
})();
