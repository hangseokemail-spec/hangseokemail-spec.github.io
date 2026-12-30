/* 상황실을 여섯 크기, 세 경우로 띄워 왼쪽 「석스님 자리」, 남은 사용량, 연 창의 글이 잘리거나 밖으로 나가는지 본다. 비밀번호 앞 화면만 보는 화면 문(core/ui/gate)을 보탠다.
   node core/workroom/look.js [--engine chromium|webkit] [--out 그림 폴더]   (NODE_PATH에 playwright)
   작업 목록은 허브의 core/workroom/state.json, 넘김과 일정과 사용량은 아래에 적은 보기 값이다 */
const PW = require('playwright'), fs = require('fs'), http = require('http'), path = require('path'), os = require('os');
const A = process.argv, opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; }, HUB = path.resolve(__dirname, '../..'), ENG = opt('engine', 'chromium'), OUT = opt('out', path.join(os.tmpdir(), 'workroom-look')); fs.mkdirSync(OUT, { recursive: true });
const T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', webmanifest: 'application/json' }, H = 36e5, now = Date.now(), at = h => new Date(now + h * H).toISOString();
const step = (who, d, from, to, as) => ({ who, do: d, from: at(from), ...(to == null ? {} : { to: at(to) }), ...(as ? { as } : {}) }), pct = (who, wk, h5, more) => ({ who, at: at(-1), how: '공식', wk: { left: wk, reset: at(60) }, ...(h5 == null ? {} : { h5: { left: h5, reset: at(2) } }), ...more });
const usage = [pct('ca', 64), { ...pct('cb', 0, null, { old: true, how: '계산값' }), wk: { left: 0, reset: at(46) } }, pct('astra', 98), pct('gem', 55, 100), pct('muse', 49, null, { old: true }), { who: 'pickle', at: at(-1), how: '공식', day: { left: 90, reset: at(19) } },
  { who: 'api', name: '서버 API', at: at(-3), how: '계산값', mo: { left: 41.2, reset: at(63) }, usable: false, note: '남은 것은 우리가 정한 이달 예산입니다. 지금 쓸 수 있는 키는 없습니다' }];
const day = n => new Date(now + 9 * H + n * 24 * H).toISOString().slice(0, 10), cr = (name, cur, left, given, expires, usable, note = '', resets = null) => ({ id: name, name, cur, left, given, expires, usable, note, resets });   // 지어낸 금액
const credits = { at: at(0), old: false, items: [cr('오픈AI 받은 크레딧', 'USD', 60.5, 100, day(5), true), cr('오픈AI 충전', 'USD', 20, 20, day(300), true), cr('구글 AI 프로 크레딧', 'KRW', 25000, 40000, day(200), false, '이달 지출 한도를 넘음'), cr('클로드 A', 'USD', null, 200, null, false, '이달 한도를 다 씀', day(2))] };
const next = [{ at: at(46), t: '클로드 B가 쉬는 시간 끝' }, { at: at(51), t: '구구탑 2층부터 5층까지 만든 3D 원본을 저장소에…' }];
const relay = [{ id: 'a', title: '명화탐정', steps: [step('ca', '만들기', -11, -11), step('astra', '살피기', -11, -10.7), step('ca', '고치기', -10.7)] }, { id: 'b', title: '비트팡팡 외 6개', steps: [step('ca', '만들기', -11, -11), step('ca', '살피기', -11, -10.8), step('ca', '확인', -10.8, null, '디자인팀')] },
  { id: 'c', title: '새 브리프 첫 호', steps: [step('ca', '고치기', -11, -10.9), step('astra', '살피기', -10.9, -10.9), step('ca', '확인', -10.8, -9.8, '디자인팀')] }];
const fr = (id, title, who, state, h) => ({ id, title, by: '서버', at: at(h), src: '서버', state, last: at(h), runs: who ? [{ who, state: state === 'done' ? 'done' : 'work', at: at(h) }] : [], lines: [{ at: at(h), who: 'ca', text: title }], ...(state === 'done' ? { result: { text: '끝냄', at: at(h + .2) } } : who ? {} : { note: 'B 쉬는 중' }) });
const flows = { n: { flag: 0, work: 4, done: 23 }, rows: [fr('w1', '바깥 사례와 연락 체계 점검', 'grok', 'work', -.1), fr('w2', '주간 피드백', 'muse', 'work', -.2), fr('w3', '밀린 편지 대신 줍기', null, 'wait', -2), fr('w4', '성장 앨범 표지 기획', 'astra', 'work', -1), ...[1, 2, 3, 4, 5, 6].map(i => fr('d' + i, `점검 ${i}`, 'gem', 'done', -i))] };   // 실제 자료에 늘 있는 「지시 흐름」
const todo = [['자산관리사에서 「빠른 답」과 「여럿이 의논」으로 한 번씩 물어보기', 'https://seoks.app/wealth/'], ['3D 견본을 아이패드로 보고 말씀하기', 'https://seoks.app/'], ['저녁에 집에서 오픈AI 키 넣기', '', '집 컴퓨터의 로그인카드 폴더'], ['화면 캡처 올리기', '', '이 프로젝트 채팅에 올리기']].map(([t, url, where], i) => ({ id: 't' + i, t, at: at(-1), url, where }));   // 넷(그 밖에 1가지)과 하나를 함께 본다
const CASES = { '지금': { todo, usage: usage.filter(u => u.who !== 'api'), credits, next, relay, asks: [] }, '물음과 낮은 한도': { usage: usage.map(u => u.who === 'gem' ? pct('gem', 55, 6) : u), next, relay, asks: [{ id: 'q1', who: 'astra', state: 'open', at: at(-1), q: '구구탑 3층의 새 방 그림 두 가지 가운데 어느 쪽으로 할까요?', options: ['따뜻한 나무 방', '별이 보이는 방'] }] }, '빈 날': { usage: [], next: [], relay: [], asks: [] } };
{ const w = (task, h, more) => ({ state: 'work', kind: 'code', task, project: '서버에서 하는 일', since: at(h), last: at(0), live: true, src: '프로그램이 도는 것을 직접 확인', ...more }), rest = task => ({ state: 'rest', kind: 'rest', task, since: at(-1), last: at(0) });   // 12/29 상태 넷이 갈려 보이는지
  const base = { grok: rest('쉬는 중'), muse: rest('쉬는 중'), cb: rest('쉬는 중') };
  CASES['줄과 끊김'] = { todo: todo.slice(2, 3), usage, next, relay, asks: [], members: { ...base, ca: w('스레드에서 일하는 중 (스레드)', -.4, { project: '스레드에서 하는 일', also: [{ ...w('열어 둔 대화에서 일하는 중 (노트북)', -.2), project: '노트북에서 하는 일', sid: 'b7d58e9a' }] }),
    astra: { ...w('TOP100 회사 설명 채우기 외 2건', -.3), state: 'wait', live: false, project: '', why: '줄 서는 중', waiting_on: '서버 큰 자리(20:28부터 실적 레이더 카드 쓰기)' }, gem: { ...w('증권사 리포트 고르기 (노트북)', -.5), state: 'wait', why: '끊김', waiting_on: '노트북 소식(21:03에 끊김)' } } }; }
/* 노선도: 지금 작업표로 만든 것, 고장과 늦음을 섞은 것, 자산관리가 켜져 여섯이 된 것을 경우마다 돌려 쓴다 */
const mapOf = k => JSON.parse(require('child_process').execFileSync('python3', [path.join(__dirname, 'test_map_state.py'), 'show', String(k)], { encoding: 'utf8' }));
const SIZES = [['넓은 PC', 1920, 911], ['아이패드', 1366, 1024], ['낮은 아이패드', 1180, 820], ['세로 아이패드', 1024, 1366], ['휴대폰', 390, 844], ['작은 휴대폰', 360, 740]];
const see = () => {
  const bad = [], vis = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 0, t = e => e.innerText.replace(/\s+/g, ' ').slice(0, 30), g = document.createRange();
  if (document.documentElement.scrollWidth > innerWidth + 1) bad.push(`옆으로 넘침 ${document.documentElement.scrollWidth - innerWidth}px`);
  const active = document.querySelectorAll('.map .ch.k-work:not(.dying)').length;
  if (Number(document.querySelector('.mgoing > h3 em')?.textContent) !== active) bad.push('하는 일과 지도 수가 다름');
  if (document.querySelector('#fuel [data-leader]') && vis(document.querySelector('#blead'))) bad.push('대장 칸이 두 개');
  for (const id of ['w1', 'w2', 'w4']) {
    const who = { w1: '그록', w2: '뮤즈', w4: '아스트라' }[id];
    if (document.querySelector(`#flow [data-id="${id}"] .fr.w`) && ![...document.querySelectorAll('.map .ch.k-work .tag')].some(t => t.textContent.startsWith(who))) bad.push(who + '의 지시 흐름과 지도가 다름');
  }
  for (const box of document.querySelectorAll('.mc,#fuel,#lowp,#fuelm:not([hidden]) .mcard2')) { if (!vis(box)) continue; const B = box.getBoundingClientRect(); if (B.right > innerWidth + 1 || B.left < -1) bad.push('화면 밖 ' + t(box));
    const scroll = e => { for (; e && e !== box.parentElement; e = e.parentElement) if (/auto|scroll/.test(getComputedStyle(e).overflowY)) return true; return false; };
    const w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT); while (w.nextNode()) { const e = w.currentNode.parentElement; if (!w.currentNode.data.trim() || !vis(e)) continue; const cs = getComputedStyle(e), dots = cs.textOverflow === 'ellipsis' || cs.webkitLineClamp !== 'none' && cs.webkitLineClamp; if (dots) continue; g.selectNodeContents(w.currentNode);
      for (const r of g.getClientRects()) if (r.width > 1 && (r.left < B.left - 1 || r.right > B.right + 1 || !scroll(e) && r.bottom > B.bottom + 1)) { bad.push(`칸 밖 글 ${w.currentNode.data.trim().slice(0, 26)}`); break; } } }
  const F = document.querySelector('#flow .flist'); if (!F) bad.push('지시 흐름이 없음'); else if (vis(F.closest('#flow'))) { const L = F.getBoundingClientRect(), n = [...F.children].filter(e => { const r = e.getBoundingClientRect(); return r.height > 0 && r.top >= L.top - 1 && r.bottom <= L.bottom + 1; }).length; if (n < 2) bad.push(`지시 흐름에 온전히 보이는 줄 ${n}`); }
  if ([...document.querySelectorAll('.map .ch')].some(e => ['', '::before', '::after'].some(q => /\d%/.test(getComputedStyle(e.querySelector('.tag'), q || null).content) || !q && /\d%/.test(e.innerText)))) bad.push('지도 이름표에 남은 사용량');   // 12/30 석스님 "밑에만 표기하면 됨"
  /* 지도를 가로지르는 선과 화살표는 없다(12/30 석스님 "이런 이상한 화살표 같은거 생기지 않게 해"). 해와 달 그림만 빼고, 지도 위에 그린 선을 모두 본다 */
  for (const e of document.querySelectorAll('#map svg :is(path,line,polyline,polygon)')) { if (e.closest('.orb,defs,mask') || !vis(e.ownerSVGElement)) continue; const r = e.getBoundingClientRect(); if (Math.hypot(r.width, r.height) > 60) bad.push('지도 위에 선이나 화살표'); }
  return [...new Set(bad)];
};
(async () => {
  let no = 0, seen = 0; const b = await PW[ENG].launch(), st = JSON.parse(fs.readFileSync(path.join(HUB, 'core/workroom/state.json'), 'utf8').replace(/두 번째 시각\(code\) [\w-]+/g, '증권사 리포트 고르기'));
  await Promise.all(Object.entries(CASES).map(async ([k, v], i) => { const map = mapOf(i % 3);   // 경우마다 서버를 따로 두고 함께 띄운다
  const s = http.createServer((q, r) => {
    let p = decodeURIComponent(q.url.split('?')[0]); const js = o => { r.setHeader('content-type', 'application/json'); r.end(JSON.stringify(o)); }, t = new Date().toISOString();
    if (p === '/api/radar/me') return js({ unlocked: true }); if (p === '/api/workroom/state' || p === '/core/workroom/state.json') return js({ ...st, at: t, built: t, updated: t, live: true, flows, map, ...v }); if (p.startsWith('/api/')) return js({ asks: v.asks, ok: true });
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
    /* 금융 노선도(12/30 석스님 "금융노선도는 언제 붙여?"): 이름표끼리 겹치거나 지도 밖으로 나가지 않는지, 정거장마다 창이 열리는지 */
    if (map) { await p.evaluate(() => { const m = document.querySelector('#fuelm'); if (m) m.hidden = true; document.querySelector('#seg [data-v=rail]').click(); }); await p.waitForTimeout(700); seen++; await p.screenshot({ path: path.join(OUT, `${n}-${i}-rail.png`) });
      bad.push(...await p.evaluate(() => { const out = [], B = document.querySelector('#mapbox').getBoundingClientRect(), L = [...document.querySelectorAll('.stn .nm,.stn .ln,.wkey,#seg,#stale')].map(e => [e.innerText.replace(/\s+/g, ' '), e.getBoundingClientRect()]).filter(x => x[1].width);
        if (!document.querySelector('.stn')) out.push('노선도에 정거장이 없음');
        L.forEach(([t, r], i) => { if (r.left < B.left || r.right > B.right || r.top < B.top || r.bottom > B.bottom) out.push('노선도 밖 ' + t); L.slice(i + 1).forEach(([u, q]) => { if (r.left < q.right - 1 && r.right > q.left + 1 && r.top < q.bottom - 1 && r.bottom > q.top + 1) out.push(`노선도 겹침 ${t} / ${u}`); }); }); return out; }));
      for (const id of await p.$$eval('.stn', E => E.map(e => e.dataset.stop))) { await p.evaluate(id => document.querySelector(`.stn[data-stop=${id}]`).click(), id); const o = await p.evaluate(() => { const c = document.querySelector('#stopm .mcard2'), r = c?.getBoundingClientRect(); return !c ? '창이 안 열림' : r.right > innerWidth + 1 || r.bottom > innerHeight + 1 || c.scrollWidth > c.clientWidth + 1 ? '창이 넘침' : ''; }); if (o) bad.push(`노선도 ${id} ${o}`); if (id === 'data') await p.screenshot({ path: path.join(OUT, `${n}-${i}-rail-open.png`) }); await p.evaluate(() => { document.querySelector('#stopm').hidden = true; }); } }
    if (bad.length) { no += bad.length; console.log(`${n} / ${k}\n  ` + [...new Set(bad)].join('\n  ')); } await cx.close();
  }
  s.close(); }));
  await b.close(); console.log(`${ENG}: 화면 ${seen}장, 걸린 것 ${no}건. 그림 ${OUT}`); process.exit(no ? 1 : 0);
})();
