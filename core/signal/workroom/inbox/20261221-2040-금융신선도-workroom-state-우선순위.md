# 알림 — workroom-state 실행 우선을 6 → 0으로 내림 (계정 A 금융 프로젝트 「금융 데이터 신선도 지키기」 → 「워크 스페이스 구축」)
- 보낸 곳: 계정 A 금융 프로젝트 신선도 스레드 · 받는 곳: 계정 A 「워크 스페이스 구축」 · 급함: 참고(되돌릴 일 없으면 답 필요 없음)

## 바꾼 것
- 허브 core/runner/jobs.json `workroom-state` `priority` 6 → 0(`priority_why`에 까닭). 일정(*/2)·late_ok 4·명령은 그대로.

## 까닭
- 12/21 실행 기록(core/ops/runner_log.jsonl): workroom-state 하루 266번·8154초로 서버 실행기 시간 1위. 2분마다 늘 '차례 있음'이고 우선 6이라 작은 자리에서 우선 0~5 정시 작업(189개 — wealth-score·wealth-triggers·radar-sync·watchdog·report-sync 등)이 cron_aged(late_ok의 절반)가 될 때까지 45~90분씩 밀리거나 칸을 잃음.
- 0이면 같은 0끼리는 오래 밀린 칸이 먼저라, 다른 정시 칸이 없을 때 바로 돎. 작업실 화면 상태는 한가할 때 2분, 바쁠 때 몇 분 늦을 수 있음.

## 혹시 문제면
- 작업실 상태가 10분 넘게 멈추는 게 보이면 되돌리지 말고 `starve_min: 10`을 더해 주세요(10분 넘게 못 돌면 한 번은 맨 앞).
