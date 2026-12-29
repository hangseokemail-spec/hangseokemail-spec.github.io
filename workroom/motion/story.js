/* 상태 → 할 일. 상황실의 상태 이름 하나를 받아 자리와 행동 차례를 정한다. 자리는 집 도면(house.json)의 자리표를 쓴다 */
const PI = Math.PI;
export const STATES = { work: '일하는 중', wait: '막힘', done: '끝냄', rest: '쉬는 중', meet: '회의 중', low: '연산 적음', sleep: '자는 중' };
const SEATS = { work: ['dev1', 'dev2'], meet: ['meet3', 'meet4'], rest: ['lounge1', 'lounge2'], sleep: ['bed1', 'bed2'], wait: ['waitroom4', 'waitroom6'] };
export function plan(b, st, i, HE) {
  const S = k => { const s = { ...HE.m.seats.find(q => q.id === SEATS[k][i]) }; s.lift0 = s.lift || 0; return s; }, M = b.A.mind; b.low = st === 'low'; const drop = b.box && st !== 'done' ? [{ box: false }] : [];
  if (st === 'work') { const s = S('work'); return [...drop, { mood: '' }, { act: ['cheer'] }, { base: ['stand', null] }, { go: s.approach }, { base: [i ? 'type' : 'type', null] }, { sit: s }, { base: ['type', 'w'] }]; }
  if (st === 'low') { const s = S('work'); return [...drop, { mood: '' }, { base: ['stand', null] }, { act: ['yawn'] }, { go: s.approach }, { sit: s }, { base: ['type', 'w'] }]; }
  if (st === 'meet') { const s = S('meet'); return [...drop, { mood: '' }, { base: ['stand', null] }, { go: s.approach }, { sit: s }, { base: [i ? 'listen' : 'talk', null] }, { wait: 5 }, { base: [i ? 'talk' : 'listen', null] }, { wait: 5 }, { act: ['nod'] }, { base: [i ? 'listen' : 'talk', null] }]; }
  if (st === 'rest') { const s = S('rest'); return [...drop, { mood: '' }, { act: ['relief'] }, { base: ['stand', null] }, { go: s.approach }, { sit: s }, { base: [i ? 'stand' : 'hold', 'i'] }]; }
  if (st === 'sleep') { const s = S('sleep'); s.face = 'F'; s.lift = -4; s.lift0 = -4; s.cut = 15; s.approach = [[197, 254], [270, 254]][i]; return [...drop, { mood: '' }, { act: ['yawn'] }, { base: ['droop', null] }, { go: s.approach }, { sit: s }, { base: ['sleep', null] }]; }
  if (st === 'wait') { const s = S('wait'); return [...drop, { mood: 's' }, { act: ['fume', 'sigh'] }, { base: ['stand', null] }, { go: s.foot }, { face: 0 }, { base: ['stand', 's'] }]; }
  if (st === 'done') { const p = [[700, 268], [672, 268]][i]; return [{ mood: 'j' }, { act: [M.joy, 'proud'] }, { base: ['stand', null] }, ...(b.box ? [] : [{ go: [[320, 482], [320, 498]][i] }, { face: PI / 2 }, { box: true }]), { go: p }, { face: PI }, { box: false }, { act: [M.greet === 'nod' ? 'nod' : 'wave'] }, { mood: '' }, { go: [[690, 562], [700, 636]][i] }, { face: -.4 }, { base: ['stand', 'i'] }]; }
  return [];
}
