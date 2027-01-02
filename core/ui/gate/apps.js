// 검사할 앱과 그 앱에서 볼 화면. 새 앱은 여기에 한 묶음을 더하면 검사와 배포 문이 함께 걸린다.
//  앱 이름과 화면 코드의 자리는 units.json(배포 문 hold.py가 함께 읽는다)
//  pages 열 주소. (J) => [...]: J('경로')로 자료를 읽어 글이 가장 긴 회사를 고른다
//  menu  앱 안의 큰 메뉴. pages에 이미 따로 적은 화면이라 다시 누르지 않는다
//  tabs  세로 길이를 견줄 탭 단추. 안 적으면 menu, 그것도 없으면 맨 위 탭 줄을 스스로 찾는다
//  even  1이면 탭 높이(tabs.js)가 틀렸을 때 막는다. 없으면 알리기만 한다. 탭을 고르게 고친 앱부터 1을 적는다. 비공개 시안(--dir)은 0이라고 적지 않은 한 늘 막는다
//  skip  검사하지 않을 자리. 까닭을 꼭 적는다
const len = o => typeof o === 'string' ? o.length : o && typeof o === 'object' ? Object.values(o).reduce((a, v) => a + len(v), 0) : 0;
const top = (rows, k, n = 1) => [...rows].sort((a, b) => k(b) - k(a)).slice(0, n);
const uniq = a => [...new Set(a.filter(Boolean))];
// 회사 고르기: 답의 종류마다 글이 가장 긴 하나, 이름이 가장 긴 하나, 값이 가장 비싼 하나(숫자 자릿수)
const pick = (rows, kind, name, px) => uniq([...uniq(rows.map(kind)).map(k => top(rows.filter(r => kind(r) === k), len)[0].t), top(rows, r => (r[name] || '').length)[0].t, top(rows, r => +r[px] || 0)[0].t]);

const APPS = {
  pb: {
    tabs: 'header nav a',
    pages: J => ['/pb/', '/pb/#future', '/pb/#market', '/pb/#company', '/pb/#chart', ...pick(J('pb/board.json').rows, r => r.buy.a + r.sell.a, 'n', 'px').map(t => '/pb/#' + t), ...J('pb/board.json').later.slice(0, 1).map(r => '/pb/#' + r.t), ...(J('pb/extra.json').fresh || []).slice(0, 1).map(r => '/pb/#company-' + r.t)],
  },
  ta: {
    menu: 'header nav a',
    pages: J => { const d = J('ta/data/index.json'), i = k => d.cols.indexOf(k), R = d.rows.map(r => ({ t: r[0], n: r[1], state: r[i('state')], stage: r[i('stage')], px: r[i('close')] })); return ['/ta/', '/ta/#record', ...pick(R, r => r.state, 'n', 'px').map(t => '/ta/#' + t), ...uniq(R.map(r => r.stage)).map(s => '/ta/#' + R.find(r => r.stage === s).t).slice(0, 3)]; },
  },
  tech: {
    // 자리마다 이름이 가장 긴 회사, 주가가 가장 비싼 회사, 상장한 지 얼마 안 된 회사, 지수
    pages: J => { const d = J('tech/data/index.json'), R = d.rows.map(r => ({ t: r[0], n: r[1], px: r[2], st: r[4] })); return ['/tech/', '/tech/#지도', '/tech/#관심', '/tech/chart.html#SPY', ...pick(R, r => r.st, 'n', 'px').map(t => '/tech/#' + t)]; },
  },
  fund: {
    menu: 'nav a',
    pages: J => { const IX = J('fund/index.json'), R = IX.rows, G = Object.assign({}, ...[0, 1, 2, 3, 4, 5, 6, 7].map(i => J(`fund/g${i}.json`))), ok = R.filter(r => G[r.t]); let H = {}; try { H = J('fund/heard.json').rows; } catch { /* 소식이 아직 없다 */ } return ['/fund/', '/fund/#/map', '/fund/#/trust', ...(IX.fresh || []).map(x => '/fund/#' + x.t.toLowerCase()), ...top(Object.entries(H), x => len(x[1]) + 1000 * x[1].length, 2).map(x => '/fund/#' + x[0].toLowerCase()), ...R.filter(r => r.newq && G[r.t]).slice(0, 1).map(r => '/fund/#' + r.t.toLowerCase()), ...pick(ok.map(r => ({ t: r.t, n: r.n, px: r.price, e: `${r.entry}/${r.holder}`, g: G[r.t] })), r => r.e, 'n', 'px').map(t => '/fund/#' + t.toLowerCase())]; },
  },
  regime: {
    menu: '#tabs button',
    pages: () => ['', '?in=call'].flatMap(q => ['now', 'why', 'past', 'trust'].map(h => `/regime/${q}#${h}`)),
  },
  brief: {
    menu: '.top .tab', edge: '.nf-side p,.nf-key p,.nf-con p,.hn-d p,.hn-d li,.po-th,.ne-c li,.nf-ov p',
    fill: '.nf-side,.nf-key,.nf-buy,.nf-mv,.nf-con',
    // 새 첫 장(layout 3)과 순위판(layout 4, 12/29 호부터)은 탭이 없다: 첫 장, 기사마다 한 화면, 지난 호 두 화면을 본다
    pages: J => {
      const d = J('core/brief/editions/index.json').editions[0].edition, e = J(`core/brief/editions/${d}.json`);
      const h = e.layout >= 3 ? ['front', ...(e.front.editorial ? [`front/${d}/0`] : []), ...e.front.hot.map((_, i) => `front/${d}/${i + 1}`), 'front/2026-12-25', 'hot/2026-12-25'] : ['front', 'hot', 'brief', 'desk', 'earn', 'etf', 'chart', 'port', 'chart/NVDA', ...pick(J('pb/board.json').rows, r => r.buy.a, 'n', 'px').slice(0, 2).map(t => 'chart/' + t)];
      // 순위판(새 총평 칸)이 아직 공개되지 않은 날에도 견본 판(core/brief/sample/layout4.json)으로 두 엔진에서 본다
      const S = 'core/brief/sample/layout4.json', p = (e.front.editorial || {}).essay ? [] : J(S), s = p.front ? ['front', `front/${p.edition}/0`, ...p.front.hot.map((_, i) => `front/${p.edition}/${i + 1}`)] : [];
      // 쉬는 날 공부거리(front.kind 'study') 견본: 표지와 첫 장, 끝 장
      const U = 'core/brief/sample/study.json', q = J(U), u = ['front', `front/${q.edition}/1`, `front/${q.edition}/${q.front.hot.length}`];
      return [...h.map(x => '/brief/#' + x), ...s.map(x => `/brief/?file=../${S}#` + x), ...u.map(x => `/brief/?file=../${U}#` + x)];
    },
  },
  // 잠긴 앱: 문에서는 비밀번호 화면만 본다. 내용은 out.json을 넣은 폴더로 따로 본다: gate.js mapfull --dir <폴더>
  map: {
    tabs: '#nav button,#nav a',
    pages: () => ['/map/'],
  },
  mapfull: {
    name: '노선도 내용', private: 1, own: [], uses: [],
    pages: () => ['', 'way', 'l1', 'a18', 'a5', 'life', 'life1', 'life2', 'acct', 'sched', 'sched1', 'sched2', 'sched3', 'rule', 'hole', 'hole1', 'more'].map(h => '/#' + h),
  },
  // Seoks Daily도 잠긴 앱이다. 내용은 core/daily/preview.py가 묶은 폴더로 본다: gate.js dailyfull --dir <폴더>
  daily: { pages: () => ['/daily/'] },
  dailyfull: { name: 'Seoks Daily 내용', private: 1, own: [], uses: [], even: 1, tabs: '#tabs a', pages: () => ['front', 'a1', 'a2', 'a3', 'ind', 'res', 'r1', 'r2', 'flow'].map(h => '/#' + h) },
  // 목록에 없는 화면 하나: gate.js any --url /wealth/ --only tabs
  any: { name: '고른 화면', private: 1, own: [], uses: [], even: 1 },
  // 비공개 시안: node core/ui/gate/gate.js call --dir <묶은 폴더>
  call: {
    name: '석스 콜 시안', private: 1, own: [], uses: [],
    menu: 'header nav a',
    pages: J => ['/', '/#future', '/#market', '/#company', '/#chart', ...pick(J('board.json').rows, r => r.buy.a, 'n', 'px').map(t => '/#' + t)],
  },
  // 자산관리사 시안: 로그인 뒤 화면이라 --dir로 본다. --dir 없이 돌리면 장부가 없어 빈 화면을 잰다. 묶은 폴더는 비공개 장부 wealth/council/20261225-화면시안
  wealth: {
    name: '자산관리사 시안', private: 1, own: [], uses: [],
    tabs: '#top .tabs button', menu: '#top .tabs button',
    pages: () => ['today', 'acc', 'why', 'goal', 'perf'].map(h => '/wealth/#' + h),
  },
  // 석코노미 새 화면: 새 호가 토요일 대기판에만 있어 배포 문이 아니라 --dir로 본다. 폴더 만드는 법은 비공개 장부 seokonomy/n3-fix/layout/gate.sh
  seokonomy: {
    even: 0, // 12/26(토) 08:35 제작이 끝난 뒤에 지운다. 그 전에는 알리기만 한다
    name: '석코노미', private: 1, own: [], uses: [],
    menu: '#tabs button',
    pages: () => ['cover', 'must', 'only', 'reports', 'power', 'deep3', 'fore', 'fore-read', 'fore-odds', 'fore-cal', 'fore-split', 'fore-score', 'week'].map(h => '/seokonomy/new/#' + h),
  },
};
const U = require('./units.json'); for (const k in U) Object.assign(APPS[k], U[k]);
module.exports = opt => { APPS.any.pages = () => [opt('url') || '/']; if (opt('dir')) for (const k in APPS) APPS[k].even ??= 1; return APPS; };
