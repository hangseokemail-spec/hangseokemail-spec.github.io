# AI 연합 작업실 (/workroom/)

석스님 2026-12-18 요청: 구독 중인 AI 동료들을 캐릭터로 한 사무실에 모아, 지금 누가 무엇을 하는지·프로젝트마다 남은 일과 동시에 도는 일을 아이패드 가로 한 장(스크롤 없음)으로 본다.

2판(12/18 05:5x 석스님 "명령어 치는 공간 … 활동 안 할 땐 휴게실 … 가운데는 위에서 내려다본 느낌 … 작은 방을 붙여 자세히 모니터링" + "처음 시안 스타일도 … 직관적으로"):
- 가운데 = 위에서 내려다본 3×3 사무실 지도(`img/top/`). 캐릭터는 문 → 복도 → 문으로 걸어 다니고, 새 소식이 생기면 말풍선.
- 왼쪽 = 방 9개 작은 모니터(누가·무엇을·몇 분째, 코드면 저장소·파일). 누르면 방 모니터(옆에서 본 방 + 사람마다 하는 일·프로젝트 단계·연산 사용량·근거·깨우는 길 + 그 방 최근 활동).
- 오른쪽 = 숫자 카드(일하는 중·회의·휴게실·답 기다림/막힘·끝), 접수·배정·진행·끝 네 칸, 작업실 대화.
- 아래 = 명령 칸: 프로젝트(새 일·진행 중 프로젝트) + **그 프로젝트 대장**(석스님 12/18 06:27 "대장은 프로젝트마다") + 글(받아쓰기). 대장을 바꾸면 그 프로젝트에 기억(서버 `workroom/leads.json`, 탭에 '대장 ○○').
  길: 화면 `POST /api/workroom/order {text, project, lead}` → Pages 함수 `core/radar/cf_functions/api/workroom` → 레이더 API(`core/radar/qa_api.py` → `core/workroom/order_api.py`, 같은 잠금 쿠키) → 자료 폴더 `workroom/orders/in/` → 실행기 `workroom-order`(1분, `core/workroom/order_bridge.py`)가 비공개 seoks-ledger `dispatch/hq/<시각>-workroom-명령-<id>.md` 지시서(받는 이 = 그 프로젝트 대장) → 신호 수신기 깨움(발행 보호 창에도 바로 — 12/18 09:29 석스님 결정) → 텔레그램 「연합 작전 중계」 방에 봇 '받음' 한 줄. 화면은 `GET /api/workroom/orders`로 상태(접수·대장 깨움·08:45 뒤)를 보여 준다.
  서버 길이 잠깐 안 닿으면 이 기기(`wr-outbox-v1`)에 담아 뒀다가 닿는 대로 자동으로 보낸다(붙여넣기 없음). 명령 글은 공개 허브에 남기지 않는다.
- 쉬는 중·답 기다림·자는 중 = 휴게실, 기록 통로가 없는 계정 = '연결 전'(지도에 안 나옴).

## 파일
- `index.html`·`wr.css`·`wr.js` — 화면. 잠금은 실적 레이더·자산관리사와 같은 비밀번호(`/api/radar/me`·`/api/radar/login`, 서명 쿠키 Path=/api 1년). 끝의 textfit 줄은 지우지 말 것.
- `roster.json` — 구성원 명부(이름·캐릭터·빠르기·깨우는 길). 공개해도 되는 것만.
- `img/ch/<캐릭터>.webp` — 동작 아틀라스(한 줄 12칸, 칸마다 160px): 0~3 걷기, 4~5 뛰기, 6 서기, 7 눈 감기, 8~9 타자, 10 잠, 11 손 인사. 원본 시트는 Higgsfield nano_banana_3(투명 배경, 단체 시안 job 7bb4bff4 참조).
- `img/ch/<캐릭터>-b.webp` — 일 동작 아틀라스(같은 규격): 0~1 그림(이젤), 2~3 조사(돋보기·책), 4~5 수다, 6~7 검수(클립보드), 8~9 기쁨, 10~11 고민. nano_banana_3, 기존 아틀라스를 참조로. 어떤 일에 어떤 동작인지는 wr.js `poseOf`(그림 일→그림, 조사·기록→조사, 회의·대장→수다, 검토 글→검수, 방금 끝냄→기쁨, 막힘→고민, 그 밖 일→타자). 쉬는 친구는 8~22초마다 손 인사·읽기·수다·폴짝을 잠깐.
- `img/ch/<캐릭터>-c.webp` — 세 번째 아틀라스(12/18 v10): 0~1 노래, 2~3 촬영, 4 수업, 5 채점, 6~7 코코아, 8 서류 들고 걷기, 9 상자 배달, 10 기지개, 11 춤. 음악·영상실(노래/영상), 교무 일(수업/채점 — 편집실), 일 들고 들어올 때 서류·끝내고 나갈 때 상자. 쉬는 친구는 코코아·기지개·춤도.
- 화면 아래는 명령 줄 대신 상태 줄(지금 대장·계정별 일/막힘·원주 날씨와 시간대). 빛은 Open-Meteo(원주 37.34,127.92) 일출·일몰과 날씨로 밤·새벽·낮·저녁, 비·눈·흐림. 명령은 프로젝트 채팅으로(12/18 석스님 — 작업실은 모니터링 전용).
- `img/room/<방>.webp` — 옆에서 본 방 그림(방 모니터용), `img/top/<방>.webp` — 위에서 본 방 9장(지도용, Higgsfield nano_banana_3).
- 상태: `core/workroom/state.json` ← `core/workroom/build_state.py`(순서 코드, 모델 호출 없음). 화면은 `/api/workroom/state` 하나만 읽는다(12/22 — 멈춘 공개 사본으로 넘어가던 예비 주소를 뺌). 못 읽으면 마지막 상태를 두고 위에 '서버 답 없음'을 띄운다. 내 컴퓨터(localhost)만 `/core/workroom/state.json`과 시연을 쓴다.
  **공개 `core/workroom/state.json`은 12/18 09:44에 멈춰 있는 것이 정상**(`frozen` 칸). 진짜 상태는 서버 workroom-state가 2분마다 잠금 뒤 `/api/workroom/state`로만 낸다(`workroom-state` 갈래는 만들지 않음). 점검은 이 파일의 `updated`가 아니라 `core/ops/runner_status.json`의 `workroom-state.last_ok`(10분 안이면 정상)로 본다(12/21).
- '하는 중' 줄 스스로 닫기(12/21): 서버 workroom-stall이 10분마다 결과가 온 줄은 끝 줄로, 하루 넘게 결과 없는 줄은 오류로 닫는다(`core/workroom/stall.py` ③). 일감 통로는 `run.py close_overdue`가 받은 지 24시간 넘은 일감을 not_before(2099 세워 둠 포함)·집 PC 선점과 상관없이 오류로 닫는다.

## 구성원이 직접 '지금 하는 일'을 남기는 법(대장·클로드·피클·Dot·Vooy)
허브 `core/workroom/live/<id>.json`에 한 줄:
```json
{"state":"work","kind":"code","task":"브리프 숫자 대조","project":"석스 브리프","at":"2026-12-18T05:30:00+09:00","ttl_h":2,
 "repo":"hangseokemail-spec.github.io","files":["core/brief/check.py"],"why":"숫자 단위 어긋남 고치기","model":"opus","use":{"pct":30,"label":"이번 주"},
 "steps":[{"project":"석스 브리프","t":"숫자 대조","s":"doing","who":"ca"},{"project":"석스 브리프","t":"발행 잠금","s":"todo","who":"lead"}]}
```
state = sleep·work·meet·rest·wait·deliver, kind = code·research·write·art·archive·meet·deliver. `repo`·`files`·`why`는 코드 짤 때 무엇을 왜(방 카드·모니터에 보임), `model`·`use`는 선택(없으면 '사용량 모름'). `steps`는 대장이 프로젝트 남은 일 목록을 통째로 줄 때. 비공개 내용(보유 종목·개인 정보)은 쓰지 않는다 — 공개 허브다.

## 새 계정 연결
화면 '＋ 새 계정 연결' → 이 기기엔 바로 들어오고(입구에서 인사 → 휴게실), 깃허브 새 파일 화면(`core/workroom/join/<날짜>-<id>.json`)에서 Commit 한 번이면 다음 상태 갱신부터 모든 기기에 보인다.

- 지시 내용(12/18 석스님 "지금 어떤 업무인지 내용 보이게… 다 보이게"): 서버 `workroom-state`가 `build_state.py --detail`로 받은 지시 전문(`ask`)·결과 앞부분(`result`)·석스님 명령(`orders`)을 넣어 잠금 뒤 `/api/workroom/state`로만 내보낸다. 방 모니터의 '받은 지시'·'내놓은 결과'·'석스님 명령' 접기 칸. 공개 `core/workroom/state.json`에는 넣지 않는다. live/<id>.json에 `ask`·`doing`·`result`를 남기면 그대로 보인다.
- 실시간(12/18 석스님 "언제나 실시간으로 … 각 계정의 연산력으로 뭘 하는지"): 서버 실행기(`core/runner/runner.py` `wr_beat`)가 작업 시작·끝마다 자료 폴더 `workroom/now/<작업>.json`을 바로 남기고, `GET /api/workroom/state`가 물을 때마다 그것을 계정 캐릭터에 얹는다(작업→계정 표는 `core/workroom/order_api.py` RULES·LABEL). 화면은 8초마다 받는다. 계정마다 '마지막 소식 ○분 전'을 그대로 보여 준다.
- 모든 계정 실시간(12/18): ① 서버 실행기 작업(GPT·제미나이·그록·뮤즈·명령 전달) — runner `wr_beat` ② 연합 장부 '대화' 탭에 쓴 줄(듀엣 A·B, 클로드 A·B, 피클, Dot, Vooy …) — union-relay가 2분마다 `workroom/now/say-<계정>.json`(종류 칸 시작·진행→일하는 중, 끝남→방금 끝냄, 막힘→답 기다림, 그 밖→회의실) ③ 허브가 있는 세션 — `python3 core/workroom/beat.py <계정> start|doing|done|wait "한 줄" --push`(→ `core/workroom/live/<계정>.json`, 공개라 한 줄만). qa_api는 order_api.py가 바뀌면 스스로 다시 켠다.
- 모든 계정·모든 프로젝트(12/18 석스님 "모든 계정의 모든 프로젝트가 다 보고"): 잠금 없는 `POST https://seoks.app/api/workroom/beat {who, phase: start|doing|done|wait, project, text, kind?, result?}` — 비밀값 없이 curl 한 번. 이름표는 명부 id만, 글 140자, 키 모양 거절, IP당 시간 60번. 자료 폴더 `workroom-beats/beat-<id>-<프로젝트>.json(qa_api 몫 폴더)`에만 두고 화면(잠금 뒤)이 사람·프로젝트 탭·일감 칸·대화에 얹는다. 일감 통로 실패(`*.err.json`)는 끝난 것으로 친다(네온이 실패한 일감으로 몇 시간 '일하는 중'에 남던 탓).
- 배정 다리(12/18 석스님 "뮤즈를 대장으로 정했어.. 알아서 롤을 정해서 일을 맡길 수"): 서버 `workroom-assign`(매분, `core/workroom/assign.py`). 대장이 아스트라·네온·뮤즈·그록이면 '쪼개기' 일감(`wr-<명령id>-lead`)을, 대장 답의 `배정: <이름> — <일>` 줄은 동료에게 나눈다. GPT·제미나이·뮤즈·그록 몫은 지금(기본 private) 비공개 장부 지시서로 신호 수신기에게 넘겨 공개용으로 다듬어 일감 통로에 넣고(석스님이 고르면 `WORKROOM_ROUTE=public`으로 허브 req에 바로), 피클·Dot·Vooy·듀엣·클로드는 연합 텔레그램 방 @이름표로 바로. 듀엣·클로드가 대장이면 연합 장부 대화 탭에 종류 '배정' 줄을 쓰면 같은 길(union-relay → 자료 폴더 `workroom/assign_in/`).

- 방 구성(12/18 석스님 "실제로 내가 주로 하는 일에 대한 방 … 가지도 않는 방 만들어서 의미 없게 보내면 안 됨", 위키 명부·앱 표 기준, 전략실 확인 편지): 대장실·회의실·리서치실(조사실+자료실 합침)·개발실·휴게실·편집실·그림방·우편함(id `post` — 12/19 석스님 "방송실은 갈 일이 없어 보이는데, 우편함으로": 편지·신호·수신기·일감 넘김·인계·공지·답장, 옛 보고 `broadcast`도 여기; 12/18 방송실은 없앰, 학교 일은 편집실)·음악·영상실(노래·수노·영상). 창구·오늘 끝 진열장은 12/19 석스님 결정으로 뺐다 — 일을 끝내면 바로 거실. 대장실은 혼자 결정할 때만, 동료 결과 모으기·동시 세션은 회의실(점검 ②). 방 고르기는 할 일 글로(`order_api.py` BEAT_GUESS, `build_state.py` KIND). 새 방 그림 img/top·room/{post,media}.webp(nano_banana_3, 옛 방송실 그림 참조 — broadcast.webp는 남김). 리서치실은 점검·확인·비교·대조·진단·원인·로그·실측 낱말도 받는다(12/19, 전 319 → 후 495/579건).
- 막힘 띠(12/18 오르카 협의체, 원본 `core/council/ORCA-2026-12-18.md`): 지도 맨 위에 답 기다림 캐릭터 + 멈춤 의심 일감을 한 줄씩(석스님 손 = 보라, 시스템 막힘 = 빨강, 없으면 초록 '막힌 것 없음'). 숫자 카드 '막힘'은 이 줄 수에서만 센다. 원천은 `build_state.py` — 일감 시한+10분이면 멈춤 의심, `core/fresh/ready-<오늘>.json` bad·missing → 그 구성원 wait(why 칸), 그록봇 판·뮤즈 4시간 무소식. why가 있는 wait는 화면에서 저절로 휴게실로 보내지 않는다.
- **집 house-1(12/19 23시부터 라이브, 아스트라 공간 확정 명세)**: 지도 = 1층 전원주택 + 마당. 좌표 정본은 `house1/house.json` 하나(방·문 11·창 16·자리 55·가구·길), `house1/house.js` 길·문·창빛·조명, `house1/sky.js` 원주 해·달, 그림 `img/house1/whole.webp`(도면과 1px 안, 문짝·빛은 그림에 없고 wr.js가 얹음). 가구·자리를 옮기려면 house.json을 고치고 그림도 같은 좌표로 다시 — 그림에 맞춰 길을 옮기지 않는다. 시험 꼬리: `?T=2026-12-20T21:00`(그 시각부터) · `&rate=1440`(하루를 1분에) · `&wx=rain|snow|cloud|clear` · `&lamp=1`. 고친 뒤 검수 `node core/b/results/20261220/workroom-house3/check.js 100`(떠 있음·벽 통과·닫힌 문·순간 이동 모두 0이어야), 사진 `shots.js`, 녹화 `record.js`. 미리 보기 `/workroom/house1/`(좌표 겹침 `?grid`)는 도면 확인용으로 남김.
- (옛 집 — 12/19 23시 house-1로 바뀌어 지금은 쓰지 않음, 되돌릴 때만) 걷기 도면(12/19 석스님 "도면을 잘 그려서 정해진 길로 … 기물 위를 통과하지 말고 … 갑자기 사라지지 말고"): `walkmap.json`(바닥·막힌 기물·문 안밖 점, 지도 좌표) → `walk.js`(4px 격자 A* + 시야 줄이기) → wr.js `walkRoute()`. 현관으로 나가는 친구는 문턱까지 걸어간 뒤에만 스르륵, 끝난 분신은 본체 곁으로 걸어가 합쳐짐. 검사 `node core/b/results/20261220/workroom-walk/walkcheck.js`(기물·벽 통과 0이어야). 가구를 옮기거나 자리를 더하면 walkmap.json도 같이.
- **하늘과 방향(12/20 05:4x 석스님 "해·달도 실제 같이, 높이감도 … 전구처럼 수평으로 돌면 이상함", "달도 날짜에 맞춰 상현·하현·보름·그믐")**: 화면 **위쪽 = 남쪽, 왼쪽 = 동, 오른쪽 = 서**(wr.js `TOP = 180`). 남쪽 하늘을 보며 집을 내려다보는 시점이라 해·달이 산 위에 실제 방위·고도대로 뜨고 그림자는 아래(북)로 떨어진다. 위쪽을 북으로 두면 해가 화면 뒤에 있어 하늘에 띄울 수 없음. 모두 코드(`house1/sky.js` 원주 계산 — 모델 호출 0). 달은 사진 `img/house1/moon.webp`에 그날 위상을 가림판으로. house.json의 N·S 이름은 그림 기준(N = 화면 위)이라 그대로 둠. 들 `lawn.webp`.
- **자연광은 식 하나(12/20 07시 석스님 "흐리면 자연광 광량 알아서 조절 … 다 코드화, 그때그때 말하게 하지 말고, 날씨 자동 연동")**: `house1/light.js` `DAYLIGHT.model()`이 해 고도·실효 운량(낮은 구름 100·중간 80·높은 구름 35%)·비/눈/안개 세기(+일사량 예보)로 직사광 D·광량 T·덮개 veil·실내등 lamp를 낸다. 햇살·그림자·마당·산·하늘·캐릭터·방 불이 모두 이 값만 쓴다 — **날씨 종류별로 화면을 따로 고치지 말고 이 식을 고친다**. 날씨는 12시간 시간표로 받아 시간 사이를 이어 읽고, 바뀌면 20여 초에 걸쳐 서서히, 10분마다·화면에 돌아올 때·인터넷이 붙을 때 새로 받음, 실패하면 2분 뒤 다시(그동안 저장해 둔 시간표, 6시간까지). 검사 `node workroom/house1/light.test.js`(흐릴수록 어두움·끊김 없음), `core/b/results/20261220/workroom-house3/weather-link.js`(연동·끊김). 시험 꼬리 `&cv=<구름 %>`.
- **'지금 목표' 자동(12/20 07:2x 석스님 "리셋되는 거 맞는지, 예전 거 다 한 게 남아 있는지")**: 목표 줄은 goals.json의 낱말(match)에 맞는 일이 실제로 있을 때만 보인다(wr.js `goalLive()` — 움직이는 친구 + 프로젝트 칸 진행 줄 6시간). 다 끝나면 ✓ 마무리로 10분, 그 뒤 사라짐. 새 일이 시작되면 다시. 예전에는 사람이 done을 적어야 해서 6개가 안 지워졌음. 검사 `core/b/results/20261220/workroom-house3/goals-check.js`.
- **목표 도형 = 이름표 도형(12/20 07:2x 석스님 "새 목표의 도형과 실제 일하는 애의 도형이 동일하게 … 헛돌지 않게")**: 윗줄과 이름표는 `goals.js` `board()`가 낸 **같은 목표 하나**를 함께 그린다(wr.js `syncGoals()`, 1.5초). 도형·색을 다른 곳에서 고르거나 적지 않는다. 목표 정하기 순서: 보고 줄의 `goal`(beat.py `--goal`, curl `"goal"`) → goals.json 낱말 → 프로젝트 이름으로 새 목표가 저절로 → 그 밖의 일 ○. 도형은 안 겹치고 떠 있는 동안 안 바뀐다. goals.json은 서버 상태(`build_state.py` goals)에 실려 배포를 안 기다린다. 새 큰 목표 등록 `core/workroom/goal.py add`. 검사 `node workroom/goals.test.js`(무작위 3,000판) + `goals-check.js`(실제 화면).
- **배포 전에 새 파일 주소를 열어 보지 않는다(12/20)**: seoks.app은 없는 주소에 가판대 HTML을 200으로 주고 js 주소는 4시간 기억한다 — 새 `x.js?v=1`을 배포 전에 열면 그 번호가 HTML로 굳을 수 있다. 열어 봤으면 `?v=`를 올린다. 배포 확인은 index.html의 꼬리표로만.
- **햇살·그림자(12/20 07시 석스님 "그에 따라 그림자의 위치, 해 들어오는 방향이 달라져야")**: 층 순서 shade(집·나무 그림자) → ov(밤·실내 그늘) → pool(햇빛 닿은 바닥·가구 윗면·볕 드는 마당, color-dodge) → beam(창에서 비껴 드는 햇살 기둥, screen). 모두 `HE.pools()`·`shadowVec()`의 실제 방위·고도 하나로 그린다. 해가 실제 능선(`RIDGE`) 뒤에 있거나 구름이 두꺼우면 직사광 없음. 발코니 쪽은 북향이라 거실에는 직사광이 안 든다.
- **원주 풍경·날씨(12/20 06시 석스님 "치악산 풍경 제대로 … 집이 화면 1/2보다 크게, 하늘 조금 작게", "실제 원주 반곡관설동 날씨")**: 먼 산 `img/house1/chiak.webp` = 반곡관설동(37.3235, 127.9835)에서 본 실제 능선(SRTM 고도 → `art/skyline.py`·`terrain.py`, 방위 44~316°)에 실사를 입힌 것(`art/chiak.py`). 산·해·달이 같은 눈금(`skyPos`: 앙각 (e/78)^.62)이라 해가 실제 능선 뒤에서 떠오른다 — 눈금을 바꾸면 wr.css `--mh`의 .3447도 같이. 날씨는 10분마다 Open-Meteo(기상청 모델 → 통합) → 막히면 MET Norway, 열쇠 없음. `weather()`가 비·눈·안개·뇌우, 세기, 운량, 쌓인 눈을 내고 `fxTick()`이 비·눈을 그린다(집 안에는 안 내림). 쌓인 눈은 `whole-snow.webp`(`art/snow.py`, 집 안 투명). 시험 `&wx=rain|heavy|storm|snow|blizzard|cloud|fog|clear`·`&sd=<적설 cm>`. 하늘에는 글자·해길 선·방위 표시를 두지 않는다(12/20 06:4x 석스님 "글자로 안 써도 됨, 그냥 자연스럽게"). 화면 크기는 wr.js `VIEW0` + wr.css `.mapbox` 비율을 같이.
