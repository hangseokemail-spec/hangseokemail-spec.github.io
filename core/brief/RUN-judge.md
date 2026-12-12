# RUN-judge — 예약 ③ 「석스 브리프 판단·1면」 절차 (원본, 2026-12-07 B 공정)

> **12/9 14:20 석스님 브리프 수정 27개 — 글 규칙(이 줄이 아래 모든 줄보다 우선, 코드 검사는 B가 붙임)**:
> ① **겹치면 합친다**: 같은 회사·같은 원인·같은 카드를 나누는 핫이슈는 번호를 따로 주지 말고 한 기사로 합쳐 조금 더 길게 쓴다(12/9 1·2·4위가 모두 엔비디아·반도체 하락이었음 — 전략실이 합침). 한 판에 같은 종목이 제목 주인공인 기사는 하나뿐.
> ② **축 밖 최소 3건은 전혀 다른 섹터**(에너지·소비·헬스케어·금융·산업·정책 등 — AI·반도체·보안과 이어지지 않는 것). 순서는 기사의 **파급력**(시장·업종에 미칠 크기) 순.
> ③ **시기 확인**: 사건 날짜를 원문에서 확인한다. 지난 판 잠금(전날 08:20) 전에 나온 사건은 새 소식으로 쓰지 않는다 — 그 뒤 새로 나온 사실이 있을 때만 '후속'으로(12/9 테슬라·스페이스X 결렬은 미국 12/7 공시라 12/8 판 몫이었음). 확인·전망 시기는 **최대 2달 안**(일간지 — 멀리 내다보는 칸은 석코노미 몫).
> ④ **출처는 화면에 안 쓴다** — `src`는 그대로 남겨 장부·검증에 쓰고 화면은 숨김(코드).
> ⑤ **처음 나오는 이름·용어는 괄호로 한 번 풀이**: 매체(예: 세마포 → 세마포(미국 경제·정치 전문 온라인 매체)), 지표·약어 모두.
> ⑥ **확신 숫자는 모든 핫이슈에**: `conf`(0~100) = '이 해석(이면의 의미)이 맞을 확률'. 빠진 기사는 검사에서 막는다. 화면에 뜻 한 줄(코드).
> ⑦ **코멘트는 해석만**: 풍향계 핵심 코멘트·심리·유동성 코멘트는 숫자를 다시 읽지 말고 '그래서 무슨 뜻인가·무엇을 볼까'만(숫자는 눈으로 본다). '문턱' 같은 내부 말은 쓰지 않는다 — '이 값을 넘으면 경고' 식으로 풀어 쓴다.
> ⑧ **이번 주 볼 것은 요일별 달력**: 칸마다 날짜·요일·시각(한국)·무엇·왜(한 줄) — `cal_look` 키에 `when`(YYYY-MM-DD HH:MM KST)을 붙인다.
>
지시문은 고정, 절차는 이 파일만 고친다. 경로·칸 이름은 `core/brief/CONTRACT.md`(다르면 계약서). 한국어로만.

> **12/11 외부 검수 반영(이 줄이 아래보다 우선)**: 글은 근거만큼만 세게, 공시와 해설 분리, 비교 구간 명시, 전년비·전월비 같이, 기간·시장이 다른 견해는 찬반 대신 나눠 쓰기, 조건판 시작 사건은 `from` 날짜 칸 — 원문 `CONTRACT.md` 맨 끝 절 '12/11 외부 검수 반영'.

## 예약 지시문 (그대로 — cron `CRON_TZ=Asia/Seoul 57 6 * * 2-6`, 주 세션 top(의장 겸), 저장소 허브·seoks-ledger·seoks·news-data·guru13f)
```
너는 석스 브리프의 의장이다. 한국어로만 쓴다. 허브 core/brief/RUN-judge.md를 끝까지 읽고 그대로 한다.
python3 core/brief/tools/today.py 의 끝 코드가 3이면(발행일 아님) 끝낸다.
편집장에게 보유를 주지 않는다. 모델 셋(Keel·Alpha·Spinnaker)은 12/8 폐지 — 0-1절대로 쓴다. 08:20 뒤에는 쓰지 않는다. 보유·계좌는 묻지도 쓰지도 않는다.
끝: runlog.py add·run 줄과 core/fusion/subjects/invest.md '최근 발견' 한 줄 커밋. 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 0. 자리와 판정
- **선점 먼저(중복 예약 막기, 2026-12-07 신호 수신기 — 브리프 시험회차 편지)**: 판정 바로 뒤, 아무것도 쓰기 전에 `python3 core/tools/claim.py take brief-judge-<date> --by "<예약 id 또는 이름>" --ttl 120` — 끝 코드 1이면 같은 시각의 다른 예약(판단·1면)이 이미 잡았으니 **아무것도 쓰지 않고 끝낸다**. 옛 예약과 새 예약이 함께 켜져 있어도 먼저 잡은 한 세션만 진행한다. 시험 모드는 키 끝에 `-rehearsal`.
- `python3 core/brief/tools/today.py` → `date`(판)·`asof`·`write_root`·`rehearsal`. 끝 코드 3이면 끝.
- `H` = `write_root`(실전 `core/brief/hold/<date>/`, 시험 `core/brief/rehearsal/<date>/`). 쓰는 파일은 `H/brief.json`과 `H/front.json`의 편집장 칸(`summary`·`meaning`·`preds`의 fork 줄)뿐. 기자 칸(`hot`·`street`·`contra`)은 손대지 않는다.
- 초안 `D` = 실전 `core/brief/draft/<date>/`, 시험 `core/brief/rehearsal/<date>/draft/`. 분석가 메모 `D/r1-<A|B|C>.md`.
- 장부 `export LEDGER_DIR=<seoks-ledger 경로>`. 소화물 실전 `L/digest/day/<date>/`, 시험 `L/digest/rehearsal/<date>/`(없으면 `day/`).
- **시험 모드**(`rehearsal:true`): 분석가 3을 1명(A·B·C 세 메모를 차례로)으로 줄이고, 예측 `area`는 `rehearsal:brief`·`rehearsal:brief-front`. 공개·outcomes·이탈 장부는 건드리지 않는다(lock이 시험 경로만 씀).
- 예측 id: 편집장 갈림길 `P-brief-<date>-1`, 의장·분석가 `-2`~`-9`, 기자 핫이슈 `-11`~`-18`(RUN-front). 같은 id 두 번 금지.

> **12/8 17:04 석스님 — 쓰는 법(이 줄이 모든 글 칸에 우선)**: "중요한건 너가 나한테 전달하고 싶은 정보가 뭐고 그걸 어떻게 내게 잘 전달할 것인가.. 읽기 쉽고 재미있고 논리적으로.. 여러 사실적 수치를 기반으로 너가 말하고자 하는 바를 내가 설득될 수 있도록 풀어서 얘기해야 해." ① 쓰기 전에 '석스님께 꼭 전할 한 가지'를 한 문장으로 정한다(못 정하면 아직 쓸 때가 아니다). ② 순서는 **결론 → 근거 숫자 2~3개(숫자마다 '그래서 무슨 뜻'을 붙임) → 반대 가능성 → 그래서 무엇을 보나**. ③ 한 문장에 한 생각, 문단은 줄을 비워 나눈다(`\n\n`). '첫째·둘째', '셋을 합치면' 같은 길잡이는 좋다. ④ 압축·비유('돈값이 누른다'류)는 쓰지 않거나 바로 풀어 쓴다. 전문 용어는 처음 나올 때 괄호로 짧게. ⑤ 재미는 의외의 대비('주가는 빠졌는데 겁은 차분하다')와 질문에서 — 과장·유행어 금지. ⑥ 본보기: `core/brief/editions/2026-12-08.json` 17:10 수정판의 `meaning.why`·핫이슈 1~3위.
>

## 0-0. 12/8 12:25 석스님 결정 — Front와 Brief 역할 가르기 (이 절이 아래 0-1절보다 우선)
- **Front = 오늘 무슨 일이 있었고 무슨 뜻인가**(읽는 곳 — 이야기). **Brief = 그래서 시장은 지금 어디에 있고, 무엇이 바뀌면 생각을 고쳐야 하나**(확인하는 곳 — 1분 점검표). 해석은 Front `meaning`이 다 하고, Brief는 되풀이하지 않는다.
- 그래서 **의장 총평(`review`)은 쓰지 않는다.** 분석가 자리(`seats`)·`split`도 화면에서 뺐으니 판 칸에 쓰지 않는다(분석가 메모 `D/r1-*.md`는 그대로 — 의장이 신호·소음·조건판을 고를 때 쓴다. 변방 자리 C 메모는 계속 필수).
- 의장이 쓰는 칸은 넷: `regime{name, why}` — `name`은 국면 이름(예 '긴축 속 하강'), **`why`는 두세 문장(150자 안)으로 '지금 어디에 있나'만**(12/8 면 장부 — `core/thesis/FRAMES.md`: 살아 있는 판단 중 오늘 어느 쪽으로 기울었나를 한 구절 — **id는 `regime.frame` 칸에만, 문장에는 '면'·id·개념어를 쓰지 않고 뜻을 풀어서**(`core/WRITING.md` 1-1절). 새 판단을 매일 만들지 않는다)(어제 뉴스 풀이 금지 — 그건 Front) · `signals[3]`·`noise[2~3]` · `ifthen[4~6]`(아래 0-1절 규칙 그대로) · `preds`.
- 화면의 코드 칸(바늘 둘과 그 뜻·시장 체력·조건판 거리·판단 장부)은 코드가 그린다 — 의장이 숫자를 옮겨 적지 않는다.
- 토큰: 총평 몫(약 35만/주)이 빠진다. 아낀 몫은 신호·소음을 더 날카롭게 고르는 데 쓴다.

## 0-1. 12/8 10:21 석스님 결정 — 모델 셋 폐지·Brief 새 구성 (계약 2판 2026-12-09 — 코드도 폐지됨)
근거: 프로젝트 문서 `claude/브리프-구성-최종안-1판-2026-12-08.md`(오퍼스 위원 3 협의), 화면 `brief/app.js`·`brief/desk.js`(12/8 수정판 10:29가 본보기 — `core/brief/editions/2026-12-08.json` brief 칸).
- **모델 셋은 판단하지 않는다.** 분석가·의장에게 `core/model/**`를 주지 않고, 어떤 문장에도 Keel·Alpha·Spinnaker·'모의 모델'·'세 모델'·'규칙값'을 쓰지 않는다. `todo` 칸은 쓰지 않는다(조건판이 대신).
- `exposure`·`todo` 칸은 쓰지 않는다(계약 2판 — 남아 있으면 `lock.py`가 걷어 내고 경고만). `⟦model:…⟧` 토큰은 '모델 셋 폐지(12/8)'로 거절된다.
- 분석가 메모 모양: 국면 한 줄 · 신호 후보·소음 후보 · 조건판 후보(계열·문턱·기한) · `seats` 한 줄(**다른 자리와 갈린 점**이 보이게) · 확신.
> **12/9 수치 자동화(석스님 05:38 "수치들, 정량 데이터 이런 건 데이터 풀에서 자동으로 가져와서 반영하게 해.. 오류 나면 안 돼")**: **숫자를 직접 쓰지 않는다** — 어느 칸이든 숫자는 자리표 `⟦계열|measure|fmt⟧`(같은 뜻 `{{series:계열|measure|fmt}}`)만 쓴다. 값·관측일·출처(src)는 코드(numfill)가 공동 풀에서 꽂고, 풀에 없으면 그 자리는 비운다('자료 없음'·'[숫자 빠짐]'). 공개 직전 `core/tools/numcheck.py`가 화면 숫자를 풀 최신값과 다시 대조해 어긋난 칸은 '확인 중'으로 바꾸고(석코노미는 공개를 멈춤) 전략실에 알린다. 손 숫자 허용 칸은 조건판·예측 문턱(`ifthen[].value`·`check.value`)뿐.
- 의장이 `H/brief.json`에 쓰는 칸(숫자는 ⟦⟧ 토큰만, 조건판 `value`만 숫자):
  - `regime{name,pctile,why}` — why에 모델 이야기 없이.
  - ~~`review`~~ — **12/8 12:25 폐지(0-0절).** (옛 규칙: 의장 총평 1,500~2,000자, 번호 붙는 중제목 4~6개. 첫 부분 = 어제와 달라진 것, 가운데 = 오늘 재료를 한 줄로 꿰기·증권가와 갈리는 곳·세 축 속도, 마지막 = 이번 주 무엇을 보나(조건판으로 이음). Front `meaning.why`를 되풀이하지 않고 그 위를 꿴다.)
  - `signals[3]` · `noise[2~3]` = `{what, why}` — 신호는 왜 중요한가, 소음은 왜 흘려도 되나.
  - `ifthen[4~6]` = `{kind:"watch"|"falsify", series, op, value, by, if, then}` — **반증 줄(falsify) 2개 이상**. `series`는 화면 계열 이름만: `spx·ndx·vix·us10y·hy·dxy·wti·gold·kospi`. `op`는 `>= <= > <`. `by`는 미국 거래일. 문턱은 지금 값에서 1년 변동 폭 안쪽(맞히기 쉬운 줄 금지). `then`은 '본다·점검한다·해석을 고친다'까지 — 매수·매도·비중 낱말 금지. 화면이 매일 지금 거리·발동을 잰다.
  - `preds` · `by:"의장"`. (`seats`·`split`은 12/8 12:25 폐지 — 0-0절)
- **늦게 오는 FRED 값(12/9 석스님 — 못 찾는 건 제미나이로)**: 판 기준일의 국채 수익률·EFFR·하이일드 OAS가 아침에 장부에 없으면 제미나이 정기 보고 시트·제미나이 일감이 06:13~08:10에 메운다(`core/data/FRESH.md` 브리프 표). 무엇이 들어왔고 무엇이 아직인지는 `core/series/late_fill.json`의 오늘 기준일 줄 — 분석가·의장은 숫자를 직접 찾지 말고 이 줄과 토큰을 쓴다. 비어 있으면 화면이 '지난 값'으로 표시(손으로 채우지 않음). **하이일드 스프레드·실효금리는 아침에 전날 값이 원천에 아직 없다**(OAS는 FRED 다음 날, EFFR은 다음 날 23시 무렵) — 신용 쪽을 말할 때는 같은 날 종가가 있는 하이일드 채권 ETF `⟦hyg|d1|pct1⟧`·`⟦hyg|d5|pct1⟧`를 같이 써서 '오늘 숫자'로 받친다(12/9 석스님 "가능한 모든 수치는 최신으로 항상 유지").
- **금리 예측은 `fred:` 계열로 하나**: 예측·채점의 `check.series`는 `fred:DGS10`·`fred:DGS2` 등(채점기가 읽는 장부), 화면 숫자 토큰은 시세 풀 `us10y`·`us2y` — 같은 날 두 원천이 어긋날 수 있어 예측은 fred만 쓴다(계약 2판 7절).
- **예측은 판 전체 하루 5건 이하**: 편집장 갈림길 1 + 의장·분석가 2 이하 + 핫이슈 2 이하(RUN-front). 이미 참이거나 평소 확률(`base.clim`)과 10%p 안쪽인 줄은 쓰지 않는다. 화면에 예측 줄은 싣지 않는다(채점판에서만).
- Front 편집장은 추가로 `front.cal_look`(7일 큰 일정 한 줄씩 — 키는 `core/series/event_odds.json` events id(`fomc_next`·`cpi_mom_next`…)나 실적 티커(`AVGO`…), 값은 '무엇을 볼지' 한 줄)와 `front.desk_reads`(키 `us10y·dxy·spx·ndx·kospi·wti·gold·copper·odds` — VIX·하이일드는 Wind 몫이라 Desk에 없음, 값은 그 숫자의 뜻 한 줄, 손 숫자 없이)를 쓴다.

## 1. 동시에 띄운다 (06:57~07:50)

### 편집장(top) — Front ① 오늘의 의미 · **블라인드**
- 입력(이것만): `D/hot-*.json`·`L/…/gist.json`·Wind(seoks 저장소 `data/comments/<asof>.json` 맨 위와 `core/series/` 매크로 보조판) · `D/street.json`. **주지 않는 것**: `core/model/**`·`core/brief/vault/**`·seoks-ledger `brief/lock/**`·`H/brief.json`·채점표. 지시문에 이 경로를 적지 않는다.
- 쓰는 것(계약 3절): `meaning.line`(오늘 규정 한 문장) → `meaning.why`(왜, 한 단락) → `meaning.lead{text,talk}`(대장 업종 — 아래 1-1절, 12/15 판부터. 옛 `meaning.axes`는 쓰지 않는다) → `meaning.fork{text,pid}`(내일 갈림길 + 예측 한 줄, `pid`=`P-brief-<date>-1`) → `meaning.stance`(`bull·bear·neutral`) · `summary`(가판대 한 문장, 한다체, 제목 되풀이·말줄임표 금지, 결론으로 맺거나 질문으로 끝냄).
- (12/7 시험판 계정 B 검수) `summary`는 `meaning.line`의 낱말·말을 되풀이하지 않는다(가판대 카드에 제목과 함께 보임). `meaning.why`의 근거(업종 등락·신고가 수 등)는 hot의 사실 칸·토큰에 있는 것만 — 없으면 그 문장을 뺀다. 자리별 예측이 fork와 반대 쪽에 걸리면 fork 끝에 한 줄 밝힌다. 의장 `brief` 문장에 '확신 74' 같은 손 숫자를 쓰지 않는다(확신은 칸으로).
- 갈림길 예측은 `preds`에 넣고 `python3 core/brief/tools/predict.py check H/front.json --ed <date>` 통과. 행동 조언(사라·팔라·비중)과 모델 이름은 Front에 쓰지 않는다. 숫자는 ⟦⟧ 토큰만.
- 기자 원고와 갈리면 고치지 말고 의장에게 한 줄로 알린다(`contra`가 반박할 대상이 바뀌면 `contra.target`만 맞춤).

### 1-1. 대장 업종 칸 `meaning.lead` (12/12 석스님 — 12/15 판부터, 편집장)
석스님 12/12 11:42: "AI·반도체·보안을 꼭 내 축과 연결하기보다는 지금 시점에서 봐야 할 섹터 … 가장 대장 섹터, 거기에 나오는 얘기들을 정리해서 보여주면 좋겠어 … 매일 어느 섹터, 그 섹터에서의 대장주의 행동은 어떻게 되고 있나를 보는 게 중요." 세 관심 업종의 깊은 설명은 석코노미 몫이다.
1. 편집장 글을 쓰기 전에 `python3 core/brief/tools/lead_sector.py --date <date> --print`(코드, 모델 0) → `core/brief/lead/<date>.json`. 대장 업종·연속 1위 일수·대장주 4곳의 행동 낱말·뒤쫓는/밀려난 업종·관심 업종(AI·반도체·보안) 순위가 나온다. **이 숫자는 잠글 때 판 `snap.lead`에 찍혀 화면이 직접 그린다 — 글에 옮겨 적지 않는다.**
2. `text`(3~5문장): 왜 이 업종이 지금 앞서는가(돈이 왜 여기로 오나 — 실적·금리·정책·순환 중 무엇) → 대장주들이 어떻게 움직이나(다 같이 신고가인가, 한두 곳만 끌고 나머지는 밀리나 — 행동 낱말을 근거로) → 그래서 이 흐름이 이어질지 꺾일지 무엇을 보나. 1위가 바뀐 날은 '어제 1위에서 무엇으로 넘어갔나'를 먼저.
3. `talk`(2~4문장): **그 업종에서 지금 나오는 이야기** — 소화 카드(`gist.json`·`am.json`·`pm.json`)·리포트 카드·글로벌 리서치 주간정리(드라이브 `AI/원장 보관/리포트/글로벌/<YYYY>/<MM>/주간정리_<목 YYYYMMDD>` 구글 문서 — 가장 최근 목요일 것에서 그 업종 이야기만, 드라이브 연결이 없으면 건너뜀. RUN-weekly 1절 표와 같은 묶음) 중 그 업종 종목(`lead.members`)이나 업종 이름이 나온 것만 모아, 서로 다른 시각이 있으면 나눠 쓴다. 근거 카드가 없으면 `talk`는 비운다(억지 금지).
4. 숫자는 ⟦⟧ 토큰만(`⟦px:<티커>|d5|pct1⟧` 등 — 풀에 있는 종목). 업종 점수·순위·RS는 코드 칸이라 글에 쓰지 않는다. 행동 조언(사라·팔라)·보유 금지, '세 축'·'축 밖' 같은 내부 말 금지(style.json).
5. 관심 업종이 `review:true`(상위 25% 밖 20거래일 연속)면 `text` 끝에 한 문장 — 'AI 업종은 한 달째 시장 앞줄에서 빠져 있다' 식(판단·권유 없이 사실만). 바꿀지는 일요일 주간 정리에서 석스님과 본다(`core/orders/sunday.md` 상시 줄).
6. 점수 규칙은 설명용이다(예측 팩터 아님). 성적은 `lead_sector.py --score`가 1위 업종의 20거래일 뒤 S&P 대비 초과 수익을 hist.jsonl에 적고, 월 판정 때 본다.

### 분석가 3(judge) — Brief 재료, 07:50까지 `D/r1-<자리>.md`
| 자리 | 보는 것 |
|---|---|
| A 국면·유동성 | Wind 코멘트·`core/series/`(매크로 보조판)·풀 숫자 |
| B 세 축·종목 | `chart/data/top10.json`(Picker)·논리 카드·`L/…/pm.json` 리포트 카드 |
| C 변방 | `gist.fringe` 변방 5건과 score 낮은 카드를 **원글로 직접** 읽음(변방 검사가 C 메모를 본다). 원글은 서버가 미리 받아 둔 `L/digest/day/<date>/fringe-src/<n>.txt`(`index.json`에 주소·받음 여부, 12/8 brief-fringe-src)를 먼저 읽고, 못 받은 것만 웹으로 |
- 입력(이것만): 소화물(`am.json`·`pm.json`·`gist.json`) · 숫자판(풀·`core/series/`) · 채점표 `core/fusion/scorecard.json`(없으면 `core/fusion/trust.json`). `core/model/**`는 주지 않는다(12/8 폐지). **어제 판단 성적을 먼저 본다**(scorecard의 `area:brief` 줄 — 30건 전엔 '참고').
- 메모 모양: 0-1절 그대로 — 국면 한 줄 · 신호 후보·소음 후보 · 조건판 후보(계열·문턱·기한, 반증 줄 표시) · `seats` 한 줄(다른 자리와 갈린 점) · 확신(0~100).
- 재조사: 확신 80 미만인 판단만 원문·웹을 **항목당 3회, 판당 30회**까지(`D/research.jsonl`에 기자와 같은 줄 모양, `seat:"분석-A"` 등 — 기자 몫과 합쳐 30이면 멈춤). 확신 80 미만은 메모에 그대로 적고 Brief에도 '확신 N'으로 밝힌다.

## 2. 의장이 합친다 (07:50~08:05) → `H/brief.json`
- 계약 4절(2판) 모양 그대로 — 의장이 쓰는 칸은 0-0·0-1절의 넷:
  - `regime{name,pctile,why}` — `pctile`은 토큰 또는 null, `why`는 '지금 어디에 있나'만(150자 안).
  - `signals[3]` · `noise[2~3]` = `{what, why}`.
  - `ifthen[4~6]` = `{kind,series,op,value,by,if,then}` — 반증 줄 2개 이상, `value`만 숫자(손 숫자 허용 칸), `then`은 '본다·점검한다·해석을 고친다'까지.
  - `preds`(의장·분석가 2건 이하) · `by:"의장"`.
- **공시 메모(12/9 레이더 주목숫자)**: 의장·편집장만 seoks-ledger `radar/memo/_front/<오늘 KST>.json`(보유·관심 종목 8-K·10-Q에서 코드가 고른 '눈에 띈 것' 1~3줄, 없으면 건너뜀)을 읽어 Front 재료로 쓴다 — 숫자는 그 줄 그대로, 분석가·기자 지시문엔 이 경로를 주지 않는다(보유가 새지 않게).
- 분석가가 갈리면 의장이 판정하고 `regime.why`에 이유 한 구절. 판단을 고를 수 없으면 국면 이름과 조건판만 쓰고 신호·소음은 비운다 — 코드가 대신 문장을 쓰지 않는다.
- 점검(08:05 전):
```
python3 core/brief/tools/predict.py check H/brief.json --ed <date>
python3 core/brief/tools/numfill.py lint H/brief.json H/front.json
python3 core/brief/tools/checks.py H/front.json H/brief.json --mode pre --ed <date> --gist L/…/gist.json [--rehearsal]   # fail 0이어야 함(조건판·예측 수·같은 카드 반복은 fix·warn — 시간 남을 때 고침)
```
- `locked_seat`(보유 잠금 칸)은 서버에 `BRIEF_LOCK_PASS`가 들어가기 전엔 **넣지 않는다**. 보유 평문은 seoks-ledger `brief/lock/<판>.json`에만, 허브에는 어떤 모양으로도 쓰지 않는다.

## 2-1. 윤문 — 제미나이 검토 → 편집장·의장이 판정 (08:00~08:14, 2026-12-09부터 · 석스님 12/8 16:52)
1. 편집장 칸(`summary`·`meaning.*`·`cal_look`·`desk_reads`)과 의장 칸(`regime.why`·`signals`·`noise`·`ifthen`의 if/then)이 다 쓰이면(늦어도 08:00):
   `python3 core/brief/tools/polish.py req --id <YYYYMMDD>-gem-polish-judge --src H/front.json H/brief.json --only summary,meaning,cal_look,desk_reads,regime,signals,noise,ifthen --due 08:10` → 커밋·푸시(시험 모드는 id 끝 `-rehearsal`). 핫이슈·반론은 RUN-front 5-1절에서 이미 끝났으니 넣지 않는다.
2. `polish.py wait --id … --until 08:09` → 0이면 `polish.py show`로 펼쳐 RUN-front 5-1절 2와 같은 기준(accept·adapt·reject·self)으로 판정 — `front.*`는 편집장, `brief.*`는 의장 몫. 의장이 최종 판정한다.
3. 판정 `D/polish-judge-decisions.json` → `polish.py apply` → `predict.py check`·`numfill.py lint`·`checks.py --mode pre`를 다시 돌려 fail 0을 확인하고 08:18 전 푸시.
4. 끝 코드 3이면 기다리지 않고 `meaning.line`·`meaning.why`·`summary`·`regime.why`만 GUIDE 기준으로 직접 다듬어 `self`로 기록한다.
5. 기록 `core/brief/polish/<id>.json` 커밋. 석코노미(토)도 같은 길을 쓴다(id `<날짜>-gem-polish-weekly`).

## 3. 고치기 (08:05 → 08:18)
- 서버 `brief-precheck`가 `core/brief/check/<date>-0805.json`·`-0812.json`을 쓴다(`git pull --rebase`로 받음). `fail` 줄부터 고친다 — `brief.*`는 의장이, `front.meaning`·`summary`는 편집장이, `front.hot…`은 RUN-front 편집 진행에 넘긴다. `fix`는 시간 남을 때만.
- 08:18까지 마지막 푸시. **08:20 서버가 잠근다 — 그 뒤엔 `H/`에 쓰지 않는다**(고칠 것은 `lock.py --revise`가 맡는 수정판 몫, 의장이 hq 편지로 요청).
- **서버 밖(클라우드 세션) 시험·재잠금**: 시세 풀은 서버에만 있어 클라우드에서 `lock.py --lock`·`--revise`를 그냥 돌리면 px·fred 토큰이 빠져 사실 칸이 막힌다. 먼저 `python3 core/brief/tools/numfill.py fixture --asof <기준일> --dir <임시> --doc <front.json>`으로 시험 풀을 받고 `PRICE_POOL_DIR=<임시>/prices SEOKS_DATA_DIR=<임시>/data`를 붙여 돌린다(12/7 시험 회차 4초). 실전 공개판의 수정판은 이 길로 하지 않는다 — 서버 풀 값과 어긋날 수 있으니 서버에서(12/8 실행기, 시험 회차 편지 2226).

## 4. 대체 (휴간 없음)
- 08:10까지 `H/brief.json`이 없으면 편집장이 국면 한 줄·이유 한 단락·조건판 3줄(반증 2)로 짧게 쓰고 `by:"편집장 대체"`, `fallback:true`.
- 그것도 없으면 `lock.py`가 빈 국면 칸만 넣고 `by:"코드판"` — 문장 칸은 비고 화면이 '판단 빠짐'을 붙인다. 이 예약은 그 칸에 안내 문구를 미리 써 두지 않는다.

## 5. 끝
```
python3 core/tools/runlog.py add brief 판단 "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …   # 편집장·분석가·의장마다, 도구가 알려 준 값만
python3 core/tools/runlog.py run brief 판단 --start HH:MM --end HH:MM [--edition 축소|대체] [--missing N]
```
`core/fusion/subjects/invest.md` '최근 발견'에 한 줄(오늘 판단에서 새로 안 것 — 보유·비중 없이). 허브 커밋 신원 `hangseokemail-spec`, 올리기 전 `git pull --rebase`. 문제는 `core/signal/hq/inbox/` 편지(무엇·왜·대안).

## 6. 지키기(금지 줄)
- 보유·계좌·실제 비중 숫자는 묻지도 쓰지도 않는다. 모델 셋(옛 모의 포트)은 12/8 폐지 — 어떤 칸에도 쓰지 않는다.
- 행동 조언(사라·팔라·비중)은 어디에도 쓰지 않는다. Front는 판단·해석까지, Brief 조건판 `then`은 '본다·점검한다·해석을 고친다'까지.
- 안내 문구('준비 중'·'곧 공개'·'업데이트 예정') 금지 — 못 쓴 칸은 비우고 lock이 '빠짐'으로.
- 코드는 판단 문장을 쓰지 않는다 — 판단이 끝내 없으면 빈 국면 칸(`by:"코드판"`) + '판단 빠짐'(화면).
- 원문 문장 통째 금지, 리포트는 증권사·제목·우리 말 한 줄만. 목표가 숫자는 공개 판에 싣지 않는다.

## 12/8 제1호 한정 — 계정 B 독립 검수 반영 (전략실 12/7 21:10, 석스님 "계정 b도 충분히 이용해")
- 08:05에 허브 `core/b/results/20261208/review.json`이 있으면 읽고, severity 높음·중간은 반영(사실 오류는 원문 확인 뒤 고침, 의미 비약은 문장을 줄이거나 근거를 붙임). 반영 못 한 것은 이유를 runlog에. 없으면 그냥 간다(기다리지 않음).
- 08:40 `review2.json`이 오면 전략실 또는 다음 회차가 `lock.py --revise`로 수정판.

## 추천 포트 넷 신호(12/11 20:29 석스님 — 일간지·주간지 만들면서 변화가 오면 포트를 바꾸게)
- 이 판을 만들다가 추천 포트(`core/wealth/ports/` 최신 명세 — 공격·방어·노후·올라운드) 종목에 큰 변화(가이던스 하향·규제·사고·논리 카드 깨짐·국면 바뀜)를 보면 `core/b/inbox/<시각>-추천-포트-점검-브리프신호.md` 한 장: 보낸 곳·받는 곳 b·급함 즉시·실행 API·모델 judge, 무엇을 봤나(종목·사실·출처·날짜), 할 일 = `core/wealth/JUDGE.md` 13절 '포트 운용'. 판을 늦추지 않는다(쓰고 바로 다음 일).
