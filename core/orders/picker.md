# picker 주문서

## O-picker-1 월간 재조정·주간 검토에 '판단 과정 기록' 넣기  [상태: 새로]
- 할 일: chart/MONTHLY.md 맨 위에 다음 한 단락, chart/WEEKLY.md 맨 위에 그 첫 문장만 넣는다. "모델·특징·판정 규칙을 바꾸거나 유지하기로 정할 때는 core/decisions/APP_DECIDE.md를 따른다: 채점 먼저 → 합동 검토 권고 읽기 → 새 모델·권고안·유지 비교(채택 규칙: 개선된 연도 비율 60% 이상 + 전체 하락 없음) → 미리 적는 예측·자신감과 함께 decision 줄을 먼저 푸시 → 그 뒤 모델 교체 → 옛 모델 판정을 chart/data/shadow/에 review_on까지 계속 계산. 결정은 Picker 위원회가 마지막으로 내린다." 다른 내용은 고치지 않는다.
- 완료 기준: 두 파일에 단락이 들어가고 STATUS.md Picker 줄에 'O-picker-1 완료'.
- 실행: A 실행기

## O-picker-2 종가 판정(chart-daily)을 07:10에서 06:35 KST로 당기기  [상태: 새로]
- 왜: Seok's Bridge 아침 총평(협의체)이 Picker 꼭지·바닥 점검과 TOP10 판정을 다 받은 뒤에 시작한다. 지금은 07:10에 나와 총평이 08:10 넘어 나간다. 06:35면 08:00 전후로 낼 수 있다.
- 할 일: `.github/workflows/chart-daily.yml` cron `10 22 * * 1-5`(07:10 KST)를 `35 21 * * 1-5`(06:35 KST)로. 미국 마감(겨울 06:00 KST) 뒤 야후·Finviz 값이 06:30이면 들어오는지 3거래일 확인하고, 모자라면 06:45로. 예비 실행(07:30 KST)을 하나 더 둬서 첫 실행이 값을 못 받았을 때 다시 돈다. `chart/CLAUDE.md`·`core/STATUS.md`·가판대 CLAUDE.md 3절의 '판정 화~토 07:10' 표기도 고친다.
- 완료 기준: 3거래일 연속 06:50 전에 `chart/data/market_turn.json`·`top10.json`의 asof가 그날 미국 날짜.
- 실행: A 실행기
