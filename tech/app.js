/* 기술적 분석 화면. 셈은 engine.py가 끝냈고 여기서는 그리기만 한다. */
(() => {
  const $ = s => document.querySelector(s), esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
  const D = d => { const [y, m, a] = d.split('-').map(Number); return { y, m, a } }, day = d => `${D(d).m}월 ${D(d).a}일`;
  const usd = v => v == null ? '' : '$' + v.toLocaleString('en-US', v >= 10000 ? { maximumFractionDigits: 0 } : { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(1) + '%', cl = v => v > 0 ? 'up' : v < 0 ? 'down' : '', ar = v => (v > 0 ? '▲ ' : v < 0 ? '▼ ' : '') + sg(v);
  const SPAN = { '3개월': ['d', 63], '1년': ['d', 252], '5년': ['w', 260] };
  let IX, rows, cur, span = '1년', candle = false, flt = null, word = '', at = null, seq = 0, more = new Set();
  const keep = (k, v) => { try { if (v === undefined) return localStorage.getItem('tech.' + k); localStorage.setItem('tech.' + k, v) } catch { return null } };

  const ribbon = s => { let o = '', i = 0; while (i < s.length) { let j = i; while (s[j] === s[i]) j++; if (s[i] !== '-') o += `<rect x="${i}" width="${j - i + .05}" height="8" fill="var(--s${s[i]})"/>`; i = j } return `<svg class="rib" viewBox="0 0 ${s.length} 8" preserveAspectRatio="none" aria-hidden="true">${o}</svg>` };
  const ORD = [0, 1, 2, 5, 4, 3], LIST = { 'BRK-A': '버크셔' };  // 보이는 차례, 목록에서만 쓰는 짧은 이름
  const choose = on => { document.body.classList.toggle('choose', on); $('#open').textContent = document.body.classList.contains('choose') ? '닫기' : '회사 고르기' };
  const name = k => k == null ? '자리 정하기 전' : IX.states[k];

  function side() {
    const n = IX.states.map((_, k) => rows.filter(r => r.st === k && !r.idx).length), top = Math.max(...n);
    $('#dist').className = flt == null ? '' : 'pick';
    $('#dist').innerHTML = ORD.map(k => `<button type="button" data-k="${k}" aria-pressed="${flt === k}" style="--c:var(--s${k})"><span>${IX.states[k]}</span><i style="width:${Math.max(2, n[k] / top * 100)}%"></i><b>${n[k]}</b></button>`).join('');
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
    if (!idx && o.tt) { const n = o.tt.filter(x => x[1]).length, no = o.tt.filter(x => x[1] === false).map(x => x[0]); put('오름세 조건', `8개 가운데 ${n}개<small class="go">조건 보기</small>`, no.length ? `안 맞는 조건: ${esc(no[0])}${no.length > 1 ? `. 그 밖에 ${no.length - 1}가지` : ''}` : '모두 맞습니다', `<span class="dots" aria-hidden="true">${o.tt.map(x => `<i class="${x[1] ? 'y' : ''}"></i>`).join('')}</span>`, 'cond') }
    else put('1년 가운데 지금 자리', `최고가보다 ${sg(o.hip)}`, `최저 ${usd(o.lo)}, 최고 ${usd(o.hi)}`, fig(`<path d="M0 24H200" stroke="var(--line)" stroke-width="4" vector-effect="non-scaling-stroke"/><rect x="${(o.px - o.lo) / (o.hi - o.lo || 1) * 196}" y="10" width="4" height="28" fill="var(--ink)"/>`));
    return T.join('');
  }

  function page() {
    const o = cur;
    $('#main').innerHTML = `<div class="top"><div><div class="who">${esc(o.n)}${o.n === o.t ? '' : `<small>${esc(o.t)}</small>`}</div><h2 class="now" style="color:var(--t${o.st})">${name(o.st)}${o.st == null ? '' : `<em>${o.days}일째${o.prev == null ? '' : `, 그 앞은 ${name(o.prev)}`}</em>`}</h2></div><div class="px"><b>${usd(o.px)}</b><span class="${cl(o.chg)}">${ar(o.chg)}</span></div></div>
${turn(o)}<p class="say">${esc(o.say + why(o))}</p>
<div class="bar"><div class="seg" id="span">${Object.keys(SPAN).map(k => `<button type="button" aria-pressed="${k === span}">${k}</button>`).join('')}</div><div class="seg" id="kind"><button type="button" aria-pressed="${!candle}">선</button><button type="button" aria-pressed="${candle}">봉</button></div><div class="read" aria-live="off"></div></div>
<div id="chart"></div><div class="tiles">${tiles(o)}</div>
<div class="foot">${o.rel && o.t !== 'QQQ' ? `<a href="/radar/#${esc(o.t)}">이번 실적 보기</a>` : ''}${more.has(o.t) ? `<a href="/top100/c/${esc(o.t)}.html">쌓인 기록 보기</a>` : ''}<button type="button" id="how">자리 이름의 뜻</button><p>미국 ${day(o.asof)} 종가 기준이며 예측이 아닙니다.</p></div>`;
    draw(); read();
  }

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

  let G = null;
  function draw() {
    const o = cur, box = $('#chart'); if (!box) return;
    const W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 50) return;
    const [k, n] = SPAN[span], S = o[k], a = Math.max(0, S.t.length - n), N = S.t.length - a, c = S.c.slice(a), h = S.h.slice(a), l = S.l.slice(a), op = S.o.slice(a), v = S.v.slice(a), A = S.a.slice(a), B = S.b.slice(a), st = S.s.slice(a), t = S.t.slice(a);
    const TN = [['up', '넘으면 '], ['down', '밑이면 ']].filter(([q]) => o.turn[q]).map(([q, w]) => { const x = o.turn[q]; return { p: x.p, c: `var(--t${x.to})`, s: w + (W < 560 ? '' : IX.states[x.to] + ' ') + short(x.p) } });
    const R = Math.max(W < 560 ? 84 : 112, 60 + 7.2 * Math.max(...[o.ma200, o.ma50, o.px].map(x => short(x).length)), ...(W < 560 ? [] : TN.map(x => 24 + 11.5 * x.s.length))), X1 = W - R, VH = Math.round(H * .13), RB = 12, PB = H - 22 - VH - RB - 18, PT = 10;
    const all = [...(candle ? h : c), ...(candle ? l : c), ...A.filter(x => x), ...B.filter(x => x)];
    let lo = Math.min(...all), hi = Math.max(...all);
    TN.forEach(x => { lo = Math.min(lo, x.p); hi = Math.max(hi, x.p) });
    const log = span === '5년' && lo > 0, f = log ? Math.log : x => x, pd = (f(hi) - f(lo)) * .04 || 1, y0 = f(lo) - pd, y1 = f(hi) + pd;
    const Y = p => PT + (y1 - f(p)) / (y1 - y0) * (PB - PT), w = X1 / N, X = i => (i + .5) * w;
    let s = '';
    // 달과 해의 눈금
    let px = -99; t.forEach((d, i) => { if (!i) return; const p = D(t[i - 1]), q = D(d), nw = span === '5년' ? p.y !== q.y : p.m !== q.m; if (nw && X(i) - px > (span === '5년' ? 40 : 52) && X(i) < X1 - 20) { px = X(i); s += `<path d="M${px.toFixed(1)} ${PT}V${H - 20}" stroke="var(--hair)"/><text x="${px.toFixed(1)}" y="${H - 5}">${span === '5년' ? q.y : q.m === 1 ? q.y + '년' : q.m + '월'}</text>` } });
    TN.forEach(x => { s += `<path d="M0 ${Y(x.p).toFixed(1)}H${X1}" stroke="${x.c}"/>` });
    const path = q => { let on = 0, z = ''; q.forEach((p, i) => { if (p == null) { on = 0; return } z += (on ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(p).toFixed(1); on = 1 }); return z };
    s += `<path d="${path(B)}" fill="none" stroke="var(--ink)" stroke-width="1.6" opacity=".75"/><path d="${path(A)}" fill="none" stroke="var(--mute)" stroke-width="1.4" stroke-dasharray="5 4"/>`;
    const col = i => st[i] === '-' ? 'var(--soft)' : `var(--s${st[i]})`;
    if (candle) c.forEach((p, i) => { const u = p >= op[i], q = u ? 'var(--up)' : 'var(--down)', bw = Math.max(1, w * .64); s += `<path d="M${X(i).toFixed(1)} ${Y(h[i]).toFixed(1)}V${Y(l[i]).toFixed(1)}" stroke="${q}"/><rect x="${(X(i) - bw / 2).toFixed(1)}" y="${Y(Math.max(p, op[i])).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1, Math.abs(Y(p) - Y(op[i]))).toFixed(1)}" fill="${q}"/>` });
    else { let i = 0; while (i < N) { let j = i; while (j < N - 1 && st[j + 1] === st[i]) j++; const b = Math.max(0, i - 1); s += `<path d="M${c.slice(b, j + 1).map((p, q) => X(b + q).toFixed(1) + ' ' + Y(p).toFixed(1)).join('L')}" fill="none" stroke="${col(i)}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>`; i = j + 1 } s += `<circle cx="${X(N - 1).toFixed(1)}" cy="${Y(c[N - 1]).toFixed(1)}" r="5" fill="${col(N - 1)}"/>` }
    // 자리 띠
    const ry = PB + 8; let i = 0; while (i < N) { let j = i; while (j < N && st[j] === st[i]) j++; s += `<rect x="${(i * w).toFixed(1)}" y="${ry}" width="${((j - i) * w).toFixed(1)}" height="${RB}" fill="${st[i] === '-' ? 'var(--track)' : col(i)}"/>`; i = j }
    s += `<g class="band"><rect x="0" y="${PB}" width="${W}" height="${RB + 20}" fill="transparent"/><text x="${X1 + 14}" y="${ry + 10}">날마다의 자리</text></g>`;
    // 하루만 유난히 튄 거래량이 나머지를 다 눌러 버리지 않게, 큰 날들의 세 배에서 자른다
    const vm = Math.min(Math.max(...v), 3 * [...v].sort((p, q) => p - q)[Math.floor(N * .95)]) || 1, vb = H - 22; v.forEach((q, i) => { const z = Math.min(1, q / vm) * VH; s += `<rect x="${(X(i) - w * .34).toFixed(1)}" y="${(vb - z).toFixed(1)}" width="${Math.max(.8, w * .68).toFixed(1)}" height="${z.toFixed(1)}" fill="var(--soft)" opacity=".55"/>` });
    s += `<text x="${X1 + 14}" y="${vb - VH / 2 + 4}">거래량</text>`;
    // 오른쪽 이름표. 겹치면 아래위로 벌린다
    const tg = [[o.px, usd(o.px), `var(--t${o.st ?? 2})`, 'tag'], [B[N - 1], '200일선 ' + short(o.ma200), 'var(--ink)', ''], [A[N - 1], '50일선 ' + short(o.ma50), 'var(--mute)', ''], ...TN.map(x => [x.p, x.s, x.c, ''])].filter(x => x[0]).map(x => ({ y: Y(x[0]), at: Y(x[0]), s: x[1], c: x[2], k: x[3] })).sort((a, b) => a.y - b.y);
    const gap = 17; for (let r = 0; r < 60; r++) for (let j = 1; j < tg.length; j++) { const e = gap - (tg[j].y - tg[j - 1].y); if (e > .1) { tg[j].y += e / 2; tg[j - 1].y -= e / 2 } }
    const over = tg[tg.length - 1].y - (PB - 2), under = PT + 6 - tg[0].y; if (over > 0) tg.forEach(q => q.y -= over); else if (under > 0) tg.forEach(q => q.y += under);
    // 이름표가 제 값에서 밀려나면 가는 선으로 잇는다
    tg.forEach(q => { s += `<path d="M${q.k ? X(N - 1).toFixed(1) : X1} ${q.at.toFixed(1)}L${X1 + 11} ${q.y.toFixed(1)}" stroke="${q.c}" opacity=".6"/><text class="${q.k}" x="${X1 + 14}" y="${(q.y + 4).toFixed(1)}" style="fill:${q.c}">${q.s}</text>` });
    s += `<g id="cur"></g>`;
    box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(o.n)} ${span} 주가. ${name(o.st)}">${s}</svg>`;
    G = { N, w, X, Y, c, t, st, A, B, v, PT, H, X1 };
  }
  const short = v => v == null ? '' : v >= 1000 ? Math.round(v).toLocaleString('en-US') : v.toFixed(v >= 100 ? 0 : 1);

  function read() {
    const e = $('.read'); if (!e || !G) return;
    const g = $('#cur');
    if (at == null) { e.innerHTML = '그림을 누르면 그날의 값이 나옵니다'; if (g) g.innerHTML = ''; return }
    const i = at; e.innerHTML = `${D(G.t[i]).y}년 ${day(G.t[i])} <b>${usd(G.c[i])}</b>${G.st[i] === '-' ? '' : ` <b style="color:var(--t${G.st[i]})">${name(+G.st[i])}</b>`}`;
    g.innerHTML = `<path d="M${G.X(i).toFixed(1)} ${G.PT}V${G.H - 20}" stroke="var(--ink)" opacity=".5"/><circle cx="${G.X(i).toFixed(1)}" cy="${G.Y(G.c[i]).toFixed(1)}" r="4.5" fill="var(--bg)" stroke="var(--ink)" stroke-width="2"/>`;
  }

  document.addEventListener('click', e => {
    if (e.target.closest('.band')) return how();
    const b = e.target.closest('button'); if (!b) return;
    if (b.id === 'how') return how();
    if (b.id === 'cond') return cond();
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
