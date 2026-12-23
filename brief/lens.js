/* 석스 브리프 Lens 탭 — 리포트를 이어 만든 '세상을 보는 논리' (2026-12-08 석스님 19:01·19:05, 주문 O-hq-리포트10)
   자료: ../core/brief/lens/latest.json (서버 report-lens — core/reports/lens.py가 매일 밤 고침). 판(08:30)과 따로 갱신된다.
   12/9 19:29 석스님 "매일 1~2개만 깊이 있게 인뎁스처럼 브리프에 넣어줘" — 맨 위 '오늘의 인뎁스'(../core/brief/lens/deep.json, lens.py deep_today: 카드의 우리 말·확인된 숫자만).
   칸: 오늘 한 줄 · 논리(주장 크게·근거 사슬·반대 근거) · 갈리는 해석 · 시기별로 확인할 것 · 한 편만 말하는 것 · 참고문헌(접힘, 본문엔 [n]만). 12/8 21:10 석스님: 메시지 전달이 먼저. 숫자는 리포트에서 확인한 값만. */
(function () {
  // 참고문헌: 화면에 처음 나온 순서대로 리포트에 번호를 매긴다 — 본문엔 [1] 숫자만
  let REF = [], RIX = {};
  function cite(list) {
    const ns = [];
    (list || []).forEach(e => {
      const id = e && (e.card || e.id); if (!id) return;
      if (!(id in RIX)) { RIX[id] = REF.length + 1; REF.push({id, src: e.src || '', date: e.date || '', url: e.url || '', p: new Set()}); }
      if (e.p) REF[RIX[id] - 1].p.add(e.p);
      if (!ns.includes(RIX[id])) ns.push(RIX[id]);
    });
    return ns.length ? `<sup class="ln-ref">${ns.sort((a, b) => a - b).map(n => `<a href="#ln-r${n}">[${n}]</a>`).join('')}</sup>` : '';
  }
  function refList() {
    if (!REF.length) return '';
    const li = REF.map((r, i) => {
      const [broker, ...t] = String(r.src).split(' · ');
      const who = broker && broker !== 'None' ? esc(broker) : '증권사 미상';
      const title = esc(t.join(' · '));
      const pg = r.p.size ? ` p.${[...r.p].sort((a, b) => a - b).join(', ')}` : '';
      return `<li id="ln-r${i + 1}">${who}, ${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">「${title}」</a>` : `「${title}」`}, ${esc(r.date)}${pg}</li>`;
    }).join('');
    return `<details class="ln-refs"><summary>참고문헌 ${REF.length}편</summary><ol>${li}</ol></details>`;
  }
  let NAMES = {};
  const tx = v => esc(v || '').replace(/(?<![A-Za-z0-9])([tc]\d{1,2})(?![A-Za-z0-9])(의|와|과|는|은|가|이|를|을)?/g, (m, id, j) => NAMES[id] ? `「${esc(NAMES[id])}」${j || ''}` : m);
  // 반대 근거는 문장마다 한 줄씩
  const sents = v => String(v || '').split(/(?<=[다요음함]\.)\s+/).map(x => x.trim()).filter(Boolean);
  // 지켜볼 것: 모든 논리의 항목을 시기별로 모은다
  const Y0 = new Date().getFullYear();
  function when(by) {
    const m = String(by || '').match(/^(\d{4})-(\d{2})(?:-(\d{2}))?/); if (!m) return {key: '9999', head: '시기 미정', day: ''};
    const y = +m[1], mo = +m[2];
    return {key: m[1] + m[2] + (m[3] || '00'), mkey: m[1] + m[2], head: (y === Y0 ? '' : y + '년 ') + mo + '월', day: m[3] ? `${mo}/${+m[3]}` : ''};
  }
  function timeline(ths) {
    const rows = [];
    ths.forEach((t, i) => (t.watch || []).forEach(w => rows.push({...when(w.by), no: i + 1, w})));
    if (!rows.length) return null;
    rows.sort((a, b) => a.key.localeCompare(b.key) || a.no - b.no);
    const groups = []; rows.forEach(r => { const g = groups[groups.length - 1]; if (g && g.mkey === r.mkey) g.rows.push(r); else groups.push({mkey: r.mkey, head: r.head, rows: [r]}); });
    const r0 = rows[0];
    return {n: rows.length, rows, gist: `<b>${esc(r0.head)}${r0.day ? ' ' + esc(r0.day) : ''}</b> ${tx(r0.w.what)}`, body: `<div data-g class="ln-tl">${groups.map(g => `<section><h4>${esc(g.head)}</h4><ul>${g.rows.map(r =>
      `<li><span class="ln-tno" title="논리 ${r.no}">${r.no}</span><span class="ln-what">${r.day ? `<b class="ln-day">${esc(r.day)}</b> ` : ''}${tx(r.w.what)}</span>${r.w.threshold ? `<span class="ln-thr">${tx(r.w.threshold)}</span>` : ''}</li>`).join('')}</ul></section>`).join('')}</div>`};
  }
  // 12/9 석스님 20번: 오른쪽 위 막대에 이름·숫자·뜻(ⓘ) — 막대 = 근거 강도(0~100, 리포트 수·숫자의 단단함·반대 근거로 매김, lens.py 38행)
  const bar = v => v == null || v === '' ? '' : `<span class="ln-barw"><span class="ln-barn">근거 강도 <b class="num">${esc(v)}</b><button class="term bf-i" type="button" data-k="근거 강도" aria-label="근거 강도 뜻">ⓘ</button></span><span class="ln-bar" title="근거 강도 ${esc(v)}/100"><i style="width:${Math.max(4, Math.min(100, +v || 0))}%"></i></span></span>`;
  const WARN = {down: '약해짐', broken: '깨짐'};
  /* 12/12 14:50 석스님 "렌즈도 한 쪽 — 더 보기로 접어 놓고 더 보고 싶은 사람만" — 칸마다 제목·첫 요지만 보이고 나머지는 '더 보기'(지우지 않음).
     펼치면 그 칸이 한 줄을 다 차지한다(css/lcp.css .lp-f[open]). */
  const fold = (cls, head, body, label) => body ? `<details class="lp-f ${cls}"><summary>${head}<span class="lp-more"><span class="o">더 보기${label ? ` <small>${label}</small>` : ''} ›</span><span class="c">접기 ‹</span></span></summary><div class="lp-b">${body}</div></details>` : `<div class="lp-f ${cls}">${head}</div>`;

  function thesis(t, i) {
    const w = WARN[t.status];
    return `<article data-g class="ln-t${w ? ' ln-' + t.status : ''}">
      <header><span class="ln-no">${i + 1}</span><span class="ln-name">${tx(t.name)}</span>${w ? `<span class="ln-st">${w}</span>` : ''}${bar(t.strength)}</header>
      ${t.about ? `<p class="ln-about" style="font-size:13px;color:var(--mute);margin:6px 0 0">${tx(t.about)}</p>` : ''}
      <p class="ln-claim">${tx(t.claim)}</p>
      <ol class="ln-chain">${(t.chain || []).map(c => `<li>${tx(c.step)}${cite(c.ev)}</li>`).join('')}</ol>
      ${t.counter && t.counter.claim ? `<div class="ln-counter"><b>반대 근거</b><ul>${sents(t.counter.claim).map(x => `<li>${tx(x)}</li>`).join('')}</ul>${cite(t.counter.ev)}</div>` : ''}
    </article>`;
  }
  function conflict(c) {
    const side = (s, k) => `<div class="ln-side ${c.lean === k ? 'lean' : ''}">${c.lean === k ? '<b>우세</b>' : ''}<p>${tx((s || {}).claim)}${cite((s || {}).ev)}</p></div>`;
    return `<article data-g class="ln-c"><h3 data-textfit="off">${tx(c.phenomenon)}</h3><div class="ln-sides">${side(c.a, 'a')}${side(c.b, 'b')}</div>
      ${c.decides ? `<p class="ln-decide"><b>판가름</b>${tx(c.decides)}</p>` : ''}</article>`;
  }
  // 오늘의 인뎁스 — 리포트 한 편을 처음부터 끝까지 따라가는 해설(1~2편)
  const numv = n => `${esc(n.value)}${n.unit ? ' ' + esc(n.unit) : ''}`;
  const numl = ns => (ns || []).length ? `<span class="ln-dnums">${ns.map(n => `${esc(n.what)} <b class="num">${numv(n)}</b>${n.period ? `(${esc(n.period)})` : ''}`).join(' · ')}</span>` : '';
  function deepOne(d) {
    const ref = cite([{card: d.id, src: d.src, date: d.date, url: d.url}]);
    const flow = (d.flow || []).length ? `<ol class="ln-dflow">${d.flow.map(f => `<li><b>${tx(f.head)}</b><p>${tx(f.body)}</p>${numl(f.nums)}</li>`).join('')}</ol>`
      : (d.chain || []).length ? `<ol class="ln-chain">${d.chain.map(x => `<li>${tx(x)}</li>`).join('')}</ol>` : '';
    const ut = (d.us_take || []).length ? `<div class="ln-dsub"><b>미국 주식에 적용하면</b><ul>${d.us_take.map(x => `<li><b>${tx(x.who)}</b> — ${tx(x.so)}${x.watch ? ` <span class="ln-thr">볼 것: ${tx(x.watch)}</span>` : ''}</li>`).join('')}</ul></div>` : '';
    const nums = (d.nums || []).length ? `<details class="ln-dsub"><summary>확인한 숫자 ${d.nums.length}개</summary><ul>${d.nums.map(n => `<li>${esc(n.what)} <b class="num">${numv(n)}</b> ${n.period ? esc(n.period) : ''}${n.p ? ` · p.${esc(n.p)}` : ''}</li>`).join('')}</ul></details>` : '';
    const asm = (d.assumptions || []).length ? `<div class="ln-dsub"><b>깔고 있는 전제</b><ul>${d.assumptions.map(x => `<li>${tx(x)}</li>`).join('')}</ul></div>` : '';
    const head = `<header><span class="ln-name">${esc(String(d.src || '').split(' · ').slice(1).join(' · ') || d.src)}</span><span class="ln-st" style="background:none;color:var(--mute)">${esc(String(d.src || '').split(' · ')[0])} · ${esc(d.pages || '')}쪽 · ${esc(d.reader || '')}</span></header>
      <p class="ln-claim" data-g>${tx(d.thesis)}${ref}</p>`;
    const body = `${d.why_now ? `<p class="ln-about" style="font-size:14px;color:var(--mute);margin:4px 0 10px">왜 지금 — ${tx(d.why_now)}</p>` : ''}
      ${flow}
      ${d.vs_consensus ? `<div class="ln-dsub"><b>시장의 시각과 다른 점</b><p>${tx(d.vs_consensus)}</p></div>` : ''}
      ${asm}${ut}
      ${d.counter ? `<div class="ln-counter"><b>틀리는 경우</b><ul>${sents(d.counter).map(x => `<li>${tx(x)}</li>`).join('')}</ul></div>` : ''}
      ${nums}`;
    return fold('ln-t ln-deep lp-card', head, body.trim() ? `<div data-g>${body}</div>` : '', '논리 흐름·전제·반론');
  }

  // 7판(12/10 석스님 11:35 "적게, 깊게") — 묶음: 관련 리포트 2~4편 또는 상반된 둘을 한 편으로. ../core/brief/lens/bundle.json
  // ① 무엇을 두고 갈리나 ② 쪽마다 전제 → 근거 숫자(그래서 무슨 뜻) → 결론 ③ 같은 숫자를 다르게 읽는 곳 ④ 우리 판단(확신) ⑤ 판가름 날 숫자·날짜 ⑥ 원문
  function bnum(n) {
    const v = `${esc(n.value)}${n.unit ? ' ' + esc(n.unit) : ''}`;
    const src = `${esc(n.src || '')}${n.date ? ', ' + esc(n.date) : ''}${n.p ? ', p.' + esc(n.p) : ''}`;
    return `<div class="bd-num"><span class="bd-what">${tx(n.what)}${n.period ? ` <small>(${esc(n.period)})</small>` : ''}</span><b class="num">${v}</b>
      <span class="bd-src">${n.url ? `<a href="${esc(n.url)}" target="_blank" rel="noopener">${src}</a>` : src}</span></div>`;
  }
  function bside(s) {
    return `<section class="bd-side"><h4>${tx(s.label)}<small>${esc(s.who || '')}</small></h4>
      ${s.premise ? `<p class="bd-premise"><b>전제</b>${tx(s.premise)}</p>` : ''}
      <ol class="bd-steps">${(s.steps || []).map(x => `<li>${x.num ? bnum(x.num) : ''}<p class="bd-so"><b>그래서</b>${tx(x.so)}</p></li>`).join('')}</ol>
      ${s.conclusion ? `<p class="bd-concl"><b>결론</b>${tx(s.conclusion)}</p>` : ''}</section>`;
  }
  function bundleOne(b, i) {
    const v = b.verdict || {};
    const lab = k => String(((b.sides || [])[k] || {}).label || (k ? '둘째' : '첫째')).split(' — ')[0];
    const cross = (b.cross || []).length ? `<h4 class="bd-h">같은 숫자, 다른 해석</h4>${b.cross.map(c => `<div class="bd-cross"><p class="bd-on">${tx(c.on)}</p>
      <div class="bd-two"><div class="bd-rd bd-a"><span class="bd-tag">A</span><b>${esc(lab(0))}</b><p>${tx(c.a)}</p></div><div class="bd-rd bd-b"><span class="bd-tag">B</span><b>${esc(lab(1))}</b><p>${tx(c.b)}</p></div></div>${c.note ? `<div class="bd-note"><b>우리가 보기엔</b><p>${tx(c.note)}</p></div>` : ''}</div>`).join('')}` : '';
    const deeper = (b.deeper || []).length ? `<h4 class="bd-h">더 깊이 보기</h4>${b.deeper.map(d => `<div class="bd-deep"><p class="bd-q">${tx(d.q)}</p><p>${tx(d.body)}</p></div>`).join('')}` : '';
    const dec = (b.decides || []).length ? `<h4 class="bd-h">결론을 가를 숫자와 날짜</h4><ul class="bd-dec">${b.decides.map(d => `<li><span class="bd-when">${esc(d.when || '')}</span><b>${tx(d.what)}</b>
      <span class="bd-ab">${d.a ? `<i>${tx(d.a)}</i>` : ''}${d.b ? `<i>${tx(d.b)}</i>` : ''}</span></li>`).join('')}</ul>` : '';
    const rep = (b.reports || []).length ? `<details class="bd-rep"><summary>원문 열기 · 리포트 ${b.reports.length}편</summary><ol>${b.reports.map(r =>
      `<li>${esc(r.broker)}, ${r.url ? `<a href="${esc(r.url)}" target="_blank" rel="noopener">「${esc(r.title)}」</a>` : `「${esc(r.title)}」`}, ${esc(r.date)}${r.pages ? ' · ' + esc(r.pages) : ''}${r.file ? `<br><small>선정 리포트 폴더: ${esc(r.file)}</small>` : ''}</li>`).join('')}</ol></details>` : '';
    const head = `<header><span class="ln-no">${i + 1}</span><span class="bd-kind">${esc(b.kind || '')}</span></header>
      <h3 class="bd-title" data-textfit="off">${tx(b.title)}</h3>
      <p class="bd-issue" data-g>${tx(b.issue)}</p>`;
    return fold('bd lp-card', head, `<div data-g>
      <div class="bd-sides">${(b.sides || []).map(bside).join('')}</div>
      ${cross}${deeper}
      ${v.text ? `<div class="bd-verdict"><b>우리 판단</b>${v.confidence != null ? `<span class="bd-conf">확신 <b class="num">${esc(v.confidence)}</b>/100<span class="ln-bar"><i style="width:${Math.max(4, Math.min(100, +v.confidence || 0))}%"></i></span></span>` : ''}<p>${tx(v.text)}</p></div>` : ''}
      ${dec}${rep}</div>`, '양쪽 논리·판단·원문');
  }
  // 12/12 12:31 석스님 "묶을 수 있음 묶고 안되면 그냥 산업 리포트 좋은것들 보여주면 되" — bundle.json mode 'industry'(lens.py write_alt)
  function industryOne(b, i) {
    // 12/12 13:01 석스님 "내용 구성 디자인이 별로" — 리포트 한 편 = 머리(제목·출처) → 핵심 주장 → 왜 지금 → 논리 흐름 → 숫자 격자 → 미국 주식으로 → 걸리는 것·틀리려면
    const str = x => typeof x === 'string' ? x : (x && (x.text || x.so || x.what || x.body)) || '';
    const meta = [b.broker, b.date, b.pages ? b.pages + '쪽' : ''].filter(Boolean).map(esc).join(' · ');
    const nums = (b.nums || []).filter(n => n && n.value != null && n.value !== '').slice(0, 6);
    const grid = nums.length ? `<h4 class="rp-h">숫자로 보면</h4><div class="rp-grid">${nums.map(n => `<div class="rp-n"><b class="num">${esc(n.value)}<small>${n.unit ? ' ' + esc(n.unit) : ''}</small></b><span>${tx(n.what)}</span><i>${[n.period, n.p ? 'p.' + n.p : ''].filter(Boolean).map(esc).join(' · ')}</i></div>`).join('')}</div>` : '';
    const flow = (b.flow || []).filter(f => f && (f.head || f.body)).slice(0, 5);
    const fl = flow.length ? `<h4 class="rp-h">논리 흐름 <small>문장을 누르면 근거</small></h4><ol class="rp-flow">${flow.map(f => f.head && f.body ? `<li><details><summary><b>${tx(f.head)}</b></summary><p>${tx(f.body)}</p></details></li>` : `<li>${f.head ? `<b>${tx(f.head)}</b>` : ''}${f.body ? `<p>${tx(f.body)}</p>` : ''}</li>`).join('')}</ol>` : '';   // 줄기 문장만 먼저, 누르면 근거 문단
    const us = (b.us_take || []).map(x => typeof x === 'string' ? {so: x} : x).filter(x => x && (x.so || x.text || x.what)).slice(0, 3);
    const ust = us.length ? `<h4 class="rp-h">미국 주식에 적용하면</h4><ul class="rp-us">${us.map(x => `<li>${x.who ? `<b>${tx(x.who)}</b>` : ''}<p>${tx(x.so || x.text || x.what)}</p></li>`).join('')}</ul>` : '';
    const rk = (b.risks || []).map(str).filter(Boolean).slice(0, 3);
    const ctr = str(b.counter);
    const warn = rk.length || ctr ? `<div class="rp-warn">${rk.length ? `<h4 class="rp-h">우려되는 점</h4><ul>${rk.map(x => `<li>${tx(x)}</li>`).join('')}</ul>` : ''}${ctr ? `<p class="rp-ctr"><b>이 논리가 틀리는 경우</b>${tx(ctr)}</p>` : ''}</div>` : '';
    /* 12/12 15:54 석스님 2차 9번: 닫힌 카드는 더 짧게 — 핵심 주장은 thesis의 마지막 마디(결론)를 그대로 고른다(새 글 짓지 않음).
       펼치면 thesis 전문(그대로). 닫힌 카드엔 원문 숫자 앞 3개를 크게 — 펼치면 아래 '숫자로 보면'에 같은 숫자가 있으므로 숨긴다(같은 숫자 두 번 금지). */
    const th = String(b.thesis || '').trim(), cl = th.split(/,\s+/), last = cl.length > 1 ? cl[cl.length - 1].trim() : '';
    const short = last.length >= 30 && last.length <= 110 ? last : '';
    const st = b.stance && typeof b.stance === 'object' ? b.stance : null;
    const key = nums.slice(0, 3);
    const head = `<header><span class="ln-no">${i + 1}</span>${st && (st.view || st.on) ? `<span class="bd-kind rp-st"${st.on && String(st.on).length > 40 ? ` title="${esc(st.on)}"` : ''}>${esc([st.view, st.on && String(st.on).length <= 40 ? st.on : ''].filter(Boolean).join(' · '))}</span>` : `<span class="bd-kind">${esc(b.kind || '산업 리포트')}</span>`}</header>
      <h3 class="bd-title" data-textfit="off">${esc(b.title || '')}</h3>
      <p class="rp-meta">${meta}${b.url ? ` · <a href="${esc(b.url)}" target="_blank" rel="noopener">원문</a>` : ''}</p>
      ${short ? `<p class="rp-short" data-g>${tx(short)}</p>` : ''}${th ? `<p class="rp-lead${short ? ' rp-full' : ''}" data-g>${tx(th)}</p>` : ''}
      ${key.length ? `<div class="rp-key" data-textfit="off">${key.map(n => `<div class="rp-n"><b class="num">${esc(n.value)}<small>${n.unit ? ' ' + esc(n.unit) : ''}</small></b><span>${tx(n.what)}</span>${n.period ? `<i>${esc(n.period)}</i>` : ''}</div>`).join('')}</div>` : ''}`;
    const body = `${b.why_now ? `<p class="rp-why"><b>왜 지금</b>${tx(b.why_now)}</p>` : ''}${fl}${grid}${ust}${warn}`;
    return fold('bd rp lp-card', head, body ? `<div data-g>${body}</div>` : '', '왜 지금·논리 흐름·숫자·미국 주식');
  }
  // 12/12 12:45 석스님 "렌즈에서 지난호를 클릭하면 렌즈 지난호가 나와야" — date가 있으면 그 판의 Lens(lens/<날짜>.json 논리 + lens/day/<날짜>.json 리포트 칸)
  const J = async u => { try { const r = await fetch(u + '?t=' + Date.now(), {cache: 'no-store'}); return r.ok ? await r.json() : null; } catch (e) { return null; } };
  async function show(el, date) {
    let L = null, DP = null, BD = null;
    if (date) {
      const day = await J('../core/brief/lens/day/' + date + '.json');
      L = await J('../core/brief/lens/' + date + '.json');
      DP = day && day.deep; BD = day && day.bundle;
    } else {
      L = await J('../core/brief/lens/latest.json');
      DP = await J('../core/brief/lens/deep.json');
      BD = await J('../core/brief/lens/bundle.json');
    }
    const hasBd = BD && (BD.items || []).length;
    const tp0 = Object.fromEntries(new Intl.DateTimeFormat('en-US', {timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit'}).formatToParts(new Date()).map(x => [x.type, x.value])), today0 = date || `${tp0.year}-${tp0.month}-${tp0.day}`;
    const bdToday = hasBd && BD.date === today0, bdInd = hasBd && ['industry', 'reports'].includes(BD.mode);
    // 7판: 오늘 묶음(진짜 묶음)이 있으면 '오늘의 인뎁스'는 묶음으로 갈음. 12/12 석스님: 묶음이 오늘 것이 아니면(12/10 묶음이 12/12까지 남아 인뎁스를 가렸음) 가리지 않는다
    if (bdToday && !bdInd) DP = null;
    if (DP && DP.date && DP.date !== today0) DP = null;   // 12/12 석스님 '4·5호가 같다' — 지난 날 인뎁스를 오늘 것처럼 다시 보이지 않음
    const hasDeep = DP && (DP.items || []).length;
    if ((!L || !(L.theses || []).length && !(L.conflicts || []).length) && !hasDeep && !hasBd) {
      el.innerHTML = `<div class="empty">아직 오늘 내용이 없습니다(매일 밤 갱신).</div>`;
      return;
    }
    L = L || {theses: [], conflicts: [], seeds: []};
    REF = []; RIX = {};
    NAMES = {}; [...(L.theses || []), ...(L.conflicts || [])].forEach(x => { if (x.id) NAMES[x.id] = x.name || x.phenomenon || ''; });
    // 낯선 말 풀이: 그날 리포트에서 나온 말(terms)을 공용 풀이에 더한다 — 누르면 설명
    if (typeof GLOSS === 'object' && L.terms) { Object.entries(L.terms).forEach(([k, v]) => { if (k && v && !(k in GLOSS)) { GLOSS[k] = v; GKEYS.push(k); } }); GKEYS.sort((a, b) => b.length - a.length); }
    // 12/9 석스님 18번: 오늘 판과 겹치지 않는 논리 3개만 — show(core/brief/tools/lens_pick.py, 판 공개 뒤)가 있으면 그 셋, 없으면 강도 상위 3개
    const all = (L.theses || []).slice().sort((a, b) => (b.strength || 0) - (a.strength || 0));
    const picked = Array.isArray(L.show) ? L.show.map(id => all.find(t => t.id === id)).filter(Boolean) : null;
    // show가 []면 오늘은 겹치지 않는 논리가 없음(일부러 0개) · id가 하나도 안 맞을 때만 강도 상위 3개로
    const sorted = picked && (picked.length || !L.show.length) ? picked : all.slice(0, 2);
    const th = sorted.map(thesis).join('');
    const cf = (L.conflicts || []).map(conflict).join('');
    const sd = (L.seeds || []).map(x => `<li>${tx(x.claim)}${cite([{card: x.card, src: x.src, date: x.date, url: x.url}])}</li>`).join('');
    // 12/9 석스님 17번: '밤 갱신' 대신 실제 갱신 시각(한국)
    const us = String(L.updated || ''), ut = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(us) ? new Date(/(Z|[+-]\d{2}:?\d{2})$/.test(us) ? us : us + '+09:00') : null;   // 오프셋 없으면 한국 시각으로 봄
    const kp = ut && !isNaN(ut) ? Object.fromEntries(new Intl.DateTimeFormat('ko-KR', {timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'}).formatToParts(ut).map(x => [x.type, x.value])) : null;
    const upd = kp ? `${kp.month}월 ${kp.day}일(${kp.weekday}) ${kp.hour}:${kp.minute} 갱신(한국 시각)` : `${esc(L.date || '')} 갱신`;
    const md = x => String(x || '').slice(5).replace('-', '/').replace(/^0/, '').replace('/0', '/');
    const cap = x => `<p class="lp-cap">${x}</p>`;
    // 맨 위 '오늘의 …' — 카드마다 제목·출처·핵심 주장만, 나머지는 카드마다 '더 보기'(펼치면 한 줄을 다 씀)
    // 12/12 15:54 석스님 2차 9번: 머리말은 제목과 날짜만 — 설명 문장(capTxt)은 싣지 않는다
    const sec = (title, sub, capTxt, cards, extra) => `<section class="lp-top"><div class="lp-h"><h2 class="sec">${title}${sub ? ` <small>${sub}</small>` : ''}</h2></div><div class="lp-cards" data-n="${cards.length}">${cards.join('')}</div>${extra || ''}</section>`;
    const dp = hasDeep ? sec('오늘의 인뎁스', DP.date ? `${esc(md(DP.date))} 고른 리포트` : '', '하루 한두 편만 골라 끝까지 읽고, 리포트의 논리를 처음부터 따라갑니다. 숫자는 원문과 대조한 값만.', DP.items.map(deepOne)) : '';
    // 12/10 석스님 '렌즈가 어제 판 그대로' — 새 리포트가 없던 날은 서버가 어제 논리를 오늘 날짜로 넘기며 carried_from을 적는다. 날짜가 묵었으면 그대로 알린다.
    const today = today0;   // 지난 호면 그 판 날짜가 기준
    const stale = L.date && L.date < today, carried = L.carried_from && L.carried_from !== L.date;
    const ntc = stale ? `아직 오늘 Lens가 없어 ${md(L.date)} 장부를 보여 줍니다.`
      : carried ? `새 리포트가 없어 ${md(L.carried_from)} 장부의 논리를 그대로 싣고, 오늘 판과 겹치지 않는 것만 골랐습니다.` : '';
    const bdOld = hasBd && BD.date && BD.date < today;
    const folder = BD && BD.folder ? `<p class="note lp-cap" style="font-size:12.5px">전문은 ${esc(BD.folder)}에.</p>` : '';
    const bd = hasBd && bdInd && !bdOld ? sec(BD.mode === 'reports' ? '오늘의 리포트' : '오늘의 산업 리포트', esc(md(BD.date)),
        BD.mode === 'reports' ? '이 판에서 처음 소개하는 리포트 — 한 번 소개한 리포트는 다시 싣지 않습니다. 숫자는 리포트 원문에서 확인한 값만.' : '오늘은 같은 주제로 묶을 리포트가 없어, 최근 두 달 산업 리포트 중 깊이 있는 것을 골랐습니다(한 번 소개한 리포트는 다시 싣지 않음). 숫자는 리포트 원문에서 확인한 값만.',
        BD.items.map(industryOne))
      : hasBd && !bdOld ? sec('오늘의 묶음', BD.date ? esc(md(BD.date)) : '', '하루 한두 묶음만 — 같은 주제를 다룬 리포트, 또는 반대 결론을 낸 리포트를 나란히 놓고 논리와 근거를 끝까지 따라갑니다. 숫자는 리포트 원문에서 확인한 값만.', BD.items.map(bundleOne), folder) : '';
    // 아래 칸들 — 제목 + 첫 요지 한 줄만, '더 보기'를 누르면 그 칸 전부(펼친 칸만 한 줄을 다 씀)
    const tl = timeline(sorted);
    const T0 = sorted[0], C0 = (L.conflicts || [])[0], S0 = (L.seeds || [])[0];
    const tile = (cls, title, n, gist, body) => body ? fold('lp-tile ' + cls, `<h3 class="lp-th">${title}${n ? ` <small class="num">${n}</small>` : ''}</h3>${/^<ul/.test(gist) ? gist : `<p class="lp-gist" data-g>${gist}</p>`}`, body) : '';
    /* 12/12 15:54 석스님 2차 9번 "칸마다 핵심을 몇 줄로 다 적기('논리' 칸이 제목뿐이라 이상함)" — 닫힌 칸에 목록 앞 3~5개의 한 줄 요지(자료 글의 첫 문장 그대로).
       앞 3개는 늘 싣고, 넷째·다섯째는 글이 짧아 칸이 넘치지 않을 때만(합 150자 안). 펼치면 요지는 숨고 전부가 보인다. */
    const one = v => sents(v)[0] || String(v || '');
    const gl = items => { const out = []; let n = 0; for (const it of items) { if (!it || !it.t) continue; const L = it.plain.length; if (out.length >= 5 || (out.length >= 3 && n + L > 150)) break; out.push(it); n += L; } return out.length ? `<ul class="lp-gl" data-g>${out.map(x => `<li>${x.t}</li>`).join('')}</ul>` : ''; };
    const it = (html, plain) => ({t: html, plain: String(plain || '')});
    const thGist = sorted.length > 1 ? gl(sorted.map(t => it(`<b>${tx(t.name)}</b> — ${tx(one(t.claim))}`, t.name + one(t.claim))))
      : T0 ? gl([it(`<b>${tx(T0.name)}</b> — ${tx(one(T0.claim))}`, T0.name + one(T0.claim)), ...(T0.chain || []).map(c => it(tx(one(c.step)), one(c.step)))]) : '';
    const head = L.headline ? `<p data-g class="lede ln-head">${tx(String(L.headline).replace(/^\s*첫 장부다\.\s*/, ''))}</p>` : '';
    const tiles = [
      hasBd && bdOld ? tile('lp-old', '지난 묶음 다시 보기', esc(md(BD.date)), `${esc(String((BD.items[0] || {}).title || ''))}${BD.items.length > 1 ? ` 외 ${BD.items.length - 1}편` : ''}`,
        `<div class="lp-cards" data-n="${BD.items.length}">${BD.items.map(BD.mode === 'industry' || BD.mode === 'reports' ? industryOne : bundleOne).join('')}</div>${folder}`) : '',
      th || head ? tile('lp-th1', '논리', sorted.length ? `${sorted.length}개` : '', thGist || (L.headline ? tx(one(String(L.headline).replace(/^\s*첫 장부다\.\s*/, ''))) : '오늘의 한 줄'), `${head}${th}`) : '',
      cf ? tile('lp-cf', '엇갈리는 해석', `${(L.conflicts || []).length}개`, gl((L.conflicts || []).map(c => it(tx(c.phenomenon), c.phenomenon))) || tx(C0.phenomenon), cf) : '',
      tl ? tile('lp-tl', '시기별로 확인할 것', `${tl.n}건`, gl(tl.rows.map(r => it(`<b>${esc(r.head)}${r.day ? ' ' + esc(r.day) : ''}</b> ${tx(r.w.what)}`, r.head + r.day + r.w.what))) || tl.gist, tl.body) : '',
      sd ? tile('lp-sd', '한 편에만 나온 내용', `${(L.seeds || []).length}개`, gl((L.seeds || []).map(x => it(tx(one(x.claim)), one(x.claim)))) || tx(S0.claim), `<ul data-g class="ln-seeds">${sd}</ul>`) : ''
    ].filter(Boolean);
    el.innerHTML = `<div class="op-head lp-head"><p class="dateline"><b>${upd}</b></p>${bdToday || !ntc ? '' : `<p class="op-cap">${ntc}</p>`}</div>
      <div class="lp-wrap">${bd}${dp}
      ${tiles.length ? `<section class="lp-low"><div class="lp-h"><h2 class="sec">쌓아 온 논리 장부</h2></div><div class="lp-tiles" data-n="${tiles.length}">${tiles.join('')}</div></section>` : ''}
      ${refList()}</div>`;
    // 펼친 칸은 한 줄을 다 쓰므로 자리가 바뀜 — 펼친 칸의 머리로 옮겨 준다
    el.querySelectorAll('details.lp-f').forEach(d => d.addEventListener('toggle', () => { if (d.open) requestAnimationFrame(() => d.scrollIntoView({behavior: 'smooth', block: 'start'})); }));
    if (typeof gloss === 'function') gloss(el);
    // [n]을 누르면 접힌 참고문헌을 펼치고 그 줄로 — 주소(#lens)는 그대로 둔다(탭 이동 방지)
    el.onclick = ev => {
      const a = ev.target.closest('.ln-ref a'); if (!a) return;
      ev.preventDefault();
      const li = el.querySelector(a.getAttribute('href')); if (!li) return;
      li.closest('details').open = true;
      el.querySelectorAll('.ln-refs li.on').forEach(x => x.classList.remove('on')); li.classList.add('on');
      li.scrollIntoView({behavior: 'smooth', block: 'center'});
    };
  }
  window.BRIEF_LENS = {show};
})();
