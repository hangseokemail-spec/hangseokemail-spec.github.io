/* node shot.js <캐릭터> <나갈 폴더> [배율] : 시트 세 장을 PNG로 찍는다 */
const { chromium } = require('playwright'), [, , c, dir, z = 1] = process.argv;
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: +z }); p.on('pageerror', e => console.log('오류', e.message)); for (const [i, n] of ['model', 'expr', 'pose'].entries()) { await p.goto(`file://${__dirname}/sheet.html?c=${c}&p=${i + 1}`); await p.waitForTimeout(150); await p.screenshot({ path: `${dir}/${c}_${n}_R1.png` }); } await b.close(); })();
