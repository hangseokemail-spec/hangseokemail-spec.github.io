/* 석스 브리프 Lens 탭 — 리포트를 이어 만든 '세상을 보는 논리' (2026-12-08 석스님 19:01·19:05, 주문 O-hq-리포트10)
   자료: ../core/brief/lens/latest.json (서버 report-lens — core/reports/lens.py가 매일 밤 고침). 판(08:30)과 따로 갱신된다.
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
    if (!rows.length) return '';
    rows.sort((a, b) => a.key.localeCompare(b.key) || a.no - b.no);
    const groups = []; rows.forEach(r => { const g = groups[groups.length - 1]; if (g && g.mkey === r.mkey) g.rows.push(r); else groups.push({mkey: r.mkey, head: r.head, rows: [r]}); });
    return `<h2 class="sec">시기별로 확인할 것</h2><div data-g class="ln-tl">${groups.map(g => `<section><h4>${esc(g.head)}</h4><ul>${g.rows.map(r =>
      `<li><span class="ln-tno" title="논리 ${r.no}">${r.no}</span><span class="ln-what">${r.day ? `<b class="ln-day">${esc(r.day)}</b> ` : ''}${tx(r.w.what)}</span>${r.w.threshold ? `<span class="ln-thr">${tx(r.w.threshold)}</span>` : ''}</li>`).join('')}</ul></section>`).join('')}</div>`;
  }
  // 12/9 석스님 20번: 오른쪽 위 막대에 이름·숫자·뜻(ⓘ) — 막대 = 근거 강도(0~100, 리포트 수·숫자의 단단함·반대 근거로 매김, lens.py 38행)
  const bar = v => v == null || v === '' ? '' : `<span class="ln-barw"><span class="ln-barn">근거 강도 <b class="num">${esc(v)}</b><button class="term bf-i" type="button" data-k="근거 강도" aria-label="근거 강도 뜻">ⓘ</button></span><span class="ln-bar" title="근거 강도 ${esc(v)}/100"><i style="width:${Math.max(4, Math.min(100, +v || 0))}%"></i></span></span>`;
  const WARN = {down: '약해짐', broken: '깨짐'};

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
    return `<article data-g class="ln-c"><h3>${tx(c.phenomenon)}</h3><div class="ln-sides">${side(c.a, 'a')}${side(c.b, 'b')}</div>
      ${c.decides ? `<p class="ln-decide"><b>판가름</b>${tx(c.decides)}</p>` : ''}</article>`;
  }
  async function show(el) {
    let L = null;
    try { const r = await fetch('../core/brief/lens/latest.json?t=' + Date.now(), {cache: 'no-store'}); if (r.ok) L = await r.json(); } catch (e) {}
    if (!L || !(L.theses || []).length && !(L.conflicts || []).length) {
      el.innerHTML = `<div class="empty">아직 오늘 내용이 없습니다(매일 밤 갱신).</div>`;
      return;
    }
    REF = []; RIX = {};
    NAMES = {}; [...(L.theses || []), ...(L.conflicts || [])].forEach(x => { if (x.id) NAMES[x.id] = x.name || x.phenomenon || ''; });
    // 낯선 말 풀이: 그날 리포트에서 나온 말(terms)을 공용 풀이에 더한다 — 누르면 설명
    if (typeof GLOSS === 'object' && L.terms) { Object.entries(L.terms).forEach(([k, v]) => { if (k && v && !(k in GLOSS)) { GLOSS[k] = v; GKEYS.push(k); } }); GKEYS.sort((a, b) => b.length - a.length); }
    // 12/9 석스님 18번: 오늘 판과 겹치지 않는 논리 3개만 — show(core/brief/tools/lens_pick.py, 판 공개 뒤)가 있으면 그 셋, 없으면 강도 상위 3개
    const all = (L.theses || []).slice().sort((a, b) => (b.strength || 0) - (a.strength || 0));
    const picked = Array.isArray(L.show) ? L.show.map(id => all.find(t => t.id === id)).filter(Boolean) : null;
    // show가 []면 오늘은 겹치지 않는 논리가 없음(일부러 0개) · id가 하나도 안 맞을 때만 강도 상위 3개로
    const sorted = picked && (picked.length || !L.show.length) ? picked : all.slice(0, 3);
    const th = sorted.map(thesis).join('');
    const cf = (L.conflicts || []).map(conflict).join('');
    const sd = (L.seeds || []).map(x => `<li>${tx(x.claim)}${cite([{card: x.card, src: x.src, date: x.date, url: x.url}])}</li>`).join('');
    // 12/9 석스님 17번: '밤 갱신' 대신 실제 갱신 시각(한국)
    const us = String(L.updated || ''), ut = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(us) ? new Date(/(Z|[+-]\d{2}:?\d{2})$/.test(us) ? us : us + '+09:00') : null;   // 오프셋 없으면 한국 시각으로 봄
    const kp = ut && !isNaN(ut) ? Object.fromEntries(new Intl.DateTimeFormat('ko-KR', {timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'}).formatToParts(ut).map(x => [x.type, x.value])) : null;
    const upd = kp ? `${kp.month}월 ${kp.day}일(${kp.weekday}) ${kp.hour}:${kp.minute} 갱신(한국 시각)` : `${esc(L.date || '')} 갱신`;
    el.innerHTML = `<p class="dateline"><b>${upd}</b></p>
      ${L.headline ? `<p data-g class="lede ln-head">${tx(String(L.headline).replace(/^\s*첫 장부다\.\s*/, ''))}</p>` : ''}
      <h2 class="sec">논리</h2>${th}
      ${cf ? `<h2 class="sec">갈리는 해석</h2>${cf}` : ''}
      ${timeline(sorted)}
      ${sd ? `<h2 class="sec">한 편만 말하는 것</h2><ul data-g class="ln-seeds">${sd}</ul>` : ''}
      ${refList()}`;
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
