# 석스 브리프 계약서 (2판, 2026-12-09 — 12/12 14:50 새 형식 덧붙임(12/15 판부터) · 1판 2026-12-07 20:15)

> **2판 2026-12-09 — 모델 셋 폐지**(석스님 12/8 10:06 "모델 3개는 다 빼자", 결정 D-hq-2026-12-08-1): `brief.exposure`·`todo`·`model:` 토큰·`rule` measure·이탈 장부(`deviation.jsonl`)·`checks.exposure_band`를 없앴다. Brief 필수는 `regime`·`by`(+ `by:"의장"`이면 `ifthen` 검사), 판단이 끝내 없을 때의 대체는 `by:"코드판"`(옛 `규칙값`은 읽기만). 옛 대기판에 `exposure`·`todo`가 남아 있으면 `lock.py`가 잠글 때 걷어 내고 경고만 낸다. 금리 예측 계열은 하나로: **예측·채점은 `fred:` 계열(`fred:DGS10` 등), 화면 숫자는 시세 풀 별칭(`us10y`)**.

이 한 장이 석스 브리프·석코노미의 **경로·칸 이름·숫자 토큰·시각·코드 이름의 원본**이다. 근거는 `core/council/2026-12-05-two-papers/runbook/RUNBOOK.md` 1절 판정표 1~20(맨 위 석스님 결정 12/5 10:27이 우선) → `final-v2.md` → S1·S2·S3. **이 계약서와 설계서(S1·S2·S3)가 다르면 이 계약서를 따른다.** 화면(A)·공정(B)·서버(C)는 여기 이름만 쓴다.

> **12/8 12:25 석스님 수정(이 줄이 아래 칸 규칙보다 우선)**: `front.hot`은 **7~12건**(우선순위 순, 화면은 1~3위만 펼침) · `front.street`(증권가 3편)은 **폐지** — 칸이 있어도 화면은 그리지 않고 검사도 묻지 않는다(목표가 숫자 금지만 남음) · `brief.review`(의장 총평)·`brief.seats`·`brief.split`은 **폐지** — Brief는 `regime`·`signals`·`noise`·`ifthen`·`preds`와 코드 칸(바늘·시장 체력·조건판 거리·판단 장부)만. Front 숫자 띠는 화면이 그리는 **숫자 10칸(작은 그래프)**으로 바뀜(`front.ticker`는 있으면 무시). 근거: RUN-front 맨 위·RUN-judge 0-0절.

> **12/12 14:50 석스님 — 12/15(화) 판부터 새 형식(이 줄이 아래 칸 규칙과 계획서 `core/council/2026-12-12-brief-simplify/final.md`보다 우선)**: ① 총평 = `front.meaning.why`(편집장 '오늘의 의미')는 **10% 넘게 줄이지 않는다** — 계획서의 700자 상한은 버림, 지금 길이(최근 판 1,400~2,200자) 유지, 화면이 그 칸만 스크롤. ② 핫이슈는 **원래 긴 글(`fact`·`meaning`·`wrong_if`·`link`·`src`)을 지금처럼 그대로 쓰고**, 기자가 새 칸 둘 `hot[].grid`·`hot[].short`를 더 쓴다(3-1절 — 짧은 상세 목표 500자 안팎·상한 650, 번호를 누르면 원래 글 문단+출처가 열림). ③ `front.debate`(오늘의 논쟁)는 쓰지 않는다 — 반론 기자는 `contra`만. ④ `front.desk_reads.odds`(사건 확률 풀이)는 쓰지 않는다. ⑤ 글로벌 리서치는 Lens에서 빠지고, 편집장이 총평에 필요할 때만 우리 말 2문장 이하(증권사 이름만, 원문 문장·목표가 금지, RUN-judge 1-2절). ⑥ **칸 이름은 바꾸지 않고 더하기만**(자산관리사·석코노미·두뇌 장부가 지금 이름을 읽음) — 겉봉에 `"layout": 2`(2절)를 더해 화면이 새 판임을 안다. 검사는 9절 끝 '새 형식' 줄(12/19까지 경고, 12/20 판부터 '고칠 것').

표기: **필수** = 없으면 `lock.py --pre`가 막음 · 선택 = 없어도 됨(화면은 그 칸을 숨김) · `(판정 N)` = RUNBOOK 1절 N번 줄.

---

## 1. 경로 (판정 1·2·3·4·12·14·18)

| 무엇 | 경로 | 공개 | 쓰는 쪽 → 읽는 쪽 |
|---|---|---|---|
| 공개 판 | 허브 `core/brief/editions/<판>.json` (`<판>` = 발행일 `YYYY-MM-DD`) | 공개 | `release.py` → 화면 `brief/` (첫 화면에 JSON 하나만, 판정 1) |
| 지난 호 목록 | 허브 `core/brief/editions/index.json` | 공개 | `release.py` → 화면 지난 판 목록 |
| 가판대 카드 | 허브 `core/brief/hub.json` | 공개 | `release.py` → hub.js `hub` 어댑터(hub.js 고치지 않음, 판정 4) |
| 대기판(Front) | 허브 `core/brief/hold/<날짜>/front.json` | 비공개 취급(배포 묶음 밖) | 예약 ② 의미 쓰기 → `lock.py` |
| 대기판(Brief) | 허브 `core/brief/hold/<날짜>/brief.json` | 비공개 취급 | 예약 ③ 판단·1면 → `lock.py` (두 예약이 따로 써서 충돌 없음, 판정 2) |
| 초안 | 허브 `core/brief/draft/<날짜>/` (`hot-N.json`·`street.json`·`slate.json`·`research.jsonl`·`r1-<자리>.md`) | 비공개 취급 | 기자·분석가 → 편집 진행·의장 |
| 잠근 판 | 허브 `core/brief/locked/<날짜>.json` | 비공개 취급 | `lock.py --lock` 08:20 → `brief-switch`·`release.py` (판정 3) |
| 검사 결과 | 허브 `core/brief/check/<날짜>-<HHMM>.json` | 비공개 취급 | `lock.py --pre` → 예약 ②③('고칠 것') |
| 보유 암호문 | 허브 `core/brief/vault/<판>.json` = `{v:1,kdf:"PBKDF2-SHA256",iter:250000,salt,iv,ct}` | 공개(암호문만) | `release.py`(서버 비밀값 `BRIEF_LOCK_PASS`) → 화면 lock.js (판정 3) |
| 보유 평문 | **seoks-ledger** `brief/lock/<판>.json` | 비공개 | 판단 사슬 → `release.py` (허브에 평문 금지) |
| 시험 모드 | 허브 `core/brief/rehearsal/ON` = `{"until":"2026-12-08T03:45","ed":"2026-12-08","asof":"2026-12-04"}`(ed·asof 선택 — 없으면 다음 발행일·그 시각에 종가 난 마지막 미국 거래일) | — | 본부 → `today.py` (until 지나거나 그날 03:45 KST 지나면 무시, 판정 18) |
| 시험 산출 | 허브 `core/brief/rehearsal/<판>/` (front·brief·locked·edition 사본) | 비공개 취급 | 시험 모드의 모든 단계(공개·outcomes·deviation 안 건드림) |
| 전환 기록 | 허브 `core/brief/switch.json` = `{ed,at,merged:bool,commit,reason}` | 비공개 취급 | `brief-switch` 08:22 → 되돌리기(`git revert <commit>`) |
| 숫자 지도 | 허브 `core/brief/series_map.json` | 공개 | 본부·B → `numfill.py` (S3 6절 원천 표를 옮김, 판정 7) |
| 리포트 입력 | **seoks-ledger** `digest/queue/<발행일>-reports.json`, 없으면 `digest/queue/latest.json` | 비공개 | pick(S3 F7) → 저녁 소화 18:50 (판정 14) |
| 정리층 | **seoks-ledger** `digest/clean/<날짜>-am/chunk-N.jsonl` + `clean.done` | 비공개 | `brief-clean` → 아침 소화 |
| 소화 결과 | **seoks-ledger** `digest/day/<날짜>/am.json`·`pm.json`·`gist.json` (사본 `digest/inbox/`) | 비공개 | 소화 → 의미 쓰기·판단·석코노미 |
| 코드판 요지 | **seoks-ledger** `digest/out/<날짜>-am.json` | 비공개 | digest-build 05:42 → gist 없을 때 의미 쓰기 |
| 석코노미 공개 | 허브 `core/seokonomy/issues/<토>.json` + `core/seokonomy/issues/index.json` | 공개 | `seokonomy-release` 일 06:57(12/12 석스님 결정 — 일 07:00 발행, 시각 원본은 RUN-weekly 시각표) → 화면 `seokonomy/`·가판대 `index` 어댑터 (판정 12) |
| 석코노미 대기 | 허브 `core/seokonomy/hold/<토>/seokonomy.json` | 비공개 취급 | 예약 ④(1차 토 11:00)·A ⑥(2차 일 06:30) → `seokonomy-lock` 일 06:50 |
| 석코노미 v2.1 코드 묶음(12/13 재기획·Astra 반영 — 2호부터) | 허브 `core/seokonomy/week/<토>-pool.json`(주간 합산 아홉 칸·깊이 주제 후보 셋, `core/seokonomy/tools/week_pool.py`) · `core/seokonomy/next/<토>.json`·`next/log.jsonl`(다음 대장 2판 — 상태 넷·`cards` 최대 3장(호의 `next.cands`는 이것 그대로)·`table` 선정/제외 사유·첫 진입 장부·2·4·8·12주 체크, `next_scan.py`) · `core/seokonomy/premises.json`(전제 12 — 12/13 1호 v2.1 판에서 이름·지표·문턱·기준 토큰을 뽑아 만듦, 문턱 바꾸기는 전략실 결정) · `core/seokonomy/inner/<토>.json`(이야기 지도·보는 눈·규칙 후보 — 지면에 안 나감, 동결 기간 그림자. 서버 seokonomy-week 토 본판이 실·순위 그림자를 쓰고 글 칸은 B가 채움) | 공개(숫자·회사 이름·요지만 — 비공개 몫은 seoks-ledger `seokonomy/pool/`) | 서버 토 07:00 `seokonomy-pool`(새 — 편입·켜기는 전략실) → 예약 ④가 읽음 |

- '비공개 취급' = 허브 안이지만 배포 묶음·가판대가 읽지 않는 곳. 보유·계좌·비중 숫자는 여기에도 쓰지 않는다(그건 seoks-ledger만).
- 옛 S2 경로 `brief/data/editions/…`·`core/brief/lock/…`·`core/brief/weekly/…`는 **쓰지 않는다**.
- 코드 자리: 공정 코드는 `core/brief/tools/`(예: `core/brief/tools/today.py`). 지시문의 `core/brief/today.py`는 `core/brief/tools/today.py`로 읽는다.

## 2. 공개 판 겉봉 (S1 살림, 판정 5)

```json
{"v":1, "edition":"2026-12-08", "no":1, "asof":"2026-12-07",
 "state":"published", "published_at":"2026-12-08T08:30+09:00", "late":false,
 "rehearsal":false, "sample":false,
 "revisions":[{"at":"09:12","what":"핫이슈 3 숫자 고침"}],
 "nums":{"n1":{"v":6870.4,"unit":"pt","asof":"2026-12-04","src":"야후(시세 풀)"}},
 "checks":{"nums":"ok","bare":0,"missing":0,"banned":0,"off_axis":3,"street_diff":1,"fringe":5,"blind":true,"ifthen":"ok","predict":"ok","preds_n":4,"card_repeat":0},
 "front":{…3절…}, "brief":{…4절…}}
```
| 칸 | 필수 | 뜻 |
|---|---|---|
| `v` | 필수 | 겉봉 판 번호(지금 1 — 계약 2판에도 겉봉 모양은 같음) |
| `layout` | 12/15 판부터 | 화면 배치 번호 — `2` = 탭마다 한 쪽·핫이슈 격자(`grid`)·짧은 상세(`short`)·총평 칸 스크롤(12/12 석스님). **`lock.py`가 잠글 때 넣는다**(쓰는 쪽은 안 씀). 없으면(12/12까지 옛 판) 옛 배치. 첫 판 날 배치·필수 칸이 안 풀리면 전략실이 `core/brief/balance.json`에 `{"layout": 1}`을 넣어 그날 판을 옛 화면으로(계획서 11절 — 넣은 그날만, 다음 판 전에 지움). 새 칸이 빠진 건은 `layout: 2`여도 화면이 옛 칸으로 그린다 |
| `edition` | 필수 | 발행일 KST |
| `no` | 필수 | 호수 = `editions/index.json` 길이 + 1 (`release.py`가 매김) |
| `asof` | 필수 | 숫자 기준 미국 거래일(`today.py`의 asof). 시험 판 2026-12-04, 1호 2026-12-07 (판정 17) |
| `state` | 필수 | `draft·hold·locked·published·revised` |
| `published_at` | 필수(공개 때) | 실제 공개 시각. **12/8 창간호만** 08:30보다 늦을 수 있고 그때 `late:true` → 화면 머리에 "HH:MM 공개" |
| `revisions[]` | 필수(빈 배열 가능) | `lock.py --revise`가 덧붙임 → 화면 '수정판 HH:MM' 칩 |
| `nums{}` | 필수 | `{{nN}}` → `{v,unit,asof,src}` (6절). 화면은 이것만 읽어 숫자를 그림 |
| `checks{}` | 필수 | `lock.py`가 채움(9절). 화면은 표시하지 않아도 됨 |
| `rehearsal`·`sample` | 선택 | 시험 판이면 true → 화면 머리 띠 '시험 판' |

**대기판과 잠근 판의 차이(한 모양, 상태만 다름)**
| | 대기판 `hold/…`(state `hold`) | 잠근 판 `locked/…`(state `locked`) → 공개 판(state `published`) |
|---|---|---|
| 숫자 | 글 속 `⟦…⟧` 토큰, `nums:{}` | `{{nN}}` + `nums.nN` |
| `no` | 0(모름) | `release.py`가 매김 |
| `ifthen[].value` | 숫자(손 숫자 허용 — 이 칸만) | 그대로 |
| `street[].target_chg_pct` | 카드 토큰 `⟦card:<id>#n1|…|pct1⟧` 또는 null | `{{nN}}` 또는 null |
| `checks` | `{}` | `lock.py`가 채움 |
| `_시험판` | 시험 판에만 있는 설명 칸(화면은 무시, `sample:true`면 '시험 판' 띠) | — |
화면(A)은 시험 판을 그릴 때 **로컬 흉내 numfill**(토큰을 `{{nN}}`로 바꾸고 `nums.nN={v:"—"}`)로 잠근 판 모양을 만들어 쓴다 — 진짜 값은 B의 `numfill.py`가 넣는다.

## 3. Front 원고 칸 (S2 이름, 판정 5·9)

`front` 필수: `summary`·`meaning`·`hot`(7~12)·`contra`. 선택: `ticker`·`calendar`·`preds`·`street`(12/8 폐지 — 있어도 무시) + 2판 선택 칸 넷 `debate`·`cal_look`·`desk_reads`·`earn`(아래 표 끝).

| 칸 | 필수 | 모양·규칙 |
|---|---|---|
| `summary` | 필수 | 가판대 카드 한 문장(한다체, 말줄임표 금지, 제목 되풀이 금지). `hub.json.summary`로 감 |
| `meaning.line` | 필수 | 오늘을 한 문장으로 규정(1면 제목) |
| `meaning.why` | 필수 | 왜 — 화면 이름 **'총평'**(12/15 판부터). 첫 문단 = 오늘 판단 + 어제 판에서 바뀐 점, 마지막 줄 = 내일 갈림길(12/13 결정 13번, RUN-judge 맨 위 상자 2). 길이는 지금처럼(최근 판 1,400~2,200자), **최근 5판 중앙값의 90% 아래로 줄이지 않는다**(검사 경고, 12/12 14:50 — 700자 상한 없음). 문단은 `\n\n`. 글로벌 리서치는 필요할 때만 2문장 이하(위 ⑤) |
| `meaning.lead` | 필수(12/15 판부터) | `{text, talk}` — 대장 업종 글(RUN-judge 1-1절). 숫자·순위·대장주 행동은 코드 `core/brief/tools/lead_sector.py` → 판 `snap.lead`(잠글 때 찍음) |
| ~~`meaning.axes`~~ | 12/12 폐지 | 옛 판(12/12까지)만 `{ai,semi,cyber}` — 화면은 `lead`가 없을 때만 그린다 |
| `meaning.fork` | 필수 | 내일 갈림길 `{text,pid}` — `pid`는 `preds[]`의 예측 id. **12/15 판부터 `pid` 필수**(비면 잠금 막음 — 12/13 W50 확정 3, rules_by_date `fork_pid`) |
| `meaning.stance` | 필수 | `bull·bear·neutral` (반대 리포트 고르기 기준) |
| `meaning.basis` | 선택(12/15 판부터 권장) | 총평이 기댄 핫이슈 카드 id 목록(3~5개) — 07:40 `judge_diff.py diff`가 이 기사만 견주고(결정 15번), 화면 '근거 N위 ›' 링크의 보조 근거(결정 14번). 화면에 글로 나오지 않음 |
| `hot[]` | 필수, 7~12건(12/8 12:25 — 우선순위 순, 몇 건은 rules_by_date `hot_score` 60↑ 장 수; 12/13 W50 정리로 옛 '정확히 8' 고침) | 아래 표 |
| `street[]` | **폐지(12/8 12:25)** — 선택, 있어도 화면·검사 무시(checks.street_check는 없어도 통과). 옛 모양: 3편 | `{broker,title,url,grade,thesis,view,target_dir,target_chg_pct,same_as_us,card}` — `view`·`target_dir`는 `up·keep·down·new·none`, **목표가 숫자 금지**(방향·변화율만, 판정 9), `same_as_us:false` 1편 이상(없으면 `contra_none:"반대 시각 없음(후보 0)"`) |
| `contra` | 필수 | `{text,would_show,target}` — 가장 강한 반론 한 단락 + '맞으려면 보여야 할 것'(`would_show`) + 반박 대상(`target` = `meaning`·`hot:N`) |
| `ticker` | 선택 | 숫자 띠 `[{label,tok}]` (기본 S&P500·나스닥100·미10년·VIX·원/달러) |
| `calendar` | 선택 | `[{date,time,what}]` (코드) |
| `preds` | 선택(있으면 검사) | 7절 예측 줄 배열. Front에서 쓴 것 |
| `debate` | 선택(2판) — **12/15 판부터 쓰지 않음** | 오늘의 논쟁 `{q, sides[{who,claim}]}`. 12/15 판부터 반론 기자는 `contra`만 쓰고, 이 칸이 있으면 검사가 경고·화면은 그리지 않음(옛 판은 그대로 읽음) |
| `cal_look` | 선택(2판) | 7일 큰 일정 한 줄씩 `{<키>: "무엇을 볼지"}` — 키는 `core/series/event_odds.json` events id(`fomc_next`·`cpi_mom_next`…) 또는 실적 티커(`AVGO`…) |
| `desk_reads` | 선택(2판) | Desk 숫자의 뜻 한 줄 `{us10y·dxy·spx·ndx·kospi·wti·gold·copper: "…"}` — 손 숫자 없이(VIX·하이일드는 Wind 몫). **`odds`(사건 확률 풀이)는 12/15 판부터 쓰지 않음**(있으면 검사 경고) |
| `earn` | 선택(2판) | 실적·어닝콜 한 줄 `[{sym,line}]` — 화면 Front '실적·어닝콜' 표(코드, `brief/desk.js`) 아래에 붙음. 재료는 허브 `radar/handoff.json`(실적 레이더 어닝콜 묶음, 12/11 — RUN-front ⑪) |

**`hot[i]`**
| 칸 | 필수 | 규칙 |
|---|---|---|
| `rank` | 필수 | 1~8 |
| `title` | 필수 | 제목 |
| `axis` | 필수 | `[]` 또는 `ai·semi·cyber` 중. **`[]`(축 밖)이 3건 이상** |
| `off_axis` | 필수 | `axis==[]`이면 true. 축 밖이면 `window` 필수 |
| `window` | 선택 | 창문 8: `macro·policy·geo·energy·consumer·bio·china·eujp` |
| `thr` | 선택 | 실 id(`core/data/threads.json`) 또는 `new:…` |
| `fact` | 필수 | **3~4줄 배열**. 숫자는 모두 토큰(6절). 손 숫자 0 |
| `numrow` | 필수 | 숫자 표 한 줄 `[{label,tok}]` 2~4칸 |
| `meaning` | 필수 | 이면의 의미. **글자 수 > `fact` 합 글자 수**(토큰은 6자로 셈) |
| `link` | 필수 | 세 축·실 연결 한두 문장 |
| `wrong_if` | 필수 | 이 해석이 틀리려면 |
| `src` | 필수 | `[{name,url,grade}]` 1개 이상 |
| `cards` | 선택 | 근거 카드 `event_id[]` |
| `conf` | **필수(12/9 14:20 ⑥)** | 0~100 = 이 해석이 맞을 확률. 빠지면 검사 실패. 80 미만이면 화면에 '확신 N' |
| `lead` | 선택(12/9) | 제목 주인공 티커 — 없으면 코드가 제목의 첫 회사 이름으로 정함(`rules.lead_of`). 한 판에 같은 주인공 둘 = 실패 |
| `sector` | 선택(12/9) | 축 밖 섹터 `에너지·소비·헬스케어·금융·산업·정책·기타` — 없으면 코드가 글·회사 표·창문으로 정함 |
| `follow` | 선택(12/9) | 지난 판 사건의 후속이면 true(또는 제목에 '후속') — 새 카드(새 사실)가 있을 때만 |
| `ask` | 선택(12/10) | 석스님 지정 꼭지면 true(재료 `core/brief/asks/<판>.json` — `{ed,cards[],asks[{id,who,card,axis,titles,hot,concerns,editor}]}`, 만드는 코드 `core/radar/tenq_cards.py --ask`). 파일이 있는데 그 카드가 핫이슈에 없으면 `brief_select.py check` 실패 |
| `by` | 선택 | 쓴 자리(`축-ai`·`창문-1`…) |
| `research` | 선택 | 재조사 횟수(항목당 3회 상한) |
| `grid` | **12/15 판부터**(빠지면 12/19까지 경고·12/20부터 '고칠 것') | 격자 칸 — 3-1절 |
| `short` | **12/15 판부터**(같음) | 짧은 상세 — 3-1절 |

## 3-1. 핫이슈 새 칸 `grid`·`short` (12/12 14:50 석스님, 12/15 판부터)

원래 칸(`title`·`fact`·`numrow`·`meaning`·`link`·`wrong_if`·`src`·`conf`…)은 **그대로 같은 길이로** 쓴다 — 화면이 번호를 누르면 그 문단을 '원문'으로 보여 주고, 채점·자산관리사·석코노미가 그 칸을 읽는다. `grid`·`short`는 **그 원래 글에서 뽑아 줄여 쓰는 칸**이다(새 사실·새 숫자·새 출처 없음). 처음부터 짧게 쓴다(긴 글을 잘라 붙이지 않음 — 말줄임표 금지).

**`hot[i].grid`** = 격자 한 칸
| 칸 | 상한 | 규칙 |
|---|---|---|
| `title` | 30자 | 격자 제목, 두 줄 안. '무엇이 어떻게 됐다' 꼴 |
| `big` | — | 큰 숫자 **자리 하나만**(쓰는 글 `⟦…⟧`, 잠근 판 `{{nN}}` — 글·단위 없이). 그 건 원래 글(`fact`·`meaning`·`wrong_if`·`link`)이나 `numrow`에 있는 **같은 토큰**(measure·fmt까지 같게 → 잠글 때 같은 nN). **8칸끼리 겹치지 않게** |
| `big_label` | 24자 | 큰 숫자 이름(+관측일), 예 '1월 인상 확률(금리 선물, 12/10)' |
| `one` | 130자(2~3줄, 12/12 15:54 석스님) | 핵심 — 한 문장보다 조금 더 |
| `dir` | — | `up`·`down`·`mix`·`flat` — 큰 숫자가 가리키는 방향. 변화 계열(`d1`·`d5`·`d20`·`ytd`)이면 잠글 때 값의 부호와 맞춰 본다(오르면 나쁜 지표의 색은 화면 몫) |

**`hot[i].short`** = 누르면 겹쳐 뜨는 짧은 상세(합 **목표 500~700자, 상한 750자**(12/12 15:54 석스님 2차) — 토큰은 6자로 셈)
| 칸 | 상한 | 규칙 |
|---|---|---|
| `core` | 90자 | '그래서 무엇이 달라졌나' 한 문장(화면 굵게) |
| `lines[]` | 2~3개, 줄마다 `t` 150자 | `{t, ref}` — 줄마다 숫자 하나 + 그래서 무슨 뜻. 화면이 ①②③ 번호를 단다 |
| `caution` | `t` 120자 | `{t, ref}` — 가장 센 반대 근거·주의 한 줄 |
| `next` | `t` 150자 | `{t, ref}` — 날짜 + 무엇이 나오면 이 해석이 틀리나 |

- `ref` = `{p, s}` — 번호를 누르면 열릴 원문 자리. `p` = `"fact:i"`(fact 배열 i번째) · `"meaning:i"`(meaning을 빈 줄로 나눈 i번째 문단) · `"wrong_if"` · `"link"` 중 하나 또는 그 목록, **i는 0부터**(화면 `brief/hot.js` paraOf와 같음). 번호 없는 `"fact"`·`"meaning"`은 칸 전체. `s` = 그 건 `src[]`의 자리 번호 목록(0부터) — `fact`를 가리키는 `lines` 줄은 1개 이상, 우리 해석(`meaning`·`link`·`wrong_if`)을 가리키는 줄과 `caution`·`next`는 빈 목록 허용.
- **숫자는 그 건 원래 글(`fact`·`meaning`·`wrong_if`·`link`)에 쓴 토큰만** — 같은 글자 그대로 옮긴다(쓰는 글 단계는 `⟦…⟧`, 잠근 판은 numfill이 같은 토큰을 같은 `{{nN}}`로 바꿈, 6절). 손 숫자는 다른 글 칸과 같이 실패.
- 출처 이름·날짜를 줄 끝에 손으로 붙이지 않는다 — 화면이 `ref.s`로 '매체' 목록을 연다. 날짜는 글 안에 써도 된다(`12/10`).

예(쓰는 글 단계, 토큰 이름은 보기):
```json
"grid": {"title": "비둘기 굴스비도 인상 지지, 1월 인상이 기본값으로", "big": "⟦card:cl:fedodds#1⟧",
         "big_label": "1월 인상 확률(금리 선물)", "one": "1월 추가 인상이 '할 수도'에서 '기본값'으로 기울었다.", "dir": "up"},
"short": {"core": "물가는 예상대로였지만 1월 추가 인상은 '안 할 까닭을 찾아야 하는' 쪽으로 기울었다.",
          "lines": [{"t": "금리 선물로 본 1월 인상 확률이 CPI 뒤 ⟦card:cl:fedodds#1⟧가 됐다. 시장은 인상을 기본으로 놓았다.", "ref": {"p": "fact:0", "s": [0]}},
                    {"t": "근원 서비스 물가가 11월 ⟦card:cl:cpi11#2⟧ 올라 넉 달째 높았다. 기름값이 내려도 잘 꺾이지 않는다.", "ref": {"p": ["fact:1", "meaning:1"], "s": [1]}},
                    {"t": "비둘기로 꼽히던 굴스비 총재가 인상 지지로 돌아섰다. 내년에 표를 던지는 위원이다.", "ref": {"p": "fact:2", "s": [2]}}],
          "caution": {"t": "상품 물가가 내년 1분기에 꺾인다고 보고 인상을 3월로 잡는 증권사도 있다.", "ref": {"p": "meaning:2", "s": [3]}},
          "next": {"t": "1월 중순 12월 CPI에서 근원 서비스 오름폭이 뚜렷이 낮고 10년물이 ⟦us10y|last|num2⟧ 아래면 이 해석은 틀린다.", "ref": {"p": "wrong_if", "s": []}}}
```

## 4. Brief 원고 칸 (S2 이름, 판정 6)

`brief` 필수: `regime`·`by`. 의장 판(`by:"의장"`)이면 `ifthen`도 검사(fix 등급 — 08:30을 막지 않음). 선택: `signals`·`noise`·`review`(12/8 12:25 폐지 — 있으면 모양만)·`yesterday`·`seats`·`split`(폐지 — 있어도 무시)·`fallback`·`preds`·`locked_seat`. **폐지(2판)**: `exposure`·`todo`.

| 칸 | 필수 | 모양·규칙 |
|---|---|---|
| `regime` | 필수 | `{name,pctile,why}` — `pctile`은 토큰 또는 null |
| `signals[]` | 선택 | `[{what,why}]` 3개 — 신호는 왜 중요한가 |
| `noise[]` | 선택 | `[{what,why}]` 2~3개 — 소음은 왜 흘려도 되나 |
| `ifthen[]` | 의장 판이면 검사(fix) | `[{kind,series,op,value,by,if,then}]` 4~6줄(3줄 미만 fix) — `kind`는 `watch`·`falsify`(**falsify 2줄 이상**, 아니면 fix), `series` ∈ `spx·ndx·vix·us10y·hy·dxy·wti·gold·kospi`, `op` ∈ `>= <= > <`, `value` 숫자, `by` 미국 거래일 `YYYY-MM-DD` — 어긋나면 fix. `then`에 매수·매도·비중 낱말은 금지어(`banned`, fix). 문턱은 지금 값에서 1년 변동 폭 안쪽. 화면(`brief/desk.js`)이 매일 거리·발동을 잰다 |
| `review` | 선택(폐지 12/8 12:25) | `{title, parts[{h, body[]}]}` — 있으면 비었을 때 fix, 합계 2,200자 넘으면 warn |
| `yesterday` | 선택 | 어제 판단 성적 `{text,hit,n}` (코드) |
| `seats` | 선택 | 분석가 자리 요약 `[{seat:"A·B·C",line}]` |
| `by` | 필수 | `의장` · `편집장 대체` · `코드판`(판단 빠짐 — 옛 판의 `규칙값`도 읽음) |
| `fallback` | 선택 | 대체판이면 true. `by:"코드판"`이면 문장 칸은 비우고 화면이 '판단 빠짐' 표기(코드는 문장을 쓰지 않음) |
| `preds` | 선택(있으면 검사) | 7절 예측 줄. 판 전체(front+brief) 하루 5건 이하 — 6건 넘으면 warn |
| `locked_seat` | 선택 | 보유 잠금 칸 자리표시 `{vault:"core/brief/vault/<판>.json"}`. **서버에 `BRIEF_LOCK_PASS`가 들어가기 전엔 칸 자체를 넣지 않는다.** 화면은 이 칸이 없으면 아무것도 그리지 않는다(안내 문구 없음) |

## 5. 시각표 (화~토 KST, 판정 11·14·15·20)

| 시각 | 무엇 | 누가 | 쓰는 곳 |
|---|---|---|---|
| 03:40 | 수집(nd-collect 등) → `brief-clean` | 서버 | `digest/clean/…/clean.done` |
| 04:50 | 아침 소화(사건 카드·요지·변방 5) | 예약 ① 「석스 소화」 `50 4,18 * * 1-6` | `digest/day/<날짜>/am.json·gist.json` |
| 05:40 | 의미 쓰기(기자 6) | 예약 ② `40 5 * * 2-6` | `draft/<날짜>/` → `hold/<날짜>/front.json` 07:40 |
| 06:57 | 판단·1면(편집장·분석가 3·의장) | 예약 ③ `57 6 * * 2-6` | `hold/<날짜>/brief.json` 08:05, front.meaning |
| 08:05 · 08:12 | `brief-precheck` = `lock.py --pre` | 서버 | `check/<날짜>-0805.json` |
| **08:20** | `brief-lock` = `lock.py --lock` (합침·옛 칸 걷기·numfill·예측 등록) | 서버 | `locked/<날짜>.json` |
| 08:22~12:10 | `brief-switch` — **12/8 한정**, `locked/2026-12-08.json`이 있고 `checks` 통과면 그 즉시 `wip/brief-switch` 합침. 아니면 기다림(옛 Bridge 공개는 12/7 21:04 폐지, `bridge-release`는 main에서 끔) | 서버 | `switch.json` |
| 08:27 | `brief-release` = `release.py` | 서버 | `editions/<판>.json`·`index.json`·`hub.json`·`vault/` |
| **08:30** | 공개(배포 정시 창 08:25~08:35) | 서버 deploy-site | — |
| 08:47·11:57·21:27·23:47 | `core-reports` (판정 15, 08:07→08:47) | 서버 | 리포트 원문 |
| 18:50 (월~금) | 저녁 소화(리포트 A 5·B 15·블로그 20, 금요일은 주간 실 초안) | 예약 ① | `digest/day/<다음 발행일>/pm.json` |
| 토 07:00 | `seokonomy-pool` — `week_pool.py` 주간 합산·깊이 후보 셋 + `next_scan.py`(2판) 후보 상태(12/13 재기획, 2호부터 · 서버 편입·켜기는 전략실) | 서버 |
| 토 08:32 → 08:35~11:00 → 일 05:00~06:30 → 06:50 → 06:57 → **일 07:00** | week 묶음 → 1차(예약 ④ `35 8 * * 6`) → 2차(A ⑥) → `seokonomy-lock` → `seokonomy-release` → 공개(시각 원본은 RUN-weekly 시각표) | 서버·예약 | `core/seokonomy/…` |

- **12/8 창간호만** 늦어도 된다(마감 12:00 — 12/7 21:05, `brief-lock-deadline`이 Front 원고가 없어도 코드 칸 + 코드판으로 반드시 잠금): 다 고친 뒤 공개하고 `published_at`·`late:true`. 12/9부터 08:30 고정. 12/8에는 옛 Bridge 08:27 대체 공개를 쓰지 않는다(석스님 결정 1).
- 12/8 1호용 리포트 카드: 12/8 00:10 소화를 **실전 pm 한 번**(A 2·B 5)으로 → `digest/day/2026-12-08/pm.json` (판정 20).
- 판단이 08:10까지 없으면 편집장 대체(`by:"편집장 대체"`), 그래도 없으면 `lock.py`가 빈 국면 칸만(`by:"코드판"`, 문장 없음).

## 6. 숫자 토큰 (판정 7)

**쓰는 글(초안·대기판)** — `⟦series|measure|fmt⟧`
- `series`: `px:<티커>`(시세 풀 종가, 예 `px:^GSPC` `px:NVDA` `px:KRW=X`) · `fred:<id>` · `ecos:<id>` · `json:<core/series 파일 이름>#<키 경로>`(점 경로 `board.wti.value`는 hist로 전체 measure, 이력 없는 칸은 `last`만이고 기준일 뒤 값이면 빠짐) · `card:<event_id>#<n>` 또는 `card:<event_id>|nN|fmt`(카드 nums의 n번째 — **1부터**, 원문 숫자) · `card:<event_id>|target_chg_pct|pct1`(report 칸). registry 등록 원천(예 `dram:`) 중 값이 서버 전용인 것은 거절(B 12/7). 별칭은 `series_map.json`의 키(예 `spx`→`px:^GSPC`)로 써도 된다.
- `measure`: `last`(값) · `d1`(전일 대비) · `d5` · `d20` · `ytd` · `pctile1y` · `date`(기준일) · 카드는 생략 가능. (`model:` 계열·`rule` measure는 2판에서 폐지 — 만나면 '모델 셋 폐지(12/8)'로 거절)
- `fmt`: `num0` · `num1` · `num2` · `pct1` · `pct2`(부호 붙임) · `bp`(금리 차 bp) · `usd` · `krw` · `date`(M/D).
- 예: `S&P500은 ⟦px:^GSPC|last|num1⟧로 ⟦px:^GSPC|d1|pct1⟧ 움직였다.` · `미 10년물 ⟦fred:DGS10|last|num2⟧%(⟦fred:DGS10|d1|bp⟧)`.

**잠근 판(08:20 numfill 뒤)** — 글 속 토큰을 등장 순서대로 `{{n1}}` `{{n2}}`…로 바꾸고 겉봉 `nums.nN = {v, unit, asof, src}`를 채운다(같은 토큰은 같은 nN). 화면은 `{{nN}}` + `nums`만 안다(S1 방식). 선택 칸: `nums.nN.tok`(원 토큰, 감사용)·`fmt`·`d`(표시 문자열).
- 못 찾은 토큰 → 글에 `[숫자 빠짐]`, `checks.missing` +1. **사실 칸(`hot[].fact`·`numrow`)에 하나라도 있으면 lock 실패**(대체: 그 줄을 빼고 '빠짐' 표기는 편집 진행이 08:18까지).
- 풀만 읽는다(`prices.get_daily(allow_fetch=False)`·`ledger.get_series(asof)`). 기준일이 `asof`보다 하루 넘게 밀리면 `nums.nN.stale:true` → 화면 '지난 값'.

**손 숫자 판별(`numfill.bare_numbers`)** — 토큰 밖 숫자를 찾는다.
- 거부 대상: 숫자 + `% %p bp $ 달러 원 억 조 만 배 pt 포인트`, 소수점 숫자, 천 단위 쉼표 숫자, 허용 목록에 없는 맨 숫자 2자리 이상.
- 허용 목록(숫자로 치지 않음): 날짜(`12/4` `12월 4일` `2026-12-04` `4일`·`5월`·`2026년`·`3분기`·`Q3`·`1H26`·`FY26`) · 시각(`08:30` `9시`) · 서수·호수(`제1호` `1호` `3번째` `8건` `3편` `5건` `둘째`) · 만기·기간 이름(`2년물` `10년물` `30년물` `13주물` `3년` `13주` `52주` `200일선` `50일선` `100일`) · 모델·제품·코드 이름(`H100` `B200` `HBM3E` `GPT-5` `S&P500` `S&P 500` `나스닥100` `러셀2000` `10-K` `13F` `Q4` `401k` `5G` `3nm` `2nm` `M7`) · 티커 · 인용 부호 안 고유명 · 축·실 id.
- **사실 칸에서 1개라도 → 실패**, 의미·반론·Brief 문장 칸 → 경고(`checks.bare`).
- 목표가·비중·보유 수량 숫자는 토큰으로도 쓰지 않는다(금지어 검사).

## 7. 예측 줄 (S2 1-4 그대로)

```json
{"kind":"predict","id":"P-brief-2026-12-08-1","ed":"2026-12-08","area":"brief-front|brief|seokonomy|explore","seat":"의장","claim":"…",
 "axis":"semi","thread":"memory-cycle","horizon":"1d|1w|4w|8w|13w","confidence":0.62,
 "check":{"series":"px:MU","op":">=","value":0,"by":"2026-12-15","measure":"rel","ref":"2026-12-07","vs":"px:SOXX"},
 "base":{"persist":true,"clim":0.53,"clim_n":750}}
```
- **앞보기 상한(12/9 석스님, final.md 10절)**: `check.by`는 판 날짜에서 3개월(92일) 안 — 넘으면 `predict.py check`가 거절. 기본은 2개월(`8w`). outcomes에 이미 있는 3개월 넘는 줄은 `fusion_score.py`가 '참고'로 표시하고 신뢰도 계산에서 뺀다.
필수 `id·ed·area·seat·claim·horizon·confidence·check{series,op,value,by}`. `base`는 `predict.py check`가 넣음(선택). **금리 예측은 `fred:` 계열(`fred:DGS10`·`fred:DGS2`)로 걸고 채점한다**(화면 숫자는 시세 풀 `us10y` — 두 원천이 하루 어긋날 수 있어 예측·채점은 하나로, 2판). 이미 참(`base.persist:true`)이거나 확신이 평소 확률(`base.clim`)과 10%p 안쪽이면 warn. 풀에 없는 series는 거절. 시험 모드는 `area` 앞에 `rehearsal:`를 붙이고 outcomes에 넣지 않음.

## 8. 카드 (digest 카드 확장, 판정 8)

**공통 칸(S2)** — `event_id·type(event|report|blog|fringe|gist)·cls·claim·nums[]·syms·inds·axis·thr·window·conf(0~100)·score·stance(bull|bear|neutral)·src[{name,url,grade,src_key}]·members·valid_until·by`.
- `nums[i]` = `{v,u,what,date,src,page}` — `page`만 S3에서 더함(선택).
- 새 칸은 모두 기본값이 있는 선택 칸(옛 사슬 안 깨짐).
- 선택 칸 `backfill:true` = 밀린 몫 메움 카드 — 하루 상한(event 60·report A 5·B 15·blog 20·fringe 5)에 걸리지도 셈에 들지도 않는다. 옛 표시 `by`에 '자료 채우기'도 같게 본다(선생님 2026-12-07 '대안1', `digest._is_backfill`).

**`report{}` 안(S3 칸)** — `rid·grade(A|B)·broker·analyst·title·date·pages·thesis·evidence[]·view{rating,target,estimate}·target_chg_pct·vs_consensus·risks[]·read(full|abstract)·url·drive`.
- `view.*` 값 = `up·keep·down·new·none`. `target_chg_pct`는 숫자(공개엔 이것과 방향만). `tp_from·tp_to`(목표가 숫자)는 **비공개 카드에만**, 공개 판·화면에는 싣지 않는다.

## 9. 편협 방지 검사 (`lock.py --pre` / `select.py check`)

| 검사 | 통과 조건 | `checks` 칸 |
|---|---|---|
| 축 밖 | `hot` 8건 중 `axis==[]` ≥ `balance.min_off`(기본 3) | `off_axis` |
| 반대로 보면 | `contra.text`·`contra.would_show` 둘 다 비어 있지 않음 | `contra` |
| 변방 | 소화 `gist.fringe` 5건이 있고 분석가 C 자리 메모가 있음(`brief.seats`에 C) | `fringe` |
| 블라인드 | Front 기자 입력(`draft/<날짜>/` 지시)에 보유·모델 포트 없음 — Front 원고에 `exposure`·보유 낱말 0 | `blind` |
| 반대 리포트 | `street`에 `same_as_us:false` ≥ 1, 후보 0이면 `contra_none` 문구만 허용 | `street_diff` |
| 조건판 | 의장 판 `ifthen` 3줄 이상·falsify 2줄 이상·줄 모양(series·op·value·by)·`then` 행동 낱말 0 — 모두 fix(2판) | `ifthen` |
| 총평 | `review`가 있으면 비지 않음(fix)·2,200자 안(warn) | — |
| 예측 수 | 판 전체 6건 넘으면 warn('하루 5건 이하'), persist·평소 확률 10%p 안쪽 warn | `preds_n` |
| 같은 이야기 | 같은 카드 id(`⟦card:…⟧`·`cards`)가 4칸 넘게 인용되면 warn | `card_repeat` |
| fred 지난 값 | `lock.py --pre`: `fred:DGS2·DFF·DGS10`이 기준일 전날까지 장부에 없으면 warn + 서버 `feed-macro` 한 번 더(실행기 큐) | `fred_late` |
| 숫자 | 사실 칸 손 숫자 0·`[숫자 빠짐]` 0. **12/9 수치 코드화: 화면 글 칸 어디든(의미·반론·Brief 글 포함) 손 숫자·못 채운 숫자 = 실패**(날짜·순위·서수·기간·제품·10-Q는 뺌), 잠금에서 `balance.json` `nums_at_lock:'warn'`이면 사실 칸 밖만 경고 — `checks.hand_numbers`·`nums_at_lock`. 늦은 최종값은 `fresh_propagate.py brief`가 nums를 다시 채움(글은 {{nN}}이라 그대로), 풍향계는 seoks `numbind.py render` | `nums`·`bare`·`missing` |
| 금지어 | Front에 비중·매수·매도 권유·목표가 숫자 0, 원문 통째 0 | `banned` |
| 예측 | `preds` 모두 `predict.py check` 통과 | `predict` |
| 겹침(12/9 ①) | 한 판에 제목 주인공 종목(`lead`)이 겹치면 **실패**, 핫이슈끼리 카드를 나누면 고칠 것. slate는 같은 주인공·카드·실을 `merge`(합칠 후보)로 표시 — `rules.overlap_check`·`merge_groups` | `lead_dup` |
| 축 밖 섹터(12/9 ②) | 축 밖 핫이슈 섹터 서로 다른 3개↑(고칠 것). slate는 모자라면 바꿔 넣고, 순서 = score + 파급력(시총·업종 범위·지수 영향) — `rules.sector_check`·`impact` | `off_sectors` |
| 시기(12/9 ③) | 지난 판에 실린 사건(같은 카드)인데 새 카드 없음 = **실패**, 새 카드 있으면 `follow` 표시(고칠 것). 카드 사건 시각이 지난 판 잠금(전 판 08:20) 전 + 지난 판과 같은 주인공·낱말 = **실패** — `rules.timing_check` | `stale` |
| 2달(12/9 ③) | `hot[].wrong_if` 글 속 날짜·`preds` `check.by`·`ifthen` `by`·`cal_look` `when`이 판 날짜+62일 안, 넘으면 **실패** — `rules.horizon_check` | `horizon` |
| 확신(12/9 ⑥) | 핫이슈마다 `conf` 0~100, 없으면 **실패** — `rules.conf_check` | `conf_missing` |
| 용어(12/9 ⑤) | `core/brief/glossary.json` 목록 용어가 핫이슈 본문 첫 등장에 괄호 풀이 없음 = 경고 — `rules.glossary_check` | `gloss` |
| 해석만(12/9 ⑦) | `desk_reads` 숫자 되읽기(숫자 3개↑·비율 높음)·내부 말('문턱' 등) = 경고. 풍향계·심리·유동성 원본은 seoks `scripts/check_comments.py` | `comment` |
| 새 형식(12/12 14:50) | `checks.layout2_check` — ① `grid`·`short` 모양과 글자 상한(3-1절) ② `short`·`grid.big`의 숫자 자리가 그 건 원래 글(big은 numrow까지)에 있는지 ③ `grid.big` 8칸 중복 0 ④ `ref.p` 범위(fact 줄 수·meaning 문단 수·wrong_if/link 있음)·`ref.s` 범위(src 수) ⑤ `dir`와 큰 숫자 부호(잠근 판 `nums`, 변화 계열만) ⑥ `short` 합 650자 넘음. **12/19 판까지 경고, 12/20 판부터 실패('고칠 것' — 잠금 HARD가 아니라 08:30을 막지 않음)**, `core/brief/balance.json` `layout2_at: "warn"·"fail"`로 전략실이 바꿈. 늘 경고: 총평(`meaning.why`)이 최근 5판 중앙값의 90% 미만 · 12/15 판부터 `debate`·`desk_reads.odds`가 있음 · `short` 합 575자 넘음(목표 500 안팎) | `layout2{hot,grid,short,short_len,why_len,why_med5,level,issues}` |
| Lens 2개(12/9 18번 → 7판 12/10 11:35 `lens_pick.N_SHOW` 2, 12/13 W50 정리) | 공개 뒤 `lens_pick.py`가 오늘 판과 겹치지 않는 논리 중요도 상위 2개만 `show`, 3위↓ `carry`(최대 2일), 보이는 논리마다 `about` 한 줄 | (lens 파일 `pick`) |

- 12/9 글 규칙의 **실패**는 `--pre`에서 '고칠 것', `--lock`에서는 `core/brief/balance.json` `rules_at_lock`이 `fail`(기본)이면 막고 `warn`이면 경고만 — 08:30을 지켜야 할 때 전략실이 바꾸는 스위치.

## 10. 코드·작업 이름 (판정 10·16)

| 이름 | 하는 일 | 담당 |
|---|---|---|
| `core/brief/tools/today.py` | 발행일·asof·시험 모드 판정, 끝 코드 0 발행·3 쉼, `--slot digest|weekly…` | 본부(이 계약) |
| `core/brief/tools/digest.py`(확장) 또는 기존 `digest.py` 확장 | 8절 카드 칸·검사·상한 | B |
| `core/brief/tools/triage.py merge`(+`prompts`) | fast 덩이 합치기 — fast 출력 `digest/day/<날짜>/triage/cls-N.tsv`, 결과 `triage/judge_input.txt`·`merged.json` | B |
| `core/brief/tools/numfill.py` + `core/brief/series_map.json` | 6절 토큰 채우기·손 숫자 판별 | B |
| `core/brief/tools/predict.py check` | 7절 형식·풀 존재(12/8은 이것만) | B |
| `core/brief/tools/brief_select.py slate·fringe·check·street` | 핫이슈 8·축 밖·변방 5·반대 리포트 후보. **파일 이름은 `select.py`가 아니라 `brief_select.py`**(B 12/7 — `select.py`가 같은 폴더에 있으면 select를 내장으로 안 넣은 파이썬에서 표준 모듈 select를 가려 subprocess가 깨짐). 지시문의 `select.py`는 이것으로 읽는다 | B |
| `core/brief/tools/checks.py` | 9절 검사 모음(lock.py가 부름) | B |
| `core/brief/tools/rules.py` | 12/9 14:20 글 규칙(겹침·섹터·파급력·시기·2달·용어·확신·해석만) — checks.py·brief_select.py가 부름, `selftest`·`check <판> --prev <지난 판>` | B |
| `core/brief/tools/lens_pick.py` + `core/brief/glossary.json` | Lens 하루 3개 고르기(release.py가 공개 뒤 부름, brief-release가 `core/brief/lens` 커밋) · 용어 풀이 목록 | B |
| `core/brief/tools/lock.py --pre / --lock / --revise` | 검사 / 잠금(합침·옛 칸 걷기·numfill·예측) / 수정판 | C |
| 화면 코드 칸 `brief/desk.js` | 띠·일정·바늘·주도주·조건판 거리·Desk·실적 표 — 화면이 풀 파일을 직접 읽음(토큰 0). 의장·편집장은 이 숫자를 옮겨 적지 않는다 | A |
| `core/brief/tools/release.py` | 잠근 판 → 공개 판·index·hub·vault | C |
| 서버 작업 | `brief-clean`·`brief-precheck`(8:05·8:12)·`brief-lock`(8:20)·`brief-switch`(8:22, 12/8 한정)·`brief-release`(8:27), 토 `seokonomy-lock`(9:50)·`seokonomy-release`(9:57) | C |
| 배포 한도 예외 경로 | `brief/** seokonomy/** core/brief/editions/** core/brief/hub.json core/seokonomy/issues/**` **만**(판정 16 — `core/brief/**` 전체는 넣지 않음) | C |
| `publish.py` | **만들지 않는다**(판정 10) | — |

## 11. hub.json·index.json 모양

- `core/brief/hub.json` = `{key:"<판>|제N호", date:"<판>", label:"제N호", title:<meaning.line>, summary:<front.summary>, link:"/brief/", publishedAt:"<ISO>"}`
- `core/brief/editions/index.json` = `{updated, editions:[{edition,no,asof,title,summary,published_at,late,revised}]}` (최신이 맨 앞)
- `core/seokonomy/issues/index.json` = `{issues:[{issue,date,headline,summary,reading,range}]}` (가판대 index 어댑터 칸 그대로 — 첫 호 공개 때 `weekly.py release`가 projects.json 카드를 static → index로).
- **석코노미 호 원고 칸(2판 고정, 12/8 B 실행기 — PLAN 1·3절)**: 겉봉 `v·issue·date·asof·range·state·revisions·summary·headline·nums·checks` + `story{one, delta[3], threads[{title,path[],text,react[]}], eye{right[],wrong[],why}, window[]}` · `depth{indepth{q,claim,body[],chain[{num,why,src}],contra{text,nums},decides[{what,when}],means}, calls{frame,items[{t,ko,said,why,check,status,evidence,when}],carry[{t,ko,said,status,evidence}]}(어닝콜 검증대 — 12/11, RUN-weekly 3-1절), street{conclusions[3],split[],moved[],vs_ours,blind,reads[{broker,title,why}]}, axes_table[], industry{name,text}, probe{}, f13, balance}` · `verdict{axes[{axis,move,dist,evidence[]}], contra{text,would_show}, locked{vault}}` · `next{watch[], sectors[{name,why,frame,break,leader}], swap, preds[]}`. 칸이 없으면 화면이 숨긴다. `verdict.locked`는 1호에 넣지 않는다(화면도 숨김). 숫자 성적표·증권가 집계·지난 호 diff·조건판 발동은 서버 공개 표 `core/seokonomy/week/<토>-tables.json`(`week.py`)을 화면이 직접 읽는다(원고에 옮겨 적지 않음).
- 석코노미 경로(2판): 대기 `core/seokonomy/hold/<토>/seokonomy.json` · 검사 `core/seokonomy/check/<토>[-HHMM].json` · 잠금 `core/seokonomy/locked/<토>.json` · 공개 `core/seokonomy/issues/<토>.json` · 비공개 묶음 seoks-ledger `digest/out/<토>-week.json`(+ 드라이브 `AI/석코노미/week/<토>/`) · 제작 지시서 `core/brief/RUN-weekly.md` · 코드 `core/brief/tools/week.py`·`weekly.py`(`lock.py --weekly`가 부름)·`sk_agents.py`.

## 12. today.py 출력 (B·C가 읽는 칸)

`{now,tz,rehearsal,date,publish,asof,write_root,next,why,slot,do}` + `--slot digest`면 `digest`(`am·pm·none`)·`for`(pm이 만드는 판 날짜)·`weekly_draft`(금요일), 시험 모드면 `until`. 끝 코드 0=할 일 있음·3=쉼·2=오류. **`write_root`를 그대로 쓰면 시험·실전 경로가 저절로 갈린다**(실전 `core/brief/hold/<날짜>/`, 시험 `core/brief/rehearsal/<판>/`, 주간 `core/seokonomy/hold/<토>/`).

## 13. 선택으로 남긴 칸(1판)

`front.ticker`·`front.calendar`·`front.preds` · `hot[].window·thr·cards·conf·by·research` · `brief.yesterday·seats·fallback·locked_seat`(`todo`는 2판 폐지) · `nums.nN.tok·fmt·d·stale` · `checks.*` 세부 이름(검사 코드가 늘릴 수 있음, 화면은 안 읽어도 됨) · Wind '뜻 한 줄' `core/brief/wind_lines.json`(1호 숨김, 판정 19) · 석코노미 호 원고 칸 전부(1호 v1은 2판 11절에 이름 고정 — 모두 선택, **2호부터 v2.1은 13-1절**).

- (12/7 전략실, 계정 B 검수) 예측 `by`가 미국 휴장일이면 채점은 그날 이전 마지막 거래일 값으로 한다. 쓰는 쪽은 거래일만 쓴다(RUN-front 규칙). 일별 계열 stale 기준은 그대로(하루 넘게) — 화면이 숫자마다 기준일을 보여 준다.

## 13-1. 석코노미 v2.1 호 원고 칸 (2026-12-13 재기획 + 같은 날 Astra 외부 검토 반영 — 12/19 판(2호)부터, 이 절이 2판 11절·13절의 석코노미 칸보다 우선)
근거 `core/council/2026-12-13-seokonomy-replan/final.md` **맨 위 '★ v2.1' 절**(그 아래 4절 v2 틀보다 우선)·`seat-astra.md`, 탭과 '얻는 것' `core/seokonomy/PLAN.md` '새 틀 v2.1', 쓰는 법 `core/brief/RUN-weekly.md` 'v2.1' 절. **키 이름의 실례는 견본 `seokonomy-v2/sample-2026-12-12.json`**(아래 틀과 같음), 화면이 읽는 키는 `seokonomy/v2.js`. 1호(v:1)는 옛 칸 그대로 지난 호로 남는다 — 화면 `seokonomy/weekly.js`가 `v`로 가려 그린다(v2 그리기 `seokonomy/v2.js`).
- **v 값**: 대기판에 `"v": 2`를 쓴다(v2.1도 v 값은 2 — 키로 가림). 잠금(`weekly.py --lock`)은 v를 그대로 두고 v2면 검사 셋을 더 돌린다. **막는 것(HARD)**: 금지 칸(`odds`·`threads`·`eye` 키, `next.cands`에 세 축 업종 — `overlap_check.py` gate '잠금 기준') · **숫자 연결**(`core/seokonomy/tools/numlink_check.py` — 대상·단위·지표·기간·같은 카드 다른 값, 잠금 '숫자 연결'). **고칠 것(soft — `--pre`는 1, 잠금은 막지 않고 `checks.soft`)**: `depth.hyp` 두 해석 없음 · `depth.novelty` 없음·`learned`·`differ` 빈 칸·`level` 2 미만 · `week.rethink` 빈 칸 · 맨 위 `study` · 판정 낱말이 `up·same·watch·down·hold` 밖 · `next.cands` 넷 이상·상태가 `early`·`latent` 밖·`next/<토>.json` `cards`와 다름. **보조 검사(경고만 — 옛 '새 사실 3/4'·겹침 잠금은 폐기)**: 문장 겹침 호 10%·탭 20% · 깊이 새 사실 3개 미만·검증대 새 증거 절반 미만 · 후보 업종 이름이 그 주 브리프에 3번 이상 · 그 주 브리프 판 없음(`overlap_check.py` `OVERLAP_BLOCK=False` — True면 옛 v2 막음). `fresh`·`seen`은 잠금이 써 넣는다(`--pre`는 같은 기준으로 검사만, 숫자 연결도 숫자를 끼운 사본으로 미리 돈다).
- 숫자는 본문 어디서든 토큰(대기판은 ⟦⟧, 잠근 판은 `{{nN}}` + `nums`) — 1호와 같음. 손 숫자는 `depth.calc`(가상 계산 표)만. `// 코드`라 적은 칸은 사람이 쓰지 않는다(서버 묶음 `-tables.json`·`-pool.json`·`next/<토>.json`에서 옮기거나 잠금이 채움).
- 글자 수: `week.read` 250자·토큰 2개까지 · `week.rethink.text` 2~3문장 · `depth` 전체 2,500자 · `depth.see.text`·`depth.contra`·`calls.frame`·`port.contra.text` 각 300자 · 검증대 카드 칸마다 80자 · `next.cands[].why` 200자·`against` 150자 · `next.study.parts` 합 1,500자.

```jsonc
{
  "v": 2,
  "issue": 2,
  "date": "2026-12-19",            // 호 날짜 키(토)
  "asof": "2026-12-18",            // 숫자 기준일(미국장)
  "range": "12/13~12/19",
  "state": "hold|locked|published",
  "tabs": ["week", "depth", "calls", "port", "next"],   // 다섯, 순서 고정. 쉬는 탭은 빼지 않고 해당 키에 {"rest": "까닭 한 줄"}
  "headline": "…",                 // 가판대·목록용 한 문장(= depth.see.line과 같아도 됨)
  "summary": "…",                  // 카드 요약 한 문장, 한다체

  "week": {
    "changed": [                    // 정확히 3줄. 우리 판단이 바뀐 것만
      {"text": "…", "tab": "port|calls|next|depth", "kind": "premise|call|cand|pred"}
    ],
    "scorecard": {                  // 코드
      "ref": "core/seokonomy/week/2026-12-19-tables.json#numbers.series",
      "rows": ["spx", "ndx", "sox", "igv", "cibr", "us10y", "us2y", "dxy", "wti", "hy_oas", "breadth50", "vix"]   // 8~12줄, 코드가 높이에 맞춰 고름
    },
    "read": "…",                    // 숫자로 본 한 주 평. 3~4문장·250자 안·토큰 2개까지
    "rethink": {"text": "…", "tab": "depth"}   // 첫 화면 '이번 주 우리가 다시 생각하게 된 것' 2~3문장 + 따라갈 탭(v2 'first'는 없음)
  },

  "depth": {
    "q": "…",                       // 질문 한 문장(질문 유형: 엇갈림·전파·전환)
    "calc": {                       // 개념을 보여 주는 가상 계산 표(있을 때). 손 숫자 허용 칸
      "title": "…", "note": "가상 계산 — 실제 회사 숫자가 아니다",
      "cols": ["", "기존", "…", "…"], "rows": [["판매가격", "100", "110", "112.5"]], "text": "…"
    },
    "facts": [                      // 3~4개. 같은 공시·사례를 인용한 리포트 여럿은 원천 사실 1
      {
        "text": "…",                // 2~3문장
        "kind": "call|report|filing|data",
        "src": "출처 이름 · 날짜",   // 회사 콜·증권사와 제목·공시 이름·자료 이름
        "fresh": true,              // 코드
        "seen": null                // 코드. fresh가 false면 "브리프 12/11에서"
      }
    ],
    "chain": [                      // 비용·이익이 공급망 층마다 어디서 멈추나
      {"layer": "메모리 제조사", "seen": "이번 주 확인된 것(토큰)", "src": "…", "gap": "아직 모르는 것"}
    ],
    "hyp": [                        // 경쟁하는 두 해석 — 필수(2개)
      {"name": "기존 해석", "says": "…", "predicts": "다음 실적에서 예상하는 것"},
      {"name": "새 해석", "says": "…", "predicts": "…"}
    ],
    "novelty": {                    // 새로움 다섯 물음(편집장). learned·differ가 비면 메인에서 뺌
      "level": 2,                   // 0 반복 · 1 새 사실 · 2 새 연결 · 3 새 이해 — 2 이상 필수, 3 목표
      "knew": "이미 알던 것", "learned": "새로 이해한 것", "differ": "두 해석이 다르게 예상하는 것",
      "test": "무엇으로 확인하나", "port": "투자 논리에 미치는 영향"
    },
    "link": ["문단", "문단"],        // 어떻게 이어지나. 2문단
    "see": {"line": "…", "text": "…"},   // 새로 보이는 것. 한 문장 + 풀이 300자 안
    "contra": "…",                  // 반대로 보는 쪽. 300자 안
    "decides": [                    // 2~4줄
      {"what": "…", "when": "2026-12-17", "est": false, "if_yes": "…", "if_no": "…", "rule": "코드가 채점할 식(없으면 null)"}
    ],
    "picked_from": ["D2", "D1", "D3"]   // 배점표로 고른 것 먼저(지면에 안 나감)
  },

  "calls": {
    "tone": {                       // 코드(pool calls_tone)
      "ref": "…-pool.json#calls_tone",
      "rows": [{"label": "이익률 전망 올림·내림", "value": "10월 콜 {{n27}}·{{n28}} → …", "note": "…"}], "n": 14
    },
    "frame": "…",                   // 이번 주 콜들이 함께 그린 그림. 300자 안
    "items": [                      // 4장(12/13 판정 — 6→4)
      {
        "t": "AVGO", "ko": "브로드컴",
        "said": "…",                // 한 말(우리 말로)
        "check": "…",               // 누구의 어떤 숫자로 확인하나
        "evidence": "…",            // 지금까지 나온 숫자(토큰)
        "status": "ok|no|mixed|wait",
        "when": "2026-12-17", "est": false,
        "fresh": true               // 코드
      }
    ],
    "carry": [                      // 지난 호 주장 채점
      {"t": "…", "ko": "…", "said": "…", "status": "ok|no|mixed|wait", "evidence": "…", "from": "2026-12-12"}
    ]
  },

  "port": {
    "axes": [                       // 3줄
      {"axis": "ai|semi|cyber", "verdict": "up|same|watch|down|hold", "crack": "재원 부담", "when": "2027-01-28", "line": "한 줄"}
    ],
    "common": {                     // 세 축이 같은 위험에 얼마나 기대나 — 점수 합산 금지
      "q": "지금 세 축을 동시에 흔들 수 있는 가장 중요한 전제는?",
      "answer": "…",                // 매주 답(토큰)
      "note": "영향은 검증할 구조 가설이다",
      "rows": [                     // 공통 전제 다섯: AI 서비스 수익화·데이터센터 투자·자금 조달 비용·AI 에이전트 확산·기업 IT 지출
        {"premise": "AI 서비스 수익화", "ai": "…", "semi": "…", "cyber": "…", "now": "이번 주"}
      ]
    },
    "premises": [                   // 12줄(전제 이름·지표·문턱 원본 core/seokonomy/premises.json)
      {
        "id": "A3", "axis": "ai",
        "premise": "재원: 현금과 신용이 투자를 감당한다",
        "verdict": "up|same|watch|down|hold",   // 강해짐·그대로·주의·약해짐·보류 — 기존 경보 조건이 기준('독립 출처 둘' 규칙 폐기)
        "flag": "check|null",       // check = 핵심 경보 조건 검토(복합 조건 충족, 석스님 확인 전 '깨짐'이라 쓰지 않음)
        "changed": true,            // 코드. 지난 호와 판정이 다르면 true
        "why": "…",                 // 글 근거 한 줄(카드·콜 근거 필수)
        "code": {                   // 코드
          "score": -2, "state": "far|near|hit", "dir": "to_break|away|flat",
          "ind": "설비투자÷영업현금", "now": "{{n7}}", "line": "경보 조건 설명"
        },
        "when": "2027-01-28", "est": true
      }
    ],
    "market_vote": {                // 코드. 값은 전제가 아님('시장 평가 변화'는 여기)
      "ref": "…-tables.json#axis_rel", "line": "한 줄(토큰)"
    },
    "contra": {"text": "…", "would_show": "…"},   // 반대측 주장 한 칸. 3~4문장·300자 안 + 한 줄
    "review": [                     // 지난 판단 복기 — 최초 발행본은 고치지 않음, 판가름 전이면 result·missed·lesson null
      {"from": "2026-12-12", "claim": "당시 판단", "alt": "반대 가설", "test": "확인 기준", "due": "2027-02-05",
       "result": null, "missed": null, "lesson": null}
    ],
    "scored": [                     // 채점된 예측이 있는 주에만(선택)
      {"id": "P-seokonomy-2026-12-12-1", "claim": "…", "result": "hit|miss"}
    ],
    "locked": "잠금"
  },

  "next": {
    "asof": "2026-12-18",           // 코드
    "universe": {"scored": 65, "excluded": "세 축 업종·종목"},   // 코드
    "src": "core/seokonomy/next/2026-12-19.json",                // 코드(next_scan 2판)
    "card_rule": "초기 주도 첫째, 잠재 후보 첫째, 남은 잠재·초기 가운데 순위 첫째 순으로 세 장까지",   // 코드
    "cands": [                      // 0~3장 = next/<토>.json cards 그대로(업종·순서) — AI가 고르거나 바꾸지 않음
      {
        "sector": "통신 장비",       // 코드(cards[].sub_ko)
        "state": "early|latent",    // 코드. 초기 주도·잠재 후보만 카드
        "entered": "2026-12-12",    // 코드. 처음 든 날(첫 주부터 '신규 발견')
        "rank": 4,                  // 코드. 전체 순위
        "check": "…",               // 상태·주수·다음 체크포인트(2주 지속·4주 재검증) 한 줄
        "leader": {"t": "CSCO", "ko": "시스코", "why": "…"},   // 대표 후보 기업 1(코드가 고름, why는 글)
        "rival": {"t": "ANET", "ko": "아리스타", "why": "…"},   // 위협하는 경쟁사 1(코드가 고름, why는 글)
        "sig": {"ex4_med": "{{n100}}", "breadth": 50.0, "ex4_wo_top": "{{n101}}", "rev_net": 1.0, "rev_n": 3},   // 코드 — 지표 셋(13F 없음)
        "why": "…",                 // 왜 지금. 200자 안
        "real_if": "…",             // 무엇이 확인되면 진짜인가
        "when": "2026-12-26", "est": false,
        "rule": null,
        "against": "…",             // 반대 근거. 150자 안
        "missing": ["…"]            // 코드. 빠진 입력
      }
    ],
    "latent": [{"sector": "…", "note": "…"}],     // 카드에 못 든 잠재 후보(줄)
    "estab": [{"sector": "…", "note": "…"}],      // 확립된 주도(줄)
    "warn": [{"sector": "…", "note": "…"}],       // 경계 후보(줄)
    "price_only": ["자동차", "…"],                // 코드. 실적 표본 부족 — 가격만
    "log": [                        // 코드. 화면 '선정 기록'(전체 순위·지난주·사유 — 같은 입력이면 같은 결과)
      {"sector": "종합 석유·가스", "prev": 1, "rank": 1, "state": "latent", "picked": true, "card": 2, "reason": "…"}
    ],
    "study": {                      // '이 산업 깊게 공부하기' 상세 읽기(#next/study) — 잠재 후보 1위
      "for": "종합 석유·가스",       // 카드 sector와 같아야 카드에 링크가 생김
      "why_this": "…",              // 왜 이 업종을 공부하나 한 줄
      "parts": [                    // 합쳐 1,500자 안 — 가치사슬·병목(가장 희소한 자산)·돈 버는 구조·사이클
        {"h": "가치사슬", "text": "…"}
      ],
      "signals": ["볼 신호", "볼 신호", "볼 신호"]
    },
    "none": null                    // 후보가 없으면 "이번 호 통과 후보 없음"
  },

  "preds": [],                      // 예측 줄(모양은 CONTRACT 그대로). 지면에는 채점된 것만 port.scored로
  "cards": [],                      // 출처 카드(모양 1호와 같음). 지면에 안 그림
  "nums": {"n1": {"v": 0, "unit": "%", "asof": "…", "src": "…", "d": "…", "fmt": "pct2", "label": "…", "tok": "px:AVGO|d5|pct2"}},
  "checks": {                       // 코드(잠금)
    "ok": true, "hard": [], "soft": [], "warns": [],
    "overlap": {"all": 0.004, "worst": {"tab": "port", "share": 0.02}},   // 보조
    "fresh": {"depth": "3/3", "calls": "4/6"}                             // 보조
  }
}
```

지면에 없는 내부 파일 `core/seokonomy/inner/<토>.json`: `{threads[{title,path[],react[]}], eye{right[],wrong[],why}, rule_cands[{text,from}], shadow{applied:false, top10_diff}}`.

v2.1에서 없어진 키: 맨 위 `study`(→ `next.study`, `name`→`for`) · `week.first`(→ `week.rethink`) · `next.leaders·weeks·score·cross·already·fresh_in·side·shelter·link`(v2 — 2판 상태 넷: `state·entered·leader·rival·check`, 줄 `latent·estab·warn·price_only`, `log`) · `next.cands[].sig`의 `rs_from·rs_to·ex63·ex5·above50·dv`(→ 지표 셋 `ex4_med·breadth·ex4_wo_top·rev_net·rev_n`). v2에서 이미 없어진 키: `story`(one·delta·threads·eye), `depth.indepth`(claim·body·chain·means), `depth.street`, `depth.axes_table`, `depth.industry`, `verdict`(→`port`), `next.watch`, `next.sectors`, 표의 `numbers.odds`.


## 12/11 외부 검수(GPT 종합 분석 ①~③) 반영 — 글·조건판·채점 규칙 (석스님 12/11 21:14 "받아들일거 받아들이자")
**조건판 `brief.ifthen[]`**
- 관찰 기간 = `from`(있으면 그날부터) 또는 판 기준일(asof) 다음 날부터 ~ `by`까지. 화면(desk.js `condState`)은 기간 안 종가 중 **처음 넘은 날·값**을 남기고, 그 뒤 값이 내려와도 '발동'을 지우지 않는다. 상태 = 발표 대기 · 관찰 중 · 발동 · 미발동 종료 · 자료 없음.
- 조건에 시작 사건이 있으면(“실적 발표 뒤”, “FOMC 뒤”) **`from: "YYYY-MM-DD"` 칸을 반드시 넣는다**(그 사건 다음 미국 거래일). 문장에만 쓰고 칸을 비우면 판 기준일 다음 날부터 센다.
**예측·갈림길 채점**
- 채점은 만기(`check.by`) 종가로만 한다. 다음 판은 '중간 점검'일 뿐 채점이 아니다(화면 표기도 그렇게). `rel`은 `ref` 종가 → `by` 종가 기간 수익률 비교(가격 파일이 배당·분할 조정 종가일 때 그 값), 차이가 0.1%p 안이면 동률(0.5), 자료가 빠지면 보류(채점 안 함). 결과가 마음에 들지 않아도 이 규칙을 바꾸지 않는다.
**글 — 근거만큼만 세게 (RUN-front·RUN-judge 기자·의장·윤문 공통)**
1. 공시 사실과 해설을 한 문장에 섞지 않는다. 공시 숫자는 그 숫자가 무엇인지(예: 사임 때 실효된 미확정 보상의 *추정액*)와 다른 결정(연봉 인하 등)을 따로 쓴다.
2. 월간 매출은 전년비와 전월비를 같이 쓴다. 전체 매출만으로 특정 제품(AI 칩) 주문을 단정하지 않는다.
3. 주가 반응은 비교 구간을 밝힌다 — 정규장·시간외·업종(ETF) 대비 중 무엇인지. ‘시장이 박하게 반응’처럼 구간 없는 평가 금지.
4. 원인 판정은 증거 강도대로: 단독 원인으로 못 박지 말고 “가장 설득력 있는 설명이지만 ○○의 영향은 배제할 수 없다”처럼. 스프레드 확대 하나로 원인을 단독 판정하지 않는다.
5. 서로 다른 시장(모바일 NAND와 서버 DRAM·HBM)이나 서로 다른 기간(단기 반등과 중기 한계)은 찬반으로 붙이지 않는다 — 시장·기간을 나눠 각각 쓴다. Lens 대조도 같다.
6. 확률·통계는 ‘과거 같은 구간에서 N%’로, 표본 수(건·주)를 같이 쓴다. 겹치는 관측 창의 날 수를 독립 시험 수처럼 쓰지 않는다. 순위상관이 음수면 ‘맞혔다’가 아니라 ‘(약한) 역관계가 관찰됐다’.
**숫자 하나 원칙**: 같은 지표·같은 관측 시점은 판 안에 한 값. VIX는 CBOE 공식 종가가 있으면 허용폭 없이 그 값(numfill `wind_align`, 12/11). 정정은 표지·설명·조건판까지 같은 판 숫자(`nums`)로 퍼진다 — 글에 숫자를 손으로 다시 쓰지 않는다.
