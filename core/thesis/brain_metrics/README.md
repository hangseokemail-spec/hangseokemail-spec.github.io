# 뇌 로직 지표 M1~M9 — 발행물별로 따로 (D-hq-2026-12-09-4, 일감 20261209-1655)
- 하루 한 장 `<날짜>.json` = `{"date", "brief": {M1…M9, weights}, "seokonomy": {M1…M9, weights}}` — 틀은 `core/thesis/imp_weights.py metrics_doc()`.
- 로직 원본 `core/council/2026-12-09-brain/final.md`(확정본), 동결 2026-12-15~2027-01-15(사전등록 `core/factors/scout/20261215-동결-사전등록.md`). 지표는 12/15 판부터 쌓는다(12/14 판까지 시험 운전 제외).
- 무게: 브리프 파급력 0.5 : 선점 0.5, 석코노미 0.3 : 0.7(`core/thesis/imp_weights.json`, 동결 중 고정).
- 줄: new 공개 지면 · old 옛 순서 · spread 확산순 · random 무작위 · blend 점수순(구제 전) · rescued 구제 뒤. M2~M4는 갈래별 대칭 채점(`arms`), M7·M8은 동결 기간 실제로 고른 줄만, `apply`는 판마다 정상 적용·실패·미상 수.
- `week-<날짜>.json`: 동결 첫 주 점검(12/20, 사전등록 7절).
- 조용한 선행 글 1~3위 매일 최소 1건(`quiet_top3_min`)은 **브리프에만**. 석코노미 칸에는 없다.
- 일일 계산·비상 감시: 서버 brain-metrics 23:55.
- **월간 회차(12/9 17:09 석스님, final.md 10절)**: 판정은 1/13(창 12/15~1/13)·2/12(창 1/14~2/12)·3/12 … 매달, 회차 창 안 원래 분자·분모로 다시 셈 — `core/thesis/brain_rounds.py`(회차표·익은 라벨·회차 보고 `rounds/<n>회차.md`, 고칠 후보 최대 3항·전후 값·이유). 1회차 '해가 없나'(y5), 2회차부터 4주, 3회차부터 8주 라벨 정식. 13주는 `label.max`에 기록만. 하루 장에는 `round`(그날 들어갈 회차) 칸.
- **앞보기 상한 3개월(기본 2개월) 코드로 막음**: 고리 `lag` > 92일 → `lines.py lags` 경고·빠른 시험 '제외'·채점은 92일로 줄임 / 면 `next_check` > 기준일+92일 → `frame_score` 'frame-reject' / 예측 `check.by` > 판+92일 → `predict.py check` 거절, outcomes의 옛 줄은 `fusion_score` '참고'(신뢰도 계산 제외).
