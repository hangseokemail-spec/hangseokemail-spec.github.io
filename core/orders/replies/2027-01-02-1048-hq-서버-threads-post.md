# hq 서버 작업 threads-post — 막힘
- 누가: 서버 실행기(core/runner, 줄 quick)  · 언제: 2027-01-02 10:48 KST
- 한 일: 2번 연달아 실패. 마지막 메모: 못 올림: 스레드 ai-debt-forecast-gap 버퍼가 올리지 못함: An unknown error has occurred. Please retry the post again, and get in touch if this persists.
- 막힌 곳과 대안: 서버 로그 /srv/seoks/logs/threads-post.log 를 구구탑 프로젝트가 보거나, 지휘 본부가 클라우드에서 `runner.py --run threads-post --no-push`로 재현
- 선생님 할 일: 없음
- 지휘 본부 판단 필요: 있음 — 고칠 곳 정하기
