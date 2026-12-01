# 텔레그램 중계 `core/notify/`

클라우드 예약은 서버에 들어갈 수 없어 텔레그램을 직접 못 보낸다. `out/<YYYYMMDD-HHMM>-<제목>.md` 한 장을 올리면 서버 작업 `notify-relay`(core/runner/jobs.json)가 서버의 `seoks-notify`(텔레그램 봇, 서버 봇 쪽 설치)로 그 글을 보내고 `sent.json`에 결과를 적는다(실패면 최대 3번). `check.json`은 보내지 않고 길만 본 기록(`send.py --check`).

- 텔레그램은 **시킨 일이 끝났을 때·막혔을 때만**(선생님 11/30). 예약 소식·정기 보고는 보내지 않는다.
- 키·보유 종목·개인 정보는 쓰지 않는다. 3,800자 넘으면 자른다.
- 12/1 고침(O-hq-12월2일준비 ⑩): 11/30~12/1 아무것도 안 간 까닭은 감시 경로가 폴더 이름이라 실행기가 변화를 못 본 것 — `runner.py` tree_sig가 폴더 이름도 받게 고쳤다. 예비 길 `core/runner/kick/notify-relay.txt`. 09:43 아침발행 글은 8시간 늦어 보내지 않음으로 적어 둠(sent.json).
- `morning_brief.py`: 준비표·신선도·교차 확인을 한 통으로(once 작업 morning-brief-1202, 12/2 07:20).
