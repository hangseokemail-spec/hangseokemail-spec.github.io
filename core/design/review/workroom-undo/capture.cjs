// node -r <chan.js> core/design/review/workroom-undo/capture.cjs [--engine chromium|webkit]
// 상태, 시각, 일정, 사용량은 모두 예시다. 바깥 요청은 보내지 않는다.
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const pw = require('playwright');
const root = path.resolve(__dirname, '../../../..');
const engine = process.argv.includes('--engine') ? process.argv[process.argv.indexOf('--engine') + 1] : 'chromium';
const origin = 'http://127.0.0.1';
const now = new Date('2026-12-30T14:20:00+09:00');
const at = m => new Date(+now + m * 60000).toISOString();
const work = (task, kind, m) => ({ state: 'work', task, kind, project: '그림 전시회', since: at(m), last: at(-1) });
const rest = { state: 'rest', task: '쉬는 중', kind: 'rest', since: at(-20), last: at(-1) };
const members = {
  ca: work('전시 순서 정하기', 'write', -12), cb: rest, gem: rest, pickle: rest,
  astra: work('작품 목록 살피기', 'code', -6), grok: work('안내문 확인', 'research', -5), muse: work('초대장 그리기', 'art', -8)
};
const relay = [
  { id: 'show', title: '작품 목록', steps: [{ who: 'ca', do: '만들기', from: at(-10), to: at(-6) }, { who: 'astra', do: '살피기', from: at(-6) }] },
  { id: 'map', title: '전시장 약도', steps: [{ who: 'ca', do: '그리기', from: at(-19), to: at(-9) }, { who: 'gem', do: '확인', from: at(-9) }] }
];
const rows = Object.entries(members).filter(([, m]) => m.state === 'work').map(([who, m]) => ({
  id: who, state: 'work', title: m.task, by: '전시팀', at: m.since, last: m.last, runs: [{ who, state: 'work', at: m.since, until: at(15) }]
}));
const state = {
  at: at(0), built: at(0), updated: at(0), live: true, projects: [], members, relay, asks: [], usage_example: true,
  usage: ['ca', 'cb', 'astra', 'gem', 'grok', 'muse'].map((who, i) => ({ who, at: at(-4), wk: { left: [68, 45, 86, 73, 51, 32][i], reset: at(3600) } })),
  next: [{ at: at(40), t: '전시 안내문 검토' }, { at: at(90), t: '초대장 확인' }],
  todo: ['전시 날짜 정하기', '포스터 색 고르기', '초대장 문구 확인하기'].map((t, i) => ({ id: String(i), t, at: at(-15) })),
  flows: { n: { flag: 0, work: rows.length, done: 0 }, rows },
  events: rows.map(o => ({ who: o.id, at: o.at, text: o.title + ' 시작' }))
};
async function capture(browser, name, width, height) {
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, hasTouch: true,
    isMobile: width < 640, locale: 'ko-KR', timezoneId: 'Asia/Seoul', serviceWorkers: 'block' });
  try {
    const done = new Set(), errors = [];
    await context.route('**/*', route => {
      const req = route.request(), url = new URL(req.url()), p = decodeURIComponent(url.pathname);
      if (url.origin !== origin) return route.abort();
      if (p === '/core/workroom/state.json' || p === '/api/workroom/state') return route.fulfill({ json: { ...state, todo: state.todo.filter(x => !done.has(x.id)) } });
      if (p === '/workroom/goals.json') return route.fulfill({ json: { goals: [] } });
      if (p === '/api/workroom/todo') {
        const { id, undo } = req.postDataJSON();
        if (undo) done.delete(id); else done.add(id);
        return route.fulfill({ json: { ok: true, stamp: at(0) } });
      }
      if (p.startsWith('/api/')) return route.fulfill({ json: { ok: true, unlocked: true, asks: [], orders: [] } });
      if (!/^\/(workroom|core\/ui)\//.test(p) || p.includes('..') || p.includes('\\')) return route.abort();
      const file = path.join(root, p.endsWith('/') ? p + 'index.html' : p);
      if (!fs.statSync(file, { throwIfNoEntry: false })?.isFile()) return route.fulfill({ status: 404, body: '' });
      return route.fulfill({ path: file });
    });
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(e.message));
    await page.clock.setFixedTime(now);
    await page.goto(origin + '/workroom/?wx=clear');
    await page.waitForSelector('#fuel [data-leader]');
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(2500);
    assert.equal(await page.locator('.mgoing > h3 em').textContent(), '4');
    assert.equal(await page.locator('.mwaiting h3 em').textContent(), '1');
    await page.locator('[data-todone="0"]').click();
    await page.waitForSelector('#todoUndo button');
    assert.equal(await page.locator('.mtr').count(), 2);
    assert.deepEqual(errors, []);
    await page.screenshot({ path: path.join(__dirname, name + '.png') });
    console.log(name + '.png');
  } finally { await context.close(); }
}
(async () => {
  const browser = await pw[engine].launch();
  try {
    await Promise.all([['ipad', 1366, 1024], ['ipad-portrait', 1024, 1366], ['phone', 390, 844]].map(args => capture(browser, ...args)));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
