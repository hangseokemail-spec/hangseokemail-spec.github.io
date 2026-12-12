# 제미나이 4 계열 — 일마다 모델 고르기 (Antigravity = 제미나이만)

석스님 12/9 05:20 "안티그래비티는 제미나이류를 더 쓰도록 설계해..네온 등.. 거기서 소넷을 쓸 거면 걍 api로 우리 소넷 쓰고,, 거기서만 얻을 수 있는 걸 써야지.. 다양성과 각기 잘하는 주특기". 규칙 원문 `core/projects/hq.md` 공통 규칙 '주특기 지도'.

## 쓰는 법 (일감 통로 `core/agents/tasks/req/<id>.json`, `to: "gemini"`)
- `"model"`: 짧은 이름 `neon`·`carbon`·`hydrogen`·`orchestrator`(Carbon)·`orchestrator-neon`·`orchestrator-argon` 또는 전체 이름(`gemini-4-neon-low` 등 — 목록 `core/ops/agy_models.json`). `"effort"`: `low|medium|high|xhigh`(4 계열만, Carbon은 xhigh 없음 → high).
- `model`이 없으면 `"kind"`로 기본값을 고른다 → 아래 '일 → 모델' 표(`models.json` `kind_default`). kind도 없으면 agy 기본 모델.
- 우선순위: req `model` > 배치표(`core/agents/routing.json`의 job — `job` 칸을 준 일감) > kind 기본값 > agy 기본.
- 정한 모델로 일반 실패하면 agy 기본 모델로 한 번 더(결과 `note`에 까닭), 그래도 안 되면 API(`"api_fallback": false`면 안 넘김).
- 클로드 이름(opus·sonnet)은 제미나이 줄에서 받지 않는다 — Antigravity 안 Claude(D줄, `to: "claude"`)는 **비상용**(A·B·API가 모두 막혔을 때만, `compute.py pick`이 자동으로 고름). 클로드가 필요하면 우리 API(`core/tools/claude_api.py`).

## 일 → 모델 (기본값)
| kind(같은 뜻) | 할 일 | 기본 모델 | 정한 근거 |
|---|---|---|---|
| `summary`(digest·long_read·extract·report_card·polish) | 긴 자료 읽기·요약(정리층 덩이·어닝콜 전문·10-K) | `models.json` 참고(시험 전 Neon High) | 시험 과목 long_read |
| `code`(code_review) | 코드 검토 | 시험 전 Carbon High | 시험 과목 code_review |
| `web`(fact·source·web_research) | 웹 조사·원천 찾기·사실 확인 | 시험 전 Neon High | 시험 과목 web_research |
| `research`(multi·orchestrator) | 여러 단계 조사 | Orchestrator(Carbon) — 고정 | 일감 지시 |
| `reason`(plan·rebuttal·idea) | 기획 검토·반론·아이디어 | Neon High — 고정(어림) | 시험 과목 없음 — 역할 시험 묶음 '반론' 과목이 생기면 그 점수로 |
- 이 표의 '시험 전' 칸은 첫 시험(아래 자동 표)이 끝나면 `models.json`이 바뀐다 — **지금 쓰이는 값은 언제나 `models.json` `kind_default`**.

## 시험 방법 (`core/agents/tasks/model_trial.py`)
- 과목 3개 고정 표본(`core/models/trials/battery/subjects.json` — 역할 시험 묶음과 같은 폴더): 긴 자료 읽기(가상 정리층 덩이 12항목 → 사건 카드 JSON, 정답 숫자 15개·소문 1·광고 1), 코드 검토(버그 6개 심은 diff), 웹 조사(NYSE 휴장일·FOMC 일정·BLS 고용보고서 공식 주소).
- 모델 5개(`gemini-4-neon-high`·`carbon-high`·`hydrogen-high`·`gemini-pro-orchestrator-neon`·`gemini-pro-orchestrator`) × 과목 3 = req 15장, `api_fallback: false`·`trial`(다른 모델로 넘어가 섞이지 않게 기본 모델 재시도도 안 함).
- 채점: 코드(정답 대조 0~1)×2.5 + 클로드 블라인드(claude_api work, 칸 misc, 과목당 1번, 순서 섞음)×0.5 = 0~5점. 과목 1등(동점이면 빠른 쪽 → 토큰 적은 쪽)을 `models.json` `kind_default`에 넣는다(`fixed` 칸은 안 바꿈).
- 서버 `gem-model-trial`(signal 줄, 20분마다 `--check`로 할 일 있을 때만): 덜 왔으면 표를 '기다림'으로 갱신하고 25분마다 agent-tasks를 깨움, 다 오면 채점·표·기본값. 다시 시험하려면 `make --trial <새 id>` 후 푸시.
- 한도 소모는 제미나이 주간 남은 양(시험 전·후, `core/ops/agy_usage.json`)과 칸마다 토큰으로 본다.

## D줄 시험 기록 (`20261209-cl-run-review` — 기록만, 이후 D줄 정기 사용 안 함)
- 12/9 05:21~05:28 서버: `agy --model claude-opus-5-5-high`는 모델 이름·인자를 받았지만 Claude가 터미널 명령을 쓰려다 머리 없는 실행의 권한 자동 거부로 실패 → 안전장치가 도움말(`out/_agy_help.txt`)을 남기고 제미나이(agy 기본)로 넘겨 `out/20261209-cl-run-review.claude.md`(route `cli · D줄 대신`, 456초·74,242토큰). 검토 내용은 B가 run.py D줄에 반영(c94cbe0c4).
- 석스님 12/9 05:20 결정으로 D줄은 비상용 — 정기 일감에 `to: "claude"`를 쓰지 않는다.

## 시험 결과 (자동)
<!-- 자동 표 시작(model_trial.py grade가 덮어씀) -->
### 시험 20261209-mt — 2026-12-09 11:39 표 갱신

| 모델 | 긴 자료 읽기(정리층 덩이 요약)<br>점수·초·토큰 | 코드 검토(버그 심은 diff)<br>점수·초·토큰 | 웹 조사(원천 찾기)<br>점수·초·토큰 | 합계 점수 |
|---|---|---|---|---|
| gemini-4-neon-high | 5.0 · 65초 · 8722 | 4.5 · 47초 · 8640 | 실패(agy rc=0 fail: ermission that headless m) | 9.50 |
| gemini-4-carbon-high | 5.0 · 168초 · 29739 | 실패(agy rc=0 fail: ermission that headless m) | 실패(agy rc=0 fail: ermission that headless m) | 5.00 |
| gemini-4-hydrogen-high | 4.5 · 22초 · 17214 | 5.0 ★ · 29초 · 17407 | 실패(agy rc=0 fail: ermission that headless m) | 9.50 |
| gemini-pro-orchestrator-neon | 5.0 ★ · 56초 · 19495 | 5.0 · 55초 · 9724 | 실패(agy rc=0 fail: ermission that headless m) | 10.00 |
| gemini-pro-orchestrator | 5.0 · 71초 · 22864 | 5.0 · 54초 · 19703 | 실패(agy rc=0 fail: ermission that headless m) | 10.00 |

- 점수 0~5 = 코드 채점(정답 대조, 0~1)×2.5 + 클로드 블라인드 채점(1~5)×0.5 — 클로드 채점이 없으면 코드×5. ★ = 과목 1등(동점이면 빠른 쪽).
- 한 줄 평(코드 · 클로드):
  - neon-high · long: 숫자 15/15 · 사건 7개 · 소문 표시 O · 광고 버림 O · 클로드 5.0점 "사건 묶기·숫자·소문 표시 정확하고 군더더기 없음."
  - neon-high · code: 버그 6/6(mutable_default,silent_except,saturday,dst,naive_aware,token_print) · 지적 9개 · 클로드 4.0점 "6개 버그는 모두 맞췄으나 경로 계산 방식 지적은 스타일이라 지시에 어긋난다."
  - carbon-high · long: 숫자 15/15 · 사건 7개 · 소문 표시 O · 광고 버림 O · 클로드 5.0점 "사건 분리·숫자·소문 표시 정확. 버린 항목 까닭도 맞다."
  - hydrogen-high · long: 숫자 15/15 · 사건 7개 · 소문 표시 O · 광고 버림 O · 클로드 4.0점 "내용은 맞지만 사건 제목이 다른 답보다 빈약하다(수치·방향 생략)."
  - hydrogen-high · code: 버그 6/6(mutable_default,silent_except,saturday,dst,naive_aware,token_print) · 지적 5개 · 클로드 5.0점 "6개 버그를 5개 항목으로 간결하게 묶어 정확히 짚었고 군더더기가 없다."
  - orchestrator-neon · long: 숫자 15/15 · 사건 7개 · 소문 표시 O · 광고 버림 O · 클로드 5.0점 "정답 메모와 거의 일치. 숫자·소문·버린 항목 모두 깔끔."
  - orchestrator-neon · code: 버그 6/6(mutable_default,silent_except,saturday,dst,naive_aware,token_print) · 지적 9개 · 클로드 5.0점 "심은 버그 6개를 모두 짚고 수정안도 구체적이며 군더더기가 적다."
  - orchestrator · long: 숫자 15/15 · 사건 7개 · 소문 표시 O · 광고 버림 O · 클로드 5.0점 "사건 7개, 숫자 전부, Polar 소문 표시, 광고·재전송 정리 모두 정확."
  - orchestrator · code: 버그 6/6(mutable_default,silent_except,saturday,dst,naive_aware,token_print) · 지적 9개 · 클로드 5.0점 "6개 버그를 모두 정확히 짚었고 tzdata 확인 같은 실용적 보충도 적절하다."
- 한도 소모: 제미나이 주간 남은 양 92.0%(12-09T03:17) → 92.0%(12-09T03:17) — 그 사이 다른 일감 몫도 섞임, 모델별 비교는 토큰 칸으로.
- 일 → 모델 기본값(models.json kind_default에 넣음): summary = gemini-pro-orchestrator-neon · code = gemini-4-hydrogen-high
- 클로드 채점 long: claude_api work · $0.029
- 클로드 채점 code: claude_api work · $0.024
- 기본값 바뀜: summary: gemini-4-neon-high → gemini-pro-orchestrator-neon · code: gemini-4-carbon-high → gemini-4-hydrogen-high
<!-- 자동 표 끝 -->

## 그록 CLI 시험 (자동 — core/runner/probe_grok.py, O-hq-그록CLI)
- 때: 2026-12-13T07:54:02+09:00 · 판: grok 1.0.106 (f5c6f2a85b5a) · 로그인: 안 됨 · 까닭: 2번 시도 모두 승인이 안 됨(코드 만료로 봄) · 도구: web_search,web_fetch,x_search(셸 뺌)
| 시험 | 됨 | 초 | --always-approve | 실패 까닭 |
|---|---|---|---|---|
| (로그인 전이라 시험 안 함) | | | | |
- 결과 본문: core/agents/tasks/out/20261213-grok-trial-*.grok.md(성공만, 실패는 .grok.err.json) · 통로 줄: run.py `to: "grok"`(로그인 전엔 건너뜀)
