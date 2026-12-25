/* 자산관리사 총자산(12/25 석스님 "시세 갱신은 빠르게 … 자산의 총액을 직관적으로 … 환율 잘 반영하고") — 계산만, 화면은 pb.js가 그린다.
   다른 모듈을 import하지 않는다. 줄 중간 // 주석 금지(지침). 종목·금액을 이 파일에 적지 않는다. 시험 core/wealth/test_total.mjs

   가격 규칙
   - 정규장이 열려 있으면 지금 값, 닫혀 있으면(밤·주말·휴장일) 그 시장의 마지막 정규장 종가. 시간외 값은 쓰지 않는다.
   - 환율은 주식 시장과 따로 움직이므로 늘 지금 값 하나를 모든 계좌에 똑같이 쓴다. 외환 시장이 쉬는 주말에는 마지막 값.
   - '지난 종가보다'의 환율 몫은 미국 직전 거래일의 환율과 견준다. 주가의 직전 종가와 같은 날이라야 원화로 바꾼 변화가 맞는다. */

const KST = 'Asia/Seoul', NYT = 'America/New_York';
const parts = (ms, tz) => Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, weekday: 'short', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(ms)).map((x) => [x.type, x.value]));
export const MK = { us: { tz: NYT, from: 570, to: 960, ko: '미국' }, kr: { tz: KST, from: 540, to: 930, ko: '국내' } };
export const mkOf = (sym) => (/\.(KS|KQ)$/.test(sym || '') ? 'kr' : 'us');

/** 그 시장이 지금 열려 있나. 시계로만 보면 휴장일과 반일장을 놓치므로, 연 지 30분이 지났는데 30분 안의 체결이 하나도 없으면 닫힌 것으로 본다.
    last = 그 시장 종목의 가장 새 체결(초). 아직 모르면(null) 시계만 본다 */
export function isOpen(mk, now, last = null) {
  const m = MK[mk], p = parts(now, m.tz), min = +p.hour * 60 + +p.minute;
  if (['Sat', 'Sun'].includes(p.weekday) || min < m.from || min > m.to) return false;
  return last == null || min < m.from + 30 || now / 1000 - last < 1800;
}
/** 외환 시장이 쉬는 때(한국 시간 토 07시~월 07시 무렵 — 뉴욕 금 17시~일 17시) */
export function fxOpen(now) {
  const p = parts(now, NYT), h = +p.hour;
  return !(p.weekday === 'Sat' || (p.weekday === 'Fri' && h >= 17) || (p.weekday === 'Sun' && h < 17));
}
/** 다시 물어볼 간격(ms). 장이 열려 있으면 5초, 환율만 움직이면 1분, 모두 쉬면 5분 */
export const every = (now, open) => (open ? 5e3 : fxOpen(now) ? 6e4 : 3e5);

/** 받은 환율을 써도 되나 — 저장된 값과 6% 넘게 다르거나 나흘 넘게 묵었으면 잘못 온 값으로 보고 저장된 값을 쓴다 */
export function goodFx(q, base, now) {
  return !!q && q.p > 0 && now / 1000 - q.at < 4 * 86400 && (!(base > 0) || Math.abs(q.p / base - 1) <= 0.06);
}
/** 날짜(YYYYMMDD)별 종가 목록에서 before보다 앞선 마지막 거래일 */
export const prevDay = (days, before) => { let r = null; for (const d of days) { if (d >= before) break; r = d; } return r; };
export const closeOn = (rows, day) => { let r = null; for (const [d, c] of rows) { if (d > day) break; r = c; } return r; };

/** 총자산 한 묶음. v = holdings.js valuate의 결과. 원화 합계와 '지난 종가보다'를 주가 몫·환율 몫으로 나눔(둘의 합 = day) */
export function assetOf(v) {
  const now = v.fx.now, was = v.fx.prev || now;
  let byFx = 0, day = 0;
  for (const r of v.rows) {
    if (!isFinite(r.dayChange)) continue;
    day += r.dayChange;
    if (r.cur === 'USD') byFx += (r.isCash ? r.qty : r.price != null && r.prev != null ? r.qty * r.prev : 0) * (now - was);
  }
  const base = v.total - day;
  return { total: v.total, krw: v.byCur.KRW, usd: v.byCur.USD, usdWon: v.byCur.USDinKRW, day, dayPct: base > 0 ? day / base : null, byStock: day - byFx, byFx };
}

const hm = (sec) => { const p = parts(sec * 1000, KST); return `${p.hour}:${p.minute}`; };
const md = (ymd) => `${+String(ymd).slice(4, 6)}월 ${+String(ymd).slice(6, 8)}일`;
/** 화면에 그대로 쓰는 시각 한 줄. mks = [{mk, open, at(초), day(YYYYMMDD)}] 가진 시장만. 예: "미국 12월 24일 종가 · 환율 1,333.0원(12월 25일 08:25)" */
export function stampOf(mks, fx, now) {
  const L = mks.filter((x) => x.day || x.at).map((x) => (x.open && x.at ? `${MK[x.mk].ko} ${hm(x.at)} 가격` : x.day ? `${MK[x.mk].ko} ${md(x.day)} 종가` : '')).filter(Boolean);
  const two = mks.length === 2 && mks.every((x) => !x.open && x.day) && mks[0].day === mks[1].day ? [`${mks.map((x) => MK[x.mk].ko).join('·')} ${md(mks[0].day)} 종가`] : L;
  if (fx?.now > 0) {
    const p = fx.at ? parts(fx.at * 1000, KST) : null, t = parts(now, KST), same = p && p.day === t.day && p.month === t.month;
    const when = p ? `${same ? '' : `${+p.month}월 ${+p.day}일 `}${p.hour}:${p.minute}` : fx.date ? md(fx.date) : '';
    two.push(`환율 ${fx.now.toLocaleString('ko-KR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })}원${when ? `(${when})` : ''}`);
  }
  return two.join(' · ');
}
