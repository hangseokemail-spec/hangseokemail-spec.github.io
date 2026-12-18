# hq 서버 작업 feed-reports — 막힘
- 누가: 서버 실행기(core/runner, 줄 main)  · 언제: 2026-12-18 12:53 KST
- 한 일: 3번 연달아 실패. 마지막 메모: feed-reports 실패 {"error": "드라이브 연결 없음(rclone seoks-drive:)"}
- 막힌 곳과 대안: 서버 로그 /srv/seoks/logs/feed-reports.log 를 구구탑 프로젝트가 보거나, 지휘 본부가 클라우드에서 `runner.py --run feed-reports --no-push`로 재현
- 선생님 할 일: 없음
- 지휘 본부 판단 필요: 있음 — 고칠 곳 정하기
