# GPT·제미나이 일감 통로 `core/agents/tasks/`

선생님(2026-12-07 20:17): "gemini, gpt 다 연산력이 남아. 동시에 시킬 수 있는 것들은 시켜서 빠르게 처리하자." 서버 작업 `agent-tasks`(core/runner/jobs.json, 줄 codex)가 돌린다.

1. **누가 쓰나**: 지휘 본부·각 앱 Claude 세션이 `req/<id>.json` 한 장을 허브에 푸시한다. 쓰기 전에 `python3 core/tools/claim.py take agent-task-<id> --by "<세션>"`으로 선점해 같은 일감을 두 번 내지 않는다. id는 `YYYYMMDD-<gpt|gem>-<짧은 이름>`.
2. **모양**: `{id, to: "gpt"|"gemini"|"both", title, prompt, want: "json"|"md", not_before: ISO(선택, 예 2026-12-08T06:20+09:00), timeout_min(선택, 기본 20)}`. 프롬프트 끝에 공통 규칙(한국어·출처 이름·날짜·주소·[추정]·매수·매도 권유 금지·보유 종목 언급 금지)이 자동으로 붙는다.
3. **언제 도나**: `req/` 푸시를 보면 1~2분 안에. `not_before`가 아직이면 건너뛰고 다음 실행(once·감시·깨우기 `core/runner/kick/agent-tasks.txt` 내용 바꿔 푸시)에서 줍는다.
4. **어떻게**: Gemini = **CLI 먼저**(구독, API 키를 뺀 환경 — 석스님 12/8 14:06 "가능하다면 cli로"), 명령 없음·로그인 없음·한도면 API + google_search로 넘어감(결과 `route` 칸), GPT = Codex CLI 읽기 전용 + 웹 검색. 두 쪽을 동시에 돌리고, 한 건이 끝날 때마다 바로 푸시한다.
5. **결과**: `out/<id>.<gpt|gemini>.json`(메타 + `result` + Gemini는 `grounding` 검색 근거) 또는 `.md`. 실패는 `out/<id>.<쪽>.err.json`(다음 실행에서 한 번 더, 최대 2번). 결과가 있으면 다시 돌리지 않는다 — 다시 시키려면 새 id로.
6. **주의**: 결과는 참고 재료다. 숫자는 발행 전에 풀(`core/data/`)·원출처로 확인하고, 공개 화면에 옮길 때는 출처를 함께 단다.
