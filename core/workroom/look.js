/* 상황실을 여섯 크기, 네 경우로 띄워 두 판(하실 일, 하는 일), 남은 사용량, 연 창의 글이 잘리거나 밖으로 나가는지 본다. 비밀번호 앞 화면만 보는 화면 문(core/ui/gate)을 보탠다.
   node core/workroom/look.js [--engine chromium|webkit] [--out 그림 폴더]   (NODE_PATH에 playwright)
   작업 목록은 허브의 core/workroom/state.json, 두 판의 줄과 사용량은 아래에 적은 보기 값이다 */
const PW = require('playwright'), fs = require('fs'), http = require('http'), path = require('path'), os = require('os');
const A = process.argv, opt = (k, d) => { const i = A.indexOf('--' + k); return i < 0 ? d : A[i + 1]; }, HUB = path.resolve(__dirname, '../..'), ENG = opt('engine', 'chromium'), OUT = opt('out', path.join(os.tmpdir(), 'workroom-look')); fs.mkdirSync(OUT, { recursive: true });
const T = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', webmanifest: 'application/json' }, H = 36e5, now = Date.now(), at = h => new Date(now + h * H).toISOString();
const pct = (who, wk, h5, more) => ({ who, at: at(-1), how: '공식', wk: { left: wk, reset: at(60) }, ...(h5 == null ? {} : { h5: { left: h5, reset: at(2) } }), ...more });
const usage = [pct('ca', 64), { ...pct('cb', 0, null, { old: true, how: '계산값' }), wk: { left: 0, reset: at(46) } }, pct('astra', 98), pct('gem', 55, 100, { chat: pct('x', 80, 90) }), pct('gem-claude', 50, 0), pct('astra-b', 33, 23), pct('grok', 38), pct('muse', 49, null, { old: true }), { who: 'pickle', at: at(-1), how: '공식', day: { left: 90, reset: at(19) } },
  { who: 'api', name: '서버 API', at: at(-3), how: '계산값', mo: { left: 41.2, reset: at(63) }, usable: false, note: '남은 것은 우리가 정한 이달 예산입니다. 지금 쓸 수 있는 키는 없습니다' }];
const day = n => new Date(now + 9 * H + n * 24 * H).toISOString().slice(0, 10), cr = (name, cur, left, given, expires, usable, note = '', resets = null) => ({ id: name, name, cur, left, given, expires, usable, note, resets });   // 지어낸 금액
const credits = { at: at(0), old: false, items: [cr('오픈AI 받은 크레딧', 'USD', 60.5, 100, day(5), true), cr('오픈AI 충전', 'USD', 20, 20, day(300), true), cr('구글 AI 프로 크레딧', 'KRW', 25000, 40000, day(200), false, '이달 지출 한도를 넘음'), cr('클로드 A', 'USD', null, 200, null, false, '이달 한도를 다 씀', day(2))] };
const todo = [['자산관리사에서 「빠른 답」과 「여럿이 의논」으로 한 번씩 물어보기', 'https://seoks.app/wealth/'], ['3D 견본을 아이패드로 보고 말씀하기', 'https://seoks.app/'], ['저녁에 집에서 오픈AI 키 넣기', '', '집 컴퓨터의 로그인카드 폴더'], ['화면 캡처 올리기', '', '이 프로젝트 채팅에 올리기']].map(([t, url, where], i) => ({ id: 't' + i, t, at: at(-1), url, where }));   // 넷(그 밖에 1가지)과 하나를 함께 본다
/* 한 줄기(core/workroom/now.py)가 만드는 모양 그대로. 막힌 것, 하는 중, 물음, 차례, 조용함, 끝남이 한 번씩은 나온다 */
const R = (id, who, t, st, h, where = '스레드', more) => ({ id, who, t, where, st, since: at(h), seen: at(0), ...more });
const WORK = [R('aaaaaaa1', 'cb', '상황실이 모든 일을 실시간으로 보이기', 'work', -.2), R('aaaaaaa2', 'cb', '내일 창간호 내기', 'work', -.6), R('aaaaaaa3', 'cb', '이름을 아직 모르는 일', 'work', -.1), R('job-1', 'astra', 'TOP100 회사 설명 채우기', 'work', -.3, '서버'), R('pc-1', 'ca', '열어 둔 대화에서 일하는 중', 'work', -.4, '집 컴퓨터'),
  R('aaaaaaa4', 'cb', '나만의 금융 홈페이지 만들기', 'ask', -1, '스레드', { q: '고르기' }), R('line-1', 'gem', '증권사 리포트 고르기', 'line', -.2, '서버'), R('aaaaaaa5', 'cb', '앱마다 음악 켜기 끄기 버튼 넣기', 'quiet', -1.5), R('aaaaaaa9', 'cb', '금융 전체 루틴 계획 세우기', 'soon', -.07), R('aaaaaaa6', 'cb', '수노로 쓸 노래 많이 만들기', 'done', -.5), R('aaaaaaa7', 'cb', '리서치 엮어 분석 기사 쓰기', 'unk', -2), R('aaaaaaa8', 'cb', '공시 묻는 법 정리하기', 'unk', -5)];
const nowOf = (work, todo, bad = []) => ({ v: 'x' + work.length, at: at(0), work, todo, bad, jobs: [], n: {}, links: [] });
const memOf = work => { const M = {}; for (const r of work.filter(r => r.st === 'work' || r.st === 'lost')) { const o = { state: r.st === 'work' ? 'work' : 'wait', kind: 'code', task: r.t, project: r.where + '에서 하는 일', since: r.since, last: at(0), sid: r.id.slice(-8), live: true, ...(r.st === 'lost' ? { why: '끊김' } : {}) }; M[r.who] ? (M[r.who].also ??= []).push(o) : M[r.who] = o; } for (const k of ['ca', 'cb', 'astra', 'gem', 'grok', 'muse', 'pickle']) M[k] ??= { state: 'rest', kind: 'rest', task: '쉬는 중', since: at(-1), last: at(0) }; return M; };
/* 실제처럼 크레딧이 있으면 서버 API 줄은 뺀다(extra.py build). 「물음과 낮은 한도」만 그 줄을 함께 본다 */
const mk = (work, o) => ({ usage: usage.filter(u => u.who !== 'api'), credits, asks: [], todo: [], now: nowOf(work, o.todo || [], o.bad), members: memOf(work), ...o });
const many = [...WORK, ...['레이더 카드 쓰기', '종가 받기', '지표 다섯 고르기', '회사 글 만들기', '차트 다시 그리기', '리포트 읽기'].map((t, i) => R('bbbbbbb' + i, i % 2 ? 'cb' : 'ca', t, 'work', -.1 * i - .1))];
const CASES = { '지금': mk(WORK, { todo }), '물음과 낮은 한도': mk(WORK.slice(0, 4), { usage: usage.map(u => u.who === 'gem' ? pct('gem', 55, 6) : u), todo: todo.slice(0, 1), asks: [{ id: 'q1', who: 'astra', state: 'open', at: at(-1), q: '구구탑 3층의 새 방 그림 두 가지 가운데 어느 쪽으로 할까요?', options: [{ k: 'A', t: '따뜻한 나무 방', rec: true }, { k: 'B', t: '별이 보이는 방' }] }] }), '빈 날': mk([], { usage: [], credits: null }),
  '막힘과 많음': mk([R('lost-1', 'ca', '열어 둔 대화에서 일하는 중', 'lost', -.3, '노트북'), ...many], { todo: todo.slice(2, 3), bad: [{ id: 'b1', t: '국내 종가 받기', why: '세 번 이어서 실패', since: at(-2), who: 'gem' }] }) };
/* 노선도: 지금 작업표로 만든 것, 고장과 늦음을 섞은 것, 자산관리가 켜져 여섯이 된 것을 경우마다 돌려 쓴다 */
const mapOf = k => JSON.parse(require('child_process').execFileSync('python3', [path.join(__dirname, 'test_map_state.py'), 'show', String(k)], { encoding: 'utf8' }));
const SIZES = [['넓은 PC', 1920, 911], ['아이패드', 1366, 1024], ['낮은 아이패드', 1180, 820], ['세로 아이패드', 1024, 1366], ['휴대폰', 390, 844], ['작은 휴대폰', 360, 740]].filter(s => !opt('size') || opt('size').split(',').includes(s[0]));
const see = () => {
  const bad = [], vis = e => e.checkVisibility({ visibilityProperty: true, opacityProperty: true }) && e.getBoundingClientRect().width > 0, t = e => e.innerText.replace(/\s+/g, ' ').slice(0, 30), g = document.createRange();
  if (document.documentElement.scrollWidth > innerWidth + 1) bad.push(`옆으로 넘침 ${document.documentElement.scrollWidth - innerWidth}px`);
  const active = document.querySelectorAll('.map .ch.k-work:not(.dying)').length, said = Number(document.querySelector('.mgoing .c-ok b')?.textContent);
  if (said !== active) bad.push(`하는 일 ${said}, 지도 ${active}`);
  const D = document.documentElement; if (D.scrollHeight > innerHeight + 1) bad.push(`아래로 넘침 ${D.scrollHeight - innerHeight}px`);
  const F = document.querySelector('.bar')?.getBoundingClientRect(); if (F?.width) for (const e of document.querySelectorAll('.mc')) { const r = e.getBoundingClientRect(); if (r.width && r.bottom > F.top + 1 && r.top < F.bottom && r.right > F.left + 1 && r.left < F.right - 1) bad.push(`남은 사용량에 가린 칸 ${Math.round(r.bottom - F.top)}px`); }
  const bar = document.querySelector('.bar'); if (innerWidth >= 1500 && bar.scrollHeight > bar.clientHeight + 1) bad.push(`남은 사용량이 아래로 잘림 ${bar.scrollHeight - bar.clientHeight}px`);
  const MB = document.querySelector('#mapbox').getBoundingClientRect(); if (innerWidth > innerHeight && MB.width < innerWidth / 2) bad.push('집이 화면 가로의 절반이 안 됨');
  for (const e of document.querySelectorAll('#work .nl')) if (e.clientHeight < 100 && e.scrollHeight > e.clientHeight) bad.push(`하는 일 칸이 낮음 ${e.clientHeight}px`);
  if (document.querySelector('#fuel [data-leader]') && vis(document.querySelector('#blead'))) bad.push('대장 칸이 두 개');
  for (const box of document.querySelectorAll('.mc,#fuel,#lowp,#fuelm:not([hidden]) .mcard2')) { if (!vis(box)) continue; const B = box.getBoundingClientRect(); if (B.right > innerWidth + 1 || B.left < -1) bad.push('화면 밖 ' + t(box));
    const scroll = e => { for (; e && e !== box.parentElement; e = e.parentElement) if (/auto|scroll/.test(getComputedStyle(e).overflowY)) return true; return false; };
    const w = document.createTreeWalker(box, NodeFilter.SHOW_TEXT); while (w.nextNode()) { const e = w.currentNode.parentElement; if (!w.currentNode.data.trim() || !vis(e)) continue; const cs = getComputedStyle(e), dots = cs.textOverflow === 'ellipsis' || cs.webkitLineClamp !== 'none' && cs.webkitLineClamp; if (dots) continue; g.selectNodeContents(w.currentNode);
      for (const r of g.getClientRects()) if (r.width > 1 && (r.left < B.left - 1 || r.right > B.right + 1 || !scroll(e) && r.bottom > B.bottom + 1)) { bad.push(`칸 밖 글 ${w.currentNode.data.trim().slice(0, 26)}`); break; } } }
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
    if (p === '/api/radar/me') return js({ unlocked: true }); if (p === '/api/workroom/state' || p === '/core/workroom/state.json') return js({ ...st, at: t, built: t, updated: t, live: true, map, ...v });
    if (p === '/api/workroom/tick') return js({ ...v.now, at: t }); if (p.startsWith('/api/')) return js({ asks: v.asks, ok: true });
    if (p.endsWith('/')) p += 'index.html'; const f = path.join(HUB, p); if (!f.startsWith(HUB)) { r.statusCode = 403; return r.end(); }
    try { const b = fs.readFileSync(f); r.setHeader('content-type', T[p.split('.').pop()] || 'application/octet-stream'); r.end(b); } catch { r.statusCode = 404; r.end(); }
  });
  await new Promise(k => s.listen(0, '127.0.0.1', k)); const url = `http://127.0.0.1:${s.address().port}/workroom/`;
  for (const [n, w, h] of SIZES) {
    const cx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: i ? 1 : 2, hasTouch: true, isMobile: w < 640, locale: 'ko-KR', timezoneId: 'Asia/Seoul', serviceWorkers: 'block' }), p = await cx.newPage(), bad = [];   // 쪽을 새로 열어, 옮기다 끊긴 날씨 요청을 오류로 세지 않는다
    p.on('pageerror', e => { if (!/met\.no/.test(e.message)) bad.push('오류 ' + e.message); });
    await p.addInitScript(() => { window.WRTICK = 1; }); await p.goto(url); await p.waitForSelector('.mc', { timeout: 30000 }); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(3500); bad.push(...await p.evaluate(see)); seen++;
    await p.screenshot({ path: path.join(OUT, `${n}-${i}.png`) });
    if (await p.evaluate(() => { const f = document.querySelector('#fuel'); f?.click(); return !!f; })) { await p.waitForTimeout(300); bad.push(...(await p.evaluate(see)).map(x => '사용량 창: ' + x)); seen++; await p.screenshot({ path: path.join(OUT, `${n}-${i}-fuel.png`) }); } else if (v.usage.length) bad.push('남은 사용량이 보이지 않음');
    /* 금융 노선도(12/30 석스님 "금융노선도는 언제 붙여?"): 이름표끼리 겹치거나 지도 밖으로 나가지 않는지, 정거장마다 창이 열리는지 */
    if (map) { await p.evaluate(() => { const m = document.querySelector('#fuelm'); if (m) m.hidden = true; document.querySelector('#seg [data-v=rail]').click(); }); await p.waitForTimeout(700); seen++; await p.screenshot({ path: path.join(OUT, `${n}-${i}-rail.png`) });
      bad.push(...await p.evaluate(() => { const out = [], B = document.querySelector('#mapbox').getBoundingClientRect(), L = [...document.querySelectorAll('.stn .nm,.stn .ln,.tell,.core,.wkey,#seg,#stale,#lowp')].map(e => [e.innerText.replace(/\s+/g, ' '), e.getBoundingClientRect()]).filter(x => x[1].width);
        if (!document.querySelector('.stn')) out.push('노선도에 정거장이 없음');
        const c = document.querySelector('#r-live'), run = document.querySelector('.stn.s-run'); if (run && c && !c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(x => x)) out.push('도는 작업이 있는데 열차가 안 보임');
        L.forEach(([t, r], i) => { if (r.left < B.left || r.right > B.right || r.top < B.top || r.bottom > B.bottom) out.push('노선도 밖 ' + t); L.slice(i + 1).forEach(([u, q]) => { if (r.left < q.right - 1 && r.right > q.left + 1 && r.top < q.bottom - 1 && r.bottom > q.top + 1) out.push(`노선도 겹침 ${t} / ${u}`); }); }); return out; }));
      for (const id of await p.$$eval('.stn', E => E.map(e => e.dataset.stop))) { await p.evaluate(id => document.querySelector(`.stn[data-stop=${id}]`).click(), id); const o = await p.evaluate(() => { const c = document.querySelector('#stopm .mcard2'), r = c?.getBoundingClientRect(); return !c ? '창이 안 열림' : r.right > innerWidth + 1 || r.bottom > innerHeight + 1 || c.scrollWidth > c.clientWidth + 1 ? '창이 넘침' : ''; }); if (o) bad.push(`노선도 ${id} ${o}`); if (id === 'data') await p.screenshot({ path: path.join(OUT, `${n}-${i}-rail-open.png`) }); await p.evaluate(() => { document.querySelector('#stopm').hidden = true; }); } }
    if (bad.length) { no += bad.length; console.log(`${n} / ${k}\n  ` + [...new Set(bad)].join('\n  ')); } await cx.close();
  }
  s.close(); }));
  /* 실시간: 서버의 줄기가 바뀌면 몇 초 안에 그 줄이 나타나고 사라지나, 답이 끊기면 끊겼다고 하나 */
  if (!A.includes('--still')) { let L = WORK.slice(0, 2), dead = false;
    const s = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); const js = o => { r.setHeader('content-type', 'application/json'); r.end(JSON.stringify(o)); }, c = mk(L, {}), t = new Date().toISOString();
      if (dead && p.startsWith('/api/')) { r.statusCode = 502; return r.end(); } if (p === '/api/radar/me') return js({ unlocked: true }); if (p === '/api/workroom/tick') return js({ ...c.now, v: L.map(r => r.id).join(), at: t }); if (/state(\.json)?$/.test(p)) return js({ ...st, ...c, at: t, updated: t, live: true }); if (p.startsWith('/api/')) return js({ ok: true });
      if (p.endsWith('/')) p += 'index.html'; try { const b = fs.readFileSync(path.join(HUB, p)); r.setHeader('content-type', T[p.split('.').pop()] || 'application/octet-stream'); r.end(b); } catch { r.statusCode = 404; r.end(); } });
    await new Promise(k => s.listen(0, '127.0.0.1', k)); const p = await (await b.newContext({ viewport: { width: 1366, height: 1024 }, serviceWorkers: 'block' })).newPage(); await p.addInitScript(() => { window.WRTICK = 1; }); await p.goto(`http://127.0.0.1:${s.address().port}/workroom/`); await p.waitForSelector('#work .nr');
    const sec = async (f, a, max) => { const t = Date.now(); try { await p.waitForFunction(f, a, { timeout: max }); return ((Date.now() - t) / 1000).toFixed(1) + '초'; } catch { no++; return '안 됨'; } }, has = ([t, on]) => document.querySelector('#work').innerText.includes(t) === on, n = k => document.querySelectorAll('.map .ch.k-work:not(.dying)').length === k;
    L = [...L, R('ccccccc1', 'astra', '새로 시작한 일', 'work', 0, '서버')]; const a = await sec(has, ['새로 시작한 일', true], 6000), m = await sec(n, 3, 6000); L = L.slice(1); const z = await sec(has, [WORK[0].t, false], 6000); dead = true; const c = await sec(() => document.body.classList.contains('cut') && /끊김/.test(document.querySelector('#src').innerText), null, 25000);
    console.log(`실시간: 새 일이 줄에 ${a}, 집 그림에 ${m} 더, 끝난 일이 사라지기 ${z}, 서버가 끊긴 것을 보이기 ${c}`); await p.screenshot({ path: path.join(OUT, '끊김.png') }); s.close(); }
  await b.close(); console.log(`${ENG}: 화면 ${seen}장, 걸린 것 ${no}건. 그림 ${OUT}`); process.exit(no ? 1 : 0);
})();
