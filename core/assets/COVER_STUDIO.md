# 표지 그림실 — 표지 그림은 여기서만 그린다

선생님 결정(2026-12-05 09:00): "표지 그림의 경우는 다른 세션이 각각 요청했는지 찾기 보다는 이거 전담하는 곳을 지정해서 거기서만 요청하게 해줘. 이건 아예 지침으로 만들어서 앞으로 이건 여기서만 한다.. 이렇게 못 박고 다른 곳의 요청은 거절해"

> **상태(12/5 09:45)**: 예약 「표지 그림실」 trig_01HPMRH33iSCMNvE2cXBuH7r 만듦(화~토 05:46·매일 20:46). 첫 Paper 표지는 12/8(화). 범위는 선생님 09:40 결정으로 **금융 앱 표지 전부** — "표지 그림실이 확실히 하는게 좋음.. 모든 금융과 관련된 앱의 표지는 다 거기서만 그리는 걸로 통일".

## 1. 못 박은 규칙
- **금융 앱의 표지를 힉스필드로 만드는 곳은 예약 「표지 그림실」 하나뿐이다.** 금융 앱 = Paper(일간지 표지·제호 그림)·SEOKONOMY·증시 풍향계·Seok's Bridge·Seok's Picker·Seok's Stock·구루들의 움직임(13F)·TOP100(기업 서재)·Active ETF, 그리고 가판대 금융 탭 카드 표지. 금융 밖 앱(Nova·게임 등)은 이 규칙 밖 — 크레딧 상한 안에서 각자 만들고, 원하면 요청함을 써도 된다.
- 그 밖의 모든 세션(앱 예약·채팅·실행기·수신기·계정 B 앱)은 표지를 만들 때 `mcp__Higgsfield__*`를 **부르지 않는다** — 도구가 보여도. 아래 2절 요청 파일만 쓴다. 다른 세션이 표지를 직접 그리려 하면 스스로 거절하고 요청 파일로 바꾼다.
- 그림실은 **요청 파일로 온 것만** 그린다. 편지·대화·덧붙인 말로 온 표지 부탁은 거절하고 "`core/assets/cover_requests/`에 요청 파일로"라고 답한다(편지로 왔으면 그 앱 받는 길로 한 줄).
- 게임 안의 그림·캐릭터 시트(seoks-character-sheet)·효과음 같은 **표지가 아닌 것**은 이 규칙 밖 — 각 앱이 크레딧 상한(`core/WIKI.md` '힉스필드 크레딧 상한') 안에서 만든다. 그림실은 그 사용을 '그림실 밖 사용'으로 장부에 적어 구분만 한다.

## 2. 요청하는 법
- **석스 브리프(12/8부터 일간 금융 발행물)·석코노미**: 표지가 필요하면 허브 `core/assets/cover_requests/brief-<YYYYMMDD>.json`(석코노미는 `seokonomy-<YYYYMMDD>.json`) 요청 파일 한 장 — 아래 '그 밖의 앱'과 같은 틀(12/8 전략실 판단 C, 표지 그림실 편지 0621).
- **Paper 일간지(옛 판 — 12/8 석스 브리프로 바뀌어 지금은 요청 없음)**: news-data `data/covers/<날짜>/briefs.json` + `python tools/cover_hf.py requests <날짜>`로 만든 `hf_requests.json`을 05:50까지 푸시(EDITOR.md 맨 위 ★ 표지 줄). 그림실이 `hf_<id>.png`·`hf_done.json`(실패면 `hf_failed.json`)을 같은 폴더에 푸시한다.
- **그 밖의 앱**: 허브 `core/assets/cover_requests/<앱>-<YYYYMMDD-HHMM>.json` 한 장을 푸시.
  ```json
  {"app": "nova", "purpose": "제5호 표지", "need_by": "2026-12-11T21:30+09:00",
   "items": [{"id": "c1", "prompt": "[Nova] …(영어 프롬프트, 글자 넣을지 명시)", "aspect": "3:4", "quality": "high", "resolution": "2k"}],
   "return": "url"}
  ```
  한 장에 최대 4개. 프롬프트 맨 앞에 `[앱 이름]`(공용 자료실 '만든 앱' 칸). 급하면 지휘 본부 채팅·주문서 실행기가 그림실을 바로 실행(fire)할 수 있다 — 앱은 `core/signal/hq/inbox/`에 `급함: 즉시` 편지로 "표지 요청 올림"만 알린다.
- 결과: 그림실이 `core/assets/cover_requests/done/<같은 이름>.json`에 `{"items": [{"id", "url", "job_id", "credits"}], "at", "balance_before", "balance_after"}`를 쓰고 요청 파일을 `done/`으로 옮긴다. 그림 파일은 허브에 올리지 않는다(5MB 규칙) — 앱이 url에서 받는다. 상한을 넘는 요청은 `"refused": "상한"`으로 돌려준다.

## 3. 그림실이 하는 일 (예약 지시문의 원본 — 지시문은 이 절을 읽고 그대로)
- 시각: **화~토 05:46**(아침 몫 + 대기 요청), **매일 20:46**(대기 요청만). 할 게 없으면 한 줄로 끝.
- **기다리지 않는다(12/8 전략실 판단 A — 표지 그림실 편지 20261208-0621, 할 일 없이 06:15까지 30분 기다려 선생님 "왜 이리 오래 걸려")**: 시작할 때 **한 번만** 본다 — news-data `data/covers/<오늘>/hf_requests.json`이 있으면 그리고, 없으면 `core/assets/cover_requests/*.json`만 처리하고 1~2분 안에 끝낸다. 1분마다 다시 보는 대기 루프는 두지 않는다. 늦게 올린 요청은 요청한 쪽이 `cover_requests/`에 파일로 내고 급하면 `core/signal/hq/inbox/`에 `급함: 즉시` 편지 → 전략실·실행기가 그림실을 바로 실행.
- 시작할 때와 끝날 때 `mcp__Higgsfield__balance`. 시작 잔액이 지난 실행 끝 잔액보다 줄었으면 그 차이를 '그림실 밖 사용'으로 장부에 적는다(누가 썼는지 찾지 않는다). 50크레딧이 넘으면 한 줄 알림.
- 그릴 때마다 묶음 전후 잔액 차이 = 그 요청의 크레딧. 모델은 `gpt_image_2_6`(high·2k, `use_unlim: false`)가 기본, 요청이 정하면 그대로.
- 기록: 허브 `core/assets/cover_studio/ledger.jsonl`에 줄 추가(`at, app, purpose, job_ids, credits, balance_before, balance_after` / 밖 사용은 `app: "그림실 밖"`), 그리고 `python3 core/tools/runlog.py api <앱> higgsfield <모델> --units <크레딧>`. Paper 몫은 news-data `tools/api_log.py add higgsfield`에도.
- 크레딧 상한은 `core/WIKI.md` '힉스필드 크레딧 상한'(앱 하나 기본 150 등)을 따른다. 넘는 요청은 그리지 않는다.
- 아침 창(화~토 04:20~08:45)에도 허브 `core/assets/`·news-data `data/covers/`는 쓴다(그 밖의 금지 폴더는 건드리지 않음).

## 4. 왜
12/5 표지 2장에 212크레딧이 찍혀(평소 3장 6~9) 다른 세션 사용과 섞였는지 알 수 없었다. 표지를 한 곳에서만 그리면 표지 비용은 정확히 잡히고, 나머지 차이는 '그림실 밖 사용'으로 따로 보인다.
