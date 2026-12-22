/* 성적표. 탭마다 한 화면. 문장 속 숫자와 합격 판정은 모두 stats.json과 score.json에서 온다. 결과가 나쁘면 문장도 그렇게 바뀐다. */
const proofTabs = (P, p0, wide) => {
  const m = .5, W = {90: '90점 이상', 80: '80점대', 70: '70점대', 40: '40~69점', 15: '15~39점', 0: '15점 아래', 20: '20~39점'};
  const bars = (g, c, w) => g.map(x => `<li class="on ${c(x)}"><span>${w[x.lo]}</span><u style="width:${x.drop / m * 100}%"></u><em>${p0(x.drop)}</em></li>`).join('');
  const b = P.buy, s = P.sell, ym = d => `${d.slice(0, 4)}년 ${+d.slice(5, 7)}월`;
  const one = `<div><h2>사는 점수가 높으면 덜 다쳤나: 고르지 않음</h2><h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bars(b, x => x.lo >= 70 ? 'go' : x.lo >= 40 ? 'slow' : 'stop', W)}<li><span>전체</span><u style="width:${P.base_drop / m * 100}%"></u><em>${p0(P.base_drop)}</em></li></ul>
  <p class="sub gap">"사도 됨" 안에서는 분명히 그랬습니다. 사도 됨이라도 70점대는 움직임이 거칠어 전체보다 자주 크게 빠졌습니다. "팔 때"에는 원래 조용한 회사가 섞여 15~39점이 낮습니다.</p></div>`, two = `<div><h2>파는 점수가 높으면 더 빠졌나: 고르지 않음</h2><h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bars(s, x => x.lo >= 70 ? 'stop' : 'go', {...W, 0: '20점 아래'})}<li><span>전체</span><u style="width:${P.base_drop / m * 100}%"></u><em>${p0(P.base_drop)}</em></li></ul>
  <p class="sub gap">팔 종목 안에서는 그랬습니다. 다만 석 달 뒤 오른 비율은 90점 이상도 ${p0(s[0].win)}, 전체 ${p0(P.base_win)}로 비슷합니다.</p></div>`, end = `<p class="plain"><b>점수로는 급락도 오름도 잘 가려지지 않았습니다.</b> 점수대를 따라 급락이 고르게 줄지 않습니다. 급락은 출렁임으로 보는 편이 맞습니다. 석 달 뒤 오른 비율은 90점 이상 ${p0(b[0].win)}, 전체 ${p0(P.base_win)}입니다. ${ym(P.start)}부터 ${ym(P.end)}까지, 그날그날의 S&P 500 회사 가운데 점수표를 만들 때 쓰지 않은 절반으로 셌습니다.</p>`;
  return wide ? [['점수와 급락', `<div class="two">${one}${two}</div>${end}`]] : [['사는 점수', one + end], ['파는 점수', two]];
};
/* 급락 비율: 출렁임 열 단계. 막대는 최근 5년, 가는 줄은 2018년부터 가장 좋았던 해와 나빴던 해 */
const riskTab = (K, p0) => {
  if (!K) return [];
  const m = .4, X = v => v / m * 100;
  return [['출렁임과 급락', `<h2>많이 출렁이는 회사일수록 크게 빠졌습니다</h2><h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars rk10">${K.rates.map((v, i) => `<li class="on ${v > K.base * 1.5 ? 'stop' : v > K.base ? 'slow' : 'go'}"><span>${i ? i === 9 ? '10단계, 가장 거친' : `${i + 1}단계` : '1단계, 가장 조용한'}</span><div><u style="width:${X(v)}%"></u><i style="left:${X(K.low_year[i])}%;width:${X(K.high_year[i] - K.low_year[i])}%"></i></div><em>${p0(v)}</em></li>`).join('')}</ul>
  <p class="plain"><b>첫 화면 "급락 위험"의 근거입니다.</b> 그날 S&P 500 안에서 60일 동안 출렁인 정도를 열 단계로 나눠 셌습니다. 팔 때냐 사도 됨이냐로는 이만큼 갈리지 않았습니다. 가는 줄은 2018년부터 가장 나았던 해와 가장 나빴던 해입니다. 2020년처럼 시장이 통째로 무너지면 조용한 회사도 함께 빠졌습니다.</p>`]];
};
const recheckTab = (R, {esc}, wide) => {
  if (!R) return [];
  const p1 = v => (v * 100).toFixed(1) + '%', F = R.fresh, L = R.lights, C = R.score, g = (a, lo) => a.find(x => x.lo === lo).drop, m = .3;
  const bar = (l, v, c) => `<li class="${c ? 'on ' + c : ''}"><span>${l}</span><u style="width:${v / m * 100}%"></u><em>${p1(v)}</em></li>`;
  const fresh = `<div><h2>빠졌던 ${F.stocks}곳만 따로 본 새 시험</h2><h3>석 달 안에 20% 넘게 빠진 비율</h3><ul class="bars">${bar('사도 됨', F.states.buy, 'go')}${bar('기다리기', F.states.wait, 'slow')}${bar('팔 때', F.states.avoid, 'stop')}${bar('사는 점수 90점 이상', g(F.score.buy, 90), 'go')}${bar('사는 점수 70점대', g(F.score.buy, 70), 'slow')}${bar('파는 점수 90점 이상', g(F.score.sell, 90), 'stop')}</ul>
  <p class="sub gap">한 번도 본 적 없는 종목에서도 크게 다칠 자리를 갈랐습니다. 신호는 2018년부터, 점수는 2021년 12월부터입니다. 지금 지수에 든 큰 회사들이라 전체가 덜 빠졌습니다.</p></div>`;
  const row = (l, a, b) => `<tr><td>${l}</td><td>${a}</td><td>${b}</td></tr>`, sg = v => `${v > 0 ? '+' : '−'}${p1(Math.abs(v))}`, X = R.rules;
  const both = `<div><h2>같은 규칙의 숫자, 전과 후</h2><table><thead><tr><th>크게 빠진 비율</th><th>빠진 자료</th><th>채운 자료</th></tr></thead><tbody>${row('사도 됨', p1(L.before.buy), p1(L.after.buy))}${row('팔 때', p1(L.before.avoid), p1(L.after.avoid))}${row('사는 점수 90점 이상', p1(g(C.before.buy, 90)), p1(g(C.after.buy, 90)))}${row('파는 점수 90점 이상', p1(g(C.before.sell, 90)), p1(g(C.after.sell, 90)))}</tbody></table>
  <table class="gap"><thead><tr><th>졸업 시험, 1년 초과 수익</th><th>빠진 자료</th><th>채운 자료</th></tr></thead><tbody>${['지금 챔피언', '열 규칙 연합', '예심 1등'].map(k => row(({'지금 챔피언': '지금 점수 상위', '열 규칙 연합': '열 방법의 연합'})[k] || k, sg(X.before[k].ex[0]), sg(X.after[k].ex[0]))).join('')}</tbody></table></div>`;
  const end = `<p class="plain"><b>결론은 그대로입니다.</b> 크게 다칠 자리를 피하는 힘은 다시 확인됐고, 더 오를 종목을 고르는 힘은 도전자들도 이번에 다시 떨어졌습니다. 시험에 쓴 자료에 S&P 500의 334곳이 빠져 있던 것을 찾아 12월 22일에 다시 쟀습니다. 다만 그사이 망하거나 인수된 회사의 자료는 아직 없어, 크게 빠진 비율이 실제보다 낮게 나왔을 수 있습니다.</p>`;
  return wide ? [['다시 확인', `<div class="two">${fresh}${both}</div>${end}`]] : [['다시 확인', fresh + end], ['전과 후', both]];
};
const record = (S, {sgn, p0, esc}, IX) => {
  const st = S.states, B = st.buy, W = st.wait, X = st.avoid, A = S.all, T = S.trades, P = S.portfolio, H = S.per_stock, ok = S.passed;
  const n100 = v => Math.round(v * 100), pc = (v, d = 1) => sgn(v * 100, d), yy = s => s.slice(0, 4);
  const pp = v => sgn(v * 100, 1).replace('%', '%p'), chance = t => Math.abs(t) >= 2 ? '우연으로 보기 어렵습니다' : '우연일 수 있습니다';
  const bar = (label, v, max, cls) => `<li class="${cls ? 'on ' + cls : ''}"><span>${label}</span><u style="width:${v / max * 100}%"></u><em>${p0(v)}</em></li>`;
  const four = (k, max) => bar('사도 됨', B[k], max, 'go') + bar('기다리기, 평균선 위', W[k], max, 'slow') + bar('기다리기, 평균선 아래', st.edge[k], max, 'slow') + bar('팔 때', X[k], max, 'stop') + bar('전체', A[k], max, '');
  const NAMES = {buy: '사도 됨', golden: '골든크로스', macd: 'MACD 상향 교차', rsi30: 'RSI 30 회복', boll: '볼린저 하단 이탈', brk20: '20일 최고가 돌파', high52: '52주 최고가', high52vol: '52주 최고가와 거래량', x200: '200일 평균 돌파'};
  const list = [['buy', B], ...Object.entries(S.classic)].filter(([k]) => NAMES[k]).sort((a, b) => b[1].ex20 - a[1].ex20), mx = Math.max(...list.map(([, v]) => Math.abs(v.ex20)));
  const dv = ([k, v]) => { const w = Math.abs(v.ex20) / mx * 50; return `<li class="${k === 'buy' ? 'on' : ''}"><span>${NAMES[k]}</span><div class="ax"><u class="${v.ex20 < 0 ? 'neg' : 'pos'}" style="width:${w}%;left:${v.ex20 < 0 ? 50 - w : 50}%"></u></div><em>${pc(v.ex20, 2)}</em></li>` };
  const mark = v => v ? '<b class="ok">통과</b>' : '<b class="no">떨어짐</b>';
  const head = ok.drop ? `석 달 안에 20% 넘게 빠진 종목이 "사도 됨"은 100곳 중 ${n100(B.drop20)}곳, "팔 때"는 ${n100(X.drop20)}곳이었습니다.` : '이 신호는 마지막 시험에서 크게 빠질 자리를 뚜렷하게 가르지 못했습니다.';
  return [
    ['요약', `<h1>${head}</h1><p class="lead">오를 종목을 맞히는 힘은 ${ok.gain ? '작지만 있었습니다' : '확인되지 않았습니다'}. "사도 됨"일 때 사서 석 달 뒤 오른 비율은 ${p0(B.win60)}, 아무 때나 산 비율은 ${p0(A.win60)}입니다. 그래서 "사도 됨"은 '곧 오른다'가 아니라 '지금은 크게 다칠 자리가 아니다'라는 뜻입니다.</p>
      <div class="figs"><div><b>${S.stocks.toLocaleString()}</b>미국 종목</div><div><b>${yy(S.start)}~${yy(S.end)}</b>규칙을 굳힌 뒤 한 번만 연 기간</div><div><b>${n100(B.share ?? 0)}%</b>"사도 됨"이던 비율</div><div><b>${(S.cost * 100).toFixed(1)}%</b>사고팔 때마다 뺀 비용</div></div>`],
    ['신호', `<div class="two"><div><h2>석 달 안에 20% 넘게 빠진 비율</h2><ul class="bars">${four('drop20', .5)}</ul></div><div><h2>석 달 뒤 오른 비율</h2><ul class="bars">${four('win60', 1)}</ul></div></div><p class="sub gap">${esc(S.period)}, 미국 ${S.stocks.toLocaleString()}종목. 왼쪽 막대는 끝이 50%, 오른쪽은 100%입니다.</p>`],
    ['시험', `<h2>미리 정해 둔 세 가지 시험</h2><table class="exam"><thead><tr><th>시험</th>${S.periods.map(p => `<th>${yy(p.start)}~${yy(p.end).slice(2)}</th>`).join('')}</tr></thead><tbody>
      <tr><td>"사도 됨"이 같은 날의 다른 종목보다 크게 빠지는 일이 적다</td>${S.periods.map(p => `<td>${mark(p.passed.drop)}</td>`).join('')}</tr>
      <tr><td>종목마다 계산한 급락 확률이 위험한 순서를 맞힌다</td>${S.periods.map(p => `<td>${mark(p.passed.risk)}</td>`).join('')}</tr>
      <tr><td>"사도 됨"이 평균선 위 기다리기보다 20거래일 수익이 높다</td>${S.periods.map(p => `<td>${mark(p.passed.gain)}<br>${pp(p.gain20.diff)}</td>`).join('')}</tr></tbody></table>
      <p class="sub gap">첫 기간으로 규칙을 정했고, 둘째 기간에서 떨어진 조건 하나를 뺐고, 마지막 기간은 규칙을 굳힌 뒤 한 번만 열었습니다. 마지막 칸이 진짜 시험입니다.</p>`],
    ['다른 신호', `<h2>널리 쓰는 신호와 견주면</h2><ul class="bars div">${list.map(dv).join('')}</ul><p class="sub gap">신호 다음 날 사서 20거래일 뒤, 같은 날 전체 종목의 평균보다 더 번 폭입니다. "사도 됨"의 차이는 ${chance(B.t20)}.</p>`],
    ['매매', `<div class="two"><div><h2>사서 파는 선까지 들고 가면</h2><table><tbody><tr><td>거래 수</td><td>${T.n.toLocaleString()}번</td></tr><tr><td>이익으로 끝난 거래</td><td>${p0(T.win)}</td></tr><tr><td>이익일 때 평균</td><td>${pc(T.avg_win)}</td></tr><tr><td>손실일 때 평균</td><td>${pc(T.avg_loss)}</td></tr><tr><td>한 번 평균</td><td>${pc(T.mean)}</td></tr><tr><td>보유 기간 평균</td><td>${Math.round(T.hold_days)}거래일</td></tr></tbody></table></div>
      <div><h2>파는 선이 하는 일</h2><ul class="bars">${bar('규칙대로 했을 때 최대 하락', -H.rule[1], 1, 'go')}${bar('계속 들고 있었을 때', -H.hold[1], 1, '')}</ul><p class="sub gap">종목 하나씩 비교한 가운데 값입니다. 수익을 늘리는 장치가 아니라 손실의 크기를 정하는 장치입니다. 연 수익이 그냥 보유보다 나았던 종목은 ${p0(H.better_cagr)}뿐입니다.</p></div></div>`],
    ['주의', `<h2>믿기 전에 알아 둘 것</h2><ul class="lim"><li>차트로만 판단합니다. 실적 발표나 소송처럼 하룻밤에 가격이 뛰는 일은 미리 알 수 없습니다.</li><li>어느 종목이 더 오를지, 바닥이나 꼭대기가 언제인지는 맞히지 못합니다. 널리 쓰는 신호 여덟 가지와 기계 학습으로도 안 됐습니다.</li><li>${esc(S.bias)} 2017년에 거래가 많던 1,500곳 가운데 ${S.missing}곳쯤은 그 뒤 사라지거나 팔려 자료가 없습니다.</li><li>"사도 됨" 종목을 한 바구니에 담으면 연 ${pc(P.rule.ret)}, 규칙 없이 고르게 담으면 연 ${pc(P.equal_weight.ret)}였습니다. 가장 크게 빠졌을 때는 ${p0(-P.rule.mdd)}와 ${p0(-P.equal_weight.mdd)}입니다.</li><li>날마다 낸 판정을 남겨 두고 그 기록으로 다시 채점합니다. 투자 결정과 책임은 본인에게 있습니다.</li></ul>`]];
};
