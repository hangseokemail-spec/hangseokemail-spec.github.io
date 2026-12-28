/* 석스 브리프 — 공용 함수(lib). 앞부분은 Seok's Bridge(desk/index.html 580~747)를 그대로 옮김(12/7, 경로만 그대로 ../ 기준).
   모든 탭 스크립트(app·wind·models·chart)가 이 전역 이름을 같이 쓴다 — 같은 이름을 다른 파일에서 다시 선언하지 않는다. */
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
  'SGOV': '만기 1년 안쪽 미국 국채에 투자하는 ETF. 가격이 거의 안 움직이고 이자가 붙어서, 모델에서는 "현금처럼 넣어 두는 곳"으로 쓴다.',
  'QQQ': '나스닥 100 지수(미국 기술주 중심 큰 회사 100개)를 그대로 따라가는 ETF.',
  'SPY': 'S&P 500 지수(미국 대표 회사 500개)를 그대로 따라가는 ETF. 시장 평균에 가장 가까운 상품.',
  'XLV': '미국 헬스케어 회사들을 모은 ETF. 경기가 나빠져도 병원과 약은 계속 이용하기 때문에 변동성이 작은 편.',
  'XLP': '미국 필수소비재(식품·생활용품) 회사를 모은 ETF. 불경기에도 수요가 크게 줄지 않아 방어용으로 쓴다.',
  'ETF': '여러 종목을 한데 묶어 주식처럼 사고팔 수 있게 만든 상품.',
  '지정가': '"이 가격까지 내려오면 산다(올라오면 판다)"처럼 가격을 정해 두는 주문. 그 가격에 이르지 않으면 체결되지 않는다.',
  '시장가': '가격을 정하지 않고 지금 시장 가격에 바로 사고파는 주문. 모델에서는 다음 장이 열릴 때 가격(시가)으로 체결한다.',
  '시가': '그날 장이 처음 열릴 때의 가격.',
  '종가': '그날 장이 닫힐 때의 가격.',
  '손절': '가격이 정해 둔 선 아래로 내려가면 더 큰 손실을 막으려고 파는 것.',
  '반일장': '미국 공휴일 앞뒤로 오후 1시에 일찍 닫는 날. 거래가 적어 가격이 왜곡되기 쉽다.',
  'FOMC': '미국 연준이 기준금리를 정하는 회의. 결과가 주식·채권 시장 전체에 큰 영향을 준다.',
  'CDS': '회사가 빚을 못 갚을 때를 대비한 보험료. 오를수록 시장이 그 회사의 부도 위험을 크게 본다는 뜻.',
  'bp': '0.01%포인트. 100bp가 1%포인트.',
  '하이일드 스프레드': '신용이 낮은 회사 채권이 국채보다 이자를 얼마나 더 주는지. 벌어질수록 돈 빌리기가 어려워지고 시장이 위험을 크게 본다는 뜻.',
  '근원 PCE': '식품·에너지를 뺀 물가 지표. 연준이 가장 중요하게 보는 물가.',
  'PCE': '미국 개인소비지출 물가. 연준이 물가를 판단할 때 쓰는 지표.',
  '10년물': '미국 10년 만기 국채 금리. 오르면 주식, 특히 성장주 주가에 부담이 된다.',
  '200일선': '최근 200거래일(약 10개월) 종가의 평균. 이 선 위면 장기 흐름이 상승세, 아래면 하락세로 돌아섰다고 본다.',
  '50일선': '최근 50거래일(약 2개월 반) 종가의 평균. 중기 흐름을 본다.',
  '50일 이동평균선': '최근 50거래일 종가의 평균선. 중기 흐름을 본다.',
  '지지선': '과거에 여러 번 떨어지다 멈춘 가격. 그 근처에서 사려는 사람이 많다고 본다.',
  '저항선': '과거에 여러 번 오르다 막힌 가격.',
  '꼭지 점수': 'Seok\'s Picker가 시장이 고점에서 하락 전환할 신호 다섯 가지를 모아 0~100으로 매긴 점수. 높을수록 위험하다.',
  '바닥 점수': 'Seok\'s Picker가 하락이 끝나고 바닥을 다질 신호를 모아 매긴 점수. 높을수록 바닥에 가깝다.',
  '분산일': '지수가 크게 내리면서 거래량은 늘어난 날. 큰손들이 팔고 나간 흔적으로 본다. 많이 쌓이면 고점 신호.',
  'FTD': '팔로스루 데이. 바닥에서 반등을 시작한 뒤 며칠 안에 지수가 거래량 증가와 함께 크게 오르는 날. 새 상승의 확인 신호로 본다.',
  '풍향계': 'Seok\'s 증시 풍향계. 투자자 심리(트렌드캐치)와 시장에 도는 돈(유동성)으로 0~100 점수를 매겨 앞으로 1~3개월의 시장 여건을 본다.',
  '백분위': '최근 3년 값을 낮은 순서로 늘어놓았을 때 몇 %의 날보다 높은지. 96백분위면 3년 중 96%의 날보다 높다.',
  '노출': '총자산 가운데 주식(현금성 자산 제외)에 들어 있는 비율.',
  '최대 낙폭': '가장 높았던 때에서 가장 많이 떨어진 폭. 투자하며 겪는 최악의 손실을 보여 준다.',
  '낙폭': '가장 높았던 때보다 얼마나 떨어졌는지.',
  '수주잔고': '이미 받아 두었지만 아직 만들어 넘기지 않은 주문의 양. 앞으로의 매출을 미리 보여 준다.',
  '사다리': '한 번에 다 사지 않고 조건이 하나씩 맞을 때마다 조금씩 더 사는 방식.',
  '주도주': '시장이 약할 때도 버티거나 먼저 오르는, 돈이 몰리는 종목.',
  '선행 PER': '주가가 내년 예상 이익의 몇 배인지. 낮을수록 이익에 비해 싸다.',
  '영업이익률': '매출에서 본업으로 남긴 이익의 비율. 높을수록 수익성이 좋다.',
  '약세장': '고점에서 20% 넘게 떨어진 상태.',
  '시장 폭': '상승이 얼마나 많은 종목에 퍼져 있는지. 지수가 내려도 오른 종목이 많으면 폭이 넓다고 한다.',
  '현금성': '가격이 거의 안 변하고 바로 현금으로 바꿀 수 있는 자산(SGOV 같은 초단기 국채).',
  '국면': '모든 앱의 결과를 모아 정한 오늘의 시장 대응 자세. 공격·확대·중립·축소·방어 다섯 단계.',
};
// (i) 풀이 — 글 속 낱말은 건드리지 않고 ⓘ 단추로만 연다(12/9 석스님 5·13·20번)
const INFO = {
  '확신': '확신 = 이 해석이 맞을 확률(0~100, 편집 판단). 80 이상은 근거 두 개 이상이 들어맞음, 60 아래는 가설. 5점 안쪽 차이(70과 72)는 같은 수준으로 읽는다 — 10점 단위 차이가 의미 있다.',
  '경고선': '경고선 = 풍향계 점수가 넘으면 구간(판단)이 바뀌는 기준선. 위 경고선을 넘으면 한 단계 좋아지고, 아래 경고선 밑으로 가면 한 단계 나빠진다. 남은 점수가 작을수록 판단이 곧 바뀔 수 있다.',
  '근거 강도': '근거 강도 = 이 논리를 뒷받침하는 리포트 수·숫자의 탄탄함·반대 근거를 함께 따져 매긴 0~100 점수(편집 판단). 막대가 길수록 근거가 탄탄하고, 60 아래는 아직 가설에 가깝다.',
};
let GKEYS = Object.keys(GLOSS).sort((a, b) => b.length - a.length);
// 12/10 석스님 '괄호 안에 넣으면 글이 끊겨 — 밑줄 긋고 모르는 사람 클릭' → 판의 gloss 칸·공용 용어 목록(glossary.json)도 같은 밑줄 풀이로
function addGloss(o) { if (!o || typeof o !== 'object') return; let n = 0; for (const [k, v] of Object.entries(o)) { if (k && v && typeof v === 'string' && !GLOSS[k] && k.length <= 20) { GLOSS[k] = v; n++; } } if (n) GKEYS = Object.keys(GLOSS).sort((a, b) => b.length - a.length); }
fetch('../core/brief/glossary.json', {cache: 'no-store'}).then(r => r.ok ? r.json() : null).then(g => g && addGloss(g.terms)).catch(() => {});
// 숫자·영문에 붙은 말(25bp·13GW)은 풀이 단추로 쪼개지 않는다 — 단어 단위 줄바꿈이 깨짐
const AN = /[0-9A-Za-z.%$]/;
function at(txt, k, from) { for (let i = txt.indexOf(k, from); i >= 0; i = txt.indexOf(k, i + 1)) { if (!(i > 0 && AN.test(txt[i - 1])) && !AN.test(txt[i + k.length] || '')) return i; } return -1; }
function gloss(root) {
  root.querySelectorAll('[data-g]').forEach(block => {
    const used = new Set([...block.querySelectorAll('button.term')].flatMap(t => GKEYS.filter(k => t.dataset.k.includes(k))));   // 두 번 불려도 같은 말을 또 걸지 않게
    const walk = document.createTreeWalker(block, NodeFilter.SHOW_TEXT, {acceptNode: n => n.parentElement.closest('a,button,.term,h4,b') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT});
    const nodes = []; while (walk.nextNode()) nodes.push(walk.currentNode);
    nodes.forEach(node => {
      const txt = node.nodeValue; let cursor = 0; const out = [];
      for (;;) {
        let best = null;
        for (const k of GKEYS) { if (used.has(k)) continue; const i = at(txt, k, cursor); if (i >= 0 && (!best || i < best.i)) best = {i, k}; }
        if (!best) break;
        out.push(txt.slice(cursor, best.i), {k: best.k});
        GKEYS.forEach(k => { if (best.k.includes(k)) used.add(k); });
        cursor = best.i + best.k.length;
      }
      if (!out.length) return;
      out.push(txt.slice(cursor));
      const frag = document.createDocumentFragment();
      out.forEach(x => { if (typeof x === 'string') frag.appendChild(document.createTextNode(x)); else { const b = document.createElement('button'); b.className = 'term'; b.type = 'button'; b.dataset.k = x.k; b.textContent = x.k;
        const t = frag.lastChild, m = t && t.nodeType === 3 && t.nodeValue.match(/[(\[‘“'"]$/);   // 여는 괄호와 단추는 한 줄에(단추 앞에서 줄이 갈라진다)
        if (m) { const w = document.createElement('span'); w.style.whiteSpace = 'nowrap'; t.nodeValue = t.nodeValue.slice(0, -1); w.append(m[0], b); frag.appendChild(w); } else frag.appendChild(b); } });
      frag.querySelectorAll('.term').forEach(b => { const o = b.parentNode === frag ? null : b.parentNode, n = (o || b).nextSibling, m = n && n.nodeType === 3 && n.nodeValue.match(/^[.,)\]’”'"]{1,2}/); if (!m) return; if (o) { o.append(m[0]); n.nodeValue = n.nodeValue.slice(m[0].length); return; } const w = document.createElement('span'); w.style.whiteSpace = 'nowrap'; b.replaceWith(w); w.append(b, m[0]); n.nodeValue = n.nodeValue.slice(m[0].length); });   // 단추 바로 뒤의 쉼표·마침표도 한 줄에
      node.parentNode.replaceChild(frag, node);
    });
  });
}
// 글자만 키워 보여 주는 화면(아이패드 Claude 앱은 약 1.12배, 상자 크기는 그대로): 실제로 그려진 글자를 재서 그 배율을 --tz에 두고, 칸 너비를 같은 배율로 넓힌다(css/phone.css의 .tz)
const textScale = () => { const el = document.createElement('span'), c = document.createElement('canvas').getContext('2d'), w = '가나다라마바사아자차0123456789'; el.textContent = w; el.style.cssText = 'position:absolute;left:0;top:0;visibility:hidden;white-space:nowrap;letter-spacing:0;font:400 40px sans-serif'; document.body.append(el); c.font = '400 40px sans-serif';
  const k = el.getBoundingClientRect().width / c.measureText(w).width, z = k > 1.03 && k < 2 ? k : 1; el.remove(); document.documentElement.style.setProperty('--tz', z.toFixed(3)); document.documentElement.classList.toggle('tz', z > 1); };
textScale(); addEventListener('resize', textScale); addEventListener('load', textScale);
const pop = $('#pop');
document.addEventListener('click', ev => {
  const t = ev.target.closest('.term');
  if (!t) { if (!ev.target.closest('#pop')) { pop.classList.remove('on', 'mv'); popSeq++; } return; }
  if (pop.classList.contains('on') && pop.term === t) { ev.preventDefault(); pop.classList.remove('on', 'mv'); popSeq++; return; }   // 같은 낱말을 다시 누르면 닫힌다
  pop.term = t;
  ev.preventDefault(); pop.classList.remove('mv'); popSeq++;
  pop.innerHTML = `<b>${esc(t.dataset.k)}</b>${esc(GLOSS[t.dataset.k] || INFO[t.dataset.k] || '')}`;
  pop.classList.add('on');
  const r = t.getBoundingClientRect(), w = pop.offsetWidth;
  pop.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + scrollX - 10)) + 'px';
  const h = pop.offsetHeight, dn = r.bottom + 8, up = r.top - h - 8, y = Math.max(8, Math.min(innerHeight - h - 8, dn + h <= innerHeight - 8 || up < 8 ? dn : up));   // 아래에 자리가 없으면 낱말 위로
  pop.style.top = (y + scrollY) + 'px';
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
    if (showLabels && g.label) { const [tx, ty] = P((from + g.to) / 2, (R + r) / 2); s += `<text x="${tx}" y="${ty + 4.5}" text-anchor="middle" font-size="14" font-weight="800" fill="${g.ink || '#14232e'}" font-family="Pretendard Variable,sans-serif">${g.label}</text>`; }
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
  '방어': '주식을 대부분 줄이고 손실을 막는 때다.',
};
const STANCE_DO = {
  '공격': '오를 가능성이 높고 위험 신호는 적다. 기다리지 않고 바로 담는다.',
  '확대': '흐름이 좋아지고 있다. 주식을 늘리되 손절선은 지킨다.',
  '중립': '좋은 신호와 나쁜 신호가 비슷하다. 가진 주식은 지키고 신규 매수는 지지선에서만 한다.',
  '축소': '위험 신호가 더 많다. 조금만 사고, 확인 신호가 올 때마다 더 산다. 남는 돈은 현금처럼 안전한 곳에 둔다.',
  '방어': '위험 신호가 크게 켜졌다. 주식을 줄이고 손실을 막는 데 집중한다.',
};
const WIND_SEGS = Object.assign([{to: .2, color: '#dde4e7'}, {to: .5, color: '#c7d6d4'}, {to: .8, color: '#8fb5b0'}, {to: 1, color: '#1f6f6a'}], {ends: ['약함', '순풍']});
const RISK_SEGS = Object.assign([{to: .2, color: '#dde4e7', label: '정상'}, {to: .4, color: '#e6d6b3', label: '주의'}, {to: .6, color: '#d9b26a', label: '경계'}, {to: .8, color: '#c98a46', label: '위험', ink: '#fff'}, {to: 1, color: '#c2561c', label: '심각', ink: '#fff'}], {ends: ['안전', '위험']});
const STANCE_SEGS = Object.assign(STANCE.map((n, i) => ({to: (i + 1) / 5, color: ['#9c7a2b', '#c9a85a', '#cbd5d9', '#7a8992', '#3d4f5c'][i], label: n, ink: i === 0 || i >= 3 ? '#fff' : '#14232e'})), {ends: ['공격', '방어']});
// 12/10 석스님 5번: '3년 중 87%' 같은 숫자 대신 뜻으로 — 값은 백분위(최근 3년 날들 가운데 순위)라 '높은 편·위쪽 끝 근처'처럼 순위 말로
const POS3Y = (p, pre) => p == null || isNaN(p) ? '' : `${pre ? pre + ' ' : '최근 3년 '}${p >= 90 ? '위쪽 끝 근처' : p >= 70 ? '높은 편' : p > 30 ? '중간쯤' : p > 10 ? '낮은 편' : '아래쪽 끝 근처'}`;
window.POS3Y = POS3Y;
const windLine = p => p >= 80 ? `${POS3Y(p)}의 점수다. 과거엔 이 구간 뒤 석 달 성적이 가장 좋았다.` : p >= 50 ? '평범한 구간이다. 석 달 뒤를 특별히 좋게도 나쁘게도 보지 않는다.' : '바람이 약한 쪽이다. 다만 과거엔 이 구간도 석 달 뒤 평균은 플러스였다.';
const RISK_LINE = {'정상': '하락 전환 신호가 거의 없다.', '주의': '하락 전환 신호가 조금 보인다.', '경계': '하락 전환 신호가 늘고 있다. 신규 매수는 조심.', '위험': '고점에서 하락 전환할 신호가 많다. 앞으로 2~4주는 조심.', '심각': '하락 전환 신호가 크게 켜졌다. 주식을 줄일 때.'};

/* ---------- 숫자 끼우기(화면 쪽) — 글 속 {{nN}}을 판의 nums에서 꺼내 그린다. AI는 숫자를 쓰지 않는다(계약 판정 7) ----------
   nums.nN = {v, unit, asof, src} (+ 있으면 tok '⟦series|measure|fmt⟧' · text 미리 만든 글) — numfill 출력 {value,date}도 받아 준다. */
const NUM_CHG = new Set(['d1', 'd5', 'd20', 'ytd', 'chg', 'rel']);
function numParts(n) {
  const v = n.v ?? n.value, unit = n.unit ?? n.u ?? '';
  const m = /^⟦?([^|⟧]*)\|?([^|⟧]*)\|?([^⟧]*)⟧?$/.exec(n.tok || '') || [];  // 'px:MU|d1|pct1' 또는 '⟦…⟧'
  const measure = n.measure || m[2] || '', f = n.fmt || m[3] || '';
  const signed = n.signed ?? (NUM_CHG.has(measure) || /^pct/.test(f) || unit === 'bp' || unit === '%p' || f === 'bp');  // 계약 6절: pct1·pct2는 부호 붙임
  return {v, unit, measure, f, signed};
}
function numText(n) {
  if (!n) return null;
  if (n.text || typeof n.d === 'string') {  // 계약 6절: nums.nN.d = 표시 문자열(numfill이 만듦) — 그대로 쓰고 변화 값이면 색만
    const {v, signed} = numParts(n), x = Number(v), t = String(n.text || n.d).replace(/^-/, '−');
    return {t: signed && x > 0 && !/^[+]/.test(t) ? '+' + t : t, c: signed && !isNaN(x) ? cls(x) : ''};
  }
  let {v, unit, f, signed} = numParts(n);
  if (!unit && /^pct/.test(f)) unit = '%'; if (!unit && f === 'bp') unit = 'bp';
  if (Array.isArray(v)) return {t: v.map(x => fmt(x, 0)).join(' · '), c: ''};
  if (v == null || v === '' || isNaN(v)) return {t: String(v ?? '–'), c: ''};
  const x = Number(v), d = typeof n.d === 'number' ? n.d : (f === 'num0' ? 0 : f === 'num1' ? 1 : f === 'pct1' ? 1 : f === 'pct2' || f === 'num2' ? 2 : f === 'bp' || unit === 'bp' ? 0 : Math.abs(x) >= 1000 ? 1 : Math.abs(x) >= 100 && unit !== '%' ? 1 : 2);
  const sign = signed && x > 0 ? '+' : x < 0 ? '−' : '';
  const body = fmt(Math.abs(x), d);
  if (f === 'usd' || unit === '$' || unit === 'USD') return {t: `${sign}$${body}`, c: signed ? cls(x) : ''};
  const u = unit === '%' ? '%' : unit === 'bp' ? 'bp' : unit === '%p' ? '%p' : unit ? (/^[a-zA-Z$]/.test(unit) ? ' ' : '') + unit : '';
  return {t: sign + body + u, c: signed ? cls(x) : ''};
}
// 글 한 덩이 → HTML. 숫자 토큰은 <b class="n">로, 키가 없으면 '–'(점검 도구가 data-miss를 센다). **굵게**만 받는다.
function fillNums(s, nums) {
  nums = nums || {};
  return esc(s).replace(/\[숫자 빠짐\]/g, '⟦빠짐⟧').replace(/(?:\{\{\s*([^}\s]+)\s*\}\}|⟦[^⟧]*⟧)(엔|원|달러|%|배|bp)?/g, (full, k, unit = '') => {
    const all = unit ? full.slice(0, -unit.length) : full, n = k ? nums[k] : null, t = numText(n);
    if (!t) { console.warn('숫자 키 없음', all); return `<b class="n miss" data-miss="${esc(k || all)}">–</b>${unit}`; }
    const tip = [n.asof || n.date ? `기준 ${sdate(n.asof || n.date)}` : '', n.src ? `출처 ${n.src}` : ''].filter(Boolean).join(' · ');
    return `<b class="n num ${t.c}${n.stale ? ' stale' : ''}" title="${esc(tip + (n.stale ? ' · 지난 값' : ''))}" tabindex="0">${esc(t.t)}</b>${String(t.t).endsWith(unit) ? '' : unit}`;   // 값에 이미 붙은 단위를 글이 또 적은 것('161.78엔엔')은 하나만
  }).replace(/(확인 중<\/b>)(로|를|가|는|와)(?![가-힣])/g, (m, b, j) => b + {로: '으로', 를: '을', 가: '이', 는: '은', 와: '과'}[j])   // 숫자에 맞춰 쓴 조사를 '확인 중'에 맞춤
    .replace(/(\(?)(<b class="n [^>]*>[^<]{1,14}<\/b>)([)\]}'’”%.,!?:;…][)\]}'’”.,!?:;…가-힣]{0,5})/g, '<span class="nb" style="white-space:nowrap">$1$2$3</span>')   // 숫자 뒤의 괄호와 마침표를 한 덩이로. 사파리가 '(+172.0%) / .'처럼 부호로 줄을 시작하던 것(12/27 화면 검사)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
}
// 숫자 하나 꺼내기(노출 칸처럼 계산에 쓸 때): 숫자 그대로 · '{{nN}}' → nums.nN.v · 못 읽으면 null
const numVal = (x, nums) => { if (x == null || x === '') return null; if (typeof x === 'number') return x; if (Array.isArray(x)) return x; const k = tokKey(x), n = (nums || {})[k]; const v = n ? (n.v ?? n.value) : x; return Array.isArray(v) ? v : v === '' || v == null || isNaN(v) ? null : Number(v); };
/* 로컬 흉내 numfill(계약 2절) — 대기판·시험 판(글 속 ⟦…⟧, nums 빈 것)을 잠근 판 모양({{nN}} + nums.nN={v:'—'})으로 바꿔 그린다.
   진짜 값은 서버의 numfill.py가 넣는다. 같은 토큰은 같은 nN. */
function mockFill(e) {
  const map = {}, nums = Object.assign({}, e.nums || {}); let i = 0;
  const walk = x => typeof x === 'string' ? x.replace(/⟦[^⟧]*⟧/g, t => { if (!map[t]) { map[t] = 'm' + (++i); nums[map[t]] = {v: '—', unit: '', asof: e.asof, src: '시험 판(숫자는 발행할 때 채워짐)', tok: t}; } return `{{${map[t]}}}`; })
    : Array.isArray(x) ? x.map(walk) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, k === 'nums' ? v : walk(v)])) : x;
  const out = walk(e); out.nums = nums; out._mock = i; return out;
}
const lines = x => Array.isArray(x) ? x.filter(Boolean) : String(x || '').split(/\n+/).map(s => s.trim()).filter(Boolean);
const tokKey = t => { const m = /\{\{\s*([^}\s]+)\s*\}\}/.exec(String(t || '')); return m ? m[1] : t; };
// 스크립트를 처음 누를 때만 넣는다(늦은 탭 — 첫 화면은 lib·app·판 JSON 하나만 받는다)
const NEED = {};
function need(src) { return NEED[src] = NEED[src] || new Promise(ok => { const sc = document.createElement('script'); sc.src = src; sc.onload = ok; sc.onerror = () => { console.warn('스크립트 못 읽음', src); ok(); }; document.head.appendChild(sc); }); }

/* ---------- 숫자 누르면 1일·1주·1개월 (12/10 석스님) ----------
   잠글 때 numfill이 시세 계열 숫자마다 nums.nN.mv={d1,d5,d20,u,line,from}을 넣는다 — 화면은 그것만 그린다.
   mv가 없는 지난 판은 같은 사이트의 시세 파일(풍향계 계열·stock/data/px)에서 판 기준일까지 잘라 계산한다(외부 호출 없음). */
const MV_BP = new Set(['us10y', 'us5y', 'us30y', 'us13w', 'us2y', 'us10y_fred', 't10y2y', 't10y3m', 'hy_oas', 'hy', 'fedfunds', 'ktb3y', 'ktb10y']);
function mvFile(alias) {
  const S = {spx: '^GSPC', ixic: '^IXIC', ndx: '^NDX', dji: '^DJI', sox: '^SOX', kospi: '^KS11', kosdaq: '^KQ11', vix: '^VIX', spy: 'SPY', qqq: 'QQQ', smh: 'SMH', iwm: 'IWM', rsp: 'RSP', hyg: 'HYG', ief: 'IEF'};
  let t = S[alias] || (/^px:(.+)$/.exec(alias) || [])[1]; if (!t) return null;
  if (t[0] === '^') t = 'IDX_' + t.slice(1); t = t.replace(/\.(KS|KQ)$/, '');
  return /[=\-^]/.test(t) ? null : `../stock/data/px/${t}.json`;
}
function mvRows(f) {  // Stock 가격 파일(d0·dd·c) → [[날짜, 종가]…]
  if (!f || !f.d0 || !Array.isArray(f.c) || !f.c.length || !Array.isArray(f.dd)) return null;
  let d = new Date(String(f.d0).replace(/(\d{4})(\d{2})(\d{2})/, '$1-$2-$3') + 'T12:00:00Z'); if (isNaN(d.getTime())) return null; const out = [[d.toISOString().slice(0, 10), f.c[0]]];
  for (let i = 0; i < f.dd.length; i++) { d = new Date(d.getTime() + f.dd[i] * 864e5); out.push([d.toISOString().slice(0, 10), f.c[i + 1]]); }
  return out.filter(p => p[1] != null);
}
async function mvOf(n, edAsof) {
  if (n.mv) return n.mv;
  if (n.hold || n.mv === null) return null;   // 확인 중이거나 거래일이 빠진 계열 — 다른 파일로 다시 계산하면 옛 값이 뜬다
  const alias = String(n.tok || '').split('|')[0].trim(); if (!alias || /^(card|model):/.test(alias)) return null;
  let a = null; const BB = window.BRIEF_BOARDS;
  if (BB && BB.ser) { try { a = BB.ser(alias); } catch (e) {} }
  const ok = x => (x || []).filter(p => p && p[0] && p[1] != null && Number.isFinite(+p[1]));
  a = ok(a); if (a.length < 3) { const u = mvFile(alias); a = ok(u ? mvRows(await get(u).catch(() => null)) : null); }
  const asof = n.asof || n.date || edAsof; if (!asof) return null;   // 기준일을 모르면 최신 종가가 지난 판에 섞이니 그리지 않는다
  a = a.filter(p => p[0] <= asof); if (a.length < 2) return null;
  const bp = MV_BP.has(alias), last = +a[a.length - 1][1], ch = k => { if (a.length <= k) return null; const b = +a[a.length - 1 - k][1]; const r = bp ? (last - b) * 100 : b ? (last / b - 1) * 100 : NaN; return Number.isFinite(r) ? r : null; };
  const L = a.slice(-21);
  return {d1: ch(1), d5: ch(5), d20: ch(20), u: bp ? 'bp' : '%', line: L.map(p => +p[1]), from: L[0][0]};
}
function mvSpark(v) {
  if (!v || v.length < 3) return ''; const W = 220, H = 54, lo = Math.min(...v), hi = Math.max(...v);
  const xy = v.map((y, i) => [i / (v.length - 1) * W, H - 4 - (hi === lo ? .5 : (y - lo) / (hi - lo)) * (H - 8)]), pts = xy.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' ');
  return `<svg data-fig="pop" data-v="${v[v.length - 1]}" data-v0="${v[0]}" viewBox="0 0 ${W} ${H}" class="mv-sp ${v[v.length - 1] >= v[0] ? 'u' : 'd'}" aria-label="1개월 흐름"><polyline points="${pts}"/><circle cx="${xy[xy.length - 1][0].toFixed(1)}" cy="${xy[xy.length - 1][1].toFixed(1)}" r="3"/></svg>`;
}
const mvTxt = (x, u) => x == null || isNaN(x) ? '–' : (x = Math.abs(x) < (u === 'bp' ? .5 : u === '' ? .005 : .05) ? 0 : x, 0) ? '' : u === 'bp' ? `${x > 0 ? '+' : x < 0 ? '−' : ''}${fmt(Math.abs(x), 0)}bp` : u === '' ? `${x > 0 ? '+' : x < 0 ? '−' : ''}${fmt(Math.abs(x), 2)}` : pct(x, 1);
let popSeq = 0;
async function numPop(el, n, label, edAsof) {
  const my = ++popSeq; pop.classList.remove('on', 'mv');
  const mv = await mvOf(n, edAsof).catch(() => null); if (!mv) return false;
  if (my !== popSeq || !el.isConnected || el.offsetParent === null) return true;   // 그사이 다른 것을 눌렀거나 화면이 바뀜
  pop.innerHTML = `<b>${esc(label || n.label || '')}</b><div class="mv-g">${[['d1', '1일'], ['d5', '1주'], ['d20', '1개월']].map(([k, t]) => `<p><i>${t}</i><span class="num ${cls(mv[k])}">${mvTxt(mv[k], mv.u)}</span></p>`).join('')}</div>${mvSpark(mv.line)}<small>최근 1개월 종가${mv.from ? ` · ${sdate(mv.from)}부터` : ''}${n.asof ? ` · 기준 ${sdate(n.asof)}` : ''}</small>`;
  pop.classList.add('on', 'mv');
  const r = el.getBoundingClientRect(), w = pop.offsetWidth;
  pop.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + scrollX - 10)) + 'px';
  const h = pop.offsetHeight, dn = r.bottom + 8, up = r.top - h - 8, y = Math.max(8, Math.min(innerHeight - h - 8, dn + h <= innerHeight - 8 || up < 8 ? dn : up));   // 아래에 자리가 없으면 낱말 위로
  pop.style.top = (y + scrollY) + 'px';
  return true;
}
// 숫자줄 칸(data-nk="nN")을 누를 수 있게 — 시세 계열이 아닌 칸(카드 숫자)은 그대로 둔다
function mvBind(root, N, edAsof) {
  root.querySelectorAll('[data-nk]').forEach(el => { const n = (N || {})[el.dataset.nk]; if (!n || /^(card|model):/.test(String(n.tok || '')) || !(n.mv || String(n.tok || '').includes('|'))) return;
    el.classList.add('mvk'); el.tabIndex = 0; el.setAttribute('role', 'button'); el.title = '누르면 1일·1주·1개월';
    const go = ev => { ev.stopPropagation(); numPop(el, n, el.dataset.lab, edAsof).then(ok => { if (!ok) { el.classList.remove('mvk'); el.removeAttribute('role'); el.removeAttribute('tabindex'); el.removeAttribute('title'); el.onclick = el.onkeydown = null; } }); };
    el.onclick = go; el.onkeydown = ev => { if (ev.key === 'Enter') go(ev); }; });
}

/* ---------- 문단 다듬기 ----------
   양쪽 정렬·줄마다 글자 사이·끊기면 안 되는 덩어리는 공용 /core/ui/textfit.js 가 한다(여기서 되풀이하지 않음 — index.html 맨 아래 한 줄, 지우지 말 것).
   여기 남은 것은 브리프 상자 폭 맞춤뿐. 폭이 바뀐 글은 textfit이 스스로 알아채 다시 다듬는다. */
// 상자 폭 맞춤(12/10 석스님 3번) — 배경·테두리가 있는 상자 안 글이 max-width에 걸려 오른쪽에 빈 띠가 생기면 그 글은 상자 폭을 다 쓴다. 모든 상자 공통.
function boxOf(el, stop) { for (let b = el.parentElement; b && b !== stop; b = b.parentElement) { const c = getComputedStyle(b); if ((c.backgroundColor !== 'rgba(0, 0, 0, 0)' && c.backgroundColor !== 'transparent') || parseFloat(c.borderTopWidth) > 0 || parseFloat(c.borderLeftWidth) > 2) return b; } return null; }
function fitBoxes(v) {
  v.querySelectorAll('p,li,dd,h1,h3,h4,.j').forEach(el => {
    if (el.offsetParent === null || el.closest('#pop,.bf-tile,svg')) return;
    const mw = getComputedStyle(el).maxWidth; if (mw === 'none' || /%$/.test(mw)) return;
    const box = boxOf(el, v); if (!box) return;
    const bc = getComputedStyle(box), inner = box.clientWidth - parseFloat(bc.paddingLeft) - parseFloat(bc.paddingRight);
    const pd = getComputedStyle(el.parentElement).display, bd = getComputedStyle(box).display;
    if (/grid|flex/.test(pd) || /grid|flex/.test(bd) && el.parentElement === box) return;   // 격자·가로 줄의 한 칸은 상자 전체 폭과 견주지 않는다
    if (el.parentElement === box || pd === 'block') { if (inner - el.getBoundingClientRect().width > 20) el.style.maxWidth = 'none'; }
  });
}
let tuneT = null, tuneBusy = false;
function tuneView() {
  const v = document.querySelector('.view.on'); if (!v || tuneBusy) return;
  tuneBusy = true;
  try { fitBoxes(v); } catch (e) { console.warn('상자 폭 맞춤', e); }
  tuneMO.takeRecords(); tuneBusy = false;   // 내가 바꾼 것만 비우고 바로 풂 — 그사이 온 렌더는 다음 관찰에서 잡힘
}
const tuneSoon = (ms = 250) => { clearTimeout(tuneT); tuneT = setTimeout(() => (window.requestIdleCallback || setTimeout)(tuneView), ms); };
const tuneMO = new MutationObserver(ms => { if (tuneBusy) return; if (ms.some(m => m.type === 'childList' || (m.type === 'attributes' && m.attributeName !== 'style'))) tuneSoon(); })
tuneMO.observe(document.querySelector('main') || document.body, {childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'hidden', 'open']});
let tuneW = innerWidth; addEventListener('resize', () => { if (Math.abs(innerWidth - tuneW) < 8) return; tuneW = innerWidth; tuneSoon(300); });
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => tuneSoon(50));
