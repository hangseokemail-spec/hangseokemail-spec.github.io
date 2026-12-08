# Antigravity는 제미나이 4 계열을 일마다 골라 쓰기 — B 실행기, 2026-12-09 05:33~05:44

hq 일감 `20261209-0540-agy-제미나이모델-고르기`(석스님 12/9 05:20 "안티그래비티는 제미나이류를 더 쓰도록 … 거기서만 얻을 수 있는 걸 써야지.. 다양성과 각기 잘하는 주특기"). 커밋 46affae0c.

## 한 일
1. **run.py 제미나이 줄 `model` 칸** — 짧은 이름 `neon`·`carbon`·`hydrogen`·`orchestrator`(Carbon)·`orchestrator-neon`·`orchestrator-argon` 또는 전체 이름(`core/ops/agy_models.json` 목록), `effort` low|medium|high|xhigh(4 계열, Carbon은 xhigh 없어 high). 없으면 `kind`로 `core/agents/tasks/models.json` `kind_default`(새 파일) — summary(긴 자료 읽기·요약)·code·web·research(Orchestrator 고정)·reason(기획 검토·반론, 어림 고정). 클로드 이름은 제미나이 줄에서 받지 않음.
   - 정한 모델로 일반 실패면 agy 기본 모델로 한 번 더(note에 까닭) → 그래도 안 되면 API. `api_fallback: false`면 API로 안 넘김, `trial` 일감은 기본 모델 재시도도 안 함(시험이 섞이지 않게). GPT 대신·D줄 대신 길도 같은 모델 고르기. 결과 메타·`_eval.jsonl`에 kind·trial.
   - 시험(가짜 agy): kind fact → neon-high, 모델 지정 → `--model` 그대로, 모르는 모델 → 기본 모델로 재시도 성공, trial+api_fallback false → 실패로만 남음.
2. **모델 시험 — 서버에 걸어 둠**: `core/agents/tasks/model_trial.py` + 고정 표본 `core/models/trials/battery/`(subjects.json·long_read.md·code_review.diff — 역할 시험 묶음과 같은 폴더라 새모델 일감이 그대로 쓸 수 있음).
   - 과목 3: 긴 자료 읽기(가상 정리층 덩이 12항목 → 사건 카드, 정답 숫자 15·소문 1·광고 1), 코드 검토(버그 6개 심은 diff), 웹 조사(NYSE 휴장일·FOMC 일정·BLS 고용보고서 공식 주소).
   - 모델 5: gemini-4-neon-high · gemini-4-carbon-high · gemini-4-hydrogen-high · gemini-pro-orchestrator-neon · gemini-pro-orchestrator → req 15장 `core/agents/tasks/req/20261209-mt-*.json`, **not_before 12/9 09:00**(아침 브리프 창에 제미나이 줄을 막지 않게).
   - 채점: 코드(정답 대조 0~1)×2.5 + 클로드 블라인드(claude_api work·칸 misc, 과목당 1번 — 약 3번 호출, 몇 센트)×0.5 = 0~5점. 과목 1등(동점이면 빠른 쪽 → 토큰 적은 쪽)을 `models.json` `kind_default`에 코드가 넣고 `core/agents/tasks/MODELS.md` 자동 표를 덮어씀. 한도 소모는 제미나이 주간 남은 양 전·후 + 칸마다 토큰.
   - 서버 작업 **`gem-model-trial`**(signal 줄, 매시 07·27·47분, skip_if `--check` — 할 일 없으면 기록 없이 건너뜀, watch `core/agents/tasks/trials`): 덜 왔으면 표를 '기다림'으로 갱신하고 09:00 직후 한 번·그 뒤 25분마다 agent-tasks를 깨움(`kick/agent-tasks.txt`), 다 오면 채점.
   - 가짜 결과로 시험: 덜 옴 → 깨움·표 기다림 / 다 옴 → 채점·★·기본값 바뀜 기록 / 실패 칸 0점 / 클로드 채점기 가짜로 점수 섞임 확인.
   - **지금 서버 결과는 아직 없음** — 09:00 뒤 agent-tasks가 돌고 gem-model-trial이 채점하면 표·기본값이 저절로 채워진다(사람·세션 손 필요 없음).
3. **compute.py pick** — D(Antigravity 안 Claude)를 모든 순서표에서 빼고 **비상용**: 그 일의 줄이 다 막혔고 A·B·API(이달 달러 ≥ 달 경보선)가 모두 막혔을 때만 D(수집·기계·게임은 비상이어도 D 아님). 초안 = C → API → B → A, 검수·코드검토 = C → GPT → B → A, 코드 = B → A. 남은 양 나누기에서 D 뺌. 지금 계기판: 초안·검수·코드검토·조사 → C, 코드·판단 → A(B 바닥). 비상 흉내(A·B·C 바닥·API 막힘) → D, API 살아 있으면 D 안 고름 확인.
4. **공지판** `core/agents/COMPUTE_NOTICE.md` 표에 D줄 한 줄 — '비상용, compute pick이 그때만, 정기 일감에 to: claude 안 씀'.
5. **시험 일감 `20261209-cl-run-review` — 기록만**: MODELS.md 'D줄 시험 기록' 절(Opus high 모델 이름·인자는 받음 → 터미널 권한 자동 거부로 실패 → 제미나이가 대신, 456초·74,242토큰, 검토는 c94cbe0c4에 반영). 이후 D줄 정기 사용 없음.

## 두 번째 시각
- `20261209-so-code-agy-model`(code_review → GPT+제미나이, run.py·model_trial.py·compute.py diff 3.3만 자) 올림 — 기다리지 않음.

## 막힌 것·대안
- 시험이 09:00 전에는 안 돈다(아침 창 보호). 09:00 직후 gem-model-trial이 agent-tasks를 깨우지 못하면(깨우기 파일 감시가 서버 자기 커밋을 못 볼 때) 다른 일감 푸시 때 같이 돈다 — 그래도 안 돌면 `core/runner/kick/agent-tasks.txt` 내용을 바꿔 푸시.
- 서버 API 키가 없거나 칸 misc가 닫혀 있으면 클로드 채점 없이 코드 점수×5로 정한다(MODELS.md에 '클로드 채점 실패' 한 줄).
- reason(기획 검토·반론) 기본값은 시험 과목이 없어 어림 — 새모델 일감이 '반론' 과목 표본을 만들면 같은 도구로 과목만 더하면 된다(`subjects.json`에 한 덩이 + `GRADERS`).
