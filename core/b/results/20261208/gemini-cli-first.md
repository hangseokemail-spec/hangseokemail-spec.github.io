# 제미나이 CLI 먼저 — news-data 세 곳 (B 실행기, 2026-12-08 15:08~15:14)

## 결과: 반쯤 — news-data에 손이 닿지 않음
- **막힌 것**: 이 예약(B 실행기) 세션에는 `hangseokemail-spec/news-data` 접근이 없다(gh api 403 "scheduled task run cannot add repositories"). 예약 실행 중에는 저장소를 붙일 수 없어 세 파일(analyze_gemini.py · reddit_research.py · gemini_tasks.py)을 읽지도 고치지도 못했다.
- **대신 한 것**: 세 파일에 그대로 넣을 수 있는 한 파일 모듈 `core/b/results/20261208/gemini_cli_first.py`를 만들어 시험했다. 허브 `core/agents/tasks/run.py`의 run_gemini_cli·run_gemini 꼴 그대로(키 세 개 빼고 CLI → 실패·로그인 없음·한도·JSON 없음이면 원래 API 함수), 출처가 필요하면 프롬프트에 '근거 주소를 함께' 줄을 더하고 답 속 URL을 `grounding`으로 모은다. 반환 `(결과, route)` — route는 `cli` 또는 `api(CLI 안 됨: …)`.

## 서버 CLI 시험(core/ops/probe_gemini_cli.json, 15:01)
- ok=false, rc=41, why "auth — 구글 계정 로그인 필요"(gemini 0.72.1 설치됨, oauth 파일 없음). → 지금은 넣어도 전부 API로 넘어가니 도는 일은 멈추지 않는다. **석스님 손 한 번**: 서버에서 `gemini` 한 번 실행해 구글 계정(제미나이 계정 C)으로 로그인.

## 가짜 gemini 명령 시험(PATH 앞에 셸 한 줄)
| 경우 | text | json |
|---|---|---|
| 정상 응답 | cli, 모델 gemini-cli:gemini-2.5-pro, 근거 1개 | cli, data {"a":1} |
| 로그인 없음(rc 41) | api(CLI 안 됨: rc=41 auth) | 같음 |
| 한도(429) | api(CLI 안 됨: rc=1 quota) | 같음 |
| GEMINI_ROUTE=api | api(GEMINI_ROUTE=api) | — |

## 넣는 법(news-data를 붙인 세션 — A 또는 다음 B 채팅, 파일마다 세 줄)
1. 이 모듈을 news-data `tools/gemini_cli_first.py`로 복사.
2. 각 파일의 Gemini API 부르는 자리: `res, route = cli_first(prompt, lambda: <원래 API 호출>, want='text'|'json', need_sources=<출처 필요>)` — CLI 결과는 `text`/`data` 칸, API 결과는 원래 모양이니 그 자리에서 둘을 맞춘다. 기록에 `route` 칸.
3. 화~토 04:20~08:45 KST에는 news-data에 쓰지 않음, 푸시 전 git pull --rebase.

## 대안(고르기)
- A: 전략실(news-data가 붙은 세션)이 위 3단계로 넣는다 — 15분 일. **제가 고르면 A.**
- B: 석스님이 claude.ai 새 채팅에서 B 실행기 예약을 news-data까지 붙여 다시 만든다(저장소 둘: hangseokemail-spec.github.io·news-data) — 앞으로 news-data 일감도 B가 받을 수 있다.
