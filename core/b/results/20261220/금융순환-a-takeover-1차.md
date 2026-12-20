# 금융 순환 1차 — a-takeover 「석스 금융 앱 정보 연계 점검」 (12/20 10:15~10:45 KST)
- 일감: core/signal/a-takeover/inbox/20261220-1000·0725·0840 · 공개 — 종목·비중·계좌·키 없음
- 근거: `cycle_check.py` 10:15(빈 곳 35) · `slot_audit.py --days 2`(기록 12-20 00:34까지 33작업 놓침) · `depth_check.py` 10:19(빈 곳 6) · `core/radar/flow_check.py` 10:23(끊김 4) · 허브 사본 core/ops/logtail.txt 10:13 · runner_log.jsonl 12/17~19

## 1. 정시 칸이 사라지던 공통 원인 — 고침(코드)
- 전: tick 정렬 둘째 키가 감시·뒤잇기·줄세움 0 / 정시 칸 1 → 큰 자리가 77% 차 있던 12/19(배포 13.6시간 — CPU 크레딧 바닥)엔 정시 칸이 late_ok_min(대개 60~90분)을 넘겨 기록 없이 사라짐. 2일 37곳.
- 후: `runner.py cron_aged` + jobs.json `server.cron_age_boost`(frac 0.5, 10~240분) — 절반 넘게 밀린 칸은 차례 0으로 올라 우선(priority)으로 겨룸. 처음 −1(맨 앞)로 넣었다가 밀린 칸 무더기가 깨우기를 막을 수 있어 10:35에 0으로 낮춤. 끄기 `off: true`. 시험 `core/runner/test_cron_age.py` 9 통과.
- 신선도 대행의 beta·turn·ports-track late_ok_min·starve_min(39b8e708d)은 그대로 — 그 위에 얹음. beta.json 10:14·10:26 갱신 확인(장부).

## 2. 실행 상태 사본 10시간 묵음(0840 1번) — 원인 찾고 고침
- 원인: runner-log가 우선 0이라 신호 줄 모든 작업 뒤 — 09:25 깨우기 pending, 00:37~09:37 매시 칸 0회(logtail 10:13 state).
- 후: priority 9 · starve_min 120(2시간 넘게 안 돌면 맨 앞). 10:45 아직 안 돎 — 서버 몫으로 넘김(아래 5).

## 3. 첫 주간 포트 협의체 W51(0725 2번) — 늦게 엶
- 전: 장부 council/2026-W51에 queue.jsonl만(07:52 깨우기 뒤에도 ask 없음).
- 후: 10:20 `ports_council.py dossier·ask --week 2026-W51` → 안건(포트 4·방아쇠 4)·세 자리 요청, 마감 12/20 13:20. 안건 ① 펀더 줄 밑에 레이더 판정·안내·바뀐 것·약속 대비·경고가 붙는 것 확인(12/17·12/9 콜). 결정은 서버 tick이 마감 뒤 decide → apply.

## 4. 실적 레이더 → 모든 금융 앱(석스님 10:18) — 지금 상태
- 넘김 묶음 radar/handoff.json(02:32, 17곳) = 레이더 자료 0곳 다름 · 브리프 실적 요지 7일 콜 다 따라옴 · 포트 협의체·대세 재료는 묶음을 읽음(12/20 B 고침, 위 3에서 확인).
- **끊김**: 공개 묶음에 판정 태그·라벨·반응 해석 208곳, 숫자 없는 '넘김' 149줄 — 02:32 빌드가 P0 고치기 전 코드. 고친 rebuild로 다시 빌드 깨움(10:23) → 서버 몫 5번.
- 숫자 분기 어긋남 1(ADBE period_end_yf 8/31 ↔ 콜 12/9) — rebuild 뒤에도 남으면 radar 몫.
- 석코노미 12/19 묶음은 레이더 갱신 전에 만들어져 MU·ORCL 숫자·문장이 다름(약함) — 다음 묶음(토 pool·pack)부터 맞음. seokonomy-pool이 서버에서 한 번도 안 돈 것은 서버 몫 4번.
- 깊이 점검 남은 MU·COST 줄은 이미 만들어진 지난 판(12/17 재료·W52 안건)을 잰 것.

## 5. 계속 돌게 — 서버 작업 cycle-watch
- `core/tools/cycle_watch.py`(시험 4) · 서버 cycle-watch 0·3·…·21시 48분(runner-log :37 사본 뒤): cycle_check + depth_check + 레이더 고리(radar_flow.json 끊김·36시간 멈춤). 두 번 연속(3시간) 안 고쳐진 빈 곳만 core/b/inbox 일감 한 장(하루 3장, 6시간 지난 옛 놓침은 뺌). 계정 A 순환 관리실 예약(3시간·11:43 깊이)을 대신함.

## 6. 남김 + 대안 — 서버 몫(API 일감 core/b/inbox/20261220-1040-a-takeover-금융순환-서버몫.md, api-exec 깨움)
- 신호 줄 작업(log-tail·runner-log·radar-rebuild)이 10:13 뒤 안 돎 — quick 줄은 돎. 서버 sched·잠금을 봐야 함.
- TOP100 실적 감지·research-hub·wealth-port-evidence 놓침 원인, seokonomy-pool·stance-watch·brief-clean-x·fresh-ready-feed 기록 0의 까닭(새 작업이면 slot_audit 오탐), radar-qa-deep·report-lens 실패.
- 검토: 고친 코드는 아스트라 두 번째 시각 일감 20261220-a-takeover-cycle(기한 11:40) — 받음/버림은 다음 점검에.

## 7. 두 번째 시각 — 아스트라(codex gpt-6.3-astra)·네온(agy gemini-4-neon-xhigh) CLI, 석스님 PC에서 (11:0x)
- 받음: cron_aged 예외 방어(tick 끊김 위험, 둘 다 high) · 처음 생긴 깨우기 파일 무시(둘 다) · cycle_watch 점검 실패를 성공으로 치던 것·자식 제한 15분 > 서버 10분 · 같은 radar_flow 결과를 두 번 세어 거짓 '연속 2회' · dry가 상태를 건드림 · 상태 파일 깨짐 때 조용히 초기화(→ 원자적 쓰기, 못 읽으면 일감 보류) · key·runs 검증·중복 · 미래/잘못된 시각·연말 경계 · 자정 넘어 같은 일감(12시간 쿨다운). 시험 test_cron_age 13 · cycle_watch selftest 8 · test_tick_guard 12까지 같음(끝의 KeyError 'watch'는 전부터 — deploy-site 감시가 deploy-kick으로 옮겨 간 뒤 시험이 못 따라감).
- 버림(까닭): 깨우기(queue)를 맨 앞 −1로 — 실패 재시도·wake_dir도 queue라 무더기가 아침 밖 차례를 덮을 수 있음, 지금은 0 + priority로 둠 · tick 루프 안 jobs.json 다시 읽기 — 실행기 전체 동작이 바뀌어 이 일감 밖, 끄기는 다음 tick에 먹음 · 작은 자리도 깨우기 스캔 — 같은 이유로 실행기 담당 몫(남김).
- 남김: priority 0 작업 251개의 깨우기는 밀린 높은 priority 정시 칸 뒤로 갈 수 있음(아스트라 #2) — 13:00 cycle-watch·slot_audit로 실제로 생기는지 보고 생기면 '깨우기 대기 N분 넘으면 −1'로.
