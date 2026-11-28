/* seoks.app 홈 — 2026-11-28 새 집(편집지형). 지휘 본부(「Seoks App(통합 전략팀)」) 관리.
   - 위 탭: 오늘 · 금융 · 잡지 · 생명 · 놀이 · 산책. 왼쪽 메뉴(평소 접힘)를 열면 섹션마다 무엇이 있는지 보인다.
   - 홈('오늘')에는 '오늘 나온 것' 카드만. 카드는 옛 가판대 모양 — 표지는 hub.js(가판대)가 그리던 것을 그대로 빌린다
     (window.SEOKS_COVERS_ONLY → SeoksCovers.load). 카드 한 문장은 summaries.json(가판대 요약 예약이 씀).
   - 섹션 전용 주소: /market/ /magazine/ /bio/ /play/ /stroll/ — <html data-scope="…">로 그 섹션만 보인다.
   - 앱을 더하거나 옮길 때는 아래 SECTIONS의 items 한 줄만 고친다(pid = projects.json 의 id). */
(function () {
  'use strict';
  var SECTIONS = [
    { id: 'market', name: '금융', desc: '시장을 읽고, 판단을 남기고, 채점한다.',
      items: [
        { pid: 'bridge', href: '/desk/' },
        { pid: 'news', href: '/news/' },
        { pid: 'seoks', href: '/seoks/?tab=wind' },
        { pid: 'seokonomy', href: '/news/seokonomy/' },
        { pid: 'guru13f', href: '/guru13f/' },
        { pid: 'top100', href: '/top100/', name: 'TOP100', kind: '기업 분석', desc: '미국 시가총액 상위 100 기업의 순위와 기업별 리서치 노트.', accent: '#1f3a6b' },
        { pid: 'chart', href: '/chart/' },
        { pid: 'stock', href: '/stock/#backtest' }
      ] },
    { id: 'magazine', name: '잡지', desc: '과학 잡지 두 권. 지난 호는 각 잡지 안에서.',
      items: [ { pid: 'bios', href: '/bios/' }, { pid: 'nova', href: '/nova/' } ] },
    { id: 'bio', name: '생명', desc: '생명과학 수업 자료.',
      items: [ { pid: 'bioinfo', href: '/bioinfo-manual/' } ] },
    { id: 'play', name: '놀이', desc: '게임과, 재미로 만든 것들.',
      items: [ { pid: 'gugutop', href: 'https://gugutop.seoks.app/', sub: '가족 전용 · 입장 암호' }, { pid: 'omok', href: '/omok/' }, { pid: 'gyeol', href: '/gyeol/' }, { pid: 'modum', href: '/gyeol/modum/#/' } ] },
    { id: 'stroll', name: '산책', desc: '읽은 책, 품은 질문, 배운 것.',
      items: [ { pid: 'question', href: '/question/' }, { pid: 'dangol', href: '/dangol/' }, { pid: 'aimanual', href: '/ai-manual/' } ] }
  ];
  // '오늘 나온 것' 후보(정기적으로 새 호가 나오는 것) — 가장 최근 호 순으로 6장
  var FRESH = ['seoks', 'news', 'bridge', 'seokonomy', 'bios', 'nova', 'question', 'guru13f'];
  var FRESH_MAX = 6;
  var NAME_OVERRIDE = { bios: 'BIOS', omok: '오목' };
  var WD = '일월화수목금토';

  var root = document.getElementById('app');
  var scope = document.documentElement.getAttribute('data-scope') || '';
  var data = {}; // pid -> {cover, item, project}
  var sums = {};
  var loaded = false;
  var menuOpen = false;

  function kst() { return new Date(Date.now() + 9 * 3600 * 1000); }
  function today() { return kst().toISOString().slice(0, 10); }
  function dateLabel() { var d = kst(); return d.getUTCFullYear() + '년 ' + (d.getUTCMonth() + 1) + '월 ' + d.getUTCDate() + '일 ' + WD.charAt(d.getUTCDay()) + '요일'; }
  function md(date) { return date ? (+date.slice(5, 7)) + '.' + (+date.slice(8, 10)) : ''; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function sec(id) { for (var i = 0; i < SECTIONS.length; i++) if (SECTIONS[i].id === id) return SECTIONS[i]; return null; }
  function itemOf(pid) { for (var i = 0; i < SECTIONS.length; i++) for (var j = 0; j < SECTIONS[i].items.length; j++) if (SECTIONS[i].items[j].pid === pid) return SECTIONS[i].items[j]; return { pid: pid }; }
  function proj(pid) { return (data[pid] && data[pid].project) || {}; }
  function issue(pid) { return (data[pid] && data[pid].item) || {}; }
  function nameOf(c) { return c.name || NAME_OVERRIDE[c.pid] || proj(c.pid).name || c.pid; }
  function isNew(pid) { return !!issue(pid).date && issue(pid).date === today(); }
  function lastSum(pid) {
    var o = sums[pid] || {}, it = issue(pid), best = null;
    if (it.key && o[it.key]) return o[it.key];
    Object.keys(o).forEach(function (k) { if (!best || k.slice(0, 10) >= best.slice(0, 10)) best = k; });
    return best ? o[best] : '';
  }
  function schedLabel(p) {
    var s = p.schedule; if (!s) return '';
    if (s.every === 'quarter') return '분기마다';
    if (!s.days) return '';
    var d = s.days, run = d.length > 2 && d[d.length - 1] - d[0] === d.length - 1;
    return (run ? WD[d[0]] + '~' + WD[d[d.length - 1]] : d.map(function (x) { return WD[x]; }).join('·')) + (s.time ? ' ' + s.time : '');
  }
  function statusOf(c) {
    var p = proj(c.pid), it = issue(c.pid), bits = [];
    if (it.date) bits.push((it.label ? it.label + ' · ' : '') + md(it.date));
    if (c.sub) bits.push(c.sub);
    if (!bits.length) bits.push(schedLabel(p) || c.kind || p.kind || '');
    return bits.join(' · ');
  }
  function lineOf(c) { return lastSum(c.pid) || c.desc || proj(c.pid).desc || ''; }

  function top100SVG() {
    var rows = '', w = [214, 200, 190, 176, 164, 154, 142, 132, 122];
    for (var i = 0; i < 9; i++) rows += '<text x="26" y="' + (166 + i * 22) + '" fill="#8fa3c7" font-size="11" font-weight="700">' + (i + 1) + '</text><rect x="46" y="' + (156 + i * 22) + '" width="' + w[i] + '" height="12" rx="2" fill="' + (i % 3 === 2 ? '#3a5fa8' : '#2f7fe8') + '" opacity="' + (1 - i * 0.07).toFixed(2) + '"/>';
    return '<svg viewBox="0 0 300 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="TOP100 표지"><rect width="300" height="400" fill="#0b1a33"/>' +
      '<text x="26" y="54" fill="#9fb4d9" font-size="12" font-weight="700" letter-spacing="2">MEGA CAP RESEARCH</text>' +
      '<text x="24" y="112" fill="#fff" font-size="50" font-weight="900" font-family="Playfair Display,Georgia,serif">TOP100</text>' + rows +
      '<rect x="26" y="358" width="248" height="2" fill="#2a4270"/><text x="26" y="382" fill="#9fb4d9" font-size="11" font-weight="600">미국 시가총액 상위 100 · 순위와 리서치 노트</text></svg>';
  }

  function card(c) {
    var ext = /^https?:/.test(c.href), p = proj(c.pid);
    return '<a class="card" href="' + esc(c.href) + '"' + (ext ? ' rel="noopener"' : '') + ' style="--ac:' + esc(c.accent || p.accent || '#0E5C4A') + '">' +
      '<span class="cvbox" data-cov="' + esc(c.pid) + '"><span class="cv cv-loading"></span></span>' +
      '<span class="cap"><span class="cap1"><b class="cname">' + esc(nameOf(c)) + '</b>' + (isNew(c.pid) ? '<span class="new">오늘</span>' : '') + '</span>' +
      '<span class="cstat cut">' + esc(statusOf(c)) + '</span>' +
      '<span class="cline">' + esc(lineOf(c)) + '</span></span></a>';
  }
  function freshList() {
    var arr = FRESH.map(itemOf);
    arr.sort(function (a, b) { return (issue(b.pid).date || '').localeCompare(issue(a.pid).date || ''); });
    return arr.slice(0, FRESH_MAX);
  }

  var view = scope || (location.hash.replace('#', '') || 'home');
  if (view !== 'home' && !sec(view)) view = 'home';

  function menuHTML() {
    var list = scope ? [sec(scope)] : SECTIONS;
    var h = '<div class="drawer' + (menuOpen ? ' open' : '') + '"' + (menuOpen ? '' : ' inert') + '><div class="dr-back" data-menu="close"></div>' +
      '<aside class="dr-panel" aria-label="전체 메뉴" tabindex="-1"><div class="dr-head"><span class="dr-title">Seoks</span><button class="iconbtn" data-menu="close" aria-label="메뉴 닫기"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M3 3l12 12M15 3L3 15" stroke="currentColor" stroke-width="1.8"/></svg></button></div>';
    if (!scope) h += '<button class="dr-sec' + (view === 'home' ? ' on' : '') + '" data-go="home"><span>오늘 나온 것</span></button>';
    list.forEach(function (s) {
      h += '<div class="dr-group"><button class="dr-sec' + (view === s.id ? ' on' : '') + '" data-go="' + s.id + '"><span>' + esc(s.name) + '</span><em>' + s.items.length + '</em></button><ul>';
      s.items.forEach(function (c) {
        var ext = /^https?:/.test(c.href);
        h += '<li><a href="' + esc(c.href) + '"' + (ext ? ' rel="noopener"' : '') + '>' + esc(nameOf(c)) + (isNew(c.pid) ? '<span class="new">오늘</span>' : '') + '</a></li>';
      });
      h += '</ul></div>';
    });
    if (scope) h += '<a class="dr-all" href="/">Seoks 전체 보기 →</a>';
    return h + '</aside></div>';
  }

  function render() {
    var cur = sec(view);
    var h = '<header class="wrap"><div class="top"><span class="top-l"><button class="iconbtn menu-btn" data-menu="toggle" aria-label="전체 메뉴" aria-expanded="' + menuOpen + '"><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M3 5h14M3 10h14M3 15h14" stroke="currentColor" stroke-width="1.8"/></svg><span class="menu-txt">메뉴</span></button><span class="date">' + esc(dateLabel()) + '</span></span>';
    h += scope ? '<span class="top-r"><span class="addr-s">seoks.app/' + esc(scope) + '</span><a class="all" href="/">Seoks 전체 보기 →</a></span>' : '<span class="addr-s">seoks.app</span>';
    h += '</div><div class="mast"><a class="logo" href="' + (scope ? '/' + scope + '/' : '/') + '" aria-label="Seoks 첫 화면">Seoks</a><p class="tag">매일 한 뼘씩, 세상 읽기</p></div></header>';
    if (!scope) {
      h += '<nav class="wrap nav" aria-label="섹션"><div class="nav-in">';
      [{ id: 'home', name: '오늘' }].concat(SECTIONS).forEach(function (t) { h += '<button class="tab" data-go="' + t.id + '"' + (view === t.id ? ' aria-current="page"' : '') + '>' + esc(t.name) + '</button>'; });
      h += '</div></nav>';
    }
    h += '<main class="wrap main">';
    if (view === 'home') {
      h += '<div class="shead"><h1>오늘 나온 것</h1><span class="cut">가장 최근 호부터 · 누르면 바로 열립니다</span></div>';
      h += '<div class="cards fresh n' + FRESH_MAX + '">' + (loaded ? freshList() : FRESH.slice(0, FRESH_MAX).map(itemOf)).map(card).join('') + '</div>';
    } else if (cur) {
      h += '<div class="shead"><h1>' + esc(cur.name) + '</h1><span class="cut">' + esc(cur.desc) + '</span></div>';
      if (!cur.items.length) h += '<div class="empty"><p>아직 올린 자료가 없습니다.</p></div>';
      else h += '<div class="cards n' + Math.min(cur.items.length, 8) + '">' + cur.items.map(card).join('') + '</div>';
    }
    h += '</main>' + menuHTML();
    root.innerHTML = h;
    document.title = (view === 'home' || !cur ? '' : cur.name + ' · ') + 'Seoks';
    Array.prototype.forEach.call(root.querySelectorAll('[data-cov]'), function (slot) {
      var pid = slot.getAttribute('data-cov');
      if (pid === 'top100') { slot.innerHTML = '<div class="cv cv-wind">' + top100SVG() + '</div>'; return; }
      var d = data[pid];
      if (d && d.cover) { slot.innerHTML = ''; slot.appendChild(d.cover.cloneNode(true)); }
    });
  }

  root.addEventListener('click', function (e) {
    var m = e.target.closest('[data-menu]');
    if (m) {
      menuOpen = m.getAttribute('data-menu') === 'toggle' ? !menuOpen : false;
      render();
      var t = root.querySelector(menuOpen ? '.dr-panel' : '.menu-btn'); if (t) t.focus();
      return;
    }
    var b = e.target.closest('[data-go]'); if (!b) return;
    var v = b.getAttribute('data-go'); menuOpen = false;
    if (scope) v = scope;
    else if (v === 'home') history.pushState(null, '', location.pathname); else location.hash = v;
    view = v; render(); window.scrollTo(0, 0);
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && menuOpen) { menuOpen = false; render(); var t = root.querySelector('.menu-btn'); if (t) t.focus(); } });
  function fromHash() { if (scope) return; var v = location.hash.replace('#', '') || 'home'; v = sec(v) ? v : 'home'; if (v !== view) { view = v; render(); } }
  window.addEventListener('hashchange', fromHash);
  window.addEventListener('popstate', fromHash);

  render();

  /* ---------- 자료 읽기: 표지·최신 호는 hub.js, 한 문장 요약은 summaries.json (실패해도 화면은 그대로) ---------- */
  var ids = [];
  SECTIONS.forEach(function (s) { s.items.forEach(function (c) { if (c.pid !== 'top100') ids.push(c.pid); }); });
  var sumP = fetch('/summaries.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) { sums = j || {}; }).catch(function () {});
  function finish() { loaded = true; render(); }
  window.SEOKS_COVERS_ONLY = true;
  var sc = document.createElement('script');
  sc.src = '/hub.js';
  sc.onload = function () {
    if (!window.SeoksCovers) { sumP.then(finish); return; }
    window.SeoksCovers.load(ids).then(function (out) { data = out || {}; return sumP; }).then(finish, function () { sumP.then(finish); });
  };
  sc.onerror = function () { sumP.then(finish); };
  document.head.appendChild(sc);
})();
