// 움직이는 그림을 GIF로 굽는다: node core/tistory/scene.js <장면.js …> <나갈 폴더>   (scene_prompt.md의 모양)
// 뒤에 --sheet를 붙이면 눈으로 볼 네 순간(t=0, .25, .5, .75)을 한 장으로도 남긴다.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const FPS = 12.5, SEC = 4, N = FPS * SEC, W = 1200, H = 675;
(async () => {
  const args = process.argv.slice(2), sheet = args.includes('--sheet'), a = args.filter(x => x !== '--sheet'), out = a.pop();
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: W, height: H } });
  await p.setContent(`<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.min.css"><style>body{margin:0}svg{display:block;font-family:Pretendard}</style><p style="font-weight:400">가<b>나</b></p>`, { waitUntil: 'networkidle' });
  await p.context().setOffline(true);           // 장면 코드는 바깥과 이어지지 않은 채 돈다
  for (const f of a) {
    const name = path.basename(f, '.js'), tmp = fs.mkdtempSync('/tmp/scene-');
    await p.evaluate(s => { window.S = (0, eval)(s); }, fs.readFileSync(f, 'utf8').trim().replace(/;$/, ''));
    for (let i = 0; i < N; i++) {
      await p.evaluate(async ([t, W, H]) => { document.body.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">${S.draw(t)}</svg>`; await document.fonts.ready; }, [i / N, W, H]);
      if (i === 0) {
        const bad = await p.evaluate(([W, H]) => [...document.querySelectorAll('text')].filter(e => { const r = e.getBoundingClientRect(); return r.left < 20 || r.top < 10 || r.right > W - 20 || r.bottom > H - 10 || parseFloat(getComputedStyle(e).fontSize) < 28; }).map(e => e.textContent), [W, H]);
        if (bad.length) console.log(`  ${name} 글자가 작거나 가장자리에 닿음:`, bad.join(' | '));
        const words = await p.evaluate(() => [...document.querySelectorAll('text')].map(e => e.textContent).join(' '));
        fs.writeFileSync(path.join(out, name + '.txt'), words + '\n');
      }
      await p.screenshot({ path: `${tmp}/${String(i).padStart(3, '0')}.png` });
    }
    const gif = path.join(out, name + '.gif');
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(FPS), '-i', `${tmp}/%03d.png`, '-filter_complex', 'split[a][b];[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', gif]);
    if (sheet) execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-i', `${tmp}/%03d.png`, '-vf', `select='not(mod(n\\,${Math.round(N / 4)}))',scale=600:-1,tile=2x2`, '-frames:v', '1', path.join(out, name + '.sheet.png')]);
    fs.rmSync(tmp, { recursive: true });
    console.log(name, Math.round(fs.statSync(gif).size / 1024) + 'KB');
  }
  await b.close();
})();
