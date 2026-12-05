# 어닝콜 전문 수집 — 규칙 원본 (주문 O-hq-어닝콜수집, 2026-12-05)

석스님: "시총 60위까지는 어닝콜 전문을 수집해 보려고 해. 가장 중요한 등급의 고급 자료가 될 듯" · "어떤 루트를 통해서 수집했는지 다 기록 … 자동화 시킬 수 있는지 여부를 파악" · "이렇게 해도 안 되면 나한테 말하면 내가 긁어다 줄게".
**받는 자리는 계약대로**(프로젝트 문서 `claude/어닝콜-받는자리-계약-2026-12-05.md`, 주문 `core/orders/hq.md` O-hq-어닝콜수집) — 새 금융 판(석스 브리프·석코노미)이 그 자리에서 바로 읽는다. 수집 방법은 이 파일이 정한다.

## 1. 받는 자리 (계약 — 바꾸지 않는다)
1. 원문(영구): 드라이브 `AI/경제 리포트함/어닝콜/<YYYY>Q<n>/<티커>-<발표일 YYYY-MM-DD>.txt` — `<YYYY>Q<n>`은 **발표일이 속한 달력 분기(실적 시즌)**. 회계 분기는 정리본 `fiscal_q`.
2. 정리본(비공개): seoks-ledger `digest/calls/<발표일>-<티커>.json` = `{sym, company, fiscal_q, call_date, known_at(UTC ISO), source, url, sections:{prepared:[{speaker, role, text}], qa:[…]}, text_path}` (+ 덧붙임 `sec_url`·`av_quarter`·`q_check`·`date_src`).
3. 공개 저장소·공개 화면에는 원문을 두지 않는다(저작권·약관). 키는 서버 비밀값에만.
- 수집 기록(원문 없음): seoks-ledger `digest/calls/_status.json`(마지막 실행 결과, 드라이브 `어닝콜/_status.json`에도) · `digest/calls/_routes.jsonl`(시도한 길 모두 — 실패 포함, 자동화 판정 재료).
- 석스님이 손으로 긁어 준 것: 드라이브 같은 자리·같은 이름 규칙(.txt) — 정리본은 다음 수집기 실행이 만든다(경로 `M-manual`, 남은 일).

## 2. 수집기 — `core/earnings/collect.py` (서버 작업 `earnings-collect`, 토큰 0)
- 발표일: SEC 8-K 항목 2.02 날짜(미국) · 외국 기업(6-K)은 TOP100 `earn`. 회계 분기: 최근 10-K 결산월로 계산.
- R1 Alpha Vantage `EARNINGS_CALL_TRANSCRIPT`(`ALPHAVANTAGE_KEY`, 무료 하루 25회 → 23회까지, 서버 상태 `state/earnings/av_quota.json`). 분기 후보 회계 → 달력 → 앞 분기 최대 3회.
- 분기 맞음 점검 `q_check`: 앞부분 발언에 '<n>번째 quarter'가 있으면 match. mismatch면 카드에 쓰기 전 확인.
- 이미 있는 정리본은 건너뛴다(다시 돌려도 됨).

## 3. 단계 (계약 순서)
1. **시험 3콜** MSFT·GOOGL·META — 12/5 11:25 `earnings-collect` 성공(셋 다 첫 분기 후보에서 받음·분기 맞음, 8천~9.6천 단어, Q&A 25~30줄) → 새 판 소화가 카드로 읽는지 확인. 수집기에 `--probe`(받는 자리에 떨구지 않고 덮는지만 `_coverage.json`에) 있음 — 60곳 확인을 돌릴지는 석스님 확인 뒤.
2. **정찰·판정**(12월): 제미나이 = 60곳 경로 지도, 계약 밖 길(IR·SEC 첨부·공개 사이트) / 클로드 계정 B = 경로별 자동화 판정·빈칸 목록 / GPT = R1이 비는 회사의 대체 경로 수집기 시험. 결과 편지는 `core/signal/hq/inbox/`(GPT·제미나이는 서버 우편함).
3. **1월 하순 실적 시즌부터 60개 상시**: `earnings-collect`를 cron으로(`core/data/earnings_cal.json`에서 전날 발표한 60곳만) — 하루 25회 안에 충분.
- 유료 원천이 필요하면 석스님께 한 줄로 여쭌다. 끝내 비는 칸은 석스님 손 목록(티커·분기·링크).

## 4. 경로 이름 (`_routes.jsonl`에 이 이름만)
R1-alphavantage · R2-sec(8-K·6-K EX-99 준비 발언) · R3-ir(회사 IR 공식 녹취) · R4-public(로그인 없는 공개 페이지 — robots 허용·약관 OK일 때만) · R5-audio(웹캐스트 받아쓰기 — 판정만) · R6-mail(시킹알파 메일 알림 — 지메일은 본부) · M-manual(석스님).
**금지**: 로그인 유료 사이트 자동 긁기(시킹알파 포함), 캡차·봇 차단 우회, 키 값을 파일·편지·로그에 쓰기.
