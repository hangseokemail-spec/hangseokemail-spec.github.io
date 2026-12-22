// Playwright WebKit(아이패드 크기)에서 터치 이벤트로 세로선을 시험한다. 끌기는 합성 이벤트다.
const {webkit, devices} = require('playwright');
(async () => {
  const b = await webkit.launch(); let bad = 0; require('fs').mkdirSync('shots', {recursive: true});
  for (const dn of ['iPad Pro 11', 'iPhone 14']) {
    const c = await b.newContext({...devices[dn]}), errs = [];
    const go = async u => { const p = await c.newPage(); p.on('pageerror', e => errs.push(u + ' ' + e.message)); await p.goto('http://localhost:8000' + u); return p; };
    const press = async (p, name, sel) => {
      await p.waitForSelector(sel, {timeout: 30000}); await p.waitForTimeout(1500);
      const r = await p.evaluate(async sel => {
        const el = [...document.querySelectorAll(sel)].pop(); el.scrollIntoView({block: 'center'}); await new Promise(r => setTimeout(r, 400));
        const q = el.getBoundingClientRect(), y = q.y + q.height * (sel[0] === '#' ? .4 : .7), W = ms => new Promise(r => setTimeout(r, ms));
        const t0 = document.elementFromPoint(q.x + q.width * .7, y);
        const f = (x, y, id = 1) => ({identifier: id, target: t0, clientX: x, clientY: y, pageX: x + scrollX, pageY: y + scrollY});
        const send = (t, x, y) => { const T = f(x, y), end = t === 'end';
          t0.dispatchEvent(new PointerEvent('pointer' + ({start: 'down', move: 'move', end: 'up'})[t], {bubbles: true, cancelable: true, pointerType: 'touch', pointerId: 2, isPrimary: true, clientX: x, clientY: y, button: t === 'move' ? -1 : 0, buttons: end ? 0 : 1}));
          const e = Object.assign(new Event('touch' + t, {bubbles: true, cancelable: true}), {touches: end ? [] : [T], targetTouches: end ? [] : [T], changedTouches: [T]}); t0.dispatchEvent(e); return e.defaultPrevented; };
        const see = () => { const t = [...document.querySelectorAll('.skc-t')].find(e => e.offsetParent), x = document.querySelector('#xline'); return [[...document.querySelectorAll('[data-cur]')].some(e => e.getAttribute('visibility') === 'visible') || !!(x && !x.hidden), t ? t.innerText.replace(/\\n+/g, ' | ') : '']; };
        const X = q.x + q.width * .7, out = [see()], pd = send('start', X, y); await W(700); out.push(see());
        for (let i = 1; i <= 8; i++) { send('move', X - i * 14, y); await W(40); } await W(100); out.push(see()); window.__go = () => { send('end', X - 112, y); return W(300).then(see); };
        const cs = getComputedStyle(t0); return {out, pd, sel: cs.webkitUserSelect};
      }, sel);
      await p.screenshot({path: `shots/pw-${dn.replace(/ /g, '')}-${name}.png`}); const end = await p.evaluate(() => window.__go());
      const ok = !r.out[0][0] && r.out[1][0] && r.out[2][0] && r.out[1][1] !== r.out[2][1] && !end[0]; bad += !ok; console.log(dn, name, ok ? '통과' : '안 됨', JSON.stringify(r), JSON.stringify(end));
    };
    const run = async f => { try { await f(); } catch (e) { bad++; console.log(dn, '오류', e.message.slice(0, 400)); } };
    await Promise.all([
      run(async () => press(await go('/ta/#NVDA'), 'ta', '.skc-p svg')),
      run(async () => { const p = await go('/chart/index.html#NVDA'); await press(p, 'macd', '#chart-macd'); await press(p, 'rsi', '#chart-rsi'); }),
      run(async () => { const p = await go('/brief/#front'); await p.waitForTimeout(4000); await p.evaluate(require('fs').readFileSync('.github/pw/taopen.js', 'utf8')); await press(p, 'brief', 'dialog.skc-d[open] .skc-p svg'); })]);
    console.log(dn, '페이지 오류', JSON.stringify([...new Set(errs)]).slice(0, 600)); await c.close();
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
