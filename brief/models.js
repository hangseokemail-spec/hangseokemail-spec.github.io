/* 12/12 단순화: Active ETF 탭 한 쪽(showEtf — 3단 + 겹창 단추). 아래 옛 설명은 기록.
   석스 브리프 Models 탭 — Seok's Bridge(desk/index.html)의 모델 화면을 12/7 그대로 복사(S1 2-5).
   Model Portfolio = desk 906~921·1174~1288(donut·wd·RM·loadRM·rmCard·rmChart·showModel), Active ETF = desk 1320~1468(loadAE…showEtf).
   바꾼 곳은 둘뿐: ① 지난 호 고르기(archFill) 호출을 뺌 ② '#etf' 링크 → '#models/etf'. 자료 경로(../core/model/target/·../core/etf/)는 brief/도 한 단계 아래라 그대로.
   이름 방어·중립·공격은 RM의 한글 이름에 붙였다. */
(() => {
function donut(rows, color) {
  const R = 62, r = 40, cx = 70, cy = 70; let a0 = -Math.PI / 2, s = '';
  const tot = rows.reduce((x, y) => x + y.plan, 0), segs = rows.map(x => ({w: x.plan, c: color[x.t]}));
  if (tot < 100) segs.push({w: 100 - tot, c: '#e4eaec'});
  const p = (a, rr) => `${(cx + rr * Math.cos(a)).toFixed(2)} ${(cy + rr * Math.sin(a)).toFixed(2)}`;
  const full = segs.filter(g => g.w > 0).length === 1;  // 한 종목 100%면 원 하나(호 시작·끝이 겹쳐 안 보이던 문제, 12/2)
  if (full) { const g = segs.find(x => x.w > 0); s += `<circle cx="${cx}" cy="${cy}" r="${(R + r) / 2}" fill="none" stroke="${g.c}" stroke-width="${R - r}"/>`; segs.length = 0; }
  segs.forEach(g => { if (g.w <= 0) return; const a1 = a0 + Math.min(g.w, 99.999) / 100 * Math.PI * 2, big = a1 - a0 > Math.PI ? 1 : 0;
    s += `<path d="M${p(a0, R)}A${R} ${R} 0 ${big} 1 ${p(a1, R)}L${p(a1, r)}A${r} ${r} 0 ${big} 0 ${p(a0, r)}Z" fill="${g.c}" stroke="#fff" stroke-width="1.5"/>`; a0 = a1; });
  const stock = rows.filter(x => !CASHLIKE.includes(x.t)).reduce((x, y) => x + y.plan, 0);
  s += `<text x="${cx}" y="${cy + 1}" text-anchor="middle" font-size="21" font-weight="900" fill="#14232e">${fmt(stock, 0)}%</text><text x="${cx}" y="${cy + 17}" text-anchor="middle" font-size="11" fill="#5b6b75">주식</text>`;
  return `<svg viewBox="0 0 140 140" role="img" aria-label="계획 비중, 주식 ${fmt(stock, 0)}%">${s}</svg>`;
}
/* ---------- 날짜별 포트 변화 표 (desk/data/port_table.json, core/bridge/port_table.py가 만든다) ---------- */
const wd = s => { const d = new Date(s + 'T12:00:00'); return `${sdate(s)}(${'일월화수목금토'[d.getDay()]})`; };
const RM = {Keel: {ko: '방어 · 용골 안정형', c: '#1f6f6a'}, Alpha: {ko: '중립 · 알파 시장 초과형', c: '#9c7a2b'}, Spinnaker: {ko: '공격 · 스피네이커', c: '#7a4fb0'}, SPY: {ko: 'S&P 500', c: '#7a8992'}, QQQ: {ko: '나스닥 100', c: '#3d4f5c'}};
const RH = {QQQ: '#3d4f5c', TQQQ: '#7a4fb0', QLD: '#9a7cc8', SPY: '#7a8992', SMH: '#b0673a', XLK: '#3e7cb1', XLY: '#4f8a5b', XLC: '#8a4f6e', IWM: '#6d6fa8', IEF: '#c9a85a', GLD: '#d4b23c', BIL: '#9fb0b8'};
const PER = [['1M', '1개월'], ['3M', '3개월'], ['YTD', '연초 이후'], ['1Y', '1년']];
const RHN = {BIL: '단기 국채(현금처럼)', IEF: '중기 국채', TQQQ: '나스닥 100 3배', QLD: '나스닥 100 2배', GLD: '금'};
async function loadRM() {
  if (D.rm) return D.rm;
  const [today, live, hist, led] = await Promise.all(['today.json', 'live.json', 'history.json'].map(f => get('../core/model/target/' + f).catch(() => null)).concat(get('../core/model/target/ledger.csv', true).catch(() => '')));
  if (!today) throw new Error('today');
  return D.rm = {today, live, hist, led};
}
function rmTrig(k, s) {
  if (k === 'Keel') return `다시 들어가는 선: SPY·QQQ가 150일선 +1% 위 (지금 SPY ${pct((s.SPY_vs_150 || 0) * 100, 1)}, QQQ ${pct((s.QQQ_vs_150 || 0) * 100, 1)})`;
  if (k === 'Alpha') return `관문: SPY 150일선 +2% 위에서 열림 (지금 ${pct((s.SPY_vs_150 || 0) * 100, 1)}) · 모멘텀 상위 ${Object.keys(s.growth_momentum || {}).slice(0, 3).map(esc).join(' · ')}`;
  return `1배: QQQ 50일선 위 (지금 ${pct((s.QQQ_vs_50 || 0) * 100, 1)}) · 레버리지: QQQ 150일선 +1% 위 (지금 ${pct((s.QQQ_vs_150 || 0) * 100, 1)})`;
}
function rmCard(k, p, s) {
  const m = RM[k], l = p.live || {}, cap = p.cap * 100, h = Object.entries(p.holdings || {}).sort((x, y) => y[1] - x[1]);
  const rows = h.map(([t, w]) => ({t, plan: w * 100})), color = {}; rows.forEach(x => color[x.t] = RH[x.t] || '#5b6b75');
  const L = D.rm.live, nav = L ? L.nav[k] : null, now = nav ? nav[nav.length - 1] * 1000 : 100000, ret = (l.ret || 0) * 100;
  const spy = L ? (L.bench.SPY[L.bench.SPY.length - 1] / L.bench.SPY[0] - 1) * 100 : 0, gap = ret - spy;
  return `<article class="port" style="border-top-color:${m.c}">
    <h2>${k}<small>${m.ko}</small></h2><p class="goal">목표 연 ${fmt(p.target * 100, 0)}% · 최대 낙폭 −${fmt(cap, 0)}%. ${esc(p.logic)}</p>
    <div class="kpis num"><div><span>총자산</span><b>${usd(now)}</b></div><div><span>누적 수익</span><b class="${cls(ret)}">${pct(ret)}</b></div><div><span>S&amp;P 500보다</span><b class="${cls(gap)}">${(gap > 0 ? '+' : gap < 0 ? '−' : '') + Math.abs(gap).toFixed(2)}%p</b></div></div>
    <div class="mix">${donut(rows, color)}<table class="hold" data-g><tbody>
      ${rows.map(x => `<tr><td><i class="dot" style="background:${color[x.t]}"></i><b>${esc(x.t)}</b> <span class="nm">${esc(RHN[x.t] || NAMES[x.t] || '')}</span></td><td class="w num">${fmt(x.plan, 0)}%</td></tr>`).join('')}
    </tbody></table></div>
    <p class="note" style="margin:10px 0 0">낙폭 단계 <b>${esc(p.stage)}</b>(규칙 고점 대비 −${fmt(p.model_drawdown * 100, 1)}%, 경고 −${fmt(cap * p.warn, 1)}% · 위험 −${fmt(cap * p.stop, 1)}%). ${rmTrig(k, s)}. ${kdate(D.rm.today.date)} 마감 기준 다음 장 비중.</p>
  </article>`;
}
function rmChart() {
  const box = $('#rm-ch'); if (!box) return;
  const R = D.rm, mode = D.rmMode || 'live', keys = ['Keel', 'Alpha', 'Spinnaker', 'SPY', 'QQQ'];
  let X, S;
  if (mode === 'live' && R.live) { X = R.live.dates; S = {Keel: R.live.nav.Keel, Alpha: R.live.nav.Alpha, Spinnaker: R.live.nav.Spinnaker, SPY: R.live.bench.SPY, QQQ: R.live.bench.QQQ}; }
  else if (R.hist) { X = R.hist.dates; S = Object.fromEntries(keys.map(k => [k, R.hist[k]])); }
  else { box.innerHTML = '<p class="empty">그래프 자료가 없습니다.</p>'; return; }
  const W = box.clientWidth || 600, H = Math.max(220, Math.min(360, W * .5)), pl = 46, pr = 96, pt = 10, pb = 26, logy = mode === 'hist';
  const all = keys.flatMap(k => S[k] || []).filter(v => v > 0), lo = Math.min(...all), hi = Math.max(...all);
  const f = v => logy ? Math.log(v) : v, y0 = f(lo * (logy ? .95 : .995)), y1 = f(hi * (logy ? 1.05 : 1.005));
  const xx = i => pl + (X.length > 1 ? i / (X.length - 1) : .5) * (W - pl - pr), yy = v => pt + (1 - (f(v) - y0) / (y1 - y0)) * (H - pt - pb);
  const ticks = logy ? [50, 100, 200, 400, 800, 1600, 3200].filter(v => v >= lo * .95 && v <= hi * 1.05) : [lo, (lo + hi) / 2, hi];
  const xt = mode === 'hist' ? X.map((d, i) => [d, i]).filter(([d], i) => i === 0 || d.endsWith('-01') && +d.slice(0, 4) % (W < 520 ? 5 : 2) === 1) : X.map((d, i) => [d, i]).filter((_, i, a) => a.length < 8 || i % Math.ceil(a.length / 6) === 0);
  const last = keys.map(k => [k, (S[k] || []).slice(-1)[0]]).filter(x => x[1]).sort((a, b) => b[1] - a[1]);
  let ly = -99; const lab = last.map(([k, v]) => { let y = yy(v); if (y < ly + 14) y = ly + 14; ly = y; return `<text x="${W - pr + 6}" y="${y + 4}" fill="${RM[k].c}" font-size="11.5" font-weight="700">${k === 'SPY' ? 'S&P' : k === 'QQQ' ? 'NDX' : k} ${fmt(v, 0)}</text>`; }).join('');
  box.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="모델과 지수 성장 비교">
    ${ticks.map(v => `<line x1="${pl}" x2="${W - pr}" y1="${yy(v)}" y2="${yy(v)}" stroke="#dde4e7"/><text x="${pl - 6}" y="${yy(v) + 4}" text-anchor="end" font-size="11" fill="#5b6b75">${fmt(v, 0)}</text>`).join('')}
    ${xt.map(([d, i]) => `<text x="${xx(i)}" y="${H - 6}" text-anchor="middle" font-size="11" fill="#5b6b75">${mode === 'hist' ? d.slice(0, 4) : sdate(d)}</text>`).join('')}
    ${keys.map(k => S[k] ? `<polyline fill="none" stroke="${RM[k].c}" stroke-width="${k.length > 3 ? 2.2 : 1.4}" ${k === 'QQQ' ? 'stroke-dasharray="5 4"' : ''} opacity="${k.length > 3 ? 1 : .7}" points="${S[k].map((v, i) => xx(i).toFixed(1) + ',' + yy(v).toFixed(1)).join(' ')}"/>` : '').join('')}
    ${lab}</svg>`;
}
async function showModel() {
  const el = $('#v-model');
  try { await loadRM(); } catch (e) { el.innerHTML = '<div class="empty">모델 파일을 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'; return; }
  const {today: T, live: L, hist: Hh, led} = D.rm, P = T.portfolios, ks = Object.keys(P), s = T.signals || {};
  const cg = (a, b) => (a / b) ** (1 / ((Hh ? Hh.dates.length - 1 : 12) / 12)) - 1;
  const hv = k => { if (!Hh) return null; const v = Hh[k]; let pk = 0, dd = 0; v.forEach(x => { pk = Math.max(pk, x); dd = Math.max(dd, 1 - x / pk); }); return [cg(v[v.length - 1], v[0]), dd]; };
  const lr = k => { const n = L ? (L.nav[k] || L.bench[k]) : null; return n ? n[n.length - 1] / n[0] - 1 : null; };
  const rows = (led || '').trim().split('\n').slice(1).map(r => r.split(',')).filter(r => r.length >= 7);
  const days = [...new Set(rows.map(r => r[0]))].sort().reverse().slice(0, 15);
  const hcell = (d, k) => { const r = rows.find(x => x[0] === d && x[1] === k); return r ? r[4].split(' ').filter(Boolean).map(x => { const [t, w] = x.split(':'); return `${esc(t)} ${fmt(w * 100, 0)}%`; }).join(' · ') : '–'; };
  const hold = (d, k) => { const r = d && rows.find(x => x[0] === d && x[1] === k); return r ? Object.fromEntries(r[4].split(' ').filter(Boolean).map(x => { const [t, w] = x.split(':'); return [t, +w * 100]; })) : null; };
  const hchips = (d, prev, k) => { const a = hold(d, k) || {}, b = prev ? hold(prev, k) : null; const ch = [];
    Object.entries(a).sort((x, y) => y[1] - x[1]).forEach(([t, w]) => { const o = b ? b[t] : w; const cl = b == null || Math.abs(w - (o || 0)) < 0.5 ? '' : o == null ? 'up' : w > o ? 'up' : 'down';
      ch.push(`<span class="${cl}">${cl === 'up' ? (o == null ? '▲ 새로 ' : '▲ ') : cl === 'down' ? '▼ ' : ''}${esc(t)} ${fmt(w, 0)}%</span>`); });
    if (b) Object.keys(b).filter(t => !(t in a)).forEach(t => ch.push(`<span class="down">▼ 뺌 ${esc(t)}</span>`));
    return `<div class="ae-chg">${ch.join('') || '–'}</div>`; };
  const out = ks.filter(k => P[k].exposure < .05);
  const navOf = k => L ? (L.nav[k] || L.bench[k]) : null, mddOf = n => { let pk = 0, dd = 0; (n || []).forEach(x => { pk = Math.max(pk, x); dd = Math.max(dd, 1 - x / pk); }); return dd * 100; };
  const nm = k => k === 'SPY' ? 'S&amp;P 500' : k === 'QQQ' ? '나스닥 100' : k;
  el.innerHTML = `
    <h1 class="mt">세 모델 포트폴리오</h1>
    <p class="note read">${L ? kdate(L.start) : ''} 미국 종가에 세 모델과 S&amp;P 500·나스닥 100을 모두 10만 달러로 놓고 시작했다. 미국 장이 끝나면 서버가 규칙대로 다음 장 비중을 정하고, 평가는 실제 ETF 수익률로 코드가 한다. ${out.length === 3 ? '오늘은 세 모델 모두 방어 중이다 — 추세가 살아날 때까지 국채에서 기다린다.' : out.length ? `${out.join('·')}는 방어 중, ${ks.filter(k => !out.includes(k)).join('·')}는 시장에 들어가 있다.` : '세 모델 모두 시장에 들어가 있다.'} 투자 권유가 아니다.</p>
    <div class="donuts3">${ks.map(k => { const rows = Object.entries(P[k].holdings || {}).sort((x, y) => y[1] - x[1]).map(([t, w]) => ({t, plan: w * 100})), color = {}; rows.forEach(x => color[x.t] = RH[x.t] || '#5b6b75');
      return `<div style="--c:${RM[k].c}"><h3>${k}<small>${RM[k].ko}</small></h3>${donut(rows, color)}<ul>${rows.slice(0, 5).map(x => `<li><span><i class="dot" style="background:${color[x.t]}"></i><b>${esc(x.t)}</b></span><span class="num">${fmt(x.plan, 0)}%</span></li>`).join('')}</ul></div>`; }).join('')}</div>
    <h2 class="sec">무엇을 보고, 언제 바꾸나 <small>모델 이름을 누르면 전략이 펼쳐진다</small></h2>
    <div class="ae-hs rm-sw">${ks.map(k => `<button data-k="${k}" aria-pressed="false" style="border-color:${RM[k].c}">${k}<small>${RM[k].ko}</small></button>`).join('')}</div>
    ${ks.map(k => `<div class="rm-why" data-k="${k}" hidden style="--c:${RM[k].c}"><h3>${k} · ${RM[k].ko} <small>목표 연 ${fmt(P[k].target * 100, 0)}% · 최대 낙폭 −${fmt(P[k].cap * 100, 0)}%</small></h3><ul class="reasons">
      <li><b>무엇을 사나</b> ${esc(P[k].logic)}</li>
      <li><b>언제 바꾸나</b> ${rmTrig(k, s)}.</li>
      <li><b>낙폭 방어</b> 규칙 고점 대비 −${fmt(P[k].cap * P[k].warn * 100, 1)}%에서 노출 절반, −${fmt(P[k].cap * P[k].stop * 100, 1)}%에서 ${k === 'Keel' ? '주식 0%' : '노출 4분의 1'}. 추세가 20거래일 이어지면 풀고 고점을 다시 잡는다. 지금 단계 <b>${esc(P[k].stage)}</b>(고점 대비 −${fmt(P[k].model_drawdown * 100, 1)}%).</li>
      <li><b>검증(2007~)</b> 연 ${fmt(P[k].validation.oos[0] * 100, 1)}% · 최대 낙폭 −${fmt(P[k].validation.oos[1] * 100, 1)}%, 최근 10년 연 ${fmt(P[k].validation.ten[0] * 100, 1)}%</li></ul></div>`).join('')}
        <h2 class="sec">기간별 성적 <small>1개월부터 지수와 같은 기간으로 비교 · 실전 기록</small></h2>
    <table class="board num"><thead><tr><th>이름</th>${PER.map(([k, n]) => `<th class="${k === '1Y' ? 'opt' : ''}">${n}</th>`).join('')}</tr></thead><tbody>
      ${ks.map(k => { const pr = P[k].periods || {}, bn = (P[k].validation || {}).bench || 'SPY';
        return `<tr><td><i class="dot" style="background:${RM[k].c}"></i><b>${k}</b><small> · ${bn === 'SPY' ? 'S&amp;P' : '나스닥'}과 비교</small></td>${PER.map(([q]) => { const x = pr[q]; if (!x) return '<td>–</td>'; const g = (x.m - x[bn]) * 100;
          return `<td class="${q === '1Y' ? 'opt' : ''}"><b class="${cls(x.m)}">${pct(x.m * 100)}</b><small class="${cls(g)}"> ${(g > 0 ? '+' : g < 0 ? '−' : '') + Math.abs(g).toFixed(2)}%p</small></td>`; }).join('')}</tr>`; }).join('')}
      ${['SPY', 'QQQ'].map(b => `<tr><td><i class="dot" style="background:${RM[b].c}"></i><b>${nm(b)}</b></td>${PER.map(([q]) => { const x = (P[ks[0]].periods || {})[q]; return `<td class="${q === '1Y' ? 'opt' : ''} ${x ? cls(x[b]) : ''}">${x ? pct(x[b] * 100) : '–'}</td>`; }).join('')}</tr>`).join('')}
    </tbody></table>
    <p class="note">${(() => { const d = ((P[ks[0]].periods || {})['1M'] || {}).days || 0; return d < 21 ? `실전이 ${L ? kdate(L.start) : ''} 시작이라 1개월이 차기 전(지금 ${d}거래일)에는 시작 이후 성적이다. ` : ''; })()}%p는 비교 지수보다 낫거나(+) 뒤진(−) 정도. 2007년부터 검증하면 ${ks.map(k => { const v = P[k].validation || {}; return `${k}${k === 'Keel' ? '은' : '는'} ${v.bench === 'QQQ' ? '나스닥을' : 'S&amp;P를'} 이긴 달이 ${fmt((v.mwin || 0) * 100, 0)}%, 열 달에 한 번은 ${fmt(Math.abs((v.mp10 || 0) * 100), 1)}%p 넘게 뒤졌다`; }).join(' · ')}. 추세가 꺾이면 현금으로 피했다가 늦게 돌아오는 구조라 반등 초반 한두 달은 지수에 뒤지기 쉽다. 그 범위보다 크게 <b>3달 연속</b> 뒤지면 분기를 기다리지 않고 설정을 다시 고른다.${(() => { const M = T.monthly || {}, ms = Object.keys(M).sort().slice(-3); return ms.length ? ' 최근 월 성적(비교 지수 대비): ' + ms.map(m => `${m.slice(5)}월 ` + ks.map(k => { const x = M[m][k]; return x ? `${k} ${(x.gap > 0 ? '+' : x.gap < 0 ? '−' : '') + Math.abs(x.gap * 100).toFixed(1)}%p${x.out_band ? '(범위 밖)' : ''}` : ''; }).join(', ')).join(' / ') : ''; })()}</p>
    <h2 class="sec">지수와 수익률 비교 <small>같은 날 10만 달러에서 출발 · 검증은 2007년부터 모의</small></h2>
    <table class="board num"><thead><tr><th>이름</th><th>총자산</th><th>누적</th><th class="opt">최대 낙폭</th><th class="opt">주식 비중</th><th>2007~ 연수익</th><th class="opt">2007~ 최대 낙폭</th></tr></thead><tbody>
      ${ks.concat(['SPY', 'QQQ']).map(k => { const n = navOf(k), r = n ? (n[n.length - 1] / n[0] - 1) * 100 : null, p = P[k], h = p ? [p.validation.oos[0], p.validation.oos[1]] : hv(k);
        return `<tr><td><i class="dot" style="background:${RM[k].c}"></i><b>${nm(k)}</b></td><td>${n ? usd(n[n.length - 1] * 1000) : '–'}</td><td class="${cls(r)}"><b>${pct(r)}</b></td><td class="opt">${n ? pct(-mddOf(n)) : '–'}</td><td class="opt">${p ? fmt(p.exposure * 100, 0) + '%' : '100%'}</td>
        <td>${h ? fmt(h[0] * 100, 1) + '%' : '–'}${p ? ` <small>/ 목표 ${fmt(p.target * 100, 0)}%</small>` : ''}</td><td class="opt">${h ? '−' + fmt(h[1] * 100, 1) + '%' : '–'}${p ? ` <small>/ 한도 −${fmt(p.cap * 100, 0)}%</small>` : ''}</td></tr>`; }).join('')}
    </tbody></table>
    <h2 class="sec">보유 변화 <small>미국 장 마감 기준 다음 장 비중 · 최근이 위 · ▲ 새로·늘림 ▼ 줄임·뺌</small></h2>
    <div class="rm-hv2">${days.map((d, i) => `<div class="rm-day"><div class="rm-date num">${sdate(d)}</div>${ks.map(k => `<div class="rm-cell" style="--c:${RM[k].c}"><b>${k}</b>${hchips(d, days[i + 1], k)}</div>`).join('')}</div>`).join('') || '<p class="note">기록이 쌓이는 중이다.</p>'}</div>
    <h2 class="sec">수익률 비교 그래프 <small>세 모델과 S&amp;P 500·나스닥 100 · 실전 / 2007년부터 검증</small></h2>
    <div class="chartbox"><div class="ctl"><div class="legend">${['Keel', 'Alpha', 'Spinnaker', 'SPY', 'QQQ'].map(k => `<span><i style="background:${k === 'QQQ' ? 'repeating-linear-gradient(90deg,#3d4f5c 0 7px,transparent 7px 11px)' : RM[k].c};${k.length > 3 ? '' : 'opacity:.55'}"></i>${nm(k)}</span>`).join('')}</div>
      <div class="rng">${[['live', '실전'], ['hist', '검증 2007~']].map(([k, nn]) => `<button data-rm="${k}" aria-pressed="${(D.rmMode || 'live') === k}">${nn}</button>`).join('')}</div></div>
      <div id="rm-ch"></div>
      <p class="note" style="margin:6px 0 0" id="rm-chn"></p></div>
    <details class="fold"><summary>스스로 고쳐 나가는 법과 설정 변경 기록</summary><div class="in" data-g><ul>
      <li><b>매일</b> 미국 장이 끝나면 서버(06:20)가 세 규칙으로 다음 장 비중과 낙폭 단계를 정하고 실전 기록에 적는다. 낙폭 방어가 언제나 먼저다.</li>
      <li><b>분기마다</b> 모델마다 후보 설정을 그날까지의 자료로 다시 채점해, 낙폭 한도의 85%를 넘는 후보는 빼고 지금보다 연수익이 1%p 넘게 나을 때만 바꾼다.</li>
      <li><b>반기마다</b> 1·7월에 실전 수익과 낙폭 사용률을 목표와 견줘 보고한다. 규칙의 범위를 넓히는 일은 검증을 통과하고 선생님 승인을 받은 뒤에만 한다.</li></ul>
      ${(T.changes || []).length ? `<h4>설정 변경 기록</h4><ul>${T.changes.slice().reverse().map(c => `<li>${sdate(c.date)} ${esc(c.portfolio)} — ${esc(c.why)}</li>`).join('')}</ul>` : ''}</div></details>
    <details class="fold"><summary>체결 방식</summary><div class="in" data-g><ul><li>미국 종가로 신호를 보고 다음 장 비중을 정한다. 실전 추적은 그 비중에 다음 날 실제 ETF 수익률을 곱하고, 바뀐 비중만큼 0.05%를 비용으로 뺀다.</li><li>Spinnaker만 레버리지 ETF(TQQQ)를 쓴다. Keel·Alpha는 레버리지·인버스를 쓰지 않는다.</li><li>12/1까지 협의체가 굴리던 옛 모델 둘(Alpha·Keel)의 기록은 저장소 core/model/에 그대로 남아 있다.</li></ul></div></details>`;
  const note = () => { $('#rm-chn').textContent = (D.rmMode || 'live') === 'hist' ? '로그 눈금 · 2007년 첫 거래일 100 · 분기마다 설정을 다시 고르며 굴린 모의 성과(비용 반영)' : (L && L.dates.length < 4 ? '실전은 이제 시작했다. 거래일이 쌓이면 선이 길어진다.' : '12/1 종가 100 · 실제 ETF 수익률로 매일 덧붙인다'); };
  el.querySelectorAll('[data-rm]').forEach(b => b.onclick = () => { D.rmMode = b.dataset.rm; el.querySelectorAll('[data-rm]').forEach(x => x.setAttribute('aria-pressed', x === b)); rmChart(); note(); });
  el.querySelectorAll('.rm-sw button').forEach(b => b.onclick = () => { const on = b.getAttribute('aria-pressed') !== 'true';
    el.querySelectorAll('.rm-sw button').forEach(x => x.setAttribute('aria-pressed', on && x === b));
    el.querySelectorAll('.rm-why').forEach(w => w.hidden = !(on && w.dataset.k === b.dataset.k)); });
  rmChart(); note(); gloss(el);
}
const AE_P = {'1w': '1주', '1m': '1개월', '3m': '3개월', '6m': '6개월', 'ytd': 'YTD', 'max': '200일'};  // YTD 12/2 20:38 선생님
const AE_ST = {bench: 'spx', per: '3m', house: null, etf: null};
const AE_WD = d => d ? `${sdate(d)}(${'일월화수목금토'[new Date(d + 'T12:00:00+09:00').getDay()]})` : '–';
// 12/2 20:35 선생님 "늦음·잘못 계산함 같은 말은 빼고 반영 개수만 30/38처럼, 100%면 아무것도 쓰지 말 것" — 기준일은 가장 최근 보유일 하나만
const aeHoldDay = b => b.asof ? AE_WD(b.asof) : b.asof_range ? AE_WD(b.asof_range[1]) : '–';
const aeNote = s => String(s || '').replace(/\(운용사 홈페이지[^)]*\)/g, '').replace(/[^·]*하루 늦[^·]*·?/g, '').replace(/\s+·\s+·/g, ' ·');
const aePriceDay = b => AE_WD(b.price_asof || ((b.bench || {}).spx || {ret: {}}).ret.asof);
async function loadAE() { D.ae = D.ae || await get('../core/etf/board.json'); return D.ae; }
// O-etf-6(12/3 선생님 "키움 API를 서버에서"): NAV·괴리율(키움 REST ka40003) — 없으면 null, 화면에 아무것도 안 그림
let AE_NAV = null;
async function loadNAV() { if (!('nav' in D)) D.nav = await get('../core/etf/nav.json').catch(() => null); return D.nav; }
const aeDisp = v => v == null ? '–' : `${v > 0 ? '+' : v < 0 ? '−' : ''}${fmt(Math.abs(v), 2)}%`;
function aeNavLine(e) {
  const n = AE_NAV && AE_NAV.etfs && AE_NAV.etfs[e.code];
  if (!n || n.disp == null) return '';
  return `<p class="ae-nav">괴리율 <b class="${n.disp > 0 ? 'up' : n.disp < 0 ? 'down' : ''}">${aeDisp(n.disp)}</b> · NAV ${n.nav != null ? fmt(n.nav, 0) + '원' : '–'} · 종가 ${n.close != null ? fmt(n.close, 0) + '원' : '–'} <small>(${AE_WD(n.d)} · +면 NAV보다 비싸게, −면 싸게 거래됨)</small></p>`;
}
function aeNavBox(b) {
  const N = AE_NAV && AE_NAV.etfs; if (!N) return '';
  const rows = b.etfs.map(e => [e, N[e.code]]).filter(([, n]) => n && n.disp != null);
  if (!rows.length) return '';
  const hi = rows.filter(([, n]) => n.disp > 0).sort((x, y) => y[1].disp - x[1].disp).slice(0, 3);
  const lo = rows.filter(([, n]) => n.disp < 0).sort((x, y) => x[1].disp - y[1].disp).slice(0, 3);
  const ol = arr => arr.length ? `<ol>${arr.map(([e, n]) => `<li><span title="${esc(e.name)}">${esc(e.name)}</span><b>${aeDisp(n.disp)}</b></li>`).join('')}</ol>` : '<div class="none">없음</div>';
  return `<h2 class="sec">NAV와 장 가격 <small>${AE_WD(AE_NAV.asof)} 종가 · 키움증권</small></h2><div class="ae-nv"><div class="hi"><h3>▲ NAV보다 비싸게 거래된 ETF</h3>${ol(hi)}</div><div class="lo"><h3>▼ NAV보다 싸게 거래된 ETF</h3>${ol(lo)}</div></div><p class="note">괴리율 = (그날 종가 ÷ NAV − 1) — +는 NAV보다 비싸게, −는 싸게 거래됐다는 뜻. 투자 권유가 아니다.</p>`;
}
// 지난 호 Active ETF(12/2 20:36 선생님 "지난 호를 바꾸면 그대로 Active ETF 칸에 남게") — core/etf/hist/<그날>.json
async function loadAEday(d) {
  if (!d) return loadAE();
  D.aeH = D.aeH || {};
  if (!(d in D.aeH)) D.aeH[d] = await get(`../core/etf/hist/${d}.json`).catch(() => null);
  return D.aeH[d];
}
const aeB = (e, b, k, bk = AE_ST.bench) => k === 'max' && e.ret && e.ret.bmax && e.ret.bmax[bk] != null ? e.ret.bmax[bk]
  : k === 'ytd' && e.ret && e.ret.bytd && e.ret.bytd[bk] != null ? e.ret.bytd[bk] : ((b.bench[bk] || {}).ret || {})[k];
const aeBs = (e, b, k) => Object.keys(b.bench).map(bk => { const v = aeB(e, b, k, bk); return `${esc(b.bench[bk].name)} ${v == null ? '–' : (v > 0 ? '+' : '') + fmt(v, 1).replace('-', '−') + '%'}`; }).join('<br>');  // 12/2 선생님: ETF별 수익률에 S&P500·나스닥100 둘 다
const aePct = (v, d = 1) => v == null ? '–' : `<span class="${v > 0 ? 'up' : v < 0 ? 'down' : ''}">${v > 0 ? '+' : ''}${fmt(v, d).replace('-', '−')}%</span>`;
function aeAgg(etfs) {
  const m = {};
  etfs.forEach(e => e.top.forEach(([t, nm, w]) => { const r = m[t] = m[t] || {t, nm, c: 0, s: 0}; r.c++; r.s += w; }));
  const n = Math.max(1, etfs.length);
  return Object.values(m).map(r => [r.t, r.nm, r.c, r.s / n]).sort((a, b) => b[2] - a[2] || b[3] - a[3]);
}
// 회사 이름은 첫 화면·겹창이 같은 짧은 이름을 쓴다(줄이 바뀌어 칸 높이가 달라지지 않게)
const aeNm = (nm, t) => String(nm || '').replace(/^BANK OF NY MELLON.*/i, '뱅크오브뉴욕멜론').replace(/\((페이스북|ADR)\)|\s*(인터내셔널|홀딩스|테크놀로지스?|플랫폼스|닷컴)\s*/g, ' ').trim() || t;
function aeBars(rows, n, by) {
  const max = Math.max(...rows.map(r => by === 'w' ? r[3] : r[2]), 1e-9);
  return `<div class="ae-bars" data-textfit="off">${rows.map((r, i) => `<div class="ae-bar"><span class="r">${i + 1}</span><span class="t">${esc(r[0])}</span><span class="nm">${esc(aeNm(r[1], r[0]))}</span><span class="g"><i style="width:${((by === 'w' ? r[3] : r[2]) / max * 100).toFixed(1)}%"></i></span><span class="v">${by === 'w' ? fmt(r[3], 2) + '%' : r[2] + '/' + n}<small>${by === 'w' ? r[2] + '개 보유' : '평균 ' + fmt(r[3], 2) + '%'}</small></span></div>`).join('')}</div>`;
}
function aeFlow(b) {
  const any = b.etfs.some(e => e.chg && e.chg.since);
  const ins = b.flow.filter(f => f.new + f.buy > 0).sort((x, y) => (y.new + y.buy) - (x.new + x.buy)).slice(0, 14);
  const outs = b.flow.filter(f => f.sell + f.out > 0).sort((x, y) => (y.sell + y.out) - (x.sell + x.out)).slice(0, 14);
  const li = (arr, k1, k2) => arr.length ? `<ul>${arr.map(f => `<li title="${esc(f.name)}">${esc(f.t)}<small>${f[k1] ? '새로 ' + f[k1] : ''}${f[k1] && f[k2] ? ' · ' : ''}${f[k2] ? (k2 === 'buy' ? '늘림 ' : '뺌 ') + f[k2] : ''}</small></li>`).join('')}</ul>` : '<div class="none">없음</div>';
  if (!any) return `<p class="note">ETF마다 바로 앞 보유일과 비교한다. 비교할 지난 보유가 아직 없다 — 첫 비교는 다음 보유가 들어오는 저녁(평일 20:45)부터 실린다.</p>`;
  return `<div class="ae-io"><div class="in"><h3>▲ 보유량 늘어남 (새로 편입·수량 증가)</h3>${li(ins, 'new', 'buy')}</div><div class="out"><h3>▼ 보유량 줄어듦 (편출·수량 감소)</h3>${li(outs.map(f => ({...f, x: f.sell})), 'sell', 'out').replace(/새로 /g, '줄임 ')}</div></div><p class="note">숫자는 그렇게 움직인 ETF 개수. 공시된 보유 수량이 2% 넘게 바뀐 것만 셌다(비중은 주가 따라 변해서). 보유량은 실제 매매뿐 아니라 ETF 설정·환매(자금 유출입)나 주식분할로도 바뀌므로 '샀다·팔았다'로 단정하지 않는다. 같은 종목이 양쪽에 함께 나오면 어떤 ETF는 늘리고 다른 ETF는 줄였다는 뜻이다.</p>`;
}
// 12/4 선생님 "개별 ETF 누르면 종목의 국가별 구성비율을 원형 그래프로" — 판(board.json)은 미국 상장 종목만 가지므로
// 미국 상장분은 회사 본사 나라로 나누고(ADR·캐나다 등), 100%에서 모자란 몫은 '미국 밖 상장·현금'으로 둔다.
const AE_CTRY = (() => { const m = {}, g = {
  '대만': 'TSM ASX', '한국': 'SKHY', '일본': 'MFG MUFG SMFG SONY TAK TM', '중국': 'BABA BIDU BILI JD LI NIO NTES PDD TAL TME XPEV ZLAB LEGN WRD PONY ONC SY',
  '네덜란드': 'ASML NXPI ING NBIS ARGX QURE', '영국': 'ARM AZN BCS BP BTI DEO GSK HSBC LYG NGG NWG RELX SHEL UL RIO ARQQ AU',
  '캐나다': 'AEM B BMO BN BNS CCJ CLS CM CNI CNQ CP ENB FNV MFC PBA RY SHOP SU TD TRP WPM MDA HUT BTQ IMAX XNDU',
  '덴마크': 'NVO GMAB ASND', '독일': 'SAP DB BNTX', '프랑스': 'SNY TTE', '스위스': 'NVS UBS ONON', '아일랜드': 'ICLR JAZZ ALKS',
  '인도': 'HDB IBN', '스페인': 'BBVA', '칠레': 'BSAC', '벨기에': 'BUD', '이탈리아': 'E', '핀란드': 'NOK', '스웨덴': 'SPOT',
  '호주': 'BHP', '이스라엘': 'TEVA TSEM', '싱가포르': 'SE JOYY', '노르웨이': 'FLNG', '우루과이': 'MELI', '브라질': 'NU VINP'};
  Object.entries(g).forEach(([c, ts]) => ts.split(' ').forEach(t => m[t] = c)); return m; })();
const AE_CC = ['#14232e', '#9c7a2b', '#3f7f6e', '#a5523d', '#6b5ca5', '#7d8a92'], AE_REST = '#cfd8dc';
// O-etf-나라비중(12/8): board의 e.country = 미국 상장이 아닌 보유의 나라별 비중(운용사 PDF 전체 보유 — ISIN·거래소 꼬리). 있으면 회색 칸을 이것으로 나눈다.
const AE_CN = {KR: '한국', JP: '일본', TW: '대만', CN: '중국', HK: '홍콩', NL: '네덜란드', DE: '독일', GB: '영국', FR: '프랑스', CH: '스위스', CA: '캐나다',
  DK: '덴마크', IE: '아일랜드', IN: '인도', AU: '호주', SE: '스웨덴', IT: '이탈리아', ES: '스페인', IL: '이스라엘', SG: '싱가포르', BE: '벨기에', FI: '핀란드',
  NO: '노르웨이', BR: '브라질', KY: '케이맨', BM: '버뮤다', LU: '룩셈부르크', US: '미국', CASH: '현금', ETC: '선물·채권 등', '?': '확인 안 됨'};
const AE_NOTCTRY = new Set(['현금', '선물·채권 등', '확인 안 됨']);
function aeCtry(e) {
  const f = {}; let tot = 0;
  (e.top || []).forEach(([t, , w]) => { const c = AE_CTRY[t] || '미국'; f[c] = (f[c] || 0) + w; tot += w; });
  const src = e.country && typeof e.country === 'object' ? e.country : null, other = {};
  if (src) Object.entries(src).forEach(([k, w]) => { const n = AE_CN[k] || k; if (+w > 0) other[n] = (other[n] || 0) + +w; });
  if (!tot) return '';
  if (src) {   // 나라는 나라끼리 합치고, 현금·선물·확인 안 됨은 맨 끝 회색 칸들로
    Object.entries(other).forEach(([n, w]) => { if (!AE_NOTCTRY.has(n)) { f[n] = (f[n] || 0) + w; tot += w; } });
  }
  const us = f['미국'] || 0; delete f['미국'];
  let fo = Object.entries(f).sort((x, y) => y[1] - x[1]);
  if (fo.length > 4) fo = [...fo.slice(0, 3), ['그 밖 나라', fo.slice(3).reduce((a, x) => a + x[1], 0)]];
  const rows = [['미국', us], ...fo].filter(r => r[1] > 0).map((r, i) => [...r, AE_CC[i] || AE_CC[5]]);
  if (src) {
    const tail = ['현금', '선물·채권 등', '확인 안 됨'].map(n => [n, other[n] || 0]).filter(r => r[1] >= 0.5);
    tail.forEach(([n, w], i) => rows.push([n, w, ['#dfe6e9', '#cfd8dc', '#b0bec5'][i] || AE_REST]));
  } else {
    const rest = Math.max(0, 100 - tot);
    if (rest >= 0.5) rows.push(['미국 밖 상장·현금', rest, AE_REST]);
  }
  const left = 100 - rows.reduce((a, r) => a + r[1], 0); if (left >= .5) rows.push(['그 밖', left, '#cfd8dc']);   // 다 더해 100이 되게
  const sum = rows.reduce((a, r) => a + r[1], 0) || 1;
  let acc = 0;
  const grad = rows.map(([, w, c]) => { const a = acc; acc += w / sum * 100; return `${c} ${a.toFixed(2)}% ${acc.toFixed(2)}%`; }).join(',');
  const tip = rows.map(r => `${r[0]} ${fmt(r[1], 1)}%`).join(' · ');
  return `<div class="ae-cty" title="${esc(tip)}"><h4>나라별 비중</h4><div class="ae-pie" style="background:conic-gradient(${grad})" role="img" aria-label="${esc(tip)}"><span>미국<b>${fmt(us / sum * 100, 0)}%</b></span></div>
    <ul>${rows.map(([n, w, c]) => `<li><i style="background:${c}"></i><span>${esc(n)}</span><b>${fmt(w, 1)}%</b></li>`).join('')}</ul>
    <p>${src ? '미국 상장 종목은 회사 본사 나라, 그 밖 종목은 운용사 공개 보유(PDF)의 상장 나라 기준.' : '회사 본사 나라 기준. 이 판은 미국에 상장된 종목만 모아서, 한국·일본·유럽 등 현지 상장 종목과 현금은 회색 한 칸으로 묶었다.'}</p></div>`;
}
// O-etf-신규편입(12/8 선생님 "새로 나오면 바로 편입하여 분석") — 최근 30일 안 처음 본 액티브 ETF. 칸이 없거나 비면 아무것도 안 그림
const AE_NEWTAG = e => e && e.new ? `<span class="ae-new" title="${esc(sdate(e.new.first))} 처음 들어옴">NEW</span>` : '';
function aeNewBox(b) {
  const rows = b.newcomers || [];
  if (!rows.length) return '';
  const tk = arr => (arr || []).map(x => `<span title="${esc(x[1])}">${esc(x[0])} ${fmt(x[2], 1)}%</span>`).join('');
  const li = r => r.status === '편입'
    ? `<button class="ae-nw in" data-c="${esc(r.code)}"><div class="h"><b>${esc(r.name)}</b><small>${esc(sdate(r.first))} 처음 · ${r.src === 'site' ? '그날 보유' : '하루 늦은 보유'}</small></div>
       <div class="ae-chg">상위 ${tk(r.top)}</div>
       <p>상위 10개 중 <b>${r.in_common}개</b>가 공통 TOP30${r.peer ? ` · 가장 닮은 ETF <b>${esc(r.peer.name)}</b>(겹친 비중 ${fmt(r.peer.overlap, 0)}%)` : ''}</p>
       ${r.own && r.own.length ? `<div class="ae-chg">다른 ETF엔 없는 종목 ${tk(r.own)}</div>` : ''}</button>`
    : `<div class="ae-nw"><div class="h"><b>${esc(r.name)}</b><small>${esc(sdate(r.first))} 처음 · ${esc(r.status)}${r.why ? ' — ' + esc(r.why) : ''}</small></div></div>`;
  return `<h2 class="sec">새로 들어온 ETF <small>최근 30일 · ${rows.filter(r => r.status === '편입').length}개 편입</small></h2><div class="ae-nws">${rows.map(li).join('')}</div>
    <p class="note">네이버 ETF 목록에서 처음 본 액티브 주식형 ETF. 미국 주식을 담은 것은 그날 바로 판에 넣고(첫날은 비교할 앞날이 없어 보유량 증감은 다음 보유부터), 규칙(커버드콜·재간접·미국 비중 50% 미만)으로 뺀 것은 이유만 적었다.</p>`;
}
/* 늘리고 줄인 종목 — 운용사별·ETF별이 같은 자리·같은 높이로 쓴다. 두 줄을 넘으면 '모두 보기'로 편다.
   rows = [이름, 티커, 덧붙임] / 비교할 앞 보유가 없으면 none에 이유 */
function aeMoves(up, dn, since, none) {
  const col = (c, t, a) => `<div class="${c}"><h4>${t} <b>${none ? '' : a.length + '개'}</b></h4><div class="cs">${none ? `<p>${none}</p>` : a.length ? a.map(x => `<span>${esc(x[0])} <i>${x[1] === x[0] ? '' : esc(x[1])}</i> <b>${x[2]}</b></span>`).join('') : `<p>${sdate(since)}보다 수량을 2% 넘게 ${c === 'up' ? '늘린' : '줄인'} 종목이 없습니다.</p>`}</div></div>`;
  return `<div class="ae-mv" data-textfit="off">${col('up', '▲ 늘린 종목', up)}${col('down', '▼ 줄인 종목', dn)}</div>`;
}
const AE_NOCMP = '견줄 앞 보유가 없어 다음 자료부터 보입니다.';
// 자금이 들고 나며 모든 종목이 같이 움직인 몫을 뺀 값(x[4])을 쓴다
const aeMvs = ch => [
  [...(ch.new || []).map(x => [aeNm(x[1], x[0]), x[0], '새로 담음']), ...(ch.buy || []).map(x => [aeNm(x[1], x[0]), x[0], '+' + fmt(x[4] ?? x[2], 0) + '%'])],
  [...(ch.out || []).map(x => [aeNm(x[1], x[0]), x[0], '모두 뺌']), ...(ch.sell || []).map(x => [aeNm(x[1], x[0]), x[0], '−' + fmt(Math.abs(x[4] ?? x[2]), 0) + '%'])]];
function aeMvHouse(es) {
  const c = es.filter(e => e.chg && e.chg.since), sum = i => { const m = {};
    c.forEach(e => aeMvs(e.chg)[i].forEach(x => { const o = m[x[1]] = m[x[1]] || [x[0], x[1], 0]; o[2]++; }));
    return Object.values(m).sort((x, y) => y[2] - x[2]).map(x => [x[0], x[1], x[2] + '개 ETF']); };
  return aeMoves(sum(0), sum(1), c.length ? c[0].chg.since : null, c.length ? '' : AE_NOCMP);
}
/* 늘고 준 것(12/22 석스님 "액티브 etf탭 클릭하면 바로 보이게") — 개수가 아니라 크기로 순서를 매긴다.
   크기(%p) = 그 ETF 안에서 사거나 판 몫의 비중. 수량 변화에서 자금 유출입 몫을 뺀 값(x[4])에 지금 비중을 곱하므로
   주가가 올라 비중이 저절로 커진 것은 들어가지 않는다. 새로 담음·모두 뺌은 그 비중 그대로. */
function aeTrades(b) {
  const up = {}, dn = {}, add = (o, t, nm, z, kind, pct, e) => { const f = o[t] = o[t] || {t, nm: aeNm(nm, t), z: 0, by: []}; f.z += z; f.by.push({z, kind, pct, e}); };
  b.etfs.forEach(e => { const c = e.chg || {}; if (!c.since) return; const w = {}; e.top.forEach(x => { w[x[0]] = x[2]; });
    (c.new || []).forEach(x => add(up, x[0], x[1], x[2], 'new', null, e)); (c.out || []).forEach(x => add(dn, x[0], x[1], x[2], 'out', null, e));
    [[c.buy, up, 'buy'], [c.sell, dn, 'sell']].forEach(([a, o, k]) => (a || []).forEach(x => { const act = (x[4] ?? x[2]) / 100; add(o, x[0], x[1], Math.abs((w[x[0]] || 0) * act / Math.max(.02, 1 + act)), k, act * 100, e); })); });
  const sort = o => Object.values(o).filter(f => f.z >= .01).map(f => ({...f, by: f.by.sort((x, y) => y.z - x.z)})).sort((x, y) => y.z - x.z);
  return {up: sort(up), dn: sort(dn)};
}
// 긴 이름은 말줄임표 대신 낱말 단위로 줄인다(예: 크라토스 디펜스 앤드 시큐리티 솔루션스 → 크라토스 디펜스)
const aeShort = nm => { const w = String(nm).split(' '); while (w.length > 1 && w.join(' ').length > 14) w.pop(); if (/^(앤드|오브|&)$/.test(w[w.length - 1])) w.pop(); return w.join(' '); };
const AE_KIND = {new: '새로 담음', out: '모두 뺌'};
function aeTrRows(rows, max) {
  return rows.map(f => { const k = f.by[0], solid = f.by.every(x => x.kind === 'new') || f.by.every(x => x.kind === 'out');
    const tag = solid ? AE_KIND[k.kind] : f.by.length > 1 ? `ETF ${f.by.length}개` : `수량 ${k.pct > 0 ? '+' : '−'}${fmt(Math.abs(k.pct), Math.abs(k.pct) < 10 ? 1 : 0)}%`;
    return `<li><button type="button" class="ae-row2" data-c="${esc(k.e.code)}"><span class="a"><b>${esc(aeShort(f.nm))}</b>${f.nm === f.t ? '' : ` <i>${esc(f.t)}</i>`}</span><em class="${solid ? 'on' : ''}">${tag}</em><span class="z num">${fmt(f.z, 2)}<small>%p</small></span><span class="e">${esc(k.e.name.replace(/액티브$/, ''))}${f.by.length > 1 ? ` 외 ${f.by.length - 1}개` : ''}</span><span class="g"><u style="width:${Math.max(1.5, f.z / max * 100).toFixed(1)}%"></u></span></button></li>`; }).join('');
}
function aeEtfCard(e, b) {
  const bn = b.bench[AE_ST.bench] || {}, br = bn.ret || {};
  const r = e.ret || {}, ch = e.chg || {};
  const DAY = {'1w': 7, '1m': 30, '3m': 91, '6m': 182}, age = r.from && r.asof ? (new Date(r.asof) - new Date(r.from)) / 864e5 : null, [up, dn] = aeMvs(ch);
  const no = k => DAY[k] && age != null && age < DAY[k] ? `상장한 지<br>${AE_P[k]}이 안 됐습니다` : '수익률 자료가<br>아직 없습니다';
  return `<div class="ae-etf"><h3>${esc(e.name)} ${AE_NEWTAG(e)}</h3><div class="who">${esc(e.brand || '')} · ${esc(e.house)} · ${e.n}종목 · <b>보유 ${AE_WD(e.asof)}</b>${r.asof ? ' · <b>가격 ' + AE_WD(r.asof) + '</b>' : ''}</div>${aeNavLine(e)}
    <div class="ae-ret">${Object.keys(AE_P).map(k => `<div>${k === 'max' && r.from ? `${sdate(r.from)}부터` : AE_P[k]}<b>${aePct(r[k])}</b><small>${r[k] == null ? no(k) : aeBs(e, b, k)}</small></div>`).join('')}</div>
    ${aeMoves(up, dn, ch.since, ch.since ? '' : AE_NOCMP)}
    <div class="ae-etf-b"><div><h4>많이 담은 종목</h4>${aeBars(e.top.slice(0, 16).map(x => [x[0], x[1], 1, x[2]]), 1, 'w').replace(/1개 보유/g, '')}</div>${aeCtry(e)}</div></div>`;
}
// 시장을 이긴 상품(첫 화면과 겹창이 같이 씀): 수익률과 견줄 지수가 둘 다 있는 것끼리만
function aeBeat(b, k) {
  const ok = b.etfs.filter(e => e.ret && Number.isFinite(e.ret[k]) && Number.isFinite(aeB(e, b, k))), gap = e => e.ret[k] - aeB(e, b, k);
  return {n: ok.length, win: ok.filter(e => gap(e) > 0).sort((x, y) => gap(y) - gap(x))};
}
function aeWin(b) {
  const bn = b.bench[AE_ST.bench], k = AE_ST.per, bv = bn && bn.ret ? bn.ret[k] : null;
  if (bv == null) return `<p class="note">수익률 자료(토스증권 일봉)가 아직 없다 — 서버 etf-board가 돌면 채워진다.</p>`;
  const {n, win} = aeBeat(b, k);
  const rows = aeAgg(win).slice(0, 10);
  return `<p>${AE_P[k]} 동안 ${esc(bn.name)}(${aePct(bv)}${k === 'max' || k === 'ytd' ? ', 올해 상장했거나 200일이 안 된 ETF는 그 ETF 첫날부터 같은 기간으로 비교' : ''})을 이긴 상품 <b>${win.length}개</b> / ${n}개</p>
    <div class="ae-win"><div><div class="ae-lab">이긴 상품: 수익률, 시장과의 차이(%p)</div><div class="ae-list${win.length > 12 ? ' many' : ''}">${win.map(e => `<button class="ae-row" data-c="${esc(e.code)}"><span><b>${esc(e.name)}</b></span><span class="num">${aePct(e.ret[k])}</span><span class="num">${aePct(e.ret[k] - aeB(e, b, k))}</span></button>`).join('') || '<div class="empty" style="padding:12px">없음</div>'}</div></div>
    <div><div class="ae-lab">이긴 상품들이 공통으로 많이 든 것</div>${rows.length ? aeBars(rows, win.length, 'c') : ''}</div></div>`;
}
function aeHouse(b) {
  const h = b.houses.find(x => x.house === AE_ST.house) || b.houses[0];
  if (!h) return '';
  AE_ST.house = h.house;
  const es = b.etfs.filter(e => h.etfs.includes(e.code));
  return `<div class="ae-hs">${b.houses.map(x => `<button data-h="${esc(x.house)}" aria-pressed="${x.house === h.house}">${esc(x.house)}<small>${x.etfs.length}개</small></button>`).join('')}</div>
    ${aeMvHouse(es)}
    <div class="ae-win ae-win-r"><div><div class="ae-lab">${esc(h.house)}${h.company ? ' · ' + esc(h.company) : ''}, ETF ${es.length}개가 많이 담은 종목(평균 비중)</div>${aeBars(h.top.slice(0, 10), es.length, 'w')}</div>
    <div><div class="ae-lab">상품 ${es.length}개 · 수익률 ${AE_P[AE_ST.per]}</div><div class="ae-list">${es.map(e => `<button class="ae-row" data-c="${esc(e.code)}"><span><b>${esc(e.name)}</b><small>${e.n}종목</small></span><span class="num">${(e.ret || {})[AE_ST.per] == null ? '<small>상장한 지 얼마 안 됨</small>' : aePct(e.ret[AE_ST.per])}</span></button>`).join('')}</div></div></div>`;
}
/* ---------- Active ETF 한 쪽 (12/12 석스님 "액티브 ETF도 한 페이지로 스크롤 내리지 않게" — 계획서 1·2절) ----------
   12/12 2차 수정: 2단 — 왼쪽 ① 오늘 늘고 준 것(늘어남|줄어듦 반반, 8+8) ③ NAV와 장 가격(비싸게|싸게 반반) · 새 ETF / 오른쪽 ② 공통 TOP10 · 시장을 이긴 상품 → 아래 [운용사별][ETF별] 단추(겹창에 지금 내용 그대로).
   지난 칸은 모두 남긴다 — 다 못 담는 것(늘고 준 것 전체·이긴 상품 목록·새 ETF 자세히·자료 설명)은 겹창 단추로. */
async function showEtf(day) {
  const el = $('#v-etf');
  let b, past = '';
  try { b = await loadAE(); } catch (err) { el.innerHTML = `<h1 class="ae-h1">액티브 ETF가 지금 담고 있는 것</h1><div class="empty">첫 수집이 끝나면 여기에 채워집니다.</div>`; return; }
  const latestEd = D.eidx && D.eidx.latest;
  if (day && day !== latestEd && day !== (b.updated || '').slice(0, 10)) {
    const h = await loadAEday(day);
    if (h) { b = h; past = `<p class="ae-asof" style="margin-top:-4px"><b>${wd(day)} 호</b>에 실린 판 · <a href="#etf">최신 보기</a></p>`; }
    else past = `<p class="ae-asof" style="margin-top:-4px">${wd(day)} 호의 Active ETF 판은 남아 있지 않아 최신 판을 보여 준다(12/2부터 날마다 쌓임)</p>`;
  }
  D.curEd = day || latestEd;  // 브리프 머리줄 지난 호는 브리프 판 목록이라 여기선 고르지 않음
  AE_NAV = past ? null : await loadNAV();  // 지난 호에는 그날 NAV가 없어 안 보임
  const NEW = new URLSearchParams(location.search).get('etf') === 'new';   // 첫 화면 새 시안 미리보기: /brief/?etf=new#etf
  let ov = '';   // 지금 열린 겹창: house · etf · win · flow · new · note
  // 12/20 석스님 "상품을 보고 나면 뒤로 가기 버튼이 있으면 좋겠어" — 겹창 안에서 옮겨 다닌 자리(겹창·ETF·운용사·스크롤)를 쌓아 두고 '‹ 뒤로'로 하나씩 돌아감
  const back = [];
  const keep = () => { const bx = el.querySelector('.ae1-ovb'); if (ov) back.push({ov, etf: AE_ST.etf, house: AE_ST.house, top: bx ? bx.scrollTop : 0}); if (back.length > 30) back.shift(); };
  const ovHtml = () => {
    const e = b.etfs.find(x => x.code === AE_ST.etf) || b.etfs[0]; AE_ST.etf = e && e.code;
    const tabs = `<div class="ae1-ovt">${[['house', '운용사별'], ['etf', 'ETF별'], ['win', '시장을 이긴 상품'], ['flow', '늘고 준 것 전체'], ...(NEW ? [['common', '많이 담은 회사']] : []), ...((b.newcomers || []).length ? [['new', '새 ETF']] : []), ['note', '자료 설명']].map(([k, n]) => `<button data-ov="${k}" aria-pressed="${k === ov}">${n}</button>`).join('')}${back.length ? '<button class="bk" aria-label="뒤로 — 좀 전에 보던 것">‹ 뒤로</button>' : ''}<button class="x" aria-label="닫기">닫기</button></div>`;
    const body = ov === 'house' ? aeHouse(b)
      : ov === 'etf' ? `<h2 class="sec">ETF별 <small>목록에서 누르면 바뀐다</small></h2><label class="ae-lab">ETF 고르기 <select id="ae-pick">${b.etfs.map(x => `<option value="${esc(x.code)}" ${x.code === AE_ST.etf ? 'selected' : ''}>${x.new ? '[NEW] ' : ''}${esc(x.name)}</option>`).join('')}</select></label>${e ? aeEtfCard(e, b) : ''}`
      : ov === 'win' ? `<h2 class="sec">시장을 이긴 상품만 <small>무엇을 들고 있나</small></h2><p class="ae-asof">수익률 ${aePriceDay(b)} 종가까지 · 보유 ${aeHoldDay(b)}</p><div class="ae-seg" data-k="bench">${Object.entries(b.bench).map(([k, v]) => `<button data-v="${k}" aria-pressed="${k === AE_ST.bench}">${esc(v.name)} 기준</button>`).join('')}</div><div class="ae-seg" data-k="per">${Object.entries(AE_P).map(([k, v]) => `<button data-v="${k}" aria-pressed="${k === AE_ST.per}">${v}</button>`).join('')}</div>${aeWin(b)}`
      : ov === 'flow' && NEW ? (() => { const T = aeTrades(b), mx = Math.max(.01, ...[...T.up, ...T.dn].map(f => f.z)); return `<div class="ae-t2 all"><section class="up"><h2>▲ 늘린 종목 <small>${T.up.length}개</small></h2><ul data-textfit="off">${aeTrRows(T.up, mx)}</ul></section><section class="down"><h2>▼ 줄인 종목 <small>${T.dn.length}개</small></h2><ul data-textfit="off">${aeTrRows(T.dn, mx)}</ul></section></div>`; })()
      : ov === 'common' ? `<div class="ae-lab">막대는 평균 비중, 숫자는 담은 ETF의 수</div><div class="ae-cm">${aeBars(b.common.slice(0, 30), b.n_etfs, 'w')}</div>`
      : ov === 'flow' ? `<h2 class="sec">보유량 늘어난 것 · 줄어든 것</h2><p class="ae-asof">ETF마다 보유 ${aeHoldDay(b)}를 바로 앞 보유일과 비교</p>${aeFlow(b)}`
      : ov === 'new' ? aeNewBox(b)
      : `<h2 class="sec">자료 설명</h2><p class="note">${esc(aeNote(b.note))}</p><p class="note">늘고 준 것: 공시된 보유 수량이 2% 넘게 바뀐 것만 셌다(비중은 주가 따라 변해서). 보유량은 실제 매매뿐 아니라 ETF 설정·환매(자금 유출입)나 주식분할로도 바뀌므로 '샀다·팔았다'로 단정하지 않는다. 같은 종목이 양쪽에 함께 나오면 어떤 ETF는 늘리고 다른 ETF는 줄였다는 뜻이다.</p><p class="note">NAV와 장 가격: 괴리율 = (그날 종가 ÷ NAV − 1) — +는 NAV보다 비싸게, −는 싸게 거래됐다는 뜻(키움증권 REST). 투자 권유가 아니다.</p>`;
    return `<div class="ae1-bx" role="dialog" aria-modal="true">${tabs}<div class="ae1-ovb">${body}</div></div>`;
  };
  const openOv = k => { if (k !== ov || ov === 'etf') keep(); ov = k; D.aeOvTop = 0; draw(); };
  const draw = () => {
    // 12/22 19:06 석스님: 새 디자인과 합침 — 결론 제목 · 많이 담은 순 막대 · 줄인|늘린 마주 막대 · 시장을 이긴 상품. 13F는 섞지 않는다. 겹창(운용사별·ETF별…)은 그대로
    const F = window.BRIEF_FRONT, wx = Math.max(...b.common.slice(0, 12).map(r => r[3] || 0), .1), nmK = r => esc(aeNm(r[1], r[0])), cm = b.common.slice(0, 12);
    const fl = b.flow.map(f => ({...f, up: f.new + f.buy, dn: f.sell + f.out})).filter(f => f.up + f.dn > 0), any = b.etfs.some(x => x.chg && x.chg.since), top = fl.slice().sort((x, y) => Math.max(y.up, y.dn) - Math.max(x.up, x.dn) || (y.up + y.dn) - (x.up + x.dn)).slice(0, 13).sort((x, y) => (y.up - y.dn) - (x.up - x.dn) || y.up - x.up), fm = Math.max(1, ...top.map(f => Math.max(f.up, f.dn)));
    const best = fl.slice().sort((x, y) => (y.up - y.dn) - (x.up - x.dn))[0], worst = fl.slice().sort((x, y) => (y.dn - y.up) - (x.dn - x.up))[0], n1 = f => nmK([f.t, f.name]), tie = (o, s) => fl.filter(f => (f.up - f.dn) * s === (o.up - o.dn) * s).length;
    const ft = !any ? '늘고 준 것' : best && best.up > best.dn && worst && worst.dn > worst.up && tie(worst, -1) < 2 && tie(best, 1) < 2 ? `${F.josa(n1(best), '은', '는')} 늘리고 ${F.josa(n1(worst), '은', '는')} 줄였습니다` : best && best.up > best.dn && tie(best, 1) < 2 ? `${F.josa(n1(best), '을', '를')} 가장 많이 늘렸습니다` : fl.some(f => f.dn > f.up) ? '늘린 곳보다 줄인 곳이 많았습니다' : fl.length ? '늘린 곳과 줄인 곳의 수가 같습니다' : '크게 바뀐 보유가 없습니다';
    const bn = b.bench[AE_ST.bench], k = AE_ST.per, bv = bn && bn.ret ? bn.ret[k] : null, {n: nHas, win} = bv == null ? {n: 0, win: []} : aeBeat(b, k), wc = aeAgg(win).slice(0, 3);
    const NV = AE_NAV && AE_NAV.etfs, nv = NV ? b.etfs.map(x => [x, NV[x.code]]).filter(([, n]) => n && n.disp != null).sort((x, y) => Math.abs(y[1].disp) - Math.abs(x[1].disp)).slice(0, 3) : [], nw = (b.newcomers || []).filter(r => r.status === '편입').slice(0, 3);
    const more = (kk, t) => `<button type="button" class="ae1-more" data-ov="${kk}">${t}</button>`;
    el.innerHTML = `<div class="ae1 nt">
      <div class="nt-hd"><h1>${cm.length ? `한국 액티브 ETF ${b.n_etfs}개 가운데 ${cm[0][2]}개가 ${F.josa(nmK(cm[0]), '을', '를')} 담았습니다` : '한국 액티브 ETF가 담은 미국 주식'}</h1><p>보유 ${aeHoldDay(b)} 장 마감${(b.etfs || []).some(e => e.asof !== b.asof) ? `(${b.etfs.filter(e => e.asof !== b.asof).length}개는 하루 전 자료)` : ''}, 수익률 ${aePriceDay(b)} 종가</p></div>${past}
      <div class="nt-g">
        <section aria-label="많이 담은 회사"><h2>가장 많이 담은 회사</h2><p class="sb">막대는 평균 비중, 숫자는 담은 ETF의 수</p><ol class="nt-t" data-textfit="off">${cm.map((r, i) => `<li title="${esc(r[1])}"><i>${i + 1}</i><b>${nmK(r)}</b><span class="g"><u style="width:${((r[3] || 0) / wx * 100).toFixed(1)}%"></u></span><span class="v num"><small>${fmt(r[3], 1)}%</small> ${r[2]}개</span></li>`).join('')}</ol></section>
        <section aria-label="늘고 준 것"><h2 data-textfit="off">${ft}</h2><p class="sb">바로 앞 보유일보다 수량을 2% 넘게 바꾼 ETF의 수</p>${any && top.length ? `<ul class="nt-f" data-textfit="off"><li class="h"><span class="o">▼ 줄인 곳</span><b></b><span class="n">▲ 늘린 곳</span></li>${top.map(f => `<li title="${esc(f.name)}"><span class="o num">${f.dn ? `${f.dn}<u style="width:${(f.dn / fm * 72).toFixed(0)}%"></u>` : ''}</span><b>${n1(f)}</b><span class="n num">${f.up ? `<u style="width:${(f.up / fm * 72).toFixed(0)}%"></u>${f.up}` : ''}</span></li>`).join('')}</ul>${more('flow', '늘고 준 것 전체')}` : `<p class="note">${any ? '이번에는 수량을 2% 넘게 바꾼 곳이 없습니다.' : '견줄 앞 보유가 아직 없습니다. 다음 보유가 들어오는 평일 저녁부터 실립니다.'}</p>`}</section>
        <div class="nt-r"><section aria-label="시장을 이긴 상품"><h2 data-textfit="off">${bv == null ? '시장을 이긴 상품' : `${AE_P[k]} 동안 시장을 이긴 상품은 ${nHas}개 중 ${win.length}개`}</h2><p class="sb">${bv == null ? '수익률 자료가 아직 없습니다.' : `${esc(bn.name)} ${aePct(bv)}보다 나은 순서${k === 'max' || k === 'ytd' ? '. 늦게 상장한 상품은 같은 기간끼리 견줍니다' : ''}`}</p>
          <div class="ae-seg ae1-seg" data-k="bench">${Object.entries(b.bench).map(([kk, v]) => `<button data-v="${kk}" aria-pressed="${kk === AE_ST.bench}">${esc(v.name)}</button>`).join('')}</div><div class="ae-seg ae1-seg" data-k="per">${Object.entries(AE_P).map(([kk, v]) => `<button data-v="${kk}" aria-pressed="${kk === AE_ST.per}">${v}</button>`).join('')}</div>
          <ul class="nt-n" data-textfit="off">${win.slice(0, innerWidth < 1100 ? 5 : 14).map(x => `<li><button class="ae1-lk" data-c="${esc(x.code)}">${esc(x.name)}</button><b class="num">${aePct(x.ret[k])}</b></li>`).join('')}</ul>${wc.length ? `<p class="sb" style="margin-top:8px">이긴 상품이 함께 많이 담은 곳: ${wc.map(nmK).join(', ')}</p>` : ''}${more('win', '이긴 상품과 담은 회사 모두')}</section>
          ${nv.length || nw.length ? `<section aria-label="값이 벌어진 ETF">${nv.length ? `<h2 data-textfit="off">제값과 가장 벌어진 ETF</h2><p class="sb">${AE_WD(AE_NAV.asof)} 종가가 순자산가치(NAV)보다 비싸면 +, 싸면 −</p><ul class="nt-n" data-textfit="off">${nv.map(([x, n]) => `<li><button class="ae1-lk" data-c="${esc(x.code)}">${esc(x.name)}</button><b class="num ${n.disp > 0 ? 'up' : 'down'}">${aeDisp(n.disp)}</b></li>`).join('')}</ul>` : ''}${nw.length ? `<p class="sb" style="margin-top:8px">새로 들어온 ETF: ${nw.map(r => esc(r.name)).join(', ')}</p>${more('new', '새 ETF 자세히')}` : ''}</section>` : ''}</div>
      </div>
      <div class="ae1-btns"><button data-ov="house">운용사별로 보기</button><button data-ov="etf">ETF 하나씩 보기</button><button class="sub" data-ov="note">자료 설명</button></div>
      ${ov ? `<div class="ae1-ov">${ovHtml()}</div>` : ''}</div>`;
    if (NEW) {
      const T = aeTrades(b), mx = Math.max(.01, ...T.up.slice(0, 12).map(f => f.z), ...T.dn.slice(0, 12).map(f => f.z)), cmp = b.etfs.filter(x => x.chg && x.chg.since), wait = b.etfs.filter(x => !(x.chg && x.chg.since));
      const since = [...new Set(cmp.map(x => x.chg.since))].sort(), u = T.up[0], d = T.dn[0], N2 = innerWidth < 1100 ? 6 : 14;
      const h1 = u && d ? `${F.josa(esc(u.nm), '을', '를')} ${u.by[0].kind === 'new' ? '새로 담고' : '가장 많이 늘리고'}, ${F.josa(esc(d.nm), '을', '를')} ${d.by[0].kind === 'out' ? '모두 뺐습니다' : '가장 많이 줄였습니다'}` : u ? `${F.josa(esc(u.nm), '을', '를')} 가장 많이 늘렸습니다` : d ? `${F.josa(esc(d.nm), '을', '를')} 가장 많이 줄였습니다` : '크게 늘리거나 줄인 종목이 없습니다';
      const side = (c, t, a, w) => `<section class="${c}" aria-label="${t}"><h2 data-textfit="off">${t} <small>${a.length}개</small></h2>${a.length ? `<ul data-textfit="off">${aeTrRows(a.slice(0, N2), mx)}</ul>${more('flow', '모두 보기')}` : `<p class="note">${cmp.length ? `수량을 2% 넘게 ${w} 종목이 없습니다.` : '다음 보유 자료가 들어오면 보입니다.'}</p>`}</section>`;
      el.querySelector('.nt-hd').innerHTML = `<h1>${h1}</h1><p>${aeHoldDay(b)} 보유를 ${since.length ? AE_WD(since[since.length - 1]) + '과' : '앞날과'} 비교한 ETF ${cmp.length}개${wait.length ? `, ${[...new Set(wait.map(x => String(x.brand || x.house).split(' (')[0]))].join('·')} ${wait.length}개는 새 자료가 오면 더함` : ''}</p>`;
      const g = el.querySelector('.nt-g'), nb = nv.length ? `<section><h2 data-textfit="off">제값과 가장 벌어진 ETF</h2><ul class="nt-n" data-textfit="off">${nv.map(([x, n]) => `<li><button class="ae1-lk" data-c="${esc(x.code)}">${esc(x.name.replace(/액티브$/, ''))}</button><b class="num ${n.disp > 0 ? 'up' : 'down'}">${aeDisp(n.disp)}</b></li>`).join('')}</ul></section>` : '';
      g.className = 'ae-t2'; g.innerHTML = side('up', '▲ 늘린 종목', T.up, '늘린') + side('down', '▼ 줄인 종목', T.dn, '줄인')
        + `<div class="r"><section><h2 data-textfit="off">많이 담은 회사</h2><ul class="nt-n" data-textfit="off">${cm.slice(0, innerHeight < 900 && innerWidth >= 1100 ? 4 : 6).map(x => `<li><span><b>${nmK(x)}</b> <i>${x[0] === aeNm(x[1], x[0]) ? '' : esc(x[0])}</i></span><b class="num">ETF ${x[2]}개</b></li>`).join('')}</ul>${more('common', '모두 보기')}</section>`
        + `<section><h2 data-textfit="off">${AE_P[k]} 동안 시장을 이긴 ETF</h2><ul class="nt-n" data-textfit="off">${win.slice(0, innerHeight < 900 && innerWidth >= 1100 ? 4 : 5).map(x => `<li><button class="ae1-lk" data-c="${esc(x.code)}">${esc(x.name.replace(/액티브$/, ''))}</button><b class="num">${aePct(x.ret[k])}</b></li>`).join('')}</ul>${more('win', '모두 보기')}</section>${nb}</div>`;
      g.insertAdjacentHTML('afterend', '<p class="ae-t2n">막대와 숫자(%p)는 사거나 판 몫이 그 ETF에서 차지하는 비중입니다. 주가가 올라 비중이 커진 것은 넣지 않았습니다.</p>');
      const ls = g.querySelectorAll('.up,.down');   // 두 목록은 같은 줄 수로, 칸에 온전히 들어가는 만큼만
      const cut = () => { if (innerWidth < 1100 || !g.isConnected) return; ls.forEach(x => { const q = x.querySelector('ul'); while (q && q.children.length > 3 && x.scrollHeight > x.clientHeight + 1) q.lastElementChild.remove(); }); };
      cut(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(cut);
      el.querySelectorAll('.ae-row2').forEach(x => x.onclick = () => { AE_ST.etf = x.dataset.c; openOv('etf'); });
    }
    // 이긴 상품은 칸에 들어가는 만큼만(나머지는 '모두' 창에)
    const sw = el.querySelector('.nt-r section'), ul = sw && sw.querySelector('.nt-n'), trim = () => { while (sw && innerWidth >= 1100 && ul.isConnected && ul.children.length > 3 && sw.scrollHeight > sw.clientHeight + 1) ul.lastElementChild.remove(); };
    trim(); if (document.fonts && document.fonts.ready) document.fonts.ready.then(trim);
    el.querySelectorAll('.ae-seg').forEach(s => s.onclick = ev => { const x = ev.target.closest('button'); if (!x) return; AE_ST[s.dataset.k] = x.dataset.v; draw(); });
    el.querySelectorAll('[data-ov]').forEach(x => x.onclick = ev => { ev.stopPropagation(); openOv(x.dataset.ov); });
    el.querySelectorAll('.ae-hs button').forEach(x => x.onclick = () => { keep(); AE_ST.house = x.dataset.h; draw(); });
    el.querySelectorAll('.ae1-lk,.ae-nw.in,.ae-row').forEach(x => x.onclick = () => { AE_ST.etf = x.dataset.c; openOv('etf'); });
    el.querySelectorAll('.ae-mv>div').forEach(x => { const cs = x.querySelector('.cs'); if (cs.scrollHeight <= cs.clientHeight + 4) return;
      const m = document.createElement('button'); m.type = 'button'; m.textContent = '모두 보기'; m.setAttribute('aria-expanded', 'false');
      m.onclick = () => { const on = x.parentNode.classList.toggle('all'); x.parentNode.querySelectorAll('button').forEach(z => { z.textContent = on ? '접기' : '모두 보기'; z.setAttribute('aria-expanded', on); }); };
      x.querySelector('h4').append(m); });
    const pk = $('#ae-pick'); if (pk) pk.onchange = () => { keep(); AE_ST.etf = pk.value; D.aeOvTop = 0; draw(); };
    const tb = el.querySelector('.ae1-ovt'), on = tb && tb.querySelector('[aria-pressed=true]'); if (on && tb.scrollWidth > tb.clientWidth) tb.scrollLeft = on.offsetLeft - 14;   // 폰: 지금 탭이 보이게
    const bk = el.querySelector('.ae1-ovt .bk'); if (bk) bk.onclick = ev => { ev.stopPropagation(); const s = back.pop(); if (!s) return; ov = s.ov; AE_ST.etf = s.etf; AE_ST.house = s.house; D.aeOvTop = s.top; D.aeOvK = s.ov; draw(); };
    const o = el.querySelector('.ae1-ov');
    if (o) { o.onclick = ev => { if (ev.target === o || ev.target.closest('.ae1-ovt .x')) { ov = ''; back.length = 0; draw(); } };
      const bx = o.querySelector('.ae1-ovb'); if (bx && D.aeOvTop != null && D.aeOvK === ov) bx.scrollTop = D.aeOvTop;
      if (bx) bx.onscroll = () => { D.aeOvTop = bx.scrollTop; D.aeOvK = ov; }; }
    if (typeof gloss === 'function') gloss(el);
  };
  if (!showEtf.esc) { showEtf.esc = 1; addEventListener('keydown', ev => { if (ev.key === 'Escape' && $('#v-etf .ae1-ov')) { const x = $('#v-etf .ae1-ovt .x'); if (x) x.click(); } }); }
  draw();
}
window.rmChart = rmChart;
window.BRIEF_MODELS = {model: () => showModel(), etf: () => showEtf()};
})();
