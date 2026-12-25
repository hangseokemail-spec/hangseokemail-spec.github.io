/* 석스 브리프 Port 탭 — 자산관리사 추천 포트(모아보기 판단의 추천 카드)를 브리프 모양으로 (석스님 12/11 17:42 "이건 매일 볼만할것 같아")
   12/11 19:48 석스님: 브리프에는 추천 포트만 — 위의 판단 논지·이번 달 성적 줄, '뺀다·넣는다'(내 포트 기준 말)는 싣지 않고 자산관리사에서만.
   12/12 15:55 석스님 "모델 포트 비공개 아니니까 자물쇠 지우고, '자산관리사 판단' 빼고, 그냥 추천 4. 목적은 클릭하면 보여 주자" —
   자료는 공개 파일 ../core/wealth/ports/picks.json(서버가 /api/wealth/pick의 j·etf_look과 같은 모양으로 씀, 계좌 견줌 칸은 빠짐)을 먼저 읽는다.
   파일이 아직 없으면 예비로 장부 API(/api/wealth/pick, 쿠키가 있는 기기만)를 한 번 보고, 그것도 없으면 '준비 중' 한 줄. 잠금 화면·비밀번호 칸은 없앴다.
   근거 9칸 순서·이름은 wealth/panels.js와 같게 둔다('fit' = '목적 달성' — 12/24 20:13 석스님 "목적 잣대라는 말이 이상하다"로 바꿈, 12/12 석스님 "보유 포트와 궁합 이거 빼라니까 … 이 포트는 내 포트와 전혀 상관없이 목적에 맞게 짰는데"). 칸 원본은 core/wealth/JUDGE.md 14절. */
(function () {
  const NINE = [['flow', '시대 흐름'], ['growth', '성장(실적)'], ['est', '추정치 변화'], ['val', '밸류(선행 PER·PEG)'], ['trend', '추세'], ['money', '자금흐름'], ['fit', '목적 달성'], ['counter', '반론'], ['break', '깨지는 조건']];
  const DIRK = {'공격 강화': 'atk', '방어 보강': 'def', 'MDD 낮추기': 'mdd', '편집장 포트': 'editor', '바벨': 'barbell', '공격': 'atk2', '방어': 'def2', '노후': 'ret', '올라운드': 'allround'};
  /* 포트 목적 — 자료 칸(purpose·goal·rule)이 있으면 그것, 없으면 core/wealth/ports/20261211.json의 rule(= JUDGE.md 14절 넷)을 그 뜻 그대로 */
  const PURPOSE = {'공격': '수익률 최우선 — 최대 낙폭 -45%까지 감수. 흑자·성장·펀더멘털 좋은 기업만', '방어': 'QQQ 이상 수익 + 시장이 하락할 때 덜 빠지는 방어력. 흑자 기업만',
    '노후': '연 8~10%, 최대 낙폭 -10% 안쪽, 가장 안정적으로', '올라운드': '적당한 수익(QQQ 이상)과 방어력, 낙폭 -20% 안쪽'};
  const purposeOf = p => txt(p.purpose || p.goal || p.rule) || PURPOSE[String(p.direction || p.title || '').trim()] || PURPOSE[Object.keys(PURPOSE).find(k => String(p.title || '').includes(k)) || ''] || '';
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
  const CK = 'seoks-brief-port-v2';   // 12/12 공개판으로 바꾸며 새 이름(옛 v1은 show에서 지움)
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
      return {d: {j: j.j || null, perf: j.perf || {}, etf_look: j.etf_look || null, got: Date.now()}};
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

  /* 12/12 14:50 석스님 "원형 그래프 빼고 어떤 종목 몇 %인지 잘 시각화" — 종목별 가로 막대. 12/22: 같은 비중을 두 번 그리던 위쪽 띠는 뺐고, 막대 길이는 비중에 비례한다(전에는 긴 막대 끝이 잘려 16%와 15%가 같아 보였음).
     색은 종류별: 기업 --keel, ETF --brass(빗금), 현금·채권 --spy. 같은 항목·숫자를 원형 때와 그대로 보인다(빠지는 종목 없음). */
  const SAFE_RE = /^(TLT|IEF|SHY|BIL|SGOV|CASH|현금|USD|AGG|BND|TIP|VGSH)$/;
  const kindCls = (p, k) => SAFE_RE.test(String(k).toUpperCase()) ? 's' : kindOf(p, k) === 'ETF' ? 'e' : 'c';
  function bars(p) {
    const W = Object.entries(p.weights || {}).map(([k, v]) => [k, +v]).filter(([, v]) => v > 0);
    if (!W.length) return '';
    const mx = Math.max(...W.map(([, v]) => v));
    const rows = W.map(([k, v]) => ({k, v, c: kindCls(p, k)})).sort((x, y) => y.v - x.v);
    const kinds = [['c', '기업'], ['e', 'ETF'], ['s', '현금·채권']].filter(([c]) => rows.some(r => r.c === c));
    const leg = `<p class="lab">담는 것과 비중${kinds.length > 1 ? `<span class="po-bk" data-textfit="off">${kinds.map(([c, n]) => `<span><i class="${c}"></i>${n}</span>`).join('')}</span>` : ''}</p>`;
    const row = r => `<li class="${r.c}"><span class="po-bn">${kindOf(p, r.k) !== 'ETF' ? `<b>${tk(r.k)}</b>` : `<button type="button" class="po-etf" data-etf="${esc(r.k)}" aria-expanded="false">${esc(r.k)} <span>속 ›</span></button>`}</span><span class="po-bw"><i style="width:${(r.v / mx * 100).toFixed(1)}%"></i></span><b class="num po-bv">${fmt(r.v, r.v % 1 ? 1 : 0)}%</b></li>`;
    return `${leg}<ul class="po-bars">${rows.map(row).join('')}</ul><div class="po-etfbox" hidden></div>`;
  }
  /* 12/12 15:54 석스님 2차 12번: 5칸 합침(O2 안)을 되돌림 — 합치면 두 칸 중 낮은 쪽만 보여 정보가 준다. 카드에도 9칸을 작은 3×3 칩으로 다 보인다(nine(…, true)). */
  /* 성적 한 줄 — 이 포트 3년 연 수익률·최대 낙폭(QQQ 나란히) + 추천 뒤 실제. 전체 표는 [과거 성적 표] */
  /* 12/12 16:56 3차 7번: 카드마다 되풀이되던 'QQQ 3년(같은 숫자 네 번)'은 뺌 — QQQ 3년은 [과거 성적 표]·[수익률] 겹창에 그대로 */
  function perfLine(bt, bm, aft) {
    const x = (bt || {})['3y'] || {};
    const me = x.cagr != null ? `과거 3년 최대 낙폭 <b class="num">${p0(x.mdd)}</b>` : '';
    return me || aft ? `<span class="po-perf">${me}${aft ? `<span class="po-aft">${aft}</span>` : ''}</span>` : '';
  }
  /* 12/12 16:56 3차 7번: 포트 이름 옆 최근 수익률 — track.json ports[포트].series로 코드 계산(1일·1주=5거래일·1달=20거래일·누적).
     기간이 모자라면 그 칸은 없음(시작점과 같아지면 누적과 같은 숫자라 뺌). SPY·QQQ는 같은 날짜 구간의 bench series로 계산해
     카드에는 '앞섬·뒤짐' 차이(%p)만, 두 지수 자체 수익률은 머리 한 줄에 한 번만(같은 숫자 네 번 금지). */
  const PER = [['1일', 1], ['1주', 5], ['1달', 20]];
  const valAt = (ser, d) => { const r = arr(ser).find(x => x[0] === d); return r && r[1] ? +r[1] : null; };
  function span(ser, n) {
    ser = arr(ser); if (ser.length < 2) return null;
    const e = ser[ser.length - 1], b = n == null ? ser[0] : ser[ser.length - 1 - n];
    return b && b[1] ? {v: (e[1] / b[1] - 1) * 100, from: b[0], to: e[0]} : null;
  }
  function benchRet(T, k, from, to) { const s = (((T && T.bench) || {})[k] || {}).series, a = valAt(s, from), b = valAt(s, to); return a && b ? (b / a - 1) * 100 : null; }
  function rets(T, name) {
    const s = arr((((T && T.ports) || {})[name] || {}).series);
    if (s.length < 2) return [];
    let out = PER.filter(([, n]) => s.length > n + 1).map(([lab, n]) => Object.assign({lab}, span(s, n)));
    if (out.length > 2) out = out.filter(o => o.lab !== '1일');   // 1주·1달이 생기면 1일은 빼고 겹창 그래프로
    out.push(Object.assign({lab: '누적'}, span(s, null)));
    return out.filter(o => o.v != null && isFinite(o.v)).map(o => Object.assign(o, {spy: benchRet(T, 'SPY', o.from, o.to), qqq: benchRet(T, 'QQQ', o.from, o.to)}));
  }
  const portName = p => { const t = String(p.direction || p.title || '').trim(); return Object.keys(PURPOSE).find(k => t === k) || Object.keys(PURPOSE).find(k => t.includes(k)) || t; };
  const gap = (v, k) => v == null || !isFinite(v) ? '' : `${k}보다 <b class="${cls(v)}">${v > 0 ? '+' : v < 0 ? '−' : ''}${fmt(Math.abs(v), 1)}%p</b>`;
  function retChips(T, p) {
    const R = rets(T, portName(p)); if (!R.length) return '';
    return `<span class="po-rt" data-textfit="off" aria-label="최근 수익률">${R.map(o => `<span class="po-r"><em>${o.lab}</em><b class="num ${cls(o.v)}">${sg(o.v, 2)}</b><small>${[gap(o.v - (o.spy ?? NaN), 'SPY'), gap(o.v - (o.qqq ?? NaN), 'QQQ')].filter(Boolean).join(' · ')}</small></span>`).join('')}</span>`;
  }
  /* 머리 한 줄 — 기준일과 같은 기간 SPY·QQQ 자체 수익률(카드 차이의 기준) */
  function benchLine(T, P) {
    if (!T || !T.ports) return '';
    const name = P.map(portName).find(n => (T.ports[n] || {}).series) || Object.keys(T.ports)[0];
    const R = rets(T, name); if (!R.length) return '';
    const one = k => R.map(o => { const v = k === 'SPY' ? o.spy : o.qqq; return v == null ? '' : `${R.length > 1 ? `${o.lab} ` : ''}<b class="num ${cls(v)}">${sg(v, 2)}</b>`; }).filter(Boolean).join(' ');
    const asof = T.asof || (R[0] && R[0].to);
    return `<span class="po-bm" data-textfit="off">${asof ? `${esc(sdate(asof))} 종가 기준` : ''}${R.length === 1 ? ` · 누적은 ${esc(sdate(R[0].from))}부터` : ''} · 같은 기간 <span class="nw">SPY ${one('SPY')}</span> · <span class="nw">QQQ ${one('QQQ')}</span></span>`;
  }
  /* 12/20 석스님 "공격, 방어 옆에 1일, 1주..수익률 빼자.. 수익률 버튼만 있으면 될듯" — 카드 이름 옆 수익률 줄(retChips)과 머리 SPY·QQQ 줄(benchLine)은
     화면에서 빼고, 같은 숫자(1일·1주·1달·누적 + SPY·QQQ보다 %p, 두 지수 자체 수익률)를 [수익률] 겹창 맨 위 표로 옮김 */
  function recentTable(T, P) {
    if (!T || !T.ports) return '';
    const names = [...new Set(P.map(portName))].filter(n => rets(T, n).length);
    if (!names.length) return '';
    const R0 = rets(T, names[0]), labs = R0.map(o => o.lab), asof = T.asof || (R0[0] && R0[0].to);
    const pc = v => v == null || !isFinite(v) ? '–' : `<b class="${cls(v)}">${sg(v, 2)}</b>`;
    const pp = (v, k) => v == null || !isFinite(v) ? '' : `<small>${k} <b class="${cls(v)}">${v > 0 ? '+' : v < 0 ? '−' : ''}${fmt(Math.abs(v), 1)}%p</b></small>`;
    const rowP = n => { const R = rets(T, n); return `<tr><td><b style="color:${PCOL[n] || 'inherit'}">${esc(n)}</b></td>${labs.map(l => { const o = R.find(x => x.lab === l); return o ? `<td>${pc(o.v)}<br>${pp(o.v - (o.spy ?? NaN), 'SPY')}<br>${pp(o.v - (o.qqq ?? NaN), 'QQQ')}</td>` : '<td>–</td>'; }).join('')}</tr>`; };
    const rowB = k => `<tr><td><b style="color:${PCOL[k] || 'inherit'}">${k}</b></td>${R0.map(o => `<td>${pc(k === 'SPY' ? o.spy : o.qqq)}</td>`).join('')}</tr>`;
    return `<p class="lab" data-textfit="off">최근 수익률 <small>${asof ? `${esc(sdate(asof))} 종가 기준` : ''}${labs.includes('누적') && R0.length ? ` · 누적은 ${esc(sdate(R0[R0.length - 1].from))}부터` : ''} · 1주=5거래일 · 작은 글씨는 SPY·QQQ보다 앞섬(+)·뒤짐(−)</small></p>
      <div class="po-scroll"><table class="board num po-tt po-rtt"><thead><tr><th></th>${labs.map(l => `<th>${l}</th>`).join('')}</tr></thead><tbody>${names.map(rowP).join('')}${rowB('SPY')}${rowB('QQQ')}</tbody></table></div>`;
  }
  /* 시트 — 카드 높이를 바꾸지 않게 화면 위에 띄워 연다(O2 3절). 닫기 단추·바깥 누르기·Esc */
  const sheet = (id, kind, title, body) => `<div class="po-sheet" id="${id}-${kind}" hidden role="dialog" aria-label="${esc(title)}"><div class="po-sbox"><header><b>${esc(title)}</b><button type="button" class="po-x" aria-label="닫기">닫기</button></header><div class="po-sbody">${body}</div></div></div>`;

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
      <p class="note">${esc(e.note || e.from || '')}${e.asof ? ` · 기준 ${esc(e.asof)}` : ''}${e.stale ? ' · 지난주 자료' : ''}</p></div>`;
  }
  /* 근거 9칸 — 칸 이름 + 좋음·보통·나쁨 배지만(12/12 석스님 "좋음 나쁨 이렇게만 직관적으로 … 자세한건 거기서 보라고").
     누르면 아래 '근거 순서대로 읽기'를 펴고 그 줄로 */
  function nine(ev, id, small) {
    return `<div class="po-nine${small ? ' po-n9' : ''}"${small ? ' data-textfit="off"' : ''} aria-label="근거 9칸">${NINE.map(([k, nm]) => { const v = ev && ev[k], l = LV(v); return `<a href="#${id}-${k}" class="po-c ${l}" data-pt="${id}-${k}" title="눌러서 자세히 — 아래 근거 순서대로 읽기"><b>${small && k === 'val' ? '밸류에이션' : nm}</b><i class="po-bd">${LVW[l]}</i></a>`; }).join('')}</div>`;
  }
  /* 근거 두 줄 — 숫자 한 줄(text) + 그래서 무슨 뜻 한 줄(why, 없으면 text만) */
  function evList(ev, id) {
    return `<ol class="po-ev">${NINE.map(([k, nm]) => { const v = ev && ev[k], l = LV(v); return `<li class="${l}" id="${id}-${k}"><b>${nm} <i class="po-bd ${l}">${LVW[l]}</i></b><span data-g>${v && txt(v) ? esc(txt(v)) : '<span class="note">자료 없음</span>'}${v && v.asof ? ` <small>(${esc(v.asof)})</small>` : ''}${v && v.why ? `<br><em class="po-why2">${esc(v.why)}</em>` : ''}</span></li>`; }).join('')}</ol>`;
  }
  /* 과거 성적 표 — 12/12 18:49 석스님 "1일, 1주, 1개월, YTD, 1년, 3년, 5년, 최대 MDD, 베타 — 이 순서대로".
     · 1년·3년·5년(연 수익률)·최대 MDD = 판단의 backtest 칸(서버 백테스트: 월초 재조정·배당 재투자, how에 적힌 종가까지) — 카드 '과거 3년 연'과 같은 출처.
       최대 MDD = 1년·3년·5년·2022 낙폭 가운데 가장 깊은 것(= 백테스트 기간 안 가장 깊은 낙폭). 비교 줄은 판단의 benchmarks.
     · 1일·1주(5거래일)·1개월(20거래일)·YTD·베타 = 판단 칸에 없어 허브 시세 ../stock/data/px/<티커>.json(Desk·Chart가 읽는 그 파일)으로
       같은 비중 묶음을 같은 방식(월초 재조정·배당 재투자)으로 계산. 베타 = 최근 1년(252거래일) 일간 수익률을 SPY 일간 수익률에 회귀(공분산/분산).
       (12/12 확인: 이 계산으로 1·3·5년을 돌리면 서버 백테스트와 0.1~2%p 안에서 맞음 — 같은 시세·같은 방식)
     · 못 계산하는 칸은 '–'와 이유 꼬리표. 숫자를 지어내지 않는다. 시세 파일은 겹창을 처음 열 때만 받는다. */
  const BTH = [['d1', '1일'], ['w1', '1주'], ['m1', '1개월'], ['ytd', 'YTD'], ['y1', '1년'], ['y3', '3년'], ['y5', '5년'], ['mdd', '최대 MDD'], ['beta', '베타']];
  const BENCH = ['SPY', 'QQQ', 'RSP'];
  const CASH_RE = /^(CASH|현금|USD|원화|KRW)$/i;
  const pxKey = t => { const k = String(t || '').trim().toUpperCase().replace('.', '-'); return /^[A-Z][A-Z0-9-]{0,9}$/.test(k) ? k : null; };
  const PX = {}, PXP = {};
  function pxParse(f) {
    if (!f || f.d0 == null || !Array.isArray(f.c) || !Array.isArray(f.dd)) return null;
    const ymd = n => { const x = String(n); return `${x.slice(0, 4)}-${x.slice(4, 6)}-${x.slice(6, 8)}`; };
    let t = Date.parse(ymd(f.d0) + 'T12:00:00Z'); if (!isFinite(t)) return null;
    const m = new Map(); if (f.c[0] != null) m.set(ymd(f.d0), +f.c[0]);
    for (let i = 0; i < f.dd.length; i++) { t += f.dd[i] * 864e5; const c = f.c[i + 1]; if (c != null && +c > 0) m.set(new Date(t).toISOString().slice(0, 10), +c); }
    const dv = {}; arr(f.dv).forEach(x => { if (Array.isArray(x)) dv[ymd(x[0])] = +x[1] || 0; });
    const ds = [...m.keys()];
    return ds.length ? {m, dv, d: ds, last: ds[ds.length - 1]} : null;
  }
  function pxLoad(t) { return PXP[t] = PXP[t] || fetch(`../stock/data/px/${encodeURIComponent(t)}.json`).then(r => r.ok ? r.json() : null).then(f => (PX[t] = pxParse(f))).catch(() => (PX[t] = null)); }
  /* 배당 재투자 지수(시장 달력 cal 위, 쉬는 날은 앞 값) */
  function trOn(P, cal) {
    const out = new Array(cal.length).fill(null); let lv = null, prev = null;
    for (let i = 0; i < cal.length; i++) { const c = P.m.get(cal[i]); if (c != null) { lv = prev == null ? 1 : lv * (c + (P.dv[cal[i]] || 0)) / prev; prev = c; } out[i] = lv; }
    return out;
  }
  /* 같은 비중 묶음 — i0 날 종가에 비중대로 사고, 달이 바뀐 첫 거래일 종가에 다시 맞춤 */
  function pIdx(W, I, cal, i0) {
    const ks = Object.keys(W), s = ks.reduce((a, k) => a + W[k], 0); let v = 1, h = null, mon = ''; const out = [];
    for (let i = i0; i < cal.length; i++) {
      if (h) v = ks.reduce((a, k) => a + h[k] * I[k][i], 0);
      if (!h || cal[i].slice(0, 7) !== mon) { h = {}; ks.forEach(k => { h[k] = v * W[k] / s / I[k][i]; }); mon = cal[i].slice(0, 7); }
      out.push(v);
    }
    return out;
  }
  /* 표 하나(여러 줄)를 같은 기준일로 계산 → {asof, R:{줄: {d1,w1,m1,ytd,beta, why:{칸:이유}}}} */
  function pxCalc(rows) {
    const spy = PX.SPY; if (!spy) return {err: 'SPY 시세 없음'};
    const need = [...new Set(rows.flatMap(r => Object.keys(r.W)).filter(k => !CASH_RE.test(k)))];
    const lasts = [spy.last, ...need.map(k => PX[k] && PX[k].last).filter(Boolean)];
    const asof = lasts.sort()[0], cal = spy.d.filter(x => x <= asof), n = cal.length;
    const I = {SPY: trOn(spy, cal)}; need.forEach(k => { if (PX[k]) I[k] = trOn(PX[k], cal); });
    const yb = cal.map(x => x < `${asof.slice(0, 4)}-01-01`).lastIndexOf(true);
    const at = {d1: n - 2, w1: n - 6, m1: n - 21, ytd: yb, beta: n - 253};
    const TAG = {d1: '1일', w1: '1주', m1: '1개월', ytd: '올해 시작', beta: '1년'};
    const R = {};
    rows.forEach(r => {
      const o = {why: {}}, ks = Object.keys(r.W);
      if (!ks.length) { Object.keys(at).forEach(c => { o.why[c] = '비중 자료 없음'; }); R[r.key] = o; return; }
      const nofile = ks.filter(k => !CASH_RE.test(k) && !PX[k]);
      ks.filter(k => CASH_RE.test(k)).forEach(k => { I[k] = I[k] || cal.map(() => 1); });
      Object.entries(at).forEach(([c, i0]) => {
        if (nofile.length) { o.why[c] = `${nofile.join('·')} 시세 없음`; return; }
        if (i0 < 0) { o.why[c] = `${TAG[c]} 자료 없음`; return; }
        const miss = ks.filter(k => I[k][i0] == null);
        if (miss.length) { o.why[c] = `${miss.join('·')} ${TAG[c]} 자료 없음`; return; }
        const P = pIdx(r.W, I, cal, i0);
        if (c !== 'beta') { o[c] = (P[P.length - 1] / P[0] - 1) * 100; return; }
        const S = I.SPY.slice(i0); if (S.some(x => x == null)) { o.why[c] = 'SPY 1년 자료 없음'; return; }
        const rp = [], rm = []; for (let i = 1; i < P.length; i++) { rp.push(P[i] / P[i - 1] - 1); rm.push(S[i] / S[i - 1] - 1); }
        const mp = rp.reduce((a, x) => a + x, 0) / rp.length, mm = rm.reduce((a, x) => a + x, 0) / rm.length;
        let cv = 0, vr = 0; rp.forEach((x, i) => { cv += (x - mp) * (rm[i] - mm); vr += (rm[i] - mm) ** 2; });
        if (vr > 0) o.beta = cv / vr; else o.why[c] = '계산 불가';
      });
      R[r.key] = o;
    });
    return {asof, R};
  }
  /* 표 줄 만들기 — 카드는 이 포트 + 비교 줄, [수익률] 겹창은 포트 넷 + 비교 줄 */
  const wOf = p => { const W = {}; Object.entries(p.weights || {}).forEach(([k, v]) => { const t = CASH_RE.test(k) ? 'CASH' : pxKey(k); if (t && +v > 0) W[t] = (W[t] || 0) + +v; }); return W; };
  function btRows(P, bm) {
    const rows = P.map((p, i) => ({key: `p${i}`, name: P.length > 1 ? portName(p) : '이 포트', color: P.length > 1 ? PCOL[portName(p)] : '', bt: p.backtest || null, W: wOf(p)}));
    BENCH.filter(k => (bm && bm[k]) || k !== 'RSP').forEach(k => rows.push({key: k, name: k, bench: 1, bt: (bm && bm[k]) || null, W: {[k]: 100}}));
    return rows;
  }
  const BTS = {};   // 표 id → {rows, res}
  function btCell(c, r, res) {
    const lab = (v, d, why, k = '') => v != null && isFinite(v) ? `<b class="${k}">${d === 'b' ? fmt(v, 2) : sg(v, d)}</b>` : `–${why ? `<small class="po-why0">${esc(why)}</small>` : ''}`;
    if (['y1', 'y3', 'y5', 'mdd'].includes(c)) {
      const bt = r.bt; if (!bt || !Object.keys(bt).length) return lab(null, 1, '백테스트 없음');
      if (c === 'mdd') { const m = [bt['1y'], bt['3y'], bt['5y']].map(x => x && x.mdd).concat(bt['2022_mdd']).filter(x => x != null && isFinite(x)); return lab(m.length ? Math.min(...m) : null, 1, '낙폭 자료 없음'); }
      const x = bt[{y1: '1y', y3: '3y', y5: '5y'}[c]], miss = x && arr(x.missing).length ? `${arr(x.missing).join('·')} 빠짐` : '';
      return x && x.cagr != null ? `${lab(+x.cagr, 1, '', cls(+x.cagr))}${miss ? `<small class="po-why0">${esc(miss)}</small>` : ''}` : lab(null, 1, `${{y1: '1', y3: '3', y5: '5'}[c]}년 자료 없음`);
    }
    if (!res) return '<small class="po-why0">계산 중</small>';
    if (res.err) return lab(null, 1, res.err);
    const o = res.R[r.key] || {why: {}};
    return c === 'beta' ? lab(o.beta, 'b', o.why.beta) : lab(o[c], c === 'd1' || c === 'w1' ? 2 : 1, o.why[c], cls(o[c]));
  }
  function btTableHtml(tid) {
    const T = BTS[tid]; if (!T) return '';
    const {rows, res} = T, bta = (rows.map(r => r.bt && txt(r.bt.how).match(/\d{4}-\d{2}-\d{2}/)).find(Boolean) || [])[0];
    const head = BTH.map(([c, nm]) => `<th>${nm}${c === 'y3' || c === 'y5' ? '<small>연</small>' : ''}</th>`).join('');
    const body = rows.map(r => `<tr class="${r.bench ? 'bm' : 'me'}"><td><b${r.color ? ` style="color:${r.color}"` : ''}>${esc(r.name)}</b></td>${BTH.map(([c]) => `<td>${btCell(c, r, res)}</td>`).join('')}</tr>`).join('');
    const asof = res && res.asof ? `${esc(sdate(res.asof))} 종가` : res && res.err ? '시세 없음' : '받는 중';
    return `<div class="po-scroll"><table class="board num po-bt"><thead><tr><th></th>${head}</tr></thead><tbody>${body}</tbody></table></div>
      <p class="note po-cap" data-g><b>기준일</b> 1일·1주·1개월·YTD·베타 ${asof} · 1년·3년·5년·최대 MDD ${bta ? `${esc(sdate(bta))} 종가` : '판단 백테스트'}까지.</p>
      <p class="note po-cap" data-g>1일·1주(5거래일)·1개월(20거래일)·YTD는 같은 비중 구성을 공용 시세로 계산한 기간 수익률, 3년·5년은 연 수익률(CAGR), 1년은 1년 수익률이다. 모두 월초 재조정·배당 재투자. 최대 MDD는 백테스트 기간 안에서 가장 깊은 낙폭, 베타는 최근 1년 일간 수익률을 SPY와 비교한 값이다. 오늘 고른 종목을 과거에 적용해 계산한 값이라 수익은 실제보다 크게 나온다 — 낙폭 비교용.</p>`;
  }
  function btTable(tid, P, bm) {
    const rows = btRows(P, bm), old = BTS[tid];
    BTS[tid] = {rows, res: old && JSON.stringify(old.rows.map(r => r.W)) === JSON.stringify(rows.map(r => r.W)) ? old.res : null};
    return `<div class="po-btw" data-bt="${tid}">${btTableHtml(tid)}</div>`;
  }
  /* 겹창을 열 때 — 그 표에 필요한 시세만 받아 계산하고 표 자리만 다시 그림 */
  async function btFill(sh) {
    const ws = [...sh.querySelectorAll('.po-btw')].filter(w => BTS[w.dataset.bt] && !BTS[w.dataset.bt].res); if (!ws.length) return;
    const ids = ws.map(w => w.dataset.bt);
    const need = [...new Set(['SPY', ...ids.flatMap(id => BTS[id].rows.flatMap(r => Object.keys(r.W)))].filter(k => !CASH_RE.test(k)))];
    await Promise.all(need.map(pxLoad));
    ids.forEach(id => { const T = BTS[id]; if (T && !T.res) T.res = pxCalc(T.rows); });
    document.querySelectorAll('#v-port .po-btw').forEach(w => { if (ids.includes(w.dataset.bt)) { w.innerHTML = btTableHtml(w.dataset.bt); if (window.TextFit && window.TextFit.run) window.TextFit.run(w); } });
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
    return arr(m.pending).some(x => x.ticker === t) ? `<li><b>${esc(t)}</b> 추천만 — 아직 담지 않음(트리거가 발동하면 그날 종가로 기록)</li>` : '';
  }
  function holds(p, id) {
    const H = arr(p.holdings); if (!H.length) return '';
    return `<table class="board po-ht"><thead><tr><th>종목</th><th>비중</th><th>고른 이유</th></tr></thead><tbody>${H.map((h, k) => `<tr><td><b>${tk(h.ticker)}</b>${ch(h.ticker)}<small><br>${esc(h.kind || kindOf(p, h.ticker))}</small></td><td class="num">${esc(h.weight)}%</td><td class="po-why"><span data-g>${esc(txt(h.why) || '')}</span>${h.break_rule && h.break_rule.line ? `<br><small>빼는 조건: ${esc(h.break_rule.line)}</small>` : ''}${h.evidence ? `<details class="po-hev"><summary>근거 9칸</summary>${nine(h.evidence, `${id}h${k}`)}${evList(h.evidence, `${id}h${k}`)}</details>` : ''}</td></tr>`).join('')}</tbody></table><details class="po-hev"><summary>교체 규칙</summary><p data-g>매주 토요일 협의체가 유지, 비중 조정, 교체 가운데 하나를 정합니다. 서버는 종목마다 '빼는 조건'(내년 이익 추정 60일 −5%, 실적 뒤 내년 매출 추정 −3%, 200일선 밑 20거래일이면서 S&amp;P 500보다 63일 15%p 넘게 뒤처짐)을 매일 확인해 안건에 올리지만, 조건에 걸렸다고 자동으로 빼지는 않습니다. 새 회사는 S&amp;P 500 안의 흑자 기업 가운데서 찾고, 후보 점수는 참고로만 씁니다. 분기 첫 거래일에 목표 비중에서 5%p 넘게 벗어난 종목은 되돌립니다.</p></details>`;
  }
  /* 12/12 14:50 석스님 "모델 포트도 그대로 가는데 한 줄에 2개" — 카드: 이름·논지 한 문장 → 비중 막대 | 근거 9칸(3×3 칩) → 성적 한 줄 → 단추(근거 9줄 다 보기·담은 것 고른 이유·과거 성적 표).
     단추는 시트로 열어 카드 높이가 그대로(지금 9칸·9줄·표 내용은 시트 안에 그대로). */
  function card(p, i, j, perf) {
    const id = `pt${i}`, filled = NINE.filter(([k]) => has(p.ev[k])).length, empty = filled === 0, watch = !empty && filled < 6;
    const thesis = p.thesis || firstLine(p.why) || '';
    const ins = [...new Set([p.ticker, ...arr(p.in)].map(x => (x && x.ticker) || txt(x)).map(x => String(x || '').trim()).filter(Boolean))];
    const pl = ins.map(t => pickLine(perf, t)).filter(Boolean).join('');
    const ed = /편집장/.test(p.title || p.direction || '');
    const H = arr(p.holdings), pur = purposeOf(p);
    const nineBody = `<p class="lab">근거 9칸 <small>좋음 · 보통 · 나쁨 — 칸을 누르면 아래 해당 줄로 이동</small></p>${nine(p.ev, id)}${empty ? '<p class="note">근거 9칸은 판단 담당이 채우는 중(새 판).</p>' : watch ? `<p class="note">근거 숫자 ${filled}/9칸 — 3칸 넘게 비어 '추천' 대신 '관찰'.</p>` : ''}
      <p class="lab po-lab2">근거 순서대로 읽기</p>${evList(p.ev, id)}${ed && j.editor && j.editor.method ? `<p class="note">고른 방법: ${esc(j.editor.method)}</p>` : ''}`;
    return `<article class="po-card${watch ? ' watch' : ''}">
      <header><span class="rk">${i + 1}</span><h3 data-textfit="off">${pur ? `<button type="button" class="po-pb" aria-expanded="false" aria-controls="${id}-pur">${esc(p.title || '')} <span>목적 ›</span></button>` : esc(p.title || '')}</h3><span class="bf-chip ${watch ? 'po-w' : 'po-ok'}">${watch ? '관찰' : '추천'}</span></header>
      ${pur ? `<p class="po-pur" id="${id}-pur" hidden data-g><b>목적</b>${esc(pur)}</p>` : ''}
      ${thesis ? `<p class="po-th" data-g>${esc(thesis)}</p>` : ''}
      ${p.note ? `<p class="note" data-g>${esc(txt(p.note))}</p>` : ''}
      <div class="po-g">
        <div class="po-gw">${bars(p) || '<p class="note">비중 자료 없음</p>'}</div>
        <div class="po-gf"><p class="lab">근거 9칸</p>${nine(p.ev, id, true)}${empty ? '<p class="note">판단 담당이 채우는 중.</p>' : watch ? `<p class="note">근거 ${filled}/9칸 — '관찰'.</p>` : ''}</div>
      </div>
      ${pl ? `<ul class="po-pl">${pl}</ul>` : ''}
      ${ed && j.editor && j.editor.honest ? `<p class="note">${esc(j.editor.honest)}</p>` : ''}
      <p class="po-btns" data-textfit="off">${perfLine(p.backtest, j.benchmarks, after(perf, p.direction || p.title, true))}<button type="button" class="po-open" data-sheet="${id}-nine">근거 풀이</button>${H.length ? `<button type="button" class="po-open" data-sheet="${id}-hold">고른 이유</button>` : ''}<button type="button" class="po-open" data-sheet="${id}-bt">과거 성적</button></p>
      ${sheet(id, 'nine', `${p.title || ''} — 근거 9줄`, nineBody)}
      ${H.length ? sheet(id, 'hold', `${p.title || ''} — 담은 것 ${H.length}개, 고른 이유`, holds(p, id)) : ''}
      ${sheet(id, 'bt', `${p.title || ''} — 과거 성적 표`, btTable(`${id}`, [p], j.benchmarks))}
    </article>`;
  }
  /* 예전 판단(picks 없이 model_ports만) — 백지 협의체 표 */
  function oldTable(M, perf) {
    return `<h2 class="sec">협의체 추천 포트 <small>보유 종목을 따지지 않고 방향별로 새로 짠 것</small></h2><div class="po-scroll"><table class="board num"><thead><tr><th>방향</th><th>담는 것</th><th>3년 CAGR</th><th>3년 MDD</th><th>2022 낙폭</th><th>베타</th></tr></thead><tbody>${M.map(m => { const b = m.backtest || {}; return `<tr><td><b>${esc(m.direction || '')}</b>${after(perf, m.direction)}</td><td class="po-l">${arr(m.holdings).map(h => `${tk(h.ticker)} ${esc(h.weight)}`).join(' · ')}</td><td>${p0((b['3y'] || {}).cagr)}</td><td>${p0((b['3y'] || {}).mdd)}</td><td>${p0(b['2022_mdd'])}</td><td>${b.beta ?? '–'}</td></tr>`; }).join('')}</tbody></table></div>`;
  }
  function when(iso) {
    iso = String(iso || '');
    if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) { const x = new Date(iso + 'T12:00:00+09:00'); return `${x.getUTCMonth() + 1}월 ${x.getUTCDate()}일`; }
    if (/T\d{2}:\d{2}(:\d{2})?$/.test(iso)) iso += '+09:00';   // 오프셋 없으면 한국 시각
    const d = new Date(iso); if (isNaN(d)) return esc(String(iso || '').slice(0, 16).replace('T', ' '));
    const k = new Date(d.getTime() + 9 * 3600e3), p = x => String(x).padStart(2, '0');
    return `${k.getUTCMonth() + 1}월 ${k.getUTCDate()}일(${'일월화수목금토'[k.getUTCDay()]}) ${p(k.getUTCHours())}:${p(k.getUTCMinutes())}`;
  }


  /* (12/12 15:55 석스님: 내 포트 기준 '바뀐 기록'(port_changes·port_checks)은 Port 탭에서 뺌 — 자산관리사에만) */

  /* 운용 기록 그래프(12/11 20:38 석스님 "매일매일 수익률, mdd 등 … 기록해놓고 그래프를 그리자. 지금은 점이겠지만 시간이 흐르면 그래프가")
     공개 파일 ../core/wealth/ports/track.json(서버 wealth-ports-track, core/wealth/ports_track.py) — 모델 포트라 잠금 없이 바로 읽음 */
  const PCOL = {'공격': '#c2561c', '방어': '#1f6f6a', '노후': '#3e7cb1', '올라운드': '#9c7a2b', QQQ: '#5b6b75', SPY: '#9aa7ae'};
  let TRACK = null;
  async function loadTrack() { [TRACK, COUNCIL, DAILY] = await Promise.all(['track', 'council', 'daily'].map(f => get(`../core/wealth/ports/${f}.json`).catch(() => null))); return TRACK; }
  function trackSvg(T) {
    const lines = [...Object.entries(T.ports || {}).map(([k, v]) => [k, v.series, false]), ...Object.entries(T.bench || {}).map(([k, v]) => [k, v.series, true])].filter(x => x[1] && x[1].length);
    if (!lines.length) return '';
    const days = [...new Set(lines.flatMap(x => x[1].map(r => r[0])))].sort();
    const vals = lines.flatMap(x => x[1].map(r => r[1] - 100));
    let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals); if (hi - lo < 4) { hi += 2; lo -= 2; }
    const W = innerWidth <= 760 ? 330 : 760, H = innerWidth <= 760 ? 210 : 260, L = 44, R = 12, Tp = 12, Bt = 26;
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
    return `<p class="note po-tsub">${esc(sdate(T.start))} 미국 종가에 매수한 것으로 시작 · ${esc(sdate(T.asof))}까지 · 매일 아침 갱신</p>
      ${trackSvg(T)}
      ${one ? '<p class="note">아직 첫날이라 점으로만 보인다 — 날이 쌓이면 선으로 이어진다.</p>' : ''}
      <div class="po-scroll"><table class="board num po-tt"><thead><tr><th></th><th>누적</th><th>지금 낙폭</th><th>최대 낙폭</th><th>변동성</th><th>베타</th><th>샤프</th><th>QQQ 대비</th><th>오른 날</th><th>교체</th></tr></thead><tbody>
      ${rows.map(([k, v]) => { const m = v.m || {}; return `<tr><td><b style="color:${PCOL[k] || 'inherit'}">${esc(k)}</b></td><td>${c(m.cum, 2)}</td><td>${c(m.dd)}</td><td>${c(m.mdd)}</td><td>${m.vol20 == null ? '–' : n(m.vol20) + '%'}</td><td>${n(m.beta, 2)}</td><td>${n(m.sharpe, 2)}</td><td>${m.vs_qqq == null ? '–' : c(m.vs_qqq)}</td><td>${m.up_ratio == null ? '–' : n(m.up_ratio, 0) + '%'}</td><td>${(T.bench || {})[k] || m.changes == null ? '–' : m.changes}</td></tr>`; }).join('')}
      </tbody></table></div>
      <p class="note">변동성은 최근 20일 값을 1년 기준으로 환산한 것이고, 베타·샤프는 20일치가 쌓이면 나온다. 매수 뒤에는 그대로 보유하다가, 구성이 바뀌면 다음 미국 종가에 교체하고 분기 첫 거래일에만 5%p 넘게 벗어난 비중을 되돌린다.</p>`;
  }

  /* 변경 기록(12/22 19:58 석스님 "포트 변경을 기록하는 단추를 하나 수익률 옆에 … 언제 뭐가 뭐로 바뀌었는지 확인하게")
     track.json의 changes(서버가 앞뒤 구성을 견줘 적음)와 council.json(매주 협의체가 유지로 정한 것까지)을 한 줄기로. */
  let COUNCIL = null;
  const pn = v => fmt(v, v % 1 ? 1 : 0), dayOf = x => String(x || '').slice(0, 10);
  const mvWord = m => m.a === 0 ? `${m.t} ${pn(m.b)}% 새로 담음` : m.b === 0 ? `${m.t} ${pn(m.a)}% 모두 뺌` : `${m.t} ${pn(m.a)}→${pn(m.b)}%`;
  const recentChanges = T => { const now = Date.now(); return Object.entries((T && T.ports) || {}).flatMap(([k, v]) => arr(v.changes).filter(c => (c.kind === 'change' || c.kind === 'rebalance') && now - Date.parse(c.d) < 14 * 864e5).map(c => ({k, c}))).sort((a, b) => b.c.d.localeCompare(a.c.d)); };
  function moveRows(c) {
    const mx = Math.max(...arr(c.moves).flatMap(m => [m.a, m.b]), 1);
    return `<ul class="po-mv" data-textfit="off">${arr(c.moves).map(m => { const df = m.b - m.a, up = df > 0; return `<li><b>${esc(m.t)}</b><span class="g" aria-hidden="true"><i class="a" style="width:${(m.a / mx * 100).toFixed(1)}%"></i><i class="b" style="width:${(m.b / mx * 100).toFixed(1)}%"></i></span><span class="num v">${m.a ? pn(m.a) + '%' : '없음'} <em>에서</em> <b>${m.b ? pn(m.b) + '%' : '없음'}</b></span><span class="num d">${up ? '+' : '−'}${pn(Math.abs(df))}%p</span></li>`; }).join('')}</ul>`;
  }
  function logHtml(T) {
    if (!T || !T.ports) return '<p class="note">변경 기록을 받는 중입니다.</p>';
    const by = {}, put = (d, h) => (by[d] = by[d] || []).push(h), nm = k => `<b class="po-ln" style="color:${PCOL[k] || 'inherit'}">${esc(k)}</b>`, starts = [];
    Object.entries(T.ports).forEach(([k, v]) => arr(v.changes).forEach((c, i) => {
      if (c.kind === 'change') put(c.d, `<article class="po-lg1"><h4>${nm(k)} 미국 ${esc(sdate(c.d))} 종가에 바꿈</h4>${moveRows(c)}${c.why ? `<p data-g>${esc(c.why)}</p>` : ''}${arr(c.moves).some(m => m.why) ? `<details><summary>종목마다 바꾼 이유</summary>${c.moves.filter(m => m.why).map(m => `<p data-g><b>${esc(m.t)}</b> ${esc(m.why)}</p>`).join('')}</details>` : ''}</article>`);
      else if (c.kind === 'rebalance') put(c.d, `<article class="po-lg1"><h4>${nm(k)} 분기 비중 되돌리기</h4><p data-g>${esc(c.why || '')}</p></article>`);
      else starts.push({k, c, first: i === 0}); }));
    arr((COUNCIL || {}).weeks).forEach(w => { const keep = String(w.line || '').split(' · ').filter(x => / 유지$/.test(x)).map(x => x.replace(/ 유지$/, '')); if (!keep.length) return;
      put(dayOf(w.at), `<article class="po-lg1"><h4>그대로 두기로 함: ${keep.map(nm).join(', ')}</h4><details><summary>그대로 둔 이유</summary>${keep.filter(k => (w.why || {})[k]).map(k => `<p data-g>${nm(k)} ${esc(w.why[k])}</p>`).join('')}</details></article>`); });
    const st = starts.filter(x => x.first), d0 = st.length ? st[0].c.d : '';
    const days = Object.keys(by).sort().reverse().map(d => `<section class="po-day"><h3 class="num">${esc(sdate(d))}</h3><div>${by[d].join('')}</div></section>`).join('');
    const first = st.length ? `<section class="po-day"><h3 class="num">${esc(sdate(d0))}</h3><div><article class="po-lg1"><h4>네 포트를 처음 담음</h4><ul class="po-st">${st.map(({k, c}) => `<li>${nm(k)}<span class="num">${c.w ? Object.entries(c.w).sort((a, b) => b[1] - a[1]).map(([t, v]) => `${esc(t)} ${pn(v)}`).join(', ') : `${esc(c.n)}종목`}</span></li>`).join('')}</ul></article></div></section>` : '';
    return `<p class="note po-tsub">구성은 매주 토요일에 다시 정하고, 바꾼 구성은 다음 미국 종가부터 적용합니다.</p>${days}${first}`;
  }

  /* 매일 아침 다시 보기(12/25 석스님 "왜 이 판정의 시간은 23일이지?") — daily.json(core/wealth/ports_daily.py). 전에는 계좌 판단 파일의 저장 시각을
     포트 판단 시각처럼 보여 줬다. 확인한 시각·기준 종가·마지막으로 바꾼 날을 따로 적고, 봐야 할 종가의 마감이 지났는데 자료가 없으면 여기서 스스로 '못 봄'으로 바꾼다. */
  let DAILY = null;
  const STW = {'유지': '유지', '토요 안건': '유지, 토요일 재논의', '급한 회의': '급한 회의'}, STC = {'유지': 'g', '토요 안건': 'y', '급한 회의': 'r'};
  const mdOf = s => when(String(s).slice(0, 10));
  const missed = D => arr(D && D.next).filter(n => Date.parse(n.due) <= Date.now()).pop();
  const shut = D => { const y = new Date(Date.now() - 15 * 3600e3).toISOString().slice(0, 10); return arr(D && D.closed).filter(d => d > D.sess && d <= y).pop(); };   // 한국 아침 = 미국 전날
  const md2 = x => String(x).slice(5, 10).split('-').map(Number).join('/');
  function atLine(D) {
    if (!D || !D.sess) return '<span class="po-late">오늘 판단 전</span>';
    const m = missed(D), c = shut(D);
    if (m) return `<span class="po-late">${md2(m.sess)} 종가 아직 못 봄</span>`;
    return `${md2(D.at)} ${String(D.at).slice(11, 16)} 확인 · ${md2(D.sess)} 종가${c ? ` · ${md2(c)} 휴장` : ''}`;
  }
  function dayHtml(D) {
    if (!D || !D.sess) return '<p class="note">아침마다 새 미국 종가로 네 포트를 다시 봅니다. 아직 첫 판단이 나오지 않았습니다.</p>';
    const m = missed(D), c = shut(D), lc = D.last_change || {}, ch = k => !lc[k] ? '' : TRACK && lc[k] === TRACK.start ? `${mdOf(lc[k])}에 처음 담은 구성 그대로` : `구성은 ${mdOf(lc[k])}에 마지막으로 바꿈`;
    const line = (h, t) => t ? `<p data-g><b>${h}</b> ${esc(t)}</p>` : '';
    return `<p class="note po-tsub">${m ? `<b class="po-late">미국 ${mdOf(m.sess)} 종가로는 아직 다시 보지 못했습니다.</b> 아래는 그 전 판단입니다. ` : ''}${when(D.at)}에 미국 ${mdOf(D.sess)} 종가로 네 포트를 다시 봤습니다.${D.spy != null && D.qqq != null ? ` 그날 SPY는 ${sg(D.spy)}, QQQ는 ${sg(D.qqq)} 움직였습니다.` : ''}${c ? ` ${mdOf(c)}은 미국 휴장이라 새 종가가 없습니다.` : ''}</p>
      ${D.stance && D.stance.used ? `<p data-g class="po-st"><b>대세 협의체${D.stance.direction ? ` ${esc(D.stance.direction)}` : ''}</b>${D.stance.at ? ` <small>${when(D.stance.at)}에 정함${D.stance.expired ? ', 기한 지남' : ''}</small>` : ''} ${esc(D.stance.used)}</p>` : ''}
      ${arr(D.ports).map(x => `<section class="po-day po-am"><h3><span style="color:${PCOL[x.port] || 'inherit'}">${esc(x.port)}</span></h3><div><article class="po-lg1"><h4><span class="po-tdy ${STC[x.stance] || ''}">${esc(STW[x.stance] || x.stance)}</span> <small>${ch(x.port)}</small></h4>
        ${line('새로 나온 것', x.new)}${line('이렇게 본 이유', x.why)}${arr(x.flips).length ? `<p data-g><b>달라진 근거</b> ${arr(x.flips).map(f => `${esc(f.cell)} ${esc(f.from)}→${esc(f.to)}(${esc(f.now)})`).join(', ')}</p>` : ''}${line('판단이 바뀌는 때', x.watch)}
        ${arr(x.split).map(p => `<details><summary>${esc(p.who)}는 다르게 봤습니다</summary>${line('의견', p.say)}${line('근거', p.why)}${line('채택하지 않은 이유', p.not_taken)}</details>`).join('')}${arr(x.src).length ? `<p class="note">자료: ${arr(x.src).map(esc).join(', ')}</p>` : ''}</article></div></section>`).join('')}
      <p class="note">구성은 이 자리에서 바꾸지 않습니다. 매주 토요일 협의체가 정하고, 급한 일이 생기면 그날 협의체를 엽니다.</p>`;
  }

  function draw(el, d, fresh) {
    const j = d.j, perf = d.perf || {};
    ETF = (d.etf_look && d.etf_look.etfs) || {};
    if (!j) { el.innerHTML = '<div class="empty">아직 모아보기 판단이 없습니다. 판단이 나오면 추천 포트가 여기에 뜹니다.</div>'; return; }
    const P = picksOf(j), M = arr(j.model_ports);
    /* 12/12 16:56 3차 7번: 카드 아래 운용 기록(그래프·표·바뀐 기록)과 3년 비교 줄은 머리 [수익률] 단추의 겹창으로 옮김 — 카드 4장이 한 화면에 */
    const tr = trackHtml(TRACK), trBody = `${recentTable(TRACK, P)}${tr || '<p class="note">운용 기록을 받는 중입니다.</p>'}${P.length ? `<p class="lab po-lab2">과거 성적 비교 <small>포트 넷 · SPY · QQQ${j.benchmarks && j.benchmarks.RSP ? ' · RSP' : ''}</small></p>${btTable('all', P, j.benchmarks)}` : ''}`;   // 12/12 18:49: 옛 '과거 3년 비교' 한 줄 → 카드 [과거 성적 표]와 같은 열의 표
    const openId = (el.querySelector('.po-sheet:not([hidden])') || {}).id || '';
    const rc = recentChanges(TRACK), new1 = rc[0];
    el.innerHTML = `${P.length ? `<div class="po-hrow"><h2 class="sec po-h" data-textfit="off">추천 포트 ${P.length}</h2><button type="button" class="po-rbtn" data-sheet="po-track">수익률 <span>›</span></button><button type="button" class="po-rbtn" data-sheet="po-log">변경 기록 <span>›</span></button>${new1 ? `<button type="button" class="po-new" data-sheet="po-log" data-textfit="off"><b>${esc(sdate(new1.c.d))} ${esc(new1.k)} 바뀜</b> ${new1.c.moves ? esc(new1.c.moves.slice(0, 3).map(mvWord).join(', ')) + (new1.c.moves.length > 3 ? ` 외 ${new1.c.moves.length - 3}` : '') : '비중 되돌리기'}</button>` : ''}<small class="po-at"><button type="button" class="po-atb" data-sheet="po-day">${atLine(DAILY)} <span>›</span></button>${fresh ? '' : ' <span class="po-old">저장된 판, 새 판 받는 중</span>'}</small></div><div class="po-cards">${P.map((p, i) => card(p, i, j, perf)).join('')}</div>` : `<p class="note">이번 판단엔 추천이 없습니다. <button type="button" class="po-rbtn" data-sheet="po-track">수익률 <span>›</span></button></p>`}
      ${sheet('po', 'day', '추천 포트 아침 판단', dayHtml(DAILY))}
      ${sheet('po', 'track', '추천 포트 운용 기록', trBody)}
      ${sheet('po', 'log', '추천 포트 변경 기록', logHtml(TRACK))}
      ${M.length && !arr(j.picks).length ? oldTable(M, perf) : ''}
      `;   // 12/12 18:49 석스님: 맨 아래 '투자 권유가 아니라…' 문구는 뺌
    if (typeof gloss === 'function') gloss(el);
    if (window.TextFit && window.TextFit.run) window.TextFit.run(el);
    const openSheet = sh => { if (!sh) return; el.querySelectorAll('.po-sheet:not([hidden])').forEach(x => { x.hidden = true; }); sh.hidden = false; document.documentElement.classList.add('po-noscroll'); if (window.TextFit && window.TextFit.run) window.TextFit.run(sh); const x = sh.querySelector('.po-x'); if (x) x.focus({preventScroll: true}); btFill(sh); };
    const closeSheet = () => { el.querySelectorAll('.po-sheet:not([hidden])').forEach(x => { x.hidden = true; }); document.documentElement.classList.remove('po-noscroll'); };
    el.querySelectorAll('.po-pb').forEach(b => b.onclick = () => { const o = b.getAttribute('aria-expanded') !== 'true', x = el.querySelector('#' + CSS.escape(b.getAttribute('aria-controls'))); b.setAttribute('aria-expanded', o); if (x) { x.hidden = !o; if (o && window.TextFit && window.TextFit.run) window.TextFit.run(x); } });
    el.querySelectorAll('[data-sheet]').forEach(b => b.onclick = () => openSheet(el.querySelector('#' + CSS.escape(b.dataset.sheet))));
    el.querySelectorAll('.po-sheet').forEach(sh => sh.onclick = ev => { if (ev.target === sh || ev.target.closest('.po-x')) closeSheet(); });
    if (openId) { const sh = el.querySelector('#' + CSS.escape(openId)); if (sh) { sh.hidden = false; document.documentElement.classList.add('po-noscroll'); btFill(sh); } else closeSheet(); }   // 새 판·운용 기록이 늦게 와 다시 그려도 열린 겹창은 그대로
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
  /* 요청 번호(SEQ): 늦게 끝난 loadT100·loadTrack 콜백이 새 판을 옛 판으로 덮지 않게.
     12/12 15:55: 공개 picks.json 먼저 → 없으면 장부 API 예비(쿠키 있는 기기만) → 둘 다 없으면 '준비 중'. 잠금 화면 없음. */
  async function pub() {
    try { const f = await get('../core/wealth/ports/picks.json?t=' + Date.now()); return f && f.j ? {j: f.j, perf: {}, etf_look: f.etf_look || null, got: Date.now()} : null; } catch (e) { return null; }
  }
  async function show(el) {
    const seq = ++SEQ, live = () => seq === SEQ && LAST && el.isConnected;
    try { localStorage.removeItem('seoks-brief-port-v1'); } catch (e) { /* 옛 잠금판 저장 — 못 지워도 그림 */ }
    const c = cacheGet();
    if (c && c.j) { LAST = c; draw(el, c, false); }
    else el.innerHTML = '<div class="empty">추천 포트를 여는 중입니다.</div>';
    loadT100().then(() => { if (live()) draw(el, LAST, LAST !== c); });   // TOP100 링크는 늦게 와도 됨
    loadTrack().then(() => { if (live()) draw(el, LAST, LAST !== c); });   // 운용 기록 그래프(공개 파일)
    let d = await pub();
    if (!d) { const res = await book(); d = res.d || null; }
    if (seq !== SEQ) return;
    if (!d) {
      if (c && c.j) { const o = el.querySelector('.po-old'); if (o) o.textContent = ' · 저장된 판(새 판을 못 받음)'; return; }
      el.innerHTML = '<div class="empty">추천 포트를 준비 중입니다.</div>'; return;
    }
    cachePut(d); LAST = d; draw(el, d, true);
  }
  window.BRIEF_PORT = {show};
})();
