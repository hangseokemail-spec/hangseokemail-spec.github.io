# VIX 한 원천 — 규칙 원본 (2026-12-12 석스님)

> "VIX 값을 받아오는 곳 통일해 … 통합 자료실에 VIX 자료 구조 제대로 업데이트하고, 동일한 문제 안 생기게. 같은 정보를 가져가는데 왜 다른지도 이유 정확히 찾아서 고쳐."

## 1. 무엇이 있었나 (12/11 VIX)
| 자리 | 값 | 받은 때 | 정체 |
|---|---|---|---|
| `core/series/us_vol.json` hist (macro-us 18:30 회차) | 26.95 | 한국 12/11 19:21 = 미국 05:21 ET | 그날 장이 열리기 **전** 값. 야후는 VIX를 03:00 ET부터 그날 봉으로 내놓는데, `macro_us.py`가 자기 야후 호출로 끝나지 않은 봉을 그날 종가로 적었다 |
| 풍향계 숫자판 | 23.56 | 한국 06:0x | 네이버 값(정산 전). 풍향계 자체 보정이 이 회차엔 못 바꿈 |
| 공동 시세 풀 `^VIX` · 야후 정산값 | 23.25 | 16:15:01 ET 정산 | 맞는 값 |
| CBOE 공식 파일(`us_cboe.json`) | (아직 없음) | 하루쯤 늦게 올라옴 | 공식값 — 오면 이것이 이김 |

브리프 `numfill`은 CBOE 공식값이 없을 때 `us_vol` 값을 '공식 대체'로 읽어 풀 값 23.25를 26.95로 **덮게** 되어 있었다(12/10에 만든 맞춤 장치가 오히려 틀린 값을 퍼뜨림).

## 2. 왜 '같은 정보'가 달랐나
원천이 달라서가 아니라 **받은 시각**이 달라서다. 야후 정산값과 CBOE 공식값을 다시 받아 맞대 보면 최근 262거래일 중 257일이 소수 둘째 자리까지 같다(12/12 대조). 틀린 값은 모두 정산 전 값을 그날 종가로 적은 것이었다.
- VIX는 16:00이 아니라 **16:15 ET에 정산**된다(겨울 한국 06:15, 여름 05:15).
- 그런데 VIX를 받는 곳이 다섯이었고(허브 풀·`macro_us.py` 자체 야후·풍향계 네이버+야후·Paper `collect_markets.py`·Picker `chart/tools/fetch.py`), 저마다 '끝난 봉' 기준이 달랐다.
  - 허브 풀: 마감 + 10분(06:10)부터 그날 봉 인정 → 06:12 회차는 정산 3분 전 값(12/9 20.6 vs 20.73, 12/10 26.30 vs 26.23).
  - `macro_us.py`: 기준 없음 → 장 전 값(12/11 26.95).
  - 풍향계: 네이버 값 + 야후로 고치기(06:2x 판은 고쳐지지 않은 날이 있음 — 12/10 26.34).
  - Paper: 자체 최종 판정 + 06:21 재수집.
- 한 번 들어간 정산 전 값은 풀의 `--only-stale` 회차가 다시 받지 않아 하루 종일 남았다.

## 3. 이제의 규칙
1. **받는 곳은 하나** — 공동 시세 풀(`core/data/prices.py` `yahoo_daily`). VIX 계열(`^VIX ^VIX9D ^VIX3M ^VIX6M ^VIX1D ^VVIX`)은 **16:15 ET 정산 + 5분(마감 + 20분)** 전에는 그날 봉을 받지 않는다(`prices.VIX_FAMILY`·`settle_grace`). `expected_date`도 같은 기준.
2. 풀은 VIX 계열을 **회차마다 다시 받는다**(06:12·06:26·07:40) — 마지막 봉이 정산값으로 고쳐진다.
3. **CBOE 공식이 이긴다** — `core/data/vix.py build`가 `us_cboe.json`의 공식 종가로 풀 `bars/^VIX.csv`까지 고친다(prices-daily·macro-more-daily 회차 끝).
4. **통합 자료실 카드** `core/series/vix.json` — 최근 값·전날·변화·원천(CBOE 공식/야후 정산값)·정산 시각·기간구조(9일·3개월·6개월·VIX/VIX3M)·최근 400일. 풀이 없는 자리(Actions·클라우드)는 이 파일만 읽는다.
5. 앱은 VIX를 **직접 받지 않는다** — 풀(`prices.get_daily`) 아니면 `vix.json`.
   - `macro_us.py`(us_vol): 풀 우선, 대체 야후도 같은 정산 기준. 06:42 회차 추가(06:05는 정산 전).
   - 브리프 `numfill`: 판 값 = 풀. 맞춤 기준은 CBOE 공식만(풍향계 계열 대체 삭제).
   - `fresh_propagate`(풍향계 숫자판 대조): `vix.json` 먼저.
   - 풍향계 `seoks/scripts/collect.py`·Paper `news-data/tools/collect_markets.py`·Picker `chart/tools/fetch.py`: 마지막 VIX를 `vix.json`/풀 값으로 덮는다(아침 정시 창 밖에서 반영 — 4절).
6. **점검** — `python3 core/data/vix.py check --hub .`(풀·카드·CBOE 최근 15일 대조, 다르면 1). 장 전·장중 값은 어떤 날짜의 종가로도 쓰지 않는다.

- 다른 자료(주식·금리·선물·한국)의 굳는 시각은 `core/data/SETTLE.md` 한 표에 — VIX는 그 표의 한 줄이다.

## 4. 반영 기록
- 2026-12-12 07:4x 허브: prices·pool·macro_us·numfill·fresh_propagate·jobs.json·vix.py·이 문서.
- 2026-12-12 08:47 풍향계(seoks `6b14b7a` — collect.py VIX를 카드 먼저)·Paper(news-data `b27d451` — collect_markets ^VIX를 카드 먼저) main에 반영(아침 정시 창 밖).
