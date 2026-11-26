# Paper·SEOKONOMY 주문서

## O-paper-1 저녁 점검에 주문서 확인 단계 더하기 (W-P-4)  [상태: 새로]
- 할 일: 18:40 저녁 점검의 맨 처음에 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/orders/index.json 을 읽고, `b-account`가 pending이면 `core/orders/b-account.md`의 '새로' 주문(계정 B 예약 끄기·바꾸기)을 처리한다. 처리 뒤 그 주문 상태를 완료로, index.json의 b-account `done_hash`를 지금 `hash`로 맞춰 푸시한다. 이 단계는 1분 안에 끝나야 하고, 주문이 없으면 바로 다음 일로 간다.
- 완료 기준: EDITOR.md(또는 저녁 점검 지시문)에 이 단계가 들어가고, 다음 저녁 점검 기록에 '주문서 확인' 한 줄이 남음.
- 실행: 계정B(Paper 프로젝트 창) — 이것이 선생님이 붙여 넣는 마지막 지시문이다.
