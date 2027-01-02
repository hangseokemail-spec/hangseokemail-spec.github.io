/* 회사 화면에 「Daily 소식」 단추 하나. 누르면 Seoks Daily가 그 회사를 다룬 글의 사실, 의견, 볼 날이 뜬다.
   자료는 공동 데이터 풀 core/data/apps/daily.json 한 벌뿐이고 옮겨 적지 않는다. 그래서 거둬들인 글은 저절로 사라진다.
   쓰는 법: 숨긴 단추를 두고 fromDaily('NVDA', 단추, '엔비디아', 단추가 나온 뒤 할 일). 다룬 글이 없으면 숨은 채로 둔다.
   매매 카드의 값이나 판단에는 쓰지 않는다. 사실과 의견은 나눠 적는다. 꼴은 core/data/apps/README.md */
(() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`), arr = v => Array.isArray(v) ? v : [];
  const day = d => { const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(d); return m ? `${+m[2]}월 ${+m[3]}일` : String(d ?? '') }, web = u => /^https?:\/\//i.test(u) ? u : '';
  let got, box; const today = () => new Date(Date.now() + 324e5).toISOString().slice(0, 10);   // /daily/#a1에는 날짜가 없어 오늘 호의 글만 바로 잇는다
  const pull = () => got ||= fetch('/core/data/apps/daily.json', { cache: 'no-cache' }).then(r => r.ok ? r.json() : null).then(d => { const off = new Set(arr(d?.off)); return arr(d?.items).filter(x => x && !off.has(x.id)).map(x => ({ ...x, facts: arr(x.facts).filter(f => f?.t && !off.has(f.id)) })) }).catch(() => { got = null; return [] });
  const of = t => pull().then(L => L.filter(x => arr(x.firms).includes(t)).sort((a, b) => String(b.day).localeCompare(String(a.day))));
  const css = `.fdl{border:0;border-radius:16px;padding:0;width:min(620px,calc(100vw - 24px));max-height:min(720px,calc(100dvh - 32px));color:#1b2733;background:#fff;box-shadow:0 18px 50px #0b1a2b40;font:400 16px/1.6 Pretendard,system-ui,sans-serif;overflow:hidden}
.fdl[open]{display:flex;flex-direction:column}.fdl::backdrop{background:#0b1a2b66}
.fdl header{display:flex;align-items:center;gap:12px;padding:14px 12px 12px 20px;border-bottom:1px solid #e3e8ee}.fdl h2{margin:0;flex:1;font-size:19px;line-height:1.35}
.fdl header button{min-width:56px;min-height:44px;border:0;border-radius:10px;background:#eef2f6;color:inherit;padding:0 12px;text-align:center;font-family:inherit;font-size:15px;font-weight:600;cursor:pointer}
.fdl div{overflow:auto;padding:4px 20px 16px}.fdl article{padding:16px 0}.fdl article+article{border-top:1px solid #e3e8ee}
.fdl h3 a{color:inherit;text-decoration:underline;text-decoration-thickness:1px;text-underline-offset:5px}.fdl h3{margin:2px 0 10px;font-size:18px;line-height:1.4;text-wrap:balance}.fdl small{color:#5b6875;font-size:14px}
.fdl dl{display:grid;grid-template-columns:78px 1fr;gap:8px 12px;margin:0}.fdl dt{grid-column:1;margin:0;padding:0;border:0;color:#5b6875;font-weight:600;font-size:15px}.fdl dd{grid-column:2;margin:0;padding:0;border:0;word-break:keep-all}.fdl dl>tf-j{display:none}.fdl dd p{margin:0 0 6px}.fdl dd p{word-break:keep-all}.fdl[data-textfit] :is(p,dd,h2,h3){text-align:left}.fdl dd b{font-weight:700}.fdl dd a{color:#24539b;font-size:14px;margin-left:6px}
.fdl footer{padding:0 20px 14px}.fdl footer a{display:flex;align-items:center;justify-content:center;min-height:44px;border-radius:10px;background:#1b2733;color:#fff;text-decoration:none;font-weight:600}`;
  const src = f => { const u = arr(f.src).map(s => web(s?.u)).find(Boolean); return u ? `<a href="${esc(u)}" target="_blank" rel="noopener">출처</a>` : '' };
  const one = (x, t) => {
    if (x.day !== today()) x = { ...x, at: '' };
    const mine = f => f.firms == null || Array.isArray(f.firms) && (!f.firms.length || f.firms.includes(t)), F = x.facts.filter(mine), N = arr(x.next).filter(n => n?.t && arr(n.firms).includes(t));
    const row = (k, v) => v ? `<dt>${k}</dt><dd>${v}</dd>` : '';
    return `<article><small>${esc(day(x.day))} ${esc(x.kind || '기사')}</small><h3>${/^[ar][1-9]$/.test(x.at) ? `<a href="/daily/#${x.at}">${esc(x.h)}</a>` : esc(x.h)}</h3><dl>${row('사실', F.map(f => `<p>${esc(f.t)}${f.when ? ` <small>${esc(f.when)}</small>` : ''}${src(f)}</p>`).join(''))}${row('Daily 의견', x.view ? esc(x.view) : '')}${row('볼 날', N.map(n => `<p><b>${esc(day(n.d))}</b> ${esc(n.t)}</p>`).join(''))}</dl></article>`;
  };
  function open(t, name, L) {
    if (!box) {
      document.head.insertAdjacentHTML('beforeend', `<style>${css}</style>`);
      box = document.createElement('dialog'); box.className = 'fdl'; box.setAttribute('aria-labelledby', 'fdl-h'); document.body.append(box);
      box.addEventListener('click', e => { if (e.target === box || e.target.closest('[data-x]')) box.close() });
    }
    const to = L.length === 1 && L[0].day === today() && /^[ar][1-9]$/.test(L[0].at) ? L[0].at : '';
    box.innerHTML = `<header><h2 id="fdl-h">Seoks Daily가 본 ${esc(name || t)}</h2><button type="button" data-x>닫기</button></header><div tabindex="0">${L.map(x => one(x, t)).join('')}</div><footer><a href="/daily/${to ? '#' + to : ''}">${to ? '이 글 읽기' : 'Seoks Daily 열기'}</a></footer>`;
    innerWidth <= 640 ? box.dataset.textfit = 'off' : delete box.dataset.textfit;   // 좁은 칸에서 양쪽 정렬을 하면 글자 사이가 벌어진다(TOP100 휴대폰)
    box.showModal(); box.querySelector('div').scrollTop = 0;
  }
  window.fromDaily = (t, el, name, then) => { if (!el || !t) return; el.hidden = true; el._daily = t; of(t).then(L => { if (!L.length || !el.isConnected || el._daily !== t) return;   // 그사이 다른 회사로 바뀌었으면 버린다
    el.textContent = `Daily 소식 ${L.length}`; el.hidden = false; el.onclick = () => open(t, name, L); then?.() }) };
})();
