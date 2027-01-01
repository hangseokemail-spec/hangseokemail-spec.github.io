# 수신기 판정 처리: 디스크 고침 PR #1012 합침, 장부 sask 사본 좁힘

- 한 사람: B 실행기(정기 12:09)
- 일감: core/b/inbox/done/20270101-0923-수신기판정-20270101-0710.md

## 한 일
1. **PR #1012 합침**(12:2x, squash `dd0ec0d77c`). 합치기 전에 PR 변경을 지금 main 위에 얹어 시험 셋(`test_disk_share.py`, `test_disk_offload.py`, `test_disk_watch.py`)을 돌렸고 모두 통과. 깃허브 검사(gate)도 초록, 충돌 없음.
2. **sask 사본 좁히기**(커밋 `fb4c431229` + 뒤 고침). 두 작업이 읽고 쓰는 곳을 코드로 확인함.
   - signal-ask(`core/agents/ask_two.py`): 장부에서 `future/signal/ask/`만 읽고 씀. 아스트라(codex)는 임시 폴더에서 돌아 장부를 안 읽음.
   - credit-work(`core/agents/ask_credit.py`): `command/credit/일감.json`, `command/credit/쓴것.jsonl`, 일감마다 정한 물음 폴더. 두 작업이 올리는 폴더(jobs.json commit paths)도 `future/signal/ask`, `command/credit` 둘뿐이라 물음 폴더도 이 안에 있어야 함.
   - 실행기에 `own_only` 기능을 더함(`core/runner/runner.py` `own_sparse`). `jobs.json` `repos.seoks-ledger.own_only.sask = ["/future/signal/ask/", "/command/credit/"]`. 맨 위 파일은 둠. 목록에서 빼면 다시 다 펼침.
   - 크레딧 일감의 폴더가 사본에 없으면 실행 기록에 "폴더가 사본에 없음 — own_only에 더할 것"을 찍게 함(조용히 일을 거르지 않게).
   - 두 작업의 enabled는 바꾸지 않음.
3. 시험: `test_disk_share.py`에 own_only 칸(좁힘, 적힌 폴더 안 새 파일 올리기, 목록 빼면 다시 펼침, 다시 넣으면 다시 좁힘)을 더해 통과. `test_keep_local`, `test_commit_push`, `test_watch_share`, `test_still`, `test_to_fetched`, `test_ask_credit`도 통과.
4. 두 번째 시각: 이 세션에 codex·agy가 없고 집 PC 원격 세션도 닿지 않아 아스트라·네온 검토는 못 받음. 대신 따로 띄운 클로드 검토자에게 코드만 주고 봤음. 받은 것 1: `sparse-checkout disable` 뒤에도 규칙 파일이 남아 같은 목록을 다시 넣으면 좁히지 않던 것 → 고침(켜져 있을 때만 같다고 봄).

## 디스크
- 서버에서 직접 재지 못함(이 회차는 서버에 닿지 않음). 마지막 서버 기록 `core/ops/disk.json` 11:16: 82.2%, 빈 곳 10.1GB.
- 어림: sask 사본이 다음 회차에 좁혀지면 0.4GB 안팎이 빔(장부 사본 한 벌 0.45~0.5GB 기준, scredit 사본은 #1037로 이미 없어짐). #1012 몫(0.5~1GB)과 합쳐 1~1.5GB. 다음 disk-watch 기록에서 확인할 것.
