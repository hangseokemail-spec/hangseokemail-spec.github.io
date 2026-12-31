# 서버 실행기 `core/runner/` — 깃허브 Actions 대신 아마존 서버가 돌린다

> **처리 순서(12/25 석스님 11:27 "이 컴이 켜 있으면 모든 처리 작업의 1순위는 이 자체 컴이야. 서버는 이 컴이 꺼 있을때만")**: 집 PC → 노트북·학교 PC → 서버. 원본 규칙은 `core/home/README.md` 맨 위 절, 작업마다 판정 `core/home/plan.json`.

> **12/10 석스님**: 서버 메모리를 늘리지 않는다 — 700MB를 넘을 계산·OOM 난 계산·게임 시간의 큰 한 번짜리는 `core/heavy/`(깃허브 Actions)로. Actions는 서버가 멈출 때의 예비이기도 하다(정기 반복은 넣지 않음).

**2026-11-28 선생님 결정(14:36~14:40, 새 판)**: 깃허브는 코드·자료 창고로만 쓴다(Actions·Pages 안 씀). **아마존 서버(3.34.169.45, 서울, 구구탑과 같이 씀)가 시계·계산**, 화면은 Cloudflare(seoks.app), 글·판단은 계정 A Claude 예약. 서버 첫 설치는 구구탑 프로젝트가 한 번 하고, 그 뒤 서버는 **1분마다 허브를 당겨 이 폴더의 `jobs.json`을 읽고 스스로 맞춰 돈다** — 지휘 본부는 작업표만 고친다(클라우드에서 서버 SSH 불가). 주문 O-hq-5(조사)·O-hq-7(실행기). 조사 첫 판·잰 시간: `core/ops/actions-fallback.md`.

## 0. 2GB 모드 (2026-11-29 주문 O-hq-15 — 선생님 06:41 "아마존 서버 2g로 업데이트 했어… 최대 메모리를 쓰는 타임이 몰리지 않게만". 예전 1GB 모드 O-hq-9)
서버: Lightsail **2GB RAM · 2 vCPU**, 게임(:80)·Caddy(:443)·Nova(:8787) 상주(11/29 06:41 재시작 뒤 셋 다 200). 아이들 게임 시간 **13:00~21:00(주말 포함)**, 21시 뒤로는 게임 없음.
- **자리 둘**: 큰 자리(잠금 `server`, 타이머 `seoks-runner@all`) — 무거운 작업을 포함해 한 번에 하나. 작은 자리(잠금 `light`, 타이머 `seoks-runner@light`) — 예상 최대 메모리 `mem_mb`가 `server.light_mb`(100MB) 아래이고 heavy가 아닌 작업만, 큰 자리와 동시에 하나까지(`light_slots` 0이면 끔). `mem_mb`가 없으면 작은 자리에서 안 돈다.
- **겹침 막기**: 같은 저장소 폴더는 한 작업만(저장소 잠금 `repo-<저장소>@<갈래>` — 감시 확인·실패 회신도 지킴), 같은 작업은 한 번에 하나(작업 잠금). 상태 파일은 상태 잠금(`state`) 안에서만 읽고 쓰고, 작업이 끝나면 다시 읽어 그 작업 칸만 고친다. 다른 작업이 자리를 쓰는 동안 지나간 시각은 끝난 뒤 한 번 줍는다(최대 12시간, 자리마다 `last_eval`·`last_eval_light`).
- **멈춤 막기(12/19 — tick이 상태 잠금을 쥔 채 멈춰 배포가 4시간 선 뒤)**: 원격 확인은 잠금 밖에서 한꺼번에, 작업 하나의 차례 보기는 45초(감시 하나마다 +10초), 전체는 120초를 넘으면 놓고 다음 차례에 이어서. 상태 잠금은 90초만 기다림. 허브 감시는 조종 사본(root/hub)으로 봐서 저장소 잠금이 필요 없음. 아침 창(`server.heavy_guard`)에 시작한 heavy는 30분 넘으면 끊고 21:00 뒤로. 배포가 30분 넘게 밀리면 `deploy-watch`가 hq에 급한 편지. 시험 `python3 core/runner/test_tick_guard.py`. 실행 기록의 `cpu_s`가 작업별 CPU 초(서버 CPU 크레딧을 무엇이 쓰나).
- **무거운 작업 시각 분산**: `mem_mb` ≥ `server.heavy_mb`(200)인 시각표 작업은 같은 10분 칸에 둘 이상 두지 않는다. 점검 `python3 core/runner/memgrid.py`(겹침 수), 표 `--table`. 11/29에 06:37 배포 → 06:47, TOP100 06:40 → 06:52, Picker 예비 07:30 → 07:45로 옮겨 겹침 6 → 0(발행 사슬 06:30 풍향계·07:00 Paper·07:30 SEOKONOMY·08:30 Bridge와 텔레그램 03:40·유튜브 04:31·레딧 05:30은 그대로 — 그 뒤 배포는 감시 배포가 바로 함).
- **아침 순서**(06:00~08:45, `server.morning.order`): 풍향계(keys-work) → Picker(chart-daily·flags) → Paper 수집(nd-close·gemini-tasks·collect·research…) → Bridge → 배포. 목록에 없는 작업은 그 뒤. 두 자리 모두 이 순서로 고른다.
- **화면과 로그인 먼저**(12/30, `server.guard`, `pressure.py`): 서버가 눌려 로그인이 느리면 큰 작업을 새로 시작하지 않고(최대 20분), 도는 작업은 15초 세웠다 15초 돌린다(한 작업에 4분까지, 그만큼 시간 한도도 늘림). 작업 하나가 메모리와 스왑을 800MB(작업 칸 `mem_cap_mb` 먼저) 넘게 쓰면 끊고 21:30에 한 번 다시. 아침 발행 창에는 쉰다. 기록의 `used_mb`·`paused_s`. 시험 `test_pressure.py`. 밤낮 한도도 1250/1400M에서 1000/1200M으로 줄임.
- **시간대 한도**(`server.mem`, root 도우미 `seoks-memmode`가 1분마다 `seoks.slice`에 건다 — 두 자리 합계): 21:00~13:00 MemoryHigh 1250M / MemoryMax **1400M**, **13:00~21:00(게임 시간) 620M / 700M**. `heavy: true` 작업은 게임 시간에 시작하지 않고 21시 뒤로 미룬다. `not_during`(예 04:20~08:45) 창에는 그 작업을 시작하지 않는다.
- **메모리 넘침**: 본부 작업 `OOMScoreAdjust=+500`, 게임·Caddy·Nova `-500`(서비스 drop-in + 1분마다 `/proc` 값 확인 — 서비스 파일 본문·재시작 없음). 본부 작업이 OOM으로 죽으면 한 번 다시(게임 시간이면 21시 뒤).
- **메모리 늘리기**: zram(zstd, 메모리 **50%** — 2GB면 약 1GB, 스왑 순위 100) → 디스크 스왑 2GB(`/swapfile-seoks`, 순위 10), `vm.swappiness=60`·`page-cluster=0`(`server.zram`). 1GB 때는 75%·80. 이미 zram이 켜진 서버는 그대로 두므로 크기를 바꾸려면 `sudo swapoff /dev/zram0 && sudo zramctl --reset /dev/zram0 && sudo /usr/local/sbin/seoks-zram`.
- **기록**: 작업마다 `rss_mb`(가장 큰 프로세스 — wait4)·`cg_mb`(그 자리 서비스 묶음 최고치, 캐시 포함 — 2초마다)·`seat`(big·light)를 실행 기록(runner_log.jsonl)에, 지금까지 가장 컸던 값 `mem_peak`를 runner_status.json에. 작업표 `mem_mb`(예상, `mem_src`에 근거)는 서버 첫 주 `mem_peak.rss_mb`로 고친다.
- **메모리 시험**: `probe-mem`(11/29 11:00 한 번, 늦게 서면 21:00~23:30) — 텔레그램·레딧(Gemini 무료 키) 수집을(유튜브는 O-hq-19로 뺌) 실제로 한 번씩 돌려 단계마다 peak RSS·초·막힘 낌새를 `core/ops/probe_mem.json`에(`memprobe.py`, 모은 자료는 커밋 안 함). 통로 상태만 보는 `probe-social`(11:30)과 짝.
- **저장소 한 벌**: `/srv/seoks/repos/all/<저장소>@<갈래>`. news-data는 `/data/drafts/`를 안 받는다(sparse, `server.repos`).
- **장중 고리 → 한 번씩**(1GB 때 정함, 그대로): chart-live·top100-quotes는 장중 30분마다 한 번(몇 초)씩. 장 밖이면 `checks.py us-closed`로 건너뜀.
- **어디서 돌까**: 모든 작업에 `where`(`server`). `cloud_candidate`가 적힌 것은 클라우드로 옮길 수 있는 후보 — 지휘 본부가 `where: "cloud"`로 바꾸면 서버는 그 작업을 안 돌린다.

### 잰 메모리 (11/28 클라우드, cgroup v1 750MB 한도로 1GB 흉내 — `mem_measured` 칸. 2GB 모드의 예상값은 작업표 `mem_mb`)
| 작업 | 가장 큰 프로세스 RSS | 묶음 최고(캐시 포함) | 걸린 시간 | 게임 시간 350M | 비고 |
|---|---|---|---|---|---|
| chart-daily | **294MB** | 671MB | 152초 | 350M 한도로도 143초에 끝남(캐시만 줄어듦) | 가장 큼(lightgbm·pandas). heavy |
| top100-daily | 198MB | 201MB | 35초 | 들어감 | heavy(아침만) |
| deploy-site | 모으기 174MB + wrangler 198MB | 166MB(직접) / 308~750MB(npx) | - | 아슬아슬 | 깔린 wrangler를 바로 부르게 고침(deploy_cf.py), NODE_OPTIONS 256MB. 올리기 단계는 키가 없어 못 잼 |
| bridge-model | 25MB | 26MB | 1초 | 들어감 | |
| stock-fund | 19~38MB(국내 파일 2.4MB) | - | 액션 1~18분 | 들어감 | 길어서 heavy(서버 잠금) |
| stock-data | 실적 38MB(시세는 클라우드에서 네이버가 막혀 못 잼) | - | 약 1분 | 들어갈 것으로 봄 | 넘치면 OOM 재시도로 21시 뒤 |
| nd-collect · nd-research-gpt · keys-work | (키 없어 못 잼) | - | 액션 9~11분 · 5~8분 · 20초~2분 | - | 서버에서 첫날 runner_log의 rss_mb로 채움 |
| nd-telegram (O-hq-13) | 추정 120~250MB | - | 추정 2~5분 | 시각표상 안 돎(03:40) | Telethon + PDF 한 개씩 메모리에서(최대 15MB·리포트방 40MB). 첫날 rss_mb로 채움 |
| ~~nd-youtube (O-hq-13)~~ **꺼짐 O-hq-19(11/29)** | - | - | - | - | 신문이 유튜브를 더 쓰지 않음(선생님 11/29) |
| nd-reddit-gemini (O-hq-13) | 추정 40~70MB | - | 최대 10분 | 시각표상 안 돎(05:30) | 05:52에 끊음 |
| probe-social (O-hq-13 시험) | 37MB(이 세션, 키 없이) · 세션까지 추정 80~120MB | - | 몇 초 | 들어감 | 11/29 한 번 |
| backup-repos (O-hq-14) | 추정 100~250MB(팩 스레드 1·창 64MB) | - | 첫날 전체 거울 1~2분(news-data 216MB 10초) · 그 뒤 몇 초 | heavy | 커밋 없음 |

## 1. 어떻게 도나
```
systemd 타이머 seoks-runner@all.timer(큰 자리)·seoks-runner@light.timer(작은 자리) — 1분마다
  └ /srv/seoks/bin/seoks-tick <줄>      ← 실행기 코드가 깨져도 5분마다 허브를 다시 당김
      └ runner.py tick --lane <줄>
          ① 허브 당기기(/srv/seoks/hub, 50초에 한 번) → requirements.txt가 바뀌었으면 venv에 설치
          ② jobs.json 읽기 → 그 줄의 차례인 작업 찾기(시각표·감시·뒤 잇기·줄 세움·깨우기 파일)
          ③ 한 번에 하나씩: /srv/seoks/repos/<줄>/<저장소>@<갈래> 를 최신으로(얕게 받고 이어 받기) → cmd → 바뀐 것만 커밋 → pull --rebase → push
          ④ /srv/seoks/state/log/<날짜>.jsonl 에 한 줄(작업·시각·성공·초) → runner-log 작업이 하루 한 번 허브 core/ops/runner_log.jsonl 로
```
- **줄(lane)** = 예전 깃허브 concurrency 묶음. 2GB 모드에서는 큰 자리 하나·작은 자리 하나로 돈다(0절). 지금 줄 9개: `main`(Picker·Stock·TOP100·Bridge) `slow`(얼리기·국내 실적) `seoks`(풍향계) `paper`(Paper 수집·스크리닝) `codex`(GPT 작업) `quick`(Paper 마감·Gemini — 편집국이 부름) `signal`(주문 색인·판단 기록·신선도·배포·기록) `live-chart` `live-top100`(장중 고리).
- 모든 작업은 `seoks.slice` 안: 메모리 상한(0절 시간대 한도), CPU 몫 20(구구탑보다 뒤), nice 15, 입출력 idle, OOMScoreAdjust +500.
- **같은 날 성공했으면 건너뜀**(`daily: true` — 예비 시각용), 작업 줄 잠금(flock), **2번 연달아 실패하면** `core/orders/replies/`에 회신 한 장(`fail_reply_after`로 바꿈) — `retry` 칸이 있는 작업은 재시도를 다 쓴 뒤 hq 편지 한 장만(2절). 비밀값이 없으면 실패가 아니라 `skip-secret`으로 적고 건너뜀.
- **꺼졌다 켜지면**: `daily` 작업은 그날 0시부터(`late_ok_min`을 적어 둔 daily는 그만큼 자정 전 시각도 — 23:40 fusion-score가 자정을 넘겨 밀려도 줍고, 그 회차 성공은 어제 몫으로 적음, 12/19), 나머지는 `late_ok_min`(기본 90분) 안의 놓친 시각을 **한 번** 줍는다. 처음 설치한 날은 지난 시각을 줍지 않고 기록만 한다.
- 실행 환경은 Actions 흉내: `TZ=UTC`, `GITHUB_WORKSPACE`·`GITHUB_OUTPUT`·`GITHUB_EVENT_NAME`, 그리고 `RUNNER_SLOT`(KST HH:MM)·`RUNNER_DOW`(1=월…7=일)·`RUNNER_WHY`(cron·watch·after·queue·manual)·`RUNNER_CHANGED`·`RUNNER_TMP`·`RUNNER_CACHE`(시세 캐시가 남아 매번 처음부터 안 받음).

## 2. `jobs.json` 칸
| 칸 | 뜻 |
|---|---|
| `name` `workflow` | 작업 이름 · 옮겨 온 워크플로 파일(신선도 감시 '다시 돌리기'가 이 이름으로 찾음) |
| `lane` `priority` | 줄 · 같은 때 차례가 겹치면 큰 수 먼저 |
| `repo` `branch` `cwd` | 저장소(hangseokemail-spec/…)·갈래(기본 main)·cmd를 돌릴 폴더 |
| `checkouts` | 같이 받을 저장소 `{repo, branch, link}` — link 자리에 바로가기(예 top100 data 갈래를 `d`로, 배포의 `{tmp}/src/news`) |
| `cron` | **KST** 5칸(분 시 일 월 요일, 요일 0·7=일). 워크플로의 UTC를 옮겨 적음 |
| `daily` `late_ok_min` | 하루 한 번 성공이면 그날 남은 시각은 건너뜀 · 늦게 깨었을 때 줍는 한도(분) |
| `watch` | `{repo, branch, paths, exclude}` — 그 경로 내용이 바뀌면 돎(워크플로의 push 트리거, 예 news-data `.github/triggers/close`). 폴더 이름만 써도 그 아래 파일 전부(12/1 — 그 전에는 글롭 없는 폴더 이름이 파일에 안 맞아 notify-relay·xcheck가 한 번도 안 돎, O-hq-12월2일준비) |
| `after` | 이 작업들이 성공하면 바로 이어 돎(`이름:changed`면 그 작업이 실제로 올렸을 때만) |
| `after_skip_why` | 앞 작업이 이 이유(`watch`·`cron`·`manual`·`queue`…)로 돌아 성공했으면 따라 돌지 않음 — 상태의 `last_ok_why`를 봄(11/29, chart-api-sayo-auto는 `["watch"]`) |
| `skip_if` `skip_on` | 이 명령이 0으로 끝나면 '이미 됨'으로 건너뜀 · 어떤 이유일 때만 볼지(기본 cron·after·queue·once — 12/11 검수 12로 once 더함, `--dry`가 평가 안 되는 잡을 경고) |
| `cmd` `finally` | bash 줄들(`set -eo pipefail` 한 스크립트로) · 성공·실패와 상관없이 마지막에 |
| `env` `env_opt` `env_map` `vars` | 꼭 필요한 비밀값 이름 · 있으면 넣는 이름 · 다른 이름으로 넣기(`GITHUB_TOKEN←GH_TOKEN`) · 비밀 아닌 고정값 |
| `timeout_min` | 시간 한도(넘으면 묶음째 끔) |
| `commit` | `{paths, message, always, theirs, checkout, post, message_cmd}` — 바뀐 것만 커밋·올림. 칸이 여럿이면 모두 커밋한 뒤 한 번에 올림(12/24, 시험 `test_commit_push.py`). message 안 `{kst_date} {kst_hm} {utc} {utc_date} {out:이름|기본}` |
| `min_gap_min` `max_per_day` | 감시·뒤 잇기로 도는 횟수 조절(배포: 5분 간격·하루 30번 + 정시 6번 — 12/1 10→30) |
| watch 칸의 `gap_min` | 그 감시만 바뀌었을 때의 간격(분). 배포: 화면·코드 5분, 자료만 바뀐 것 30분(12/19). 여러 칸이 밀렸으면 가장 짧은 것 |
| `own_clone` | 그 작업만 쓰는 저장소 사본을 따로 둠(값은 이름) — 긴 작업이 저장소 잠금을 쥐어도 안 기다림(배포 12/19 · 장부를 쓰는 짧은 중계 넷은 `relay` 한 벌을 함께, 12/22) |
| (tick 하드 한도) | 작업표 칸이 아니라 실행기 기본 동작(12/22 `TickGuard`) — 작업은 `timeout_min`+5분, 작업 밖 단계는 5분(허브 당기기 25분). 넘으면 쥔 잠금을 `state/tick_guard.jsonl`에 적고 정리하며 끝냄, 정리도 60초 멈추면 프로세스를 바로 끝냄 |
| `light_if` | 큰 작업을 작은 자리에서도: `{big_busy_min, stale_min, free_mb}` — 큰 자리가 그만큼 막혔거나 마지막 성공이 그만큼 지났고 남은 메모리가 그 이상일 때. 도는 동안 큰 자리는 `heavy_mb` 이상 작업을 새로 시작 안 함 |
| `skip_if_pre` | `skip_if`를 저장소 맞추기 전에 봄(허브 조종 사본에서, 비밀값 없이) — 자주 도는 작업의 git 호출을 아낌 |
| watch 칸의 `bypass_cap: true` | 그 감시가 바꾼 것이면 정시 창 밖이어도 `min_gap_min`·`max_per_day` 없이 바로 돈다(배포: news 전체·허브 `desk/**`·`core/bridge/editions/**` — 수정판·발행 푸시, 12/1 O-hq-12월1일판단). 한도로 밀린 감시 몫은 다음 감시 변화와 합쳐 둔다 |
| `fast_watch` | 정시 창 빠른 감시 `[{repo, days, from, to, every_s, offset_s}]` — 그 창(KST)에는 tick 사이에도 `every_s`(30초)마다 `:05`·`:35`에 그 저장소 머리를 보고, 바뀌면 `min_gap_min`·`max_per_day` 없이 곧바로 돈다(두 자리 중 먼저 깬 쪽 하나 — 잠금 `fast`, 기록 `why: fast`·`seat: fast-big/light`). 배포: 화~토 06:25~06:35 seoks · 06:55~07:05 news · 08:25~08:35 허브, 토 07:25~07:35 news(O-hq-액션서버 11/29) |
| `author` | 커밋 신원(없으면 저장소 기본 — news-data·news는 seoks-paper-bot, 나머지 hangseokemail-spec) |
| `enabled` `note` `need_1201` `tested` | 꺼 둠 · 메모 · 12/1 아침에 꼭 필요한가 · 잰 시간 |
| `wake_dir` | 깨우기 표시 폴더(실행기 뿌리 기준, 예 `state/picker/wake`) — 다른 서비스가 파일을 두면 그 작업을 줄 세움(마지막 시작보다 새 표시만). 작업이 집으면서 지운다(O-picker-받는곳 11/29) |
| `once` `once_until` | 일회성: 그 시각(KST) 뒤 한 번만(성공·실패·비밀값 없음 모두 한 번), once_until 지나면 안 돎. once 값을 바꾸면 다시 한 번 — O-hq-13 시험 작업  **꼭 돌아야 하는 한 번 작업은 once를 쓰지 않는다**(12/20 석스님 결정 — 12/19 brain-fallback-off-1219·12/20 brain-week1이 실행 기록 없이 놓침): `cron`에 여러 시각(예 그날 09:10·12:10·15:10·18:10) + `skip_if`='[ "$(TZ=Asia/Seoul date +%F)" != "그날" ] \|\| test -s <결과 파일>'(날짜 창 밖이거나 결과가 이미 있으면 0=건너뜀) + `late_ok_min`. 시험·관찰처럼 놓쳐도 되는 것만 once |
| `nice` | 그 작업만 더 양보(0~19, 서비스 기본 Nice=15보다 낮게는 못 내림) |
| `log_skip` | `false`면 skip_if로 건너뛴 실행을 실행 기록(runner_log)에 남기지 않음 — 자주 도는 감시용(signal-watch, O-hq-16) |
| `retry` | `{times, every_min, until}` — 실패하면 every_min분 뒤 다시(최대 times번, until "HH:MM" KST 그날까지). 끝까지 안 되면 `core/orders/replies/` 회신 대신 `core/signal/hq/inbox/<시각>-서버-<작업>-재시도끝.md` 편지 한 장(다음 정기). 재시도 중엔 연달아 실패로 세지 않음(O-hq-군살빼기 12/3 — 키·원천 재시험을 클로드 회신 대신 서버가) |
| `heavy` `not_during` | 게임 시간(13~21시)에 시작 안 함 · 이 창(`[["04:20","08:45"]]`)에 시작 안 함 — 둘 다 풀리는 시각까지 미룸 |
| `where` `where_why` `cloud_candidate` `mem_measured` | 어디서 돌까(`server`·`cloud` — cloud면 서버는 안 돌림) · 서버여야 하는 까닭 · 클라우드로 옮길 수 있는 까닭 · 잰 메모리 |
| `mem_mb` `mem_src` | 예상 최대 메모리(MB, 가장 큰 프로세스) · 그 근거(잼/추정) — 작은 자리 여부·무거운 작업 시각 분산에 씀 |
| (맨 위) `server` | 2GB 모드 설정: `game_hours`·`mem`(night·game의 high·max)·`light_mb`·`light_slots`·`heavy_mb`·`zram`·`morning`(from·to·order)·`oom_retry`·`repos`(sparse_exclude)·`protect_ports`(기본 80·443·8787) |

## 3. 옮긴 작업 전부 (워크플로 39개 + 배포·기록·백업 — 9개 저장소, news·guru13f·top100-work는 워크플로 없음. 11/29 O-hq-13: collect.yml을 텔레그램·유튜브·레딧·나머지 넷으로 나눔)
비밀값은 이름만. 잰 시간은 11/28 클라우드 작업 환경(첫 판 실행기 `core/ops/actions-fallback.md`와 이 실행기 `--run`).

| 작업(줄) | KST 시각 / 트리거 | 하는 일(cmd 요약) | 비밀값 | 외부 주소 | 커밋 | 12/1 아침 | 잰 시간 |
|---|---|---|---|---|---|---|---|
| chart-daily(main) | 화~토 06:35·07:45(예비), chart-live 끝나면, chart/tools 바뀌면 | fetch.py → engine.py --daily → top10_hist → sayo daily | - | Yahoo query1 | chart/data·db/log·db/top10 | **꼭** | 2.5분(첫 판) · 110초(이 실행기, 시세 캐시 처음) |
| chart-sayo-flags(main) | chart-daily 뒤 | sayo.py flags(O-picker-4) | - | - | chart/data/sayo/flags.json | 좋음 | 6초(wip/runner-test 564f329) |
| chart-api-sayo-auto(main) | chart-daily 뒤 | sayo_api.py claim·auto(설정·키 없으면 건너뜀) | ANTHROPIC_API_KEY | api.anthropic.com | chart/data/sayo·db/sayo·db/api | 아니오(10:17 예약) | - |
| chart-api-sayo-weekend(main) | 토·일 13:17 | sayo_api.py auto weekend — 주말 네 명 확정 하루 2 + 상위 100 빈 종목 처음 판정 하루 6(설정·키 없으면 건너뜀, 11/29 Picker 편지) | ANTHROPIC_API_KEY | api.anthropic.com | chart/data/sayo·db/sayo·db/watch.json·db/api | 아니오 | 60MB |
| chart-api-sayo-seed(main, 꺼짐 — redo가 대신) | 깨우기만(kick/chart-api-sayo-seed.txt) | sayo_api.py auto seed — 상위 100 빈 종목 처음 판정 한꺼번에(11/29 Picker 편지, 설정·키 없으면 건너뜀) | ANTHROPIC_API_KEY | api.anthropic.com | chart/data/sayo·db/sayo·db/watch.json·db/api | 아니오 | 60MB |
| chart-api-weekly(main) | 토 10:43·14:13 | weekly.py prep → weekly_api.py run | ANTHROPIC_API_KEY | Yahoo, api.anthropic.com | chart | 아니오 | - |
| **chart-api-sayo-request**(main) | 화면 단추 → 서버 받는 곳(아래 8절) → `wake_dir` 표시가 생기면 1분 안(화~토 04:20~08:45엔 시작 안 함, 요청은 줄에 남음) | picker_api.py work — 요청마다 (묵었으면 그 종목 계산) → sayo_api.py one → api_commit.py, 상태는 요청 파일 | (ANTHROPIC_API_KEY — 없으면 요청마다 error no-api-key) | Yahoo, api.anthropic.com | chart/data·db/sayo·db/watch.json·db/api | 아니오 | 작업공간 --simulate 시험(11/29) |
| chart-live(live-chart) | 장중 30분마다(22~06시 :02·:32, 장 밖이면 건너뜀) | live.py 한 번(1GB 때 정함 — 예전 6시간 고리 live_loop.py) | - | Yahoo | chart/data/live.json | 아니오 | 몇 초 |
| bridge-model(main) | 화~토 07:25·09:15 | core/model/engine.py | (GH_TOKEN → GITHUB_TOKEN, 공개 주소 404 대비) | Yahoo, 풍향계 wind.json | core/model/* | **꼭** | 4초 |
| core-fresh(signal) | 화~토 06:45·07:40, 일 08:40, 평일 13:10, 화~토 00:15·02:15, core/kick/core-fresh.txt | check.py·punctuality.py, 늦은 작업 줄 세우기 | GH_TOKEN → GITHUB_TOKEN | api.github.com | core/fresh/status.json·punctuality.jsonl | 좋음 | 4초 |
| fresh-ready(signal) | 화~토 04:50·06:12·06:25·06:50 | core/fresh/ready.py --retry — 아침 재료 준비표(항목별 ok/late/missing/bad), 빠지거나 빈 것은 그 작업을 하루 한 번 다시 줄 세움(O-hq-재발방지 12/1) | GH_TOKEN → GITHUB_TOKEN | api.github.com | core/fresh/ready-<날짜>.json | 좋음 | 수 초 |
| morning-audit(signal) | 화~토 07:15·08:40 | core/fresh/ready.py --audit — 준비표 + Paper 발행·굳힘 뒤 들어온 재료(수정판 후보)·Bridge 발행. 문제면 core/signal/hq/inbox/<날짜>-<시각>-아침점검.md(높음=급함: 즉시). 표에 handled가 있으면 편지 안 씀 | GH_TOKEN → GITHUB_TOKEN | api.github.com | ready-<날짜>.json·hq 편지 | 좋음 | 수 초 |
| core-decisions(signal) | 매일 07:35, core/decisions/*.jsonl | decisions.py all(문제면 회신, 이슈 대신) | - | - | due.json·scoreboard.json | 미룸 | 1초 |
| core-orders(signal) | core/orders/*.md 바뀌면 | orders_index.py | - | - | core/orders/index.json | 좋음 | 1초 |
| stock-data(main) | 화~토 06:40, 월~금 16:50, 일 07:10(전체), stock/tools 바뀌면 | fetch_data.py → fetch_fund.py --us-only | (SEC_UA 값) | Yahoo q2, 네이버, FRED csv, SEC, stooq | stock/data | **꼭** | 약 1분(첫 판) · 이 실행기 시험은 클라우드에서 네이버가 막혀 실패(서울 서버는 닿음) |
| stock-fund(slow) | 일 21:20·23:50·월 02:20(주 1회 세 토막, heavy) | fetch_fund.py --kr-only 80분·9000회씩 이어 받기(스스로 최신 위에 올림) | DART_API_KEY | opendart.fss.or.kr | stock/data/fund·meta.json | 아니오 | 액션 1~18분 |
| stock-add-ticker(꺼짐) | 깃허브 이슈 | - | - | - | - | 아니오 | extra_tickers.txt 푸시로 대신 |
| keys-work-auto(seoks) | 화~토 06:05·06:20·06:35·06:50·07:10·07:40 | actions_run.py auto 예약(멱등) | FINVIZ_AUTH, FRED_KEY, ONESIGNAL_KEY | elite.finviz, api.stlouisfed, 네이버 | data | **꼭** | (키 없음) |
| keys-work-signal(seoks) | .github/triggers/*, data/manual.json | 신호 파일대로 auto·recalc·check·collect·notify·factors | 위 셋 | 위와 같음 | data | **꼭**(05:56 해설 작업의 auto 신호) | (키 없음) |
| freeze(slow) | 화~토 07:20·08:50·10:20(예비), 토 08:40, 일 12:20, freeze/kick.txt | freeze.py + 평일 아침 finviz_snap.py, 태그 f-날짜 | GH_TOKEN → SRC_TOKEN, (FINVIZ_KEY·FINVIZ_AUTH) | github, elite.finviz | snap | 좋음 | 13초(Finviz 빼고) |
| top100-daily(main) | 화~토 06:52(11/29 06:40에서 — 06:47 배포와 칸 나눔), top100-quotes 끝나면 | update_daily.py·update_quotes.py → data 갈래 | - | Yahoo | top100 data 갈래 | **꼭** | 29초(이 실행기) |
| top100-quotes(live-top100) | 장중 30분마다(chart-live와 같음) | update_quotes.py 한 번 → data 갈래(1GB 때 정함 — 예전 6시간 고리) | - | Yahoo | data 갈래 | 아니오 | 몇 초 |
| top100-admin(꺼짐) | 깃허브 이슈 | - | - | - | - | 아니오 | - |
| nd-telegram(paper) | **매일 03:40**(O-hq-13) | collect_telegram.py(사용자 세션 Telethon, 잠긴 config/tg_session.enc) | TG_API_ID, TG_API_HASH | 텔레그램 MTProto | data/raw/<날>/telegram.json·dialogs.json | **꼭** | (키 없음) |
| nd-collect(paper) | triggers/collect(편집국 04:26~04:28), 예비 매일 04:40(finviz.json 있으면 건너뜀) | (텔레그램은 03:40이 없을 때만) Finviz·종목·실적·시장·Gemini 뉴스 — 단계마다 실패해도 다음으로 | FINVIZ_API_KEY, (GEMINI 둘·TG 둘) | elite.finviz, Yahoo, googleapis | data/raw·data/ops/api_log.jsonl | **꼭** | (키 없음) |
| ~~nd-youtube(paper)~~ **꺼짐(O-hq-19, 11/29 선생님 "유튜브 빼자" — 12/1 호부터 신문에 유튜브 없음, Gemini 비용 0)** | ~~화~토 04:31~~(O-hq-13, nd-collect·nd-research-gpt 뒤에 이어 돎, 05:25에 끊음) | collect_youtube.py — YouTube Data API 검색·조회수 → Gemini가 영상 주소로 요약 | GEMINI_API_KEY, YOUTUBE_API_KEY, (GEMINI_RESEARCH_KEY) | googleapis(서버가 유튜브 화면·자막을 긁지 않음) | data/raw/<날>/youtube.json | 아니오(꺼짐) | (키 없음) |
| nd-reddit-gemini(paper) | **화~토 05:30**(O-hq-13, 05:52에 끊음) | reddit_research.py gemini — Gemini + 구글 검색(레딧 직접 안 긁음). 오늘 finviz.json 없으면 먼저 받음 | GEMINI_API_KEY, (GEMINI_RESEARCH_KEY·FINVIZ_API_KEY) | googleapis | data/raw/<날>/reddit_gemini.json | 있으면 좋음(GPT 레딧은 nd-research-gpt) | (키 없음) |
| nd-research-gpt(codex) | 매일 04:40, triggers/research-gpt | Codex 인증 풀기 → research_gpt.py·reddit gpt → 다시 잠금 | TG_API_ID, TG_API_HASH | chatgpt.com | config/codex_auth.enc·data/raw | **꼭** | (키 없음) |
| nd-screen(paper) | 토 06:07, triggers/screen | screen_weekly.py | FINVIZ_API_KEY | elite.finviz | data/raw | 토요일 | - |
| nd-close(quick) | triggers/close | 시장·Finviz·종목·실적 마감 숫자 | FINVIZ_API_KEY | elite.finviz, Yahoo | data/raw | **꼭**(편집국이 부름) | - |
| nd-gemini-tasks(quick) | triggers/gemini-tasks | gemini_tasks.py 날짜 파일 | GEMINI_API_KEY, YOUTUBE_API_KEY | googleapis | data/gemini | **꼭**(편집국이 부름) | - |
| nd-research-gemini(quick) | triggers/research-gemini | research_gemini.py(없으면 analyze_gemini) | GEMINI_API_KEY | googleapis 외 | data/raw | 부르면 | - |
| nd-seokscope-gemini(quick) | triggers/seokscope-gemini | 바이오스 Gemini | GEMINI_API_KEY, YOUTUBE_API_KEY | googleapis | data/seokscope | 아니오 | - |
| nd-backfill·nd-calibrate(paper) | triggers/backfill·calibrate | 가중치 계산·판단 자료 | (backfill TG 둘) | Yahoo | data/weights | 아니오 | - |
| nd-cover·nd-chart-art·nd-seokscope-gpt·nd-reddit·nd-codex-test·nd-codex-login(codex) | triggers/<이름> | Codex(GPT) 그림·조사·로그인 | TG_API_ID, TG_API_HASH(+reddit GEMINI) | chatgpt.com | config/codex_auth.enc·data/… | 아니오 | - |
| nd-telegram-login(꺼짐) | triggers/login | QR 로그인 | TG 셋 | 텔레그램 | config/tg_session.enc | 아니오 | QR이 서버 로그에만 찍혀 꺼 둠 |
| etf-* 8개(꺼짐) | - | 폐간(11/28) | - | - | - | 아니오 | 켜지 않음 |
| **deploy-site**(signal) | 저장소 11개가 바뀌면(5분 간격·하루 10번) + **정시 창 30초 감시**(화~토 06:25~06:35 풍향계·06:55~07:05 Paper·08:25~08:35 Bridge, 토 07:25~07:35 SEOKONOMY — 간격·횟수 한도 없음) + 화~토 06:47(11/29 06:37에서 — 06:35 Picker와 칸 나눔)·07:02·08:32, 토 07:32, 매일 13:17·22:17 | deploy_cf.py(Cloudflare Pages seoks) → seoks.app 다섯 주소 200 확인 | CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID | api.cloudflare.com, seoks.app | 없음 | **꼭**(화면) | - |
| probe-social(signal) | **11/29 11:30~12:59 한 번**(서버가 늦게 서면 21:00~23:30, `once`) | probe_social.py — 텔레그램 TCP·세션 인증, YouTube Data API, Gemini 두 키, 유튜브 화면·자막, 레딧 JSON, chatgpt.com, Finviz 상태 코드·건수만 | (TG 둘·YOUTUBE·GEMINI 둘, 있으면) | 위 주소 | core/ops/probe_social.json | - | 이 세션 몇 초 |
| probe-mem(signal) | 11/29 11:00 한 번(늦게 서면 21:00~23:30, 12:45~21:00엔 시작 안 함) | memprobe.py — 텔레그램·레딧 Gemini 수집을 실제로 한 번씩(유튜브 단계는 O-hq-19로 뺌), 단계마다 peak RSS·초·막힘 낌새만 | (TG 둘, GEMINI_API_KEY — 유료 키는 안 넣음) | 텔레그램, googleapis | core/ops/probe_mem.json(모은 자료는 커밋 안 함) | - | O-hq-15 |
| backup-repos(slow) | 매일 03:00(03:35 넘겨 깨면 09:00 뒤로, heavy) | backup.sh daily — 저장소 전부 git 거울 → /srv/seoks/backup/<날짜>/ 하드링크 스냅숏 7일 | (GITHUB_TOKEN — 목록 API만) | github | 없음(backup/last.json) | 아니오 | 거울 약 0.4GB+ |
| etf-us-changes(slow) (O-etf-2·O-etf-3·O-etf-4) | 평일 20:10(다음 아침 발행일 파일) · 평일 21:40·화~토 03:30(`--if-late` — 하루 늦은 ETF가 있을 때만 다시, 12/2) · 12/2 07:25 `etf-us-changes-redo-1202` 한 번(12/1 보유 다시) · 씨앗 `etf-us-changes-seed` 11/29 12:40 한 번 | etf-tracker `pipeline/us_changes.py`(checkouts `et`) — 주식형 액티브 ETF의 미국 주식 보유를 ETF마다 직전 보유일과 비교 | 없음 | 네이버·WiseReport·운용사 홈페이지 12집(TIME·ACE·KODEX·KoAct·TIGER·RISE·KIWOOM·SOL·HANARO·에셋플러스·PLUS·마이티 — 키움은 인증서 사슬 오류 때만 크롬)·한투 공개 종목 마스터(dws) | seoks-ledger snap/etf/us_changes/<발행일>.json·us_hold/state.json(얼리기 `keep`) | 꼭 | 추정 5~7분·120MB |
| etf-probe(signal) (O-etf-4) | 깨우기만(허브 `core/kick/etf-probe.txt`) | etf-tracker `pipeline/probe_web.py` — `probe_urls.json`의 운용사 공개 페이지를 서버(서울)에서 GET·보통 크롬으로 열어 봄(클라우드 세션이 못 닿는 곳 찾기) | 없음 | 운용사 홈페이지 | seoks-ledger snap/etf/probe/ | 아니오 | 크롬이면 350MB |
| backup-drive(꺼짐) | 일 09:10 | backup.sh drive — 거울마다 git bundle → rclone 드라이브 AI/Seoks App/백업/<날짜>/ 4벌 | GDRIVE_RCLONE_TOKEN(새 키), (GDRIVE_CLIENT_ID·SECRET) | googleapis | 없음 | 아니오 | rclone 설치·토큰 뒤 켬 |
| signal-watch(signal, 작은 자리) | 허브 `core/signal/*/inbox/*.md`·routes.json이 바뀌면(1분 감시) + 10분마다(미룬 편지만, 할 일 없으면 기록 없이 건너뜀) | signal_watch.py run — 새 '즉시' 편지면 그 앱 예약을 API 트리거로 깨움(O-hq-16, core/signal/README.md) | (SIG_TOKEN_<앱> 11개, 없으면 부를 주소·본문만 로그) | api.anthropic.com | core/signal/hq/inbox(실패 편지)·status.json | - | 5초·20MB(이 세션 --run) |
| drive-inbox(signal, 작은 자리) | 2분마다(할 일 없으면 skip_if가 rclone 목록 한 번 보고 기록 없이 건너뜀) | drive_inbox.py run — 드라이브 `AI/Seoks App/지시함` 문서 → 비공개 seoks-ledger `dispatch/<받는 곳>/` → 원본 `전달됨`으로 → 수신기 한 번 깨움, 장부 `dispatch/회신/<보낸 곳>/` → 드라이브 `회신함/<보낸 곳>/`(O-hq-드라이브감시 12/1, core/dispatch/README.md 1-1절) | (SIG_TOKEN_hq) · rclone 원격 seoks-drive:(seoks 사용자 설정) | Google Drive · api.anthropic.com | seoks-ledger dispatch · 허브 core/dispatch/log.jsonl | - | 작업공간 가짜 rclone 시험(12/1) |
| report-sync(signal, 작은 자리) | 매시 07·37분 | core/reports/drive.py sync — 드라이브 `AI/경제 리포트함/반영 기록` 시트(csv 내보내기)에서 '반영한 앱'이 적혔거나 '드라이브 거절'인 줄의 파일을 리포트함 → `반영완료`로 moveto, 옮김 칸 '서버 옮김'(시트 쓰기가 안 되면 장부만) · 서버가 올린 파일의 시트 줄도 이때. 지우기 명령 안 씀(O-hq-리포트함일원화 12/1) | rclone 원격 seoks-drive: | Google Drive·Sheets | seoks-ledger reports/drive | - | 작업공간 가짜 rclone 시험(12/1) |
| report-gather(slow, 한 번) | 12/1 22:50 뒤 한 번(once, 12/2 03:30까지) | drive.py gather — seoks-ledger `reports/<YYYY-MM>/`·서버 `share/reports/keep`·드라이브 `AI/Seoks App/리포트`·`AI/석스 페이퍼/리포트`(적용완료 → 반영완료) 원문을 리포트함으로 **복사**(같은 md5 건너뜀, 옛 자리 그대로) | rclone 원격 seoks-drive: | Google Drive | seoks-ledger reports/drive/gather.json | - | 작업공간 가짜 rclone 시험(12/1) |
| **key-health**(signal, 작은 자리) | 매일 19:05·07:50 | keyhealth.py — 키마다 싼 확인 한 번(깃허브·Cloudflare는 만료일까지), 만료·거부가 **3일 이어지거나** 키 쓰는 작업이 3일 넘게 성공 없음(선생님 18:03), 만료일을 아는 키는 3일 전 한 번 → `core/signal/hq/inbox/` '급함: 즉시' 편지 → 수신기가 휴대폰 한 줄 알림(같은 상태 3일에 한 번) | (키 전부, 있으면) | 각 API | core/ops/keyhealth.json(이름·상태·만료일만) | 좋음 | - |
| runner-log(signal) | 매일 23:57 + 처음 설 때 | 실행 기록·상태를 허브로 | - | - | core/ops/runner_log.jsonl·runner_status.json | - | 0초 |

## 4. 서버에 설치(구구탑 서버, 본부 실행기 — 2026-11-28 16:15 선생님 결정)
구구탑 서버의 설치·운영은 구구탑 프로젝트 몫이고, 이 실행기는 본부 자체 일로 같은 서버에 함께 선다. 토큰 한 줄만 둘이 함께 쓴다.
1. **깃허브 토큰**: 구구탑 프로젝트가 `/etc/seoks/secrets.env`에 `GITHUB_TOKEN=` 한 줄로 넣고 `sudo seoks-set-token`으로 바꾼다(`secrets.example` 맨 위 — 저장소 16개, Contents 읽기·쓰기). 실행기·`git-cred`·`seoks-secret`·`bootstrap.sh`는 `GITHUB_TOKEN`을 먼저, 없으면 예전 이름 `GH_TOKEN`을 읽는다 — **둘 다 있으면 `GITHUB_TOKEN`이 이긴다**(토큰을 바꿀 때 남은 옛 줄과 어긋나지 않게). 작업표의 `env_map`(`GITHUB_TOKEN←GH_TOKEN` 등)은 그대로 통한다. 실행기는 그 줄을 지우거나 바꾸지 않는다.
1-1. **대체 이름**(O-hq-키대체 11/29): 비밀값 파일에 `FINVIZ_KEY`가 없으면 실행기가 `FINVIZ_API_KEY`(없으면 `FINVIZ_AUTH`)의 토큰을 **그 작업 환경에만** `FINVIZ_KEY`로 넣는다(셋 다 elite.finviz.com 내보내기 `auth=` 토큰, 주소째 들어 있어도 토큰만 꺼냄). 로그에는 `FINVIZ_KEY←FINVIZ_API_KEY`처럼 이름만, `runner_status.json`에는 `"FINVIZ_KEY": "대체(FINVIZ_API_KEY)"`. `GEMINI_RESEARCH_KEY`는 대체하지 않는다(무료 키와 다른 유료 프로젝트 — 없으면 코드가 무료 키로 넘어가고, `secrets_note`에 이유만). 규칙은 runner.py `ALIASES`.
2. **파일 권한**: 파일은 주인 root·그룹 seoks·640. 구구탑의 `seoks-set-token`이 root 600으로 다시 써도, 타이머가 돌 때마다 `ExecStartPre=+/usr/local/sbin/seoks-fixperm`(root)이 그룹 읽기만 되돌리고 실행기는 seoks로 돈다(`seoks-runner` 명령도 먼저 부른다). 줄 내용은 건드리지 않는다.
3. **설치 한 줄**(선생님이 Lightsail 브라우저 터미널에 붙여 넣음 — 토큰은 root 셸이 파일에서 읽어 쓰므로 화면·명령 기록·auth.log·ps에 안 남는다. `sudo -E`·`--preserve-env` 쓰지 않음):
```
sudo bash -c 'T=$(sed -n "s/^GITHUB_TOKEN=//p" /etc/seoks/secrets.env | head -1 | tr -d "\042\047"); curl -fsSL -H @<(printf "Authorization: Bearer %s\n" "$T") -H "Accept: application/vnd.github.raw" https://api.github.com/repos/hangseokemail-spec/hangseokemail-spec.github.io/contents/core/runner/bootstrap.sh -o /tmp/seoks-bootstrap.sh && bash /tmp/seoks-bootstrap.sh'
```
   (공개 주소 raw·Pages가 404라 토큰 API로 받는다. 다시 돌릴 때는 `sudo bash /srv/seoks/hub/core/runner/bootstrap.sh`.)
4. `sudo seoks-secret --from-ledger`(Cloudflare 둘 자동) → `sudo seoks-secret 이름`으로 나머지 → `sudo seoks-secret --list`.
5. 확인: `seoks-runner --dry`, `systemctl list-timers 'seoks-runner@*'`, `journalctl -u 'seoks-runner@main' -n 30`. 1~2분 뒤 허브에 `core/ops/runner_status.json` 커밋이 생기면 섰다는 뜻.
- 이 스크립트는 구구탑 서비스 파일 본문·포트·nginx·Caddy 설정·인증서·방화벽을 건드리지 않고 재시작하지 않는다. 깔리는 것: apt 패키지(git·python3-venv·curl·logrotate, 없을 때만 — build-essential·python3-dev는 TA-Lib가 바퀴 파일로 안 깔릴 때만), zram(`seoks-zram`·`seoks-zram.service`, 모듈이 없으면 `linux-modules-extra` 한 번), `/swapfile-seoks` 2GB(순위 10, 다른 디스크 스왑이 없을 때만), `/etc/sysctl.d/90-seoks-mem.conf`, 게임·Caddy·Nova 서비스 drop-in `seoks-oom.conf`(OOMScoreAdjust=-500, 다음 재시작부터 — 지금은 `/proc` 값만), 사용자 `seoks`, `/srv/seoks`(노드·venv 따로), `/etc/seoks/secrets.env`(이미 있으면 줄은 그대로), `/usr/local/sbin/seoks-fixperm`·`seoks-memmode`, systemd `seoks.slice`·`seoks-runner@all`·`seoks-memmode.timer`, `/etc/logrotate.d/seoks`. `--no-swap`이면 zram·스왑을 안 만든다.
- 디스크: 저장소마다 한 벌(약 1.5GB — news-data 0.45GB 한 벌), venv·노드 약 1.5GB, 스왑 2GB. 40GB에 넉넉하다.
- 백업(O-hq-14): `/srv/seoks/backup/mirror`(전체 기록 거울 — 11/29 잰 값 news-data 216MB·허브 67MB·etf 63MB·나머지 합 약 60MB, bios·nova 등은 못 잼) + 날짜 폴더 7개(하드링크라 날마다 새로 받은 몫만, 하루 수십 MB) → 약 1GB. 드라이브 묶음을 켜면 일요일에 잠깐 거울 크기만큼 더.

## 5. 운영
- 상태: `seoks-runner --dry`(서버) / 허브 `core/ops/runner_status.json`(하루 한 번) / 실행 로그 `/srv/seoks/logs/<작업>.log`(서버만, 값은 *** 로 가림, 주마다 돌림).
- **`daily_recheck: true`**(12/1 O-hq-재발방지, chart-daily): `daily` 작업은 그날 한 번 성공하면 예비 시각을 건너뛰는데, 이 칸이 있으면 정시 시각마다 돌려 `skip_if`가 '정말 됐나'를 다시 본다(장중에 코드 푸시로 돈 판이 '오늘 성공'으로 잡혀 종가 판이 빠진 12/1 사고).
- **서버에 안 들어가고 한 번 돌리기**: 허브 `core/runner/kick/<작업>.txt` 내용을 바꿔 푸시(kick/README.md). 서버에서는 `seoks-runner --run <작업>` 또는 `seoks-runner queue <작업>`.
- 작업표를 고칠 때: 클라우드에서 `python3 core/runner/runner.py --dry --root /tmp/srv --secrets /dev/null --now 2026-12-01T06:36+09:00`로 시각을 확인하고, 필요하면 `--run <작업> --no-push --no-pull`(작업 폴더를 /tmp/srv/hub 로 이어 두고)로 시험. **runner.py를 고치면 문법부터 확인**(깨지면 서버가 5분마다 다시 당기므로 고친 판을 올리면 저절로 낫는다).
- 줄을 새로 만들면 bootstrap을 다시 돌리기 전까지는 `main` 줄이 대신 돈다.

## 6. 깃허브 Actions 끄기 (겹침 막기)
갈래 **`wip/actions-off`**에 준비만 해 두었다: 워크플로 yml 맨 위에 `# 2026-11-28부터 아마존 서버(core/runner)가 대신 돌림 — 깃허브 복구 뒤에도 켜지 말 것` 한 줄, `schedule:`의 cron 줄은 주석. **서버가 실제로 도는 것(runner_status.json 커밋·그날 작업 커밋)을 확인한 뒤** 지휘 본부가 각 저장소 main에 합친다(허브는 갈래 합치기, 다른 저장소 seoks·seoks-ledger·top100·news-data는 같은 이름 갈래). push 트리거(트리거 파일)는 그대로 두지만 Actions가 멈춰 있어 돌지 않는다 — 깃허브가 살아나면 서버와 같이 돌 수 있으니 그때 `on.push`도 막는다(이 갈래에 이미 적용).
- **합침 끝(2026-12-01 10:0x — O-hq-12월1일판단 ⑦)**: 12/1 아침 서버 흐름이 돈 것을 보고 다섯 저장소(허브·seoks-ledger·seoks·news-data·top100) main에 합쳤다(허브 chart-api.yml은 11/29 '서버로 옮김' 머리말에 맞춰 손으로 풂). `dispatch.yml`(서브 지휘선 — Actions가 살아나면 쓰려고 둔 것)만 예약이 살아 있다. Claude 배포 예약 5개는 deploy-site 한도 문제가 이틀 풀린 것이 확인될 때까지 안전망으로 둔다(끄기는 지휘 본부).

## 7. 알려진 한계·남은 일
- 이슈로 켜는 작업(stock-add-ticker·top100-admin)은 서버가 받을 길이 없다 → 화면이 요청 파일을 저장소에 쓰는 길로 바꾸는 것은 그 앱 주문감. Picker 화면 단추는 8절 받는 곳으로 옮김(11/29).
- 텔레그램 QR 로그인은 꺼 둠(서버 로그는 선생님이 못 봄).
- 장중 고리 끝의 `gh workflow run`은 서버에서 실패하지만 `after`로 이어서 문제없다.
- 공개 주소(Pages·raw)가 404인 동안 다른 앱 자료를 읽는 코드는 `core/tools/ghfetch.py`(토큰 API)를 써야 한다 — 서버는 깃허브 토큰을 GITHUB_TOKEN으로 넣어 준다(bridge-model·core-fresh).

## 8. Picker 화면 단추 받는 곳 (O-picker-받는곳, 2026-11-29 선생님 승인 — 검증실 질문 2번 안 A, 깃허브 없음)
- 주소 **https://picker-api.3-34-169-45.sslip.io** (DNS 없이 바로) → Caddy(443, `disable_http_challenge`) → `127.0.0.1:8795` systemd **`seoks-picker-api`**(전용 사용자 `seoks-picker`, `Restart=always`, 6시간마다 다시 켜져 허브 코드 반영, 메모리 80M). 코드 `picker_api.py serve`(표준 라이브러리만).
- **포트 8795**(처음 계획 8790은 블록팡 API `blockpang-api.service` 몫이라 11/29 11:59 설치 때 8795로 깔았다). 서버 포트는 `core/runner/ports.md` 장부를 먼저 보고 고른다.
- **설치 끝(2026-11-29 11:59 지휘 본부, Lightsail 터미널)**: seoks-picker-api active(127.0.0.1:8795), Caddy 블록 추가(백업 `/etc/caddy/Caddyfile.bak.1129-115945`), https `/health` 200·`key_set` true, caddy·gugutop·nova-ask active, gugutop·blockpang 200.
- `POST /sayo` `{"ticker","mode":"다시|꼼꼼히|긴급|바로","reason"}` → 202 `{req, queued_at, state:"queued", position}` · `GET /status?req=` → `{req, state: queued|running|done|error, ticker, mode, queued_at, started_at, finished_at, result{verdict, headline, date, team, urgent, pending, shown, note}}` · `GET /health` → `{ok, key_set, queued, running, today, limit_day}`(키 없이).
- **`POST /calc` `{"ticker"}`(키 없음, 2026-12-02 O-picker-전종목실시간 3)** → 202 `{req,state,position}`(같은 티커 10분 안이면 그 요청을 200 `same`) · `GET /calc?req=` → 상태 + 끝나면 `data`(새 `chart/data/t/<티커>.json` — 실행기가 `req/<req>.tdata`로 둠, 하루 뒤 지움). 분석 범위(S&P 500 + 상위 100, 실행기가 `calc_universe.json`으로 씀) 안 종목만, 한 주소 분당 3번·하루 300건, 판정 한도(20)와 따로 셈. 실행기 작업 `chart-api-sayo-request`가 계산 요청을 판정보다 먼저(`fetch.py --only <티커>` → `engine.py <캐시> <티커>` → `api_commit` t·h 두 파일, 토큰 0, 한 번에 30건까지).
- 인증 헤더 `X-Picker-Key` = 서버 비밀값 `PICKER_REQ_KEY`(상수시간 비교, 비밀값이 없으면 503 `no-server-key`로 모두 거절, 같은 주소 틀린 키 10분 10번 넘으면 429). CORS는 `https://seoks.app`만. 하루(KST) 20건(429 `day-limit`), 같은 티커 10분 1번(429 `ticker-wait`, `Retry-After`). 긴급은 이유 필수(400 `reason-required`).
- 큐: `/srv/seoks/state/picker/req/<req>.json`(요청·상태 — 이유 원문은 여기만, 커밋 안 함) + `wake/<req>`(표시) — 폴더 `seoks-picker:seoks-pq` 2770, 실행기 사용자 `seoks`도 `seoks-pq`. 실행기 작업 `chart-api-sayo-request`가 `wake_dir`로 깨어 처리.
- 비밀값: 받는 곳은 `/etc/seoks/secrets.env`를 못 읽는다. root 도우미 `/usr/local/sbin/seoks-picker-key`가 `PICKER_REQ_KEY` 한 줄만 `/run/seoks-picker/key`(0400)로 옮기고, `seoks-picker-key.path`가 비밀값 파일이 바뀔 때마다 다시 옮긴다 → `sudo seoks-secret PICKER_REQ_KEY` 한 번이면 끝(다시 켤 필요 없음).
- 설치(root 필요 — 실행기는 seoks라 스스로 못 깜): `sudo bash /srv/seoks/hub/core/runner/picker/install.sh`(사용자·폴더·도우미·서비스·Caddy 백업 → validate → reload → 확인). 명령 목록은 드라이브 「Picker 받는 곳 설치 2026-11-29」.
- 시험(클라우드): `python3 core/runner/picker_api.py serve --port 18790 --dir /tmp/pq --key-file /tmp/key` + `work --dir /tmp/pq --hub . --simulate`.

## 9. 서버 우편함 (O-hq-서버우편함, 2026-11-29 선생님 "서버 우편함 만들고..")
- 폴더 `/srv/seoks/mailbox/{in,out}/<앱>/`(+ `in/<앱>/{sent,held}`), 주인 seoks·그룹 **`seoks-mail`**(ubuntu·seoks)·2770·기본 ACL. 포트·서비스 없음. 뿌리에 `README.md`(허브 `core/runner/mailbox/README.md` 사본 — 작업이 맞춤).
- 작업 `mailbox-bridge`(signal 줄, 작은 자리 30MB, 키 없음): `wake_dir: mailbox/in`(편지가 들어오면 앱 폴더 시각이 바뀌어 1분 안에 줄 섬) + 허브 `core/signal/*/inbox/*.md` 감시 + 5분 예비(`skip_if … idle`). 할 일은 `core/signal/README.md` 9절. 장부 `state/mailbox_seen.json`(원장 답장 전달 기록).
- 설치(root — 실행기는 seoks라 그룹을 못 만듦): `sudo bash /srv/seoks/hub/core/runner/mailbox/install.sh`. 설치 전에는 작업이 '할 일 없음'으로 건너뛴다. 명령 목록 드라이브 「서버 우편함 설치 2026-11-29」.
- 시험(클라우드): `python3 core/runner/mailbox_bridge.py run --root /tmp/mb --hub . --ledger <seoks-ledger 폴더> --state /tmp/st [--dry]`(`/tmp/mb/in`·`out`을 먼저 만들어 둠).

- **비공개 앱 저장소를 root로 설치할 때(12/19 결 AI 중계)**: `git clone`에 Bearer 머리를 붙이면 깃허브가 받지 않고 아이디를 묻는다 — 토큰 API 묶음으로 받는다: `curl -fsSL -H @<(printf "Authorization: Bearer %s\n" "$T") https://api.github.com/repos/hangseokemail-spec/<저장소>/tarball | tar xz -C /tmp/<저장소> --strip-components=1`(토큰은 화면·ps에 안 남음).
