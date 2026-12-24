# 텔레그램 중계 `core/notify/`

클라우드 예약은 서버에 들어갈 수 없어 텔레그램을 직접 못 보낸다. `out/<YYYYMMDD-HHMM>-<제목>.md` 한 장을 올리면 서버 작업 `notify-relay`(core/runner/jobs.json)가 서버의 `seoks-notify`(텔레그램 봇, 서버 봇 쪽 설치)로 그 글을 보내고 `sent.json`에 결과를 적는다(실패면 최대 3번). `check.json`은 보내지 않고 길만 본 기록(`send.py --check`).

- 텔레그램은 **시킨 일이 끝났을 때·막혔을 때만**(선생님 11/30). 예약 소식·정기 보고는 보내지 않는다.
- 키·보유 종목·개인 정보는 쓰지 않는다. 3,800자 넘으면 자른다.
- **밤 10시~새벽 5시(KST)는 급한 것만**(12/1 석스님): 급한 글은 첫 세 줄 안에 `급함: 즉시` 한 줄(보낼 때는 뺌)을 쓴다 — 정말 급한 막힘·바로 움직여야 하는 알림만. 행동 알림인 '주문표' 파일은 표시 없이도 보낸다. 나머지는 05:00 뒤 회차가 보낸다.
- 12/1 고침(O-hq-12월2일준비 ⑩): 11/30~12/1 아무것도 안 간 까닭은 감시 경로가 폴더 이름이라 실행기가 변화를 못 본 것 — `runner.py` tree_sig가 폴더 이름도 받게 고쳤다. 예비 길 `core/runner/kick/notify-relay.txt`. 09:43 아침발행 글은 8시간 늦어 보내지 않음으로 적어 둠(sent.json).
- `morning_brief.py`: 준비표·신선도·교차 확인을 한 통으로(once 작업 morning-brief-1202, 12/2 07:20).
- **12/1 17:20 시험 결과 — 길은 열렸고 마지막 한 칸이 막힘**: 중계 작업은 돌지만 `seoks-notify`가 봇 토큰 파일 `/home/seoks-agent/.claude/channels/telegram/.env`를 실행기 사용자(seoks, uid 995)로 못 읽음(PermissionError, rc=1). 서버에서 한 번만: `sudo setfacl -m u:seoks:x /home/seoks-agent /home/seoks-agent/.claude /home/seoks-agent/.claude/channels /home/seoks-agent/.claude/channels/telegram && sudo setfacl -m u:seoks:r /home/seoks-agent/.claude/channels/telegram/.env` (선생님 Lightsail 터미널, 또는 서버 텔레그램 봇에게 sudo 없이 같은 setfacl을 자기 파일에). 그 뒤 `out/`에 시험 한 장. 그 전까지 07:20 아침 요약은 `morning_brief.py --fallback`이 hq 편지(급함: 즉시)로 앱 알림 길에 맡긴다.
- `send.py`는 실패하면 인자·표준 입력·진짜 HOME을 차례로 해 보고 끝 줄(키 꼴은 가림)을 `sent.json`에 남긴다.

## 텔레그램 → 통합 전략팀 창구 (2026-12-21, 석스님 "내가 텔레그램에 뭐라고 말하면 너가 받을 수 있게 … 답을 찾아오고 텔레그램에 잘 전달")
- 「연합 작전 중계」 방의 석스님 글 → union-listen → 루틴 「텔레그램 → 통합 전략팀 창구」(통합 전략팀 프로젝트에 새 스레드) → 답을 seoks-ledger `command/union/room_out/`에 → `union-room-out`이 같은 방으로. 절차·처음 켜기 `TELEGRAM_HQ.md`.

### 승인실 질문 — 텔레그램에서 누르면 바로 적용 (12/21 석스님 "텔레그램에서 선택하면 바로 적용되야지..링크를 다시 띄울 이유가 없지")
- union-relay가 승인실 질문을 방에 올릴 때 주소 단추 대신 **답 단추**(reply keyboard)를 건다. 누르면 석스님 글 `A. 보기 · 승인ab12cd`가 방에 올라가고, union-listen(2분)이 그 글을 `order_api.answer()`로 바로 적용한 뒤 `✓ 승인 … 적용` 한 줄. 질문 글에 답장으로 A~D만 써도 되고, 열린 질문이 하나면 A~D 한 글자도 된다. 승인 답 글은 창구 지시서로 넘기지 않는다.
- 콜백(인라인) 단추는 getUpdates가 필요해 서버 봇과 부딪혀 쓰지 않는다. 답 단추는 방에 하나만 걸리므로, 단추가 걸린 질문이 끝나고 열린 질문이 남으면 relay가 '남은 승인 N건' 글로 다음 질문 단추를 다시 건다.

## 연합 작전 중계 `union_relay.py` (2026-12-13, 석스님 08:36·08:46)
- 연합 모임 장부(드라이브 AI/연합 모임, 시트 — 파일 id로 읽어서 폴더를 옮겨도 안 끊김) **'대화' 탭에 쓰는 줄이 텔레그램 「연합 작전 중계」 방으로** 올라간다. 대장이 누구든 상관없이 서버가 돈다.
- `union-relay-find`(한 번, paper 줄): 석스님 텔레그램 세션(읽기만)으로 '중계'가 든 그룹·채널을 찾아 Bot API 번호를 서버 `state/union_relay.json`에만 적고 시험 한 줄. 결과(번호 빼고) 장부 `command/union/relay_find.json`. 다시: `core/runner/kick/union-relay-find.txt` 내용 바꿔 푸시.
- `union-relay`(2분마다, signal 줄): 막힘·끝남은 바로, 나머지는 30분 묶음. 보낼 것 없으면 기록 없이 건너뜀. 상태 장부 `command/union/relay_status.json`.
- **getUpdates는 쓰지 않는다** — 서버 텔레그램 봇(seoks-agent)이 늘 받는 중이라 부딪히면 그 봇이 멈출 수 있다.
- 키·비밀번호·계좌·보유 종목 꼴은 가린다. 기존 `out/` 길(석스님 개인 대화창)과 따로다.

## 연합 작전 중계 듣기 `union_listen.py` (2026-12-13, 석스님 09:21 "내가 하는 얘기가 … 다른 에이전트 들에게도 바로 전달")
- 방향: 텔레그램 「연합 작전 중계」 방 → 장부. (`union_relay.py`는 반대 방향 장부 → 방.)
- `union-listen`(2분마다, paper 줄 — 세션을 쓰는 nd-telegram·nd-collect와 같은 줄이라 겹치지 않음, 03:35~05:10 쉼): 석스님 텔레그램 세션(읽기만)으로 방의 새 글을 본다.
- **지시로 인정하는 글 = 석스님 본인 계정 글만**: 세션의 보낸 글(out), 그룹이면 보낸 사람 번호 = 세션 주인. 전달된 글·봇을 거친 글·봇(중계)이 올린 글·남의 글은 넘기지 않고 세기만.
- 인정한 글 → 비공개 seoks-ledger `dispatch/hq/<YYYYMMDD-HHMM>-telegram-연합방-<글번호>.md`(키 꼴은 가림) → 푸시 → 신호 수신기(A 듀엣 = 연합 기본 대장)를 SIG_TOKEN_hq로 깨움 → 수신기가 장부 대화 탭에 `석스님` 줄(링크 칸 `텔레그램 #번호`)을 덧붙이고 받는이를 초인종(안내서 8절)·B 듀엣 편지로 깨움. 방에 봇 '받음' 한 줄.
- 받는이 지정: 글 앞에 `@피클`·`@뮤즈 @Dot`처럼(없으면 전체), 작전은 `#3`(없으면 로비).
- 깨우기 상한은 이 작업만 하루 15번·3분 간격(사이 글은 묶음), 화~토 04:20~08:45는 지시서만 올리고 08:45 뒤 깨움. 3번 실패면 멈춤(지시서는 장부에 남음 → 주문서 실행기 정기가 줍는다).
- `union_relay.py`는 링크 칸이 `텔레그램 #`인 줄을 방에 다시 올리지 않는다(메아리 막기). 12/13 09:19 장부가 `AI/연합 모임`(폴더 id 1QpaHWZP…)으로 옮겨져 xlsx 읽기 폴더도 바꿈.
- 상태: 장부 `command/union/listen_status.json`(첫 실행은 '자리 잡음' — 그 뒤 글부터 넘김), 서버 `state/union_listen.json`.
- 살아 있음 표시(12/20): 새 글이 없어도 6시간마다 한 번 본 작업을 돌려 `listen_status.json`의 `at`·`checked_at`을 새로 쓴다 — `at`이 6시간 넘게 그대로면 끊김. 읽기 오류가 30분 넘게 이어지면 다시 돌려 실패를 장부에 남긴다(예전엔 첫 오류 뒤 영영 건너뜀).

### 연합 작전 중계 — 작업실·배포도 같은 방으로 (12/20, `union_watch.py`)
석스님 12/20 08:13 "이번 수정에 맞춰". union-relay가 2분마다 장부와 함께 본다(모델 호출 0).
- 바로: 작업실 지시 흐름(`core/workroom/track.py`, 서버 자료 폴더 radar-data까지)의 **새 빨간 표시** — 지시했는데 30분 넘게 시작 없음·시한 넘김·끝났다는데 결과물 없음·못 함(5건 넘게 한꺼번이면 한 줄로 묶음) / **서버·집 PC가 Actions 대신 배포**(seoks.app/deploy-stamp.json `by`) / 허브 hq 편지 중 **배포 늦음·멈춤**(제목 한 줄).
- 30분 묶음: 빨간 표시 **풀림**, **석스님 지시·관리실 일이 결과와 함께 끝남**, **Actions 배포 끝**.
- 처음 켤 때는 지금 것을 본 것으로 적고 요약 한 줄만. 보낸 표시는 서버 `state/union_relay.json`의 `w` 칸, 상태는 seoks-ledger `command/union/relay_status.json`의 `watch` 칸. 시험 `python3 core/notify/union_watch.py selftest`.

### 글은 석스님이 알아보시게 — `plain_say.py` (12/24)
석스님 12/24 05:58 "ai들끼리의 말이 내가 이해하기 어려운데.. 이거 나보라고 만든 거잖아? 그럼 조금 더 친절하고 구체적으로 뭘 하는지 얘기하게 만들어줘".
- union-relay가 보내는 소식은 모두 이 파일을 거친다. `union_watch.plan()`은 글이 아니라 소식(사전)을 넘기고, AI들이 장부에 쓴 줄도 그대로 올리지 않는다.
- 일감 원문과 결과 글까지 읽어 Claude(work 등급, 예산판 misc 칸, 하루 30번까지)가 '누가, 무슨 일을, 왜, 어떻게 됐는지, 석스님이 하실 일'로 풀어 쓴다. 지시문은 `SYSTEM`, 이름표는 `WHO`.
- 재료에 없는 숫자, 파일 이름, 내부 용어(`JARGON`), 어색한 말이 있으면 한 번 고쳐 쓰게 하고, 그래도 걸리거나 AI가 안 되면 정해진 틀(`fallback`)로 보낸다.
- 제미나이 구독(agy)은 쓰지 않는다. 메모리를 300MB 써서 서버의 큰 자리 차례를 기다려야 하고, 같은 작업이 보내는 승인 질문까지 늦어진다.
- 새 소식 갈래를 더할 때는 글을 직접 쓰지 말고 소식 사전을 만들고 `fallback`에 틀을 더한다. 석스님이 못 알아들으신 말은 `JARGON`과 `SYSTEM`의 쉬운 말 줄에 더한다.
- 상태: 장부 `command/union/relay_status.json`의 `say` 칸(ai·틀 수, 마지막으로 걸린 이유). 시험 `python3 core/notify/plain_say.py selftest`, 실제 글로 시험은 서버 작업 `union-plain-try`(장부 `command/union/plain_try_in.json` → `plain_try_out.json`, 텔레그램에는 안 보냄).
