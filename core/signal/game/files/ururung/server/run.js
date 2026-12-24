// 한 판 기록 다듬기. 말이 안 되는 값은 받지 않는다
'use strict';
const HEROES = ['gaon', 'woong', 'cho'], int = (v, a, b) => { v = Math.floor(Number(v)); return Number.isFinite(v) ? Math.max(a, Math.min(b, v)) : a; };
// 자동 시험이 가장 빨리 깬 것이 2분 남짓이라 1분보다 빠르거나 점수가 나올 수 있는 가장 높은 33,500점을 넘는 판은 버린다
function play(p) { if (!p || typeof p !== 'object' || !HEROES.includes(p.hero) || !/^[a-z0-9]{8,24}$/.test(p.k || '')) return null; const time = Math.round(Number(p.time) * 10) / 10; if (!(time >= 60 && time <= 7200) || !(p.score >= 0 && p.score <= 33500)) return null; return { k: p.k, stage: 1, hero: p.hero, score: int(p.score, 0, 33500), time, grade: /^[SABC]$/.test(p.grade) ? p.grade : 'C', combo: int(p.combo, 0, 9999), chains: int(p.chains, 0, 999), hurt: int(p.hurt, 0, 999), perfects: int(p.perfects, 0, 999), kills: int(p.kills, 0, 999), ts: int(p.ts, 0, 4e12) }; }
// 한 주는 한국 시각 월요일 0시에 시작한다
const DAY = 864e5, KST = 9 * 36e5, ymd = t => { const d = new Date(t + KST); return d.getUTCFullYear() * 1e4 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate(); }, monday = t => { const d = Math.floor((t + KST) / DAY); return ymd((d - (d + 3) % 7) * DAY - KST); };
module.exports = { play, ymd, monday, HEROES };
