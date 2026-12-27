/* 석스 브리프 — 칸 안 스크롤 없애기(2026-12-22 19:17 석스님 "아이패드 12.9 가로형에 딱 맞게 · 스크롤 없애고 길어질 것 같으면 팝업")
   Desk·Chart처럼 날마다 글 길이가 달라지는 칸: 넘치는 날에만 '모두 보기' 단추가 생기고, 누르면 그 칸이 통째로 큰 창으로 옮겨 갔다가 닫으면 제자리로 돌아온다.
   칸을 베끼지 않고 옮기므로 안에 걸린 단추·풀이말이 그대로 듣는다. 1100px보다 좁은 화면(세로 흐름)은 건드리지 않는다. */
(() => {
const SPOTS = [['.dk-reads', '오늘 숫자 읽기 모두 보기'], ['.dk1-r', '섹터와 심리 지표 모두 보기']];
let open = null;
const bare = box => box.querySelectorAll('.und').forEach(x => x.classList.remove('und'));   // 접힌 동안 단추 밑에 깔린 항목은 감춘다
function shut() { if (!open) return; const {box, hold, ov, btn, d} = open; open = null; if (d) d.open = false; if (hold.isConnected) hold.replaceWith(box); ov.remove(); document.documentElement.classList.remove('hx-lock'); if (btn.isConnected) btn.focus({preventScroll: true}); scan(); }
function show(box, name, btn) {
  shut(); const root = box.closest('.view'), hold = document.createElement('div'), ov = document.createElement('div'), st = getComputedStyle(box);
  hold.className = 'fold-hold'; hold.style.cssText = `flex:${st.flex};height:${box.offsetHeight}px`; ov.className = 'fold-ov';
  ov.innerHTML = `<div class="bx" role="dialog" aria-modal="true" aria-label="${name}" tabindex="-1"><button type="button" class="x">닫기</button></div>`;
  box.replaceWith(hold); ov.firstChild.append(box); box.classList.remove('folded'); bare(box); root.append(ov); open = {box, hold, ov, btn};
  document.documentElement.classList.add('hx-lock'); ov.firstChild.focus({preventScroll: true});
  ov.querySelector('.x').onclick = shut; ov.onclick = e => { if (e.target === ov) shut(); };
  ov.onkeydown = e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); shut(); } };
}
// 접힌 칸은 온전한 줄까지만 보인다 — 단추가 덮는 높이를 글줄 사이에 맞춰, 글이 반만 보이는 줄이 없게 한다
function cover(box, b) {
  const R = box.getBoundingClientRect(), top = box.matches('.dk-reads'), foot = top ? 6 : 40, lim = R.bottom - foot, w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT), r = document.createRange(), L = [];
  while (w.nextNode()) { const n = w.currentNode; const dt = n.parentElement.closest('details:not([open])'); if (!n.data.trim() || b.contains(n) || dt && !n.parentElement.closest('summary')) continue; r.selectNodeContents(n); for (const q of r.getClientRects()) if (q.height && q.top < R.bottom) L.push([q.top - 1, q.bottom + 1]);
    const it = !top && n.parentElement.closest('li,p,tr'), I = it && box.contains(it) && it.getBoundingClientRect(); if (I && I.height < 64 && I.top < R.bottom) L.push([I.top, I.bottom]); }   // 짧은 항목은 통째로 보이거나 통째로 접힌다
  let y = lim, go = true; while (go) { go = false; for (const [a, z] of L) if (a < y - .5 && z > y + .5) { y = a; go = true; } }
  const h = Math.max(foot, Math.round(R.bottom - y)) + 'px'; if (top) box.style.setProperty('--cut', h); else b.style.height = h;   // 숫자 읽기 칸은 단추가 제목 줄 오른쪽에 있어 글이 한두 줄 더 보인다
  box.querySelectorAll('*').forEach(x => { if (x !== b) x.classList.toggle('und', x.getBoundingClientRect().top >= y - 1.5); });
}
window.BRIEF_FOLD = show;   // Chart의 특이 사항처럼 제 단추를 따로 둔 칸도 같은 큰 창을 쓴다
function scan() {
  SPOTS.forEach(([sel, name]) => document.querySelectorAll(`.view.on ${sel}`).forEach(box => {
    if (box.closest('.fold-ov')) return; RO.observe(box);
    const over = innerWidth >= 1100 && box.clientHeight > 0 && box.scrollHeight > box.clientHeight + 2; let b = box.querySelector(':scope>.fold-b');
    if (over && !b) { b = document.createElement('button'); b.type = 'button'; b.className = 'fold-b'; b.textContent = '모두 보기'; b.setAttribute('aria-label', name); b.onclick = () => show(box, name, b); box.append(b); }
    if (!over && b) { b.remove(); bare(box); }
    if (box.classList.contains('folded') !== over) box.classList.toggle('folded', over); if (over) cover(box, b); }));
}
let t; const later = () => { clearTimeout(t); t = setTimeout(scan, 120); };
const RO = new ResizeObserver(later);
new MutationObserver(later).observe(document.querySelector('main') || document.body, {childList: true, subtree: true});
addEventListener('hashchange', () => { shut(); const o = document.querySelector('.nf-ov:not([hidden])'); if (o) { o.hidden = true; document.documentElement.classList.remove('hx-lock'); } });   // 뒤로 가기로 떠나도 화면 잠금이 남지 않게
// 창이 떠 있는 동안 Tab은 그 창 안에서만 돈다(브리프의 모든 겹창)
addEventListener('keydown', e => { if (e.key !== 'Tab') return; const seen = x => x.getClientRects().length > 0, d = [...document.querySelectorAll('.view.on [role=dialog][aria-modal=true]')].filter(seen).pop(); if (!d) return;
  const f = [...d.querySelectorAll('a[href],button:not([disabled]),select,input,summary,[tabindex="0"]')].filter(seen); if (!f.length) { e.preventDefault(); return; }
  const i = f.indexOf(document.activeElement), out = i < 0 && !(d.contains(document.activeElement) && !e.shiftKey); if (out || (e.shiftKey ? i <= 0 : i === f.length - 1)) { e.preventDefault(); f[e.shiftKey ? f.length - 1 : 0].focus(); } });
 addEventListener('resize', later); document.addEventListener('toggle', e => { later(); const d = e.target; if (d.open && !open) setTimeout(() => { if (d.closest('.dk1-r')) scan(); const box = d.closest('.dk1-r.folded'), b = box && box.querySelector(':scope>.fold-b'); if (b && !open) { b.click(); if (open) open.d = d; } }, 200); }, true); document.addEventListener('click', later); later();   // 칸 안의 글을 폈는데 자리가 모자라면 큰 창으로 보이고, 닫으면 접는다
})();
