/* 「다른 앱은 이렇게 봅니다」 — 회사 한 곳을 다른 금융 앱이 어떻게 보는지 나란히 보여 준다. 규칙 core/share/README.md
   쓰는 법: <script src="/core/share/others.js"></script> 뒤에 Others.show(칸, '앱 이름(givers.py의 열쇠)', '티커')
   이 앱의 답은 바꾸지 않는다. 읽을 것이 없으면 칸을 비워 두고 false를 돌려준다. */
window.Others = (() => {
  const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
  const LANE = [['down', '나쁘게 봅니다'], ['mid', '기다리자고 합니다'], ['up', '좋게 봅니다']];
  const URL = {fund: t => `/fund/#${t}`, chart: t => `/chart/#${t}`, ta: t => `/ta/#${t}`, pb: t => `/pb/#${t}`, radar: t => `/radar/v3/c/${t}.html`, brief: () => '/brief/', etf: () => '/etf/', guru: () => '/guru13f/', top100: () => '/top100/'};
  const day = s => { const [, m, d] = s.split('-'); return `${+m}월 ${+d}일` };
  const stale = a => a.until && Date.now() >= Date.parse(a.until);     // 그 자료 뒤로 장이 한 번 더 끝났다
  let board;
  const load = () => board ||= fetch('/core/share/board.json', {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(r.status); return r.json() }).catch(e => { board = null; throw e });
  const css = `.oth{flex:1;display:grid}.ot{display:grid;gap:22px;grid-template-rows:auto 1fr;min-height:100%;padding:6px 0 14px}.ot h2{margin:0;font-size:32px;font-weight:800;letter-spacing:-.02em}.ot p{margin:0}.ot .no{color:var(--soft,#667)}
.ot .ln{display:grid;grid-template-rows:auto;grid-auto-rows:minmax(96px,1fr)}.ot .hd,.ot a.c{display:grid;grid-template-columns:1.35fr repeat(3,minmax(0,1fr));gap:8px;text-decoration:none;color:inherit}.ot .hd b{font-size:16px;font-weight:700;text-align:center;padding:0 0 10px;border-bottom:5px solid var(--lc)}
.ot .down{--lc:#ff5c4d}.ot .mid{--lc:#ffd02b}.ot .up{--lc:#1fcf7c}
.ot a.c{padding:8px 0;border-bottom:1px solid var(--line,#ddd)}.ot .w{display:grid;align-content:center;gap:5px;padding-right:12px}.ot .w b{font-size:20px;font-weight:700}.ot .w span,.ot .w small{font-size:15px;color:var(--soft,#556)}
.ot i{border-radius:12px;background:var(--line,#ddd);opacity:.28}.ot em{display:grid;place-content:center;text-align:center;font-style:normal;font-size:25px;font-weight:800;letter-spacing:-.02em;line-height:1.25;padding:10px;border-radius:12px;color:#111;background:var(--lc);word-break:keep-all}
.ot .f{display:grid;margin:0;padding:0;list-style:none}.ot .f a{display:grid;grid-template-columns:9em minmax(0,1fr);gap:16px;padding:11px 0;text-decoration:none;color:inherit;font-size:17px}.ot .f b{font-weight:700}
@media(max-width:700px){.ot{gap:16px;align-content:start;grid-template-rows:none}.ot h2{font-size:22px}.ot .ln{grid-auto-rows:auto}.ot .hd,.ot i{display:none}.ot a.c{grid-template-columns:minmax(0,1fr) 7.2em;padding:10px 0}.ot .w b{font-size:17px}.ot .w span,.ot .w small{font-size:14px}.ot em{font-size:17px;min-height:58px}.ot .f a{grid-template-columns:6.4em minmax(0,1fr);gap:10px;padding:9px 0}}`;
  const uses = (apps, a, out = new Set()) => { for (const x of apps[a]?.uses || []) if (!out.has(x)) { out.add(x); uses(apps, x, out) } return out };
  const show = async (el, me, t) => {
    let B; try { B = await load() } catch { el.textContent = ''; return false }
    const A = B.apps, ns = B.notes.filter(n => n.on === t && n.app !== me && A[n.app].state === '정상'), op = ns.filter(n => n.d), facts = ns.filter(n => !n.d), mine = uses(A, me);
    if (!ns.length) { el.textContent = ''; return false }
    if (!document.getElementById('others-css')) document.head.insertAdjacentHTML('beforeend', `<style id="others-css">${css}</style>`);
    const own = op.filter(n => A[n.app].root !== '합친 답'), dirs = new Set(own.map(n => n.d)), price = own.filter(n => A[n.app].root === '주가');
    const head = !own.length ? '의견을 낸 다른 앱은 없습니다' : own.length === 1 ? `${A[own[0].app].name}은 ${LANE.find(l => l[0] === own[0].d)[1]}` : dirs.size === 1 ? `다른 앱 ${own.length}곳이 모두 ${LANE.find(l => l[0] === own[0].d)[1]}` : dirs.has('up') && dirs.has('down') ? '앱마다 정반대로 봅니다' : '앱마다 조금 다르게 봅니다';
    const row = n => `<a class="c" href="${esc(URL[n.app]?.(t) || '#')}"><div class="w"><b>${esc(A[n.app].name)}</b><span>${esc(n.why || A[n.app].way + '.')}</span>${mine.has(n.app) ? '<small>이 앱의 답에 이미 들어 있습니다.</small>' : ''}${stale(A[n.app]) ? `<small>${day(A[n.app].asof)} 종가 기준(새 종가 반영 전)</small>` : ''}${n.was ? `<small>${day(n.since)}에 "${esc(n.was)}"에서 바뀜</small>` : ''}</div>${LANE.map(([d]) => d === n.d ? `<em class="${d}">${esc(n.k)}</em>` : '<i></i>').join('')}</a>`;
    el.innerHTML = `<div class="ot"><h2>${head}</h2>${op.length ? `<div class="ln"><div class="hd"><span></span>${LANE.map(([d, l]) => `<b class="${d}">${l}</b>`).join('')}</div>${op.map(row).join('')}</div>` : ''}${price.length > 1 ? `<p class="no">${price.map(n => A[n.app].name).join('과 ')}은 둘 다 주가를 봅니다. ${price[0].d === price[1].d ? '답이 같아도 근거는 하나입니다.' : '재는 방법이 달라 답도 다릅니다.'}</p>` : ''}${facts.length ? `<ul class="f">${facts.map(n => `<li><a href="${esc(URL[n.app]?.(t) || '#')}"><b>${esc(A[n.app].name)}</b><span>${esc(n.say)}</span></a></li>`).join('')}</ul>` : ''}</div>`;
    return true;
  };
  return {show, load};
})();
