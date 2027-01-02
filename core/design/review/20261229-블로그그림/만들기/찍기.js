// 쓰는 법: node 찍기.js <폴더> 이름1 이름2 ...  이름이 "1-"로 시작하면 대표 그림으로 보고 목록에서 잘리는 두 모양(가운데 정사각형, 가로 3 세로 2)도 검사한다.
let chromium; try { ({chromium} = require('playwright')) } catch (e) { console.error('playwright가 없다: npm i playwright && npx playwright install chromium'); process.exit(2) }
const path = require('path'), {pathToFileURL} = require('url');
(async () => {
  const dir = path.resolve(process.argv[2]), names = process.argv.slice(3), b = await chromium.launch(); let bad = 0;
  for (const n of names) {
    const p = await b.newPage({viewport: {width: 1720, height: 1290}});
    const lost = []; p.on('requestfailed', r => lost.push(decodeURI(r.url())));
    await p.goto(pathToFileURL(path.join(dir, n + '.html')).href);
    await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
    const out = await p.evaluate(cover => {
      const r = [], T = [...document.querySelectorAll('p')].map(e => { const g = document.createRange(); g.selectNodeContents(e); return {o: e.getBoundingClientRect(), t: e.textContent, s: parseFloat(getComputedStyle(e).fontSize), b: g.getBoundingClientRect()} });
      for (const x of T) {
        if (x.s < 54) r.push(`글자가 작다(${x.s}px): ${x.t}`);
        if (x.b.left < 20 || x.b.right > 1700 || x.b.top < 0 || x.b.bottom > 1290) r.push(`화면 끝에 닿거나 넘친다: ${x.t}`);
        if (cover && (x.o.left < 225 || x.o.right > 1495)) r.push(`정사각형 목록에서 옆이 잘린다(가로 ${Math.round(x.o.left)}~${Math.round(x.o.right)}, 225~1495 안이어야 함): ${x.t}`);
        if (cover && (x.o.top < 80 || x.o.bottom > 1210)) r.push(`휴대폰 목록에서 위아래가 잘린다(세로 ${Math.round(x.o.top)}~${Math.round(x.o.bottom)}, 80~1210 안이어야 함): ${x.t}`);
      }
      for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) {
        const a = T[i].b, c = T[j].b, w = Math.min(a.right, c.right) - Math.max(a.left, c.left), h = Math.min(a.bottom, c.bottom) - Math.max(a.top, c.top);
        if (w > 0 && h > 0 && w * h > .25 * Math.min(a.width * a.height, c.width * c.height)) r.push(`글자가 겹친다: ${T[i].t} / ${T[j].t}`);
      }
      const F = [...document.fonts].map(f => [f.family.replace(/"/g, ''), f.status]);
      for (const f of new Set([...document.querySelectorAll('p')].map(e => getComputedStyle(e).fontFamily.replace(/"/g, '')))) if (!F.some(x => x[0] === f && x[1] === 'loaded') || F.some(x => x[0] === f && x[1] === 'error')) r.push('글꼴을 못 읽었다: ' + f);
      for (const i of document.images) if (!i.naturalWidth) r.push('그림을 못 읽었다: ' + decodeURI(i.src));
      return r;
    }, n.startsWith('1-'));
    for (const l of lost) out.push('파일이 없다: ' + l);
    await p.screenshot({path: path.join(dir, n + '.jpg'), type: 'jpeg', quality: 93});
    console.log(out.length ? '고칠 것' : '이상 없음', n); out.forEach(x => console.log('  - ' + x)); bad += out.length; await p.close();
  }
  await b.close(); process.exit(bad ? 1 : 0);
})();
