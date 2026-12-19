# AI 작업실 (core/workroom)

화면 seoks.app/workroom/ · 상태는 서버 `workroom-state`가 `build_state.py`로 2분마다, 잠금 뒤 `GET /api/workroom/state`는 `order_api.py overlay`가 그 위에 바로 보낸 한 줄을 얹는다.

## 한 줄 남기기
- 기본: `curl -s -X POST https://seoks.app/api/workroom/beat -H 'content-type: application/json' -d '{"who":"ca","phase":"start","project":"P","text":"할 일","model":"<모델 id>","sid":"<세션 8자>"}'`
- **curl이 403/연결 거부면 허브 길 `beat.py ... --sid ... --push`**(claude.ai 클라우드 세션은 프록시 허용 목록에 seoks.app이 없음 — 12/19 실측): `python3 core/workroom/beat.py <id> start|doing|done|wait "할 일" --project P --model <모델 id> --sid <세션 끝 8자> --push`
- `--sid`를 주면 `live/<id>-<sid>.json`(세션마다 파일 하나 — 같은 sid는 한 줄로 갈음). 없으면 옛 `live/<id>.json`(계정당 하나, 그대로 읽힘).
- 서버 beat API와 같은 규칙: 사람 칸은 sid마다 분신(대표 하나 + `also`), done이면 바로 거실(창구 없음 — 12/19 석스님 "오늘 끝·입구 창구는 뺌").
- 자세한 쓰는 법은 스킬 `core/skills/seoks-workroom-beat/SKILL.md`. 공개 저장소라 할 일 한 줄만 — 키·비밀번호·보유 종목·가족 내용 금지.
