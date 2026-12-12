# 증권사 적중률 채점 — B 실행기 결과 (2026-12-12)
- 코드: `core/data/analyst_score.py` (run·check·selftest, 표준 라이브러리 + yfinance, 상수는 맨 위 — H_MAIN 63·H_ALT 126·3년·20건·상위 30%·의견 90일·기준 SPY 조정가)
- 출력(서버 첫 회차가 만듦): `core/data/analyst_firms.json`(증권사 점수표 + `src` 원천 기간·건수·목표가 칸 비율 + `tr_check` 팁랭크스 대조) · `core/data/analyst_view.json`(종목마다 all/top 의견·평균 목표가·diverge·chg90)
- 작업: `analyst-score` 매일 18:50 KST(signal 줄) + 첫 회차 12/12 10:40 once — consumers.json `analyst` 원천 등록, catalog.py로 자료 지도 갱신
- 원천 확인: B 클라우드는 야후 query1·query2 모두 프록시 403이라 여기서 못 봄 → 원천별 기간·건수·목표가 칸 유무는 서버 첫 회차의 `analyst_firms.json` `src`(first·last·events·with_pt)에 저절로 적힘. Finviz Elite 등급 표(2순위)는 붙이지 않음 — 야후가 막힐 때만.
- 검증 장치: `check`가 tr_assets.json(호출 0)의 analystConsensus·bestAnalystConsensus와 라벨 같음·한 칸 안 비율, 갈림 겹침 수를 셈. tr_assets 자체 대조(팁랭크스끼리)로 함수 점검 — 전체 167·상위 164종목, 팁랭크스 갈림 23종목.
- 채점 정의: 상향·매수 개시 = 강세, 하향·매도 개시 = 약세(유지·반복·중립 개시는 채점 밖). 진입 = 발표일 종가(휴장이면 다음 거래일), 63거래일 뒤 종목 − SPY. 부호 초과수익(맞힐수록 +). 증권사 이름은 흔한 별칭만 묶음(JP Morgan→JPMorgan 등).
