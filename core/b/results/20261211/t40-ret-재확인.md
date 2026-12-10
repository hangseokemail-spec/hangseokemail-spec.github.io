# TOP40 수익률 ret.json 재확인 — 2026-12-11 08:22 KST (B 실행기)

- `core/data/t40/ret.json` **있음** — 08:12 brief-precheck 커밋(b4d14b1)이 만듦(`made` 2026-12-11T08:12+09:00, `asof` 2026-12-10, 숫자판 seoks/data/board/2026-12-10.json).
- `list` **22개**, `miss` **0개**(빠진 종목·까닭 없음).
- `last_run.json`: ok true · why "22/22 · 빈 곳 0" — 12/10 실패 기록은 풀렸다.
- 참고: 22종목 모두 `src.direct`(개별 시세 직접), `src.pool` 0 — 풀 시세에서 읽은 종목이 없다. 지금은 문제 아님. 풀에 TOP40 소형주가 들어오면 direct 호출이 줄어든다(대안: 필요하면 core 수집 쪽에 원천 요청).
- 숫자판 대상이 40이 아니라 22인 것은 그날 board의 신고가 종목 수(대상 22/22)대로다.
- 고칠 것: 없음(load_board·get_daily 경로 손대지 않음).
