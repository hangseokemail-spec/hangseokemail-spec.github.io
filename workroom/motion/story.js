/* 상태 → 할 일. 상황실의 상태 이름 하나를 받아 자리와 행동 차례를 정한다. 자리는 집 도면(house.json)의 자리표를 쓴다 */
import { feel } from './mind.js';
const PI = Math.PI;
export const STATES = { work: '일하는 중', wait: '일 막힘', done: '일 끝냄', meet: '회의 중', rest: '쉬는 중', sleep: '연산 제한', low: '힘 빠짐', pass: '길 비키기' };
const SEATS = { work: ['dev1', 'dev2', 'dev3', 'dev9', 'dev13', 'dev7', 'dev4', 'dev8', 'dev10', 'dev5'], meet: ['meet3', 'meet4', 'meet7', 'meet1', 'meet2', 'meet6', 'meet5', 'meet8', 'lounge1', 'lounge2'], rest: ['lounge1', 'lounge2', 'lounge3', 'lounge7', 'lounge8', 'lounge9', 'lounge10', 'lounge6', 'lounge11', 'lounge12'], sleep: ['waitroom1', 'waitroom2', 'waitroom4', 'waitroom3', 'lounge2', 'lounge3', 'lounge1', 'lounge6', 'waitroom7', 'waitroom8'], wait: ['waitroom5', 'waitroom6', 'waitroom7', 'waitroom8', 'lounge11', 'lounge12', 'lounge13', 'lounge14', 'lounge7', 'lounge8'] };
export function plan(b, st, i, HE) {
  const S = k => { const s = { ...HE.m.seats.find(q => q.id === SEATS[k][i]) }; s.lift0 = s.lift || 0; return s; }, M = b.A.mind; b.low = st === 'low'; const drop = b.box && st !== 'done' ? [{ box: false }] : [];
  if (st === 'work') { const s = S('work'); return [...drop, { mood: '' }, { act: feel(M, 'cheer') }, { base: ['stand', null] }, { go: s.approach }, { base: [i ? 'type' : 'type', null] }, { sit: s }, { base: ['type', 'w'] }]; }
  if (st === 'low') { const s = S('work'); return [...drop, { mood: '' }, { base: ['stand', null] }, { act: feel(M, 'sleepy') }, { go: s.approach }, { sit: s }, { base: ['type', 'w'] }]; }
  if (st === 'meet') { const s = S('meet'); return [...drop, { mood: '' }, { base: ['stand', null] }, { go: s.approach }, { sit: s }, { base: [i ? 'listen' : 'talk', null] }, { wait: 5 }, { base: [i ? 'talk' : 'listen', null] }, { wait: 5 }, { act: ['nod'] }, { base: [i ? 'listen' : 'talk', null] }]; }
  if (st === 'rest') { const s = S('rest'); return [...drop, { wait: i * 1.8 + .01 }, { mood: '' }, { act: feel(M, 'relief') }, { base: ['stand', null] }, { go: s.approach }, { sit: s }, { base: [i ? 'stand' : 'hold', 'i'] }]; }
  if (st === 'sleep') { const s = S('sleep'); s.face = 'F'; return [...drop, { mood: '' }, { act: feel(M, 'sleepy') }, { base: ['droop', null] }, { go: s.approach }, { sit: s }, { base: [s.kind === '침대' ? 'lie' : 'sleep', null] }]; }
  if (st === 'wait') { const s = S('wait'); return [...drop, { mood: 's' }, { act: feel(M, 'stuck') }, { base: ['stand', null] }, { go: s.approach }, { sit: s }, { base: ['stand', 's'] }]; }
  if (st === 'done') { const p = [700 - i % 4 * 31 + (i % 4 > 2 ? 124 : 0), 268 - (i / 4 | 0) * 14]; return [{ mood: 'j' }, { act: [...feel(M, 'joy'), ...feel(M, 'proud')] }, { base: ['stand', null] }, ...(b.box ? [] : [{ go: S('work').approach }, { face: i < 3 ? PI : 0 }, { box: true }]), { go: p }, { face: PI }, { box: false }, { act: [M.greet] }, { mood: '' }, { go: [[690, 562], [700, 636], [640, 590], [620, 640], [660, 660], [720, 680], [560, 700], [600, 690], [520, 700], [740, 600]][i] }, { face: -.4 }, { base: ['stand', 'i'] }]; }
  if (st === 'pass') { const y = 356, A = [[340, y], [508, y]]; return [...drop, { mood: '' }, { base: ['stand', null] }, { go: A[i] }, { wait: .1, both: 1 }, { go: A[1 - i] }, { face: 0 }, { base: ['stand', 'i'] }]; }   // 복도 양 끝에서 마주 걸어온다
  return [];
}
