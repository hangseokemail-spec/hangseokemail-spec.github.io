/* 성적표. 문장 속 숫자와 합격 판정은 모두 stats.json에서 온다. 결과가 나쁘면 문장도 그렇게 바뀐다. */
const record = (S, {sgn, p0, esc}) => {
  const st = S.states, B = st.buy, W = st.wait, X = st.avoid, A = S.all, T = S.trades, P = S.portfolio, H = S.per_stock, ok = S.passed;
  const n100 = v => Math.round(v * 100), pc = (v, d = 1) => sgn(v * 100, d), yy = s => s.slice(0, 4);
  const pp = v => sgn(v * 100, 1).replace('%', '%p'), chance = t => Math.abs(t) >= 2 ? '우연으로 보기 어렵습니다' : '우연일 수 있습니다';
  const bar = (label, v, max, cls) => `<li class="${cls ? 'on ' + cls : ''}"><span>${label}</span><u style="width:${v / max * 100}%"></u><em>${p0(v)}</em></li>`;
  const four = (k, max) => bar('초록불', B[k], max, 'go') + bar('노란불, 평균선 위', W[k], max, 'slow') + bar('노란불, 평균선 아래', st.edge[k], max, 'slow') + bar('빨간불', X[k], max, 'stop') + bar('전체', A[k], max, '');
  const NAMES = {buy: '초록불', golden: '골든크로스', macd: 'MACD 상향 교차', rsi30: 'RSI 30 회복', boll: '볼린저 하단 이탈', brk20: '20일 최고가 돌파', high52: '52주 최고가', high52vol: '52주 최고가와 거래량', x200: '200일 평균 돌파'};
  const all = [['buy', B], ...Object.entries(S.classic)].filter(([k]) => NAMES[k]);
  const list = all.slice().sort((a, b) => b[1].ex20 - a[1].ex20), mx = Math.max(...list.map(([, v]) => Math.abs(v.ex20)));
  const dv = ([k, v]) => { const w = Math.abs(v.ex20) / mx * 50; return `<li class="${k === 'buy' ? 'on' : ''}"><span>${NAMES[k]}</span><div class="ax"><u class="${v.ex20 < 0 ? 'neg' : 'pos'}" style="width:${w}%;left:${v.ex20 < 0 ? 50 - w : 50}%"></u></div><em>${pc(v.ex20, 2)}</em></li>` };
  const g = S.buy_vs_wait['20'], mark = v => v ? '<b class="ok">통과</b>' : '<b class="no">떨어짐</b>';
  const head = ok.drop ? `석 달 안에 20% 넘게 빠진 종목이 초록불은 100곳 중 ${n100(B.drop20)}곳, 빨간불은 ${n100(X.drop20)}곳이었습니다.` : '이 신호는 마지막 시험에서 크게 빠질 자리를 뚜렷하게 가르지 못했습니다.';
  return `<section class="score">${S.sealed ? '' : '<p class="tmp">마지막 시험 전의 임시 숫자입니다.</p>'}<h1>${head}</h1>
  <p>오를 종목을 맞히는 힘은 ${ok.gain ? '작지만 있었습니다' : '확인되지 않았습니다'}. 초록불에 사서 석 달 뒤 오른 비율은 ${p0(B.win60)}, 아무 때나 산 비율은 ${p0(A.win60)}입니다. 그래서 이 앱의 초록불은 '곧 오른다'가 아니라 '지금은 크게 다칠 자리가 아니다'라는 뜻입니다.</p>
  <div class="figs"><div><b>${S.stocks.toLocaleString()}</b>미국 종목</div><div><b>${yy(S.start)}~${yy(S.end)}</b>규칙을 굳힌 뒤 한 번만 연 기간</div><div><b>${n100(B.share ?? 0)}%</b>초록불이 켜져 있던 비율</div><div><b>${(S.cost * 100).toFixed(1)}%</b>사고팔 때마다 뺀 비용</div></div></section>
  <section class="wrap two"><div><h2>석 달 안에 20% 넘게 빠진 비율</h2><ul class="bars">${four('drop20', .5)}</ul><p class="sub gap">막대 전체 길이가 50%입니다.</p></div><div><h2>석 달 뒤 오른 비율</h2><ul class="bars">${four('win60', 1)}</ul><p class="sub gap">막대 전체 길이가 100%입니다.</p></div></section>
  <section class="wrap"><h2>미리 정해 둔 세 가지 시험</h2><div class="scroll"><table class="exam"><thead><tr><th>시험</th>${S.periods.map(p => `<th>${yy(p.start)}~${yy(p.end)}</th>`).join('')}</tr></thead><tbody>
  <tr><td>초록불이 같은 날의 다른 종목보다 크게 빠지는 일이 적다</td>${S.periods.map(p => `<td>${mark(p.passed.drop)}</td>`).join('')}</tr>
  <tr><td>종목마다 계산한 급락 확률이 위험한 순서를 맞힌다${ok.risk ? '' : ' (마지막에 떨어져 화면에서 뺐습니다)'}</td>${S.periods.map(p => `<td>${mark(p.passed.risk)}</td>`).join('')}</tr>
  <tr><td>초록불이 평균선 위 노란불보다 20거래일 수익이 높다</td>${S.periods.map(p => `<td>${mark(p.passed.gain)}<br>${pp(p.gain20.diff)}</td>`).join('')}</tr></tbody></table></div>
  <p class="sub gap">첫 기간으로 규칙을 정했고, 둘째 기간에서 떨어진 조건 하나를 뺐고, 마지막 기간은 규칙을 굳힌 뒤 한 번만 열었습니다. 마지막 칸이 진짜 시험입니다.</p></section>
  <section class="wrap two"><div><h2>빼 버린 조건: 눌림을 기다려 사기</h2><p>오름세 종목이 며칠 짧게 떨어진 날을 골라 사면 ${yy(S.periods[0].start)}~${yy(S.periods[0].end)}년에는 열흘 뒤 ${pp(S.periods[0].dip10.diff)} 나았습니다. ${S.periods.slice(1).map(p => `${yy(p.start)}~${yy(p.end)}년에는 ${pp(p.dip10.diff)}였습니다`).join('. ')}. 왕복 비용 ${(S.cost * 100).toFixed(1)}%에도 못 미쳐서, 오름세 종목에 "더 떨어지면 사세요"라고 말하지 않습니다.</p></div>
  <div><h2>널리 쓰는 신호와 견주면</h2><ul class="bars div">${list.map(dv).join('')}</ul><p class="sub gap">신호 다음 날 사서 20거래일 뒤, 같은 날 전체 종목의 평균보다 더 번 폭입니다. 초록불의 차이는 ${chance(B.t20)}.</p></div></section>
  <section class="wrap two"><div><h2>사서 파는 선까지 들고 가면</h2><div class="scroll"><table><tbody><tr><td>거래 수</td><td>${T.n.toLocaleString()}번</td></tr><tr><td>이익으로 끝난 거래</td><td>${p0(T.win)}</td></tr><tr><td>이익일 때 평균</td><td>${pc(T.avg_win)}</td></tr><tr><td>손실일 때 평균</td><td>${pc(T.avg_loss)}</td></tr><tr><td>한 번 평균</td><td>${pc(T.mean)}</td></tr><tr><td>한가운데 거래</td><td>${pc(T.median)}</td></tr><tr><td>보유 기간 평균</td><td>${Math.round(T.hold_days)}거래일</td></tr></tbody></table></div><p class="sub gap">${T.win < .5 ? '절반 넘게 작은 손실로 끝나고, 드문 큰 이익이 나머지를 메웁니다. 몇 번 연달아 잃는 것이 보통입니다.' : ''}</p></div>
  <div><h2>파는 선이 하는 일</h2><ul class="bars">${bar('규칙대로 했을 때 최대 하락', -H.rule[1], 1, 'go')}${bar('계속 들고 있었을 때', -H.hold[1], 1, '')}</ul><p class="sub gap">종목 하나씩 비교한 가운데 값입니다. 파는 선은 수익을 늘리는 장치가 아니라 손실의 크기를 정하는 장치입니다. 연 수익이 그냥 보유보다 나았던 종목은 ${p0(H.better_cagr)}뿐입니다.</p></div></section>
  <section class="wrap two"><div><h2>그래서 무엇에 쓰나</h2><ul class="lim"><li><b>쓸 수 있는 것.</b> 지금이 크게 다칠 자리인지 보기, 언제 팔지 미리 정해 두기, 더 떨어지기를 기다리느라 망설이지 않기.</li><li><b>쓸 수 없는 것.</b> 어느 종목이 더 오를지 고르기, 바닥이나 꼭대기 날짜 맞히기. 널리 쓰는 신호 여덟 가지와 기계 학습으로도 안 됐습니다.</li><li><b>앞으로의 성적.</b> 지난 자료는 다 썼으므로, 날마다 낸 판정을 그대로 남겨 두고 그 기록으로만 다시 채점합니다.</li></ul></div>
  <div><h2>믿기 전에 알아 둘 것</h2><ul class="lim"><li>${esc(S.bias)} 2017년에 거래가 많던 1,500곳 가운데 ${S.missing}곳은 인수되거나 사라져 자료가 없습니다.</li><li>초록불 종목을 한 바구니에 담으면 연 ${pc(P.rule.ret)}, 규칙 없이 고르게 담으면 연 ${pc(P.equal_weight.ret)}였습니다. 가장 크게 빠졌을 때는 ${p0(-P.rule.mdd)}와 ${p0(-P.equal_weight.mdd)}입니다.</li><li>실적 발표나 소송처럼 하룻밤에 가격이 뛰는 일은 차트로 미리 알 수 없습니다.</li><li>과거의 비율이 앞으로도 같다는 보장은 없습니다.</li></ul></div></section>`;
};
