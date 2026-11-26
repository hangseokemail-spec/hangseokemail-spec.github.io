# 판단 기록 (PLAN 3-4절)

모든 앱의 판단 변경을 `<YYYY-MM>.jsonl`에 한 줄씩 쌓는다(추가 전용). 한 줄 예:

```json
{"date":"2026-12-06","app":"seoks","kind":"weight","target":"tc.vix","from":12.0,"to":12.5,"reason":"최근 26주 맞는방향 강도 0.31→0.38, 장기와 같은 부호","by":"fable-5.2","review":"2027-03-06","grade":"13주 뒤 풍향계 방향 적중률 변화"}
```

종류(kind): weight · factor_add · factor_drop · model_swap · rule_change · editorial · model_book · my_book(선생님이 원할 때만).
채점기가 `review` 날짜에 같은 파일에 `{"kind":"grade","ref":<원래 줄 날짜+대상>,...}` 줄을 덧붙인다. 매달 둘째 일요일 합동 검토 때 `digest-<YYYY-MM>.md`로 요약한다. 유료 원문·보유 종목·계좌 숫자는 넣지 않는다.
