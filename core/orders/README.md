# 주문서 (core/orders/)

지휘 본부(계정 A 「Seoks App」)가 각 앱에 내리는 지시를 여기에 쓴다. 계획 전체는 `../PLAN.md`, 진행은 `../STATUS.md`.

- 파일: `<앱>.md` — `hq`(지휘 본부 자신), `paper`(Paper·SEOKONOMY), `seoks`(현황판), `etf`, `top100`, `picker`, `stock`, `guru13f`, `b-account`(계정 B에서만 할 수 있는 일).
- 주문 한 개의 모양:
  ```
  ## O-<앱>-<번호> <제목>  [상태: 새로|진행|완료|막힘]
  - 할 일: …
  - 완료 기준: …
  - 실행: A 실행기 | 계정B | 선생님
  ```
- 지휘 본부만 주문을 쓰고 지운다. 실행한 쪽은 그 주문의 [상태]와 STATUS.md 자기 줄만 고친다.
- 주문서가 바뀌면 `core-orders` 액션이 `index.json`에 `pending: true`를 켠다. 실행기는 끝나면 `done_hash`를 지금 `hash`로 맞춘다(그러면 pending이 꺼진다).
