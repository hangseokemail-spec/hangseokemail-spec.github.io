/* 잡지 첫 쪽의 차례 아래에 「가판대」와 「지난 호」를 단다. 잡지 파일에는 넣지 않는다(다른 곳에서도 읽는 파일이라). */
(() => {
  const L = window.LAB, toc = document.querySelector('.toc'); if (!L || !toc) return;
  const day = (d) => `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일`, el = (t, o = {}) => Object.assign(document.createElement(t), o);
  document.head.append(el('style', { textContent: `
.labgo{display:flex;gap:12px;border-top:1.5px solid var(--ink);padding-top:16px}
.labgo a,.labgo .pastb{display:inline-flex!important;align-items:center;width:auto!important;min-height:48px;padding:0 18px!important;border:1.5px solid var(--ink)!important;font:700 17px/1 var(--bh)!important;color:var(--ink);text-decoration:none;background:#fff;cursor:pointer}
.labd,.labd *{box-sizing:border-box}
.labd{margin:auto;width:min(560px,calc(100vw - 32px));max-height:82vh;max-height:82dvh;overflow:auto;border:1.5px solid #14161c;border-radius:0;padding:24px;background:#fff;color:#14161c;font-family:"IBM Plex Sans KR",sans-serif;word-break:keep-all}
.labd::backdrop{background:rgb(20 22 28/.45)}
.labd h2{margin:0;font-size:24px}.labd header{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}
.labd header button{min-width:48px;min-height:48px;border:0;background:none;font:inherit;font-size:28px;line-height:1;cursor:pointer;color:inherit}
.labd a{display:block;padding:16px 0;border-top:1.5px solid #14161c;color:inherit;text-decoration:none;font-size:17px;line-height:1.5}
.labd b{display:block;font-size:15px}.labd a[aria-current] b::after{content:" · 지금 보는 호";color:#565d6b}
.labgo :focus-visible,.labd :focus-visible{outline:3px solid #2457D6;outline-offset:2px}` }));
  const row = el('div', { className: 'labgo' }); row.append(el('a', { href: '/', textContent: '‹ 가판대' })); toc.append(row);
  if (L.issues.length < 2) return;
  const box = el('dialog', { className: 'labd' }), head = el('header'), x = el('button', { type: 'button', textContent: '×', ariaLabel: '닫기' }), b = el('button', { type: 'button', className: 'pastb', textContent: '지난 호' });
  head.append(el('h2', { textContent: '지난 호' }), x); box.append(head);
  for (const i of L.issues) { const a = el('a', { href: '/lab/?no=' + i.no }); a.append(el('b', { textContent: `${i.label}, ${day(i.date)}` }), i.h.join(' / ')); if (i.no === L.no) a.setAttribute('aria-current', 'true'); box.append(a); }
  document.body.append(box); row.append(b);
  b.onclick = () => box.showModal(); x.onclick = () => box.close(); box.onclick = (e) => { if (e.target === box) box.close(); };
})();
