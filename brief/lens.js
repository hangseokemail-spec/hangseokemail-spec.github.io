/* 석스 브리프 Lens 탭 — 리포트를 이어 만든 '세상을 보는 논리' (2026-12-08 석스님 19:01·19:05, 주문 O-hq-리포트10)
   자료: ../core/brief/lens/latest.json (서버 report-lens — core/reports/lens.py가 매일 밤 고침). 판(08:30)과 따로 갱신된다.
   칸: 오늘 한 줄 · 바뀐 것 · 논리(주장·근거 사슬·강도·반대 근거·지켜볼 것) · 갈리는 해석(양쪽 같은 무게) · 싹. 숫자는 리포트에서 확인한 값만. */
(function () {
  const ST = {new: ['새로', 'new'], up: ['강해짐', 'up'], same: ['그대로', 'same'], down: ['약해짐', 'down'], broken: ['깨짐', 'broken']};
  const num = e => e && e.value != null ? `<b class="ln-num">${esc(e.value)}${e.unit ? esc(e.unit) : ''}</b>${e.period ? `<small>(${esc(e.period)}${e.kind === 'estimate' ? ' 전망' : e.kind === 'target' ? ' 목표' : ''})</small>` : ''}` : '';
  const ev = list => (list || []).length ? `<span class="ln-ev">${list.map(e => `<span title="${esc(e.src || '')}${e.p ? ' p.' + esc(e.p) : ''}">${e.what ? esc(e.what) + ' ' : ''}${num(e)} <i>${esc(String(e.src || '').split(' · ')[0])}</i></span>`).join('')}</span>` : '';
  const srcs = list => (list || []).length ? `<details class="ln-src"><summary>근거 리포트 ${list.length}편</summary><ul>${list.map(s => `<li>${esc(s.src)}${s.date ? ` · ${esc(s.date)}` : ''}</li>`).join('')}</ul></details>` : '';
  const bar = v => `<span class="ln-bar" title="강도 ${esc(v)}"><i style="width:${Math.max(4, Math.min(100, +v || 0))}%"></i></span><small class="ln-sv">${esc(v ?? '')}</small>`;

  function thesis(t, i) {
    const s = ST[t.status] || ST.same;
    return `<article class="ln-t ln-${s[1]}">
      <header><span class="ln-no">${i + 1}</span><h3>${esc(t.name || '')}</h3><span class="ln-st">${s[0]}</span>${bar(t.strength)}</header>
      <p class="ln-claim">${esc(t.claim || '')}</p>
      ${t.today ? `<p class="ln-today">오늘 더해진 것 — ${esc(t.today)}</p>` : ''}
      <ol class="ln-chain">${(t.chain || []).map(c => `<li>${esc(c.step || '')}${ev(c.ev)}</li>`).join('')}</ol>
      ${t.counter && t.counter.claim ? `<p class="ln-counter"><b>반대 근거</b> ${esc(t.counter.claim)}${ev(t.counter.ev)}</p>` : ''}
      ${(t.watch || []).length ? `<p class="ln-watch"><b>지켜볼 것</b> ${t.watch.map(w => `${esc(w.what || '')}${w.threshold ? ` — ${esc(w.threshold)}` : ''}${w.by ? ` (${esc(w.by)}까지)` : ''}`).join(' · ')}</p>` : ''}
      ${srcs(t.src)}
    </article>`;
  }
  function conflict(c) {
    const side = (s, k) => `<div class="ln-side ${c.lean === k ? 'lean' : ''}"><b>${k === 'a' ? '한쪽' : '다른 쪽'}${c.lean === k ? ' · 근거가 더 단단함' : ''}</b><p>${esc((s || {}).claim || '')}</p>${ev((s || {}).ev)}${srcs((s || {}).src)}</div>`;
    return `<article class="ln-c"><h3>${esc(c.phenomenon || '')}</h3><div class="ln-sides">${side(c.a, 'a')}${side(c.b, 'b')}</div>
      <p class="ln-decide"><b>판가름</b> ${esc(c.decides || '')}${c.why ? ` <span class="note">— ${esc(c.why)}</span>` : ''}</p></article>`;
  }
  async function show(el) {
    let L = null;
    try { const r = await fetch('../core/brief/lens/latest.json?t=' + Date.now(), {cache: 'no-store'}); if (r.ok) L = await r.json(); } catch (e) {}
    if (!L || !(L.theses || []).length && !(L.conflicts || []).length) {
      el.innerHTML = `<p class="bf-role"><b>Lens — 리포트로 세상을 보는 눈</b>매일 20쪽 넘는 미국 리포트 10편을 카드로 읽고, 여러 리포트가 함께 가리키는 논리와 서로 갈리는 해석을 수치로 엮는다.</p><div class="empty">첫 장부를 만드는 중입니다(매일 밤 갱신).</div>`;
      return;
    }
    const st = L.stats || {};
    el.innerHTML = `<p class="bf-role"><b>Lens — 리포트로 세상을 보는 눈</b>리포트 하나는 점이다. 여러 리포트가 같은 방향을 가리키면 논리가 되고, 같은 현상을 반대로 읽으면 갈림길이 된다. 숫자는 리포트에서 확인한 값, 문장은 우리 말.</p>
      <p class="dateline"><b>${esc(L.date || '')}</b> 밤 갱신 · 최근 14일 카드 ${esc(st.cards_14d ?? '-')}장 · 오늘 새 카드 ${esc(st.new_today ?? 0)}장</p>
      ${L.headline ? `<p class="lede ln-head">${esc(L.headline)}</p>` : ''}
      ${(L.changes || []).length ? `<h2 class="sec">오늘 바뀐 것</h2><ul class="ln-changes">${L.changes.map(c => `<li>${esc(c.line || '')}</li>`).join('')}</ul>` : ''}
      <h2 class="sec">논리 <small>여러 리포트가 함께 가리키는 것 — 강도 순</small></h2>
      ${(L.theses || []).slice().sort((a, b) => (b.strength || 0) - (a.strength || 0)).map(thesis).join('')}
      ${(L.conflicts || []).length ? `<h2 class="sec">갈리는 해석 <small>같은 현상, 다른 결론 — 양쪽 다</small></h2>${L.conflicts.map(conflict).join('')}` : ''}
      ${(L.seeds || []).length ? `<h2 class="sec">싹 <small>아직 한 편만 말하는 것</small></h2><ul class="ln-seeds">${L.seeds.map(s => `<li>${esc(s.claim || '')} <i>${esc(String(s.src || '').split(' · ')[0])}</i></li>`).join('')}</ul>` : ''}
      <p class="note bf-foot">${esc(L.note || '')}</p>`;
  }
  window.BRIEF_LENS = {show};
})();
