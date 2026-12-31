// 소리: 파일이 있으면 파일, 없으면 코드로 만든 소리. 둘을 겹쳐 두툼하게.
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
(function (root) {
  // 새 효과음(12/31). 한 줄을 지우면 그 순간은 전 소리로
  const NEW = makeSfxBank('snd/new/', {
    snip: { f: ['snip-1', 'snip-2', 'snip-3', 'snip-4'], v: 1.8 }, // 두루미 가위
    button: { f: ['button-1', 'button-2', 'button-3'], v: 1 },   // 단추 달기
    pat: { f: ['pat-1'], v: 1 },                                 // 솜이 내려앉아 톡
    pat3: { f: ['pat-2'], v: 1 },                                // 이불로 감싸 토닥토닥
  });
  const fresh = (k, o) => !!ac && on.sfx && NEW.play(ac, sfxG, k, o);
  let ac, sfxG, musG, comp, buf = {}, cur = null, want = null, on = { sfx: true, music: true }; const V = root.KKSND || {};
  const FILES = { land: 1, slam: 1, flick: 1, squeeze: 1, burst: 1, stitch: 1, snip: 1, steam: 1, ice: 1, tap: 1, yarn: 1, wind: 1 };
  function init() {
    if (ac) { if (ac.state !== 'running') ac.resume(); return; } const C = root.AudioContext || root.webkitAudioContext; if (!C) return; ac = new C(); comp = ac.createDynamicsCompressor(); comp.threshold.value = -12; comp.ratio.value = 5; comp.connect(ac.destination); sfxG = ac.createGain(); musG = ac.createGain(); sfxG.connect(comp); musG.connect(comp); apply(); ac.resume();
    for (const n in FILES) load('s_' + n); NEW.load(ac); if (want) music(want);
  }
  function apply() { if (!ac) return; sfxG.gain.value = on.sfx ? .9 : 0; musG.gain.setTargetAtTime(on.music ? .5 : 0, ac.currentTime, .05); }
  const wait = {}; function load(n) { return wait[n] || (wait[n] = fetch('snd/' + n + '.mp3').then(r => { if (!r.ok) throw 0; return r.arrayBuffer(); }).then(b => new Promise((ok, no) => ac.decodeAudioData(b, ok, no))).then(b => buf[n] = b).catch(() => null)); }
  function play(n, { rate = 1, vol = 1, at = 0 } = {}) { if (!ac || !on.sfx) return; const b = buf['s_' + n]; if (!b) return; const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g).connect(sfxG); s.start(ac.currentTime + at); return { stop() { try { g.gain.setTargetAtTime(0, ac.currentTime, .03); s.stop(ac.currentTime + .15); } catch (e) {} } }; }
  function tone(f, { type = 'triangle', d = .18, vol = .25, at = 0, to = 0, a = .004 } = {}) { if (!ac || !on.sfx) return; const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + at; o.type = type; o.frequency.setValueAtTime(f, t); if (to) o.frequency.exponentialRampToValueAtTime(to, t + d); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + a); g.gain.exponentialRampToValueAtTime(.0008, t + d); o.connect(g).connect(sfxG); o.start(t); o.stop(t + d + .02); }
  function noise({ d = .12, vol = .2, f = 900, q = .8, at = 0, to = 0 } = {}) { if (!ac || !on.sfx) return; const n = Math.floor(ac.sampleRate * d), b = ac.createBuffer(1, n, ac.sampleRate), x = b.getChannelData(0); for (let i = 0; i < n; i++) x[i] = (Math.random() * 2 - 1) * (1 - i / n) ** 2; const s = ac.createBufferSource(), fl = ac.createBiquadFilter(), g = ac.createGain(), t = ac.currentTime + at; s.buffer = b; fl.type = 'bandpass'; fl.frequency.setValueAtTime(f, t); if (to) fl.frequency.exponentialRampToValueAtTime(to, t + d); fl.Q.value = q; g.gain.value = vol; s.connect(fl).connect(g).connect(sfxG); s.start(t); }
  const P = [0, 2, 4, 7, 9], note = (i, b = 392) => b * 2 ** ((P[((i % 5) + 5) % 5] + 12 * Math.floor(i / 5)) / 12);
  const bell = (i, at = 0, vol = .2) => { tone(note(i), { d: .55, vol, at }); tone(note(i) * 3.01, { type: 'sine', d: .22, vol: vol * .28, at }); };
  let hum = null;
  const S = {
    move() { tone(300, { type: 'sine', d: .045, vol: .09, to: 380 }); noise({ d: .03, vol: .07, f: 2600 }); },
    rotate() { play('flick', { rate: .95 + Math.random() * .2, vol: .42 }); tone(480, { type: 'sine', d: .07, vol: .09, to: 760 }); },
    bump() { tone(150, { type: 'sine', d: .06, vol: .14, to: 110 }); },
    lock(p) { if (p > 3) { play('slam', { rate: .92 + Math.random() * .12, vol: .95 }); tone(110, { type: 'sine', d: .16, vol: .5, to: 46 }); noise({ d: .1, vol: .16, f: 500 }); } else { play('land', { rate: .95 + Math.random() * .2, vol: .7 }); tone(150, { type: 'sine', d: .1, vol: .26, to: 70 }); } },
    snug(n) { bell(Math.min(12, 1 + n), .02, .2); tone(1400, { type: 'sine', d: .05, vol: .1, to: 2100 }); if (n % 5 === 0) [3, 5, 7].forEach((k, i) => bell(k, .08 + i * .06, .18)); }, strain(n) { tone(120 + n * 34, { type: 'triangle', d: .09, vol: .14 + n * .02, to: 150 + n * 44 }); noise({ d: .05, vol: .05 + n * .012, f: 900 + n * 260, q: 2 }); },
    bank(n) { for (let i = 0; i < 6; i++) { noise({ d: .035, vol: .15, f: 2400 + i * 160, q: 3, at: i * .045 }); tone(880 + i * 50, { type: 'square', d: .02, vol: .025, at: i * .045 }); } play('stitch', { rate: 1 + n * .05, vol: .6 }); bell(n - 1, 0, .24); bell(n + 1, .07, .16); },
    // 줄 터지기: 칸마다 한 음씩 오르고, 줄이 많을수록 낮은 울림과 화음이 붙는다
    pop(i, k = 0) { tone(note(Math.min(22, i + k)), { d: .13, vol: .15 }); noise({ d: .05, vol: .16, f: 1500 + i * 130, q: 1.2 }); }, clear(n, combo) { play('burst', { rate: 1.2 - Math.min(.4, n * .08), vol: .6 + Math.min(.4, n * .1) }); tone(130 - n * 12, { type: 'sine', d: .14 + n * .06, vol: .3 + Math.min(4, n) * .09, to: 40 }); const c = Math.min(8, combo - 1); [0, 2, 4, 7].slice(0, n).forEach((k, i) => bell(k + c, .1 + i * .035, .2)); if (n > 3) { play('slam', { rate: .62, vol: 1, at: .12 }); tone(58, { type: 'sine', d: .7, vol: .8, to: 26, at: .12 }); [0, 2, 4, 5, 7, 9].forEach((k, i) => bell(k + 3, .3 + i * .05, .2)); } },
    blast(k) { if (k === 'b') { play('burst', { rate: .8, vol: .9 }); tone(90, { type: 'sine', d: .3, vol: .6, to: 32 }); } else if (k === 'r') { tone(240, { type: 'sawtooth', d: .3, vol: .1, to: 1900 }); noise({ d: .34, vol: .25, f: 600, to: 5200, q: .7 }); } else for (let i = 0; i < 9; i++) bell(2 + i, i * .035, .15); },
    wrap() { fresh('pat3'); bell(5, 0, .14); bell(8, .07, .14); }, fever() { play('steam', { vol: .5, rate: 1.5 }); for (let i = 0; i < 8; i++) bell(i, i * .045, .2); tone(80, { type: 'sine', d: .6, vol: .6, to: 160 }); }, count(n) { bell(Math.min(16, n + 2), 0, .24); },
    press() { hum = play('squeeze', { vol: .8 }); },
    hush() { if (hum) { hum.stop(); hum = null; } }, release(n, perfect, chain) { if (hum) { hum.stop(); hum = null; } play('burst', { rate: 1.12 - Math.min(.32, n * .06), vol: 1 }); play('slam', { rate: .8, vol: .8 }); tone(95, { type: 'sine', d: .32, vol: .6, to: 34 }); noise({ d: .35 + n * .05, vol: .2 + n * .03, f: 700, to: 3800, q: .5 }); if (n > 2) { tone(62, { type: 'sine', d: .55, vol: .7, to: 28 }); play('burst', { rate: .7, vol: .8, at: .05 }); [0, 2, 4, 7].forEach((k, i) => bell(k + n, .2 + i * .05, .2)); } for (let i = 0; i < n + 1; i++) bell(i + (chain - 1) * 2, .05 + i * .07, .22); if (perfect) for (let i = 0; i < 6; i++) bell(5 + i, .16 + i * .045, .13); },
    btn() { if (!fresh('button')) play('tap', { rate: 1.2, vol: .6 }); bell(6); bell(8, .08); }, ice() { play('ice', { vol: .75 }); }, nest() { [4, 6, 8, 9].forEach((n, i) => bell(n, i * .09, .18)); },
    ready() { [2, 4, 7].forEach((n, i) => bell(n, i * .08, .18)); }, hold() { play('flick', { rate: .72, vol: .5 }); tone(620, { type: 'sine', d: .1, vol: .1, to: 340 }); },
    no() { tone(190, { type: 'square', d: .07, vol: .05 }); tone(150, { type: 'square', d: .09, vol: .05, at: .08 }); },
    skill(h) { if (h === 'heron' && fresh('snip', { i: 0 })) { [.13, .27, .4].forEach((at, i) => fresh('snip', { at, i: i + 1 })); return; } play({ sheep: 'land', heron: 'snip', dragon: 'steam', cat: 'yarn' }[h], { vol: 1, rate: h === 'sheep' ? .7 : 1 }); if (h === 'sheep') [0, 2, 4, 5].forEach((n, i) => bell(n, i * .06, .16)); if (h === 'dragon') tone(80, { type: 'sine', d: .4, vol: .6, to: 32 }); },
    attack() { play('wind', { vol: .85 }); tone(330, { type: 'sawtooth', d: .4, vol: .05, to: 120 }); }, wind() { play('wind', { vol: .4, rate: 1.3 }); }, hurt(n) { tone(520, { type: 'square', d: .22, vol: .07, to: 190 }); tone(700, { type: 'triangle', d: .3, vol: .16, to: 240, at: .03 }); },
    cotton() { play('yarn', { rate: 1.25, vol: .7 }); noise({ d: .22, vol: .16, f: 600, to: 2600, q: .6 }); }, puff(i) { if (!fresh('pat', { rate: 1 + i * .04 })) play('land', { rate: 1.25 + i * .06, vol: .5 }); bell(3 + i, 0, .22); play('stitch', { rate: 1.5, vol: .25, at: .06 }); },
    ding() { bell(7, 0, .2); }, tapSoft() { if (!fresh('pat', { vol: .8 })) play('land', { rate: 1.35, vol: .4 }); }, yawn() { tone(430, { type: 'sine', d: .8, vol: .13, to: 210, a: .15 }); tone(436, { type: 'triangle', d: .8, vol: .05, to: 214, a: .15 }); },
    tap() { play('tap', { vol: .55 }); tone(560, { type: 'sine', d: .06, vol: .12, to: 700 }); }, star(i) { bell(4 + i * 2, 0, .3); bell(6 + i * 2, .08, .2); play('land', { rate: 1.3, vol: .5 }); }, rescue() { play('steam', { vol: .6, rate: 1.4 }); [0, 1, 2, 4, 5].forEach((n, i) => bell(n, i * .06)); },
    over() { [4, 3, 1, 0].forEach((n, i) => tone(note(n, 262), { d: .5, vol: .2, at: i * .16 })); },
    win() { if (buf.m_win) { const s = ac.createBufferSource(); s.buffer = buf.m_win; s.connect(sfxG); s.start(); } else [0, 2, 4, 5, 7, 9].forEach((n, i) => bell(n, i * .1, .26)); }
  };
  function stopMusic(f = .5) { if (cur && ac) { const c = cur; c.g.gain.setTargetAtTime(0, ac.currentTime, f / 3); try { c.s.stop(ac.currentTime + f * 2); } catch (e) {} cur = null; } }
  async function music(n) { want = n; if (!ac) return; if (cur && cur.n === n) return; stopMusic(); if (!n) return; const b = await load('m_' + n); if (!b || want !== n || (cur && cur.n === n)) return; stopMusic(); const s = ac.createBufferSource(), g = ac.createGain(); s.buffer = b; s.loop = true; const L = V[n] || 0; if (L) { s.loopStart = .25; s.loopEnd = Math.min(b.duration, .25 + L); } g.gain.value = 0; g.gain.setTargetAtTime(1, ac.currentTime, .25); s.connect(g).connect(musG); s.start(0, L ? .25 : 0); cur = { n, s, g }; }
  function tempo(r) { if (cur && ac) cur.s.playbackRate.setTargetAtTime(r, ac.currentTime, .3); }
  function duck(v) { if (musG && on.music) musG.gain.setTargetAtTime(.5 * v, ac.currentTime, .06); }
  document.addEventListener('visibilitychange', () => { if (!ac) return; document.hidden ? ac.suspend() : ac.resume(); });
  root.Snd = { init, S, music, tempo, duck, on, apply, loadWin: () => load('m_win'), live: () => !!cur && !!ac && ac.state === 'running' };
})(window);
