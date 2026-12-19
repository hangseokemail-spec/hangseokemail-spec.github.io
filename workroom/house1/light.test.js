// node workroom/house1/light.test.js — 구름·비가 늘수록 반드시 어두워지는지, 끊김이 없는지
const { model, cover } = require('./light.js'); let bad = 0; const no = (c, m) => { if (c) { bad++; console.log('틀림:', m); } };
for (const kind of ['', 'rain', 'storm', 'snow', 'fog']) for (let el = 1; el < 77; el += 3) {
  let a = null; for (let i = 0; i <= 100; i++) { const b = model({ el, cover: i / 100, kind, pow: kind && kind !== 'fog' ? .5 : 0 });
    if (a) { no(b.T > a.T + 1e-9 || b.D > a.D + 1e-9 || b.veil < a.veil - 1e-9 || b.lamp < a.lamp - 1e-9, `${kind} 고도${el} 구름${i}: 더 흐린데 더 밝음`); no(Math.abs(b.T - a.T) > .04 || Math.abs(b.D - a.D) > .04 || Math.abs(b.veil - a.veil) > .03 || Math.abs(b.lamp - a.lamp) > .2, `${kind} 고도${el} 구름${i}: 끊김`); } a = b; }
  let c = null; for (let i = 0; i <= 50; i++) { const b = model({ el, cover: .95, kind, pow: i / 50 }); if (c) no(b.T > c.T + 1e-9, `${kind} 세기${i}`); c = b; } }
no(model({ el: 30, cover: 0 }).veil !== 0 || model({ el: 30, cover: 0 }).lamp !== 0, '맑은 낮에 덮개·등'); no(model({ el: -10, cover: 1 }).lamp !== 1, '밤 등'); no(cover(0, 0, 100, 100) > .4, '높은 구름'); no(cover(100, 0, 0, 100) !== 1, '낮은 구름');
for (const [n, o] of Object.entries({ 맑음: { cover: 0 }, '구름 조금': { cover: .35 }, '구름 많음': { cover: .65 }, 흐림: { cover: .95 }, 비: { cover: .9, kind: 'rain', pow: .32 }, 큰비: { cover: 1, kind: 'rain', pow: 1 }, 눈: { cover: .9, kind: 'snow', pow: .4 } })) { const r = model({ el: 29, ...o }); console.log(n.padEnd(6), '광량', r.T.toFixed(2), '직사', r.D.toFixed(2), '덮개', r.veil.toFixed(2), '등', r.lamp.toFixed(2)); }
console.log(bad ? '틀림 ' + bad : '모두 통과'); process.exit(bad ? 1 : 0);
