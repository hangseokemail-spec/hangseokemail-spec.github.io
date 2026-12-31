'use strict';
// 메뉴와 결과 창. 화면은 세로만 쓴다
const UI = (() => {
  const $ = s => document.querySelector(s), box = $('#ui'), pz = $('#pz'), mz = $('#mz'), turn = $('#turn');
  const phone = matchMedia('(pointer:coarse)').matches, ART = { cloud: 'bossC', pin: 'bossP', dragon: 'boss', whale: 'bossW' };
  let paused = false, view = '', askAgain = 0;
  const show = (name, html) => { view = name; box.className = name; box.innerHTML = html; box.hidden = !name; pz.hidden = mz.hidden = !!name };
  const stars = (n, big) => `<span class="st${big ? ' big' : ''}">${[0, 1, 2].map(i => `<img src="art/it_star.webp" alt="" class="${i < n ? 'on' : ''}" style="--i:${i}">`).join('')}</span>`;
  const diffs = () => `<div class="df" role="radiogroup" aria-label="난이도">${Game.DIFF.map((d, i) => `<button data-d="${i}" class="${i === Game.save.d ? 'on' : ''}" role="radio" aria-checked="${i === Game.save.d}">${d.name}</button>`).join('')}</div>`;
  // 소리 단추: 음악은 musicbtn.js, 스피커는 효과음, 별은 번쩍임. 끄면 그림이 흐려지고 빗금이 그어진다
  const ICON = {
    sfx: ['소리', '<path class="n" d="M3 11.5h5.6L16.5 5v22l-7.9-6.5H3z"/><path class="w" d="M20.5 11.3a6.6 6.6 0 0 1 0 9.4M24.4 7.3a12.3 12.3 0 0 1 0 17.4"/>'],
    fx: ['번쩍임', '<path class="n" d="M13.5 5l2.7 7.800L24 15.5l-7.800 2.7L13.5 26l-2.7-7.800L3 15.5l7.800-2.7z"/><path class="n" d="M25 3.5l1.200 3.3 3.3 1.200-3.3 1.200L25 12.5l-1.200-3.3L20.5 8l3.3-1.200zM25 20l1 2.800 2.800 1-2.800 1-1 2.800-1-2.800-2.800-1 2.800-1z"/>']
  };
  const icon = a => `<svg viewBox="0 0 32 32" aria-hidden="true">${ICON[a][1]}<path class="x0" d="M4 4l24 24"/><path class="x" d="M4 4l24 24"/></svg><span>${ICON[a][0]}</span>`;
  const mark = (b, a) => { const on = !!Game.save[a]; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); b.setAttribute('aria-label', ICON[a][0] + (on ? ' 켜짐' : ' 꺼짐')) };
  const sounds = () => `<div class="so">${MusicBtn.html('col')}${Object.keys(ICON).map(a => { const on = !!Game.save[a]; return `<button data-a="${a}" role="switch" aria-checked="${on}" aria-label="${ICON[a][0]} ${on ? '켜짐' : '꺼짐'}" class="${on ? 'on' : ''}">${icon(a)}</button>` }).join('')}</div>`;
  const esc = t => String(t).replace(/[&<>"']/g, c => '&#' + c.charCodeAt(0) + ';'), num = n => Math.round(n).toLocaleString(), mmss = t => Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0');
  const FACE = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="7.5" r="4.5"/><path d="M3 22c0-5.5 4-8.5 9-8.5s9 3 9 8.5z"/></svg>', CUP = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 2h12v2h4v3c0 3.3-2 5.3-4.9 5.7A6 6 0 0 1 13.5 15v3H17v4H7v-4h3.5v-3a6 6 0 0 1-3.6-2.3C4 12.3 2 10.3 2 7V4h4zm0 4.5H4.400c0 1.7.7 2.800 1.9 3.3zm12 0-.3 3.3c1.200-.5 1.9-1.6 1.9-3.3z"/></svg>';
  const NOTE = ['적이 약하고 느려요. 세 번 다시 펴요', '두 번 다시 펴요', '빠르고 단단해요. 한 번만 다시 펴요'];
  // 첫 장면: 표지. 여기를 누르는 순간 소리도 켜진다
  function cover() { Game.menu(); const two = /cover=2/.test(location.search); show('cover' + (two ? ' two' : ''), `<div class="pic" style="background-image:url(art/${two ? 'cover2' : 'cover'}.webp)"></div><h1>종이<br><span>비행단</span></h1><button data-a="home" class="go">날아오르기</button>${MusicBtn.html('cv')}`) }
  const best = i => Math.max(0, ...(Game.save.pt[i] || [0]));
  function home() {
    paused = false; Game.menu(); Snd.play(0, 0); const G = Game, d = G.save.d, b = G.save.best[d];
    show('home', `<h1>종이비행단</h1>${diffs()}<div class="nt">${Net.on ? `<button data-a="who" class="me">${FACE}<b>${Net.cur ? esc(Net.cur.name) : '아이디 만들기'}</b></button>` : ''}<p>${NOTE[d]}</p></div>
      <div class="map">${G.STAGES.map((s, i) => { const op = G.opened(i), n = G.starsOf(i, d); return `<button data-lv="${i}" class="tile z${i}${op ? '' : ' lock'}" ${op ? '' : 'disabled'}><em>${i + 1}</em><img src="art/${ART[s.boss]}.webp" alt=""><b>${G.ZONES[i][2]}</b>${op ? stars(n) + (best(i) ? `<u>${num(best(i))}</u>` : '') : '<small>앞 판을 깨면 열려요</small>'}</button>` }).join('')}</div>
      <div class="two2"><button data-lv="-1" class="go end">끝없이 날기<small>${b ? '내 최고 높이 ' + G.say(b) : '어디까지 올라갈까요?'}</small></button>${Net.on ? `<button data-a="rank" class="go cup">${CUP}<span>순위</span></button>` : ''}</div>${sounds()}`);
    if (Net.on && Net.cur) Net.rank(-1, 'all').then(j => G.flags = j.list.filter(x => !x.mine && x.dist > 400).slice(0, 5).sort((a, b) => a.dist - b.dist).map((x, i) => [x.dist, x.name, ['#ff8a1f', '#12b886', '#ffd21f'][i % 3]])).catch(() => {});
  }
  const start = (lv, d = Game.save.d) => { full(); paused = false; show('', ''); Game.play(lv, d) };
  function pause() { if (paused || view) return; paused = true; Game.hold(true); Snd.play(0); show('dlg', `<div class="card"><h2>잠깐 쉬는 중</h2><button data-a="back" class="go">이어서 날기</button><button data-a="again" class="go alt">처음부터 다시</button><button data-a="home" class="go sub">판 고르기</button>${sounds()}<small class="ver">종이비행단 v1.0.1</small></div>`) }
  function resume() { paused = false; show('', ''); Game.hold(false); Snd.play(Game.S.boss ? 2 : 1); if (turned()) lay() }
  // 점수가 어디서 나왔는지 한 줄씩 보여 준다
  const li = (ok, name, how, n) => `<li class="${ok === null ? 'no' : ok ? 'ok' : ''}">${name}<i>${how}</i><b>${num(n)}</b></li>`;
  const total = R => `<div class="sum"><strong id="tot">0</strong><span>점</span></div><p class="pl" id="pl">${Game.S.top ? (Game.S.was ? '내 최고 점수를 넘었어요!' : '첫 점수예요') : '내 최고 점수 ' + num(Game.S.was)}</p>`;
  function count(R) { // 합계는 0부터 올라간다. 서버에 닿으면 이번 주 순위를 보여 준다
    const el = box.querySelector('#tot'), t0 = performance.now(), S = Game.S, go = t => { if (!el.isConnected) return; const q = Math.min(1, (t - t0) / 900); el.textContent = num(R.score * (1 - (1 - q) ** 3)); if (q < 1) requestAnimationFrame(go) }; requestAnimationFrame(go);
    const pl = box.querySelector('#pl'); if (Net.on && !Net.cur) { pl.innerHTML = '<button data-a="who" class="lnk">아이디를 만들면 순위에 올라가요</button>'; return }
    if (!Net.cur) return;
    Net.send().then(ok => { if (!ok) throw 0; return Net.rank(R.lv, 'week') }).then(j => {
      if (!pl.isConnected || !j.me) return; const up = j.list[j.me.no - 2];
      pl.innerHTML = `<button data-a="rank" data-k="${R.lv}" class="lnk">${S.top ? '내 최고! ' : ''}이번 주 ${j.me.no}등${up ? `, ${esc(up.name)}까지 ${num(up.score - j.me.score + 1)}점` : ''}</button>`;
    }).catch(() => {});
  }
  function clear() {
    const S = Game.S, R = S.run, q = R.parts, n = S.stars[0] + S.stars[1] + S.stars[2], next = S.lv < 7;
    show('dlg win', `<div class="card"><h2>${S.lv + 1}판 성공!</h2>${stars(n, 1)}${total(R)}<ul>${li(1, '보스 펴기', Game.DIFF[R.d].name, q.boss)}${li(!!S.stars[1], '남은 체력', Score.health(R) + '%', q.health)}${li(!!S.stars[2], '종이 동물', S.pct + '%', q.kill)}${li(null, '통과 시간', mmss(R.time), q.time)}${li(null, '색종이', R.sc + '장', q.paper)}</ul>${next ? '<button data-a="next" class="go">다음 판</button>' : '<button data-lv="-1" class="go">끝없이 날기</button>'}<div class="two2"><button data-a="again" class="go alt">다시 날기</button><button data-a="home" class="go sub">판 고르기</button></div></div>`);
    count(R); for (let i = 0; i < n; i++) setTimeout(() => view.startsWith('dlg') && Snd.star(i), 260 + i * 260);
  }
  function over() {
    const S = Game.S, R = S.run, q = R.parts, end = S.lv < 0, easy = !end && S.d > 0;
    show('dlg', `<div class="card">${end ? `<h2>${Game.say(Game.alt(S.dist))}까지 날았어요</h2>${S.isBest ? '<p class="new">내 최고 높이!</p>' : ''}` : `<h2>${S.boss ? '보스가 거의 펴졌어요' : '조금만 더 가면 보스예요'}</h2><div class="bar"><i style="width:${Math.round(S.boss ? 100 - S.boss.hp / S.boss.max * 100 : S.prog * 100)}%"></i></div>`}${total(R)}<ul>${end ? li(null, '높이', Game.say(Game.alt(S.dist)), q.high) + (R.boss ? li(null, '보스 펴기', R.boss + '번', q.boss) : '') : ''}${li(null, '종이 동물', R.kills + '마리', q.kill)}${li(null, '색종이', R.sc + '장', q.paper)}</ul>${end ? '' : '<p>판을 깨면 남은 체력과 시간 점수가 더해져요</p>'}<button data-a="again" class="go">다시 날기</button>${easy ? '<button data-a="easy" class="go alt">한 단계 쉽게 날기</button>' : ''}<button data-a="home" class="go sub">판 고르기</button></div>`);
    count(R);
  }
  // ───── 순위 ─────
  let rk = { lv: 'sum', w: 'week' }, back = null;
  async function rank(lv) {
    if (lv !== undefined) rk.lv = lv; const key = JSON.stringify(rk), T = (k, v, n) => `<button data-rk="${k}:${v}" aria-pressed="${String(rk[k]) === String(v)}">${n}</button>`;
    show('dlg rank', `<div class="card"><h2>${rk.lv === 'sum' ? '모두 더하기' : rk.lv < 0 ? '끝없이 날기' : rk.lv + 1 + '판 ' + Game.ZONES[rk.lv][2]} 순위</h2><div class="tb">${T('w', 'week', '이번 주')}${T('w', 'all', '지금까지')}</div><div class="tb">${T('lv', 'sum', '모두 더하기')}${T('lv', -1, '끝없이')}</div><div class="tb n">${[0, 1, 2, 3, 4, 5, 6, 7].map(i => T('lv', i, i + 1)).join('')}</div><ol class="scroll" id="rl"><li class="em">불러오는 중</li></ol><button data-a="shut" class="go sub">닫기</button></div>`);
    const row = x => `<li class="${x.mine ? 'mine' : ''} ${x.no < 4 ? 'p' + x.no : ''}"><em>${x.no}</em><span>${esc(x.name)}<small>${x.d === undefined ? x.n + '가지를 더함' : Game.DIFF[x.d].name + (rk.lv < 0 ? ', ' + Game.say(Game.alt(x.dist)) : x.win ? ', ' + mmss(x.time) : ', 아직 못 깸')}</small></span><b>${num(x.score)}</b></li>`;
    let html; try { await Net.send(); const j = await Net.rank(rk.lv, rk.w); html = j.list.map(row).join('') + (j.me && j.me.no > j.list.length ? row(j.me) : '') || '<li class="em">아직 아무도 없어요. 첫 번째가 되어 보세요</li>' } catch (e) { html = `<li class="em">${esc(e.message)}</li>` }
    const l = box.querySelector('#rl'); if (l && key === JSON.stringify(rk)) { l.innerHTML = html; const m = l.querySelector('.mine'); if (m) l.scrollTop = m.offsetTop - l.clientHeight / 2 }
  }
  // ───── 아이디 ─────
  function form(m) { show('dlg id', `<form class="card" data-m="${m}"><h2>${m === 'join' ? '아이디 만들기' : '들어가기'}</h2><p>${m === 'join' ? '한 번만 만들면 이 기기가 기억해요. 진짜 이름 말고 별명으로 지어요.' : '전에 만든 아이디와 비밀번호를 적어요.'}</p><label>아이디<input name="id" maxlength="10" autocomplete="username" autocapitalize="off" autocorrect="off" spellcheck="false" required></label><label>비밀번호<input name="pw" type="password" minlength="4" maxlength="40" autocomplete="${m === 'join' ? 'new-password' : 'current-password'}" placeholder="네 글자 이상" required></label><p class="er" role="alert"></p><button class="go" type="submit">${m === 'join' ? '만들고 날기' : '들어가기'}</button><button type="button" data-a="${m === 'join' ? 'login' : 'join'}" class="go sub">${m === 'join' ? '이미 아이디가 있어요' : '새로 만들래요'}</button><button type="button" data-a="shut" class="lnk">나중에 할래요</button></form>`) }
  function whoami() { if (!Net.users.length) return form('join'); show('dlg id', `<div class="card"><h2>누가 날까요?</h2>${Net.users.map(u => `<button data-u="${u.uid}" class="go ${Net.cur && u.uid === Net.cur.uid ? '' : 'alt'}">${esc(u.name)}</button>`).join('')}<div class="two2"><button data-a="join" class="go sub">새로 만들기</button><button data-a="login" class="go sub">다른 아이디</button></div>${Net.cur ? `<button data-a="out" class="lnk">이 기기에서 ${esc(Net.cur.name)} 내보내기</button>` : ''}<button data-a="shut" class="lnk">닫기</button></div>`) }
  // 순위나 아이디 창을 닫으면 결과 화면이나 판 고르기로 돌아간다
  const from = () => { if (!/rank|id/.test(view)) back = view.startsWith('dlg') ? (Game.S.mode === 'clear' ? clear : over) : home }, shut = () => (back || home)();
  box.addEventListener('submit', async e => {
    e.preventDefault(); const f = e.target, b = f.querySelector('.go'); b.disabled = true; f.querySelector('.er').textContent = '';
    try { await Net[f.dataset.m](f.elements.id.value, f.elements.pw.value); document.activeElement && document.activeElement.blur(); Snd.stage(); shut() } catch (x) { f.querySelector('.er').textContent = x.message; b.disabled = false }
  });
  box.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b || b.disabled || b.type === 'submit' && b.form) return; Snd.tap(); const S = Game.S, a = b.dataset.a;
    if (b.dataset.d) { Game.save.d = +b.dataset.d; Game.keep(); return home() }
    if (b.dataset.lv) return start(+b.dataset.lv);
    if (a === 'sfx' || a === 'fx') { Game.save[a] = Game.save[a] ? 0 : 1; Game.keep(); Snd.set(Game.save.sfx, Game.save.mus); mark(b, a); if (a === 'sfx' && Game.save.sfx) Snd.run([2, 5], .2, .3, 'triangle', .09); return }
    if (a === 'back') return resume(); if (a === 'again') return start(S.lv, S.d); if (a === 'next') return start(S.lv + 1, S.d); if (a === 'easy') return start(S.lv, S.d - 1); if (a === 'home') return a === 'home' && view === 'cover' && Net.on && !Net.cur ? (back = home, whoami()) : home();
    if (a === 'who') { from(); return whoami() } if (a === 'rank') { from(); return Net.cur ? rank(b.dataset.k ? +b.dataset.k : undefined) : whoami() } if (b.dataset.rk) { const [k, v] = b.dataset.rk.split(':'); rk[k] = k === 'lv' && v !== 'sum' ? +v : v; return rank() }
    if (a === 'join' || a === 'login') return form(a); if (a === 'shut') return shut();
    if (b.dataset.u || a === 'out') { b.disabled = true; (a === 'out' ? Net.leave(Net.cur.uid) : Net.swap(+b.dataset.u)).then(() => a === 'out' ? whoami() : home()).catch(x => { b.disabled = false; b.textContent = x.message }) }
  });
  pz.addEventListener('click', () => { Snd.tap(); pause() });
  // 세로만: 되는 기기(안드로이드)는 화면을 세로로 잠그고, 안 되는 기기(아이폰·아이패드)는 눕히면 멈추고 알린다
  function full() {
    if (!phone || askAgain++ > 1) return; const d = document.documentElement;
    if (/Android/i.test(navigator.userAgent) && d.requestFullscreen && !document.fullscreenElement && document.fullscreenEnabled) d.requestFullscreen({ navigationUI: 'hide' }).then(lock).catch(lock); else lock();
  }
  const lock = () => { try { screen.orientation && screen.orientation.lock && screen.orientation.lock('portrait').catch(() => {}) } catch (e) {} };
  const turned = () => phone && innerWidth > innerHeight && !(document.activeElement && document.activeElement.tagName === 'INPUT'); // 글자판이 올라온 것은 눕힌 것이 아니다
  function lay() { if (!window.Game) return; const t = turned(); turn.hidden = !t; if (t && Game.S.mode === 'play' && !paused) pause(); if (!t) Game.fit() }
  addEventListener('resize', () => { lay(); setTimeout(lay, 250) }); addEventListener('orientationchange', () => setTimeout(lay, 350));
  mz.innerHTML = MusicBtn.html('mini');
  function boot() { MusicBtn.init({ on: () => !!Game.save.mus, live: () => Snd.live(), set: v => { Snd.start(); Game.save.mus = v ? 1 : 0; Game.keep(); Snd.set(Game.save.sfx, Game.save.mus) } }); Snd.sfx = !!Game.save.sfx; Snd.bgm = !!Game.save.mus; cover(); lay(); Net.boot().then(() => { if (view === 'home' && Net.on) { if (Net.cur) home(); else { back = home; whoami() } } }) }
  // 소리는 손이 닿은 다음에만 켤 수 있다. 아이폰은 손을 뗄 때 허락하므로 누를 때와 뗄 때 모두 깨운다
  for (const k of ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']) addEventListener(k, () => Snd.start(), { capture: true, passive: true });
  for (const k of ['pageshow', 'focus']) addEventListener(k, () => Snd.wake());
  return { boot, home, pause, clear, over, start };
})();
