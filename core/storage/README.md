# 저장 구조 — 세 층 (2026-11-30 O-hq-저장구조)

선생님 11/30 09:11 "같이 넣어줘. 스킬도 만들자". 계획: claude.ai 프로젝트 「Seoks App(통합 전략팀)」 문서 「저장구조-성장루프-1판」.
왜: 11/30 실측 seoks-ledger 64MB(리포트 PDF 약 55MB — 12:20 다시 재니 `reports/` 142MB), news-data 221MB, 둘 다 하루 약 15MB씩 늘어 두 달쯤 뒤 1GB에 닿는다.

## 1. 세 층
| 층 | 어디 | 무엇을 | 얼마나 |
|---|---|---|---|
| 작업용 | 깃허브(허브·seoks-ledger·news-data 등) | 코드, 지침, 작은 원장(jsonl·json), 화면 자료 | 최근 90일 |
| 임시 | AWS 서버(`/srv/seoks/…`, 실행기 `$RUNNER_ROOT`) | 내려받은 원문·중간 파일·캐시 | 7~14일 |
| 영구 원본 | 구글 드라이브 `AI/원장 보관/` | 지난 원장 묶음, 리포트 원문, 저장소 백업 | 지우지 않음 |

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
