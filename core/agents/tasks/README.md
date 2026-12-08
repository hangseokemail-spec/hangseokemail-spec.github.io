# GPT·제미나이·Claude(D줄) 일감 통로 `core/agents/tasks/`

선생님(2026-12-07 20:17): "gemini, gpt 다 연산력이 남아. 동시에 시킬 수 있는 것들은 시켜서 빠르게 처리하자." 서버 작업 `agent-tasks`(core/runner/jobs.json, 줄 codex)가 돌린다.

1. **누가 쓰나**: 지휘 본부·각 앱 Claude 세션이 `req/<id>.json` 한 장을 허브에 푸시한다. 쓰기 전에 `python3 core/tools/claim.py take agent-task-<id> --by "<세션>"`으로 선점해 같은 일감을 두 번 내지 않는다. id는 `YYYYMMDD-<gpt|gem|cl>-<짧은 이름>`.
2. **모양**: `{id, to: "gpt"|"gemini"|"claude"|"both", title, prompt, want: "json"|"md", not_before: ISO(선택, 예 2026-12-08T06:20+09:00), timeout_min(선택, 기본 20)}`. 프롬프트 끝에 공통 규칙(한국어·출처 이름·날짜·주소·[추정]·매수·매도 권유 금지·보유 종목 언급 금지)이 자동으로 붙는다.
3. **언제 도나**: `req/` 푸시를 보면 1~2분 안에. `not_before`가 아직이면 건너뛰고 다음 실행(once·감시·깨우기 `core/runner/kick/agent-tasks.txt` 내용 바꿔 푸시)에서 줍는다.
4. **어떻게**: Gemini = **CLI 먼저**(구독, API 키를 뺀 환경 — 석스님 12/8 14:06 "가능하다면 cli로"), 명령 없음·로그인 없음·한도면 API + google_search로 넘어감(결과 `route` 칸), GPT = Codex CLI 읽기 전용 + 웹 검색. 두 쪽을 동시에 돌리고, 한 건이 끝날 때마다 바로 푸시한다.
5. **결과**: `out/<id>.<gpt|gemini|claude>.json`(메타 + `result` + Gemini는 `grounding` 검색 근거) 또는 `.md`. 실패는 `out/<id>.<쪽>.err.json`(다음 실행에서 한 번 더, 최대 2번). 결과가 있으면 다시 돌리지 않는다 — 다시 시키려면 새 id로.
6. **주의**: 결과는 참고 재료다. 숫자는 발행 전에 풀(`core/data/`)·원출처로 확인하고, 공개 화면에 옮길 때는 출처를 함께 단다.
7. **D줄 — Antigravity 안 Claude(`to: "claude"`, 2026-12-09 B 열림)**: **석스님 12/9 05:20 결정으로 비상용**(Antigravity는 제미나이 4 계열만, 클로드는 우리 API — A·B·API가 모두 막혔을 때만, 후속 B 일감 `20261209-0540`). 구독 A·B와 따로 도는 Claude Opus·Sonnet 5.5 몫(남은 양 `core/ops/agy_usage.json` 'Claude and GPT models' 줄, 계기판 `compute.py status`의 D). 맞는 일: 초안·정리·코드 검토·독립 검수·조사 보조(웹 조사는 제미나이가 먼저). 판단·최종 종합은 A. 모델이 A·B와 같아 교차 확인(다른 시각)은 제미나이로.
   - **쓰는 법**: `req/<id>.json`(id는 `YYYYMMDD-cl-<짧은 이름>`)에 `"to": "claude"`(여럿이면 `["gemini","claude"]`). 고칠 코드를 보여 줄 때는 `"files": ["core/…/x.py", …]`(허브 기준 경로) — 서버가 임시 폴더에 **읽기 전용 사본**을 만들어 그 안에서 agy를 돌리고, 합쳐 60KB 안이면 본문도 프롬프트에 붙인다(`.env`·비밀·seoks-ledger 경로는 빼고 '못 붙인 파일'로 알림). 프롬프트가 90KB를 넘으면 사본 폴더의 `prompt.md`로 넘긴다. 규칙 꼬리: 초안·정리·코드 검토는 `"rules": "work"`(웹 출처 규칙 없이, md·json 둘 다), 두 번째 시각 JSON 틀은 `"rules": "review"`, 빈칸이면 조사 규칙(출처 주소 필수).
   - **모델 고르기**: `"model": "opus"|"sonnet"`(또는 `claude-opus-5-5-high`처럼 전체 이름), `"effort": "low"|"medium"|"high"`. 기본 Opus high(서버 환경 변수 `AGY_CLAUDE_MODEL`로 바꿈). 짧은 정리·형식 맞추기는 sonnet medium, 코드 검토·설계 초안은 opus high.
   - **커밋 안 함**: agy는 사본 폴더에서만 돌고 저장소에 쓰거나 커밋·푸시하지 않는다(프롬프트 끝에 규칙이 붙음, 비밀 이름 환경 변수도 빼고 실행). 결과 `out/<id>.claude.{json,md}`만 실행기가 올리고, **적용은 결과를 받은 A·B가** 한다.
   - **격리 수준**: OS 격리는 아니다 — 같은 사용자로 돌고, 막는 것은 머리 없는 실행의 권한 자동 거부(12/9 서버 실측: 터미널 명령 거부)·저장소 밖 사본 폴더·규칙 문구·비밀 이름 환경 변수 빼기. `--dangerously-skip-permissions`는 붙이지 않는다. 터미널 명령이 거부돼 실패하면 '도구 쓰지 말라'는 문구로 한 번 더 시킨다.
   - **안 될 때**: Claude 쪽이 실패하면 `out/_agy_help.txt`에 `agy --help`·`agy models`를 남기고 같은 일을 제미나이로 넘긴다(결과 `route`에 'D줄 대신', `note`에 까닭). 넘기지 않으려면 `"fallback": false`(실패로 남아 다음 실행에서 한 번 더).
8. **협의체 자리 — GPT·제미나이는 동료(12/9 05:17 석스님 "협의체 구성에도 한 자리씩은 넣어주고.. 잘하면 2~3자리")**: 협의체(위원회·판정단·설계 검토) 하나마다 클로드 자리 외에 **GPT 1자리 이상·제미나이 1자리 이상**. 자리 수는 배치표 `core/agents/routing.json` `council_seats`와 채택률(`core/agents/second_opinion.jsonl`의 who별 채택·부분 비율, `gemini_eval.py report`)로 — 최근 4주 채택률이 높은 쪽은 2~3자리(같은 회사 안에서는 서로 다른 모델·관점). GPT 자리는 12/20까지(그 뒤 제미나이 다른 모델이 이어받음 — `until_gpt`). 자리마다 `req/` 한 장(같은 id에 `to` 둘이면 같은 질문 두 자리, 관점을 달리하려면 id를 나눔). 받는 태도·기록은 두 번째 시각과 같다 — 기본 받아들이고 버릴 때만 까닭 한 줄, 자리별 판정은 `second_opinion.py decide --id <id> --who gpt|gemini`.
   - 틀(한 협의체에 세 자리 — 클로드 의장은 세션):
     ```
     req/20261210-council-레이더판정-gpt.json   {"id":"20261210-council-레이더판정-gpt","to":"gpt","rules":"work","kind":"council","job":"council_seats","want":"json","title":"협의체 레이더 판정 — 반론석","prompt":"너는 협의체의 반론석이다. 아래 안의 가장 강한 반대 근거 5개와 그 근거가 맞을 조건을 JSON {\"seat\":\"반론\",\"points\":[{\"claim\",\"why\",\"if_true\",\"confidence\"}]}로 … <안 본문>"}
     req/20261210-council-레이더판정-gem.json   {"id":"…-gem","to":"gemini","rules":"work","kind":"council","job":"council_seats","want":"json","title":"… — 자료석","prompt":"너는 협의체의 자료석이다. 아래 안을 받친 숫자·원문을 다시 읽고 빠진 자료·다른 해석을 … <안 본문 + 자료>"}
     ```
     잘하는 쪽이 늘면 같은 틀로 `-gpt2`·`-gem2`(다른 관점: 찬성석·위험석·실행석 등). 결론은 클로드 의장이 자리별 답을 나란히 놓고 정한다.
   - 기획·코드는 협의체가 아니어도 둘 다에게: `second_opinion.py ask --kind plan <문서>`·`--kind code --diff <범위>`가 기본으로 GPT·제미나이 두 자리(결과 `out/<id>.gpt.json`·`<id>.gemini.json`, 한쪽이 늦으면 온 것만으로 — `wait`). 금요일 18:00 서버 `peer-ideas`가 지난주 바뀐 주문·위키 요약으로 '이 체계를 더 낫게 할 아이디어 5개'씩 받아 `core/agents/ideas/<YYYY-Www>.json`에 모음(`peer-ideas-collect`) → 일요일 융합 브리핑 재료.
9. **제미나이 모델 고르기(12/9 B — 석스님 05:20 "안티그래비티는 제미나이류를 … 네온 등 … 각기 잘하는 주특기")**: 제미나이 줄은 `"model"`(짧은 이름 `neon`·`carbon`·`hydrogen`·`orchestrator`·`orchestrator-neon` 또는 전체 이름, `"effort"` low~xhigh)로 agy 모델을 고른다. 없으면 `"kind"`(summary·code·web·research·reason과 같은 뜻 낱말)로 `models.json` `kind_default` — 시험 점수로 코드가 고친다(`model_trial.py`, 서버 `gem-model-trial`). 표·근거·쓰는 법은 `MODELS.md`. 정한 모델이 안 되면 agy 기본 → API(`"api_fallback": false`면 안 넘김).
