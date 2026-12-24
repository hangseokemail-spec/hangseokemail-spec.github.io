/* 추세의 자리. 판정과 글은 engine.py(stage.py)가 정하고, 여기서는 그리기만 한다. */
const makeTrend = ({$, usd, sgn, day, esc, pages, line, by, ACT, row, tint, frame, pager, grid}) => {
  const won = t => /\.K[SQ]$/.test(t), wide = () => matchMedia('(min-width:1000px)').matches;
  /* 추세의 여섯 자리: 오르고, 쉬고, 끝나는 길 위의 점. 아래에 그 자리에서 가진 사람(처음 둘은 없는 사람)이 할 일 */
  const STEP = [['seed', '오르기 전', 'HOLD', 'slow', 8.33, 78], ['turn', '막 오르기 시작', 'BUY', 'go', 25, 56], ['load', '계속 오르는 중', 'HOLD', 'slow', 41.67, 24], ['trim', '고점에서 내려옴', '일부 SELL', 'some', 58.33, 24], ['hold', '내려와 쉬는 중', 'HOLD', 'slow', 75, 44], ['end', '추세 끝남', 'SELL', 'stop', 91.67, 84]];
  const TONE = Object.fromEntries(STEP.map(x => [x[0], x[3]])), NAME = Object.fromEntries(STEP);
  const curve = (at, n, m) => `<div class="curve${n ? ' sel' : ''}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path d="M0 82C4 84 5 82 8.33 78S20 70 25 56S36 32 41.67 24S54 2 58.33 24S70 50 75 44S87 58 91.67 84L100 98"/></svg>${STEP.map(([k, l, a, c, x, y]) => `<i class="${n ? c : k === at ? 'me' : 'nil'}${k === at ? ' on' : ''}" style="left:${x}%;top:${y * .9}px"></i>`).join('')}<ol>${STEP.map(([k, l, a, c]) => { const h = `${n ? `<b>${n[k] || 0}<small>곳</small></b>` : ''}<span>${l}</span>${n ? `<em class="${m[k] ? 'go' : k === 'end' ? 'no' : 'slow'}">없으면 ${m[k] ? `BUY ${m[k]}곳` : k === 'end' ? '사지 않기' : 'HOLD'}</em><em class="${c === 'go' ? 'slow' : c}">있으면 ${{turn: 'HOLD', seed: 'HOLD'}[k] || a}${m['-' + k] && c !== 'slow' && c !== 'go' ? ` ${n[k] - m['-' + k]}곳` : ''}</em>` : ''}`; return `<li class="${k === at ? 'on' : ''}">${n ? `<button type="button" data-s="${k}" aria-pressed="${k === at}">${h}</button>` : `<div ${k === at ? 'aria-current="step"' : ''}>${h}</div>`}</li>` }).join('')}</ol></div>`;
  const head = k => k ? [`<i class="dot ${k.on ? 'rise' : 'fall'}"></i>시장은 ${k.on ? '상승' : '하락'} 추세`, k.on ? `새로 살 때 계획한 금액을 다 사도 됩니다. S&amp;P 500이 ${Math.abs((k.flip / k.close - 1) * 100).toFixed(1)}% 내리면 하락 추세로 봅니다.` : `새로 사더라도 계획한 금액의 절반만 삽니다. S&amp;P 500이 ${Math.abs((k.flip / k.close - 1) * 100).toFixed(1)}% 오르면 상승 추세로 봅니다.`] : ['오늘 할 일', '차트만 보고 낸 답입니다.'];
  const market = k => k ? `<p class="mk ${k.on ? 'rise' : 'fall'}"><b>시장은 ${k.on ? '상승' : '하락'} 추세</b><span>${head(k)[1]}</span></p>` : '';
  const life = g => g.stage === 'end' ? `파는 가격 아래로 내려온 지 ${g.days}거래일째입니다.` : g.stage === 'seed' ? '파는 가격은 회복했지만 네 조건을 아직 다 채우지 못했습니다.' : `${g.more ? '추세가 ' + g.days + '거래일 넘게' : day(g.since) + '에 시작해 ' + g.days + '거래일째'} 이어지고 있습니다. 그동안 ${sgn(g.gain * 100)} 움직였습니다.`;
  const PART = x => x === 1 ? '전부' : x === .5 ? '절반' : '3분의 2';
  const card = (h, big, body, note) => `<section class="tc"><h3>${h}</h3><p class="tb">${big}</p>${body}<p class="sub">${note}</p></section>`;
  const odds = g => { const p = Math.round(g.p * 100); return g.p == null ? '' : card('다시 오를까, 끝날까', `100번 중 ${p}번<small>다시 올랐음</small>`, `<div class="split" role="img" aria-label="100번 중 ${p}번은 새 고점, ${100 - p}번은 파는 가격에 먼저 닿음"><u class="rise" style="width:${p}%"></u><u class="fall" style="width:${100 - p}%"></u></div><p class="ends"><span>전 고점을 먼저 넘음 ${p}번</span><span>파는 가격에 먼저 도달 ${100 - p}번</span></p>`, `과거에 시장이 지금처럼 ${g.market.on ? '상승' : '하락'} 추세이던 때의 조정만 집계했습니다.`) };
  const path = g => g.gain == null || g.p != null ? '' : card('이 추세의 지금까지 흐름', `${sgn(g.gain * 100)}<small>${g.more ? g.days + '거래일이 넘음' : g.days + '거래일째'}</small>`, '', g.more ? '저장된 차트보다 앞서 시작한 추세입니다.' : `${day(g.since)}에 시작했습니다.`);
  const size = g => { const full = Math.min(8, .5 * (1 + g.room) / g.room), x = g.share[1]; return !g.room || g.stage === 'seed' || g.stage === 'end' ? '' : card('지금 산다면 얼마나', x ? `계좌의 ${(full * x).toFixed(1)}%` : '지금은 사지 않음', `<div class="fillbar" role="img" aria-label="계획한 금액 가운데 ${Math.round(x * 100)}%"><u style="width:${x * 100}%"></u></div><p class="ends"><span>오늘 ${x ? PART(x) : '없음'}</span><span>다 사면 계좌의 ${full.toFixed(1)}%</span></p>`, full === 8 ? '한 종목은 계좌의 8%까지만 삽니다.' : '파는 가격에서 팔 때 계좌의 0.5%를 잃는 규모입니다.') };
  const mini = (g, S) => { const k = g.market; if (!S) return market(k); const c = S.c.slice(-130), flip = k.flip / k.close * c[c.length - 1], lo = Math.min(flip, ...c), hi = Math.max(flip, ...c), X = i => (i / (c.length - 1) * 252).toFixed(1), Y = v => (6 + (hi - v) / (hi - lo) * 58).toFixed(1), far = Math.abs((k.flip / k.close - 1) * 100).toFixed(1);
    return card('지금 시장, S&amp;P 500', `<i class="dot ${k.on ? 'rise' : 'fall'}"></i>${k.on ? '상승' : '하락'} 추세<small>${k.days}거래일째</small>`, `<svg class="mini" viewBox="0 0 260 70" role="img" aria-label="S&amp;P 500 여섯 달과 추세가 바뀌는 값"><path d="M0 ${Y(flip)}H260" class="l ${k.on ? 'fall' : 'rise'}"/><path class="p" d="M${c.map((v, i) => X(i) + ' ' + Y(v)).join('L')}"/><circle cx="252" cy="${Y(c[c.length - 1])}" r="5" class="e ${k.on ? 'rise' : 'fall'}"/></svg>`, k.on ? `${far}% 내려 마감하면 하락 추세로 보고 절반으로 줄입니다.` : `${far}% 올라 마감하면 상승 추세로 봅니다. 그때까지는 절반만 삽니다.`) };
  const need = (g, C) => g.stage !== 'end' && g.stage !== 'seed' ? '' : card('추세가 시작되는 조건', `${C.filter(x => x[0]).length}<small>개 충족, 모두 ${C.length}개</small>`, `<ul class="four">${C.map(([ok, a]) => `<li class="${ok ? 'go' : 'none'}"><i></i>${a}</li>`).join('')}</ul>`, g.stage === 'end' ? `파는 가격 아래로 내려온 지 ${g.days}거래일째입니다.` : '네 조건을 모두 채우면 "BUY"로 바뀌고 추세가 시작됩니다.');
  const cards = (g, S, C) => need(g, C) + (odds(g) || path(g)) + size(g) + mini(g, S);
  const list = (o, wide, S, C) => { const g = o.detail.trend, a = `${curve(g.stage)}<p class="tsay">${esc(life(g))}</p>`, b = cards(g, S, C);
    return wide ? [['추세', `${a}<div class="tc3">${b}</div>`]] : [['추세', a], ['확률과 비중', `<div class="tcs">${b}</div>`]] };
  /* 첫 화면: 막 시작한 추세와 곧 바뀔 종목 */
  const fresh = z => +( z.state === 'buy' && (z.stage === 'turn' || (z.stage === 'load' && z.back)));
  const WHAT = {seed: '파는 가격은 회복했지만 매수 조건을 아직 다 채우지 못했습니다. 사는 가격에 가까운 순서입니다.', turn: '추세가 시작된 지 20일이 안 됐습니다. 추세 점수(100점 만점)순입니다.', load: '보유 중이면 그대로 유지합니다. 추세 점수가 높은 순서입니다.', trim: '이익이면 일부만 팔아 위험을 줄입니다. 추세는 유지되고 있어 신규 매수는 가능합니다.', hold: '내려와 쉬지만 추세는 유지되고 있습니다. 갖고 있으면 팔지 않습니다.', end: '파는 가격 아래입니다. 갖고 있으면 모두 팔고, 없으면 사지 않습니다.'};
  let pick = 'turn';
  const board = (P, IX, wide) => {
    const Z = by('trend', z => z.stage), n = {}, m = {}; Z.forEach(z => { n[z.stage] = (n[z.stage] || 0) + 1; if (z.state === 'buy' && !z.freshBuy) m[z.stage] = (m[z.stage] || 0) + 1; if (z.freshSell) m['-' + z.stage] = (m['-' + z.stage] || 0) + 1 });
    const buy = pick === 'seed' || pick === 'end', A = Z.filter(z => z.stage === pick), near = buy ? ACT.nearBuy : ACT.nearSell, B = A.map(z => [z, (buy ? z.freshBuy : z.freshSell) ? {g: -1} : near(z)]).filter(x => x[1]).sort((a, b) => a[1].g - b[1].g).map(x => x[0]), k = {seed: 'slow', turn: 'go', load: 'hold', trim: 'stop', hold: 'hold', end: 'stop'}[pick], c = pick === 'end' ? A.sort((a, b) => a.days - b.days) : pick === 'seed' ? A.sort((a, b) => b.door - a.door || a.gate / a.close - b.gate / b.close) : pick === 'turn' ? A.sort((a, b) => (b.state === 'buy') - (a.state === 'buy')) : A, h = wide ? 62 : 94;
    const box = (t, w, sub, d, X) => `<section class="qd"><h2><span>${tint(t)}</span><small>${w}, ${X.length}곳</small></h2><p class="sub">${sub}</p><div class="fill" data-k="${d}">${X.length ? '' : '<p class="sub">지금은 없습니다.</p>'}</div></section>`;
    const says = wide && pick === 'hold' ? '추세가 유지돼 팔지 않습니다. 회복은 전 고점을 먼저 넘은 비율입니다.' : WHAT[pick], who = k === 'go' || k === 'slow' ? '갖고 있지 않다면' : '갖고 있다면';
    if (wide) P.innerHTML = frame(`${NAME[pick]}<small>${who}, ${A.length}곳</small>`, says, pager, `${curve(pick, n, m)}<div class="fill" data-k="l">${A.length ? '' : '<p class="sub">지금은 없습니다.</p>'}</div>${B.length ? `<section class="qd near"><h2><span>${tint(buy ? '마감 보고 BUY' : '마감 보고 SELL')}</span><small>${buy ? '갖고 있지 않다면' : '갖고 있다면'}, ${B.length}곳</small><span class="say1">이 단계에서 종가가 ${buy ? 'BUY' : 'SELL'} 칸에 들 만큼 가까운 종목입니다.</span>${pager}</h2><div class="fill" data-k="r"></div></section>` : ''}`, 'stg');
    else P.innerHTML = `${curve(pick, n, m)}<div class="quad two2${wide ? '' : ' one'}">${box(NAME[pick], k === 'go' || k === 'slow' ? '갖고 있지 않다면' : '갖고 있다면', wide && pick === 'hold' ? '추세가 유지돼 팔지 않습니다. 회복은 전 고점을 먼저 넘은 비율입니다.' : WHAT[pick], 'l', A)}${wide ? box(buy ? '마감 보고 BUY' : '마감 보고 SELL', buy ? '갖고 있지 않다면' : '갖고 있다면', `이 단계에서 종가가 ${buy ? 'BUY' : 'SELL'} 칸에 들 만큼 가까운 종목입니다.`, 'r', B) : ''}</div>`;
    P.querySelectorAll('.curve button').forEach(b => b.onclick = () => { pick = b.dataset.s; board(P, IX, wide); $(`.curve [data-s="${pick}"]`, P).focus() });
    const one = z => row(k === 'go' && z.state !== 'buy' ? 'slow' : k, z); if (!wide) { if (c.length) pages($('[data-k=l]', P), c.map(one), h, 1e9, 'st' + pick, 52); return }
    if (B.length) { const nc = B.length === 3 ? 3 : 2, el = $('.near', P), room = $('.bd', P).clientHeight - $('.curve', P).offsetHeight - 28 - 5 * 52 - 54; el.style.setProperty('--n', Math.max(1, Math.min(3, Math.ceil(B.length / nc), Math.floor(room / 54)))); grid($('[data-k=r]', P), B.map(z => row(buy ? 'up' : 'down', z)), {cols: nc, rows: +el.style.getPropertyValue('--n'), min: 40, host: $('.near [data-pn]', P), memo: 'sr' + pick}) }
    if (c.length) grid($('[data-k=l]', P), c.map(one), {cols: 2, rows: B.length ? 5 : 8, min: 50, floor: 1, host: $('.hdx [data-pn]', P), memo: 'st' + pick});
  };
  /* 매수 투표: 확인 시험을 통과한 열 가지 매수 방법(trend/live.py)이 오늘 사겠다는 종목 */
  const usLag = T => `<b>미국에서는 2022년부터 지수보다 매년 ${Math.abs(T.us5[0] * 100).toFixed(1)}%&NoBreak;포인트 덜 벌었습니다.</b> 이 차이도 우연일 수 있습니다.`;
  const team = (P, TM, TP, wide) => {
    const M = new Map(TM.rows.map(r => [r[0], r])), Z = by('trend', z => M.has(z.t)).map(z => [z, M.get(z.t)]).sort((a, b) => b[1][1].length - a[1][1].length || b[1][2] - a[1][2]), n = {}; Z.forEach(([, r]) => r[3].forEach(x => n[x] = (n[x] || 0) + 1));
    const dots = r => `<span class="ten" role="img" aria-label="열 가지 방법 가운데 ${r[1].length}가지">${Array.from({length: TM.rules}, (_, k) => `<i class="${r[1].includes(k) ? 'y' : ''}"></i>`).join('')}</span>`;
    const T = TP?.team, mx = .07, iv = (l, v) => `<li><b>${l}</b><div class="iv"><u style="left:${(50 + v[1] / mx * 50).toFixed(1)}%;width:${((v[2] - v[1]) / mx * 50).toFixed(1)}%"></u><i style="left:${(50 + v[0] / mx * 50).toFixed(1)}%"></i></div><em>${sgn(v[0] * 100)}p</em></li>`;
    const proof = T ? `<section class="tc"><h3>뽑힌 종목은 더 벌었나</h3><ul class="ivs">${iv('전체 기간', T.all)}${iv('최근 5년', T.last5)}</ul><p class="sub">같은 날 아무 종목이나 샀을 때보다 매년 얼마나 더 벌었는지입니다. 다른 나라 8개 시장에서 측정했습니다. 최근 5년은 띠가 가운데 선에 걸쳐 있어 우연일 수 있습니다.${T.us5?.[0] < 0 ? ` ${usLag(T)}` : ''}</p></section>` : '';
    const top = Object.entries(n).sort((a, b) => b[1] - a[1]).slice(0, 6), why = `<section class="tc"><h3>무엇을 보고 뽑았나</h3><ul class="bars wy">${top.map(([k, v]) => `<li class="on"><span>${k}</span><u style="width:${v / (top[0]?.[1] || 1) * 100}%"></u><em>${v}곳</em></li>`).join('')}</ul></section>`;
    const h = `열 가지 매수 방법이 오늘 뽑은 종목<small>${Z.length}곳</small>`, sub = `최고가를 새로 쓸 때 사기, 쉬었다 다시 오를 때 사기 같은 서로 다른 방법 열 가지에 한 표씩 주었습니다. 표가 많을수록 여러 방법이 함께 매수 종목으로 골랐다는 뜻입니다. 노란 숫자는 타점의 답이 아직 HOLD인 종목입니다.${!wide && T?.us5?.[0] < 0 ? ` ${usLag(T)}` : ''}`, fill = `<div class="fill">${Z.length ? '' : '<p class="sub">오늘은 없습니다.</p>'}</div>`, list = `<div class="spot tn"><h2>${h}</h2><p class="sub">${sub}</p>${fill}</div>`;
    P.innerHTML = wide ? Z.length ? frame(h, sub, pager, `${fill}<aside>${proof}${why}</aside>`, 'c2') : frame('오늘은 열 가지 매수 방법이 뽑은 종목이 없습니다', sub, '', proof) : list;
    const L = Z.map(([z, r], i) => line({...z, votes: r[1].length + '표'}, i, 'votes', (wide ? dots(r) : '') + r[3].join(', ')));
    if (Z.length) wide ? grid($('.fill', P), L, {rows: 10, min: 56, host: $('[data-pn]', P), memo: 'team'}) : pages($('.fill', P), L, 68, 1e9);
    return `<div class="tcs">${proof}${why}</div>`;
  };
  return {list, board, team, market, head, fresh, NAME, TONE, PART};
};
/* 성적표의 추세 시험: 못 박은 말마다 맞았는지, 확률표가 다른 나라에서도 맞았는지 */
const trendProof = (R, {sgn, frame}, wide) => {
  if (!R) return [];
  const p0 = v => Math.round(Math.abs(v) * 100) + '%', T = R.team, less = x => (Math.abs(x.cagr[1] - x.cagr[0]) * 100).toFixed(1), far = v => (Math.abs(v[0]) * 100).toFixed(1);
  const row = (ok, a, b) => `<li class="${ok}"><i>${{go: '✓', slow: '△', stop: '✕'}[ok]}</i><b>${a}</b><span>${b}</span></li>`;
  const list = `<ul class="vd vd2">${[
    ['go', '시장이 하락 추세면 절반으로 줄이기', `최대 하락 폭이 ${p0(R.switch.dd[0])}에서 ${p0(R.switch.dd[1])}로 줄었습니다. 대신 연 수익률은 ${less(R.switch)}%&NoBreak;포인트 낮아졌습니다.`],
    ['go', '조정이 시작되면 3분의 1 팔기', `최대 하락 폭이 ${p0(R.trim.dd[0])}에서 ${p0(R.trim.dd[1])}로 줄었습니다. 대신 연 수익률은 ${less(R.trim)}%&NoBreak;포인트 낮아졌습니다.`],
    ['go', '200일선 아래 3%까지 버티기', `50일선에서 파는 것보다 8개 시장 중 ${R.line.wins}곳에서 더 벌었습니다.`],
    ['go', '조정이 새 고점으로 끝날 확률', '화면에 적힌 확률은 실제 비율과 대체로 5%&NoBreak;포인트 안에서 맞았습니다.'],
    ['slow', '매수 투표에서 뽑힌 종목', `비슷하게 움직이는 다른 종목보다 매년 ${far(T.all)}%&NoBreak;포인트 더 벌었습니다. 최근 5년은 ${far(T.last5)}%&NoBreak;포인트로, 우연일 수 있습니다.`],
    ['stop', '매수 방법 하나로만 고른 종목', '다른 종목보다 더 번다고 볼 근거가 없었습니다.'],
    ['stop', '변곡점을 남보다 먼저 알기', `가장 빠른 신호도 바닥에서 ${Math.round(R.early.late)}거래일 뒤에 나왔습니다. 그때는 이미 상승 폭의 ${p0(R.early.gone)}가 지나간 뒤였습니다.`]].map(x => row(...x)).join('')}</ul>`;
  const N = {JP: '일본', HK: '홍콩', TW: '대만', IN: '인도', UK: '영국', EU: '유럽', AU: '호주', CA: '캐나다'}, bars = (w, h) => { const mx = Math.max(...Object.values(R.markets).flatMap(x => Object.values(x[w]).map(v => v[0]))), u = (v, c, l) => `<u class="${c}" style="width:${Math.max(0, v / mx * 100)}%" title="${l}"></u><em>${sgn(v * 100)}</em>`;
    return `<div><h2>${h}</h2><ul class="tri">${Object.entries(R.markets).map(([k, x]) => `<li><b>${N[k]}</b><div>${u(x[w].team[0], 'a', '매수 투표')}${u(x[w].any[0], 'b', '아무 종목')}${u(x[w].index[0], 'c', '지수')}</div></li>`).join('')}</ul></div>` };
  const lg = `<p class="lg"><span><i class="a"></i>매수 투표에서 뽑힌 종목</span><span><i class="b"></i>같은 날 아무 종목</span><span><i class="c"></i>지수</span></p>`, note = `<p class="sub gap">연간 수익률입니다. 사라진 회사가 빠져 있어 종목 수익률이 지수보다 높게 나옵니다. 지수 말고 '아무 종목'과 비교하세요.</p>`;
  const h1 = '<h2>추세 규칙을 따르면 얻는 것과 잃는 것</h2>', strip = s => s.replace(/<\/?p[^>]*>/g, '');
  return wide ? [['추세 규칙', frame('추세 규칙을 따르면 얻는 것과 잃는 것', '과거 기록으로 시험한 결과입니다. ✓는 도움이 됐고, △는 우연일 수 있고, ✕는 근거가 없었습니다.', '', list)], ['매수 투표', frame('매수 투표에서 뽑힌 종목의 연간 수익률', strip(note).replace('연간 수익률입니다. ', ''), lg, bars('all', '전체 기간') + bars('last5', '최근 5년'), 'c2')]]
    : [['추세 규칙', h1 + list], ['매수 투표', lg + bars('all', '전체 기간')], ['최근 5년', lg + bars('last5', '최근 5년')]];
};
