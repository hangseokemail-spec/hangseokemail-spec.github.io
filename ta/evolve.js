/* 진화: 지표들의 경쟁 기록. 숫자는 모두 evo/book.json에서 온다. */
const HOW = {문: '통과 조건', '항 넣기': '지표 더하기', '항 빼기': '지표 빼기', 무게: '지표 무게', 기간: '지표 기간', 장세: '쓰는 장세', '살 비율': '살 종목 수', 무작위: '무작위로 태어남', 교차: '두 부모 섞기'};
const evolveTabs = (E, {esc}, wide) => {
  if (!E) return [];
  const n = v => v.toLocaleString(), mid = a => [...a].sort((x, y) => x - y)[a.length >> 1];
  const all = [...Object.values(E.arms).flatMap(x => x.skill), ...E.fake.A], lo = Math.min(...all) - .08, hi = Math.max(...all) + .08, x = v => (v - lo) / (hi - lo) * 100;
  const row = (name, a, cls = '') => !a.length ? '' : `<li class="${cls}"><span>${name}</span><div class="strip">${a.map(v => `<i style="left:${x(v)}%"></i>`).join('')}<b style="left:${x(mid(a))}%"></b></div><em>${mid(a).toFixed(2)}</em></li>`;
  const order = Object.entries(E.arms), lucky = E.fake.pA > .05;
  const race = `<div><h2>어떤 방식이 강한 규칙을 낳았나</h2><h3>번식에 쓰지 않은 종목에서 전체 평균보다 번 정도(흔들림으로 나눈 값)</h3><ul class="dots">${order.map(([k, a]) => row(a.name, a.skill, k === 'map' ? 'go' : '')).join('')}${row('지표가 아무것도 모르는 가짜 세계', E.fake.A, 'fk')}</ul>
  <p class="sub gap">점 하나가 규칙 3만 개를 겨룬 경기 한 판이고 세로선이 가운데 값입니다. 가짜 세계는 업종과 크기와 흔들림이 비슷한 종목끼리 결과를 바꿔 놓은 곳입니다. ${lucky ? `진짜 세계의 진화가 가짜 세계를 뚜렷이 넘지 못했습니다. 규칙들이 번 것은 대부분 업종과 크기와 흔들림에서 나왔고, 차트 모양이 더해 준 몫은 확인되지 않았습니다.` : `진짜 세계의 진화가 가짜 세계를 뚜렷이 넘었습니다.`}</p></div>`;
  const L = E.line?.steps || [], step = L.filter((_, i) => i === 0 || i >= L.length - 6), m = Math.max(...L.map(s => s.fit), .1);
  const tree = `<div><h2>대표 도전자의 족보</h2><h3>${E.line?.depth || 0}대를 거치며 앞선 조상을 넘어선 자손들</h3><ul class="bars kin">${step.map((s, i) => `<li class="${i === step.length - 1 ? 'on go' : ''}"><span>${s.gen}세대 ${esc(HOW[s.how.split('·')[0]] || s.how.split('·')[0])}</span><u style="width:${Math.max(0, s.fit) / m * 100}%"></u><em>${s.fit.toFixed(2)}</em></li>`).join('')}</ul>
  <p class="sub gap">막대는 번식장에서 받은 점수입니다. 조금씩 바뀐 자손 가운데 살아남은 것만 부모가 되어 이만큼 쌓였습니다.</p></div>`;
  const pc = v => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v * 100).toFixed(1)}%`, X = E.exam || [];
  const say = `<p class="plain"><b>${X.length ? '지금 기준을 그대로 둡니다.' : '졸업 시험을 기다리는 중입니다.'}</b> 지금까지 지표 ${E.genes}개로 규칙 ${n(E.tried)}개를 겨뤘습니다.${X.length ? ' 이번 탐색 범위와 검증 기간에서는 더 낫다고 입증된 규칙을 찾지 못했습니다.' : ''}</p>`;
  const exam = X.length ? [['졸업 시험', `<h2>떼어 둔 종목과 기간에서 한 번만 본 시험</h2><table class="exam"><thead><tr><th>살 때</th><th>전체 평균 대비 1년</th><th class="wd">그럴 법한 범위</th><th>크게 빠진 비율</th></tr></thead><tbody>${X.map(r => `<tr><td>${r.name}</td><td>${pc(r.ex[0])}</td><td class="wd">${pc(r.ex[1])} ~ ${pc(r.ex[2])}</td><td>${(r.crash * 100).toFixed(1)}%</td></tr>`).join('')}<tr><td>같은 날 전체</td><td>0%</td><td class="wd"></td><td>${(E.all * 100).toFixed(1)}%</td></tr></tbody></table>
  <p class="sub gap">2025년 4월부터 2026년 12월까지, 번식에 쓰지 않은 절반의 종목입니다. 크게 빠진 비율은 석 달 안에 20% 넘게 내린 비율입니다. 도전자는 지금 기준보다 덜 뒤졌지만 전체 평균을 넘지 못해 떨어졌습니다. 지금 점수 상위는 가장 덜 다쳤지만 수익은 가장 뒤졌습니다.</p>
  <p class="plain"><b>파는 규칙의 도전자도 떨어졌습니다.</b> 손실은 평균 ${(E.sell.depth[0] * 100).toFixed(1)}%포인트 얕았지만 여섯 달 수익이 ${(-E.sell.gain[0] * 100).toFixed(1)}%포인트 줄었습니다. 그래서 파는 선은 200일 평균의 97% 그대로입니다.</p>`]] : [];
  const log = (E.changes || []).slice(0, wide ? 9 : 3).map(c => `<tr><td>${esc(c.d)}</td><td>${esc(c.what)}</td><td>${esc(c.why)}</td></tr>`).join('');
  const hist = ['바뀐 기록', `<h2>기준이 언제 무엇 때문에 바뀌었나</h2><table class="hist"><thead><tr><th>날짜</th><th>바뀐 것</th><th>이유</th></tr></thead><tbody>${log}</tbody></table>`];
  return wide ? [['진화', `<div class="two">${race}${tree}</div>${say}`], ...exam, hist] : [['진화', race + say], ['족보', tree], ...exam, hist];
};
