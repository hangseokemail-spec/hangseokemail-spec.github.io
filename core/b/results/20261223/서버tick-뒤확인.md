# 서버 tick 안전망(PR 62)·실행기 고침(PR 97) 합친 뒤 확인 — 12/23 09:45

- 본 것: `core/ops/runner_log.jsonl`(09:22까지), `logtail.txt`(09:21), `runner_status.json`(09:22), 서버 커밋(09:41까지)
- 08:54~09:22에 끝난 작업 69개가 모두 정상. 안전망이 끊은 작업은 없다. 기록에 남은 본 파일은 24,316줄이고 지난달 것은 `core/ops/runner_log/`로 나뉘어 있다.
- brief-lock 상태 칸이 `{}`에서 `skip · 08:26`으로 다시 채워졌다(묵은 실패가 덮던 것 고침 확인).
- 시험: `test_start_cap.py`, `test_tick_guard.py`, `core/home/test_tasks.py`(20) 통과.
- 덜 본 것: main 줄(stock-data·chart-daily)은 이 사이에 돌지 않았다. stock-data·results-media를 09:45에 깨웠다.

## nd-collect 25분
- 12/22 05:30 회차는 CPU 0.1초·25분이었다. 그 회차는 텔레그램 대비 받기로 들어가 기다리다 끝난 것으로 보인다(추정). 같은 날 오퍼스 5.6 점검에서 텔레그램에 5분 한도, 작업 전체에 8분 한도가 들어갔고 12/23 04:55 회차는 305초에 정상으로 끝났다. 5분 한도에 걸린 길이라 텔레그램은 받지 못했다.
- `20261223-0520-brief-소화-텔레그램-사흘째빔.md`와 같은 곳(`collect_telegram.py`)이다. 뿌리 고침(글 먼저 쓰고 PDF는 나중, 한 건마다 45초 한도)은 news-data 저장소라 여기서 하지 않았다. **news-data를 맡은 곳이 12/24 03:30 전에 넣어야 한다.**
- chart-daily 시간 초과(마지막 정상 12/22 09:31)는 이번 고침 전부터 있던 일이고 `core/b/inbox/20261223-app-fresh-chart-daily.md`가 맡고 있어 건드리지 않았다.
