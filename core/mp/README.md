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
- `fresh`: 전날 Bridge 발행(08:30) 뒤에 들어온 새 호면 true(그날 Brief '새로 나온 호'·'새로 담음/빠짐'에 쓰임).
- `added`/`dropped`: 바로 앞 호와 비교한 편입·편출(리포트에 편입/편출 표기가 있으면 그것을 우선).
- `ref: true`(키움)는 합의 셈에서 뺀다. Daily도 합의 셈에서 뺀다.
- 공개 화면이라 종목 티커·편입/편출·원문 링크만 둔다. 증권사 비중 숫자와 리포트 문장은 넣지 않는다.
- 원본 기록은 `core/mp/<id>/<발간일>.json`(추가만).

## 시리즈와 수집 상태 (2026-11-29 첫 수집)
| id | broker | name | cad | 원천 | 상태 |
|---|---|---|---|---|---|
| shd | 신한 | Shinhan Daily Picks | Daily(영업일) | 네이버 리서치 데일리 'Daily 신한생각' 1면 '해외 주식 및 ETF 추천 종목'(월간 탑픽 10선을 매일 싣음) | 자동 |
| shp | 신한 | Shinhan Portfolio | Monthly(월초) | 네이버 리서치 투자전략 '참신한 자산전략' — '포트폴리오: ② 글로벌 주식' 표 | 자동(한글 종목명 → names.json) |
| im | iM | iM Global Watch List | Twice(약 2주) | 네이버 리서치 투자전략 '[Global Watchlist]' | 자동 |
| hn | 하나 | Hana Global ETF Weekly | Weekly(화) | 네이버 리서치 투자전략 '[Global ETF] ETF 트렌드 & 포트폴리오' | 자동 |
| ss | 삼성 | Samsung Top Pick 10 | Weekly | samsungpop.com 공개 PDF — 이 작업 공간·깃허브(해외 IP)에서 410 차단 | 못 받음 |
| hw | 한화 | Hanwha 5050 MP | Monthly | 2026년 네이버에 미국주식 5050 MP가 안 올라옴('[MP전략]'은 국내 MP) | 못 찾음 |
| mr | 미래에셋 | Mirae Global ETF Strategy | Monthly | 미래에셋 리서치 게시판(categoryId=1539)이 자동 접속에 빈 화면 | 못 받음 |
| kw | 키움 | Kiwoom ETF Weekly | Weekly(월) | 선생님 결정(11/29)으로 대신하기로 함 — 그러나 내용이 자금 흐름·수익률 표뿐, 추천 목록이 없음 | 보류 |
| kbd | KB | KB 리서치 모닝코멘트 | Daily | 네이버 데일리 매일 올라옴. 11/25·11/27 원문(2쪽)에는 추천 종목 표가 안 보임 — 어느 쪽인지 선생님 확인 대기 | 보류 |

- 수집기: `collect.py` — **아마존 서버 작업 `core-mp`**(core/runner/jobs.json, 월~금 21:47·23:47 KST, `core/kick/core-mp.txt` 푸시로 바로 실행). 깃허브 Actions는 11/28부터 안 씀.
- 원문 PDF는 공개 저장소에 두지 않고 비공개 `seoks-ledger/reports/<YYYY-MM>/`에 쌓는다(서버 작업이 `REPORT_PDF_DIR`로 넘김). 많이 본 리포트 목록은 `core/reports/`(작업 `core-reports`, 월~금 10:07·21:27). 읽기 실패는 `review/`, 마지막 실행 결과는 `last_run.json`.
- 새 한글 종목명이 나오면 그 호는 `review/`로 빠진다 → `names.json`에 한 줄 더하고 kick.
- **텔레그램 리포트에서 온 모델 포트(11/29 18:01 선생님 "모델 포트 있는거 보면 분석실에게 전달하면 브리핑에 쓸거야")**: 서버 `tg-getfeed-pdf`가 미국·15쪽 이상 원문에서 모델 포트를 찾으면 seoks-ledger `reports/telegram/getfeed/mp_queue.jsonl`에 한 줄(제목·발간일·쪽수·원문 경로). Bridge(분석실)는 세션에 seoks-ledger가 붙어 있으면 아침 발행 때 새 줄을 읽어 위 시리즈에 없는 것은 Brief '시장의 시각' 재료로만 쓰고(공개에는 증권사·티커·편입/편출만), 꾸준히 나오는 시리즈면 지휘 본부가 위 표에 새 id로 올린다.
