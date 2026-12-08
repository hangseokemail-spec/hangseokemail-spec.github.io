# Flow 지표 신선도 — 결과 (B 실행기, 2026-12-08 17:53~17:59 KST)

## 진단(12/8 아침 판 asof)
- **정상(공개 지연·발표 주기 그대로)**: us10y·hy·lq_hy·effr 12/4 — FRED 일간은 하루 늦게 올라와(LAG 1) 미국 12/7 줄에는 12/4(금)가 실제 최신. 12/7 값은 미 동부 12/8 낮에 올라와 KST 12/9 06:05 판에 들어감. aaii 12/3(목 공개)·fed·nl 12/2(수 관측→목 공개)·nfci 11/27(금 관측→다음 주 수 공개)·bank 11/25(수 관측→9일 뒤 금 공개)·m2 10/1(월간, 약 55일 지연)·margin 10/31(FINRA, 다음 달 3주차) 모두 발표 주기상 맞음.
- **진짜 늦음**: vixts(FRED VIXCLS÷VXVCLS, LAG 1 — 야후 같은 날 종가가 풀에 있는데 안 씀), pc·fg(손 입력 — 풀 us_cboe에도 12/7 pc가 아직 없음 = 원천 시각 문제, CBOE가 장 뒤 늦게 올림).

## 한 일 (seoks a1b30fe·057137e, 허브 이 커밋)
1. **풀 연결표** seoks `data/pool_map.json` — 지표 15개 ↔ 풀 자리. 풀에 없는 것: effr(풀은 DFF뿐 — 정의가 달라 안 섞음)·m2·bank·nfci(풀 미등록)·aaii(봇 차단)·fg(풀 없음, fg_auto 그대로).
2. **collect.py가 풀 먼저** — seoks `scripts/flowpool.py`(허브 core/data/pool.py와 이름 겹침 피함):
   - FRED 계열: 허브 `ledger.get_series(['fred:<ID>'])`(서버에만 값) — 같은 날이면 풀, 풀이 더 새것이면 풀.
   - pc: `core/series/us_cboe.json` pc.total(손 입력보다 먼저, 지금 값과 날짜별로 같음 — 대조 0건 차이).
   - margin: `us_margin.json` — 손 입력보다 **새 달만**(지난 달은 반올림·발표 전년비 차이로 과거 점수가 흔들려 그대로 둠).
   - vixts: 마지막 거래일 한 줄만 공동 시세 풀 ^VIX÷^VIX3M 같은 날 종가(점수는 factors의 같은 transformed·scored) — 과거 줄·lag_days는 그대로(가중치 검증 안 흔듦).
   - 풀 없거나 실패하면 원천 그대로(수집 안 멈춤). 기록 `data/runs/pool_last.json`.
3. **서버 작업 `seoks-flow-sync`**(jobs.json): after feed-macro(FRED 06:05·18:05)·macro-more-daily·macro-more-weekly·macro-us + cron 18:40·22:40·06:15 → `actions_run.py collect --no-board`(숫자판·해석 안 만듦). 화~토 04:20~08:45는 `checks.py flow-sync-skip`으로 건너뜀 → 아침 풍향계 해석·브리프 잠금 숫자 안 건드림(late_fix.py는 숫자판 칸만이라 범위 밖 확인).
4. **신선도 표** seoks `data/runs/flow_fresh.json` — 일간은 영업일(같은 날 공개 vixts·fg·pc 0일, FRED 1일), 주간·월간은 발표 주기 허용 일수. 늦으면 '원천 문제(풀도 멈춤)'/'연결 문제(풀이 더 새것)'. 12/8 판 기준 시험: 늦음 = vixts·fg·pc(나머지 정상).
5. **다른 화면 훑기**: 브리프 Desk·Wind·Flow는 seoks series/latest/wind.json을 읽어 이번 고침으로 같이 최신화. 따로 받는 곳 = `core/brief/tools/numfill.py` 631줄(FRED fredgraph.csv 직접 — 풀 ledger로 바꿀 후보, 브리프 일감 12/9 몫). 레이더·자산관리사·TOP100은 Flow 지표를 따로 받지 않음(grep 0).
6. `core/WIKI.md` 풍향계 줄·`core/ops/automation_map.md` 한 줄.

## 못 한 것과 대안
- **서버 실검증 못 함**(B는 키·서버 없음 — collect 전체 실행 불가, 문법·단위 시험만). 대안: 오늘 18:40 첫 `seoks-flow-sync` 뒤 seoks `data/runs/pool_last.json`의 src가 '공동 풀'인지·`flow_fresh.json` late 확인(전략실 실행기 1분).
- **늦음 → hq 편지 자동**: flow_fresh.json까지만. 대안: 허브 신선도 감시(core 감시)가 seoks `data/runs/flow_fresh.json` late를 읽어 편지 — 감시 코드 소유가 전략실이라 넘김.
- **CATALOG 줄**: catalog.py가 만드는 파일이라 손으로 안 고침 — 다음 catalog.py 실행 때 seoks-flow-sync가 잡히는지 확인.
- **풀 등록 요청**: fred:EFFR·M2SL·TOTBKCR·NFCI·VXVCLS를 feed-macro에 더하면 풍향계 FRED 직접 호출이 0이 됨(전략실 판단).
- fg·aaii는 풀에 원천이 없음 — fg_auto(KST 17시 무렵 기사) 그대로. 대안: fg를 18:40 sync 전에 fg_auto가 돌도록 시각 맞춤.
