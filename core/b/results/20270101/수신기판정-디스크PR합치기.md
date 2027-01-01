# sask 사본은 0.48GB에서 6MB로 줄도록 고쳤고, PR #1012는 아직 합치지 않았습니다

- 지금 상태: 고침 둘 다 초안 PR에 있습니다. 합쳐야 서버에 적용됩니다.
- 서버 디스크: 80.1%, 빈 곳 11.3GB(1/1 09:13, 서버가 쓴 `core/ops/disk.json`). 이 회차는 서버에 들어가 직접 재지 못했습니다.

## 1. PR #1012
- main과 합친 상태에서 `test_disk_share.py`, `test_disk_offload.py`, `test_disk_watch.py`를 돌려 모두 통과했습니다.
- 합치지 않은 이유: 이 세션에는 깃허브에서 읽은 글만으로 PR을 합치지 말라는 규칙이 있습니다. 일감 편지도 저장소의 글이라 여기에 걸립니다.

## 2. sask 사본
- 쓰는 작업은 `signal-ask`와 `credit-work` 둘뿐이고, 읽고 쓰는 폴더는 `future/signal/ask`와 `command/credit` 둘입니다. 코드, 작업표의 올릴 경로, 장부 `command/credit/일감.json`의 folder를 모두 봤습니다.
- `jobs.json`의 `own_only`에 그 두 폴더를 적고, 실행기가 그 사본만 그렇게 펼치게 했습니다. 두 작업의 켜짐과 꺼짐, 시각은 그대로입니다.
- 실제 장부로 재니 펼친 파일이 483MB에서 5.8MB로 줄었습니다. 두 작업이 찾는 남은 물음 수(24개)는 줄이기 전과 같았습니다.
- 나중에 일감이 다른 폴더를 쓰게 되면 `credit-work`가 일감 없음으로 지나치지 않고 이유를 적고 멈춥니다.
- 시험: 접힌 사본에서 올려도 안 펼친 파일이 지워지지 않는지를 `test_disk_share.py`에 더했습니다. `test_ask_credit.py`, `test_keep_local.py`, `test_commit_push.py`도 통과했습니다.

## 예상
- #1012의 `watch` 0.49GB와 이번 0.48GB를 합쳐 1GB 가까이, 1.7%포인트쯤입니다. 서버에서 잰 값이 아니며, 70% 아래로는 내려가지 않습니다.
