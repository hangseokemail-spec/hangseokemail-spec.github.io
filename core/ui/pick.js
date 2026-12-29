/* 누르면 그것만 진하게(12/29 석스님 "순이익 클릭하면 그 색만 진하게 보이고 이런거 해줘")
   쓰는 법: 그림과 이름표를 함께 감싼 곳에 data-pick, 그림 조각과 이름표에 같은 data-k="이름".
   글이 있는 이름표는 .55까지만 흐려져 읽을 수 있다(12/29 디자인팀).
   그림이든 이름표든 누르면 같은 이름만 남고 나머지는 옅어진다. 다시 누르면 처음으로. 이름표(data-kb)는 키보드로도 고른다. */
(() => {
if (window.PICK) return;
const st = document.createElement('style');
st.textContent = '[data-pick] [data-k]{cursor:pointer;transition:opacity .15s;-webkit-tap-highlight-color:transparent}[data-pick].pk-on [data-k]:not(.pk-me){opacity:.22}[data-pick].pk-on [data-kb]:not(.pk-me){opacity:.55}[data-k][data-kb]{border-radius:6px}[data-k][data-kb]:focus-visible{outline:2px solid currentColor;outline-offset:2px}[data-pick].pk-on [data-kb].pk-me{font-weight:800}@media(prefers-reduced-motion:reduce){[data-pick] [data-k]{transition:none}}';
document.head.append(st);
const set = (g, k) => { g.classList.toggle('pk-on', k != null); g.querySelectorAll('[data-k]').forEach(e => { const me = k != null && e.dataset.k === k; e.classList.toggle('pk-me', me); if (e.hasAttribute('data-kb')) e.setAttribute('aria-pressed', me) }) };
const ready = (r = document) => r.querySelectorAll('[data-pick] [data-kb]:not([role])').forEach(e => { e.setAttribute('role', 'button'); e.tabIndex = 0; e.setAttribute('aria-pressed', 'false') });
const hit = e => { const x = e.target.closest && e.target.closest('[data-k]'), g = x && x.closest('[data-pick]'); if (!g) return false;
  const b = e.target.closest('a,button,[data-pop]'); if (b && b !== x && x.contains(b)) return false;
  const on = g.classList.contains('pk-on') && x.classList.contains('pk-me'); set(g, on ? null : x.dataset.k); return true };
addEventListener('click', hit);
addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('[data-kb]') && hit(e)) e.preventDefault() });
new MutationObserver(() => ready()).observe(document.documentElement, { childList: true, subtree: true });
ready();
/* 그림을 다시 그리면 고른 것도 처음으로 */
window.PICK = { ready, clear: (r = document) => (r.matches && r.matches('[data-pick]') ? [r] : [...r.querySelectorAll('[data-pick].pk-on')]).forEach(g => set(g, null)) };
})();
