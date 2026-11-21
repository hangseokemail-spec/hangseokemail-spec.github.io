// 탭 '리포트' — 내 자산·목표·노후·백테스트에서 정한 것을 한 장으로: 지금 → 목표 → 방법 → 결과 → 할 일
import { $, $$, store, sheet, toast } from '../ui/dom.js';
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
  const head = `<div class="view-intro"><h1>자산 목표 리포트</h1><p>내 자산·목표·노후·백테스트에서 정한 것을 한 장으로 모았어요. ${d.getFullYear()}.${d.getMonth() + 1}.${d.getDate()} 기준이고, 다른 탭에서 숫자를 바꾸면 여기도 바로 바뀌어요.</p></div>`;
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
    G ? { n: 2, t: '목표', v: `${Math.max(1, Math.ceil(G.months / 12))}년 뒤 ${fmtKRWShort(G.target)}`, sub: `그때 통장 숫자 · 오늘 돈 ${esc(fmtKRWShort(G.today))}어치`, href: '#goal' }
      : { n: 2, t: '목표', v: '아직 없음', sub: '목표 탭에서 정하면 여기 나와요', href: '#goal' },
    G ? { n: 3, t: '모으는 방법', v: `매달 ${fmtKRWShort(G.monthly)} · 연 ${G.ratePct}%`, sub: `처음 ${esc(fmtKRWShort(G.initial))}로 시작 → ${esc(span(G.months))} 뒤 ${esc(fmtKRWShort(G.end))}`, stamp: goalOk ? ['good', '목표 달성 가능'] : ['caution', '수익률이 높아요'], href: '#goal' }
      : { n: 3, t: '모으는 방법', v: `매달 ${fmtKRWShort(p.monthly)}`, sub: `연 ${(needRate * 100).toFixed(1)}% 가정`, href: '#plan' },
    { n: 4, t: `노후(${p.retireAge}세 은퇴)`, v: `${short ? '−' : '+'}${fmtKRWShort(Math.abs(res.gap))}`, vTone: short ? 'bad' : 'good', sub: `모일 돈 ${esc(fmtKRWShort(lp.fvAtRetire))} · 필요한 돈 ${esc(fmtKRWShort(lp.needAtRetire))}<br>생활비 월 ${esc(fmtKRWShort(p.expenseToday))}(오늘 돈)${pens ? ` · 연금 ${esc(fmtKRWShort(pens))}` : ''}`, stamp: short ? ['bad', depl ? `${lp.depletionAgeYears}세에 바닥` : '은퇴 때 부족'] : ['good', '여유 있어요'], href: '#plan' },
  ];

  // ---- 채우는 길(부족할 때): 이 중 하나만
  const ACT = { monthly: (a) => ['매달 더 모으기', `월 ${fmtKRWShort(a.value)}`, `지금보다 +${fmtKRWShort(a.value - a.from)}`], rate: (a) => ['수익률 높이기', `연 ${fmtPct(needRate)}`, `지금보다 +${(a.value * 100).toFixed(1)}%p`], retire: (a) => ['은퇴 늦추기', `${a.value}세 은퇴`, `+${a.value - a.from}년`], expense: (a) => ['생활비 줄이기', `월 ${fmtKRWShort(a.value)}`, `지금 ${fmtKRWShort(a.from)}에서(오늘 돈)`] };
  const fixes = short || depl ? alts.filter((a) => ACT[a.id]).map((a) => ACT[a.id](a)) : [];
  // 목표와 필요한 돈이 어긋날 때
  const goalLow = G && G.target < lp.needAtRetire * 0.95;

  // ---- 참고: 계획대로 가고 있나 · 시험한 투자 방법
  const btLine = bt?.sum ? (() => {
    const c = bt.sum.cagr, need = needRate;
    return `<li><span class="tv-lb">시험해 본 투자 방법</span><b>${esc(bt.short)}</b><span class="cap">과거 연 ${fmtPct(c)} · 최대 낙폭 ${fmtPct(bt.sum.mdd)}</span><span class="stamp sm ${c >= need ? 'good' : 'caution'}">${c >= need ? `필요한 연 ${fmtPct(need)}을 넘음` : `필요한 연 ${fmtPct(need)}보다 낮음`}</span></li>`;
  })() : `<li><span class="tv-lb">시험해 본 투자 방법</span><b>아직 없음</b><span class="cap">백테스트를 한 번 돌리면 필요한 수익률과 비교해 드려요</span></li>`;

  root.innerHTML = `${head}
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
    <div class="rp2-links"><a class="btn" href="#goal">목표 고치기</a><a class="btn" href="#plan">노후 계획 고치기</a><a class="btn" href="#finder">연 ${fmtPct(needRate)} 내는 투자 규칙 찾기</a></div>`;
  wireTrack(rd);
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
    render(); toast('지금 자산에서 다시 출발하도록 노후 계획을 바꿨어요.');
  });
  void trackVerdict;
}
