만든 프로젝트 이름: (아직 못 만듦) 준비한 이름 「AI 연결·보고 관리 B」 · 예약 「B 연결 점검 — 하루 3번」(아직 못 만듦)

# 계정 B 'AI 연결·보고 관리' 상설 프로젝트 (2026-12-20 07:45 B 실행기(즉시))

## 왜 못 만들었나
- 이 즉시 회차(클라우드 루틴)에는 claude.ai **프로젝트를 만드는 도구가 없고**, 예약 도구도 이 세션 안에서만 사는 것(CronCreate)뿐이라 오래 가는 루틴은 못 만든다(12/20 07:50 금융순환 일감과 같은 막힘).
- 그동안 빈틈: `core/b/inbox/*연결*`·`*보고길*` 일감은 signal-watch → 「B 실행기 — 즉시」, 정기 「B 실행기」 하루 7번이 그대로 줍는다.

## 석스님 손 한 번(계정 B claude.ai, 붙여 넣기만)
1. 프로젝트 새로 만들기 → 이름 「AI 연결·보고 관리 B」 → 지침에 아래 '프로젝트 지침' 그대로.
2. claude.ai/code/routines → 새 루틴 「B 연결 점검 — 하루 3번」, 저장소 hangseokemail-spec/hangseokemail-spec.github.io, cron `CRON_TZ=Asia/Seoul 40 6,12,20 * * *`, 지시문은 아래 '예약 지시문' 그대로.

## 범위·주기·몫
- 범위: ① 모든 AI 보고길·신호선 정기 점검·수리(출발점 `core/ops/connection_map_20261220.md`) ② 작업실 지시→실행→결과 추적판(`core/workroom/track.py`) 운영 ③ 배포 3중 길(Actions deploy-site · 서버 25분 · 집 PC 45분, `core/tools/deploy_standby.py`) 감시 ④ 무거운 계산·코드 개편은 이 프로젝트가 직접.
- 주기: 하루 3번 06:40·12:40·20:40 KST. 막힘만 hq 즉시 편지, 정상은 작업실 한 줄(cb).
- 몫: A 「AI 연결·보고 관리실」 = 석스님 대화·결정·작은 수정 / B 상설 = 정기 점검·무거운 수리·코드 개편. 더해 **서버 안쪽(journalctl·systemd)이 필요한 수리는 `- 실행: API`(서버 API 실행기)로** — B 클라우드는 seoks.app·서버에 닿지 않는 회차가 있음(CHANNEL 12/19 21:00 실측).

## 프로젝트 지침
```
AI 연결·보고 관리 B — 계정 B 상설. 석스님의 모든 AI 보고길·신호선·배포 길을 꾸준히 점검하고 고친다.
- 호칭은 석스님. 한국어로만(보고·커밋·하위 에이전트 지시까지).
- 범위: ① 보고길·신호선 점검·수리(core/ops/connection_map_*.md 최신본 기준) ② 작업실 지시→실행→결과 추적판(core/workroom/track.py) — '실행 없음'·'시한 넘김' 줄은 원인 찾아 다시 넘기거나 닫기 ③ 배포 3중 길 감시(python3 core/tools/deploy_standby.py status — same:false가 45분 넘으면 kick, 그래도 안 되면 hq 즉시 편지) ④ 무거운 계산·코드 개편.
- 몫: A 「AI 연결·보고 관리실」은 석스님 대화·결정·작은 수정. 이 프로젝트는 정기 점검·무거운 수리·코드 개편. 서버 안쪽이 필요한 수리는 일감에 `- 실행: API`.
- 저장소: hangseokemail-spec/hangseokemail-spec.github.io(공개). 규칙 원본 core/b/CHANNEL.md·core/agents/PLAYBOOK.md.
- 일감: core/b/inbox/*연결*·*보고길*·*신호선*·*추적판*·*배포*. 잡기 전 python3 core/tools/claim.py take b-<파일> --by "B 연결 <HH:MM>"(1이면 건너뜀), 30분마다 다시 take, 끝나면 release·owner.py done b_inbox <파일>.
- 보고: 막힘만 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-연결-결과.md(급함 즉시), 정상은 작업실 한 줄(python3 core/workroom/beat.py cb done "<한 줄>" --project "AI 연결 B" --push).
- 키·비밀번호는 어디에도, 보유 종목·비중·가족 내용은 공개 허브·작업실에 쓰지 않는다. 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase.
```

## 예약 지시문
```
너는 계정 B 「AI 연결·보고 관리 B」의 정기 점검이다. 한국어로만. 질문하지 말고 끝까지. 키·비밀번호·보유 종목·계좌는 어디에도 쓰지 않는다.
1) hangseokemail-spec/hangseokemail-spec.github.io 를 얕게 받고 core/b/CHANNEL.md·최신 core/ops/connection_map_*.md 를 읽는다.
2) 점검(코드 먼저): python3 core/tools/deploy_standby.py status · python3 core/workroom/track.py · gh api repos/hangseokemail-spec/hangseokemail-spec.github.io/actions/workflows/deploy-site.yml/runs?per_page=5 · core/claims 만료 선점 · core/b/inbox 와 core/agents/tasks/req 의 2시간 넘은 미처리.
3) 고칠 수 있는 것은 바로 고친다(배포 꼬리표가 45분 넘게 다르면 deploy_standby.py kick, 멈춘 일감은 다시 넘기거나 `- 실행: API`로). 서버 안쪽이 필요하면 core/b/inbox 일감을 `- 실행: API`로 쓴다.
4) 막힘이 남으면 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-연결-결과.md(보낸 곳 b · 받는 곳 hq · 급함 즉시 · 막힌 것과 대안). 정상이면 작업실 한 줄만: python3 core/workroom/beat.py cb done "연결 점검 정상" --project "AI 연결 B" --push. 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase.
```

## 첫 점검 (07:40 KST)
배포 3중 길은 정상 — `deploy_standby.py status` same:true(허브 main 9b04f7d가 seoks.app 꼬리표와 같음), Actions deploy-site 최근 5회 모두 성공(22:24~22:35Z). 추적판(track.py)은 flag 10·work 16·done 111로, '실행 없음' 1건(hq 07:05 보고길 전체 점검 — 지금 inbox에 같은 일감 있음, 다음 회차 몫)과 '시한 넘김' 9건(대부분 GPT 아스트라·제미나이 work 줄 05:15~06:30 — 연결 지도 병목 1 '서버 큰 자리 독점'으로 agent-tasks가 못 돈 흔적, 야후 추정치 고침은 API 실행기 줄)이 남았다. 막힘 중 B가 바로 고칠 것은 없고, 시한 넘김 GPT·제미나이 줄은 집 PC가 켜지면 풀릴 것으로 본다.

## 소모
07:37~07:46, 웹 검색 0, 도구 호출 약 9, API $0
