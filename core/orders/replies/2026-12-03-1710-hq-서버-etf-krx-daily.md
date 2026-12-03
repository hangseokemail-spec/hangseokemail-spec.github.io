# hq 서버 작업 etf-krx-daily — 막힘
- 누가: 서버 실행기(core/runner, 줄 main)  · 언제: 2026-12-03 17:10 KST
- 한 일: 2번 연달아 실패. 마지막 메모: etf-krx-daily 실패 {"why": "GetSecuritiesProductInfoService/getETFPriceInfo/quoted/http: SERVICE_KEY_IS_NOT_REGISTERED", "calls": 8}
- 막힌 곳과 대안: 서버 로그 /srv/seoks/logs/etf-krx-daily.log 를 구구탑 프로젝트가 보거나, 지휘 본부가 클라우드에서 `runner.py --run etf-krx-daily --no-push`로 재현
- 선생님 할 일: 없음
- 지휘 본부 판단 필요: 있음 — 고칠 곳 정하기
