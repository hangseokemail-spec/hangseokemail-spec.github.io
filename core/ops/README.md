# 측정 장부 (core/ops)

선생님 지시(2026-11-28 08:46): "앞으로 일주일간 각 앱과 행동이 사용하는 토큰량 체크해줘. 그리고 다음주 토요일 오전 9시에 리포트 줘.. 외부 api 사용한것도 측정해줘."
측정 기간 1차: **2026-11-28(토) ~ 12-05(토) 07:59**. 보고: 12/5(토) 09:00 전(예약 「주간 토큰 보고」). 그 뒤에도 장부는 계속 적는다.

## 누가 무엇을 적나 — 모든 Claude 작업의 마지막 단계
1. **일꾼(하위 에이전트) 토큰**: 완료 알림 끝의 `subagent_tokens`(또는 `total_tokens`)·`tool_uses`·`duration_ms`를 단계마다 모아
   `python3 core/tools/runlog.py add <앱> <작업> "<역할|모델|토큰|도구수|밀리초>" …` (Paper는 news-data `tools/usage_log.py`가 같은 일을 하고, 주간 보고가 거기서 읽는다)
2. **주 세션 한 줄**: `python3 core/tools/runlog.py run <앱> <작업> --start HH:MM --end HH:MM --edition 정식|축소|비상|자동 [--late 분] [--missing 빠진 숫자 수]`
   주 세션(진행 담당) 자체의 토큰은 재는 길이 없다. 대신 실행 시간·판 단계를 남기고, 주간 보고에서 '재지 못한 몫'으로 따로 밝힌다(추측 숫자 금지).
3. **외부 API**: 부른 코드가 응답의 사용량을 그대로 적는다.
   - Claude API: 응답 `usage.input_tokens/output_tokens` + 단가로 달러 → `runlog.py api <앱> claude_api <모델> --in N --out N --usd X` (chart-api는 이미 `chart/db/api/runs`에 남김 — 주간 보고가 거기서도 읽음)
   - OpenAI(GPT): 응답 `usage.prompt_tokens/completion_tokens` → `openai`
   - Gemini: 구독 앱 예약 작업은 토큰이 안 보이므로 `--units 1`(실행 1회)만. API 키로 부르는 곳이 있으면 `usageMetadata` → `gemini`(종량 과금 여부를 함께 note에)
   - Finviz: 요청 수 → `finviz --units <요청 수>`
   - Higgsfield: 실행 전후 `balance` 차이 → `higgsfield --units <크레딧>`
   - 깃허브 액션이 부르는 곳(다른 저장소)은 그 저장소 `data/ops/api_log.jsonl`에 같은 칸으로 적는다(주간 보고가 모아 읽음).
4. 숫자는 도구·응답이 준 값만. 못 받았으면 그 줄을 건너뛰고 note에 "사용량 없음".

## 주간 보고가 읽는 곳
- 허브 `core/ops/run_log.jsonl`, `chart/db/api/runs/`
- 허브 `core/ops/ask/<YYYY-MM>.json` — 앱별 질문하기·Claude API 사용량(서버 작업 ask-usage가 매일 23:50, 주문 O-hq-질문사용량 12/1)
- news-data `data/ops/<날짜>_usage.json`, `data/ops/api_log.jsonl`
- seoks·top100-work·seoks-ledger의 `data/ops/api_log.jsonl`(있으면)
- `core/fresh/punctuality.jsonl`(정시), 예약 목록의 실행 기록(list_triggers last_run)
