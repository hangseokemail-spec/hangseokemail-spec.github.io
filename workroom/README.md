# AI 연합 작업실 (/workroom/)

석스님 2026-12-18 요청: 구독 중인 AI 동료들을 캐릭터로 한 건물에 모아, 지금 누가 무엇을 하는지·프로젝트마다 남은 일과 동시에 도는 일을 아이패드 가로 한 장(스크롤 없음)으로 본다. 명령 창구는 텔레그램 「연합 작전 중계」 방 하나.

## 파일
- `index.html`·`wr.css`·`wr.js` — 화면. 잠금은 실적 레이더·자산관리사와 같은 비밀번호(`/api/radar/me`·`/api/radar/login`, 서명 쿠키 Path=/api 1년). 끝의 textfit 줄은 지우지 말 것.
- `roster.json` — 구성원 명부(이름·캐릭터·빠르기·깨우는 길). 공개해도 되는 것만.
- `img/ch/<캐릭터>.webp` — 동작 아틀라스(한 줄 12칸, 칸마다 160px): 0~3 걷기, 4~5 뛰기, 6 서기, 7 눈 감기, 8~9 타자, 10 잠, 11 손 인사. 원본 시트는 Higgsfield nano_banana_3(투명 배경, 단체 시안 job 7bb4bff4 참조).
- `img/room/<방>.webp` — 방 그림 11장(Higgsfield).
- 상태: `core/workroom/state.json` ← `core/workroom/build_state.py`(순서 코드, 모델 호출 없음). 화면은 raw의 `workroom-state` 갈래 → `main` → `/core/workroom/state.json` 순서로 읽고, 못 읽으면 시연으로 돈다(위 '시연' 표시).

## 구성원이 직접 '지금 하는 일'을 남기는 법(대장·클로드·피클·Dot·Vooy)
허브 `core/workroom/live/<id>.json`에 한 줄:
```json
{"state":"work","kind":"code","task":"브리프 숫자 대조","project":"석스 브리프","at":"2026-12-18T05:30:00+09:00","ttl_h":2,
 "steps":[{"project":"석스 브리프","t":"숫자 대조","s":"doing","who":"ca"},{"project":"석스 브리프","t":"발행 잠금","s":"todo","who":"lead"}]}
```
state = sleep·work·meet·rest·wait·deliver, kind = code·research·write·art·archive·meet·deliver. `steps`는 대장이 프로젝트 남은 일 목록을 통째로 줄 때. 비공개 내용(보유 종목·개인 정보)은 쓰지 않는다 — 공개 허브다.

## 새 계정 연결
화면 '＋ 새 계정 연결' → 이 기기엔 바로 들어오고(로비 문 → 엘리베이터 → 빈 캡슐), 깃허브 새 파일 화면(`core/workroom/join/<날짜>-<id>.json`)에서 Commit 한 번이면 다음 상태 갱신부터 모든 기기에 보인다.
