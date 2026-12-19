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
