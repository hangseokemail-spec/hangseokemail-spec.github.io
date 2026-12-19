// node workroom/goals.test.js — 목표판 약속 검사(무작위 3,000판): 이름표 도형 = 윗줄 도형, 겹침 없음, 떠 있는 동안 안 바뀜
const { board } = require('./goals.js'), real = require('./goals.json').goals; let bad = 0; const no = (c, m) => { if (c && bad++ < 8) console.log('틀림:', m); };
const bare = s => s.replace(/\uFE0E/g, ''); let seed = 7; const rnd = n => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) % n;
const PJ = ['B 실행기', 'Claude', '', '새 게임 만들기', '김장 계획', '석스 금융 앱', 'AI 작업실', '학교 시험', '세금 신고', '수노 노래', '이사 준비', '영어 공부', '텃밭', '로봇', '책 쓰기', '연구실 장비'], TK = ['작업실 화면', '앨범 사진', '서버 배포', '표 정리', '초안 쓰기', '그림 고르기', '브리프 검사', '답장'], ST = ['work', 'meet', 'wait', 'deliver', 'rest', 'off'];
for (let r = 0; r < 60; r++) {
  const mem = {}; let now = 1e12, prev = {}; const goals = [...real, ...(r % 3 ? [{ id: 'new1', text: '김장 계획' }, { id: 'new2', text: '로봇 만들기', mark: '●' }, { id: 'new3', text: '깨진 낱말', match: '(' }] : [])];
  for (let s = 0; s < 50; s++) { now += 30e3; const works = []; for (let i = 0; i < 1 + rnd(9); i++) works.push({ key: 'c' + i, state: ST[rnd(6)], project: PJ[rnd(PJ.length)], task: TK[rnd(TK.length)], goal: rnd(12) ? '' : '깜짝 목표' }); for (let i = 0; i < rnd(5); i++) works.push({ state: 'work', project: PJ[rnd(PJ.length)], task: 't' + i, at: now - rnd(8 * 3600e3), done: !!rnd(2) });
    const B = board(goals, works, mem, now), m = B.chips.map(c => bare(c.mark)); no(new Set(m).size !== m.length, '도형 겹침 ' + m.join(' '));
    for (const w of works) if (w.key) { const busy = ['work', 'meet', 'wait', 'deliver'].includes(w.state), c = B.of[w.key]; no(busy !== !!c, '일하는 친구에게 목표 없음/쉬는 친구에게 있음'); if (c) { no(!B.chips.includes(c), '윗줄에 없는 도형'); no(c.fin, '일하는 중인데 마무리 표시'); } }
    for (const c of B.chips) { no(!c.mark || !c.color || !c.text, '빈 도형·색'); if (prev[c.id]) no(prev[c.id] !== c.mark + c.color, '도형이 중간에 바뀜 ' + c.id); } prev = Object.fromEntries(B.chips.map(c => [c.id, c.mark + c.color])); } }
const t = board(real, [{ key: 'cb', state: 'work', project: '김장 계획', task: '배추 세기' }, { key: 'a', state: 'work', project: 'B 실행기', task: '작업실 화면 고치기' }, { key: 'g', state: 'meet', project: '김장 계획', task: '양념' }], {});
no(t.of.cb !== t.of.g || t.of.cb.text !== '김장 계획', '새 목표 한 개를 둘이 함께'); no(t.of.a.mark !== '●', '등록한 도형 그대로'); console.log(t.chips.map(c => c.mark + ' ' + c.text + ' ' + c.n + '건').join(' | '));
no(require('./goals.js').board([{ id: 'x', text: '여행 계획' }], [{ key: 'c', state: 'work', project: '', task: '여행 짐' }], {}).of.c.id !== 'x', '낱말 없이 등록한 목표'); console.log(bad ? '틀림 ' + bad : '모두 통과'); process.exit(bad ? 1 : 0);
