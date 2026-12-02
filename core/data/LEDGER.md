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
- 출처 등급 A 인뎁스·증권사 장문 / B 일반 리포트 / C 기사 / D SNS — 고정.
- 공통 종목 키 `core/data/symbols.json`(`python3 core/data/ledger.py symbols`): 시총 100위 + 모델 ETF(12/2 162개). axis(ai·semi·cyber)는 4번 논리 카드, cik는 3번 feed-sec이 채운다.
- 서버 밖(클라우드 대화)에서는 `core/data/store/`(깃 제외)에 쌓인다 — 시험용.
- 점검: `python3 core/data/ledger.py selftest`·`status`.
- 채우는 쪽(3번): `feed-sec`·`feed-macro`·`feed-industry`·`feed-reports`.
