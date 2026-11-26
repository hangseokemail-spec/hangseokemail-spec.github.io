# Seok's Bridge 협의체 운영서 (COMMITTEE.md)

매일 아침 Seok's Bridge의 총평(Brief)과 모델 포트 두 개의 주문을 정하는 절차다. 지휘 본부(claude.ai 「Seoks App」, 계정 A)의 예약이 이 파일대로 돈다. 바꿀 때는 지휘 본부만 바꾼다.

## 0. 원칙
- **허접하게 낼 바엔 내지 않는다.** 자료가 다 들어오기 전에는 시작하지 않는다(`bundle.py --check`). 08:00은 목표이지 마감이 아니다. 자료가 늦으면 기다렸다가 낸다(최대 11:30까지 기다리고, 그래도 없으면 그날은 쉬고 Brief에 한 줄로 이유를 남긴다).
- **숫자는 묶음에서만.** 재료 묶음 `core/bridge/bundle/<판>.md`(원본 `/tmp/bridge/raw/<판>/`)에 없는 숫자는 쓰지 않는다. 묶음 뒤 새 소식이 필요하면 분석가마다 웹 검색 5회 이하, 출처를 적는다.
- **해석은 협의, 집행은 코드.** 체결·평가·채점은 `core/model/engine.py`가 한다. 협의체는 주문과 근거만 낸다.
- **발행일**: Seok's Paper가 나오는 날(화~토, 미국 휴장 다음 날 쉼). 첫 판은 2026-11-26(휴장판).

## 1. 자리
| 자리 | 시선 | 주로 보는 곳(묶음 절) |
|---|---|---|
| **A 국면** | 돈의 흐름·금리·달러·유가·심리·유동성·시장 체력. 오늘 시장이 무엇을 묻고 있나 | 1 Paper, 2 풍향계·현황판, 5 SEOKONOMY |
| **B 병목** | 섹터·테마·종목. 돈이 어디로 몰리고 어디가 병목인가. 종목 고르기 | 3 Picker(사요·TOP10), 4 종목 표(TOP100 펀더), 1 Paper 기업·실적·리포트, 6 13F |
| **C 위험** | 반대편 논리 전담. 꼭지·바닥 점수, 분산일, 시장 폭, 손절·집중·낙폭, 어제 판단 채점 | 3 Picker 꼭지·바닥, 2 시장 폭, 8 모델 상태, 9 지난 조건 |
| **의장(Fable)** | 아래 2-3의 조건일 때만 판정하고 그날 논설을 쓴다 | 묶음 + 세 사람의 2라운드 메모 |

선생님의 투자 관점(병목 투자: AI·전력·에너지 공급망의 희소 자산, 금리 상승기엔 영업이익률·부채·성장 가시성 중시)은 참고하되, 모델은 선생님 계좌가 아니라 규칙(`core/model/models.json`)을 따른다.

## 2. 순서
1. **자료 확인** `python3 core/model/engine.py` → `python3 core/bridge/bundle.py --check` → `python3 core/bridge/bundle.py`
2. **1라운드(따로 쓰기)** 세 분석가가 서로 보지 않고 `core/bridge/memos/<판>/r1-<A|B|C>.md`를 쓴다(틀은 3절).
3. **2라운드(공개 토론)** 각자 나머지 두 메모를 읽고 동의·반박·수정을 적어 `r2-<A|B|C>.md`를 쓴다. 두 모델의 최종 제안 포트와 주문마다 찬반을 다시 낸다.
4. **합의 판정(코드처럼 기계적으로)** 아래 중 하나라도 맞으면 의장을 부른다.
   - 국면 5단계(공격·확대·중립·축소·방어)가 두 칸 이상 벌어졌거나 셋이 모두 다르다
   - 어느 모델이든 목표 주식 노출이 20%p 넘게 갈린다
   - 포트 5% 이상 주문에 반대가 있고 반대한 사람의 확신도가 60 이상이다
   - 누군가 '불명료'를 표시했고 두 바늘(방향=풍향계 백분위, 위험=Picker 꼭지 점수)이 엇갈린다
   - 신규 10% 이상 진입, 또는 손절이 아닌 전량 매도에 반대가 있다
   - 모델을 새로 짜는 날(첫 판, 큰 재배치)
5. **집필** 합의한 날은 당번(화 A, 수 B, 목 C, 금 A, 토 B)이 쓰고 나머지 둘이 서명하거나 이의를 한 번 적는다. 의장을 부른 날은 의장이 판정문과 논설을 쓰고, 판정은 그대로 따른다.
6. **파일로 만들기** 판(4절), 주문(5절), 근거 카드(6절).
7. **검증** `python3 core/bridge/validate.py <판>` — 숫자가 묶음에 있는지, 규칙(종목 10개 상한 등), 링크, 분량. 틀리면 한 번 고치고, 그래도 안 되면 내지 않는다(0절).
8. **발행** 엔진을 한 번 더 돌려 주문을 받아들이고 → 커밋·푸시 → 실제 주소 확인 → 휴대폰 알림 한 줄.

## 3. 메모 틀 (r1·r2 공통, 마크다운 + 맨 끝에 JSON 한 덩어리)
- 판단 한 줄 / 국면 5단계 / 확신도 0~100 / '불명료' 여부
- 오늘 시장이 묻는 질문, 그 답의 근거(숫자 + 출처 링크)
- 바뀐 것 셋과 그 뜻
- 앱끼리 같은 말과 다른 말
- **모델 둘의 제안 포트**: 종목·비중·진입 방식(시장가/지정가)·손절·시그널 대응표(조건 → 행동)·근거(링크)
- 틀렸다고 볼 조건 셋(숫자, 언제까지)
- (r2만) 다른 두 메모에 대한 동의·반박, 주문마다 찬반
```json
{"role":"A","stance":"축소","confidence":62,"unclear":false,
 "m1":{"exposure":70,"holdings":[{"t":"TSM","w":12,"entry":"limit","limit":330,"stop_close":300,"why":"…"}]},
 "m2":{"exposure":45,"holdings":[…]},
 "falsifiers":[{"text":"…","metric":"SPY 종가","op":"<","value":690,"by":"2026-12-04"}],
 "votes":{"<주문 또는 종목>":"찬성|반대"}}
```

## 4. 판 파일 `core/bridge/editions/<판>.json` (화면이 읽는다)
```json
{"edition":"2026-11-26","asof":"2026-11-25","mode":"협의|의장 판정","published":"2026-11-26T21:30+09:00",
 "headline":"오늘의 판단 한 줄","stance":"축소","exposure":{"m1":60,"m2":35},
 "lede":"서두 2~3문장",
 "changes":[{"title":"","fact":"","meaning":"","impact":"","links":[{"label":"Paper 핫이슈 h2","url":"…"}]}],
 "voices":{"agree":[{"what":"","apps":["Paper","Picker"]}],"split":[{"what":"","sides":[{"app":"풍향계","says":""},{"app":"Picker","says":""}]}]},
 "model_today":{"m1":"한두 줄","m2":"한두 줄"},
 "falsifiers":[{"text":"","metric":"SPY 종가","op":"<","value":690,"by":"2026-12-04"}],
 "watch":[{"date":"2026-12-09","what":"FOMC 결과·AVGO 실적"}],
 "committee":{"votes":{"A":{"stance":"","confidence":0},"B":{},"C":{}},"notes":["A …","B …","C …"],
   "chair":{"called":true,"reason":"","ruling":""}},
 "scored":"어제 조건 채점 한 줄(첫 판은 빈칸)"}
```
분량: headline 60자 안, lede 250자 안, changes 셋(각 fact·meaning·impact 합 300자 안), falsifiers 셋. 본문 전체 1,200~2,000자. 휴대폰 세 번 넘김, A4 한 장.

## 5. 주문 파일 `core/bridge/orders/<판>.json` (엔진이 읽는다)
```json
{"edition":"2026-11-26","asof":"2026-11-25","orders":[
 {"id":"m1-1126-01","model":"m1","t":"TSM","side":"buy","type":"market","w":0.12,"reason":"…","links":[{"label":"","url":""}]},
 {"id":"m1-1126-02","model":"m1","t":"TSM","side":"buy","type":"limit","limit":318.5,"w":0.05,"valid_until":"2026-12-04","reason":"…"},
 {"id":"m1-1126-03","model":"m1","t":"TSM","side":"sell","shares":"all","cond":{"kind":"close_below","t":"TSM","level":289},"reason":"손절"},
 {"id":"m2-1126-04","model":"m2","t":"SPY","side":"sell","frac":0.5,"cond":{"kind":"picker_band","bands":["심각"]},"reason":"꼭지 심각이면 절반 축소"},
 {"id":"m2-1126-05","model":"m2","t":"QQQ","side":"buy","w":0.10,"cond":{"kind":"wind_pct_ge","value":80},"reason":"…"},
 {"model":"m1","cancel":"m1-1125-02"}]}
```
- `w`는 그 모델 총자산 대비 비중(0~1). 엔진이 주식 수로 바꾼다. 매도는 `shares`(숫자 또는 "all") 또는 `frac`.
- 조건 종류: `close_below`·`close_above`(t, level) · `sma_below`·`sma_above`(t, n) · `picker_band`(bands) · `wind_pct_ge`·`wind_pct_le`(value) · `wind_score_ge`·`wind_score_le`(value: 풍향계 점수 자체, 구간 경계 30·45·55·70) · `nav_dd_ge`(value: 그 모델 총자산이 고점 대비 value% 이상 빠짐). 조건은 종가로 판정하고 다음 장 시가에 집행한다. 한 번 발동하면 끝나므로 다시 쓰려면 다음 판에서 새로 건다.
- `not_before`(날짜): 그날 전에는 체결하지 않는다(예: FOMC 뒤에만). 지정가·시장가·조건 주문 모두에 쓸 수 있다.
- 매수할 현금이 모자라면 엔진이 현금성 ETF(SGOV·BIL·SHY)를 그날 시가로 팔아 메운다. 그래서 대기 몫을 SGOV에 넣어 두어도 된다.
- `wind_pct_ge`는 지금 값이 이미 넘었으면 다음 날 바로 발동한다. 걸기 전에 지금 값을 확인한다.
- 종목 상한: 모델마다 보유 + 대기 매수(조건 주문 포함) 종목이 10개를 넘으면 안 된다. ETF·SGOV도 한 종목.
- 레버리지·인버스 ETF 금지, 미국 상장 종목만.

## 6. 근거 카드 `core/model/cards.json`
모델·종목마다: `basket`(테마), `why`(3~5줄, 줄마다 links), `wrong_if`(반증), `stop`(손절 종가), `review`(다시 볼 날), `playbook`([{"if":"","then":""}] — 조건 주문과 같은 내용을 말로), `opened`(처음 산 판). 판 날 바뀐 카드만 고치고, 판 종목은 `closed`에 옮겨 판 이유를 남긴다.

## 7. 토큰
평일 약 60~80만(계정 A). 의장 판정일 +15~25만. 예약 시작 06:43, 자료가 오면 바로.
