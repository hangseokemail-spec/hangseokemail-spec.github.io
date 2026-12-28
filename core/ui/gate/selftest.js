#!/usr/bin/env node
/* 검사기의 시험: 석스님이 짚으신 네 화면과 실제로 나갔던 빈 제목(bad-*)은 반드시 걸리고, 멀쩡한 화면(good-*)은 하나도 걸리지 않아야 한다.
   node core/ui/gate/selftest.js [--engine webkit] [--shots 폴더]. scan.js를 고치면 두 엔진으로 돌린다 */
const fs = require('fs'), path = require('path'), pw = require('playwright'), A = process.argv, arg = k => A.includes(k) ? A[A.indexOf(k) + 1] : null;
const W = { 'bad-1': [[390, 642, 1], ['화면 바닥에서 잘림']], 'bad-2': [[1690, 850], ['단추나 칸이 글자를 덮음']], 'bad-3': [[1690, 850], ['낱말 가운데서 줄이 갈라짐', '띄어쓰기가 붙어 보임', '빈 값이 글자로 나옴']], 'bad-4': [[1376, 948], ['선이 글자를 지나감', '여는 괄호 뒤에서 줄이 갈라짐']], 'bad-5': [[1376, 948], ['빈 값이 글자로 나옴', '제목이 비어 있음']] };
const GOOD = [[1376, 948], [1690, 850], [1366, 620], [390, 642, 1], [320, 568, 1]], D = path.join(__dirname, 'cases'), S = fs.readFileSync(path.join(__dirname, 'scan.js'), 'utf8');
(async () => {
  const eng = arg('--engine') || 'chromium', b = await pw[eng].launch(); let fail = 0;
  for (const f of fs.readdirSync(D).filter(f => /^(bad|good)/.test(f)).sort()) for (const [w, h, m] of f.startsWith('bad') ? [W[f.slice(0, 5)][0]] : GOOD) {
    const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: !!m, ignoreHTTPSErrors: true }), p = await c.newPage(); await p.goto('file://' + encodeURI(path.join(D, f))); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(150);
    await p.evaluate(S); const r = await p.evaluate(() => window.__scan()), k = [...new Set(r.out.filter(o => o.lv === '막음').map(o => o.k))], want = f.startsWith('bad') ? W[f.slice(0, 5)][1] : [];
    const ok = want.length ? want.every(x => k.includes(x)) : !k.length; if (!ok) fail++; console.log(ok ? '맞음' : '틀림', eng, `${w}×${h}`, f, k.join(', ') || '걸린 것 없음', ok ? '' : JSON.stringify(r.out.filter(o => o.lv === '막음').slice(0, 4)));
    if (arg('--shots')) await p.screenshot({ path: path.join(arg('--shots'), `${f.slice(0, 6)}-${eng}-${w}x${h}.png`) }); await c.close();
  }
  /* 탭 높이(tabs.js): 높이만 맞춘 빈칸과 잘린 글까지 걸리고, 맞는 화면과 휴대폰의 긴 탭은 걸리지 않아야 한다 */
  const TB = require('./tabs.js'), H = '탭의 세로 길이가 다름', E = '큰 빈칸', P = [390, 642, 1], I = [1376, 948], Q = { good: [[I, []], [P, []], [[1536, 700], []], [[1032, 1310], []]], short: [[I, [H, E]]], pad: [[I, [H, E]]], card: [[I, [E]], [P, [E]]], cut: [[I, ['높이에 맞추느라 글이 사라짐']]], move: [[I, ['탭 줄이 움직임']]], long: [[P, []]] };
  const f = fs.readdirSync(D).find(f => f.startsWith('tabs'));
  for (const q in Q) for (const [[w, h, m], want] of Q[q]) {
    const c = await b.newContext({ viewport: { width: w, height: h }, isMobile: !!m }), p = await c.newPage(); await p.goto('file://' + encodeURI(path.join(D, f)) + '?' + q); const L = await TB.walk(p, '', () => p.waitForTimeout(80)), O = TB.judge(L), k = [...new Set(O.map(o => o.k))].sort(), ok = L.length === 2 && k.join() === [...want].sort().join();
    if (!ok) fail++; console.log(ok ? '맞음' : '틀림', eng, `${w}×${h}`, '탭 ' + q, k.join(', ') || '걸린 것 없음', ok ? '' : JSON.stringify([L.map(x => [x.m.end, x.blank]), O])); await c.close();
  }
  /* 안쪽 화면: 첫 화면에서 회사를 눌러 들어가야 보이는 탭 줄도 스스로 찾고, 그 안의 짧은 탭을 잡아야 한다. 고르기 단추(일봉·주봉)와 회사 목록은 탭으로 보지 않는다 */
  { const c = await b.newContext({ viewport: { width: 1376, height: 948 } }), p = await c.newPage(), calm = () => p.waitForTimeout(80), f = fs.readdirSync(D).find(f => f.startsWith('tabsin')); await p.goto('file://' + encodeURI(path.join(D, f))); const L = await TB.walk(p, 'nav button', calm), G = await TB.inner(p, 'nav button', calm, null, L), O = G.flatMap(g => TB.judge(g)), ok = L.length === 2 && G.length === 1 && G[0].length === 3 && O.some(o => o.k === H && /추세/.test(o.a)) && O.some(o => o.k === E) && !O.some(o => /차트$|점수$/.test(o.a));
    if (!ok) fail++; console.log(ok ? '맞음' : '틀림', eng, '안쪽 화면의 탭', G.map(g => `${g.screen} ${g.map(x => x.name + ' ' + x.m.end)}`).join(' / '), ok ? '' : JSON.stringify(O)); await c.close(); }
  /* 문단 끝(edge.js): 12/27에 만든 검사가 줄 가운데 넣은 // 주석에 가려 12/28까지 한 번도 돌지 않았다. 들쭉날쭉한 문단은 걸리고 고른 문단은 걸리지 않아야 한다 */
  for (const [q, want] of [['bad', ['문단 끝이 들쭉날쭉함']], ['good', []]]) {
    const c = await b.newContext({ viewport: { width: 1376, height: 948 } }), p = await c.newPage(); await p.goto('file://' + encodeURI(path.join(D, 'edge-문단-끝.html')) + '?' + q); const k = [...new Set((await p.evaluate(require('./edge.js'), 'p')).map(o => o.k))], ok = k.join() === want.join();
    if (!ok) fail++; console.log(ok ? '맞음' : '틀림', eng, '문단 끝 ' + q, k.join(', ') || '걸린 것 없음'); await c.close();
  }
  /* 기운 글자: 감싼 네모끼리는 닿아도 글자가 닿지 않으면 지나가고, 실제로 파고든 짝은 여섯 가지(-3도, 87도, 45도, rotate와 scale, 그림 속, 기운 글과 곧은 글) 모두 걸려야 한다 */
  for (const [q, want] of [['bad', 'abcdef'], ['good', '']]) {
    const c = await b.newContext({ viewport: { width: 1376, height: 948 } }), p = await c.newPage(); await p.goto('file://' + encodeURI(path.join(D, 'tilt-기운-글자.html')) + '?' + q); await p.waitForTimeout(150); await p.evaluate(S); const O = (await p.evaluate(() => window.__scan())).out.filter(o => o.k === '글자끼리 겹침'), k = [...new Set(O.map(o => (o.a + o.b).match(/\.([a-f])\d/)[1]))].sort().join('');
    if (k !== want) fail++; console.log(k === want ? '맞음' : '틀림', eng, '기운 글자 ' + q, k || '걸린 것 없음', k === want ? '' : JSON.stringify(O)); if (arg('--shots')) await p.screenshot({ path: path.join(arg('--shots'), `tilt-${q}-${eng}.png`) }); await c.close();
  }
  await b.close(); console.log(fail ? `틀린 것 ${fail}` : '모두 맞음'); process.exit(fail ? 1 : 0);
})();
