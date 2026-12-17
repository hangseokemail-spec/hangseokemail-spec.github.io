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
- 목표 **디스크 60% 아래**. 감시 `disk-watch`(매시, core/runner/disk.py → core/ops/disk.json): 80% 휴대폰 한 줄, 90% 72시간 지난 임시 파일 자동 정리 + `core/signal/hq/inbox/` 즉시 편지. 큰 것 목록은 `disk-survey-*` 작업(once 값을 바꿔 다시) → core/ops/disk_survey.json.
- **12/17 석스님 "50% 넘으면 바로 정리·주기적으로"(nova 편지 O-nova-서버디스크)**: 12/3 28% → 12/17 55%로 하루 약 2%씩 늘었다(원인 미확인 — 서버에서 du를 못 돌려 봄). 대책: ① `disk-tidy`(일 10:40, backup-drive 09:10 뒤) = `disk.py tidy` — /srv·/var·/home 큰 것 30개 목록 + 임시 24시간 정리 + 백업 스냅숏 최근 2벌만 → `core/ops/disk_tidy.json` + 휴대폰 한 줄 ② `disk-watch`가 50% 넘으면 하루 한 번 같은 정리를 자동으로. 큰 것 목록(`top`·`unknown_gb`)을 보고 원인 작업을 고친다.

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
- seoks.app 배포 묶음에서는 허브 안쪽 기록(core/signal·orders·agents·b·claims·runner 등 20곳)과 .py를 아예 싣지 않는다(`core/tools/deploy_cf.py` `HUB_INTERNAL`) — 1만 4천 개 → 약 1만 2천 개.
