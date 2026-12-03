# 자료 지도 — 어디에 뭐가 있나

> 자동 생성 `core/tools/catalog.py` · 2026-12-03 18:50 KST · 손으로 고치지 않는다(원본 consumers.json·series/registry.json·runner/jobs.json·LEDGER.md·catalog_extra.json을 고치고 다시 돌림). 코드용 `core/data/catalog.json`.
> **새 기능·새 앱을 만들 때는 먼저 이 지도를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 없는 자료가 필요하면 전략실에 원천 요청**(허브 `core/signal/hq/inbox/`). 새 원천을 붙이는 순서는 `core/data/README.md` 맨 위.

## 요약 — 모두 94개
| 미국 가격 | 국내 가격 | ETF | 매크로·유동성 | 심리·포지션 | 원자재 | 사건 확률 | 실적·기업 | 뉴스·리포트 | 문화·콘텐츠 |
|---|---|---|---|---|---|---|---|---|---|
| 6 | 3 | 6 | 30 | 18 | 2 | 4 | 10 | 8 | 7 |

상태: 공식 25 · 그림자 54 · 표시 전용 10 · 막힘 5 — 공식 = 앱이 1순위로 씀 · 그림자 = 쌓고 비교만(점수·화면 밖) · 표시 전용 = 화면엔 보이나 점수 밖 · 막힘 = 지금 못 받음

### 오늘 새로 들어온 것
- `alpaca:us_daily` 풀 미국 종목 일봉(SIP raw) — 풀(야후) 같은 날 종가 0.3% 대조, 야후에 없는 날 = 대체 후보 — 미국 가격, 그림자
- `alpaca:us_live` 스냅샷 최근 체결(IEX) vs 풀 quote.json — 미국 가격, 그림자
- `kiwoom:kr_daily` 국내 일봉(수정주가) 최근 5봉 — 풀(야후·네이버)과 같은 날 종가 대조, 0.2% 넘으면 기록 — 국내 가격, 그림자
- `home_pc` RISE 2개 그날 보유(KB 사이트가 서버 IP 차단) — 꺼지면 WiseReport로 하루 늦게 — ETF, 공식
- `kiwoom:kr_etf_nav` Active ETF 53개 NAV·괴리율·추적오차(O-etf-6) — ETF, 공식
- `kiwoom:kr_etf_all` 국내 ETF 전체시세 — 종가·NAV·괴리(종가÷NAV−1)·추적오차·거래량 — ETF, 그림자
- `datagokr_etf:etf_fund_flow` 상장좌수 전일 대비 × NAV = 설정(+)·환매(−) 어림, 최근 5거래일 합 — ETF, 막힘
- `datagokr_etf:kr_etf_daily` 국내 ETF 전체 하루치 — 종가·NAV·상장좌수·순자산총액·거래량·기초지수명/종가 — ETF, 막힘
- `ecos:base_rate` 722Y001/M/0101000 한국은행 기준금리 — 매크로·유동성, 그림자
- `ecos:current_account` 301Y013/M/000000 경상수지(백만달러) — 매크로·유동성, 그림자
- `ecos:exports` 901Y118/M/T002 수출금액(통관, 천달러) — 매크로·유동성, 그림자
- `ecos:key100` KeyStatisticList 100대 통계지표 최신 값 — 매크로·유동성, 그림자
- `ecos:ktb10y` 817Y002/D/010210000 국고채 10년 — 매크로·유동성, 그림자
- `ecos:ktb3y` 817Y002/D/010200000 국고채 3년 — 매크로·유동성, 그림자
- `ecos:m2` 161Y005/M/BBHS00 M2(평잔, 계절조정) — 매크로·유동성, 그림자
- `ecos:usdkrw` 731Y001/D/0000001 원/달러 매매기준율 — 매크로·유동성, 그림자
- `macro_free:tga_daily` TGA 닫는 잔고 일별(10억 달러, 2015~). FRED WTREGEN(주간, 목~수 7일 평균에 가까움)보다 며칠 빠름 — 매크로·유동성, 그림자
- `macro_more:us_mmf` 표시 전용. 봇 차단(12/3 시험 403) — 막히면 빈 채로 — 매크로·유동성, 그림자
- `macro_more:us_ratios` HYG÷IEF·구리÷금, M11·M12(60일 변화율) — 매크로·유동성, 그림자
- `macro_us:us_infl` 5년 기대인플레·5년 뒤 5년 기대인플레·10년 실질금리 — 표시 전용 — 매크로·유동성, 표시 전용
- `macro_us:us_liq` 은행 지준(13주 변화)·역레포·상설레포 사용액·ECB+BOJ 자산 달러 합 — 표시 전용 — 매크로·유동성, 표시 전용
- `macro_us:us_macro_board` 매크로 보조판 카드 16장 — Wind 유동성 탭·Bridge·brief.py '매크로_보조' — 매크로·유동성, 표시 전용
- `macro_us:us_nowcast` 애틀랜타 연준 GDPNow·4주 변화(같은 분기끼리) — 표시 전용(12/3 시험 M3 방향 통과, 풍향계 개선은 한쪽만) — 매크로·유동성, 표시 전용
- `macro_us:us_treasury` 재무부 4주 순발행(대중 보유 국가부채 20영업일 변화)·최근 쿠폰채 입찰 응찰률·최고 금리(테일은 공개 원천 없음) — 표시 전용 — 매크로·유동성, 표시 전용
- `kiwoom:kr_flow` 업종별 투자자 순매수(억원)·외국인/기관 매매 상위 — 심리·포지션, 그림자
- `kiwoom:us_rank` 미국 신고가/신저가·(시총·거래대금 상위는 api-id 확인 뒤) — 심리·포지션, 그림자
- `macro_free:vix_term` VIX 기간 구조(VIX/VIX3M) — 심리·포지션, 그림자
- `macro_more:aaii` 봇 차단(12/3 시험 403) — 손 입력 그대로, 열리면 자동 — 심리·포지션, 그림자
- `macro_more:kr_flow_daily` 코스피·코스닥 외국인·기관·개인·연기금 순매수(억원) — M13·Paper 한국면·Bridge 한국 판단(토스 그림자 '국내 신용÷예탁'과 대조) — 심리·포지션, 그림자
- `macro_more:us_breadth` 200일선·50일선 위 비율, 등락선, 52주 신고가−신저가, M10(200일선 위 비율 60일 변화). 지금 구성 종목 기준(생존 편향) — 심리·포지션, 그림자
- `macro_more:us_cboe` 풋콜 전체·주식·지수·SPX·VIX·ETP(오늘부터 쌓임), SKEW(2023~) — 풍향계 손 입력 pc 자동화(손 입력은 대조용) — 심리·포지션, 그림자
- `macro_more:us_margin` 증거금 계좌 차변 잔고(2018~) — 풍향계 손 입력 margin 자동화(손 입력은 대조용) — 심리·포지션, 그림자
- `macro_more:us_short` 공매도 거래 비중 시장 전체·TOP100 종목(최근 120거래일) — 심리·포지션, 그림자
- `macro_us:us_cot` 레버리지 펀드·자산운용사 순포지션 %(미결제약정 대비)·3년 위치, 매주 금 공개 — 표시 전용 — 심리·포지션, 표시 전용
- `macro_us:us_vol` 채권 변동성 MOVE, VIX 기간구조 9일÷3개월·VIX÷3개월 — 표시 전용(12/3 시험 M1·M2 탈락: 미리 정한 부호와 반대로 강함) — 심리·포지션, 표시 전용
- `eia` WCESTUS1 원유 상업 재고(SPR 제외, 천 배럴) · WCSSTUS1 전략비축유 · WGTSTUS1 휘발유 재고 · WDISTUS1 정제유 재고 · WCRFPUS2 미국 원유 생산(천 배럴/일) · WPUL… — 원자재, 표시 전용
- `macro_cmdty` 야후 CL=F·BZ=F·NG=F·GC=F·SI=F·HG=F·DBC·DBA·BDRY, 금/은·브렌트−WTI, CFTC 분해 보고서 원유·금·구리 관리 자금 순포지션 %·3년 백분위, 후보 M14~M16 값(12/3 … — 원자재, 표시 전용
- `macro_free:event_odds` 다음 FOMC 결정·미국 경기침체(올해·내년)·CPI 전월비·전년비 확률, 두 곳 10%p 넘게 다르면 flags. 정치·선거·스포츠 안 받음 — 사건 확률, 그림자
- `macro_us:odds` 사건 확률판 — 다음·그다음 FOMC·인하 횟수·침체·CPI·실업률·고용·GDP·유가·호르무즈·이란·러우·대만, 24시간 2만 달러 미만 뺌, 현재·1일·1주 전, 두 곳 나란히 — Bridge '사건 확률판'·b… — 사건 확률, 표시 전용
- `finnhub:earnings_cal` 미국 실적 발표 일정 오늘~+14일(장 전·장 뒤, EPS·매출 예상과 실제) — 실적·기업, 그림자
- `finnhub:insider` TOP100 내부자 거래 최근 90일(장내 매수·매도 건수·주식 수·금액, 최근 5건) — 실적·기업, 그림자
- `finnhub:reco` TOP100 애널리스트 추천 추세(강력매수~강력매도 인원, 최근 4달) — 실적·기업, 그림자
- `alpaca:news` 뉴스 → 사건 장부 kind alpaca_news(비공개 그림자) — 뉴스·리포트, 그림자
- `kobis:audience` 영화별 극장 누적 관객 — 2004~ 주간 10위 장부(snap/kobis/weekly_archive.json)에서 최댓값·최고 순위·10위 주 수 → snap/kobis/audience.json — 문화·콘텐츠, 공식
- `kobis:titles` 단골 책방 영화 후보 → movieCd·대표 국적·개봉일·누적 관객 — 문화·콘텐츠, 공식
- `kobis:weekly` 주간 박스오피스(weekGb=0) 최근 4주 — 순위·영화명·movieCd·개봉일·주간/누적 관객·한국/외국 — 문화·콘텐츠, 공식
- `tmdb:buzz` 작품마다 kobis_audience(극장 누적 관객, KOBIS 장부) · naver_blog(네이버 블로그 후기 글 수 — 입소문 크기) — 문화·콘텐츠, 공식
- `tmdb:pool` 장르 풀 — 국내/해외 × 영화/드라마 × TMDB 장르 23종마다 투표 수 상위 30 + 최근 2년 인기 15(Kids·Reality·Talk·News·Soap 뺌, 12/3 단골 편지) — 문화·콘텐츠, 공식
- `tmdb:titles` 단골 책방 영상 후보(seoks-ledger docs/dangol/video_titles.json)마다 TMDB id·평점·투표 수·인기도·장르·한국 정액제 볼 곳 — 문화·콘텐츠, 공식
- `tmdb:trending` 이번 주 인기 영화·드라마 — trending/week 각 40 + discover(watch_region=KR, 정액제) 각 40 — 문화·콘텐츠, 공식

### 막힌 것과 대안
- `datagokr_etf:etf_fund_flow` 상장좌수 전일 대비 × NAV = 설정(+)·환매(−) 어림, 최근 5거래일 합 → 키 DATA_GO_KR_KEY 안 통함(승인 반영 대기 등 — core/ops/keyhealth.json) · 그동안: T+1 — 기준일 다음 영업일 13시 뒤 올라옴. 당일 판단은 키움(kr_etf_nav·kr_etf_all), 하루 늦은 정답 확인·긴 역사는 이 원천
- `datagokr_etf:kr_etf_daily` 국내 ETF 전체 하루치 — 종가·NAV·상장좌수·순자산총액·거래량·기초지수명/종가 → 키 DATA_GO_KR_KEY 안 통함(승인 반영 대기 등 — core/ops/keyhealth.json) · 그동안: T+1 — 기준일 다음 영업일 13시 뒤 올라옴. 당일 판단은 키움(kr_etf_nav·kr_etf_all), 하루 늦은 정답 확인·긴 역사는 이 원천
- `macro_more:edgar_form4` edgar_form4 — Finnhub 내부자 거래가 12/3 무료로 됨 → Finnhub 내부자 거래가 12/3 무료로 됨(fh-weekly) — EDGAR Form 4는 Finnhub가 막히면
- `macro_more:eps_revision` eps_revision — Finnhub /stock/eps-estimate는 유료 → Finnhub /stock/eps-estimate는 유료 — 무료 대안 없음
- `macro_more:kr_credit_deposit` kr_credit_deposit — 키움 신용잔고·고객예탁금 TR은 규격 확인 전 → 키움 신용잔고·고객예탁금 TR은 규격 확인 전(추측으로 TR을 더하지 않음)

### 늦은 것(⚠ — 작업 간격 + 3시간 넘게 안 바뀜)
- `ledger:feed-blogs` 선생님 이웃 네이버 블로그 6곳 공개 RSS → 사건 blog(비공개, 등급 C + metrics.tier neighbor_blog·weight 1.2, 제목·링크·시각·RSS 요약만, 종목 키 태그). 검색 AP… — 마지막 2026-12-03 08:11
- `ledger:feed-reports` 드라이브 경제 리포트함 → 사건 report(비공개, A·B) — 마지막 2026-12-02 16:02

### 키가 필요한데 안 통하거나 확인 기록 없는 것(이름만)
- 안 통함: DATA_GO_KR_KEY
- 확인 기록 없음(keyhealth·시험 결과에 아직 없음 — 첫 실행 뒤 채워짐): KOBIS_API_KEY, NAVER_CLIENT_ID, NAVER_CLIENT_SECRET, TG_API_HASH, TG_API_ID, TMDB_API_KEY

## 읽는 법 세 가지
- 시세: `import sys; sys.path.insert(0, '<허브>/core/data'); import prices` → `prices.get_daily(['SPY'])`, `prices.get_quote(['SPY'])` (규칙 `PRICES.md`)
- 지표·사건·일정(서버 장부): `import ledger` → `ledger.get_series(['fred:DGS10'])`, `ledger.get_events(kinds=['report'])`, `ledger.get_calendar(7)` (규칙 `LEDGER.md`)
- 허브 JSON(`core/series/*.json`·`core/data/*.json` 등): 서버·허브 작업본은 파일 그대로, 클라우드는 `https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/<경로>`. 토스·한투는 `core/toss/read.py load('<종류>')`만.

## 미국 가격 (6)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `pool:live` 장중 지금 가격(공동 시세 풀 quote.json)<br>종목 131/131 | 공식 | 야후(공동 시세 풀) | 미국 장중 5분마다 | 서버 /srv/seoks/data/prices/quote.json | core/data/prices.py get_quote(['SPY'], max_age_min=10) | Seok's Picker, TOP100 | 2026-12-03 06:09 |
| `pool:us_daily` 미국 일봉(공동 시세 풀 — 분할 반영 OHLC·조정가, 1985~)<br>종목 2018개(앱별 picker 544, stock 1613, top100 126, bridge 16, paper 25, wind 17) · 규칙 core/data/PRICES.md | 공식 | 야후·네이버(공동 시세 풀) | 06:12·06:26 예비(묵은 것만)·07:40 예비(묵은 것만) | 서버 /srv/seoks/data/prices/bars/<종목>.csv · 요약 core/data/prices/status.json | core/data/prices.py get_daily(['SPY'], since='2020-01-01') | Seok's Bridge·그림자, Paper·SEOKONOMY·그림자, Seok's Picker·그림자, Seok's Stock·그림자, TOP100·그림자, 증시 풍향계·그림자 | 2026-12-03 07:40 |
| `alpaca:us_daily` 풀 미국 종목 일봉(SIP raw) — 풀(야후) 같은 날 종가 0.3% 대조, 야후에 없는 날 = 대체 후보 | 그림자 | 알파카 시세 data API(data.alpaca.markets, 무료 Paper 계정 키, 조회 전용) (ALPACA_API_KEY_ID, ALPACA_API_SECRET) | 화~토 07:52 | core/data/alpaca/status.json · 서버 /srv/seoks/data/alpaca/<날짜>/us_daily.json·us_shadow.json·live.jsonl (90일) | json core/data/alpaca/status.json · 코드 core/data/alpaca.py | 지휘 본부, TOP100 | 2026-12-03 07:54 |
| `alpaca:us_live` 스냅샷 최근 체결(IEX) vs 풀 quote.json | 그림자 | 알파카 시세 data API(data.alpaca.markets, 무료 Paper 계정 키, 조회 전용) (ALPACA_API_KEY_ID, ALPACA_API_SECRET) | 화~토 00:35·02:35·04:35 | core/data/alpaca/status.json · 서버 /srv/seoks/data/alpaca/<날짜>/us_daily.json·us_shadow.json·live.jsonl (90일) | json core/data/alpaca/status.json · 코드 core/data/alpaca.py | 지휘 본부 | 2026-12-03 07:54 |
| `toss:us_daily` 토스 미국 일봉(수정주가 최근 5개)·종가 대조<br>야후 종가 교차 확인·실패 종목 보충. 공개에는 계산 결과만, 출처 '토스증권' | 그림자 | 토스증권 (TOSS_CLIENT_ID, TOSS_CLIENT_SECRET) | 화~토 06:07·06:20·07:05 | 서버 /srv/seoks/share/toss/latest/us_daily.json · 비공개 seoks-ledger snap/toss/latest/us_daily.json | core/toss/read.py close_map('us_daily') | Seok's Picker, Seok's Stock, TOP100, Seok's Bridge | - ? |
| `toss:us_live` 토스 미국 장중 현재가(웹소켓 실시간 포함) | 그림자 | 토스증권 (TOSS_CLIENT_ID, TOSS_CLIENT_SECRET) | 평일 5분마다(22~23시)·22:00·22:30·23:00·23:30 / 화~토 30분마다(00~05시)·5분마다(00~06시) | 서버 공유 폴더에만(커밋 안 함) | core/toss/read.py live_map() · price_map('us_live', max_age_h=1) | Seok's Picker, TOP100 | - ? |

## 국내 가격 (3)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `pool:kr_daily` 국내 일봉(공동 시세 풀 — 코스피·코스닥·국내 ETF)<br>종목 2018개(앱별 picker 544, stock 1613, top100 126, bridge 16, paper 25, wind 17) · 규칙 core/data/PRICES.md | 공식 | 야후·네이버(공동 시세 풀) | 16:40·17:20 예비(묵은 것만) | 서버 /srv/seoks/data/prices/bars/<종목>.csv · 요약 core/data/prices/status.json | core/data/prices.py get_daily(['SPY'], since='2020-01-01') | Seok's Bridge·그림자, Paper·SEOKONOMY·그림자, Seok's Picker·그림자, Seok's Stock·그림자, TOP100·그림자, 증시 풍향계·그림자 | 2026-12-03 17:21 |
| `kiwoom:kr_daily` 국내 일봉(수정주가) 최근 5봉 — 풀(야후·네이버)과 같은 날 종가 대조, 0.2% 넘으면 기록<br>ka10081 | 그림자 | 키움증권 REST API(조회 전용, 실전, 서버 IP 3.34.169.45) (KIWOOM_APP_KEY, KIWOOM_APP_SECRET) | 평일 16:40·17:20 | core/data/kiwoom/status.json · 서버 /srv/seoks/data/kiwoom/<날짜>/*.json (90일, 그 뒤 드라이브 AI/원장 보관/금융/<YYYY>/<MM>/kiwoo… | json core/data/kiwoom/status.json · 코드 core/data/kiwoom.py (호출기·정리) · core/data/kiwoom_trs.json (미… | 시세 풀(국내 일봉) | 2026-12-03 17:26 |
| `toss:kr_index` 토스 코스피·코스닥·국채 2~30년·랭킹·환율(kr_index·kr_rank·fx) | 그림자 | 토스증권 (TOSS_CLIENT_ID, TOSS_CLIENT_SECRET) | 평일 15:45·16:20 | 비공개 seoks-ledger snap/toss/latest/{kr_index,kr_rank,fx}.json | core/toss/read.py load('kr_index') · load('fx') | 증시 풍향계, Seok's Bridge, Paper·SEOKONOMY | - ? |

## ETF (6)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `etf:board` Active ETF 판(액티브 ETF 미국 주식 보유 변화·자금 흐름·괴리) | 공식 | 운용사 홈페이지·WiseReport·키움·공공데이터 | 평일 18:30·18:50·20:10·20:45·21:40 / 화~토 03:30·03:50 | core/etf/board.json · 비공개 seoks-ledger snap/etf/us_changes/<발행일>.json | json core/etf/board.json | Seok's Bridge, Paper·SEOKONOMY | 2026-12-03 05:58 |
| `home_pc` RISE 2개 그날 보유(KB 사이트가 서버 IP 차단) — 꺼지면 WiseReport로 하루 늦게 | 공식 | 선생님 집 컴퓨터(내장 브라우저 예약 08:10·19:10) |  | seoks-ledger snap/etf/home/RISE-<날짜>.json(비공개) |  | Active ETF | - |
| `kiwoom:kr_etf_nav` Active ETF 53개 NAV·괴리율·추적오차(O-etf-6)<br>ka40003 | 공식 | 키움증권 REST API(조회 전용, 실전, 서버 IP 3.34.169.45) (KIWOOM_APP_KEY, KIWOOM_APP_SECRET) | 평일 16:25·18:05 | core/etf/nav.json · 서버 /srv/seoks/data/kiwoom/<날짜>/*.json (90일, 그 뒤 드라이브 AI/원장 보관/금융/<YYYY>/<MM>/kiwoo… | json core/etf/nav.json · 코드 core/data/kiwoom.py (호출기·정리) · core/data/kiwoom_trs.json (미… | Active ETF | 2026-12-03 16:25 |
| `kiwoom:kr_etf_all` 국내 ETF 전체시세 — 종가·NAV·괴리(종가÷NAV−1)·추적오차·거래량<br>ka40004 | 그림자 | 키움증권 REST API(조회 전용, 실전, 서버 IP 3.34.169.45) (KIWOOM_APP_KEY, KIWOOM_APP_SECRET) | 평일 16:30 | core/data/kiwoom/kr_etf.json · 서버 /srv/seoks/data/kiwoom/<날짜>/*.json (90일, 그 뒤 드라이브 AI/원장 보관/금융/<YYYY>/<MM>/kiwoo… | json core/data/kiwoom/kr_etf.json · 코드 core/data/kiwoom.py (호출기·정리) · core/data/kiwoom_trs.json (미… | Active ETF, Seok's Bridge, Seok's Stock | 2026-12-03 17:26 |
| `datagokr_etf:etf_fund_flow` 상장좌수 전일 대비 × NAV = 설정(+)·환매(−) 어림, 최근 5거래일 합 | 막힘 — 키 DATA_GO_KR_KEY 안 통함(승인 반영 대기 등 — core/ops/keyhealth.json) · 그동안: T+1 — 기준일 다음 영업일 13시 뒤 올라옴. 당일 판단은 키움(kr_etf_nav·kr_etf_all), 하루 늦은 정답 확인·긴 역사는 이 원천 | 공공데이터포털 금융위원회_증권상품시세정보(data.go.kr 15094806 — ETF·ETN·ELW, O-hq-증권상품시세 2026-12-0… (DATA_GO_KR_KEY) | 평일 14:10·17:10 | core/data/krx_etf/status.json · 서버 /srv/seoks/data/krx_etf/<기준일>.json (전체 ETF 하루치 한 줄 JSON, 90일, 그 뒤 드라이브 AI/원장 보관… | json core/data/krx_etf/status.json · 코드 core/data/feed_krx_etf.py (probe·daily) | Active ETF·그림자 | - ? |
| `datagokr_etf:kr_etf_daily` 국내 ETF 전체 하루치 — 종가·NAV·상장좌수·순자산총액·거래량·기초지수명/종가 | 막힘 — 키 DATA_GO_KR_KEY 안 통함(승인 반영 대기 등 — core/ops/keyhealth.json) · 그동안: T+1 — 기준일 다음 영업일 13시 뒤 올라옴. 당일 판단은 키움(kr_etf_nav·kr_etf_all), 하루 늦은 정답 확인·긴 역사는 이 원천 | 공공데이터포털 금융위원회_증권상품시세정보(data.go.kr 15094806 — ETF·ETN·ELW, O-hq-증권상품시세 2026-12-0… (DATA_GO_KR_KEY) | 평일 14:10·17:10 | core/data/krx_etf/status.json · 서버 /srv/seoks/data/krx_etf/<기준일>.json (전체 ETF 하루치 한 줄 JSON, 90일, 그 뒤 드라이브 AI/원장 보관… | json core/data/krx_etf/status.json · 코드 core/data/feed_krx_etf.py (probe·daily) | 지휘 본부·그림자, Seok's Stock·공식 | - ? |

## 매크로·유동성 (30)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `ecos:base_rate` 722Y001/M/0101000 한국은행 기준금리 | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_base_rate.json | json core/series/ecos_base_rate.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_base_rate.json) · 코드 core/data/feed_ecos.py | Seok's Bridge, Paper·SEOKONOMY, Seok's Stock | 2026-12-03 18:20 |
| `ecos:current_account` 301Y013/M/000000 경상수지(백만달러) | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_current_account.json | json core/series/ecos_current_account.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_current_account.json) · 코드 core/data/feed_ecos.py | Seok's Bridge | 2026-12-03 18:20 |
| `ecos:exports` 901Y118/M/T002 수출금액(통관, 천달러) | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_exports.json | json core/series/ecos_exports.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_exports.json) · 코드 core/data/feed_ecos.py | Seok's Bridge | 2026-12-03 18:20 |
| `ecos:key100` KeyStatisticList 100대 통계지표 최신 값 | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_key100.json | json core/series/ecos_key100.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_key100.json) · 코드 core/data/feed_ecos.py | Paper·SEOKONOMY | 2026-12-03 18:20 |
| `ecos:ktb10y` 817Y002/D/010210000 국고채 10년 | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_ktb10y.json | json core/series/ecos_ktb10y.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_ktb10y.json) · 코드 core/data/feed_ecos.py | Seok's Bridge, Paper·SEOKONOMY, Seok's Stock | 2026-12-03 18:20 |
| `ecos:ktb3y` 817Y002/D/010200000 국고채 3년 | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_ktb3y.json | json core/series/ecos_ktb3y.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_ktb3y.json) · 코드 core/data/feed_ecos.py | Seok's Bridge, Paper·SEOKONOMY, Seok's Stock | 2026-12-03 18:20 |
| `ecos:m2` 161Y005/M/BBHS00 M2(평잔, 계절조정) | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_m2.json | json core/series/ecos_m2.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_m2.json) · 코드 core/data/feed_ecos.py | - | 2026-12-03 18:20 |
| `ecos:usdkrw` 731Y001/D/0000001 원/달러 매매기준율 | 그림자 | 한국은행 ECOS 경제통계(ecos.bok.or.kr, 무료 인증키, 조회 전용) (ECOS_API_KEY) | 평일 18:20 | core/series/ecos_usdkrw.json | json core/series/ecos_usdkrw.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/ecos_usdkrw.json) · 코드 core/data/feed_ecos.py | Seok's Bridge, Paper·SEOKONOMY, Seok's Stock | 2026-12-03 18:20 |
| `fred:BAMLH0A0HYM2` 하이일드 스프레드 (fred:BAMLH0A0HYM2)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:BAMLH0A0HYM2']) | - | 2026-12-02 16:00 |
| `fred:CPIAUCSL` 소비자물가(CPI) (fred:CPIAUCSL)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:CPIAUCSL']) | - | 2026-12-02 16:00 |
| `fred:DFF` 연방기금 실효금리 (fred:DFF)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:DFF']) | - | 2026-12-02 16:00 |
| `fred:DGS10` 미 10년물 금리 (fred:DGS10)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:DGS10']) | - | 2026-12-02 16:00 |
| `fred:DGS2` 미 2년물 금리 (fred:DGS2)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:DGS2']) | - | 2026-12-02 16:00 |
| `fred:DTWEXBGS` 달러 지수(광의) (fred:DTWEXBGS)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:DTWEXBGS']) | - | 2026-12-02 16:00 |
| `fred:ICSA` 신규 실업수당 청구 (fred:ICSA)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:ICSA']) | - | 2026-12-02 16:00 |
| `fred:RRPONTSYD` 역레포 잔액 (fred:RRPONTSYD)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:RRPONTSYD']) | - | 2026-12-02 16:00 |
| `fred:T10Y2Y` 10년−2년 (fred:T10Y2Y)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:T10Y2Y']) | - | 2026-12-02 16:00 |
| `fred:T10Y3M` 10년−3개월 (fred:T10Y3M)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:T10Y3M']) | - | 2026-12-02 16:00 |
| `fred:UNRATE` 실업률 (fred:UNRATE)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:UNRATE']) | - | 2026-12-02 16:00 |
| `fred:VIXCLS` VIX (fred:VIXCLS)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:VIXCLS']) | - | 2026-12-02 16:00 |
| `fred:WALCL` 연준 총자산 (fred:WALCL)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:WALCL']) | - | 2026-12-02 16:00 |
| `fred:WTREGEN` 재무부 일반계정(TGA) (fred:WTREGEN)<br>단계 관찰 · 원천 주기 | 그림자 | FRED(세인트루이스 연준) (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/series/fred_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['fred:WTREGEN']) | - | 2026-12-02 16:00 |
| `macro_free:tga_daily` TGA 닫는 잔고 일별(10억 달러, 2015~). FRED WTREGEN(주간, 목~수 7일 평균에 가까움)보다 며칠 빠름<br>미국 재무부 FiscalData DTS operating_cash_balance(키 없음) | 그림자 | 가입·키 없는 무료 원천 3개(O-hq-무료원천3, 2026-12-03) | 화~토 06:40·19:40 | core/series/tga_daily.json · 서버 /srv/seoks/data/macro/{tga,odds}/<날짜>/ (90일) | json core/series/tga_daily.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/tga_daily.json) · 코드 core/data/macro_free.py (tga·odds) · VIX 기간 구조는 풀(pool.py) … | 증시 풍향계, Seok's Bridge | 2026-12-03 06:46 |
| `macro_more:us_mmf` 표시 전용. 봇 차단(12/3 시험 403) — 막히면 빈 채로<br>ICI 주간 MMF | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 금 10:10 | core/series/us_mmf.json | json core/series/us_mmf.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_mmf.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | - | 2026-12-03 09:41 |
| `macro_more:us_ratios` HYG÷IEF·구리÷금, M11·M12(60일 변화율)<br>풀 HYG·IEF(수정종가)·HG=F·GC=F | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 화~토 06:36·07:50 | core/series/us_ratios.json | json core/series/us_ratios.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_ratios.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | 증시 풍향계, Seok's Bridge | 2026-12-03 07:51 |
| `macro_us:us_infl` 5년 기대인플레·5년 뒤 5년 기대인플레·10년 실질금리 — 표시 전용<br>FRED T5YIE·T5YIFR·DFII10 | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_infl.json | json core/series/us_infl.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_infl.json) · 코드 core/data/macro_us.py (series·odds) | 증시 풍향계 | 2026-12-03 18:32 |
| `macro_us:us_liq` 은행 지준(13주 변화)·역레포·상설레포 사용액·ECB+BOJ 자산 달러 합 — 표시 전용<br>FRED WRESBAL·RRPONTSYD·ECBASSETSW·JPNASSETS·DEXUSEU·DEXJPUS + 뉴욕 연준 Markets API… | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_liq.json | json core/series/us_liq.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_liq.json) · 코드 core/data/macro_us.py (series·odds) | 증시 풍향계 | 2026-12-03 18:32 |
| `macro_us:us_macro_board` 매크로 보조판 카드 16장 — Wind 유동성 탭·Bridge·brief.py '매크로_보조'<br>위 여섯 묶음 + us_cmdty·tga_daily 요약 | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_macro_board.json | json core/series/us_macro_board.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_macro_board.json) · 코드 core/data/macro_us.py (series·odds) | 증시 풍향계, Seok's Bridge, Paper·SEOKONOMY | 2026-12-03 18:32 |
| `macro_us:us_nowcast` 애틀랜타 연준 GDPNow·4주 변화(같은 분기끼리) — 표시 전용(12/3 시험 M3 방향 통과, 풍향계 개선은 한쪽만)<br>FRED GDPNOW(+ 매 회차 찍어 둔 판, 2026-08~ ALFRED로 채움) | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_nowcast.json | json core/series/us_nowcast.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_nowcast.json) · 코드 core/data/macro_us.py (series·odds) | 증시 풍향계 | 2026-12-03 18:32 |
| `macro_us:us_treasury` 재무부 4주 순발행(대중 보유 국가부채 20영업일 변화)·최근 쿠폰채 입찰 응찰률·최고 금리(테일은 공개 원천 없음) — 표시 전용<br>재무부 FiscalData Debt to the Penny + TreasuryDirect 입찰 | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_treasury.json | json core/series/us_treasury.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_treasury.json) · 코드 core/data/macro_us.py (series·odds) | 증시 풍향계 | 2026-12-03 18:32 |

## 심리·포지션 (18)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `kis:kr` 한국투자증권 국내 신용÷예탁·펀드·전망(kr_funds·kr_view) | 그림자 | 한국투자증권 (KIS_APP_KEY, KIS_APP_SECRET) | 평일 15:50·18:45 / 화~토 07:15 | 비공개 seoks-ledger snap/kis/latest/<종류>.json | core/toss/read.py load('kr_funds', src='kis') | 증시 풍향계, Paper·SEOKONOMY | - ? |
| `kis:us` 한국투자증권 미국 신고가·수급·뉴스(us_breadth·us_flow·us_news)<br>거래소당 100개 한도 — summary.capped면 '일부' | 그림자 | 한국투자증권 (KIS_APP_KEY, KIS_APP_SECRET) | 화~토 06:25·06:28·07:10 / 매일 18:35 | 비공개 seoks-ledger snap/kis/latest/<종류>.json | core/toss/read.py load('us_breadth', src='kis') | 증시 풍향계, 구루 13F, TOP100 | - ? |
| `kiwoom:kr_flow` 업종별 투자자 순매수(억원)·외국인/기관 매매 상위<br>ka10051·ka90009 | 그림자 | 키움증권 REST API(조회 전용, 실전, 서버 IP 3.34.169.45) (KIWOOM_APP_KEY, KIWOOM_APP_SECRET) | 평일 16:30 | core/data/kiwoom/kr_flow.json · 서버 /srv/seoks/data/kiwoom/<날짜>/*.json (90일, 그 뒤 드라이브 AI/원장 보관/금융/<YYYY>/<MM>/kiwoo… | json core/data/kiwoom/kr_flow.json · 코드 core/data/kiwoom.py (호출기·정리) · core/data/kiwoom_trs.json (미… | Paper·SEOKONOMY, Seok's Bridge | 2026-12-03 17:26 |
| `kiwoom:us_rank` 미국 신고가/신저가·(시총·거래대금 상위는 api-id 확인 뒤)<br>usa24101 외(규격 확인 중) | 그림자 | 키움증권 REST API(조회 전용, 실전, 서버 IP 3.34.169.45) (KIWOOM_APP_KEY, KIWOOM_APP_SECRET) | 화~토 06:20 | core/data/kiwoom/us.json · 서버 /srv/seoks/data/kiwoom/<날짜>/*.json (90일, 그 뒤 드라이브 AI/원장 보관/금융/<YYYY>/<MM>/kiwoo… | json core/data/kiwoom/us.json · 코드 core/data/kiwoom.py (호출기·정리) · core/data/kiwoom_trs.json (미… | Seok's Picker, 증시 풍향계 | 2026-12-03 06:37 |
| `macro_free:vix_term` VIX 기간 구조(VIX/VIX3M)<br>야후(풀) | 그림자 | 가입·키 없는 무료 원천 3개(O-hq-무료원천3, 2026-12-03) | 화~토 06:12·06:26·07:40 | core/data/macro_free/status.json · 서버 /srv/seoks/data/macro/{tga,odds}/<날짜>/ (90일) | core/data/prices.py get_daily(['^VIX3M']) · 코드 core/data/macro_free.py (tga·odds) · VIX 기간 구조는 풀(pool.py) … | 증시 풍향계 | 2026-12-03 18:45 |
| `macro_more:aaii` 봇 차단(12/3 시험 403) — 손 입력 그대로, 열리면 자동<br>aaii.com sentiment.xls | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 금 10:10 | core/data/macro_more/status.json | json core/series/us_breadth.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_breadth.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | - | 2026-12-03 09:41 |
| `macro_more:kr_flow_daily` 코스피·코스닥 외국인·기관·개인·연기금 순매수(억원) — M13·Paper 한국면·Bridge 한국 판단(토스 그림자 '국내 신용÷예탁'과 대조)<br>키움 ka10051 종합 줄 | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 평일 16:30 | core/series/kr_flow_daily.json | json core/series/kr_flow_daily.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/kr_flow_daily.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | Paper·SEOKONOMY, Seok's Bridge | 2026-12-03 10:05 |
| `macro_more:us_breadth` 200일선·50일선 위 비율, 등락선, 52주 신고가−신저가, M10(200일선 위 비율 60일 변화). 지금 구성 종목 기준(생존 편향)<br>공동 시세 풀 일봉(S&P500 chart/db/universe.json, 나스닥100 nasdaq.com 목록 중 풀에 있는 것) | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 화~토 06:36·07:50 | core/series/us_breadth.json | json core/series/us_breadth.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_breadth.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | 증시 풍향계, Paper·SEOKONOMY, Seok's Bridge | 2026-12-03 07:51 |
| `macro_more:us_cboe` 풋콜 전체·주식·지수·SPX·VIX·ETP(오늘부터 쌓임), SKEW(2023~) — 풍향계 손 입력 pc 자동화(손 입력은 대조용)<br>CBOE cdn 일별 옵션 통계(Origin 머리 필요)·SKEW_History.csv | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 화~토 06:36·07:50 | core/series/us_cboe.json | json core/series/us_cboe.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_cboe.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | 증시 풍향계 | 2026-12-03 07:51 |
| `macro_more:us_margin` 증거금 계좌 차변 잔고(2018~) — 풍향계 손 입력 margin 자동화(손 입력은 대조용)<br>FINRA 신용잔고 월간 엑셀 | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 금 10:10 | core/series/us_margin.json | json core/series/us_margin.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_margin.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | 증시 풍향계 | 2026-12-03 05:42 |
| `macro_more:us_short` 공매도 거래 비중 시장 전체·TOP100 종목(최근 120거래일)<br>FINRA Reg SHO 일별 CNMSshvol | 그림자 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) | 화~토 09:15·21:15 | core/series/us_short.json | json core/series/us_short.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_short.json) · 코드 core/data/macro_more.py (breadth·ratios·cboe·short·margin·a… | TOP100 | 2026-12-03 09:41 |
| `toss:kr_flow` 토스 코스피·코스닥 투자자별 매수·매도 대금(최근 5일) | 그림자 | 토스증권 (TOSS_CLIENT_ID, TOSS_CLIENT_SECRET) | 평일 18:30·20:40 | 비공개 seoks-ledger snap/toss/latest/kr_flow.json | core/toss/read.py load('kr_flow') | 증시 풍향계, Seok's Bridge, Paper·SEOKONOMY | - ? |
| `toss:us_rank` 토스 고객 거래대금 상위·급등락 수(서학개미 관심) | 그림자 | 토스증권 (TOSS_CLIENT_ID, TOSS_CLIENT_SECRET) | 화~토 06:07·06:20·07:05 | 비공개 seoks-ledger snap/toss/latest/us_rank.json | core/toss/read.py load('us_rank') | Paper·SEOKONOMY, 증시 풍향계, Seok's Bridge, 구루 13F | - ? |
| `macro_us:us_cot` 레버리지 펀드·자산운용사 순포지션 %(미결제약정 대비)·3년 위치, 매주 금 공개 — 표시 전용<br>CFTC TFF 공개 API(gpe5-46if) 13874A·209742·043602·098662 | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_cot.json | json core/series/us_cot.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_cot.json) · 코드 core/data/macro_us.py (series·odds) | 증시 풍향계 | 2026-12-03 18:32 |
| `macro_us:us_vol` 채권 변동성 MOVE, VIX 기간구조 9일÷3개월·VIX÷3개월 — 표시 전용(12/3 시험 M1·M2 탈락: 미리 정한 부호와 반대로 강함)<br>야후 ^MOVE·^VIX9D·^VIX·^VIX3M·^VIX6M(풀이 최신이면 풀) | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_vol.json | json core/series/us_vol.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_vol.json) · 코드 core/data/macro_us.py (series·odds) | 증시 풍향계 | 2026-12-03 18:32 |
| `macro_more:edgar_form4` edgar_form4 — Finnhub 내부자 거래가 12/3 무료로 됨 | 막힘 — Finnhub 내부자 거래가 12/3 무료로 됨(fh-weekly) — EDGAR Form 4는 Finnhub가 막히면 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) |  |  |  | - | - |
| `macro_more:eps_revision` eps_revision — Finnhub /stock/eps-estimate는 유료 | 막힘 — Finnhub /stock/eps-estimate는 유료 — 무료 대안 없음 | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) |  |  |  | - | - |
| `macro_more:kr_credit_deposit` kr_credit_deposit — 키움 신용잔고·고객예탁금 TR은 규격 확인 전 | 막힘 — 키움 신용잔고·고객예탁금 TR은 규격 확인 전(추측으로 TR을 더하지 않음) | 시장 내부 무료 자료(O-hq-핵심매크로-보탬, 2026-12-03) |  |  |  | - | - |

## 원자재 (2)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `eia` WCESTUS1 원유 상업 재고(SPR 제외, 천 배럴) · WCSSTUS1 전략비축유 · WGTSTUS1 휘발유 재고 · WDISTUS1 정제유 재고 · WCRFPUS2 미국 원유 생산(천 배럴/일) · WPUL… | 표시 전용 | 미국 에너지정보청 EIA 주간 석유 현황(api.eia.gov v2, 무료 키, 조회 전용) (EIA_API_KEY) | 목 06:05·10:05·14:05·21:05 / 금 06:05·14:05 | core/series/us_eia.json | json core/series/us_eia.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_eia.json) · 코드 core/data/feed_eia.py · 시험 core/runner/probe_keys.py --only… | 증시 풍향계, Paper·SEOKONOMY, Seok's Bridge | 2026-12-03 16:14 |
| `macro_cmdty` 야후 CL=F·BZ=F·NG=F·GC=F·SI=F·HG=F·DBC·DBA·BDRY, 금/은·브렌트−WTI, CFTC 분해 보고서 원유·금·구리 관리 자금 순포지션 %·3년 백분위, 후보 M14~M16 값(12/3 … | 표시 전용 | 원자재 매크로(O-hq-핵심매크로-원자재, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/series/us_cmdty.json | json core/series/us_cmdty.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/us_cmdty.json) · 코드 core/data/macro_cmdty.py | 증시 풍향계, Paper·SEOKONOMY, Seok's Bridge | 2026-12-03 18:31 |

## 사건 확률 (4)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `calendar:market` 미국·한국 휴장일·반일장 달력<br>해마다 12월에 다음 해를 더함 | 공식 | 지휘 본부(손) |  | core/calendar.json | core/data/prices.py calendar() · last_us_session() | Seok's Picker, Seok's Stock, TOP100, Seok's Bridge, Paper·SEOKONOMY, 증시 풍향계, Active ETF | - |
| `ledger:calendar` 경제지표 발표 일정(CPI·고용·GDP·PCE·FOMC…)·Nasdaq 실적 달력 | 공식 | FRED·Nasdaq (FRED_KEY) | 화~토 06:05 / 매일 18:05 | 서버 /srv/seoks/data/calendar/upcoming.json | core/data/ledger.py get_calendar(days=7) | Seok's Bridge, Paper·SEOKONOMY, 증시 풍향계 | - ? |
| `macro_free:event_odds` 다음 FOMC 결정·미국 경기침체(올해·내년)·CPI 전월비·전년비 확률, 두 곳 10%p 넘게 다르면 flags. 정치·선거·스포츠 안 받음<br>Kalshi trade-api/v2(공개 읽기)·Polymarket gamma-api(키 없음) | 그림자 | 가입·키 없는 무료 원천 3개(O-hq-무료원천3, 2026-12-03) | 매일 06:45·18:45 | core/series/event_odds.json · 서버 /srv/seoks/data/macro/{tga,odds}/<날짜>/ (90일) | json core/series/event_odds.json (원격: https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/series/event_odds.json) · 코드 core/data/macro_free.py (tga·odds) · VIX 기간 구조는 풀(pool.py) … | 증시 풍향계, Paper·SEOKONOMY, Seok's Bridge | 2026-12-03 18:45 |
| `macro_us:odds` 사건 확률판 — 다음·그다음 FOMC·인하 횟수·침체·CPI·실업률·고용·GDP·유가·호르무즈·이란·러우·대만, 24시간 2만 달러 미만 뺌, 현재·1일·1주 전, 두 곳 나란히 — Bridge '사건 확률판'·b…<br>Kalshi trade-api/v2·Polymarket gamma-api(읽기만, 거래·지갑·계정 없음) | 표시 전용 | 미국 핵심 매크로 보조판·사건 확률판(O-hq-핵심매크로-즉시, 2026-12-03) | 화~토 06:05 / 평일 18:30 | core/data/odds.json | json core/data/odds.json · 코드 core/data/macro_us.py (series·odds) | Seok's Bridge, Paper·SEOKONOMY | 2026-12-03 18:32 |

## 실적·기업 (10)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `app:guru13f` 구루 13F 분기 매매·합의(앱이 만든 공개 자료)<br>분기마다(2·5·8·11월 18일) | 공식 | SEC 13F(구루 앱) |  | hangseokemail-spec/guru13f data/stats.json · data/firms/<id>.json | seoks.app/guru13f/data/stats.json (quarter.buy10·sell10·consensus) | Seok's Bridge, TOP100 | - |
| `app:top100` TOP100 기업 목록·분석 자료(앱이 만든 공개 자료) | 공식 | TOP100 앱 | 화~토 06:52 | hangseokemail-spec/top100 data 갈래 meta.json·top100.json | seoks.app/top100/data/top100.json | Seok's Bridge, Paper·SEOKONOMY | - ? |
| `symbols:keys` 공통 종목 키(시총 100위 + 모델 ETF, axis·CIK) | 공식 | 지휘 본부 |  | core/data/symbols.json | python3 core/data/ledger.py symbols · json core/data/symbols.json | Seok's Bridge, TOP100, Paper·SEOKONOMY | - |
| `finnhub:earnings_cal` 미국 실적 발표 일정 오늘~+14일(장 전·장 뒤, EPS·매출 예상과 실제) | 그림자 | Finnhub 무료 API(finnhub.io, 조회 전용, 분당 60회) (FINNHUB_API_KEY) | 일~금 18:40 | core/data/earnings_cal.json | json core/data/earnings_cal.json · 코드 core/data/finnhub.py (earnings·reco·insider·weekly) · 시험 co… | Seok's Bridge, Paper·SEOKONOMY, 증시 풍향계 | 2026-12-03 18:40 |
| `finnhub:insider` TOP100 내부자 거래 최근 90일(장내 매수·매도 건수·주식 수·금액, 최근 5건) | 그림자 | Finnhub 무료 API(finnhub.io, 조회 전용, 분당 60회) (FINNHUB_API_KEY) | 일 09:40 | core/data/fh_insider.json | json core/data/fh_insider.json · 코드 core/data/finnhub.py (earnings·reco·insider·weekly) · 시험 co… | TOP100 | 2026-12-03 05:51 |
| `finnhub:reco` TOP100 애널리스트 추천 추세(강력매수~강력매도 인원, 최근 4달) | 그림자 | Finnhub 무료 API(finnhub.io, 조회 전용, 분당 60회) (FINNHUB_API_KEY) | 일 09:40 | core/data/fh_reco.json | json core/data/fh_reco.json · 코드 core/data/finnhub.py (earnings·reco·insider·weekly) · 시험 co… | TOP100 | 2026-12-03 05:48 |
| `series:dramexchange` DRAMeXchange 메모리 현물 가격 — 23계열<br>단계 관찰 · 예 dram:128gb_tlc | 그림자 | dramexchange | 매일 18:25 | 서버 /srv/seoks/data/series/dramexchange_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['dram:128gb_tlc']) | - | 2026-12-02 18:42 |
| `series:sec` SEC 기업 재무(capex·매출·영업현금·재고·RPO, 분기) — 522계열<br>단계 관찰 · 예 sec:AAPL.capex | 그림자 | sec (SEC_UA) | 화~토 06:42 / 평일 22:30 | 서버 /srv/seoks/data/series/sec_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['sec:AAPL.capex']) | - | 2026-12-02 16:17 |
| `series:twse` 대만 AI·반도체 공급망 19사 월매출 — 21계열<br>단계 관찰 · 예 twse:rev_2303 | 그림자 | twse | 매일 18:25 | 서버 /srv/seoks/data/series/twse_<이름>.csv(장부) · 등록 core/series/registry.json | core/data/ledger.py get_series(['twse:rev_2303']) | - | 2026-12-02 18:42 |
| `toss:master` 토스 국내·미국 종목 목록(상장·폐지) | 그림자 | 토스증권 (TOSS_CLIENT_ID, TOSS_CLIENT_SECRET) | 매일 05:20 | 비공개 seoks-ledger snap/toss/latest/master_*.json | core/toss/read.py load('master_us') | Seok's Stock | - ? |

## 뉴스·리포트 (8)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `digest:cards` 정보원 소화 카드·아침/저녁/주간 묶음(리포트·기사·블로그·뉴스를 한 번만 읽은 요약)<br>소스마다 주간 '쓰인 카드 ÷ 만든 카드' — 안 쓰이는 소스는 끔 | 공식 | 사건 장부 → Claude 소화 | 매일 04:55·05:50·05:55·17:25·18:20·18:25 / 토 06:00·06:05 / 일 21:00 | 서버 share/digest/<날짜>-<am／pm／week>.json · 비공개 seoks-ledger digest/ | core/data/digest.py get_digest('am') · 쓰면 mark_used([...], app=…) | Seok's Bridge, Paper·SEOKONOMY | - ? |
| `ledger:feed-blogs` 선생님 이웃 네이버 블로그 6곳 공개 RSS → 사건 blog(비공개, 등급 C + metrics.tier neighbor_blog·weight 1.2, 제목·링크·시각·RSS 요약만, 종목 키 태그). 검색 AP… | 공식 | 선생님 이웃 네이버 블로그 6곳 공개 RSS | 매일 05:40·12:10·18:10·22:10 | 서버 /srv/seoks/data/events/<날짜>.jsonl(사건 장부, 비공개) | core/data/ledger.py get_events(kinds=[…]) | - | 2026-12-03 08:11 ⚠ |
| `ledger:feed-reports` 드라이브 경제 리포트함 → 사건 report(비공개, A·B) | 공식 | 드라이브 경제 리포트함 | 매일 24회/일 | 서버 /srv/seoks/data/events/<날짜>.jsonl(사건 장부, 비공개) | core/data/ledger.py get_events(kinds=[…]) | - | 2026-12-02 16:02 ⚠ |
| `reports:drive` 드라이브 경제 리포트함(선생님·앱이 넣는 PDF) | 공식 | 구글 드라이브 AI/경제 리포트함 | 매일 24회/일·30분마다 | 드라이브 AI/경제 리포트함 → 사건 장부 kind report(비공개) | core/data/ledger.py get_events(kinds=['report']) · 규칙 core/reports/README.md | Paper·SEOKONOMY, Seok's Bridge, TOP100, Seok's Stock, 증시 풍향계, Seok's Picker, 구루 13F | - ? |
| `reports:latest` 그날 많이 본 증권사 리포트 목록(제목·증권사·주소)<br>받는 법 원본 core/reports/SOURCES.md | 공식 | 네이버 증권 리서치 | 평일 10:07·21:27 | core/reports/latest.json · core/reports/daily/<날짜>.json | json core/reports/latest.json (top10·top10_company·all) | Paper·SEOKONOMY, Seok's Bridge, TOP100 | 2026-12-03 10:12 |
| `reports:mp` 증권사 모델 포트폴리오(Street MP) 편입·편출 | 공식 | 증권사 리서치(네이버·텔레그램) |  | core/mp/latest.json · core/mp/<시리즈>/<발간일>.json | json core/mp/latest.json (시리즈·상태는 core/mp/README.md) | Seok's Bridge, 구루 13F, TOP100 | 2026-11-29 17:34 (작업 쉼) |
| `reports:pdf` 리포트 원문 PDF·텔레그램 @getfeed 글·링크 | 공식 | 네이버·텔레그램 (TG_API_ID, TG_API_HASH) | 매일 12회/일(00~22시)·10:37·22:37 / 평일 09:00 | 비공개 seoks-ledger reports/<YYYY-MM>/ · reports/telegram/getfeed/<날짜>.jsonl | 공개 화면엔 제목·증권사·주소만 — 원문은 비공개 원장에서 | Paper·SEOKONOMY, Seok's Bridge, TOP100 | - ? |
| `alpaca:news` 뉴스 → 사건 장부 kind alpaca_news(비공개 그림자) | 그림자 | 알파카 시세 data API(data.alpaca.markets, 무료 Paper 계정 키, 조회 전용) (ALPACA_API_KEY_ID, ALPACA_API_SECRET) | 매일 08:10·20:10 | core/data/alpaca/status.json · 서버 /srv/seoks/data/alpaca/<날짜>/us_daily.json·us_shadow.json·live.jsonl (90일) | core/data/ledger.py get_events(kinds=['alpaca_news']) · 코드 core/data/alpaca.py | Paper·SEOKONOMY | 2026-12-03 07:54 |

## 문화·콘텐츠 (7)
| 무엇 | 상태 | 원천(키 이름) | 주기(KST) | 어디에 | 읽는 법 | 쓰는 앱 | 마지막 갱신 |
|---|---|---|---|---|---|---|---|
| `kobis:audience` 영화별 극장 누적 관객 — 2004~ 주간 10위 장부(snap/kobis/weekly_archive.json)에서 최댓값·최고 순위·10위 주 수 → snap/kobis/audience.json | 공식 | KOBIS 영화진흥위원회 오픈API(kobis.or.kr, 무료 키, 조회 전용) (KOBIS_API_KEY) | 일 19:10 | core/data/kobis/status.json | json core/data/kobis/status.json · 코드 core/data/feed_kobis.py | 단골 책방 | 2026-12-03 15:11 |
| `kobis:titles` 단골 책방 영화 후보 → movieCd·대표 국적·개봉일·누적 관객 | 공식 | KOBIS 영화진흥위원회 오픈API(kobis.or.kr, 무료 키, 조회 전용) (KOBIS_API_KEY) | 일 19:10 | core/data/kobis/status.json | json core/data/kobis/status.json · 코드 core/data/feed_kobis.py | 단골 책방 | 2026-12-03 15:11 |
| `kobis:weekly` 주간 박스오피스(weekGb=0) 최근 4주 — 순위·영화명·movieCd·개봉일·주간/누적 관객·한국/외국 | 공식 | KOBIS 영화진흥위원회 오픈API(kobis.or.kr, 무료 키, 조회 전용) (KOBIS_API_KEY) | 일 19:10 | core/data/kobis/status.json | json core/data/kobis/status.json · 코드 core/data/feed_kobis.py | 단골 책방 | 2026-12-03 15:11 |
| `tmdb:buzz` 작품마다 kobis_audience(극장 누적 관객, KOBIS 장부) · naver_blog(네이버 블로그 후기 글 수 — 입소문 크기) | 공식 | TMDB 영화·드라마 정보(themoviedb.org, 무료 v3 키, 조회 전용) (TMDB_API_KEY, NAVER_CLIENT_ID, NAVER_CLIENT_SECRET) | 일 19:30 | core/data/tmdb/status.json | json core/data/tmdb/status.json · 코드 core/data/feed_tmdb.py | 단골 책방 | 2026-12-03 15:18 |
| `tmdb:pool` 장르 풀 — 국내/해외 × 영화/드라마 × TMDB 장르 23종마다 투표 수 상위 30 + 최근 2년 인기 15(Kids·Reality·Talk·News·Soap 뺌, 12/3 단골 편지) | 공식 | TMDB 영화·드라마 정보(themoviedb.org, 무료 v3 키, 조회 전용) (TMDB_API_KEY, NAVER_CLIENT_ID, NAVER_CLIENT_SECRET) | 일 19:30 | core/data/tmdb/status.json | json core/data/tmdb/status.json · 코드 core/data/feed_tmdb.py | 단골 책방 | 2026-12-03 15:18 |
| `tmdb:titles` 단골 책방 영상 후보(seoks-ledger docs/dangol/video_titles.json)마다 TMDB id·평점·투표 수·인기도·장르·한국 정액제 볼 곳 | 공식 | TMDB 영화·드라마 정보(themoviedb.org, 무료 v3 키, 조회 전용) (TMDB_API_KEY, NAVER_CLIENT_ID, NAVER_CLIENT_SECRET) | 일 19:30 | core/data/tmdb/status.json | json core/data/tmdb/status.json · 코드 core/data/feed_tmdb.py | 단골 책방 | 2026-12-03 15:18 |
| `tmdb:trending` 이번 주 인기 영화·드라마 — trending/week 각 40 + discover(watch_region=KR, 정액제) 각 40 | 공식 | TMDB 영화·드라마 정보(themoviedb.org, 무료 v3 키, 조회 전용) (TMDB_API_KEY, NAVER_CLIENT_ID, NAVER_CLIENT_SECRET) | 일 19:30 | core/data/tmdb/status.json | json core/data/tmdb/status.json · 코드 core/data/feed_tmdb.py | 단골 책방 | 2026-12-03 15:18 |

