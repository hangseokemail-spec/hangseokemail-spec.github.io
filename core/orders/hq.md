# 지휘 본부 주문서

## O-hq-1 계정 A에 이관 예약 만들기  [상태: 완료(11/26)]
- 만든 예약 7개(현황판 코멘트·가중치, 사요, Picker 주간·월간, TOP100 화목·토)는 `handover.json`에 id와 함께 적었다. 처음에는 점검 모드로만 돌고, B가 옛 예약을 끈 뒤(b_off) 본 실행을 한다.

## O-hq-2 얼리기(W-HQ-2)  [상태: 완료(11/26)]
- 비공개 `hangseokemail-spec/seoks-ledger` 만듦. `freeze` 액션: 화~토 07:20, 토 08:40, 일 12:20 KST. 첫 실행 11/26 20:06 성공(원천 7곳, 태그 f-2026-11-26).

## O-hq-3 주문서 실행기(13:17·21:17)·신선도 알림(07:47)·합동 검토(둘째 일요일 16:13)  [상태: 완료(11/26)]

## O-hq-4 Finviz 전 종목 스냅샷 얼리기  [상태: 완료(11/26)]
- seoks-ledger 비밀값 `FINVIZ_KEY`(선생님이 11/26 넣음). `freeze` 액션 평일 07:20 실행 때 스크리너 4화면(개요·밸류·재무·기술)을 합쳐 `snap/finviz/screener.csv`에 저장. 첫 실행 11/26 20:47 — 5,576종목 × 43열. 3,000종목 미만이면 전날 값 유지 + 실패 표시. 제한 등급(공개 금지).

## O-hq-5 멈춘 깃허브 Actions 조사 → 서버 작업표로 (11/28 13:25, 14:41 고쳐 씀)  [상태: 완료(11/28 15:10 — A 실행기, 회신 replies/2026-11-28-1505-hq-O-hq-5-7.md)]
- 까닭: 11/28 09:40부터 깃허브 계정 표시로 Actions·Pages가 멈춤. **11/28 14:36~14:40 선생님 결정(새 판)**: 깃허브는 코드·자료 창고로만, 아마존 서버(3.34.169.45)가 시계·계산, 화면은 Cloudflare(seoks.app), 글·판단은 계정 A Claude 예약. 계정 B는 없는 것으로 본다. 계획판: 프로젝트 문서 `claude/seoks-새판-서버이전-1판-2026-11-28.md`.
- 할 일: ① 9개 저장소의 `.github/workflows/*.yml` 전부를 표로(이름·KST 시각·run 단계·비밀값 이름·외부 접속 주소·커밋 경로·12/1 아침에 꼭 필요한가) ② 그 작업들을 O-hq-7의 `core/runner/jobs.json` 항목으로 옮겨 적고, 클라우드 작업 환경에서 한 번씩 돌려 걸린 시간을 적는다(비밀값 필요한 것은 건너뜀) ③ 문서는 `core/runner/README.md` ④ 워크플로 yml은 지우지 않고 맨 위에 `# 2026-11-28부터 아마존 서버(core/runner)가 대신 돌림 — 깃허브 복구 뒤에도 켜지 말 것` 한 줄 + schedule 줄 주석 — 단, 서버가 실제로 도는 것을 확인하기 전까지는 갈래 `wip/actions-off`에 준비만.
- ③ 덧붙임(O-hq-6, 선생님 승인 11/28 14:31 — O-picker-4 회신): chart-daily를 대신 돌릴 때 `chart/tools/sayo.py flags`도 한 번 돌려 data/sayo/flags.json을 올린다(토큰 없음).
- 예약은 만들지 않는다.
- 실행: A 실행기
- 참고(14:36에 첫 판으로 시작한 실행기 결과, 회신 `replies/2026-11-28-1450-hq-O-hq-5.md`): 워크플로 표·잰 시간은 `core/ops/actions-fallback.md`, yml 그대로 돌리는 도구 `core/tools/run_actions.py`(jobs.json cmd를 이 한 줄로 쓸 수 있음), Pages·raw 404 대비 읽기 `core/tools/ghfetch.py`(신선도 감시·정시 기록·모델 엔진에 적용). top100/daily·bridge-model은 실제로 돌려 올림.

## O-hq-6 작은 일 셋 — Picker flags·회신 읽음 표시·구구탑 주소 기록 (11/28 14:35)  [상태: 완료(11/28)]
- ① O-picker-4 '지휘 본부 판단 필요' → 넣음(선생님 승인 11/28 14:31): O-hq-5에 "chart-daily를 대신 돌릴 때 `chart/tools/sayo.py flags`도 한 번" 줄 더하고, 지금 flags를 한 번 다시 계산해 올린다. ② `replies/LAST_READ` → 2026-11-28 13:35. ③ CLAUDE.md 3절 구구탑 줄에 https 하위 주소 이전 기록만(projects.json url은 그대로).
- 실행: A 실행기

## O-hq-7 서버 실행기 `core/runner/` (11/28 14:41)  [상태: 완료(11/28 15:10 — A 실행기, 서버 설치는 구구탑 프로젝트 몫 — 회신의 설치 글)]
- 할 일: `jobs.json`(name·cron KST·repo·cmd·env 이름만·timeout_min·commit·after·enabled — Actions 전부 + 배포 5개 deploy_cf.py, Picker chart-daily 뒤 `chart/tools/sayo.py flags`) · `runner.py`(표준 라이브러리, systemd 타이머 1분, 한 번에 하나, nice 15·메모리 상한, `/srv/seoks/repos/<repo>` 얕게, 바뀐 것만 커밋·pull --rebase·push, `core/ops/runner_log.jsonl` 하루 한 번 묶어 커밋, 같은 날 성공이면 건너뜀·작업별 잠금·2연속 실패면 회신, 놓친 것 한 번 줍기, `--dry`·`--run`) · 비밀값은 서버 `/etc/seoks/secrets.env`(600)만, 저장소엔 `secrets.example` · `bootstrap.sh`(멱등, 구구탑 서비스·포트·nginx·인증서는 안 건드림) · 시험(`--dry` + 비밀값 없는 작업 하나 `--run`, 커밋은 `wip/runner-test`) · 회신에 구구탑 프로젝트에 전할 설치 글·선생님이 넣을 비밀값 이름·끌 수 있게 된 Claude 예약 목록.
- 예약은 만들거나 끄지 않는다(지휘 본부 몫).
- 실행: A 실행기

## O-hq-8 구구탑 https 주소 교체·서버 운영 경계 기록·서버 토큰 한 줄 (11/28 16:17)  [상태: 완료(11/28 16:45 — A 실행기, 회신 replies/2026-11-28-1640-hq-O-hq-8.md)]
- ① 구구탑 https 완료(구구탑 16:00 확인) → `home/app.js` SECTIONS 구구탑 href·`projects.json` 구구탑 url을 `https://gugutop.seoks.app/`로, CLAUDE.md 3절·README '읽는 곳' 표 정리, 점검·배포 확인. ② 선생님 결정(16:14): 게임·앱이 쓰는 서버의 설치·운영은 각 앱 프로젝트가 독립적으로, 지휘 본부는 이름·한 줄 소개·주소·표지로 홈페이지 배치만 → hq.md 한 창구 원칙·seoks-ledger `mail/README.md`에 한 줄. 본부 실행기 `core/runner`는 본부 자체 일(구구탑 서버에 설치 — 선생님 16:15). ③ `mail/gugutop/out/`에 답장. ④ 서버 토큰: 구구탑이 `/etc/seoks/secrets.env`에 `GITHUB_TOKEN=`(root 600)·`sudo seoks-set-token` → runner·bootstrap·seoks-secret·git-cred가 `GITHUB_TOKEN`도 읽고, 파일 소유자가 root여도 돌게, 값이 화면·로그에 안 남게. 설치 글·한 줄 판. ⑤ 회신.
- 실행: A 실행기
