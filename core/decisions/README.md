# 판단 기록 (PLAN 3-3·3-4절, 4판)

원칙: **검토는 함께, 결정은 각자, 과정은 모두 기록.** 합동 검토에서 함께 이야기하지만 가중치·규칙을 바꿀지는 각 앱이 마지막에 정한다. 누가(합동 검토 / 앱) 무엇을 근거로 어떻게 판단했고, 그 판단이 나중에 맞았는지를 누구나 다시 확인할 수 있게 남긴다.

## 1. 판단이 맞았는지 가릴 수 있게 하는 네 장치

| 장치 | 왜 필요한가 | 어떻게 |
|---|---|---|
| **① 미리 적은 예측** | 결과를 본 뒤에 이유를 지어내지 못하게 | 결정 줄에 `prediction`(무엇을 재서, 기준값이 얼마고, 얼마가 되면 성공·실패인지, 며칠 뒤)을 **바꾸기 전에** 적는다 |
| **② 고칠 수 없는 기록** | 나중에 줄을 고쳐 성적을 꾸미지 못하게 | 파일은 추가 전용. `core-decisions` 액션이 푸시마다 예전 줄이 한 글자라도 바뀌었으면 실패로 표시하고 이슈를 연다. 커밋 시각이 '그때 그렇게 판단했다'는 증거 |
| **③ 그림자(안 고른 길)** | 바꾼 덕인지 시장 덕인지 가르려고 | 가중치를 바꾸면 **옛 가중치도 같은 기간 계속 계산**한다(코드, 토큰 0). 합동 검토 권고를 받아들이지 않았으면 그 권고안도 계산이 싸면 그림자로 돌린다. 채점은 '새 것 − 그림자'로 한다 |
| **④ 판단자별 성적표** | 합동 검토와 각 앱 위원회 중 누구의 판단이 더 잘 맞나 | 채점 줄이 쌓이면 `scoreboard.json`이 판단자·앱·종류별 적중을 센다. 권고를 따른 결정과 거스른 결정을 따로 센다 |

## 2. 한 번의 흐름

1. **합동 검토**(매달 둘째 일요일, 지휘 본부 Fable): 모든 앱의 지난달 기록·채점·배움 노트를 한 표로 보고 이야기한다. 사람이 읽는 회의록 `reviews/<날짜>.md`, 기계가 읽는 `review` 줄 하나와 앱별 `advice`(권고) 줄을 남긴다. **권고는 지시가 아니다.**
2. **각 앱 결정**(그 앱이 바꾸는 주에만 — PLAN 3-3): 자기 위원회가 권고를 읽고 정한다. 바꾸든 안 바꾸든 `decision` 줄을 남긴다. **'유지'도 판단이다.** 받은 권고마다 `answers`에 받아들임·고쳐 받아들임·거절과 이유를 적는다.
3. **채점**(결정 줄의 `review_on` 날짜): 채점기(코드) 또는 그 앱의 다음 점검이 `grade` 줄을 덧붙인다. 결과는 배움 노트(`../lessons.md`)에도 한 줄.
4. **다음 합동 검토**는 지난 채점과 성적표부터 본다.

## 3. 줄 모양 (`<YYYY-MM>.jsonl`, 한 줄에 JSON 하나)

공통 칸: `id`(고유) · `kind` · `date`(KST 날짜) · `app` · `by`(판단한 모델·사람) · `known_at`(UTC, 분 단위).
앱 이름: `hq`(지휘 본부·합동 검토) `paper` `seokonomy` `seoks`(현황판) `picker` `top100` `etf` `stock` `guru13f` `editorial`(논설) `model_book`(모델 포트) `my_book`(선생님 포트, 원할 때만).

**review** — 합동 검토 한 번
```json
{"id":"R-2026-12-13","kind":"review","date":"2026-12-13","app":"hq","by":"fable-5.2 + opus-5.5×3","known_at":"2026-12-13T07:20Z","minutes":"core/decisions/reviews/2026-12-13.md","inputs":["2026-11.jsonl","scores/…","lessons.md"],"summary":"한 줄 요약"}
```

**advice** — 합동 검토가 한 앱에 주는 권고(구속력 없음)
```json
{"id":"R-2026-12-13-seoks-1","kind":"advice","date":"2026-12-13","app":"seoks","review":"R-2026-12-13","by":"fable-5.2","known_at":"…","target":"axis.liq","proposal":"유동성 축 가중치 0.20→0.10","reason":"IC −0.15(2023~), 확인용 26주에서도 −0.09","dissent":"반대 의견 한 줄(없으면 \"\")","answer_by":"2027-01-04"}
```

**decision** — 앱이 마지막에 정한 것(바꾸지 않은 것 포함)
```json
{"id":"D-seoks-2027-01-04-1","kind":"decision","date":"2027-01-04","app":"seoks","by":"seoks 위원회(opus-5.5×4) / 선생님","known_at":"…",
 "type":"weight","target":"axis.liq","from":0.20,"to":0.10,
 "options":[{"opt":"0.10으로","expect":"60일 순위상관 +0.03"},{"opt":"0으로","expect":"+0.05, 하지만 2020년 같은 국면에서 손해"},{"opt":"유지","expect":"변화 없음"}],
 "chosen":"0.10으로","reason":"근거 숫자와 함께 2~3문장","evidence":["seoks/data/factors/…","확인용 26주 IC −0.09"],
 "answers":[{"advice":"R-2026-12-13-seoks-1","verdict":"고쳐 받아들임","why":"0이 아니라 절반만"}],
 "prediction":{"metric":"풍향계 60일 순위상관(실시간)","baseline":0.355,"expect":"+0.02 이상","success_if":">= 0.375","fail_if":"< 0.345","horizon_days":91},
 "shadow":{"kept":true,"what":"옛 가중치 0.20 점수를 data/shadow/에 매일 계속 계산"},
 "confidence":0.6,"review_on":"2027-04-05"}
```
`type`: `weight` · `factor_add` · `factor_drop` · `model_swap` · `rule_change` · `keep`(유지) · `editorial`(논설 판단) · `model_book` · `my_book`.
`confidence`는 0~1. 높게 적고 틀리면 성적표에 더 크게 남는다(브라이어 점수).

**grade** — 채점(결정·권고·논설 판단에 덧붙임)
```json
{"id":"G-D-seoks-2027-01-04-1","kind":"grade","date":"2027-04-05","app":"seoks","by":"code:core/tools/decisions.py | seoks 점검","known_at":"…","ref":"D-seoks-2027-01-04-1",
 "actual":0.381,"shadow_actual":0.362,"verdict":"맞음","note":"새 가중치가 그림자보다 +0.019, 성공 기준 넘음","advice_verdict":{"R-2026-12-13-seoks-1":"권고(0)의 그림자 0.370 — 앱 판단이 더 나았음"}}
```
`verdict`: `맞음` · `틀림` · `판단불가`(표본 부족·자료 끊김 — 이유를 `note`에).

## 4. 지키는 것
- 줄은 고치지 않는다. 틀렸으면 `{"kind":"correction","ref":…,"fix":…}` 줄을 새로 덧붙인다.
- 숫자는 근거 파일에서 코드로 읽은 값을 쓴다. 기억이나 짐작으로 적지 않는다.
- 유료 원문·ETF 보유·보유 종목·계좌 숫자는 공개 기록에 쓰지 않는다. 그런 근거가 필요한 판단은 비공개 `seoks-ledger/decisions/`에 같은 모양으로 쓰고, 여기에는 `{"kind":"pointer","ref":"<비공개 id>","app":…,"date":…}` 한 줄만 남긴다.
- 기록 전 검사: `python3 core/tools/decisions.py check`. 쓸 때는 `python3 core/tools/decisions.py add '<JSON>'`(모양 검사 후 그달 파일 끝에 붙임, `known_at` 자동).
- 매일 `due.json`(채점할 날이 된 결정, 답이 늦은 권고)과 `scoreboard.json`(판단자별 성적)을 액션이 다시 만든다.
