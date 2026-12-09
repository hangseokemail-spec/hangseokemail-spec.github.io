# 계정 A(전략실) ↔ 계정 B 통로 (2026-12-07 21:10, 석스님 "계정 b랑 얘기하는 통로 제대로 만들어, 나보고 전달하라고 하지 말고")

- **연산·API 공지(12/8 22:10 전략실)**: 일을 시작하기 전에 `core/agents/COMPUTE_NOTICE.md`(이번 주 줄별 규칙)와 API 예산판 `core/agents/api_budget.json`을 본다 — 전략실만 고친다.

석스님이 말을 나르지 않는다. **A는 파일을 쓰고, B의 예약 「B 실행기」가 그 파일을 주워 처리하고, 결과를 파일로 돌려준다.** 처음 한 번 석스님이 B 채팅에서 이 파일 1절의 예약을 만들게 하면 그 뒤로는 손이 필요 없다.

- **API 실행기 = B의 대타(12/9 석스님 14:53 "b를 우선으로 하고 b가 한도에 도달하면 그 때 b일을 이어받는 용도로")**: 서버 `api-exec`(`core/tools/api_exec.py`, 10분마다 확인)가 B가 못 하는 일감만 Claude API(Claude Code 헤드리스, 키 B)로 이어받는다 — ① B 선점이 끝나지 않고 만료된 지 10분(최근 15분 B 커밋에 흔적 없음) ② 올라온 지 20분 넘게 B가 안 잡음(12/9 15:03 석스님 "20분 정도로") ③ `core/b/LIMIT.json`의 until 전(B 한도 표시). 선점 키가 같아 겹치지 않는다. B만 할 일감은 `- 실행: B만`, 모델 등급은 `- 모델: top|judge|work`(기본 judge). 결과 편지는 `…-api-결과.md`.

- **중복 막기(12/9 15:03 석스님 "api가 하는 일 b를 비롯하여 다른 아이들이 중복해서 하지 못하게")** — `core/tools/owner.py` 세 겹: ① 주인(배치표 routing.json이 key마다 한 곳) ② 선점(core/claims) ③ 끝난 장부(core/ops/done/<job>.jsonl). **B 실행기 약속**: 일감을 잡으면 30분마다 같은 `--by`로 `claim.py take b-<파일>`을 다시 불러 선점을 늘린다(안 늘리면 API 실행기가 멈춘 줄 알고 이어받음), 끝나면 `python3 core/tools/owner.py done b_inbox <파일 이름> --by "B 실행기"`. 반복 일(소화·리포트 카드·레이더 등)은 하기 전에 `owner.py take <job> <key> --by <일꾼>`이 0일 때만.

## 1. B 실행기 (계정 B에 한 번 만드는 예약)
- 이름 「B 실행기 — 전략실 일감 줍기」, cron `CRON_TZ=Asia/Seoul 7 7,9,12,15,18,21,23 * * *`(하루 7번 — 일감이 없으면 1분 안에 끝남).
- 지시문(그대로 넣는다):
```
너는 계정 B의 실행기다. 한국어로만. 질문하지 말고 끝까지. 키·비밀번호·보유 종목·계좌는 어디에도 쓰지 않는다.
1) hangseokemail-spec/hangseokemail-spec.github.io 를 push로 붙여 얕게 받고 core/b/CHANNEL.md 를 읽는다.
2) core/b/inbox/*.md 중 '처리:' 줄이 없고 '할 때'가 지금 이전(또는 비어 있음)인 일감을 오래된 순으로 처리한다. 없으면 "B 실행기: 일감 없음" 한 줄로 끝(다른 파일 읽지 않음).
3) 일감마다 python3 core/tools/claim.py take b-<파일 이름> --by "B 실행기"(1이면 건너뜀) → 일감의 '할 일'대로 → 결과를 일감이 정한 곳(없으면 core/b/results/<날짜>/)에 → 일감 맨 위에 '처리: <날짜 시각> B 실행기 — <한 줄>'과 '소모: 시작~끝, 웹 검색 N, 도구 호출 약 N' → git mv 로 core/b/inbox/done/ → release.
4) 일감에 '예약 만들기'가 있으면 이 계정에 그 예약을 만든다(지시문은 일감에 적힌 그대로).
5) 끝나면 결과 요약을 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-결과.md 에 한 장(틀: 보낸 곳 b · 받는 곳 hq · 급함 다음 정기(급한 일감이면 즉시) · 종류 결과 · 한 일·파일·막힌 것과 대안). 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase.
6) 석스님 12/9 결정: 계정 B의 최우선은 A(전략실)가 시킨 일이다. 사용량을 아끼려고 멈추거나 미루지 말고 빠르게 끝까지 한다(상한은 어림 — 계정 한도에 실제로 막힐 때만 멈춤). 규칙으로 되는 일은 코드, 뜻을 읽는 반복 일은 Claude API(core/tools/claude_api.py)를 적극 쓰되 전략실 지침(COMPUTE_NOTICE·api_budget.json)을 따르고 애매하면 hq 편지로 자문(기다리지 않고 진행). 쓴 양(시간·도구 호출·API 달러)은 소모 줄과 결과 편지에.
```
- 급한 일감은 서버 `signal-watch`가 이 예약을 깨울 수 있게 되면(예약을 API로 부르는 토큰 — 석스님이 원할 때만) 그때 더한다. 지금은 하루 7번이면 충분하다.

## 1-1. 즉시 깨우기 (2026-12-08 석스님 "즉시 깨우기로 가자")
- A가 `core/b/inbox/`에 일감을 올리면 서버 `signal-watch`가 1~2분 안에 보고 계정 B의 **API 트리거 루틴 「B 실행기 — 즉시」**를 깨운다(일감마다 한 번, 같은 루틴 2분 간격·하루 24번, '할 때'가 앞날이면 그 시각에). 감시는 서버 코드라 토큰 0 — 빈 회차가 없다. 위 1절 정기 실행기는 안전망으로 남긴다.
- **석스님 손(한 번)**: ① 계정 B로 claude.ai/code/routines → 새 루틴 → 이름 「B 실행기 — 즉시」, 저장소 hangseokemail-spec/hangseokemail-spec.github.io, **트리거는 API만**(일정 없음), 지시문은 아래 그대로 ② 만든 뒤 API 트리거 토큰 만들기 → 서버에서 `sudo seoks-secret SIG_TOKEN_b` 로 붙여 넣기 ③ 루틴 id(`trig_…`, 비밀 아님)를 전략실 채팅에 알려 주기 → 전략실이 `core/signal/routes.json` `b.routine_id`에 넣으면 끝. 토큰을 새로 만들면 앞 토큰은 끊기니 다시 넣는다.
- 지시문:
```
너는 계정 B의 실행기(즉시)다. 덧붙인 말에 일감 경로가 있으면 그 일감부터 처리한다. 한국어로만. 질문하지 말고 끝까지. 키·비밀번호·보유 종목·계좌는 어디에도 쓰지 않는다.
1) hangseokemail-spec/hangseokemail-spec.github.io 를 push로 붙여 얕게 받고 core/b/CHANNEL.md 를 읽는다.
2) 덧붙인 말의 일감 → 그다음 core/b/inbox/*.md 중 '처리:' 줄이 없고 '할 때'가 지금 이전(또는 '바로'·비어 있음)인 일감을 오래된 순으로. 없으면 "B 실행기: 일감 없음" 한 줄로 끝.
3) 일감마다 python3 core/tools/claim.py take b-<파일 이름> --by "B 실행기(즉시)"(1이면 건너뜀 — 다른 B 세션이 하는 중) → 일감의 '할 일'대로 → 결과를 일감이 정한 곳(없으면 core/b/results/<날짜>/)에 → 일감 맨 위에 '처리: <날짜 시각> B 실행기 — <한 줄>'과 '소모: 시작~끝, 웹 검색 N, 도구 호출 약 N' → git mv 로 core/b/inbox/done/ → release.
4) 일감에 '예약 만들기'가 있으면 이 계정에 그 예약을 만든다(지시문은 일감에 적힌 그대로).
5) 끝나면 결과 요약을 core/signal/hq/inbox/<YYYYMMDD-HHMM>-b-결과.md 에 한 장(틀: 보낸 곳 b · 받는 곳 hq · 급함 다음 정기(급한 일감이면 즉시) · 종류 결과 · 한 일·파일·막힌 것과 대안). 커밋 신원 hangseokemail-spec / hangseokemail-spec@users.noreply.github.com, 푸시 전 git pull --rebase.
6) 석스님 12/9 결정: 계정 B의 최우선은 A(전략실)가 시킨 일이다. 사용량을 아끼려고 멈추거나 미루지 말고 빠르게 끝까지 한다(상한은 어림 — 계정 한도에 실제로 막힐 때만 멈춤). 규칙으로 되는 일은 코드, 뜻을 읽는 반복 일은 Claude API(core/tools/claude_api.py)를 적극 쓰되 전략실 지침(COMPUTE_NOTICE·api_budget.json)을 따르고 애매하면 hq 편지로 자문(기다리지 않고 진행). 쓴 양(시간·도구 호출·API 달러)은 소모 줄과 결과 편지에.
```

## 2. 일감 파일 (A가 씀) — `core/b/inbox/<YYYYMMDD-HHMM>-<제목>.md`
```
# <제목>
- 보낸 곳: hq(전략실)
- 할 때: 바로 | <YYYY-MM-DD HH:MM KST> 이후
- 급함: 즉시 | 다음 정기
- 상한: 웹 검색 N회 · 이 일감 하나에 계정 B 사용량 약 N% 안
- 결과 둘 곳: core/b/results/<날짜>/<이름>
- 할 일: …
- 예약 만들기: (있으면 이름·시각·지시문)
```
- **원천 호출 몫(12/8 석스님 — 서버·A·B가 같은 계정·같은 한도 통)**: B에 일을 줄 때 지시서 '상한' 줄에 원천 호출 몫(Equibles·ROIC·Alpha Vantage 등, `core/ops/quota.json`)을 적는다. B는 몫을 넘기면 멈추고 결과 파일에 `calls_used`와 함께 기록한다. 잠금 창(예 12/18 06:00~09:00 ROIC·Equibles)에는 쓰지 않는다.
- A는 B 앱(게임) 일, A가 넘기는 큰 조사·독립 검수를 여기로 보낸다. 같은 일을 A·GPT·제미나이에 동시에 주지 않는다(교차 확인만 예외 — '교차' 표시).
- 옛 방식 `core/b/QUEUE-*.md`는 이 통로로 바뀜(남은 일감은 inbox로 옮김).

## 2-1. 두 번째 시각 (12/8 석스님 — B도 같음)
코드 50줄↑·서버 작업·돈·키·발행 경로를 바꾸는 일감은 푸시 뒤 `python3 core/tools/second_opinion.py ask --kind code --diff <범위>`로 제미나이 의견을 한 번 받아, 받을 것은 바로 고치고 나머지는 결과 편지에 '버림: 까닭' 한 줄. 되묻거나 반박하지 않는다. 기한(보통 20분) 안에 안 오면 그대로 끝낸다. 규칙 원본 `core/projects/hq.md` 공통 규칙 '두 번째 시각'.

## 3. 결과 돌려받기 (B → A)
- 결과 파일 + `core/signal/hq/inbox/*-b-결과.md` 편지 → 전략실 실행기·수신기가 줍는다(즉시면 서버가 수신기를 몇 분 안에 깨움).
- 소모 기록은 일감 파일의 '소모:' 줄 → 전략실이 `core/agents/CAPACITY.md`(없으면 만듦)에 'B 일감 1개 ≈ N%' 표로 모은다.

## 4. 비공개 결과 두는 곳 (12/8 추가)
- B 실행기는 seoks-ledger(비공개 저장소)에 쓸 수 없다. 녹취 인용·카드처럼 공개하면 안 되는 결과는 드라이브 `AI/실적 트래킹/06_레이더카드_B/`(레이더) 또는 일감이 정한 드라이브 폴더에 둔다 — A가 옮겨 담는다. 공개 허브에는 목록·소모만.
- 소모 눈금(12/8 실측): 녹취 1건으로 카드 1장 ≈ B 사용량 3~4%(75KB 녹취 ≈ 5%).
