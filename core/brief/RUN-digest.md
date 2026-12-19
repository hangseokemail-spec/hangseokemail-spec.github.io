# RUN-digest — 예약 ① 「석스 소화」 절차 (원본, 2026-12-07 B 공정)

지시문은 고정이고 절차는 이 파일만 고친다. 경로·칸 이름은 `core/brief/CONTRACT.md`가 원본(이 파일과 다르면 계약서). 한국어로만.

## 예약 지시문 (그대로 붙임 — cron `CRON_TZ=Asia/Seoul 50 4,18 * * 1-6`, 주 세션 judge, 저장소 허브·seoks-ledger·seoks·news-data·guru13f)
```
너는 석스 브리프의 소화 담당이다. 한국어로만 쓴다. 허브 core/brief/RUN-digest.md를 끝까지 읽고 그대로 한다.
0) python3 core/brief/tools/today.py --slot digest 의 digest 칸으로 정한다: am · pm · none(바로 끝). 끝 코드 3이면 끝.
그다음 RUN-digest.md의 am 또는 pm 절차를 따른다. 원문 문장 통째·보유·비중 금지, nums는 원문 숫자만.
끝: runlog.py add·run 줄 커밋. 문제는 core/signal/hq/inbox/ 편지(대안 함께).
```

## 0. 공통
- **선점 먼저(중복 예약 막기, 2026-12-07 신호 수신기 — 브리프 시험회차 편지)**: 판정 바로 뒤, 아무것도 쓰기 전에 `python3 core/tools/claim.py take brief-digest-<date>-<am|pm> --by "<예약 id 또는 이름>" --ttl 90` — 끝 코드 1이면 같은 시각의 다른 예약(소화)이 이미 잡았으니 **아무것도 쓰지 않고 끝낸다**. 옛 예약과 새 예약이 함께 켜져 있어도 먼저 잡은 한 세션만 진행한다. 시험 모드는 키 끝에 `-rehearsal`.
- 자리: 허브 = 이 저장소, 장부 = seoks-ledger(비공개). 아래 `L/` = seoks-ledger 뿌리. 환경 `LEDGER_DIR`에 그 경로를 넣고 시작한다(`export LEDGER_DIR=<seoks-ledger 경로>` — triage·brief_select·lock이 같이 읽음).
- 판정: `python3 core/brief/tools/today.py --slot digest` → JSON. `digest`=am|pm|none, `date`, pm이면 `for`(만드는 판 날짜)·`weekly_draft`(금요일), `rehearsal`(시험 모드)·`until`.
- **시험 모드**(`rehearsal:true`, 허브 `core/brief/rehearsal/ON`이 있고 03:45 전): am 결과는 `L/digest/rehearsal/<date>/`에만 쓴다(실전 `day/`·`inbox/`는 건드리지 않음). 12/8판 실전 pm(판정 20)은 **12/7 밤에 이미 들어갔다**(`L/digest/day/2026-12-08/pm.json` 리포트 카드 27장 — A 10·B 17) — 다시 돌리지 않고 아래 '이미 만든 카드 건너뛰기'만 따른다 → am 축소(덩이 2, fast 2명).
- 카드 칸은 계약 8절(digest.py 확장과 같음): `event_id·type·cls(기업·산업·매크로·전략·기타 다섯만)·claim·nums[{v,u,what,date,src,page}]·syms·inds·axis(ai·semi·cyber만, 축 밖은 [])·thr(core/data/threads.json id·win-<창문>·new:이름, 새 실 하루 2개)·window·conf(0~100)·score(0~100)·stance(bull|bear|neutral)·src[{name,url,grade,src_key}]·members·valid_until·by`. 리포트는 `report{rid,grade,broker,analyst,title,date,pages,thesis,evidence[],view{rating,target,estimate},target_chg_pct,vs_consensus,risks[],read,url,drive}`, 값은 `up·keep·down·new·none`.
- **열쇠 칸 셋(12/8 O-hq-점선면 4)**: `hits[{to, dir}]`만 카드 쓰는 쪽이 단다 — to는 `core/thesis/indicators.json`의 지표 id(예 `semi.dram`, `ai.capex_ocf`) 또는 비공개 생각 장부 B#, dir은 `+`(논리를 밀어 줌)·`-`(깨짐 쪽으로 당김). 닿는 지표가 없으면 빈 배열(억지로 달지 않음). 사전 밖 id는 digest.py가 버린다. `known_at`(사건 원장에서 복사)·`w`(등급×화자×나이, WEIGHTS.md)는 **코드가 채우니 쓰지 않는다**. 지난 회차를 메우는 카드는 `backfill_for: "<날짜>-<am|pm>"` — 그 묶음에 들어가고 묶음이 다시 만들어진다.
- **앞뒤 주장 칸 `lead`(12/9 뇌 로직 — final.md 3-2, 판정 12/9 19:00)**: 원문이 "A가 B에 앞선다/이어진다"를 **직접 말할 때만** `lead{from,to,sign,lag,quote}`를 단다 — from·to = 계열·지표·종목 이름(예 `dram:ddr5_16gb_spot`→`dram:server_rdimm_contract`), sign `+`(같은 방향)·`-`(반대), lag = 원문 시차("1분기"·"6주", **3개월 넘으면 달지 않음**), quote = 그 주장 원문 요지 한 줄. 추론으로 달지 않는다. **부정문("선행하지 않는다"·"앞서지 않는다"·"이어지지 않는다")은 앞뒤 주장이 아니다** — 달지 않는다(digest.py가 버림). `root`·`taint`·`ts_pub`은 **코드가 채우니 쓰지 않는다**: root는 같은 발행처(src_key와 그 도메인)를 한 뿌리로, 텔레그램·유튜브·X·네이버 블로그 같은 플랫폼 주소는 채널·작성자 단위로 센다 — `src[]`에 원문 주소(url)를 그대로 둔다. 옮긴 글이면 `orig`에 원 출처 url만. 발행 시각을 모르면 비워 둔다(막히지 않고 '시각 모름' — 시기 판정에서만 빠짐).
- **논리 칸 `view`(12/10부터, D-hq-2026-12-09-6 — 석스님 12/9 18:35)**: 카드마다 0~3 — 0 사실·시황 나열 / 1 해석 한 줄 / 2 지금 상황에서 무엇이 왜 움직이는지(기전) / 3 기전 + 앞으로 무엇이 일어날지(조건·시기·틀리는 조건 중 하나 이상). 원문 글쓴이의 논리를 매기는 칸이다(우리 해석 아님, 맞든 틀리든). view 3이면 원문 전망을 `lead{from,to,sign,lag}`로 적는다(lag ≤ 3개월). triage 재료 줄의 `논N·지정` 표시는 1차 분류값 — 원문을 보고 고쳐 단다. 텔레그램 지정 방(`core/brief/pick_rooms.json` — 루팡·소수의견·이그전·카리스석스) 글은 `src[].name`에 방 이름을 그대로 둔다(가산이 이름으로 붙음). **이그전 글(12/9 18:46 석스님 "링크도 열어서 내용 꼼꼼하게")**: 재료 줄의 `[링크 …]`는 수집이 연 링크 본문 앞부분이다 — news-data `data/raw/<날짜>/telegram.json`의 그 글 `links[].text`를 끝까지 읽고, `ok:false`(못 읽음)인 링크는 직접 연다(WebFetch). 카드에는 링크 속 숫자·논리를 근거로 적고 `src[]`에 링크 주소도 넣는다.
- **이웃 블로그 6곳 — 매 회차(am·pm) 빠짐없이 카드로(12/9 18:49 석스님 "블로그 글 모으라고 내 이웃목록 주지 않았어? 그거 모으고 있어?" — 12/2부터 RSS로 모으기만 하고 카드 0장이던 구멍)**: 시작할 때 `python3 core/data/feed_blogs.py pending 36`(12/19부터 클라우드에서도 됨 — 원장이 비면 RSS로 로컬 원장을 먼저 채움, status.json은 안 건드림) → 아직 카드 없는 메르·매크로 비욘드(성상현)·오일전문가·이그전·군포금융치료센터·이것 또한 지나가리라 새 글(본문 `text`, 이그전은 글 속 링크 본문 `links[]`). 글마다 본문을 끝까지 읽고 카드 하나(`type:"blog"`, `cls` 다섯 중, `src[{name: channel, url: link, grade:'C', src_key:'blog:<아이디>'}]`, `event_id`=사건 id, `view`·`lead` 위 기준). `text`가 비었으면(12/9 전에 들어온 글·본문 실패) 링크를 직접 연다(WebFetch). 이그전 `links[]` 중 `ok:false`도 직접 연다. 투자와 무관한 글(일상·공지)은 카드 대신 `pm.json`/`am.json` `discarded`에 이유 한 줄. 블로그 상한(20) 안에서 이 6곳이 먼저 — 지메일 뉴스레터 카드는 그 뒤.
- 상한(digest.py가 넣을 때 자름): event 60 · report A 5 · B 15 · blog 20 · fringe 5 · gist 3 /일. 토큰 상한 am 70만·pm 50만 — 넘으면 그 단계에서 멈추고 쓴 데까지 푸시, runlog `--note '상한'`.
- **이미 만든 카드 건너뛰기(모든 회차)**: 쓰기 전에 그 날짜 `L/digest/day/<날짜>/am.json`·`pm.json`이 있으면 먼저 읽어 `event_id`·`report.rid`·`members` 집합을 만든다. 입력 항목이 그 집합에 있으면 **원문을 다시 열지 않고 건너뛴다**(같은 리포트를 증권사·제목·날짜로 묶은 것도 같은 것으로 본다). 새 카드는 **덧붙이고**(파일을 통째로 갈지 않음), 상한은 이미 든 카드까지 세어 남은 자리만 쓴다. 단 **밀린 몫 메움 카드**(`backfill:true`, 12/7 메움분은 `by`에 '자료 채우기')는 상한 셈에서 뺀다(선생님 12/7 '대안1') — 예: 12/8판 pm의 메움 27장(A 10·B 17)은 셈에 안 들어 A 5·B 15 자리가 그대로 남는다(12/7 시험 회차가 A 2·B 5를 이미 씀 → 남은 자리 A 3·B 10). 밀린 몫을 메우는 회차는 카드마다 `backfill:true`를 넣는다.
- 넣기: 카드 배열을 `L/digest/inbox/<date>-<am|pm>-cards.json`에 두면 서버 digest-sync가 장부에 넣는다(`core/data/digest.py sync`). 같은 내용을 `L/digest/day/<date>/am.json`(또는 `pm.json`) `{"date","when","cards":[…]}`로도 둔다 — 의미 쓰기·판단·선정 코드가 이 파일을 읽는다.

## 1. am (화~토 04:50, 마감 05:38)
1. **정리층 기다리기**: `L/digest/clean/<date>-am/clean.done`을 05:05까지 1분마다(`git -C $LEDGER_DIR pull -q`). 없으면 덩이 대신 `L/digest/queue/latest.json`의 items와 어제 `day/<어제>/am.json` 카드로 가고 gist `missing`에 `"정리층"`을 적는다.
   - **X 늦게 들어온 날(12/19 — 그록 X는 04:35~05:40 도착, 정리층은 03:4x)**: clean.done이 있으면 news-data를 `git pull -q` 한 뒤 `python3 core/runner/brief_clean.py --nd <news-data> --ledger $LEDGER_DIR --date <date> --x-late --any-time` 한 번 — 덩이에 X가 0줄이고 X 원자료가 있을 때만 덩이를 다시 만들고(아니면 '할 일 없음'), 다시 만들었으면 `digest/clean/<date>-am`을 다른 쓰기와 함께 커밋한다. 2번 분류는 그다음.
2. **fast 분류**: `python3 core/brief/tools/triage.py prompts --date <date>` → 덩이마다 지시문 하나. fast 일꾼 3~4명(덩이 하나씩, 모델 fast)에게 그대로 준다. 결과 `L/digest/day/<date>/triage/cls-N.tsv` (`id<TAB>축<TAB>상|중|하<TAB>주제`). 시험 모드는 덩이 2개만.
3. **합치기**: `python3 core/brief/tools/triage.py merge --date <date>` → `triage/judge_input.txt`(judge 몫)·`merged.json`(변방 재료). 출력의 `missing_chunks`가 있으면 gist `missing`에 `"덩이 N"`.
4. **judge 1명**(이 세션 또는 judge 일꾼): `judge_input.txt` + `L/digest/threads/ledger.json`(실 장부, 없으면 `core/data/threads.json`) + 어제 `gist.json`만 읽고
   - 사건 카드 60장 안(`type:"event"`, `conf·score·axis·thr` 필수, 같은 사건은 `members`로 묶음, 숫자는 원문 숫자만 `nums`에),
   - 요지 `gist.json` = `{"date","lines":[{text,cards,axis}](8줄 안),"more":[conf 80 미만 카드 id],"fringe":[],"new_threads":[2개 안],"missing":[]}`.
   - 축 밖 사건(매크로·정책·지정학·에너지·소비·바이오·중국·유럽일본)을 낮게 매기지 않는다 — score를 정직하게(선정 코드가 매크로·지정학 1건과 대장 업종 기사를 중요도 순으로 고른다, 판 날짜별 규칙 `core/brief/rules_by_date.json`).
5. **변방 5**: `python3 core/brief/tools/brief_select.py fringe --date <date> --out L/digest/day/<date>/triage/fringe.json` → judge가 5건을 `type:"fringe"` 카드로(원글을 직접 읽고 한 줄 claim). gist `fringe`에 그 id 5개.
6. **쓰기·푸시**: `day/<date>/am.json`·`gist.json`, `inbox/<date>-am-cards.json`(사건+변방). 05:38까지 못 끝내면 **쓴 데까지 푸시**(마감 먼저). 시험 모드는 `L/digest/rehearsal/<date>/`에 같은 이름으로.

## 2. pm (월~금 18:50 — `for` 판용)
0. **(4판 12/9 19:13) 리포트 거르기는 이제 모으는 문(report-pick)이 한다** — 국내용은 리포트함에 오지 않고, 대학 리서치도 그 문으로 들어온다. pm은 카드만 옮기고 리포트함 원문을 열어 거르지 않는다(아래 0번은 문을 거치지 않고 들어온 것 — 석스님이 직접 넣은 PDF·SMIC 크롬 예약분 — 에만).
   **★ 리포트 거르기 — 읽기 전에 먼저(석스님 결정 2026-12-08 19:30·19:40, 이 줄이 아래 상한·순서보다 우선)**: "리포트를 소화할 땐 20페이지를 넘고 미국 주식이 포함되거나 미국이 기준이 되는 리포트만 봐. 국내 주식에 대한 내용 비중이 크다면 보지 말고 폐기해." · "아무리 좋은 리포트라도 2~3주가 지나면 산업 전망이나 밸류체인 얘기를 제외하고는 별 의미 없어."
   - ① **20쪽 넘는 것만** — 쪽수(pdfinfo·수집 장부 `pages`)만 보고 20쪽 이하면 원문을 열지 않고 폐기. 일간·주간 시황물은 대개 여기서 빠진다.
   - ② **미국 주식이 들었거나 미국이 기준인 것만** — 목차·앞쪽으로 판정, 무게가 국내 주식(코스피·국내 업종·국내 종목)에 있으면 폐기. 제목만으로 국내가 분명하면(국내 업종 전망·국내 종목) 열지 않고 폐기.
   - ③ **시기** — 발행일은 파일 이름이 아니라 **본문 날짜**. 판 날짜보다 14일 넘게 지났으면 산업 전망·밸류체인만 남기고 시황·전략·매크로·종목 판단은 버린다(그 부분이 없으면 폐기). claim·nums도 남긴 부분에서만.
   - 폐기한 것은 `pm.json`의 `discarded[{rid,title,date,pages,why}]`(열어 본 것)·`title_screened[]`(제목으로 뺀 것)에 이유만 남긴다. 상한(A 5·B 15)은 거르기를 통과한 것 안에서만 센다 — 채우려고 기준을 낮추지 않는다. 블로그·지메일(2-1)은 이 거르기 대상이 아니다.
   - 카드 `cls`는 `기업·산업·매크로·전략·기타` 다섯만(digest.py가 다른 값은 bad로 보냄).
   - **★ 증권사 다양하게 — 비슷할 때만(석스님 2026-12-08 20:20 "최대한 다양한 증권사에서 얻으려고 노력해줘. 각 증권사마다 각자의 뷰가 있으니" · 20:45 "다양성 때문에 억지로 좋은 리포트를 버릴 필요는 없고.. 비슷한 조건이면 다양성을 찾으라는 말")**: 고르는 기준은 **리포트의 질이 먼저**다. 같은 증권사라도 좋은 리포트는 버리지 않는다. 질·시의성·쓸모가 비슷한 후보끼리 겨룰 때만 이번 회차에 아직 없는 증권사, 최근 7일 `day/*/pm.json` 리포트 카드에 덜 나온 증권사를 먼저 고른다. 증권사 이름은 파일 이름이 아니라 **본문 표지** 기준(큐에 틀린 이름이 있음 — 12/8 '유안타'로 온 원자재 전망이 실제 iM). `pm.json` `brokers`에 그 회차 증권사 수를 적는다.
   - **대학 투자학회 리서치도 같은 줄에서(석스님 2026-12-08 20:45 — snusmic·starskku·kuvic "좋은 리포트들 나오는 곳")**: 서버 `report-univ`(09:20·17:20, `core/reports/univ.py`)가 성균관대 STAR·고려대 KUVIC 새 글을 리포트함에 `YYYYMMDD_성균관대STAR_…`·`YYYYMMDD_고려대KUVIC_…`로 올리고 큐에 들어온다. 증권사 리포트와 똑같이 거른다(20쪽↑·미국 기준·시기). 서울대 SMIC는 사이트 봇 차단이라 서버가 못 읽는다 — 석스님 컴퓨터의 Claude in Chrome 예약 「서울대 SMIC 리서치 받기(크롬)」(trig_01WpcpovH79T5SDXNuCTGfyb, 월 17:41, 석스님 12/8 21:00 "서울대는 클로드 크롬으로 해결하자")이 `…_서울대SMIC_…`로 리포트함에 넣는다(장부 `reports/univ/index.json` 키 `smic:`).
   - **★ 선정 리포트는 드라이브 폴더로(석스님 2026-12-08 20:15 "최종 선정된 리포트는 새 폴더로 옮겨줘, 언제든 볼 수 있게")**: 카드를 쓴 리포트(거르기 통과·최종 선정)의 원문을 `AI/경제 리포트함/브리프 선정 리포트`(id `1Kh1PQGIhmhVibtXcfq0sVo6TUZtvk9aX`)로 옮긴다. 드라이브 연결 `update_file`(parentId)로 먼저 — `canMoveItemWithinDrive=false`(서버가 올린 파일)면 다시 시도하지 말고 장부 `L/reports/drive/brief_pick.jsonl`에 `{at,name,by,rid,drive}` 한 줄 → 서버 `report-sync`(매시 07·37분)가 옮긴다(`core/reports/drive.py move_picks`). 지우지 않는다. 폐기한 리포트는 옮기지 않는다(리포트함에 그대로 — 다른 앱이 읽음).
1. 입력: `L/digest/queue/<for>-reports.json`, 없으면 `L/digest/queue/latest.json`(판정 14). 위에서부터. 먼저 0절 '이미 만든 카드 건너뛰기'로 `day/<for>/pm.json`에 든 것을 뺀다.
2. **리포트는 여기서 다시 읽지 않는다(12/8 19:05 석스님 "한번 읽은거는 다른 곳에서도 또 읽지 않게 정보를 가공한 부분을 잘 공유해")** — 하루 10편(20쪽↑·미국)은 서버 `report-card`가 이미 카드로 만들었다(비공개 `L/reports/cards/<YYYY-MM>/<id>.json`, 색인 `L/reports/cards/index.json`, 규칙 `core/reports/README.md` 3판). pm은 지난 회차 뒤 새로 생긴 카드를 `type:"report"` 소화 카드로 옮겨 적기만 한다: `claim`=카드 `thesis`, `nums`=카드의 `verified` 숫자 3개(값·단위·기준 시점·쪽 그대로), `evidence`=카드 `chain` 2~3줄, `vs_consensus`·`risks`·`stance` 그대로, `src[{name:"<증권사>·<제목>",grade:"A"(30쪽↑)|"B",src_key:"card:<id>"}]`, axis·thr는 계약 키로. 원문 PDF·글은 열지 않는다(카드가 모자라면 `a_skipped`에 이유). 옛 큐(`queue/*-reports.json`)의 리포트 중 카드가 없는 것은 쓰지 않는다(받지 않은 리포트 — 12/8 하루 10편 규칙). 
2-1. **지메일 라벨(Gmail 커넥터로 읽기만 — 보내기·라벨 바꾸기·지우기 안 함)** — **12/13 자리 옮김(석스님 12/13 오전, D-hq-2026-12-13-5 — 한 주 카드 19장·지면 1번, 사건이 아니라 해석이라 핫이슈 경쟁에서 밀림)**: 지메일 카드는 **핫이슈 후보가 아니다** — 카드마다 `use`를 단다: 야데니·FactSet = `["chair","seokonomy-indepth","lens-split"]`(브리프 의장 메모의 국면·실적 숫자 재료, 석코노미 인뎁스 재료, Lens '갈리는 해석' 후보) · Earnings Whispers = `["radar"]`(실적 레이더 일정·기대치 대조) · 더밀크·Substack = `["pm"]`(저녁 소화 그대로). 핫이슈 고르기는 지메일 카드를 후보로 세우지 않는다(`brief_select`가 `event_id` `gmail:` 카드를 12/15 판부터 뺌). 더밀크·Substack 카드는 예전처럼 Lens '갈리는 해석'·석코노미가 저녁 소화 카드로 읽는다. **끊음**: Investing.com·美股老司機·G2AI(단신·중복) — 검색하지 않는다. 카드마다 **`sender`** 칸(보낸 곳 짧은 이름 — `yardeni·factset·ewhispers·themiilk·substack`)을 꼭 넣는다(12/27 2주 판정: 보낸 곳마다 지면 0번이면 끊음). — **12/9 평가로 줄임(석스님 19:43 "좋으면 계속 놔두고 별로면 줄이거나 없애거나", 평가 `core/b/results/20261210/리포트원천-지속설계.md` 4절)**: 12/8~12/10판 지메일 카드 16장 중 판에 출처로 걸린 것 0장, 주제가 텔레그램·뉴스 카드와 겹친 것 9장 — 몫을 20 → **최대 6**으로 줄이고 이 자료만의 숫자·관점이 있는 곳만 남긴다. 지난 회차 뒤에 온 것만(`newer_than:1d`, 월요일은 `newer_than:3d`): **야데니 2**(`label:석스-리서치 from:yardeni newer_than:…` — 전략가의 지수 목표·이익 추정 해석만, 그날 일정·지표 되풀이는 건너뜀) · **FactSet 1**(`label:석스-리서치 from:factset newer_than:…` — Earnings Insight의 EPS 추정치 변화·이익 증가율 숫자를 `nums` 3개 꼭, 숫자 없으면 카드 안 씀) · **나머지 3**(`label:석스-리서치 -from:yardeni -from:factset -from:seekingalpha -from:investingmail -from:investing.com -from:g2ai -美股老司機 newer_than:…` — 더밀크·서브스택 같은 독자 분석 글만, 기사 묶음·광고는 건너뜀. 12/13부터 Investing.com·美股老司機·G2AI는 끊음 — 목록에 보여도 고르지 않음) · **Earnings Whispers는 월요일 주간 실적 미리보기 1통만**(나머지 몫 안 — 실적 일정은 서버 Finnhub 판이 대신). **뺀 것**: Wall Street Breakfast·시킹알파 워치리스트 알림(3회차 카드 0장 — 뉴스·텔레그램과 겹침, `-from:seekingalpha`로 아예 검색하지 않음) · 옛 라벨 「시킹 알파」(2025년 중반 뒤 새 메일 없음 — 검색하지 않음). 옛 라벨 「야데니 QuickTakes」·「FactSet」에 새 메일이 있으면 같은 몫에 넣는다. **검색 결과 목록의 제목·보낸 곳만 보고** 고른다(본문 일괄 열기 금지), 모자란 몫은 넘기지 않는다(빈 채로 둠). 고른 메일만 한 통씩 열어 **제목·요지만** 카드로: `type:"blog"`, `event_id:"gmail:<메시지 id>"`(다음 회차 건너뛰기 열쇠), `claim`=요지를 우리 말 한 문장(원문 문장·제목 옮기지 않음), `nums`=본문에 적힌 숫자만 3개까지, `sender:"<보낸 곳 짧은 이름>"`, `use:[…]`(위), `src[{name:"<라벨>·<보낸 곳>",url:null,grade:"C",src_key:"gmail:<보낸 곳 짧은 이름>"}]`(12/9부터 보낸 곳별 열쇠 — 다음 평가에서 원천별로 셈: yardeni·factset·ewhispers·themiilk·g2ai·substack·기타), `axis`·`thr`·`conf`·`score`·`stance`. 커넥터가 없거나 막히면 이 단계는 건너뛰고 `missing`에 `"지메일"`만 적는다. 다음 평가: 2026-12-27(보낸 곳별 2주 판정 — D-hq-2026-12-13-5, `sender` 칸으로 셈) — 보낸 곳마다 지면(브리프·석코노미·레이더 어디든) 0번이면 끊는다.
3. (12/8까지의 옛 지시 — 이제 카드는 서버 `core/reports/card.py` `SYS_CARD`가 만든다. 블로그·지메일 카드에만 아래를 쓴다) 리포트 카드 지시(A·B 공통, 일꾼에게 그대로): claim = 결국 무엇을 주장하나 완결된 한 문장(제목 되풀이 금지) · nums = 본문 숫자 3개까지(단위·기준 시점·쪽, 만들거나 다시 계산하지 않음) · evidence 2~3줄 · view = 본문에 적힌 대로(없으면 none) · vs_consensus = 본문이 밝힌 다른 점(없으면 '같음') · risks 둘 · axis·thr = 계약 키만 · conf 0~100 · stance. 원문 문장은 옮기지 않는다. 보유·포트는 보지 않는다. 못 쓴 A는 이유와 함께 `a_skipped`.
4. 쓰기: `L/digest/day/<for>/pm.json` `{"date":"<for>","when":"pm","cards":[…],"a_skipped":[…]}` + `inbox/<for>-pm-cards.json`.
5. 금요일(`weekly_draft:true`): judge가 실 장부를 주간 실 초안으로 — `L/digest/threads/ledger.json`의 각 실 `week_draft`(상위 8실·흐름·깨짐 조건·반대 증거). 석코노미가 토 08:35에 읽는다.
6. 12/8판 pm은 12/7 밤에 이미 끝났다(메움 A 10·B 17 + 시험 회차 A 2·B 5) — 12/8 회차부터는 위 건너뛰기로 새 것만 더한다.

## 3. 끝
```
python3 core/tools/runlog.py add brief 소화-<am|pm> "<자리>|<모델>|<토큰>|<도구수>|<밀리초>" …   # 일꾼마다, 도구가 알려 준 값만
python3 core/tools/runlog.py run brief 소화-<am|pm> --start HH:MM --end HH:MM [--edition 축소] [--missing N] [--note …]
```
허브 커밋 신원 `hangseokemail-spec`. 문제는 `core/signal/hq/inbox/` 편지 — 무엇이 · 왜 · 대안 하나 이상.

## 4. 지키기(금지 줄)
- 원문 문장 통째·보유·비중·계좌 숫자 금지. 공개 저장소(허브)에는 카드·요지를 두지 않는다(seoks-ledger만).
- 안내 문구('준비 중'·'곧 공개')를 어디에도 쓰지 않는다. 빈 것은 비워 두고 `missing`에 이름만.
- 코드가 판단 문장을 쓰지 않는다 — 요지·카드 문장은 judge가, 코드는 숫자·순서·상한만.

## 이력 — 12/15 판부터 무효인 줄 (12/13 GPT 검토 결정 6번으로 옮김)
- (§1 fast 분류, 12/14 판까지) 선정 코드가 축 밖 3건을 강제하니 score를 정직하게. — 12/15 판부터 축 밖 최소치 0(`rules_by_date.json` min_off).
