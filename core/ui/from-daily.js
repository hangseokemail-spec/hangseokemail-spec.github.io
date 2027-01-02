/* 회사 화면에 「Daily 소식 / 다른 앱 소식」 단추 하나. 누르면 다른 앱이 그 회사를 다룬 사실, 의견, 볼 날이 뜬다.
   자료는 공동 데이터 풀 core/data/apps/{daily,radar,top100,tech}.json뿐이고 옮겨 적지 않는다. 그래서 거둬들인 것은 저절로 사라진다.
   쓰는 법: 숨긴 단추를 두고 fromDaily('NVDA', 단추, '엔비디아', 단추가 나온 뒤 할 일, 자기 앱 이름). 이름이 없으면(아직 새로 굽지 않은 쪽) 자기 것이 섞이지 않게 daily만 읽는다. 다룬 것이 없으면 숨은 채로 둔다.
   로그인한 기기에서는 소재함에서 그 회사로 온 것(모은 소재)이 같은 창 아래에 더 붙는다. 비공개라 잠금 서버에서만 읽고, 다른 기기에서는 아무것도 달라지지 않는다(만드는 코드 core/daily/soje_apps.py).
   매매 카드의 값이나 판단에는 쓰지 않는다. 사실과 의견은 나눠 적는다. 꼴은 core/data/apps/README.md */
(() => {
  const APPS = ['daily', 'radar', 'top100', 'tech'], esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), arr = v => Array.isArray(v) ? v : [];
  const day = d => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(d); return m ? `${+m[2]}월 ${+m[3]}일` : String(d ?? '') }, web = u => /^https?:\/\//i.test(u) ? u : '', loc = u => web(u) || (typeof u === 'string' && /^\/(?!\/)/.test(u) ? u : '');
  const got = {}; let box; const today = () => new Date(Date.now() + 324e5).toISOString().slice(0, 10);   // /daily/#a1에는 날짜가 없어 오늘 호의 글만 바로 잇는다
  const pull = a => got[a] ||= Promise.resolve().then(() => fetch(`/core/data/apps/${a}.json`, { cache: 'no-cache', signal: AbortSignal.timeout(8000) })).then(r => { if (!r.ok) throw 0; return r.json() }).then(d => {
    if (!d || typeof d !== 'object' || Array.isArray(d)) throw 0;
    const off = new Set(arr(d.off).filter(Boolean)), app = d.app || a, an = d.name || app, au = d.url || '';
    return arr(d.items).filter(x => x && !off.has(x.id)).map(x => ({ ...x, _app: app, _name: an, _url: au, facts: arr(x.facts).filter(f => f?.t && !off.has(f.id) && (f.num == null || f.num.kind === '실제')) }));
  }).catch(() => { delete got[a]; return [] });
  const of = (t, self) => Promise.all((self ? APPS.filter(a => a !== self) : ['daily']).map(pull)).then(S => S.flat().filter(x => arr(x.firms).includes(t)).sort((a, b) => String(b.day ?? '').localeCompare(String(a.day ?? '')))).then(L => { const first = L.filter((x, i) => L.findIndex(y => y._app === x._app) === i); return [...first, ...L.filter(x => !first.includes(x))] });   // 앱마다 가장 새것 하나씩 먼저, 그다음 나머지
  let door;   // 이 기기가 로그인했나. 한 화면에서 한 번만 묻는다
  const ask = u => fetch(u, { cache: 'no-store', credentials: 'same-origin', signal: AbortSignal.timeout(8000) }).then(r => r.ok ? r.json() : null).catch(() => null);
  const soje = (t, self) => ['radar', 'top100', 'tech'].includes(self) ? (door ||= ask('/api/radar/me').then(j => { if (!j) door = null; return !!j?.unlocked })).then(y => y ? grab(t, self) : []) : Promise.resolve([]), grab = (t, self) => ask(`/api/radar/soje?app=${self}&t=${encodeURIComponent(t)}`).then(j => arr(j?.items).filter(x => x?.t));
  const css = `.fdl{margin:auto;border:0;border-radius:16px;padding:0;width:min(620px,calc(100vw - 24px));max-height:min(720px,calc(100dvh - 32px));color:#1b2733;background:#fff;box-shadow:0 18px 50px #0b1a2b40;font:400 16px/1.6 Pretendard,system-ui,sans-serif;overflow:hidden}
.fdl[open]{display:flex;flex-direction:column}.fdl::backdrop{background:#0b1a2b66}
.fdl header{display:flex;align-items:center;gap:12px;padding:14px 12px 12px 20px;border-bottom:1px solid #e3e8ee}.fdl h2{margin:0;flex:1;font-size:19px;line-height:1.35}
.fdl header button{min-width:56px;min-height:44px;border:0;border-radius:10px;background:#eef2f6;color:inherit;padding:0 12px;text-align:center;font-family:inherit;font-size:15px;font-weight:600;cursor:pointer}
.fdl div{overflow:auto;padding:4px 20px 16px}.fdl article{padding:16px 0}.fdl article+article{border-top:1px solid #e3e8ee}
.fdl h3 a{color:inherit;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:5px}.fdl h3{word-break:keep-all;margin:2px 0 10px;font-size:18px;line-height:1.4;text-wrap:balance}.fdl small{color:#5b6875;font-size:14px}
.fdl dl{display:grid;grid-template-columns:78px 1fr;gap:8px 12px;margin:0}.fdl dt{grid-column:1;margin:0;padding:0;border:0;color:#5b6875;font-weight:600;font-size:15px}.fdl dd{grid-column:2;margin:0;padding:0;border:0;word-break:keep-all}.fdl dl>tf-j{display:none}.fdl[data-textfit] :is(p,dd,h2,h3){text-align:left}.fdl dd p{margin:0 0 6px}.fdl dd b{font-weight:700}.fdl dd a{color:#24539b;font-size:14px;margin-left:6px}
.fdl .go{display:inline-flex;align-items:center;min-height:44px;color:#24539b;font-size:15px;font-weight:600}
@media(max-width:600px){.fdl dl{grid-template-columns:1fr;gap:2px}.fdl dd{grid-column:1}.fdl dd+dt{margin-top:8px}}`;
  const su = f => arr(f.src).map(s => web(s?.u)).find(Boolean), lnk = (u, s) => u ? `<a href="${esc(u)}"${web(u) ? ' target="_blank" rel="noopener"' : ''}>${s}</a>` : s;
  const src = f => { const u = su(f); return u ? lnk(u, '출처') : '' }, factsOf = (x, t) => x.facts.filter(f => f.firms == null || Array.isArray(f.firms) && (!f.firms.length || f.firms.includes(t)));
  const one = (x, t, onlyD) => {
    const isD = x._app === 'daily', at = isD && x.day === today() && /^[ar][1-9]$/.test(x.at) ? x.at : '';
    const F = factsOf(x, t), N = arr(x.next).filter(n => n?.t && arr(n.firms).includes(t)), row = (k, v) => v ? `<dt>${esc(k)}</dt><dd>${v}</dd>` : '';
    const href = isD ? (at ? `/daily/#${at}` : '') : (F.map(su).find(Boolean) || loc(x._url));
    const meta = `${onlyD ? '' : `${esc(x._name)} · `}${esc(day(x.day))}${x.kind || isD ? ` ${esc(x.kind || '기사')}` : ''}`;
    return `<article><small>${meta}</small><h3>${lnk(href, esc(x.h))}</h3><dl>${row('사실', F.map(f => `<p>${esc(f.t)}${f.when ? ` <small>${esc(f.when)}</small>` : ''}${src(f)}</p>`).join(''))}${row(isD ? 'Daily 의견' : `${x._name} 의견`, x.view ? esc(x.view) : '')}${row('볼 날', N.map(n => `<p><b>${esc(day(n.d))}</b> ${esc(n.t)}</p>`).join(''))}</dl>${isD && !at ? '<a class="go" href="/daily/">Seoks Daily 열기</a>' : ''}</article>`;
  };
  const pile = S => S.length ? `<article><small>소재함</small><h3>모은 소재 ${S.length}</h3><dl>${S.map(x => `<dt>${esc(x.k)}</dt><dd>${esc(x.t)}${from(x.u)}<br><small>${esc(day(x.day))} ${esc(x.h)}</small>${arr(x.next).filter(n => n?.t && n.d >= today()).map(n => `<br><small><b>${esc(day(n.d))}</b> ${esc(n.t)}</small>`).join('')}</dd>`).join('')}</dl></article>` : '', from = u => web(u) ? lnk(web(u), '출처') : '';
  function open(t, name, L, onlyD, S) {
    if (!box) {
      document.head.insertAdjacentHTML('beforeend', `<style>${css}</style>`);
      box = document.createElement('dialog'); box.className = 'fdl'; box.setAttribute('aria-labelledby', 'fdl-h'); document.body.append(box);
      box.addEventListener('close', () => { box.innerHTML = '' });   // 비공개 글을 닫은 창에 남겨 두지 않는다
      box.addEventListener('click', e => { if (e.target === box || e.target.closest('[data-x]')) box.close() });
    }
    const apps = new Set(L.map(x => x._app)), oneApp = apps.size === 1;
    const ttl = !L.length ? `소재함에서 본 ${esc(name || t)}` : onlyD ? `Seoks Daily가 본 ${esc(name || t)}` : oneApp && !S.length ? `${esc(L[0]._name)}에서 본 ${esc(name || t)}` : `다른 앱이 본 ${esc(name || t)}`;
    box.innerHTML = `<header><h2 id="fdl-h">${ttl}</h2><button type="button" data-x>닫기</button></header><div tabindex="0">${L.map(x => one(x, t, onlyD)).join('')}${pile(S)}</div>`;
    innerWidth <= 640 ? box.dataset.textfit = 'off' : delete box.dataset.textfit;   // 좁은 칸에서 양쪽 정렬을 하면 글자 사이가 벌어진다(TOP100 휴대폰)
    box.showModal(); box.querySelector('div').scrollTop = 0;
  }
  window.fromDaily = (t, el, name, then, self) => { if (!el || !t) return; el.hidden = true; const id = el._daily = {}, all = of(t, self), here = () => el.isConnected && el._daily === id;   // 그사이 다른 회사로 바뀌었으면 버린다
    const fresh = (L, S) => { const u = new Set(L.flatMap(x => factsOf(x, t)).flatMap(f => arr(f.src).map(s => s?.u))); return S.filter(x => !x.u || !u.has(x.u)) };   // 위에 이미 나온 글의 소재는 두 번 보이지 않는다
    const show = (L, n) => { if (!here()) return; el.hidden = !(L.length + n);
      el.textContent = L.length ? `${!n && L.every(x => x._app === 'daily') ? 'Daily' : '다른 앱'} 소식 ${L.length + n}` : `모은 소재 ${n}`;
      el.onclick = async () => { const S = n ? fresh(L, await grab(t, self)) : []; if (!here()) return; if (S.length !== n) show(L, S.length);   // 비공개라 쥐고 있지 않고 누를 때마다 다시 받는다. 로그인이 풀렸으면 공개 소식만 남는다
        if (L.length + S.length) open(t, name, L, !S.length && L.every(x => x._app === 'daily'), S) }; then?.() };
    all.then(L => { if (L.length) show(L, 0) });
    Promise.all([all, soje(t, self)]).then(([L, S]) => { const n = fresh(L, S).length; if (n) show(L, n) }) };
})();
