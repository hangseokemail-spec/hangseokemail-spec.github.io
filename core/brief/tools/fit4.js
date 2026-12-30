#!/usr/bin/env node
/* 기사와 총평이 한 화면에 들어가고 칸 끝이 맞는지 잰다(12/29 석스님 "오른쪽 아래 레이아웃 안맞음", "한페이지에 잘 맞춰").
   넘침만 재면 칸마다 끝나는 높이가 다른 것을 놓친다. 그래서 본문 두 단과 옆 칸의 마지막 글자가 칸 바닥에서 얼마나 떠 있는지도 잰다.
   NODE_PATH=$(npm root -g) node core/brief/tools/fit4.js <미리보기.html 또는 주소> [판] [캡처 폴더]
     내보내기 전: fit4.js 심사/미리보기.html     공개한 뒤: fit4.js https://seoks.app/brief/ 2026-12-30
     사파리로 볼 때는 앞에 FIT_ENGINE=webkit(집 컴퓨터에 깔려 있음)
   막음: 가로든 세로든 넘침, 빈자리가 글자 한 줄 반(26px, 큰 화면은 높이의 3%)을 넘음, 화면 오류. 휴대폰(390)은 옆 넘침과 오류만 본다. */
const W = require('playwright'), path = require('path');
const [, , src, ed = '', out] = process.argv; if (!src) { console.log('쓰는 법은 파일 맨 위'); process.exit(2); }
const url = /^https?:/.test(src) ? src : 'file://' + path.resolve(src), SIZES = [[1920, 950], [1180, 746], [1366, 905], [1366, 1024], [1180, 820], [1024, 1366], [1376, 1032, 1], [390, 844]];   // 1376×1032는 석스님 아이패드 13인치 가로(홈 화면 앱: 손가락, 상태 줄 32px). 12/30 20:14에 여기서 정렬이 흐트러져 보였다
const measure = () => { const b = document.querySelector('.pg4'); if (!b) return null;
  const T = b.querySelector('.tx4'), D = b.querySelector('.sd'), B = T.getBoundingClientRect(), n = parseInt(getComputedStyle(T).columnCount) || 1, r = document.createRange(), end = {};
  for (const p of T.children) { r.selectNodeContents(p); for (const q of r.getClientRects()) if (q.width > 1) { const c = Math.floor((q.left - B.left + 2) / (B.width / n)); end[c] = Math.max(end[c] || 0, q.bottom); } }
  const gap = Array.from({length: n}, (_, c) => Math.round(B.bottom - (end[c] || B.top)));
  if (D) { const S = D.getBoundingClientRect(), w = document.createTreeWalker(D, 4), L = getComputedStyle(D).display === 'grid' ? 2 : 1, e = []; while (w.nextNode()) { r.selectNodeContents(w.currentNode); for (const q of r.getClientRects()) if (q.width > 1) { const c = Math.min(L - 1, Math.floor((q.left - S.left + 2) / (S.width / L))); e[c] = Math.max(e[c] || 0, q.bottom); } } for (const t of D.querySelectorAll('.t')) { const q = t.getBoundingClientRect(); if (q.width > 1) { const c = Math.min(L - 1, Math.floor((q.left - S.left + 2) / (S.width / L))); e[c] = Math.max(e[c] || 0, q.bottom); } }   // 그림은 막대 끝까지
    for (const v of e) gap.push(Math.round(S.bottom - v)); }
  // 옆 칸 글이 칸 너비를 다 쓰는지(끝줄이 아닌 줄), 본문 줄 간격이 모두 같은지, 화면 아래가 비지 않는지(12/30 20:14 석스님 "오른쪽 아래 글자 정렬 상태")
  const bad = []; for (const p of b.querySelectorAll('.jp,.bn4 p')) { r.selectNodeContents(p); const R = p.getBoundingClientRect(), L = {}; for (const q of r.getClientRects()) if (q.width > 1) { const y = Math.round((q.top + q.bottom) / 2 / 8); const k = y in L ? y : y - 1 in L ? y - 1 : y; L[k] = Math.max(L[k] || 0, q.right); }
    const ys = Object.keys(L).map(Number).sort((x, y) => x - y).slice(0, -1); if (ys.some(y => R.right - L[y] > Math.max(6, R.width * .03))) bad.push('옆 칸 글이 너비를 다 안 씀: ' + p.innerText.slice(0, 16)); }
  if (innerWidth >= 800) { const lh = new Set([...T.children].map(p => Math.round(parseFloat(getComputedStyle(p).lineHeight) / parseFloat(getComputedStyle(p).fontSize) * 50))); if (Math.max(...lh) - Math.min(...lh) > 3) bad.push('문단마다 줄 간격이 다름'); const left = innerHeight - b.querySelector('.ft4').getBoundingClientRect().bottom; if (left > 40) bad.push('화면 아래 빈자리 ' + Math.round(left) + 'px'); }
  const H = document.documentElement; return {bad, down: H.scrollHeight - innerHeight, side: H.scrollWidth - innerWidth, gap, h: b.querySelector('h1').innerText}; };
(async () => {
  const b = await W[process.env.FIT_ENGINE || 'chromium'].launch(); let bad = 0, seen = 0;
  await Promise.all(SIZES.map(async ([w, h, pad]) => {
    const p = await b.newPage({viewport: {width: w, height: h}, ...(pad ? {hasTouch: true, isMobile: !process.env.FIT_ENGINE} : {})}), er = []; if (pad) await p.addInitScript(() => addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = 'header.top{padding-top:32px!important}'; document.head.append(s); })); p.on('pageerror', e => er.push(e.message));
    await p.goto(url); await p.waitForSelector('.day4,.s4-st', {timeout: 20000}).catch(() => er.push('첫 화면이 뜨지 않음')); await p.waitForTimeout(1200);
    const day = ed || await p.evaluate(() => ((document.querySelector('a[href*="#front/20"]') || {}).href || '').split('/').slice(-2)[0]);
    for (let i = 0; i < 9; i++) {
      await p.evaluate(x => { location.hash = x; }, `front/${day}/${i}`); await p.waitForTimeout(700);
      const m = await p.evaluate(measure); if (!m) { if (i) break; continue; } seen++;
      const phone = w < 800, no = m.side > 0 || !phone && m.bad.length || !phone && (m.down > 0 || Math.max(...m.gap) > Math.max(26, h * .03));
      if (no) { bad++; console.log(`막음 ${w}×${h} ${i ? i + '번째' : '총평'} 「${m.h}」 아래 넘침 ${m.down}, 옆 넘침 ${m.side}, 칸 바닥까지 빈자리 ${m.gap.join(', ')}px${m.bad.length ? `, ${m.bad.join(', ')}` : ''}`); }
      if (out) await p.screenshot({path: path.join(out, `${w}x${h}-${i}.png`), fullPage: phone});
    }
    for (const x of er) { bad++; console.log(`막음 ${w}×${h} 오류 ${x}`); }
  }));
  await b.close(); if (!seen) { bad++; console.log('막음: 기사 화면을 하나도 열지 못함'); }
  console.log(`화면 ${seen}장, 막음 ${bad}`); process.exit(bad ? 1 : 0);
})();
