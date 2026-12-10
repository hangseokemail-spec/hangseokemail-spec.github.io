# Active ETF 빈 4곳 — 결과 (B 실행기, 2026-12-10)
일감: core/b/inbox/done/20261210-1100-수신기판정-20261210-1027.md

| # | 할 일 | 결과 |
|---|---|---|
| 1 | 서버 원장 site_probe로 4곳 까닭 확인 | **못 함** — 이 세션은 비공개 seoks-ledger·서버에 닿지 않음. 대신 오늘 20:10 판부터 site_probe에 '하루 앞 기준일 YYYY-MM-DD N행(홈페이지)'이 새로 찍혀 HANARO 까닭이 보이게 함 |
| 2 | HANARO 하루 앞 기준일 | **고침·푸시**(etf-tracker main `410afea`). `sources.hanaro_pdf`는 maxBaseDate가 그날보다 이르면 그 기준일 보유를 받아 기준일과 함께 돌려줌. `collect_active_etf.site_grid`는 `SITE_LATE_OK`(기본 HANARO, 환경 변수로 더함) 집에 한해 기준일이 **바로 앞 한국 거래일**이면 그 날짜(`TRD_DT`)·원천 site로 받음 — 이틀 넘게 묵거나 다른 집이면 예전처럼 버리고 WiseReport. `us_changes`가 휴장일 집합을 넘김. 예비 회차 21:40·03:30은 `--if-late`라 그대로 다시 돌고, 그때 그날 기준일이 열렸으면 그날 보유로 바뀜(앞 날이 하루 앞 홈페이지 보유라 바로 비교됨). 시험 `pipeline/test_late_site.py` 7/7 |
| 3 | RISE riseetf.co.kr 시험 | **못 함** — 이 세션 프록시가 riseetf.co.kr·kbam.co.kr·hanaroetf.com을 막음(403). 수집 경로 추가는 원천 확인 뒤 |
| 4 | 매크로 보조판 문구 seoks 원본 | 편지 보냄 core/signal/seoks/inbox/(이 시각)-b-매크로보조판-문구.md |

## 다음에 무엇이 막나
- HANARO 두 곳은 오늘 20:10부터 '하루 늦음(홈페이지)'으로 채워져 49→51/53 예상. 첫 판에서는 앞 날이 WiseReport라 '원천 바뀜'으로 한 번 비교 빠짐, 다음 날부터 정상.
- **RISE 두 곳은 그대로 빔**: 서버 kbam.co.kr 시간 초과 + 집 컴퓨터 보충이 12/5부터 멈춤. 대안 ① API 실행기(서버, 국내 사이트 닿음)가 riseetf.co.kr 상품 쪽을 열어 보유 API 주소를 찾고 `sources.rise_pdf`에 두 번째 주소로 넣기 ② 집 컴퓨터 예약 확인은 석스님 몫(전략실이 이미 넘김).
- 하나로 사이트가 20:10에 이틀 묵는 날(휴일 다음 등)은 여전히 WiseReport.
