/* (석스 브리프 Wind 탭 — desk/wind.js를 12/7 그대로 복사, 경로 /seoks/ 절대 경로라 고칠 곳 없음)
   Bridge Wind 탭 — 증시 풍향계를 Bridge 안에 녹여 넣기 (12/2 선생님)
   "풍향계를 다시 들어가서 볼일이 없으니 억지로 가져온 느낌이 아니라 여기에 딱 들어맞게"
   "증시 풍향계의 내용은 두더라도 좀 더 직관적이고 보기 편하게"

   방식: 풍향계 앱의 원본 코드(/seoks/assets/app.js)와 모양(style.css)을 브라우저에서 읽어
   ① 자료 경로를 /seoks/로, ② Bridge 탭과 겹치는 이름(.tab)을 바꾸고, ③ 어두운 남색 바탕 색을 Bridge의 밝은 바탕 색으로 바꿔
   iframe 없이 이 탭 안에 바로 그린다. 내용·계산은 풍향계 저장소 한 곳에서만 고친다(여기는 번역만).
*/
(() => {
  const BASE = '/seoks/';
  // 어두운 바탕용 글자·선 색 → 밝은 바탕용(차트·SVG가 코드 안에 직접 쓴 색)
  const COLOR = {
    '#98acd0': '#5b6b75', '#dfe7f7': '#2c3d48', '#e8eef8': '#2c3d48', '#f5f8ff': '#14232e', '#c6d4ee': '#3d4f5c',
    '#3a5890': '#dde4e7', '#8ea3cc': '#6b7b85', '#f5cf6a': '#9a7420', '#ffe08a': '#9a7420', '#3ee0a1': '#1f8a5b',
    '#ff7b8a': '#c2401c', '#a9b6cf': '#56656e', '#334155': '#cbd5d9', '#475569': '#9aa8b0', '#cbd5e1': '#7a8992',
    '#7dd3fc': '#2b86c5', '#fbbf24': '#c9971c', '#6ee7a0': '#2f9e63', '#a3e635': '#6b9a12',
    // 5단계 색(2026-12-02 Fable 협의안 — 심리 TCC·유동성 LQC의 밝은 화면 짝)
    '#4d8dff': '#1d4ed8', '#5ee0ff': '#0ea5e9', '#8493ab': '#94a3b8', '#ff9f45': '#f97316', '#ff5a5f': '#dc2626',
    '#d9691e': '#9a3412', '#ffc21f': '#f5a400', '#8ff5e6': '#12b5cb', '#22d3ee': '#0b6e86',
    // 유동성 12지표 차트(2026-12-02): 지표 선·나스닥 선·눈금선
    '#6ea8ff': '#2456c8', '#ff9d5c': '#c2410c', '#2a3f6b': '#e6ecef',
  };
  // Bridge 색 체계로 다시 칠하는 변수(풍향계 style.css의 :root 변수를 덮음)
  const THEME = `--bg:transparent;--panel:#ffffff;--card:#f6f8f9;--card2:#eef2f3;--line:#dde4e7;--line2:#cbd5d9;
    --text:#14232e;--sub:#1f2e38;--muted:#3a4852;--gold:#9a7420;--gold2:#7d5e18;--up:#1f8a5b;--down:#c2401c;--accent:#2456c8;`;

  // 색 바꾸기 규칙: 어두운 바탕색 → 아주 옅은 같은 빛깔, 밝은 글자색 → 진한 먹색, 파스텔 글자색 → 진하게
  const hex = c => { c = c.replace('#', ''); if (c.length === 3) c = c.split('').map(x => x + x).join(''); return [0, 2, 4].map(i => parseInt(c.slice(i, i + 2), 16)); };
  const toHex = a => '#' + a.map(v => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
  const lum = c => { const [r, g, b] = hex(c); return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255; };
  const mix = (c, to, t) => { const a = hex(c), b = hex(to); return toHex(a.map((v, i) => v + (b[i] - v) * t)); };
  function relight(prop, c) {
    const L = lum(c);
    if (/^(background|background-color|border|border-[a-z-]+|box-shadow|outline|fill)$/.test(prop)) return L < 0.38 ? mix(c, '#ffffff', 0.86) : c;
    if (prop === 'color') return L > 0.78 ? '#14232e' : L > 0.5 ? mix(c, '#000000', 0.6) : c;
    return c;
  }
  // 5단계 알약·띠·큰 숫자·히트맵의 밝은 화면 값(2026-12-02 선생님 "색이 안 보인다, 글씨도" → Fable 협의안, WCAG 대비 4.8 이상).
  // 자동 색 바꾸기(fixCssColors)를 거치지 않고 맨 뒤에 붙인다.
  const W5 = '.wwrap .wapp';
  const LV = {tc1: ['#1d4ed8', '#ffffff', '#1d4ed8', '#1d4ed8'], tc2: ['#0ea5e9', '#06141f', '#0ea5e9', '#0369a1'], tc3: ['#cfd8e3', '#14232e', '#94a3b8', '#475569'],
    tc4: ['#f97316', '#1a0d02', '#f97316', '#c2410c'], tc5: ['#dc2626', '#ffffff', '#dc2626', '#b91c1c'],
    lq1: ['#9a3412', '#ffffff', '#9a3412', '#9a3412'], lq2: ['#f5a400', '#1f1300', '#f5a400', '#946200'], lq3: ['#cfd8e3', '#14232e', '#94a3b8', '#475569'],
    lq4: ['#12b5cb', '#03181f', '#12b5cb', '#0e7490'], lq5: ['#0b6e86', '#ffffff', '#0b6e86', '#0b6e86']};   // [알약 바탕, 알약 글씨, 띠, 큰 숫자]
  const LEVEL_CSS = Object.entries(LV).map(([k, [bg, fg, band, ink]]) =>
    `${W5} .pill.${k},${W5} .hm .cl.lv.${k}{background:${bg}!important;color:${fg}!important${k.endsWith('3') ? ';box-shadow:inset 0 0 0 1px #8493ab' : ''}}` +
    `${W5} .tile.band.${k}{border-left:4px solid ${band}!important}${W5} .ink.${k}{color:${ink}!important;filter:none!important}`).join('') +
    `${W5} .pill{font-size:12.5px!important;font-weight:700!important;padding:3px 10px!important}${W5} .pill.nodata{background:#e2e8ec!important;color:#3a4852!important}` +
    `${W5} .tile .n{font-size:13.5px!important;font-weight:600!important;color:#3a4852!important}${W5} .tile .v{font-size:26px!important;font-weight:800!important;color:#14232e!important}` +
    `${W5} .tile .f{font-size:12px!important;font-weight:500;color:#44525b!important}${W5} .tile .f .up{color:#12703f!important;font-weight:700}${W5} .tile .f .down{color:#b3261e!important;font-weight:700}` +
    `${W5} .tile .v .ob{font-size:11px!important;font-weight:700!important;color:#7a4b00!important;background:#ffedc2!important;padding:1px 6px!important;border-radius:4px!important}` +
    `@media (max-width:560px){${W5} .tile .v{font-size:21px!important}}` +
    // 돈의 4가지 측면 A~D·지표 묶음 이름(12/2 19:15 "글자색 바꿔줘"), 게이지 구간 이름, 12지표 차트 카드
    `${W5} .catlb,${W5} .cat .cn{color:#1f3f8a!important;font-weight:800!important}${W5} .gz-lab{fill:#14232e!important;stroke:none!important}` +
    `${W5} .lqh4{color:#14232e!important}${W5} .lqh4 .w{color:#5b6b75!important}${W5} .lqmean{color:#3a4852!important}${W5} .lqchg{color:#44525b!important}` +
    `${W5} .lqnow .v{color:#14232e!important;font-size:24px!important}${W5} .lqnow .ob{color:#7a4b00!important;background:#ffedc2!important}` +
    `${W5} .lqtip{background:#fff!important;border:1px solid #cbd5d9!important;color:#14232e!important;box-shadow:0 4px 14px rgba(20,35,46,.12)!important}${W5} .lqtip .d{color:#5b6b75!important}` +
    // 미국 증시 현황 지수 카드의 '전일 …' 표(12/2 20:34 "검은 바탕이라 안이 안 보임 → 흰 글씨"), 대표 신고가 '왜 신고가인가'
    `${W5} .ich-bl{color:#fff!important;font-weight:600!important}` +
    `${W5} .fc .why{background:#fff7e0!important;border-left:3px solid #9a6400!important;color:#14232e!important}${W5} .fc .why .k{color:#7a4b00!important;font-weight:800!important}` +
    `${W5} .lqfold::after{color:#44525b!important;border-color:#cbd5d9!important}${W5} .lqrg select{background:#fff!important;color:#14232e!important;border:1px solid #cbd5d9!important}`;
  const fixCssColors = css => css.replace(/([a-z-]+)\s*:\s*([^;{}]+)/g, (m, prop, val) =>
    prop.startsWith('--') ? m : `${prop}:${val.replace(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b/g, c => relight(prop, c))}`);
  const load = src => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  const text = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(r.status); return r.text(); });

  // style.css의 모든 규칙을 .wwrap .wapp 안으로 가둔다(Bridge 화면을 건드리지 않게)
  function scopeCss(css, scope) {
    css = css.replace(/\/\*[\s\S]*?\*\//g, '');
    let out = '', i = 0;
    const rule = (sel, body) => {
      const s = sel.trim();
      if (!s) return '';
      if (s.startsWith('@keyframes') || s.startsWith('@font-face')) return `${s}{${body}}`;
      if (s.startsWith('@media') || s.startsWith('@supports')) return `${s}{${scopeCss(body, scope)}}`;
      const sels = s.split(',').map(x => x.trim()).map(x => {
        if (x === ':root' || x === 'html' || x === 'body' || x === '*') return x === '*' ? `${scope} *` : scope;
        return `${scope} ${x.replace(/^(html|body)\s+/, '')}`;
      });
      return `${[...new Set(sels)].join(',')}{${body}}`;
    };
    while (i < css.length) {
      const open = css.indexOf('{', i);
      if (open < 0) break;
      const sel = css.slice(i, open);
      let depth = 1, j = open + 1;
      while (j < css.length && depth) { if (css[j] === '{') depth++; else if (css[j] === '}') depth--; j++; }
      out += rule(sel, css.slice(open + 1, j - 1));
      i = j;
    }
    return out;
  }

  function fixCode(js) {
    js = js.replace(/(["'`])data\//g, `$1${BASE}data/`).replace(/(["'`])assets\//g, `$1${BASE}assets/`);
    // 12/4 선생님 "섹터 강도 누르면 차트 안에 수치가 없음": 지난 값 차트 목록(data/db/catalog.json)의 file이 'data/db/…' 상대 경로라
    // Bridge 주소(/desk/) 기준으로 읽혀 44개 지표 차트가 모두 비었다 → getJSON이 받는 상대 경로도 /seoks/로 돌린다
    js = js.replace(/async function getJSON\(url\) \{/, `async function getJSON(url) { if (/^data\\//.test(url)) url = "${BASE}" + url;`);
    // 12/9 석스님 16번: 신고가 TOP40 표에 수익률 열·정렬(값은 위 BRIEF_* — 원본 코드가 바뀌어 못 찾으면 그대로 둔다)
    const T40 = [['${th("chg", "등락", "r")}</tr>', '${th("chg", "1일", "r")}${window.BRIEF_T40H ? window.BRIEF_T40H(th) : ""}</tr>'],
      ['"M"}</td><td class="r ${cls(r.chg)} num">${sgn(r.chg, 2, "%")}</td></tr>', '"M"}</td><td class="r ${cls(r.chg)} num">${sgn(r.chg, 2, "%")}</td>${window.BRIEF_T40R ? window.BRIEF_T40R(r) : ""}</tr>'],
      ['const x = a[k], y = c[k];', 'const x = window.BRIEF_RV ? window.BRIEF_RV(a, k) : a[k], y = window.BRIEF_RV ? window.BRIEF_RV(c, k) : c[k];']];
    const miss = T40.filter(([a]) => js.split(a).length !== 2);   // 셋 다 정확히 한 번씩 있을 때만 바꾼다(일부만 바뀌면 열이 어긋남)
    if (miss.length) console.warn('[브리프] 풍향계 TOP40 원본이 바뀌어 수익률 열을 건너뜀:', miss.map(x => x[0].slice(0, 30)));
    else T40.forEach(([a, b]) => { js = js.replace(a, b); });
    // 21번: 심리·유동성 지표 카드에 기준일자를 늘 — 원본은 그날과 다를 때만 붙였다
    js = js.replace('const ob = obsFor(kind, m.key, i), obTxt = ob && ob !== D()[i] ?', 'const ob = obsFor(kind, m.key, i) || D()[i], obTxt = ob ?');
    // 12/10 석스님 5번: 매크로 보조판 — 제목은 이름만, '읽는 중' 빼고, '3년 중 87%' 대신 뜻(최근 3년 위쪽 끝 근처)으로. 작은 선의 3년 최고·최저 가로선은 auxSpark
    js = js.split('<h3 class="lqh">매크로 보조판 — 점수에는 안 들어갑니다</h3>').join('<h3 class="lqh">매크로 보조판</h3>');
    js = js.split('<div class="cap">매크로 보조판 읽는 중…</div>').join('');
    js = js.split('값 · 1주 변화 · 최근 3년 중 위치(100에 가까울수록 3년 중 높은 쪽).').join('값 · 1주 변화 · 최근 3년 중 어디쯤인가(작은 그래프의 연한 가로선 두 줄이 최근 3년 최고·최저). 점수에는 안 들어갑니다.');
    js = js.split('` <span class="w">3년 중 ${Math.round(p)}%</span>`').join('` <span class="w">${window.POS3Y ? window.POS3Y(p) : "3년 중 " + Math.round(p) + "%"}</span>`');
    js = js.split('` <span class="w">3년 중 ${Math.round(x.pos_3y)}%</span>`').join('` <span class="w">${window.POS3Y ? window.POS3Y(x.pos_3y) : "3년 중 " + Math.round(x.pos_3y) + "%"}</span>`');
    js = js.split('return `${full ? "최근 3년" : `기록 시작(${S.wind.start.slice(2, 7).replace("-", ".")}) 이후`} 중 ${p}백분위`;').join('return window.POS3Y ? window.POS3Y(p, full ? "" : `기록 시작(${S.wind.start.slice(2, 7).replace("-", ".")}) 이후`) : `${full ? "최근 3년" : "기록 시작 이후"} 중 ${p}백분위`;');
    js = js.replace(/"\.tab"/g, '".wtab"');                       // Bridge 탭(.tab)과 섞이지 않게
    js = js.replace(/history\.replaceState\(/g, '(function(){})(');  // Bridge 주소(#wind)를 지우지 않게
    // 풍향계 앱의 Esc 처리(document keydown)는 겹창을 닫아 #modal이 없어도 남는다 — 없으면 그냥 지나가게(12/12 수신기 판정 2)
    js = js.replace('function closeInfo() { $("#modal").classList.remove("on"); }', 'function closeInfo() { const m = $("#modal"); if (m) m.classList.remove("on"); }')
      .split('$("#modal").classList.contains("on")').join('($("#modal") || document.createElement("i")).classList.contains("on")');
    if (js.includes('function closeInfo() { $("#modal")')) console.warn('[브리프] 풍향계 Esc 고침이 안 붙음 — 원본 closeInfo 모양이 바뀜');
    js = js.replace(/#[0-9a-fA-F]{6}\b/g, c => COLOR[c.toLowerCase()] || (lum(c) < 0.38 ? mix(c, '#ffffff', 0.66) : lum(c) > 0.86 ? '#2c3d48' : lum(c) > 0.62 ? mix(c, '#000000', 0.5) : lum(c) > 0.5 ? mix(c, '#000000', 0.28) : c));
    return js;
  }

  // 구간 이름(2026-12-02 19:15 선생님 "도망가, 조심해, 기다려, 천천히 사, 빨리 사로 바꾸고 위치 잘 잡고")
  const ZONE_WORD = [['강한 역풍', '도망가'], ['강한 순풍', '빨리 사'], ['역풍', '조심해'], ['순풍', '천천히 사'], ['무풍', '기다려'],
    ['도망가라', '도망가'], ['조심해라', '조심해'], ['기다려라', '기다려'], ['조금씩 사라', '천천히 사']];
  const PRE = [['역풍·순풍이 뭔가요?', '구간 이름(빨리 사 ~ 도망가)은 무슨 뜻인가요?'], ['(사라 ~ 도망가라)', '(빨리 사 ~ 도망가)'], ['역풍·순풍', '구간 이름'], ['심리(트렌드캐치)', '심리'], ['심리 (트렌드캐치)', '심리'], ['트렌드캐치', '심리']];
  const JOSA = {'이': '가', '은': '는', '을': '를', '과': '와', '으로': '로', '이라': '라', '이다': '다', '이며': '며', '이고': '고'};
  const zoneWord = t => {
    t = PRE.reduce((a, [k, v]) => a.split(k).join(v), t);
    t = ZONE_WORD.reduce((a, [k, v]) => a.split(k).join(v), t);
    t = t.split('문턱').join('경고선');   // 12/9 석스님 13번: '문턱' → '경고선'(받침 같아 조사 그대로)
    return t.replace(/(도망가|조심해|기다려|천천히 사|빨리 사)(['’”]?)(으로|이라|이다|이며|이고|이|은|을|과)(?![가-힣])/g, (m, w, q, j) => w + q + JOSA[j])
            .replace(/(도망가|조심해|기다려|천천히 사|빨리 사)(['’”]?)(이라|이다|이며|이고)/g, (m, w, q, j) => w + q + JOSA[j]);
  };
  function rewordZones(node) {
    const w = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    const hits = [];
    while (w.nextNode()) if (/역풍|순풍|무풍|트렌드캐치|도망가라|조심해라|기다려라|조금씩 사라|문턱/.test(w.currentNode.nodeValue)) hits.push(w.currentNode);
    hits.forEach(n => { n.nodeValue = zoneWord(n.nodeValue); });
  }
  window.WIND_ZONE = zoneWord;
  // 12/2 선생님: 핵심 도표(풍향계·사분면)와 코멘트만 펼치고, 해석·과거·지표 상세는 접어 둔다
  const KEEP = el => el.matches('.wtop, .grid.g2:first-child, .inh, .inh + .grid.g2, .wk, .pts, .wfold, .wfix') ;   // 12/11 외부 검수: .inh = Flow 맨 위 '입력 점검' 줄(빠진 지표·오래된 입력)
  // 사분면: 네 칸을 또렷한 색으로 다시 칠하고 글자·점을 진하게(12/2 "사분면 그래프가 가시성이 떨어짐")
  const QUAD = [['#f4cccc', '#9b1c1c'], ['#f7e0b2', '#7a4d00'], ['#d3ddf3', '#1f3f8a'], ['#c9ebd8', '#14683e']];
  function quad(view) {
    view.querySelectorAll('.quad svg').forEach(svg => {
      if (svg.dataset.qx) return; svg.dataset.qx = 1;
      const rects = [...svg.querySelectorAll('rect')].filter(r => +r.getAttribute('width') > 40 && +r.getAttribute('height') > 40).slice(0, 4);
      rects.forEach((r, i) => r.setAttribute('fill', QUAD[i][0]));
      const texts = [...svg.querySelectorAll('text')];
      texts.slice(0, 8).forEach((t, i) => { t.setAttribute('fill', QUAD[Math.floor(i / 2)][1]); t.setAttribute('opacity', i % 2 ? '.95' : '1'); if (!(i % 2)) t.setAttribute('font-weight', '800'); });
      texts.slice(8).forEach(t => { if (!/^#9a7420$/i.test(t.getAttribute('fill') || '')) t.setAttribute('fill', '#14232e'); });
      svg.querySelectorAll('line').forEach(l => { if (!l.getAttribute('stroke-dasharray') && +(l.getAttribute('opacity') || 1) < 1) { l.setAttribute('stroke', '#3d4f5c'); l.setAttribute('opacity', '.9'); l.setAttribute('stroke-width', '2'); } });
      // 이번 주 점 이름표 칩: 흰 바탕·금색 테두리·진한 글자(12/2 "12/1 심리 3.2 유동성 2.9 잘 안 보여")
      svg.querySelectorAll('.qcur-bg').forEach(r => { r.setAttribute('fill', '#ffffff'); r.setAttribute('stroke', '#9a6400'); r.setAttribute('stroke-width', '2'); });
      svg.querySelectorAll('.qcur-ln').forEach(l => l.setAttribute('stroke', '#9a6400'));
    svg.querySelectorAll('.qcur-tx').forEach(t => { t.setAttribute('fill', '#14232e'); t.setAttribute('font-weight', '800'); t.removeAttribute('stroke'); });
      svg.querySelectorAll('circle').forEach((c, i, all) => { c.setAttribute('stroke', '#ffffff'); c.setAttribute('stroke-width', '1.5'); if (i === all.length - 1) { c.setAttribute('fill', '#9a6400'); } else c.setAttribute('fill', '#4a5a66'); });
    });
  }
  const OPEN = /나스닥|시장의 변화|시장 체력|강세주|앞으로 이렇게/;
  const OPEN_FOLD = /대표 신고가|6지표/;
  // 24번: 매크로 보조판 타일마다 최근 60거래일(약 석 달) 작은 선 — 허브 풀 시계열(core/series/<묶음>.json hist)에서 코드로
  const HUB = '../core/series/';
  let AUX = null;
  const auxData = () => AUX = AUX || (async () => {
    const r = await fetch(HUB + 'us_macro_board.json', {cache: 'no-cache'}).then(x => { if (!x.ok) throw new Error(x.status); return x.json(); });
    const files = [...new Set((r.cards || []).map(c => String(c.id || '').split('.')[0]).filter(Boolean))];
    const F = {}; await Promise.all(files.map(f => fetch(HUB + f + '.json', {cache: 'no-cache'}).then(x => x.ok ? x.json() : null).then(j => F[f] = j).catch(() => {})));
    return (r.cards || []).map(c => {
      const [f, k] = String(c.id || '').split('.'), d = F[f];
      let h = d.hist && d.hist[k === 'vix_term' ? 'vix9d_vix3m' : k];
      if (h && !Array.isArray(h)) h = h.lev;
      if (!d) return {name: c.name, p: null};
      if (k === 'gdpnow' && Array.isArray(d.snap)) { const q = c.quarter || (d.snap[d.snap.length - 1] || [])[1]; h = d.snap.filter(x => x[1] === q).map(x => [x[0], x[2]]); }
      if (!Array.isArray(h) || h.length < 3) return {name: c.name, p: null};
      const end = new Date(String(h[h.length - 1][0]).slice(0, 10) + 'T00:00:00Z').getTime() - 87 * 864e5;
      const p = h.filter(x => new Date(String(x[0]).slice(0, 10) + 'T00:00:00Z').getTime() >= end && x[1] !== null && x[1] !== '' && Number.isFinite(+x[1]));
      const y3 = new Date(String(h[h.length - 1][0]).slice(0, 10) + 'T00:00:00Z').getTime() - 3 * 365.25 * 864e5;
      const r3 = h.filter(x => new Date(String(x[0]).slice(0, 10) + 'T00:00:00Z').getTime() >= y3 && x[1] !== null && x[1] !== '' && Number.isFinite(+x[1])), v3 = r3.map(x => +x[1]);
      const span = r3.length > 20 ? (new Date(String(r3[r3.length - 1][0]).slice(0, 10)) - new Date(String(r3[0][0]).slice(0, 10))) / 3.156e10 : 0;   // 실제로 값이 있는 기간(년)
      return {name: c.name, p: p.length >= 3 ? p : null, hi: span >= .5 ? Math.max(...v3) : null, lo: span >= .5 ? Math.min(...v3) : null, yrs: span, from: r3.length ? String(r3[0][0]).slice(0, 7) : ''};
    });
  })().catch(e => { AUX = null; console.warn('[브리프] 보조판 시계열 못 읽음', e); return []; });
  function sparkSvg(p, r) {
    r = r || {}; const v = p.map(x => +x[1]), band = r.hi != null && r.lo != null && r.hi > r.lo, lo = band ? r.lo : Math.min(...v), hi = band ? r.hi : Math.max(...v), W = 160, H = band ? 40 : 34;
    const xy = v.map((y, i) => [i / (v.length - 1) * W, H - 3 - (hi === lo ? .5 : (y - lo) / (hi - lo)) * (H - 6)]);
    const pts = xy.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' '), up = v[v.length - 1] >= v[0];
    const ln = band ? `<line x1="0" x2="${W}" y1="3" y2="3" class="b3"/><line x1="0" x2="${W}" y1="${H - 3}" y2="${H - 3}" class="b3"/>` : '';
    return `<svg data-fig="aux" data-asof="${String(p[p.length - 1][0]).slice(0, 10)}" data-v="${v[v.length - 1]}" class="bf-msp ${up ? 'u' : 'd'}" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">${ln}<polyline points="${pts}"/><circle cx="${xy[xy.length - 1][0].toFixed(1)}" cy="${xy[xy.length - 1][1].toFixed(1)}" r="2.4"/></svg><span class="bf-msp-l">${String(p[0][0]).slice(5, 10).replace('-', '/')}~${String(p[p.length - 1][0]).slice(5, 10).replace('-', '/')}${band ? ` · 연한 선 = ${r.yrs >= 2.9 ? '최근 3년' : `${String(r.from).replace('-', '.')}부터`} 최고·최저` : ''}</span>`;
  }
  async function auxSpark(view) {
    const box = view.querySelector('#macroaux'); if (!box) return;
    const tiles = [...box.querySelectorAll('.grid.tg > .tile')]; if (!tiles.length || tiles.every(t => t.dataset.sp)) return;
    const S = await auxData(); if (!S.length) return;   // 못 읽었으면 표시 안 하고 다음 그리기 때 다시
    tiles.forEach(t => { if (t.dataset.sp) return; t.dataset.sp = 1; const nm = ((t.querySelector('.n') || {}).textContent || '').trim();
      const m = S.find(x => x && x.name && nm.startsWith(x.name)); if (m && m.p) t.insertAdjacentHTML('beforeend', `<div class="bf-mspw">${sparkSvg(m.p, m)}</div>`); });
  }
  // 12/10 석스님 4번: 풍향계 점수·심리 바람·유동성 바람 계기판을 누르면 지난 흐름(기본 3개월 ≈ 60거래일, 1년·3년·전체 단추) + 구간 경계선.
  // 값은 풍향계 자료(/seoks/data/wind.json dates·w·sent·liq) 그대로 — 다시 모으지 않음. 그림은 브리프 큰 차트 창(desk.js chartOpen).
  let WJ = null;
  const HK = {w: ['증시 풍향계 점수', 'w'], sent: ['심리 바람', 'sent'], liq: ['유동성 바람', 'liq']};
  async function histOpen(k) {
    const BB = window.BRIEF_BOARDS; if (!BB || !BB.chartOpen) return;
    WJ = WJ || await fetch(BASE + 'data/wind.json', {cache: 'no-cache'}).then(x => x.ok ? x.json() : null).catch(() => null);
    if (!WJ) return;
    const [title, col] = HK[k], a = (WJ[col] || []).map((v, i) => [(WJ.dates || [])[i], v]).filter(p => p[0] && p[1] != null && Number.isFinite(+p[1]));
    const zones = k === 'w' ? (WJ.zones || []).map(z => ({from: z.from, name: zoneWord(z.name)})) : [{from: 0, name: '약함'}, {from: 50, name: '셈'}];
    BB.chartOpen(title, a, {label: title, dp: 1, kind: 'pt', per0: 63, range: [0, 100], zones}, null,
      k === 'w' ? '점선 = 구간 경계(30·45·55·70). 풍향계 자료 그대로.' : k === 'sent' ? '심리 바람 = 트렌드캐치를 거꾸로(공포일수록 높음). 점선 = 가운데(50).' : '유동성 바람 = 돈이 넉넉할수록 높음. 점선 = 가운데(50).');
  }
  function histBind(view) {
    const card = view.querySelector('.wcard'); if (!card) return;
    const tag = (el, k) => { if (!el || el.dataset.wh) return; el.dataset.wh = k; el.setAttribute('role', 'button'); el.tabIndex = 0; el.title = '누르면 지난 흐름';
      el.addEventListener('click', ev => { if (ev.target.closest('button,a')) return; histOpen(k); }); el.addEventListener('keydown', ev => { if (ev.key === 'Enter') histOpen(k); }); };
    tag(card.querySelector('.gauge'), 'w'); tag(card.querySelector('.wnow .big'), 'w');
    const wp = card.querySelectorAll('.wparts .wp'); tag(wp[0], 'sent'); tag(wp[1], 'liq');
    if (!card.querySelector('.wh-hint') && card.querySelector('.gauge')) card.querySelector('.gauge').insertAdjacentHTML('afterend', '<p class="wh-hint">계기판·심리·유동성 막대를 누르면 지난 흐름</p>');
  }
  // 16번: 신고가 TOP40 표에 1일·1주·1달·3달·YTD·1년·3년 수익률 열(정렬 가능) — chart/data/hilo.json(r: d1·w1·m1·m3·ytd·y1) + 3년은 종목 파일(chart/data/h/<티커>.json 월봉)
  const RET = {}, Y3 = {}, RCOL = [['w1', '1주'], ['m1', '1달'], ['m3', '3달'], ['ytd', 'YTD'], ['y1', '1년'], ['y3', '3년']];
  // 12/10 석스님 2번 '빈칸 0': Picker 밖 신고가 종목은 서버 core/data/t40_ret.py가 공동 시세 풀(없으면 야후)로 계산한 ret.json에서 — 3년도 같이 옴.
  // 그래도 비면 칸 제목(title)에 까닭(MISS). hilo가 있으면 hilo 먼저(같은 엔진 값).
  const MISS = {}, HILO = new Set(); let LOADFAIL = false;
  const jget = u => fetch(u, {cache: 'no-cache'}).then(x => { if (!x.ok) throw new Error(x.status); return x.json(); });
  const retGet = () => Promise.all([jget('../chart/data/hilo.json').catch(e => (console.warn('[브리프] 수익률(hilo.json) 못 읽음', e), null)), jget('../core/data/t40/ret.json').catch(() => null)])
    .then(([h, t4]) => {
      Object.entries((t4 || {}).list || {}).forEach(([t, v]) => { RET[t] = v; if (v.y3 != null) Y3[t] = v.y3; });
      Object.entries((t4 || {}).miss || {}).forEach(([t, w]) => { MISS[t] = w; });
      if (!t4) LOADFAIL = true;
      Object.entries((h || {}).list || {}).forEach(([t, v]) => { HILO.add(t); const d = Object.assign({}, RET[t] || {}); Object.entries(v.r || {}).forEach(([k, x]) => { if (x != null && x !== '' && Number.isFinite(+x)) d[k] = x; }); RET[t] = d; });
      y3Fill(document);
    });
  retGet();   // 풍향계 화면은 기다리지 않는다 — 오면 표 칸만 채움
  const rv = (r, k) => { const v = k === 'y3' ? Y3[r.t] : k.startsWith('r_') ? (RET[r.t] || {})[k.slice(2)] : r[k]; return v === '' ? null : v; };
  const pc = v => v == null || v === '' || !Number.isFinite(+v) ? '' : (v = +v, `<span class="${v > 0 ? 'up' : v < 0 ? 'down' : ''}">${v > 0 ? '+' : ''}${Math.abs(v) >= 100 ? Math.round(v) : v.toFixed(1)}%</span>`);
  window.BRIEF_RV = rv;
  window.BRIEF_T40H = th => RCOL.map(([k, n]) => th(k === 'y3' ? 'y3' : 'r_' + k, n, 'r hr')).join('');
  const val = (t, k) => k === 'y3' ? Y3[t] : (RET[t] || {})[k];
  const why = (t, k) => MISS[t] ? MISS[t] : RET[t] && RET[t].short && val(t, k) == null ? '상장 기간이 짧아 이 기간 값 없음' : !RET[t] && LOADFAIL ? '수익률 자료(ret.json)를 불러오지 못함' : '';
  const qa = x => String(x).replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
  window.BRIEF_T40R = r => { const t = String(r.t).replace(/[^A-Za-z0-9.\-]/g, ''); return RCOL.map(([k]) => { const v = val(t, k), w = v == null ? why(t, k) : ''; return `<td class="r num hr" data-rt="${t}" data-rk="${k}"${w ? ` title="${qa(w)}"` : ''}>${v == null && w ? '<span style="color:var(--mute)">·</span>' : pc(v)}</td>`; }).join(''); };
  function retFill(root) { root.querySelectorAll('#t40 td[data-rk]').forEach(td => { if (td.textContent && td.textContent !== '·') return; const v = val(td.dataset.rt, td.dataset.rk), w = v == null ? why(td.dataset.rt, td.dataset.rk) : '';
    if (v != null) { td.innerHTML = pc(v); td.removeAttribute('title'); } else if (w) { td.title = w; td.innerHTML = '<span style="color:var(--mute)">·</span>'; } }); }
  // 3년 = 종목 파일 월봉 36개월 — 한 종목 한 번, 동시에 6개까지, 실패하면 다음에 다시
  let y3Busy = 0; const y3Q = [];
  function y3Next() {
    while (y3Busy < 6 && y3Q.length) { const t = y3Q.shift(); y3Busy++;
      fetch(`../chart/data/h/${encodeURIComponent(t)}.json`).then(x => x.status === 404 ? null : x.ok ? x.json() : Promise.reject(x.status)).then(h => {
        const c = h && h.m && h.m.c, last = c && c[c.length - 1], prev = c && c.length >= 37 ? c[c.length - 37] : null;
        Y3[t] = typeof last === 'number' && typeof prev === 'number' && last > 0 && prev > 0 ? (last / prev - 1) * 100 : '';
        retFill(document);
      }).catch(() => { delete Y3[t]; }).finally(() => { y3Busy--; y3Next(); }); }
  }
  function y3Fill(view) {
    view.querySelectorAll('#t40 td[data-rk="y3"]').forEach(td => { const t = td.dataset.rt; if (!(t in Y3) && HILO.has(t)) { Y3[t] = null; y3Q.push(t); } });   // 종목 파일은 hilo 목록(Picker 524종목)에 있는 것만 — 없는 건 404 대신 빈칸
    retFill(view); y3Next();
  }
  function tidy(view) {
    quad(view);
    // 심리 탭: 사분면은 풍향계 탭과 겹치니 빼고, 그 칸에 '10개 지표'를 넣는다
    const tab = (document.querySelector('.wwrap .wtab.on') || {}).dataset?.t;
    if (tab === 'tc') {
      const g = view.querySelector(':scope > .grid.g2'), q = g && g.querySelector('.quad');
      const ind = [...view.querySelectorAll(':scope > .card, :scope > details.wfold > .card')].find(c => /개 지표/.test((c.querySelector('h3') || {}).textContent || ''));
      if (q && ind) { const fold = ind.parentElement.matches('details.wfold') ? ind.parentElement : null; ind.classList.add('wtiles'); q.replaceWith(ind); if (fold) fold.remove(); }
    }
    // 12/12 12:31 석스님 "3.76% 하이일드가 과열이 맞아?": 심리 점수는 스프레드가 좁을수록 '과열'로 부르지만, 수준만 낮고 빠르게 벌어지는 중이면
    // 거꾸로 읽힌다 — 하이일드 칸의 이름표를 뜻대로 풀고, 3개월 속도 경고(풍향계 WARN.hy ⚠ 줄)는 '신용 경계'로 이름을 붙인다. 점수 산식은 그대로(일요 안건 12/11).
    if (tab === 'tc' || tab === 'lq') {
      const HYW = {광기: '매우 낙관(스프레드 아주 좁음)', 과열: '낙관 쪽(스프레드 좁음)', 중립: '보통', 불안: '경계 쪽(스프레드 넓음)', 공포: '공포(스프레드 매우 넓음)'};
      view.querySelectorAll('.tile[data-db="tc_hy"]').forEach(t => {
        const pl = t.querySelector('.f .pill'); if (pl && !pl.dataset.hy) { pl.dataset.hy = 1; pl.textContent = pl.textContent.replace(/(광기|과열|중립|불안|공포)/, m => HYW[m]); }
      });
      view.querySelectorAll('.tile[data-db="tc_hy"] .hyw, .tile[data-db="lq_hy"] .hyw').forEach(w => {
        if (w.dataset.hy) return; w.dataset.hy = 1; w.textContent = w.textContent.replace(/^⚠\s*/, '⚠ 신용 경계 · ');
      });
    }
    // 12/12 12:31 석스님(Desk 미국 증시 현황): 나스닥 종합이 있으니 나스닥100 자리에 필라델피아 반도체, 한국은 Desk 아래 칸에 있으니 위 코스피는 뺀다
    if (tab === 'board') {
      const g5 = view.querySelector('.grid.g5');
      if (g5 && !g5.dataset.bf) {
        g5.dataset.bf = '1';
        const n = g5.querySelector('[data-db="ndx"]'), k = g5.querySelector('[data-db="kospi"]');
        if (k) k.remove();
        const bb = window.BRIEF_BOARDS, sx = bb && bb.soxMini ? bb.soxMini() : '';
        if (n) { if (sx) { n.insertAdjacentHTML('afterend', sx); n.remove(); bb.bind(g5); } else n.remove(); }
        g5.style.gridTemplateColumns = 'repeat(auto-fit, minmax(150px, 1fr))';   // 폰 폭에선 두 줄로
      }
    }
    // 수정판 안내는 맨 아래 작은 글씨로
    view.querySelectorAll('.wcard > .note, .card > .note').forEach(n => { if (!n.classList.contains('wfix') && /^수정판/.test(n.textContent.trim())) { n.classList.add('wfix'); view.appendChild(n); } });
    // 종합의견 상자(심리·유동성 탭) 숨김 — 할 말은 코멘트가 한다
    view.querySelectorAll('.opinion').forEach(n => { if (!n.hidden) n.hidden = true; });
    // 코멘트 바로 아래 '판단 보조…' 안내와 탭 이동 안내는 작게
    [...view.children].forEach((el, i) => {
      if (KEEP(el) || (i === 0)) return;
      if (OPEN.test(((el.querySelector('h3, .mh') || el.firstElementChild || el).textContent || '').slice(0, 30))) return;
      if (el.matches('.note, .wsmall')) { if (!el.classList.contains('wsmall')) el.classList.add('wsmall'); return; }
      const h = el.querySelector('h3, .mh') || el.firstElementChild || el;
      const title = (h.textContent || '').trim().split('\n')[0].slice(0, 40) || '자세히';
      const d = document.createElement('details'); d.className = 'wfold';
      d.innerHTML = `<summary>${title.replace(/</g, '&lt;')}</summary>`;
      if (OPEN_FOLD.test(title)) d.open = true;   // 12/9 석스님 15·23번: 대표 신고가·유동성 6지표는 펼쳐 두고 접기 단추만
      el.replaceWith(d); d.appendChild(el);
    });
    // 15번: 대표 신고가 n선을 강세주·약세주 카드 바로 아래로
    const gl = [...view.children].find(e => /^강세주/.test(((e.querySelector('h3') || {}).textContent || '').trim()));
    const fe = [...view.children].find(e => e.matches('details.wfold') && /대표 신고가/.test((e.querySelector('summary') || {}).textContent || ''));
    if (gl && fe && gl.nextElementSibling !== fe) gl.after(fe);
    // 13번: 핵심 코멘트 칸 이름 아래 작은 글
    view.querySelectorAll('.pts > h3').forEach(h => { if (/핵심 코멘트/.test(h.textContent) && !(h.nextElementSibling || {}).classList?.contains('wsub2')) h.insertAdjacentHTML('afterend', '<p class="wsub2">숫자가 아니라 뜻을 읽는 칸</p>'); });
    auxSpark(view); y3Fill(view); histBind(view);
    // 코멘트 카드를 맨 위 도표 바로 아래로
    const pts = view.querySelector(':scope > .pts'), top = view.querySelector(':scope > .wtop, :scope > .grid.g2');
    const wk = view.querySelector(':scope > .wk');
    const want = [top, wk, pts].filter(Boolean);
    if (pts && top && want.some((e, i) => i && e.previousElementSibling !== want[i - 1])) top.after(...want.slice(1));
  }
  const W = '.wwrap .wapp';
  const READ_CSS = `
    ${W}{color:#14232e;font-size:15px}
    ${W} .card{background:#fff!important;border:1px solid #dde4e7!important;border-radius:14px!important;box-shadow:0 1px 3px rgba(20,35,46,.05)}
    ${W} .cap,${W} .note,${W} .muted,${W} .sb{color:#3a4852!important;text-align:left!important;letter-spacing:0!important}
    ${W} .quad svg{filter:none!important}
    ${W} .wtiles .grid.tg{grid-template-columns:repeat(2,minmax(0,1fr))!important;gap:8px!important}
    ${W} .wtiles .grid.tg>*{background:#f8fafa!important;border:1px solid #cbd5d9!important;border-radius:10px!important;color:#14232e!important;padding:8px 10px!important}
    ${W} .wtiles .grid.tg>* *{color:#14232e}
    ${W} .grid.tg>.tile.hasface{padding-right:58px!important}
    ${W} .grid.tg>.tile.hasface .face.ftile{width:38px;height:38px;right:10px}
    ${W} .tile .hyw{line-height:1.45;word-break:keep-all}
    @media (max-width:820px){${W} .grid.tg>.tile.hasface{padding-right:10px!important}${W} .grid.tg>.tile.hasface .n{padding-right:36px}${W} .grid.tg>.tile.hasface .face.ftile{width:28px;height:28px;top:8px;right:8px;transform:none}}
    ${W} .wtiles .cap{font-size:12.5px}
    ${W} .card b,${W} .card strong{color:#14232e}
    ${W} h3{font-family:var(--serif)!important;font-weight:900!important;font-size:19px!important;letter-spacing:-.02em}
    ${W} .wtop,${W} .grid.g2:first-child{align-items:stretch!important}
    ${W} .wtop>.card,${W} .grid.g2:first-child>.card{height:100%;display:flex;flex-direction:column}
    ${W} .quad svg,${W} .quad canvas{flex:1}
    ${W} .wcard svg{filter:saturate(1.45) contrast(1.08)}
    ${W} .quad svg{filter:saturate(1.35) contrast(1.06)}
    ${W} .wnow .big,${W} .wnow b{color:#14232e!important}
    ${W} .wk{display:flex!important;gap:8px;flex-wrap:wrap;margin:12px 0}
    ${W} .wkc{flex:1 1 200px;display:flex!important;align-items:baseline;gap:8px;padding:9px 12px!important;min-height:0!important;background:#fff!important;border:1px solid #dde4e7!important;border-left:4px solid #7a8992!important;border-radius:10px!important;text-align:left}
    ${W} .wkc.t-up{border-left-color:#1f8a5b!important}${W} .wkc.t-down{border-left-color:#c2401c!important}
    ${W} .wkc .tg{font-size:12.5px;color:#4a5a64;white-space:nowrap}${W} .wkc .tg em{display:none}
    ${W} .wkc b{font-size:15.5px!important;white-space:nowrap}${W} .wkc .sb,${W} .wkc .more{display:none!important}
    ${W} .pts{border-left:4px solid #9a7420!important}
    ${W} .pts ol li{font-size:15.5px;line-height:1.75}
    ${W} details.wfold{margin:10px 0;border:1px solid #cbd5d9;border-radius:12px;background:#f8fafa}
    ${W} details.wfold>summary{cursor:pointer;padding:12px 16px;font-weight:800;font-size:15px;list-style:none}
    ${W} details.wfold>summary::-webkit-details-marker{display:none}
    ${W} details.wfold>summary::before{content:"＋";display:inline-block;width:22px;color:#9a7420}
    ${W} details.wfold[open]>summary::before{content:"－"}
    ${W} details.wfold>*:not(summary){margin:0 12px 12px}
    ${W} .wfix,${W} .wsmall{font-size:12px!important;color:#6b7b85!important;margin-top:8px}
  `;
  let started = false;
  async function mount(root) {
    if (started) return;
    started = true;
    root.innerHTML = `<div class="wapp">
      <div class="wbar"><span id="title" class="wtitle"></span><span class="stampw"><span class="stamp" id="stamp"></span>
        <button class="calbtn" id="calbtn" aria-label="지난 자료 보기">지난 자료 보기</button><span id="calpop"></span></span>
        <button id="pushbtn" hidden></button><button id="bell" hidden><span id="bellcnt" hidden></span></button><span id="newsp" hidden></span></div>
      <nav class="wtabs" role="tablist">
        <button class="wtab" data-t="wind" role="tab">풍향계</button>
        <button class="wtab" data-t="board" role="tab">미국 증시 현황</button>
        <button class="wtab" data-t="ind" role="tab">산업 풍향계</button>
        <button class="wtab" data-t="tc" role="tab">심리</button>
        <button class="wtab" data-t="lq" role="tab">유동성</button>
      </nav>
      <p class="wcap" id="wcap"></p>
      <section class="sheet"><div class="datebar" id="datebar"></div><div id="view"><p class="wload">풍향계를 불러오는 중입니다.</p></div></section>
      <div class="modal" id="modal" role="dialog" aria-modal="true"><div class="mbox" id="mbox"></div></div></div>`;
    try {
      const [css, js] = await Promise.all([text(BASE + 'assets/style.css'), text(BASE + 'assets/app.js'),
        window.META ? 0 : load(BASE + 'assets/meta.js'), window.Chart ? 0 : load('https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js')]);
      const st = document.createElement('style');
      st.textContent = fixCssColors(scopeCss(css.replace(/\.tabs\b/g, '.wtabs').replace(/\.tab\b/g, '.wtab'), '.wwrap .wapp')) + `.wwrap .wapp{${THEME}}`;
      document.head.appendChild(st);
      st.textContent += READ_CSS + LEVEL_CSS + `.wwrap .wapp .verdict,.wwrap .wapp .qc{display:none!important}.wwrap .wapp h2,.wwrap .wapp h3,.wwrap .wapp h4{color:#14232e!important}.wwrap .wapp .big,.wwrap .wapp .wpct{filter:brightness(.75) saturate(1.2)}`;   // 12/2 "총평은 빼자"(판단 보조·심리/유동성 바람은 그대로)
      const view = root.querySelector('#view');
      let busy = false;
      let tmr = 0;
      const mo = new MutationObserver(() => { clearTimeout(tmr); tmr = setTimeout(() => {
        mo.disconnect();
        try { rewordZones(view); rewordZones(root.querySelector('#title')); rewordZones(root.querySelector('.wtabs')); rewordZones(root.querySelector('#datebar')); tidy(view); } finally { mo.observe(view, {childList: true, subtree: true, characterData: true}); mo.observe(root.querySelector('#datebar'), {childList: true, subtree: true}); }
      }, 30); });
      mo.observe(view, {childList: true, subtree: true, characterData: true});
      mo.observe(root.querySelector('#datebar'), {childList: true, subtree: true});
      new Function(fixCode(js))();
      caption(root);
      root.querySelectorAll('.wtab').forEach(b => b.addEventListener('click', () => setTimeout(() => caption(root), 0)));
    } catch (e) {
      root.querySelector('#view').innerHTML = `<p class="wload">풍향계 화면을 불러오지 못했습니다(${String(e).slice(0, 60)}). 잠시 뒤 다시 열어 주세요.</p>`;
    }
  }

  // 화면마다 '이게 뭘 보여 주나' 한 줄(쉬운 말)
  const CAP = {
    wind: '시장에 부는 바람(심리 + 돈의 흐름)을 0~100 점수로 나타낸다. 점수가 어느 구간이고, 과거 그 구간 뒤에 지수가 어땠는지를 본다. <button class="term bf-i" type="button" data-k="경고선" aria-label="경고선 뜻">경고선 ⓘ</button>',
    board: '어제 미국 증시 한눈에 — 지수·금리·달러·원자재와 오른 종목·내린 종목 수.',
    ind: '약 145개 세부 산업 중 돈이 몰린 곳과 빠진 곳, 52주 신고가·신저가 개수.',
    tc: '투자자 심리 점수. 공포 ← 불안 · 중립 · 과열 → 광기. 극단일수록 시장이 반대로 움직일 때가 많다.',
    lq: '시장에 도는 돈의 양. 경색 ← 긴축 · 중립 · 우호 → 풍부. 돈이 풍부할수록 주가에 순풍이 분다.',
  };
  function caption(root) {
    const on = root.querySelector('.wtab[aria-selected="true"], .wtab.on, .wtab.active');
    const t = on ? on.dataset.t : (new URLSearchParams(location.search).get('tab') || 'wind');
    const c = root.querySelector('#wcap');
    if (c) c.innerHTML = (CAP[t] || '') + (t === 'wind' && window.WIND_FACT ? `<span class="wfact2">${zoneWord(window.WIND_FACT)}</span>` : '');
  }

  window.WIND = {mount};
})();
