# seoks 주문서

## O-seoks-1 가중치 점검에 '판단 과정 기록' 넣기  [상태: 완료(2026-11-27)]
- 할 일: seoks 저장소 WEIGHTS.md 맨 위(목차 다음)에 다음 한 단락을 넣는다. "가중치·팩터·구간 경계를 바꾸거나 유지하기로 정할 때는 허브 저장소 core/decisions/APP_DECIDE.md를 따른다: 채점 먼저 → 합동 검토 권고 읽기 → 바꾸는 안·권고안·유지 비교 → 미리 적는 예측·자신감과 함께 decision 줄을 먼저 푸시 → 그 뒤 가중치 파일 변경 → 옛 가중치 점수를 data/shadow/에 review_on까지 계속 계산. 결정은 현황판 위원회가 마지막으로 내린다." 다른 내용은 고치지 않는다. 그림자 계산 코드는 첫 변경 때 만든다(지금은 만들지 않음).
- 완료 기준: WEIGHTS.md에 단락이 들어가고 STATUS.md 현황판 줄에 'O-seoks-1 완료'.
- 실행: A 실행기 (11/27 다시 맡김 — 11/26 실행기에 저장소가 안 붙어 막혔던 것을 실행기 새 판으로 고침)

## O-seoks-2 리모델링 반영: 가중치 주기·측정·수정판 (선생님 결정 11/28 08:46)  [상태: 완료(2026-11-28 09:40, 계정 A 「증시 풍향계」 대화 — seoks 4fa8c82·882c24e·90dd1e2)]
- 가중치(결정 1): WEIGHTS.md를 '주간(일요일)은 점검·그림자만, 바꾸는 것은 매달 첫째 일요일 한 번 ±0.05 이하, 지표 넣고 빼기는 분기'로 고친다. 조정식 새 = 옛 + λ×(목표 − 옛), λ = n÷(n+20), n은 겹치지 않는 독립 표본 수. 바꾸려면 셋 다: 26주 확인 구간 부호 같음·'새 것 − 그림자' 2번 연속 플러스·같은 비중(1/N)보다 나음. 지금 '매주 소폭' 문구는 지운다.
- 발행: 06:30 숫자판(코드), 06:40 해석 덧붙임. DAILY.md에 '해석이 늦어도 숫자판은 06:28:30에 푸시' 한 줄.
- 측정(선생님 지시 11/28 — 12/5 보고): 절차 문서 마지막 단계에 'core/ops/README.md대로 일꾼 토큰(runlog.py add)·주 세션 한 줄(runlog.py run)·외부 API(runlog.py api 또는 그 저장소 data/ops/api_log.jsonl)를 적는다' 한 단락을 넣고, 외부 API를 부르는 코드(GPT·Gemini·Claude API·Finviz·힉스필드)는 응답의 사용량을 그 자리에서 api_log에 한 줄씩 남기게 고친다.
- 수정판(선생님 결정 11/28): 마감이 먼저. 늦게 온 정보로 고치면 그날 반영하고 판 머리에 「수정판 HH:MM — 무엇을 고쳤나」 한 줄, 원판은 남긴다. 같은 원천 때문에 수정판이 한 주 2번 넘으면 STATUS.md에 적는다.
- 완료 기준: WEIGHTS.md·DAILY.md 고침, STATUS.md 현황판 줄에 'O-seoks-2 완료'.
- 실행: A 실행기

## O-seoks-3 깃허브 Pages 404 대비: 달력·알림 주소를 seoks.app으로 (11/29 수집 점검)  [상태: 진행(2026-11-29 07:30 — A 실행기)]
- 왜: `scripts/usday.py`가 휴장일 표를 raw·github.io 두 곳에서만 읽는데 11/28부터 둘 다 404라 "주말만 확인"으로 떨어진다(12/25·1/1 같은 휴장일을 거래일로 잘못 볼 수 있음). 알림·내보내기 링크도 github.io(404)를 가리킨다.
- 할 일(seoks): `usday.py` `CAL_URLS` 맨 앞에 `https://seoks.app/core/calendar.json`을 넣고 요청에 User-Agent(예 `seoks-usday/1.0` — seoks.app은 파이썬 기본 UA를 403으로 막음). `scripts/actions_run.py` 알림 기본 url과 `scripts/export_db.py` `SITE`를 `https://seoks.app/seoks/`로. 고친 뒤 `python3 scripts/usday.py 2026-12-25`가 휴장으로 나오는지 확인.
- 완료 기준: usday가 calendar.json을 읽음(CAL_NOTE에 '읽기 실패'가 없음). STATUS.md 현황판 줄에 'O-seoks-3 완료'. 아침 창에는 하지 않는다.
- 실행: A 실행기
