# 텔레그램 중계 `core/notify/`

클라우드 예약은 서버에 들어갈 수 없어 텔레그램을 직접 못 보낸다. `out/<YYYYMMDD-HHMM>-<제목>.md` 한 장을 올리면 서버 작업 `notify-relay`(core/runner/jobs.json)가 서버의 `seoks-notify`(텔레그램 봇, 서버 봇 쪽 설치)로 그 글을 보내고 `sent.json`에 결과를 적는다(실패면 최대 3번). `check.json`은 보내지 않고 길만 본 기록(`send.py --check`).

- 텔레그램은 **시킨 일이 끝났을 때·막혔을 때만**(선생님 11/30). 예약 소식·정기 보고는 보내지 않는다.
- 키·보유 종목·개인 정보는 쓰지 않는다. 3,800자 넘으면 자른다.
- 12/1 고침(O-hq-12월2일준비 ⑩): 11/30~12/1 아무것도 안 간 까닭은 감시 경로가 폴더 이름이라 실행기가 변화를 못 본 것 — `runner.py` tree_sig가 폴더 이름도 받게 고쳤다. 예비 길 `core/runner/kick/notify-relay.txt`. 09:43 아침발행 글은 8시간 늦어 보내지 않음으로 적어 둠(sent.json).
- `morning_brief.py`: 준비표·신선도·교차 확인을 한 통으로(once 작업 morning-brief-1202, 12/2 07:20).
- **12/1 17:20 시험 결과 — 길은 열렸고 마지막 한 칸이 막힘**: 중계 작업은 돌지만 `seoks-notify`가 봇 토큰 파일 `/home/seoks-agent/.claude/channels/telegram/.env`를 실행기 사용자(seoks, uid 995)로 못 읽음(PermissionError, rc=1). 서버에서 한 번만: `sudo setfacl -m u:seoks:x /home/seoks-agent /home/seoks-agent/.claude /home/seoks-agent/.claude/channels /home/seoks-agent/.claude/channels/telegram && sudo setfacl -m u:seoks:r /home/seoks-agent/.claude/channels/telegram/.env` (선생님 Lightsail 터미널, 또는 서버 텔레그램 봇에게 sudo 없이 같은 setfacl을 자기 파일에). 그 뒤 `out/`에 시험 한 장. 그 전까지 07:20 아침 요약은 `morning_brief.py --fallback`이 hq 편지(급함: 즉시)로 앱 알림 길에 맡긴다.
- `send.py`는 실패하면 인자·표준 입력·진짜 HOME을 차례로 해 보고 끝 줄(키 꼴은 가림)을 `sent.json`에 남긴다.
