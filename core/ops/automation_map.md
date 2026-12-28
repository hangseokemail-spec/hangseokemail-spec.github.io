# 자동화 지도 — 클로드가 하는 일 중 서버로 옮길 것 (O-hq-군살빼기 ④, 2026-12-03 첫 판)

선생님 13:35: "기계적인 일은 특히 서버 스크립트 코드 베이스로 바꾸자." 원칙: **돌아가는 결과물(Paper 발행·풍향계·Picker·Bridge·출근 브리핑·알림)은 하나도 멈추거나 늦어지면 안 된다** — 서버 판을 먼저 그림자로 돌려 같은 결과를 확인한 뒤에 클로드 쪽을 끈다. 예약 끄기는 채팅 몫(실행기는 예약을 못 끔) — 맨 아래 '끄기 목록'에 모아 한 번에.

- 근거: `core/orders/handover.json`, `core/WIKI.md` 5절, list_triggers 첫 쪽(12/3 13:40), 회신함 12/1~12/3. 칸 '판단': 기계적 = 정해진 규칙만 / 섞임 = 규칙 + 짧은 글·요약 / 판단 = 글쓰기·위원회·결정.
- 상태: ✅ 옮김 · 🟡 그림자 중 · ⬜ 할 일 · — 그대로(판단이라 클로드).

## 1. 계정 A 클로드 예약

| 이름 | 하는 일 | 판단 | 지금 어디 | 옮길 곳 | 상태 |
|---|---|---|---|---|---|
| 주문서 실행기 정기(09~23시 2시간마다) | pending·우편함 확인 → 대부분 "새 주문·편지 없음" | 기계적(확인) + 판단(주문 처리) | 클로드 예약 trig_01P11CDU8MKN8HUG4bZ9azLb | 확인은 서버 `orders_index.py`(이미 pending 계산) — 정기 횟수를 13:17·21:17 둘로 줄이고(README 원래 설계), 급한 것은 지휘 본부가 바로 실행 | ⬜ 채팅 몫(지시문 시각) |
| 신호 수신기 | 즉시 편지 한 장 처리 | 판단 | 서버가 깨움 trig_01BMFPhUT8AhYNuoinpm4L2Q | — (깨우기는 이미 서버 signal-watch) · 서버 실패 편지는 retry 뒤 한 장만 | ✅ 깨우기 / — 처리 |
| 공공데이터 키 다시 확인(한 번, 12/3 18:45, 선생님 컴퓨터) | 키 상태 보고 한 줄 | 기계적 | 클로드 예약 trig_01VkDz37Ykx7S6m2WbpghGwf | 서버 `dg-key-retry`(매일 14:05 + 60분×8, 끝까지 안 되면 hq 편지) | ✅ 서버 판 생김 → 예약 끄기 |
| RISE ETF 보유 받기(월~토 08:10·19:10, 선생님 컴퓨터) | kbam API JSON 받아 seoks-ledger `snap/etf/home/RISE-<날짜>.json`·푸시 | 기계적 | 클로드 예약 trig_01M2F7JjDThKQVxtnMsXrkd3(12/11 19:24 석스님 "두 저장소를 모두 붙여서 RISE 예약을 새로" — 두 저장소 붙이고 컴퓨터 DESKTOP-KNU9EAT에 묶음(12/9 판 trig_01WWHQKbVx1KokjMuurieVNs는 컴퓨터 묶임이 비어 12/11까지 원장 파일 0장), 회차 기록 원장 `snap/etf/home/_runs.jsonl`·19:10 두 번 연속 실패면 hq 편지, 내장 브라우저 → 안 되면 Chrome) · 이전: trig_01WWHQKbVx1KokjMuurieVNs(12/9 17:36 두 저장소 붙여 새로 — 12/8 판 trig_01EdRQQmHSStUkWG3dmWocjC는 원장이 안 붙어 파일 0장, 12/9 17:37 석스님 "이전 거 꺼"로 끔) | 서버는 kbam이 시간 초과라 못 받음(O-etf-5). 대안: 선생님 컴퓨터의 작은 예약 스크립트(작업 스케줄러 + python) — 클로드 없이. 컴퓨터에 스크립트를 깔려면 선생님 한 번. 12/8 13:36 석스님 "라이즈 예약 새로 만들고 옛 예약 꺼" — 새 예약은 seoks-ledger(push)·허브를 붙여 만들어 원장 길로, 빈 날 빼기 포함 | ⬜ 판단 필요(아래 3절) |
| Picker 섹터 흐름 '왜 움직였나'(화~토 07:13) | 섹터·산업·신고가 원인 한 줄(웹 검색) | 섞임 | 클로드 예약 trig_01ULBh3M3e41M6CxVc8BdMDs | 서버 GPT(codex 줄)·제미나이 줄 + 공개 사건 묶음 — 1주 그림자 비교 뒤 | ⬜ |
| Paper 저녁 점검(매일 18:40) | 주문 확인·편지·리포트 큐 → report_deep 작성·threads.json 사본·정시 확인 | 섞임 | 클로드 예약 trig_01Bj6SmRkGk8VFgEdm59hH8T | 기계 몫(threads.json 사본·정시 확인·편지 유무)은 서버 작업으로, 리포트 글만 클로드 — 할 일 없으면 클로드를 안 깨우게 | ⬜ |
| 토큰 사용 조사(일 06:53, 12/31까지) | 기록 파일 집계 표 | 기계적 | 클로드 예약 trig_012qMBJe8ytMbbjhu2kf19Qh(12/20 새로, 옛 trig_01DLG6kQfD6Fubz24s6dkt2e 끔) | 서버 스크립트(`runlog.py week` 확장) → 표만 텔레그램 | ⬜ |
| seoks.app 배포(handover) | 배포 | 기계적 | 서버 deploy-site | — | ✅(서버) — 클로드 배포 예약 5개(trig_013VWEGa…·01KmccWX…·01HdZAMZ…·01Sa9TBY…·01JK4b76…) 12/5 선생님 결정으로 끔 |
| 사요 판정(trig_01K6VWsSFCgRnT1Ypa4c2nUk) | AI 판정 | — | 클로드 예약 | O-picker-사요폐지로 기능 없앰 | ⬜ 켜져 있으면 끄기(확인 필요) |
| xcheck 12/1(trig_013tduXKbdUW4sbLDwavVnA8) | 일회 교차 확인 | — | 클로드 예약 | 서버 xcheck가 맡음 | ⬜ 켜져 있으면 끄기(확인 필요) |
| Paper 일간지·비상판·주간지·가중치 | 신문·주간지 제작 | 판단 | 클로드 예약 | — (수집·마감 숫자는 이미 서버) | — |
| 풍향계 코멘트·가중치 | 해석·가중치 위원회 | 판단 | 클로드 예약 | — | — |
| 풍향계 Flow 숫자 최신화(12/8 O-hq-Flow신선도) | 공동 풀 먼저 읽고 점수 다시 계산 | 기계적 | 서버 `seoks-flow-sync`(feed-macro·macro-more·macro-us 뒤 + 18:40·22:40·06:15, 화~토 04:20~08:45 건너뜀) | seoks `scripts/flowpool.py`·`data/pool_map.json` · 신선도 표 `data/runs/flow_fresh.json` | ✅(서버) |
| 손 입력 심리 지표 자동 반영(12/8 O-hq-수치자동) | 제미나이 시트 「수치 조사_gemini」 xlsx·Cboe 일별 풋콜 → 풀 | 기계적 | 서버 `gemini-sheet-sync`(매일 06:12·06:40·10:20·18:20·22:20, seoks에는 안 씀) | 허브 `core/data/sheet_sync.py` → `core/series/us_sentiment.json` · seoks `scripts/flowpool.merge_sentiment`(manual.json보다 새 날짜만) · 10년물 마지막 날 `flowpool.tnx_last` | ✅(서버) — 첫 실행 확인 남음 |
| TOP100 실적·13F 분기 | 실적 해설·분기 갱신 | 판단 | 클로드 예약 | 감지는 서버 earn_watch(✅) | — |
| TOP100 숫자 칸·레이더 잇기 | 실적 칸(eps·성장률·마진·목표가·추천)·추천 추세·내부자·공매도·레이더 요점 | 코드 | 서버 top100-fund(✅ 12/8, 토큰 0) | Finviz 스냅샷·공동 풀·레이더 공개판 | 51~100 글 3줄은 top100-light-update(API Batches, --dry — MU 시험 뒤 전략실이 켬) |
| X·한경 수집(선생님 컴퓨터) | 로그인된 브라우저로 수집 | 기계적 | 클로드 예약 trig_0172JgRmASqkompJht4PDJWV | 로그인 세션이 필요해 서버 불가 — 그대로 | — |
| Picker 주간·월간, 융합 브리핑, 교원 법령 총목록 | 검토·브리핑·법령 | 판단 | 클로드 예약 | — | — |
| 출근 브리핑·시장 심리 알림(12/2 계획) | 아침 요약·문턱 알림 | 섞임 / 기계적(문턱) | 클로드 예약 | 문턱 알림은 서버 스크립트(`core/notify/`)로, 요약만 클로드 | ⬜ |

## 2. 실행기·수신기가 되풀이하던 기계적인 일

| 일 | 지금까지 | 바꾼 것 | 상태 |
|---|---|---|---|
| 키·원천 재시험(공공데이터 12/3 회신 4장, EIA 503) | 클로드가 once 작업을 새로 넣고 회신 | runner `retry` 칸 + `dg-key-retry` · `macro-eia` retry 3번 | ✅ 12/3 |
| 서버 작업 연달아 실패 회신 | 2번 실패마다 회신 파일 | retry 있는 작업은 재시도 끝에 hq 편지 한 장만 | ✅ 12/3 |
| 정상 완료 회신 파일 | 하루 25~39장 | `replylog.py` 한 줄, 파일은 막힘·판단·선생님 할 일·채팅 몫만 | ✅ 12/3 |
| 시작할 때 위키 전체 읽기 | WIKI + 선생님 편 + hq.md + 회신 | `core/NOW.md`(서버 `now` 매시) 먼저 | ✅ 12/3 |
| 같은 일 겹침(실행기·수신기·저녁 점검) | 주문 '진행' 표시만 | `claim.py` 선점 | ✅ 12/3 |
| 선생님 결정 되돌림(12/2 Active ETF n/N) | 사람이 발견 | `decision_guard.py` + `pins.jsonl` | ✅ 12/3 |
| 주문 색인·done_hash | 서버 `core-orders` + 실행기 손 | 그대로(서버) | ✅ |
| kick 파일 건드리기(RISE 뒤 etf-us-changes·board) | 클로드 예약이 직접 | 서버 `after` 사슬로(우편함 열기 → us-changes → board) | ⬜ |
| 자료실 정리 | 새것 찾기만 Claude(「자료실 줍기」) | 시트 쓰기와 내려받기는 서버 `asset-shelf`(2026-12-28) | ✅ |

## 3. 끄기 목록 (채팅 몫 — 지휘 본부 채팅이 한 번에)
1. `trig_01VkDz37Ykx7S6m2WbpghGwf` 공공데이터 키 다시 확인(오늘 18:45 한 번) — 서버 `dg-key-retry`가 대신(끝까지 안 되면 hq 편지).
2. 확인 뒤 끄기: 사요 판정 `trig_01K6VWsSFCgRnT1Ypa4c2nUk`(기능 폐지), xcheck 12/1 `trig_013tduXKbdUW4sbLDwavVnA8`(일회), 클로드 배포 예약(남아 있으면 — 서버 deploy-site가 맡음).
3. 주문서 실행기 정기 시각: 09~23시 2시간마다 → 13:17·21:17 둘(바로 실행은 그대로). 하루 클로드 실행 8번 → 2번.
5. **RISE 예약 지시문 고치기(오늘 19:00 전)**: 봉인·etf-tracker inbox 대신 seoks-ledger `snap/etf/home/RISE-<날짜>.json`(etf-tracker CLAUDE.md O-etf-5) — seoks-ledger가 안 붙어 있으면 다시 만들기.
4. 출근 브리핑 지시문에 한 줄: "시작할 때 허브 core/NOW.md부터, 같은 날 두 번 돌지 않게 `claim.py take brief-morning-<날짜>`" (12/3 06:35 회신의 odds 한 줄과 함께).
