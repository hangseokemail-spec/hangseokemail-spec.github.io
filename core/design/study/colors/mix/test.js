/* node test.js : mix.js가 tools/color.py와 같은 값을 내는지, 약속한 성질을 지키는지 본다. 1초쯤 걸린다. */
const { execFileSync } = require('child_process'), path = require('path'), assert = require('assert');
const M = require('./mix.js');
let seed = 7; const R = () => (seed = seed * 48271 % 2147483647) / 2147483647;
const hex = () => '#' + [0, 0, 0].map(() => Math.floor(R() * 256).toString(16).padStart(2, '0')).join('');
const C = Array.from({ length: 400 }, hex).concat(['#000000', '#ffffff', '#ffff00', '#0000ff', '#808080']);
const T = Array.from({ length: 400 }, () => [R(), R() * .35, R() * 360]);
const py = JSON.parse(execFileSync('python3', ['-c', `
import sys,json; sys.path.insert(0,sys.argv[1]); import color as c
d=json.load(sys.stdin); C=d['C']
print(json.dumps({'lch':[c.oklch(x) for x in C],'con':[c.contrast(a,b) for a,b in zip(C,C[1:])],'hex':[c.from_oklch(*t) for t in d['T']]}))`,
  path.join(__dirname, '../../tools')], { input: JSON.stringify({ C, T }) }));
let n = 0; const ok = (v, m) => { assert(v, m); n++; };
const near = (a, b, e) => Math.abs(a - b) <= e;
C.forEach((x, i) => { const a = M.oklch(x), b = py.lch[i]; ok(near(a[0], b[0], 1e-9) && near(a[1], b[1], 1e-9) && (b[1] < 1e-4 || near(a[2], b[2], 1e-6)), 'oklch ' + x); });
py.con.forEach((v, i) => ok(near(M.contrast(C[i], C[i + 1]), v, 1e-9), 'contrast ' + C[i]));
py.hex.forEach(([h, c], i) => { const [a, b] = M.fromOklch(...T[i]); ok(a === h && near(b, c, 1e-9), `hex ${T[i]} ${a} ${h}`); });

// 규격에 적힌 보기: oklch(.6 .24 30)과 oklch(.8 .15 90)의 가운데는 색상 60 (CSS Color 4 13.6.1)
const a = M.fromOklch(.6, .1, 30)[0], b = M.fromOklch(.8, .1, 90)[0];
ok(near(M.oklch(M.mix(a, b, .5))[2], 60, 1), '짧은 길'); ok(near(M.oklch(M.mix(a, b, .5, { hue: 'longer' }))[2], 240, 1), '긴 길');
const g = M.gradient(['#ffd24a', '#c03060', '#1b2a6b'], 9);
ok(g[0] === '#ffd24a' && g[4] === '#c03060' && g[8] === '#1b2a6b', '끝 색과 가운데 색은 그대로');
// 겹침: 규격 식을 손으로 셈한 값
ok(M.over('#808080', '#808080', 1, 'multiply') === '#404040', 'multiply'); ok(M.over('#808080', '#808080', 1, 'screen') === '#c0c0c0', 'screen');
ok(M.over('#ff0000', '#ffffff', .5) === '#ff8080', '투명도'); ok(M.over('#123456', '#ffffff', 1, 'multiply') === '#123456', '흰 종이에 곱하면 그대로');
ok(M.over('#123456', '#000000', 1, 'screen') === '#123456', '검정에 screen은 그대로'); ok(M.over('#ff8800', '#000000', 1, 'overlay') === '#000000', '검정에 overlay는 아무것도 안 한다');
for (const x of C.slice(0, 60)) {
  const f = M.fit(x, '#ffffff', 4.5); ok(f.ok && f.contrast >= 4.5, 'fit ' + x);
  const p = M.oklch(x), q = M.oklch(f.hex); if (q[1] > .04) ok(Math.abs(((q[2] - p[2] + 540) % 360) - 180) < 3, `fit 색상 유지 ${x} ${f.hex}`);
  const r = M.ramp(x, 9); r.slice(1).forEach((s, i) => ok(near(r[i].L - s.L, .73 / 8, 1e-9) && M.contrast(r[i].hex, '#ffffff') < M.contrast(s.hex, '#ffffff'), 'ramp ' + x));
  const s = M.shadow(x); ok(M.oklch(s.hex)[0] <= Math.max(.15, M.oklch(x)[0] * .36 + .01), 'shadow ' + x);
}
ok(!M.fit('#777777', '#777777', 21).ok, '안 되는 대비는 안 된다고 말한다');
console.log('통과', n, '가지');
// index.html은 바깥 파일을 부르지 않으려고 mix.js를 베껴 담는다. node test.js --sync 가 새로 담는다
const fs = require('fs'), I = path.join(__dirname, 'index.html'), src = fs.readFileSync(path.join(__dirname, 'mix.js'), 'utf8');
const html = fs.readFileSync(I, 'utf8'), next = html.replace(/\/\*MIX\*\/[\s\S]*?\/\*\/MIX\*\//, () => '/*MIX*/\n' + src + '/*/MIX*/');
if (process.argv.includes('--sync')) fs.writeFileSync(I, next); else assert(html === next, 'index.html의 mix.js가 옛것이다. node test.js --sync');
