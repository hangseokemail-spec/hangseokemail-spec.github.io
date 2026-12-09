# 뇌 로직 지표 M1~M9 — 발행물별로 따로 (D-hq-2026-12-09-4, 일감 20261209-1655)
- 하루 한 장 `<날짜>.json` = `{"date", "brief": {M1…M9, weights}, "seokonomy": {M1…M9, weights}}` — 틀은 `core/thesis/imp_weights.py metrics_doc()`.
- 무게: 브리프 파급력 0.5 : 선점 0.5, 석코노미 0.3 : 0.7(`core/thesis/imp_weights.json`, 동결 뒤 고정).
- 조용한 선행 글 1~3위 매일 최소 1건(`quiet_top3_min`)은 **브리프에만**. 석코노미 칸에는 없다.
- 일일 계산·비상 감시 서버 예약은 일감 20261209-1700의 10번에서 붙인다.
