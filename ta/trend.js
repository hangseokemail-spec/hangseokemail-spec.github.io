/* 추세의 자리. 판정과 글은 engine.py(stage.py)가 정하고, 여기서는 그리기만 한다. */
const makeTrend = ({$, usd, sgn, day, esc, pages, line, by, filtName}) => {
  const won = t => /\.K[SQ]$/.test(t), wide = () => matchMedia('(min-width:1000px)').matches;
  const STEP = [['seed', '준비 중', '기다리기'], ['turn', '막 오르기 시작', '살 때'], ['load', '계속 오르는 중', '들고 가기'], ['trim', '조정 시작', '3분의 1 팔기'], ['hold', '조정 중', '버티기'], ['end', '추세 끝남', '모두 팔기']];
  const TONE = {seed: 'slow', turn: 'go', load: 'go', trim: 'slow', hold: 'slow', end: 'stop'}, NAME = Object.fromEntries(STEP), ACT = Object.fromEntries(STEP.map(([k, , a]) => [k, a]));
  const rail = (at, n) => { const mx = n ? Math.max(...STEP.map(([k]) => n[k] || 0)) : 1; return `<ol class="rail">${STEP.map(([k, l, a]) => `<li class="${k === at ? 'on ' + TONE[k] : ''}">${n ? `<button type="button" data-s="${k}" aria-pressed="${k === at}"><i class="${TONE[k]}" style="height:${Math.max(3, (n[k] || 0) / mx * 34)}px"></i><b>${n[k] || 0}</b><span>${l}</span><em>${a}</em></button>` : `<span ${k === at ? 'aria-current="step"' : ''}>${l}</span>`}</li>`).join('')}</ol>` };
  const market = k => k ? `<p class="mk ${k.on ? 'go' : 'stop'}"><b>시장은 ${k.on ? '상승' : '하락'} 추세</b><span>${wide() ? '' : '기술적 분석, 곧 차트만 보고 낸 답입니다. '}${k.on ? `새로 살 때 계획한 금액을 다 사도 됩니다. S&amp;P 500이 ${Math.abs((k.flip / k.close - 1) * 100).toFixed(1)}% 내리면 하락 추세로 봅니다.` : `새로 사더라도 계획한 금액의 절반만 삽니다. S&amp;P 500이 ${Math.abs((k.flip / k.close - 1) * 100).toFixed(1)}% 오르면 상승 추세로 봅니다.`}</span></p>` : '';
  /* 값의 사다리: 위로 넘으면, 지금, 아래로 깨면 */
  const ladder = (g, close, t) => { const far = v => sgn((v / close - 1) * 100), li = ([w, v, x]) => `<li class="${w}"><b>${usd(v, t)} ${w === 'up' ? '위' : '아래'}<small>${Math.abs(v / close - 1) < 5e-4 ? '지금 값' : far(v)}</small></b><span>${esc(x)}</span></li>`, up = g.plan.filter(p => p[0] === 'up').sort((a, b) => b[1] - a[1]), dn = g.plan.filter(p => p[0] === 'down').sort((a, b) => b[1] - a[1]);
    return `<ul class="ladder">${up.map(li).join('')}<li class="now"><b>${usd(close, t)}</b><span>지금 종가</span></li>${dn.map(li).join('')}</ul>` };
  /* 할 일이 적힌 차트: 띠의 색이 그 값에서 할 일이고, 오른쪽 이름표가 값과 할 일을 말한다 */
  const kind = (g, [w, v]) => w === 'up' ? (g.stage === 'trim' || g.stage === 'hold' ? ['go', '조정 끝, 다시 사기'] : g.stage === 'seed' || g.stage === 'end' ? ['go', '추세 시작을 기다리는 값'] : ['go', '다시 오름, 덜 샀다면 더 사기']) : v > g.line * 1.0001 ? ['slow', '3분의 1 팔기'] : ['stop', g.stage === 'seed' ? '기다리기를 접음' : '모두 팔기'];
  const draw = (box, o, wide) => {
    const g = o.detail.trend, t = o.subject.ticker, W = box.clientWidth, H = box.clientHeight; if (W < 50 || H < 50) return;
    const N = wide ? 130 : 90, c = o.chart.c.slice(-N), d = o.chart.t.slice(-N), now = c[c.length - 1], gut = wide ? 236 : 118, plot = W - gut, fut = g.p != null ? .2 : .06, hist = plot * (1 - fut);
    const L = g.plan.filter(p => Math.abs(p[1] / now - 1) > 5e-4).sort((a, b) => b[1] - a[1]), all = [...c, ...L.map(p => p[1])], a0 = Math.min(...all), a1 = Math.max(...all), pad = (a1 - a0) * .06 || 1, lo = a0 - pad, hi = a1 + pad, X = i => i / (c.length - 1) * hist, Y = v => 6 + (hi - v) / (hi - lo) * (H - 34), f = v => v.toFixed(1);
    const up = L.filter(p => p[0] === 'up'), dn = L.filter(p => p[0] === 'down'), band = (y0, y1, k) => y1 > y0 ? `<rect x="0" y="${f(y0)}" width="${f(plot)}" height="${f(y1 - y0)}" class="z ${k}"/>` : '', end = Y(lo);
    let z = up.length ? band(6, Y(up[up.length - 1][1]), 'go') : ''; dn.forEach((p, i) => z += band(Y(p[1]), dn[i + 1] ? Y(dn[i + 1][1]) : end, kind(g, p)[0]));
    const mon = d.map((x, i) => [i, x]).filter(([i, x]) => i && x.slice(5, 7) !== d[i - 1].slice(5, 7)).map(([i, x]) => X(i) < plot - 20 ? `<text x="${f(X(i))}" y="${H - 6}" class="ax">${+x.slice(5, 7)}월</text>` : '').join('');
    const gap = [.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000].find(v => (hi - lo) / v <= 6) || (hi - lo) / 5, ticks = [];      // 값 눈금: 왼쪽 안쪽에 옅게
    for (let v = Math.ceil(lo / gap) * gap; v < hi; v += gap) if (Y(v) > 16 && Y(v) < H - 34) ticks.push(`<path d="M0 ${f(Y(v))}H${f(hist)}" class="g"/><text x="4" y="${f(Y(v) - 4)}" class="ax halo">${won(t) ? Math.round(v).toLocaleString('ko-KR') : '$' + (gap < 1 ? v.toFixed(1) : Math.round(v).toLocaleString('en-US'))}</text>`);
    const b = g.since ? d.indexOf(g.since) : -1, s = b > 0 && !g.more ? `<circle cx="${f(X(b))}" cy="${f(Y(c[b]))}" r="5" class="s"/><text x="${f(X(b))}" y="${f(Y(c[b]) + (b > c.length * .8 ? -14 : 22))}" class="ax" text-anchor="middle">시작</text>` : '';
    const x0 = X(c.length - 1), y0 = Y(now), P = g.p == null ? null : Math.round(g.p * 100), way = P == null || !up[0] || !dn[0] ? '' : [[up[0][1], P, 'go'], [dn[dn.length - 1][1], 100 - P, 'stop']].map(([v, n, k]) => `<path d="M${f(x0)} ${f(y0)}L${f(plot - 4)} ${f(Y(v))}" class="w ${k}" stroke-width="${f(2 + n / 12)}"/>`).join('') + [[up[0][1], P], [dn[dn.length - 1][1], 100 - P]].map(([v, n]) => `<text x="${f(x0 + (plot - x0) * .55)}" y="${f(y0 + (Y(v) - y0) * .55 + 5)}" class="n halo" text-anchor="middle">${n}번</text>`).join('');
    box.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(g.say[0])} ${L.map(p => `${usd(p[1], t)} ${p[0] === 'up' ? '위' : '아래'}: ${kind(g, p)[1]}`).join(', ')}">${z}${ticks.map(x => x.split('<text')[0]).join('')}${L.map(p => `<path d="M0 ${f(Y(p[1]))}H${f(plot)}" class="l ${kind(g, p)[0]}"/>`).join('')}<path class="p" d="M${c.map((v, i) => f(X(i)) + ' ' + f(Y(v))).join('L')}"/>${ticks.map(x => '<text' + x.split('<text')[1]).join('')}${s}${way}${mon}<circle cx="${f(x0)}" cy="${f(y0)}" r="7" class="e ${TONE[g.stage]}"/></svg>`
      + [...L.map(p => [p[1], `<b>${usd(p[1], t)} ${p[0] === 'up' ? '위' : '아래'}<small>${sgn((p[1] / now - 1) * 100)}</small></b><strong>${kind(g, p)[1]}</strong>${wide ? `<span>${esc(p[2])}</span>` : ''}`, kind(g, p)[0]]), [now, `<b>${usd(now, t)}</b><strong>지금</strong>`, 'at']].sort((a, b) => b[0] - a[0]).map(([v, h, k]) => `<div class="tag ${k}" style="left:${plot + 8}px;width:${gut - 8}px" data-y="${Y(v)}">${h}</div>`).join('');
    const T = [...box.querySelectorAll('.tag')], h = T.map(e => e.offsetHeight), y = T.map((e, i) => Math.max(0, +e.dataset.y - 12));      // 이름표끼리 겹치지 않게 민다
    for (let i = 1; i < y.length; i++) y[i] = Math.max(y[i], y[i - 1] + h[i - 1] + 8);
    for (let i = y.length - 1; i >= 0; i--) y[i] = Math.min(y[i], (i === y.length - 1 ? H : y[i + 1] - 8) - h[i]);
    T.forEach((e, i) => e.style.top = Math.max(0, y[i]) + 'px');
  };
  const life = g => g.stage === 'end' ? `파는 선 아래로 내려온 지 ${g.days}거래일째입니다.` : g.stage === 'seed' ? '파는 선은 되찾았지만 네 조건이 아직 다 차지 않았습니다.' : `${g.more ? '추세가 ' + g.days + '거래일 넘게' : day(g.since) + '에 시작해 ' + g.days + '거래일째'} 이어지고 있습니다. 그동안 ${sgn(g.gain * 100)} 움직였습니다.`;
  const PART = x => x === 1 ? '전부' : x === .5 ? '절반' : '3분의 2';
  const card = (h, big, body, note) => `<section class="tc"><h3>${h}</h3><p class="tb">${big}</p>${body}<p class="sub">${note}</p></section>`;
  const odds = g => { const p = Math.round(g.p * 100); return g.p == null ? '' : card('이 조정이 끝나는 쪽', `${p}<small>번은 새 고점이 먼저</small>`, `<div class="split" role="img" aria-label="100번 중 ${p}번은 새 고점, ${100 - p}번은 파는 선에 먼저 닿음"><u class="go" style="width:${p}%"></u><u class="stop" style="width:${100 - p}%"></u></div><p class="ends"><span>새 고점</span><span>파는 선 ${100 - p}번</span></p>`, `시장이 지금처럼 ${g.market.on ? '상승' : '하락'} 추세이던 때의 조정만 세었습니다.`) };
  const path = g => g.gain == null || g.p != null ? '' : card('이 추세가 지나온 길', `${sgn(g.gain * 100)}<small>${g.more ? g.days + '거래일이 넘음' : g.days + '거래일째'}</small>`, '', g.more ? '저장된 차트보다 앞서 시작한 추세입니다.' : `${day(g.since)}에 시작했습니다.`);
  const size = g => { const full = Math.min(8, .5 * (1 + g.room) / g.room), x = g.share[1]; return !g.room || g.stage === 'seed' || g.stage === 'end' ? '' : card('새로 산다면 오늘 살 비중', x ? `${(full * x).toFixed(1)}<small>% 계좌에서</small>` : '0<small>% 오늘은 사지 않음</small>', `<div class="fillbar" role="img" aria-label="계획한 금액 가운데 ${Math.round(x * 100)}%"><u style="width:${x * 100}%"></u></div><p class="ends"><span>오늘 ${x ? PART(x) : '없음'}</span><span>계획한 비중 ${full.toFixed(1)}%</span></p>`, full === 8 ? '한 종목은 계좌의 8%까지만 삽니다.' : '파는 선에서 팔 때 계좌의 0.5%를 잃는 크기입니다.') };
  const mini = (g, S) => { const k = g.market; if (!S) return market(k); const c = S.c.slice(-130), flip = k.flip / k.close * c[c.length - 1], lo = Math.min(flip, ...c), hi = Math.max(flip, ...c), X = i => (i / (c.length - 1) * 252).toFixed(1), Y = v => (6 + (hi - v) / (hi - lo) * 58).toFixed(1), far = Math.abs((k.flip / k.close - 1) * 100).toFixed(1);
    return card('지금 시장, S&amp;P 500', `<i class="dot ${k.on ? 'go' : 'stop'}"></i>${k.on ? '상승' : '하락'} 추세<small>${k.days}거래일째</small>`, `<svg class="mini" viewBox="0 0 260 70" role="img" aria-label="S&amp;P 500 여섯 달과 추세가 바뀌는 값"><path d="M0 ${Y(flip)}H260" class="l ${k.on ? 'stop' : 'go'}"/><path class="p" d="M${c.map((v, i) => X(i) + ' ' + Y(v)).join('L')}"/><circle cx="252" cy="${Y(c[c.length - 1])}" r="5" class="e ${k.on ? 'go' : 'stop'}"/></svg>`, k.on ? `${far}% 내려 마감하면 하락 추세로 보고 절반으로 줄입니다.` : `${far}% 올라 마감하면 상승 추세로 봅니다. 그때까지는 절반만 삽니다.`) };
  const need = (g, C) => g.stage !== 'end' && g.stage !== 'seed' ? '' : card('추세가 시작되는 조건', `${C.filter(x => x[0]).length}<small>개 채움, 모두 ${C.length}개</small>`, `<ul class="four">${C.map(([ok, a]) => `<li class="${ok ? 'go' : 'none'}"><i></i>${a}</li>`).join('')}</ul>`, g.stage === 'end' ? `파는 선 아래로 내려온 지 ${g.days}거래일째입니다.` : '넷이 다 차면 "사도 됨"으로 바뀌고 추세가 시작됩니다.');
  const cards = (g, S, C) => need(g, C) + (odds(g) || path(g)) + size(g) + mini(g, S);
  const head = (g, own) => `${rail(g.stage)}<p class="tsay"><b>${esc(g.say[own ? 1 : 0])}</b></p>`;
  /* 넓은 화면은 한 장에, 좁은 화면은 그림, 할 일, 확률과 비중의 세 탭으로 */
  const list = (o, own, wide, S, watch, C) => { const g = o.detail.trend, on = P => { const b = $('.act', P); watch(b, () => draw(b, o, wide)) };
    return wide ? [['추세', `${head(g, own)}<div class="tw"><div class="act"></div><aside>${cards(g, S, C)}</aside></div>`, on]]
      : [['추세', `${head(g, own)}<div class="act"></div>`, on], ['할 일', `<h2>이 값이 되면 이렇게 합니다</h2>${ladder(g, o.detail.numbers.close, o.subject.ticker)}<p class="sub gap">${life(g)}</p>`], ['확률과 비중', `<div class="tcs">${cards(g, S, C)}</div>`]] };
  /* 첫 화면: 막 시작한 추세와 곧 바뀔 종목 */
  const fresh = z => z.state === 'buy' && (z.stage === 'turn' || (z.stage === 'load' && z.back));
  const near = z => { const L = z.stage === 'end' || z.stage === 'seed' ? z.need > z.close * 1.0005 ? [[z.need, '넘으면 살 조건이 채워지기 시작', 'go']] : [] : z.stage === 'turn' || z.stage === 'load' ? z.cut < z.close ? [[z.cut, '아래면 3분의 1 팔기', 'slow']] : [[z.sell, '아래면 추세 끝, 모두 팔기', 'stop']] : [[z.peak, '넘으면 조정 끝, 다시 사기', 'go'], [z.sell, '아래면 추세 끝, 모두 팔기', 'stop']];
    return L.filter(x => x[0]).map(([v, x, k]) => [Math.abs(v / z.close - 1), v, x, k]).sort((a, b) => a[0] - b[0])[0] };
  const sub = z => z.stage === 'end' ? `끝난 지 ${z.tdays}일째` : z.stage === 'seed' ? (z.need > z.close * 1.0005 ? `${usd(z.need, z.t)} 넘으면 조건이 채워지기 시작` : '가격은 됐고 평균선을 기다리는 중') : z.p != null ? `조정, 새 고점 먼저 100번 중 ${Math.round(z.p * 100)}번` : `${z.back ? '오늘 다시 오름, ' : ''}시작한 지 ${z.tdays}일${z.more ? '이 넘음' : '째'}`;
  const WHAT = {seed: '바닥은 지났지만 살 조건이 덜 찼습니다. 사지 말고 기다립니다.', turn: '추세가 시작된 지 20일이 안 됐습니다. 사려면 이때입니다.', load: '추세가 이어지고 있습니다. 갖고 있으면 그대로 들고 갑니다.', trim: '고점에서 막 내려왔습니다. 갖고 있고 이익이면 3분의 1만 팝니다.', hold: '내려와 쉬고 있지만 추세는 살아 있습니다. 갖고 있으면 버팁니다.', end: '200일 평균보다 3% 넘게 내려갔습니다. 갖고 있으면 팔고, 없으면 사지 않습니다.'};
  let pick = '';
  const board = (P, IX, wide, half) => {
    const Z = by('trend', z => z.stage), n = {}; Z.forEach(z => n[z.stage] = (n[z.stage] || 0) + 1);
    const A = pick ? Z.filter(z => z.stage === pick) : Z.filter(fresh), B = (pick ? A : Z).map(z => [z, near(z)]).filter(x => x[1]).sort((a, b) => a[1][0] - b[1][0]);
    const left = `<div class="spot"><h2>${pick ? NAME[pick] : '지금 살 만한 종목'}<small>${A.length}곳</small></h2><p class="sub">${pick ? WHAT[pick] : '막 오르기 시작했거나 쉬었다가 다시 오르는 종목입니다. 추세의 힘이 센 순서이고, 더 오를 순서는 아닙니다.'}</p><div class="fill" data-k="l">${A.length ? '' : '<p class="sub">오늘은 없습니다.</p>'}</div></div>`;
    const right = `<div class="spot"><h2>${pick ? '이 가운데 곧 할 일이 바뀔 종목' : '곧 할 일이 바뀔 종목'}</h2><p class="sub">오른쪽 숫자만큼만 더 움직이면 할 일이 바뀝니다. 초록은 살 일, 노랑은 조금 팔 일, 빨강은 다 팔 일입니다.</p><div class="fill" data-k="r">${B.length ? '' : '<p class="sub">오늘은 없습니다.</p>'}</div></div>`;
    P.innerHTML = `${market(IX.market)}${rail(pick, n)}<div class="spots${wide ? '' : ' one'}">${wide ? left + right : half === 'r' ? right : left}</div>`;
    P.querySelectorAll('.rail button').forEach(b => b.onclick = () => { pick = pick === b.dataset.s ? '' : b.dataset.s; board(P, IX, wide, half); $(`.rail [data-s="${b.dataset.s}"]`, P).focus() });
    const l = $('[data-k=l]', P), r = $('[data-k=r]', P);
    if (l && A.length) pages(l, A.map((z, i) => line(z, i, 'trend', sub(z), TONE[z.stage])), 68);
    if (r && B.length) pages(r, B.slice(0, 60).map(([z, [d, v, x, k]], i) => line({...z, far: sgn((v / z.close - 1) * 100)}, i, 'far', `${usd(v, z.t)} ${x}`, k)), 68);
  };
  /* 매수 투표: 확인 시험을 통과한 열 가지 매수 방법(trend/live.py)이 오늘 사겠다는 종목 */
  const team = (P, TM, TP, wide) => {
    const M = new Map(TM.rows.map(r => [r[0], r])), Z = by('trend', z => M.has(z.t)).map(z => [z, M.get(z.t)]).sort((a, b) => b[1][1].length - a[1][1].length || b[1][2] - a[1][2]), n = {}; Z.forEach(([, r]) => r[3].forEach(x => n[x] = (n[x] || 0) + 1));
    const dots = r => `<span class="ten" role="img" aria-label="열 가지 방법 가운데 ${r[1].length}가지">${Array.from({length: TM.rules}, (_, k) => `<i class="${r[1].includes(k) ? 'y' : ''}"></i>`).join('')}</span>`;
    const T = TP?.team, mx = .07, iv = (l, v) => `<li><b>${l}</b><div class="iv"><u style="left:${(50 + v[1] / mx * 50).toFixed(1)}%;width:${((v[2] - v[1]) / mx * 50).toFixed(1)}%"></u><i style="left:${(50 + v[0] / mx * 50).toFixed(1)}%"></i></div><em>${sgn(v[0] * 100)}p</em></li>`;
    const proof = T ? `<section class="tc"><h3>뽑힌 종목은 더 벌었나</h3><ul class="ivs">${iv('전체 기간', T.all)}${iv('최근 5년', T.last5)}</ul><p class="sub">같은 날 아무 종목이나 산 것보다 해마다 더 번 폭입니다. 다른 나라 8개 시장에서 쟀습니다. 최근 5년은 띠가 가운데 선에 걸쳐 있어 우연일 수 있습니다.</p></section>` : '';
    const top = Object.entries(n).sort((a, b) => b[1] - a[1]).slice(0, 6), why = `<section class="tc"><h3>무엇을 보고 뽑았나</h3><ul class="bars wy">${top.map(([k, v]) => `<li class="on go"><span>${k}</span><u style="width:${v / (top[0]?.[1] || 1) * 100}%"></u><em>${v}곳</em></li>`).join('')}</ul></section>`;
    const list = `<div class="spot tn"><h2>열 가지 매수 방법이 오늘 뽑은 종목<small>${Z.length}곳</small></h2><p class="sub">최고가를 새로 쓸 때 사기, 쉬었다 다시 오를 때 사기 같은 서로 다른 방법 열 가지에 한 표씩 주었습니다. 표가 많을수록 여러 방법이 함께 사자고 한 종목입니다. 노란 표는 "아직 기다리기"인 종목입니다.</p><div class="fill">${Z.length ? '' : '<p class="sub">오늘은 없습니다.</p>'}</div></div>`;
    P.innerHTML = wide ? `<div class="rail-none tw tm">${list}<aside>${proof}${why}</aside></div>` : list;
    if (Z.length) pages($('.fill', P), Z.map(([z, r], i) => line({...z, votes: r[1].length + '표'}, i, 'votes', (wide ? dots(r) : '') + r[3].join(', '))), 68, wide ? 900 : 1e9);
    return `<div class="tcs">${proof}${why}</div>`;
  };
  return {list, board, team, NAME, ACT, TONE, PART};
};
/* 성적표의 추세 시험: 못 박은 말마다 맞았는지, 확률표가 다른 나라에서도 맞았는지 */
const trendProof = (R, {sgn}, wide) => {
  if (!R) return [];
  const pp = v => sgn(v * 100).replace('%', '%p'), p0 = v => Math.round(Math.abs(v) * 100) + '%', T = R.team, S = R.table;
  const row = (ok, a, b) => `<li class="${ok}"><i>${{go: '✓', slow: '△', stop: '✕'}[ok]}</i><b>${a}</b><span>${b}</span></li>`;
  const list = `<ul class="vd">${[
    ['go', '조정이 새 고점으로 끝날 확률', `미국에서 만든 표 ${S.cells}칸 가운데 ${S.within}칸이 다른 나라에서 5%p 안으로 맞음`],
    ['go', '200일선 아래 3%까지 버티기', `50일선에서 파는 것보다 8개 시장 중 ${R.line.wins}곳에서 더 벌음`],
    ['go', '시장이 하락 추세면 절반으로 줄이기', `가장 크게 빠진 폭 ${p0(R.switch.dd[0])}에서 ${p0(R.switch.dd[1])}로. 대신 수익이 해마다 ${pp(R.switch.cagr[1] - R.switch.cagr[0])}`],
    ['go', '조정이 시작되면 3분의 1 팔기', `가장 크게 빠진 폭 ${p0(R.trim.dd[0])}에서 ${p0(R.trim.dd[1])}로. 대신 해마다 ${pp(R.trim.cagr[1] - R.trim.cagr[0])}`],
    ['slow', '매수 투표에서 뽑힌 종목', `흔들림을 맞추면 아무 종목보다 해마다 ${pp(T.all[0])}. 최근 5년은 ${pp(T.last5[0])}로 우연일 수 있음`],
    ['stop', '방법 하나로 고른 종목', `흔들림을 맞추면 아무 종목보다 해마다 ${pp(R.one.all[0])}, 우연과 가르지 못함`],
    ['stop', '변곡점을 남보다 먼저 알기', `가장 빠른 신호도 바닥에서 ${Math.round(R.early.late)}거래일 뒤, 오를 몫의 ${p0(R.early.gone)}가 지난 뒤`]].map(x => row(...x)).join('')}</ul>`;
  const W = 520, H = 400, m = 46, X = v => (m + v * (W - m - 12)).toFixed(1), Y = v => (H - m - v * (H - m - 14)).toFixed(1), q = [0, .25, .5, .75, 1];
  const cal = `<svg class="cal" viewBox="0 0 ${W} ${H}" role="img" aria-label="표가 말한 확률과 8개 시장에서 실제로 새 고점에 먼저 닿은 비율. 점이 사선에 가까울수록 맞음">${q.map(v => `<path class="g" d="M${X(0)} ${Y(v)}H${X(1)}"/><text x="${m - 8}" y="${+Y(v) + 5}" text-anchor="end">${v * 100}</text><text x="${X(v)}" y="${H - 22}" text-anchor="middle">${v * 100}</text>`).join('')}<path class="d" d="M${X(0)} ${Y(0)}L${X(1)} ${Y(1)}"/>${[1, 0].map(o => S.said[o].map((v, i) => `<circle class="${o ? 'go' : 'stop'}" cx="${X(v)}" cy="${Y(S.now[o][i])}" r="8"><title>표 ${Math.round(v * 100)}번, 실제 ${Math.round(S.now[o][i] * 100)}번</title></circle>`).join('')).join('')}<text x="${X(.5)}" y="${H - 2}" text-anchor="middle">표가 말한 횟수, 100번 중</text><text x="${X(.02)}" y="${+Y(1) + 6}">실제로 닿은 횟수</text></svg><p class="sub"><i class="dot go"></i> 시장이 상승 추세일 때 <i class="dot stop"></i> 하락 추세일 때. 점이 사선 위에 있으면 표보다 자주 새 고점에 닿은 것입니다.</p>`;
  const N = {JP: '일본', HK: '홍콩', TW: '대만', IN: '인도', UK: '영국', EU: '유럽', AU: '호주', CA: '캐나다'}, bars = (w, h) => { const mx = Math.max(...Object.values(R.markets).flatMap(x => Object.values(x[w]).map(v => v[0]))), u = (v, c, l) => `<u class="${c}" style="width:${Math.max(0, v / mx * 100)}%" title="${l}"></u><em>${sgn(v * 100)}</em>`;
    return `<div><h2>${h}</h2><ul class="tri">${Object.entries(R.markets).map(([k, x]) => `<li><b>${N[k]}</b><div>${u(x[w].team[0], 'a', '매수 투표')}${u(x[w].any[0], 'b', '아무 종목')}${u(x[w].index[0], 'c', '지수')}</div></li>`).join('')}</ul></div>` };
  const lg = `<p class="lg"><span><i class="a"></i>매수 투표에서 뽑힌 종목</span><span><i class="b"></i>같은 날 아무 종목</span><span><i class="c"></i>지수</span></p>`, note = `<p class="sub gap">해마다 번 비율입니다. 지금 살아남은 회사만 든 자료라 종목 계좌는 지수보다 좋게 나옵니다. 그래서 같은 날 아무 종목을 산 계좌와 견주어야 합니다.</p>`;
  const h1 = '<h2>다른 나라 8개 시장에서 한 번만 연 시험</h2>', h2 = '<h2>확률표는 다른 나라에서도 맞았나</h2>';
  return wide ? [['추세 시험', `<div class="two"><div>${h1}${list}</div><div>${h2}${cal}</div></div>`], ['여덟 시장', `${lg}<div class="two">${bars('all', '전체 기간')}${bars('last5', '최근 5년')}</div>${note}`]]
    : [['추세 시험', `<h2>처음 연 8개 시장의 결과</h2>${list}`], ['확률표', h2 + cal], ['여덟 시장', lg + bars('all', '전체 기간')], ['최근 5년', lg + bars('last5', '최근 5년')]];
};
