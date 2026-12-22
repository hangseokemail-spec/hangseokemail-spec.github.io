/* 추세의 자리. 판정과 글은 engine.py(stage.py)가 정하고, 여기서는 그리기만 한다. */
const makeTrend = ({$, usd, sgn, day, esc, pages, line, by, filtName}) => {
  const STEP = [['seed', '준비'], ['turn', '변곡점'], ['load', '싣는 구간'], ['trim', '덜어 낼 때'], ['hold', '버티는 조정'], ['end', '끝']];
  const TONE = {seed: 'slow', turn: 'go', load: 'go', trim: 'slow', hold: 'slow', end: 'stop'}, NAME = Object.fromEntries(STEP);
  const rail = (at, n) => `<ol class="rail">${STEP.map(([k, l]) => `<li class="${k === at ? 'on ' + TONE[k] : ''}">${n ? `<button type="button" data-s="${k}" aria-pressed="${k === at}"><b>${n[k] || 0}</b><span>${l}</span></button>` : `<span ${k === at ? 'aria-current="step"' : ''}>${l}</span>`}</li>`).join('')}</ol>`;
  const market = k => k ? `<p class="mk ${k.on ? 'go' : 'stop'}"><b>시장 ${k.on ? '켜짐' : '꺼짐'}</b><span>${k.days}거래일째. S&amp;P 500이 지금보다 ${Math.abs((k.flip / k.close - 1) * 100).toFixed(1)}% ${k.on ? '아래로 내려가면 꺼집니다.' : '위로 마감하면 다시 켜집니다. 그때까지는 계획한 몫의 절반만 싣습니다.'}</span></p>` : '';
  /* 값의 사다리: 위로 넘으면, 지금, 아래로 깨면 */
  const ladder = (g, close, t) => { const far = v => sgn((v / close - 1) * 100), li = ([w, v, x]) => `<li class="${w}"><b>${usd(v, t)} ${w === 'up' ? '위' : '아래'}<small>${Math.abs(v / close - 1) < 5e-4 ? '지금 값' : far(v)}</small></b><span>${esc(x)}</span></li>`, up = g.plan.filter(p => p[0] === 'up').sort((a, b) => b[1] - a[1]), dn = g.plan.filter(p => p[0] === 'down').sort((a, b) => b[1] - a[1]);
    return `<ul class="ladder">${up.map(li).join('')}<li class="now"><b>${usd(close, t)}</b><span>지금 종가</span></li>${dn.map(li).join('')}</ul>` };
  const pic = (o, g, wide) => { const c = o.chart.c.slice(-130), W = 620, H = wide ? 440 : 300, lv = [['고점', g.peak, 'ink'], ...(g.cut < g.peak && g.cut > g.line && g.stage !== 'seed' && g.stage !== 'end' ? [['덜기', g.cut, 'slow']] : []), ['파는 선', g.line, 'stop']], all = [...c, ...lv.map(l => l[1])], lo = Math.min(...all), hi = Math.max(...all), X = i => (i / (c.length - 1) * (W - 86)).toFixed(1), Y = v => (H - 14 - (v - lo) / (hi - lo || 1) * (H - 28)).toFixed(1);
    const s = g.since ? o.chart.t.slice(-130).indexOf(g.since) : -1;
    return `<svg class="pic" viewBox="0 0 ${W} ${H}" role="img" aria-label="최근 여섯 달 종가와 고점, 덜어 내는 값, 파는 선">${lv.map(([n, v, k]) => `<path d="M0 ${Y(v)}H${W - 82}" class="l ${k}"/><text x="${W - 76}" y="${+Y(v) + 5}">${n}</text>`).join('')}<path class="p" d="M${c.map((v, i) => X(i) + ' ' + Y(v)).join('L')}"/>${s > 0 ? `<circle cx="${X(s)}" cy="${Y(c[s])}" r="5" class="s"/>` : ''}<circle cx="${X(c.length - 1)}" cy="${Y(c[c.length - 1])}" r="6" class="e ${TONE[g.stage]}"/></svg>` };
  const life = g => g.stage === 'end' ? `파는 선 아래로 내려온 지 ${g.days}거래일째입니다.` : g.stage === 'seed' ? '파는 선은 되찾았지만 네 조건이 아직 다 차지 않았습니다.' : `${g.more ? '추세가 ' + g.days + '거래일 넘게' : day(g.since) + '에 시작해 ' + g.days + '거래일째'} 이어지고 있습니다. 그동안 ${sgn(g.gain * 100)} 움직였습니다.`;
  const PART = x => x === 1 ? '전부' : x === .5 ? '절반' : '3분의 2';
  const odds = g => g.p == null ? '' : `<div class="odds"><b>${Math.round(g.p * 100)}<small>번</small></b><span>과거 이 자리의 조정 100번 가운데, 파는 선보다 새 고점에 먼저 닿은 횟수입니다. 시장이 ${g.market.on ? '켜져' : '꺼져'} 있던 때만 셌습니다.</span></div>`;
  const size = g => { const full = Math.min(8, .5 * (1 + g.room) / g.room), x = g.share[1]; return x ? `<div class="odds"><b>${(full * x).toFixed(1)}<small>%</small></b><span>새로 산다면 오늘 실을 비중입니다. 파는 선에서 팔 때 계좌의 0.5%를 잃는 몫이 ${full.toFixed(1)}%이고${full === 8 ? '(한 종목 8%까지만)' : ''}, 오늘은 그 ${PART(x)}입니다.</span></div>` : '' };
  const tab = (o, own, wide) => { const g = o.detail.trend, t = o.subject.ticker, c = o.detail.numbers.close;
    const head = `${rail(g.stage)}<p class="tsay"><b>${esc(g.say[own ? 1 : 0])}</b></p>`, tail = `<p class="sub">${life(g)}</p>`;
    return wide ? `${head}<div class="two tr"><div>${pic(o, g, 1)}${tail}${odds(g)}${size(g)}</div><div><h3>이 값이 되면 이렇게 합니다</h3>${ladder(g, c, t)}${market(g.market)}</div></div>` : `${head}<h3>이 값이 되면 이렇게 합니다</h3>${ladder(g, c, t)}` };
  const extra = o => { const g = o.detail.trend; return `<h2>${NAME[g.stage]}</h2>${pic(o, g)}<p class="sub">${life(g)}</p>${odds(g)}${size(g)}<div class="gap">${market(g.market)}</div>` };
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
  return {tab, extra, board, NAME, TONE, PART};
};
