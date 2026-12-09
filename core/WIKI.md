# 석스 로직 위키 — 전략실이 맨 먼저 읽는 한 장

선생님 지시(2026-12-01 10:04): "할 때마다 찾지 말고 … 석스 로직 위키 같은 걸 만들어서 그거부터 참고하게 해. 연락 방법, 가중치 조절, 내 앱의 하위 구성 등등, 전략실로서 뭐가 어찌 돌아가는지는 알아야지."

- **새 채팅·새 프로젝트 시작**: 스킬 「석스 시작」(`core/skills/seoks-start/SKILL.md`) — 선생님 편을 먼저 읽고 전략실에 등록. 선생님 편 사본: 드라이브 `AI/Seoks App/석스 위키 — 선생님 편`(문서 id `1lB4b_btC_jbUQTAT9zSIoNnCrrTmqDmHcaUtVOkyek0`, 깃허브 없는 계정용). 원본은 seoks-ledger `wiki/선생님.md`.
- **다른 프로젝트·다른 계정에서 연락**: 스킬 「전략실 연락」(`core/skills/seoks-hq-contact/SKILL.md` — 다른 계정은 이 파일을 스킬로 올림). 0절·12절.
- **선생님 편(비공개)**: 선생님의 선호·생각·문제·등록한 스킬은 공개 저장소에 둘 수 없어 비공개 seoks-ledger `wiki/선생님.md`에 있다 — 선생님과 대화하는 세션은 이 위키와 함께 **둘 다** 먼저 읽는다(선생님 12/1 "나랑 대화하면서 필요한 모든 걸 넣어줘"). 대화에서 새 선호·결정·문제가 나오면 전략실이 그 자리에서 고친다.
- **융합 운영·흐름표**(12/1): 모든 프로젝트 = 과목. 흐름표 `core/fusion/FLOW.md`(그림)·`flow.json`(AI용), 과목 지도 `core/fusion/subjects/`, 연결 장부 `links.jsonl`, 결과·신뢰도 `outcomes.jsonl`·`trust.json`. **확신 80** 미만이면 묻기. 일요일 17:00 텔레그램 아이디어 브리핑.
- **지금 판 먼저(12/03 O-hq-군살빼기)**: 세션은 `core/NOW.md`(서버 `now`가 매시 10분·주문서 푸시 때 자동 생성, 3.5KB 안 — 진행 중 주문·최근 결정·고정 결정·금지 창·선생님 할 일·채팅 몫)부터 읽고, 이 위키는 찾아보는 사전으로 필요한 절만 연다. 공통 도구: `core/tools/claim.py`(선점) · `decision_guard.py`(선생님 결정 대조, 고정 결정 `core/decisions/pins.jsonl`) · `replylog.py`(정상 회신 한 줄 `replies/log.jsonl` — 회신 파일은 막힘·판단·선생님 할 일·채팅 몫만) · runner `retry` 칸(재시도 장치) · 자동화 지도 `core/ops/automation_map.md`.
- **되돌리기 전에**: 화면·앱 구성·지표·운영을 바꾸거나 예전 방식으로 돌리려면 먼저 선생님 편 15절(시행착오 — 해 보고 버린 길)과 `core/lessons.md`를 본다. 이미 버린 길은 새 증거 없이 다시 제안하지 않는다(선생님 12/3 "뒤로 빽하는 일이 없도록").
- **읽는 순서**: (지금 판) → 이 위키 → 선생님 편 → `core/projects/hq.md`(규칙 원본) → 회신함 `core/orders/replies/`의 `LAST_READ` 뒤 → `core/STATUS.md`. 자세한 것이 필요할 때만 각 줄의 '원본'을 연다.
- **고치는 규칙**: 구조·연락 길·예약·저장소가 바뀌면 그 일을 한 세션이 **같은 커밋에서 이 위키의 그 줄**을 고친다(주문서 실행기·수신기 포함). 길게 쓰지 않는다 — 한 줄 요약과 원본 위치만. 날짜는 `(MM/DD)`.
- 마지막 전체 점검: 2026-12-01 (지휘 본부)

- **전략실 = 선생님의 웹상 대리인**(선생님 12/1 10:46): 클로드든 GPT·제미나이든 선생님에 관한 새 정보·결과는 전략실로 모이고, 위키는 전략실만 고친다(한 곳에서 고쳐야 어긋나지 않음). GPT·제미나이 지침 `core/agents/`.

- **캐릭터 시트 먼저**(12/4 07:36 선생님 결정): 주요 캐릭터(주인공·동료·보스·마스코트·반복 등장 몬스터/NPC)는 낱장부터 뽑지 않고 모델시트(턴어라운드 4~5칸)→표정시트(3×3 9칸, 16칸 금지)를 먼저 확정하고, 힉스필드 캐릭터 요소·공용 자료실·앱 `assets/characters/<이름>/`에 두어 이후 모든 그림의 참조로 쓴다. 계정 B 모든 게임과 **계정 A의 그림 쓰는 프로젝트(서아잡지 Nova, 홈페이지 등)도 같은 규칙**. 등록한 스킬: seoks-character-sheet(계정 A 등록됨, 계정 B 원본 `core/b/skills/seoks-character-sheet/SKILL.md`). 선생님 편 7·9절.

- **연산 배분(12/8 13:54 석스님)**: 계정 A = 본진(판단·종합·대화·A 예약), B = 보조 연산 1(코드·검수·큰 조사·게임), 제미나이 = 보조 연산 2(웹 조사·수집·교차·1차 정리), 서버 API = 반복틀, 서버 코드 = 기계적인 일. 스킬 seoks-compute(원본 `core/skills/seoks-compute/SKILL.md`) · 계기판 `core/tools/compute.py` · 설정 `core/agents/usage.json` · 기록 `core/agents/usage_log.jsonl`. A 리셋 시각은 확인 필요. 제미나이 = Antigravity(agy, 서버 일감 통로, 구독 몫·주간 리셋 일 08:29쯤) + 제미나이 앱 채팅(`core/agents/gemchat/` — 드라이브 경유, 앱 예약된 작업 하루 4번, 한도 따로) · Antigravity 안 Claude Opus·Sonnet 5.5 몫 = D 줄(`to: claude`) · 남은 양 `core/ops/agy_usage.json` 3시간마다 · 효과 장부 `core/agents/gemini_eval.py`(주간 보고 일 15:50).
- **연산력 나눠 쓰기(2026-12-08 10:26 석스님 "이런거 할 때 연산력 잘 계산해서 계정 b랑 나눠가져~ 이번처럼 연산력 빵구나서 주말에 아무것도 못하면 안됨")**: 큰 작업(협의체·코드 개편·시험 한 바퀴·검수·조사)은 시작 전에 A·B 사용량을 어림해 나눈다. 대화가 꼭 해야 하는 몫(판단·석스님 확인·급한 화면)만 A 채팅이, 독립적으로 떼어 낼 수 있는 코드·검수·조사는 `core/b/inbox/` 일감(상한 % 적기, 소모표 `core/agents/CAPACITY.md`)으로 B에 준다. 주말 몫(토 석코노미·일 브리핑·탐사)이 남도록 주중 큰 작업은 한 계정이 주간 사용량의 절반을 넘기지 않게 한다 — 넘을 것 같으면 미루거나 B로 돌리고 석스님께 한 줄.
- **B 일감 '할 때'(12/8 저녁 석스님 "일감함 있으면 일 바로바로 처리")**: A가 `core/b/inbox/`에 일감을 쓸 때 '할 때'는 진짜 금지선(브리프 아침 창·서버 13~21시 heavy·발행 안전 등)이 있을 때만 적고, 나머지는 '바로'. B는 금지선만 지키고 바로 처리한다(편지 20261208-1951). B 예약 세션은 허브 저장소 하나뿐이라 top100·top100-work·guru13f·news-data·seoks-ledger 일감은 B 대화(저장소 붙인 채팅)로 주거나 A가 맡는다.
- **금융 앱 표지 그림은 「표지 그림실」만**(12/05 선생님 결정): Paper·SEOKONOMY·풍향계·Bridge·Picker·Stock·13F·TOP100·Active ETF·가판대 금융 탭 표지는 예약 「표지 그림실」(trig_01HPMRH33iSCMNvE2cXBuH7r)만 힉스필드로 그린다. **요청이 오면 바로**(12/8 선생님): `core/assets/cover_requests/*.json` 푸시 → 서버 `cover-watch` → `core/signal/cover-studio/inbox/` 즉시 편지 → 수신기가 그림실의 즉시 손으로 같은 3절·같은 장부대로 그림(신호 README 6-2 — 그림실 예약은 API로 못 깨움), 정기 매일 20:46 한 번만 놓친 요청을 줍는 안전망(12/8 11시 전략실 — 브리프는 고정 표지라 아침 05:46 회차 뺌), 대기 루프 없음. 다른 세션은 표지를 직접 만들지 않고 Paper는 `data/covers/<날짜>/hf_requests.json`, 나머지는 `core/assets/cover_requests/`에 요청 파일. 그림실은 요청 파일만 받고 다른 부탁은 거절. 금융 밖 앱(Nova·게임)은 앞 줄 상한 안에서 각자. 원본 `core/assets/COVER_STUDIO.md`, 장부 `core/assets/cover_studio/ledger.jsonl`.
- **선생님께는 권한 질문만, 일 질문은 전략실로(2026-12-08 06:2x 선생님 "나한테는 권한에 관계된 질문만.. 일에 대한 건 다 전략실에 물어봐" — 표지 그림실 편지 20261208-0621)**: 모든 예약·앱 세션·채팅은 선생님께 **권한(로그인·승인 창·비밀값·결제·계정)**에 관한 것만 묻는다. 일의 방식·판단·A/B 고르기·일정·우선순위 질문은 모두 전략실에 편지(`core/signal/hq/inbox/`, 4절 신호줄 — 급하면 `급함: 즉시`, "확신 N — 이유, 제가 고르면 A")로 묻고, 답을 기다리는 동안 그 일만 멈춘다. 계정 B 앱은 서버 우편함 `in/<앱>/`.
- **조사 중복 금지 — 이미 읽은 사실은 다시 찾지 않는다(전체 지침, 2026-12-05 선생님 "2번으로 가자. 이거 전체 지침으로 확정해서 뿌려")**: 웹 검색·페이지 열기 전에 이미 받은 자료(그날 묶음·읽기 일꾼 주제 JSON·사건풀·소화 카드·원인 카드 `core/data/why/`·조사원 요약·다른 앱 결과물)를 먼저 본다. 거기 **출처와 함께** 있는 사실·숫자는 다시 찾지 않고 그 출처를 그대로 쓴다. '출처 3곳 이상'·'숫자마다 원문 열기' 같은 확인 규칙은 **새로 찾은 사실**과 출처 없이 텔레그램·X·SNS에서만 나온 숫자에만 적용한다. 같은 사실을 두 일꾼이 따로 찾지 않는다(나눠 받은 몫만). 품질 규칙(숫자는 자료에 있는 것만, 확인 못 하면 partial·rumor·추정 표시)은 그대로.
- **힉스필드 크레딧 상한**(2026-12-05 06:42 석스님 결정 — 크레딧이 늘어 50% 올림): 앱 하나 기본 **150**(예전 100), citymonster(헌터 필드) **225**(예전 150), 따로 정한 예외 상한이 있는 앱은 그 값 × 1.5. **새 상한 초과는 석스님 허락 후** — 얼마를 더·무엇에 쓰는지 한 줄로 여쭙고 답을 받은 뒤에만 쓴다. 새 상한의 절반을 넘기면 석스님께 한 줄 알린다. 계정 A·B의 힉스필드 쓰는 모든 앱(Nova·Paper 포함).

- **전략실이 전문 팀 대신 묻기**(12/1): 선생님이 법률·시장 등 다른 분야를 물으면 그 팀 스킬(seoks-lawyer 등)을 바로 불러 답을 받고, 위키와 맞춰 최적의 답과 실행 방안을 낸다(hq.md 15). 긴 사안은 그 팀 비공개 우편함에 요지.

- 석스 브리프 예약 셋(12/7 밤 전략실): ① 소화 trig_01UWLHNPNA5akqCti6owrU6N(화~토 04:50·월~금 18:50, RUN-digest) · ② 의미 쓰기 trig_01SWsovMudWJHeSU7cFfooow(화~토 05:40, RUN-front) · ③ 판단·1면 trig_01YKHTYrAx5sEi9JoNfubcGz(화~토 06:57, RUN-judge) · ④ 석코노미 제작은 **계정 B 예약**(토 08:35, 목 21:03 증권가 중간 종합 — B 실행기가 12/10에 만듦), A는 토 09:20 점검·잠금 칸 예약만 — 원본 `core/seokonomy/PLAN.md`(12/8 13:15, 리포트 인뎁스 → 증권가 한 주 종합). 서버 brief-clean·precheck·lock(08:20, 12/8만 10:00 마감)·switch(08:22)·release(08:27). 원본 core/brief/CONTRACT.md · **소화 리포트 거르기(석스님 12/8 19:30·19:40)**: 20쪽 넘고 미국 주식이 들었거나 미국이 기준인 리포트만, 국내 주식 중심은 폐기, 본문 날짜 14일 지나면 산업 전망·밸류체인만 — 원본 `core/brief/RUN-digest.md` 2절 0번. 코드: `core/data/digest.py` 큐가 쪽수 아는 20쪽 이하 리포트를 미리 빼고 items에 `pages`·`date`·`kr_title`(국내 제목 표시만)을 싣고, 이미 넣은 카드는 `{"event_id","void":true,"why"}`로 숨김(12/8 신호 수신기). 수집 장부에 쪽수 칸은 아직 없음(feed-reports가 세지 않음)
- **브리프 윤문(12/9부터, 12/8 석스님)**: 내용 클로드 → `core/brief/tools/polish.py req`가 일감 통로(`core/agents/tasks/req/`, `rules:"polish"`)로 제미나이 agy 검토 → 클로드 판정(`apply`, 자리표·숫자 바뀐 칸은 코드가 막음). 핫이슈·반론 07:40~07:58(RUN-front 5-1) · 1면·Brief 08:00~08:14(RUN-judge 2-1) · 기록 `core/brief/polish/`. 제미나이가 늦으면 클로드 혼자 같은 기준(GUIDE)으로.
- **두 번째 시각(12/8 17:09 석스님 · 12/9 05:17 동료 둘)**: 코드·검증·계획·윤문에 **GPT·제미나이 둘 다**(배치표 routing.json, GPT는 12/20까지) 의견을 한 번 받고 클로드가 동료별로 최종 판단(싸우지 않음 — 받을 것만 받음). `core/tools/second_opinion.py`(`ask --kind plan <문서>` = 빠진 것·더 나은 길·위험·차용 아이디어), 일감 통로 `rules:"review"`, 판정 기록 `core/agents/second_opinion.jsonl`(who별). 금 18:00 서버 `peer-ideas` → `core/agents/ideas/<주>.json`(일요일 융합 브리핑 재료). 협의체 자리는 `core/agents/tasks/README.md` 8. 규칙 hq.md 공통 규칙.
- **화면 숫자 = 공동 풀 최신값(12/8 17:00 석스님)**: 석스님이 보는 모든 화면은 풀에서 코드로 읽는다(손 입력은 풀에 없을 때만). 첫 적용 Flow — B 일감 `core/b/inbox/20261208-1705-Flow-지표-신선도.md`.
- **맡긴 일은 주기적으로 성적을 보고 바꾼다(12/9 05:25 석스님 "주기적으로 그 일을 그 회사 그 모델이 잘하는지도 체크해서 아니다 싶으면 바로 더 잘하는 회사로 교체해")**: 일 → 회사·모델 배치표 `core/agents/routing.json`(전략실 통제). 일부를 늘 후보와 번갈아 보내 비교하고, 주 1회 서버 `routing-review`가 채택률(15%p)·오류·늦음(20%)으로 자동 교체하고 일요일 보고에 한 줄.
- **모든 구독 리셋 때 2% 안팎만 남게(12/9 05:42 석스님)**: 아끼지 말고 다 쓰되 페이스대로(앞당겨 바닥 금지), 남는 몫은 리셋 전 48시간에 결과를 바꾸는 일로. AI끼리 논쟁·되묻기 금지 — 의견 한 번, 협의체 한 바퀴.
- **새 모델 = 역할 분담 시험부터(12/9 05:27 석스님)**: 세 회사 어느 쪽이든 새 모델이 나오면 `core/models/trials/roles-battery.md` 6과목을 먼저 돌려 과목별 승자로 routing.json을 즉시 바꾼다 — 클로드 자리도 고정 아님.
- **주특기 지도(12/9 05:20 석스님)**: Antigravity는 제미나이 4 계열(Neon·Carbon·Hydrogen·Orchestrator)만 — 긴 자료 읽기·웹 근거·표·PDF 화면·여러 단계 조사, 안의 Claude 몫은 ~~쓰지 않음~~ → **12/10 03:03 석스님 "여차하면 바로바로 써.. 어차피 써야 할 토큰"** — 제미나이·GPT 다음 자리·막히면 바로(D줄). 제미나이는 1순위 agy·2순위 제미나이 채팅, Gemini API 안 씀(12/10 02:41). GPT(12/20까지) = 다른 계열 추론·코드 검토·반론, 클로드 = 판단·한국어 최종 글. 목적: 가진 연산을 총동원해 최대한 좋은 결과.
- **GPT·제미나이 = 동료(12/9 05:17 석스님)**: 기획·코드 검토(둘 다)·아이디어 차용(금)·자료 분석·소스 검색에 적극, 협의체 각 1자리↑(잘하면 2~3), 기본은 받아들임·버릴 때 까닭 한 줄·채택 기록 — `core/projects/hq.md` 공통 규칙 첫 줄.
- **연산·API 공지판(12/8 22:10)**: 모든 세션은 `core/agents/COMPUTE_NOTICE.md`(이번 주 줄별 규칙)를 먼저 — API 예산·칸별 상한·등급은 `core/agents/api_budget.json` 한 파일로 전략실이 통제(석스님 22:05 "너가 컨트롤 할 수 있게").
- **점·선·면 보강(12/8 19:4x 석스님 오케이, 결정 D-hq-2026-12-08-3)**: 석스님은 내 앱만 본다 — 선·면·조언은 브리프(Front 꼬리표·Brief 조건판)·석코노미(내 논리 판정)·자산관리사 맨 위 결정판에 끼우고, 외부 거울(가격·컨센서스·반대 진영·실계좌 성적)도 앱 안으로. 자동 채점·논리 카드 매일·'기대 깨짐' 줄(가격=반대표 증거, 울리면 추가 매수 멈춤+부검 3문)·사전 약정·성과 거울. 새 정기 비용 상한 API 월 10달러·A 판단 주 2건. 합의안 `core/council/2026-12-08-dot-line-plane/final.md`, 주문 O-hq-점선면.
- **면 장부(12/8 20:05)**: 면(세상을 읽는 틀)은 `core/thesis/FRAMES.md` 규칙으로 쌓는다 — 원본 seoks-ledger `frames/`(씨앗 셋 ai·semi·cyber), 매주 석코노미 인뎁스가 세우거나 고치고(rev), 브리프 regime이 '오늘 기운 면'을 가리키고, 시나리오 확률은 fusion-score가 채점.
- **아이패드 프로 먼저(12/8 19:55 석스님 "난 항상 태블릿으로 거의 보니까")**: 석스님이 읽는 화면은 아이패드 프로 13형·11형 가로·세로가 기준, PC·휴대폰은 반응형(부딪치면 태블릿이 이김) — `core/WRITING.md` 3절, 가판대 `tools/check.py`에 네 화면 더함, 브리프·자산관리사·석코노미·레이더는 B 일감 `core/b/inbox/20261208-2000-태블릿-최적화.md`.
- **읽히는 글·화면(12/8 19:43 석스님)**: 석스님이 읽는 모든 글·화면은 `core/WRITING.md` 한 장 — 결론 → 근거 2~3(숫자마다 뜻·출처·관측일) → 반대 근거 → 다음에 볼 것, AI 티 금지표, 한 화면 한 메시지, 늘리면 접기. 브리프 윤문 GUIDE 8번이 이를 따름.
## 0. 위키 운영 — 누가, 언제 고치나 (2026-12-01 선생님 "누가 하지? 갱신 주기는? 어떤 프로젝트에서 뭘 하든 위키에 등록되게")
| 누가 | 언제 | 무엇을 |
|---|---|---|
| **지휘 본부(전략실) 채팅** — 주인 | 구조·연락 길·예약·저장소를 바꾼 그 자리 | 같은 커밋에서 그 줄 |
| 주문서 실행기·신호 수신기 | 주문·편지를 처리하다 구조가 바뀌었을 때 | 같은 커밋에서 그 줄 |
| **다른 프로젝트·다른 계정** | 처음 열었을 때, 하는 일·저장소·예약이 바뀌었을 때 | 직접 고치지 않고 **스킬 「전략실 연락」으로 등록·변경 편지** → 전략실이 12절 명부와 해당 줄에 반영 |
| 주문서 실행기 **일요일 21:17 정기** | 매주 | 위키 점검 — `routes.json`·`handover.json`·`core/projects/`·`jobs.json`·`list_triggers`와 위키를 대조해 어긋난 줄을 고치고, 12절 명부에서 2주 넘게 소식 없는 프로젝트에 '잠잠' 표시. 바꾼 것이 있으면 맨 위 '마지막 전체 점검' 날짜를 고침 |
- 위키는 **공개 저장소**다. 개인 법률·건강·가족·돈 이야기는 명부에 '내용 비공개' 한 줄만, 자세한 것은 비공개 seoks-ledger `mail/<이름>/`.

---

## 1. 큰 그림 (11/28 새 판)
| 층 | 무엇 | 원본 |
|---|---|---|
| 판단·글 | 계정 A의 claude.ai **예약**(정해진 일)과 **프로젝트 대화**(선생님과 이야기) | REMODEL.md 2절 |
| 시계·계산 | 아마존 서버 3.34.169.45(구구탑과 같이 씀) — `core/runner/`가 1분마다 허브 `jobs.json`을 읽고 스스로 돎. 작업 103개, 토큰 0. 디스크: 서버엔 지금 쓰는 것만·나머지 드라이브, 목표 60% 아래, 감시 disk-watch 매시(12/3 O-hq-서버공간) | `core/runner/README.md`, `jobs.json`, `core/storage/README.md` 1-1절 |
| 창고 | 깃허브 = 코드·작은 자료(최근 90일). **Actions·Pages는 우리 일에 안 씀**(12/3 18:56부터 막힘은 풀려 Pages 빌드·github.io·raw 주소 모두 정상 — 12/10 확인. 우리 워크플로는 cron을 꺼 둔 채 서버 core/runner가 대신 돌림, 다시 켜지 않음) | `core/storage/README.md` |
| 화면 | Cloudflare **seoks.app** — 서버 `deploy-site`(정시 칸 + 푸시 감시)가 여러 저장소 main을 모아 올림(클로드 배포 예약 5개는 12/05 선생님 결정으로 끔)(+top100 data 갈래 → `/top100/gh-data/`) | `core/tools/deploy_cf.py` |
| 영구 보관 | 구글 드라이브 `AI/원장 보관/`(원본), `AI/Seoks App/원장/`(사본), 비공개 `seoks-ledger`(원장) | storage README |
- 계정 B는 **게임 등 개별 앱 작업실**로만 남음(투자 앱은 전부 A). B 관리판 `core/b/README.md`.

## 2. 프로젝트(대화 창) 다섯 — 규칙 원본은 `core/projects/<이름>.md`
| 프로젝트 | 맡는 것 | 규칙 |
|---|---|---|
| **Seoks App(통합 전략팀)** = 지휘 본부·전략실(여기) | 계획·예약·주문·Bridge·core·가판대·계정 B 관리 | `hq.md` |
| Seok's Paper 편집국 | Paper(일간)·SEOKONOMY(토) | `paper.md`, news-data `EDITOR.md`·`WEEKLY.md` |
| 증시 풍향계 | 현황판 숫자·해석·거시 팩터 | `seoks.md`, seoks `DAILY.md`·`WEIGHTS.md` |
| Seoks 검증실 | Picker·사요·Stock·중앙 백테스트 | `lab.md`, 허브 `chart/CLAUDE.md`·`SAYO.md`·`stock/CLAUDE.md` |
| 기업 서재 | TOP100·구루 13F | `library.md`, top100-work `doc/실적갱신_절차.md` |
- **한 창구**: 선생님은 투자 앱 일을 지휘 본부에서만 말한다. 다른 프로젝트는 선생님이 직접 부를 때만 쓰는 예비 창구.

## 3. 앱과 저장소
| 앱 | 주소 | 저장소(작업 → 화면) | 정기 |
|---|---|---|---|
| Seok's Bridge | /desk/ | 허브 `desk/`·`core/bridge/` | 화~토 06:43 제작 → 대기판 → 08:27 서버 bridge-release → 08:30 공개(12/2 선생님 "미리 준비했다가 시간 되면", 자동판 없음) |
| Seok's Paper | /news/ | news-data(비공개 작업) → news | 화~토 04:26 → 07:00, 비상판 06:49, 저녁 점검 18:40 |
| SEOKONOMY | /news/seokonomy/ | news-data → news | 토 06:26 → 07:30 |
| 증시 풍향계 | /seoks/ | seoks | 화~토 05:56 → 06:30, 가중치 일 10:47 — 유동성 2판(한국 12/3 판부터, `scripts/liq2.py` 6지표 3개월 변화 백분위, 옛 11지표는 `lq_old`·`w_old` 그림자로 계속 표시, 자금시장 경보 SOFR−IORB 표시만, D-seoks-2026-12-02-1) · /seoks/liq12.html 12지표 차트(열 때마다 series.json) · **Flow 숫자는 공동 풀 먼저**(12/8 O-hq-Flow신선도 — `scripts/flowpool.py`·`data/pool_map.json`, 서버 `seoks-flow-sync`, 신선도 표 `data/runs/flow_fresh.json`) |
| Seok's Picker | /chart/ | 허브 `chart/` + 서버 picker-api(`/calc`·`/quote`, `/sayo`는 410) | 판정 06:35(서버), 주간 토 10:43 코드만(`chart-weekly`), 월간 2일 10:37, 장중 15분·intraday — 사요? 마요?·판정자 A·B·C는 12/2 폐지(지난 판정 채점만 1/2까지) |
| Seok's Stock | /stock/ · 가판대 카드 「전략 실험실」 = `/stock/?only=lab#backtest`(백테스트·전략 찾기 두 탭만, 로그인 창 없음 — 12/8 석스님 자료실에서 분리, 결정 고정 P-20261208-4) · 「노후 설계」 = `/stock/?only=retire#plan`(내 자산·목표·노후·리포트, 로그인해야 열림 — 12/8 17:06) | 허브 `stock/` | 시세 매일(서버) |
| TOP100 | /top100/ | top100-work(비공개) → top100(main 화면·data 갈래 자료) | 실적 레이더 보고서 갱신 월~토 10:23·22:53(상위 50), 일봉 06:52·표 시세 칸 06:40(top100-px, 공동 시세 풀)·**실적 칸 07:35(top100-fund — Finviz 스냅샷·공동 풀, 토큰 0)·레이더 잇기(data/radar_link.json, 어닝콜은 레이더만 읽음)**·시장의 시선 누적 08:40(top100-senti-log)·장중 시세 서버 |
| 구루 13F | /guru13f/ | guru13f — **구루 30곳**(12/8 석스님, 1·4·12·20분기 상위 10곳씩 + 채움, P-20261208-5) | 2·5·8·11월 18일 10:23 — 순서 guru13f `doc/분기갱신_절차.md`(코드 `pipeline/`, 글은 분기 1회 `pipeline/copy/<분기말>.json`) · 12/8 30곳 화면·전달 개편 완료(결론+증거 카드 3장·확신 점수·채점) |
| 석스 자산관리사(wealth, 비공개) | /wealth/ — 가판대 금융 탭 잠긴 카드(12/8 15:23, 표지 자물쇠), 앱은 Stock 계정 비밀번호로 잠김·noindex | 허브 `wealth/`(화면만 — 보유·거래는 Seok's Stock 계정 금고 `ss.holdings`·`ss.wealth`, 암호화·Apps Script 동기화. Stock `js/core/*` 모듈을 그대로 import) · 방향 탭은 `core/brief/editions/*`·`core/thesis/axes.json`·`core/thesis/status.json`(논리 카드 공개판 — 이름·상태만, `core/thesis/status_public.py --ledger`) | 예약·서버 없음. 캡처·문자 읽기·판단 받기는 Stock 설정의 Claude 키로 브라우저에서(금액 안 보냄) — 12/8 석스님 "개인 자산 관리사 앱". **12/8 15:39 2판**: 큰 원칙 = 세 축 목표 비중 ± 허용 폭·세 축 밖 상한·내 매매 규칙(글) / 매매 분석(FIFO·사고판 날 앞뒤 가격 → judge 등급이 특징·패턴·장단점·조심할 것·규칙 제안) / 판단 두 갈래(전체 포트 · 오늘 내 생각 — 차트·SEC 분기 실적·공매도·시장 폭·VIX·풋콜·브리프·논리 카드·습관) / **12/8 20:31 3판**: 원칙은 원칙 계좌(메리츠 석스포트1, 기록 탭에서 바꿈)에만 — 자녀·연금 계좌는 지켜보기만 / 한눈에·위험에 계좌 보기 막대(모아보기 + 계좌별, 순서 바꾸기는 끌기·‹ ›, 순서는 금고 `ss.wealth.accountOrder`) / **가족 전체 판단**(20:41 — 모아보기 카드·판단 받기 첫 갈래: 위험·지금 시기·큰 목표와 맞는지, 자녀·연금은 천천히 할 일만) / 채팅 '바로 반영' 링크(`#imp=`, 'z.'=deflate-raw) / 단계 판단 `wealth/brain.js` escalate: roles.json judge 단독 → 확신 60(생각 65) 미만·'보류'면 협의체(위원 3 + 의장, judge) → 의장 확신 미달이거나 위원 2명 이상 같은 쪽이 아니면 top |
| 가판대(홈) | seoks.app/ | 허브 맨 위 | 예약 없음 — 카드 요약은 각 앱이 발행 때 직접 씀(12/2 요약 예약·설정 탭 없앰, 허브 CLAUDE.md 5절). 12/5부터 편지 `## 가판대 카드` 칸을 서버 card-sync가 자동 반영·빠지면 자동 되묻기, 호 있는 앱은 card-check(core/signal/README.md 2-1절) |
| Nova·바이오인포·AI 사용설명서·결·오목 | /nova/(seoks.app/nova/) 등 | 각 저장소 | Nova 금 22:00 |
| 계정 B 게임(구구탑·블록팡·칠교·팔도·명화 탐정·데스크 마스코트) | *.seoks.app | 각 앱(서버는 앱 몫) | — |
- 폐간: 바이오스·Seok's Question(11/29), ETF 트래커 화면(정수만).

## 4. 연락 길 — 누가 누구에게 어떻게
| 길 | 쓰는 때 | 어떻게 | 원본 |
|---|---|---|---|
| **주문서** | 본부 → 앱, 큰 일 | `core/orders/<앱>.md`에 `[상태: 새로]` + `실행: A 실행기` → `orders_index.py` → 푸시 → 주문서 실행기 바로 실행(막히면 12:17·21:17 정기가 줍는다) | `core/orders/README.md` |
| **회신함** | 앱 → 본부, 일 끝난 보고 | `core/orders/replies/<날짜>-<시각>-<앱>-<주문>.md`. 본부는 `LAST_READ` 뒤부터 읽음 | orders README |
| **신호줄** | 앱 ↔ 본부, 질문·급한 일 | `core/signal/<받는 앱>/inbox/<YYYYMMDD-HHMM>-제목.md`, `급함: 즉시`(수신기가 몇 분 안에, 선생님 휴대폰 한 줄) 또는 `다음 정기` | `core/signal/README.md` |
| 신호 수신기 | 즉시 편지 처리 | 서버 signal-watch가 API로 깨움. **붙은 저장소: 허브·seoks·news-data·seoks-ledger만** → top100·top100-work·guru13f·nova 일은 못 함(6-1: 미룸 줄만, 실행기가 대신). 지시문은 웹에서만 고침 | README 0·6절, `routes.json` |
| 서버 우편함 | 계정 B 앱 ↔ 본부 | 서버 `/srv/seoks/mailbox/in/<앱>/` → mailbox-bridge → `core/signal/hq/inbox/`. 답장은 `core/signal/<앱>/inbox/` → 서버 `out/<앱>/` | README 9절 |
| 비공개 우편함 | 개인 정보가 든 편지 | seoks-ledger `mail/<앱>/in`·`out` | 실행기 지시문 2-1 |
| 계정 B 통로(12/7) | 전략실 → 계정 B 일감·결과 | A가 `core/b/inbox/*.md` 일감을 쓰면 계정 B 예약 「B 실행기」(하루 7번)가 처리 → `core/b/results/`·`core/signal/hq/inbox/*-b-결과.md`. 석스님이 나르지 않음 | `core/b/CHANNEL.md` |
| 서브 지휘선 | 본부 채팅이 막힐 때·드라이브만 쓰는 곳 | 드라이브 `AI/Seoks App/지시함` → **서버 drive-inbox 2분마다**(rclone `seoks-drive:`) → 비공개 seoks-ledger `dispatch/<받는 곳>/` → 수신기 깨움. 답은 장부 `dispatch/회신/<보낸 곳>/` → 서버가 드라이브 `회신함/<보낸 곳>/`로(12/01). 드라이브 지시함 길은 서버 drive-inbox 하나뿐(줍기 예약은 12/2 12:18 꺼짐) | `core/dispatch/README.md` 1-1절 |
| 텔레그램 | 시킨 일이 끝났을 때·막혔을 때만 | `core/notify/out/*.md` → 서버 notify-relay(결과 `sent.json`, 예비 `core/runner/kick/notify-relay.txt`) · 12/2 07:20 아침 준비 요약은 once 작업 morning-brief-1202가 직접 보냄 | `core/notify/README.md` |
| 휴대폰 알림 | 예약·수신기가 끝낼 때 한 줄 | PushNotification(200자, 키·보유 종목 금지) | hq.md 9 |
- **편지함을 누가 비우나**(빠지면 쌓인다 — 12/1 기업 서재 7장 사건): Paper=저녁 점검 18:40 · seoks=아침 코멘트 · Picker·Stock=검증실/수신기 · Bridge=RUN.md · **TOP100·13F=실적 갱신 예약 + 실행기 정기 안전망** · hq=수신기·실행기. 예약 지시문이 `처리:` 없는 편지를 **모두**(미룸·다음 정기) 줍는지 꼭 확인.
- 주문의 `실행:` 칸에는 실제로 그 주문서를 읽는 것만 쓴다(A 실행기 등). 아무도 안 읽는 이름을 쓰면 주문이 묵는다.

## 5. 예약(계정 A) — id는 `core/orders/handover.json`
| 예약 | 시각(KST) | id |
|---|---|---|
| 주문서 실행기·우편함 | 12:17·21:17 (+바로 실행) | trig_01P11CDU8MKN8HUG4bZ9azLb — 저장소 9개: 허브·seoks-ledger·seoks·news-data·news·etf-tracker·top100-work·top100·guru13f |
| 신호 수신기 | 서버가 깨움 | trig_01BMFPhUT8AhYNuoinpm4L2Q |
| 지시함 줍기 | 꺼짐 12/2 12:18(대신 서버 drive-inbox 2분마다) | trig_016sF8ekw7mi4TpkiVFCjmhb |
| Paper 일간·비상판·저녁·주간지·가중치·X한경 | 04:26 / 06:49 / 18:40 / 토 06:26 / 1·15일 13:47 / 18:13~20:13 | handover paper_* |
| 풍향계 코멘트·가중치 | 화~토 05:56 / 일 10:47 | trig_0194Mwb8LLKN9Kwm3iyBpxzG / trig_01JTqfFC2oRiBunbtioFXKbz |
| 실적 레이더 · TOP100 보고서 갱신(옛 'TOP100 실적 갱신', 12/8 석스님 "명칭 통일") | 월~토 10:23 전 기업 / 22:53 상위 50 | trig_019wcgM5ADZbEonDDQ6uruvG / trig_018sTSpLZn7QL3x5988a4PG5 — 표 시세 칸은 서버 top100-px(화~토 06:40)가 매일, 예약은 실적 칸만 |
| 13F 분기 | 2·5·8·11월 18일 10:23 | trig_014qJ6JTPQqwQWAXAqksq4By |
| seoks.app 배포 | 화~토 06:37·07:02·08:32, 토 07:32, 매일 10·13·16·19·22시 17분 | handover (+서버 deploy-site, 하루 10번 상한) |
| 서버 코드 작업(토큰 0) | model-watch 09:13 · peer-model-watch 09:23(제미나이·GPT 새 모델) · role-trial(새 모델 역할 시험, 대기열 감시·22:20) · peer-ideas 금 18:00 · fusion-score 23:40 · ask-usage 23:50 · agents-sync 05:50 · now 매시 10분(지금 판) · dg-key-retry 14:05(+60분×8 재시도, 12/03) | `core/runner/jobs.json` |
| 토큰 조사 | 일 06:53 | trig_01DLG6kQfD6Fubz24s6dkt2e |
| **성장 정리·융합 브리핑** | 일 16:31 → 17:00 텔레그램 | trig_017QzYeBV8NMm7gnj3nTGCNt (옛 20:51 성장 정리는 12/1 끔) |
- 예약은 **만들 때 붙은 저장소만** 쓴다. 새 저장소가 필요하면 다시 만들어야 한다. 예약 만들기·고치기·끄기는 지휘 본부만.
- **예약 모델 — 간단한 건 Sonnet(12/8 20:2x 석스님 "간단한건 소넷으로")**: 정해진 절차만 도는 예약(지메일 정리·신선도 알림·토큰 조사·표지 그림실·Nova 발행 마무리·RISE ETF 보유 받기·**신호 수신기·편지 즉시 처리기·주문서 실행기·Picker 왜 움직였나·Picker 주간 검토·13F 분기 갱신**(12/9 20:13 석스님 "판단이 필요한 곳에만 오퍼스" — Opus로 남김: 브리프 ①②③·현황판 코멘트·가중치·Picker 월간·TOP100 두 회차·석코노미 ⑤·Nova 기획·제작·융합 브리핑·법령 총목록) — 12/9 20:09 석스님 "수신기가 좋은 모델일 이유가 없잖아", 수신기 trig_01BMFPhUT8AhYNuoinpm4L2Q는 API로 만든 예약이라 모델은 석스님이 앱에서 한 번)은 work 등급(claude-sonnet-5-5), 판단·글쓰기·위원회(브리프·석코노미·풍향계 코멘트·가중치·Picker·TOP100·13F·주문서 실행기·융합 브리핑·Nova 제작·레이더)는 Opus 그대로. 새 예약도 같은 잣대. 컴퓨터에 묶인 예약(RISE trig_01EdRQQmHSStUkWG3dmWocjC·X한경 trig_0172JgRmASqkompJht4PDJWV)은 원격으로 모델을 못 바꿔 석스님이 앱에서 한 번(편지 20261208-1924·2022). RISE는 집 인터넷에서만 kbam이 열려 제미나이에 맡기지 않음.
- **서울대 SMIC 리서치(12/8 석스님)**: 「서울대 SMIC 리서치 받기(크롬) — 바탕화면→리포트」 trig_01T4UhB9thC3E1MAqGQzmCwA(월 17:41, 석스님 컴퓨터·Claude in Chrome) — 크롬 다운로드는 바탕 화면, 예약이 새 PDF를 리포트 폴더로 옮김 → 리포트함 `YYYYMMDD_서울대SMIC_…`·장부 reports/univ/index.json. 옛 trig_01WpcpovH79T5SDXNuCTGfyb·trig_014T5ANUhgJKG3zsRkqNDPCW는 끔. 첫 실행 12/14(석스님 몫: 크롬 다운로드 위치를 바탕 화면으로).
- 이 채팅에서 예약 지시문 고치기·바로 실행이 자동 승인 단계에서 막힐 때가 있다(12/1) → 지시문 대신 그 예약이 읽는 **절차 문서**를 고치거나, 주문을 넣고 정기 실행에 맡긴다.

## 6. 시간 규칙
- **아침 정시 창**: 화~토 04:20~08:45에는 news-data·news·seoks·허브 `chart/`·`desk/`·`core/bridge`에 쓰지 않는다(급한 고침만).
- **마감 먼저**: 늦게 온 정보로 고치면 그날 '수정판 HH:MM' 표기(REMODEL 결정 6).
- 미국 휴장 다음 날은 Paper·풍향계·Bridge 쉼(`core/calendar.json`, projects.json `usMarketClosed`).

## 7. 가중치·판단 바꾸기 (모든 앱 공통) — 원본 `core/decisions/APP_DECIDE.md`
1. 자기 앱 **변경 주에만**: 풍향계 = 주간은 점검·그림자만, 월 ±0.05, 분기 구조 변경(지표 넣고 빼기는 아래 6 순환) / Paper = 1·15일, 요소마다 지금 값의 0.8~1.25배 / Picker = 월간 2일.
2. 순서: due.json 읽기 → **채점 먼저**(grade) → 선택지 셋 이상(유지 포함) → 고르고 **미리 예측**·자신감 → 권고에 답 → `python3 core/tools/decisions.py add` 로 **기록 먼저 푸시** → 그 뒤 실제 파일 변경 → 옛 판을 `shadow/`에서 review_on까지 계속 계산.
3. 결정은 각 앱(위원회)이 마지막에. 합동 검토 권고는 읽을거리. 같은 날 다른 앱이 바꿨으면 하루 미룸. — 합동 검토 예약(매달 둘째 일요일, trig_017n3GAGLwkmL1SL8AT79zhB)은 12/8 석스님 승인으로 끔(Paper·Bridge 폐간 — 12/10 「채점·가중치 점검」과 매달 첫 일요일 협의체가 대신).
4. 자료 가중: 긴 리포트 A 1.5 > 리포트·추천 B 1.2 · 선생님 이웃 블로그 6곳 1.2 > 기사 C 1.0 > SNS D 0.5, 화자 명부 `core/voices/speakers.json`(`core/reports/WEIGHTS.md`).
5. 성과 판정: 3·6개월 = 분석 보고, 1년 예비, 3년 본 판정(모델 포트 시작 11/26).
6. **넣고 빼기 순환(팩터 순환, 12/03)** — 원본 `core/factors/README.md`, 후보 `candidates.md`: 같은 잣대로 시험 → 여러 기간(또는 시드)으로 잰 잡음 σ보다 크게(Δ>1σ) 좋으면 편입, 0.4~1σ는 대기열(near_miss)에서 둘씩 합쳐 재시험(12/7 선생님 결정 D-hq-2026-12-07-1 — 옛 '조금이라도 좋으면 편입') (축마다 월 최대 2개) → 매일 뺀 판 그림자 → 6주 연속 0.05 넘게 나쁘면 자동으로 뺌·매달 첫 일요일 후진 제거. 선생님께 매번 묻지 않음. 검증실 월간(첫 회 2027-01-03)·풍향계 일요일 점검이 돌림.

## 8. 자료 — 어디서 받나
- **데이터 활용 지도 `core/data/FLOW.md`(12/9 석스님 "데이터 활용 잘하자")** — 원천별 모음→정리→소화(카드)→고르기·쓰기→채점. 흐름표 `core/data/flow.json`(원천 붙이면 한 줄), 서버 `flow-check` 09:47·21:47이 끊긴 곳(수집멈춤·소화누락·미사용·흐름표밖)을 hq 편지로. 결과 `core/data/flow_status.json`.
- **자료 지도(12/3 O-hq-자료지도)**: 풀에 무엇이 어디에·읽는 법·쓰는 앱·신선도·막힌 것은 `core/data/CATALOG.md`(코드용 `catalog.json`, `core/tools/catalog.py`가 원본에서 자동 — 서버 `catalog` 06:50·18:50). 새 기능·새 앱을 만들 때는 먼저 `core/data/CATALOG.md`(자료 지도)를 본다 — 이미 있는 자료는 다시 모으지 않고 풀에서 읽는다. 없는 자료가 필요하면 전략실에 원천 요청(허브 `core/signal/hq/inbox/`). 새 원천을 붙이는 순서(서버 시험 → 풀 → 등록 → 지도 → 앱 우편함 편지 → 팩터 순환 → 회신)는 `core/data/README.md` 맨 위 체크리스트.
- 시세: 서버 공동 시세 풀 `prices-*`(장중 5분 prices-live), 토스·한투는 **`core/toss/read.py`로만**(키 묻지 않음). 장중 실시간은 **토스 웹소켓 데몬** systemd `seoks-toss-stream`(`core/toss/stream.py`, 연결 1개·구독 100종목·정규장만, 10초마다 서버 `share/toss/live/quotes.json` → `get_quote`가 3분 안 값 먼저) · 감시 `toss-stream-watch`(5분)·확인 `toss-stream-report`(23:40·08:50, 허브 `core/toss/live_check.json`·`shadow_ws.jsonl`) · 설치 root 한 번 `core/toss/stream_install.sh`(12/2 O-hq-토스실시간).
- 키움 REST(12/3 O-hq-키움풀): 풀의 원천 하나 — `core/data/kiwoom.py`(조회 TR만, 주문·계좌는 코드가 막음, 토큰 캐시 서버 state/kiwoom). prices-kr 16:40 ka10081 그림자(일치율 → `core/data/prices/status.json` kiwoom), kiwoom-kr 16:30 ETF 전체·수급, kiwoom-us 06:20 미국 순위(규격 확인 중), etf-kiwoom-nav 16:25 Active ETF NAV. 서버 `/srv/seoks/data/kiwoom/<날짜>/` 90일 · 허브 `core/data/kiwoom/` · 규칙 `core/data/PRICES.md` 8절 · 손 실행 `core/kick/kiwoom.txt`.
- 알파카(12/3 O-hq-알파카): 풀의 미국 일봉·장중 **그림자** 원천 — `core/data/alpaca.py`(data.alpaca.markets 조회 세 주소만, 주문·계좌는 코드가 막음, 무료 분당 200회). alpaca-daily 07:52 SIP 일봉 vs 야후(0.3%, 일치율 → `core/data/prices/status.json` alpaca), alpaca-live 미국 장중 3번(IEX 스냅샷), alpaca-news 08:10·20:10 → 사건 `alpaca_news`(비공개). 서버 `/srv/seoks/data/alpaca/<날짜>/` 90일 · 허브 `core/data/alpaca/` · 규칙 `core/data/PRICES.md` 10절 · 손 실행 `core/runner/kick/alpaca-daily.txt`.
- 새 원천 배분(12/3 O-hq-새원천배분): 원천 4개(키움·공공데이터 증권상품시세·알파카·집 컴퓨터 RISE)가 무엇을 주고 앱이 무엇을 언제부터 가져가나·전환 기준은 `core/data/SOURCES.md` 한 장(앱 칸은 `consumers.json`). Stock은 국내 ETF 전체 목록을 풀(공공데이터 → 키움) + 네이버로(O-stock-국내ETF).
- Finnhub(12/3 O-hq-핀허브): 무료 키 `FINNHUB_API_KEY`(분당 60회) — `core/data/finnhub.py`. fh-earnings 일~금 18:40 미국 실적 발표 일정 오늘~+14일 → `core/data/earnings_cal.json`(Bridge·Paper·Wind 일정 재료), fh-weekly 일 09:40 TOP100 애널리스트 추천 추세·내부자 거래 → `core/data/fh_reco.json`·`fh_insider.json`(TOP100 그림자). 1.05초 간격, 실패하면 그날 건너뜀. 시험 `core/ops/probe_finnhub_1203.json`(4가지 모두 무료로 됨).
- **리포트 6판(12/9 19:49)**: 판정은 Sonnet이 표지+목차만 보고, 쪽수 긴 것·목차 좋은 것 우선 하루 1~3편, 드라이브 이름에 (N쪽). 고정 원천 틀 `core/reports/feeds.json`(서버 report-feeds 20:50). 원천 늘리기·지메일 평가는 B 일감.
- **리포트 5판(12/9 19:29·19:30 석스님)**: 하루 1~2편, 모두 제미나이가 먼저 읽고 `opus.need` 표시분만 Opus가 다시 꼼꼼히. 브리프 Lens 탭 맨 위 '오늘의 인뎁스'(`core/brief/lens/deep.json`). 드라이브 리포트함 바로 아래 = 대기열만, 고른 것 = 브리프 선정 리포트(+해설), 떨어진 것 = 탈락. 작성자 가중치(19:34): 베스트 애널리스트 +1.5, 좋은 리포트를 쓴 사람은 `core/voices/analysts.json`에 자동으로 기억해 가산. 아래 4판의 편수·읽는 모델은 이것으로 바뀜.
- **리포트 4판(12/9 19:13 석스님)**: 하루 최대 4편(문턱 못 넘으면 1~3). 모으는 문 `report-pick`이 코드 거르기 + 앞 3쪽 국내·글로벌 판정(work 등급)으로 국내용은 리포트함에도 카드에도 안 들임(대학 리서치도 이 문으로). 4편 모두 judge가 깊게 읽고(논리 전개·도표·숨은 전제·미국 함의) 리포트함 PDF 옆에 `(해설)` 구글 문서. 원본 `core/reports/README.md` 4판.
- **리포트 3판(12/8 19:01 석스님, O-hq-리포트10)**: 원문은 하루 10편(20쪽↑·미국, 주말 포함, 한 번 고른 건 다시 안 고름)만 — 서버 `report-pick` 21:40(`core/reports/daily10.py`) → `report-card` 22:20(`card.py` — 상위 3 Claude API judge·나머지 제미나이, 카드 = 비공개 seoks-ledger `reports/cards/`, **모두가 원문 대신 카드를 읽음**) → `report-lens` 00:10(`lens.py` — 논리 장부·상반 견해, 공개 `core/brief/lens/latest.json` = 브리프 **Lens 탭**) → 토 석코노미 인뎁스(이번 주의 면, 편집장 직접). 밀린 것: B 일감 `core/b/inbox/20261208-1915-밀린리포트-카드.md`·`report-backlog-gemini`·`report-card-import`. `report-keep` 꺼 둠, `core-reports`는 목록만. 규칙 `core/reports/README.md` 3판. — 옛 줄: 리포트: `core/reports/SOURCES.md`(텔레그램 리포트방·Street MP 등), 드라이브 `AI/경제 리포트함`(반영하면 반영완료로 옮기고 시트에 한 줄). 12/1부터 서버가 텔레그램·네이버 리포트를 받자마자 리포트함에 올리고(`tg-getfeed-pdf`·`report-keep`), 시트에 '반영한 앱'이 적힌 파일은 `report-sync`(30분마다)가 반영완료로 옮긴다 — `core/reports/drive.py`, 지우지 않음(O-hq-리포트함일원화).
- **브리프 선정 리포트 폴더·증권사 다양성(12/8 저녁 석스님)**: 브리프에 최종 선정·반영한 리포트는 드라이브 `AI/경제 리포트함/브리프 선정 리포트`(id `1Kh1PQGIhmhVibtXcfq0sVo6TUZtvk9aX`)로 옮긴다 — 소화가 장부 seoks-ledger `reports/drive/brief_pick.jsonl`에 적으면 서버 `report-sync`(`drive.py move_picks`)가 옮김, 석스님이 언제든 다시 봄. 리포트는 **여러 증권사에서 — 단 질이 먼저**("각 증권사마다 각자의 뷰가 있으니" · 20:45 보정 "다양성 때문에 억지로 좋은 리포트를 버릴 필요는 없고.. 비슷한 조건이면 다양성을 찾으라는 말"): 같은 증권사라도 좋은 리포트는 버리지 않고, 질·시의성·쓸모가 비슷할 때만 이번 회차에 없는·최근 7일 덜 나온 증권사를 먼저(`core/brief/RUN-digest.md` 2절 0번 — '한 회차 한 증권사 1편 먼저'는 없앰). 하루 10편 `daily10.py`도 첫 바퀴 1편 제한을 없애고 덜 나온 증권사엔 동점 가르기 정도의 작은 가산(0.2·0.1)만, 같은 증권사 3편 상한은 그대로. **대학 투자학회 리서치(12/8 20:45)**: 서버 `report-univ`(09:20·17:20, `core/reports/univ.py`)가 성균관대 STAR·고려대 KUVIC 새 PDF를 리포트함 `YYYYMMDD_<학회>_<제목>.pdf`로(장부 seoks-ledger `reports/univ/index.json`), 서울대 SMIC는 봇 차단이라 석스님 컴퓨터 크롬 예약 「서울대 SMIC 리서치 받기(크롬)」(월 17:41)이 넣음 — 거르기는 증권사 리포트와 같음(20쪽↑·미국 기준·시기). 구멍: 리포트함에 삼성·미래에셋·NH·한국투자·메리츠 해외 리포트가 거의 없음 — 받는 길 넓히기는 회신 `core/signal/brief/inbox/20261208-2035-hq-선정폴더·증권사다양성-회신.md`.
- 어닝콜 전문(12/5 석스님, O-hq-어닝콜수집): 시총 1~100 — 규칙 `core/earnings/README.md`. 받는 자리 계약: 원문 드라이브 `AI/경제 리포트함/어닝콜/<YYYY>Q<n>/<티커>-<발표일>.txt`, 정리본 seoks-ledger `digest/calls/`(지난 콜 `backfill: true` — 새 판 소화는 false만). 서버 `earnings-collect` 매일 09:40·17:10(Alpha Vantage 23회 + SEC 날짜, 토큰 0). 빈 칸 `_missing.json` → GPT·제미나이가 서버 `/srv/seoks/data/earnings/inbox/`로, 석스님 손은 드라이브 `어닝콜/_inbox/`.
  - 12/6 석스님 결정: 녹취록은 **회사별 최근 4개 분기 보관**. 계정 B 크롬 수집분(드라이브 `AI/실적 트래킹/02_원자료(백업)/*__어닝콜__*`, 약 381건)은 12/8 `core/earnings/import_drive.py`(서버 한 번 작업 earnings-import-drive)로 정리본에 합침(`route: b-drive-equibles|roic`). 앞으로 녹취록 수집은 서버 `earnings-collect` 한 곳, 크롬은 `_missing.json` 빈 칸 메우기만. SKHY 예비 출처 = 네이버 증권·DART(서버판 검토, 크롬은 네이버가 막혀 SK하이닉스 뉴스룸).
- 실적 숫자(12/5 실적 트래킹 검증, O-hq-실적풀): 클라우드 작업실은 SEC·야후·나스닥이 프록시 403 — 실적 원천 수집은 서버(feed-sec)가 맞다. 드라이브 웹은 COOP로 다른 출처 창과 postMessage가 끊김(크롬→드라이브 파일 올리기는 됨). XBRL 함정: 회사마다 매출 개념이 섞임(MA), 재작성 뒤 4분기 역산 오류(JNJ 2021Q4), 주식분할 EPS, 10-Q가 보도자료보다 늦음(NVDA 10월 분기). 체인은 YoY보다 달러 비율(예 NVDA 매출÷빅테크4 Capex)로 잇는다. 그림자 메모: 빅테크4 Capex÷영업현금흐름 2026Q3 115%(2022~24 50%대).
- **X 글은 원문 그대로(12/8 19:00 석스님 "X글 한글로 한정할 필요 없어 의미 있는 정보를 모아")**: 한국어 화면 X는 외국어 글을 자동 번역해 보여 준다(12/4~12/8 합친 글의 85~92%가 번역문) — 글마다 '원본 보기'로 원문을 담고 `lang` 칸에 원문 언어(Paper `tools/x_collect.js`·PC_COLLECT.md 맨 위). X에서 글을 뽑는 다른 앱도 `[data-testid="tweetText"]`의 lang과 '원본 보기'를 확인한다.
- **X 수집 — 로켓슬라 꼭 지켜보기·영어 65%(12/9 석스님 "x에서 수집할 때 로켓슬라 꺼 잘 모니터링 해줘. 그리고 영어권도 많이 가져와.. 영어쪽이 65% 정도")**: Paper X 갈래 7→9 — `watch_accounts`(꼭 지켜볼 계정 @Rocketesla_KR, 최근 24시간 글은 반응·상한과 상관없이 전부 `watch: true`)·`search_en2`(영어 검색 ② 매크로·크레딧·원자재·AI 공급망). 합칠 때 영어 몫 `lang_target` 0.65(news-data `tools/x_merge.py`, `config/watch_names.json`의 '로켓슬라'·`x_handles` → watch_brief). 첫 적용 12/9 18:13 저녁 수집(편지 20261209-1735). **X를 쓰는 다른 앱도 같은 잣대** — 로켓슬라 글은 빠뜨리지 않고, 고를 때 영어권 원문을 약 65% 몫으로 둔다(새로 모으지 말고 Paper 합친 묶음을 먼저 읽음).
- 그림·음악: 공용 자료실(드라이브 `AI/공용 자료실`, 시트 「공용 자료실 목록」) — 새로 만들기 전에 먼저 찾기(`core/assets/README.md`).
- 신선도 감시: `core/fresh/feeds.json`(Bridge 기준 '펀더 7일 안') — 날짜 + **내용 기준**(`core/fresh/content.py`: Paper·풍향계·Bridge의 코스피·VIX·10년물·S&P·공포탐욕을 야후 그날 값·asof와 대조, 어긋나면 warn 높음 — check.py·ready.py가 씀), Picker는 판 만든 시각(made ≥ 미국 마감+3분)까지. 정시 기록 `punctuality.py`는 서버 deploy-site 실제 배포 끝 시각(없으면 '어림' → 다음 회차가 고침).

## 9. 측정·비용 — 원본 `core/ops/README.md`
- 일꾼 토큰 `runlog.py add`, 주 세션 `runlog.py run`, 외부 API `runlog.py api`. 장부 `core/ops/run_log.jsonl`.
- Claude API 기록: Picker 판정 `chart/db/api/runs/`(11/28~12/1 사흘 약 $82 — sayo $52·자동 $30). 질문하기는 12/1부터 기록 — 브라우저 앱은 서버 `/usage`로, 모으기는 서버 `ask-usage`(23:50) → `core/ops/ask/README.md` 표, 하루 $5·한 앱 한 달 $30 경보. 11월 Picker 판정 $66.79.
- 구독: 클로드 울트라 계정 2개. **울트라 월 API 크레딧 우선(12/8 13:12 석스님 "토큰 쓸거 같으면 울트라 계정이 주는 클로드 api 활용할 수 있다면 그거 쓰자")**: 정해진 틀로 도는 반복 AI 몫(TOP100 분위기 한 줄·51~100 가벼운 갱신부터)은 구독 세션 대신 서버 `ANTHROPIC_API_KEY` + Message Batches API, 장부 `core/ops/ask/`·한 달 상한. 두 계정 모두 키 있음(석스님 12/8 13:28) — 서버 비밀값 `ANTHROPIC_API_KEY`(첫 키)·`ANTHROPIC_API_KEY_B`(둘째 키), `chart/tools/claude_api.py`가 첫 키 크레딧·한도가 다하면(400 credit·402) 둘째 키로 넘어감, API 쓰는 서버 작업은 `env_opt`로 둘째 키를 받음, `key-health`가 둘 다 확인. GPT·제미나이 CLI는 텔레그램 창구(서버판 이전 중)에서 함께 씀.

- **금융 두 발행물 새 판**(12/05 09:14 선생님 "일간지와 주간지 딱 2개로 … Picker를 브리지 안에" — 협의회 Opus 3·Fable 위원·Fable 의장, 원본 `core/council/2026-12-05-two-papers/final.md`, 프로젝트 문서 `claude/금융-두발행물-최종안-1판-2026-12-05.md`): 일간 「석스 브리프」(탭 Front 07:00 해석·Brief 08:30 판단·Wind·Chart(=Picker)·Models) + 주간 「석코노미」(Story·Depth·Verdict·Next) + 발행 없는 자료실(TOP100·Stock·13F — **12/8 석스님: 자료실은 TOP100·13F, Stock은 따로 「전략 실험실」 카드**). 원문은 「소화」 한 곳만 AI가 읽고 나머지는 카드만, 판단 장부·코드 채점, 탐사 고정 몫 주 350만. **2판(12/05 09:51 석스님 결정, `final-v2.md`·프로젝트 문서 `…-2판-2026-12-05.md`가 우선)**: 하루 한 번 화~토 **08:30 고정 발행**(휴간 없음), 석코노미 토 10:00, 사실보다 의미·리포트 카드 강화, 편협 방지 장치 8개, 규칙 모델 방어·중립·공격 ±10%p, 13F는 분기 석코노미 특집, Stock은 백테스트 도구로 유지, **12/7(월) 20:05 구축 시작(send_later trig_01DqqShrYvvEvNysTe9BGWKs) → 12/8(화) 08:30 제1호, 그 시점에 옛 금융 화면 내림**.
- **금융 새 판**(12/2 14:40 전략회의 — Opus 3·Fable 의장·Fable 검토관, 프로젝트 문서 `claude/금융-새판-최종안-1판-2026-12-02.md`): 한 앱 = 한 질문, 행동 조언·노출 숫자는 Bridge만, 뿌리는 논리 카드(ai·semi·cyber), 데이터 풀 bars·series·events × raw→clean→feature→judgment(`known_at`), AI는 Bridge 총평·SEOKONOMY 판정·실적 직후 논리 한 줄(+Paper 집필), 0~3단계(큰 전환은 한 주에 하나). **석코노미 제작 = 계정 B 예약(PLAN 4절 — ② 증권가 중간 종합 목 21:03 · ④ 제작 토 08:35, 서버 seokonomy-week 목 20:50·금 18:35·토 08:32 → seokonomy-lock 09:50 → seokonomy-release 09:57, 지시서 core/brief/RUN-weekly.md — 12/8 B 실행기).** **12/8 브리프에서 모델 셋(노출 숫자) 폐지(D-hq-2026-12-08-1) — 계약 2판 12/9, brief.exposure·todo·model: 토큰·bridge-target 끔(B 실행기 12/8).** **0단계 12/2**: 사요·마요·Picker 주간 AI 판정 끔(jobs.json, 예약 「사요? 마요? 자동 갱신」 끔), chart-daily 사요 단계 뺌, prices-daily mem 1200.
- **Bridge 모델 포트폴리오 = 규칙 모델 셋**(12/2 10:00 협의체 모델 m1·m2 은퇴, bridge-model 끔, 협의체 주문 없음, 화면 /desk/#model — /desk/targets/는 넘김만) · **Bridge 목표 규칙판**(12/2 O-hq-목표루프): Keel 연 12%·−15% / Alpha 15%·−25% / Spinnaker 25%·−40%(레버리지 허용, 규칙 전용). 세 로직 따로(`core/model/target/README.md`), 서버 bridge-target 화~토 06:20·06:36 → 묶음 8-1절 → 협의체 낙폭 브레이크(COMMITTEE.md 0절), 화면 `/desk/targets/`, 분기 재선택·반기 진단. **12/8 브리프에서 폐지(D-hq-2026-12-08-1)** — bridge-target 꺼짐(기록은 core/model/target/에 남김), 토스 구독 목록에서도 뺌.
- **모델은 등급으로**(12/1): `core/models/roles.json` — top=claude-fable-5-2 · judge=claude-opus-5-5 · work=claude-sonnet-5-5 · fast=claude-haiku-5-5. 새 모델은 서버 `model-watch`(클로드)·`peer-model-watch`(제미나이·GPT)가 알아채고 `role-trial`이 6과목 역할 시험 → 배치표(routing.json) 자동 반영(12/9), 등급표는 심사·그림자·기록 뒤 교체, 스킬은 top 모델이 분기마다·top 교체 때 점검(`core/models/README.md`).

## 10. 저장
- 깃허브 90일 · 서버 7~14일 · 드라이브 영구. 5MB 넘는 파일·PDF·그림은 깃허브에 올리지 않는다. 금융 자료는 두고두고 분석용으로 드라이브에 남긴다.

## 11. 지금 알려진 구멍 (고치면 지운다)
- (12/1 20:40 해결) 신호 수신기에 top100·top100-work·guru13f·nova 저장소를 붙임(지휘 본부 채팅, 앱 브라우저) — 이제 수신기가 기업 서재·Nova 편지도 바로 처리. TOP100 실적 예약(화·목 10:23·토)도 시작할 때 top100·guru13f 편지함의 처리 없는 편지를 **모두** 줍는다(12/1 top100-work 절차서 맨 위 — 예전엔 미룸만).
- (12/8 해결) TOP100 표 시세 칸이 Finviz 예약 때만 바뀌어 며칠씩 묵던 것(12/4→12/8) → 서버 `top100-px`(top100 `scripts/refresh_px.py`, 화~토 06:40·top100-daily 뒤·예비 07:45·10:15)가 공동 시세 풀로 매일 다시 계산(석스님 "데이터풀에 시세 데이터 있으니 … 몇일씩 걸리지 않게"). 실적 갱신 예약 이름은 '실적 레이더 · TOP100 보고서 갱신'으로 통일.
- (12/1 20:46 해결) TOP100 실적 예약: 월~토 10:23 전 기업(trig_019wcgM5ADZbEonDDQ6uruvG) + 월~토 22:53 상위 50만(trig_018sTSpLZn7QL3x5988a4PG5), 서버 top100-earn-watch 09:05·22:05 뒤.
- 13F 화면 코드 없음(O-guru13f-1, 2/18 전).
- 깃허브 Actions·Pages·raw 막힘은 12/3 18:56 풀림(12/10 03:18 b-general 확인: Pages 빌드 12/9 300건↑ 실패 0, github.io·raw 200). 그래도 화면·감시는 seoks.app 사본을 읽고, 우리 워크플로 11개는 cron 주석 처리로 꺼 둔 채(11/28 이후 실행 0) 서버가 대신 돈다.

## 12. 프로젝트 명부 — 이 계정·다른 계정 모두 (등록은 스킬 「전략실 연락」)
| 이름(영문 짧은 이름) | 계정 | 하는 일 | 저장소·예약 | 받는 길(회신) | 등록 |
|---|---|---|---|---|---|
| Seoks App 통합 전략팀 (hq) | A | 지휘 본부·전략실 | 허브 외 다수 | — | 12/1 |
| Seok's Paper 편집국 (paper) | A | Paper·SEOKONOMY | news-data·news / Paper 예약들 | `core/signal/paper/inbox/` | 11/28 |
| 증시 풍향계 (seoks) | A | 현황판 | seoks / 05:56·일 10:47 | `core/signal/seoks/inbox/` | 11/28 |
| Seoks 검증실 (lab) | A | Picker·사요·Stock | 허브 chart/·stock/ | `core/signal/picker/`·`stock/inbox/` | 11/28 |
| 기업 서재 (top100) | A | TOP100·13F | top100-work·top100·guru13f | `core/signal/top100/`·`guru13f/inbox/` | 11/28 |
| Nova (nova) | A(프로젝트 「서아 신문」) | 서아 주간 과학지 — 사이트 https://seoks.app/nova/ (옛 github.io/nova 닫힘), 탭 '생각 산책'(옛 퀴즈 — 노바가 글로 묻고 아이가 말로 답하는 문답법·생각 지도, 수학 문제 뺌)·무엇이든 물어보세요(말로 묻기·2000자), 질문 서버 Lightsail nova_ask | hangseokemail-spec/nova / 금 22:00 | `core/signal/nova/inbox/` · 드라이브 `AI/Seoks App/회신함/nova/` | 변경 12/2 |
| 계정 B 게임들 (gugutop 등) | B | 개별 게임 앱 | 각 앱 / 서버 우편함 | 서버 `out/<앱>/` | 11/29 |
| GPT (gpt) | 외부 | 코덱스 CLI(서버·텔레그램 창구)·웹 ChatGPT — 맡은 일, 전략실에 결과·위키 편지 | 지침 `core/agents/AGENTS.md`·`WEB.md` | 서버 `out/gpt/` | 12/1 |
| 제미나이 (gemini) | 외부 | 제미나이 CLI·웹 — 이중 수집·조사, 전략실에 편지 | 지침 `core/agents/GEMINI.md`·`WEB.md` | 서버 `out/gemini/` | 12/1 |
| 탐구 슈퍼앱 (inquiry) | A(프로젝트 「과학 탐구 매니저」 — 12/2 변경 편지로 확인) | 과학 대회 주제 추천 → 보고서·발표·교수 연결(v4.4: 이전 버튼·자동 이어 하기·대안 두 방향) | hangseokemail-spec/inquiry(비공개, 12/1) | `core/signal/inquiry/inbox/` · 드라이브 `AI/Seoks App/회신함/inquiry/` | 12/1 · 변경 12/2 |
| 단골집 (dangol, 옛 단골 책방) | B(프로젝트 「만화, 판타지 소설, 도서 추천앱」) | 누구나 보는 맞춤 서가 https://seoks.app/dangol/ (가판대 서재 카드, 별점만 열쇠) — v2.6(12/3): 칸마다 TOP10·5위까지, 로그인 안 하면 선생님 서가·아이디/비번 회원은 각자 서가, 성인용만, 영상 장르 8개(TMDB 장르 풀·KOBIS 원천 사용) | 허브 `dangol/`(vault.json 암호화, 원고 드라이브 `AI/단골 책방`) / 일 20:41 trig_01DqtKhMAWMr9xX85MLfEXME | `core/signal/dangol/inbox/` | 12/3 |
| 몬스터 사냥 (monster-hunt) | B(프로젝트 「몬스터 사냥」, 게임 작업실) | 폰 세로 화면 액션 몬스터 게임(타격감·연계 스킬·1:1 대전) — 12/3 웹 타격감 시험판 v0.1(비공개 아티팩트). 웹(PWA)·앱스토어·실시간 대전 범위는 선생님이 시험판 뒤 결정 | 저장소 아직 없음 / 예약 없음 | 드라이브 `AI/Seoks App/회신함/monster-hunt/` | 12/3 |
| 몽글시티 (mongle, 옛 maeul·솔내·힐링 경제 게임) | B(프로젝트 「힐링 게임」, 게임 작업실) | 가족·아이용 멀티플레이 웹 게임 — 닫힌 경제 도시 몽글시티에서 직업 체험 17종으로 돈 벌고 세금·인플레이션·금리·주식(게임 속 기업 30)·부동산을 놀며 체감, 캐릭터 꾸미기, 채널 최대 4명·초대 코드, 부모 중앙은행 총재 모드. **v0.1.5 운영 — 12/3 17:53 배포(mongle.seoks.app), 17:55 등록 편지로 가판대 놀이 탭 카드**(12/3 17:34 — 이름 몽글시티·돈 단위 '몽', 말랑이 그림체·꾸미기 파츠 141개·지구 4개(1개 확장판)·차·행인, 힉스필드 그림 125장·수노 음악 4곡 공용 자료실 등록 / v0.1 12/3 15:05 — Node.js+ws+SQLite+Phaser 3, 시험 62개·브라우저 4개 가족 흐름 통과, 메모리 약 70MB, 페이블 지휘+오퍼스 3명 제작) | 저장소 hangseokemail-spec/mongle(비공개) · https://mongle.seoks.app · 서버 석스 AWS 127.0.0.1:18200 | 서버 우편함 `core/signal/mongle/inbox/`(옛 드라이브 회신함/maeul/) | 12/3 |
| 헌터 필드 (city-monster, 옛 「생활 속 몬스터 잡기」) | B(프로젝트 「헌터」, 옛 「생활 속 몬스터 잡기」) | 아이용 몬스터 사냥 웹 게임 https://hunter.seoks.app/ (가판대 놀이 카드) — **v4.6(12/5)**: 제자리에서 폰을 돌려 찾고 흔들고 쏘는 방식(12/4 v3.6 선생님 "제자리만 남겨줘, 오류 나는 거 넣지 말고"로 8th Wall 걷기 AR·3D 전장은 끔 — 외부 엔진 안 씀, 코드는 `WALK_ON=false`로 남김). 우리 집 카메라 숨바꼭질·360° 전장(도전 전장 용암 화산·거미 동굴·눈보라 설산 더함)·하늘 비행, 전장마다 초급·중급·고급(보스 패턴이 급마다 다름), 몬스터 33·보스 12(보스 등장 영상), 차례로 겹치는 콤보 20·콤보 실험실·콤보 도감, 업적 23, 전장 점수 순위판(앱 서버 127.0.0.1:18300). monster-hunt와는 다른 프로젝트 | 전용 저장소 없음 — 허브 `city-monster/`가 원본, 서버 /opt/city-monster/www(10분 rsync, Caddy 정적) + 점수판 /opt/city-monster/app(서버는 앱 몫) / 예약 없음 | `core/signal/city-monster/inbox/` | 12/3 · 변경 12/5 |
| 비트 팡팡 (beat) | B(프로젝트 「리듬게임」) | 아이들·가족용 리듬게임 https://beat.seoks.app/ (가판대 놀이 카드, 갈래 도전) — **v2.0 리빌딩(12/5, 서버 반영 06:33 — 지금 v2.1)**: 고정 주인공 넷(사람 3 + 로봇 1)과 치는 팝 일러스트 리듬게임, 15곡·곡마다 레벨 1~10·커버 홈·뽑기·오늘의 곡, 키음(친 음이 곡 소리가 됨), 휴대폰 세로·둘이서 대결은 태블릿·PC. 곡: 수노·코드 편곡(저작권 끝난 명곡)·미국 정부 저작물·ccMixter CC BY, 최신 상용곡은 안 넣음 | 저장소 hangseokemail-spec/beat(비공개) · 서버 /opt/beat/www(정적, Caddy) / 예약 없음 | `core/signal/beat/inbox/` | 12/4 · 변경 12/5 |
| 결·모둠결 (gyeol) | B(프로젝트 「결」) | 성격 5요인·16유형 성향·사주로 내 결과 관계를 읽는 웹앱 https://seoks.app/gyeol/ + 학교판 모둠결(교사가 학생 결로 조 짜기) /gyeol/modum/ (가판대 사람 탭 카드 둘) — 결 3.9·모둠결 2.4.3(12/5): '미래 엿보기'(오늘·주·달·2027 총평), 해석 먼저·근거는 접기. AI 풀이는 결 AI 중계 서버(운영자 Anthropic 키 하나, 키는 그 서버에만) | 저장소 hangseokemail-spec/gyeol(공개, GitHub Pages·파이어베이스 gyeol-403a4) · AI 중계 /opt/gyeol-ai(127.0.0.1:8820, 앱이 직접 설치 — 서버는 앱 몫) / 예약 없음 | `core/signal/gyeol/inbox/`(서버 out/gyeol/로도 감) | 12/4 · 변경 12/5 |
| 석스 영상 편집기 (videdit) | B(프로젝트 「설치형 프로그램 제작」, 처음엔 채팅) | 석스님 윈도우 PC에서 도는 영상 편집기 v1.0 — 끌어다 놓으면 PC 안 받아쓰기(faster-whisper)로 무음·군말·말더듬을 타임라인에 보여 주고 바탕화면 '완성본'에, 30~60초 쇼츠 후보 3개를 9:16 자막으로 '쇼츠'에. 원본 불변(복사본만). 프로그램 방식 기준(12/6 선생님): 무거운 파일·PC 안 AI·PC 폴더·학생 자료는 PC 설치형, 나머지·애매하면 PWA | 저장소 아직 없음(비공개 videdit 요청 — 앱 파일은 PC 문서\SeoksVideoEdit, HANDOVER.md) / 서버·예약·키 없음 | `core/signal/videdit/inbox/` | 12/6 · 변경 12/6 |
| 도식·래칫 스킬 (diagram) | B(일반 대화) | 스킬 **seoks-diagram**(diagram-design 2.6 MIT 한국어판 — 수업·투자·앱·학교 업무 도식 54유형, 한 장짜리 HTML+SVG·PNG, 검사 스크립트 필수, 보유 종목 도식은 비공개만)·**seoks-ratchet**(잠긴 채점기·잡음 σ 기준 자기 개선 루프) — 둘 다 계정 B에 저장은 석스님 몫. 12/7 팩터 편입 문턱 결정(D-hq-2026-12-07-1)을 낸 대화 | 저장소·예약 없음(스킬 파일만) | `core/signal/diagram/inbox/` | 12/7 |
| 실적 레이더 (earnings — 기업분석 top100 확장) | B(프로젝트 「실적 트래킹」) | 미국 시총 상위 100 실적을 **점·선·면**으로 읽는 앱(설계 확정본 드라이브 「07_실적레이더_설계문서_최종_20261206」이 기준, 12/8 06:33 석스님 "점선면 … 이 앱의 핵심"): 점 = 기업 카드(발표 즉시) · 선 = 밸류 체인(신뢰도 공시35·상호20·반복20·강도15·최근10, 새 선은 월간 협의체 고유 권한) · 면 = 산업 지도(온도계 매일·주간 판단·월간 협의체 4위원) · 관계도 탭. **모으는 것(12/8 06:31 석스님)**: ① 분기 실적 숫자(SEC XBRL 10-Q·10-K, 해외 6-K·20-F) ② 어닝콜 녹취록 ③ 공식 자료(8-K 보도자료·슬라이드·주주서한·IR 가이던스·10-K 위험·고객 집중) 셋뿐 — 감성·뉴스·주가 반응 해석·애널리스트 시각·거시는 석스 브리프·석코노미 자료(소화 카드·리포트 카드·Wind·공동 풀)를 읽기만. 보관: 카드·체인·지도 결과는 설계대로 서버 SQLite `/srv/seoks/radar/radar.db`(영구, 주 1회 드라이브 백업) — 겹침만 막음: SEC 숫자는 feed-sec 확장 공동 풀(`sec:<티커>.<지표>`)에서 읽어 넣고(O-hq-실적풀), 녹취록은 seoks-ledger `digest/calls/`에서 읽음 | 저장소 없음 — 드라이브 `AI/실적 트래킹/`(00 규칙~06 수집코드) / 녹취록 수집은 서버 `earnings-collect` 한 곳(크롬은 빈 칸 메우기만) — 주문 O-hq-실적레이더 | 드라이브 `AI/Seoks App/회신함/earnings/` | 12/5 (12/8 레이더로 고침) |
| 자료조사 (research) | B(프로젝트 「자료조사」) | **12/8부터 매일 고르기 멈춤(서버 report-pick이 한경까지 직접) — 서버가 못 닿는 원천만 목록으로 알림.** 옛: 증권사 장문 리포트(20쪽↑ 산업·인뎁스·전략) 매일 고르기 — 서버가 못 닿는 원천(한경 컨센서스·리타민 TOP30 목록·증권사 사이트)에서 하루 최대 10건을 경제 리포트함에, `반영 기록` 시트에 한 줄(12/07 21:21 선생님 결정). 기준 `core/reports/SOURCES.md` 2-7 | 저장소 없음 / 예약 위치는 서버 시험(hk-big-once) 결과로 정함 — 주문 O-hq-한경큰리포트 2 | 드라이브 `AI/Seoks App/회신함/research/` | 12/7 |
| 바이오인포 매뉴얼 (bioinfo) | A로 보임(프로젝트 「매뉴얼 만들기」 — 편지가 확인 못 함) | 과학고 생명과학 수업용 바이오인포매틱스 실습 매뉴얼 20주제 https://seoks.app/bioinfo-manual/ (가판대 생명 카드) — 104단계마다 영상 17편·시뮬레이터 22종, 물어보기 단추(열쇠는 브라우저에만 암호화) | hangseokemail-spec/bioinfo-manual(공개) · 예약 없음 · Actions 「매뉴얼 검사」 | `core/signal/bioinfo/inbox/` | 12/4 편지·12/7 등록 |
| 개인 변호사 (lawyer) | A | 개인 법률 상담 — 내용 비공개, 스킬 seoks-lawyer·드라이브 석스 변호사 자료실 | (확인 전) | 비공개 — seoks-ledger `mail/lawyer/out/` | 12/1 열림·등록 대기 |
- **GPT·제미나이 일감 통로(12/7 선생님 "연산력이 남아… 동시에 시켜서 빠르게")**: 세션이 `core/agents/tasks/req/<id>.json`을 푸시하면 서버 `agent-tasks`(줄 codex)가 Gemini(Antigravity CLI agy 먼저 — 구독 몫·키링 세션, 안 되면 API+구글 검색, 12/8 석스님 · 구독 남은 양 core/ops/agy_usage.json 3시간마다)·GPT(Codex 읽기 전용+웹 검색)를 동시에 돌려 `out/<id>.<gpt|gemini>.json|md`를 한 건씩 바로 올린다. 선점 키 `agent-task-<id>`, 쓰는 법 `core/agents/tasks/README.md`.
- 새 줄은 등록 편지를 받은 전략실·실행기·수신기가 넣는다. '받는 길'은 그 프로젝트가 읽을 수 있는 곳: 깃허브가 붙으면 `core/signal/<이름>/inbox/`, 비공개면 seoks-ledger `mail/<이름>/out/`, 깃허브가 없으면 드라이브 `AI/Seoks App/회신함/<이름>/`. 새 프로젝트는 전략실 대화에서 먼저 `준비` 줄로 들어오고 첫 대화의 등록 편지로 독립한다(hq.md 20, 12/2).

- **공동 데이터 풀(새 판 2번, 12/2)**: 시세 `core/data/prices.py` + 지표·사건·일정 `core/data/ledger.py`(문서 `core/data/LEDGER.md`), 공통 종목 키 `core/data/symbols.json`. 앱은 원천을 직접 부르지 않고 읽는 함수만 쓴다. 채우는 수집기 `feed-sec`·`feed-macro`·`feed-industry`·`feed-reports`·`feed-blogs`(서버, 상태 `core/data/feeds/status.json`). **정보원 소화(O-hq-정보원소화, 12/2)**: 글 한 건 = 한 번 읽어 소화 카드(`core/data/digest.py`) → 묶음 am 05:50·pm 18:20·week 토 06:00 → 앱은 묶음만 읽고 쓴 카드 id를 남김(4주 안 쓰인 소스는 끔). 클라우드 세션은 서버 작업 `digest-sync`가 비공개 seoks-ledger `digest/`(읽기 줄 `queue/latest.json`·카드 우편함 `inbox/`·묶음 사본 `out/`)로 잇는다 — 쓰는 법 seoks-ledger `digest/README.md`.
- **이웃 블로그 RSS(12/2 O-hq-블로그RSS)**: 선생님 이웃 네이버 블로그 6곳을 서버 `feed-blogs`(`core/data/feed_blogs.py`)가 공개 RSS로 하루 4번(05:40·12:10·18:10·22:10) → 사건 `blog`(비공개, 검색 API 0회, 원문 전체는 받지 않음). 무게 1.2 = 긴 리포트 > 이웃 블로그 ≥ 기사 > 일반 SNS(`core/reports/WEIGHTS.md`). 쓰임: Bridge 아침 총평·Paper 참고, 공개 화면엔 제목·출처·링크만. 목록은 선생님 편 3-2.
- **네이버 검색 API(뉴스·블로그, 12/2 18:54 선생님 "절대 이 한도 근처로 가지마")**: 읽는 함수·계수기 `core/data/naver.py` 하나로만(앱이 직접 부르지 않음). 본부 상한 하루 1,000(공식 25,000의 4%, 500에서 경고)·월 15,000에서 멈추고 그날은 기존 수집 길(네이버 금융 긁기 등)로, 실패 재호출 1번까지. 앱별 하루 예산 `APP_BUDGET`(합 ≤1,000 — 붙이기 전에 정함), 셈은 서버 장부 `<데이터 풀>/usage/naver.json`, 허브엔 `core/data/feeds/status.json` `naver` 줄에 개수만. 비밀값 `NAVER_CLIENT_ID`·`NAVER_CLIENT_SECRET`, 키 점검(key-health)은 저녁 회차에 뉴스 검색 1회(O-hq-네이버검색). 키는 NAVER API HUB(네이버 클라우드) 발급분 — 주소 `naverapihub.apigw.ntruss.com/search/v1/news`(·`/blog`), 헤더 `X-NCP-APIGW-API-KEY-ID`·`X-NCP-APIGW-API-KEY`, 정상 길이 ID 10자·Secret 40자, 429 = 하루 한도 초과(12/2 19:02 정정).
- **Bridge 탭(12/2)**: Brief · Wind(풍향계·현황판 통째 + 핵심 숫자·산업 풍향계) · Model Portfolio · Active ETF. Lens는 뺌(필요한 종목 정보는 TOP100 종목 카드로). Active ETF 수집 18:30·20:10(보충), 화면 18:50·20:45. **새로 상장한 액티브 ETF(12/8 O-etf-신규편입)**: etf-us-changes가 네이버 액티브 주식형 전체를 원장 `snap/etf/universe/seen.json`과 대조해 처음 본 코드를 신규로(첫 실행 목록은 씨앗), 규칙에 맞으면 그날 판에 들어감 · etf-board `--uni`가 30일 안 신규에 `new`·`newcomers`(상위·공통 겹침·독자 픽·가장 닮은 ETF), 브리프 Active ETF '새로 들어온 ETF' 칸 · 자동으로 홈페이지 원천을 못 찾는 집(TIGER·KIWOOM·SOL·KoAct·ACE 밖)의 신규는 `core/signal/hq/inbox/<시각>-etf-새ETF원천-<코드>.md` 한 장 → 실행기가 etf-tracker `registry.py`에 대응표 한 줄.
- **풍향계 통합(12/2 선생님)**: 증시 풍향계는 가판대에서 내리고 Bridge Wind 탭에 녹여 넣음 — `desk/wind.js`가 풍향계 원본 코드(/seoks/assets/app.js·style.css)를 브라우저에서 읽어 Bridge 색으로 바꿔 그린다(내용·계산은 seoks 저장소 한 곳에서만 고침). 맨 위 '오늘 시장의 바람' 한 장(구간 막대 + 과거 그 구간 뒤 S&P 성적). 풍향계 수집·발행은 그대로.
