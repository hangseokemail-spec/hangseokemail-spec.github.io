# RUN-weekly — 석코노미 그날 실행 순서

> ## ⛔ 예약으로 이 파일을 연 세션은 여기서 끝낸다 (2026-12-28 20:04 석스님, 금융 일 모두 멈춤)
> 계정 A, 계정 B, 듀엣의 예약과 대신 하는 일감은 원고, 대기판, 요청 파일을 하나도 쓰지 않고 끝낸다. 새 브리프는 통합 전략팀 스레드 하나만 쓴다(`core/brief/WRITER.json`). 이 상자가 아래 모든 줄과 예약 지시문보다 앞선다.

이 문서는 **무엇을 어떤 순서로 돌리나**(명령·경로·시각)만 적는다. 만드는 규칙은 모두 `core/seokonomy/SPEC.md`, 계정·예약·서버 작업은 `core/seokonomy/PLAN.md`, 자리별 지시는 `core/seokonomy/prompts/editor.md`·`writer.md`·`study.md`·`chief.md`. 원고는 v3(JSON `"v": 3`, 탭 여섯 — 공부는 목요일 초고를 붙임, 원문 꼬리표 `[@…]`)만 만든다. 한국어로만.

> **옛 지시문 읽는 법(12/18 전략실)**: 12/18 이전 A ⑥·⑤ 예약 지시문이 '5-1절'·'주간지의 결'·`depth.indepth`·`predict.py`·`numfill.py`·'잠금 칸(내 장부)'을 말하면 무시하고 ⑥은 **3절+5절**, ⑤는 **4절+5절**을 한다. 원고는 v3만.

경로 머리: `<토>` = 그 주 토요일(YYYY-MM-DD), `<토8>` = YYYYMMDD, `W` = `write_root`(실전 `core/seokonomy/hold/<토>/`, 시험 `core/brief/rehearsal/<토>/`).

## 0. 시작 (토 08:35, 계정 B ④)
```
cd <허브> && git pull --rebase -q && python3 core/brief/tools/today.py --slot weekly        # 끝 코드 3이면 이번 주 발행 없음 — 끝
python3 core/tools/claim.py take seokonomy-make-<토> --by "<예약 이름>" --ttl 300         # 1이면 다른 세션이 하는 중 — 끝
```
- 호수 = `core/seokonomy/issues/index.json` 길이 + 1(서버가 잠글 때 다시 매긴다).
- 먼저 읽는 것: `core/seokonomy/SPEC.md` → `core/seokonomy/FEEDBACK.md` 지적 표 맨 아래 다섯 줄과 '반영 대기' → 정답 견본 `core/seokonomy/issues/2026-12-12.json`.

## 1. 재료 — 이것만

| 무엇 | 어디 | 없으면 |
|---|---|---|
| 재료 묶음 | 허브 `core/seokonomy/week/<토>-pack.json`(금 23:00, 토 07:00대 다시) | `python3 core/seokonomy/tools/week_pack.py --date <토>`(공개 몫만) |
| 숫자 표 | 허브 `core/seokonomy/week/<토>-tables.json` — 숫자 성적표는 화면이 직접 그림 | '숫자로 본 한 주'를 쓰지 않고 마무리 기록에 |
| 업종 점검 | 허브 `core/seokonomy/next/<토>.json`·`next/log.jsonl` | `python3 core/seokonomy/tools/week_pool.py --sat <토>` · `python3 core/seokonomy/tools/next_scan.py` 직접(토큰 0) |
| week 묶음(비공개 몫) | 드라이브 `AI/석코노미/week/<토>/<토>-week.json`(토 08:32 본판, 없으면 금 예비판) | 공개 재료만 |
| 깊이 예비 후보 | 드라이브 `AI/석코노미/week/<토>/depth-mid.md`(목 21:03 B ②) | 건너뜀 |
| 공부 초고 | 허브 `core/seokonomy/week/<토>-study.json`(목 B ②, 없으면 드라이브 `AI/석코노미/week/<토>/study.json`) | 공부 탭 없이 간다 |
| 글로벌 리서치 주간정리 | 드라이브 `AI/원장 보관/리포트/글로벌/<YYYY>/<MM>/주간정리_<목 YYYYMMDD>`(예약 「글로벌 리서치 주간 읽기」 목 18:13), 리서치카드 시트 `AI/원장 보관/리포트/글로벌/` 맨 위 | 기다리지 않음 |
| 해석실 주간 묶음(12/19호부터, 1달 시험 — 석스님 12/19) | seoks-ledger `interp/week/<토>.md` — 없으면 드라이브 `AI/석코노미/interp/week/<토>.md`(12/19호가 이 경우)(계정 B 금 21:30, 이번 주 선 상위 5·어닝콜 주장 판정·놓침 요지 — `core/interp/README.md`), 수요일 `interp/claim/<D>.md`는 어닝콜 검증대 재료. 읽은 항목은 `python3 core/interp/tools/interp.py use <id> --verdict use\|part\|drop --where seokonomy:<토> --by 석코노미-1차\|2차` | 건너뜀 |
| 지난 호 소급 part 항목(12/26호 한 번 — 12/20 a-takeover 결정) | `core/interp/use.jsonl`에서 `where`가 `seokonomy:2026-12-19`이고 `by`에 '소급', `verdict: part`인 9건 — 드라이브 `AI/석코노미/interp/week/2026-12-19.md`의 그 항목. 다시 읽고 이번 호에 쓰면 `interp.py use … --where seokonomy:2026-12-26` | 건너뜀 |
| 참고 일감 결과 | 허브 `core/agents/tasks/out/<토8>-gem-sk-miss.*`·`<토8>-gem-sk-contra.*`(토 06:50) | 기다리지 않음 |
| 그록 X 묶음 | 허브 `core/agents/grokchat/x/<그 주 날짜>.md`·`.json`(`use: true`인 날만) | 건너뜀 |
| 그 주 일간지 | 허브 `core/brief/editions/<화~토>.json` — 겹치지 않게 보는 용도 | — |
| **특집(석스님 지정)** | 허브 `core/seokonomy/week/<토>-ask.json`(전략실이 석스님 지시로 미리 쓴 `ask` 탭 — SPEC 3-8) | 없으면 건너뜀. 있으면 정규 탭과 **따로** 붙이고(2절 5번), 정규 탭 주제는 평소대로 고르되 특집과 같은 주제는 고르지 않는다(12/18 석스님, FEEDBACK 21번) |
| 장부 | `core/seokonomy/questions.jsonl`·`principles.json`·`map.json`·`score/ledger.jsonl`·`select.json` | — |

> **12/26호 재료(듀엣 지시서 12/24, 전략실 반영 12/25)**: 「주간정리_20261224」(드라이브 문서 id `1NT2w8FcN6lsM6vx6cdeL0BHcIU5tU-SIvT3QOhk2leU`) **⑥절 문단 A~F**를 재료로 쓴다(1차 ④·2차 ⑥ 모두). 재배포 금지 자료라 문단을 통째로 옮기지 않고 논리·숫자를 우리 말로, 출처는 회사·날짜만. 수출통제 법안(S. 6088) 서명 여부는 12/22 기준이라 쓰기 전에 최신 소식을 한 번 확인한다.

**숫자 토큰(12/20 07:51 석스님 "이미 있는거에서 가져와야지")**: `nums` 칸마다 `tok`을 단다 — 매크로·시세는 풀 계열(`spx|d5|pct1`·`fred:…`), 실적 숫자는 실적 레이더 `radar:<티커>|<칸>|fmt`(칸 revenue·rev_yoy·rev_yoy_prev·gm·op_margin·eps·d1·d5·d1_excess, 수준 값은 num1. 최근 30일에 없는 회사는 가장 새 콜에서 찾고 출처에 발표일이 붙는다 — '지난 분기'가 붙었으면 글에도 그렇게 적는다), 리포트·소화 카드는 `card:<id>|nN`. 잠금 때 `weekly.py` fill_toks가 numfill로 값을 채운다(사람이 적은 v·d는 덮음). **원고를 쓰기 전에** 그 주에 쓸 회사 보도자료·공시·설명회·운용사 전망 숫자를 먼저 `core/data/facts.py add`로 공동 풀에 넣고 `fact:<id>|num0`으로 부른다(원문 한 줄에 그 숫자가 없으면 안 들어감, 형식은 그 파일 머리말. 한 번 넣으면 레이더·브리프도 씀, 넣은 파일은 원고와 함께 커밋). **계산값에도 `tok`을 단다**(12/26 석스님 "예외는 없어"): 계산 줄을 `core/seokonomy/num/<토>.spec.json`에 적고 `python3 core/seokonomy/tools/numcalc.py run <토>`로 값을 만든 뒤 `json:core/seokonomy/num/<토>.json#items.<칸>.value|last|num1`로 부른다(함수와 틀은 그 파일 머리말, 예는 `num/2026-12-26.*`). 단위와 + 부호는 문장에 적는다(`+{{nx_n5}}%`). 이을 자료가 없는 숫자는 쓰지 않거나 같은 뜻의 자동 숫자로 바꾼다. `tok` 없는 칸이 하나라도 있으면 일요일 공개가 멈춘다. 매크로·시세인데 풀에 없으면 수집 일감으로(전략실 `core/signal/hq/inbox/`). `tok` 없는 칸은 관문 gate_v3 ③숫자가 '손 숫자'로 세고 `core/seokonomy/token_rule.json` strict_from 판부터 막는다.

원문은 깊이석만 확인한다(실적 설명회 녹취·분기 보고서·공시, 3~5회). 원장·유료·글로벌 리서치는 숫자와 우리 말 요지만, 출처는 회사·날짜만.

## 2. 1차 차례 (토 08:35 → 11:00, 계정 B ④)

1. **반응 읽기**(편집장): 지메일 `[석코노미반응]` → `core/seokonomy/feedback.jsonl`에 `{"issue","at","react","line","tab"}` 한 줄씩 → `FEEDBACK.md` 지적 표에. 지메일 도구가 없으면 듀엣 편지함에 '반응 메일 옮겨 달라'.
2. **고르기 08:35~09:05**(편집장 — `prompts/editor.md` ①) → `core/seokonomy/week/<토>-pick.json`. 쉼이면 여기서 끝(`rest_line`).
3. **쓰기 09:05~10:30**(두 하위 자리 동시): 편집장 `prompts/editor.md` ② → `week/<토>-editor.json` · 깊이석 `prompts/writer.md` ① → `week/<토>-writer.json`.
4. **맞검수 10:30~10:45**: `week/<토>-grade-editor.json`·`-grade-writer.json`.
5. **마무리 1차 10:45~11:00**(`prompts/chief.md` ①) → `W/seokonomy.json` + `week/<토>-chief.json`. 엮은 뒤 특집 붙이기 `python3 core/seokonomy/tools/ask_merge.py W/seokonomy.json --sat <토>`(끝 코드 1이면 특집 없는 주) → 공부 초고 붙이기 `python3 core/seokonomy/tools/study_merge.py W/seokonomy.json --sat <토>`(끝 코드 1이면 공부 없이, 드라이브 초고면 `--draft <경로>`), 그리고 5절 검사 차례 1~4·6~8.
6. **페이블 채점**:
   ```
   python3 core/seokonomy/tools/judge_v3.py prompt W/seokonomy.json --sat <토>      # → check/judge-fable-<토>.prompt.md
   ```
   지시문을 하위 에이전트(model fable)에 그대로 넘기고 답 JSON을 `core/seokonomy/check/judge-fable-<토>.json`에 둔다. 80점 아래면 items로 한 번 고치고 다시 채점.
7. **윤문 셋**(12/27 석스님, 1/2 제작분부터): 11:00 1차 푸시 뒤 서버 `polish-open`이 11:20에 원고를 `core/polish/read/seokonomy.md`에 열고 제미나이에게 맡긴다. 뮤즈·피클은 각자 예약으로 읽는다(기한 토 21:30). 2차가 `polish_round.py show --stage week --date <토>`로 온 답을 보고 고른 것만 `polish_round.py put … --into core/seokonomy/hold/<토>/seokonomy.json`으로 넣는다. 안 온 답은 기다리지 않고, 나중에 오면 나간 판(`core/seokonomy/issues/<토>.json`)에 같은 `put`으로 넣고 `revisions`에 한 줄 적는다. **말투는 막는다**: `lock.py --pre --weekly`가 `core/polish/voice.py`에 걸린 문장이 하나라도 있으면 끝 코드 1이다.
7-1. **필수 확인표**(12/27 석스님 "윤문팀은 필수적으로 확인하게 하고", 1/2 제작분부터): 시작 전에 `core/polish/BOOK.md` 맨 앞 표를 읽고, 끝나면 `python3 core/polish/must.py blank > D/must-week.json`에 줄마다 "없음" 또는 "고침: 무엇을"을 적어 `python3 core/polish/must.py sign --app week --stage week --date <date> --who "윤문 기자" --file D/must-week.json`으로 남기고 `core/polish/signed/`를 함께 커밋한다. **없거나 빈 줄이 있으면 `weekly.py --pre`가 막는다.**
7-0. **윤문·반론 요청**: 원고를 드라이브 `AI/연합 모임/석코노미<토>`에 「석코노미<토>_원고」(탭별 `[탭id-번호 종류]` 머리표)로 올리고, 연합 모임 장부 대화 탭에 뮤즈(고칠 곳만 '머리표/원문/고친 문장/까닭' 표)·Dot(가장 약한 고리 셋, 반대 숫자·출처) 지시 한 줄씩 + 초인종 `[지휘:muse] 석코노미<토>윤문`·`[지휘:dot] 석코노미<토>반론`. 마감 토 22:00. 도구가 없으면 듀엣 편지함 `core/signal/duet/inbox/`에 같은 일감.
7-1. **공개 연습**(12/26부터): 5절 8·9번. 토요일 낮에 '연습 통과'까지 나와야 1차가 끝난다. 막히면 그 자리에서 고치고, 못 고치면 11:30 전에 까닭과 대안을 편지로 알린다.
8. **11:00 1차 푸시**(커밋 신원 hangseokemail-spec, `git pull --rebase` 먼저) — 같은 커밋에 1차 통과 기록 `W/passed1.json` = `{"sha256": "<sha256sum seokonomy.json>", "at": "<KST>", "by": "B ④"}`. 서버 `seokonomy-judge`가 11:05에 이 대기판으로 안티그래비티 채점을 묻는다.
8-1. **다른 앱이 본 것 읽기**(12/26부터, `core/share/README.md`): 사실(실적·매크로 발표·지수 종가)은 쓰기 전에도 `python3 core/share/facts.py tell <티커들> --as seokonomy`로 꼭 한 번 본다(받은 기록 `core/share/seen/told/`도 커밋). 의견은 1차를 푸시한 **뒤에** `python3 core/share/board.py read seokonomy --of W/seokonomy.json`. 고르기와 결론은 이것 때문에 바꾸지 않는다. 틀린 사실을 찾았을 때만 원자료를 확인하고 `answer`로 남긴 뒤 2차가 고치게 결과 편지에 적는다. `core/share/seen/`·`core/share/answers/` 푸시.
9. 끝: `python3 core/tools/claim.py release seokonomy-make-<토> --by "<예약 이름>"` → 8절 기록(작업 이름 `주간-1차`) → 결과 편지(`core/signal/hq/inbox/`)에 '1차 몇 시 푸시 · 페이블 점수 · 뮤즈·Dot 요청함' 한 줄.

## 3. 2차 차례 (일 05:00 → 06:30, 계정 A ⑥)
```
cd <허브> && git pull --rebase -q && python3 core/brief/tools/today.py --slot weekly        # 일요일이면 W = hold/<어제 토>/
python3 core/tools/claim.py take seokonomy-final-<토> --by "<예약 이름>" --ttl 100        # 1이면 다른 세션이 하는 중 — 끝
```
0. 특집 파일(`week/<토>-ask.json`)이 있는데 대기판에 `ask` 탭이 없으면 `ask_merge.py`로 붙인다.
1. 대기판이 없으면(1차 실패) 재료로 한 주(짧은 칼럼)와 길목만 — 얇은 호로 06:30까지.
2. **채점 합치기**: `python3 core/seokonomy/tools/judge_v3.py read --sat <토> || true` → `python3 core/seokonomy/tools/judge_v3.py combine --sat <토>`. revise면 items로 한 번 고쳐 쓰고 관문 → 페이블만 다시 → `combine --sat <토> --round 2`. 그래도 아래면 얇은 호.
3. **바깥 결과 읽기**(있는 것만, 기다리지 않음): 드라이브 「뮤즈결과_…」·Dot 반론(연합 모임 폴더·지휘 우편함 `[결과:muse]`·`[결과:dot]`), 참고 일감 `core/agents/tasks/out/<토8>-gem-sk-*`. 반영은 `prompts/chief.md` ② 그대로(고치기만).
3-0. **12/26호만**: 1절의 「주간정리_20261224」 ⑥절 문단 A~F가 대기판에 담겼는지 대조하고, 빠진 논리는 고치는 범위에서 우리 말로 채운다(안 쓴 문단은 결과 편지에 이유 한 줄).
3-1. **어닝콜 숫자 변경 확인**(12/20 석스님 결정 C): `core/seokonomy/check/earn-<토>.json`(서버 일 04:50 seokonomy-earn-drift)이 `drift`면, `in_article: true`인 회사만 기사 속 그 회사 숫자·문장을 `now` 값으로 맞춘다(새 내용을 보태지 않음 — 숫자만). 파일이 없거나 `ok`면 건너뜀.
4. **장부 넣기**(관문 통과 뒤): `principles.json`·`map.json`·`questions.jsonl`(`chief.json` `ledger_updates.applied: true`).
5. 5절 검사 차례 전부(9번 공개 연습 '통과'까지) → **06:30까지 마지막 푸시** — 같은 커밋에 통과본 지문 `W/passed.json` = `{"sha256", "at", "by": "A ⑥"}`. 06:30이 넘으면 고친 데까지 푸시하고 끝(06:40 뒤에는 푸시하지 않는다). 06:30 뒤 늦은 수정은 대기판을 덮지 말고 `W/late.json`(후보)로만.
5-1. **전략실에 공개 보고(12/20 08:09 석스님 "공개전에 전략실에 보고 필수.. 전략실 허락 없이 올리는건 안됨")**: 마지막 푸시 바로 뒤 `python3 core/tools/publish.py ask seokonomy --push` — 잠그고, 잠근 판을 화면에 띄워 글자 맞춤(들쭉)을 재고, `core/publish/req/seokonomy-<토>.json`에 보고한다. 1~2분 안에 전략실 승인기가 관문을 다시 돌리고 읽은 뒤 `core/publish/ok/`에 허락·보류를 쓴다. 관문 셋(잠금 관문·숫자 대조·들쭉 0) 가운데 하나라도 걸리면 보류다 — 까닭은 ok 파일의 note. 고친 뒤에는 `locked/<토>.json`을 지우고 다시 ask(지문이 바뀌면 앞 허락은 안 통한다). **ok·stop·down 파일은 쓰지도 지우지도 않는다(전략실만).**
6. 결과 편지에 '몇 시 끝 · 채점 두 자리 점수 · 반론 고리별 판정 · 윤문 받음/버림' 한 줄. 8절 기록(작업 이름 `주간-2차`). 2차 claim은 풀지 않는다(만료까지 둔다).

## 4. 점검 (일 06:31, 계정 A ⑤)
- 대기판 지문이 `passed.json`과 같으면 그 판을, 다르면 지문 판으로 되돌린다.
- 06:38 사전 검사 직전에 `W/late.json`(06:40 접수 마감)을 한 번 더 본다 — 있으면 5절 검사를 돌려 통과할 때만 대기판을 바꾸고, 바꿀 때마다 `passed.json`을 실제 대기판 지문으로 다시 쓴다.
- `passed.json`이 없거나(⑥ 실패) 지문 판이 검사에 떨어지면 1차 통과판으로 되돌린다: `git show <passed1 커밋>:core/seokonomy/hold/<토>/seokonomy.json`(커밋은 `git log -1 --format=%H -- core/seokonomy/hold/<토>/passed1.json`).
- 대기판이 없으면 잠그지 않는다(휴간 — 서버 알림 몫).

- **끝에서 스스로 발행한다(12/20 석스님 "각 앱이 자체적으로 올리도록 해")**: 위 확인이 다 끝나면 06:45쯤
  `python3 core/tools/publish.py run seokonomy --wait 35 --push` — 전략실 허락(`core/publish/ok/seokonomy-<토>.json`)과 06:57을 기다렸다가 공개 → 커밋·푸시 → 배포 깨우기를 한 번에. 끝 코드 0이면 나간 것, 5면 허락이 아직이거나 보류(ok 파일 note를 보고 고칠 것이면 고쳐 다시 ask, 허락이 늦게 오면 서버가 바로 냄), 6이면 전략실이 멈춘 판(그대로 끝), 1이면 찍힌 까닭을 고쳐 한 번 더(검사를 건너뛰는 `--allow`·`--force`는 붙이지 않는다), 그래도 막히면 hq 편지 즉시. 결과 편지에 '공개 몇 시' 한 줄.

서버 06:50 `seokonomy-lock`·06:57 `seokonomy-release`는 예비다(이미 나갔으면 건너뜀). 07:10이 지나도 안 나가 있으면 깃허브 예비 신호선의 `publish.py watch`가 대신 낸다. 07:05 `seokonomy-eval`은 그대로.

## 5. 검사 차례 (기준은 SPEC 10절)
```
python3 core/seokonomy/tools/refs_auto.py W/seokonomy.json --extra /tmp/global-refs.json   # 1 꼬리표 → [n]·refs (비공개 목록은 /tmp에만)
python3 core/seokonomy/tools/gate_v3.py W/seokonomy.json --sat <토>                         # 2 관문 실패 0
python3 core/seokonomy/tools/test_v3.py                                                      # 3 코드 시험 통과
#   4 채점 — 2절 6번(1차)·3절 2번(2차)
node core/seokonomy/tools/refs_lock.mjs W/seokonomy.json                     # 5 원문 주소 잠금
python3 core/seokonomy/tools/screen_v3.py --root <사본> --issue <토>                        # 6 화면 걸림 0
python3 core/brief/tools/lock.py --pre --weekly                                              # 7 잠금 전 검사 0
python3 core/seokonomy/tools/numcalc.py check <토>                                           # 8 계산값 다시 계산, 다름 0
python3 core/seokonomy/tools/rehearse.py <토>                                                # 9 공개 연습, 마지막 줄 '연습 통과'
```
- 1: 해외 리서치 목록은 제작 대화가 드라이브 '글로벌' 폴더를 읽어 `[{broker,date,title,url}]`로 `/tmp/global-refs.json`에만 쓴다. '못 찾음·후보 여럿' 줄만 사람이 본다.
- 9: 9 앞에 글자 맞춤을 잰다. `core/heavy/req/<YYYYMMDD-HHMM>-seokonomy-textfit.json`에 `{"name":"seokonomy_textfit","args":"--sat <토>","home_failed":"깃허브에서만 돌림"}`를 푸시하면 5~8분 뒤 `core/seokonomy/check/textfit-<토>.json`이 온다. 0이 아니면 문장을 고치고 다시 잰다. **글이나 숫자를 한 글자라도 고치면 글자 맞춤부터 9까지 다시 한다.** '연습 통과'가 나오기 전에는 1차도 2차도 끝난 것이 아니다(12/26 석스님 "앞으론 이런 일 없게 미리미리 잘하자").
- 5: 공개 열쇠로 잠근다(비밀번호 필요 없음). 안 해도 서버 seokonomy-refs가 일 06:44에 대기판에 꼬리표 → 번호 → 잠금을 한다.
- 6: `screen_v3.py`는 공개 폴더의 호를 연다. 대기판은 임시 사본에서 연다:
  ```
  T=$(mktemp -d) && rsync -a --exclude .git ./ "$T"/ && cp W/seokonomy.json "$T"/core/seokonomy/issues/<토>.json
  python3 - "$T" <토> <<'E'
  import json,sys; p=sys.argv[1]+'/core/seokonomy/issues/index.json'; d=json.load(open(p)); s=sys.argv[2]
  d['issues']=[{'issue':0,'date':s,'headline':'','summary':'','v':3}]+[x for x in d['issues'] if x.get('date')!=s]; json.dump(d,open(p,'w'),ensure_ascii=False)
  E
  python3 core/seokonomy/tools/screen_v3.py --root "$T" --issue <토>
  ```

## 6. 깊이 예비 후보 + 공부 초고 (목 21:03, 계정 B ②)
- 입력: 드라이브 `AI/석코노미/week/<이번 토>/<토>-mid.json`(서버 목 20:50), 없으면 허브 공개 재료 + 같은 날 18:13 글로벌 리서치 주간정리. 원문은 다시 열지 않는다(검색 10회 안).
- 출력: 드라이브 `AI/석코노미/week/<이번 토>/depth-mid.md` — 후보 셋, SPEC 8절 틀(점·선·면, 탈락 기준, 100점)로 매긴 점수 순. 후보마다 가장 비슷한 일간지 결론 한 문장(날짜)과 그 결론에 없는 연결 하나. 리포트 한 편만 읽어도 같은 결론이 나는 후보는 뺀다.
- **12/17 정식화(편지 20261217-2121)**: ① 서버 `<토>-mid.json`이 드라이브에 없으면 글로벌 리서치 json·주간정리만으로 진행해도 된다(없다고 멈추지 않고 결과 편지에 '없음' 한 줄). ② 겹쳐 읽기·세 산업 중간 초안은 `street-mid.md`에 정식 출력(`depth-mid.md`는 그중 후보 절). 둘 다 후보일 뿐 발행 글이 아니다. ③ 토 ④는 시총·마이크론 같은 날짜 지난 값을 새 수집값으로 바꾼다.
- 드라이브 쓰기가 안 되면 허브에 두지 말고 `core/signal/hq/inbox/`에 '드라이브 쓰기 막힘' 편지만. 22:30 뒤 무거운 작업 금지.
- **이어서 공부 초고**(12/17 석스님 — SPEC 3-7절): `core/seokonomy/prompts/study.md` 차례 그대로. 업종은 `python3 core/seokonomy/tools/study_pick.py --sat <이번 토> --write`가 고른다. 출력 허브 `core/seokonomy/week/<이번 토>-study.json`(발행될 글이라 공개 저장소에 둬도 된다 — 보유·비중·주소 없음). 깊이 예비 후보가 늦어지면 공부는 22:30까지 되는 데까지, 못 끝내면 쓰지 않는다(그 주는 공부 탭 없이).

## 7. 예약 지시문 (계정 B 「석코노미 ④ 제작」 — cron `CRON_TZ=Asia/Seoul 35 8 * * 6`)
```
너는 석코노미 제작 1차다. 한국어로만 쓴다. 질문하지 말고 끝까지. 키·비밀번호·보유 종목은 어디에도 쓰지 않는다.
허브 hangseokemail-spec/hangseokemail-spec.github.io 를 push로 붙여 얕게 받고 core/seokonomy/SPEC.md 와 core/brief/RUN-weekly.md 를 읽고 RUN-weekly 0~2절 그대로 한다.
원고는 v3(JSON "v": 3, 탭 여섯 — 한 주·깊이·겹쳐 읽기·세 산업·길목·공부, 공부는 목요일 초고를 study_merge.py로 붙임, 원문 꼬리표 [@…])만 만든다.
토 11:00까지 1차를 core/seokonomy/hold/<오늘>/seokonomy.json 에 둔다 — 2차는 계정 A ⑥(일 05:00~06:30), 계정 A ⑤가 `publish.py run seokonomy`로 잠그고 06:57에 공개(서버는 예비), 07:00 발행.
끝: runlog 기록 + core/agents/CAPACITY.md 한 줄. 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 8. 시험 모드 · 끝 기록
- `core/brief/rehearsal/ON`이 있으면 `W`가 `core/brief/rehearsal/<토>/` — 여기에만 쓴다. `core/seokonomy/` 공개·잠금은 건드리지 않는다. 자리를 하나로 줄여도 된다. 끝나면 `ON`을 지운다(켠 세션 몫). runlog 작업 이름 `주간-시험`.
- 기록:
  ```
  python3 core/tools/runlog.py add seokonomy 주간 "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …      # 자리마다, 도구가 알려 준 값만
  python3 core/tools/runlog.py run seokonomy 주간 --start HH:MM --end HH:MM --missing <빈 칸 수>
  ```
  `core/agents/CAPACITY.md`에 'B 석코노미 제작 <토> ≈ N%'(2차는 A) 한 줄. 문제는 `core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-석코노미.md`(무엇·왜·대안).
- 만들다가 추천 포트(`core/wealth/ports/` 최신 명세) 종목에 큰 변화(전망 하향·규제·사고·국면 바뀜)를 보면 `core/b/inbox/<시각>-추천-포트-점검-브리프신호.md` 한 장(무엇을 봤나·출처·날짜, 할 일 = `core/wealth/JUDGE.md` 13절). 판을 늦추지 않는다.
