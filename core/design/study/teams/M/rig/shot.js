/* 크로미움으로 캔버스를 그려 그림 파일로 남긴다. strip.js와 facesheet.js가 함께 쓴다. */
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const M = path.join(__dirname, '..');
exports.M = M;
exports.shot = async (out, w, h, fn, arg, scale = 1) => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: scale });
  p.on('pageerror', e => { console.error('오류', e.message); process.exitCode = 1; });
  await p.setContent(`<body style="margin:0;background:#dfe5e8"><canvas id=c width=${w * scale} height=${h * scale} style="width:${w}px;height:${h}px;display:block"></canvas>`);
  for (const f of ['rig.js', 'draw.js']) await p.addScriptTag({ content: fs.readFileSync(path.join(__dirname, f), 'utf8') });
  await p.evaluate(fn, { ...arg, scale, faces: JSON.parse(fs.readFileSync(path.join(M, 'faces/faces.json'))), chars: JSON.parse(fs.readFileSync(path.join(M, 'charm/proportions.json'))) });
  await p.screenshot({ path: out, type: /jpe?g$/.test(out) ? 'jpeg' : 'png' }); await b.close(); console.log(out);
};
