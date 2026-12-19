// 하루 빨리 감기 녹화(24시간 → 약 40초) → day.mp4. 사람들은 제 속도로 걷고 해·달·그림자·창빛·전등·하늘만 빨리 감김
const { chromium } = require('playwright'), path = require('path'), fs = require('fs'), { execFileSync } = require('child_process');
const BASE = process.env.BASE || 'http://localhost:8765', TMP = process.env.TMPV || '/tmp/claude-0/w/vid';
(async () => {
  const b = await chromium.launch(), c = await b.newContext({ viewport: { width: 1366, height: 1024 }, recordVideo: { dir: TMP, size: { width: 1366, height: 1024 } } }), p = await c.newPage(), t0 = Date.now();
  const A = { ca: ['work', 'lead'], bd: ['work', 'post'], cb: ['work', 'code'], astra: ['work', 'research'], gem: ['work', 'research'], muse: ['work', 'art'], pickle: ['meet', 'meet'], grok: ['meet', 'meet'], dot: ['rest', 'rest'], vooy: ['rest', 'rest'] };
  const B = [{}, { cb: ['work', 'media'], gem: ['wait', 'code'] }, { muse: ['rest', 'rest'], ca: ['meet', 'meet'], dot: ['work', 'research'] }, { astra: ['rest', 'rest'], gem: ['rest', 'rest'], vooy: ['work', 'post'] }, { bd: ['work', 'code'], pickle: ['work', 'art'], grok: ['rest', 'rest'] }, {}];
  let n = 0; const cur = { ...A };
  await p.route(/\/state\.json|api\/workroom\/state/, r => { Object.assign(cur, B[n++ % B.length]); const t = new Date().toISOString(); r.fulfill({ contentType: 'application/json', body: JSON.stringify({ v: 1, source: 'test', updated: t, projects: [], events: [], join: [], members: Object.fromEntries(Object.entries(cur).map(([k, [state, kind]]) => [k, { state, kind, task: { lead: '다음 일 고르기', post: '편지 전달', code: '화면 고치기', research: '자료 찾기', art: '표지 그리기', meet: '순서 정하기', media: '피아노 곡' }[kind] || '쉬는 중', since: t, last: t, project: '시험' }])) }) }); });
  await p.route(/open-meteo/, r => r.fulfill({ contentType: 'application/json', body: '{"current":{"temperature_2m":2,"weather_code":0}}' }));
  await p.goto(BASE + '/workroom/?T=2026-12-20T05:00&rate=2160'); await p.waitForFunction(() => window.WRT && Object.keys(WRT.chars).length > 8); await p.waitForTimeout(600); const cut = (Date.now() - t0) / 1000;
  await p.evaluate(() => { const d = document.createElement('div'); d.style.cssText = 'position:fixed;left:300px;top:100px;z-index:9999;font:800 22px Pretendard,sans-serif;background:#fffdf8e8;padding:4px 14px;border-radius:12px'; document.body.append(d); const s = Date.now(); setInterval(() => { d.textContent = new Date(Date.parse('2026-12-20T05:00:00Z') + (Date.now() - s + 1200) * 2160).toISOString().slice(11, 16); }, 100); WRT.courierBring(); });
  await p.waitForTimeout(42000); const v = p.video(); await c.close(); const f = await v.path(); await b.close();
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-ss', String(cut), '-i', f, '-t', '41', '-vf', 'crop=756:900:287:58,fps=20', '-c:v', 'libx264', '-crf', '27', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path.join(__dirname, 'day.mp4')]);
  console.log(fs.statSync(path.join(__dirname, 'day.mp4')).size);
})();
