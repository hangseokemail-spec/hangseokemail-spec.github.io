# 금융 ETF·메모리 아침 확인 — 계정 A(금융 프로젝트 지시문 6) 12/22 08:15 KST
- 결과: **오늘 08:20 브리프 판엔 RISE·HANARO 빈칸 그대로(53개 중 49 그날, 4 하루 늦음)**. 원인 둘을 찾아 고침. 계정 B fin-etf는 겹쳐 하지 않아도 됨.
1. 얼리기(freeze 08:03, seoks-ledger 9335e55)가 원장 자체 폴더 snap/etf/home(RISE 집 파일 13장)·universe/seen.json·board_hist를 지움 — freeze/targets.json etf keep이 us_changes·us_hold뿐이었음. → 되살리고 keep에 home·board_hist·universe·probe 더함(seoks-ledger 9b56bd1).
2. 실행기 줄이 밤·새벽 1시간 넘게 밀려 etf-us-changes 20:10·21:40·03:30 칸과 gemchat-daily-late 06:20 칸(한도 40분)이 기록 없이 사라짐 → 제미나이 ETF빈칸 일감도 안 나감. → 오늘 일감 손으로 냄, us_changes 깨움(--date 2026-12-21 --edition 2026-12-22), 사슬을 시각 대신 이어 달리기로: gemchat out 감시 → etf-gem-fill → etf-us-changes(after :changed) → etf-board(after :changed). 허브 3f062dc83·de3e2da22.
- RISE 12/21 집 파일(21:49 중계)은 days 칸 붙어 있음 → 깨운 수집에서 '집 컴퓨터 그날'로 들어가야 함. HANARO는 제미나이 결과 뒤.
- 메모리: mem_cn 12/21, mem_lead 12/21 20:36 갱신 — 정상.

## 10:00 덧붙임
- 08:32 us_changes 회차(깨운 kick 08:15는 얼리기와 겹쳐 실패, 다음 회차가 성공)로 **2026-12-22 판 53/53 그날**(late 0): RISE 2개 '집 컴퓨터 그날 20·30행', HANARO 2개 홈페이지 '그날 32·51행'. 비교 못 함 4개는 원천이 바뀐 첫날이라 정상(내일부터 비교).
- etf-board 09:27 반영(asof 12-21). 브리프 08:20 잠금엔 못 들어감 — 내일부터는 이어 달리기로 08:00 전 목표.
- 얼리기 08:28(07:20 칸) 뒤에도 snap/etf/home 13장 남음 — keep 고침 확인.
- 제미나이 20261222-ETF빈칸 결과는 아직 없음(HANARO가 홈페이지로 와서 오늘은 필요 없음).

## 10:10 아침 순서 바꿈
- etf-us-changes 07:00 칸 더함(07:45는 예비), 아침 순서 목록에 etf-gem-fill·etf-us-changes·etf-board를 macro-cmdty 바로 뒤로. 브리프 다섯·stock-data 자리는 그대로(신선도 스레드 몫과 안 겹침).
