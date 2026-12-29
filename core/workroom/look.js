/* 상황실을 여섯 크기, 세 경우로 띄워 왼쪽 「석스님 자리」, 남은 사용량, 연 창의 글이 잘리거나 밖으로 나가는지 본다. 비밀번호 앞 화면만 보는 화면 문(core/ui/gate)을 보탠다.
   node core/workroom/look.js [--engine chromium|webkit] [--out 그림 폴더]   (NODE_PATH에 playwright)
   작업 목록은 허브의 core/workroom/state.json, 넘김과 일정과 사용량은 아래에 적은 보기 값이다 */
const PW = require('playwright'), fs = require('fs'), http = require('http'), path = require('path'), os = require('os');
const A = process.argv, opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; }, HUB = path.resolve(__dirname, '../..'), ENG = opt('engine', 'chromium'), OUT = opt('out', path.join(os.tmpdir(), 'workroom-look')); fs.mkdirSync(OUT, { recursive: true });
const T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', webmanifest: 'application/json' }, H = 36e5, now = Date.now(), at = h => new Date(now + h * H).toISOString();
const step = (who, d, from, to, as) => ({ who, do: d, from: at(from), ...(to == null ? {} : { to: at(to) }), ...(as ? { as } : {}) }), pct = (who, wk, h5, more) => ({ who, at: at(-1), how: '공식', wk: { left: wk, reset: at(60) }, ...(h5 == null ? {} : { h5: { left: h5, reset: at(2) } }), ...more });
const usage = [pct('ca', 64), pct('cb', 0, null, { old: true, how: '계산값' }), pct('astra', 98), pct('gem', 55, 100), pct('muse', 49, null, { old: true }), { who: 'pickle', at: at(-1), how: '공식', day: { left: 90, reset: at(19) } },
  { who: 'api', name: '서버 API', at: at(-3), how: '계산값', mo: { left: 41.2, reset: at(63) }, usable: false, note: '남은 것은 우리가 정한 이달 예산입니다. 지금 쓸 수 있는 키는 없습니다' }];
const next = [{ at: at(46), t: '클로드 B가 쉬는 시간 끝' }, { at: at(51), t: '구구탑 2층부터 5층까지 만든 3D 원본을 저장소에…' }];
const relay = [{ id: 'a', title: '명화탐정', steps: [step('ca', '만들기', -11, -11), step('ca', '살피기', -11, -10.8), step('ca', '고치기', -10.8)] }, { id: 'b', title: '비트팡팡 외 6개', steps: [step('ca', '만들기', -11, -11), step('ca', '살피기', -11, -10.8), step('ca', '확인', -10.8, null, '디자인팀')] },
  { id: 'c', title: '새 브리프 첫 호', steps: [step('ca', '고치기', -11, -10.9), step('astra', '살피기', -10.9, -10.9), step('ca', '확인', -10.8, -9.8, '디자인팀')] }];
const fr = (id, title, who, state, h) => ({ id, title, by: '서버', at: at(h), src: '서버', state, last: at(h), runs: who ? [{ who, state: state === 'done' ? 'done' : 'work', at: at(h) }] : [], lines: [{ at: at(h), who: 'ca', text: title }], ...(state === 'done' ? { result: { text: '끝냄', at: at(h + .2) } } : who ? {} : { note: 'B 쉼, 12/31 07:00 뒤' }) });
const flows = { n: { flag: 0, work: 4, done: 23 }, rows: [fr('w1', '바깥 사례와 연락 체계 점검', 'grok', 'work', -.1), fr('w2', '주간 피드백', 'muse', 'work', -.2), fr('w3', '밀린 편지 대신 줍기', null, 'wait', -2), fr('w4', '성장 앨범 표지 기획', 'astra', 'work', -1), ...[1, 2, 3, 4, 5, 6].map(i => fr('d' + i, `점검 ${i}`, 'gem', 'done', -i))] };   // 실제 자료에 늘 있는 「지시 흐름」
const CASES = { '지금': { usage, next, relay, asks: [] }, '물음과 낮은 한도': { usage: usage.map(u => u.who === 'gem' ? pct('gem', 55, 6) : u), next, relay, asks: [{ id: 'q1', who: 'astra', state: 'open', at: at(-1), q: '구구탑 3층의 새 방 그림 두 가지 가운데 어느 쪽으로 할까요?', options: ['따뜻한 나무 방', '별이 보이는 방'] }] }, '빈 날': { usage: [], next: [], relay: [], asks: [] } };
{ const w = (task, h, more) => ({ state: 'work', kind: 'code', task, project: '서버에서 하는 일', since: at(h), last: at(0), live: true, src: '프로그램이 도는 것을 직접 확인', ...more }), rest = task => ({ state: 'rest', kind: 'rest', task, since: at(-1), last: at(0) });   // 12/29 상태 넷이 갈려 보이는지
  const base = { grok: rest('쉬는 중'), muse: rest('쉬는 중'), cb: rest('쉬는 중') };
  CASES['줄과 끊김'] = { usage, next, relay, asks: [], members: { ...base, ca: w('스레드에서 일하는 중 (스레드)', -.4, { project: '스레드에서 하는 일', also: [{ ...w('열어 둔 대화에서 일하는 중 (노트북)', -.2), project: '노트북에서 하는 일', sid: 'b7d58e9a' }] }),
    astra: { ...w('TOP100 회사 설명 채우기 외 2건', -.3), state: 'wait', live: false, project: '', why: '줄 서는 중', waiting_on: '서버 큰 자리(20:28부터 실적 레이더 카드 쓰기)' }, gem: { ...w('증권사 리포트 고르기 (노트북)', -.5), state: 'wait', why: '끊김', waiting_on: '노트북 소식(21:03에 끊김)' } } }; }
const SIZES = [['넓은 PC', 1920, 911], ['아이패드', 1366, 1024], ['낮은 아이패드', 1180, 820], ['세로 아이패드', 1024, 1366], ['휴대폰', 390, 844], ['작은 휴대폰', 360, 740]];
const see = () => {
  const bad = [], vis = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 0, t = e => e.innerText.replace(/\s+/g, ' ').slice(0, 30), g = document.createRange();
  if (document.documentElement.scrollWidth > innerWidth + 1) bad.push(`옆으로 넘침 ${document.documentElement.scrollWidth - innerWidth}px`);
  for (const box of document.querySelectorAll('.mc,#fuel,#lowp,#fuelm:not([hidden]) .mcard2')) { if (!vis(box)) continue; const B = box.getBoundingClientRect(); if (B.right > innerWidth + 1 || B.left < -1) bad.push('화면 밖 ' + t(box));
    const scroll = e => { for (; e && e !== box.parentElement; e = e.parentElement) if (/auto|scroll/.test(getComputedStyle(e).overflowY)) return true; return false; };
    const w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT); while (w.nextNode()) { const e = w.currentNode.parentElement; if (!w.currentNode.data.trim() || !vis(e)) continue; const cs = getComputedStyle(e), dots = cs.textOverflow === 'ellipsis' || cs.webkitLineClamp !== 'none' && cs.webkitLineClamp; if (dots) continue; g.selectNodeContents(w.currentNode);
      for (const r of g.getClientRects()) if (r.width > 1 && (r.left < B.left - 1 || r.right > B.right + 1 || !scroll(e) && r.bottom > B.bottom + 1)) { bad.push(`칸 밖 글 ${w.currentNode.data.trim().slice(0, 26)}`); break; } } }
  const F = document.querySelector('#flow .flist'); if (!F) bad.push('지시 흐름이 없음'); else if (vis(F.closest('#flow'))) { const L = F.getBoundingClientRect(), n = [...F.children].filter(e => { const r = e.getBoundingClientRect(); return r.height > 0 && r.top >= L.top - 1 && r.bottom <= L.bottom + 1; }).length; if (n < 2) bad.push(`지시 흐름에 온전히 보이는 줄 ${n}`); }
  return [...new Set(bad)];
};
(async () => {
  let no = 0, seen = 0; const b = await PW[ENG].launch(), st = JSON.parse(fs.readFileSync(path.join(HUB, 'core/workroom/state.json'), 'utf8'));
  await Promise.all(Object.entries(CASES).map(async ([k, v], i) => {   // 경우마다 서버를 따로 두고 함께 띄운다
  const s = http.createServer((q, r) => {
    let p = decodeURIComponent(q.url.split('?')[0]); const js = o => { r.setHeader('content-type', 'application/json'); r.end(JSON.stringify(o)); }, t = new Date().toISOString();
    if (p === '/api/radar/me') return js({ unlocked: true }); if (p === '/api/workroom/state' || p === '/core/workroom/state.json') return js({ ...st, at: t, built: t, updated: t, live: true, flows, ...v }); if (p.startsWith('/api/')) return js({ asks: v.asks, ok: true });
    if (p.endsWith('/')) p += 'index.html'; const f = path.join(HUB, p); if (!f.startsWith(HUB)) { r.statusCode = 403; return r.end(); }
    try { const b = fs.readFileSync(f); r.setHeader('content-type', T[p.split('.').pop()] || 'application/octet-stream'); r.end(b); } catch { r.statusCode = 404; r.end(); }
  });
  await new Promise(k => s.listen(0, '127.0.0.1', k)); const url = `http://127.0.0.1:${s.address().port}/workroom/`;
  for (const [n, w, h] of SIZES) {
    const cx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: i ? 1 : 2, hasTouch: true, isMobile: w < 640, locale: 'ko-KR', timezoneId: 'Asia/Seoul', serviceWorkers: 'block' }), p = await cx.newPage(), bad = [];   // 쪽을 새로 열어, 옮기다 끊긴 날씨 요청을 오류로 세지 않는다
    p.on('pageerror', e => { if (!/met\.no/.test(e.message)) bad.push('오류 ' + e.message); });
    await p.goto(url); await p.waitForSelector('.mc', { timeout: 30000 }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(3500); bad.push(...await p.evaluate(see)); seen++;
    await p.screenshot({ path: path.join(OUT, `${n}-${i}.png`) });
    if (await p.evaluate(() => { const f = document.querySelector('#fuel'); f?.click(); return !!f; })) { await p.waitForTimeout(300); bad.push(...(await p.evaluate(see)).map(x => '사용량 창: ' + x)); seen++; await p.screenshot({ path: path.join(OUT, `${n}-${i}-fuel.png`) }); } else if (v.usage.length) bad.push('남은 사용량이 보이지 않음');
    if (await p.evaluate(() => /노선도/.test(document.body.innerText))) bad.push('금융 노선도가 보임');
    if (bad.length) { no += bad.length; console.log(`${n} / ${k}\n  ` + [...new Set(bad)].join('\n  ')); } await cx.close();
  }
  s.close(); }));
  await b.close(); console.log(`${ENG}: 화면 ${seen}장, 걸린 것 ${no}건. 그림 ${OUT}`); process.exit(no ? 1 : 0);
})();
