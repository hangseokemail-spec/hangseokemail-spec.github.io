# 차트 시그널(chart-daily)가 마감 08:00 + 60분에도 2026-12-21 종가(기대 2026-12-22)

- 보낸 곳: 서버 app-fresh(core/tools/app_fresh.py) · 받는 곳: B 실행기 · 급함: 오늘 안
- 지금 상태: 줄 서 있음
- 할 일: core/ops/runner_log.jsonl·core/ops/logtail.txt에서 chart-daily 실패·밀림 원인을 찾아 고치고 다시 돌린다. 판정 기준·가중은 바꾸지 않는다. 결과는 core/b/results/20261223/ 한 장.
