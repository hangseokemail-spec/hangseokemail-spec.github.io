# A한도 넘김 — 그록 받기·평가 (12/21) 결과
- 한 사람: B 실행기(즉시) 04:47 — 계정 A 한도(until 12/21 20:00) 대행
- 본판: `core/grok/inbox/2026-12-21.json`(04:05 KST, GitHub 커밋, partial 아님) — 04:50까지 A 예약·서버 grok-main-pull 모두 안 옮겨 B가 `pull_main.py run`으로 합침
- 합침: news-data `data/raw/2026-12-20/x_evening.json`(새로 만듦) 48개·`x_grok.json` primary — news-data 커밋 75cba89. inbox → done
- 수치(score.jsonl 12/21 줄, evaluated true): 글 48(일반 45·로켓슬라 3), 주소 꼴 100%, view2 82%, view3 32(71%), view0 2, 한국어 11·중일 5, 600자 넘는 text 27(최대 3,501), 12/20 본판과 겹침 0, rumor 2
- 평가: ORDERS.md '지난 회차 평가' 12/21 줄 + '★ 다음 회차 꼭 할 것' 판 2026-12-21 04:55(12/22 화 정규장 창 50개↑ · 이 파일 밖 규칙 출처 적기 · view3 깐깐하게)
- 걸린 것: 그록이 ORDERS에 없는 '석스님 기준'(text 전문 3,500자·로켓슬라 길고 실질적인 글만·조회 300 미만 10%)을 따른다고 적음. 전략실 확인 필요 — 확인 전까지 ★2로 "전문 허용하되 앞 600자에 숫자 핵심, 로켓슬라 새 글·인용은 모두"로 둠.
