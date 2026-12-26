/* 석코노미 새 지면. 원고(tabs/blocks)와 예보(fore)를 그대로 받아 그린다. 숫자는 모두 자료에서 온다. */
(() => {
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)], V = $('#view');
let D, R = { t: 'week', s: 0 }, fitTok = 0;
const FORE = [['path', '지수 전망'], ['read', '전망 글'], ['odds', '확률'], ['cal', '일정'], ['split', '엇갈린 의견'], ['score', '예보와 결과']];
const HN = { '1w': '한 주', '1m': '한 달', '3m': '석 달', '6m': '여섯 달', ye: '내년 말까지' };
const S = { e: { only: 0, reports: 0 }, path: 0, scen: null, read: 0, odds: 0, jd: 0, cal: null, cs: 0, cr: 0, old: false };
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const glue = s => s.replace(/(\d[\d,.]*) (달러|곳|일|년|월|개|명|건|배|번)(?=[^가-힣]|[가-힣])/g, '$1\u00a0$2');
const F = s => glue(esc(s)).replace(/\{\{(\w+)\}\}/g, (m, k) => { const d = D.nums[k] ?? '?'; return `<b class="n${/^\+/.test(d) ? ' up' : /^−/.test(d) ? ' dn' : ''}">${esc(d)}</b>`; }).replace(/\[(\d+(?:,\s*\d+)*)\]/g, '<sup>$1</sup>');
const renderB = b => (BL[b.t] ? BL[b.t](b) : '');
const P = t => [].concat(t).flatMap(s => String(s).split(/\n\s*\n/)).map(s => `<p>${F(s)}</p>`).join('');
const pc = p => p == null ? '없음' : Math.round(p * 100) + '%', md = d => `${+d.slice(5, 7)}/${+d.slice(8)}`, wd = d => '일월화수목금토'[new Date(d + 'T00:00:00Z').getUTCDay()];
const dl = d => `${+d.slice(5, 7)}월 ${+d.slice(8)}일`;
let Zt = 1;
function zoomText() { const e = document.createElement('div'); e.style.cssText = 'position:absolute;visibility:hidden;font-size:100px;line-height:1;white-space:nowrap'; e.textContent = '가'; document.body.append(e); const z = e.offsetHeight / 100 || 1; e.remove(); const lim = wide() && (innerWidth < 1366 || innerHeight < 930) ? 1 : innerWidth < 760 ? 1.04 : 1.12; document.documentElement.style.setProperty('--k', z > lim + .01 ? (lim / z).toFixed(4) : 1); Zt = Math.max(1, Math.min(z, lim)); }
/* 숫자와 단위, 바로 붙은 조사는 한 덩어리로: 3.4%가 '3.'과 '4%가'로 갈라지지 않게 */
const TIE = /\d{4}-\d\d-\d\d|[−+\-]?\$?\d[\d,.]*\d?(?:%포인트|%p|%|p|배|달러|점|원|조|억)?[가-힣]{0,4}[.,)]?(?=\s|$)/g;
function tie(root) { const z = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);   /* '물가(PCE)'와 '가', '세'와 '번에'도 갈라지지 않게 */
  while (z.nextNode()) { const n = z.currentNode, v = n.data.replace(/\)(?=[가-힣])/g, ')\u2060').replace(/(^|[^가-힣])([한두세네]) (?=[번명곳달]|차례)/g, '$1$2\u00a0'); if (v !== n.data && !n.parentElement.closest('svg,select')) n.data = v; }
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), N = []; while (w.nextNode()) if (/\d[.,%-]/.test(w.currentNode.data) && !w.currentNode.parentElement.closest('svg,select,tf-n,sup')) N.push(w.currentNode);
  for (let n of N) { if (/grid|flex/.test(getComputedStyle(n.parentElement).display)) { const b = document.createElement('span'); n.replaceWith(b); b.append(n); } const t = n.data, f = document.createDocumentFragment(); let at = 0, m; TIE.lastIndex = 0; while ((m = TIE.exec(t))) { if (!/\d[.,%-]/.test(m[0]) || m[0].length > 14) continue; f.append(t.slice(at, m.index)); const b = document.createElement('tf-n'); b.textContent = m[0]; f.append(b); at = m.index + m[0].length; } if (at) { f.append(t.slice(at)); n.replaceWith(f); } } }
const wide = () => matchMedia('(min-width:1240px) and (min-height:870px)').matches;

/* ---------- 그림 ---------- */
const nice = f => (f.h ? `<h3>${F(f.h)}</h3>` : '') + (f.sub ? `<p class="sb">${esc(f.sub)}</p>` : '');
function bar(v, lo, hi, d, extra = '', cap = 62, pad = 17) {
  if (innerWidth < 641) pad = pad > 20 ? 42 : 34;
  if (lo < 0 || /^[+−]/.test(d)) {   // 부호가 있으면 0에서 양쪽으로
    const L = lo < 0 ? pad : 0, Rr = pad, span = 100 - L - Rr, z = L + span * (-lo) / (hi - lo || 1), w = span * Math.abs(v) / (hi - lo || 1);
    return `<div class="bar sg ${v < 0 ? 'd' : 'u'}" style="--z:${z}%"><i style="left:${v < 0 ? z - w : z}%;width:${w}%"></i><b class="${v < 0 ? 'dn' : v > 0 ? 'up' : ''}" style="${v < 0 ? `right:${100 - z + w + 1.5}%` : `left:${z + w + 1.5}%`}">${esc(d)}${extra}</b></div>`;
  }
  return `<div class="bar"><i style="width:${v / hi * (innerWidth < 641 ? 50 : cap)}%"></i><b>${esc(d)}${extra}</b></div>`;
}
const FIG = {
  bars(f) {
    const vs = f.items.map(i => i[1].v), lo = Math.min(0, ...vs), hi = f.max || Math.max(0, ...vs, f.base || 0);
    const lb = Math.min(250, Math.max(...f.items.map(i => i[0].length)) * 14 + 12);
    return `<div class="fig" style="--lb:${lb}px">${nice(f)}<ul class="rows">${f.base ? `<li><span>번 돈</span>${bar(f.base, 0, hi, String(f.base))}</li>` : ''}${f.items.map((i, k) => `<li class="${(f.em || []).includes(k) ? 'em' : ''}"><span>${esc(i[0])}</span>${bar(i[1].v, lo, hi, i[1].d, i[2] ? `<small>${esc(i[2].d)} 증가</small>` : '')}</li>`).join('')}</ul></div>`;
  },
  pair(f) {
    const hi = Math.max(...f.items.flatMap(i => [i[1].v, i[2].v]));
    return `<div class="fig pr" style="--lb:158px">${nice(f)}<ul class="rows">${f.items.map((i, k) => `<li class="${(f.em || []).includes(k) ? 'em' : ''}"><span>${esc(i[0])}</span><div class="bar"><span>${esc(f.al)}</span><div class="o"><i style="width:${i[1].v / hi * (innerWidth < 641 ? 34 : 70)}%"></i><b>${esc(i[1].d)}</b></div><span>${esc(f.bl)}</span><div class="w"><i style="width:${i[2].v / hi * (innerWidth < 641 ? 34 : 70)}%"></i><b>${esc(i[2].d)}</b></div></div></li>`).join('')}</ul></div>`;
  },
  two(f) {
    const ex = c => { const v = f.items.map(i => i[c].v); return [Math.min(0, ...v), Math.max(0, ...v)]; }, a = ex(1), b = ex(2);
    return `<div class="fig two">${nice(f)}<div class="hd"><span></span><span>${esc(f.l)}</span><span>${esc(f.r)}</span></div><ul class="rows">${f.items.map(i => `<li><span>${esc(i[0])}</span>${bar(i[1].v, a[0], a[1], i[1].d, '', 62, 29)}${bar(i[2].v, b[0], b[1], i[2].d, '', 62, innerWidth < 1000 ? 38 : 27)}</li>`).join('')}</ul></div>`;
  },
  time: f => `<div class="fig time">${nice(f)}<ol style="--n:${f.items.length}">${f.items.map(i => `<li class="${i[3] ? 'em' : ''}"><b>${esc(i[0])}</b><strong>${esc(i[1])}</strong><span>${F(i[2])}</span></li>`).join('')}</ol></div>`,
  flow: b => `<div class="fig flow" style="background:none;padding:0"><ol style="--n:${b.items.length}">${b.items.map((i, k) => `<li style="background:var(--soft)"><i>${k + 1}</i><b>${F(i.h)}</b>${(([a, z]) => `<p>${F(a)}</p>${z ? `<p class="rep"><b>대표</b>${F(z.replace(/\.$/, ''))}</p>` : ''}`)(i.text.split(/ ?대표: ?/))}</li>`).join('')}</ol></div>`,
  table: b => `<div class="fig" style="background:none;padding:0">${tbl(b)}</div>`,
  list: b => `<div class="fig ls" style="background:none;padding:0"><ol style="--n:${b.items.length}">${b.items.map(i => { const [h, ...r] = String(i.text || i).split(' — '); return `<li style="background:var(--soft)"><b class="h">${F(h)}</b><p>${F(r.join(', '))}</p></li>`; }).join('')}</ol></div>` };
const tbl = b => { const al = b.align || [], c = i => al[i] === 'r' ? ' class="r"' : ''; return `<table><thead><tr>${b.cols.map((x, i) => `<th${c(i)}>${F(x)}</th>`).join('')}</tr></thead><tbody>${b.rows.map(r => `<tr>${r.map((x, i) => `<td${c(i)}>${F(x).replace(/ — /g, '. ')}</td>`).join('')}</tr>`).join('')}</tbody></table>${b.note ? `<p class="nt">${F(b.note)}</p>` : ''}`; };
/* 전문에 들어가는 블록 */
const BL = { p: b => P(b.text), est: b => `<div class="est">${P(b.text)}</div>`, box: b => `<div class="bx"><b class="h">${F(b.h)}</b>${P(b.text)}</div>`, table: b => `<div class="tb">${tbl(b)}</div>`,
  flow: b => `<ol class="fl">${b.items.map((i, k) => `<li><b>${k + 1}. ${F(i.h)}</b>${F(i.text)}</li>`).join('')}</ol>`, list: b => `<ul class="fl">${b.items.map(i => { const [h, ...r] = String(i.text || i).split(' — '); return `<li><b>${F(h)}</b>${F(r.join(', '))}</li>`; }).join('')}</ul>`,
  h: b => `<h3>${F(b.text)}</h3>`, quote: b => P(b.text) };

/* ---------- 큰 창 ---------- */
let back, backKey;
function full(title, html, side) {   // side: '' 짧은 글, 그림이 있으면 오른쪽 칸. 없으면 긴 글의 신문 단
  back = document.activeElement; backKey = back?.dataset?.full; $('main').inert = $('header.top').inert = true; const o = $('#ov'); o.hidden = false;
  o.innerHTML = `<div class="bx0${side == null ? '' : side ? ' sh wd2' : ' sh'}" role="dialog" aria-modal="true" aria-label="${esc(title)}" tabindex="-1"><header><h2>${F(title)}</h2><button class="btn" data-x>닫기</button></header>${side == null ? `<div class="cols"><div>${html}</div></div>` : `<div class="shb"><div>${html}</div>${side ? `<div>${side}</div>` : ''}</div>`}<footer class="nofit"><button class="btn" data-pg="-1">앞쪽</button><span></span><button class="btn" data-pg="1">다음 쪽</button></footer></div>`;
  $('.bx0', o).focus(); o.pg = 0; fitFull();
}
function fitFull() { tie($('#ov'));
  const o = $('#ov'); if (o.hidden) return; if ($('.sh', o)) { $('footer', o).hidden = true; window.TextFit?.run?.(o); drawFigs(); return; } const c = $('.cols', o), d = $('.cols>div', o), ft = $('footer', o); if (!wide()) { ft.hidden = true; d.style.transform = ''; d.style.removeProperty('--fs'); o.pg = 0; return; }
  window.TextFit?.reset?.(d); const over = () => d.scrollWidth > c.clientWidth + 4; d.classList.remove('o1'); d.style.transform = '';
  ft.hidden = true; let fs = 19; const set = () => d.style.setProperty('--fs', fs + 'px'); set();
  d.classList.add('o1'); while (over() && fs > 17) { fs -= .5; set(); } if (over()) { d.classList.remove('o1'); fs = 19; set(); }   // 짧은 글은 두 단으로
  while (over() && fs > 16) { fs -= .5; set(); }
  if (over()) { ft.hidden = false; fs = 17; set(); }
  window.TextFit?.run?.(d);   // 글자 맞춤이 끝난 뒤에 쪽을 셈
  const step = c.clientWidth + 40; o.n = Math.max(1, Math.ceil((d.scrollWidth + 40 - 4) / step)); if (o.n < 2) ft.hidden = true;
  o.pg = Math.min(o.pg, o.n - 1); d.style.transform = `translateX(${-o.pg * step}px)`; $('span', ft).textContent = `${o.pg + 1} / ${o.n}`; $('[data-pg="-1"]', ft).disabled = !o.pg; $('[data-pg="1"]', ft).disabled = o.pg >= o.n - 1;
}
const shut = (stay = true) => { $('#ov').hidden = true; $('#ov').innerHTML = ''; $('main').inert = $('header.top').inert = false; if (stay) (back?.isConnected ? back : $$('[data-full]').find(b => b.dataset.full === backKey))?.focus(); };

/* ---------- 한 주 ---------- */
function week() {
  const t = D.tabs[0], W = D.week, pr = t.blocks.find(b => b.t === 'pair'), S5 = D.series.filter(s => s.u === '%').sort((a, b) => b.v - a.v), pt = D.series.filter(s => s.u !== '%');
  const lo = Math.min(0, ...S5.map(s => s.v)), hi = Math.max(0, ...S5.map(s => s.v)), z = -lo / (hi - lo || 1) * 100, nm = s => s.n.replace('시장 폭(동일가중 RSP)', '500곳 고르게(RSP)').replace('필라델피아 반도체', '반도체 지수').replace('사이버보안(CIBR)', '사이버보안').replace('소프트웨어(IGV)', '소프트웨어').replace('WTI', '유가(WTI)');
  const st = W.steps;
  return `${date(`<b>제${D.no}호</b> · ${dl(D.date)} ${wd(D.date)}요일 마감 · 미국 ${md(D.asof)} 종가까지`)}<div class="wk"><div class="hd"><h1 class="ser">${half(D.title)}</h1><p>${F(t.dek)}</p></div>
<div class="mid"><section class="pan"><div class="tt"><h2>${F(W.stepsTitle)}</h2><button class="btn" data-full="week">칼럼 전문 읽기</button></div><ol class="stairs">${st.map((s, i) => `<li style="--i:${i}"><span class="sp"></span><div class="bd"><h3><i>${i + 1}</i>${F(s.h)}</h3><p class="w">${s.who ? `${esc(s.who)}<br>${F(s.what)}` : F(s.what)}</p>${s.b ? `<div class="ab" aria-hidden="true">${[s.a, s.b].map((x, k) => `<span><u><i style="height:${x.v / Math.max(s.a.v, s.b.v) * 100}%"></i></u><small>${k ? '지금' : esc(s.al)}</small></span>`).join('')}</div><p class="v">${esc(s.a.d)}에서<b>${esc(s.b.d)}</b></p>` : ''}</div></li>`).join('')}</ol></section>
<section class="pan"><div class="tt"><h2>${S5[0].v > 0 ? `${esc(nm(S5[0]))}가 가장 많이 올랐다` : "오른 곳이 없는 한 주였다"}</h2><button class="btn" data-full="nums">뜻 읽기</button></div><ul class="nums">${S5.map(s => `<li><span>${esc(nm(s))}</span><div class="dv" style="--z:${z}%"><i class="${s.v < 0 ? 'd' : 'u'}" style="left:${s.v < 0 ? z - -s.v / (hi - lo) * 100 : z}%;width:${Math.abs(s.v) / (hi - lo) * 100}%"></i></div><em class="${s.v < 0 ? 'dn' : 'up'}">${s.v < 0 ? '−' : '+'}${Math.abs(s.v).toFixed(1)}%</em></li>`).join('')}${pt.map(s => `<li style="grid-template-columns:minmax(0,1fr) 72px 82px"><span>${esc(s.n.replace('미 2년물', '미국 2년 금리').replace('미 10년물', '미국 10년 금리'))}</span><em>${s.last.toFixed(2)}%</em><em class="${s.v < 0 ? 'dn' : 'up'}">${esc(s.d)}</em></li>`).join('')}</ul></section></div>
<div class="dif">${W.diff.map((d, i) => `<section class="pan"><h3>${F(d.k)}</h3><p class="big" style="color:var(--ink);margin:0">${d.a ? `<s>${esc(d.a.d)} →</s> ` : ''}${d.up ? `<span class="up">+${esc(d.b.d)}</span>` : esc(d.b.d.replace(' 달러', ''))}</p><p>${F(pr.left.items[i])}</p></section>`).join('')}</div></div>`;
}
const KN = n => ['', '하나', '둘', '셋', '넷', '다섯', '여섯', '일곱', '여덟', '아홉', '열', '열하나', '열둘', '열셋', '열넷'][n] || n + '명';
const half = s => { const c = s.indexOf(', '); if (c > s.length * .3 && c < s.length * .7) return esc(s.slice(0, c + 1)) + '<br>' + esc(s.slice(c + 2)); const w = s.split(' '); let b = 1, m = 1e9; for (let i = 1; i < w.length; i++) { const d = Math.abs(w.slice(0, i).join(' ').length - w.slice(i).join(' ').length); if (d < m) { m = d; b = i; } } return esc(w.slice(0, b).join(' ')) + '<br>' + esc(w.slice(b).join(' ')); };
/* 모든 탭이 같이 쓰는 제목 칸: 위 얇은 줄(글 전체의 제목), 아래 지금 고른 항목의 결론. 높이는 언제나 같다 */
const band = (sm, h, rt = '') => `<header class="hb"><p><span>${NW(sm)}</span>${rt ? `<em>${rt}</em>` : ''}</p><h1 class="ser">${NW(h)}</h1></header>`;
const date = (l, r = '') => `<div class="dt"><span>${l}</span>${r}</div>`;

/* ---------- 글 지면 ---------- */
function secs(t) {
  const o = []; let c = { h: null, k: 'intro', bl: [] }; o.push(c); let n = 0;
  for (const b of t.blocks) { if (b.t === 'src' || b.t === 'watch') continue; if (b.t === 'h') { c = { h: b, k: String(n++), bl: [] }; o.push(c); } else c.bl.push(b); }
  const fg = D.figs[t.id] || {}, r = []; let wait = [];
  for (const s of o) { s.fig = fg[s.k]; if (s.fig?.join) wait.push(s); else { r.push({ ...s, parts: [...wait, s] }); wait = []; } }
  if (wait.length) r.length ? r[r.length - 1].parts.push(...wait) : r.push({ ...wait[0], fig: null, parts: wait });
  return r;
}
const stitle = (t, s) => s.h ? s.h.text.replace(/^(하나|둘|셋|넷)\. /, '').replace(/ — /g, ', ') : t.fg || '이번 호 결론';
function article(t) {
  const nw = t.id === 'deep3', L = secs(t), i = Math.min(R.s, L.length - 1), s = L[i], other = s.parts.filter(q => q.k !== s.k), w = t.blocks.filter(b => b.t === 'watch').flatMap(b => b.rows).length;
  const head = !s.h && s.fig?.h; const main = s.fig && FIG[s.fig.t] ? (head ? { ...s.fig, h: '' } : s.fig) : s.bl.find(b => ['table', 'flow', 'list'].includes(b.t)); s.main = main;
  const lead = s.h ? s.h.short : t.lead;
  const txt = (s.h?.teaser ? P(s.h.teaser) : '') + s.bl.filter(b => b !== main).map(b => BL[b.t] ? (b.t === 'table' || b.t === 'flow' ? '' : BL[b.t](b)) : '').join('') + other.map(x => `<p><b>${F(stitle(t, x))}</b></p>` + (x.h?.short ? P(x.h.short) : '') + (x.h?.teaser ? P(x.h.teaser) : '') + x.bl.map(renderB).join('')).join('');
  const more = s.bl.some(b => b !== main && ['table', 'flow'].includes(b.t));
  return `${date(`<b>제${nw ? N3().no : D.no}호</b> · ${esc(t.name)} · 미국 ${md(nw ? N3().asof : D.asof)} 종가까지`, w ? `<button class="btn" data-go="fore-cal" style="background:var(--card);color:var(--ink)">다시 확인할 것 ${w}건은 일정에</button>` : '')}${nw ? band(i && s.h?.of !== s.h?.text ? s.h?.of || t.title : t.name, i ? stitle(t, s) : t.title) : ''}<div class="art${nw ? ' nw' : ''}"><section class="pan lft">${nw ? '' : `<div class="t"><h1 class="ser">${esc(t.title)}</h1><p>${F(t.dek)}</p></div>`}<ol class="lst">${L.map((q, k) => `<li><button data-s="${k}" aria-pressed="${k === i}"><i>${k + 1}</i><span>${F(stitle(t, q))}</span></button></li>`).join('')}</ol></section>
<section class="pan sec" data-more="${more ? 1 : ''}"><div class="tt"><h2>${F(s.h ? stitle(t, s) : head || t.title)}</h2><button class="btn" data-full="${t.id}/${i}" hidden>전문 읽기</button></div><p class="ld${nw ? ' nofit' : ''}">${F(lead || '')}</p>${main ? (FIG[main.t] || FIG.table)(main) : ''}<div class="tx">${txt}</div></section></div>`;
}
/* 한 절을 칸에 맞춤: 문단을 통째로 들어가는 만큼 두고, 남는 자리는 그림과 글자 크기가 나눠 가짐 */
function fitSec() {
  const s = $('.sec'); if (!s || s.matches('.rp0,.csx')) return; const tx = $('.tx', s), fg = $('.fig', s), bt = $('[data-full]', s); if (!tx) return;
  const all = [...tx.children]; all.forEach(e => e.hidden = false); tx.style.removeProperty('--fs'); if (fg) fg.style.cssText = fg.style.cssText.replace(/flex:[^;]+;?/, '');
  if (!wide()) { tx.hidden = !all.length; bt.hidden = !s.dataset.more; return; }
  const kids = all, st = getComputedStyle(s), inner = () => s.clientHeight - parseFloat(st.paddingTop) - parseFloat(st.paddingBottom);
  const native = fg && (fg.classList.contains('flow') || fg.classList.contains('ls') || fg.querySelector('table')), n = fg ? fg.querySelectorAll('.rows>li').length : 0;
  const used = () => [...s.children].reduce((a, e) => a + (e.hidden ? 0 : e === fg ? 0 : e.offsetHeight), 0) + 16 * ([...s.children].filter(e => !e.hidden && e.offsetHeight).length - 1);
  let need = 0; if (fg) { fg.style.flex = 'none'; const h = fg.scrollHeight; fg.style.flex = ''; need = native ? h : fg.classList.contains('time') ? 230 : fg.classList.contains('pr') ? 80 + n * 66 : 80 + n * 44; }
  const ok = () => used() + need <= inner() + 1;
  if (!kids.length) tx.hidden = true; else { tx.hidden = false; for (let k = kids.length - 1; k >= 0 && !ok(); k--) kids[k].hidden = true; if (kids.every(e => e.hidden)) tx.hidden = true; }
  const cut = kids.some(e => e.hidden); bt.hidden = !(cut || s.dataset.more);
  const most = native ? need * 1.25 : 90 + n * 78; let f = 16.5;
  while (!tx.hidden && f < 19.5) { tx.style.setProperty('--fs', f + .5 + 'px'); if (!ok() || (fg && inner() - used() < most * .78)) { tx.style.setProperty('--fs', f + 'px'); break; } f += .5; }
}
/* 전문: 합친 절까지 원고의 차례대로 모두, 끝에 출처 */
function fullSec(id, i) {
  const t = D.tabs.find(t => t.id === id), s = secs(t)[i], many = s.parts.length > 1, raw = JSON.stringify(s.parts.map(q => [q.h, q.bl]));
  const body = q => (many ? `<h3>${F(stitle(t, q))}</h3>` : '') + ((q.h ? q.h.short : t.lead) ? `<div class="kl">${P(q.h ? q.h.short : t.lead)}</div>` : '') + (q.h?.teaser ? P(q.h.teaser) : '') + q.bl.map(renderB).join('');
  full(s.h ? stitle(t, s) : t.title, s.parts.map(body).join('') + refs(t, new Set([...raw.matchAll(/\[(\d+(?:,\s*\d+)*)\]/g)].flatMap(m => m[1].split(',').map(Number)))));
}
const refs = (t, only) => { const src = t.blocks.filter(b => b.t === 'src').flatMap(b => b.items), R = (t.refs || []).filter(q => !only || only.has(q.n)); return R.length ? `<div class="rf"><b>출처</b><ol>${R.map(q => `<li><i>${q.n}</i>${esc([q.broker, q.title, q.date].filter(Boolean).join(', '))}</li>`).join('')}</ol></div>` : !only && src.length ? `<div class="rf"><b>출처</b><ol>${src.map(q => `<li>${F(q.replace(/ — /g, ': '))}</li>`).join('')}</ol></div>` : ''; };

/* ---------- 앞날 ---------- */
const fdate = (k, x = '') => `<div class="dt"><div class="seg" role="group" aria-label="전망">${FORE.filter(([a]) => why() || a !== 'odds' && a !== 'split' && a !== 'score').map(([a, b]) => `<button data-go="fore-${a}" aria-pressed="${a === k}">${b}</button>`).join('')}</div>${x}</div>`;
const fmeta = c => (c?.kind === 'deep' ? [`기준 ${md(c.asof)} 종가 ${esc(c.stance.from)}`] : [`${dl(D.fore.made)} 예보`, `기준 ${md(D.fore.asof)} 종가 ${Math.round(D.fore.spx.at(-1)[1]).toLocaleString('en')}`, N3()?.spx && N3().asof !== D.fore.asof && `최신 ${md(N3().asof)} 종가 ${N3().spx}`].filter(Boolean)).map(t => `<i>${t}</i>`).join('');
const prob = i => `<div class="pb"><div class="tr"><i style="width:${i.p * 100}%"></i>${i.b != null ? `<u style="left:${i.b * 100}%"></u>` : ''}</div><em>${pc(i.p)}</em></div>${i.b != null ? `<small>평소 ${pc(i.b)}</small>` : ''}`;
const evPanel = (c, big) => `<p class="wh"><span>${!c.when ? dl(c.d) + ' ' + wd(c.d) + '요일' : c.when && !/^\d/.test(c.when) && c.when.length < 8 ? esc(c.when) : dl(c.d) + (c.when ? '쯤' : ' ' + wd(c.d) + '요일')}</span>${c.rel.length ? '<em>관련 전망의 확률</em>' : ''}</p><h2>${F(c.n)}</h2><p>${F(c.q || c.w)}${/[.?까]$/.test(c.q || c.w) ? '' : '.'}</p>${c.rel.length ? `<ul class="qs">${c.rel.slice(0, (c.if ? 2 : 3) + (big ? 2 : 0)).map(k => D.fore.items[k]).map(i => `<li><span class="t nofit">${NW(i.t)}</span><em>${pc(i.p)}${i.b != null ? `<small>평소 ${pc(i.b)}</small>` : ''}${i.basis === 'stat' ? '<small>통계 참고값</small>' : ''}</em><div class="tr"><i style="width:${i.p * 100}%"></i>${i.b != null ? `<u style="left:${i.b * 100}%"></u>` : ''}</div></li>`).join('')}</ul>` : ''}${big && c.rel.length ? `<div class="wy"><b>${esc(D.fore.items[c.rel[0]].s)}, 전망 근거</b><p>${F(D.fore.items[c.rel[0]].why)}</p></div>` : ''}${c.if ? `<div class="fk"><div><b>시나리오 1</b><p>${F(c.if)}</p></div><div><b>시나리오 2</b><p>${F(c.else)}</p></div></div>` : c.rel.length ? `<div class="fk"><div><b>${esc(D.fore.items[c.rel[0]].s)}, 확률 조정 조건</b><p>${F(D.fore.items[c.rel[0]].flip)}</p></div></div>` : ''}`;
const big6 = () => D.fore.cal.filter(c => c.i >= 5);
const find = (q, h) => D.fore.items.find(i => i.q === q && i.h === h);
const TONE = { good: '#c94c49', bad: '#4a74c6', flat: '#8a979e' };
function path() {
  const f = D.fore, sum = f.scen.reduce((a, s) => a + Math.round(s.p * 100), 0), e6 = big6(), row = (n, k, q) => `<tr><td>${n}<small>${k}</small></td>${['1m', '3m', '6m'].map(h => { const i = find(q, h); return `<td>${pc(i.p)}<small>평소 ${pc(i.b)}</small></td>`; }).join('')}</tr>`;
  return `${fdate('path')}${band('S&P 500 6개월 전망', f.headline, fmeta())}<div class="fo">
<div class="mid"><section class="pan"><div class="tt"><h2>${F(f.lead.replace(/\.$/, ''))}</h2><p class="lg nofit">오른쪽 %는 여섯 달 안에 한 번이라도 닿을 확률</p></div><div class="fan"></div><ol class="evs" style="--n:${e6.length}">${e6.map((c, i) => `<li><button data-ev="${i}" aria-pressed="${i === S.path}"><b>${esc(c.when || md(c.d))}</b><span>${esc(c.n.split('·')[0])}</span></button></li>`).join('')}</ol></section><section class="pan det">${evPanel(e6[S.path])}</section></div>
<div class="s4w"><p class="pk">${dl(find('spx_ath', '6m').due)}까지 네 가지 시나리오와 확률${sum === 100 ? '' : ` (반올림해 합계 ${sum}%)`}<span>그래프와 시나리오의 %는 과거 비율과 통계만의 참고값</span></p><div class="sc4">${f.scen.map((s, i) => `<button data-sc="${i}" aria-pressed="${S.scen === i}" style="--c:${TONE[s.tone]}"><span class="a"><b>${pc(s.p)}</b>${esc(s.name)}</span><p>${F(s.look)}</p><span class="s"><b>신호</b><span>${F(s.sign.replace(/\.$/, ''))}</span></span></button>`).join('')}</div></div></div>`;
}
function fan() {
  const el = $('.fan'); if (!el) return; const W = el.clientWidth, H = el.clientHeight, f = D.fore, nw = W < 620, h = f.spx.slice(nw ? -60 : -110), n = h.length - 1, NF = f.fan[f.fan.length - 1][0], fz = Math.round(14 * Zt * 10) / 10, L = (nw ? 44 : 47) * Zt, Rr = (nw ? 78 : 164) * Zt, T = 22 * Zt, B = 26 * Zt;
  const x = i => L + (W - L - Rr) * (i + n) / (n + NF), last = h[n][1], peak = Math.max(...f.spx.map(p => p[1])), low = f.spx.slice(-15).reduce((m, p) => Math.min(m, p[1]), 1e9), ten = last * .9, all = [...h.map(p => p[1]), ...f.fan.flatMap(q => q.slice(1)), ...f.scen.flatMap(q => q.way.map(p => p[1])), ten], lo = Math.min(...all) * .99, hi = Math.max(...all) * 1.01, y = v => T + (H - T - B) * (hi - v) / (hi - lo), at = d => (Date.parse(d) - Date.parse(f.asof)) / 864e5 * 252 / 365.25;
  const band = (a, b) => f.fan.map((r, i) => (i ? 'L' : 'M') + x(r[0]) + ' ' + y(r[b])).join('') + f.fan.slice().reverse().map(r => 'L' + x(r[0]) + ' ' + y(r[a])).join('') + 'Z', end = f.fan[f.fan.length - 1], pr = q => pc(find(q, '6m').p), cm = v => Math.round(v).toLocaleString('en');
  const e6 = big6(), sc = S.scen != null ? f.scen[S.scen] : null, X1 = x(NF); let g = '';
  for (let v = Math.ceil(lo / 500) * 500; v < hi; v += 500) g += `<line x1="${L}" x2="${X1}" y1="${y(v)}" y2="${y(v)}" stroke="#e6ecee"/><text x="${L - 8}" y="${y(v) + 5}" text-anchor="end" font-size="${fz}" fill="#5d6b74">${v.toLocaleString('en')}</text>`;
  /* 달 이름은 그달의 가운데에 */
  const ms = {}; h.forEach((p, i) => { (ms[p[0].slice(0, 7)] ??= []).push(i - n); }); for (let d = Date.parse(f.asof) + 864e5; ; d += 864e5) { const k = new Date(d).toISOString().slice(0, 10), t = at(k); if (t > NF) break; (ms[k.slice(0, 7)] ??= []).push(t); }
  Object.entries(ms).forEach(([k, v], i) => { const a = Math.min(...v), b = Math.max(...v), w = x(b) - x(a); if (i) g += `<line x1="${x(a)}" x2="${x(a)}" y1="${H - B}" y2="${H - B + 5}" stroke="#9fadb4"/>`; if (w > 24 * Zt) g += `<text x="${(x(a) + x(b)) / 2}" y="${H - 5}" text-anchor="middle" font-size="${fz}" fill="#5d6b74">${+k.slice(5)}월</text>`; });
  g += `<line x1="${L}" x2="${X1}" y1="${H - B}" y2="${H - B}" stroke="#9fadb4"/>`;
  e6.forEach((c, i) => { const X = x(at(c.d)), on = i === S.path; g += `<line x1="${X}" x2="${X}" y1="${T}" y2="${H - B}" stroke="${on ? '#7a1426' : '#b9c5ca'}" stroke-width="${on ? 2.5 : 1}" ${on ? '' : 'stroke-dasharray="3 5"'}/>`; });
  /* 오른쪽 이름: 가까우면 서로 밀어 겹치지 않게 */
  const LB = [[end[5], '90% 구간', '', '#5d6b74'], [end[4], '50% 구간', '', '#36464f'], [peak, '최고치 ' + cm(peak), pr('spx_ath'), '#b52724'], [low, '최근 저점 ' + cm(low), pr('spx_newlow'), '#2457b5'], [ten, '10% 하락 ' + cm(ten), pr('spx_dd10'), '#2457b5']].map(r => ({ v: y(r[0]), n: r[1], p: r[2], c: r[3] })).sort((a, b) => a.v - b.v), st = (nw ? 36 : 23) * Zt; LB.forEach((r, i) => { r.t = i ? Math.max(r.v, LB[i - 1].t + st) : Math.max(r.v, T); });
  for (let i = LB.length - 1, m = H - B; i >= 0; i--) { LB[i].t = Math.min(LB[i].t, m); m = LB[i].t - st; }
  const side = LB.map(r => { const w = r.p ? 780 : 600, Y = r.t + 5; return `${r.p ? `<line x1="${x(0)}" x2="${X1}" y1="${r.v}" y2="${r.v}" stroke="${r.c}" stroke-width="2"/>` : ''}<path d="M${X1 + 2} ${r.v}L${X1 + 10} ${r.t}" stroke="${r.p ? r.c : '#9fadb4'}" fill="none"/>` + (nw ? `<text x="${X1 + 13}" y="${r.p ? Y - 8 : Y}" font-size="14" letter-spacing="-.6" font-weight="${w}" fill="${r.c}">${r.p ? r.n.replace('최근 ', '').replace(/ [\d,]+$/, '') : r.n}</text>${r.p ? `<text x="${X1 + 13}" y="${Y + 9}" font-size="16" font-weight="820" fill="#14232e">${r.p}</text>` : ''}` : `<text x="${X1 + 14}" y="${Y}" font-size="${fz}" letter-spacing="-.3" font-weight="${w}" fill="${r.c}">${r.n}</text>${r.p ? `<text x="${W}" y="${Y + 1}" text-anchor="end" font-size="${17 * Zt}" font-weight="820" fill="#14232e">${r.p}</text>` : ''}`); }).join('');
  const X6 = x(at(e6[S.path].d));
  el.innerHTML = `<svg role="img" aria-label="S&P 500의 지난 다섯 달과 앞으로 여섯 달의 폭"><path d="${band(1, 5)}" fill="#e3e9ec"/><path d="${band(2, 4)}" fill="#c9d5db"/>${g}${side}
<path d="${h.map((p, i) => (i ? 'L' : 'M') + x(i - n) + ' ' + y(p[1])).join('')}" fill="none" stroke="#14232e" stroke-width="2.6" stroke-linejoin="round"/>${sc ? `<path d="${sc.way.map((r, i) => (i ? 'L' : 'M') + x(r[0]) + ' ' + y(r[1])).join('')}" fill="none" stroke="${TONE[sc.tone]}" stroke-width="4" stroke-linecap="round" stroke-dasharray="1 8"/>` : ''}
<circle cx="${x(0)}" cy="${y(last)}" r="6" fill="#14232e" stroke="#fff" stroke-width="2"/><text x="${x(0) - 8}" y="${y(Math.max(...h.slice(nw ? -45 : innerWidth < 1240 ? -30 : -14).map(p => p[1]))) - 12}" paint-order="stroke" stroke="#fff" stroke-width="4" text-anchor="end" font-size="${16 * Zt}" font-weight="800">${cm(last)}</text><text x="${X6}" y="${T - 7}" text-anchor="middle" font-size="${15 * Zt}" font-weight="800" fill="#7a1426">${esc(e6[S.path].when || md(e6[S.path].d))}</text></svg>`;
}
const RK = { week: '이번 주', month: '한 달', quarter: '석 달', year: '내년 말까지' };
function read() {
  const f = D.fore, r = f.reports[S.read], nm = Object.fromEntries(f.staff.map(s => [s.id, s])), b = r.branch, C = ['#c94c49', '#d98a87', '#8aa5d9', '#4a74c6'];
  return `${fdate('read')}<div class="art rp"><section class="pan lft"><div class="t">${cases().length ? '<button class="btn bk" data-oldr="0">새 글로 돌아가기</button>' : ''}<h1 class="ser">기간마다 가장 근거가 좋은 글 하나씩</h1><p>기자 ${KN(f.staff.length)}이 같은 물음에 확률과 글을 냈다. 데스크가 기간마다 한 편을 골랐다. 오른쪽 숫자는 그날 S&amp;P 500이 지금보다 높을 확률이다.</p></div><ol class="lst">${f.reports.map((q, i) => `<li><button data-rd="${i}" aria-pressed="${i === S.read}"><span><small>${RK[q.kind]}, ${dl(q.due)}까지</small>${F(q.title)}</span><span class="p">${pc(find('spx_up', { week: '1w', month: '1m', quarter: '3m', year: 'ye' }[q.kind])?.p)}</span></button></li>`).join('')}</ol></section>
<section class="pan sec rp0"><div><h2>${F(r.title)}</h2><p class="by"><b>${esc(nm[r.lead].name)}</b> 기자, ${esc(nm[r.lead].seat)} 담당. ${F(r.line)}.</p></div><div class="fig" style="flex:0 0 172px"><h3>${dl(r.due)}에 S&amp;P 500이 있을 자리</h3><ol class="br4" style="--g:${b.rows.map(q => `minmax(104px,${Math.round(q.p * 100)}fr)`).join(' ')}">${b.rows.map((q, i) => `<li class="${i === 1 || i === 2 ? 'k' : ''}" style="--c:${C[i]}"><b>${pc(q.p)}</b><span>${esc(q.name)}<br>${esc(q.range)}</span></li>`).join('')}</ol></div><div class="tx">${r.body.map(p => `<p>${F(p)}</p>`).join('')}</div>
<div class="tri"><div><h3>${esc(nm[r.against.by].name)} 기자는 다르게 본다</h3><p>${F(r.against.text)}</p></div><div><h3>전망이 빗나가는 조건</h3><p>${F(r.wrong_if)}</p></div><div><h3>그 사이에 볼 것</h3><ul>${r.watch.slice(0, 4).map(w => `<li>${md(w.d)} ${F(w.what)}</li>`).join('')}</ul></div></div></section></div>`;
}
function fitRead() { const s = $('.rp0'), tx = s && $('.tx', s); if (!tx || !wide()) return; let f = 17; const set = () => tx.style.setProperty('--fs', f + 'px'); set(); while (s.scrollHeight > s.clientHeight + 1 && f > 14.5) { f -= .5; set(); } }
/* 확률: 중요한 물음 몇 개만 깊게. 얼마나, 왜, 가장 센 반대, 바꿀 때, 할 일 */
const why = () => D.fore.why, itemOf = id => { const [h, q] = id.split('/'); return find(q, h); };
const cap2 = (a, b, ac = 'so', bc = 'wk0') => `<p class="${ac}"><b>${a[0]}</b>${NW(a[1])}</p><p class="${bc}"><b>${b[0]}</b>${NW(b[1])}</p>`;
const vw = () => D.fore.view;
const pick = (L, k, i, cls = '') => `<div class="pick ${cls}" style="--n:${L.length}">${L.map((x, j) => `<button data-${k}="${j}" aria-pressed="${j === i}"><span>${NW(x.s)}</span>${x.p != null ? `<b>${pc(x.p)}</b>` : ''}</button>`).join('')}</div>`;
const allOdds = () => { const all = D.fore.items; full(`이번 호 예보 ${all.length}개`, `<p>참고값은 기자에게 묻지 않고 과거 비율과 통계만으로 낸 확률이다.</p>` + Object.keys(HN).map(h => { const L = all.filter(i => i.h === h).sort((a, b) => b.sc - a.sc); return L.length ? `<h3>${HN[h]}, ${L.length}개</h3><ol class="od al" data-textfit="off">${L.map(i => `<li><span>${F(i.t)}</span><div class="tr"><i style="width:${i.p * 100}%"></i>${i.b != null ? `<u style="left:${i.b * 100}%"></u>` : ''}</div><em>${pc(i.p)}<small>${[i.basis === 'stat' && '참고값', i.b != null && `평소 ${pc(i.b)}`].filter(Boolean).join(', ')}</small></em></li>`).join('')}</ol>` : ''; }).join('')); };
const whyMore = () => { const i = Math.min(S.odds, vw().odds.length - 1), x = vw().odds[i], w = why().odds[i], ag = x.more.find(m => m[0] === '반대 근거')[1]; full(x.s, [['평소 확률의 기준', w.base], ...w.why.map((q, k) => [`${x.w} ${k + 1}. ${q.h}`, q.text]), ['반대 근거', ag], ['확률을 조정할 조건', `${x.f[1]} 확률을 조정한다. ${x.fn}${w.flip.kind === 'past' ? '' : ` ${w.flip.then}.`}`], ['대응 전략', w.act]].map(m => `<h3>${F(m[0])}</h3><p>${F(m[1])}</p>`).join('') + srcs({ sources: why().src }, [...new Set([...w.why.flatMap(q => q.src || []), ...(w.against_src || [])])].map(n => why().src.findIndex(q => q.n === n) + 1).filter(Boolean))); };
/* 확률: 100번 가운데 몇 번인지 점으로. 회색은 평소, 붉은 점은 이번에 달라진 만큼 */
function odds() {
  const V = vw().odds, i = Math.min(S.odds, V.length - 1), x = V[i], it = itemOf(x.id), n = Math.round(it.p * 100), b = Math.round(it.b * 100), up = n >= b, lo = Math.min(n, b), d = Math.abs(n - b), f1 = why().trust.first;
  return `${fdate('odds')}${band(x.q, x.h, fmeta())}<section class="pan ox">${pick(V.map(v => ({ s: v.s, p: itemOf(v.id).p })), 'od', i)}
<div class="oa"><p class="bg1 nofit"><b>${n}%</b><span>평소 ${b}%<small>${esc(x.since)} 기록</small></span></p><div role="img" aria-label="100번 가운데 이번 ${n}번, 평소 ${b}번"><div class="dots">${Array.from({ length: 100 }, (_, k) => `<i class="${k < lo ? 'u' : k < lo + d ? (up ? 'n' : 'm') : ''}"></i>`).join('')}</div>
<p class="lab"><span>${up ? `평소에는 100번 가운데 ${b}번` : `이번 예보는 100번 가운데 ${n}번`}</span><b>${up ? `평소보다 ${d}번 많다` : `평소보다 ${d}번 적다`}</b></p><p class="how">${NW(x.how)}</p></div></div>
<div class="ob"><div class="do"><h2>대응 전략</h2><p class="bigt nofit">${NW(x.do)}</p><ul>${x.li.map(l => `<li><b>${NW(l[0])}</b><span>${NW(l[1])}</span></li>`).join('')}</ul></div>
<div class="ch"><h2>${x.w}</h2><h3>${NW(x.ch.h)}</h3><small>${NW(x.ch.s)}</small><ul>${x.ch.b.map(r => `<li class="${r[2] ? 'k' : ''}"><span>${esc(r[0])}</span><u><i style="width:${r[1] / Math.max(...x.ch.b.map(q => q[1])) * 100}%"></i></u><b>${r[1]}%</b></li>`).join('')}</ul><p>${NW(x.ch.n)}</p></div>
<div class="wy"><section>${x.wh.map(l => `<h3>${NW(l[0])}</h3><p>${NW(l[1])}</p>`).join('')}</section><section><h2>${x.f[0]}</h2><h3>${NW(x.f[1])}</h3><p>${NW(x.fn)}</p></section></div></div>
<footer class="ft"><p data-textfit="off"><b>반대 근거</b>${NW(x.ag)}</p><button data-full="why">근거 전문과 출처 보기</button></footer></section>`;
}
/* 엇갈린 의견: 여덟 명의 확률을 한 줄 위에, 맞선 두 사람의 이유를 양쪽에 */
const NM = n => ['', '한', '두', '세', '네', '다섯', '여섯', '일곱', '여덟', '아홉', '열'][n] || n;   // 그 주에 답을 낸 기자의 수
function split() {
  const V = vw().split, i = Math.min(S.jd, V.length - 1), x = V[i], q = why().split[i], st = Object.fromEntries(D.fore.staff.map(s => [s.id, s.seat])), P = v => Math.round(v * 100), av = Math.round(q.all.reduce((a, e) => a + e.p, 0) / q.all.length * 100);
  const v = q.all.map(e => P(e.p)), L = Math.min(...v) - 5, W = Math.max(...v) + 5 - L, c = n => (n - L) / W * 100, last = { xa: -99, xb: -99, xc: -99, xd: -99 }, key = e => e.by === q.hi.by || e.by === q.lo.by;
  const pts = q.all.map(e => { const n = P(e.p), far = k => c(n) - last[k], free = Object.keys(last).filter(k => k === 'xb' || k === 'xd' || Math.abs(c(n) - c(P(q.p))) >= 12), sd = free.find(k => far(k) >= 13) || free.sort((a, b) => far(b) - far(a))[0]; last[sd] = c(n); return `<span class="p ${key(e) ? 'k' : ''}" style="left:${c(n)}%"></span><span class="t ${sd} ${key(e) ? 'k' : ''}" style="left:${c(n)}%"><b>${n}%</b>${esc(st[e.by])}</span>`; }).join('');
  const rows = [...q.all.map(e => [st[e.by], P(e.p), key(e) ? 'k' : '']), ['결론', P(q.p), 'sk']].sort((a, b) => a[1] - b[1]).map(r => `<li class="${r[2]}"><span>${esc(r[0])}</span><u><i style="width:${r[1]}%"></i></u><b>${r[1]}%</b></li>`).join('');
  const side = (e, a, t) => `<section><header><p><small>${esc(st[e.by])} 담당이 본</small>${x.pl}</p><b>${pc(e.p)}</b></header><h2>${a}</h2><p>${NW(t)}</p></section>`;
  return `${fdate('split')}${band(`${x.q}, 분야별 담당 기자 ${NM(q.all.length)} 명의 확률`, x.h, fmeta())}<section class="pan ox sx">${pick(V, 'jd', i, 'p3')}
<div class="oa"><p class="bg1 nofit"><b>${pc(q.p)}</b><span>석코노미 결론<br>${NM(q.all.length)} 명 평균 ${av}%</span></p><div class="ax nofit"><span class="l"></span>${pts}<span class="s" style="left:${c(P(q.p))}%"></span><span class="st" style="left:${c(P(q.p))}%">결론 ${pc(q.p)}</span></div><ol class="mr2">${rows}</ol></div>
<div class="tw2">${side(q.lo, x.lo, x.lw)}${side(q.hi, x.hi, x.hw)}</div>
<div class="sw n2"><p class="so"><b>결론을 ${pc(q.p)}로 정한 이유</b>${NW(x.pick)}${x.lx ? ' ' + NW(x.lx) : ''}</p><p class="wk0"><b>결과가 나오는 날, ${q.due.slice(0, 4)}년 ${dl(q.due)}</b>${NW(x.due)}</p></div></section>`;
}
function cal() {
  const f = D.fore, N4 = Math.ceil(f.cal.length / 4), G = [0, 1, 2, 3].map(k => [f.cal[k * N4], c => Math.floor(f.cal.indexOf(c) / N4) === k]).filter(g => g[0]).map(g => [`${dl(g[0].d)}부터`, g[1]]), k5 = f.cal.filter(c => c.i >= 5), m2 = k5[0] && k5.filter(c => c.d < new Date(Date.parse(f.asof) + 75 * 864e5).toISOString().slice(0, 10));
  if (S.cal == null) S.cal = f.cal.findIndex(c => c.i >= 5);
  const lab = c => c.when && /^\d+월/.test(c.when) ? c.when : /하순/.test(c.when || '') ? '하순' : /초/.test(c.when || '') ? '초순' : md(c.d);
  return `${fdate('cal')}${band('확률이 바뀔 수 있는 날', `${+m2[m2.length - 1].d.slice(5, 7)}월 말까지 큰 고비 ${' 한두세네'[m2.length] || m2.length} 번`, fmeta())}<div class="cl"><section class="pan"><div class="tt"><h2>주요 일정 ${f.cal.length}건</h2><p class="lg nofit" style="color:var(--wine);font-weight:750">붉은 날짜는 핵심 일정</p></div><div class="mo" style="--m:${Math.max(...G.map(g => f.cal.filter(g[1]).length))}">${G.map(([n, q]) => `<section><h3>${n}</h3><ol>${f.cal.map((c, i) => q(c) ? `<li class="${c.i >= 5 ? 'k5' : ''}"><button data-cal="${i}" aria-pressed="${i === S.cal}"><b>${esc(lab(c))}</b><span>${F(c.n).replace(/·/g, "·​")}</span></button></li>` : '').join('')}</ol></section>`).join('')}</div></section><section class="pan det">${evPanel(f.cal[S.cal], 1)}</section></div>`;
}
/* 기자단과 채점: 이 전망을 얼마나 믿어도 되나. 답, 갈린 곳 셋, 기자, 채점하는 법 */
const scoreMore = () => { const f1 = why().trust.first, r = vw().result, ST = Object.fromEntries(D.fore.staff.map(s => [s.id, s.seat])), nm = e => e.by === 'desk' ? '석코노미' : e.by === 'avg' ? '기자 평균' : `${ST[e.by]} 담당`; const t = why().trust; full('예보의 신뢰도', `<h3>벌점이 낮은 순서</h3><ol class="od al" data-textfit="off">${f1.scores.map(e => `<li><span>${esc(nm(e))}</span><div class="tr"><i style="width:${e.score}%"></i></div><em>${e.score.toFixed(1)}점<small>확률 ${pc(e.p)}</small></em></li>`).join('')}</ol><p>${NW(r.weak)}</p><h3>벌점 계산</h3><p>${NW(r.calc)}</p><h3>확률을 높게 본 이유</h3><p>${NW(r.why)}</p>` + `<h3>${F(t.past.h)}</h3><p>${F(t.past.text)}</p><p>${F(t.past.so)}</p><h3>${t.need.n}주가 지나야 실력을 평가한다</h3><p>${F(t.need.text)}</p><p>${F(t.then)}</p><h3>남은 한계</h3><p>${F(t.weak)}</p><h3>이번 호에 답한 기자 ${NM(D.fore.staff.filter(s => s.on !== false).length)} 명의 관점</h3>${D.fore.staff.filter(s => s.on !== false).map(s => `<p><b>${esc(s.seat)}</b> ${F(s.line)}.</p>`).join('')}<h3>결과가 나오는 날</h3><p>${t.due.filter(d => d.d > f1.d).map(d => `${d.d.slice(0, 4)}년 ${dl(d.d)} ${d.n}개`).join(', ')}</p>` + srcs({ sources: why().src }, [why().src.findIndex(q => q.n === f1.src[0]) + 1])); };
function score() {
  const f1 = why().trust.first, r = vw().result, R = vw().rows.filter(q => !r || q.d !== f1.d), t = why().trust;
  return `${fdate('score')}${band(r ? '이번 호의 첫 예보 결과' : '이번 호에 낸 예보와 실제 결과', r ? r.h : `첫 결과는 ${dl(f1.d)} 밤 10시 30분에 나온다`, fmeta())}<section class="pan ox rx">${r ? `<div class="r1"><div class="ra"><b>${f1.value}%</b><p><strong>${esc(r.lab)}</strong>${NW(r.t)}</p></div><div class="rb"><h2>예보의 벌점<small>0점이 가장 좋다</small></h2><ul>${r.bars.map((b, k) => `<li class="${k ? '' : 'k'}"><span>${esc(b[0])}<small>${pc(b[1])}</small></span><u><i style="width:${b[2] / Math.max(...r.bars.map(q => q[2])) * 100}%"></i></u><b>${b[2].toFixed(1)}점</b></li>`).join('')}</ul><p>${NW(r.what)}</p></div></div>` : ''}<ol class="rs"><li class="th"><span>날짜</span><span>${r ? '남은 예보' : '예보'}</span><span>확률, 회색 선은 평소(없으면 비교할 기록이 없음)</span><span>결과</span></li>${R.map((q, k) => `<li class="${!r && !k ? 'first' : ''}"><time>${md(q.d)}</time><span>${NW(q.t)}</span><div class="br"><u><i style="width:${q.p * 100}%"></i>${q.b != null ? `<s style="left:${q.b * 100}%"></s>` : ''}</u><b>${pc(q.p)}</b></div><em class="${q.res ? 'on' : ''}">${esc(q.res || q.at || '발표 전')}</em></li>`).join('')}</ol>
<footer class="ft"><p data-textfit="off">${r ? `${NW(r.weak)} ` : '결과가 나온 예보는 아직 없다. '}같은 주의 예보는 함께 맞거나 함께 틀리기 쉬워, 정확도는 ${t.need.n}주치가 쌓인 뒤 과거 평균과 비교한다. 한 번 낸 확률은 고치지 않는다.</p>${r ? '<button data-full="score">예보의 신뢰도와 기자별 벌점</button>' : ''}<button data-full="odds">예보 ${D.fore.items.length}개 모두 보기</button></footer></section>`;
}
const FV = { path, read: () => (figs = [], cases().length && !S.old ? caseView() : read()), odds, cal, split, score };

/* ---------- 설득하는 전망 글: 방향 하나, 근거, 반대쪽, 셈, 고칠 때 ---------- */
const num = (v, u = '') => `${v < 0 ? '−' : ''}${Math.abs(v).toLocaleString('en', { maximumFractionDigits: Number.isInteger(Math.round(v * 100) / 10) || Math.abs(v) >= 100 ? 1 : 2 })}${u}`, NW = t => F(t).replace(/S&amp;P 500/g, 'S&amp;P&nbsp;500');
const cases = () => D.fore.case?.cases || [];
const steps = c => c.kind === 'deep' ? deepSteps(c) : [...c.reasons.map((q, i) => ({ k: 'r', no: i + 1, h: q.claim, q })), c.road && { k: 'r', no: '경로', h: c.road.claim, q: c.road }, c.other && { k: 'r', no: '반론', h: c.other.claim, q: c.other },
  c.math && { k: 'm', no: '계산', h: c.math.claim, q: c.math }, c.views?.length && { k: 'v', no: '비교', h: '증권사별 2027년 말 목표 지수', q: c.views }, { k: 't', no: '수정', h: '전망을 수정할 기준', q: c.turn }].filter(Boolean);
const DT = { 시그널: '급락 뒤 반도체 성적', 과거: '저평가주의 1년 뒤 성적', 고르기: '네 회사의 적정 주가', 탈락: '어도비 제외 이유', 산업: '칩 임대료', 회사: '다음 분기 성장률', 가격: '엔비디아의 적정 주가', 반론: '매수 기회를 놓칠 위험' };
const deepSteps = c => [{ k: 'pl', no: '매수', h: '매수 시점과 가격', t: '매수 시점과 가격' }, ...c.steps.map((q, i) => ({ k: 'r', no: i + 1, h: q.claim, t: DT[q.step], q })), { k: 'st', no: '중단', h: '추가 매수를 멈추거나 매도할 기준', t: '매수 중단과 매도 기준' }, { k: 'r', no: '분산', h: c.against.claim, t: '반대로 움직인 회사', q: c.against }, { k: 'ot', no: '후보', h: '검토한 회사와 제외 이유', t: '제외한 회사' }, { k: 'co', no: '의견', h: '반대 의견과 반영 결과', t: '엇갈린 의견' }];
const pwhat = p => p.what.replace(/높다$/, '높을 확률').replace(/닿는다$/, '닿을 확률').replace(/앞선다(\([^)]*\))?$/, '앞설 확률$1').replace(/^\d{4}년 \d+월 \d+일까지 /, '').replace(/낮다$/, '낮을 확률');
function caseView() {
  const C = cases(), c = C[S.cs] || C[0], L = [{ k: 'a', no: '', h: c.title, t: '결론' }, ...steps(c)], i = Math.min(S.cr, L.length - 1), x = L[i];
  return `${fdate('read', `<div class="seg ps" role="group" aria-label="글">${C.map((q, k) => `<button data-cs="${k}" aria-pressed="${q === c}">${esc(q.name.replace(/ 전망$|^앞으로 /g, ""))}</button>`).join('')}</div>`)}${band(i ? c.title : c.name, x.h, fmeta(c))}<div class="cs${c.kind === 'deep' ? ' dp' : ''}">
<div class="mid"><section class="pan lft${S.toc ? ' op' : ''}"><button class="tcb" data-toc="1" aria-expanded="${!!S.toc}"><b>${x.no}</b>${NW(x.t || x.h)}<u>${S.toc ? '접기' : `목차 ${L.length}개`}</u></button><ol class="lst">${L.map((q, k) => `<li><button data-cr="${k}" aria-pressed="${k === i}"><i>${q.no}</i><span>${NW(q.t || q.h)}</span></button></li>`).join('')}</ol></section><section class="pan sec csx k-${x.k}">${x.k === 'a' ? caseAns(c) : panel(c, x)}</section></div></div>`;
}
/* 첫 항목: 글 전체의 답. 결론 한 줄, 큰 숫자, 이유, 할 일이나 틀리는 때 */
const ansBox = (st, big, th, bs) => `<p class="ast">${NW(st)}</p>${big}<p class="ath">${NW(th)}</p><div class="sw n${bs.length}">${bs.map(b => `<p class="${b[2]}"><b>${b[0]}</b>${NW(b[1])}</p>`).join('')}</div>`;
function caseAns(c) {
  const p = c.stance, f = c.plan?.find(r => !/^지금/.test(r.when)) || c.plan?.[0];
  return ansBox(p.text, `<div class="abg one"><div><b>${pc(p.p)}</b>${c.kind === 'deep' && Math.abs(p.p - .5) <= .05 ? '<i class="hf">반반</i>' : ''}</div><div><span>${NW(pwhat(p))}</span><div class="tr"><i style="width:${p.p * 100}%"></i>${p.base == null ? '' : `<u style="left:${p.base * 100}%"></u>`}</div><small>${p.base == null ? '' : `평소 ${pc(p.base)}, `}${p.due.slice(0, 4)}년 ${dl(p.due)}까지</small></div></div>`, [].concat(c.thesis).join(' '),
    [f && ['대응 전략', `${f.when}: ${f.what}`, 'so'], !f && p.note && ['참고 수치', `${p.note}.`, 'so'], c.wrong_if ? ['전망이 빗나가는 조건', c.wrong_if, 'wk0'] : c.stop?.[0] && ['중단 기준', `${c.stop[0].what}: ${c.stop[0].line}`, 'wk0']].filter(Boolean));
}
const srcs = (c, a) => a?.length ? `<p class="sr">출처 ${a.map(n => c.sources[n - 1]).map(s => /^https:/.test(s.url || '') ? `<a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a>` : esc(s.name)).join(' · ')}</p>` : '';
let figs = []; const svgBox = f => (figs.push(f), `<div class="cv2" data-f="${figs.length - 1}"></div>`);
function panel(c, x) {
  const q = x.q, txt = b => b ? `<div class="tx${[].concat(b).join('').length < 150 ? ' one' : ''}">${P([].concat(b))}</div>` : '', top = '';
  const tu = (cl, hs, rs) => `<table class="tu ${cl}"><thead><tr>${hs.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>${rs.map(r => `<tr>${r.map(t => `<td>${t}</td>`).join('')}</tr>`).join('')}</tbody></table>`, nm = (n, t) => `<b>${esc(n)}</b>${n === t ? '' : `<small>${esc(t)}</small>`}`;
  if (x.k === 'pl') return `${top}<ol class="todo">${c.plan.map(r => `<li><b class="nofit">${NW(r.when)}</b><div><h3>${NW(r.what)}</h3><p>${NW(r.if)}</p></div></li>`).join('')}</ol><p class="sr">${NW(c.stance.note)}</p>`;
  if (x.k === 'st') return `${top}${tu('d3', ['확인할 숫자', '지금', '중단 기준'], c.stop.map(t => [`<b>${NW(t.what)}</b>`, NW(t.now), NW(t.line)]))}${c.stop.filter(t => t.more).map(t => `<div class="sw n2">${t.more.map(m => `<p class="wk0"><b>${esc(m.b)}</b>${NW(m.t)}</p>`).join('')}</div>${srcs(c, t.src)}`).join('')}`;
  if (x.k === 'ot') return `${top}${tu('d2', ['회사', '제외 이유'], [...c.eyes.filter(e => !e.took).map(e => [nm(e.pick, e.t), NW(e.why)]), ...c.others.map(e => [nm(e.name, e.t), NW(e.why_not)])])}`;
  if (x.k === 'co') return `${top}${tu('d4', ['위원', '의견', '반영', '이유'], c.council.map(e => [`<b>${esc(e.who)}</b>`, NW(e.said), `<b class="${e.took === '받음' ? '' : 'no0'}">${e.took === '받음' ? '반영' : '미반영'}</b>`, NW(e.why)]))}`;
  if (x.k === 'v') { const N = t => parseFloat(String(t).replace(/,/g, '')), now = N(c.stance.from); return `${top}<div class="fig sv"><h3>2027년 말 S&amp;P&nbsp;500 목표 지수</h3>${svgBox({ kind: 'views', title: x.h, now, mine: N(c.stance.level), items: q.map(v => ({ who: v.name, v: N(v.num), d: v.date })) })}</div>${txt(c.views_text)}`; }
  if (x.k === 'm') return `${top}<div class="fig sv sc">${svgBox({ kind: 'scale', title: x.h, rows: q.rows, base: c.stance.base })}</div><ol class="mr">${q.rows.map((m, k) => `<li class="${k === q.rows.length - 1 ? 'z' : ''}"><b>${esc(m.v)}</b><div><h3>${F(m.what)}</h3><p>${NW(m.how || '')}</p></div></li>`).join('')}</ol>`;
  if (x.k === 't') return `${top}<table class="tu"><thead><tr><th>이 숫자가</th><th>지금</th><th>이렇게 되면</th><th>전망을 고친다</th></tr></thead><tbody>${q.map(t => `<tr><td><b>${NW(t.what)}</b><small>${NW(t.text || '')}</small></td><td>${F(t.now)}</td><td>${F(t.line)}</td><td><b class="${t.p > c.stance.p ? 'hi' : 'lo'}"><small>${pc(c.stance.p)}에서</small> ${pc(t.p)}로</b></td></tr>`).join('')}</tbody></table><p class="sr">%는 그 일이 일어날 확률이 아니라, 일어났을 때 고쳐 쓸 전망이다. 계산값이 아니라 판단값이다.</p><div class="sw ev"><p class="so"><b>전망이 빗나가는 조건</b>${NW(c.wrong_if)}</p>${c.watch?.length ? `<div class="wk0"><b>주요 일정</b><ul>${c.watch.map(w => `<li><i>${md(w.d)}</i>${NW(w.what)}</li>`).join('')}</ul></div>` : ''}</div>`;
  const A = q.so ? ['시사점', q.so] : null, B = q.weak ? ['이 근거의 한계', q.weak] : null, Z = q.why_not ? ['전망을 유지하는 이유', q.why_not] : null, bs = [A, Z, B].filter(Boolean);
  return `${top}${q.fig ? cfig(q.fig) : ''}${txt(q.body)}<div class="sw n${bs.length}">${bs.map(b => `<p class="${b === B ? 'wk0' : 'so'}"><b>${b[0]}</b>${NW(b[1])}</p>`).join('')}</div>${srcs(c, q.src)}`;
}
function cfig(f) {
  const head = `${f.title ? `<h3>${NW(f.title)}</h3>` : ''}${f.sub ? `<p class="sb">${NW(f.sub)}</p>` : ''}`;
  if (f.kind === 'grid') { const best = Math.max(...f.cells.flat().map(v => Math.abs(v / f.base - 1))) || 1, H = q => { const m = q.match(/^(.*) (\S+)$/) || [0, '', q]; return `<b>${esc(m[2])}</b><small>${F(m[1])}</small>`; };
    return `<div class="fig cg">${head}<table class="gd"><thead><tr><th><small>${F(f.corner || '')}</small></th>${f.cols.map(x => `<th>${H(x)}</th>`).join('')}</tr></thead><tbody>${f.cells.map((R, a) => `<tr><th>${H(f.rows[a])}</th>${R.map((v, b) => { const d = v / f.base - 1, z = Math.round(d * 100); return `<td class="${f.mark.row === a && f.mark.col === b ? 'mk' : ''}" style="background:rgba(${d >= 0 ? '201,76,73' : '74,116,198'},${(.06 + .44 * Math.abs(d) / best).toFixed(2)})"><b>${v.toLocaleString()}</b><small>${z > 0 ? '+' : z < 0 ? '−' : ''}${Math.abs(z)}%</small></td>`; }).join('')}</tr>`).join('')}</tbody></table></div>`; }
  if (f.kind === 'bars' && (f.items.length <= 8 || f.items.some(i => i.v < 0)) && !f.items.every(i => /^\d{4}$/.test(i.name))) { const vs = f.items.map(i => i.v), lo = Math.min(0, ...vs), hi = Math.max(0, ...vs); return `<div class="fig" style="--lb:${Math.min(240, Math.max(...f.items.map(i => i.name.length)) * 14 + 12)}px">${head}<ul class="rows ${lo < 0 ? '' : 'mono'}">${f.items.map(i => `<li class="${i.hot ? 'em' : ''}"><span>${NW(i.name)}</span>${bar(i.v, lo, hi, (lo < 0 && i.v > 0 ? '+' : '') + num(i.v, f.unit))}</li>`).join('')}</ul></div>`; }
  if (f.kind === 'pair') { const hi = Math.max(...f.items.flatMap(i => [i.a, i.b])); return `<div class="fig pr" style="--lb:158px">${head}<ul class="rows">${f.items.map(i => `<li class="${i.hot ? 'em' : ''}"><span>${NW(i.name)}</span><div class="bar"><span>${esc(f.al)}</span><div class="o"><i style="width:${i.a / hi * 72}%"></i><b>${num(i.a, f.unit)}</b></div><span>${esc(f.bl)}</span><div class="w"><i style="width:${i.b / hi * 72}%"></i><b>${num(i.b, f.unit)}</b></div></div></li>`).join('')}</ul></div>`; }
  return `<div class="fig sv">${head}${svgBox(f)}</div>`;
}
function drawFigs() { const K = { dots, line, views: vws, scale, bars: colm }; $$('.cv2').forEach(el => { const f = figs[+el.dataset.f], W = el.clientWidth, H = el.clientHeight; if (f && W && H) el.innerHTML = `<svg role="img" aria-label="${esc(f.title || '')}">${K[f.kind](f, W, H)}</svg>`; }); }
const T = (x, y, t, o = '') => `<text x="${x}" y="${y}" font-size="14" fill="#5d6b74" ${o}>${esc(t)}</text>`, WN = '#7a1426', IK = '#14232e';
/* 해마다의 막대 */
function colm(f, W, H) {
  const n = f.items.length, hi = Math.max(...f.items.map(i => i.v)), y = v => 24 + (H - 50) * (1 - v / hi), w = W / n, bw = Math.min(58, w * .56), sm = W < 600; let g = '';
  f.items.forEach((i, k) => { const c = w * (k + .5), co = i.hot ? WN : '#8d9aa1'; g += `<rect x="${c - bw / 2}" y="${Math.min(y(i.v), y(0) - 3)}" width="${bw}" height="${Math.max(3, y(0) - y(i.v))}" fill="${co}"/>` + T(c, y(i.v) - 7, num(sm ? Math.round(i.v) : i.v, sm ? '' : f.unit), `text-anchor="middle" style="font-size:${sm ? 14 : 16}px;font-weight:780;fill:${i.hot ? WN : IK}"`) + T(c, H - 5, sm && /^\d{4}$/.test(i.name) ? "’" + i.name.slice(2) : i.name, `text-anchor="middle" style="font-weight:${i.hot ? 800 : 550};fill:${i.hot ? WN : '#5d6b74'}"`); });
  return g + `<line x1="0" x2="${W}" y1="${y(0)}" y2="${y(0)}" stroke="${IK}" stroke-width="1.5"/>`;
}
/* 증권사마다의 내년 말 숫자 */
function vws(f, W, H) {
  const R = [...f.items.map(i => ({ ...i })), { who: '석코노미', v: f.mine, me: 1 }].sort((a, b) => b.v - a.v), L = 158, lo = Math.min(f.now, ...R.map(r => r.v)) - 180, hi = Math.max(...R.map(r => r.v)), x = v => L + (W - L - 66) * (v - lo) / (hi - lo), h = (H - 22) / R.length; let g = '';
  if (f.median) g += `<line x1="${x(f.median)}" x2="${x(f.median)}" y1="20" y2="${H}" stroke="#8d9aa1" stroke-dasharray="4 4" stroke-width="1.5"/>` + T(x(f.median), 13, `중간값 ${num(f.median)}`, 'text-anchor="middle" font-weight="700"');
  g += `<line x1="${x(f.now)}" x2="${x(f.now)}" y1="20" y2="${H}" stroke="${IK}" stroke-width="1.5"/>` + T(x(f.now), 13, `지금 ${num(f.now)}`, `text-anchor="middle" font-weight="700"`);
  R.forEach((r, k) => { const y = 22 + h * (k + .5), c = r.me ? WN : r.v < f.now ? '#4a74c6' : '#8d9aa1'; if (r.me) g += `<rect x="-8" y="${y - h / 2}" width="${W + 16}" height="${h}" rx="6" fill="#f0dfe2"/>`; g += T(0, y + 5, r.who, `style="fill:${r.me ? WN : IK};font-weight:${r.me ? 850 : 600}"`) + `<line x1="${x(f.now)}" x2="${x(r.v)}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="${r.me ? 5 : 3}"/><circle cx="${x(r.v)}" cy="${y}" r="${r.me ? 8 : 5.5}" fill="${c}"/>` + T(x(r.v) + (r.v < f.now ? -13 : 13), y + 5, num(r.v), `text-anchor="${r.v < f.now ? 'end' : 'start'}" style="fill:${r.me ? WN : IK};font-weight:${r.me ? 850 : 700}"`); });
  return g;
}
/* 0에서 100 사이 어디인지 */
function scale(f, W, H) {
  const LV = [], P0 = [...f.rows.map((r, k) => ({ v: parseFloat(r.v), n: r.what, z: k === f.rows.length - 1 })), { v: Math.round(f.base * 100), n: '평소', b: 1 }].sort((a, b) => a.v - b.v), x = v => 14 + (W - 28) * v / 100, y = H / 2 - (W < 500 ? 7 : 0); let g = `<rect x="14" y="${y - 6}" width="${W - 28}" height="12" rx="6" fill="#d5dde0"/>` + T(14, y + 28, '0%') + T(W - 14, y + 28, '100%', 'text-anchor="end"');
  P0.forEach((p, k) => { const wl = `${p.n} ${p.v}%`.length * 11 + 10, tx = Math.min(Math.max(x(p.v), wl / 2), W - wl / 2), q0 = LV[k - 2], hit = q0 && tx - q0[0] < (wl + q0[1]) / 2 && !q0[2]; LV.push([tx, wl, hit]); const up = k % 2 === 0, dy = hit ? 21 : 0, c = p.z ? WN : p.b ? '#8d9aa1' : IK; g += `<circle cx="${x(p.v)}" cy="${y}" r="${p.z ? 12 : 8}" fill="${c}" stroke="#fff" stroke-width="2"/>` + T(tx, up ? y - 21 - dy : y + (W < 500 ? 44 : 33) + dy, `${p.n} ${p.v}%`, `text-anchor="middle" style="font-size:15px;font-weight:780;fill:${c}"`); });
  return g;
}
const ticks = (lo, hi, n) => { const w = (hi - lo) / n, m = 10 ** Math.floor(Math.log10(w)), s = [1, 2, 2.5, 5, 10].map(k => k * m).find(k => k >= w), o = []; for (let v = Math.ceil(lo / s) * s; v <= hi + 1e-9; v += s) o.push(+v.toFixed(6)); return o; };
/* 점 하나가 한 번의 일. 겹치면 위아래로 비킴 */
function dots(f, W, H) {
  const all = f.groups.flatMap(g => g.items.map(i => i.v)), z = f.zero ?? 0, lo = Math.min(z, ...all), hi = Math.max(z, ...all), pad = (hi - lo) * .05, sm = W < 500, L = sm ? 8 : Math.min(170, W * .26), x = v => L + (W - L - 14) * (v - lo + pad) / (hi - lo + 2 * pad), B = 26, rh = (H - B) / f.groups.length, pack = (A, R) => { const put = []; let far = 0; for (const i of A) { const X = x(i.v); let y = 0; for (let s = 0; s < 40; s++) { y = (s % 2 ? 1 : -1) * Math.ceil(s / 2) * (R * 2 + 1); if (!put.some(p => Math.hypot(p[0] - X, p[1] - y) < R * 2)) break; } put.push([X, y, i]); far = Math.max(far, Math.abs(y)); } return [put, far + R]; };
  const srt = f.groups.map(q => [...q.items].sort((a, b) => a.v - b.v)); let R = Math.min(9, W / 60); while (R > 3 && srt.some(A => pack(A, R)[1] > (sm ? rh - 42 : rh) / 2 - 2)) R -= .5;
  let g = ''; for (const t of ticks(lo - pad, hi + pad, W < 500 ? 4 : 8)) g += `<line x1="${x(t)}" x2="${x(t)}" y1="0" y2="${H - B}" stroke="#dde4e7"/><text x="${x(t)}" y="${H - 6}" text-anchor="middle" font-size="14" fill="#5d6b74">${esc(num(t, f.unit))}</text>`;
  g += `<line x1="${x(z)}" x2="${x(z)}" y1="0" y2="${H - B}" stroke="#14232e" stroke-width="2"/>`;
  f.groups.forEach((q, k) => { const cy = sm ? rh * k + 40 + (rh - 42) / 2 : rh * (k + .5), ty = sm ? rh * k + 18 : cy - 4, up = q.items.filter(i => i.v > z).length, md0 = srt[k], med = md0.length ? (md0[(md0.length - 1) >> 1].v + md0[md0.length >> 1].v) / 2 : null;
    if (k) g += `<line x1="0" x2="${W}" y1="${rh * k}" y2="${rh * k}" stroke="#cfd8dc"/>`;
    g += `<text x="0" y="${ty}" font-size="16" font-weight="800" fill="${q.hot ? '#7a1426' : '#14232e'}">${esc(q.name)}</text><text x="${sm ? W : 0}" y="${sm ? ty : cy + 17}" text-anchor="${sm ? 'end' : 'start'}" font-size="14" fill="#5d6b74">${q.items.length}번 가운데 ${up}번 오름</text>`;
    if (med != null) g += `<line x1="${x(med)}" x2="${x(med)}" y1="${cy - (sm ? rh - 42 : rh) * .4}" y2="${cy + (sm ? rh - 42 : rh) * .4}" stroke="${q.hot ? '#7a1426' : '#8d9aa1'}" stroke-width="3" stroke-dasharray="4 4"/>`;
    for (const [X, dy, i] of pack(md0, R)[0]) { const Y = cy + dy; g += `<circle cx="${X}" cy="${Y}" r="${R}" fill="${q.hot ? '#7a1426' : '#7f9099'}" fill-opacity=".86" stroke="#fff"><title>${esc(i.t)} ${esc(num(i.v, f.unit))}</title></circle>`; } });
  return g;
}
function line(f, W, H) {
  const S0 = f.series, cat = !/^\d{4}(-|$)/.test(S0[0].points[0][0]), sm = W < 600, ms = p => { const [y, m = 7, d = 15] = p[0].split('-'); return Date.UTC(y, m - 1, d); }, X0 = S0.map(s => s.points.map((p, k) => cat ? k : ms(p))), ys = [...S0.flatMap(s => s.points.map(p => p[1])), ...(f.lines || []).map(l => l.v)], a = Math.min(...X0.flat()), b = Math.max(...X0.flat());
  const lo = Math.min(...ys), hi = Math.max(...ys), pd = (hi - lo) * .14 || 1, L = cat ? 64 : 48, R = cat ? 64 : sm ? 58 : 190, TT = cat ? 24 : 8, B = 28, x = t => L + (W - L - R) * (t - a) / (b - a || 1), y = v => TT + (H - TT - B) * (hi + pd - v) / (hi - lo + 2 * pd); let g = '';
  if (!cat) { for (const t of ticks(lo - pd, hi + pd, 4)) if (!(f.lines || []).some(l => l.v === t)) g += `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" stroke="${t === 0 ? '#8d9aa1' : '#dde4e7'}"/>` + T(L - 8, y(t) + 5, num(t, f.unit), 'text-anchor="end"');
    if (b - a < 6e10) { const d = new Date(a); for (let k = 0; k < 24; k++) { const t = Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + k + 1, 1); if (t > b) break; if (sm && k % 2 && b - a > 1.2e10) continue; g += T(x(t), H - 5, `${new Date(t).getUTCMonth() + 1}월`, 'text-anchor="middle"'); } }
    else { const y0 = new Date(a).getUTCFullYear(), y1 = new Date(b).getUTCFullYear(), st = Math.ceil((y1 - y0) / (sm ? 4 : 8)) || 1; for (let k = y0; k <= y1; k += st) { const t = S0[0].points.every(p => /^\d{4}$/.test(p[0])) ? Date.UTC(k, 6, 15) : Date.UTC(k, 0, 15); if (t >= a - 9e8) g += T(x(t), H - 5, k, 'text-anchor="middle"'); } } }
  const T0 = []; for (const l of f.lines || []) g += `<line x1="${cat ? 0 : L}" x2="${W - (cat ? 0 : R)}" y1="${y(l.v)}" y2="${y(l.v)}" stroke="${WN}" stroke-width="1.5" stroke-dasharray="5 5"/>` + T(cat ? 0 : L - 8, y(l.v) + (cat ? -7 : 5), l.name, `text-anchor="${cat ? 'start' : 'end'}" style="fill:${WN};font-weight:750"`);
  S0.forEach((s, k) => { const P1 = s.points, c = cat || !s.hot ? IK : WN; g += `<path d="${P1.map((p, i) => (i ? 'L' : 'M') + x(X0[k][i]).toFixed(1) + ' ' + y(p[1]).toFixed(1)).join('')}" fill="none" stroke="${c}" stroke-width="${cat ? 3 : 2.4}" stroke-linejoin="round"/>`;
    if (cat) P1.forEach((p, i) => { g += `<circle cx="${x(i)}" cy="${y(p[1])}" r="6.5" fill="${c}"/>` + T(x(i), y(p[1]) - 15, num(p[1], f.unit), `text-anchor="middle" style="font-size:18px;font-weight:820;fill:${c}" stroke="#f3f6f7" stroke-width="5" paint-order="stroke"`) + T(x(i), H - 5, p[0], 'text-anchor="middle" font-weight="650"'); });
    else { const e = P1[P1.length - 1], ex = x(X0[k][P1.length - 1]); let Y = y(e[1]); while (T0.some(t => Math.abs(t - Y) < 40)) Y += 40; T0.push(Y); g += `<circle cx="${ex}" cy="${y(e[1])}" r="6" fill="${c}"/>` + T(ex + 13, Y + 7, num(e[1], f.unit), `style="font-size:${sm ? 15 : 23}px;font-weight:840;fill:${c}"`) + (sm ? '' : T(ex + 13, Y + 27, s.name, `style="font-weight:700;fill:${c}"`)); } });
  return g;
}
function fitCase() { const s = $('.csx'); if (!s) return; const tx = $('.tx', s); if (tx && wide() && !$('.es')) { let z = 17; const go1 = () => tx.style.setProperty('--fs', z + 'px'), fg = $('.fig', s), need = fg ? (fg.classList.contains('sv') ? 215 : fg.scrollHeight) : 0; go1(); while (z > 15 && (s.scrollHeight > s.clientHeight + 1 || fg && fg.clientHeight < need)) { z -= .5; go1(); } } drawFigs(); }

/* ---------- 새 기둥 넷: 이번 주 핵심, 새로운 시각, 리포트 비교, 산업별 판단 ---------- */
const N3 = () => D.n3, PILL = { 더: ['비중 확대', 'go'], 유지: ['유지', 'ho'], 덜: ['비중 축소', 'st'] };
const day3 = (r = '') => date(`<b>제${N3().no}호</b> · 미국 ${md(N3().asof)} 종가까지`, r);
const mt = t => `<table class="mt"><thead><tr>${t.cols.map(c => `<th>${NW(c)}</th>`).join('')}</tr></thead><tbody>${t.rows.map(r => `<tr>${r.map(c => `<td>${NW(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
const levels = f => { const A = [...f.items].sort((a, b) => b.v - a.v), n = A.find(i => i.hot).v; return `<div class="fig lv"><h3>${NW(f.title)}</h3><ol>${A.map(i => `<li class="${i.hot ? 'em' : ''}"><b>${i.v.toLocaleString()}</b><span>${esc(i.name)}</span><small>${i.hot ? '' : (i.v > n ? '+' : '−') + Math.abs((i.v / n - 1) * 100).toFixed(1) + '%'}</small></li>`).join('')}</ol></div>`; };
const f3 = q => q.table ? '' : q.fig ? (q.fig.kind === 'levels' ? levels(q.fig) : cfig(q.fig)) : '';
function must() {
  const [c, ...L] = N3().must.cards, n3 = N3(), wk = cases()[0], go4 = [...['only', 'reports', 'power'].map(k => [k, n3[k].tab, n3[k].title]), ...(wk ? [['fore-read', '전망', wk.title]] : [])];
  return `${day3()}${band(n3.must.sub, n3.must.title)}<div class="mu"><section class="pan ld"><h2 class="ser">${NW(c.h)}</h2><div class="ac"><b>대응 전략</b><p>${NW(c.act)}</p></div><div class="ldv"><p class="v"><b>${esc(c.v)}</b><span>${NW(c.vs)}</span></p><p class="p">${NW(c.p)}</p></div><ol class="br3 nofit">${c.table.rows.map(r => `<li><b>${NW(r[0])}</b><span>${NW(r[1])}</span><strong>${NW(r[2])}</strong></li>`).join('')}</ol><footer><span>다음 확인일 <b>${esc(c.d)}</b></span><button class="btn" data-mu="0">자세히 보기</button></footer></section>
<div class="rt">${L.map((c, i) => `<button class="pan" data-mu="${i + 1}"><span class="v"><b>${esc(c.v)}</b><small>${NW(c.vs)}</small></span><span class="tt3"><strong class="ser">${NW(c.h)}</strong><u>${NW(c.p)}</u><em><i>대응</i>${NW(c.act)}</em></span></button>`).join('')}</div>
<nav class="g4" style="--n:${go4.length}" aria-label="이번 호의 글">${go4.map(g => `<button data-go="${g[0]}"><small>${esc(g[1])}</small><b class="ser">${NW(g[2])}</b></button>`).join('')}</nav></div>`;
}
/* 표지: n3.cover가 있는 호에만 첫 탭으로 나온다. 막대 높이는 값의 비율 그대로(0에서 시작). 글자가 12% 커져도 되게 막대와 글을 따로 놓는다 */
function cover() {
  const c = N3().cover, b = c.big, bars = (x, u) => { const m = Math.max(x[0][1], x[1][1]); return x.map(q => `<span class="${q[1] / m < .45 ? 'lo' : ''}" style="--h:${(q[1] / m * 100).toFixed(2)}%"><i>${esc(q[0])}</i><b>${q[1].toLocaleString('en', { maximumFractionDigits: 2 })}</b>${u ? `<small>${esc(u)}</small>` : ''}</span>`).join(''); };
  const r = (b.a[1] / b.b[1] * 100).toFixed(3), facts = `<dl>${b.facts.map(f => `<div><dt>${esc(f[0])}</dt><dd>${NW(f[1])}</dd></div>`).join('')}</dl>`;
  return `${day3()}<div class="cvr"><button class="cvm nofit" data-mu="${b.mu}" style="--r:${r}"><span class="cvt"><small>${esc(c.kick)}</small><strong class="ser">${c.title.map(esc).join('<br>')}</strong></span><span class="cva"><i>${esc(b.a[0])}</i><b>${b.a[1]}</b><small>${esc(b.unit)}</small></span><span class="cvb"><strong>${b.h.map(esc).join('<br>')}</strong>${facts}<em><span>${esc(b.gap)}</span></em><span class="cvn"><i>${esc(b.b[0])}</i><b>${b.b[1]}</b><small>${esc(b.unit)}</small></span></span></button><div class="cvf nofit">${facts}</div>
<div class="cvl nofit">${c.rows.map(q => `<button class="pan" data-mu="${q.mu}"><span class="cvg"><small>${esc(q.cap)}</small><span class="cvs">${bars(q.bars, q.unit)}</span></span><span class="cvx"><strong class="ser">${NW(q.h)}</strong><u>${NW(q.p)}</u><em>${NW(q.so)}</em></span></button>`).join('')}</div></div>`;
}
const estep = e => [{ no: '', kind: 'a', h: e.title, t: '결론' }, ...e.steps];
function essayAns(e) {
  const b = e.big, T2 = b.two || [[b.k || '', b.v, b.s]], top = Math.max(...T2.map(t => parseFloat(t[1]))), w = e.steps.find(q => q.kind === 'p')?.wrong, d = e.steps.find(q => q.kind === 'd')?.rows[0];
  return ansBox(e.stand, `<div class="abg"><h3>${NW(b.t)}</h3>${T2.map(t => `<div><em>${NW(t[0])}</em><b>${NW(t[1])}</b><u style="--w:${parseFloat(t[1]) / top * 100}%"></u><small>${NW(t[2])}</small></div>`).join('')}</div>`, e.thesis, [d && ['대응 전략', `${d[0]}: ${d[1]}`, 'so'], w && ['전망이 빗나가는 조건', w, 'wk0']].filter(Boolean));
}
function essay(id) {
  const e = N3()[id], L = estep(e), i = Math.min(S.e[id], L.length - 1), x = L[i], bs = [['시사점', x.so, 'so'], ['이 근거의 한계', x.weak, 'wk0']].filter(b => b[1]);
  const mid = x.kind === 'a' ? essayAns(e) : x.kind === 'p' ? `<ol class="fc">${x.rows.map(r => `<li><b>${r[0]}%</b><div class="tr"><i style="width:${r[0]}%"></i></div><p><small>${esc(r[1])}</small>${NW(r[2])}</p></li>`).join('')}</ol><div class="sw n1"><p class="so"><b>전망이 빗나가는 조건</b>${NW(x.wrong)}</p></div>`
    : x.kind === 'd' ? `<ol class="todo">${x.rows.map(r => `<li><b>${NW(r[0])}</b><div><h3>${NW(r[1])}</h3><p>${NW(r[2])}</p></div></li>`).join('')}</ol>${x.note ? `<p class="sr">${NW(x.note)}</p>` : ''}`
    : `${x.table ? `<div class="fig tbx">${mt(x.table)}</div>` : f3(x)}<div class="tx">${P(x.body)}</div><div class="sw n${bs.length}">${bs.map(b => `<p class="${b[2]}"><b>${b[0]}</b>${NW(b[1])}</p>`).join('')}</div>${srcs(e, x.src)}`;
  return `${day3(`<span class="tg">${esc(e.tag)}</span>`)}${band(i ? e.title : e.tab, x.h)}<div class="cs es">
<div class="mid"><section class="pan lft${S.toc ? ' op' : ''}"><button class="tcb" data-toc="1" aria-expanded="${!!S.toc}"><b>${esc(x.no)}</b>${NW(x.t)}<u>${S.toc ? '접기' : `목차 ${L.length}개`}</u></button><ol class="lst">${L.map((q, k) => `<li><button data-es="${k}" aria-pressed="${k === i}"><i>${esc(q.no)}</i><span>${NW(q.t)}</span></button></li>`).join('')}</ol></section><section class="pan sec csx k-${x.kind || 'r'}">${x.more ? '<button class="btn mor" data-more="1">' + esc(x.more.h) + '</button>' : ''}${mid}</section></div></div>`;
}
function power() {
  const w = N3().power, ex = k => { const v = w.rows.map(r => r[k]); return [Math.min(0, ...v), Math.max(0, ...v)]; }, a = ex('w13'), b = ex('d200'), sg = v => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(1)}%`;
  const [, st1, st2] = w.stand.match(/^(.*?[다]\.) ?(.*)$/s) || [0, w.tab, w.stand];
  const big = w.rows.map((r, i) => [r, i]).filter(x => x[0].v !== '유지'), sm = w.rows.map((r, i) => [r, i]).filter(x => x[0].v === '유지'), pl = r => `<span class="pl">${PILL[r.v][0]}</span>`;
  return `${day3('<span class="tg">첫 채점은 2027년 3월 24일</span>')}${band(st1, w.title)}<div class="pw"><div class="pwb" style="--n:${big.length}">${big.map(([r, i]) => `<button class="pan ${PILL[r.v][1]}" data-pw="${i}"><span class="ph"><b>${esc(r.n)}</b><small>${esc(r.t)}</small>${pl(r)}</span><u>${NW(r.why)}</u><span class="pn"><span><small>13주 수익률</small><b class="${r.w13 < 0 ? 'dn' : 'up'}">${sg(r.w13)}</b></span><span><small>200일 평균 대비</small><b class="${r.d200 < 0 ? 'dn' : 'up'}">${sg(r.d200)}</b></span><em><small>판단 변경 조건</small><span>${NW(r.turn)}</span></em></span></button>`).join('')}</div>
<section class="pan"><table class="bd9"><thead><tr><th>비중 유지 업종</th><th>13주 수익률</th><th>200일 평균 대비</th><th>근거</th><th>판단 변경 조건</th></tr></thead><tbody>${sm.map(([r, i]) => `<tr class="ho"><td><button data-pw="${i}"><b>${esc(r.n)}</b><small>${esc(r.t)}</small></button></td><td>${bar(r.w13, a[0], a[1], sg(r.w13), '', 62, innerWidth < 1000 ? 38 : 27)}</td><td>${bar(r.d200, b[0], b[1], sg(r.d200), '', 62, innerWidth < 1000 ? 38 : 27)}</td><td>${NW(r.why)}</td><td>${NW(r.turn)}</td></tr>`).join('')}</tbody></table><p class="sr">${NW(st2)}</p></section></div>`;
}
const PG = { cover, must, power, only: () => essay('only'), reports: () => essay('reports') }, T3 = () => (N3().cover ? [['cover', '표지']] : []).concat(['must', 'only', 'reports', 'power'].map(k => [k, N3()[k].tab])).concat(D.tabs.some(t => t.id === 'deep3') ? [['deep3', '깊이']] : [], [['fore', '전망']]), T2 = () => [['week', '한 주'], ...D.tabs.slice(1).filter(t => t.id !== 'deep3').map(t => [t.id, t.name])];
const isOld = t => t !== 'deep3' && (t === 'week' || D.tabs.some(q => q.id === t));
function nav(old) { if (nav.k === old) return; nav.k = old; $('#tabs').innerHTML = (old ? T2() : T3()).map(([a, b]) => `<button role="tab" data-go="${a}">${esc(b)}</button>`).join(''); $('#iss').value = old ? D.date : LIST[0].date; }

/* ---------- 길 ---------- */
function draw() {
  const t = D.tabs.find(t => t.id === R.t);
  nav(isOld(R.t)); V.innerHTML = PG[R.t] ? PG[R.t]() : R.t === 'week' ? week() : R.t === 'fore' ? (FV[R.s] || path)() : article(t);
  $$('#tabs button').forEach(b => { const on = b.dataset.go === R.t; b.setAttribute('aria-selected', on); b.tabIndex = on ? 0 : -1; if (b.dataset.go.split('-')[0] === R.t) b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); });
  fit();
}
function fitDet() { const d = $('.det'); if (!d || !wide()) return; const q = $$('.qs li', d); q.forEach(e => e.hidden = false); d.classList.remove('tight9'); if (d.scrollHeight > d.clientHeight + 1) d.classList.add('tight9'); const lap = () => d.lastElementChild.getBoundingClientRect().bottom > d.getBoundingClientRect().bottom - 14; while (q.length > 1 && (d.scrollHeight > d.clientHeight + 1 || lap())) q.pop().hidden = true; }
/* 확률이 몰려 이름이 겹치면 같은 줄에서 옆으로 조금 벌린다 */
function spread() { for (const s of ['xa', 'xb', 'xc', 'xd']) { const E = $$('.ax .' + s).filter(e => e.offsetWidth); E.forEach(e => e.style.marginLeft = ''); const G = E.map(e => ({ e, r: e.getBoundingClientRect() })).sort((a, b) => a.r.left - b.r.left), X = G.map(g => g.r.left); if (G.length < 2) continue;
  for (let n = 0; n < 40; n++) for (let i = 1; i < G.length; i++) { const o = X[i - 1] + G[i - 1].r.width + 8 - X[i]; if (o > .5) { X[i - 1] -= o / 2; X[i] += o / 2; } }
  G.forEach((g, i) => { const m = X[i] - g.r.left; if (Math.abs(m) > .5) g.e.style.marginLeft = m + 'px'; }); } 
  const S = $('.ax .st'); if (!S || !S.offsetWidth) return; S.style.transform = ''; const T = $$('.ax .t').map(e => e.getBoundingClientRect());   // 결론 글자가 이름과 닿으면 막대의 왼쪽이나 오른쪽으로
  const hit = () => { const r = S.getBoundingClientRect(); return T.reduce((n, b) => n + Math.max(0, Math.min(r.right, b.right) - Math.max(r.left, b.left) + 4) * (Math.min(r.bottom, b.bottom) - Math.max(r.top, b.top) > 3), 0); };
  let best = hit(), at = ''; for (const t of ['translateX(-6px)', 'translateX(calc(-100% + 6px))']) { if (!best) break; S.style.transform = t; const h = hit(); if (h < best) { best = h; at = t; } } S.style.transform = at; }
function fit() { zoomText(); tie(V); spread(); fan(); fitSec(); fitRead(); fitDet(); fitCase(); window.TextFit?.run?.(V); const s = $('.sec:not(.rp0):not(.csx)'), tx = s && $('.tx', s); if (!tx || !wide()) return;
  const v = [...tx.children].filter(e => !e.hidden); while (v.length && s.scrollHeight > s.clientHeight + 1) { v.pop().hidden = true; $('[data-full]', s).hidden = false; } }   // 글자 맞춤 뒤 한 번 더 확인
let refocus;
function route() { const [a, b] = location.hash.slice(1).split('-'); R.t = a === 'fore' || (PG[a] && (a !== 'cover' || N3().cover)) || isOld(a) || D.tabs.some(t => t.id === a) ? a : N3().cover ? 'cover' : 'must'; R.s = R.t === 'fore' ? (FV[b] ? b : 'path') : Math.max(0, (parseInt(b) || 1) - 1); draw(); if (refocus) { $(refocus)?.focus({ preventScroll: true }); refocus = null; } }
const go = h => { if (location.hash === '#' + h) return route(); location.hash = h; if (!wide()) scrollTo(0, 0); };
document.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) { if (e.target.id === 'ov') shut(); return; } const d = b.dataset, keep = (k, v, q) => { S[k] = v; draw(); $(q)?.focus({ preventScroll: true }); };
  if (d.go) { go(d.go); refocus = `[data-go="${d.go}"]`; } else if (d.s) { go(`${R.t}-${+d.s + 1}`); refocus = `[data-s="${d.s}"]`; } else if ('x' in d) shut();
  else if (d.pg) { $('#ov').pg += +d.pg; fitFull(); }
  else if (d.full === 'week') { const t = D.tabs[0], i = t.blocks.findIndex(b => b.t === 'h'); full(t.blocks[i].text, t.blocks.slice(i + 1).filter(b => b.t !== 'watch' && b.t !== 'src').map(renderB).join('') + refs(t)); }
  else if (d.full === 'odds') allOdds(); else if (d.full === 'why') whyMore(); else if (d.full === 'score') scoreMore();
  else if (d.full === 'nums') { const t = D.tabs[0], x = t.blocks.find(b => b.t === 'box'); full(x.h, P(x.text) + `<div class="tb">${tbl({ cols: ['이름', '지금', '한 주'], align: ['l', 'r', 'r'], rows: D.series.map(s => [s.n, s.last.toLocaleString('en', { minimumFractionDigits: 2 }), s.d]) })}</div>`); }
  else if (d.full) { const [a, i] = d.full.split('/'); fullSec(a, +i); }
  else if (d.ev) keep('path', +d.ev, `[data-ev="${d.ev}"]`); else if (d.sc) keep('scen', S.scen === +d.sc ? null : +d.sc, `[data-sc="${d.sc}"]`);
  else if (d.toc) { S.toc = !S.toc; draw(); } else if (d.es) { S.e[R.t] = +d.es; S.toc = false; draw(); $(`[data-es="${d.es}"]`)?.focus({ preventScroll: true }); }
  else if (d.mu) { const c = N3().must.cards[+d.mu]; full(c.h, `<div class="kl"><p>${NW(c.p)}</p></div>` + P(c.body), (c.table ? `<div class="fig tbx">${mt(c.table)}</div>` : f3(c)) + `<div class="ac"><b>대응 전략</b><p>${NW(c.act)}</p></div><p class="sr">출처 ${esc(c.src)}</p>`); }
  else if (d.more) { const x = estep(N3()[R.t])[S.e[R.t]].more; full(x.h, `<div class="fig tbx">${mt(x.table)}</div>`, ''); }
  else if (d.pw) { const w = N3().power.rows[+d.pw]; full(`${w.n}, ${PILL[w.v][0]}`, `<div class="kl"><p>${NW(w.why)}</p></div>` + P(w.body) + `<div class="ac"><b>판단 변경 조건</b><p>${NW(w.turn)}</p></div><p class="sr">채점선은 S&P 500과의 차이 ${w.ln}%포인트. 지난 5년 석 달마다의 차이에서 셋 가운데 하나가 이 안에 들었다.</p>`, ''); }
  else if (d.cs) { S.cr = 0; S.toc = false; keep('cs', +d.cs, `[data-cs="${d.cs}"]`); } else if (d.cr) S.toc = false, keep('cr', +d.cr, `[data-cr="${d.cr}"]`); else if (d.oldr) keep('old', d.oldr === '1', '[data-oldr]'); else if (d.rd) keep('read', +d.rd, `[data-rd="${d.rd}"]`); else if (d.od) keep('odds', +d.od, `[data-od="${d.od}"]`); else if (d.jd) keep('jd', +d.jd, `[data-jd="${d.jd}"]`); else if (d.cal) keep('cal', +d.cal, `[data-cal="${d.cal}"]`);
});
document.addEventListener('keydown', e => { if ($('#ov').hidden) return; if (e.key === 'Escape') shut(); if (e.key === 'Tab') { const f = $$('#ov button:not([disabled])').filter(b => b.offsetParent); if (!f.length) return; const i = Math.max(f.indexOf(document.activeElement), e.shiftKey ? 0 : -1); e.preventDefault(); f[(i + (e.shiftKey ? -1 : 1) + f.length) % f.length].focus(); } if (e.key === 'ArrowRight') $('#ov [data-pg="1"]:not([disabled])')?.click(); if (e.key === 'ArrowLeft') $('#ov [data-pg="-1"]:not([disabled])')?.click(); });
$('#tabs').addEventListener('keydown', e => { const b = $$('#tabs button'), i = b.indexOf(e.target), k = { ArrowRight: i + 1, ArrowLeft: i - 1 + b.length, Home: 0, End: b.length - 1 }[e.key]; if (i < 0 || k == null) return; e.preventDefault(); b[k % b.length].click(); });
/* 가장 새 호에 새 글이 있을 때만 이 화면. 없으면 옛 화면으로 보낸다 */
const ISS = '../../core/seokonomy/issues/', get = u => fetch(u, { cache: 'no-cache' }).then(r => { if (!r.ok) throw r.status; return r.json(); }), OLDP = h => location.assign('../?old' + (h || ''));
let LIST = [];
get(ISS + 'index.json').then(x => { LIST = x.issues.slice().sort((a, b) => a.date < b.date ? 1 : -1); return get(ISS + 'n3/' + LIST[0].date + '.json').catch(() => { location.replace('../?old'); return new Promise(() => {}); }); }).then(d => {
  D = d; if (d.n3?.deep) d.tabs.push({ ...d.n3.deep, id: 'deep3', name: '깊이' });   // 전략실의 깊이 원고가 오면 여섯째 탭
  const now = LIST[0];
  $('#iss').innerHTML = LIST.map(i => `<option value="${esc(i.date)}">제${esc(i.issue)}호 · ${md(i.date)}</option>`).join('');
  $('#iss').onchange = e => { const v = e.target.value; v === now.date ? go(N3().cover ? 'cover' : 'must') : v === D.date ? go('week') : OLDP('#week/' + v); }; addEventListener('pageshow', e => { if (e.persisted) nav.k = null, route(); });
  addEventListener('hashchange', () => { if (!$('#ov').hidden) shut(false); route(); }); let k; addEventListener('resize', () => { clearTimeout(k); k = setTimeout(() => { draw(); fitFull(); }, 120); }); route(); document.fonts?.ready.then(fit);
}).catch(e => { console.error(e); V.innerHTML = '<p class="wait">지면을 받지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>'; });
})();
