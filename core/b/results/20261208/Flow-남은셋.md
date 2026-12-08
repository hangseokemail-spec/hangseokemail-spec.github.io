# Flow 신선도 남은 셋 — 결과 (B 실행기(즉시), 2026-12-08 18:02~18:05 KST, O-hq-Flow신선도 2)

## 1. 늦음 자동 편지 — 됨
- 새 도구 `core/tools/flow_late.py` + 서버 작업 `flow-late`(jobs.json, cron 19:20·23:20 KST = seoks-flow-sync 18:40·22:40 뒤, 토큰 0).
- 서버 seoks 사본(`$RUNNER_ROOT/repos/all/seoks@main/data/runs/flow_fresh.json`, 없으면 공개 주소)의 `late`가 오늘 18시 뒤 판에서도 남으면 `core/signal/hq/inbox/<시각>-Flow-늦음.md` 한 장 — 지표마다 '원천 문제'/'연결 문제' 구분 + 대안. 하루 한 장(`state/flow_late_seen.json`).
- 시험(--dry, 18:01 판): fg·pc 둘 다 '원천 문제'로 편지 본문 확인. 오늘 19:20 첫 실행이면 실제 편지 한 장이 갈 것(fg·pc가 그때도 늦으면).

## 2. FRED 5계열 풀 등록 — 됨(값은 다음 feed-macro부터)
- `core/data/feed_macro.py` FRED_SERIES에 EFFR·M2SL·TOTBKCR·NFCI·VXVCLS(17 → 22개). 처음 받을 때 2015~ 전체.
- `core/series/registry.json` 다섯 줄 먼저 등록, `python3 core/tools/catalog.py` 돌려 CATALOG 갱신. jobs.json feed-macro note 고침.
- seoks `data/pool_map.json`: effr·m2·bank·nfci → `fred:<ID>` 풀 연결, `pool_only` 규칙 한 줄.
- seoks f141b83: `collect.fred()` → `scripts/flowpool.fred_first` — **서버에서 허브 feed-macro가 5시간 안에 성공했고 풀에 2021-06-01부터 있으면 풀만, FRED 호출 안 함**. 아침 창·GitHub 작업·풀 미등록 계열은 직접 그대로(수집은 안 멈춤). 기록 `data/runs/pool_last.json`의 `_pool_only`·`_direct`.
  - 5시간: 18:05 feed-macro → 18:40·22:40 sync는 풀만, 06:05 → 06:15 sync도 풀만. 아침 05:56 판(keys-work-auto)은 18:05 판이 12시간 묵어 직접(밤사이 FRED 새 값 놓치지 않게).
  - 시험: 가짜 풀로 EFFR은 풀만(직접 호출 0), SOFR(풀 없음)은 직접 — 확인.

## 3. 브리프 숫자 풀 전환 — 바꿀 것 없음
- `core/brief/tools/numfill.py` 본 경로(159줄 `fred:`)는 이미 `ledger.get_series` = 풀. 631줄 fredgraph.csv는 `build_fixture`(서버 밖 **시험용 풀**을 만드는 `fixture` 명령) 안이라 발행 경로 아님 — 그대로 둠(서버 밖엔 장부가 없어 시험엔 원천이 필요).

## 아직 FRED 직접인 곳(풍향계)과 대안
- liq2(유동성 2판, START 2012 — 풀 역사 2015~라 직접): BAA10Y·DTWEXBGS·DGS2 등 8계열. 대안: feed-macro 첫 수집 시작을 계열별 2012로(새 계열만, 한 번).
- 자금시장 경보 SOFR·TGCRRATE·IORB·IOER: 풀 미등록. 대안: feed-macro에 SOFR·TGCRRATE·IORB 셋 더하기(IOER는 2021 끝난 계열 — 직접 한 번만).
- factors.py 원자료(VIXCLS÷VXVCLS 등, 2000~ 역사): 풀 역사가 짧아 직접. 대안: factors가 저장된 data/factors/<키>.json 위에 풀 최근 값만 덮기.

## 확인할 것(서버)
- 다음 feed-macro(12/9 06:05) 뒤 status.json fred_rows_added가 크게 뛰는지(새 5계열 2015~), 그다음 seoks-flow-sync 뒤 `pool_last.json` `_pool_only`에 LAG 10계열이 들어오는지.
