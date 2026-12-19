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
