# 공동 데이터 풀 — 장부 셋과 읽는 함수 (새 판 2번, 2026-12-02)

선생님 12/2 "전체적인 통합 일정을 땡기자 … 처음 시작하는 맘으로 하나하나". 같은 시장 자료를 앱마다 따로 조사하지 않도록, 모든 자료를 세 장부에 한 번만 쌓고 앱은 읽는 함수만 쓴다.

| 장부 | 맡는 코드 | 서버 자리 | 읽는 함수 |
|---|---|---|---|
| 시세 bars | `core/data/prices.py`(PRICES.md) | `/srv/seoks/data/prices/` | `get_daily` · `get_quote` |
| 지표 series | `core/data/ledger.py` | `/srv/seoks/data/series/<원천>_<이름>.csv` | `get_series(ids, since, asof)` |
| 사건 events | `core/data/ledger.py` | `/srv/seoks/data/events/<날짜>.jsonl` | `get_events(kinds, syms, axis, grade, …)` |
| 일정 | `core/data/ledger.py` | `/srv/seoks/data/calendar/upcoming.json` | `get_calendar(days)` |

- 지표 id는 `원천:이름`(예 `fred:DGS10`, `twse:monthly_rev_2330`, `customs:hs8542`). 새 지표는 `ledger.register()`로 `core/series/registry.json`에 한 줄.
- 모든 값에 `known_at`. 수정치는 새 줄(`rev`). 과거 시점 판단·백테스트는 `asof`로 그때 알던 값만.
- 사건 `private` 기본 True, 공공 원천(`PUBLIC_SRC`)만 False. 공개 화면에는 `public_only=True`로 읽는다.
- 출처 등급 A 인뎁스·증권사 장문 / B 일반 리포트 / C 기사 / D SNS — 고정(12/2 덧붙임: 한경 유료 기사는 A + `metrics.tier: hankyung_paid`(무게 1.4, A 바로 아래), 이웃 블로그 6곳은 C + `neighbor_blog`(1.2) — 무게표 원본 `core/reports/WEIGHTS.md` 1절).
- 공통 종목 키 `core/data/symbols.json`(`python3 core/data/ledger.py symbols`): 시총 100위 + 모델 ETF(12/2 162개). axis(ai·semi·cyber)는 4번 논리 카드, cik는 3번 feed-sec이 채운다.
- 서버 밖(클라우드 대화)에서는 `core/data/store/`(깃 제외)에 쌓인다 — 시험용.
- **지표 읽기 다리(12/19)**: 클라우드 세션의 `ledger.get_series()`는 늘 빈 값이다('풀에 없음'이 아니라 '여기서 못 읽음'). 서버 core-fresh가 돌 때마다 `core/fresh/series_latest.py`가 지표마다 마지막 한 줄(date·value·known_at·rev)·현황판 열쇠 대응(`wind`)·VIX·SPX 마지막 종가를 허브 `core/fresh/series_latest.json`에 낸다(공개 원천만, 하루 한 번은 갱신). 클라우드는 이 파일을 읽고, 여기에도 없으면 "클라우드에서 못 읽음(원천 확인 요청)"으로 쓴다.
- 점검: `python3 core/data/ledger.py selftest`·`status`.
- 채우는 쪽(3번): `feed-sec`·`feed-macro`·`feed-industry`·`feed-reports`·`feed-blogs`.

## 채우는 수집기(새 판 3번, 12/2) — 서버 작업, 값은 서버 장부에만·허브엔 상태 `core/data/feeds/status.json`
| 작업 | 시각(KST) | 원천 → 장부 |
|---|---|---|
| `feed-sec` | 화~토 06:42, 월~금 22:30 | SEC submissions → 사건(8k_earnings·8k·10q·10k·form4), companyfacts → `sec:<종목>.capex·revenue·opcf·inventory·rpo`(3개월 값, 누적은 빼서). 공통 종목 키 CIK도 채움. SEC_UA |
| `feed-macro` | 화~토 06:05, 매일 18:05 | FRED 지표 14개 `fred:<id>` + 발표 일정(CPI·고용·GDP·PCE·PPI·소매·산업생산·실업수당·FOMC) + Nasdaq 실적 달력·EPS 추정치 사진 `nasdaq:epsfc_<종목>`. FRED_KEY |
| `feed-industry` | 매일 18:25 | 대만 대표 19사 월매출 `twse:rev_<코드>`·합계 `twse:rev_watch_sum` + DRAMeXchange 현물 `dram:<품목>`(평일) + 관세청 반도체 수출 `customs:exp_hs8542`·`hs854232`. DATA_GO_KR_KEY |
| `feed-reports` | 매시 52분 | 드라이브 경제 리포트함 → 사건 `report`(비공개, A·B) |
| `feed-blogs` | 05:40·12:10·18:10·22:10 | 선생님 이웃 네이버 블로그 6곳 공개 RSS → 사건 `blog`(비공개, 등급 C + `metrics.tier` `neighbor_blog`·`weight` 1.2, 제목·링크·시각·RSS 요약만, 종목 키 태그). 검색 API 안 씀. 상태 `feed-blogs.blogs`(채널 제목·마지막 글·실패 수·14일 stale) (12/2 O-hq-블로그RSS) |
| `alpaca-news` | 08:10·20:10 | 알파카 /v1beta1/news(무료 키, 시세 data API) → 사건 `alpaca_news`(비공개, 등급 C, `metrics.shadow` — 그림자, 지금 앱·화면에 안 씀). 상태 `feed-alpaca-news` (12/3 O-hq-알파카, PRICES.md 10절) |
- 손으로 다시 돌리기: `core/runner/triggers/<작업>` 파일 내용을 바꿔 푸시.
- 12/2 시험: SEC(MSFT 공시 60건·분기 capex 2025Q1 16.8→2026Q3 39.4억 달러… 단위 10억), 대만 월매출 20줄·DRAM 23품목 정상. Nasdaq·관세청은 이 대화 자리에서 막혀 서버 첫 실행으로 확인.

## 정보원 소화 — 소화 카드·묶음·쓰임 (O-hq-정보원소화, 12/2 19:30) — `core/data/digest.py`
- 사건 장부의 글(kind `report`·`hankyung`·`blog`·`news`·`x`·`youtube`·`telegram`)을 Claude가 **한 번만** 읽어 소화 카드(비공개 `<장부>/cards/<날짜>.jsonl`): 분류·핵심 한 줄·근거 숫자 3개 이내·종목/산업 키·의견 변화·유효 기간. 읽기 순서 A → 한경 유료 → B → 이웃 블로그 → C → D, 하루 40건.
- 묶음: `am` 05:50(전날 18:00 뒤 — Paper·풍향계·Bridge·Picker) · `pm` 18:20(TOP100·Active ETF·저녁 점검) · `week` 토 06:00(SEOKONOMY) → 서버 `share/digest/<날짜>-<때>.json`, 읽기 `digest.get_digest(때)`. 앱은 원천을 따로 긁지 않고 묶음·카드만 읽는다.
- 쓰면 `digest.mark_used([카드 id], app, where)` — 발행물에 실제로 쓴 것만. 소스별 주간 쓰임은 `core/data/feeds/usage.json`(개수만), 4주 연속 0이면 off(예외 이웃 블로그·한경 유료·A 장문 증권사는 선생님께 먼저 알림), 다시 켜기는 `on` 목록 한 줄.

- **클라우드 세션 다리(ⓐ, 12/2 A 실행기)**: 서버 장부는 클라우드 Claude가 못 닿으니 서버 작업 `digest-sync`(04:55·05:55·17:25·18:25·토 06:05 + 우편함 감시)가 비공개 seoks-ledger `digest/`를 우편함으로 쓴다 — 읽기 줄 `digest/queue/latest.json` → 카드 쓰기 세션이 글을 읽고 `digest/inbox/<YYYYMMDD-HHMM>-<누가>.json`(카드 목록) 푸시 → 서버가 장부에 넣음(틀린 파일은 `inbox/bad/` + `.err`). 클라우드 앱은 묶음 사본 `digest/out/<날짜>-<때>.json`을 읽고, 쓴 카드는 `digest/inbox/<YYYYMMDD-HHMM>-<앱>.used.jsonl`(한 줄 `{card, app, where}`)로 남긴다. 서버에서 도는 앱(Bridge 묶음 등)은 `digest.mark_used`를 바로 부른다. 쓰는 법은 seoks-ledger `digest/README.md`.
