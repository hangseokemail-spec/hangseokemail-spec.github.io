/* 기업 이름 → TOP100 분석 바로 가기 (석스님 12/11 10:54 "내가 가지고 있는 기업과 너가 추천하는 기업들.. top100과 링크 걸어서 바로 볼 수 있게").
   판단·추천·행동 요령·물어보기 탭에 그려진 글에서 TOP100 표(1~100위)·101~150 확장 줄(data/ext150.json) 기업의 티커와 한글 이름을 찾아
   https://seoks.app/top100/#co-<소문자 티커> 새 탭 링크로 감싼다. 공개 자료(/top100/data/*)만 읽는다 — 보유는 이 파일이 모른다.
   ETF·150위 밖 기업은 링크 없음(150위 밖 보유의 비공개 보고서는 장부 API가 co_links를 줄 때 앱 안 창으로 — 다음 판).
   줄 중간 // 주석 금지(지침). */
const BASE = 'https://seoks.app/top100/#co-';
const SKIP = 'a,button,input,textarea,select,option,script,style,svg,summary,label,.nolink,[contenteditable]';
const STOP = new Set(['AI', 'ETF', 'EPS', 'PER', 'ROE', 'MDD', 'CAGR', 'USA', 'IT', 'ON', 'ALL', 'NOW', 'ONE', 'CEO', 'CFO', 'GDP', 'CPI', 'FOMC', 'VIX', 'SPY', 'QQQ']);
let MAP = null, RE = null, loading = null;
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

async function getJ(u) { try { const r = await fetch(u, { cache: 'no-cache' }); return r.ok ? await r.json() : null; } catch (e) { return null; } }

export function loadCos() {
  if (loading) return loading;
  loading = (async () => {
    const [top, ext, reps] = await Promise.all([getJ('/top100/data/top100.json'), getJ('/top100/data/ext150.json'), getJ('/top100/data/reports.json')]);
    const m = new Map();
    const put = (k, t) => { if (k && !m.has(k)) m.set(k, t); };
    for (const r of (top && top.rows) || []) if (r.t && r.t.length > 1 && !STOP.has(r.t)) put(r.t, r.t);
    for (const r of (ext && ext.rows) || []) { if (r.t && r.t.length > 1 && !STOP.has(r.t)) put(r.t, r.t); if (r.ko && r.ko.length > 1) put(r.ko, r.t); }
    for (const [t, v] of Object.entries(reps || {})) if (v && v.ko && v.ko.length > 1 && m.has(t)) put(v.ko, t);
    if (m.has('BRK-A')) put('BRK-B', 'BRK-A');
    if (m.has('GOOGL')) put('GOOG', 'GOOGL');
    if (!m.size) return null;
    const keys = [...m.keys()].sort((a, b) => b.length - a.length).map(esc);
    MAP = m;
    RE = new RegExp(`(?<![A-Za-z0-9가-힣])(${keys.join('|')})(?![A-Za-z0-9])`, 'g');
    return m;
  })();
  return loading;
}

/* root 안 글자에서 기업 이름을 찾아 링크로. 다시 불러도 이미 감싼 곳은 건너뜀 */
export function linkCos(root) {
  if (!root || !RE) return 0;
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, { acceptNode: (n) => (!n.nodeValue || !/[A-Z가-힣]/.test(n.nodeValue) || (n.parentElement && n.parentElement.closest(SKIP)) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT) });
  const hits = [];
  for (let n = tw.nextNode(); n; n = tw.nextNode()) { RE.lastIndex = 0; if (RE.test(n.nodeValue)) hits.push(n); }
  for (const n of hits) {
    const s = n.nodeValue, f = document.createDocumentFragment();
    let i = 0;
    RE.lastIndex = 0;
    for (let m = RE.exec(s); m; m = RE.exec(s)) {
      const t = MAP.get(m[1]);
      if (!t) continue;
      if (m.index > i) f.appendChild(document.createTextNode(s.slice(i, m.index)));
      const a = document.createElement('a');
      a.className = 'colink'; a.href = BASE + t.toLowerCase(); a.target = '_blank'; a.rel = 'noopener';
      a.title = `${t} — TOP100 분석 열기`; a.textContent = m[1];
      f.appendChild(a);
      i = m.index + m[1].length;
    }
    if (i === 0) continue;
    if (i < s.length) f.appendChild(document.createTextNode(s.slice(i)));
    n.parentNode.replaceChild(f, n);
  }
  return hits.length;
}

/* main 안이 다시 그려질 때마다(판단이 늦게 도착해도) 감싸기. when()이 참일 때만 */
export function watchCos(main, when) {
  let t = 0;
  const run = () => { if (when()) linkCos(main); };
  loadCos().then(run);
  main.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('a.colink')) e.stopPropagation(); }, true);
  new MutationObserver(() => { clearTimeout(t); t = setTimeout(run, 120); }).observe(main, { childList: true, subtree: true });
  return run;
}
