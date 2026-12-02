# Paper·SEOKONOMY 주문서

## O-paper-1 저녁 점검에 주문서 확인 단계 더하기 (W-P-4)  [상태: 완료(2026-11-27)]
- 할 일: 18:40 저녁 점검의 맨 처음에 https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/orders/index.json 을 읽고, `b-account`가 pending이면 `core/orders/b-account.md`의 '새로' 주문(계정 B 예약 끄기·바꾸기)을 처리한다. 처리 뒤 그 주문 상태를 완료로, index.json의 b-account `done_hash`를 지금 `hash`로 맞춰 푸시한다. 이 단계는 1분 안에 끝나야 하고, 주문이 없으면 바로 다음 일로 간다.
- 완료 기준: EDITOR.md(또는 저녁 점검 지시문)에 이 단계가 들어가고, 다음 저녁 점검 기록에 '주문서 확인' 한 줄이 남음.
- 실행: 계정B(Paper 프로젝트 창) — 이것이 선생님이 붙여 넣는 마지막 지시문이다.

## O-paper-2 기사 선정 가중치 점검에 '판단 과정 기록' 넣기  [상태: 완료(2026-11-27)]
- 할 일: news-data 저장소에서 Paper 기사 선정 가중치(1일·15일 점검)와 SEOKONOMY 분기 점검을 설명하는 지침 파일을 찾아(EDITOR.md·WEEKLY.md 등 — 그 저장소 CLAUDE.md의 문서 표를 따른다) 점검 절차 첫머리에 한 단락을 넣는다. "가중치·선정 규칙을 바꾸거나 유지하기로 정할 때는 허브 저장소 core/decisions/APP_DECIDE.md를 따른다: 채점 먼저 → 합동 검토 권고 읽기 → 바꾸는 안·권고안·유지 비교 → 미리 적는 예측·자신감과 함께 decision 줄(app: paper 또는 seokonomy)을 먼저 푸시 → 그 뒤 변경 → 옛 규칙의 선정 결과를 review_on까지 그림자로 함께 기록. 결정은 Paper(SEOKONOMY) 편집 위원회가 마지막으로 내린다." 06:20 발행 흐름·편집 구조·품질 기준선은 고치지 않는다.
- 완료 기준: 지침에 단락이 들어가고 STATUS.md Paper 줄에 'O-paper-2 완료'.
- 실행: A 실행기 (11/27 다시 맡김 — 11/26 실행기에 저장소가 안 붙어 막혔던 것을 실행기 새 판으로 고침)

## O-paper-3 정시 발행을 지키는 장치 (11/28 사고 대책)  [상태: 진행(2026-11-28 편집국 — 지침·도구 반영, 12/1부터 2주 정시 확인 중)]
- 배경(정시 기록 `core/fresh/punctuality.jsonl`): 06:20 약속 뒤 7번 중 제시간은 0번 — 11/20 30분, 11/26 102분 늦음, 나머지는 06:20:01~06:21:01에 올려 공개 주소엔 06:20:31~06:21:31(깃허브 Pages 반영 약 30초). 11/28은 주간지 채팅이 06:21:01에 올렸고, 그 사이 옛 채팅이 06:20:11에 claim을 잘못 덮어씀(진행 흔적이 없어서 '멈췄다'고 판단).
- 할 일(news-data, 06:20 발행 흐름의 시각·구조는 아래만 바꾼다):
  1. **올리는 시각을 앞당긴다**: EDITOR.md 시각표·도구의 발행 목표를 07:00 약속(11/28 선생님 결정, 예전 06:20)에 맞춰 **06:58:30 푸시**(공개 06:59대). 06:55 뒤에는 원고를 고치지 않는다(06:52 검사 → 06:55 굳힘 → 06:58:30 푸시). 06:30 풍향계를 읽어 반영하는 칸은 06:45까지. SEOKONOMY는 07:30 약속이니 **07:28:30 푸시**(WEEKLY.md).
  2. **진행 흔적(heartbeat)**: 만드는 쪽은 단계마다(시작·판단 1·영역 마감·판단 2·윤문 마감·조립) `data/state/edition_progress/<날짜>.json`(`{"session","stage","at"}`)을 커밋·푸시하고, 05:40·06:03에는 drafts 중간본도 푸시한다(이어받는 쪽이 빈손으로 시작하지 않게).
  3. **이어받기 규칙**: claim을 이어받는 것은 진행 흔적이 20분 넘게 멈췄고 지금이 06:20 전일 때만. 06:20 뒤에는 이어받지 않는다(그때 새로 시작해 06:20을 맞출 수 없다) — 대신 4의 비상판.
  4. **비상판**: `tools/quick_edition.py` — 06:54에 그날 진행 흔적이 '조립'이 아니면, 푸시된 중간본(없으면 전날 저녁 수집·markets.json·마감 숫자)으로 짧은 판(한 줄·지수 표·핫이슈 제목·일정)을 조립해 06:58:30에 낸다. 본판이 늦게라도 끝나면 그 위에 덮어쓴다(같은 호 번호). 다음 발행일 전에 모의 실행 한 번(공개하지 않고 `--dry-run`).
  5. CLAUDE.md·EDITOR.md·WEEKLY.md 맨 위 시각표에 위 1~4를 반영하고 운영기록에 한 줄.
- 완료 기준: 다음 발행일(12/1 화)부터 punctuality.jsonl에 Paper `on_time: true`. 2주 연속 지키면 이 주문 닫음.
- 실행: **Paper 편집국(계정 A 새 프로젝트) 첫 채팅** — core/paper_move.md 3절 4. (주문서 실행기는 하지 않는다)

## O-paper-4 제작을 계정 A 새 프로젝트로 옮기기 (선생님 결정 11/28 06:30)  [상태: 진행(2026-11-28 — 저장소·읽기·연결 확인·예약 6개 완료, 모의 실행·12/1 첫 실발행 남음)]
- 할 일: core/paper_move.md 3절 전부(저장소 붙이기 → 읽기 → 연결 확인 → O-paper-3 → 계정 A 예약 5개 → 모의 실행 → 12/1 첫 실발행).
- 완료 기준: 12/1(화) 제12호가 계정 A 예약 세션에서 07:00 전에 공개, punctuality.jsonl `on_time: true`, handover.json paper_* `a_check` 채움.
- 실행: Paper 편집국(계정 A 새 프로젝트) 첫 채팅 — 선생님이 프로젝트를 만들고 시작 메시지를 붙이면 시작

## O-paper-5 리모델링 반영: 측정·수정판·표지 비교 (선생님 결정 11/28 08:46, core/REMODEL.md)  [상태: 진행(2026-11-28 — EDITOR·WEEKLY에 세 가지, api_log 코드 반영; 12/1 호 api_log 줄 확인 남음)]
- 측정(선생님 지시 11/28 — 12/5 보고): 절차 문서 마지막 단계에 'core/ops/README.md대로 일꾼 토큰(runlog.py add)·주 세션 한 줄(runlog.py run)·외부 API(runlog.py api 또는 그 저장소 data/ops/api_log.jsonl)를 적는다' 한 단락을 넣고, 외부 API를 부르는 코드(GPT·Gemini·Claude API·Finviz·힉스필드)는 응답의 사용량을 그 자리에서 api_log에 한 줄씩 남기게 고친다. Paper는 이미 있는 `tools/usage_log.py`를 그대로 쓰고, research-gpt·reddit·Gemini 분석·GPT 표지 호출의 usage를 `data/ops/api_log.jsonl`에 남긴다. Gemini 키가 종량 과금인지 확인해 note에 적는다.
- 수정판(선생님 결정 11/28): 마감이 먼저. 늦게 온 정보로 고치면 그날 반영하고 판 머리에 「수정판 HH:MM — 무엇을 고쳤나」 한 줄, 원판은 남긴다. 같은 원천 때문에 수정판이 한 주 2번 넘으면 STATUS.md에 적는다. (EDITOR.md·WEEKLY.md 마감 절에)
- 표지(REMODEL 6절): 05:50 힉스필드 주문 → 06:30까지 안 오면 Claude가 그날 헤드라인으로 코드 표지(SVG) → 힉스필드가 08:00까지 오면 두 표지를 같은 잣대(제목과의 어울림·그림에 글자 없음·휴대폰에서 잘 보임)로 비교해 나은 쪽으로 갈아 끼우고 운영기록에 남긴다(그림 교체는 수정판 표기 대상 아님). GPT 표지는 쓰지 않는다.
- 완료 기준: EDITOR.md·WEEKLY.md에 세 가지가 들어가고 12/1 호에서 api_log 줄이 생김. STATUS.md Paper 줄에 'O-paper-5 완료'.
- 실행: Paper 편집국(계정 A 새 프로젝트) — 첫 대화가 O-paper-3·4와 함께

## O-paper-6 깃허브 Pages 404 대비: 공개 주소 읽는 도구 셋을 seoks.app·GitHub API로 (11/29 수집 점검)  [상태: 완료(2026-11-29 07:40 — A 실행기)]
- 왜: 11/28 12시부터 `hangseokemail-spec.github.io`·`raw.githubusercontent.com`이 404다. 12/1 아침 06:30 `seoks_board.py`가 풍향계를 못 읽어 늘 `market_brief.txt`로 넘어가고, 매크로 차트 재료(`seoks_series.py`)와 주문 확인(`orders_check.py`)도 빈다.
- 할 일(news-data):
  - `tools/seoks_board.py`·`tools/seoks_series.py`: 읽는 순서를 ① GitHub API `https://api.github.com/repos/hangseokemail-spec/seoks/contents/data/<경로>`(헤더 `Accept: application/vnd.github.raw`, 토큰이 환경에 있으면 붙이고 없으면 그냥 — 공개 저장소라 토큰 없이 200 확인, 시간당 60번 한도) → ② `https://seoks.app/seoks/data/<경로>` → ③ 지금 주소로. API가 첫째인 까닭: seoks.app은 배포(06:31~06:37)를 거쳐야 06:30 판이 보이는데 API는 푸시 즉시 보인다. User-Agent는 지금처럼 꼭 넣는다(seoks.app은 파이썬 기본 UA `Python-urllib`를 403으로 막는다).
  - `tools/orders_check.py`: URL을 `https://seoks.app/core/orders/index.json`으로(실패하면 GitHub API 허브 `core/orders/index.json`), User-Agent 넣기.
  - `tools/edition_day.py`: 달력 후보 맨 앞에 `https://seoks.app/core/calendar.json`(User-Agent 넣기). 지금은 둘 다 404라 사본으로 판단한다.
  - 고친 뒤 `python tools/seoks_board.py 2026-11-28 --help`처럼 실제로 한 번씩 돌려(읽기만) 성공을 확인한다.
- 완료 기준: 세 도구가 이 세션에서 404 없이 읽힘. STATUS.md Paper 줄에 'O-paper-6 완료'. 아침 창(화~토 04:20~08:45)에는 하지 않는다.
- 실행: A 실행기

## O-paper-지표차트 매크로 지표 칸 원/달러·WTI·금·비트코인에 '차트 ›' 붙이기 (선생님 지시 11/29 11:29 "확인하고 붙여. 앞으로도 계속")  [상태: 완료(2026-11-29 11:50 — A 실행기)]
- 왜: 11/28 호 지표 11칸 중 이 넷만 `key`가 없어 app.js `indKey`가 비고 차트 단추가 안 붙음. 같은 호 `macro.mini`에 6개월 야후 일봉은 있음.
- 할 일: ① news `assets/app.js` — 네 키(usdkrw·wti·gold·btc)를 SEOKS 표에 넣고, 현황판 데이터베이스에 없으면 그 호 `macro.mini`로 그림(이번 호부터) ② news-data 조립 도구가 네 칸에 key를 채움 + 검사기에 '차트 없는 지표 칸' 규칙 + EDITOR.md 한 줄 ③ seoks `data/db/`에 네 시계열(키 없는 야후 일봉)을 매일 쌓는 서버 작업(jobs.json) ④ 배포 뒤 seoks.app/news/#/2026-11-28/macro 확인.
- 실행: A 실행기

## O-paper-7 X·한경 수집 예약을 선생님 컴퓨터에 다시 묶기 (11/29 이전 리허설 — 12/1 위험)  [상태: 완료(2026-12-02 19:55 — A 실행기 확인: 12/2 저녁 18:13·19:13 회차가 X·한경을 실제로 모아 news-data에 커밋(20aecca·217ae4e·d00110d) = 컴퓨터에서 돎. 남은 ④ news-data CLAUDE.md 수집 줄 시각(07:54·17:54 → 저녁 18:13, 19:13·20:13 재시도)·일간지 지침서 새 판은 Paper 저녁 점검 몫으로 회신 core/signal/paper/inbox/20261202-1955-hq-회신-저녁점검.md, ⑤ 바탕화면 리포트 폴더는 12/1 경제 리포트함 일원화로 필요 없음)]
- 왜: 예약 trig_0172JgRmASqkompJht4PDJWV(매일 18:13·19:13·20:13)가 list_triggers에 bound_device 없이 나옴 — 컴퓨터에 안 묶인 예약은 클라우드에서 돌아 1단계에서 '컴퓨터 꺼짐'으로 끝난다(news-data CLAUDE.md 수집 줄: 클라우드에서 만든 예약은 no_signed_approval). 그러면 11/30(월) 저녁 수집이 빠져 12/1 제12호의 X·한경 칸이 빈다.
- 할 일: ① **컴퓨터에 연결된 Paper 편집국 대화**(desktop-knu9eat)에서 list_triggers로 이 예약의 bound_device를 확인 ② 없으면 같은 지시문·같은 시각(`CRON_TZ=Asia/Seoul 13 18,19,20 * * *`)으로 `requires_local_device: true` 예약을 새로 만들고(그 대화의 승인 한 번) 옛 예약을 끈다 ③ 허브 handover.json pc_collect.a_trigger·a_check를 새 id로 ④ news-data CLAUDE.md 수집 줄의 '07:54·17:54'·새 id를 '저녁 1회 18:13(19:13·20:13 재시도)'로 고침(드라이브 일간지 지침서도 새 판) ⑤ 바탕화면 '리포트' 폴더를 그 예약에 붙임.
- 완료 기준: list_triggers에 bound_device가 desktop-knu9eat, 11/30 저녁 수집 pc_collect_status.json에 x_passes·hk_passes가 17:00 뒤로 찍힘.
- 실행: Paper 편집국(**컴퓨터에 연결된 대화**만 — 18:40 저녁 점검 같은 예약 실행은 예약을 만들거나 끌 수 없으니 이 주문은 읽기만 하고 넘긴다). 그 대화가 없으면 선생님이 데스크톱 앱 예약 설정에서 '이 컴퓨터 필요'를 켜는 한 번

## O-paper-8 모의 실행 빈틈 남은 둘 (11/28 모의 → 11/29 리허설 확인)  [상태: 완료(2026-11-29 18:00 — A 실행기: news-data 5185e1c·d7fde10, 일간지 지침서 28판 https://docs.google.com/document/d/1i4AwgRzXnOfi-Gm4KIyTHSNCtmID93iN5-4HeAHoybE — 11/30 낮 모의에서 한 번에 찾는지만 남음)]
- 왜: handover.json paper_daily.a_issue 넷 중 ① paper-reader 형식은 `.claude/agents/paper-reader.md`에 들어감(확인). ② 매크로 지침 카드 예시 detail 키(`background`)가 실제 원고(article·checks)와 다름 ③ 영역 담당 지시문의 `work/DATE/decisions_pick.json`·style_brief.md가 상대 경로라 모의에서 못 찾음 — 둘은 아직 EDITOR.md 그대로.
- 할 일: EDITOR.md 4절 예시를 실제 원고 키로 맞추고, 영역 담당 지시문(EDITOR.md 142행 근처·`tools/role_card.py`)에 `/home/claude/news-data/work/<날짜>/…` 절대 경로를 넣는다. 드라이브 일간지 지침서 새 판(바뀐 곳만). 화~토 04:20~08:45에는 하지 않는다.
- 완료 기준: `python tools/role_card.py` 결과에 절대 경로, 11/30 낮 모의 발행에서 일꾼이 파일을 한 번에 찾음.
- 실행: A 실행기

## O-paper-리포트함 경제 리포트함 쓰기 (11/29 20:18 선생님 "경제 관련한 팀.. 리포트 수집하면 모아놓는 곳 만들어서 같이 모아두자. 반영하면 반영완료 폴더 안으로 옮겨두고.. 이거 정리해서 전체에 연락줘")  [상태: 완료(2026-12-01 19:00 — Paper 저녁 점검: news-data c716524 config/report_sources.json·CLAUDE.md·EDITOR.md 맨 위 ★ 리포트함 줄·PC_REPORTS.md·WEEKLY.md, 일간지 지침서 33판·주간지 18판, 회신 core/signal/hq/inbox/20261201-1900-paper-회신-편지6장·리포트함.md)]
- 할 일: 리포트는 **드라이브 `AI/경제 리포트함`에서 읽고 넣는다**(리포트함 `1YnI5F9x7b4pO-HobYVKVgFnH6bPdyvWr` + 반영완료 `1EWT8G8kDJUFlleI7z2mWP0m5yeJu9KnF` 둘 다 읽기). 반영하면 `반영 기록` 시트(`1CDKZlexakqmmvjQT653x6ZKP8YdXcCXcE3Td6i0Iqa4`)의 그 줄을 채우고(반영한 날·앱·어디에 썼나) 반영완료로 옮긴다. 쓸 곳이 없으면 '쓸 곳 없음'으로 적고 옮긴다. 옮기기가 거절되면(선생님이 올린 파일) 다시 시도하지 말고 옮김 칸에 '드라이브 거절'만. 새로 받은 리포트는 앱이 따로 모아 두지 않고 리포트함에 `YYYYMMDD_증권사_제목.pdf`로 넣고 기록 한 줄. 규칙 원본 `core/reports/README.md`.
- 지금까지 따로 쓰던 리포트 폴더가 있으면 지침(과 드라이브 지침서 사본)의 경로를 새 리포트함으로 고치고 회신한다. 쓰는 곳이 없으면 지침에 위 한 줄만 넣고 회신('따로 쓰던 폴더 없음').
- 지킬 것: 원문·문장은 공개 화면에 옮기지 않는다(요약·종목 이름·원문 링크만). 화~토 04:20~08:45 발행 보호 창에는 읽기만 — 옮기기·기록·지침 고치기는 발행 뒤.
- 이 앱 몫: `config/report_sources.json`의 `folder_id`·`used_folder_id`·`path`(지금 '석스 페이퍼/리포트' `1CBN6_s0FuTwxGZznjh5YzRPCBE6JOp6s`·적용완료 `14p3TcKugg7vhHaAqVhdGcT1srIq8Wg_S`)를 리포트함·반영완료로 바꾸고, EDITOR.md 3-0-1·PC_REPORTS.md·WEEKLY.md(리포트 인뎁스)의 '석스 페이퍼/리포트'·'적용완료' 말을 '경제 리포트함'·'반영완료'로. 옛 폴더는 읽기만 남기고 더 넣지 않음(남은 PDF는 선생님이 끌어 옮김). **PC_REPORTS.md 바탕화면 폴더(C:\Users\user\Desktop\리포트)에서 읽어 창고에 넣은 리포트는 리포트함에도 한 부 올리고(드라이브 연결로 올릴 수 있는 크기만 — 못 올리면 기록 줄에 "창고에만") 기록 한 줄**(리포트 수집 지침의 저장 위치를 경제 리포트함으로). 일간지·주간지 지침서 새 판(바뀐 곳만).
- 완료 기준: 지침에 리포트함 줄, 따로 쓰던 폴더가 있었으면 경로 바뀜, 회신 한 장(replies/ 또는 core/signal/hq/inbox/ '다음 정기').
- 실행: Paper 편집국(저녁 점검 또는 편집국 대화 — 발행 보호 창 밖)
- 편지: core/signal/paper/inbox/20261129-2045-공지-경제리포트함.md

## O-paper-12호수정판 제12호(12/1) 늦게 온 재료 반영 수정판 (12/1 07:12 선생님 "데이터 늦게 와서 반영 안 되어 발행된 건 업데이트해서 수정판 재발행")  [상태: 완료(2026-12-01 08:45 — A 실행기, 회신 replies/2026-12-01-0901-hq-아침진단·수정판·재발방지.md · news 6172545·news-data aad812c)]
- 한 일: CNN 공포·탐욕 30일 31·KRE -1.32%·10년물 11/30 마감 4.92% 반영, 판 머리 「수정판 08:45 — …」, 원판 보관 `data/drafts/2026-12-01/original/`, 평가 장부 rev 2.
- 실행: A 실행기(지휘 본부 바로 실행 — 주문서 기록은 12/1 O-hq-12월1일판단으로 남김)

## O-paper-카드요약 가판대 카드 요약을 발행 때 직접 쓰기 (12/2 06:41 선생님 "새로 제작한 앱이 요약 써서 너한테 주라고 하고..그거 받아서 가판대에 전시하자..가판대 앱이 따로 돌아서 요약하지 말고")  [상태: 완료(2026-12-02 08:52 — A 실행기, news-data 57c8d31·9c8791d, news a393291)]
- 왜: 가판대 요약 예약(trig_01XA8qd26LEev9cTaikgUWeL)을 12/2 껐다. 이제 카드 문장은 앱 자료의 `summary` 칸을 그대로 보여 준다(허브 CLAUDE.md 5절 '요약'). Paper 일간지는 지금 `data/index.json` 항목에 `summary`가 비어 있어 12/2 호부터 카드 요약이 빈다.
- 할 일: ① news-data 발행 지침(EDITOR.md 발행 단계)에 '공개판 `data/index.json` 그 호 항목에 `summary` — 그 호 전체를 관통하는 핵심 생각 한 문장, 한다체, 80자 안팎, 결론·질문으로 끝맺음, 말줄임표·"~를 다룹니다"·제목 되풀이 금지'를 넣고 발행 코드가 그 칸을 채우게 한다(편집장 총평에서 뽑지 말고 다 쓴 뒤 직접 씀). 드라이브 지침서 사본도 같이 ② 12/2 제13호(수정판이 있으면 그 판)의 `summary`를 지금 채운다 ③ SEOKONOMY는 이미 `issues[].summary`를 씀 — 그대로 두되 WEEKLY.md에 '가판대 요약은 이 칸이 원본'임을 한 줄.
- 지킬 것: 화~토 04:20~08:45 발행 보호 창에는 쓰지 않는다(08:45 뒤 또는 13:17 정기).
- 완료 기준: news `data/index.json` 12/2 항목에 summary, seoks.app 금융 탭 Paper 카드에 그 문장, 지침 한 줄, 회신 한 장.
- 실행: A 실행기

## O-paper-해석층 일간지·주간지에 '해석'을 의무로 (12/2 15:33 선생님 "일간지, 주간지에 해석이 빠지면 안되는데.. 특히 주간지는 더더욱")  [상태: 완료(2026-12-02 18:52 — Paper 저녁 점검(A 예약): news-data aff1267·news b4e859c·ed6546f, 일간지 지침서 35판·주간지 20판, 회신 replies/2026-12-02-1905-paper-해석층·엮어보기.md)]
- 배경: 금융 새 판 최종안 1판이 "행동 조언은 Bridge 한 곳"을 지키려다 신문을 '숫자·사실만'(1면 해설 판단 없음, SEOKONOMY 후보 종목 뺌)으로 묶었다. 막을 것은 **행동 지시**(매수·매도·비중·노출)뿐이고 해석은 신문의 본업이다. 전문: 프로젝트 문서 `claude/금융-새판-보정-해석층-2판-2026-12-02.md`.
- 층 셋: 사실(장부·digest) / **해석 = Paper·SEOKONOMY** / 행동 = Bridge만.
- Paper(일간) 1면 '해설' → **1면 해석**: ① 오늘을 한 문장으로 규정 ② 근거 사건 2~3(링크) ③ ai·semi·cyber에 닿는 뜻(닿음/무관 + 한 줄) ④ 내일 갈림길 하나("○○가 △△면 이 해석이 맞다", 검증 가능하게). 핫이슈마다 '그래서 뭐' 한 줄. 문단 머리 [사실]/[해석] 표시.
- SEOKONOMY(주간): 이번 주 한 문장 + 줄거리, 축별 판정(강해짐/그대로/약해짐)·근거·깨짐 조건까지 거리, **반대편의 가장 강한 해석** 한 단락, 후보 섹터 3개는 12:43 결정대로(왜 관심받나·이야기 뼈대·깨지는 조건·대장주와 이유·추적 숫자). 1판의 "'사볼 만한 후보' 뺌"은 철회 — 대장주 소개는 싣고 매수 권유 문장만 쓰지 않는다. 물갈이 제안은 축 단위 논리 제안으로 유지(비중·시점은 Bridge).
- 채점: Paper 하루 1건('내일 갈림길'), SEOKONOMY 주 4건 안(축 판정 3 + 다음 주 조건)을 `core/fusion/outcomes.jsonl` predict 줄로(metric 필수). 12개월은 기록만.
- 토큰: 절감은 읽기 쪽만. 집필·해석은 judge 등급 유지. SEOKONOMY 2월 상한 860만(예비에서 210만 이동).
- 완료 기준: EDITOR.md·WEEKLY.md·두 지침서에 위 틀이 들어가고, 다음 호(일간)·12/5 토 SEOKONOMY에 1면 해석·반대편 해석 칸이 실림.
- 실행: Paper 편집국(계정 A) 다음 저녁 점검.

## O-paper-엮어보기 주간지는 '엮어서 세상을 보는 눈'으로, 일간지는 실 꼬리표 (12/2 15:42 선생님 "낱개의 사실 나열이 아니라 … 날줄로 씨줄로 엮여서 세상의 진실에 한발 더 … 나도 세상을 보는 눈이 성장하고, 제대로 된 큐레이션")  [상태: 완료(2026-12-02 18:52 — O-paper-해석층과 함께, 같은 회신)]
- 전문: 프로젝트 문서 `claude/읽기흐름-큐레이션지도-1판-2026-12-02.md`.
- 역할: 일간지 = 넓게 본다 / Bridge Brief = 하루 단위로 꿴다 / 주간지 = 한 주를 엮어 세상을 보는 틀 + 산업 깊이 점검 + 반대편 + 내 논리 점검으로 한 주를 닫음 / TOP100·Picker = 확인용 자료실.
- 일간지: 핫이슈마다 실(thread) 꼬리표(digest 사건 줄 `thread` 칸), 1면 '내일 갈림길'에 실 표시.
- 주간지 지면 9칸: ① 한 문장 + 이 주의 이야기 지도(실 2~3, 사건 3~5씩, 매크로→산업→기업 전달 경로) ② 매크로 층 ③ 산업 깊이 점검(세 축 정기 + 이번 주 집중 산업 하나: 병목·가격·재고·설비투자·주문) ④ 기업 층(TOP100·13F 연결) ⑤ 시장은 믿었나(Picker 섹터 흐름 탭·풍향계) ⑥ 반대편의 가장 강한 주장 + 맞으려면 보여야 할 것 ⑦ 내 논리 점검(축 판정·깨짐 거리·지난주 채점) ⑧ 이번 주의 보는 눈 하나(사고 도구) ⑨ 후보 섹터 3 + 다음 주 숫자.
- 규칙: 어느 실에도 속하지 않는 사실은 주간지에 싣지 않는다. [사실]/[해석] 구분, 출처 등급, 행동 문장 금지.
- 실 목록 `core/data/threads.json`은 지휘 본부가 첫 판을 만들어 둔다(아래 O-hq 쪽). 편집국은 쓰기만.
- 완료 기준: WEEKLY.md·주간지 지침서에 9칸, EDITOR.md에 실 꼬리표, 12/5(토) 호가 이 지면으로 나감.
- 실행: Paper 편집국(계정 A) 다음 저녁 점검.


## O-paper-키움수급 국내 업종·외국인·기관 수급(키움)·알파카 뉴스 피드 — 편집국 판단으로 쓸지 (12/3 O-hq-새원천배분)  [상태: 새로 — 편집국 판단, 08:45 뒤]
- 할 일: 풀에 새로 쌓이는 core/data/kiwoom/kr_flow.json(업종별 투자자 순매수·외국인/기관 상위, 평일 16:30)과 알파카 미국 뉴스(그림자 피드)를 지면 재료로 쓸지 편집국이 정한다. 쓰면 원천을 직접 부르지 않고 풀 파일만 읽는다(EDITOR.md 한 줄). 안 쓰면 '안 씀' 회신 한 장.
- 원칙: 앱은 원천(키움·알파카·공공데이터)을 직접 부르지 않고 풀 파일만 읽는다. 키 값은 어디에도 쓰지 않는다. 키움·알파카는 조회만.
- 완료 기준: 편집국 판단 회신 한 장(쓰면 EDITOR.md 줄).
- 실행: A 실행기(편지 전달·회신 줍기) · 판단은 Paper 편집국 다음 저녁 점검
