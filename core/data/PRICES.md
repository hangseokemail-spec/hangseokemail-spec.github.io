# 공동 시세 풀 — 시세는 한 곳에서 한 번만 받는다 (O-hq-공동시세풀, 2026-12-01)

> **원천 4개(키움·공공데이터 증권상품시세·알파카·집 컴퓨터)와 앱별 가져가기·전환 기준은 [`SOURCES.md`](SOURCES.md)** (O-hq-새원천배분, 2026-12-03).

선생님 12/1 07:26: "시세도 따로 받지 말고 공동 저장소에 받고.. 오래된건 장기 저장소로 옮기고.. 그 공통 데이터 풀에서 각 앱이 원하는 빈도로 가져가게 세팅".
저장은 `core/storage/README.md` 세 층을 그대로 따른다. 짝 주문 O-hq-시세판정점검(앱 안 급한 가드)과 나눔: 공통 읽기 함수·소비자 전환·감시 통합은 이 문서 몫.

## 1. 지금까지(12/1 조사) — 같은 시세를 앱마다 따로 받았다
| 앱 | 작업·시각(KST) | 받는 곳 | 종목 | 모양 |
|---|---|---|---|---|
| Picker | chart-daily 06:35·07:45, chart-api-weekly | 야후 v8 chart query1, 1종목씩 6병렬, 2005~ 증분 | 544 | `$RUNNER_CACHE/chart_px/*.csv` OHLCV+adjclose |
| Picker 장중 | chart-live 30분마다 | 야후 chart 5m meta, 1종목씩 | 약 100 | `chart/data/live.json` |
| Picker·Stock 화면 | picker_api `/quote`(1분, 화면이 부를 때만) | 야후 spark 20개 묶음 | 화면 요청 | 메모리 60초 |
| Stock | stock-data 06:40·16:50·일 07:10 | 야후 v8 query2(+네이버 국내 대체) | 889(미국 246·국내 634·지수 9) | `stock/data/px/*.json` 종가+배당. 12/28부터 stock-data가 쉬어 prices-kr이 풀에서 잇는다(`stock/tools/from_pool.py`) |
| TOP100 | top100-daily 06:52, top100-quotes 30분마다 | yfinance(6년치 매번), 토스 보충 | 126+ETF 26 | data 갈래 `hist/*.json`·`quotes.json` |
| Bridge 모델 | bridge-model 07:25·09:15 | 야후 v8 chart, 1종목씩 차례로 | 수십 | 메모리 |
| Paper | nd-close(collect_markets) | 야후 v8 range 10d·6mo | 지표 25 | `data/raw/<날짜>/markets.json` |
| 풍향계 | keys-work-auto(macro_db) | 야후 v8(매크로 4) + 네이버 지수·FRED·Finviz | 4(+지수) | `data/db/*.json` |
- 겹침: Picker·Stock 170종목을 같은 아침 두 번, Bridge가 SPY·QQQ·보유를 또, 장중엔 live.py와 TOP100이 상위 100을 따로, KRW=X·CL=F·GC=F·BTC-USD를 Paper·풍향계가 따로.
- 가격 날짜 검사(마지막 미국 거래일)는 Bridge·풍향계·실행기 checks.py에만, Stock·TOP100·Paper에는 없음.
- 하루 외부 호출 어림: 일봉 약 2,900(Picker 544 + Stock 889×2 + TOP100 152 + Bridge 30×2 + Paper 25 + 매크로 4 + Paper prices 최대 300), 장중 약 4,300(live 100×17 + TOP100 152×17).

## 2. 받는 쪽 — 서버 작업 하나가 합집합을 받는다
- 종목 = `core/data/consumers.json` 앱별 universe의 합집합(12/1: 1,291개 — 미국·지수·환율·선물 655, 국내 636, 장중 130). 앱 목록 파일이 바뀌면 다음 회차에 저절로 따라간다(코드 그대로). 원천을 못 읽은 날은 지난 목록을 30일 유지.
- 받는 곳: 야후 v8 chart(일봉 `interval=1d&events=div,split&includeAdjustedClose=true`, query2 → 막히면 query1, UA는 짧게 `Mozilla/5.0` — 긴 브라우저 UA는 429), 장중은 spark 20개 묶음. 처음은 앱이 요구한 깊이까지(미국 1985~·국내 2000~·Picker 2005~), 그 뒤는 마지막 날 −20일부터 증분. 겹친 날짜의 조정가가 0.2% 넘게 바뀌면(분할·배당 재조정) 그 종목만 처음부터.
- **원천이 지난 거래일을 뒤늦게 비우면 받아 둔 줄을 남긴다**(12/23 — 야후가 코스피·코스닥 12/22 종가를 비워 풀 줄이 지워짐): 국내·미국 거래일이고 새로 받은 구간 안쪽일 때만. 메운 종목·날짜는 manifest 회차 `kept`. 시험 `core/data/test_pool_merge.py`.
- 덜 끝난 봉은 넣지 않는다: 미국 종목·지수는 core/calendar.json 마감(반일장 13:00)+10분 전의 오늘 봉을 버리고, 국내는 16:00 KST 전 오늘 봉을 버림. 반일장처럼 마지막 봉 종가가 비면 regularMarketPrice로 채움.
- 표준 모양(서버 `bars/<종목>.csv`): `date,open,high,low,close,adjclose,volume,div,split` — close·OHLC는 분할 반영(체결가), adjclose는 분할·배당 반영, div·split은 그날 사건. 출처·받은 시각은 `bars/_index.json`과 회차 일지 `journal/<날짜>.csv`(종목·날짜·OHLCV·조정가·출처·받은 시각)에.
- 시각(서버 작업, KST):
  | 작업 | 시각 | 하는 일 |
  |---|---|---|
  | `prices-daily` | 화~토 06:12 · 06:26(묵은 것만) · 07:40(묵은 것만) | 미국 일봉. 06:35 Picker·06:40 Stock·06:52 TOP100·07:25 Bridge보다 앞. 미국 마감은 겨울 06:00·여름 05:00 KST |
  | `prices-kr` | 월~금 16:40 · 17:20(묵은 것만) | 국내 일봉(Stock 16:50 앞) |
  | `prices-live` | 미국 장중 5분마다(장 밖 건너뜀) — **선생님 확정 12/1 09:4x("너가 말한대로 작업다리 써도 됨")**: 작은 자리를 5분마다 몇 초 씀 | 장중 130종목 spark 7번 → `quote.json` |
  | `prices-shadow` | 화~토 08:50 | 그림자 비교(5절) |
  | `prices-archive` | 매달 1일 03:30 | 90일 지난 달을 드라이브로(4절) |
  | `prices-backfill` | 12/1 한 번(once) | 처음 채우기(처음부터 받기 상한 없음) |
- 무거운 작업 아님(표준 라이브러리, 예상 60MB) — 작은 자리에서 돌아 아침 큰 자리 순서를 막지 않는다.

## 3. 두는 곳
| 층 | 자리 | 무엇 |
|---|---|---|
| 서버(작업용·90일) | `/srv/seoks/data/prices/` (`$RUNNER_ROOT/data/prices`) | `bars/`(긴 일봉 — 앱 판정용 작업 시계열, 보관 대상 아님: 야후에서 언제든 다시 지음), `journal/`·`intraday/`(회차 일지 — 90일), `quote.json`, `manifest.json`, `universe.json`, `misses/`(풀 밖에서 직접 받은 기록) |
| 허브(화면·감시용 작은 요약) | `core/data/prices/status.json` | 일봉 asof·성공·실패·묵음, 장중 마지막 시각, 앱별 종목 수·전환 상태, SPY·^GSPC·^VIX·KRW=X 마지막 값. 일봉 회차마다 커밋 |
| 드라이브(영구) | `AI/원장 보관/금융/<YYYY>/<MM>/prices.csv.gz`·`intraday.jsonl.gz` | 90일 지난 달 묶음 |

## 4. 장기 보관
- `core/data/archive.py`(매달 1일 03:30): 서버 `journal/`·`intraday/` 중 **통째로 90일 지난 달**을 묶어 드라이브에 올리고, 드라이브의 크기·MD5가 같을 때만 서버에서 지운다. `--ledger`면 seoks-ledger `snap/{toss,kis,finviz,top100_quotes}/<YYYY-MM-DD>/` 날짜 폴더도 달마다 `snap-<원천>.tar.gz`로 올리고 확인 뒤 `git rm`.
- 드라이브 연결: rclone 원격 `seoks-drive:` → 없으면 `GDRIVE_RCLONE_TOKEN`(backup.sh와 같은 환경 변수 방식). 둘 다 없으면 아무것도 지우지 않고 `manifest.json` archive에 '드라이브 연결 없음'과 기다리는 달을 적는다(첫 보관 대상은 2027-03-01 실행 — 2026-11월분).
- 12/1 조사: 깃허브에 흩어진 '지난 시세'는 따로 쌓인 것이 거의 없다(seoks-ledger snap은 최신본 덮어쓰기 + toss 날짜 폴더 몇 개, Stock px는 화면이 쓰는 긴 역사라 그대로). 90일이 지나는 2027-03부터 위 작업이 저절로 옮긴다.

## 5. 가져가는 쪽 — `core/data/prices.py` 하나만
```python
sys.path.insert(0, os.path.join(os.environ.get('RUNNER_HUB', '<허브>'), 'core', 'data')); import prices
r = prices.get_daily(['AAPL', '^GSPC'], since='2025-01-01', app='picker')   # {종목: Bars(행 dict 목록)} · r.meta
q = prices.get_quote(['AAPL'], max_age_min=10, app='top100')               # {종목: {price, chg_pct, prev_close, time, age_min, stale}}
```
- **가격 날짜 검사는 이 안에서 공통**: `expected_date(종목)` = 미국은 마감+15분이 지난 마지막 미국 거래일(휴장·반일장 core/calendar.json), 국내는 평일 16:00, 24시간 상품은 4일. 마지막 봉이 그보다 이르면 `Bars.stale=True`·`r.meta['stale']` → **앱은 그날 판정을 미루거나 '묵음'으로 표시**(묵은 값으로 새 판정을 내지 않는다). get_quote는 장중 max_age_min, 장 밖이면 마감 뒤에 받은 값인지. **get_quote 읽는 순서(12/2 O-hq-토스실시간)**: 장중이면 ① 토스 웹소켓 `share/toss/live/quotes.json`(3분 안, `src='toss-ws'`, `prices.toss_live()`) → ② 풀 `quote.json` → ③ 야후 spark 바로. 데몬이 없거나 묵으면 ①은 저절로 건너뜀. ①은 구독 100종목(연결당 한도)만 — 나머지 종목은 ②·③.
- 풀에 없거나 묵었으면(allow_fetch 기본 True) 야후에서 바로 받아 돌려주고 `src='direct'`, 서버 `misses/<날짜>.jsonl`에 한 줄 — 풀에 빠진 종목을 consumers.json에 더하는 근거. 서버 밖(클라우드 대화)에서도 같은 함수가 그대로 돈다.
- 앱별 바꿔 끼울 자리(전환 때): Picker `chart/tools/fetch.py get()`(풀 bars → 캐시 CSV `ts,open,high,low,close,adjclose,volume`, ts는 그날 UTC 0시) · `live.py quote()` → get_quote / Stock `fetch_data.py yahoo_chart()`(close+div, 상장주식수·네이버·FRED는 그대로) / TOP100 `scripts/common.py download()`(close 체결가 6열) · `update_quotes.py` → get_quote / Bridge `core/model/engine.py bars()`(OHLC+div·split, 마감 20분 규칙은 get_daily가 이미 함) / Paper `tools/collect_markets.py fetch()`(last·prev·week_ago·hist 6개월) / 풍향계 `scripts/macro_db.py fetch()`(매크로 4개만 — 지수·10년물 출처 바꾸기는 R 바늘이 흔들려 WEIGHTS.md 순서, O-seoks-지표기준과 함께).
- `picker_api /quote`(화면 1분)는 수집이 아니라 화면 창구라 그대로 둔다(풀 장중은 5분).
- **미국 일봉 대체 `alt_daily(종목, date=)`(O-top100-미국일봉대체 12/3)**: 야후가 실패한 날 앱이 비교·대체용으로 읽는 자리. 풀 작업이 받아 둔 서버 파일만 읽는다 — `<원천 자리>/<KST 날짜>/us_daily.json`(`{'feed','rows':'d,o,h,l,c,v','syms':{야후 기호:[[d,o,h,l,c,v],…]}}`), 순서 키움(usa06012 — 규격 확인 뒤 `$RUNNER_ROOT/data/kiwoom/<날짜>/us_daily.json`에 같은 모양으로 쓰면 저절로 읽힘) → 알파카(alpaca-daily 07:52, 10절). 돌려줌 `{종목:{원천:{date,open,high,low,close,volume,feed,file}}}`. 첫 쓰임: TOP100 서버 작업 `top100-alt-shadow`(alpaca-daily 뒤, 예비 08:10) → top100 data 갈래 `shadow/alt_daily.jsonl`(실패 날만)·`alt_status.json`(7일 실패 날 `fail_days_7`, 3일 이상이면 `switch_hint` — 전환은 전략실, SOURCES.md 4절).

## 6. 전환 순서(앱 하나씩)
1. 12/1: 풀 작업을 켜고 처음 채우기 → `prices-shadow`가 날마다 앱 자신의 가격과 풀을 대조(종가 0.05%, 날짜). 24시간 상품은 받은 시각이 달라 '시각 차이'로 따로 셈(다름 아님).
2. **서로 다른 미국 거래일의 최근 비교 2번이 연속 다름 0·날짜 다름 0**(풀이 앞선 날짜는 괜찮음, 두 비교 사이 7일 이내, Picker는 조정가 `adj_diff`도 0 — 12/22 오퍼스 5.6 개선: 비교가 15거래일 중 9일만 돌아 '이틀 연속'이 성립하지 못하던 것. 12/22 비교가 첫 번째)인 앱부터 consumers.json `mode: pool` + 그 앱 바꿔 끼울 자리에 get_daily/get_quote(풀 먼저, 풀이 없거나 묵었을 때만 앱이 예전대로 직접 — 끊기지 않게). 순서: TOP100 → Stock → Picker(판정 영향 가장 큼, O-hq-시세판정점검 가드 뒤) → 풍향계(매크로 4개만). Bridge·Paper는 끝난 앱이라 뺌.
3. 전환 뒤 이틀 `misses/`가 0에 가깝고 판정이 같으면 앱의 직접 받기 단계를 지운다(서버 작업 chart-live·top100-quotes는 앱 파일 갱신을 하므로 남기되 get_quote로 몇 초짜리가 됨).
4. 아낀 호출(어림): 일봉 약 2,900 → 약 1,400(미국 655 + 국내 636 + 예비 회차의 묵은 것만), 장중 약 4,300 → 약 560(7호출 × 80회). 실측은 manifest.json `rounds[].calls`·`live.calls`와 `misses/`로 채운다.

## 7. 점검
- 서버 morning-audit(`core/fresh/ready.py --audit`) '공동 시세 풀' 항목: 일봉 asof = 마지막 미국 거래일인지, 장중 마지막 시각(장중일 때 15분 안), 앱별 묵음(`misses/`·shadow). 
- 신선도 감시(`core/fresh/feeds.json`)는 앱별 출처 대신 풀 하나(`core/data/prices/status.json`)를 본다 — 앱 줄은 전환이 끝나면 뺀다.

## 8. 키움 원천 (O-hq-키움풀, 2026-12-03)
선생님 12/3 04:55 "키움 api도 데이터 풀에 데이터 잘 넣어주고.. 활용 잘해봐". 키움증권 REST API(실전·조회 전용, 앱키 허용 IP = 서버 3.34.169.45)는 풀의 **원천 하나**다 — 앱은 키움을 직접 부르지 않고 풀 파일을 읽는다. 점수·가중치에 들어가는 것은 각 앱 규칙대로(풍향계는 검증실 심사 → core/series 등록 → 시험실). 지금은 **쌓고 그림자 비교까지만**.
- **코드**: `core/data/kiwoom.py` 하나(토큰 au10001 캐시 — 서버 `$RUNNER_ROOT/state/kiwoom`, 만료 10분 전까지 재사용 · 요청 사이 0.22초 · 429/1700은 쉬고 다시 · 연속조회 cont-yn/next-key · 값 정리: 가격 `px()` 부호 떼기, `num()` 부호 유지, ×100 칸은 TR마다 다름 — ka40003 trace_eor_rt ÷100, ka40004 trace_eor_rt 그대로 %). `core/etf/kiwoom_nav.py`(O-etf-6)도 이 호출기를 쓴다. 미국 TR 본문은 `core/data/kiwoom_trs.json`에서 — 칸이 틀리면 코드 대신 표를 고친다.
- **주문·계좌 TR 금지**: 주문(kt1xxxx·ust2xxxx·`/ordr`)·계좌(kt0xxxx·ust21xxx·`/acnt`)·환전(`/exchange`)은 코드에 없고, 호출기가 허용 목록(READ_TRS + `usa…`이면서 `/api/us/rkinfo·chart·mrkcond·stkinfo·sect`) 밖을 SystemExit으로 막는다.

| 받는 것 | TR | 서버 작업·시각(KST) | 두는 곳 | 쓰는 곳(mode) |
|---|---|---|---|---|
| 국내 일봉 최근 5봉(수정주가) | ka10081 `/api/dostk/chart` | prices-kr 평일 16:40(풀 국내 회차 뒤 같은 작업) | 서버 `kiwoom/<날짜>/kr_daily.json`·`kr_shadow.json`, 허브 `core/data/kiwoom/kr_shadow.json`·`kr_shadow_log.jsonl`, `core/data/prices/status.json` `kiwoom.키움 일치율` | 풀 국내 일봉(shadow) — 같은 날 종가 0.2% |
| 국내 ETF 전체시세 | ka40004 `/api/dostk/etf` | kiwoom-kr 평일 16:30 | 서버 `etf_all.json`, 허브 `kr_etf.json`(개수·Active 대조·괴리 상·하위 5) | Active ETF 탭·Bridge 국내 ETF(shadow) |
| Active ETF NAV·괴리율 | ka40003 `/api/dostk/etf` | etf-kiwoom-nav 평일 16:25(O-etf-6) | 허브 `core/etf/nav.json` | Active ETF 탭(primary) |
| 업종별 투자자 순매수·외국인/기관 매매 상위 | ka10051 `/api/dostk/sect` · ka90009 `/api/dostk/rkinfo` | kiwoom-kr 평일 16:30 | 서버 `kr_flow.json`, 허브 `kr_flow.json`(코스피·코스닥 개인·외국인·기관 억원, 상위 5) | Paper·Bridge 한국 시장 한 줄(shadow, 지금 화면에 안 씀) |
| 미국 일봉 최근 5봉(TOP100·Bridge 종목) | usa06012 `/api/us/chart` 본문 {stk_cd, stex_tp ND·NY·NA} | kiwoom-us 화~토 06:20 | 서버 `us_daily.json`(prices.alt_daily 모양)·`us_exch.json`(거래소 기억), 허브 `us.json` summary.us_daily(풀 종가 대조) | TOP100 미국 일봉 대체(shadow, O-top100-미국일봉대체) |
| 미국 신고가/신저가(주식 usa24100·ETF usa24101)·업종 수익률(usa23000) | `/api/us/stkinfo`·`/api/us/sect` | (정기 꺼 둠 — 규격 확인 중) | 허브 `us.json` result(시험 결과) | Picker·풍향계 시장 폭 교차 확인(shadow) |
- 12/3 서버 첫 시험(05:17~05:31): 토큰·ka10081(600행)·ka40004(한 쪽 100행)·ka10051(28행, `flu_rt`·`cur_prc`는 ×100 정수)·ka90009(25행, `*_amt`는 백만원으로 보임) 모두 정상. usa24101·usa24100은 `/api/us/rkinfo`에서 1504(그 주소의 API ID 아님) → `/api/us/stkinfo`에서 받지만 본문 {}이면 이름 순 시세 목록이라 신고/신저 구분 칸을 알아야 함. usa23000은 `/api/us/sect`에서 0행. 규격표 `kiwoom_trs.json`만 고치면 켜진다.
- 12/3 국내 그림자 맛보기(40종목): 같은 날 종가 일치 25/40(62.5%), 전날 봉도 27/40 — 키움 꼬리표 없음·`_AL`(통합)·`_NX`가 서로 같고 풀(야후) 값만 0.4~2.5% 다름. 마지막 날 시각 차이가 아니라 원천 차이 → 어느 쪽이 KRX 공식 종가인지 제3 원천(공공데이터 주식시세)으로 가린 뒤 전환 판단(회신 replies/2026-12-03-0532-hq-O-hq-키움풀.md).
- 손 실행: `core/kick/kiwoom.txt`를 한 줄 바꿔 푸시 → `kiwoom-probe`(토큰·국내 TR 넷·미국 본문 후보) → 허브 `core/data/kiwoom/probe.json`·`us.json`.
- 보관: 서버 날짜 폴더는 90일, 통째로 90일 지난 달은 `archive.py`(매달 1일 03:30)가 드라이브 `AI/원장 보관/금융/<YYYY>/<MM>/kiwoom.tar.gz`로 올리고 확인 뒤 지움. 드라이브 연결이 막혀도 120일 지난 폴더는 kiwoom.py가 지움(서버가 넘치지 않게).
- 감시: key-health(19:05·07:50)가 토큰 + ka40003 한 건으로 `KIWOOM` 확인 → 거부·실패 3일이면 hq 편지 `급함: 즉시`(기존 흐름). 각 작업의 성공·실패·호출 수는 `core/data/kiwoom/status.json`.
- 전환 기준: 국내 일봉 2주(14일 중 10일 이상) 일치율 99% 넘으면 `kr_shadow.json` `switch_candidate: true` → 실행기가 '국내 키움 1순위' 전환을 회신(바꾸는 건 전략실 판단, 바꾸면 pool.py 국내 받기 순서만 고침).

## 9. 공공데이터 증권상품시세 원천 (O-hq-증권상품시세, 2026-12-03)
선생님 12/3 05:04 "공공데이터포털에서 증권상품시세정보 api 받았어". 금융위원회_증권상품시세정보(data.go.kr 15094806, `apis.data.go.kr/1160100/service/GetSecuritiesProductInfoService` — getETFPriceInfo(_V2)·getETNPriceInfo·getELWPriceInfo).
- **언제 쓰나**: 자료가 **기준일 다음 영업일 13시 뒤(T+1)** 올라온다. 그래서 **당일 판단은 키움**(8절 kr_etf_nav·kr_etf_all), 이 원천은 **하루 늦은 정답 확인과 긴 역사**(상장좌수·순자산총액이 날마다 쌓임).
- 키: 서버의 기존 `DATA_GO_KR_KEY`(인증키는 계정당 하나 — 새 API는 활용신청만, 새 이름 안 만듦). 키 모양(Decoding/Encoding)은 수집기가 둘 다 시도해 맞는 쪽을 씀. key-health는 관세청·증권상품시세 둘 중 하나라도 되면 키 ok(못 쓰는 쪽은 why에 — 활용신청·승인 문제).
- 작업(서버, 작은 자리 `prices` 줄, 예상 50MB): `etf-krx-probe`(손 — `core/kick/etf-krx-probe.txt`) → `core/ops/probe_datagokr_etf.json`(필드·건수·기준일·ETN/ELW) · `etf-krx-probe-retry`(12/3 07:35 한 번 — 승인 직후 SERVICE_KEY_IS_NOT_REGISTERED 대비, 첫 시험이 성공했으면 건너뜀) · `etf-krx-daily`(평일 14:10 + 예비 17:10, daily, 시험 성공 직후에도 한 번).
- 두는 곳: 서버 `/srv/seoks/data/krx_etf/<기준일>.json`(전체 ETF 약 1,000줄, 칸 `srtnCd·itmsNm·clpr·nav·stLstgCnt·nPptTotAmt·trqu·trPrc·mrktTotAmt·bssIdxIdxNm·bssIdxClpr·fltRt`, 한 줄 JSON) — 90일, 통째로 90일 지난 달은 `archive.py`가 드라이브 `AI/원장 보관/금융/<YYYY>/<MM>/krx_etf.jsonl.gz`. 처음 돌 때 앞 거래일 6개를 채움(자금 흐름 계산용).
- 허브(작은 요약): `core/data/krx_etf/status.json`(기준일·건수·호출 수·빠진 칸) · `flows.json`(Active ETF 판 ETF마다 최근 5거래일 **(상장좌수 변화 × 그날 NAV) 합 = 설정(+)·환매(−) 어림, 억원** `f5`, 마지막 하루 `d1`, 순자산총액 `aum`) · `core/data/feeds/status.json` 'etf-krx-daily'(키움 NAV와 **같은 날** 대조 — 0.1% 안 일치 수·완전 일치·가장 큰 차이).
- 쓰임(그림자부터): `core/etf/board.py`가 flows.json을 읽어 board.json ETF마다 `fund` 칸(값 없으면 칸 없음)과 머리 `fund_asof`. 화면(Bridge Active ETF 카드 '최근 5일 자금 유입' 한 줄, 사실만)은 08:45 뒤 desk 작업.
- 트래픽: 공공데이터포털 개발계정 기본 **하루 10,000건(오퍼레이션마다)**. 이 작업은 하루 약 3~20건(첫날 채우기 포함).

## 10. 알파카 원천 (O-hq-알파카, 2026-12-03)
선생님 12/3 05:02 "알파카 오케이. 확인해보고". 알파카(alpaca.markets) 시세 data API(무료 Paper 계정 키, 서버에만)는 풀의 **미국 일봉·장중 그림자 원천**이다 — 앱은 알파카를 직접 부르지 않는다. 지금은 쌓고 비교만(점수·화면에 안 씀).
- **코드**: `core/data/alpaca.py` 하나. 부르는 주소는 data.alpaca.markets의 `/v2/stocks/bars`·`/v2/stocks/snapshots`·`/v1beta1/news` 셋뿐 — 주문·계좌(api.alpaca.markets·paper-api)는 코드에 없고 호출기가 막는다. 키 `ALPACA_API_KEY_ID`·`ALPACA_API_SECRET`(secrets.example).
- **무료 한도**: 분당 200회(응답 머리말 X-RateLimit-Limit, 12/3 시험). SIP(전 거래소 통합)는 **15분 지난 값만** — 그래서 일봉은 SIP로 받는다. 장중 실시간은 IEX(거래소 한 곳) — 체결가·거래량이 통합과 다를 수 있다(12/3 시험: 장중 QQQ IEX 609.75 vs SIP 608.45, 0.21%).
- **풀 호출 수와 비교**: 일봉 655종목(지수 빼면 약 600)은 100개씩 묶어 하루 약 7회, 장중 130종목 스냅샷은 회차당 2회 — 분당 200회 한도의 몇 %도 안 쓴다(야후는 일봉 1종목 1회·장중 20개 묶음 7회).

| 무엇 | 주소 | 작업(KST) | 두는 곳 | 쓰는 곳(mode) |
|---|---|---|---|---|
| 미국 일봉 그림자 | `/v2/stocks/bars` 1Day raw, SIP(안 되면 IEX) | `alpaca-daily` 화~토 07:52(prices-daily 07:40 뒤) | 서버 `alpaca/<날짜>/us_daily.json`·`us_shadow.json`, 허브 `core/data/alpaca/status.json`·`daily.json`·`daily_log.jsonl`, `core/data/prices/status.json` `alpaca.알파카 일치율` | 풀(야후) 같은 날 close와 0.3%(0.05% 안은 near) — 야후에 그날 봉이 없고 알파카엔 있으면 **대체 후보**. 2주 99%·10일이면 `backup_candidate` → 지휘 본부가 '야후 429·실패 때 알파카' 판단(shadow) |
| 장중 그림자 | `/v2/stocks/snapshots` IEX 최근 체결 | `alpaca-live` 00:35·02:35·04:35(미국 장중, 휴장 건너뜀) | 서버 `alpaca/<날짜>/live.jsonl`(커밋 없음) → 허브 `status.json` `live`(alpaca-daily가 묶음) | 풀 quote.json(야후 spark)과 0.3% 대조(shadow) |
| 뉴스 | `/v1beta1/news` | `alpaca-news` 08:10·20:10 | 사건 장부 kind `alpaca_news`(비공개, 등급 C, `metrics.shadow`) · 상태 `core/data/feeds/status.json` `feed-alpaca-news` | Paper 편집국이 `get_events(kinds='alpaca_news')`로 쓸 수 있게 쌓기만(지금 지면에 안 씀) |
- 손 실행: `core/runner/kick/alpaca-daily.txt`(또는 `alpaca-news.txt`)를 한 줄 바꿔 푸시. 키·통로 시험은 `probe-alpaca`(→ `core/ops/probe_alpaca.json`). 키 확인은 key-health(`ALPACA`).
- 보관: 서버 날짜 폴더 90일(alpaca.py가 지움). 일봉은 야후·알파카에서 언제든 다시 받을 수 있어 드라이브로 옮기지 않는다.

## 11. 국내 개별 종목 긴 시세 — Seok's Stock 백테스트 (O-stock-국내개별주, 2026-12-03)
선생님 12/3 05:23 "백테스트에 한국 개별주식도 넣을 수 있으면 넣자". 코스피·코스닥 전 종목(보통주 + 표시 붙인 우선주·스팩·관리종목·리츠)을 키움 REST로 2000년(또는 상장일)부터 받아 둔다. 코드 `core/data/kr_stocks.py`(호출기는 kiwoom.py — 조회 TR만, ka10099 목록·ka10081 수정주가).
- **두는 곳**: 목록 허브 `core/data/kr_universe.json`(cols+rows, 화면이 직접 읽음) · 가격 허브 저장소 **`stock-kr` 갈래**(main과 따로, **늘 커밋 하나로 덮어씀** — 지난 기록이 쌓이지 않아 저장소가 커지지 않음) `h/<코드>.json`(작년 말까지, 분할·증자 때만 바뀜)·`y/<코드>.json`(올해, 날마다) — 모양은 Stock px와 같은 열 형식 `{"k","d0","dd","c","v"}`(c 수정 종가·v 거래량) · 배포 `deploy_cf.py` EXTRA가 seoks.app `/stock/data/kr/`로 · 요약 `core/data/kr_stocks/status.json`·`shadow_log.jsonl`.
- **서버 작업**: `kr-stocks-first`(12/3 09:00 한 번) · `kr-stocks-daily` 평일 20:20(목록 하루 한 번 + 채운 종목마다 최신 한 쪽, 오늘 봉은 시간외 20:00 뒤에만) · `kr-stocks-fill` 21:40·00:40·03:10, 주말 10:10·13:10·16:10 더(회차마다 35분, 시총 상위 코스피 200·코스닥 150 먼저 → 시총 순 → 우선주) · `kr-stocks-probe-datagokr`(12/3 09:20 한 번 — 공공데이터 '금융위원회_주식시세정보'가 같은 키로 되는지, `core/ops/probe_datagokr_stock.json`). 모두 `slow` 줄·작은 자리, 아침 정시 창 피함.
- **수정주가 바뀜**: 증분 회차가 겹친 날 종가가 0.1% 넘게 바뀐 걸 보면(분할·증자) 그 종목을 다음 채우기 회차에서 처음부터 다시 받는다. 현금 배당은 키움 수정주가에 없다 → 이 원천 종목은 **가격 수익률**(화면에 '배당 미반영' 표시). 야후로 받는 기존 국내 164종목(배당 포함)은 그대로 Stock px를 쓴다.
- **상장폐지**: 목록에서 사라지면 `del`(그날)로 남기고 가격 파일도 남김(생존편향 줄이기). 목록이 평소의 80% 밑이면 받기 실패로 보고 폐지 표시를 하지 않는다.
- **그림자(첫 1주)**: 회차마다 야후 기반 Stock px가 있는 종목(국내 약 164)의 최근 5일 종가를 대조(0.5%) → `shadow_log.jsonl`, status `shadow.mode`(7일 뒤 일치율 99% 넘으면 'primary 후보' — 기존 164종목을 키움으로 바꿀지는 전략실 판단).

## 12. 예비 시세로 바꿔도 같은 답인가 (노선도 점검, 2026-12-25)
야후가 막힌 날을 달마다 한 번 미리 겪어 본다. `core/data/swap_test.py`가 최근 20거래일의 종가를 받아 둔 알파카(또는 키움) 값으로 바꾸고, 시장국면·판단 기준·타점·차트·저울의 판정 함수를 그대로 불러 날마다 답을 견준다. 원천은 부르지 않고 앱의 파일도 쓰지 않는다.
- 실행: `python3 core/data/swap_test.py run --hub . --src alpaca`. 결과는 `core/data/swap/<원천>.json`, 한 줄 기록은 `core/data/swap/log.jsonl`. 시험은 `python3 core/data/test_swap.py`.
- 읽는 법: `raw`는 배당과 분할을 모르고 받은 값을 그대로 이은 판, `fixed`는 야후와 같게 맞춘 판이다. raw만 다르면 보정 탓, fixed도 다르면 종가 탓이다. `live_check`는 기준 판이 지금 화면의 답과 같은지 본 것이다.
- 보정 방식은 원천마다 코드의 `BASIS`에 적는다. 알파카는 그날 체결가(raw)다. 키움은 규격에 설명이 없어 '모름'이고, 이때는 다음 배당이나 분할보다 먼저 받아 둔 값만 쓴다. 그런 값이 없으면 `basis_unknown`에 적고 바꾸지 않는다. 야후 값에 가까운 쪽으로 짐작하지 않는다.
- 앱이 읽은 종가가 바꿀 때 기준으로 삼은 풀의 종가와 하루라도 다르면 그 종목은 바꾸지 않는다. `cover.<앱>.off`에 적고 답은 `nocmp`로 센다. 시장 값(SPY 등)이 그러면 전체가 `partial`이다.
- 먼저 볼 것은 앱마다 `cover.swapped`(바꾼 칸), `checked`(실제로 견준 답), `live_check`(화면의 답과 견준 수)다. 전체가 `same`이어도 이 셋이 작으면 시험이 모자란 것이다.
- 끝 코드 1은 시험을 못 했거나 모자란 것(`no_data`, `error`, `partial`)이다. 키움은 TOP100과 Bridge 종목만 받아서 다섯 앱을 다 채우지 못하므로 늘 `partial`이 정상이다. 답이 달라진 것은 실패가 아니라 결과다.
- **예비 시세를 앱에 넣을 때는 배당과 분할을 꼭 맞춰 넣는다.** 종가가 야후와 똑같아도 배당을 빼면 차트의 답이 바뀐다.
