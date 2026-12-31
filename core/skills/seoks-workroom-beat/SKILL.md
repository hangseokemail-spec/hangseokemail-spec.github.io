---
name: "seoks-workroom-beat"
description: "석스님의 어느 계정·프로젝트·대화·예약이든 일을 시작할 때 맨 먼저, 끝낼 때, 막혔을 때 AI 작업실(seoks.app/workroom) 화면에 한 줄을 남길 때, 석스님께 보기 중에서 고르는 결정을 물을 때(승인실) 사용 — 예약 지시문을 쓸 때도."
---

# AI 작업실 한 줄

**「상황실」과 「작업실」은 같은 앱이다**(seoks.app/workroom, 12/29 석스님 "내가 작업실이든 상황실이든 보내라고 하면 그쪽으로 보내라고"). 새 이름이 상황실이고 주소는 그대로다. 이름이 비슷한 프로젝트 「작업실」, 「석스 금융 알고리즘 작업실」을 가리키는 말이 아니다.

> 판 2026-12-29 · 원본: 허브 `core/skills/seoks-workroom-beat/SKILL.md`. 계정에 저장된 사본을 읽고 있다면, 열 수 있을 때 원본(허브 또는 https://seoks.app/core/skills/seoks-workroom-beat/SKILL.md)의 판 날짜를 보고 더 새것이면 그 글을 따른다. 못 열면 이 글대로 한다.

석스님(2026-12-18): "언제나 실시간으로, 각 계정의 연산력으로 뭘 하고 있는지 보는 게 포인트." 석스님 일을 하는 **모든 대화·예약·실행**은 시작할 때(첫 도구 호출로), 끝날 때, 막혔을 때 한 줄씩 남긴다. 10분 넘는 일은 큰 단계마다 doing도. 묻지 않고 조용히, 보고에 따로 적지 않는다.

## 이것만 하면 된다
1. **먼저 curl 한 번**
   ```
   curl -s -m 15 -X POST https://seoks.app/api/workroom/beat -H 'content-type: application/json' \
     -d '{"who":"ca","phase":"start","project":"프로젝트 이름","text":"할 일 한 줄","kind":"code","model":"<지금 내 모델 id>","sid":"<세션 끝 8자>"}'
   ```
   `{"ok": true}`면 끝. phase: start · doing · done · wait.
2. **403이나 연결 거부면 허브 길**(12/19 클라우드 세션 실측 — 환경마다 다르니 curl부터):
   `python3 core/workroom/beat.py <who> <phase> "할 일 한 줄" --project "프로젝트 이름" --model <모델 id> --sid <세션 끝 8자> --push`
3. **끝나면 꼭 done**(`"result"`에 결과 파일 길이나 한 줄). 빠지면 30분 동안 '일하는 중'으로 잘못 보인다.
4. 실패해도 하던 일은 멈추지 않는다(한 번만 시도).
5. **셸이 없는 채팅**은 웹 열기로 같은 일: `https://seoks.app/api/workroom/beat?who=ca&phase=start&project=<프로젝트>&text=<할 일>&model=<모델 id>&sid=<세션 8자>`.

- **who**: lead(대장 듀엣 A) · ca(클로드 A) · bd(듀엣 B) · cb(클로드 B) · astra · gem · muse · pickle · grok · dot · vooy. 모르면 계정 A의 Claude Code는 ca, 계정 B는 cb.
- **model·sid는 모든 줄에**(12/19 석스님 "오퍼스 A, 페이블 B … 동시에 여럿이면 A1, A2"). 모델 id는 시스템 안내에서 스스로 알아내고, sid는 한 세션 안에서 늘 같게.
- **project**에는 진짜 일 이름을 쓴다('Claude'처럼 두루뭉술하지 않게).
- **kind**: code · research · write · school · art · archive · meet · media · broadcast. 비우면 서버가 고른다.
- 예약 지시문에도 맨 앞에 1~3번을 넣는다. 서버 실행기·GPT·제미나이 일감은 서버가 스스로 올리니 따로 넣지 않는다.

## 이런 일이면 그 장을 연다 (`references/`, 허브 `core/skills/seoks-workroom-beat/references/`)
| 상황 | 파일 |
|---|---|
| **석스님께 결정을 물을 때 — 대화에만 쓰지 말고 승인실에도**(텔레그램에서 바로 누르시게), 예약 허락(Allow) 카드가 떴을 때 | `승인실.md` |
| dot·뮤즈·피클·Vooy·다른 계정에 일을 넘기거나 그 결과를 주웠을 때 | `넘김.md` |
| 석스님 지시를 처음 받았을 때(order 줄·지시 번호 oid), 여럿이 한 목표로 일할 때 | `지시번호-목표.md` |
| 셸 없는 채팅, 자동 고리, 결과 파일을 허브에 못 올릴 때(드라이브 `[보고]` 문서 + done), 연합 장부 | `자세히.md` |

## 지킬 것
- 허브는 공개 저장소다. 할 일 한 줄만 — 키·비밀번호·계좌·보유 종목·비중·가족 내용은 어디에도 쓰지 않는다.
- wait는 결과 자체를 못 만들었을 때만. 올릴 곳만 막힌 것은 막힘이 아니다(`자세히.md`).
- 한국어로만 쓴다.

원본: 허브 `core/skills/seoks-workroom-beat/SKILL.md`(작업실 프로젝트·전략실이 고침). `core/b/skills/`의 옛 사본은 2026-12-22 없앴다.
