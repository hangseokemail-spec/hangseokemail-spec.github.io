/* 성적표. 탭마다 한 화면. 문장 속 숫자와 합격 판정은 모두 stats.json과 score.json에서 온다. 결과가 나쁘면 문장도 그렇게 바뀐다. */
const proofTabs = (P, p0, frame, EV) => {
  const m = Math.max(P.base_drop, ...[...P.buy, ...P.sell].map(x => x.drop)), W = {90: '90점 이상', 80: '80점대', 70: '70점대', 40: '40~69점', 15: '15~39점', 0: '15점 아래', 20: '20~39점'};
  const bars = (g, c, w) => g.map(x => `<li class="on ${c(x)}"><span>${w[x.lo]}</span><u style="width:${x.drop / m * 100}%"></u><em>${p0(x.drop)}</em></li>`).join('');
  const top = EV?.exam?.find(x => x.name === '지금 점수 상위'), b = P.buy, s = P.sell, ym = d => `${d.slice(0, 4)}년 ${+d.slice(5, 7)}월`;
  const one = `<div><h2>사는 점수가 높으면 손실이 작았나: 일정하지 않음</h2><h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bars(b, x => x.lo >= 70 ? 'go' : x.lo >= 40 ? 'slow' : 'stop', W)}<li><span>전체</span><u style="width:${P.base_drop / m * 100}%"></u><em>${p0(P.base_drop)}</em></li></ul>
  <p class="sub gap">"BUY" 안에서는 분명히 그랬습니다. BUY라도 70점대는 변동성이 커서 전체보다 자주 크게 빠졌습니다. "위험"에는 원래 변동성이 작은 회사가 섞여 있어 15~39점의 급락 비율이 전체보다 낮습니다.</p></div>`, two = `<div><h2>파는 점수가 높으면 더 빠졌나: 일정하지 않음</h2><h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bars(s, x => x.lo >= 70 ? 'stop' : 'go', {...W, 0: '20점 아래'})}<li><span>전체</span><u style="width:${P.base_drop / m * 100}%"></u><em>${p0(P.base_drop)}</em></li></ul>
  <p class="sub gap">팔 종목 안에서는 그랬습니다. 다만 석 달 뒤 오른 비율은 90점 이상이 ${p0(s[0].win)}, 전체 ${p0(P.base_win)}&NoBreak;로 비슷합니다.</p></div>`, h = '점수로는 급락도 상승도 잘 가려내지 못했습니다', rest = `급락이 걱정되면 점수보다 변동성을 보세요. 석 달 뒤 오른 비율은 90점 이상 ${p0(b[0].win)}, 전체 ${p0(P.base_win)}&NoBreak;입니다.${top ? ` 점수 상위 종목의 1년 수익은 전체 평균보다 ${Math.abs(top.ex[0] * 100).toFixed(1)}%&NoBreak;포인트 ${top.ex[0] < 0 ? '낮았습니다' : '높았습니다'}${top.ex[1] < 0 && top.ex[2] > 0 ? '. 우연일 수 있는 차이입니다' : ''}.` : ''} ${ym(P.start)}부터 ${ym(P.end)}까지 S&P&nbsp;500 회사의 기록입니다.`, end = `<p class="plain"><b>${h}.</b> ${rest}</p>`;
  return frame ? [['점수', frame(h, rest, '', one + two, 'c2')]] : [['사는 점수', one + end], ['파는 점수', two]];
};
/* 급락 비율: 출렁임 열 단계. 막대는 최근 5년, 가는 줄은 2018년부터 가장 좋았던 해와 나빴던 해 */
const riskTab = (K, p0, frame) => {
  if (!K) return [];
  const m = .4, X = v => v / m * 100;
  const bars = `<ul class="bars rk10">${K.rates.map((v, i) => `<li class="on ${v > K.base * 1.5 ? 'k2' : v > K.base ? 'k1' : 'k0'}"><span>${i ? i === 9 ? '10단계, 변동성 최고' : `${i + 1}단계` : '1단계, 변동성 최저'}</span><div><u style="width:${X(v)}%"></u><i style="left:${X(K.low_year[i])}%;width:${X(K.high_year[i] - K.low_year[i])}%"></i></div><em>${p0(v)}</em></li>`).join('')}</ul>`, h = '변동성이 큰 회사일수록 크게 빠졌습니다', say = `최근 60일 변동성으로 나눴습니다. BUY냐 위험이냐보다 이 차이가 더 컸습니다. 가는 선은 가장 좋았던 해와 가장 나빴던 해입니다. 2020년처럼 시장 전체가 무너지면 변동성이 작은 회사도 함께 빠졌습니다.`;
  return [['급락 위험', frame ? frame(h, `막대는 석 달 안에 20% 넘게 빠진 비율입니다. ${say}`, '', bars) : `<h2>${h}</h2><h3>석 달 안에 20% 넘게 빠진 비율</h3>${bars}<p class="plain"><b>변동성이 큰 종목은 적게 사세요.</b> ${say}</p>`]];
};
const record = (S, {sgn, p0, esc, frame, dots100}, wide) => {
  const st = S.states, B = st.buy, W = st.wait, X = st.avoid, A = S.all, T = S.trades, P = S.portfolio, H = S.per_stock, ok = S.passed;
  const n100 = v => Math.round(v * 100), pc = (v, d = 1) => sgn(v * 100, d), yy = s => s.slice(0, 4);
  const pp = v => sgn(v * 100, 1).replace('%', '%p'), chance = t => Math.abs(t) >= 2 ? '우연으로 보기 어렵습니다' : '우연일 수 있습니다';
  const bar = (label, v, max, cls) => `<li class="${cls ? 'on ' + cls : ''}"><span>${label}</span><u style="width:${v / max * 100}%"></u><em>${p0(v)}</em></li>`;
  const four = (k, max) => bar('BUY', B[k], max, 'go') + bar('HOLD, 평균선 위', W[k], max, 'slow') + bar('HOLD, 평균선 아래', st.edge[k], max, 'slow') + bar('위험', X[k], max, 'stop') + bar('전체', A[k], max, '');
  const NAMES = {buy: 'BUY', golden: '골든크로스', macd: 'MACD 상향 교차', rsi30: 'RSI 30 회복', boll: '볼린저 하단 이탈', brk20: '20일 최고가 돌파', high52: '52주 최고가', high52vol: '52주 최고가와 거래량', x200: '200일 평균 돌파'};
  const list = [['buy', B], ...Object.entries(S.classic)].filter(([k]) => NAMES[k]).sort((a, b) => b[1].ex20 - a[1].ex20), mx = Math.max(...list.map(([, v]) => Math.abs(v.ex20)));
  const dv = ([k, v]) => { const w = Math.abs(v.ex20) / mx * 50; return `<li class="${k === 'buy' ? 'on' : ''}"><span>${NAMES[k]}</span><div class="ax"><u class="${v.ex20 < 0 ? 'neg' : 'pos'}" style="width:${w}%;left:${v.ex20 < 0 ? 50 - w : 50}%"></u></div><em>${pc(v.ex20, 2)}</em></li>` };
  const head = ok.drop ? `석 달 안에 20% 넘게 빠진 종목이 "BUY"는 100곳 중 ${n100(B.drop20)}곳, "위험"은 ${n100(X.drop20)}곳이었습니다.` : '이 신호는 마지막 시험에서 크게 빠질 구간을 뚜렷하게 가려내지 못했습니다.';
  const sig = `<div class="two"><div><h2>석 달 안에 20% 넘게 빠진 비율</h2><ul class="bars">${four('drop20', .5)}</ul></div><div><h2>석 달 뒤 오른 비율</h2><ul class="bars">${four('win60', 1)}</ul></div></div><p class="sub gap">${esc(S.period)}, 미국 ${S.stocks.toLocaleString()}종목. 왼쪽 막대는 끝이 50%, 오른쪽은 100%입니다.</p>`;
  const Y20 = '2020년 폭락 때는 반대였습니다. S&P&nbsp;500 회사 가운데 "BUY"는 100곳 중 28곳, "위험"은 16곳이 그만큼 빠졌습니다. 시장이 갑자기 무너지면 이 신호로는 피하지 못합니다.';   // research/by_year.json
  const lim = `<li>실적 발표나 소송처럼 하룻밤 새 가격이 급변하는 일은 미리 알 수 없습니다.</li><li>바닥이나 고점이 언제인지 맞히지 못합니다. 골든크로스 같은 널리 쓰는 신호도 마찬가지였습니다.</li><li>"BUY" 종목을 고르게 담으면 연 ${pc(P.rule.ret)}, 아무 종목이나 고르게 담으면 연 ${pc(P.equal_weight.ret)}&NoBreak;였습니다. 가장 크게 빠졌을 때는 ${p0(-P.rule.mdd)}와 ${p0(-P.equal_weight.mdd)}&NoBreak;입니다.</li><li>파산하거나 인수돼 사라진 회사가 빠져 있어, 실제로는 이보다 나쁠 수 있습니다. 투자 결정과 책임은 본인에게 있습니다.</li>`;
  const can = `오를 종목을 맞히는 능력은 ${ok.gain ? '작지만 있었습니다' : '확인되지 않았습니다'}. "BUY"일 때 사서 석 달 뒤 오른 비율은 ${p0(B.win60)}, 아무 때나 산 비율은 ${p0(A.win60)}&NoBreak;입니다.`, mean = '"BUY"는 곧 오른다는 뜻이 아니라, 지금은 크게 다칠 자리가 아니라는 뜻입니다.';
  const other = `신호 다음 날 사서 20거래일 뒤, 같은 날 전체 종목의 평균보다 얼마나 더 벌었는지입니다. "BUY"의 차이는 ${chance(B.t20)}.`, zero = -T.avg_loss / (T.avg_win - T.avg_loss) * 100, gain = (l, v, c) => `<li class="on ${c}"><span>${l}</span><div class="ax" style="--z:${zero}%"><u style="left:${v < 0 ? zero * (1 - v / T.avg_loss) : zero}%;width:${Math.abs(v) / (T.avg_win - T.avg_loss) * 100}%"></u></div><em>${pc(v)}</em></li>`, low = `<ul class="bars">${bar('규칙대로 했을 때 최대 하락', -H.rule[1], 1, 'k2')}${bar('계속 보유했을 때', -H.hold[1], 1, '')}</ul>`, lowSay = `종목 하나씩 비교한 중간값입니다. 수익을 늘리는 장치가 아니라 손실의 크기를 정하는 장치입니다. 그냥 보유했을 때보다 더 번 종목은 ${p0(H.better_cagr)}&NoBreak;입니다.`;
  if (wide) return [
    ['요약', frame(head, `${esc(S.period)}, 미국 ${S.stocks.toLocaleString()}종목의 기록입니다. 아래 왼쪽 막대는 끝이 50%, 오른쪽은 100%입니다.`, '', `<section><h2>이 답이 뜻하는 것</h2><ul class="lim"><li>${can}</li><li>${mean}</li><li>${Y20}</li></ul></section><section><h2>믿기 전에 알아 둘 것</h2><ul class="lim">${lim}</ul></section><section><h2>석 달 안에 20% 넘게 빠진 비율</h2><ul class="bars">${four('drop20', .5)}</ul></section><section><h2>석 달 뒤 오른 비율</h2><ul class="bars">${four('win60', 1)}</ul></section>`, 'q4')],
    ['다른 신호', frame('널리 쓰는 신호와 비교하면', other, '<p class="lg"><span>◀ 평균보다 덜 벌었음</span><span>더 벌었음 ▶</span></p>', `<ul class="bars div">${list.map(dv).join('')}</ul>`)],
    ['매매', frame('사서 파는 가격까지 들고 가면', `거래 ${T.n.toLocaleString()}번, 평균 ${Math.round(T.hold_days)}거래일 보유했습니다. ${lowSay}`, '', `<section><h2>이익으로 끝난 거래, 100번 중 ${n100(T.win)}번</h2>${dots100(T.win, 'go', innerHeight >= 1150 ? 10 : 20)}</section><section><h2>거래 한 번에 번 돈과 잃은 돈의 평균</h2><ul class="bars pm">${gain('이익일 때', T.avg_win, 'go')}${gain('손실일 때', T.avg_loss, 'stop')}${gain('모두 합쳐', T.mean, 'k2')}</ul></section><section><h2>가장 크게 빠졌을 때</h2>${low}</section><section><h2>연 수익이 더 높았던 쪽</h2><ul class="bars">${bar('파는 가격에서 판 쪽', H.better_cagr, 1, 'k2')}${bar('그냥 보유한 쪽', 1 - H.better_cagr, 1, '')}</ul></section>`, 'q4 trd')]];
  return [
    ['요약', `<div class="two sumup"><div><h1>${head}</h1><p class="lead">오를 종목을 맞히는 능력은 ${ok.gain ? '작지만 있었습니다' : '확인되지 않았습니다'}. "BUY"일 때 사서 석 달 뒤 오른 비율은 ${p0(B.win60)}, 아무 때나 산 비율은 ${p0(A.win60)}&NoBreak;입니다. "BUY"는 곧 오른다는 뜻이 아니라, 지금은 크게 다칠 자리가 아니라는 뜻입니다.</p><p class="lead">${Y20}</p></div></div>`],
    ['알아 둘 것', `<h2>믿기 전에 알아 둘 것</h2><ul class="lim">${lim}</ul>`],
    ['신호', sig],
    ['다른 신호', `<h2>널리 쓰는 신호와 비교하면</h2><ul class="bars div">${list.map(dv).join('')}</ul><p class="sub gap">신호 다음 날 사서 20거래일 뒤, 같은 날 전체 종목의 평균보다 얼마나 더 벌었는지입니다. "BUY"의 차이는 ${chance(B.t20)}.</p>`],
    ['매매', `<div class="two trd"><div><h2>사서 파는 가격까지 들고 가면</h2><table><tbody><tr><td>거래 수</td><td>${T.n.toLocaleString()}번</td></tr><tr><td>이익으로 끝난 거래</td><td>${p0(T.win)}</td></tr><tr><td>이익일 때 평균</td><td>${pc(T.avg_win)}</td></tr><tr><td>손실일 때 평균</td><td>${pc(T.avg_loss)}</td></tr><tr><td>한 번 평균</td><td>${pc(T.mean)}</td></tr><tr><td>보유 기간 평균</td><td>${Math.round(T.hold_days)}거래일</td></tr></tbody></table></div>
      <div><h2>파는 가격이 하는 일</h2><ul class="bars">${bar('규칙대로 했을 때 최대 하락', -H.rule[1], 1, 'k2')}${bar('계속 보유했을 때', -H.hold[1], 1, '')}</ul><p class="sub gap">종목 하나씩 비교한 중간값입니다. 수익을 늘리는 장치가 아니라 손실의 크기를 정하는 장치입니다. 연 수익이 그냥 보유했을 때보다 높았던 종목은 ${p0(H.better_cagr)}&NoBreak;뿐입니다.</p></div></div>`]
  ];
};
