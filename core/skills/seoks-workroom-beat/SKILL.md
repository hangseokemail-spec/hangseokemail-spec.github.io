---
name: "seoks-workroom-beat"
description: "석스님의 어느 계정·프로젝트·대화·예약이든 일을 시작할 때 맨 먼저, 끝낼 때, 막혔을 때 AI 작업실(seoks.app/workroom) 화면에 한 줄을 남길 때 사용 — 예약 지시문을 쓸 때도."
---

# AI 작업실 한 줄

석스님 결정(2026-12-18): "언제나 실시간으로, 각 계정의 연산력으로 뭘 하고 있는지 보는 게 포인트." 12/19 06:42 석스님: "너가 관리하는 모든 곳에 … 시각적으로 전체를 모니터링" · "이 계정 전체도.. 앞으로 동일하게 모니터링 할 수 있게". 그래서 석스님 일을 하는 **모든 대화·예약·실행**은 일을 시작할 때(첫 도구 호출로), 큰 단계가 바뀔 때, 끝날 때, 막혔을 때 한 줄씩 남긴다. 묻지 않고 조용히 남기며, 보고에 따로 적지 않는다.

## 모델 이름은 꼭 넣는다 (12/19 석스님)
- 석스님: "오퍼스 A, 페이블 B … 동시에 여럿이면 오퍼스 A1, A2" · "모르면 직접 커밋해서 밝혀 — 시키면 다 하는 AI들인데 뭐가 안 돼요 할 이유가 없다".
- 모든 줄(start·doing·done·wait)에 `"model":"<지금 내 모델 id>"`와 `"sid":"<이 세션을 가리키는 짧은 글자 8자>"`를 넣는다. 모델 id는 스스로 안다(시스템 안내의 model ID, 예 claude-opus-5-5·claude-fable-5-2·claude-sonnet-5-5). 화면은 이걸로 '오퍼스 A1·페이블 B'처럼 부르고, 같은 프로젝트라도 세션마다 따로 분신을 세운다.
- sid는 한 세션 안에서 늘 같게 쓴다(세션 주소 끝 8자 등). 자동 고리만 깔린 세션도 첫 손 보고 한 번에 model을 넣으면 서버가 그 세션 줄에 붙인다.
- 허브에 커밋하는 세션은 커밋 꼬리 Co-Authored-By의 모델 이름으로도 잡힌다 — 꼬리를 지우지 않는다.
- 모르는 칸이 있으면 '모름'으로 비우지 말고 스스로 알아내 적는다. 이 규칙을 예약 지시문의 작업실 한 줄에도 그대로 넣는다.

## 계정 id
lead(대장 듀엣 A) · ca(클로드 A) · bd(듀엣 B) · cb(클로드 B) · astra(GPT) · gem(제미나이) · muse · pickle · grok · dot · vooy
- 지금 대화가 어느 계정인지 모르면 계정 A의 Claude Code는 ca, 계정 B는 cb로 쓴다.

## 자동 고리 — 깔렸는지 먼저 본다
- `test -f ~/.claude/workroom-hook.py && echo 고리있음` — 있으면 요청 시작·5분마다·끝이 저절로 간다(core/workroom/hook.py). 이때도 프로젝트 이름은 한 번 적는다: `echo "프로젝트 이름" > /tmp/workroom-project`. 손 보고와 같은 프로젝트면 서버가 한 줄로 합친다.
- **없으면(12/19 계정 A 채팅에서 확인 — 아직 안 깔림) 아래 손 보고가 필수다.** 깔리는 길은 claude.ai 클라우드 환경 설정 스크립트 두 줄 + 환경 변수 WORKROOM_WHO(A=ca, B=cb)(core/workroom/hook_setup.sh 맨 위) — 석스님 손이 한 번 필요하니, 전략실 대화가 아니면 직접 부탁하지 말고 hq에 알린다.

## 예약(스케줄)도 같다
- 예약 지시문을 새로 쓰거나 고칠 때는 맨 앞에 넣는다: "시작하면 맨 먼저 작업실에 start 한 줄(project=<이 예약이 속한 프로젝트>, text=<예약 이름>), 끝나면 done 한 줄(결과 한 줄), 막히면 wait — curl 한 번, 실패해도 일은 계속."
- 서버 실행기 작업·GPT·제미나이·그록·뮤즈 일감은 실행기(runner wr_beat)와 연합 장부 relay가 이미 자동으로 올린다 — 따로 넣지 않는다.

## 남기는 길 (되는 것 하나)
0. **가장 먼저 — curl 한 번(비밀값 없음, 허브 없어도 됨)**:
   ```
   curl -s -X POST https://seoks.app/api/workroom/beat -H 'content-type: application/json' \
     -d '{"who":"ca","phase":"start","project":"프로젝트 이름","text":"할 일 한 줄","kind":"code","model":"claude-opus-5-5","sid":"세션8자"}'
   ```
   phase: start · doing · done · wait. `{"ok": true}`면 끝. **셸이 없는 채팅 세션(수노·드라이브 MCP 등)**은 웹 열기로 같은 일: `https://seoks.app/api/workroom/beat?who=ca&phase=start&project=<프로젝트>&text=<할 일>&model=<모델 id>&sid=<세션8자>`. project는 지금 claude.ai 프로젝트 이름 그대로. 끝나면 꼭 done(그래야 캐릭터가 바로 휴게실로 감). 네트워크가 seoks.app을 막으면 아래 1번.
   **curl이 403(claude.ai 클라우드 세션 — 프록시 허용 목록에 seoks.app 없음)이나 연결 거부면 허브 길**: `python3 core/workroom/beat.py <id> <phase> "할 일 한 줄" --project P --model <모델 id> --sid <세션 끝 8자> --push` — sid를 주면 `live/<id>-<sid>.json`에 써서 같은 계정 동시 세션이 서로 덮어쓰지 않고 분신(A1·A2)으로 잡힌다(12/19).
1. **허브 클론이 있으면**(hangseokemail-spec/hangseokemail-spec.github.io):
   ```
   python3 core/workroom/beat.py <id> start "할 일 한 줄" --project "프로젝트 이름" --kind code --model <모델 id> --sid <세션 끝 8자> --push
   python3 core/workroom/beat.py <id> doing "지금 하는 단계" --push
   python3 core/workroom/beat.py <id> done "끝낸 일 한 줄" --result "결과 한 줄" --push
   python3 core/workroom/beat.py <id> wait "막힌 까닭" --push
   ```
   kind: code(개발실) · research(찾기·검색·리포트 읽기, 리서치실) · write · school(개발실 책상) · art(그림방) · archive(리서치실) · meet(협의체·회의, 회의실) · media(노래·영상) · broadcast(모든 계정 전달·공지, 방송실). 답을 기다리면 phase wait — 대기실(보통 ⏳, 석스님 손이 필요하면 글에 '석스님'을 넣어 💢). 비우면 할 일 글로 서버가 방을 고른다. beat.py에도 --model.
2. **허브가 없으면**: 연합 모임 장부(구글 시트) '대화' 탭에 한 줄. 보낸이 칸은 이름표 그대로(A 듀엣·B 듀엣·클로드 A·클로드 B·피클·Dot·Vooy), 종류 칸은 시작·진행·끝남·막힘 중 하나. 서버가 2분마다 읽어 화면에 얹는다.

## 목표 도형 — 윗줄 '지금 목표'와 내 이름표가 같은 도형 (12/20 석스님 "헛돌지 않게")
- 보통은 그냥 두면 된다: 화면이 할 일 글·프로젝트 이름으로 목표를 맞추고, 처음 보는 프로젝트면 새 목표와 새 도형을 저절로 만든다. 그래서 **project에는 진짜 일 이름**을 쓴다('B 실행기'·'Claude'처럼 두루뭉술하면 '그 밖의 일 ○').
- 석스님이 새 목표를 주셨거나 여럿이 나눠 하는 일이면 모두 같은 목표를 적는다: `--goal "새 목표 이름"`(curl은 `"goal":"…"`). 오래갈 큰 목표는 `python3 core/workroom/goal.py add "이름" --match "낱말|낱말" --push`.
- 끝은 따로 적지 않는다 — 일이 끝나면 ✓ 10분 뒤 사라진다.

## 메일·드라이브로 일하는 동료 — 보내는 쪽이 대신 남긴다 (12/19 점검 ③)
- dot·pickle·vooy·muse(드라이브 통로)는 스스로 작업실에 줄을 못 남기고, 서버는 지메일을 못 읽는다. 그래서 **일을 보내는 세션이 그 동료 이름표로 대신 남긴다**: `[지휘:x]`·`[뮤즈깨움]`·`[Vooy깨움]` 메일(또는 드라이브 지시함 문서)을 보낼 때 `start`, `[결과:x]`를 주워 담을 때 `done`, 답 시한이 지나도 없으면 `wait`.
- 한 줄 예시(curl이 되면):
  ```
  curl -s -X POST https://seoks.app/api/workroom/beat -H 'content-type: application/json' \
    -d '{"who":"dot","phase":"start","project":"프로젝트 이름","text":"[지휘:dot] <id> 한 줄","kind":"research","sid":"<id 끝 8자>"}'
  ```
  허브 길: `python3 core/workroom/beat.py dot start "[지휘:dot] <id> 한 줄" --project P --sid <id 끝 8자> --push` → 결과를 주우면 같은 sid로 `done "…" --result "한 줄"`.
- sid는 일감 id 끝 8자로 — 시작과 끝이 같은 줄로 닫힌다. model은 그 동료 쪽 모델을 알면 넣고, 모르면 비운다(보낸 세션의 모델을 넣지 않음).
- 서버 실행기(runner)·연합 장부 relay가 이미 올리는 동료(astra·gem·grok)는 따로 남기지 않는다.

## 남에게 일을 넘길 때 — 받는 쪽 줄도 내가 남긴다 (12/20 석스님 "모든 ai들의 보고 시스템 … 누락되거나 연결이 잘 안되는 곳 즉시 수정")
- Dot·뮤즈·피클·Vooy는 작업실에 스스로 줄을 남기지 않거나 못 남긴다(12/19 Dot은 "석스님 확인 필요"로 거절, 뮤즈는 안전 점검 보류가 잦음). 그래서 **[지휘:<이름>] 메일·seoks-ledger 일감·허브 req 일감·B 일감을 보낸 쪽이** 받는 쪽 이름으로 start 한 줄을 남기고, 결과를 주운 쪽이 done(못 받았으면 wait)을 남긴다.
  `python3 core/workroom/beat.py dot start "<지휘 제목>" --project "<프로젝트>" --by "<나: 클로드 A·B 듀엣 등>" --sid <일감 번호 끝 8자> --push`
  curl이면 `"who":"dot", ... ,"by":"클로드 A","sid":"<일감 번호 끝 8자>"`. 같은 sid로 done을 남기면 그 줄이 닫힌다.
- `--by`(curl은 `"by"`)를 주면 화면에 시킨 동료 자리에서 받는 방까지 넘김 선이 그려지고, 대화 줄에 "(← 누구)"가 붙는다. 내 일을 시킨 동료가 있으면 내 줄에도 넣는다.
- GPT·제미나이 req 일감은 서버 실행기가 이미 올리니 따로 넣지 않는다(req의 `from` 칸만 채운다).
- 듀엣·채팅·즉시 회차처럼 curl이 403인 세션은 허브 길(beat.py --push)로. 허브도 없으면 연합 장부 '대화' 탭.

## 결과 파일을 허브에 못 올릴 때 — 멈추지 말고 다른 길로 (12/20 석스님 "이런 일 생기지 않게")
- 12/20 「토큰 사용 조사」 예약이 집계는 끝냈는데 허브 푸시 권한이 없어 작업실에 '멈춤 의심'으로 남았다. 예약 실행·즉시 회차에는 저장소를 붙이는 도구(add_repo)가 없을 때가 많다.
- 그래서: 푸시가 거부되거나 add_repo가 없으면 **같은 내용을 구글 드라이브 `AI/Seoks App/지시함`(id 1c8vcBm13oaw0Soo6d0RdmUwXunenUdrU)에 문서 `[보고] <일 이름> <YYYY-MM-DD>`로 남기고**, 작업실에는 wait가 아니라 **done**("<일> — 결과는 드라이브 지시함")을 남긴다. 드라이브도 없으면 결과를 채팅 메시지로 보내고 done.
- wait는 결과 자체를 못 만들었을 때만(로그인·권한·한도로 일을 못 함). 결과를 만들었는데 '올릴 곳'만 막힌 것은 막힘이 아니다.
- 비공개 내용(보유·가족·돈)은 원래대로 비공개 장부나 드라이브에만.

## 지킬 것
- 허브는 공개 저장소다. 할 일 한 줄만 쓰고, 키·비밀번호·계좌·보유 종목·비중은 어디에도 쓰지 않는다.
- 모든 계정·모든 프로젝트가 남긴다(12/18 석스님 "모든 계정의 모든 프로젝트가 다 보고"). 소식이 끊기면 화면이 일 30분·답 기다림 60분 뒤 휴게실로 돌린다.
- 한 작업에 시작·끝 두 줄이면 충분하다. 단계 줄은 10분 넘게 걸리는 일에만 남긴다. **끝 줄(done)을 빠뜨리지 않는다** — 빠지면 30분 동안 '일하는 중'으로 잘못 보인다.
- curl이 실패하거나 시간이 걸려도 하던 일을 멈추지 않는다(한 번만 시도).
- 한국어로만 쓴다.

원본: 허브 core/skills/seoks-workroom-beat/SKILL.md(작업실 프로젝트·전략실이 고침). 다른 계정에는 이 폴더를 그 계정 스킬로 올린다.
