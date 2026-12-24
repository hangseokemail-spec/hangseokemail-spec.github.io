// 다섯 마을 × 여덟 판. board 는 아래에서부터 놓인다. (0~8 천, . 빈칸, i 얼음, b 단추, n 둥지)
(function (root) {
  // 파고드는 판: 줄마다 빈칸 자리가 다르고, 그 사이에 찾을 것(ch) n개가 숨어 있다
  function dig(seed, rows, ch, n) {
    let a = seed * 7919; const rnd = () => (a = (a * 48271 + 11) % 2147483647) / 2147483647, out = [], spots = []; let last = -9;
    for (let r = 0; r < rows; r++) { let x; do x = Math.floor(rnd() * 7); while (Math.abs(x - last) < 2); last = x; const l = []; let f = Math.floor(rnd() * 9); for (let c = 0; c < 8; c++) { if (c === x || (c === x + 1 && r % 2 === 0)) { l.push('.'); f = (f + 4) % 9; continue; } if (rnd() < .42) f = (f + 1 + Math.floor(rnd() * 7)) % 9; l.push(String(f)); spots.push([r, c]); } out.push(l); }
    for (let k = 0; k < n && spots.length; k++) { const [[r, c]] = spots.splice(Math.floor((k + rnd()) / n * spots.length * .98), 1); out[r][c] = ch; }
    return out.map(l => l.join(''));
  }
  const w = [
    { id: 'snow', name: '눈 내리는 마을', boss: '잠 안 오는 북극곰', color: '#3b62c4', music: 'play1', stages: [
      { goal: { type: 'warm', n: 6 }, board: ['00....22', '111..333'], first: ['two', 'scarf'], waitFirst: 9, easy: true },
      { goal: { type: 'warm', n: 12 }, board: ['.44.5555', '6666.777'], easy: true },
      { goal: { type: 'big', n: 2 }, board: ['0000000.', '1112222.', '3333555.'], first: ['two', 'sock3'], easy: true },
      { goal: { type: 'warm', n: 20 }, easy: true },
      { goal: { type: 'btn', n: 6 }, board: dig(22, 4, 'b', 6), easy: true },
      { goal: { type: 'big', n: 4 }, easy: true },
      { goal: { type: 'warm', n: 28 } },
      { boss: { hp: 26, every: 6, moves: ['blow', 'ice'], power: 2 }, easy: true } ] },
    { id: 'button', name: '단추 숲', boss: '단추 모으는 너구리', color: '#2f8f6b', music: 'play2', stages: [
      { goal: { type: 'btn', n: 7 }, board: dig(30, 4, 'b', 7), easy: true },
      { goal: { type: 'btn', n: 9 }, board: dig(58, 5, 'b', 9), easy: true },
      { goal: { type: 'warm', n: 28 }, board: ['2..3..4.'] },
      { goal: { type: 'btn', n: 10 }, board: dig(7, 6, 'b', 10) },
      { goal: { type: 'big', n: 5 } },
      { goal: { type: 'btn', n: 12 }, board: dig(51, 6, 'b', 12) },
      { goal: { type: 'btn', n: 14 }, board: dig(40, 7, 'b', 14) },
      { boss: { hp: 34, every: 6, moves: ['button', 'row'] } } ] },
    { id: 'lake', name: '얼음 호수', boss: '꽁꽁 물개', color: '#2b8fc0', music: 'play1', stages: [
      { goal: { type: 'ice', n: 6 }, board: dig(14, 4, 'i', 6), easy: true },
      { goal: { type: 'ice', n: 9 }, board: dig(12, 5, 'i', 9) },
      { goal: { type: 'warm', n: 32 }, board: ['i......i', 'i......i'] },
      { goal: { type: 'ice', n: 12 }, board: dig(9, 6, 'i', 12) },
      { goal: { type: 'btn', n: 11 }, board: dig(25, 6, 'b', 11) },
      { goal: { type: 'big', n: 5 }, board: ['i..ii..i'] },
      { goal: { type: 'ice', n: 16 }, board: dig(18, 7, 'i', 16) },
      { boss: { hp: 40, every: 5, moves: ['juggle', 'freeze'], power: 3 } } ] },
    { id: 'nest', name: '잠든 새 언덕', boss: '뒤척이는 올빼미', color: '#a2559c', music: 'play3', stages: [
      { goal: { type: 'nest', n: 2 }, board: ['..n..n..', ...dig(38, 4, '0', 0)], easy: true },
      { goal: { type: 'nest', n: 3 }, board: ['.n..n..n', ...dig(45, 5, '0', 0)] },
      { goal: { type: 'big', n: 5 } },
      { goal: { type: 'nest', n: 3 }, board: ['n..n...n', ...dig(6, 6, 'i', 5)] },
      { goal: { type: 'btn', n: 14 }, board: dig(40, 7, 'b', 14) },
      { goal: { type: 'nest', n: 4 }, board: ['n.n..n.n', ...dig(12, 6, 'b', 4)] },
      { goal: { type: 'warm', n: 34 } },
      { boss: { hp: 40, every: 6, moves: ['dark', 'row'], power: 3 } } ] },
    { id: 'star', name: '별빛 재봉소', boss: '별고래', color: '#5a4bc0', music: 'play3', stages: [
      { goal: { type: 'star', n: 8 }, board: dig(14, 5, 's', 8), easy: true },
      { goal: { type: 'btn', n: 12 }, board: dig(51, 6, 'b', 12), wind: 6 },
      { goal: { type: 'nest', n: 4 }, board: ['n.n..n.n', ...dig(19, 6, 'i', 7)] },
      { goal: { type: 'star', n: 14 }, board: dig(40, 7, 's', 14) },
      { goal: { type: 'ice', n: 18 }, board: dig(29, 7, 'i', 18), wind: 7 },
      { goal: { type: 'warm', n: 38 } },
      { goal: { type: 'btn', n: 16 }, board: dig(54, 7, 'b', 16) },
      { boss: { hp: 46, every: 5, moves: ['wave', 'ice', 'row'], power: 3 }, wind: 8 } ] },
  ];
  // 마을마다 떨어지는 빠르기(초/칸)와 바닥에서 고칠 시간
  // 떨어지는 빠르기: 첫 판만 느긋하게 두고, 한 칸에 0.95초에서 0.5초까지 판마다 조금씩 빨라진다
  w.forEach((v, i) => v.stages.forEach((s, k) => { const id = i * 8 + k; s.tick = id ? .95 * Math.pow(.5 / .95, id / 39) : 1.2; s.grace = id ? .7 - .2 * id / 39 : .9; if (!i && k === 1) s.charge = 70; else if (k === 5 && !i) s.charge = 100; }));
  root.KKW = w; if (typeof module !== 'undefined') module.exports = w;
})(typeof window !== 'undefined' ? window : globalThis);
