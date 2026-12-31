// 풍경인 줄 알았던 대장: 마을 배경 한 장이 대장이 되고, 맞춘 줄이 이불이 되어 덮는다
// 마을마다 그림 세 장(풍경, 눈 뜬 대장, 이불 덮고 잠든 대장)과 얼굴 자리
(function (root) {
  const el = document.createElement('div'); el.id = 'hill'; el.innerHTML = '<div class="mv"><i class="rf"></i><i class="h1"></i><i class="h2"></i><i class="lid"></i><i class="h3"></i><img class="walk" alt=""></div>';
  const mv = el.firstChild, q = s => el.querySelector(s); let ih = 0, iw = 0, vh = 0, up = 0, awake = false, tired = 0, tm = 0, seq = [];
  // eye·chin: 눈과 턱의 높이, x: 얼굴 가운데, lid: 감은 눈을 오려 낼 타원들 [가로 반지름, 세로 반지름, x, y](%), walk: 친구가 걷는 자리
  // ok: 그림 세 장이 들어온 마을만 켠다. 나머지는 원래 배경과 대장 그림을 쓴다
  const LAND = {
    snow: { ok: 1, f: 'hill', eye: .705, chin: .845, x: .35, lid: [[19, 5.2, 34.5, 70.4]], walk: [24, 56], say: '언덕이 아니었어!' },
    button: { ok: 1, f: 'v_button_', eye: .722, chin: .84, x: .365, lid: [[19, 4.6, 35.5, 72]], walk: [30, 54], say: '숲이 아니었어!' },
    lake: { ok: 1, f: 'v_lake_', eye: .713, chin: .83, x: .36, lid: [[6, 4.2, 24.8, 72], [6, 4.2, 45.3, 70.5]], walk: [33, 52.5], say: '얼음산이 아니었어!' },
    nest: { ok: 1, f: 'v_nest_', eye: .768, chin: .86, x: .375, lid: [[7.5, 4.2, 26, 76.3], [7.5, 4.2, 48.5, 76]], walk: [25, 51.7], say: '나무가 아니었어!' },
    star: { ok: 1, f: 'v_star_', eye: .757, chin: .845, x: .5, lid: [[7.5, 4, 16.3, 75.5], [7.5, 4, 84, 75.5]], walk: [33, 53.5], say: '별동산이 아니었어!' }
  };
  let G = LAND.snow, cur = ''; const src = (id, n) => `img/${LAND[id].f}${n}.jpg`;
  function paint(id) { if (id === cur) return; cur = id; G = LAND[id]; [['.rf', 1], ['.h1', 1], ['.h2', 2], ['.h3', 3], ['.lid', 3]].forEach(([c, n]) => { q(c).style.backgroundImage = `url(${src(id, n)})`; }); const m = G.lid.map(([a, b, x, y]) => `radial-gradient(ellipse ${a}% ${b}% at ${x}% ${y}%,#000 82%,transparent)`).join(','); q('.lid').style.webkitMask = q('.lid').style.mask = m; q('.walk').style.left = G.walk[0] + '%'; q('.walk').style.top = G.walk[1] + '%'; }
  const sh = t => { q('.h3').style.cssText = t + `;background-image:url(${src(cur || 'snow', 3)})`; };
  const later = (f, ms) => seq.push(setTimeout(f, ms));
  function size(w, h) { vh = h; ih = Math.max(h, w * 1.778); iw = ih / 1.778; mv.style.cssText = `width:${iw}px;height:${ih}px;margin-left:${-iw / 2}px`; move(up); }
  function move(u) { up = Math.round(Math.max(0, Math.min(ih * .46, u))); mv.style.transform = `translateY(${-up}px)`; }
  function blink() { clearTimeout(tm); if (!awake) return; el.classList.add('shut'); tm = setTimeout(() => { el.classList.remove('shut'); tm = setTimeout(blink, 2600 - tired * 1500 + Math.random() * 1200); }, 150 + tired * 1300); }
  const H = {
    el, has: id => !!LAND[id].ok, get say() { return G.say; }, on(v, id = 'snow') { el.classList.toggle('on', v); if (v) paint(id); }, size,
    calm(hero) { seq.forEach(clearTimeout); seq = []; clearTimeout(tm); awake = false; tired = 0; el.classList.remove('up', 'shut', 'done', 'hop'); sh(''); q('.walk').src = hero; move(0); },
    wake(y, f) { later(() => H.look(y), 300); later(() => { awake = true; el.classList.add('up'); H.hop(); f(); blink(); }, 1100); },
    peek(y, f) { if (awake) return; H.look(y); el.classList.add('up', 'peek'); clearTimeout(tm); tm = setTimeout(() => { el.classList.remove('up', 'peek'); if (!awake) move(0); f(); }, 1900); },
    get awake() { return awake; }, tired(p) { tired = p; },
    look(top) { move(ih * G.chin - (ih - vh) - top); },     // 턱이 쌓인 천 바로 위에 오게
    hop() { el.classList.remove('hop'); void el.offsetWidth; el.classList.add('hop'); },
    face() { return { x: innerWidth / 2 + iw * (G.x - .36), y: ih * (G.eye + .06) - (ih - vh) - up }; },
    cover(p) { const a = 108 - 62 * p; sh(`opacity:1;transition:none;clip-path:polygon(0 ${a}%,55% ${a - 9}%,75% ${a - 26}%,100% ${a - 32}%,100% 100%,0 100%)`); },
    bed() { awake = false; clearTimeout(tm); move(0); }, sleep() { sh('opacity:1;clip-path:none;transition:none'); el.classList.add('done'); }
  };
  root.Hill = H;
})(window);
