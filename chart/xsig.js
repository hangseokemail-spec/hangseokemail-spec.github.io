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
  const ST = {shown: '표시 중', shadow: '그림자(기록만)', retired: '내림', rejected: '기각', inconclusive: '판단 불가'};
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
  const TPV = {rejected: '기각', shadow: '그림자', shown: '표시', retired: '내림', prereg: '사전 등록', inconclusive: '판단 불가'};
  function turn(x, R) {
    const T = (R.signals || []).filter(s => s.round === x.id && s.status !== 'prereg' && s.set !== 'vote');   // 신호 묶음(set:'vote')은 아래 vote()에서 따로
    // 제목은 final.md 원문과 글자 그대로(' · ' 포함) — 뒤쪽(자료 기준일)만 작은 회색 글씨로(2026-12-13 아스트라 검증: 가운데점이 사라졌던 것 고침).
    const sc = (x.screen || {}), tt = String(sc.title || x.title || '').split(' · ');
    const cnt = k => T.filter(s => s.status === k).length, side = k => T.filter(s => s.turn === k);
    const row = s => `<tr class="r"><td class="n"><b>${e(s.name)}</b>${s.scope === '시장' ? '<span class="xsig-mk">시장</span>' : ''}${s.set === 3 ? '<span class="xsig-mk">3차 · 주봉</span>' : ''}<small>${e(s.why_status)}</small></td>
      <td class="s">${s.turn === 'sell' ? '매도' : '매수'}</td><td class="k">${String(s.key || '').split(' · ').map(k => `<span>${e(k)}</span>`).join('<i> · </i>')}</td><td class="v"><span class="xsig-v ${e(s.status)}">${e(TPV[s.status] || s.status)}</span></td></tr>`;
    const grp = (k, lb) => side(k).length ? `<tr class="g"><td colspan="4">${lb} <span>${side(k).length}</span></td></tr>${side(k).map(row).join('')}` : '';
    return `<section class="xsig-tp" id="xsig-${e(x.id)}"><h4>${e(tt[0])}${tt[1] ? `<small> · ${e(tt.slice(1).join(' · '))}</small>` : ''}</h4>
      <p class="xsig-plain">${e(sc.text || '')}</p>
      ${(x.addenda || []).map(z => `<p class="xsig-plain xsig-add"><b>${e(z.title)}</b> ${e(z.text)}</p>`).join('')}
      <details class="xsig-tpd"><summary>후보 ${T.length}개와 판정<span>표시 ${cnt('shown')} · 그림자 ${cnt('shadow')} · 기각 ${cnt('rejected')}</span></summary>
      ${x.table_note ? `<p class="xsig-sm">${e(x.table_note)}</p>` : ''}
      <table class="xsig-tb xsig-tpt"><thead><tr><th>후보</th><th>쪽</th><th>핵심 숫자</th><th>판정</th></tr></thead><tbody>${grp('buy', '매수 · 바닥')}${grp('sell', '매도 · 꼭지')}</tbody></table></details>
      <p class="xsig-sm">협의 기록 허브 ${e(x.council || '')} · 정리 ${e(x.doc || '')}</p></section>`;
  }

  /* ───── 변곡점 '참고(검증 미달)' 표시(2026-12-14 — 합의안 core/council/2026-12-13-turnpts/ref_final.md, 정리 chart/TURNPTS.md 14절) ─────
     xsig(검증된 보조 신호)와 따로 그리는 길: 종목 파일 'ref'·index 줄 'rf'만 읽고, 문구·숫자는 등록부 'ref' 칸에서. 끄기는 등록부 ref_display.
     원칙: 채운 색 = 검증됨, 속 빈 무채색 = 참고(검증 미달). ◇ 분할매수 참고(봉 아래) · □ 매수 보류 참고(봉 위), 1.5px 테두리, 글자는 '참고'만.
     - XSIG.refChip(ref, t)  : 종목 머리 칩('◇ 참고 · 분할매수 D+n/20' / '□ 참고 · 매수 보류 D+n/20' / 둘 다 '◇□ 참고 혼재') — 누르면 팝업
     - XSIG.refDot(rf, t)    : TOP10·목록 줄의 축소 도형
     - XSIG.refMarks(ref)    : 차트 표식 [{kind, day, shape, pos}] · XSIG.refPrim(…) lightweight-charts 그리기 · XSIG.refSvg(…) SVG 도형
     - XSIG.refLegend(ref)   : 범례 '참고(검증 미달)' 한 줄 */
  const RK = {buy_ref: 'b', hold_ref: 'h'}, RKI = {b: 'buy_ref', h: 'hold_ref'};
  const REFS = {};   // 티커 → 종목 파일 ref(팝업 '켜진 날'용) · 목록 줄에서 열면 rf만
  const refOn = () => !!(REG && REG.ref_display === 'on' && REG.ref);
  const refIt = k => ((REG && REG.ref && REG.ref.items) || []).find(x => x.id === k);
  const refLive = k => { const it = refIt(k); if (!it) return null; const j = it.judge && sig(it.judge); return !it.judge || (j && (it.judge_ok || []).includes(j.status)) ? it : null; };   // 정식 판정에서 기각·내림·승격되면 그날 내림(화면에서도)
  const refKinds = ref => !refOn() || !ref ? [] : ['buy_ref', 'hold_ref'].filter(k => ref[k] && refLive(k));
  const rfKinds = rf => !refOn() || !rf ? [] : ['b', 'h'].filter(k => rf[k] != null && refLive(RKI[k])).map(k => RKI[k]);
  const ic = (shape, sz) => { sz = sz || 11; const w = 1.5;
    return shape === 'diamond' ? `<svg class="xref-i" width="${sz}" height="${sz}" viewBox="0 0 12 12" aria-hidden="true"><path d="M6 1.2 10.8 6 6 10.8 1.2 6Z" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linejoin="round"/></svg>`
      : `<svg class="xref-i" width="${sz}" height="${sz}" viewBox="0 0 12 12" aria-hidden="true"><rect x="2" y="2" width="8" height="8" fill="none" stroke="currentColor" stroke-width="${w}"/></svg>`; };
  const SH = {buy_ref: 'diamond', hold_ref: 'square'};
  function refChip(ref, t) {
    const ks = refKinds(ref); if (!ks.length) return '';
    if (t) REFS[t] = ref;
    const lab = ks.length > 1 ? `${ic('diamond')}${ic('square')}<span>참고 혼재</span>`
      : `${ic(SH[ks[0]])}<span>참고 · ${e(refIt(ks[0]).label)} D+${e(ref[ks[0]].d)}/${e(REG.ref.window || 20)}</span>`;
    const tip = ks.map(k => `${refIt(k).title} — ${refIt(k).sub}`).join(' · ');
    return `<button type="button" class="xref-chip" data-xref="${e((t || '') + '|' + ks.join(','))}" data-textfit="off" title="${e(tip)} · 참고(검증 미달) — 누르면 설명" aria-label="${e(tip)} 참고(검증 미달)">${lab}</button>`;
  }
  function refDot(rf, t) {
    const ks = rfKinds(rf); if (!ks.length) return '';
    const tip = ks.map(k => `${refIt(k).title} D+${rf[RK[k]]}/${REG.ref.window || 20}`).join(' · ');
    return `<span class="xref-dot" role="button" tabindex="0" data-xref="${e((t || '') + '|' + ks.join(',') + '|' + ks.map(k => rf[RK[k]]).join(','))}" data-textfit="off" title="${e(tip)} · 참고(검증 미달)" aria-label="${e(tip)} 참고(검증 미달)">${ks.map(k => ic(SH[k], 9)).join('')}</span>`;
  }
  // t(티커)를 주면 팝업에 그 종목의 켜진 날·원인이 나오도록 REFS에 적어 둔다(차트 표식·범례도 — 아스트라 검증 must_fix 5).
  function refMarks(ref, t) {
    const ks = refKinds(ref); if (t && ks.length) REFS[t] = ref;
    return ks.map(k => ({kind: k, day: ref[k].on_day, shape: SH[k], pos: refIt(k).pos === 'above' ? 'above' : 'below', title: refIt(k).title, t: t || ''}));
  }
  function refLegend(ref, t) {
    const M = refMarks(ref, t); if (!M.length) return '';
    return `<span class="xref-lg" role="button" tabindex="0" data-xref="${e((t || '') + '|' + M.map(m => m.kind).join(','))}" title="누르면 설명">${M.map(m => ic(m.shape, 10)).join('')} ${e(REG.ref.legend || '참고(검증 미달)')}</span>`;
  }
  // 페이지 바탕이 어두우면 밝은 회색(#adb5bd), 아니면 진회색(#868e96) — 지금 Picker·브리프는 밝은 바탕뿐이지만 바탕을 보고 고른다.
  function refBg(el) {   // 표식 둘레 테(선·글자가 다른 선과 겹쳐도 읽히게)에 쓰는 바탕색
    let n = el || document.body, bg = '';
    while (n && n.nodeType === 1) { bg = getComputedStyle(n).backgroundColor; if (bg && !/rgba\(0, 0, 0, 0\)|transparent/.test(bg)) break; n = n.parentElement; bg = ''; }
    return bg || 'rgb(255, 255, 255)';
  }
  function refColor(el) {
    const m = refBg(el).match(/\d+(\.\d+)?/g) || [255, 255, 255];
    return (0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]) < 110 ? '#adb5bd' : '#868e96';
  }
  // SVG(브리프 가운데 차트): x·y는 봉 중심·끝(아래 표식은 저가, 위 표식은 고가). 표식 + '참고' 글자.
  function refSvg(m, x, yBar, col, tip, bg) {
    bg = bg || '#fff';
    const s = 5.2, gap = 9, y = m.pos === 'above' ? yBar - gap - s : yBar + gap + s, f = v => v.toFixed(1);
    // 도형 속은 투명(속 빈 도형 원칙 — 어두운 바탕에서도 같게). 누르기 쉬게 투명한 넓은 사각형을 아래에 깐다.
    const shp = m.shape === 'diamond' ? `<path d="M${f(x)} ${f(y - s)}L${f(x + s)} ${f(y)}L${f(x)} ${f(y + s)}L${f(x - s)} ${f(y)}Z" fill="none" stroke="${col}" stroke-width="1.5" stroke-linejoin="round"/>`
      : `<rect x="${f(x - s + 0.6)}" y="${f(y - s + 0.6)}" width="${f(2 * s - 1.2)}" height="${f(2 * s - 1.2)}" fill="none" stroke="${col}" stroke-width="1.5"/>`;
    const halo = shp.replace(/stroke="[^"]*" stroke-width="1.5"/, `stroke="${bg}" stroke-width="4"`);   // 바탕색 테 — 속은 투명 그대로
    const ty = m.pos === 'above' ? y - s - 3 : y + s + 9.5;
    const hy = Math.min(y - s, ty - 9) - 3, hh = Math.max(y + s, ty + 2) + 3 - hy;
    return `<g class="xref-m" data-xref="${e((m.t || '') + '|' + m.kind)}" role="button" tabindex="0" style="cursor:pointer"><rect x="${f(x - 13)}" y="${f(hy)}" width="26" height="${f(hh)}" fill="transparent"/>${halo}${shp}<text x="${f(x)}" y="${f(ty)}" text-anchor="middle" font-size="9.5" font-weight="600" fill="${col}" stroke="${bg}" stroke-width="3" paint-order="stroke" stroke-linejoin="round">참고</text><title>${e(tip || m.title)} · 참고(검증 미달) — 누르면 설명</title></g>`;
  }
  // lightweight-charts 4.x 시리즈 그림(attachPrimitive) — 기존 setMarkers(▲▼●■)와 따로 그려 겹침·순서를 건드리지 않는다.
  // items: [{time, kind, shape, pos, low, high, lift}] — lift: 같은 봉에 기존 표식이 있으면 그만큼 더 띄움(px).
  // 누르기(아스트라 검증 must_fix 5): 그릴 때 도형·글자 자리를 HIT에 적어 두고, prim.hit(x, y)로 그 자리 안의 표식을 돌려준다
  // (chart.subscribeClick의 param.point와 같은 화면 좌표 — 손가락 탭도 click으로 들어옴).
  function refPrim(items, color, bg) {
    bg = bg || '#fff';
    let ch = null, se = null, HIT = [];
    const draw = tg => tg.useMediaCoordinateSpace(({context: c, mediaSize: ms}) => {
      HIT = [];
      if (!ch || !se) return;
      c.save(); c.lineWidth = 1.5; c.strokeStyle = color; c.fillStyle = color; c.lineJoin = 'round';
      c.font = '600 10.5px Pretendard, -apple-system, "Apple SD Gothic Neo", "Malgun Gothic", sans-serif'; c.textAlign = 'center';
      items.forEach(it => {
        const x = ch.timeScale().timeToCoordinate(it.time); if (x == null) return;
        const yb = se.priceToCoordinate(it.pos === 'above' ? it.high : it.low); if (yb == null) return;
        const s = 6, gap = 9 + (it.lift || 0), y = it.pos === 'above' ? yb - gap - s : yb + gap + s;
        c.beginPath();
        if (it.shape === 'diamond') { c.moveTo(x, y - s); c.lineTo(x + s, y); c.lineTo(x, y + s); c.lineTo(x - s, y); c.closePath(); }
        else c.rect(x - s + 0.75, y - s + 0.75, 2 * s - 1.5, 2 * s - 1.5);
        c.save(); c.strokeStyle = bg; c.lineWidth = 4; c.stroke(); c.restore();   // 바탕색 테 — 지나가는 선과 떼어 보이게(속은 투명)
        c.stroke();   // 속은 투명(채우지 않음)
        // 오른쪽 끝(가격선 이름표 자리)에 가까우면 '참고'를 도형 왼쪽에 써 이름표와 덜 겹치게
        const side = ms && x > ms.width - 70, tx = side ? x - s - 4 : x, ty = side ? y + 4 : it.pos === 'above' ? y - s - 4 : y + s + 11;
        c.save(); c.textAlign = side ? 'right' : 'center'; c.strokeStyle = bg; c.lineWidth = 3.5; c.strokeText('참고', tx, ty); c.fillText('참고', tx, ty); c.restore();   // 글자 테(가격선·이동평균과 겹쳐도 읽힘)
        HIT.push({it, x0: side ? x - s - 30 : x - 14, x1: x + 14, y0: Math.min(y - s, ty - 10) - 4, y1: Math.max(y + s, ty + 2) + 4});
      });
      c.restore();
    });
    const view = {zOrder: () => 'top', renderer: () => ({draw})};
    return {attached(p) { ch = p.chart; se = p.series; }, detached() { ch = se = null; HIT = []; }, updateAllViews() {}, paneViews: () => [view],
      hit(x, y, pad) { pad = pad || 0; const h = HIT.find(b => x >= b.x0 - pad && x <= b.x1 + pad && y >= b.y0 - pad && y <= b.y1 + pad); return h ? h.it : null; }};
  }
  const pp = (v, d) => v == null ? '–' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(d)}`;
  const tt = v => `t ${pp(v, 2)}`;
  const n0 = v => v == null ? '–' : Number(v).toLocaleString('ko-KR');
  function cells(c, rare) {   // 숫자 세 칸 — 한 칸 = 이름 · 큰 숫자 · 작은 풀이(각 한 줄 블록, 글자 맞춤 안 함)
    const unsure = Math.abs(c.p1[1]) < 2;
    const a = `<div class="xref-c"><span class="k">비슷한 종목 대비</span><b>${pp(c.p2[0], 1)}%p</b><span class="s">위 장벽 먼저 닿은 비율 차이</span><span class="s">${tt(c.p2[1])}${Math.abs(c.p2[1]) < 2 ? ' · 확실치 않음' : ''}</span></div>`;
    const b = `<div class="xref-c"><span class="k">20일 수익 차이</span><b>${pp(c.p1[0], 2)}%p</b><span class="s">통제 뒤 · SPY 대비</span><span class="s">${tt(c.p1[1])}${unsure ? ' · <em>확실치 않음</em>' : ''}</span></div>`;
    // 근거 폭: 사건이 있었던 분기 수 + 사건 30건 이상인 해 수(30건 미만인 해는 따로 세지 않았으므로 '그 밖 n건'으로만 — 아스트라 검증 must_fix 4)
    const y30 = c.years30 != null ? c.years30 : c.years;
    const w = `<div class="xref-c${rare ? ' rare' : ''}"><span class="k">근거 폭${rare ? ' · 드문 신호' : ''}</span><b>${e(c.qtrs)}개 분기</b><span class="s">30건 이상인 해 ${e(y30)}개${c.n_other ? ` · 그 밖 ${n0(c.n_other)}건` : ''}</span><span class="s">사건 ${n0(c.n)}건 · 2004~2026</span></div>`;
    return `<div class="xref-cells" data-textfit="off">${rare ? w + a + b : a + b + w}</div>`;   // 드문 신호(사건 분기 40개 미만)는 근거 폭을 첫 숫자로(ref_final.md 1절)
  }
  function refSection(k, x, t) {
    const it = refLive(k); if (!it) return '';
    const R = REG.ref, rare = c => (c.qtrs || 0) < (R.rare_qtrs || 40);
    const one = it.causes.length === 1;
    const on = x && x.on_day ? `<p class="xref-on" data-textfit="off"><b>${e(t || '')}</b> ${e(x.on_day)} 켜짐 · D+${e(x.d)}/${e(R.window || 20)}${x.left != null ? ` · ${e(x.left)}거래일 더 표시` : ''}${(x.src || []).length && !one ? `<br><span>그날 원인: ${x.src.map(s => e((it.causes.find(c => c.id === s) || {}).name || s)).join(' · ')}</span>` : ''}</p>`
      : x && x.d != null ? `<p class="xref-on" data-textfit="off"><b>${e(t || '')}</b> D+${e(x.d)}/${e(R.window || 20)} — 켜진 날·원인은 종목 화면에서</p>` : '';
    const later = x && x.hits && !one ? Object.entries(x.hits).filter(([s, d]) => d.some(z => z !== x.on_day)) : [];
    return `<section class="xref-sec">
      <h4>${ic(SH[k], 14)}<span>${e(it.title)} · ${e(it.sub)}</span><i class="xref-b">참고(검증 미달)</i>${one && rare(it.causes[0]) ? '<i class="xref-b">드문 신호</i>' : ''}</h4>
      <p class="xref-line">${e(it.line)}</p>
      ${it.fixed2 ? `<p class="xref-f2">${e(it.fixed2)}</p>` : ''}
      ${one ? cells(it.causes[0], rare(it.causes[0])) + (it.cond ? `<p class="xsig-sm xref-cond">${e(it.cond)}</p>` : '')
        : `<p class="xsig-sm">${e(it.causes_note || '')}</p><ul class="xref-cs" data-textfit="off">${it.causes.map(c => `<li class="${x && (x.src || []).includes(c.id) ? 'on' : ''}"><div class="xref-cn"><b>${e(c.name)}</b>${x && (x.src || []).includes(c.id) ? '<i class="xref-b">이 종목</i>' : ''}</div>${cells(c, rare(c))}</li>`).join('')}</ul>`}
      <p class="xsig-sm">${e(R.cells_note || '')}</p>
      <div class="xref-weak" data-textfit="off"><b>약점</b><ul>${(it.weak || []).map(w => `<li>${e(w)}</li>`).join('')}</ul></div>
      ${it.bundle ? `<details class="xref-bd"><summary>${e(it.bundle.title || '묶음 기술 통계(통제 전)')} <span>표시용 참고 · 판정·검정 수에 안 넣음</span></summary><div class="xref-bt" data-textfit="off">
        <span><em>사건</em>${n0(it.bundle.events.n)}건 · ${e(it.bundle.qtrs)}개 분기</span><span><em>위 장벽 먼저</em>${e(it.bundle.events.up_first)}% <small>평소 ${e(it.bundle.all_days.up_first)}%</small></span>
        <span><em>아래 장벽 먼저</em>${e(it.bundle.events.dn_first)}% <small>평소 ${e(it.bundle.all_days.dn_first)}%</small></span><span><em>20일 SPY 초과(비용 뺀)</em>${pp(it.bundle.events.p1_net, 3)}% <small>평소 ${pp(it.bundle.all_days.p1_net, 3)}%</small></span>
        <span><em>원인 둘 이상 겹친 날</em>${e(it.bundle.multi_cause_share)}%</span></div><p class="xsig-sm">${e(it.bundle.note)} · 통제 전 날것이라 위 원인별 숫자와 견주지 않고, 두 평균의 작은 차이에도 뜻을 두지 않아요.</p></details>` : ''}
      <p class="xref-fx">${e(R.fixed)}</p>
      ${on}${later.length ? `<p class="xsig-sm" data-textfit="off">표시 중 다시 켜진 원인(연장·가산 없음): ${later.map(([s, d]) => `${e((it.causes.find(c => c.id === s) || {}).name || s)} ${d.filter(z => z !== x.on_day).map(e).join('·')}`).join(' / ')}</p>` : ''}
    </section>`;
  }
  // 팝업 닫기 — 어느 길(배경·×·Escape)로 닫아도 Escape 듣기를 함께 뗀다.
  function closer(box) {
    const k = ev => { if (ev.key === 'Escape') close(); };
    const close = () => { box.remove(); document.removeEventListener('keydown', k); };
    box.addEventListener('click', ev => { if (ev.target === box || ev.target.closest('.xsig-x')) close(); });
    document.addEventListener('keydown', k);
  }
  function refPopup(arg) {
    if (!REG || !REG.ref) return;
    const [t, ks0, ds] = String(arg || '').split('|');
    const asked = (ks0 || '').split(',').filter(Boolean), ks = asked.filter(k => refLive(k));
    const gone = asked.length && !ks.length;   // 누른 표시가 지금은 내려간 참고면 다른 설명으로 바꿔 보이지 않음(아스트라 검증)
    const ref = t && REFS[t];
    const dd = (ds || '').split(',');
    const xOf = (k, i) => ref && ref[k] ? ref[k] : dd[i] ? {d: dd[i]} : null;
    const box = document.createElement('div');
    box.className = 'xsig-pop';
    box.innerHTML = `<div class="xsig-card xref-card" role="dialog" aria-label="참고(검증 미달) 표시 설명">
      <div class="xsig-hd"><button type="button" class="xsig-x" aria-label="닫기">×</button><h3>${ks.length ? ks.map(k => ic(SH[k], 15)).join('') : ''} 참고 표시<small>정식 검증을 통과하지 못한 신호 · 속 빈 회색 도형 = 참고(검증 미달) · 채운 색 = 검증됨</small></h3></div>
      ${ks.length > 1 ? '<p class="xref-mix">두 참고가 함께 켜져 있어요 — 어느 쪽도 우선하지 않습니다.</p>' : ''}
      ${gone || !refOn() ? '<p class="xref-mix">이 참고 표시는 지금 내려가 있어요(정식 판정 상태가 바뀌었거나 표시를 껐어요).</p>'
        : (ks.length ? ks : ['buy_ref', 'hold_ref'].filter(refLive)).map((k, i) => refSection(k, ks.length ? xOf(k, asked.indexOf(k)) : null, t)).join('')}
      ${!(gone || !refOn()) && (ks.length ? ks : ['buy_ref', 'hold_ref'].filter(refLive)).includes('hold_ref') && REG.practice && REG.practice.hold_action ? `<p class="xref-act">□ 매수 보류 참고 — ${e(REG.practice.hold_action)}</p>` : ''}
      <p class="xsig-sm">${e(REG.ref.live_note || '')} 기준: ${e(REG.ref.criteria || '')}. 명단 ${e(REG.ref.version || '')} 동결 · 정식 판정에서 기각되면 그날 내림(자동 승격 없음). 통계적 경향이며 투자 권유가 아닙니다.</p></div>`;
    document.body.appendChild(box);
    closer(box);
  }
  // 검증 현황 팝업 안 한 단락 — 참고 명단·shock_vol_up 미표시 사유
  function refStatus(R) {
    const F = R.ref; if (!F) return '';
    return `<section class="xsig-tp xref-st"><h4>참고(검증 미달) 표시<small> · ${e(F.version || '')} · ${R.ref_display === 'on' ? '켜짐' : '꺼짐'}</small></h4>
      <p class="xsig-plain">정식 기준은 못 넘었지만 결과를 본 뒤 정한 참고 기준(${e(F.criteria || '')})에 든 것만, 속 빈 회색 도형으로 보여 줍니다. 판정·TOP10·점수·비중 제안에는 쓰지 않아요.</p>
      <ul class="xref-sl">${(F.items || []).map(it => `<li>${ic(SH[it.id], 12)} <b>${e(it.title)}</b> · ${e(it.sub)} — ${it.causes.map(c => e(c.name)).join(' · ')}</li>`).join('')}</ul>
      ${(F.not_shown || []).map(x => `<p class="xsig-sm"><b>${e(x.name || x.id)}</b> 미표시 — ${e(x.why)}</p>`).join('')}</section>`;
  }
  // 신호 묶음(투표, 2026-12-14 — 합의 core/council/2026-12-14-ensemble/final.md, 정리 chart/TURNPTS.md 17절). 새 신호·표시 없음, 기록만.
  // 기록 두 줄(매수·매도)은 늘 보이고, 시험 4개는 접힌 표. 계수(%p)와 t는 칸을 나눠 헷갈리지 않게(final.md '숫자 주의'). 문구·숫자는 등록부 회차 'vote'와 신호 nums 그대로.
  function vote(x, R) {
    const V = x.vote; if (!V) return '';
    const S = (V.ids || []).map(sig).filter(Boolean); if (!S.length) return '';
    const f2 = v => v == null ? '–' : pp(+v, 2), f1 = v => v == null ? '–' : pp(+v, 2);
    const sub = s => { const n = s.nums || {}, dose = !!n.slope, a = dose ? n.slope_is : n.p2_is, b = dose ? n.slope_oos : n.p2_oos;
      const L = [`안/밖 계수 ${f2(a && a[0])} / ${f2(b && b[0])}%p · t ${f1(a && a[1])} / ${f1(b && b[1])}`];
      if (dose && n.dummies) L.push(`켜진 종류 1·2·3+ ${['F1', 'F2', 'F3+'].map(k => f2(n.dummies[k])).join(' · ')}%p`);
      if (!dose && n.hold_overlap != null) L.push(`사건의 ${Math.round(n.hold_overlap * 100)}%에 매수 보류 넷 중 하나 켜짐`);
      if (!dose && s.status === 'inconclusive' && n.mde_pp != null) L.push(`최소 탐지 효과 ${(+n.mde_pp).toFixed(2)}%p(4%p 넘으면 검정력 부족)`);
      return L.map(l => `<span>${e(l)}</span>`).join(''); };
    const row = s => { const n = s.nums || {}, m = n.slope || n.p2 || [];
      return `<tr class="r"><td class="n"><b>${e(s.name)}</b><small>${sub(s)}</small></td><td class="c">${f2(m[0])}<small>%p${n.slope ? '/종류' : ''}</small></td><td class="t">${f1(m[1])}</td><td class="v"><span class="xsig-v ${e(s.status)}">${e(s.verdict || TPV[s.status] || s.status)}</span></td></tr>`; };
    const grp = (k, lb) => { const g = S.filter(s => s.turn === k); return g.length ? `<tr class="g"><td colspan="4">${lb}</td></tr>${g.map(row).join('')}` : ''; };
    const cnt = {}; S.forEach(s => { const k = s.verdict || TPV[s.status]; cnt[k] = (cnt[k] || 0) + 1; });
    return `<section class="xsig-tp xsig-vt" id="xsig-vote"><h4>${e(V.title)}<small> · ${e(V.sub || '')}</small></h4>
      <p class="xsig-plain">${e(V.text || '')}</p>
      <ul class="xsig-prl xsig-vl">${(V.lines || []).map(l => `<li><b>${e(l.label)}</b><span class="xsig-v ${l.side === 'sell' ? 'inconclusive' : 'rejected'}">${e(l.verdict)}</span><p>${e(l.text)}</p></li>`).join('')}</ul>
      ${V.conclusion ? `<p class="xsig-pr-c">${e(V.conclusion)}</p>` : ''}
      <details class="xsig-tpd"><summary>시험 ${S.length}개와 판정<span>${Object.entries(cnt).map(([k, v]) => `${e(k.replace(/\(.*\)$/, ''))} ${v}`).join(' · ')}</span></summary>
      ${V.table_note ? `<p class="xsig-sm">${e(V.table_note)}</p>` : ''}
      <table class="xsig-tb xsig-tpt xsig-vtb"><thead><tr><th>시험</th><th>계수</th><th>t</th><th>판정</th></tr></thead><tbody>${grp('buy', '매수 · 바닥')}${grp('sell', '매도 · 꼭지')}</tbody></table></details>
      <p class="xsig-sm">협의 기록 허브 ${e(V.council || '')} · 정리 ${e(V.doc || '')}</p></section>`;
  }
  // 평소 매매 기준 시험(2026-12-14 — 합의 core/council/2026-12-14-practice/final.md, 정리 chart/TURNPTS.md 16절). 문구·숫자는 등록부 'practice' 칸 그대로.
  // 결론 한 줄은 늘 보이고, 7개 결과는 접힌 짧은 목록(한 줄씩).
  function practice(R) {
    const P = R.practice; if (!P || !(P.items || []).length) return '';
    return `<section class="xsig-tp xsig-pr" id="xsig-practice"><h4>${e(P.title)}<small> · ${e(P.sub || '')}</small></h4>
      <p class="xsig-plain">${e(P.text || '')}</p>
      <p class="xsig-pr-c">${e(P.conclusion || '')}</p>
      <details class="xsig-tpd"><summary>시험 ${P.items.length}개 결과<span>${P.items.map(x => x.verdict).filter((v, i, a) => a.indexOf(v) === i).map(v => `${e(v)} ${P.items.filter(x => x.verdict === v).length}`).join(' · ')}</span></summary>
        <ul class="xsig-prl">${P.items.map(x => `<li><b>${e(x.name)}</b><span class="xsig-v ${x.verdict === '일부 통과' ? 'shadow' : 'rejected'}">${e(x.verdict)}</span><p>${e(x.line)}</p></li>`).join('')}</ul></details>
      ${P.limits ? `<p class="xsig-sm">한계 ${e(P.limits)}</p>` : ''}
      <p class="xsig-sm">협의 기록 허브 ${e(P.council || '')} · 정리 ${e(P.doc || '')}</p></section>`;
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
      ${(R.rounds || []).filter(x => x.kind === 'turnpts').map(x => turn(x, R) + vote(x, R)).join('')}
      ${practice(R)}
      ${refStatus(R)}
      ${(R.changes || []).length ? `<details class="xsig-rej"><summary>바뀐 내역</summary><ul>${R.changes.slice().reverse().map(c => `<li>${e(c.date)} — ${e(c.what)}</li>`).join('')}</ul></details>` : ''}
      <p class="xsig-sm">협의 기록·규칙: 허브 core/council/2026-12-13-chart-ta/ · chart/XSIG.md. 통계적 경향이며 투자 권유가 아닙니다.</p></div>`;
    document.body.appendChild(box);
    closer(box);
    if (focus && focus !== '*') { const t = box.querySelector('#xsig-' + CSS.escape(focus)); if (t) t.scrollIntoView({block: 'start'}); }
  }
  function bind(root) {
    (root || document).querySelectorAll('[data-xsig]:not([data-xb])').forEach(b => { b.dataset.xb = 1; b.addEventListener('click', ev => { ev.preventDefault(); ev.stopPropagation(); ready.then(() => popup(b.dataset.xsig)); }); });
    (root || document).querySelectorAll('[data-xref]:not([data-xb])').forEach(b => { b.dataset.xb = 1; const go = ev => { ev.preventDefault(); ev.stopPropagation(); ready.then(() => refPopup(b.dataset.xref)); };
      b.addEventListener('click', go); b.addEventListener('keydown', ev => { if (ev.key === 'Enter' || ev.key === ' ') go(ev); }); });
    if (!document.documentElement.dataset.xrefc) { document.documentElement.dataset.xrefc = 1; document.documentElement.style.setProperty('--xref-c', refColor()); }   // 참고 표식 회색: 바탕 밝으면 #868e96, 어두우면 #adb5bd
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
.xsig-add{margin:8px 0;padding:7px 11px;background:#f8f9fa;border-radius:8px;font-size:13.5px}.xsig-add b{display:block;font-size:13px;color:#495057;margin-bottom:1px}
.xsig-pr-c{margin:8px 0;padding:8px 12px;border-left:3px solid #495057;background:#f8f9fa;border-radius:0 8px 8px 0;font-size:14px;font-weight:600;line-height:1.6}
.xsig-prl{margin:6px 0 10px;padding:0;list-style:none}.xsig-prl li{padding:7px 0;border-bottom:1px solid #f1f3f5}.xsig-prl li:last-child{border-bottom:0}.xsig-prl li>b{font-size:13.5px;margin-right:6px}.xsig-prl li>p{margin:3px 0 0;font-size:13px;line-height:1.6;color:#495057}
.xref-act{margin:12px 0 4px;padding:8px 12px;border:1.5px solid #adb5bd;border-radius:8px;font-size:13.5px;font-weight:600;line-height:1.6}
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
.xsig-v.inconclusive{background:#fff;color:#495057;box-shadow:none;outline:1px dashed #adb5bd;outline-offset:-1px}
.xsig-vl li>b{display:inline-block;min-width:2.4em}
.xsig-vtb td.c,.xsig-vtb td.t{white-space:nowrap;font-variant-numeric:tabular-nums;color:#343a40;font-size:13px;text-align:right!important}.xsig-vtb td.c small{color:#868e96;font-size:11px;margin-left:1px}
.xsig-vtb th:nth-child(2),.xsig-vtb th:nth-child(3){text-align:right!important}.xsig-vtb td.n small span{display:block}
@media (max-width:600px){.xsig-pop{padding:0;align-items:flex-end}.xsig-card{max-height:92vh;border-radius:16px 16px 0 0;padding:0 16px 24px;font-size:14px}.xsig-sum{grid-template-columns:repeat(2,1fr)}.xsig-tb{font-size:12px}.xsig-tb td,.xsig-tb th{padding:4px 4px}
.xsig-tpd{padding:0 10px}.xsig-tpt thead{display:none}.xsig-tpt,.xsig-tpt tbody{display:block}
.xsig-tpt tr.r{display:grid;grid-template-columns:1fr auto;grid-template-areas:"n v" "k s";gap:3px 10px;padding:8px 0;border-bottom:1px solid #f1f3f5}
.xsig-tpt tr.r td{border:0;padding:0;min-width:0}.xsig-tpt td.n{grid-area:n}.xsig-tpt td.v{grid-area:v;text-align:right!important}.xsig-tpt td.k{grid-area:k}.xsig-tpt td.s{grid-area:s;text-align:right!important;align-self:start;color:#868e96;font-size:12px;padding-top:1px}.xsig-tpt td.k{font-size:12px;margin-top:2px}
.xsig-tpt tr.g{display:block}.xsig-tpt tr.g td{display:block;margin-top:6px;border-radius:6px}
.xsig-vtb tr.r{grid-template-columns:auto auto 1fr;grid-template-areas:"n n n" "c t v";gap:4px 12px}.xsig-vtb td.c{grid-area:c;text-align:left!important}.xsig-vtb td.t{grid-area:t;text-align:left!important}
.xsig-vtb td.c::before{content:'계수 ';color:#868e96;font-size:12px}.xsig-vtb td.t::before{content:'t ';color:#868e96;font-size:12px}}
@media (prefers-color-scheme:dark){.xsig-card{background:#1e1f22;color:#e9ecef}.xsig-hd{border-color:#2c2e33}.xsig-sum div,.xsig-rej{background:#25262b}.xsig-x{background:#2c2e33;color:#ced4da}.xsig-plain{color:#ced4da}
.xsig-tb th{border-color:#373a40}.xsig-tb td{border-color:#2c2e33}.xsig-tb td:first-child{color:#ced4da}
.xsig-tp{border-color:#2c2e33}.xsig-tpd{border-color:#2c2e33}.xsig-tpd[open] summary{border-color:#2c2e33}.xsig-tpt td.n b{color:#e9ecef}.xsig-tpt td.k,.xsig-tpt td.s{color:#ced4da}
.xsig-tpt tr.g td{background:#25262b;color:#ced4da;border-color:#2c2e33}.xsig-tpt tr.r{border-color:#2c2e33}.xsig-mk{border-color:#495057;color:#ced4da}
.xsig-pr-c{background:#25262b;border-color:#adb5bd}.xsig-prl li{border-color:#2c2e33}.xsig-prl li>p{color:#ced4da}.xref-act{border-color:#5c5f66}.xsig-add{background:#25262b}.xsig-add b{color:#ced4da}.xsig-v{background:#2c2e33;color:#909296}.xsig-v.shadow{background:transparent;color:#e9ecef;box-shadow:inset 0 0 0 1px #5c5f66}.xsig-v.inconclusive{background:transparent;color:#ced4da;outline-color:#5c5f66}.xsig-vtb td.c,.xsig-vtb td.t{color:#e9ecef}.xsig-one{border-color:#2c2e33}.xsig-card a{color:#74c0fc}.xsig-link{color:#ced4da;border-color:#495057}.xsig-link i{background:#373a40}}`;
  const css2 = `
.xref-chip,.xref-dot,.xref-lg,.xref-m{--xc:var(--xref-c,#868e96)}
.xref-chip{font:inherit;font-size:12px;line-height:18px;font-weight:600;border:1.5px solid var(--xc);border-radius:999px;padding:0 9px 0 6px;margin:0 2px;background:transparent;color:#495057;cursor:pointer;white-space:nowrap;display:inline-flex;align-items:center;gap:4px;vertical-align:middle}
.xref-chip .xref-i{color:var(--xc);flex:none}.xref-chip .xref-i+.xref-i{margin-left:-1px}.xref-chip:hover{background:#f8f9fa;color:#212529}
.xref-dot{display:inline-flex;align-items:center;gap:1px;color:var(--xc);margin:0 0 0 3px;cursor:pointer;vertical-align:middle;flex:none;line-height:0;padding:2px}
.xref-lg{cursor:pointer;color:#495057;display:inline-flex;align-items:center;gap:3px;white-space:nowrap}.xref-lg .xref-i{color:var(--xc)}
.xref-m{cursor:pointer}
.xref-card h3{display:flex;align-items:center;gap:4px;flex-wrap:wrap}.xref-card h3 small{flex-basis:100%}.xref-card h3 .xref-i{color:#868e96}
.xref-sec{border-top:1px solid #e9ecef;margin-top:14px;padding-top:2px}.xref-sec+.xref-sec{margin-top:20px}
.xref-sec h4{margin:14px 0 6px;font-size:16px;display:flex;align-items:center;gap:7px;flex-wrap:wrap}.xref-sec h4 .xref-i{color:#868e96}
.xref-b{font-style:normal;font-size:11.5px;font-weight:600;line-height:17px;border:1px solid #ced4da;color:#495057;border-radius:5px;padding:0 6px;white-space:nowrap}
.xref-line{margin:6px 0;color:#343a40}.xref-f2{margin:8px 0;padding:8px 12px;border-left:2px solid #868e96;background:#f8f9fa;border-radius:0 8px 8px 0;font-weight:600;color:#343a40}
.xref-mix{margin:12px 0 0;padding:8px 12px;border:1.5px dashed #adb5bd;border-radius:10px;color:#495057;font-weight:600}
.xref-cells{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:10px 0 6px}
.xref-c{border:1px solid #e9ecef;border-radius:10px;padding:8px 10px;min-width:0}.xref-c.rare{border-color:#adb5bd}
.xref-c span,.xref-c b{display:block;white-space:nowrap;overflow:hidden;text-overflow:clip}
.xref-c .k{font-size:12px;color:#868e96}.xref-c b{font-size:18px;line-height:1.35;color:#212529;font-variant-numeric:tabular-nums;letter-spacing:-.2px}.xref-c .s{font-size:11.5px;color:#868e96;font-variant-numeric:tabular-nums}.xref-c em{font-style:normal;color:#495057;font-weight:600}
.xref-cs{list-style:none;padding:0;margin:8px 0}.xref-cs li{border-top:1px solid #f1f3f5;padding:8px 0 2px}.xref-cs li.on .xref-cn b{color:#212529}
.xref-cn{display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:13.5px}.xref-cn b{font-weight:600;color:#495057}
.xref-cs .xref-cells{margin:6px 0 4px}.xref-cs .xref-c b{font-size:15.5px}
.xref-weak{margin:10px 0;font-size:13.5px}.xref-weak>b{font-size:13px;color:#495057}.xref-weak ul{margin:4px 0 0;padding-left:18px}.xref-weak li{margin:2px 0;color:#495057}
.xref-fx{margin:12px 0 8px;font-size:12.5px;color:#495057;background:#f1f3f5;border-radius:8px;padding:7px 11px}
.xref-on{margin:8px 0;font-size:13px;color:#495057}.xref-on span{color:#868e96;font-size:12.5px}
.xref-bd{margin:10px 0;border:1px solid #e9ecef;border-radius:10px;padding:0 12px;font-size:13px}.xref-bd summary{cursor:pointer;font-weight:600;padding:8px 0}.xref-bd summary span{font-weight:400;color:#868e96;font-size:12px;margin-left:6px}
.xref-bt{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 14px;padding:4px 0}.xref-bt span{display:block;white-space:nowrap;font-variant-numeric:tabular-nums}.xref-bt em{font-style:normal;color:#868e96;font-size:12px;display:block}.xref-bt small{color:#adb5bd}
.xref-sl{margin:6px 0;padding-left:0;list-style:none;font-size:13.5px}.xref-sl li{margin:3px 0;display:block}.xref-sl .xref-i{color:#868e96;vertical-align:-1px}
@media (max-width:600px){.xref-cells{gap:5px}.xref-c{padding:6px 7px;border-radius:8px}.xref-c .k{font-size:11px;white-space:normal;line-height:1.3;min-height:2.6em}.xref-c b{font-size:15px;white-space:normal;word-break:keep-all;line-height:1.25}.xref-c .s{font-size:10.5px;white-space:normal;line-height:1.35}.xref-cs .xref-c b{font-size:14px}.xref-cs .xref-c .s:not(:last-child){display:none}.xref-bt{grid-template-columns:1fr}}
.xref-card .xsig-hd+.xref-sec{border-top:0;margin-top:4px}
@media (prefers-color-scheme:dark){.xref-card h3 .xref-i,.xref-sec h4 .xref-i,.xref-sl .xref-i{color:#adb5bd}.xref-sec{border-color:#2c2e33}.xref-b{border-color:#5c5f66;color:#ced4da}.xref-line,.xref-f2{color:#e9ecef}.xref-f2{background:#25262b;border-color:#adb5bd}
.xref-mix{border-color:#5c5f66;color:#ced4da}.xref-c{border-color:#373a40}.xref-c.rare{border-color:#adb5bd}.xref-c b{color:#f1f3f5}.xref-c em{color:#ced4da}.xref-cs li{border-color:#2c2e33}.xref-cn b,.xref-cs li.on .xref-cn b{color:#e9ecef}
.xref-weak>b,.xref-weak li,.xref-on{color:#ced4da}.xref-fx{background:#25262b;color:#ced4da}.xref-bd{border-color:#373a40}.xref-bt small{color:#909296}}`;
  const st = document.createElement('style'); st.textContent = css + css2; document.head.appendChild(st);
  window.XSIG = {ready, tags, link, bind, popup, marks, COLR, reg: () => REG,
    refOn, refChip, refDot, refMarks, refLegend, refColor, refBg, refSvg, refPrim, refPopup};
})();
