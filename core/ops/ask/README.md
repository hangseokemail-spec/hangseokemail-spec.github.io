# 질문하기·Claude API 사용량 (core/ops/ask)

서버 작업 ask-usage가 매일 23:50 고친다(`core/tools/ask_usage.py`). 주문 O-hq-질문사용량(12/1). ~ = 추정.

## 이번 달 표 (2027-01, 2027-01-03T00:59+09:00 기준)
| 앱 | 기능 | 횟수 | 입력 토큰 | 출력 토큰 | 달러 |
|---|---|---|---|---|---|
| api-exec | 20261231-1937-A한도-nova-plan | 1 | 0 | 0 | $17.86 |
| share | news | 53 | 543,176 | 149,341 | $2.16 |
| api-exec | 20261231-2117-A한도-order-exec | 1 | 0 | 0 | $0.97 |
| firm | about-story | 5 | 131,919 | 69,192 | $0.96 |
| api-exec | 20270101-1217-A한도-order-exec | 1 | 0 | 0 | $0.83 |
| api-exec | 편지 1장 | 4 | 0 | 0 | $0.51 |
| firm | strength-verify | 8 | 86,376 | 4,689 | $0.44 |
| api-exec | 편지 12장 | 1 | 0 | 0 | $0.35 |
| api-exec | 편지 6장 | 1 | 0 | 0 | $0.26 |
| api-exec | 편지 2장 | 1 | 0 | 0 | $0.25 |
| api-exec | 20270101-1137-A한도-command-pickup | 1 | 0 | 0 | $0.21 |
| api-exec | 20261231-2141-A한도-gmail-daily | 1 | 0 | 0 | $0.19 |
| api-exec | 20261231-1937-A한도-command-pickup | 1 | 0 | 0 | $0.18 |
| hq | doc-watch | 1 | 30,752 | 3,889 | $0.10 |
| radar | api-card | 9 | 139,282 | 22,151 | $0.04 |
| **합계** | | 89 | | | **$25.31** |

## 키별 (2027-01, 공용 통로 claude_api.py — A 180 → B 180 → 급한 몫 예비, 합계 400)
| 키 | 이번 달 | 몫 |
|---|---|---|
| A | $60.66 | $180 |
| B | $27.37 | $180 |
| **합계** | **$88.04** | $400 |

## 칸별 (2027-01, 예산판 core/agents/api_budget.json — 통로 장부 기준)
| 칸 | 하는 일 | 등급 | 이번 달 | 상한 | % |
|---|---|---|---|---|---|
| report_card | 리포트·어닝콜 1차 카드(숫자·주장 뽑기) | work·batch | $0.00 | $130 | 0% |
| digest_tag | 소화 카드 꼬리표·무게(hits·w) | fast·batch | $0.00 | $30 | 0% |
| earnings | 실적 레이더 '남긴 것' 3줄·가이던스 방향 분류 | judge | $0.50 | $55 | 1% |
| lines_frames | 근거 잇기 장부·판단 채점 문장 | work·batch | $0.00 | $20 | 0% |
| weekly_draft | 일요일 결정판 초안·석코노미 보조 초안(최종은 세션) | judge | $0.00 | $55 | 0% |
| ask | 앱 질문하기(Picker·Stock·자산관리사·단골·결 등 사람 질문) — 12/17 공용 키 규칙: 서버 길 /api/wealth/claude(잠금)·/api/ai/claude(누구나 — stock 200·chart 100·dangol 100·bioinfo 100회/일, 기기당 30회/일(bioinfo는 학교가 한 주소라 100), work 등급, qa_api.py OPEN_APPS) | judge | $56.38 | $30 | 188% |
| misc | 새로 옮기는 반복 일 시험(그림자 3일 포함) | work·batch | $2.83 | $40 | 7% |
| agent_exec | API 실행기 — 계정 B가 한도에 닿았을 때만 B 일감 이어받기(core/tools/api_exec.py, Claude Code 헤드리스) | judge | $27.37 | $120 | 23% |
| gyeol-ai | 결·모둠결 AI 풀이(서버 결 AI 중계 gyeol-ai, 127.0.0.1:8820) — 12/18 석스님 '전략실이 가지고 있는 키로 바꿔'로 공용 키 A→B 순서, 1인 하루 10번·전체 하루 400번 상한(앱 ⚙️) | work | $0.00 | $30 | 0% |
| firm_about | TOP100 회사 설명, 공급사와 고객사(회사마다 한 번) | judge·batch | $0.96 | $40 | 2% |
| fin_daily | 텔레그램, 블로그, 리포트 날마다 읽기(이름표와 새 주장) | judge·batch | $0.00 | $40 | 0% |

## 읽는 법
- 브라우저 앱: Picker 물어보기·Stock AI·단골 책방·가판대 요약(서버 /usage) · 서버 판정: chart/db/api/runs · Nova: 질문 서버 journal 추정.
- 경보: 하루 $5·한 앱 한 달 $30(Picker는 하루 $20·한 달 $90) 넘으면 전략실 편지(즉시).
- **공용 통로(12/8 O-hq-API이관)**: 서버의 Claude API 호출은 `core/tools/claude_api.py`로만 — 등급(roles.json)·키 나눔(A 180 → B 180 → 급한 몫 예비 40, 합계 400)·Batches 반값·프롬프트 캐싱·장부 `ledger/<월>.jsonl`(호출마다 앱·일·모델·키 이름·토큰·달러, 내용 없음)·통로 경보(하루 $15·달 $350, 몫 다 쓰면 멈춤 편지). '키별' 표는 장부 + Picker runs(A 먼저) + 통로 전 레이더 runs. `python3 core/tools/claude_api.py status`로 지금 몫을 본다.
