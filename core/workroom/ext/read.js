// gemini.google.com/usage 화면에 보이는 글에서 숫자 넷만 읽는다. 모양이 다르면 아무것도 보내지 않는다(0으로 적지 않음).
function rows(text, now) {
  const a = text.indexOf('현재 사용량'), b = text.indexOf('주간 한도', a);
  if (a < 0 || b < 0) return null;
  const one = (name, s) => {
    const u = s.match(/(\d{1,3}(?:\.\d+)?)% 사용됨/), r = s.match(/(?:(\d{1,2})월 (\d{1,2})일 )?(오전|오후) (\d{1,2}):(\d{2})에 초기화/);
    if (!u || !r || +u[1] > 100) return null;
    const t = new Date(now);
    t.setHours(+r[4] % 12 + (r[3] === '오후' ? 12 : 0), +r[5], 0, 0);
    if (r[1]) { t.setMonth(+r[1] - 1, +r[2]); if (t < now - 864e5) t.setFullYear(t.getFullYear() + 1); }
    else if (t < now) t.setDate(t.getDate() + 1);
    return {name, left_pct: Math.round((100 - u[1]) * 10) / 10, reset: t.toISOString()};
  };
  const w = [one('5시간', text.slice(a, b)), one('주간', text.slice(b, b + 200))];
  return w.every(Boolean) ? w : null;
}
if (typeof module !== 'undefined') module.exports = {rows};
else {
  let n = 0;
  const id = setInterval(() => {
    const w = rows(document.body.innerText, new Date());
    if (w || ++n > 20) { clearInterval(id); chrome.runtime.sendMessage({windows: w}); }
  }, 1000);
}
