# RUN-weekly — 「석코노미」 제작 지시서 (원본, 2026-12-08 B 실행기 — 1호 2026-12-12)

지시문은 고정, 절차는 이 파일만 고친다. 설계 원본 `core/seokonomy/PLAN.md`(1·2·3절), 경로·칸 이름 `core/brief/CONTRACT.md`(2판 13절 석코노미 칸). 다르면 계약 → PLAN → 이 파일 순. 한국어로만.
제작은 **계정 B 예약**(PLAN 4절 — B는 목 07:00 초기화라 주말 몫이 B의 넉넉한 때와 맞음). 계정 A는 토 09:20 점검만.

## 예약 지시문 (계정 B 「석코노미 ④ 제작」 — cron `CRON_TZ=Asia/Seoul 35 8 * * 6`)
```
너는 석코노미 편집장이다. 한국어로만 쓴다. 질문하지 말고 끝까지. 키·비밀번호·보유 종목은 어디에도 쓰지 않는다.
허브 hangseokemail-spec/hangseokemail-spec.github.io 를 push로 붙여 얕게 받고 core/brief/RUN-weekly.md 를 읽고 그대로 한다. 이번 주 발행이 없으면(python3 core/brief/tools/today.py --slot weekly 가 3) 끝낸다.
09:50까지 core/seokonomy/hold/<오늘>/seokonomy.json 에 둔다 — 서버가 09:50에 잠그고 09:57에 공개한다. 늦으면 쓴 데까지 들어간다.
끝: runlog.py add seokonomy 주간 … 자리마다 + 사용 몫을 core/agents/CAPACITY.md 에 한 줄. 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 주간지의 결 — 모든 칸에 먼저 적용 (석스님 2026-12-11 18:15, 이 절이 아래 모든 절보다 우선)
> "일간지랑은 다른 느낌을 줘야 해. 좀 더 깊이있고, 단순한 사실의 나열이 아닌 그 이면의 것.. 숫자 너머를 볼 수 있거나.. 산업 구조 자체를 공부하는 느낌.. 이번주에 일어난 일에 관한 사고의 틀을 천천히 만들어 갈 수 있을만한 깊이 있는 주간지가 되면 좋겠어"

일간 브리프가 "무슨 일이 있었나·오늘 무엇을 보나"라면, 석코노미는 **"왜 그렇게 되는 구조인가·이 일을 어떤 틀로 생각하면 되나"**다. 같은 사건을 다시 전하면 실패다.

1. **사실은 재료일 뿐, 싣는 것은 구조다.** 사건·숫자 하나마다 "무엇이 이걸 만들었나(원인) → 어떤 길로 번지나(전달 경로) → 누가 이기고 지나(이익이 쌓이는 곳)"까지 가야 문장이 된다. 그 줄을 못 잇는 사실은 뺀다. 브리프에 이미 실린 사실을 다시 요약하는 문단은 싣지 않는다.
2. **숫자 너머.** 숫자를 쓸 때마다 "이 숫자가 말해 주지 않는 것"을 한 번 묻는다 — 무엇의 결과인가(재고·가동률·계약 구조·회계 시점), 어떤 숫자와 같이 봐야 뜻이 바뀌나, 시장이 이미 값에 넣었나. 숫자가 같아도 해석이 갈리는 지점을 보여 준다.
3. **산업 구조를 공부하게.** `depth.industry`는 '집중 산업'이 아니라 **'이번 주의 산업 구조 공부'** 칸이다(약 2,000~3,000자). 이번 주 사건이 가장 크게 건드린 산업 하나를 골라: ① 가치사슬 — 누가 누구에게 무엇을 팔고 돈이 어느 쪽으로 흐르나 ② 병목 — 공급이 가장 빡빡한 고리, 왜 쉽게 안 풀리나(설비·기술·인증·시간) ③ 가격 결정력 — 누가 값을 정하고 이익률이 어디에 쌓이나 ④ 사이클 — 이 산업이 오르내리는 고유한 리듬과 지금 위치 ⑤ 이번 주 사건이 이 구조의 어느 고리를 건드렸나 ⑥ 이 구조가 바뀌면 먼저 보일 신호. 교과서처럼 읽히되 매주 이번 주 사건에 묶는다. 같은 산업은 4주 안에 되풀이하지 않는다(되풀이하면 지난번과 달라진 고리만).
4. **사고의 틀을 천천히.** 매 호는 '생각의 틀' 하나를 남긴다 — 이번 주 일을 이해하는 데 쓴 인과 모형(예: "메모리 값 = 재고 주수 × 가동률 × 현물·계약 차이"). 인뎁스 `means` 마지막 문단에 "이 틀로 다음 주에 무엇을 보면 되나"로 쓰고, 지난 호 틀을 다시 쓸 때는 이번 주 증거로 무엇이 단단해지고 무엇이 흔들렸는지 덧붙인다(면 장부 rev+1과 같은 일). 틀은 매주 새로 갈아엎지 않고 쌓는다.
5. **이야기 지도도 같은 결.** `story.threads[].path`는 매크로 → 산업 → 기업의 **연결 이유**를 적는다(이름 나열 금지). `text`는 "왜 이번 주에 이 실이 움직였나"의 구조적 이유 한 단락.
6. **천천히 읽히게.** 문장은 짧게, 그러나 생각은 한 걸음 더. 전문 용어는 처음에 풀어 쓰고, 한 문단에 하나의 인과만. 첫 화면 3분 요약은 그대로 두되 나머지는 '공부하는 30분'으로 쓴다.
- 편집장 마지막 점검 한 줄: "이 판을 다 읽은 사람이 브리프 5일치를 읽은 사람보다 무엇을 더 이해하게 됐나?" — 답이 사실 목록이면 다시 쓴다.

## 0. 차례 (08:35)
```
cd <허브> && git pull --rebase -q && python3 core/brief/tools/today.py --slot weekly
python3 core/tools/claim.py take seokonomy-make-<토> --by "<예약 이름>" --ttl 120     # 1이면 다른 세션이 하는 중 — 끝
```
- 끝 코드 3 → 끝. `write_root`를 그대로 쓴다(실전 `core/seokonomy/hold/<토>/`, 시험 `core/brief/rehearsal/<토>/` — 6절).
- 호수 = `core/seokonomy/issues/index.json` 길이 + 1(12/12 = 1). 서버가 잠글 때 다시 매긴다.

## 1. 재료 — 이것만 (원문 다시 안 읽음, PLAN 0절)
| 무엇 | 어디 | 비고 |
|---|---|---|
| **week 묶음** | 드라이브 `AI/석코노미/week/<토>/<토>-week.json` (서버 `seokonomy-week` 토 08:32 본판 · 금 18:35 예비판) | 계정 B는 seoks-ledger를 못 읽는다 — 드라이브 커넥터로 받는다. 08:45까지 본판이 없으면 금 예비판, 그것도 없으면 아래 공개 표만으로 축소판 + `checks.gaps`에 '주간 묶음' |
| 중간 종합 | 드라이브 `AI/석코노미/week/<토>/street-mid.md` (목 21:03 B 예약) | 증권가 초안 |
| 공개 숫자 표 | 허브 `core/seokonomy/week/<토>-tables.json` | 숫자 성적표·증권가 집계·지난 호 diff·조건판 발동 — **화면이 직접 그린다(옮겨 적지 않음)** |
| 그 주 브리프 판 | 허브 `core/brief/editions/<화~토>.json` | 맞은 것·틀린 것·조건판 복기 재료 |
| 제미나이 참고 | 허브 `core/agents/tasks/out/<YYYYMMDD>-gem-sk-miss.gemini.json`·`-gem-sk-contra.gemini.md` (토 07:00쯤) | 놓친 것 후보·반대편 독립 초안 — **참고 재료, 판단은 클로드**. 없으면 기다리지 않음 |
| 13F | guru13f 공개 `data/stats.json` | 2·5·8·11월 접수 뒤 첫 토요일만(week.json `f13:true`) |

week.json 칸: `gists`(그 주 요지) · `thread_draft`(금 18:50 주간 실 초안) · `top_threads[8]` · `reports`(그 주 리포트 카드 전부) · `lens`(Lens 논리 장부 이번 주 줄·일별) · `score` · `thesis`(그 주 판 한 줄·국면·조건판) · `numbers` · `report_tally` · `delta` · `ifthen_fired` · `wrong_preds` · `miss` · `f13`.
- **원문은 확신 80 미만 카드만, 판당 검색 30회 안**(재조사는 항목당 3회). 리포트 원문은 카드 숫자가 모자라 확신 80 미만일 때만 그 리포트 한 편(드라이브 리포트함).

## 2. 자리 — 기자 judge 3 (동시에, 08:45~09:20) → 편집장 top (09:20~09:45)
| 자리 | 쓰는 칸(계약 2판 13절) |
|---|---|
| 기자 Story | `story.threads`(이야기 지도 — 크게 움직인 실 2~3, `path`=매크로→산업→기업, 시장 반응 `react`는 ⟦⟧ 토큰) · `story.eye{right[],wrong[],why}`(보는 눈 — 맞은 것·틀린 것·틀린 이유, `ifthen_fired`·`wrong_preds`로 조건판 발동 복기) · `story.window[]`(창문 밖 — 제미나이 놓친 것 후보는 2호부터) · `story.delta` 후보 5(편집장이 3 고름) |
| 기자 Depth | `depth.axes_table`(세 축 숫자표 — 토큰) · `depth.industry{name,text}`(**이번 주의 산업 구조 공부** — 위 '주간지의 결' 3번) · `depth.street`(옛 증권가 종합 — `conclusions[3]`·`split[]`·`moved[]`·`vs_ours`·`blind`·`reads[]`, 1,500자 안. 요약 나열 금지 — 인뎁스 재료를 편집장에게 메모로) · `depth.probe`(탐사, 있으면) · `depth.f13`(13F 주만) |
| 기자 Verdict·Next | `verdict.axes[{axis,move,dist,evidence[]}]`(축별 판정 — 강해짐·그대로·약해짐, 깨짐 조건까지 거리는 `predict.py dist` 숫자) · `verdict.contra{text,would_show}`(반대편 최강 — 제미나이 반대 초안을 같은 무게로 놓고 판정) · `next.watch[]`(갈림길 2~3·볼 숫자) · `next.sectors[3]{name,why,frame,break,leader}` · `next.swap`(물갈이 — 80점 2주 + 가장 약한 축보다 높을 때만) · `next.preds[4]`(예측 — `predict.py check` 통과, 금리는 `fred:` 계열) |
| **편집장(top)** | `summary` · `story.one` · `story.delta[3]` · **`depth.indepth`(이번 주의 면 — 아래 3절, 편집장이 직접 씀)** · 세 기자 원고를 한 판으로 다듬음 |

- **Depth 반도체 숫자표 — 서버 메모리 한 줄(12/9 O-hq-서버디램선행)**: `depth.axes_table`에 늘 한 줄 '서버 RDIMM 현물 4주 방향(오름·내림·보합) · 현물÷계약(1 위/아래)' — 값은 `core/thesis/memory_srv.py indicator()`(공개 지면엔 방향만). 그 주에 `thr: memory-cycle`·`by: code:memory_srv` 카드가 생겼으면 `depth.industry` 또는 숫자표 아래에 해석 한 단락(선행 '뷰 다시 보기' 신호 — 현물만으로 꺾임 단정 금지, 계약가·장기 계약 비중을 함께).

## 3. 인뎁스 — 이번 주의 면 (PLAN 1절 12/8 19:01 석스님 그대로, 편집장 직접)
> "리포트 하나를 점이라고 한다면 이번주 내용 혹은 지난주부터의 내용을 면으로 해석한 깊이 있는 리포트를 너가 직접 작성해서 보여주면 좋겠어. 세상에 없는.. 하지만 근거가 있고,, 논리가 있는 그런 내용을."
- 입력: `lens`(논리·충돌·바뀐 것) + `reports`(이번 주·지난주 카드의 확인된 숫자) + 어닝콜 카드 + 풀 숫자. 요약·짜깁기·'증권가는 이렇게 본다' 나열은 싣지 않는다.
- 칸 `depth.indepth` = `{q, claim, body, chain[{num,why,src}], contra{text,nums}, decides[{what,when}], means}` — 약 3,000~4,500자:
  ① `q` 이번 주의 질문 하나(여러 리포트가 각자 다른 쪽에서 건드린 한 현상) ② `claim` **우리 주장** — 여러 리포트를 이어야만 보이는 한 문장 ③ `body`(문단 배열)·`chain` 근거 사슬 — 숫자 → 해석 → 결론, 숫자마다 출처(증권사·제목·쪽) ④ `contra` 가장 강한 반대 견해를 같은 무게로, 그쪽 숫자까지 ⑤ `decides` 무엇이 판가름하나 — 지표·문턱·날짜(채점 가능하게, Lens watch와 같음) ⑥ `means` 세 축·미국 시장에 뜻하는 것.
- 알맹이 원칙: 구체적 수치와 논리로 설득한다. 원문 문장은 옮기지 않되 수치·논리·근거는 출처와 함께 우리 말로 빠짐없이. 거죽만 남을 거면 칸을 싣지 않는다.
> **12/9 수치 자동화(석스님 05:38 "수치들, 정량 데이터 이런 건 데이터 풀에서 자동으로 가져와서 반영하게 해.. 오류 나면 안 돼")**: **숫자를 직접 쓰지 않는다** — 어느 칸이든 숫자는 자리표 `⟦계열|measure|fmt⟧`(같은 뜻 `{{series:계열|measure|fmt}}`)만 쓴다. 값·관측일·출처(src)는 코드(numfill)가 공동 풀에서 꽂고, 풀에 없으면 그 자리는 비운다('자료 없음'·'[숫자 빠짐]'). 공개 직전 `core/tools/numcheck.py`가 화면 숫자를 풀 최신값과 다시 대조해 어긋난 칸은 '확인 중'으로 바꾸고(석코노미는 공개를 멈춤) 전략실에 알린다. 손 숫자 허용 칸은 조건판·예측 문턱(`ifthen[].value`·`check.value`)뿐.
- **실적 서프라이즈(12/11 전략실, B 편지 20261210-2109 7)**: 글의 웃돌았다·밑돌았다는 숫자 성적표와 같은 원천(`earnings_cal` — week.json `numbers.earnings`)만 따른다. 브리프 판·리포트 카드와 방향이 엇갈리면 그 줄은 "원천마다 다름"으로 쓰고 단정하지 않는다. 카드 숫자 중 `bad: unit`(단위 깨짐 — week.py가 비움)은 토큰으로 쓰지 않는다.
- 숫자: 풀에 있는 것은 ⟦⟧ 토큰, 리포트 숫자는 카드 토큰 `⟦card:<id>#N⟧`(1부터). 목표가 숫자는 싣지 않는다(방향·변화율만).

## 4. 쓰는 법 (RUN-judge 맨 위 12/8 17:04 석스님 줄 그대로)
- 쓰기 전에 '석스님께 꼭 전할 한 가지'를 한 문장으로 정한다. 결론 → 근거 숫자 2~3개(숫자마다 '그래서 무슨 뜻') → 반대 가능성 → 그래서 무엇을 보나.
- 한 문장에 한 생각, 문단은 `\n\n`. 전문 용어는 처음에 괄호로 짧게. 압축·비유는 바로 풀어 쓴다. 재미는 의외의 대비와 질문에서.
- `summary`: 그 호를 관통하는 완결된 한 문장(한다체, 말줄임표·"~를 다룹니다" 금지, `story.one` 되풀이 금지 — 가판대 카드에 그대로).
- 금지: 매수·매도·비중 문장, 보유·계좌, 원문 문장 통째, 목표가 숫자, 안내 문구('준비 중'·'곧 공개'). 숫자는 토큰만(코드가 끼움).
- 1호(12/12)는 PLAN 2절 1·2·3(숫자 성적표·지난주와 달라진 것·인뎁스) + 기존 칸(Story·Verdict·Next)만. 칸 4~9는 2호부터. `verdict.locked`(내 장부 잠금)는 넣지 않는다(2호, 서버 비밀값 뒤).

## 5. 검사·두기 (09:40 → 09:50)
```
python3 core/brief/tools/lock.py --pre --weekly                 # 대기판 검사(막는 것: 대기판 없음·summary·금지어 — 나머지는 경고)
python3 core/brief/tools/predict.py check <write_root>seokonomy.json
python3 core/brief/tools/numfill.py lint <write_root>seokonomy.json
```
- 대기판 겉봉: `{v:1, issue:<N>, date:"<토>", asof:"<금 미국 마감>", range:"<일>~<토>", state:"hold", revisions:[], summary, headline(=story.one), story, depth, verdict, next, nums:{}, checks:{}}`.
- 09:50 전 마지막 푸시(커밋 신원 hangseokemail-spec, `git pull --rebase` 먼저). 서버 `seokonomy-lock` 09:50(막히면 3분마다 10:25까지) → `seokonomy-release` 09:57 → 공개 10:00. **늦으면 쓴 데까지** — 다 못 쓴 칸은 비워 두면 화면이 숨긴다.
- 윤문(선택, 시간 남을 때): `polish.py req --id <YYYYMMDD>-gem-polish-weekly --src <write_root>seokonomy.json --only summary,story,depth.indepth --due 09:35` → 판정은 편집장(RUN-judge 2-1절 기준).

## 6. 시험 모드
- `core/brief/rehearsal/ON`이 켜져 있으면 `today.py --slot weekly`가 아니라 `write_root`가 `core/brief/rehearsal/<토>/` — 여기에만 쓴다. `core/seokonomy/`·issues·outcomes는 건드리지 않는다. 기자 셋을 한 명(차례로)으로 줄여도 된다. runlog 작업 이름 `주간-시험`.
- 시험 회차가 끝나면 `ON`을 지운다(켠 세션 몫).

## 7. 중간 종합 (계정 B 「석코노미 ② 증권가 중간 종합」 — 목 21:03)
- 입력: 드라이브 `AI/석코노미/week/<이번 토>/<토>-mid.json`(서버 목 20:50 — 화~목 리포트 카드·요지·실 장부·숫자), 없으면 허브 `core/seokonomy/week/` 공개 표만. 원문은 다시 열지 않는다(확신 80 미만만, 검색 10회 안).
- 쓰는 것: `street-mid.md` — PLAN 1절 옛 ①~⑤의 중간 초안(모인 결론 후보 3 · 갈린 곳 1~2 · 시각이 움직인 곳 · 우리 세 축 논리와 같은 곳·다른 곳 · 증권가가 안 보는 것) + **인뎁스 후보 질문 2개**(여러 리포트가 다른 쪽에서 건드린 한 현상 — 근거 카드 id·숫자와 함께). 쓰인 적 없는 A등급 리포트 목록 한 줄.
- 두는 곳: 드라이브 `AI/석코노미/week/<이번 토>/street-mid.md`(드라이브 쓰기가 안 되면 허브에 두지 말고 `core/signal/hq/inbox/` 편지로 '드라이브 쓰기 막힘'만 — 리포트 내용은 공개 허브에 두지 않는다). 22:20까지 끝(22:30 뒤 무거운 작업 금지).

## 8. 끝 (runlog — 첫 호부터 의무)
```
python3 core/tools/runlog.py add seokonomy 주간 "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …      # 기자·편집장마다, 도구가 알려 준 값만
python3 core/tools/runlog.py run seokonomy 주간 --start HH:MM --end HH:MM --missing <빈 칸 수>
```
- `core/agents/CAPACITY.md`에 'B 석코노미 제작 <토> ≈ N%' 한 줄(없으면 만듦). 몫 실측은 PLAN 4절 표를 고치는 근거.
- 문제는 `core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-석코노미.md` 편지(무엇·왜·대안).

## 추천 포트 넷 신호(12/11 20:29 석스님 — 일간지·주간지 만들면서 변화가 오면 포트를 바꾸게)
- 이 판을 만들다가 추천 포트(`core/wealth/ports/` 최신 명세 — 공격·방어·노후·올라운드) 종목에 큰 변화(가이던스 하향·규제·사고·논리 카드 깨짐·국면 바뀜)를 보면 `core/b/inbox/<시각>-추천-포트-점검-브리프신호.md` 한 장: 보낸 곳·받는 곳 b·급함 즉시·실행 API·모델 judge, 무엇을 봤나(종목·사실·출처·날짜), 할 일 = `core/wealth/JUDGE.md` 13절 '포트 운용'. 판을 늦추지 않는다(쓰고 바로 다음 일).
