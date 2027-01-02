# AI 작업실 (core/workroom)

## 화면이 읽는 한 줄기 (1/1, 아래의 모든 절보다 먼저)
1/1 석스님 "코드로 돌고 실시간으로 되고 정확한것들 위주로 남기고 없앨것 없애자", "너가 노력하지 않아도 실시간으로 탁탁 표시가 되게". 화면에는 다섯만 남겼다: 하실 일, AI마다 하는 일, 잘 도는지(하는 중, 멈춤, 막힘), 남은 사용량, 집과 노선도. 지시 흐름, 내 명령, 오늘 끝난 일 판은 뺐다(자료는 그대로 쌓임).
- **스레드가 할 것은 둘뿐**: 시작할 때 `python3 core/workroom/todo.py on "스레드 제목"`, 정말 끝나면 `todo.py off`. 일하는 중과 멈춤은 `watch.py`가 안다. on을 잊어도 줄은 뜨고, 이름 자리에 마지막에 올린 것의 제목이 나온다.
- 자료는 `now.py` 하나: `GET /api/workroom/tick`(잠금 뒤)을 화면이 3초마다 읽는다. 집 그림, 하는 일, 하실 일, 노선도의 작업 시각이 모두 여기서 나온다. 화면은 `workroom/now.js`.
- 합치지 않은 PR이 있는데 조용하면 「멈춤」, 10분 안에 일한 자국이 있으면 「방금까지 일함」, 나머지는 끝났는지 코드가 모르므로 세지 않고 접어 둔다.
- 하실 일이 사라지는 길은 셋뿐: `todo.py done`, 석스님이 누르심, `--check`로 코드가 확인. 여쭌 스레드가 움직인다고 숨기지 않는다.
- 클로드 B 사용량: 집 컴퓨터의 `~/.claude-b`에 B로 한 번 로그인해 두면 `ai_usage.py home`이 A와 나란히 잰다.
- 잰 값(1/1): 새 일이 서버에 뜨기까지 7초 안, 하실 일을 장부에서 지우면 약 100초. 일이 멈춘 것은 마지막 자국 뒤 3분.
- 시험: `now.py`, `test_watch.py`, `extra.py --selftest`, `look.js`, `pile_test.js`. 맞는지는 `/api/workroom/live-check`의 `now.threads`를 프로젝트의 실제 스레드 목록과 맞댄다.

## 지금 도는 AI를 아는 길 (12/29, 이 길이 먼저)
- 왼쪽 ‘기다리는 일’은 현재 담당 AI가 일하지 않는 인계 흐름 수다. 오른쪽 ‘막힘’은 중단·실패·보고 끊김과 막힌 작업 단계를 센다. 같은 통로의 중단은 한 건으로 묶고, 줄 서기와 일반 답 대기, 석스님께 드린 물음은 뺀다.
- AI가 적어 주는 한 줄에 기대지 않는다. `watch.py`가 컴퓨터마다 프로세스에서 codex, agy, claude를 직접 읽어 바뀌면 바로, 그대로면 1분마다 보낸다(`POST /api/workroom/scan`). 새 앱이나 새 스레드가 생겨도 손댈 것이 없다.
- 띄우는 곳: 서버는 `live.py`가 스스로 읽음, 집 컴퓨터는 `core/home/worker.py`, 노트북은 예약 작업 SeoksWatch(`watch_setup.ps1`), 학교 컴퓨터도 노트북과 같은 길(`-Kind 학교`), 클라우드 스레드는 환경 Default의 설정 스크립트. 아이패드와 휴대폰은 명령만 하는 곳이라 띄울 것이 없다. 자리는 `live.py`의 PCS 셋이고, 소식을 받은 적 없는 컴퓨터는 state가 none.
- 네 상태: 일하는 중, 줄 서는 중(무엇 때문에, 언제부터. 실행기가 `queue.json`에 적음), 쉬는 중, 끊김(일하다 4분 넘게 소식 없음). 쉬다 조용해진 컴퓨터는 꺼짐.
- 어느 계정인가: 감시기는 계정과 상관없이 돌고, 서버가 주간 한도가 다시 차는 때로 A와 B를 가른다(`ai_usage.py` `lane()`, 메일과 로그인 파일은 안 봄). 잠긴 화면 자료의 `links[].acct`에 ca, astra, gem 칸이 'A', 'B', null(모르거나 못 잼). 잠금 없는 live-check에는 싣지 않는다. B로 로그인하면 그 컴퓨터의 클로드 일도 cb로 간다(사용량을 30분마다 재므로 그만큼 늦을 수 있음). 모르는 값은 A에 넣지 않는다.
- 맞는지 보기: `GET /api/workroom/live-check`(일 이름은 안 나감). `verify.py`가 5분마다 실제 프로세스와 견주고 두 번 이어 어긋나면 실행기가 실패로 알린다.
- 시험: `test_watch.py`, `core/runner/test_wr_queue.py`, `verify.py --selftest`.

**「상황실」과 「작업실」은 같은 앱이다**(seoks.app/workroom, 12/29 석스님 "내가 작업실이든 상황실이든 보내라고 하면 그쪽으로 보내라고"). 새 이름이 상황실이고 주소는 그대로다. 이름이 비슷한 프로젝트 「작업실」, 「석스 금융 알고리즘 작업실」을 가리키는 말이 아니다.

화면 seoks.app/workroom/ · 상태는 서버 `workroom-state`가 `build_state.py`로 2분마다, 잠금 뒤 `GET /api/workroom/state`는 `order_api.py overlay`가 그 위에 바로 보낸 한 줄을 얹는다.

## 한 줄 남기기
- 기본: `curl -s -X POST https://seoks.app/api/workroom/beat -H 'content-type: application/json' -d '{"who":"ca","phase":"start","project":"P","text":"할 일","model":"<모델 id>","sid":"<세션 8자>"}'`
- **curl이 403/연결 거부면 허브 길 `beat.py ... --sid ... --push`**(claude.ai 클라우드 세션은 프록시 허용 목록에 seoks.app이 없음 — 12/19 실측): `python3 core/workroom/beat.py <id> start|doing|done|wait "할 일" --project P --model <모델 id> --sid <세션 끝 8자> --push`
- `--sid`를 주면 `live/<id>-<sid>.json`(세션마다 파일 하나 — 같은 sid는 한 줄로 갈음). 없으면 옛 `live/<id>.json`(계정당 하나, 그대로 읽힘).
- 서버 beat API와 같은 규칙: 사람 칸은 sid마다 분신(대표 하나 + `also`), done이면 바로 거실(창구 없음 — 12/19 석스님 "오늘 끝·입구 창구는 뺌").
- 자세한 쓰는 법은 스킬 `core/skills/seoks-workroom-beat/SKILL.md`. 공개 저장소라 할 일 한 줄만 — 키·비밀번호·보유 종목·가족 내용 금지.

## 쉬는 동료 → 맡길 만한 일 (12/19 석스님 20:28 "놀고 있는 동료들 … 적극적으로 활용")
- `idle_suggest.py` — 쉬는(rest·sleep, 깨우는 길 있는) 동료 × 남은 일(B 일감함 대기·일감 통로 결과 없는 req·전략실 안 읽은 편지·안 끝난 목표) × 주특기(명부 good + 사용 노트 표). 그록은 05~10시만, 네온은 동시 2건 미만·구독 길만, 뮤즈는 '급하지 않은 일만'. 순서 코드, 점수는 밖으로 안 냄.
- build_state가 2분마다 같이 지어 `state.idle`(화면 오른쪽 숫자 칸 아래 초록 칸, 3줄·누르면 이유)과 `idle_suggest.json`(서버: 자료 폴더 `workroom/`, 손으로 돌리면 허브 `core/workroom/`)에 둔다. 클로드 A는 GET `/api/workroom/state`의 `idle`이나 `python3 core/workroom/build_state.py --out /tmp/st.json --ok-same`(허브에 idle_suggest.json)로 읽고 배분한다 — 화면은 보기만.
- 공개 칸에는 일감 제목·동료 이름만. 자산관리·계좌·가족 낱말이 든 제목은 아예 뺀다(`PRIVATE`). 사용 노트 주특기 표가 바뀌면 `SPECIAL`도 같이 고친다.

## 지시 흐름 — 지시 → 실행 → 결과 (12/20 석스님 06:58 "지시하는 모든 라인과 실제로 행해지는 모든 라인")
- `track.py`(표준 라이브러리, 모델 0) — 석스님 명령(orders)·지시 번호(oid) 달린 한 줄·일감 통로 req/out·B 일감함과 선점·제미나이 채팅·뮤즈를 번호로 묶어 `state.flows {rows, n}`을 만든다. `order_api.flows()`가 15초 캐시로 얹고 **잠금 뒤 `/api/workroom/state`로만** 나간다.
- 빨강 셋: `norun` 지시 뒤 30분 실행 없음 · `late` 시한(req timeout_min·beat 2시간·B 선점 끝·채팅 2시간)+10분 넘김 · `nores` 끝났는데 결과 없음/못 함. 석스님 지시와 B 일감은 48시간, 동료 한 건은 6시간 뒤 '못 끝냄'(회색)으로 닫음. 지시 번호 없는 줄은 보이기만.
- 화면 판은 1/1에 뺐다(맨 위 절). 자료만 쌓인다.
- 아스트라와 네온은 감시기가 확인한 실행을 먼저 본다. 그록과 뮤즈는 답이 오지 않은 일감의 시한까지 지도와 지시 흐름에 함께 표시한다. 시한이 지나면 경고가 뜨기 전이라도 일하는 중에서 뺀다.
- 보기 `python3 core/workroom/track.py`, 시험 `python3 core/workroom/track.py selftest`. 자료 폴더 장부 `workroom-beats/flow-<날짜>.jsonl`, 허브 장부 `flow/<날짜>.jsonl`(merge=union).
- **멈춤 스스로 풀기** `stall.py`(서버 `workroom-stall`, 10분마다, 모델 0): 일감 통로 60분 무결과 → 깨우기 파일, 30분 뒤에도 그대로면 일감 셋까지 API 실행기로(`req.sub`가 있는 동안 run.py·집 PC가 건너뜀 — 겹침 막기. 협의체·검토·교차·비교는 다른 회사 눈이 목적이라 안 넘김) · '결과 못 올림' 줄은 드라이브 지시함 [보고] 문서가 확인되면 끝으로, 없으면 전략실 편지. 시험 `stall.py selftest`.

## 승인실·창작실 (12/21)
- 옛 그림방 자리 = **승인실**: 세션이 장부 길(`ask_in.py put --push`)로 질문·보기를 올리면(1/1부터 이 길만 알림과 답 전달이 됨. `POST /api/workroom/ask`는 「확인 안 됨」으로 보이기만 함) `L/workroom-asks/<id>.json`에 쌓이고, 잠금 뒤 `/api/workroom/state`의 `asks`로 화면에 나감. 화면은 열린 질문마다 서류판 든 분신(kind ask)을 승인실 선 자리(art3~6)에 세움. 누르면 질문·보기(추천 표시) → `POST /api/workroom/answer`(잠금 뒤, 화면의 유일한 쓰기) → 물은 쪽은 `GET /api/workroom/ask?id=`로 받고, 명령 길(orders/in → 지시서)로도 감. 쓰는 법은 스킬 seoks-workroom-beat '승인실'.
- 옛 음악·영상실 = **창작실**(음악·영상·미술): 그림 일(kind art)도 여기 이젤(media6). 그림은 whole.webp·season/*.webp 두 방 자리만 바꿈(원본 조각 core/b/results/20261221/workroom-ask/).

## 금융 노선도 그림(1/1 석스님 "실시간성을 키우기 위함", "길의 형태로 하자. 지하철도 좋고")
- `rail.js`, `rail.css`. 지하철 노선도: 위쪽 역은 자료, 가운데 환승역은 서버, 아래쪽 역은 앱, 노선 위의 작은 정거장 하나는 서버 작업 하나. 그림은 자료에서 그리므로 작업이나 앱이 늘고 줄면 손대지 않아도 따라간다.
- 도는 작업의 노선만 색이 진해지고 열차가 달린다. 쉬는 노선은 옅다. 신경세포 그림은 석스님이 징그럽다고 하셔서 버렸다(1/1 20:11). 장식으로 움직이는 것은 없다.
- 자료는 `map_state.py`의 build(칸, 길, 작업), 지금 도는 것은 `now.py`의 tick을 3초마다 `WRRail.beat(jobs)`로 받는다. 끊기면 `WRRail.live`가 「끊김」을 보인다.
- 시험은 `python3 core/workroom/test_map_state.py`.

## 작업실에 얹는 자료(12/28 석스님 "작업실에 다 붙이자", "금융노선도도 이 앱에 붙이고")
- 잠금 뒤 `/api/workroom/state`에 다섯 칸이 더 실린다. `usage` AI마다 남은 사용량, `map` 노선도, `relay` 만들고 살피는 흐름, `next` 다음 일정, `alarm` 먼저 볼 것(답 기다림, 전달 안 된 답, 정기 업무 누락, 막힘)과 이어받을 글. 만드는 곳은 `extra.py`(10초 묵힘, 한 칸이 깨져도 나머지는 나감). 모양은 디자인팀 몫이고 여기서는 자료만 싣는다.
- **석스님이 하실 일**(`todo`, 12/30): 프로젝트 스레드가 석스님을 기다리는지는 서버가 볼 수 없어, 기다리는 스레드가 스스로 적는다. 부탁드린 뒤 `python3 core/workroom/todo.py add <번호> "한 줄" --why "왜" --then "하시면 달라지는 것" --rec "추천" [--url 주소 또는 --where "어디서"]`, 하셨으면(그 즉시 빠짐) `done <번호>`. 비공개 장부 `command/workroom/todo.json`에 들어가고 잠금 안쪽에만 보인다. 사흘 동안 다시 적지 않은 줄은 숨긴다. 새 줄은 석스님 텔레그램에도 바로 간다(12/31).
- 같은 번호를 고쳐 쓸 때 `add`에 `--keep-at`을 붙이면 처음 적은 시각을 유지한다. 사흘 기한과 자동 확인 기준도 그대로다. 화면에서 동그라미를 누른 뒤 6초 안에 되돌리면 잠금 뒤 `POST /api/workroom/todo`가 해당 완료 기록만 지운다.
- 지도를 가로지르는 선, 화살표, 날아가는 물건은 그리지 않는다(12/20, 12/30 석스님). `look.js`가 본다.
- 사용량은 `core/runner/ai_usage.py`가 잰다. 집 컴퓨터가 30분마다(`core/home/worker.py`), 서버가 agy-usage 작업에서 잰다. 모델은 부르지 않고, 못 재면 앞의 값과 잰 시각, 까닭을 남긴다. 0으로 적지 않는다.
- 다음 일정은 `core/ops/fin_stop/plan.json`과 `board.py`에서 온다. 사람이 고칠 것은 plan.json뿐이다.
- 시험: `python3 core/workroom/extra.py selftest`, `python3 core/workroom/board.py selftest`, `python3 core/runner/test_ai_usage.py`.
