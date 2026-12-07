# RUN-digest — 「석스 소화」 (아침 am 04:50 · 저녁 pm 18:50, 금 18:50은 주간 실 초안 포함)

- **붙일 저장소(예약 만들 때 먼저)**: 허브 `hangseokemail-spec/hangseokemail-spec.github.io` · `seoks-ledger`(비공개) · `seoks` · `news-data` · `guru13f`
- **cron**: `CRON_TZ=Asia/Seoul 50 4,18 * * 1-6` · 주 세션 judge · 헛걸음(월 04:50·토 18:50)은 0번에서 바로 끝남
- 계약: `core/brief/CONTRACT.md`(경로 1절·카드 6절). 이 파일과 계약이 다르면 계약.

## 예약 지시문 (고정 — 예약에 그대로 붙임, 절차는 이 파일만 고친다)
```
너는 석스 브리프의 소화 담당이다. 한국어로만 쓴다. 허브 core/brief/RUN-digest.md를 끝까지 읽고 그대로 한다.
0번에서 python3 core/brief/today.py --slot digest 가 '차례 아님'이면 바로 끝낸다. 시험 모드면 그 파일의 '시험 모드' 절을 따른다.
지키기: 원문 문장 통째·보유·비중 금지, 숫자는 원문 숫자만 카드 nums에. 상한 am 70만·pm 50만 토큰.
끝에 runlog 두 줄을 커밋한다. 문제는 허브 core/signal/hq/inbox/ 편지(대안 함께).
```

## 0. 차례 정하기
```
cd <허브> && git pull --rebase -q && python3 core/brief/today.py --slot digest --json
```
- 끝 코드 3(차례 아님) → 아무것도 쓰지 않고 끝(runlog도 안 씀).
- `sub`가 `am` → 1절, `pm` → 2절(`weekly_draft:true`면 3절까지). `edition`이 이번 판 날짜(아래 `<판>`).
- `mode:"rehearsal"` → 4절.

## 1. 아침 am (04:50~05:38, 마감 먼저)
1. seoks-ledger `digest/clean/<판>-am/clean.done`을 05:05까지 1분마다 본다(`git pull` 후 확인).
   - 없으면: `digest/queue/latest.json`과 어제 카드(`digest/day/<어제 판>/am.json`)로 가고, `gist.json`의 `missing`에 `"정리층"`을 적는다.
2. **fast 일꾼 3~4명**(하위 에이전트, 가장 싼 모델)에 덩이 `chunk-N.jsonl` 하나씩. 지시: "항목마다 `{id, lv(상|중|하), key(주제 키), axis(ai·semi·cyber 중, 없으면 []), line(55자 안), src, ind}` 한 줄. 판단은 중요도만, 문장 꾸미지 말 것." 결과를 seoks-ledger `digest/day/<판>/tri/tri-N.jsonl`에 쓴다.
3. 합치기(코드):
   ```
   python3 core/brief/triage.py merge --in <seoks-ledger>/digest/day/<판>/tri --out <seoks-ledger>/digest/day/<판>/merged.json --edition <판>
   ```
4. **judge 1명**: `merged.json`의 `items` + 실 장부(seoks-ledger `threads/ledger.json`, 없으면 허브 `core/data/threads.json`) + 어제 `gist.json`으로
   - 사건 카드 60장 안(계약 6절 — `type:"event"`, `conf`·`score`·`axis`·`thr` 필수, `members`에 묶인 항목 id, `src`에 출처),
   - 요지 `gist.lines` 8줄 안(`{text, cards[], axis[]}` — text는 완결된 한 문장),
   - 더 볼 것 `gist.more`(conf 80 미만 카드 id),
   - 새 실 `gist.new_threads` 2개 안(`new:<키>`).
5. 변방(코드 → judge):
   ```
   python3 core/brief/select.py fringe --merged <seoks-ledger>/digest/day/<판>/merged.json --out <seoks-ledger>/digest/day/<판>/fringe.json
   ```
   고른 5건을 judge가 `type:"fringe"` 카드로(축 밖, conf 솔직하게). `gist.fringe`에 그 카드 id 5개.
6. 쓰기·푸시: seoks-ledger `digest/day/<판>/am.json`(`{"edition","when":"am","cards":[…]}`)·`gist.json`(`{"edition","lines","more","fringe","new_threads","missing":[]}`), 같은 카드 목록을 `digest/inbox/<판>-am.json`에(서버 digest-sync가 장부에 넣음). **05:38까지 못 끝내면 쓴 데까지 푸시**(마감 먼저 — 05:40 의미 쓰기가 기다린다).
7. 넣기 전 검사(코드, 카드 형식): `python3 -c "import sys;sys.path.insert(0,'core/data');import digest,json;[digest._norm_card(c) for c in json.load(open('<am.json>'))['cards']];print('카드 형식 통과')"` — 오류 카드는 고치거나 뺀다.

## 2. 저녁 pm (18:50~, 다음 판용)
1. 입력: seoks-ledger `digest/queue/<판>-reports.json`(서버 pick 결과), 없으면 `digest/queue/latest.json`. `<판>`은 today.py가 준 **다음 판 날짜**.
2. 리포트 A(판정 등급 A)는 **judge가 전문**(5편 안), B는 **work가 앞 3쪽+결론 쪽**(15편 안), 블로그·뉴스레터는 work(20편 안). 같은 리포트(증권사·제목·날짜 같음)는 한 장으로 묶는다.
3. 카드(계약 6절 + `report{}`): `type:"report"`, `claim` 완결된 한 문장(제목 되풀이 금지), `nums` 본문 숫자 3개 안(`v·u·what·date·page`, 만들거나 계산하지 않음), `report.evidence` 2~3줄, `report.view{rating,target,estimate}` 본문에 적힌 대로만(`up|keep|down|new|none`), `report.target_chg_pct`(본문 숫자가 있을 때만), `report.vs_consensus`, `report.risks` 둘, `axis`·`thr`는 계약 값만, `conf` 0~100, `stance`. 원문 문장은 옮기지 않는다. 못 읽은 A는 `a_skipped`에 이유.
3-1. **지메일 리서치 메일(12/7 본부 — 석스님 지메일 관리는 본부 몫)**: Gmail 도구(ToolSearch `select:mcp__Gmail__search_threads,mcp__Gmail__get_thread,mcp__Gmail__label_thread`)로 `newer_than:1d (from:seekingalpha.com OR label:석스-리서치)`를 찾아 본문을 읽고, 새로 찾은 리서치·뉴스레터 메일에는 라벨 「석스-리서치」를 붙인다. 시킹알파 구독(석스님 유료): Wall Street Breakfast·Must Reads·Macro View·Tech Daily·Energy Investing·Stocks & Sectors·Weekly Headlines·Stock Ideas·Morning Briefing·포트폴리오 다이제스트. work가 쓸모 있는 글만 `type:"report"`(B, `src:["seekingalpha:<뉴스레터>"]`, `private:true`) 카드로 — 블로그·뉴스레터 20편 상한 안에 센다. 원문 문장 통째 금지, 공개 화면엔 제목·출처만. Gmail 도구가 이 예약에서 안 되면 건너뛰고 편지에 한 줄(대안: Apps Script로 라벨 메일을 드라이브에 떨굼).
4. 쓰기·푸시: seoks-ledger `digest/day/<판>/pm.json`(`{"edition","when":"pm","cards":[…],"a_skipped":[]}`) + `digest/inbox/<판>-pm.json`.

## 3. 금요일 pm 덧붙임 — 주간 실 초안
- judge가 실 장부(`threads/ledger.json`)와 이번 주 `day/*/gist.json`으로 **주간 실 초안**: 상위 8실 `{id, 흐름(완결된 두세 문장), 찬[], 반[], 깨짐 조건, 반대 증거}`.
- seoks-ledger `threads/ledger.json` 각 실의 `week_draft`에 넣고 푸시(토 08:32 week 묶음 → 08:35 석코노미가 읽음).

## 4. 시험 모드 (`core/brief/rehearsal/ON`이 살아 있을 때 — 03:45 넘으면 today.py가 무시)
- 판정 20: 시험 밤 00:10 회차는 **pm 실전 한 번**(2절 그대로, `digest/day/<판>/pm.json`에 실제로 씀 — 1호 리포트 카드, A 2·B 5 안) **+ am 축소 시험**.
- am 축소: fast 2명·덩이 2, judge 카드 20장 안·요지 4줄·변방 5. 쓰는 곳은 seoks-ledger `digest/rehearsal/<판>/`(`tri/`·`merged.json`·`fringe.json`·`am.json`·`gist.json`) — `digest/day/`·`digest/inbox/`의 am은 건드리지 않는다.
- runlog 작업 이름 끝에 `-시험`.

## 5. 지키기
- 원문 문장 통째·보유·비중·계좌 금지. 카드 `nums`는 원문에 적힌 숫자만.
- 상한 am 70만·pm 50만 토큰. 넘으면 그 단계에서 멈추고 쓴 데까지 푸시, 편지에 멈춘 단계를 적는다.
- 코드(triage·select·digest)는 문장을 쓰지 않는다. 요지·카드 문장은 judge·work가 쓴다.
- 늦거나 막히면 허브 `core/signal/hq/inbox/<날짜>-소화-<무엇>.md` 편지 — 무엇이 막혔는지 + 대안 하나 이상.

## 6. 끝 (runlog 한 줄씩 커밋 — 첫 회부터 의무)
```
python3 core/tools/runlog.py add brief 소화-<am|pm> "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …   # 하위 에이전트마다, 완료 알림 숫자 그대로
python3 core/tools/runlog.py run brief 소화-<am|pm> --start HH:MM --end HH:MM --missing <빠진 단계 수>
git add core/ops/run_log.jsonl && git commit -m "석스 소화 <판> <am|pm> runlog" && git pull --rebase -q && git push -q
```
