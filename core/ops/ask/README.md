# 질문하기·Claude API 사용량 (core/ops/ask)

서버 작업 ask-usage가 매일 23:50 고친다(`core/tools/ask_usage.py`). 주문 O-hq-질문사용량(12/1). ~ = 추정.

## 이번 달 표 (2026-12, 2026-12-07T23:56+09:00 기준)
| 앱 | 기능 | 횟수 | 입력 토큰 | 출력 토큰 | 달러 |
|---|---|---|---|---|---|
| picker | sayo-auto | 3 | 4,340,986 | 1,001,701 | $22.29 |
| **합계** | | 3 | | | **$22.29** |

## 읽는 법
- 브라우저 앱: Picker 물어보기·Stock AI·단골 책방·가판대 요약(서버 /usage) · 서버 판정: chart/db/api/runs · Nova: 질문 서버 journal 추정.
- 경보: 하루 $5·한 앱 한 달 $30(Picker는 하루 $20·한 달 $90) 넘으면 전략실 편지(즉시).
- **공용 통로(12/8 O-hq-API이관)**: 서버의 Claude API 호출은 `core/tools/claude_api.py`로만 — 등급(roles.json)·키 나눔(A 180 → B 180 → 급한 몫 예비 40, 합계 400)·Batches 반값·프롬프트 캐싱·장부 `ledger/<월>.jsonl`(호출마다 앱·일·모델·키 이름·토큰·달러, 내용 없음)·통로 경보(하루 $15·달 $350, 몫 다 쓰면 멈춤 편지). '키별' 표는 장부 + Picker runs(A 먼저) + 통로 전 레이더 runs. `python3 core/tools/claude_api.py status`로 지금 몫을 본다.
