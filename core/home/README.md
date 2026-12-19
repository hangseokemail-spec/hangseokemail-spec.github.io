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

## 2단계 — CLI 일감(`core/agents/tasks/`) 집 먼저 (준비 중, `tasks: false`)
체감이 가장 큰 곳(협의체·두 번째 시각 답이 서버 큰 자리 차례를 안 기다림). 집 PC의 codex·agy 로그인 상태를 `home_worker.json`으로 확인한 뒤, 서버 `agent-tasks`가 req 푸시 90초 안에는 집 선점을 기다리게 고쳐 켠다. 아침 발행 일감(윤문·브리프)은 계속 서버.
