/* 기업 TOP100 회사 화면의 공부 칸. company.html 틀 뒤에 붙는다(gen.py --book). 자료는 장부 future/firm/about/<티커>.json과 발표 기록(D.log).
   칸은 위에서 아래로 읽고, 처음 보는 말은 밑줄을 누르면 풀이가, '출처'를 누르면 원문 글귀가 나온다. */
(() => {
if (!TOP) return;
const A = (D.firm || {}).ab, el = id => document.getElementById(id), src = [], q1 = Q.at(-1) || {};
const words = ((A || {}).words || []).filter(w => w.w && w.m).sort((a, b) => b.w.length - a.w.length);
const jo = s => String(s || '').replace(/([^.!?])$/, '$1.');
/* 어려운 말은 한 쪽에서 처음 나올 때만 밑줄 */
let seen = new Set();
const T = s => { let h = esc(jo(s)); const hold = [];
  for (const w of words) { if (seen.has(w.w)) continue; const i = h.indexOf(esc(w.w)); if (i < 0) continue; seen.add(w.w); hold.push(`<button class="y-wd" data-pop="w${words.indexOf(w)}">${esc(w.w)}</button>`); h = h.slice(0, i) + `\u0001${hold.length - 1}\u0002` + h.slice(i + esc(w.w).length) }
  return h.replace(/\u0001(\d+)\u0002/g, (m, i) => hold[i]) };
words.forEach((w, i) => POP['w' + i] = () => `<p class="pk">말풀이</p><h4>${esc(w.w)}</h4><div style="font-size:17px;line-height:1.7">${esc(jo(w.m))}</div>`);
const S = (x, t) => { if (!x || !x.quote) return ''; const k = 's' + src.push(x); POP[k] = () => `<p class="pk">${esc(x.name || '출처')}${x.date ? ', ' + esc(x.date) : ''}</p><h4>${esc(t || '원문')}</h4><blockquote>“${esc(x.quote)}”</blockquote>${/^https:/.test(x.url || '') ? `<p><a href="${esc(x.url)}" target="_blank" rel="noopener">원문 열기 ↗</a></p>` : ''}`; return `<button class="y-so" data-pop="${k}" aria-label="${esc(t || '')} 출처">출처</button>` };
const usd = m => m == null ? '' : Math.abs(m) >= 100 ? `${(m / 100).toFixed(Math.abs(m) >= 1e4 ? 0 : 1).replace(/\.0$/, '')}억 달러` : `${Math.round(m * 100).toLocaleString('en-US')}만 달러`;
const sg = v => v == null ? '' : `<b class="${v > 0 ? 'y-up' : v < 0 ? 'y-dn' : ''}">${v > 0 ? '▲' : v < 0 ? '▼' : ''} ${Math.abs(v).toFixed(Math.abs(v) < 10 ? 1 : 0)}%</b>`;
const html = (id, h) => { el(id).classList.add('sty'); el(id).querySelector('.pin').innerHTML = `<div class="y-bw">${h}</div>` };
const sec = (t, sub, b) => `<section><h3>${t}${sub ? `<small>${sub}</small>` : ''}</h3>${b}</section>`;

if (A) {
  /* ── 1. 이 회사는 ── */
  seen = new Set();
  const cost = q1.gm != null && q1.om != null ? [['물건을 만드는 데', 100 - q1.gm, '#8a99b3'], ['팔고 연구하고 관리하는 데', q1.gm - q1.om, '#b9c5d8'], ['영업이익으로 남음', q1.om, '#1f5c4a']] : [];
  html('ba', `<div class="y-lead"><h2>${esc(jo(A.one))}</h2>${(A.easy || []).map(s => `<p>${T(s)}</p>`).join('')}</div>
${sec('돈이 들어오는 길', '한 번 팔고 끝나는 돈과 되풀이해 들어오는 돈을 나눴다', `<div class="y-g y-g${Math.min(4, A.money.length)}">${A.money.map(m => `<div class="y-k"><em class="${m.again ? 'y-ag' : ''}">${m.again ? '되풀이해 들어옴' : '팔 때 들어옴'}</em><h4>${esc(m.name)}</h4><p>${T(m.text)}</p>${S(m.src, m.name)}</div>`).join('')}</div>`)}
${cost.length && cost.every(c => c[1] > 0) ? sec('100달러를 팔면', `${esc(q1.lab)}, 회사가 낸 손익 기준`, `<div class="y-hun">${cost.map(c => `<div style="flex:${c[1]};background:${c[2]};color:${c[2] === '#b9c5d8' ? '#14213a' : '#fff'}"><b>${Math.round(c[1])}달러</b></div>`).join('')}</div><div class="y-hl">${cost.map(c => `<span><i style="background:${c[2]}"></i>${c[0]} ${c[1].toFixed(1)}달러</span>`).join('')}</div>`) : ''}
${A.cost.length ? sec('돈이 많이 나가는 곳', '', `<div class="y-ls">${A.cost.map(c => `<div><h4>${esc(c.name)}</h4><b class="num">${usd(c.amount)}<small>${esc(c.period || '')}</small></b><p>${T(c.text)}</p>${S(c.src, c.name)}</div>`).join('')}</div>`) : ''}
${words.length ? sec('이 화면에 나오는 말', '', `<dl class="y-wl">${words.slice().sort((a, b) => a.w.localeCompare(b.w, 'ko')).map(w => `<div><dt>${esc(w.w)}</dt><dd>${esc(jo(w.m))}</dd></div>`).join('')}</dl>`) : ''}`);

  /* ── 2. 사업 부문 ── */
  seen = new Set();
  const P = A.parts.slice().sort((a, b) => (b.rev || 0) - (a.rev || 0)), sum = P.reduce((s, p) => s + (p.rev || 0), 0), C = ['#1f5c4a', '#2c4770', '#8f8673', '#8a99b3', '#b9ae97', '#5f5a4f'];
  const mg = p => p.margin ?? (p.profit != null && p.rev ? p.profit / p.rev * 100 : null), top = P[0], best = P.filter(p => p.profit != null).sort((a, b) => b.profit - a.profit)[0];
  html('bb', `<div class="y-lead y-s"><h2>${top && sum ? `매출은 ${esc(top.name)}${jong(top.name) ? '이' : '가'} 가장 크다.${best ? best === top ? ' 이익도 이 부문이 가장 많이 낸다.' : ` 이익은 ${esc(best.name)}${jong(best.name) ? '이' : '가'} 가장 많이 낸다.` : ''}` : '회사가 나눈 사업 부문이다.'}</h2><p>${esc(top?.period || '')} 부문 숫자다. 부문끼리 사고판 금액이 들어 있어 더하면 회사 전체 매출보다 클 수 있다.</p></div>
${sum ? `<div class="y-hun y-t">${P.map((p, i) => p.rev ? `<div style="flex:${p.rev};background:${C[i % 6]};color:${i % 6 === 4 || i % 6 === 3 ? '#14213a' : '#fff'}">${p.rev / sum < .06 ? '' : `<b>${Math.round(p.rev / sum * 100)}%</b>`}</div>` : '').join('')}</div>` : ''}
<div class="y-pt">${P.map((p, i) => `<article><header><i style="background:${C[i % 6]}"></i><h3>${esc(p.name)}</h3>${S(p.src, p.name)}</header><p class="y-it">${esc(p.items || '')}</p><p>${T(p.text)}</p><dl><div><dt>매출</dt><dd class="num">${usd(p.rev)} ${sg(p.rev_yoy)}</dd></div>${p.profit != null ? `<div><dt>부문 이익</dt><dd class="num">${usd(p.profit)}</dd></div>` : ''}${mg(p) != null ? `<div><dt>이익률</dt><dd class="num">${mg(p).toFixed(1)}%</dd></div>` : ''}<div class="y-w"><dt>주로 사는 사람</dt><dd>${esc(p.buyer || '밝히지 않음')}</dd></div></dl></article>`).join('')}</div>`);

  /* ── 3. 강점과 약점 ── */
  seen = new Set();
  const L = A.links, rv = L.filter(l => l.side === '경쟁사');
  html('bc', `<div class="y-two">${sec('남과 다른 점', '', `<div class="y-st">${A.edge.map(e => `<div class="e"><h4>${esc(e.name)}</h4><p>${T(e.text)}</p>${S(e.src, e.name)}</div>`).join('')}</div>`)}${sec('흔들릴 수 있는 곳', '', `<div class="y-st">${A.shake.map(e => `<div class="x"><h4>${esc(e.name)}</h4><p>${T(e.text)}</p>${e.watch ? `<p class="y-wa"><b>무엇을 보나</b>${esc(jo(e.watch))}</p>` : ''}${S(e.src, e.name)}</div>`).join('')}</div>`)}</div>
${rv.length ? sec('경쟁사', `회사가 연차보고서에 이름을 적은 곳, ${rv.length}곳`, rivals(rv)) : ''}`);

  /* ── 4. 공급사와 고객사 ── */
  seen = new Set();
  const by = s => L.filter(l => l.side === s).sort((a, b) => (b.named ? 1 : 0) - (a.named ? 1 : 0)), n = L.filter(l => l.named && l.side !== '경쟁사').length;
  const col = (s, t, sub) => by(s).length ? `<div class="y-cl"><h3>${t} <small>${sub}</small></h3>${by(s).filter(l => l.named).map(l => who(l)).join('')}${s === '고객사' && by(s).some(l => l.named) ? '' : crowd(by(s).filter(l => !l.named))}</div>` : '';
  html('bd', `<div class="y-lead y-s"><h2>${n ? `이름이 확인된 상대 ${n}곳과, 이름 없이 업종만 밝힌 곳을 함께 적었다.` : '회사가 거래 상대의 이름을 밝히지 않아 업종으로 적었다.'}</h2><p>왼쪽에서 사 와서 오른쪽으로 판다. 공시와 콜, 두 회사의 발표에 나온 것만 싣는다. 몫을 밝히지 않은 곳은 비워 두었다.</p></div>
<div class="y-fl3">${col('공급사', '공급사', '여기서 사 온다') || '<div class="y-cl"><h3>공급사</h3><p class="y-no">밝힌 곳이 없다.</p></div>'}<div class="y-mid"><b>${esc(D.ko)}</b><span>${esc(D.t)}</span><strong class="num">${f0(q1.rev)}${esc(U)}</strong><small>${esc(q1.lab || '')} 매출</small></div><div class="y-cr">${col('고객사', '고객사', '이곳이 산다') || '<div class="y-cl"><h3>고객사</h3><p class="y-no">밝힌 곳이 없다.</p></div>'}</div></div>
${by('판매망').length ? sec('판매망', '이곳을 거쳐 판다', `<div class="y-g y-g3">${by('판매망').map(l => who(l)).join('')}</div>`) : ''}
${by('고객사').some(l => l.named) && by('고객사').some(l => !l.named) ? sec('이런 손님도 산다', '이름은 밝히지 않고 업종만 적은 곳', crowd(by('고객사').filter(l => !l.named))) : ''}
${by('협력사').length ? sec('함께 일하는 곳', '사고파는 사이가 아니라 같이 만들거나 파는 사이', `<div class="y-g y-g3">${by('협력사').map(l => who(l)).join('')}</div>`) : ''}`);

  /* ── 5. 산업 연결도 ── */
  seen = new Set();
  const G = A.stages, me = G.findIndex(s => s.me);
  html('be', `<div class="y-lead y-s"><h2>${me >= 0 ? `${esc(D.ko)}${jong(D.ko) ? '은' : '는'} ${G.length}단계 가운데 ${me + 1}번째, ${esc(G[me].name)} 자리에 있다.` : '이 산업의 앞뒤 단계다.'}</h2><p>앞 단계의 값이 오르면 비용이 늘고, 뒤 단계의 투자가 줄면 주문이 준다.</p></div>
<ol class="y-sg">${G.map((s, i) => `<li class="${s.me ? 'y-me' : ''}"><i>${i + 1}</i><h3>${esc(s.name)}</h3><em>${i < me ? '앞 단계' : i > me ? '뒤 단계' : '이 회사'}</em><p>${T(s.text)}</p><div class="y-ch">${(s.who || []).map(w => w.t === D.t ? `<b>${esc(w.name)}</b>` : go2(w)).join('')}</div>${s.src ? S(s.src, s.name) : '<span class="y-gu">산업의 일반 설명</span>'}</li>`).join('')}</ol>`);
}
function go2(w) { const t = w.t && /^[A-Z.\-]{1,6}$/.test(w.t) ? w.t : null, p = t && (D.pages || {})[t]; return p ? `<a href="${p === 'book' ? '' : '/radar/v3/c/'}${encodeURIComponent(t)}.html">${esc(w.name)} <small>${esc(t)}</small> ›</a>` : `<span>${esc(w.name)}${t ? ` <small>${esc(t)}</small>` : ''}</span>` }
function crowd(ls) { return ls.length ? `<div class="y-k y-gp">${ls.map(l => `<div><h4>${esc(l.name)}</h4><p>${T(l.what)}${l.share ? ` 차지하는 몫은 ${esc(l.share)}.` : ''}</p>${S(l.src, l.name)}</div>`).join('')}</div>` : '' }
function rivals(rv) { const fs = [...new Set(rv.map(l => l.field || ''))];
  return `<div class="y-rv">${fs.map(f => { const ls = rv.filter(l => (l.field || '') === f); return `<div><h4>${esc(f || '이름을 적은 곳')}</h4><div class="y-ch">${ls.map(go2).join('')}</div>${S(ls[0].src, f + ' 경쟁사')}</div>` }).join('')}</div>` }
function who(l) { return `<div class="y-k"><h4>${go2(l)}</h4><p>${T(l.what)}</p>${l.share ? `<p class="y-sh"><b>차지하는 몫</b>${esc(l.share)}</p>` : ''}<div class="y-ft"><span>${esc((l.src || {}).date || '')}</span>${S(l.src, l.name)}</div></div>` }

/* ── 분기 실적: 막대를 누르면 그 발표의 기록 ── */
const LG = D.log || [], at = l => LG.find(x => x.lab === l), QS8 = Q.slice(-8);
const KN = { new: ['새로 나옴', 'n'], risk: ['위험', 'r'], gone: ['끝남', 'g'], up: ['나아짐', 'u'], dn: ['나빠짐', 'd'], down: ['나빠짐', 'd'] };
const mx = Math.max(...QS8.map(q => q.rev || 0), 1);
const cell = (n, v, d) => v === '' || v == null ? '' : `<div><dt>${n}</dt><dd class="num">${v}</dd><small>${d || ''}</small></div>`;
const ago = q => { const i = Q.indexOf(q); return i >= 4 ? Q[i - 4] : null };
const pp = (a, b) => a == null || b == null ? '' : `1년 전보다 ${sg0(a - b)}%p`, sg0 = v => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}`;
let NG = null;
function sheet(lab) {
  const q = Q.find(x => x.lab === lab) || {}, x = at(lab), a = ago(q), i = LG.indexOf(x), nx = i >= 0 ? LG[i + 1] : null, F = (x || {}).facts || [], num = F.filter(f => f.kind === 'num'), say = F.filter(f => f.kind === 'said');
  document.querySelectorAll('#pr .y-qb').forEach(b => b.classList.toggle('on', b.dataset.lab === lab));
  el('qs').innerHTML = `<div class="y-qh"><h2>${esc(lab.replace(/^(\d\d)\.(\d)Q$/, '20$1년 $2분기'))}</h2><span>${x ? esc(x.on) + ' 발표' : '이 발표의 콜 기록은 아직 없고 숫자만 있다'}</span></div>
<dl class="y-qn">${cell('매출', q.rev != null ? f0(q.rev) + '<i>' + esc(U) + '</i>' : '', q.yoy != null ? `1년 전보다 ${sg(q.yoy)}` : '')}${cell('총이익률', q.gm != null ? f1(q.gm) + '%' : '', a ? pp(q.gm, a.gm) : '')}${cell('영업이익률', q.om != null ? f1(q.om) + '%' : '', a ? pp(q.om, a.om) : '')}${cell('주당순이익', q.eps != null ? (q.eps < 0 ? '−' : '') + '$' + Math.abs(q.eps).toFixed(2) : '', a && a.eps != null ? `1년 전 ${a.eps < 0 ? '−' : ''}$${Math.abs(a.eps).toFixed(2)}` : '')}${cell('쓰고 남은 현금', q.fcf != null ? (q.fcf < 0 ? '−' : '') + f0(Math.abs(q.fcf)) + '<i>' + esc(U) + '</i>' : '', a && a.fcf != null ? `1년 전 ${a.fcf < 0 ? '−' : ''}${f0(Math.abs(a.fcf))}` : '')}</dl>
${x ? `<div class="y-two">${x.changed.length ? sec('앞 발표와 달라진 점', '', `<ul class="y-cg2">${x.changed.map(c => { const k = KN[c.kind] || ['달라짐', '']; return `<li><i class="${k[1] ? 'y-' + k[1] : ''}">${k[0]}</i><span>${nb(c.text)}</span></li>` }).join('')}</ul>`) : ''}${(x.guide || []).length ? sec('회사가 내놓은 전망', nx ? '오른쪽은 그다음 발표에서 어떻게 됐나' : '', `<table class="y-gd">${x.guide.map(g => { const l = nx && (nx.guide || []).find(z => key(z.item) === key(g.item)); return `<tr><th>${esc(g.item)}</th><td>${esc(g.value)}${g.vs_prev ? ` <em class="${g.vs_prev === '올림' ? 'y-u' : g.vs_prev === '내림' ? 'y-d' : ''}">${esc(g.vs_prev)}</em>` : ''}</td>${nx ? `<td class="y-lt">${l ? esc(l.value) : '다시 말하지 않음'}</td>` : ''}</tr>` }).join('')}</table>`) : ''}</div>
<div class="y-two">${num.length ? sec('발표한 숫자', '', `<ul class="y-fa">${num.map(f => `<li>${nb(f.ko)}</li>`).join('')}</ul>`) : ''}${say.length ? sec('경영진이 한 말', '', `<ul class="y-fa">${say.map(f => `<li>${nb(f.ko)}</li>`).join('')}</ul>`) : ''}</div>` : ''}`;
}
const key = s => String(s || '').replace(/FY\d{4}|\d{4}년|연간|\s|\(.*?\)/g, '');
if (LG.length && QS8.length) {
  html('pr', `<div class="y-qp" style="--n:${QS8.length}">${QS8.map(q => `<button class="y-qb${at(q.lab) ? '' : ' y-no'}" data-lab="${esc(q.lab)}"><b class="num">${f0(q.rev)}</b><i style="height:${Math.max(3, (q.rev || 0) / mx * 100)}%"></i><span>${esc(q.lab)}</span></button>`).join('')}</div><p class="y-hint">막대는 분기 매출(${esc(U)})이다. 누르면 그 분기에 회사가 발표한 내용이 나온다. 새 발표가 나올 때마다 오른쪽에 하나씩 쌓인다.</p><div id="qs"></div>`);
  el('pr').addEventListener('click', e => { const b = e.target.closest('.y-qb'); if (b) sheet(b.dataset.lab) });
  sheet((QS8.filter(q => at(q.lab)).at(-1) || QS8.at(-1)).lab);
}
})();
