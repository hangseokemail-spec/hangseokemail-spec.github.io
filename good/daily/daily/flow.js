/* Seoks Daily 「유동성과 심리」 탭. 판의 flow 칸(core/daily/flow.py)을 받아 화면 글을 돌려준다. 크기를 재지 않으니 그대로 넣으면 된다. */
window.DailyFlow = f => {
  const e = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const md = d => { const p = d.split('-').map(Number); return p.length < 3 ? `${p[1]}월` : `${p[1]}월 ${p[2]}일`; };
  const num = v => (v > 0 ? '+' : '') + v.toLocaleString('en-US').replace('-', '−');
  const M = f.map, T = M.trail, N = M.now, here = (N.x >= 50 ? 'more' : 'less') + '-' + (N.y >= 50 ? 'fear' : 'calm');
  const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  const cells = ['less-fear', 'more-fear', 'less-calm', 'more-calm'].map(id => `<div class="fc${id === here ? ' on' : ''}" style="left:${id[0] === 'm' ? 50 : 0}%;top:${id.endsWith('fear') ? 0 : 50}%"></div>`).join('');
  const line = L => L.map((p, i) => `${i ? 'L' : 'M'}${p.x} ${100 - p.y}`).join('');
  const at = p => `left:${p.x}%;top:${100 - p.y}%`;
  const three = [[T[0], '석 달 전', 'k0'], ...(far(M.month, T[0]) > 8 && far(M.month, N) > 8 ? [[M.month, '한 달 전', 'k1']] : []), [N, '지금', 'k2']];
  // 이름표는 화살표와 덜 겹치고 판 밖으로 나가지 않는 쪽에
  const legs = three.slice(1).flatMap(([p], i) => { const a = three[i][0]; return Array.from({ length: 21 }, (_, k) => ({ x: a.x + (p.x - a.x) * k / 20, y: a.y + (p.y - a.y) * k / 20 })); });
  const near = (x, y, w, h) => legs.filter(p => p.x > x - 1 && p.x < x + w + 1 && p.y > y - 1 && p.y < y + h + 1).length + three.filter(([p]) => p.x > x - 4 && p.x < x + w + 4 && p.y > y - 4 && p.y < y + h + 4).length * 5;
  const pts = three.map(([p, t, k], i) => { const w = 24, h = 13, s = [['e', p.x + 5, p.y - h / 2], ['w', p.x - w - 5, p.y - h / 2], ['n', p.x - w / 2, p.y + 6], ['s', p.x - w / 2, p.y - h - 6]].map(q => [q[0], near(q[1], q[2], w, h) + (q[1] < -1 || q[1] + w > 101 || q[2] < 0 || q[2] + h > 100 ? 99 : 0) + (q[0] === 'n' || q[0] === 's' ? .5 : 0)]).sort((a, b) => a[1] - b[1])[0][0]; return `<i class="pt ${k} ${s}" style="${at(p)}"><u>${i + 1}</u><em>${t}<small>${e(md(p.d))}</small></em></i>`; }).join('');
  const arrows = three.slice(1).map(([p], i) => { const a = three[i][0]; return `<path class="leg${i + 2 === three.length ? ' last' : ''}" d="M${a.x} ${100 - a.y}L${p.x} ${100 - p.y}"/>`; }).join('');
  const mv = [{ n: '옵션 시장', d: M.month.y - N.y }, ...f.mood.map(r => ({ n: r.n, d: r.pos - r.pwas }))];   // d가 크면 겁이 줄었다
  const chips = [['겁이 줄었다', v => v.d >= 10, ''], ['겁이 커졌다', v => v.d <= -10, 'bad'], ['그대로', v => Math.abs(v.d) < 10, '']].map(([t, ok, c]) => { const L = mv.filter(ok); return L.length ? `<div class="${c}"><b>${t}</b>${L.map(v => `<span>${e(v.n)}</span>`).join('')}</div>` : ''; }).join('');
  const W = f.why, top = Math.max(...W.parts.map(p => Math.abs(p.v)), 1);
  const bars = W.parts.map(p => `<li><span>${e(p.n)}</span><div class="fb"><i class="${p.v < 0 ? 'neg' : ''}" style="width:${Math.max(.6, Math.abs(p.v) / top * 50)}%"></i></div><b>${num(p.v)}억</b></li>`).join('');
  const cost = f.money[0];
  const rows = f.mood.map(r => `<li><div class="fn"><b>${e(r.n)}</b><span class="cap">${e(r.what)}, ${e(md(r.date))}</span></div><div class="fr"><i class="ln" style="left:${Math.min(r.pos, r.pwas)}%;width:${Math.abs(r.pos - r.pwas)}%"></i><i class="was" style="left:${r.pwas}%"></i><i class="now" style="left:${r.pos}%"></i></div><p class="fw"><b>${e(r.v)}${e(r.u)}</b><span class="cap">한 달 전 ${e(r.was)}</span></p></li>`).join('');
  return `<div class="flow"><div class="sum"><div><h1>${e(f.h)}</h1><div class="tag">${chips}</div></div><dl>${f.p.map((t, i) => `<div><dt>${['돈', '심리', '그래서'][i]}</dt><dd><p>${e(t)}</p></dd></div>`).join('')}</dl></div>
  <div class="fm"><section class="fmap"><h2>석 달 동안 어디로 움직였나</h2><p class="cap">위로 갈수록 겁이 크고, 오른쪽일수록 은행 돈이 ${f.why.sum < 0 && N.x >= 50 ? '덜 준다' : '빨리 는다'}. 지난 3년과 견준 자리다. <b>지금: ${e(f.here)}</b></p>
    <div class="fp"><span class="ax up">겁이 크다</span><div class="plane no-fit">${cells}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="old" d="${line(T)}"/>${arrows}</svg>${pts}</div><span class="ax dn">태연하다</span><span class="ax lf">돈이 마르거나 더디다</span><span class="ax rg">${f.why.sum < 0 && N.x >= 50 ? '돈이 덜 준다' : '돈이 빨리 는다'}</span></div></section>
  <section class="fmoney"><h2>돈은 왜 움직였나</h2><div class="fh"><span class="big">${num(W.sum)}<small>억 달러</small></span><p class="cap">은행들이 연준에 맡긴 돈, 13주 변화<br>${e(md(W.to))} 주 평균 ${Math.floor(W.level / 1e4)}조 ${(W.level % 1e4).toLocaleString('en-US')}억 달러</p></div><ul class="fbars no-fit">${bars}</ul>${cost ? `<p class="cap fcost">은행이 하루 빌리는 이자는 연준 이자보다 <b>${e(cost.v)}%p</b> (${e(md(cost.date))}, 한 달 전 ${e(cost.was)}). ${cost.pos <= 25 ? '지난 3년 가운데 비싼 축이다.' : cost.pos >= 75 ? '지난 3년 가운데 싼 축이다.' : '지난 3년의 가운데쯤이다.'}</p>` : ''}</section>
  <section class="fmood"><h2>다른 심리도 같은 쪽인가</h2><div class="fx cap"><span>공포</span><span>탐욕</span></div><ul class="frows no-fit">${rows}</ul></section></div>
  <div class="fend"><p class="cap">지금 칸이던 때(${M.cells.all.since.slice(0, 4)}년부터 ${M.cells[here].n}주)의 13주 뒤 S&amp;P 500은 평균 ${num(M.cells[here].avg)}%, 아무 때나는 ${num(M.cells.all.avg)}%였다. 지난 기록일 뿐 앞날의 확률이 아니다. 지도의 겁은 VIX를 석 달 VIX로 나눈 닷새 평균이다. 하이일드 스프레드: ICE BofA, FRED.</p>${f.watch ? `<p><b>다음에 볼 것</b> ${e(f.watch)}</p>` : ''}</div></div>`;
};
