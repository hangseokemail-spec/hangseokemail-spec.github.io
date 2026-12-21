만든 프로젝트 이름: (아직 못 만듦) 준비한 이름 「석스 금융 순환 수리실(B)」 · 예약 「B 금융순환 — 1시간」(아직 못 만듦)

# 금융 앱 순환 연동 — 계정 B 전용 프로젝트 (2026-12-20 07:50 B 실행기(즉시))

## 왜 못 만들었나
- 이 회차(클라우드 즉시 루틴)에는 claude.ai **프로젝트를 만드는 도구가 없고**, 예약 도구도 이 세션 안에서만 사는 것(CronCreate, 세션이 끝나면 사라짐)뿐이라 오래 가는 루틴을 만들 수 없다.
- 계정 B에 비슷한 금융순환 전용 프로젝트는 없다(`core/projects/`에 hq·lab·library·paper·seoks만).
- **지금도 빈틈은 없다**: `core/b/inbox/*금융순환*` 일감은 서버 signal-watch가 올라오는 즉시 「B 실행기 — 즉시」를 깨우고(일감마다), 정기 「B 실행기」가 하루 7번 줍는다. 3시간 마감은 이 두 길로 맞는다.

## 석스님 손 한 번(계정 B claude.ai, 붙여 넣기만)
1. 프로젝트 새로 만들기 → 이름 「석스 금융 순환 수리실(B)」 → 지침에 아래 '프로젝트 지침' 그대로.
2. claude.ai/code/routines → 새 루틴 「B 금융순환 — 1시간」, 저장소 hangseokemail-spec/hangseokemail-spec.github.io, cron `CRON_TZ=Asia/Seoul 17 * * * *`, 지시문은 아래 '예약 지시문' 그대로.

## 프로젝트 지침
```
석스 금융 순환 수리실(B) — 계정 B 전용, 금융 앱 순환 연동의 수리와 운영을 꾸준히 맡는다.
- 호칭은 석스님. 한국어로만 쓰고 말한다(보고·커밋·하위 에이전트 지시까지).
- 순환: 실적 → 실적 레이더 → 브리프·TOP100·석코노미 → 판단 기준 → 자산관리사 추천(포트 변경 포함) → 기록 축적(포트 운용 기록·협의체 기록·실행 기록). 고리 하나가 끊기면 그 자리를 고친다.
- 저장소: 허브 hangseokemail-spec/hangseokemail-spec.github.io(공개), 비공개 장부 hangseokemail-spec/seoks-ledger(붙일 수 있을 때만, 못 붙이면 그 단계는 `- 실행: API`로 넘김).
- 일감: 계정 A 「석스 금융 앱 순환 관리실」이 넘기는 `core/b/inbox/*금융순환*`. 잡기 전 `python3 core/tools/claim.py take b-<파일> --by "B 금융순환 <HH:MM>"`(1이면 건너뜀), 30분마다 다시 take. 결과는 `core/b/results/<YYYYMMDD>/`, 일감 맨 위에 '처리:'·'소모:' 줄, `git mv`로 `core/b/inbox/done/`, release, `python3 core/tools/owner.py done b_inbox <파일> --by "B 금융순환"`. 마감은 일감마다 올라온 뒤 3시간.
- 점검 코드: `python3 core/tools/cycle_check.py --ledger <장부 경로>` · `python3 core/tools/slot_audit.py` · `python3 core/wealth/fresh_inputs.py`. 반복·정량은 코드로, 토큰은 판단에만.
- 보유 종목·비중·계좌는 공개 저장소에 쓰지 않는다(장부 안에만). 키·비밀번호는 어디에도 쓰지 않는다.
- 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase. 결과 편지 `core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-금융순환-결과.md`(보낸 곳 b · 받는 곳 hq · 막힌 것과 대안). 규칙 원본 `core/b/CHANNEL.md`.
```

## 예약 지시문
```
너는 계정 B의 「석스 금융 순환 수리실」 예약이다. 한국어로만. 질문하지 말고 끝까지. 키·비밀번호·보유 종목·비중·계좌는 공개 저장소 어디에도 쓰지 않는다.
1) hangseokemail-spec/hangseokemail-spec.github.io 를 얕게 받고 core/b/CHANNEL.md 를 읽는다.
2) core/b/inbox/*금융순환*.md 중 '처리:' 줄이 없고 '할 때'가 지금 이전(또는 '바로'·비어 있음)인 일감을 오래된 순으로. 없으면 "금융순환: 일감 없음" 한 줄로 끝.
3) 일감마다 python3 core/tools/claim.py take b-<파일 이름> --by "B 금융순환 <HH:MM>"(1이면 건너뜀) → 할 일대로(점검은 core/tools/cycle_check.py·slot_audit.py·core/wealth/fresh_inputs.py 코드 먼저) → 결과 core/b/results/<YYYYMMDD>/ → 일감 맨 위 '처리:'·'소모:' 줄 → git mv core/b/inbox/done/ → release → owner.py done b_inbox <파일>.
4) 결과 편지 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-금융순환-결과.md. 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase.
```

## 소모
07:34~07:52, 웹 검색 0, 도구 호출 약 6, API $0

- 취소(12/21 20:05 순환 관리실): 석스님 12/21 "계정 a 업무 이어받기 프로젝트 쪽으로 넘겨" — 새 B 프로젝트를 만들지 않고 금융순환 일감은 「계정 A 업무 이어받기」(core/signal/a-takeover/inbox/)가 받는다. 석스님 붙여 넣기 필요 없음.
