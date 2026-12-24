/* 움직임을 키 자세마다 한 줄로 그린다.
   node strip.js <motions 파일…> [--char nari,bawoo] [--between] --out /tmp/x.png   (--between: 키 사이 가운데도 그림) */
const fs = require('fs'), { shot } = require('./shot.js'), a = process.argv.slice(2), opt = (k, d) => { const i = a.indexOf(k); return i < 0 ? d : a.splice(i, 2)[1]; };
const out = opt('--out', '/tmp/strip.png'), chars = opt('--char', 'nari').split(','), bt = a.indexOf('--between') >= 0 && a.splice(a.indexOf('--between'), 1);
const ms = a.map(f => JSON.parse(fs.readFileSync(f))), rows = ms.length * chars.length, n = Math.max(...ms.map(m => m.keys.length * (bt ? 2 : 1))), W = Math.min(150, 1900 / n), H = 190;
shot(out, Math.ceil(n * W), rows * H, ({ ms, cs, bt, W, H, faces, chars, scale }) => {
  RigCore.setFaces(faces); const g = c.getContext('2d'); g.scale(scale, scale); let y = 0;
  for (const m of ms) for (const id of cs) {
    const ch = chars.find(x => x.id === id), T = m.keys.flatMap((k, i) => (bt && m.keys[i + 1] ? [k.t, (k.t + m.keys[i + 1].t) / 2] : [k.t]));
    const v = RigCore.vary(m, ch), lo = Math.min(0, ...m.keys.map(k => k.hip[0])), u = (H - 62) / Math.max(ch.totalH + .25, ...m.keys.map(k => k.hip[1] + ch.torso + ch.headH + .1));
    T.forEach((t, i) => { const p = RigCore.pose(v, t), x = i * W + W * .5 - p.hip[0] * u; g.save(); g.beginPath(); g.rect(i * W - W * .25, y, W * 1.5, H); g.clip(); g.fillStyle = '#b9c3c8'; g.fillRect(i * W, y + H - 26, W, 1); g.translate(x, y + H - 26); g.scale(u, u); const r = RigDraw.scene(g, m, ch, t * v.dur - (m.loop && t === 1 ? 1e-6 : 0), { time: 1 }); g.restore(); g.fillStyle = !r.J.lying && (r.J.missF > .04 || r.J.missB > .04) ? '#c00' : '#333'; g.font = '11px Pretendard'; g.fillText((bt && i % 2 ? '·' : (m.keys[bt ? i / 2 : i].n || '')) + ' ' + t.toFixed(2), i * W + 3, y + H - 8); });
    g.fillStyle = '#000'; g.font = 'bold 13px Pretendard'; g.fillText(m.name + ' ' + id, 4, y + 14); y += H;
  }
}, { ms, cs: chars, bt: !!bt, W, H });
