# core/brief — 석스 브리프(화~토 08:30)·석코노미(토 10:00) 공정 자리
- 본문 문단은 공용 `core/ui/textfit.js` 한 줄로 짠다(양쪽 정렬 + 줄마다 글자 사이 고르게, 2026-12-10 석스님 "앞으로 모든글 적용") — 화면 맨 아래 스크립트 줄을 지우지 말 것, 자간·양쪽 정렬을 따로 흉내 내지 않음. 쓰는 법 `core/ui/README.md`. 브리프·석코노미 화면의 상자 폭 맞춤만 `brief/lib.js` `fitBoxes`.
경로·칸 이름·숫자 토큰(`⟦series|measure|fmt⟧` → 잠금 때 `{{nN}}`+`nums`)·시각·코드 이름은 **`CONTRACT.md` 한 장이 원본**이다(근거 `core/council/2026-12-05-two-papers/runbook/RUNBOOK.md` 1절).
시험 판은 `sample/2026-12-08.json`, 발행일 판정은 `python3 core/brief/tools/today.py [--date …] [--slot digest|weekly]`(끝 코드 0 발행·3 쉼, `rehearsal/ON`이면 시험 모드).

**그림 규칙(2026-12-10 석스님 "다른 것도 다 코드로 점검")**: 브리프 화면의 모든 그림은 `core/brief/tools/figure_check.py`가 '그림 끝 값·기간 변화 = 같은 화면에 적힌 숫자, 같은 기준일, 빈 점·0 없음'으로 매일 잠금 전 검사(checks.run → brief-precheck 08:05·08:12, pre '고칠 것' · lock 경고)에서 본다. 새 그림을 넣으면 ① 그 `<svg>`에 `data-fig="<칸 id>" data-asof data-v`를 남기고 ② `figure_check.py` FIGS에 같은 id로 검사 줄을 더한다 — `python3 core/brief/tools/figure_check.py selftest`가 화면 코드의 data-fig와 그림 함수 목록을 맞춰 보아 빠지면 실패한다. 표로 보기: `figure_check.py --ed <판> --md <파일>`.
