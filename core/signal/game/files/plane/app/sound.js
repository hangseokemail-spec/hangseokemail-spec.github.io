// 소리: 배경음악은 판마다 한 곡(snd/m1~m8), 큰 소리는 녹음한 소리와 코드로 만든 소리를 겹치고, 작은 소리는 코드로 만든다
// 크기 순서(먼저 들릴 것부터): 내가 맞음 > 큰 터짐 > 경고 > 장치 먹기·적 터짐 > 색종이 > 적이 맞는 소리 > 내 발사음
// 판마다 한 곡. loop 는 되풀이 길이(초), key 는 솔에서 몇 반음 떨어진 조인지(효과음 가락을 곡에 맞춘다). 만든 곳과 허락은 snd/SOURCES.md
const SONGS = [
  { loop: 79.98637, key: 0 },   // 1 우리 동네: 하늘 돌격 F
  { loop: 59.05, key: -5 },     // 2 뭉게구름: 두근두근 그림 대결
  { loop: 72.84, key: 5 },      // 3 여객기 길: 누가 먼저 찾을까
  { loop: 45.855, key: 0 },     // 4 오존층: 네온 대시
  { loop: 81.18, key: 5 },      // 5 별똥별 하늘: 픽셀 로켓
  { loop: 38.71, key: 4 },      // 6 오로라: Bright Stars (CC0)
  { loop: 78.85717, key: 6 },   // 7 우주정거장: Space Adventure (CC0)
  { loop: 63.265, key: 5 }      // 8 먼 우주: 왕의 대결
];
// 새로 만든 효과음을 트는 상자. 표(set)에서 한 줄을 지우면 그 순간은 전 소리로 돌아간다.
// f 파일 이름(여럿이면 앞과 다른 것을 골라 튼다), v 크기, jit 높낮이 흔들기(없으면 3%). 아직 못 받았으면 play가 false라 전 소리가 난다
function makeSfxBank(base, set) {
  const buf = {}, last = {}; let busy = null;
  return {
    set, on: true,
    load(ac) {
      if (busy || !ac) return busy;
      return busy = Promise.all([...new Set(Object.values(set).flatMap(x => x.f))].map(n => fetch(base + n + '.mp3')
        .then(r => { if (!r.ok) throw new Error(n); return r.arrayBuffer(); }).then(b => new Promise((ok, no) => ac.decodeAudioData(b, ok, no)))
        .then(b => { // 파일 앞의 빈 곳은 건너뛰어 누르자마자 나게
          const d = b.getChannelData(0); let top = 0, i = 0; for (let k = 0; k < d.length; k++) top = Math.max(top, Math.abs(d[k]));
          while (i < d.length && Math.abs(d[i]) < top * 0.02) i++; buf[n] = [b, Math.max(0, i / b.sampleRate - 0.002)]; }).catch(() => {})));
    },
    get(n) { return buf[n]; },
    play(ac, out, k, { vol = 1, rate = 1, at = 0, i = null } = {}) {
      const s = this.on && set[k]; if (!s || !ac) return false;
      let q = i == null ? Math.random() * s.f.length | 0 : Math.min(i, s.f.length - 1);
      if (i == null && s.f.length > 1 && q === last[k]) q = (q + 1) % s.f.length;
      const b = buf[s.f[q]]; if (!b) return false; last[k] = q;
      const n = ac.createBufferSource(), g = ac.createGain(), j = s.jit ?? 0.03; n.buffer = b[0]; n.playbackRate.value = rate * (1 - j + Math.random() * j * 2); g.gain.value = (s.v ?? 1) * vol;
      n.connect(g); g.connect(out); n.start(ac.currentTime + at, b[1]); return n;
    },
  };
}
// 새 효과음(12/31). 한 줄을 지우면 그 순간은 전 소리로
const NEW = makeSfxBank('snd/new/', {
  fold: { f: ['fold-1', 'fold-2', 'fold-3', 'fold-4'], v: 0.45 }, // 단추 누름: 종이 접기
  graze: { f: ['swing-1'], v: 0.75 },   // 아슬아슬하게 비킴
  flutter: { f: ['flutter'], v: 1.3 }, // 방패가 막아 줌: 종이 날개가 파르르
  fly: { f: ['fly'], v: 1 }          // 바람 타고 돌진
});
const Snd = {
  ac: null, sfx: true, bgm: true, buf: {}, rips: [], last: {}, song: {}, cur: null, ti: 0, want: 0, key: 0, PRE: .2,
  start() {
    if (this.ac) return this.wake();
    const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
    this.side(); const ac = this.ac = new A(), G = v => { const g = ac.createGain(); g.gain.value = v; return g };
    this.lim = ac.createDynamicsCompressor(); this.lim.threshold.value = -10; this.lim.ratio.value = 6; this.lim.attack.value = .002; this.lim.release.value = .12; this.lim.connect(ac.destination);
    this.out = G(this.sfx ? .9 : 0); this.out.connect(this.lim);
    // 음악 길: 크기 → 낮춤(맞을 때) → 저역 거름
    this.mv = G(this.bgm ? .5 : 0); this.duck = G(1); this.lp = ac.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 18000; this.duck.connect(this.lp).connect(this.mv).connect(this.lim);
    const n = ac.sampleRate, b = this.noise = ac.createBuffer(1, n, n), d = b.getChannelData(0); for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    // 종이 찢어지는 소리: 알갱이가 고르지 않은 잡음을 네 벌 만들어 번갈아 쓴다
    this.rips = [.006, .009, .004, .012].map(p => { const r = ac.createBuffer(1, n * .5 | 0, n), e = r.getChannelData(0); let g = 0; for (let i = 0; i < e.length; i++) { if (Math.random() < p) g = .4 + Math.random() * .6; g *= .994; e[i] = (Math.random() * 2 - 1) * g } return r }); this.rip = this.rips[0];
    for (const k of ['boom', 'bolt', 'slam', 'charge', 'swing', 'arrow', 'heal']) fetch('snd/' + k + '.mp3').then(r => r.arrayBuffer()).then(a => new Promise((ok, no) => ac.decodeAudioData(a, ok, no))).then(x => { this.buf[k] = x }).catch(() => {});
    NEW.load(ac); this.wake(); this.play(this.want);
  },
  // 아이폰은 전화나 다른 앱 뒤에 소리가 멈춘 채로 남는다. 돌아올 때와 누를 때마다 깨운다
  wake() { const ac = this.ac; if (ac && ac.state !== 'running' && !document.hidden) { const p = ac.resume(); if (p) p.catch(() => {}) } },
  sleep(v) { const ac = this.ac; if (!ac) return; if (v) { const p = ac.suspend(); if (p) p.catch(() => {}) } else this.wake() },
  // 아이폰 무음 스위치가 켜져 있어도 들리게 한다. 음악과 소리를 다 끄면 다른 앱 소리를 막지 않는다
  side() { try { if (navigator.audioSession) navigator.audioSession.type = this.sfx || this.bgm ? 'playback' : 'ambient' } catch (e) {} },
  set(sfx, bgm) { this.sfx = !!sfx; this.bgm = !!bgm; this.side(); if (!this.ac) return; const t = this.ac.currentTime; this.out.gain.setTargetAtTime(sfx ? .9 : 0, t, .02); this.mv.gain.setTargetAtTime(bgm ? .5 : 0, t, .05) },
  // 모드: 메뉴는 살짝 먹먹하게(0), 놀이는 그대로(1), 보스는 조금 빠르게(2). i 를 주면 그 판의 곡으로 바꾼다
  play(mode, i = this.ti) {
    this.want = mode; this.ti = i; const ac = this.ac; if (!ac) return; const t = ac.currentTime;
    this.lp.frequency.setTargetAtTime(mode ? 18000 : 2400, t, .25); this.duck.gain.cancelScheduledValues(t); this.duck.gain.setTargetAtTime(mode ? 1 : .75, t, .25);
    this.turn(); if (this.cur) this.cur.s.playbackRate.setTargetAtTime(mode === 2 ? 1.08 : 1, t, .3);
  },
  // 곡 바꾸기: 새 곡이 준비되면 앞 곡을 줄이며 넘어간다. 준비되기 전까지는 앞 곡이 이어진다
  turn() {
    const ac = this.ac, i = this.ti, c = this.cur; if (c && c.i === i) return; const b = this.song[i]; if (!b) return this.load(i);
    const t = ac.currentTime, s = ac.createBufferSource(), g = ac.createGain(); s.buffer = b; s.loop = true; s.loopStart = this.PRE; s.loopEnd = this.PRE + SONGS[i].loop;
    g.gain.setValueAtTime(c ? .0001 : 1, t); if (c) { g.gain.linearRampToValueAtTime(1, t + .35); c.g.gain.setTargetAtTime(0, t, .16); c.s.stop(t + 1.2) }
    s.playbackRate.value = this.want === 2 ? 1.08 : 1; s.connect(g).connect(this.duck); s.start(t, this.PRE); this.cur = { i, s, g }; this.key = SONGS[i].key;
    for (const k in this.song) if (+k !== i && +k !== i + 1) delete this.song[k]; // 푼 곡은 크다. 지금 곡과 다음 곡만 들고 있는다
  },
  load(i, again = 0) {
    if (!this.ac || !SONGS[i] || this.song[i] || (this.busy ||= {})[i]) return; this.busy[i] = 1;
    fetch(`snd/m${i + 1}.mp3`).then(r => { if (!r.ok) throw 0; return r.arrayBuffer() }).then(a => new Promise((ok, no) => this.ac.decodeAudioData(a, ok, no)))
      .then(x => { this.busy[i] = 0; this.song[i] = x; if (this.ti === i) this.play(this.want) }).catch(() => { this.busy[i] = 0; if (again < 3) setTimeout(() => this.load(i, again + 1), 1500 * (again + 1)) });
  },
  dip(g = .32, d = .4) { const ac = this.ac; if (!ac) return; const t = ac.currentTime, p = this.duck.gain; p.cancelScheduledValues(t); p.setTargetAtTime(g, t, .012); p.setTargetAtTime(this.want ? 1 : .75, t + d, .12) },
  live() { return !!this.cur && !!this.ac && this.ac.state === 'running' },
  // 너무 자주 나는 소리는 줄인다
  ok(k, gap) { if (!this.ac) return false; const t = this.ac.currentTime; if (t - (this.last[k] ?? -9) < gap) return false; this.last[k] = t; return true },
  rec(k, g, rate = 1, at = 0) { const ac = this.ac, b = this.buf[k]; if (!ac || !b) return; const s = ac.createBufferSource(), a = ac.createGain(); s.buffer = b; s.playbackRate.value = rate; a.gain.value = g; s.connect(a).connect(this.out); s.start(ac.currentTime + at) },
  tone(f, d, g, type = 'triangle', to = f, at = 0) {
    const ac = this.ac; if (!ac) return; const t = ac.currentTime + at, o = ac.createOscillator(), a = ac.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + d);
    a.gain.setValueAtTime(.0008, t); a.gain.exponentialRampToValueAtTime(g, t + .004); a.gain.exponentialRampToValueAtTime(.0008, t + d); o.connect(a).connect(this.out); o.start(t); o.stop(t + d + .02);
  },
  hiss(d, g, f, to = f, q = .8, buf, rate = 1, at = 0) {
    const ac = this.ac; if (!ac) return; const t = ac.currentTime + at, s = ac.createBufferSource(), l = ac.createBiquadFilter(), a = ac.createGain();
    s.buffer = buf || this.noise; s.playbackRate.value = rate; l.type = 'bandpass'; l.Q.value = q;
    l.frequency.setValueAtTime(f, t); l.frequency.exponentialRampToValueAtTime(to, t + d);
    a.gain.setValueAtTime(g, t); a.gain.exponentialRampToValueAtTime(.0008, t + d); s.connect(l).connect(a).connect(this.out); s.start(t, buf ? 0 : Math.random() * .5, d);
  },
  note(i) { return 392 * 2 ** (([0, 2, 4, 7, 9][i % 5] + this.key) / 12 + Math.floor(i / 5)) },
  run(a, d, g, type, gap = .06) { a.forEach((n, i) => this.tone(this.note(n), d, g, type, undefined, i * gap)) },
  // 내 쪽
  shot() { if (!this.ok('shot', .09)) return; this.hiss(.04, .05, 4600 + Math.random() * 900, 2600, 1.4); this.tone(210, .05, .075, 'sine', 95) },
  close() { if (this.ok('close', .2)) { this.rec('slam', .5, .9); this.tone(150, .22, .6, 'sine', 42); this.hiss(.14, .4, 3400, 700, .5, this.rips[3], 1.3) } },
  fire(k) { if (!this.ok('f' + k, .12)) return;
    if (k === 'fan') { this.hiss(.16, .2, 1400, 5200, 1.1) } if (k === 'ddak') { this.rec('swing', .4, .7); this.tone(180, .1, .22, 'sine', 80) } if (k === 'boom') { for (let i = 0; i < 4; i++) this.hiss(.06, .13 - i * .02, 1500 + i * 200, 900, 2, null, 1, i * .09) }
    if (k === 'rocket') { this.hiss(.34, .2, 900, 3600, 1.6); this.tone(420, .3, .05, 'sawtooth', 1200) } if (k === 'bolt') { this.rec('bolt', .3, 1.5 + Math.random() * .2); this.hiss(.09, .3, 6200, 2400, 1); this.tone(1500, .08, .08, 'square', 220) } },
  beam() { if (this.ok('beam', .1)) { this.tone(784 + Math.random() * 30, .12, .035, 'sine'); this.hiss(.1, .05, 5200, 4600, 3) } },
  // 적
  hit(heavy) { if (!this.ok('hit', .075)) return; this.hiss(.05, .16, 2600 + Math.random() * 900, 1300, .7, this.rips[Math.random() * 4 | 0], 1.6); this.tone(heavy ? 170 : 260, .05, heavy ? .16 : .1, 'sine', heavy ? 90 : 130) },
  crack() { if (!this.ok('crack', .05)) return; this.hiss(.03, .3, 3800, 3800, 1); this.hiss(.1, .36, 3200, 420, .8, this.rips[1], 1.8) },
  pop(combo, big) {
    if (!this.ok('pop', .035)) return; const c = Math.min(14, combo), v = .94 + Math.random() * .12;
    this.tone((big ? 230 : 290) * v, big ? .2 : .13, big ? .5 : .36, 'sine', big ? 60 : 80); this.hiss(big ? .32 : .18, big ? .6 : .42, 2600 * v, 900, .5, this.rips[Math.random() * 4 | 0], v);
    this.tone(this.note(c), .15, .13, 'triangle'); if (big) { this.tone(this.note(c + 2), .22, .11, 'triangle', undefined, .05); this.rec('slam', .32, 1.1 * v) }
  },
  puff() { if (this.ok('puff', .06)) { this.tone(210, .2, .4, 'sine', 60); this.hiss(.22, .4, 1500, 400, .5, this.rips[2], .9); this.run([5, 8], .1, .06, 'square', .05) } },
  boom(big) { if (!this.ok('boom', .1)) return; this.dip(.5, .2); this.rec('boom', big ? .95 : .7, big ? .85 : 1); this.tone(240, .3, .5, 'triangle', 90); this.tone(110, .7, .8, 'sine', 30); this.hiss(.7, .7, 1600, 220, .4, this.rips[2], .6); for (let i = 0; i < 5; i++) this.hiss(.05, .12, 4200, 3200, 2, null, 1, .25 + i * .07 + Math.random() * .04) },
  spit() { if (this.ok('spit', .07)) { this.tone(620, .09, .13, 'square', 260); this.hiss(.07, .14, 1800, 900, 1) } },
  dive() { this.tone(1500, .4, .13, 'sawtooth', 300); this.hiss(.4, .34, 4200, 900, 1) },
  gust() { if (this.ok('gust', .5)) { this.hiss(1, .42, 400, 1500, 1.2); this.hiss(1, .34, 1500, 500, 1.2, null, 1, .6) } },
  warn(k) { if (!this.ok('warn', .06)) return; this.tone(880 + k * 110, .06, .2, 'square'); this.tone(1175 + k * 110, .07, .2, 'square', undefined, .07) },
  charge() { this.rec('charge', .5); for (let i = 0; i < 4; i++) this.tone(988, .07, .16, 'square', undefined, i * .2) },
  strike() { this.rec('bolt', .95); this.hiss(.3, .8, 5200, 300, .5); this.tone(180, .4, .6, 'sawtooth', 40); this.dip(.5, .15) },
  boss() { if (this.want) this.play(2); this.rec('charge', .6, .8); for (let i = 0; i < 3; i++) { this.tone(294, .26, .28, 'sawtooth', 280, i * .38); this.tone(415, .26, .22, 'square', 392, i * .38 + .16) } this.hiss(.8, .5, 300, 1400, .7) },
  // 나에게 생긴 일
  tear() { this.dip(.3, .45); this.hiss(.5, 1, 1800, 500, .4, this.rips[0], .7); this.hiss(.2, .6, 3600, 700, .6, this.rips[3], 1); this.tone(330, .45, .4, 'sawtooth', 70); this.rec('slam', .8) },
  guard() { NEW.play(this.ac, this.out, 'flutter', { at: .06 }); this.tone(1175, .5, .22, 'sine'); this.tone(1760, .4, .12, 'sine'); this.tone(240, .2, .4, 'sine', 90); this.hiss(.2, .3, 3000, 6000, 1.5) },
  graze() { if (this.ok('graze', .1)) { if (!NEW.play(this.ac, this.out, 'graze')) this.hiss(.2, .3, 1200, 6500, 1.4); this.tone(1175, .12, .12, 'sine', 1760) } },
  // 장치마다 다른 세 음
  item(i) { const m = [[0, 2, 4], [4, 0, 5], [7, 9, 7], [2, 5, 2], [0, 5, 10], [9, 7, 5], [5, 7, 10], [4, 7, 4], [1, 3, 6], [5, 9, 12], [10, 7, 10]][i] || [0, 2, 4]; this.run(m.map(n => n + 3), .2, .22, 'triangle', .075); this.run(m.map(n => n + 8), .16, .08, 'sine', .075); this.hiss(.25, .2, 2200, 5200, 1) },
  bell() { for (const [f, g] of [[784, .4], [1568, .2], [2093, .14], [3136, .08]]) this.tone(f, 1.1, g, 'sine'); this.dip(.5, .3) },
  pick(i) { if (!this.ok('pick', .04)) return; const t = this.ac.currentTime; this.pn = t - (this.pt || 0) < 1 ? Math.min(8, (this.pn || 0) + 1) : 0; this.pt = t; this.tone(this.note(6 + this.pn), .07, .09, 'sine') },
  gate() { this.run([3, 5, 7, 10], .18, .16, 'triangle', .055); this.hiss(.3, .3, 1800, 4200, .8, this.rips[1], 1.3) },
  dash() { this.rec('arrow', .5, .7); if (!NEW.play(this.ac, this.out, 'fly')) this.hiss(.9, .6, 500, 5200, .7); this.tone(98, .9, .28, 'sawtooth', 392); this.tone(200, .4, .4, 'sine', 70) },
  over() { this.play(0); this.run([7, 4, 2, 0], .4, .18, 'triangle', .16) },
  stage() { this.run([0, 4, 7, 10], .3, .14, 'triangle', .08) },
  win() { this.play(1); this.load(this.ti + 1); this.run([0, 2, 4, 5, 7, 9, 10], .26, .2, 'triangle', .1); this.run([5, 7, 10], .9, .13, 'sine', 0); this.rec('heal', .5, 1, .3) },
  star(i) { this.run([5 + i * 2, 10 + i * 2], .3, .22, 'triangle', .07); this.hiss(.12, .25, 5200, 7000, 2) },
  tap() { this.start(); if (NEW.play(this.ac, this.out, 'fold')) return; this.hiss(.05, .3, 2600, 1300, .8, this.rips[1], 1.5); this.tone(520, .06, .1, 'triangle', 700) }
};
