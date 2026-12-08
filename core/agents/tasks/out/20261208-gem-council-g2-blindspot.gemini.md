<!-- 일감 20261208-gem-council-g2-blindspot · gemini · 모델 agy · 2026-12-08T19:26:15+09:00 → 2026-12-08T19:29:18+09:00 -->
# 협의회 G2 자료 사각지대 — 빠진 자료 종류와 무료·저가 원천

# [G2 자료 사각지대] 의견서 — "실적은 좋은데 반토막"을 만든 데이터 공백과 외부 거울

## 1. 핵심 진단: 현재 자료 풀은 '확정 실적'과 '2차 서사'에 치우쳐 있다

올해 메모리·반도체 구간에서 "실적이 좋으면 주가도 좋다"는 기준이 무너진 원인을 자료 측면에서 보면 명확하다 [추정]. 현재 자료 풀(매크로·유동성 39계열, 심리·포지션 18계열, 어닝콜, 뉴스·리포트)은 대부분 **후행 확정치**와 **해석된 서사(Narrative)**다 [추정]. 그러나 AI·반도체·사이버보안처럼 밸류에이션과 기대치가 높은 집중 섹터의 주가는 확정 실적이 아니라 **① 추정치 변화율(2차 미분), ② 공급망 실물 선행치, ③ 레버리지·옵션·ETF 수급의 균열**에 수주~수개월 먼저 꺾인다 [추정]. "논리가 깨진 걸 이해해야 빠져나온다"는 원칙이 작동하려면 분기 실적 발표를 기다리기 전에 **논리의 균열을 숫자로 예고하는 선행·기대치·수급 자료**가 점(①②층)에 들어와 있어야 한다 [추정].

---

## 2. 세 축(AI·반도체·사이버보안) 투자 기준 7대 자료 사각지대

| 자료 영역 | 세 축 투자에 중요한 이유 | 무료·저가 원천 (API·주소·갱신 주기) | 현재 풀 보유 [추정] |
|---|---|---|---|
| **① 실적 추정치 변경(리비전)·분포** | 호실적이어도 30·90일 EPS/매출 컨센서스 상향 폭이 둔화되거나 애널리스트 High-Low 분산이 벌어지면 멀티플이 급락함 [추정] | Yahoo Finance(`yfinance`의 `eps_trend`·`eps_revisions`, 무료·일간), Finnhub 무료 티어(분당 60~300회), FMP(무료 일 250회 / Starter 월 $19~29), 기존 구독 Seeking Alpha Quant Revisions | 확정 실적·어닝콜은 있으나 **시계열 리비전·분산은 미비 [추정]** |
| **② 공급망·수요 선행 지표 (세 축별)** | **반도체·AI**: 메모리·파운드리 업황은 미국 실적보다 아시아 월간 실물과 하이퍼스케일러 CapEx 가이던스 변화가 1~2분기 선행 [추정]. **사이버보안**: 매출보다 RPO/cRPO·이연매출과 연방 계약 수주·취약점 급증이 선행 [추정] | 대만 MOPS 월매출(매월 10일 마감, `mops.twse.com.tw`·`data.gov.tw`, 무료), 한국 관세청 10일 잠정 반도체 수출(`data.go.kr` 무료 API, 매월 11·21·익월 1일, 조업일수 보정 일평균), SEAJ 장비 출하(`seaj.or.jp`, 월간 무료), SIA 글로벌 매출(`semiconductors.org`, 월간 무료), DRAMeXchange 현물가(`dramexchange.com`, 유료), SEC EDGAR XBRL(`data.sec.gov`, 무료·초당 10회, CapEx·RPO 추출), CISA KEV JSON(`cisa.gov`, 수시 무료), USAspending API(`api.usaspending.gov`, 무료) | 뉴스 단발 인용 외 **정형 시계열은 누락 [추정]** (특히 사이버보안 선행치 공백) |
| **③ 기관 포지셔닝 (레버리지·CTA)** | 13F는 45일 지연 스냅샷. AI·반도체 급락은 펀더멘털 훼손 전 CTA 추세 반전·레버리지 펀드 청산에서 촉발됨 [추정] | CFTC TFF 금융선물 SODA API(`publicreporting.cftc.gov/resource/gpe5-46if.json`, 무료, 매주 금 15:30 ET / 한국 토 05:30 KST·서머타임 04:30 KST, 3일 지연), FINRA 월간 신용잔고(`finra.org`, 매월 3주차 무료), CTA 대리지표로 DBMF ETF 일간 선물 보유(`imgp.com`, 무료)·SG Trend Index(`cib.societegenerale.com`, 일간 무료). NAAIM은 유료 전환, 프라임브로커(GS·MS) 수치는 무료 API 부재 | 13F·CFTC 일부 보유 가능하나 **TFF 레버리지·CTA 대리·마진은 부분 누락 [추정]** |
| **④ 옵션 구조 (스큐·감마·0DTE)** | Cboe 기준 SPX 일간 옵션 거래량의 50% 이상이 0DTE에 집중. 딜러 감마(GEX)가 음(-)으로 전환되면 기계적 변동성 증폭이 발생 | Cboe SKEW(`^SKEW` `yfinance` 무료·일간 / `cboe.com`), Cboe 풋콜 포털(`cboe.com/historical_options_data/`, 무료), 일간 GEX·감마플립 대리(ZeroGEX·FlashAlpha·SquawkFlow 무료/프리미엄, 정밀 실시간은 SpotGamma 월 $40~100+) | VIX·풋콜 일부만 있고 **SKEW·0DTE·GEX는 누락 [추정]** |
| **⑤ 신용 스프레드·CDS** | AI 인프라 확장은 대규모 채권·사모신용 조달과 직결되며 주식보다 신용시장이 먼저 경고함 [추정] | FRED API ICE BofA 하이일드 OAS(`BAMLH0A0HYM2`)·투자등급 OAS(`BAMLC0A0CM`, 무료·매 영업일). **주의**: 2026년 4월 라이선스 변경으로 FRED가 최근 **3년 롤링 창**만 제공. 개별 CDS 무료 API는 부재 | HY OAS는 있을 가능성 크나 **3년 창 축소 대응(로컬 누적)·IG 분리는 미비 [추정]** |
| **⑥ ETF 자금 흐름** | 반도체·사이버보안 집중 테마는 ETF 설정·환매 자체가 기계적 수급을 만듦 [추정] | ICI 주간 ETF 순발행(`ici.org/research/stats/flows`, 무료, 매주 화 13:00~14:00 ET / 한국 수 03:00~04:00 KST·서머타임 02:00~03:00 KST), VanEck(`SMH_asof_YYYYMMDD.csv`)·iShares 일간 발행주식수 CSV로 순유출입 자체 산출(무료) | 시세는 있으나 **발행주식수 기반 순유출입은 누락 [추정]** |
| **⑦ 내부자·자사주·공매도** | 고밸류 기술주의 임의(비 10b5-1) 경영진 매도·자사주 축소는 고점 신호, 공매도 급증은 논리 균열 및 변동성 경보 [추정] | SEC EDGAR `submissions/CIK.json` + Form 4 XML(무료, 거래 후 2영업일 내 공시) 또는 OpenInsider(`openinsider.com`, 무료), 10-Q 자사주 표(무료), FINRA 통합 공매도 API(`api.finra.org/.../consolidatedShortInterest`, 무료, 월 2회 결제일 후 7영업일 공표) | SEC 공시 일부는 있으나 **Form 4 구분·공매도 시계열은 누락 [추정]** |

---

## 3. '자기 앱만 보는 것'의 자료 측면 4대 위험과 외부 거울

1. **원천 복제형 메아리방(한국어 2차 서사 편향)**: 텔레그램 리포트방·네이버 리포트·한경·블로그 6곳은 미국 1차 자료를 국내 시각으로 재해석한 채널들이다 [추정]. 6곳이 같은 강세 논리를 말해도 독립 증거 6개가 아니라 **원천 1개의 6중 복제**일 수 있으며, 리포트(1.5)·블로그(1.2) 가중치가 높을수록 확증 편향이 증폭된다 [추정].
2. **무료 API의 조용한 품질 저하(Silent Degradation)**: FRED ICE BofA 계열의 3년 창 축소(2026년 4월)나 NAAIM의 유료화처럼 외부 원천은 예고 없이 잘린다. 앱 숫자판만 보면 백분위 모수가 줄어든 채 '정상'으로 오판할 위험이 크다 [추정].
3. **시총 1~100 커버리지 사각지대**: 어닝콜을 시총 1~100으로 제한하면, 반도체·AI·사이버보안 밸류체인에서 시총 100위 밖 핵심 부품·장비·중소 보안사(및 대만·일본·한국 공급사)에서 먼저 터지는 재고 누적과 수주 감소를 놓친다 [추정].
4. **필수 '외부 거울' 3종**: 자기 앱을 주 화면으로 쓰되, 주 1회 이상 ① **정량 추정치 거울**(이미 구독 중인 Seeking Alpha Quant Revisions/Valuation 등급), ② **1차 실물 거울**(대만 MOPS·관세청 10일 수출 원표), ③ **반대 베팅 거울**(FINRA 공매도 잔고 급증 종목·비관론 1차 리포트)을 대조해야 한다 [추정].

---

## 4. 보강책 TOP 5

| 순위 | 무엇 (자료·파이프라인) | 왜 (세 축·반토막 방지) | 성공 기준 (측정 숫자) | 무료/저가 여부 |
|---|---|---|---|---|
| **1** | **실적 리비전·컨센서스 분산 시계열** (`yfinance`·Finnhub 일간 수집 + SA 등급 주간 대조) | '호실적 속 추정치 둔화'를 실적 발표 4~8주 전 포착해 논리 균열을 숫자로 조기 인식 [추정] | 세 축 핵심 감시 종목 100% 커버, 7·30·60·90일 리비전 수집률 ≥99%, 논리 카드에 리비전 꺾임 경보 100% 연동 | **무료** (SA 기존 구독 활용) |
| **2** | **세 축 선행 실물 보드** (대만 MOPS 월매출 + 관세청 10일 반도체 일평균 수출 + EDGAR CapEx/RPO + USAspending) | 반도체 업황 꺾임과 사이버보안 수주 둔화를 분기 실적보다 1~2분기 선행 탐지 [추정] | 매월 1·11·21일(관세청) 및 10일(MOPS) 발표 후 24시간 내 자동 반영률 ≥98%, 세 축 각 3개 이상 선행지표 연결 | **무료** (공공 API·EDGAR) |
| **3** | **신용·포지셔닝·ETF 수급 보강** (FRED HY/IG OAS 로컬 영구 아카이빙 + CFTC TFF + DBMF CTA 대리 + 주요 ETF 일간 발행주식수) | 2026년 4월 FRED 3년 창 축소로 인한 풍향계 백분위 왜곡 차단 및 펀더멘털 외 강제 청산(수급 발작) 구분 [추정] | FRED 일간 로컬 누적 누락 0건(3년 초과 시계열 보존), 주간 CFTC·일간 ETF 순유출입 갱신율 ≥99% | **무료** |
| **4** | **옵션 꼬리위험·감마 레짐 레이어** (`^SKEW` + Cboe 풋콜 + 무료/저가 일간 GEX·감마플립선) | 0DTE 50% 시대에서 음(-)의 감마 구간 진입 시 변동성 급증을 과잉 매매·공포 매도와 분리 해석 [추정] | 일간 SKEW·GEX 부호(+/−) 수집률 ≥95%, 음의 감마 구간 진입 시 브리프 경고 자동 표출 | **무료~저가** (무료 GEX 대리 또는 SpotGamma 월 $40+) |
| **5** | **내부자(Form 4)·FINRA 공매도 경보** (EDGAR XML 10b5-1 여부 구분 + FINRA 격주 공매도 API) | 경영진 임의 매도와 시장의 반대 논리(공매도 급증)를 '반대 증거' 카드에 자동 주입해 메아리방 차단 [추정] | Form 4 공시 후 24시간 내 파싱률 ≥98%, FINRA 격주 공매도 잔고 전 종목 자동 갱신 및 전월 대비 +20% 이상 급증 시 경보 | **무료** |

---

## 출처

- Federal Reserve Bank of St. Louis (FRED), *ICE BofA US High Yield / Corporate Index OAS (`BAMLH0A0HYM2`, `BAMLC0A0CM`)* (2026년 4월 3년 롤링 창 제한 반영, 2026-12-08 확인): https://fred.stlouisfed.org/series/BAMLH0A0HYM2 / https://fred.stlouisfed.org/series/BAMLC0A0CM
- Cboe Global Markets, *SKEW Index Dashboard & Historical Options Data / 0DTE Research* (2026-12-08 확인): https://www.cboe.com/us/indices/dashboard/skew/ / https://www.cboe.com/historical_options_data/
- U.S. Commodity Futures Trading Commission (CFTC), *COT SODA API — Traders in Financial Futures (`gpe5-46if`)* (매주 금 15:30 ET 공표, 2026-12-08 확인): https://publicreporting.cftc.gov/resource/gpe5-46if.json
- FINRA, *Consolidated Short Interest API & Schedule / Margin Statistics* (2026-12-08 확인): https://www.finra.org/filing-reporting/regulatory-filing-systems/short-interest / https://www.finra.org/rules-guidance/key-topics/margin-statistics
- U.S. SEC, *EDGAR APIs (`data.sec.gov` XBRL CompanyFacts & Submissions / Form 4 2영업일 공시 규정)* (2026-12-08 확인): https://www.sec.gov/edgar/sec-api-documentation
- Taiwan Stock Exchange (MOPS) & TSMC IR, *Monthly Revenue Filings (매월 10일 마감)* (2026-12-08 확인): https://mops.twse.com.tw / https://investor.tsmc.com/english/investor-relations/historical-information
- 공공데이터포털 (관세청), *수출 주요품목별 10일 단위 잠정치 통계 API* (매월 1·11·21일 공표, 2026-12-08 확인): https://www.data.go.kr
- SEAJ / SIA / DRAMeXchange(TrendForce), *반도체 장비 출하·글로벌 매출·메모리 현물가 포털* (2026-12-08 확인): https://www.seaj.or.jp/en/ / https://www.semiconductors.org/news-events/press-releases/ / https://www.dramexchange.com
- CISA / USAspending.gov, *Known Exploited Vulnerabilities (KEV) JSON Feed & Federal Award API v2* (2026-12-08 확인): https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json / https://api.usaspending.gov/docs/intro-tutorial
- Investment Company Institute (ICI) / VanEck / iShares, *Weekly Estimated ETF Flows & Daily Holdings CSV* (2026-12-08 확인): https://www.ici.org/research/stats/flows / https://www.vaneck.com / https://www.ishares.com
- Finnhub / Financial Modeling Prep (FMP) / OpenInsider / iMGP (DBMF) / Société Générale, *Estimates·Insider·CTA Proxy Data Portals* (2026-12-08 확인): https://finnhub.io / https://financialmodelingprep.com / http://openinsider.com/ / https://www.imgp.com/us/funds/imgp-dbi-managed-futures-strategy-etf/ / https://cib.societegenerale.com/en/prime-services-indices/
