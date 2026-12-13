# 배치표 성적표 2026-W50 (2026-12-13, 최근 28일) — core/tools/routing_review.py

석스님 12/9 05:25 "그 회사 그 모델이 잘하는지 체크해서 아니다 싶으면 바로 더 잘하는 회사로 교체". 규칙 routing.json switch_rule (판정 6건↑·채택률 15%p·오류·늦음 0.2).

| job | 칸 | 자리 | 결과 | 채택률(판정) | 오류 | 늦음 | 평균 초 | 달러 |
|---|---|---|---|---|---|---|---|---|
| long_doc_extract | primary | gemini:hydrogen | 72 | 100%(32) | 56% | 0% | 39 | 0.00 |
| long_doc_extract | alt | claude_api:work | 40 | 100%(38) | 0% | 0% | 35 | 0.00 |
| code_review | primary | gemini, gemini:hydrogen, gpt | 145 | 68%(44) | 0% | 0% | 94 | 0.00 |
| code_review | alt | gemini:carbon | 14 | 50%(4) | 0% | 0% | 332 | 0.00 |
| plan_review | primary | gemini, gemini:neon, gpt | 5 | 83%(3) | 0% | 0% | 85 | 0.00 |
| plan_review | alt | gemini:orchestrator | 1 | -(0) | 0% | 0% | 131 | 0.00 |
| web_research | other | gemini:orchestrator | 1 | -(0) | 0% | 0% | 513 | 0.00 |
| council_seats | primary | gemini, gemini:orchestrator, gpt | 6 | -(0) | 0% | 0% | 155 | 0.00 |

## 판정
- digest_classify: 표본 없음(한쪽) (지금 primary gemini:neon · alt claude_api:work)
- report_card: 표본 없음(한쪽) (지금 primary gemini:neon · alt claude_api:work)
- long_doc_extract: 교체 — 오류율 primary 56% > 20% (alt 0%, 결과 72·40건) (지금 primary claude_api:work · alt gemini:hydrogen)
- judgment: 표본 없음(한쪽) (지금 primary claude_session · alt claude_api:judge)
- korean_final: 표본 없음(한쪽) (지금 primary gpt · alt claude_api:judge)
- code_review: 그대로(판정 44·4/6) (지금 primary both:gpt+gemini · alt gemini:carbon)
- plan_review: 그대로(판정 3·0/6) (지금 primary both:gpt+gemini · alt gemini:orchestrator)
- rebuttal: 표본 없음(한쪽) (지금 primary gpt · alt gemini:neon)
- polish: 표본 없음(한쪽) (지금 primary gemini · alt gpt(검수)+muse(윤문))
- web_research: 표본 없음(한쪽) (지금 primary gpt · alt claude_api:work)
- numbers_xcheck: 표본 없음(한쪽) (지금 primary both:gpt+gemini · alt gemini:neon)
- light_text: 표본 없음(한쪽) (지금 primary gemini:neon · alt claude_api:fast)
- council_seats: 표본 없음(한쪽) (지금 primary gpt x1-3 + gemini x1-3(서로 다른 모델) · alt gpt x2 + gemini x2)

## 바꾼 것
- long_doc_extract: gemini:hydrogen / claude_api:work → claude_api:work / gemini:hydrogen — 오류율 primary 56% > 20% (alt 0%, 결과 72·40건)
- 배치표 칸에 안 맞는 자리 2개(other — 직접 to를 정한 일감 등): web_research:gemini:orchestrator, doc_watch:claude_api:work
