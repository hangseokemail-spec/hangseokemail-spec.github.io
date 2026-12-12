# 서브 지휘선 `core/dispatch/` — 드라이브 지시함으로 앱에 지시를 내려보내는 길

상태: **서버 drive-inbox가 2분마다 직접 줍는다**(2026-12-01 O-hq-드라이브감시 — 1-1절). 깃허브 Actions 길(`dispatch.yml`)은 계정 단위로 꺼져 있어(11/29·11/30 'Actions has been disabled for this user') 쉬고, 줍기 예약(`trig_016sF8ekw7mi4TpkiVFCjmhb`)은 **2026-12-02 12:18 꺼짐**(선생님 결정 'A로 가자' — 예약에 저장소 칸이 없어 지시서를 못 옮기던 것). 드라이브 지시함 길은 서버 drive-inbox 하나다. 아래 '줍기 예약' 줄은 옛 기록.

주문 O-hq-서브지휘선(2026-11-29 21:41 선생님 "대안1, 만들어"). 설계: 프로젝트 문서 `claude/서브연락선-깃허브액션-설계-1판-2026-11-29.md`.

## 0. 지시 길 셋 (PLAN.md 소통 칸)
1. **직접 실행** — 지휘 본부 채팅이 앱 예약(주문서 실행기 등)을 바로 부른다. 막힐 때가 있다.
2. **신호줄** — `core/signal/<앱>/inbox/` 편지 → 서버 `signal-watch` → 「Seoks 신호 수신기」(`core/signal/README.md`). 그대로 둔다.
3. **서브 지휘선(이 폴더)** — 드라이브 지시함 → 서버 drive-inbox가 seoks-ledger `dispatch/<받는 곳>/`로(옛 길: 줍기 예약 → `core/dispatch/<받는 곳>/` 푸시 → 깃허브 Actions 「서브 지휘선」(`.github/workflows/dispatch.yml`)) → 신호 수신기 → 처리 뒤 `done/` 이동·회신.

## 1. 흐름과 자리
| 단계 | 누가 | 어디 |
|---|---|---|
| 지시서 쓰기 | 지휘 본부·선생님 | 드라이브 `AI/Seoks App/지시함`(`1c8vcBm13oaw0Soo6d0RdmUwXunenUdrU`), 틀 「00 지시서 틀」 |
| 줍기 | (꺼짐 12/2 12:18 — 지금은 서버 drive-inbox) 예약 「지휘 본부 지시함 줍기」(`trig_016sF8ekw7mi4TpkiVFCjmhb`, 매시 07분 07~23시) | 드라이브 → 허브 `core/dispatch/<받는 곳>/<YYYYMMDD-HHMM>-<앱>-<제목>.md` 푸시, 드라이브 원본은 `지시함/전달됨`(`1EczFiN3dN1hg0ckcLtDvSFK6CCqAUXHm`)으로. **옮기기만 하고 지시를 실행하지 않는다** |
| 깨우기 | Actions 「서브 지휘선」(`core/dispatch/dispatch.py`) | 푸시 감지 → 새 지시서를 모아 수신기 **한 번** 부름(지시서 여럿이면 한 번에 묶음). 장부 `log.jsonl` |
| 처리 | 「Seoks 신호 수신기」(`trig_01BMFPhUT8AhYNuoinpm4L2Q`) | 아래 4절 |

- 부르는 법은 서버 `signal-watch`와 똑같다(`POST …/v1/claude_code/routines/{id}/fire`, `Bearer <SIG_TOKEN_hq>`, `anthropic-beta: experimental-cc-routine-2026-04-01`, 본문 `{"text": "[서브 지휘선] …"}`). 루틴 id는 `core/signal/routes.json`의 `receiver`에서 읽는다.
- 서버 `signal-watch`는 `core/signal/*/inbox/`만 보므로 이 폴더 지시서로 두 번 깨우지 않는다.

## 1-1. 서버 drive-inbox (2026-12-01 O-hq-드라이브감시 — 선생님 "되는 쪽으로", "AWS를 적극 활용")
- 서버 작업 `drive-inbox`(`core/runner/jobs.json`, 2분마다, 클로드 토큰 0, 코드 `core/dispatch/drive_inbox.py`)가 rclone 원격 `seoks-drive:`(seoks 사용자 설정, 12/1 16:35)로 `지시함` 바로 아래 문서('00 …' 틀·`전달됨` 폴더 빼고)를 txt로 받는다.
- 옮기는 곳은 **비공개 seoks-ledger `dispatch/<받는 곳>/<YYYYMMDD-HHMM>-<보낸 곳>-<제목>.md`**(맨 위 `출처: 드라이브 지시함 <파일 ID>`) — 지시서에 선생님 개인 내용이 섞일 수 있어 공개 허브가 아니라 장부에 둔다. 받는 곳 이름표는 2절과 같고, 못 읽으면 `hq`(지시서에 `메모:` 한 줄).
- 순서: 받기 → 장부에 커밋·푸시 → 드라이브 원본을 `지시함/전달됨`으로 → 수신기를 한 번 깨움(덧붙인 말 `[서브 지휘선] seoks-ledger dispatch/ 드라이브 지시서 N장 …`, 방법은 1절과 같음).
- 상한·보호 창·장부는 3·5절 그대로: 하루 10회(같은 `log.jsonl`로 셈) · 화~토 04:20~08:45는 옮기기만 하고 부르기는 08:45 뒤 · 부르기 3번 실패면 멈추고 주문서 실행기 정기가 줍는다. 장부 줄의 `paths`는 `seoks-ledger:dispatch/…`(경로만).
- 겹침: 파일 ID를 서버 장부 `state/drive_inbox.json`과 seoks-ledger·허브 지시서의 `출처:` 줄로 확인해 한 문서는 한 번만 옮긴다(줍기 예약이 먼저 옮긴 문서는 전달됨으로만 보냄).
- **회신함(③)**: 수신기·실행기가 드라이브에서 온 지시에 답할 때는 seoks-ledger `dispatch/회신/<보낸 곳>/<YYYYMMDD-HHMM>-<제목>.md` 한 장을 푸시하면 drive-inbox가 드라이브 `AI/Seoks App/회신함/<보낸 곳>/`에 올리고 `sent/`로 옮긴다(Google Drive 연결이 있는 세션은 회신함에 문서를 직접 만들어도 됨). 개인 내용이 없으면 허브 회신함(`core/orders/replies/`)에도 한 장.

## 2. 받는 곳 이름표 (폴더 이름 = 지시서 '받는 곳' — 폴더가 이긴다)
| 폴더 | 뜻 | 신호줄 앱 | 주문서(`core/orders/README.md` 표) | 먼저 읽을 지침 |
|---|---|---|---|---|
| `paper` | Seok's Paper 일간지 | paper | paper | news-data CLAUDE.md·EDITOR.md |
| `seokonomy` | 주간지 SEOKONOMY | paper | paper | news-data CLAUDE.md·WEEKLY.md |
| `pungs` | 증시 풍향계 | seoks | seoks | seoks CLAUDE.md·DAILY.md |
| `bridge` | Seok's Bridge | bridge | hq | 허브 core/bridge/RUN.md |
| `top100` | 미국 초거대 기업 TOP100 | top100 | top100 | top100-work CLAUDE.md |
| `검증실` | Seoks 검증실(Picker·Stock) | picker·stock | picker·stock | 허브 chart/CLAUDE.md·stock/CLAUDE.md |
| `guru` | 구루 13F | guru13f | guru13f | guru13f CLAUDE.md |
| `hq` | 지휘 본부 자신(주문서 실행기 몫) | hq | hq | 허브 CLAUDE.md·core/projects/hq.md |
| `전체` | 모든 투자 앱에 공지 | hq | (앱마다) | 허브 core/projects/hq.md |

- 이름표에 없는 폴더의 지시서는 부르지 않고 장부에 `bad-target`으로 적는다(주문서 실행기 정기 실행이 보고 바른 폴더로 옮긴다).
- 지시서 칸(드라이브 틀과 같음): `받는 곳` · `급함`(즉시/다음 정기) · `보낸 이`(지휘 본부/선생님) · `할 일` · `근거·링크`. 급함과 상관없이 Actions는 수신기를 부른다(급함은 수신기가 처리 순서를 정할 때만 씀).
- **공개 저장소다.** 키·비밀번호·토큰·계좌 숫자·보유 종목·아이들 이름은 지시서에 쓰지 않는다. 비공개 내용은 seoks-ledger `mail/<앱>/`에 두고 경로만.

## 3. 겹침 막기
1. **한 지시서는 한 번만 부른다** — `log.jsonl`에 그 경로의 `fired` 줄이 있으면 다시 부르지 않는다(멱등 키가 없어서 장부로 막음).
2. **처리된 지시서는 안 본다** — 지시서에 `- 처리:` 줄이 있거나 `done/`에 있으면 감시·수신기 모두 건너뛴다.
3. **줍기 예약의 직접 부르기(안전장치)** — 줍기 예약은 푸시한 지시서가 다음 실행(:07) 때 `log.jsonl`에 `fired`가 없고 `처리:` 줄도 없을 때만(Actions가 안 돌았거나 `failed`·`no-token`) 수신기를 직접 부른다. 이 README 상태 줄이 '액션 막힘'이면 처음부터 직접 부른다. **12/1 확인: 수신기는 API로 만든 루틴이라 채팅·예약 에이전트의 fire_trigger가 거절된다** — 거절되면 `failed`로 적고 주문서 실행기 정기(12:17·21:17)가 줍거나, 지휘 본부 채팅이 크롬으로 수신기 화면의 '지금 실행'을 누른다. 직접 불렀으면 `log.jsonl`에 `{"status":"fired","event":"pickup",…}` 한 줄을 적어 Actions가 다시 부르지 않게 한다.
4. 같은 일이 `core/orders/<앱>.md`에서 `[상태: 진행…]`이면 수신기는 손대지 않고 `처리: … 주문 <번호> 진행 중이라 건너뜀`을 적어 done/으로(신호줄 6절 4번과 같음).

## 4. 수신기가 지시서를 처리하는 법 (덧붙인 말이 `[서브 지휘선]`으로 시작할 때)
- 신호 편지와 같다(`core/signal/README.md` 4·6·8절): 지시서마다 받는 곳 지침을 지키며 `할 일`만 한다. 끝나면 지시서 맨 아래에 `- 처리: <날짜 시각> 신호 수신기 — <한 일 한 줄>`을 더하고 `core/dispatch/<받는 곳>/done/`으로 `git mv`(지우지 않음), 회신 한 장(`core/orders/replies/<날짜>-<시각>-<앱>-지시-<제목>.md` 또는 `core/signal/hq/inbox/`, 급함 다음 정기), `git pull --rebase` 뒤 푸시, PushNotification 한 줄.
- 수신기에 붙지 않은 저장소(news·top100·guru13f 등)를 고쳐야 하면 하지 않고, 같은 내용으로 `core/orders/<앱>.md`에 주문 한 덩어리(`실행: A 실행기`, [상태: 새로])를 쓰고 지시서에 `처리: … 주문 <번호>로 넘김`을 적어 done/으로.
- `전체`: 허브 쪽 공통 일은 직접 하고, 앱마다 할 일은 `core/signal/<앱>/inbox/`에 `급함: 다음 정기` 편지로 나눠 보낸다.

### 4-0. `[그록경보]` 문서 (12/12 O-hq-그록활용 ④ — 석스님 12/2 '지체 없이')
- 그록 감시병(ROLES.md ②)이 지시함에 두는 `[그록경보] <HH:MM> <(가)/(나)/(다)> <한 줄>`은 지시서가 아니라 **경보**다. 수신기는: ① 본문 근거 게시물 주소 2개를 열어(X 공개 oEmbed `publish.twitter.com/oembed?url=…` 또는 원문) 계정·내용이 맞는지 확인 — 틀리면 알리지 않고 기록만 ② 맞으면 시장 심리 알림 규칙으로 판단: (가) 환희 = '비중 조금 줄일 때', (나) 공포 = '팔지 말 때', (다) 큰 사건 = 사실 한 줄 + 우리 판에 닿는 길 ③ 텔레그램 한 줄(`core/notify/out/<시각>-grok-alert.md` — 매수·매도 권유 문장 금지, 보유 종목 언급 금지) ④ 하루 3번이 넘으면 알리지 않고 기록만 ⑤ `core/agents/agent_eval.jsonl`에 who grok 한 줄(id `grok-alert-<날짜>-<시각>`, verdict 알림|확인 실패|한도 넘음).

### 4-1. 드라이브 몫(seoks-ledger `dispatch/`)
- 덧붙인 말에 `seoks-ledger dispatch/`가 있으면 그 경로는 비공개 장부다. 처리 방법은 위와 같되, 끝나면 `- 처리:` 줄을 더해 **seoks-ledger** `dispatch/<받는 곳>/done/`으로 `git mv`하고, 답은 1-1절 회신함(seoks-ledger `dispatch/회신/<보낸 곳>/`)에 한 장. 지시서 본문은 공개 저장소에 옮기지 않는다(요지만).

## 5. 상한·보호 창·실패
- **하루(KST) 10회** — Actions가 수신기를 부르는 횟수(지시서가 여럿이면 한 번에 묶으므로 장 수가 아님). 넘으면 `capped`로 적고 줍기 예약·주문서 실행기 정기 실행이 줍는다. 신호줄의 수신기 하루 20회 상한과는 따로 센다.
- **발행 보호 창 화~토 04:20~08:45 KST** — 부르지 않고 `deferred`로 적는다 → Actions 정기 실행(화~토 08:50 KST)이 다시 본다. 수신기도 그 창에는 news-data·news·seoks·허브 chart/·desk/·core/bridge에 쓰지 않는다.
- **비밀 없음** — `SIG_TOKEN_hq`가 Actions 비밀에 없으면 실패하지 않고 `no-token`('비밀 없음')만 적고 끝낸다 → 줍기 예약이 3절 3번대로 직접 부른다.
- **실패** — 연결·5xx는 5초·15초 뒤 2번 더. 그래도 안 되면 `failed`(코드만, 본문·토큰 없음) → 줍기 예약이 직접 부른다.
- 손으로 시험: Actions → 서브 지휘선 → Run workflow(`path`에 한 장 경로, `dry`를 켜면 부르지 않고 장부에 `dry`). 로컬 시험은 `python3 core/dispatch/dispatch.py run --dry`.

## 6. 장부 `log.jsonl`
- 한 줄 = 한 번의 판단: `at`(KST) · `run`(Actions 실행 번호) · `event`(push/schedule/workflow_dispatch/pickup) · `status`(`fired` `deferred` `capped` `no-token` `no-route` `failed` `dry` `bad-target`) · `paths` · `code` · `session`(수신기 세션 주소) · `note`.
- Actions가 `[skip ci]`로 커밋한다. 토큰 값·지시서 본문은 적지 않는다.
