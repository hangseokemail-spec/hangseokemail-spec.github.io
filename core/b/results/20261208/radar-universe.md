# 실적 레이더 100위 엮기·체인 밖 회사 규칙 코드 — 결과 (B 실행기, 2026-12-08)

일감: `core/b/inbox/done/20261208-1350-레이더-명부·새실·체인후보.md` (O-hq-실적레이더-2판 9번). 할 일 1~6 모두 함.

## 만든·고친 파일
| 파일 | 한 일 |
|---|---|
| `core/radar/universe.json` (새) | 명부 137곳 — top100 96 · outside 4 · core 35(+비상장 2: OPENAI·XAI). 칸: ticker·name·en·rank·home·also(보조 자리)·group·since·why(+peer·out_months·exit_due·rank_note). 순위 출처 TOP100 표(snap 2026-12-07 16:00 ET, 100줄) |
| `core/radar/universe.py` (새) | 명부 만들기·갱신 + **순위 변동 규칙(5번)**: 매달 첫 미국 거래일(core/calendar.json) 지난 첫 실행에 한 번 — 들어오기 95위 안, 나가기 110위 밖 2달 연속(실 마디 회사는 core로 남고, 아니면 92일 더 받은 뒤 지움). 실 핵심 상한 30·마디당 4는 셈만 적음(`cap`). `--check`(100위 중 실 밖 수), `--selftest` 통과 |
| `core/radar/chains.json` (고침, version 2) | 새 실 `economy` '실물 경기' 15곳: 기계 CAT·DE / 항공 GE·RTX·SPCX → 부품 TXN·ADI → 화물 UNP → 소재 LIN·BHP / 에너지 XOM·CVX·COP·SHEL·TTE(to_chain ai_infra). 기존 마디로 14곳(GILD→제약, MUFG·TD·SAN→은행, BLK→증권, TJX·BABA·SHOP→유통, DIS→여가, SONY→기기·자동차, QCOM→AI 활용 기기, ARM→칩, APH→연결, NEE→전력). 보조 자리: CAT·LIN→AI 인프라 전력, QCOM→칩, ARM→AI 활용 기기, BABA→클라우드 이용, SHOP→결제. NFLX home→여가(광고는 보조). `peers` 묶음 통신(TMUS·VZ·T)·리츠(WELL), home null. 한국어 이름 34곳 더함 |
| `core/radar/chain_candidates.py` (새) | 체인 밖 점수표(토큰 0) — 관문(시총 100억$·10-Q/6-K/영문 녹취 길) · 공시 35/상호 20/반복 20/병목 15/최근 10 · 판정(60↑·40 아래 2달 빼기) · 예외(표본 보강 마디당 2·비시즌 선행·대리 지표) · 상한 30·마디당 4 `over_cap` · 명부 밖 새 이름(TOP100 연결선) 자동 채점. `--selftest` 통과 |
| `core/radar/candidates.json` (새) | 위 코드 첫 실행 결과(37줄: 실 핵심 35 + 대리 지표·새 이름). 티커·마디·점수·근거 티커만 |
| `core/radar/v2_build.py` (고침 — 명부·chains 읽기 부분만) | 허브 `core/radar/chains.json` 우선 읽기, `universe.json`이 있으면 그 명부(100위 순위대로 → 실 핵심, 비상장 core 뺌)로 회사 목록, 회사마다 `group`·`also`·`peer` 칸. 업종 기본값이 '기술'로 박히던 것 고침(모르면 비움). 명부가 없으면 옛 방식(TOP100+EXTRA8) 그대로. API 카드 부분은 건드리지 않음 |
| `core/radar/chain-schema.md` (고침) | 실 6개·보조 자리·peers·명부/점수표 파일 한 단락 |
| `core/runner/jobs.json` (한 덩어리) | `radar-candidates`(slow, 서버): 1~8일 10:40·일요일 21:30에 universe.py, 그 달 첫 일요일 21:30에만 chain_candidates.py(`--first-sunday --after 21:00`). 05:40~09:05 안 돎. 커밋 universe.json·candidates.json. `runner.py list`에서 읽힘 확인 |

## 100위 중 실 밖 수 — 코드 확인
`python3 core/radar/universe.py --check` → **100위 100곳 중 실 밖 4곳: T TMUS VZ WELL — 맞음** (33 → 4). 시험 빌드 radar.json에서도 home 없는 100위 회사 = VZ·WELL·TMUS·T 4곳.

## 6번 시험 빌드
- `v2_build.py --hub . --ledger <빈 폴더> --work /tmp/radar_test/work(top100.json 사본) --out /tmp/radar_test/out` → 돎. 회사 135(top100 96·core 35·outside 4), 비상장 core 2곳 빠짐. 비공개 장부가 없어 카드(발표) 0은 정상.
- `v2/render.py --qa-api /api` → `/tmp/radar_test/index.html` 148KB 만들어짐. **공개판 `radar/index.html`은 건드리지 않음**(git 변경 없음).
- 알아 둘 것: 명부를 읽으면 회사 목록이 105 → 135(실 핵심 30곳 '발표 전' 회색 칸이 회사로 생김). 화면에서 줄이 길어지면 render 쪽에서 core는 접어 두는 것이 대안.

## 4번 — 이름만 있던 100위 밖 32곳 '유지·빼기·후보' 표
점수 = 공시·상호·반복·병목·최근(– = 자료 없어 못 봄, 0이 아님). 합계/볼 수 있던 만점. 시총은 10억$(주가×주식 수, 없으면 10-K 표지 비계열 시총 — 아래 한도). 확정은 월간 협의체.

| 티커 | 마디 | 공시 | 상호 | 반복 | 병목 | 최근 | 합계 | 판정 | 시총 |
|---|---|---|---|---|---|---|---|---|---|
| VRT | ai_infra/power | 35 | 20 | 10 | – | 10 | 75/85 | 유지(60↑) | 68.5 |
| ETN | ai_infra/power | 0 | 0 | 0 | – | 0 | 0/85 | 빼기 경고(1달째) | 127.7 |
| CEG | ai_infra/power | 35 | 0 | 0 | – | 0 | 35/85 | 유지(표본 보강) | 87.9 |
| VST | ai_infra/power | 35 | 0 | 0 | – | 0 | 35/85 | 유지(표본 보강) | 45.6 |
| SMCI | ai_infra/server | 35 | 0 | 10 | – | 10 | 55/85 | 유지 | 21.0 |
| 2317.TW | ai_infra/server | 35 | – | 0 | – | – | 35/55 | 유지(대리 지표) | – |
| AMKR | ai_infra/foundry | 35 | 0 | 10 | 15 | 10 | 70/100 | 유지(60↑) | 2.4(비계열 하한) |
| 005930.KS | ai_infra/memory | 35 | – | 0 | 15 | – | 50/70 | 유지(대리 지표 회사) | – |
| CRWV | ai_infra/cloud | 35 | 20 | 10 | 15 | 10 | 90/100 | 유지(60↑) | 39.6 |
| NBIS | ai_infra/cloud | 35 | 0 | 0 | 15 | 0 | 50/100 | 유지 | – |
| LITE | ai_infra/network | 35 | 0 | 0 | 15 | 10 | 60/100 | 유지(60↑) | 56.2 |
| COHR | ai_infra/network | 35 | 0 | 0 | 15 | 10 | 60/100 | 유지(60↑) | 48.4 |
| FN | ai_infra/network | 35 | 0 | 0 | 15 | 10 | 60/100 | 유지(60↑) | 17.1 |
| PSTG | ai_infra/storage | 35 | 0 | 0 | 15 | 0 | 50/100 | 유지 | 17.0 |
| WDC | ai_infra/storage | 0 | 0 | 0 | 15 | 0 | 15/100 | 유지(표본 보강) | 114.8 |
| STX | ai_infra/storage | 0 | 0 | 0 | 15 | 0 | 15/100 | 유지(표본 보강) | 118.2 |
| NOW | ai_use/apps | 0 | 0 | 0 | 15 | 0 | 15/100 | 빼기 경고(1달째) | 85.7 |
| INTU | ai_use/apps | 15 | 0 | 0 | 15 | 10 | 40/100 | 유지(경계) | 73.5 |
| ADBE | ai_use/apps | 0 | 0 | 0 | 15 | 0 | 15/100 | 유지(비시즌 선행) | 85.0 |
| BKNG | consumer/leisure | 0 | 0 | 0 | – | 0 | 0/85 | 빼기 경고(1달째) | 111.9 |
| UBER | consumer/leisure | 0 | 0 | 0 | – | 0 | 0/85 | 빼기 경고(1달째) | 130.8 |
| KKR | finance/market | 35 | 0 | 0 | 0 | 0 | 35/100 | 빼기 경고(1달째) | 82.8 |
| PGR | finance/insure | 0 | 0 | 0 | – | 0 | 0/85 | 유지(표본 보강) | 155.9 |
| CVS | health/payer | 0 | 0 | 0 | 0 | 0 | 0/100 | 유지(표본 보강) | 106.6 |
| CI | health/payer | 35 | 0 | 0 | 0 | 0 | 35/100 | 유지(표본 보강) | 71.1 |
| ELV | health/payer | 0 | 0 | 0 | 0 | 0 | 0/100 | 빼기 경고(1달째) | 84.8 |
| NVO | health/pharma | 0 | 0 | 0 | 0 | 0 | 0/100 | 빼기 경고(1달째) | – |
| BSX | health/device | 0 | 0 | 0 | – | 0 | 0/85 | 유지(표본 보강) | 158.7 |
| SYK | health/device | 0 | 0 | 0 | – | 0 | 0/85 | 유지(표본 보강) | 120.1 |
| MDT | health/device | 0 | 0 | 0 | – | 0 | 0/85 | 빼기 경고(1달째) | 119.9 |
| OPENAI | ai_infra/demand | – | – | – | – | – | 계산 제외 | 이름만(비상장) | – |
| XAI | ai_infra/demand | – | – | – | – | – | 계산 제외 | 이름만(비상장) | – |

요지: 32곳 중 **유지 22**(60↑ 6 · 40~59 5 · 표본 보강 9 · 비시즌 1 · 대리 지표 1 — 005930.KS는 점수로 유지) · **빼기 경고 8**(ETN·NOW·BKNG·UBER·KKR·ELV·NVO·MDT, 다음 달도 40 아래면 '빼기 후보') · 비상장 2. r1-B 예상(유지 약 20·빼기 5: INTU·UBER·KKR·MDT·NOW)과 거의 같고, 다른 곳은 INTU(40점 경계 유지)·ETN·BKNG·ELV·NVO(빼기 경고).
- 레이더 추가 5곳(같은 코드): CRDO 60 유지 · MDB 50 유지 · NTAP 50 유지 · SNOW 30 표본 보강 · **MRVL 30 빼기 경고**(10-K 고객 문단에 TOP100 이름이 위험 요인에만). 연결 마디는 MRVL을 빼면 상한 4에 맞음 — 지금 `over_cap` 없음, 유지 판정 26곳(상한 30 안).
- 명부 밖 새 이름: 3231.TW(위스트론, NVDA 10-K 공급처) 35/55 '아님'(SEC 없음).

## 막힌 것과 대안
- **녹취 근거가 얇다**: 상호·반복은 공개 허브의 레이더 연결선(85줄, 1차 시험판 8개사 중심)과 주장 문장 셈만 씀 — 지금 판은 한 분기라 '2분기 연속'을 못 봄(1곳 10·2곳 이상 20으로 셈). 대안: 서버 radar-candidates가 비공개 digest/calls 이름 검색 결과(티커별 언급 회사 수만)를 공개 허브 `core/radar/mentions.json`으로 내면 코드가 그대로 읽게 칸만 더하면 됨.
- **병목이 비는 마디**: 전력·서버·여가·보험·의료기기는 그 마디 발표 회사가 아직 없어 병목 null(만점 85). 51~100위 카드가 생기면 자동으로 채워짐.
- **공시 문단 셈은 낱말 규칙**이라 잡음이 있음: KKR→GS, CI→BRK-A, CRDO→GS처럼 금융 거래 문장이 걸린 곳이 남음(대출·주간사 낱말은 이미 뺌). 대안: 협의체 확정 전 '공시 근거 티커'(candidates.json hits)를 한 번 눈으로 보고, 틀린 짝은 `NOKEY`에 낱말 하나씩 더함.
- **헬스케어 실은 구조상 공시 0**(약·기기 회사 10-K 고객은 도매상 — TOP100 아님): NVO(질문 핵심)·ELV가 빼기 경고로 나옴. 대안: 예외에 '실 질문 핵심(실마다 1곳)'을 더해 NVO를 유지로 — 협의체 판단.
- 퓨어스토리지: SEC 목록에서 사명 Everpure·티커 P로 바뀜 → 코드에 CIK 고정(`CIK_FIX`). chains.json 티커 PSTG는 그대로(바꿀지 협의체).
- 순위 규칙: TOP100 표가 100줄뿐이라 표에 없는 회사가 101~110위인지 모름 → 나가기 셈에 넣지 않고 `rank_note`로 남김. 대안: TOP100 앱이 120위까지 내 주면(`rows` 늘림) 코드 수정 없이 110위 규칙이 그대로 돎.
- 시총 관문: AMKR(10-K 비계열 시총 하한 2.4)·NBIS·NVO·SNOW는 주가나 주식 수가 없어 관문 '모름'(null) — 떨어뜨리지 않음.
- 계정 B 결과 편지(`core/signal/hq/inbox/*-b-결과.md`)는 이 일꾼 지시에 없어 쓰지 않음 — B 실행기 몫.

## 남은 번호
없음(1~6 다 함). 확정(넣기·빼기)은 월간 협의체, 공개판 반영은 전략실.

소모: 13:41~13:57(KST), 웹 검색 0, SEC 호출 67(company_tickers 1 + 회사 33곳 × submissions·연간 보고서 각 1, 그 뒤 재실행은 캐시 — candidates.json의 sec.calls 0은 마지막 캐시 실행 값), 도구 호출 약 80, 사용량 약 12%(추정)
