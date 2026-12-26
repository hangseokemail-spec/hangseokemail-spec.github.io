/* 목표판 — '지금 목표' 줄과 일하는 친구 이름표의 도형을 한 번에 정하는 유일한 곳(12/20 석스님 "새로운 목표가 주어지고 도형 마크가 새로 생기면 실제 일하는 애의 마크가 동일하게 … 헛돌지 않게").
   board()가 낸 목표 한 개(같은 객체)를 윗줄과 이름표가 함께 쓰므로 둘이 다를 수 없다. 지키는 약속 — 검사 node workroom/goals.test.js
   1) 일하는 친구는 누구나 목표 하나를 가지고, 그 목표는 반드시 윗줄에 있다  2) 보이는 목표끼리 도형이 겹치지 않는다  3) 한 번 받은 도형·색은 그 목표가 떠 있는 동안 안 바뀐다
   4) goals.json에 도형·색·낱말이 없거나 겹쳐도 알아서 채운다  5) 등록 안 된 새 일은 프로젝트 이름으로 새 목표가 저절로 생긴다 */
(function (root) {
  'use strict';
  const V = '\uFE0E';   // 그림 글자(이모지)로 바뀌지 않게
  const MARKS = ['●', '■', '▲', '◆', '⬢', '★', '▼', '♥' + V, '♣' + V, '✚', '♠' + V, '⬟', '◐', '✿', '☾', '◗', '✦', '▰', '❖', '◉'], COLORS = ['#2f9b5a', '#e07b2a', '#3a7bd5', '#8a55c9', '#1a9e9e', '#d64545', '#b8860b', '#c2478f', '#4b6b1f', '#5a5fd0', '#a0522d', '#0f7fa8'];
  const ETC = { id: 'etc', text: '그 밖의 일', mark: '○', color: '#8a7f74' }, WORK = ['work', 'meet', 'wait', 'deliver'];
  const GENERIC = /^(|그[ -]?밖의[ -]?일|커밋|commit|claude|클로드|b ?실행기|a ?실행기|기타|etc|hangseokemail-spec.*|협의체|home|workspace)$/i, STOP = /^(완성|만들기|정리|작업|점검|하기|새|목표|관리|확인|개선|프로젝트|앱)$/;
  const bare = m => String(m || '').replace(/\uFE0E|\uFE0F/g, ''), hash = s => { let h = 2166136261; for (const c of String(s)) { h ^= c.codePointAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  function words(text) { const w = String(text || '').split(/[\s·,/()「」—-]+/).filter(x => x.length > 1 && !STOP.test(x)); return w.length ? w.map(esc).join('|') : esc(String(text || '')); }
  function dress(list, mem) {   // 도형·색 채우기: 적힌 것 먼저(겹치면 앞 목표가 임자), 나머지는 기억 → 이름으로 정한 자리부터 빈 도형
    const used = new Set(), cols = new Set(); for (const g of list) { const m = bare(g.want); if (m && !used.has(m) && m !== '○') { g.mark = g.want; used.add(m); if (g.wantC) cols.add(g.wantC); } else if (g.id !== 'etc') g.mark = ''; }
    for (const g of list) if (!g.mark) { const o = mem[g.id]; if (o && !used.has(bare(o[0]))) { g.mark = o[0]; used.add(bare(o[0])); } }
    for (const g of list) { if (!g.mark) { const h = hash(g.id); for (let i = 0; i < MARKS.length; i++) { const m = MARKS[(h + i) % MARKS.length]; if (!used.has(bare(m))) { g.mark = m; break; } } g.mark = g.mark || MARKS[h % MARKS.length]; used.add(bare(g.mark)); }
      const o = mem[g.id]; g.color = g.wantC || (o && o[1]) || ''; if (!g.color) { const h = hash(g.id + '색'); g.color = COLORS.map((_, i) => COLORS[(h + i) % COLORS.length]).find(c => !cols.has(c)) || COLORS[h % COLORS.length]; } cols.add(g.color); mem[g.id] = [g.mark, g.color]; }
    return list;
  }
  /* goals: goals.json 줄 · works: [{key, state, project, task, why, goal, at(ms), done}] — key가 있으면 화면의 친구, 없으면 프로젝트 칸의 줄 · mem: 화면이 들고 있는 기억({}) */
  function board(goals, works, mem, now) {
    now = now || Date.now(); mem.look = mem.look || {}; mem.last = mem.last || {};
    const reg = (goals || []).filter(g => g && g.id && g.text && !g.done).map((g, i) => { let re = null; try { re = new RegExp(g.match || words(g.text), 'i'); } catch (e) { re = new RegExp(words(g.text), 'i'); } return { id: g.id, text: g.text, note: g.note || '', want: g.mark || '', wantC: g.color || '', re, pri: g.pri || 50, i }; });
    const order = [...reg].sort((a, b) => a.pri - b.pri || a.i - b.i), auto = {}, live = {}, of = {};
    const mk = name => { const id = 'auto:' + name.toLowerCase().replace(/\s+/g, ' ').trim(); return auto[id] = auto[id] || { id, text: name.length > 16 ? name.slice(0, 15) + '…' : name, note: '새로 시작한 일 — 저절로 생긴 목표', want: '', wantC: '' }; };
    const pick = w => {   // 직접 적은 목표(--goal) → 등록한 낱말 → 프로젝트 이름으로 새 목표 → 할 일 글로 새 목표(묶음 말 없음)
      const t = String(w.goal || '').trim(); if (t) return reg.find(g => g.id === t || g.text === t) || mk(t);
      const s = [w.project, w.task, w.why].filter(Boolean).join(' '), p = String(w.project || '').trim(); return order.find(g => g.re.test(s)) || (GENERIC.test(p) ? byTask(w) : mk(p)); };
    // 12/20 석스님 "그밖의 일 이런식으로 쓰지마 .. 정확하게 뭐하는지 써" — 묶을 프로젝트가 없으면 할 일 글 자체로 목표를 짓고, 할 일도 비었으면 '일 내용 없음'으로 드러냄(보낸 곳 함께)
    const byTask = w => { const t = String(w.task || '').replace(/^(방금 끝냄|끝냄|못 함\(실패\)|끝\(무소식\)|소식 끊김 — 휴게실로 \()\s*—?\s*/, '').replace(/\s+외 \d+건$/, '').split(' — ')[0].trim();
      if (t && !GENERIC.test(t)) { const g = mk(t); g.note = '묶을 프로젝트 없이 온 일 — ' + String(w.task || ''); return g; }
      const g = mk('일 내용 없음'); g.note = '보고에 할 일이 비어 있음' + (w.src ? ' — 보낸 곳: ' + w.src : w.project ? ' — 프로젝트 칸: ' + w.project : ''); return g; };
    const put = (g, w) => { const v = live[g.id] || (live[g.id] = { g, n: 0, t: '' }); v.n++; v.t = v.t || w.task || ''; return v; }, seen = new Set(), steps = [];
    for (const w of works) if (w.key != null) { if (!WORK.includes(w.state)) continue; const v = put(pick(w), w); of[w.key] = v.g.id; seen.add(w.task); } else steps.push(w);
    const fin = []; for (const w of steps) { if (!(now - w.at < 6 * 3600e3)) continue; const g = pick(w); if (w.done) { if (g !== ETC && now - w.at < 600e3) fin.push(g); } else if (!seen.has(w.task)) put(g, w); }
    for (const g of fin) live[g.id] = live[g.id] || { g, n: 0, t: '' };
    for (const id in mem.last) { const o = mem.last[id]; if (now - o.at > 600e3) delete mem.last[id]; else if (!live[id] && id !== 'etc' && !(goals || []).some(g => g.id === id && g.done)) live[id] = { g: o.g, n: 0, t: '' }; }   // 방금까지 하던 목표도 10분은 ✓
    for (const id in live) if (live[id].n) mem.last[id] = { g: live[id].g, at: now };
    const all = [...reg, ...Object.values(live).map(v => v.g).filter(g => !reg.some(r => r.id === g.id) && g.id !== 'etc').sort((a, b) => a.id < b.id ? -1 : 1)]; dress(all, mem.look);
    const idx = id => { const i = all.findIndex(g => g.id === id); return i < 0 ? 999 : i; };
    const chips = Object.values(live).map(v => { const g = v.g.id === 'etc' ? ETC : all.find(a => a.id === v.g.id); return { id: g.id, text: g.text, note: g.note || '', mark: g.mark, color: g.color, n: v.n, t: v.t, fin: !v.n }; }).sort((a, b) => a.fin - b.fin || idx(a.id) - idx(b.id));
    const by = {}; for (const c of chips) by[c.id] = c; const who = {}; for (const k in of) who[k] = by[of[k]]; return { chips, of: who };
  }
  root.GOALBOOK = { board, words, MARKS, COLORS };
  if (typeof module !== 'undefined') module.exports = root.GOALBOOK;
})(typeof window !== 'undefined' ? window : globalThis);
