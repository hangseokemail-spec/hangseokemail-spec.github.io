// 바뀐 앱마다 '고친 바로 그 자리'의 전후 그림을 만든다. VS Code에 든 node로 돌아 따로 깔 것이 없다.
//   node shots.js <검토 폴더> list    달라진 점을 모아 shots/data.json에 적는다(몇 초)
//   node shots.js <검토 폴더> shoot   아직 없는 그림을 찍고 data.json을 다시 적는다(한 쌍에 10초쯤)
// 그림은 커밋 하나의 바로 앞과 바로 뒤 코드를 같은 자료로 띄워 찍는다. 그래서 시세가 바뀌어 달라진 숫자는 섞이지 않는다.
// 어디를 찍을지는 커밋 본문의 '볼 곳: /fund/#dte 1366x1024' 줄이나 notes.tsv에서 읽는다. 없거나, 찍어 보니 두 그림이 같으면 글로만 알린다.
const fs = require('fs');
const path = require('path');
const http = require('http');
const zlib = require('zlib');
const { execFileSync, spawn } = require('child_process');

const BASE = process.argv[2], S = path.join(BASE || '.', 'shots');
const CODE = /\.(html|js|css)$/, SKIP = /^radar\/v3\/c\/|\.min\.js$|(^|\/)vendor\//;
const read = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch { return ''; } };
const tsv = (f) => read(path.join(__dirname, f)).split(/\r?\n/).filter((l) => l && l[0] !== '#').map((l) => l.split('\t'));
const git = (g, ...a) => execFileSync('git', ['-C', g, ...a], { maxBuffer: 1 << 28, stdio: ['ignore', 'pipe', 'ignore'] });
const TYPE = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', woff2: 'font/woff2' };

/** 커밋 제목을 사람이 읽을 한 문장으로. 두 줄 안에서 끝나지 않거나 코드 말이 섞였으면 버린다 */
function plain(t) {
  if (/\(서버[^)]*\)$/.test(t) || /^(Merge |PR \d|선점|회차|작업실 한 줄|끝난 장부|신호)/.test(t)) return '';
  t = t.replace(/ *\(#\d+\)$/, '').replace(/^[^:]{1,20}: /, '').replace(/ *\((듀엣|석스님|신호)[^)]*\)/g, '').replace(/ — .*$/, '').trim();
  return t.length > 60 || /[#_{}<>`]|\d+~\d+|[A-Za-z]+\.[a-z]{2,}/.test(t) ? '' : t;
}

function list(since) {
  const repo = Object.fromEntries(tsv('repos.tsv').map(([r, n]) => [n, r]));
  const notes = Object.fromEntries(tsv('notes.tsv').map(([h, say, at, size, mark]) => [h, { say, at, size, mark }]));
  const out = [];
  for (const [id, name, rname, paths, lock] of tsv('apps.tsv')) {
    const g = path.join(BASE, 'src', `${repo[rname]}.git`);
    if (!fs.existsSync(g)) continue;
    const spec = paths.split(' ').flatMap((p) => p.includes('.') && p !== '.' ? [p] : ['html', 'js', 'css'].map((x) => (p === '.' ? '' : `${p}/`) + `*.${x}`));
    let log = '';
    try { log = git(g, 'log', '--first-parent', `--since=@${since}`, '--format=%h%x1f%ct%x1f%s%x1f%b%x1e', 'HEAD', '--', ...spec, ':!radar/v3/c', ':!*.min.js').toString(); } catch { continue; }
    const seen = new Set(), rows = [];
    for (const c of log.split('\x1e')) {
      const [h, at, title, body = ''] = c.trim().split('\x1f');
      if (!at) continue;
      const n = Object.entries(notes).find(([k]) => k.startsWith(h) || h.startsWith(k)), m = body.match(/^볼 곳: (\S+)(?: (\d+x\d+))?/m);
      const say = n ? n[1].say : (body.match(/^달라진 점: (.+)$/m) || [])[1] || plain(title);
      if (!say || seen.has(say)) continue;
      seen.add(say);
      const see = n ? n[1].at && { at: n[1].at, size: n[1].size, mark: n[1].mark } : m && { at: m[1], size: m[2] };
      rows.push({ h, at: +at, say, see: lock ? null : see || null });
    }
    if (rows.length) out.push({ id, name, repo: rname, g, lock: !!lock, rows });
  }
  return out;
}

/** 커밋 하나를 띄운다. 그 커밋이 바꾼 화면 코드만 side(앞/뒤)의 것이고 자료와 그림은 두 쪽이 똑같다 */
function serve(g, h, side) {
  const old = git(g, 'rev-parse', `${h}^1`).toString().trim();
  const mine = new Set(git(g, 'diff', '--name-only', '-z', old, h).toString().split('\0').filter((f) => (CODE.test(f) || f === 'projects.json') && !SKIP.test(f)));
  const srv = http.createServer((q, r) => {
    let f = decodeURIComponent(q.url.split('?')[0]).replace(/^\/+/, '');
    if (!f || f.endsWith('/')) f += 'index.html';
    const at = side === 'before' && mine.has(f) ? old : h;
    try { const b = git(g, 'show', `${at}:${f}`); r.writeHead(200, { 'content-type': TYPE[f.split('.').pop()] || 'application/octet-stream' }); r.end(b); }
    catch { r.writeHead(404); r.end(); }
  });
  return new Promise((ok) => srv.listen(0, '127.0.0.1', () => ok(srv)));
}

function chrome() {
  const e = process.env, p = [e.SEOKS_CHROME, ...[e.PROGRAMFILES, e['PROGRAMFILES(X86)'], e.LOCALAPPDATA].filter(Boolean).map((d) => path.join(d, 'Google/Chrome/Application/chrome.exe')), e['PROGRAMFILES(X86)'] && path.join(e['PROGRAMFILES(X86)'], 'Microsoft/Edge/Application/msedge.exe')];
  return p.find((x) => x && fs.existsSync(x));
}

/** 평소 쓰는 크롬과 따로 된 빈 자리로 연다. 로그인된 내용은 찍히지 않는다 */
const snap = (exe, url, size, out) => new Promise((ok) => {
  const p = spawn(exe, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--mute-audio', '--no-first-run', `--user-data-dir=${path.join(BASE, 'shot-profile')}`, ...(process.env.SEOKS_CHROME_ARGS || '').split(' ').filter(Boolean),
    `--window-size=${size.replace('x', ',')}`, '--force-device-scale-factor=1', '--virtual-time-budget=15000', `--screenshot=${out}`, url], { stdio: 'ignore' });
  const t = setTimeout(() => p.kill(), 60000);
  p.on('error', () => { clearTimeout(t); ok(false); });
  p.on('exit', () => { clearTimeout(t); ok(fs.existsSync(out)); });
});

/** 크롬이 만든 PNG(8비트, 끼워 짜지 않은 것)만 읽는다 */
function png(f) {
  const b = fs.readFileSync(f), w = b.readUInt32BE(16), h = b.readUInt32BE(20), n = b[25] === 6 ? 4 : 3, parts = [];
  for (let i = 8; i < b.length;) { const l = b.readUInt32BE(i); if (b.toString('latin1', i + 4, i + 8) === 'IDAT') parts.push(b.subarray(i + 8, i + 8 + l)); i += l + 12; }
  const d = zlib.inflateSync(Buffer.concat(parts)), line = w * n, o = Buffer.alloc(line * h);
  for (let y = 0; y < h; y++) {
    const t = d[y * (line + 1)], s = y * (line + 1) + 1, k = y * line;
    for (let x = 0; x < line; x++) {
      const a = x < n ? 0 : o[k + x - n], u = y ? o[k + x - line] : 0, c = x < n || !y ? 0 : o[k + x - line - n];
      let p = 0;
      if (t === 1) p = a; else if (t === 2) p = u; else if (t === 3) p = (a + u) >> 1;
      else if (t === 4) { const q = a + u - c, A = Math.abs(q - a), U = Math.abs(q - u), C = Math.abs(q - c); p = A <= U && A <= C ? a : U <= C ? u : c; }
      o[k + x] = d[s + x] + p;
    }
  }
  return { w, h, n, o };
}

/** 달라진 곳을 네모로. 16px 칸으로 견주고 가까운 칸을 묶어 큰 것 셋까지, 화면의 절반을 넘게 바뀌었으면 all */
function diff(a, b, again) {
  const A = png(a), B = png(b), C = 16, cols = Math.ceil(A.w / C), rows = Math.ceil(A.h / C), hit = new Uint8Array(cols * rows);
  if (A.w !== B.w || A.h !== B.h || A.n !== B.n) return { all: true, boxes: [] };
  const cnt = new Uint16Array(cols * rows);
  for (let i = 0, p = 0; i < A.o.length; i += A.n, p++) if (Math.abs(A.o[i] - B.o[i]) + Math.abs(A.o[i + 1] - B.o[i + 1]) + Math.abs(A.o[i + 2] - B.o[i + 2]) > 60) cnt[Math.floor(p / A.w / C) * cols + Math.floor((p % A.w) / C)]++;
  // 같은 코드를 두 번 찍어도 흔들리는 칸(글자 맞춤, 움직이는 그림)은 달라진 곳으로 치지 않는다
  const N = again && png(again), noisy = new Set();
  if (N && N.o.length === A.o.length) for (let i = 0, p = 0; i < A.o.length; i += A.n, p++) if (Math.abs(A.o[i] - N.o[i]) + Math.abs(A.o[i + 1] - N.o[i + 1]) + Math.abs(A.o[i + 2] - N.o[i + 2]) > 60) noisy.add(Math.floor(p / A.w / C) * cols + Math.floor((p % A.w) / C));
  let sum = 0;
  cnt.forEach((v, i) => { if (v > 6 && !noisy.has(i)) { hit[i] = 1; sum++; } });
  const boxes = [], R = 3;
  for (let i = 0; i < hit.length; i++) {
    if (hit[i] !== 1) continue;
    const q = [i], x = { l: cols, r: 0, t: rows, b: 0, n: 0 }; hit[i] = 2;
    while (q.length) {
      const j = q.pop(), cx = j % cols, cy = Math.floor(j / cols);
      x.l = Math.min(x.l, cx); x.r = Math.max(x.r, cx + 1); x.t = Math.min(x.t, cy); x.b = Math.max(x.b, cy + 1); x.n++;
      for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) { const X = cx + dx, Y = cy + dy; if (X >= 0 && Y >= 0 && X < cols && Y < rows && hit[Y * cols + X] === 1) { hit[Y * cols + X] = 2; q.push(Y * cols + X); } }
    }
    if (x.n > 1) boxes.push(x);
  }
  // 가장 크게 바뀐 곳과 그 4분의 1이 넘는 곳만, 다른 네모 안에 든 것은 뺀다. 글자에 바로 붙지 않게 한 칸 넓힌다
  const top = boxes.sort((p, q) => q.n - p.n).filter((x, i, l) => x.n > l[0].n / 4 && !l.slice(0, i).some((y) => x.l >= y.l && x.r <= y.r && x.t >= y.t && x.b <= y.b)).slice(0, 3);
  const area = top.reduce((t, x) => t + (x.r - x.l) * (x.b - x.t), 0) / hit.length, pct = (v, m) => +(Math.max(0, Math.min(1, v * C / m)) * 100).toFixed(2);
  return { none: !boxes.length, all: area > 0.5, w: A.w, h: A.h, boxes: area > 0.5 ? [] : top.map((x) => [pct(x.l - 1, A.w), pct(x.t - 1, A.h), pct(x.r + 1, A.w), pct(x.b + 1, A.h)]) };
}

/** 무엇이 바뀌었는지 기계가 못 고를 때(한 줄이 통째로 밀렸을 때 등) 사람이 적은 자리를 쓴다. 왼쪽,위,오른쪽,아래(%) */
const marked = (m, d) => (m ? { ...d, all: false, mark: m.split(',').map(Number) } : d);

function write(apps, since, done) {
  const D = { since, done, apps: apps.map((a) => {
    const c = a.rows.find((r) => r.see && read(path.join(S, `${r.h}.json`)) && !JSON.parse(read(path.join(S, `${r.h}.json`))).none);
    return { id: a.id, name: a.name, repo: a.repo, at: (c || a.rows[0]).at, say: (c || a.rows[0]).say, more: a.rows.filter((r) => r !== (c || a.rows[0])).map((r) => r.say).slice(0, 2), shot: c ? { id: c.h, ...JSON.parse(read(path.join(S, `${c.h}.json`))) } : null };
  }).sort((x, y) => y.at - x.at) };
  fs.writeFileSync(path.join(S, 'data.tmp'), JSON.stringify(D));
  fs.renameSync(path.join(S, 'data.tmp'), path.join(S, 'data.json'));
}

async function main() {
  fs.mkdirSync(S, { recursive: true });
  const since = +read(path.join(BASE, 'since')) || Math.floor(Date.now() / 1000) - 86400, apps = list(since), exe = chrome();
  if (process.argv[3] !== 'shoot') return write(apps, since, !exe);
  for (const a of exe ? apps : []) for (const r of a.rows) {
    const f = path.join(S, `${r.h}.json`);
    if (!r.see || fs.existsSync(f)) continue;
    try {
      const size = r.see.size || '1366x1024', ok = [];
      for (const side of ['before', 'again', 'after']) {
        const srv = await serve(a.g, r.h, side === 'again' ? 'before' : side), out = path.join(S, `${r.h}.${side}.png`);
        ok.push(await snap(exe, `http://127.0.0.1:${srv.address().port}${r.see.at}`, size, out));
        srv.close(); srv.closeAllConnections();
      }
      if (ok.every(Boolean)) fs.writeFileSync(f, JSON.stringify(marked(r.see.mark, diff(path.join(S, `${r.h}.before.png`), path.join(S, `${r.h}.after.png`), path.join(S, `${r.h}.again.png`)))));
      fs.rmSync(path.join(S, `${r.h}.again.png`), { force: true });
    } catch (e) { console.error(a.name, r.h, e.message); }
  }
  write(apps, since, true);
}

module.exports = { plain, diff };
if (require.main === module) main();
