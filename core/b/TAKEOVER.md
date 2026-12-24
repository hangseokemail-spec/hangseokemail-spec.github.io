# 계정 A로 이어받기 — 계정 B 앱 인수 장부 (2026-11-30 처음 만듦)

선생님 결정(2026-11-30 08:53): "계정 A가 끝까지 남는다. 계정 B에서 하던 작업은 어딘가에 모아서, 계정 A 새 프로젝트에서 '이거 시작해' 하면 즉시 이어서 시작할 수 있게 저장소·로직·지침을 미리 세팅해 둬."
관리 규칙은 `core/b/README.md`, 인수 카드 스킬 원본은 `core/b/skills/seoks-handover/SKILL.md`, 게임 만드는 법은 `core/b/GAME_PLAYBOOK.md`.

## 1. 앱 표
게임의 지금 상태는 `core/game/README.md` 4·5절이 최신이다(12/24부터 게임 개발팀이 관리). 게임 인수카드 편지는 `core/signal/game/inbox/`로.

'인수카드' 편지(`core/signal/hq/inbox/<YYYYMMDD-HHMM>-<id>-인수카드.md`)가 오면 지휘 본부가 이 표만 고친다. 키·비밀번호·아이 이름·학교는 쓰지 않는다.

| 앱 | id | 저장소 | 인수 카드 | 상태(마지막 갱신) | B에만 있는 것(복사 여부) |
|---|---|---|---|---|---|
| 구구탑 | gugutop | hangseokemail-spec/gugutop(비공개) | gugutop/HANDOVER.md | 아직 없음 — 11/30 첫판 부탁 편지 | 모름 — 첫판 때 지침·예약·스킬 복사 |
| 블록팡 | blockpang | **없음**(선생님이 만들면 본부가 채움) | 편지 20261130-0933(done/)에 첫판 원문 | 저장소 기다림(11/30, v2.2.1) | 저장소 생기면 docs/로 |
| 칠교 놀이 섬 | chilgyo | **없음**(선생님 몫) | 임시로 칠교 프로젝트 문서 맨 위 | 저장소 기다림(12/5 v2.9 운영 중 — 서버 /opt/chilgyo가 사실상 원본) | 저장소 생기면 docs/로 |
| 헌터 필드 | city-monster | 허브 `city-monster/`(전용 저장소 없음 — 서버가 10분마다 rsync) | city-monster/HANDOVER.md | **있음**(12/5 v4.6.1까지, 점수판 서버 /opt/city-monster/app 포함) | 모름 — 이어받을 때 확인 |
| 비트 팡팡 | beat | hangseokemail-spec/beat(비공개, 12/4 05:02 생김) | beat/HANDOVER.md·FEEDBACK.md·HQ_NOTES.md | **있음**(12/5 v2.0 서버 반영, 지금 v2.1) | 모름 — 이어받을 때 확인 |
| 결·모둠결 | gyeol | hangseokemail-spec/gyeol(공개) | gyeol/HANDOVER.md·FEEDBACK.md·docs/(프로젝트 문서 사본) | **있음**(12/5 처음 만듦 — 결 3.9·모둠결 2.4.3, AI 중계 서버 server/ai-relay) | docs/에 프로젝트 문서 사본 있음. 프로젝트 지침 맨 위 관리 문단은 선생님 몫(12/4 편지) |
| 팔도유람 마블 | paldo | **없음**(선생님 몫) | — | 저장소 기다림(11/30) | 저장소 생기면 docs/로 |
| 명화 탐정 | art | hangseokemail-spec/art(비공개) | art/HANDOVER.md | **있음**(11/30 09:30, v1.4 운영 중, 하다 만 일 없음) | 프로젝트 지침 → docs/b-project-instructions.md 복사됨 |
| 몽글시티 | mongle | hangseokemail-spec/mongle(비공개) | mongle/HANDOVER.md | **있음**(12/3 17:53 배포 기록까지, v0.1.5 운영 시작) | 모름 — 이어받을 때 확인 |
| 오목 별빛 대모험 | omok | hangseokemail-spec/omok | omok/HANDOVER.md | 아직 없음 — 11/30 첫판 부탁 편지 | 모름 — 첫판 때 복사 |
| 데스크 마스코트 | deskmascot | hangseokemail-spec/deskmascot(비공개) | deskmascot/HANDOVER.md | **있음**(11/30 09:45, v1.9 소스, 임시 카드 틀) | CLAUDE.md에 지침, 스킬 seoks-handover는 B에 있음(12/22 확인) |
| **탐구 슈퍼앱** | inquiry | hangseokemail-spec/inquiry(비공개, 12/1 15:36 전략실이 만듦 — 비어 있음, B가 코드·HANDOVER.md 올림) | B 대화가 인수 카드를 `core/signal/hq/inbox/<시각>-inquiry-인수카드.md`로 | **A로 인수 예정**(12/1 선생님 "계정 A로 넘겨 빨리 완성") — 인수 카드 기다림 | 지침·스킬·자료 전부 — 카드 때 목록 |

## 2. 이어받는 순서 (계정 A에서)
1. 계정 A에 새 claude.ai 프로젝트를 만든다(앱 하나에 하나).
2. 지침 칸에 아래 '시작 지침 틀'을 넣는다.
3. 첫 말 "이어서 시작해" → 그 대화가 `add_repo`(push)로 앱 저장소를 붙이고 CLAUDE.md → HANDOVER.md → 본부 편지(`core/signal/<id>/inbox/`+`done/`, HQ_NOTES.md의 '마지막으로 읽은 본부 편지' 뒤) 순서로 읽은 뒤 HANDOVER.md '바로 다음 할 일'부터 한다.
4. HANDOVER.md 'B에만 있는 것'(예약·루틴·스킬)을 계정 A에 다시 만든다 — 예약은 지휘 본부 규칙 4번대로 지휘 본부가 만든다.
5. `core/b/README.md` 3절과 `core/signal/routes.json` 그 앱 줄에 "A로 이전 <날짜>", 이 표의 상태 칸도.

## 3. 시작 지침 틀
```
이 프로젝트는 <앱 이름>(id <id>)이다. 규칙 원본은 깃허브 hangseokemail-spec/<id> 의 CLAUDE.md 와 HANDOVER.md, 관리 규칙은 hangseokemail-spec/hangseokemail-spec.github.io 의 core/b/README.md 다(게임이면 core/b/GAME_PLAYBOOK.md 도). 대화를 시작하면 이 순서로 끝까지 읽고 HANDOVER.md의 '바로 다음 할 일'부터 이어서 한다. 작업을 멈출 때마다 HANDOVER.md를 갱신한다. 한국어로만 쓴다.
```

## 4. 저장소가 없는 앱
- 지휘 본부 예약·실행기는 새 저장소를 만들 수 없다(11/30 확인 — 깃허브 앱이 새 저장소에 닿지 않음). 선생님이 github.com/new에서 `<id>`(비공개)를 만들고 Claude 깃허브 앱 설치 대상에 넣으면, 본부가 '열림' 편지를 보내고 이 표·README 3절에 저장소 이름을 더한다.
- 그 전에는 B 대화가 인수 카드를 그 프로젝트 문서 맨 위나 허브 편지(`core/signal/hq/inbox/…-인수카드.md`)에 둔다.
