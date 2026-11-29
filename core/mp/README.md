# core/mp — 증권사 모델 포트폴리오(Street MP) 자료

Seok's Bridge `desk/`의 Street MP 탭과 Brief 'Street MP' 칸이 `core/mp/latest.json` 하나만 읽는다. 파일이 없으면 탭은 "첫 수집이 끝나면 여기에 채워집니다"만 보이고 Brief 칸은 나오지 않는다.

## latest.json 형식
```json
{"updated": "2026-11-30T17:47:00+09:00",
 "series": [
  {"id": "ss", "broker": "삼성", "name": "Samsung Top Pick 10", "series_ko": "Global Portfolio",
   "cad": "Weekly", "issued": "2026-11-30", "next": "2026-12-07",
   "holdings": ["NVDA", "GOOGL"], "added": ["GEV"], "dropped": ["ORCL"],
   "fresh": true, "ref": false, "url": "원문 PDF 주소"}]}
```
- `cad`: `Daily` · `Weekly` · `Twice`(월 2회) · `Monthly`.
- 주간·월간은 새 호가 나올 때까지 같은 줄을 그대로 둔다(덮어쓰기는 새 호가 나온 날만).
- `fresh`: 전날 08:30 뒤에 들어온 새 호면 true(그날 Brief '새로 나온 호'·'새로 담음/빠짐'에 쓰임).
- `added`/`dropped`: 바로 앞 호와 비교한 편입·편출(리포트에 편입/편출 표기가 있으면 그것을 우선).
- `ref: true`(키움)는 합의 셈에서 뺀다. Daily도 합의 셈에서 뺀다.
- 공개 화면이라 종목 티커·편입/편출·원문 링크만 둔다. 증권사 비중 숫자와 리포트 문장은 넣지 않는다.
- 원본 기록은 `core/mp/<id>/<발간일>.json`(추가만).

## 시리즈(2026-11-29 선생님 결정 — KB는 받을 방법이 생기면 넣는다)
| id | broker | name | cad | 원천 |
|---|---|---|---|---|
| shd | 신한 | Shinhan Daily Picks | Daily | 네이버 리서치 시황 '신한 Global Daily' 안 '해외주식 & ETF 포트폴리오 Top Pick' |
| shp | 신한 | Shinhan Portfolio | Monthly | 참신한 자산전략 '신한 포트폴리오' 절(네이버 리서치 투자정보 21 / 신한금융 아카이브) |
| ss | 삼성 | Samsung Top Pick 10 | Weekly | 삼성증권 리서치 Global Portfolio 공개 PDF(samsungpop.com) — Top Pick List |
| hw | 한화 | Hanwha 5050 MP | Monthly | 네이버 리서치 투자정보(한화 16) 미국주식 월간 MP |
| im | iM | iM Global Watch List | Twice | 네이버 리서치 투자정보(iM 61) |
| mr | 미래에셋 | Mirae Global ETF Strategy | Monthly | 미래에셋 리서치 공개 PDF 글로벌 (ETF) 주식 전략 |
| hn | 하나 | Hana Global ETF Weekly | Weekly | 네이버 리서치 투자정보(하나 57) 관심 ETF List |
| kw | 키움 | Kiwoom Global ETF Strategy | Monthly, ref | 키움 리서치 글로벌 ETF 투자전략 |
