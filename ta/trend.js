/* 추세의 자리. 판정과 글은 engine.py(stage.py)가 정하고, 여기서는 그리기만 한다. */
const makeTrend = ({$, usd, sgn, day, esc, pages, line, by, filtName}) => {
  const STEP = [['seed', '준비'], ['turn', '변곡점'], ['load', '싣는 구간'], ['trim', '덜어 낼 때'], ['hold', '버티는 조정'], ['end', '끝']];
  const TONE = {seed: 'slow', turn: 'go', load: 'go', trim: 'slow', hold: 'slow', end: 'stop'}, NAME = Object.fromEntries(STEP);
  const rail = (at, n) => { const mx = n ? Math.max(...STEP.map(([k]) => n[k] || 0)) : 1; return `<ol class="rail">${STEP.map(([k, l]) => `<li class="${k === at ? 'on ' + TONE[k] : ''}">${n ? `<button type="button" data-s="${k}" aria-pressed="${k === at}"><i class="${TONE[k]}" style="height:${Math.max(3, (n[k] || 0) / mx * 34)}px"></i><b>${n[k] || 0}</b><span>${l}</span></button>` : `<span ${k === at ? 'aria-current="step"' : ''}>${l}</span>`}</li>`).join('')}</ol>` };
  const market = k => k ? `<p class="mk ${k.on ? 'go' : 'stop'}"><b>시장 ${k.on ? '켜짐' : '꺼짐'}</b><span>${k.days}거래일째. S&amp;P 500이 지금보다 ${Math.abs((k.flip / k.close - 1) * 100).toFixed(1)}% ${k.on ? '아래로 내려가면 꺼집니다.' : '위로 마감하면 다시 켜집니다. 그때까지는 계획한 몫의 절반만 싣습니다.'}</span></p>` : '';
  /* 값의 사다리: 위로 넘으면, 지금, 아래로 깨면 */
  const ladder = (g, close, t) => { const far = v => sgn((v / close - 1) * 100), li = ([w, v, x]) => `<li class="${w}"><b>${usd(v, t)} ${w === 'up' ? '위' : '아래'}<small>${Math.abs(v / close - 1) < 5e-4 ? '지금 값' : far(v)}</small></b><span>${esc(x)}</span></li>`, up = g.plan.filter(p => p[0] === 'up').sort((a, b) => b[1] - a[1]), dn = g.plan.filter(p => p[0] === 'down').sort((a, b) => b[1] - a[1]);
    return `<ul class="ladder">${up.map(li).join('')}<li class="now"><b>${usd(close, t)}</b><span>지금 종가</span></li>${dn.map(li).join('')}</ul>` };
  /* 할 일이 적힌 차트: 띠의 색이 그 값에서 할 일이고, 오른쪽 이름표가 값과 할 일을 말한다 */
  const kind = (g, [w, v]) => w === 'up' ? (g.stage === 'trim' || g.stage === 'hold' ? ['go', '조정 끝, 되사기'] : g.stage === 'seed' || g.stage === 'end' ? ['go', '추세 시작을 기다리는 값'] : ['go', '다시 오름, 남은 몫 싣기']) : v > g.line * 1.0001 ? ['slow', '3분의 1 덜기'] : ['stop', g.stage === 'seed' ? '기다리기를 접음' : '모두 팔기'];
  const draw = (box, o, wide) => {
    const g = o.detail.trend, t = o.subject.ticker, W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 50) return;
    const N = wide ? 130 : 90, c = o.chart.c.slice(-N), d = o.chart.t.slice(-N), now = c[c.length - 1], gut = wide ? 236 : 118, plot = W - gut, fut = g.p != null ? .2 : .06, hist = plot * (1 - fut);
    const L = g.plan.filter(p => Math.abs(p[1] / now - 1) > 5e-4).sort((a, b) => b[1] - a[1]), all = [...c, ...L.map(p => p[1])], a0 = Math.min(...all), a1 = Math.max(...all), pad = (a1 - a0) * .06 || 1, lo = a0 - pad, hi = a1 + pad, X = i => i / (c.length - 1) * hist, Y = v => 6 + (hi - v) / (hi - lo) * (H - 34), f = v => v.toFixed(1);
    const up = L.filter(p => p[0] === 'up'), dn = L.filter(p => p[0] === 'down'), band = (y0, y1, k) => y1 > y0 ? `<rect x="0" y="${f(y0)}" width="${f(plot)}" height="${f(y1 - y0)}" class="z ${k}"/>` : '', end = Y(lo);
    let z = up.length ? band(6, Y(up[up.length - 1][1]), 'go') : ''; dn.forEach((p, i) => z += band(Y(p[1]), dn[i + 1] ? Y(dn[i + 1][1]) : end, kind(g, p)[0]));
    const mon = d.map((x, i) => [i, x]).filter(([i, x]) => i && x.slice(5, 7) !== d[i - 1].slice(5, 7)).map(([i, x]) => X(i) < plot - 20 ? `<text x="${f(X(i))}" y="${H - 6}" class="ax">${+x.slice(5, 7)}월</text>` : '').join('');
    const b = g.since ? d.indexOf(g.since) : -1, s = b > 0 && !g.more ? `<circle cx="${f(X(b))}" cy="${f(Y(c[b]))}" r="5" class="s"/><text x="${f(X(b))}" y="${f(Y(c[b]) + (b > c.length * .8 ? -14 : 22))}" class="ax" text-anchor="middle">시작</text>` : '';
    const x0 = X(c.length - 1), y0 = Y(now), P = g.p == null ? null : Math.round(g.p * 100), way = P == null || !up[0] || !dn[0] ? '' : [[up[0][1], P, 'go'], [dn[dn.length - 1][1], 100 - P, 'stop']].map(([v, n, k]) => `<path d="M${f(x0)} ${f(y0)}L${f(plot - 4)} ${f(Y(v))}" class="w ${k}" stroke-width="${f(2 + n / 12)}"/>`).join('') + [[up[0][1], P], [dn[dn.length - 1][1], 100 - P]].map(([v, n]) => `<text x="${f(x0 + (plot - x0) * .55)}" y="${f(y0 + (Y(v) - y0) * .55 + 5)}" class="n halo" text-anchor="middle">${n}번</text>`).join('');
    box.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(g.say[0])} ${L.map(p => `${usd(p[1], t)} ${p[0] === 'up' ? '위' : '아래'}: ${kind(g, p)[1]}`).join(', ')}">${z}${L.map(p => `<path d="M0 ${f(Y(p[1]))}H${f(plot)}" class="l ${kind(g, p)[0]}"/>`).join('')}<path class="p" d="M${c.map((v, i) => f(X(i)) + ' ' + f(Y(v))).join('L')}"/>${s}${way}${mon}<circle cx="${f(x0)}" cy="${f(y0)}" r="7" class="e ${TONE[g.stage]}"/></svg>`
      + [...L.map(p => [p[1], `<b>${usd(p[1], t)} ${p[0] === 'up' ? '위' : '아래'}<small>${sgn((p[1] / now - 1) * 100)}</small></b><strong>${kind(g, p)[1]}</strong>${wide ? `<span>${esc(p[2])}</span>` : ''}`, kind(g, p)[0]]), [now, `<b>${usd(now, t)}</b><strong>지금</strong>`, 'at']].sort((a, b) => b[0] - a[0]).map(([v, h, k]) => `<div class="tag ${k}" style="left:${plot + 8}px;width:${gut - 8}px" data-y="${Y(v)}">${h}</div>`).join('');
    const T = [...box.querySelectorAll('.tag')], h = T.map(e => e.offsetHeight), y = T.map((e, i) => Math.max(0, +e.dataset.y - 12));      // 이름표끼리 겹치지 않게 민다
    for (let i = 1; i < y.length; i++) y[i] = Math.max(y[i], y[i - 1] + h[i - 1] + 8);
    for (let i = y.length - 1; i >= 0; i--) y[i] = Math.min(y[i], (i === y.length - 1 ? H : y[i + 1] - 8) - h[i]);
    T.forEach((e, i) => e.style.top = Math.max(0, y[i]) + 'px');
  };
  const life = g => g.stage === 'end' ? `파는 선 아래로 내려온 지 ${g.days}거래일째입니다.` : g.stage === 'seed' ? '파는 선은 되찾았지만 네 조건이 아직 다 차지 않았습니다.' : `${g.more ? '추세가 ' + g.days + '거래일 넘게' : day(g.since) + '에 시작해 ' + g.days + '거래일째'} 이어지고 있습니다. 그동안 ${sgn(g.gain * 100)} 움직였습니다.`;
  const PART = x => x === 1 ? '전부' : x === .5 ? '절반' : '3분의 2';
  const card = (h, big, body, note) => `<section class="tc"><h3>${h}</h3><p class="tb">${big}</p>${body}<p class="sub">${note}</p></section>`;
  const odds = g => { const p = Math.round(g.p * 100); return g.p == null ? '' : card('이 조정이 끝나는 쪽', `${p}<small>번은 새 고점이 먼저</small>`, `<div class="split" role="img" aria-label="100번 중 ${p}번은 새 고점, ${100 - p}번은 파는 선에 먼저 닿음"><u class="go" style="width:${p}%"></u><u class="stop" style="width:${100 - p}%"></u></div><p class="ends"><span>새 고점</span><span>파는 선 ${100 - p}번</span></p>`, `과거 같은 자리의 조정 100번을 시장이 ${g.market.on ? '켜져' : '꺼져'} 있던 때만 세었습니다.`) };
  const path = g => g.gain == null || g.p != null ? '' : card('이 추세가 지나온 길', `${sgn(g.gain * 100)}<small>${g.more ? g.days + '거래일이 넘음' : g.days + '거래일째'}</small>`, '', g.more ? '저장된 차트보다 앞서 시작한 추세입니다.' : `${day(g.since)}에 시작했습니다.`);
  const size = g => { const full = Math.min(8, .5 * (1 + g.room) / g.room), x = g.share[1]; return !g.room || g.stage === 'seed' || g.stage === 'end' ? '' : card('새로 산다면 오늘 실을 비중', x ? `${(full * x).toFixed(1)}<small>% 계좌에서</small>` : '0<small>% 오늘은 사지 않음</small>', `<div class="fillbar" role="img" aria-label="계획한 몫 가운데 ${Math.round(x * 100)}%"><u style="width:${x * 100}%"></u></div><p class="ends"><span>오늘 ${x ? PART(x) : '없음'}</span><span>계획한 몫 ${full.toFixed(1)}%</span></p>`, full === 8 ? '한 종목은 8%까지만 싣습니다.' : '파는 선에서 팔 때 계좌의 0.5%를 잃는 크기입니다.') };
  const mini = (g, S) => { const k = g.market; if (!S) return market(k); const c = S.c.slice(-130), flip = k.flip / k.close * c[c.length - 1], lo = Math.min(flip, ...c), hi = Math.max(flip, ...c), X = i => (i / (c.length - 1) * 252).toFixed(1), Y = v => (6 + (hi - v) / (hi - lo) * 58).toFixed(1), far = Math.abs((k.flip / k.close - 1) * 100).toFixed(1);
    return card('시장 스위치, S&amp;P 500', `<i class="dot ${k.on ? 'go' : 'stop'}"></i>${k.on ? '켜짐' : '꺼짐'}<small>${k.days}거래일째</small>`, `<svg class="mini" viewBox="0 0 260 70" role="img" aria-label="S&amp;P 500 여섯 달과 스위치가 바뀌는 값"><path d="M0 ${Y(flip)}H260" class="l ${k.on ? 'stop' : 'go'}"/><path class="p" d="M${c.map((v, i) => X(i) + ' ' + Y(v)).join('L')}"/><circle cx="252" cy="${Y(c[c.length - 1])}" r="5" class="e ${k.on ? 'go' : 'stop'}"/></svg>`, k.on ? `${far}% 내려 마감하면 꺼지고, 그때는 절반으로 줄입니다.` : `${far}% 올라 마감하면 켜집니다. 그때까지는 절반만 싣습니다.`) };
  const need = (g, C) => g.stage !== 'end' && g.stage !== 'seed' ? '' : card('추세가 시작되는 조건', `${C.filter(x => x[0]).length}<small>개 채움, 모두 ${C.length}개</small>`, `<ul class="four">${C.map(([ok, a]) => `<li class="${ok ? 'go' : 'none'}"><i></i>${a}</li>`).join('')}</ul>`, g.stage === 'end' ? `파는 선 아래로 내려온 지 ${g.days}거래일째입니다.` : '넷이 다 차면 초록불이 켜지고 추세가 시작됩니다.');
  const cards = (g, S, C) => need(g, C) + (odds(g) || path(g)) + size(g) + mini(g, S);
  const head = (g, own) => `${rail(g.stage)}<p class="tsay"><b>${esc(g.say[own ? 1 : 0])}</b></p>`;
  /* 넓은 화면은 한 장에, 좁은 화면은 그림, 할 일, 확률과 비중의 세 탭으로 */
  const list = (o, own, wide, S, watch, C) => { const g = o.detail.trend, on = P => { const b = $('.act', P); watch(b, () => draw(b, o, wide)) };
    return wide ? [['추세', `${head(g, own)}<div class="tw"><div class="act"></div><aside>${cards(g, S, C)}</aside></div>`, on]]
      : [['추세', `${head(g, own)}<div class="act"></div>`, on], ['할 일', `<h2>이 값이 되면 이렇게 합니다</h2>${ladder(g, o.detail.numbers.close, o.subject.ticker)}<p class="sub gap">${life(g)}</p>`], ['확률과 비중', `<div class="tcs">${cards(g, S, C)}</div>`]] };
  /* 첫 화면: 막 시작한 추세와 곧 바뀔 종목 */
  const fresh = z => z.stage === 'turn' || (z.stage === 'load' && z.back);
  const near = z => { const L = z.stage === 'end' || z.stage === 'seed' ? z.need > z.close * 1.0005 ? [[z.need, '넘으면 추세 조건이 채워지기 시작']] : [] : z.stage === 'turn' || z.stage === 'load' ? [[z.cut, '깨면 3분의 1 덜기']] : [[z.peak, '넘으면 조정 끝, 되사기'], [z.sell, '깨면 추세 끝, 모두 팔기']];
    return L.filter(x => x[0]).map(([v, x]) => [Math.abs(v / z.close - 1), v, x]).sort((a, b) => a[0] - b[0])[0] };
  const sub = z => z.stage === 'end' ? `끝난 지 ${z.tdays}일째` : z.stage === 'seed' ? (z.need > z.close * 1.0005 ? `${usd(z.need, z.t)} 위에서 시작` : '값은 갖췄고 평균선이 따라오는 중') : z.p != null ? `조정, 새 고점 먼저 100번 중 ${Math.round(z.p * 100)}번` : `${z.back ? '오늘 다시 오름, ' : ''}시작한 지 ${z.tdays}일${z.more ? '이 넘음' : '째'}`;
  let pick = '';
  const board = (P, IX, wide, half) => {
    const Z = by('trend', z => z.stage), n = {}; Z.forEach(z => n[z.stage] = (n[z.stage] || 0) + 1);
    const A = pick ? Z.filter(z => z.stage === pick) : Z.filter(fresh), B = Z.map(z => [z, near(z)]).filter(x => x[1]).sort((a, b) => a[1][0] - b[1][0]);
    const left = `<div class="spot"><h2>${pick ? NAME[pick] : '막 시작한 추세'}<small>${A.length}곳</small></h2><p class="sub">${pick ? '추세의 힘이 센 순서입니다.' : '시작한 지 20일이 안 됐거나 눌림 뒤 다시 오르기 시작한 종목을 힘이 센 순서로 놓았습니다. 오를 확률의 순서는 아닙니다.'}</p><div class="fill" data-k="l">${A.length ? '' : '<p class="sub">오늘은 없습니다.</p>'}</div></div>`;
    const right = `<div class="spot"><h2>곧 바뀔 종목</h2><p class="sub">정해 둔 값에 가장 가까운 순서입니다. 그 값으로 마감하면 다음 장에 할 일이 바뀝니다.</p><div class="fill" data-k="r"></div></div>`;
    P.innerHTML = `${market(IX.market)}${rail(pick, n)}<div class="spots${wide ? '' : ' one'}">${wide ? left + right : half === 'r' ? right : left}</div>`;
    P.querySelectorAll('.rail button').forEach(b => b.onclick = () => { pick = pick === b.dataset.s ? '' : b.dataset.s; board(P, IX, wide, half); $(`.rail [data-s="${b.dataset.s}"]`, P).focus() });
    const l = $('[data-k=l]', P), r = $('[data-k=r]', P);
    if (l && A.length) pages(l, A.map((z, i) => line(z, i, 'trend', sub(z), TONE[z.stage])), 68);
    if (r) pages(r, B.slice(0, 60).map(([z, [d, v, x]], i) => line(z, i, 'trend', `${usd(v, z.t)} ${sgn((v / z.close - 1) * 100)}, ${x}`, TONE[z.stage])), 68);
  };
  return {list, board, NAME, TONE, PART};
};
