# 아침 리허설(마른 실행) — 2026-12-02 아침 대비 · 2026-12-01 22:31 KST 서버

O-hq-12월2일준비. 클로드 판정 없이 코드만 — 키 값은 없음(있다/없다·응답 코드·날짜만). 빨간 줄은 23시대 주문서 실행기가 고치거나 대체 길을 켬(편지 core/signal/hq/inbox/20261201-2235-리허설-확인.md).

## 한 줄 결론
- 빨강 12 · 주의 4 · 정상 54

## 빨간 줄(고칠 것)
- Gemini · GEMINI_API_KEY 짧은 답(gemini-omni-flash-preview): 응답 400 → 대안: 한도면 다른 키·다음 모델
- 원천 · 야후 S&P 500: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 VIX: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 10년물(^TNX): 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 코스피: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 코스닥: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 원/달러: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 WTI: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 금: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · 야후 비트코인: 응답 429 → 대안: 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기
- 원천 · FRED 10년물 CSV: 응답 TimeoutError · 마지막  → 대안: ^TNX 값 + 실제 관측일 표기(주문 ③)
- 준비표 · 읽기 실패 줄: bad     공동 시세 풀 장중 — unknown · 있어야 할 날 None · 실제 None 읽기 실패: ValueError (받음 None, 기한 06:55) → 대안: 그 항목의 읽는 주소를 고침(아침엔 missing이 정상 — 읽기 실패만 빨강)

## 전체
| 묶음 | 항목 | 상태 | 내용 | 대안 |
|---|---|---|---|---|
| 작업표 | etf-us-changes | 정상 | 03:30 |  |
| 작업표 | signal-watch | 정상 | 03:30~08:40 32번 |  |
| 작업표 | mailbox-bridge | 정상 | 03:30~08:45 64번 |  |
| 작업표 | drive-inbox | 정상 | 03:30~08:44 158번 |  |
| 작업표 | toss-us-live | 정상 | 03:30~05:30 5번 |  |
| 작업표 | prices-live | 정상 | 03:31~06:56 42번 |  |
| 작업표 | chart-live | 정상 | 03:32~06:02 6번 |  |
| 작업표 | top100-quotes | 정상 | 03:32~06:02 6번 |  |
| 작업표 | report-sync | 정상 | 03:37~08:37 11번 |  |
| 작업표 | nd-telegram | 정상 | 03:40 |  |
| 작업표 | chart-intraday | 정상 | 03:47~05:47 5번 |  |
| 작업표 | etf-board | 정상 | 03:50 |  |
| 작업표 | tg-getfeed | 정상 | 04:17, 06:17, 08:17 |  |
| 작업표 | nd-youtube | 주의 | 04:31 · 꺼짐 · 비밀값은 이 리허설에서 못 봄 |  |
| 작업표 | nd-collect | 정상 | 04:40 |  |
| 작업표 | nd-research-gpt | 정상 | 04:40 |  |
| 작업표 | fresh-ready | 정상 | 04:50, 06:12, 06:25, 06:50 |  |
| 작업표 | toss-master | 정상 | 05:20 |  |
| 작업표 | nd-reddit-gemini | 주의 | 05:30 · 꺼짐 |  |
| 작업표 | agents-sync | 정상 | 05:50 |  |
| 작업표 | keys-work-auto | 정상 | 06:05~07:40 6번 |  |
| 작업표 | seoks-macro-db | 정상 | 06:06 |  |
| 작업표 | toss-us-close | 정상 | 06:07, 06:20, 07:05 |  |
| 작업표 | prices-daily | 정상 | 06:12, 06:26, 07:40 |  |
| 작업표 | nd-close-late | 정상 | 06:21 |  |
| 작업표 | kis-us-close | 정상 | 06:25, 07:10 |  |
| 작업표 | kis-us-news | 정상 | 06:28 |  |
| 작업표 | chart-daily | 정상 | 06:35, 07:45 |  |
| 작업표 | stock-data | 정상 | 06:40 |  |
| 작업표 | core-fresh | 정상 | 06:45, 07:40 |  |
| 작업표 | deploy-site | 정상 | 06:47, 07:02, 08:32 |  |
| 작업표 | top100-daily | 정상 | 06:52 |  |
| 작업표 | morning-audit | 정상 | 07:15, 08:40 |  |
| 작업표 | kis-kr-funds | 정상 | 07:15 |  |
| 작업표 | freeze | 정상 | 07:20 |  |
| 작업표 | stock-toss-check | 정상 | 07:20 |  |
| 작업표 | morning-brief-1202 | 정상 | 07:20 |  |
| 작업표 | bridge-model | 정상 | 07:25 |  |
| 작업표 | core-decisions | 정상 | 07:35 |  |
| 작업표 | key-health | 정상 | 07:50 |  |
| 키 상태 | keyhealth.json | 정상 | 검사 2026-12-01T19:05 · 문제 아닌 키 12개 |  |
| GitHub | 비공개 news-data 읽기 | 정상 | 응답 200 | 실행기 저장소 받기(git)는 되면 그쪽으로 — 준비표는 공개 주소 먼저 |
| Codex | 인증 불러오기 | 정상 | ok | nd-codex-login 깨우기로 다시 로그인(선생님 기기 확인 한 번) |
| Codex | 판 | 정상 | codex-cli 0.172.0 |  |
| Codex | 로그인 상태 | 정상 | rc=0 · 로그인됨 | nd-codex-login 깨우기(선생님 기기 코드 확인) |
| Codex | 읽기 전용 + 마지막 답 | 정상 | rc=0 · 답 'OK' · 6초 | GPT 쪽(조사원·레딧·xcheck)이 빠져도 발행은 그대로 — xcheck는 Gemini 먼저 |
| Gemini | GEMINI_API_KEY 모델 목록 | 정상 | 응답 200 · 모델 49개 | 다른 Gemini 키로(GEMINI_API_KEY ↔ GEMINI_RESEARCH_KEY) |
| Gemini | GEMINI_API_KEY 짧은 답(gemini-omni-flash-preview) | 빨강 | 응답 400 | 한도면 다른 키·다음 모델 |
| Gemini | GEMINI_RESEARCH_KEY | 주의 | 이 리허설에 없음 |  |
| 텔레그램 | seoks-notify | 정상 | /usr/local/bin/seoks-notify | 07:20 아침 요약은 hq 즉시 편지 예비 길(앱 알림, 08:45 뒤) |
| 텔레그램 | 봇 토큰 파일 읽기(실행기 사용자) | 정상 | 읽힘 | 서버 한 번: setfacl -m u:seoks:x(폴더 넷)·u:seoks:r(.env) — core/notify/README.md. 그 전엔 hq 즉시 편지 예비 길 |
| 원천 | 야후 S&P 500 | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 VIX | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 10년물(^TNX) | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 코스피 | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 코스닥 | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 원/달러 | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 WTI | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 금 | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | 야후 비트코인 | 빨강 | 응답 429 | 공동 시세 풀·풍향계 board·토스(core/toss/read.py)로 대체, 없으면 「○일 기준」 표기 |
| 원천 | FRED 10년물 CSV | 빨강 | 응답 TimeoutError · 마지막  | ^TNX 값 + 실제 관측일 표기(주문 ③) |
| 원천 | FRED API(키) | 정상 | 응답 200 | CSV 길로 |
| 원천 | CNN 공포·탐욕 | 정상 | 응답 200 · 값 31 · 2026-12-01T13:16 | 06:25까지 그날 값이 없으면 전날 값(날짜 표기)으로 굳힘(주문 ④) |
| 원천 | 네이버 코스피 | 정상 | 응답 200 · 5,284.58 · 2026-12-01 | 한투·토스(core/toss/read.py) |
| 원천 | Finviz | 정상 | 응답 200 | Finviz 막히면 Paper는 야후·공동 시세 풀로 |
| 원천 | seoks.app | 정상 | 응답 200 |  |
| 원천 | seoks.app/news | 정상 | 응답 200 |  |
| 원천 | 레딧 공개 JSON | 주의 | 응답 403 |  |
| 준비표 | ready.py --date 2026-12-02 --dry | 정상 | rc=0 | 04:50 첫 회차 전 고침 — 안 되면 Paper·Bridge는 판 머리 날짜로 직접 확인 |
| 준비표 | 읽기 실패 줄 | 빨강 | bad     공동 시세 풀 장중 — unknown · 있어야 할 날 None · 실제 None 읽기 실패: ValueError (받음 None, 기한 06:55) | 그 항목의 읽는 주소를 고침(아침엔 missing이 정상 — 읽기 실패만 빨강) |

## ready.py --date 2026-12-02 --dry 출력(전날 밤이라 missing은 정상)
```
wait    텔레그램(Paper 재료) —  (받음 None, 기한 04:20)
wait    Finviz·시장·실적 수집 —  (받음 None, 기한 04:45)
wait    GPT 조사원 —  (받음 None, 기한 04:55)
bad     레딧(GPT — Gemini는 12/1 끔) — 글 0개 (받음 None, 기한 05:45)
wait    미국 마감 숫자(nd-close) — S&P 기준일 없음 · 미국 마감 06:00 (받음 None, 기한 06:12)
ok      X·한경 저녁 수집(선생님 컴퓨터) — 2026-12-01 저녁 (받음 None, 기한 04:30)
wait    증시 풍향계 숫자판 — date 2026-11-30 (받음 None, 기한 06:30)
wait    CNN 공포·탐욕(06:25 굳힘 — 없으면 전날 값·날짜 표기) — fg 2026-11-30 · 그날 값 없음 → 전날 값(날짜 표기)으로 굳힘(규칙대로, 수정판 없음) (받음 None, 기한 06:25)
wait    Picker TOP10 종가 판정 — asof 2026-11-30 (받음 21:06, 기한 06:45)
bad     공동 시세 풀 장중 — unknown · 있어야 할 날 None · 실제 None 읽기 실패: ValueError (받음 None, 기한 06:55)
wait    공동 시세 풀 일봉 — asof 2026-11-30(기대 2026-12-01) · 묵음 0 · 실패 0 (받음 09:51, 기한 06:30)
bad     Stock 백테스트 가격 날짜 — us_expect 20261130(기대 2026-12-01) (받음 None, 기한 06:55)
ok      TOP100 가격 날짜 — 검사 줄 없음(옛 수집) · asOf 2026-11-30T21:52:52Z (받음 None, 기한 07:05)
wait    Bridge 모델 엔진 가격 날짜 — 엔진 asof 2026-11-30(기대 2026-12-01) (받음 None, 기한 07:35)
요약: bad 3 · ok 2 · wait 9
```
