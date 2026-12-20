# 배치표 성적표 2026-W51 (2026-12-20, 최근 28일) — core/tools/routing_review.py

석스님 12/9 05:25 "그 회사 그 모델이 잘하는지 체크해서 아니다 싶으면 바로 더 잘하는 회사로 교체". 규칙 routing.json switch_rule (판정 6건↑·채택률 15%p·오류·늦음 0.2).

| job | 칸 | 자리 | 결과 | 채택률(판정) | 오류 | 늦음 | 평균 초 | 달러 |
|---|---|---|---|---|---|---|---|---|
| long_doc_extract | primary | gemini:hydrogen | 178 | 100%(172) | 1% | 0% | 86 | 0.00 |
| long_doc_extract | alt | claude_api:work | 2 | 100%(2) | 0% | 0% | 41 | 0.00 |
| code_review | primary | gemini:hydrogen, gpt | 133 | 68%(28) | 1% | 0% | 58 | 0.00 |
| code_review | alt | gemini, gemini:carbon | 92 | 68%(25) | 8% | 0% | 185 | 0.00 |
| code_review | other | gemini:neon | 2 | -(0) | 0% | 0% | 195 | 0.00 |
| plan_review | alt | gemini, gemini:neon, gemini:orchestrator, gpt | 15 | 83%(3) | 0% | 0% | 107 | 0.00 |
| web_research | other | gemini:orchestrator | 2 | -(0) | 0% | 0% | 642 | 0.00 |
| council_seats | primary | gpt | 31 | 100%(1) | 0% | 0% | 101 | 0.00 |
| council_seats | other | gemini, gemini:carbon, gemini:neon, gemini:orchestrator, muse | 19 | 100%(1) | 16% | 6% | 331 | 0.00 |
| brief_final | primary | gpt | 4 | 100%(1) | 25% | 0% | 61 | 0.00 |
| design_council | alt | gemini, gemini:neon | 6 | -(0) | 67% | 0% | 101 | 0.00 |
| design_council | other | gpt | 8 | -(0) | 50% | 0% | 94 | 0.00 |
| design_trend | primary | gemini:neon, gpt | 2 | -(0) | 0% | 0% | 334 | 0.00 |
| design_trend | other | grok | 2 | -(0) | 100% | - | - | 0.00 |

## 판정
- digest_classify: 표본 없음(한쪽) (지금 primary gemini:neon · alt claude_api:work)
- report_card: 표본 없음(한쪽) (지금 primary gemini:neon · alt claude_api:work)
- long_doc_extract: 그대로(판정 172·2/6) (지금 primary claude_api:work · alt gemini:hydrogen)
- judgment: 표본 없음(한쪽) (지금 primary claude_session · alt claude_api:judge)
- korean_final: 표본 없음(한쪽) (지금 primary claude_api:work · alt claude_api:judge)
- code_review: 그대로 (지금 primary gpt:gpt-6.3-astra · alt gemini:carbon)
- plan_review: 표본 없음(한쪽) (지금 primary gpt:gpt-6.3-astra · alt both:gpt+gemini)
- rebuttal: 표본 없음(한쪽) (지금 primary gpt:gpt-6.3-astra · alt claude_api:judge)
- polish: 표본 없음(한쪽) (지금 primary gemini · alt muse → pickle)
- draft_check: 표본 없음(한쪽) (지금 primary gpt · alt )
- draft_redteam: 표본 없음(한쪽) (지금 primary gemini · alt )
- web_research: 표본 없음(한쪽) (지금 primary gpt · alt grok)
- numbers_xcheck: 표본 없음(한쪽) (지금 primary both:gpt+gemini · alt gemini:neon)
- light_text: 표본 없음(한쪽) (지금 primary gemini:neon · alt claude_api:fast)
- council_seats: 표본 없음(한쪽) (지금 primary gpt:gpt-6.3-astra x1(판단·로직·해석 자리) + claude x2(서로 안 보게) · alt gpt:gpt-6.3-astra x2)
- brief_final: 표본 없음(한쪽) (지금 primary gpt:gpt-6.3-astra · alt claude_session)
- seokonomy_rebuttal: 표본 없음(한쪽) (지금 primary gpt:gpt-6.3-astra · alt claude_api:judge)
- design_council: 표본 없음(한쪽) (지금 primary claude_session(Opus 급 의장) + gemini:neon x1 + gpt:gpt-6.3-astra x1(판단·반론석) + muse x1(큰 일만) · alt gemini:carbon x1(아스트라가 15분 넘게 늦을 때))
- design_trend: 표본 없음(한쪽) (지금 primary muse + gemini:neon + grok + gpt:gpt-6.3-astra (동시) · alt gemini:carbon)
- x_collect: 표본 없음(한쪽) (지금 primary grok · alt gpt:gpt-6.3-astra)
- code_write: 표본 없음(한쪽) (지금 primary gpt:gpt-6.3-astra · alt claude_session(Fable·Opus) / B)
- video: 표본 없음(한쪽) (지금 primary gpt:gpt-6.3-astra · alt claude_session)
- image: 표본 없음(한쪽) (지금 primary gpt:image + gemini:nano-banana-3 · alt higgsfield(2027-01-03까지))
- sns_research: 표본 없음(한쪽) (지금 primary muse · alt grok)
- login_fetch: 표본 없음(한쪽) (지금 primary pickle · alt vooy)
- errand: 표본 없음(한쪽) (지금 primary vooy · alt pickle)
- gpt_general: 표본 없음(한쪽) (지금 primary dot · alt gpt:gpt-6.3-astra)

## 바꾼 것 — 없음
- 배치표 칸에 안 맞는 자리 20개(other — 직접 to를 정한 일감 등): council_seats:gemini:orchestrator, council_seats:gemini, web_research:gemini:orchestrator, council_seats:gemini:neon, design_council:gpt, code_review:gemini:neon, review:gpt, code:gpt, review:gemini, review:gemini:neon, review:gemini:hydrogen, council_seats:gemini:carbon
