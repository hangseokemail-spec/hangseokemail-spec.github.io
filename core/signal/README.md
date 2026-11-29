# 신호줄 `core/signal/` — 편지 한 장으로 앱 예약을 깨운다

주문 O-hq-16(2026-11-29 07:45 선생님 "일단 신호줄 만들어두고 한번만 해보면서 테스트"). 정기 실행(2시간마다 등)을 기다리지 않고, **편지를 넣으면 서버가 1분 안에 보고 그 앱 예약을 바로 깨운다.** 감시는 서버 코드라 Claude 토큰을 쓰지 않는다 — 토큰은 깨워진 예약이 그 편지 한 장만 처리할 때만 든다.

## 0. 깨우는 대상 = 「Seoks 신호 수신기」 하나 (O-hq-17, 11/29)
- 채팅에서 만든 예약에는 API 트리거를 붙일 수 없어, 선생님이 claude.ai/code/routines 에서 **API 트리거만 달린 루틴 「Seoks 신호 수신기」(`trig_01BMFPhUT8AhYNuoinpm4L2Q`, 저장소: 허브·seoks·news-data·seoks-ledger)** 를 만들었다. **모든 앱의 '즉시' 편지는 이 루틴 하나를 깨운다**(토큰 비밀값 `SIG_TOKEN_hq` — 감시는 `SIG_TOKEN_HQ`로 넣어도 찾는다).
- `routes.json`의 앱 칸: `routine_id`·`token_secret` = 받는 루틴(지금은 모두 수신기), `home_routine` = 그 앱의 원래 예약(받는 곳 기록용, 부르지 않음). 나중에 어떤 앱 예약에 API 트리거를 붙이면 그 앱 칸만 그 예약으로 바꾸면 된다.
- 수신기는 편지의 '받는 곳' 앱 지침(그 앱 저장소 CLAUDE.md)을 지키며 편지 한 장만 처리한다. 수신기에 붙지 않은 저장소(news·top100·guru13f·etf-tracker 등)를 고쳐야 하는 일이면 하지 않고 회신에 이유를 쓴다 → 지휘 본부가 주문서 실행기로 넘긴다.
- 상한: 앱마다(10분 1번·하루 `max_per_day`)와 **수신기 전체 하루 20번·3분 간격**(`defaults.receiver_max_per_day`·`receiver_gap_min`, O-hq-18). 화~토 04:20~08:45 미룸은 그대로. 겹침 규칙은 6절.

## 1. 판(편지함)
- 앱마다 `core/signal/<앱>/inbox/<YYYYMMDD-HHMM>-<제목>.md` (KST). 지휘 본부 자신은 `core/signal/hq/inbox/`.
- 앱 이름은 `routes.json`의 `apps` 열쇠: `hq`(주문서 실행기) `paper` `bridge` `picker` `top100` `seoks` `guru13f` `nova`(`bios`는 11/29 폐간으로 뺌) `gugutop` `blockpang`.
- 받은 쪽은 처리한 편지를 `inbox/done/`으로 옮긴다(`git mv`, 지우지 않음 — 기록). 감시는 `inbox/*.md`만 보므로 done/은 다시 안 본다.
- **공개 저장소다.** 키·비밀번호·토큰·보유 종목·아이들 이름 같은 개인 정보는 편지에 쓰지 않는다. 비공개 내용은 seoks-ledger `mail/<앱>/`(같은 규칙)에 두고, 허브 편지에는 `읽을 파일: seoks-ledger mail/<앱>/…` 경로만 적는다.

## 2. 편지 틀
```
# <한 줄 제목>

- 보낸 곳: hq | <앱> | 서버 signal-watch
- 받는 곳: <앱>
- 급함: 즉시 | 다음 정기
- 할 일: <한두 문장 — 깨워진 예약이 이 줄만 보고도 시작할 수 있게>
- 읽을 파일: <허브 경로 또는 seoks-ledger 경로, 여럿이면 쉼표>
- 마감: <YYYY-MM-DD HH:MM KST | 없음>
- 회신 받을 곳: core/signal/hq/inbox/ | core/orders/replies/

(필요하면 아래에 자세한 설명)
```
- `급함: 즉시`일 때만 깨운다. `다음 정기`는 기록만 하고 그 앱의 다음 정기 실행이 읽는다.
- 받는 곳은 **폴더 이름이 이긴다**(편지 칸과 달라도 폴더대로).

## 3. 감시(서버 `signal-watch`, `core/runner/signal_watch.py`)
- 서버 실행기 작은 자리(예상 30MB) 작업. **허브의 `core/signal/*/inbox/*.md`가 바뀌면**(실행기가 1분마다 허브 머리 커밋을 `git ls-remote`로 봄) 바로 돈다. 미뤄 둔 편지는 10분마다 다시 본다(할 일이 없으면 기록 없이 건너뜀).
- 새 편지 = 서버 장부 `/srv/seoks/state/signal_seen.json`에 없는 편지. 장부가 처음 생길 때는 24시간 넘은 편지를 기록만 한다.
- 깨우기: `POST https://api.anthropic.com/v1/claude_code/routines/{routine_id}/fire`, `Authorization: Bearer <SIG_TOKEN_앱>`, `anthropic-version: 2023-06-01`, `anthropic-beta: experimental-cc-routine-2026-04-01`, 본문 `{"text": "[신호 편지] <경로> …"}`(문서 platform.claude.com/docs/en/api/claude-code/routines-fire — 본문 칸은 `text` 하나, 65,536자 한도, 응답 `claude_code_session_id`·`claude_code_session_url`).
- **멱등 키가 없다**(같은 요청 두 번 = 세션 둘). 그래서 서버 장부로 막는다: 편지 하나는 한 번만 부르고(`signal_seen.json`), 부른 기록은 `/srv/seoks/state/signal_fired.jsonl`, **같은 앱 10분에 1번·하루 상한**(기본 6, 실행기 12, 13F 2 — `routes.json`). 루틴 쪽 한도도 있다: 예약마다 시간당 30번, 계정 전체 시간당 100번.
- **화~토 04:20~08:45 KST(아침 발행 창)에는 깨우지 않고** 08:45 뒤로 미룬다(`defaults.hold`, 앱마다 바꿀 수 있음).
- 실패: 연결 실패·5xx는 5초·15초 뒤 2번 더. 그래도 안 되거나 400·401·403·404면 `core/signal/hq/inbox/<시각>-신호실패-<앱>.md`(급함: 다음 정기)를 써서 허브에 올린다. 429는 `Retry-After`만큼 미룸.
- 토큰 이름은 앱 칸의 `token_secret`(대소문자가 다르게 들어가도 `…_hq`/`…_HQ` 둘 다 찾음).
- 토큰이 없으면 부르지 않고 서버 로그(`/srv/seoks/logs/signal-watch.log`)에 **부를 주소·본문**만 남긴다(`no-token`). 6시간 안에 토큰이 들어오면 그 편지는 그때 부른다. 시험은 `signal_watch.py run --dry`.
- 공개 요약 `core/signal/status.json`(편지마다 상태·시각·세션 주소, 토큰·본문 없음)은 상태가 바뀔 때만 고친다. 상태: `fired` `deferred` `no-token` `dry` `next-regular` `no-route`(예약 id 없음 — 칸만) `failed` `old` `bad`.

## 4. 앱 예약 쪽(지휘 본부가 예약 지시문 맨 앞에 넣는다)
> **신호 편지**: 덧붙인 말이 `[신호 편지] core/signal/<앱>/inbox/…`로 시작하면, 이 예약의 정기 절차는 하지 않는다. 허브를 얕게 받아 그 편지 한 장만 읽고, 편지의 '할 일'만 한 뒤(이 예약의 지침·금지는 그대로 지킴), 편지를 `inbox/done/`으로 `git mv`하고, '회신 받을 곳'(없으면 `core/signal/hq/inbox/`)에 회신 편지 한 장(보낸 곳 <앱> · 받는 곳 hq · 급함 다음 정기 · 한 일·막힌 곳)을 써서 git pull --rebase 뒤 푸시하고 끝낸다. 할 수 없는 일이면 하지 말고 회신에 이유와 대안만 쓴다.

- 깨워진 세션은 그 예약의 저장소·연결만 쓴다(예약은 만들 때 붙은 저장소만 씀).
- 예약마다 API 트리거 토큰이 따로 있다(그 예약만 부를 수 있고 읽기 권한 없음). 새 토큰을 만들면 앞 토큰은 끊긴다.

## 5. 토큰
- **끝남(11/29 08:56)**: 수신기 토큰이 서버 `SIG_TOKEN_hq`에 들어 있다 — 앱마다 토큰을 따로 넣을 필요가 없다(위 0절).
- 수신기 토큰을 새로 만들면 앞 토큰은 끊기므로, 다시 만들었으면 `sudo seoks-secret SIG_TOKEN_hq`로 바꿔 넣는다.
- 아래 `SIG_TOKEN_<앱>` 이름들은 나중에 앱 예약에 직접 API 트리거를 붙일 때만 쓴다.

## 6. 겹침 규칙 (O-hq-18, 11/29 선생님 "예약이랑 신호 꼬이지 않게 크로스 체크") — 수신기·앱 예약 모두 매번 지킨다
수신기 지시문은 지휘 본부가 고칠 수 없으므로(웹에서 만든 루틴) **규칙은 여기에 둔다 — 수신기는 매번 이 README를 읽는다.** 4절 지시문·앱 예약 지침보다 이 절이 우선한다.
1. **이미 처리된 편지면 즉시 끝** — 편지가 `inbox/done/`에 있거나, 편지 안에 `처리:` 줄이 있으면 아무것도 하지 않고 끝낸다(같은 편지로 두 번 깨워진 경우). 감시도 `처리:` 줄이 있는 편지는 부르지 않는다(`handled`).
2. **받는 앱의 정기 예약과 겹치면 미룬다** — 그 앱의 정기 예약이 지금 돌고 있거나 30분 안에 돌 예정이면 그 앱 파일을 고치지 않는다. 편지 맨 아래에 `- 미룸: <날짜 시각> 정기 예약 뒤로 미룸(<예약 이름 시각>)` 한 줄만 더하고 **편지는 inbox에 그대로 둔다**(done/으로 옮기지 않음, `처리:` 줄도 넣지 않음) → 그 앱 정기 예약이 시작할 때 읽어 처리한다. 확인하는 곳:
   - Paper: news-data `data/state/edition_claim/<오늘>.json`·`data/state/edition_progress/`(일간지), `data/state/seokonomy_claim/<오늘>.json`(주간지, 토)
   - 시각표(아래 표, core/REMODEL.md 2절): 일간지 화~토 04:26·비상판 06:49·주간지 토 06:26·Paper 저녁 점검 매일 18:40 · 현황판 코멘트 화~토 06:12(05:56 당김 예정)·가중치 일 10:47 · Bridge 화~토 06:43 · 사요 화~토 10:17·Picker 주간 일 13:43·월간 2일 10:37 · TOP100 화·목 10:23·토 13:23 · 13F 2·5·8·11월 18일 10:23 · 주문서 실행기 09~23시 :17 · seoks.app 배포 화~토 06:37·07:02·08:32, 토 07:32, 매일 10·13·16·19·22시 :17
3. **회신은 '다음 정기'가 기본** — 회신 편지의 `급함`은 `다음 정기`로 쓴다(즉시 남발·핑퐁 막기). `즉시`는 선생님 결정이 들어 있거나 마감이 6시간 안일 때만. **제목에 '회신'이 든 편지는 감시가 `즉시`를 무시하고 다음 정기로 둔다** — 선생님 결정이 든 회신만 `급함: 즉시(선생님)`으로 쓴다. 감시는 수신기를 **하루 전체 20번**(`routes.json` `receiver_max_per_day`)·**수신기 전체 3분 간격**(`receiver_gap_min`)·같은 앱 10분 간격까지만 부른다.
4. **같은 일이 주문서에서 '진행'이면 손대지 않는다** — `core/orders/<앱>.md`에 같은 내용 주문이 `[상태: 진행…]`이면 편지 할 일을 하지 않고, 편지에 `처리: <시각> 신호 수신기 — 주문 <번호> 진행 중이라 건너뜀`을 적고 done/으로 옮긴다.
5. **화~토 04:20~08:45 KST에는 발행 저장소에 쓰지 않는다** — news-data·news·seoks·허브 chart/·desk/·core/bridge. 그 시간에 깨워졌으면(감시가 미루지만 손으로 부른 경우) 2번처럼 `미룸` 줄만 더하고 inbox에 둔다.
6. **정기 예약 쪽** — 각 앱 정기 예약은 시작할 때(발행 예약은 발행을 마친 뒤) `core/signal/<자기 앱>/inbox/*.md` 중 `미룸:` 줄이 있는 편지를 그 예약 절차 안에서 처리하고 `처리:` 줄을 더해 done/으로 옮긴다(앱 지침에 한 줄씩: news-data EDITOR.md·WEEKLY.md, core/bridge/RUN.md, chart/SAYO.md, seoks DAILY.md, top100-work doc/실적갱신_절차.md, 주문서 실행기 core/projects/hq.md).
7. **감시 쪽 장치(코드)** — 편지 하나 한 번만(`signal_seen.json`, 부른 즉시 기록), 감시 하나만 돎(실행기 job 잠금 + `state/locks/signal-watch-self.lock`), 같은 실행 안에서도 앞서 부른 기록을 세어 간격·상한을 지킴, 푸시 감지(watch)와 10분 cron이 같은 편지를 두 번 부르지 않음(같은 잠금·같은 장부).
