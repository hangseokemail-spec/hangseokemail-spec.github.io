// node tech/tests/test_sector_screen.js  섹터 화면을 눌러 본다(견줌 → 칸 → 다음 쪽 → 차례 → 읽는 법 → 회사 화면)
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), assert = require('assert');
const ROOT = path.resolve(__dirname, '../..'), T = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json' };
const srv = http.createServer((q, r) => { let f = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (f.endsWith('/')) f += 'index.html'; fs.readFile(f, (e, b) => { r.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] || 'application/octet-stream' }); r.end(b) }) });
srv.listen(0, async () => {
  const at = `http://localhost:${srv.address().port}/tech/`, b = await chromium.launch(), bad = [];
  try {
    for (const [w, h] of [[1366, 1024], [1180, 820], [834, 1194], [680, 1000], [390, 844], [320, 640]]) {
      const p = await b.newPage({ viewport: { width: w, height: h } }); p.on('pageerror', e => bad.push(e.message));
      const phone = w < 600, fit = async (s, long) => { const o = await p.evaluate(() => [document.documentElement.scrollWidth - innerWidth, document.documentElement.scrollHeight - innerHeight, [...document.querySelectorAll('.c .d,.bar')].filter(e => e.scrollWidth > e.clientWidth + 1).length, [...document.querySelectorAll('.bar button,.bar select')].filter(e => e.getBoundingClientRect().height < 43).length]); if (long || h < 780) o[1] = 0; assert.deepEqual(o, [0, 0, 0, 0], `${w} ${s} ${o}`) };
      await p.goto(at + 'sector.html'); await p.waitForSelector('.c'); assert.equal(await p.locator('.c').count(), 12); await fit('견줌');
      await p.click('a[href="#tech"]'); await p.waitForSelector('#pick'); await fit('칸', phone);
      const first = await p.locator('.c .t b').first().textContent(); if (phone) { assert.equal(await p.locator('#next').count(), 0); assert.ok(await p.locator('.c').count() > 90); await p.mouse.wheel(0, 3000); await p.waitForTimeout(200); assert.ok((await p.locator('#pick').boundingBox()).y < 20) } else { await p.click('#next'); await p.waitForFunction(t => document.querySelector('.c .t b').textContent !== t, first); assert.match(await p.locator('.pg').textContent(), /^2 /) }
      await p.selectOption('#sort', 'lo'); await p.waitForFunction(() => document.querySelector('.c').classList.contains('down')); assert.ok(await p.locator('.c.down').count());
      await p.click('#how'); assert.match(await p.locator('#help').textContent(), /사라는 뜻이 아니고/); await p.click('#shut');
      await p.selectOption('#pick', 'big'); await p.waitForFunction(() => document.title.startsWith('빅테크') && document.querySelector('#pick').value === 'big'); await fit('빅테크');
      await p.locator('.c').last().scrollIntoViewIfNeeded(); assert.equal(await p.locator('.c').count(), 9); const t = await p.locator('.c').first().getAttribute('href'); await p.locator('.c').first().click(); await p.waitForFunction(t => location.hash === t.slice(2) && !document.querySelector('#pick') && document.body.textContent.includes('$'), t); await p.waitForTimeout(300); assert.ok(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), w + ' 회사 머리줄'); await p.goBack(); await p.waitForSelector('#pick'); await p.close();
    }
    assert.deepEqual(bad, []); console.log('통과');
  } catch (e) { console.log(e.stack); process.exitCode = 1 } finally { await b.close(); srv.close() }
});
