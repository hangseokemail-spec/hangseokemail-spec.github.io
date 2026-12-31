/* 기업 TOP100 회사 화면의 공부 칸. company.html 틀 뒤에 붙는다(gen.py --book). 자료는 장부 future/firm/about/<티커>.json과 발표 기록(D.log).
   탭마다 '쪽'으로 나눠 모든 쪽을 화면 한 장에 맞춘다(디자인팀 12/29). 넘치면 글을 자르지 않고 쪽을 하나 더 만든다. 휴대폰은 아래로 이어 읽는다.
   처음 보는 말은 밑줄이나 쪽 아래 풀이로, '출처'를 누르면 원문 글귀가 나온다. */
(() => {
if (!TOP) return;
const A = (D.firm || {}).ab, el = id => document.getElementById(id), src = [], q1 = Q.at(-1) || {};
/* 어느 회사에나 나오는 말. 회사 설명에 풀이가 있으면 그쪽을 쓴다 */
const BASE = [['총이익률', '판 값에서 만드는 데 든 돈을 뺀 몫이다. 100원어치를 팔아 40원이 남으면 40%다.'], ['영업이익률', '만드는 돈에 팔고 관리하는 돈까지 뺀 몫이다. 장사를 얼마나 알차게 했는지 보여 준다.'], ['주당순이익', '번 돈을 주식 한 주마다 나눈 값이다.'], ['쓰고 남은 현금', '장사로 번 현금에서 공장과 장비를 사는 데 쓴 돈을 뺀 것이다.'], ['이익률', '판 값 가운데 이익으로 남은 몫이다.'], ['경쟁사', '같은 손님에게 비슷한 것을 파는 회사다.'], ['설비투자', '공장과 장비를 새로 짓거나 사는 데 쓰는 돈이다.'], ['판매망', '물건을 손님에게 대신 팔아 주는 가게들이다.'], ['공급사', '재료나 부품을 대 주는 회사다.'], ['고객사', '물건을 사 가는 회사다.'], ['수주잔고', '주문을 받았지만 아직 넘기지 않은 물량의 값이다.'], ['수주액', '그 분기에 새로 받은 주문의 금액이다.'], ['EBITDA', '이자와 세금, 장비가 닳는 몫을 빼기 전에 장사로 번 돈이다.'], ['잉여현금흐름', '장사로 번 현금에서 공장과 장비를 사는 데 쓴 돈을 뺀 것이다.'], ['비GAAP', '한 번뿐인 비용 등을 빼고 회사가 따로 셈한 숫자다. 공식 회계 숫자와 다르다.'], ['bp', '0.01%포인트를 부르는 말이다. 100bp가 1%포인트다.'], ['가시성', '앞으로의 매출을 미리 내다볼 수 있는 정도다.'], ['전망', '회사가 앞으로 이만큼 벌겠다고 미리 내놓은 숫자다.']];
const words = [...((A || {}).words || []).filter(w => w.w && w.m), ...BASE.filter(b => !((A || {}).words || []).some(w => w.w === b[0])).map(([w, m]) => ({ w, m, base: 1 }))].sort((a, b) => b.w.length - a.w.length);
const jo = s => String(s || '').replace(/([^.!?])$/, '$1.');
/* 어려운 말은 한 쪽에서 처음 나올 때만 밑줄 */
let seen = new Set();
const T = s => { let h = esc(jo(s)); const hold = [];
  for (const w of words) { if (w.base || seen.has(w.w)) continue; const i = h.indexOf(esc(w.w)); if (i < 0) continue; seen.add(w.w); hold.push(`<button class="y-wd" data-pop="w${words.indexOf(w)}">${esc(w.w)}</button>`); h = h.slice(0, i) + `\u0001${hold.length - 1}\u0002` + h.slice(i + esc(w.w).length) }
  return h.replace(/\u0001(\d+)\u0002/g, (m, i) => hold[i]) };
words.forEach((w, i) => POP['w' + i] = () => `<p class="pk">말풀이</p><h4>${esc(w.w)}</h4><div style="font-size:17px;line-height:1.7">${esc(jo(w.m))}</div>`);
const S = (x, t) => { if (!x || !x.quote) return ''; const k = 's' + src.push(x); POP[k] = () => `<p class="pk">${esc(x.name || '출처')}${x.date ? `, <span style="white-space:nowrap">${esc(x.date)}</span>` : ''}</p><h4>${esc(t || '원문')}</h4><blockquote>“${esc(x.quote)}”</blockquote>${/^https:/.test(x.url || '') ? `<p><a href="${esc(x.url)}" target="_blank" rel="noopener">원문 열기 ↗</a></p>` : ''}`; return `<button class="y-so" data-pop="${k}" aria-label="${esc(t || '')} 출처">출처</button>` };
const usd = m => m == null ? '' : Math.abs(m) >= 100 ? `${(m / 100).toFixed(Math.abs(m) >= 1e4 ? 0 : 1).replace(/\.0$/, '')}억 달러` : `${Math.round(m * 100).toLocaleString('en-US')}만 달러`;
const sg = v => v == null ? '' : `<b class="${v > 0 ? 'y-up' : v < 0 ? 'y-dn' : ''}">${v > 0 ? '▲' : v < 0 ? '▼' : ''} ${Math.abs(v).toFixed(Math.abs(v) < 10 ? 1 : 0)}%</b>`;
/* 분기 이름은 한 가지로. 회계연도가 달력과 다른 회사도 막대와 같은 이름을 쓴다 */
const QN = l => String(l || '').replace(/^(\d\d)(?:\.|년 )(\d)(?:Q|분기)$/, '20$1년 $2분기'), back = e => /^\d{4}-/.test(e || '') ? new Date(Date.parse(e) - 20 * 864e5).toISOString() : '', CQ = q => { const m = /^(\d{4})-(\d\d)/.exec(back((q || {}).end)); return m ? `${m[1]}년 ${Math.ceil(+m[2] / 3)}분기` : '' };
const PR = t => String(t || '').replace(/\d{4}년 \d분기/, m => { const q = Q.find(x => CQ(x) === m); return q ? QN(q.lab) : m });
const FYN = CQ(q1) && CQ(q1) !== QN(q1.lab) ? ` 이 회사는 회계연도로 세어, ${QN(q1.lab)}는 ${q1.end.slice(0, 4)}년 ${+q1.end.slice(5, 7)}월에 끝난 분기다.` : '';
POP.wall = () => `<p class="pk">말풀이</p><h4>이 회사를 읽을 때 나오는 말</h4><dl class="y-wl">${words.slice().sort((a, b) => a.w.localeCompare(b.w, 'ko')).map(w => `<div><dt>${esc(w.w)}</dt><dd>${esc(jo(w.m))}</dd></div>`).join('')}</dl>`;

POP.vd = () => `<p class="pk">이번 발표 한눈에</p><h4>무엇이 달라졌나</h4><ul class="y-why">${((D.verdict || {}).why || []).map(w => `<li>${esc(w)}</li>`).join('')}</ul><p style="font-size:16px;line-height:1.6">매출이 느는 빠르기와 이익률을 지난 분기와 견주고, 회사가 내놓은 전망과 시장의 예상까지 함께 본 결과다. 주식을 사거나 팔라는 뜻은 아니다.</p>`;
/* ── 쪽 ── 탭마다 [{n: 쪽 이름, b: () => [묶음 html]}] */
const BOOK = {}, AT = {}, wide = () => !matchMedia(SMALL).matches;
const txt = h => h.replace(/<[^>]+>/g, ' ');
/* 쪽 아래 풀이: 그 쪽에 나온 말을 먼저, 많아야 넷 */
const wordBox = (t, skip) => { const L = words.filter(w => t.includes(w.w) && !skip.has(w.w)).sort((a, b) => (a.base || 0) - (b.base || 0) || t.indexOf(a.w) - t.indexOf(b.w)).slice(0, 4); L.forEach(w => skip.add(w.w)); return L.length ? `<dl class="y-wb" style="--n:${L.length}">${L.map(w => `<div><dt>${esc(w.w)}</dt><dd>${esc(jo(w.m))}</dd></div>`).join('')}</dl>` : '' };
const page = (n, list) => { const d = document.createElement('div'); d.className = 'y-pp'; d.dataset.n = n; d.innerHTML = list.join(''); if (d.querySelector(':scope>[data-k],:scope>*>[data-k]') && !d.querySelector('[data-pick]')) d.dataset.pick = ''; return d };
window.BOOKFIT = pg => { const spec = BOOK[pg.id]; if (!spec) return;
  const key = [innerWidth, innerHeight, AT.lab, wide()].join(), pin = pg.querySelector('.pin'); if (pin.dataset.key === key) { const n = pg.querySelectorAll('.y-pp').length; if (wide()) turn(pg, AT[pg.id] === -1 ? n - 1 : Math.min(AT[pg.id] || 0, n - 1)); return } pin.dataset.key = key;
  seen = new Set(); const box = document.createElement('div'); box.className = 'y-bk'; const main = document.createElement('div'); main.className = 'y-mn'; pin.replaceChildren(box); box.append(main);
  const L = spec.map(p => page(p.n, p.b())).filter(p => p.childElementCount), skip = new Set(); main.append(...L);
  if (wide()) { box.insertAdjacentHTML('afterbegin', '<div class="y-ix"><div role="tablist" aria-label="쪽"></div><button class="y-all" data-pop="wall">말풀이 전체</button></div>');
    /* 내용이 적은 회사는 두 쪽을 한 쪽으로 합친다 */
    const need = p => { p.classList.add('y-nat'); L.forEach(x => x.classList.toggle('on', x === p)); const h = [...p.children].reduce((a, c) => a + c.getBoundingClientRect().height + 16, 0); p.classList.remove('y-nat'); return h };
    for (let i = 0; i + 1 < L.length; i++) { const p = L[i], q = L[i + 1], hq = [...q.children].filter(c => !c.matches('.y-keep')); if (need(p) + need(q) - (q.querySelector('.y-keep') ? q.querySelector('.y-keep').offsetHeight : 0) + 130 > main.clientHeight) continue;
      hq.forEach(c => { if (c.matches('.y-ld')) { const h = document.createElement('h3'); h.className = 'y-h'; h.textContent = c.querySelector('h2').textContent; c = h } p.append(c) }); if (q.dataset.pick === '') p.dataset.pick = ''; q.remove(); L.splice(i + 1, 1); i-- }
    for (let i = 0; i < L.length; i++) { const p = L[i]; L.forEach(x => x.classList.toggle('on', x === p)); const over = () => { pair(p); return p.scrollHeight > p.clientHeight };
      const tx = txt(p.innerHTML); p.insertAdjacentHTML('beforeend', wordBox(tx, skip) || wordBox(tx, new Set()) || wordBox(pg.id === 'pr' ? '영업이익률 설비투자 전망' : '경쟁사 고객사 공급사', new Set()));
      const wb = p.lastElementChild; while (over() && wb.childElementCount > 2) { wb.lastElementChild.remove(); wb.style.setProperty('--n', wb.childElementCount) }
      if (over()) p.classList.add('y-tight');
      if (over()) { wb.remove(); if (over()) p.append(wb) }   // 쪽을 늘리기 전에 아래 풀이부터 뺀다. 풀이는 밑줄 친 말과 '말풀이 전체'에 그대로 있다
      if (over() && L.length < 14) { p.classList.remove('y-tight'); const q = page(p.dataset.n.replace(/ \d$/, '') + ' ' + ((+(p.dataset.n.match(/ (\d)$/) || [])[1] || 1) + 1), []), top = p.querySelector('.y-keep'); if (top) q.append(top.cloneNode(true));
        const put = x => { top ? q.querySelector('.y-keep').after(x) : q.prepend(x) };
        while (over()) { const last = wb.previousElementSibling; if (!last || last.classList.contains('y-keep')) break; const sps = last.matches('.y-sp') ? [last] : [...last.querySelectorAll('.y-sp')];
          if (sps.some(x => x.childElementCount > 1)) { const twin = last.cloneNode(true), t2 = twin.matches('.y-sp') ? [twin] : [...twin.querySelectorAll('.y-sp')]; t2.forEach(x => x.replaceChildren());
            while (over()) { const k = sps.map((x, i) => [x.childElementCount > 1 ? x.lastElementChild.getBoundingClientRect().bottom : -1, i]).sort((a, b) => b[0] - a[0])[0]; if (k[0] < 0) break; t2[k[1]].prepend(sps[k[1]].lastElementChild) }
            /* 마지막 쪽에 한 줄만 남지 않게 두 쪽이 고르게 나눠 갖는다 */
            if (!q.querySelector(':scope > :not(.y-keep)')) sps.forEach((x, i) => { while (t2[i].childElementCount && x.childElementCount - t2[i].childElementCount > 1) t2[i].prepend(x.lastElementChild) });
            t2.forEach(x => { if (!x.childElementCount && x !== twin) x.closest('section').remove() }); put(twin); if (!over()) break; }
          if (last === p.firstElementChild || last.previousElementSibling.classList.contains('y-ld') && last.previousElementSibling === p.firstElementChild) break;
          if ([...p.children].filter(x => !x.matches('.y-keep,.y-wb')).length < 2) break;   // 하나뿐인 묶음은 옮겨도 빈 쪽만 생긴다
          put(last) }
        if (q.querySelector(':scope > :not(.y-keep)')) { p.after(q); L.splice(i + 1, 0, q) } }
      if (over()) p.classList.add('y-tight'); if (over() && wb.isConnected) wb.remove(); if (over()) p.style.overflowY = 'auto' }
    /* 나뉜 쪽은 번호 대신 그 쪽의 첫 제목으로 부른다. 앞 쪽의 두 제목이 함께 이어지면 번호를 그대로 둔다(12/29 디자인팀) */
    L.forEach((p, i) => { if (!i || !/ \d$/.test(p.dataset.n)) return; const H = [...p.querySelectorAll('section>h3,:scope>.y-h')].map(h => h.firstChild.textContent.trim()), was = [...L[i - 1].querySelectorAll('section>h3')].map(h => h.firstChild.textContent.trim());
      if (H.length && !(H.length > 1 && H.every(h => was.includes(h))) && !L.some(x => x !== p && x.dataset.n === H[0])) p.dataset.n = H[0] });
    const ix = box.querySelector('.y-ix>div'); ix.innerHTML = L.map((p, i) => `<button role="tab" data-y="${i}">${esc(p.dataset.n)}</button>`).join('');
    AT.last = null; turn(pg, AT[pg.id] === -1 ? L.length - 1 : Math.min(AT[pg.id] || 0, L.length - 1)) }
  else { L.forEach(p => { p.classList.add('on'); p.insertAdjacentHTML('beforeend', wordBox(txt(p.innerHTML), skip)) }); lines(pg) }
  };
/* 강점과 약점은 같은 줄의 칸끼리 아랫선을 맞춘다 */
const pair = p => { const S2 = [...p.querySelectorAll('.y-two .y-st')]; if (S2.length !== 2) return; const all = S2.flatMap(x => [...x.children]); all.forEach(c => c.style.flex = '0 0 auto');
  const h = [0, 1, 2, 3, 4].map(i => Math.max(...S2.map(x => x.children[i] ? x.children[i].offsetHeight : 0))); S2.forEach(x => [...x.children].forEach((c, i) => c.style.flex = `1 0 ${h[i]}px`)) };
const turn = (pg, i) => { AT[pg.id] = i; pg.querySelectorAll('.y-pp').forEach((p, k) => p.classList.toggle('on', k === i)); pg.querySelectorAll('.y-ix [data-y]').forEach((b, k) => { b.classList.toggle('on', k === i); b.setAttribute('aria-selected', k === i) }); window.PAGENO && PAGENO(); lines(pg) };
window.BOOKSTEP = d => { const pg = document.querySelector('.pg.on'); if (!pg || !wide()) return false; const n = pg.querySelectorAll('.y-pp').length, i = (AT[pg.id] || 0) + d; if (n && i >= 0 && i < n) { turn(pg, i); return true }
  AT[pg.id] = 0; const near = TABS[(TABS.findIndex(b => b.dataset.p === pg.id) + d + TABS.length) % TABS.length].dataset.p; if (BOOK[near]) AT[near] = d < 0 ? -1 : 0; return false };
addEventListener('click', e => { const b = e.target.closest('.y-ix [data-y]'); if (b) turn(b.closest('.pg'), +b.dataset.y) });
const add = (id, spec) => { el(id).classList.add('sty'); BOOK[id] = spec };
const sec = (t, sub, b, c) => `<section class="${c || ''}"${b.includes(' data-k=') ? ' data-pick' : ''}><h3>${t}${sub ? `<small>${sub}</small>` : ''}</h3>${b}</section>`;
const lead = (h, p) => `<div class="y-ld"><h2>${esc(h)}</h2>${p ? `<p>${p}</p>` : ''}</div>`;
const nm = (t, x) => `<div class="y-nm"><h4>${t}</h4>${S(x.src, x.name)}</div>`;

if (A) {
  /* ── 1. 이 회사는 ── */
  const cost = q1.gm != null && q1.om != null ? [['물건을 만드는 데', 100 - q1.gm, '#8a99b3'], ['팔고 연구하고 관리하는 데', q1.gm - q1.om, '#b9c5d8'], ['영업이익으로 남음', q1.om, '#1f5c4a']] : q1.gm != null ? [['물건을 만드는 데', 100 - q1.gm, '#8a99b3'], ['만드는 값을 빼고 남음', q1.gm, '#1f5c4a']] : [];
  add('ba', [{ n: '무엇을 하는 회사', b: () => [`<div class="y-ld y-big"><h2>${esc(jo(A.one))}</h2></div>`, `<div class="y-ez y-sp">${(A.easy || []).reduce((a, s) => { a.length && a.at(-1).length < 45 ? a.push(jo(a.pop()) + ' ' + s) : a.push(s); return a }, []).map(s => `<p>${T(s)}</p>`).join('')}</div>`,
    N1 ? sec('100달러를 팔면', `${esc(QN(M1.lab))}, 회사가 낸 손익 기준. 누르면 그것만 진해진다`, `${incBar(N1, N1.t)}${incLg(N1)}${incSay(N1) ? `<p>${incSay(N1)}</p>` : ''}`, 'y-gr y-hd') :
    cost.length && cost.every(c => c[1] > 0) ? sec('100달러를 팔면', `${esc(QN(q1.lab))}, 회사가 낸 손익 기준. 누르면 그것만 진해진다`, `<div class="y-hun">${cost.map(c => `<div data-k="${c[0]}" style="flex:${c[1]};background:${c[2]};color:${c[2] === '#b9c5d8' ? '#14213a' : '#fff'}"><span>${c[1] >= 34 ? `<em>${c[0]}</em> ` : ''}<b>${c[1] < 5 ? "" : Math.round(c[1]) + (c[1] < 14 ? "" : "달러")}</b></span></div>`).join('')}</div><div class="y-hl">${cost.map(c => `<span data-k="${c[0]}" data-kb><i style="background:${c[2]}"></i>${c[0]} ${c[1].toFixed(1)}달러</span>`).join('')}</div>`, 'y-gr y-hd') : ''] },
  { n: '돈이 들어오고 나가는 곳', b: () => [sec('돈이 들어오는 길', '한 번 팔고 끝나는 돈과 되풀이해 들어오는 돈', `<div class="y-g y-sp" style="--c:${Math.min(5, A.money.length)}">${A.money.map(m => `<div class="y-k"><em class="${m.again ? 'y-ag' : ''}">${m.again ? '되풀이해 들어옴' : '팔 때 들어옴'}</em>${nm(esc(m.name), m)}<p>${T(m.text)}</p></div>`).join('')}</div>`),
    A.cost.length ? sec('돈이 많이 나가는 곳', '', `<div class="y-ls y-sp">${A.cost.map(c => `<div style="--w:${Math.max(.01, (c.amount || 0) / Math.max(...A.cost.map(x => x.amount || 0), 1)).toFixed(3)}"><h4>${esc(c.name)}</h4><b class="num">${usd(c.amount)}<small>${esc(PR(c.period))}</small></b><p>${T(c.text)}</p><span class="y-am"><u></u><s></s></span>${S(c.src, c.name)}</div>`).join('')}</div>`, 'y-gr') : ''] }]);

  /* ── 2. 사업 부문 ── */
  const P = A.parts.slice().sort((a, b) => (b.rev || 0) - (a.rev || 0)), sum = P.reduce((s, p) => s + (p.rev || 0), 0), C = ['#1f5c4a', '#2c4770', '#8f8673', '#8a99b3', '#b9ae97', '#5f5a4f'], ink = i => i % 6 === 4 || i % 6 === 3 ? '#14213a' : '#fff';
  const mg = p => p.margin ?? (p.profit != null && p.rev ? p.profit / p.rev * 100 : null), top = P[0], known = P.filter(p => p.profit != null).sort((a, b) => b.profit - a.profit), big = (known[0] || {}).profit || 1, best = P.every(p => p.profit != null || (p.rev || 0) < sum * .04) ? known[0] : null;   // 큰 부문의 이익을 모르면 어디가 가장 많이 버는지 말하지 않는다
  add('bb', [{ n: '한눈에', b: () => [lead(top && sum ? `매출은 ${top.name}${jong(top.name) ? '이' : '가'} 가장 크다.${best ? best === top ? ' 이익도 이 부문이 가장 많이 낸다.' : ` 이익은 ${best.name}${jong(best.name) ? '이' : '가'} 가장 많이 낸다.` : ''}` : '회사가 나눈 사업 부문이다.', `${esc(PR(top?.period))} 부문 숫자다. 부문끼리 사고판 금액이 들어 있어 더하면 회사 전체 매출보다 클 수 있다.${(n => n === 100 ? '' : ` 몫은 반올림해서 더하면 ${n}%다.`)(P.reduce((a, p) => a + Math.round((p.rev || 0) / sum * 100), 0))}${FYN}${P.length > 1 ? ' 누르면 그것만 진해진다.' : ''}`),
    sum ? `<div class="y-hun y-t">${P.map((p, i) => p.rev ? `<div data-k="${i}" style="flex:${p.rev};background:${C[i % 6]};color:${ink(i)}">${p.rev / sum < .04 ? '' : `<span class="${p.rev / sum < .08 ? 'y-sm' : ''}">${p.rev / sum < .1 ? '' : `<em>${esc(p.name)}</em> `}<b>${Math.round(p.rev / sum * 100)}%</b></span>`}</div>` : '').join('')}</div>` : '',
    `<div class="y-tb y-gr"><div class="y-th"><span>부문</span><span>매출</span><span>1년 전보다</span><span>부문 이익</span><span>이익률</span></div>${P.map((p, i) => `<div data-k="${i}" data-kb><h4><i style="background:${C[i % 6]}"></i>${esc(p.name)}</h4><b class="num">${usd(p.rev) || '<small>밝히지 않음</small>'}</b><span class="num">${sg(p.rev_yoy) || '<small>밝히지 않음</small>'}</span><div class="y-br">${p.profit != null ? `<u style="width:calc((100% - 7em) * ${Math.max(.02, Math.max(0, p.profit) / big).toFixed(3)});background:${C[i % 6]}"></u><b class="num">${usd(p.profit)}</b>` : '<small>따로 밝히지 않음</small>'}</div><b class="num">${mg(p) != null ? mg(p).toFixed(1) + '%' : '<small>따로 밝히지 않음</small>'}</b></div>`).join('')}</div>`] },
  { n: '부문마다', b: () => [`<div class="y-pt y-gr y-sp">${P.map((p, i) => `<article><div class="y-nm"><h3><i style="background:${C[i % 6]}"></i>${esc(p.name)}</h3>${S(p.src, p.name)}</div><p class="y-it">${esc(p.items || '')}</p><p>${T(p.text)}</p><p class="y-wa"><b>주로 사는 사람</b>${esc(p.buyer || '밝히지 않음')}</p></article>`).join('')}</div>`] }]);

  /* ── 3. 강점과 약점 ── */
  const L = A.links, rv = L.filter(l => l.side === '경쟁사');
  const why = (e, k) => `<div class="y-k ${k}">${nm(esc(e.name), e)}<p>${T(e.text)}</p>${e.watch ? `<p class="y-wa"><b>무엇을 보나</b>${esc(jo(e.watch))}</p>` : ''}</div>`;
  add('bc', [{ n: '강점과 약점', b: () => [A.weigh ? lead(jo(A.weigh)) : '', `<div class="y-two y-gr">${sec('남과 다른 점', '', `<div class="y-st y-sp">${A.edge.map(e => why(e, 'y-e')).join('')}</div>`)}${sec('흔들릴 수 있는 곳', '', `<div class="y-st y-sp">${A.shake.map(e => why(e, 'y-x')).join('')}</div>`)}</div>`, rv.length && rv.length < 7 ? `<div class="y-rf"><b>경쟁사</b><div class="y-ch">${rv.map(go2).join('')}</div>${S(rv[0].src, '경쟁사')}</div>` : ''] },
  ...(rv.length > 6 ? [{ n: '경쟁사', b: () => [lead(`연차보고서에 이름을 적은 경쟁사는 ${rv.length}곳이다.`, '분야마다 겨루는 상대가 다르다. 초록 글씨는 눌러서 그 회사 화면으로 간다.'), rivals(rv)] }] : [])]);

  /* ── 4. 공급사와 고객사 ── */
  const by = s => L.filter(l => l.side === s), nam = s => by(s).filter(l => l.named), no = s => by(s).filter(l => !l.named), SG = P.map((p, i) => ({ ...p, i })).filter(p => p.rev && p.rev / sum >= .04);
  const card = l => `<div class="y-k y-lk"${l.part ? ` data-part="${esc(l.part)}" data-k="${esc(l.part)}"` : ''}>${nm(go2(l) + (l.plan ? ' <i class="y-pl">예정</i>' : ''), l)}<p>${T(l.what)}${l.share ? ` 차지하는 몫은 ${esc(l.share)}.` : ''}</p>${l.part ? `<small class="y-ph">산 부문: ${esc(l.part)}</small>` : ''}</div>`;
  const kinds = [...new Set(by('공급사').map(l => l.kind || '재료와 부품'))].sort((a, b) => (b === '재료와 부품') - (a === '재료와 부품'));
  const buy = [...nam('고객사').slice(0, 5), ...no('고객사')].slice(0, Math.max(4, Math.min(5, nam('고객사').length))), rest = by('고객사').filter(l => !buy.includes(l));
  const sup = by('공급사').sort((a, b) => kinds.indexOf(a.kind || '재료와 부품') - kinds.indexOf(b.kind || '재료와 부품') || (a.plan ? 1 : 0) - (b.plan ? 1 : 0)), sell = sup.slice(0, 5), more = sup.slice(5), tied = buy.some(l => SG.some(p => p.name === l.part));
  add('bd', [{ n: '사고파는 흐름', b: () => [lead(jo(A.deal), `<span class="y-w">가운데 칸의 높이는 부문 매출을 더한 값에서 차지하는 몫이다.${tied ? ' 선은 어느 부문에서 샀는지 확인된 손님에게만 이었다.' : ''}</span>${tied ? ' 누르면 그것만 진해진다.' : ''}`),
    `<div class="y-fl y-gr"${tied ? ' data-pick' : ''}><svg aria-hidden="true"></svg><div class="y-cl"><h3>공급사 <small>여기서 사 온다</small></h3>${kinds.filter(k => sell.some(l => (l.kind || '재료와 부품') === k)).map(k => `<div class="y-k y-gp"><em>${esc(k)}</em>${sell.filter(l => (l.kind || '재료와 부품') === k).map(l => `<div>${nm(go2(l) + (l.plan ? ' <i class="y-pl">예정</i>' : ''), l)}<p>${T(l.what)}</p></div>`).join('')}</div>`).join('') || '<p class="y-no">밝힌 곳이 없다.</p>'}</div>
<div class="y-mid"><div class="y-me2"><b>${esc(D.ko)}</b><small>${esc(QN(q1.lab))} 매출 ${f0(q1.rev)}${esc(U)}</small></div>${SG.map(p => `<div data-seg="${esc(p.name)}" data-k="${esc(p.name)}" data-kb${p.rev / sum < .12 ? ' class="y-low"' : ''} style="flex:${(p.rev / sum * 100).toFixed(1)} 1 0;background:${C[p.i % 6]};color:${ink(p.i)}"><span>${esc(p.name)}</span><b>${Math.round(p.rev / sum * 100)}%</b></div>`).join('')}</div>
<div class="y-cl"><h3>고객사 <small>이곳이 산다</small></h3>${buy.map(card).join('') || '<p class="y-no">밝힌 곳이 없다.</p>'}</div></div>`] },
  ...(by('판매망').length || by('협력사').length || rest.length || more.length ? [{ n: '판매망과 그 밖의 손님', b: () => [['판매망', '판매망', '이곳을 거쳐 판다', by('판매망')], ['협력사', '함께 일하는 곳', '사고파는 사이가 아니라 같이 만들거나 파는 사이', by('협력사')], ['공급사', '그 밖의 공급사', '이곳에서도 사 온다', more], ['손님', rest.some(l => l.named) ? '그 밖의 손님' : '업종별 손님', rest.some(l => l.named) ? '이곳도 산다' : '회사가 이름은 밝히지 않고 업종만 적은 곳', rest]].map(([, t, sub, l]) => l.length ? sec(t, sub, `<div class="y-g y-sp" style="--c:${l.length % 2 === 0 && l.length < 9 && l.length !== 6 ? 2 : Math.min(3, l.length)}">${l.map(card).join('')}</div>`, 'y-gr') : '') }] : [])]);

  /* ── 5. 산업 연결도 ── */
  const G = A.stages, me = G.findIndex(s => s.me), mes = G.map((s, i) => s.me ? i : -1).filter(i => i >= 0);
  add('be', [{ n: '산업의 앞뒤', b: () => [lead(me >= 0 ? `${D.ko}${jong(D.ko) ? '은' : '는'} ${G.length}단계 가운데 ${mes.map(i => i + 1 + '번째').join('와 ')}, ${G[me].name} 자리에 있다.` : '이 산업의 앞뒤 단계다.'),
    `<ol class="y-sg y-gr" style="--t:${G.map(s => s.me ? '1.4fr' : '1fr').join(' ')}">${G.map((s, i) => `<li class="${s.me ? 'y-me' : ''}"><div class="y-sc"><i>${i + 1}</i><h3>${esc(s.name)}</h3><em>${s.me ? '이 회사' : i < me ? '앞 단계' : '뒤 단계'}</em><p>${T(s.text)}</p>${i === me && SG.length > 1 ? `<ul>${SG.map(p => `<li><span>${esc(p.name)}</span><b>${Math.round(p.rev / sum * 100)}%</b></li>`).join('')}</ul>` : ''}${s.src ? S(s.src, s.name) : '<span class="y-gu">산업의 일반 설명</span>'}</div><div class="y-ch">${(s.who || []).map(w => w.t === D.t ? `<b>${esc(w.name)}</b>` : go2(w)).join('')}</div></li>`).join('')}</ol>`,
    '<div class="y-ar"><div><b>재료 값이 오르면</b><b>비용이 는다</b></div><div class="y-bk2"><b>주문이 준다</b><b>손님의 투자가 줄면</b></div></div>'] }]);
}
function go2(w) { const t = w.t && /^[A-Z.\-]{1,6}$/.test(w.t) ? w.t : null, p = t && (D.pages || {})[t]; return p ? `<a href="${p === 'book' ? '' : '/radar/v3/c/'}${encodeURIComponent(t)}.html">${esc(w.name)} <small>${esc(t)}</small> ›</a>` : `<span>${esc(w.name)}${t ? ` <small>${esc(t)}</small>` : ''}</span>` }
function rivals(rv) { const fs = [...new Set(rv.map(l => l.field || ''))];
  return `<div class="y-rv y-gr y-sp">${fs.map(f => { const ls = rv.filter(l => (l.field || '') === f); return `<div><h4>${esc(f || '이름을 적은 곳')} <small>${ls.length}곳</small></h4><div class="y-ch">${ls.map(go2).join('')}</div>${S(ls[0].src, f + ' 경쟁사')}</div>` }).join('')}</div>` }
/* 손님과 산 부문을 잇는 선 */
function lines(pg) { const f = pg.querySelector('.y-pp.on .y-fl'); if (!f) return; const g = f.querySelector('svg'), o = f.getBoundingClientRect(); g.innerHTML = ''; if (!wide() || !o.width) return;
  const mid = f.querySelector('.y-mid').getBoundingClientRect(); let s = ''; const seg = {}; f.querySelectorAll('[data-seg]').forEach(x => seg[x.dataset.seg] = x);
  const cards = [...f.querySelectorAll('.y-lk[data-part]')], n = {}; cards.forEach(c => { const k = c.dataset.part; if (seg[k]) (n[k] = n[k] || []).push(c) });
  for (const k in n) n[k].forEach((c, i) => { const a = seg[k].getBoundingClientRect(), b = c.getBoundingClientRect(), x1 = a.right - o.left, x2 = b.left - o.left, y1 = a.top - o.top + a.height * (i + 1) / (n[k].length + 1), y2 = b.top - o.top + b.height / 2; s += `<g data-k="${esc(k)}"><path d="M${x1} ${y1}C${x1 + 26} ${y1} ${x2 - 26} ${y2} ${x2} ${y2}" fill="none" stroke="${seg[k].style.backgroundColor}" stroke-width="3"/><circle cx="${x2}" cy="${y2}" r="5" fill="${seg[k].style.backgroundColor}"/></g>` });
  /* 공급사는 어느 부문으로 가는지 알 수 없으니 하나로 모아 회사 전체로 잇는다 */
  const G2 = [...f.querySelectorAll('.y-cl:first-of-type .y-gp')].map(c => c.getBoundingClientRect()), sg1 = f.querySelector('[data-seg]'); if (G2.length && sg1) { const x0 = G2[0].right - o.left, x2 = mid.left - o.left - 9, x1 = x0 + (x2 - x0) * .36, t = sg1.getBoundingClientRect().top - o.top, b = mid.bottom - o.top, m = (t + b) / 2, ys = G2.map(c => c.top - o.top + c.height / 2), L2 = (d, w) => `<path d="${d}" fill="none" stroke="#a89c82" stroke-width="${w}" stroke-linecap="round"/>`;
    s += ys.map(y => L2(`M${x0} ${y}H${x1}`, 3)).join('') + L2(`M${x1} ${Math.min(m, ...ys)}V${Math.max(m, ...ys)}`, 3) + L2(`M${x1} ${m}H${x2 - 14}`, 5) + `<path d="M${x2 - 17} ${m - 10}L${x2 - 2} ${m}L${x2 - 17} ${m + 10}Z" fill="#a89c82"/>` + L2(`M${x2} ${t + 2}V${b - 2}`, 4) }
  g.setAttribute('width', o.width); g.setAttribute('height', o.height); g.innerHTML = s }

/* ── 분기 실적: 막대를 누르면 그 발표의 기록 ── */
const LG = D.log || [], at = l => LG.find(x => x.lab === l), QS8 = Q.slice(-8);
const KN = { new: ['새로 나옴', 'n'], risk: ['위험', 'r'], gone: ['끝남', 'g'], up: ['나아짐', 'u'], dn: ['나빠짐', 'd'], down: ['나빠짐', 'd'] };
const mx = Math.max(...QS8.map(q => q.rev || 0), 1);
const cell = (n, v, d) => v === '' || v == null ? '' : `<div><dt>${n}</dt><dd class="num">${v}</dd><small>${d || ''}</small></div>`;
const ago = q => { const i = Q.indexOf(q); return i >= 4 ? Q[i - 4] : null };
const pp = (a, b) => a == null || b == null ? '' : `1년 전보다 ${sg0(a - b)}%p`, sg0 = v => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}`;
const key = s => String(s || '').replace(/FY\d{4}|\d{4}년|연간|\s|\(.*?\)/g, '');
const gv = t => esc(String(t || '').replace(/억(\d)/g, '억 $1').replace(/(\d)(\d{3})(만|곳|건|명|개)/g, '$1,$2$3').replace(/([억만])달러/g, '$1 달러')).replace(/~/g, '~<wbr>');
function sheet(lab) { const q = Q.find(x => x.lab === lab) || {}, x = at(lab), a = ago(q), i = LG.indexOf(x), nx = i >= 0 ? LG[i + 1] : null, F = (x || {}).facts || [], num = F.filter(f => f.kind === 'num'), say = F.filter(f => f.kind === 'said');
  const list = (L, n) => `<ul class="y-fa y-sp${L.length < 4 ? ' y-few' : ''}">${L.map(f => `<li><span>${nb(f.ko)}</span></li>`).join('')}</ul>`;
  const chg = (L, c) => sec('앞 발표와 달라진 점', '', `<ul class="y-cg2 y-sp">${L.map(c => { const k = KN[c.kind] || ['달라짐', '']; return `<li><i class="${k[1] ? 'y-' + k[1] : ''}">${k[0]}</i><span>${nb(c.text)}</span></li>` }).join('')}</ul>`, c);
  const bars = `<div class="y-keep"><div class="y-qp" style="--n:${QS8.length}">${QS8.map(q => `<button class="y-qb${at(q.lab) ? '' : ' y-un'}${q.lab === lab ? ' on' : ''}" data-lab="${esc(q.lab)}"><b class="num">${f0(q.rev)}</b><i style="height:${Math.max(3, (q.rev || 0) / mx * 100)}%"></i><span>${esc(q.lab)}</span></button>`).join('')}</div><p class="y-hint">막대는 분기 매출(${esc(U)})이고, 누르면 그 분기의 발표가 나온다.${QS8.some(q => !at(q.lab)) ? ' 옅은 막대는 발표 내용을 아직 정리하지 않은 분기다.' : ''}${FYN}</p>
<div class="y-qh"><h2>${esc(QN(lab))}</h2><span>${x ? esc(x.on) + ' 발표' : '이 발표의 콜 기록은 아직 없고 숫자만 있다'}</span></div></div>`;
  return [{ n: '숫자와 전망', b: () => [bars, `<dl class="y-qn">${cell('매출', q.rev != null ? f0(q.rev) + '<i>' + esc(U) + '</i>' : '', q.yoy != null ? `1년 전보다 ${sg(q.yoy)}` : '')}${cell('총이익률', q.gm != null ? f1(q.gm) + '%' : '', a ? pp(q.gm, a.gm) : '')}${cell('영업이익률', q.om != null ? f1(q.om) + '%' : '', a ? pp(q.om, a.om) : '')}${cell('주당순이익', q.eps != null ? (q.eps < 0 ? '−' : '') + '$' + Math.abs(q.eps).toFixed(2) : '', a && a.eps != null ? `1년 전 ${a.eps < 0 ? '−' : ''}$${Math.abs(a.eps).toFixed(2)}` : '')}${cell('쓰고 남은 현금', q.fcf != null ? (q.fcf < 0 ? '−' : '') + f0(Math.abs(q.fcf)) + '<i>' + esc(U) + '</i>' : '', a && a.fcf != null ? `1년 전 ${a.fcf < 0 ? '−' : ''}${f0(Math.abs(a.fcf))}` : '')}</dl>`,
    ...(x && x.changed.length === 1 && (x.guide || []).length ? [chg(x.changed, 'y-one')] : []),
    x ? `<div class="y-two y-gr">${x.changed.length > 1 || x.changed.length && !(x.guide || []).length ? chg(x.changed) : ''}${(x.guide || []).length ? sec('회사가 내놓은 전망', nx ? '오른쪽은 그다음 발표에서 어떻게 됐나' : '', `<table class="y-gd"><tbody class="y-sp">${x.guide.map(g => { const l = nx && (nx.guide || []).find(z => key(z.item) === key(g.item)); return `<tr><th>${esc(g.item)}</th><td>${gv(g.value)}${g.vs_prev ? ` <em class="${g.vs_prev === '올림' ? 'y-u' : g.vs_prev === '내림' ? 'y-d' : ''}">${esc(g.vs_prev)}</em>` : ''}</td>${nx ? `<td class="y-lt">${l ? gv(l.value) : '다시 말하지 않음'}</td>` : ''}</tr>` }).join('')}</tbody></table>`) : ''}</div>` : ''] },
  ...(num.length || say.length ? [{ n: '발표한 말과 숫자', b: () => [bars, `<div class="y-two y-gr">${num.length ? sec('발표한 숫자', '', list(num)) : ''}${say.length ? sec('경영진이 한 말', '', list(say)) : ''}</div>`] }] : [])] }
if (LG.length && QS8.length) {
  AT.lab = (QS8.filter(q => at(q.lab)).at(-1) || QS8.at(-1)).lab; add('pr', sheet(AT.lab));
  el('pr').addEventListener('click', e => { const b = e.target.closest('.y-qb'); if (b) { AT.lab = b.dataset.lab; BOOK.pr = sheet(AT.lab); BOOKFIT(el('pr')) } });
}
/* 글꼴이 늦게 오거나 글자 크기를 바꾸면 쪽을 다시 나눈다 */
const refit = () => { document.querySelectorAll('.pg.sty .pin').forEach(p => delete p.dataset.key); if (document.querySelector('.pg.sty.on')) fit() };
if (window.ResizeObserver) { const em = document.createElement('i'); em.setAttribute('aria-hidden', 'true'); em.className = 'y-em'; em.textContent = '가나다라마바사아자차카타파하'; document.body.append(em); let was = 0; new ResizeObserver(() => { const w = Math.round(em.offsetWidth); if (was && Math.abs(w - was) > 2) refit(); was = w }).observe(em) }
if (document.querySelector('.pg.sty.on')) requestAnimationFrame(fit);
})();
