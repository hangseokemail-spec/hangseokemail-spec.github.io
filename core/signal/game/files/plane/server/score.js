// 점수 규칙. 화면과 서버(server/)가 같은 파일을 쓴다. 고치면 두 곳이 함께 바뀌어야 한다(서버 시험이 맞대어 본다)
(function (root) {
  const MUL = [1, 1.5, 2], LIFE = [3, 2, 1], T = [46, 50, 54, 56, 58, 60, 62, 66];
  const FOE = [10, 20, 30, 40, 60, 120]; // 벌, 박쥐, 가오리, 매, 방패연, 복어 (쉬움)
  const int = (v, a, b) => { v = Math.floor(Number(v)); return Number.isFinite(v) ? Math.max(a, Math.min(b, v)) : a };
  // 판마다 나오는 큰 동물. 끝없이 날기(-1)에는 모두 나온다. game.js의 STAGES를 고치면 여기도 맞춘다
  const PUFF = [0, 0, 1, 1, 0, 1, 1, 1], KITE = [0, 1, 0, 1, 0, 1, 1, 1], GAP = [1.22, 1, .86], RATE = [7, 8, 9]; // RATE: 1초에 나올 수 있는 동물 수(스스로 하는 판에서 잰 가장 큰 값 4.8, 5.4, 6.3에 여유를 둠)
  const Score = {
    MUL, LIFE, T, FOE,
    foe: (k, d) => FOE[k] * MUL[d],                                       // 적 하나: 난이도마다 다르다
    combo: n => 1 + Math.min(40, Math.max(0, n - 1)) / 40,                // 이어서 잡으면 두 배까지
    near: 1.5,                                                            // 코앞에서 잡으면 1.5배
    par: lv => T[lv] + 70,                                                // 이 시간(초)보다 빨리 깨면 1초에 50점
    health: r => Math.max(0, Math.round(100 - r.hurts * 100 / (LIFE[r.d] + 1))),
    // 한 판 기록을 항목별 점수로 나눈다. r: { lv, d, win, kp(동물 점수), hurts, time, sc(색종이), boss(이긴 보스 수), dist }
    parts(r) {
      const m = MUL[r.d], o = { kill: r.kp, paper: Math.round(r.sc * 5 * m) };
      if (r.lv < 0) { o.high = Math.round(r.dist * m); o.boss = Math.round(r.boss * 2000 * m) }
      else if (r.win) { o.boss = Math.round((2000 + r.lv * 250) * m); o.health = Math.round(40 * Score.health(r) * m); o.time = Math.round(Math.max(0, Score.par(r.lv) - r.time) * 50 * m) }
      return o;
    },
    total: r => Object.values(Score.parts(r)).reduce((a, b) => a + b, 0),
    stars: r => r.lv < 0 || !r.win ? 0 : 1 + (r.hurts ? 0 : 1) + (r.pct >= 80 ? 1 : 0),
    // 동물 점수로 나올 수 있는 가장 큰 값. 그 시간에 나올 수 있는 편대 수로 복어, 방패연, 매의 수를 묶고(나머지는 가오리로 친다),
    // 처음부터 끝까지 이어 잡고 모두 코앞에서 잡았다고 본다. 한 마리 평균으로 막으면 복어만 잡은 판처럼 짧은 판이 버려진다
    most(n, time, lv, d) {
      const row = 3 + time * 2.3 / GAP[d], big = [[5, lv < 0 || PUFF[lv] ? 1 + Math.floor(row / 5) : 0], [4, lv < 0 || KITE[lv] ? 1 + Math.ceil(row / 2) * 2 : 0], [3, Math.ceil(row / 2) * 3 + 9], [2, Infinity]];
      let s = 0, i = n; for (const [k, c] of big) for (let j = 0; j < c && i > 0; j++, i--) s += Math.round(Score.foe(k, d) * Score.combo(i) * Score.near);
      return s;
    },
    // 서버가 받은 기록 다듬기. 말이 안 되는 값은 버린다. 점수는 보낸 값을 믿지 않고 여기서 다시 셈한다
    clean(p) {
      if (!p || typeof p !== 'object' || !/^[a-z0-9]{8,24}$/.test(p.k || '')) return null;
      const lv = Number(p.lv), d = Number(p.d), time = Math.round(Number(p.time) * 10) / 10; if (!Number.isInteger(lv) || lv < -1 || lv > 7 || ![0, 1, 2].includes(d) || !(time >= 3 && time <= 7200)) return null;
      for (const k of ['kp', 'hurts', 'sc', 'kills']) if (!(Number(p[k]) >= 0)) return null;
      const r = { k: p.k, lv, d, time, win: lv >= 0 && p.win ? 1 : 0, kp: int(p.kp, 0, 9e6), hurts: int(p.hurts, 0, 999), kills: int(p.kills, 0, 99999), sc: int(p.sc, 0, 99999), pct: int(p.pct, 0, 100), boss: lv < 0 ? int(p.boss, 0, 999) : 0, dist: lv < 0 ? int(p.dist, 0, 9e6) : 0, ts: int(p.ts, 0, 4e12) };
      if (r.win && (time < T[lv] * .5 || r.hurts > LIFE[d])) return null;
      if (r.kills > 30 + time * RATE[d] || r.kp > Score.most(r.kills, time, lv, d) || r.sc > 60 + r.kills * 4 + time * 6) return null;
      if (lv < 0 && (r.dist > 300 + time * 420 || r.boss > 1 + time / 15)) return null;
      r.score = Score.total(r); r.stars = Score.stars(r); return r;
    }
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = Score; else root.Score = Score;
})(typeof window !== 'undefined' ? window : globalThis);
