/* 표정을 한 장에 그린다. node facesheet.js [--char nari] [--ids joy,sad] --out /tmp/x.png */
const { shot } = require('./shot.js'), a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a.splice(i, 2)[1]; };
const out = opt('--out', '/tmp/faces.png'), id = opt('--char', 'nari'), ids = opt('--ids', ''), N = 10;
const n = ids ? ids.split(',').length : require('fs').readFileSync(require('path').join(__dirname, '../faces/faces.json'), 'utf8').match(/"group"/g).length, S = 150;
shot(out, N * S, Math.ceil(n / N) * (S + 18), ({ id, ids, faces, chars, S, N, scale }) => {
  RigCore.setFaces(faces); const g = c.getContext('2d'), ch = chars.find(x => x.id === id), L = ids ? ids.split(',').map(i => RigCore.FACES[i]) : faces; g.scale(scale, scale);
  L.forEach((f, i) => { const u = S * .62 / Math.max(ch.headW * (id === 'songhwa' ? 2.4 : 1), ch.headH), x = (i % N + .5) * S, y = Math.floor(i / N) * (S + 18); g.save(); g.translate(x, y + S * .54); g.scale(u, u); RigDraw.bust(g, ch, f, .3); g.restore(); g.fillStyle = '#222'; g.font = '13px Pretendard'; g.textAlign = 'center'; g.fillText(f.name || f.id, x, y + S + 8); });
}, { id, ids, S, N });
