# stock-kr — 국내 개별 종목 시세 갈래 (O-stock-국내개별주, 2026-12-03)

허브 main과 따로 둔 데이터 갈래. 서버 작업 `kr-stocks-daily`·`kr-stocks-fill`(`core/data/kr_stocks.py`)이 키움 REST(ka10081 수정주가, 조회 전용)로 채우고,
**늘 커밋 하나로 덮어쓴다(지난 기록 없음 — 저장소가 커지지 않게)**. 배포(`core/tools/deploy_cf.py` EXTRA)가 seoks.app `/stock/data/kr/`로 싣는다.

- `h/<코드>.json` 작년 말까지, `y/<코드>.json` 올해 — `{"k","d0","dd":[날짜 간격],"c":[수정 종가],"v":[거래량]}`
- `_state.json` 채움 상태(서버용)
- 종목 목록은 허브 main `core/data/kr_universe.json`. 규칙은 허브 `core/data/PRICES.md` 11절.
- 손으로 고치지 않는다. 지우지 않는다.
