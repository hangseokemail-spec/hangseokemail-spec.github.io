// 진행 자료 다듬기와 합치기. 게임 화면과 서버가 같은 파일을 쓴다
(function (root, make) { const m = make(); if (typeof module === 'object' && module.exports) module.exports = m; else root.KKSave = m; })(this, function () {
  'use strict';
  const HEROES = ['sheep', 'heron', 'dragon', 'cat'], TECH = ['two', 'three', 'four', 'combo', 'chain', 'snug', 'b', 'r', 'w', 'fever', 'clear', 'save'], WORLD = ['snow', 'button', 'lake', 'nest', 'star'], RACE = 120, TOP = 2e6;
  const int = (v, a, b, d = 0) => { v = Math.floor(Number(v)); return Number.isFinite(v) ? Math.max(a, Math.min(b, v)) : d; }, obj = v => v && typeof v === 'object' && !Array.isArray(v) ? v : {}, own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const blank = () => ({ at: 0, stars: {}, hero: 'sheep', best: 0, quilts: [], learn: {}, sfx: true, music: true, calm: false, day: {}, race: null, tech: {} });
  function race(r) { r = obj(r); const score = int(r.score, 0, TOP); if (!score || !Array.isArray(r.log)) return null; let p = 0; const log = []; for (let i = 0; i <= RACE; i++) log.push(p = Math.max(p, Math.min(score, int(r.log[i], 0, TOP, p)))); return { score, log }; }
  function clean(s) {
    s = obj(s); const o = blank(), st = obj(s.stars), t = obj(s.tech), d = obj(s.day), l = obj(s.learn);
    o.at = int(s.at, 0, 40); for (let i = 0; i < 40; i++) if (own(st, i)) { const n = int(st[i], 0, 3); if (n) o.stars[i] = n; }
    if (HEROES.includes(s.hero)) o.hero = s.hero; o.best = int(s.best, 0, TOP); for (const k of TECH) if (own(t, k)) o.tech[k] = int(t[k], 0, 1e6);
    for (const k of ['sfx', 'music', 'calm']) if (typeof s[k] === 'boolean') o[k] = s[k];
    const day = Object.keys(d).filter(k => /^20\d{6}$/.test(k)).sort().pop(); if (day) o.day[day] = int(d[day], 0, TOP);
    for (const k of Object.keys(l).slice(0, 40)) if (/^[a-z0-9]{1,12}$/i.test(k)) o.learn[k] = typeof l[k] === 'number' ? int(l[k], 0, 1e6) : !!l[k];
    o.race = race(s.race); if (Array.isArray(s.fail) && s.fail.length === 2) o.fail = [int(s.fail[0], 0, 39), int(s.fail[1], 0, 99)];
    if (Array.isArray(s.quilts)) o.quilts = s.quilts.slice(0, 24).filter(q => q && Array.isArray(q.l) && q.l.length).map(q => ({ l: q.l.slice(0, 10).map(r => Array.from({ length: 8 }, (_, i) => int(Array.isArray(r) ? r[i] : 9, 0, 9, 9))), w: WORLD.includes(q.w) ? q.w : 'snow', b: !!q.b }));
    return o;
  }
  // 두 기기에서 따로 논 기록을 합친다. 잘한 쪽을 남기고, 설정은 지금 기기(a)를 따른다
  function merge(a, b) {
    a = clean(a); b = clean(b); const o = clean(a), top = (x, y) => { const r = Object.assign({}, x); for (const k in y) r[k] = Math.max(r[k] || 0, y[k]); return r; };
    o.at = Math.max(a.at, b.at); o.best = Math.max(a.best, b.best); o.stars = top(a.stars, b.stars); o.tech = top(a.tech, b.tech); o.learn = Object.assign({}, b.learn, a.learn);
    const da = Object.keys(a.day)[0] || '', db = Object.keys(b.day)[0] || ''; o.day = da === db ? top(a.day, b.day) : da > db ? a.day : b.day;
    o.race = !b.race || a.race && a.race.score >= b.race.score ? a.race : b.race; const have = new Set(a.quilts.map(q => JSON.stringify(q))); o.quilts = a.quilts.concat(b.quilts.filter(q => !have.has(JSON.stringify(q)))).slice(0, 24); return o;
  }
  const MODES = ['race', 'endless', 'daily', 'stage'];
  function play(p) { p = obj(p); if (!MODES.includes(p.mode) || !/^[a-z0-9]{8,24}$/.test(p.k || '')) return null; return { k: p.k, mode: p.mode, score: int(p.score, 0, TOP), rows: int(p.rows, 0, 9999), multi: int(p.multi, 0, 40), combo: int(p.combo, 0, 999), stage: int(p.stage, 0, 39), stars: int(p.stars, 0, 3), day: int(p.day, 0, 20991231), ts: int(p.ts, 0, 4e12), old: !!p.old, log: p.mode === 'race' ? (race({ score: p.score, log: p.log }) || {}).log || null : null }; }
  // 한 주는 한국 시각 월요일 0시에 시작한다
  const DAY = 864e5, KST = 9 * 36e5, ymd = t => { const d = new Date(t + KST); return d.getUTCFullYear() * 1e4 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate(); }, monday = t => { const d = Math.floor((t + KST) / DAY); return ymd((d - (d + 3) % 7) * DAY - KST); };
  return { blank, clean, merge, play, race, ymd, monday, HEROES };
});
