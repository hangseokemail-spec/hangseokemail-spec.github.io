// 카드마다 demo.jpg를 찍고, 세 판의 색 넓이와 '자리가 같은가'를 잰다. node shot.js [이름 …]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const D = JSON.parse(fs.readFileSync(path.join(__dirname, 'cards.json'))), K = process.argv.length > 2 ? process.argv.slice(2) : Object.keys(D), b = await chromium.launch(), out = {};
  const one = async (k) => {
    const p = await b.newPage({ viewport: { width: 1366, height: 1024 } }), d = path.join(__dirname, '../../../elements/t-color-' + k); p.on('pageerror', e => console.log(k, e.message));
    await p.goto('file://' + path.resolve(d, 'demo.html')); await p.waitForSelector('body[data-ready]', { timeout: 60000 });
    out[k] = await p.evaluate(() => {
      // 그리는 명령에서 색을 뺀 것이 세 판에서 같아야 한다
      const log = (q) => { const L = [], g = document.createElement('canvas').getContext('2d'); const o = new Proxy(g, { get: (t, n) => typeof t[n] === 'function' ? (...a) => { const r = t[n](...a); if (n !== 'addColorStop') L.push(n + a.filter(x => typeof x === 'number').map(x => x.toFixed(2)).join()); return r; } : t[n], set: (t, n, v) => { t[n] = v; if (!/Style/.test(n)) L.push(n + v); return true; } }); draw(o, P[q]); return L.join('|'); };
      const same = log('main') === log('a') && log('main') === log('b');
      const area = ['main', 'a', 'b'].map(q => {
        const v = document.createElement('canvas'); v.width = W / 2; v.height = H / 2; const c = v.getContext('2d'); c.scale(.5, .5); draw(c, P[q]); const x = c.getImageData(0, 0, v.width, v.height).data, cols = [...new Set(Object.values(P[q]).flat())], n = {};
        for (let i = 0; i < x.length; i += 12) { let m = 1e9, w; for (const h of cols) { const t = rgb(h), e = 2 * (t[0] - x[i]) ** 2 + 4 * (t[1] - x[i + 1]) ** 2 + 3 * (t[2] - x[i + 2]) ** 2; if (e < m) { m = e; w = h; } } n[w] = (n[w] || 0) + 1; }
        const s = Object.values(n).reduce((a, b) => a + b); return Object.entries(n).map(([h, a]) => [h, +(100 * a / s).toFixed(1)]).sort((a, b) => b[1] - a[1]).filter(a => a[1] >= .2);
      });
      return { same, over: [document.documentElement.scrollWidth, document.querySelector('main').scrollHeight], area };
    });
    await p.screenshot({ path: path.join(d, 'demo.jpg'), type: 'jpeg', quality: 86 }); await p.close();
  };
  await Promise.all([0, 1, 2, 3].map(async i => { for (let j = i; j < K.length; j += 4) await one(K[j]); }));
  await b.close(); const f = path.join(__dirname, 'area.json'), old = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {}; fs.writeFileSync(f, JSON.stringify({ ...old, ...out }, null, 1));
  for (const k in out) console.log(k, out[k].same ? '자리 같음' : '자리 다름!', out[k].over.join(), out[k].area[0].slice(0, 6).join(' '));
})();
