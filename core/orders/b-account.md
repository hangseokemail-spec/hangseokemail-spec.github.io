> **이 주문서는 폐기 — 계정 B 없음**(2026-11-28 23:00 선생님 결정: "모든 정보에서 계정 B는 아예 빼고 판을 다시 설계 해"). 아래는 기록으로만 남긴다. 실행하지 않는다.

# 계정 B 주문서 (계정 B에서만 할 수 있는 일: B에 걸린 예약 끄기·바꾸기)

Paper 프로젝트의 저녁 점검(18:40)이 맨 처음 이 파일을 본다(PLAN 0-1절 4). 처리하면 [상태]를 완료로 바꾸고 STATUS.md 해당 앱 줄에 '○○ 예약 꺼짐(날짜)'을 적는다.

## O-b-1 계정 A로 옮긴 예약 끄기  [상태: 폐기(B 없음 — 2026-11-28 선생님 결정)]
- 할 일: `core/orders/handover.json`을 읽는다. 항목마다 **`a_check`에 '통과'가 적혀 있고 `b_off`가 비어 있는 것만** 계정 B의 그 옛 예약(`b_old`)을 끈다(삭제가 아니라 끄기). 끈 항목은 `b_off`에 "<KST 날짜> 꺼짐"을 적고, STATUS.md 그 앱 줄에 '<이름> 예약 꺼짐(날짜)'을 적는다.
  - seoks_comment: 현황판 06:04 아침 코멘트 · seoks_weights: 현황판 토요일 가중치 점검 · sayo: 사요 07:47 · picker_weekly: Picker 토요일 주간 · picker_monthly: Picker 매달 2일 월간 · top100_earn: TOP100 화·목·토 08:23(trig_01B4TFuxR6SmB2D9Fq7cxGKE)
  - `a_check`가 비었거나 `a_issue`가 있는 항목은 끄지 않는다(그 B 예약이 계속 일한다).
- 아직 안 끈 항목이 남으면 [상태]를 '새로'로 두고 index.json의 done_hash를 맞추지 않는다(다음 저녁 점검이 다시 본다). 여섯 항목을 다 끄면 [상태: 완료(날짜)]로 바꾸고 `python3 core/tools/orders_index.py` 뒤 b-account `done_hash`를 지금 `hash`로 맞춘다.
- 완료 기준: handover.json 여섯 항목 모두 b_off가 채워짐.
- 실행: 계정B(Paper 저녁 점검)

## O-b-2 계정 B의 Paper·SEOKONOMY 예약 끄기 (선생님 결정 11/28 06:30 — 제작을 계정 A 새 프로젝트로 옮김)  [상태: 폐기(B 없음 — 2026-11-28 선생님 결정)]
- 조건: `core/orders/handover.json` 의 `paper_daily.a_check`에 12/1(화) 첫 실발행 '통과'가 적힌 뒤에만 한다(그 전에는 아무것도 끄지 않는다).
- 할 일(계정 B Paper 채팅에서):
  1. 바로 끄기: 채팅 깨우기(send_later) 전부(주간지 채팅·옛 채팅 session_01AmPJk5JN4RKMJJ7hPU9tvM), 18:40 저녁 점검(trig_01NDqeCKJRUyQRcdHhDxrvjg 등), X·한경 수집(trig_01EV9HGarMUQZYhfiQu2xb9j — 계정 A의 컴퓨터 묶음 예약이 a_check 통과한 뒤).
  2. 12/8까지 안전장치로 두었다가 끄기: 「Seok's Paper 아침 신문 발행」(trig_01TQQEdTmNTYCqreLDKDwE6R), 「SEOKONOMY 주간지 발행」(trig_01DsRhGLTWn9G6ChCS4hCN4D). 둘 다 claim(`by`: "A 예약")을 보면 건너뛰는지 12/1·12/5 아침에 확인.
  3. 끈 것마다 handover.json 그 항목 `b_off`에 날짜.
- 옛 채팅이 남아 있는 동안은 claim을 덮어쓰지 않는다(11/28 06:20 사고).
- 실행: 계정B(Paper 저녁 점검 또는 계정 B Paper 채팅)

## O-b-3 계정 B Paper 프로젝트 문서 내보내기 (11/28)  [상태: 폐기(B 없음 — 2026-11-28 선생님 결정)]
- (폐기 전 기록: 2026-11-28에 이미 완료 — 드라이브 'AI/Seoks App/Paper 이전'에 내보냄)
- 할 일: 계정 B Paper 프로젝트의 프로젝트 문서(인수인계서·남은 일·결정 이력)와 그 프로젝트 지침을 구글 드라이브 'AI/Seoks App/Paper 이전' 폴더에 문서로 내보낸다(계정 A에서는 계정 B 프로젝트를 읽을 수 없어서). 저장소에 이미 있는 내용은 되풀이하지 않고 저장소에 없는 것만.
- 완료 기준: 폴더에 문서가 있고 STATUS.md Paper 줄에 'O-b-3 완료'.
- 실행: 계정B(Paper 채팅 — 오늘 저녁 점검이나 선생님이 그 채팅을 열 때)
