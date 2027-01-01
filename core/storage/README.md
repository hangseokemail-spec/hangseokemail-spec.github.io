# 저장 규칙: 석스뱅크 (2026-12-31 석스님 "아예 룰로 만들어서 의무적으로 하게 해")

「석스뱅크」는 석스님과 AI들이 만들고 모은 자료 전부의 이름이다. 새 창고를 짓지 않고 있던 자리들을 목록 한 장으로 잇는다. 모든 계정, 모든 프로젝트, 다른 회사 AI도 똑같이 지킨다.

1. **넣는 순간 적는다.** 만들거나 모은 그 자리에서 `python3 core/storage/bank.py add <파일이나 폴더> --kind <종류> --name <이름> --what "<무엇이 들었고 무엇을 알아냈나>" --use "<언제 꺼내 쓰나>"`. 설명이 없으면 받지 않고, 설명 없이 놓인 파일은 빠진 것으로 센다. 한꺼번에 만든 것은 폴더에 한 번만 적는다.
2. **만들거나 찾기 전에 목록부터.** `bank.py find <낱말>`. 꺼내 썼으면 `bank.py used <번호> <쓴 곳>`.
3. **자리는 정해져 있다.** 코드와 5MB 아래 글은 깃허브, 그림과 소리와 영상은 공용 자료실, 리포트는 경제 리포트함, 그 밖의 결과물은 프로젝트 폴더(서버는 `/srv/seoks/share/bank-in`)에 두면 석스뱅크가 드라이브로 옮긴다. 아래 표가 원본이다.
4. **비공개는 비공개 자리에.** 매매 조건과 숫자, 보유 종목, 학생, 가족 자료는 공개 저장소와 공개 화면에 두지 않는다. 목록도 비공개 장부 `bank/`와 석스님 드라이브의 시트 「석스뱅크 목록」에만 있다.
5. **넣지 않는 것.** 키와 비밀번호, 계좌번호나 잔고가 보이는 화면(`bank.py stay <파일> --why "<까닭>"`), 다시 만들 수 있는 중간 파일. 드라이브 원본은 지우거나 옮기지 않는다.

어떻게 도나: 클라우드 프로젝트는 `bank.py send --ledger <비공개 장부 사본> --branch claude/<이름> --source <프로젝트>`로 넘기고(그 가지에는 PR을 내지 않는다), 서버 작업 `bank-take`가 10분마다 드라이브에 넣고 지문을 맞춘 뒤 가지를 지운다. `bank-board`가 하루 두 번 모든 자리를 세어 시트를 새로 쓰고, 늦거나 빈 자료는 이틀째에 알린다. `bank-save`가 일요일마다 서버에만 있는 자료를 드라이브에 한 벌 둔다. 새로 날마다 모으는 것을 만들면 장부 `bank/자리.json`에 한 줄 더한다.

---

# 저장 구조 — 세 층 (2026-11-30 O-hq-저장구조)

선생님 11/30 09:11 "같이 넣어줘. 스킬도 만들자". 계획: claude.ai 프로젝트 「Seoks App(통합 전략팀)」 문서 「저장구조-성장루프-1판」.
왜: 11/30 실측 seoks-ledger 64MB(리포트 PDF 약 55MB — 12:20 다시 재니 `reports/` 142MB), news-data 221MB, 둘 다 하루 약 15MB씩 늘어 두 달쯤 뒤 1GB에 닿는다.

## 1. 세 층
| 층 | 어디 | 무엇을 | 얼마나 |
|---|---|---|---|
| 작업용 | 깃허브(허브·seoks-ledger·news-data 등) | 코드, 지침, 작은 원장(jsonl·json), 화면 자료 | 최근 90일 |
| 임시 | AWS 서버(`/srv/seoks/…`, 실행기 `$RUNNER_ROOT`) | 내려받은 원문·중간 파일·캐시 | 7~14일 |
| 영구 원본 | 구글 드라이브 `AI/원장 보관/` | 지난 원장 묶음, 리포트 원문, 저장소 백업 | 지우지 않음 |

## 1-1. 서버 = 지금 쓰는 것만 (2026-12-03 선생님 "급하게 쓸거 아니면 구글 드라이브에 넣어서 보관해. 룰을 바꾸고 이 공간을 효율적으로 쓰자" — O-hq-서버공간)
- 서버에 두는 것(뜨거운 자료): 시세 풀 90일 · 사건·지표 장부 최근 30일 · 리포트 원문은 소화 카드 만든 뒤 7일 · 작업 중 임시 파일. **그 밖은 드라이브 `AI/원장 보관/<분야>/<YYYY>/<MM>/`** — 올린 뒤 md5 확인하고 서버에서 지운다(드라이브에서는 지우지 않음).
- 백업: 서버 `/srv/seoks/backup`은 거울 + 최근 1벌(backup-repos `BACKUP_KEEP_DAYS=1`), 긴 보관은 드라이브(backup-drive 주 1회).
- 임시 파일: 실행기가 작업마다 `TMPDIR=/srv/seoks/tmp/<작업>-<시각>/`을 주고 끝나면 비운다(runner.py). 스스로 `tempfile.mkdtemp`를 쓰는 코드는 끝날 때 `try/finally`로 지운다(12/3 deploy_cf.py가 배포마다 /tmp에 258MB를 남겨 38GB·디스크 90%). /tmp·/srv/seoks/tmp 3일 지난 파일은 systemd-tmpfiles가 지운다(root 설정).
- journal 상한 200M(journald `SystemMaxUse`), apt·npm 캐시 주 1회 비움(root 설정).
- **기준(12/24 20:33 석스님 "70%를 넘어가면 정리시작해.. 만에 하나 90%에 도달하면 당장 필요하지 않은 것들 빠르게 옮겨서 50% 아래로 내려가게 정리해")**: 서버 작업 `disk-watch`(매시, `core/runner/disk.py watch`)가 스스로 지킨다. 하루 한 번 하는 일은 하기 전에 했다고 적고, 디스크 전체 조사는 폴더마다 나눠 회차마다 5분씩 이어 잰다(12/31 새벽: 조사가 45분 한도에 끊겨 일곱 번 되풀이됨). 시험 `core/runner/test_disk_watch.py`.
  | 사용률 | 하는 일 |
  |---|---|
  | 늘(매시, 85% 아래면 05~08시는 쉼) | 아래 '원인마다 정한 규칙' |
  | 하루 한 번 | 사용률과 상관없이 `core/ops/offload.json`의 `days` 지난 파일을 드라이브로, 300MB 넘은 캐시는 비움, 원인별 크기를 `core/ops/disk_growth.json`에 한 줄 |
  | 70% 넘음 | `core/ops/offload.json` 목록만: 캐시는 비우고, `days` 지난 파일은 드라이브 `AI/Seoks App/서버 보관/`으로 |
  | 90% 넘음 | 같은 목록을 `urgent_days`까지 바로 옮김, 50% 아래로 내려가면 멈춤 |
  | 그래도 목표가 안 되면 | 억지로 지우지 않고 큰 자리 목록을 전략실 편지함과 석스님 휴대폰으로(하루 한 번) |
  - **쌓이는 원인마다 정한 규칙(12/24 석스님 "어차피 쌓이는 이유는 정해져 있으니 이걸 코드화 시켜서 자동으로 비우는 방법")** — 디스크는 12/4 16GB에서 12/23 50GB로 늘었고, 가장 큰 몫이 작업마다 따로 둔 저장소 사본(9.6 → 22.9GB가 하루 반)이었다.
    | 원인 | 규칙 |
    |---|---|
    | 저장소 작업 사본의 .git | 처음 받을 때부터 백업 거울의 객체를 빌려 쓰고(`runner.ensure_repo`), 거울을 매시 새로 고쳐(`refresh_mirrors`) 새로 온 것도 덜어 냄(`share`) |
    | 저장소 작업 사본의 파일 | 드물게 도는 작업(`rest` 목록)과 쓰는 작업이 모두 꺼진 사본은 3시간 쉬면 작업 파일을 치움. 다음 회차가 스스로 펼침. 아침 발행 작업은 넣지 않음. 자주 도는 작업의 사본은 그 작업이 쓰는 폴더만 펼침(`jobs.json` `server.repos.<저장소>.own_only`, 지금 목록도 거기) |
    | 백업 거울 | **지우지 않는다** — 사본들이 빌려 쓴다. 없어지면 `runner.lost_alternate`가 알아채고 사본을 새로 받고, 거울은 03시 backup-repos가 다시 만든다. 커지면 `core/ops/repo_growth.py <거울> <일수>`로 어느 폴더 때문인지 본다. 500MB 넘게 늘면 깃허브가 새로 묶어 준 팩으로 갈아 끼우고(`fit_mirror`, 서버에서 gc를 돌리지 않음), 조종 사본(hub)도 그 팩을 하드 링크로 함께 쓴다(`link_control`). 갈아 끼우기와 작은 팩 합치기는 03시 백업 바로 앞 01~02시대에만 한다(작은 팩이 150개를 넘으면 아무 때나)(다른 때 하면 옛 팩이 다음 백업까지 남아 두 벌이 됨). CPU가 모자랄 때(steal 20% 이상)는 쉼. 바로 하려면 `disk.py fit <저장소>` |
    | 프로그램의 옛 판 | `offload.json`의 `versions` 자리에서 지금 쓰는 판만 남김(그록 CLI가 새 판마다 240MB) |
    | 리포트 원문, AI CLI 대화, 실행 기록 | 날짜 지나면 드라이브로(`move` 목록) |
    | 임시 파일 | 48시간, 다 올라간 저장소 사본은 3시간 |
    | 앱의 옛 판(root 몫) | `core/ops/tidy_root.py --auto` — 갈래마다 최근 것 하나는 남기고 3일 지난 것을 드라이브로(일요일, 서버 예약 `seoks-tidy.timer`). 키가 든 백업은 건너뜀 |
  - 원인별 한도(`causes`의 `limit_gb`)를 넘으면 한 주에 한 번 전략실 편지함에 어느 자리인지 적는다.
  - 드라이브에 올린 뒤 md5가 맞은 파일만 서버에서 지운다. 키·토큰으로 보이는 파일, 데이터베이스, 열려 있는 파일, 목록 밖은 건드리지 않는다. 새로 쌓이는 자리가 생기면 목록에 한 줄 더한다.
  - 손으로: `disk.py offload --dry`(지우지 않는 시험), `disk.py share --dry`, `disk.py rest --dry`. 큰 것 목록은 `core/ops/disk_survey.json`(하루 한 번 새로).

## 2. 드라이브 자리 (`AI/원장 보관/`)
- `금융/<YYYY>/<MM>/<원천>.csv.gz` — 90일 지난 원장·스냅샷을 달마다 묶어서
- `리포트/<YYYY>/<MM>/` — 증권사·텔레그램 리포트 PDF 원문(경제 리포트함 `AI/경제 리포트함`은 앱이 읽고 반영하는 곳, 이쪽은 원문 보관)
- `깃허브 백업/<날짜>/<저장소>.bundle` — 주 1회 `git bundle`

## 3. 지킬 것
- **5MB 넘는 파일·PDF·그림·영상은 깃허브에 올리지 않는다** — 서버 임시 → 드라이브. 깃허브에는 경로와 요약만.
- 판단을 남길 때는 근거 신호값도 같이 보관한다(나중에 채점·되짚기).
- 드라이브 원본은 지우지 않는다. 깃허브·서버 쪽만 기한이 지나면 정리한다.
- 키·비밀번호·보유 종목은 어디에도 쓰지 않는다.

## 4. 서버 쪽 일 (11/30 14:30 지휘 본부 대화 서버 작업 몫 — 이 파일은 규칙만)
- **rclone 연결됨(12/1 16:35)**: 서버 seoks 사용자(HOME=/srv/seoks/home)에 rclone 원격 `seoks-drive:` — backup-drive(일 09:10)·drive-inbox(2분마다, 드라이브 지시함 → seoks-ledger `dispatch/`)가 씀. 12/1 O-hq-리포트함일원화: 리포트 원문은 서버가 받자마자 드라이브 `AI/경제 리포트함`에 올리고(core/reports/drive.py) 옛 자리 원문은 report-gather가 한 번 복사(seoks-ledger `reports/` 무게 덜기는 선생님이 따로 말할 때). 남은 것: 월 묶음·주 1회 git bundle 백업(서버 cron, 코드라 토큰 0), 90일 넘은 snap 정리.

## 5. 지금 PDF를 깃허브(seoks-ledger `reports/`)에 커밋하는 곳 (11/30 12:20 조사 — 고치기는 rclone 뒤)
| 서버 작업(`core/runner/jobs.json`) | 코드 | 쓰는 자리 |
|---|---|---|
| `core-reports` | `core/mp/collect.py`, `core/reports/top.py`(`REPORT_PDF_DIR=$RUNNER_TMP/ledger/reports`) | `reports/<YYYY-MM>/<날짜>_<증권사>_<제목>.pdf` |
| `tg-getfeed`·`tg-getfeed-pdf` | `core/reports/telegram.py`(`--pdf`, `REPORT_PDF_DIR=$PWD/reports`) | `reports/<YYYY-MM>/<날짜>_<분류>_<번호>_<제목>.pdf` (+ `reports/telegram/getfeed/*_queue.jsonl`) |
| (참고) `report-keep` | `core/reports/keep.py --ledger .` | PDF는 서버 `--store` 자리에만(`server_pdf`), 깃허브 `reports/keep/`에는 목록 jsonl만 — 이미 세 층 규칙대로 |
- 11/30 12:20 seoks-ledger `reports/2026-11/` PDF 88개 141MB. 드라이브가 열리면 한 번에 옮기고 위 둘은 `REPORT_PDF_DIR`를 서버 임시 자리로 바꾼 뒤 rclone으로 드라이브에 올린다.

## 6. 허브 안쪽 기록 → 드라이브 (12/11 19:38 석스님 "사이트 파일도 너무 많은데.. 이거 구글 드라이브 충분히 활용하고")
- 서버 `hub-archive`(매주 일 03:40, `core/storage/hub_archive.py`): 다 끝난 기록(신호 편지 done·B 일감 done·B 결과·회신·일감 통로 req/out) 중 **30일** 지난 것을 달마다 tar.gz로 묶어 드라이브 `AI/원장 보관/허브/<YYYY>/<MM>/`에 올리고 md5가 같을 때만 저장소에서 지움(목록 `core/storage/hub_archive.jsonl`). 이 기록들은 1절의 '90일'보다 짧게 둔다.
- 서버 `github-tidy`(매주 일 11:40, `core/storage/branch_tidy.py`, 12/30 06:02 석스님 "깃허브 옛날 버전 것들은 다 지우고 필요해 보이는건 구글 드라이브 백업"): 모든 저장소의 옛 가지를 지운다. 합쳐진 것은 3일, 안 합쳐진 것은 7일(claude/ 아닌 이름은 14일) 지난 뒤. main에 없는 커밋은 먼저 드라이브 `AI/Seoks App/백업/깃허브 옛 가지/`에 올려 md5가 맞을 때만. 열린 PR, 작업표와 지침이 이름을 부르는 가지, 자료 가지, 키로 보이는 것이 든 가지는 남긴다. 지운 목록은 비공개 장부 `ops/github_tidy/`, 되살리기는 `branch_tidy.py restore`. 세기만 하려면 `core/runner/kick/github-tidy.txt` 끝줄에 `dry`.
- 서버 `results-media`(매일 02:20): 결과 그림을 드라이브에 올리고, 7일 지난 것은 드라이브와 md5가 같을 때만 저장소에서 지운다. 어느 파일이 드라이브 어디에 있는지는 `core/storage/results_media.json`.
- seoks.app 배포 묶음에서는 허브 안쪽 기록(core/signal·orders·agents·b·claims·runner 등 20곳)과 .py를 아예 싣지 않는다(`core/tools/deploy_cf.py` `HUB_INTERNAL`) — 1만 4천 개 → 약 1만 2천 개.
