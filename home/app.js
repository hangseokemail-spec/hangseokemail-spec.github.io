/* seoks.app 홈 — 2026-11-28 새 집(편집지형 7판). 지휘 본부(「Seoks App(통합 전략팀)」) 관리.
   - 섹션 다섯: 금융(market) · 잡지(magazine) · 생명(bio) · 놀이(play) · 산책(stroll)
   - 섹션 전용 주소: /market/ /magazine/ /bio/ /play/ /stroll/ — <html data-scope="…">로 그 섹션만 보인다.
   - 카드 글은 각 앱의 최신 호 자료(projects.json에 적힌 목록 JSON·summaries.json)를 열 때마다 직접 읽는다.
   - 앱을 더하거나 옮길 때는 아래 SECTIONS의 items 한 줄만 고친다. */
(function () {
  'use strict';
  var IMG = '/home/img/';
  var SECTIONS = [
    { id: 'market', name: '금융', desc: '시장을 읽고, 판단을 남기고, 채점한다.', img: IMG + 'market.webp',
      items: [
        { pid: 'bridge', t: 'Seok’s Bridge', s: '화~토 08:30', kind: 'gauge', href: '/desk/' },
        { pid: 'news', t: 'Seok’s Paper', s: '화~토 07:00', kind: 'pub', img: IMG + 'c-paper.webp', href: '/news/' },
        { pid: 'seoks', t: '증시 풍향계', s: '화~토 06:30', kind: 'gauge', href: '/seoks/?tab=wind' },
        { pid: 'seokonomy', t: 'SEOKONOMY', s: '토 07:30', kind: 'pub', img: IMG + 'c-seokonomy.webp', href: '/news/seokonomy/' },
        { pid: 'guru13f', t: '구루들의 움직임', s: '분기마다 13F', kind: 'bars', href: '/guru13f/' },
        { pid: 'top100', t: 'TOP100', s: '기업 분석', kind: 'bars', href: '/top100/', line: '미국 시가총액 상위 100 기업' },
        { pid: 'chart', t: 'Seok’s Picker', s: '기술적 분석', kind: 'line', href: '/chart/', line: '살 종목과 살 자리를 골라 준다' },
        { pid: 'stock', t: 'Seok’s Stock', s: '백테스트', kind: 'line', href: '/stock/#backtest', line: '백테스트 · 목표·노후 · 내 자산' }
      ] },
    { id: 'magazine', name: '잡지', desc: '과학 잡지 두 권. 지난 호는 각 잡지 안에서.', img: IMG + 'magazine.webp',
      items: [
        { pid: 'bios', t: 'BIOS', s: '생명과학 · IT 주간', kind: 'pub', img: IMG + 'c-bios.webp', href: '/bios/' },
        { pid: 'nova', t: 'Nova', s: '서아의 과학 교양지', kind: 'pub', img: IMG + 'c-nova.webp', href: '/nova/' }
      ] },
    { id: 'bio', name: '생명', desc: '생명과학 수업 자료.', img: IMG + 'bio.webp',
      items: [
        { pid: 'bioinfo', t: '바이오인포 매뉴얼', s: '수업 실습', kind: 'text', href: '/bioinfo-manual/', line: '생명정보 실습 20주제' }
      ] },
    { id: 'play', name: '놀이', desc: '게임과, 재미로 만든 것들.', img: IMG + 'play.webp',
      items: [
        { pid: 'gugutop', t: '구구탑', s: '가족 전용 · 입장 암호', kind: 'text', href: 'https://gugutop.seoks.app/', line: '가족이 함께 오르는 99층 탑' },
        { pid: 'omok', t: '오목', s: '별빛 대모험', kind: 'text', href: '/omok/', line: '별빛 아래 100단계 오목' },
        { pid: 'gyeol', t: '결', s: '나의 결, 우리의 결', kind: 'text', href: '/gyeol/', line: '성격 5요인으로 읽는 나와 우리' },
        { pid: 'modum', t: '모둠결', s: '결의 학교판', kind: 'text', href: '/gyeol/modum/#/', line: '학생들의 결을 보고 조를 짠다' }
      ] },
    { id: 'stroll', name: '산책', desc: '읽은 책, 품은 질문, 배운 것.', img: IMG + 'stroll.webp',
      items: [
        { pid: 'question', t: 'Seok’s Question', s: '질문 하나, 여러 학문', kind: 'text', href: '/question/' },
        { pid: 'dangol', t: '단골 책방', s: '열쇠로 여는 서가', kind: 'text', href: '/dangol/', line: '칸마다 고른 맞춤 서가' },
        { pid: 'aimanual', t: 'AI 사용설명서', s: '따라 하는 매뉴얼', kind: 'text', href: '/ai-manual/', line: '카드 한 장씩 따라 하는 AI 활용' }
      ] }
  ];
  var TODAY = [
    { pid: 'seoks', time: '06:30', name: '증시 풍향계', href: '/seoks/?tab=wind' },
    { pid: 'news', time: '07:00', name: 'Seok’s Paper', href: '/news/' },
    { pid: 'bridge', time: '08:30', name: 'Seok’s Bridge', href: '/desk/' },
    { pid: 'seokonomy', time: '토 07:30', name: 'SEOKONOMY', href: '/news/seokonomy/' }
  ];

  var root = document.getElementById('app');
  var scope = document.documentElement.getAttribute('data-scope') || '';
  var live = {}; // pid -> {date, line, badge, cover, at}

  function kstToday() {
    var d = new Date(Date.now() + 9 * 3600 * 1000);
    return d.toISOString().slice(0, 10);
  }
  function dateLabel() {
    var d = new Date(Date.now() + 9 * 3600 * 1000);
    var w = '일월화수목금토'.charAt(d.getUTCDay());
    return d.getUTCFullYear() + '년 ' + (d.getUTCMonth() + 1) + '월 ' + d.getUTCDate() + '일 ' + w + '요일';
  }
  function md(date) { return date ? (+date.slice(5, 7)) + '.' + (+date.slice(8, 10)) : ''; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function getJSON(u) { return fetch(u, { cache: 'no-store' }).then(function (r) { if (!r.ok) throw r.status; return r.json(); }); }
  function lastKey(obj) { // summaries.json 한 프로그램: 키 앞 날짜가 가장 늦은 것
    var best = null;
    Object.keys(obj || {}).forEach(function (k) { if (!best || k.slice(0, 10) >= best.slice(0, 10)) best = k; });
    return best ? { key: best, date: best.slice(0, 10), text: obj[best] } : null;
  }
  function isNew(pid) {
    var x = live[pid]; if (!x) return false;
    var t = kstToday();
    return (x.at && x.at.slice(0, 10) === t) || x.date === t;
  }

  /* ---------- 화면 ---------- */
  var view = scope || (location.hash.replace('#', '') || 'home');
  function sec(id) { for (var i = 0; i < SECTIONS.length; i++) if (SECTIONS[i].id === id) return SECTIONS[i]; return null; }
  if (view !== 'home' && !sec(view)) view = 'home';

  function svgFor(kind) {
    if (kind === 'line') return '<polyline points="0,70 25,62 50,66 75,48 100,52 125,34 150,40 175,22 200,26" fill="none" stroke="#5FB49C" stroke-width="2.5" vector-effect="non-scaling-stroke"/><polyline points="0,74 50,70 100,62 150,56 200,50" fill="none" stroke="#6B6E74" stroke-width="1.5" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>';
    if (kind === 'gauge') return '<path d="M20 80 A40 40 0 0 1 100 80" fill="none" stroke="#3A3D42" stroke-width="10"/><path d="M20 80 A40 40 0 0 1 72 42" fill="none" stroke="#5FB49C" stroke-width="10"/><path d="M110 80 A40 40 0 0 1 190 80" fill="none" stroke="#3A3D42" stroke-width="10"/><path d="M110 80 A40 40 0 0 1 135 45" fill="none" stroke="#D9A441" stroke-width="10"/>';
    return '<rect x="10" y="40" width="18" height="50" fill="#5FB49C"/><rect x="40" y="25" width="18" height="65" fill="#5FB49C"/><rect x="70" y="50" width="18" height="40" fill="#6B6E74"/><rect x="100" y="15" width="18" height="75" fill="#5FB49C"/><rect x="130" y="35" width="18" height="55" fill="#6B6E74"/><rect x="160" y="28" width="18" height="62" fill="#5FB49C"/>';
  }
  function thumb(c) {
    var x = live[c.pid] || {};
    if (c.kind === 'pub') {
      var src = x.cover || c.img;
      return '<span class="thumb"><img src="' + esc(src) + '" data-fb="' + esc(c.img) + '" alt="' + esc(c.t) + ' 표지" loading="lazy">' +
        (x.badge ? '<span class="badge">' + esc(x.badge) + '</span>' : '') + '</span>';
    }
    if (c.kind === 'text') {
      return '<span class="thumb txt"><span class="txt-t">' + esc(c.t) + '</span><span class="txt-i" aria-hidden="true">' + esc(c.t.charAt(0)) + '</span></span>';
    }
    return '<span class="thumb scr" aria-hidden="true"><span class="dots"><span></span><span></span><span></span></span><svg viewBox="0 0 200 90" preserveAspectRatio="none">' + svgFor(c.kind) + '</svg></span>';
  }
  function card(c) {
    var x = live[c.pid] || {};
    var line = x.line || c.line || '';
    var ext = /^https?:/.test(c.href);
    return '<a class="card" href="' + esc(c.href) + '"' + (ext ? ' rel="noopener"' : '') + '>' + thumb(c) +
      '<span class="cap"><span class="cap1"><b class="cname' + (c.kind === 'text' ? ' t' : '') + '">' + esc(c.t) + '</b>' +
      '<span class="csub cut">' + esc(c.s) + '</span>' + (isNew(c.pid) ? '<span class="new">오늘</span>' : '') + '</span>' +
      '<span class="cline cut">' + esc(line) + '</span></span>' +
      '<svg class="go" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M5 3h8v8M13 3L3 13" fill="none" stroke="currentColor" stroke-width="1.5"/></svg></a>';
  }
  function latestFor(s) {
    if (s.id === 'market') { var b = live.bridge; return b && b.line ? 'Bridge · ' + b.line : '아침마다 새로'; }
    if (s.id === 'magazine') {
      var a = live.bios, n = live.nova;
      return [a && a.badge ? 'BIOS ' + a.badge.split(' · ')[0] : '', n && n.badge ? 'Nova ' + n.badge.split(' · ')[0] : ''].filter(Boolean).join(' · ') || '매주 새 호';
    }
    if (s.id === 'stroll') { var q = live.question; return q && q.badge ? '최근 · ' + q.badge.split(' · ')[0] + ' 질문' : s.items.map(function (i) { return i.t; }).join(' · '); }
    return s.items.map(function (i) { return i.t; }).slice(0, 3).join(' · ');
  }

  function render() {
    var cur = sec(view);
    var tabs = scope ? [] : [{ id: 'home', name: '오늘' }].concat(SECTIONS);
    var h = '';
    h += '<header class="wrap"><div class="top"><span>' + esc(dateLabel()) + '</span>';
    if (scope) h += '<span class="top-r"><span class="addr-s">seoks.app/' + esc(scope) + '</span><a class="all" href="/">Seoks 전체 보기 →</a></span>';
    else h += '<span>seoks.app</span>';
    h += '</div><div class="mast"><a class="logo" href="' + (scope ? '/' + scope + '/' : '/') + '" aria-label="Seoks 첫 화면" style="text-decoration:none">Seoks</a><p class="tag">매일 한 뼘씩, 세상 읽기</p></div></header>';
    if (!scope) {
      h += '<nav class="wrap nav" aria-label="섹션"><div class="nav-in">';
      tabs.forEach(function (t) { h += '<button class="tab" data-go="' + t.id + '"' + (view === t.id ? ' aria-current="page"' : '') + '>' + esc(t.name) + '</button>'; });
      h += '</div></nav>';
    }
    h += '<main class="wrap main">';
    if (view === 'home') {
      h += '<section class="today" aria-label="오늘 나온 것"><h2>오늘 나온 것<span>시각순</span></h2>';
      TODAY.forEach(function (r, i) {
        var x = live[r.pid] || {};
        var cls = 'tcell' + (i === 0 ? ' c1' : '') + (i % 2 ? '' : ' odd') + (i > 1 ? ' low' : '');
        var when = isNew(r.pid) ? '' : (x.date ? '<em>' + md(x.date) + '</em>' : '');
        h += '<a class="' + cls + '" href="' + r.href + '"><span class="ttime">' + esc(r.time) + when + '</span><span class="tname cut">' + esc(r.name) + '</span><span class="tline cut">' + esc(x.line || '') + '</span></a>';
      });
      h += '</section><div class="shelf">';
      SECTIONS.forEach(function (s, i) {
        var cls = 'scard' + (i < 2 ? ' lead' : '') + (i === SECTIONS.length - 1 ? ' last' : '');
        h += '<button class="' + cls + '" data-go="' + s.id + '"><img class="simg" src="' + s.img + '" alt="' + esc(s.name) + ' 섹션 사진"><span class="stxt"><span class="sname">' + esc(s.name) + '</span><span class="sdesc cut">' + esc(s.desc) + '</span><span class="slatest cut">' + esc(latestFor(s)) + '</span></span></button>';
      });
      h += '</div>';
    } else if (cur) {
      h += '<div class="shead"><h1>' + esc(cur.name) + '</h1><span class="cut">' + esc(cur.desc) + '</span></div>';
      if (!cur.items.length) h += '<div class="empty"><p>아직 올린 자료가 없습니다.</p></div>';
      else {
        var n = cur.items.length;
        h += '<div class="cards' + (n <= 4 ? ' n' + n : '') + '">' + cur.items.map(card).join('') + '</div>';
      }
    }
    h += '</main>';
    root.innerHTML = h;
    document.title = (cur ? cur.name + ' · ' : '') + 'Seoks';
    Array.prototype.forEach.call(root.querySelectorAll('img[data-fb]'), function (im) {
      im.addEventListener('error', function () { if (im.src.indexOf(im.getAttribute('data-fb')) < 0) im.src = im.getAttribute('data-fb'); });
    });
  }

  root.addEventListener('click', function (e) {
    var b = e.target.closest('[data-go]'); if (!b) return;
    view = b.getAttribute('data-go');
    if (view === 'home') history.pushState(null, '', location.pathname); else location.hash = view;
    render(); window.scrollTo(0, 0);
  });
  window.addEventListener('hashchange', function () { if (scope) return; var v = location.hash.replace('#', '') || 'home'; if (v !== view) { view = sec(v) ? v : 'home'; render(); } });
  window.addEventListener('popstate', function () { if (scope) return; var v = location.hash.replace('#', '') || 'home'; view = sec(v) ? v : 'home'; render(); });

  render();

  /* ---------- 실제 자료 읽기(실패해도 화면은 그대로) ---------- */
  function done() { render(); }
  var jobs = [];
  jobs.push(getJSON('/summaries.json').then(function (S) {
    ['news', 'seoks', 'guru13f', 'bios', 'nova', 'question', 'seokonomy'].forEach(function (pid) {
      var k = lastKey(S[pid]); if (!k) return;
      live[pid] = live[pid] || {};
      if (!live[pid].line) live[pid].line = k.text;
      if (!live[pid].date) live[pid].date = k.date;
    });
    if (S.seoks) { var w = lastKey(S.seoks); live.seoks = { date: w.date, line: w.text }; }
  }).catch(function () {}));
  jobs.push(getJSON('/core/bridge/hub.json').then(function (j) {
    live.bridge = { date: j.date, at: j.publishedAt ? new Date(new Date(j.publishedAt).getTime() + 9 * 3600 * 1000).toISOString() : '', line: j.title || j.summary || '' };
  }).catch(function () {}));
  jobs.push(getJSON('/news/data/index.json').then(function (j) {
    var e = (j.editions || [])[0]; if (!e) return;
    live.news = live.news || {};
    live.news.date = e.date; live.news.badge = '제' + e.issue + '호 · ' + md(e.date);
    live.news.cover = '/news/data/covers/' + e.date + '.jpg';
    if (!live.news.line) live.news.line = (e.lead || '').split('. ')[0];
  }).catch(function () {}));
  jobs.push(getJSON('/news/seokonomy/data/index.json').then(function (j) {
    var e = (j.issues || [])[0]; if (!e) return;
    live.seokonomy = { date: e.date, at: e.publishedAt || '', badge: '제' + e.issue + '호 · ' + md(e.date), line: e.headline || '' };
  }).catch(function () {}));
  jobs.push(getJSON('/bios/issues/index.json').then(function (arr) {
    var e = arr[arr.length - 1]; if (!e) return;
    live.bios = { date: e.date, badge: e.label + ' · ' + md(e.date), cover: '/bios/img/' + e.date + '/cover.webp', line: e.title };
  }).catch(function () {}));
  jobs.push(getJSON('/nova/editions/index.json').then(function (j) {
    var now = Date.now();
    var list = (j.issues || []).filter(function (e) { return !e.publishAt || Date.parse(e.publishAt) <= now; });
    var e = list[list.length - 1]; if (!e) return;
    live.nova = { date: e.date, badge: (e.label || ('제' + e.no + '호')).split(' · ')[0] + ' · ' + md(e.date), line: e.title };
  }).catch(function () {}));
  jobs.push(getJSON('/question/data/index.json').then(function (j) {
    var qs = (j.questions || []).slice().sort(function (a, b) { return b.no - a.no; });
    var e = qs[0]; if (!e) return;
    live.question = { date: e.date, badge: 'Q' + (e.no < 10 ? '0' : '') + e.no + ' · ' + md(e.date), line: e.title };
  }).catch(function () {}));
  Promise.all(jobs).then(done);
})();
