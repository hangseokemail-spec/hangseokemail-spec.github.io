// 한 판 기록 다듬기. 말이 안 되는 값은 받지 않는다
'use strict';
const HEROES = ['gaon', 'woong', 'cho'], int = (v, a, b) => { v = Math.floor(Number(v)); return Number.isFinite(v) ? Math.max(a, Math.min(b, v)) : a; };
// 자동 시험이 가장 빨리 깬 것이 2분 남짓이라 1분보다 빠르거나 점수가 나올 수 있는 가장 높은 33,500점을 넘는 판은 버린다
const STAGES = 10, PT = [70, 100, 130], EX = [90, 100, 115], LEARN = { 2: 1, 3: 3, 4: 5, 5: 8 }, gradeOf = s => s >= 27000 ? 'S' : s >= 22000 ? 'A' : s >= 15000 ? 'B' : 'C';
function play(p) { if (!p || typeof p !== 'object' || !HEROES.includes(p.hero) || !/^[a-z0-9]{8,24}$/.test(p.k || '')) return null; const time = Math.round(Number(p.time) * 10) / 10, stage = p.stage === undefined ? 1 : Number(p.stage); if (!Number.isInteger(stage) || stage < 1 || stage > STAGES) return null;
  // 난이도 0 하, 1 중, 2 상. 없으면 중(옛 화면). 화면은 곱하기 전 점수를 보내고 여기서 곱한다
  const df = p.df === undefined ? 1 : p.df; if (df !== 0 && df !== 1 && df !== 2) return null;
  // 도중에 그만둔 판: 지난 싸움터 수만 남긴다. 순위에는 안 들어가고 경험치만 조금 준다. 싸움터 하나에 8초보다 빠르면 버린다
  if (p.grade === 'Q') { const zones = int(p.zones, 0, 4); if (!zones || !(time >= zones * 8 && time <= 7200)) return null; return { k: p.k, stage, hero: p.hero, score: 0, time, grade: 'Q', zones, combo: 0, chains: 0, hurt: 0, perfects: 0, kills: 0, ts: int(p.ts, 0, 4e12), df }; }
  if (!(time >= 60 && time <= 7200) || !(p.score >= 0 && p.score <= 33500)) return null; return { k: p.k, stage, zones: 4, hero: p.hero, score: Math.round(int(p.score, 0, 33500) * PT[df] / 100), time, grade: gradeOf(int(p.score, 0, 33500)), combo: int(p.combo, 0, 9999), chains: int(p.chains, 0, 999), hurt: int(p.hurt, 0, 999), perfects: int(p.perfects, 0, 999), kills: int(p.kills, 0, 999), ts: int(p.ts, 0, 4e12), df }; }
// ---------- 레벨 셈: 화면의 xp.js 와 똑같아야 한다(시험이 둘을 맞대어 본다) ----------
const G4 = { S: 30, A: 20, B: 10, C: 0 }, gain = r => r.grade === 'Q' ? 15 * Math.min(4, r.zones || 0) : Math.round((170 + (r.stage || 1) * 5 + (G4[r.grade] || 0)) * EX[r.df ?? 1] / 100), blank = () => ({ xp: { gaon: 0, woong: 0, cho: 0 }, clr: { gaon: {}, woong: {}, cho: {} } });
function apply(s, r) { const c = s.clr[r.hero], n = r.stage || 1, b = c[n], g = gain(r) + (r.grade !== 'Q' && !b ? 40 : 0); for (const h of HEROES) s.xp[h] += h === r.hero ? g : Math.round(g * .3); if (r.grade !== 'Q') c[n] = { score: Math.max(r.score, b ? b.score : 0), time: Math.min(r.time, b ? b.time : 1e9), grade: !b || r.score > b.score ? r.grade : b.grade, df: !b || r.score > b.score ? r.df ?? 1 : b.df ?? 1 }; return g; }
const need = l => 175 + 19 * (l - 1); function level(xp) { let l = 1; while (l < 30 && xp >= need(l)) { xp -= need(l); l++; } return l; }
// 고른 갈래와 꾸미기: 정해진 이름과 작은 숫자만 받는다. 아직 못 여는 것은 화면이 레벨을 보고 안 쓴다
// eq 는 끼운 스킬 둘(0~5). s(레벨과 깬 기록)를 보고 아직 배우지 않은 스킬이 있으면 받지 않는다
const knows = (s, id) => id < 2 || HEROES.some(h => s.clr[h][LEARN[id]]);
function pick(p, s = blank()) { const o = {}; for (const h of HEROES) { const q = p && p[h]; if (!q || typeof q !== 'object') continue; o[h] = {}; for (const [k, m] of [['4', 2], ['8', 2], ['12', 2], ['16', 2], ['col', 5], ['foot', 4]]) if (q[k] !== undefined) o[h][k] = int(q[k], 0, m); const e = q.eq; if (Array.isArray(e) && e.length === 2 && e[0] !== e[1] && e.every(i => Number.isInteger(i) && i >= 0 && i <= 5 && knows(s, i))) o[h].eq = [e[0], e[1]]; } return o; }
// 한 주는 한국 시각 월요일 0시에 시작한다
const DAY = 864e5, KST = 9 * 36e5, ymd = t => { const d = new Date(t + KST); return d.getUTCFullYear() * 1e4 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate(); }, monday = t => { const d = Math.floor((t + KST) / DAY); return ymd((d - (d + 3) % 7) * DAY - KST); };
module.exports = { STAGES, apply, blank, level, pick, play, ymd, monday, HEROES };
