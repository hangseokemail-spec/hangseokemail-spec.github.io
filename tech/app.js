/* 기술적 분석 화면. 셈은 engine.py가 끝냈고 여기서는 그리기만 한다. */
(() => {
  const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const D = d => { const [y, m, a] = d.split('-').map(Number); return { y, m, a } }, day = d => `${D(d).m}월 ${D(d).a}일`;
  const usd = v => v == null ? '' : '$' + v.toLocaleString('en-US', v >= 10000 ? { maximumFractionDigits: 0 } : { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '%', cl = v => v > 0 ? 'up' : v < 0 ? 'down' : '', ar = v => (v > 0 ? '▲ ' : v < 0 ? '▼ ' : '') + sg(v);
  const SPAN = { '3개월': ['d', 63], '1년': ['d', 252], '5년': ['w', 260] };
  let IX, rows, cur, span = '1년', candle = false, flt = null, word = '', at = null, seq = 0, more = new Set();
  const keep = (k, v) => { try { if (v === undefined) return localStorage.getItem('tech.' + k); localStorage.setItem('tech.' + k, v) } catch { return null } };

  const ribbon = s => { let o = '', i = 0; while (i < s.length) { let j = i; while (s[j] === s[i]) j++; if (s[i] !== '-') o += `<rect x="${i}" width="${j - i + .05}" height="8" fill="var(--s${s[i]})"/>`; i = j } return `<svg class="rib" viewBox="${s.length - 42} 0 42 8" preserveAspectRatio="none" aria-hidden="true">${o}</svg>` };
  // 보조지표. [열쇠, 이름, 고르는 창의 설명, 색]. low는 차트 아래 따로 쓰는 칸이라 한 번에 둘까지
  const IND = [['m', '20일선', '최근 20일 종가의 평균', '#8a5f10'], ['a', '50일선', '최근 50일 종가의 평균', 'var(--mute)'], ['e', '150일선', '최근 150일 종가의 평균', '#1f5c4a'], ['b', '200일선', '최근 200일 종가의 평균', 'var(--ink)'], ['u', '볼린저밴드', '최근 20일에 주로 움직인 폭', '#6f6755'], ['y', '1년 최고와 최저', '최근 1년 종가 기준', 'var(--ink-2)'], ['w', '거래량 평균', '최근 50일 하루 평균 거래량', 'var(--ink-2)']];
  const LOW = [['r', 'RSI', '오른 힘과 내린 힘의 비교, 50이면 같음'], ['q', 'MACD', '12일 평균과 26일 평균의 차이'], ['x', 'S&P 500과 견준 세기', '오를수록 강함'], ['n', 'ATR', '최근 14일 하루 움직인 폭']];
  let ind = new Set((keep('ind') ?? 'a,b').split(',').filter(k => [...IND, ...LOW].some(x => x[0] === k)));
  const lows = () => [...ind].filter(k => LOW.some(x => x[0] === k) && (k !== 'x' || !cur || cur.t !== 'SPY'));
  const ORD = [0, 1, 2, 5, 4, 3], LIST = { 'BRK-A': '버크셔' };  // 보이는 차례, 목록에서만 쓰는 짧은 이름
  const choose = on => { document.body.classList.toggle('choose', on); $('#open').textContent = document.body.classList.contains('choose') ? '닫기' : '회사 고르기' };
  const name = k => k == null ? '자리 정하기 전' : IX.states[k];

  function side() {
    const n = IX.states.map((_, k) => rows.filter(r => r.st === k && !r.idx).length), top = Math.max(...n);
    $('#dh').textContent = `회사 ${n.reduce((p, q) => p + q, 0)}곳은 지금 어디에 있나`;
    $('#dist').className = flt == null ? '' : 'pick';
    $('#dist').innerHTML = ORD.map(k => `<button type="button" data-k="${k}" aria-pressed="${flt === k}" style="--c:var(--s${k})"><span>${IX.states[k]}</span><i style="width:${Math.max(2, n[k] / top * 100)}%"></i><b>${n[k]}곳</b></button>`).join('');
    const w = word.trim().toLowerCase(), hit = rows.filter(r => w ? r.t.toLowerCase().startsWith(w) || r.n.toLowerCase().includes(w) : flt == null || r.st === flt);
    // 지수 둘은 늘 맨 위, 나머지는 자리가 바뀐 지 얼마 안 된 회사부터
    hit.sort((a, b) => b.idx - a.idx || (a.st == null) - (b.st == null) || a.days - b.days || a.n.localeCompare(b.n, 'ko'));
    $('#list').innerHTML = hit.map(r => `<li><button type="button" data-t="${esc(r.t)}" aria-current="${cur && cur.t === r.t}"><span class="n">${esc(LIST[r.t] || r.n)}${r.n === r.t ? '' : `<small>${esc(r.t)}</small>`}</span><span class="p">${usd(r.px)} <span class="${cl(r.chg)}">${sg(r.chg)}</span></span><span class="s" style="color:var(--t${r.st})">${name(r.st)}${r.st == null ? '' : ` ${r.days}일째`}</span>${ribbon(r.rib)}</button></li>`).join('') || '<li class="none">명단에 없는 회사입니다. 실적 레이더와 기업 TOP100에 있는 회사를 찾을 수 있습니다.</li>';
  }

  async function show(t) {
    const me = ++seq;
    let o;
    try { const r = await fetch(`data/t/${encodeURIComponent(t)}.json?v=${encodeURIComponent(IX.made)}`); if (!r.ok) throw 0; o = await r.json() }
    catch { if (me === seq) $('#main').innerHTML = '<p class="load">이 회사의 자료를 받지 못했습니다. 잠시 뒤 다시 눌러 주세요.</p>'; return }
    if (me !== seq) return;
    cur = o; at = null; keep('last', t); choose(false);
    document.title = o.n + ' 기술적 분석';
    page(); side();
    const on = $('#list [aria-current=true]'); if (on && on.offsetParent) { const L = $('#list'), y = on.offsetTop - L.offsetTop; if (y < L.scrollTop || y + on.offsetHeight > L.scrollTop + L.clientHeight) { const b = on.parentNode.previousElementSibling; L.scrollTop = b ? b.offsetTop - L.offsetTop : 0 } }
  }

  // 자리가 바뀌는 가격 한 줄. 한쪽뿐이면 까닭을 붙인다
  const goal = (x, w) => `${usd(x.p)}${w} <i style="color:var(--t${x.to})">${IX.states[x.to]}</i>(${sg(x.pct)})`;
  const turn = o => { const { up, down } = o.turn; return up || down ? `<p class="turn">종가가 ${[up && goal(up, '를 넘으면'), down && goal(down, ' 밑이면')].filter(Boolean).join(', ')}</p>` : '' };
  const WHY = { 0: '이미 두 선 위라 더 올라도 이름은 그대로입니다.', 2: '더 내려도 200일선이 오르는 동안은 이름이 그대로입니다.', 3: '이미 두 선 아래라 더 내려도 이름은 그대로입니다.', 5: '더 올라도 200일선이 내리는 동안은 이름이 그대로입니다.' };
  const why = o => o.st != null && !(o.turn.up && o.turn.down) && WHY[o.st] ? ' ' + WHY[o.st] : '';

  const fig = s => `<svg viewBox="0 0 200 48" preserveAspectRatio="none" aria-hidden="true">${s}</svg>`;
  function tiles(o) {
    const idx = o.t === 'SPY' || o.t === 'QQQ', T = [], put = (h, big, p, f, id) => T.push(`<${id ? `button type="button" id="${id}"` : 'section'} class="tile"><div><h2>${h}</h2><div class="big">${big}</div><p>${p}</p></div>${f}</${id ? 'button' : 'section'}>`);
    if (idx) {
      const all = rows.filter(r => !r.idx && r.st != null), on = all.filter(r => [0, 1, 5].includes(r.st)).length;
      put('200일선 위에 있는 회사', `${all.length}곳 중 ${on}곳`, '이 앱의 회사 목록에서 센 수', fig(`<rect y="14" width="200" height="20" fill="var(--track)"/><rect y="14" width="${on / all.length * 200}" height="20" fill="var(--ink)"/>`));
    } else {
      const L = o.rel.line, lo = Math.min(...L, 100), hi = Math.max(...L, 100), y = v => 44 - (v - lo) / (hi - lo || 1) * 40, e = L.length - 1, r = o.rel.r3;
      put('S&amp;P 500과 견준 석 달', r == null ? '자료가 짧음' : `<span class="${cl(r)}">${sg(r)}</span><small>${r > 0 ? '더 올랐음' : r < 0 ? '뒤처짐' : '같음'}</small>`, o.rel.rank ? `1년 상승률은 ${o.rel.rank[1]}곳 가운데 ${o.rel.rank[0]}번째` : '점선은 S&amp;P 500', fig(`<path d="M0 ${y(100)}H200" stroke="var(--line)" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/><path d="M${L.map((v, i) => (i / e * 200).toFixed(1) + ' ' + y(v).toFixed(1)).join('L')}" fill="none" stroke="var(--ink)" stroke-width="2" vector-effect="non-scaling-stroke"/>`));
    }
    if (!idx && o.tt) { const n = o.tt.filter(x => x[1]).length, no = o.tt.filter(x => x[1] === false).map(x => x[0]); put('오름세 조건, 검은 점이 맞는 것', `8개 가운데 ${n}개<small class="go">조건 보기</small>`, no.length ? `안 맞는 조건: ${esc(no[0])}${no.length > 1 ? `. 그 밖에 ${no.length - 1}가지` : ''}` : '모두 맞습니다', `<span class="dots" aria-hidden="true">${o.tt.map(x => `<i class="${x[1] ? 'y' : ''}"></i>`).join('')}</span>`, 'cond') }
    else put('1년 가운데 지금 자리', `최고가보다 ${sg(o.hip)}`, `최저 ${usd(o.lo)}, 최고 ${usd(o.hi)}`, fig(`<path d="M0 24H200" stroke="var(--line)" stroke-width="4" vector-effect="non-scaling-stroke"/><rect x="${(o.px - o.lo) / (o.hi - o.lo || 1) * 196}" y="10" width="4" height="28" fill="var(--ink)"/>`));
    return T.join('');
  }

  function page() {
    const o = cur;
    $('#main').innerHTML = `<div class="top"><div><div class="who">${esc(o.n)}${o.n === o.t ? '' : `<small>${esc(o.t)}</small>`}</div><h2 class="now" style="color:var(--t${o.st})">${name(o.st)}${o.st == null ? '' : `<em>이 자리에 온 지 ${o.days}거래일${o.prev == null ? '' : `, 그 앞은 ${name(o.prev)}`}</em>`}</h2></div><div class="px"><b>${usd(o.px)}</b><span class="${cl(o.chg)}">${ar(o.chg)}</span></div></div>
${turn(o)}<p class="say">${esc(o.say + why(o))}</p>
<div class="bar"><div class="seg" id="span">${Object.keys(SPAN).map(k => `<button type="button" aria-pressed="${k === span}">${k}</button>`).join('')}</div><div class="seg" id="kind"><button type="button" aria-pressed="${!candle}">선</button><button type="button" aria-pressed="${candle}">봉</button></div><button type="button" id="ind">보조지표</button><div class="read" aria-live="off"></div></div>
<ul id="notes"></ul><div id="chart"></div><div class="tiles">${tiles(o)}</div>
<div class="foot">${o.rel && o.t !== 'QQQ' ? `<a href="/radar/#${esc(o.t)}">이번 실적 보기</a>` : ''}${more.has(o.t) ? `<a href="/top100/c/${esc(o.t)}.html">쌓인 기록 보기</a>` : ''}<button type="button" id="how">자리 이름의 뜻</button><p>미국 ${day(o.asof)} 종가 기준이며 예측이 아닙니다.</p></div>`;
    draw(); read(); watch.disconnect(); watch.observe($('#chart'));
  }
  const watch = new ResizeObserver(() => { const b = $('#chart'); if (G && b && (b.clientWidth !== G.W || b.clientHeight !== G.H)) { draw(); read() } });

  const MEAN = ['200일선이 오르고 주가가 두 선 위', '200일선이 오르고 주가가 두 선 사이로 내려옴', '200일선은 오르지만 주가가 그 아래', '200일선이 내리고 주가가 두 선 아래', '200일선이 내리지만 주가가 50일선 위', '200일선이 내리지만 주가가 그 위'];
  function how() {
    const d = $('#help');
    d.innerHTML = `<h2>자리 이름의 뜻</h2><p>200일선이 오르는지, 주가가 200일선 위인지, 50일선 위인지만 보고 정합니다. 선은 그 기간 종가의 평균입니다. 선을 1% 넘게 벗어나야 자리가 바뀐 것으로 봅니다.</p><table>${ORD.map(k => `<tr><th style="color:var(--t${k})"><i style="background:var(--s${k})"></i>${IX.states[k]}</th><td>${MEAN[k]}</td></tr>`).join('')}</table><p>미국 장이 끝나면 하루 한 번 새로 셈합니다.</p><button type="button" id="shut">닫기</button>`;
    d.showModal();
  }

  function cond() {
    const d = $('#help');
    d.innerHTML = `<h2>${esc(cur.n)}의 오름세 조건</h2><p>마크 미너비니의 여덟 조건입니다.</p><p>자리 이름과는 따로 셉니다.</p><table>${cur.tt.map(x => `<tr><td>${esc(x[0])}</td><th class="${x[1] ? '' : 'no'}">${x[1] == null ? '자료가 짧음' : x[1] ? '맞음' : '안 맞음'}</th></tr>`).join('')}</table><button type="button" id="shut">닫기</button>`;
    d.showModal();
  }

  function pick() {
    const d = $('#help'), row = ([k, n, t, c]) => `<button type="button" class="opt" data-i="${k}" aria-pressed="${ind.has(k)}"><i${c ? ` style="--c:${c}"` : ''}></i><b>${n.replace('&', '&amp;')}</b><span>${t.replace('&', '&amp;')}</span></button>`;
    d.innerHTML = `<h2>보조지표</h2><h3>주가와 거래량 위에 겹쳐 보기</h3>${IND.map(row).join('')}<h3>아래 칸에 따로 보기, 둘까지</h3><p>셋째를 켜면 먼저 켠 것이 꺼집니다.</p>${LOW.filter(x => x[0] !== 'x' || cur.t !== 'SPY').map(row).join('')}<button type="button" id="shut">닫기</button>`;
    d.className = 'pick'; if (!d.open) d.showModal();
  }
  function flip(k) {
    if (ind.has(k)) ind.delete(k); else { ind.add(k); const L = lows(); if (L.length > 2 && LOW.some(x => x[0] === k)) ind.delete(L[0]) }
    keep('ind', [...ind].join(',')); document.querySelectorAll('.opt').forEach(b => b.setAttribute('aria-pressed', ind.has(b.dataset.i))); draw(); read();
  }

  // 켠 지표마다 값과 뜻 한 줄. 그날의 값이며 앞날을 말하지 않는다
  function note(k, i) {
    const I = G.I, p = G.c[i], now = at == null, v = k === 'u' || k === 'm' ? I.m[i] : k === 'y' ? cur.hi : k === 'a' ? G.A[i] : k === 'b' ? G.B[i] : I[k][i], N = [...IND, ...LOW].find(x => x[0] === k)[1].replace('&', '&amp;');
    const e = (a, b) => now ? a : b, is = e('있습니다', '있었습니다'), week = span === '5년', off = q => `주가가 그보다 ${Math.abs((p / q - 1) * 100).toFixed(1)}% ${p >= q ? '위' : '아래'}에 ${is}`;
    if (v == null) return [N, '상장한 지 얼마 안 돼 값이 없습니다'];
    if ('maeb'.includes(k)) return [`${N} ${usd(v)}`, off(v)];
    if (k === 'u') { const h = I.u[i], l = 2 * v - h; return [`${N} ${usd(l)}~${usd(h)}`, p > h ? `주가가 폭을 위로 벗어나 ${is}` : p < l ? `주가가 폭을 아래로 벗어나 ${is}` : `주가가 폭 안에 ${is}`] }
    if (k === 'y') return [N, `최고 ${usd(cur.hi)}, 최저 ${usd(cur.lo)}`];
    if (k === 'w') return [N, `${week ? e('마지막 주', '그 주') : e('마지막 날', '그날')} 거래량은 평균의 ${(G.v[i] / v / (week ? I.k[i] : 1)).toFixed(1)}배입니다`];
    if (k === 'r') return [`RSI ${v.toFixed(0)}`, Math.abs(v - 50) < 2 ? `최근 14일에 오른 힘과 내린 힘이 ${e('비슷합니다', '비슷했습니다')}` : v > 50 ? `최근 14일에 오른 힘이 내린 힘보다 ${v >= 70 ? '훨씬 ' : ''}${e('셉니다', '셌습니다')}` : `최근 14일에 내린 힘이 오른 힘보다 ${v <= 30 ? '훨씬 ' : ''}${e('셉니다', '셌습니다')}`];
    if (k === 'q') return [`MACD ${v < 0 ? '−' : ''}${Math.abs(v).toFixed(2)}`, `12일 평균이 26일 평균보다 ${v >= 0 ? '높고' : '낮고'}${I.g[i] == null ? e(' 있습니다', ' 있었습니다') : `, 9일 평균인 점선 ${v >= I.g[i] ? '위' : '아래'}에 ${is}`}`];
    if (k === 'x') { const b = Math.max(0, i - (week ? 13 : 63)), r = (v / I.x[b] - 1) * 100; return [N, i === b ? '이 그림의 첫날입니다' : `${i - b === (week ? 13 : 63) ? (week ? '13주 전' : '석 달 전') : '그림의 첫날'}보다 ${Math.abs(r).toFixed(1)}% ${r >= 0 ? '세졌습니다' : '약해졌습니다'}`] }
    return [`ATR ${v.toFixed(1)}%`, `최근 14일 동안 하루에 ${usd(v / 100 * p)}쯤 ${e('움직입니다', '움직였습니다')}`];
  }
  function notes() {
    const L = [...IND, ...LOW].map(x => x[0]).filter(k => ind.has(k) && !'ab'.includes(k) && (k !== 'x' || cur.t !== 'SPY')), i = at ?? G.N - 1;
    $('#notes').innerHTML = L.map(k => { const [a, b] = note(k, i); return `<li><b>${a}</b> ${b}</li>` }).join('');
  }

  let G = null;
  function draw() {
    const o = cur, box = $('#chart'); if (!box) return;
    const P = lows(); box.style.setProperty('--n', P.length);
    const W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 50) return;
    const [k, n] = SPAN[span], S = o[k], a = Math.max(0, S.t.length - n), N = S.t.length - a, c = S.c.slice(a), h = S.h.slice(a), l = S.l.slice(a), op = S.o.slice(a), v = S.v.slice(a), A = S.a.slice(a), B = S.b.slice(a), st = S.s.slice(a), t = S.t.slice(a), I = Object.fromEntries(Object.entries(S.i).map(([k, x]) => [k, x.slice(a)]));
    G = { o, N, c, t, st, A, B, v, I, W, H }; notes(); if (box.clientHeight !== H) return draw();
    const TN = [['up', '넘으면 '], ['down', '밑이면 ']].filter(([q]) => o.turn[q]).map(([q, w]) => { const x = o.turn[q]; return { p: x.p, c: `var(--t${x.to})`, s: w + (W < 560 ? '' : IX.states[x.to] + ' ') + short(x.p) } });
    const R = Math.max(W < 560 ? 84 : 112, 60 + 7.2 * Math.max(...[o.ma200, o.ma50, o.px].map(x => short(x).length)), ...(W < 560 ? [] : TN.map(x => 24 + 11.5 * x.s.length))), X1 = W - R, PH = P.length ? Math.max(56, Math.min(104, Math.round(H * .165))) : 0, LB = H - 22 - P.length * PH, VH = Math.round((LB + 22) * .13), RB = 12, PB = LB - VH - RB - 18, PT = 10;
    const all = [...(candle ? h : c), ...(candle ? l : c), ...(ind.has('a') ? A : []), ...(ind.has('b') ? B : []), ...(ind.has('m') ? I.m : []), ...(ind.has('e') ? I.e : []), ...(ind.has('u') ? I.u.flatMap((x, i) => x == null ? [] : [x, 2 * I.m[i] - x]) : [])].filter(x => x);
    let lo = Math.min(...all), hi = Math.max(...all);
    TN.forEach(x => { lo = Math.min(lo, x.p); hi = Math.max(hi, x.p) });
    // 1년 최고와 최저는 그림을 너무 누르지 않을 때만 선으로 넣는다. 값은 글로 늘 보인다
    const EX = ind.has('y') ? [['1년 최고 ', o.hi], ['1년 최저 ', o.lo]].filter(x => x[1] > lo - (hi - lo) * .25 && x[1] < hi + (hi - lo) * .25) : []; EX.forEach(x => { lo = Math.min(lo, x[1]); hi = Math.max(hi, x[1]) });
    const log = span === '5년' && lo > 0, f = log ? Math.log : x => x, pd = (f(hi) - f(lo)) * .04 || 1, y0 = f(lo) - pd, y1 = f(hi) + pd;
    const Y = p => PT + (y1 - f(p)) / (y1 - y0) * (PB - PT), w = X1 / N, X = i => (i + .5) * w;
    let s = '';
    // 달과 해의 눈금
    let px = -99; t.forEach((d, i) => { if (!i) return; const p = D(t[i - 1]), q = D(d), nw = span === '5년' ? p.y !== q.y : p.m !== q.m; if (nw && X(i) - px > (span === '5년' ? 40 : 52) && X(i) < X1 - 20) { px = X(i); s += `<path d="M${px.toFixed(1)} ${PT}V${H - 20}" stroke="var(--hair)"/><text x="${px.toFixed(1)}" y="${H - 5}">${span === '5년' ? q.y : q.m === 1 ? q.y + '년' : q.m + '월'}</text>` } });
    TN.forEach(x => { s += `<path d="M0 ${Y(x.p).toFixed(1)}H${X1}" stroke="${x.c}"/>` });
    const path = (q, y = Y) => { let on = 0, z = ''; q.forEach((p, i) => { if (p == null) { on = 0; return } z += (on ? 'L' : 'M') + X(i).toFixed(1) + ' ' + y(p).toFixed(1); on = 1 }); return z }, line = (q, c, w = 1.4, d = '', y) => `<path d="${path(q, y)}" fill="none" stroke="${c}" stroke-width="${w}"${d && ` stroke-dasharray="${d}"`}/>`, tone = k => IND.find(x => x[0] === k)[3];
    if (ind.has('u')) { const q = I.u.map((x, i) => x == null ? null : 2 * I.m[i] - x), i = q.findIndex(x => x != null); if (i >= 0) s += `<path d="${path(I.u)}L${q.map((p, j) => [j, p]).slice(i).reverse().map(([j, p]) => X(j).toFixed(1) + ' ' + Y(p).toFixed(1)).join('L')}Z" fill="var(--track)" opacity=".5"/>` + line(I.u, tone('u'), 1) + line(q, tone('u'), 1) }
    EX.forEach(x => { s += `<path d="M0 ${Y(x[1]).toFixed(1)}H${X1}" stroke="${tone('y')}" stroke-dasharray="1 4"/>` });
    if (ind.has('m')) s += line(I.m, tone('m')); if (ind.has('e')) s += line(I.e, tone('e'));
    if (ind.has('b')) s += `<g opacity=".75">${line(B, tone('b'), 1.6)}</g>`; if (ind.has('a')) s += line(A, tone('a'), 1.4, '5 4');
    const col = i => st[i] === '-' ? 'var(--soft)' : `var(--s${st[i]})`;
    if (candle) c.forEach((p, i) => { const u = p >= op[i], q = u ? 'var(--up)' : 'var(--down)', bw = Math.max(1, w * .64); s += `<path d="M${X(i).toFixed(1)} ${Y(h[i]).toFixed(1)}V${Y(l[i]).toFixed(1)}" stroke="${q}"/><rect x="${(X(i) - bw / 2).toFixed(1)}" y="${Y(Math.max(p, op[i])).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1, Math.abs(Y(p) - Y(op[i]))).toFixed(1)}" fill="${q}"/>` });
    else { let i = 0; while (i < N) { let j = i; while (j < N - 1 && st[j + 1] === st[i]) j++; const b = Math.max(0, i - 1); s += `<path d="M${c.slice(b, j + 1).map((p, q) => X(b + q).toFixed(1) + ' ' + Y(p).toFixed(1)).join('L')}" fill="none" stroke="${col(i)}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`; i = j + 1 } s += `<circle cx="${X(N - 1).toFixed(1)}" cy="${Y(c[N - 1]).toFixed(1)}" r="5" fill="${col(N - 1)}"/>` }
    // 자리 띠
    const ry = PB + 8; let i = 0; while (i < N) { let j = i; while (j < N && st[j] === st[i]) j++; s += `<rect x="${(i * w).toFixed(1)}" y="${ry}" width="${((j - i) * w).toFixed(1)}" height="${RB}" fill="${st[i] === '-' ? 'var(--track)' : col(i)}"/>`; i = j }
    s += `<g class="band"><rect x="0" y="${PB}" width="${W}" height="${RB + 20}" fill="transparent"/><text x="${X1 + 14}" y="${ry + 10}">날마다의 자리</text></g>`;
    // 하루만 유난히 튄 거래량이 나머지를 다 눌러 버리지 않게, 큰 날들의 세 배에서 자른다
    const vm = Math.min(Math.max(...v), 3 * [...v].sort((p, q) => p - q)[Math.floor(N * .95)]) || 1, vb = LB; v.forEach((q, i) => { const z = Math.min(1, q / vm) * VH; s += `<rect x="${(X(i) - w * .34).toFixed(1)}" y="${(vb - z).toFixed(1)}" width="${Math.max(.8, w * .68).toFixed(1)}" height="${z.toFixed(1)}" fill="var(--soft)" opacity=".55"/>` });
    s += `<text x="${X1 + 14}" y="${vb - VH / 2 + 4}">거래량</text>`;
    if (ind.has('w')) s += line(I.k ? I.w.map((q, i) => q && q * I.k[i]) : I.w, tone('w'), 1.4, '', q => vb - Math.min(1, q / vm) * VH);
    P.forEach((k, j) => { s += low(k, LB + j * PH, PH, I, N, X, X1, line, W) });
    // 오른쪽 이름표. 겹치면 아래위로 벌린다
    const z = N - 1, on = (k, v, w) => ind.has(k) && v ? [[v, w + short(v), tone(k), '']] : [];
    // 자리가 모자라면 뒤의 것부터 뺀다. 뺀 값도 위의 글에는 있다
    const tg = [[o.px, usd(o.px), `var(--t${o.st ?? 2})`, 'tag'], ...TN.map(x => [x.p, x.s, x.c, '']), ...on('b', B[z], '200일선 '), ...on('a', A[z], '50일선 '), ...on('m', I.m[z], '20일선 '), ...on('e', I.e[z], '150일선 '), ...on('u', I.u[z], '밴드 위 '), ...on('u', I.u[z] && 2 * I.m[z] - I.u[z], '밴드 아래 '), ...EX.map(x => [x[1], x[0] + short(x[1]), tone('y'), ''])].filter(x => x[0]).slice(0, Math.max(3, Math.floor((PB - PT) / 17))).map(x => ({ y: Y(x[0]), at: Y(x[0]), s: x[1], c: x[2], k: x[3] })).sort((a, b) => a.y - b.y);
    const gap = 17; for (let r = 0; r < 60; r++) for (let j = 1; j < tg.length; j++) { const e = gap - (tg[j].y - tg[j - 1].y); if (e > .1) { tg[j].y += e / 2; tg[j - 1].y -= e / 2 } }
    tg.forEach((q, j) => { q.y = Math.max(q.y, j ? tg[j - 1].y + gap : PT + 6) }); for (let j = tg.length - 1; j >= 0; j--) tg[j].y = Math.min(tg[j].y, j < tg.length - 1 ? tg[j + 1].y - gap : PB - 2);
    // 이름표가 제 값에서 밀려나면 가는 선으로 잇는다
    tg.forEach(q => { s += `<path d="M${q.k ? X(N - 1).toFixed(1) : X1} ${q.at.toFixed(1)}L${X1 + 11} ${q.y.toFixed(1)}" stroke="${q.c}" opacity=".6"/><text class="${q.k}" x="${X1 + 14}" y="${(q.y + 4).toFixed(1)}" style="fill:${q.c}">${q.s}</text>` });
    s += `<g id="cur"></g>`;
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.n)} ${span} 주가. ${name(o.st)}">${s}</svg>`;
    Object.assign(G, { w, X, Y, PT, X1 });
  }
  // 아래 칸 하나. 이름과 지금 값은 오른쪽, 기준이 되는 값은 가는 선
  function low(k, y0, h, I, N, X, X1, line, W) {
    const q = I[k].filter(x => x != null), T = y0 + 12, B = y0 + h - 4, z = N - 1, v = I[k][z], tx = (y, t, b) => `<text class="${b ? 'tag' : ''}" x="${X1 + 14}" y="${y.toFixed(1)}"${b ? ' style="fill:var(--ink)"' : ''}>${t}</text>`;
    let s = `<path d="M0 ${y0 + 5}H${W}" stroke="var(--line)"/>`; if (!q.length) return s + tx(y0 + 24, k === 'r' ? 'RSI' : k === 'q' ? 'MACD' : k === 'x' ? '견준 세기' : 'ATR', 1);
    let lo = Math.min(...q), hi = Math.max(...q); if (k === 'r') { lo = Math.min(lo, 25); hi = Math.max(hi, 75) } if (k === 'q') { const g = I.g.filter(x => x != null); lo = Math.min(lo, 0, ...g); hi = Math.max(hi, 0, ...g) } if (k === 'n') lo = 0;
    const Y = p => B - (p - lo) / (hi - lo || 1) * (B - T), rule = p => `<path d="M0 ${Y(p).toFixed(1)}H${X1}" stroke="var(--line)" stroke-dasharray="3 3"/>`;
    if (k === 'r') s += rule(70) + rule(30) + tx(Y(70) < y0 + 26 && h < 70 ? -99 : Math.max(y0 + 40, Y(50) + 4), '점선 70, 30');
    if (k === 'q') { s += `<path d="M0 ${Y(0).toFixed(1)}H${X1}" stroke="var(--line)"/>`; I.q.forEach((p, i) => { if (p == null || I.g[i] == null) return; const a = Y(p - I.g[i]), b = Y(0); s += `<rect x="${(X(i) - X(0) * .68).toFixed(1)}" y="${Math.min(a, b).toFixed(1)}" width="${Math.max(.8, X(0) * 1.36).toFixed(1)}" height="${Math.abs(a - b).toFixed(1)}" fill="var(--soft)" opacity=".45"/>` }); s += line(I.g, '#8a5f10', 1.4, '4 3', Y) }
    s += line(I[k], 'var(--ink)', 1.6, '', Y);
    if (W < 560 && k === 'q') return s + tx(y0 + 24, 'MACD', 1) + tx(y0 + 42, (v < 0 ? '−' : '') + Math.abs(v).toFixed(1));
    return s + tx(y0 + 24, k === 'r' ? 'RSI ' + v.toFixed(0) : k === 'q' ? `MACD ${v < 0 ? '−' : ''}${Math.abs(v).toFixed(v > -100 && v < 100 ? 1 : 0)}` : k === 'x' ? '견준 세기' : `ATR ${v.toFixed(1)}%`, 1);
  }
  const short = v => v == null ? '' : v >= 1000 ? Math.round(v).toLocaleString('en-US') : v.toFixed(v >= 100 ? 0 : 1);

  function read() {
    const e = $('.read'); if (!e || !G) return;
    const g = $('#cur'); notes();
    if (at == null) { e.innerHTML = '그림을 누르면 그날의 값이 나옵니다'; if (g) g.innerHTML = ''; return }
    const i = at; e.innerHTML = `${D(G.t[i]).y}년 ${day(G.t[i])} <b>${usd(G.c[i])}</b>${G.st[i] === '-' ? '' : ` <b style="color:var(--t${G.st[i]})">${name(+G.st[i])}</b>`}${['a', 'b'].filter(k => ind.has(k) && (k === 'a' ? G.A : G.B)[i]).map(k => ` <span>${k === 'a' ? '50일선' : '200일선'} ${short((k === 'a' ? G.A : G.B)[i])}</span>`).join('')}`;
    g.innerHTML = `<path d="M${G.X(i).toFixed(1)} ${G.PT}V${G.H - 20}" stroke="var(--ink)" opacity=".5"/><circle cx="${G.X(i).toFixed(1)}" cy="${G.Y(G.c[i]).toFixed(1)}" r="4.5" fill="var(--bg)" stroke="var(--ink)" stroke-width="2"/>`;
  }

  document.addEventListener('click', e => {
    if (e.target.closest('.band')) return how();
    const b = e.target.closest('button'); if (!b) return;
    if (b.id === 'how') return how();
    if (b.id === 'cond') return cond();
    if (b.id === 'ind') return pick();
    if (b.dataset.i) return flip(b.dataset.i);
    if (b.id === 'shut') return $('#help').close();
    if (b.id === 'open') return choose()
    if (b.dataset.k) { const k = +b.dataset.k; flt = flt === k ? null : k; word = $('#q').value = ''; side(); $('#list').scrollTop = 0 }
    else if (b.dataset.t) { if (location.hash.slice(1) === b.dataset.t) choose(false); else location.hash = b.dataset.t }
    else if (b.closest('#span')) { span = b.textContent; at = null; seg(b); draw(); read() }
    else if (b.closest('#kind')) { candle = b.textContent === '봉'; seg(b); draw(); read() }
  });
  const seg = b => [...b.parentNode.children].forEach(x => x.setAttribute('aria-pressed', x === b));
  const move = e => { const c = e.target.closest && e.target.closest('#chart'); if (!c || !G) { if (e.type === 'pointermove' && e.pointerType === 'mouse' && at != null) { at = null; read() } return } const x = e.clientX - c.getBoundingClientRect().left; at = Math.max(0, Math.min(G.N - 1, Math.floor(x / G.w))); read() };
  document.addEventListener('pointermove', move); document.addEventListener('pointerdown', move);
  $('#q').addEventListener('input', e => { word = e.target.value; side(); $('#list').scrollTop = 0 });
  $('#q').addEventListener('keydown', e => { if (e.key === 'Enter') { const b = $('#list button'); if (b) b.click() } });
  $('#help').addEventListener('close', e => { e.target.className = '' });
  addEventListener('hashchange', go);
  let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { if (cur) { draw(); read() } }, 80) });
  function go() { let t = ''; try { t = decodeURIComponent(location.hash.slice(1)).toUpperCase() } catch { } if (!rows.some(r => r.t === t)) { t = keep('last'); if (!rows.some(r => r.t === t)) t = rows.some(r => r.t === 'NVDA') ? 'NVDA' : rows[0].t } show(t) }
  fetch('data/index.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw 0; return r.json() }).then(d => {
    IX = d; rows = d.rows.map(r => { const o = Object.fromEntries(d.cols.map((c, i) => [c, r[i]])); o.idx = +(o.t === 'SPY' || o.t === 'QQQ'); return o });
    $('#asof').textContent = `미국 ${day(d.asof)} 종가`; side(); go();
    // 기업 TOP100에 쌓인 기록이 있는 회사만 잇는다. 아직 없으면 조용히 넘어간다
    fetch('/top100/c/list.json').then(r => r.json()).then(x => { more = new Set((Array.isArray(x) ? x : x.list || x.companies || []).map(v => v.t || v)); if (cur && more.has(cur.t)) page() }).catch(() => {});
  }).catch(() => { $('#main').innerHTML = '<p class="load">자료를 받지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });
})();
