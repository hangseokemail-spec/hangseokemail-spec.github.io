// node workroom/say.test.js — 말풍선 글: 한 줄, 쉬운 말, 코드 이름 없음, 모르면 비움
const { line } = require('./say.js'), W = (task, o) => line({ state: 'work', kind: 'code', task, ...o }); let bad = 0;
const T = [
  [W('ask.py codex|agy folder seat [resume_thread_id]'), ''], [W('gemchat-pull — 제미나이 채팅 답 받기'), '자료 받아 오는 중'], [W('실적 레이더 카드 쓰기'), '실적 레이더 글 쓰는 중'], [W('모델 시험 채점'), '채점 중'], [W('브리프 원고 심사'), '브리프 심사 중'],
  [W('제미나이 사용량 재기'), '사용량 재는 중'], [W('열어 둔 대화에서 일하는 중 (노트북)', { project: '노트북에서 하는 일' }), ''], [W('스레드에서 일하는 중', { project: '상황실' }), '상황실 일 하는 중'],
  [W('증권사 리포트 고르기', { kind: 'research' }), '리포트 고르는 중'], [W('여행 지도 만들기 외 2건'), '여행 지도 만드는 중'], [W('성장 앨범 표지 기획'), '앨범 기획 중'], [W('점심 메뉴 고르기'), '메뉴 고르는 중'], [W('TOP100 회사 3분기'), 'TOP100 일 하는 중'], [W('브리프 첫 호'), '브리프 첫 호'],
  [W('두 번째 시각(code) 20261218-044158-so-code', { kind: 'research' }), '자료 찾는 중'], [W('끝냄 — [B 실행기] 끝냄 — 타점 (tactic 60) (기', {}), ''], [line({ state: 'rest', task: '방금 끝냄: 브리프 쓰기' }), ''], [line({ state: 'wait', kind: 'ask', task: '석스님께 물음: 올릴까요' }), '석스님께 여쭙는 중'],
];
for (const [got, want] of T) if (got !== want) { bad++; console.log('틀림:', JSON.stringify(got), '≠', JSON.stringify(want)); }
for (const [t] of T) if (t.length > 16 || /[a-z_|/\\]/.test(t)) { bad++; console.log('길거나 코드 이름:', t); }
console.log(bad ? `걸린 것 ${bad}` : `통과 ${T.length}`); process.exit(bad ? 1 : 0);
