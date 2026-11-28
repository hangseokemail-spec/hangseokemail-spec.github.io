# 서버 실행기 `core/runner/` — 깃허브 Actions 대신 아마존 서버가 돌린다

**2026-11-28 선생님 결정(14:36~14:40, 새 판)**: 깃허브는 코드·자료 창고로만 쓴다(Actions·Pages 안 씀). **아마존 서버(3.34.169.45, 서울, 구구탑과 같이 씀)가 시계·계산**, 화면은 Cloudflare(seoks.app), 글·판단은 계정 A Claude 예약. 서버 첫 설치는 구구탑 프로젝트가 한 번 하고, 그 뒤 서버는 **1분마다 허브를 당겨 이 폴더의 `jobs.json`을 읽고 스스로 맞춰 돈다** — 지휘 본부는 작업표만 고친다(클라우드에서 서버 SSH 불가). 주문 O-hq-5(조사)·O-hq-7(실행기). 조사 첫 판·잰 시간: `core/ops/actions-fallback.md`.

## 1. 어떻게 도나
```
systemd 타이머 seoks-runner@<줄>.timer (1분마다, 줄마다 하나)
  └ /srv/seoks/bin/seoks-tick <줄>      ← 실행기 코드가 깨져도 5분마다 허브를 다시 당김
      └ runner.py tick --lane <줄>
          ① 허브 당기기(/srv/seoks/hub, 50초에 한 번) → requirements.txt가 바뀌었으면 venv에 설치
          ② jobs.json 읽기 → 그 줄의 차례인 작업 찾기(시각표·감시·뒤 잇기·줄 세움·깨우기 파일)
          ③ 한 번에 하나씩: /srv/seoks/repos/<줄>/<저장소>@<갈래> 를 최신으로(얕게 받고 이어 받기) → cmd → 바뀐 것만 커밋 → pull --rebase → push
          ④ /srv/seoks/state/log/<날짜>.jsonl 에 한 줄(작업·시각·성공·초) → runner-log 작업이 하루 한 번 허브 core/ops/runner_log.jsonl 로
```
- **줄(lane)** = 깃허브 concurrency 묶음. 줄 안에서는 한 번에 하나, 줄끼리는 겹칠 수 있다(Paper 아침 트리거가 04:40 긴 수집에 막히지 않게, 장중 6시간 고리가 아침 판정을 막지 않게). 지금 줄 9개: `main`(Picker·Stock·TOP100·Bridge) `slow`(얼리기·국내 실적) `seoks`(풍향계) `paper`(Paper 수집·스크리닝) `codex`(GPT 작업) `quick`(Paper 마감·Gemini — 편집국이 부름) `signal`(주문 색인·판단 기록·신선도·배포·기록) `live-chart` `live-top100`(장중 고리).
- 모든 줄은 `seoks.slice` 안: 메모리 상한(서버 메모리의 55%, 넘으면 실행기 작업만 멈춤·죽음), CPU 몫 20(구구탑보다 뒤), nice 15, 입출력 idle. 줄마다 저장소를 따로 받아 git이 부딪히지 않는다.
- **같은 날 성공했으면 건너뜀**(`daily: true` — 예비 시각용), 작업 줄 잠금(flock), **2번 연달아 실패하면** `core/orders/replies/`에 회신 한 장(`fail_reply_after`로 바꿈). 비밀값이 없으면 실패가 아니라 `skip-secret`으로 적고 건너뜀.
- **꺼졌다 켜지면**: `daily` 작업은 그날 0시부터, 나머지는 `late_ok_min`(기본 90분) 안의 놓친 시각을 **한 번** 줍는다. 처음 설치한 날은 지난 시각을 줍지 않고 기록만 한다.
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
| `watch` | `{repo, branch, paths, exclude}` — 그 경로 내용이 바뀌면 돎(워크플로의 push 트리거, 예 news-data `.github/triggers/close`) |
| `after` | 이 작업들이 성공하면 바로 이어 돎(`이름:changed`면 그 작업이 실제로 올렸을 때만) |
| `skip_if` `skip_on` | 이 명령이 0으로 끝나면 '이미 됨'으로 건너뜀 · 어떤 이유일 때만 볼지(기본 cron·after·queue) |
| `cmd` `finally` | bash 줄들(`set -eo pipefail` 한 스크립트로) · 성공·실패와 상관없이 마지막에 |
| `env` `env_opt` `env_map` `vars` | 꼭 필요한 비밀값 이름 · 있으면 넣는 이름 · 다른 이름으로 넣기(`GITHUB_TOKEN←GH_TOKEN`) · 비밀 아닌 고정값 |
| `timeout_min` | 시간 한도(넘으면 묶음째 끔) |
| `commit` | `{paths, message, always, theirs, checkout, post, message_cmd}` — 바뀐 것만 커밋·올림. message 안 `{kst_date} {kst_hm} {utc} {utc_date} {out:이름|기본}` |
| `min_gap_min` `max_per_day` | 감시·뒤 잇기로 도는 횟수 조절(배포: 5분 간격·하루 10번 + 정시 6번) |
| `author` | 커밋 신원(없으면 저장소 기본 — news-data·news는 seoks-paper-bot, 나머지 hangseokemail-spec) |
| `enabled` `note` `need_1201` `tested` | 꺼 둠 · 메모 · 12/1 아침에 꼭 필요한가 · 잰 시간 |

## 3. 옮긴 작업 전부 (워크플로 39개 + 배포·기록 — 9개 저장소, news·guru13f·top100-work는 워크플로 없음)
비밀값은 이름만. 잰 시간은 11/28 클라우드 작업 환경(첫 판 실행기 `core/ops/actions-fallback.md`와 이 실행기 `--run`).

| 작업(줄) | KST 시각 / 트리거 | 하는 일(cmd 요약) | 비밀값 | 외부 주소 | 커밋 | 12/1 아침 | 잰 시간 |
|---|---|---|---|---|---|---|---|
| chart-daily(main) | 화~토 06:35·07:30(예비), chart-live 끝나면, chart/tools 바뀌면 | fetch.py → engine.py --daily → top10_hist → sayo daily | - | Yahoo query1 | chart/data·db/log·db/top10 | **꼭** | 2.5분(첫 판) · 110초(이 실행기, 시세 캐시 처음) |
| chart-sayo-flags(main) | chart-daily 뒤 | sayo.py flags(O-picker-4) | - | - | chart/data/sayo/flags.json | 좋음 | 6초(wip/runner-test 564f329) |
| chart-api-sayo-auto(main) | chart-daily 뒤 | sayo_api.py claim·auto(설정·키 없으면 건너뜀) | ANTHROPIC_API_KEY | api.anthropic.com | chart/data/sayo·db/sayo·db/api | 아니오(10:17 예약) | - |
| chart-api-weekly(main) | 토 10:43·14:13 | weekly.py prep → weekly_api.py run | ANTHROPIC_API_KEY | Yahoo, api.anthropic.com | chart | 아니오 | - |
| chart-api 요청(꺼짐) | 화면 단추(workflow_dispatch) | - | - | - | - | 아니오 | 서버가 받을 길 없음 → Picker 주문감 |
| chart-live(live-chart) | 평일 21:11·22:41·00:11·02:41 | live_loop.py(장중 15분, 스스로 올림) | - | Yahoo | chart/data/live.json | 아니오 | 6시간 고리 |
| bridge-model(main) | 화~토 07:25·09:15 | core/model/engine.py | (GH_TOKEN → GITHUB_TOKEN, 공개 주소 404 대비) | Yahoo, 풍향계 wind.json | core/model/* | **꼭** | 4초 |
| core-fresh(signal) | 화~토 06:45·07:40, 일 08:40, 평일 13:10, 화~토 00:15·02:15, core/kick/core-fresh.txt | check.py·punctuality.py, 늦은 작업 줄 세우기 | GH_TOKEN → GITHUB_TOKEN | api.github.com | core/fresh/status.json·punctuality.jsonl | 좋음 | 4초 |
| core-decisions(signal) | 매일 07:35, core/decisions/*.jsonl | decisions.py all(문제면 회신, 이슈 대신) | - | - | due.json·scoreboard.json | 미룸 | 1초 |
| core-orders(signal) | core/orders/*.md 바뀌면 | orders_index.py | - | - | core/orders/index.json | 좋음 | 1초 |
| stock-data(main) | 화~토 06:40, 월~금 16:50, 일 07:10(전체), stock/tools 바뀌면 | fetch_data.py → fetch_fund.py --us-only | (SEC_UA 값) | Yahoo q2, 네이버, FRED csv, SEC, stooq | stock/data | **꼭** | 약 1분(첫 판) · 이 실행기 시험은 클라우드에서 네이버가 막혀 실패(서울 서버는 닿음) |
| stock-fund(slow) | 매일 19:20 | fetch_fund.py --kr-only(스스로 최신 위에 올림) | DART_API_KEY | opendart.fss.or.kr | stock/data/fund·meta.json | 아니오 | 최대 200분 |
| stock-add-ticker(꺼짐) | 깃허브 이슈 | - | - | - | - | 아니오 | extra_tickers.txt 푸시로 대신 |
| keys-work-auto(seoks) | 화~토 06:05·06:20·06:35·06:50·07:10·07:40 | actions_run.py auto 예약(멱등) | FINVIZ_AUTH, FRED_KEY, ONESIGNAL_KEY | elite.finviz, api.stlouisfed, 네이버 | data | **꼭** | (키 없음) |
| keys-work-signal(seoks) | .github/triggers/*, data/manual.json | 신호 파일대로 auto·recalc·check·collect·notify·factors | 위 셋 | 위와 같음 | data | **꼭**(05:56 해설 작업의 auto 신호) | (키 없음) |
| freeze(slow) | 화~토 07:20·08:50·10:20(예비), 토 08:40, 일 12:20, freeze/kick.txt | freeze.py + 평일 아침 finviz_snap.py, 태그 f-날짜 | GH_TOKEN → SRC_TOKEN, (FINVIZ_KEY·FINVIZ_AUTH) | github, elite.finviz | snap | 좋음 | 13초(Finviz 빼고) |
| top100-daily(main) | 화~토 06:40, top100-quotes 끝나면 | update_daily.py·update_quotes.py → data 갈래 | - | Yahoo | top100 data 갈래 | **꼭** | 29초(이 실행기) |
| top100-quotes(live-top100) | 평일 21:11~02:41 | quotes_loop.py(장중, 스스로 data 갈래에) | - | Yahoo | data 갈래 | 아니오 | 6시간 고리 |
| top100-admin(꺼짐) | 깃허브 이슈 | - | - | - | - | 아니오 | - |
| nd-collect(paper) | 매일 04:40(오늘 이미 받았으면 건너뜀), triggers/collect | 텔레그램·유튜브·Finviz·실적·시장·레딧·Gemini | TG_API_ID, TG_API_HASH, GEMINI_API_KEY, YOUTUBE_API_KEY, FINVIZ_API_KEY, (GEMINI_RESEARCH_KEY) | 텔레그램 MTProto, googleapis, elite.finviz, Yahoo, reddit | data/raw·data/ops/api_log.jsonl | **꼭** | (키 없음) |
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
| **deploy-site**(signal) | 저장소 11개가 바뀌면(5분 간격·하루 10번) + 화~토 06:37·07:02·08:32, 토 07:32, 매일 13:17·22:17 | deploy_cf.py(Cloudflare Pages seoks) → seoks.app 다섯 주소 200 확인 | CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID | api.cloudflare.com, seoks.app | 없음 | **꼭**(화면) | - |
| runner-log(signal) | 매일 23:57 + 처음 설 때 | 실행 기록·상태를 허브로 | - | - | core/ops/runner_log.jsonl·runner_status.json | - | 0초 |

## 4. 서버에 설치(구구탑 서버, 본부 실행기 — 2026-11-28 16:15 선생님 결정)
구구탑 서버의 설치·운영은 구구탑 프로젝트 몫이고, 이 실행기는 본부 자체 일로 같은 서버에 함께 선다. 토큰 한 줄만 둘이 함께 쓴다.
1. **깃허브 토큰**: 구구탑 프로젝트가 `/etc/seoks/secrets.env`에 `GITHUB_TOKEN=` 한 줄로 넣고 `sudo seoks-set-token`으로 바꾼다(`secrets.example` 맨 위 — 저장소 16개, Contents 읽기·쓰기). 실행기·`git-cred`·`seoks-secret`·`bootstrap.sh`는 `GITHUB_TOKEN`을 먼저, 없으면 예전 이름 `GH_TOKEN`을 읽는다 — **둘 다 있으면 `GITHUB_TOKEN`이 이긴다**(토큰을 바꿀 때 남은 옛 줄과 어긋나지 않게). 작업표의 `env_map`(`GITHUB_TOKEN←GH_TOKEN` 등)은 그대로 통한다. 실행기는 그 줄을 지우거나 바꾸지 않는다.
2. **파일 권한**: 파일은 주인 root·그룹 seoks·640. 구구탑의 `seoks-set-token`이 root 600으로 다시 써도, 타이머가 돌 때마다 `ExecStartPre=+/usr/local/sbin/seoks-fixperm`(root)이 그룹 읽기만 되돌리고 실행기는 seoks로 돈다(`seoks-runner` 명령도 먼저 부른다). 줄 내용은 건드리지 않는다.
3. **설치 한 줄**(선생님이 Lightsail 브라우저 터미널에 붙여 넣음 — 토큰은 root 셸이 파일에서 읽어 쓰므로 화면·명령 기록·auth.log·ps에 안 남는다. `sudo -E`·`--preserve-env` 쓰지 않음):
```
sudo bash -c 'T=$(sed -n "s/^GITHUB_TOKEN=//p" /etc/seoks/secrets.env | head -1 | tr -d "\042\047"); curl -fsSL -H @<(printf "Authorization: Bearer %s\n" "$T") -H "Accept: application/vnd.github.raw" https://api.github.com/repos/hangseokemail-spec/hangseokemail-spec.github.io/contents/core/runner/bootstrap.sh -o /tmp/seoks-bootstrap.sh && bash /tmp/seoks-bootstrap.sh'
```
   (공개 주소 raw·Pages가 404라 토큰 API로 받는다. 다시 돌릴 때는 `sudo bash /srv/seoks/hub/core/runner/bootstrap.sh`.)
4. `sudo seoks-secret --from-ledger`(Cloudflare 둘 자동) → `sudo seoks-secret 이름`으로 나머지 → `sudo seoks-secret --list`.
5. 확인: `seoks-runner --dry`, `systemctl list-timers 'seoks-runner@*'`, `journalctl -u 'seoks-runner@main' -n 30`. 1~2분 뒤 허브에 `core/ops/runner_status.json` 커밋이 생기면 섰다는 뜻.
- 이 스크립트는 구구탑 서비스·포트·nginx·인증서·방화벽을 건드리지 않는다. 깔리는 것: apt 패키지(git·python3-venv·build-essential·curl·logrotate, 없을 때만), 사용자 `seoks`, `/srv/seoks`(노드·venv 따로), `/etc/seoks/secrets.env`(이미 있으면 줄은 그대로), `/usr/local/sbin/seoks-fixperm`, systemd `seoks.slice`·`seoks-runner@.service/.timer`, `/etc/logrotate.d/seoks`, 메모리 2.6GB 미만·스왑 없음이면 `/swapfile-seoks` 2GB(`--no-swap`으로 끔).
- 디스크: 줄마다 저장소를 받으므로 약 2~3GB(news-data 한 벌 약 0.5GB가 paper·codex·quick 세 줄). 서버가 모자라면 회신의 '줄일 것'.

## 5. 운영
- 상태: `seoks-runner --dry`(서버) / 허브 `core/ops/runner_status.json`(하루 한 번) / 실행 로그 `/srv/seoks/logs/<작업>.log`(서버만, 값은 *** 로 가림, 주마다 돌림).
- **서버에 안 들어가고 한 번 돌리기**: 허브 `core/runner/kick/<작업>.txt` 내용을 바꿔 푸시(kick/README.md). 서버에서는 `seoks-runner --run <작업>` 또는 `seoks-runner queue <작업>`.
- 작업표를 고칠 때: 클라우드에서 `python3 core/runner/runner.py --dry --root /tmp/srv --secrets /dev/null --now 2026-12-01T06:36+09:00`로 시각을 확인하고, 필요하면 `--run <작업> --no-push --no-pull`(작업 폴더를 /tmp/srv/hub 로 이어 두고)로 시험. **runner.py를 고치면 문법부터 확인**(깨지면 서버가 5분마다 다시 당기므로 고친 판을 올리면 저절로 낫는다).
- 줄을 새로 만들면 bootstrap을 다시 돌리기 전까지는 `main` 줄이 대신 돈다.

## 6. 깃허브 Actions 끄기 (겹침 막기)
갈래 **`wip/actions-off`**에 준비만 해 두었다: 워크플로 yml 맨 위에 `# 2026-11-28부터 아마존 서버(core/runner)가 대신 돌림 — 깃허브 복구 뒤에도 켜지 말 것` 한 줄, `schedule:`의 cron 줄은 주석. **서버가 실제로 도는 것(runner_status.json 커밋·그날 작업 커밋)을 확인한 뒤** 지휘 본부가 각 저장소 main에 합친다(허브는 갈래 합치기, 다른 저장소 seoks·seoks-ledger·top100·news-data는 같은 이름 갈래). push 트리거(트리거 파일)는 그대로 두지만 Actions가 멈춰 있어 돌지 않는다 — 깃허브가 살아나면 서버와 같이 돌 수 있으니 그때 `on.push`도 막는다(이 갈래에 이미 적용).

## 7. 알려진 한계·남은 일
- 이슈로 켜는 작업(stock-add-ticker·top100-admin)과 화면 단추(chart-api 요청)는 서버가 받을 길이 없다 → 화면이 요청 파일을 저장소에 쓰는 길로 바꾸는 것은 그 앱 주문감.
- 텔레그램 QR 로그인은 꺼 둠(서버 로그는 선생님이 못 봄).
- 장중 고리 끝의 `gh workflow run`은 서버에서 실패하지만 `after`로 이어서 문제없다.
- 공개 주소(Pages·raw)가 404인 동안 다른 앱 자료를 읽는 코드는 `core/tools/ghfetch.py`(토큰 API)를 써야 한다 — 서버는 깃허브 토큰을 GITHUB_TOKEN으로 넣어 준다(bridge-model·core-fresh).
