# 집 PC 일꾼 `core/home/` (2026-12-19 석스님 — "이 컴이 켜 있을 때 무거운 작업은 여기서 돌리자")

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

## 3단계 — 서버 작업 일부를 집 PC에서 먼저 (석스님 12/19 10:28 "이 컴이 켜져 있으면 서버 대용으로", 설계 전략실 · 구현 B 일감 `core/b/inbox/20261219-1035-집PC일꾼-3단계-서버대용.md`)
- **켜져 있는 때**(`config.json` `on_hours`): 평일 17:30~20:30, 주말 07:00~21:00(대략). 이 창 밖이면 서버는 집을 기다리지 않는다 — 지금과 똑같이 돈다.
- **같은 길**(1·2단계와 같은 '집 먼저, 서버 예비'): 서버 실행기 작업표(`core/runner/jobs.json`)에 `home_first: true`인 작업은, 창 안이면 차례가 와도 바로 돌지 않고 허브에 깨우기 표시(`core/home/run/<작업>-<시각>.json`)를 푸시한 뒤 90초 기다린다. 집 일꾼이 `claim.py take runner-<작업>-<시각> --by home-<기기>`로 잡아 돌리면 서버는 건너뛰고, 안 잡히면(꺼짐·실패) 서버가 그대로 돈다. 집이 돌다 실패하면 `home_failed`를 적어 서버가 다시.
- **집으로 보낼 작업(메모리·시간 큰 것)**: chart-daily(294~671MB·2분+), deploy-site(wrangler 700MB — 12/19 서버 메모리 바닥의 한 원인), 그 밖 heavy 표시 작업 중 비밀값이 집에 있는 것. 아침 발행 창(화~토 04:20~08:45)의 정시 작업은 집이 꺼져 있으므로 서버 그대로.
- **주말 낮이 가장 큰 몫**: 서버는 13~21시 게임 시간에 heavy를 미루는데, 집은 주말 07~21시 켜져 있어 그 시간을 그대로 받는다.
- **비밀값**: 집에서 돌 작업이 쓰는 키는 PC `C:\Users\user\seoks-hq\secrets.env`(허브에 없음, 석스님이 한 번 넣음 — 이름 목록만 이 문서에). 키가 없는 작업은 집이 잡지 않는다(`skip-secret`).
