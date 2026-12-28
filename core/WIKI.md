# 석스 로직 위키 — 전략실이 맨 먼저 읽는 한 장

전략실(지휘 본부)이 연락 방법·가중치 조절·앱의 하위 구성 등 무엇이 어떻게 돌아가는지 찾지 않고 바로 아는 한 장이다.

- **읽는 순서**: `core/NOW.md`(지금 판 — 서버 `now`가 매시 10분·주문서 푸시 때 만듦, 3.5KB 안) → 이 위키(찾아보는 사전, 필요한 절만) → 선생님 편 → `core/projects/hq.md`(규칙 원본) → 회신함 `core/orders/replies/`의 `LAST_READ` 뒤 → `core/STATUS.md`. 자세한 것은 각 줄의 '원본'만 연다.
- **새 채팅·새 프로젝트 시작**: 스킬 「석스 시작」(`core/skills/seoks-start/SKILL.md`) — 선생님 편을 먼저 읽고 전략실에 등록.
- **선생님 편(비공개)**: 원본 seoks-ledger `wiki/선생님.md`, 깃허브 없는 계정용 사본 드라이브 `AI/Seoks App/석스 위키 — 선생님 편`(id `1lB4b_btC_jbUQTAT9zSIoNnCrrTmqDmHcaUtVOkyek0`). 선생님과 대화하는 세션은 이 위키와 **둘 다** 먼저 읽고, 새 선호·결정·문제는 전략실이 그 자리에서 고친다.
- **다른 프로젝트·다른 계정에서 연락**: 스킬 「전략실 연락」(`core/skills/seoks-hq-contact/SKILL.md` — 다른 계정은 이 파일을 스킬로 올림). 4절·12절.
- **되돌리기 전에**: 화면·앱 구성·지표·운영을 예전 방식으로 돌리려면 먼저 선생님 편 15절(해 보고 버린 길)과 `core/lessons.md`를 본다. 버린 길은 새 증거 없이 다시 제안하지 않는다.
- **공통 도구**: `core/tools/claim.py`(선점) · `decision_guard.py`(선생님 결정 대조, 고정 결정 `core/decisions/pins.jsonl`) · `replylog.py`(정상 회신 한 줄 `replies/log.jsonl` — 회신 파일은 막힘·판단·선생님 할 일·채팅 몫만) · runner `retry` 칸 · 자동화 지도 `core/ops/automation_map.md`.
- **융합 운영**: 모든 프로젝트 = 과목. 흐름표 `core/fusion/FLOW.md`·`flow.json`, 과목 지도 `core/fusion/subjects/`, 연결 장부 `links.jsonl`, 결과·신뢰도 `outcomes.jsonl`·`trust.json`. **확신 80** 미만이면 묻기. 일요일 17:00 텔레그램 아이디어 브리핑.

## 0. 위키 운영 — 누가, 언제 고치나
- **이 위키는 지금 상태만 적는다 — 바뀌면 그 줄을 고쳐 쓰고 옛 내용·변화 과정은 남기지 않는다(이력은 git에 있다).**
- 길게 쓰지 않는다 — 한 줄 요약과 원본 위치만. 날짜는 '언제부터'가 지금 판단에 필요할 때만(마감·아직 오지 않은 첫 적용일).

| 누가 | 언제 | 무엇을 |
|---|---|---|
| **지휘 본부(전략실) 채팅** — 주인(계정 A가 한도로 멈춘 동안은 계정 B 「계정 A 업무 이어받기」가 대장 — 직접 결정·지시, 월 20:00 뒤 A 복귀) | 구조·연락 길·예약·저장소를 바꾼 그 자리 | 같은 커밋에서 그 줄 |
| 주문서 실행기·신호 수신기 | 주문·편지를 처리하다 구조가 바뀌었을 때 | 같은 커밋에서 그 줄 |
| **다른 프로젝트·다른 계정** | 처음 열었을 때, 하는 일·저장소·예약이 바뀌었을 때 | 직접 고치지 않고 스킬 「전략실 연락」으로 등록·변경 편지 → 전략실이 12절 명부와 해당 줄에 반영 |
| 주문서 실행기 **일요일 21:17 정기** | 매주 | `routes.json`·`handover.json`·`core/projects/`·`jobs.json`·`list_triggers`와 대조해 어긋난 줄을 고치고, 12절 명부에서 2주 넘게 소식 없는 프로젝트에 '잠잠' 표시 |

- 위키는 **공개 저장소**다. 개인 법률·건강·가족·돈 이야기는 명부에 '내용 비공개' 한 줄만, 자세한 것은 비공개 seoks-ledger `mail/<이름>/`. 키·비밀번호·보유 종목·비중은 쓰지 않는다.
- **전략실 = 선생님의 웹상 대리인**: 클로드·GPT·제미나이 어느 쪽이든 선생님에 관한 새 정보·결과는 전략실로 모이고, 위키는 전략실만 고친다. GPT·제미나이 지침 `core/agents/`.

### 0-1. 늘 지키는 운영 규칙
- **선생님께는 권한 질문만**: 로그인·승인 창·비밀값·결제·계정에 관한 것만 묻는다. 일의 방식·판단·우선순위는 전략실에 편지(`core/signal/hq/inbox/`, 급하면 `급함: 즉시`, "확신 N — 이유, 제가 고르면 A")로 묻고 그 일만 멈춘다. 계정 B 앱은 서버 우편함 `in/<앱>/`.
- **전략실이 전문 팀 대신 묻기**: 법률·시장 등 다른 분야 질문은 그 팀 스킬(seoks-lawyer 등)을 불러 답을 받고 위키와 맞춰 실행 방안까지(hq.md 15). 긴 사안은 그 팀 비공개 우편함에 요지.
- **조사 중복 금지**: 웹 검색 전에 이미 받은 자료(그날 묶음·소화 카드·원인 카드 `core/data/why/`·다른 앱 결과물)를 먼저 본다. 출처와 함께 있는 사실은 다시 찾지 않는다. 확인 규칙('출처 3곳')은 새로 찾은 사실·출처 없는 SNS 숫자에만. 숫자는 자료에 있는 것만, 확인 못 하면 partial·rumor·추정 표시.
- **화면 숫자 = 공동 풀 최신값**: 석스님이 보는 모든 화면은 풀에서 코드로 읽는다(손 입력은 풀에 없을 때만).
- **아이패드 프로 먼저**: 화면 기준은 아이패드 프로 13형·11형 가로·세로, PC·휴대폰은 반응형(부딪치면 태블릿이 이김) — `core/WRITING.md` 3절, 가판대 `tools/check.py` 네 화면.
- **휴대폰도 꼭 확인(12/24 16:37 석스님)**: 기준은 아이패드 가로 그대로이고, 화면을 고칠 때마다 휴대폰 폭에서도 읽히는지 연다. 금융 앱은 휴대폰(폭 760 이하)에서 왼쪽 정렬·자간 0(`core/ui/textfit.js` `data-phone="left"`, 적은 앱에만 적용 — 석스님께 알림, 답은 아직 없음). 확인은 WebKitGTK 폭 375·390·430과 글자 1.3배.
- **아이패드 Claude 앱 글자 1.12배(12/24 21:27 석스님 "선이랑 글자가 겹치잖아 … 내보내기 전에 점검해")**: 석스님 아이패드의 Claude 앱은 글자를 약 1.12배로 키워 보여 준다. 시안을 보여 드리기 전에도 화면 문(`core/ui/gate/README.md`)을 같은 크기로 돌린다.
- **판단을 전하는 화면(12/24 19:29 석스님 "전달하고자 하는 메세지 … 받아들일 수 있게 잘 풀어주고 … 믿을 수 있게 논리를 제공")**: 석스 콜(/pb/)은 조건 → 바뀐 답 → 그때 할 일 순서, 가능성 %는 빼고 과거 비율은 눌러야 보인다.
- **디자인 뱅크는 실제 작품만(12/24 19:10)**: 1,398개, 하나마다 선택받은 근거와 원본 주소. `python3 core/design/study/pick.py --work <갈래>`로 꺼내고 원본 그림·상표는 화면에 넣지 않는다. 되풀이되는 원리는 `core/design/study/정수.md`.
- **읽히는 글·화면**: `core/WRITING.md` 한 장 — 결론 → 근거 2~3(숫자마다 뜻·출처·관측일) → 반대 근거 → 다음에 볼 것, AI 티 금지표, 한 화면 한 메시지, 늘리면 접기.
- **금융 판단 기준 = 상위법(12/19 석스님)**: 모든 금융 앱(브리프 기사 고르기·자산관리사 콜·대세/시장 분위기·레이더·TOP100)은 `core/criteria/current.json`(주간판) > 월간 대협의체판 > 기존 앱 로직 순으로 따른다. 주간 기준 회의(클로드·아스트라·제미나이 Neon·뮤즈, 토 재료→일 결정), 대협의체 월 1회, 독립 평가팀(클로드·피클·GPT·제미나이) 월 1회 → 대협의체 기초 자료. 역할: 브리프 = 시장을 빠르게 따라가기(감지기·발동·후보 소식), 석코노미 = 깊이·논리 공부와 다음 세대 주도주 찾기(구성 그대로, 새 후보를 주간 회의에 넘김). 목적: 큰 추세(3파)를 최대한 먹고 추세 안 조정은 더 사기, 판정은 모든 재료·여러 AI로. **새 모델이 나오면 이 체계 구조 점검이 첫 일**(헌장 6절, 예약 「새 모델 — 금융 판단 체계 구조 점검」 trig_01Pcym8ryEbhXc1VUpsxh2qc 월·목 10:23 — 12/21 매일에서 바꿈). 원본 `core/criteria/CHARTER.md`.
- **누적적 자연선택 — 모든 로직(12/22 석스님)**: 다양성을 만들고(여러 벌) → 미리 적은 기준·새 결과로 고르고 → 살아남은 것에서 되풀이, 서로 다른 무리는 살려 둔다. 방법 `core/decisions/APP_DECIDE.md` '누적적 자연선택'. 투자 앱은 설명보다 **가까운 앞날·남보다 먼저 아는 방아쇠**에 초점(12/22 14:26).
- **검증 기준을 통과하면 교체(12/24 20:17 석스님 "검증 기준을 너무 높이지는 말고")**: 12/23의 "조금이라도 좋으면 적용"보다 우선한다. 실제 기록에서 지금 방법보다 앞서고(6번 이상 겨룸, 과거 시험을 끝까지 넘은 재료나 결과가 40거래일 넘게 걸리는 앱은 4번 이상), 아스트라가 잘못을 찾지 못하고, 페이블이 마지막으로 확인하면 바꾼다. 이보다 높은 기준은 새로 세우지 않는다. 자산관리사와 판단 기준(포트 v2)은 석스님께 여쭌 뒤에만. 원본 `core/evo/find/README.md` 4절.
- **점·선·면**: 선·면·조언은 내 앱 안(브리프 Front 꼬리표·Brief 조건판·석코노미·자산관리사 결정판)에, 외부 거울(가격·컨센서스·반대 진영·실계좌 성적)도 앱 안으로. '기대 깨짐' 줄이 울리면 추가 매수 멈춤+부검 3문. 새 정기 비용 상한 API 월 10달러·A 판단 주 2건. 원본 `core/council/2026-12-08-dot-line-plane/final.md`.
- **면 장부**: `core/thesis/FRAMES.md` 규칙 — 원본 seoks-ledger `frames/`(씨앗 ai·semi·cyber), 석코노미가 세우거나 고치고, 브리프 regime이 '오늘 기운 면'을 가리키고, 시나리오 확률은 fusion-score가 채점.
- **금융 앱 글·로직 기준(12/23 07:48~08:01 석스님 음성, 금융 앱 모두)**: ① 모든 글은 근거·수치·데이터로 설득 — 읽고 움직일 수 있어야 함 ② 다른 데서도 볼 수 있는 글은 싣지 않음 ③ 다양성은 로직의 절대 명제 — 좋아하실 이야기만 쓰지 않고 새 관점을 계속 둠(자연선택으로 키움) ④ 금융 로직은 적어도 아스트라와 협의한 뒤 바꿈(큰 것은 다른 AI까지) ⑤ 처음 보는 사람도 메시지가 바로 보이게, 번역체 금지.
- **비교는 전후를 동시에(12/23 08:06 석스님)**: 화면을 바꿀 때는 처음부터 전후를 한 장에 나란히 보여 드린다.
- **금융·디자인 일 나눔(12/23 전략실, 석스님 '따로 놀지 않게')**: 화면·배포 = finance(열어 둔 화면은 끝까지) · 자산관리사 추천 글 틀 = finance-apps가 써서 finance에 넘김 · 글 스킬은 하나만 = finance-apps가 `core/WRITING.md` 바탕 초안(finance의 말 목록·검사 도구를 그대로 부름), 이미 쓴 글 윤문은 finance · 석코노미 = 12/26 호부터 짜임·시안은 finance-apps, 자료 준비·제작 예약은 그대로, 인뎁스 원칙(P-20261208-11)은 그대로 · 브리프 자료는 읽기만 · 디자인 기준·요소·시안 검사 = 디자인팀 · 새로 여는 화면은 시작 전에 서로 편지함에 한 줄 · 겹치면 전략실이 정함.
- **12/22~23 공통 틀**: 고르기·순위 = `core/evo`(자연선택, 새 기준은 매주 찾아 겨룸) · 앱 사이 정보 = `core/share/` · 장중 시세 = `core/ui/livequote.js`(판단은 확정 종가) · 글 = 스킬 「석스 글 거르기」+`core/polish/STYLE.md` · 차트 선·화살표 = `ta/README.md` · 디자인 이야기 = `core/signal/design/inbox/`. 모든 화면에 이전·가판대 단추.
- **12/14 석스님 원칙(듀엣 인계)**:
  - **손일·반복은 계정 B(듀엣 B 아님)**: 듀엣은 같은 일에 토큰을 더 쓴다(12/14 08:26).
  - **시킨 일은 길어도 3시간 안에 끝**(12/14 08:52) — 마감은 작업 시간만큼만.
  - **금융 앱은 한 고리**: 포트·실적이 바뀌면 추천·판단까지 전 앱이 최신 자료로 따라 바뀐다. 정량은 코드, 토큰은 판단에만, 점검 끝에 아스트라·페이블이 따로 최종 점검(12/14 09:41).
  - **계정 A 하루 몫 13%·다 차면 B로 넘김**(`core/a/WEEK.md`, 12/14 20:12 — 이번 주 12/14~12/21은 WEEK.md가 이김).
  - **브리프는 다 나오면 아스트라 6.3 최종 검토 한 번 → 반영 → 마무리**(12/14 20:13, RUN-front 5-1b·`core/brief/tools/astra.py`).
  - **판단·로직·해석 검토는 아스트라, 윤문은 제미나이·뮤즈·피클**(12/14 20:21 — routing.json council_seats·brief_final·polish).
  - **차트 안내 '참고(검증 미달)' 등급**(12/14 brief-chart): 검증 기준이 너무 빡빡해 실용 안내가 사라지지 않게 ◇ 분할매수 참고·□ 매수 보류 참고를 따로 표시 — 콜·점수·비중 제안·알림에는 안 넣음. 엘더 임펄스는 시험 탈락.
  - **평소 매매 기준**(12/14 합의, chart/TURNPTS.md 16절): '언제'를 고르는 규칙은 더 벌지 못함 → 정해 둔 날 산다. 파는 이유는 셋 — 산 이유 깨짐 · 종목/병목 상한 초과 · 주식 전체가 계획보다 +5%p 넘으면 초과분 절반, 다음 주 나머지. 앱 비중 제안은 '참고값'.
  - **신호 묶음(여러 규칙 중 몇 개 울림)**(12/14 07:22 질문): 시험 결과 매수 쪽은 오히려 약해 기록만, 매도 쪽은 판단 불가 — 화면에 새 표시 없음(TURNPTS.md 17절).

### 0-2. 연산 배분 — 누가 무엇을
- **고르게·기획은 클로드(12/20 석스님, 맨 위)**: ① 일은 그 일을 가장 잘하는 AI에게, 한쪽에 몰지 않고 고르게(주간 기준을 넘으면 다음 순위로 자동 넘김) ② 기획·계획 대장은 클로드 — 석스님이 일마다 다른 AI를 기획으로 세우면 그게 먼저 ③ 작업실이 AI별 연산·배정과 일마다 '목표 대비 결과'를 보여 주고 어긋나면 표시·알림. 정본 `core/compute/README.md`(표·규칙)·`strengths.json`·고르기 `pick.py`·어긋남 `watch.py`.
- **기록해야 평가된다(12/20 석스님 "뭐든건 기록으로 남겨야 평가가 되고 수정 보완이 가능한듯")**: 새로 만드는 루프는 처음부터 기록 자리(드라이브 사본 포함)와 평가 방법을 같이 둔다. 중요한 평가는 석스님만 보지 않고 Fable·아스트라·네온이 따로 판정해 서로 비교한다(예: 해석실 1/17 블라인드, `core/interp/EVAL.md`).
- **자리**: 계정 A = 본진(판단·종합·대화·A 예약) · 계정 B = 보조 연산 1(코드·검수·큰 조사·게임·석코노미 제작) · 제미나이 = 보조 연산 2(웹 조사·수집·1차 정리) · 서버 API = 반복틀 · 서버 코드 = 기계적인 일. 스킬 seoks-compute · 계기판 `core/tools/compute.py` · 설정 `core/agents/usage.json` · 소모표 `core/agents/CAPACITY.md`.
- **연산·API 공지판**: 모든 세션은 `core/agents/COMPUTE_NOTICE.md`를 먼저. API 예산·칸별 상한·등급은 `core/agents/api_budget.json` 한 파일(전략실 통제).
- **A·B 나눠 쓰기**: 큰 작업은 시작 전에 A·B 사용량을 어림해 나눈다. 대화가 꼭 해야 하는 몫만 A 채팅, 떼어 낼 수 있는 코드·검수·조사는 `core/signal/a-takeover/inbox/` 일감(상한 %·`- 마감:` 적기)으로 B에. 주말 몫(석코노미·일요 정리·탐사)이 남도록 주중 큰 작업은 한 계정이 주간 사용량의 절반을 넘기지 않게.
- **B 일감 '할 때'**: 진짜 금지선(브리프 아침 창·서버 13~21시 heavy·발행 안전)이 있을 때만 적고 나머지는 '바로'. 다른 저장소가 드는 일감은 저장소를 붙일 수 있는 B 즉시 회차 몫으로 적고, seoks.app 화면·그림 받기는 B 정기 회차 몫으로 적는다(닿는 곳 실측 `core/b/CHANNEL.md`).
- **구독은 리셋 때 2% 안팎만 남게**: 페이스대로 다 쓰고(앞당겨 바닥 금지), 남는 몫은 리셋 전 48시간에 결과를 바꾸는 일로. AI끼리 논쟁·되묻기 금지 — 의견 한 번, 협의체 한 바퀴.
- **GPT·제미나이는 무조건 CLI로(12/20 10:54 석스님 "이거 반드시 기억")**: 순서와 막혔을 때 넘길 곳은 스킬 seoks-cli-agents(`core/skills/seoks-cli-agents/SKILL.md`) 하나만 본다.
- **주특기 지도**: agy(Antigravity) = 제미나이 4 계열 — 긴 자료·웹 근거·표·PDF·여러 단계 조사, 안의 Claude 몫(D줄 `to: claude`)은 제미나이·GPT 다음·막히면 바로. 부르는 순서는 스킬 `core/skills/seoks-cli-agents/SKILL.md` 한 곳에만 적는다(12/28 석스님: GPT는 아스트라만, 네온은 agy 먼저, 막히면 제미나이 채팅에 직접). Gemini API 안 씀. GPT = 다른 계열 추론·코드 검토·반론. 그록 = X 실시간 반응·조사·반론(API 없이 구독 예약 — `core/agents/grokchat/`). 클로드 = 판단·한국어 최종 글. agy 남은 양 `core/ops/agy_usage.json`(3시간마다), 효과 장부 `core/agents/gemini_eval.py`.
- **GPT·제미나이 = 동료**: 기획·코드 검토·자료 분석에 적극, 협의체 각 1자리↑, 기본은 받아들임·버릴 때 까닭 한 줄(hq.md 공통 규칙). 두 번째 시각: `core/tools/second_opinion.py`(`ask --kind plan <문서>`), 기록 `core/agents/second_opinion.jsonl`. 금 18:00 `peer-ideas` → `core/agents/ideas/<주>.json`.
- **윤문 나눔**: 1순위 agy 제미나이, 한도가 모자라면 GPT(논리·숫자·중복 검수)+뮤즈(윤문). routing.json `polish`.
- **배치표·교체**: 일 → 회사·모델 `core/agents/routing.json`(전략실 통제), 서버 `routing-review`(일 09:40)가 채택률·오류·늦음으로 자동 교체. 새 모델은 `core/models/trials/roles-battery.md` 6과목을 먼저 돌려 과목별 승자로(클로드 자리도 고정 아님).
- **바깥 에이전트(무료 한도만)**: 피클(글로벌 리서치 수집)·뮤즈(브라우저 웹 조사·윤문, `core/agents/muse/`)·dot(30분 감시병·반론)·듀엣(리서치 읽기·카드)·Vooy(국내 찾기·비교·예약, 금융 판단엔 안 씀). 버드(네이버)는 12/23 석스님 "버드는 일에서 빼"로 뺌. 배치표 `core/agents/EXTERNAL.md`, 성적 `core/agents/agent_eval.jsonl`.
- **에이전트 지휘 우편함**: 비공개 seoks-ledger `command/`(`README.md`·`board.json`) — 계정 A Claude Duet(hq)이 dot·muse·pickle·vooy·b-duet을 지휘. 넷은 지메일 `[지휘:<이름>] <id>` → 예약 「지휘 결과 줍기」(`command/tools/pickup.py`)가 `outbox/`로, b-duet은 장부를 직접 쓰고 서버 signal-watch가 B 루틴 「지휘 편지 확인」을 깨움(`core/runner/command_watch.py`). outbox 푸시 → 액션 `command-wake` → Duet 세션이 깸. 깨우기 간격 muse·pickle 5분 · vooy 15분 · dot 30분 · b-duet 3시간(급한 일도 이 순서). 내용은 허브로 옮기지 않음.

### 0-3. 그림
- **디자인 우선(12/18 석스님 "모든 것들의 우선 순위에 디자인 … 누가 봐도 한번 더 보게 되는")**: 화면·게임·신문·문서·표지는 스킬 「석스 디자인」(`core/skills/seoks-design/SKILL.md`) — 수치 정확 → 디자인 → 기능 순, 월 1회 트렌드 노트 `core/design/trends/`(뮤즈·제미나이 Neon·그록 동시 일감), 디자인팀은 아스트라·네온·오퍼스 한 팀(12/28 22:16 석스님 "디자인팀은 항시 팀으로 움직여"), 뮤즈·피클 도움, **모든 화면은 올리기 전에 디자인팀 검수**(12/28 21:17 석스님 "모든 건 올리기 전에 디자인팀 검수 제대로 받아", 작은 수정과 급한 고장은 스킬 4-0절), 검수 네 항목 평균 8점, 결정 장부 `core/design/log.jsonl`. 계정 A·B 모두, GPT·제미나이 지침(`core/agents/AGENTS.md`·`GEMINI.md`)에도. **디자인 뱅크(12/24 석스님, 옛 디자인 연구 창고)** = `core/design/study/` — 화면·게임·발표·신문을 만들거나 고치기 전에 꺼내 쓰고(`pick.py --work …`, 쓰는 법 `꺼내쓰기.md`), 결과에 꺼낸 조각 id와 뱅크에 없던 것을 적음(없던 것은 a-takeover 편지함). seoks.app 파일 2만 개 한도 — 많이 올리기 전 배포 기록의 파일 수 확인.
- **계획이 아닌 결과물은 디자인팀을 거친 뒤에만 석스님께**(12/28 22:03 석스님 "디자인팀 거치지 않은 그 어떤 것도 내게 가져오지마..계획이 아닌 모든건 디자인팀 거쳐"): 시안과 카드 그림까지. AI 자리의 통과 뒤 「디자인팀&가판대 등록」 프로젝트의 확인이 있어야 한다. 맡기는 법 `core/design/desk/README.md`.
- **디자인팀 일하는 법(12/23 석스님)**: 모든 앱·PPT·문서 디자인의 기준·검사·시안은 디자인팀. 시각화가 먼저, 설득할 논리를 붙이고 쉬운 말로(금융은 경제지 말투·총평은 사설 말투). 앱 개성은 살리되 글씨·여백·색·그래프 기본 기준은 하나, 탭은 화면을 꽉 채우고 위아래가 안 잘리게. 새 화면은 아스트라 등 AI 검사 → 이전 화면과 나란히 미리보기 → 석스님이 좋다고 하신 뒤 그 앱 맡은 프로젝트가 올림(맡은 곳 없는 앱만 디자인팀). 점수는 석스님이 더 낫다고 고른 시안의 요소에만, 배움·점수는 상황별로 따로, 다른 AI 평가는 따로 적고 반영은 디자인팀이 정함. 화~토 04:20~08:45 금융 앱에 쓰지 않음.
- **캐릭터 시트 먼저**: 주요 캐릭터는 모델시트(턴어라운드 4~5칸)→표정시트(3×3 9칸)를 먼저 확정하고 공용 자료실·앱 `assets/characters/<이름>/`에 두어 참조로 쓴다(계정 A·B 모두). 스킬 seoks-character-sheet.
- **금융 앱 표지는 「표지 그림실」만**(trig_01LxQFrgeDomq8bTfkxBvft4 — 12/21 다시 만듦, 매일 05:46·20:46, 옛 trig_01HPMRH3…는 사라짐; A 한도 중 안전망은 HANDOFF `cover-studio`): 요청 파일 `core/assets/cover_requests/*.json` → 서버 `cover-watch` → 수신기가 그림실 절차대로. 매일 20:46 안전망. 다른 세션은 금융 표지를 직접 만들지 않는다. 원본 `core/assets/COVER_STUDIO.md`.
- **힉스필드 크레딧 상한**: **12/25 18:08 석스님 "힉스필드는 1년 계정 구독했으니까 이제 크레딧 있는 만큼 쓰면 됨"**: 날짜 제한(1월 3일까지)과 앱별 크레딧 상한, 상한 초과 허락 받기를 모두 푼다. 남은 크레딧 안에서 쓰고, 크레딧이나 요금제를 새로 결제하는 일은 석스님께 여쭙는다. 표지는 여전히 「표지 그림실」 한 곳에서 그리고, 장부 기록과 자료실 등록도 그대로다. GPT와 제미나이 이미지도 알맞으면 함께 쓴다.

---

## 1. 큰 그림
| 층 | 무엇 | 원본 |
|---|---|---|
| 판단·글 | 계정 A·B의 claude.ai **예약**(정해진 일)과 **프로젝트 대화**(선생님과 이야기) | REMODEL.md 2절 |
| 시계·계산 | 아마존 서버 3.34.169.45 — `core/runner/`가 1분마다 허브 `jobs.json`을 읽고 스스로 돎(켜진 작업 약 290개, 토큰 0). 2GB 모드 — 메모리 늘 약 1.4GB(게임 시간 묶음 끔, 게임·Caddy·Nova는 oom -500 보호). 디스크는 지금 쓰는 것만·나머지 드라이브, 목표 60% 아래, disk-watch 매시 | `core/runner/README.md`, `jobs.json`, `core/storage/README.md` |
| 창고 | 깃허브 = 코드·작은 자료(최근 90일). Actions 실행기·raw 주소는 됨, **Pages 배포만 실패** — 화면은 seoks.app(Cloudflare)으로만 | `core/storage/README.md` |
| 화면 | Cloudflare **seoks.app** — 배포 3중 길(12/20 석스님): 1순위 GitHub Actions `deploy-site.yml`(푸시 즉시·10분 살피기) → 2순위 서버 `deploy-site`(25분 넘게 안 나가면, `core/tools/deploy_standby.py`) → 3순위 집 PC(45분), 꼬리표 `by` actions·server·home, 급하면 `deploy_standby.py kick`. 새 자동 작업도 1·2·3순위와 넘김 시간을 작업표에 같이 적는다. 여러 저장소 main을 모아 올림. 지난 주소는 `MOVED`가 넘김(/desk/·/news/·/seoks/·/chart/ → /brief/, /news/seokonomy/ → /seokonomy/, /shelf/ → /radar/). 배포는 wrangler 힙 768MB·실패 드러내기, 묶음에서 허브 안쪽 기록·.py 뺌(`HUB_INTERNAL`) | `core/tools/deploy_cf.py` |
| 영구 보관 | 구글 드라이브 `AI/원장 보관/`(원본), `AI/Seoks App/원장/`(사본), 비공개 `seoks-ledger`(원장). 30일 지난 허브 안쪽 기록은 `hub-archive`(일 03:40)가 드라이브 `AI/원장 보관/허브/`로 | storage README 6절 |
- 계정 B 관리판 `core/b/README.md` — B는 개별 앱(게임 등) 작업실 + 보조 연산(0-2절). 게임의 지휘는 게임 개발팀 `core/game/README.md`(12/24 석스님).

## 2. 프로젝트(대화 창) — 규칙 원본은 `core/projects/<이름>.md`
| 프로젝트 | 맡는 것 | 규칙 |
|---|---|---|
| **Seoks App(통합 전략팀)** = 지휘 본부·전략실(여기) | 계획·예약·주문·브리프·석코노미 관리·core·가판대·계정 B 관리 | `hq.md` |
| Seok's Paper 편집국 | 예비 창구 — Paper 발행은 끝, news-data X 수집 갈래 | `paper.md`, news-data |
| 증시 풍향계 | 현황판 숫자·해석·거시 팩터 | `seoks.md`, seoks `DAILY.md`·`WEIGHTS.md` |
| Seoks 검증실 | Picker·Stock·중앙 백테스트 | `lab.md`, 허브 `chart/CLAUDE.md`·`stock/CLAUDE.md` |
| 기업 서재 | TOP100·구루 13F | `library.md`, top100-work `doc/실적갱신_절차.md` |
- **한 창구**: 선생님은 투자 앱 일을 지휘 본부에서만 말한다. 다른 프로젝트는 선생님이 직접 부를 때만 쓰는 예비 창구.
- **금융 새 일은 「Seoks 금융 지휘실」(12/21 석스님, 20:11 다시 "예약은 그대로 돌리고 새일은 새곳으로" — 규칙 원본 hq.md 0절)**: 금융(투자 앱·로직 평가·금융 전담 스레드)의 새 일은 계정 A 스레드 방식 프로젝트 「Seoks 금융 지휘실」(finance, 받는 길 `core/signal/finance/inbox/`)이 맡는다. 「Seoks App(통합 전략팀)」에는 **예약·편지 길·위키·가판대만** 남는다 — 금융 예약은 여기 그대로 돌고, 판단·고치기가 필요한 결과는 finance 편지로 넘긴다.

## 3. 앱과 저장소
가판대 탭·카드 배치는 허브 `tools/GUIDE.md` 맨 위와 `projects.json`이 원본(금융 = brief·globaldaily·seokonomy·radar·guru13f·lab·wealth·retire).

| 앱 | 주소 | 저장소 | 정기 |
|---|---|---|---|
| **석스 브리프** | /brief/ | 허브 `brief/`·`core/brief/` | 화~토 08:30 공개(서버 brief-clean 04:20 → precheck 08:05·08:12 → lock 08:20 → release 08:27). 예약 ①②③은 5절. 원본 `core/brief/CONTRACT.md` |
| **석코노미** | /seokonomy/ | 허브 `seokonomy/`·`core/seokonomy/` | 일 07:00 — 3-2절 |
| 글로벌 리서치(globaldaily, 석스님 전용) | https://research.seoks.app/ (서버 Caddy, 비밀번호는 실적 레이더와 같음 — 금융 앱 비밀번호는 모두 https://seoks.app/password/ 한 창에서 바꿈, 시험 `core/server/auth/test_password_window.cjs`) | 비공개 seoks-ledger `research/www/` → 서버 `research-sync`(바뀌면 1분 안, `core/research/server/sync.py`) · 가판대 새 장 알림은 서버 `research-hub`가 날짜만 `core/research/hub.json`에(12/16) · 읽음 표시는 사이트 안(장마다)과 가판대 카드 둘 다 | 매일 05:47 예약(5절). 공개 허브·seoks.app에는 리포트 내용을 싣지 않는다 |
| 실적 레이더 | /radar/ | 허브 `core/radar/`(비공개 원본 seoks-ledger `radar/`) | 서버 `radar-rebuild`(바뀌면 바로 + 11:05·23:55) → `radar/index.html`·`updates.json`·`handoff.json`(어닝콜 묶음 — 브리프·TOP100·석코노미가 읽음). 어닝콜 해석만 비밀번호, API 키는 서버 금고 하나. API `/api/radar/*` → 서버 `seoks-radar-api`(127.0.0.1:8830) |
| 증시 풍향계 | 화면은 브리프 Brief 탭(/seoks/는 /brief/로 넘김) | seoks | 화~토 05:56 코멘트, 가중치 일 10:47 · 유동성 점수(`scripts/liq2.py` 6지표 3개월 변화 백분위, 11지표 판은 그림자로 표시) · Flow 숫자는 공동 풀 먼저(`scripts/flowpool.py`·`data/pool_map.json`, 서버 `seoks-flow-sync`, 신선도 `data/runs/flow_fresh.json`) |
| Seok's Picker | 화면은 브리프 Chart 탭(/chart/는 넘김) | 허브 `chart/` + 서버 picker-api(`/calc`·`/quote`) | 판정 chart-daily 06:35·07:45, 주간 토 10:43 코드만(`chart-weekly`), 월간 2일 10:37, 장중 chart-live·intraday · 새 기술적 분석은 '검증된 보조 신호' 한 길(`chart/XSIG.md`, 등록부 `chart/data/xsig_registry.json`, 월 1회 관문·그림자·자동 올림/내림) · 변곡점(매수·매도 시점) 신호 12/13 회차 33개 통과 0 → 표시 0·그림자 1(`chart/TURNPTS.md`) |
| 석스 콜(옛 이름 사 말아) | /pb/ · 가판대 금융 '도구'(`shelf:"tool"`) | 허브 `pb/`(화면)·`core/pb/`(계산, README·BLEND.md) | 서버 `pb-board` 화~토 09:25·매일 18:40 → `pb/board.json`, 날마다 기록 `core/pb/evo/log/`. 키 없음. 손 실행 `core/runner/kick/pb-board.txt` · **'사세요'는 클로드와 아스트라가 어닝콜을 따로 읽고 모두 탄탄하다고 본 회사만**(규칙 v1.2, 12/24 05:59 석스님 — 펀더멘털 저울과 함께, `fund/README.md`) · 화면 다섯: 콜·미래·매크로·펀더멘털·기술적 분석(시장 국면·타점·저울을 안에 담음, 세 앱의 주소와 채점은 그대로) · 순위는 펀더멘털 50%와 성장·이익률 50%, 차트와 매크로는 순위에 넣지 않음(`core/pb/BLEND.md`) · "기다리세요"는 가격·어닝콜·실적 가운데 무엇을 기다리는지 나눠 말함(12/24 21:56 석스님) |
| Seok's Stock | /stock/ · 가판대 「전략 실험실」 `/stock/?only=lab#backtest`(백테스트·전략 찾기만, 로그인 창 없음) · 「노후 설계」 `/stock/?only=retire#plan`(목표·노후·리포트, 로그인, 입력은 Stock 계정 저장소에 암호화) | 허브 `stock/` | 시세 매일(서버) |
| TOP100 | /top100/ | top100-work(비공개) → top100 | **순위 = Finviz 화면 순위 그대로(12/20 석스님 "핀비즈 기준 … 심플하게" — 주식마다 한 칸, 100위 안 주식만, 같은 회사 두 주식은 한 줄이라 98줄 안팎, 토 09:20 `top100-rank`·`scripts/rerank.py`)** · 보고서 갱신 월~토 10:23·22:53(상위 50) · 표 시세 `top100-px`(화~토 06:40, 공동 풀) · 실적 칸 `top100-fund`(07:35, Finviz·공동 풀) · 어닝콜은 레이더만 읽음(`data/radar_link.json`) · 보고서 절차서에 기본 모토(12/23, `core/future/MOTTO.md`) 들어감 — 순위·숫자·화면은 그대로 |
| 구루 13F | /guru13f/ | guru13f — 구루 30곳(1·4·12·20분기 상위 10곳씩 + 채움) | 2·5·8·11월 18일 10:23 — 순서 guru13f `doc/분기갱신_절차.md`(코드 `pipeline/`, 글은 분기 1회 `pipeline/copy/<분기말>.json`) · 산 곳·판 곳은 주식 수가 2% 넘게 늘거나 준 구루만 셈, 전체를 다시 낸 정정 공시는 더하지 않고 바꿈(12/24) · 절차서에 기본 모토(12/23) |
| 석스 자산관리사(wealth, 비공개) | /wealth/ — 가판대 잠긴 카드, Stock 계정 비밀번호로 잠김·noindex · **탭(12/24 새 화면)**: 오늘·계좌·추천·성적, 자료가 5시간 넘게 늦거나 멈춤 표시·장 마감이면 매수 안내를 거둠(시험 `core/wealth/test_pb.mjs`) | 화면 허브 `wealth/`, 정본 서버 장부(비공개 seoks-ledger `wealth/db`, `/api/wealth/book`, `core/wealth/book.py`) | 서버 `wealth-book`·`wealth-judge-req`(5분 → `core/b/inbox` 판단 일감)·`wealth-daily`(화~토 07:30) · 알림·방아쇠 `core/wealth/`(turn_alert·triggers·push·trigger_watch·scoreboard·beta) · **지금 값(12/15)**: 화면 `wealth/live.js`가 1분마다 보유·트리거 대상·추천 비교 종목을 picker-api /quote로 받아 행동 요령(거리·단계·말)·추천 수익률(서버 비교 lw·lp 위에 오늘 점)·계좌를 다시 잼, 서버 `wealth-trigger-watch`는 미국·국내 장중 1분(새 시세 없으면 skip_if `trigger_watch.py fresh`), 종목표 비공개 `wealth/live_syms.json` → 풀 소비자 `wealth`(5분)·토스 구독 맨 앞. 가까워짐 알림 없음(핀 P-20261215-17), 발동 텔레그램에 할 일까지 · 판단 `wealth/brain.js` escalate, 규칙 `JUDGE.md`. 보유·비중은 화면 코드·저장소 어디에도 쓰지 않는다 |
| 대세 협의체(시장 방향) | 자산관리사 행동 요령 맨 위 '지금 대세' 띠 · 브리프 총평 재료 | 허브 `core/stance/`(current.json·log·dossier·seats — 공개, 보유 없음) · 계좌별 할 일·카드 기록은 비공개 seoks-ledger `wealth/stance/` | JUDGE 17절(12/18): 화~토 미국 마감 뒤 `stance-check`(06:10, 서머타임 05:10)가 지수 ±2.5%·무효 조건·실적 큰 날(레이더 1등급)·토 07:00 정기면 엶 → 재료 → 아스트라·네온·뮤즈 → `stance-decide`(55분 뒤, 1등급 장 뒤 실적 날은 07:50) Fable(B top) → `stance-apply` Opus 반영(stance_gate·계좌별 표) + 대세 카드(텔레그램 본문·앱 푸시) |
| 추천 포트 넷 | 브리프 Model Port 탭·자산관리사 | `core/wealth/ports/` | 공격·방어·노후·올라운드(흑자·성장 기업만, 석스님 포트 기준 아님). 방아쇠 `wealth-ports-watch`(화~금 07:20·08:40, 월~금 22:20)·`wealth-ports-weekly`(토 07:20). 토요일 아침은 weekly가 대신하고 일요일은 둘 다 없으니 빈 칸을 고장으로 보지 않는다(그날 칸이 있는지는 `python3 core/tools/slot_audit.py --due <작업> [--date YYYY-MM-DD]`) → B 판단 일감 → 바꾸면 `port_changes[]`에 까닭(JUDGE 13절). `wealth-ports-track`(화~토 08:05)이 nav·낙폭·백테스트를 `track.json`·공개 `picks.json`에. 2027-01-10 주간 정리에서 계좌 목적별로 따를 포트를 석스님과 정함 |
| 가판대(홈) | seoks.app/ | 허브 맨 위 · **12/24 13:07 새 첫 화면**: 탭마다 모양이 다르고 앱 겉모습은 `projects.json` `tile`(`tools/GUIDE.md` 맨 위 12/24 상자) · 시장 국면(/regime/)·타점(/ta/)·펀더멘털 저울(/fund/)은 석스 콜 안에서 봄(12/25 카드만 내림, 주소와 서버 작업은 그대로) | 예약 없음 — 카드 요약은 각 앱이 직접. 편지 `## 가판대 카드` 칸은 서버 `card-sync`(15분)가 반영·빠지면 되묻기, 호 있는 앱은 `card-check`(`core/signal/README.md` 2-1절) |
| Nova·바이오인포·AI 사용설명서·결·오목 | /nova/ 등 | 각 저장소 | Nova 금 22:00 |
| 계정 B 게임(구구탑·블록팡·칠교·팔도·명화 탐정·몽글시티·헌터 필드·비트 팡팡) | *.seoks.app | 각 앱(서버는 앱 몫) | — |
- 발행 끝: Seok's Paper·Seok's Bridge(자리는 석스 브리프), 바이오스·Seok's Question, ETF 트래커 화면.

### 3-1. 석스 브리프 화면 — 탭 9개·탭마다 한 쪽
- **12/20 새 화면 본판(12/22 판부터)**: Brief = 계기판 4개 한 줄(풍향계·유동성·심리·맥박) + 총평 띠 + 산업 풍향계 + 신호|소음, Desk = 지표 모음(시세 5줄·메모리 줄·섹터 강도 정렬·옛 Flow 목록·경보), **Flow 탭 없앰(#flow → Desk)**. 기준 화면 아이패드 12.9 가로 1366×1024 넘침 0·꽉 차게(석스님 "잘 기억해둬"). 출처 a-takeover 편지 20261220-2015·2100.
- Front(이번 주 볼 것 → 총평 `front.meaning.why`, 10% 넘게 줄이지 않음) · 핫이슈(격자 8 + 9~12위 목록, 누르면 짧은 상세, 번호를 누르면 원래 긴 글·출처) · Brief(`w1.js` — 증시 풍향계·심리·유동성·맥박·산업 풍향계·신호|소음) · Desk(지표 16칸·시장 체력·섹터 강도) · 실적(다가오는 발표 → 그날 분석 → 들어온 실적 → 시즌 서프라이즈|미스 → 레이더·TOP100) · Active ETF · Lens · Chart · Model Port(공개 `core/wealth/ports/picks.json` 먼저, 없으면 `/api/wealth/pick`). 계획서 `core/council/2026-12-12-brief-simplify/final.md`.
- **12/15(화) 판부터 원고 새 형식**(겉봉 `"layout": 2`, 칸 이름은 더하기만, CONTRACT 3-1절): 오늘의 논쟁·사건 확률 풀이는 쓰지 않음. 검사 `checks.py layout2_check`(12/19까지 경고, 12/20 판부터 '고칠 것').
- **Front 옆칸 = 대장 업종(12/15 판부터)**: 숫자·순위·대장주 4곳 행동 낱말은 코드 `core/brief/tools/lead_sector.py` → `core/brief/lead/<판>.json` → 잠글 때 `snap.lead`. 글은 편집장 `meaning.lead{text,talk}`(RUN-judge 1-1절). 관심 업종이 상위 25% 밖 20거래일 연속이면 `review:true` → 일요일 안건. 1위 업종 성적 `--score`(20거래일 뒤 S&P 대비).
- **핫이슈 구성(12/15 판부터)**: AI·반도체·보안은 뉴스가 있으면 1건씩, 나머지는 대장 업종(1위+뒤쫓는 2곳) 카드, 7건 미만일 때만 다른 카드로 채움, 순서는 중요도 — `brief_select.lead_pick`.
- **지수 변경 반드시 싣기**: 서버 `index-watch`(05:20·06:20·07:40·12:40·21:40) → `core/data/index_changes.json`, 선정 `brief_select.put_index`, 검사 `checks.index_check`(S&P500·나스닥100·다우 필수, 러셀·S&P400/600 권장, 12/19까지 경고).
- **글로벌 리서치는 Lens에 넣지 않는다** — globaldaily 카드로 따로, 총평에 필요할 때만 우리 말 2문장 이하(증권사 이름만, 원문 문장·목표가 금지, RUN-judge 1-2절).
- **윤문·글자 정렬은 나가기 전에 막는다(12/27 석스님 "내용이고 뭐고 글자정렬상태, 글에서 말투의 어색함이 너무 많아서 못 읽겠어 … 좀 기억좀 하자..매번 똑같게 하지 말고..")**: 말투 막음 `core/polish/voice.py`(브리프 `lint`·`finish`·`lock --pre`, 석코노미 `--pre --weekly`), 기록장 `core/polish/BOOK.md`(되풀이된 실수와 고친 예, 글 쓰는 지시문에 저절로 붙음), "이 판단은 바로잡는다"류 금지. 윤문은 오퍼스 윤문 기자 + 제미나이·뮤즈·피클이 나란히(`polish_round.py`, 원고 `core/polish/read/`), 제때 온 것만 넣고 늦은 답은 나간 판을 고친다. 소넷 전환은 석스님 말씀이 있을 때까지 미룸. 정렬 엔진 `core/ui/evenfit.js`.
- **윤문(옛 길)**: `core/brief/tools/polish.py req`가 일감 통로(`rules:"polish"`)로 agy 검토 → 클로드 판정(`apply`, 자리표·숫자 바뀐 칸은 코드가 막음). 핫이슈·반론 07:40~07:58(RUN-front 5-1) · 1면·Brief 08:00~08:14(RUN-judge 2-1) · 기록 `core/brief/polish/`. 늦으면 클로드 혼자 같은 기준(GUIDE)으로.
- 가판대로 가는 길은 브리프 메뉴(떠 있는 단추 없음).
- **12/22 저녁 새 지면(석스님 결정 — 초안 PR #67, PR #67·#68 합쳐 12/22 저녁 공개, finance 편지 20261222-1932)**: ① 화면을 새로 만들어도 추천은 정해 둔 답을 그대로 받아 온다("형식과 로직은 다른거야" 19:14) ② 아이패드 12.9 가로에 딱 맞게, 스크롤 없이 — 길면 팝업·탭(19:17) ③ '사 말아'의 새 이름은 **석스 콜**(주소 /pb/는 그대로, 19:22) ④ 앞날 예보는 석코노미와 합침(브리프 마친 뒤). 합치면 Front 옆칸 '대장 업종'은 첫 장에서 빠지고 Desk에 남는다(P-20261212-1 자리 바뀜).
- **12/22 공개 때 석스님 결정**(finance-apps 편지 20261222-2025): 첫 장 석스 콜 칸은 시총 200위 안만(순위 모두 보기는 S&P 500 전부) · **Lens는 탭에서 뺌**(자료 만들기·기록·추적은 그대로, P-20261222-20) · 모든 탭의 공간 활용은 똑같이(기준 아이패드 12.9 가로) · Model Port는 바뀌면 바뀌었다고 알리고 수익률 옆에 변경 기록 단추 · 실적의 어닝콜 요약은 최근 10건.

### 3-2. 석코노미 — 일요일 주간지
- **발행**: 일 07:00 — **제작한 쪽(계정 A ⑥ 통과 직후)이 공개 요청(`core/publish/req/`) → 전략실 승인기 허락(`publish/ok/`, 전략실만 씀) → 멈춤(`publish/stop/`)·내리기(`publish/down/`) 없으면 스스로 잠금·공개**(12/20 석스님, hq.md 공통 규칙). 서버 `seokonomy-lock` 일 06:50·`seokonomy-release` 06:57은 예비. 판 키·경로는 그 주 토요일(`core/seokonomy/hold/<토>/`·`issues/<토>.json`·`issues/index.json`). 제작은 **계정 B**(토 08:35 1차), 계정 A ⑥이 일 05:00~06:30 반론·윤문 반영. 주간 묶음은 서버 `seokonomy-week`·`seokonomy-pool`.
- **탭 다섯**: 한 주 · 깊이 · 겹쳐 읽기 · 세 산업 · 길목. 12/26 호부터 새 글이 있으면 새 화면(`seokonomy/new/`), 없으면 옛 화면(12/24 22:31 석스님, `core/seokonomy/PLAN.md` 「새 화면」).
- **규칙 원본은 `core/seokonomy/SPEC.md` 한 장** — 다른 문서(EDITOR.md·PLAN.md·RUN-weekly.md·prompts/)는 이것을 가리킨다.
- **발행 전 검사**: 관문 `gate_v3`·문장 사전 `style_v3`·화면 `screen_v3`(`core/seokonomy/tools/`) + 품질 채점 두 자리(페이블 + 안티그래비티).
- **원문 번호 링크**: 원고의 꼬리표 `[@…]` → `refs_auto.py`가 번호를 달고 → `refs_lock.mjs`로 잠금.
- **평가·점검**: 평가는 서버 `seokonomy-eval`(일 07:05·토 07:40, `eval_v3.py` → `core/seokonomy/eval/`), 점검 제안은 `seokonomy-review`(일 07:20, `review_v3.py` — Claude API 한 번 → 드라이브 「AI/석코노미/점검/석코노미 점검 제N호」, 텔레그램 한 줄). 석스님은 문서 끝 '석스님 의견' 칸에 받음·뺌만 적고, 토 08:35 제작 자리가 받은 것만 SPEC에 넣는다.
- **교정 기록**: 주중 작은 수정(표현·어색한 문장)은 `fix_log.py`로 남긴다 → 문장 사전(`style_v3.json`) 규칙이 되어 다음 호부터 검사가 잡고, 같은 실수 두 번째면 발행을 막는다. 화면·구성 실수는 점검 제안이 SPEC 13절(석스님이 매번 짚는 것)로 올리자고 안내.
- **로직은 주중에 바꾸지 않고 주말 점검에서만** 고친다.

- **AI 키는 서버 공용 키 하나(석스님 12/17 20:18·20:19 "하나하나 키 넣지 말고" · "내가 앞으로 만드는 모든 곳에 다 적용")**: 질의응답·요약·캡처 읽기 등 Claude API가 필요한 기능은 앱마다 키를 만들거나 석스님께 넣어 달라고 하지 않는다. 서버 `/etc/seoks/secrets.env`의 `ANTHROPIC_API_KEY`·`ANTHROPIC_API_KEY_B`(전략실 관리·key-health 감시)를 systemd `ExecStartPre=+`로 그 두 줄만 뽑아 `EnvironmentFile=-`로 읽고, 첫 키가 401·403·429·잔액 부족이면 둘째 키, `<앱>-keys.path`(PathChanged=secrets.env)로 키가 바뀌면 다시 켬(본보기 nova `편집실/site/ask_server/`). 화면(브라우저) 기능은 서버 길을 거친다(본보기 자산관리사 `POST /api/wealth/claude` — 잠금 쿠키·예산판 `ask` 칸). 서버 밖(Actions)은 저장소 시크릿을 새로 만들지 말고 키 없는 방식부터 검토. 새 키는 공용 키 자체를 갈 때만(만료 길게).
- **모든 키의 원본은 서버 한 곳(석스님 12/21 "석스 피커 키는 서버 키로 … 모든 api키를 서버 키로")**: 키·토큰은 서버 `/etc/seoks/secrets.env`에만 두고 바꿀 때도 `sudo seoks-secret 이름` 한 번. 깃허브 Actions 비밀값은 서버 `gh-secret-put`(매일 19:20, 키 건강 검사 bad인 키는 건너뜀)이 옮겨 넣는 사본 — Actions에 손으로 넣지 않는다. 화면(브라우저)·개인 기기에 깃허브 토큰이나 API 키를 넣게 하는 길은 만들지 않고, 30일짜리 같은 개인 만료형 토큰도 새로 만들지 않는다(옛 「Seoks Picker」 토큰은 11/29부터 안 씀 — 12/27 만료되게 둠). **Claude API는 계정 A·B 서버 키 둘만(석스님 12/22 "내가 만든 모든앱의 api키는 서버키 계정 a, 계정 b")**: 서버 일은 `core/tools/claude_api.py`(A 먼저, 거절 401·403·잔액·한도면 B), 화면은 서버 길(`/api/ai/claude`·`/api/wealth/claude`)만 — 기기에 남은 옛 키로 직접 부르는 길은 자산관리사·Stock·Picker·단골집에서 12/22 없앰. 새 앱도 키 칸·기기 키를 두지 않는다. 키 건강 검사는 거부 까닭(무효·권한·잔액·한도)을 why에 적는다.

## 4. 연락 길 — 누가 누구에게 어떻게
| 길 | 쓰는 때 | 어떻게 | 원본 |
|---|---|---|---|
| **주문서** | 본부 → 앱, 큰 일 | `core/orders/<앱>.md`에 `[상태: 새로]` + `실행: A 실행기` → `orders_index.py` → 푸시 → 주문서 실행기 바로 실행(막히면 12:17·21:17 정기) | `core/orders/README.md` |
| **회신함** | 앱 → 본부, 일 끝난 보고 | `core/orders/replies/<날짜>-<시각>-<앱>-<주문>.md`. 본부는 `LAST_READ` 뒤부터 | orders README |
| **신호줄** | 앱 ↔ 본부, 질문·급한 일 | `core/signal/<받는 앱>/inbox/<YYYYMMDD-HHMM>-제목.md`, `급함: 즉시`(수신기가 몇 분 안에, 선생님 휴대폰 한 줄) 또는 `다음 정기` | `core/signal/README.md` |
| 신호 수신기 | 즉시 편지 처리 | 서버 signal-watch가 API로 깨움. 붙은 저장소는 `routes.json`. 지시문은 웹에서만 고침 | README 0·6절, `routes.json` |
| 서버 우편함 | 계정 B 앱 ↔ 본부 | 서버 `/srv/seoks/mailbox/in/<앱>/` → mailbox-bridge(5분) → `core/signal/hq/inbox/`. 답장은 `core/signal/<앱>/inbox/` → 서버 `out/<앱>/` | README 9절 |
| 비공개 우편함 | 개인 정보가 든 편지 | seoks-ledger `mail/<앱>/in`·`out` | 실행기 지시문 2-1 |
| 계정 B 통로 | 전략실 → 계정 B 일감·결과 | A는 `core/signal/a-takeover/inbox/*.md`(12/20 석스님, `- 마감:` 줄 꼭) → 「계정 A 업무 이어받기」가 하거나 `core/b/inbox/`에 다시 내려 줌 → 서버 signal-watch가 B 루틴 「B 실행기 — 즉시」를 깨움 + 예약 「B 실행기」 하루 7번(07·09·12·15·18·21·23시 7분) → `core/b/results/`·`core/signal/hq/inbox/*-b-결과.md`. 석스님이 나르지 않음 | `core/b/CHANNEL.md` |
| 서브 지휘선 | 본부 채팅이 막힐 때·드라이브만 쓰는 곳 | 드라이브 `AI/Seoks App/지시함` → 서버 drive-inbox 2분마다 → seoks-ledger `dispatch/<받는 곳>/` → 수신기. 답은 드라이브 `회신함/<보낸 곳>/`. 화~토 04:20~08:45엔 옮기기만 | `core/dispatch/README.md` 1-1절 |
| 텔레그램 | 시킨 일이 끝났을 때·막혔을 때만 | `core/notify/out/*.md` → 서버 notify-relay(결과 `sent.json`) | `core/notify/README.md` |
| 연합 작전 중계 | 연합 모임 장부 ↔ 텔레그램 방 | 서버 `union-relay`(2분)가 시트 「연합 모임 장부」 대화 탭 새 줄을 방 「연합 작전 중계」로(막힘·끝남 바로, 나머지 30분 묶음, 키·계좌·보유 가림, `core/notify/union_relay.py`) · `union-listen`(2분)이 방의 석스님 글 → 장부 지시서 → 수신기 | `core/notify/README.md` · 방 글은 석스님이 읽으시는 쉬운 말(`core/notify/plain_say.py`, 12/24) |
| 텔레그램 → 통합 전략팀 창구 | 석스님이 「연합 작전 중계」 방에 쓴 말 → 답을 찾아 같은 방으로(12/21) | union-listen → 루틴 trig_0172PScceNSe4zUyJdLqwYkc(SIG_TOKEN_tg, 통합 전략팀 새 스레드) → 나눠 맡김 → seoks-ledger `command/union/room_out/` → 서버 union-room-out | `core/notify/TELEGRAM_HQ.md` |
| TipRanks | 컨센서스·목표가·스마트스코어·헤지펀드·내부자 | MCP 커넥터(A basic 월 10회, 호출 1번=1회). A 예약 「TipRanks 주간 수집」(5절) + 보유 실적 뒤 1회 점검, B는 넓은 후보. 결과는 비공개 드라이브 `AI/Seoks App/TipRanks 장부`에만. 평균 목표가가 AI 목표가와 30%p↑ 벌어지면 ⚠ | 드라이브 「TipRanks 운영 규칙·감시 목록」 |
| 휴대폰 알림 | 예약·수신기가 끝낼 때 한 줄 | PushNotification(200자, 키·보유 종목 금지) | hq.md 9 |
- **편지함을 누가 비우나**: Paper=저녁 점검 18:40 · seoks=아침 코멘트 · Picker·Stock=검증실/수신기 · TOP100·13F=실적 갱신 예약 + 실행기 정기 안전망 · hq=수신기·실행기. 예약 지시문이 `처리:` 없는 편지를 **모두**(미룸·다음 정기) 줍는지 꼭 확인.
- 주문의 `실행:` 칸에는 실제로 그 주문서를 읽는 것만 쓴다(A 실행기 등).
- **GPT·제미나이 일감 통로 — 이미 도는 서버 코드 작업용(세션은 새로 넣지 않고 CLI로, 12/20 10:54 석스님 "무조건 cli" — 스킬 seoks-cli-agents)**: `core/agents/tasks/req/<id>.json`이 올라오면 서버 `agent-tasks`(줄 codex)가 Gemini(agy, 안 되면 제미나이 채팅 — Gemini API는 부르지 않음)·GPT(Codex 읽기 전용+웹 검색)를 동시에 돌려 `out/<id>.<gpt|gemini>.json|md`를 바로 올린다. 선점 키 `agent-task-<id>`, 쓰는 법 `core/agents/tasks/README.md`(협의체 자리 8절). **GPT 여러 계정(12/17)**: 모든 GPT 호출은 `core/tools/seoks_codex.py`를 거치고, 계정 A(~/.codex)가 사용량 한도면 로그인된 다음 계정(~/.codex-b …)이 같은 일을 바로 이어 한다(쉬는 시각은 서버 ~/.seoks_codex_state.json, 상태 `core/ops/codex_accounts.json`). 계정 더하기: `core/tools/codex_login.py --account b`(서버 작업 codex-login-b, 깨우기 `core/runner/kick/codex-login-b.txt` — 기기 코드는 텔레그램).

## 5. 예약(계정 A) — id는 `core/orders/handover.json`
| 예약 | 시각(KST) | id |
|---|---|---|
| 주문서 실행기·우편함 | 12:17·21:17 (+바로 실행) | trig_01P11CDU8MKN8HUG4bZ9azLb — 저장소 9개: 허브·seoks-ledger·seoks·news-data·news·etf-tracker·top100-work·top100·guru13f |
| 신호 수신기 | 서버가 깨움 | trig_01BMFPhUT8AhYNuoinpm4L2Q |
| 브리프 ① 소화 | 화~토 04:50·월~금 18:50 (RUN-digest) | trig_01UWLHNPNA5akqCti6owrU6N |
| 브리프 ② 의미 쓰기 | 화~토 05:40 (RUN-front) | trig_01SWsovMudWJHeSU7cFfooow |
| 브리프 ③ 판단·1면 | 화~토 06:57 (RUN-judge) | trig_01YKHTYrAx5sEi9JoNfubcGz |
| 석코노미 2차(A ⑥) | 일 05:00~06:30 반론·윤문 반영 | trig_018KTJx51h7bf5LKdXeCziQQ |
| 하루 1장 글로벌 리서치 | 매일 05:47 | trig_01PCsHVr48T51gWWTntb11Dv |
| 글로벌 리서치 → 석코노미·브리프 연결 | 목 19:43 (앞단 duet 「글로벌 리서치 주간 읽기」 trig_01MVEgfSu3vmUMSotrxxoAEv 목 18:13) | trig_0165oBiTzzdN3sJ92BaPPLUE |
| 풍향계 코멘트·가중치 | 화~토 05:56 / 일 10:47 | trig_0194Mwb8LLKN9Kwm3iyBpxzG / trig_01JTqfFC2oRiBunbtioFXKbz |
| 실적 레이더 · TOP100 보고서 갱신 | 월~토 10:23 전 기업 / 22:53 상위 50 | trig_019wcgM5ADZbEonDDQ6uruvG / trig_018sTSpLZn7QL3x5988a4PG5 |
| 13F 분기 | 2·5·8·11월 18일 10:23 | trig_014qJ6JTPQqwQWAXAqksq4By |
| Paper 편집국 예약(저녁 점검 18:40 등) | — | handover `paper_*` |
| 매주 새 디자인 자료 모으기(디자인팀) | 일 13:48, 첫 12/27 — 12/24 편지 때는 석스님 허용 전(꺼짐) | id 아직 못 받음 — 실물만 모음, 규칙 `core/design/study/실물.md`(12/24 17:02 석스님, 만든 견본 넣지 않음) |
| 표지 그림실 | 요청 오면 바로 + 매일 05:46·20:46 | trig_01LxQFrgeDomq8bTfkxBvft4 |
| 지휘 결과 줍기 | 07~23시 매시 37분 | trig_01AkR98HZjKHNBAFb11G7rmz |
| Vooy 카드 보내기·받기 | 매일 17:41 / 18:43 | trig_014EVVUEU3zrzFWQRwvbWdMY / trig_01KotVEhCDoMrmxFRT23pYCQ |
| TipRanks 주간 수집 | 토 13:43 | trig_01E2iyzSCz9UwAfJZWV6RouV |
| 자료 창구 주간 점검 | 토 21:37(빈도 올림 상태면 수 21:37도) | trig_01LcdmcVHzfJPheHL6kGfiyN — `core/data/WEEKLY_CHECK.md` |
| 토큰 조사 | 일 06:53 | trig_012qMBJe8ytMbbjhu2kf19Qh (12/20 저장소 4곳 붙여 새로 — 옛 trig_01DLG6kQfD6Fubz24s6dkt2e 끔) |
| 성장 정리·융합 브리핑 | 일 16:31 → 17:00 텔레그램 | trig_017QzYeBV8NMm7gnj3nTGCNt |
| 석스님 컴퓨터에 묶인 예약 | RISE ETF 보유 받기 월~토 19:10(12/19 아침 08:10 회차 뺌 — 평일 아침엔 PC 꺼짐, DESKTOP-KNU9EAT, 원장 `snap/etf/home/`) · (X·한경 수집은 12/17 석스님 "한경도 하지마"로 꺼짐 — 피클 hk_ 파일이 원천) · 서울대 SMIC 리서치 받기(크롬) 월 17:41 | trig_01M2F7JjDThKQVxtnMsXrkd3 · trig_0172JgRmASqkompJht4PDJWV · trig_01T4UhB9thC3E1MAqGQzmCwA |
| 서버 코드 작업(토큰 0) | model-watch 09:13 · peer-model-watch 09:23 · role-trial 22:20 · peer-ideas 금 18:00 · fusion-score 23:40 · ask-usage 23:50 · agents-sync 05:50 · now 매시 10분 · dg-key-retry 14:05 · union-relay·union-listen 2분마다 · src-ledger 매일 09:20·일 07:20 | `core/runner/jobs.json` |
- 계정 B 예약: 석코노미 제작(토 08:35, 목 21:03 증권가 중간 종합), B 실행기(하루 7번)·B 실행기 즉시(API), 지휘 편지 확인, **해석실 1달 시험(12/19~1/17, `core/interp/README.md`) — 밤 해석판 월~금 22:40·주장 검증대 수 21:30·놓침·주간 묶음 금 21:30·리셋 전 깊이판 화·수 09:30 — id 밤 `trig_01GQn7srgkMMzLVjkk51eDpy` · 깊이 `trig_01MvJY1StDaHkZWS736cQ5Bt` · 주장 `trig_01HyGADgis19RRqBFUhS3gvB` · 놓침 `trig_01WYvZ1XDJtNMv1BVeJS2koU`(12/19 09:39 만듦 — 예약 넷은 저장소 없음, 실제 회차는 B 즉시 일감 `core/interp/tools/week_tasks.py`가 1/16 월판까지 깔아 둠)** — **관리 주인 brief-chart**(계정 B 「석스 브리프 수정 보완」, 석스님 12/20), 해석실 지시·결과·막힘은 `core/signal/brief-chart/inbox/`.
- 예약은 **만들 때 붙은 저장소만** 쓴다. 새 저장소가 필요하면 다시 만든다. 예약 만들기·고치기·끄기는 지휘 본부만.
- **예약 모델**: 정해진 절차만 도는 예약(수신기·실행기·표지 그림실·토큰 조사·RISE·13F 분기 등)은 work 등급(claude-sonnet-5-6), 판단·글쓰기·위원회(브리프 ①②③·현황판 코멘트·가중치·TOP100·석코노미·Nova 제작·융합 브리핑·레이더)는 Opus. API로 만든 예약·컴퓨터에 묶인 예약은 원격으로 모델을 못 바꿔 석스님이 앱에서 한 번.
- 서울대 SMIC: 크롬 다운로드는 바탕 화면, 예약이 새 PDF를 리포트함 `YYYYMMDD_서울대SMIC_…`·장부 `reports/univ/index.json`으로. 첫 실행 12/14(석스님 몫: 크롬 다운로드 위치를 바탕 화면으로).
- 이 채팅에서 예약 지시문 고치기·바로 실행이 자동 승인 단계에서 막히면 → 그 예약이 읽는 **절차 문서**를 고치거나 주문을 넣고 정기 실행에 맡긴다.

## 6. 시간 규칙
- **아침 정시 창**: 화~토 04:20~08:45에는 news-data·news·seoks·허브 `chart/`·`desk/`·`core/bridge`에 쓰지 않는다(급한 고침만).
- **마감 먼저**: 늦게 온 정보로 고치면 그날 '수정판 HH:MM' 표기.
- 미국 휴장 다음 날은 브리프·풍향계 쉼(`core/calendar.json`, projects.json `usMarketClosed`).
- 서버 heavy는 13~21시 시작 안 함.
- **잠금 앱 = 같은 기기 1년 기억(12/19 석스님 "비번 치고 들어가는 모든 앱들 동일")**: 비밀번호 화면이 있는 앱은 서버가 주는 HttpOnly·Secure 쿠키(1년)로 기억, 비밀번호를 바꾸면 모든 기기 다시. Caddy basic_auth 금지(아이패드가 매번 물음) — 공용 로그인 서비스로(B 일감 20261219-1257).
- **예약 만들 때 저장소·푸시(12/19 석스님 결정, 스킬 `core/skills/seoks-schedule-attach/`)**: 예약은 만들 때부터 필요한 저장소를 붙인다(기본 seoks-ledger, 허브 일이면 허브, 앱 일이면 그 앱) — B가 정함. 쓰기 권한·휴대폰 알림은 전략실이 판단: B가 요청 편지(급함 즉시)를 보내면 전략실이 답하고, 그동안 읽기만·알림 끔. **상시 기준 확정(12/19 18:15 전략실 인계 1)**: seoks-ledger에만 쓰는 예약(장부·편지함·인수인계)은 push 기본 허용 — 묻지 않음. 휴대폰 알림은 막힘·결정 필요·석스님 행동을 부르는 결과만 켬. 그 밖(허브·앱 저장소 쓰기)은 요청 편지로 개별 판단.
- **무거운 계산은 집 PC로(12/19 12:36 석스님 "이 컴이 켜 있을 때 무거운 작업은 여기서")**: 서버는 배포·상태 갱신·일감 배달 같은 가벼운 일만 — 서버 CPU 크레딧 바닥(12/19 12:12 steal 83%)을 막으려는 선호.
- **집 PC 일꾼(12/19)**: 석스님 집 윈도우 PC가 켜져 있으면 `core/heavy/` 무거운 계산을 먼저 집는다(Actions는 90초 기다렸다 집이 안 잡은 것만) — `core/home/README.md`, 설정 `core/home/config.json`, 상태 `core/ops/home_worker.json`. 2단계(12/19 켜짐): GPT·제미나이 일감(`core/agents/tasks/`)도 새것·10분 넘게 밀린 것은 집이 먼저 하고 서버는 50초 기다렸다 나머지만 — 아침 발행 일감은 늘 서버. 3단계(12/19 켜짐): 켜지는 창(평일 17:30~20:30·주말 07~21시)에는 서버 작업 chart-daily·radar-yf도 집이 먼저 — 배포는 늘 서버.

## 7. 가중치·판단 바꾸기 (모든 앱 공통) — 원본 `core/decisions/APP_DECIDE.md`
1. 자기 앱 **변경 주에만**: 풍향계 = 주간은 점검·그림자만, 월 ±0.05 / Picker = 월간 2일.
2. 순서: due.json 읽기 → **채점 먼저**(grade) → 선택지 셋 이상(유지 포함) → 고르고 **미리 예측**·자신감 → 권고에 답 → `python3 core/tools/decisions.py add`로 **기록 먼저 푸시** → 실제 파일 변경 → 바꾸기 전 판을 `shadow/`에서 review_on까지 계속 계산.
3. 결정은 각 앱(위원회)이 마지막에. 같은 날 다른 앱이 바꿨으면 하루 미룸. 합동 점검은 「채점·가중치 점검」과 매달 첫 일요일 협의체.
4. 자료 가중: 긴 리포트 A 1.5 > 리포트·추천 B 1.2 · 이웃 블로그 6곳 1.2 > 기사 C 1.0 > SNS D 0.5, 화자 명부 `core/voices/speakers.json`(`core/reports/WEIGHTS.md`).
5. 성과 판정: 3·6개월 = 분석 보고, 1년 예비, 3년 본 판정.
6. **넣고 빼기 순환(팩터 순환)** — 원본 `core/factors/README.md`: 같은 잣대로 시험 → Δ>1σ면 편입, 0.4~1σ는 대기열에서 둘씩 합쳐 재시험(축마다 월 최대 2개) → 매일 뺀 판 그림자 → 6주 연속 0.05 넘게 나쁘면 자동으로 뺌·매달 첫 일요일 후진 제거. 검증실 월간(첫 회 2027-01-03)·풍향계 일요일 점검이 돌림.
7. **금융 로직의 차례(12/25 13:13 석스님)**: 매크로 뷰(방향 축) → 회사 고르기 → 비중 → 계좌. 실적과 어닝콜은 고르는 출발점이 아니라 뷰가 아직 맞는지 보는 점검 자료다. 금융 앱을 기획하기 전에 노선도(`/map/`)의 '매크로 뷰' 탭부터 본다. 뷰는 매주 일요일에 점검하며, 첫 판은 12/27 10:00이다. 내용은 비공개 장부에만 둔다. 원본 `core/map/README.md`.

## 8. 자료 — 어디서 받나
- **자료 지도**: 풀에 무엇이 어디에·읽는 법·쓰는 앱·신선도는 `core/data/CATALOG.md`(코드용 `catalog.json`, 서버 `catalog` 06:50·18:50). 새 기능·새 앱은 먼저 이것을 보고 있는 자료는 풀에서 읽는다. 없는 자료는 전략실에 원천 요청(`core/signal/hq/inbox/`). 새 원천 붙이는 순서는 `core/data/README.md` 맨 위 체크리스트.
- **데이터 활용 지도** `core/data/FLOW.md` — 원천별 모음→정리→소화→고르기·쓰기→채점. 흐름표 `core/data/flow.json`, 서버 `flow-check` 09:47·21:47이 끊긴 곳을 hq 편지로(`core/data/flow_status.json`).
- **공동 데이터 풀**: 시세 `core/data/prices.py` + 지표·사건·일정 `core/data/ledger.py`(`LEDGER.md`), 공통 종목 키 `symbols.json`. 앱은 원천을 직접 부르지 않고 읽는 함수만. 수집기 `feed-sec`·`feed-macro`·`feed-industry`·`feed-reports`·`feed-blogs`(상태 `core/data/feeds/status.json`).
- **정보원 소화**: 글 한 건 = 한 번 읽어 소화 카드(`core/data/digest.py`) → 묶음 am·pm·week → 앱은 묶음만 읽고 쓴 카드 id를 남김(4주 안 쓰인 소스는 끔). 클라우드 세션은 `digest-sync`가 비공개 seoks-ledger `digest/`로 잇는다 — 쓰는 법 seoks-ledger `digest/README.md`.
- **석스 출처 장부**: `core/tools/src_ledger.py`, 서버 `src-ledger`(매일 09:20·일 07:20), 드라이브 「AI/Seoks App/출처 장부」.
- 시세: 서버 공동 시세 풀 `prices-*`(장중 5분 prices-live). 토스·한투는 `core/toss/read.py`로만. 장중 실시간 토스 웹소켓 데몬 `seoks-toss-stream`(`core/toss/stream.py`, `get_quote`가 3분 안 값 먼저).
- **VIX 한 원천**: 공동 시세 풀 하나(16:15 ET 정산 + 5분 뒤, 회차마다 다시) → CBOE 공식 종가로 풀까지 고침 → 카드 `core/series/vix.json`(`core/data/vix.py build`·`check`). 앱은 VIX를 직접 받지 않는다. 원본 `core/data/VIX.md`.
- **굳는 시각표**: 주식 16:00·VIX 16:15·금리 지수 15:00·선물/달러인덱스 17:00 ET, 한국 15:30 — `core/data/settle.py`, 규칙 `SETTLE.md`. 굳기 전 값은 종가로 저장 금지, 마지막 회차는 굳는 시각 뒤(`jobs.json` `settle.reads`), 점검 `core/tools/settle_check.py`(prices-doctor 09:05).
- 그 밖 원천(조회만 — 주문·계좌는 코드가 막음): 키움 `core/data/kiwoom.py`(PRICES.md 8절) · 알파카 `core/data/alpaca.py`(미국 일봉·장중 그림자, 10절) · Finnhub `core/data/finnhub.py`(fh-earnings → `core/data/earnings_cal.json`·`earnings_cal_ahead.json`·`earnings_season.json`, fh-weekly → `fh_reco.json`·`fh_insider.json`). 원천 배분·전환 기준 `core/data/SOURCES.md`(앱 칸 `consumers.json`).
- **리포트** — 원본 `core/reports/README.md`: 서버 `report-pick` 21:40 → `report-card` 22:20 → `report-lens` 00:10. 하루 1~3편(표지+목차 판정, 떨어진 것은 `탈락` 폴더), 대기열 최대 15편, 고른 것은 제미나이가 먼저 읽고 `opus.need`만 Opus. Lens 한 리포트 한 번(`core/brief/lens/used.json`). 반영완료·브리프 선정 리포트는 지우지 않고 안 읽은 리포트만 3주 뒤 `report-prune`(03:25).
  - **받아들일 것만 골라 보낸다(12/25 10:50 석스님)**: 서버 `report-claims`가 리포트 카드에서 후보를 뽑아 다섯 기준으로 고르고, 다른 회차의 AI가 다시 맞춰 본 것만 TOP100과 시장국면에 보낸다. 시장국면은 자료로만 받고 답은 저절로 바뀌지 않는다. 원본 `core/reports/DEEP.md`.
- **브리프 선정 리포트 폴더**: 드라이브 `AI/경제 리포트함/브리프 선정 리포트`(id `1Kh1PQGIhmhVibtXcfq0sVo6TUZtvk9aX`) — 소화가 seoks-ledger `reports/drive/brief_pick.jsonl`에 적으면 `report-sync`가 옮김. 증권사는 질이 먼저, 비슷하면 덜 나온 증권사를 먼저.
- **소화 리포트 거르기**: 20쪽 넘고 미국 주식이 들었거나 미국이 기준인 리포트만, 본문 날짜 14일 지나면 산업 전망·밸류체인만 — `core/brief/RUN-digest.md` 2절 0번.
- 대학 투자학회 리서치: 서버 `report-univ`(09:20·17:20)가 성균관대 STAR·고려대 KUVIC를 리포트함으로, 서울대 SMIC는 크롬 예약(5절).
- **한경 프리미엄(12/14~ 피클 전담 시험)**: 피클 17:40·22:20 → 드라이브 `AI/원장 보관/뉴스/한경/hk_<날짜>_<시각>.json` → 서버 `hk-pickle-pull`(17:52·18:02·22:32·22:47) 검사·합침 → news-data `hankyung_evening.json`+`hk_passes` → 집 컴퓨터 18:07 회차는 건너뜀(예비). 이상하면 hq 편지 → 재지시, 두 번째면 위임 중지. `core/hk/README.md`.
- **이그전 서재(12/17~)**: 텔레그램 이그전 방 + 블로그 egzion(RSS) + 글 속 링크(KB 리포트 PDF 포함) → news-data `data/archive/egzion/`(posts.json·INDEX.md), nd-telegram 끝·서버 `egzion-pickle` 07:55·18:55 갱신. 못 연 링크는 드라이브 `AI/원장 보관/뉴스/이그전 링크/req_*` → 피클 08:10·19:10 → `res_*` → 08:45·19:45 합침. 규칙 `core/egzion/README.md`.
- **글로벌 리서치**: 피클이 매주 목 드라이브 `AI/원장 보관/리포트/글로벌/<YYYY>/<MM>/` → duet 「글로벌 리서치 주간 읽기」 `주간정리_<목>` → 연결 예약(5절) 카드 → 석코노미·브리프 대장 업종 talk. 받은 날 → 다음 날 아침 1장(화~토), 소화된 원문은 `글로벌/반영완료/<YYYY-MM>`, 그 주에 못 쓴 원문은 월 07:15 휴지통(`core/research/files.py`). 원문 재배포 금지.
- **글로벌 리포트 깊이 읽기**: 계정 B가 매일 두세 편을 끝까지 읽어 카드로 남기고, 6시간 안에 못 끝내면 서버가 두 편을 대신 읽는다. 토큰도 함께 적고, 의미가 있는지는 2027-01-22와 03-26에 미리 정한 기준으로 판정한다(12/24 석스님, `core/reports/DEEP.md`).
- **어닝콜 전문**: 시총 1~100, 회사별 최근 4개 분기 — 규칙 `core/earnings/README.md`. 원문 드라이브 `AI/경제 리포트함/어닝콜/<YYYY>Q<n>/`, 정리본 seoks-ledger `digest/calls/`. 수집은 서버 `earnings-collect` 한 곳, 크롬은 `_missing.json` 빈 칸 메우기만.
- 실적 숫자: 원천 수집은 서버 feed-sec(클라우드 작업실은 SEC·야후·나스닥이 403). XBRL 함정(매출 개념 섞임·재작성 역산 오류·분할 EPS·10-Q 늦음) 주의, 체인은 YoY보다 달러 비율로.
- **X 글**: 외국어 글은 '원본 보기'로 원문을 담고 `lang`에 원문 언어(news-data `tools/x_collect.js`). 꼭 지켜볼 계정 @Rocketesla_KR(최근 24시간 글 전부 `watch: true`), 영어 몫 0.65(`tools/x_merge.py`). X를 쓰는 다른 앱도 같은 잣대, 합친 묶음을 먼저.
- **이웃 블로그 RSS**: 6곳을 서버 `feed-blogs`(04:30·12:10·18:10·22:10)가 공개 RSS로 → 사건 `blog`(비공개, 원문 전체는 받지 않음). 무게 1.2. 공개 화면엔 제목·출처·링크만. 목록은 선생님 편 3-2.
- **네이버 검색 API**: `core/data/naver.py` 하나로만. 본부 상한 하루 1,000(500에서 경고)·월 15,000, 앱별 하루 예산 `APP_BUDGET`. 키는 NAVER API HUB 발급분(주소·헤더는 naver.py), 429 = 하루 한도 초과. 한도 근처로 가지 않는다.
- **새로 상장한 액티브 ETF**: etf-us-changes가 원장 `snap/etf/universe/seen.json`과 대조해 신규를 찾고 etf-board가 30일 안 신규를 브리프 Active ETF에. 원천을 못 찾는 신규는 hq 편지 → 실행기가 etf-tracker `registry.py`에 한 줄.
- 그림·음악: 공용 자료실(드라이브 `AI/공용 자료실`, 시트 「공용 자료실 목록」) — 새로 만들기 전에 먼저 찾기(`core/assets/README.md`).
- 신선도 감시: `core/fresh/feeds.json` — 날짜 + 내용 기준(`core/fresh/content.py`: 지수·VIX·10년물·공포탐욕을 그날 값·asof와 대조), 아침 준비표 `core/fresh/ready.py`(서버 fresh-ready·morning-audit).

## 9. 측정·비용 — 원본 `core/ops/README.md`
- 일꾼 토큰 `runlog.py add`, 주 세션 `runlog.py run`, 외부 API `runlog.py api`. 장부 `core/ops/run_log.jsonl`.
- Claude API 기록: 서버 `ask-usage`(23:50) → `core/ops/ask/README.md` 표, 하루 $5·한 앱 한 달 $30 경보.
- 구독: 클로드 울트라 계정 2개. 반복 AI 몫은 서버 `ANTHROPIC_API_KEY`·`ANTHROPIC_API_KEY_B` + Message Batches API — `chart/tools/claude_api.py`가 첫 키가 다하면 둘째 키로, `key-health`가 둘 다 확인.
- **새 버전이 나오면 말 없이도 더 나은 지능으로 바꾸고, 점검하고, 나온 오류는 묻지 않고 바로 고친다(12/22 05:43 석스님, 상시 규칙)** — 원문·절차 허브 `core/models/README.md` 0절, 지금 모델은 `core/models/roles.json` 등급으로 읽는다.
- **모델은 등급으로**: `core/models/roles.json` — top=claude-fable-5-2 · judge=claude-opus-5-6(12/22 석스님 "오퍼스 5.5가 했던 모든일은 5.6이 하자") · work=claude-sonnet-5-6(12/22 05:45 석스님 "소넷 5.5가 하던일도 5.6으로 전면 교체") · fast=claude-haiku-5-5. 새 모델은 서버 `model-watch`(클로드)·`peer-model-watch`(제미나이·GPT)가 알아채고 `role-trial`이 6과목 시험 → routing.json 반영, 등급표는 새 판이 나오면 바로 교체하고 기록(`core/models/README.md` 0절). 최상위급 새 모델마다 최고 지능 모임이 전체 앱·스킬을 개선(`core/models/NEW_MODEL_TEAM.md`, 상태 `core/models/audits/`).

## 10. 저장
- 깃허브 90일 · 서버 7~14일 · 드라이브 영구. 5MB 넘는 파일·PDF·그림은 깃허브에 올리지 않는다. 금융 자료는 드라이브에 남긴다. 어디에 둘지는 스킬 seoks-storage·`core/storage/README.md`.

## 11. 지금 알려진 구멍 (고치면 지운다)
- 13F 화면 코드 없음(O-guru13f-1, 2/18 전).
- 깃허브 Pages 배포만 실패 → 화면은 seoks.app(Cloudflare)으로만(배포 1순위는 Actions → Cloudflare, 3절 화면 줄).
- b-duet 바로 깨우기 토큰(`SIG_TOKEN_bduet`)이 그 루틴에서 안 받아짐(401) — 토큰 재확인 필요, 그때까지 3시간 정기.
- 리포트 수집 장부에 쪽수 칸 없음(feed-reports가 세지 않음).
- 리포트함에 삼성·미래에셋·NH·한국투자·메리츠 해외 리포트가 거의 없음 — 받는 길 넓히기 필요.
- 계정 A 사용량 리셋 시각 확인 필요.

## 12. 프로젝트 명부 — 이 계정·다른 계정 모두 (등록은 스킬 「전략실 연락」)
| 이름(영문 짧은 이름) | 계정 | 하는 일 | 저장소·예약 | 받는 길(회신) |
|---|---|---|---|---|
| Seoks App 통합 전략팀 (hq) | A | 지휘 본부·전략실 — **12/21 20:13 석스님 "이제부터 너가 나랑 지휘를 맡아서 할꺼야": 지휘는 석스님과 이 프로젝트, 모든 계정·프로젝트에 공지 돌림(각 받는 길 20261221-2015-hq-공지-지휘복귀.md)** · **12/21 석스님: 여기엔 예약·편지 길(core/signal)·위키·가판대만 남김, 금융 새 일은 「Seoks 금융 지휘실」(finance)로 보냄** · `core/a/LIMIT.json` 한도 중(매주 토~월 20:00)에만 a-takeover가 한시 대행, 그 뒤 A 복귀 | 허브 외 다수 | — |
| Seoks 금융 지휘실 (finance) | A(스레드 방식 새 프로젝트, 12/21 개설) | **금융 일 전부** — 금융 앱 연계 점검·로직 평가(뇌·가중치·추천·기사 셀렉션, 12/22~1/21 한 달 평가)·신선도·포트 v2·브리프 화면·점선면(brief-chart 합침)·메모리·ETF 원천·가판대 금융 탭 8장 관리·새 모델 점검 고칠 안. 금융 예약 자체는 옛 프로젝트(hq)에 남고 결과·막힘 편지는 이 길로 | 허브·seoks-ledger(인수인계 command/a-return/20261221-A복귀-인수인계.md 2·7절) | `core/signal/finance/inbox/` · 비공개 seoks-ledger `mail/finance/out/` |
| 최고의 금융 앱 개발 (finance-apps) | A | 금융 앱 글·짜임 — 석코노미 새 짜임·시안, 한 회사 깊게 예보, 자산관리사 추천 글 틀, 글 스킬 (나눔은 0-1절) | 허브 | `core/signal/finance-apps/inbox/` |
| 디자인팀 (design) | A(프로젝트 「디자인팀」) | 모든 앱·PPT·문서 디자인의 기준·검사·시안(일하는 법 0-3절). 매일 배우는 앱 디자이너(~2027-01-22)·PPT 전문가(~01-03)를 예약 「매일 디자인 배우기」 하나로 합침(12/24부터 11:23) | 허브 / 매일 디자인 배우기 | `core/signal/design/inbox/` · 비공개 seoks-ledger `mail/design/out/` |
| 게임 개발팀 (game) | A(프로젝트 「게임 개발팀」, 12/24 개설) | **모든 계정의 게임 지휘** — 우선순위·배정·검수·올리는 순서, 게임 명부, 게임성 플레이북. 디자인은 디자인팀과 협의, 서버·예약·편지 길은 전략실 | 허브 `core/game/README.md` + 게임 저장소들 | `core/signal/game/inbox/` · 비공개 seoks-ledger `mail/game/in/` |
| 아이 앱 개발팀 (kids) | A(프로젝트 「아이 앱 개발팀」, 12/24 개설) | **게임이 아닌 아이용 앱** — 기획·제작·검수. 지휘·서버·주소·가판대는 전략실, 아이가 하는 게임은 game | 허브 `core/kids/README.md` | `core/signal/kids/inbox/` · 비공개 seoks-ledger `mail/kids/in/` |
| 패밀리본부 (family) | A(프로젝트 「패밀리본부」, 12/28 개설) | 내용 비공개. 딸린 앱은 여행 지도(travel)와 성장 앨범(album) | 저장소·예약 없음 | 비공개 seoks-ledger `mail/family/in/`(공개 편지함은 쓰지 않음) |
| 실적 레이더 정보 순환 고치기 (radarflow) | B(프로젝트 「실적 레이더 정보 순환 고치기」) | 금융 순환 P0 고침 — 분기 맞댐·판정 확정 뒤 한 번·공개 판정 차단, 서버 radar-flow-check(07:10·21:10) → `core/ops/radar_flow.json` · 인수 카드 `core/radar/HANDOVER-금융순환.md` · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | 허브 `core/radar/` | `core/signal/hq/inbox/`로 보고 |
| 금융 데이터 신선도 관리실 (fresh) | A(프로젝트 「석스 금융 데이터 신선도 관리실」) | 금융 앱 자료가 제때 갱신되는지 장부 25줄(기존 점검은 읽기만, 감시자 감시) — 12/21 20:00까지 a-takeover가 점검 대행 · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | 읽기만 / A 09:20·13:20·18:20·22:20 | `core/signal/fresh/inbox/` |
| 계정 A 업무 이어받기 (a-takeover) | B(프로젝트 「계정 A 업무 이어받기」 — 12/20 석스님: 금융은 계정 A 새 금융 프로젝트로, 작업실은 A 「워크 스페이스 구축」, 성장 앨범은 이 프로젝트에서 계속, 인수인계 비공개 장부 command/a-return/) | 계정 A 업무를 계정 B에서 받아 처리하는 사람 창구(스레드마다 일 하나). **A 한도 중에만 한시 전략실 대행(12/21 20:00 이번 대행 끝 — 지휘는 계정 A로 돌아옴, 다음은 LIMIT.json이 켜질 때만) — 그 뒤엔 계정 A가 다시 맡음** — hq 즉시 편지는 서버가 B 실행기(즉시)로 돌림(`signal_watch.hq_route`), 듀엣 A 몫은 HANDOFF `duet-share`, b-duet 장부 몫도 여기로(12/20) | 허브·seoks-ledger / 예약 아직 없음 | `core/signal/a-takeover/inbox/` |
| 연합 작전 중계 (union) | A·B 공용(duet 채널 「연합-에이전트-모임」) | 연합 모임 장부 ↔ 텔레그램 방(4절) | 허브 `core/notify/union_relay.py` / 서버 union-relay·union-listen | `core/signal/duet/inbox/` |
| 하루 1장 글로벌 리서치 (globaldaily) | A(전략실 관리) | 매일 아침 글로벌 리서치 한 장(석스님 전용) · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | 비공개 seoks-ledger `research/` / trig_01PCsHVr48T51gWWTntb11Dv · 서버 research-sync | 전략실 직접 |
| Seok's Paper 편집국 (paper) | A | 예비 창구(X 수집 갈래) · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | news-data·news | `core/signal/paper/inbox/` |
| 증시 풍향계 (seoks) | A | 현황판 · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | seoks / 05:56·일 10:47 | `core/signal/seoks/inbox/` |
| Seoks 검증실 (lab) | A | Picker·Stock · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | 허브 chart/·stock/ | `core/signal/picker/`·`stock/inbox/` |
| 석스 브리프 수정 보완 (brief-chart) | **A 「Seoks 금융 지휘실」(finance)로 합침(12/21)** — 석스님 12/20 21:28 "금융의 로직 파트"; 계정 B 쪽 예약·서버 chart-xsig-monthly는 그대로 돌고 편지는 finance가 읽음 | 브리프 화면 수정·차트 기술적 분석 개선 한 길('검증된 보조 신호') | 허브 chart/ (chart/XSIG.md·chart/MONTHLY.md 2-4) / 서버 chart-xsig-monthly | core/signal/brief-chart/inbox/ |
| 기업 서재 (top100) | A | TOP100·13F · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | top100-work·top100·guru13f | `core/signal/top100/`·`guru13f/inbox/` |
| 시간 저금통 (timebank) | 모름(프로젝트 「시간저금통」) | 비공개 앱 — 인수인계서와 코드 묶음은 드라이브 `AI/작업 인수인계서/` 폴더(12/24) | 저장소 없음 | 드라이브 `AI/Seoks App/회신함/timebank/` |
| Nova (nova) | A(「서아 신문」) | 서아 주간 과학지 /nova/ — 질문 서버 Lightsail nova_ask | hangseokemail-spec/nova / 금 22:00 | `core/signal/nova/inbox/` · 드라이브 `AI/Seoks App/회신함/nova/` |
| 계정 B 게임들 (gugutop 등) | B | 개별 게임 앱 — **지휘는 게임 개발팀(game), 명부 `core/game/README.md`** | 각 앱 / 서버 우편함 | 서버 `out/<앱>/` |
| GPT (gpt) | 외부 | 코덱스 CLI(서버·텔레그램 창구)·웹 ChatGPT | 지침 `core/agents/AGENTS.md`·`WEB.md` | 서버 `out/gpt/` |
| 제미나이 (gemini) | 외부 | agy·제미나이 채팅 — 이중 수집·조사 | 지침 `core/agents/GEMINI.md`·`WEB.md` | 서버 `out/gemini/` |
| 탐구 슈퍼앱 (inquiry) | A(프로젝트 「과학 탐구 매니저」) | 과학 대회 주제 추천 → 보고서·발표·교수 연결 | hangseokemail-spec/inquiry(비공개) | `core/signal/inquiry/inbox/` · 드라이브 `AI/Seoks App/회신함/inquiry/` |
| 단골집 (dangol) | B(「만화, 판타지 소설, 도서 추천앱」) | 맞춤 서가 /dangol/ (로그인해야 열림, 성인용) | 화면 허브 `dangol/`, 자료·문서 seoks-ledger `docs/dangol/` / 일 20:41 trig_01DqtKhMAWMr9xX85MLfEXME | `core/signal/dangol/inbox/` |
| 몬스터 사냥 (monster-hunt) | B(「몬스터 사냥」) | 폰 세로 액션 게임 — 시험판 뒤 범위 결정 | 없음 | 드라이브 `AI/Seoks App/회신함/monster-hunt/` |
| 꼬옥(가칭, kkook) | B(「테트리스」) | 휴대폰 세로 어린이 블록 게임 — 12/22 비공개 첫 판 v0.1, 지휘는 game | 없음 | 드라이브 `AI/Seoks App/회신함/kkook/` |
| 몽글시티 (mongle) | B(「힐링 게임」) | 가족 경제 놀이 https://mongle.seoks.app/ | hangseokemail-spec/mongle(비공개) · 127.0.0.1:18200 | `core/signal/mongle/inbox/` |
| 헌터 필드 (city-monster) | B(「헌터」) | 아이용 몬스터 사냥 https://hunter.seoks.app/ (제자리 방식, 걷기 AR 끔 `WALK_ON=false`, 점수판 127.0.0.1:18300) | 허브 `city-monster/` → 서버 /opt/city-monster/ | `core/signal/city-monster/inbox/` |
| 비트 팡팡 (beat) | B(「리듬게임」) | 가족 리듬게임 https://beat.seoks.app/ — 최신 상용곡은 안 넣음 | hangseokemail-spec/beat(비공개) · /opt/beat/www | `core/signal/beat/inbox/` |
| 결·모둠결 (gyeol) | B(「결」) | 성향 웹앱 /gyeol/ + 학교판 /gyeol/modum/ — AI 풀이 중계 127.0.0.1:8820(키는 그 서버에만) | hangseokemail-spec/gyeol(공개) | `core/signal/gyeol/inbox/` |
| 석스 영상 편집기 (videdit) | B(「설치형 프로그램 제작」) | 석스님 윈도우 PC 영상 편집기 — 무거운 파일·PC 안 AI·학생 자료는 PC 설치형, 나머지는 PWA | 저장소 아직 없음(PC 문서\SeoksVideoEdit, HANDOVER.md) | `core/signal/videdit/inbox/` |
| 도식·래칫 스킬 (diagram) | B(일반 대화) | 스킬 seoks-diagram·seoks-ratchet(보유 종목 도식은 비공개만) | 스킬 파일만 | `core/signal/diagram/inbox/` |
| 실적 레이더 (earnings) | B(프로젝트 「실적 트래킹」) | 미국 시총 상위 100 실적을 점·선·면으로. 모으는 것은 SEC 실적 숫자·어닝콜 녹취록·공식 자료 셋뿐, 결과는 서버 `/srv/seoks/radar/radar.db`(주 1회 드라이브 백업) · **12/21 새 구조: 예약·기존 일은 그대로, 금융 새 일은 「Seoks 금융 지휘실」(finance)** | 드라이브 `AI/실적 트래킹/` | 드라이브 `AI/Seoks App/회신함/earnings/` |
| 자료조사 (research) | B(프로젝트 「자료조사」) | 서버가 못 닿는 리포트 원천만 목록으로 알림(매일 고르기는 서버 report-pick) — 기준 `core/reports/SOURCES.md` 2-7 | 저장소·예약 없음 | 드라이브 `AI/Seoks App/회신함/research/` |
| 바이오인포 매뉴얼 (bioinfo) | A로 보임(프로젝트 「매뉴얼 만들기」) | 과학고 생명과학 바이오인포매틱스 실습 매뉴얼 20주제 https://seoks.app/bioinfo-manual/ — 물어보기 단추(열쇠는 브라우저에만 암호화) | hangseokemail-spec/bioinfo-manual(공개) · Actions 「매뉴얼 검사」 | `core/signal/bioinfo/inbox/` |
| 학교 업무 전담팀 (school-work) | 계정 확인 전(프로젝트 「학교 업무 전담팀」, 12/24 등록) | 학교 업무 처리(첫 일: 공개 도구 ray-math/gwork-helper 설치) · 계정 B 「학교 업무」의 업무분장 정량화·과학부장 업무 에이전트 기획을 12/24 인계받음(드라이브 `AI/Seoks App/인수함/school-work-20261224/`, 비공개) | 저장소·예약 없음 | 비공개 — 보낼 때 seoks-ledger `dispatch/회신/school-work/`(서버가 드라이브 `AI/Seoks App/회신함/school-work/`로), 받을 때 드라이브 `AI/Seoks App/지시함`(첫 줄 `받는 곳: hq`). 학생·학교 내부 내용은 공개 허브에 쓰지 않음, 공지를 돌릴 때 빠뜨리지 않음(12/28) |
| 수업 전담팀 (class-team) | 계정 확인 전(프로젝트 「수업 전담팀」) | 고등학교 생명과학 차시 설계·자료(PPT·활동지·평가·그림·시뮬레이터·실험·바이오인포 수업). 행정·세특·채점 운영은 school-work 몫. 학생 이름은 남기지 않음 — 12/24 등록 | 저장소·예약 없음 | 비공개 — 보낼 때 seoks-ledger `dispatch/회신/class-team/`(서버가 드라이브 `AI/Seoks App/회신함/class-team/`로), 받을 때 드라이브 `AI/Seoks App/지시함`(첫 줄 `받는 곳: hq`). 학생·학교 내부 내용은 공개 허브에 쓰지 않음, 공지를 돌릴 때 빠뜨리지 않음(12/28) |
| 법률팀 · 개인 변호사 (lawyer) | A | 내용 비공개 — 스킬 seoks-lawyer·드라이브 석스 변호사 자료실 | 「교원 법령·지침 총목록 갱신」 1·3·7·9월 3일(12/1 등록 편지 기준) | 비공개 — seoks-ledger `mail/lawyer/out/` |
| 성장 앨범 (album) | **B(프로젝트 「계정 A 업무 이어받기」)** — 석스님 12/20 22:30 "성장 앨범은 여기에", 옛 A 「아이들의 성장 앨범」은 쉼(인수인계 비공개 장부 command/a-return/20261221-가족앨범-인수인계.md) | 내용 비공개 — 가족 사진 앨범, 비밀번호 잠금 https://album.seoks.app/ (가판대 사람 탭 잠긴 카드). 가족 사진은 공개 저장소·공개 링크 금지. 사진 원본·색인은 앨범 한 곳(공용 원본 = 구글 테이크아웃 2개월 정기 + 드라이브 `AI/여행 사진함`), 여행 지도는 앨범 `trips.json` 목록만 읽음(12/19 석스님) | 서버 `/srv/album`(앱 몫) · 저장소 없음 | 비공개 — seoks-ledger `mail/album/out/` |
| 나를 위한 에이전트 (assistant) | 모름(프로젝트 「나를 위한 에이전트」) | 개인 비서 — 업무(학교 계획서·보고서·조사)·성장(금융·생물교육·교양) 에이전트, 가족 쪽은 내용 비공개 — 12/9 등록 | 저장소·예약 없음 | `core/signal/assistant/inbox/` |
| 업무 자동화 (work-auto) | B(프로젝트 「업무 자동화」) | 강원 교직원 AI 비서 gwork-helper 0.2 베타 — 이름만 말하면 업무분장 공문 검색·업무 기록부·오늘 브리핑·작년 이맘때 준비. 학교 PC를 켜 두고 밖에서 원격 처리(12/15 석스님). school-work와 이어짐 — 12/15 등록 | 저장소·예약 없음(석스님 PC 바탕화면 '업무 자동화' 폴더) | `core/signal/work-auto/inbox/` |
| 상황실, 옛 이름 AI 작업실 (workroom) | A(프로젝트 「워크 스페이스 구축」 — 12/20 석스님: AI 모니터링은 금융·앨범과 따로 이 프로젝트, A 한도 중엔 a-takeover 작업실 스레드가 대행) | 구독 AI(클로드 A·B·듀엣·아스트라·제미나이·뮤즈·피클·그록·Dot·Vooy)가 일 나누는 모습을 비추는 작업실 /workroom/(잠김) — 명령 창구는 텔레그램 「연합 작전 중계」 하나, 모든 계정·프로젝트가 시작·끝 한 줄(`/api/workroom/beat`, 스킬 seoks-workroom-beat) — 한도 걸린 계정은 수면실 침대에서 자고, 대장 결정은 회의실(12/20 석스님) — 승인실(세션이 석스님 결정 질문·보기를 올리는 곳, `POST /api/workroom/ask`, 스킬 seoks-workroom-beat 승인실 절, 12/21) — 12/18 등록 | 허브 `workroom/`·`core/workroom/` / 서버 workroom-state·workroom-order·workroom-assign | `core/signal/workroom/inbox/` |
| 여행 지도 (travel) | A(프로젝트 「여행-후기-앱」) | 내용 비공개 — 가족 여행 기록·추천 https://travel.seoks.app/(앱 안 비밀번호, 카카오맵·관광공사·숙박업 조회). 가족 자료는 seoks-ledger `travel/`만 — 12/17 등록 | 허브 `core/travel/`(서버 8850, seoks-travel-sync) | `core/signal/travel/inbox/` · 비공개 seoks-ledger `mail/travel/out/` |
- 새 줄은 등록 편지를 받은 전략실·실행기·수신기가 넣는다. '받는 길'은 그 프로젝트가 읽을 수 있는 곳: 깃허브가 붙으면 `core/signal/<이름>/inbox/`, 비공개면 seoks-ledger `mail/<이름>/out/`, 깃허브가 없으면 드라이브 `AI/Seoks App/회신함/<이름>/`. 새 프로젝트는 전략실 대화에서 먼저 `준비` 줄로 들어오고 첫 대화의 등록 편지로 독립한다(hq.md 20).
