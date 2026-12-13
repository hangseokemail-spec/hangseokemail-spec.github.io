# 검증된 보조 신호(xsig) — 스스로 나아지는 차트의 규칙

2026-12-13 석스님: "트레이딩뷰 에디터 픽 … 의미가 있으면 우리꺼에 적용", "후보 고르기부터 Claude·GPT 각자 → 합쳐서 Fable 포함 협의", "chart 전체에 일괄 반영 … 어딘 되고 어딘 안되게 하지 말고", "1달에 한 번 새로운 방법을 능동적으로 찾아 백테스트하고 좋으면 자동 반영", "새로운 거 들어오면 팝업이나 링크로 자세히 설명", "차트 표기도 보기 좋게".
협의 기록: `core/council/2026-12-13-chart-ta/`(brief·F1 Fable·G1 GPT·final 의장 최종안). 이 문서는 final.md를 코드와 이어 적은 것이다. 규칙을 바꾸려면 협의(Claude·GPT·Fable)를 다시 거치고 여기와 등록부 `changes`에 남긴다.

## 1. 한눈에
- **한 파일**: 등록부 `chart/data/xsig_registry.json`. 신호마다 상태 `shadow`(그림자 — 계산·기록만, 화면에 안 보임) / `shown`(표시) / `retired`(내림) / `rejected`(기각).
- **한 계산**: `chart/tools/xsig.py` — 수식은 백테스트 코드(`chart/tools/tvpicks.py`)의 함수를 그대로 불러 씀 → 화면 값 = 검증한 값.
- **한 화면 조각**: `chart/xsig.js` — Picker 종목 화면·Picker TOP10·브리프 Chart 탭(목록·가운데 차트)이 모두 이것만 씀. 끄기·켜기도 한 곳.
- **자동 올림은 꼬리표·차트 표시·설명까지만.** 판정·TOP10 순서·모델 특징은 이 길로 바꾸지 않는다(그건 MONTHLY.md 1~2단계의 표본 밖 채택 규칙).

## 2. 매일(서버 chart-daily, 코드만)
`engine.py` → 종목마다 `xsig.compute()` → `data/t/<티커>.json`의 `xsig` 칸 `{id: {on, last, n60, status, rev, asof, days}}`, `index.json` 줄의 `xs`(오늘 켜진 표시 신호 id), 그날 켜진 종목 전부(그림자 포함)를 `data/xsig/log/<기준일>.json`에. 계산이 실패하면 그 종목은 `err`만 남고 화면엔 아무것도 안 나옴(그날 숨김).

## 3. 화면(chart/xsig.js)
| 자리 | 무엇 |
|---|---|
| Picker 종목 머리(#h-chips) · 브리프 가운데 판 머리 | 오늘 켜진 표시 신호 꼬리표(◆ 짧은 이름) + '검증 현황' 단추 |
| Picker 차트(lightweight-charts) | 최근 130봉 켜진 날 ■(매수 쪽 아래 호박색 #e8590c, 경고 쪽 위 청록 #0c8599). 이름은 마지막 날에만, 범례에 항목(누르면 설명) |
| 브리프 가운데 SVG 차트 | 같은 색 ◆, 이름은 그림 위에 쓰지 않고 범례에(계획선 이름표와 겹치지 않게) |
| Picker TOP10 줄 · 브리프 매수/매도 목록 줄 | 작은 ◆ 점(마우스·누르면 이름과 설명) — 줄 배치가 깨지지 않게 |
| Picker TOP10 머리 · 브리프 Chart 위 띠 | '검증 현황' 단추 |
- 색·모양은 기존 매수 콜(분홍 ▲)·매도 콜(파랑 ▼)·패턴(보라 ●)과 겹치지 않게 골랐다. 팝업은 PC 가운데 카드, 모바일 아래에서 올라오는 시트, 다크 모드 대응.
- 팝업: 이번 회차 요약 숫자(후보·표시·그림자·기각) → 신호별 무엇·어떻게 읽나·검증 표(표본 안/밖, 빨강 +/파랑 −)·해마다 부호·지금 상태 까닭·한계·수식·출처 → 기각 목록과 까닭 → 바뀐 내역.
- 새로 표시된 신호가 생기면(`shown_at`) 기기마다 한 번 자동 팝업(localStorage `seoks-xsig-seen-v1`).
- **끄기**: 등록부 맨 위 `"display": "off"` → 전 화면 꼬리표·차트 표시 숨김(검증 현황 단추와 팝업은 남음). 신호 하나만: 그 신호에 `"hide": true`.
- 화면 확인: 바꾼 뒤 PC(1280·1400)·모바일(390) 스크린샷으로 본다(12/13은 가짜 '표시' 등록부로 꼬리표·◆·팝업 모양을 확인).

## 4. 매달(Picker 월간과 같은 주기)
1. **후보 찾기(AI, MONTHLY.md 2-4)**: Claude와 GPT 아스트라 6.3이 따로 후보를 고른다(GPT 의뢰엔 우리 원자료 경로만 — 허브 `chart/`, 공동 풀, 드라이브 `AI/Seoks App` — 애매한 외부 검색 금지). 합쳐 최대 5개. 새 수식은 `tvpicks.py`에 `ind_<이름>(d[, spy]) → {칸: Series}`로 넣는다(원문 Pine 대신 설명 기준 자체 구현).
2. **사전 등록**: `chart/db/xsig/prereg/<YYYY-MM>.json`을 **먼저 커밋**. 후보마다 `id, name, short, plain, side(buy|warn), func, col, kwargs, spy, gt(연속값이면 문턱), horizon(20|60 하나), expect_sign, min_effect_pct, variants(파라미터 변형 수), what, how, limits, formula, params, source{title,author,url,picked_by}`. 커밋 안 됐거나 커밋 뒤 고친 파일이면 관문이 멈춘다.
3. **관문(서버, 코드)**: `python3 chart/tools/xsig_gate.py chart/db/xsig/prereg/<YYYY-MM>.json` — 아래 기준 모두 통과 → 등록부에 `shadow`(내일부터 그림자), 하나라도 미달 → `rejected`(미달 항목이 까닭). 결과 `chart/db/xsig/gate/<YYYY-MM>.json`.
4. **실시간 채점(서버, 코드)**: `python3 chart/tools/xsig_track.py` — 그림자·표시 신호의 실제 성적을 `live`에 쓰고 규칙대로 내림/올림 준비. 결과 `chart/db/xsig/track/<YYYY-MM>.json`.
5. **올림 검토(AI)**: `live.ready`인 신호만 GPT·Fable에 검토를 받아 기록(`core/council/<날짜>-xsig-<id>/`)을 남기고 `xsig_track.py --promote <id> --review <기록 경로>` → `shown`(세 화면 동시, 석스님께 새 신호 팝업).

## 5. 기준(등록부 thresholds — 바꾸면 협의 + changes)
| 단계 | 기준 |
|---|---|
| 관문(C2) | 주 기간 날짜 고정효과+분기 군집 \|t\| ≥ max(3.3, 양측 0.05/N의 z) · 표본 안(2004~16)·밖(2017~) 각각 \|t\| ≥ 2.5 같은 부호 · 섹터 조정 안·밖 \|t\| ≥ 2.5 · 연속 사건 첫날만 안·밖 \|t\| ≥ 2.0 · 해마다 같은 부호 ≥ 70% · 효과 60일 ≥ 0.4%p(20일 ≥ 0.2%p) · 사건 있는 분기 ≥ 12 · 룩어헤드 검사·1000봉 값 일치 통과. 통제: RSI14·200일선 거리·12-1 모멘텀·20일 변동성·RSI<30·RSI>70 + 대조군 20일 신저가·1일 −2σ 급락 |
| 그림자 → 표시(C3·C4) | 그림자 6개월 이상 · 결과 확정 독립 사건(같은 종목 주 기간 간격) ≥ 300 · 6개 달 이상 · 섹터 조정 평균이 예상 부호 & ≥ 최소 효과의 절반 · 진입 달 군집 t ≥ 2.0 · GPT·Fable 검토 기록 |
| 내림(C5) | 실시간 150건 이상에서 반대 부호 \|t\| ≥ 1.0, 또는 표시 중 최근 12개월(50건 이상) 부호 반전, 또는 그림자 18개월에도 올림 미달 → `retired`, 재등록은 6개월 뒤 |
| 누적 검정 수 N | 초기화하지 않음. 후보 × 변형 수만큼 더함(2026-12 시작 50) |
| 이미 본 자료(C7) | tsv_bull·kalman_dn은 2026-12-14 이후 새 자료로만 판정. 가장 빠른 판정 2027-06 이후(독립 300건이면 2027-09 무렵 [추정]) |

## 6. 실행 자리·자원
- 서버 실행기(`core/runner/jobs.json`, 지휘 본부가 고침): 매일은 chart-daily 안(추가 메모리 작음, 커밋 경로 `chart/data`에 기록 포함). 매달 관문·채점은 밤 21~13시, 메모리 상한 1.0GB(종목마다 필요한 칸만 float32로 쌓고 원자료는 바로 버림).
- 깃허브 Actions 정기 실행은 쓰지 않는다(12/10 규칙). 2026-12 회차 백테스트만 일회성으로 `core/heavy`(tvpicks·tvpicks_robust)를 썼다.

## 7. 2026-12 회차 결과(첫 회차)
후보 14개(Claude 7 + GPT 7) · 검정 50건 · **공식 채택 0** · 그림자 2(거래량 흐름 강세 엇갈림 tsv_bull, 이례적 급락 kalman_dn) · 기각 12. 결과 `chart/db/tvpicks/result.json`·`result_robust.json`. 추세 상태 지표는 모두 200일선 단순 규칙(표본 밖 샤프 0.93)을 못 넘음.

## 7-2. 2026-12 변곡점 회차(turnpts) — 매수·매도 시점 각각
석스님 12/13 "전체를 맞추는 거 말고 변곡점 찾는 방법, 매수 매도 시점 각각". 후보 Fable·아스트라 각자 → 백테스트 Opus 2명 → 결정 Fable·아스트라 → 구현 Opus·검증 아스트라. 자세한 로직·숫자·명령은 **[chart/TURNPTS.md](TURNPTS.md)**, 결론 원문 `core/council/2026-12-13-turnpts/final.md`.
- 후보 33개(매수 19·매도 14, 종목 26·시장 7) · 사전 기준 통과 0 → **차트 표시 0**. 그림자 1(`panic_rebound_loser`, 화면 0·기록만), 기각 32. 누적 검정 N 50 → 110(1차 +42, 2차 +17, hold_warning +1).
- 등록부: `rounds[]`에 `kind: "turnpts"` 회차(`screen` = 팝업 문구 원문), `signals[]`에 `round: "2026-12-turnpts"` 34개. 첫 회차 팝업 영역은 `round` 없는 신호·`kind` 없는 회차만 그리므로 그대로다. 앞으로 월간 관문(`xsig_gate.py`)이 붙이는 회차·신호는 이 칸이 없어 첫 회차 영역에 섞인다(지금과 같음).
- `track: "council"` = 판정 규칙이 협의 기록에 따로 있는 신호 — `xsig_track.py`가 자동 채점·올림·내림을 하지 않고 `--promote`도 거절. `panic_rebound_loser`(재판정: 등록 뒤 새 독립 공포 국면 3회 이상, 자동 승격 없음 — 독립 국면 정의 12/13 동결: 기록의 `mkt.panic_rebound_loser.state`가 참인 날들의 묶음이 한 국면, 꺼진 뒤 20거래일 넘게 지나 다시 켜지면 새 국면, 2026-12-14 뒤 기록만, `state: null`은 켜짐 아님)와 `hold_warning`(status `prereg`, 2026-12-14 이후 자료만, 판정: 24개월 경과 + 독립 2,000건·분기 12 이상이 둘 다 찬 첫 분기 말 한 번).
- 매일 기록: `panic_rebound_loser`는 ^VIX·전 종목 시장 폭이 필요해 `compute()` 대신 `engine._finish` 끝에서 `xsig.panic_shadow_day()`를 한 번(종목 선택 `panic_pick` — 기준일 이하로 자른 뒤 300봉 이상·묵은 종목 제외, 추가 메모리 약 1.3MB, 0.1초) → `data/xsig/log/<기준일>.json`의 `on.panic_rebound_loser`·`mkt.panic_rebound_loser`. 종가·VIX는 기준일 이하로 자르고 결과 날짜 = 기준일 검사, `shadow_start` 전엔 기록 안 함. VIX·시장 폭 결손·계산 실패는 `state: null` + `reason`(안 켜짐 `false`와 구분), 같은 기준일 재실행이 실패면 기존 정상 기록 보존, 로그 파일은 임시 파일 → `os.replace`(모든 xsig 로그 공통). 검사 `tests/turnpts_shadow_consistency.py`(원식·운영 경로 일치, 불일치 0)·`tests/turnpts_shadow_ops.py`(결손·보존·원자적 쓰기).
- 월간에 몰아 계산하는 법(재판정 준비·기록이 빠졌을 때): 로그의 `mkt…state` 참인 날로 등록 뒤 공포 국면을 센다(위 동결 정의로) → 3회 이상이면 `on…` 종목·날로 `turnpts.py` 틀의 P2·P1을 계산해 협의. 빠진 날은 공동 시세 풀로 같은 식을 그 구간만 다시 돌려 메운다.
- 변곡점 **참고(검증 미달) 표시**(2026-12-14, ref_final.md): xsig 길이 아니라 따로 — 등록부 `ref_display`·`ref` 칸, 종목 파일 `ref`·index `rf`, `tools/xref.py`, 화면 `xsig.js` ref… 함수(속 빈 무채색 ◇·□). xsig `shown`·콜·순위·점수·검증 사건에 안 섞음. 자세히 [TURNPTS.md 14절](TURNPTS.md).

## 8. 파일
`chart/data/xsig_registry.json`(등록부) · `chart/tools/xsig.py`(매일 계산) · `xsig_gate.py`(월간 관문) · `xsig_track.py`(실시간 채점·올림/내림) · `tvpicks.py`(수식·백테스트 원본) · `tests/xsig_consistency.py`(1000봉=전체 값 일치) · `tests/tvpicks_lookahead.py`(룩어헤드) · `chart/xsig.js`(화면) · `data/xsig/log/`(매일 켜진 종목) · `db/xsig/prereg|gate|track/`(월간 기록) · 변곡점 회차 `chart/TURNPTS.md`·`db/turnpts/`·`tools/turnpts*.py`·`tests/turnpts_shadow_consistency.py`·`tests/turnpts_shadow_ops.py`.
