# 계정 B 주문서 (계정 B에서만 할 수 있는 일: B에 걸린 예약 끄기·바꾸기)

Paper 프로젝트의 저녁 점검(18:40)이 맨 처음 이 파일을 본다(PLAN 0-1절 4). 처리하면 [상태]를 완료로 바꾸고 STATUS.md 해당 앱 줄에 '○○ 예약 꺼짐(날짜)'을 적는다.

## O-b-1 계정 A로 옮긴 예약 끄기  [상태: 새로]
- 할 일: `core/orders/handover.json`을 읽는다. 항목마다 **`a_check`에 '통과'가 적혀 있고 `b_off`가 비어 있는 것만** 계정 B의 그 옛 예약(`b_old`)을 끈다(삭제가 아니라 끄기). 끈 항목은 `b_off`에 "<KST 날짜> 꺼짐"을 적고, STATUS.md 그 앱 줄에 '<이름> 예약 꺼짐(날짜)'을 적는다.
  - seoks_comment: 현황판 06:04 아침 코멘트 · seoks_weights: 현황판 토요일 가중치 점검 · sayo: 사요 07:47 · picker_weekly: Picker 토요일 주간 · picker_monthly: Picker 매달 2일 월간 · top100_earn: TOP100 화·목·토 08:23(trig_01B4TFuxR6SmB2D9Fq7cxGKE)
  - `a_check`가 비었거나 `a_issue`가 있는 항목은 끄지 않는다(그 B 예약이 계속 일한다).
- 아직 안 끈 항목이 남으면 [상태]를 '새로'로 두고 index.json의 done_hash를 맞추지 않는다(다음 저녁 점검이 다시 본다). 여섯 항목을 다 끄면 [상태: 완료(날짜)]로 바꾸고 `python3 core/tools/orders_index.py` 뒤 b-account `done_hash`를 지금 `hash`로 맞춘다.
- 완료 기준: handover.json 여섯 항목 모두 b_off가 채워짐.
- 실행: 계정B(Paper 저녁 점검)
