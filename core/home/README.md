# 집 PC 일꾼 `core/home/` (2026-12-19 석스님 — "이 컴이 켜 있을 때 무거운 작업은 여기서 돌리자")


> 12/25 11:27 석스님: "우선순위를 전체 공지해.. 전략실에도 전하고.. 이 컴이 켜 있으면 모든 처리 작업의 1순위는 이 자체 컴이야. 서버는 이 컴이 꺼 있을때만 하는걸로 하고.. 노트북 켜 있거나 학교 컴이 켜 있어도 서버보다는 다 연산처리력이 좋으니까 각자 자체컴에서 처리한걸 서버에 올리는 형태로 진행해"
> 11:27 "지금 이 컴 사양이 제일 좋으니까 켜 있으면 가장 적극적으로 활용해"

**처리 순서(모든 계정·스레드·예약 공통, 이 절이 원본)**: ① 집 PC(1순위, 가장 많이 씀) → ② 노트북(계정 B가 쓰는 컴)·학교 PC(공개 자료 계산만) → ③ 서버는 PC가 모두 꺼졌을 때만. PC에서 처리한 결과를 허브·장부에 올린다. 서버에 남는 작업은 `core/home/plan.json`에 이유가 한 줄씩 있고(`python3 core/home/plan.py show`), 이유는 서버 자체 일(실행기·감시·키)과 서버에 있어야만 하는 것(사이트·API·상태 폴더)뿐으로 줄여 간다. 새 작업을 등록할 때 `home_first`를 따로 적지 않아도 PC 먼저가 기본이다 — 서버에 둬야 하면 `stay_server: "이유"`를 적는다. 학교 PC에는 비공개 장부·계좌·키가 필요한 작업을 보내지 않는다(작업표 판정 private, PC 설정 public_only).

석스님 집 윈도우 PC(desktop-knu9eat)가 **켜져 있고 로그인돼 있을 때만** 허브 일감을 먼저 집는다. 꺼져 있으면 지금처럼 서버·Actions가 한다 — 끊김 없음.

## 어떻게 도나
- PC 쪽 고정 파일은 `C:\Users\user\seoks-hq\` 의 `launch.py`(작업 스케줄러 `SeoksHomeWorker`, 로그온 때 pythonw로 창 없이)·`setup.bat`(한 번 설치)·`hub\`(허브 사본)·`venv\`.
- launch.py가 30초마다(`config.json` poll_s) 허브를 원격 main 그대로 맞추고 `core/home/worker.py --once`를 부른다 → **일꾼 코드·설정은 허브에서 고치면 다음 바퀴부터 바로 적용**(PC에 다시 손댈 일 없음).
- 상태: PC `seoks-hq\status.json`·`log.txt`·`diag.json`, 허브 `core/ops/home_worker.json`(하루 한 번 — 사양·도구 버전만).
- 끄기: `config.json`에서 `heavy: false`, PC에서 `seoks-hq\stop.txt` 두기, 또는 작업 스케줄러에서 사용 안 함.

## 1단계 — 무거운 계산(`core/heavy/`) 집 먼저 (지금 켜짐)
- 집 일꾼: out 없고 `home_failed` 없고 `private` 아닌 req를 `claim.py take heavy-<id> --by home-<기기>`로 선점 → `core/heavy/run.py`를 `HEAVY_ONLY=<id>`·`HEAVY_BASH=<Git Bash>`로(명령은 bash, `python3`·`pip`은 seoks-hq venv) → 성공이면 결과·out 올리고 선점 지움. 실패면 req에 `home_failed`를 적어 푸시 → Actions가 대신.
- Actions(heavy.yml → run.py): **90초(`HOME_WAIT`) 기다린 뒤** 원격을 보고 집 선점이 살아 있는 req는 건너뜀. PC가 꺼져 있으면 90초 늦게 예전처럼.
- 한 바퀴에 한 건 — 여러 장이면 집이 하나 잡는 사이 Actions가 나머지를 집어 나눠 돈다.
- 집이 돌다 PC가 꺼지면 선점은 ttl(제한 시간+15분) 뒤 만료 — 다시 돌리려면 req를 새 이름으로 푸시.
- out JSON `where`에 어디서 돌았는지(`actions`·`home-<기기>`).

## 2단계 — GPT·제미나이 일감(`core/agents/tasks/`) 집 먼저 (켜짐 — 12/19 12:20 B, `config.json` `tasks: true`)
- **집이 맡는 것**: to가 gpt·gemini인 (일감, 쪽) 중 ① 커밋한 지 40초 안 된 새 일감, ② **10분 넘게 결과가 없는 밀린 일감**(서버가 막혔을 때 — 목록 뒤에서부터, 새 일감용으로 한 자리 남김). 동시 5건(`tasks_max`). 판정은 `run.py` `home_ok` 한 곳(집·서버가 같이 씀).
- **맡지 않는 것**: 아침 발행 일감(`"morning": true`·`MORNING_KEEP` 낱말), `"where": "server"`, claude·api·muse·grok 쪽, `job`+`key`(중복 막기 장부) 일감, 한 번 실패한 것, not_before 전, 제미나이 주간 한도가 바닥일 때(서버의 대체 길로).
- **도는 법**: `tasks.py start`가 `claim.py take agent-task-run-<id>-<쪽> --by home-<기기>` → 뒤에서 `tasks.py run` → 결과는 서버와 같은 모양(`write_result`, 메타에 `where: home-…`, md는 머리 주석 끝)으로 **끝나는 대로 바로** 푸시(작업 폴더를 안 쓰는 `seoks-hq/push.git`에서 커밋만 만들어 밈 — launch.py의 되돌리기와 안 부딪힘)하면서 선점도 지움.
- **CLI 부르기**(`cli.py`): codex는 npm 안 `codex.exe`에 지시문을 **표준 입력**으로(셸·앱·확장·브라우저 도구 끔, 사용자 설정 안 읽음, 웹 검색만), agy는 `agy.exe -p`에 바로(명령줄 2.8만 자 넘으면 작업 폴더 `prompt.md`). agy는 표준 입력 지시문을 안 받음(12/19 확인).
- **실패하면** err.json(tries 1) + 깨우기 `core/runner/kick/agent-tasks.txt`를 같이 올려 서버가 한 번 더. 그 회사는 60분 동안 집에서 쉼(로그인 풀림·한도 대비). 집이 돌다 꺼지면 선점 만료(제한 시간+12분) 뒤 서버 예비 시각(켜지는 창 30분마다)이 줍는다.
- **서버 짝**(`run.py` `home_wait`·`home_took`): 새 일감이면 커밋 뒤 55초까지 한 번 기다렸다가 원격을 다시 받고, 한 건 시작 직전마다 원격에 집 선점·결과가 있으면 건너뜀. 아침 일감이 섞인 실행은 기다리지 않음. 둘이 같은 파일을 올려도 먼저 것이 남고, 장부 `_eval.jsonl`은 합쳐짐(`.gitattributes` union).
- **시험**: `python3 core/home/test_tasks.py`(가짜 허브·가짜 CLI, 통과 20). 윈도우에서 직접 보려면 `core/heavy/req/`에 `{"name":"home_probe","args":"cli"}` 한 장 → 30초~1분 뒤 `core/home/probe_out/<id>.txt`(정해 둔 시험만, 새 시험은 `probe.py`에 함수로 더함 — 공개 저장소라 키·메일·계정 줄은 지우고 씀).

## 3단계 — 서버 작업 일부를 집 PC에서 먼저 (켜짐 — 12/19 12:38 B, `config.json` `runner: true`. 석스님 12/19 10:28 "이 컴이 켜져 있으면 서버 대용으로")
- **켜져 있는 때**(`config.json` `on_hours`): 평일 17:30~20:30, 주말 07:00~21:00(대략). 이 창 밖이면 서버는 집에 묻지 않고 바로 돈다.
- **지금 대상**(`core/runner/jobs.json` `home_first: true`): `chart-daily`·`radar-yf`. 고르는 기준 — 비밀값이 없고, 서버에만 쌓인 캐시·자료 폴더(`/srv/…`, `$RUNNER_ROOT`)에 기대지 않는 무거운 작업만(예: `analyst-score`는 서버 이력 캐시로 채점하므로 뺌).
- **서버 작업표의 배포(`deploy-site`)는 여기서 잡지 않는다** — `runjobs.py` `NEVER`. 집 배포는 아래 5단계의 따로 도는 바퀴(12/20 석스님 지시로 12/19 11:15 '열쇠를 집 PC에 두지 않음' 공지를 바꿈).
- **서버 쪽**(`runner.py` `home_ask`·`home_check`): 차례가 오면 허브에 표시 `core/home/run/<작업>-<YYYYMMDDHHMM>.json`을 올리고 **잠금도 자리도 쥐지 않은 채** 다음 작업으로. 1분마다 다시 봐서 ① `done`이면 그 결과를 자기 기록으로(뒤잇기 작업도 그대로 이어짐) ② 집 선점이 살아 있으면 기다림 ③ 100초 안에 안 잡았거나·`home_failed`·선점 만료면 서버가 그대로 돈다.
- **집 쪽**(`runjobs.py`): 표시(10분 안)를 `claim.py take runner-<작업>-<시각>`으로 잡아 한 번에 하나, 뒤에서. 서버와 같은 차례(사본 최신 → `skip_if` → cmd → 커밋·푸시)와 같은 환경 이름(`RUNNER_*`, 집은 `RUNNER_WHERE=home`). 사본은 `seoks-hq/src/`, 캐시는 `seoks-hq/cache`, 기록은 `seoks-hq/runner/<작업>.log`. 패키지는 `core/home/requirements.txt`(바뀌면 저절로 다시 깖).
- **비밀값**: PC `seoks-hq/secrets.env`(허브에 없음)에서 그 작업 `env` 이름만 넘긴다. 이름이 빠져 있으면 잡지 않음(`skip-secret`). 지금 대상은 비밀값이 필요 없어 파일이 없어도 된다.
- **새로 넣을 때**: 작업표에 `home_first: true` → 리눅스 전용 경로·명령이 없는지 보고 → 켜지는 창에 표시를 한 장 올려 확인. 빼려면 그 줄을 지운다.
- **시험**: `python3 core/home/test_runjobs.py`(진짜 runner.py와 맞물림, 통과 12).
- 작업실 한 줄: 5분에 한 번 `who: home`으로 보낸다 — 작업실 쪽이 이 이름을 받기 전까지는 조용히 버려진다(판단에는 안 씀).

## 4단계 — 두 번째 PC(2순위, 12/20 05:2x 석스님 "다른 pc 1순위, 이거 2순위, 3순위는 기존대로 서버")
- 순서: ① `config.json` `primary`(집 PC `home-desktop-knu9eat`) → ② 그 밖의 PC(22초 뒤, 안 잡힌 새 일감·12분 넘게 밀린 일감) → ③ 서버(예전 그대로 55초 뒤). 선점이 하나뿐이라 둘이 같은 일감을 하지 않는다.
- 2순위 PC는 `config.json` `second` 값을 덮어씀 — GPT·제미나이 일감만 동시 3건, 무거운 계산·서버 대용은 끔(쓰는 중인 PC가 느려지지 않게). 그 회사 CLI가 안 깔려 있으면 그 일감은 잡지 않음(`tasks.py` `able`).
- 설치: PowerShell에 `irm https://raw.githubusercontent.com/hangseokemail-spec/hangseokemail-spec.github.io/main/core/home/setup/setup.ps1 | iex` — 깃허브·ChatGPT 로그인 두 번만 사람 손. 파일은 사용자 폴더 `seoks-hq\`, 시작프로그램 `SeoksHomeWorker.vbs`. 멈추기 `seoks-hq\stop.txt`, 지우기는 그 둘을 지움. 윈도우에서 실제 설치는 아직 안 해 봄(12/20 05:35).
- 진단은 `core/ops/home_worker_2.json`.

## 5단계 — seoks.app 배포 3순위(12/20 석스님 07:18 "1순위 깃허브 액션 … 2,3순위는 이 PC나 AWS 서버 … 어디 하나 막히면 다른쪽이 뚫어주지")
- 순서: ① Actions `.github/workflows/deploy-site.yml`(푸시·dispatch·10분 살피기) → ② 서버 `deploy-site`(꼬리표가 25분 넘게 다를 때) → ③ 집 PC(45분 넘게 다를 때). 모두 같은 꼬리표 `seoks.app/deploy-stamp.json`을 본다(`core/tools/deploy_standby.py`).
- 집 쪽(`deploy.py`, `config.json` `deploy: true`·`deploy_grace_min: 45`): 10분마다 `deploy_standby.py due --tier home` → 1이면 `claim.py take deploy-home`(PC 둘이 겹치지 않게) → 뒤에서 원천 10곳을 `seoks-hq/deploysrc/`에 최신으로(Actions '원천 저장소 받기'와 같은 목록, 하나라도 못 받으면 올리지 않음) → `deploy_cf.py`(`RUNNER_WHERE=home`·`DEPLOY_BY=home`). 결과 `seoks-hq/deploy/result.json`·`deploy.log`, 작업실 한 줄(`who: home`).
- 열쇠: PC `seoks-hq/secrets.env`의 `CLOUDFLARE_API_TOKEN`·`CLOUDFLARE_ACCOUNT_ID`가 있을 때만. 없으면 조용히 '열쇠 없음 — 3순위 대기만'(status·진단 `deploy_keys`). **넣을 토큰은 Cloudflare Pages 편집만 되는 좁은 토큰을 따로 만들어서**(석스님 몫 — 이름만 적음, 값은 어디에도 안 씀).
- KEEP_SECRET: 서버가 이미 Pages에 넣었으므로 `seoks-hq/deploy/seoks/state/keep_secret.put`을 미리 둬서 덮지 않는다(Actions와 같음).
- wrangler: 없으면 `npm i -g wrangler@4`를 하루 한 번 시도(node 있음). 진단 `wrangler` 칸에 버전.
- 2순위 PC는 끔(`second.deploy: false`). 시험 `python3 core/home/test_deploy.py`(통과 10).
