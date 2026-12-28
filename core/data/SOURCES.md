# 데이터 풀 원천과 나눠 주기 (O-hq-새원천배분, 2026-12-03)

선생님 12/3 04:55~05:07: "키움 api도 데이터 풀에 잘 넣고 활용 잘해봐", "알파카 오케이", "공공데이터 증권상품시세 받았어", "새 정보 바탕으로 필요한 정보 체크하고 데이터 풀에 넣고, 어찌 가져갈지 계획 세워서 애들한테 알려", "백테스트 할 때 국내 ETF도 선택할 수 있게".
계획 원본: claude.ai 프로젝트 「Seoks App(통합 전략팀)」 문서 `claude/데이터풀-새원천-배분계획-1판-2026-12-03.md`. 시세 풀 규칙은 `PRICES.md`(받는 쪽·두는 곳·보관), 원천별 자세한 절은 PRICES.md 8절(키움)·9절(공공데이터). 이 문서는 **어떤 원천이 무엇을 주고, 앱이 무엇을 언제부터 가져가나**만 적는다.

원칙: **서버가 한 번만 받아 풀에 넣고, 앱은 풀 파일만 읽는다**(앱이 키움·알파카·공공데이터를 직접 부르지 않음). 새 값은 **그림자(비교·기록)로 시작** → 일치율이 쌓이면 전략실이 1순위 전환을 판단. 점수·가중치에 들어가는 것은 각 앱 규칙(풍향계는 검증실 심사 → `core/series` 등록 → 시험실). 키움·알파카는 **조회만** — 주문·계좌 주소는 코드에 없다. 키 값은 서버 비밀값에만(이름만: `KIWOOM_APP_KEY`·`KIWOOM_APP_SECRET`, `DATA_GO_KR_KEY`, `ALPACA_API_KEY_ID`·`ALPACA_API_SECRET`).

## 1. 원천 5개(12/3 05:35 Finnhub 더함) + 무료 3개(키 없음, 12/3 O-hq-무료원천3)
| 원천 | 어디서 | 강점 | 한계 | 주문 |
|---|---|---|---|---|
| 키움 REST API | 서버(실전 키, IP 3.34.169.45 등록) | 당일 국내 ETF NAV·괴리율(ka40003·ka40004), 국내 일봉 수정주가(ka10081), 미국 일봉(usa06012), 미국 신고가·신저가(주식 usa24100·ETF usa24101), 미국 업종별 기간 수익률(usa23000), 순위, 국내 업종·외국인·기관 수급(ka10051·ka90009) | ETF 구성종목(PDF) 없음. 미국 값은 마감 뒤 회차에 받아야 함 | O-hq-키움풀·O-etf-6 |
| 공공데이터 증권상품시세 | 서버(`DATA_GO_KR_KEY`) | 국내 ETF 전체(약 1,000) 공식 일별 시세·NAV·상장좌수·순자산총액 — 정답 확인·긴 역사·자금 흐름 | **T+1**(다음 영업일 13시 뒤). 구성종목 없음 | O-hq-증권상품시세 |
| 알파카 data API | 서버(무료 계정, 분당 200회, `core/data/alpaca.py`) | 미국 일봉·스냅숏·뉴스 공식 API — 야후가 막힐 때 대체 | 무료 IEX는 일부 거래소 → 종가 대조 필요(12/3 시험: QQQ 0.21%, NVDA 0.01% 차이 — `core/ops/probe_alpaca.json`) | O-hq-알파카 |
| 집 컴퓨터(내장 브라우저) | 선생님 컴퓨터 예약 08:10·19:10 | RISE 2개 그날 보유(KB 사이트가 서버 차단) | 컴퓨터가 꺼지면 하루 늦음(WiseReport로 대신) | O-etf-5 |
| Finnhub 무료 API | 서버(`FINNHUB_API_KEY`, 분당 60회, `core/data/finnhub.py`) | 미국 실적 발표 일정(장 전·뒤, EPS·매출 예상/실제), 애널리스트 추천 추세, 내부자 거래 — 12/3 시험 4가지 모두 무료로 됨(`core/ops/probe_finnhub_1203.json`) | 분당 60회라 종목 많이는 못 돎(TOP100 주 1회). 시세는 쓰지 않음(야후·키움·알파카로 충분) | O-hq-핀허브 |
| 야후 애널리스트 추정치(yfinance) | 서버(키 없음, 비공식 — 종목당 3초, `core/data/yf_est.py`) | EPS 추정 추세·수정 건수·추정 요약·목표가(TOP100·레이더 명부 137곳) — 무료 원천 중 EPS 리비전을 주는 유일한 길(제미나이 조사 12/8) | 비공식·약관 위험·공용 IP 429 — 그림자로만. 막히면 Alpha Vantage(회차마다 8종목) → Finviz Elite(파생 칸만) → 닷새 안의 지난 값으로 저절로 넘어감(12/28, `core/data/est_backup.py`). 예비 값은 재배포 조건 때문에 서버 비공개 자리에만 둠 | 수치 자동화 5(12/9) |
| 미국 재무부 FiscalData(키 없음) | 서버 `core/data/macro_free.py tga` | TGA 일별 닫는 잔고(2015~, 10억 달러) — FRED WTREGEN(주간, 목~수 7일 평균에 가까움: 12/3 대조 152주 중 105주가 1% 안)보다 며칠 빠름 | 미 동부 다음 영업일 16시쯤 올라옴, 2022-04 전은 줄 이름이 다름(코드가 맞춤) | O-hq-무료원천3 |
| Kalshi·Polymarket 공개 API(키 없음) | 서버 `core/data/macro_free.py odds` | 시장이 보는 확률 — 다음 FOMC 결정·미국 경기침체(올해·내년)·CPI 전월비·전년비, 두 곳 10%p 넘게 다르면 표시 | 매크로 시장만(정치·선거·스포츠 안 받음), 경기침체는 두 곳 기준이 조금 다름(NBER 그해 vs 그해 말까지) | O-hq-무료원천3 |
| 야후 원자재 선물·ETF + CFTC 분해 보고서(키 없음) | 서버 `core/data/macro_cmdty.py` | WTI·브렌트·천연가스·금·은·구리·DBC·DBA·BDRY 일봉, 금/은·브렌트−WTI, 원유·금·구리 관리 자금 순포지션(미결제약정 대비 %)·3년 백분위, 후보 M14~M16 값 | 점수 밖(표시 전용) — 12/3 시험에서 M14~M16 모두 채택 안 됨(`core/factors/macro_trial_2026-12-03_원자재_결과.json`). 선물은 근월 연결(만기 바뀔 때 틈) | O-hq-핵심매크로-원자재 |
| 야후 VIX 기간 지수(풀) | 공동 시세 풀 universe(`consumers.json` wind static) | ^VIX9D·^VIX3M·^VIX6M — VIX/VIX3M(1 넘으면 단기 공포가 장기보다 큼) | 야후가 막히면 같이 빔(풀 규칙대로) | O-hq-무료원천3 |
| 한국은행 ECOS(12/3 더함) | 서버(`ECOS_API_KEY`, 무료, `core/data/feed_ecos.py`) | 한국 거시 공식 통계 — 기준금리·국고채 3년/10년·원/달러(매매기준율)·수출(통관)·M2·경상수지 + 100대 통계 오늘 값 | 일별은 그날 저녁, 월별은 한두 달 늦게 나옴 | O-hq-키확인 |
| 시장 내부 무료 자료(키 없음, 12/3 O-hq-핵심매크로-보탬) | 서버 `core/data/macro_more.py` | 풀 일봉으로 직접 계산한 시장 폭(S&P500·나스닥100 200일선·50일선 위 비율·등락선·신고가−신저가), HYG÷IEF·구리÷금, CBOE 일별 풋콜·SKEW, FINRA 공매도 거래 비중(Reg SHO)·신용잔고(월간) | 시장 폭은 지금 구성 종목 기준(생존 편향). AAII·ICI는 봇 차단(12/3 403) — 손 입력·빈 칸 그대로. 키움 신용잔고·고객예탁금은 TR 규격 확인 전 | O-hq-핵심매크로-보탬 |
| 미국 핵심 매크로 보조판·사건 확률판(키 없음, 12/3 O-hq-핵심매크로-즉시) | 서버 `core/data/macro_us.py series·odds`(작업 `macro-us` 화~토 06:05·월~금 18:30) | MOVE·VIX 기간구조·기대인플레(T5YIE·5y5y)·실질금리·GDPNow·CFTC 금융선물 포지션(ES·NQ·TY·DX)·지준·역레포·상설레포·ECB+BOJ 달러·재무부 4주 순발행·국채 입찰 → `core/series/us_*.json`·보조판 한 장 `us_macro_board.json` / 사건 확률판 `core/data/odds.json`(Kalshi·Polymarket 읽기만, 지정학·유가 포함, 24시간 2만 달러 하한, 현재·1일·1주 전) | 모두 점수 밖(12/3 시험 통과 0 — `core/factors/macro_trial_2026-12-03.md`). FRED는 UA `Mozilla/5.0`·Accept 머리말을 막음, 국채 입찰 테일은 공개 원천 없음, 뉴욕 연준 Staff Nowcast는 공개 파일 없음 | O-hq-핵심매크로-즉시 |
| 미국 에너지정보청 EIA(12/3 더함) | 서버(`EIA_API_KEY`, 무료, `core/data/feed_eia.py`) | 주간 석유 현황(WPSR) — 원유 상업 재고·전략비축유·휘발유·정제유 재고, 원유 생산, 정유 가동률(2003~), 5년 같은 주 평균 대비·전주 변화 | 주간(미 동부 수 10:30 발표, 휴일 주는 하루 밀림). 후보 M17만 시험, 나머지 표시 전용 | O-hq-EIA |

## 2. 풀에 새로 쌓는 묶음 (서버 `/srv/seoks/data/…` 90일 → 드라이브 `AI/원장 보관/금융/`, 허브엔 작은 요약만)
| 묶음 | 원천(1순위 ↔ 대조) | 시각 KST | 허브 요약 |
|---|---|---|---|
| 보유 ETF 구성 종목·비중(자산관리사 '속까지', 주 1회) | 삼성·삼성액티브·미래에셋 구성종목 PDF + stockanalysis.com 보유 표(미국) · 막히면 지수 대용 어림 | 일 23:40 | 비공개 장부 `wealth/etf_look.json`(공개 구성만) · 거울 `etf_look` — `core/wealth/etf_look.py` |
| 국내 ETF 전체 목록·일별 시세 | 공공데이터(정답, T+1) + 키움 ka40004(당일) | 14:10 / 16:30 | `core/data/krx_etf/status.json` · `core/data/kiwoom/status.json` |
| 액티브 ETF 그날 보유(미국 주식 56개 ETF) | 운용사 홈페이지 → 집 파일 → FunETF → ETFro(최근 거래일만, 비중은 계산값) → WiseReport(하루 늦음). 한국거래소 data.krx.co.kr은 자동 수집 금지 공지가 있어 쓰지 않음 | 서버 작업 `etf-us-changes` | 비공개 장부 `snap/etf/us_hold/state.json` |
| 액티브 ETF 당일 NAV·괴리율 | 키움 ka40003 | 16:25 | `core/etf/nav.json` |
| ETF 자금 흐름(상장좌수·순자산 변화) | 공공데이터 | 14:10 | `core/data/krx_etf/flows.json` → board.json `fund` |
| 국내 일봉 | 야후·네이버(지금) ↔ 키움 ka10081 | 16:40 | `core/data/prices/status.json` · `kiwoom/kr_shadow.json` 일치율 |
| 미국 일봉 | 야후(지금) ↔ 키움 usa06012 ↔ 알파카(SIP) | 06:12 / 알파카 07:52 | `core/data/prices/status.json` 일치율 |
| 미국 상장사 기본 정보(이름·한글 이름·업종·시총·PER·EPS·이익률·소개, 1,871곳 — 12/8) | Finviz 공개 종목 쪽(구루 13F 수집기, 분기마다 + 새 종목) | 일 10:40(companies-pool) | `core/data/companies/us_profile.json` — 읽기 `companies.get()`·`name_ko()`, 최신 실적 판정용 아님 |
| 미국 신고가·신저가·업종 수익률·순위 | 키움 | 06:20 | `core/data/kiwoom/us.json` |
| 국내 업종·외국인·기관 수급 | 키움 | 16:30 | `core/data/kiwoom/kr_flow.json` |
| 미국 뉴스 | 알파카 | 08:10·20:10 | 사건 장부 `alpaca_news`(비공개 그림자) · `core/data/feeds/status.json` |
| RISE 그날 보유 | 집 컴퓨터 | 08:10·19:10 | seoks-ledger `snap/etf/home/` (비공개) |
| 미국 실적 발표 일정(오늘~+14일) | Finnhub | 일~금 18:40 | `core/data/earnings_cal.json` |
| TOP100 애널리스트 추천 추세·내부자 거래(90일) | Finnhub | 일 09:40(주 1회) | `core/data/fh_reco.json` · `core/data/fh_insider.json` |
| TOP100·레이더 명부 EPS 추정 추세·수정 건수·목표가 | 야후(yfinance) | 화~토 07:20 | `core/data/yf_est.json` |
| 시장 전체 내부자 거래(매수 전부·매도 10만$+, 60일) → 종목별 30일 내부자 점수(매수 4배 가중·집단 매수 가점) | Finviz 내부자 목록(Form 4) | 화~토 09:10·평일 21:10(fv-insider) | `core/data/insider_signal.json`(점수) · `core/data/fv_insider.json`(장부) — 그림자, 점수 반영은 팩터 I1 시험 뒤 |
| TGA 일별 | 재무부 FiscalData | 06:40 · 19:40(화~토) | `core/series/tga_daily.json` · `core/data/macro_free/status.json` |
| 매크로 사건 확률 | Kalshi ↔ Polymarket | 06:45 · 18:45(매일) | `core/series/event_odds.json`(120일 기록·flags) |
| 원자재(유가·구리·금·DBC·COT) | 야후 · CFTC | 06:05(화~토) · 18:30(월~금) | `core/series/us_cmdty.json`(board·derived·candidates·cot·hist 2023-06~) |
| VIX 기간 구조 | 야후(풀) | 06:12(prices-daily) | 풀 bars `^VIX9D`·`^VIX3M`·`^VIX6M` |
| 한국 거시(ECOS) | 한국은행 ECOS | 평일 18:20(macro-ecos) | `core/series/ecos_<id>.json`(일별 400일·월별 60개월) · `ecos_key100.json` · `ecos_status.json` |
| 영화·드라마 정보(단골 책방 후보·이번 주 인기) | TMDB | 일 19:30(media-tmdb) | 비공개 seoks-ledger `snap/tmdb/latest.json` · 허브 `core/data/tmdb/status.json`(수·시각만) |
| 주간 박스오피스(4주)·영화 코드·누적 관객 | KOBIS(영화진흥위원회) | 일 19:30(media-kobis) | 비공개 seoks-ledger `snap/kobis/latest.json` · 허브 `core/data/kobis/status.json`(수·시각만) |
| 미국 시장 폭(M10) | 풀 일봉 | 화~토 06:36·07:50(macro-more-daily) | `core/series/us_breadth.json` |
| HYG÷IEF·구리÷금(M11·M12) | 풀 일봉 | 06:36·07:50 | `core/series/us_ratios.json` |
| CBOE 풋콜·SKEW | CBOE | 06:36·07:50 | `core/series/us_cboe.json` |
| 공매도 거래 비중(시장·TOP100) | FINRA Reg SHO | 화~토 09:15·21:15 | `core/series/us_short.json` |
| 신용잔고(월)·AAII·ICI MMF | FINRA·AAII·ICI | 금 10:10 | `core/series/us_margin.json`·`us_mmf.json` · `core/data/macro_more/status.json` |
| 국내 시장 투자자 순매수 일별(M13) | 키움 ka10051 종합 줄 | 16:30(kiwoom-kr) · 12/3 10:05 과거 1000일(kiwoom-flow-hist) | `core/series/kr_flow_daily.json` |
| 미국 석유 재고·생산·정유 가동률 | EIA | 목 06:05(예비 금 06:05) | `core/series/us_eia.json`(series 6계열·m17) |

## 3. 앱별 가져가기 (모두 풀 파일 읽기, `mode: shadow`로 시작 — `consumers.json` 같은 칸)
| 앱 | 새로 가져갈 것 | 화면에는 | 주문 |
|---|---|---|---|
| Seok's Stock(백테스트) | **국내 ETF 전체(약 1,190)** 고르기 — 목록은 풀(공공데이터 → 키움 ka40004) + 네이버, 가격은 야후 `.KS` → 네이버(→ 키움 ka10081은 일치율 뒤) | 12/3 바로(버전 2026.12.03-1) | O-stock-국내ETF |
| Seok's Stock(백테스트) | **국내 개별 종목 전체(코스피·코스닥 약 2,600)** — 목록 키움 ka10099, 가격 키움 ka10081 수정주가(2000년~, stock-kr 갈래, PRICES.md 11절), 야후 기반 기존 164종목과 그림자 대조 1주 | 목록 12/3, 시세는 채우는 대로(며칠) — 안 채운 종목 '준비 중' | O-stock-국내개별주 |
| Active ETF 탭(desk) | 괴리율·NAV(키움, primary), 자금 흐름(공공데이터), YTD(풀 국내 일봉), RISE 집 수집 | 12/3 08:45 뒤 단계적 | O-etf-5·6·새원천정리 |
| 증시 풍향계 | 미국 신고가·신저가 개수(키움) — 시장 폭(Finviz) 교차 확인 | 그림자만(점수는 검증실 뒤) | O-seoks-키움폭 |
| Seok's Picker | 신고가 목록 교차 확인, 미국 업종별 기간 수익률(섹터 흐름 탭 대조) | 그림자 | O-picker-키움교차 |
| TOP100 | 미국 일봉 대체 원천(야후 실패 때 알파카 → 키움) | 그림자 | O-top100-미국일봉대체 |
| Bridge | 국내 ETF NAV·괴리율(국내 ETF 담을 때 비싸게 사는지) | 그림자 | O-bridge-국내ETF괴리 |
| Paper·SEOKONOMY | 국내 업종·외국인·기관 수급 한 줄, 알파카 뉴스 피드 | 편집국 판단 | O-paper-키움수급 |
| Bridge·Paper·SEOKONOMY·Wind | 이번 주 미국 실적 발표 일정(Finnhub `earnings_cal.json` — TOP100 표시, `top100_this_week`) | 그림자 → 각 앱 판단(일정 칸·판단 재료) | O-hq-핀허브 |
| TOP100 | 애널리스트 추천 추세·내부자 거래(`fh_reco.json`·`fh_insider.json`) | 그림자(기업분석 참고, 점수에 안 씀) | O-hq-핀허브 |
| 증시 풍향계 | 순유동성 일별판(WALCL−TGA 일별−RRP)·60일 변화, VIX/VIX3M, 사건 확률 심리 | 그림자만(seoks data/shadow — core/series 등록은 검증실 매달 심사) | O-seoks-무료원천그림자 |
| Paper·Bridge | '시장이 보는 확률' 한 줄(event_odds.json) | 편집국·COMMITTEE 판단 | O-hq-무료원천3(consumers.json 등록) |
| Wind(매크로 보조판)·Paper·Bridge | 원자재 줄 — 유가·구리/금·금·DBC 값·3년 위치·1주 변화, COT 원유·금·구리(`us_cmdty.json`) | 표시 전용(점수 밖), 화면은 08:45 뒤 매크로 보조판과 함께 | O-hq-핵심매크로-원자재 |
| Bridge·Paper·Stock | 한국 거시(ECOS) — Bridge 한국 판단 재료, Paper 한국면 숫자 확인, Stock 국내 ETF 해석(금리·환율 국면) | 그림자(화면·점수에 안 씀 — 쓰려면 각 앱 규칙, 풍향계·점수는 검증실 심사) | O-hq-키확인 |
| 증시 풍향계·Bridge·Paper·TOP100 | 시장 폭·HYG/IEF·구리/금·풋콜·SKEW·신용잔고(풍향계 손 입력 pc·margin 자동화, 손 입력은 대조), 공매도 비중(TOP100), 국내 수급 일별(Paper 한국면·Bridge 한국 판단) | 그림자 — 풍향계 점수는 시뮬레이션 통과분만(core/factors/macro_trial_2026-12-03_*, 통과하면 바로 공식) | O-hq-핵심매크로-보탬 |

## 4. 전환 판단 (전략실 몫 — 앱은 기다림)
- **2주 일치율 99% 넘으면**: 국내 일봉 1순위 → 키움(ka10081), 국내 ETF 목록 1순위 → 공공데이터(이미 Stock 목록은 풀 먼저).
- **야후 429·실패가 주 2회 넘으면**: 미국 일봉 대체를 알파카(1)·키움(2) 순으로 자동 전환(12/26에 순서를 바꿈 — 12/25 실제 자료 시험에서 배당과 분할을 맞춘 알파카 종가는 시장국면·판단 기준·타점·저울의 답이 같고 차트 11,142개 가운데 6개만 달랐다. 키움은 차트 79개, 타점 2개가 달랐고 보정 방식을 모른다)(TOP100·Stock·Picker 공통, `prices.py`가 맡음).
- 판단 기록은 `core/decisions/`, 바꾸면 이 표와 `consumers.json` `mode`를 같은 커밋에서.

## 5. 알린 곳 (12/3 05:15)
주문서 `core/orders/<앱>.md`(stock·seoks·picker·top100·paper·etf·hq)에 한 줄씩 + 비공개 우편함 seoks-ledger `mail/<앱>/out/2026-12-03-0515-새원천.md`.

| VIX 한 원천(12/12 석스님 "받아오는 곳 통일") | 공동 시세 풀 `^VIX`(야후 정산값, 16:15 ET + 5분 뒤) → CBOE 공식 종가가 오면 풀까지 고침 → 카드 `core/series/vix.json`(`core/data/vix.py`) | 최근 값·전날·변화·원천·기간구조·400일 | 앱은 직접 받지 않음 — 풀 아니면 vix.json. 규칙 원본 `core/data/VIX.md` | D-hq-2026-12-12-VIX |
