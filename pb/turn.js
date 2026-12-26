window.Turn = (() => {
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const usd = v => v == null ? '' : '$' + (v < 1000 ? v.toFixed(2) : Math.round(v).toLocaleString('en-US'));
const pc = v => Math.round(v * 100) + '%', pt = v => Math.round(v), day = s => { const [, m, d] = s.split('-'); return `${+m}월 ${+d}일` };
const SAY = {buy: '사세요', wait: '기다리세요', avoid: '사지 마세요', sell: '파세요', trim: '일부만 파세요', hold: '계속 가져가세요', check: '확인 중'};
const COLOR = Object.fromEntries(Object.entries(SAY).map(([k, v]) => [v, k])), chip = a => `<mark class="${a}">${SAY[a]}</mark>`, say = s => esc(s).replace(/&quot;(.+?)&quot;/g, (m, w) => COLOR[w] ? chip(COLOR[w]) : m);
const odds = p => p < .01 ? '100번 중 1번이 안 됨' : `100번 중 ${pt(p * 100)}번`, far = (g, hit) => hit ? `지금 이미 이보다 ${hit === '위' ? '높음' : '낮음'}` : (Math.abs(g) * 100).toFixed(1) == 0 ? '지금 주가와 거의 같음' : g >= 2 ? `지금의 ${(g + 1).toFixed(1)}배` : `지금보다 ${(Math.abs(g) * 100).toFixed(1)}% ${g > 0 ? '높은' : '낮은'} 가격`;
/* 답이 바뀌는 때(12/24 석스님 "무엇을 전달하는지 와닿지 않아", 페이블과 아스트라가 한 안씩 내고 서로 반박해 정함):
   한 줄에 무슨 일이 생기면, 답이 무엇으로 바뀌고, 그때 무엇을 하는지만 적는다. 답이 바뀌지 않는 차트 선은 처음 보는 사람을 헷갈리게 해 뺐다(차트 칸에 있다).
   과거에 닿은 비율은 앞날의 확률로 읽히므로 줄에 두지 않고 눌러야 보인다 */
const DO = {buy: '그때 사면 됩니다.', wait: '새로 사지 말고 기다리세요.', avoid: '살 계획을 접으세요.', hold: '팔지 말고 그대로 두세요.', trim: '갖고 있는 주식의 일부를 파세요.', check: '답을 다시 낼 때까지 이 앱만 보고 팔지 마세요.', sell: '갖고 있는 주식을 모두 파세요.'};
const STAY = {buy: '주가가 내려도 사도 된다는 답은 그대로입니다. 다음 일이 생기면 바뀝니다.', wait: '다음 일이 생기기 전까지는 새로 사지 않고 기다립니다.', avoid: '다음 일이 생기기 전까지는 사지 않습니다.', hold: '다음 일이 생기기 전까지는 팔지 않고 갖고 있습니다.', trim: '다음 일이 생기기 전까지는 일부만 파는 답이 그대로입니다.', sell: '다음 일이 생기기 전까지는 모두 파는 답이 그대로입니다.'};
const shut = (v, up, end = '면') => `주가가 $${v}보다 ${up === '위' ? '비싸지' : '싸지'}${end}`;
const AI = /, 두 AI가 어닝콜을 읽고 모두 탄탄하다고 보면/, brief = s => s.replace(AI, ', 두 AI도 탄탄한 회사라고 하면');
/* 실적 조건은 [쉬운 말, 숫자]로 푼다. 이익률은 "100달러어치 팔아 남기는 이익"이라고 말한다(이 회사 화면을 처음 본 AI가 이익률 줄에서 막혔다) */
const plain = o => {
  const s = o.what.replace(AI, ''), ai = AI.test(o.what) ? ', 두 AI도 탄탄한 회사라고 하면' : '', n = s.match(/([\d.]+)%/)?.[1], was = String(o.now).replace('%', ''), end = t => ai ? t.replace(/으면$/, '고').replace(/면$/, '고') + ai : t;
  if (/^지난 4분기 이익률이 .+치솟으면/.test(s)) return [end('이익이 반짝 치솟으면'), `오래가지 않을 이익으로 봅니다. 지난 1년에 100달러어치 팔아 ${n}달러 넘게 남길 때, 지금 ${was}달러`];
  if (/^5년 뒤 이익률 추정이/.test(s)) { const up = /위로/.test(s); return [end(`앱의 이익 추정이 ${up ? '높아' : '낮아'}지면`), `5년 뒤 100달러어치 팔아 남길 이익의 추정이 ${n}달러${up ? '를 넘을 때' : '보다 적을 때'}, 지금 ${was}달러`] }
  if (/^앞으로 5년 매출이/.test(s)) { const low = /미만/.test(s), cut = /줄 것/.test(s); return [end(low || cut ? '앱의 매출 추정이 낮아지면' : '앱의 매출 추정이 높아지면'), `앞으로 5년 매출 추정이 해마다 ${n}%${low ? '보다 덜 늘 때' : cut ? ' 넘게 줄 때' : ' 넘게 늘 때'}, 지금 ${o.now}${!low && !cut && n > 3 * parseFloat(was) ? '라서 당장은 어렵습니다' : ''}`] }
  return [end(s), /탈락/.test(o.now) ? '' : `지금 ${o.now}`];
};
const low = (r, o) => +(o.what.match(/주가[가도] ([\d,.]+)달러 아래/)?.[1] || '1e9').replace(/,/g, '') < r.px / 3, odd = r => !!r.odd;   // 살 가격이 주가의 3분의 1도 안 되는 회사
const turns = (r, x) => {                                  // 답을 바꾸는 줄만: 가격은 가까운 것부터, 그다음 실적
  const px = [], rep = [], seen = new Set(), add = (v, up, what, to, o) => { const k = up + Math.round(v * 10) / 10; if (!seen.has(k)) { seen.add(k); px.push({v, what, to, gap: v / r.px - 1, hit: o?.hit, p: o?.p}) } };
  for (const o of x.next || []) if (o.k === 'answer') { const m = o.what.match(/\$([\d,.]*\d) (위|아래)/), to = COLOR[o.then.match(/"(.+?)"/)?.[1]]; if (m && to) add(+m[1].replace(/,/g, ''), m[2], shut(m[1], m[2]), to, o) }
  for (const o of x.rep || []) {
    const m = o.what.match(/^주가가 ([\d,.]+)달러 아래로 내려오고, (.+)$/), t = o.what.match(/그때 주가가 ([\d,.]+)달러 위면$/);
    if (o.to === 'buy' && low(r, o)) rep.push({...o, more: /^주가가/.test(o.what) ? '' : o.what, what: `${/매년 (\d+)%씩 늘어야/.test(r.say[0]) ? `앞으로 5년 매출이 매년 ${RegExp.$1}% 넘게 늘 것으로 보이고` : '실적 추정이 지금보다 훨씬 좋아지고'}, 두 AI가 어닝콜을 읽고 모두 탄탄하다고 보면`, now: r.say[0].match(/추정은 (\d+%)/)?.[1] || '탈락'});   // 살 가격이 주가의 3분의 1도 안 되면 기다릴 가격처럼 적지 않는다(펀더멘털과 같은 기준)
    else if (m) { const v = +m[1].replace(/,/g, ''), near = (x.next || []).find(n => n.k === 'look' && n.gap < 0 && Math.abs(n.gap - (v / r.px - 1)) < .01); add(v, '아래', shut(near?.what.match(/\$([\d,.]*\d)/)?.[1] || m[1], '아래', '고') + ', ' + m[2], o.to, near) }
    else if (t) { const v = +t[1].replace(/,/g, ''), cut = px.some(q => q.to === o.to && Math.abs(q.v / v - 1) < .01); if (!cut) add(v, '위', shut(t[1], '위'), o.to) }   // 이 가격이면 매출이 줄지 않아도 같은 답이 된다(285곳 모두 확인)
    else rep.push(o);
  }
  return {px: px.sort((a, b) => Math.abs(a.gap) - Math.abs(b.gap)), rep};
};
const turn = (r, x, side) => {
  const {px, rep} = turns(r, x), d = (x.next || []).find(o => o.by), when = d ? `${day(d.by)}${/예상/.test(d.what) ? '(예상)' : ''} 실적 발표` : r.nq ? `${day(r.nq[0])} 실적 반영` : '다음 실적 발표';   // nq: 이미 나왔지만 아직 계산에 없는 실적
  const deep = o => { const m = o.what.match(/주가도 ([\d,.]+)달러 아래로/), g = m && +m[1].replace(/,/g, '') / r.px - 1; return m ? `. 주가 조건은 ${far(g)}${g < -.5 ? '이라 당장 기다릴 선은 아닙니다' : ''}` : '' };
  const line = (c, small, to, act) => `<div class="fl"><div><b>${c}</b>${small}</div><p>${chip(to)}<span>${act || DO[to]}</span></p></div>`;
  const ai = rep.filter(o => /^두 AI가/.test(o.what)), by = {}; rep.filter(o => !ai.includes(o)).forEach(o => (by[o.to] ||= []).push(o));
  const rows = [...ai.map(o => line(esc(o.what), '<small>클로드와 아스트라가 따로 읽습니다. 가격은 이미 맞습니다.</small>', o.to)),
    ...px.map((o, i) => line(esc(brief(px.slice(0, i).some(q => q.gap * o.gap > 0) ? o.what.replace('주가가 ', o.gap > 0 ? '더 올라 ' : '더 내려 ').replace('보다 ', '보다도 ') : o.what)), `<small>${far(o.gap, o.hit)}${o.hit ? ', 이대로 장이 끝나면 바뀝니다' : ''}${o.gap < -.5 ? '이라 당장 기다릴 선은 아닙니다' : ''}</small>`, o.to)),
    ...Object.entries(by).map(([to, L]) => L.length > 1 ? line(`${r.nq && !d ? `${day(r.nq[0])} 실적을 넣었을 때` : when + '에서'} 하나라도 맞으면`, `<ul>${L.map(o => { const [a, b] = plain(o); return `<li>${esc(a)}<small>${esc(b)}</small></li>` }).join('')}</ul>`, to) : line(esc(`${when} 뒤 ${plain(L[0])[0]}`), `<small>${esc(plain(L[0])[1])}${deep(L[0])}${L[0].more ? `${/탈락/.test(L[0].now) ? '' : '. '}${/이익률이 더 떨어지지/.test(L[0].more) ? '이익률도 더 떨어지지 않아야 합니다' : '실적의 다른 문제도 풀려야 합니다'}` : ''}</small>`, to, to === 'buy' && !/주가도|훨씬/.test(L[0].what) && `추정이 높아진 만큼 ${usd(r.px)}에도 살 만합니다.`))];
  const hist = px.filter(o => o.p != null);
  const how = hist.length ? `<details class="how"><summary>이 가격까지 움직인 적이 얼마나 되나요?</summary><div><p>평소 이만큼 출렁이던 미국 큰 회사 159곳이 과거에 <b>한 달(20거래일) 안에</b> 같은 거리만큼 움직인 횟수입니다.</p><ul>${hist.map(o => `<li>${far(o.gap, o.hit)} <b>${odds(o.p)}</b></li>`).join('')}</ul><p>이 회사가 그렇게 될 확률은 아닙니다.</p></div></details>` : '';
  return `<div class="fls"><p class="stay">${rows.length ? STAY[x.a] : x.a === 'check' ? '팔아야 한다는 근거를 다시 확인하고 있습니다. 확인이 끝나면 답을 내겠습니다. 그때까지는 이 앱만 보고 팔지 마세요.' : `가까운 가격에는 이 답을 바꾸는 선이 없습니다. ${r.nq && !d ? `${day(r.nq[0])}에 나온 실적을 넣으면` : when + '가 나오면'} 새 실적으로 다시 계산합니다.`}</p>${rows.join('')}${!rows.length || Object.keys(by).length || !d && !r.nq ? '' : `<p class="nx"><b>${when}</b> 새 실적으로 가격과 답을 다시 계산합니다.</p>`}${rows.length ? `<div class="ft"><p>주가는 미국 장이 끝난 가격으로 봅니다.${/두 AI도/.test(rows.join('')) ? ' 두 AI는 클로드와 아스트라이고, 실적 발표 통화를 각각 읽고 답합니다.' : ''}</p>${how}</div>` : ''}</div>`;
};
return {turn, turns, odd};
})();
