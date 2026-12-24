// 소리는 모두 코드로 만든다(종이 = 짧은 잡음 알갱이, 맞힘 = 낮은 쿵 + 오르는 5음계)
const Snd = {
  ac: null, on: true, t: 0, step: 0, mood: 0,
  start() {
    if (this.ac) { this.ac.resume(); return }
    const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
    const ac = this.ac = new A();
    this.out = ac.createDynamicsCompressor(); this.out.threshold.value = -14; this.out.ratio.value = 5;
    this.vol = ac.createGain(); this.vol.gain.value = this.on ? .8 : 0; this.out.connect(this.vol).connect(ac.destination);
    this.mus = ac.createGain(); this.mus.gain.value = .34; this.mus.connect(this.out);
    const n = ac.sampleRate, b = this.noise = ac.createBuffer(1, n, n), d = b.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
    // 찢어지는 종이: 고르지 않은 알갱이를 이어 붙인 잡음
    const r = this.rip = ac.createBuffer(1, n * .5 | 0, n), e = r.getChannelData(0); let g = 0;
    for (let i = 0; i < e.length; i++) { if (Math.random() < .006) g = .4 + Math.random() * .6; g *= .994; e[i] = (Math.random() * 2 - 1) * g }
    this.t = ac.currentTime + .1;
  },
  mute(v) { this.on = !v; if (this.vol) this.vol.gain.value = v ? 0 : .8 },
  tone(f, d, g, type = 'triangle', to = f, at = 0, dst) {
    const ac = this.ac; if (!ac) return; const t = ac.currentTime + at, o = ac.createOscillator(), a = ac.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + d);
    a.gain.setValueAtTime(g, t); a.gain.exponentialRampToValueAtTime(.0008, t + d); o.connect(a).connect(dst || this.out); o.start(t); o.stop(t + d);
  },
  hiss(d, g, f, to = f, q = .8, buf, rate = 1, at = 0) {
    const ac = this.ac; if (!ac) return; const t = ac.currentTime + at, s = ac.createBufferSource(), l = ac.createBiquadFilter(), a = ac.createGain();
    s.buffer = buf || this.noise; s.playbackRate.value = rate; l.type = 'bandpass'; l.Q.value = q;
    l.frequency.setValueAtTime(f, t); l.frequency.exponentialRampToValueAtTime(to, t + d);
    a.gain.setValueAtTime(g, t); a.gain.exponentialRampToValueAtTime(.0008, t + d); s.connect(l).connect(a).connect(this.out); s.start(t, buf ? 0 : Math.random() * .5, d);
  },
  note: i => 392 * 2 ** ([0, 2, 4, 7, 9][i % 5] / 12 + Math.floor(i / 5)),
  shot() { this.hiss(.045, .06, 5200, 2600, 1.2); this.tone(190, .05, .07, 'sine', 90) },
  hit(heavy) { this.hiss(.055, .22, 2600 + Math.random() * 900, 1300, .7, this.rip, 1.6); this.tone(heavy ? 150 : 250, .06, heavy ? .26 : .16, 'sine', heavy ? 60 : 110) },
  boom() { this.tone(110, .7, 1, 'sine', 28); this.tone(62, .5, .6, 'square', 30); this.hiss(.7, 1, 1600, 220, .4, this.rip, .6); this.hiss(.5, .6, 700, 120, .5) },
  dive() { this.tone(1500, .4, .13, 'sawtooth', 300); this.hiss(.4, .3, 4200, 900, 1) },
  spit() { this.tone(520, .09, .16, 'square', 210); this.hiss(.08, .2, 1800, 900, 1) },
  gust() { this.hiss(1, .5, 400, 1500, 1.2); this.hiss(1, .4, 1500, 500, 1.2, null, 1, .6) },
  pop(combo, big) {
    this.tone(big ? 150 : 190, big ? .24 : .16, big ? .75 : .55, 'sine', 40);
    this.hiss(big ? .34 : .18, big ? .75 : .5, 2400, 900, .5, this.rip, .9 + Math.random() * .3);
    this.tone(this.note(Math.min(14, combo)), .16, .15, 'triangle');
    if (big) this.tone(this.note(Math.min(14, combo) + 2), .22, .12, 'triangle', undefined, .05);
  },
  graze() { this.hiss(.2, .35, 1200, 6500, 1.4); this.tone(1175, .12, .1, 'sine', 1760) },
  warn(k) { this.tone(740 + k * 90, .07, .09, 'square') },
  pick(i) { this.tone(this.note(7 + i % 5), .1, .1, 'sine') },
  gate() { [0, 2, 4, 7].forEach((n, i) => this.tone(this.note(n + 3), .18, .15, 'triangle', undefined, i * .055)); this.hiss(.3, .3, 1800, 4200, .8, this.rip, 1.3) },
  dash() { this.hiss(.9, .7, 500, 5200, .7); this.tone(98, .9, .4, 'sawtooth', 392); this.tone(65, .5, .6, 'sine', 40) },
  tear() { this.hiss(.5, 1, 1800, 500, .4, this.rip, .7); this.tone(220, .5, .35, 'sawtooth', 55) },
  over() { [7, 4, 2, 0].forEach((n, i) => this.tone(this.note(n), .4, .16, 'triangle', undefined, i * .16)) },
  stage() { [0, 4, 7, 10].forEach((n, i) => this.tone(this.note(n), .3, .13, 'triangle', undefined, i * .08)) },
  // 배경음: 16분음 순서기. 높이 올라갈수록 악기가 하나씩 더해진다
  music(level, fast) {
    const ac = this.ac; if (!ac || !this.on) return; const sp = 60 / (fast ? 156 : 132) / 4;
    if (this.t < ac.currentTime - .3) this.t = ac.currentTime + .05;
    while (this.t < ac.currentTime + .12) {
      const s = this.step++, at = this.t - ac.currentTime, bar = (s >> 4) % 4, i = s % 16, root = [147, 175, 131, 196][bar], M = this.mus;
      if (i % 4 === 0) this.tone(150, .13, .8, 'sine', 45, at, M);
      if (level > 0 && i % 8 === 4) this.hiss(.12, .13, 1900, 1200, .6, null, 1, at);
      if (level > 0 && i % 2) this.hiss(.03, .045, 8500, 8500, 1, null, 1, at);
      if ([0, 3, 6, 8, 11, 14].includes(i)) this.tone(root / 2, .14, .55, 'sawtooth', root / 2, at, M);
      if (level > 1 && i % 2 === 0) this.tone(root * [2, 3, 4, 3, 5, 4, 3, 4][i / 2] * (i % 4 ? 1 : 1), .11, .2, 'square', undefined, at, M);
      if (level > 2 && [0, 6, 10, 12].includes(i)) this.tone(root * [4, 5, 6, 8][(i + bar) % 4], .24, .28, 'triangle', undefined, at, M);
      this.t += sp;
    }
  }
};
