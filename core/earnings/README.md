# 어닝콜 전문 수집 — 규칙 원본 (주문 O-hq-어닝콜수집, 2026-12-05)

석스님: "시총 60위까지는 어닝콜 전문을 수집해 보려고 해. 가장 중요한 등급의 고급 자료가 될 듯" · 12:07 "바로 수집하자. 매일 한도 안에서 천천히 100위까지 … 없는 것들만 GPT랑 GEMINI한테 … 데이터 잘 보관해놓고 … 산업의 변화 흐름, 우리의 가설 검증, 전체 케파 확인 등 써먹을 일이 너무 많은 자료".
받는 자리는 계약대로(프로젝트 문서 `claude/어닝콜-받는자리-계약-2026-12-05.md`). 쓰는 법은 프로젝트 문서 `claude/어닝콜-활용계획-1판-2026-12-05.md`.

## 1. 받는 자리 (계약 — 바꾸지 않는다)
1. 원문(영구): 드라이브 `AI/경제 리포트함/어닝콜/<YYYY>Q<n>/<티커>-<발표일>.txt` — `<YYYY>Q<n>` = 발표일이 속한 달력 분기(실적 시즌).
2. 정리본(비공개): seoks-ledger `digest/calls/<발표일>-<티커>.json` = 계약 칸 + `backfill`·`route`·`q_check`·`date_src`·`sec_url`·`av_quarter`·`stats`(단어·발언 수·Alpha Vantage 감성 평균 — 발표/Q&A), 발언 줄마다 `sentiment`(있으면).
3. **`backfill: true`** = 발표 7일 넘어 받은 지난 콜(보관·분석용). **새 판 저녁 소화는 `backfill: false`만 카드로 읽는다** — 지난 콜 수백 개를 한꺼번에 읽어 토큰을 쓰지 않게.
4. 공개 저장소·공개 화면에는 원문을 두지 않는다. 키는 서버 비밀값에만.
- 기록(원문 없음, 드라이브 `어닝콜/`에도 같은 이름): `_status.json`(마지막 실행) · `_coverage.json`(칸마다 결과) · `_missing.json`(빈 칸 — GPT·제미나이 몫, 서버 `/srv/seoks/data/earnings/_missing.json`에도) · `_routes.jsonl`(시도한 길 모두).

## 2. 수집기 — `core/earnings/collect.py` (서버 작업 `earnings-collect`, 매일 09:40·17:10, 토큰 0)
1. **들어온 함**: 서버 `/srv/seoks/data/earnings/inbox/*.txt`(GPT·제미나이) + 드라이브 `어닝콜/_inbox/*.txt`(석스님 손) → 받는 자리 두 곳에 넣고 `done/`으로(틀린 것은 `bad/`).
2. **새 콜**(발표 14일 안): Alpha Vantage 재시도 D+1·2·4·7·14.
3. **메우기**: 시총 1~100 순서로 각 회사 최근 콜 전부 → 그 앞 3분기. 지난 콜이 비면 14일 뒤 한 번 더, 그다음 빈 칸 확정.
- R1 Alpha Vantage `EARNINGS_CALL_TRANSCRIPT`(무료 하루 25회 → 23회). 티커마다 맞은 분기 방식(회계·달력)을 `av_qmap.json`에 적어 다음부터 1회. 한도·유료 안내(`Information`)는 그 자리에서 멈추고 앞부분을 기록.
- 발표일·회계 분기: SEC 8-K 2.02(같은 분기 고침 공시 45일 안은 하나로) + 최근 10-K 결산월. 외국 기업(6-K)은 TOP100 `earn`으로 최근 1콜만 — 앞 분기는 빈 칸 목록으로.
- 속도: 100곳×4분기 ≈ 400칸. Alpha Vantage 23회 + Equibles 서버 몫(core/ops/quota.json, 하루 60 안팎 — 한 칸에 목록·쪽수만큼) → 하루 약 50~80칸, 전부 약 1주(12/9 고침 — 예전 AV만 약 3주). ROIC.AI(R1a)는 서버 키가 없어 `_status.json` roic.stop 'ROIC_KEY 없음'으로 건너뜀.

## 2-1. 12/8 더한 것 (O-hq-어닝콜보조길·O-hq-실적레이더)
- **R1b Equibles**(`EQUIBLES_KEY`): `GET https://api.equibles.com/v1/stocks/<티커>/earnings-calls/<회계연도>/<분기>/speakers?limit=200&offset=` (Bearer 머리, 쪽마다 1회, 회사 회계 기준). 새 콜·지난 콜 모두 Equibles → Alpha Vantage 순서. 빈 응답·회사 요약본(`isFiledRecord`)은 14일 안 다시 안 물음. 몫·잠금은 **`core/ops/quota.json`**(서버 하루 60, 12/18 06:00~09:00 잠금). 시험 `--probe N` → `_probe_equibles.json`.
- **R1a ROIC.AI**: 서버 키 미정 — 지금은 claude.ai ROIC 커넥터(`mcp__Roic_MCP__*`, 무료 = 회사당 최근 2콜, 분당 5)를 계정 A 당일 작업이 씀. 키가 들어오면 `company-events?identifier=…&content=transcript` 응답 모양을 probe로 본 뒤 켬.
- 직함 없는 녹취(ROIC·회사 게시본)는 사회자의 질문 안내에서 Q&A를 나눔(`split`).
- **`import_drive.py`**: 계정 B 크롬 수집분(드라이브 `AI/실적 트래킹/02_원자료(백업)/*__어닝콜__*`)을 정리본으로 합침 — 서버 한 번 작업 `earnings-import-drive`, 결과 `_import_drive.json`. 앞으로 크롬은 빈 칸 메우기만(아래 3절 틀로 `어닝콜/_inbox/`).
- **`watch.py`**(서버 `earnings-watch`, 실적 당일 2분마다): SEC 8-K 2.02 보도자료 → 숫자 줄·가이던스 문장(코드), IR 준비 원고 → seoks-ledger `digest/calls/live/<미 동부 날짜>-<티커>/`(status·press·prepared). 녹취록은 안 받음(당일 창은 계정 A 몫). 리허설 `--date <지난 발표일>`. **12/15 더함**: press.json `key`(보도자료 표에서 매출·증가율·GAAP/Non-GAAP 마진·EPS·가이던스 표·사업부·설비투자를 코드로 — 카드 숫자 칸은 여기서 그대로) · 준비 원고는 IR 페이지 링크가 안 보이면 회사별 문서 CDN 주소(`PREPARED_CDN`, MU)를 직접 물음.

- **분기 검사 새 판(12/8)**: `q_check`는 콜 머리의 '무슨 분기 콜인지' 알리는 첫 문구(…quarter … earnings/results/call)만 본다(가이던스·전년 비교에 안 속게). 회계연도는 fy·fy-1까지 봐줌(HD처럼 시작 연도로 부르는 회사), 'March quarter'식은 결산월로 맞춤. Alpha Vantage·Equibles 응답이 다른 분기면 받지 않고 다음 후보(12/8 CRM·CRWD·DELL — 1월 결산 회사에 달력 분기 후보가 앞 분기 콜을 돌려줌). 전수 점검 `audit.py`(결과 `_audit.json`, 의심은 `_suspect/`).
- **본 콜 우선(12/8)**: `call_kind` = earnings | post-earnings(발표 뒤 애널리스트 Q&A 콜 — MU는 FQ4-26부터 준비 원고를 IR 문서로 내고 콜은 Q&A만) | other. 가진 파일이 본 콜이 아니면 Equibles에 본 콜을 한 번 묻고, 본 콜이면 정리본을 바꾸고 원래 것은 `digest/calls/extra/`로. 본 콜이 없는 회사(MU)는 카드가 IR 준비 원고(watch.py `prepared`) + Q&A 콜을 합쳐 쓴다.

## 3. 들어온 함 틀 (GPT·제미나이·석스님 손 공통)
파일 이름 `<티커>-<발표일>.txt`, 맨 위 머리 줄 + 발언 줄(빈 줄로 나눔):
```
# sym: TSM
# company: Taiwan Semiconductor Manufacturing
# call_date: 2026-10-15
# fiscal_q: FY2026Q3
# route: R3-ir
# url: https://…(키·토큰 없는 주소)
# by: gemini

C.C. Wei (Chairman and CEO): …
Jane Doe (Analyst, Morgan Stanley): …
```
- 애널리스트 줄의 괄호에는 꼭 `Analyst`를 넣는다(Q&A를 거기서 나눔). 2,500단어 아래·머리 틀림은 `bad/`.

## 4. 경로 이름 (`route`)
R1-alphavantage · R2-sec(8-K·6-K EX-99 준비 발언) · R3-ir(회사 IR 공식 녹취·PDF) · R4-public(로그인 없는 공개 페이지 — robots 허용·약관 OK, 서버 스크립트로 하루 30쪽 아래) · R5-audio(웹캐스트 받아쓰기 — 판정만) · R6-mail(시킹알파 메일 — 지메일은 본부) · M-manual(석스님).
**금지**: 로그인 유료 사이트 자동 긁기(시킹알파 포함), 캡차·봇 차단 우회, 키 값을 파일·편지·로그에 쓰기.

## 5. 기록
- 12/5 11:00·11:25 시험 3콜(MSFT·GOOGL·META) 성공 — 첫 분기 후보에서 받음·분기 맞음, 8천~9.6천 단어, Q&A 25~30줄. 첫 실행은 파일마다 드라이브 올리기가 4분씩 걸려 시한에 끊김 → 한 번에 올리기로 고침.
- 12/5 계정 B 1차 판정(허브 `core/signal/hq/inbox/20261205-1050-b-earnings-자동화판정.md`)에서 받은 것: 분기 방식 기억(av_qmap)·유료 안내와 한도 구분·앞 분기 메우기·재시도 간격.
