/* 콜이 난 회사의 지금 시세. 서버가 모아 둔 값을 1분마다 읽는다(AI 없음). 장중에는 토스증권, 없으면 야후 값이다.
   콜은 하루 한 번 종가로만 정하고, 이 값은 선과의 거리를 보이는 데만 쓴다. */
window.TechLive = (() => {
  const URL = 'https://picker-api.3-34-169-45.sslip.io/quote?t=', got = new Map();
  let T = 0, run = 0;
  const when = s => new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(s * 1000));
  function watch(names, done) {
    clearTimeout(T); const me = ++run;
    if (!names.length || location.origin !== 'https://seoks.app') return;
    (async function tick() {
      if (!document.hidden) try {
        const q = (await (await fetch(URL + encodeURIComponent(names.slice(0, 120).join(',')), { cache: 'no-store', signal: AbortSignal.timeout(8000) })).json()).q || {};
        if (me !== run) return;
        for (const [t, v] of Object.entries(q)) if (v[0] > 0 && v[2]) got.set(t, { p: +v[0], at: +v[2] });
        done();
      } catch { /* 서버가 바쁘면 있던 값을 그대로 둔다 */ }
      if (me === run) T = setTimeout(tick, 60000);
    })();
  }
  return { watch, get: t => got.get(t), when };
})();
