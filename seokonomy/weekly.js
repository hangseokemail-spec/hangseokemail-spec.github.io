/* 석코노미 화면 틀(12/7, S1 3절·실행서 판정 12) — 자료 core/seokonomy/issues/<토>.json·index.json.
   index.json이 없거나 비면 탭째 숨긴다(안내 문구 없음). 화면 완성은 12/10. 숫자는 {{키}}를 nums에서 그린다. */
(() => {
const BASE = '../core/seokonomy/issues/';
const VIEWS = ['story', 'depth', 'verdict', 'next'];
const AXN = {ai: 'AI', semi: '반도체', cyber: '사이버'};
const MOVE = {strong: ['강해짐', 'up'], same: ['그대로', ''], weak: ['약해짐', 'down']};
const arr = x => Array.isArray(x) ? x : x == null ? [] : [x];
const has = x => x != null && x !== '' && !(Array.isArray(x) && !x.length) && !(typeof x === 'object' && !Array.isArray(x) && !Object.keys(x).length);
let N = {};
const numText = n => { if (!n) return '–'; if (n.text != null) return String(n.text); const v = n.v ?? n.value, u = n.unit ?? n.u ?? ''; return typeof v === 'number' ? fmt(v, Math.abs(v) >= 100 ? 1 : 2) + (u === '%' || u === '%p' || u === 'bp' ? u : u ? ' ' + u : '') : String(v ?? '–'); };
const T = s => s ? esc(s).replace(/\{\{\s*([\w.:\-|]+)\s*\}\}/g, (_, k) => `<span class="nv" title="${esc([(N[k] || {}).asof, (N[k] || {}).src].filter(Boolean).join(' · '))}">${esc(numText(N[k]))}</span>`).replace(/⟦[^⟧]*⟧/g, '–') : '';
const P = s => has(s) ? `<p data-g>${T(s)}</p>` : '';
const L = (xs, f) => { xs = arr(xs).filter(Boolean); return xs.length ? `<ul class="fals" data-g>${xs.map(x => `<li>${f ? f(x) : T(typeof x === 'string' ? x : x.text || '')}</li>`).join('')}</ul>` : ''; };
const H = (t, body) => body && body.replace(/\s/g, '') ? `<h2 class="sec">${t}</h2>${body}` : '';

function story(s) {
  s = s || {};
  return `${has(s.one) ? `<section class="meaning"><div class="kick">이번 주 한 줄</div><h1 class="head">${T(s.one)}</h1></section>` : ''}
    ${H('이야기 지도', arr(s.threads).filter(t => t && t.title).map(t => `<article class="st" style="margin-bottom:12px"><h4>${esc(t.title)}</h4>${arr(t.path).length ? `<div class="note">${arr(t.path).map(esc).join(' → ')}</div>` : ''}${P(t.text)}</article>`).join(''))}
    ${H('내 눈은 맞았나', (s.eye ? L(arr(s.eye.right).map(x => '맞음 · ' + (x.text || x))) + L(arr(s.eye.wrong).map(x => '틀림 · ' + (x.text || x))) + P(s.eye.why) : ''))}
    ${H('창문', L(s.window))}`;
}
function depth(d) {
  d = d || {};
  const sm = arr(d.street_map).filter(x => x && x.sector);
  return `${H('세 축', L(d.axes_table, x => T(typeof x === 'string' ? x : `${AXN[x.axis] || x.axis || ''} ${x.text || ''}`)))}
    ${H('증권가 지도', sm.length ? `<table class="board num"><thead><tr><th>업종</th><th>상향</th><th>유지</th><th>하향</th></tr></thead><tbody>${sm.map(x => `<tr><td>${esc(x.sector)}</td><td class="up">${fmt(x.up)}</td><td>${fmt(x.hold)}</td><td class="down">${fmt(x.down)}</td></tr>`).join('')}</tbody></table>` : '')}
    ${d.f13 ? H(`분기 특집 · 13F <small>${esc(d.f13.quarter || '')}</small>`, P(d.f13.text) + L(d.f13.flows, x => `${esc(AXN[x.axis] || x.axis || '')} 산 곳 ${fmt(x.buy)} · 판 곳 ${fmt(x.sell)}`)) : ''}
    ${d.balance && d.balance.inside != null ? H('축 안과 밖', `<p class="num">축 안 ${fmt(d.balance.inside * 100, 0)}% · 축 밖 ${fmt((d.balance.outside || 0) * 100, 0)}%</p>`) : ''}`;
}
function verdict(v) {
  v = v || {};
  const ax = arr(v.axes).filter(x => x && x.axis);
  const C = v.contra || {};
  return `${H('내 논리 판정', ax.map(x => { const m = MOVE[x.move] || ['', '']; return `<article class="st" style="margin-bottom:12px"><div class="sh"><b>${esc(AXN[x.axis] || x.axis)}</b>${m[0] ? `<span class="chip ${m[1]}">${m[0]}</span>` : ''}</div>${P(x.dist)}${L(x.evidence)}</article>`; }).join(''))}
    ${has(C.text) ? `<h2 class="sec">반대로 보면</h2><div class="contra"><p data-g>${T(C.text)}</p>${has(C.would_show) ? `<p class="ws"><b>맞으려면 보여야 할 것</b>${T(C.would_show)}</p>` : ''}</div>` : ''}`;
}
function next(n) {
  n = n || {};
  return `${H('다음 주 후보', arr(n.sectors).filter(x => x && x.name).map(x => `<article class="st" style="margin-bottom:12px"><h4>${esc(x.name)}</h4>${P(x.why)}${has(x.frame) ? `<p class="note">틀 · ${T(x.frame)}</p>` : ''}${has(x.break) ? `<p class="note">깨지는 조건 · ${T(x.break)}</p>` : ''}${has(x.leader) ? `<p class="note">주도 · ${esc(x.leader)}</p>` : ''}</article>`).join(''))}
    ${H('바꿀 것', P(n.swap))}${H('볼 것', L(n.watch))}${H('예측', L(n.preds, p => T(p.claim || p.text || '')))}`;
}

let IDX = null, CUR = null;
async function load(key) {
  if (!IDX) return null;
  const list = IDX.issues;
  const it = list.find(x => x.date === key) || list[list.length - 1];
  CUR = CUR && CUR.date === it.date ? CUR : {date: it.date, it, d: await get(`${BASE}${it.date}.json`).catch(() => null)};
  return CUR;
}
async function route() {
  if (!IDX) return;
  pop.classList.remove('on');
  const [v, a] = location.hash.replace(/^#/, '').split('/');
  const view = VIEWS.includes(v) ? v : 'story';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === view));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
  const c = await load(a); if (!c || !c.d) return;
  N = c.d.nums || {};
  $('#edl').textContent = [c.it.issue ? `제${c.it.issue}호` : '', kdate(c.date), c.it.range || ''].filter(Boolean).join(' · ');
  const el = $('#v-' + view);
  el.innerHTML = ({story, depth, verdict, next})[view](c.d[view]);
  gloss(el);
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { const a = location.hash.split('/')[1]; location.hash = b.dataset.v + (a ? '/' + a : ''); scrollTo(0, 0); });
addEventListener('hashchange', route);
$('#arch').onchange = ev => { location.hash = ((location.hash.replace(/^#/, '').split('/')[0]) || 'story') + '/' + ev.target.value; };
get(BASE + 'index.json').then(x => {
  const issues = arr(x && (x.issues || x.list)).filter(i => i && i.date).sort((a, b) => a.date < b.date ? -1 : 1);
  if (!issues.length) return;
  IDX = {issues};
  $('#wtabs').hidden = false;
  if (issues.length > 1) { $('#arch-l').hidden = false; $('#arch').innerHTML = issues.slice().reverse().map(i => `<option value="${esc(i.date)}">${i.issue ? `제${esc(i.issue)}호 · ` : ''}${wd(i.date)}</option>`).join(''); }
  route();
}).catch(() => {});
})();
