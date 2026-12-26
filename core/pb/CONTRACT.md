# 세 앱 → 통합 PB 공통 형식 `pb.signal/1`

텔레그램 질문 하나에 세 앱이 동시에 돌고, 통합 PB가 결과를 모아 "사세요 / 파세요 / 언제까지 기다리세요"로 답한다. 이 문서는 그때 세 앱이 지킬 약속이다. 앱 안의 로직과 화면은 각자 자유다.

## 부르는 법

화면 없이 명령 한 줄로 부를 수 있어야 한다.

```
python3 <앱의 진입 파일> signal --ticker NVDA                # 기술적·펀더멘털
python3 <앱의 진입 파일> signal                             # 매크로 (--ticker를 받아도 무시)
python3 <앱의 진입 파일> signal --ticker NVDA --asof 2025-04-08   # 과거 재생
```

- 표준 출력에는 JSON 하나만 쓴다. 로그는 표준 오류로 보낸다.
- 목표 20초, 상한 60초. 오래 걸리는 계산과 모델 호출은 미리 해 두고 저장한 결과를 읽는다.
- `--asof`를 주면 그 날짜 장 마감까지 실제로 알 수 있었던 자료만 쓴다(재무 자료는 회계 기간이 아니라 공시일 기준). 통합 규칙을 과거로 시험하는 데 필요하다. 아직 못 하면 `status: "unsupported"`로 답한다.
- 답할 수 없는 종목도 비정상 종료하지 말고 `status: "unsupported"`와 `reason`으로 답한다.
- 자기 영역만 본다. 기술적 앱은 실적을, 펀더멘털 앱은 차트와 시황을 판정에 섞지 않는다. 섞으면 같은 근거를 두 번 세게 된다.

## 한 앱만 물을 때

석스님은 "엔비디아 차트만 봐줘", "애플 펀더멘털 어때?"처럼 한 앱만 물을 수도 있다. 그때는 종합 단계를 거치지 않고 그 앱의 답을 고치거나 줄이지 않고 그대로 전한다. 공통 칸 말고도 그 앱만의 설명을 담을 자리가 있다.

- `detail.sections`: `[{title, lines: [문장, ...]}]`. 적은 순서대로 텔레그램 답에 그대로 붙는다. 예: 과거 PER·PBR과 비교, 어닝콜에서 달라진 말, 국면을 가른 점수표
- `detail.url`: 그 종목의 앱 화면 주소. 있으면 "자세히 보기"로 붙는다

글 전체가 3,900자를 넘으면 뒤에서부터 빠지므로 중요한 것을 앞에 둔다.

## 칸

| 칸 | 뜻 |
|---|---|
| `schema` | `"pb.signal/1"` |
| `engine` | `macro` / `technical` / `fundamental` |
| `engine_version` | 로직이 바뀔 때마다 올린다. 나중에 채점할 때 판을 가른다 |
| `status` | `ok` / `partial`(일부 자료 빠짐) / `unsupported` / `error`. `ok`가 아니면 `reason` 필수 |
| `critical_missing` | 선택. `partial`인데 빠진 자료가 이 판정을 바꿀 수 없으면 `false`. 적지 않으면 종합 단계는 사라, 팔라, 가져가라는 답을 미룬다 |
| `subject` | `{type: market/stock/etf, ticker, name}` |
| `computed_at` | 계산한 시각. 시간대 포함 ISO |
| `data_as_of` | 판정을 좌우하는 자료의 마지막 시각. 계산 시각이 아니다 |
| `valid_until` | 이 시각이 지나면 다시 계산해야 하는 때 |
| `verdict.entry` | **아직 없는 사람에게**: `buy` / `wait` / `avoid` |
| `verdict.holder` | **이미 가진 사람에게**: `hold` / `trim` / `sell` |
| `verdict.label` | 앱 고유의 판정 이름. 예: 데드캣 반등, 돌파 직전, 저평가 성장 |
| `verdict.line` | 처음 보는 사람도 알 한 문장 |
| `confidence` | `{p, kind, basis, n, base_rate}` 아래 설명 |
| `horizon_days` | 이 판정이 말하는 기간 `[최소, 최대]`. 의견이 갈릴 때 기간이 다른 것인지 가른다 |
| `triggers[]` | 판정이 바뀌는 숫자 조건. 아래 설명 |
| `next_checks[]` | `{date, what}`. 실적 발표, 물가 발표처럼 날짜가 정해진 확인 시점 |
| `evidence[]` | `{text, value, unit, source, as_of}` 중요한 순서로 3~5개 |
| `counter[]` | 같은 모양. 이 판정이 틀릴 수 있는 가장 강한 근거 1~3개. 비울 수 없다 |
| `inputs[]` | `{name, as_of, stale}`. 제때 들어왔어야 할 자료가 밀렸으면 `stale: true` |
| `detail` | 앱 고유의 깊이. 자유 형식이고 줄이지 않는다. `sections`와 `url`만 아래 뜻을 갖는다 |

### 매크로의 entry / holder
시장 전체에 새 돈을 넣어도 되는지로 답한다. `buy`는 위험을 져도 되는 장, `wait`는 확인이 더 필요한 장(데드캣 반등 의심 포함), `avoid`는 추세 하락이다. `holder`는 이미 들고 있는 주식 전체에 대한 답이다. 국면 이름은 `label`에 쓴다.

### 확신
- `p`는 "이 판정대로 했을 때 `horizon_days` 안에 맞을 확률"이다. 점수를 100으로 나눈 값이 아니다.
- `base_rate`는 `p`와 똑같은 일을 아무 날에나 쟀을 때의 비율이다. `p`가 "석 달 안에 더 싸질 확률"이면 `base_rate`도 아무 날에나 석 달 안에 더 싸질 확률이다. `estimate`여도 알면 적는다. 종합 단계는 둘의 차이를 본다.
- `kind: "backtest"`는 학습에 쓰지 않은 기간에서 잰 적중률일 때만 쓴다. 표본 수 `n`과, 같은 기간 아무 때나 했을 때의 비율 `base_rate`를 함께 적는다. 주식은 원래 오르는 날이 많아서 이것이 없으면 70%가 좋은지 알 수 없다.
- 그 밖에는 모두 `kind: "estimate"`이고, `basis`에 어떻게 정한 숫자인지 쓴다. 통합 PB는 estimate를 낮춰 받는다. 낮은 숫자를 솔직하게 내는 편이 낫다.

### 바뀌는 조건 `triggers[]`
"언제까지 기다리세요"가 여기서 나온다. `wait`면 `triggers`나 `next_checks`가 반드시 하나 이상 있어야 한다.

`{id, effect, metric, op, value, basis, days, expires, text}`
- `effect`: 닿으면 판정이 무엇으로 바뀌나. `entry_buy` / `entry_avoid` / `holder_trim` / `holder_sell` / `recheck`
- `metric`: `price:NVDA`, `index:^GSPC`, `series:fred:DGS10`, `fund:NVDA:op_margin`처럼 자료 풀에서 찾을 수 있는 이름
- `op`는 `>` `>=` `<` `<=`, `value`는 숫자. "추세가 좋아지면" 같은 글 조건은 쓰지 않는다
- `basis`: `close`(종가) / `intraday` / `release`(발표). `days`는 연속 며칠인지, 기본 1
- `expires`: 이 날이 지나면 조건을 버리고 다시 본다
- `text`: 석스님이 읽을 문장

## 점수와 순위 (2026-12-22 석스님: "모든 건 점수화해서 순위를 매길 수 있어야 하고 그 순위대로 보여줘")

### 종목 하나: `signal`에 `scores`를 더한다
```
"scores": {
  "buy":  {"value": 83.5, "rank": 4, "of": 563, "parts": [{"name": "흐름", "points": 40, "max": 50, "text": "200일선 위, 6개월 상승률 상위 12%"}, ...]},
  "sell": {"value": 12.0, "rank": 410, "of": 563, "parts": [...]}
}
```
- `buy`는 지금 살 만한 정도, `sell`은 지금 팔 까닭의 정도다. 둘 다 0~100이고 높을수록 강하다.
- 점수와 판정은 어긋날 수 없다. `buy`: 사세요 70~100, 기다리세요 40~70 미만, 사지 마세요 0~40 미만. `sell`: 파세요 70~100, 일부 줄이세요 40~70 미만, 가져가세요 0~40 미만. 판정 안에서의 차이만 점수가 가른다.
- `parts`의 `points`를 더하면 `value`다. 깎는 항목은 음수로 적는다. `text`는 석스님이 읽을 까닭이다.
- 점수는 확률이 아니다. 확률은 지금처럼 `confidence`에 적는다.

### 종목 전체: `python3 <앱> list [--asof 날짜]` → `pb.list/1`
미리 만든 파일을 읽어 10초 안에 답한다.
```
{"schema": "pb.list/1", "engine": "technical", "engine_version": "...", "score_version": "...",
 "computed_at": "...", "data_as_of": "...", "valid_until": "...",
 "proof": {"passed": false, "text": "점수 상위 10%가 같은 날 전체보다 60일 뒤 나았던 비율과 구간, 표본"},
 "rows": [{"ticker": "NVDA", "name": "엔비디아", "status": "ok", "entry": "buy", "holder": "hold", "label": "...", "line": "...", "price": 141.2, "scores": {...}},
          {"ticker": "OXY", "status": "error", "reason": "매출 자료를 고치는 중"}]}
```
- `proof`: 점수가 높은 쪽이 규칙을 만들 때 쓰지 않은 자료에서 정말 나았는지. 아직 재지 않았으면 `passed: false`로 적는다. 통합 PB는 이 값을 순위에 쓰지 않는다. 기술적 분석의 점수도 순위에 넣지 않는다(12/25).
- 점수 만드는 법이 바뀌면 `score_version`을 올린다. 통합 쪽은 `value`와 `parts`만 읽으므로 고칠 것이 없다.

## 검사

`python3 contract.py check 결과.json`이 `통과`여야 한다. 예시는 `examples/`에 있다. 예시의 숫자는 모양을 보이려고 지어낸 것이다.

## 바꾸고 싶을 때

칸을 더하는 것은 `detail` 안에서 자유롭게 한다. 공통 칸의 뜻을 바꿔야 하면 통합 PB 스레드에 알려 `pb.signal/2`로 올린다.
