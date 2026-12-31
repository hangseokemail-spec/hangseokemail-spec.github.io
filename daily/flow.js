/* Seoks Daily 「유동성과 심리」 탭. 판의 flow 칸(core/daily/flow.py)을 받아 화면 글을 돌려준다. 크기를 재지 않으니 그대로 넣으면 된다. */
window.DailyFlow = f => {
  const e = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const md = d => { const p = d.split('-').map(Number); return p.length < 3 ? `${p[1]}월` : `${p[1]}월 ${p[2]}일`; };
  const num = v => (v > 0 ? '+' : '') + v.toLocaleString('en-US').replace('-', '−');
  const M = f.map, T = M.trail, N = M.now, here = (N.x >= 50 ? 'more' : 'less') + '-' + (N.y >= 50 ? 'fear' : 'calm');
  const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  // 발자국 사이를 잘게 나눈 점: 글자를 놓을 때 선을 피하려고 쓴다
  const road = T.flatMap((p, i) => i ? [0, .25, .5, .75, 1].map(k => ({ x: T[i - 1].x + (p.x - T[i - 1].x) * k, y: T[i - 1].y + (p.y - T[i - 1].y) * k })) : [p]);
  const hit = (x, y, w, h) => road.filter(p => p.x > x - 2 && p.x < x + w + 2 && p.y > y - 2 && p.y < y + h + 2).length;
  // 칸마다 지난 기록. 네 귀퉁이 가운데 발자국이 가장 적게 지나는 곳에 둔다
  const NAME = { 'less-fear': '돈은 더디고 겁은 크다', 'more-fear': '돈은 늘고 겁은 크다', 'less-calm': '돈은 더디고 태연하다', 'more-calm': '돈은 늘고 태연하다' };
  const cells = Object.keys(NAME).map(id => {
    const c = M.cells[id]; if (!c) return '';
    const R = id[0] === 'm', F = id.endsWith('fear'), X = R ? 50 : 0, Y = F ? 50 : 0;
    const [b, r] = [[1, 0], [1, 1], [0, 0], [0, 1]].map(([t, r]) => [t, r, hit(X + (r ? 14 : 0), Y + (t ? 22 : 0), 36, 28)]).sort((a, b) => a[2] - b[2])[0];
    return `<div class="fc${id === here ? ' on' : ''}${b ? '' : ' bt'}${r ? ' rt' : ''}" style="left:${X}%;top:${F ? 0 : 50}%"><b>${NAME[id]}</b><span class="fv">${num(c.avg)}%</span><small>${c.up}%는 올랐고<br>${c.dip}%는 도중 5% 넘게 빠짐</small></div>`;
  }).join('');
  const line = L => L.map((p, i) => `${i ? 'L' : 'M'}${p.x} ${100 - p.y}`).join(''), mi = Math.max(0, T.findIndex(p => p.d === M.month.d));   // 한 달 전까지는 옅게, 그 뒤는 짙게
  const at = p => `left:${p.x}%;top:${100 - p.y}%`;
  // 이름표는 점의 네 방향 가운데 선과 가장 덜 겹치는 쪽에
  const tag = (p, t, k) => { const w = 15, h = 6, [s] = [['e', p.x + 2, p.y - 3], ['w', p.x - w - 2, p.y - 3], ['n', p.x - w / 2, p.y + 3], ['s', p.x - w / 2, p.y - h - 3]].map(q => [q[0], hit(q[1], q[2], w, h) + (q[1] < 0 || q[1] + w > 100 || q[2] < 0 || q[2] + h > 100 ? 99 : 0)]).sort((a, b) => a[1] - b[1])[0]; return `<i class="pt ${k} ${s}" style="${at(p)}"><em>${t}</em></i>`; };
  const pts = T.slice(1, -1).map((p, i) => `<i class="pt${i + 1 < mi ? ' old' : ''}" style="${at(p)}"></i>`).join('') + tag(T[0], '석 달 전', 'k0') + (far(M.month, N) > 8 ? tag(M.month, '한 달 전', 'k1') : '') + (far(M.week, N) > 8 ? tag(M.week, '지난주', 'k1') : '') + tag(N, '지금', 'k2');
  const W = f.why, top = Math.max(...W.parts.map(p => Math.abs(p.v)), 1);
  const bars = W.parts.map(p => `<li><span>${e(p.n)}</span><div class="fb"><i class="${p.v < 0 ? 'neg' : ''}" style="width:${Math.max(.6, Math.abs(p.v) / top * 50)}%"></i></div><b>${num(p.v)}억</b></li>`).join('');
  const cost = f.money[0];
  const rows = f.mood.map(r => `<li><div class="fn"><b>${e(r.n)}</b><span class="cap">${e(r.what)}, ${e(md(r.date))}</span></div><div class="fr"><i class="ln" style="left:${Math.min(r.pos, r.pwas)}%;width:${Math.abs(r.pos - r.pwas)}%"></i><i class="was" style="left:${r.pwas}%"></i><i class="now" style="left:${r.pos}%"></i></div><p class="fw"><b>${e(r.v)}${e(r.u)}</b><span class="cap">한 달 전 ${e(r.was)}</span></p></li>`).join('');
  return `<div class="flow"><div class="sum"><h1>${e(f.h)}</h1><div>${f.p.map(t => `<p>${e(t)}</p>`).join('')}</div></div>
  <div class="fm"><section class="fmap"><h2>석 달 동안 어디로 움직였나</h2><p class="cap">큰 숫자는 2010년부터 그 칸이던 때의 13주 뒤 S&amp;P 500 평균. 아무 때나는 ${num(M.cells.all.avg)}%, ${M.cells.all.up}%가 올랐고 ${M.cells.all.dip}%는 도중 5% 넘게 빠짐</p>
    <div class="fp"><span class="ax up">겁이 크다</span><div class="plane no-fit">${cells}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="old" d="${line(T.slice(0, mi + 1))}"/><path d="${line(T.slice(mi))}"/></svg>${pts}</div><span class="ax dn">태연하다</span><span class="ax lf">돈이 마르거나 더디다</span><span class="ax rg">돈이 빨리 는다</span></div></section>
  <section class="fmoney"><h2>돈은 왜 움직였나</h2><div class="fh"><span class="big">${num(W.sum)}<small>억 달러</small></span><p class="cap">은행에 남은 돈의 13주 변화<br>${e(md(W.to))} 주 평균 ${Math.floor(W.level / 1e4)}조 ${(W.level % 1e4).toLocaleString('en-US')}억 달러</p></div><ul class="fbars no-fit">${bars}</ul>${cost ? `<p class="cap fcost">하루짜리 돈값은 연준 이자보다 <b>${e(cost.v)}%p</b> (${e(md(cost.date))}), 한 달 전 ${e(cost.was)}%p</p>` : ''}</section>
  <section class="fmood"><h2>다른 심리도 같은 쪽인가</h2><div class="fx cap"><span>겁</span><span>욕심</span></div><ul class="frows no-fit">${rows}</ul></section></div>
  <div class="fend"><p class="cap">지난 기록은 앞날의 확률이 아닙니다. 2010년 뒤는 오른 해가 많았고, 은행에 남은 돈이 주식으로 들어온 돈은 아닙니다. 점의 자리는 지난 3년과 견준 순서, 겁은 VIX를 석 달 VIX로 나눈 값(${e(md(f.asof.mood))}).</p>${f.watch ? `<p><b>다음에 볼 것</b> ${e(f.watch)}</p>` : ''}</div></div>`;
};
