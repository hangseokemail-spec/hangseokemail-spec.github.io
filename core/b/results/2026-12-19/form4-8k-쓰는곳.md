# 흐름표 밖 form4·8k — 쓰는 곳 붙이기 결과 (API 실행기, 2026-12-20 00:05 KST)

일감: core/b/inbox/done/20261219-1845-form4-8k-쓰는곳-붙이기.md (전략실 인계 20261219-1815 4번)

## 한 일
1. **요약판 코드 `core/data/sec_boards.py`(새, 표준 라이브러리, 토큰 0)** — 새로 모으지 않고 장부 사건만 읽는다.
   - `core/data/insider_board.json` = 종목별 최근 30일 Form 4: `n30`·`last`(장부 form4 공시 건수·마지막 공시일, 옵션 행사·보상 포함)
     + `buy_n·sell_n·buy_usd·sell_usd`(이미 받은 Finviz Form 4 장부 `fv_insider.json`의 장내 매수·매도 30일 합 — 매도는 10만 달러 이상 건만, note에 적음). 첫 판 854종목.
   - `core/data/k8_board.json` = 종목별 최근 90일 8-K(2.02 실적 제외) `[날짜, 항목 번호, SEC 원문]` 최대 8건. 첫 판 84종목.
   - **SEC 원문 XML은 다시 받지 않았다**: 매수·매도 구분(transactionCode P/S·금액)은 fv-insider가 같은 Form 4를 이미 풀어 둔 장부에 있어 그것과 맞춤(새 원천 수집 0, SEC 호출 0).
2. **서버 작업 `sec-boards`**(core/runner/jobs.json, fv-insider 바로 아래) — `after: feed-sec, fv-insider` + 예비 cron 화~토 09:50. 두 JSON을 커밋.
3. **TOP100 내부자 칸**(top100 저장소): `scripts/refresh_fund.py`가 `insider_board.json`을 읽어 행마다 `f4 {n30,last,win,asof}`, `index.html` `insLine`이 기존 30일 매수·매도 줄 아래에 "SEC Form 4 공시 최근 30일 N건 · 마지막 MM/DD (옵션 행사·보상 포함 전부)" 한 줄(내부자 자료가 없던 종목도 이 줄만 보임). 시험 pool-only 실행 71/100종목에 f4, 화면 함수 확인, textfit 점검 세로·가로·폰 들쭉 0. 실제 값은 서버 top100-fund 다음 회차가 채움(시험으로 바뀐 data는 되돌리고 올리지 않음).
4. **자산관리사 내부자 신호**: `core/wealth/score.py` `insider_lines()` — 판단 재료(feed.json, 비공개 장부·서버 자료 폴더에만)에 보유 종목만 골라 `kind: insider, level: info` 줄(장내 매수·매도 건수·금액, Form 4 공시 수, "사실 기록일 뿐 신호 점수는 아니다") + `insider` 묶음. 허브에는 보유가 안 남음(공개 파일은 시장 전체 요약). `wealth/app.js` feedBrief가 이 줄도 물어보기 재료로 넘기게 한 줄(+ `?v=20261219i`). 기존 시험 test_wealth 200·test_alerts 149 통과.
5. **레이더 사건 줄**: `core/radar/v3/gen.py`가 `k8_board.json`을 읽어 `D.k8`, `company.html` 3탭(9분기 추세)에 '공시 사건 8-K' 칸(날짜·항목 번호+짧은 이름·SEC ↗ 링크, 해석 없음) — 6칸 안 다섯째 자리라 늘 보임(6칸이 찬 회사는 맨 끝 그림 하나가 밀림). /tmp 시험 빌드 ABBV·AVGO·CRWD, PC 1366×900·폰 390 오류 0, 한 화면 그대로. 공개 화면은 서버 radar-rebuild 다음 회차(11:05·23:55)에 반영.
6. **흐름표** `core/data/flow.json` sources에 `sec-form4`(ledger_kind form4)·`sec-8k`(ledger_kind 8k) 두 줄, ignore_kinds는 그대로.

## 시험
- `python3 core/data/sec_boards.py --self-test` 통과(30일·티커 BRK.B=BRK-B·매수매도 합·2.02 제외·중복·90일)
- `python3 core/data/flow.py selftest` 통과, 실제 장부 7일로 evaluate → **'흐름표밖' 깃발 0**(form4·8k 둘 다 사라짐, 수집멈춤 깃발도 없음). flow_status.json은 서버 flow 다음 회차가 고침.

## 막힌 것·대안
- 없음. 참고: Form 4 매도는 Finviz 규칙상 10만 달러 이상만이라 소액 매도는 n30에만 잡힘 — 전부 필요하면 대안은 feed-sec가 Form 4 받을 때 XML의 P/S를 사건 metrics에 같이 넣는 것(feed_sec.py 수정, SEC 호출 늘어남 — 전략실 판단).
- `core/data/catalog.json`(자료 지도)에 두 파생 파일 줄은 넣지 않음 — 원천이 아닌 요약판이라 전략실이 필요하면 한 줄.
