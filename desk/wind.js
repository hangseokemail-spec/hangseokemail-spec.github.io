/* Bridge Wind 탭 — 증시 풍향계를 Bridge 안에 녹여 넣기 (12/2 선생님)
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
  };
  // Bridge 색 체계로 다시 칠하는 변수(풍향계 style.css의 :root 변수를 덮음)
  const THEME = `--bg:transparent;--panel:#ffffff;--card:#f6f8f9;--card2:#eef2f3;--line:#dde4e7;--line2:#cbd5d9;
    --text:#14232e;--sub:#22323d;--muted:#46555f;--gold:#9a7420;--gold2:#7d5e18;--up:#1f8a5b;--down:#c2401c;--accent:#2456c8;`;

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
  const fixCssColors = css => css.replace(/([a-z-]+)\s*:\s*([^;{}]+)/g, (m, prop, val) =>
    prop.startsWith('--') ? m : `${prop}:${val.replace(/#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b/g, c => relight(prop, c))}`);
  const load = src => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  const text = u => fetch(u, {cache: 'no-cache'}).then(r => { if (!r.ok) throw new Error(r.status); return r.text(); });

  // style.css의 모든 규칙을 #v-wind .wapp 안으로 가둔다(Bridge 화면을 건드리지 않게)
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
    js = js.replace(/"\.tab"/g, '".wtab"');                       // Bridge 탭(.tab)과 섞이지 않게
    js = js.replace(/history\.replaceState\(/g, '(function(){})(');  // Bridge 주소(#wind)를 지우지 않게
    js = js.replace(/#[0-9a-fA-F]{6}\b/g, c => COLOR[c.toLowerCase()] || (lum(c) < 0.38 ? mix(c, '#ffffff', 0.84) : lum(c) > 0.86 ? '#2c3d48' : lum(c) > 0.62 ? mix(c, '#000000', 0.5) : lum(c) > 0.5 ? mix(c, '#000000', 0.28) : c));
    return js;
  }

  const ZONE_WORD = [['강한 역풍', '도망가라'], ['강한 순풍', '사라'], ['역풍', '조심해라'], ['순풍', '조금씩 사라'], ['무풍', '기다려라']];
  const zoneWord = t => ZONE_WORD.reduce((a, [k, v]) => a.split(k).join(v), t);
  function rewordZones(node) {
    const w = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
    const hits = [];
    while (w.nextNode()) if (/역풍|순풍|무풍/.test(w.currentNode.nodeValue)) hits.push(w.currentNode);
    hits.forEach(n => { n.nodeValue = zoneWord(n.nodeValue); });
  }
  window.WIND_ZONE = zoneWord;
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
        <button class="wtab" data-t="tc" role="tab">심리(트렌드캐치)</button>
        <button class="wtab" data-t="lq" role="tab">유동성</button>
      </nav>
      <p class="wcap" id="wcap"></p>
      <section class="sheet"><div class="datebar" id="datebar"></div><div id="view"><p class="wload">풍향계를 불러오는 중입니다.</p></div></section>
      <div class="modal" id="modal" role="dialog" aria-modal="true"><div class="mbox" id="mbox"></div></div></div>`;
    try {
      const [css, js] = await Promise.all([text(BASE + 'assets/style.css'), text(BASE + 'assets/app.js'),
        window.META ? 0 : load(BASE + 'assets/meta.js'), window.Chart ? 0 : load('https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js')]);
      const st = document.createElement('style');
      st.textContent = fixCssColors(scopeCss(css.replace(/\.tabs\b/g, '.wtabs').replace(/\.tab\b/g, '.wtab'), '#v-wind .wapp')) + `#v-wind .wapp{${THEME}}`;
      document.head.appendChild(st);
      st.textContent += `#v-wind .wapp .verdict,#v-wind .wapp .qc{display:none!important}#v-wind .wapp h2,#v-wind .wapp h3,#v-wind .wapp h4{color:#14232e!important}#v-wind .wapp .big,#v-wind .wapp .wpct{filter:brightness(.75) saturate(1.2)}`;   // 12/2 "총평은 빼자"(판단 보조·심리/유동성 바람은 그대로)
      const view = root.querySelector('#view');
      let busy = false;
      new MutationObserver(() => { if (busy) return; busy = true; rewordZones(view); rewordZones(root.querySelector('#title')); busy = false; })
        .observe(view, {childList: true, subtree: true, characterData: true});
      new Function(fixCode(js))();
      caption(root);
      root.querySelectorAll('.wtab').forEach(b => b.addEventListener('click', () => setTimeout(() => caption(root), 0)));
    } catch (e) {
      root.querySelector('#view').innerHTML = `<p class="wload">풍향계 화면을 불러오지 못했습니다(${String(e).slice(0, 60)}). 잠시 뒤 다시 열어 주세요.</p>`;
    }
  }

  // 화면마다 '이게 뭘 보여 주나' 한 줄(쉬운 말)
  const CAP = {
    wind: '시장에 부는 바람(심리 + 돈의 흐름)을 0~100 점수로. 점수가 어느 구간이고, 과거 그 구간 뒤에 지수가 어땠는지를 본다.',
    board: '어제 미국 증시 한눈에 — 지수·금리·달러·원자재와 오른 종목·내린 종목 수.',
    ind: '약 145개 세부 산업 중 돈이 몰린 곳과 빠진 곳, 52주 신고가·신저가 개수.',
    tc: '투자자 심리 점수. 공포 ← 불안 · 중립 · 과열 → 광기. 극단일수록 반대로 움직일 때가 많다.',
    lq: '시장에 도는 돈의 양. 경색 ← 긴축 · 중립 · 우호 → 풍부. 돈이 풍부할수록 주가에 바람이 분다.',
  };
  function caption(root) {
    const on = root.querySelector('.wtab[aria-selected="true"], .wtab.on, .wtab.active');
    const t = on ? on.dataset.t : (new URLSearchParams(location.search).get('tab') || 'wind');
    const c = root.querySelector('#wcap');
    if (c) c.innerHTML = (CAP[t] || '') + (t === 'wind' && window.WIND_FACT ? `<span class="wfact2">${zoneWord(window.WIND_FACT)}</span>` : '');
  }

  window.WIND = {mount};
})();
