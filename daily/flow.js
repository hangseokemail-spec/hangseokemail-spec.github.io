/* Seoks Daily 「유동성과 심리」 탭. 판의 flow 칸(core/daily/flow.py)을 받아 화면 글을 돌려준다. 크기를 재지 않으니 그대로 넣으면 된다. */
window.DailyFlow = f => {
  const e = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const md = d => { const p = d.split('-').map(Number); return p.length < 3 ? `${p[1]}월` : `${p[1]}월 ${p[2]}일`; };
  const num = v => (v > 0 ? '+' : '') + v.toLocaleString('en-US').replace('-', '−');
  const M = f.map, T = M.trail, N = M.now, here = (N.x >= 50 ? 'more' : 'less') + '-' + (N.y >= 50 ? 'fear' : 'calm');
  const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
  // 발자국 사이를 잘게 나눈 점: 글자를 놓을 때 선을 피하려고 쓴다
  const road = T.flatMap((p, i) => i ? [0, .25, .5, .75, 1].map(k => ({ x: T[i - 1].x + (p.x - T[i - 1].x) * k, y: T[i - 1].y + (p.y - T[i - 1].y) * k })) : [p]);
  const NAME = { 'less-fear': '돈은 더디고 겁은 크다', 'more-fear': '돈은 늘고 겁은 크다', 'less-calm': '돈은 더디고 태연하다', 'more-calm': '돈은 늘고 태연하다' };
  const line = L => L.map((p, i) => `${i ? 'L' : 'M'}${p.x} ${100 - p.y}`).join(''), mi = Math.max(0, T.findIndex(p => p.d === M.month.d));   // 한 달 전까지는 옅게, 그 뒤는 짙게
  const at = p => `left:${p.x}%;top:${100 - p.y}%`, over = (a, b) => a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
  // 넓은 화면과 휴대폰은 글자가 차지하는 몫이 달라 지도를 따로 그린다. cw, ch는 칸 글, tw, th는 이름표의 크기(지도의 100분의 몇)
  const plane = (kind, cw, ch, tw, th) => {
    const full = kind === 'wide', used = [], hit = q => road.filter(p => p.x > q[0] - 2 && p.x < q[0] + q[2] + 2 && p.y > q[1] - 2 && p.y < q[1] + q[3] + 2).length;
    // 칸 글은 네 귀퉁이 가운데 발자국이 가장 적게 지나는 곳에
    const cells = Object.keys(NAME).map(id => {
      const c = M.cells[id]; if (!c) return '';
      const X = id[0] === 'm' ? 50 : 0, F = id.endsWith('fear'), Y = F ? 50 : 0;
      // 점이 글을 덮을 수밖에 없는 날은 그 칸의 작은 글을 빼고 숫자만 둔다
      const put = h => [[1, 0], [1, 1], [0, 0], [0, 1]].map(([t, r]) => { const q = [X + (r ? 50 - cw : 0), Y + (t ? 50 - h : 0), cw, h]; return [t, r, hit(q) + T.filter(p => over(q, [p.x - 2, p.y - 4, 4, 8])).length * 50, q]; }).sort((a, b) => a[2] - b[2])[0];
      const big = put(ch), small = full && big[2] < 50, [t, r, , q] = small || !full ? big : put(22); used.push(q);
      return `<div class="fc${id === here ? ' on' : ''}${t ? '' : ' bt'}${r ? ' rt' : ''}" style="left:${X}%;top:${F ? 0 : 50}%">${full ? `<b>${NAME[id]}</b>` : ''}<span class="fv">${num(c.avg)}%</span>${small ? `<small>${c.up}%는 올랐고<br>${c.dip}%는 도중 5% 넘게 빠짐</small>` : ''}</div>`;
    }).join('');
    // 이름표는 여덟 쪽 가운데 선, 칸 글, 칸 사이 금, 다른 이름표와 가장 덜 겹치는 쪽에
    const tag = (p, t, k) => {
      const E = p.x + 2, Wx = p.x - tw - 2, N = p.y + 3, S = p.y - th - 3, C = p.y - th / 2, m = p.x - tw / 2;
      const [s, , q] = [['e', E, C], ['w', Wx, C], ['n', m, N], ['s', m, S], ['ne', E, N - 2], ['nw', Wx, N - 2], ['se', E, S + 2], ['sw', Wx, S + 2]].map(([s, x, y]) => {
        const q = [x, y, tw, th]; return [s, hit(q) * 2 + (x < 0 || x + tw > 100 || y < 0 || y + th > 100 ? 99 : 0) + used.filter(u => over(q, u)).length * 9 + (over(q, [0, 49.4, 100, 1.2]) ? 5 : 0) + (over(q, [49.6, 0, .8, 100]) ? 5 : 0), q]; }).sort((a, b) => a[1] - b[1])[0];
      used.push(q); return `<i class="pt ${k} ${s}" style="${at(p)}"><em>${t}</em></i>`;
    };
    const now = tag(N, '지금', 'k2'), rest = tag(T[0], '석 달 전', 'k0') + (far(M.month, N) > 8 ? tag(M.month, '한 달 전', 'k1') : '') + (far(M.week, N) > 8 ? tag(M.week, '지난주', 'k1') : '');
    return `<div class="plane no-fit ${kind}">${cells}<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><path class="old" d="${line(T.slice(0, mi + 1))}"/><path d="${line(T.slice(mi))}"/></svg>${T.slice(1, -1).map((p, i) => `<i class="pt${i + 1 < mi ? ' old' : ''}" style="${at(p)}"></i>`).join('')}${rest}${now}</div>`;
  };
  const more = Object.keys(NAME).filter(id => M.cells[id]).map(id => `<li><b>${NAME[id]} ${num(M.cells[id].avg)}%</b><br>${M.cells[id].up}%는 올랐고 ${M.cells[id].dip}%는 도중 5% 넘게 빠짐</li>`).join('');
  const W = f.why, top = Math.max(...W.parts.map(p => Math.abs(p.v)), 1);
  const bars = W.parts.map(p => `<li><span>${e(p.n)}</span><div class="fb"><i class="${p.v < 0 ? 'neg' : ''}" style="width:${Math.max(.6, Math.abs(p.v) / top * 50)}%"></i></div><b>${num(p.v)}억</b></li>`).join('');
  const cost = f.money[0];
  const rows = f.mood.map(r => `<li><div class="fn"><b>${e(r.n)}</b><span class="cap">${e(r.what)}, ${e(md(r.date))}</span></div><div class="fr"><i class="ln" style="left:${Math.min(r.pos, r.pwas)}%;width:${Math.abs(r.pos - r.pwas)}%"></i><i class="was" style="left:${r.pwas}%"></i><i class="now" style="left:${r.pos}%"></i></div><p class="fw"><b>${e(r.v)}${e(r.u)}</b><span class="cap">한 달 전 ${e(r.was)}</span></p></li>`).join('');
  return `<div class="flow"><div class="sum"><h1>${e(f.h)}</h1><div>${f.p.map(t => `<p>${e(t)}</p>`).join('')}</div></div>
  <div class="fm"><section class="fmap"><h2>석 달 동안 어디로 움직였나</h2><p class="cap">큰 숫자는 2010년부터 그 칸이던 때의 13주 뒤 S&amp;P 500 평균. 아무 때나는 ${num(M.cells.all.avg)}%, ${M.cells.all.up}%가 올랐고 ${M.cells.all.dip}%는 도중 5% 넘게 빠짐</p>
    <div class="fp"><span class="ax up">겁이 크다</span>${plane('wide', 30, 41, 11, 8)}${plane('slim', 28, 10, 21, 6)}<span class="ax dn">태연하다</span><span class="ax lf">돈이 마르거나 더디다</span><span class="ax rg">돈이 빨리 는다</span></div><ul class="fmore">${more}</ul></section>
  <section class="fmoney"><div class="fh"><h2>돈은 왜 움직였나</h2><span class="big">${num(W.sum)}<small>억 달러</small></span></div><p class="cap">은행에 남은 돈의 13주 변화. ${e(md(W.to))} 주 평균 ${Math.floor(W.level / 1e4)}조 ${(W.level % 1e4).toLocaleString('en-US')}억 달러</p><ul class="fbars no-fit">${bars}</ul>${cost ? `<p class="cap fcost">하루짜리 돈값은 연준 이자보다 <b>${e(cost.v)}%p</b> (${e(md(cost.date))}), 한 달 전 ${e(cost.was)}</p>` : ''}</section>
  <section class="fmood"><h2>다른 심리도 같은 쪽인가</h2><div class="fx cap"><span>겁</span><span>욕심</span></div><ul class="frows no-fit">${rows}</ul></section></div>
  <div class="fend"><p class="cap">지난 기록은 앞날의 확률이 아닙니다. 2010년 뒤는 오른 해가 많았고, 은행에 남은 돈이 주식으로 들어온 돈은 아닙니다. 점의 자리는 지난 3년과 견준 순서, 겁은 VIX를 석 달 VIX로 나눈 값(${e(md(f.asof.mood))}).</p>${f.watch ? `<p><b>다음에 볼 것</b> ${e(f.watch)}</p>` : ''}</div></div>`;
};
