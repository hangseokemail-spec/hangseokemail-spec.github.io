# AI 작업실 (core/workroom)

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
- 화면 `workroom/flow.js`·`flow.css`(오른쪽 판 + 크게 보기). wr.js `renderSide`가 부른다.
- 보기 `python3 core/workroom/track.py`, 시험 `python3 core/workroom/track.py selftest`. 자료 폴더 장부 `workroom-beats/flow-<날짜>.jsonl`, 허브 장부 `flow/<날짜>.jsonl`(merge=union).
- **멈춤 스스로 풀기** `stall.py`(서버 `workroom-stall`, 10분마다, 모델 0): 일감 통로 60분 무결과 → 깨우기 파일, 30분 뒤에도 그대로면 일감 셋까지 API 실행기로(`req.sub`가 있는 동안 run.py·집 PC가 건너뜀 — 겹침 막기. 협의체·검토·교차·비교는 다른 회사 눈이 목적이라 안 넘김) · '결과 못 올림' 줄은 드라이브 지시함 [보고] 문서가 확인되면 끝으로, 없으면 전략실 편지. 시험 `stall.py selftest`.

## 승인실·창작실 (12/21)
- 옛 그림방 자리 = **승인실**: 세션이 `POST /api/workroom/ask`(잠금 없음, IP당 한 시간 60번)로 질문·보기를 올리면 `L/workroom-asks/<id>.json`에 쌓이고, 잠금 뒤 `/api/workroom/state`의 `asks`로 화면에 나감. 화면은 열린 질문마다 서류판 든 분신(kind ask)을 승인실 선 자리(art3~6)에 세움. 누르면 질문·보기(추천 표시) → `POST /api/workroom/answer`(잠금 뒤, 화면의 유일한 쓰기) → 물은 쪽은 `GET /api/workroom/ask?id=`로 받고, 명령 길(orders/in → 지시서)로도 감. 쓰는 법은 스킬 seoks-workroom-beat '승인실'.
- 옛 음악·영상실 = **창작실**(음악·영상·미술): 그림 일(kind art)도 여기 이젤(media6). 그림은 whole.webp·season/*.webp 두 방 자리만 바꿈(원본 조각 core/b/results/20261221/workroom-ask/).

## 첫 화면 '지금'(12/28 20:49 석스님 "실시간으로 알 수 있는 모니터링 도구")
- 주소 `/workroom/now/`(같은 비밀번호). 석스님 답, 막힌 것, 다음 마감이 먼저 보이고 아래에 하는 중, 방금 끝난 일, 금융 앱이 온다. 작업실과 노선도는 그대로 두고 이 화면이 두 곳으로 이어 준다.
- 자료는 `GET /api/workroom/board` 하나. `core/workroom/board.py`가 이미 있는 기록만 합치고 모델은 부르지 않는다. 고치면 `python3 core/workroom/board.py selftest`. 저장하면 서버를 다시 켜지 않아도 새것이 읽힌다.
- '하는 중'은 시작했다는 말이 아니라 마지막 증거(보고 줄, 커밋)의 나이로 정한다. 10분 안 확인됨, 30분 안 조금 전, 2시간 안 모름, 그 뒤에는 뺀다. 그래서 긴 일은 20분에 한 번쯤 `doing` 한 줄을 남겨야 확인됨으로 보인다.
- 금융 앱을 다시 켜는 날은 `core/ops/fin_stop/plan.json`에서 고친다. 켜짐과 멈춤은 `core/runner/jobs.json`에서 저절로 센다.
- 석스님 손이 필요하면 `ask`(보기 있는 질문)로 묻거나 `wait` 글에 '석스님'을 넣어야 맨 앞 칸에 뜬다. 클로드 채팅의 질문 카드는 서버가 읽을 길이 없어 여기에 안 보인다.
