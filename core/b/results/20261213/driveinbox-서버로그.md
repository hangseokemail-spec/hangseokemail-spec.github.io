# drive-inbox 2시간 늦음(12/12 20:55→22:57) — 서버 기록 판정
- 쓴 곳: API 실행기(Claude API) · 2026-12-13 01:50 KST · 읽기만(jobs.json·runner.py 손대지 않음) · 웹 검색 0 · 원천 호출 0
- 본 것: `/srv/seoks/state/log/2026-12-12.jsonl`(실행기 기록 — `runner_log.jsonl`이라는 파일은 없고 날짜별 jsonl이 그 자리), `/srv/seoks/logs/drive-inbox.log.1.gz`(작업 자체 기록), `state/drive_inbox.json`, `state/state-signal.json`, `core/runner/runner.py`(차례 정하기 부분), `core/dispatch/drive_inbox.py`
- journalctl은 실행기 계정이 adm·systemd-journal 묶음에 없어 열리지 않음(“insufficient permissions”) → 3번은 작업 자체 기록(drive-inbox.log)으로 대신함. 그 기록에는 skip_if 결과(‘건너뜀’·‘목록 실패’)가 모두 찍히므로 빠지는 정보는 없음.

## 판정 한 줄
**④ 그 밖 — 실행기 차례 굶주림.** drive-inbox는 20:20:18(건너뜀) 다음 22:57:01까지 **2시간 37분 동안 한 번도 시작되지 않았다**(skip_if조차 돌지 않아 ‘건너뜀’ 줄도 없음). 작은 자리 막힘(①)도, rclone·드라이브 한도(②)도, 작업 멈춤(③)도 아니다. 같은 시간에 실행기는 다른 작업 140여 개를 돌렸다.

## 1. 실행 기록 (12/12 19:50~23:00, drive-inbox)
| 시각 슬롯 | 시작~끝 | 초 | 결과 | 자리 |
|---|---|---|---|---|
| 19:54 | 19:55:33~19:55:48 | 14 | ok(1장 올림 — Vooy 일감) | big |
| 19:56~20:20 | 2~6분 간격 9번 | — | 건너뜀(skip_if — 일 없음) | — |
| **20:22~22:54** | **기록 없음(시작 0번)** | — | — | — |
| 22:56 | 22:57:01~22:57:21 | 20 | ok(2장 올림 — 두 문서, 수신기 fired 200) | light |
| 22:58~ | 다시 2~5분 간격 | — | 건너뜀 | — |

작은 자리(light)에서 60초 넘게 앉은 작업(20:30~23:00) — 모두 짧고 서로 이어지지 않음:
| 작업 | 시작~끝 | 초 |
|---|---|---|
| late-fill-fresh | 20:41:01~20:43:24 | 142 |
| report-feeds | 21:20:06~21:22:01 | 115 |
| radar-api-card | 21:41:48~21:48:31 | 403 |
| top100-fund | 21:51:15~21:52:16 | 60 |
| report-card | 22:10:35~22:11:48 | 72 |
| report-card-import | 22:25:16~22:26:19 | 62 |
| radar-watch | 22:43:05~22:44:09 | 63(skip) |
| radar-press | 22:47:20~22:48:52 | 91 |
| **report-backlog-gemini** | 슬롯 20:50 → **21:41:17~21:41:24**, 슬롯 22:50 → 22:55:20~22:55:27 | **6초씩** |

→ report-backlog-gemini(mem_mb 60·timeout 110분)는 작은 자리에 오래 앉지 않았다(6초). 오히려 그 자신도 51분 늦게 시작한 **피해자**다.

같은 창의 큰 자리 긴 작업: report-global 20:41:42~21:11:57(1815초, 장부 seoks-ledger 잠금), report-global(once) 21:14~21:19, report-pick 22:03~22:09(407초), report-lens 22:14~22:22(483초, 허브+장부), radar-api-card 22:31~22:38(417초, 허브+장부), agent-tasks 20:22~20:38(996초, 허브).

## 2. state/drive_inbox.json
- 두 문서 ID(1MFNKWLG…·1TKtk6_V…) 모두 seen에 있고, 들어간 때는 **22:57**(파일 수정 시각 22:57, 작업 기록 22:57:01 ‘올림 2장’과 같음). seen 자체엔 시각 칸이 없음.
- metas: `dispatch/hq/20261212-2055-hq-석코노미-1호-GPT-검수·뮤즈-윤문-+-윤문-배치-바꿈.md`(급함 즉시), `…-2059-hq-석코노미-1호-GPT·뮤즈·제미나이-품질-비교-→-일요-정리-안건.md` — 파일 이름의 20:55·20:59는 드라이브 문서 ModTime(drive_inbox.py 339~344줄)이라 ‘문서가 생긴 때’, 올린 때가 아님.
- unmoved `{}` · pending `[]` · tries `0` · 마지막 오류 없음(errs 줄 없음).

## 3. 오류·한도 흔적(journalctl 대신 drive-inbox.log)
- 12/12 20:20~22:57 사이 drive-inbox 줄 **0줄**(‘건너뜀’·‘목록 실패’·rclone 오류 모두 없음).
- 로그 전체(12/5~12/12)의 ‘목록 실패’는 3번뿐: 12/6 03:34(rclone 명령 실패), 12/8 16:08(`rateLimitExceeded`), 12/8 16:20 — 이번 창과 무관.
- idle의 ‘목록 실패 — 건너뜀’은 log_skip false여도 실행기 기록이 아닌 **작업 기록 파일에는** 찍힌다. 이번 창엔 그 줄조차 없으니 skip_if가 불리지 않았다는 뜻.

## 4. 왜 굶었나(runner.py 차례 정하기)
1. **후보 정렬** `(morning_rank, watch·after=0/cron=1, -priority, 슬롯)` — 감시(watch)·뒤 작업(after)은 cron보다 늘 먼저, cron끼리는 priority 큰 순. drive-inbox는 priority **5**(작업 148개 중 6 이상이 72개).
2. **잠금 두 개** — `repo_keys`가 checkouts도 잠그므로 drive-inbox는 **seoks-ledger와 허브 저장소를 둘 다** 잡아야 한다. 거의 모든 작업이 둘 중 하나를 쓰고, 다른 자리 작업이 하나라도 쥐고 있으면 건너뛴다. 이 창 157분 중 두 저장소가 모두 비어 있던 시간은 21.6분(빈틈 35개, 가장 긴 것 65초)뿐이고, 그 빈틈은 앞 순서(감시 작업·priority 높은 밀린 cron)가 먼저 차지했다.
3. **21시 몰림** — 게임 시간(13~21시)에 미뤄 둔 작업과 20:41 report-global(30분)이 겹쳐 signal 줄 전체가 밀렸다: report-backlog-gemini 51분, now(22:10 슬롯) 48분, disk-watch 45분, index-watch 25분 늦음. drive-inbox 슬롯은 ‘가장 최근 슬롯’으로 계속 바뀌어 사라지진 않지만, 늘 줄 맨 뒤에 섰다.
4. 12/11 20~22시에도 같은 모양(시간당 2·0·3번)이 있었다 — 저녁마다 되풀이될 가능성이 높다.

## 대안(고칠지는 전략실이 정함)
- **A(가장 작음)**: drive-inbox priority 5→9 + `checkouts`의 허브를 잠금에서 빼는 표시(허브엔 `core/dispatch/log.jsonl` 한 줄만 쓰니, 그 커밋은 따로 줄 세우기) → 잠금 하나만 필요해져 빈틈 대부분에 들어감.
- **B**: ‘즉시’ 급함 문서가 생기면 watch처럼 다루기 — 예를 들어 drive-inbox를 cron 대신 watch 후보(0순위)로 넣거나 `bypass_cap` 같은 급행 표시.
- **C**: runner 밖 별도 2분 타이머(systemd, rclone 목록만 — 30~60MB)로 빼고 실행기에는 ‘올림’ 때만 줄 세우기(`runner.py queue drive-inbox`).
- **D(감시)**: watchdog에 ‘drive-inbox last_start가 15분 넘게 안 바뀌면 알림’ 한 줄.
