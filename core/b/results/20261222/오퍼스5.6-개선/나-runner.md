# 오퍼스 5.6 '나' 실행기 넘김 — 결과(편지 20261222-0945, 1007의 3번)
- 한 곳: a-takeover · PR #97(#62 위에 얹음) · 12/23

| 할 일 | 한 것 | 확인 |
|---|---|---|
| 무거운 작업 미루는 시각 | `heavy_guard.defer_to`를 목록(08:45·21:00)으로. 작업마다 `defer_to`로 따로 정할 수 있음. 목록에서 지금부터 10분 뒤인 첫 시각, 없으면 10분 뒤 | test_defer_state_log |
| 묵은 실패가 새 상태를 덮음 | 지금 도는 줄의 상태만 읽음(`job_states`) | brief-lock 칸이 다시 채워지는지 합친 뒤 봄 |
| 오래 조용한 작업·미룬 작업 알림 | watchdog `check_silent`(정시 칸 셋), `check_deferred`(하루 한 장) | watchdog selftest |
| 실행기 CPU 0초 | 이미 main 4f7e4aef로 고쳐져 있어 확인만 | test_tick_guard |
| 기록 파일 9.8MB | 8일 넘은 줄을 `core/ops/runner_log/<달>.jsonl`로. 읽는 곳은 `core/tools/runner_log.py`로 본 파일과 달 파일을 함께 읽음 | 정시 칸 점검 결과가 나누기 앞뒤 같음 |
| 꺼진·끝난 작업 | 79개를 `core/runner/jobs_archive.json`으로(462 → 383). 되살릴 때는 그 항목을 jobs.json으로 옮김 | 남은 작업과 server 칸이 그대로임을 대조 |
| 시세 묵음 | 장이 쉬는 때와 정말 묵은 값을 가려냄(`core/data/prices.py`) | test_quote_stale 18 |

하지 않은 것: brain-preempt 전용 사본(12/21 고침으로 45초에 끝나 필요 없음).
