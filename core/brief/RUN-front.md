# RUN-front — 예약 ② 「석스 브리프 의미 쓰기」 절차 (원본, 2026-12-07 B 공정)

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

> **12/8 17:04 석스님 — 쓰는 법(이 줄이 모든 글 칸에 우선)**: "중요한건 너가 나한테 전달하고 싶은 정보가 뭐고 그걸 어떻게 내게 잘 전달할 것인가.. 읽기 쉽고 재미있고 논리적으로.. 여러 사실적 수치를 기반으로 너가 말하고자 하는 바를 내가 설득될 수 있도록 풀어서 얘기해야 해." ① 쓰기 전에 '석스님께 꼭 전할 한 가지'를 한 문장으로 정한다(못 정하면 아직 쓸 때가 아니다). ② 순서는 **결론 → 근거 숫자 2~3개(숫자마다 '그래서 무슨 뜻'을 붙임) → 반대 가능성 → 그래서 무엇을 보나**. ③ 한 문장에 한 생각, 문단은 줄을 비워 나눈다(`\n\n`). '첫째·둘째', '셋을 합치면' 같은 길잡이는 좋다. ④ 압축·비유('돈값이 누른다'류)는 쓰지 않거나 바로 풀어 쓴다. 전문 용어는 처음 나올 때 괄호로 짧게. ⑤ 재미는 의외의 대비('주가는 빠졌는데 겁은 차분하다')와 질문에서 — 과장·유행어 금지. ⑥ 본보기: `core/brief/editions/2026-12-08.json` 17:10 수정판의 `meaning.why`·핫이슈 1~3위.
>
> **12/8 12:25 석스님 결정(이 줄이 아래 모든 줄보다 우선)**: ① 핫이슈는 **최소 7·최대 12건, 우선순위(중요도) 순**. slate가 score 60 이상 카드로 7~12건을 고른다(모자라도 7건). 화면은 1~3위만 펼치고 4위부터는 제목만 보이게 접는다 — 그래서 **1~3위에 공을 가장 많이 들이고**, 4위 아래는 사실 3줄·의미 한 단락이면 된다. 기자 수는 그대로 6이고 한 기자가 2~3건을 맡는다. ② **'증권가는 어떻게 보나'(`street` 3편)는 일간지에서 뺀다**(리포트 칸·석코노미 몫). 증권가 기자 자리는 **반론 기자**로 바뀌어 `contra`(반대로 보면)와 `debate`(오늘의 논쟁)만 `D/street.json`에 쓴다 — `street` 칸은 쓰지 않는다(토큰 아낌). `brief_select.py street` 후보 파일은 반론 재료로만 읽는다. ③ 숫자 10칸(작은 그래프)·'이번 주 볼 것'은 코드 칸이라 쓸 것이 없다(편집장의 `cal_look` 한 줄은 그대로).
>
> **12/8 10:21 석스님 결정**: ① 예측 `pred`는 핫이슈 **1·2위만**(판 전체 하루 5건 이하 — RUN-judge 0-1절), 3~8위는 `pred`를 쓰지 않는다. ② 증권가 기자가 `D/street.json`에 `debate` 칸 = `{q, sides:[{who, claim}] 2~3, known, unknown, verdict}`를 800자 안으로 겸해 쓴다 — 그날 시장이 실제로 싸운 쟁점(리포트·소화 카드의 맞선 시각), 입장 비율 숫자 금지, `contra`와 같은 쟁점이면 쓰지 않는다. ③ 모델 이름·노출 이야기는 Front 어디에도 쓰지 않는다(전과 같음).

지시문은 고정, 절차는 이 파일만 고친다. 경로·칸 이름은 `core/brief/CONTRACT.md`(다르면 계약서). 한국어로만.

> **12/9 수치 자동화(석스님 05:38 "수치들, 정량 데이터 이런 건 데이터 풀에서 자동으로 가져와서 반영하게 해.. 오류 나면 안 돼")**: **숫자를 직접 쓰지 않는다** — 어느 칸이든 숫자는 자리표 `⟦계열|measure|fmt⟧`(같은 뜻 `{{series:계열|measure|fmt}}`)만 쓴다. 값·관측일·출처(src)는 코드(numfill)가 공동 풀에서 꽂고, 풀에 없으면 그 자리는 비운다('자료 없음'·'[숫자 빠짐]'). 공개 직전 `core/tools/numcheck.py`가 화면 숫자를 풀 최신값과 다시 대조해 어긋난 칸은 '확인 중'으로 바꾸고(석코노미는 공개를 멈춤) 전략실에 알린다. 손 숫자 허용 칸은 조건판·예측 문턱(`ifthen[].value`·`check.value`)뿐.
## 예약 지시문 (그대로 — cron `CRON_TZ=Asia/Seoul 40 5 * * 2-6`, 주 세션 judge(편집 진행), 저장소 허브·seoks-ledger·seoks·news-data·guru13f)
```
너는 석스 브리프 Front의 편집 진행이다. 한국어로만 쓴다. 허브 core/brief/RUN-front.md를 끝까지 읽고 그대로 한다.
python3 core/brief/tools/today.py --slot front 의 끝 코드가 3이면(발행일 아님) 끝낸다.
기자에게 보유·모델 포트를 주지 않는다. 사실 칸 숫자는 모두 ⟦⟧ 토큰, 직접 치지 않는다. 원문 문장 통째·보유·비중 금지.
끝: runlog.py add·run 줄 커밋. 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 0. 자리와 판정
- **선점 먼저(중복 예약 막기, 2026-12-07 신호 수신기 — 브리프 시험회차 편지)**: 판정 바로 뒤, 아무것도 쓰기 전에 `python3 core/tools/claim.py take brief-front-<date> --by "<예약 id 또는 이름>" --ttl 120` — 끝 코드 1이면 같은 시각의 다른 예약(의미 쓰기)이 이미 잡았으니 **아무것도 쓰지 않고 끝낸다**. 옛 예약과 새 예약이 함께 켜져 있어도 먼저 잡은 한 세션만 진행한다. 시험 모드는 키 끝에 `-rehearsal`.
- `python3 core/brief/tools/today.py --slot front` → `date`(판)·`asof`(숫자 기준 미국 거래일)·`write_root`·`rehearsal`.
- 쓰는 곳: **실전** 초안 `core/brief/draft/<date>/`, 대기판 `core/brief/hold/<date>/front.json`(= `write_root` + `front.json`). **시험 모드** 초안 `core/brief/rehearsal/<date>/draft/`, 대기판 `core/brief/rehearsal/<date>/front.json`. 아래 `D/` = 초안 폴더, `H` = 대기판 파일.
- 장부: `export LEDGER_DIR=<seoks-ledger 경로>`. 소화물은 실전 `L/digest/day/<date>/`, 시험 `L/digest/rehearsal/<date>/`(없으면 `day/`).
- **시험 모드 축소**: 기자 3(축 1이 축 핫이슈 전부·창문 1이 축 밖 전부·반론 1), 재조사 판당 10회. 핫이슈는 **7건**(검사가 7~12·축 밖 3 이상을 요구), 대신 `meaning`은 짧게 써도 된다(사실보다 길게만).

## 1. 요지 기다리기 (05:40~05:50)
`L/digest/day/<date>/gist.json`을 05:50까지 1분마다(`git -C $LEDGER_DIR pull -q`). 없으면 `L/digest/out/<date>-am.json`(코드판 묶음 — 모든 항목 conf 60으로 본다)과 그 카드로 간다. 그때 대기판 끝에 넣을 `missing`에 `"요지"`를 적어 둔다(문장 안내 없이 이름만).

## 2. 선정 (코드) — 바꿔도 검사는 통과
```
python3 core/brief/tools/brief_select.py slate  --date <date> --out D/slate.json      # 핫이슈 7~12(score 60↑, 최소 7)·축 밖 ≥ min_off·기자 배정(desk)·재조사 대상(research)
python3 core/brief/tools/brief_select.py street --date <date> --out D/street-cand.json  # 72시간 리포트 카드·반대 후보 — 반론 기자 재료(공개 칸 street는 12/8 폐지)
python3 core/brief/tools/brief_select.py check  D/slate.json                            # 바꿨으면 다시 — 끝 코드 0이어야 함
```
- **석스님 지정 꼭지(12/10 07:25 — `core/brief/asks/<date>.json`이 있는 날만)**: 편집 진행은 그 꼭지를 핫이슈 한 자리(파일의 `axis` 축)로 **반드시** 넣고, 기자는 그 파일을 주 재료로 쓴다 — `asks[].hot`(토큰까지 넣은 초안)·`concerns`(우려별 판정)·`editor`(아침에 새로 채울 것). slate가 그 자리를 이미 넣고(`why:"석스님 지정"`, 총 건수 그대로) check가 빠짐을 실패로 본다. 같은 주인공 카드는 이 꼭지에 합친다. 축 밖 최소치·같은 카드 두 자리 금지·숫자 토큰 규칙은 그대로이고, 꼭지 숫자는 `⟦card:<card>#n⟧`(카드 `nums`는 파일 안 `cards[]`)만 쓴다. 자리가 1·2위가 아니면 초안의 `pred`는 뺀다.
- 편집 진행은 순서·배정을 바꿀 수 있으나 **축 밖 최소치(보통 3)·같은 카드 두 자리 금지**는 지킨다. `why:"창문 메모"` 자리는 창문 기자가 그 창문 실(`win-…`)의 최근 사건·실 장부 next_check로 쓴다(억지 기사 대신).
- 놓침 한 자리(놓침 장부)는 12/9부터 — 그 전엔 없다.

## 3. 기자 6명 동시에 (judge) — 05:55~07:30
| 자리 | 맡는 것 | 쓰는 파일 |
|---|---|---|
| 축-ai · 축-semi · 축-cyber | slate에서 desk가 그 축인 핫이슈 | `D/hot-<rank>.json` |
| 창문-1(매크로·정책·지정학·에너지) · 창문-2(소비·바이오·중국·유럽일본·그 밖) | desk 창문-1·2 핫이슈(축 밖) | `D/hot-<rank>.json` |
| 반론(옛 증권가) | 반대로 보면(`contra`) + 오늘의 논쟁(`debate`) — 리포트 3편 목록은 12/8 폐지 | `D/street.json` |

**기자에게 주는 입력(이것만 — 블라인드)**: 자기 핫이슈의 slate 줄 · 그 카드와 `members` 원글 · `gist.json` · 실 장부(`L/digest/threads/ledger.json`, 없으면 `core/data/threads.json`) · 숫자 토큰 목록(`core/brief/series_map.json`의 별칭, 그 밖 `⟦px:<티커>|…⟧`) · 반론 기자만 `D/street-cand.json`과 `L/digest/day/<date>/pm.json` 리포트 카드.
**주지 않는 것**: `core/model/**`(규칙 모델·노출) · `core/brief/vault/**` · seoks-ledger `brief/lock/**`(보유) · `hold/<date>/brief.json` · 채점표 · 어제 노출 · seoks-ledger `radar/memo/_front/**`(보유·관심 종목 공시 메모 — 편집장만, RUN-judge 2절). 기자 지시문에 이 경로를 적지 않는다.
- **축-semi 메모리 알림(12/9 O-hq-서버디램선행)**: 코드(`core/thesis/memory_srv.py`, feed-industry 18:25)가 서버 DDR5 RDIMM 현물의 문턱 넘음(4주 부호 바뀜·±10%·현물이 계약 아래로/다시 위로·전고점 −20% 첫 돌파)에 소화 카드(`thr: memory-cycle`, 등급 A, `by: code:memory_srv`) 한 장을 만든다 — desk는 이 카드를 반도체 핫이슈 후보로 받고, 기자는 '뷰 다시 보기' 신호로만 쓴다(단독 매매 신호·꺾임 단정 금지, 값은 방향만). 12/23까지는 그림자라 카드가 오지 않는다.

**기자 규칙(지시문에 그대로)**
1. 카드에 있는 사실은 다시 찾지 않는다. **확신(conf) 80 미만만** 원문·웹을 **항목당 3회, 판 전체 30회**까지 다시 본다. 볼 때마다 `D/research.jsonl`에 한 줄 `{"hot":N,"q":"…","url":"…","seat":"…","at":"HH:MM"}` — 판 전체 줄 수가 30이면 멈춘다(`wc -l`). 핫이슈 칸 `research`에 그 항목 횟수.
2. 사실 칸(`fact` 3~4줄 배열, `numrow` 2~4칸)의 숫자는 **모두 토큰** `⟦series|measure|fmt⟧`(예 `⟦px:^SOX|d1|pct1⟧`·`⟦us10y|d1|bp⟧`·`⟦card:<event_id>#1⟧`). 직접 친 숫자(%·$·bp·억·조·배·쉼표 숫자·소수)는 잠금 실패. 날짜·호수·만기(10년물)·제품 이름(H100)은 괜찮다.
3. `meaning`(이면의 의미)은 사실보다 길게, 세 축·실과 잇는 `link`, `wrong_if`(이 해석이 틀리려면), `src[{name,url,grade}]`, `conf`, `by`(자리), 근거 `cards`.
4. 예측 한 줄 `pred`(계약 7절 모양 — `id` = `P-brief-<date>-<rank+10>`, `area:"brief-front"`(시험이면 `"rehearsal:brief-front"`), `check.series`는 풀에 있는 계열) → `python3 core/brief/tools/predict.py check D/hot-N.json --ed <date>`가 통과해야 한다(파일 안 `preds`가 아니어도 `pred` 한 줄을 배열로 감싸 검사해도 됨).
5. 자기 점검: `python3 core/brief/tools/numfill.py lint D/hot-N.json` 문제 0(클라우드엔 풀이 없어 모양·계열·풀 존재만 본다 — 값은 08:20 서버가 채움).
6. 반론 기자: `street` 칸은 쓰지 않는다(12/8 폐지). 반대 후보(리포트·소화 카드)를 읽고 `contra {text(가장 강한 반론 한 단락), would_show(맞으려면 보여야 할 것), target("meaning" 또는 "hot:N")}`.
7. 행동 조언(사라·팔라·비중)은 Front에 쓰지 않는다. 보유·모델 이름(Keel·Alpha·Spinnaker)도 쓰지 않는다.
8. **시험판 검수에서 나온 것(12/7 계정 B `core/b/results/20261208/review_rehearsal.json` — 신호 수신기 반영)**:
   - 사건의 **까닭**을 fact에 적는다(예: 보고서 지연이면 회사가 밝힌 사유). 까닭이 빠지면 meaning이 작아지고, 이미 나온 일을 '아직 볼 것'으로 쓰게 된다.
   - 같은 계열은 한 원천 — 시세 풀에 있는 값(`⟦us10y|last|num2⟧` 등)은 카드 토큰으로 다시 찍지 않는다(카드 숫자는 리포트 인용일 때만). 금리·지수 **수준**은 `num2`(부호 붙는 `pct`는 변화율에만).
   - 구간 숫자에는 구간을 적는다(예 '11/26~12/3 6거래일'), 옆 numrow 라벨과 구간이 다르면 라벨에도. 단위(토큰/초·억달러)를 빠뜨리지 않는다. 대상이 확인 안 된 카드 숫자(지수 전체인지 업종인지, 몇 년인지)는 '증권사 추정'으로 낮추고 conf 80 미만.
   - 리포트 `src`·`street`의 url이 없으면(비공개) `title`·`date`를 꼭 넣고 `note:"비공개 리포트"`. 같은 증권사 등급은 리포트 카드의 grade 하나로.
   - `same_as_us`는 결론으로 판단한다 — 우리 핫이슈와 반대 결론이면 false. `contra`는 '초점 차이'가 아니라 판 결론의 반대(가장 센 약세·강세 시각)를 겨눈다.
   - 축 밖 3건은 **서로 다른 실·다른 사건**(같은 FOMC 이야기 둘이면 하나로 합치고 창문을 하나 더 — 계정 B 창문 씨앗 `core/b/results/<날짜>/window_seeds.json`이 있으면 거기서).
   - `pred.check.series`는 `series_map.json`·풀에 있는 것만(없는 티커는 쓰지 않음 — 12/7 시험판 px:SNDK predict fail), `by`는 미국 거래일(주말·휴장일 금지).
   - meaning은 그 항목만의 결론으로 맺는다 — '다음 확인 지점은 …'은 `wrong_if`로 옮기고, '…라는 뜻이다'를 판 전체에서 되풀이하지 않는다. 단일 리포트·다른 시험 환경 근거면 단정 대신 '가설'.

## 3-1. 핫이슈 수와 깊이 (12/8 석스님)
- 1~3위: 화면에 펼쳐 보인다 — 사실 4줄·numrow·의미 두 단락·wrong_if까지 가장 꼼꼼히(재조사도 이 셋에 먼저 쓴다).
- 4위 이하: 제목만 보이고 눌러야 펼친다 — **제목만 읽어도 사건과 방향이 보이게** 쓴다("무엇이 어떻게 됐다 — 뜻" 꼴, 25~40자). 사실 3줄·의미 한 단락.
- 12건을 억지로 채우지 않는다. score 60 미만은 slate가 넣지 않고, 7건에 못 미칠 때만 창문 메모로 채운다.

## 4. 원인 카드 (06:12)
12/9까지는 풍향계 코멘트 예약이 `core/data/why/<미국 날짜>.json`을 대신 쓴다 — 이 예약은 읽기만. 12/10부터 원인 일꾼(work)이 그 파일이 없을 때만 `core/tools/why_targets.py` 대상의 원인 카드를 쓴다(그날 날짜 기사로 확인된 것만 — 확인 못 한 종목은 카드에 넣지 않음(2026-12-10 석스님 "원인도 모르는 상승을 모릅니다라는 글을 읽어야 할 이유가 없어..정보를 주지 못하는 내용은 첨가할 이유가 없어")).

## 5. 모으기·푸시
- 기자 글이 오는 대로 `D/`에 하나씩 커밋·푸시한다(늦어도 쓴 만큼은 잠금에 들어감). 허브 커밋 신원 `hangseokemail-spec`, 올리기 전 `git pull --rebase`.
- 07:40까지 대기판으로 합친다(코드 — 문장을 쓰지 않음):
```
python3 core/brief/tools/brief_select.py assemble --draft D --out H
python3 core/brief/tools/brief_select.py check H
python3 core/brief/tools/numfill.py lint H
```
  `summary`·`meaning`은 비워 둔다(판단·1면 예약의 편집장 몫). assemble은 이미 있는 편집장 칸을 지운 적 없다.
- 07:45 `python3 core/brief/tools/lock.py --pre --date <date>`(시험 모드는 `--date` 없이 `lock.py --pre --src core/brief/rehearsal/<date>` — `--date`를 주면 시험 모드가 꺼져 시험 예측이 실전 판으로 걸리고 검사 결과가 실전 자리 `core/brief/check/`에 쓰인다, 12/7 시험 회차 편지)의 '고칠 것' 중 `front.hot…` 줄을 해당 기자에게 **한 번** 고치게 하고 다시 assemble. 08:05·08:12 서버 검사(`core/brief/check/<date>.json`)도 같은 식으로 08:18까지.

## 5-1. 윤문 — 제미나이가 표현을 검토하고 편집 진행이 판정한다 (07:40~07:58, 2026-12-09부터 · 석스님 12/8 16:52)
석스님: "내용은 클로드가 쓰지만 윤문.. 즉 표현은 제미나이가 한번 검토하게 하고 검토의견 반영해서 최종 글 작성하자" · "표현이 뭘 전달하고자 하는지 좀 애매하고 잘 안 읽혀 … 쉽게 읽히면서도 의미 전달이 잘 될 수 있도록".
1. 07:40 assemble·check가 통과하면 바로:
   `python3 core/brief/tools/polish.py req --id <YYYYMMDD>-gem-polish-front --src D/hot-*.json D/street.json --due 07:58`(시험 모드는 id 끝 `-rehearsal`) → 커밋·푸시. 서버 agent-tasks가 1~2분 안에 제미나이(agy 구독)로 돌린다. 기다리는 동안 lock --pre '고칠 것'을 먼저 본다.
2. `python3 core/brief/tools/polish.py wait --id … --until 07:56` → 끝 코드 0이면 `polish.py show --id …`로 제안을 펼쳐 **하나씩** 판정한다. 기준은 '석스님이 출근길에 한 번 읽고 바로 이해하나'.
   - `accept` — 뜻 그대로이고 더 쉽다. · `adapt` — 방향은 맞지만 뉘앙스·확신 세기·사실이 조금 바뀌었다 → 고친 문장을 `final`에. · `reject` — 사실·숫자·주장 세기를 바꿈, 원문에 없는 정보를 더함, 오히려 길고 흐려짐(까닭을 `note`에).
   - 제미나이가 짚지 않았어도 1~3위 제목·meaning이 여전히 흐리면 `self`로 직접 다듬는다.
3. 판정을 `D/polish-front-decisions.json`([{path, verdict, final, note}])에 쓰고 `polish.py apply --id … --decisions D/polish-front-decisions.json` → 다시 `assemble`·`check`·`numfill.py lint`. apply는 자리표(⟦⟧)·숫자가 한 글자라도 달라진 칸을 막고 원문을 둔다.
4. wait 끝 코드 3(기한 넘음·두 번 실패)이면 기다리지 않는다 — polish.py `GUIDE` 기준으로 1~3위 제목·meaning만 직접 다듬고 `verdict:"self"`로 기록한다. 발행을 늦추지 않는다.
5. 기록 `core/brief/polish/<id>.json`을 커밋한다(받음·고쳐 받음·버림 비율 — 주간 효율화 보고).

## 6. 끝
```
python3 core/tools/runlog.py add brief 의미쓰기 "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …   # 기자마다, 도구가 알려 준 값만
python3 core/tools/runlog.py run brief 의미쓰기 --start HH:MM --end HH:MM [--edition 축소] [--missing N]
```
문제는 `core/signal/hq/inbox/` 편지(무엇·왜·대안).

## 7. 지키기(금지 줄)
- 원문 문장 통째·보유·비중 금지. 리포트는 증권사·제목·한 줄(우리 말)만.
- 안내 문구('준비 중'·'곧 공개'·'업데이트 예정')를 원고 어디에도 쓰지 않는다. 못 쓴 칸은 비우고 lock이 '빠짐'으로 처리한다.
- 코드는 판단 문장을 쓰지 않는다 — slate·assemble·check는 순서·모양·숫자만.
- 확신 80 미만 항목은 `conf`에 그대로 적는다(화면이 '확신 N' 표시).

## 12/7 시험판에서 배운 것 (전략실)
- 숫자 토큰 뒤에 단위(%·%p·bp·원)를 또 쓰지 않는다 — 토큰이 단위까지 넣는다(⟦us10y|last|num2⟧ → "5.02%"). numfill이 겹친 단위를 빼지만 쓰는 쪽이 먼저 지킨다.
- 예측(preds)의 `check.series`는 `core/brief/series_map.json` 별칭이나 풀에 있는 종목만(시험판 SNDK처럼 풀에 없으면 채점이 실패). 모르면 SMH·SOXX·MU 같은 풀 종목으로.
