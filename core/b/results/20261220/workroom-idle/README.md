# 작업실 — 쉬는 동료와 맞는 일 짝짓기 (B 실행기 12/19 20:39~)

## 설계
- 쉬는 동료 = 상태 rest·sleep이고 명부에 깨우는 길(wake)이 있는 동료.
- 남은 일 네 곳: ① `core/b/inbox` — '처리:' 없음·선점 없음·할 때 지남·`실행: API` 아님 ② `core/agents/tasks/req` — out에 결과 없음, 2일 안 ③ `core/signal/hq/inbox` 안 읽은 편지(클로드 A·B 듀엣에게만) ④ `workroom/goals.json` 안 끝난 목표(남은 일이 없을 때만, 한 목표는 한 동료에게만).
- 짝짓기 차례(밖으로 안 냄): 이미 그 동료 앞으로 온 일(req의 to·B 일감함은 클로드 B) → 사용 노트 주특기 낱말 맞음 → 명부 good 맞음. B 일감함은 저장소를 만질 수 있는 클로드 B·아스트라·B 듀엣에게만.
- 제약: 그록 05~10시(질문판), 네온 동시 2건 미만·구독 길, 뮤즈 메일이라 급하지 않은 일만.
- 공개: 제목(60자)·이름·출처·이유 한 줄. 자산관리·계좌·가족 낱말 제목은 뺌. 점수 없음.

## 파일
- `core/workroom/idle_suggest.py`(새), `core/workroom/build_state.py`(8절 — state.idle·idle_suggest.json), `workroom/wr.js`(renderIdle, v45)·`wr.css`(v44)·`index.html`, `core/workroom/README.md`.
- 여기: `shot.js`(시험 화면), `화면-쉬는동료.png`(1366×1024), `idle_suggest-예.json`(12/19 20:4x 실제 허브로 지은 예).

## 확인
- 1366×1024: 칸 높이 79px, 가로 넘침 없음, 페이지 오류 0, 누르면 이유 한 줄 펼침.
- 예(20:4x): 아스트라 쉼 → seoks.app 허용 목록 확인 / 뮤즈 쉼 → 협의체 자리 2건(이미 뮤즈 앞) / B 듀엣 쉼 → 목표 '앨범·추억 영상'. 그록은 시각 밖이라 빠짐.
