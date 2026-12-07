/* 석스 브리프 공통 도구 — desk/index.html에서 떼어 옴(12/7, S1 1절). 전역으로 둔다(app·wind·models·chart가 함께 씀) */
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const get = async (u, text) => { const r = await fetch(u + (u.includes('?') ? '&' : '?') + 't=' + Date.now(), {cache: 'no-store'}); if (!r.ok) throw new Error(u); return text ? r.text() : r.json(); };
const fmt = (x, d = 0) => x == null || isNaN(x) ? '–' : Number(x).toLocaleString('ko-KR', {minimumFractionDigits: d, maximumFractionDigits: d});
const pct = (x, d = 2) => x == null || isNaN(x) ? '–' : (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toFixed(d) + '%';
const cls = x => x > 0 ? 'up' : x < 0 ? 'down' : '';
const usd = x => x == null ? '–' : (x < 0 ? '−$' : '$') + fmt(Math.abs(x), 0);
const kdate = s => { if (!s) return ''; const d = new Date(s + 'T12:00:00'); return `${d.getMonth() + 1}월 ${d.getDate()}일(${'일월화수목금토'[d.getDay()]})`; };
const sdate = s => s ? `${+s.slice(5, 7)}/${+s.slice(8, 10)}` : '';
const MN = {m1: 'Alpha', m2: 'Keel', spy: 'S&P 500', qqq: '나스닥 100'};
const MC = {m1: '#9c7a2b', m2: '#1f6f6a', spy: '#7a8992', qqq: '#3d4f5c'};
const PALETTE = ['#14232e', '#1f6f6a', '#9c7a2b', '#3e7cb1', '#7a5c3a', '#4f8a5b', '#8a4f6e', '#b0673a', '#6d6fa8', '#5b6b75'];
const CASHLIKE = ['SGOV', 'BIL', 'SHY'];
const NAMES = {SGOV: '초단기 미국 국채 ETF', QQQ: '나스닥 100 ETF', SPY: 'S&P 500 ETF', XLV: '헬스케어 업종 ETF', XLP: '필수소비재 업종 ETF', BIL: '초단기 국채 ETF', SHY: '단기 국채 ETF', GLD: '금 ETF', SMH: '반도체 ETF', XLE: '에너지 업종 ETF'};
const D = {};

/* ---------- 어려운 낱말 풀이: 누르면 설명 ---------- */
const GLOSS = {
  'SGOV': '만기 1년 안쪽 미국 국채에 투자하는 ETF. 값이 거의 안 움직이고 이자가 붙어서, 모델에서는 "현금처럼 쉬어 두는 곳"으로 쓴다.',
  'QQQ': '나스닥 100 지수(미국 기술주 중심 큰 회사 100개)를 그대로 따라가는 ETF.',
  'SPY': 'S&P 500 지수(미국 대표 회사 500개)를 그대로 따라가는 ETF. 시장 평균에 가장 가까운 상품.',
  'XLV': '미국 헬스케어 회사들을 모은 ETF. 경기가 나빠져도 병원·약은 쓰기 때문에 덜 흔들리는 편.',
  'XLP': '미국 필수소비재(식품·생활용품) 회사를 모은 ETF. 불경기에도 수요가 크게 줄지 않아 방어용으로 쓴다.',
  'ETF': '여러 종목을 한 바구니에 담아 주식처럼 사고팔 수 있게 만든 상품.',
  '지정가': '"이 값까지 내려오면 산다(올라오면 판다)"처럼 값을 정해 두는 주문. 그 값에 닿지 않으면 체결되지 않는다.',
  '시장가': '값을 정하지 않고 지금 시장 값에 바로 사고파는 주문. 모델에서는 다음 장이 열릴 때 값(시가)으로 체결한다.',
  '시가': '그날 장이 처음 열릴 때의 값.',
  '종가': '그날 장이 닫힐 때의 값. 손절과 신호는 종가로 판정한다.',
  '손절': '값이 정해 둔 선 아래로 내려가면 더 큰 손실을 막으려고 파는 것.',
  '반일장': '미국 공휴일 앞뒤로 오후 1시에 일찍 닫는 날. 거래가 적어 값이 왜곡되기 쉽다.',
  'FOMC': '미국 연준이 기준금리를 정하는 회의. 결과가 주식·채권 전체를 흔든다.',
  'CDS': '회사가 빚을 못 갚을 때를 대비한 보험료. 오를수록 시장이 그 회사의 부도 위험을 크게 본다는 뜻.',
  'bp': '0.01%포인트. 100bp가 1%포인트.',
  '하이일드 스프레드': '신용이 낮은 회사 채권이 국채보다 이자를 얼마나 더 주는지. 벌어질수록 돈 빌리기가 어려워지고 시장이 위험을 크게 본다는 뜻.',
  '근원 PCE': '음식·에너지를 뺀 물가 지표. 연준이 가장 중요하게 보는 물가.',
  'PCE': '미국 개인소비지출 물가. 연준이 물가를 판단할 때 쓰는 지표.',
  '10년물': '미국 10년 만기 국채 금리. 오르면 주식, 특히 성장주 값에 부담이 된다.',
  '200일선': '최근 200거래일(약 10개월) 종가의 평균. 이 선 위면 긴 흐름이 위, 아래면 긴 흐름이 꺾였다고 본다.',
  '50일선': '최근 50거래일(약 2개월 반) 종가의 평균. 중간 길이의 흐름을 본다.',
  '50일 이동평균선': '최근 50거래일 종가의 평균선. 중간 길이의 흐름을 본다.',
  '지지선': '과거에 여러 번 떨어지다 멈춘 값. 그 근처에서 사려는 사람이 많다고 본다.',
  '저항선': '과거에 여러 번 오르다 막힌 값.',
  '꼭지 점수': 'Seok\'s Picker가 시장이 고점에서 꺾일 신호 다섯 가지를 모아 0~100으로 매긴 점수. 높을수록 위험하다.',
  '바닥 점수': 'Seok\'s Picker가 하락이 끝나고 바닥을 다질 신호를 모아 매긴 점수. 높을수록 바닥에 가깝다.',
  '분산일': '지수가 크게 내리면서 거래량은 늘어난 날. 큰손들이 팔고 나간 흔적으로 본다. 많이 쌓이면 고점 신호.',
  'FTD': '팔로스루 데이. 바닥에서 반등을 시작한 뒤 며칠 안에 지수가 거래량을 실어 크게 오르는 날. 새 상승의 확인 신호로 본다.',
  '풍향계': 'Seok\'s 증시 풍향계. 투자자 심리(트렌드캐치)와 시장에 도는 돈(유동성)으로 0~100 점수를 매겨 앞으로 1~3달의 날씨를 본다.',
  '백분위': '최근 3년 값을 줄 세웠을 때 몇 %의 날보다 높은지. 96백분위면 3년 중 96%의 날보다 높다.',
  '노출': '총자산 가운데 주식(현금성 자산 제외)에 들어 있는 비율.',
  '최대 낙폭': '가장 높았던 때에서 가장 많이 떨어진 폭. 투자하며 겪는 최악의 손실을 보여 준다.',
  '낙폭': '가장 높았던 때보다 얼마나 떨어졌는지.',
  '수주잔고': '이미 받아 두었지만 아직 만들어 넘기지 않은 주문의 양. 앞으로의 매출을 미리 보여 준다.',
  '사다리': '한 번에 다 사지 않고 조건이 하나씩 맞을 때마다 조금씩 더 사는 방식.',
  '주도주': '시장이 약할 때도 버티거나 먼저 오르는, 돈이 몰리는 종목.',
  '선행 PER': '주가가 내년 예상 이익의 몇 배인지. 낮을수록 이익에 비해 싸다.',
  '영업이익률': '매출에서 본업으로 남긴 이익의 비율. 높을수록 장사를 잘한다.',
  '약세장': '고점에서 20% 넘게 떨어진 상태.',
  '시장 폭': '오른 종목과 내린 종목이 얼마나 고르게 퍼져 있는지. 지수가 내려도 오른 종목이 많으면 폭은 넓다.',
  '현금성': '값이 거의 안 변하고 바로 현금으로 바꿀 수 있는 자산(SGOV 같은 초단기 국채).',
  '국면': '모든 앱의 결과를 모아 정한 오늘 시장을 대하는 태도. 공격·확대·중립·축소·방어 다섯 단계.',
};
const GKEYS = Object.keys(GLOSS).sort((a, b) => b.length - a.length);
function gloss(root) {
  root.querySelectorAll('[data-g]').forEach(block => {
    const used = new Set();
    const walk = document.createTreeWalker(block, NodeFilter.SHOW_TEXT, {acceptNode: n => n.parentElement.closest('a,button,.term,h4,b') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT});
    const nodes = []; while (walk.nextNode()) nodes.push(walk.currentNode);
    nodes.forEach(node => {
      const txt = node.nodeValue; let cursor = 0; const out = [];
      for (;;) {
        let best = null;
        for (const k of GKEYS) { if (used.has(k)) continue; const i = txt.indexOf(k, cursor); if (i >= 0 && (!best || i < best.i)) best = {i, k}; }
        if (!best) break;
        out.push(txt.slice(cursor, best.i), {k: best.k});
        GKEYS.forEach(k => { if (best.k.includes(k)) used.add(k); });
        cursor = best.i + best.k.length;
      }
      if (!out.length) return;
      out.push(txt.slice(cursor));
      const frag = document.createDocumentFragment();
      out.forEach(x => { if (typeof x === 'string') frag.appendChild(document.createTextNode(x)); else { const b = document.createElement('button'); b.className = 'term'; b.type = 'button'; b.dataset.k = x.k; b.textContent = x.k; frag.appendChild(b); } });
      node.parentNode.replaceChild(frag, node);
    });
  });
}
const pop = $('#pop');
document.addEventListener('click', ev => {
  const t = ev.target.closest('.term');
  if (!t) { if (!ev.target.closest('#pop')) pop.classList.remove('on'); return; }
  ev.preventDefault();
  pop.innerHTML = `<b>${esc(t.dataset.k)}</b>${esc(GLOSS[t.dataset.k])}`;
  pop.classList.add('on');
  const r = t.getBoundingClientRect(), w = pop.offsetWidth;
  pop.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + scrollX - 10)) + 'px';
  pop.style.top = (r.bottom + scrollY + 8) + 'px';
});
addEventListener('keydown', e => { if (e.key === 'Escape') pop.classList.remove('on'); });

/* ---------- 계기판 ---------- */
function dial(segs, v, showLabels) {
  const cx = 120, cy = 118, R = 98, r = 62;
  const P = (f, rr) => { const a = Math.PI * (1 - f); return [cx + rr * Math.cos(a), cy - rr * Math.sin(a)]; };
  let s = '', from = 0;
  segs.forEach(g => {
    const [x0, y0] = P(from, R), [x1, y1] = P(g.to, R), [x2, y2] = P(g.to, r), [x3, y3] = P(from, r);
    s += `<path d="M${x0} ${y0}A${R} ${R} 0 0 1 ${x1} ${y1}L${x2} ${y2}A${r} ${r} 0 0 0 ${x3} ${y3}Z" fill="${g.color}" stroke="#fff" stroke-width="2"/>`;
    if (showLabels && g.label) { const [tx, ty] = P((from + g.to) / 2, (R + r) / 2); s += `<text x="${tx}" y="${ty + 4.5}" text-anchor="middle" font-size="12.5" font-weight="800" fill="${g.ink || '#14232e'}" font-family="Pretendard Variable,sans-serif">${g.label}</text>`; }
    from = g.to;
  });
  if (!showLabels && segs.ends) { s += `<text x="${cx - (R + r) / 2}" y="${cy + 14}" text-anchor="middle" font-size="11" fill="#5b6b75">${segs.ends[0]}</text><text x="${cx + (R + r) / 2}" y="${cy + 14}" text-anchor="middle" font-size="11" fill="#5b6b75">${segs.ends[1]}</text>`; }
  const ang = (Math.min(1, Math.max(0, v)) - 0.5) * 180;
  s += `<g class="hand" style="transform-origin:${cx}px ${cy}px;transform:rotate(${ang}deg)"><path d="M${cx - 6} ${cy}L${cx} ${cy - r + 4}L${cx + 6} ${cy}Z" fill="#14232e"/></g><circle cx="${cx}" cy="${cy}" r="10" fill="#14232e"/><circle cx="${cx}" cy="${cy}" r="4" fill="#9c7a2b"/>`;
  return `<svg viewBox="0 0 240 134" aria-hidden="true">${s}</svg>`;
}
const STANCE = ['공격', '확대', '중립', '축소', '방어'];
const STANCE_LINE = {
  '공격': '주식을 최대한 많이 담는 때다.',
  '확대': '주식을 평소보다 늘리는 때다.',
  '중립': '평소 비중을 그대로 지키는 때다.',
  '축소': '주식을 평소보다 덜 담고, 나머지는 안전한 곳에 두는 때다.',
  '방어': '주식을 대부분 덜어 내고 손실을 막는 때다.',
};
const STANCE_DO = {
  '공격': '오를 가능성이 높고 위험 신호는 적다. 기다리지 않고 바로 싣는다.',
  '확대': '흐름이 좋아지고 있다. 주식을 늘리되 손절선은 지킨다.',
  '중립': '좋은 신호와 나쁜 신호가 비슷하다. 가진 것은 지키고 새로 사는 것은 지지선에서만.',
  '축소': '위험 신호가 더 많다. 조금만 사고, 확인 신호가 올 때마다 더 산다. 남는 돈은 현금처럼 안전한 곳에 둔다.',
  '방어': '위험 신호가 크게 켜졌다. 주식을 덜어 내고 손실을 막는 데 집중한다.',
};
const WIND_SEGS = Object.assign([{to: .2, color: '#dde4e7'}, {to: .5, color: '#c7d6d4'}, {to: .8, color: '#8fb5b0'}, {to: 1, color: '#1f6f6a'}], {ends: ['약함', '순풍']});
const RISK_SEGS = Object.assign([{to: .2, color: '#dde4e7', label: '정상'}, {to: .4, color: '#e6d6b3', label: '주의'}, {to: .6, color: '#d9b26a', label: '경계'}, {to: .8, color: '#c98a46', label: '위험', ink: '#fff'}, {to: 1, color: '#c2561c', label: '심각', ink: '#fff'}], {ends: ['안전', '위험']});
const STANCE_SEGS = Object.assign(STANCE.map((n, i) => ({to: (i + 1) / 5, color: ['#9c7a2b', '#c9a85a', '#cbd5d9', '#7a8992', '#3d4f5c'][i], label: n, ink: i === 0 || i >= 3 ? '#fff' : '#14232e'})), {ends: ['공격', '방어']});
const windLine = p => p >= 80 ? `최근 3년 중 상위 ${Math.max(1, 100 - p)}%의 날씨다. 과거엔 이 구간 뒤 석 달 성적이 가장 좋았다.` : p >= 50 ? '평범한 날씨다. 석 달 뒤를 특별히 좋게도 나쁘게도 보지 않는다.' : '바람이 약한 쪽이다. 다만 과거엔 이 구간도 석 달 뒤 평균은 플러스였다.';
const RISK_LINE = {'정상': '꺾일 신호가 거의 없다.', '주의': '꺾일 신호가 조금 보인다.', '경계': '꺾일 신호가 늘고 있다. 새로 사는 것은 조심.', '위험': '고점에서 꺾일 신호가 많다. 앞으로 2~4주는 조심.', '심각': '꺾일 신호가 크게 켜졌다. 주식을 줄일 때.'};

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
