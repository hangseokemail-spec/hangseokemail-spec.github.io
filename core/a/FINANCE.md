# 금융 프로젝트 일 나누기 — 계정 A 한 곳이 막혀도 멈추지 않게 (2026-12-21)

석스님 12/21 20:19 "내가 가지고 있는 여러 계정들과 일을 협업으로 잘 나눠서 해. 너 혼자 다 하다가 사용량 제한 걸려서 아무것도 못하는 상태가 벌어지면 절대 안되". 기준 스킬 seoks-compute(A는 생각, 나머지는 손발)·seoks-ai-link(GPT·제미나이는 CLI 1순위). 보유 종목·비중·키는 여기 없다.

## 0. 원칙
- **A(이 프로젝트 스레드)**: 판단·종합·석스님 대화·코드 고침의 마지막 손질만. 되풀이 확인은 결과 파일 한 장만 읽는다.
- **서버(토큰 0)**: 수집·잠금·공개·수치 점검·신선도 감시 — 이미 도는 것(brief-precheck·lock·release·late-audit·numcheck-daily·fresh-gate·cycle-watch·etf-*·card-sync). 새 되풀이 확인은 먼저 서버 코드로 만들 수 있는지 본다.
- **B(계정 B)**: ① A가 한도면 A 몫 전부(넘김표 core/a/HANDOFF.json, 금융 fin-* 6몫 포함) ② 실제 화면(seoks.app) 확인 — A 클라우드는 seoks.app 403, B 정기 회차만 열림 ③ 떼어 낼 수 있는 코드·검수·큰 조사. 리셋 목 07:00이라 주초에 많이 쓴다.
- **GPT(아스트라 6.3)·제미나이(네온)**: 검토·반론·자료 교차·아이디어 — 집 PC CLI(core/agents/cli_now.py, Remote Control). 판단·투자 결론은 맡기지 않는다. PC가 꺼져 있으면 기다리지 않고 혼자 간다(second_opinion 규칙).
- **API(서버 Claude API)**: B도 막혔을 때 B 일감 대타(api-exec, 60분 안 잡히면).

## 1. A 한도 감지 → B 이어받기 (12/21 고침)
- 「A 맥박」 예약이 core/a/pulse.json을 쓰고, 서버 signal-watch(a_handoff.py auto)가 250분 끊기면 core/a/LIMIT.json을 켜 A 몫을 B로 넘긴다. 맥박이 돌아오면 저절로 꺼짐.
- 12/21 발견: 맥박이 12/20부터 저장소 권한(403) 때문에 **한 번도 써지지 않아** 자동 넘김이 꺼져 있었다 → 예약 채널(일-이어받기)에 지시문 고침 요청, 일정은 매일 2시간마다로 바꿈.
- 감시 창: 토~월 → **한 주 전체**(월 20:00 리셋 → 다음 월 20:00). 일 09:45~월 20:00 정해진 넘김은 그대로.
- 손으로 켜기(가장 빠름): 석스님이 어느 대화에서든 "A 막혔어" → `python3 core/runner/a_handoff.py set --until <다음 월 20:00> --since <지금>`.

## 2. 스레드별 담당표
| 스레드 | A(판단) | 서버(코드) | B | GPT·제미나이 |
|---|---|---|---|---|
| 실적 흐름 연계 | 빈 곳 원인·고침 판단 | cycle-watch 3시간·depth/flow check | A 한도면 fin-flow 08:50 · 두 번 연속 빈 곳 일감 | 실적 시즌(1월 중순) 정답표 교차 — 제미나이 자료석 |
| 새 로직 한 달 평가 | 1/13·1/22 판정 | brain-* 밤 회차·metrics | A 한도면 fin-brain 06:41 · 채점 계산 일감 | 1/13·1/22 협의체 GPT 반론석·제미나이 자료석 |
| 데이터 신선도 | 밀림 원인 판단 | runner·fresh-propagate·fresh-gate | A 한도면 fin-fresh 11:05 | — (기계 일) |
| 포트 v2 적용 | 주문표 판단·석스님 대화 | 금요일 점검(chair_main) | 금요일 점검 결과 검수 | current.json·주문표 코드 바꿈마다 second_opinion --kind code |
| 브리프 새 화면 | 넘침 고침 판단(미리보기 먼저) | precheck·lock·release·numcheck | **실제 화면 확인 fin-brief 08:35**(12/22 첫 판은 교차 일감 별도) | 화면·글 고침에 polish·디자인 검토 |
| 메모리·ETF 원천 | 빈칸 원인 판단 | rise-relay·etf-gem-fill·us_changes·board | A 한도면 fin-etf 08:10 | 제미나이 ETF 빈칸 채우기(이미 06:20 gemchat) |
| 점선면·AI 뇌 | 버그 고침·1/22 종합 | chart-xsig·memory-replay | 큰 재생·백테스트 일감 | 뇌 코드 고침마다 GPT·제미나이 코드 검토 |
| 금융 탭 카드 8장 | 틀린 상태 글 고침 | card-sync·card-check | **실제 화면 확인 fin-cards 09:10**(A 한도면) | — |

## 3. A가 아끼는 법
- 스레드의 아침 확인은 결과를 `core/b/results/<YYYYMMDD>/금융-<brain|etf|brief|flow|cards|fresh>-A.md` 한 장으로 남긴다 → B가 같은 일을 두 번 하지 않는다.
- 한 번짜리 확인 예약을 날마다 다시 만드는 대신, 되풀이되면 넘김표·서버 작업으로 올린다.
- A 하루 몫·누적선은 core/a/WEEK.md(하루 15%). 넘을 것 같으면 새 일은 처음부터 B·API로.
