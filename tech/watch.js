/* 회사마다 살 때, 새로 사지 말 때. 셈은 비공개 장부 future/signal/watch/combine.py가 끝냈고, 잠금이 풀린 기기에만 /api/radar/watch가 준다. 이 저장소에는 조건도 값도 없다. */
const TechWatch = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]), pc = v => Math.round(v * 100) + '%', sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v * 100).toFixed(1) + '%';
  const WORD = { buy: '살 때', wait: '새로 사지 말 때', trim: '덜어 낼 때', none: '아직 모름' }, asked = new Map();
  let shown = true;
  const get = t => { if (!asked.has(t)) asked.set(t, fetch('/api/radar/watch?t=' + encodeURIComponent(t), { cache: 'no-store' }).then(r => r.ok ? r.json() : null).then(j => j?.watch?.say ? { ...j.watch.say, t: j.watch.t, from: j.watch.from } : null).catch(() => null)); return asked.get(t) };
  const board = () => fetch('/api/radar/watch', { cache: 'no-store' }).then(r => r.ok ? r.json() : null).then(j => j?.board || []).catch(() => []);
  const RANK = { buy: 0, trim: 1, wait: 2, none: 3 }, side = w => w.word === 'wait' || w.word === 'trim' || w.word === 'none' && w.raw && w.raw !== 'buy' && w.raw !== 'none' ? 'no' : 'buy', worked = (w, k) => { const [n, u, p, a, m] = w.test[k]; return k === 'buy' ? a > m && u / n > p : a < m && u / n < p };
  const head = w => `${WORD[w.word]}<em>사고 ${w.hold}거래일 뒤를 본 말</em>`;
  const COST = .001, flat = v => Math.abs(v) < .0005;   // 성적의 평균에는 비용 0.1%가 빠져 있다. 이미 든 사람에게는 비용을 더해 돌려놓고 말한다
  // 제목 아래 첫 줄: 그 말이 예전에 얼마나 맞았나
  function past(w) {
    if (w.word === 'none') return w.raw && w.raw !== 'none' ? `「${WORD[w.raw]}」와 닮았지만, 이 회사에서는 그 말이 맞지 않았습니다.` : '오르는 쪽과 내리는 쪽이 비슷하게 걸려 있습니다.';
    if (w.word === 'trim') { const own = w.test.trim[0] >= 30, [n, u] = own ? w.test.trim : w.trim_all; return `${own ? '' : '여러 회사를 합쳐, '}예전에 이런 날 뒤에는 <b>${pc(u / n)}만 더 올랐습니다.</b> 아무 날 뒤에는 ${pc(w.base[0])}입니다.` }
    const [n, u, p] = w.test[side(w)]; return `예전에 이런 날 산 것은 <b>${pc(u / n)}${w.word === 'buy' ? '가' : '만'} 올랐습니다.</b> 아무 날에나 산 것은 ${pc(p)}입니다.`;
  }
  // 둘째 줄: 이미 든 사람에게. 숫자가 말하는 만큼만
  function hold(w) {
    if (w.word === 'none') return '';
    const v = w.word === 'trim' ? (w.test.trim[0] >= 30 ? w.test.trim[2] : w.trim_all[2]) + COST : w.test[side(w)][3] + COST, tail = ` 그 뒤 ${w.hold}거래일 평균 ${flat(v) ? '0%' : sg(v)}`;
    if (w.word === 'trim') return `이미 들고 있다면 조금 덜어 내도 아쉽지 않던 때입니다.${tail}입니다.`;
    return flat(v) ? `이미 들고 있다면 팔든 두든 비슷했습니다.${tail}입니다.` : v > 0 ? `이미 들고 있다면 그대로 두는 쪽이 나았습니다.${tail}입니다.` : `이미 든 것도 조금 내렸습니다.${tail}입니다.`;
  }
  // 이유 한 줄: 막대는 아무 날(가운데 세로선)에서 왼쪽 파랑, 오른쪽 빨강
  const why = (x, A) => { const p = Math.round(x.y5[1] / x.y5[0] * 100), d = p - A, L = Math.min(46, Math.abs(d) / 15 * 46); return `<span class="wr"><span>${esc(x.what)}${x.odd ? '<em>흔한 풀이와 반대</em>' : ''}</span><svg viewBox="0 0 96 18" preserveAspectRatio="none" aria-hidden="true"><rect x="${(d < 0 ? 48 - L : 48).toFixed(1)}" y="3" width="${L.toFixed(1)}" height="12" fill="var(--s${d < 0 ? 3 : 0})"/><path d="M48 0V18" stroke="var(--ink)" stroke-width="1.5" vector-effect="non-scaling-stroke"/></svg><span><b>${p}%</b> ${d < 0 ? '−' : d ? '+' : ''}${Math.abs(d)}%p</span></span>` };
  function tiles(w) {
    const A = Math.round(w.base[0] * 100), u = w.up.slice(0, 2), d = w.down.slice(0, 2), both = side(w) === 'no' ? [...d, ...u] : [...u, ...d];
    const one = (k, n) => { const [m, u, p] = w.test[k]; return `<span class="hr"><b>${n} ${pc(u / m)}, 아무 날 ${pc(p)}</b><span>${m}일 중 ${u}일 오름</span><i><u style="width:${(u / m * 100).toFixed(1)}%"></u><s style="left:${(p * 100).toFixed(1)}%"></s></i></span>` };
    return `<button type="button" class="tile watch" data-watch="why"><h2><span>지금 걸린 조건과 그때 오른 비율, 세로선은 아무 날 ${A}%</span><u>모두</u></h2>${both.map(x => why(x, A)).join('')}</button><button type="button" class="tile watch" data-watch="rec"><h2><span>이 말이 맞았나, 세로선은 아무 날</span><u>자세히</u></h2>${one('buy', '살 때')}${one('no', '새로 사지 말 때')}</button>`;
  }
  const row = x => `<li><b>${esc(x.what)}${x.odd ? '<em>흔한 풀이와 반대</em>' : ''}</b><span>최근 1년 ${x.y1[0] ? `${x.y1[0]}번 중 ${x.y1[1]}번` : '없음'}, 3년 ${x.y3[0] ? `${x.y3[0]}번 중 ${x.y3[1]}번` : '없음'}, 5년 ${x.y5[0]}번 중 ${x.y5[1]}번 오름${x.live[0] ? `. 실제로 쓴 뒤 ${x.live[0]}번 중 ${x.live[1]}번` : ''}</span></li>`;
  function sheet(w, what, name) {
    const end = '<p>코드가 과거를 세어 낸 말이고, 사고파는 결정은 직접 하셔야 합니다.</p><button type="button" id="shut">닫기</button>';
    if (what === 'why') return `<h2>${esc(name)}, 지금 걸린 조건</h2><p>이 회사에서 뜻이 컸던 차례입니다. 같은 때가 이 회사에서 몇 번 있었고 몇 번 올랐는지 적었습니다. ${w.hold}거래일 뒤를 셌고, 아무 날에는 최근 5년 ${pc(w.base[0])}가 올랐습니다.</p><h3>오르는 쪽</h3><ul class="wl">${w.up.map(x => row(x)).join('') || '<li>없음</li>'}</ul><h3>내리는 쪽</h3><ul class="wl">${w.down.map(x => row(x)).join('') || '<li>없음</li>'}</ul>${end}`;
    const t = (k, n) => { const [c, u, p, a, m] = w.test[k]; return `<tr><th>${n}</th><td>${c}일 중 ${u}일</td><td>${pc(u / c)}<small>아무 날 ${pc(p)}</small></td><td>${sg(a)}<small>아무 날 ${sg(m)}</small></td><td>${worked(w, k) ? '맞는 편' : '안 맞음'}</td></tr>` };
    const L = Object.entries(w.live || {}).filter(([k]) => WORD[k]);
    return `<h2>${esc(name)}, 맞았나</h2><p>2015년부터 반년마다 그때까지의 자료로만 점수를 만들어 다음 반년에 써 본 성적입니다. ${w.hold}거래일 뒤, 비용 0.1%를 뺐고, 이어진 날도 하루씩 셌습니다.</p><table class="wt"><tr><th></th><th>오른 날</th><th>비율</th><th>한 번 평균</th><th></th></tr>${t('buy', '살 때')}${t('no', '새로 사지 말 때')}</table><h3>덜어 낼 때</h3><p>이미 들고 있는 사람에게 파는 것이 나았던 때를 188가지로 찾았고, 남은 것은 점수가 낮은데 며칠 새 크게 오른 때 하나입니다. 열 곳을 합쳐 ${w.trim_all[0]}일 중 ${w.trim_all[1]}일만 더 올랐고 평균 ${sg(w.trim_all[2])}였습니다. 이 회사에서는 ${w.test.trim[0] ? `${w.test.trim[0]}일 중 ${w.test.trim[1]}일 올랐습니다` : '아직 없었습니다'}. 횟수가 적어 늘 약한 사인으로 봅니다.</p><p>이 회사는 최근 5년에 오를 때 평균 ${sg(w.win)}, 내릴 때 평균 ${sg(w.lose)} 움직였습니다.</p><h3>실제로 낸 말의 성적</h3><p>${L.length ? L.map(([k, [n, u, a]]) => `${WORD[k]} ${n}일 중 ${u}일 오름, 평균 ${sg(a)}`).join('. ') + '.' : `${w.from.split('-').map(Number).slice(1).join('월 ')}일 종가부터 날마다 적고, 고치지 않고 채점합니다. 아직 날이 차지 않았습니다.`}</p>${end}`;
  }
  // 차트에 찍는 날: 살 때는 아래에 위로 선 세모, 새로 사지 말 때는 위에 거꾸로 선 세모. 찬 것은 맞음, 빈 것은 틀림. 이 회사에서 안 맞던 말은 찍지 않는다
  const tri = (up, ok) => `<path d="${up ? 'M0 -5L5.5 4.5H-5.5Z' : 'M0 5L5.5 -4.5H-5.5Z'}" fill="${ok ? 'var(--ink)' : 'var(--bg)'}" stroke="var(--ink)" stroke-width="1.5"/>`, drawn = w => ['buy', 'no'].filter(k => worked(w, k));
  function dots(w, t, X, Y, c) {
    const D = drawn(w);
    return shown ? w.days.map(([d, k, r]) => { if (d < t[0] || !D.includes(k === 'buy' ? 'buy' : 'no')) return ''; const i = t.findIndex(q => q >= d); if (i < 0) return ''; const up = k === 'buy'; return `<g class="wd" transform="translate(${X(i).toFixed(1)} ${(Y(c[i]) + (up ? 15 : -15)).toFixed(1)})">${tri(up, up ? r > 0 : r <= 0)}</g>` }).join('') : '';
  }
  const legend = w => { const D = drawn(w), one = (up, ok, s) => `<span><svg viewBox="-7 -7 14 14" aria-hidden="true">${tri(up, ok)}</svg>${s}</span>`; return D.length ? `<button type="button" id="unmark" aria-pressed="${shown}">${D.includes('buy') ? one(1, 1, '살 때') : ''}${D.includes('no') ? one(0, 1, '새로 사지 말 때') : ''}<span>찬 것은 맞음, 빈 것은 틀림</span><u>${shown ? '지우기' : '찍기'}</u></button>` : '그림을 누르면 그날의 값이 나옵니다' };
  return { get, board, WORD, RANK, tiles, head, past, hold, sheet, dots, legend, flip: () => { shown = !shown } };
})();
