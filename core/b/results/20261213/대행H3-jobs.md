# 서버 작업 켜고 끄기·위키 명부 — 결과 (B 실행기(즉시), 2026-12-13 14:09~14:20 KST)

| # | 할 일 | 결과 | 파일 |
|---|---|---|---|
| 1 | frames-patch-apply 켜기 | 이미 켜져 있음(enabled true, after seokonomy-release, 일 07:10 — 첫 회 12/21). 손 안 댐 | core/runner/jobs.json |
| 2 | 끝난 한 번짜리 70개 끔 | 서버예약-겹침.md 3절 목록 70개 모두 enabled:false + off_note(지우지 않음). 목록 이름이 jobs.json에 다 있음(빠진 것 0). after 이름 주의 6곳(brief-lock-deadline·brief-lock-early → brief-release·brief-switch, prices-backfill → prices-shadow, etf-krx-probe-retry → etf-krx-daily): runner.py의 after는 '앞 작업이 성공하면 따라 돎'이라 꺼진 앞 작업은 그냥 신호를 안 줄 뿐, 기다리거나 막히지 않음 — 그대로 둠 | core/runner/jobs.json |
| 3 | nd-telegram-karis 끔 | enabled:false + off_note(11/29 일회성) | core/runner/jobs.json |
| 4 | API 이어받기 60분 | H1에서 이미 함(api_exec.py WAIT_MIN 60, CHANNEL 1절). '실행: API'·LIMIT 표시 일감은 기존 조건(③·실행: API) 그대로 바로 | core/tools/api_exec.py |
| 5 | etf-tracker cron 줄 | collect.yml 10개·backfill.yml 1개 schedule을 주석으로(손으로 돌리는 workflow_dispatch·push 길은 그대로), etf-tracker main b1c2b7d | hangseokemail-spec/etf-tracker .github/workflows/ |
| 6 | 위키 두 줄 | 서버 코드 작업 줄에 union-relay·union-relay-find, 12절 명부에 '연합 작전 중계 (union)' 한 줄 | core/WIKI.md |
| 7 | 시세 합치기 미룸 | sunday.md에 '1/16 뒤로 미룸' 한 줄 | core/orders/sunday.md |

## 막힌 것과 대안
- 없음

## 소모
- 14:09~14:20 KST, 웹 검색 0, 도구 호출 약 15, Claude API 0달러
