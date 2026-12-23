/* 석코노미 — 일 07:00 주간지(판 키는 그 주 토요일). 규칙 core/seokonomy/SPEC.md 7절. 브리프의 lib.js·brief.css를 같이 쓴다.
   읽는 곳: ../core/seokonomy/issues/index.json {issues:[{issue,date,headline,summary,reading,range,v}]} → ../core/seokonomy/issues/<토>.json
   v3 원고(tabs[{id,name,title,dek,lead,blocks,refs}])만 그린다 — 그리기는 v3.js(SKV3). v3이 아닌 호는 '옛 판은 더 보여 주지 않는다' 한 줄.
   숫자 성적표는 서버 표 ../core/seokonomy/week/<토>-tables.json을 화면이 직접 읽는다(코드 칸). 옛 주소 꼬리 #port·#calls → #core, #reports → #cross. 공부 탭(#study, 12/17)이 없는 호에서 #study는 길목으로. */
const ISS = '../core/seokonomy/issues/';
const WK = '../core/seokonomy/week/';
let IDX = null; const CACHE = {}, TBL = {};
let SIG = '';
const OLD = '<p class="empty">이전 판은 더 이상 보여 주지 않습니다.</p>';
function setTabs(x) {
  const tabs = x && Number(x.v) >= 3 ? (x.tabs || []).map(t => [t.id, t.name]) : [];
  const sig = tabs.map(t => t[0]).join(',') || '-';
  if (SIG === sig) return;
  SIG = sig;
  $('nav.tabs').innerHTML = tabs.map(([k, n]) => `<button class="tab" role="tab" data-v="${k}" aria-selected="false">${esc(n)}</button>`).join('');
  $('main').innerHTML = (tabs.length ? tabs : [['week']]).map(([k]) => `<section class="view" id="v-${k}" role="tabpanel"></section>`).join('');
  bindTabs();
}
function viewOf(v0, x) {
  const ids = (x && x.tabs || []).map(t => t.id);
  v0 = {port: 'core', calls: ids.includes('calls') ? 'calls' : 'core', reports: 'cross', story: 'week', verdict: 'core', study: ids.includes('study') ? 'study' : 'next'}[v0] || v0;
  return ids.includes(v0) ? v0 : (ids[0] || 'week');
}
let SEQ = 0;
async function show(v0, date) {
  const my = ++SEQ;
  if (!IDX) IDX = await get(ISS + 'index.json').catch(() => ({issues: []}));
  const list = (IDX.issues || []).slice().sort((a, b) => a.date < b.date ? 1 : -1);
  const iss = date ? list.find(i => i.date === date) : list[0];
  $('#arch').innerHTML = list.length ? list.map(i => `<option value="${esc(i.date)}" ${iss && i.date === iss.date ? 'selected' : ''}>제${esc(i.issue)}호 · ${sdate(i.date)}</option>`).join('') : '<option>첫 호를 기다리는 중</option>';
  let x = null;
  if (iss) {
    $('#isno').textContent = ` 제${iss.issue}호`;
    x = CACHE[iss.date];
    if (!x) x = CACHE[iss.date] = await get(ISS + iss.date + '.json').catch(() => null);
    if (x && !(iss.date in TBL)) TBL[iss.date] = await get(WK + iss.date + '-tables.json').catch(() => null);
    if (x) x._t = TBL[iss.date] || null;
    if (x && x.gloss && typeof addGloss === 'function') addGloss(x.gloss);   // 그 호 용어 풀이(밑줄 클릭)를 공용 목록에 더함
  }
  if (my !== SEQ) return;   // 그사이 다른 탭·호를 눌렀으면 이 그리기는 버림
  const v3 = x && Number(x.v) >= 3 && window.SKV3;
  setTabs(v3 ? x : null);
  document.body.classList.toggle('v3', !!v3);
  const view = v3 ? viewOf(v0, x) : 'week';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === view));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
  const el = $('#v-' + view);
  if (!iss) { el.innerHTML = '<p class="empty">아직 나온 호가 없습니다.</p>'; return; }
  if (!x) { el.innerHTML = '<p class="empty">이 호를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>'; return; }
  if (!v3) { el.innerHTML = OLD; return; }
  el.innerHTML = SKV3.render(view, x, x._t);
  gloss(el);
  document.body.classList.toggle('wide', SKV3.MQ.matches);
  SKV3.fitWide(el); SKV3.fitTitle(el);
  setTimeout(() => { SKV3.fitTitle(el); SKV3.fitWide(el); }, 500);
  setTimeout(() => { SKV3.fitTitle(el); SKV3.fitWide(el); }, 1500);
}
function curDate() { const a = location.hash.replace(/^#/, '').split('/')[1]; return /^\d{4}-\d{2}-\d{2}$/.test(a || '') ? a : ''; }
function route() {
  pop.classList.remove('on');
  const v0 = location.hash.replace(/^#/, '').split('/')[0];
  show(v0, curDate() || undefined);
}
function bindTabs() {
  document.querySelectorAll('.tab').forEach(b => b.onclick = () => { const d = curDate(); location.hash = b.dataset.v + (d ? '/' + d : ''); scrollTo(0, 0); });
}
bindTabs();
$('#arch').onchange = ev => { const v = location.hash.replace(/^#/, '').split('/')[0] || 'week'; location.hash = v + '/' + ev.target.value; };
addEventListener('hashchange', route);
if (window.SKV3 && SKV3.MQ.addEventListener) SKV3.MQ.addEventListener('change', route);   // 가로 한 판 ↔ 세로 한 단 바뀌면 다시 그림
route();
