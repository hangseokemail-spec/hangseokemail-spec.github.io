# ~~GPT(Codex) 종료 준비~~ — **취소(2026-12-12 17:08 석스님 "그럼 일단 gpt는 유지할께.. 앞으로도 gpt 활용해..이거 계속 활용하는 식으로 로직 정비해")**

> 아래 목록은 기록으로만 둔다. 끄거나 옮기지 않는다. GPT 줄은 계속 돌고, 코드의 GPT 종료일(GPT_LAST·GPT_END)은 2099-12-31로 바꿨다. 배치표 `routing.json`의 until_gpt는 모두 뺐다.

(옛 제목) GPT(Codex) 종료 준비 — 12/21부터 GPT 없이 (주문 O-hq-GPT종료준비)

석스님 12/7 20:27 "이달 말이면 gpt는 구독을 끊을 생각 … gemini와 클로드 2계정을 이용해 볼까 … 12월 21일까지만 이용할 수 있어".
**12/20까지는 남은 사용량 안에서 그대로 쓴다**(12/7 기준 GPT 주간 84% 남음, 제미나이 주간 1% 사용). 12/21 00:00부터 Codex 인증 작업이 실패 편지를 쏟지 않게 아래 '바꿈'을 12/20까지 끝낸다.
만든 곳: 주문서 실행기 12/7 21:55(1·2단계 — 목록·대안). 3단계(바꾸기·`enabled:false`·AGENTS.md·WIKI.md GPT 줄)는 12/20까지 A 실행기.

## 1. 목록 — GPT·Codex에 기대는 것 (core/runner/jobs.json lane `codex` + 코드·지시문)
| # | 작업(서버) | 하는 일 | 언제 도나 | 읽는 곳 | 대안(2단계) | 바꿀 때 |
|---|---|---|---|---|---|---|
| 1 | `nd-research-gpt` (news-data `tools/research_gpt.py`) | Paper GPT 조사원(웹 검색 요약) | 매일 04:40 cron | Paper 04:55 재료, `core/fresh/ready.py` 'GPT 조사원' 항목 | **제미나이로 바꿈** — 같은 형식으로 `research-gemini` 트리거(이미 있음)를 04:40 cron으로, 출력 `research_gemini.json`. ready.py 항목을 '제미나이 조사원'으로, EDITOR.md 재료 줄 한 줄 | 12/15쯤 그림자 이틀(둘 다 돌려 Paper 읽기 일꾼이 비교) → 12/18 전환 — **12/13 끔(레딧 조사 없앰 D-hq-2026-12-13-4, 전환 필요 없음)** |
| 2 | `nd-reddit` (기본 gpt, `tools/reddit_research.py`) | 레딧 요약(센티먼트 재료) | 트리거 `.github/triggers/reddit` | Paper 센티먼트, ready.py '레딧' | **제미나이로 되돌림** — `nd-reddit-gemini`(12/1 끔)를 다시 켜거나 트리거 기본을 gemini로. ready.py 표기 '레딧(Gemini)' | 12/18 — **12/13 레딧 없앰(X 그록 대체) — 되돌리지 않음** |
| 3 | `xcheck` (`core/xcheck/`) | 발행 숫자 GPT·Gemini 교차 확인 | `core/xcheck/req` 푸시 | 지휘 본부 확인 예약 | **제미나이 단독 + 클로드 확인**(주문 지시대로) — GPT 단계 빼고 `gpt_state`를 '없음(12/21 종료)'으로 | 12/20 |
| 4 | `agent-tasks` (`core/agents/tasks/run.py`) | GPT·제미나이 일반 일감 통로 | `core/agents/tasks/req` 푸시 | 채팅·전략실 | **제미나이만** — `to: gpt`·`both`는 gemini로 돌리고 README에 한 줄. 클로드 몫은 예약·실행기가 직접 | 12/20 |
| 5 | `earnings-collect` 빈 칸(`_missing.json`) | 어닝콜 원문 빈 칸을 GPT·제미나이가 inbox로 | 사람·외부 AI가 넣음 | O-hq-어닝콜수집 | **제미나이만**(GPT 몫 → 제미나이·보조길 O-hq-어닝콜보조길) — 코드는 바꿀 것 없음, 안내 글만 | 12/20 |
| 6 | `nd-cover` (`tools/cover_gpt.py`) | 표지 그림 GPT 예비 길 | 트리거 `cover` | Paper 표지 늦을 때 | **끔** — 금융 표지는 「표지 그림실」(힉스필드) 전담(12/5 선생님 결정) | 12/20 |
| 7 | `nd-chart-art` (`tools/chart_art_gpt.py`) | 차트 장식 그림 GPT | 트리거 `chart-art` | Paper(쓰임 확인 필요) | **끔** — 그림이 필요하면 표지 그림실 요청 파일. 차트·숫자 그림은 원래대로 코드 | 12/20 |
| 8 | `nd-seokscope-gpt` (`tools/seokscope_gpt.py`) | 바이오스(seokscope) GPT | 트리거 `seokscope-gpt` | **없음 — 바이오스 11/29 폐간** | **끔**(지금 꺼도 됨) | 바로 |
| 9 | `nd-codex-test`·`nd-codex-login` (`tools/codex_auth.py`) | Codex 로그인·시험 | 트리거 | 운영 | **끔** | 12/21 |
| 10 | `rehearsal-1202` | 12/2 마른 실행(Codex 로그인 포함) | once 지남 | — | **끔**(이미 할 일 없음) | 바로 |
| 11 | `agents-sync` | `~/.codex/AGENTS.md`·`~/.gemini/GEMINI.md` 동기화 | 매일 05:50 | 외부 AI | **Codex 쪽만 뺌**(제미나이는 그대로) | 12/21 |
| 12 | `core/agents/AGENTS.md`(GPT 지침)·`core/WIKI.md` GPT 줄·선생님 편 '웹상 대리인'(gpt 편지) | GPT 편지 길 | — | 전략실 | AGENTS.md 맨 위에 '12/21 종료 — 기록으로만', 위키 GPT 줄 고침, 우편함 `gpt` 폴더는 지우지 않음 | 12/21 |

## 2. 원칙
- 제미나이로 옮기는 것은 **같은 출력 형식**(파일 이름만 `_gemini`)으로 — 읽는 쪽(Paper·ready.py·Bridge) 고침을 한 줄로 끝낸다.
- 품질이 걱정되는 것(1 조사원)은 그림자 이틀 비교 뒤 바꾼다. 나머지는 바로.
- 지우지 않는다 — `enabled:false`와 note에 '12/21 GPT 종료(O-hq-GPT종료준비)'. 코드 파일도 남긴다(다시 구독하면 켜기만).
- 제미나이 한도가 모자라면 계정 B 클로드 예약으로 흡수(계정 B 실행기 통로 `core/b/CHANNEL.md`).
