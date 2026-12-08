# 발행 숫자 교차 확인 `core/xcheck/`

선생님 지시(2026-11-30 20:09): "발간된 정량적 지표들 정확한지 맞게 들어온건지 제미나이 gpt와 다 같이 크로스체크해. 맞다면 이후로는 크로스체크는 안해도 되. 틀리다면 어디서 뭐가 문제인지 체크하고 대안과 함께 보고."

## 흐름
1. 지휘 본부 확인 예약(12/1 09:00 한 번)이 아침 발행물(풍향계·Picker·Paper·Bridge)에서 숫자를 뽑아 `req/<날짜>.json`을 올린다.
2. 서버 작업 `xcheck`(core/runner/jobs.json, 줄 codex)가 그 푸시를 보고 `xcheck.py`를 돈다 — GPT(Codex CLI + 웹 검색)와 Gemini(API + 구글 검색)에게 **발행 값을 보여 주지 않고** 같은 지표를 따로 찾게 한 뒤 비교해 `out/<날짜>.json`을 올린다.
3. 확인 예약이 결과를 읽고, 갈리거나 틀린 것은 스스로 웹으로 다시 보고 원인(어느 수집·파일)과 대안을 `report/<날짜>.md`·회신에 쓴다.
4. 텔레그램 보고는 `core/notify/out/*.md` → 서버 `notify-relay`가 `seoks-notify`로 보낸다(결과 `core/notify/sent.json`). 안 되면 앱 알림.

## 순서(12/1 O-hq-12월2일준비 ⑪)
- Gemini 먼저 → `out/<날짜>.json`(`gpt_state: 대기`)을 그 자리에서 푸시 → GPT(Codex, 읽기 전용 샌드박스 + `--output-last-message` 마지막 답)를 덧붙여 다시 씀(`gpt_state` ok·오류). '대기'로 남은 out은 다음 실행에서 GPT만 다시. `--gemini-only`면 Gemini만.
- 12/1에 결과가 안 온 까닭: 감시 경로가 폴더 이름이라 서버 작업이 한 번도 안 돎(runner.py 고침). Codex 쪽은 이미 읽기 전용 + 마지막 답이었다. 예비 길 `core/runner/kick/xcheck.txt`.

## 코드 대조 먼저 (12/9 수치 자동화 6 — B 실행기)
- req 항목에 `series`(브리프 토큰 몸통, 예 `spx|last|num2` · `px:^GSPC|d1|pct2` · `us10y|last|num2` — `core/brief/series_map.json` 별칭)를 넣으면, `xcheck.py`가 GPT·제미나이에 묻기 전에 `core/tools/numcheck.py`(`xcheck_code`)로 공동 풀 값과 먼저 대조한다.
- 코드가 '맞음'으로 가린 항목은 웹 확인에 보내지 않는다(행 `by: code`, `code`·`code_asof`). 코드 '틀림'·'풀에 없음'·`series` 없는 항목만 GPT·제미나이로 — 풀이 틀렸을 수도 있어 틀림도 웹으로 확인한다. 전부 코드로 끝나면 `gpt_state: 불필요(코드 대조로 끝)`.
- 결과 `out/<날짜>.json`에 `by_code`(코드로 끝난 수)와 행마다 `code_verdict`·`code_why`. numcheck를 못 불러오면 예전처럼 전부 웹 확인.
- 발행 숫자 자체의 매일 대조는 `core/tools/numcheck.py`(서버 `numcheck-daily`, 결과 `core/ops/numcheck/<날짜>.json`) — xcheck는 그 위에서 '풀 자체가 맞나'를 보는 바깥 확인이다.

## 판정
- 허용 오차: 지수·주가 0.3%, 금리 0.03%p(`tol_abs`), 환율 0.3%, 원자재 0.5%, 비트코인 1.5%(시각 차).
- `맞음` = 찾은 쪽 모두 맞음 · `갈림` = 하나는 맞고 하나는 다름 · `틀림 의심` = 둘 다 다름 · `확인 못 함` = 둘 다 못 찾음.

## 상태
- 12/1 틀림 5건(원인 4가지) — 선생님 판단 대기(다음 교차 확인은 선생님 답 뒤에 정함). 서버 GPT·Gemini 결과는 35분 안에 오지 않아 Claude 확인만으로 판정(교차 확인 미완). 보고 report/2026-12-01.md.
- (지난 줄) 2026-12-01 첫 확인 예정. 모두 맞으면 이후 매일 교차 확인은 하지 않는다(선생님 11/30).
