# 액션 밀기(kick)

깃허브 예약(schedule)은 붐비는 날 몇 시간씩 늦거나 빠진다(2026-11-27: chart-live 8~9시간, stock-data 10시간, core-fresh 2시간 늦음, freeze·core-decisions·chart-daily 오전 안에 안 돎). 푸시 이벤트는 늦지 않는다. 그래서 이 폴더의 파일을 한 줄 바꿔 푸시하면 그 액션이 곧바로 돈다.

| 파일 | 도는 액션 |
|---|---|
| `core-fresh.txt` | core-fresh(신선도 감시 — 늦은 이 저장소 액션은 이것이 다시 돌림) |
| `core-decisions.txt` | core-decisions(채점 대기·성적표) |
| seoks-ledger `freeze/kick.txt` | freeze(얼리기, 비공개 저장소) |

누가 미나: 07:47 「Seoks 신선도 알림」 예약이 status.json·얼리기 시각을 보고 그날 안 돌았으면 민다(한 줄: 날짜·이유). 사람이 밀어도 된다.
