# TOP100·실적 레이더 밀린 것 갱신 — 결과 (B 실행기 12/19 16:34~17:20)
원 일감: core/b/inbox/done/20261219-1645-TOP100-레이더-전부갱신.md · 서버 몫 넘김: core/b/inbox/20261219-1715-TOP100-레이더-서버몫-넘김.md(실행: API)

## B가 한 것
| 대상 | 전 | 후 | 근거 |
|---|---|---|---|
| SHOP 레이더 | 화면 FY2026Q2 — FY2026Q3 카드(11-03 콜)는 있었으나 검사 실패 '같은 숫자 30% 3회'로 빌드가 건너뜀 | 카드 check.ok=true(left 한 줄 '30% 가까이'→사실 f2 값 '29.5%·1,190억 달러') — 다음 radar-rebuild에서 Q3로 | seoks-ledger 93dea0b |
| BAC 레이더 | FY2026Q3 카드 검사 실패 '같은 숫자 8% 3회'(대조표에 없던 것, 전체 훑다 발견) | left 한 줄에서 가이던스와 겹치는 8% 뺌 → check.ok=true | 같은 커밋 |
| DIS·SKHY 지난 일정 | cal_stale.json 2줄 | 이미 top100-work 12/19 10:35에 손질됨 — 할 일 없음 | top100-work 커밋 |
| 녹취 원천 확인 | — | ROIC에 ADBE FY26Q4(12-09)·CEG FY26Q3(11-09)·NBIS FY26Q3(11-12) 있음 / MUFG 11-13·PSTG 없음 | ROIC 목록 |

## 서버 몫(넘김, 실행: API)
ADBE·CEG·NBIS 녹취→카드, MUFG 6-K 카드, PSTG filings-pull, 삼성·홍하이 IR, ANT, numbers.json 서버 작업, 정의 차이 판정, MU 카드기 실패, radar-rebuild→radar_link→top100-fund 확인, universe 다시 받기·MRVL·CME·ETN 탈락, 51~100위 29곳 light_update.
- 까닭: B 클라우드는 SEC·seoks.app·DART·Finviz 모두 프록시 403, 서버 작업·API 키 없음.

---
# A 실행기 1회차 (12/19 17:40~) — O-top100-1219갱신

## ① 순위표(토요일 판정, Finviz 12/19 08:05 스냅샷 5,559줄)
- 편입: **NVO 86위 · APP 91위 · MRVL 95위 · HDB 99위**. 100위 밖(101~150위 줄로, 보고서는 유지): **CRM · ISRG · BX · CB**. 86곳이 순위 이동. PFE는 100위 유지.
- 반영: top100 main `f72eb1e`(top100.json·universe.json·ext150.json·rank_week.json, 새 도구 `scripts/rerank.py`), data 갈래 meta.json `23557d9`.
- 새 줄의 eps·목표가·의견은 서버 top100-fund가 채움(눈금은 스냅샷에 있는 시총·주가·PER·매출총이익률만 먼저).
- **석스님 화면과 어긋난 한 곳(대안 포함)**: 주문에는 'PFE 탈락·NVO 86·APP 93·MRVL 97'로 적혀 있었으나, 같은 회사의 둘째 주식(구글 GOOG/GOOGL, 버크셔 BRK-A/B)을 한 회사로 묶는 우리 100곳 규칙대로 하면 PFE가 100위에 남고 HDB(HDFC은행)가 99위로 들어옵니다. Finviz 원순위(GOOG·BRK-B를 따로 셈)로 하면 APP 93·MRVL 97로 화면과 맞고 NVO는 88위입니다(화면 86).
  - 권고: **회사 100곳 규칙 유지**(우리 보고서·레이더는 회사 단위). 화면의 순위 숫자를 맞추고 싶으면 원순위 줄을 따로 두면 됩니다 — 석스님 판단 필요(HDB 보고서도 B 일감으로 새로 필요).

## ④ 정식 보고서 13곳 — 전 → 후 (top100 main `f480843`, 데이터 rv 2026-12-19.1)
전: 보고서 없음(reports.json 74곳) → 후: 정식 보고서(판정·요점·결과·분위기·일정·숫자 표, 막대 800개) — reports.json 87곳.
| 티커 | 한 줄 제목 |
|---|---|
| SHOP | 거래는 30% 성장, 주가는 기대와 줄다리기 |
| ARM | 설계도는 더 잘 팔리는데, 의심도 커졌다 |
| KLAC | 실적은 최고, 주가는 고점의 절반 |
| PEP | 해외는 잘 크는데 미국이 발목을 잡는다 |
| BHP | 구리가 철광석을 넘어선 첫해, 그러나 내년 생산은 준다 |
| WELL | 고령화의 집주인, 주가는 성장을 앞서 간다 |
| C | 이익은 늘었는데, 규제의 그늘이 주가를 누른다 |
| ABT | 몸집은 커졌는데 성장은 아직 제자리 |
| QCOM | 휴대폰의 빈자리를 데이터센터·자동차가 메울까 |
| TTE | 전쟁 특수를 가장 잘 챙긴 메이저, 관건은 그 뒤 |
| BLK | 돈이 몰리는데 주가는 시장을 따라 흔들린다 |
| ADI | 최고의 한 해, 그러나 다음 분기는 숨 고르기 |
| TMUS | 실적은 견조, 주가는 스페이스X 그림자 |
- 근거: SEC `data.sec.gov` 제출·재무(13곳 CIK·티커 대조), 6-K 직접 입력(BHP 반기 8개·TTE 분기 8개), TipRanks·ROIC 커넥터, 가격은 12/18 종가. `check_narr.py` 13곳 '문제 없음', `build_co.py` 13곳 오류 없음, 키 집합 COST와 대조 빠짐 없음. 원고는 top100-work `narr/`(b469eec).
- 알려진 빈칸: BHP FY24 하반기 `ret` 없음·애널리스트 목표가 범위 없음, TTE TipRanks 월 한도 소진(다음 실적 2027-02-10은 aktiencheck, 회사 확정 아님), 레딧·X 분위기는 BHP에서 못 찾음.
- 아직 안 한 것: 윤문 한 번 더(시간 되면 B), SHOP 화면 로드 때 404 리소스 2~5건(원인 미확인 — 다른 티커는 0건).
- 2회차(B묶음)와 겹침 없음: 두 회차 모두 claim.py로 선점했고 겹치는 티커 없음.

## ② 레이더 · ③ numbers.json — 서버 작업(O-top100-1219갱신 ②③ — 새 작업표 4줄, hub 45776b492·dd3330dc2·1bc21d9b4)
| 작업 | 하는 일 | 상태 |
|---|---|---|
| radar-api-card-1219 | ADBE FY2026Q4 · CEG FY2026Q3 · NBIS FY2026Q3 · SHOP FY2026Q3 카드(API 키는 서버 금고) | 깨우기 푸시(18:10, 첫 깨우기는 '처음 만든 파일은 기록만'이라 두 번째로 다시) |
| filings-pull-1219 | PSTG·MUFG·NBIS·ADBE·CEG 공시 받기(2026-09-01~) | 같음 |
| radar-numbers | 레이더 numbers.json 다시 만들기(NBIS·PSTG·ADBE·CEG 추가, 새 도구 `core/radar/numbers_refresh.py`) + 매주 토 20:40 | 같음 |
| top100-rank | 매주 토 09:20 순위 판정 자동(rerank.py → ext150 → main·data 커밋) | 첫 실행 12/26 |
- 녹취 3건은 ROIC 커넥터로 직접 받아 비공개 장부에 올림: `digest/calls/2026-12-09-ADBE.json`(준비 6·질의 42) · `2026-11-09-CEG.json`(6·41) · `2026-11-12-NBIS.json`(5·32), 품질 ok(ledger 8ac9eb16).
