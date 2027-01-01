/* 석스 가판대로 돌아가는 단추 — '‹ 이전'과 '가판대' 두 칸짜리 알약(2026-12-03 선생님 요청).
   이전 = 바로 앞 화면(브리프에서 링크를 보고 원래 자리로), 앞 화면이 없으면 가판대.
   자리는 기본 고정(스크롤해도 숨지 않음), 꾹 눌러 끌면 옮길 수 있다.
   각 프로그램의 index.html 맨 끝에 한 줄만 넣으면 된다:
     <script src="https://hangseokemail-spec.github.io/home.js" defer></script>
   처음 자리는 data-pos="bottom-left | bottom-right | top-left | top-right" (기본 bottom-left),
   그 사이트의 아래쪽 단추와 겹치면 data-lift="60"처럼 그만큼(px) 올린다.
   화면 전체를 덮는 발표 화면 같은 것이 열려 있는 동안 숨기려면 data-hide-over="#classmode"처럼 그 요소의 선택자를 준다
   (그 요소가 보이면 단추를 숨기고, 닫히면 다시 보인다).
   읽는 사람이 단추를 꾹 눌러 끌면 원하는 자리로 옮길 수 있고, 놓으면 가까운 옆 가장자리에 붙는다.
   옮긴 자리는 이 기기에 기억된다(그 사이트 자리 + 아직 옮긴 적 없는 다른 사이트의 기본 자리).
   단추는 그림자 DOM 안에 있어서 각 사이트의 CSS와 서로 섞이지 않는다.

   머리줄 모드(2026-12-22 석스님 "어딘가에서 링크로 넘어가면 이전으로 가게 해줘.. 이전 버튼이 있어야 함") — 금융 앱은 이것을 쓴다.
     머리줄 바로 뒤에 한 줄:  <script src="/home.js?v=…" data-head=".top .back"></script>          (이미 있는 가판대 링크를 고쳐 씀)
     가판대 링크가 없으면:    <script src="/home.js?v=…" data-head-into=".top .r1"></script>        (그 줄 맨 앞에 새로 넣음)
     위 단계로 가는 단추가 있으면 data-up=".r1 .home" — 바로 앞 화면이 그 위 단계면 하나만 보이고, 아니면 이름만 남는다.
     다른 화면에서 링크로 넘어왔을 때만 '‹ 브리프'처럼 돌아갈 곳을 적은 단추가 가판대 앞에 뜬다. 가판대에서 바로 열면 뜨지 않는다.
   걸어온 길은 이 탭의 sessionStorage에만 적고, 같은 사이트 주소만 받는다. 돌아갈 때는 브라우저 기록으로 가서 보던 자리가 그대로이고,
   기록이 없으면(새 탭 등) 떠날 때의 주소·스크롤로 다시 연다. 시험: node tools/test_home.mjs */
(() => {
  'use strict';
  if (window.__seoksHome) return;
  window.__seoksHome = true;

  const onSeoks = /(^|\.)seoks\.app$/.test(location.hostname);
  const HUB = onSeoks ? 'https://seoks.app/' : 'https://hangseokemail-spec.github.io/';
  const KEY = 'seoks-home-pos-v1';
  const HINT = 'seoks-home-hint-v1';
  const script = document.currentScript;
  const pos = ((script && script.dataset.pos) || 'bottom-left').toLowerCase();
  const lift = Math.max(0, parseInt((script && script.dataset.lift) || '0', 10) || 0);
  const hideOver = ((script && script.dataset.hideOver) || '').trim();
  const EDGE = 12, MOVE = 6;

  // 가판대 자기 자신, 그리고 다른 화면 안에 끼워 넣어진 경우에는 띄우지 않는다.
  const hubHost = location.hostname === 'hangseokemail-spec.github.io' || location.hostname === 'seoks.app';
  const onHub = hubHost && /^\/((market|play|people|bio|library)\/?)?(index\.html)?$/.test(location.pathname);
  let framed = false;
  try { framed = window.top !== window.self; } catch (err) { framed = true; }
  if (onHub || framed) return;

  // ── 홈 화면에 넣은 iOS 앱의 맨 위 흐림 막기(12/22): iOS 26은 맨 위에 '화면 폭 90% 넘고 10px보다 두껍고 불투명한'
  //    붙박이(fixed·sticky) 막대가 없으면 위쪽을 흐리게 덮는다. 없는 화면에만 배경색 띠 12px을 둔다. 사파리 탭·PC에는 넣지 않는다.
  function edge() {
    if (navigator.standalone !== true) return;
    let bar = document.getElementById('seoks-edge');
    if (bar) bar.style.display = 'none';   // 띠를 빼고 다시 본다(한 쪽짜리 앱은 화면이 바뀌면 머리 막대도 바뀐다)
    const solid = (c) => { const m = getComputedStyle(c).backgroundColor.match(/[\d.]+/g) || []; return m.length === 3 || +m[3] >= 0.75; };
    let color = '';
    for (let e = document.elementFromPoint(innerWidth / 2, 4); e; e = e.parentElement) {
      const cs = getComputedStyle(e), r = e.getBoundingClientRect();
      if (!color && solid(e)) color = cs.backgroundColor;
      if (/fixed|sticky/.test(cs.position) && r.width >= innerWidth * 0.9 - 8 && r.height > 10 && r.height < innerHeight * 1.05 && solid(e)) return;
    }
    if (!bar) {
      bar = document.createElement('div');
      bar.id = 'seoks-edge'; bar.setAttribute('aria-hidden', 'true');
      bar.style.cssText = 'position:fixed;top:0;left:0;right:0;height:12px;pointer-events:none;z-index:2147482000';
      document.body.appendChild(bar);
    }
    bar.style.background = (script && script.dataset.edge) || color || '#fff';
    bar.style.display = '';
  }
  let edgeT = 0;
  const edgeSoon = () => { clearTimeout(edgeT); edgeT = setTimeout(edge, 350); };
  ['load', 'hashchange', 'popstate', 'pageshow', 'resize'].forEach((n) => addEventListener(n, edgeSoon));
  addEventListener('click', edgeSoon, true);

  // ── 걸어온 길: 떠날 때 '어디였는지'를 적고, 도착한 화면이 그것을 받아 '이전'으로 쓴다. 한 단계 = 다른 문서로 넘어간 것 하나.
  const NAMES = [
    [/^\/brief\//, '브리프'], [/^\/daily\//, 'Seoks Daily & Weekly'], [/^\/seokonomy\//, '석코노미'], [/^\/guru13f\//, '구루들의 생각'], [/^\/wealth\//, '자산관리사'],
    [/^\/radar\/v3\/c\/([^/]+?)(?:\.html)?$/, (m) => decodeURIComponent(m[1])], [/^\/radar\//, '실적 레이더'], [/^\/pb\//, '석스 콜'], [/^\/ta\//, '옛 차트'], [/^\/tech\//, 'Seoks Call'],
    [/^\/map\//, '노선도'], [/^\/fund\//, '펀더멘털'], [/^\/regime\//, '시장 국면'], [/^\/top100\//, 'TOP100'], [/^\/chart\//, '차트'], [/^\/desk\//, 'Desk'], [/^\/shelf\//, '자료실'],
    [/^\/stock\//, (m, u) => (u.searchParams.get('only') === 'retire' ? '노후 설계' : '전략 실험실')],
  ];
  const Trail = (() => {
    const K = 'seoks-trail-v1', HUBPATH = /^\/((market|play|people|bio|library)\/?)?(index\.html)?$/;
    const PASS = /^\/(desk|shelf|radar|chart|seoks)\/(index\.html)?$/;   // 열자마자 다른 화면으로 넘겨 주는 옛 주소 — 돌아갈 곳으로 치지 않는다(제자리를 맴돎)
    const parse = (u) => { try { const x = new URL(u, location.href); return x.origin === location.origin && /^https?:$/.test(x.protocol) ? x : null; } catch (err) { return null; } };
    const idOf = (u) => u.pathname.replace(/(index)?\.html$/, '') + (/^\/stock\//.test(u.pathname) ? '?' + (u.searchParams.get('only') || '') : '');
    const nameOf = (u) => { for (const [re, n] of NAMES) { const m = u.pathname.match(re); if (m) try { return typeof n === 'string' ? n : n(m, u); } catch (err) { break; } } return '이전'; };
    const read = () => { try { const o = JSON.parse(sessionStorage.getItem(K)); return o && Array.isArray(o.stack) ? o : { stack: [] }; } catch (err) { return { stack: [] }; } };
    const write = (o) => { try { sessionStorage.setItem(K, JSON.stringify(o)); } catch (err) { /* 못 적으면 기록·referrer로 */ } };
    const me = idOf(new URL(location.href));
    const top = (o) => o.stack[o.stack.length - 1];
    const usable = (e) => { const u = e && typeof e.url === 'string' && parse(e.url); return u && !HUBPATH.test(u.pathname) && !PASS.test(u.pathname) && idOf(u) !== me ? u : null; };
    const fromRef = () => { const u = document.referrer && parse(document.referrer); return u && usable({ url: u.href }) ? { url: u.href, to: me } : null; };

    // 보던 자리: 창과, 안쪽에서 따로 굴러가는 칸들
    const pathOf = (el) => { const a = []; for (; el && el !== document.body; el = el.parentElement) { if (el.id) { a.unshift('#' + CSS.escape(el.id)); break; } a.unshift(`${el.localName}:nth-child(${[...el.parentElement.children].indexOf(el) + 1})`); } return a.join('>'); };
    const scrolled = new Set();
    addEventListener('scroll', (e) => { if (e.target instanceof Element) scrolled.add(e.target); }, { capture: true, passive: true });
    const spots = () => [['', scrollX, scrollY], ...[...scrolled].filter((el) => el.isConnected && (el.scrollTop || el.scrollLeft)).slice(0, 8).map((el) => [pathOf(el), el.scrollLeft, el.scrollTop])];
    const restore = (list) => {
      if (!Array.isArray(list)) return;
      let left = list.filter((s) => Array.isArray(s) && (s[1] || s[2])), stop = false; const t0 = Date.now();
      const quit = () => { stop = true; };
      ['pointerdown', 'wheel', 'touchstart', 'keydown'].forEach((n) => addEventListener(n, quit, { once: true, passive: true, capture: true }));
      (function step() {   // 글이 늦게 그려지므로 자리가 맞을 때까지 잠깐 되풀이하고, 손을 대면 멈춘다
        if (stop) return;
        left = left.filter(([p, x, y]) => {
          let el; try { el = p ? document.querySelector(p) : document.scrollingElement; } catch (err) { return false; }
          if (!el) return true;
          if (p) { el.scrollLeft = x; el.scrollTop = y; } else scrollTo({ left: x, top: y, behavior: 'instant' });
          return Math.abs(el.scrollTop - y) > 2 || Math.abs(el.scrollLeft - x) > 2;
        });
        if (left.length && Date.now() - t0 < 5000) setTimeout(step, 120);
      })();
    };

    const navKey = () => { try { return (window.navigation && navigation.currentEntry && navigation.currentEntry.key) || ''; } catch (err) { return ''; } };
    let key = navKey(), mine = null;
    const mark = () => { key = navKey() || key; };
    ['hashchange', 'popstate', 'pageshow'].forEach((n) => addEventListener(n, mark));
    addEventListener('click', mark, true);

    // 도착
    function arrive() {
      const o = read(), nav = (performance.getEntriesByType('navigation')[0] || {}).type || 'navigate';
      const back = o.back && o.back.to === me ? o.back : null, last = o.last;
      delete o.back; delete o.last;
      if (back) { o.stack = o.stack.slice(0, back.depth); restore(back.at); }          // 주소로 되돌아온 것
      else if (nav === 'navigate') {
        const ref = document.referrer && parse(document.referrer);
        if (!ref || HUBPATH.test(ref.pathname) || PASS.test(ref.pathname) && !(last && Date.now() - last.t < 10000)) o.stack = [];                           // 가판대·즐겨찾기·앱 아이콘에서 바로 연 것
        else if (last && usable(last)) o.stack.push({ ...last, to: me });
        else { const e = fromRef(); if (e) o.stack.push(e); }
        o.stack = o.stack.slice(-20);
      } else prune(o, nav === 'back_forward');
      mine = top(o) && top(o).to === me && usable(top(o)) ? top(o) : nav === 'back_forward' ? fromRef() : null;   // 앞으로 가기로 다시 온 화면은 referrer로
      write(o);
    }
    // 브라우저 기록으로 돌아온 것: 이 화면에서 떠난 뒤의 길은 지운다
    function prune(o, scroll) {
      const n = o.stack.length; let gone = null;
      while (o.stack.length && top(o).to !== me) gone = o.stack.pop();
      if (scroll && gone && n !== o.stack.length && parse(gone.url) && idOf(parse(gone.url)) === me) restore(gone.at);
    }
    arrive();
    addEventListener('pageshow', (e) => { if (!e.persisted) return; const o = read(); delete o.last; delete o.back; prune(o, false); write(o); });
    let toHub = false;   // 가판대로 나가면 걸어온 길은 거기서 끝
    addEventListener('click', (e) => { const a = e.target instanceof Element && e.target.closest('a[href]'), u = a && parse(a.href); toHub = !!u && HUBPATH.test(u.pathname); }, true);
    addEventListener('pagehide', () => { const o = read(); if (toHub) { toHub = false; write({ stack: [] }); return; } o.last = { url: location.href, key, at: spots(), t: Date.now() }; write(o); });

    // 우리 앱끼리의 링크는 새 창으로 열지 않는다 — 새 창에는 '이전'이 이어지지 않는다('새 창으로 열기'라고 적힌 것은 컴퓨터에서 그대로).
    const standalone = navigator.standalone === true || matchMedia('(display-mode: standalone)').matches;
    addEventListener('click', (e) => {
      if (e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const a = e.target instanceof Element && e.target.closest('a[target][href]'), u = a && !a.hasAttribute('download') && parse(a.href);
      if (!u || a.target === '_self' || /\.(?!html$)\w+$/.test(u.pathname) || nameOf(u) === '이전') return;
      if (!standalone && /새 창/.test(a.textContent)) return;
      a.removeAttribute('target');
    }, true);

    function go() {
      const u = usable(mine); if (!u) return false;
      const e = mine, here = me;
      const byUrl = () => { const o = read(); o.back = { to: idOf(u), at: e.at, depth: Math.max(0, o.stack.length - 1) }; write(o); location.replace(u.href); };
      let left = false; addEventListener('pagehide', () => { left = true; }, { once: true });
      const late = (ms) => setTimeout(() => { if (!left) byUrl(); }, ms);
      try {
        if (window.navigation && navigation.entries) {
          if (e.key && navigation.entries().some((x) => x.key === e.key)) {
            const r = navigation.traverseTo(e.key); r.committed.catch(() => {}); r.finished.catch(() => {}); late(1500); return true;
          }
          byUrl(); return true;
        }
      } catch (err) { byUrl(); return true; }
      if (history.length < 2 || !e.key && !e.at) { byUrl(); return true; }
      // 옛 사파리: 이 앱 안에서 옮겨 다닌 만큼 한 칸씩 거슬러 올라가 앞 화면이 나올 때까지
      let n = 0; const step = () => { if (idOf(new URL(location.href)) !== here || n++ > 60) return; history.back(); };
      addEventListener('popstate', () => setTimeout(step, 0)); step(); late(2500);
      return true;
    }
    return { go, get label() { const u = usable(mine); return u ? nameOf(u) : ''; }, get url() { const u = usable(mine); return u ? u.href : ''; }, is: (href) => { const u = usable(mine), v = parse(href); return !!(u && v && idOf(u) === idOf(v)); } };
  })();

  const ICON = (n) => `<svg class="ic" viewBox="0 0 64 64" aria-hidden="true">
        <defs><linearGradient id="${n}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#d9822b"/><stop offset=".38" stop-color="#e0503d"/><stop offset=".68" stop-color="#9b4fe8"/><stop offset="1" stop-color="#2f7fe8"/></linearGradient></defs>
        <rect width="64" height="64" rx="15" fill="url(#${n})"/>
        <rect x="12" y="15" width="24" height="32" rx="4" fill="#fff" opacity=".55"/>
        <rect x="27" y="20" width="25" height="33" rx="4" fill="#fff"/>
        <rect x="31" y="24" width="17" height="10" rx="2" fill="#e8a33d"/>
        <circle cx="50" cy="21" r="6" fill="#0071e3" stroke="#fff" stroke-width="2.5"/>
      </svg>`;
  const CHEV = '<svg class="chev" viewBox="0 0 16 16" aria-hidden="true"><path d="M10.5 3 5.5 8l5 5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  // ── 머리줄 모드: [‹ 브리프] [가판대]
  const headSel = (script && script.dataset.head) || '', intoSel = (script && script.dataset.headInto) || '', upSel = (script && script.dataset.up) || '';
  function head() {
    let home = headSel && document.querySelector(headSel);
    if (!home) {
      const box = intoSel && document.querySelector(intoSel); if (!box) return false;
      home = document.createElement('a'); home.href = '/'; box.prepend(home);
    }
    const css = document.createElement('style');
    css.textContent = `a.sk-nav{display:inline-flex!important;align-items:center;flex:none;align-self:center;box-sizing:border-box;min-height:44px;margin:0!important;padding:0!important;border:0;background:none!important;color:inherit;
        font-size:15px!important;font-weight:700;line-height:1;letter-spacing:-.01em;white-space:nowrap;text-decoration:none;-webkit-tap-highlight-color:transparent}
      a.sk-nav::before,a.sk-nav::after{content:none!important}
      a.sk-nav[hidden]{display:none!important}
      a.sk-nav>span{display:inline-flex!important;align-items:center;gap:6px;height:34px;padding:0 11px 0 6px;border-radius:999px;transition:background .16s}
      a.sk-prev>span{gap:3px;background:color-mix(in srgb,currentColor 11%,transparent)}
      a.sk-prev{margin-right:4px!important}
      a.sk-nav:hover>span{background:color-mix(in srgb,currentColor 9%,transparent)}
      a.sk-nav:active>span{background:color-mix(in srgb,currentColor 20%,transparent)}
      a.sk-nav:focus-visible{outline:none}a.sk-nav:focus-visible>span{outline:3px solid rgba(0,113,227,.6)}
      a.sk-nav svg{flex:none;display:block}a.sk-nav .ic{width:22px;height:22px;border-radius:6px}a.sk-nav .chev{width:15px;height:15px}
      @media(max-width:700px){a.sk-home{min-width:44px;justify-content:center}a.sk-home>span{padding:0 6px}a.sk-home b{display:none}a.sk-prev{margin-right:0!important}a.sk-prev>span{padding:0 9px 0 4px;font-size:14px}}
      /* 휴대폰에서 두 단추가 다 뜰 때만: 머리줄이 넘치지 않게 덧붙은 글을 접는다 */
      @media(max-width:480px){html.sk-came .bf-mast{font-size:16px}html.sk-came :is(.bf-mast small,.arch>span,.app-header .brand,a.logo[href="#now"],a.logo[href="#board"]){display:none}
        html.sk-came header .bar{gap:4px}html.sk-came .arch select{max-width:120px;padding-left:7px;padding-right:2px;font-size:12.5px}}
      @media print{a.sk-nav{display:none!important}}`;
    document.head.appendChild(css);
    home.classList.add('sk-nav', 'sk-home'); home.setAttribute('aria-label', '가판대로'); home.title = '석스 가판대로';
    home.innerHTML = `<span>${ICON('skg')}<b style="font:inherit">가판대</b></span>`;
    const prev = document.createElement('a'); prev.className = 'sk-nav sk-prev'; prev.innerHTML = `<span>${CHEV}<b style="font:inherit"></b></span>`;
    home.before(prev);
    prev.addEventListener('click', (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; if (Trail.go()) e.preventDefault(); });
    const up = upSel && document.querySelector(upSel), upName = up && up.textContent.replace(/^[‹<\s]+/, '').trim();
    const draw = () => {
      const n = Trail.label; prev.hidden = !n; document.documentElement.classList.toggle('sk-came', !!n);
      if (n) { prev.href = Trail.url; prev.querySelector('b').textContent = n; prev.setAttribute('aria-label', `${n} 화면으로 돌아가기`); }
      if (up) { up.hidden = !!n && Trail.is(up.href); up.style.display = up.hidden ? 'none' : ''; up.style.alignSelf = 'center'; up.textContent = n ? upName : `‹ ${upName}`; }
    };
    draw(); addEventListener('pageshow', draw);
    return true;
  }
  if (headSel || intoSel) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', edge, { once: true }); else edge();
    if (head()) return; document.addEventListener('DOMContentLoaded', () => { if (!head()) mount(); }, { once: true });
    return;
  }

  const site = hubHost ? (location.pathname.split('/')[1] || 'root') : location.host;
  const store = {
    get() {
      try { const a = JSON.parse(localStorage.getItem(KEY)) || {}; return (a.sites && a.sites[site]) || a.def || null; } catch (err) { return null; }
    },
    set(p) {
      try {
        const a = JSON.parse(localStorage.getItem(KEY)) || {};
        a.sites = a.sites || {}; a.sites[site] = p; a.def = p;
        localStorage.setItem(KEY, JSON.stringify(a));
      } catch (err) { /* 기억 못 해도 이번 화면에서는 옮겨진다 */ }
    },
  };

  function mount() {
    if (document.getElementById('seoks-home-host')) return;
    const host = document.createElement('div');
    host.id = 'seoks-home-host';
    host.style.cssText = 'all:initial;position:fixed;z-index:2147483000;left:0;top:0;visibility:hidden';
    const root = host.attachShadow ? host.attachShadow({ mode: 'open' }) : host;
    root.innerHTML = `<style>
      :host{all:initial}
      .probe{position:fixed;inset:0;visibility:hidden;pointer-events:none;
        padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)}
      .wrap{position:relative;transition:transform .35s cubic-bezier(.2,.8,.2,1),opacity .35s}
      .pill{display:flex;align-items:stretch;height:42px;border-radius:999px;overflow:hidden;box-sizing:border-box;
        background:rgba(255,255,255,.86);-webkit-backdrop-filter:saturate(180%) blur(18px);backdrop-filter:saturate(180%) blur(18px);
        box-shadow:0 8px 24px rgba(0,0,0,.2),0 0 0 .5px rgba(0,0,0,.12);
        transition:transform .25s cubic-bezier(.2,.8,.2,1),box-shadow .25s;
        touch-action:none;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
      a{display:flex;align-items:center;gap:7px;padding:0 14px 0 8px;box-sizing:border-box;
        color:#1d1d1f;text-decoration:none;font:600 14px/1 "Pretendard Variable",Pretendard,-apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;
        letter-spacing:-.01em;white-space:nowrap;cursor:pointer;transition:background .2s;
        touch-action:none;-webkit-user-drag:none;-webkit-tap-highlight-color:transparent}
      a.back{padding:0 12px 0 11px;gap:3px;border-right:.5px solid rgba(0,0,0,.14)}
      a:hover{background:rgba(0,0,0,.05)}
      a:active{background:rgba(0,0,0,.1)}
      a:focus-visible{outline:3px solid rgba(0,113,227,.6);outline-offset:-3px}
      .pill:hover{transform:translateY(-2px)}
      .drag .pill{transform:scale(1.06);box-shadow:0 16px 36px rgba(0,0,0,.28),0 0 0 .5px rgba(0,0,0,.12);cursor:grabbing}
      .chev{width:16px;height:16px;flex:none;pointer-events:none}
      .ic{width:27px;height:27px;flex:none;border-radius:8px;display:block;pointer-events:none}
      span{pointer-events:none}
      .away[data-side="left"]{transform:translateX(calc(-100% - 30px));opacity:0;pointer-events:none}
      .away[data-side="right"]{transform:translateX(calc(100% + 30px));opacity:0;pointer-events:none}
      .tip{position:absolute;bottom:calc(100% + 10px);padding:8px 11px;border-radius:10px;background:#1d1d1f;color:#fff;
        font:500 12.5px/1.35 "Pretendard Variable",Pretendard,-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;
        white-space:nowrap;box-shadow:0 6px 18px rgba(0,0,0,.25);opacity:0;transform:translateY(4px);transition:opacity .3s,transform .3s;pointer-events:none}
      .tip.on{opacity:1;transform:none}
      .wrap[data-side="left"] .tip{left:0}
      .wrap[data-side="right"] .tip{right:0}
      @media (prefers-reduced-motion:reduce){.wrap,.pill,a,.tip{transition:none}}
      @media print{.wrap{display:none}}
    </style>
    <div class="probe"></div>
    <div class="wrap" data-side="left"><div class="tip">꾹 눌러 끌면 원하는 자리로 옮길 수 있어요</div>
      <div class="pill" role="group" aria-label="이동 단추">
      <a class="back" href="#" draggable="false" title="앞 화면으로 (끌어서 옮길 수 있어요)" aria-label="앞 화면으로 돌아가기">
      ${CHEV}
      <span>${Trail.label || '이전'}</span></a>
      <a class="home" href="${HUB}" draggable="false" title="석스 가판대로 (끌어서 옮길 수 있어요)" aria-label="석스 가판대로 돌아가기">
      ${ICON('g')}
      <span>가판대</span></a></div></div>`;
    document.body.appendChild(host);

    const wrap = root.querySelector('.wrap'), btn = root.querySelector('.pill'), probe = root.querySelector('.probe'), tip = root.querySelector('.tip');

    // ── 자리: 옆(left/right)과 위아래 비율(0=맨 위, 1=맨 아래)로 기억해서 화면 크기·방향이 바뀌어도 같은 느낌의 자리에 둔다.
    const safe = () => { const s = getComputedStyle(probe); return { t: parseFloat(s.paddingTop) || 0, r: parseFloat(s.paddingRight) || 0, b: parseFloat(s.paddingBottom) || 0, l: parseFloat(s.paddingLeft) || 0 }; };
    const box = () => ({ w: btn.offsetWidth || 170, h: btn.offsetHeight || 42 }); // 크기 효과(scale)와 상관없는 실제 크기
    const range = () => { const s = safe(), b = box(); const min = EDGE + s.t, max = Math.max(min, innerHeight - b.h - EDGE - s.b); return { s, b, min, max }; };
    const defaults = () => {
      const { min, max } = range();
      const side = pos.endsWith('right') ? 'right' : 'left';
      if (pos.startsWith('top')) return { side, y: 0 };
      return { side, y: max > min ? Math.max(0, (max - lift - min) / (max - min)) : 1 };
    };
    let cur = store.get() || defaults();
    const xFor = (side) => { const { s, b } = range(); return side === 'right' ? innerWidth - b.w - EDGE - s.r : EDGE + s.l; };
    function place(animate) {
      const { min, max } = range();
      const y = min + Math.min(1, Math.max(0, cur.y)) * (max - min);
      host.style.transition = animate ? 'left .3s cubic-bezier(.2,.8,.2,1), top .3s cubic-bezier(.2,.8,.2,1)' : 'none';
      host.style.left = xFor(cur.side) + 'px';
      host.style.top = y + 'px';
      wrap.dataset.side = cur.side;
    }
    place(false);
    host.style.visibility = 'visible';
    window.addEventListener('resize', () => place(false));

    // ── data-hide-over: 지정한 요소(예: 수업 모드 화면)가 보이는 동안은 단추를 숨긴다.
    if (hideOver) {
      let hid = false, queued = false;
      const check = () => {
        queued = false;
        let on = false;
        try { on = [...document.querySelectorAll(hideOver)].some((el) => !el.hidden && el.getClientRects().length > 0); } catch (err) { on = false; }
        if (on !== hid) { hid = on; host.style.display = on ? 'none' : ''; }
      };
      const soon = () => { if (!queued) { queued = true; requestAnimationFrame(check); } };
      new MutationObserver((list) => { if (list.some((m) => m.target !== host)) soon(); })
        .observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['hidden', 'class', 'style', 'open'] });
      check();
    }

    // ── 끌어서 옮기기: 조금이라도(6px) 움직이면 '옮기기', 그대로 떼면 '누르기'(가판대로 이동).
    let drag = null, moved = false, tapped = false;
    const goBack = () => {
      if (Trail.go()) return;   // 링크로 넘어온 화면이면 넘어오기 전 화면의 보던 자리로
      // 같은 탭에서 앞 화면이 있으면 그리로(스크롤 자리도 브라우저가 되살림), 없으면 가판대.
      if (history.length > 1) { const here = location.href; history.back(); setTimeout(() => { if (location.href === here) location.href = HUB; }, 600); }
      else location.href = HUB;
    };
    const act = (a) => { if (!a) return; if (a.classList.contains('back')) goBack(); else location.href = HUB; };
    btn.addEventListener('dragstart', (e) => e.preventDefault());
    btn.addEventListener('pointerdown', (e) => {
      if (e.button !== undefined && e.button !== 0) return;
      const r = host.getBoundingClientRect();
      drag = { id: e.pointerId, x0: e.clientX, y0: e.clientY, l0: r.left, t0: r.top, a: e.target.closest ? e.target.closest('a') : null };
      moved = false;
      // 손가락·마우스가 단추 밖으로 빨리 나가도 계속 따라오게 붙잡아 둔다(그대로 떼면 여전히 '누르기').
      try { btn.setPointerCapture(e.pointerId); } catch (err) { /* 무시 */ }
    });
    btn.addEventListener('pointermove', (e) => {
      if (!drag || e.pointerId !== drag.id) return;
      const dx = e.clientX - drag.x0, dy = e.clientY - drag.y0;
      if (!moved) {
        if (Math.hypot(dx, dy) < MOVE) return;
        moved = true;
        wrap.classList.add('drag'); wrap.classList.remove('away');
        host.style.transition = 'none';
        tip.classList.remove('on');
      }
      const { b } = range();
      host.style.left = Math.min(innerWidth - b.w - 4, Math.max(4, drag.l0 + dx)) + 'px';
      host.style.top = Math.min(innerHeight - b.h - 4, Math.max(4, drag.t0 + dy)) + 'px';
      e.preventDefault();
    });
    const end = (e) => {
      if (!drag || (e && e.pointerId !== drag.id)) return;
      const a = drag.a; drag = null;
      // 움직이지 않고 뗐으면 '누르기': 일부 휴대폰 브라우저는 포인터를 붙잡은 뒤 click을 빠뜨리므로 여기서 직접 처리한다.
      if (!moved) { if (e && e.type === 'pointerup') { tapped = true; act(a); } return; }
      wrap.classList.remove('drag');
      const r = host.getBoundingClientRect(), { min, max } = range();
      cur = { side: r.left + r.width / 2 < innerWidth / 2 ? 'left' : 'right', y: max > min ? Math.min(1, Math.max(0, (r.top - min) / (max - min))) : 1 };
      place(true);
      store.set(cur);
      try { localStorage.setItem(HINT, '1'); } catch (err) { /* 무시 */ }
    };
    btn.addEventListener('pointerup', end);
    btn.addEventListener('pointercancel', end);
    // 옮기고 나서 손을 뗀 것은 '누르기'가 아니다.
    // 손가락 누르기는 pointerup에서 이미 처리했으니 click은 막고, 키보드(Enter)로 누른 것만 링크 그대로 둔다.
    btn.addEventListener('click', (e) => {
      if (moved || tapped) { e.preventDefault(); e.stopPropagation(); moved = false; tapped = false; return; }
      const a = e.target.closest ? e.target.closest('a') : null; // 키보드(Enter)로 누른 경우
      if (a && a.classList.contains('back')) { e.preventDefault(); goBack(); }
    }, true);

    // ── 처음 한 번만: 옮길 수 있다는 말풍선
    let hinted = true;
    try { hinted = !!localStorage.getItem(HINT); } catch (err) { hinted = true; }
    if (!hinted) {
      setTimeout(() => {
        tip.classList.add('on');
        setTimeout(() => { tip.classList.remove('on'); try { localStorage.setItem(HINT, '1'); } catch (err) { /* 무시 */ } }, 4200);
      }, 900);
    }

    // 자리는 고정: 스크롤해도 숨지 않는다(2026-12-03 선생님 요청 — 예전엔 내리면 옆으로 숨었음).
  }

  const start = () => { edge(); mount(); };
  if (document.body) start();
  else document.addEventListener('DOMContentLoaded', start, { once: true });
})();
