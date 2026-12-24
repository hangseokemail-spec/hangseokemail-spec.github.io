'use strict';
// 메뉴와 결과 창. 화면은 세로만 쓴다
const UI = (() => {
  const $ = s => document.querySelector(s), box = $('#ui'), pz = $('#pz'), turn = $('#turn');
  const phone = matchMedia('(pointer:coarse)').matches, ART = { cloud: 'bossC', pin: 'bossP', dragon: 'boss', whale: 'bossW' };
  let paused = false, view = '', askAgain = 0;
  const show = (name, html) => { view = name; box.className = name; box.innerHTML = html; box.hidden = !name; pz.hidden = !!name };
  const stars = (n, big) => `<span class="st${big ? ' big' : ''}">${[0, 1, 2].map(i => `<img src="art/it_star.webp" alt="" class="${i < n ? 'on' : ''}" style="--i:${i}">`).join('')}</span>`;
  const diffs = () => `<div class="df" role="radiogroup" aria-label="난이도">${Game.DIFF.map((d, i) => `<button data-d="${i}" class="${i === Game.save.d ? 'on' : ''}" role="radio" aria-checked="${i === Game.save.d}">${d.name}</button>`).join('')}</div>`;
  // 소리 단추: 음표는 음악, 스피커는 효과음, 별은 번쩍임. 끄면 그림이 흐려지고 빗금이 그어진다
  const ICON = {
    mus: ['음악', '<path d="M9 24V7.4L25 4v16.6M9 12.4 25 9"/><ellipse class="n" cx="5.9" cy="24.4" rx="4.1" ry="3.3"/><ellipse class="n" cx="21.9" cy="21" rx="4.1" ry="3.3"/>'],
    sfx: ['소리', '<path class="n" d="M3 11.5h5.6L16.5 5v22l-7.9-6.5H3z"/><path class="w" d="M20.5 11.3a6.6 6.6 0 0 1 0 9.4M24.4 7.3a12.3 12.3 0 0 1 0 17.4"/>'],
    fx: ['번쩍임', '<path class="n" d="M13.5 5l2.7 7.800L24 15.5l-7.800 2.7L13.5 26l-2.7-7.800L3 15.5l7.800-2.7z"/><path class="n" d="M25 3.5l1.200 3.3 3.3 1.200-3.3 1.200L25 12.5l-1.200-3.3L20.5 8l3.3-1.200zM25 20l1 2.800 2.800 1-2.800 1-1 2.800-1-2.800-2.800-1 2.800-1z"/>']
  };
  const icon = a => `<svg viewBox="0 0 32 32" aria-hidden="true">${ICON[a][1]}<path class="x0" d="M4 4l24 24"/><path class="x" d="M4 4l24 24"/></svg><span>${ICON[a][0]}</span>`;
  const mark = (b, a) => { const on = !!Game.save[a]; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); b.setAttribute('aria-label', ICON[a][0] + (on ? ' 켜짐' : ' 꺼짐')) };
  const sounds = () => `<div class="so">${Object.keys(ICON).map(a => { const on = !!Game.save[a]; return `<button data-a="${a}" role="switch" aria-checked="${on}" aria-label="${ICON[a][0]} ${on ? '켜짐' : '꺼짐'}" class="${on ? 'on' : ''}">${icon(a)}</button>` }).join('')}</div>`;
  const NOTE = ['적이 약하고 느려요. 세 번 다시 펴요', '두 번 다시 펴요', '빠르고 단단해요. 한 번만 다시 펴요'];
  // 첫 장면: 표지. 여기를 누르는 순간 소리도 켜진다
  function cover() { Game.menu(); const two = /cover=2/.test(location.search); show('cover' + (two ? ' two' : ''), `<div class="pic" style="background-image:url(art/${two ? 'cover2' : 'cover'}.webp)"></div><h1>종이<br><span>비행단</span></h1><button data-a="home" class="go">날아오르기</button>`) }
  function home() {
    paused = false; Game.menu(); Snd.play(0, 0); const G = Game, d = G.save.d, b = G.save.best[d];
    show('home', `<h1>종이비행단</h1>${diffs()}<p class="nt">${NOTE[d]}</p>
      <div class="map">${G.STAGES.map((s, i) => { const op = G.opened(i), n = G.starsOf(i, d); return `<button data-lv="${i}" class="tile z${i}${op ? '' : ' lock'}" ${op ? '' : 'disabled'}><em>${i + 1}</em><img src="art/${ART[s.boss]}.webp" alt=""><b>${G.ZONES[i][2]}</b>${op ? stars(n) : '<small>앞 판을 깨면 열려요</small>'}</button>` }).join('')}</div>
      <button data-lv="-1" class="go end">끝없이 날기<small>${b ? '내 최고 높이 ' + G.say(b) : '어디까지 올라갈까요?'}</small></button>${sounds()}`);
  }
  const start = (lv, d = Game.save.d) => { full(); paused = false; show('', ''); Game.play(lv, d) };
  function pause() { if (paused || view) return; paused = true; Game.hold(true); Snd.play(0); show('dlg', `<div class="card"><h2>잠깐 쉬는 중</h2><button data-a="back" class="go">이어서 날기</button><button data-a="again" class="go alt">처음부터 다시</button><button data-a="home" class="go sub">판 고르기</button>${sounds()}</div>`) }
  function resume() { paused = false; show('', ''); Game.hold(false); Snd.play(Game.S.boss ? 2 : 1); if (turned()) lay() }
  function clear() {
    const S = Game.S, n = S.stars[0] + S.stars[1] + S.stars[2], next = S.lv < 7;
    show('dlg win', `<div class="card"><h2>${S.lv + 1}판 성공!</h2>${stars(n, 1)}<ul><li class="ok">보스를 활짝 폈어요</li><li class="${S.stars[1] ? 'ok' : ''}">한 번도 찢어지지 않기</li><li class="${S.stars[2] ? 'ok' : ''}">종이 동물 80% 넘게 잡기 <i>${S.pct}%</i></li></ul><p>색종이 ${S.sc}장${S.bestCh > 2 ? `, 한 번에 ${S.bestCh}장까지 터뜨렸어요` : ''}</p>${next ? '<button data-a="next" class="go">다음 판</button>' : '<button data-lv="-1" class="go">끝없이 날기</button>'}<button data-a="again" class="go alt">다시 날기</button><button data-a="home" class="go sub">판 고르기</button></div>`);
    for (let i = 0; i < n; i++) setTimeout(() => view.startsWith('dlg') && Snd.star(i), 260 + i * 260);
  }
  function over() {
    const S = Game.S, end = S.lv < 0, easy = !end && S.d > 0;
    show('dlg', `<div class="card">${end ? `<h2>여기까지 날았어요</h2><strong>${Game.say(Game.alt(S.dist))}</strong>${S.isBest ? '<p class="new">내 최고 높이!</p>' : ''}` : `<h2>${S.boss ? '보스가 거의 펴졌어요' : '조금만 더 가면 보스예요'}</h2><div class="bar"><i style="width:${Math.round(S.boss ? 100 - S.boss.hp / S.boss.max * 100 : S.prog * 100)}%"></i></div><p>${S.boss ? `보스를 ${Math.round(100 - S.boss.hp / S.boss.max * 100)}% 폈어요` : `${Math.round(S.prog * 100)}%까지 날았어요`}</p>`}<p>종이 동물 ${S.kills}마리, 색종이 ${S.sc}장</p><button data-a="again" class="go">다시 날기</button>${easy ? '<button data-a="easy" class="go alt">한 단계 쉽게 날기</button>' : ''}<button data-a="home" class="go sub">판 고르기</button></div>`);
  }
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b || b.disabled) return; Snd.tap(); const S = Game.S, a = b.dataset.a;
    if (b.dataset.d) { Game.save.d = +b.dataset.d; Game.keep(); return home() }
    if (b.dataset.lv) return start(+b.dataset.lv);
    if (a === 'mus' || a === 'sfx' || a === 'fx') { Game.save[a] = Game.save[a] ? 0 : 1; Game.keep(); Snd.set(Game.save.sfx, Game.save.mus); mark(b, a); if (a === 'sfx' && Game.save.sfx) Snd.run([2, 5], .2, .3, 'triangle', .09); return }
    if (a === 'back') return resume(); if (a === 'again') return start(S.lv, S.d); if (a === 'next') return start(S.lv + 1, S.d); if (a === 'easy') return start(S.lv, S.d - 1); if (a === 'home') return home();
  });
  pz.addEventListener('click', () => { Snd.tap(); pause() });
  // 세로만: 되는 기기(안드로이드)는 화면을 세로로 잠그고, 안 되는 기기(아이폰·아이패드)는 눕히면 멈추고 알린다
  function full() {
    if (!phone || askAgain++ > 1) return; const d = document.documentElement;
    if (/Android/i.test(navigator.userAgent) && d.requestFullscreen && !document.fullscreenElement && document.fullscreenEnabled) d.requestFullscreen({ navigationUI: 'hide' }).then(lock).catch(lock); else lock();
  }
  const lock = () => { try { screen.orientation && screen.orientation.lock && screen.orientation.lock('portrait').catch(() => {}) } catch (e) {} };
  const turned = () => phone && innerWidth > innerHeight;
  function lay() { if (!window.Game) return; const t = turned(); turn.hidden = !t; if (t && Game.S.mode === 'play' && !paused) pause(); if (!t) Game.fit() }
  addEventListener('resize', () => { lay(); setTimeout(lay, 250) }); addEventListener('orientationchange', () => setTimeout(lay, 350));
  function boot() { Snd.sfx = !!Game.save.sfx; Snd.bgm = !!Game.save.mus; cover(); lay() }
  // 소리는 손이 닿은 다음에만 켤 수 있다. 아이폰은 손을 뗄 때 허락하므로 누를 때와 뗄 때 모두 깨운다
  for (const k of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']) addEventListener(k, () => Snd.start(), { capture: true, passive: true });
  for (const k of ['pageshow', 'focus']) addEventListener(k, () => Snd.wake());
  return { boot, home, pause, clear, over, start };
})();
