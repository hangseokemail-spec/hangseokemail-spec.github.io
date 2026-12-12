/* 석스 브리프 Port 탭 — 자산관리사 추천 포트(모아보기 판단의 추천 카드)를 브리프 모양으로 (석스님 12/11 17:42 "이건 매일 볼만할것 같아")
   12/11 19:48 석스님: 브리프에는 추천 포트만 — 위의 판단 논지·이번 달 성적 줄, '뺀다·넣는다'(내 포트 기준 말)는 싣지 않고 자산관리사에서만.
   자료는 공개 저장소에 없다 — 자산관리사와 같은 장부 API(/api/wealth/book, 잠금 쿠키 Path=/api)에서 이 화면이 받아 그릴 뿐, 어디에도 저장·전송하지 않는다.
   잠금이 안 풀린 기기는 비밀번호 칸(/api/radar/login — 자산관리사·실적 레이더와 같은 잠금, 기기마다 한 번).
   근거 9칸 순서·이름은 wealth/panels.js와 같게 둔다('fit' = '목적 잣대' — 12/12 석스님 "보유 포트와 궁합 이거 빼라니까 … 이 포트는 내 포트와 전혀 상관없이 목적에 맞게 짰는데"). 칸 원본은 core/wealth/JUDGE.md 14절. */
(function () {
  const NINE = [['flow', '시대 흐름'], ['growth', '성장(실적)'], ['est', '추정치 변화'], ['val', '밸류(선행 PER·PEG)'], ['trend', '추세'], ['money', '자금흐름'], ['fit', '목적 잣대'], ['counter', '반론'], ['break', '깨지는 조건']];
  const DIRK = {'공격 강화': 'atk', '방어 보강': 'def', 'MDD 낮추기': 'mdd', '편집장 포트': 'editor', '바벨': 'barbell', '공격': 'atk2', '방어': 'def2', '노후': 'ret', '올라운드': 'allround'};
  const ETF_RE = /^(DBMF|BTAL|GLD|IAU|USMV|QQQ|QQQM|SPY|VOO|IVV|RSP|TLT|IEF|SHY|BIL|SGOV|SCHD|VIG|SMH|SOXX|XL[BCEFIKPUVY]|XLRE|XLC|KMLM|CTA|TAIL)$/;
  const arr = x => Array.isArray(x) ? x : x ? [x] : [];
  const txt = x => x == null ? '' : typeof x === 'string' || typeof x === 'number' ? String(x) : x.text || x.what || x.why || x.line || '';
  const LV = v => { const l = v && v.level; return l === 'g' || l === 'ok' ? 'g' : l === 'r' || l === 'warn' ? 'r' : l === 'y' || l === 'mid' ? 'y' : 'n'; };
  const LVW = {g: '좋음', y: '보통', r: '나쁨', n: '자료 없음'};   // 12/12 석스님 "근거는 좋음 나쁨 이렇게만 직관적으로"
  const has = v => LV(v) !== 'n' && !!txt(v).trim() && !/^(자료\s*없음|없음|-|–)$/.test(txt(v).trim());   // 화면 칸과 같은 잣대로 센다(제미나이 검토)
  const sg = (x, d = 1) => x == null || !isFinite(x) ? '–' : pct(+x, d);
  const p0 = x => x == null || x === '' ? '–' : `${x}%`;
  let T100 = null;   // TOP100 분석이 있는 티커(공개 /top100/data만 읽음)

  let T100P = null;
  function loadT100() {
    if (T100) return Promise.resolve(T100);
    return T100P = T100P || Promise.all([get('/top100/data/top100.json').catch(() => null), get('/top100/data/ext150.json').catch(() => null)]).then(([a, b]) => {
      const set = new Set(); [a, b].forEach(d => ((d && d.rows) || []).forEach(r => r.t && set.add(String(r.t).toUpperCase())));
      if (set.size) T100 = set; T100P = null; return T100;   // 실패하면 다음에 다시
    });
  }
  const tk = t => { const k = String(t || '').toUpperCase(), c = k === 'GOOG' ? 'GOOGL' : k === 'BRK-B' || k === 'BRK.B' ? 'BRK-A' : k; return T100 && T100.has(c) ? `<a href="/top100/#co-${esc(c.toLowerCase())}" target="_blank" rel="noopener">${esc(k)}</a>` : esc(k); };
  /* 12/11 20:13 석스님 "내가 가진 종목이나 너가 추천한 애들은 차트 만들어줘" — 미국 상장 티커면 Picker 종목 화면(기술적 분석) 바로 가기 */
  const ch = t => { const k = String(t || '').trim().toUpperCase().replace('.', '-'); return /^[A-Z][A-Z-]{0,5}$/.test(k) ? ` <a class="po-ch" href="/chart/view.html#${encodeURIComponent(k)}" target="_blank" rel="noopener" title="${esc(k)} 차트(기술적 분석)">차트</a>` : ''; };

  /* 12/11 19:42 석스님 "포트를 읽는데 너무 오래걸리는데": ① 가벼운 길 /api/wealth/pick(장부 전체 600KB 대신 최신 판단·성적·ETF 속만)
     ② 이 기기에 마지막 판을 두고 먼저 그린 뒤 새 판이 오면 바꿔 그림 ③ 잠금 확인(/api/radar/me)은 401일 때만 한 번. */
  const CK = 'seoks-brief-port-v1';
  const cacheGet = () => { try { return JSON.parse(localStorage.getItem(CK) || 'null'); } catch (e) { return null; } };
  const cachePut = d => { try { localStorage.setItem(CK, JSON.stringify(d)); } catch (e) { /* 저장 못 해도 화면은 그대로 */ } };
  async function pull(path) { const r = await fetch(path, {cache: 'no-store'}); return {r, j: r.ok ? await r.json() : null}; }
  async function book() {
    try {
      let {r, j} = await pull('/api/wealth/pick');
      if (r.status === 401 || r.status === 403) {
        await fetch('/api/radar/me', {cache: 'no-store'}).catch(() => null);   // 옛 쿠키(Path=/api/radar)를 /api 전체로 다시 심음
        ({r, j} = await pull('/api/wealth/pick'));
      }
      if (r.status === 404) {   // 서버가 아직 옛 판이면 장부 전체로
        ({r, j} = await pull('/api/wealth/book'));
        if (j) { const b = j.book || {}; j = {j: ((b.judgments || {}).all || {}).latest, perf: b.perf, etf_look: b.etf_look}; }
      }
      if (r.status === 401 || r.status === 403) return {lock: true};
      if (!r.ok || !j) return {err: `서버 ${r.status}`};
      const d = {j: j.j || null, perf: j.perf || {}, etf_look: j.etf_look || null, got: Date.now()};
      cachePut(d);
      return {d};
    } catch (e) { return {err: '서버에 닿지 못함'}; }
  }

  /* 판단 고르기 — 모아보기 판단(wealth/panels.js judgmentFor('all')와 같음) */
  function picksOf(j) {
    if (arr(j.picks).length) return arr(j.picks).map(p => Object.assign({}, p, {title: p.title || p.ticker || p.direction, ev: p.evidence || p.cells || {}}));
    return arr(j.alternatives).map((a, i) => {
      const pth = arr(j.paths)[i] || {};
      return {title: a.direction || a.dir || `대안 ${i + 1}`, thesis: a.thesis || '', why: a.why, in: a.in, out: a.out, weights: a.weights || pth.weights_after, backtest: a.backtest || pth.backtest_after, ev: {}};
    });
  }
  const kindOf = (p, k) => { const u = String(k || '').trim().toUpperCase(); return (arr(p.holdings).find(h => String(h.ticker || '').toUpperCase() === u) || {}).kind || (ETF_RE.test(u) ? 'ETF' : '기업'); };
  function firstLine(s) { const t = txt(s).replace(/^[^.?!\n]{1,25}\s*—\s*/, '').trim(); const m = t.match(/^(.+?[다요]\.)(\s|$)/) || t.match(/^(.+?[.!?])(\s|$)/); return (m ? m[1] : t).trim(); }   // 12/11 제미나이 검토: '주요'·'수요'에서 잘리던 것 고침

  /* 12/12 14:50 석스님 "원형 그래프 빼고 어떤 종목 몇 %인지 잘 시각화" — 위에 전체 비중 띠 하나 + 종목별 가로 막대(숫자는 막대 끝).
     색은 종류별: 기업 --keel, ETF --brass(빗금), 현금·채권 --spy. 같은 항목·숫자를 원형 때와 그대로 보인다(빠지는 종목 없음). */
  const SAFE_RE = /^(TLT|IEF|SHY|BIL|SGOV|CASH|현금|USD|AGG|BND|TIP|VGSH)$/;
  const kindCls = (p, k) => SAFE_RE.test(String(k).toUpperCase()) ? 's' : kindOf(p, k) === 'ETF' ? 'e' : 'c';
  function bars(p) {
    const W = Object.entries(p.weights || {}).map(([k, v]) => [k, +v]).filter(([, v]) => v > 0);
    if (!W.length) return '';
    const sum = W.reduce((a, [, v]) => a + v, 0) || 100, mx = Math.max(...W.map(([, v]) => v));
    const rows = W.map(([k, v]) => ({k, v, c: kindCls(p, k)})).sort((x, y) => y.v - x.v);
    const band = `<div class="po-band" role="img" aria-label="${esc(p.title || '')} 전체 비중">${rows.map(r => `<i class="${r.c}" style="flex:${r.v} 1 0" title="${esc(r.k)} ${fmt(r.v, r.v % 1 ? 1 : 0)}%">${r.v / sum >= .09 ? esc(r.k) : ''}</i>`).join('')}</div>`;
    const kinds = [['c', '기업'], ['e', 'ETF'], ['s', '현금·채권']].filter(([c]) => rows.some(r => r.c === c));
    const leg = kinds.length > 1 ? `<p class="po-bk" data-textfit="off">${kinds.map(([c, n]) => `<span><i class="${c}"></i>${n}</span>`).join('')}</p>` : '';
    const row = r => `<li class="${r.c}"><span class="po-bn">${kindOf(p, r.k) !== 'ETF' ? `<b>${tk(r.k)}</b>` : `<button type="button" class="po-etf" data-etf="${esc(r.k)}" aria-expanded="false">${esc(r.k)} <span>속 ›</span></button>`}</span><span class="po-bw"><i style="width:${Math.max(2, r.v / mx * 100).toFixed(1)}%"></i><b class="num">${fmt(r.v, r.v % 1 ? 1 : 0)}%</b></span></li>`;
    return `${band}${leg}<ul class="po-bars">${rows.map(row).join('')}</ul><div class="po-etfbox" hidden></div>`;
  }
  /* 근거 9칸 → 5칸(O2 안): 둘을 합친 칸은 둘 가운데 낮은 쪽(좋게 보이지 않게). 9칸 이름·순서는 [근거 9줄 다 보기]에 그대로. */
  const FIVE = [['실적', ['growth', 'est']], ['값', ['val']], ['흐름', ['trend', 'money']], ['맞춤', ['fit', 'flow']], ['반대 쪽', ['counter', 'break']]];
  const RANK = {r: 0, y: 1, g: 2};
  function five(ev, id) {
    return `<div class="po-five" aria-label="근거 5칸">${FIVE.map(([nm, ks]) => {
      const ls = ks.map(k => LV(ev && ev[k])), got = ls.filter(l => l !== 'n'), l = got.length ? got.sort((a, b) => RANK[a] - RANK[b])[0] : 'n';
      const sub = ks.map(k => NINE.find(x => x[0] === k)[1]).join(' · ');
      return `<a href="#${id}-${ks[0]}" class="po-c ${l}" data-pt="${id}-${ks[0]}" data-pt2="${ks.slice(1).map(k => `${id}-${k}`).join(' ')}" title="${esc(sub)} — 눌러서 근거 9줄"><b>${nm}</b><small>${esc(sub)}${got.length < ks.length && got.length ? ' (1칸 자료 없음)' : ''}</small><i class="po-bd">${LVW[l]}</i></a>`;
    }).join('')}</div>`;
  }
  /* 성적 한 줄 — 이 포트 3년 연 수익률·최대 낙폭(QQQ 나란히) + 추천 뒤 실제. 전체 표는 [과거 성적 표] */
  function perfLine(bt, bm, aft) {
    const x = (bt || {})['3y'] || {}, q = ((bm && bm.QQQ) || {})['3y'] || {};
    const me = x.cagr != null ? `과거 3년 연 <b class="num">${p0(x.cagr)}</b> · 최대 낙폭 <b class="num">${p0(x.mdd)}</b>` : '';
    const qq = q.cagr != null && me ? ` <span class="po-q">(QQQ ${p0(q.cagr)} · ${p0(q.mdd)})</span>` : '';
    return me || aft ? `<p class="po-perf" data-textfit="off">${me}${qq}${aft ? `<span class="po-aft">${aft}</span>` : ''}</p>` : '';
  }
  /* 시트 — 카드 높이를 바꾸지 않게 화면 위에 띄워 연다(O2 3절). 닫기 단추·바깥 누르기·Esc */
  const sheet = (id, kind, title, body) => `<div class="po-sheet" id="${id}-${kind}" hidden role="dialog" aria-label="${esc(title)}"><div class="po-sbox"><header><b>${esc(title)}</b><button type="button" class="po-x" aria-label="닫기">닫기 ✕</button></header><div class="po-sbody">${body}</div></div></div>`;

  /* (12/12 14:50 원그래프 donut()은 위 bars()로 바꿈 — 같은 항목·숫자) */
  /* ETF 속 — 서버 wealth-etf-look이 받는 공개 구성 종목(상위)·한 줄 설명(core/wealth/etf_look.py). 코드만, AI 없음 */
  let ETF = {};
  function etfBox(t) {
    const e = ETF[t];
    if (!e) return `<p class="note"><b>${esc(t)}</b> — 아직 구성 종목을 받지 못했다. 서버가 판단 뒤(화~토 07:55)·매주 일요일에 받아 온다.</p>`;
    const rows = (e.rows || []).slice(0, 10);
    const rest = e.covered != null ? Math.max(0, 100 - e.covered) : null;
    return `<div class="po-eb"><p class="po-ebh"><b>${esc(t)}</b> ${esc(e.name && e.name !== t ? e.name : '')}${e.kind === '대용' ? ' <span class="bf-chip">어림</span>' : ''}</p>
      ${e.about || e.desc ? `<p class="po-ebd" data-g>${esc(e.desc || e.about)}</p>` : e.idx ? `<p class="po-ebd">${esc(e.idx)} 따라감</p>` : ''}
      ${rows.length ? `<table class="board num po-ebt"><thead><tr><th>담은 것</th><th>비중</th></tr></thead><tbody>${rows.map(r => `<tr><td><b>${tk(r.k)}</b> <small>${esc(r.n || '')}</small></td><td>${fmt(r.w, 1)}%</td></tr>`).join('')}${(e.rows || []).length > 10 || rest ? `<tr><td class="note">그 밖${e.total ? ` (모두 ${fmt(e.total, 0)}종목)` : ''}</td><td>${fmt(Math.max(0, 100 - rows.reduce((a, r) => a + (+r.w || 0), 0)), 1)}%</td></tr>` : ''}</tbody></table>` : ''}
      <p class="note">${esc(e.note || e.from || '')}${e.asof ? ` · 기준 ${esc(e.asof)}` : ''}${e.stale ? ' · 지난주 것' : ''}</p></div>`;
  }
  /* 근거 9칸 — 칸 이름 + 좋음·보통·나쁨 배지만(12/12 석스님 "좋음 나쁨 이렇게만 직관적으로 … 자세한건 거기서 보라고").
     누르면 아래 '근거 순서대로 읽기'를 펴고 그 줄로 */
  function nine(ev, id) {
    return `<div class="po-nine" aria-label="근거 9칸">${NINE.map(([k, nm]) => { const v = ev && ev[k], l = LV(v); return `<a href="#${id}-${k}" class="po-c ${l}" data-pt="${id}-${k}" title="눌러서 자세히 — 아래 근거 순서대로 읽기"><b>${nm}</b><i class="po-bd">${LVW[l]}</i></a>`; }).join('')}</div>`;
  }
  /* 근거 두 줄 — 숫자 한 줄(text) + 그래서 무슨 뜻 한 줄(why, 없으면 text만) */
  function evList(ev, id) {
    return `<ol class="po-ev">${NINE.map(([k, nm]) => { const v = ev && ev[k], l = LV(v); return `<li class="${l}" id="${id}-${k}"><b>${nm} <i class="po-bd ${l}">${LVW[l]}</i></b><span data-g>${v && txt(v) ? esc(txt(v)) : '<span class="note">자료 없음</span>'}${v && v.asof ? ` <small>(${esc(v.asof)})</small>` : ''}${v && v.why ? `<br><em class="po-why2">${esc(v.why)}</em>` : ''}</span></li>`; }).join('')}</ol>`;
  }
  /* 백테스트 — 이 포트와 QQQ(3년·5년 위 CAGR 아래 MDD) */
  function btTable(bt, bm) {
    if (!bt || !Object.keys(bt).length) return '<p class="note">백테스트 없음</p>';
    const q = (bm && bm.QQQ) || {};
    const c = x => x && x.cagr != null ? `${x.cagr}%` : '–', m = x => x && x.mdd != null ? `${x.mdd}%` : '–';
    const row = (n, b) => `<tr><td><b>${n}</b></td><td>${c(b['3y'])}<small><br>${m(b['3y'])}</small></td><td>${c(b['5y'])}<small><br>${m(b['5y'])}</small></td><td>${p0(b['2022_mdd'])}</td><td>${c(b['1y'])}<small><br>${m(b['1y'])}</small></td><td>${b.beta ?? '–'}</td></tr>`;
    return `<table class="board num po-bt"><thead><tr><th></th><th>3년</th><th>5년</th><th>2022 낙폭</th><th>1년</th><th>베타</th></tr></thead><tbody>${row('이 포트', bt)}${Object.keys(q).length ? row('QQQ', q) : ''}</tbody></table><p class="note po-cap">위는 연 수익률(CAGR), 아래는 가장 깊은 낙폭(MDD). 오늘 고른 종목으로 과거를 돌린 값이라 수익은 부풀려진다 — 낙폭 비교용.</p>`;
  }
  /* 추천 뒤 실제 — 서버 perf.py가 추천 날부터 쌓는 성적(장부 perf.model.ports) */
  const dirKey = d => DIRK[d] || (/올라운드|편집장/.test(d) ? (/올라운드/.test(d) ? 'allround' : 'editor') : /노후/.test(d) ? 'ret' : /^방어$/.test(d) ? 'def2' : /^공격$/.test(d) ? 'atk2' : /MDD/i.test(d) ? 'mdd' : /바벨/.test(d) ? 'barbell' : /방어/.test(d) ? 'def' : /공격/.test(d) ? 'atk' : '');
  function after(perf, dir, inline) {
    const k = dirKey(String(dir || '')), P = (perf && perf.model && perf.model.ports) || {};
    const pt = k && (P[`blank-all-${k}`]);
    const v = pt && pt.periods && pt.periods.all && pt.periods.all.pct;
    const t = pt && v != null ? `추천한 날${pt.start ? `(${esc(sdate(pt.start))})` : ''} 뒤 실제 <b class="num ${cls(v)}">${sg(v)}</b>` : '';
    return inline ? t : t ? `<p class="po-after">${t}</p>` : '';
  }
  function pickLine(perf, t) {
    const m = perf && perf.model; if (!m || !t) return '';
    const l = arr(m.lines).filter(x => x.ticker === t).slice(-1)[0];
    if (l) return `<li>${esc(l.line)}${l.sold ? ' · 판 것으로 기록' : ''}</li>`;
    return arr(m.pending).some(x => x.ticker === t) ? `<li><b>${esc(t)}</b> 추천만 — 아직 담지 않음(트리거가 울리면 그날 종가로 기록)</li>` : '';
  }
  function holds(p, id) {
    const H = arr(p.holdings); if (!H.length) return '';
    return `<table class="board po-ht"><thead><tr><th>종목</th><th>비중</th><th>고른 이유</th></tr></thead><tbody>${H.map((h, k) => `<tr><td><b>${tk(h.ticker)}</b>${ch(h.ticker)}<small><br>${esc(h.kind || kindOf(p, h.ticker))}</small></td><td class="num">${esc(h.weight)}%</td><td class="po-why"><span data-g>${esc(txt(h.why) || '')}</span>${h.evidence ? `<details class="po-hev"><summary>근거 9칸</summary>${nine(h.evidence, `${id}h${k}`)}${evList(h.evidence, `${id}h${k}`)}</details>` : ''}</td></tr>`).join('')}</tbody></table>`;
  }
  /* 12/12 14:50 석스님 "모델 포트도 그대로 가는데 한 줄에 2개" — 카드: 이름·논지 한 문장 → 비중 막대 | 근거 5칸 → 성적 한 줄 → 단추(근거 9줄 다 보기·담은 것 고른 이유·과거 성적 표).
     단추는 시트로 열어 카드 높이가 그대로(지금 9칸·9줄·표 내용은 시트 안에 그대로). */
  function card(p, i, j, perf) {
    const id = `pt${i}`, filled = NINE.filter(([k]) => has(p.ev[k])).length, empty = filled === 0, watch = !empty && filled < 6;
    const thesis = p.thesis || firstLine(p.why) || '';
    const ins = [...new Set([p.ticker, ...arr(p.in)].map(x => (x && x.ticker) || txt(x)).map(x => String(x || '').trim()).filter(Boolean))];
    const pl = ins.map(t => pickLine(perf, t)).filter(Boolean).join('');
    const ed = /편집장/.test(p.title || p.direction || '');
    const H = arr(p.holdings);
    const nineBody = `<p class="lab">근거 9칸 <small>좋음 · 보통 · 나쁨 — 칸을 누르면 아래 그 줄로</small></p>${nine(p.ev, id)}${empty ? '<p class="note">근거 9칸은 판단 담당이 채우는 중(새 판).</p>' : watch ? `<p class="note">근거 숫자 ${filled}/9칸 — 3칸 넘게 비어 '추천' 대신 '관찰'.</p>` : ''}
      <p class="lab po-lab2">근거 순서대로 읽기</p>${evList(p.ev, id)}${ed && j.editor && j.editor.method ? `<p class="note">고른 방법: ${esc(j.editor.method)}</p>` : ''}`;
    return `<article class="po-card${watch ? ' watch' : ''}">
      <header><span class="rk">${i + 1}</span><h3 data-textfit="off">${esc(p.title || '')}</h3><span class="bf-chip ${watch ? 'po-w' : 'po-ok'}">${watch ? '관찰' : '추천'}</span></header>
      ${thesis ? `<p class="po-th" data-g>${esc(thesis)}</p>` : ''}
      ${p.note ? `<p class="note" data-g>${esc(txt(p.note))}</p>` : ''}
      <div class="po-g">
        <div class="po-gw"><p class="lab">담는 것 <small>비중</small></p>${bars(p) || '<p class="note">비중 자료 없음</p>'}${p.when ? `<p class="po-io"><span><b>언제</b> ${esc(txt(p.when))}</span></p>` : ''}</div>
        <div class="po-gf"><p class="lab">근거 5칸</p>${five(p.ev, id)}${empty ? '<p class="note">판단 담당이 채우는 중.</p>' : watch ? `<p class="note">근거 ${filled}/9칸 — '관찰'.</p>` : ''}</div>
      </div>
      ${perfLine(p.backtest, j.benchmarks, after(perf, p.direction || p.title, true))}
      ${pl ? `<ul class="po-pl">${pl}</ul>` : ''}
      ${ed && j.editor && j.editor.honest ? `<p class="note">${esc(j.editor.honest)}</p>` : ''}
      <p class="po-btns" data-textfit="off"><button type="button" class="po-open" data-sheet="${id}-nine">근거 9줄 다 보기</button>${H.length ? `<button type="button" class="po-open" data-sheet="${id}-hold">담은 것 ${H.length}개 — 고른 이유</button>` : ''}<button type="button" class="po-open" data-sheet="${id}-bt">과거 성적 표</button></p>
      ${sheet(id, 'nine', `${p.title || ''} — 근거 9줄`, nineBody)}
      ${H.length ? sheet(id, 'hold', `${p.title || ''} — 담은 것 ${H.length}개, 고른 이유`, holds(p, id)) : ''}
      ${sheet(id, 'bt', `${p.title || ''} — 과거로 돌려 보면`, btTable(p.backtest || {}, j.benchmarks))}
    </article>`;
  }
  /* 예전 판단(picks 없이 model_ports만) — 백지 협의체 표 */
  function oldTable(M, perf) {
    return `<h2 class="sec">백지 협의체 포트 <small>석스님 포트와 상관없이 방향별로 짠 것</small></h2><div class="po-scroll"><table class="board num"><thead><tr><th>방향</th><th>담는 것</th><th>3년 CAGR</th><th>3년 MDD</th><th>2022 낙폭</th><th>베타</th></tr></thead><tbody>${M.map(m => { const b = m.backtest || {}; return `<tr><td><b>${esc(m.direction || '')}</b>${after(perf, m.direction)}</td><td class="po-l">${arr(m.holdings).map(h => `${tk(h.ticker)} ${esc(h.weight)}`).join(' · ')}</td><td>${p0((b['3y'] || {}).cagr)}</td><td>${p0((b['3y'] || {}).mdd)}</td><td>${p0(b['2022_mdd'])}</td><td>${b.beta ?? '–'}</td></tr>`; }).join('')}</tbody></table></div>`;
  }
  function when(iso) {
    iso = String(iso || '');
    if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) { const x = new Date(iso + 'T12:00:00+09:00'); return `${x.getUTCMonth() + 1}월 ${x.getUTCDate()}일`; }
    if (/T\d{2}:\d{2}(:\d{2})?$/.test(iso)) iso += '+09:00';   // 오프셋 없으면 한국 시각
    const d = new Date(iso); if (isNaN(d)) return esc(String(iso || '').slice(0, 16).replace('T', ' '));
    const k = new Date(d.getTime() + 9 * 3600e3), p = x => String(x).padStart(2, '0');
    return `${k.getUTCMonth() + 1}월 ${k.getUTCDate()}일(${'일월화수목금토'[k.getUTCDay()]}) ${p(k.getUTCHours())}:${p(k.getUTCMinutes())}`;
  }
  function lockBox(el, msg) {
    el.innerHTML = `<section class="po-lock"><p class="bf-kick">자산관리사 추천 포트</p><h1 class="head">잠긴 칸입니다</h1>
      <p data-g>추천 포트는 석스님 장부에서 나오는 판단이라 공개 화면에 싣지 않습니다. 자산관리사·실적 레이더와 같은 비밀번호로 이 기기를 한 번 열면, 그다음부터는 이 탭에서 바로 보입니다.</p>
      <form class="ch-find lk-f" autocomplete="off"><label for="po-p">비밀번호</label><input id="po-p" type="password" name="pw" style="text-transform:none" autocomplete="current-password"><button type="submit">열기</button><span class="note lk-e" role="alert">${msg ? esc(msg) : ''}</span></form>
      <p class="note">자산관리사에서 보기: <a href="/wealth/">석스 자산관리사 ›</a></p></section>`;
    const f = el.querySelector('form'), err = el.querySelector('.lk-e');
    f.onsubmit = async ev => {
      ev.preventDefault(); err.textContent = ''; const b = f.querySelector('button'); b.disabled = true;
      try {
        const r = await fetch('/api/radar/login', {method: 'POST', headers: {'content-type': 'application/json'}, body: JSON.stringify({pw: f.pw.value})});
        const j = await r.json().catch(() => ({}));
        if (!r.ok) { err.textContent = j.error || `안 됐어요(${r.status})`; b.disabled = false; return; }
      } catch (e) { err.textContent = '서버에 닿지 못했어요'; b.disabled = false; return; }
      show(el, true);
    };
  }

  /* 바뀐 기록(12/11 20:29 석스님 "빼고 넣을 때는 그 설명은 최대한 자세하게") — 판단의 port_changes[]·port_checks[] (JUDGE 13절 '포트 운용') */
  function btMini(b) { if (!b) return ''; const x = b['3y'] || {}, y = b['5y'] || {}; return `3년 ${p0(x.cagr)}·낙폭 ${p0(x.mdd)} / 5년 ${p0(y.cagr)}·낙폭 ${p0(y.mdd)}`; }
  function changeCard(c) {
    const tr = arr(c.trigger).map(x => esc(txt(x))).join(' · ');
    const row = (x, sign) => `<li><b>${sign} ${tk(x.ticker)}</b>${x.weight != null ? ` <span class="num">${esc(x.weight)}%</span>` : ''}<span data-g>${esc(txt(x.why))}</span></li>`;
    return `<article class="po-chg"><header><b>${esc(c.port || '')}</b> <span class="note">${esc(when(c.at))}</span>${tr ? ` <span class="bf-chip">${tr}</span>` : ''}</header>
      ${c.summary ? `<p class="po-th" data-g>${esc(txt(c.summary))}</p>` : ''}
      ${arr(c.out).length ? `<p class="lab">뺀 것 — 왜 빼나</p><ul class="po-io2 out">${arr(c.out).map(x => row(x, '−')).join('')}</ul>` : ''}
      ${arr(c.in).length ? `<p class="lab">넣은 것 — 왜 넣나</p><ul class="po-io2 in">${arr(c.in).map(x => row(x, '+')).join('')}</ul>` : ''}
      ${arr(c.considered).length ? `<details class="po-more"><summary>고려했지만 안 넣은 것 ${arr(c.considered).length}</summary><ul class="po-io2">${arr(c.considered).map(x => `<li><b>${tk(x.ticker)}</b><span data-g>${esc(txt(x.why_not || x.why))}</span></li>`).join('')}</ul></details>` : ''}
      ${c.before || c.after ? `<p class="note">과거로 돌려 보면 — 바꾸기 전 ${btMini(c.before)} → 바꾼 뒤 ${btMini(c.after)}</p>` : ''}
    </article>`;
  }
  function changesHtml(j) {
    const PC = arr(j.port_changes).slice().reverse(), CK = arr(j.port_checks).slice(-8).reverse();
    if (!PC.length && !CK.length) return '';
    return `<h2 class="sec">바뀐 기록 <small>방아쇠가 울리면 다시 보고, 빼고 넣은 까닭을 남긴다</small></h2>
      ${PC.length ? PC.map(changeCard).join('') : '<p class="note">아직 바꾼 적 없음 — 2026-12-10 종가에 처음 담은 그대로.</p>'}
      ${CK.length ? `<details class="po-more"><summary>점검했지만 그대로 둔 것 ${CK.length}</summary><ul class="po-io2">${CK.map(c => `<li><b>${esc(c.port || '')}</b> <span class="note">${esc(when(c.at))}${arr(c.trigger).length ? ' · ' + arr(c.trigger).map(x => esc(txt(x))).join(' · ') : ''}</span><span data-g>${esc(txt(c.why_keep))}</span></li>`).join('')}</ul></details>` : ''}`;
  }

  /* 운용 기록 그래프(12/11 20:38 석스님 "매일매일 수익률, mdd 등 … 기록해놓고 그래프를 그리자. 지금은 점이겠지만 시간이 흐르면 그래프가")
     공개 파일 ../core/wealth/ports/track.json(서버 wealth-ports-track, core/wealth/ports_track.py) — 모델 포트라 잠금 없이 바로 읽음 */
  const PCOL = {'공격': '#c2561c', '방어': '#1f6f6a', '노후': '#3e7cb1', '올라운드': '#9c7a2b', QQQ: '#5b6b75', SPY: '#9aa7ae'};
  let TRACK = null;
  async function loadTrack() { try { TRACK = await get('../core/wealth/ports/track.json'); } catch (e) { TRACK = null; } return TRACK; }
  function trackSvg(T) {
    const lines = [...Object.entries(T.ports || {}).map(([k, v]) => [k, v.series, false]), ...Object.entries(T.bench || {}).map(([k, v]) => [k, v.series, true])].filter(x => x[1] && x[1].length);
    if (!lines.length) return '';
    const days = [...new Set(lines.flatMap(x => x[1].map(r => r[0])))].sort();
    const vals = lines.flatMap(x => x[1].map(r => r[1] - 100));
    let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals); if (hi - lo < 4) { hi += 2; lo -= 2; }
    const W = 760, H = 260, L = 44, R = 12, Tp = 12, Bt = 26;
    const X = d => L + (days.length > 1 ? days.indexOf(d) / (days.length - 1) : 0.5) * (W - L - R);
    const Y = v => Tp + (hi - v) / (hi - lo) * (H - Tp - Bt);
    const step = Math.max(1, Math.ceil((hi - lo) / 5));
    let grid = '';
    for (let g = Math.ceil(lo / step) * step; g <= hi; g += step) grid += `<line x1="${L}" x2="${W - R}" y1="${Y(g)}" y2="${Y(g)}" class="po-gl${g === 0 ? ' z' : ''}"/><text x="${L - 6}" y="${Y(g) + 4}" class="po-gt">${g > 0 ? '+' : ''}${g}%</text>`;
    const xl = [days[0], days[days.length - 1]].filter((d, i, a) => a.indexOf(d) === i).map(d => `<text x="${X(d)}" y="${H - 6}" class="po-gt ${d === days[0] ? 's' : 'e'}">${esc(sdate(d))}</text>`).join('');
    const path = lines.map(([k, ser, b]) => ser.length > 1
      ? `<polyline points="${ser.map(r => `${X(r[0]).toFixed(1)},${Y(r[1] - 100).toFixed(1)}`).join(' ')}" fill="none" stroke="${PCOL[k] || '#888'}" stroke-width="${b ? 1.5 : 2.4}"${b ? ' stroke-dasharray="5 4"' : ''}/>`
      : `<circle cx="${X(ser[0][0])}" cy="${Y(ser[0][1] - 100)}" r="${b ? 3 : 4.5}" fill="${PCOL[k] || '#888'}"/>`).join('');
    return `<svg viewBox="0 0 ${W} ${H}" class="po-chart" role="img" aria-label="추천 포트 누적 수익률">${grid}${path}${xl}</svg>
      <ul class="po-gleg">${lines.map(([k, , b]) => `<li><i style="background:${PCOL[k] || '#888'}"${b ? ' class="b"' : ''}></i>${esc(k)}</li>`).join('')}</ul>`;
  }
  function trackHtml(T) {
    if (!T || !T.ports || !Object.keys(T.ports).length) return '';
    const rows = [...Object.entries(T.ports), ...Object.entries(T.bench || {})];
    const one = Math.max(...rows.map(([, v]) => (v.series || []).length)) <= 1;
    const c = (v, d = 1) => v == null ? '–' : `<span class="${cls(v)}">${v > 0 ? '+' : ''}${fmt(v, d)}%</span>`;
    const n = (v, d = 1) => v == null ? '–' : fmt(v, d);
    return `<h2 class="sec">운용 기록 <small>${esc(sdate(T.start))} 미국 종가에 산 것으로 시작 · ${esc(sdate(T.asof))}까지 · 매일 아침 갱신</small></h2>
      ${trackSvg(T)}
      ${one ? '<p class="note">아직 첫날이라 점 하나씩 — 날이 쌓이면 선이 된다. 한 달 지켜본 뒤(1월 둘째 주) 계좌마다 어느 포트를 따라갈지 정할 재료로 쓴다.</p>' : ''}
      <div class="po-scroll"><table class="board num po-tt"><thead><tr><th></th><th>누적</th><th>지금 낙폭</th><th>최대 낙폭</th><th>변동성</th><th>베타</th><th>샤프</th><th>QQQ 대비</th><th>오른 날</th><th>교체</th></tr></thead><tbody>
      ${rows.map(([k, v]) => { const m = v.m || {}; return `<tr><td><b style="color:${PCOL[k] || 'inherit'}">${esc(k)}</b></td><td>${c(m.cum, 2)}</td><td>${c(m.dd)}</td><td>${c(m.mdd)}</td><td>${m.vol20 == null ? '–' : n(m.vol20) + '%'}</td><td>${n(m.beta, 2)}</td><td>${n(m.sharpe, 2)}</td><td>${m.vs_qqq == null ? '–' : c(m.vs_qqq)}</td><td>${m.up_ratio == null ? '–' : n(m.up_ratio, 0) + '%'}</td><td>${(T.bench || {})[k] || m.changes == null ? '–' : m.changes}</td></tr>`; }).join('')}
      </tbody></table></div>
      <p class="note">변동성은 최근 20일을 1년으로 늘린 값, 베타·샤프는 20일이 쌓이면 나온다. 산 뒤엔 다시 맞추지 않고 그대로 들고 간다(바꿀 때만 그날 종가로 갈아탐).</p>`;
  }

  function draw(el, d, fresh) {
    const j = d.j, perf = d.perf || {};
    ETF = (d.etf_look && d.etf_look.etfs) || {};
    if (!j) { el.innerHTML = '<div class="empty">아직 모아보기 판단이 없습니다. 판단이 나오면 추천 포트가 여기에 뜹니다.</div>'; return; }
    const P = picksOf(j), M = arr(j.model_ports);
    const bm = j.benchmarks ? Object.entries(j.benchmarks).map(([k, v]) => `${esc(k)} ${p0(((v || {})['3y'] || {}).cagr)}·${p0(((v || {})['3y'] || {}).mdd)}`).join(' · ') : '';
        el.innerHTML = `<p class="dateline bf-date"><b>자산관리사 판단</b>${j.at ? ` · ${when(j.at)}` : ''} · 모아보기 기준${fresh ? '' : ' <span class="po-old">· 저장된 판 — 새 판 받는 중</span>'}</p>
      ${P.length ? `<h2 class="sec po-h">추천 ${P.length} <small>포트마다 한 문장 논지 · 담는 것 · 근거 5칸 · 성적 한 줄 — 단추를 누르면 근거 9줄·고른 이유·성적 표</small></h2><div class="po-cards">${P.map((p, i) => card(p, i, j, perf)).join('')}</div>` : '<p class="note">이번 판단엔 추천이 없습니다.</p>'}
      ${trackHtml(TRACK)}
      ${M.length && !arr(j.picks).length ? oldTable(M, perf) : ''}
      ${changesHtml(j)}
      ${bm ? `<p class="note">비교(3년 CAGR·MDD) — ${bm}</p>` : ''}
      <p class="note bf-foot">투자 권유가 아니라 장부 자료로 낸 점검이다. 결정은 석스님 몫. 계좌별 판단·백테스트·트리거는 <a href="/wealth/">자산관리사</a>에서. 종목 이름을 누르면 TOP100 분석, ETF는 '속 ›'을 누르면 담은 종목.</p>`;
    if (typeof gloss === 'function') gloss(el);
    if (window.TextFit && window.TextFit.run) window.TextFit.run(el);
    const openSheet = sh => { if (!sh) return; el.querySelectorAll('.po-sheet:not([hidden])').forEach(x => { x.hidden = true; }); sh.hidden = false; document.documentElement.classList.add('po-noscroll'); const x = sh.querySelector('.po-x'); if (x) x.focus({preventScroll: true}); };
    const closeSheet = () => { el.querySelectorAll('.po-sheet:not([hidden])').forEach(x => { x.hidden = true; }); document.documentElement.classList.remove('po-noscroll'); };
    el.querySelectorAll('[data-sheet]').forEach(b => b.onclick = () => openSheet(el.querySelector('#' + CSS.escape(b.dataset.sheet))));
    el.querySelectorAll('.po-sheet').forEach(sh => sh.onclick = ev => { if (ev.target === sh || ev.target.closest('.po-x')) closeSheet(); });
    if (!window.__poEsc) { window.__poEsc = 1; addEventListener('keydown', e => { if (e.key === 'Escape') { document.querySelectorAll('#v-port .po-sheet:not([hidden])').forEach(x => { x.hidden = true; }); document.documentElement.classList.remove('po-noscroll'); } }); }
    el.querySelectorAll('[data-pt]').forEach(a => a.onclick = ev => {
      ev.preventDefault();
      const li = el.querySelector('#' + CSS.escape(a.dataset.pt)); if (!li) return;
      const sh = li.closest('.po-sheet'); if (sh && sh.hidden) openSheet(sh);
      const d1 = li.closest('details'); if (d1) d1.open = true;
      const d2 = d1 && d1.parentElement && d1.parentElement.closest('details'); if (d2) d2.open = true;
      el.querySelectorAll('.po-ev li.on').forEach(x => x.classList.remove('on')); li.classList.add('on');
      String(a.dataset.pt2 || '').split(' ').filter(Boolean).forEach(k => { const o = el.querySelector('#' + CSS.escape(k)); if (o) o.classList.add('on'); });
      requestAnimationFrame(() => li.scrollIntoView({behavior: 'smooth', block: 'center'}));
    });
    el.querySelectorAll('[data-etf]').forEach(b => b.onclick = () => {
      const box = b.closest('.po-g').querySelector('.po-etfbox'), t = b.dataset.etf, open = b.getAttribute('aria-expanded') === 'true';
      b.closest('.po-g').querySelectorAll('[data-etf]').forEach(x => x.setAttribute('aria-expanded', 'false'));
      if (open) { box.hidden = true; return; }
      b.setAttribute('aria-expanded', 'true'); box.innerHTML = etfBox(t); box.hidden = false;
      if (window.TextFit && window.TextFit.run) window.TextFit.run(box);
    });
  }

  let LAST = null, SEQ = 0;
  /* 12/11 두 번째 시각(제미나이 high, 수신기 판정 4): 잠금(401·403)이면 이 기기 저장판·LAST를 지우고, 늦게 끝난 loadT100·loadTrack 콜백이
     잠금 화면을 덮어 비공개 판을 다시 그리지 못하게 요청 번호(SEQ)로 막는다. */
  async function show(el, afterLogin) {
    const seq = ++SEQ, live = () => seq === SEQ && LAST && el.isConnected;
    const c = cacheGet();
    if (c && c.j) { LAST = c; draw(el, c, false); }
    else el.innerHTML = '<div class="empty">자산관리사 장부를 여는 중입니다.</div>';
    loadT100().then(() => { if (live()) draw(el, LAST, LAST !== c); });   // TOP100 링크는 늦게 와도 됨
    loadTrack().then(() => { if (live()) draw(el, LAST, LAST !== c); });   // 운용 기록 그래프(공개 파일)
    const res = await book();
    if (seq !== SEQ) return;
    if (res.lock) { LAST = null; try { localStorage.removeItem(CK); } catch (e) { /* 못 지워도 잠금 화면은 그림 */ } }
    if (res.lock) return lockBox(el, afterLogin ? '비밀번호는 맞았는데 이 기기에 잠금 쿠키가 남지 않았어요. seoks.app 주소로 열었는지, 브라우저 쿠키 설정을 확인해 주세요.' : '');
    if (res.err) {
      if (c && c.j) { const o = el.querySelector('.po-old'); if (o) o.textContent = ` · 저장된 판(${res.err} — 새 판을 못 받음)`; return; }
      el.innerHTML = `<div class="empty">자산관리사 장부에 닿지 못했습니다(${esc(res.err)}). 잠시 뒤 다시 열어 주세요. <a href="/wealth/">자산관리사 ›</a></div>`; return;
    }
    LAST = res.d; draw(el, res.d, true);
  }
  window.BRIEF_PORT = {show};
})();
