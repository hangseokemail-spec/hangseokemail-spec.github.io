# 공동 데이터 풀 (core/data/)

> **먼저 볼 곳: 자료 지도 [`CATALOG.md`](CATALOG.md)** (코드용 `catalog.json`) — 지금 풀에 무엇이 어디에, 어떻게 읽고, 어느 앱이 쓰는지, 마지막 갱신·막힌 것까지 한 장. `core/tools/catalog.py`가 원본에서 자동으로 만든다(서버 작업 `catalog` 매일 06:50·18:50). **새 기능·새 앱을 만들 때는 먼저 지도를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 작업을 켜거나 새로 받기 전에 `python3 core/tools/dup_check.py --on <작업>`으로 겹침을 보고, 예비라서 둘이 필요하면 이유를 `owners.json`에 적는다. 몇 분 사이에 같은 주소를 부르는 작업은 `once.py`로 원문을 함께 쓴다. 없는 자료가 필요하면 전략실에 원천 요청**(허브 `core/signal/hq/inbox/`, 틀 `core/signal/README.md` 2절).

## 새 원천이 들어올 때 정해진 순서 (상설, O-hq-자료지도 2026-12-03 — 선생님 "새로운 정보 오는 대로 데이터 풀에 채우고 앱들에게 잘 알리고")
원천(키·무료 API·새 사이트·새 수집기)을 붙이는 주문은 이 일곱 칸을 모두 지나야 끝난다. 회신 맨 위에 ①~⑦ 체크를 적는다.

- [ ] **① 서버 시험** — 서버에서 한 번(키 값은 어디에도 쓰지 않음, 이름·상태·건수·필드만) → `core/ops/probe_*.json`. 키는 서버 `/etc/seoks/secrets.env`, 이름은 `core/runner/secrets.example`.
- [ ] **② 공동 풀에 넣기** — 수집 작업 한 줄(`core/runner/jobs.json`)과 저장 경로: 큰 값은 서버 `/srv/seoks/data/<원천>/` 90일 → 드라이브 `AI/원장 보관/`, 허브엔 작은 요약(`core/series/*.json` 또는 `core/data/<원천>/status.json`). 저장 세 층은 `core/storage/README.md`.
- [ ] **③ 등록** — `consumers.json` `sources`에 원천 한 덩어리(name·code·keys·job·hub·feeds·consumers — 앱마다 `mode: shadow`로 시작) · `SOURCES.md` 1절·2절 표 한 줄 · 지표면 `core/series/registry.json`(`ledger.register()`). `consumers.json`에 맞지 않는 것(토스·리포트처럼)은 `catalog_extra.json`.
- [ ] **④ 지도 다시 만들기** — `python3 core/tools/catalog.py` → `CATALOG.md`·`catalog.json` 같이 커밋. '오늘 새로 들어온 것'에 떴는지, 분류가 맞는지 본다(틀리면 `catalog.py`의 `CAT_RULES` 한 줄).
- [ ] **⑤ 앱에 알리기** — 쓸 만한 앱마다 비공개 우편함 seoks-ledger `mail/<앱>/out/<YYYY-MM-DD-HHMM>-새자료-<이름>.md` 한 장: 무엇이 생겼나 · 경로 · 읽는 법(한 줄 예시) · 그 앱에서 쓸 곳 제안 · **그림자로 시작**(점수·화면은 각 앱 규칙). 할 일이 있으면 `core/orders/<앱>.md`에 주문 줄(실행 칸은 실제로 읽는 쪽 이름).
- [ ] **⑥ 점수 후보면 팩터 순환** — 같은 잣대 시뮬레이션 → 조금이라도 좋으면 편입 → 주기 평가 → 나빠지면 뺌(`core/factors/README.md`, 후보 `core/factors/candidates.md`).
- [ ] **⑦ 회신** — `core/orders/replies/<YYYY-MM-DD>-<HHMM>-<앱>-<주문>.md`(①~⑦ 체크 + 알린 앱 목록).

## 읽는 법 (앱은 원천을 직접 부르지 않고 풀만 읽는다)
- 시세: `core/data/prices.py` `get_daily` · `get_quote` — 규칙 `PRICES.md`
- 미국 상장사 기본 정보·한글 이름: `core/data/companies.py` `get([...])` · `name_ko(t)` — 표 `companies/us_profile.json`(받은 날 asof 칸, 최신 실적은 TOP100 표·레이더·series:sec)
- 지표·사건·일정(서버 장부): `core/data/ledger.py` `get_series` · `get_events` · `get_calendar` — 규칙 `LEDGER.md`
- 소화 카드·묶음: `core/data/digest.py` `get_digest` · `mark_used`
- 토스·한투: `core/toss/read.py` `load('<종류>')`만
- 원천별 강점·한계·앱별 가져가기: `SOURCES.md` · 리포트·MP는 `core/reports/SOURCES.md`
