// 탭 '리포트' — 내 자산·목표·노후·백테스트에서 정한 것을 한 장으로: 지금 → 목표 → 방법 → 결과 → 할 일
import { $, $$, store, sheet, toast, settings } from '../ui/dom.js';
import { hasKey, aiReportSummary, modelFor } from '../core/ai.js';
import { loadHoldings, valuate, mergeByKey, breakdown } from '../core/holdings.js';
import { thisYear } from '../core/plan.js';
import { fmtKRW, fmtKRWShort, fmtPct, esc } from '../ui/format.js';
import { reportData, actualPoints, trackVerdict, updateActivePlan } from './plan.js';
import { requestAssetsTotal } from './goal.js';

let root = null;
const span = (m) => (m < 12 ? `${m}개월` : `${Math.floor(m / 12)}년${m % 12 ? ` ${m % 12}개월` : ''}`);
const B = (t, tone = '') => `<b${tone ? ` class="t-${tone}"` : ''}>${esc(t)}</b>`;

export function initReport(container) {
  root = container;
  render();
  window.addEventListener('tabshown', (e) => { if (e.detail === 'report' && root.isConnected) render(); });
}

function render() {
  let rd = null;
  try { rd = reportData(); } catch (e) { console.error(e); }
  let assets = 0, assetsLb = '';
  requestAssetsTotal((t, l) => { assets = t || 0; assetsLb = l || ''; });
  const bt = (store('ss.btHistory') || [])[0];
  const d = new Date();
  const head = `<div class="view-intro"><h1>자산 목표 리포트</h1><p>내 자산·목표·노후·백테스트에서 정한 것을 ${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()} 기준 한 장으로 모았고, 다른 탭에서 숫자를 바꾸면 여기도 바로 바뀌어요.</p></div>`;
  if (!rd) {
    root.innerHTML = `${head}<div class="rp2-empty surface"><p>아직 정한 목표나 노후 계획이 없어요.</p><div class="row"><a class="btn primary" href="#goal">목표 정하러 가기</a><a class="btn" href="#plan">노후 계획 보기</a></div></div>`;
    return;
  }
  const { plan: p, res, goal: G, verdict: V, needRate } = rd;
  const lp = res.lp, short = res.gap < 0, depl = lp.depletionAge != null;
  const yrsToRetire = Math.max(0, p.retireAge - p.age);
  const fill = lp.needAtRetire > 0 ? lp.fvAtRetire / lp.needAtRetire : 1;
  const pens = (p.pensions || []).reduce((t, x) => t + (+x.monthly || 0), 0);

  // ---- 한눈 결론
  const ok = !short && !depl;
  const mainText = ok ? '여유로운 은퇴!' : fill >= 0.85 ? '조금만 더!' : '이대로면 부족해요';
  const mainTone = ok ? 'good' : fill >= 0.85 ? 'caution' : 'bad';
  const alts = res.alts.filter((a) => a.id !== 'expense' || short);
  const best = alts.find((a) => a.id === 'monthly');
  const line = ok
    ? `${p.retireAge}세까지 지금처럼 모으면 은퇴 뒤 생활비를 ${p.endAge}세까지 쓰고도 ${fmtKRW(lp.endBalance)}이 남아요.`
    : `${p.retireAge}세까지 지금처럼 모으면 은퇴 뒤 필요한 돈의 ${Math.round(fill * 100)}%를 채워요.${depl ? ` 이대로면 ${lp.depletionAgeYears}세에 돈이 바닥나요.` : ''}${best ? ` 매달 ${fmtKRW(best.value)}씩 모으면 채울 수 있어요.` : ''}`;

  // ---- 흐름 4칸
  const goalOk = G ? G.ratePct <= 15 : false;
  const steps = [
    { n: 1, t: '지금 가진 돈', v: assets ? fmtKRW(assets) : fmtKRW(p.initial), sub: assets ? `${esc(assetsLb || '내 자산')} 기준${Math.abs(assets - p.initial) / Math.max(1, assets) > 0.1 ? ` · 노후 계획엔 ${esc(fmtKRWShort(p.initial))}로 넣었어요` : ''}` : '노후 계획에 넣은 돈 · 내 자산 탭에 넣으면 실제 금액으로 보여요', href: '#assets' },
    G ? { n: 2, t: '목표', v: `${Math.max(1, Math.ceil(G.months / 12))}년 뒤 ${fmtKRWShort(G.target)}`, sub: `그때 통장 금액 · 현재 가치 ${esc(fmtKRWShort(G.today))}`, href: '#goal' }
      : { n: 2, t: '목표', v: '아직 없음', sub: '목표 탭에서 정하면 여기 나와요', href: '#goal' },
    G ? { n: 3, t: '모으는 방법', v: `매달 ${fmtKRWShort(G.monthly)} · 연 ${G.ratePct}%`, sub: `처음 ${esc(fmtKRWShort(G.initial))}로 시작 → ${esc(span(G.months))} 뒤 ${esc(fmtKRWShort(G.end))}`, stamp: goalOk ? ['good', '목표 달성 가능'] : ['caution', '수익률이 높아요'], href: '#goal' }
      : { n: 3, t: '모으는 방법', v: `매달 ${fmtKRWShort(p.monthly)}`, sub: `연 ${(needRate * 100).toFixed(1)}% 가정`, href: '#plan' },
    { n: 4, t: `노후(${p.retireAge}세 은퇴)`, v: `${short ? '−' : '+'}${fmtKRWShort(Math.abs(res.gap))}`, vTone: short ? 'bad' : 'good', sub: `모일 돈 ${esc(fmtKRWShort(lp.fvAtRetire))} · 필요한 돈 ${esc(fmtKRWShort(lp.needAtRetire))}<br>생활비 월 ${esc(fmtKRWShort(p.expenseToday))}(현재 가치)${pens ? ` · 연금 ${esc(fmtKRWShort(pens))}` : ''}`, stamp: short ? ['bad', depl ? `${lp.depletionAgeYears}세에 바닥` : '은퇴 때 부족'] : ['good', '여유 있어요'], href: '#plan' },
  ];

  // ---- 채우는 길(부족할 때): 이 중 하나만
  const ACT = { monthly: (a) => ['매달 더 모으기', `월 ${fmtKRWShort(a.value)}`, `지금보다 +${fmtKRWShort(a.value - a.from)}`], rate: (a) => ['수익률 높이기', `연 ${fmtPct(needRate)}`, `지금보다 +${(a.value * 100).toFixed(1)}%p`], retire: (a) => ['은퇴 늦추기', `${a.value}세 은퇴`, `+${a.value - a.from}년`], expense: (a) => ['생활비 줄이기', `월 ${fmtKRWShort(a.value)}`, `지금 ${fmtKRWShort(a.from)}에서(현재 가치)`] };
  const fixes = short || depl ? alts.filter((a) => ACT[a.id]).map((a) => ACT[a.id](a)) : [];
  // 목표와 필요한 돈이 어긋날 때
  const goalLow = G && G.target < lp.needAtRetire * 0.95;

  // ---- 참고: 계획대로 가고 있나 · 시험한 투자 방법
  const btLine = bt?.sum ? (() => {
    const c = bt.sum.cagr, need = needRate;
    return `<li><span class="tv-lb">시험해 본 투자 방법</span><b>${esc(bt.short)}</b><span class="cap">과거 연 ${fmtPct(c)} · 최대 낙폭 ${fmtPct(bt.sum.mdd)}</span><span class="stamp sm ${c >= need ? 'good' : 'caution'}">${c >= need ? `필요한 연 ${fmtPct(need)}을 넘음` : `필요한 연 ${fmtPct(need)}보다 낮음`}</span></li>`;
  })() : `<li><span class="tv-lb">시험해 본 투자 방법</span><b>아직 없음</b><span class="cap">백테스트를 한 번 돌리면 필요한 수익률과 비교해 드려요</span></li>`;

  root.innerHTML = `${head}
    <section class="rp2-ai surface" id="rpAi"></section>
    <section class="rp2-verdict surface">
      <div class="rp2-vmain"><span class="stamp ${mainTone} slam">${mainText}</span><p>${esc(line)}</p></div>
      <div class="rp2-meter" aria-label="필요한 돈을 채운 정도 ${Math.round(fill * 100)}%"><div class="rp2-meter-bar"><i class="${ok ? 'good' : mainTone}" style="width:${Math.min(100, fill * 100)}%"></i></div>
        <div class="rp2-meter-lb"><span>${p.retireAge}세에 모일 돈 ${B(fmtKRWShort(lp.fvAtRetire))}</span><span>필요한 돈 ${B(fmtKRWShort(lp.needAtRetire))}</span></div></div>
    </section>
    <ol class="rp2-steps">${steps.map((s) => `<li><a class="rp2-step" href="${s.href}"><span class="gstep">${s.n}</span><span class="rp2-t">${esc(s.t)}</span><b class="rp2-v${s.vTone ? ` t-${s.vTone}` : ''}">${esc(s.v)}</b><span class="cap">${s.sub}</span>${s.stamp ? `<span class="stamp sm ${s.stamp[0]}">${esc(s.stamp[1])}</span>` : ''}<span class="rp2-go">고치기 →</span></a></li>`).join('')}</ol>
    ${fixes.length ? `<section class="rp2-fix surface"><h2>목표를 채우려면 <small>이 중 하나만 하면 돼요</small></h2><div class="rp2-fixes">${fixes.map(([t, v, c]) => `<a class="rp2-fixcard" href="#plan"><span class="rp2-t">${esc(t)}</span><b>${esc(v)}</b><span class="cap">${esc(c)}</span></a>`).join('')}</div>
      ${goalLow ? `<p class="cap rp2-note">목표(${esc(fmtKRWShort(G.target))})가 은퇴 뒤 필요한 돈(${esc(fmtKRWShort(lp.needAtRetire))})보다 작아요. 노후 탭의 ‘필요한 돈을 목표로’를 누르면 목표를 맞춰요.</p>` : ''}</section>`
    : `<section class="rp2-fix surface ok"><h2>지금 계획이면 충분해요</h2><p class="cap">${goalLow ? `다만 목표(${esc(fmtKRWShort(G.target))})는 은퇴 뒤 필요한 돈보다 작게 잡혀 있어요.` : '수익률이 계획보다 낮은 해도 있으니, 계획대로 가고 있는지 가끔 기록해 보세요.'}</p></section>`}
    <section class="rp2-track surface" id="rpTrack">${trackHtml(rd)}</section>
    <section class="rp2-more surface"><h2>함께 보면 좋은 것</h2><ul class="rp2-list">${btLine}</ul></section>
    <div class="rp2-links"><a class="btn" href="#goal">목표 고치기</a><a class="btn" href="#plan">노후 계획 고치기</a><a class="btn" href="#finder">연 ${fmtPct(needRate)} 수익을 내는 투자 규칙 찾기</a></div>`;
  wireTrack(rd);
  renderAi(rd, bt);
  $$('.rp2-links a[href="#finder"]', root).forEach((a) => { a.onclick = (e) => { e.preventDefault(); const pre = { targetCagr: +(needRate * 100).toFixed(1), years: [5, 10, 15, 20].reduce((x, y) => (Math.abs(y - yrsToRetire) < Math.abs(x - yrsToRetire) ? y : x), 15) }; sessionStorage.setItem('ss.finderPrefill', JSON.stringify(pre)); location.hash = '#finder'; window.dispatchEvent(new CustomEvent('finder:prefill', { detail: pre })); }; });
  void $;
}

// ------------------------------------------------------------------ 계획대로 가고 있나요?(노후 탭에서 옮겨 옴)
let lastTrackStamp = null;
function trackHtml(rd) {
  const { plan: p, verdict: V } = rd;
  const pts = actualPoints(p);
  const owners = [...new Set((store('ss.holdings')?.accounts || []).map((a) => a.owner).filter(Boolean))];
  const slam = V.main.text !== lastTrackStamp; lastTrackStamp = V.main.text;
  let body = `<div class="track-verdict">
      <div class="tv-main"><span class="stamp ${V.main.cls}${slam ? ' slam' : ''}">${esc(V.main.text)}</span><p>${esc(V.cap)}</p>${V.behind ? `<button class="btn small" type="button" id="rebase">지금 자산 ${esc(fmtKRWShort(V.lastP.v))}에서 계획 다시 세우기</button>` : ''}</div>
      ${V.items.length ? `<ul class="tv-items">${V.items.map((x) => `<li><span class="tv-lb">${esc(x.lb)}</span><span class="stamp sm ${x.cls}">${esc(x.text)}</span><span class="cap">${esc(x.desc)}</span></li>`).join('')}</ul>` : ''}
    </div>`;
  if (pts.length) {
    const { lastP, planned, rate, first } = V;
    const yrs = (lastP.m - first.m) / 12;
    const cagr = yrs > 0.25 ? Math.pow(lastP.v / first.v, 1 / yrs) - 1 : null;
    body += `<div class="facts rp-facts"><div class="fact"><div class="lb">지금 실제 자산</div><div class="v">${fmtKRW(lastP.v)}</div><div class="cap">${esc(lastP.date)} 기록</div></div>
      <div class="fact"><div class="lb">계획대로라면 지금 있어야 할 돈</div><div class="v">${fmtKRW(planned)}</div><div class="cap">노후 탭 그래프의 선 위 값</div></div>
      <div class="fact"><div class="lb">계획 대비 달성률</div><div class="v ${rate >= 0.98 ? 't-good' : rate >= 0.9 ? '' : 't-bad'}">${(rate * 100).toFixed(1)}%</div><div class="cap">${rate < 1 ? `${fmtKRW(planned - lastP.v)} 모자람` : `${fmtKRW(lastP.v - planned)} 앞섬`}</div></div>
      <div class="fact"><div class="lb">실제로 불어난 속도(연)</div><div class="v">${cagr == null ? '–' : fmtPct(cagr)}</div><div class="cap">적립 포함 · ${esc(first.date)}부터</div></div></div>`;
  }
  return `<div class="rp-track-head"><div><h2>계획대로 가고 있나요?</h2><p class="cap">내 자산 탭의 총액이나 직접 넣은 금액을 노후 계획에서 ‘지금쯤 있어야 할 돈’과 비교해요 · 계획 시작 ${esc(p.startedAt)}</p></div><span class="spacer"></span>
      ${owners.length ? `<select class="input" id="trOwner" style="width:auto;min-height:34px"><option value="all">가족 전체</option>${owners.map((o) => `<option ${p.track?.owner === o ? 'selected' : ''}>${esc(o)}</option>`).join('')}</select>` : ''}
      <button class="btn small" type="button" id="addActual">+ 실제 금액 기록</button></div>${body}`;
}
function wireTrack(rd) {
  const box = $('#rpTrack', root);
  if (!box) return;
  const { plan: p, verdict: V } = rd;
  $('#trOwner', box)?.addEventListener('change', (e) => { updateActivePlan((x) => { x.track = { owner: e.target.value }; }); render(); });
  $('#addActual', box).onclick = () => {
    const s = sheet(`<h3>실제 자산 기록</h3><div class="stack"><label class="field">날짜<input class="input" type="date" id="ac_d" value="${new Date().toISOString().slice(0, 10)}"></label><label class="field">금액<div class="input-unit"><input class="input num" id="ac_v" inputmode="numeric" data-money="KRW"><span>원</span></div></label><label class="field">계획 시작일 바꾸기(선택)<input class="input" type="date" id="ac_s" value="${esc(p.startedAt)}"></label></div><div class="actions"><button class="btn" type="button" data-close>취소</button><button class="btn primary" type="button" data-ok>기록</button></div>`);
    $('[data-close]', s.root).onclick = s.close;
    $('[data-ok]', s.root).onclick = () => {
      const v = +$('#ac_v', s.root).value.replace(/[^\d]/g, ''), d = $('#ac_d', s.root).value, st = $('#ac_s', s.root).value;
      updateActivePlan((x) => { if (v) (x.actuals ||= []).push({ date: d, value: v }); x.startedAt = st || x.startedAt; });
      s.close(); render();
    };
  };
  $('#rebase', box)?.addEventListener('click', () => {
    const lastP = V.lastP;
    updateActivePlan((x) => { x.initial = Math.round(lastP.v); x.link = { ...x.link, initial: false }; x.startedAt = lastP.date; });
    render(); toast('지금 자산에서 다시 시작하도록 노후 계획을 바꿨어요.');
  });
  void trackVerdict;
}


// ------------------------------------------------------------------ Claude 한 장 요약(2026-11-27): 단추를 눌렀을 때만, 금액 없이 비율만 보낸다
const P1 = (v, d = 1) => (v == null || !isFinite(v) ? null : +(v * 100).toFixed(d));
const ratio = (a, b) => (b ? +((a / b) * 100).toFixed(1) : null);
function avgRate(segs, n) {
  if (!segs?.length) return null;
  let t = 0; for (let y = 1; y <= Math.max(1, n); y++) { const g = segs.find((x) => x.from <= y && (x.to == null || y <= x.to)) || segs[segs.length - 1]; t += +g.rate; }
  return +(t / Math.max(1, n)).toFixed(2);
}
function aiPayload(rd, bt) {
  const { plan: p, res, goal: G, verdict: V, needRate } = rd;
  const lp = res.lp, yrs = Math.max(0, p.retireAge - p.age), spend = p.endAge - p.retireAge;
  const exp = +p.expenseToday || 0, infl = (+p.inflation || 0) / 100;
  const pens = (p.pensions || []).filter((x) => +x.monthly > 0);
  const pensT = pens.reduce((t, x) => t + (+x.monthly || 0), 0);
  const needToday = lp.needAtRetire / Math.pow(1 + infl, yrs); // 은퇴 때 필요한 돈을 현재 가치로
  const se = res.alts.find((a) => a.id === 'expense');
  const A = {};
  for (const a of res.alts) {
    if (a.id === 'monthly') A.매달적립을_지금보다_늘릴비율 = ratio(a.value - a.from, a.from);
    if (a.id === 'rate') A.모으는동안_수익률을_더올릴_퍼센트포인트 = P1(a.value, 2);
    if (a.id === 'retire') A.은퇴를_늦출_년수 = a.value - a.from;
  }
  let mix = null;
  try {
    const v = valuate(loadHoldings(), {});
    const rows = mergeByKey(v.rows).filter((r) => r.value > 0);
    if (rows.length) {
      const bd = (by, k = 6) => Object.fromEntries(breakdown(rows, by).slice(0, k).map((g) => [g.label, P1(g.w)]));
      const stocks = rows.filter((r) => !r.isCash).sort((a, b) => b.weight - a.weight);
      mix = { 자산종류: bd('cls'), 통화: bd('fx'), 업종테마_상위: bd('theme'), 가장큰종목_비중: P1(stocks[0]?.weight), 상위3종목_합: P1(stocks.slice(0, 3).reduce((t, r) => t + r.weight, 0)), 종목수: stocks.length,
        지금자산_은퇴때필요한돈대비_현재가치기준: ratio(v.total, needToday) };
    }
  } catch { /* 내 자산 없음 */ }
  return {
    단위: '비율·수익률은 %, 나이는 세, 기간은 년(금액은 보내지 않음)',
    나이: p.age, 은퇴나이: p.retireAge, 기대수명: p.endAge, 은퇴까지_년: yrs, 은퇴뒤_쓰는_년: spend, 물가_연: +p.inflation,
    은퇴때_필요한돈_채우는비율: ratio(lp.fvAtRetire, lp.needAtRetire),
    은퇴때_여유_필요한돈대비: ratio(res.gap, lp.needAtRetire),
    자산이_바닥나는_나이: lp.depletionAgeYears ?? null,
    계획한_모으는동안_연수익률: avgRate(p.accSegs, yrs), 계획한_은퇴뒤_연수익률: avgRate(p.decSegs, spend),
    필요한_연수익률: P1(needRate),
    매달적립_은퇴생활비대비: ratio(+p.monthly || 0, exp),
    적립액_매년증가: +p.monthlyGrowth || 0, 적립_멈추는나이: p.saveUntilAge ?? null,
    연금: pens.length ? { 생활비대비: ratio(pensT, exp), 시작나이: Math.min(...pens.map((x) => +p.age + ((+x.startYear || thisYear()) - thisYear()))) } : null,
    남길돈_있음: !!(+p.legacyToday || +p.legacy),
    쓸수있는_최대생활비_계획대비: se ? ratio(se.value, exp) : null,
    하나만_바꾼다면: Object.keys(A).length ? A : null,
    목표: G ? { 기간_년: +(G.months / 12).toFixed(1), 목표달성에_필요한_연수익률: G.ratePct, 목표금액_은퇴필요한돈대비: ratio(G.target, lp.needAtRetire) } : null,
    계획대로_가는지: V?.lastP ? { 판정: V.main.text, 계획대비_달성률: P1(V.rate) } : (V?.main ? { 판정: V.main.text } : null),
    시험해본_투자방법: bt?.sum ? { 설명: bt.short, 과거_연수익률: P1(bt.sum.cagr), 최대낙폭: P1(bt.sum.mdd) } : null,
    내자산_구성: mix,
  };
}
/** 노후 설계 새 화면: 같은 요약을 서랍 안에 그린다 */
export function aiInto(container, rd) {
  root = container;
  container.innerHTML = '<section class="rp2-ai" id="rpAi"></section>';
  renderAi(rd, (store('ss.btHistory') || [])[0]);
}
let aiBusy = false;
function renderAi(rd, bt) {
  const box = $('#rpAi', root);
  if (!box) return;
  const pay = aiPayload(rd, bt), sig = JSON.stringify(pay);
  const saved = store('ss.aiReport');
  if (!hasKey()) {
    box.innerHTML = `<div class="ai-head"><span class="ai-badge">Claude 요약</span><span class="cap">seoks.app에서 열면 이 한 장을 읽고 “그래서 지금 무엇을 해야 하나”를 정리해 줘요(버튼을 눌렀을 때만, 금액 없이 비율만 보내요).</span></div>`;
    return;
  }
  const o = saved?.out;
  const changed = saved && saved.sig !== sig;
  box.innerHTML = `<div class="ai-head"><span class="ai-badge">Claude 요약</span><h2>그래서 지금 무엇을 해야 하나요?</h2><span class="spacer"></span>
      <button class="btn small${o && !changed ? ' ghost' : ' primary'}" type="button" id="rpAiGo" ${aiBusy ? 'disabled' : ''}>${aiBusy ? '읽는 중…' : o ? '다시 받기' : '요약 받기'}</button></div>
    ${o ? `<p class="ai-sum">${esc(o.headline || '')}</p>
      ${o.actions?.length ? `<ol class="ai-acts">${o.actions.map((a) => `<li><b>${esc(a.do)}</b><span class="cap">${esc(a.why || '')}</span></li>`).join('')}</ol>` : ''}
      <div class="ai-kw">${o.keep ? `<p><i class="t-good">유지</i> ${esc(o.keep)}</p>` : ''}${o.watch ? `<p><i class="t-bad">조심</i> ${esc(o.watch)}</p>` : ''}</div>
      <p class="cap">${esc(saved.at)} · ${esc(saved.model || '')} 기준${changed ? ' · <b class="t-caution">그 뒤로 숫자가 바뀌었어요. 다시 받으면 지금 숫자로 정리해요.</b>' : ''} · 투자 권유가 아니라 계획 정리예요.</p>`
      : `<p class="cap">이 한 장(목표·노후·내 자산·시험한 투자 방법)을 Claude가 읽고 할 일 1~3개로 정리해요. <b>버튼을 눌렀을 때만</b> 보내고, <b>금액은 빼고 비율·나이·연도만</b> 보내요.</p>`}
    <details class="ai-sent"><summary>보내는 내용 보기</summary><pre>${esc(JSON.stringify(pay, null, 1))}</pre></details>`;
  $('#rpAiGo', box).onclick = async () => {
    aiBusy = true; renderAi(rd, bt);
    try {
      const out = await aiReportSummary(pay);
      const d = new Date();
      store('ss.aiReport', { out, sig, model: modelFor('report'), at: `${d.getMonth() + 1}월 ${d.getDate()}일 ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}` });
    } catch (e) { toast(`요약하지 못했어요: ${e.message}`); }
    aiBusy = false;
    if (root.isConnected) renderAi(rd, bt);
  };
}
