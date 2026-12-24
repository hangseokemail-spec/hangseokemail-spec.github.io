/* 게임에 넣을 배경 없는 그림을 뽑는다.
   node cut.js <나갈 폴더> <all | g01,g02 | nari,noodle> [긴 변 픽셀=1024]
   캐릭터마다 폴더 하나: hero, front, front34, side, back34, back, face_calm … face_scared(아홉) .png 와 meta.json
   온몸 여섯 장은 배율이 같다. meta.json의 foot(발 닿는 자리)을 기준점으로 쓰면 바꿔 끼워도 흔들리지 않는다. */
const { chromium } = require('playwright'), fs = require('fs'), http = require('http'), path = require('path'), [, , dir, who = '', size = 1024] = process.argv;
if (!dir || !who) { console.log('node cut.js <나갈 폴더> <all | g01,g02 | nari,noodle> [긴 변 픽셀]'); process.exit(1); }
const SEED = ['nari', 'mongto', 'kettle', 'bawoo', 'seokyeok', 'songhwa'], R = JSON.parse(fs.readFileSync(path.join(__dirname, 'cast/roster.json'))), all = [...SEED.map(id => ({ id })), ...R], W = who.split(','), list = all.filter(r => who === 'all' || W.includes(r.group) || W.includes(r.id));
const lost = W.filter(w => w !== 'all' && !all.some(r => r.id === w || r.group === w)); if (lost.length) { console.log('명단에 없음: ' + lost.join(', ')); process.exit(1); }
(async () => {
  const srv = http.createServer((q, r) => { const p = path.join(__dirname, decodeURIComponent(q.url.split('?')[0])); if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': p.endsWith('.html') ? 'text/html' : p.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' }); r.end(fs.readFileSync(p)); }).listen(0), b = await chromium.launch(), queue = [...list]; let bad = 0;
  await Promise.all(Array.from({ length: Math.min(3, list.length) }, async () => {
    const p = await b.newPage(); await p.goto(`http://localhost:${srv.address().port}/index.html`); await p.waitForFunction(() => ALL.length);
    for (let r; (r = queue.shift());) try {
      const out = await p.evaluate(async ([id, g, size]) => { const K = await kit(); if (g) await (got[g] || (got[g] = js(`cast/${g}.js`))); const o = []; for (const q of K.parts(id, size)) { const u = new Uint8Array(await (await K.png(q)).arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); o.push({ id: q.id, name: q.name, w: q.w, h: q.h, foot: q.foot, data: btoa(s) }); } return { name: Cards[id].name, o }; }, [r.id, r.group, +size]);
      const d = path.join(dir, r.id); fs.mkdirSync(d, { recursive: true }); for (const q of out.o) { fs.writeFileSync(path.join(d, q.id + '.png'), Buffer.from(q.data, 'base64')); delete q.data; }
      fs.writeFileSync(path.join(d, 'meta.json'), JSON.stringify({ id: r.id, name: out.name, parts: out.o }, null, 1)); console.log(r.id, out.name, out.o.length + '장');
    } catch (e) { bad++; console.log('못 뽑음', r.id, e.message.split('\n')[0]); }
  })); await b.close(); srv.close(); process.exitCode = bad ? 1 : 0;
})();
