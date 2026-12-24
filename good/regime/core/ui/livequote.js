/* 지금 시세 공용 부품 (2026-12-23 석스님 "최대한 땡겨.. 모든 금융앱 동일")
     <script src="/core/ui/livequote.js?v=1"></script>
     const w = LiveQuote.watch(() => ['NVDA', '005930.KS'], (q, at) => { ... }, 5)     몇 초마다 부를지(기본 5초)
     w.now() 바로 한 번   w.stop() 그만
   q = {티커: {p 가격, chg 전일 대비 %, at 체결 시각(초), pc 전일 종가, o, h, l, open 지금 정규장 값인가}}, at = 그중 가장 새 체결 시각.
   티커는 야후 기호(BRK-B, 005930.KS, ^GSPC). 화면이 가려져 있거나 물은 종목의 장이 모두 닫혀 있으면 부르지 않는다(처음 한 번은 부름).
   서버가 안 되면 조용히 쉬었다 다시 하고 화면의 저장된 값을 건드리지 않는다. 바뀐 값이 있을 때만 알려 준다.
   화면 표시용이다. 매수·매도 판단과 점수는 확정 종가로 한다. 가격 옆에는 LiveQuote.stamp(x)로 시각을 적는다. */
(() => {
  const SRC = 'https://picker-api.3-34-169-45.sslip.io/quote?t=', ONCE = 120, KR = /\.K[SQ]$|^\^K[SQ]/, ALWAYS = /=X$|=F$|-USD$/;
  const zone = {}, part = (ms, tz) => { const f = zone[tz] ||= new Intl.DateTimeFormat('en-CA', {timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short'}), o = Object.fromEntries(f.formatToParts(new Date(ms)).map(p => [p.type, p.value])); return {day: `${o.year}-${o.month}-${o.day}`, min: +o.hour * 60 + +o.minute, off: /Sat|Sun/.test(o.weekday)} };
  const tz = t => KR.test(t) ? 'Asia/Seoul' : 'America/New_York';
  /* 정규장 시간인가. after: 마감 뒤 몇 분까지 볼지(마지막 값을 받으려고) */
  const open = (t, ms = Date.now(), after = 0) => { if (ALWAYS.test(t)) return true; const n = part(ms, tz(t)); return !n.off && (KR.test(t) ? n.min >= 540 && n.min < 930 + after : n.min >= 570 && n.min < 960 + after) };
  const clock = s => new Date(s * 1000).toLocaleTimeString('en-GB', {timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit'});
  /* 가격 옆에 적을 말. 장중이면 '05:31 시세'(한국 시각), 아니면 '12월 22일 종가'(그 시장 날짜) */
  const stamp = x => { if (!x?.at) return ''; if (x.open) return clock(x.at) + ' 시세'; const [, m, d] = part(x.at * 1000, tz(x.t || '')).day.split('-'); return `${+m}월 ${+d}일 종가` };
  const get = async list => {
    const syms = [...new Set(list.map(t => String(t || '').trim().toUpperCase()).filter(Boolean))], out = {}, jobs = [];
    for (let i = 0; i < syms.length; i += ONCE) jobs.push(syms.slice(i, i + ONCE));
    let good = 0;
    await Promise.all(jobs.map(async b => { try { const r = await fetch(SRC + encodeURIComponent(b.join(',')), {cache: 'no-store'}); if (!r.ok) return; const q = (await r.json()).q || {}; good++;
      for (const t of b) { const v = q[t]; if (v && v[0] > 0 && v[2]) out[t] = {t, p: +v[0], chg: v[1], at: +v[2], pc: v[3], o: v[4], h: v[5], l: v[6], open: open(t) && part(v[2] * 1000, tz(t)).day === part(Date.now(), tz(t)).day} } } catch {} }));
    return good ? out : null;
  };
  const watch = (syms, fn, every = 5) => {
    let timer, busy = false, dead = false, last = {}, fails = 0, next = 0;
    const run = async force => {
      if (dead || busy || document.hidden) return; const S = syms() || []; if (!S.length || !force && (Date.now() < next || !S.some(t => open(t, Date.now(), 20)))) return;
      busy = true;
      try { const q = await get(S); if (dead) return; if (!q) { fails++; next = Date.now() + Math.min(300, every * 2 ** fails) * 1e3; return }
        fails = 0; const key = t => q[t] && q[t].p + '|' + q[t].at + '|' + q[t].open; if (!Object.keys(q).some(t => last[t] !== key(t))) return;
        for (const t in q) last[t] = key(t); fn(q, Math.max(...Object.values(q).map(x => x.at))) } finally { busy = false }
    };
    const see = () => { if (!document.hidden) run(true) }; timer = setInterval(run, every * 1e3); document.addEventListener('visibilitychange', see); run(true);
    return {now: () => run(true), stop() { dead = true; clearInterval(timer); document.removeEventListener('visibilitychange', see) }};
  };
  const LiveQuote = {watch, get, open, stamp, clock}; if (typeof module !== 'undefined') module.exports = LiveQuote; else window.LiveQuote = LiveQuote;
})();
