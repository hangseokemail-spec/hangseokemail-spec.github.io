/* 석스 차트 '검증된 보조 신호' 공용 화면 조각 (2026-12-13 석스님 "내 chart 전체에 일괄 … 새로운 거 들어오면 팝업이나 링크로 … 자세하게 이해할 수 있도록")
   한 파일을 Picker(chart/index.html·view.html)와 브리프 Chart 탭(brief/chart.js가 불러옴)이 같이 쓴다 → 어디는 되고 어디는 안 되는 일이 없게.
   읽는 것: chart/data/xsig_registry.json 한 장(규칙 chart/XSIG.md). 화면은 읽어 그리기만 — 숫자를 만들지 않는다.
   - XSIG.tags(xs)   : 종목의 xsig(객체) 또는 index의 xs(배열) → 화면 표시(shown) + 오늘 켜진 신호 꼬리표. display:"off"·hide면 아무것도 안 그림.
   - XSIG.link()     : '검증 현황' 단추 — 누르면 등록부 전체(이번 회차·신호별 상태·까닭·숫자·한계·바뀐 내역) 팝업.
   - XSIG.bind(root) : 단추·꼬리표 누르기 연결. 새로 표시된 신호(shown_at)가 있으면 기기마다 한 번 팝업으로 알림. */
(() => {
  if (window.XSIG) return;
  const SRC = (document.currentScript && document.currentScript.src) || location.href;
  const BASE = SRC.replace(/[^/]*$/, '');
  const SEEN = 'seoks-xsig-seen-v1';
  let REG = null;
  const ready = fetch(BASE + 'data/xsig_registry.json', {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null).then(j => (REG = j));
  const e = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const ST = {shown: '표시 중', shadow: '그림자(기록만)', retired: '내림', rejected: '기각'};
  const sig = id => ((REG || {}).signals || []).find(s => s.id === id);
  const on = () => REG && REG.display === 'on';
  const tn = v => Array.isArray(v) && v[0] != null ? `<b class="${v[0] > 0 ? 'up' : v[0] < 0 ? 'dn' : ''}">${v[0] > 0 ? '+' : ''}${(+v[0]).toFixed(2)}%p</b> <small>t ${v[1] == null ? '–' : (+v[1]).toFixed(1)}</small>` : '–';

  function tags(xs, el) {   // el: 'span' — 줄 전체가 단추인 곳(브리프 목록)에서 단추 안 단추를 피하려고 · 'dot' — 좁은 목록 줄용 작은 ◆(이름은 마우스·누르면)
    const dot = el === 'dot', T = el === 'span' || dot ? 'span' : 'button', extra = T === 'span' ? ' role="button" tabindex="0"' : ' type="button"';
    if (!on() || !xs) return '';
    const ids = Array.isArray(xs) ? xs : Object.keys(xs).filter(k => xs[k] && xs[k].on && xs[k].status === 'shown');
    return ids.map(sig).filter(s => s && s.status === 'shown' && !s.hide)
      .map(s => `<${T}${extra} class="xsig-tag ${s.side === 'warn' ? 'warn' : 'buy'}${dot ? ' dot' : ''}" data-xsig="${e(s.id)}" title="${e(s.name)} — ${e(s.plain || '')} (누르면 설명)" aria-label="${e(s.name)}"><i>◆</i>${dot ? '' : e(s.short || s.name)}</${T}>`).join('');
  }
  // 차트 위 표시(12/13 석스님 "차트 표기도 보기 좋게") — 표시(shown) 신호의 켜진 날. 매수 쪽은 호박색 ◆ 아래, 경고 쪽은 청록 ◆ 위.
  // 기존 매수 콜(분홍 ▲)·매도 콜(파랑 ▼)·패턴(보라 ●)과 색·모양이 겹치지 않게 고름.
  const COLR = {buy: '#e8590c', warn: '#0c8599'};
  function marks(xsig) {
    if (!on() || !xsig || Array.isArray(xsig)) return [];
    return Object.keys(xsig).map(sig).filter(s => s && s.status === 'shown' && !s.hide && xsig[s.id] && xsig[s.id].status === 'shown' && (xsig[s.id].days || []).length)
      .map(s => ({id: s.id, name: s.name, short: s.short || s.name, side: s.side === 'warn' ? 'warn' : 'buy', color: COLR[s.side === 'warn' ? 'warn' : 'buy'], days: xsig[s.id].days}));
  }
  function link(label) {
    return `<button type="button" class="xsig-link" data-xsig="*" title="트레이딩뷰 등에서 찾은 기술적 분석 방법을 우리 자료로 검증한 기록"><i>i</i>${e(label || '검증 현황')}</button>`;
  }
  function one(s) {
    const ev = s.evidence || {};
    const rows = [['60일 · 기존 지표 통제', ev.ex60_ctrl], ['20일 · 기존 지표 통제', ev.ex20_ctrl], ['60일 · 날짜 고정효과·분기 군집', ev.ex60_fe_q],
      ['20일 · 날짜 고정효과·분기 군집', ev.ex20_fe_q], ['60일 · 같은 섹터 대비', ev.ex60_sector], ['60일 · 연속 사건 첫날만', ev.first_day_ex60]].filter(r => r[1]);
    return `<section class="xsig-one" id="xsig-${e(s.id)}"><h4>${e(s.name)} <span class="xsig-st ${e(s.status)}">${e(ST[s.status] || s.status)}</span></h4>
      ${s.plain ? `<p class="xsig-plain">${e(s.plain)}</p>` : ''}
      ${s.what ? `<p><b>무엇인가</b> ${e(s.what)}</p>` : ''}${s.how ? `<p><b>어떻게 읽나</b> ${e(s.how)}</p>` : ''}
      ${rows.length ? `<table class="xsig-tb"><tr><th>검증(앞으로 N거래일 SPY 대비)</th><th>표본 안 2004~16</th><th>표본 밖 2017~</th></tr>${rows.map(r => `<tr><td>${e(r[0])}</td><td>${tn(r[1].is)}</td><td>${tn(r[1].oos)}</td></tr>`).join('')}</table>` : ''}
      ${ev.years_pos != null ? `<p class="xsig-sm">해마다 같은 방향(+)인 해 ${Math.round(ev.years_pos * 100)}%</p>` : ev.years_neg != null ? `<p class="xsig-sm">해마다 같은 방향(−)인 해 ${Math.round(ev.years_neg * 100)}%</p>` : ''}
      ${s.why_status ? `<p><b>지금 상태인 까닭</b> ${e(s.why_status)}</p>` : ''}
      ${s.limits ? `<p class="xsig-sm"><b>한계</b> ${e(s.limits)}</p>` : ''}
      ${s.formula ? `<p class="xsig-sm"><b>계산</b> ${e(s.formula)} (원문 Pine 대신 설명 기준 자체 구현)</p>` : ''}
      ${s.shadow_start ? `<p class="xsig-sm">그림자 시작 ${e(s.shadow_start)} · 다음 판정 ${e(s.review_after || '')}${s.live ? ` · 실시간 사건 ${e(s.live.n)}건, ${tn([s.live.coef, s.live.t])}` : ''}</p>` : ''}
      <p class="xsig-sm">출처 ${s.source && s.source.url ? `<a href="${e(s.source.url)}" target="_blank" rel="noopener">${e(s.source.title)}</a>` : e((s.source || {}).title)} · ${e((s.source || {}).author || '')} · 고른 쪽 ${e((s.source || {}).picked_by || '')}</p></section>`;
  }
  // 변곡점 신호 검증(2026-12-13 석스님 "매수 매도 시점 각각 변곡점 찾는 방법" — 협의 core/council/2026-12-13-turnpts/final.md, 정리 chart/TURNPTS.md).
  // 문구·숫자는 등록부 회차(screen·table_note)와 신호(key·why_status)를 그대로 그린다. 차트 위 표시는 없음(표시 0).
  // 핵심 숫자는 ' · ' 마디마다 한 줄(블록) — 공용 글자 맞춤(core/ui/textfit.js)이 한 줄짜리는 건드리지 않아 숫자 자간이 벌어지지 않는다.
  const TPV = {rejected: '기각', shadow: '그림자', shown: '표시', retired: '내림', prereg: '사전 등록'};
  function turn(x, R) {
    const T = (R.signals || []).filter(s => s.round === x.id && s.status !== 'prereg');
    // 제목은 final.md 원문과 글자 그대로(' · ' 포함) — 뒤쪽(자료 기준일)만 작은 회색 글씨로(2026-12-13 아스트라 검증: 가운데점이 사라졌던 것 고침).
    const sc = (x.screen || {}), tt = String(sc.title || x.title || '').split(' · ');
    const cnt = k => T.filter(s => s.status === k).length, side = k => T.filter(s => s.turn === k);
    const row = s => `<tr class="r"><td class="n"><b>${e(s.name)}</b>${s.scope === '시장' ? '<span class="xsig-mk">시장</span>' : ''}<small>${e(s.why_status)}</small></td>
      <td class="s">${s.turn === 'sell' ? '매도' : '매수'}</td><td class="k">${String(s.key || '').split(' · ').map(k => `<span>${e(k)}</span>`).join('<i> · </i>')}</td><td class="v"><span class="xsig-v ${e(s.status)}">${e(TPV[s.status] || s.status)}</span></td></tr>`;
    const grp = (k, lb) => side(k).length ? `<tr class="g"><td colspan="4">${lb} <span>${side(k).length}</span></td></tr>${side(k).map(row).join('')}` : '';
    return `<section class="xsig-tp" id="xsig-${e(x.id)}"><h4>${e(tt[0])}${tt[1] ? `<small> · ${e(tt.slice(1).join(' · '))}</small>` : ''}</h4>
      <p class="xsig-plain">${e(sc.text || '')}</p>
      <details class="xsig-tpd"><summary>후보 ${T.length}개와 판정<span>표시 ${cnt('shown')} · 그림자 ${cnt('shadow')} · 기각 ${cnt('rejected')}</span></summary>
      ${x.table_note ? `<p class="xsig-sm">${e(x.table_note)}</p>` : ''}
      <table class="xsig-tb xsig-tpt"><thead><tr><th>후보</th><th>쪽</th><th>핵심 숫자</th><th>판정</th></tr></thead><tbody>${grp('buy', '매수 · 바닥')}${grp('sell', '매도 · 꼭지')}</tbody></table></details>
      <p class="xsig-sm">협의 기록 허브 ${e(x.council || '')} · 정리 ${e(x.doc || '')}</p></section>`;
  }
  function popup(focus) {
    if (!REG) return;
    // 첫 회차(트레이딩뷰 지표) 영역은 회차 칸(round)이 없는 신호·종류(kind)가 없는 회차만 — 변곡점 회차(kind:turnpts)는 아래 따로(turn()).
    const R = REG, S = (R.signals || []).filter(s => !s.round), rd = (R.rounds || []).filter(x => !x.kind).slice(-1)[0] || {};
    const by = k => S.filter(s => s.status === k);
    const rej = by('rejected');
    const box = document.createElement('div');
    box.className = 'xsig-pop';
    box.innerHTML = `<div class="xsig-card" role="dialog" aria-label="기술적 분석 검증 현황">
      <div class="xsig-hd"><button type="button" class="xsig-x" aria-label="닫기">×</button><h3>기술적 분석 검증 현황<small>${e(R.updated || '')} 갱신 · 지금까지 검정 ${e(R.N_tests)}건 · 매달 새 방법을 찾아 같은 기준으로 다시 봅니다</small></h3></div>
      <div class="xsig-sum"><div><b>${e(rd.candidates)}</b><span>${e(rd.month || '')} 후보</span></div><div><b style="color:#d9480f">${e(by('shown').length)}</b><span>차트 표시 중</span></div><div><b>${e(by('shadow').length)}</b><span>그림자(기록만)</span></div><div><b style="color:#adb5bd">${e(rej.length)}</b><span>기각(신호 단위)</span></div></div>
      <p class="xsig-plain">새 지표는 우리 자료(미국 대형주 약 520종목, 2004년~)로 백테스트하고, 기존 지표로 설명되지 않는 <b>추가</b> 효과가 표본 밖에서도 남을 때만 올립니다. 기준을 넘으면 먼저 '그림자'로 6개월 이상 실제 성적을 쌓고, 그다음 자동으로 차트에 <span class="xsig-tag buy" style="cursor:default"><i>◆</i>꼬리표</span>와 표시가 붙습니다. 성적이 나빠지면 자동으로 내립니다. 판정·TOP10 순서는 이 길로 바꾸지 않습니다.</p>
      <p class="xsig-sm">이번 회차 후보: ${e(rd.by || '')}</p>
      ${R.display !== 'on' ? '<p class="xsig-off">지금 꼬리표 표시는 꺼져 있습니다(등록부 display).</p>' : ''}
      ${[...by('shown'), ...by('shadow'), ...by('retired')].map(one).join('') || ''}
      ${rej.length ? `<details class="xsig-rej"><summary>기각한 ${rej.length}개와 까닭</summary><ul>${rej.map(s => `<li><b>${e(s.name)}</b> (${e((s.source || {}).picked_by || '')}) — ${e(s.why_status)}${s.source && s.source.url ? ` <a href="${e(s.source.url)}" target="_blank" rel="noopener">원문</a>` : ''}</li>`).join('')}</ul></details>` : ''}
      ${(R.rounds || []).filter(x => x.kind === 'turnpts').map(x => turn(x, R)).join('')}
      ${(R.changes || []).length ? `<details class="xsig-rej"><summary>바뀐 내역</summary><ul>${R.changes.slice().reverse().map(c => `<li>${e(c.date)} — ${e(c.what)}</li>`).join('')}</ul></details>` : ''}
      <p class="xsig-sm">협의 기록·규칙: 허브 core/council/2026-12-13-chart-ta/ · chart/XSIG.md. 통계적 경향이며 투자 권유가 아닙니다.</p></div>`;
    document.body.appendChild(box);
    const close = () => box.remove();
    box.addEventListener('click', ev => { if (ev.target === box || ev.target.closest('.xsig-x')) close(); });
    document.addEventListener('keydown', function k(ev) { if (ev.key === 'Escape') { close(); document.removeEventListener('keydown', k); } });
    if (focus && focus !== '*') { const t = box.querySelector('#xsig-' + CSS.escape(focus)); if (t) t.scrollIntoView({block: 'start'}); }
  }
  function bind(root) {
    (root || document).querySelectorAll('[data-xsig]:not([data-xb])').forEach(b => { b.dataset.xb = 1; b.addEventListener('click', ev => { ev.preventDefault(); ev.stopPropagation(); ready.then(() => popup(b.dataset.xsig)); }); });
    ready.then(() => {   // 새로 표시된 신호 알림 — 기기마다 한 번
      if (!on()) return;
      const fresh = (REG.signals || []).filter(s => s.status === 'shown' && s.shown_at && !s.hide).map(s => s.id + '@' + s.shown_at);
      let seen = []; try { seen = JSON.parse(localStorage.getItem(SEEN) || '[]'); } catch (x) {}
      const nu = fresh.filter(k => !seen.includes(k));
      if (nu.length && !document.querySelector('.xsig-pop')) { popup(nu[0].split('@')[0]); try { localStorage.setItem(SEEN, JSON.stringify(seen.concat(nu))); } catch (x) {} }
    });
  }
  const css = `.xsig-tag{font:inherit;font-size:12px;line-height:18px;font-weight:600;border:1px solid;border-radius:999px;padding:1px 9px 1px 7px;margin:0 2px;cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:4px;vertical-align:middle}
.xsig-tag i{font-style:normal;font-size:9px}
.xsig-tag.dot{padding:0;width:18px;height:18px;justify-content:center;margin:0 0 0 2px;flex:none}
.xsig-tag.buy{color:#d9480f;border-color:#ffc078;background:#fff4e6}.xsig-tag.warn{color:#0b7285;border-color:#99e9f2;background:#e3fafc}
.xsig-link{font:inherit;font-size:12px;line-height:18px;border:1px solid #dee2e6;border-radius:999px;padding:1px 10px 1px 4px;background:transparent;color:#495057;cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:5px;vertical-align:middle}
.xsig-link:hover{border-color:#868e96;color:#212529}
.xsig-link i{font-style:italic;font-family:Georgia,serif;font-weight:700;font-size:11px;width:15px;height:15px;border-radius:50%;background:#e9ecef;display:inline-flex;align-items:center;justify-content:center}
.xsig-lg{cursor:pointer}
.xsig-pop{position:fixed;inset:0;background:rgba(15,20,25,.5);z-index:9999;display:flex;align-items:center;justify-content:center;padding:16px;animation:xsf .15s}
@keyframes xsf{from{opacity:0}to{opacity:1}}
.xsig-card{background:#fff;color:#212529;max-width:720px;width:100%;max-height:86vh;overflow:auto;border-radius:16px;padding:0 24px 20px;position:relative;line-height:1.65;font-size:14.5px;box-shadow:0 20px 60px rgba(0,0,0,.25)}
.xsig-hd{position:sticky;top:0;background:inherit;padding:18px 0 10px;border-bottom:1px solid #f1f3f5;z-index:1}
.xsig-card h3{margin:0;font-size:18px;padding-right:32px}.xsig-card h3 small{display:block;font-weight:400;color:#868e96;font-size:12.5px;margin-top:2px}
.xsig-card h4{margin:18px 0 6px;font-size:16px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.xsig-x{position:absolute;top:12px;right:0;border:0;background:#f1f3f5;width:32px;height:32px;border-radius:50%;font-size:20px;line-height:1;cursor:pointer;color:#495057}
.xsig-st{font-size:12px;font-weight:600;border-radius:6px;padding:1px 8px;background:#f1f3f5;color:#495057}.xsig-st.shown{background:#fff4e6;color:#d9480f}.xsig-st.shadow{background:#f1f3f5;color:#495057}.xsig-st.retired{background:#f8f9fa;color:#adb5bd}
.xsig-sum{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:12px 0}
.xsig-sum div{background:#f8f9fa;border-radius:10px;padding:8px 10px;text-align:center}.xsig-sum b{display:block;font-size:20px;line-height:1.2}.xsig-sum span{font-size:12px;color:#868e96}
.xsig-plain{color:#343a40}.xsig-sm{font-size:12.5px;color:#868e96}.xsig-off{color:#e8590c}
.xsig-tb{border-collapse:collapse;font-size:13px;margin:8px 0;width:100%;font-variant-numeric:tabular-nums}
.xsig-tb th{font-weight:600;color:#868e96;font-size:12px;text-align:right;padding:4px 8px;border-bottom:1px solid #dee2e6}.xsig-tb th:first-child{text-align:left}
.xsig-tb td{border-bottom:1px solid #f1f3f5;padding:5px 8px;text-align:right;white-space:nowrap}.xsig-tb td:first-child{text-align:left;white-space:normal;color:#495057}
.xsig-tb .up{color:#e03131}.xsig-tb .dn{color:#1c7ed6}.xsig-tb small{color:#adb5bd;margin-left:4px}
.xsig-one{border-top:1px solid #e9ecef;margin-top:14px}.xsig-one p{margin:6px 0}
.xsig-rej{margin-top:14px;font-size:13.5px;background:#f8f9fa;border-radius:10px;padding:8px 12px}.xsig-rej summary{cursor:pointer;font-weight:600}.xsig-rej li{margin:4px 0}
.xsig-card a{color:#1971c2}
.xsig-tp{border-top:1px solid #e9ecef;margin-top:18px;padding-top:2px}.xsig-tp p{margin:6px 0}
.xsig-tp h4{margin:16px 0 6px;font-size:16px}.xsig-tp h4 small{font-size:12.5px;font-weight:400;color:#868e96}
.xsig-tpd{margin-top:10px;border:1px solid #e9ecef;border-radius:10px;padding:0 12px}
.xsig-tpd summary{cursor:pointer;font-weight:600;font-size:13.5px;padding:9px 0;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.xsig-tpd summary span{font-weight:400;font-size:12.5px;color:#868e96}
.xsig-tpd[open] summary{border-bottom:1px solid #f1f3f5}
.xsig-tpt{table-layout:auto;margin:6px 0 10px}
.xsig-tpt th{text-align:left!important}.xsig-tpt td{text-align:left!important;vertical-align:top;padding:7px 8px}
.xsig-tpt td.k span{display:block;white-space:nowrap}.xsig-tpt td.k i{display:none}
.xsig-tpt td.n b{font-weight:600;color:#343a40}.xsig-tpt td.n small{display:block;color:#868e96;font-size:12px;margin:2px 0 0;line-height:1.5}
.xsig-tpt td.s{color:#495057;font-size:12.5px;white-space:nowrap}.xsig-tpt td.k{white-space:normal;color:#495057;font-size:12.5px;width:30%;line-height:1.55}
.xsig-tpt tr.g td{background:#f8f9fa;color:#495057;font-weight:600;font-size:12.5px;padding:5px 8px;border-bottom:1px solid #e9ecef}.xsig-tpt tr.g span{color:#adb5bd;font-weight:400;margin-left:2px}
.xsig-mk{display:inline-block;font-size:11px;line-height:16px;border:1px solid #ced4da;color:#495057;border-radius:4px;padding:0 5px;margin-left:6px;vertical-align:1px}
.xsig-v{display:inline-block;font-size:12px;font-weight:600;border-radius:6px;padding:1px 8px;white-space:nowrap;background:#f1f3f5;color:#868e96}
.xsig-v.shadow{background:#fff;color:#343a40;box-shadow:inset 0 0 0 1px #adb5bd}
@media (max-width:600px){.xsig-pop{padding:0;align-items:flex-end}.xsig-card{max-height:92vh;border-radius:16px 16px 0 0;padding:0 16px 24px;font-size:14px}.xsig-sum{grid-template-columns:repeat(2,1fr)}.xsig-tb{font-size:12px}.xsig-tb td,.xsig-tb th{padding:4px 4px}
.xsig-tpd{padding:0 10px}.xsig-tpt thead{display:none}.xsig-tpt,.xsig-tpt tbody{display:block}
.xsig-tpt tr.r{display:grid;grid-template-columns:1fr auto;grid-template-areas:"n v" "k s";gap:3px 10px;padding:8px 0;border-bottom:1px solid #f1f3f5}
.xsig-tpt tr.r td{border:0;padding:0;min-width:0}.xsig-tpt td.n{grid-area:n}.xsig-tpt td.v{grid-area:v;text-align:right!important}.xsig-tpt td.k{grid-area:k}.xsig-tpt td.s{grid-area:s;text-align:right!important;align-self:start;color:#868e96;font-size:12px;padding-top:1px}.xsig-tpt td.k{font-size:12px;margin-top:2px}
.xsig-tpt tr.g{display:block}.xsig-tpt tr.g td{display:block;margin-top:6px;border-radius:6px}}
@media (prefers-color-scheme:dark){.xsig-card{background:#1e1f22;color:#e9ecef}.xsig-hd{border-color:#2c2e33}.xsig-sum div,.xsig-rej{background:#25262b}.xsig-x{background:#2c2e33;color:#ced4da}.xsig-plain{color:#ced4da}
.xsig-tb th{border-color:#373a40}.xsig-tb td{border-color:#2c2e33}.xsig-tb td:first-child{color:#ced4da}
.xsig-tp{border-color:#2c2e33}.xsig-tpd{border-color:#2c2e33}.xsig-tpd[open] summary{border-color:#2c2e33}.xsig-tpt td.n b{color:#e9ecef}.xsig-tpt td.k,.xsig-tpt td.s{color:#ced4da}
.xsig-tpt tr.g td{background:#25262b;color:#ced4da;border-color:#2c2e33}.xsig-tpt tr.r{border-color:#2c2e33}.xsig-mk{border-color:#495057;color:#ced4da}
.xsig-v{background:#2c2e33;color:#909296}.xsig-v.shadow{background:transparent;color:#e9ecef;box-shadow:inset 0 0 0 1px #5c5f66}.xsig-one{border-color:#2c2e33}.xsig-card a{color:#74c0fc}.xsig-link{color:#ced4da;border-color:#495057}.xsig-link i{background:#373a40}}`;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  window.XSIG = {ready, tags, link, bind, popup, marks, COLR, reg: () => REG};
})();
