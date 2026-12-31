/* 자산관리사 「오늘」의 오른쪽: 담은 회사에서 달라진 것과 다음에 확인할 날(12/30).
   사람이나 AI가 글을 써 넣지 않는다. 실적 레이더, 발표 달력, 기술적 분석이 이미 만든 공개 자료를 지금 비중과 이을 뿐이라 그 셋이 새로 나오면 저절로 바뀐다.
   사라, 팔라는 말은 만들지 않는다. 자료가 없으면 0이나 추측으로 채우지 않고 없다고 적는다. */
const DAY = 864e5, WD = ['일', '월', '화', '수', '목', '금', '토'];
/* 달러가 아닌 돈으로 보고하는 회사: 시장 예상 매출의 단위가 섞여 있어 적지 않는다 */
const NOT_USD = new Set(['TSM', 'ASML', 'NVO', 'SAP', 'BABA', 'PDD', 'SONY', 'TM', 'AZN', 'HSBC', 'NVS', 'SHEL', 'TTE', 'UL', 'ARGX']);
const arr = (x) => (Array.isArray(x) ? x : []), num = (v) => typeof v === 'number' && isFinite(v);
const rowsOf = (f) => arr(f?.rows).map((r) => Object.fromEntries(arr(f.cols).map((k, i) => [k, r[i]])));
/** 미국 날짜(뉴욕) */
export const nyDay = (now) => new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York' }).format(new Date(now));
const plus = (d, n) => new Date(Date.parse(d + 'T00:00Z') + n * DAY).toISOString().slice(0, 10);
export const md = (d) => `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일`;
/** 발표를 한국에서 보는 때. 장 마감 뒤 발표는 한국 다음 날 아침, 개장 전 발표는 같은 날 밤 */
export function whenKr(d, hour) {
  if (hour === 'amc') { const k = plus(d, 1); return `${md(k)}(${WD[new Date(k + 'T00:00Z').getUTCDay()]}) 아침`; }
  const w = `${md(d)}(${WD[new Date(d + 'T00:00Z').getUTCDay()]})`; return hour === 'bmo' ? `${w} 밤` : `${w}, 미국 날짜`;
}
/** 달라진 것의 갈래. '올림'은 숫자가 올랐다는 뜻이지 좋다는 뜻이 아니다(비용도 오른다) */
export const KIND = { up: '올림', down: '내림', new: '새로', gone: '빠짐', risk: '위험' };
/** 레이더 글의 어려운 말을 쉬운 말로. 뜻과 숫자는 그대로 둔다 */
const EASY = [[/FY(\d{4})/g, '$1 회계연도'], [/잔존가치보증 익스포저/g, '장비 중고값 보증 규모'], [/외부 브리징 용량/g, '외부에서 잠시 빌리는 컴퓨팅 용량'], [/익스포저/g, '노출 규모'], [/잉여현금흐름/g, '쓰고 남은 현금(잉여현금흐름)'], [/매출채권/g, '외상 매출'], [/(\d)%p/g, '$1%포인트'], [/cap\s?ex/gi, '설비투자'],
  [/(?<![A-Za-z])EPS(는|가|를|와)?(?![A-Za-z])/g, (_, j) => '주당순이익' + ({ 는: '은', 가: '이', 를: '을', 와: '과' }[j] || '')], [/(\d+(?:\.\d+)?)\s?bps?(?![A-Za-z])/g, (_, n) => `${+(n / 100).toFixed(2)}%포인트`]];
export const easy = (s) => EASY.reduce((t, [a, b]) => t.replace(a, b), String(s ?? ''));
/** 백만 달러 → 억 달러 */
export const usd = (m) => (m >= 1e6 ? `${(m / 1e6).toFixed(2)}조 달러` : m >= 1e4 ? `${Math.round(m / 100).toLocaleString()}억 달러` : m >= 100 ? `${+(m / 100).toFixed(1)}억 달러` : `${Math.round(m * 100).toLocaleString()}만 달러`);

/** co = 회사마다 {t, n, w 전체에서 %, d 직접 산 몫 %}. src = {radar, cal:[..], tech}. 셋 다 없으면 null */
export function build(co, src, now = Date.now(), dayOf = {}) {
  if (!src?.radar && !src?.tech && !arr(src?.cal).some(Boolean)) return null;
  const today = nyDay(now), R = Object.fromEntries(arr(src.radar?.items).map((x) => [x.t, x])), T = {}, C = {}, states = arr(src.tech?.states);
  for (const x of rowsOf(src.tech)) T[x.t] = x;
  for (const f of arr(src.cal)) for (const x of rowsOf(f)) if (x.date >= today && !num(x.epsActual) && (!C[x.symbol] || x.date < C[x.symbol].date)) C[x.symbol] = x;
  const all = co.filter((c) => /^[A-Z][A-Z.\-]*$/.test(c.t) && c.t !== 'CASH' && (c.d > .05 || c.w >= .3)).map((c) => {
    const r = R[c.t], t = T[c.t], e = C[c.t], ch = arr(r?.changed).map((x) => ({ ...x, text: easy(x.text) })), bad = ch.find((x) => x.kind === 'risk') || ch.find((x) => x.kind === 'down' || x.kind === 'gone'), two = [ch.find((x) => x.kind === 'up' || x.kind === 'new'), bad].filter(Boolean), age = r?.call_date ? Math.round((Date.parse(today) - Date.parse(r.call_date)) / DAY) : null;
    const rev = e && num(e.revenueEstimate) && !NOT_USD.has(c.t) ? e.revenueEstimate / 1e6 : null, last = r?.numbers?.revenue, g = arr(r?.guide).map((x) => ({ ...x, item: easy(String(x.item || '').replace(/(\d{4})년 FY\1/, '$1년').replace(/^(.*)\(.*환율.*\)$/, '$1')), value: easy(x.value).replace(/ 달러/g, '\u00a0달러') })), gs = g.find((x) => /매출/.test(x.item) && /달러/.test(x.value)) || g[0] || null;
    return { ...c, n: r?.ko || t?.n || c.n, day: dayOf[c.t] ?? null, has: !!r, call: r?.call_date || null, age, fresh: age != null && age >= 0 && age <= 7, line: r?.verdict?.line ? easy(r.verdict.line) : null, two: two.length > 1 ? two : ch.slice(0, 2), eye: easy(arr(r?.warnings)[0] || String(arr(r?.left).at(-1) || '').split(/(?<=다\.) /)[0]) || null, changed: ch, guide: g, promise: gs, url: r?.url || null,
      d1: num(r?.reaction?.d1) ? r.reaction.d1 : null, state: t && states[t.st] ? states[t.st] : null, down: t ? t.st >= 3 : null, px: t?.asof || null,
      next: e ? { date: e.date, hour: e.hour || '', when: whenKr(e.date, e.hour), left: Math.round((Date.parse(e.date) - Date.parse(today)) / DAY), rev: rev && num(last) && last > 0 && rev / last > .5 && rev / last < 2 ? rev : null, last: num(last) ? last : null } : null };
  }).sort((a, b) => b.w - a.w);
  const up = all.filter((c) => c.next).sort((a, b) => a.next.date.localeCompare(b.next.date) || b.w - a.w), pick = up.filter((c) => c.next.left <= 75).sort((a, b) => b.w - a.w).slice(0, 3).sort((a, b) => a.next.date.localeCompare(b.next.date) || b.w - a.w);
  /* 발표가 가장 많이 몰린 이레 */
  let wk = null; for (const c of up) { const L = up.filter((x) => x.next.date >= c.next.date && x.next.date <= plus(c.next.date, 6)), w = L.reduce((s, x) => s + x.w, 0); if (!wk || w > wk.w + .01) wk = { from: c.next.date, to: L.at(-1).next.date, w, L }; }
  const rows = [...all.filter((c) => c.fresh), ...all.filter((c) => !c.fresh)], known = all.filter((c) => c.state), low = known.filter((c) => c.down), sum = (L) => L.reduce((s, c) => s + c.w, 0);
  const at = { radar: src.radar?.built || null, cal: arr(src.cal).map((f) => f?.at).filter(Boolean).sort().at(-1) || null, tech: src.tech?.asof || null };
  /* 묵은 자료: 주말과 휴장을 넘겨도 닷새면 새 것이 와야 한다 */
  const late = Object.entries({ '실적 자료': at.radar, '발표 날짜': at.cal, '주가 위치': at.tech }).filter(([, d]) => !d || Date.parse(today) - Date.parse(String(d).slice(0, 10)) > 5 * DAY).map(([k, d]) => (d ? `${jo(k)} ${md(String(d))}에서 멈춰 있습니다` : `${jo(k, '을', '를')} 불러오지 못했습니다`));
  return { all, rows, up, pick, week: wk && wk.L.length > 1 ? wk : null, top3: all.slice(0, 3), low, lowW: sum(low), knownW: sum(known), at, late };
}
const jo = (n, a = '이', b = '가') => { const c = n.charCodeAt(n.length - 1) - 44032; return n + (c >= 0 && c < 11172 && c % 28 ? a : b); };
