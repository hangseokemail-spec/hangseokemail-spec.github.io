(async()=>{let TA = null;
const taLib = () => TA = TA || new Promise((ok, no) => { if (window.seoksChart) return ok(); const x = document.createElement('script'); x.src = '/ta/chart.js?v=' + Date.now().toString(36).slice(0, -4); x.onload = ok; x.onerror = () => { TA = null; no(new Error('ta/chart.js')); }; document.head.append(x); });
async function taOpen(asof) {
  try {
    const [, j] = await Promise.all([taLib(), (u=>fetch(u).then(r=>r.json()))('/ta/data/t/SPY.json')]); const c = j && j.chart; if (!c || !Array.isArray(c.t)) throw new Error('SPY 자료 없음');
    const n = c.t.filter(d => String(d).slice(0, 10) <= asof).length, o = {}; Object.keys(c).forEach(k => o[k] = Array.isArray(c[k]) && c[k].length === c.t.length ? c[k].slice(0, n) : c[k]);
    const box = document.createElement('div'); box.style.cssText = 'position:fixed;left:-9999px;top:0;width:600px;height:300px'; document.body.append(box);
    const k = window.seoksChart(box, {...j, chart: o, subject: {...j.subject, name: 'S&P 500'}}, {size: 'mini', spy: o}); k.open();
    const d = document.querySelector('dialog.skc-d:last-of-type'); const bye = () => { k.destroy(); box.remove(); }; if (d) d.addEventListener('close', bye, {once: true}); else bye();
  } catch (err) { console.warn('[첫 장] 타점 차트', err); location.href = '/ta/#SPY'; }
}

;await taOpen('2026-12-21')})()