# 역할 시험 결과 — gemini:gemini-helium-high
- 보낸 곳: role-trial(서버)
- 받는 곳: hq
- 급함: 다음 정기
- 종류: 결과
- 한 일: 6과목 시험 → 과목별 이긴 쪽 배치표에 반영 — 원본 `core/models/trials/20261220-gemini_gemini-helium-high.json`
- 할 일(전략실): 바뀐 자리가 석스님 결정과 부딪치면 routing.json에서 되돌리고 log 한 줄. 일요일 보고에 한 줄.

# 역할 시험 20261220-gemini_gemini-helium-high

- 후보: gemini:gemini-helium-high · 채점자(블라인드): gpt:codex, claude:top
- 점수 1~5(코드 채점 = 정답 비율, 블라인드 = 채점자 평균 · 한국어 글은 AI 티 감점 · 판단은 실제 결과 20%)

| 참가 | 판단 | 한국어 글 | 긴 자료 읽기 | 코드 검토 | 웹 조사 | 반론 |
|---|---|---|---|---|---|---|
| gemini:gemini-helium-high | 오류 | 오류 | 오류 | 오류 | 오류 | 오류 |
| claude:judge | 3.8 | 3.5 | 5.0 | 5.0 | – | 4.0 |
| gpt:codex | 4.2 | 3.5 | 5.0 | 5.0 | 5.0 | 4.0 |
| claude:work | 3.4 | 4.0 | 4.89 | 4.56 | – | 오류 |
| gemini:gemini-4-hydrogen-high | 오류 | 오류 | 오류 | 오류 | 오류 | 오류 |
| gpt:gpt-6.3-astra | 4.2 | 4.0 | 5.0 | 4.56 | 5.0 | 4.5 |
| gemini:gemini-4-carbon-high | 오류 | 오류 | 오류 | 오류 | 오류 | 오류 |

## 과목별 이긴 쪽
- 판단: gpt:codex 4.2
- 한국어 글: claude:work 4.0
- 긴 자료 읽기: claude:judge 5.0
- 코드 검토: claude:judge 5.0
- 웹 조사: gpt:codex 5.0
- 반론: gpt:gpt-6.3-astra 4.5

## 배치표 바꿈
- korean_final: claude_api:judge → **claude_api:work** (역할 시험 20261220-gemini_gemini-helium-high 한국어 글: claude:work 4.0 vs 지금 3.5)
- rebuttal: claude_api:judge → **gpt:gpt-6.3-astra** (역할 시험 20261220-gemini_gemini-helium-high 반론: gpt:gpt-6.3-astra 4.5 vs 지금 4.0)

- API $0.90

- 처리: 2026-12-20 10:20 a-takeover(A 한도 중 전략실 대행) — 배치 바뀜(한국어 마무리 → claude work, 반론 → 아스트라) 석스님 결정(판단·반론 아스트라, 윤문 제미나이·뮤즈·피클)과 부딪치지 않음 — 그대로. 제미나이 후보 셋 모두 오류는 일요 보고 한 줄.
