# Seok's Bridge 아침 예약이 하는 일 (RUN.md)

예약 「Seok's Bridge 아침 총평」(계정 A, 화~토 06:43 KST)이 이 파일을 읽고 그대로 한다. 예약 지시문은 "이 파일을 읽고 그대로"뿐이라, 절차를 바꿀 때는 이 파일만 고친다. 세부 규칙은 `COMMITTEE.md`.

> **신호 미룸 편지(O-hq-18, 2026-11-29)**: 판을 푸시해 발행을 마친 뒤(08:30 공개 확인 뒤, 발행 전에는 읽지도 않음) 허브 `core/signal/bridge/inbox/*.md` 중 `미룸:` 줄이 있는 편지를 이 절차 안에서 처리하고, 편지에 `처리: <날짜 시각> Bridge 아침 예약` 한 줄을 더해 `inbox/done/`으로 `git mv`, 회신은 `core/signal/hq/inbox/`(급함: 다음 정기)에 한 장. 규칙은 허브 `core/signal/README.md` 6절(겹침 규칙). 미룸 편지가 없으면 아무것도 하지 않는다.
> **지휘 본부에 묻거나 요청할 때(O-hq-신호알림, 2026-11-29 선생님 "급한건 즉시라고 표기하라고")**: 허브 `core/signal/hq/inbox/`에 편지 한 장(틀은 허브 `core/signal/README.md` 2절). 급한 일은 반드시 `급함: 즉시`(서버가 신호 수신기를 바로 깨워 몇 분 안에 처리, 선생님 휴대폰에 한 줄 알림), 나머지는 `급함: 다음 정기`(실행기 정기 12:17·21:17이 줍는다). 회신·보고는 `다음 정기`. 키·개인 정보·보유 종목은 쓰지 않는다(비공개 내용은 seoks-ledger `mail/<앱>/`에 두고 경로만).
> **텔레그램 모델 포트(11/29 선생님 "모델 포트 있는거 보면 분석실에게 전달하면 브리핑에 쓸거야")**: 세션에 seoks-ledger가 붙어 있으면 `reports/telegram/getfeed/mp_queue.jsonl`에서 지난 발행 뒤 새 줄을 읽어(원문은 같은 저장소 `reports/<경로>`) Brief '시장의 시각' 재료로 쓴다 — 공개에는 증권사·티커·편입/편출만, 비중 숫자·리포트 문장은 쓰지 않는다. 없으면 건너뜀(발행을 늦추지 않음). `core/mp/README.md` 끝 줄.
> **토스·한투 자료(허브 공지 2026-11-29, `core/toss/PLAN.md` 4절·8-4절)**: 토스·한투 자료는 `core/toss/read.py`로만 읽는다(토스·한투를 직접 부르지 않고 키를 묻지 않는다). 엔진은 토스 `us_daily` 종가로 교차 확인만(0.5% 넘게 다르면 경고, 값은 야후 그대로), 묶음 9-1절(`core/bridge/toss_brief.py`)에 개미 쏠림·순 신고가·국내 수급·국내 신용 과열이 들어간다. 자료가 없으면(None) 그 절은 빠지고 원래 원천 그대로 — 발행을 늦추지 않는다. 세션에 seoks-ledger가 붙어 있으면 `TOSS_LEDGER=<그 복제 폴더>`를 주고 돌린다. 첫 달은 참고(그림자)만, 근거 문장에는 출처 "토스증권"·"한국투자증권"을 단다. 편입은 12/31 전후 평가 → 선생님 확인 → core/decisions.

> **소화 카드 묶음(O-hq-정보원소화 ⓓ, 12/3부터 — 선생님 12/2 19:10 "정보만 모으고 소화 못하고 버리는건 아닌지")**: 세션에 seoks-ledger가 붙어 있으면 `digest/out/<오늘>-am.json`(서버가 05:50에 만든 아침 묶음 — 전날 18:00 뒤 리포트·블로그·기사 소화 카드: 분류·핵심 한 줄·근거 숫자·종목/산업 키)을 읽어 총평 근거(모두가 같이 보는 것·엇갈리는 것)에 쓴다. **쓴 카드만** `digest/inbox/<YYYYMMDD-HHMM>-bridge.used.jsonl`에 한 줄씩 `{"card": "card:…", "app": "bridge", "where": "<날짜> 총평"}`을 푸시(발행 뒤, 억지로 쓰지 않음). 공개 판에는 증권사·제목·핵심 한 줄까지만(숫자 통째·원문 문장 금지). 파일이 없거나 못 읽으면 건너뛰고 발행을 늦추지 않는다(회신 편지에 한 줄). 쓰는 법은 seoks-ledger `digest/README.md`.

> **가격 신선도 검사(O-hq-시세판정점검 12/1)**: 엔진·묶음은 가격 날짜 = 마지막 미국 거래일, Picker 판은 마감 뒤에 만든 것만 쓰고 아니면 그날 판정을 미루며 판에 가격 묵음으로 밝힌다. 엔진은 `view.json`에 `expected`·`stale`·`missing_bars`를 쓰고, `bundle.py --check`의 '모델 엔진' 줄이 엔진 날짜를 본다(그래서 1절 기다리기는 엔진을 먼저 돌리고 `--check`).

## 0. 준비
1. 저장소 붙이기: `add_repo`(hangseokemail-spec/hangseokemail-spec.github.io, push) → `git clone --depth 1 https://github.com/hangseokemail-spec/hangseokemail-spec.github.io /home/claude/hangseokemail-spec.github.io` → `register_repo_root`.
2. 오늘이 발행일인지: Seok's Paper가 나오는 날(화~토, 미국 휴장 다음 날 쉼)만 낸다. `core/calendar.json`으로 어제(미국 날짜)가 정규장이었는지 본다. 아니면 아무것도 하지 않고 끝낸다.
3. 이미 오늘 판이 있으면(`core/bridge/editions/<오늘>.json`) 끝낸다(겹쳐 돌지 않게).

## 1. 자료 기다리기 — 마감이 먼저 (선생님 결정 11/28: '모든 자료는 일단 마감 시한을 지키고')
- 약속 시각 **08:30 공개**. **미리 만들어 대기판으로 두고, 공개는 서버가 시각에 맞춰 한다**(2026-12-02 선생님 "자동판 나오면 애매하니까 그냥 제대로 내보내.. 대신 미리 준비했다가 시간 되면 내보내는 형식", "내가 보기 시작하는 시간은 오전 9시 전후니까 여유 많음"). 판은 보통 07:30 전에 다 만들어진다(12/1·12/2 실측 39~47분) — 다 만들면 4절대로 `--hold`로 대기판을 올리고 끝낸다. 서버 `bridge-release`(08:27)가 대기판을 공개 칸으로 옮긴다. **코드 자동판은 내지 않는다** — 늦으면 늦은 대로 제대로 된 판을 낸다. 5분마다 `git checkout -- core/model && git pull --rebase && python3 core/model/engine.py && python3 core/bridge/bundle.py --check`를 0으로 끝날 때까지 되풀이한다(엔진 결과는 서버 엔진과 같아 기다리는 동안 버렸다가 다시 만들어도 된다 — 기다리는 동안 core/model은 손대지 않는다)(Picker 판정은 이 저장소 액션이 커밋한다).
- **07:40까지 자료가 안 되면 축소판**: 들어온 자료로 협의를 시작하고, 빠진 자료는 판에 '빠짐: <무엇>'으로 밝힌다. 주문은 빠진 자료에 기대는 것을 내지 않는다(기존 대기 주문 유지).
- 빠졌던 자료가 그날 들어오면 그날 다시 보고, 판단이 바뀌면 **수정판**(판 머리 「수정판 HH:MM — 무엇을 고쳤나」, 원판은 남김)을 낸다. 바뀌지 않으면 판 JSON `confirm` 칸에 '확인 HH:MM — 판단 그대로: 이유' 한 줄만(desk 총평 머리에 작은 한 줄로 보임 — 12/1 지휘 본부 결정).
- **아침 준비표(O-hq-재발방지, 선생님 12/1 07:12)**: 묶음을 시작할 때 `core/fresh/ready-<오늘>.json`(서버 fresh-ready가 06:50까지 적음)을 읽어 missing·bad 항목(예: Picker 장중 판)은 판에 '빠짐: <무엇>'으로 밝히고 그 자료에 기대는 주문은 내지 않는다. 08:40 서버 morning-audit이 늦게 들어온 재료를 찾으면 지휘 본부가 위 수정판 규칙대로 수정판을 낸다.
- 휴장 다음 날이 아닌데 08:30까지 축소판도 못 내면 `core/bridge/editions/index.json`의 `skipped`에 `{날짜, 이유}`를 더하고, 11:30까지 낼 수 있으면 늦은 판으로 낸다(정시 기록에 늦음으로 남는다).

## 2. 엔진과 묶음
- `python3 core/model/engine.py` (전날 밤 체결·평가·조건 판정) → `python3 core/bridge/bundle.py`
- 묶음 9-3절 = 원인 카드(`core/data/why/<미국 날짜>.json`, 풍향계 4절이 씀) — **종목 원인은 카드 그대로, 따로 찾지 않는다**(COMMITTEE.md 0절, O-hq-원인카드 12/5). 자리 A·B·C 묶음 모두에 실린다.

## 3. 협의 (COMMITTEE.md 2절)
- **3-0. 조용한 날 판정(12/1 지휘 본부 O-hq-12월1일판단 — 토큰은 아끼되 판정 정확성은 그대로)**: 묶음 뒤 `python3 core/bridge/quiet.py <판>`. 문턱(S&P ±1.0%·나스닥 100 ±1.3%·VIX ±2pt 또는 25선 건넘·10년물 ±7bp·달러 ±0.6%·풍향계 백분위 ±10·Picker 위험 단계 바뀜·권고 노출 ±10%p·지난 장 체결/조건 주문 발동·보유/조건 종목 실적·손절 종가 3% 안·준비표 높음/중간 빠짐·지난 판 반증 기한·확인 못 한 항목)을 하나라도 넘으면 끝 코드 3 → 아래 3인 협의 그대로. 이틀 연속 조용한 길이었으면 사흘째는 3인. `core/bridge/quiet_off.json`이 있으면 3인.
  - **끝 코드 0(조용한 날)**: 요일 당번(화 A, 수 B, 목 C, 금 A, 토 B) 분석가 **1명**(Opus)이 전체 묶음을 읽고 r1 메모와 판·주문·카드 초안을 함께 쓴다(`memos/<판>/r1-<자리>.md`, 판 `committee`에 `"path":"quiet"`와 quiet.py 출력의 `metrics`). **의장 확인**: Fable 의장이 묶음 0·8·9절과 초안만 읽고 '확인' 또는 '3인으로'를 낸다 — 숫자·주문이 묶음과 어긋나거나 판단이 바뀔 거리가 보이면 '3인으로' → 그대로 3인 협의로 넘어간다(그날 판단이 우선, 토큰은 다음). 확인이면 4절 검증·발행.
  - **그림자(첫 2주, 12/15 판까지 — quiet.py 출력 `shadow: true`)**: 발행을 늦추지 않는다. 발행·확인을 마친 뒤 같은 묶음으로 3인 협의를 그대로 돌려 `memos/<판>/shadow/`에 r1·r2·edition.json·orders.json을 쓰고(공개·엔진 반영 안 함) `python3 core/bridge/quiet.py <판> --compare`. 국면·노출(10%p 넘게)·주문 집합 중 하나라도 다르면 끝 코드 4 — `quiet_off.json`이 써져 다음 날부터 조용한 길이 멈추고, 지휘 본부에 편지(`core/signal/hq/inbox/`, 급함: 다음 정기, 다른 점·대안)를 쓴다. 판단을 바꿀 차이면 1절 수정판 규칙대로 수정판. 비교 기록은 `core/bridge/quiet_log.jsonl`(커밋).
- **자리별 묶음·프롬프트 캐시(12/1)**: `bundle.py`가 `/tmp/bridge/seat/<판>/bundle-A|B|C.md`(COMMITTEE.md 1절 표의 절만)를 함께 만든다. 3인 협의의 r1은 분석가에게 **자기 자리 묶음 경로**를 주고, 다른 절이 필요하면 전체 묶음에서 그 절만 찾아 읽게 한다(숫자 검사·의장은 전체 묶음 그대로). 세 분석가 지시문은 **공통 머리(COMMITTEE.md 0·1·3절 요약, 판 날짜, 결과 파일 규칙 — 세 사람 모두 같은 글자 그대로)를 앞에, 자리·시선·자리 묶음 경로를 맨 뒤에** 둔다(같은 머리가 캐시로 다시 쓰이게).
- 1라운드(3인 협의): 분석가 A·B·C를 Opus(`model: opus`) 하위 에이전트 셋으로 **동시에** 띄운다. 지시는 COMMITTEE.md 1·3절과 그 자리의 시선, 오늘 판 날짜, 자리 묶음 경로(전체 묶음 경로도 함께), 결과 파일 `core/bridge/memos/<판>/r1-<자리>.md`. 서로의 메모는 보여 주지 않는다. 각 분석가는 묶음 9절(지난 판 조건)과 8절(모델 상태·대기 주문·근거 카드)을 반드시 읽고, 이미 가진 종목은 유지·추가·축소·매도 중 하나로 판단한다.
- 2라운드: 같은 세 에이전트에 나머지 둘의 r1 메모 경로를 주고 `r2-<자리>.md`를 쓰게 한다(SendMessage로 이어 가기).
- 2라운드 일꾼 토큰: SendMessage로 이어 간 일꾼은 끝 알림에 토큰을 주지 않는다(2026-11-30 리허설 확인) → 6단계 측정에는 r1·의장만 숫자로, r2는 '재지 못함'으로 적는다.
- 합의 판정: `python3 core/bridge/consensus.py core/bridge/memos/<판> [--rebuild]` — COMMITTEE.md 2절 4의 조건을 r2 JSON으로 코드가 본다(끝 코드 0 합의, 2 의장). 출력한 이유 줄을 의장 지시에 그대로 준다. 하나라도 맞으면 Fable(`model: fable`) 의장을 띄워 판정문과 논설·주문·카드를 쓰게 한다. 아니면 요일 당번이 쓰고 나머지 둘이 서명·이의 한 번.
- 집필 결과: `core/bridge/memos/<판>/edition.json`(COMMITTEE.md 4절, needles·tickers는 비움), `core/bridge/orders/<판>.json`(5절), `core/model/cards.json` 갱신(6절, 판 종목은 closed로).
- 주문은 '바뀐 것만' 낸다. 이미 걸린 대기 주문을 바꿀 때는 `{"model":..,"cancel":"<id>"}` 후 새 주문.

## 4. 검증과 발행
1. `python3 core/bridge/publish.py <판>` — '고칠 것'이 있으면 집필자에게 한 번 고치게 한다. 그래도 남으면 내지 않고 1절 '휴간'처럼 `skipped`에 적고 끝낸다.
2. **정시 판(08:20 전에 다 됨) = 대기판**: `python3 core/bridge/publish.py <판> --hold` → `core/bridge/hold/<판>.json`(바늘까지 채운 완성본). 그 뒤 3·4·6·7단계를 하고 끝낸다 — 공개 칸(editions·hub.json·summaries.json·포트 변화 표)은 **건드리지 않는다**. 08:27 서버 `bridge-release`(`core/bridge/release.py`)가 대기판을 공개 칸으로 옮기고 커밋·푸시 → 08:30 공개. 커밋 메시지는 `Bridge <판> 대기판: <판단 한 줄>`. 휴대폰 알림(7단계)은 '08:30 공개 예정'으로.
   **늦은 판(08:20 넘어 다 됨)·수정판** = 아래처럼 바로 공개: `python3 core/bridge/publish.py <판> --write` → `python3 core/model/engine.py`(새 주문 받기). `--write`가 가판대 카드 피드 `core/bridge/hub.json`과 `summaries.json`의 bridge 요약 한 줄(card_summary)도 함께 쓴다. 엔진이 모델별 일별 보유·들고 난 종목·이유 장부 `core/model/holdings.json`을 날마다 덧붙이고(`core/model/holdings.py`, 화면 「보유 변화」 — 커밋에 함께 넣는다), Model Book '날짜별 포트 변화' 표 `desk/data/port_table.json`도 `core/bridge/port_table.py`로 장부에서 다시 만든다(커밋에 함께 넣는다. 따로 고칠 때는 `python3 core/bridge/port_table.py`).
3. 판단 기록(PLAN 3-4절, `core/decisions/README.md`): `python3 core/tools/decisions.py add '<JSON>'`로 두 줄 — ① app `editorial`, type `editorial`: chosen=판단 한 줄·국면, prediction은 틀렸다고 볼 조건 1번(metric·baseline·success_if·fail_if·horizon_days), confidence는 협의체 평균 확신/100, review_on은 그 조건의 기한 ② app `model_book`, type `model_book`: 그날 주문 요약(바뀐 것만; 주문이 없으면 type keep), prediction은 '20거래일 뒤 Alpha−QQQ, Keel 최대 낙폭 vs SPY'. by는 "Opus×3 협의" 또는 "Fable 의장 판정".
4. `git pull --rebase` → 커밋(신원 hangseokemail-spec) → 푸시. 커밋 메시지 `Bridge <판> 아침 총평: <판단 한 줄>`.
5. (늦은 판·수정판만) 서버 deploy-site 정시 창(08:25~08:35, 30초 감시) 또는 푸시 감시 뒤 https://seoks.app/desk/ 와 `core/bridge/editions/<판>.json` 실제 주소로 확인.
6. 측정(core/ops/README.md, 선생님 지시 11/28 — 조용한 날·그림자 일꾼은 `분석가B:quiet|…`·`분석가A:shadow-r1|…`처럼 표시해 절감량을 따로 셀 수 있게): 분석가·의장 일꾼마다 완료 알림의 토큰을 `python3 core/tools/runlog.py add bridge 아침총평 "분석가A:r1|opus|토큰|도구수|밀리초" …`로, 주 세션은 `runlog.py run bridge 아침총평 --start HH:MM --end HH:MM --edition 정식|축소`로 적고 커밋에 함께 넣는다.
7. 휴대폰 알림 한 줄(PushNotification이 있으면): `<판단 한 줄> — Alpha ○○% · Keel ○○% (지수 대비 ±○%p)`.
(예전 '끝에 core/bridge/runlog.jsonl에 한 줄'은 없앴다 — 측정은 6단계 `core/ops/run_log.jsonl` 하나, 2026-11-30 리허설에서 정리.)

## 4-1. 리허설(공개 안 함 — 2026-11-30 첫 리허설에서 정함)
- 폴더 `core/bridge/rehearsal/<판>/`: `model_before/`(그날 아침 엔진 상태 사본: `git show <그날 엔진 커밋>:core/model/{state,view,nav,cards}.json`), `bundle.md`, `memos/`, `edition.json`·`orders.json`·`cards.json`.
- 묶음: `python3 core/bridge/bundle.py --ed <판> --out <폴더> --model-dir <폴더>/model_before [--check]` (원본은 `/tmp/bridge/raw/<판>-rehearsal/`).
- 검사: `python3 core/bridge/publish.py <판> --dir <폴더>` — `--write`와 같이 쓰면 멈춘다. 엔진(새 주문 받기)·decisions·hub/summaries/editions는 건드리지 않는다.
- 시간 잣대: 대기판을 **08:20까지** 올린다(07:40 축소판 시작 → 08:20, 40분). 첫 리허설은 15분, 실제 판(12/1·12/2)은 시작부터 39~47분. 총평이 길어져(2,500~3,500자) 의장 집필이 5분쯤 늘 수 있다.

## 4-2. 문제는 전략실로 (선생님 지시 2026-11-30 "문제는 전략실로 다 보내")
- 판을 만들다 찾은 문제(자료 늦음·숫자 어긋남·검사 실패·엔진·절차 구멍 등)는 선생님께 보고로 넘기지 않고 `core/signal/hq/inbox/<YYYYMMDD-HHMM>-bridge-<제목>.md` 편지 한 장에 모두 적어 전략실(지휘 본부)로 보낸다(틀은 `core/signal/README.md` 2절, 문제마다 대안 함께). 그날 발행·12시간 안 판에 걸리면 `급함: 즉시`, 아니면 `급함: 다음 정기`. 휴대폰 알림에는 "전략실에 보냄(편지 이름)" 한 줄만.

## 5. 하지 않는 것
- 선생님 개인 계좌·보유 종목을 쓰거나 묻지 않는다.
- 잠긴 앱(ETF 트래커) 원자료, 유료 리포트 원문을 옮기지 않는다.
- 다른 앱 폴더를 고치지 않는다(core/·desk/만).

## 모델·융합·확신 (2026-12-01 지휘 본부 — 주문 O-hq-모델정책·O-hq-융합)
- **모델은 이름이 아니라 등급**: `core/models/roles.json`(top·judge·work·fast). 지침의 "Fable"=top, "Opus"=judge. 새로 모델 이름을 박지 않는다 — 코드는 roles.json을 읽고(옛 id는 `replaced`로 자동 교체), 새 모델이 나오면 지휘 본부가 표만 바꾼다(`core/models/README.md`). 모델이 바뀐 뒤 첫 가중치 점검은 decision 줄 note에 '모델 바뀜'.
- **확신 80**: 확신 80 이상이면 하고, 미만이면 "확신 N — 이유, 제가 고르면 A"로 전략실에 묻는다(`core/signal/hq/inbox/`).
- **융합**: 일이 끝나면 `core/fusion/subjects/<과목>.md` '최근 발견'에 한 줄, 판단은 예측 한 줄(`core/fusion/outcomes.jsonl`), 다른 과목에 쓸 만한 것은 `core/fusion/links.jsonl` 한 줄. 흐름표 `core/fusion/FLOW.md`.
- **과목 신뢰도로 섞기(Bridge 총평)**: 여러 앱 의견을 섞을 때 `core/fusion/trust.json`의 과목 배수(0.5~1.5)를 무게로 쓰고, 총평 근거에 배수를 밝힌다(예: "Picker 단기 판정 신뢰 0.94"). 각 앱의 판단 자체는 고치지 않는다.
