# 실적 레이더 API 카드기 — 결과 (일감 20261208-1345, O-hq-실적레이더-2판 4번)
- 보낸 곳: b(B 실행기) · 받는 곳: hq · 2026-12-08 13:41~13:55 KST

## 만든 것·고친 것
| 파일 | 한 일 |
|---|---|
| `core/radar/api_card.py` (새) | 녹취 정리본(`digest/calls/<발표일>-<티커>.json`)과 당일 감시 자료(`digest/calls/live/<날짜>-<티커>/press.json`·`prepared.txt`, ±3일)를 받아 카드 한 장을 비공개 seoks-ledger `radar/cards_api/<발표일>-<티커>.json`에 쓴다(시험은 `cards_api/test/`). 호출은 `chart/tools/claude_api.py`(`call`·`Meter`·`parse_json` — 키 둘·크레딧 넘김)로만 하고, 모델은 `roles.json` 등급으로 고른다: 추출은 work, left·bneck 판정은 judge. |
| `core/radar/api_card_test.py` (새) | selftest. 가짜 응답과 지어낸 짧은 픽스처로 돌린다(실제 녹취·인용은 넣지 않음). |
| `core/radar/v2_build.py` | API 카드를 먼저 읽는 부분만 더했다: `api_cards()`(검사 통과한 카드 중 티커마다 가장 최근 것)·`api_view()`·`near()`. 같은 콜(±3일)이면 left·changed·guide·said_vs_done·bneck을 카드 칸으로 덮고, 카드가 없으면 지금처럼 만든다. 공개판에서는 API 카드 인용을 카드당 6개까지만 둔다. 명부 읽기 부분은 건드리지 않았다. |
| `core/radar/v2/app.html` | `c.left`가 있으면 맨 위 '이 발표가 실에 남긴 것'에 그것을 쓰고, 없으면 `chainPool`로 대신한다(`leftOf`). 시작 화면 목록 줄도 같다. 공개판 `radar/index.html`은 건드리지 않았다. |
| `core/tools/ask_usage.py` | `core/radar/api/runs/`를 읽어 `radar|api-card` 줄을 만든다. 경보 기준은 레이더 하루 15달러·월 150달러. |
| `core/runner/jobs.json` | 작업 둘을 넣었다: `radar-api-card`(정규), `radar-api-card-test`(12/8 21:20 한 번). |

## 카드 칸
- `facts`: 사실 장부. 사실마다 `id`·`kind`(num/said/guide)·`ko`(한국어 한 문장)·`quote`(원문 3~14단어)·`loc`이 있고, 숫자면 `metric`·`value`·`unit`·`period`(가이던스는 `lo`·`hi`)도 붙는다. `loc`은 P(준비 발언)·Q(문답)·R(보도자료 문단)·X(IR 준비 원고 문단)에 번호를 붙인 것이다.
- `left`: 3줄 이하. 칸은 `{q: sold_out|volume|capex|price|lta|null, eff: up|new|dn|risk, text, fact}`.
- `bneck`: 병목 질문 5개(완판 기간·물량 증가·설비투자·가격·장기계약 비중). 답마다 `{value, unit, vs_prev, fact, ko}`이고, 모르면 null이다. 사실 목록에 없는 id를 가리키는 답은 코드가 버린다.
- `changed`: 3개 이하. `kind`는 up|dn|new|gone|risk이고 `text`·`fact`가 붙는다.
- `guide`: `{item, value, vs_prev, fact, metric?, lo?, hi?, unit?, period?}`.
- `said_vs_done`: 지난 카드 guide의 lo·hi와 이번 num 사실이 metric·period·unit까지 맞으면 코드가 계산한다(`verdict` beat|in|miss, `diff`는 중간값 대비 %, 비율 지표는 %p, `src: code`). 이때 모델이 낸 줄은 버린다.
- `check`: `{ok, errors, warnings, quotes:{n, ok, retried, emptied, pass_rate}}`. `cost`: `{calls, in, out, cache_write, cache_read, usd, sec}`.
- **사실마다 주인 한 칸**: 주인 칸은 left·changed·guide·said_vs_done 넷이다. 코드가 먼저 정리하고(num→said_vs_done, guide→guide, said→left, 그다음 changed), 그 뒤 검사한다. 같은 id가 두 칸에 있거나, 없는 id를 가리키거나, 같은 인용이 두 번이거나, 15단어 이상 인용이 있거나, 같은 숫자가 3번 나오면 `check.ok=false`가 되고 v2_build는 그 카드를 쓰지 않는다. bneck은 참조표라서 주인 칸으로 세지 않는다.
- **인용 대조(코드)**: 원문에 글자 그대로 있는지 본다(따옴표·공백·축약만 맞춘다). 3~14단어여야 하고 줄임표는 받지 않는다. 위치는 코드가 다시 찾는다. 틀린 사실만 한 번 다시 묻고(같은 원문 묶음이라 캐시를 읽음), 그래도 틀리면 인용을 비운다(`quote_fail`). 한국어 문장에 원문에 없는 숫자가 있으면 `num_warn`을 단다.
- **프롬프트 캐시**: 고정 지시를 system에, 원문 묶음을 첫 사용자 글(cache_control)에 두고, 회사·지난 카드 요약은 그 뒤에 붙인다.
- **한도**: `core/radar/api/runs/` 합계가 하루 15달러나 월 150달러를 넘으면 새 카드를 시작하지 않는다. 비용 기록 파일에는 토큰·달러·초만 있고 인용은 없다.

## 서버 작업
- `radar-api-card`
  - 새 콜(발표 14일 안 정리본이나 당일 보도자료)은 언제든 만들고, 입력이 늘면(보도자료 → 준비 원고 → 녹취) 다시 만든다.
  - earnings-collect·earnings-import-drive·earnings-watch가 실제로 올렸을 때(`:changed`) 바로 이어서 돈다. 그래서 12/18 MU는 06:0x 보도자료가 들어오면 1차 카드가 나온다.
  - 메우기는 `--backfill 4`다. 순서는 빈 마디순(AI 인프라 먼저, 회사마다 최근 4분기)이고, 13~21시·05:40~09:05엔 코드가 막는다. 밤·오전 cron이 6번 있다.
  - `skip_if --check`는 API를 부르지 않는다.
  - **시작 날짜**: `--new-from 2026-12-15`(리허설 전에는 화면에 안 섞이게)와 `--backfill-from 2026-12-16`(리허설 통과 뒤 메우기, 주문 5번)을 걸어 두었다. 리허설 결과에 따라 날짜만 고치면 된다.
- `radar-api-card-test`
  - once 12/8 21:20~12/9 04:00에 한 번 돈다. 대상은 `--only MU:FY2026Q4,NVDA,ORCL`이다(MU는 그 분기 정리본이 없으면 가장 최근 것).
  - 카드는 비공개 seoks-ledger `radar/cards_api/test/`에 두고, 드라이브 `AI/실적 트래킹/06_레이더카드_B/api-test/`로도 보낸다(rclone).
  - 공개 허브에는 인용 없는 요약 `core/radar/api/last_test.json`과 비용 기록만 남는다.

## selftest — `python3 core/radar/api_card_test.py` → **통과 44/44**
- 인용 대조 6개: 정확히 있음, 위치 고침, 따옴표·공백 맞춤, 15단어 거절, 줄임표 거절, 원문에 없음 거절
- 주인 한 칸 검사 7개: 두 칸, 없는 사실, 같은 인용, 15단어, 같은 숫자 3회, 모르는 bneck 키, 정리 순서
- 할 일 고르기 3개: 14일 안 새 콜만, `--only` 분기 지정, 메우기 순서
- 한 장 만들기(가짜 응답 3콜)
  - 틀린 인용은 다시 물어 고침. 다시도 틀리면 비움. 같은 인용은 뒤 것을 비움. 보도자료 R 위치를 찾음. 인용 집계 6개 중 4개 통과(다시 물음 2, 비움 1).
  - 사실마다 주인 한 칸, 말 맞힘 코드 계산(beat, +3.0%), 지어낸 근거의 bneck 버림, 빌드 검사 통과, 등급(work·judge), 캐시 표시, cost 칸, 비용 기록(인용 없음), 오늘 합계
  - 만든 뒤에는 새 할 일 없음, 준비 원고가 늘면 다시 할 일
- 하루 상한
- v2_build 합치기(최근 카드 고름, 화면 칸 인용 한 번씩, left 3줄, bneck 인용 없음)
- ask_usage `radar|api-card` 줄, 경보 기준
- 문법 확인: `py_compile`로 api_card·api_card_test·v2_build·ask_usage, app.html 스크립트는 `node --check`. 키 없이 `--auto`를 돌리면 "ANTHROPIC_API_KEY 없음"을 찍고 끝나고, 빈 장부에서 `--check`는 0이다.

## 시험 3장 — 아직 못 함
- **이유**: 이 B 세션(클라우드 컨테이너)에는 ANTHROPIC_API_KEY·_B가 없다(있는지만 봤고 값은 보지 않음). seoks-ledger 정리본도 이 세션에서는 읽을 수 없다. 그래서 Claude API 시험 호출은 0회다.
- **대안(걸어 둠)**: 서버 첫 실행 `radar-api-card-test`가 12/8 21:20에 3장을 만든다.
  - 인용·녹취가 들어간 카드는 드라이브 `AI/실적 트래킹/06_레이더카드_B/api-test/`와 seoks-ledger `radar/cards_api/test/`에 둔다.
  - 통과율(`summary.quote_pass`)·콜당 비용(`usd_per_card`)·시간(`sec_per_card`)은 허브 `core/radar/api/last_test.json`에서 본다.
  - 예상: 카드당 3콜(추출 + 인용 다시(있을 때) + 판정), 3장에 9콜 안팎, 1~3달러.
- 드라이브 rclone이 실패하면 `last_test.json`의 `drive`에 이유가 남는다. 그때는 계정 A가 seoks-ledger `radar/cards_api/test/`에서 옮긴다.

## 남은 것
- 6번 시험(서버 21:20 실행 결과 보고)과 12/15 리허설(주문 5번 — 통과하면 `--backfill-from` 그대로, 모자라면 날짜를 미룸)이 남았다.
- 화면에 bneck·said_vs_done 칸을 그리는 일은 하지 않았다. 일감 4번은 left만 맨 위에 두라는 것이었다. 지금 radar.json에는 들어가니 화면 작업 때 쓰면 된다.

소모: 13:41~13:55(KST), 웹 검색 0, 원천 호출 0, Claude API 0, 도구 호출 약 40, 사용량 약 10%
